# SPDX-License-Identifier: GPL-3.0-or-later
"""Qt 6 desktop interface for Titler.

The interface is a thin layer over the library modules: project state,
media probing, proxy generation and playback are all owned by
:mod:`titler.core`, :mod:`titler.media` and :mod:`titler.playback`.
"""

from __future__ import annotations

import concurrent.futures
import copy
import os
import sys
import threading
import uuid
from pathlib import Path
from typing import Any

from .. import APP_NAME, __version__
from ..ai.provider import CommandRegistry
from ..core.config import PreviewQuality, Settings, load_settings, save_settings
from ..core.events import EventBus
from ..core.project import Project, WorkspaceProject, migrate_legacy_file
from ..export.encoder import (
    CODEC_OPTIONS,
    EXPORT_PRESETS,
    ExportProgress,
    ExportSettings,
    ExportSourceError,
    FPS_OPTIONS,
    build_export_command,
    preset as export_preset,
    run_export,
)
from ..media.models import MediaInfo, MediaKind, MediaRef, MediaRole
from ..media.probe import probe_media
from ..media.proxy import ProxyManager, ProxyProgress
from ..media.proxy import ProxyResult
from ..platform.capabilities import discover_capabilities
from ..platform.paths import AppPaths
from ..playback.engine import PlaybackEngine, PlaybackState
from ..playback.libmpv import LibMpvBackend, PlaybackFrame
from ..render.models import LayerSpec, Reframe, ReframeKeyframe, RenderDocument
from ..subtitles.formats import parse_srt, to_ass, to_srt, to_webvtt
from ..subtitles.models import SubtitleCue
from ..timeline.models import Timeline

QT_AVAILABLE = False
GL_AVAILABLE = False
QT_IMPORT_ERROR = ""
try:
    from PySide6 import QtCore, QtGui, QtWidgets
    from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, Signal
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
    from PySide6.QtGui import QAction, QColor, QFont, QImage, QKeySequence, QPainter, QPen
    from PySide6.QtWidgets import (
        QApplication,
        QCheckBox,
        QColorDialog,
        QComboBox,
        QDialog,
        QDockWidget,
        QDoubleSpinBox,
        QFileDialog,
        QFormLayout,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QListWidget,
        QMainWindow,
        QMessageBox,
        QProgressDialog,
        QPushButton,
        QSpinBox,
        QSplitter,
        QStatusBar,
        QTableWidget,
        QTableWidgetItem,
        QToolBar,
        QVBoxLayout,
        QWidget,
    )

    QT_AVAILABLE = True
    GL_AVAILABLE = True
except ImportError as exc:
    QT_IMPORT_ERROR = str(exc)


QUALITY_OPTIONS = [
    ("Auto (recommended)", PreviewQuality.AUTO),
    ("Original", PreviewQuality.ORIGINAL),
    ("360p", PreviewQuality.P360),
    ("540p", PreviewQuality.P540),
    ("720p", PreviewQuality.P720),
    ("1080p", PreviewQuality.P1080),
]


def require_qt() -> None:
    if not QT_AVAILABLE:
        raise RuntimeError(f"PySide6 is required for the Titler desktop interface: {QT_IMPORT_ERROR}")


if QT_AVAILABLE:

    class PreviewWidget(QWidget):
        doubleClicked = Signal()

        def __init__(self, parent: QWidget | None = None) -> None:
            super().__init__(parent)
            self.setMinimumSize(320, 180)
            self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Expanding)
            self._image: QImage | None = None
            self._layers: list[LayerSpec] = []
            self._time = 0.0
            self.setStyleSheet("background-color: #080d12;")

        def set_frame(self, frame: PlaybackFrame) -> None:
            image = QImage(
                frame.data,
                frame.width,
                frame.height,
                frame.width * 4,
                QImage.Format.Format_RGBX8888,
            )
            self._image = image.copy()
            self.update()

        def set_image(self, image: QImage) -> None:
            self._image = image.copy() if not image.isNull() else None
            self.update()

        def set_overlays(self, layers: list[LayerSpec], seconds: float) -> None:
            self._layers = list(layers)
            self._time = float(seconds)
            self.update()

        def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
            painter = QPainter(self)
            painter.fillRect(self.rect(), QColor("#080d12"))
            if self._image is None or self._image.isNull():
                painter.setPen(QColor("#8494a6"))
                painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Open an image or video to begin")
                return
            target = self.rect()
            image_size = self._image.size()
            scale = min(target.width() / max(1, image_size.width()), target.height() / max(1, image_size.height()))
            draw_w = max(1, int(image_size.width() * scale))
            draw_h = max(1, int(image_size.height() * scale))
            left = target.x() + (target.width() - draw_w) // 2
            top = target.y() + (target.height() - draw_h) // 2
            painter.drawImage(QRectF(left, top, draw_w, draw_h), self._image)
            for layer in self._layers:
                if not layer.active_at(self._time):
                    continue
                if layer.kind == "text" and layer.text:
                    painter.setPen(QColor(layer.color))
                    font = QFont(layer.font_family, max(6, int(layer.font_size * scale)))
                    font.setBold(bool(layer.bold))
                    font.setItalic(bool(layer.italic))
                    painter.setFont(font)
                    painter.drawText(
                        QRectF(left + layer.x * scale, top + layer.y * scale, max(1, layer.width * scale), max(1, layer.height * scale)),
                        Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                        layer.text,
                    )

        def mouseDoubleClickEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
            self.doubleClicked.emit()
            super().mouseDoubleClickEvent(event)

    class OpenGLPreviewWidget(QOpenGLWidget):
        doubleClicked = Signal()
        glFailed = Signal(str)
        glReady = Signal()
        uses_gpu = True

        def __init__(self, bridge: "PlaybackBridge", parent: QWidget | None = None) -> None:
            super().__init__(parent)
            self._bridge = bridge
            self._gl_ok = False
            self._failed = False
            self._image: QImage | None = None
            self._layers: list[LayerSpec] = []
            self._time = 0.0
            self.setMinimumSize(320, 180)
            self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Expanding)
            self.setUpdateBehavior(QOpenGLWidget.UpdateBehavior.PartialUpdate)

        def initializeGL(self) -> None:  # noqa: N802
            context = QtGui.QOpenGLContext.currentContext()
            if context is None:
                self._fail("No current OpenGL context")
                return
            try:
                self._bridge.attach_gl_backend(
                    lambda name: context.getProcAddress(name)
                )
                self._gl_ok = True
                self.glReady.emit()
            except Exception as exc:
                self._fail(str(exc))

        def _fail(self, message: str) -> None:
            if self._failed:
                return
            self._failed = True
            self._gl_ok = False
            self.glFailed.emit(message)

        def set_frame(self, frame: PlaybackFrame) -> None:
            return None

        def set_image(self, image: QImage) -> None:
            self._image = image.copy() if not image.isNull() else None
            self.update()

        def set_overlays(self, layers: list[LayerSpec], seconds: float) -> None:
            self._layers = list(layers)
            self._time = float(seconds)
            self.update()

        def paintGL(self) -> None:  # noqa: N802
            if self._image is not None and not self._image.isNull():
                painter = QPainter(self)
                painter.fillRect(self.rect(), QColor("#080d12"))
                image_size = self._image.size()
                scale = min(self.width() / max(1, image_size.width()), self.height() / max(1, image_size.height()))
                draw_w = max(1, int(image_size.width() * scale))
                draw_h = max(1, int(image_size.height() * scale))
                painter.drawImage(
                    QRectF(
                        (self.width() - draw_w) / 2,
                        (self.height() - draw_h) / 2,
                        draw_w,
                        draw_h,
                    ),
                    self._image,
                )
                return
            if not self._gl_ok or not self._bridge.engine._opened:
                painter = QPainter(self)
                painter.fillRect(self.rect(), QColor("#080d12"))
                painter.setPen(QColor("#8494a6"))
                painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Open an image or video to begin")
                return
            dpr = self.devicePixelRatioF()
            width = max(1, int(self.width() * dpr))
            height = max(1, int(self.height() * dpr))
            try:
                self._bridge.engine.render_gl(
                    self.defaultFramebufferObject(), width, height, flip_y=True
                )
            except Exception as exc:
                self._fail(str(exc))

        def mouseDoubleClickEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
            self.doubleClicked.emit()
            super().mouseDoubleClickEvent(event)

    class TimelineWidget(QWidget):
        seekRequested = Signal(float)

        def __init__(self, parent: QWidget | None = None) -> None:
            super().__init__(parent)
            self.setMinimumHeight(110)
            self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Fixed)
            self._duration = 0.0
            self._position = 0.0
            self._cues: list[SubtitleCue] = []
            self._layers: list[LayerSpec] = []

        def set_duration(self, duration: float) -> None:
            self._duration = max(0.0, float(duration))
            self.update()

        def set_position(self, position: float) -> None:
            self._position = max(0.0, float(position))
            self.update()

        def set_content(self, cues: list[SubtitleCue], layers: list[LayerSpec]) -> None:
            self._cues = list(cues)
            self._layers = list(layers)
            self.update()

        def _time_at(self, x: float) -> float:
            if self._duration <= 0 or self.width() <= 0:
                return 0.0
            return max(0.0, min(self._duration, x / float(self.width()) * self._duration))

        def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
            if event.button() == Qt.MouseButton.LeftButton and self._duration > 0:
                self.seekRequested.emit(self._time_at(event.position().x()))
            super().mousePressEvent(event)

        def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
            if event.buttons() & Qt.MouseButton.LeftButton and self._duration > 0:
                self.seekRequested.emit(self._time_at(event.position().x()))
            super().mouseMoveEvent(event)

        def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
            painter = QPainter(self)
            painter.fillRect(self.rect(), QColor("#0b1015"))
            if self._duration <= 0:
                painter.setPen(QColor("#8494a6"))
                painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Timeline")
                return
            width = self.width()
            height = self.height()
            ruler_y = 24
            painter.setPen(QColor("#34475a"))
            painter.drawLine(0, ruler_y, width, ruler_y)
            step = 1.0
            while self._duration / step > max(4, width // 90):
                step *= 2.0
            t = 0.0
            painter.setPen(QColor("#8494a6"))
            while t <= self._duration + 1e-6:
                x = int(t / self._duration * width)
                painter.drawLine(x, ruler_y - 5, x, ruler_y + 5)
                painter.drawText(x + 3, ruler_y - 7, f"{t:g}s")
                t += step
            track_y = 42
            for index, cue in enumerate(self._cues):
                x1 = int(cue.start / self._duration * width)
                x2 = max(x1 + 2, int(cue.end / self._duration * width))
                y = track_y + (index % 2) * 18
                painter.fillRect(x1, y, x2 - x1, 14, QColor("#0e7490"))
            overlay_y = track_y + 42
            for layer in self._layers:
                if layer.kind != "text":
                    continue
                start = layer.start
                end = layer.end if layer.end is not None else self._duration
                x1 = int(max(0.0, start) / self._duration * width)
                x2 = max(x1 + 2, int(min(self._duration, end) / self._duration * width))
                painter.fillRect(x1, overlay_y, x2 - x1, 14, QColor("#22d3ee"))
            playhead_x = int(self._position / self._duration * width)
            painter.setPen(QPen(QColor("#f5b041"), 2))
            painter.drawLine(playhead_x, 0, playhead_x, height)

    class PlaybackBridge(QtCore.QObject):
        mediaReady = Signal(object, object)
        errorOccurred = Signal(str)
        busyChanged = Signal(bool)
        proxyProgress = Signal(float, str)

        def __init__(
            self,
            paths: AppPaths,
            settings: Settings,
            bus: EventBus,
            parent: QtCore.QObject | None = None,
        ) -> None:
            super().__init__(parent)
            self.paths = paths
            self.settings = settings
            self.bus = bus
            self.engine = PlaybackEngine(
                bus=bus,
                audio_output=os.environ.get("TITLER_AUDIO_OUTPUT", "auto"),
            )
            self.proxy_manager = ProxyManager(
                paths.cache_dir,
                gop=settings.proxy_gop,
                preset=settings.proxy_preset,
                crf=settings.proxy_crf,
                cache_limit_bytes=settings.cache_limit_bytes,
            )
            self._executor = concurrent.futures.ThreadPoolExecutor(
                max_workers=2, thread_name_prefix="titler-worker"
            )
            self._generation = 0
            self._closed = False
            self._gl_attached = False
            self.playback_source = ""

        def open_media(self, source: str) -> None:
            if self._closed:
                return
            self._generation += 1
            generation = self._generation
            self.playback_source = str(Path(source).expanduser())
            self.busyChanged.emit(True)
            self._executor.submit(self._open_worker, generation, str(Path(source).expanduser()))

        def _open_worker(self, generation: int, source: str) -> None:
            try:
                info = probe_media(source)
                state: PlaybackState | None = None
                if info.kind is MediaKind.VIDEO:
                    if generation != self._generation:
                        return
                    result: ProxyResult = self.proxy_manager.ensure_proxy(
                        source,
                        self.settings.preview_quality,
                        on_progress=lambda event: self._on_proxy_progress(generation, event),
                    )
                    if generation != self._generation:
                        return
                    mapping = self.proxy_manager.frame_time_map(result)
                    state = self.engine.open(
                        source, proxy_result=result, frame_map=mapping
                    )
                if generation == self._generation:
                    self.mediaReady.emit(info, state)
            except Exception as exc:
                if generation == self._generation:
                    self.errorOccurred.emit(str(exc))
            finally:
                if generation == self._generation:
                    self.busyChanged.emit(False)

        def _on_proxy_progress(self, generation: int, event: ProxyProgress) -> None:
            if generation == self._generation:
                self.proxyProgress.emit(event.percent, event.message or event.stage)

        def render(self, width: int, height: int) -> PlaybackFrame | None:
            if self.engine._backend is None or not self.engine._opened:
                return None
            return self.engine.render(width, height)

        def play(self) -> None:
            if self.engine._opened:
                self.engine.play()

        def pause(self) -> None:
            if self.engine._opened:
                self.engine.pause()

        def seek(self, seconds: float) -> None:
            if self.engine._opened:
                self.engine.seek(seconds)

        def stop(self) -> None:
            if self.engine._opened:
                self.engine.pause()
                self.engine.seek(0.0)

        def attach_gl_backend(self, proc_address_getter) -> None:
            if self._gl_attached:
                return
            if self.engine._opened:
                self.engine.close()
            backend = LibMpvBackend(
                audio_output=os.environ.get("TITLER_AUDIO_OUTPUT", "auto"),
                hwdec="auto-safe",
                render_api="opengl",
                proc_address_getter=proc_address_getter,
            )
            self.engine = PlaybackEngine(
                backend=backend,
                bus=self.bus,
                audio_output=os.environ.get("TITLER_AUDIO_OUTPUT", "auto"),
                hwdec="auto-safe",
            )
            self._gl_attached = True

        def force_software_backend(self) -> None:
            if not self._gl_attached:
                return
            previous_source = self.playback_source
            self._gl_attached = False
            try:
                self.engine.close()
            except Exception:
                pass
            self.engine = PlaybackEngine(
                bus=self.bus,
                audio_output=os.environ.get("TITLER_AUDIO_OUTPUT", "auto"),
                hwdec="auto-safe",
            )
            if previous_source:
                self.open_media(previous_source)

        def close(self) -> None:
            self._closed = True
            self._generation += 1
            self._executor.shutdown(wait=False, cancel_futures=True)
            self.engine.close()

    class ExportSignals(QtCore.QObject):
        progress = Signal(int, str)
        finished = Signal(str)
        failed = Signal(str)


    class ExportDialog(QDialog):
        def __init__(self, window: "TitlerMainWindow") -> None:
            super().__init__(window)
            self._window = window
            self.setWindowTitle("Export Video")
            self.setMinimumWidth(560)
            self._signals = ExportSignals(self)
            self._thread: threading.Thread | None = None
            self._cancel_event = threading.Event()
            layout = QVBoxLayout(self)
            form = QFormLayout()
            self.preset_combo = QComboBox(self)
            self.preset_combo.addItems(list(EXPORT_PRESETS))
            self.preset_combo.setCurrentText("original")
            self.preset_combo.currentTextChanged.connect(self._on_preset_changed)
            form.addRow("Preset", self.preset_combo)
            size_row = QHBoxLayout()
            self.width_spin = QSpinBox(self)
            self.width_spin.setRange(0, 16384)
            self.height_spin = QSpinBox(self)
            self.height_spin.setRange(0, 16384)
            if window.media_info is not None:
                self.width_spin.setValue(window.media_info.width)
                self.height_spin.setValue(window.media_info.height)
            size_row.addWidget(QLabel("Width", self))
            size_row.addWidget(self.width_spin)
            size_row.addWidget(QLabel("Height", self))
            size_row.addWidget(self.height_spin)
            form.addRow("Resolution (0 = source)", size_row)
            self.fps_combo = QComboBox(self)
            self.fps_combo.addItems(list(FPS_OPTIONS))
            form.addRow("Frame rate", self.fps_combo)
            self.codec_combo = QComboBox(self)
            self.codec_combo.addItems(list(CODEC_OPTIONS))
            form.addRow("Video codec", self.codec_combo)
            quality_row = QHBoxLayout()
            self.crf_spin = QSpinBox(self)
            self.crf_spin.setRange(0, 51)
            self.crf_spin.setValue(18)
            self.bitrate_spin = QSpinBox(self)
            self.bitrate_spin.setRange(0, 200000)
            self.bitrate_spin.setSuffix(" kbps")
            self.bitrate_spin.setValue(0)
            quality_row.addWidget(QLabel("CRF", self))
            quality_row.addWidget(self.crf_spin)
            quality_row.addWidget(QLabel("or bitrate (0 = CRF)", self))
            quality_row.addWidget(self.bitrate_spin)
            form.addRow("Quality", quality_row)
            self.encoder_preset_combo = QComboBox(self)
            self.encoder_preset_combo.addItems(
                ["ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow"]
            )
            self.encoder_preset_combo.setCurrentText("medium")
            form.addRow("Encoder preset", self.encoder_preset_combo)
            self.hardware_combo = QComboBox(self)
            self.hardware_combo.addItems(["software", "nvenc", "vaapi", "qsv"])
            form.addRow("Encoder hardware", self.hardware_combo)
            audio_row = QHBoxLayout()
            self.audio_combo = QComboBox(self)
            self.audio_combo.addItems(["copy", "aac", "none"])
            self.audio_bitrate_combo = QComboBox(self)
            self.audio_bitrate_combo.addItems(["128k", "192k", "256k", "384k"])
            self.audio_bitrate_combo.setCurrentText("384k")
            audio_row.addWidget(self.audio_combo)
            audio_row.addWidget(self.audio_bitrate_combo)
            form.addRow("Audio", audio_row)
            self.faststart_check = QCheckBox("MP4 fast-start", self)
            self.faststart_check.setChecked(True)
            form.addRow("Container", self.faststart_check)
            self.sharpen_spin = QDoubleSpinBox(self)
            self.sharpen_spin.setRange(0.0, 5.0)
            self.sharpen_spin.setSingleStep(0.1)
            self.sharpen_spin.setValue(float(window.sharpen_spin.value()))
            form.addRow("Sharpen", self.sharpen_spin)
            self.burn_in_check = QCheckBox("Burn in subtitles (off by default)", self)
            self.burn_in_check.setChecked(False)
            form.addRow("Subtitles", self.burn_in_check)
            layout.addLayout(form)
            output_row = QHBoxLayout()
            self.output_edit = QLineEdit(self)
            stem = Path(window.media_info.path).stem if window.media_info else "titler-export"
            self.output_edit.setText(str(Path.home() / f"{stem}-titler.mp4"))
            output_row.addWidget(self.output_edit, 1)
            output_row.addWidget(QPushButton("Browse…", self, clicked=self._browse))
            layout.addLayout(output_row)
            buttons = QHBoxLayout()
            buttons.addStretch(1)
            buttons.addWidget(QPushButton("Cancel", self, clicked=self.reject))
            self.export_button = QPushButton("Export", self)
            self.export_button.setDefault(True)
            self.export_button.clicked.connect(self._start_export)
            buttons.addWidget(self.export_button)
            layout.addLayout(buttons)
            self._signals.progress.connect(self._on_progress)
            self._signals.finished.connect(self._on_finished)
            self._signals.failed.connect(self._on_failed)
            self._progress_dialog: QProgressDialog | None = None

        def _on_preset_changed(self, name: str) -> None:
            try:
                selected = export_preset(name)
            except KeyError:
                return
            self.width_spin.setValue(selected.width)
            self.height_spin.setValue(selected.height)
            self.fps_combo.setCurrentText(
                "original" if not selected.fps else str(int(selected.fps))
            )
            self.codec_combo.setCurrentText(
                "H.265" if "265" in selected.video_codec else ("AV1" if "av1" in selected.video_codec else "H.264")
            )
            self.crf_spin.setValue(int(selected.crf))
            self.bitrate_spin.setValue(int(selected.bitrate_kbps))
            self.encoder_preset_combo.setCurrentText(selected.preset)
            self.audio_combo.setCurrentText(selected.audio_mode)
            self.audio_bitrate_combo.setCurrentText(selected.audio_bitrate)
            self.faststart_check.setChecked(bool(selected.faststart))
            self.burn_in_check.setChecked(bool(selected.burn_in_subtitles))

        def _browse(self) -> None:
            path, _ = QFileDialog.getSaveFileName(
                self, "Export Video", self.output_edit.text(), "MP4 video (*.mp4)"
            )
            if path:
                if not path.lower().endswith(".mp4"):
                    path += ".mp4"
                self.output_edit.setText(path)

        def _build_settings(self) -> ExportSettings:
            window = self._window
            fps_text = self.fps_combo.currentText()
            fps = None if fps_text == "original" else float(fps_text)
            burn = self.burn_in_check.isChecked()
            subtitle_path = ""
            if burn:
                if not window.subtitle_cues:
                    raise ExportSourceError("Burn-in requires subtitle cues")
                subtitle_path = str(window.paths.overlays_dir / f"burn-{uuid.uuid4().hex}.ass")
                from ..subtitles.formats import to_ass
                Path(subtitle_path).write_text(
                    to_ass(
                        window.subtitle_cues,
                        width=window.document.canvas_width,
                        height=window.document.canvas_height,
                    ),
                    encoding="utf-8",
                )
            return ExportSettings(
                width=int(self.width_spin.value()),
                height=int(self.height_spin.value()),
                fps=fps,
                video_codec=CODEC_OPTIONS[self.codec_combo.currentText()],
                crf=int(self.crf_spin.value()),
                preset=self.encoder_preset_combo.currentText(),
                bitrate_kbps=int(self.bitrate_spin.value()),
                audio_mode=self.audio_combo.currentText(),
                audio_bitrate=self.audio_bitrate_combo.currentText(),
                audio_channels=2,
                audio_sample_rate=48000,
                faststart=self.faststart_check.isChecked(),
                burn_in_subtitles=burn,
                subtitle_path=subtitle_path,
                sharpen=float(self.sharpen_spin.value()),
                reframe=copy.deepcopy(window.document.reframe),
                encoder_override="" if self.hardware_combo.currentText() == "software" else self.hardware_combo.currentText(),
                export_preset=self.preset_combo.currentText(),
            )

        def _start_export(self) -> None:
            window = self._window
            if window.media_info is None or window.playback_state is None:
                return
            try:
                settings = self._build_settings()
                output = self.output_edit.text().strip()
                if not output:
                    raise ExportSourceError("Choose an output file")
                if not output.lower().endswith(".mp4"):
                    output += ".mp4"
                command = build_export_command(
                    MediaRef(window.media_info.path, MediaRole.ORIGINAL),
                    settings,
                    output,
                    duration=window.playback_state.duration,
                    source_width=window.media_info.width,
                    source_height=window.media_info.height,
                    source_fps=window.media_info.fps,
                )
            except Exception as exc:
                QMessageBox.critical(self, "Export Video", str(exc))
                return
            self.export_button.setEnabled(False)
            self._cancel_event = threading.Event()
            progress = QProgressDialog("Exporting video…", "Cancel", 0, 100, self)
            progress.setWindowModality(Qt.WindowModality.WindowModal)
            progress.setMinimumDuration(0)
            progress.canceled.connect(self._cancel_event.set)
            self._progress_dialog = progress
            duration = window.playback_state.duration

            def work():
                try:
                    def on_progress(event: ExportProgress):
                        self._signals.progress.emit(
                            int(max(0, min(100, event.percent))), event.stage
                        )

                    path = run_export(
                        command,
                        duration=duration,
                        on_progress=on_progress,
                        cancel_event=self._cancel_event,
                    )
                    self._signals.finished.emit(str(path))
                except Exception as exc:
                    self._signals.failed.emit(str(exc))

            self._thread = threading.Thread(target=work, daemon=True, name="titler-export")
            self._thread.start()

        def _on_progress(self, percent: int, stage: str) -> None:
            if self._progress_dialog is not None:
                self._progress_dialog.setValue(percent)
                self._progress_dialog.setLabelText(f"Exporting video… {stage}")

        def _on_finished(self, path: str) -> None:
            if self._progress_dialog is not None:
                self._progress_dialog.setValue(100)
                self._progress_dialog.close()
            self._window.statusBar().showMessage(f"Exported video → {path}")
            self.accept()

        def _on_failed(self, message: str) -> None:
            if self._progress_dialog is not None:
                self._progress_dialog.close()
            self.export_button.setEnabled(True)
            self._window.statusBar().showMessage(f"Export failed: {message}")
            QMessageBox.critical(self, "Export Video", message)


    class FullscreenPreview(QDialog):
        def __init__(self, parent: QWidget | None = None) -> None:
            super().__init__(parent)
            self.setWindowTitle("Titler Preview")
            self.setWindowFlags(Qt.WindowType.Window)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            self.preview = PreviewWidget(self)
            layout.addWidget(self.preview)

        def keyPressEvent(self, event: QtGui.QKeyEvent) -> None:  # noqa: N802
            if event.key() == Qt.Key.Key_Escape:
                self.close()
                return
            super().keyPressEvent(event)

    class TitlerMainWindow(QMainWindow):
        def __init__(
            self,
            *,
            paths: AppPaths | None = None,
            settings: Settings | None = None,
            initial_media: str | None = None,
        ) -> None:
            super().__init__()
            self.paths = (paths or AppPaths.discover()).ensure()
            self.settings = settings or load_settings(self.paths)
            self.bus = EventBus()
            self.commands = CommandRegistry()
            self.bridge = PlaybackBridge(self.paths, self.settings, self.bus, self)
            self.document = RenderDocument()
            self.project: Project | None = None
            self.project_path: str = ""
            self.media_info: MediaInfo | None = None
            self.playback_state: PlaybackState | None = None
            self.subtitle_cues: list[SubtitleCue] = []
            self.timeline_model = Timeline()
            self.fullscreen_preview: FullscreenPreview | None = None
            self._last_frame: PlaybackFrame | None = None
            self._pending_initial_media = initial_media
            self._software_fallback_active = False
            self.setWindowTitle(APP_NAME)
            self.resize(1500, 950)
            self.setAcceptDrops(True)
            self._build_actions()
            self._build_menus()
            self._build_ui()
            self._build_docks()
            self._build_toolbar()
            self._build_status()
            self._timer = QTimer(self)
            self._timer.setInterval(33)
            self._timer.timeout.connect(self._on_tick)
            self._connect_bridge()
            self._refresh_media_controls()
            self.statusBar().showMessage(
                f"Titler {__version__} · {discover_capabilities().system} · ready"
            )
            if initial_media:
                QTimer.singleShot(150, self._open_pending_initial)

        def _build_actions(self) -> None:
            self.action_open_media = QAction("Open Media…", self)
            self.action_open_media.setShortcut(QKeySequence.StandardKey.Open)
            self.action_open_media.triggered.connect(self.open_media_dialog)
            self.action_open_project = QAction("Open Project…", self)
            self.action_open_project.setShortcut(QKeySequence("Ctrl+Shift+O"))
            self.action_open_project.triggered.connect(self.open_project_dialog)
            self.action_save_project = QAction("Save Project", self)
            self.action_save_project.setShortcut(QKeySequence.StandardKey.Save)
            self.action_save_project.triggered.connect(self.save_project)
            self.action_save_project_as = QAction("Save Project As…", self)
            self.action_save_project_as.setShortcut(QKeySequence("Ctrl+Shift+S"))
            self.action_save_project_as.triggered.connect(self.save_project_as)
            self.action_migrate = QAction("Migrate Legacy Project…", self)
            self.action_migrate.triggered.connect(self.migrate_legacy_dialog)
            self.action_export_video = QAction("Export Video…", self)
            self.action_export_video.setShortcut(QKeySequence("Ctrl+E"))
            self.action_export_video.triggered.connect(self.export_video)
            self.action_quit = QAction("Quit", self)
            self.action_quit.setShortcut(QKeySequence.StandardKey.Quit)
            self.action_quit.triggered.connect(self.close)
            self.action_play_pause = QAction("Play", self)
            self.action_play_pause.setShortcut(QKeySequence("Space"))
            self.action_play_pause.triggered.connect(self.toggle_playback)
            self.action_stop = QAction("Stop", self)
            self.action_stop.triggered.connect(self.stop_playback)
            self.action_prev_frame = QAction("Previous Frame", self)
            self.action_prev_frame.setShortcut(QKeySequence("Left"))
            self.action_prev_frame.triggered.connect(lambda: self.seek_relative(-1.0 / max(1.0, self._fps())))
            self.action_next_frame = QAction("Next Frame", self)
            self.action_next_frame.setShortcut(QKeySequence("Right"))
            self.action_next_frame.triggered.connect(lambda: self.seek_relative(1.0 / max(1.0, self._fps())))
            self.action_back_5s = QAction("Back 5 Seconds", self)
            self.action_back_5s.triggered.connect(lambda: self.seek_relative(-5.0))
            self.action_forward_5s = QAction("Forward 5 Seconds", self)
            self.action_forward_5s.triggered.connect(lambda: self.seek_relative(5.0))
            self.action_fullscreen = QAction("Fullscreen Preview", self)
            self.action_fullscreen.setShortcut(QKeySequence("F11"))
            self.action_fullscreen.triggered.connect(self.toggle_fullscreen_preview)
            self.action_add_text = QAction("Add Text Layer", self)
            self.action_add_text.triggered.connect(self.add_text_layer)

        def _build_menus(self) -> None:
            menu = self.menuBar()
            file_menu = menu.addMenu("&File")
            for action in (
                self.action_open_media,
                self.action_open_project,
                self.action_save_project,
                self.action_save_project_as,
                self.action_migrate,
                self.action_export_video,
            ):
                file_menu.addAction(action)
            file_menu.addSeparator()
            file_menu.addAction(self.action_quit)
            view_menu = menu.addMenu("&View")
            view_menu.addAction(self.action_fullscreen)
            self._view_menu = view_menu
            playback_menu = menu.addMenu("&Playback")
            for action in (
                self.action_play_pause,
                self.action_stop,
                self.action_prev_frame,
                self.action_next_frame,
                self.action_back_5s,
                self.action_forward_5s,
            ):
                playback_menu.addAction(action)
            title_menu = menu.addMenu("&Title")
            title_menu.addAction(self.action_add_text)

        def _build_ui(self) -> None:
            container = QWidget(self)
            layout = QVBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            self._preview_layout = layout
            use_gl = (
                GL_AVAILABLE
                and os.environ.get("TITLER_USE_OPENGL_PREVIEW", "1") != "0"
            )
            if use_gl:
                self.preview = OpenGLPreviewWidget(self.bridge, container)
                self.preview.glFailed.connect(self._on_gl_failed)
                self.preview.glReady.connect(self._on_gl_ready)
            else:
                self.preview = PreviewWidget(container)
            self.preview.doubleClicked.connect(self.toggle_fullscreen_preview)
            layout.addWidget(self.preview, 1)
            self.setCentralWidget(container)

        def _open_pending_initial(self) -> None:
            target = self._pending_initial_media
            self._pending_initial_media = None
            if target:
                self.open_media_path(target)

        def _on_gl_ready(self) -> None:
            self.statusBar().showMessage("OpenGL libmpv preview ready")

        def _on_gl_failed(self, message: str) -> None:
            if self._software_fallback_active:
                return
            self._software_fallback_active = True
            self.statusBar().showMessage(f"OpenGL preview unavailable, using software fallback: {message}")
            old = self.preview
            self._preview_layout.removeWidget(old)
            old.deleteLater()
            self.preview = PreviewWidget(self)
            self.preview.doubleClicked.connect(self.toggle_fullscreen_preview)
            self._preview_layout.addWidget(self.preview, 1)
            self.bridge.force_software_backend()

        def _make_dock(self, title: str, widget: QWidget, name: str, area: Qt.DockWidgetArea) -> QDockWidget:
            dock = QDockWidget(title, self)
            dock.setObjectName(name)
            dock.setWidget(widget)
            dock.setAllowedAreas(
                Qt.DockWidgetArea.LeftDockWidgetArea
                | Qt.DockWidgetArea.RightDockWidgetArea
                | Qt.DockWidgetArea.BottomDockWidgetArea
            )
            dock.setFeatures(
                QDockWidget.DockWidgetFeature.DockWidgetClosable
                | QDockWidget.DockWidgetFeature.DockWidgetMovable
                | QDockWidget.DockWidgetFeature.DockWidgetFloatable
            )
            self.addDockWidget(area, dock)
            self._view_menu.addAction(dock.toggleViewAction())
            return dock

        def _build_docks(self) -> None:
            media_widget = QWidget(self)
            media_layout = QVBoxLayout(media_widget)
            media_layout.setContentsMargins(10, 10, 10, 10)
            self.media_label = QLabel("No media loaded", media_widget)
            self.media_label.setWordWrap(True)
            media_layout.addWidget(self.media_label)
            row = QHBoxLayout()
            row.addWidget(QPushButton("Open Media…", media_widget, clicked=self.open_media_dialog))
            row.addWidget(QPushButton("Open Project…", media_widget, clicked=self.open_project_dialog))
            media_layout.addLayout(row)
            quality_row = QHBoxLayout()
            quality_row.addWidget(QLabel("Preview quality", media_widget))
            self.quality_combo = QComboBox(media_widget)
            for label, quality in QUALITY_OPTIONS:
                self.quality_combo.addItem(label, quality.value)
            index = self.quality_combo.findData(self.settings.preview_quality.value)
            if index >= 0:
                self.quality_combo.setCurrentIndex(index)
            self.quality_combo.currentIndexChanged.connect(self._on_quality_changed)
            quality_row.addWidget(self.quality_combo, 1)
            media_layout.addLayout(quality_row)
            self.cache_label = QLabel("Cache: —", media_widget)
            self.cache_label.setWordWrap(True)
            media_layout.addWidget(self.cache_label)
            self.busy_label = QLabel("", media_widget)
            self.busy_label.setWordWrap(True)
            media_layout.addWidget(self.busy_label)
            media_layout.addStretch(1)
            self.media_dock = self._make_dock("Media", media_widget, "mediaDock", Qt.DockWidgetArea.LeftDockWidgetArea)

            inspector_widget = QWidget(self)
            inspector_layout = QVBoxLayout(inspector_widget)
            inspector_layout.setContentsMargins(10, 10, 10, 10)
            inspector_layout.addWidget(QLabel("Layers", inspector_widget))
            self.layer_list = QListWidget(inspector_widget)
            self.layer_list.currentRowChanged.connect(self._on_layer_selected)
            inspector_layout.addWidget(self.layer_list, 1)
            self.layer_text_edit = QLineEdit(inspector_widget)
            self.layer_text_edit.setPlaceholderText("Text for selected layer")
            self.layer_text_edit.textChanged.connect(self._on_layer_text_changed)
            inspector_layout.addWidget(self.layer_text_edit)
            size_row = QHBoxLayout()
            size_row.addWidget(QLabel("Font size", inspector_widget))
            self.layer_size_spin = QSpinBox(inspector_widget)
            self.layer_size_spin.setRange(8, 2000)
            self.layer_size_spin.setValue(96)
            self.layer_size_spin.valueChanged.connect(self._on_layer_size_changed)
            size_row.addWidget(self.layer_size_spin, 1)
            inspector_layout.addLayout(size_row)
            self.add_text_button = QPushButton("Add Text Layer", inspector_widget)
            self.add_text_button.clicked.connect(self.add_text_layer)
            inspector_layout.addWidget(self.add_text_button)
            inspector_layout.addWidget(QLabel("Video reframe (resolution-independent)", inspector_widget))
            reframe_row = QHBoxLayout()
            self.reframe_scale = QDoubleSpinBox(inspector_widget)
            self.reframe_scale.setRange(1.0, 8.0)
            self.reframe_scale.setSingleStep(0.05)
            self.reframe_scale.setValue(1.0)
            self.reframe_scale.setPrefix("Zoom ")
            self.reframe_scale.valueChanged.connect(self._on_reframe_changed)
            reframe_row.addWidget(self.reframe_scale)
            self.reframe_x = QDoubleSpinBox(inspector_widget)
            self.reframe_x.setRange(0.0, 1.0)
            self.reframe_x.setSingleStep(0.01)
            self.reframe_x.setValue(0.5)
            self.reframe_x.setPrefix("X ")
            self.reframe_x.valueChanged.connect(self._on_reframe_changed)
            reframe_row.addWidget(self.reframe_x)
            self.reframe_y = QDoubleSpinBox(inspector_widget)
            self.reframe_y.setRange(0.0, 1.0)
            self.reframe_y.setSingleStep(0.01)
            self.reframe_y.setValue(0.5)
            self.reframe_y.setPrefix("Y ")
            self.reframe_y.valueChanged.connect(self._on_reframe_changed)
            reframe_row.addWidget(self.reframe_y)
            inspector_layout.addLayout(reframe_row)
            sharpen_row = QHBoxLayout()
            sharpen_row.addWidget(QLabel("Export sharpen", inspector_widget))
            self.sharpen_spin = QDoubleSpinBox(inspector_widget)
            self.sharpen_spin.setRange(0.0, 5.0)
            self.sharpen_spin.setSingleStep(0.1)
            self.sharpen_spin.setValue(0.0)
            sharpen_row.addWidget(self.sharpen_spin, 1)
            inspector_layout.addLayout(sharpen_row)
            kf_row = QHBoxLayout()
            self.keyframe_label = QLabel("Keyframes: 0", inspector_widget)
            kf_row.addWidget(self.keyframe_label)
            kf_row.addWidget(QPushButton("+ Keyframe", inspector_widget, clicked=self.add_reframe_keyframe))
            kf_row.addWidget(QPushButton("Clear", inspector_widget, clicked=self.clear_reframe_keyframes))
            inspector_layout.addLayout(kf_row)
            self.inspector_dock = self._make_dock("Inspector", inspector_widget, "inspectorDock", Qt.DockWidgetArea.RightDockWidgetArea)

            subtitles_widget = QWidget(self)
            subtitles_layout = QVBoxLayout(subtitles_widget)
            subtitles_layout.setContentsMargins(10, 10, 10, 10)
            self.subtitle_table = QTableWidget(0, 3, subtitles_widget)
            self.subtitle_table.setHorizontalHeaderLabels(["Start", "End", "Text"])
            self.subtitle_table.horizontalHeader().setStretchLastSection(True)
            subtitles_layout.addWidget(self.subtitle_table, 1)
            sub_buttons = QHBoxLayout()
            sub_buttons.addWidget(QPushButton("Import SRT…", subtitles_widget, clicked=self.import_srt_dialog))
            sub_buttons.addWidget(QPushButton("SRT", subtitles_widget, clicked=lambda: self.export_subtitles("srt")))
            sub_buttons.addWidget(QPushButton("VTT", subtitles_widget, clicked=lambda: self.export_subtitles("vtt")))
            sub_buttons.addWidget(QPushButton("ASS", subtitles_widget, clicked=lambda: self.export_subtitles("ass")))
            subtitles_layout.addLayout(sub_buttons)
            self.subtitles_dock = self._make_dock("Subtitles", subtitles_widget, "subtitlesDock", Qt.DockWidgetArea.RightDockWidgetArea)

            ai_widget = QWidget(self)
            ai_layout = QVBoxLayout(ai_widget)
            ai_layout.setContentsMargins(10, 10, 10, 10)
            ai_layout.addWidget(QLabel("AI is optional. No provider is configured.", ai_widget))
            self.ai_status = QLabel("Registered AI tools: 0", ai_widget)
            ai_layout.addWidget(self.ai_status)
            ai_layout.addStretch(1)
            self.ai_dock = self._make_dock("AI & Models", ai_widget, "aiDock", Qt.DockWidgetArea.RightDockWidgetArea)

            self.timeline = TimelineWidget(self)
            self.timeline.seekRequested.connect(self.seek_to)
            self.timeline_dock = self._make_dock("Timeline", self.timeline, "timelineDock", Qt.DockWidgetArea.BottomDockWidgetArea)

        def _build_toolbar(self) -> None:
            toolbar = QToolBar("Transport", self)
            toolbar.setObjectName("transportToolbar")
            toolbar.addAction(self.action_open_media)
            toolbar.addSeparator()
            for action in (
                self.action_play_pause,
                self.action_stop,
                self.action_prev_frame,
                self.action_next_frame,
                self.action_back_5s,
                self.action_forward_5s,
            ):
                toolbar.addAction(action)
            toolbar.addSeparator()
            toolbar.addAction(self.action_fullscreen)
            self.addToolBar(toolbar)

        def _build_status(self) -> None:
            bar = QStatusBar(self)
            self.setStatusBar(bar)
            self.position_label = QLabel("00:00.00 / 00:00.00", bar)
            self.backend_label = QLabel("", bar)
            bar.addPermanentWidget(self.position_label)
            bar.addPermanentWidget(self.backend_label)
            caps = discover_capabilities()
            self.backend_label.setText(
                f"{caps.system}/{caps.machine} · libmpv={'yes' if caps.libmpv else 'no'} · Qt={'yes' if caps.qt_available else 'no'}"
            )

        def _connect_bridge(self) -> None:
            self.bridge.mediaReady.connect(self._on_media_ready)
            self.bridge.errorOccurred.connect(self._on_error)
            self.bridge.busyChanged.connect(self._on_busy)
            self.bridge.proxyProgress.connect(self._on_proxy_progress)

        def _fps(self) -> float:
            info = self.media_info
            return float(info.fps) if info and info.fps > 0 else 25.0

        def _refresh_media_controls(self) -> None:
            has_video = self.playback_state is not None
            for action in (
                self.action_play_pause,
                self.action_stop,
                self.action_prev_frame,
                self.action_next_frame,
                self.action_back_5s,
                self.action_forward_5s,
            ):
                action.setEnabled(has_video)
            self.action_export_video.setEnabled(self.media_info is not None)

        def open_media_dialog(self) -> None:
            path, _selected = QFileDialog.getOpenFileName(
                self,
                "Open Media",
                str(Path.home()),
                "Media (*.mp4 *.mov *.m4v *.mkv *.webm *.avi *.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff);;All files (*)",
            )
            if path:
                self.open_media_path(path)

        def open_media_path(self, path: str) -> None:
            self.statusBar().showMessage(f"Opening {Path(path).name}…")
            self.bridge.open_media(path)

        def _on_busy(self, busy: bool) -> None:
            if busy:
                self.busy_label.setText("Working in background…")
            else:
                self.busy_label.setText("")
                self._refresh_cache_label()

        def _on_proxy_progress(self, percent: float, message: str) -> None:
            if message:
                self.busy_label.setText(f"{message} ({percent:.0f}%)")
            else:
                self.busy_label.setText(f"Generating proxy… {percent:.0f}%")

        def _refresh_cache_label(self) -> None:
            try:
                stats = self.bridge.proxy_manager.cache.stats()
                self.cache_label.setText(
                    f"Cache: {stats.total_bytes / (1024 ** 2):.1f} MB · {stats.entries} entries"
                )
            except Exception:
                self.cache_label.setText("Cache: unavailable")

        def _on_media_ready(self, info: MediaInfo, state: PlaybackState | None) -> None:
            self.media_info = info
            self.playback_state = state
            self._last_frame = None
            self._refresh_media_controls()
            name = Path(info.path).name
            if info.kind is MediaKind.IMAGE:
                self._timer.stop()
                image = QImage(info.path)
                if not image.isNull():
                    self.preview.set_image(image)
                description = f"{name} · image {info.width}×{info.height}"
                self.timeline.set_duration(0.0)
            elif state is not None:
                self.timeline.set_duration(state.duration)
                self.timeline.set_position(0.0)
                self._timer.setInterval(
                    max(5, int(1000.0 / max(25.0, min(120.0, info.fps * 1.2))))
                )
                mode = "proxy" if state.using_proxy else "original"
                description = (
                    f"{name} · {info.width}×{info.height} · {info.fps:.2f} fps · "
                    f"{info.duration:.2f}s · {mode}"
                )
                self._timer.start()
                self._apply_reframe_state()
                self._on_tick()
            else:
                description = name
            self.media_label.setText(description)
            self.setWindowTitle(f"{name} — {APP_NAME}")
            self.statusBar().showMessage(f"Loaded {name}")
            self._refresh_cache_label()

        def _on_error(self, message: str) -> None:
            self.statusBar().showMessage(f"Error: {message}")
            QMessageBox.critical(self, "Titler", message)

        def _on_quality_changed(self, index: int) -> None:
            value = self.quality_combo.itemData(index)
            try:
                self.settings.preview_quality = PreviewQuality.from_value(value)
            except ValueError:
                return
            save_settings(self.paths, self.settings)
            if self.playback_state is not None and self.media_info is not None and self.media_info.kind is MediaKind.VIDEO:
                self.open_media_path(self.playback_state.source_path)

        def _on_tick(self) -> None:
            if self.playback_state is None:
                return
            position = self.bridge.engine.source_position()
            self._apply_reframe_state()
            if getattr(self.preview, "uses_gpu", False):
                self.preview.update()
            else:
                width = max(2, min(1920, self.preview.width()))
                height = max(2, min(1080, self.preview.height()))
                try:
                    frame = self.bridge.render(width, height)
                except Exception as exc:
                    self._timer.stop()
                    self.statusBar().showMessage(f"Playback error: {exc}")
                    return
                if frame is None:
                    return
                self._last_frame = frame
                self.preview.set_frame(frame)
                if self.fullscreen_preview is not None and self.fullscreen_preview.isVisible():
                    self.fullscreen_preview.preview.set_frame(frame)
            self.timeline.set_position(position)
            self.preview.set_overlays(self.document.layers, position)
            self.position_label.setText(
                f"{self._format_time(position)} / {self._format_time(self.playback_state.duration)}"
            )
            if self.fullscreen_preview is not None and self.fullscreen_preview.isVisible():
                self.fullscreen_preview.preview.set_overlays(self.document.layers, position)

        @staticmethod
        def _format_time(seconds: float) -> str:
            seconds = max(0.0, float(seconds))
            minutes, remainder = divmod(seconds, 60.0)
            return f"{int(minutes):02d}:{remainder:05.2f}"

        def toggle_playback(self) -> None:
            if self.playback_state is None:
                return
            if self.bridge.engine.is_paused():
                self.bridge.play()
                self.action_play_pause.setText("Pause")
            else:
                self.bridge.pause()
                self.action_play_pause.setText("Play")

        def stop_playback(self) -> None:
            self.bridge.stop()
            self.timeline.set_position(0.0)
            self.action_play_pause.setText("Play")
            self._on_tick()

        def seek_to(self, seconds: float) -> None:
            if self.playback_state is None:
                return
            self.bridge.seek(max(0.0, float(seconds)))
            self.timeline.set_position(max(0.0, float(seconds)))
            self._on_tick()

        def seek_relative(self, delta: float) -> None:
            if self.playback_state is None:
                return
            self.seek_to(self.bridge.engine.source_position() + delta)

        def toggle_fullscreen_preview(self) -> None:
            if self.fullscreen_preview is not None and self.fullscreen_preview.isVisible():
                self.fullscreen_preview.close()
                return
            dialog = FullscreenPreview(self)
            self.fullscreen_preview = dialog
            if self._last_frame is not None:
                dialog.preview.set_frame(self._last_frame)
            screen = QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()
            if screen is not None:
                dialog.setGeometry(screen.geometry())
            dialog.showFullScreen()

        def add_text_layer(self) -> None:
            width = self.document.canvas_width
            height = self.document.canvas_height
            layer = LayerSpec(
                id=f"text_{len(self.document.layers) + 1}",
                kind="text",
                text="Title",
                x=width * 0.1,
                y=height * 0.4,
                width=width * 0.8,
                height=height * 0.2,
                font_size=96,
                start=0.0,
                end=None,
            )
            self.document.layers.append(layer)
            self._refresh_layers()

        def _on_reframe_changed(self, *_args) -> None:
            if self.document.reframe is None:
                self.document.reframe = Reframe()
            self.document.reframe.scale = float(self.reframe_scale.value())
            self.document.reframe.center_x = float(self.reframe_x.value())
            self.document.reframe.center_y = float(self.reframe_y.value())
            self.keyframe_label.setText(f"Keyframes: {len(self.document.reframe.keyframes)}")
            self._apply_reframe_state()

        def add_reframe_keyframe(self) -> None:
            if self.document.reframe is None:
                self.document.reframe = Reframe()
            position = self.bridge.engine.source_position() if self.playback_state else 0.0
            self.document.reframe.keyframes = [
                item
                for item in self.document.reframe.keyframes
                if abs(item.time - position) > 0.02
            ]
            self.document.reframe.keyframes.append(
                ReframeKeyframe(
                    time=float(position),
                    scale=float(self.reframe_scale.value()),
                    center_x=float(self.reframe_x.value()),
                    center_y=float(self.reframe_y.value()),
                )
            )
            self.document.reframe.keyframes.sort(key=lambda item: item.time)
            self.keyframe_label.setText(f"Keyframes: {len(self.document.reframe.keyframes)}")

        def clear_reframe_keyframes(self) -> None:
            if self.document.reframe is not None:
                self.document.reframe.keyframes = []
            self.keyframe_label.setText("Keyframes: 0")

        def _apply_reframe_state(self) -> None:
            if self.document.reframe is None or self.playback_state is None:
                return
            position = self.bridge.engine.source_position()
            scale, cx, cy = self.document.reframe.state_at(position)
            try:
                self.bridge.engine.set_reframe(scale, cx, cy)
            except Exception:
                pass

        def _refresh_layers(self) -> None:
            self.layer_list.blockSignals(True)
            self.layer_list.clear()
            for layer in self.document.layers:
                self.layer_list.addItem(f"{layer.kind}: {layer.text or Path(layer.source_path).name or layer.id}")
            self.layer_list.blockSignals(False)
            if self.document.layers and self.layer_list.currentRow() < 0:
                self.layer_list.setCurrentRow(0)
            self.timeline.set_content(self.subtitle_cues, self.document.layers)
            self.preview.set_overlays(self.document.layers, self.bridge.engine.source_position() if self.playback_state else 0.0)

        def _selected_layer(self) -> LayerSpec | None:
            row = self.layer_list.currentRow()
            if 0 <= row < len(self.document.layers):
                return self.document.layers[row]
            return None

        def _on_layer_selected(self, row: int) -> None:
            layer = self._selected_layer()
            if layer is None:
                return
            self.layer_text_edit.blockSignals(True)
            self.layer_size_spin.blockSignals(True)
            self.layer_text_edit.setText(layer.text)
            self.layer_size_spin.setValue(max(8, int(layer.font_size)))
            self.layer_text_edit.blockSignals(False)
            self.layer_size_spin.blockSignals(False)

        def _on_layer_text_changed(self, text: str) -> None:
            layer = self._selected_layer()
            if layer is None:
                return
            layer.text = text
            self._refresh_layers()

        def _on_layer_size_changed(self, value: int) -> None:
            layer = self._selected_layer()
            if layer is None:
                return
            layer.font_size = int(value)
            self._refresh_layers()

        def open_project_dialog(self) -> None:
            path, _ = QFileDialog.getOpenFileName(
                self,
                "Open Titler Project",
                str(self.paths.projects_dir),
                "Titler Project (*.titler);;All files (*)",
            )
            if path:
                self.open_project_path(path)

        def open_project_path(self, path: str) -> None:
            try:
                project = Project.load(path)
            except Exception as exc:
                self._on_error(str(exc))
                return
            self.project = project
            self.project_path = path
            workspace = project.workspaces[project.active_workspace]
            self.document = RenderDocument(
                canvas_width=workspace.canvas.width,
                canvas_height=workspace.canvas.height,
                layers=[
                    LayerSpec.from_dict(item)
                    for item in workspace.text_layers + workspace.image_layers
                ],
            )
            self.subtitle_cues = [
                SubtitleCue.from_dict(item) for item in workspace.subtitle_cues
            ]
            self._refresh_subtitle_table()
            self._refresh_layers()
            self.setWindowTitle(f"{project.name} — {APP_NAME}")
            self._refresh_media_controls()
            if workspace.media_path and Path(workspace.media_path).is_file():
                self.open_media_path(workspace.media_path)

        def _sync_project_from_ui(self) -> Project:
            project = self.project or Project(name=Path(self.project_path).stem if self.project_path else "Untitled")
            workspace = project.workspaces[project.active_workspace]
            workspace.text_layers = [layer.__dict__.copy() for layer in self.document.layers if layer.kind == "text"]
            workspace.image_layers = [layer.__dict__.copy() for layer in self.document.layers if layer.kind == "image"]
            workspace.subtitle_cues = [cue.to_dict() for cue in self.subtitle_cues]
            workspace.canvas.width = self.document.canvas_width
            workspace.canvas.height = self.document.canvas_height
            if self.media_info is not None:
                workspace.media_path = self.media_info.path
            return project

        def save_project(self) -> None:
            if not self.project_path:
                self.save_project_as()
                return
            self._sync_project_from_ui().save(self.project_path)
            self.statusBar().showMessage(f"Saved {Path(self.project_path).name}")

        def save_project_as(self) -> None:
            path, _ = QFileDialog.getSaveFileName(
                self,
                "Save Titler Project",
                str(self.paths.projects_dir / "Untitled.titler"),
                "Titler Project (*.titler)",
            )
            if not path:
                return
            if not path.lower().endswith(".titler"):
                path += ".titler"
            self.project_path = path
            self.project = self._sync_project_from_ui()
            self.project.name = Path(path).stem
            self.save_project()

        def migrate_legacy_dialog(self) -> None:
            source, _ = QFileDialog.getOpenFileName(
                self,
                "Migrate Legacy Project",
                str(Path.home()),
                "Legacy TitleGUI template (*.titlegui *.json);;All files (*)",
            )
            if not source:
                return
            default_target = str(Path(source).with_suffix(".titler"))
            destination, _ = QFileDialog.getSaveFileName(
                self,
                "Save Migrated Titler Project",
                default_target,
                "Titler Project (*.titler)",
            )
            if not destination:
                return
            if not destination.lower().endswith(".titler"):
                destination += ".titler"
            try:
                target = migrate_legacy_file(source, destination)
            except Exception as exc:
                self._on_error(str(exc))
                return
            QMessageBox.information(
                self,
                "Project migrated",
                f"Migrated legacy project to:\n{target}\n\nOriginal file and media were left untouched.",
            )
            self.open_project_path(str(target))

        def import_srt_dialog(self) -> None:
            path, _ = QFileDialog.getOpenFileName(
                self, "Import SRT", str(Path.home()), "SubRip (*.srt);;All files (*)"
            )
            if not path:
                return
            try:
                cues = parse_srt(Path(path).read_text(encoding="utf-8-sig"))
            except Exception as exc:
                self._on_error(str(exc))
                return
            self.subtitle_cues = cues
            self._refresh_subtitle_table()
            self.timeline.set_content(self.subtitle_cues, self.document.layers)

        def _refresh_subtitle_table(self) -> None:
            self.subtitle_table.setRowCount(len(self.subtitle_cues))
            for row, cue in enumerate(self.subtitle_cues):
                self.subtitle_table.setItem(row, 0, QTableWidgetItem(self._format_time(cue.start)))
                self.subtitle_table.setItem(row, 1, QTableWidgetItem(self._format_time(cue.end)))
                self.subtitle_table.setItem(row, 2, QTableWidgetItem(cue.corrected_text or cue.text))

        def export_subtitles(self, fmt: str) -> None:
            if not self.subtitle_cues:
                QMessageBox.information(self, "Titler", "There are no subtitle cues to export.")
                return
            suffix = f".{fmt}"
            path, _ = QFileDialog.getSaveFileName(
                self,
                f"Export {fmt.upper()}",
                str(Path.home() / f"subtitles{suffix}"),
                f"{fmt.upper()} (*{suffix})",
            )
            if not path:
                return
            if not path.lower().endswith(suffix):
                path += suffix
            if fmt == "vtt":
                content = to_webvtt(self.subtitle_cues)
            elif fmt == "ass":
                content = to_ass(self.subtitle_cues)
            else:
                content = to_srt(self.subtitle_cues)
            Path(path).write_text(content, encoding="utf-8")
            self.statusBar().showMessage(f"Exported {Path(path).name}")

        def export_video(self) -> None:
            if self.media_info is None or self.playback_state is None:
                return
            dialog = ExportDialog(self)
            dialog.exec()

        def dragEnterEvent(self, event: QtGui.QDragEnterEvent) -> None:  # noqa: N802
            if event.mimeData().hasUrls():
                event.acceptProposedAction()

        def dropEvent(self, event: QtGui.QDropEvent) -> None:  # noqa: N802
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    self.open_media_path(url.toLocalFile())
                    event.acceptProposedAction()
                    return
                self.statusBar().showMessage(
                    "Remote drops are not transferred implicitly over SSH; copy the file locally first."
                )
            event.acceptProposedAction()

        def closeEvent(self, event: QtGui.QCloseEvent) -> None:  # noqa: N802
            self._timer.stop()
            self.bridge.close()
            save_settings(self.paths, self.settings)
            super().closeEvent(event)


def create_application(argv: list[str] | None = None) -> "QApplication":
    require_qt()
    if QApplication.instance() is None:
        QtGui.QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        app = QApplication(argv or sys.argv)
    else:
        app = QApplication.instance()
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName("Stagecraft")
    app.setApplicationVersion(__version__)
    style = """
    QMainWindow, QWidget { background-color: #0b1015; color: #e7eef5; }
    QDockWidget::title { background-color: #111922; padding: 5px; color: #e7eef5; }
    QPushButton { background-color: #141e28; border: 1px solid #25313e; padding: 5px 9px; }
    QPushButton:hover { border-color: #22d3ee; }
    QLineEdit, QComboBox, QSpinBox, QTableWidget, QListWidget { background-color: #0b1219; border: 1px solid #25313e; padding: 3px; }
    QHeaderView::section { background-color: #141e28; color: #e7eef5; padding: 4px; }
    QToolBar { background-color: #0e151c; border: 0; spacing: 3px; }
    QStatusBar { background-color: #090e13; }
    """
    app.setStyleSheet(style)
    return app


def run_gui(argv: list[str] | None = None, initial_media: str | None = None) -> int:
    require_qt()
    app = create_application(argv)
    window = TitlerMainWindow(initial_media=initial_media)
    window.show()
    return int(app.exec())


__all__ = [
    "QT_AVAILABLE",
    "FullscreenPreview",
    "PlaybackBridge",
    "PreviewWidget",
    "TimelineWidget",
    "TitlerMainWindow",
    "create_application",
    "require_qt",
    "run_gui",
]

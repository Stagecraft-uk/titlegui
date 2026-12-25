from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("TITLER_AUDIO_OUTPUT", "null")


def test_qt_main_window_docks_playback_and_overlay(sample_video: Path, tmp_path: Path, monkeypatch) -> None:
    pytest.importorskip("PySide6")
    monkeypatch.setenv("TITLER_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("TITLER_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("TITLER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("TITLER_USE_OPENGL_PREVIEW", "0")
    from PySide6.QtWidgets import QDockWidget, QMessageBox

    from titler.ui.app import QT_AVAILABLE, TitlerMainWindow, create_application

    assert QT_AVAILABLE
    errors = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *args, **kwargs: errors.append(args))
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: errors.append(args))
    app = create_application([])
    window = TitlerMainWindow()
    window.show()
    app.processEvents()
    assert window.windowTitle() == "Titler"
    docks = {dock.objectName() for dock in window.findChildren(QDockWidget)}
    assert {"mediaDock", "inspectorDock", "subtitlesDock", "aiDock", "timelineDock"} <= docks
    assert all(dock.features() & QDockWidget.DockWidgetFeature.DockWidgetFloatable for dock in window.findChildren(QDockWidget))
    window.open_media_path(str(sample_video))
    deadline = time.time() + 8.0
    while time.time() < deadline and window.playback_state is None:
        app.processEvents()
        time.sleep(0.03)
    assert window.playback_state is not None
    assert window.media_info is not None and window.media_info.kind.value == "video"
    for _ in range(6):
        app.processEvents()
        time.sleep(0.04)
    assert window._last_frame is not None
    assert window._last_frame.width > 0 and max(window._last_frame.data) > 0
    assert "00:00" in window.position_label.text()
    window.add_text_layer()
    assert len(window.document.layers) == 1
    assert window.layer_list.count() == 1
    window._timer.stop()
    window.bridge.close()
    window.close()
    app.processEvents()
    assert errors == []

# SPDX-License-Identifier: GPL-3.0-or-later
"""Export pipeline.

Exports always encode from the authoritative original source. Proxy media is
rejected by the command builder so preview artefacts can never leak into a
delivered file. Preview and export share normalized reframe/composition
geometry, keeping coordinates independent of proxy or preview resolution.
"""

from __future__ import annotations

import copy
import subprocess
import threading
import time
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable

from ..media.ffmpeg import resolve_tool
from ..media.models import MediaRef, MediaRole
from ..render.models import Reframe


class ExportSourceError(ValueError):
    pass


class ExportCancelled(RuntimeError):
    pass


class ExportError(RuntimeError):
    pass


@dataclass(frozen=True)
class ExportProgress:
    stage: str
    percent: float
    out_time: float = 0.0


FPS_OPTIONS = ("original", "25", "30", "50", "60")
CODEC_OPTIONS = {
    "H.264": "libx264",
    "H.265": "libx265",
    "AV1": "libsvtav1",
}
HARDWARE_ENCODERS = {
    "h264": {"nvenc": "h264_nvenc", "vaapi": "h264_vaapi", "qsv": "h264_qsv"},
    "hevc": {"nvenc": "hevc_nvenc", "vaapi": "hevc_vaapi", "qsv": "hevc_qsv"},
    "av1": {"nvenc": "av1_nvenc", "vaapi": "av1_vaapi", "qsv": "av1_qsv"},
}


@dataclass
class ExportSettings:
    width: int = 0
    height: int = 0
    fps: float | None = None
    video_codec: str = "libx264"
    crf: int = 18
    preset: str = "medium"
    profile: str = ""
    pixel_format: str = "yuv420p"
    bitrate_kbps: int = 0
    audio_mode: str = "copy"
    audio_bitrate: str = "384k"
    audio_channels: int = 2
    audio_sample_rate: int = 48000
    faststart: bool = True
    burn_in_subtitles: bool = False
    subtitle_path: str = ""
    sharpen: float = 0.0
    reframe: Reframe | None = None
    color_primaries: str = ""
    color_trc: str = ""
    colorspace: str = ""
    encoder_override: str = ""
    export_preset: str = "original"
    extra_video_filters: list[str] = field(default_factory=list)
    extra_args: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "video_codec": self.video_codec,
            "crf": self.crf,
            "preset": self.preset,
            "profile": self.profile,
            "pixel_format": self.pixel_format,
            "bitrate_kbps": self.bitrate_kbps,
            "audio_mode": self.audio_mode,
            "audio_bitrate": self.audio_bitrate,
            "audio_channels": self.audio_channels,
            "audio_sample_rate": self.audio_sample_rate,
            "faststart": self.faststart,
            "burn_in_subtitles": self.burn_in_subtitles,
            "subtitle_path": self.subtitle_path,
            "sharpen": self.sharpen,
            "reframe": self.reframe.to_dict() if self.reframe else None,
            "color_primaries": self.color_primaries,
            "color_trc": self.color_trc,
            "colorspace": self.colorspace,
            "encoder_override": self.encoder_override,
            "export_preset": self.export_preset,
            "extra_video_filters": list(self.extra_video_filters),
            "extra_args": list(self.extra_args),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ExportSettings":
        values = copy.deepcopy(payload or {})
        raw_reframe = values.get("reframe")
        values["reframe"] = Reframe.from_dict(raw_reframe)
        if values.get("fps") in ("", "original", None):
            values["fps"] = None
        else:
            values["fps"] = float(values["fps"])
        known = {item.name for item in cls.__dataclass_fields__.values()}
        return cls(**{key: value for key, value in values.items() if key in known})

    def resolution_filter(self) -> str:
        if self.width > 0 and self.height > 0:
            return f"scale={int(self.width)}:{int(self.height)}:flags=lanczos,setsar=1"
        return ""


YOUTUBE_PRESET = ExportSettings(
    export_preset="youtube",
    width=0,
    height=0,
    fps=None,
    video_codec="libx264",
    crf=18,
    preset="medium",
    profile="high",
    pixel_format="yuv420p",
    audio_mode="aac",
    audio_bitrate="384k",
    audio_channels=2,
    audio_sample_rate=48000,
    faststart=True,
    burn_in_subtitles=False,
    color_primaries="bt709",
    color_trc="bt709",
    colorspace="bt709",
)

EXPORT_PRESETS: dict[str, ExportSettings] = {
    "original": ExportSettings(export_preset="original"),
    "youtube": YOUTUBE_PRESET,
    "1080p": ExportSettings(export_preset="1080p", width=1920, height=1080),
    "1440p": ExportSettings(export_preset="1440p", width=2560, height=1440),
    "4k": ExportSettings(export_preset="4k", width=3840, height=2160),
    "8k": ExportSettings(export_preset="8k", width=7680, height=4320),
    "portrait_1080p": ExportSettings(export_preset="portrait_1080p", width=1080, height=1920),
    "landscape_1080p": ExportSettings(export_preset="landscape_1080p", width=1920, height=1080),
    "square_1080p": ExportSettings(export_preset="square_1080p", width=1080, height=1080),
    "custom": ExportSettings(export_preset="custom", width=1920, height=1080),
}


def preset(name: str) -> ExportSettings:
    try:
        return replace(copy.deepcopy(EXPORT_PRESETS[name]))
    except KeyError as exc:
        raise KeyError(f"Unknown export preset: {name}") from exc


def resolve_video_codec(settings: ExportSettings) -> str:
    override = (settings.encoder_override or "").strip()
    if override:
        key = settings.video_codec.lower()
        family = "hevc" if "265" in key or "hevc" in key else ("av1" if "av1" in key else "h264")
        mapped = HARDWARE_ENCODERS.get(family, {}).get(override.lower())
        if mapped:
            return mapped
        raise ExportSourceError(f"Hardware encoder not available for {settings.video_codec}: {override}")
    return settings.video_codec


def _escape_filter_path(path: str) -> str:
    return (
        str(path)
        .replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("[", "\\[")
        .replace("]", "\\]")
        .replace(",", "\\,")
    )


def _time_expression(values: list[tuple[float, float]], variable: str = "t") -> str:
    ordered = sorted(values, key=lambda item: item[0])
    if len(ordered) == 1:
        return f"{ordered[0][1]:.8f}"
    segments = []
    for (t0, v0), (t1, v1) in zip(ordered, ordered[1:]):
        progress = f"(({variable}-{t0:.6f})/{max(1e-6, t1 - t0):.6f})"
        segments.append(f"({v0:.8f}+({v1 - v0:.8f})*{progress})")
    expr = segments[-1]
    for index in range(len(segments) - 2, -1, -1):
        expr = f"if(lt({variable},{ordered[index + 1][0]:.6f}),{segments[index]},{expr})"
    expr = f"if(lt({variable},{ordered[0][0]:.6f}),{ordered[0][1]:.8f},{expr})"
    expr = f"if(gt({variable},{ordered[-1][0]:.6f}),{ordered[-1][1]:.8f},{expr})"
    return expr
def _reframe_filter(
    reframe: Reframe,
    width: int,
    height: int,
    *,
    source_width: int = 0,
    source_height: int = 0,
    source_fps: float = 0.0,
) -> str:
    if reframe.keyframes:
        out_w = int(width or source_width)
        out_h = int(height or source_height)
        if out_w <= 0 or out_h <= 0:
            raise ExportSourceError(
                "Keyframed reframe requires output or source dimensions"
            )
        scales = [(k.time, max(1.0, k.scale)) for k in reframe.keyframes]
        cxs = [(k.time, k.center_x) for k in reframe.keyframes]
        cys = [(k.time, k.center_y) for k in reframe.keyframes]
        scale_expr = _time_expression(scales, "time")
        cx_expr = _time_expression(cxs, "time")
        cy_expr = _time_expression(cys, "time")
        z_expr = f"max(1\\,{scale_expr})"
        x_expr = f"max(0\\,min(iw-iw/zoom\\,iw*({cx_expr})-iw/zoom/2))"
        y_expr = f"max(0\\,min(ih-ih/zoom\\,ih*({cy_expr})-ih/zoom/2))"
        fps = float(source_fps or 25.0)
        return (
            f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d=1:"
            f"s={out_w}x{out_h}:fps={fps:.6f},setsar=1"
        )
    scale_expr = f"{max(1.0, reframe.scale):.8f}"
    cx_expr = f"{reframe.center_x:.8f}"
    cy_expr = f"{reframe.center_y:.8f}"
    w_expr = f"iw/({scale_expr})"
    h_expr = f"ih/({scale_expr})"
    x_expr = f"max(0\\,min(iw-ow\\,iw*({cx_expr})-ow/2))"
    y_expr = f"max(0\\,min(ih-oh\\,ih*({cy_expr})-oh/2))"
    crop = f"crop=w='{w_expr}':h='{h_expr}':x='{x_expr}':y='{y_expr}'"
    if width > 0 and height > 0:
        return crop + f",scale={int(width)}:{int(height)}:flags=lanczos,setsar=1"
    return crop
def build_video_filters(
    settings: ExportSettings,
    *,
    burn_in: bool | None = None,
    source_width: int = 0,
    source_height: int = 0,
    source_fps: float = 0.0,
) -> list[str]:
    filters: list[str] = []
    if settings.reframe is not None:
        filters.append(
            _reframe_filter(
                settings.reframe,
                settings.width,
                settings.height,
                source_width=source_width,
                source_height=source_height,
                source_fps=source_fps,
            )
        )
    elif settings.width > 0 and settings.height > 0:
        filters.append(
            f"scale={int(settings.width)}:{int(settings.height)}:flags=lanczos,setsar=1"
        )
    if settings.sharpen > 0:
        filters.append(f"unsharp=5:5:{float(settings.sharpen):.4f}:3:3")
    burn = settings.burn_in_subtitles if burn_in is None else bool(burn_in)
    if burn:
        if not settings.subtitle_path or not Path(settings.subtitle_path).is_file():
            raise ExportSourceError("Subtitle burn-in requires an existing subtitle file")
        filters.append(f"subtitles='{_escape_filter_path(settings.subtitle_path)}'")
    filters.extend(item for item in settings.extra_video_filters if item)
    return filters


def build_export_command(
    source: MediaRef,
    settings: ExportSettings,
    output_path: str | Path,
    *,
    duration: float = 0.0,
    source_width: int = 0,
    source_height: int = 0,
    source_fps: float = 0.0,
) -> list[str]:
    if source.role is not MediaRole.ORIGINAL:
        raise ExportSourceError("Exports must use the authoritative original source, not a proxy")
    if not source.path:
        raise ExportSourceError("Export source path is required")
    ffmpeg = resolve_tool("ffmpeg")
    command = [
        ffmpeg,
        "-hide_banner",
        "-nostdin",
        "-y",
        "-i",
        str(source.path),
    ]
    filters = build_video_filters(
        settings,
        source_width=source_width,
        source_height=source_height,
        source_fps=source_fps,
    )
    if filters:
        command.extend(["-vf", ",".join(filters)])
    if settings.fps and settings.fps > 0:
        command.extend(["-r", f"{settings.fps:.6f}"])
    codec = resolve_video_codec(settings)
    command.extend(["-c:v", codec])
    if settings.profile and not settings.encoder_override:
        command.extend(["-profile:v", settings.profile])
    if settings.bitrate_kbps > 0:
        command.extend(["-b:v", f"{int(settings.bitrate_kbps)}k"])
    else:
        command.extend(["-crf", str(int(settings.crf))])
    command.extend(["-preset", settings.preset, "-pix_fmt", settings.pixel_format])
    if settings.color_primaries:
        command.extend(["-color_primaries", settings.color_primaries])
    if settings.color_trc:
        command.extend(["-color_trc", settings.color_trc])
    if settings.colorspace:
        command.extend(["-colorspace", settings.colorspace])
    if settings.audio_mode == "copy":
        command.extend(["-c:a", "copy"])
    elif settings.audio_mode == "aac":
        command.extend(
            [
                "-c:a",
                "aac",
                "-b:a",
                settings.audio_bitrate,
                "-ac",
                str(int(settings.audio_channels)),
                "-ar",
                str(int(settings.audio_sample_rate)),
            ]
        )
    else:
        command.append("-an")
    command.extend(["-sn", "-map", "0:v:0"])
    if settings.audio_mode != "none":
        command.extend(["-map", "0:a:0?"])
    if settings.faststart:
        command.extend(["-movflags", "+faststart"])
    command.extend(["-progress", "pipe:1", "-nostats"])
    command.extend(settings.extra_args)
    command.append(str(output_path))
    return command


def run_export(
    command: list[str],
    *,
    duration: float = 0.0,
    on_progress: Callable[[ExportProgress], None] | None = None,
    cancel_event: threading.Event | None = None,
    timeout: float | None = None,
) -> Path:
    output_path = Path(command[-1])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
    )
    started = time.monotonic()
    cancelled = False
    stderr = ""
    try:
        assert process.stdout is not None
        for line in process.stdout:
            if cancel_event is not None and cancel_event.is_set():
                cancelled = True
                process.terminate()
                break
            if timeout is not None and time.monotonic() - started > timeout:
                process.kill()
                raise ExportError("Export timed out")
            stripped = line.strip()
            if not stripped or on_progress is None:
                continue
            if stripped.startswith("out_time_us=") or stripped.startswith("out_time_ms="):
                try:
                    seconds = int(stripped.split("=", 1)[1]) / 1_000_000.0
                except ValueError:
                    seconds = 0.0
                percent = min(99.9, seconds / duration * 100.0) if duration > 0 else 0.0
                on_progress(ExportProgress("encoding", percent, seconds))
        process.wait(timeout=timeout)
        if process.stderr is not None:
            stderr = process.stderr.read()
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
    if cancelled:
        output_path.unlink(missing_ok=True)
        raise ExportCancelled("Export cancelled")
    if process.returncode != 0:
        output_path.unlink(missing_ok=True)
        message = stderr.strip().splitlines()[-1] if stderr.strip() else f"FFmpeg exited with {process.returncode}"
        raise ExportError(f"Export failed: {message}")
    if on_progress is not None:
        on_progress(ExportProgress("complete", 100.0))
    return output_path

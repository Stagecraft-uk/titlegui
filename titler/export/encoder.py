"""Export pipeline.

Exports always encode from the authoritative original source. Proxy media is
rejected by the command builder so preview artefacts can never leak into a
delivered file.
"""

from __future__ import annotations

import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from ..media.ffmpeg import resolve_tool
from ..media.models import MediaRef, MediaRole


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


@dataclass
class ExportSettings:
    width: int = 0
    height: int = 0
    fps: float | None = None
    video_codec: str = "libx264"
    crf: int = 18
    preset: str = "medium"
    pixel_format: str = "yuv420p"
    audio_mode: str = "copy"
    burn_in_subtitles: bool = False
    subtitle_path: str = ""
    extra_video_filters: list[str] = field(default_factory=list)
    extra_args: list[str] = field(default_factory=list)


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


def build_video_filters(
    settings: ExportSettings,
    *,
    burn_in: bool | None = None,
) -> list[str]:
    filters: list[str] = []
    if settings.width > 0 and settings.height > 0:
        filters.append(
            f"scale={int(settings.width)}:{int(settings.height)}:flags=lanczos,setsar=1"
        )
    burn = settings.burn_in_subtitles if burn_in is None else bool(burn_in)
    if burn:
        if not settings.subtitle_path or not Path(settings.subtitle_path).is_file():
            raise ExportSourceError(
                "Subtitle burn-in requires an existing subtitle file"
            )
        filters.append(f"subtitles='{_escape_filter_path(settings.subtitle_path)}'")
    filters.extend(item for item in settings.extra_video_filters if item)
    return filters


def build_export_command(
    source: MediaRef,
    settings: ExportSettings,
    output_path: str | Path,
    *,
    duration: float = 0.0,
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
    filters = build_video_filters(settings)
    if filters:
        command.extend(["-vf", ",".join(filters)])
    if settings.fps and settings.fps > 0:
        command.extend(["-r", f"{settings.fps:.6f}"])
    command.extend(
        [
            "-c:v",
            settings.video_codec,
            "-crf",
            str(int(settings.crf)),
            "-preset",
            settings.preset,
            "-pix_fmt",
            settings.pixel_format,
        ]
    )
    if settings.audio_mode == "copy":
        command.extend(["-c:a", "copy"])
    elif settings.audio_mode == "aac":
        command.extend(["-c:a", "aac", "-b:a", "192k"])
    else:
        command.append("-an")
    command.extend(["-sn", "-map", "0:v:0"])
    if settings.audio_mode != "none":
        command.extend(["-map", "0:a:0?"])
    command.extend(["-movflags", "+faststart", "-progress", "pipe:1", "-nostats"])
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
        stderr = process.stderr.read() if process.stderr else ""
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

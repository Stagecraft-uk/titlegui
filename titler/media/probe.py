# SPDX-License-Identifier: GPL-3.0-or-later
"""Native media probing via ffprobe."""

from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path
from typing import Any

from .ffmpeg import MediaToolError, resolve_tool, run_json
from .models import MediaInfo, MediaKind, media_kind_for_path


def _parse_rate(value: Any) -> float:
    text = str(value or "").strip()
    if not text or text in {"0/0", "N/A"}:
        return 0.0
    try:
        if "/" in text:
            rate = Fraction(text)
            return float(rate) if rate.denominator else 0.0
        return float(text)
    except (ValueError, ZeroDivisionError):
        return 0.0


def _float(value: Any, default: float = 0.0) -> float:
    try:
        if value in (None, "", "N/A"):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _rotation(stream: dict[str, Any]) -> int:
    for item in stream.get("side_data_list") or []:
        if not isinstance(item, dict):
            continue
        if "rotation" in item:
            try:
                return int(round(float(item["rotation"])))
            except (TypeError, ValueError):
                pass
    tags = stream.get("tags") or {}
    try:
        return int(round(float(tags.get("rotate", 0))))
    except (TypeError, ValueError):
        return 0


def probe_media(path: str, *, ffprobe: str | None = None) -> MediaInfo:
    source = Path(path)
    if not source.is_file():
        raise MediaToolError(f"Media file not found: {path}")
    tool = ffprobe or resolve_tool("ffprobe")
    payload = run_json(
        [
            tool,
            "-hide_banner",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            "-i",
            str(source),
        ],
        timeout=30.0,
    )
    streams = payload.get("streams") or []
    format_info = payload.get("format") or {}
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    hint = media_kind_for_path(str(source))
    duration = _float(format_info.get("duration"), 0.0)
    if video is None and audio is not None:
        return MediaInfo(
            path=str(source.resolve()),
            kind=MediaKind.AUDIO,
            duration=duration,
            audio_codec=str(audio.get("codec_name", "")),
            has_audio=True,
            start_time=_float(format_info.get("start_time"), 0.0),
        )
    if video is None:
        raise MediaToolError(f"No media stream found in: {path}")
    width = int(video.get("width") or 0)
    height = int(video.get("height") or 0)
    codec = str(video.get("codec_name", ""))
    avg_fps = _parse_rate(video.get("avg_frame_rate"))
    r_fps = _parse_rate(video.get("r_frame_rate"))
    fps = avg_fps or r_fps
    frame_count = 0
    for key in ("nb_frames",):
        try:
            frame_count = int(video.get(key) or 0)
        except (TypeError, ValueError):
            frame_count = 0
    rotation = _rotation(video)
    vfr = bool(avg_fps and r_fps and abs(avg_fps - r_fps) / max(avg_fps, 1e-9) > 0.01)
    still_codecs = {"png", "mjpeg", "webp", "bmp", "tiff", "gif", "jpeg2000"}
    image = hint is MediaKind.IMAGE or (
        duration <= 0.0 and ("duration" not in video or video.get("duration") in (None, "N/A"))
        and codec in still_codecs
    )
    kind = MediaKind.IMAGE if image else (MediaKind.VIDEO if duration > 0 or codec else MediaKind.UNKNOWN)
    return MediaInfo(
        path=str(source.resolve()),
        kind=kind,
        width=width,
        height=height,
        duration=0.0 if image else duration,
        fps=0.0 if image else fps,
        frame_count=1 if image else frame_count,
        video_codec=codec,
        pixel_format=str(video.get("pix_fmt", "")),
        audio_codec=str(audio.get("codec_name", "")) if audio else "",
        has_audio=audio is not None,
        start_time=_float(format_info.get("start_time"), 0.0),
        variable_frame_rate=vfr,
        rotation=rotation,
        extra={
            "format_name": str(format_info.get("format_name", "")),
            "avg_frame_rate": str(video.get("avg_frame_rate", "")),
            "r_frame_rate": str(video.get("r_frame_rate", "")),
        },
    )


def frame_timestamps(
    path: str, *, ffprobe: str | None = None, limit: int | None = None
) -> list[float]:
    if not Path(path).is_file():
        raise MediaToolError(f"Media file not found: {path}")
    tool = ffprobe or resolve_tool("ffprobe")
    command = [
        tool,
        "-hide_banner",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "frame=best_effort_timestamp_time,pkt_duration_time",
        "-of",
        "json",
    ]
    if limit is not None:
        command.extend(["-read_intervals", f"%+{int(limit)}"])
    command.extend(["-i", str(path)])
    payload = run_json(command, timeout=120.0)
    times: list[float] = []
    for frame in payload.get("frames") or []:
        if not isinstance(frame, dict):
            continue
        value = frame.get("best_effort_timestamp_time")
        if value in (None, "", "N/A"):
            value = frame.get("pts_time")
        if value in (None, "", "N/A"):
            continue
        try:
            times.append(float(value))
        except (TypeError, ValueError):
            continue
    return times


def detect_variable_frame_rate(timestamps: list[float], tolerance: float = 0.02) -> bool:
    if len(timestamps) < 4:
        return False
    deltas = [b - a for a, b in zip(timestamps, timestamps[1:]) if b > a]
    if len(deltas) < 3:
        return False
    ordered = sorted(deltas)
    median = ordered[len(ordered) // 2]
    if median <= 0:
        return False
    return any(abs(delta - median) / median > tolerance for delta in deltas)


def probe_frame_times(path: str, *, ffprobe: str | None = None) -> tuple[list[float], bool]:
    times = frame_timestamps(path, ffprobe=ffprobe)
    return times, detect_variable_frame_rate(times)

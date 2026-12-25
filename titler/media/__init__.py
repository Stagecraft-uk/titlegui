# SPDX-License-Identifier: GPL-3.0-or-later
from .ffmpeg import MediaToolError, resolve_tool, run_command, run_json
from .hardware import AccelerationSelection, select_hardware_backend
from .models import MediaInfo, MediaKind, MediaRef, MediaRole, media_kind_for_path
from .proxy import (
    FrameTimeMap,
    ProxyCancelled,
    ProxyError,
    ProxyManager,
    ProxyManifest,
    ProxyProgress,
    ProxyResult,
    auto_quality,
    build_proxy_command,
    source_fingerprint,
    target_dimensions,
)
from .probe import (
    detect_variable_frame_rate,
    frame_timestamps,
    probe_frame_times,
    probe_media,
)

__all__ = [
    "AccelerationSelection",
    "FrameTimeMap",
    "MediaInfo",
    "MediaKind",
    "MediaRef",
    "MediaRole",
    "MediaToolError",
    "ProxyCancelled",
    "ProxyError",
    "ProxyManager",
    "ProxyManifest",
    "ProxyProgress",
    "ProxyResult",
    "auto_quality",
    "build_proxy_command",
    "source_fingerprint",
    "target_dimensions",
    "detect_variable_frame_rate",
    "frame_timestamps",
    "media_kind_for_path",
    "probe_frame_times",
    "probe_media",
    "resolve_tool",
    "run_command",
    "run_json",
    "select_hardware_backend",
]

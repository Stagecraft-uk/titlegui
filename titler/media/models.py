# SPDX-License-Identifier: GPL-3.0-or-later
"""Typed media information models shared by media, playback and export."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class MediaKind(str, Enum):
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    UNKNOWN = "unknown"


class MediaRole(str, Enum):
    ORIGINAL = "original"
    PROXY = "proxy"
    CACHE = "cache"


@dataclass(frozen=True)
class MediaInfo:
    path: str
    kind: MediaKind
    width: int = 0
    height: int = 0
    duration: float = 0.0
    fps: float = 0.0
    frame_count: int = 0
    video_codec: str = ""
    pixel_format: str = ""
    audio_codec: str = ""
    has_audio: bool = False
    start_time: float = 0.0
    variable_frame_rate: bool = False
    rotation: int = 0
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def display_width(self) -> int:
        return self.height if abs(self.rotation) % 180 == 90 else self.width

    @property
    def display_height(self) -> int:
        return self.width if abs(self.rotation) % 180 == 90 else self.height

    @property
    def is_portrait(self) -> bool:
        return self.display_height > self.display_width

    @property
    def aspect_ratio(self) -> float:
        if not self.display_height:
            return 0.0
        return self.display_width / float(self.display_height)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["kind"] = self.kind.value
        return payload

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "MediaInfo":
        values = dict(payload)
        values["kind"] = MediaKind(values.get("kind", "unknown"))
        return cls(**values)


@dataclass(frozen=True)
class MediaRef:
    path: str
    role: MediaRole = MediaRole.ORIGINAL
    fingerprint: str = ""

    def __post_init__(self) -> None:
        if not self.path:
            raise ValueError("MediaRef path is required")

    @property
    def is_original(self) -> bool:
        return self.role is MediaRole.ORIGINAL

    def exists(self) -> bool:
        return Path(self.path).is_file()


def media_kind_for_path(path: str) -> MediaKind:
    suffix = Path(path).suffix.lower()
    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif"}:
        return MediaKind.IMAGE
    if suffix in {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".ts", ".mts", ".m2ts"}:
        return MediaKind.VIDEO
    if suffix in {".wav", ".mp3", ".flac", ".aac", ".m4a", ".ogg", ".opus"}:
        return MediaKind.AUDIO
    return MediaKind.UNKNOWN

# SPDX-License-Identifier: GPL-3.0-or-later
"""Persistent application settings.

The settings file holds application preferences only. Project content is
stored separately in the versioned project format.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from ..platform.paths import AppPaths


class PreviewQuality(str, Enum):
    AUTO = "auto"
    ORIGINAL = "original"
    P360 = "360p"
    P540 = "540p"
    P720 = "720p"
    P1080 = "1080p"

    @classmethod
    def from_value(cls, value: str | "PreviewQuality") -> "PreviewQuality":
        if isinstance(value, cls):
            return value
        try:
            return cls(str(value).strip().lower())
        except ValueError as exc:
            raise ValueError(f"Unsupported preview quality: {value!r}") from exc


@dataclass
class Settings:
    preview_quality: PreviewQuality = PreviewQuality.AUTO
    cache_limit_gb: float = 20.0
    proxy_gop: int = 12
    proxy_preset: str = "ultrafast"
    proxy_crf: int = 23
    hardware_acceleration: str = "auto"
    screenshot_dir: str = ""
    recent_projects: list[str] = field(default_factory=list)
    subtitle_burn_in: bool = False
    ui_layout: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["preview_quality"] = self.preview_quality.value
        return payload

    @classmethod
    def from_dict(cls, payload: dict[str, Any] | None) -> "Settings":
        if not isinstance(payload, dict):
            return cls()
        known = {item.name for item in cls.__dataclass_fields__.values()}
        values = {key: value for key, value in payload.items() if key in known}
        if "preview_quality" in values:
            values["preview_quality"] = PreviewQuality.from_value(values["preview_quality"])
        return cls(**values)

    @property
    def cache_limit_bytes(self) -> int:
        return max(0, int(float(self.cache_limit_gb) * (1024 ** 3)))


def settings_path(paths: AppPaths) -> Path:
    return paths.config_dir / "settings.json"


def load_settings(paths: AppPaths) -> Settings:
    path = settings_path(paths)
    if not path.is_file():
        return Settings()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Settings()
    return Settings.from_dict(payload)


def save_settings(paths: AppPaths, settings: Settings) -> Path:
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    path = settings_path(paths)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(settings.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return path

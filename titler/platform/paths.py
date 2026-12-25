# SPDX-License-Identifier: GPL-3.0-or-later
"""Filesystem locations and environment configuration for Titler.

Only ``TITLER_*`` environment variables are recognised. Existing TitleGUI
locations are deliberately not consulted implicitly; ``titler migrate``
performs an explicit migration instead.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "Titler"


def _env(name: str) -> str:
    return os.environ.get(f"TITLER_{name}", "").strip()


def _platform_base(kind: str) -> Path:
    home = Path.home()
    if sys.platform == "darwin":
        if kind == "config":
            return home / "Library" / "Application Support" / APP_NAME / "config"
        if kind == "cache":
            return home / "Library" / "Caches" / APP_NAME
        return home / "Library" / "Application Support" / APP_NAME
    if sys.platform.startswith("win"):
        if kind == "config":
            base = Path(os.environ.get("APPDATA") or home / "AppData" / "Roaming")
        elif kind == "cache":
            base = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
        else:
            base = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
        return base / APP_NAME
    if kind == "config":
        base = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
        return base / "titler"
    if kind == "cache":
        base = Path(os.environ.get("XDG_CACHE_HOME") or home / ".cache")
        return base / "titler"
    base = Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")
    return base / "titler"


def config_dir() -> Path:
    override = _env("CONFIG_DIR")
    return Path(os.path.abspath(os.path.expanduser(override))) if override else _platform_base("config")


def data_dir() -> Path:
    override = _env("DATA_DIR")
    return Path(os.path.abspath(os.path.expanduser(override))) if override else _platform_base("data")


def cache_dir() -> Path:
    override = _env("CACHE_DIR")
    return Path(os.path.abspath(os.path.expanduser(override))) if override else _platform_base("cache")


def package_root() -> Path:
    return Path(__file__).resolve().parents[2]


def asset_path(*parts: str) -> Path:
    return package_root().joinpath("assets", *parts)


@dataclass(frozen=True)
class AppPaths:
    config_dir: Path
    data_dir: Path
    cache_dir: Path
    projects_dir: Path
    models_dir: Path
    processed_dir: Path
    proxies_dir: Path
    thumbnails_dir: Path
    waveforms_dir: Path
    overlays_dir: Path
    logs_dir: Path

    @classmethod
    def discover(cls) -> "AppPaths":
        cfg = config_dir()
        data = data_dir()
        cache = cache_dir()
        return cls(
            config_dir=cfg,
            data_dir=data,
            cache_dir=cache,
            projects_dir=data / "projects",
            models_dir=data / "models",
            processed_dir=data / "processed",
            proxies_dir=cache / "proxies",
            thumbnails_dir=cache / "thumbnails",
            waveforms_dir=cache / "waveforms",
            overlays_dir=cache / "overlays",
            logs_dir=cache / "logs",
        )

    def ensure(self) -> "AppPaths":
        for directory in (
            self.config_dir,
            self.data_dir,
            self.cache_dir,
            self.projects_dir,
            self.models_dir,
            self.processed_dir,
            self.proxies_dir,
            self.thumbnails_dir,
            self.waveforms_dir,
            self.overlays_dir,
            self.logs_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)
        return self

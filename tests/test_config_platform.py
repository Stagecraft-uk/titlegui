from __future__ import annotations

import json
import os
from pathlib import Path

from titler.core.config import PreviewQuality, Settings, load_settings, save_settings
from titler.platform.capabilities import discover_capabilities
from titler.platform.paths import AppPaths, cache_dir, config_dir, data_dir


def test_only_titler_env_vars_are_used(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("TITLEGUI_DATA_DIR", str(tmp_path / "legacy-data"))
    monkeypatch.setenv("TITLEGUI_CONFIG_DIR", str(tmp_path / "legacy-config"))
    monkeypatch.delenv("TITLER_DATA_DIR", raising=False)
    monkeypatch.delenv("TITLER_CONFIG_DIR", raising=False)
    assert "titlegui" not in str(data_dir()).lower()
    assert "titlegui" not in str(config_dir()).lower()
    monkeypatch.setenv("TITLER_DATA_DIR", str(tmp_path / "new-data"))
    monkeypatch.setenv("TITLER_CONFIG_DIR", str(tmp_path / "new-config"))
    monkeypatch.setenv("TITLER_CACHE_DIR", str(tmp_path / "new-cache"))
    paths = AppPaths.discover().ensure()
    assert paths.data_dir == tmp_path / "new-data"
    assert paths.config_dir == tmp_path / "new-config"
    assert paths.cache_dir == tmp_path / "new-cache"
    assert cache_dir() == tmp_path / "new-cache"
    assert paths.proxies_dir == tmp_path / "new-cache" / "proxies"
    assert paths.projects_dir == tmp_path / "new-data" / "projects"


def test_settings_round_trip_and_validation(tmp_path: Path) -> None:
    paths = AppPaths.discover()
    paths = AppPaths(
        config_dir=tmp_path / "config",
        data_dir=tmp_path / "data",
        cache_dir=tmp_path / "cache",
        projects_dir=tmp_path / "data" / "projects",
        models_dir=tmp_path / "data" / "models",
        processed_dir=tmp_path / "data" / "processed",
        proxies_dir=tmp_path / "cache" / "proxies",
        thumbnails_dir=tmp_path / "cache" / "thumbnails",
        waveforms_dir=tmp_path / "cache" / "waveforms",
        overlays_dir=tmp_path / "cache" / "overlays",
        logs_dir=tmp_path / "cache" / "logs",
    )
    settings = Settings(preview_quality=PreviewQuality.P720, cache_limit_gb=2.5, proxy_gop=8)
    path = save_settings(paths, settings)
    assert path.is_file()
    loaded = load_settings(paths)
    assert loaded.preview_quality is PreviewQuality.P720
    assert loaded.cache_limit_bytes == int(2.5 * 1024 ** 3)
    assert loaded.proxy_gop == 8
    assert loaded.subtitle_burn_in is False
    for quality in ("auto", "original", "360p", "540p", "720p", "1080p"):
        assert PreviewQuality.from_value(quality).value == quality


def test_settings_corrupt_file_falls_back_to_defaults(tmp_path: Path) -> None:
    paths = AppPaths.discover()
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    (paths.config_dir / "settings.json").write_text("{not-json", encoding="utf-8")
    assert load_settings(paths).preview_quality is PreviewQuality.AUTO


def test_capability_discovery_is_runtime_based() -> None:
    caps = discover_capabilities()
    names = [backend.name for backend in caps.backends]
    assert "software" in names
    assert caps.tools["ffmpeg"].available
    assert caps.backend("software") is not None and caps.backend("software").available
    assert caps.qt_available in (True, False)
    assert "software" in caps.default_backend_names()
    serialized = json.dumps(caps.default_backend_names())
    assert "renderD128" not in serialized

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest

from titler.cache.store import CacheStore
from titler.core.config import PreviewQuality
from titler.media.probe import probe_media
from titler.media.proxy import (
    ProxyCancelled,
    ProxyManager,
    auto_quality,
    source_fingerprint,
    target_dimensions,
)

from .conftest import make_video


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_target_dimensions_preserve_aspect_for_all_orientations() -> None:
    assert target_dimensions(1920, 1080, PreviewQuality.P360) == (640, 360)
    assert target_dimensions(1080, 1920, PreviewQuality.P360) == (360, 640)
    assert target_dimensions(1000, 1000, PreviewQuality.P360) == (360, 360)
    assert target_dimensions(1000, 500, PreviewQuality.P360) == (720, 360)
    assert target_dimensions(300, 200, PreviewQuality.P360) == (300, 200)
    assert target_dimensions(1080, 1920, PreviewQuality.P1080) == (1080, 1920)
    assert target_dimensions(7680, 4320, PreviewQuality.P540) == (960, 540)
    assert target_dimensions(4320, 7680, PreviewQuality.P540) == (540, 960)
    assert auto_quality(7680, 4320) is PreviewQuality.P540
    assert auto_quality(3840, 2160) is PreviewQuality.P720
    assert auto_quality(1920, 1080) is PreviewQuality.P720
    assert auto_quality(320, 240) is PreviewQuality.ORIGINAL


def test_probe_media_reports_video_metadata(sample_video: Path) -> None:
    info = probe_media(str(sample_video))
    assert info.kind.value == "video"
    assert (info.width, info.height) == (1280, 720)
    assert info.duration == pytest.approx(2.0, abs=0.25)
    assert info.fps == pytest.approx(25.0, abs=0.5)
    assert info.has_audio
    assert info.audio_codec


def test_proxy_is_persistent_cached_and_source_authoritative(
    tmp_path: Path, sample_video: Path
) -> None:
    source_hash = file_hash(sample_video)
    store = CacheStore(tmp_path / "cache").ensure()
    manager = ProxyManager(store, gop=8)
    progress = []
    result = manager.ensure_proxy(
        sample_video, PreviewQuality.P360, on_progress=progress.append
    )
    assert not result.cache_hit
    assert Path(result.path).is_file()
    assert result.manifest.target_width == 640
    assert result.manifest.target_height == 360
    assert result.manifest.gop == 8
    assert source_fingerprint(sample_video) == result.manifest.source_fingerprint
    assert any(event.stage == "complete" for event in progress)
    assert any(event.stage == "encoding" for event in progress)
    assert file_hash(sample_video) == source_hash

    proxy_hash = file_hash(Path(result.path))
    second = manager.ensure_proxy(sample_video, PreviewQuality.P360)
    assert second.cache_hit
    assert second.path == result.path
    assert file_hash(Path(result.path)) == proxy_hash

    mapping = manager.frame_time_map(second)
    assert mapping.source_times
    assert len(mapping.source_times) == len(mapping.proxy_times)
    mapped = mapping.proxy_time_for_source(1.0)
    assert mapped == pytest.approx(1.0, abs=0.2)
    assert (Path(result.path).parent / "frame_index.json").is_file()

    manifest_data = json.loads((Path(result.path).parent / "manifest.json").read_text())
    assert manifest_data["source_fingerprint"] == result.manifest.source_fingerprint
    assert manifest_data["gop"] == 8


def test_proxy_cache_invalidates_when_source_changes(tmp_path: Path, sample_video: Path) -> None:
    manager = ProxyManager(tmp_path / "cache")
    first = manager.ensure_proxy(sample_video, PreviewQuality.P360)
    old_fingerprint = first.manifest.source_fingerprint
    replacement = make_video(tmp_path / "replacement.mp4", seconds=1.0)
    replacement.replace(sample_video)
    assert source_fingerprint(sample_video) != old_fingerprint
    second = manager.ensure_proxy(sample_video, PreviewQuality.P360)
    assert not second.cache_hit
    assert second.manifest.source_fingerprint != old_fingerprint
    assert second.path != first.path
    assert not manager.is_valid(sample_video, first)
    assert manager.is_valid(sample_video, second)


def test_proxy_original_selection_uses_source(tmp_path: Path, sample_video: Path) -> None:
    manager = ProxyManager(tmp_path / "cache")
    result = manager.ensure_proxy(sample_video, PreviewQuality.ORIGINAL)
    assert result.from_original
    assert Path(result.path) == sample_video.resolve()
    assert result.cache_hit is False


def test_proxy_cancellation_reports_cleanly(tmp_path: Path, sample_video: Path) -> None:
    import threading

    manager = ProxyManager(tmp_path / "cache")
    cancel = threading.Event()

    def on_progress(event):
        if event.stage == "encoding":
            cancel.set()

    with pytest.raises(ProxyCancelled):
        manager.ensure_proxy(
            sample_video,
            PreviewQuality.P360,
            on_progress=on_progress,
            cancel_event=cancel,
        )
    leftovers = list((tmp_path / "cache" / "proxies").rglob("*.mp4"))
    assert leftovers == []

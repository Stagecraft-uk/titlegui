from __future__ import annotations

import time
from pathlib import Path

from titler.core.config import PreviewQuality
from titler.media.proxy import ProxyManager
from titler.playback import PlaybackEngine, find_libmpv


def _wait_for_position(engine: PlaybackEngine, minimum: float, timeout: float = 4.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if engine.source_position() >= minimum:
            return
        time.sleep(0.03)
    raise AssertionError(f"playback did not reach {minimum}s")


def test_libmpv_is_available_and_renders_unified_av(sample_video: Path) -> None:
    assert find_libmpv()
    with PlaybackEngine(audio_output="null", hwdec="no") as engine:
        state = engine.open(str(sample_video))
        assert state.backend == "LibMpvBackend"
        assert state.duration > 1.0
        assert state.width == 1280 and state.height == 720
        engine.pause()
        time.sleep(0.25)
        first = engine.render(320, 180)
        assert max(first.data) > 0
        engine.seek(1.0)
        time.sleep(0.25)
        second = engine.render(320, 180)
        assert second.position >= 0.8
        assert second.data != first.data
        assert max(second.data) > 0
        engine.play()
        start = engine.source_position()
        _wait_for_position(engine, start + 0.25)
        third = engine.render(320, 180)
        assert engine.source_position() > start
        assert third.data != second.data or third.position > second.position
        engine.pause()
        assert engine.is_paused()


def test_playback_uses_persistent_proxy_and_maps_source_time(
    tmp_path: Path, sample_video: Path
) -> None:
    manager = ProxyManager(tmp_path / "cache")
    with PlaybackEngine(audio_output="null", hwdec="no") as engine:
        state = engine.open_with_proxy(
            str(sample_video), manager, PreviewQuality.P360
        )
        assert state.using_proxy
        assert state.playback_path != state.source_path
        assert Path(state.playback_path).is_file()
        assert engine._backend is not None
        assert engine._backend.width() == 640
        assert engine._backend.height() == 360
        engine.pause()
        engine.seek(1.0)
        time.sleep(0.25)
        assert abs(engine.source_position() - 1.0) < 0.25
        frame = engine.render(320, 180)
        assert (frame.width, frame.height) == (320, 180)
        assert max(frame.data) > 0
    second_manager = ProxyManager(tmp_path / "cache")
    cached = second_manager.ensure_proxy(sample_video, PreviewQuality.P360)
    assert cached.cache_hit

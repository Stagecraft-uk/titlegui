from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from titler.cache.store import CacheStore
from titler.core.config import PreviewQuality
from titler.export.encoder import ExportSettings, build_export_command, run_export
from titler.media.models import MediaRef, MediaRole
from titler.media.probe import probe_media
from titler.media.proxy import ProxyManager
from titler.playback import PlaybackEngine
from titler.render.compositor import composite_frame
from titler.render.models import LayerSpec, Reframe, RenderDocument

PORTRAIT_1080 = Path.home() / "Videos" / "she_i_am_a_young_girl_00004_.mp4"
PORTRAIT_4K = Path.home() / "Videos" / "bodh-2026-12-22_00002_-4k.mp4"
SOAK_SECONDS = max(4.0, float(os.environ.get("TITLER_SOAK_SECONDS", "6")))


def _require(path: Path) -> Path:
    if not path.is_file():
        pytest.skip(f"Production media not present: {path}")
    return path


@pytest.mark.real_media
def test_portrait_production_proxy_persistence_seek_and_live_edit(tmp_path: Path) -> None:
    source = _require(PORTRAIT_1080)
    manager = ProxyManager(CacheStore(tmp_path / "cache"), gop=12)
    first = manager.ensure_proxy(source, PreviewQuality.P360)
    assert not first.cache_hit and Path(first.path).is_file()
    second = manager.ensure_proxy(source, PreviewQuality.P360)
    assert second.cache_hit and second.path == first.path
    assert manager.is_valid(source, second)
    mapping = manager.frame_time_map(second)
    assert len(mapping.source_times) == len(mapping.proxy_times)
    with PlaybackEngine(audio_output="null") as engine:
        state = engine.open(
            str(source), proxy_result=second, frame_map=mapping
        )
        assert state.using_proxy
        assert state.duration == pytest.approx(149.8, abs=0.5)
        engine.pause()
        engine.seek(5.0)
        time.sleep(0.3)
        engine.play()
        start_time = time.monotonic()
        start_position = engine.source_position()
        frames = []
        while time.monotonic() - start_time < min(SOAK_SECONDS, 8.0):
            frame = engine.render(360, 640)
            assert max(frame.data) > 0
            frames.append(frame.data)
            document = RenderDocument(
                canvas_width=1080,
                canvas_height=1920,
                layers=[
                    LayerSpec(
                        id="live-title",
                        kind="text",
                        text="Live edit",
                        x=100,
                        y=300,
                        width=800,
                        height=200,
                        font_size=96,
                    )
                ],
                reframe=Reframe(scale=1.25, center_x=0.55, center_y=0.5),
            )
            image = __import__("PIL.Image", fromlist=["Image"]).frombytes(
                "RGBA", (frame.width, frame.height), frame.data
            )
            composed = composite_frame(image, document, engine.source_position(), max_size=(frame.width, frame.height))
            assert composed.size == (frame.width, frame.height)
            time.sleep(0.02)
        elapsed = time.monotonic() - start_time
        end_position = engine.source_position()
        assert end_position > start_position + min(SOAK_SECONDS, 8.0) * 0.75
        changed = sum(1 for a, b in zip(frames, frames[1:]) if a != b)
        assert changed >= max(1, len(frames) // 4)
        engine.pause()
        engine.seek(10.0)
        time.sleep(0.35)
        assert abs(engine.source_position() - 10.0) < 0.5
        print(f"real-media playback: {len(frames)} frames in {elapsed:.2f}s, position {end_position:.2f}s, changed {changed}")


@pytest.mark.real_media
def test_portrait_production_reframe_export_uses_original(tmp_path: Path) -> None:
    source = _require(PORTRAIT_1080)
    info = probe_media(str(source))
    output = tmp_path / "reframe_export.mp4"
    settings = ExportSettings(
        width=360,
        height=640,
        video_codec="libx264",
        preset="ultrafast",
        crf=30,
        audio_mode="none",
        reframe=Reframe(scale=1.5, center_x=0.5, center_y=0.45),
        sharpen=0.5,
        extra_args=["-t", "0.6"],
    )
    command = build_export_command(
        MediaRef(str(source), MediaRole.ORIGINAL),
        settings,
        output,
        duration=info.duration,
        source_width=info.width,
        source_height=info.height,
        source_fps=info.fps,
    )
    assert str(source) in command
    run_export(command, duration=info.duration, timeout=60)
    exported = probe_media(str(output))
    assert (exported.width, exported.height) == (360, 640)
    assert exported.width != 1088

from __future__ import annotations

from pathlib import Path

from PIL import Image

from titler.render.compositor import composite_frame, transition_opacity
from titler.render.models import LayerSpec, RenderDocument
from titler.subtitles.formats import (
    format_ass_time,
    parse_srt,
    parse_vtt,
    to_ass,
    to_srt,
    to_webvtt,
)
from titler.subtitles.models import SubtitleCue, WordTiming
from titler.text.fonts import bundled_font_path, curved_text_points, resolve_font
from titler.timeline.models import Clip, Timeline, Track, TrackKind


def test_timeline_frame_mapping_and_editing() -> None:
    timeline = Timeline(frame_rate=25.0)
    track = timeline.add_track(Track(kind=TrackKind.VIDEO, name="Source"))
    clip = track.add_clip(Clip(source_path="/media/source.mp4", start=1.0, duration=4.0, source_in=2.0))
    assert timeline.frame_to_time(25) == 1.0
    assert timeline.time_to_frame(1.0) == 25
    assert clip.source_time_at(2.5) == 3.5
    assert clip.timeline_time_at(3.5) == 2.5
    assert timeline.active_clips(2.0) == [clip]
    trimmed = timeline.trim_clip(track.id, clip.id, start=1.5, end=4.0)
    assert trimmed.start == 1.5 and trimmed.duration == 2.5 and trimmed.source_in == 2.5
    left, right = timeline.split_clip(track.id, trimmed.id, at_time=2.5)
    assert left.duration == 1.0 and right.start == 2.5 and right.source_in == 3.5
    timeline.move_clip(track.id, right.id, 5.0)
    assert right.start == 5.0
    restored = Timeline.from_dict(timeline.to_dict())
    assert restored.duration == timeline.duration
    assert restored.track(track.id).clips[-1].source_path == "/media/source.mp4"


def test_subtitle_formats_and_karaoke() -> None:
    srt = "1\n00:00:01,250 --> 00:00:03,000\nHello world\n\n2\n00:00:04,500 --> 00:00:05,000\nAgain\n"
    cues = parse_srt(srt)
    assert len(cues) == 2
    assert cues[0].start == 1.25 and cues[0].end == 3.0 and cues[0].text == "Hello world"
    rendered_srt = to_srt(cues)
    assert "00:00:01,250 --> 00:00:03,000" in rendered_srt
    vtt = to_webvtt(cues)
    assert vtt.startswith("WEBVTT")
    assert len(parse_vtt(vtt)) == 2
    cue = SubtitleCue(
        start=1.0,
        end=2.0,
        text="one two",
        words=[WordTiming("one", 1.0, 1.4), WordTiming("two", 1.4, 2.0)],
    )
    ass = to_ass([cue], karaoke=True)
    assert "PlayResX: 1920" in ass
    assert r"{\kf40}one" in ass and r"{\kf60}two" in ass
    assert format_ass_time(61.5) == "0:01:01.50"
    assert cue.display_text(1.5, "word") == "one two"


def test_render_image_text_compositing_and_transitions(tmp_path: Path) -> None:
    overlay_path = tmp_path / "red.png"
    Image.new("RGBA", (20, 20), (255, 0, 0, 255)).save(overlay_path)
    base = Image.new("RGB", (200, 100), (255, 255, 255))
    layer = LayerSpec(
        id="img",
        kind="image",
        source_path=str(overlay_path),
        x=10,
        y=20,
        width=20,
        height=20,
        opacity=0.5,
    )
    text_layer = LayerSpec(
        id="txt",
        kind="text",
        text="Titler",
        x=60,
        y=30,
        width=120,
        height=50,
        font_size=30,
        color="#FF0000",
        curve=20,
    )
    document = RenderDocument(canvas_width=200, canvas_height=100, layers=[layer, text_layer])
    result = composite_frame(base, document, 0.0)
    assert result.size == (200, 100)
    pixel = result.getpixel((15, 25))
    assert pixel[0] > 240 and 100 <= pixel[1] <= 150 and 100 <= pixel[2] <= 150
    assert result.getpixel((5, 5))[:3] == (255, 255, 255)
    text_pixels = sum(1 for i in range(1, len(result.crop((60, 30, 180, 80)).tobytes()), 3) if result.crop((60, 30, 180, 80)).tobytes()[i] < 240)
    assert text_pixels > 0
    assert Path(bundled_font_path()).is_file()
    assert resolve_font("Noto Sans")
    points = curved_text_points("ABC", radius=100.0)
    assert len(points) == 3
    fade = LayerSpec(
        id="fade",
        start=1.0,
        end=3.0,
        opacity=1.0,
        transition_in="fade",
        transition_in_duration=1.0,
        transition_out="fade",
        transition_out_duration=1.0,
    )
    assert transition_opacity(fade, 1.0) == 0.0
    assert transition_opacity(fade, 1.5) == 0.5
    assert transition_opacity(fade, 2.0) == 1.0
    assert transition_opacity(fade, 2.5) == 0.5


def test_layer_spec_migrates_legacy_dict_fields() -> None:
    legacy = {
        "kind": "image",
        "id": "img_1",
        "path": "/tmp/logo.png",
        "x": 10,
        "y": 20,
        "w": 100,
        "h": 50,
        "rotation": 15,
        "start_time": 1.0,
        "end_time": 3.0,
        "custom_field": "preserved",
    }
    layer = LayerSpec.from_dict(legacy)
    assert layer.source_path == "/tmp/logo.png"
    assert layer.width == 100 and layer.height == 50
    assert layer.start == 1.0 and layer.end == 3.0
    assert layer.rotation == 15
    assert layer.extra["custom_field"] == "preserved"


def test_reframe_crop_box_and_compositing_are_resolution_independent() -> None:
    from titler.render.models import Reframe, ReframeKeyframe

    base = Image.new("RGB", (100, 100), (255, 255, 255))
    for x in range(50):
        for y in range(50):
            base.putpixel((x, y), (255, 0, 0))
    reframe = Reframe(scale=2.0, center_x=0.25, center_y=0.25)
    box = reframe.crop_box_at(0.0)
    assert box == (0.0, 0.0, 0.5, 0.5)
    doc = RenderDocument(canvas_width=100, canvas_height=100, reframe=reframe)
    frame = composite_frame(base, doc, 0.0)
    assert frame.getpixel((50, 50))[:3] == (255, 0, 0)
    keyed = Reframe(keyframes=[ReframeKeyframe(0.0, 1.0, 0.25, 0.25), ReframeKeyframe(2.0, 2.0, 0.75, 0.75)])
    assert keyed.state_at(1.0)[0] == 1.5
    assert keyed.crop_box_at(0.0) == (0.0, 0.0, 1.0, 1.0)
    assert keyed.crop_box_at(2.0) == (0.5, 0.5, 1.0, 1.0)

# SPDX-License-Identifier: GPL-3.0-or-later
"""Timeline tracks, clips, frame mapping and editing operations."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TrackKind(str, Enum):
    VIDEO = "video"
    AUDIO = "audio"
    TITLE = "title"
    OVERLAY = "overlay"
    SUBTITLE = "subtitle"


@dataclass
class Clip:
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    source_path: str = ""
    start: float = 0.0
    duration: float = 0.0
    source_in: float = 0.0
    name: str = ""
    enabled: bool = True

    def __post_init__(self) -> None:
        self.start = max(0.0, float(self.start))
        self.duration = max(0.0, float(self.duration))
        self.source_in = max(0.0, float(self.source_in))

    @property
    def end(self) -> float:
        return self.start + self.duration

    @property
    def source_out(self) -> float:
        return self.source_in + self.duration

    def source_time_at(self, timeline_time: float) -> float | None:
        if not (self.start <= timeline_time <= self.end):
            return None
        return self.source_in + (timeline_time - self.start)

    def timeline_time_at(self, source_time: float) -> float | None:
        if not (self.source_in <= source_time <= self.source_out):
            return None
        return self.start + (source_time - self.source_in)

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Clip":
        return cls(**{k: payload[k] for k in cls.__dataclass_fields__ if k in payload})


@dataclass
class Track:
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    kind: TrackKind = TrackKind.VIDEO
    name: str = ""
    clips: list[Clip] = field(default_factory=list)
    muted: bool = False
    hidden: bool = False
    locked: bool = False

    def add_clip(self, clip: Clip) -> Clip:
        self.clips.append(clip)
        self.clips.sort(key=lambda c: (c.start, c.end))
        return clip

    def remove_clip(self, clip_id: str) -> Clip | None:
        for index, clip in enumerate(self.clips):
            if clip.id == clip_id:
                return self.clips.pop(index)
        return None

    def clip_at(self, timeline_time: float) -> Clip | None:
        for clip in self.clips:
            if clip.enabled and clip.start <= timeline_time <= clip.end:
                return clip
        return None


class Timeline:
    def __init__(self, frame_rate: float = 25.0) -> None:
        self.frame_rate = max(1e-6, float(frame_rate))
        self.tracks: dict[str, Track] = {}

    def add_track(self, track: Track) -> Track:
        self.tracks[track.id] = track
        return track

    def remove_track(self, track_id: str) -> Track | None:
        return self.tracks.pop(track_id, None)

    def track(self, track_id: str) -> Track:
        return self.tracks[track_id]

    def tracks_of(self, kind: TrackKind) -> list[Track]:
        return [track for track in self.tracks.values() if track.kind is kind]

    @property
    def duration(self) -> float:
        return max((clip.end for track in self.tracks.values() for clip in track.clips), default=0.0)

    def frame_to_time(self, frame: int) -> float:
        return max(0, int(frame)) / self.frame_rate

    def time_to_frame(self, seconds: float) -> int:
        return max(0, int(round(float(seconds) * self.frame_rate)))

    def active_clips(self, timeline_time: float, *, include_hidden: bool = False) -> list[Clip]:
        result = []
        for track in self.tracks.values():
            if not include_hidden and (track.hidden or track.muted):
                continue
            clip = track.clip_at(timeline_time)
            if clip is not None:
                result.append(clip)
        return result

    def trim_clip(self, track_id: str, clip_id: str, *, start: float | None = None, end: float | None = None) -> Clip:
        track = self.track(track_id)
        clip = next((c for c in track.clips if c.id == clip_id), None)
        if clip is None:
            raise KeyError(f"Clip not found: {clip_id}")
        new_start = clip.start if start is None else max(0.0, float(start))
        new_end = clip.end if end is None else float(end)
        if new_end <= new_start:
            raise ValueError("Clip end must be after start")
        delta_start = new_start - clip.start
        clip.source_in = max(0.0, clip.source_in + delta_start)
        clip.start = new_start
        clip.duration = new_end - new_start
        track.clips.sort(key=lambda c: (c.start, c.end))
        return clip

    def split_clip(self, track_id: str, clip_id: str, at_time: float) -> tuple[Clip, Clip]:
        track = self.track(track_id)
        clip = next((c for c in track.clips if c.id == clip_id), None)
        if clip is None:
            raise KeyError(f"Clip not found: {clip_id}")
        if not (clip.start < at_time < clip.end):
            raise ValueError("Split time must be inside the clip")
        left_duration = at_time - clip.start
        left = Clip(
            id=clip.id,
            source_path=clip.source_path,
            start=clip.start,
            duration=left_duration,
            source_in=clip.source_in,
            name=clip.name,
            enabled=clip.enabled,
        )
        right = Clip(
            source_path=clip.source_path,
            start=at_time,
            duration=clip.end - at_time,
            source_in=clip.source_in + left_duration,
            name=clip.name,
            enabled=clip.enabled,
        )
        track.clips[track.clips.index(clip)] = left
        track.add_clip(right)
        return left, right

    def move_clip(self, track_id: str, clip_id: str, start: float) -> Clip:
        track = self.track(track_id)
        clip = next((c for c in track.clips if c.id == clip_id), None)
        if clip is None:
            raise KeyError(f"Clip not found: {clip_id}")
        clip.start = max(0.0, float(start))
        track.clips.sort(key=lambda c: (c.start, c.end))
        return clip

    def to_dict(self) -> dict[str, Any]:
        return {
            "frame_rate": self.frame_rate,
            "tracks": [
                {
                    "id": track.id,
                    "kind": track.kind.value,
                    "name": track.name,
                    "muted": track.muted,
                    "hidden": track.hidden,
                    "locked": track.locked,
                    "clips": [clip.to_dict() for clip in track.clips],
                }
                for track in self.tracks.values()
            ],
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Timeline":
        timeline = cls(frame_rate=float(payload.get("frame_rate", 25.0)))
        for raw in payload.get("tracks", []):
            track = Track(
                id=str(raw.get("id") or uuid.uuid4().hex),
                kind=TrackKind(raw.get("kind", "video")),
                name=str(raw.get("name", "")),
                muted=bool(raw.get("muted", False)),
                hidden=bool(raw.get("hidden", False)),
                locked=bool(raw.get("locked", False)),
                clips=[Clip.from_dict(item) for item in raw.get("clips", [])],
            )
            timeline.add_track(track)
        return timeline

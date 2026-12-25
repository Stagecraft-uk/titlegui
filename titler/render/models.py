# SPDX-License-Identifier: GPL-3.0-or-later
"""Typed render document model shared by preview and export."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Shadow:
    enabled: bool = False
    color: str = "#000000"
    opacity: float = 0.6
    blur: float = 8.0
    spread: float = 0.0
    offset_x: float = 4.0
    offset_y: float = 4.0

    @classmethod
    def from_dict(cls, payload: dict[str, Any] | None) -> "Shadow":
        payload = payload or {}
        return cls(
            enabled=bool(payload.get("enabled", False)),
            color=str(payload.get("color", "#000000")),
            opacity=float(payload.get("opacity", 0.6)),
            blur=float(payload.get("blur", 8.0)),
            spread=float(payload.get("spread", 0.0)),
            offset_x=float(payload.get("offset_x", 4.0)),
            offset_y=float(payload.get("offset_y", 4.0)),
        )


@dataclass
class LayerSpec:
    id: str
    kind: str = "text"
    text: str = ""
    source_path: str = ""
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    rotation: float = 0.0
    opacity: float = 1.0
    font_family: str = "Noto Sans"
    font_size: int = 64
    color: str = "#FFFFFF"
    bold: bool = False
    italic: bool = False
    outline: bool = False
    outline_color: str = "#000000"
    outline_width: int = 2
    curve: float = 0.0
    start: float = 0.0
    end: float | None = None
    transition_in: str = "none"
    transition_out: str = "none"
    transition_in_duration: float = 0.0
    transition_out_duration: float = 0.0
    shadow: Shadow = field(default_factory=Shadow)
    mask: str = "none"
    visible: bool = True
    extra: dict[str, Any] = field(default_factory=dict)

    def active_at(self, seconds: float) -> bool:
        if not self.visible:
            return False
        if seconds < self.start:
            return False
        if self.end is not None and seconds > self.end:
            return False
        return True

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "LayerSpec":
        payload = payload or {}
        known = {field_name for field_name in cls.__dataclass_fields__}
        values = {key: value for key, value in payload.items() if key in known}
        values["id"] = str(payload.get("id", "layer"))
        values["kind"] = str(payload.get("kind", "image" if payload.get("path") else "text"))
        values["text"] = str(payload.get("text", "") or "")
        values["source_path"] = str(payload.get("path", payload.get("source_path", "")) or "")
        values["shadow"] = Shadow.from_dict(payload.get("shadow"))
        values["start"] = float(payload.get("start_time", payload.get("start", 0.0)) or 0.0)
        raw_end = payload.get("end_time", payload.get("end"))
        values["end"] = float(raw_end) if raw_end not in (None, "") else None
        for key in ("x", "y", "width", "height", "rotation", "opacity", "curve"):
            if key in values and values[key] is not None:
                values[key] = float(values[key])
        if "width" not in payload:
            values["width"] = float(payload.get("w", 0.0) or 0.0)
        if "height" not in payload:
            values["height"] = float(payload.get("h", 0.0) or 0.0)
        values["extra"] = {
            key: value for key, value in payload.items() if key not in known
        }
        return cls(**values)


@dataclass
class RenderDocument:
    canvas_width: int = 1920
    canvas_height: int = 1080
    layers: list[LayerSpec] = field(default_factory=list)
    reframe: Reframe | None = None

    def active_layers(self, seconds: float) -> list[LayerSpec]:
        return [layer for layer in self.layers if layer.active_at(seconds)]

@dataclass(frozen=True)
class ReframeKeyframe:
    time: float
    scale: float = 1.0
    center_x: float = 0.5
    center_y: float = 0.5

    def to_dict(self) -> dict[str, Any]:
        return {
            "time": self.time,
            "scale": self.scale,
            "center_x": self.center_x,
            "center_y": self.center_y,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ReframeKeyframe":
        return cls(
            time=float(payload.get("time", 0.0)),
            scale=float(payload.get("scale", 1.0)),
            center_x=float(payload.get("center_x", 0.5)),
            center_y=float(payload.get("center_y", 0.5)),
        )


@dataclass
class Reframe:
    scale: float = 1.0
    center_x: float = 0.5
    center_y: float = 0.5
    keyframes: list[ReframeKeyframe] = field(default_factory=list)

    def state_at(self, seconds: float) -> tuple[float, float, float]:
        if not self.keyframes:
            return (max(1.0, self.scale), *self._clamped_center(self.scale, self.center_x, self.center_y))
        ordered = sorted(self.keyframes, key=lambda item: item.time)
        if seconds <= ordered[0].time:
            item = ordered[0]
            return max(1.0, item.scale), *self._clamped_center(item.scale, item.center_x, item.center_y)
        if seconds >= ordered[-1].time:
            item = ordered[-1]
            return max(1.0, item.scale), *self._clamped_center(item.scale, item.center_x, item.center_y)
        for left, right in zip(ordered, ordered[1:]):
            if left.time <= seconds <= right.time:
                span = max(1e-9, right.time - left.time)
                progress = (seconds - left.time) / span
                scale = left.scale + (right.scale - left.scale) * progress
                cx = left.center_x + (right.center_x - left.center_x) * progress
                cy = left.center_y + (right.center_y - left.center_y) * progress
                return max(1.0, scale), *self._clamped_center(scale, cx, cy)
        item = ordered[-1]
        return max(1.0, item.scale), *self._clamped_center(item.scale, item.center_x, item.center_y)

    @staticmethod
    def _clamped_center(scale: float, center_x: float, center_y: float) -> tuple[float, float]:
        view = 1.0 / max(1.0, float(scale))
        half = view / 2.0
        return (
            max(half, min(1.0 - half, float(center_x))),
            max(half, min(1.0 - half, float(center_y))),
        )

    def crop_box_at(self, seconds: float) -> tuple[float, float, float, float]:
        scale, center_x, center_y = self.state_at(seconds)
        view = 1.0 / scale
        return (
            center_x - view / 2.0,
            center_y - view / 2.0,
            center_x + view / 2.0,
            center_y + view / 2.0,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "scale": self.scale,
            "center_x": self.center_x,
            "center_y": self.center_y,
            "keyframes": [item.to_dict() for item in self.keyframes],
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any] | None) -> "Reframe | None":
        if not payload:
            return None
        return cls(
            scale=float(payload.get("scale", 1.0)),
            center_x=float(payload.get("center_x", 0.5)),
            center_y=float(payload.get("center_y", 0.5)),
            keyframes=[
                ReframeKeyframe.from_dict(item) for item in payload.get("keyframes", [])
            ],
        )


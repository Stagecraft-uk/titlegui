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

    def active_layers(self, seconds: float) -> list[LayerSpec]:
        return [layer for layer in self.layers if layer.active_at(seconds)]

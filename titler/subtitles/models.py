# SPDX-License-Identifier: GPL-3.0-or-later
"""Typed subtitle models with karaoke word timings and legacy migration."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class WordTiming:
    text: str
    start: float
    end: float

    def to_dict(self) -> dict[str, Any]:
        return {"text": self.text, "start": self.start, "end": self.end}


@dataclass
class SubtitleCue:
    start: float
    end: float
    text: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    recognized_text: str = ""
    corrected_text: str = ""
    words: list[WordTiming] = field(default_factory=list)
    discrepancies: list[str] = field(default_factory=list)
    overrides: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.start = max(0.0, float(self.start))
        self.end = max(self.start, float(self.end))
        if not self.corrected_text:
            self.corrected_text = self.text
        if not self.recognized_text:
            self.recognized_text = self.text
        if not self.text:
            self.text = self.corrected_text

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)

    def contains(self, seconds: float) -> bool:
        return self.start <= seconds <= self.end

    def display_text(self, at_time: float | None = None, mode: str = "line") -> str:
        if at_time is None or not self.words or mode == "line":
            return self.corrected_text or self.text
        if mode == "word":
            return " ".join(word.text for word in self.words if word.start <= at_time)
        return self.corrected_text or self.text

    def active_word(self, at_time: float) -> int | None:
        for index, word in enumerate(self.words):
            if word.start <= at_time <= word.end:
                return index
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "start": self.start,
            "end": self.end,
            "text": self.text,
            "recognized_text": self.recognized_text,
            "corrected_text": self.corrected_text,
            "words": [word.to_dict() for word in self.words],
            "discrepancies": list(self.discrepancies),
            "overrides": dict(self.overrides),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "SubtitleCue":
        words = []
        for raw in payload.get("words", []) or []:
            if isinstance(raw, dict):
                words.append(
                    WordTiming(
                        text=str(raw.get("text", "")),
                        start=float(raw.get("start", 0.0)),
                        end=float(raw.get("end", 0.0)),
                    )
                )
        start = payload.get("start", payload.get("start_time", 0.0))
        end = payload.get("end", payload.get("end_time", 0.0))
        text = str(payload.get("text", "") or "")
        return cls(
            id=str(payload.get("id") or uuid.uuid4().hex),
            start=float(start or 0.0),
            end=float(end or 0.0),
            text=text,
            recognized_text=str(payload.get("recognized_text", "") or ""),
            corrected_text=str(payload.get("corrected_text", "") or ""),
            words=words,
            discrepancies=[str(v) for v in payload.get("discrepancies", []) or []],
            overrides=dict(payload.get("overrides", {}) or {}),
        )

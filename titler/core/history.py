# SPDX-License-Identifier: GPL-3.0-or-later
"""Undo/redo history as explicit snapshots with optional gesture coalescing."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Callable

from .events import EventBus


@dataclass
class HistoryEntry:
    label: str
    snapshot: Any


class HistoryManager:
    def __init__(
        self,
        max_entries: int = 100,
        bus: EventBus | None = None,
        on_restore: Callable[[Any], None] | None = None,
    ) -> None:
        self.max_entries = max(1, int(max_entries))
        self._undo: list[HistoryEntry] = []
        self._redo: list[HistoryEntry] = []
        self._bus = bus
        self._on_restore = on_restore
        self._gesture: HistoryEntry | None = None

    def _emit(self) -> None:
        if self._bus is not None:
            self._bus.publish(
                "history.changed",
                {"can_undo": self.can_undo, "can_redo": self.can_redo},
                source="HistoryManager",
            )

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()
        self._gesture = None
        self._emit()

    def record(self, snapshot: Any, label: str = "") -> None:
        self._undo.append(HistoryEntry(label, copy.deepcopy(snapshot)))
        if len(self._undo) > self.max_entries:
            del self._undo[: len(self._undo) - self.max_entries]
        self._redo.clear()
        self._gesture = None
        self._emit()

    def begin_gesture(self, snapshot: Any, label: str = "") -> None:
        self._gesture = HistoryEntry(label, copy.deepcopy(snapshot))

    def end_gesture(self, changed: bool = True) -> None:
        gesture = self._gesture
        self._gesture = None
        if gesture is None or not changed:
            return
        self._undo.append(gesture)
        if len(self._undo) > self.max_entries:
            del self._undo[: len(self._undo) - self.max_entries]
        self._redo.clear()
        self._emit()

    def undo(self, current: Any) -> Any | None:
        if not self._undo:
            return None
        self._redo.append(HistoryEntry(self._undo[-1].label, copy.deepcopy(current)))
        entry = self._undo.pop()
        restored = copy.deepcopy(entry.snapshot)
        if self._on_restore is not None:
            self._on_restore(restored)
        self._emit()
        return restored

    def redo(self, current: Any) -> Any | None:
        if not self._redo:
            return None
        self._undo.append(HistoryEntry(self._redo[-1].label, copy.deepcopy(current)))
        entry = self._redo.pop()
        restored = copy.deepcopy(entry.snapshot)
        if self._on_restore is not None:
            self._on_restore(restored)
        self._emit()
        return restored

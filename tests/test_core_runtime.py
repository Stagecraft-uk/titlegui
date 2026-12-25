from __future__ import annotations

from pathlib import Path

from titler.core.events import Event, EventBus
from titler.core.history import HistoryManager


def test_event_bus_subscribe_publish_unsubscribe() -> None:
    bus = EventBus()
    received = []
    sub = bus.subscribe("project.changed", received.append)
    wildcard = bus.subscribe("*", received.append)
    assert bus.publish("project.changed", {"dirty": True}) == 2
    assert [e.name for e in received] == ["project.changed", "project.changed"]
    assert isinstance(received[0], Event)
    assert bus.unsubscribe(sub)
    assert bus.unsubscribe(wildcard)
    assert bus.publish("project.changed") == 0


def test_history_undo_redo_and_gesture_coalescing() -> None:
    restored = []
    history = HistoryManager(on_restore=restored.append)
    history.record({"value": 1}, "first")
    history.record({"value": 2}, "second")
    assert history.can_undo
    assert history.undo({"value": 3}) == {"value": 2}
    assert history.undo({"value": 2}) == {"value": 1}
    assert history.can_redo
    assert history.redo({"value": 1}) == {"value": 2}
    assert restored == [{"value": 2}, {"value": 1}, {"value": 2}]
    history.begin_gesture({"value": 10}, "drag")
    history.end_gesture(True)
    assert history.undo({"value": 2}) == {"value": 10}
    history.clear()
    assert not history.can_undo and not history.can_redo


def test_history_respects_limit() -> None:
    history = HistoryManager(max_entries=2)
    for value in range(5):
        history.record({"value": value})
    assert history.undo({"value": 5}) == {"value": 4}
    assert history.undo({"value": 4}) == {"value": 3}
    assert history.undo({"value": 3}) is None

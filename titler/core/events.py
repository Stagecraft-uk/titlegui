# SPDX-License-Identifier: GPL-3.0-or-later
"""Thread-safe application event bus independent of any GUI toolkit."""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(frozen=True)
class Event:
    name: str
    payload: Any = None
    source: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Subscription:
    topic: str
    token: str


class EventBus:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._handlers: dict[str, dict[str, Callable[[Event], None]]] = {}

    def subscribe(self, topic: str, handler: Callable[[Event], None]) -> Subscription:
        token = uuid.uuid4().hex
        with self._lock:
            self._handlers.setdefault(topic, {})[token] = handler
        return Subscription(topic=topic, token=token)

    def unsubscribe(self, subscription: Subscription) -> bool:
        with self._lock:
            handlers = self._handlers.get(subscription.topic, {})
            return handlers.pop(subscription.token, None) is not None

    def publish(self, event: Event | str, payload: Any = None, source: str = "") -> int:
        if isinstance(event, str):
            event = Event(name=event, payload=payload, source=source)
        with self._lock:
            handlers = list(self._handlers.get(event.name, {}).values())
            wildcard = list(self._handlers.get("*", {}).values())
        for handler in handlers + wildcard:
            handler(event)
        return len(handlers) + len(wildcard)

    def clear(self) -> None:
        with self._lock:
            self._handlers.clear()

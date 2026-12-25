# SPDX-License-Identifier: GPL-3.0-or-later
"""Persistent disk cache and bounded in-memory LRU caches.

Disk namespaces cover proxies, thumbnails, waveforms and rendered overlay
assets. Cache entries are keyed by source identity and are invalidated by
eviction or by a changed key; source media is never modified.
"""

from __future__ import annotations

import shutil
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable


def path_size(path: Path) -> int:
    if not path.exists():
        return 0
    if path.is_file():
        try:
            return path.stat().st_size
        except OSError:
            return 0
    total = 0
    for item in path.rglob("*"):
        if item.is_file():
            try:
                total += item.stat().st_size
            except OSError:
                pass
    return total


@dataclass(frozen=True)
class CacheStats:
    total_bytes: int
    namespaces: dict[str, int]
    entries: int


class CacheStore:
    NAMESPACES = ("proxies", "thumbnails", "waveforms", "overlays")

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self._lock = threading.RLock()

    def ensure(self) -> "CacheStore":
        for namespace in self.NAMESPACES:
            (self.root / namespace).mkdir(parents=True, exist_ok=True)
        return self

    def namespace_path(self, namespace: str) -> Path:
        if namespace not in self.NAMESPACES:
            raise ValueError(f"Unknown cache namespace: {namespace}")
        path = self.root / namespace
        path.mkdir(parents=True, exist_ok=True)
        return path

    def entry_path(self, namespace: str, key: str, name: str = "") -> Path:
        base = self.namespace_path(namespace)
        key_path = base / key
        return key_path / name if name else key_path

    def total_size(self, namespace: str | None = None) -> int:
        with self._lock:
            if namespace is not None:
                return path_size(self.root / namespace)
            return sum(path_size(self.root / item) for item in self.NAMESPACES)

    def stats(self) -> CacheStats:
        namespaces = {name: path_size(self.root / name) for name in self.NAMESPACES}
        entries = 0
        for name in self.NAMESPACES:
            folder = self.root / name
            if folder.is_dir():
                entries += sum(1 for _ in folder.iterdir())
        return CacheStats(total_bytes=sum(namespaces.values()), namespaces=namespaces, entries=entries)

    def entries(self, namespace: str) -> list[tuple[Path, int, float]]:
        folder = self.root / namespace
        if not folder.is_dir():
            return []
        result = []
        for item in folder.iterdir():
            try:
                mtime = max(item.stat().st_mtime, item.stat().st_ctime)
            except OSError:
                mtime = 0.0
            result.append((item, path_size(item), mtime))
        result.sort(key=lambda entry: entry[2])
        return result

    def evict_to_limit(
        self, limit_bytes: int, *, protected: Iterable[str | Path] = ()
    ) -> int:
        limit = max(0, int(limit_bytes))
        protected_paths = {Path(item).resolve() for item in protected}
        removed = 0
        with self._lock:
            if self.total_size() <= limit:
                return 0
            items = []
            for namespace in self.NAMESPACES:
                items.extend(self.entries(namespace))
            items.sort(key=lambda entry: entry[2])
            current = self.total_size()
            for path, size, _mtime in items:
                if current <= limit:
                    break
                try:
                    resolved = path.resolve()
                except OSError:
                    resolved = path
                if any(resolved == p or p in resolved.parents for p in protected_paths):
                    continue
                try:
                    if path.is_dir():
                        shutil.rmtree(path)
                    else:
                        path.unlink()
                    removed += 1
                    current -= size
                except OSError:
                    continue
        return removed

    def clear(self, namespace: str | None = None) -> None:
        namespaces = (namespace,) if namespace else self.NAMESPACES
        with self._lock:
            for name in namespaces:
                folder = self.root / name
                if folder.exists():
                    shutil.rmtree(folder, ignore_errors=True)
                folder.mkdir(parents=True, exist_ok=True)


class MemoryLRUCache:
    def __init__(self, max_bytes: int, size_of: Callable[[Any], int] | None = None) -> None:
        self.max_bytes = max(0, int(max_bytes))
        self._size_of = size_of or (lambda _value: 1)
        self._items: "OrderedDict[str, tuple[Any, int]]" = OrderedDict()
        self._bytes = 0
        self._lock = threading.RLock()
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    @property
    def current_bytes(self) -> int:
        with self._lock:
            return self._bytes

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            item = self._items.get(key)
            if item is None:
                self.misses += 1
                return default
            self._items.move_to_end(key)
            self.hits += 1
            return item[0]

    def put(self, key: str, value: Any) -> None:
        size = max(0, int(self._size_of(value)))
        with self._lock:
            old = self._items.pop(key, None)
            if old is not None:
                self._bytes -= old[1]
            if size > self.max_bytes:
                self.evictions += 1
                return
            while self._items and self._bytes + size > self.max_bytes:
                _key, (old_value, old_size) = self._items.popitem(last=False)
                self._bytes -= old_size
                self.evictions += 1
            self._items[key] = (value, size)
            self._bytes += size

    def pop(self, key: str, default: Any = None) -> Any:
        with self._lock:
            item = self._items.pop(key, None)
            if item is None:
                return default
            self._bytes -= item[1]
            return item[0]

    def clear(self) -> None:
        with self._lock:
            self._items.clear()
            self._bytes = 0

    def stats(self) -> dict[str, Any]:
        with self._lock:
            return {
                "entries": len(self._items),
                "bytes": self._bytes,
                "max_bytes": self.max_bytes,
                "hits": self.hits,
                "misses": self.misses,
                "evictions": self.evictions,
            }

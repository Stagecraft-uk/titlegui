from __future__ import annotations

from pathlib import Path

from titler.cache.store import CacheStore, MemoryLRUCache


def test_memory_lru_bounds_and_eviction() -> None:
    cache = MemoryLRUCache(max_bytes=10, size_of=lambda value: len(value))
    cache.put("a", b"1234")
    cache.put("b", b"1234")
    assert cache.get("a") == b"1234"
    cache.put("c", b"1234")
    assert cache.get("b") is None
    assert cache.get("a") == b"1234"
    assert cache.get("c") == b"1234"
    assert cache.current_bytes == 8
    assert cache.stats()["evictions"] == 1
    cache.put("huge", b"x" * 20)
    assert cache.get("huge") is None
    cache.clear()
    assert cache.current_bytes == 0


def test_disk_cache_namespaces_and_eviction(tmp_path: Path) -> None:
    store = CacheStore(tmp_path).ensure()
    proxy = store.entry_path("proxies", "key1", "proxy.mp4")
    proxy.parent.mkdir(parents=True, exist_ok=True)
    proxy.write_bytes(b"x" * 100)
    thumb = store.entry_path("thumbnails", "thumb1.bin")
    thumb.parent.mkdir(parents=True, exist_ok=True)
    thumb.write_bytes(b"y" * 50)
    stats = store.stats()
    assert stats.total_bytes == 150
    assert stats.namespaces["proxies"] == 100
    assert stats.entries == 2
    protected = proxy.parent
    store.evict_to_limit(60, protected=[protected])
    assert proxy.exists()
    assert not thumb.exists()
    assert store.total_size("proxies") == 100
    store.evict_to_limit(10)
    assert not proxy.exists()

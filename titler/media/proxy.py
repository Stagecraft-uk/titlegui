# SPDX-License-Identifier: GPL-3.0-or-later
"""Persistent, seek-friendly preview proxy generation and source mapping.

Proxies are real encoded movies stored under the persistent cache, keyed by
the source content fingerprint and proxy settings. Exports must never use a
proxy: the original source remains authoritative.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from ..cache.store import CacheStore
from ..core.config import PreviewQuality
from .ffmpeg import MediaToolError, resolve_tool
from .models import MediaInfo, MediaKind
from .probe import frame_timestamps, probe_media

PROXY_SCHEMA = 1
TARGET_SHORT_SIDE = {
    PreviewQuality.P360: 360,
    PreviewQuality.P540: 540,
    PreviewQuality.P720: 720,
    PreviewQuality.P1080: 1080,
}


class ProxyError(RuntimeError):
    pass


class ProxyCancelled(ProxyError):
    pass


@dataclass(frozen=True)
class ProxyProgress:
    stage: str
    percent: float
    frame: int = 0
    out_time: float = 0.0
    message: str = ""


@dataclass
class ProxyManifest:
    key: str
    source_path: str
    source_fingerprint: str
    source_width: int
    source_height: int
    source_duration: float
    quality: str
    target_width: int
    target_height: int
    codec: str
    gop: int
    preset: str
    crf: int
    created_at: float
    schema: int = PROXY_SCHEMA

    def to_dict(self) -> dict:
        return dict(self.__dict__)

    @classmethod
    def from_dict(cls, payload: dict) -> "ProxyManifest":
        return cls(**{key: payload[key] for key in cls.__dataclass_fields__ if key in payload})


@dataclass
class ProxyResult:
    path: str
    manifest: ProxyManifest
    cache_hit: bool
    from_original: bool = False


@dataclass
class FrameTimeMap:
    source_times: list[float]
    proxy_times: list[float]

    def proxy_time_for_source(self, source_time: float) -> float:
        if not self.source_times or not self.proxy_times:
            return max(0.0, source_time)
        if len(self.source_times) == len(self.proxy_times):
            index = min(
                range(len(self.source_times)),
                key=lambda i: abs(self.source_times[i] - source_time),
            )
            return self.proxy_times[index]
        index = min(
            range(len(self.source_times)),
            key=lambda i: abs(self.source_times[i] - source_time),
        )
        return self.proxy_times[min(index, len(self.proxy_times) - 1)]

    def source_time_for_proxy(self, proxy_time: float) -> float:
        if not self.source_times or not self.proxy_times:
            return max(0.0, proxy_time)
        if len(self.source_times) == len(self.proxy_times):
            index = min(
                range(len(self.proxy_times)),
                key=lambda i: abs(self.proxy_times[i] - proxy_time),
            )
            return self.source_times[index]
        index = min(
            range(len(self.proxy_times)),
            key=lambda i: abs(self.proxy_times[i] - proxy_time),
        )
        return self.source_times[min(index, len(self.source_times) - 1)]

    def to_dict(self) -> dict:
        return {"source_times": self.source_times, "proxy_times": self.proxy_times}

    @classmethod
    def from_dict(cls, payload: dict) -> "FrameTimeMap":
        return cls(
            source_times=[float(v) for v in payload.get("source_times", [])],
            proxy_times=[float(v) for v in payload.get("proxy_times", [])],
        )


def source_fingerprint(path: str | Path) -> str:
    source = Path(path)
    stat = source.stat()
    digest = hashlib.sha256()
    digest.update(str(stat.st_size).encode("ascii"))
    digest.update(b":")
    digest.update(str(stat.st_mtime_ns).encode("ascii"))
    sample = 1024 * 1024
    with source.open("rb") as handle:
        digest.update(handle.read(sample))
        if stat.st_size > sample:
            handle.seek(max(0, stat.st_size - sample))
            digest.update(handle.read(sample))
    return digest.hexdigest()


def auto_quality(width: int, height: int) -> PreviewQuality:
    short_side = min(int(width), int(height))
    if short_side >= 4000:
        return PreviewQuality.P540
    if short_side >= 2000:
        return PreviewQuality.P720
    if short_side >= 1000:
        return PreviewQuality.P720
    if short_side > TARGET_SHORT_SIDE[PreviewQuality.P360]:
        return PreviewQuality.P360
    return PreviewQuality.ORIGINAL


def target_dimensions(width: int, height: int, quality: PreviewQuality) -> tuple[int, int]:
    width = max(2, int(width))
    height = max(2, int(height))
    if quality is PreviewQuality.ORIGINAL:
        return _even_dimensions(width, height)
    if quality is PreviewQuality.AUTO:
        quality = auto_quality(width, height)
        if quality is PreviewQuality.ORIGINAL:
            return _even_dimensions(width, height)
    target = TARGET_SHORT_SIDE[quality]
    short_side = min(width, height)
    scale = min(1.0, target / float(short_side))
    target_w = max(2, int(round(width * scale)))
    target_h = max(2, int(round(height * scale)))
    return _even_dimensions(target_w, target_h)


def _even_dimensions(width: int, height: int) -> tuple[int, int]:
    even_w = max(2, int(width) // 2 * 2)
    even_h = max(2, int(height) // 2 * 2)
    return even_w, even_h


def build_proxy_command(
    source: str,
    output: str,
    target_width: int,
    target_height: int,
    *,
    gop: int = 12,
    preset: str = "ultrafast",
    crf: int = 23,
    ffmpeg: str | None = None,
) -> list[str]:
    tool = ffmpeg or resolve_tool("ffmpeg")
    return [
        tool,
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
        "-y",
        "-i",
        str(source),
        "-map",
        "0:v:0",
        "-map",
        "0:a:0?",
        "-sn",
        "-dn",
        "-vf",
        f"scale={int(target_width)}:{int(target_height)}:flags=fast_bilinear,setsar=1",
        "-c:v",
        "libx264",
        "-preset",
        str(preset),
        "-crf",
        str(int(crf)),
        "-g",
        str(max(1, int(gop))),
        "-keyint_min",
        str(max(1, int(gop))),
        "-sc_threshold",
        "0",
        "-pix_fmt",
        "yuv420p",
        "-fps_mode",
        "passthrough",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        "-progress",
        "pipe:1",
        "-nostats",
        "-f",
        "mp4",
        str(output),
    ]


class ProxyManager:
    def __init__(
        self,
        cache: CacheStore | str | Path,
        *,
        gop: int = 12,
        preset: str = "ultrafast",
        crf: int = 23,
        cache_limit_bytes: int = 0,
    ) -> None:
        self.cache = cache if isinstance(cache, CacheStore) else CacheStore(cache)
        self.cache.ensure()
        self.gop = max(1, int(gop))
        self.preset = preset
        self.crf = int(crf)
        self.cache_limit_bytes = max(0, int(cache_limit_bytes))
        self._locks: dict[str, threading.Lock] = {}
        self._locks_guard = threading.Lock()
        self._info_cache: dict[tuple[str, str], MediaInfo] = {}

    def _lock_for(self, key: str) -> threading.Lock:
        with self._locks_guard:
            return self._locks.setdefault(key, threading.Lock())

    def cache_key(self, source: str | Path, quality: PreviewQuality, fingerprint: str) -> str:
        payload = {
            "schema": PROXY_SCHEMA,
            "source": str(Path(source).resolve()),
            "fingerprint": fingerprint,
            "quality": quality.value,
            "gop": self.gop,
            "preset": self.preset,
            "crf": self.crf,
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:32]

    def _probe(self, path: str) -> MediaInfo:
        stat = os.stat(path)
        key = (path, f"{stat.st_size}:{stat.st_mtime_ns}")
        info = self._info_cache.get(key)
        if info is None:
            info = probe_media(path)
            self._info_cache[key] = info
        return info

    def _write_manifest(self, manifest: ProxyManifest, directory: Path) -> Path:
        path = directory / "manifest.json"
        tmp = directory / f".manifest.{uuid.uuid4().hex}.tmp"
        tmp.write_text(json.dumps(manifest.to_dict(), indent=2), encoding="utf-8")
        os.replace(tmp, path)
        return path

    def _load_manifest(self, directory: Path) -> ProxyManifest | None:
        path = directory / "manifest.json"
        if not path.is_file():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            manifest = ProxyManifest.from_dict(payload)
            if manifest.schema != PROXY_SCHEMA:
                return None
            return manifest
        except (OSError, ValueError, TypeError):
            return None

    def is_valid(self, source: str | Path, result: ProxyResult) -> bool:
        if result.from_original:
            return Path(result.path).is_file()
        try:
            fingerprint = source_fingerprint(source)
        except OSError:
            return False
        return (
            result.manifest.source_fingerprint == fingerprint
            and Path(result.path).is_file()
        )

    def ensure_proxy(
        self,
        source: str | Path,
        quality: PreviewQuality | str = PreviewQuality.AUTO,
        *,
        on_progress: Callable[[ProxyProgress], None] | None = None,
        cancel_event: threading.Event | None = None,
        force: bool = False,
    ) -> ProxyResult:
        quality = PreviewQuality.from_value(quality)
        source_path = str(Path(source).resolve())
        if not Path(source_path).is_file():
            raise ProxyError(f"Source media not found: {source_path}")
        if cancel_event is not None and cancel_event.is_set():
            raise ProxyCancelled("Proxy generation cancelled")
        info = self._probe(source_path)
        if info.kind is not MediaKind.VIDEO:
            raise ProxyError(f"Preview proxies are only generated for video files: {source_path}")
        fingerprint = source_fingerprint(source_path)
        key = self.cache_key(source_path, quality, fingerprint)
        directory = self.cache.entry_path("proxies", key)
        proxy_path = directory / "proxy.mp4"
        lock = self._lock_for(key)
        with lock:
            existing = self._load_manifest(directory) if directory.is_dir() else None
            if (
                not force
                and existing is not None
                and existing.key == key
                and existing.source_fingerprint == fingerprint
                and proxy_path.is_file()
                and proxy_path.stat().st_size > 0
            ):
                if on_progress is not None:
                    on_progress(
                        ProxyProgress("complete", 100.0, message="Using cached proxy")
                    )
                return ProxyResult(str(proxy_path), existing, True)
            target_w, target_h = target_dimensions(info.width, info.height, quality)
            if quality is PreviewQuality.ORIGINAL or (
                quality is PreviewQuality.AUTO and auto_quality(info.width, info.height) is PreviewQuality.ORIGINAL
            ):
                manifest = ProxyManifest(
                    key=key,
                    source_path=source_path,
                    source_fingerprint=fingerprint,
                    source_width=info.width,
                    source_height=info.height,
                    source_duration=info.duration,
                    quality=PreviewQuality.ORIGINAL.value,
                    target_width=info.width,
                    target_height=info.height,
                    codec="original",
                    gop=self.gop,
                    preset=self.preset,
                    crf=self.crf,
                    created_at=time.time(),
                )
                if on_progress is not None:
                    on_progress(ProxyProgress("complete", 100.0, message="Original quality selected"))
                return ProxyResult(source_path, manifest, False, from_original=True)
            directory.mkdir(parents=True, exist_ok=True)
            tmp = directory / f".proxy.{uuid.uuid4().hex}.mp4"
            command = build_proxy_command(
                source_path,
                str(tmp),
                target_w,
                target_h,
                gop=self.gop,
                preset=self.preset,
                crf=self.crf,
            )
            if on_progress is not None:
                on_progress(ProxyProgress("starting", 0.0, message="Starting proxy generation"))
            try:
                process = subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                )
            except OSError as exc:
                raise ProxyError(f"Could not start FFmpeg proxy generation: {exc}") from exc
            cancelled = False
            try:
                assert process.stdout is not None
                for line in process.stdout:
                    if cancel_event is not None and cancel_event.is_set():
                        cancelled = True
                        process.terminate()
                        break
                    stripped = line.strip()
                    if on_progress is None or not stripped:
                        continue
                    if stripped.startswith("frame="):
                        try:
                            frame = int(stripped.split("=", 1)[1])
                        except ValueError:
                            frame = 0
                        on_progress(ProxyProgress("encoding", 0.0, frame=frame))
                    elif stripped.startswith("out_time_us=") or stripped.startswith("out_time_ms="):
                        try:
                            seconds = int(stripped.split("=", 1)[1]) / 1_000_000.0
                        except ValueError:
                            seconds = 0.0
                        percent = (
                            min(99.9, seconds / info.duration * 100.0)
                            if info.duration > 0
                            else 0.0
                        )
                        on_progress(ProxyProgress("encoding", percent, out_time=seconds))
                try:
                    process.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
                stderr = process.stderr.read() if process.stderr else ""
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
            if cancelled:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass
                raise ProxyCancelled("Proxy generation cancelled")
            if process.returncode != 0 or not tmp.is_file() or tmp.stat().st_size == 0:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass
                message = stderr.strip().splitlines()[-1] if stderr.strip() else f"FFmpeg exited with code {process.returncode}"
                raise ProxyError(f"Proxy generation failed: {message}")
            os.replace(tmp, proxy_path)
            manifest = ProxyManifest(
                key=key,
                source_path=source_path,
                source_fingerprint=fingerprint,
                source_width=info.width,
                source_height=info.height,
                source_duration=info.duration,
                quality=quality.value,
                target_width=target_w,
                target_height=target_h,
                codec="h264",
                gop=self.gop,
                preset=self.preset,
                crf=self.crf,
                created_at=time.time(),
            )
            self._write_manifest(manifest, directory)
            if self.cache_limit_bytes > 0:
                self.cache.evict_to_limit(
                    self.cache_limit_bytes, protected=[directory]
                )
            if on_progress is not None:
                on_progress(ProxyProgress("complete", 100.0, message="Proxy ready"))
            return ProxyResult(str(proxy_path), manifest, False)

    def frame_time_map(self, result: ProxyResult) -> FrameTimeMap:
        if result.from_original:
            times = frame_timestamps(result.path)
            return FrameTimeMap(times, list(times))
        directory = Path(result.path).parent
        index_path = directory / "frame_index.json"
        if index_path.is_file():
            try:
                return FrameTimeMap.from_dict(json.loads(index_path.read_text(encoding="utf-8")))
            except (OSError, ValueError, TypeError):
                pass
        source_times = frame_timestamps(result.manifest.source_path)
        proxy_times = frame_timestamps(result.path)
        mapping = FrameTimeMap(source_times, proxy_times)
        try:
            tmp = directory / f".frame_index.{uuid.uuid4().hex}.tmp"
            tmp.write_text(json.dumps(mapping.to_dict()), encoding="utf-8")
            os.replace(tmp, index_path)
        except OSError:
            pass
        return mapping

    def stats(self) -> dict:
        return self.cache.stats().__dict__

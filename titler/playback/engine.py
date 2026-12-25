# SPDX-License-Identifier: GPL-3.0-or-later
"""Unified playback controller shared by the Qt interface, CLI and tests.

One backend owns decoding and the audio/video clock. Proxy paths are mapped
back to source time using a persistent FrameTimeMap; original media remains
authoritative for export.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Protocol

from ..core.events import EventBus
from ..media.proxy import FrameTimeMap, ProxyManager, ProxyResult
from .libmpv import LibMpvBackend, LibMpvError, LibMpvUnavailable, PlaybackFrame, find_libmpv


@dataclass(frozen=True)
class PlaybackState:
    source_path: str
    playback_path: str
    using_proxy: bool
    paused: bool
    position: float
    duration: float
    width: int
    height: int
    backend: str


class PlaybackBackend(Protocol):
    def open(self, path: str) -> None: ...
    def play(self) -> None: ...
    def pause(self) -> None: ...
    def seek(self, seconds: float) -> None: ...
    def position(self) -> float: ...
    def duration(self) -> float: ...
    def render(self, width: int, height: int) -> PlaybackFrame: ...
    def close(self) -> None: ...


class PlaybackEngine:
    def __init__(
        self,
        backend: PlaybackBackend | None = None,
        *,
        bus: EventBus | None = None,
        audio_output: str = "auto",
        hwdec: str = "auto-safe",
    ) -> None:
        self._backend = backend
        self._bus = bus or EventBus()
        self._audio_output = audio_output
        self._hwdec = hwdec
        self._lock = threading.RLock()
        self.source_path = ""
        self.playback_path = ""
        self.proxy_result: ProxyResult | None = None
        self.frame_map: FrameTimeMap | None = None
        self.using_proxy = False
        self._duration = 0.0
        self._opened = False

    @property
    def backend_name(self) -> str:
        if self._backend is None:
            return "none"
        return type(self._backend).__name__

    def _ensure_backend(self) -> PlaybackBackend:
        if self._backend is None:
            self._backend = LibMpvBackend(audio_output=self._audio_output, hwdec=self._hwdec)
        return self._backend

    def open(
        self,
        source_path: str,
        *,
        proxy_result: ProxyResult | None = None,
        frame_map: FrameTimeMap | None = None,
        hwdec: str | None = None,
    ) -> PlaybackState:
        with self._lock:
            backend = self._ensure_backend()
            if hwdec and isinstance(backend, LibMpvBackend):
                backend.set_hwdec(hwdec)
            playback_path = proxy_result.path if proxy_result is not None else source_path
            backend.open(playback_path)
            if hasattr(backend, "wait_until_loaded"):
                backend.wait_until_loaded(20.0)
            self.source_path = source_path
            self.playback_path = playback_path
            self.proxy_result = proxy_result
            self.frame_map = frame_map
            self.using_proxy = bool(proxy_result is not None and not proxy_result.from_original)
            self._duration = float(backend.duration())
            self._opened = True
            state = self.state()
            self._bus.publish("playback.opened", state, source="PlaybackEngine")
            return state

    def open_with_proxy(
        self,
        source_path: str,
        manager: ProxyManager,
        quality: str = "auto",
        *,
        on_progress=None,
        cancel_event: threading.Event | None = None,
    ) -> PlaybackState:
        result = manager.ensure_proxy(
            source_path, quality, on_progress=on_progress, cancel_event=cancel_event
        )
        mapping = manager.frame_time_map(result)
        return self.open(source_path, proxy_result=result, frame_map=mapping)

    def state(self) -> PlaybackState:
        backend = self._backend
        return PlaybackState(
            source_path=self.source_path,
            playback_path=self.playback_path,
            using_proxy=self.using_proxy,
            paused=bool(backend.is_paused()) if hasattr(backend, "is_paused") else True,
            position=self.source_position(),
            duration=self.source_duration(),
            width=int(backend.width()) if hasattr(backend, "width") else 0,
            height=int(backend.height()) if hasattr(backend, "height") else 0,
            backend=self.backend_name,
        )

    def play(self) -> PlaybackState:
        self._ensure_backend().play()
        state = self.state()
        self._bus.publish("playback.play", state, source="PlaybackEngine")
        return state

    def pause(self) -> PlaybackState:
        self._ensure_backend().pause()
        state = self.state()
        self._bus.publish("playback.pause", state, source="PlaybackEngine")
        return state

    def toggle(self) -> PlaybackState:
        return self.pause() if self.is_paused() else self.play()

    def is_paused(self) -> bool:
        backend = self._backend
        return bool(backend.is_paused()) if backend is not None and hasattr(backend, "is_paused") else True

    def seek(self, source_time: float) -> float:
        target = max(0.0, float(source_time))
        playback_time = target
        if self.using_proxy and self.frame_map is not None:
            playback_time = self.frame_map.proxy_time_for_source(target)
        self._ensure_backend().seek(playback_time)
        self._bus.publish(
            "playback.seeked", {"source_time": target, "playback_time": playback_time}, source="PlaybackEngine"
        )
        return target

    def source_duration(self) -> float:
        if self.frame_map is not None and self.frame_map.source_times:
            return max(self._duration, self.frame_map.source_times[-1])
        return self._duration

    def source_position(self) -> float:
        backend = self._backend
        if backend is None:
            return 0.0
        position = float(backend.position())
        if self.using_proxy and self.frame_map is not None:
            return self.frame_map.source_time_for_proxy(position)
        return position

    def set_volume(self, volume: float) -> None:
        backend = self._ensure_backend()
        if hasattr(backend, "set_volume"):
            backend.set_volume(volume)

    def set_reframe(self, scale: float = 1.0, center_x: float = 0.5, center_y: float = 0.5) -> None:
        backend = self._backend
        if backend is not None and hasattr(backend, "set_reframe"):
            backend.set_reframe(scale, center_x, center_y)

    def render_gl(self, fbo: int, width: int, height: int, *, flip_y: bool = True) -> None:
        backend = self._ensure_backend()
        if not hasattr(backend, "render_gl"):
            raise RuntimeError("Playback backend does not support OpenGL rendering")
        backend.render_gl(fbo, width, height, flip_y=flip_y)

    def render(self, width: int, height: int) -> PlaybackFrame:
        frame = self._ensure_backend().render(width, height)
        self._bus.publish(
            "playback.frame",
            {"frame": frame, "source_position": self.source_position()},
            source="PlaybackEngine",
        )
        return frame

    def close(self) -> None:
        if self._backend is not None:
            self._backend.close()
        self._opened = False
        self._bus.publish("playback.closed", None, source="PlaybackEngine")

    def __enter__(self) -> "PlaybackEngine":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

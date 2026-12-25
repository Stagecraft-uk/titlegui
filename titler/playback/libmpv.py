# SPDX-License-Identifier: GPL-3.0-or-later
"""Native libmpv wrapper used as the single audio/video playback engine.

libmpv owns both audio and video decoding and the presentation clock, so
audio and video cannot drift between independent players. Video frames are
rendered offscreen through the libmpv software render API into RGBA buffers.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import locale
import math
import os
import sys
import threading
import time
from dataclasses import dataclass
from typing import Any


class LibMpvError(RuntimeError):
    pass


class LibMpvUnavailable(LibMpvError):
    pass


@dataclass(frozen=True)
class PlaybackFrame:
    width: int
    height: int
    data: bytes
    pixel_format: str = "rgb0"
    position: float = 0.0

    @property
    def stride(self) -> int:
        return self.width * 4

    def rgb_bytes(self) -> bytes:
        if self.pixel_format not in {"rgb0", "rgba"}:
            return self.data
        source = memoryview(self.data)
        output = bytearray(self.width * self.height * 3)
        output[0::3] = source[0::4]
        output[1::3] = source[1::4]
        output[2::3] = source[2::4]
        return bytes(output)


def _candidate_libraries() -> list[str]:
    configured = os.environ.get("TITLER_LIBMPV", "").strip()
    candidates: list[str] = []
    if configured:
        candidates.append(os.path.expanduser(configured))
    found = ctypes.util.find_library("mpv")
    if found:
        candidates.append(found)
    if sys.platform == "darwin":
        candidates.extend(
            [
                "libmpv.2.dylib",
                "libmpv.dylib",
                "/opt/homebrew/lib/libmpv.2.dylib",
                "/usr/local/lib/libmpv.2.dylib",
            ]
        )
    elif sys.platform.startswith("win"):
        candidates.extend(["mpv-2.dll", "libmpv-2.dll", "libmpv.dll"])
    else:
        candidates.extend(["libmpv.so.2", "libmpv.so"])
    return list(dict.fromkeys(candidates))


def find_libmpv() -> str:
    for candidate in _candidate_libraries():
        try:
            ctypes.CDLL(candidate)
            return candidate
        except OSError:
            continue
    raise LibMpvUnavailable(
        "libmpv was not found. Install mpv/libmpv or set TITLER_LIBMPV."
    )


class _MpvRenderParam(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int), ("data", ctypes.c_void_p)]


class _MpvEvent(ctypes.Structure):
    _fields_ = [
        ("event_id", ctypes.c_int),
        ("error", ctypes.c_int),
        ("reply_userdata", ctypes.c_uint64),
        ("data", ctypes.c_void_p),
    ]


_GET_PROC_ADDRESS = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p)


class _MpvOpenGLInitParams(ctypes.Structure):
    _fields_ = [
        ("get_proc_address", _GET_PROC_ADDRESS),
        ("get_proc_address_ctx", ctypes.c_void_p),
    ]


class _MpvOpenGLFBO(ctypes.Structure):
    _fields_ = [
        ("fbo", ctypes.c_int),
        ("w", ctypes.c_int),
        ("h", ctypes.c_int),
        ("internal_format", ctypes.c_int),
    ]


class _LibMpvBindings:
    def __init__(self, library_path: str | None = None) -> None:
        self.library_path = library_path or find_libmpv()
        try:
            self.lib = ctypes.CDLL(self.library_path)
        except OSError as exc:
            raise LibMpvUnavailable(f"Cannot load libmpv ({self.library_path}): {exc}") from exc
        lib = self.lib
        lib.mpv_create.argtypes = []
        lib.mpv_create.restype = ctypes.c_void_p
        lib.mpv_initialize.argtypes = [ctypes.c_void_p]
        lib.mpv_initialize.restype = ctypes.c_int
        lib.mpv_terminate_destroy.argtypes = [ctypes.c_void_p]
        lib.mpv_terminate_destroy.restype = None
        lib.mpv_set_option_string.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
        lib.mpv_set_option_string.restype = ctypes.c_int
        lib.mpv_set_property_string.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
        lib.mpv_set_property_string.restype = ctypes.c_int
        lib.mpv_get_property_string.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        lib.mpv_get_property_string.restype = ctypes.c_void_p
        lib.mpv_get_property.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p]
        lib.mpv_get_property.restype = ctypes.c_int
        lib.mpv_free.argtypes = [ctypes.c_void_p]
        lib.mpv_free.restype = None
        lib.mpv_command.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_char_p)]
        lib.mpv_command.restype = ctypes.c_int
        lib.mpv_wait_event.argtypes = [ctypes.c_void_p, ctypes.c_double]
        lib.mpv_wait_event.restype = ctypes.POINTER(_MpvEvent)
        lib.mpv_error_string.argtypes = [ctypes.c_int]
        lib.mpv_error_string.restype = ctypes.c_char_p
        lib.mpv_render_context_create.argtypes = [
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_void_p,
            ctypes.POINTER(_MpvRenderParam),
        ]
        lib.mpv_render_context_create.restype = ctypes.c_int
        lib.mpv_render_context_render.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(_MpvRenderParam),
        ]
        lib.mpv_render_context_render.restype = ctypes.c_int
        lib.mpv_render_context_update.argtypes = [ctypes.c_void_p]
        lib.mpv_render_context_update.restype = ctypes.c_uint64
        lib.mpv_render_context_report_swap.argtypes = [ctypes.c_void_p]
        lib.mpv_render_context_report_swap.restype = None
        lib.mpv_render_context_free.argtypes = [ctypes.c_void_p]
        lib.mpv_render_context_free.restype = None


class LibMpvBackend:
    MPV_FORMAT_FLAG = 3
    MPV_FORMAT_DOUBLE = 5
    MPV_EVENT_NONE = 0
    MPV_RENDER_PARAM_API_TYPE = 1
    MPV_RENDER_PARAM_SW_SIZE = 17
    MPV_RENDER_PARAM_SW_FORMAT = 18
    MPV_RENDER_PARAM_SW_STRIDE = 19
    MPV_RENDER_PARAM_SW_POINTER = 20

    def __init__(
        self,
        *,
        library_path: str | None = None,
        audio_output: str = "auto",
        hwdec: str = "auto-safe",
        extra_options: dict[str, str] | None = None,
        render_api: str = "sw",
        proc_address_getter: Any | None = None,
    ) -> None:
        self._bindings = _LibMpvBindings(library_path)
        self._lib = self._bindings.lib
        self._handle = ctypes.c_void_p()
        self._render_context = ctypes.c_void_p()
        self._lock = threading.RLock()
        self._closed = False
        self.audio_output = audio_output
        self.hwdec = hwdec
        self.render_api = render_api
        self._proc_address_getter = proc_address_getter
        self._proc_callback = None
        self._extra_options = dict(extra_options or {})
        self._create()

    @property
    def library_path(self) -> str:
        return self._bindings.library_path

    def _error(self, code: int, operation: str) -> LibMpvError:
        message = self._lib.mpv_error_string(code)
        text = message.decode("utf-8", "replace") if message else f"error {code}"
        return LibMpvError(f"libmpv {operation} failed: {text}")

    def _check(self, code: int, operation: str) -> None:
        if code < 0:
            raise self._error(code, operation)

    def _set_option(self, name: str, value: str) -> None:
        self._check(
            self._lib.mpv_set_option_string(self._handle, name.encode(), str(value).encode()),
            f"set_option({name})",
        )

    def _create(self) -> None:
        try:
            locale.setlocale(locale.LC_NUMERIC, "C")
        except locale.Error:
            pass
        handle = self._lib.mpv_create()
        if not handle:
            raise LibMpvError("mpv_create failed")
        self._handle = ctypes.c_void_p(handle)
        options = {
            "vo": "libmpv",
            "terminal": "no",
            "osc": "no",
            "osd-level": "0",
            "input-default-bindings": "no",
            "input-vo-keyboard": "no",
            "idle": "yes",
            "keep-open": "yes",
            "force-window": "no",
            "audio-display": "no",
            "sub-auto": "no",
            "config": "no",
            "load-scripts": "no",
            "hwdec": self.hwdec,
            "volume": "100",
        }
        if self.audio_output != "auto":
            options["ao"] = self.audio_output
        options.update(self._extra_options)
        for name, value in options.items():
            self._set_option(name, value)
        self._check(self._lib.mpv_initialize(self._handle), "initialize")
        self._create_render_context()

    def _create_render_context(self) -> None:
        if self.render_api == "opengl":
            if self._proc_address_getter is None:
                raise LibMpvError(
                    "OpenGL render API requires a current OpenGL context and proc_address_getter"
                )
            getter = self._proc_address_getter

            @_GET_PROC_ADDRESS
            def callback(_ctx, name):
                try:
                    address = getter(ctypes.string_at(name).decode("utf-8") if name else "")
                except Exception:
                    return None
                return int(address) if address else None

            self._proc_callback = callback
            init_params = _MpvOpenGLInitParams(callback, None)
            api_type = ctypes.c_char_p(b"opengl")
            params = (_MpvRenderParam * 3)()
            params[0].type = self.MPV_RENDER_PARAM_API_TYPE
            params[0].data = ctypes.cast(api_type, ctypes.c_void_p)
            params[1].type = 2
            params[1].data = ctypes.cast(ctypes.byref(init_params), ctypes.c_void_p)
            params[2].type = 0
            params[2].data = None
            self._check(
                self._lib.mpv_render_context_create(
                    ctypes.byref(self._render_context), self._handle, params
                ),
                "render_context_create(opengl)",
            )
            return
        api_type = ctypes.c_char_p(b"sw")
        params = (_MpvRenderParam * 2)()
        params[0].type = self.MPV_RENDER_PARAM_API_TYPE
        params[0].data = ctypes.cast(api_type, ctypes.c_void_p)
        params[1].type = 0
        params[1].data = None
        self._check(
            self._lib.mpv_render_context_create(
                ctypes.byref(self._render_context), self._handle, params
            ),
            "render_context_create(sw)",
        )

    def _command(self, *args: Any) -> None:
        encoded = [str(arg).encode("utf-8") for arg in args]
        array = (ctypes.c_char_p * (len(encoded) + 1))()
        for index, value in enumerate(encoded):
            array[index] = value
        array[len(encoded)] = None
        self._check(self._lib.mpv_command(self._handle, array), "command " + " ".join(map(str, args)))

    def _set_property(self, name: str, value: str) -> None:
        self._check(
            self._lib.mpv_set_property_string(self._handle, name.encode(), str(value).encode()),
            f"set_property({name})",
        )

    def get_property(self, name: str) -> str | None:
        pointer = self._lib.mpv_get_property_string(self._handle, name.encode())
        if not pointer:
            return None
        try:
            return ctypes.string_at(pointer).decode("utf-8", "replace")
        finally:
            self._lib.mpv_free(pointer)

    def get_double(self, name: str, default: float = 0.0) -> float:
        value = ctypes.c_double(default)
        code = self._lib.mpv_get_property(
            self._handle,
            name.encode(),
            self.MPV_FORMAT_DOUBLE,
            ctypes.byref(value),
        )
        return float(value.value) if code >= 0 else default

    def open(self, path: str) -> None:
        if self._closed:
            raise LibMpvError("backend is closed")
        self._command("loadfile", os.path.abspath(path), "replace")

    def wait_until_loaded(self, timeout: float = 20.0) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.drain_events()
            if self.is_loaded():
                return True
            time.sleep(0.02)
        return False

    def is_loaded(self) -> bool:
        path = self.get_property("path")
        if not path:
            return False
        return self.get_double("duration", 0.0) > 0.0

    def duration(self) -> float:
        return max(0.0, self.get_double("duration", 0.0))

    def position(self) -> float:
        return max(0.0, self.get_double("time-pos", 0.0))

    def width(self) -> int:
        return int(self.get_double("width", 0.0))

    def height(self) -> int:
        return int(self.get_double("height", 0.0))

    def play(self) -> None:
        self._set_property("pause", "no")

    def pause(self) -> None:
        self._set_property("pause", "yes")

    def seek(self, seconds: float) -> None:
        seconds = max(0.0, float(seconds))
        self._command("seek", f"{seconds:.6f}", "absolute+exact")

    def set_volume(self, volume: float) -> None:
        self._set_property("volume", f"{max(0.0, min(100.0, float(volume))):.2f}")

    def set_speed(self, speed: float) -> None:
        self._set_property("speed", f"{max(0.01, float(speed)):.4f}")

    def set_hwdec(self, value: str) -> None:
        self._set_property("hwdec", value)
        self.hwdec = value

    def set_reframe(self, scale: float = 1.0, center_x: float = 0.5, center_y: float = 0.5) -> None:
        """Apply resolution-independent zoom/pan directly in libmpv's GPU path."""
        scale = max(1.0, float(scale))
        cx = max(0.0, min(1.0, float(center_x)))
        cy = max(0.0, min(1.0, float(center_y)))
        try:
            self._set_property("video-zoom", f"{math.log2(scale):.8f}")
            self._set_property("video-pan-x", f"{(0.5 - cx) * scale:.8f}")
            self._set_property("video-pan-y", f"{(0.5 - cy) * scale:.8f}")
        except LibMpvError:
            pass

    def is_paused(self) -> bool:
        flag = ctypes.c_int(1)
        code = self._lib.mpv_get_property(
            self._handle,
            b"pause",
            self.MPV_FORMAT_FLAG,
            ctypes.byref(flag),
        )
        return bool(flag.value) if code >= 0 else True

    def is_eof(self) -> bool:
        return self.get_property("eof-reached") == "yes"

    def drain_events(self) -> int:
        count = 0
        while True:
            event = self._lib.mpv_wait_event(self._handle, 0.0)
            if not event or event.contents.event_id == self.MPV_EVENT_NONE:
                break
            count += 1
        return count

    def render_gl(
        self,
        fbo: int,
        width: int,
        height: int,
        *,
        flip_y: bool = True,
    ) -> None:
        if self.render_api != "opengl":
            raise LibMpvError("render_gl requires render_api='opengl'")
        width = max(1, int(width))
        height = max(1, int(height))
        self.drain_events()
        target = _MpvOpenGLFBO(int(fbo), width, height, 0)
        flip = ctypes.c_int(1 if flip_y else 0)
        params = (_MpvRenderParam * 3)()
        params[0].type = 3
        params[0].data = ctypes.cast(ctypes.byref(target), ctypes.c_void_p)
        params[1].type = 4
        params[1].data = ctypes.cast(ctypes.byref(flip), ctypes.c_void_p)
        params[2].type = 0
        params[2].data = None
        self._check(
            self._lib.mpv_render_context_render(self._render_context, params),
            "render_gl",
        )
        self._lib.mpv_render_context_report_swap(self._render_context)

    def update_gl(self) -> int:
        if self.render_api != "opengl":
            return 0
        return int(self._lib.mpv_render_context_update(self._render_context))

    def render(self, width: int, height: int) -> PlaybackFrame:
        if self.render_api != "sw":
            raise LibMpvError("render() is only available with render_api='sw'; use render_gl()")
        width = max(2, int(width))
        height = max(2, int(height))
        self.drain_events()
        buffer = (ctypes.c_char * (width * height * 4))()
        size = (ctypes.c_int * 2)(width, height)
        pixel_format = ctypes.c_char_p(b"rgb0")
        stride = ctypes.c_size_t(width * 4)
        params = (_MpvRenderParam * 6)()
        params[0].type = self.MPV_RENDER_PARAM_SW_SIZE
        params[0].data = ctypes.cast(size, ctypes.c_void_p)
        params[1].type = self.MPV_RENDER_PARAM_SW_FORMAT
        params[1].data = ctypes.cast(pixel_format, ctypes.c_void_p)
        params[2].type = self.MPV_RENDER_PARAM_SW_STRIDE
        params[2].data = ctypes.cast(ctypes.byref(stride), ctypes.c_void_p)
        params[3].type = self.MPV_RENDER_PARAM_SW_POINTER
        params[3].data = ctypes.cast(buffer, ctypes.c_void_p)
        params[4].type = 0
        params[4].data = None
        self._check(
            self._lib.mpv_render_context_render(self._render_context, params),
            "render",
        )
        self._lib.mpv_render_context_report_swap(self._render_context)
        return PlaybackFrame(
            width=width,
            height=height,
            data=ctypes.string_at(buffer, width * height * 4),
            pixel_format="rgb0",
            position=self.position(),
        )

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        with self._lock:
            if self._render_context:
                self._lib.mpv_render_context_free(self._render_context)
                self._render_context = ctypes.c_void_p()
            if self._handle:
                self._lib.mpv_terminate_destroy(self._handle)
                self._handle = ctypes.c_void_p()

    def __enter__(self) -> "LibMpvBackend":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

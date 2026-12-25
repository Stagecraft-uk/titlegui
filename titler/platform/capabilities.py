# SPDX-License-Identifier: GPL-3.0-or-later
"""Runtime platform and native-tool capability discovery.

Discovery is intentionally read-only and lightweight: it never allocates
GPU contexts or disturbs running GPU workloads.
"""

from __future__ import annotations

import ctypes.util
import importlib.util
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class ToolInfo:
    name: str
    path: str
    available: bool
    version: str = ""


@dataclass(frozen=True)
class HardwareBackend:
    name: str
    available: bool
    device: str = ""
    detail: str = ""
    default_enabled: bool = True


@dataclass(frozen=True)
class PlatformCapabilities:
    system: str
    machine: str
    python_version: str
    tools: dict[str, ToolInfo] = field(default_factory=dict)
    hwaccels: tuple[str, ...] = ()
    render_devices: tuple[str, ...] = ()
    backends: tuple[HardwareBackend, ...] = ()
    qt_available: bool = False
    libmpv: str = ""

    def tool(self, name: str) -> ToolInfo | None:
        return self.tools.get(name)

    def backend(self, name: str) -> HardwareBackend | None:
        for backend in self.backends:
            if backend.name == name:
                return backend
        return None

    def default_backend_names(self) -> list[str]:
        return [b.name for b in self.backends if b.available and b.default_enabled] or ["software"]


def _first_line(text: str) -> str:
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ""


def discover_tool(name: str) -> ToolInfo:
    env_name = f"TITLER_{name.upper()}"
    configured = os.environ.get(env_name, "").strip()
    path = configured or shutil.which(name) or ""
    if path:
        path = os.path.abspath(os.path.expanduser(path))
    available = bool(path and os.path.isfile(path))
    version = ""
    if available:
        args = ["--version"] if name != "ffprobe" else ["-version"]
        try:
            result = subprocess.run(
                [path, *args],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            version = _first_line(result.stdout or result.stderr)
        except (OSError, subprocess.SubprocessError):
            version = ""
    return ToolInfo(name=name, path=path, available=available, version=version)


def run_ffmpeg_hwaccels(ffmpeg_path: str) -> tuple[str, ...]:
    if not ffmpeg_path or not os.path.isfile(ffmpeg_path):
        return ()
    try:
        result = subprocess.run(
            [ffmpeg_path, "-hide_banner", "-hwaccels"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ()
    lines = [line.strip().lower() for line in result.stdout.splitlines() if line.strip()]
    if lines and lines[0].startswith("hardware acceleration methods"):
        lines = lines[1:]
    return tuple(dict.fromkeys(line for line in lines if " " not in line))


def discover_render_devices() -> tuple[str, ...]:
    if not sys.platform.startswith("linux"):
        return ()
    root = Path("/dev/dri")
    if not root.is_dir():
        return ()
    devices = sorted(str(p) for p in root.glob("renderD*") if p.exists())
    return tuple(devices)


def probe_hardware_backends(
    system: str,
    hwaccels: tuple[str, ...],
    render_devices: tuple[str, ...],
    *,
    enable_cuda: bool = False,
) -> tuple[HardwareBackend, ...]:
    methods = set(hwaccels)
    backends: list[HardwareBackend] = []
    if system == "Linux":
        device = render_devices[0] if render_devices else ""
        backends.append(
            HardwareBackend(
                "vaapi",
                "vaapi" in methods and bool(device),
                device=device,
                detail=(
                    f"FFmpeg VAAPI with {device}"
                    if "vaapi" in methods and device
                    else "FFmpeg VAAPI requires /dev/dri/renderD*"
                ),
            )
        )
        backends.append(
            HardwareBackend(
                "qsv",
                "qsv" in methods and bool(device),
                device=device,
                detail="FFmpeg Quick Sync" if "qsv" in methods and device else "Quick Sync unavailable",
            )
        )
        backends.append(
            HardwareBackend(
                "cuda",
                ("cuda" in methods or "nvdec" in methods) and enable_cuda,
                device="",
                detail=(
                    "FFmpeg CUDA/NVDEC opt-in"
                    if enable_cuda and ("cuda" in methods or "nvdec" in methods)
                    else "FFmpeg CUDA is opt-in and disabled by default"
                ),
                default_enabled=False,
            )
        )
    elif system == "Darwin":
        backends.append(
            HardwareBackend(
                "videotoolbox",
                "videotoolbox" in methods,
                detail="FFmpeg VideoToolbox" if "videotoolbox" in methods else "VideoToolbox unavailable",
            )
        )
    elif system == "Windows":
        backends.append(
            HardwareBackend(
                "d3d11va",
                "d3d11va" in methods,
                detail="FFmpeg D3D11VA" if "d3d11va" in methods else "D3D11VA unavailable",
            )
        )
        backends.append(
            HardwareBackend(
                "dxva2",
                "dxva2" in methods,
                detail="FFmpeg DXVA2" if "dxva2" in methods else "DXVA2 unavailable",
            )
        )
    backends.append(HardwareBackend("software", True, detail="Software decoding (mandatory baseline)"))
    return tuple(backends)


def discover_capabilities(*, enable_cuda: bool = False) -> PlatformCapabilities:
    if sys.platform.startswith("linux"):
        system = "Linux"
    elif sys.platform == "darwin":
        system = "Darwin"
    elif sys.platform.startswith("win"):
        system = "Windows"
    else:
        system = sys.platform
    tools = {
        name: discover_tool(name) for name in ("ffmpeg", "ffprobe", "mpv")
    }
    ffmpeg_path = tools["ffmpeg"].path if tools["ffmpeg"].available else ""
    hwaccels = run_ffmpeg_hwaccels(ffmpeg_path)
    render_devices = discover_render_devices()
    backends = probe_hardware_backends(
        system, hwaccels, render_devices, enable_cuda=enable_cuda
    )
    qt_available = importlib.util.find_spec("PySide6") is not None
    libmpv = ctypes.util.find_library("mpv") or ""
    return PlatformCapabilities(
        system=system,
        machine=os.uname().machine if hasattr(os, "uname") else os.environ.get("PROCESSOR_ARCHITECTURE", ""),
        python_version=sys.version.split()[0],
        tools=tools,
        hwaccels=hwaccels,
        render_devices=render_devices,
        backends=backends,
        qt_available=qt_available,
        libmpv=libmpv,
    )

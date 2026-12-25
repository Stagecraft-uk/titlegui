# SPDX-License-Identifier: GPL-3.0-or-later
"""FFmpeg/ffprobe tool resolution and command helpers.

No Python video processing is performed here; native FFmpeg executables are
invoked for decoding, probing and encoding.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from typing import Any, Sequence


class MediaToolError(RuntimeError):
    pass


def resolve_tool(name: str) -> str:
    env_name = f"TITLER_{name.upper()}"
    configured = os.environ.get(env_name, "").strip()
    if configured:
        path = os.path.abspath(os.path.expanduser(configured))
        if not os.path.isfile(path):
            raise MediaToolError(f"{env_name} does not point to a file: {path}")
        return path
    found = shutil.which(name)
    if found:
        return os.path.abspath(found)
    raise MediaToolError(
        f"Required media tool not found: {name}. Install FFmpeg or set {env_name}."
    )


def run_command(
    command: Sequence[str],
    *,
    timeout: float | None = None,
    check: bool = True,
    text: bool = True,
) -> subprocess.CompletedProcess:
    try:
        result = subprocess.run(
            list(command),
            capture_output=True,
            text=text,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise MediaToolError(str(exc)) from exc
    if check and result.returncode != 0:
        stderr = result.stderr if isinstance(result.stderr, str) else result.stderr.decode("utf-8", "replace")
        raise MediaToolError(stderr.strip() or f"Command failed: {' '.join(command)}")
    return result


def run_json(command: Sequence[str], *, timeout: float = 30.0) -> dict[str, Any]:
    result = run_command(command, timeout=timeout)
    try:
        payload = json.loads(result.stdout or "{}")
    except ValueError as exc:
        raise MediaToolError(f"Invalid JSON from media tool: {exc}") from exc
    if not isinstance(payload, dict):
        raise MediaToolError("Media tool returned non-object JSON")
    return payload


def ffmpeg_command_prefix() -> list[str]:
    return [resolve_tool("ffmpeg"), "-hide_banner", "-nostdin"]


def ffprobe_command_prefix() -> list[str]:
    return [resolve_tool("ffprobe"), "-hide_banner", "-v", "error"]

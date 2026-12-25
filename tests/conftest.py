from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


def make_video(path: Path, width: int = 1280, height: int = 720, seconds: float = 2.0, fps: int = 25) -> Path:
    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"testsrc2=size={width}x{height}:rate={fps}:duration={seconds}",
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=440:duration={seconds}",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-shortest",
        str(path),
    ]
    subprocess.run(command, check=True, capture_output=True, text=True)
    return path


@pytest.fixture
def sample_video(tmp_path: Path) -> Path:
    return make_video(tmp_path / "sample.mp4")

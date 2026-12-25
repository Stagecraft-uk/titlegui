# SPDX-License-Identifier: GPL-3.0-or-later
"""Font discovery and curved-text geometry without GUI dependencies."""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from ..platform.paths import asset_path


@dataclass(frozen=True)
class FontFace:
    family: str
    style: str
    path: str


def bundled_font_path(style: str = "Regular") -> str:
    name = f"NotoSans-{style}.ttf"
    path = asset_path("fonts", name)
    if path.is_file():
        return str(path)
    return str(asset_path("fonts", "NotoSans-Regular.ttf"))


def discover_fonts() -> list[FontFace]:
    faces: list[FontFace] = []
    fc_list = shutil.which("fc-list")
    if fc_list:
        try:
            result = subprocess.run(
                [fc_list, ":", "file", "family", "style"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            for line in result.stdout.splitlines():
                parts = [part.strip() for part in line.split(":")]
                if len(parts) < 2 or not parts[0]:
                    continue
                path = parts[0]
                family = parts[1].split(",")[0].strip() if len(parts) > 1 else Path(path).stem
                style = parts[2].split(",")[0].strip() if len(parts) > 2 else "Regular"
                if family:
                    faces.append(FontFace(family, style, path))
        except (OSError, subprocess.SubprocessError):
            pass
    if not faces:
        bundled = bundled_font_path()
        faces.append(FontFace("Noto Sans", "Regular", bundled))
    return faces


def font_families() -> list[str]:
    return sorted({face.family for face in discover_fonts()})


def resolve_font(family: str = "Noto Sans", style: str = "Regular") -> str:
    family_lower = (family or "Noto Sans").strip().lower()
    style_lower = (style or "Regular").strip().lower()
    best: tuple[int, str] | None = None
    for face in discover_faces_cached():
        if face.family.lower() != family_lower:
            continue
        score = 2 if face.style.lower() == style_lower else 0
        if best is None or score > best[0]:
            best = (score, face.path)
            if score == 2:
                break
    if best is not None:
        return best[1]
    for candidate in (
        bundled_font_path(style if style in {"Regular", "Bold", "Italic", "BoldItalic"} else "Regular"),
        bundled_font_path("Regular"),
    ):
        if Path(candidate).is_file():
            return candidate
    return ""


_FACES_CACHE: list[FontFace] | None = None


def discover_faces_cached() -> list[FontFace]:
    global _FACES_CACHE
    if _FACES_CACHE is None:
        _FACES_CACHE = discover_fonts()
    return _FACES_CACHE


def clear_font_cache() -> None:
    global _FACES_CACHE
    _FACES_CACHE = None


def curved_text_points(
    text: str,
    *,
    radius: float,
    letter_spacing: float = 0.0,
    center_angle: float = -math.pi / 2,
) -> list[tuple[str, float, float, float]]:
    """Return character centers and rotation angles along a circular arc."""
    if not text:
        return []
    radius = max(1.0, float(radius))
    spacing = max(0.0, float(letter_spacing))
    arc_per_char = spacing / radius if radius else 0.0
    total = arc_per_char * max(0, len(text) - 1)
    result = []
    for index, char in enumerate(text):
        angle = center_angle - total / 2.0 + index * arc_per_char
        x = math.cos(angle) * radius
        y = math.sin(angle) * radius
        rotation = math.degrees(angle) + 90.0
        result.append((char, x, y, rotation))
    return result


def platform_font_hint() -> str:
    if sys.platform == "darwin":
        return "macOS CoreText fonts via Qt/Pillow"
    if sys.platform.startswith("win"):
        return "Windows system fonts via Qt/Pillow"
    return "Fontconfig / Noto Sans"

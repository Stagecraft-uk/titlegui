#!/usr/bin/env python3
import hashlib
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid
from pathlib import Path

import tkinter as tk
import tkinter.font as tkfont
from tkinter import colorchooser, filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageFont, ImageTk

__version__ = "1.1.0"

CANVAS = {"portrait": (1080, 1920), "landscape": (1920, 1080)}
ORIENT_LABEL = {"portrait": "9:16", "landscape": "16:9"}

DEFAULTS = {
    "portrait": {
        "badge_x": 650,
        "badge_y": 180,
        "badge_w": 200,
        "badge_h": 96,
        "badge_font": 50,
        "badge_border": 4,
        "bar_y": 1310,
        "bar_h": 200,
        "title_size": 54,
        "subtitle_size": 38,
        "title_gap": 36,
        "title_top_pad": 30,
        "side_pad": 48,
        "align": "center",
    },
    "landscape": {
        "badge_x": 48,
        "badge_y": 48,
        "badge_w": 330,
        "badge_h": 96,
        "badge_font": 58,
        "badge_border": 4,
        "bar_y": 880,
        "bar_h": 200,
        "title_size": 64,
        "subtitle_size": 42,
        "title_gap": 21,
        "title_top_pad": 30,
        "side_pad": 48,
        "align": "right",
    },
}

STYLE_DEFAULTS = {
    "badge_bg_color": "#000000",
    "badge_border_color": "#F5B041",
    "badge_text_color": "#FFFFFF",
    "badge_alpha": 78,
    "bar_bg_color": "#000000",
    "bar_alpha": 45,
    "title_color": "#F5D078",
    "subtitle_color": "#FFF5E1",
}

LAYOUT_KEYS = list(DEFAULTS["portrait"].keys())
FIELD_RANGES = {
    "badge_x": (0, 4000),
    "badge_y": (0, 4000),
    "badge_w": (48, 4000),
    "badge_h": (32, 4000),
    "badge_font": (8, 300),
    "badge_border": (0, 40),
    "badge_alpha": (0, 100),
    "bar_y": (0, 4000),
    "bar_h": (40, 4000),
    "bar_alpha": (0, 100),
    "title_size": (8, 240),
    "subtitle_size": (8, 200),
    "title_gap": (0, 300),
    "title_top_pad": (0, 300),
    "side_pad": (0, 800),
}
GEOMETRY_KEYS = {
    "badge_x",
    "badge_y",
    "badge_w",
    "badge_h",
    "bar_y",
    "bar_h",
}
TEXT_KEYS = ("badge_text", "title_text", "subtitle_text")
TEXT_LAYER_DEFAULTS = {
    "text": "New Text",
    "font_family": "Noto Sans",
    "font_size": 64,
    "color": "#FFFFFF",
    "bold": False,
    "italic": False,
    "shadow": True,
    "outline": False,
    "bg_enabled": False,
    "bg_color": "#000000",
    "bg_opacity": 70,
    "rotation": 0,
    "align": "center",
}

BG = "#0b1015"
TOOLBAR_BG = "#0e151c"
PANEL = "#111922"
PANEL2 = "#141e28"
FIELD = "#0b1219"
BORDER = "#25313e"
BORDER_HI = "#34475a"
TEXT = "#e7eef5"
MUTED = "#8494a6"
ACCENT = "#22d3ee"
ACCENT_DIM = "#0e7490"
OK = "#34d399"
ERROR = "#f87171"
PREVIEW_BG = "#080d12"
RAIL_BG = "#0d151d"
STATUS_BG = "#090e13"

FMT_OPTIONS = [
    ("Auto (from source)", "auto"),
    ("9:16 Portrait (1080×1920)", "portrait"),
    ("16:9 Landscape (1920×1080)", "landscape"),
]
FMT_BY_LABEL = dict(FMT_OPTIONS)
FMT_LABEL_BY_CODE = {code: label for label, code in FMT_OPTIONS}
VIDEO_SUFFIXES = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}


FONT_STYLE_FILES = {
    "regular": "-Regular.ttf",
    "bold": "-Bold.ttf",
    "italic": "-Italic.ttf",
    "bold_italic": "-BoldItalic.ttf",
}


def _bundle_root():
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
    return None


def _bundled_file(*parts):
    root = _bundle_root()
    if not root:
        return None
    return os.path.join(root, *parts)


def asset_path(*parts):
    bundled = _bundled_file(*parts)
    if bundled:
        return bundled
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), *parts)


def _bundled_noto_styles():
    regular = _bundled_file("fonts", "NotoSans-Regular.ttf")
    if not regular or not os.path.isfile(regular):
        return {}
    styles = {}
    for style, suffix in FONT_STYLE_FILES.items():
        candidate = _bundled_file("fonts", f"NotoSans{suffix}")
        if candidate and os.path.isfile(candidate):
            styles[style] = candidate
    return styles


def tool_path(name):
    env_name = f"TITLEGUI_{name.upper()}"
    override = os.environ.get(env_name)
    if override and os.path.isfile(override):
        return override
    bundled = _bundled_file(name)
    if bundled and os.path.isfile(bundled):
        return bundled
    return shutil.which(name) or name


def resolve_font():
    candidates = []
    env_font = os.environ.get("TITLEGUI_FONT")
    if env_font:
        candidates.append(env_font)
    bundled = _bundled_file("fonts", "NotoSans-Regular.ttf")
    if bundled:
        candidates.append(bundled)
    candidates.extend(
        [
            "/usr/share/fonts/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/TTF/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


FONT_PATH = resolve_font()
_FONT_CACHE = {}
_FONT_CATALOG = None
_CUSTOM_FONT_CACHE = {}
_FONT_FAMILIES = []


def get_font(size):
    size = max(1, int(size))
    font = _FONT_CACHE.get(size)
    if font is None:
        if FONT_PATH:
            try:
                font = ImageFont.truetype(FONT_PATH, size)
            except OSError:
                font = ImageFont.load_default()
        else:
            font = ImageFont.load_default()
        _FONT_CACHE[size] = font
    return font


def _fc_family_names(args):
    try:
        result = subprocess.run(
            ["fc-list", *args, "--format", "%{family}\n"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    if result.returncode != 0:
        return set()
    names = set()
    for line in result.stdout.splitlines():
        for name in line.split(","):
            name = name.strip()
            if name:
                names.add(name)
    return names


def _build_font_catalog():
    global _FONT_CATALOG, _FONT_FAMILIES
    if _FONT_CATALOG is not None:
        return _FONT_CATALOG
    catalog = {}
    latin = _fc_family_names([":lang=en"])
    try:
        result = subprocess.run(
            ["fc-list", "--format", "%{family}\t%{style}\t%{file}\n"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        result = None
    if result is not None and result.returncode == 0:
        for line in result.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) != 3:
                continue
            family_field, style, path = parts
            if not path or not os.path.isfile(path):
                continue
            if Path(path).suffix.lower() not in {".ttf", ".otf", ".ttc"}:
                continue
            families = [part.strip() for part in family_field.split(",") if part.strip()]
            if not families:
                continue
            family = families[0]
            if latin and family not in latin:
                continue
            style_l = style.strip().lower()
            style_parts = [
                part.strip()
                for part in style_l.replace(";", ",").split(",")
                if part.strip()
            ]
            italic = any(
                "italic" in part or "oblique" in part for part in style_parts
            )
            bold = any(
                word in part
                for part in style_parts
                for word in ("bold", "black", "heavy")
            )
            primary = style_parts[0] if style_parts else style_l
            if bold and italic:
                bucket = "bold_italic"
                rank = 0 if "bold" in primary else 2
            elif bold:
                bucket = "bold"
                rank = 0 if primary == "bold" else (1 if "semi" in primary else 2)
            elif italic:
                bucket = "italic"
                rank = 0 if primary in {"italic", "oblique"} else 2
            else:
                bucket = "regular"
                if primary in {"regular", "normal", "roman", "book"}:
                    rank = 0
                elif "medium" in primary:
                    rank = 2
                else:
                    rank = 3
            styles = catalog.setdefault(family, {})
            current = styles.get(bucket)
            if current is None or rank < current[0]:
                styles[bucket] = (rank, path)
    bundled_styles = _bundled_noto_styles()
    if bundled_styles:
        styles = catalog.setdefault("Noto Sans", {})
        for bucket, path in bundled_styles.items():
            styles[bucket] = (-1, path)
    catalog = {
        family: {bucket: item[1] for bucket, item in styles.items()}
        for family, styles in catalog.items()
        if styles
    }
    if not catalog and FONT_PATH:
        styles = {"regular": FONT_PATH}
        if "Regular" in FONT_PATH:
            for token, key in (
                ("Bold", "bold"),
                ("Italic", "italic"),
                ("BoldItalic", "bold_italic"),
            ):
                candidate = FONT_PATH.replace("Regular", token)
                if os.path.isfile(candidate):
                    styles[key] = candidate
        catalog["Noto Sans"] = styles
    _FONT_CATALOG = catalog
    _FONT_FAMILIES = sorted(catalog.keys())
    return _FONT_CATALOG


def font_families():
    _build_font_catalog()
    return list(_FONT_FAMILIES)


def default_font_family():
    families = font_families()
    if "Noto Sans" in families:
        return "Noto Sans"
    if "DejaVu Sans" in families:
        return "DejaVu Sans"
    if families:
        return families[0]
    return "Noto Sans"


def get_custom_font(size, family, bold=False, italic=False):
    size = max(1, int(size))
    catalog = _build_font_catalog()
    styles = catalog.get(family)
    path = None
    if styles:
        if bold and italic:
            path = (
                styles.get("bold_italic")
                or styles.get("bold")
                or styles.get("italic")
                or styles.get("regular")
            )
        elif bold:
            path = styles.get("bold") or styles.get("regular") or styles.get("bold_italic")
        elif italic:
            path = (
                styles.get("italic")
                or styles.get("regular")
                or styles.get("bold_italic")
            )
        else:
            path = styles.get("regular") or styles.get("bold") or styles.get("italic")
    if not path:
        path = FONT_PATH
    key = (path, size)
    font = _CUSTOM_FONT_CACHE.get(key)
    if font is None:
        if path:
            try:
                font = ImageFont.truetype(path, size)
            except OSError:
                font = ImageFont.load_default()
        else:
            font = ImageFont.load_default()
        _CUSTOM_FONT_CACHE[key] = font
    return font


def _clean_layer_text(value):
    return str(value).replace("\r\n", "\n").replace("\r", "\n")


def _wrap_layer_text(draw, text, font, max_width):
    lines = []
    for paragraph in text.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        words = paragraph.split(" ")
        line = ""
        for word in words:
            candidate = word if not line else f"{line} {word}"
            if draw.textlength(candidate, font=font) <= max_width:
                line = candidate
                continue
            if line:
                lines.append(line)
                line = ""
            if draw.textlength(word, font=font) <= max_width:
                line = word
                continue
            chunk = ""
            for char in word:
                trial = chunk + char
                if chunk and draw.textlength(trial, font=font) > max_width:
                    lines.append(chunk)
                    chunk = char
                else:
                    chunk = trial
            line = chunk
        lines.append(line)
    return lines


def draw_text_layer(image, layer, scale=1.0):
    x = int(round(float(layer.get("x", 0)) * scale))
    y = int(round(float(layer.get("y", 0)) * scale))
    width = max(1, int(round(float(layer.get("w", 0)) * scale)))
    height = max(1, int(round(float(layer.get("h", 0)) * scale)))
    tile = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile, "RGBA")

    bg_enabled = bool(layer.get("bg_enabled", False))
    if bg_enabled:
        opacity = max(0, min(100, int(round(float(layer.get("bg_opacity", 100))))))
        if opacity > 0:
            fill = parse_color(
                layer.get("bg_color", "#000000"), round(opacity * 255 / 100)
            )
            radius = max(0, min(width, height) // 2)
            draw.rounded_rectangle(
                [0, 0, width - 1, height - 1], radius=radius, fill=fill
            )

    text = _clean_layer_text(layer.get("text", ""))
    if text:
        raw_size = max(1.0, float(layer.get("font_size", 48)))
        font_size = max(1, int(round(raw_size * scale)))
        family = layer.get("font_family") or default_font_family()
        font = get_custom_font(
            font_size,
            family,
            bool(layer.get("bold", False)),
            bool(layer.get("italic", False)),
        )
        pad = max(2, int(round(font_size * (0.28 if bg_enabled else 0.08))))
        outline = bool(layer.get("outline", False))
        shadow = bool(layer.get("shadow", False))
        stroke_width = max(1, int(round(font_size * 0.045))) if outline else 0
        max_text_width = max(1, width - 2 * pad - 2 * stroke_width)
        lines = _wrap_layer_text(draw, text, font, max_text_width)
        try:
            ascent, descent = font.getmetrics()
            line_height = max(1, ascent + descent)
        except Exception:
            bbox = draw.textbbox((0, 0), "Ag", font=font)
            line_height = max(1, bbox[3] - bbox[1])
        spacing = max(0, int(round(font_size * 0.16)))
        total_height = len(lines) * line_height + max(0, len(lines) - 1) * spacing
        top = (height - total_height) / 2.0
        shadow_offset = max(1, int(round(font_size * 0.06))) if shadow else 0
        align = str(layer.get("align", "center")).lower()
        fill_color = parse_color(layer.get("color", "#FFFFFF"))
        shadow_color = (0, 0, 0, 210)
        outline_color = (0, 0, 0, 255)

        for index, line in enumerate(lines):
            if not line:
                continue
            line_width = draw.textlength(line, font=font)
            if align == "left":
                tx = pad
            elif align == "right":
                tx = width - pad - line_width
            else:
                tx = (width - line_width) / 2.0
            ty = top + index * (line_height + spacing)
            bbox = draw.textbbox(
                (0, 0), line, font=font, stroke_width=stroke_width
            )
            bx = -bbox[0]
            by = -bbox[1]
            if shadow:
                draw.text(
                    (tx + bx + shadow_offset, ty + by + shadow_offset),
                    line,
                    font=font,
                    fill=shadow_color,
                    stroke_width=stroke_width,
                    stroke_fill=shadow_color,
                )
            draw.text(
                (tx + bx, ty + by),
                line,
                font=font,
                fill=fill_color,
                stroke_width=stroke_width,
                stroke_fill=outline_color if outline else None,
            )

    angle = float(layer.get("rotation", 0) or 0)
    if abs(angle) > 0.001:
        rotated = tile.rotate(
            -angle, resample=Image.Resampling.BICUBIC, expand=True
        )
        px = int(round(x + width / 2.0 - rotated.width / 2.0))
        py = int(round(y + height / 2.0 - rotated.height / 2.0))
        image.paste(rotated, (px, py), rotated)
    else:
        image.paste(tile, (x, y), tile)


def parse_color(value, alpha=255):
    text = str(value).strip().lstrip("#")
    if len(text) == 3:
        text = "".join(ch * 2 for ch in text)
    try:
        r = int(text[0:2], 16)
        g = int(text[2:4], 16)
        b = int(text[4:6], 16)
    except (ValueError, IndexError):
        r, g, b = 255, 255, 255
    return (r, g, b, max(0, min(255, int(alpha))))


def normalize_hex_color(value, default="#FFFFFF"):
    text = str(value or "").strip().lstrip("#")
    if len(text) == 3:
        text = "".join(ch * 2 for ch in text)
    if len(text) != 6:
        return default
    try:
        int(text, 16)
    except ValueError:
        return default
    return "#" + text.upper()


def clamp_int(value, low, high, default):
    try:
        number = int(round(float(value)))
    except (TypeError, ValueError, OverflowError):
        return default
    return max(low, min(high, number))


def coerce_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return False


def normalize_text(value):
    return str(value).replace("\r", " ").replace("\n", " ")


def draw_bar_text(
    draw,
    text,
    size,
    y_top,
    color,
    stroke_width,
    shadow_offset,
    align,
    side_pad,
    canvas_width,
    scale,
):
    text = normalize_text(text)
    if not text:
        return
    font = get_font(max(1, int(round(size * scale))))
    stroke = max(1, int(round(stroke_width * scale))) if stroke_width > 0 else 0
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke)
    text_width = bbox[2] - bbox[0]
    scaled_width = canvas_width * scale
    if align == "right":
        left = scaled_width - side_pad * scale - text_width
    elif align == "left":
        left = side_pad * scale
    else:
        left = (scaled_width - text_width) / 2.0
    x = left - bbox[0]
    y = (y_top * scale - stroke) - bbox[1]
    shadow = max(1, int(round(shadow_offset * scale))) if shadow_offset > 0 else 0
    black = (0, 0, 0, 255)
    if shadow:
        draw.text(
            (x + shadow, y + shadow),
            text,
            font=font,
            fill=black,
            stroke_width=stroke,
            stroke_fill=black,
        )
    draw.text(
        (x, y),
        text,
        font=font,
        fill=parse_color(color),
        stroke_width=stroke,
        stroke_fill=black,
    )


def render_title(base, state, fmt, scale=1.0, text_layers=None):
    image = base.copy()
    canvas_w, _ = CANVAS[fmt]
    draw = ImageDraw.Draw(image, "RGBA")

    def s(value):
        return int(round(float(value) * scale))

    bx0 = s(state["badge_x"])
    by0 = s(state["badge_y"])
    bx1 = s(state["badge_x"] + state["badge_w"]) - 1
    by1 = s(state["badge_y"] + state["badge_h"]) - 1
    if bx1 < bx0:
        bx1 = bx0
    if by1 < by0:
        by1 = by0
    badge_alpha = max(0, min(100, int(state["badge_alpha"])))
    draw.rectangle(
        [bx0, by0, bx1, by1],
        fill=parse_color(state["badge_bg_color"], round(badge_alpha * 255 / 100)),
    )
    border = int(state["badge_border"])
    if border > 0:
        border_w = max(1, int(round(border * scale)))
        draw.rectangle(
            [bx0, by0, bx1, by1],
            outline=parse_color(state["badge_border_color"]),
            width=border_w,
        )
    badge_text = normalize_text(state["badge_text"])
    if badge_text:
        font = get_font(max(1, int(round(state["badge_font"] * scale))))
        bb = draw.textbbox((0, 0), badge_text, font=font)
        tw = bb[2] - bb[0]
        th = bb[3] - bb[1]
        box_w = bx1 - bx0 + 1
        box_h = by1 - by0 + 1
        tx = bx0 + (box_w - tw) / 2.0 - bb[0]
        ty = by0 + (box_h - th) / 2.0 - bb[1]
        draw.text((tx, ty), badge_text, font=font, fill=parse_color(state["badge_text_color"]))

    bar_y0 = s(state["bar_y"])
    bar_y1 = s(state["bar_y"] + state["bar_h"]) - 1
    if bar_y1 >= bar_y0:
        bar_alpha = max(0, min(100, int(state["bar_alpha"])))
        draw.rectangle(
            [0, bar_y0, image.width - 1, bar_y1],
            fill=parse_color(state["bar_bg_color"], round(bar_alpha * 255 / 100)),
        )

    title_y = state["bar_y"] + state["title_top_pad"]
    subtitle_y = title_y + state["title_size"] + state["title_gap"]
    draw_bar_text(
        draw,
        state["title_text"],
        state["title_size"],
        title_y,
        state["title_color"],
        3,
        3,
        state["align"],
        state["side_pad"],
        canvas_w,
        scale,
    )
    draw_bar_text(
        draw,
        state["subtitle_text"],
        state["subtitle_size"],
        subtitle_y,
        state["subtitle_color"],
        2,
        2,
        state["align"],
        state["side_pad"],
        canvas_w,
        scale,
    )
    if text_layers:
        for layer in text_layers:
            draw_text_layer(image, layer, scale)
    return image


def fmt_timestamp(seconds):
    total = max(0, int(seconds))
    return f"{total // 60}:{total % 60:02d}"


def parse_frame_rate(value):
    try:
        if not value or value in ("0/0", "N/A"):
            return 0.0
        if "/" in value:
            num, den = value.split("/", 1)
            den_f = float(den)
            return float(num) / den_f if den_f else 0.0
        return float(value)
    except (ValueError, ZeroDivisionError):
        return 0.0


def probe_video(path):
    cmd = [
        tool_path("ffprobe"),
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=40)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "ffprobe could not read the video")
    data = json.loads(result.stdout or "{}")
    streams = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
    if not streams:
        raise RuntimeError("No video stream found")
    stream = streams[0]
    try:
        width = int(stream.get("width") or 0)
        height = int(stream.get("height") or 0)
    except (TypeError, ValueError):
        width = height = 0
    if width <= 0 or height <= 0:
        raise RuntimeError("Could not determine video dimensions")
    rotation = 0.0
    for item in stream.get("side_data_list") or []:
        if "rotation" in item:
            try:
                rotation = float(item["rotation"])
                break
            except (TypeError, ValueError):
                pass
    if not rotation:
        try:
            rotation = float((stream.get("tags") or {}).get("rotate", 0) or 0)
        except (TypeError, ValueError):
            rotation = 0.0
    if abs(int(round(rotation))) % 180 == 90:
        width, height = height, width
    duration = 0.0
    for raw in (data.get("format", {}).get("duration"), stream.get("duration")):
        try:
            duration = float(raw)
            if duration > 0:
                break
        except (TypeError, ValueError):
            continue
    fps = parse_frame_rate(stream.get("avg_frame_rate")) or parse_frame_rate(
        stream.get("r_frame_rate")
    )
    if duration <= 0:
        try:
            nb_frames = int(stream.get("nb_frames") or 0)
            if nb_frames > 0 and fps > 0:
                duration = nb_frames / fps
        except (TypeError, ValueError):
            pass
    if duration <= 0:
        raise RuntimeError("Could not determine video duration")
    return {
        "width": width,
        "height": height,
        "duration": duration,
        "fps": fps,
        "rotation": rotation,
    }


def sample_timestamps(duration, count):
    if count <= 1:
        return [duration / 2.0]
    start = duration * 0.02
    end = duration * 0.98
    values = []
    for index in range(count):
        ts = start + (end - start) * index / (count - 1)
        values.append(max(0.0, min(duration - 0.001, ts)))
    return values


def probe_image(path):
    with Image.open(path) as image:
        width, height = image.size
        try:
            orientation = image.getexif().get(274)
        except Exception:
            orientation = None
        if orientation in (5, 6, 7, 8):
            width, height = height, width
    if width <= 0 or height <= 0:
        raise RuntimeError("Could not determine image dimensions")
    return width, height


class WorkerPool:
    def __init__(self, count):
        self.tasks = queue.Queue()
        for _ in range(count):
            thread = threading.Thread(target=self._run, daemon=True)
            thread.start()

    def _run(self):
        while True:
            task = self.tasks.get()
            if task is None:
                return
            try:
                task()
            except Exception:
                pass

    def submit(self, task):
        self.tasks.put(task)


class TitleGuiApp:
    def __init__(self, root, initial_path=None):
        self.root = root
        self.closed = False
        self.pool = WorkerPool(3)
        self.ui_queue = queue.Queue()
        self.tmp_root = tempfile.mkdtemp(prefix="titlegui.")
        os.makedirs(os.path.join(self.tmp_root, "base"), exist_ok=True)
        os.makedirs(os.path.join(self.tmp_root, "thumbs"), exist_ok=True)

        self._syncing = False
        self._preview_after = None
        self._rail_after = None
        self._poll_after = None
        self._placeholder = None

        self.media_id = 0
        self.frame_job_id = 0
        self.base_job_id = 0
        self.export_job_id = 0
        self.media_kind = None
        self.media_path = None
        self.media_natural = (0, 0)
        self.media_orientation = None
        self.video_info = None
        self.current_frame_count = 10

        self.video_timestamps = []
        self._thumb_pils = {}
        self._thumb_errors = {}
        self._frame_results = {}
        self._frame_cancel = None
        self._frame_job = 0
        self._frame_media = 0
        self.selected_frame = None

        self.base_full = None
        self.base_key = None
        self._base_media_id = None
        self.preview_base = None
        self.preview_base_src = None
        self.preview_base_dims = None
        self.preview_rect = (0, 0, 1, 1)
        self.preview_scale = 1.0
        self._preview_photo = None
        self._thumb_photo_refs = []
        self._thumb_boxes = []
        self._base_cancel = None

        self.active = None
        self.drag_mode = None
        self.drag_corner = None
        self.drag_origin = None
        self.drag_start = None
        self.drag_layer_id = None
        self.cursor_name = ""

        self.current_fmt = "portrait"
        self.fmt_code = "auto"
        self.state = {}
        self.state.update(STYLE_DEFAULTS)
        self.state.update(DEFAULTS["portrait"])
        self.state.update({key: "" for key in TEXT_KEYS})
        self.text_layers = []

        self.num_vars = {}
        self.text_vars = {}
        self.num_widgets = {}
        self.text_entries = {}
        self.color_buttons = {}
        self.layer_text_widget = None
        self.layer_num_vars = {}
        self.layer_num_widgets = {}
        self.layer_family_var = None
        self.layer_align_var = None
        self.layer_bold_var = None
        self.layer_italic_var = None
        self.layer_shadow_var = None
        self.layer_outline_var = None
        self.layer_bg_var = None
        self.layer_family_combo = None
        self.layer_align_combo = None
        self.layer_color_btn = None
        self.layer_bg_color_btn = None
        self.layer_list = None
        self.layer_scroll = None
        self.add_text_btn = None
        self.delete_layer_btn = None
        self._layer_detail_wrap = None
        self._layer_detail_inner = None
        self._text_text_outer = None
        self._layer_list_ids = []
        self._layer_syncing = False
        self._layer_list_syncing = False
        self._font_families = []
        self.frame_count_var = None
        self.rail_status_var = None
        self.slide_var = None
        self.slide_scale = None
        self.align_var = None
        self.fmt_var = None
        self.header_meta_var = None
        self.status_right_var = None
        self.export_btn = None

        self.root.title("TitleGUI")
        self.root.configure(bg=BG)
        self.root.geometry("1640x940")
        self.root.minsize(1320, 820)
        self._window_icon = None
        try:
            icon_path = asset_path("assets", "titlegui.png")
            if os.path.isfile(icon_path):
                self._window_icon = tk.PhotoImage(file=icon_path)
                self.root.iconphoto(True, self._window_icon)
        except tk.TclError:
            self._window_icon = None
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self._build_ui()
        self._bind_keys()
        self._set_export_enabled(False)
        self._set_placeholder(
            "TitleGUI",
            "Open an image or video to start titling",
            "Supports PNG, JPG, WebP and MP4  ·  9:16 (1080×1920) and 16:9 (1920×1080)",
        )
        self._set_status("Ready", "normal")
        self._refresh_field_limits()
        self._sync_vars_from_state()
        self._sync_layer_ui()
        self._update_header()
        self._update_info_label()
        self._poll_after = self.root.after(50, self._poll_queue)
        if initial_path:
            self.root.after(150, lambda: self.open_path(initial_path))

    def _font_family(self):
        available = set(tkfont.families(self.root))
        for name in ("Noto Sans", "DejaVu Sans", "Liberation Sans", "Noto Sans CJK SC"):
            if name in available:
                return name
        return tkfont.nametofont("TkDefaultFont").actual("family")

    def _configure_style(self):
        family = self._font_family()
        self.f_ui = tkfont.Font(root=self.root, family=family, size=10)
        self.f_small = tkfont.Font(root=self.root, family=family, size=9)
        self.f_tiny = tkfont.Font(root=self.root, family=family, size=8)
        self.f_bold = tkfont.Font(root=self.root, family=family, size=10, weight="bold")
        self.f_small_bold = tkfont.Font(root=self.root, family=family, size=9, weight="bold")
        self.f_section = tkfont.Font(root=self.root, family=family, size=8, weight="bold")
        self.f_brand = tkfont.Font(root=self.root, family=family, size=15, weight="bold")
        self.f_heading = tkfont.Font(root=self.root, family=family, size=19, weight="bold")
        self.f_rail = tkfont.Font(root=self.root, family=family, size=12, weight="bold")

        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.style = style
        style.configure(".", background=BG, foreground=TEXT, font=self.f_ui)
        style.configure("TFrame", background=BG)
        style.configure("Toolbar.TFrame", background=TOOLBAR_BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("Rail.TFrame", background=RAIL_BG)
        style.configure("TLabel", background=BG, foreground=TEXT, font=self.f_ui)
        style.configure("Panel.TLabel", background=PANEL, foreground=TEXT, font=self.f_ui)
        style.configure(
            "PanelMuted.TLabel", background=PANEL, foreground=MUTED, font=self.f_small
        )
        style.configure("Section.TLabel", background=PANEL, foreground=ACCENT, font=self.f_section)
        style.configure(
            "SectionLight.TLabel", background=BG, foreground=ACCENT, font=self.f_section
        )
        style.configure(
            "Brand.TLabel", background=TOOLBAR_BG, foreground=TEXT, font=self.f_brand
        )
        style.configure(
            "BrandSub.TLabel", background=TOOLBAR_BG, foreground=MUTED, font=self.f_tiny
        )
        style.configure(
            "HeaderMuted.TLabel", background=BG, foreground=MUTED, font=self.f_small
        )
        style.configure("Hint.TLabel", background=PANEL, foreground=MUTED, font=self.f_tiny)
        style.configure("Rail.TLabel", background=RAIL_BG, foreground=MUTED, font=self.f_small)
        style.configure(
            "RailTitle.TLabel", background=RAIL_BG, foreground=ACCENT, font=self.f_section
        )

        style.configure(
            "Dark.TEntry",
            fieldbackground=FIELD,
            foreground=TEXT,
            insertcolor=TEXT,
            bordercolor=BORDER,
            lightcolor=FIELD,
            darkcolor=FIELD,
            padding=(7, 5),
            relief="flat",
        )
        style.map(
            "Dark.TEntry",
            bordercolor=[("focus", ACCENT)],
            lightcolor=[("focus", ACCENT)],
            darkcolor=[("focus", ACCENT)],
            fieldbackground=[("disabled", PANEL2)],
            foreground=[("disabled", MUTED)],
        )
        style.configure(
            "Dark.TSpinbox",
            fieldbackground=FIELD,
            foreground=TEXT,
            insertcolor=TEXT,
            arrowcolor=MUTED,
            bordercolor=BORDER,
            lightcolor=FIELD,
            darkcolor=FIELD,
            padding=(4, 4),
            arrowsize=10,
        )
        style.map(
            "Dark.TSpinbox",
            bordercolor=[("focus", ACCENT)],
            lightcolor=[("focus", ACCENT)],
            darkcolor=[("focus", ACCENT)],
            arrowcolor=[("active", TEXT)],
            fieldbackground=[("disabled", PANEL2)],
        )
        style.configure(
            "Dark.TCombobox",
            fieldbackground=FIELD,
            background=PANEL2,
            foreground=TEXT,
            arrowcolor=MUTED,
            bordercolor=BORDER,
            lightcolor=FIELD,
            darkcolor=FIELD,
            selectbackground=FIELD,
            selectforeground=TEXT,
            padding=(7, 4),
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", FIELD)],
            foreground=[("readonly", TEXT)],
            selectbackground=[("readonly", FIELD)],
            selectforeground=[("readonly", TEXT)],
            bordercolor=[("focus", ACCENT)],
            arrowcolor=[("active", ACCENT)],
        )
        style.configure(
            "Accent.Horizontal.TScale",
            background=ACCENT,
            troughcolor=FIELD,
            bordercolor=BORDER,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
        )
        style.configure(
            "Vertical.TScrollbar",
            background=PANEL2,
            troughcolor=PANEL,
            bordercolor=PANEL,
            lightcolor=PANEL2,
            darkcolor=PANEL2,
            arrowcolor=MUTED,
        )
        style.map("Vertical.TScrollbar", background=[("active", BORDER_HI)])

        style.configure(
            "Tool.TButton",
            background=PANEL2,
            foreground=TEXT,
            bordercolor=BORDER,
            lightcolor=PANEL2,
            darkcolor=PANEL2,
            padding=(13, 7),
            font=self.f_bold,
            relief="flat",
        )
        style.map(
            "Tool.TButton",
            background=[("pressed", "#1d2833"), ("active", "#202d3a")],
            lightcolor=[("active", "#202d3a")],
            darkcolor=[("active", "#202d3a")],
            bordercolor=[("focus", ACCENT)],
        )
        style.configure(
            "PanelTool.TButton",
            background="#1b2b38",
            foreground=TEXT,
            bordercolor="#34495a",
            lightcolor="#1b2b38",
            darkcolor="#1b2b38",
            padding=(13, 7),
            font=self.f_bold,
            relief="flat",
        )
        style.map(
            "PanelTool.TButton",
            background=[("pressed", "#172530"), ("active", "#243847")],
            lightcolor=[("active", "#243847")],
            darkcolor=[("active", "#243847")],
            bordercolor=[("focus", ACCENT)],
        )
        style.configure(
            "Accent.TButton",
            background=ACCENT,
            foreground="#061318",
            bordercolor=ACCENT,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
            padding=(15, 7),
            font=self.f_bold,
            relief="flat",
        )
        style.map(
            "Accent.TButton",
            background=[("disabled", "#1a3a42"), ("pressed", "#0ea5c0"), ("active", "#67e8f9")],
            foreground=[("disabled", "#5b7a80")],
            bordercolor=[("disabled", "#1a3a42"), ("active", "#67e8f9")],
            lightcolor=[("active", "#67e8f9")],
            darkcolor=[("active", "#67e8f9")],
        )
        style.configure(
            "Small.TButton",
            background=PANEL2,
            foreground=TEXT,
            bordercolor=BORDER,
            lightcolor=PANEL2,
            darkcolor=PANEL2,
            padding=(9, 4),
            font=self.f_small_bold,
            relief="flat",
        )
        style.map(
            "Small.TButton",
            background=[("pressed", "#1d2833"), ("active", "#202d3a")],
            lightcolor=[("active", "#202d3a")],
            darkcolor=[("active", "#202d3a")],
            bordercolor=[("focus", ACCENT)],
        )

        self.root.option_add("*TCombobox*Listbox.background", FIELD)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#061318")
        self.root.option_add("*TCombobox*Listbox.font", self.f_ui)

    def _build_ui(self):
        self._configure_style()
        self.root.grid_rowconfigure(2, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self._build_toolbar()
        tk.Frame(self.root, bg=BORDER, height=1).grid(row=1, column=0, sticky="ew")
        self._build_body()
        self._build_statusbar()
        self._set_icon()

    def _set_icon(self):
        try:
            icon = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            draw = ImageDraw.Draw(icon)
            draw.rounded_rectangle([1, 1, 62, 62], radius=13, fill=(14, 21, 28, 255))
            draw.rounded_rectangle(
                [10, 10, 53, 31],
                radius=4,
                fill=(0, 0, 0, 255),
                outline=(245, 176, 65, 255),
                width=3,
            )
            draw.rectangle([8, 41, 56, 50], fill=(34, 211, 238, 255))
            draw.rectangle([12, 44, 38, 47], fill=(11, 16, 21, 255))
            self._icon_photo = ImageTk.PhotoImage(icon)
            self.root.iconphoto(True, self._icon_photo)
        except Exception:
            pass

    def _build_toolbar(self):
        toolbar = ttk.Frame(self.root, style="Toolbar.TFrame", padding=(16, 10))
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.grid_columnconfigure(3, weight=1)

        logo = tk.Canvas(toolbar, width=36, height=36, bg=TOOLBAR_BG, highlightthickness=0)
        logo.grid(row=0, column=0, padx=(0, 11))
        logo.create_rectangle(1, 1, 34, 34, fill="#091017", outline=BORDER)
        logo.create_rectangle(8, 6, 27, 17, fill="#000000", outline="#F5B041", width=2)
        logo.create_rectangle(5, 25, 30, 29, fill=ACCENT)
        logo.create_line(9, 20, 20, 20, fill="#F5D078", width=2)
        logo.create_line(9, 22, 25, 22, fill="#FFF5E1")

        brand = ttk.Frame(toolbar, style="Toolbar.TFrame")
        brand.grid(row=0, column=1, sticky="w")
        ttk.Label(brand, text="TITLEGUI", style="Brand.TLabel").pack(anchor="w")
        ttk.Label(brand, text="Image & video titler", style="BrandSub.TLabel").pack(anchor="w")

        actions = ttk.Frame(toolbar, style="Toolbar.TFrame")
        actions.grid(row=0, column=2, padx=(30, 0))
        ttk.Button(
            actions, text="Open Image…", style="Tool.TButton", command=self.open_image_dialog
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            actions, text="Open Video…", style="Tool.TButton", command=self.open_video_dialog
        ).pack(side="left")
        ttk.Button(
            actions, text="Save Template…", style="Tool.TButton", command=self.save_template
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            actions, text="Load Template…", style="Tool.TButton", command=self.load_template
        ).pack(side="left", padx=(8, 0))

        fmt_frame = ttk.Frame(toolbar, style="Toolbar.TFrame")
        fmt_frame.grid(row=0, column=4, sticky="e")
        ttk.Label(fmt_frame, text="FORMAT", style="BrandSub.TLabel").pack(
            side="left", padx=(0, 8)
        )
        self.fmt_var = tk.StringVar(value=FMT_LABEL_BY_CODE["auto"])
        self.fmt_combo = ttk.Combobox(
            fmt_frame,
            textvariable=self.fmt_var,
            values=[label for label, _ in FMT_OPTIONS],
            state="readonly",
            style="Dark.TCombobox",
            width=26,
        )
        self.fmt_combo.pack(side="left")
        self.fmt_combo.bind("<<ComboboxSelected>>", self._on_format_selected)

        self.export_btn = ttk.Button(
            toolbar, text="Export PNG…", style="Accent.TButton", command=self.export_png
        )
        self.export_btn.grid(row=0, column=5, padx=(12, 0))

    def _build_body(self):
        body = tk.Frame(self.root, bg=BG)
        body.grid(row=2, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(2, weight=1)

        left = tk.Frame(body, bg=PANEL, width=404)
        left.grid(row=0, column=0, sticky="ns")
        left.grid_propagate(False)
        left.grid_rowconfigure(0, weight=1)
        left.grid_columnconfigure(0, weight=1)

        self.left_canvas = tk.Canvas(left, bg=PANEL, highlightthickness=0, bd=0)
        self.left_canvas.grid(row=0, column=0, sticky="nsew")
        self.left_scroll = ttk.Scrollbar(
            left,
            orient="vertical",
            command=self.left_canvas.yview,
            style="Vertical.TScrollbar",
        )
        self.left_scroll.grid(row=0, column=1, sticky="ns")
        self.left_canvas.configure(yscrollcommand=self.left_scroll.set)
        self.left_inner = ttk.Frame(self.left_canvas, style="Panel.TFrame", padding=(0, 2, 0, 16))
        self.left_window = self.left_canvas.create_window(
            (0, 0), window=self.left_inner, anchor="nw"
        )
        self.left_inner.bind(
            "<Configure>",
            lambda e: self.left_canvas.configure(scrollregion=self.left_canvas.bbox("all")),
        )
        self.left_canvas.bind(
            "<Configure>",
            lambda e: self.left_canvas.itemconfigure(self.left_window, width=e.width),
        )
        self.left_canvas.bind("<Enter>", self._bind_left_wheel)
        self.left_canvas.bind("<Leave>", self._unbind_left_wheel)
        self._build_left_panel()
        self.left_inner.bind(
            "<Configure>",
            lambda e: self.left_canvas.configure(scrollregion=self.left_canvas.bbox("all")),
            add="+",
        )

        tk.Frame(body, bg=BORDER, width=1).grid(row=0, column=1, sticky="ns")

        right = tk.Frame(body, bg=BG)
        right.grid(row=0, column=2, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)
        self.right = right

        header = tk.Frame(right, bg=BG)
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(12, 8))
        ttk.Label(header, text="LIVE PREVIEW", style="SectionLight.TLabel").pack(side="left")
        self.header_meta_var = tk.StringVar(value="9:16 · 1080 × 1920")
        ttk.Label(header, textvariable=self.header_meta_var, style="HeaderMuted.TLabel").pack(
            side="left", padx=(10, 0)
        )
        ttk.Label(
            header,
            text="Drag text to move  ·  corners resize  ·  drag bar to slide",
            style="HeaderMuted.TLabel",
        ).pack(side="right")

        self.preview_wrap = tk.Frame(right, bg=BORDER)
        self.preview_wrap.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 12))
        self.preview_wrap.grid_rowconfigure(0, weight=1)
        self.preview_wrap.grid_columnconfigure(0, weight=1)
        self.preview_canvas = tk.Canvas(
            self.preview_wrap, bg=PREVIEW_BG, highlightthickness=0, bd=0, takefocus=1
        )
        self.preview_canvas.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        self.preview_canvas.bind("<Configure>", self._on_preview_configure)
        self.preview_canvas.bind("<ButtonPress-1>", self._on_preview_press)
        self.preview_canvas.bind("<B1-Motion>", self._on_preview_motion)
        self.preview_canvas.bind("<ButtonRelease-1>", self._on_preview_release)
        self.preview_canvas.bind("<Motion>", self._on_preview_hover)
        self.preview_canvas.bind("<Leave>", self._on_preview_leave)

        self.rail_frame = tk.Frame(
            right, bg=RAIL_BG, highlightbackground=BORDER, highlightthickness=1
        )
        self.rail_frame.grid_columnconfigure(0, weight=1)
        rail_head = tk.Frame(self.rail_frame, bg=RAIL_BG)
        rail_head.grid(row=0, column=0, sticky="ew", padx=12, pady=(9, 6))
        ttk.Label(rail_head, text="SOURCE FRAMES", style="RailTitle.TLabel").pack(side="left")
        ttk.Label(rail_head, text="Count", style="Rail.TLabel").pack(
            side="left", padx=(20, 6)
        )
        self.frame_count_var = tk.StringVar(value=str(self.current_frame_count))
        self.frame_count_spin = ttk.Spinbox(
            rail_head,
            from_=5,
            to=10,
            increment=1,
            textvariable=self.frame_count_var,
            width=3,
            style="Dark.TSpinbox",
            justify="center",
        )
        self.frame_count_spin.pack(side="left")
        self.frame_count_spin.bind("<Return>", self._on_frame_count_commit)
        self.frame_count_spin.bind("<FocusOut>", self._on_frame_count_commit)
        self.reextract_btn = ttk.Button(
            rail_head,
            text="Re-extract",
            style="Small.TButton",
            command=self._on_reextract,
        )
        self.reextract_btn.pack(side="left", padx=(8, 0))
        self.rail_status_var = tk.StringVar(value="")
        ttk.Label(
            rail_head, textvariable=self.rail_status_var, style="Rail.TLabel"
        ).pack(side="right")
        self.rail_canvas = tk.Canvas(
            self.rail_frame, bg=RAIL_BG, highlightthickness=0, bd=0, height=132
        )
        self.rail_canvas.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
        self.rail_canvas.bind("<Configure>", self._on_rail_configure)
        self.rail_canvas.bind("<Button-1>", self._on_rail_click)
        self.rail_canvas.bind("<Motion>", self._on_rail_hover)

    def _build_left_panel(self):
        layers_sec = self._make_section("LAYERS")
        list_row = ttk.Frame(layers_sec, style="Panel.TFrame")
        list_row.pack(fill="x", pady=(0, 5))
        self.layer_list = tk.Listbox(
            list_row,
            height=7,
            bg=FIELD,
            fg=TEXT,
            selectbackground=ACCENT,
            selectforeground="#061318",
            activestyle="none",
            exportselection=False,
            highlightthickness=0,
            bd=0,
            font=self.f_small,
        )
        self.layer_list.pack(side="left", fill="x", expand=True)
        self.layer_scroll = ttk.Scrollbar(
            list_row, orient="vertical", command=self.layer_list.yview
        )
        self.layer_scroll.pack(side="left", fill="y")
        self.layer_list.configure(yscrollcommand=self.layer_scroll.set)
        self.layer_list.bind("<<ListboxSelect>>", self._on_layer_list_select)
        layer_buttons = ttk.Frame(layers_sec, style="Panel.TFrame")
        layer_buttons.pack(fill="x", pady=(0, 4))
        self.add_text_btn = ttk.Button(
            layer_buttons,
            text="+ Add Text Layer",
            style="PanelTool.TButton",
            command=self.add_text_layer,
        )
        self.add_text_btn.pack(side="left", fill="x", expand=True)
        self.delete_layer_btn = ttk.Button(
            layer_buttons,
            text="Delete Layer",
            style="Small.TButton",
            command=self.delete_selected_layer,
            state="disabled",
        )
        self.delete_layer_btn.pack(side="left", padx=(6, 0))
        ttk.Label(
            layers_sec,
            text="Custom text layers render above the quick Top Badge and Bottom Bar. Select a layer here or click a text box on the preview.",
            style="Hint.TLabel",
            wraplength=356,
            justify="left",
        ).pack(anchor="w", pady=(0, 2))

        self._layer_detail_wrap = ttk.Frame(self.left_inner, style="Panel.TFrame")
        self._layer_detail_inner = ttk.Frame(self._layer_detail_wrap, style="Panel.TFrame")
        self._layer_detail_inner.pack(fill="x")
        ttk.Label(
            self._layer_detail_inner, text="TEXT LAYER", style="Section.TLabel"
        ).pack(anchor="w")
        tk.Frame(self._layer_detail_inner, bg=BORDER, height=1).pack(
            fill="x", pady=(4, 6)
        )
        layer_body = ttk.Frame(self._layer_detail_inner, style="Panel.TFrame")
        layer_body.pack(fill="x")
        ttk.Label(layer_body, text="Text", style="PanelMuted.TLabel").pack(anchor="w")
        self.layer_text_widget = tk.Text(
            layer_body,
            height=3,
            bg=FIELD,
            fg=TEXT,
            insertbackground=TEXT,
            selectbackground=ACCENT,
            selectforeground="#061318",
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            wrap="word",
            font=self.f_ui,
            padx=7,
            pady=5,
        )
        self.layer_text_widget.pack(fill="x", pady=(2, 5))
        self.layer_text_widget.bind("<KeyRelease>", self._on_layer_text_changed)
        self.layer_text_widget.bind("<FocusOut>", self._on_layer_text_changed)

        self._font_families = font_families()
        family_row = ttk.Frame(layer_body, style="Panel.TFrame")
        family_row.pack(fill="x", pady=3)
        ttk.Label(
            family_row, text="Font", style="PanelMuted.TLabel", width=9, anchor="w"
        ).pack(side="left")
        self.layer_family_var = tk.StringVar(value=default_font_family())
        self.layer_family_combo = ttk.Combobox(
            family_row,
            textvariable=self.layer_family_var,
            values=self._font_families,
            state="readonly",
            style="Dark.TCombobox",
            width=22,
        )
        self.layer_family_combo.pack(side="left", fill="x", expand=True)
        self.layer_family_combo.bind(
            "<<ComboboxSelected>>", self._on_layer_family_selected
        )

        self.layer_num_vars = {}
        self.layer_num_widgets = {}
        self._layer_pair_row(layer_body, ("Size", "font_size"), ("Rotation", "rotation"))
        self._layer_pair_row(layer_body, ("X", "x"), ("Y", "y"))
        self._layer_pair_row(layer_body, ("Width", "w"), ("Height", "h"))

        color_align = ttk.Frame(layer_body, style="Panel.TFrame")
        color_align.pack(fill="x", pady=3)
        color_align.columnconfigure(0, weight=1, uniform="layercolor")
        color_align.columnconfigure(1, weight=1, uniform="layercolor")
        color_group = ttk.Frame(color_align, style="Panel.TFrame")
        color_group.grid(row=0, column=0, sticky="w")
        ttk.Label(
            color_group, text="Colour", style="PanelMuted.TLabel", width=8, anchor="w"
        ).pack(side="left")
        self.layer_color_btn = tk.Button(
            color_group,
            text="",
            width=4,
            height=1,
            bg="#FFFFFF",
            activebackground="#FFFFFF",
            relief="solid",
            bd=1,
            highlightthickness=0,
            cursor="hand2",
            command=lambda: self._pick_layer_color("color"),
        )
        self.layer_color_btn.pack(side="left")
        align_group = ttk.Frame(color_align, style="Panel.TFrame")
        align_group.grid(row=0, column=1, sticky="w")
        ttk.Label(
            align_group, text="Align", style="PanelMuted.TLabel", width=6, anchor="w"
        ).pack(side="left")
        self.layer_align_var = tk.StringVar(value="Center")
        self.layer_align_combo = ttk.Combobox(
            align_group,
            textvariable=self.layer_align_var,
            values=["Center", "Left", "Right"],
            state="readonly",
            style="Dark.TCombobox",
            width=8,
        )
        self.layer_align_combo.pack(side="left")
        self.layer_align_combo.bind(
            "<<ComboboxSelected>>", self._on_layer_align_selected
        )

        toggle_row = ttk.Frame(layer_body, style="Panel.TFrame")
        toggle_row.pack(fill="x", pady=3)
        self.layer_bold_var = tk.BooleanVar(value=False)
        self.layer_italic_var = tk.BooleanVar(value=False)
        self.layer_shadow_var = tk.BooleanVar(value=False)
        self.layer_outline_var = tk.BooleanVar(value=False)
        for label, var in (
            ("Bold", self.layer_bold_var),
            ("Italic", self.layer_italic_var),
            ("Shadow", self.layer_shadow_var),
            ("Outline", self.layer_outline_var),
        ):
            tk.Checkbutton(
                toggle_row,
                text=label,
                variable=var,
                command=self._on_layer_toggle_changed,
                bg=PANEL,
                fg=TEXT,
                selectcolor=FIELD,
                activebackground=PANEL,
                activeforeground=TEXT,
                highlightthickness=0,
                bd=0,
                font=self.f_small,
            ).pack(side="left", padx=(0, 4))

        pill_row = ttk.Frame(layer_body, style="Panel.TFrame")
        pill_row.pack(fill="x", pady=3)
        self.layer_bg_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            pill_row,
            text="Background pill",
            variable=self.layer_bg_var,
            command=self._on_layer_toggle_changed,
            bg=PANEL,
            fg=TEXT,
            selectcolor=FIELD,
            activebackground=PANEL,
            activeforeground=TEXT,
            highlightthickness=0,
            bd=0,
            font=self.f_small,
        ).pack(side="left")
        ttk.Label(
            pill_row, text="Colour", style="PanelMuted.TLabel"
        ).pack(side="left", padx=(8, 4))
        self.layer_bg_color_btn = tk.Button(
            pill_row,
            text="",
            width=4,
            height=1,
            bg="#000000",
            activebackground="#000000",
            relief="solid",
            bd=1,
            highlightthickness=0,
            cursor="hand2",
            command=lambda: self._pick_layer_color("bg_color"),
        )
        self.layer_bg_color_btn.pack(side="left")
        opacity_row = ttk.Frame(layer_body, style="Panel.TFrame")
        opacity_row.pack(fill="x", pady=3)
        self._make_layer_num_field(
            opacity_row, "Opacity %", "bg_opacity", label_width=10
        ).pack(side="left")
        ttk.Label(
            layer_body,
            text="Drag in the preview to move and use the corner handles to resize. Positive rotation is clockwise.",
            style="Hint.TLabel",
            wraplength=356,
            justify="left",
        ).pack(anchor="w", pady=(4, 0))

        text_sec = self._make_section("TITLE TEXT")
        self._text_text_outer = text_sec.master
        self.text_vars = {}
        self.text_entries = {}
        for key, label in (
            ("badge_text", "Badge"),
            ("title_text", "Title"),
            ("subtitle_text", "Subtitle"),
        ):
            row = ttk.Frame(text_sec, style="Panel.TFrame")
            row.pack(fill="x", pady=3)
            ttk.Label(
                row, text=label, style="PanelMuted.TLabel", width=9, anchor="w"
            ).pack(side="left")
            var = tk.StringVar(value=self.state[key])
            self.text_vars[key] = var
            entry = ttk.Entry(row, textvariable=var, style="Dark.TEntry")
            entry.pack(side="left", fill="x", expand=True)
            self.text_entries[key] = entry
            var.trace_add(
                "write", lambda *_args, k=key: self._on_text_changed(k)
            )
        ttk.Label(
            text_sec,
            text="Colours, sizes and positions update live in the preview.",
            style="Hint.TLabel",
        ).pack(anchor="w", pady=(5, 0))

        self.num_vars = {}
        self.num_widgets = {}
        self.color_buttons = {}

        badge_sec = self._make_section("TOP BADGE")
        self._pair_row(
            badge_sec, ("X", "badge_x", True), ("Y", "badge_y", True)
        )
        self._pair_row(
            badge_sec, ("Width", "badge_w", True), ("Height", "badge_h", True)
        )
        self._pair_row(
            badge_sec,
            ("Text size", "badge_font", False),
            ("Border", "badge_border", False),
        )
        row = ttk.Frame(badge_sec, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        self._make_num_field(row, "Opacity %", "badge_alpha", compact=False).pack(side="left")
        ttk.Button(
            row, text="Fit text to box", style="Small.TButton", command=self._fit_badge_text
        ).pack(side="right")
        row = ttk.Frame(badge_sec, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        row.columnconfigure(0, weight=1, uniform="colorpair")
        row.columnconfigure(1, weight=1, uniform="colorpair")
        self._make_color_field(row, "Border", "badge_border_color").grid(
            row=0, column=0, sticky="w"
        )
        self._make_color_field(row, "Text", "badge_text_color").grid(
            row=0, column=1, sticky="w"
        )

        bar_sec = self._make_section("BOTTOM BAR")
        self._pair_row(bar_sec, ("Y", "bar_y", True), ("Height", "bar_h", True))
        slide_row = ttk.Frame(bar_sec, style="Panel.TFrame")
        slide_row.pack(fill="x", pady=(4, 4))
        ttk.Label(
            slide_row, text="Slide bar", style="PanelMuted.TLabel", width=9, anchor="w"
        ).pack(side="left")
        self.slide_var = tk.DoubleVar(value=float(self.state["bar_y"]))
        self.slide_scale = ttk.Scale(
            slide_row,
            from_=0,
            to=1920,
            orient="horizontal",
            variable=self.slide_var,
            command=self._on_slide,
            style="Accent.Horizontal.TScale",
            length=180,
        )
        self.slide_scale.pack(side="left", fill="x", expand=True)
        self._pair_row(
            bar_sec,
            ("Title size", "title_size", False),
            ("Sub size", "subtitle_size", False),
        )
        self._pair_row(
            bar_sec,
            ("Gap", "title_gap", False),
            ("Top pad", "title_top_pad", False),
        )
        self._pair_row(
            bar_sec, ("Side pad", "side_pad", False), ("Align", "align", False)
        )
        opacity_row = ttk.Frame(bar_sec, style="Panel.TFrame")
        opacity_row.pack(fill="x", pady=3)
        self._make_num_field(opacity_row, "Opacity %", "bar_alpha", compact=False).pack(
            side="left"
        )
        color_row = ttk.Frame(bar_sec, style="Panel.TFrame")
        color_row.pack(fill="x", pady=3)
        color_row.columnconfigure(0, weight=1, uniform="colorpair")
        color_row.columnconfigure(1, weight=1, uniform="colorpair")
        self._make_color_field(color_row, "Title", "title_color").grid(
            row=0, column=0, sticky="w"
        )
        self._make_color_field(color_row, "Subtitle", "subtitle_color").grid(
            row=0, column=1, sticky="w"
        )

        reset_wrap = ttk.Frame(self.left_inner, style="Panel.TFrame")
        reset_wrap.pack(fill="x", padx=14, pady=(16, 0))
        ttk.Button(
            reset_wrap, text="Reset layout", style="PanelTool.TButton", command=self.reset_layout
        ).pack(fill="x")
        ttk.Label(
            reset_wrap,
            text="Reset returns the quick Top Badge and Bottom Bar to the current format preset. Custom text layers, text, colours and opacity are kept.",
            style="Hint.TLabel",
            wraplength=356,
            justify="left",
        ).pack(fill="x", pady=(7, 0))

    def _make_section(self, title):
        section = ttk.Frame(self.left_inner, style="Panel.TFrame")
        section.pack(fill="x", padx=14, pady=(11, 0))
        ttk.Label(section, text=title, style="Section.TLabel").pack(anchor="w")
        tk.Frame(section, bg=BORDER, height=1).pack(fill="x", pady=(4, 6))
        body = ttk.Frame(section, style="Panel.TFrame")
        body.pack(fill="x")
        return body

    def _pair_row(self, parent, first, second=None):
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        row.columnconfigure(0, weight=1, uniform="pair")
        row.columnconfigure(1, weight=1, uniform="pair")

        def make(spec):
            if isinstance(spec, tuple):
                label, key, compact = spec
                if key == "align":
                    return self._make_align_field(row)
                return self._make_num_field(row, label, key, compact)
            return spec

        widget1 = make(first)
        widget1.grid(row=0, column=0, sticky="w")
        if second is not None:
            widget2 = make(second)
            widget2.grid(row=0, column=1, sticky="w")
        return row

    def _layer_pair_row(self, parent, first, second=None):
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        row.columnconfigure(0, weight=1, uniform="layerpair")
        row.columnconfigure(1, weight=1, uniform="layerpair")
        widget1 = self._make_layer_num_field(row, first[0], first[1])
        widget1.grid(row=0, column=0, sticky="w")
        if second is not None:
            widget2 = self._make_layer_num_field(row, second[0], second[1])
            widget2.grid(row=0, column=1, sticky="w")
        return row

    def _make_layer_num_field(self, parent, label, key, label_width=8):
        frame = ttk.Frame(parent, style="Panel.TFrame")
        ttk.Label(
            frame,
            text=label,
            style="PanelMuted.TLabel",
            width=label_width,
            anchor="w",
        ).pack(side="left")
        var = tk.StringVar(value="0")
        self.layer_num_vars[key] = var
        spin = ttk.Spinbox(
            frame,
            from_=-180,
            to=4000,
            increment=1,
            textvariable=var,
            width=6,
            style="Dark.TSpinbox",
            justify="center",
        )
        spin.pack(side="left")
        spin.bind("<Return>", lambda _e, k=key: self._commit_layer_num(k, True))
        spin.bind("<FocusOut>", lambda _e, k=key: self._commit_layer_num(k, False))
        spin.bind("<KP_Enter>", lambda _e, k=key: self._commit_layer_num(k, True))
        var.trace_add("write", lambda *_args, k=key: self._on_layer_num_changed(k))
        self.layer_num_widgets[key] = spin
        return frame

    def _make_num_field(self, parent, label, key, compact=True):
        frame = ttk.Frame(parent, style="Panel.TFrame")
        ttk.Label(
            frame,
            text=label,
            style="PanelMuted.TLabel",
            width=9 if compact else 11,
            anchor="w",
        ).pack(side="left")
        low, high = FIELD_RANGES[key]
        var = tk.StringVar(value=str(self.state[key]))
        self.num_vars[key] = var
        spin = ttk.Spinbox(
            frame,
            from_=low,
            to=high,
            increment=1,
            textvariable=var,
            width=6,
            style="Dark.TSpinbox",
            justify="center",
        )
        spin.pack(side="left")
        spin.bind("<Return>", lambda _e, k=key: self._commit_num(k, True))
        spin.bind("<FocusOut>", lambda _e, k=key: self._commit_num(k, False))
        spin.bind("<KP_Enter>", lambda _e, k=key: self._commit_num(k, True))
        if compact:
            var.trace_add("write", lambda *_args, k=key: self._on_num_changed(k))
        else:
            var.trace_add("write", lambda *_args, k=key: self._on_num_changed(k))
        self.num_widgets[key] = spin
        return frame

    def _make_color_field(self, parent, label, key):
        frame = ttk.Frame(parent, style="Panel.TFrame")
        ttk.Label(
            frame, text=label, style="PanelMuted.TLabel", width=8, anchor="w"
        ).pack(side="left")
        button = tk.Button(
            frame,
            text="",
            width=4,
            height=1,
            bg=self.state[key],
            activebackground=self.state[key],
            relief="solid",
            bd=1,
            highlightthickness=0,
            cursor="hand2",
            command=lambda k=key: self._pick_color(k),
        )
        button.pack(side="left")
        self.color_buttons[key] = button
        return frame

    def _make_align_field(self, parent):
        frame = ttk.Frame(parent, style="Panel.TFrame")
        ttk.Label(
            frame, text="Align", style="PanelMuted.TLabel", width=9, anchor="w"
        ).pack(side="left")
        self.align_var = tk.StringVar(value=self.state["align"].capitalize())
        combo = ttk.Combobox(
            frame,
            textvariable=self.align_var,
            values=["Center", "Left", "Right"],
            state="readonly",
            style="Dark.TCombobox",
            width=8,
        )
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>", self._on_align_selected)
        return frame

    def _build_statusbar(self):
        bar = tk.Frame(self.root, bg=STATUS_BG, highlightbackground=BORDER, highlightthickness=1)
        bar.grid(row=3, column=0, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)
        self.status_left = tk.Label(
            bar,
            text="",
            bg=STATUS_BG,
            fg=MUTED,
            font=self.f_small,
            anchor="w",
            padx=14,
            pady=6,
        )
        self.status_left.grid(row=0, column=0, sticky="ew")
        self.status_right_var = tk.StringVar(value="")
        self.status_right = tk.Label(
            bar,
            textvariable=self.status_right_var,
            bg=STATUS_BG,
            fg=MUTED,
            font=self.f_small,
            anchor="e",
            padx=14,
            pady=6,
        )
        self.status_right.grid(row=0, column=1, sticky="e")

    def _bind_left_wheel(self, _event=None):
        self.left_canvas.bind_all("<MouseWheel>", self._on_left_wheel)
        self.left_canvas.bind_all("<Button-4>", self._on_left_wheel)
        self.left_canvas.bind_all("<Button-5>", self._on_left_wheel)

    def _unbind_left_wheel(self, _event=None):
        self.left_canvas.unbind_all("<MouseWheel>")
        self.left_canvas.unbind_all("<Button-4>")
        self.left_canvas.unbind_all("<Button-5>")

    def _on_left_wheel(self, event):
        if getattr(event, "num", None) == 4:
            delta = -1
        elif getattr(event, "num", None) == 5:
            delta = 1
        else:
            delta = -1 if getattr(event, "delta", 0) > 0 else 1
        self.left_canvas.yview_scroll(delta * 2, "units")
        return "break"

    def _bind_keys(self):
        self.root.bind("<Control-o>", lambda _e: self.open_image_dialog() or "break")
        self.root.bind("<Control-O>", lambda _e: self.open_image_dialog() or "break")
        self.root.bind("<Control-s>", lambda _e: self.export_png() or "break")
        self.root.bind("<Control-S>", lambda _e: self.export_png() or "break")
        self.root.bind("<Escape>", self._on_escape)
        for key_name in ("Left", "Right", "Up", "Down"):
            self.root.bind(f"<{key_name}>", self._on_arrow)
            self.root.bind(f"<Shift-{key_name}>", self._on_arrow)

    def _on_escape(self, _event=None):
        self._set_active(None)
        self.drag_mode = None
        self.drag_layer_id = None
        self._refresh_preview()
        return "break"

    def _focus_in_text_input(self):
        widget = self.root.focus_get()
        if widget is None:
            return False
        return isinstance(
            widget,
            (
                tk.Entry,
                tk.Text,
                tk.Listbox,
                ttk.Entry,
                ttk.Spinbox,
                ttk.Combobox,
                ttk.Scale,
            ),
        ) or widget.winfo_class() in {
            "TEntry",
            "TSpinbox",
            "TCombobox",
            "TScale",
            "Entry",
            "Text",
            "Listbox",
        }

    def _on_arrow(self, event):
        if self._focus_in_text_input() or self.media_kind is None or self.base_full is None:
            return None
        state_mask = getattr(event, "state", 0)
        step = 10 if (state_mask & 0x0001) else 1
        key = event.keysym
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        changed = False
        layer = self._selected_text_layer()
        if layer is not None:
            dx = dy = 0
            if key == "Left":
                dx = -step
            elif key == "Right":
                dx = step
            elif key == "Up":
                dy = -step
            elif key == "Down":
                dy = step
            max_x = max(0, canvas_w - layer["w"])
            max_y = max(0, canvas_h - layer["h"])
            new_x = max(0, min(max_x, layer["x"] + dx))
            new_y = max(0, min(max_y, layer["y"] + dy))
            if new_x != layer["x"] or new_y != layer["y"]:
                layer["x"] = new_x
                layer["y"] = new_y
                self._sync_layer_num_vars(layer, {"x", "y"})
                changed = True
        elif self.active == "badge":
            dx = dy = 0
            if key == "Left":
                dx = -step
            elif key == "Right":
                dx = step
            elif key == "Up":
                dy = -step
            elif key == "Down":
                dy = step
            max_x = max(0, canvas_w - self.state["badge_w"])
            max_y = max(0, canvas_h - self.state["badge_h"])
            new_x = max(0, min(max_x, self.state["badge_x"] + dx))
            new_y = max(0, min(max_y, self.state["badge_y"] + dy))
            if new_x != self.state["badge_x"] or new_y != self.state["badge_y"]:
                self.state["badge_x"] = new_x
                self.state["badge_y"] = new_y
                self._sync_vars_for({"badge_x", "badge_y"})
                changed = True
        elif self.active == "bar":
            dy = 0
            if key == "Up":
                dy = -step
            elif key == "Down":
                dy = step
            if dy:
                max_y = max(0, canvas_h - self.state["bar_h"])
                new_y = max(0, min(max_y, self.state["bar_y"] + dy))
                if new_y != self.state["bar_y"]:
                    self.state["bar_y"] = new_y
                    self._sync_vars_for({"bar_y"})
                    self._update_slide_scale()
                    changed = True
        if changed:
            self._request_preview()
            return "break"
        return None

    def _on_text_changed(self, key):
        if self._syncing:
            return
        value = self.text_vars[key].get()
        if self.state[key] != value:
            self.state[key] = value
            self._request_preview()

    def _on_num_changed(self, key):
        if self._syncing:
            return
        raw = self.num_vars[key].get().strip()
        if not raw:
            return
        try:
            value = int(raw)
        except ValueError:
            return
        low, high = self._dynamic_range(key)
        if value < low or value > high:
            return
        if value == self.state[key]:
            return
        self.state[key] = value
        changed = self._enforce_geometry()
        self._sync_vars_for(set(changed) - {key})
        if key in GEOMETRY_KEYS:
            self._refresh_field_limits()
            self._update_slide_scale()
        self._request_preview()

    def _commit_num(self, key, select=False):
        raw = self.num_vars[key].get().strip()
        try:
            value = int(raw)
        except ValueError:
            value = self.state[key]
        low, high = self._dynamic_range(key)
        value = max(low, min(high, value))
        changed = value != self.state[key]
        self.state[key] = value
        clamped = self._enforce_geometry()
        self._sync_numeric_vars()
        self._refresh_field_limits()
        self._update_slide_scale()
        if changed or clamped or raw != str(value):
            self._request_preview()
        if select:
            widget = self.num_widgets.get(key)
            if widget is not None:
                widget.selection_range(0, "end")
                widget.icursor("end")
            return "break"
        return None

    def _dynamic_range(self, key):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        if key == "badge_w":
            return 48, canvas_w
        if key == "badge_h":
            return 32, canvas_h
        if key == "badge_x":
            return 0, max(0, canvas_w - self.state["badge_w"])
        if key == "badge_y":
            return 0, max(0, canvas_h - self.state["badge_h"])
        if key == "bar_h":
            return 40, canvas_h
        if key == "bar_y":
            return 0, max(0, canvas_h - self.state["bar_h"])
        return FIELD_RANGES[key]

    def _refresh_field_limits(self):
        if not self.num_widgets:
            return
        for key in GEOMETRY_KEYS:
            widget = self.num_widgets.get(key)
            if widget is None:
                continue
            low, high = self._dynamic_range(key)
            try:
                widget.configure(from_=low, to=high)
            except tk.TclError:
                pass

    def _enforce_geometry(self):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        changed = []
        state = self.state

        def clamp(key, low, high):
            value = max(low, min(high, int(state[key])))
            if value != state[key]:
                state[key] = value
                changed.append(key)

        clamp("badge_w", 48, canvas_w)
        clamp("badge_h", 32, canvas_h)
        clamp("badge_x", 0, max(0, canvas_w - state["badge_w"]))
        clamp("badge_y", 0, max(0, canvas_h - state["badge_h"]))
        clamp("bar_h", 40, canvas_h)
        clamp("bar_y", 0, max(0, canvas_h - state["bar_h"]))
        return changed

    def _sync_vars_for(self, keys):
        if not keys:
            return
        self._syncing = True
        try:
            for key in keys:
                if key in self.num_vars and key in self.state:
                    target = str(self.state[key])
                    if self.num_vars[key].get() != target:
                        self.num_vars[key].set(target)
            if "bar_y" in keys:
                self.slide_var.set(float(self.state["bar_y"]))
        finally:
            self._syncing = False

    def _sync_numeric_vars(self):
        self._syncing = True
        try:
            for key, var in self.num_vars.items():
                target = str(self.state[key])
                if var.get() != target:
                    var.set(target)
            if self.slide_var is not None:
                self.slide_var.set(float(self.state["bar_y"]))
        finally:
            self._syncing = False

    def _sync_vars_from_state(self):
        self._syncing = True
        try:
            for key, var in self.num_vars.items():
                var.set(str(self.state[key]))
            for key, var in self.text_vars.items():
                var.set(str(self.state[key]))
            if self.align_var is not None:
                self.align_var.set(str(self.state["align"]).capitalize())
            for key, button in self.color_buttons.items():
                color = self.state[key]
                button.configure(bg=color, activebackground=color)
            if self.slide_var is not None:
                canvas_h = CANVAS[self.current_fmt][1]
                max_y = max(0, canvas_h - self.state["bar_h"])
                try:
                    self.slide_scale.configure(to=max(1, max_y))
                except tk.TclError:
                    pass
                self.slide_var.set(float(min(self.state["bar_y"], max_y)))
        finally:
            self._syncing = False

    def _find_text_layer(self, layer_id):
        if not layer_id:
            return None
        for layer in self.text_layers:
            if layer.get("id") == layer_id:
                return layer
        return None

    def _selected_text_layer(self):
        return self._find_text_layer(self.active)

    def _new_text_layer(self):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        font_size = 64 if self.current_fmt == "portrait" else 72
        width = max(48, int(canvas_w * 0.72))
        height = max(32, int(font_size * 2.4))
        x = max(0, (canvas_w - width) // 2)
        y = max(0, (canvas_h - height) // 2)
        families = self._font_families or font_families()
        family = default_font_family()
        if family not in families and families:
            family = families[0]
        layer = dict(TEXT_LAYER_DEFAULTS)
        layer.update(
            {
                "id": f"txt-{uuid.uuid4().hex[:10]}",
                "x": x,
                "y": y,
                "w": width,
                "h": height,
                "font_family": family,
                "font_size": font_size,
            }
        )
        return layer

    def _layer_preview_text(self, layer):
        snippet = _clean_layer_text(layer.get("text", "")).replace("\n", " / ").strip()
        if len(snippet) > 28:
            snippet = snippet[:27] + "…"
        return f"Text · {snippet}" if snippet else "Text · (empty)"

    def _refresh_layer_list(self):
        if self.layer_list is None:
            return
        self._layer_list_syncing = True
        try:
            self.layer_list.delete(0, "end")
            self._layer_list_ids = []
            for layer in reversed(self.text_layers):
                self.layer_list.insert("end", self._layer_preview_text(layer))
                self._layer_list_ids.append(layer["id"])
            self.layer_list.insert("end", "Bottom Bar · quick preset")
            self._layer_list_ids.append("bar")
            self.layer_list.insert("end", "Top Badge · quick preset")
            self._layer_list_ids.append("badge")
            if self.active in self._layer_list_ids:
                index = self._layer_list_ids.index(self.active)
                self.layer_list.selection_set(index)
                self.layer_list.see(index)
            else:
                self.layer_list.selection_clear(0, "end")
        finally:
            self._layer_list_syncing = False
        if self.delete_layer_btn is not None:
            state = "normal" if self._selected_text_layer() is not None else "disabled"
            self.delete_layer_btn.configure(state=state)

    def _refresh_layer_inspector(self):
        if self._layer_detail_wrap is None:
            return
        layer = self._selected_text_layer()
        if layer is None:
            if self._layer_detail_wrap.winfo_manager():
                self._layer_detail_wrap.pack_forget()
            return
        if not self._layer_detail_wrap.winfo_manager():
            self._layer_detail_wrap.pack(
                fill="x", padx=14, pady=(11, 0), before=self._text_text_outer
            )
        self._load_layer_vars(layer)

    def _sync_layer_ui(self):
        self._refresh_layer_list()
        self._refresh_layer_inspector()

    def _set_active(self, layer_id):
        self.active = layer_id
        if self.layer_list is not None:
            self._sync_layer_ui()

    def _on_layer_list_select(self, _event=None):
        if self._layer_list_syncing or self.layer_list is None:
            return
        selected = self.layer_list.curselection()
        if not selected:
            return
        index = selected[0]
        if index < 0 or index >= len(self._layer_list_ids):
            return
        self.active = self._layer_list_ids[index]
        self.drag_mode = None
        self.drag_layer_id = None
        self._sync_layer_ui()
        self._refresh_preview()

    def _load_layer_vars(self, layer):
        if layer is None:
            return
        was_syncing = self._layer_syncing
        self._layer_syncing = True
        try:
            if self.layer_text_widget is not None:
                self.layer_text_widget.delete("1.0", "end")
                self.layer_text_widget.insert("1.0", str(layer.get("text", "")))
            if self.layer_family_var is not None:
                self.layer_family_var.set(
                    str(layer.get("font_family", default_font_family()))
                )
            if self.layer_align_var is not None:
                self.layer_align_var.set(str(layer.get("align", "center")).capitalize())
            for key, var in self.layer_num_vars.items():
                var.set(str(layer.get(key, 0)))
            if self.layer_bold_var is not None:
                self.layer_bold_var.set(bool(layer.get("bold", False)))
            if self.layer_italic_var is not None:
                self.layer_italic_var.set(bool(layer.get("italic", False)))
            if self.layer_shadow_var is not None:
                self.layer_shadow_var.set(bool(layer.get("shadow", True)))
            if self.layer_outline_var is not None:
                self.layer_outline_var.set(bool(layer.get("outline", False)))
            if self.layer_bg_var is not None:
                self.layer_bg_var.set(bool(layer.get("bg_enabled", False)))
            if self.layer_color_btn is not None:
                color = layer.get("color", "#FFFFFF")
                self.layer_color_btn.configure(bg=color, activebackground=color)
            if self.layer_bg_color_btn is not None:
                color = layer.get("bg_color", "#000000")
                self.layer_bg_color_btn.configure(bg=color, activebackground=color)
            self._refresh_layer_field_limits(layer)
        finally:
            self._layer_syncing = was_syncing

    def _sync_layer_num_vars(self, layer, keys=None):
        if layer is None:
            return
        was_syncing = self._layer_syncing
        self._layer_syncing = True
        try:
            for key, var in self.layer_num_vars.items():
                if keys is not None and key not in keys:
                    continue
                target = str(layer.get(key, 0))
                if var.get() != target:
                    var.set(target)
        finally:
            self._layer_syncing = was_syncing

    def _layer_dynamic_range(self, layer, key):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        if key == "w":
            return 48, canvas_w
        if key == "h":
            return 32, canvas_h
        if key == "x":
            return 0, max(0, canvas_w - int(layer.get("w", 48)))
        if key == "y":
            return 0, max(0, canvas_h - int(layer.get("h", 32)))
        if key == "font_size":
            return 8, 300
        if key == "bg_opacity":
            return 0, 100
        if key == "rotation":
            return -180, 180
        return 0, max(canvas_w, canvas_h)

    def _refresh_layer_field_limits(self, layer):
        if layer is None or not self.layer_num_widgets:
            return
        for key, widget in self.layer_num_widgets.items():
            low, high = self._layer_dynamic_range(layer, key)
            try:
                widget.configure(from_=low, to=high)
            except tk.TclError:
                pass

    def _enforce_layer_geometry(self, layer):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        changed = []

        def clamp(key, low, high):
            value = max(low, min(high, int(layer.get(key, low))))
            if value != layer.get(key):
                layer[key] = value
                changed.append(key)

        clamp("w", 48, canvas_w)
        clamp("h", 32, canvas_h)
        clamp("x", 0, max(0, canvas_w - layer["w"]))
        clamp("y", 0, max(0, canvas_h - layer["h"]))
        return changed

    def _clamp_text_layers(self):
        for layer in self.text_layers:
            self._enforce_layer_geometry(layer)

    def _on_layer_text_changed(self, _event=None):
        if self._layer_syncing or self.layer_text_widget is None:
            return
        layer = self._selected_text_layer()
        if layer is None:
            return
        text = self.layer_text_widget.get("1.0", "end-1c")
        if text != layer.get("text", ""):
            layer["text"] = text
            self._refresh_layer_list()
            self._request_preview()

    def _on_layer_num_changed(self, key):
        if self._layer_syncing:
            return
        layer = self._selected_text_layer()
        if layer is None:
            return
        raw = self.layer_num_vars[key].get().strip()
        if not raw:
            return
        try:
            value = int(raw)
        except ValueError:
            return
        low, high = self._layer_dynamic_range(layer, key)
        if value < low or value > high:
            return
        if value == layer.get(key):
            return
        layer[key] = value
        clamped = self._enforce_layer_geometry(layer)
        if clamped:
            self._sync_layer_num_vars(layer, set(clamped) - {key})
        self._refresh_layer_field_limits(layer)
        self._request_preview()

    def _commit_layer_num(self, key, select=False):
        layer = self._selected_text_layer()
        if layer is None:
            return None
        raw = self.layer_num_vars[key].get().strip()
        try:
            value = int(raw)
        except ValueError:
            value = int(layer.get(key, 0))
        low, high = self._layer_dynamic_range(layer, key)
        value = max(low, min(high, value))
        changed = value != layer.get(key)
        layer[key] = value
        clamped = self._enforce_layer_geometry(layer)
        self._sync_layer_num_vars(layer)
        self._refresh_layer_field_limits(layer)
        if changed or clamped or raw != str(value):
            self._request_preview()
        if select:
            widget = self.layer_num_widgets.get(key)
            if widget is not None:
                widget.selection_range(0, "end")
                widget.icursor("end")
            return "break"
        return None

    def _on_layer_family_selected(self, _event=None):
        if self._layer_syncing:
            return
        layer = self._selected_text_layer()
        if layer is None:
            return
        family = self.layer_family_var.get()
        if family and family != layer.get("font_family"):
            layer["font_family"] = family
            self._request_preview()

    def _on_layer_align_selected(self, _event=None):
        if self._layer_syncing:
            return
        layer = self._selected_text_layer()
        if layer is None:
            return
        value = self.layer_align_var.get().lower()
        if value in {"center", "left", "right"} and value != layer.get("align"):
            layer["align"] = value
            self._request_preview()

    def _on_layer_toggle_changed(self):
        if self._layer_syncing:
            return
        layer = self._selected_text_layer()
        if layer is None:
            return
        layer["bold"] = bool(self.layer_bold_var.get())
        layer["italic"] = bool(self.layer_italic_var.get())
        layer["shadow"] = bool(self.layer_shadow_var.get())
        layer["outline"] = bool(self.layer_outline_var.get())
        layer["bg_enabled"] = bool(self.layer_bg_var.get())
        self._request_preview()

    def _pick_layer_color(self, prop):
        layer = self._selected_text_layer()
        if layer is None:
            return
        current = layer.get(prop, "#FFFFFF")
        chosen = colorchooser.askcolor(
            color=current,
            parent=self.root,
            title=f"Choose text layer {prop.replace('_', ' ')}",
        )
        if chosen and chosen[1]:
            value = str(chosen[1]).upper()
            layer[prop] = value
            button = self.layer_color_btn if prop == "color" else self.layer_bg_color_btn
            if button is not None:
                button.configure(bg=value, activebackground=value)
            self._request_preview()

    def add_text_layer(self):
        layer = self._new_text_layer()
        self.text_layers.append(layer)
        self.drag_mode = None
        self.drag_layer_id = None
        self._set_active(layer["id"])
        self._request_preview()
        self._set_status(
            "Added text layer — drag it on the preview or edit it in the left panel",
            "ok",
        )

    def delete_selected_layer(self):
        layer = self._selected_text_layer()
        if layer is None:
            self._set_status(
                "Select a custom text layer to delete — the Top Badge and Bottom Bar presets stay in place",
                "normal",
            )
            return
        index = self.text_layers.index(layer)
        self.text_layers.pop(index)
        self.drag_mode = None
        self.drag_layer_id = None
        next_id = None
        if self.text_layers:
            next_id = self.text_layers[min(index, len(self.text_layers) - 1)]["id"]
        self._set_active(next_id)
        self._request_preview()
        self._set_status("Deleted custom text layer", "normal")

    def _template_initial_dir(self):
        if self.media_path:
            directory = os.path.dirname(os.path.abspath(self.media_path))
            if os.path.isdir(directory):
                return directory
        return os.getcwd()

    def _default_template_name(self):
        if self.media_path:
            return f"{Path(self.media_path).stem}.titlegui"
        return "titlegui-template.titlegui"

    def save_template(self):
        self._on_layer_text_changed()
        target = filedialog.asksaveasfilename(
            parent=self.root,
            title="Save TitleGUI Template",
            initialdir=self._template_initial_dir(),
            initialfile=self._default_template_name(),
            defaultextension=".titlegui",
            filetypes=[
                ("TitleGUI template", "*.titlegui"),
                ("JSON files", "*.json"),
                ("All files", "*.*"),
            ],
        )
        if not target:
            self._set_status("Template save cancelled", "normal")
            return
        if not os.path.splitext(target)[1]:
            target += ".titlegui"
        payload = {
            "app": "TitleGUI",
            "version": 1,
            "format": self.current_fmt,
            "state": dict(self.state),
            "text_layers": [dict(layer) for layer in self.text_layers],
        }
        tmp = None
        try:
            directory = os.path.dirname(os.path.abspath(target)) or "."
            tmp = os.path.join(
                directory, f".{Path(target).name}.{uuid.uuid4().hex}.tmp"
            )
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, ensure_ascii=False)
            os.replace(tmp, target)
        except Exception as exc:
            try:
                if tmp and os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            self._show_error("Save template failed", str(exc))
            return
        self._set_status(f"Saved TitleGUI template → {target}", "ok")

    def load_template(self):
        path = filedialog.askopenfilename(
            parent=self.root,
            title="Load TitleGUI Template",
            initialdir=self._template_initial_dir(),
            filetypes=[
                ("TitleGUI template", "*.titlegui"),
                ("JSON files", "*.json"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            self._set_status("Template load cancelled", "normal")
            return
        try:
            with open(path, "r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except Exception as exc:
            self._show_error("Load template failed", str(exc))
            return
        if not isinstance(payload, dict) or not isinstance(payload.get("state"), dict):
            self._show_error(
                "Invalid template",
                "The selected file is not a valid TitleGUI template.",
            )
            return
        try:
            new_state = self._sanitize_template_state(payload["state"])
            new_layers = self._sanitize_template_layers(
                payload.get("text_layers", [])
            )
        except Exception as exc:
            self._show_error("Invalid template", str(exc))
            return
        self.state.clear()
        self.state.update(new_state)
        self.text_layers = new_layers
        self.drag_mode = None
        self.drag_layer_id = None
        self.active = self.text_layers[-1]["id"] if self.text_layers else None
        self._sync_vars_from_state()
        self._refresh_field_limits()
        self._update_slide_scale()
        self._sync_layer_ui()
        self._request_preview()
        saved_fmt = payload.get("format")
        suffix = ""
        if saved_fmt in CANVAS and saved_fmt != self.current_fmt:
            suffix = (
                f" (saved for {ORIENT_LABEL[saved_fmt]}; placed on "
                f"{ORIENT_LABEL[self.current_fmt]} canvas)"
            )
        self._set_status(f"Loaded TitleGUI template → {path}{suffix}", "ok")

    def _sanitize_template_state(self, raw):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        state = {}
        state.update(STYLE_DEFAULTS)
        state.update(DEFAULTS[self.current_fmt])
        state.update({key: "" for key in TEXT_KEYS})
        numeric_keys = (
            "badge_x",
            "badge_y",
            "badge_w",
            "badge_h",
            "badge_font",
            "badge_border",
            "badge_alpha",
            "bar_y",
            "bar_h",
            "bar_alpha",
            "title_size",
            "subtitle_size",
            "title_gap",
            "title_top_pad",
            "side_pad",
        )
        for key in numeric_keys:
            low, high = FIELD_RANGES[key]
            state[key] = clamp_int(raw.get(key, state[key]), low, high, state[key])
        state["badge_w"] = clamp_int(state["badge_w"], 48, canvas_w, state["badge_w"])
        state["badge_h"] = clamp_int(state["badge_h"], 32, canvas_h, state["badge_h"])
        state["badge_x"] = clamp_int(
            state["badge_x"],
            0,
            max(0, canvas_w - state["badge_w"]),
            state["badge_x"],
        )
        state["badge_y"] = clamp_int(
            state["badge_y"],
            0,
            max(0, canvas_h - state["badge_h"]),
            state["badge_y"],
        )
        state["bar_h"] = clamp_int(state["bar_h"], 40, canvas_h, state["bar_h"])
        state["bar_y"] = clamp_int(
            state["bar_y"],
            0,
            max(0, canvas_h - state["bar_h"]),
            state["bar_y"],
        )
        for key in (
            "badge_bg_color",
            "badge_border_color",
            "badge_text_color",
            "bar_bg_color",
            "title_color",
            "subtitle_color",
        ):
            state[key] = normalize_hex_color(raw.get(key, state[key]), state[key])
        for key in TEXT_KEYS:
            value = raw.get(key, state[key])
            state[key] = "" if value is None else str(value)
        align = str(raw.get("align", state["align"])).lower()
        if align in {"left", "center", "right"}:
            state["align"] = align
        return state

    def _sanitize_template_layers(self, raw):
        if raw is None:
            return []
        if not isinstance(raw, list):
            raise ValueError("Template text_layers must be a list.")
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        default_family = default_font_family()
        seen_ids = set()
        layers = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            layer_id = str(item.get("id", "") or "").strip()
            if not layer_id or layer_id in {"badge", "bar"} or layer_id in seen_ids:
                layer_id = f"txt-{uuid.uuid4().hex[:10]}"
            seen_ids.add(layer_id)
            font_size = clamp_int(
                item.get("font_size", TEXT_LAYER_DEFAULTS["font_size"]),
                8,
                300,
                64,
            )
            default_w = max(48, int(canvas_w * 0.72))
            default_h = max(32, int(font_size * 2.4))
            width = clamp_int(item.get("w", default_w), 48, canvas_w, default_w)
            height = clamp_int(item.get("h", default_h), 32, canvas_h, default_h)
            x = clamp_int(
                item.get("x", (canvas_w - width) // 2),
                0,
                max(0, canvas_w - width),
                (canvas_w - width) // 2,
            )
            y = clamp_int(
                item.get("y", (canvas_h - height) // 2),
                0,
                max(0, canvas_h - height),
                (canvas_h - height) // 2,
            )
            family = item.get("font_family", default_family)
            if not isinstance(family, str) or not family.strip():
                family = default_family
            text_value = item.get("text", TEXT_LAYER_DEFAULTS["text"])
            if text_value is None:
                text_value = ""
            elif not isinstance(text_value, str):
                text_value = str(text_value)
            align = str(item.get("align", "center")).lower()
            if align not in {"left", "center", "right"}:
                align = "center"
            layers.append(
                {
                    "id": layer_id,
                    "text": text_value,
                    "x": x,
                    "y": y,
                    "w": width,
                    "h": height,
                    "font_family": family.strip(),
                    "font_size": font_size,
                    "color": normalize_hex_color(
                        item.get("color", "#FFFFFF"), "#FFFFFF"
                    ),
                    "bold": coerce_bool(item.get("bold", False)),
                    "italic": coerce_bool(item.get("italic", False)),
                    "shadow": coerce_bool(item.get("shadow", True)),
                    "outline": coerce_bool(item.get("outline", False)),
                    "bg_enabled": coerce_bool(item.get("bg_enabled", False)),
                    "bg_color": normalize_hex_color(
                        item.get("bg_color", "#000000"), "#000000"
                    ),
                    "bg_opacity": clamp_int(item.get("bg_opacity", 70), 0, 100, 70),
                    "rotation": clamp_int(item.get("rotation", 0), -180, 180, 0),
                    "align": align,
                }
            )
        return layers

    def _update_slide_scale(self):
        if self.slide_scale is None:
            return
        canvas_h = CANVAS[self.current_fmt][1]
        max_y = max(0, canvas_h - self.state["bar_h"])
        self._syncing = True
        try:
            self.slide_scale.configure(to=max(1, max_y))
            self.slide_var.set(float(min(self.state["bar_y"], max_y)))
        finally:
            self._syncing = False

    def _on_slide(self, value):
        if self._syncing:
            return
        try:
            proposed = int(round(float(value)))
        except (TypeError, ValueError):
            return
        low, high = self._dynamic_range("bar_y")
        proposed = max(low, min(high, proposed))
        if proposed == self.state["bar_y"]:
            return
        self.state["bar_y"] = proposed
        self._syncing = True
        try:
            self.num_vars["bar_y"].set(str(proposed))
            self.slide_var.set(float(proposed))
        finally:
            self._syncing = False
        self._request_preview()

    def _on_align_selected(self, _event=None):
        if self._syncing:
            return
        value = self.align_var.get().lower()
        if value in {"center", "left", "right"} and value != self.state["align"]:
            self.state["align"] = value
            self._request_preview()

    def _pick_color(self, key):
        current = self.state[key]
        chosen = colorchooser.askcolor(
            color=current,
            parent=self.root,
            title=f"Choose {key.replace('_', ' ')}",
        )
        if chosen and chosen[1]:
            value = str(chosen[1]).upper()
            self.state[key] = value
            button = self.color_buttons.get(key)
            if button is not None:
                button.configure(bg=value, activebackground=value)
            self._request_preview()

    def _fit_badge_text(self):
        text = normalize_text(self.state["badge_text"]).strip()
        if not text:
            self._set_status("Enter badge text first, then use Fit text to box", "normal")
            return
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        box_w = min(int(self.state["badge_w"]), canvas_w)
        box_h = min(int(self.state["badge_h"]), canvas_h)
        border = int(self.state["badge_border"])
        pad = max(7, border + 4)
        max_w = max(1, box_w - 2 * pad)
        max_h = max(1, box_h - 2 * pad)
        probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        low, high = 8, 300
        best = low
        while low <= high:
            mid = (low + high) // 2
            font = get_font(mid)
            bb = probe.textbbox((0, 0), text, font=font)
            if (bb[2] - bb[0]) <= max_w and (bb[3] - bb[1]) <= max_h:
                best = mid
                low = mid + 1
            else:
                high = mid - 1
        self.state["badge_font"] = best
        self._sync_vars_for({"badge_font"})
        self._request_preview()
        self._set_status(f"Badge text fitted to size {best}", "ok")

    def _apply_layout_defaults(self):
        self.state.update(DEFAULTS[self.current_fmt])

    def reset_layout(self):
        self._apply_layout_defaults()
        self._enforce_geometry()
        self._sync_vars_from_state()
        self._refresh_field_limits()
        self._set_active(None)
        self.drag_mode = None
        self.drag_layer_id = None
        self._request_preview()
        self._set_status(
            f"Quick badge and bar reset to the {ORIENT_LABEL[self.current_fmt]} preset — custom layers, text, colours and opacity kept",
            "normal",
        )

    def _compute_effective_fmt(self):
        if self.fmt_code == "auto":
            return self.media_orientation or "portrait"
        return self.fmt_code

    def _on_format_selected(self, _event=None):
        label = self.fmt_var.get()
        code = FMT_BY_LABEL.get(label, "auto")
        self.fmt_code = code
        new_fmt = self._compute_effective_fmt()
        if new_fmt == self.current_fmt:
            self._update_header()
            self._update_info_label()
            return
        self.current_fmt = new_fmt
        self._apply_layout_defaults()
        self._enforce_geometry()
        self._clamp_text_layers()
        self._sync_vars_from_state()
        self._refresh_field_limits()
        self._set_active(None)
        self.drag_mode = None
        self.drag_layer_id = None
        self._update_header()
        self._update_info_label()
        if self.media_kind == "video":
            self._redraw_rail()
        if self.media_kind == "image":
            self.base_full = None
            self.preview_base = None
            self._set_export_enabled(False)
            self._set_placeholder(
                "Preparing image…",
                f"Fitting source into {ORIENT_LABEL[self.current_fmt]} canvas",
                f"{CANVAS[self.current_fmt][0]} × {CANVAS[self.current_fmt][1]}",
            )
            self._request_image_base()
        elif self.media_kind == "video":
            if self.selected_frame is not None and self.selected_frame < len(
                self.video_timestamps
            ):
                self._start_video_base_for_frame(self.selected_frame)
            else:
                self.base_full = None
                self.preview_base = None
                self._set_export_enabled(False)
                self._set_placeholder(
                    "Select a frame below to preview",
                    f"Output canvas is now {ORIENT_LABEL[self.current_fmt]}",
                    f"{CANVAS[self.current_fmt][0]} × {CANVAS[self.current_fmt][1]}",
                )
        else:
            self._set_placeholder(
                "TitleGUI",
                "Open an image or video to start titling",
                f"Output preset: {ORIENT_LABEL[self.current_fmt]} · {CANVAS[self.current_fmt][0]} × {CANVAS[self.current_fmt][1]}",
            )
        self._set_status(
            f"Format set to {ORIENT_LABEL[self.current_fmt]} — layout reset to preset",
            "normal",
        )

    def _update_header(self):
        label = ORIENT_LABEL[self.current_fmt]
        width, height = CANVAS[self.current_fmt]
        if self.header_meta_var is not None:
            self.header_meta_var.set(f"{label} · {width} × {height}")

    def _update_info_label(self):
        if self.status_right_var is None:
            return
        if self.media_kind is None or not self.media_path:
            self.status_right_var.set("")
            return
        name = Path(self.media_path).name
        width, height = CANVAS[self.current_fmt]
        if self.media_kind == "video" and self.video_info:
            nat_w, nat_h = self.media_natural
            duration = self.video_info.get("duration", 0)
            self.status_right_var.set(
                f"{name}  ·  {duration:.1f} s  ·  {nat_w} × {nat_h}  →  {width} × {height}"
            )
        else:
            nat_w, nat_h = self.media_natural
            self.status_right_var.set(
                f"{name}  ·  {nat_w} × {nat_h}  →  {width} × {height}"
            )

    def _set_status(self, text, kind="normal"):
        if not hasattr(self, "status_left"):
            return
        colors = {"normal": "#a8b6c5", "ok": OK, "error": ERROR, "accent": ACCENT}
        self.status_left.configure(text=text, fg=colors.get(kind, "#a8b6c5"))

    def _set_export_enabled(self, enabled):
        if self.export_btn is not None:
            self.export_btn.configure(state="normal" if enabled else "disabled")

    def _set_placeholder(self, heading, subtitle="", note="", error=False):
        self._placeholder = (heading, subtitle, note, error)
        if self.base_full is None:
            self._draw_placeholder()

    def _draw_placeholder(self):
        canvas = self.preview_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 420)
        height = max(canvas.winfo_height(), 320)
        cx = width / 2.0
        cy = height / 2.0
        heading, subtitle, note, is_error = self._placeholder or (
            "TitleGUI",
            "",
            "",
            False,
        )

        badge_w, badge_h = 108, 46
        top = cy - 128
        canvas.create_rectangle(
            cx - badge_w / 2,
            top,
            cx + badge_w / 2,
            top + badge_h,
            fill="#05090d",
            outline=WARN_COLOR,
            width=3,
        )
        canvas.create_text(
            cx,
            top + badge_h / 2,
            text="TITLE",
            fill="#f8fafc",
            font=self.f_small_bold,
        )
        bar_w, bar_h = 168, 42
        canvas.create_rectangle(
            cx - bar_w / 2, top + 59, cx + bar_w / 2, top + 59 + bar_h, fill="#0a121a", outline=""
        )
        canvas.create_line(
            cx - 62, top + 73, cx + 62, top + 73, fill="#F5D078", width=4
        )
        canvas.create_line(
            cx - 48, top + 86, cx + 48, top + 86, fill="#FFF5E1", width=2
        )
        canvas.create_line(cx - 25, top + 132, cx + 25, top + 132, fill=ACCENT, width=2)
        canvas.create_text(
            cx,
            cy + 28,
            text=heading[:72],
            fill=ERROR if is_error else TEXT,
            font=self.f_heading,
        )
        if subtitle:
            canvas.create_text(
                cx,
                cy + 64,
                text=subtitle[:96],
                fill=MUTED,
                font=self.f_ui,
            )
        if note:
            canvas.create_text(
                cx,
                cy + 92,
                text=note[:130],
                fill="#617385",
                font=self.f_small,
            )

    def _on_preview_configure(self, _event=None):
        if self.closed:
            return
        if self.base_full is None:
            if self._preview_after is not None:
                try:
                    self.root.after_cancel(self._preview_after)
                except tk.TclError:
                    pass
                self._preview_after = None
            self._preview_after = self.root.after(15, self._do_preview_after)
        else:
            self._request_preview(delay=15)

    def _request_preview(self, delay=8):
        if self.closed:
            return
        if self._preview_after is not None:
            return
        self._preview_after = self.root.after(delay, self._do_preview_after)

    def _do_preview_after(self):
        self._preview_after = None
        if self.closed:
            return
        if self.base_full is None:
            self._draw_placeholder()
        else:
            self._refresh_preview()

    def _refresh_preview(self):
        if self.closed:
            return
        if self.base_full is None:
            self._draw_placeholder()
            return
        canvas = self.preview_canvas
        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        if cw < 20 or ch < 20:
            return
        full_w, full_h = CANVAS[self.current_fmt]
        pad = 24
        avail_w = max(1, cw - 2 * pad)
        avail_h = max(1, ch - 2 * pad)
        scale = min(avail_w / full_w, avail_h / full_h)
        pw = max(2, int(round(full_w * scale)))
        ph = max(2, int(round(full_h * scale)))
        if pw > avail_w:
            pw = avail_w
            scale = pw / full_w
            ph = max(2, int(round(full_h * scale)))
        if ph > avail_h:
            ph = avail_h
            scale = ph / full_h
            pw = max(2, int(round(full_w * scale)))
        self.preview_scale = pw / full_w
        ox = (cw - pw) // 2
        oy = (ch - ph) // 2
        self.preview_rect = (ox, oy, pw, ph)

        if (
            self.preview_base is None
            or self.preview_base_src is not self.base_full
            or self.preview_base_dims != (pw, ph)
        ):
            self.preview_base = self.base_full.resize((pw, ph), Image.Resampling.LANCZOS)
            self.preview_base_src = self.base_full
            self.preview_base_dims = (pw, ph)
        rendered = render_title(
            self.preview_base,
            self.state,
            self.current_fmt,
            self.preview_scale,
            self.text_layers,
        )
        try:
            photo = ImageTk.PhotoImage(rendered)
        except Exception:
            photo = None
        canvas.delete("all")
        if photo is not None:
            self._preview_photo = photo
            canvas.create_image(ox, oy, anchor="nw", image=photo)
        self._draw_overlays(ox, oy, pw, ph)

    def _draw_overlays(self, ox, oy, pw, ph):
        canvas = self.preview_canvas
        layer = self._selected_text_layer()
        if layer is not None:
            lx0, ly0, lx1, ly1 = self._layer_screen_rect(layer)
            canvas.create_rectangle(
                lx0, ly0, lx1, ly1, outline=ACCENT, width=2, dash=(6, 4)
            )
            self._draw_overlay_handles(canvas, lx0, ly0, lx1, ly1)
            return
        scale = self.preview_scale
        state = self.state
        bx0 = ox + state["badge_x"] * scale
        by0 = oy + state["badge_y"] * scale
        bx1 = ox + (state["badge_x"] + state["badge_w"]) * scale
        by1 = oy + (state["badge_y"] + state["badge_h"]) * scale
        bar_y0 = oy + state["bar_y"] * scale
        bar_y1 = oy + (state["bar_y"] + state["bar_h"]) * scale
        if self.active == "badge":
            canvas.create_rectangle(
                bx0, by0, bx1, by1, outline=ACCENT, width=2, dash=(6, 4)
            )
        elif self.active == "bar":
            canvas.create_rectangle(
                ox + 1,
                bar_y0,
                ox + pw - 1,
                min(oy + ph - 1, bar_y1),
                outline=ACCENT,
                width=2,
                dash=(6, 4),
            )
        self._draw_overlay_handles(canvas, bx0, by0, bx1, by1)

    def _draw_overlay_handles(self, canvas, x0, y0, x1, y1):
        handle = 4
        for hx, hy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            canvas.create_rectangle(
                hx - handle - 1,
                hy - handle - 1,
                hx + handle + 1,
                hy + handle + 1,
                fill="#061318",
                outline=ACCENT,
                width=1,
            )
            canvas.create_rectangle(
                hx - handle + 1,
                hy - handle + 1,
                hx + handle - 1,
                hy + handle - 1,
                fill=ACCENT,
                outline="",
            )

    def _layer_screen_rect(self, layer):
        ox, oy, _pw, _ph = self.preview_rect
        scale = self.preview_scale
        x0 = ox + layer["x"] * scale
        y0 = oy + layer["y"] * scale
        x1 = ox + (layer["x"] + layer["w"]) * scale
        y1 = oy + (layer["y"] + layer["h"]) * scale
        return x0, y0, x1, y1

    def _to_full_coords(self, sx, sy):
        ox, oy, _pw, _ph = self.preview_rect
        if self.preview_scale <= 0:
            return 0.0, 0.0
        return (sx - ox) / self.preview_scale, (sy - oy) / self.preview_scale

    def _badge_screen_geometry(self):
        ox, oy, _pw, _ph = self.preview_rect
        scale = self.preview_scale
        bx0 = ox + self.state["badge_x"] * scale
        by0 = oy + self.state["badge_y"] * scale
        bx1 = ox + (self.state["badge_x"] + self.state["badge_w"]) * scale
        by1 = oy + (self.state["badge_y"] + self.state["badge_h"]) * scale
        return bx0, by0, bx1, by1

    def _hit_rect_corner(self, sx, sy, x0, y0, x1, y1):
        corners = {
            "top_left": (x0, y0),
            "top_right": (x1, y0),
            "bottom_left": (x0, y1),
            "bottom_right": (x1, y1),
        }
        best = None
        best_dist = 10.5
        for name, (cx, cy) in corners.items():
            dist = max(abs(sx - cx), abs(sy - cy))
            if dist <= best_dist:
                best_dist = dist
                best = name
        return best

    def _hit_corner(self, sx, sy):
        if self.base_full is None:
            return None
        bx0, by0, bx1, by1 = self._badge_screen_geometry()
        return self._hit_rect_corner(sx, sy, bx0, by0, bx1, by1)

    def _hit_layer_corner(self, layer, sx, sy):
        x0, y0, x1, y1 = self._layer_screen_rect(layer)
        return self._hit_rect_corner(sx, sy, x0, y0, x1, y1)

    def _hit_custom_layer(self, fx, fy):
        for layer in reversed(self.text_layers):
            if (
                layer["x"] <= fx <= layer["x"] + layer["w"]
                and layer["y"] <= fy <= layer["y"] + layer["h"]
            ):
                return layer
        return None

    def _set_cursor(self, name):
        mapped = {
            "top_left": "top_left_corner",
            "top_right": "top_right_corner",
            "bottom_left": "bottom_left_corner",
            "bottom_right": "bottom_right_corner",
        }.get(name, name)
        if mapped == self.cursor_name:
            return
        try:
            self.preview_canvas.configure(cursor=mapped)
            self.cursor_name = mapped
        except tk.TclError:
            try:
                self.preview_canvas.configure(cursor="")
                self.cursor_name = ""
            except tk.TclError:
                pass

    def _on_preview_press(self, event):
        self.preview_canvas.focus_set()
        if self.base_full is None:
            return
        sx, sy = float(event.x), float(event.y)
        fx, fy = self._to_full_coords(sx, sy)
        selected_layer = self._selected_text_layer()
        if selected_layer is not None:
            corner = self._hit_layer_corner(selected_layer, sx, sy)
            if corner is not None:
                self.drag_mode = "layer_resize"
                self.drag_corner = corner
                self.drag_layer_id = selected_layer["id"]
                self.drag_origin = (fx, fy)
                self.drag_start = {
                    "x": selected_layer["x"],
                    "y": selected_layer["y"],
                    "w": selected_layer["w"],
                    "h": selected_layer["h"],
                }
                self._refresh_preview()
                return
        hit_layer = self._hit_custom_layer(fx, fy)
        if hit_layer is not None:
            self._set_active(hit_layer["id"])
            self.drag_mode = "move_layer"
            self.drag_layer_id = hit_layer["id"]
            self.drag_origin = (fx, fy)
            self.drag_start = {
                "x": hit_layer["x"],
                "y": hit_layer["y"],
                "w": hit_layer["w"],
                "h": hit_layer["h"],
            }
            self._set_cursor("fleur")
            self._refresh_preview()
            return
        corner = self._hit_corner(sx, sy)
        state = self.state
        if corner is not None:
            self._set_active("badge")
            self.drag_mode = "resize"
            self.drag_corner = corner
            self.drag_layer_id = None
            self.drag_origin = (fx, fy)
            self.drag_start = {
                "x": state["badge_x"],
                "y": state["badge_y"],
                "w": state["badge_w"],
                "h": state["badge_h"],
            }
            self._refresh_preview()
            return
        if (
            state["badge_x"] <= fx <= state["badge_x"] + state["badge_w"]
            and state["badge_y"] <= fy <= state["badge_y"] + state["badge_h"]
        ):
            self._set_active("badge")
            self.drag_mode = "move_badge"
            self.drag_layer_id = None
            self.drag_origin = (fx, fy)
            self.drag_start = {
                "x": state["badge_x"],
                "y": state["badge_y"],
                "w": state["badge_w"],
                "h": state["badge_h"],
            }
            self._set_cursor("fleur")
            self._refresh_preview()
            return
        if state["bar_y"] <= fy <= state["bar_y"] + state["bar_h"]:
            self._set_active("bar")
            self.drag_mode = "move_bar"
            self.drag_layer_id = None
            self.drag_origin = (fx, fy)
            self.drag_start = {"y": state["bar_y"]}
            self._set_cursor("sb_v_double_arrow")
            self._refresh_preview()
            return
        self._set_active(None)
        self.drag_mode = None
        self.drag_layer_id = None
        self._set_cursor("")
        self._refresh_preview()

    def _on_preview_motion(self, event):
        if self.drag_mode is None or self.base_full is None:
            return
        sx, sy = float(event.x), float(event.y)
        fx, fy = self._to_full_coords(sx, sy)
        ox, oy = self.drag_origin
        dx = fx - ox
        dy = fy - oy
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        state = self.state
        changed = False
        if self.drag_mode in {"move_layer", "layer_resize"}:
            layer = self._find_text_layer(self.drag_layer_id)
            if layer is None:
                return
            start = self.drag_start
            if self.drag_mode == "move_layer":
                max_x = max(0, canvas_w - start["w"])
                max_y = max(0, canvas_h - start["h"])
                new_x = int(round(max(0, min(max_x, start["x"] + dx))))
                new_y = int(round(max(0, min(max_y, start["y"] + dy))))
                if new_x != layer["x"] or new_y != layer["y"]:
                    layer["x"] = new_x
                    layer["y"] = new_y
                    self._sync_layer_num_vars(layer, {"x", "y"})
                    changed = True
            else:
                left = float(start["x"])
                top = float(start["y"])
                right = float(start["x"] + start["w"])
                bottom = float(start["y"] + start["h"])
                corner = self.drag_corner
                if "left" in corner:
                    left = max(0.0, min(right - 48.0, left + dx))
                if "right" in corner:
                    right = min(float(canvas_w), max(left + 48.0, right + dx))
                if "top" in corner:
                    top = max(0.0, min(bottom - 32.0, top + dy))
                if "bottom" in corner:
                    bottom = min(float(canvas_h), max(top + 32.0, bottom + dy))
                new_x = int(round(left))
                new_y = int(round(top))
                new_w = max(48, int(round(right - left)))
                new_h = max(32, int(round(bottom - top)))
                if (
                    new_x != layer["x"]
                    or new_y != layer["y"]
                    or new_w != layer["w"]
                    or new_h != layer["h"]
                ):
                    layer["x"] = new_x
                    layer["y"] = new_y
                    layer["w"] = new_w
                    layer["h"] = new_h
                    self._enforce_layer_geometry(layer)
                    self._sync_layer_num_vars(layer)
                    self._refresh_layer_field_limits(layer)
                    changed = True
            if changed:
                self._request_preview(delay=4)
            return
        if self.drag_mode == "move_badge":
            start = self.drag_start
            max_x = max(0, canvas_w - start["w"])
            max_y = max(0, canvas_h - start["h"])
            new_x = int(round(max(0, min(max_x, start["x"] + dx))))
            new_y = int(round(max(0, min(max_y, start["y"] + dy))))
            if new_x != state["badge_x"] or new_y != state["badge_y"]:
                state["badge_x"] = new_x
                state["badge_y"] = new_y
                self._sync_vars_for({"badge_x", "badge_y"})
                changed = True
        elif self.drag_mode == "resize":
            start = self.drag_start
            left = float(start["x"])
            top = float(start["y"])
            right = float(start["x"] + start["w"])
            bottom = float(start["y"] + start["h"])
            corner = self.drag_corner
            if "left" in corner:
                left = max(0.0, min(right - 48.0, left + dx))
            if "right" in corner:
                right = min(float(canvas_w), max(left + 48.0, right + dx))
            if "top" in corner:
                top = max(0.0, min(bottom - 32.0, top + dy))
            if "bottom" in corner:
                bottom = min(float(canvas_h), max(top + 32.0, bottom + dy))
            new_x = int(round(left))
            new_y = int(round(top))
            new_w = max(48, int(round(right - left)))
            new_h = max(32, int(round(bottom - top)))
            if (
                new_x != state["badge_x"]
                or new_y != state["badge_y"]
                or new_w != state["badge_w"]
                or new_h != state["badge_h"]
            ):
                state["badge_x"] = new_x
                state["badge_y"] = new_y
                state["badge_w"] = new_w
                state["badge_h"] = new_h
                self._enforce_geometry()
                self._sync_vars_for({"badge_x", "badge_y", "badge_w", "badge_h"})
                self._refresh_field_limits()
                changed = True
        elif self.drag_mode == "move_bar":
            start = self.drag_start
            max_y = max(0, canvas_h - state["bar_h"])
            new_y = int(round(max(0, min(max_y, start["y"] + dy))))
            if new_y != state["bar_y"]:
                state["bar_y"] = new_y
                self._sync_vars_for({"bar_y"})
                self._update_slide_scale()
                changed = True
        if changed:
            self._request_preview(delay=4)

    def _on_preview_release(self, _event):
        if self.drag_mode is not None:
            self.drag_mode = None
            self.drag_layer_id = None
            self.drag_origin = None
            self.drag_start = None
            self._on_preview_hover(_event)

    def _on_preview_hover(self, event):
        if self.drag_mode is not None or self.base_full is None:
            return
        sx, sy = float(event.x), float(event.y)
        selected_layer = self._selected_text_layer()
        if selected_layer is not None:
            corner = self._hit_layer_corner(selected_layer, sx, sy)
            if corner is not None:
                self._set_cursor(corner)
                return
        fx, fy = self._to_full_coords(sx, sy)
        if self._hit_custom_layer(fx, fy) is not None:
            self._set_cursor("fleur")
            return
        corner = self._hit_corner(sx, sy)
        if corner is not None:
            self._set_cursor(corner)
            return
        state = self.state
        if (
            state["badge_x"] <= fx <= state["badge_x"] + state["badge_w"]
            and state["badge_y"] <= fy <= state["badge_y"] + state["badge_h"]
        ):
            self._set_cursor("fleur")
            return
        if state["bar_y"] <= fy <= state["bar_y"] + state["bar_h"]:
            self._set_cursor("sb_v_double_arrow")
            return
        self._set_cursor("")

    def _on_preview_leave(self, _event):
        if self.drag_mode is None:
            self._set_cursor("")

    def _source_signature(self, path):
        try:
            st = os.stat(path)
            return f"{os.path.abspath(path)}|{st.st_size}|{st.st_mtime_ns}"
        except OSError:
            return os.path.abspath(path)

    def _base_key(self, path, fmt, kind, ts):
        raw = f"{self._source_signature(path)}|{fmt}|{kind}|{ts if ts is not None else ''}"
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:24]

    def _thumb_key(self, path, ts):
        raw = f"{self._source_signature(path)}|thumb240|{ts:.6f}"
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:24]

    def _ffmpeg_base_command(self, path, fmt, kind, ts, output):
        width, height = CANVAS[fmt]
        vf = (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
        )
        cmd = [tool_path("ffmpeg"), "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
        if kind == "video":
            cmd += ["-ss", f"{ts:.6f}"]
        cmd += ["-i", path]
        if kind == "video":
            cmd += ["-map", "0:v:0"]
        cmd += [
            "-vf",
            vf,
            "-frames:v",
            "1",
            "-update",
            "1",
            "-an",
            "-sn",
            output,
        ]
        return cmd

    def _submit_base_work(self, job_id, media_id, key, path, fmt, kind, ts):
        dest = os.path.join(self.tmp_root, "base", f"{key}.png")
        cancel = threading.Event()
        self._base_cancel = cancel

        def work():
            if cancel.is_set():
                return
            try:
                if not os.path.exists(dest):
                    tmp = os.path.join(
                        self.tmp_root,
                        "base",
                        f"{key}.{uuid.uuid4().hex}.part.png",
                    )
                    cmd = self._ffmpeg_base_command(path, fmt, kind, ts, tmp)
                    result = subprocess.run(
                        cmd, capture_output=True, text=True, timeout=180
                    )
                    if cancel.is_set():
                        try:
                            os.remove(tmp)
                        except OSError:
                            pass
                        return
                    if result.returncode != 0:
                        try:
                            os.remove(tmp)
                        except OSError:
                            pass
                        message = (result.stderr or "").strip().splitlines()
                        raise RuntimeError(message[-1] if message else "ffmpeg failed")
                    os.replace(tmp, dest)
                with Image.open(dest) as opened:
                    image = opened.convert("RGB")
                expected = CANVAS[fmt]
                if image.size != expected:
                    raise RuntimeError(
                        f"Unexpected prepared size {image.size[0]}×{image.size[1]}"
                    )
                self.ui_queue.put(("base", job_id, media_id, key, image, None))
            except Exception as exc:
                self.ui_queue.put(("base", job_id, media_id, key, None, str(exc)))

        self.pool.submit(work)

    def _request_image_base(self):
        if self.media_kind != "image" or not self.media_path:
            return
        self.base_job_id += 1
        job_id = self.base_job_id
        key = self._base_key(self.media_path, self.current_fmt, "image", None)
        self.base_full = None
        self.base_key = None
        self.preview_base = None
        self._set_export_enabled(False)
        self._update_header()
        self._update_info_label()
        self._submit_base_work(
            job_id, self.media_id, key, self.media_path, self.current_fmt, "image", None
        )

    def open_image_dialog(self):
        path = filedialog.askopenfilename(
            parent=self.root,
            title="Open Image",
            filetypes=[
                ("Image files", "*.png *.PNG *.jpg *.JPG *.jpeg *.JPEG *.webp *.WEBP *.bmp *.BMP *.tif *.TIF *.tiff *.TIFF"),
                ("All files", "*.*"),
            ],
        )
        if path:
            self.open_path(path, kind="image")

    def open_video_dialog(self):
        path = filedialog.askopenfilename(
            parent=self.root,
            title="Open Video",
            filetypes=[
                ("Video files", "*.mp4 *.MP4 *.mov *.MOV *.m4v *.M4V *.mkv *.MKV *.webm *.WEBM *.avi *.AVI"),
                ("MP4 files", "*.mp4 *.MP4"),
                ("All files", "*.*"),
            ],
        )
        if path:
            self.open_path(path, kind="video")

    def open_path(self, path, kind=None):
        if not path or not os.path.isfile(path):
            self._show_error("File not found", f"Could not find: {path}")
            return
        if kind is None:
            suffix = Path(path).suffix.lower()
            kind = "video" if suffix in VIDEO_SUFFIXES else "image"
        if kind == "video":
            self._open_video(path)
        else:
            self._open_image(path)

    def _cancel_old_jobs(self):
        if self._frame_cancel is not None:
            self._frame_cancel.set()
            self._frame_cancel = None
        if self._base_cancel is not None:
            self._base_cancel.set()
            self._base_cancel = None

    def _open_image(self, path):
        try:
            natural_w, natural_h = probe_image(path)
        except Exception as exc:
            self._show_error("Cannot open image", str(exc))
            return
        self._cancel_old_jobs()
        self.media_id += 1
        self.frame_job_id += 1
        self.base_job_id += 1
        self.media_kind = "image"
        self.media_path = path
        self.media_natural = (natural_w, natural_h)
        self.media_orientation = "portrait" if natural_h > natural_w else "landscape"
        self.video_info = None
        self.video_timestamps = []
        self._thumb_pils = {}
        self._thumb_errors = {}
        self._frame_results = {}
        self.selected_frame = None
        self.base_full = None
        self.base_key = None
        self.preview_base = None
        self.drag_mode = None
        self.drag_layer_id = None
        self._set_active(None)
        self._hide_rail()
        new_fmt = self._compute_effective_fmt()
        if new_fmt != self.current_fmt:
            self.current_fmt = new_fmt
            self._apply_layout_defaults()
            self._enforce_geometry()
            self._clamp_text_layers()
            self._sync_vars_from_state()
            self._refresh_field_limits()
        self._update_header()
        self._update_info_label()
        self.root.title(f"{Path(path).name} — TitleGUI")
        self._set_export_enabled(False)
        self._set_placeholder(
            "Preparing image…",
            Path(path).name,
            f"Fitting into {ORIENT_LABEL[self.current_fmt]} · {CANVAS[self.current_fmt][0]} × {CANVAS[self.current_fmt][1]}",
        )
        self._set_status(f"Loading image: {Path(path).name}", "normal")
        self._request_image_base()

    def _open_video(self, path):
        try:
            info = probe_video(path)
        except Exception as exc:
            self._show_error("Cannot open video", str(exc))
            return
        self._cancel_old_jobs()
        self.media_id += 1
        self.frame_job_id += 1
        self.base_job_id += 1
        self.media_kind = "video"
        self.media_path = path
        self.media_natural = (info["width"], info["height"])
        self.media_orientation = (
            "portrait" if info["height"] > info["width"] else "landscape"
        )
        self.video_info = info
        self.video_timestamps = []
        self._thumb_pils = {}
        self._thumb_errors = {}
        self._frame_results = {}
        self.selected_frame = None
        self.base_full = None
        self.base_key = None
        self.preview_base = None
        self.drag_mode = None
        self.drag_layer_id = None
        self._set_active(None)
        try:
            count = int(self.frame_count_var.get())
        except (TypeError, ValueError):
            count = 10
        if count < 5 or count > 10:
            count = 10
        self.current_frame_count = count
        self.frame_count_var.set(str(count))
        new_fmt = self._compute_effective_fmt()
        if new_fmt != self.current_fmt:
            self.current_fmt = new_fmt
            self._apply_layout_defaults()
            self._enforce_geometry()
            self._clamp_text_layers()
            self._sync_vars_from_state()
            self._refresh_field_limits()
        self._update_header()
        self._update_info_label()
        self.root.title(f"{Path(path).name} — TitleGUI")
        self._set_export_enabled(False)
        self._show_rail()
        self._set_status(f"Probing video frames: {Path(path).name}", "normal")
        self._start_frames()

    def _show_rail(self):
        self.rail_frame.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 14))
        self.rail_frame.tkraise()

    def _hide_rail(self):
        self.rail_frame.grid_remove()

    def _start_frames(self):
        if self.media_kind != "video" or not self.video_info or not self.media_path:
            return
        try:
            count = int(self.frame_count_var.get())
        except (TypeError, ValueError):
            count = self.current_frame_count
        count = max(5, min(10, count))
        self.current_frame_count = count
        if self.frame_count_var.get() != str(count):
            self.frame_count_var.set(str(count))
        if self._frame_cancel is not None:
            self._frame_cancel.set()
        cancel = threading.Event()
        self._frame_cancel = cancel
        self.frame_job_id += 1
        job_id = self.frame_job_id
        media_id = self.media_id
        self.base_job_id += 1
        if self._base_cancel is not None:
            self._base_cancel.set()
            self._base_cancel = None
        self.selected_frame = None
        self.base_full = None
        self.base_key = None
        self.preview_base = None
        self._set_active(None)
        self.drag_mode = None
        self.drag_layer_id = None
        self._thumb_pils = {}
        self._thumb_errors = {}
        self._frame_results = {}
        duration = float(self.video_info["duration"])
        self.video_timestamps = sample_timestamps(duration, count)
        self._frame_job = job_id
        self._frame_media = media_id
        self._set_export_enabled(False)
        self._update_info_label()
        self.rail_status_var.set(f"Extracting 0/{count}…")
        self._set_status(
            f"Extracting {count} candidate frames from {Path(self.media_path).name}…",
            "normal",
        )
        self._set_placeholder(
            "Extracting candidate frames…",
            Path(self.media_path).name,
            f"{count} frames  ·  {duration:.1f} s source",
        )
        self._redraw_rail()

        path = self.media_path
        for index, ts in enumerate(self.video_timestamps):
            self._submit_thumb_work(media_id, job_id, index, ts, path, cancel)

    def _submit_thumb_work(self, media_id, job_id, index, ts, path, cancel):
        key = self._thumb_key(path, ts)
        dest = os.path.join(self.tmp_root, "thumbs", f"{key}.jpg")

        def work():
            if cancel.is_set():
                return
            try:
                if not os.path.exists(dest):
                    tmp = os.path.join(
                        self.tmp_root,
                        "thumbs",
                        f"{key}.{uuid.uuid4().hex}.part.jpg",
                    )
                    cmd = [
                        tool_path("ffmpeg"),
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-nostdin",
                        "-y",
                        "-ss",
                        f"{ts:.6f}",
                        "-i",
                        path,
                        "-map",
                        "0:v:0",
                        "-vf",
                        "scale=-2:240",
                        "-frames:v",
                        "1",
                        "-update",
                        "1",
                        "-q:v",
                        "2",
                        "-an",
                        "-sn",
                        tmp,
                    ]
                    result = subprocess.run(
                        cmd, capture_output=True, text=True, timeout=90
                    )
                    if cancel.is_set():
                        try:
                            os.remove(tmp)
                        except OSError:
                            pass
                        return
                    if result.returncode != 0:
                        try:
                            os.remove(tmp)
                        except OSError:
                            pass
                        lines = (result.stderr or "").strip().splitlines()
                        raise RuntimeError(lines[-1] if lines else "ffmpeg failed")
                    os.replace(tmp, dest)
                with Image.open(dest) as opened:
                    thumb = opened.convert("RGB")
                self.ui_queue.put(
                    ("thumb", media_id, job_id, index, ts, thumb, None)
                )
            except Exception as exc:
                self.ui_queue.put(
                    ("thumb", media_id, job_id, index, ts, None, str(exc))
                )

        self.pool.submit(work)

    def _on_frame_count_commit(self, _event=None):
        raw = self.frame_count_var.get().strip()
        try:
            value = int(raw)
        except ValueError:
            value = self.current_frame_count
        if value < 5 or value > 10:
            value = self.current_frame_count
        self.frame_count_var.set(str(value))
        if self.media_kind == "video" and value != self.current_frame_count:
            self.current_frame_count = value
            self._start_frames()
        else:
            self.current_frame_count = value

    def _on_reextract(self):
        if self.media_kind != "video":
            return
        raw = self.frame_count_var.get().strip()
        try:
            value = int(raw)
        except ValueError:
            value = self.current_frame_count
        if value < 5 or value > 10:
            value = self.current_frame_count
        self.frame_count_var.set(str(value))
        self.current_frame_count = value
        self._start_frames()

    def _on_rail_configure(self, _event=None):
        if self.closed or self.media_kind != "video":
            return
        if self._rail_after is not None:
            return
        self._rail_after = self.root.after(30, self._rail_resize_redraw)

    def _rail_resize_redraw(self):
        self._rail_after = None
        if not self.closed and self.media_kind == "video":
            self._redraw_rail()

    def _redraw_rail(self):
        if self.closed or self.media_kind != "video":
            return
        canvas = self.rail_canvas
        cw = canvas.winfo_width()
        if cw <= 1:
            return
        timestamps = self.video_timestamps
        count = len(timestamps)
        canvas.delete("all")
        self._thumb_boxes = []
        self._thumb_photo_refs = []
        if count == 0:
            canvas.configure(height=104)
            return
        if self.current_fmt == "portrait":
            cols = min(count, 10)
        else:
            cols = min(count, 5)
        rows = (count + cols - 1) // cols
        gap = 8
        pad_x = 10
        pad_y = 6
        label_h = 22
        nat_w, nat_h = self.media_natural
        aspect = (nat_w / nat_h) if nat_w and nat_h else 9 / 16
        base_thumb_h = 92
        slot_w = (cw - 2 * pad_x - (cols - 1) * gap) / max(1, cols)
        thumb_h = float(base_thumb_h)
        thumb_w = thumb_h * aspect
        min_cell_w = 62
        if thumb_w > slot_w:
            thumb_w = slot_w
            thumb_h = thumb_w / aspect
        if self.current_fmt == "portrait":
            cell_w = max(thumb_w, min_cell_w)
            if cell_w > slot_w:
                cell_w = slot_w
                thumb_w = min(thumb_w, cell_w - 2)
                thumb_h = thumb_w / aspect
        else:
            cell_w = thumb_w
        cell_w = max(24.0, cell_w)
        thumb_w = max(16.0, max(0.0, thumb_w))
        thumb_h = max(16.0, thumb_h)
        total_w = cols * cell_w + (cols - 1) * gap
        start_x = max(pad_x, (cw - total_w) / 2.0)
        row_h = thumb_h + 4 + label_h
        total_h = int(round(rows * row_h + max(0, rows - 1) * gap + 2 * pad_y))
        canvas.configure(height=max(104, total_h))
        for index in range(count):
            row_idx = index // cols
            col_idx = index % cols
            x0 = start_x + col_idx * (cell_w + gap)
            y0 = pad_y + row_idx * (row_h + gap)
            x1 = x0 + cell_w
            y1 = y0 + row_h
            selected = index == self.selected_frame
            outline = ACCENT if selected else BORDER
            width = 2 if selected else 1
            canvas.create_rectangle(
                x0, y0, x1, y1, fill="#101a24", outline=outline, width=width
            )
            ix0 = x0 + (cell_w - thumb_w) / 2.0
            iy0 = y0 + 3
            thumb = self._thumb_pils.get(index)
            if thumb is not None:
                tw = max(1, int(round(thumb_w)))
                th = max(1, int(round(thumb_h)))
                try:
                    resized = thumb.resize((tw, th), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(resized)
                    self._thumb_photo_refs.append(photo)
                    canvas.create_image(ix0, iy0, anchor="nw", image=photo)
                except Exception:
                    canvas.create_rectangle(
                        ix0, iy0, ix0 + thumb_w, iy0 + thumb_h, fill="#070b0f", outline=""
                    )
                    canvas.create_text(
                        ix0 + thumb_w / 2,
                        iy0 + thumb_h / 2,
                        text="!",
                        fill=ERROR,
                        font=self.f_bold,
                    )
            else:
                canvas.create_rectangle(
                    ix0, iy0, ix0 + thumb_w, iy0 + thumb_h, fill="#070b0f", outline=""
                )
                mark = "!" if index in self._thumb_errors else "…"
                mark_color = ERROR if index in self._thumb_errors else MUTED
                canvas.create_text(
                    ix0 + thumb_w / 2,
                    iy0 + thumb_h / 2,
                    text=mark,
                    fill=mark_color,
                    font=self.f_bold,
                )
            label = f"{index + 1} · {fmt_timestamp(timestamps[index])}"
            canvas.create_text(
                x0 + cell_w / 2.0,
                y0 + thumb_h + 13,
                text=label,
                fill=ACCENT if selected else MUTED,
                font=self.f_tiny,
            )
            self._thumb_boxes.append((x0, y0, x1, y1, index))
        self._update_rail_status()

    def _update_rail_status(self):
        count = len(self.video_timestamps)
        if count == 0:
            self.rail_status_var.set("")
            return
        ok = sum(1 for img in self._thumb_pils.values() if img is not None)
        done = len(self._frame_results)
        if done < count:
            self.rail_status_var.set(f"Extracting {done}/{count}…")
        else:
            self.rail_status_var.set(f"{ok}/{count} frames ready")

    def _on_rail_click(self, event):
        index = self._thumb_index_at(event.x, event.y)
        if index is not None:
            self._select_frame(index)

    def _on_rail_hover(self, event):
        index = self._thumb_index_at(event.x, event.y)
        self.rail_canvas.configure(cursor="hand2" if index is not None else "")

    def _thumb_index_at(self, x, y):
        for x0, y0, x1, y1, index in self._thumb_boxes:
            if x0 <= x <= x1 and y0 <= y <= y1:
                return index
        return None

    def _select_frame(self, index):
        if self.media_kind != "video":
            return
        if index < 0 or index >= len(self.video_timestamps):
            return
        if self._thumb_pils.get(index) is None and index in self._thumb_errors:
            return
        if (
            index == self.selected_frame
            and self.base_full is not None
            and self.media_id == self._base_media_id
        ):
            return
        self._start_video_base_for_frame(index)

    def _start_video_base_for_frame(self, index):
        if self.media_kind != "video" or not self.media_path:
            return
        if index < 0 or index >= len(self.video_timestamps):
            return
        self.selected_frame = index
        self._set_active(None)
        self.drag_mode = None
        self.drag_layer_id = None
        self.base_job_id += 1
        if self._base_cancel is not None:
            self._base_cancel.set()
            self._base_cancel = None
        self.base_full = None
        self.base_key = None
        self.preview_base = None
        self._set_export_enabled(False)
        ts = self.video_timestamps[index]
        self._base_media_id = self.media_id
        self._redraw_rail()
        self._set_placeholder(
            f"Loading frame {index + 1} of {len(self.video_timestamps)}…",
            Path(self.media_path).name,
            f"Timestamp {fmt_timestamp(ts)}  ·  {ORIENT_LABEL[self.current_fmt]}",
        )
        self._set_status(
            f"Loading frame {index + 1} at {fmt_timestamp(ts)}…",
            "normal",
        )
        job_id = self.base_job_id
        key = self._base_key(self.media_path, self.current_fmt, "video", f"{ts:.6f}")
        self._submit_base_work(
            job_id,
            self.media_id,
            key,
            self.media_path,
            self.current_fmt,
            "video",
            ts,
        )

    def _on_thumb_event(self, media_id, job_id, index, ts, image, error):
        if media_id != self.media_id or job_id != self.frame_job_id:
            return
        if self.media_kind != "video":
            return
        total = len(self.video_timestamps)
        if index < 0 or index >= total:
            return
        if index in self._frame_results:
            return
        if image is not None:
            self._thumb_pils[index] = image
        else:
            self._thumb_errors[index] = error or "extraction failed"
        self._frame_results[index] = image is not None
        if self.selected_frame is None and index == 0 and image is not None:
            self._start_video_base_for_frame(0)
        self._redraw_rail()
        if len(self._frame_results) >= total:
            self._on_frames_complete()

    def _on_frames_complete(self):
        total = len(self.video_timestamps)
        ok_indices = sorted(
            i for i in range(total) if self._thumb_pils.get(i) is not None
        )
        if not ok_indices:
            first_error = next(iter(self._thumb_errors.values()), "ffmpeg failed")
            self._set_status(f"Could not extract frames: {first_error}", "error")
            self._set_placeholder(
                "Could not extract frames",
                Path(self.media_path).name if self.media_path else "",
                first_error[:120],
                error=True,
            )
            return
        if self.selected_frame is None:
            self._start_video_base_for_frame(ok_indices[0])
        self._update_rail_status()

    def _on_base_event(self, job_id, media_id, key, image, error):
        if job_id != self.base_job_id or media_id != self.media_id:
            return
        if image is None:
            self.base_full = None
            self.base_key = None
            self._base_media_id = None
            self.preview_base = None
            self._set_export_enabled(False)
            self._set_status(f"Could not prepare base image: {error}", "error")
            self._set_placeholder(
                "Could not load media",
                Path(self.media_path).name if self.media_path else "",
                (error or "ffmpeg failed")[:120],
                error=True,
            )
            return
        self.base_full = image
        self.base_key = key
        self.preview_base = None
        self._base_media_id = media_id
        self._set_export_enabled(True)
        self._refresh_preview()
        if self.media_kind == "image":
            self._set_status(
                "Image ready — drag the badge to move, corners to resize, or drag the bar to slide",
                "ok",
            )
        elif self.media_kind == "video" and self.selected_frame is not None:
            ts = self.video_timestamps[self.selected_frame]
            self._set_status(
                f"Frame {self.selected_frame + 1} at {fmt_timestamp(ts)} ready — adjust and export PNG",
                "ok",
            )

    def _poll_queue(self):
        if self.closed:
            return
        try:
            for _ in range(80):
                event = self.ui_queue.get_nowait()
                kind = event[0]
                if kind == "thumb":
                    _, media_id, job_id, index, ts, image, error = event
                    self._on_thumb_event(media_id, job_id, index, ts, image, error)
                elif kind == "base":
                    _, job_id, media_id, key, image, error = event
                    self._on_base_event(job_id, media_id, key, image, error)
                elif kind == "export":
                    _, job_id, path, error = event
                    self._on_export_event(job_id, path, error)
        except queue.Empty:
            pass
        if not self.closed:
            self._poll_after = self.root.after(50, self._poll_queue)

    def _default_export_name(self):
        if not self.media_path:
            return "titled.png"
        stem = Path(self.media_path).stem
        if self.media_kind == "video" and self.selected_frame is not None:
            ts = self.video_timestamps[self.selected_frame]
            total = int(max(0, ts))
            minutes, seconds = divmod(total, 60)
            return f"{stem}_f{self.selected_frame + 1:02d}_{minutes:02d}m{seconds:02d}s_title.png"
        return f"{stem}_title.png"

    def export_png(self):
        self._on_layer_text_changed()
        if self.base_full is None:
            self._set_status("Nothing to export yet — open an image or select a video frame", "normal")
            return
        if not self.media_path:
            return
        target = filedialog.asksaveasfilename(
            parent=self.root,
            title="Export titled PNG",
            initialdir=os.path.dirname(self.media_path) or os.getcwd(),
            initialfile=self._default_export_name(),
            defaultextension=".png",
            filetypes=[("PNG image", "*.png"), ("All files", "*.*")],
        )
        if not target:
            self._set_status("Export cancelled", "normal")
            return
        if not target.lower().endswith(".png"):
            target += ".png"
        self.export_job_id += 1
        job_id = self.export_job_id
        base = self.base_full
        state = dict(self.state)
        layers = [dict(layer) for layer in self.text_layers]
        fmt = self.current_fmt
        self._set_export_enabled(False)
        self._set_status(f"Exporting {Path(target).name}…", "normal")

        def work():
            try:
                rendered = render_title(base, state, fmt, 1.0, layers)
                directory = os.path.dirname(os.path.abspath(target)) or "."
                tmp = os.path.join(
                    directory, f".{Path(target).name}.{uuid.uuid4().hex}.tmp.png"
                )
                rendered.save(tmp, "PNG")
                os.replace(tmp, target)
                self.ui_queue.put(("export", job_id, target, None))
            except Exception as exc:
                try:
                    if "tmp" in locals() and os.path.exists(tmp):
                        os.remove(tmp)
                except OSError:
                    pass
                self.ui_queue.put(("export", job_id, target, str(exc)))

        self.pool.submit(work)

    def _on_export_event(self, job_id, path, error):
        if job_id != self.export_job_id:
            return
        if self.base_full is not None:
            self._set_export_enabled(True)
        if error:
            self._set_status(f"Export failed: {error}", "error")
            messagebox.showerror(
                "Export failed", f"Could not export PNG:\n{error}", parent=self.root
            )
        else:
            self._set_status(f"Exported PNG → {path}", "ok")

    def _show_error(self, title, message):
        self._set_status(f"{title}: {message}", "error")
        try:
            messagebox.showerror(title, message, parent=self.root)
        except tk.TclError:
            pass

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.media_id += 1
        self.frame_job_id += 1
        self.base_job_id += 1
        if self._frame_cancel is not None:
            self._frame_cancel.set()
        if self._base_cancel is not None:
            self._base_cancel.set()
        for attr in ("_poll_after", "_preview_after", "_rail_after"):
            after_id = getattr(self, attr, None)
            if after_id is not None:
                try:
                    self.root.after_cancel(after_id)
                except tk.TclError:
                    pass
                setattr(self, attr, None)
        try:
            self._unbind_left_wheel()
        except Exception:
            pass
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        shutil.rmtree(self.tmp_root, ignore_errors=True)


WARN_COLOR = "#F5B041"


def main():
    initial = None
    for arg in sys.argv[1:]:
        if arg in ("-h", "--help"):
            print("Usage: titlegui [MEDIA]")
            print("Open an image or MP4 video in the TitleGUI editor.")
            print("  -V, --version  Show version and exit")
            return 0
        if arg in ("-V", "--version"):
            print(f"TitleGUI {__version__}")
            return 0
        if initial is None:
            initial = arg
    root = tk.Tk()
    app = TitleGuiApp(root, initial_path=initial)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

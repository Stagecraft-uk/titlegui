# SPDX-License-Identifier: GPL-3.0-or-later
"""Pillow-based compositor with native C image operations.

All geometry is expressed in canvas pixels. Image and text layers are
premultiplied RGBA and composited using Pillow's native alpha compositing.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from ..core.config import PreviewQuality
from ..text.fonts import bundled_font_path, curved_text_points, resolve_font
from .models import LayerSpec, RenderDocument, Shadow


def _parse_color(value: str, default: tuple[int, int, int, int] = (255, 255, 255, 255)) -> tuple[int, int, int, int]:
    text = str(value or "").strip().lstrip("#")
    if len(text) == 6:
        try:
            return (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16), 255)
        except ValueError:
            return default
    return default


def _ease(kind: str, progress: float) -> float:
    t = max(0.0, min(1.0, float(progress)))
    if kind == "ease_in":
        return t * t
    if kind == "ease_out":
        return 1.0 - (1.0 - t) * (1.0 - t)
    if kind == "ease_in_out":
        return t * t * (3.0 - 2.0 * t)
    return t


def transition_opacity(layer: LayerSpec, seconds: float) -> float:
    opacity = max(0.0, min(1.0, float(layer.opacity)))
    if layer.transition_in not in ("", "none") and layer.transition_in_duration > 0:
        elapsed = seconds - layer.start
        if 0 <= elapsed < layer.transition_in_duration:
            opacity *= _ease(layer.transition_in, elapsed / layer.transition_in_duration)
    if layer.end is not None and layer.transition_out not in ("", "none") and layer.transition_out_duration > 0:
        remaining = layer.end - seconds
        if 0 < remaining < layer.transition_out_duration:
            opacity *= _ease(layer.transition_out, remaining / layer.transition_out_duration)
    return max(0.0, min(1.0, opacity))


def _apply_opacity(image: Image.Image, opacity: float) -> Image.Image:
    if opacity >= 0.999:
        return image
    result = image.copy()
    alpha = result.getchannel("A").point(lambda value: int(value * opacity))
    result.putalpha(alpha)
    return result


def _shadow_layer(image: Image.Image, shadow: Shadow) -> tuple[Image.Image, tuple[int, int]]:
    alpha = image.getchannel("A")
    if shadow.spread > 0:
        size = int(round(shadow.spread * 2))
        alpha = alpha.filter(ImageFilter.MaxFilter(size if size % 2 == 1 else size + 1))
    if shadow.blur > 0:
        alpha = alpha.filter(ImageFilter.GaussianBlur(float(shadow.blur)))
    alpha = alpha.point(lambda value: int(value * max(0.0, min(1.0, shadow.opacity))))
    color = _parse_color(shadow.color, (0, 0, 0, 255))
    shaded = Image.new("RGBA", image.size, (color[0], color[1], color[2], 0))
    shaded.putalpha(alpha)
    return shaded, (int(round(shadow.offset_x)), int(round(shadow.offset_y)))


def _render_text(layer: LayerSpec) -> Image.Image:
    style = ("Bold" if layer.bold else "") + ("Italic" if layer.italic else "")
    style = style or "Regular"
    font_path = resolve_font(layer.font_family, style)
    try:
        if font_path:
            font = ImageFont.truetype(font_path, max(4, int(layer.font_size)))
        else:
            font = ImageFont.load_default()
    except OSError:
        font = ImageFont.load_default()
    text = layer.text or ""
    if not text:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    color = _parse_color(layer.color)
    if abs(layer.curve) > 0.01:
        return _render_curved_text(text, font, color, layer)
    bbox = font.getbbox(text, stroke_width=layer.outline_width if layer.outline else 0)
    width = max(1, bbox[2] - bbox[0] + 8)
    height = max(1, bbox[3] - bbox[1] + 8)
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    stroke = layer.outline_width if layer.outline else 0
    stroke_fill = _parse_color(layer.outline_color, (0, 0, 0, 255)) if stroke else None
    draw.text(
        (4 - bbox[0], 4 - bbox[1]),
        text,
        font=font,
        fill=color,
        stroke_width=stroke,
        stroke_fill=stroke_fill,
    )
    return image


def _render_curved_text(text: str, font: ImageFont.FreeTypeFont, color: tuple[int, int, int, int], layer: LayerSpec) -> Image.Image:
    radius = max(20.0, float(layer.font_size) * (max(1.0, abs(layer.curve)) / 45.0))
    points = curved_text_points(text, radius=radius, letter_spacing=float(layer.font_size) * 0.08)
    span = int(radius * 2 + layer.font_size * 2)
    image = Image.new("RGBA", (span, span), (0, 0, 0, 0))
    center = span / 2.0
    for char, px, py, rotation in points:
        glyph = Image.new("RGBA", (int(layer.font_size * 1.5), int(layer.font_size * 1.5)), (0, 0, 0, 0))
        draw = ImageDraw.Draw(glyph)
        draw.text((layer.font_size * 0.25, layer.font_size * 0.25), char, font=font, fill=color)
        glyph = glyph.rotate(-rotation, resample=Image.Resampling.BICUBIC, expand=False)
        image.alpha_composite(glyph, (int(center + px - layer.font_size * 0.75), int(center + py - layer.font_size * 0.75)))
    return image


def _prepare_image_layer(layer: LayerSpec) -> Image.Image | None:
    if not layer.source_path or not Path(layer.source_path).is_file():
        return None
    try:
        with Image.open(layer.source_path) as opened:
            image = opened.convert("RGBA")
    except OSError:
        return None
    target_w = max(1, int(round(layer.width))) if layer.width > 0 else image.width
    target_h = max(1, int(round(layer.height))) if layer.height > 0 else image.height
    if (target_w, target_h) != image.size:
        image = image.resize((target_w, target_h), Image.Resampling.LANCZOS)
    if abs(layer.rotation) > 0.01:
        image = image.rotate(-layer.rotation, resample=Image.Resampling.BICUBIC, expand=True)
    return image


def composite_layer(canvas: Image.Image, layer: LayerSpec, opacity: float) -> None:
    if layer.kind == "image":
        prepared = _prepare_image_layer(layer)
        if prepared is None:
            return
    else:
        prepared = _render_text(layer)
    if prepared is None:
        return
    if layer.shadow.enabled:
        shadow_image, offset = _shadow_layer(prepared, layer.shadow)
        canvas.alpha_composite(
            shadow_image,
            (int(round(layer.x)) + offset[0], int(round(layer.y)) + offset[1]),
        )
    prepared = _apply_opacity(prepared, opacity)
    canvas.alpha_composite(prepared, (int(round(layer.x)), int(round(layer.y))))


def composite_frame(
    base: Image.Image,
    document: RenderDocument,
    seconds: float = 0.0,
    *,
    max_size: tuple[int, int] | None = None,
) -> Image.Image:
    canvas = base.convert("RGBA")
    if (canvas.width, canvas.height) != (document.canvas_width, document.canvas_height):
        canvas = canvas.resize(
            (max(1, document.canvas_width), max(1, document.canvas_height)),
            Image.Resampling.LANCZOS,
        )
    if document.reframe is not None:
        x0, y0, x1, y1 = document.reframe.crop_box_at(seconds)
        box = (
            int(round(x0 * canvas.width)),
            int(round(y0 * canvas.height)),
            int(round(x1 * canvas.width)),
            int(round(y1 * canvas.height)),
        )
        box = (
            max(0, min(canvas.width - 1, box[0])),
            max(0, min(canvas.height - 1, box[1])),
            max(box[0] + 1, min(canvas.width, box[2])),
            max(box[1] + 1, min(canvas.height, box[3])),
        )
        canvas = canvas.crop(box).resize(
            (max(1, document.canvas_width), max(1, document.canvas_height)),
            Image.Resampling.LANCZOS,
        )
    for layer in document.active_layers(seconds):
        opacity = transition_opacity(layer, seconds)
        if opacity <= 0.0:
            continue
        composite_layer(canvas, layer, opacity)
    if max_size is not None:
        scale = min(max_size[0] / canvas.width, max_size[1] / canvas.height, 1.0)
        if scale < 1.0:
            canvas = canvas.resize(
                (max(1, int(canvas.width * scale)), max(1, int(canvas.height * scale))),
                Image.Resampling.LANCZOS,
            )
    return canvas


def render_document(
    base: Image.Image,
    document: RenderDocument,
    seconds: float = 0.0,
    output_path: str | None = None,
) -> Image.Image:
    result = composite_frame(base, document, seconds)
    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        result.save(output_path, "PNG")
    return result

#!/usr/bin/env python3
import copy
import ctypes.util
import fnmatch
import hashlib
import platform
import importlib.util
import json
import re
import math
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import tkinter as tk
import tkinter.font as tkfont
from tkinter import colorchooser, filedialog, messagebox, ttk

_ORIGINAL_FILEDIALOG_OPEN = filedialog.askopenfilename
_ORIGINAL_FILEDIALOG_SAVE = filedialog.asksaveasfilename

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageTk

try:
    from tkinterdnd2 import COPY as DND_COPY
    from tkinterdnd2 import DND_FILES, TkinterDnD
except Exception:
    DND_COPY = "copy"
    DND_FILES = "DND_Files"
    TkinterDnD = None

__version__ = "1.3.0"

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
    "badge_enabled": True,
    "bar_enabled": True,
    "badge_in_transition": "none",
    "badge_in_duration": 0.4,
    "badge_in_easing": "ease_out",
    "badge_out_transition": "none",
    "badge_out_duration": 0.4,
    "badge_out_easing": "ease_in",
    "bar_in_transition": "none",
    "bar_in_duration": 0.4,
    "bar_in_easing": "ease_out",
    "bar_out_transition": "none",
    "bar_out_duration": 0.4,
    "bar_out_easing": "ease_in",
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
    "badge_x": (-10000, 10000),
    "badge_y": (-10000, 10000),
    "badge_w": (48, 4000),
    "badge_h": (32, 4000),
    "badge_font": (8, 300),
    "badge_border": (0, 40),
    "badge_alpha": (0, 100),
    "bar_y": (-10000, 10000),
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
    "curve": 0,
    "curve_radius": 360,
    "shadow_color": "#000000",
    "shadow_opacity": 82,
    "shadow_offset_x": 4,
    "shadow_offset_y": 4,
    "shadow_blur": 2,
    "shadow_spread": 0,
    "shadow_legacy": False,
    "start_time": 0.0,
    "end_time": 10.0,
    "full_video": True,
    "fade_in": 0.0,
    "fade_out": 0.0,
    "in_transition": "none",
    "in_duration": 0.4,
    "in_easing": "ease_out",
    "out_transition": "none",
    "out_duration": 0.4,
    "out_easing": "ease_in",
}
IMAGE_LAYER_DEFAULTS = {
    "opacity": 100,
    "rotation": 0,
    "crop_top": 0,
    "crop_bottom": 0,
    "crop_left": 0,
    "crop_right": 0,
    "mask": "none",
    "corner_radius": 18,
    "tint_enabled": False,
    "tint_color": "#FFFFFF",
    "shadow": False,
    "shadow_color": "#000000",
    "shadow_opacity": 65,
    "shadow_offset_x": 6,
    "shadow_offset_y": 6,
    "shadow_blur": 8,
    "shadow_spread": 0,
    "shadow_legacy": False,
    "aspect_locked": True,
    "processed_path": "",
    "start_time": 0.0,
    "end_time": 10.0,
    "full_video": True,
    "fade_in": 0.0,
    "fade_out": 0.0,
    "in_transition": "none",
    "in_duration": 0.4,
    "in_easing": "ease_out",
    "out_transition": "none",
    "out_duration": 0.4,
    "out_easing": "ease_in",
}

MASK_OPTIONS = [
    ("None", "none"),
    ("Circle (1:1)", "circle"),
    ("Round / Oval", "ellipse"),
    ("Square (1:1)", "square"),
    ("Rectangle", "rectangle"),
    ("Rounded square (1:1)", "rounded_square"),
    ("Rounded rectangle", "rounded_rectangle"),
]
MASK_VALUE_BY_LABEL = dict(MASK_OPTIONS)
MASK_LABEL_BY_VALUE = {value: label for label, value in MASK_OPTIONS}
MASK_SQUARE_LOCKED = {"circle", "square", "rounded_square"}
WHISPER_REPO_BASE = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/"
REMBG_RELEASE_BASE = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/"
WHISPER_MODEL_LICENSE = "MIT (whisper.cpp / OpenAI Whisper)"
BACKGROUND_MODEL_LICENSE = "Apache-2.0 (U-2-Net / DIS); redistribution via rembg (MIT)"


def _model_entry(
    model_id,
    category,
    name,
    description,
    filename,
    size,
    sha256,
    source_url,
    license_name,
    kind,
    profile=None,
    recommended=False,
):
    return {
        "id": model_id,
        "category": category,
        "name": name,
        "description": description,
        "filename": filename,
        "size": int(size),
        "sha256": sha256.lower(),
        "url": source_url,
        "license": license_name,
        "kind": kind,
        "profile": profile,
        "recommended": recommended,
    }


WHISPER_MODELS = [
    _model_entry("whisper-tiny", "whisper", "Tiny", "Fastest multilingual Whisper model, good for quick drafts.", "ggml-tiny.bin", 77691713, "be07e048e1e599ad46341c8d2a135645097a538221678b7acdd1b1919c6e1b21", WHISPER_REPO_BASE + "ggml-tiny.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-tiny-en", "whisper", "Tiny English", "Fastest English-only Whisper model.", "ggml-tiny.en.bin", 77704715, "921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f", WHISPER_REPO_BASE + "ggml-tiny.en.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-base", "whisper", "Base", "Balanced multilingual Whisper model for caption drafts.", "ggml-base.bin", 147951465, "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe", WHISPER_REPO_BASE + "ggml-base.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-base-en", "whisper", "Base English", "Balanced English-only Whisper model.", "ggml-base.en.bin", 147964211, "a03779c86df3323075f5e796cb2ce5029f00ec8869eee3fdfb897afe36c6d002", WHISPER_REPO_BASE + "ggml-base.en.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-small", "whisper", "Small", "Higher-accuracy multilingual Whisper model.", "ggml-small.bin", 487601967, "1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b", WHISPER_REPO_BASE + "ggml-small.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-small-en", "whisper", "Small English", "Higher-accuracy English-only Whisper model.", "ggml-small.en.bin", 487614201, "c6138d6d58ecc8322097e0f987c32f1be8bb0a18532a3f88f734d1bbf9c41e5d", WHISPER_REPO_BASE + "ggml-small.en.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-medium", "whisper", "Medium", "High-quality multilingual transcription; requires more disk and time.", "ggml-medium.bin", 1533763059, "6c14d5adee5f86394037b4e4e8b59f1673b6cee10e3cf0b11bbdbee79c156208", WHISPER_REPO_BASE + "ggml-medium.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-medium-en", "whisper", "Medium English", "High-quality English-only transcription.", "ggml-medium.en.bin", 1533774781, "cc37e93478338ec7700281a7ac30a10128929eb8f427dda2e865faa8f6da4356", WHISPER_REPO_BASE + "ggml-medium.en.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-large-v1", "whisper", "Large v1", "Original large multilingual model; very large download.", "ggml-large-v1.bin", 3094623691, "7d99f41a10525d0206bddadd86760181fa920438b6b33237e3118ff6c83bb53d", WHISPER_REPO_BASE + "ggml-large-v1.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-large-v2", "whisper", "Large v2", "Large multilingual model with improved accuracy.", "ggml-large-v2.bin", 3094623691, "9a423fe4d40c82774b6af34115b8b935f34152246eb19e80e376071d3f999487", WHISPER_REPO_BASE + "ggml-large-v2.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-large-v3", "whisper", "Large v3", "Most accurate large multilingual model; very large download.", "ggml-large-v3.bin", 3095033483, "64d182b440b98d5203c4f9bd541544d84c605196c4f7b845dfa11fb23594d1e2", WHISPER_REPO_BASE + "ggml-large-v3.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-large-v3-turbo", "whisper", "Large v3 Turbo", "Faster large-v3 derivative with strong accuracy.", "ggml-large-v3-turbo.bin", 1624555275, "1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69", WHISPER_REPO_BASE + "ggml-large-v3-turbo.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
]
WHISPER_ADVANCED_MODELS = [
    _model_entry("whisper-tiny-q5_1", "whisper_advanced", "Tiny Q5_1", "Quantised Tiny multilingual model.", "ggml-tiny-q5_1.bin", 32152673, "818710568da3ca15689e31a743197b520007872ff9576237bda97bd1b469c3d7", WHISPER_REPO_BASE + "ggml-tiny-q5_1.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-tiny-q8_0", "whisper_advanced", "Tiny Q8_0", "Quantised Tiny multilingual model.", "ggml-tiny-q8_0.bin", 43537433, "c2085835d3f50733e2ff6e4b41ae8a2b8d8110461e18821b09a15c40c42d1cca", WHISPER_REPO_BASE + "ggml-tiny-q8_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-tiny-en-q5_1", "whisper_advanced", "Tiny English Q5_1", "Quantised Tiny English model.", "ggml-tiny.en-q5_1.bin", 32166155, "c77c5766f1cef09b6b7d47f21b546cbddd4157886b3b5d6d4f709e91e66c7c2b", WHISPER_REPO_BASE + "ggml-tiny.en-q5_1.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-tiny-en-q8_0", "whisper_advanced", "Tiny English Q8_0", "Quantised Tiny English model.", "ggml-tiny.en-q8_0.bin", 43550795, "5bc2b3860aa151a4c6e7bb095e1fcce7cf12c7b020ca08dcec0c6d018bb7dd94", WHISPER_REPO_BASE + "ggml-tiny.en-q8_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-base-q5_1", "whisper_advanced", "Base Q5_1", "Quantised Base multilingual model.", "ggml-base-q5_1.bin", 59707625, "422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898", WHISPER_REPO_BASE + "ggml-base-q5_1.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-base-q8_0", "whisper_advanced", "Base Q8_0", "Quantised Base multilingual model.", "ggml-base-q8_0.bin", 81768585, "c577b9a86e7e048a0b7eada054f4dd79a56bbfa911fbdacf900ac5b567cbb7d9", WHISPER_REPO_BASE + "ggml-base-q8_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-base-en-q5_1", "whisper_advanced", "Base English Q5_1", "Quantised Base English model.", "ggml-base.en-q5_1.bin", 59721011, "4baf70dd0d7c4247ba2b81fafd9c01005ac77c2f9ef064e00dcf195d0e2fdd2f", WHISPER_REPO_BASE + "ggml-base.en-q5_1.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-base-en-q8_0", "whisper_advanced", "Base English Q8_0", "Quantised Base English model.", "ggml-base.en-q8_0.bin", 81781811, "a4d4a0768075e13cfd7e19df3ae2dbc4a68d37d36a7dad45e8410c9a34f8c87e", WHISPER_REPO_BASE + "ggml-base.en-q8_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-small-q5_1", "whisper_advanced", "Small Q5_1", "Quantised Small multilingual model.", "ggml-small-q5_1.bin", 190085487, "ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb", WHISPER_REPO_BASE + "ggml-small-q5_1.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-small-q8_0", "whisper_advanced", "Small Q8_0", "Quantised Small multilingual model.", "ggml-small-q8_0.bin", 264464607, "49c8fb02b65e6049d5fa6c04f81f53b867b5ec9540406812c643f177317f779f", WHISPER_REPO_BASE + "ggml-small-q8_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-small-en-q5_1", "whisper_advanced", "Small English Q5_1", "Quantised Small English model.", "ggml-small.en-q5_1.bin", 190098681, "bfdff4894dcb76bbf647d56263ea2a96645423f1669176f4844a1bf8e478ad30", WHISPER_REPO_BASE + "ggml-small.en-q5_1.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-small-en-q8_0", "whisper_advanced", "Small English Q8_0", "Quantised Small English model.", "ggml-small.en-q8_0.bin", 264477561, "67a179f608ea6114bd3fdb9060e762b588a3fb3bd00c4387971be4d177958067", WHISPER_REPO_BASE + "ggml-small.en-q8_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-medium-q5_0", "whisper_advanced", "Medium Q5_0", "Quantised Medium multilingual model.", "ggml-medium-q5_0.bin", 539212467, "19fea4b380c3a618ec4723c3eef2eb785ffba0d0538cf43f8f235e7b3b34220f", WHISPER_REPO_BASE + "ggml-medium-q5_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-medium-q8_0", "whisper_advanced", "Medium Q8_0", "Quantised Medium multilingual model.", "ggml-medium-q8_0.bin", 823369779, "42a1ffcbe4167d224232443396968db4d02d4e8e87e213d3ee2e03095dea6502", WHISPER_REPO_BASE + "ggml-medium-q8_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-medium-en-q5_0", "whisper_advanced", "Medium English Q5_0", "Quantised Medium English model.", "ggml-medium.en-q5_0.bin", 539225533, "76733e26ad8fe1c7a5bf7531a9d41917b2adc0f20f2e4f5531688a8c6cd88eb0", WHISPER_REPO_BASE + "ggml-medium.en-q5_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-medium-en-q8_0", "whisper_advanced", "Medium English Q8_0", "Quantised Medium English model.", "ggml-medium.en-q8_0.bin", 823382461, "43fa2cd084de5a04399a896a9a7a786064e221365c01700cea4666005218f11c", WHISPER_REPO_BASE + "ggml-medium.en-q8_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-large-v2-q5_0", "whisper_advanced", "Large v2 Q5_0", "Quantised Large v2 multilingual model.", "ggml-large-v2-q5_0.bin", 1080732091, "3a214837221e4530dbc1fe8d734f302af393eb30bd0ed046042ebf4baf70f6f2", WHISPER_REPO_BASE + "ggml-large-v2-q5_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-large-v2-q8_0", "whisper_advanced", "Large v2 Q8_0", "Quantised Large v2 multilingual model.", "ggml-large-v2-q8_0.bin", 1656129691, "fef54e6d898246a65c8285bfa83bd1807e27fadf54d5d4e81754c47634737e8c", WHISPER_REPO_BASE + "ggml-large-v2-q8_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-large-v3-q5_0", "whisper_advanced", "Large v3 Q5_0", "Quantised Large v3 multilingual model.", "ggml-large-v3-q5_0.bin", 1081140203, "d75795ecff3f83b5faa89d1900604ad8c780abd5739fae406de19f23ecd98ad1", WHISPER_REPO_BASE + "ggml-large-v3-q5_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-large-v3-turbo-q5_0", "whisper_advanced", "Large v3 Turbo Q5_0", "Quantised Large v3 Turbo model.", "ggml-large-v3-turbo-q5_0.bin", 574041195, "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2", WHISPER_REPO_BASE + "ggml-large-v3-turbo-q5_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
    _model_entry("whisper-large-v3-turbo-q8_0", "whisper_advanced", "Large v3 Turbo Q8_0", "Quantised Large v3 Turbo model.", "ggml-large-v3-turbo-q8_0.bin", 874188075, "317eb69c11673c9de1e1f0d459b253999804ec71ac4c23c17ecf5fbe24e259a1", WHISPER_REPO_BASE + "ggml-large-v3-turbo-q8_0.bin", WHISPER_MODEL_LICENSE, "whisper_cpp"),
]
BACKGROUND_MODELS = [
    _model_entry("u2netp", "background", "U²-NetP", "Lightweight, fast background removal. Recommended starting model.", "u2netp.onnx", 4574861, "309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8", REMBG_RELEASE_BASE + "u2netp.onnx", BACKGROUND_MODEL_LICENSE, "onnx", "u2netp", True),
    _model_entry("u2net", "background", "U²-Net", "General-purpose background removal.", "u2net.onnx", 175997641, "8d10d2f3bb75ae3b6d527c77944fc5e7dcd94b29809d47a739a7a728a912b491", REMBG_RELEASE_BASE + "u2net.onnx", BACKGROUND_MODEL_LICENSE, "onnx", "u2net"),
    _model_entry("u2net_human_seg", "background", "U²-Net Human Segmentation", "Human subject segmentation.", "u2net_human_seg.onnx", 175997641, "01eb6a29a5c4d8edb30b56adad9bb3a2a0535338e480724a213e0acfd2d1c73c", REMBG_RELEASE_BASE + "u2net_human_seg.onnx", BACKGROUND_MODEL_LICENSE, "onnx", "u2net_human"),
    _model_entry("isnet-general-use", "background", "IS-Net General Use", "Higher-quality general segmentation (DIS / IS-Net).", "isnet-general-use.onnx", 178648008, "60920e99c45464f2ba57bee2ad08c919a52bbf852739e96947fbb4358c0d964a", REMBG_RELEASE_BASE + "isnet-general-use.onnx", BACKGROUND_MODEL_LICENSE, "onnx", "dis"),
]
MODEL_CATALOG = WHISPER_MODELS + WHISPER_ADVANCED_MODELS + BACKGROUND_MODELS
MODEL_BY_ID = {model["id"]: model for model in MODEL_CATALOG}


class _ModelDownloadCancelled(Exception):
    pass


class _BackgroundRemovalCancelled(Exception):
    pass


def background_model_input_size(profile):
    return 1024 if profile == "dis" else 320


def background_input_tensor(image, np_module, profile):
    size = background_model_input_size(profile)
    rgb = image.convert("RGB").resize(
        (size, size), Image.Resampling.LANCZOS
    )
    array = np_module.asarray(rgb, dtype=np_module.float32)
    peak = float(array.max())
    if peak > 0:
        array = array / peak
    mean = np_module.asarray([0.485, 0.456, 0.406], dtype=np_module.float32)
    if profile == "dis":
        std = np_module.ones(3, dtype=np_module.float32)
    else:
        std = np_module.asarray(
            [0.229, 0.224, 0.225], dtype=np_module.float32
        )
    array = (array - mean) / std
    return np_module.ascontiguousarray(
        array.transpose((2, 0, 1))[None, ...], dtype=np_module.float32
    )


def segment_foreground_mask(image, session, np_module, profile):
    input_name = session.get_inputs()[0].name
    output_name = session.get_outputs()[0].name
    tensor = background_input_tensor(image, np_module, profile)
    started = time.perf_counter()
    outputs = session.run([output_name], {input_name: tensor})
    elapsed = time.perf_counter() - started
    prediction = np_module.asarray(outputs[0], dtype=np_module.float32)
    while prediction.ndim > 2:
        prediction = prediction[0]
    if prediction.ndim != 2:
        raise RuntimeError(
            f"Unexpected segmentation output shape: {outputs[0].shape}"
        )
    minimum = float(prediction.min())
    maximum = float(prediction.max())
    span = maximum - minimum
    if span > 1e-8:
        prediction = (prediction - minimum) / span
    else:
        prediction = np_module.zeros_like(prediction)
    mask_image = Image.fromarray(
        np_module.uint8(np_module.clip(prediction * 255.0, 0, 255))
    )
    mask_image = mask_image.resize(image.size, Image.Resampling.LANCZOS)
    return mask_image, {
        "inference_seconds": elapsed,
        "input_size": background_model_input_size(profile),
    }


def remove_background_onnx(image, ort_module, np_module, model_path, profile):
    session_started = time.perf_counter()
    session = ort_module.InferenceSession(
        model_path, providers=["CPUExecutionProvider"]
    )
    session_seconds = time.perf_counter() - session_started
    mask, stats = segment_foreground_mask(
        image, session, np_module, profile
    )
    base = image.convert("RGBA")
    alpha = ImageChops.multiply(base.getchannel("A"), mask)
    base.putalpha(alpha)
    stats["session_seconds"] = session_seconds
    return base, stats


def format_data_size(value):
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return "—"
    if amount < 1024:
        return f"{int(amount)} B"
    if amount < 1024 ** 2:
        return f"{amount / 1024.0:.1f} KB"
    if amount < 1024 ** 3:
        return f"{amount / (1024.0 ** 2):.1f} MB"
    return f"{amount / (1024.0 ** 3):.2f} GB"


def app_data_directory():
    override = os.environ.get("TITLEGUI_DATA_DIR")
    if override:
        return os.path.abspath(os.path.expanduser(override.strip()))
    system = platform.system()
    if system == "Windows":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser(
            os.path.join("~", "AppData", "Local")
        )
        return os.path.join(base, "TitleGUI")
    if system == "Darwin":
        return os.path.expanduser("~/Library/Application Support/TitleGUI")
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "titlegui")


IN_TRANSITION_OPTIONS = [
    ("None (Cut)", "none"),
    ("Fade In", "fade"),
    ("Slide Left", "slide_left"),
    ("Slide Right", "slide_right"),
    ("Slide Up", "slide_up"),
    ("Slide Down", "slide_down"),
    ("Wipe Left-to-Right", "wipe_ltr"),
    ("Wipe Right-to-Left", "wipe_rtl"),
    ("Wipe Center-Out", "wipe_center_out"),
    ("Zoom Pop", "zoom"),
]
OUT_TRANSITION_OPTIONS = [
    ("None (Cut)", "none"),
    ("Fade Out", "fade"),
    ("Slide Left", "slide_left"),
    ("Slide Right", "slide_right"),
    ("Slide Up", "slide_up"),
    ("Slide Down", "slide_down"),
    ("Wipe Left-to-Right", "wipe_ltr"),
    ("Wipe Right-to-Left", "wipe_rtl"),
    ("Wipe Center-Close", "wipe_center_close"),
    ("Zoom Out", "zoom"),
]
TRANSITION_IN_VALUES = {value for _label, value in IN_TRANSITION_OPTIONS}
TRANSITION_OUT_VALUES = {value for _label, value in OUT_TRANSITION_OPTIONS}
TRANSITION_IN_LABEL = {value: label for label, value in IN_TRANSITION_OPTIONS}
TRANSITION_OUT_LABEL = {value: label for label, value in OUT_TRANSITION_OPTIONS}
TRANSITION_IN_VALUE = {label: value for label, value in IN_TRANSITION_OPTIONS}
TRANSITION_OUT_VALUE = {label: value for label, value in OUT_TRANSITION_OPTIONS}
TRANSITION_CURVES = [
    ("Ease Out", "ease_out"),
    ("Linear", "linear"),
    ("Ease In", "ease_in"),
    ("Ease In/Out", "ease_in_out"),
]
TRANSITION_CURVE_VALUES = {value for _label, value in TRANSITION_CURVES}
TRANSITION_CURVE_LABEL = {value: label for label, value in TRANSITION_CURVES}
TRANSITION_CURVE_VALUE = {label: value for label, value in TRANSITION_CURVES}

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
IMAGE_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".tif",
    ".tiff",
}
SUPPORTED_MEDIA_SUFFIXES = VIDEO_SUFFIXES | IMAGE_SUFFIXES
GUIDE_COLOR = "#62798d"
HISTORY_LIMIT = 100
TIMELINE_COLORS = ["#22d3ee", "#f5b041", "#a78bfa", "#34d399", "#f472b6", "#60a5fa", "#fbbf24"]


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



def _clamp_float(value, low, high, default):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return float(default)
    if math.isnan(number):
        return float(default)
    return max(float(low), min(float(high), number))


def _layer_crop_values(layer):
    left = _clamp_float(layer.get("crop_left", 0), 0, 90, 0)
    right = _clamp_float(layer.get("crop_right", 0), 0, 90, 0)
    top = _clamp_float(layer.get("crop_top", 0), 0, 90, 0)
    bottom = _clamp_float(layer.get("crop_bottom", 0), 0, 90, 0)
    if left + right > 90:
        factor = 90.0 / (left + right)
        left *= factor
        right *= factor
    if top + bottom > 90:
        factor = 90.0 / (top + bottom)
        top *= factor
        bottom *= factor
    return left, top, right, bottom


def _draw_curved_text(
    tile,
    lines,
    font,
    font_size,
    fill_color,
    shadow,
    outline,
    stroke_width,
    shadow_offset,
    curve,
    radius,
    line_height,
    spacing,
):
    draw = ImageDraw.Draw(tile, "RGBA")
    sign = 1.0 if curve > 0 else -1.0
    sweep = math.radians(min(360.0, abs(float(curve))))
    radius = max(8.0, float(radius))
    shadow_color = (0, 0, 0, 210)
    outline_color = (0, 0, 0, 255)
    margin = max(2, int(round(shadow_offset + stroke_width + 2)))
    placements = []
    line_count = max(1, len(lines))
    for index, line in enumerate(lines):
        if not line:
            continue
        advances = []
        for char in line:
            try:
                advance = float(font.getlength(char))
            except Exception:
                advance = float(draw.textlength(char, font=font))
            advances.append((char, max(0.0, advance)))
        total_width = sum(advance for _, advance in advances)
        if total_width <= 0:
            continue
        center_x = tile.width / 2.0
        anchor_y = (
            tile.height / 2.0
            + (index - (line_count - 1) / 2.0) * (line_height + spacing)
        )
        cursor = 0.0
        for char, advance in advances:
            phi = (cursor + advance / 2.0) / total_width * sweep - sweep / 2.0
            cursor += advance
            if not char.strip():
                continue
            try:
                bbox = font.getbbox(char, stroke_width=stroke_width)
            except Exception:
                bbox = draw.textbbox(
                    (0, 0), char, font=font, stroke_width=stroke_width
                )
            x0, y0, x1, y1 = bbox
            glyph_w = max(1, x1 - x0)
            glyph_h = max(1, y1 - y0)
            ink_cx = (x0 + x1) / 2.0
            ink_cy = (y0 + y1) / 2.0
            sprite = Image.new(
                "RGBA", (glyph_w + 2 * margin, glyph_h + 2 * margin), (0, 0, 0, 0)
            )
            sprite_draw = ImageDraw.Draw(sprite, "RGBA")
            draw_x = sprite.width / 2.0 - ink_cx
            draw_y = sprite.height / 2.0 - ink_cy
            if shadow:
                sprite_draw.text(
                    (draw_x + shadow_offset, draw_y + shadow_offset),
                    char,
                    font=font,
                    fill=shadow_color,
                    stroke_width=stroke_width,
                    stroke_fill=shadow_color,
                )
            sprite_draw.text(
                (draw_x, draw_y),
                char,
                font=font,
                fill=fill_color,
                stroke_width=stroke_width,
                stroke_fill=outline_color if outline else None,
            )
            rotation = math.degrees(phi) * sign
            if abs(rotation) > 0.01:
                sprite = sprite.rotate(
                    -rotation, resample=Image.Resampling.BICUBIC, expand=True
                )
            center_gx = center_x + radius * math.sin(phi)
            center_gy = anchor_y + sign * radius * (1.0 - math.cos(phi))
            left = center_gx - sprite.width / 2.0
            top = center_gy - sprite.height / 2.0
            placements.append((left, top, sprite))
    if not placements:
        return
    min_x = min(left for left, _, _ in placements)
    max_x = max(left + sprite.width for left, _, sprite in placements)
    min_y = min(top for _, top, _ in placements)
    max_y = max(top + sprite.height for _, top, sprite in placements)
    shift_x = tile.width / 2.0 - (min_x + max_x) / 2.0
    shift_y = tile.height / 2.0 - (min_y + max_y) / 2.0
    for left, top, sprite in placements:
        px = int(round(left + shift_x))
        py = int(round(top + shift_y))
        tile.paste(sprite, (px, py), sprite)


_LAYER_SOURCE_CACHE = {}
_LAYER_SOURCE_CACHE_LOCK = threading.Lock()


def load_layer_source(path):
    if not path:
        return None
    abs_path = os.path.abspath(str(path))
    try:
        st = os.stat(abs_path)
        key = (abs_path, st.st_mtime_ns, st.st_size)
    except OSError:
        return None
    with _LAYER_SOURCE_CACHE_LOCK:
        cached = _LAYER_SOURCE_CACHE.get(key)
    if cached is not None:
        return cached
    try:
        with Image.open(abs_path) as opened:
            opened.load()
            image = ImageOps.exif_transpose(opened).convert("RGBA")
    except Exception:
        return None
    with _LAYER_SOURCE_CACHE_LOCK:
        if len(_LAYER_SOURCE_CACHE) >= 24:
            _LAYER_SOURCE_CACHE.pop(next(iter(_LAYER_SOURCE_CACHE)))
        _LAYER_SOURCE_CACHE[key] = image
    return image


def effective_image_layer_path(layer):
    processed = str(layer.get("processed_path", "") or "").strip()
    if processed and os.path.isfile(processed):
        return processed
    return str(layer.get("path", "") or "")


def normalize_mask_name(value):
    name = str(value or "none").strip().lower()
    if name in {"round", "oval", "round_oval", "round/oval", "ellipse"}:
        return "ellipse"
    if name in {"rounded", "rounded_rectangle", "rounded-rectangle"}:
        return "rounded_rectangle"
    if name in {"rounded_square", "rounded-square"}:
        return "rounded_square"
    if name in {"circle", "square", "rectangle", "none"}:
        return name
    return "none"


def mask_requires_square(mask_name):
    return normalize_mask_name(mask_name) in {"circle", "square", "rounded_square"}


def _dilate_alpha(alpha, radius):
    radius = int(round(float(radius)))
    if radius <= 0:
        return alpha
    width, height = alpha.size
    result = Image.new("L", (width, height), 0)
    diagonal = max(1, int(round(radius * 0.7071)))
    offsets = (
        (0, 0),
        (radius, 0),
        (-radius, 0),
        (0, radius),
        (0, -radius),
        (diagonal, diagonal),
        (diagonal, -diagonal),
        (-diagonal, diagonal),
        (-diagonal, -diagonal),
    )
    for dx, dy in offsets:
        shifted = Image.new("L", (width, height), 0)
        shifted.paste(alpha, (dx, dy))
        result = ImageChops.lighter(result, shifted)
    return result


def _apply_image_tint(tile, color):
    alpha = tile.getchannel("A")
    gray = tile.convert("RGB").convert("L")
    visible_mask = alpha.point(lambda value: 255 if value > 0 else 0)
    histogram = gray.histogram(mask=visible_mask)
    max_luminance = 0
    for index in range(255, -1, -1):
        if histogram[index]:
            max_luminance = index
            break
    if max_luminance <= 0:
        factor = Image.new("L", tile.size, 255)
    else:
        factor = gray.point(
            lambda value, maximum=max_luminance: min(
                255, int(round(255.0 * float(value) / float(maximum)))
            )
        )
    red, green, blue, _alpha = parse_color(color)
    solid = Image.new("RGB", tile.size, (red, green, blue))
    shading = Image.merge("RGB", (factor, factor, factor))
    tinted = ImageChops.multiply(solid, shading).convert("RGBA")
    tinted.putalpha(alpha)
    return tinted


def _uses_legacy_text_shadow(layer):
    if layer.get("kind") == "image" or not bool(layer.get("shadow", False)):
        return False
    if bool(layer.get("shadow_legacy", False)):
        return True
    new_keys = {
        "shadow_color",
        "shadow_opacity",
        "shadow_offset_x",
        "shadow_offset_y",
        "shadow_blur",
        "shadow_spread",
    }
    return not any(key in layer for key in new_keys)


def _composite_with_shadow(
    image, foreground, px, py, layer, scale, foreground_opacity=100
):
    kind = layer.get("kind", "text")
    legacy_text_shadow = kind != "image" and _uses_legacy_text_shadow(layer)
    shadow_enabled = bool(layer.get("shadow", False)) and not legacy_text_shadow
    if shadow_enabled:
        shadow_opacity = _clamp_float(layer.get("shadow_opacity", 60), 0, 100, 60)
        if shadow_opacity > 0:
            alpha = foreground.getchannel("A")
            spread = _clamp_float(layer.get("shadow_spread", 0), 0, 80, 0) * scale
            if spread > 0:
                alpha = _dilate_alpha(alpha, spread)
            blur = _clamp_float(layer.get("shadow_blur", 0), 0, 80, 0) * scale
            if blur > 0:
                alpha = alpha.filter(ImageFilter.GaussianBlur(radius=blur))
            if shadow_opacity < 100:
                alpha = alpha.point(
                    lambda value: int(round(value * shadow_opacity / 100.0))
                )
            red, green, blue, _ignored = parse_color(
                layer.get("shadow_color", "#000000")
            )
            shadow = Image.new("RGBA", foreground.size, (red, green, blue, 0))
            shadow.putalpha(alpha)
            offset_x = int(
                round(
                    _clamp_float(layer.get("shadow_offset_x", 0), -500, 500, 0)
                    * scale
                )
            )
            offset_y = int(
                round(
                    _clamp_float(layer.get("shadow_offset_y", 0), -500, 500, 0)
                    * scale
                )
            )
            image.paste(shadow, (px + offset_x, py + offset_y), shadow)
    if foreground_opacity < 100:
        foreground = foreground.copy()
        factor = max(0.0, min(100.0, float(foreground_opacity))) / 100.0
        foreground.putalpha(
            foreground.getchannel("A").point(lambda value: int(round(value * factor)))
        )
    image.paste(foreground, (px, py), foreground)


def draw_image_layer(image, layer, scale=1.0, source=None):
    opacity = int(round(_clamp_float(layer.get("opacity", 100), 0, 100, 100)))
    if opacity <= 0:
        return
    if source is None:
        source = load_layer_source(effective_image_layer_path(layer))
    if source is None:
        return
    if source.mode != "RGBA":
        source = source.convert("RGBA")
    source_w, source_h = source.size
    if source_w <= 0 or source_h <= 0:
        return
    left, top, right, bottom = _layer_crop_values(layer)
    x0 = max(0, min(source_w - 1, int(round(source_w * left / 100.0))))
    x1 = max(x0 + 1, min(source_w, int(round(source_w * (1.0 - right / 100.0)))))
    y0 = max(0, min(source_h - 1, int(round(source_h * top / 100.0))))
    y1 = max(y0 + 1, min(source_h, int(round(source_h * (1.0 - bottom / 100.0)))))
    cropped = source.crop((x0, y0, x1, y1))
    dst_w = max(1, int(round(float(layer.get("w", 1)) * scale)))
    dst_h = max(1, int(round(float(layer.get("h", 1)) * scale)))
    mask_name = normalize_mask_name(layer.get("mask", "none"))
    if mask_name != "none":
        crop_w, crop_h = cropped.size
        source_aspect = crop_w / max(1.0, float(crop_h))
        dest_aspect = dst_w / max(1.0, float(dst_h))
        if source_aspect > dest_aspect + 1e-6:
            new_width = max(1, int(round(crop_h * dest_aspect)))
            left_px = (crop_w - new_width) // 2
            cropped = cropped.crop((left_px, 0, left_px + new_width, crop_h))
        elif source_aspect < dest_aspect - 1e-6:
            new_height = max(1, int(round(crop_w / dest_aspect)))
            top_px = (crop_h - new_height) // 2
            cropped = cropped.crop((0, top_px, crop_w, top_px + new_height))
    tile = cropped.resize((dst_w, dst_h), Image.Resampling.LANCZOS)
    if bool(layer.get("tint_enabled", False)):
        tile = _apply_image_tint(tile, layer.get("tint_color", "#FFFFFF"))
    if mask_name in {"circle", "ellipse"}:
        mask = Image.new("L", (dst_w, dst_h), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, dst_w - 1, dst_h - 1], fill=255)
        tile.putalpha(ImageChops.multiply(tile.getchannel("A"), mask))
    elif mask_name in {"rounded_rectangle", "rounded_square"}:
        radius_percent = _clamp_float(layer.get("corner_radius", 18), 0, 50, 18)
        radius = int(round(min(dst_w, dst_h) * radius_percent / 100.0))
        if radius > 0:
            mask = Image.new("L", (dst_w, dst_h), 0)
            ImageDraw.Draw(mask).rounded_rectangle(
                [0, 0, dst_w - 1, dst_h - 1], radius=radius, fill=255
            )
            tile.putalpha(ImageChops.multiply(tile.getchannel("A"), mask))
    x = int(round(float(layer.get("x", 0)) * scale))
    y = int(round(float(layer.get("y", 0)) * scale))
    angle = float(layer.get("rotation", 0) or 0) % 360.0
    if abs(angle) > 0.001:
        foreground = tile.rotate(
            -angle, resample=Image.Resampling.BICUBIC, expand=True
        )
        center_x = (float(layer.get("x", 0)) + float(layer.get("w", 0)) / 2.0) * scale
        center_y = (float(layer.get("y", 0)) + float(layer.get("h", 0)) / 2.0) * scale
        px = int(round(center_x - foreground.width / 2.0))
        py = int(round(center_y - foreground.height / 2.0))
    else:
        foreground = tile
        px, py = x, y
    _composite_with_shadow(image, foreground, px, py, layer, scale, opacity)


def draw_text_layer(image, layer, scale=1.0):
    x = int(round(float(layer.get("x", 0)) * scale))
    y = int(round(float(layer.get("y", 0)) * scale))
    width = max(1, int(round(float(layer.get("w", 0)) * scale)))
    height = max(1, int(round(float(layer.get("h", 0)) * scale)))
    tile = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile, "RGBA")

    bg_enabled = bool(layer.get("bg_enabled", False))
    if bg_enabled:
        bg_opacity = max(0, min(100, int(round(float(layer.get("bg_opacity", 100))))))
        if bg_opacity > 0:
            fill = parse_color(
                layer.get("bg_color", "#000000"), round(bg_opacity * 255 / 100)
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
        shadow = _uses_legacy_text_shadow(layer)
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

        curve = _clamp_float(layer.get("curve", 0), -360, 360, 0)
        if abs(curve) > 0.001:
            radius = max(
                8.0,
                _clamp_float(layer.get("curve_radius", 360), 40, 2000, 360) * scale,
            )
            _draw_curved_text(
                tile,
                lines,
                font,
                font_size,
                fill_color,
                shadow,
                outline,
                stroke_width,
                shadow_offset,
                curve,
                radius,
                line_height,
                spacing,
            )
        else:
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

    angle = float(layer.get("rotation", 0) or 0) % 360.0
    if abs(angle) > 0.001:
        foreground = tile.rotate(
            -angle, resample=Image.Resampling.BICUBIC, expand=True
        )
        center_x = (float(layer.get("x", 0)) + float(layer.get("w", 0)) / 2.0) * scale
        center_y = (float(layer.get("y", 0)) + float(layer.get("h", 0)) / 2.0) * scale
        px = int(round(center_x - foreground.width / 2.0))
        py = int(round(center_y - foreground.height / 2.0))
    else:
        foreground = tile
        px, py = x, y
    _composite_with_shadow(image, foreground, px, py, layer, scale, 100)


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


def normalize_signed_rotation(value, default=0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return int(default)
    if math.isnan(number) or math.isinf(number):
        return int(default)
    angle = number % 360.0
    if angle > 180.0:
        angle -= 360.0
    result = int(round(angle))
    if result == 180 and number < 0:
        result = -180
    return max(-180, min(180, result))


def normalize_text(value):
    return str(value).replace("\r", " ").replace("\n", " ")


def transition_ease(value, curve):
    u = max(0.0, min(1.0, float(value)))
    if curve == "linear":
        return u
    if curve == "ease_in":
        return u * u
    if curve == "ease_in_out":
        return 2.0 * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 2) / 2.0
    return 1.0 - (1.0 - u) * (1.0 - u)


def transition_settings_from(source, prefix=""):
    def get(key, default):
        value = source.get(prefix + key, default)
        return default if value is None else value

    in_effect = str(get("in_transition", "none")).lower()
    if in_effect not in TRANSITION_IN_VALUES:
        in_effect = "none"
    out_effect = str(get("out_transition", "none")).lower()
    if out_effect not in TRANSITION_OUT_VALUES:
        out_effect = "none"
    in_easing = str(get("in_easing", "ease_out")).lower()
    if in_easing not in TRANSITION_CURVE_VALUES:
        in_easing = "ease_out"
    out_easing = str(get("out_easing", "ease_in")).lower()
    if out_easing not in TRANSITION_CURVE_VALUES:
        out_easing = "ease_in"
    return {
        "in_transition": in_effect,
        "in_duration": _clamp_float(get("in_duration", 0.4), 0.1, 3.0, 0.4),
        "in_easing": in_easing,
        "out_transition": out_effect,
        "out_duration": _clamp_float(get("out_duration", 0.4), 0.1, 3.0, 0.4),
        "out_easing": out_easing,
    }


def sanitize_transition_settings(source, prefix="", legacy_in=0, legacy_out=0):
    raw_in = source.get(prefix + "in_transition") if hasattr(source, "get") else None
    raw_out = source.get(prefix + "out_transition") if hasattr(source, "get") else None
    if raw_in is None:
        raw_in = "fade" if float(legacy_in or 0) > 0 else "none"
    if raw_out is None:
        raw_out = "fade" if float(legacy_out or 0) > 0 else "none"
    if str(raw_in).lower() not in TRANSITION_IN_VALUES:
        raw_in = "none"
    if str(raw_out).lower() not in TRANSITION_OUT_VALUES:
        raw_out = "none"
    in_curve = str(source.get(prefix + "in_easing", "ease_out") or "ease_out").lower()
    if in_curve not in TRANSITION_CURVE_VALUES:
        in_curve = "ease_out"
    out_curve = str(source.get(prefix + "out_easing", "ease_in") or "ease_in").lower()
    if out_curve not in TRANSITION_CURVE_VALUES:
        out_curve = "ease_in"
    in_default = legacy_in if float(legacy_in or 0) > 0 else 0.4
    out_default = legacy_out if float(legacy_out or 0) > 0 else 0.4
    return {
        "in_transition": str(raw_in).lower(),
        "in_duration": round(
            _clamp_float(
                source.get(prefix + "in_duration", in_default), 0.1, 3.0, 0.4
            ),
            3,
        ),
        "in_easing": in_curve,
        "out_transition": str(raw_out).lower(),
        "out_duration": round(
            _clamp_float(
                source.get(prefix + "out_duration", out_default), 0.1, 3.0, 0.4
            ),
            3,
        ),
        "out_easing": out_curve,
    }


def effective_transition_durations(settings, span):
    span = max(0.0, float(span))
    if span <= 0:
        return 0.0, 0.0
    in_duration = 0.0
    out_duration = 0.0
    if settings.get("in_transition", "none") != "none":
        in_duration = _clamp_float(settings.get("in_duration", 0.4), 0.1, 3.0, 0.4)
    if settings.get("out_transition", "none") != "none":
        out_duration = _clamp_float(settings.get("out_duration", 0.4), 0.1, 3.0, 0.4)
    total = in_duration + out_duration
    if total > span and total > 0:
        factor = span / total
        in_duration *= factor
        out_duration *= factor
    return in_duration, out_duration


def layer_transition_state(settings, start, end, t, rect, canvas_w, canvas_h):
    start = float(start)
    end = float(end)
    t = float(t)
    if end <= start or t < start - 1e-6 or t > end + 1e-6:
        return None
    span = end - start
    in_duration, out_duration = effective_transition_durations(settings, span)
    x0, y0, x1, y1 = rect
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    left_distance = -(x1 + 4.0)
    right_distance = canvas_w - x0 + 4.0
    up_distance = -(y1 + 4.0)
    down_distance = canvas_h - y0 + 4.0
    alpha = 1.0
    offset_x = 0.0
    offset_y = 0.0
    zoom = 1.0
    wipe = None
    in_effect = settings.get("in_transition", "none")
    if in_effect != "none" and in_duration > 0 and t < start + in_duration:
        u = max(0.0, min(1.0, (t - start) / in_duration))
        progress = transition_ease(u, settings.get("in_easing", "ease_out"))
        remaining = 1.0 - progress
        if in_effect == "fade":
            alpha *= progress
        elif in_effect == "slide_left":
            offset_x += left_distance * remaining
        elif in_effect == "slide_right":
            offset_x += right_distance * remaining
        elif in_effect == "slide_up":
            offset_y += up_distance * remaining
        elif in_effect == "slide_down":
            offset_y += down_distance * remaining
        elif in_effect == "wipe_ltr":
            wipe = ("ltr_in", progress)
        elif in_effect == "wipe_rtl":
            wipe = ("rtl_in", progress)
        elif in_effect == "wipe_center_out":
            wipe = ("center_in", progress)
        elif in_effect == "zoom":
            zoom *= progress
    out_effect = settings.get("out_transition", "none")
    if out_effect != "none" and out_duration > 0 and t > end - out_duration:
        u = max(0.0, min(1.0, (t - (end - out_duration)) / out_duration))
        progress = transition_ease(u, settings.get("out_easing", "ease_in"))
        if out_effect == "fade":
            alpha *= 1.0 - progress
        elif out_effect == "slide_left":
            offset_x += left_distance * progress
        elif out_effect == "slide_right":
            offset_x += right_distance * progress
        elif out_effect == "slide_up":
            offset_y += up_distance * progress
        elif out_effect == "slide_down":
            offset_y += down_distance * progress
        elif out_effect == "wipe_ltr":
            wipe = ("ltr_out", progress)
        elif out_effect == "wipe_rtl":
            wipe = ("rtl_out", progress)
        elif out_effect == "wipe_center_close":
            wipe = ("center_out", progress)
        elif out_effect == "zoom":
            zoom *= 1.0 - progress
    return {
        "alpha": alpha,
        "dx": offset_x,
        "dy": offset_y,
        "zoom": zoom,
        "wipe": wipe,
    }


def apply_transition_to_tile(tile, state, scale, rect):
    if state is None:
        return None
    if tile is None:
        return None
    alpha_factor = max(0.0, min(1.0, float(state.get("alpha", 1.0))))
    if alpha_factor <= 0.0001:
        return None
    output = tile.copy()
    zoom = float(state.get("zoom", 1.0) or 0.0)
    if abs(zoom - 1.0) > 0.0001:
        if zoom <= 0.0001:
            return None
        center_x = (float(rect[0]) + float(rect[2])) * scale / 2.0
        center_y = (float(rect[1]) + float(rect[3])) * scale / 2.0
        inverse = 1.0 / zoom
        output = output.transform(
            output.size,
            Image.Transform.AFFINE,
            (
                inverse,
                0.0,
                center_x * (1.0 - inverse),
                0.0,
                inverse,
                center_y * (1.0 - inverse),
            ),
            resample=Image.Resampling.BICUBIC,
        )
    offset_x = int(round(float(state.get("dx", 0.0)) * scale))
    offset_y = int(round(float(state.get("dy", 0.0)) * scale))
    if offset_x or offset_y:
        shifted = Image.new("RGBA", output.size, (0, 0, 0, 0))
        shifted.paste(output, (offset_x, offset_y))
        output = shifted
    if alpha_factor < 0.9999:
        output.putalpha(
            output.getchannel("A").point(
                lambda value: int(round(value * alpha_factor))
            )
        )
    wipe = state.get("wipe")
    if wipe:
        kind, progress = wipe
        progress = max(0.0, min(1.0, float(progress)))
        x0, y0, x1, y1 = (
            float(rect[0]) * scale,
            float(rect[1]) * scale,
            float(rect[2]) * scale,
            float(rect[3]) * scale,
        )
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        width = x1 - x0
        center_x = (x0 + x1) / 2.0
        if kind == "ltr_in":
            rx0, rx1 = x0, x0 + width * progress
        elif kind == "rtl_in":
            rx0, rx1 = x1 - width * progress, x1
        elif kind == "center_in":
            half = width * progress / 2.0
            rx0, rx1 = center_x - half, center_x + half
        elif kind == "ltr_out":
            rx0, rx1 = x0 + width * progress, x1
        elif kind == "rtl_out":
            rx0, rx1 = x0, x1 - width * progress
        else:
            half = width * (1.0 - progress) / 2.0
            rx0, rx1 = center_x - half, center_x + half
        rx0 = max(0.0, min(output.width, rx0))
        rx1 = max(0.0, min(output.width, rx1))
        if rx1 <= rx0 + 0.5:
            return None
        mask = Image.new("L", output.size, 0)
        ImageDraw.Draw(mask).rectangle(
            [
                int(round(rx0)),
                int(max(0.0, min(output.height, y0))),
                int(round(rx1)),
                int(max(0.0, min(output.height, y1))),
            ],
            fill=255,
        )
        output.putalpha(ImageChops.multiply(output.getchannel("A"), mask))
    if output.getchannel("A").getbbox() is None:
        return None
    return output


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


def draw_quick_badge(image, state, scale=1.0):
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
        draw.text(
            (tx, ty),
            badge_text,
            font=font,
            fill=parse_color(state["badge_text_color"]),
        )


def draw_quick_bar(image, state, fmt, scale=1.0):
    draw = ImageDraw.Draw(image, "RGBA")
    canvas_w = CANVAS[fmt][0]

    def s(value):
        return int(round(float(value) * scale))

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


def render_title(
    base,
    state,
    fmt,
    scale=1.0,
    text_layers=None,
    layers=None,
    images=None,
    order=None,
):
    image = base.copy()
    render_layers = layers if layers is not None else text_layers
    image_map = images or {}

    def draw_layer(layer):
        if layer.get("kind") == "image":
            draw_image_layer(image, layer, scale, image_map.get(layer.get("id")))
        else:
            draw_text_layer(image, layer, scale)

    if order is None:
        if state.get("badge_enabled", True):
            draw_quick_badge(image, state, scale)
        if state.get("bar_enabled", True):
            draw_quick_bar(image, state, fmt, scale)
        if render_layers:
            for layer in render_layers:
                draw_layer(layer)
        return image

    layer_map = {
        layer.get("id"): layer for layer in (render_layers or [])
    }
    for token in order:
        if token == "badge":
            if state.get("badge_enabled", True):
                draw_quick_badge(image, state, scale)
        elif token == "bar":
            if state.get("bar_enabled", True):
                draw_quick_bar(image, state, fmt, scale)
        else:
            layer = layer_map.get(token)
            if layer is not None:
                draw_layer(layer)
    return image


def video_overlay_quick_state(state):
    clean = dict(state)
    if not normalize_text(state.get("badge_text", "")).strip():
        clean["badge_alpha"] = 0
        clean["badge_border"] = 0
        clean["badge_text"] = ""
    if (
        not normalize_text(state.get("title_text", "")).strip()
        and not normalize_text(state.get("subtitle_text", "")).strip()
    ):
        clean["bar_alpha"] = 0
        clean["title_text"] = ""
        clean["subtitle_text"] = ""
    return clean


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


def format_srt_time(seconds):
    total_ms = max(0, int(round(float(seconds) * 1000.0)))
    hours, remainder = divmod(total_ms, 3600000)
    minutes, remainder = divmod(remainder, 60000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def parse_srt_text(text):
    clean = str(text or "").lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not clean:
        return []
    pattern = re.compile(
        r"(\d{1,3}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
        r"(\d{1,3}):(\d{2}):(\d{2})[,.](\d{1,3})"
    )
    cues = []
    for block in re.split(r"\n\s*\n", clean):
        lines = block.split("\n")
        match = None
        match_index = -1
        for index, line in enumerate(lines):
            found = pattern.search(line)
            if found:
                match = found
                match_index = index
                break
        if match is None:
            continue

        def to_seconds(hours, minutes, secs, millis):
            ms = int((millis + "000")[:3])
            return (
                int(hours) * 3600.0
                + int(minutes) * 60.0
                + int(secs)
                + ms / 1000.0
            )

        start = to_seconds(*match.groups()[:4])
        end = to_seconds(*match.groups()[4:8])
        if end <= start:
            end = start + 0.1
        content = "\n".join(lines[match_index + 1 :]).strip()
        if not content:
            continue
        cues.append({"start": start, "end": end, "text": content})
    return cues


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


class RotationDial(tk.Canvas):
    def __init__(
        self,
        parent,
        size=164,
        on_change=None,
        on_begin=None,
        on_end=None,
    ):
        super().__init__(
            parent,
            width=size,
            height=size,
            bg=PANEL,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            takefocus=1,
        )
        self.dial_size = size
        self.on_change = on_change
        self.on_begin = on_begin
        self.on_end = on_end
        self.value = 0
        self.dragging = False
        self.presets = (-90, 0, 90, 180)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_motion)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.redraw()

    def _geometry(self):
        center = self.dial_size / 2.0
        return center, center, self.dial_size * 0.285

    def _point(self, angle, radius):
        center_x, center_y, _default_radius = self._geometry()
        radians = math.radians(float(angle))
        return (
            center_x + radius * math.sin(radians),
            center_y - radius * math.cos(radians),
        )

    def set_value(self, angle):
        value = normalize_signed_rotation(angle)
        if value != self.value:
            self.value = value
            self.redraw()

    def redraw(self):
        self.delete("all")
        center_x, center_y, radius = self._geometry()
        self.create_oval(
            center_x - radius,
            center_y - radius,
            center_x + radius,
            center_y + radius,
            fill="#0c151d",
            outline=BORDER_HI,
            width=2,
        )
        for degree in range(0, 360, 15):
            value = degree if degree <= 180 else degree - 360
            major = degree % 45 == 0
            inner = radius - (9 if major else 4)
            x0, y0 = self._point(value, inner)
            x1, y1 = self._point(value, radius)
            self.create_line(
                x0,
                y0,
                x1,
                y1,
                fill=ACCENT if major else BORDER_HI,
                width=2 if major else 1,
            )
        label_radius = radius + 19
        for value, label, anchor in (
            (0, "0°", "center"),
            (90, "+90°", "center"),
            (180, "±180°", "center"),
            (-90, "-90°", "center"),
        ):
            lx, ly = self._point(value, label_radius)
            self.create_text(
                lx, ly, text=label, fill=TEXT, font=("TkDefaultFont", 8), anchor=anchor
            )
        for preset in self.presets:
            px, py = self._point(preset, radius)
            active = abs(self.value - preset) < 0.5 or (
                preset == 180 and abs(self.value + 180) < 0.5
            )
            self.create_oval(
                px - 4,
                py - 4,
                px + 4,
                py + 4,
                fill=ACCENT if active else PANEL2,
                outline=ACCENT if active else MUTED,
            )
        tip_x, tip_y = self._point(self.value, radius * 0.86)
        self.create_line(
            center_x, center_y, tip_x, tip_y, fill=ACCENT, width=3, arrow="last"
        )
        self.create_oval(
            center_x - 5,
            center_y - 5,
            center_x + 5,
            center_y + 5,
            fill=ACCENT,
            outline="#061318",
            width=1,
        )

    def _angle_from_event(self, event):
        center_x, center_y, _radius = self._geometry()
        dx = float(event.x) - center_x
        dy = float(event.y) - center_y
        return normalize_signed_rotation(math.degrees(math.atan2(dx, -dy)))

    def _snap(self, angle, event):
        if getattr(event, "state", 0) & 0x0001:
            snapped = int(round(float(angle) / 15.0)) * 15
            angle = normalize_signed_rotation(snapped)
        return angle

    def _update_from_event(self, event):
        angle = self._snap(self._angle_from_event(event), event)
        if angle != self.value:
            self.value = angle
            self.redraw()
            if self.on_change:
                self.on_change(angle)

    def _on_press(self, event):
        for preset in self.presets:
            px, py = self._point(preset, self._geometry()[2])
            if math.hypot(event.x - px, event.y - py) <= 13:
                angle = self._snap(preset, event)
                if angle != self.value:
                    if self.on_begin:
                        self.on_begin()
                    self.value = angle
                    self.redraw()
                    if self.on_change:
                        self.on_change(angle)
                    if self.on_end:
                        self.on_end()
                return
        center_x, center_y, _radius = self._geometry()
        distance = math.hypot(event.x - center_x, event.y - center_y)
        if distance < 8:
            return
        self.dragging = True
        if self.on_begin:
            self.on_begin()
        self._update_from_event(event)

    def _on_motion(self, event):
        if self.dragging:
            self._update_from_event(event)

    def _on_release(self, _event):
        if self.dragging:
            self.dragging = False
            if self.on_end:
                self.on_end()


class TitleGuiFileDialog(tk.Toplevel):
    def __init__(
        self,
        parent,
        mode,
        title,
        initialdir=None,
        initialfile="",
        filetypes=None,
        bookmarks=None,
        on_bookmarks_changed=None,
        on_directory_changed=None,
    ):
        super().__init__(parent)
        self.parent = parent
        self.mode = mode
        self.result = None
        self.filetypes = filetypes or [("All files", "*.*")]
        self.bookmarks = list(bookmarks or [])
        self.on_bookmarks_changed = on_bookmarks_changed
        self.on_directory_changed = on_directory_changed
        self.entries = []
        self.current_dir = self._safe_dir(initialdir)
        self.title(title)
        self.configure(bg=BG)
        self.geometry("940x620")
        self.minsize(760, 500)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.bind("<Escape>", lambda _e: self._cancel())

        outer = ttk.Frame(self, style="Panel.TFrame", padding=12)
        outer.pack(fill="both", expand=True)
        top = ttk.Frame(outer, style="Panel.TFrame")
        top.pack(fill="x", pady=(0, 8))
        ttk.Button(
            top, text="Up", style="Small.TButton", command=self._go_up
        ).pack(side="left")
        ttk.Label(top, text="Folder", style="PanelMuted.TLabel").pack(
            side="left", padx=(10, 6)
        )
        self.path_var = tk.StringVar(value=self.current_dir)
        self.path_entry = ttk.Entry(
            top, textvariable=self.path_var, style="Dark.TEntry"
        )
        self.path_entry.pack(side="left", fill="x", expand=True)
        self.path_entry.bind("<Return>", lambda _e: self._go_path())
        ttk.Button(
            top, text="Go", style="Small.TButton", command=self._go_path
        ).pack(side="left", padx=(6, 0))

        middle = ttk.Frame(outer, style="Panel.TFrame")
        middle.pack(fill="both", expand=True)
        sidebar = ttk.Frame(middle, style="Panel.TFrame", width=230)
        sidebar.pack(side="left", fill="y", padx=(0, 10))
        sidebar.pack_propagate(False)
        ttk.Label(
            sidebar, text="PLACES", style="Section.TLabel"
        ).pack(anchor="w")
        self.places_list = tk.Listbox(
            sidebar,
            height=6,
            bg=FIELD,
            fg=TEXT,
            selectbackground=ACCENT,
            selectforeground="#061318",
            activestyle="none",
            exportselection=False,
            highlightthickness=1,
            highlightbackground=BORDER,
            bd=0,
            font=("TkDefaultFont", 9),
        )
        self.places_list.pack(fill="x", pady=(3, 8))
        home = os.path.expanduser("~")
        self.places = [
            ("Home", home),
            ("Desktop", os.path.join(home, "Desktop")),
            ("Pictures", os.path.join(home, "Pictures")),
            ("Videos", os.path.join(home, "Videos")),
            ("Music", os.path.join(home, "Music")),
            ("Downloads", os.path.join(home, "Downloads")),
        ]
        for label, _path in self.places:
            self.places_list.insert("end", label)
        self.places_list.bind("<<ListboxSelect>>", self._on_place_select)
        ttk.Label(
            sidebar, text="BOOKMARKS", style="Section.TLabel"
        ).pack(anchor="w")
        self.bookmarks_list = tk.Listbox(
            sidebar,
            height=8,
            bg=FIELD,
            fg=TEXT,
            selectbackground=ACCENT,
            selectforeground="#061318",
            activestyle="none",
            exportselection=False,
            highlightthickness=1,
            highlightbackground=BORDER,
            bd=0,
            font=("TkDefaultFont", 9),
        )
        self.bookmarks_list.pack(fill="both", expand=True, pady=(3, 6))
        self.bookmarks_list.bind("<<ListboxSelect>>", self._on_bookmark_select)
        self.bookmark_btn = ttk.Button(
            sidebar,
            text="★ Add Bookmark",
            style="Small.TButton",
            command=self._toggle_bookmark,
        )
        self.bookmark_btn.pack(fill="x")

        file_area = ttk.Frame(middle, style="Panel.TFrame")
        file_area.pack(side="left", fill="both", expand=True)
        list_row = ttk.Frame(file_area, style="Panel.TFrame")
        list_row.pack(fill="both", expand=True)
        self.file_list = tk.Listbox(
            list_row,
            bg="#FFFFFF",
            fg="#000000",
            selectbackground="#1D4ED8",
            selectforeground="#FFFFFF",
            activestyle="none",
            exportselection=False,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            bd=0,
            font=("TkDefaultFont", 10),
        )
        self.file_list.pack(side="left", fill="both", expand=True)
        file_scroll = ttk.Scrollbar(
            list_row, orient="vertical", command=self.file_list.yview
        )
        file_scroll.pack(side="left", fill="y")
        self.file_list.configure(yscrollcommand=file_scroll.set)
        self.file_list.bind("<<ListboxSelect>>", self._on_file_select)
        self.file_list.bind("<Double-Button-1>", self._on_file_double_click)

        bottom = ttk.Frame(outer, style="Panel.TFrame")
        bottom.pack(fill="x", pady=(10, 0))
        ttk.Label(
            bottom, text="File name:", style="PanelMuted.TLabel"
        ).pack(side="left", padx=(0, 6))
        self.filename_var = tk.StringVar(value=initialfile or "")
        self.filename_entry = tk.Entry(
            bottom,
            textvariable=self.filename_var,
            bg="#FFFFFF",
            fg="#000000",
            insertbackground="#000000",
            selectbackground="#1D4ED8",
            selectforeground="#FFFFFF",
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            font=("TkDefaultFont", 10),
        )
        self.filename_entry.pack(side="left", fill="x", expand=True)
        self.filename_entry.bind("<Return>", lambda _e: self._accept())
        self.accept_btn = ttk.Button(
            bottom,
            text="Open" if mode == "open" else "Save",
            style="Accent.TButton",
            command=self._accept,
        )
        self.accept_btn.pack(side="left", padx=(8, 0))
        ttk.Button(
            bottom, text="Cancel", style="Small.TButton", command=self._cancel
        ).pack(side="left", padx=(6, 0))
        self.status_var = tk.StringVar(value="")
        ttk.Label(
            outer,
            textvariable=self.status_var,
            style="Hint.TLabel",
            wraplength=880,
            justify="left",
        ).pack(fill="x", pady=(6, 0))
        self._focus_after = None
        self._refresh_bookmarks()
        self._navigate(self.current_dir, remember=False)
        self._focus_after = self.after(50, self._focus_filename)

    def _safe_dir(self, path):
        home = os.path.expanduser("~")
        if path:
            path = os.path.abspath(os.path.expanduser(str(path)))
        if not path or path == os.path.sep or not os.path.isdir(path):
            return home if os.path.isdir(home) else os.getcwd()
        return path

    def _focus_filename(self):
        self._focus_after = None
        try:
            if not self.winfo_exists():
                return
            self.filename_entry.focus_set()
            self.filename_entry.selection_range(0, "end")
        except tk.TclError:
            pass

    def _matches_type(self, name):
        for _label, patterns in self.filetypes:
            for pattern in str(patterns).split():
                if pattern in {"*", "*.*"} or fnmatch.fnmatch(name.lower(), pattern.lower()):
                    return True
        return False

    def _refresh_files(self):
        self.file_list.delete(0, "end")
        self.entries = []
        directories = []
        files = []
        try:
            names = os.listdir(self.current_dir)
        except OSError as exc:
            self.status_var.set(f"Cannot read folder: {exc}")
            return
        for name in names:
            if name.startswith("."):
                continue
            full = os.path.join(self.current_dir, name)
            if os.path.isdir(full):
                directories.append((name, True, full))
            elif self._matches_type(name):
                files.append((name, False, full))
        directories.sort(key=lambda item: item[0].casefold())
        files.sort(key=lambda item: item[0].casefold())
        for name, is_dir, full in directories + files:
            self.entries.append((name, is_dir, full))
            self.file_list.insert("end", name + ("/" if is_dir else ""))

    def _navigate(self, path, remember=True):
        target = self._safe_dir(path)
        self.current_dir = target
        self.path_var.set(target)
        self._refresh_files()
        self._update_bookmark_button()
        if remember and self.on_directory_changed:
            self.on_directory_changed(target)

    def _go_path(self):
        raw = self.path_var.get().strip()
        if not raw:
            return
        target = os.path.abspath(os.path.expanduser(raw))
        if os.path.isfile(target):
            folder = os.path.dirname(target)
            self._navigate(folder)
            self.filename_var.set(os.path.basename(target))
            return
        if os.path.isdir(target):
            self._navigate(target)
        else:
            self.status_var.set(f"Folder not found: {raw}")

    def _go_up(self):
        parent = os.path.dirname(self.current_dir)
        if parent and parent != self.current_dir:
            self._navigate(parent)

    def _on_place_select(self, _event=None):
        selected = self.places_list.curselection()
        if not selected:
            return
        index = selected[0]
        if index >= len(self.places):
            return
        label, path = self.places[index]
        if not os.path.isdir(path):
            self.status_var.set(f"{label} folder does not exist: {path}")
            self.places_list.selection_clear(index)
            return
        self._navigate(path)

    def _on_bookmark_select(self, _event=None):
        selected = self.bookmarks_list.curselection()
        if not selected:
            return
        index = selected[0]
        if 0 <= index < len(self.bookmarks):
            path = self.bookmarks[index]
            if os.path.isdir(path):
                self._navigate(path)
            else:
                self.status_var.set(f"Bookmark folder not found: {path}")

    def _update_bookmark_button(self):
        if not hasattr(self, "bookmark_btn"):
            return
        if self.current_dir in self.bookmarks:
            self.bookmark_btn.configure(text="★ Remove Bookmark")
        else:
            self.bookmark_btn.configure(text="★ Add Bookmark")

    def _refresh_bookmarks(self):
        self.bookmarks_list.delete(0, "end")
        for path in self.bookmarks:
            self.bookmarks_list.insert("end", path)
        self._update_bookmark_button()

    def _toggle_bookmark(self):
        path = self.current_dir
        if path in self.bookmarks:
            self.bookmarks = [item for item in self.bookmarks if item != path]
        else:
            self.bookmarks.append(path)
        if self.on_bookmarks_changed:
            self.on_bookmarks_changed(list(self.bookmarks))
        self._refresh_bookmarks()

    def _on_file_select(self, _event=None):
        selected = self.file_list.curselection()
        if not selected:
            return
        index = selected[0]
        if 0 <= index < len(self.entries):
            name, is_dir, _full = self.entries[index]
            if not is_dir:
                self.filename_var.set(name)
            else:
                self.filename_var.set("")

    def _on_file_double_click(self, _event=None):
        selected = self.file_list.curselection()
        if not selected:
            return
        index = selected[0]
        if 0 <= index < len(self.entries):
            _name, is_dir, full = self.entries[index]
            if is_dir:
                self._navigate(full)
            else:
                self.filename_var.set(os.path.basename(full))
                self._accept()

    def _accept(self):
        name = self.filename_var.get().strip()
        if not name:
            self.status_var.set("Enter a file name or choose a file.")
            return
        path = os.path.expanduser(name)
        if not os.path.isabs(path):
            path = os.path.join(self.current_dir, path)
        path = os.path.abspath(path)
        if os.path.isdir(path):
            self._navigate(path)
            self.filename_var.set("")
            return
        if self.mode == "open":
            if not os.path.isfile(path):
                self.status_var.set(f"File not found: {path}")
                return
        else:
            folder = os.path.dirname(path) or self.current_dir
            if not os.path.isdir(folder):
                self.status_var.set(f"Folder not found: {folder}")
                return
            if os.path.exists(path):
                if not messagebox.askyesno(
                    "Replace file",
                    f"{path} already exists. Replace it?",
                    parent=self,
                ):
                    return
        if self.on_directory_changed:
            self.on_directory_changed(os.path.dirname(path) or self.current_dir)
        self.result = path
        self._cancel()

    def _cancel(self):
        if getattr(self, "_focus_after", None) is not None:
            try:
                self.after_cancel(self._focus_after)
            except tk.TclError:
                pass
            self._focus_after = None
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()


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
        self._export_media_ready = False
        self.video_export_job_id = 0
        self._video_export_busy = False
        self.subtitle_job_id = 0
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
        self.layers = []
        self.stack_order = ["badge", "bar"]
        self._drag_snapshot = None
        self._drag_history_recorded = False

        self.mode = "card"
        self.mode_card_btn = None
        self.mode_video_btn = None
        self.safe_zone_var = tk.BooleanVar(value=False)
        self.safe_zone_check = None
        self.snap_guides = set()

        self.ui_prefs = self._load_ui_prefs()
        self.user_settings = self._load_user_settings()
        self.bookmarks = self._load_bookmarks()
        self._model_lock = threading.Lock()
        self.model_downloads = {}
        self._model_batch_state = {"active": False, "total": 0, "completed": 0, "current": None}
        self._model_manager_window = None
        self._model_row_widgets = {}
        self._model_advanced_expanded = False
        self._model_manager_after = None
        self._background_jobs = {}
        self._background_candidates = {}
        self._background_poll_after = {}
        self._background_preview_modes = {}
        self.background_job_id = 0
        self._bg_progress_active = False
        self.bg_model_var = None
        self.bg_preview_var = None
        self.bg_status_var = None
        self.bg_progress_bar = None
        self.bg_model_combo = None
        self.bg_remove_btn = None
        self.bg_cancel_btn = None
        self.bg_apply_btn = None
        self.bg_restore_btn = None
        self.bg_preview_original_btn = None
        self.bg_preview_processed_btn = None
        self.bg_dependency_var = None
        self._bg_controls_refresh_scheduled = False
        self._sections = {}
        self.title_text_rows = {}
        self.title_text_hint = None
        self._shadow_syncing = False
        self.shadow_enabled_var = tk.BooleanVar(value=False)
        self.shadow_opacity_var = tk.StringVar(value="60")
        self.shadow_blur_var = tk.StringVar(value="8")
        self.shadow_spread_var = tk.StringVar(value="0")
        self.shadow_offset_x_var = tk.StringVar(value="4")
        self.shadow_offset_y_var = tk.StringVar(value="4")
        self.shadow_color_btn_text = None
        self.shadow_color_btn_image = None
        self.image_aspect_check = None
        self.tint_enabled_var = tk.BooleanVar(value=False)
        self.tint_color_btn = None
        self.transition_in_var = tk.StringVar(value="None (Cut)")
        self.transition_in_duration_var = tk.StringVar(value="0.4")
        self.transition_in_easing_var = tk.StringVar(value="Ease Out")
        self.transition_out_var = tk.StringVar(value="None (Cut)")
        self.transition_out_duration_var = tk.StringVar(value="0.4")
        self.transition_out_easing_var = tk.StringVar(value="Ease In")
        self.transition_controls = []
        self.play_preview_btn = None
        self._transition_syncing = False
        self._preview_time_override = None
        self._play_preview_active = False
        self._play_preview_after = None
        self._play_preview_clock = 0.0
        self._play_preview_t0 = 0.0
        self._play_preview_t1 = 1.0
        self._undo_stack = []
        self._redo_stack = []
        self._history_suppress = 0
        self._history_last_key = None
        self._history_last_time = 0.0
        self._history_gesture_key = None
        self.undo_btn = None
        self.redo_btn = None

        self.text_rotation_dial = None
        self.image_rotation_dial = None
        self.image_num_vars = {}
        self.image_num_widgets = {}
        self.image_scale_vars = {}
        self.image_scale_labels = {}
        self.image_mask_var = None
        self.image_aspect_var = None
        self.image_path_var = None
        self._image_layer_inner = None
        self._image_syncing = False
        self.image_mask_combo = None
        self.image_aspect_check = None

        self.timing_full_var = tk.BooleanVar(value=True)
        self.timing_start_var = tk.StringVar(value="0")
        self.timing_end_var = tk.StringVar(value="10")
        self.timing_fade_in_var = tk.StringVar(value="0")
        self.timing_fade_out_var = tk.StringVar(value="0")
        self.timing_entry_widgets = []
        self._timing_syncing = False
        self._text_timing_frame = None
        self._image_timing_frame = None

        self._video_tools_outer = None
        self._reset_wrap = None
        self.auto_subtitles_btn = None
        self.import_srt_btn = None
        self.export_srt_btn = None
        self.whisper_hint_var = None
        self.whisper_backend = None
        self.whisper_setup_btn = None
        self.python_whisper_backends = []
        self.whisper_cpp_exec_path = ""
        self.whisper_cpp_model_path = ""
        self.whisper_cpp_exec_ok = False
        self.whisper_cpp_model_ok = False

        self.timeline_frame = None
        self.timeline_canvas = None
        self._timeline_hits = []
        self._timeline_after = None
        self.dnd_enabled = False
        self.add_image_btn = None
        self.forward_layer_btn = None
        self.backward_layer_btn = None
        self.add_badge_btn = None
        self.add_bar_btn = None

        self.num_vars = {}
        self.text_vars = {}
        self.num_widgets = {}
        self.text_entries = {}
        self.color_buttons = {}
        self.layer_text_widget = None
        self.layer_num_vars = {}
        self.layer_num_widgets = {}
        self.layer_scale_vars = {}
        self.layer_scale_labels = {}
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
        self._image_detail_inner = None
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
        self._refresh_whisper_backend_state()
        self._setup_drag_drop()
        self._bind_keys()
        self._set_mode("card", announce=False)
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
            "Model.Horizontal.TProgressbar",
            background=ACCENT,
            troughcolor=FIELD,
            bordercolor=BORDER,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
            thickness=8,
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
            "Mode.TButton",
            background=PANEL2,
            foreground=MUTED,
            bordercolor=BORDER,
            lightcolor=PANEL2,
            darkcolor=PANEL2,
            padding=(12, 6),
            font=self.f_small_bold,
            relief="flat",
        )
        style.map(
            "Mode.TButton",
            background=[("pressed", "#1d2833"), ("active", "#202d3a")],
            lightcolor=[("active", "#202d3a")],
            darkcolor=[("active", "#202d3a")],
            foreground=[("active", TEXT)],
            bordercolor=[("focus", ACCENT)],
        )
        style.configure(
            "ModeActive.TButton",
            background=ACCENT_DIM,
            foreground="#E6FCFF",
            bordercolor=ACCENT,
            lightcolor=ACCENT_DIM,
            darkcolor=ACCENT_DIM,
            padding=(12, 6),
            font=self.f_small_bold,
            relief="flat",
        )
        style.map(
            "ModeActive.TButton",
            background=[("pressed", "#0a5f73"), ("active", "#0d859f")],
            lightcolor=[("active", "#0d859f")],
            darkcolor=[("active", "#0d859f")],
            foreground=[("active", "#FFFFFF")],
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

        style.configure(
            "AddBar.TButton",
            background=PANEL2,
            foreground=TEXT,
            bordercolor=BORDER,
            lightcolor=PANEL2,
            darkcolor=PANEL2,
            padding=(4, 4),
            font=self.f_small_bold,
            relief="flat",
        )
        style.map(
            "AddBar.TButton",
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
        self.root.grid_rowconfigure(3, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self._build_mode_bar()
        self._build_toolbar()
        tk.Frame(self.root, bg=BORDER, height=1).grid(row=2, column=0, sticky="ew")
        self._build_body()
        self._build_statusbar()
        self._set_icon()

    def _build_mode_bar(self):
        bar = tk.Frame(self.root, bg="#081018", height=40)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        left = tk.Frame(bar, bg="#081018")
        left.pack(side="left", padx=16, pady=5)
        tk.Label(
            left,
            text="MODE",
            bg="#081018",
            fg=MUTED,
            font=self.f_small_bold,
        ).pack(side="left", padx=(0, 10))
        self.mode_card_btn = ttk.Button(
            left,
            text="Title Card Mode",
            style="ModeActive.TButton",
            command=lambda: self._set_mode("card"),
        )
        self.mode_card_btn.pack(side="left")
        self.mode_video_btn = ttk.Button(
            left,
            text="Video Overlay Mode",
            style="Mode.TButton",
            command=lambda: self._set_mode("video"),
        )
        self.mode_video_btn.pack(side="left", padx=(6, 0))
        tk.Label(
            bar,
            text="Clean output · no forced TitleGUI branding",
            bg="#081018",
            fg=MUTED,
            font=self.f_small,
        ).pack(side="right", padx=18)
        ttk.Button(
            bar,
            text="AI Models…",
            style="Mode.TButton",
            command=self.open_model_manager,
        ).pack(side="right", pady=5)
        tk.Label(
            bar,
            text="LOCAL AI",
            bg="#081018",
            fg=MUTED,
            font=self.f_small_bold,
        ).pack(side="right", padx=(0, 8))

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
        toolbar.grid(row=1, column=0, sticky="ew")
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
        self.undo_btn = ttk.Button(
            actions, text="Undo", style="Tool.TButton", command=self.undo, state="disabled"
        )
        self.undo_btn.pack(side="left", padx=(8, 0))
        self.redo_btn = ttk.Button(
            actions, text="Redo", style="Tool.TButton", command=self.redo, state="disabled"
        )
        self.redo_btn.pack(side="left", padx=(4, 0))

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
        body.grid(row=3, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(2, weight=1)

        left = tk.Frame(body, bg=PANEL, width=404)
        left.grid(row=0, column=0, sticky="ns")
        left.grid_propagate(False)
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        self._build_left_add_bar(left)
        self.left_canvas = tk.Canvas(left, bg=PANEL, highlightthickness=0, bd=0)
        self.left_canvas.grid(row=1, column=0, sticky="nsew")
        self.left_scroll = ttk.Scrollbar(
            left,
            orient="vertical",
            command=self.left_canvas.yview,
            style="Vertical.TScrollbar",
        )
        self.left_scroll.grid(row=1, column=1, sticky="ns")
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
        self.safe_zone_check = tk.Checkbutton(
            header,
            text="Shorts safe zones",
            variable=self.safe_zone_var,
            command=self._on_safe_zone_toggle,
            bg=BG,
            fg=TEXT,
            selectcolor=FIELD,
            activebackground=BG,
            activeforeground=TEXT,
            highlightthickness=0,
            bd=0,
            font=self.f_small,
        )
        self.safe_zone_check.pack(side="right", padx=(0, 14))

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
        self.timeline_frame = tk.Frame(self.rail_frame, bg=RAIL_BG)
        self.timeline_frame.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 8))
        self.timeline_canvas = tk.Canvas(
            self.timeline_frame,
            bg="#081017",
            highlightthickness=1,
            highlightbackground=BORDER,
            bd=0,
            height=68,
        )
        self.timeline_canvas.pack(fill="x")
        self.timeline_canvas.bind("<Configure>", self._on_timeline_configure)
        self.timeline_canvas.bind("<Button-1>", self._on_timeline_click)

    def _build_left_add_bar(self, parent):
        bar = tk.Frame(parent, bg=PANEL)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(8, 6))
        for column in range(4):
            bar.grid_columnconfigure(column, weight=1, uniform="addbar")
        self.add_text_btn = ttk.Button(
            bar,
            text="+ Add Text",
            style="AddBar.TButton",
            command=self.add_text_layer,
        )
        self.add_text_btn.grid(row=0, column=0, sticky="ew", padx=(0, 3))
        self.add_image_btn = ttk.Button(
            bar,
            text="+ Add Image",
            style="AddBar.TButton",
            command=self.add_image_layer,
        )
        self.add_image_btn.grid(row=0, column=1, sticky="ew", padx=3)
        self.add_badge_btn = ttk.Button(
            bar,
            text="+ Add Badge",
            style="AddBar.TButton",
            command=lambda: self.restore_quick_layer("badge"),
        )
        self.add_badge_btn.grid(row=0, column=2, sticky="ew", padx=3)
        self.add_bar_btn = ttk.Button(
            bar,
            text="+ Add Bar",
            style="AddBar.TButton",
            command=lambda: self.restore_quick_layer("bar"),
        )
        self.add_bar_btn.grid(row=0, column=3, sticky="ew", padx=(3, 0))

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
        self.delete_layer_btn = ttk.Button(
            layer_buttons,
            text="Delete Layer",
            style="Small.TButton",
            command=self.delete_selected_layer,
            state="disabled",
        )
        self.delete_layer_btn.pack(side="left", fill="x", expand=True)
        self.backward_layer_btn = ttk.Button(
            layer_buttons,
            text="Send Backward",
            style="Small.TButton",
            command=self.send_layer_backward,
            state="disabled",
        )
        self.backward_layer_btn.pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.forward_layer_btn = ttk.Button(
            layer_buttons,
            text="Bring Forward",
            style="Small.TButton",
            command=self.bring_layer_forward,
            state="disabled",
        )
        self.forward_layer_btn.pack(side="left", fill="x", expand=True, padx=(6, 0))
        ttk.Label(
            layers_sec,
            text="Every overlay layer is optional and reorderable. Use the top + Add buttons to add text, images, Top Badge or Bottom Bar at any time.",
            style="Hint.TLabel",
            wraplength=356,
            justify="left",
        ).pack(anchor="w", pady=(0, 2))

        self._layer_detail_wrap = ttk.Frame(self.left_inner, style="Panel.TFrame")
        self._layer_detail_inner, text_inspector_body = self._build_collapsible(
            self._layer_detail_wrap, "TEXT LAYER", "text_layer", pack_wrapper=False
        )
        self._image_layer_inner, image_inspector_body = self._build_collapsible(
            self._layer_detail_wrap, "IMAGE LAYER", "image_layer", pack_wrapper=False
        )
        self._build_text_inspector(text_inspector_body)
        self._build_image_inspector(image_inspector_body)

        text_sec = self._make_section("TITLE TEXT")
        self._text_text_outer = self._sections["title_text"]["wrapper"]
        self.text_vars = {}
        self.text_entries = {}
        self.title_text_rows = {}
        for key, label in (
            ("badge_text", "Badge"),
            ("title_text", "Title"),
            ("subtitle_text", "Subtitle"),
        ):
            row = ttk.Frame(text_sec, style="Panel.TFrame")
            row.pack(fill="x", pady=3)
            self.title_text_rows[key] = row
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
        self.title_text_hint = ttk.Label(
            text_sec,
            text="Colours, sizes and positions update live in the preview.",
            style="Hint.TLabel",
        )
        self.title_text_hint.pack(anchor="w", pady=(5, 0))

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

        self._build_transitions_section()
        self._build_video_tools()
        reset_wrap = ttk.Frame(self.left_inner, style="Panel.TFrame")
        self._reset_wrap = reset_wrap
        reset_wrap.pack(fill="x", padx=14, pady=(16, 0))
        ttk.Button(
            reset_wrap, text="Reset layout", style="PanelTool.TButton", command=self.reset_layout
        ).pack(fill="x")
        ttk.Label(
            reset_wrap,
            text="Reset returns the quick Top Badge and Bottom Bar to the current format preset. Custom text/image layers, text, colours, opacity and timing are kept.",
            style="Hint.TLabel",
            wraplength=356,
            justify="left",
        ).pack(fill="x", pady=(7, 0))

    def _config_dir(self):
        override = os.environ.get("TITLEGUI_CONFIG_DIR")
        if override:
            return os.path.expanduser(override)
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
            os.path.expanduser("~"), ".config"
        )
        return os.path.join(base, "titlegui")

    def _load_ui_prefs(self):
        path = os.path.join(self._config_dir(), "ui_prefs.json")
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _load_user_settings(self):
        path = os.path.join(self._config_dir(), "settings.json")
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_user_settings(self):
        path = os.path.join(self._config_dir(), "settings.json")
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = f"{path}.{uuid.uuid4().hex}.tmp"
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump(self.user_settings, handle, indent=2, sort_keys=True)
            os.replace(tmp, path)
        except Exception:
            pass

    def _load_bookmarks(self):
        path = os.path.join(self._config_dir(), "bookmarks.json")
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception:
            data = []
        result = []
        if isinstance(data, list):
            for item in data:
                if not isinstance(item, str) or not item.strip():
                    continue
                value = os.path.abspath(os.path.expanduser(item.strip()))
                if value not in result:
                    result.append(value)
        return result

    def _save_bookmarks(self):
        path = os.path.join(self._config_dir(), "bookmarks.json")
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = f"{path}.{uuid.uuid4().hex}.tmp"
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump(self.bookmarks, handle, indent=2)
            os.replace(tmp, path)
        except Exception:
            pass

    def _update_bookmarks(self, bookmarks):
        cleaned = []
        for item in bookmarks:
            if not isinstance(item, str) or not item.strip():
                continue
            value = os.path.abspath(os.path.expanduser(item.strip()))
            if value not in cleaned:
                cleaned.append(value)
        self.bookmarks = cleaned
        self._save_bookmarks()

    def _default_dialog_dir(self, purpose):
        last = self.user_settings.get("last_directory")
        if isinstance(last, str) and os.path.isdir(last):
            value = os.path.abspath(os.path.expanduser(last))
            if value != os.path.sep:
                return value
        home = os.path.expanduser("~")
        if purpose == "video":
            preferred = os.path.join(home, "Videos")
        elif purpose in {"image", "export_png"}:
            preferred = os.path.join(home, "Pictures")
        else:
            preferred = home
        if os.path.isdir(preferred):
            return preferred
        return home if os.path.isdir(home) else os.getcwd()

    def _remember_directory(self, directory):
        if not directory:
            return
        value = os.path.abspath(os.path.expanduser(str(directory)))
        if not os.path.isdir(value) or value == os.path.sep:
            return
        self.user_settings["last_directory"] = value
        self._save_user_settings()

    def _ask_open_file(
        self,
        title,
        purpose="image",
        initialdir=None,
        initialfile="",
        filetypes=None,
    ):
        directory = initialdir or self._default_dialog_dir(purpose)
        if filedialog.askopenfilename is not _ORIGINAL_FILEDIALOG_OPEN:
            return filedialog.askopenfilename(
                parent=self.root,
                title=title,
                initialdir=directory,
                initialfile=initialfile,
                filetypes=filetypes or [("All files", "*.*")],
            )
        dialog = TitleGuiFileDialog(
            self.root,
            "open",
            title,
            initialdir=directory,
            initialfile=initialfile,
            filetypes=filetypes,
            bookmarks=self.bookmarks,
            on_bookmarks_changed=self._update_bookmarks,
            on_directory_changed=self._remember_directory,
        )
        self.root.wait_window(dialog)
        return dialog.result or ""

    def _ask_save_file(
        self,
        title,
        purpose="export_png",
        initialdir=None,
        initialfile="",
        defaultextension="",
        filetypes=None,
    ):
        directory = initialdir or self._default_dialog_dir(purpose)
        if filedialog.asksaveasfilename is not _ORIGINAL_FILEDIALOG_SAVE:
            return filedialog.asksaveasfilename(
                parent=self.root,
                title=title,
                initialdir=directory,
                initialfile=initialfile,
                defaultextension=defaultextension,
                filetypes=filetypes or [("All files", "*.*")],
            )
        dialog = TitleGuiFileDialog(
            self.root,
            "save",
            title,
            initialdir=directory,
            initialfile=initialfile,
            filetypes=filetypes,
            bookmarks=self.bookmarks,
            on_bookmarks_changed=self._update_bookmarks,
            on_directory_changed=self._remember_directory,
        )
        self.root.wait_window(dialog)
        return dialog.result or ""

    def _save_ui_prefs(self):
        path = os.path.join(self._config_dir(), "ui_prefs.json")
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = f"{path}.{uuid.uuid4().hex}.tmp"
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump(self.ui_prefs, handle, indent=2, sort_keys=True)
            os.replace(tmp, path)
        except Exception:
            pass

    def _section_expanded_pref(self, key, default=True):
        sections = self.ui_prefs.get("sections")
        if not isinstance(sections, dict) or key not in sections:
            return bool(default)
        return bool(sections.get(key))

    def _build_collapsible(
        self,
        parent,
        title,
        key,
        pack_wrapper=False,
        padx=0,
        pady=0,
        default_expanded=True,
    ):
        expanded = self._section_expanded_pref(key, default_expanded)
        wrapper = ttk.Frame(parent, style="Panel.TFrame")
        header = tk.Frame(wrapper, bg=PANEL, cursor="hand2")
        arrow = tk.Label(
            header,
            text="▼" if expanded else "▶",
            bg=PANEL,
            fg=ACCENT,
            font=self.f_section,
            width=2,
            anchor="w",
        )
        arrow.pack(side="left")
        label = tk.Label(
            header,
            text=title.upper(),
            bg=PANEL,
            fg=ACCENT,
            font=self.f_section,
            anchor="w",
        )
        label.pack(side="left")
        for widget in (header, arrow, label):
            widget.bind("<Button-1>", lambda _e, k=key: self._toggle_section(k))
        header.pack(fill="x")
        separator = tk.Frame(wrapper, bg=BORDER, height=1)
        body = ttk.Frame(wrapper, style="Panel.TFrame")
        if expanded:
            separator.pack(fill="x", pady=(4, 6))
            body.pack(fill="x")
        self._sections[key] = {
            "wrapper": wrapper,
            "header": header,
            "arrow": arrow,
            "label": label,
            "separator": separator,
            "body": body,
            "expanded": expanded,
        }
        if pack_wrapper:
            wrapper.pack(fill="x", padx=padx, pady=pady)
        return wrapper, body

    def _toggle_section(self, key):
        data = self._sections.get(key)
        if not data:
            return
        self._apply_section_expanded(key, not data["expanded"], save=True)

    def _apply_section_expanded(self, key, expanded, save=False):
        data = self._sections.get(key)
        if not data:
            return
        expanded = bool(expanded)
        data["expanded"] = expanded
        data["arrow"].configure(text="▼" if expanded else "▶")
        if expanded:
            if not data["separator"].winfo_manager():
                data["separator"].pack(fill="x", pady=(4, 6))
            if not data["body"].winfo_manager():
                data["body"].pack(fill="x")
        else:
            if data["separator"].winfo_manager():
                data["separator"].pack_forget()
            if data["body"].winfo_manager():
                data["body"].pack_forget()
        if save:
            self.ui_prefs.setdefault("sections", {})[key] = expanded
            self._save_ui_prefs()

    def _ensure_section_expanded(self, key):
        data = self._sections.get(key)
        if data and not data.get("expanded"):
            self._apply_section_expanded(key, True, save=True)

    def _make_section(self, title, key=None):
        key = key or title.lower().replace(" ", "_")
        _wrapper, body = self._build_collapsible(
            self.left_inner,
            title,
            key,
            pack_wrapper=True,
            padx=14,
            pady=(11, 0),
        )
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

    def _build_timing_controls(self, parent, key):
        wrapper, body = self._build_collapsible(
            parent, "Timing", key, pack_wrapper=False
        )
        full_row = ttk.Frame(body, style="Panel.TFrame")
        full_row.pack(fill="x", pady=(0, 3))
        tk.Checkbutton(
            full_row,
            text="Full video",
            variable=self.timing_full_var,
            command=self._on_timing_full_changed,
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
            full_row, text="persistent layer", style="Hint.TLabel"
        ).pack(side="left", padx=(8, 0))
        row = ttk.Frame(body, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        row.columnconfigure(0, weight=1, uniform="timingpair")
        row.columnconfigure(1, weight=1, uniform="timingpair")
        for column, (label, key_name) in enumerate(
            (("Start (s)", "start_time"), ("End (s)", "end_time"))
        ):
            group = ttk.Frame(row, style="Panel.TFrame")
            group.grid(row=0, column=column, sticky="w")
            ttk.Label(
                group,
                text=label,
                style="PanelMuted.TLabel",
                width=9,
                anchor="w",
            ).pack(side="left")
            var = (
                self.timing_start_var
                if key_name == "start_time"
                else self.timing_end_var
            )
            entry = ttk.Entry(
                group,
                textvariable=var,
                style="Dark.TEntry",
                width=7,
                justify="center",
            )
            entry.pack(side="left")
            entry.bind(
                "<Return>",
                lambda _e, k=key_name: self._commit_timing_entry(k, True),
            )
            entry.bind(
                "<KP_Enter>",
                lambda _e, k=key_name: self._commit_timing_entry(k, True),
            )
            entry.bind(
                "<FocusOut>",
                lambda _e, k=key_name: self._commit_timing_entry(k, False),
            )
            self.timing_entry_widgets.append(entry)
        ttk.Label(
            body,
            text="Use the Transitions section for fades, slides, wipes and zoom.",
            style="Hint.TLabel",
            wraplength=330,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))
        return wrapper

    def _image_pair_row(self, parent, first, second=None):
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        row.columnconfigure(0, weight=1, uniform="imagepair")
        row.columnconfigure(1, weight=1, uniform="imagepair")
        widget1 = self._make_image_num_field(row, first[0], first[1])
        widget1.grid(row=0, column=0, sticky="w")
        if second is not None:
            widget2 = self._make_image_num_field(row, second[0], second[1])
            widget2.grid(row=0, column=1, sticky="w")
        return row

    def _make_image_num_field(self, parent, label, key, label_width=8):
        frame = ttk.Frame(parent, style="Panel.TFrame")
        ttk.Label(
            frame,
            text=label,
            style="PanelMuted.TLabel",
            width=label_width,
            anchor="w",
        ).pack(side="left")
        var = tk.StringVar(value=str(IMAGE_LAYER_DEFAULTS.get(key, 0)))
        self.image_num_vars[key] = var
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
        spin.bind("<Return>", lambda _e, k=key: self._commit_image_num(k, True))
        spin.bind("<FocusOut>", lambda _e, k=key: self._commit_image_num(k, False))
        spin.bind("<KP_Enter>", lambda _e, k=key: self._commit_image_num(k, True))
        var.trace_add("write", lambda *_args, k=key: self._on_image_num_changed(k))
        self.image_num_widgets[key] = spin
        return frame

    def _make_rotation_dial_block(self, parent, scope):
        frame = ttk.Frame(parent, style="Panel.TFrame")
        frame.pack(fill="x", pady=(4, 2))
        dial = RotationDial(
            frame,
            size=164,
            on_change=self._on_dial_changed,
            on_begin=self._on_dial_begin,
            on_end=self._on_dial_end,
        )
        dial.pack(anchor="center")
        if scope == "text":
            self.text_rotation_dial = dial
        else:
            self.image_rotation_dial = dial
        buttons = ttk.Frame(frame, style="Panel.TFrame")
        buttons.pack(fill="x", pady=(2, 0))
        for label, delta in (
            ("Rotate -90°", -90),
            ("Reset 0°", None),
            ("Rotate +90°", 90),
        ):
            ttk.Button(
                buttons,
                text=label,
                style="Small.TButton",
                command=lambda d=delta: self._rotate_selected(d),
            ).pack(side="left", fill="x", expand=True, padx=2)
        return frame

    def _make_layer_slider_field(self, parent, label, key, low, high, suffix=""):
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        ttk.Label(
            row, text=label, style="PanelMuted.TLabel", width=9, anchor="w"
        ).pack(side="left")
        var = tk.DoubleVar(value=float(TEXT_LAYER_DEFAULTS.get(key, 0)))
        value_var = tk.StringVar(
            value=f"{int(round(var.get()))}{suffix}"
        )
        self.layer_scale_vars[key] = var
        self.layer_scale_labels[key] = value_var
        scale = ttk.Scale(
            row,
            from_=low,
            to=high,
            orient="horizontal",
            variable=var,
            command=lambda val, k=key: self._on_layer_slider_changed(k, val),
            style="Accent.Horizontal.TScale",
        )
        scale.pack(side="left", fill="x", expand=True)
        ttk.Label(
            row, textvariable=value_var, style="PanelMuted.TLabel", width=4
        ).pack(side="left", padx=(6, 0))
        scale.bind(
            "<ButtonPress-1>",
            lambda _e, k=key: self._begin_history_gesture(f"layer:{self.active}:{k}"),
            add="+",
        )
        scale.bind(
            "<ButtonRelease-1>",
            lambda _e, k=key: self._finish_layer_slider_gesture(k),
            add="+",
        )
        return scale

    def _sync_rotation_controls(self, layer=None):
        selected = layer if layer is not None else self._selected_layer()
        angle = (
            normalize_signed_rotation(selected.get("rotation", 0))
            if selected is not None
            else 0
        )
        for dial in (self.text_rotation_dial, self.image_rotation_dial):
            if dial is not None:
                dial.set_value(angle)

    def _on_dial_begin(self):
        layer = self._selected_layer()
        if layer is not None:
            self._begin_history_gesture(f"dial:{layer['id']}")

    def _on_dial_changed(self, angle):
        layer = self._selected_layer()
        if layer is None:
            return
        value = normalize_signed_rotation(angle)
        if value == layer.get("rotation"):
            return
        self._record_history(f"dial:{layer['id']}")
        layer["rotation"] = value
        if layer.get("kind") == "image":
            self._sync_image_num_vars(layer, {"rotation"})
        else:
            self._sync_layer_num_vars(layer, {"rotation"})
        self._sync_rotation_controls(layer)
        self._request_preview()

    def _on_dial_end(self):
        self._end_history_gesture()

    def _rotate_selected(self, delta):
        layer = self._selected_layer()
        if layer is None:
            self._set_status("Select a text or image layer to rotate", "normal")
            return
        if delta is None:
            value = 0
        else:
            value = normalize_signed_rotation(
                float(layer.get("rotation", 0) or 0) + float(delta)
            )
        if value == layer.get("rotation"):
            self._sync_rotation_controls(layer)
            return
        self._record_history()
        layer["rotation"] = value
        if layer.get("kind") == "image":
            self._sync_image_num_vars(layer, {"rotation"})
        else:
            self._sync_layer_num_vars(layer, {"rotation"})
        self._sync_rotation_controls(layer)
        self._request_preview()

    def _on_layer_slider_changed(self, key, value):
        if self._layer_syncing:
            return
        layer = self._selected_text_layer()
        if layer is None:
            return
        low, high = self._layer_dynamic_range(layer, key)
        try:
            number = max(low, min(high, int(round(float(value)))))
        except (TypeError, ValueError):
            return
        if number == layer.get(key):
            return
        self._record_history(f"layer:{layer['id']}:{key}")
        layer[key] = number
        label_var = self.layer_scale_labels.get(key)
        if label_var is not None:
            suffix = "°" if key == "curve" else ""
            label_var.set(f"{number}{suffix}")
        self._request_preview()

    def _finish_layer_slider_gesture(self, key):
        self._end_history_gesture()
        layer = self._selected_text_layer()
        if layer is not None:
            var = self.layer_scale_vars.get(key)
            if var is not None:
                var.set(float(layer.get(key, 0)))
            label_var = self.layer_scale_labels.get(key)
            if label_var is not None:
                suffix = "°" if key == "curve" else ""
                label_var.set(f"{int(round(float(layer.get(key, 0))))}{suffix}")

    def _sync_layer_slider_vars(self, layer, keys=None):
        if layer is None:
            return
        was_syncing = self._layer_syncing
        self._layer_syncing = True
        try:
            for key, var in self.layer_scale_vars.items():
                if keys is not None and key not in keys:
                    continue
                target = float(layer.get(key, 0))
                if abs(float(var.get()) - target) > 0.001:
                    var.set(target)
                if key in self.layer_scale_labels:
                    suffix = "°" if key == "curve" else ""
                    self.layer_scale_labels[key].set(f"{int(round(target))}{suffix}")
        finally:
            self._layer_syncing = was_syncing

    def _make_image_scale_row(self, parent, label, key, low, high, suffix="%"):
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        ttk.Label(
            row, text=label, style="PanelMuted.TLabel", width=10, anchor="w"
        ).pack(side="left")
        var = tk.DoubleVar(value=float(IMAGE_LAYER_DEFAULTS.get(key, 0)))
        value_var = tk.StringVar(value=f"{int(round(var.get()))}{suffix}")
        self.image_scale_vars[key] = var
        self.image_scale_labels[key] = value_var
        scale = ttk.Scale(
            row,
            from_=low,
            to=high,
            orient="horizontal",
            variable=var,
            command=lambda val, k=key: self._on_image_scale_changed(k, val),
            style="Accent.Horizontal.TScale",
        )
        scale.pack(side="left", fill="x", expand=True)
        ttk.Label(
            row, textvariable=value_var, style="PanelMuted.TLabel", width=4
        ).pack(side="left", padx=(6, 0))
        scale.bind(
            "<ButtonPress-1>",
            lambda _e, k=key: self._begin_history_gesture(f"image:{self.active}:{k}"),
            add="+",
        )
        scale.bind(
            "<ButtonRelease-1>",
            lambda _e, k=key: self._end_history_gesture(),
            add="+",
        )
        return scale

    def _shadow_field_row(self, parent, left, right=None):
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        row.columnconfigure(0, weight=1, uniform="shadowpair")
        row.columnconfigure(1, weight=1, uniform="shadowpair")

        def make(spec):
            label, key, var, low, high = spec
            group = ttk.Frame(row, style="Panel.TFrame")
            ttk.Label(
                group,
                text=label,
                style="PanelMuted.TLabel",
                width=9 if key in {"shadow_opacity", "shadow_blur"} else 10,
                anchor="w",
            ).pack(side="left")
            spin = ttk.Spinbox(
                group,
                from_=low,
                to=high,
                increment=1,
                textvariable=var,
                width=6,
                style="Dark.TSpinbox",
                justify="center",
            )
            spin.pack(side="left")
            spin.bind(
                "<Return>", lambda _e, k=key: self._commit_shadow_field(k, True)
            )
            spin.bind(
                "<KP_Enter>", lambda _e, k=key: self._commit_shadow_field(k, True)
            )
            spin.bind(
                "<FocusOut>", lambda _e, k=key: self._commit_shadow_field(k, False)
            )
            return group

        widget = make(left)
        widget.grid(row=0, column=0, sticky="w")
        if right is not None:
            widget2 = make(right)
            widget2.grid(row=0, column=1, sticky="w")
        return row

    def _build_shadow_controls(self, parent, scope):
        enable_row = ttk.Frame(parent, style="Panel.TFrame")
        enable_row.pack(fill="x", pady=3)
        tk.Checkbutton(
            enable_row,
            text="Enable drop shadow",
            variable=self.shadow_enabled_var,
            command=self._on_shadow_enabled_toggled,
            bg=PANEL,
            fg=TEXT,
            selectcolor=FIELD,
            activebackground=PANEL,
            activeforeground=TEXT,
            highlightthickness=0,
            bd=0,
            font=self.f_small,
        ).pack(side="left")
        color_row = ttk.Frame(parent, style="Panel.TFrame")
        color_row.pack(fill="x", pady=3)
        ttk.Label(
            color_row, text="Shadow colour", style="PanelMuted.TLabel", width=11, anchor="w"
        ).pack(side="left")
        button = tk.Button(
            color_row,
            text="",
            width=4,
            height=1,
            bg="#000000",
            activebackground="#000000",
            relief="solid",
            bd=1,
            highlightthickness=0,
            cursor="hand2",
            command=self._pick_shadow_color,
        )
        button.pack(side="left")
        if scope == "text":
            self.shadow_color_btn_text = button
        else:
            self.shadow_color_btn_image = button
        self._shadow_field_row(
            parent,
            ("Opacity %", "shadow_opacity", self.shadow_opacity_var, 0, 100),
            ("Blur px", "shadow_blur", self.shadow_blur_var, 0, 80),
        )
        self._shadow_field_row(
            parent,
            ("Offset X", "shadow_offset_x", self.shadow_offset_x_var, -500, 500),
            ("Offset Y", "shadow_offset_y", self.shadow_offset_y_var, -500, 500),
        )
        self._shadow_field_row(
            parent,
            ("Spread", "shadow_spread", self.shadow_spread_var, 0, 80),
        )

    def _build_text_inspector(self, parent):
        ttk.Label(parent, text="Text", style="PanelMuted.TLabel").pack(anchor="w")
        self.layer_text_widget = tk.Text(
            parent,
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
        family_row = ttk.Frame(parent, style="Panel.TFrame")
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

        _wt, transform_body = self._build_collapsible(
            parent,
            "Transform",
            "text_transform",
            pack_wrapper=True,
            padx=0,
            pady=(6, 0),
        )
        self.layer_num_vars = {}
        self.layer_num_widgets = {}
        self._layer_pair_row(transform_body, ("Size", "font_size"), ("Rotation", "rotation"))
        self._layer_pair_row(transform_body, ("X", "x"), ("Y", "y"))
        self._layer_pair_row(transform_body, ("Width", "w"), ("Height", "h"))
        self._make_layer_slider_field(
            transform_body, "Curve °", "curve", -360, 360, "°"
        )
        self._make_layer_slider_field(
            transform_body, "Radius", "curve_radius", 40, 2000, ""
        )
        self._make_rotation_dial_block(transform_body, "text")

        _wc, colour_body = self._build_collapsible(
            parent,
            "Colour",
            "text_colour",
            pack_wrapper=True,
            padx=0,
            pady=(6, 0),
        )
        color_align = ttk.Frame(colour_body, style="Panel.TFrame")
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
        toggle_row = ttk.Frame(colour_body, style="Panel.TFrame")
        toggle_row.pack(fill="x", pady=3)
        self.layer_bold_var = tk.BooleanVar(value=False)
        self.layer_italic_var = tk.BooleanVar(value=False)
        self.layer_shadow_var = self.shadow_enabled_var
        self.layer_outline_var = tk.BooleanVar(value=False)
        for label, var in (
            ("Bold", self.layer_bold_var),
            ("Italic", self.layer_italic_var),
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
            ).pack(side="left", padx=(0, 6))

        _wb, background_body = self._build_collapsible(
            parent,
            "Background Pill",
            "text_background",
            pack_wrapper=True,
            padx=0,
            pady=(6, 0),
        )
        pill_row = ttk.Frame(background_body, style="Panel.TFrame")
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
        opacity_row = ttk.Frame(background_body, style="Panel.TFrame")
        opacity_row.pack(fill="x", pady=3)
        self._make_layer_num_field(
            opacity_row, "Opacity %", "bg_opacity", label_width=10
        ).pack(side="left")

        _ws, shadow_body = self._build_collapsible(
            parent,
            "Drop Shadow",
            "text_shadow",
            pack_wrapper=True,
            padx=0,
            pady=(6, 0),
        )
        self._build_shadow_controls(shadow_body, "text")

        self._text_timing_frame = self._build_timing_controls(parent, "text_timing")
        ttk.Label(
            parent,
            text="Rotation is -180° to +180° (positive clockwise). Curve arches up or down around the layer centre.",
            style="Hint.TLabel",
            wraplength=340,
            justify="left",
        ).pack(anchor="w", pady=(5, 0))

    def _build_image_inspector(self, parent):
        self.image_path_var = tk.StringVar(value="No image selected")
        ttk.Label(
            parent,
            textvariable=self.image_path_var,
            style="PanelMuted.TLabel",
            wraplength=340,
            justify="left",
        ).pack(anchor="w", pady=(0, 4))

        _wt, transform_body = self._build_collapsible(
            parent,
            "Transform",
            "image_transform",
            pack_wrapper=True,
            padx=0,
            pady=(6, 0),
        )
        self._image_pair_row(transform_body, ("X", "x"), ("Y", "y"))
        self._image_pair_row(transform_body, ("Width", "w"), ("Height", "h"))
        self._image_pair_row(transform_body, ("Rotation", "rotation"))
        self._make_rotation_dial_block(transform_body, "image")
        toggle_row = ttk.Frame(transform_body, style="Panel.TFrame")
        toggle_row.pack(fill="x", pady=4)
        self.image_aspect_var = tk.BooleanVar(value=True)
        self.image_aspect_check = tk.Checkbutton(
            toggle_row,
            text="Lock aspect ratio",
            variable=self.image_aspect_var,
            command=self._on_image_aspect_toggled,
            bg=PANEL,
            fg=TEXT,
            selectcolor=FIELD,
            activebackground=PANEL,
            activeforeground=TEXT,
            highlightthickness=0,
            bd=0,
            font=self.f_small,
        )
        self.image_aspect_check.pack(side="left")
        ttk.Label(
            toggle_row,
            text="Corner-drag scales along layer axes",
            style="Hint.TLabel",
        ).pack(side="left", padx=(8, 0))

        _wm, mask_body = self._build_collapsible(
            parent,
            "Mask",
            "image_mask",
            pack_wrapper=True,
            padx=0,
            pady=(6, 0),
        )
        mask_row = ttk.Frame(mask_body, style="Panel.TFrame")
        mask_row.pack(fill="x", pady=3)
        ttk.Label(
            mask_row, text="Shape", style="PanelMuted.TLabel", width=9, anchor="w"
        ).pack(side="left")
        self.image_mask_var = tk.StringVar(value="None")
        self.image_mask_combo = ttk.Combobox(
            mask_row,
            textvariable=self.image_mask_var,
            values=[label for label, _value in MASK_OPTIONS],
            state="readonly",
            style="Dark.TCombobox",
            width=20,
        )
        self.image_mask_combo.pack(side="left", fill="x", expand=True)
        self.image_mask_combo.bind("<<ComboboxSelected>>", self._on_image_mask_selected)
        self._make_image_scale_row(
            mask_body, "Corner radius %", "corner_radius", 0, 50
        )
        ttk.Label(
            mask_body,
            text="Circle and Square lock to 1:1. Rounded shapes use the corner radius. Masks preserve source alpha and are non-destructive.",
            style="Hint.TLabel",
            wraplength=330,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))

        _wc, colour_body = self._build_collapsible(
            parent,
            "Colour",
            "image_colour",
            pack_wrapper=True,
            padx=0,
            pady=(6, 0),
        )
        self._make_image_scale_row(colour_body, "Opacity %", "opacity", 0, 100)
        tint_row = ttk.Frame(colour_body, style="Panel.TFrame")
        tint_row.pack(fill="x", pady=4)
        tk.Checkbutton(
            tint_row,
            text="Image colour tint",
            variable=self.tint_enabled_var,
            command=self._on_image_tint_toggled,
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
            tint_row, text="Colour", style="PanelMuted.TLabel"
        ).pack(side="left", padx=(10, 4))
        self.tint_color_btn = tk.Button(
            tint_row,
            text="",
            width=4,
            height=1,
            bg="#FFFFFF",
            activebackground="#FFFFFF",
            relief="solid",
            bd=1,
            highlightthickness=0,
            cursor="hand2",
            command=self._pick_image_tint_color,
        )
        self.tint_color_btn.pack(side="left")
        ttk.Label(
            colour_body,
            text="Tint keeps original alpha and luminance shading while recolouring the layer.",
            style="Hint.TLabel",
            wraplength=330,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))

        _ws, shadow_body = self._build_collapsible(
            parent,
            "Drop Shadow",
            "image_shadow",
            pack_wrapper=True,
            padx=0,
            pady=(6, 0),
        )
        self._build_shadow_controls(shadow_body, "image")

        _crop_wrapper, crop_body = self._build_collapsible(
            parent,
            "Crop",
            "image_crop",
            pack_wrapper=True,
            padx=0,
            pady=(6, 0),
        )
        ttk.Label(
            crop_body, text="Crop % from each edge", style="Hint.TLabel"
        ).pack(anchor="w", pady=(0, 2))
        self._make_image_scale_row(crop_body, "Top", "crop_top", 0, 90)
        self._make_image_scale_row(crop_body, "Bottom", "crop_bottom", 0, 90)
        self._make_image_scale_row(crop_body, "Left", "crop_left", 0, 90)
        self._make_image_scale_row(crop_body, "Right", "crop_right", 0, 90)

        _bg_wrapper, bg_body = self._build_collapsible(
            parent,
            "Background Removal",
            "image_background",
            pack_wrapper=True,
            padx=0,
            pady=(6, 0),
        )
        self._build_background_removal_controls(bg_body)

        self._image_timing_frame = self._build_timing_controls(parent, "image_timing")
        ttk.Label(
            parent,
            text="Rotation is -180° to +180° (positive clockwise). Drop shadows derive from the image alpha silhouette.",
            style="Hint.TLabel",
            wraplength=340,
            justify="left",
        ).pack(anchor="w", pady=(5, 0))

    def _build_background_removal_controls(self, parent):
        self.bg_dependency_var = tk.StringVar(value="")
        ttk.Label(
            parent,
            textvariable=self.bg_dependency_var,
            style="Hint.TLabel",
            wraplength=330,
            justify="left",
        ).pack(anchor="w", pady=(0, 4))
        model_row = ttk.Frame(parent, style="Panel.TFrame")
        model_row.pack(fill="x", pady=3)
        ttk.Label(
            model_row, text="Model", style="PanelMuted.TLabel", width=9, anchor="w"
        ).pack(side="left")
        self.bg_model_var = tk.StringVar(value="")
        self.bg_model_combo = ttk.Combobox(
            model_row,
            textvariable=self.bg_model_var,
            values=[],
            state="disabled",
            style="Dark.TCombobox",
            width=24,
        )
        self.bg_model_combo.pack(side="left", fill="x", expand=True)
        self.bg_model_combo.bind(
            "<<ComboboxSelected>>", self._on_background_model_selected
        )
        action_row = ttk.Frame(parent, style="Panel.TFrame")
        action_row.pack(fill="x", pady=(5, 3))
        self.bg_remove_btn = ttk.Button(
            action_row,
            text="Remove Background",
            style="PanelTool.TButton",
            command=self.start_background_removal,
            state="disabled",
        )
        self.bg_remove_btn.pack(side="left", fill="x", expand=True)
        self.bg_cancel_btn = ttk.Button(
            action_row,
            text="Cancel",
            style="Small.TButton",
            command=self.cancel_background_removal,
            state="disabled",
        )
        self.bg_cancel_btn.pack(side="left", padx=(6, 0))
        self.bg_progress_bar = ttk.Progressbar(
            parent,
            mode="indeterminate",
            maximum=100.0,
            style="Model.Horizontal.TProgressbar",
        )
        self.bg_progress_bar.pack(fill="x", pady=(2, 5))
        self.bg_status_var = tk.StringVar(value="")
        ttk.Label(
            parent,
            textvariable=self.bg_status_var,
            style="Hint.TLabel",
            wraplength=330,
            justify="left",
        ).pack(anchor="w", pady=(0, 4))
        preview_row = ttk.Frame(parent, style="Panel.TFrame")
        preview_row.pack(fill="x", pady=3)
        self.bg_preview_original_btn = ttk.Button(
            preview_row,
            text="Preview Original",
            style="Small.TButton",
            command=lambda: self._preview_background_result("original"),
            state="disabled",
        )
        self.bg_preview_original_btn.pack(side="left", fill="x", expand=True)
        self.bg_preview_processed_btn = ttk.Button(
            preview_row,
            text="Preview Processed",
            style="Small.TButton",
            command=lambda: self._preview_background_result("processed"),
            state="disabled",
        )
        self.bg_preview_processed_btn.pack(
            side="left", fill="x", expand=True, padx=(6, 0)
        )
        commit_row = ttk.Frame(parent, style="Panel.TFrame")
        commit_row.pack(fill="x", pady=3)
        self.bg_apply_btn = ttk.Button(
            commit_row,
            text="Apply Result",
            style="Accent.TButton",
            command=self.apply_background_result,
            state="disabled",
        )
        self.bg_apply_btn.pack(side="left", fill="x", expand=True)
        self.bg_restore_btn = ttk.Button(
            commit_row,
            text="Restore Original",
            style="Small.TButton",
            command=self.restore_original_image,
            state="disabled",
        )
        self.bg_restore_btn.pack(side="left", fill="x", expand=True, padx=(6, 0))
        ttk.Button(
            parent,
            text="Manage Models…",
            style="Small.TButton",
            command=self.open_model_manager,
        ).pack(fill="x", pady=(3, 2))
        ttk.Label(
            parent,
            text="Runs locally on CPU and writes a transparent PNG alongside TitleGUI's processed assets. Your source image and its alpha are preserved.",
            style="Hint.TLabel",
            wraplength=330,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))

    def _build_transitions_section(self):
        _wrapper, body = self._build_collapsible(
            self.left_inner,
            "TRANSITIONS",
            "transitions",
            pack_wrapper=False,
            padx=14,
            pady=(11, 0),
        )
        self._transition_controls = []
        ttk.Label(
            body,
            text="Per-layer entry and exit motion (Video Overlay Mode).",
            style="Hint.TLabel",
            wraplength=330,
            justify="left",
        ).pack(anchor="w", pady=(0, 4))

        def combo_row(label, var, values, callback):
            row = ttk.Frame(body, style="Panel.TFrame")
            row.pack(fill="x", pady=3)
            ttk.Label(
                row, text=label, style="PanelMuted.TLabel", width=10, anchor="w"
            ).pack(side="left")
            combo = ttk.Combobox(
                row,
                textvariable=var,
                values=values,
                state="readonly",
                style="Dark.TCombobox",
                width=20,
            )
            combo.pack(side="left", fill="x", expand=True)
            combo.bind("<<ComboboxSelected>>", callback)
            self._transition_controls.append((combo, "readonly"))
            return combo

        def duration_row(label, var, key):
            row = ttk.Frame(body, style="Panel.TFrame")
            row.pack(fill="x", pady=3)
            ttk.Label(
                row, text=label, style="PanelMuted.TLabel", width=14, anchor="w"
            ).pack(side="left")
            spin = ttk.Spinbox(
                row,
                from_=0.1,
                to=3.0,
                increment=0.1,
                textvariable=var,
                width=7,
                style="Dark.TSpinbox",
                justify="center",
            )
            spin.pack(side="left")
            spin.bind(
                "<Return>", lambda _e, k=key: self._commit_transition_duration(k, True)
            )
            spin.bind(
                "<KP_Enter>", lambda _e, k=key: self._commit_transition_duration(k, True)
            )
            spin.bind(
                "<FocusOut>", lambda _e, k=key: self._commit_transition_duration(k, False)
            )
            self._transition_controls.append((spin, "normal"))
            ttk.Label(row, text="seconds", style="Hint.TLabel").pack(
                side="left", padx=(6, 0)
            )
            return spin

        combo_row(
            "In effect",
            self.transition_in_var,
            [label for label, _value in IN_TRANSITION_OPTIONS],
            lambda _e: self._on_transition_selection_changed("in_transition"),
        )
        duration_row("In duration", self.transition_in_duration_var, "in_duration")
        combo_row(
            "In curve",
            self.transition_in_easing_var,
            [label for label, _value in TRANSITION_CURVES],
            lambda _e: self._on_transition_selection_changed("in_easing"),
        )
        combo_row(
            "Out effect",
            self.transition_out_var,
            [label for label, _value in OUT_TRANSITION_OPTIONS],
            lambda _e: self._on_transition_selection_changed("out_transition"),
        )
        duration_row("Out duration", self.transition_out_duration_var, "out_duration")
        combo_row(
            "Out curve",
            self.transition_out_easing_var,
            [label for label, _value in TRANSITION_CURVES],
            lambda _e: self._on_transition_selection_changed("out_easing"),
        )
        self.play_preview_btn = ttk.Button(
            body,
            text="Play Preview",
            style="PanelTool.TButton",
            command=self.play_transition_preview,
        )
        self.play_preview_btn.pack(fill="x", pady=(6, 2))
        ttk.Label(
            body,
            text="Transitions apply to the selected text/image layer or quick Badge/Bar. Shift snaps dial and canvas rotation to 15° steps.",
            style="Hint.TLabel",
            wraplength=330,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))

    def _build_video_tools(self):
        body = self._make_section("VIDEO OVERLAY TOOLS", key="video_tools")
        self._video_tools_outer = self._sections["video_tools"]["wrapper"]
        srt_row = ttk.Frame(body, style="Panel.TFrame")
        srt_row.pack(fill="x", pady=(0, 4))
        self.import_srt_btn = ttk.Button(
            srt_row,
            text="Import .SRT…",
            style="PanelTool.TButton",
            command=self.import_srt_dialog,
        )
        self.import_srt_btn.pack(side="left", fill="x", expand=True)
        self.export_srt_btn = ttk.Button(
            srt_row,
            text="Export .SRT…",
            style="PanelTool.TButton",
            command=self.export_srt_dialog,
        )
        self.export_srt_btn.pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.auto_subtitles_btn = ttk.Button(
            body,
            text="Auto-Subtitles (Local Whisper)…",
            style="PanelTool.TButton",
            command=self.auto_subtitles_dialog,
            state="disabled",
        )
        self.auto_subtitles_btn.pack(fill="x", pady=(0, 4))
        self.whisper_setup_btn = ttk.Button(
            body,
            text="Whisper.cpp Setup…",
            style="Small.TButton",
            command=self.whisper_cpp_setup_dialog,
        )
        self.whisper_setup_btn.pack(fill="x", pady=(0, 4))
        self.whisper_hint_var = tk.StringVar(value="")
        ttk.Label(
            body,
            textvariable=self.whisper_hint_var,
            style="Hint.TLabel",
            wraplength=356,
            justify="left",
        ).pack(anchor="w", pady=(0, 2))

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
        bar.grid(row=4, column=0, sticky="ew")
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
        self.root.bind("<Control-s>", lambda _e: self._export_current() or "break")
        self.root.bind("<Control-S>", lambda _e: self._export_current() or "break")
        self.root.bind("<Control-z>", lambda _e: self.undo() or "break")
        self.root.bind("<Control-Z>", lambda _e: self.undo() or "break")
        self.root.bind("<Control-Shift-z>", lambda _e: self.redo() or "break")
        self.root.bind("<Control-Shift-Z>", lambda _e: self.redo() or "break")
        self.root.bind("<Control-y>", lambda _e: self.redo() or "break")
        self.root.bind("<Control-Y>", lambda _e: self.redo() or "break")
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
        layer = self._selected_layer()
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
            new_x = layer["x"] + dx
            new_y = layer["y"] + dy
            if new_x != layer["x"] or new_y != layer["y"]:
                self._record_history(f"nudge:{layer['id']}")
                layer["x"] = new_x
                layer["y"] = new_y
                if layer.get("kind") == "image":
                    self._sync_image_num_vars(layer, {"x", "y"})
                else:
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
            new_x = self.state["badge_x"] + dx
            new_y = self.state["badge_y"] + dy
            if new_x != self.state["badge_x"] or new_y != self.state["badge_y"]:
                self._record_history("nudge:badge")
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
                new_y = self.state["bar_y"] + dy
                if new_y != self.state["bar_y"]:
                    self._record_history("nudge:bar")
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
            self._record_history(f"quick-text:{key}")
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
        self._record_history(f"quick-num:{key}")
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
        if changed:
            self._record_history(f"quick-num:{key}")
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

    def _coordinate_limit(self):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        return max(10000, canvas_w, canvas_h)

    def _dynamic_range(self, key):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        limit = self._coordinate_limit()
        if key == "badge_w":
            return 48, canvas_w
        if key == "badge_h":
            return 32, canvas_h
        if key in {"badge_x", "badge_y", "bar_y"}:
            return -limit, limit
        if key == "bar_h":
            return 40, canvas_h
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
        clamp("bar_h", 40, canvas_h)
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
                try:
                    self.slide_scale.configure(
                        from_=-max(1, canvas_h), to=max(1, canvas_h)
                    )
                except tk.TclError:
                    pass
                self.slide_var.set(
                    float(max(-canvas_h, min(canvas_h, self.state["bar_y"])))
                )
        finally:
            self._syncing = False

    def _history_snapshot(self):
        return {
            "state": copy.deepcopy(self.state),
            "layers": copy.deepcopy(self.layers),
            "stack_order": list(self.stack_order),
            "active": self.active,
        }

    def _update_history_buttons(self):
        if self.undo_btn is not None:
            self.undo_btn.configure(
                state="normal" if self._undo_stack else "disabled"
            )
        if self.redo_btn is not None:
            self.redo_btn.configure(
                state="normal" if self._redo_stack else "disabled"
            )

    def _reset_history_coalesce(self):
        self._history_last_key = None
        self._history_last_time = 0.0

    def _record_snapshot(self, snapshot, key=None, coalesce=0.65, force=False):
        if self._history_suppress:
            return
        if not force and key and self._history_gesture_key == key:
            return
        now = time.monotonic()
        if (
            not force
            and key
            and self._history_last_key == key
            and (now - self._history_last_time) <= coalesce
            and self._undo_stack
        ):
            self._history_last_time = now
            return
        if not force and self._undo_stack and self._undo_stack[-1] == snapshot:
            self._history_last_key = key
            self._history_last_time = now
            return
        self._undo_stack.append(snapshot)
        if len(self._undo_stack) > HISTORY_LIMIT:
            del self._undo_stack[0]
        self._redo_stack.clear()
        self._history_last_key = key
        self._history_last_time = now
        self._update_history_buttons()

    def _record_history(self, key=None, coalesce=0.65):
        self._record_snapshot(self._history_snapshot(), key=key, coalesce=coalesce)

    def _begin_history_gesture(self, key):
        self._record_snapshot(self._history_snapshot(), key=key, force=True)
        self._history_gesture_key = key

    def _end_history_gesture(self):
        self._history_gesture_key = None
        self._reset_history_coalesce()

    def _clear_history(self):
        self._undo_stack = []
        self._redo_stack = []
        self._history_gesture_key = None
        self._reset_history_coalesce()
        self._update_history_buttons()

    def _restore_history_snapshot(self, snapshot):
        self._history_suppress += 1
        try:
            self.state.clear()
            self.state.update(copy.deepcopy(snapshot.get("state", self.state)))
            self.layers = copy.deepcopy(snapshot.get("layers", []))
            raw_order = snapshot.get("stack_order")
            if isinstance(raw_order, list):
                self.stack_order = [
                    token
                    for token in raw_order
                    if token in {layer.get("id") for layer in self.layers}
                    or token in {"badge", "bar"}
                ]
            else:
                self.stack_order = self._default_stack_order()
            self._normalize_stack_order()
            active = snapshot.get("active")
            if active in self.stack_order:
                self.active = active
            else:
                self.active = None
            self.drag_mode = None
            self.drag_layer_id = None
            self.drag_origin = None
            self.drag_start = None
            self.snap_guides = set()
            self._background_candidates.clear()
            self._background_preview_modes.clear()
            self._sync_vars_from_state()
            self._refresh_field_limits()
            self._update_slide_scale()
            self._sync_layer_ui()
            self._request_preview()
        finally:
            self._history_suppress -= 1

    def undo(self):
        if self._history_suppress:
            return
        if not self._undo_stack:
            self._set_status("Nothing to undo", "normal")
            return
        self._end_history_gesture()
        current = self._history_snapshot()
        snapshot = self._undo_stack.pop()
        self._redo_stack.append(current)
        self._restore_history_snapshot(snapshot)
        self._reset_history_coalesce()
        self._update_history_buttons()
        self._set_status(f"Undo ({len(self._undo_stack)} left)", "normal")

    def redo(self):
        if self._history_suppress:
            return
        if not self._redo_stack:
            self._set_status("Nothing to redo", "normal")
            return
        self._end_history_gesture()
        current = self._history_snapshot()
        snapshot = self._redo_stack.pop()
        self._undo_stack.append(current)
        if len(self._undo_stack) > HISTORY_LIMIT:
            del self._undo_stack[0]
        self._restore_history_snapshot(snapshot)
        self._reset_history_coalesce()
        self._update_history_buttons()
        self._set_status(f"Redo ({len(self._redo_stack)} left)", "normal")

    def _default_stack_order(self):
        order = [
            token
            for token in ("badge", "bar")
            if bool(self.state.get(f"{token}_enabled", True))
        ]
        order.extend(layer["id"] for layer in self.layers)
        return order

    def _normalize_stack_order(self):
        custom_ids = [layer["id"] for layer in self.layers]
        enabled_quick = [
            token
            for token in ("badge", "bar")
            if bool(self.state.get(f"{token}_enabled", True))
        ]
        normalized = []
        for token in self.stack_order:
            if token in {"badge", "bar"}:
                if token in enabled_quick and token not in normalized:
                    normalized.append(token)
            elif token in custom_ids and token not in normalized:
                normalized.append(token)
        missing_quick = [
            token for token in enabled_quick if token not in normalized
        ]
        normalized = missing_quick + normalized
        for layer_id in custom_ids:
            if layer_id not in normalized:
                normalized.append(layer_id)
        self.stack_order = normalized
        by_id = {layer["id"]: layer for layer in self.layers}
        ordered_layers = [
            by_id[token] for token in self.stack_order if token in by_id
        ]
        if len(ordered_layers) == len(self.layers):
            self.layers = ordered_layers

    def _quick_enabled(self, token):
        return token in self.stack_order and bool(
            self.state.get(f"{token}_enabled", True)
        )

    def _stack_token_layer(self, token):
        if token in {"badge", "bar"}:
            return None
        return self._find_layer(token)

    @property
    def text_layers(self):
        return [layer for layer in self.layers if layer.get("kind") != "image"]

    @property
    def image_layers(self):
        return [layer for layer in self.layers if layer.get("kind") == "image"]

    def _find_layer(self, layer_id):
        if not layer_id:
            return None
        for layer in self.layers:
            if layer.get("id") == layer_id:
                return layer
        return None

    def _find_text_layer(self, layer_id):
        layer = self._find_layer(layer_id)
        if layer is not None and layer.get("kind") != "image":
            return layer
        return None

    def _selected_layer(self):
        if self.active in (None, "badge", "bar"):
            return None
        return self._find_layer(self.active)

    def _selected_text_layer(self):
        layer = self._selected_layer()
        if layer is not None and layer.get("kind") != "image":
            return layer
        return None

    def _selected_image_layer(self):
        layer = self._selected_layer()
        if layer is not None and layer.get("kind") == "image":
            return layer
        return None

    def _video_duration(self):
        if not self.video_info:
            return 0.0
        try:
            return max(0.0, float(self.video_info.get("duration", 0.0) or 0.0))
        except (TypeError, ValueError):
            return 0.0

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
        duration = self._video_duration()
        layer = dict(TEXT_LAYER_DEFAULTS)
        layer.update(
            {
                "kind": "text",
                "id": f"txt-{uuid.uuid4().hex[:10]}",
                "x": x,
                "y": y,
                "w": width,
                "h": height,
                "font_family": family,
                "font_size": font_size,
                "end_time": duration if duration > 0 else 10.0,
            }
        )
        return layer

    def _new_image_layer(self, path, source_w, source_h):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        max_w, max_h = canvas_w * 0.34, canvas_h * 0.34
        scale = min(max_w / max(1, source_w), max_h / max(1, source_h))
        width = max(24, min(canvas_w, int(round(source_w * scale))))
        height = max(24, min(canvas_h, int(round(source_h * scale))))
        x = max(0, (canvas_w - width) // 2)
        y = max(0, (canvas_h - height) // 2)
        duration = self._video_duration()
        layer = dict(IMAGE_LAYER_DEFAULTS)
        layer.update(
            {
                "kind": "image",
                "id": f"img-{uuid.uuid4().hex[:10]}",
                "path": os.path.abspath(path),
                "source_w": int(source_w),
                "source_h": int(source_h),
                "x": x,
                "y": y,
                "w": width,
                "h": height,
                "end_time": duration if duration > 0 else 10.0,
            }
        )
        return layer

    def _layer_preview_text(self, layer):
        snippet = _clean_layer_text(layer.get("text", "")).replace("\n", " / ").strip()
        if len(snippet) > 28:
            snippet = snippet[:27] + "…"
        return f"Text · {snippet}" if snippet else "Text · (empty)"

    def _layer_preview_label(self, layer):
        if layer.get("kind") == "image":
            name = Path(str(layer.get("path", ""))).name or "(missing image)"
            if not os.path.isfile(str(layer.get("path", ""))):
                name += " (missing)"
            return f"Image · {name}"
        return self._layer_preview_text(layer)

    def _stack_token_label(self, token):
        if token == "bar":
            return "Bottom Bar · quick preset"
        if token == "badge":
            return "Top Badge · quick preset"
        layer = self._find_layer(token)
        return self._layer_preview_label(layer) if layer is not None else token

    def _refresh_layer_list(self):
        if self.layer_list is None:
            return
        self._normalize_stack_order()
        self._layer_list_syncing = True
        try:
            self.layer_list.delete(0, "end")
            self._layer_list_ids = []
            for token in reversed(self.stack_order):
                self.layer_list.insert("end", self._stack_token_label(token))
                self._layer_list_ids.append(token)
            if self.active in self._layer_list_ids:
                index = self._layer_list_ids.index(self.active)
                self.layer_list.selection_set(index)
                self.layer_list.see(index)
            else:
                self.layer_list.selection_clear(0, "end")
        finally:
            self._layer_list_syncing = False
        selected_token = self.active if self.active in self.stack_order else None
        if self.delete_layer_btn is not None:
            self.delete_layer_btn.configure(
                state="normal" if selected_token is not None else "disabled"
            )
        if self.backward_layer_btn is not None and self.forward_layer_btn is not None:
            if selected_token is None:
                self.backward_layer_btn.configure(state="disabled")
                self.forward_layer_btn.configure(state="disabled")
            else:
                index = self.stack_order.index(selected_token)
                self.backward_layer_btn.configure(
                    state="normal" if index > 0 else "disabled"
                )
                self.forward_layer_btn.configure(
                    state="normal" if index < len(self.stack_order) - 1 else "disabled"
                )
        if self.add_badge_btn is not None:
            self.add_badge_btn.configure(
                state="disabled" if "badge" in self.stack_order else "normal"
            )
        if self.add_bar_btn is not None:
            self.add_bar_btn.configure(
                state="disabled" if "bar" in self.stack_order else "normal"
            )

    def _sync_timing_frame_visibility(self, layer):
        for frame, kind in (
            (self._text_timing_frame, "text"),
            (self._image_timing_frame, "image"),
        ):
            if frame is None:
                continue
            show = (
                self.mode == "video"
                and layer is not None
                and (layer.get("kind") == "image" if kind == "image" else layer.get("kind") != "image")
            )
            if show:
                if not frame.winfo_manager():
                    frame.pack(fill="x", pady=(6, 0))
            elif frame.winfo_manager():
                frame.pack_forget()

    def _refresh_layer_inspector(self):
        if self._layer_detail_wrap is None:
            return
        layer = self._selected_layer()
        if layer is None:
            if self.active == "badge" and self._quick_enabled("badge"):
                self._ensure_section_expanded("top_badge")
            elif self.active == "bar" and self._quick_enabled("bar"):
                self._ensure_section_expanded("bottom_bar")
        elif layer.get("kind") == "image":
            if self._layer_detail_inner.winfo_manager():
                self._layer_detail_inner.pack_forget()
            if not self._image_layer_inner.winfo_manager():
                self._image_layer_inner.pack(fill="x")
            self._ensure_section_expanded("image_layer")
            self._load_image_vars(layer)
        else:
            if self._image_layer_inner.winfo_manager():
                self._image_layer_inner.pack_forget()
            if not self._layer_detail_inner.winfo_manager():
                self._layer_detail_inner.pack(fill="x")
            self._ensure_section_expanded("text_layer")
            self._load_layer_vars(layer)
        self._sync_timing_frame_visibility(layer)
        self._load_transition_vars()
        self._update_dynamic_sections()
        if layer is None or layer.get("kind") != "image":
            self._refresh_background_controls()
        self._schedule_timeline()

    def _update_dynamic_sections(self):
        if self.left_canvas is None:
            return
        try:
            scroll_pos = self.left_canvas.yview()[0]
        except Exception:
            scroll_pos = 0.0
        badge_present = self._quick_enabled("badge")
        bar_present = self._quick_enabled("bar")
        for row in self.title_text_rows.values():
            if row.winfo_manager():
                row.pack_forget()
        for key in ("badge_text", "title_text", "subtitle_text"):
            row = self.title_text_rows.get(key)
            visible = badge_present if key == "badge_text" else bar_present
            if row is not None and visible and self.title_text_hint is not None:
                row.pack(fill="x", pady=3, before=self.title_text_hint)
        selected_layer = self._selected_layer()
        top_keys = (
            "layers",
            "title_text",
            "top_badge",
            "bottom_bar",
            "transitions",
            "video_tools",
        )
        for key in top_keys:
            data = self._sections.get(key)
            if data and data["wrapper"].winfo_manager():
                data["wrapper"].pack_forget()
        if self._layer_detail_wrap is not None and self._layer_detail_wrap.winfo_manager():
            self._layer_detail_wrap.pack_forget()
        if self._reset_wrap is not None and self._reset_wrap.winfo_manager():
            self._reset_wrap.pack_forget()
        blocks = []
        if "layers" in self._sections:
            blocks.append((self._sections["layers"]["wrapper"], (11, 0)))
        if selected_layer is not None:
            blocks.append((self._layer_detail_wrap, (11, 0)))
        if self.mode == "video" and "transitions" in self._sections:
            blocks.append((self._sections["transitions"]["wrapper"], (11, 0)))
        if (badge_present or bar_present) and "title_text" in self._sections:
            blocks.append((self._sections["title_text"]["wrapper"], (11, 0)))
        if badge_present and "top_badge" in self._sections:
            blocks.append((self._sections["top_badge"]["wrapper"], (11, 0)))
        if bar_present and "bottom_bar" in self._sections:
            blocks.append((self._sections["bottom_bar"]["wrapper"], (11, 0)))
        if self.mode == "video" and "video_tools" in self._sections:
            blocks.append((self._sections["video_tools"]["wrapper"], (11, 0)))
        for wrapper, (top_pad, bottom_pad) in blocks:
            wrapper.pack(fill="x", padx=14, pady=(top_pad, bottom_pad))
        if self._reset_wrap is not None:
            self._reset_wrap.pack(fill="x", padx=14, pady=(16, 0))
        try:
            self.left_canvas.update_idletasks()
            self.left_canvas.yview_moveto(scroll_pos)
        except Exception:
            pass

    def _sync_layer_ui(self):
        self._refresh_layer_list()
        self._refresh_layer_inspector()
        self._schedule_timeline()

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
        if layer is None or layer.get("kind") == "image":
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
            self._load_shadow_vars(layer)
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
            self._sync_layer_slider_vars(layer)
            self._sync_rotation_controls(layer)
        finally:
            self._layer_syncing = was_syncing
        self._load_timing_vars(layer)

    def _sync_layer_num_vars(self, layer, keys=None):
        if layer is None or layer.get("kind") == "image":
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
        limit = self._coordinate_limit()
        if key == "w":
            return 48, canvas_w
        if key == "h":
            return 32, canvas_h
        if key in {"x", "y"}:
            return -limit, limit
        if key == "font_size":
            return 8, 300
        if key == "bg_opacity":
            return 0, 100
        if key == "rotation":
            return -180, 180
        if key == "curve":
            return -360, 360
        if key == "curve_radius":
            return 40, 2000
        return 0, max(canvas_w, canvas_h)

    def _refresh_layer_field_limits(self, layer):
        if layer is None or layer.get("kind") == "image" or not self.layer_num_widgets:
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
        return changed

    def _image_aspect(self, layer):
        if normalize_mask_name(layer.get("mask", "none")) in MASK_SQUARE_LOCKED:
            return 1.0
        source_w = float(layer.get("source_w", 0) or 0)
        source_h = float(layer.get("source_h", 0) or 0)
        if source_w <= 0 or source_h <= 0:
            return max(1e-6, float(layer.get("w", 1)) / max(1.0, float(layer.get("h", 1))))
        left, top, right, bottom = _layer_crop_values(layer)
        crop_w = source_w * (1.0 - (left + right) / 100.0)
        crop_h = source_h * (1.0 - (top + bottom) / 100.0)
        if crop_w <= 0 or crop_h <= 0:
            return max(1e-6, float(layer.get("w", 1)) / max(1.0, float(layer.get("h", 1))))
        return crop_w / crop_h

    def _enforce_image_crop(self, layer):
        left, top, right, bottom = _layer_crop_values(layer)
        left = int(round(left))
        right = int(round(right))
        top = int(round(top))
        bottom = int(round(bottom))
        if left + right > 90:
            right = max(0, 90 - left)
        if top + bottom > 90:
            bottom = max(0, 90 - top)
        layer["crop_left"] = left
        layer["crop_right"] = right
        layer["crop_top"] = top
        layer["crop_bottom"] = bottom
        return ["crop_left", "crop_right", "crop_top", "crop_bottom"]

    def _enforce_image_geometry(self, layer):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        changed = []

        def clamp(key, low, high):
            value = max(low, min(high, int(round(float(layer.get(key, low))))))
            if value != layer.get(key):
                layer[key] = value
                changed.append(key)

        clamp("w", 24, canvas_w)
        clamp("h", 24, canvas_h)
        return changed

    def _fit_image_aspect(self, layer, preserve_center=True, width=None):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        aspect = max(1e-6, self._image_aspect(layer))
        target_w = int(round(width if width is not None else layer.get("w", 24)))
        target_w = max(24, min(canvas_w, target_w))
        target_h = max(24, min(canvas_h, int(round(target_w / aspect))))
        if target_h == canvas_h and int(round(target_h * aspect)) < target_w:
            target_w = max(24, min(canvas_w, int(round(target_h * aspect))))
        if preserve_center:
            center_x = float(layer.get("x", 0)) + float(layer.get("w", 24)) / 2.0
            center_y = float(layer.get("y", 0)) + float(layer.get("h", 24)) / 2.0
            target_x = int(round(center_x - target_w / 2.0))
            target_y = int(round(center_y - target_h / 2.0))
        else:
            target_x = int(layer.get("x", 0))
            target_y = int(layer.get("y", 0))
        layer["w"] = target_w
        layer["h"] = target_h
        layer["x"] = target_x
        layer["y"] = target_y
        return self._enforce_image_geometry(layer)

    def _clamp_layers(self):
        for layer in self.layers:
            if layer.get("kind") == "image":
                self._enforce_image_crop(layer)
                self._enforce_image_geometry(layer)
            else:
                self._enforce_layer_geometry(layer)

    def _clamp_text_layers(self):
        self._clamp_layers()

    def _on_layer_text_changed(self, _event=None):
        if self._layer_syncing or self.layer_text_widget is None:
            return
        layer = self._selected_text_layer()
        if layer is None:
            return
        text = self.layer_text_widget.get("1.0", "end-1c")
        if text != layer.get("text", ""):
            self._record_history(f"text:{layer['id']}")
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
        self._record_history(f"layer:{layer['id']}:{key}")
        layer[key] = value
        clamped = self._enforce_layer_geometry(layer)
        if clamped:
            self._sync_layer_num_vars(layer, set(clamped) - {key})
        self._refresh_layer_field_limits(layer)
        if key == "rotation":
            self._sync_rotation_controls(layer)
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
        if changed:
            self._record_history(f"layer:{layer['id']}:{key}")
        layer[key] = value
        clamped = self._enforce_layer_geometry(layer)
        self._sync_layer_num_vars(layer)
        self._refresh_layer_field_limits(layer)
        if key == "rotation":
            self._sync_rotation_controls(layer)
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
            self._record_history()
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
            self._record_history()
            layer["align"] = value
            self._request_preview()

    def _on_layer_toggle_changed(self):
        if self._layer_syncing:
            return
        layer = self._selected_text_layer()
        if layer is None:
            return
        self._record_history()
        layer["bold"] = bool(self.layer_bold_var.get())
        layer["italic"] = bool(self.layer_italic_var.get())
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
            self._record_history()
            value = str(chosen[1]).upper()
            layer[prop] = value
            button = self.layer_color_btn if prop == "color" else self.layer_bg_color_btn
            if button is not None:
                button.configure(bg=value, activebackground=value)
            self._request_preview()

    def _image_dynamic_range(self, layer, key):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        limit = self._coordinate_limit()
        if key == "w":
            return 24, canvas_w
        if key == "h":
            return 24, canvas_h
        if key in {"x", "y"}:
            return -limit, limit
        if key == "rotation":
            return -180, 180
        return 0, max(canvas_w, canvas_h)

    def _refresh_image_field_limits(self, layer):
        if layer is None or not self.image_num_widgets:
            return
        for key, widget in self.image_num_widgets.items():
            low, high = self._image_dynamic_range(layer, key)
            try:
                widget.configure(from_=low, to=high)
            except tk.TclError:
                pass

    def _load_image_vars(self, layer):
        if layer is None or layer.get("kind") != "image":
            return
        was_syncing = self._image_syncing
        self._image_syncing = True
        try:
            if self.image_path_var is not None:
                path = str(layer.get("path", ""))
                label = Path(path).name or path
                if path and not os.path.isfile(path):
                    label = f"{label} (missing)"
                if str(layer.get("processed_path", "") or "").strip():
                    label = f"{label} · background removed"
                self.image_path_var.set(label)
            mask = normalize_mask_name(layer.get("mask", "none"))
            if self.image_mask_var is not None:
                self.image_mask_var.set(MASK_LABEL_BY_VALUE.get(mask, "None"))
            if self.image_aspect_var is not None:
                self.image_aspect_var.set(
                    True
                    if mask in MASK_SQUARE_LOCKED
                    else bool(layer.get("aspect_locked", True))
                )
            if self.tint_enabled_var is not None:
                self.tint_enabled_var.set(bool(layer.get("tint_enabled", False)))
            if self.tint_color_btn is not None:
                tint_color = normalize_hex_color(
                    layer.get("tint_color", "#FFFFFF"), "#FFFFFF"
                )
                self.tint_color_btn.configure(
                    bg=tint_color, activebackground=tint_color
                )
            self._load_shadow_vars(layer)
            self._update_mask_control_state(layer)
            for key, var in self.image_num_vars.items():
                target = str(layer.get(key, 0))
                if var.get() != target:
                    var.set(target)
            for key, var in self.image_scale_vars.items():
                target = float(layer.get(key, 0))
                if abs(float(var.get()) - target) > 0.001:
                    var.set(target)
                if key in self.image_scale_labels:
                    self.image_scale_labels[key].set(f"{int(round(target))}%")
            self._refresh_image_field_limits(layer)
            self._sync_rotation_controls(layer)
        finally:
            self._image_syncing = was_syncing
        self._load_timing_vars(layer)
        self._refresh_background_controls()

    def _sync_image_num_vars(self, layer, keys=None):
        if layer is None:
            return
        was_syncing = self._image_syncing
        self._image_syncing = True
        try:
            for key, var in self.image_num_vars.items():
                if keys is not None and key not in keys:
                    continue
                target = str(layer.get(key, 0))
                if var.get() != target:
                    var.set(target)
        finally:
            self._image_syncing = was_syncing

    def _sync_image_scale_vars(self, layer, keys=None):
        if layer is None:
            return
        was_syncing = self._image_syncing
        self._image_syncing = True
        try:
            for key, var in self.image_scale_vars.items():
                if keys is not None and key not in keys:
                    continue
                target = float(layer.get(key, 0))
                if abs(float(var.get()) - target) > 0.001:
                    var.set(target)
                if key in self.image_scale_labels:
                    self.image_scale_labels[key].set(f"{int(round(target))}%")
        finally:
            self._image_syncing = was_syncing

    def _apply_image_dimension(self, layer, key, value):
        if key == "w":
            if layer.get("aspect_locked", True):
                self._fit_image_aspect(layer, preserve_center=False, width=value)
            else:
                layer["w"] = max(24, min(CANVAS[self.current_fmt][0], int(value)))
        elif key == "h":
            if layer.get("aspect_locked", True):
                target_w = int(round(int(value) * self._image_aspect(layer)))
                self._fit_image_aspect(layer, preserve_center=False, width=target_w)
            else:
                layer["h"] = max(24, min(CANVAS[self.current_fmt][1], int(value)))
        else:
            layer[key] = int(value)
        return self._enforce_image_geometry(layer)

    def _on_image_num_changed(self, key):
        if self._image_syncing:
            return
        layer = self._selected_image_layer()
        if layer is None:
            return
        raw = self.image_num_vars[key].get().strip()
        if not raw:
            return
        try:
            value = int(raw)
        except ValueError:
            return
        low, high = self._image_dynamic_range(layer, key)
        if value < low or value > high:
            return
        if value == layer.get(key):
            return
        self._record_history(f"image:{layer['id']}:{key}")
        clamped = self._apply_image_dimension(layer, key, value)
        if clamped:
            self._sync_image_num_vars(layer, set(clamped) - {key})
        self._refresh_image_field_limits(layer)
        if key == "rotation":
            self._sync_rotation_controls(layer)
        self._request_preview()

    def _commit_image_num(self, key, select=False):
        layer = self._selected_image_layer()
        if layer is None:
            return None
        raw = self.image_num_vars[key].get().strip()
        try:
            value = int(raw)
        except ValueError:
            value = int(layer.get(key, 0))
        low, high = self._image_dynamic_range(layer, key)
        value = max(low, min(high, value))
        changed = value != layer.get(key)
        if changed:
            self._record_history(f"image:{layer['id']}:{key}")
        clamped = self._apply_image_dimension(layer, key, value)
        self._sync_image_num_vars(layer)
        self._refresh_image_field_limits(layer)
        if key == "rotation":
            self._sync_rotation_controls(layer)
        if changed or clamped or raw != str(layer.get(key)):
            self._request_preview()
        if select:
            widget = self.image_num_widgets.get(key)
            if widget is not None:
                widget.selection_range(0, "end")
                widget.icursor("end")
            return "break"
        return None

    def _on_image_scale_changed(self, key, value):
        if self._image_syncing:
            return
        layer = self._selected_image_layer()
        if layer is None:
            return
        try:
            number = int(round(float(value)))
        except (TypeError, ValueError):
            return
        if key == "opacity":
            number = max(0, min(100, number))
            if number == layer.get(key):
                return
            self._record_history(f"image:{layer['id']}:{key}")
            layer[key] = number
        elif key == "corner_radius":
            number = max(0, min(50, number))
            if number == layer.get(key):
                return
            self._record_history(f"image:{layer['id']}:{key}")
            layer[key] = number
        elif key in {"crop_top", "crop_bottom", "crop_left", "crop_right"}:
            number = max(0, min(90, number))
            self._record_history(f"image:{layer['id']}:{key}")
            layer[key] = number
            self._enforce_image_crop(layer)
            if layer.get("aspect_locked", True):
                self._fit_image_aspect(layer, preserve_center=True)
            self._sync_image_num_vars(layer, {"x", "y", "w", "h"})
            self._refresh_image_field_limits(layer)
        else:
            return
        self._sync_image_scale_vars(layer)
        self._request_preview()

    def _on_image_aspect_toggled(self):
        if self._image_syncing:
            return
        layer = self._selected_image_layer()
        if layer is None:
            return
        locked = bool(self.image_aspect_var.get())
        if (
            normalize_mask_name(layer.get("mask", "none")) in MASK_SQUARE_LOCKED
            and not locked
        ):
            self.image_aspect_var.set(True)
            self._update_mask_control_state(layer)
            return
        if locked == bool(layer.get("aspect_locked", True)):
            return
        self._record_history()
        layer["aspect_locked"] = locked
        if locked:
            self._fit_image_aspect(layer, preserve_center=True)
        self._sync_image_num_vars(layer)
        self._refresh_image_field_limits(layer)
        self._request_preview()

    def _update_mask_control_state(self, layer):
        mask = normalize_mask_name(layer.get("mask", "none"))
        locked = mask in MASK_SQUARE_LOCKED
        if self.image_aspect_check is not None:
            try:
                self.image_aspect_check.configure(state="disabled" if locked else "normal")
            except tk.TclError:
                pass
        if locked and self.image_aspect_var is not None:
            self.image_aspect_var.set(True)

    def _fit_square_image(self, layer):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        side = max(float(layer.get("w", 24)), float(layer.get("h", 24)))
        side = max(24, min(float(min(canvas_w, canvas_h)), side))
        side = int(round(side))
        center_x = float(layer.get("x", 0)) + float(layer.get("w", 24)) / 2.0
        center_y = float(layer.get("y", 0)) + float(layer.get("h", 24)) / 2.0
        layer["w"] = side
        layer["h"] = side
        layer["x"] = int(round(center_x - side / 2.0))
        layer["y"] = int(round(center_y - side / 2.0))
        layer["aspect_locked"] = True

    def _on_image_mask_selected(self, _event=None):
        if self._image_syncing:
            return
        layer = self._selected_image_layer()
        if layer is None:
            return
        label = self.image_mask_var.get()
        mask = MASK_VALUE_BY_LABEL.get(label, normalize_mask_name(label))
        if mask == normalize_mask_name(layer.get("mask", "none")):
            self._update_mask_control_state(layer)
            return
        self._record_history()
        layer["mask"] = mask
        if mask in MASK_SQUARE_LOCKED:
            self._fit_square_image(layer)
        self._update_mask_control_state(layer)
        self._sync_image_num_vars(layer)
        self._refresh_image_field_limits(layer)
        self._request_preview()

    def _on_image_tint_toggled(self):
        if self._image_syncing:
            return
        layer = self._selected_image_layer()
        if layer is None:
            return
        enabled = bool(self.tint_enabled_var.get())
        if enabled == bool(layer.get("tint_enabled", False)):
            return
        self._record_history()
        layer["tint_enabled"] = enabled
        self._request_preview()

    def _pick_image_tint_color(self):
        layer = self._selected_image_layer()
        if layer is None:
            return
        current = normalize_hex_color(layer.get("tint_color", "#FFFFFF"), "#FFFFFF")
        chosen = colorchooser.askcolor(
            color=current, parent=self.root, title="Choose image tint colour"
        )
        if chosen and chosen[1]:
            self._record_history()
            value = str(chosen[1]).upper()
            layer["tint_color"] = value
            if self.tint_color_btn is not None:
                self.tint_color_btn.configure(bg=value, activebackground=value)
            self._request_preview()

    def _load_shadow_vars(self, layer):
        if layer is None:
            return
        was_syncing = self._shadow_syncing
        self._shadow_syncing = True
        try:
            self.shadow_enabled_var.set(bool(layer.get("shadow", False)))
            self.shadow_opacity_var.set(
                str(clamp_int(layer.get("shadow_opacity", 60), 0, 100, 60))
            )
            self.shadow_blur_var.set(
                str(clamp_int(layer.get("shadow_blur", 8), 0, 80, 8))
            )
            self.shadow_spread_var.set(
                str(clamp_int(layer.get("shadow_spread", 0), 0, 80, 0))
            )
            self.shadow_offset_x_var.set(
                str(clamp_int(layer.get("shadow_offset_x", 4), -500, 500, 4))
            )
            self.shadow_offset_y_var.set(
                str(clamp_int(layer.get("shadow_offset_y", 4), -500, 500, 4))
            )
            color = normalize_hex_color(
                layer.get("shadow_color", "#000000"), "#000000"
            )
            for button in (self.shadow_color_btn_text, self.shadow_color_btn_image):
                if button is not None:
                    button.configure(bg=color, activebackground=color)
        finally:
            self._shadow_syncing = was_syncing

    def _on_shadow_enabled_toggled(self):
        if self._shadow_syncing:
            return
        layer = self._selected_layer()
        if layer is None:
            return
        enabled = bool(self.shadow_enabled_var.get())
        if enabled == bool(layer.get("shadow", False)) and not layer.get(
            "shadow_legacy", False
        ):
            return
        self._record_history()
        layer["shadow"] = enabled
        layer["shadow_legacy"] = False
        self._request_preview()

    def _commit_shadow_field(self, key, select=False):
        if self._shadow_syncing:
            return None
        layer = self._selected_layer()
        if layer is None:
            return None
        limits = {
            "shadow_opacity": (0, 100, 60),
            "shadow_blur": (0, 80, 8),
            "shadow_spread": (0, 80, 0),
            "shadow_offset_x": (-500, 500, 4),
            "shadow_offset_y": (-500, 500, 4),
        }
        low, high, default = limits[key]
        var = {
            "shadow_opacity": self.shadow_opacity_var,
            "shadow_blur": self.shadow_blur_var,
            "shadow_spread": self.shadow_spread_var,
            "shadow_offset_x": self.shadow_offset_x_var,
            "shadow_offset_y": self.shadow_offset_y_var,
        }[key]
        raw = var.get().strip()
        try:
            value = int(round(float(raw)))
        except (TypeError, ValueError):
            value = int(layer.get(key, default) or default)
        value = max(low, min(high, value))
        changed = value != layer.get(key)
        if changed or raw != str(value) or layer.get("shadow_legacy", False):
            self._record_history()
            layer[key] = value
            layer["shadow_legacy"] = False
            self._request_preview()
        self._shadow_syncing = True
        try:
            var.set(str(value))
        finally:
            self._shadow_syncing = False
        if select:
            self.root.focus_set()
            return "break"
        return None

    def _pick_shadow_color(self):
        layer = self._selected_layer()
        if layer is None:
            return
        current = normalize_hex_color(
            layer.get("shadow_color", "#000000"), "#000000"
        )
        chosen = colorchooser.askcolor(
            color=current, parent=self.root, title="Choose shadow colour"
        )
        if chosen and chosen[1]:
            self._record_history()
            value = str(chosen[1]).upper()
            layer["shadow_color"] = value
            layer["shadow_legacy"] = False
            for button in (self.shadow_color_btn_text, self.shadow_color_btn_image):
                if button is not None:
                    button.configure(bg=value, activebackground=value)
            self._request_preview()

    def _transition_target_token(self):
        if self.active in self.stack_order:
            return self.active
        return None

    def _get_transition_value(self, token, key, default=None):
        if token in {"badge", "bar"}:
            return self.state.get(f"{token}_{key}", default)
        layer = self._find_layer(token)
        if layer is None:
            return default
        return layer.get(key, default)

    def _set_transition_value(self, token, key, value):
        if token in {"badge", "bar"}:
            self.state[f"{token}_{key}"] = value
        else:
            layer = self._find_layer(token)
            if layer is not None:
                layer[key] = value

    def _transition_settings_for_token(self, token):
        if token is None:
            return transition_settings_from({}, "")
        if token in {"badge", "bar"}:
            return transition_settings_from(self.state, f"{token}_")
        layer = self._find_layer(token)
        return transition_settings_from(layer or {}, "")

    def _set_transition_controls_state(self, enabled):
        for widget, active_state in self._transition_controls:
            try:
                widget.configure(state=active_state if enabled else "disabled")
            except tk.TclError:
                pass
        if self.play_preview_btn is not None:
            can_play = self.mode == "video" and self.media_kind == "video" and self._video_duration() > 0
            try:
                self.play_preview_btn.configure(
                    state="normal" if can_play else "disabled",
                    text="Stop Preview" if self._play_preview_active else "Play Preview",
                )
            except tk.TclError:
                pass

    def _load_transition_vars(self):
        if not hasattr(self, "transition_in_var"):
            return
        token = self._transition_target_token()
        self._transition_syncing = True
        try:
            if token is None:
                self.transition_in_var.set("None (Cut)")
                self.transition_in_duration_var.set("0.4")
                self.transition_in_easing_var.set("Ease Out")
                self.transition_out_var.set("None (Cut)")
                self.transition_out_duration_var.set("0.4")
                self.transition_out_easing_var.set("Ease In")
                self._set_transition_controls_state(False)
                return
            settings = self._transition_settings_for_token(token)
            self.transition_in_var.set(
                TRANSITION_IN_LABEL.get(settings["in_transition"], "None (Cut)")
            )
            self.transition_in_duration_var.set(
                self._format_seconds(settings["in_duration"])
            )
            self.transition_in_easing_var.set(
                TRANSITION_CURVE_LABEL.get(settings["in_easing"], "Ease Out")
            )
            self.transition_out_var.set(
                TRANSITION_OUT_LABEL.get(settings["out_transition"], "None (Cut)")
            )
            self.transition_out_duration_var.set(
                self._format_seconds(settings["out_duration"])
            )
            self.transition_out_easing_var.set(
                TRANSITION_CURVE_LABEL.get(settings["out_easing"], "Ease In")
            )
            self._set_transition_controls_state(True)
        finally:
            self._transition_syncing = False

    def _on_transition_selection_changed(self, key):
        if self._transition_syncing:
            return
        token = self._transition_target_token()
        if token is None:
            return
        if key == "in_transition":
            value = TRANSITION_IN_VALUE.get(self.transition_in_var.get(), "none")
        elif key == "out_transition":
            value = TRANSITION_OUT_VALUE.get(self.transition_out_var.get(), "none")
        elif key == "in_easing":
            value = TRANSITION_CURVE_VALUE.get(self.transition_in_easing_var.get(), "ease_out")
        else:
            value = TRANSITION_CURVE_VALUE.get(self.transition_out_easing_var.get(), "ease_in")
        if value == self._get_transition_value(token, key, None):
            return
        self._record_history()
        self._set_transition_value(token, key, value)
        if token not in {"badge", "bar"}:
            self._sync_layer_ui()
        self._request_preview()

    def _commit_transition_duration(self, key, select=False):
        if self._transition_syncing:
            return None
        token = self._transition_target_token()
        if token is None:
            return None
        var = (
            self.transition_in_duration_var
            if key == "in_duration"
            else self.transition_out_duration_var
        )
        raw = var.get().strip()
        try:
            value = float(raw)
        except ValueError:
            value = float(self._get_transition_value(token, key, 0.4) or 0.4)
        value = round(max(0.1, min(3.0, value)), 2)
        changed = abs(value - float(self._get_transition_value(token, key, 0.4) or 0.4)) > 1e-6
        if changed or raw != self._format_seconds(value):
            self._record_history()
            self._set_transition_value(token, key, value)
            if token not in {"badge", "bar"}:
                self._sync_layer_ui()
            self._request_preview()
        self._transition_syncing = True
        try:
            var.set(self._format_seconds(value))
        finally:
            self._transition_syncing = False
        if select:
            self.root.focus_set()
            return "break"
        return None

    def _layer_effect_rect(self, token, state=None, fmt=None, layer=None):
        state = state if state is not None else self.state
        fmt = fmt if fmt is not None else self.current_fmt
        if token == "badge":
            return (
                float(state["badge_x"]),
                float(state["badge_y"]),
                float(state["badge_x"] + state["badge_w"]),
                float(state["badge_y"] + state["badge_h"]),
            )
        if token == "bar":
            canvas_w, _canvas_h = CANVAS[fmt]
            return (
                0.0,
                float(state["bar_y"]),
                float(canvas_w),
                float(state["bar_y"] + state["bar_h"]),
            )
        if layer is None:
            layer = self._find_layer(token)
        if layer is None:
            return (0.0, 0.0, 1.0, 1.0)
        corners = self._layer_world_corners(layer)
        xs = [point[0] for point in corners.values()]
        ys = [point[1] for point in corners.values()]
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        if bool(layer.get("shadow", False)):
            margin = (
                float(_clamp_float(layer.get("shadow_blur", 0), 0, 80, 0))
                + float(_clamp_float(layer.get("shadow_spread", 0), 0, 80, 0))
                + max(
                    abs(float(_clamp_float(layer.get("shadow_offset_x", 0), -500, 500, 0))),
                    abs(float(_clamp_float(layer.get("shadow_offset_y", 0), -500, 500, 0))),
                )
                + 2.0
            )
            x0 -= margin
            y0 -= margin
            x1 += margin
            y1 += margin
        return (x0, y0, x1, y1)

    def _current_preview_time(self):
        if self._preview_time_override is not None:
            return self._preview_time_override
        if (
            self.media_kind == "video"
            and self.video_timestamps
            and self.selected_frame is not None
            and 0 <= self.selected_frame < len(self.video_timestamps)
        ):
            return float(self.video_timestamps[self.selected_frame])
        return 0.0

    def play_transition_preview(self):
        if self._play_preview_active:
            self._stop_transition_preview()
            return
        if self.mode != "video" or self.media_kind != "video" or self._video_duration() <= 0:
            self._set_status("Open a video in Video Overlay Mode to play transition preview", "normal")
            return
        duration = self._video_duration()
        token = self._transition_target_token()
        if token is None:
            for layer in self.layers:
                if layer.get("in_transition", "none") != "none" or layer.get("out_transition", "none") != "none":
                    token = layer["id"]
                    break
            if token is None and self.layers:
                token = self.layers[0]["id"]
            if token is None and self.stack_order:
                token = self.stack_order[0]
        if token in {"badge", "bar"} or token is None:
            start, end = 0.0, duration
        else:
            layer = self._find_layer(token)
            start, end = self._layer_time_range(layer) if layer else (0.0, duration)
        if end - start < 0.05:
            start, end = 0.0, duration
        self._play_preview_active = True
        self._play_preview_t0 = start
        self._play_preview_t1 = end
        self._play_preview_clock = time.monotonic()
        self._preview_time_override = start
        self._set_transition_controls_state(True)
        self._set_status("Playing transition preview", "normal")
        self._refresh_preview()
        self._play_preview_after = self.root.after(30, self._play_preview_tick)

    def _play_preview_tick(self):
        self._play_preview_after = None
        if not self._play_preview_active or self.closed:
            return
        elapsed = time.monotonic() - self._play_preview_clock
        t = self._play_preview_t0 + elapsed
        if t >= self._play_preview_t1:
            self._stop_transition_preview()
            return
        self._preview_time_override = t
        self._refresh_preview()
        self._play_preview_after = self.root.after(30, self._play_preview_tick)

    def _stop_transition_preview(self, refresh=True):
        if self._play_preview_after is not None:
            try:
                self.root.after_cancel(self._play_preview_after)
            except tk.TclError:
                pass
            self._play_preview_after = None
        was_active = self._play_preview_active
        self._play_preview_active = False
        self._preview_time_override = None
        if self.play_preview_btn is not None:
            try:
                self.play_preview_btn.configure(text="Play Preview")
            except tk.TclError:
                pass
        if was_active and refresh and not self.closed:
            self._request_preview(delay=0)

    def _load_timing_vars(self, layer):
        if layer is None:
            return
        was_syncing = self._timing_syncing
        self._timing_syncing = True
        try:
            full = bool(layer.get("full_video", True))
            duration = self._video_duration()
            start = _clamp_float(layer.get("start_time", 0), 0, 36000, 0)
            end = _clamp_float(layer.get("end_time", 10), 0, 36000, 10)
            if full and duration > 0:
                start, end = 0.0, duration
            if end <= start:
                end = start + 0.1
            self.timing_full_var.set(full)
            self.timing_start_var.set(self._format_seconds(start))
            self.timing_end_var.set(self._format_seconds(end))
            self.timing_fade_in_var.set(
                self._format_seconds(
                    _clamp_float(layer.get("fade_in", 0), 0, 60, 0)
                )
            )
            self.timing_fade_out_var.set(
                self._format_seconds(
                    _clamp_float(layer.get("fade_out", 0), 0, 60, 0)
                )
            )
            for widget in self.timing_entry_widgets:
                try:
                    widget.configure(state="disabled" if full else "normal")
                except tk.TclError:
                    pass
        finally:
            self._timing_syncing = was_syncing

    def _format_seconds(self, value):
        text = f"{_clamp_float(value, 0, 36000, 0):.2f}".rstrip("0").rstrip(".")
        return text or "0"

    def _on_timing_full_changed(self):
        if self._timing_syncing:
            return
        layer = self._selected_layer()
        if layer is None:
            return
        full = bool(self.timing_full_var.get())
        self._record_history()
        layer["full_video"] = full
        duration = self._video_duration()
        if full:
            layer["start_time"] = 0.0
            if duration > 0:
                layer["end_time"] = duration
        else:
            if duration > 0 and (
                float(layer.get("end_time", 0) or 0) <= float(layer.get("start_time", 0) or 0)
                or float(layer.get("end_time", 0) or 0) > duration
            ):
                layer["end_time"] = duration
        self._load_timing_vars(layer)
        self._schedule_timeline()

    def _commit_timing_entry(self, key, select=False):
        if self._timing_syncing:
            return None
        layer = self._selected_layer()
        if layer is None:
            return None
        var = {
            "start_time": self.timing_start_var,
            "end_time": self.timing_end_var,
            "fade_in": self.timing_fade_in_var,
            "fade_out": self.timing_fade_out_var,
        }[key]
        raw = var.get().strip()
        try:
            value = float(raw)
        except ValueError:
            value = float(layer.get(key, 0) or 0)
        if key in {"start_time", "end_time"}:
            duration = self._video_duration()
            upper = duration if duration > 0 else 36000.0
            value = max(0.0, min(upper, value))
            if key == "start_time":
                end_value = float(layer.get("end_time", upper if upper > 0 else 10) or 0)
                if not layer.get("full_video", True):
                    value = min(value, max(0.0, end_value - 0.05))
            else:
                start_value = float(layer.get("start_time", 0) or 0)
                if not layer.get("full_video", True):
                    value = max(value, start_value + 0.05)
        else:
            value = max(0.0, min(60.0, value))
        value = round(value, 3)
        changed = abs(value - float(layer.get(key, 0) or 0)) > 1e-6
        if changed:
            self._record_history()
            layer[key] = value
        self._load_timing_vars(layer)
        self._schedule_timeline()
        if select:
            self.root.focus_set()
            return "break"
        return None

    def add_text_layer(self):
        self._record_history()
        layer = self._new_text_layer()
        self.layers.append(layer)
        self.stack_order.append(layer["id"])
        self.drag_mode = None
        self.drag_layer_id = None
        self._set_active(layer["id"])
        self._request_preview()
        self._set_status(
            "Added text layer — drag it on the preview or edit it in the left panel",
            "ok",
        )

    def add_image_layer(self, path=None):
        if path is None:
            path = self._ask_open_file(
                "Add Image Layer",
                purpose="image",
                filetypes=[
                    (
                        "Image files",
                        "*.png *.PNG *.jpg *.JPG *.jpeg *.JPEG *.webp *.WEBP *.bmp *.BMP *.tif *.TIF *.tiff *.TIFF",
                    ),
                    ("All files", "*.*"),
                ],
            )
            if not path:
                self._set_status("Add image layer cancelled", "normal")
                return
        if not path or not os.path.isfile(path):
            self._show_error("Image not found", f"Could not find: {path}")
            return
        source = load_layer_source(path)
        if source is None:
            self._show_error(
                "Cannot add image layer",
                f"Could not read image: {path}",
            )
            return
        self._record_history()
        source_w, source_h = source.size
        layer = self._new_image_layer(path, source_w, source_h)
        self.layers.append(layer)
        self.stack_order.append(layer["id"])
        self.drag_mode = None
        self.drag_layer_id = None
        self._set_active(layer["id"])
        self._request_preview()
        self._set_status(
            "Added image layer — drag it, resize from corners, or set opacity/crop/mask in the left panel",
            "ok",
        )

    def delete_selected_layer(self):
        token = self.active if self.active in self.stack_order else None
        if token is None:
            self._set_status(
                "Select an overlay layer to delete", "normal"
            )
            return
        self._record_history()
        index = self.stack_order.index(token)
        self.stack_order.pop(index)
        if token in {"badge", "bar"}:
            self.state[f"{token}_enabled"] = False
            label = "Top Badge" if token == "badge" else "Bottom Bar"
        else:
            layer = self._find_layer(token)
            if layer is not None and layer in self.layers:
                self.layers.remove(layer)
            job = self._background_jobs.pop(token, None)
            if job is not None:
                cancel_event = job.get("cancel_event")
                if cancel_event is not None:
                    cancel_event.set()
            candidate = self._background_candidates.pop(token, None)
            self._background_preview_modes.pop(token, None)
            if isinstance(candidate, dict):
                candidate_path = candidate.get("path", "")
                applied_path = (
                    str(layer.get("processed_path", "") or "")
                    if layer is not None
                    else ""
                )
                if (
                    candidate_path
                    and os.path.abspath(candidate_path)
                    != os.path.abspath(applied_path or "")
                    and os.path.isfile(candidate_path)
                ):
                    try:
                        os.remove(candidate_path)
                    except OSError:
                        pass
            label = "Custom layer"
        next_token = None
        if self.stack_order:
            next_token = self.stack_order[min(index, len(self.stack_order) - 1)]
        self.drag_mode = None
        self.drag_layer_id = None
        self._set_active(next_token)
        self._request_preview()
        self._set_status(
            f"Deleted {label} — re-add quick presets from the LAYERS buttons if needed",
            "normal",
        )

    def restore_quick_layer(self, token):
        if token not in {"badge", "bar"}:
            return
        if token in self.stack_order:
            self._set_active(token)
            self._request_preview()
            return
        self._record_history()
        self.state[f"{token}_enabled"] = True
        self.stack_order.append(token)
        self._set_active(token)
        self._request_preview()
        label = "Top Badge" if token == "badge" else "Bottom Bar"
        self._set_status(f"Restored {label} preset as the top layer", "ok")

    def bring_layer_forward(self):
        token = self.active if self.active in self.stack_order else None
        if token is None:
            return
        index = self.stack_order.index(token)
        if index >= len(self.stack_order) - 1:
            self._set_status("Selected layer is already on top", "normal")
            return
        self._record_history()
        self.stack_order[index], self.stack_order[index + 1] = (
            self.stack_order[index + 1],
            self.stack_order[index],
        )
        self._normalize_stack_order()
        self._sync_layer_ui()
        self._request_preview()
        self._set_status("Brought layer forward", "normal")

    def send_layer_backward(self):
        token = self.active if self.active in self.stack_order else None
        if token is None:
            return
        index = self.stack_order.index(token)
        if index <= 0:
            self._set_status("Selected layer is already at the bottom", "normal")
            return
        self._record_history()
        self.stack_order[index], self.stack_order[index - 1] = (
            self.stack_order[index - 1],
            self.stack_order[index],
        )
        self._normalize_stack_order()
        self._sync_layer_ui()
        self._request_preview()
        self._set_status("Sent layer backward", "normal")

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

    def _sanitize_rotation(self, value, default=0):
        return normalize_signed_rotation(value, default)

    def _sanitize_layer_id(self, raw_value, prefix, seen_ids):
        layer_id = str(raw_value or "").strip()
        if not layer_id or layer_id in {"badge", "bar"} or layer_id in seen_ids:
            layer_id = f"{prefix}-{uuid.uuid4().hex[:10]}"
        seen_ids.add(layer_id)
        return layer_id

    def _sanitize_layer_timing(self, item, layer):
        full_video = coerce_bool(item.get("full_video", True))
        start = _clamp_float(item.get("start_time", 0), 0, 36000, 0)
        end = _clamp_float(item.get("end_time", 10), 0, 36000, 10)
        if end <= start:
            end = min(36000.0, start + 0.1)
        layer.update(
            {
                "full_video": full_video,
                "start_time": round(start, 3),
                "end_time": round(end, 3),
                "fade_in": round(_clamp_float(item.get("fade_in", 0), 0, 60, 0), 3),
                "fade_out": round(
                    _clamp_float(item.get("fade_out", 0), 0, 60, 0), 3
                ),
            }
        )
        return layer

    def save_template(self):
        self._on_layer_text_changed()
        target = self._ask_save_file(
            "Save TitleGUI Template",
            purpose="template",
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
            "version": 4,
            "format": self.current_fmt,
            "state": dict(self.state),
            "text_layers": [
                dict(layer)
                for layer in self.layers
                if layer.get("kind") != "image"
            ],
            "image_layers": [
                dict(layer) for layer in self.layers if layer.get("kind") == "image"
            ],
            "layer_order": list(self.stack_order),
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

    def load_template(self, path=None):
        if path is None:
            path = self._ask_open_file(
                "Load TitleGUI Template",
                purpose="template",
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
            seen_ids = set()
            new_text_layers = self._sanitize_template_layers(
                payload.get("text_layers", []), seen_ids
            )
            new_image_layers = self._sanitize_template_image_layers(
                payload.get("image_layers", []),
                seen_ids,
                payload.get("version", 1),
            )
        except Exception as exc:
            self._show_error("Invalid template", str(exc))
            return
        by_id = {
            layer["id"]: layer for layer in new_text_layers + new_image_layers
        }
        stack = []
        seen_tokens = set()
        raw_order = payload.get("layer_order")
        if isinstance(raw_order, list):
            for raw_id in raw_order:
                token = str(raw_id)
                if token in {"badge", "bar"}:
                    if new_state.get(f"{token}_enabled", True) and token not in seen_tokens:
                        stack.append(token)
                        seen_tokens.add(token)
                elif token in by_id and token not in seen_tokens:
                    stack.append(token)
                    seen_tokens.add(token)
        missing_quick = [
            token
            for token in ("badge", "bar")
            if new_state.get(f"{token}_enabled", True) and token not in seen_tokens
        ]
        stack = missing_quick + stack
        for layer in new_text_layers + new_image_layers:
            if layer["id"] not in seen_tokens:
                stack.append(layer["id"])
                seen_tokens.add(layer["id"])
        ordered_layers = [
            by_id[token] for token in stack if token in by_id
        ]
        self._record_history()
        self.state.clear()
        self.state.update(new_state)
        self.layers = ordered_layers
        self.stack_order = stack
        self.drag_mode = None
        self.drag_layer_id = None
        self.snap_guides = set()
        self.active = stack[-1] if stack else None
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
        missing = sum(
            1
            for layer in new_image_layers
            if layer.get("path") and not os.path.isfile(layer["path"])
        )
        if missing:
            suffix += f" · {missing} image file(s) missing"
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
        limit = max(10000, canvas_w, canvas_h)
        state["badge_x"] = clamp_int(
            state["badge_x"], -limit, limit, state["badge_x"]
        )
        state["badge_y"] = clamp_int(
            state["badge_y"], -limit, limit, state["badge_y"]
        )
        state["bar_h"] = clamp_int(state["bar_h"], 40, canvas_h, state["bar_h"])
        state["bar_y"] = clamp_int(state["bar_y"], -limit, limit, state["bar_y"])
        state["badge_enabled"] = coerce_bool(
            raw.get("badge_enabled", True)
        )
        state["bar_enabled"] = coerce_bool(raw.get("bar_enabled", True))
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
        for token in ("badge", "bar"):
            settings = sanitize_transition_settings(raw, f"{token}_")
            for key, value in settings.items():
                state[f"{token}_{key}"] = value
        return state

    def _sanitize_template_layers(self, raw, seen_ids=None):
        if raw is None:
            return []
        if not isinstance(raw, list):
            raise ValueError("Template text_layers must be a list.")
        if seen_ids is None:
            seen_ids = set()
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        default_family = default_font_family()
        layers = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            layer_id = self._sanitize_layer_id(item.get("id"), "txt", seen_ids)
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
            limit = max(10000, canvas_w, canvas_h)
            x = clamp_int(
                item.get("x", (canvas_w - width) // 2),
                -limit,
                limit,
                (canvas_w - width) // 2,
            )
            y = clamp_int(
                item.get("y", (canvas_h - height) // 2),
                -limit,
                limit,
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
            layer = {
                "kind": "text",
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
                "shadow_color": normalize_hex_color(
                    item.get("shadow_color", "#000000"), "#000000"
                ),
                "shadow_opacity": clamp_int(
                    item.get("shadow_opacity", 82), 0, 100, 82
                ),
                "shadow_offset_x": clamp_int(
                    item.get("shadow_offset_x", 4), -500, 500, 4
                ),
                "shadow_offset_y": clamp_int(
                    item.get("shadow_offset_y", 4), -500, 500, 4
                ),
                "shadow_blur": clamp_int(
                    item.get("shadow_blur", 2), 0, 80, 2
                ),
                "shadow_spread": clamp_int(
                    item.get("shadow_spread", 0), 0, 80, 0
                ),
                "shadow_legacy": (
                    coerce_bool(item.get("shadow_legacy", False))
                    or (
                        "shadow" in item
                        and not any(
                            key in item
                            for key in (
                                "shadow_color",
                                "shadow_opacity",
                                "shadow_offset_x",
                                "shadow_offset_y",
                                "shadow_blur",
                                "shadow_spread",
                            )
                        )
                    )
                ),
                "outline": coerce_bool(item.get("outline", False)),
                "bg_enabled": coerce_bool(item.get("bg_enabled", False)),
                "bg_color": normalize_hex_color(
                    item.get("bg_color", "#000000"), "#000000"
                ),
                "bg_opacity": clamp_int(item.get("bg_opacity", 70), 0, 100, 70),
                "rotation": self._sanitize_rotation(item.get("rotation", 0)),
                "align": align,
                "curve": clamp_int(item.get("curve", 0), -360, 360, 0),
                "curve_radius": clamp_int(
                    item.get("curve_radius", 360), 40, 2000, 360
                ),
            }
            layer = self._sanitize_layer_timing(item, layer)
            layer.update(
                sanitize_transition_settings(
                    item,
                    "",
                    item.get("fade_in", 0),
                    item.get("fade_out", 0),
                )
            )
            layers.append(layer)
        return layers

    def _sanitize_template_image_layers(self, raw, seen_ids=None, template_version=1):
        if raw is None:
            return []
        if not isinstance(raw, list):
            raise ValueError("Template image_layers must be a list.")
        if seen_ids is None:
            seen_ids = set()
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        layers = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            path_value = item.get("path", "")
            if not isinstance(path_value, str) or not path_value.strip():
                continue
            path_value = os.path.abspath(path_value.strip())
            layer_id = self._sanitize_layer_id(item.get("id"), "img", seen_ids)
            try:
                source_w = int(round(float(item.get("source_w", 0) or 0)))
            except (TypeError, ValueError, OverflowError):
                source_w = 0
            try:
                source_h = int(round(float(item.get("source_h", 0) or 0)))
            except (TypeError, ValueError, OverflowError):
                source_h = 0
            if source_w <= 0 or source_w > 20000:
                source_w = 0
            if source_h <= 0 or source_h > 20000:
                source_h = 0
            if source_w <= 0 or source_h <= 0:
                if os.path.isfile(path_value):
                    try:
                        source_w, source_h = probe_image(path_value)
                    except Exception:
                        pass
            default_w = max(24, int(canvas_w * 0.34))
            default_h = max(24, int(canvas_h * 0.34))
            if source_w > 0 and source_h > 0:
                scale = min(default_w / source_w, default_h / source_h)
                default_w = max(24, int(round(source_w * scale)))
                default_h = max(24, int(round(source_h * scale)))
            else:
                source_w, source_h = default_w, default_h
            width = clamp_int(item.get("w", default_w), 24, canvas_w, default_w)
            height = clamp_int(item.get("h", default_h), 24, canvas_h, default_h)
            limit = max(10000, canvas_w, canvas_h)
            x = clamp_int(
                item.get("x", (canvas_w - width) // 2),
                -limit,
                limit,
                (canvas_w - width) // 2,
            )
            y = clamp_int(
                item.get("y", (canvas_h - height) // 2),
                -limit,
                limit,
                (canvas_h - height) // 2,
            )
            try:
                version_number = float(template_version)
            except (TypeError, ValueError):
                version_number = 1.0
            raw_mask = str(item.get("mask", "none")).strip().lower()
            mask = normalize_mask_name(raw_mask)
            if raw_mask == "circle" and version_number < 4:
                mask = "ellipse"
            corner_radius = clamp_int(
                item.get("corner_radius", 18), 0, 50, 18
            )
            shadow_enabled = coerce_bool(item.get("shadow", False))
            aspect_locked = coerce_bool(item.get("aspect_locked", True))
            if mask in MASK_SQUARE_LOCKED:
                aspect_locked = True
            layer = {
                "kind": "image",
                "id": layer_id,
                "path": path_value,
                "source_w": source_w,
                "source_h": source_h,
                "x": x,
                "y": y,
                "w": width,
                "h": height,
                "opacity": clamp_int(item.get("opacity", 100), 0, 100, 100),
                "rotation": self._sanitize_rotation(item.get("rotation", 0)),
                "crop_top": clamp_int(item.get("crop_top", 0), 0, 90, 0),
                "crop_bottom": clamp_int(item.get("crop_bottom", 0), 0, 90, 0),
                "crop_left": clamp_int(item.get("crop_left", 0), 0, 90, 0),
                "crop_right": clamp_int(item.get("crop_right", 0), 0, 90, 0),
                "mask": mask,
                "corner_radius": corner_radius,
                "tint_enabled": coerce_bool(item.get("tint_enabled", False)),
                "tint_color": normalize_hex_color(
                    item.get("tint_color", "#FFFFFF"), "#FFFFFF"
                ),
                "shadow": shadow_enabled,
                "shadow_color": normalize_hex_color(
                    item.get("shadow_color", "#000000"), "#000000"
                ),
                "shadow_opacity": clamp_int(
                    item.get("shadow_opacity", 65), 0, 100, 65
                ),
                "shadow_offset_x": clamp_int(
                    item.get("shadow_offset_x", 6), -500, 500, 6
                ),
                "shadow_offset_y": clamp_int(
                    item.get("shadow_offset_y", 6), -500, 500, 6
                ),
                "shadow_blur": clamp_int(
                    item.get("shadow_blur", 8), 0, 80, 8
                ),
                "shadow_spread": clamp_int(
                    item.get("shadow_spread", 0), 0, 80, 0
                ),
                "shadow_legacy": False,
                "aspect_locked": aspect_locked,
                "processed_path": str(item.get("processed_path", "") or ""),
            }
            left, top, right, bottom = _layer_crop_values(layer)
            layer["crop_left"] = int(round(left))
            layer["crop_right"] = int(round(right))
            layer["crop_top"] = int(round(top))
            layer["crop_bottom"] = int(round(bottom))
            if layer["crop_left"] + layer["crop_right"] > 90:
                layer["crop_right"] = max(0, 90 - layer["crop_left"])
            if layer["crop_top"] + layer["crop_bottom"] > 90:
                layer["crop_bottom"] = max(0, 90 - layer["crop_top"])
            layer = self._sanitize_layer_timing(item, layer)
            layer.update(
                sanitize_transition_settings(
                    item,
                    "",
                    item.get("fade_in", 0),
                    item.get("fade_out", 0),
                )
            )
            layers.append(layer)
        return layers

    def _update_slide_scale(self):
        if self.slide_scale is None:
            return
        canvas_h = CANVAS[self.current_fmt][1]
        max_y = max(0, canvas_h - self.state["bar_h"])
        self._syncing = True
        try:
            self.slide_scale.configure(
                from_=-max(1, canvas_h), to=max(1, canvas_h)
            )
            self.slide_var.set(
                float(max(-canvas_h, min(canvas_h, self.state["bar_y"])))
            )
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
        self._record_history("quick-num:bar_y")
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
            self._record_history()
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
            self._record_history()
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
        self._record_history()
        self.state["badge_font"] = best
        self._sync_vars_for({"badge_font"})
        self._request_preview()
        self._set_status(f"Badge text fitted to size {best}", "ok")

    def _apply_layout_defaults(self):
        self.state.update(DEFAULTS[self.current_fmt])

    def reset_layout(self):
        self._record_history()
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
        self._clear_history()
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

    def _setup_drag_drop(self):
        self.dnd_enabled = False
        if TkinterDnD is None or self.preview_canvas is None:
            return
        try:
            if not getattr(self.root, "_titlegui_dnd_ready", False):
                TkinterDnD.require(self.root)
                self.root._titlegui_dnd_ready = True
            self.preview_canvas.drop_target_register(DND_FILES)
            self.preview_canvas.dnd_bind("<<DropEnter>>", self._on_drop_enter)
            self.preview_canvas.dnd_bind("<<DropPosition>>", self._on_drop_position)
            self.preview_canvas.dnd_bind("<<DropLeave>>", self._on_drop_leave)
            self.preview_canvas.dnd_bind("<<Drop>>", self._on_drop_files)
            self.dnd_enabled = True
        except Exception:
            self.dnd_enabled = False

    def _parse_drop_paths(self, data):
        if isinstance(data, (list, tuple)):
            return [str(item) for item in data]
        text = str(data or "")
        if not text:
            return []
        try:
            return [str(item) for item in self.root.tk.splitlist(text)]
        except Exception:
            return [text]

    def _on_drop_enter(self, _event=None):
        self._set_status("Drop image or video to load it", "normal")
        return DND_COPY

    def _on_drop_position(self, _event=None):
        return DND_COPY

    def _on_drop_leave(self, _event=None):
        if self.status_left.cget("text") == "Drop image or video to load it":
            self._set_status("Ready", "normal")
        return DND_COPY

    def _on_drop_files(self, event):
        paths = self._parse_drop_paths(getattr(event, "data", ""))
        for path in paths:
            if os.path.isfile(path) and Path(path).suffix.lower() in SUPPORTED_MEDIA_SUFFIXES:
                self.open_path(path)
                return DND_COPY
        self._set_status(
            "Drop a PNG, JPG, WebP, MP4, MKV or MOV file to load it", "error"
        )
        return DND_COPY

    def _on_safe_zone_toggle(self):
        enabled = bool(self.safe_zone_var.get())
        if enabled and self.current_fmt != "portrait":
            self._set_status(
                "Shorts safe zones overlay applies to 9:16 portrait format", "normal"
            )
        else:
            self._set_status(
                "Shorts safe zones overlay on" if enabled else "Shorts safe zones overlay off",
                "normal",
            )
        self._refresh_preview()

    def _set_mode(self, mode, announce=True):
        if mode not in {"card", "video"}:
            return
        changed = self.mode != mode
        if changed:
            self._stop_transition_preview(refresh=False)
        self.mode = mode
        if self.mode_card_btn is not None and self.mode_video_btn is not None:
            self.mode_card_btn.configure(
                style="ModeActive.TButton" if mode == "card" else "Mode.TButton"
            )
            self.mode_video_btn.configure(
                style="ModeActive.TButton" if mode == "video" else "Mode.TButton"
            )
        if self.export_btn is not None:
            if mode == "video":
                self.export_btn.configure(text="Export Video…", command=self.export_video)
            else:
                self.export_btn.configure(text="Export PNG…", command=self.export_png)
        self._set_video_tools_visible(mode == "video")
        self._update_export_button()
        if self._layer_detail_wrap is not None:
            self._refresh_layer_inspector()
        self._update_timeline_visibility()
        if announce and changed:
            if mode == "video":
                self._set_status(
                    "Video Overlay Mode — set per-layer timing and export a clean composited video",
                    "normal",
                )
            else:
                self._set_status(
                    "Title Card Mode — drag elements and export a PNG cover", "normal"
                )
        if self.base_full is not None:
            self._request_preview()

    def _set_video_tools_visible(self, visible):
        if self._video_tools_outer is None or self._reset_wrap is None:
            return
        self._update_dynamic_sections()

    def _update_export_button(self):
        if self.export_btn is None:
            return
        if self.mode == "video":
            enabled = (
                self.media_kind == "video"
                and bool(self.media_path)
                and not getattr(self, "_video_export_busy", False)
            )
        else:
            enabled = bool(getattr(self, "_export_media_ready", False))
        self.export_btn.configure(state="normal" if enabled else "disabled")

    def _export_current(self):
        if self.mode == "video":
            return self.export_video()
        return self.export_png()

    def _update_timeline_visibility(self):
        if self.timeline_frame is None:
            return
        show = (
            self.mode == "video"
            and self.media_kind == "video"
            and self.video_info is not None
        )
        if show:
            self.timeline_frame.grid()
            self._schedule_timeline()
        else:
            self.timeline_frame.grid_remove()

    def _on_timeline_configure(self, _event=None):
        self._schedule_timeline()

    def _schedule_timeline(self):
        if self.closed or self.timeline_canvas is None:
            return
        if self._timeline_after is not None:
            return
        self._timeline_after = self.root.after(20, self._draw_timeline)

    def _layer_time_range(self, layer):
        duration = self._video_duration()
        if layer.get("full_video", True):
            end = duration if duration > 0 else _clamp_float(
                layer.get("end_time", 10), 0, 36000, 10
            )
            return 0.0, max(0.01, end)
        start = _clamp_float(layer.get("start_time", 0), 0, 36000, 0)
        end = _clamp_float(layer.get("end_time", 10), 0, 36000, 10)
        if duration > 0:
            start = max(0.0, min(duration, start))
            end = max(start + 0.01, min(duration, end))
        if end <= start:
            end = start + 0.1
        return start, end

    def _draw_timeline(self):
        self._timeline_after = None
        if self.closed or self.timeline_canvas is None:
            return
        canvas = self.timeline_canvas
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        canvas.delete("all")
        self._timeline_hits = []
        if width < 40 or height < 20:
            return
        duration = self._video_duration()
        if duration <= 0:
            canvas.create_text(
                width / 2,
                height / 2,
                text="Open a video to build a timing timeline",
                fill=MUTED,
                font=self.f_small,
            )
            return
        left, right = 12.0, max(13.0, width - 12.0)
        axis_y = max(10.0, height - 18.0)

        def x_for(seconds):
            return left + (right - left) * max(0.0, min(duration, seconds)) / duration

        canvas.create_line(left, axis_y, right, axis_y, fill=BORDER, width=1)
        canvas.create_text(
            left, height - 5, text="0:00", anchor="sw", fill=MUTED, font=self.f_tiny
        )
        canvas.create_text(
            (left + right) / 2,
            height - 5,
            text=fmt_timestamp(duration / 2),
            anchor="s",
            fill=MUTED,
            font=self.f_tiny,
        )
        canvas.create_text(
            right,
            height - 5,
            text=fmt_timestamp(duration),
            anchor="se",
            fill=MUTED,
            font=self.f_tiny,
        )
        tokens = list(reversed(self.stack_order))
        if not tokens:
            canvas.create_text(
                width / 2,
                max(8, (axis_y - 4) / 2),
                text="Add text or image layers to see their timing bars",
                fill=MUTED,
                font=self.f_small,
            )
            return
        top = 6.0
        available = max(8.0, axis_y - top - 6.0)
        row_height = available / len(tokens)
        bar_height = max(3.0, min(10.0, row_height - 2.0))
        for display_index, token in enumerate(tokens):
            if token in {"badge", "bar"}:
                start, end = 0.0, max(0.01, duration)
            else:
                layer = self._find_layer(token)
                if layer is None:
                    continue
                start, end = self._layer_time_range(layer)
            top_y = top + display_index * row_height + (row_height - bar_height) / 2.0
            x0, x1 = x_for(start), x_for(end)
            if x1 - x0 < 2.0:
                x1 = x0 + 2.0
            color = TIMELINE_COLORS[display_index % len(TIMELINE_COLORS)]
            outline = "#FFFFFF" if token == self.active else ""
            canvas.create_rectangle(
                x0,
                top_y,
                x1,
                top_y + bar_height,
                fill=color,
                outline=outline,
                width=1,
            )
            self._timeline_hits.append(
                (x0 - 2, top_y - 2, x1 + 2, top_y + bar_height + 2, token)
            )

    def _on_timeline_click(self, event):
        for x0, y0, x1, y1, layer_id in self._timeline_hits:
            if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                self._set_active(layer_id)
                self._refresh_preview()
                return
            if y0 <= event.y <= y1:
                if x0 <= event.x <= x1:
                    self._set_active(layer_id)
                    self._refresh_preview()
                    return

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
        self._export_media_ready = bool(enabled)
        self._update_export_button()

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
        if (
            self.mode == "video"
            and self.media_kind == "video"
            and self._video_duration() > 0
        ):
            rendered = self._render_video_preview_with_transitions(pw, ph)
        else:
            preview_state = (
                video_overlay_quick_state(self.state)
                if self.mode == "video"
                else self.state
            )
            rendered = render_title(
                self.preview_base,
                preview_state,
                self.current_fmt,
                self.preview_scale,
                layers=self._render_layers_for_preview(),
                order=self.stack_order,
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
        self._draw_safe_zones(canvas, ox, oy, pw, ph)
        layer = self._selected_layer()
        if layer is not None:
            self._draw_rotated_selection(canvas, layer)
        elif self.active == "badge" and self._quick_enabled("badge"):
            state = self.state
            badge_layer = {
                "x": state["badge_x"],
                "y": state["badge_y"],
                "w": state["badge_w"],
                "h": state["badge_h"],
                "rotation": 0,
            }
            self._draw_rotated_selection(canvas, badge_layer)
        elif self.active == "bar" and self._quick_enabled("bar"):
            scale = self.preview_scale
            state = self.state
            bar_y0 = oy + state["bar_y"] * scale
            bar_y1 = oy + (state["bar_y"] + state["bar_h"]) * scale
            canvas.create_rectangle(
                ox + 1,
                bar_y0,
                ox + pw - 1,
                min(oy + ph - 1, bar_y1),
                outline=ACCENT,
                width=2,
                dash=(6, 4),
            )
        self._draw_snap_guides(canvas, ox, oy, pw, ph)

    def _rotated_square_points(self, center_x, center_y, half, angle):
        points = []
        for lx, ly in (
            (-half, -half),
            (half, -half),
            (half, half),
            (-half, half),
        ):
            rx, ry = self._rotate_vector(lx, ly, angle)
            points.extend((center_x + rx, center_y + ry))
        return points

    def _draw_rotated_selection(self, canvas, layer):
        corners = self._layer_screen_corners(layer)
        ordered = [
            corners["top_left"],
            corners["top_right"],
            corners["bottom_right"],
            corners["bottom_left"],
        ]
        coords = []
        for x, y in ordered:
            coords.extend((x, y))
        coords.extend(ordered[0])
        canvas.create_line(*coords, fill=ACCENT, width=2, dash=(6, 4))
        angle = float(layer.get("rotation", 0) or 0) % 360.0
        handle = 4
        for hx, hy in ordered:
            canvas.create_polygon(
                self._rotated_square_points(hx, hy, handle + 1, angle),
                fill="#061318",
                outline=ACCENT,
                width=1,
            )
            canvas.create_polygon(
                self._rotated_square_points(hx, hy, max(1, handle - 1), angle),
                fill=ACCENT,
                outline="",
            )
        if layer.get("kind") in {"text", "image"}:
            hx, hy, top_x, top_y = self._rotation_handle_screen_point(layer)
            canvas.create_line(top_x, top_y, hx, hy, fill=ACCENT, width=1)
            radius = 8
            canvas.create_oval(
                hx - radius,
                hy - radius,
                hx + radius,
                hy + radius,
                fill="#061318",
                outline=ACCENT,
                width=2,
            )
            canvas.create_arc(
                hx - 5,
                hy - 5,
                hx + 5,
                hy + 5,
                start=35,
                extent=250,
                style="arc",
                outline=ACCENT,
                width=2,
            )

    def _draw_safe_zones(self, canvas, ox, oy, pw, ph):
        if not self.safe_zone_var.get() or self.current_fmt != "portrait":
            return
        x0, y0 = ox, oy
        x1, y1 = ox + pw, oy + ph
        top_h = ph * 0.12
        bottom_h = ph * 0.22
        right_w = pw * 0.16
        canvas.create_rectangle(
            x0,
            y0,
            x1,
            y0 + top_h,
            fill="#f87171",
            stipple="gray25",
            outline="#fca5a5",
            width=1,
            dash=(4, 3),
        )
        canvas.create_rectangle(
            x0,
            y1 - bottom_h,
            x1,
            y1,
            fill="#f59e0b",
            stipple="gray25",
            outline="#fcd34d",
            width=1,
            dash=(4, 3),
        )
        action_top = y0 + ph * 0.50
        canvas.create_rectangle(
            x1 - right_w,
            action_top,
            x1,
            y1 - bottom_h,
            fill="#60a5fa",
            stipple="gray25",
            outline="#93c5fd",
            width=1,
            dash=(4, 3),
        )
        canvas.create_rectangle(
            x0,
            y0 + top_h,
            x1 - right_w,
            y1 - bottom_h,
            outline="#34d399",
            width=1,
            dash=(3, 4),
        )
        canvas.create_text(
            x0 + 8,
            y0 + 6,
            text="SHORTS TOP UI",
            anchor="nw",
            fill="#ffe4e6",
            font=self.f_tiny,
        )
        canvas.create_text(
            x0 + 8,
            y1 - bottom_h + 6,
            text="SHORTS CAPTION / NAV",
            anchor="nw",
            fill="#fff7ed",
            font=self.f_tiny,
        )
        canvas.create_text(
            x1 - right_w + 6,
            action_top + 6,
            text="ACTIONS",
            anchor="nw",
            fill="#eff6ff",
            font=self.f_tiny,
        )

    def _draw_snap_guides(self, canvas, ox, oy, pw, ph):
        if not self.snap_guides:
            return
        if "v" in self.snap_guides:
            cx = ox + pw / 2.0
            canvas.create_line(
                cx, oy, cx, oy + ph, fill=GUIDE_COLOR, width=1, dash=(5, 4)
            )
        if "h" in self.snap_guides:
            cy = oy + ph / 2.0
            canvas.create_line(
                ox, cy, ox + pw, cy, fill=GUIDE_COLOR, width=1, dash=(5, 4)
            )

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

    def _rotate_vector(self, dx, dy, angle_deg):
        radians = math.radians(float(angle_deg) % 360.0)
        cosine, sine = math.cos(radians), math.sin(radians)
        return dx * cosine - dy * sine, dx * sine + dy * cosine

    def _layer_world_corners(self, layer):
        center_x = float(layer.get("x", 0)) + float(layer.get("w", 0)) / 2.0
        center_y = float(layer.get("y", 0)) + float(layer.get("h", 0)) / 2.0
        half_w = float(layer.get("w", 0)) / 2.0
        half_h = float(layer.get("h", 0)) / 2.0
        angle = float(layer.get("rotation", 0) or 0) % 360.0
        corners = {}
        for name, (lx, ly) in (
            ("top_left", (-half_w, -half_h)),
            ("top_right", (half_w, -half_h)),
            ("bottom_left", (-half_w, half_h)),
            ("bottom_right", (half_w, half_h)),
        ):
            rx, ry = self._rotate_vector(lx, ly, angle)
            corners[name] = (center_x + rx, center_y + ry)
        return corners

    def _layer_screen_corners(self, layer):
        ox, oy, _pw, _ph = self.preview_rect
        scale = self.preview_scale
        return {
            name: (ox + wx * scale, oy + wy * scale)
            for name, (wx, wy) in self._layer_world_corners(layer).items()
        }

    def _rotation_handle_screen_point(self, layer):
        corners = self._layer_screen_corners(layer)
        top_x = (corners["top_left"][0] + corners["top_right"][0]) / 2.0
        top_y = (corners["top_left"][1] + corners["top_right"][1]) / 2.0
        direction_x, direction_y = self._rotate_vector(
            0.0, -1.0, float(layer.get("rotation", 0) or 0)
        )
        distance = 28.0
        return (
            top_x + direction_x * distance,
            top_y + direction_y * distance,
            top_x,
            top_y,
        )

    def _hit_rotation_handle(self, layer, sx, sy):
        if layer.get("kind") not in {"text", "image"}:
            return False
        handle_x, handle_y, _top_x, _top_y = self._rotation_handle_screen_point(layer)
        return math.hypot(sx - handle_x, sy - handle_y) <= 12.0

    def _point_in_layer(self, layer, fx, fy):
        center_x = float(layer.get("x", 0)) + float(layer.get("w", 0)) / 2.0
        center_y = float(layer.get("y", 0)) + float(layer.get("h", 0)) / 2.0
        angle = float(layer.get("rotation", 0) or 0) % 360.0
        local_x, local_y = self._rotate_vector(
            fx - center_x, fy - center_y, -angle
        )
        return (
            abs(local_x) <= float(layer.get("w", 0)) / 2.0
            and abs(local_y) <= float(layer.get("h", 0)) / 2.0
        )

    def _hit_stack_token_at(self, fx, fy):
        state = self.state
        for token in reversed(self.stack_order):
            if token == "badge":
                if not self._quick_enabled("badge"):
                    continue
                if (
                    state["badge_x"] <= fx <= state["badge_x"] + state["badge_w"]
                    and state["badge_y"] <= fy <= state["badge_y"] + state["badge_h"]
                ):
                    return token
            elif token == "bar":
                if not self._quick_enabled("bar"):
                    continue
                if state["bar_y"] <= fy <= state["bar_y"] + state["bar_h"]:
                    return token
            else:
                layer = self._find_layer(token)
                if layer is not None and self._point_in_layer(layer, fx, fy):
                    return token
        return None

    def _resize_local_rect(
        self,
        start,
        angle,
        corner,
        fx,
        fy,
        min_w,
        min_h,
        max_w,
        max_h,
        aspect=None,
    ):
        center_x = float(start["x"]) + float(start["w"]) / 2.0
        center_y = float(start["y"]) + float(start["h"]) / 2.0
        local_x, local_y = self._rotate_vector(
            fx - center_x, fy - center_y, -float(angle)
        )
        sign_x = -1.0 if "left" in corner else 1.0
        sign_y = -1.0 if "top" in corner else 1.0
        desired_w = max(min_w, float(start["w"]) / 2.0 + sign_x * local_x)
        desired_h = max(min_h, float(start["h"]) / 2.0 + sign_y * local_y)
        if aspect:
            change_w = abs(desired_w - float(start["w"])) / max(1.0, float(start["w"]))
            change_h = abs(desired_h - float(start["h"])) / max(1.0, float(start["h"]))
            if change_w >= change_h:
                new_w = desired_w
                new_h = new_w / aspect
            else:
                new_h = desired_h
                new_w = new_h * aspect
            if new_w < min_w:
                new_w, new_h = min_w, min_w / aspect
            if new_h < min_h:
                new_h, new_w = min_h, min_h * aspect
            scale = min(
                1.0,
                max_w / new_w if new_w > 0 else 1.0,
                max_h / new_h if new_h > 0 else 1.0,
            )
            new_w *= scale
            new_h *= scale
        else:
            new_w = min(max_w, desired_w)
            new_h = min(max_h, desired_h)
        new_w = max(1, int(round(new_w)))
        new_h = max(1, int(round(new_h)))
        anchor_x = center_x + self._rotate_vector(
            -sign_x * float(start["w"]) / 2.0,
            -sign_y * float(start["h"]) / 2.0,
            angle,
        )[0]
        anchor_y = center_y + self._rotate_vector(
            -sign_x * float(start["w"]) / 2.0,
            -sign_y * float(start["h"]) / 2.0,
            angle,
        )[1]
        offset_x, offset_y = self._rotate_vector(
            -sign_x * new_w / 2.0, -sign_y * new_h / 2.0, angle
        )
        new_center_x = anchor_x - offset_x
        new_center_y = anchor_y - offset_y
        new_x = int(round(new_center_x - new_w / 2.0))
        new_y = int(round(new_center_y - new_h / 2.0))
        return new_x, new_y, new_w, new_h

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
        if self.base_full is None or not self._quick_enabled("badge"):
            return None
        bx0, by0, bx1, by1 = self._badge_screen_geometry()
        return self._hit_rect_corner(sx, sy, bx0, by0, bx1, by1)

    def _hit_layer_corner(self, layer, sx, sy):
        corners = self._layer_screen_corners(layer)
        best = None
        best_dist = 10.5
        for name, (cx, cy) in corners.items():
            dist = max(abs(sx - cx), abs(sy - cy))
            if dist <= best_dist:
                best_dist = dist
                best = name
        return best

    def _hit_custom_layer(self, fx, fy):
        for token in reversed(self.stack_order):
            if token in {"badge", "bar"}:
                continue
            layer = self._find_layer(token)
            if layer is not None and self._point_in_layer(layer, fx, fy):
                return layer
        return None

    def _set_cursor(self, name):
        mapped = {
            "top_left": "top_left_corner",
            "top_right": "top_right_corner",
            "bottom_left": "bottom_left_corner",
            "bottom_right": "bottom_right_corner",
            "rotate": "exchange",
        }.get(name, name)
        if mapped == self.cursor_name:
            return
        candidates = (
            [mapped, "exchange", "hand2", "fleur"]
            if mapped == "exchange"
            else [mapped]
        )
        for candidate in candidates:
            try:
                self.preview_canvas.configure(cursor=candidate)
                self.cursor_name = candidate
                return
            except tk.TclError:
                continue
        try:
            self.preview_canvas.configure(cursor="")
            self.cursor_name = ""
        except tk.TclError:
            pass

    def _start_drag_history(self):
        self._drag_snapshot = self._history_snapshot()
        self._drag_history_recorded = False
        self.snap_guides = set()

    def _record_drag_history(self):
        if self._drag_history_recorded or self._drag_snapshot is None:
            return
        self._record_snapshot(self._drag_snapshot)
        self._drag_history_recorded = True

    def _snap_drag_position(self, x, y, width, height, allow_x=True, allow_y=True):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        threshold = max(4.0, 9.0 / max(self.preview_scale, 0.001))
        guides = set()
        new_x, new_y = int(x), int(y)
        if allow_x:
            center_x = (canvas_w - width) / 2.0
            if abs(new_x - center_x) <= threshold:
                new_x = int(round(center_x))
                guides.add("v")
        if allow_y:
            center_y = (canvas_h - height) / 2.0
            if abs(new_y - center_y) <= threshold:
                new_y = int(round(center_y))
                guides.add("h")
        return new_x, new_y, guides

    def _on_preview_press(self, event):
        self.preview_canvas.focus_set()
        if self.base_full is None:
            return
        sx, sy = float(event.x), float(event.y)
        fx, fy = self._to_full_coords(sx, sy)
        selected_layer = self._selected_layer()
        if selected_layer is not None:
            if self._hit_rotation_handle(selected_layer, sx, sy):
                self._start_drag_history()
                center_x = float(selected_layer["x"]) + float(selected_layer["w"]) / 2.0
                center_y = float(selected_layer["y"]) + float(selected_layer["h"]) / 2.0
                self.drag_mode = "rotate_layer"
                self.drag_layer_id = selected_layer["id"]
                self.drag_origin = (fx, fy)
                self.drag_start = {
                    "center_x": center_x,
                    "center_y": center_y,
                    "pointer_angle": math.degrees(
                        math.atan2(fy - center_y, fx - center_x)
                    ),
                    "angle": float(selected_layer.get("rotation", 0) or 0),
                }
                self._set_cursor("rotate")
                self._refresh_preview()
                return
            corner = self._hit_layer_corner(selected_layer, sx, sy)
            if corner is not None:
                self._start_drag_history()
                self.drag_mode = "layer_resize"
                self.drag_corner = corner
                self.drag_layer_id = selected_layer["id"]
                self.drag_origin = (fx, fy)
                start = {
                    "x": selected_layer["x"],
                    "y": selected_layer["y"],
                    "w": selected_layer["w"],
                    "h": selected_layer["h"],
                }
                if selected_layer.get("kind") == "image":
                    start["aspect"] = self._image_aspect(selected_layer)
                self.drag_start = start
                self._refresh_preview()
                return
        elif self.active == "badge" and self._quick_enabled("badge"):
            corner = self._hit_corner(sx, sy)
            if corner is not None:
                state = self.state
                self._start_drag_history()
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
        hit_token = self._hit_stack_token_at(fx, fy)
        if hit_token is not None:
            self._set_active(hit_token)
            self._start_drag_history()
            if hit_token == "badge":
                state = self.state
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
            elif hit_token == "bar":
                state = self.state
                self.drag_mode = "move_bar"
                self.drag_layer_id = None
                self.drag_origin = (fx, fy)
                self.drag_start = {"y": state["bar_y"]}
                self._set_cursor("sb_v_double_arrow")
            else:
                layer = self._find_layer(hit_token)
                if layer is None:
                    return
                self.drag_mode = "move_layer"
                self.drag_layer_id = hit_token
                self.drag_origin = (fx, fy)
                self.drag_start = {
                    "x": layer["x"],
                    "y": layer["y"],
                    "w": layer["w"],
                    "h": layer["h"],
                }
                self._set_cursor("fleur")
            self._refresh_preview()
            return
        self._set_active(None)
        self.drag_mode = None
        self.drag_layer_id = None
        self.snap_guides = set()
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
        if self.drag_mode == "rotate_layer":
            layer = self._find_layer(self.drag_layer_id)
            if layer is None:
                return
            start = self.drag_start
            center_x = start["center_x"]
            center_y = start["center_y"]
            pointer_angle = math.degrees(math.atan2(fy - center_y, fx - center_x))
            raw_angle = start["angle"] + (pointer_angle - start["pointer_angle"])
            if getattr(event, "state", 0) & 0x0001:
                snapped = int(round(raw_angle / 15.0)) * 15
                new_angle = normalize_signed_rotation(snapped)
            else:
                new_angle = normalize_signed_rotation(raw_angle)
                if abs(new_angle) <= 2.0:
                    new_angle = 0
            if new_angle != layer.get("rotation"):
                self._record_drag_history()
                layer["rotation"] = new_angle
                if layer.get("kind") == "image":
                    self._sync_image_num_vars(layer, {"rotation"})
                else:
                    self._sync_layer_num_vars(layer, {"rotation"})
                self._sync_rotation_controls(layer)
                self._request_preview(delay=4)
            return
        if self.drag_mode in {"move_layer", "layer_resize"}:
            layer = self._find_layer(self.drag_layer_id)
            if layer is None:
                return
            is_image = layer.get("kind") == "image"
            start = self.drag_start
            if self.drag_mode == "move_layer":
                new_x = int(round(start["x"] + dx))
                new_y = int(round(start["y"] + dy))
                new_x, new_y, guides = self._snap_drag_position(
                    new_x, new_y, start["w"], start["h"]
                )
                moved = new_x != layer["x"] or new_y != layer["y"]
                guide_changed = guides != self.snap_guides
                self.snap_guides = guides
                if moved:
                    self._record_drag_history()
                    layer["x"] = new_x
                    layer["y"] = new_y
                    if is_image:
                        self._sync_image_num_vars(layer, {"x", "y"})
                    else:
                        self._sync_layer_num_vars(layer, {"x", "y"})
                    changed = True
                if guide_changed and not changed:
                    changed = True
            else:
                if is_image:
                    min_w, min_h = 24, 24
                    aspect = (
                        start.get("aspect")
                        if layer.get("aspect_locked", True)
                        else None
                    )
                else:
                    min_w, min_h = 48, 32
                    aspect = None
                angle = float(layer.get("rotation", 0) or 0) % 360.0
                new_x, new_y, new_w, new_h = self._resize_local_rect(
                    start,
                    angle,
                    self.drag_corner,
                    fx,
                    fy,
                    min_w,
                    min_h,
                    canvas_w,
                    canvas_h,
                    aspect,
                )
                if (
                    new_x != layer["x"]
                    or new_y != layer["y"]
                    or new_w != layer["w"]
                    or new_h != layer["h"]
                ):
                    self._record_drag_history()
                    layer["x"] = new_x
                    layer["y"] = new_y
                    layer["w"] = new_w
                    layer["h"] = new_h
                    if is_image:
                        self._enforce_image_geometry(layer)
                        self._sync_image_num_vars(layer)
                        self._refresh_image_field_limits(layer)
                    else:
                        self._enforce_layer_geometry(layer)
                        self._sync_layer_num_vars(layer)
                        self._refresh_layer_field_limits(layer)
                    changed = True
            if changed:
                self._request_preview(delay=4)
            return
        if self.drag_mode == "move_badge":
            start = self.drag_start
            new_x = int(round(start["x"] + dx))
            new_y = int(round(start["y"] + dy))
            new_x, new_y, guides = self._snap_drag_position(
                new_x, new_y, start["w"], start["h"]
            )
            moved = new_x != state["badge_x"] or new_y != state["badge_y"]
            guide_changed = guides != self.snap_guides
            self.snap_guides = guides
            if moved:
                self._record_drag_history()
                state["badge_x"] = new_x
                state["badge_y"] = new_y
                self._sync_vars_for({"badge_x", "badge_y"})
                changed = True
            if guide_changed and not changed:
                changed = True
        elif self.drag_mode == "resize":
            start = self.drag_start
            new_x, new_y, new_w, new_h = self._resize_local_rect(
                start,
                0.0,
                self.drag_corner,
                fx,
                fy,
                48,
                32,
                canvas_w,
                canvas_h,
                None,
            )
            if (
                new_x != state["badge_x"]
                or new_y != state["badge_y"]
                or new_w != state["badge_w"]
                or new_h != state["badge_h"]
            ):
                self._record_drag_history()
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
            new_y = int(round(start["y"] + dy))
            new_y, _unused, guides = self._snap_drag_position(
                0, new_y, canvas_w, state["bar_h"], allow_x=False
            )
            moved = new_y != state["bar_y"]
            guide_changed = guides != self.snap_guides
            self.snap_guides = guides
            if moved:
                self._record_drag_history()
                state["bar_y"] = new_y
                self._sync_vars_for({"bar_y"})
                self._update_slide_scale()
                changed = True
            if guide_changed and not changed:
                changed = True
        if changed:
            self._request_preview(delay=4)

    def _on_preview_release(self, _event):
        was_dragging = self.drag_mode is not None
        had_guides = bool(self.snap_guides)
        if was_dragging:
            self.drag_mode = None
            self.drag_layer_id = None
            self.drag_origin = None
            self.drag_start = None
            self._drag_snapshot = None
            self._drag_history_recorded = False
            self.snap_guides = set()
            self._on_preview_hover(_event)
            if had_guides:
                self._request_preview(delay=0)

    def _on_preview_hover(self, event):
        if self.drag_mode is not None or self.base_full is None:
            return
        sx, sy = float(event.x), float(event.y)
        selected_layer = self._selected_layer()
        if selected_layer is not None:
            if self._hit_rotation_handle(selected_layer, sx, sy):
                self._set_cursor("rotate")
                return
            corner = self._hit_layer_corner(selected_layer, sx, sy)
            if corner is not None:
                self._set_cursor(corner)
                return
        elif self.active == "badge" and self._quick_enabled("badge"):
            corner = self._hit_corner(sx, sy)
            if corner is not None:
                self._set_cursor(corner)
                return
        fx, fy = self._to_full_coords(sx, sy)
        token = self._hit_stack_token_at(fx, fy)
        if token is None:
            self._set_cursor("")
            return
        if token == "bar":
            self._set_cursor("sb_v_double_arrow")
        else:
            self._set_cursor("fleur")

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
        path = self._ask_open_file(
            "Open Image",
            purpose="image",
            filetypes=[
                ("Image files", "*.png *.PNG *.jpg *.JPG *.jpeg *.JPEG *.webp *.WEBP *.bmp *.BMP *.tif *.TIF *.tiff *.TIFF"),
                ("All files", "*.*"),
            ],
        )
        if path:
            self.open_path(path, kind="image")

    def open_video_dialog(self):
        path = self._ask_open_file(
            "Open Video",
            purpose="video",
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
        self._stop_transition_preview(refresh=False)
        self._clear_history()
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
            self._clamp_layers()
            self._sync_vars_from_state()
            self._refresh_field_limits()
        self._update_header()
        self._update_info_label()
        self.root.title(f"{Path(path).name} — TitleGUI")
        self._set_export_enabled(False)
        self._update_timeline_visibility()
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
        self._stop_transition_preview(refresh=False)
        self._clear_history()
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
            self._clamp_layers()
            self._sync_vars_from_state()
            self._refresh_field_limits()
        self._update_header()
        self._update_info_label()
        self.root.title(f"{Path(path).name} — TitleGUI")
        self._set_export_enabled(False)
        self._show_rail()
        self._update_timeline_visibility()
        self._set_status(f"Probing video frames: {Path(path).name}", "normal")
        self._start_frames()

    def _show_rail(self):
        self.rail_frame.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 14))
        self.rail_frame.tkraise()
        self._update_timeline_visibility()

    def _hide_rail(self):
        self.rail_frame.grid_remove()
        self._update_timeline_visibility()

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
        self._schedule_timeline()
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
        self._stop_transition_preview(refresh=False)
        self._preview_time_override = None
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
                elif kind == "video_export":
                    _, job_id, path, error = event
                    self._on_video_export_event(job_id, path, error)
                elif kind == "subtitles":
                    _, job_id, segments, error = event
                    self._on_subtitles_event(job_id, segments, error)
                elif kind == "model_installed":
                    _, model_id, path, imported = event
                    self._on_model_installed_event(model_id, path, imported)
                elif kind == "background_progress":
                    _, job_id, layer_id, message = event
                    self._on_background_progress(job_id, layer_id, message)
                elif kind == "background_done":
                    _, job_id, layer_id, result = event
                    self._on_background_done(job_id, layer_id, result)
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

    def _render_token_tile(
        self, token, state, layers_by_id, fmt, width, height, scale
    ):
        tile = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        if token == "badge":
            draw_quick_badge(tile, state, scale)
            return tile
        if token == "bar":
            draw_quick_bar(tile, state, fmt, scale)
            return tile
        layer = layers_by_id.get(token)
        if layer is None:
            return None
        if layer.get("kind") == "image":
            source = load_layer_source(effective_image_layer_path(layer))
            if source is None:
                return None
            draw_image_layer(tile, layer, scale, source)
        else:
            draw_text_layer(tile, layer, scale)
        return tile

    def _render_video_preview_with_transitions(self, width, height):
        image = self.preview_base.convert("RGBA")
        scale = self.preview_scale
        fmt = self.current_fmt
        state = self.state
        clean_state = video_overlay_quick_state(state)
        duration = self._video_duration()
        current_time = self._current_preview_time()
        canvas_w, canvas_h = CANVAS[fmt]
        layers_by_id = {
            layer["id"]: layer for layer in self._render_layers_for_preview()
        }
        for token in self.stack_order:
            if token in {"badge", "bar"}:
                if not state.get(f"{token}_enabled", True):
                    continue
                settings = transition_settings_from(state, f"{token}_")
                start, end = 0.0, duration
                rect = self._layer_effect_rect(token, state, fmt)
                tile = self._render_token_tile(
                    token, clean_state, layers_by_id, fmt, width, height, scale
                )
            else:
                layer = layers_by_id.get(token)
                if layer is None:
                    continue
                settings = transition_settings_from(layer, "")
                start, end = self._layer_time_range(layer)
                rect = self._layer_effect_rect(token, state, fmt, layer)
                tile = self._render_token_tile(
                    token, clean_state, layers_by_id, fmt, width, height, scale
                )
            if tile is None or tile.getchannel("A").getbbox() is None:
                continue
            transition = layer_transition_state(
                settings, start, end, current_time, rect, canvas_w, canvas_h
            )
            if transition is None:
                continue
            rendered_layer = apply_transition_to_tile(
                tile, transition, scale, rect
            )
            if rendered_layer is None:
                continue
            image = Image.alpha_composite(image, rendered_layer)
        return image.convert("RGB")

    def _build_transition_overlay_specs(
        self, tile, settings, start, end, fps, outdir, rect, prefix, fmt
    ):
        canvas_w, canvas_h = CANVAS[fmt]
        span = end - start
        if span <= 0:
            return []
        in_duration, out_duration = effective_transition_durations(settings, span)
        has_in = settings.get("in_transition", "none") != "none" and in_duration > 0
        has_out = settings.get("out_transition", "none") != "none" and out_duration > 0
        if not has_in and not has_out:
            path = os.path.join(outdir, f"{prefix}_static.png")
            tile.save(path, "PNG")
            return [
                {"kind": "static", "path": path, "start": start, "end": end}
            ]

        def save_frame(at_time, path):
            transition = layer_transition_state(
                settings, start, end, at_time, rect, canvas_w, canvas_h
            )
            frame = apply_transition_to_tile(tile, transition, 1.0, rect)
            if frame is None:
                frame = Image.new("RGBA", tile.size, (0, 0, 0, 0))
            frame.save(path, "PNG")

        specs = []
        if has_in:
            seq_dir = os.path.join(outdir, f"{prefix}_in")
            os.makedirs(seq_dir, exist_ok=True)
            pattern = os.path.join(seq_dir, "frame_%04d.png")
            count = max(1, int(math.ceil(in_duration * fps)))
            for frame_index in range(count):
                save_frame(
                    start + frame_index / fps, pattern % frame_index
                )
            specs.append(
                {
                    "kind": "sequence",
                    "pattern": pattern,
                    "start": start,
                    "end": start + in_duration,
                    "frames": count,
                }
            )
        middle_start = start + (in_duration if has_in else 0.0)
        middle_end = end - (out_duration if has_out else 0.0)
        if middle_end - middle_start > max(0.001, 0.5 / max(1.0, fps)):
            path = os.path.join(outdir, f"{prefix}_static.png")
            tile.save(path, "PNG")
            specs.append(
                {
                    "kind": "static",
                    "path": path,
                    "start": middle_start,
                    "end": middle_end,
                }
            )
        if has_out:
            exit_start = end - out_duration
            seq_dir = os.path.join(outdir, f"{prefix}_out")
            os.makedirs(seq_dir, exist_ok=True)
            pattern = os.path.join(seq_dir, "frame_%04d.png")
            count = max(1, int(math.ceil(out_duration * fps)))
            for frame_index in range(count):
                save_frame(exit_start + frame_index / fps, pattern % frame_index)
            specs.append(
                {
                    "kind": "sequence",
                    "pattern": pattern,
                    "start": exit_start,
                    "end": end,
                    "frames": count,
                }
            )
        return specs

    def _prepare_video_overlays(
        self, state, layers, order, fmt, duration, outdir, fps
    ):
        canvas_w, canvas_h = CANVAS[fmt]
        clean_state = video_overlay_quick_state(state)
        layers_by_id = {layer.get("id"): layer for layer in layers}
        specs = []
        token_index = 0
        for token in order:
            token_index += 1
            prefix = f"layer_{token_index:03d}"
            if token in {"badge", "bar"}:
                if not state.get(f"{token}_enabled", True):
                    continue
                settings = transition_settings_from(state, f"{token}_")
                start, end = 0.0, duration
                rect = self._layer_effect_rect(token, state, fmt)
                tile = self._render_token_tile(
                    token,
                    clean_state,
                    layers_by_id,
                    fmt,
                    canvas_w,
                    canvas_h,
                    1.0,
                )
            else:
                layer = layers_by_id.get(token)
                if layer is None:
                    continue
                settings = transition_settings_from(layer, "")
                if bool(layer.get("full_video", True)):
                    start, end = 0.0, duration
                else:
                    start = _clamp_float(layer.get("start_time", 0), 0, 36000, 0)
                    end = _clamp_float(layer.get("end_time", 10), 0, 36000, 10)
                    start = max(0.0, min(duration, start))
                    end = max(start + 0.01, min(duration, end))
                if end <= start:
                    continue
                rect = self._layer_effect_rect(token, state, fmt, layer)
                tile = self._render_token_tile(
                    token,
                    clean_state,
                    layers_by_id,
                    fmt,
                    canvas_w,
                    canvas_h,
                    1.0,
                )
            if tile is None or tile.getchannel("A").getbbox() is None:
                continue
            specs.extend(
                self._build_transition_overlay_specs(
                    tile,
                    settings,
                    start,
                    end,
                    fps,
                    outdir,
                    rect,
                    prefix,
                    fmt,
                )
            )
        return specs

    def _run_ffmpeg_video_export(
        self, source, target, fmt, duration, fps, overlays
    ):
        canvas_w, canvas_h = CANVAS[fmt]
        fps_text = f"{float(fps):.6f}".rstrip("0").rstrip(".") or "30"
        cmd = [
            tool_path("ffmpeg"),
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-y",
            "-i",
            source,
        ]
        for overlay in overlays:
            if overlay["kind"] == "static":
                cmd += [
                    "-loop",
                    "1",
                    "-framerate",
                    fps_text,
                    "-i",
                    overlay["path"],
                ]
            else:
                cmd += [
                    "-framerate",
                    fps_text,
                    "-start_number",
                    "0",
                    "-i",
                    overlay["pattern"],
                ]
        filters = [
            f"[0:v]scale={canvas_w}:{canvas_h}:force_original_aspect_ratio=decrease,"
            f"pad={canvas_w}:{canvas_h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1[base0]"
        ]
        current = "base0"
        for index, overlay in enumerate(overlays, start=1):
            start = float(overlay["start"])
            end = float(overlay["end"])
            if overlay["kind"] == "sequence":
                chain = (
                    f"[{index}:v]format=rgba,setpts=PTS+{start:.6f}/TB[ov{index}]"
                )
            else:
                chain = f"[{index}:v]format=rgba[ov{index}]"
            filters.append(chain)
            filters.append(
                f"[{current}][ov{index}]overlay=0:0:enable='between(t,{start:.3f},{end:.3f})'[v{index}]"
            )
            current = f"v{index}"
        directory = os.path.dirname(os.path.abspath(target)) or "."
        tmp = os.path.join(
            directory, f".{Path(target).name}.{uuid.uuid4().hex}.part.mp4"
        )
        cmd += [
            "-filter_complex",
            ";".join(filters),
            "-map",
            f"[{current}]",
            "-map",
            "0:a?",
            "-c:a",
            "copy",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-t",
            f"{duration:.3f}",
            tmp,
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                lines = (result.stderr or "").strip().splitlines()
                raise RuntimeError(lines[-1] if lines else "ffmpeg video export failed")
            os.replace(tmp, target)
        except Exception:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            raise

    def export_video(self):
        self._on_layer_text_changed()
        if self.media_kind != "video" or not self.media_path or not self.video_info:
            self._set_status(
                "Open a video before exporting a Video Overlay composition", "normal"
            )
            return
        duration = self._video_duration()
        if duration <= 0:
            self._set_status("Video duration is unavailable for export", "error")
            return
        target = self._ask_save_file(
            "Export composited video",
            purpose="export_video",
            initialfile=f"{Path(self.media_path).stem}_titlegui_overlay.mp4",
            defaultextension=".mp4",
            filetypes=[("MP4 video", "*.mp4"), ("All files", "*.*")],
        )
        if not target:
            self._set_status("Video export cancelled", "normal")
            return
        if not target.lower().endswith(".mp4"):
            target += ".mp4"
        self._stop_transition_preview(refresh=False)
        self.video_export_job_id += 1
        job_id = self.video_export_job_id
        source = self.media_path
        state = copy.deepcopy(self.state)
        layers = copy.deepcopy(self.layers)
        order = list(self.stack_order)
        fmt = self.current_fmt
        fps = int(round(float(self.video_info.get("fps") or 30.0) or 30.0))
        self._video_export_busy = True
        self._update_export_button()
        self._set_status(f"Exporting video {Path(target).name}…", "normal")

        def work():
            tmpdir = tempfile.mkdtemp(prefix="titlegui-overlay.")
            try:
                overlays = self._prepare_video_overlays(
                    state, layers, order, fmt, duration, tmpdir, fps
                )
                self._run_ffmpeg_video_export(
                    source, target, fmt, duration, fps, overlays
                )
                self.ui_queue.put(("video_export", job_id, target, None))
            except Exception as exc:
                self.ui_queue.put(("video_export", job_id, target, str(exc)))
            finally:
                shutil.rmtree(tmpdir, ignore_errors=True)

        threading.Thread(target=work, daemon=True).start()

    def _on_video_export_event(self, job_id, path, error):
        if job_id != self.video_export_job_id:
            return
        self._video_export_busy = False
        self._update_export_button()
        if error:
            self._set_status(f"Video export failed: {error}", "error")
            messagebox.showerror(
                "Video export failed",
                f"Could not export video:\n{error}",
                parent=self.root,
            )
        else:
            self._set_status(f"Exported video → {path}", "ok")

    def _subtitle_layer_from_cue(self, text, start, end):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        font_size = max(16, int(self.state.get("subtitle_size", 38)))
        side_pad = max(0, int(self.state.get("side_pad", 48)))
        width = max(48, canvas_w - 2 * side_pad)
        line_count = max(1, len(_clean_layer_text(text).split("\n")))
        height = max(32, int(round(font_size * 1.7 * line_count + font_size * 0.6)))
        x = side_pad
        y = (
            int(self.state.get("bar_y", 0))
            + int(self.state.get("title_top_pad", 0))
            + int(self.state.get("title_size", 0))
            + int(self.state.get("title_gap", 0))
        )
        y = max(0, min(max(0, canvas_h - height), y))
        layer = dict(TEXT_LAYER_DEFAULTS)
        layer.update(
            {
                "kind": "text",
                "id": f"txt-{uuid.uuid4().hex[:10]}",
                "text": text,
                "x": x,
                "y": y,
                "w": width,
                "h": height,
                "font_family": default_font_family(),
                "font_size": font_size,
                "color": str(self.state.get("subtitle_color", "#FFF5E1")),
                "bold": False,
                "italic": False,
                "shadow": True,
                "outline": True,
                "bg_enabled": False,
                "align": str(self.state.get("align", "center")),
                "curve": 0,
                "curve_radius": 360,
                "start_time": round(max(0.0, float(start)), 3),
                "end_time": round(max(float(start) + 0.1, float(end)), 3),
                "full_video": False,
                "fade_in": 0.0,
                "fade_out": 0.0,
            }
        )
        return layer

    def _add_subtitle_cues(self, cues, source_label):
        valid = []
        for cue in cues:
            text = str(cue.get("text", "")).strip()
            start = float(cue.get("start", 0) or 0)
            end = float(cue.get("end", 0) or 0)
            if not text or end <= start:
                continue
            valid.append((text, start, end))
        if not valid:
            self._set_status("No subtitle cues found", "normal")
            return 0
        self._record_history()
        added = []
        for text, start, end in valid:
            layer = self._subtitle_layer_from_cue(text, start, end)
            self.layers.append(layer)
            added.append(layer)
        self.drag_mode = None
        self.drag_layer_id = None
        self._set_active(added[-1]["id"])
        self._request_preview()
        self._set_status(
            f"Added {len(added)} timed subtitle layers from {source_label}", "ok"
        )
        return len(added)

    def import_srt_dialog(self):
        path = self._ask_open_file(
            "Import subtitles",
            purpose="srt",
            filetypes=[("SRT subtitles", "*.srt"), ("All files", "*.*")],
        )
        if path:
            self.import_srt(path)

    def import_srt(self, path):
        try:
            with open(path, "r", encoding="utf-8-sig", errors="replace") as handle:
                cues = parse_srt_text(handle.read())
        except Exception as exc:
            self._show_error("SRT import failed", str(exc))
            return
        if not cues:
            self._set_status("No valid cues found in SRT file", "error")
            return
        self._add_subtitle_cues(cues, Path(path).name)

    def _timed_text_cues(self):
        cues = []
        text_layers = [
            layer
            for layer in self.layers
            if layer.get("kind") != "image" and not layer.get("full_video", True)
        ]
        text_layers.sort(key=lambda layer: float(layer.get("start_time", 0) or 0))
        for layer in text_layers:
            text = _clean_layer_text(layer.get("text", "")).strip()
            if not text:
                continue
            start, end = self._layer_time_range(layer)
            if end <= start:
                continue
            cues.append({"start": start, "end": end, "text": text})
        return cues

    def export_srt_dialog(self):
        cues = self._timed_text_cues()
        if not cues:
            self._set_status(
                "No timed text layers to export — uncheck Full video on subtitle layers",
                "normal",
            )
            return
        stem = Path(self.media_path).stem if self.media_path else "titlegui"
        target = self._ask_save_file(
            "Export subtitles",
            purpose="srt",
            initialfile=f"{stem}.srt",
            defaultextension=".srt",
            filetypes=[("SRT subtitles", "*.srt"), ("All files", "*.*")],
        )
        if not target:
            self._set_status("SRT export cancelled", "normal")
            return
        if not target.lower().endswith(".srt"):
            target += ".srt"
        try:
            self.export_srt_to(target, cues)
        except Exception as exc:
            self._show_error("SRT export failed", str(exc))
            return
        self._set_status(f"Exported {len(cues)} subtitle cues → {target}", "ok")

    def export_srt_to(self, target, cues=None):
        if cues is None:
            cues = self._timed_text_cues()
        if not cues:
            raise ValueError("No timed text layers to export")
        blocks = []
        for index, cue in enumerate(cues, start=1):
            text = _clean_layer_text(cue["text"]).strip()
            blocks.append(
                f"{index}\n"
                f"{format_srt_time(cue['start'])} --> {format_srt_time(cue['end'])}\n"
                f"{text}\n"
            )
        directory = os.path.dirname(os.path.abspath(target)) or "."
        tmp = os.path.join(
            directory, f".{Path(target).name}.{uuid.uuid4().hex}.tmp"
        )
        try:
            with open(tmp, "w", encoding="utf-8") as handle:
                handle.write("\n".join(blocks))
            os.replace(tmp, target)
        except Exception:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            raise

    def _ensure_optional_dependency_paths(self):
        candidates = [os.path.join(app_data_directory(), "python-deps")]
        env_paths = os.environ.get("TITLEGUI_PYTHON_DEPS", "")
        if env_paths:
            candidates.extend(
                path for path in env_paths.split(os.pathsep) if path.strip()
            )
        for raw in candidates:
            path = os.path.abspath(os.path.expanduser(raw.strip()))
            if os.path.isdir(path) and path not in sys.path:
                sys.path.append(path)

    def _default_model_directory(self):
        return os.path.join(app_data_directory(), "models")

    def _model_directory(self):
        env_path = os.environ.get("TITLEGUI_MODEL_DIR", "").strip()
        if env_path:
            return os.path.abspath(os.path.expanduser(env_path))
        configured = str(self.user_settings.get("model_directory", "") or "").strip()
        if configured:
            return os.path.abspath(os.path.expanduser(configured))
        return self._default_model_directory()

    def _processed_asset_directory(self):
        return os.path.join(app_data_directory(), "processed")

    def _managed_model_path(self, model_id_or_model):
        model = (
            MODEL_BY_ID.get(model_id_or_model)
            if isinstance(model_id_or_model, str)
            else model_id_or_model
        )
        if model is None:
            return ""
        return os.path.join(self._model_directory(), model["filename"])

    def _imported_models(self):
        imports = self.user_settings.get("imported_models")
        if not isinstance(imports, dict):
            return {}
        return imports

    def _set_imported_model(self, model_id, path):
        imports = dict(self._imported_models())
        if path:
            imports[model_id] = os.path.abspath(path)
        else:
            imports.pop(model_id, None)
        self.user_settings["imported_models"] = imports
        self._save_user_settings()

    def _installed_model_info(self, model_id):
        model = MODEL_BY_ID.get(model_id)
        if model is None:
            return None, None
        expected = int(model["size"])
        managed = self._managed_model_path(model)
        if managed and os.path.isfile(managed):
            try:
                if os.path.getsize(managed) == expected:
                    return managed, "managed"
            except OSError:
                pass
            return managed, "invalid"
        imported = self._imported_models().get(model_id)
        if isinstance(imported, str) and imported and os.path.isfile(imported):
            try:
                if os.path.getsize(imported) == expected:
                    return os.path.abspath(imported), "imported"
            except OSError:
                pass
            return os.path.abspath(imported), "invalid"
        if model["kind"] == "whisper_cpp":
            external = str(
                self.user_settings.get("whisper_cpp_model", "") or ""
            ).strip()
            if external:
                external = os.path.abspath(os.path.expanduser(external))
                if (
                    os.path.isfile(external)
                    and os.path.basename(external) == model["filename"]
                    and os.path.getsize(external) == expected
                ):
                    return external, "external"
        return None, None

    def _model_state(self, model_id):
        with self._model_lock:
            state = self.model_downloads.get(model_id)
            return dict(state) if state else {}

    def _set_model_state(self, model_id, **updates):
        with self._model_lock:
            state = self.model_downloads.setdefault(model_id, {})
            state.update(updates)

    def _clear_model_state(self, model_id):
        with self._model_lock:
            self.model_downloads.pop(model_id, None)

    def _model_status(self, model_id):
        model = MODEL_BY_ID[model_id]
        state = self._model_state(model_id)
        managed = self._managed_model_path(model)
        partial = managed + ".part"
        path, source = self._installed_model_info(model_id)
        state_status = state.get("status")
        if state_status in {"downloading", "verifying"}:
            downloaded = int(state.get("downloaded", 0) or 0)
            total = int(state.get("total", model["size"]) or model["size"])
            progress = 100.0 * downloaded / total if total > 0 else 0.0
            if state_status == "verifying":
                label = f"Verifying checksum — {progress:.0f}%"
            else:
                speed = float(state.get("speed", 0.0) or 0.0)
                eta = state.get("eta")
                eta_text = self._format_eta(eta)
                label = (
                    f"Downloading — {format_data_size(downloaded)} / "
                    f"{format_data_size(total)} · {format_data_size(speed)}/s · ETA {eta_text}"
                )
                if state.get("cancelling"):
                    label = f"Downloading — cancelling… · {format_data_size(downloaded)} / {format_data_size(total)}"
            return {
                "state": state_status,
                "installed": False,
                "path": path,
                "source": source,
                "label": label,
                "progress": progress,
                "downloaded": downloaded,
                "total": total,
                "partial_size": 0,
                "error": "",
            }
        if path and source != "invalid":
            installed_size = 0
            try:
                installed_size = os.path.getsize(path)
            except OSError:
                pass
            suffix = " (external)" if source == "external" else f" ({source})"
            return {
                "state": "installed",
                "installed": True,
                "path": path,
                "source": source,
                "label": f"Installed{suffix}",
                "progress": 100.0,
                "downloaded": installed_size,
                "total": model["size"],
                "partial_size": 0,
                "error": "",
            }
        partial_size = 0
        if os.path.isfile(partial):
            try:
                partial_size = os.path.getsize(partial)
            except OSError:
                partial_size = 0
        if state_status == "failed":
            extra = (
                f" · partial {format_data_size(partial_size)} kept"
                if partial_size
                else ""
            )
            label = f"Not Installed — Download failed: {state.get('error', 'unknown error')}{extra}"
        elif state_status == "cancelled":
            extra = (
                f" · partial {format_data_size(partial_size)} kept for resume"
                if partial_size
                else ""
            )
            label = f"Not Installed — Cancelled{extra}"
        elif source == "invalid":
            label = f"Not Installed — invalid local file (expected {format_data_size(model['size'])})"
        elif partial_size:
            percent = 100.0 * partial_size / model["size"] if model["size"] else 0.0
            label = f"Not Installed — partial {format_data_size(partial_size)} ({percent:.0f}%) kept for resume"
        else:
            label = "Not Installed"
        return {
            "state": state_status or "not_installed",
            "installed": False,
            "path": path,
            "source": source,
            "label": label,
            "progress": (100.0 * partial_size / model["size"]) if model["size"] else 0.0,
            "downloaded": partial_size,
            "total": model["size"],
            "partial_size": partial_size,
            "error": state.get("error", ""),
        }

    def _format_eta(self, seconds):
        if seconds is None:
            return "—"
        try:
            value = max(0, int(round(float(seconds))))
        except (TypeError, ValueError):
            return "—"
        if value >= 3600:
            return f"{value // 3600}h{(value % 3600) // 60:02d}m"
        if value >= 60:
            return f"{value // 60}m{value % 60:02d}s"
        return f"{value}s"

    def _detect_onnx_runtime(self):
        cached = getattr(self, "_onnx_runtime_cache", None)
        if cached is not None:
            return cached
        self._ensure_optional_dependency_paths()
        frozen = bool(getattr(sys, "frozen", False))
        try:
            import numpy as np
            import onnxruntime as ort

            providers = list(ort.get_available_providers())
            if "CPUExecutionProvider" not in providers:
                raise RuntimeError("CPUExecutionProvider is unavailable")
            result = {
                "available": True,
                "module": ort,
                "numpy": np,
                "version": getattr(ort, "__version__", "unknown"),
                "providers": providers,
                "architecture": platform.machine(),
                "path": getattr(ort, "__file__", ""),
                "error": "",
                "guidance": "",
            }
            self._onnx_runtime_cache = result
            return result
        except Exception as exc:
            native = ctypes.util.find_library("onnxruntime")
            if not native:
                native_candidates = [
                    "/opt/homebrew/lib/libonnxruntime.dylib",
                    "/usr/local/lib/libonnxruntime.dylib",
                    "/usr/local/lib/libonnxruntime.so",
                    "/usr/lib/libonnxruntime.so",
                ]
                found_dll = shutil.which("onnxruntime.dll")
                if found_dll:
                    native_candidates.append(found_dll)
                local_app_data = os.environ.get("LOCALAPPDATA")
                if local_app_data:
                    native_candidates.append(
                        os.path.join(local_app_data, "onnxruntime.dll")
                    )
                system_root = os.environ.get("SystemRoot")
                if system_root:
                    native_candidates.append(
                        os.path.join(system_root, "System32", "onnxruntime.dll")
                    )
                for candidate in native_candidates:
                    if os.path.isfile(candidate):
                        native = candidate
                        break
            if native:
                native_note = (
                    f" Native ONNX Runtime library was found at {native}, but the "
                    "Python onnxruntime binding is not importable; the native "
                    "library alone does not supply the Python binding."
                )
            else:
                native_note = (
                    " Install the onnxruntime Python binding for the Python "
                    "running TitleGUI; a native ONNX Runtime library alone is not enough."
                )
            frozen_note = (
                " This standalone executable does not embed optional Python "
                "inference dependencies."
                if frozen
                else ""
            )
            result = {
                "available": False,
                "module": None,
                "numpy": None,
                "version": "",
                "providers": [],
                "architecture": platform.machine(),
                "path": "",
                "error": f"{type(exc).__name__}: {exc}",
                "guidance": (
                    f"ONNX Runtime Python binding is not importable ({type(exc).__name__}: {exc})."
                    f"{native_note}{frozen_note} Set TITLEGUI_PYTHON_DEPS to a compatible "
                    "directory containing onnxruntime and numpy, or run TitleGUI from a "
                    "Python environment with onnxruntime installed."
                ),
            }
            return result

    def _model_dependency_summary(self):
        ort = self._detect_onnx_runtime()
        if ort["available"]:
            ort_text = (
                f"ONNX Runtime Python binding {ort['version']} ready "
                f"({', '.join(ort['providers'])}; {ort['architecture']})"
            )
        else:
            ort_text = ort["guidance"]
        exec_text = (
            f"whisper-cli found at {self.whisper_cpp_exec_path}"
            if self.whisper_cpp_exec_ok
            else "whisper-cli executable missing"
        )
        model_text = (
            f"GGML model selected: {os.path.basename(self.whisper_cpp_model_path)}"
            if self.whisper_cpp_model_ok
            else "GGML model missing"
        )
        return f"Background Removal: {ort_text}\nWhisper.cpp: {exec_text}; {model_text}"

    def _model_cancel_event(self, model_id):
        with self._model_lock:
            state = self.model_downloads.get(model_id) or {}
            return state.get("cancel_event")

    def _run_model_download(self, model_id, cancel_event):
        model = MODEL_BY_ID.get(model_id)
        if model is None:
            return False
        managed = self._managed_model_path(model)
        partial = managed + ".part"
        expected = int(model["size"])
        try:
            os.makedirs(os.path.dirname(managed), exist_ok=True)
        except OSError as exc:
            self._set_model_state(
                model_id,
                status="failed",
                error=f"Cannot create model directory: {exc}",
                speed=0,
                eta=None,
            )
            return False
        self._set_model_state(
            model_id,
            status="downloading",
            cancel_event=cancel_event,
            cancelling=False,
            downloaded=os.path.getsize(partial) if os.path.isfile(partial) else 0,
            total=expected,
            speed=0,
            eta=None,
            error="",
            path=partial,
        )
        try:
            if os.path.isfile(managed):
                if os.path.getsize(managed) == expected:
                    os.remove(managed)
                else:
                    os.remove(managed)
            existing = os.path.getsize(partial) if os.path.isfile(partial) else 0
            if existing > expected:
                os.remove(partial)
                existing = 0
            if existing < expected:
                response = None
                for attempt in range(2):
                    headers = {"User-Agent": f"TitleGUI/{__version__}"}
                    existing = os.path.getsize(partial) if os.path.isfile(partial) else 0
                    if existing > expected:
                        try:
                            os.remove(partial)
                        except OSError:
                            pass
                        existing = 0
                    if existing:
                        headers["Range"] = f"bytes={existing}-"
                    request = urllib.request.Request(model["url"], headers=headers)
                    try:
                        response = urllib.request.urlopen(request, timeout=30)
                        break
                    except urllib.error.HTTPError as exc:
                        if exc.code == 416 and existing > 0 and attempt == 0:
                            try:
                                os.remove(partial)
                            except OSError:
                                pass
                            continue
                        raise
                if response is None:
                    raise RuntimeError("Could not start download")
                with response:
                    status_code = getattr(response, "status", None) or response.getcode()
                    if status_code == 206:
                        offset = existing
                        mode = "ab"
                    else:
                        offset = 0
                        mode = "wb"
                    content_length = response.headers.get("Content-Length")
                    total = expected
                    if not total and content_length:
                        total = offset + int(content_length)
                    downloaded = offset
                    session_bytes = 0
                    start_time = time.monotonic()
                    last_report = 0.0
                    with open(partial, mode) as handle:
                        while True:
                            if cancel_event.is_set():
                                raise _ModelDownloadCancelled()
                            chunk = response.read(262144)
                            if not chunk:
                                break
                            handle.write(chunk)
                            downloaded += len(chunk)
                            session_bytes += len(chunk)
                            now = time.monotonic()
                            elapsed = max(now - start_time, 1e-6)
                            speed = session_bytes / elapsed
                            eta = (
                                (total - downloaded) / speed
                                if speed > 0 and total > downloaded
                                else 0.0
                            )
                            if now - last_report >= 0.12 or downloaded >= total:
                                self._set_model_state(
                                    model_id,
                                    status="downloading",
                                    downloaded=downloaded,
                                    total=total,
                                    speed=speed,
                                    eta=eta,
                                )
                                last_report = now
            if cancel_event.is_set():
                raise _ModelDownloadCancelled()
            actual_size = os.path.getsize(partial) if os.path.isfile(partial) else 0
            if actual_size != expected:
                raise RuntimeError(
                    f"Download size mismatch: got {actual_size} bytes, expected {expected}"
                )
            self._set_model_state(
                model_id,
                status="verifying",
                downloaded=expected,
                total=expected,
                speed=0,
                eta=0,
            )
            digest = hashlib.sha256()
            with open(partial, "rb") as handle:
                while True:
                    if cancel_event.is_set():
                        raise _ModelDownloadCancelled()
                    block = handle.read(1024 * 1024)
                    if not block:
                        break
                    digest.update(block)
            if digest.hexdigest().lower() != model["sha256"].lower():
                raise RuntimeError(
                    f"Checksum verification failed for {model['filename']}"
                )
            if cancel_event.is_set():
                raise _ModelDownloadCancelled()
            os.replace(partial, managed)
            self._set_model_state(
                model_id,
                status="installed",
                downloaded=expected,
                total=expected,
                speed=0,
                eta=0,
                error="",
                cancelling=False,
                path=managed,
            )
            self.ui_queue.put(("model_installed", model_id, managed, False))
            return True
        except _ModelDownloadCancelled:
            partial_size = os.path.getsize(partial) if os.path.isfile(partial) else 0
            self._set_model_state(
                model_id,
                status="cancelled",
                downloaded=partial_size,
                total=expected,
                speed=0,
                eta=None,
                cancelling=False,
                error="Download cancelled; partial file kept for resume",
            )
            return False
        except Exception as exc:
            if "Checksum verification failed" in str(exc):
                try:
                    if os.path.isfile(partial):
                        os.remove(partial)
                except OSError:
                    pass
            partial_size = os.path.getsize(partial) if os.path.isfile(partial) else 0
            self._set_model_state(
                model_id,
                status="failed",
                downloaded=partial_size,
                total=expected,
                speed=0,
                eta=None,
                cancelling=False,
                error=str(exc),
            )
            return False

    def _start_model_download(self, model_id):
        if model_id not in MODEL_BY_ID:
            return
        status = self._model_status(model_id)
        if status["installed"] or status["state"] in {"downloading", "verifying"}:
            return
        cancel_event = threading.Event()
        self._set_model_state(
            model_id, status="downloading", cancel_event=cancel_event
        )
        threading.Thread(
            target=self._run_model_download,
            args=(model_id, cancel_event),
            daemon=True,
        ).start()
        self._refresh_model_manager_rows()
        return "break"

    def _cancel_model_download(self, model_id):
        cancel_event = self._model_cancel_event(model_id)
        if cancel_event is not None:
            cancel_event.set()
            self._set_model_state(model_id, cancelling=True)
        self._refresh_model_manager_rows()
        return "break"

    def _delete_model(self, model_id):
        model = MODEL_BY_ID.get(model_id)
        if model is None:
            return
        status = self._model_status(model_id)
        if status["state"] in {"downloading", "verifying"}:
            self._set_status("Cancel the active download before deleting this model", "normal")
            return
        path, source = self._installed_model_info(model_id)
        managed = self._managed_model_path(model)
        partial = managed + ".part"
        has_managed = os.path.isfile(managed)
        has_partial = os.path.isfile(partial)
        imported = model_id in self._imported_models()
        if not (has_managed or has_partial or imported or (path and source)):
            return
        if not messagebox.askyesno(
            "Delete model",
            f"Delete model '{model['name']}' from TitleGUI's model storage?\n\n"
            + (
                "Imported/external files are only unregistered; the original file on disk is left untouched."
                if source in {"imported", "external"} or imported
                else managed
            ),
            parent=self.root,
        ):
            return
        if has_managed:
            try:
                os.remove(managed)
            except OSError as exc:
                self._show_error("Delete model failed", str(exc))
                return
        if has_partial:
            try:
                os.remove(partial)
            except OSError:
                pass
        if imported:
            self._set_imported_model(model_id, None)
        if (
            model["kind"] == "whisper_cpp"
            and path
            and os.path.abspath(str(self.user_settings.get("whisper_cpp_model", "")))
            == os.path.abspath(path)
        ):
            self.user_settings["whisper_cpp_model"] = ""
            self._save_user_settings()
        if (
            model["kind"] == "onnx"
            and self.user_settings.get("background_model_id") == model_id
        ):
            self.user_settings["background_model_id"] = ""
            self._save_user_settings()
        self._clear_model_state(model_id)
        self._refresh_whisper_backend_state()
        self._refresh_background_controls()
        self._refresh_model_manager_rows()
        self._set_status(f"Removed model {model['name']} from TitleGUI", "normal")

    def _select_model(self, model_id):
        model = MODEL_BY_ID.get(model_id)
        if model is None:
            return
        path, source = self._installed_model_info(model_id)
        if not path or source == "invalid":
            self._set_status(f"Model {model['name']} is not installed", "error")
            return
        if model["kind"] == "whisper_cpp":
            self.user_settings["whisper_cpp_model"] = path
            self.user_settings["transcription_backend"] = "whisper.cpp"
            self._save_user_settings()
            self._refresh_whisper_backend_state()
            self._set_status(f"Selected Whisper model: {model['name']}", "ok")
        else:
            self.user_settings["background_model_id"] = model_id
            self._save_user_settings()
            self._refresh_background_controls()
            self._set_status(f"Selected background removal model: {model['name']}", "ok")
        self._refresh_model_manager_rows()

    def _import_model_dialog(self, model_id):
        model = MODEL_BY_ID.get(model_id)
        if model is None:
            return
        pattern = "*.bin *.gguf" if model["kind"] == "whisper_cpp" else "*.onnx"
        path = self._ask_open_file(
            f"Import local model: {model['name']}",
            purpose="model_import",
            filetypes=[("Model files", pattern), ("All files", "*.*")],
        )
        if not path:
            return
        if self._model_status(model_id)["state"] in {"downloading", "verifying"}:
            self._set_status("Wait for the active download or import to finish", "normal")
            return
        cancel_event = threading.Event()
        self._set_model_state(
            model_id,
            status="verifying",
            cancel_event=cancel_event,
            cancelling=False,
            downloaded=0,
            total=model["size"],
            speed=0,
            eta=None,
            error="",
            path=path,
        )
        threading.Thread(
            target=self._run_model_import,
            args=(model_id, path, cancel_event),
            daemon=True,
        ).start()
        self._refresh_model_manager_rows()

    def _run_model_import(self, model_id, path, cancel_event):
        model = MODEL_BY_ID[model_id]
        expected = int(model["size"])
        actual = os.path.abspath(os.path.expanduser(path))
        try:
            if not os.path.isfile(actual):
                raise RuntimeError(f"Model file not found: {actual}")
            size = os.path.getsize(actual)
            if size != expected:
                raise RuntimeError(
                    f"Invalid model file: got {size} bytes, expected {expected} bytes"
                )
            digest = hashlib.sha256()
            processed = 0
            start_time = time.monotonic()
            with open(actual, "rb") as handle:
                while True:
                    if cancel_event.is_set():
                        raise _ModelDownloadCancelled()
                    block = handle.read(1024 * 1024)
                    if not block:
                        break
                    digest.update(block)
                    processed += len(block)
                    elapsed = max(time.monotonic() - start_time, 1e-6)
                    speed = processed / elapsed
                    eta = (size - processed) / speed if speed > 0 else 0
                    self._set_model_state(
                        model_id,
                        status="verifying",
                        downloaded=processed,
                        total=size,
                        speed=speed,
                        eta=eta,
                    )
            if digest.hexdigest().lower() != model["sha256"].lower():
                raise RuntimeError("Checksum mismatch — file is not the expected model")
            self._set_model_state(
                model_id,
                status="installed",
                downloaded=size,
                total=size,
                speed=0,
                eta=0,
                error="",
                path=actual,
            )
            self.ui_queue.put(("model_installed", model_id, actual, True))
            return True
        except _ModelDownloadCancelled:
            self._set_model_state(
                model_id,
                status="cancelled",
                speed=0,
                eta=None,
                cancelling=False,
                error="Import cancelled",
            )
            return False
        except Exception as exc:
            self._set_model_state(
                model_id,
                status="failed",
                speed=0,
                eta=None,
                cancelling=False,
                error=str(exc),
            )
            return False

    def _start_download_all(self):
        active_batch = self._model_batch_state.get("active")
        if active_batch:
            self._set_status("Download All is already running", "normal")
            return
        missing = []
        for model in MODEL_CATALOG:
            status = self._model_status(model["id"])
            if not status["installed"] and status["state"] not in {"downloading", "verifying"}:
                missing.append(model)
        if not missing:
            self._set_status("All catalogue models are already installed", "normal")
            return
        total_size = sum(model["size"] for model in missing)
        confirmed = messagebox.askyesno(
            "Download All Models",
            f"Download {len(missing)} model(s) totaling {format_data_size(total_size)}?\n\n"
            "Downloads run in the background, one at a time, and are resumable.",
            parent=self._model_manager_window or self.root,
        )
        if not confirmed:
            return
        ids = [model["id"] for model in missing]
        with self._model_lock:
            self._model_batch_state = {
                "active": True,
                "total": len(ids),
                "completed": 0,
                "current": None,
            }
        threading.Thread(
            target=self._download_all_worker, args=(ids,), daemon=True
        ).start()
        self._refresh_model_manager_rows()

    def _download_all_worker(self, model_ids):
        for model_id in model_ids:
            with self._model_lock:
                self._model_batch_state["current"] = model_id
            cancel_event = threading.Event()
            self._run_model_download(model_id, cancel_event)
            with self._model_lock:
                self._model_batch_state["completed"] = int(
                    self._model_batch_state.get("completed", 0)
                ) + 1
        with self._model_lock:
            self._model_batch_state["active"] = False
            self._model_batch_state["current"] = None

    def _on_model_installed_event(self, model_id, path, imported):
        model = MODEL_BY_ID.get(model_id)
        if model is None:
            return
        path = os.path.abspath(path)
        if imported:
            self._set_imported_model(model_id, path)
        if model["kind"] == "whisper_cpp":
            current = str(self.user_settings.get("whisper_cpp_model", "") or "")
            if not current or not os.path.isfile(current):
                self.user_settings["whisper_cpp_model"] = path
                self._save_user_settings()
            self._refresh_whisper_backend_state()
        else:
            selected_id = self.user_settings.get("background_model_id") or ""
            selected_path, selected_source = (
                self._installed_model_info(selected_id) if selected_id else (None, None)
            )
            if not selected_path or selected_source == "invalid":
                self.user_settings["background_model_id"] = model_id
                self._save_user_settings()
            self._refresh_background_controls()
        self._refresh_model_manager_rows()
        self._set_status(f"Model ready: {model['name']}", "ok")

    def _toggle_model_advanced(self):
        self._model_advanced_expanded = not self._model_advanced_expanded
        self.ui_prefs["model_manager_advanced"] = self._model_advanced_expanded
        self._save_ui_prefs()
        self._layout_model_advanced()

    def _layout_model_advanced(self):
        frame = getattr(self, "_model_advanced_frame", None)
        button = getattr(self, "_model_advanced_button", None)
        if frame is None or button is None:
            return
        if not frame.winfo_exists():
            return
        button.configure(
            text=("▼" if self._model_advanced_expanded else "▶")
            + f" Advanced Models — quantised GGML ({len(WHISPER_ADVANCED_MODELS)})"
        )
        if self._model_advanced_expanded:
            if not frame.winfo_manager():
                frame.pack(fill="x", pady=(4, 0), before=self._model_background_holder)
        elif frame.winfo_manager():
            frame.pack_forget()

    def _build_model_row(self, parent, model):
        row = ttk.Frame(parent, style="Panel.TFrame", padding=(0, 7))
        row.pack(fill="x")
        top = ttk.Frame(row, style="Panel.TFrame")
        top.pack(fill="x")
        title = model["name"] + (" ★ recommended" if model.get("recommended") else "")
        tk.Label(
            top,
            text=title,
            bg=PANEL,
            fg=TEXT,
            font=self.f_small_bold,
            anchor="w",
        ).pack(side="left")
        status_var = tk.StringVar(value="Not Installed")
        status_label = tk.Label(
            top,
            textvariable=status_var,
            bg=PANEL,
            fg=MUTED,
            font=self.f_small,
            anchor="e",
            justify="right",
            wraplength=430,
        )
        status_label.pack(side="right", fill="x", expand=True)
        ttk.Label(
            row,
            text=model["description"],
            style="Hint.TLabel",
            wraplength=900,
            justify="left",
        ).pack(anchor="w", pady=(1, 1))
        ttk.Label(
            row,
            text=f"License: {model['license']} · Source: {model['url']}",
            style="Hint.TLabel",
            wraplength=900,
            justify="left",
        ).pack(anchor="w", pady=(0, 1))
        size_var = tk.StringVar(value=f"Download size: {format_data_size(model['size'])}")
        tk.Label(
            row,
            textvariable=size_var,
            bg=PANEL,
            fg=MUTED,
            font=self.f_tiny,
            anchor="w",
        ).pack(anchor="w")
        progress_row = ttk.Frame(row, style="Panel.TFrame")
        progress_row.pack(fill="x", pady=(3, 3))
        progress = ttk.Progressbar(
            progress_row,
            mode="determinate",
            maximum=100.0,
            value=0.0,
            style="Model.Horizontal.TProgressbar",
        )
        progress.pack(side="left", fill="x", expand=True)
        speed_var = tk.StringVar(value="")
        ttk.Label(
            progress_row,
            textvariable=speed_var,
            style="Hint.TLabel",
            width=24,
            anchor="e",
        ).pack(side="left", padx=(8, 0))
        actions = ttk.Frame(row, style="Panel.TFrame")
        actions.pack(fill="x", pady=(1, 0))
        download_btn = ttk.Button(
            actions,
            text="Download",
            style="Small.TButton",
            command=lambda mid=model["id"]: self._start_model_download(mid),
        )
        download_btn.pack(side="left")
        cancel_btn = ttk.Button(
            actions,
            text="Cancel",
            style="Small.TButton",
            command=lambda mid=model["id"]: self._cancel_model_download(mid),
            state="disabled",
        )
        cancel_btn.pack(side="left", padx=(5, 0))
        delete_btn = ttk.Button(
            actions,
            text="Delete",
            style="Small.TButton",
            command=lambda mid=model["id"]: self._delete_model(mid),
            state="disabled",
        )
        delete_btn.pack(side="left", padx=(5, 0))
        select_btn = ttk.Button(
            actions,
            text="Select",
            style="Small.TButton",
            command=lambda mid=model["id"]: self._select_model(mid),
            state="disabled",
        )
        select_btn.pack(side="left", padx=(5, 0))
        import_btn = ttk.Button(
            actions,
            text="Import…",
            style="Small.TButton",
            command=lambda mid=model["id"]: self._import_model_dialog(mid),
        )
        import_btn.pack(side="left", padx=(5, 0))
        sep = tk.Frame(row, bg=BORDER, height=1)
        sep.pack(fill="x", pady=(6, 0))
        self._model_row_widgets[model["id"]] = {
            "row": row,
            "status_var": status_var,
            "status_label": status_label,
            "size_var": size_var,
            "speed_var": speed_var,
            "progress": progress,
            "download": download_btn,
            "cancel": cancel_btn,
            "delete": delete_btn,
            "select": select_btn,
            "import": import_btn,
        }

    def open_model_manager(self):
        if (
            self._model_manager_window is not None
            and self._model_manager_window.winfo_exists()
        ):
            self._model_manager_window.lift()
            self._model_manager_window.focus_force()
            return
        window = tk.Toplevel(self.root)
        self._model_manager_window = window
        window.title("TitleGUI — Local AI Model Manager")
        window.configure(bg=BG)
        window.geometry("1080x780")
        window.minsize(920, 620)
        window.transient(self.root)
        window.protocol("WM_DELETE_WINDOW", self._close_model_manager)
        outer = ttk.Frame(window, style="Panel.TFrame", padding=12)
        outer.pack(fill="both", expand=True)
        top = ttk.Frame(outer, style="Panel.TFrame")
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(
            top, text="LOCAL AI MODEL MANAGER", style="SectionLight.TLabel"
        ).pack(side="left")
        batch_var = tk.StringVar(value="")
        self._model_batch_var = batch_var
        ttk.Label(top, textvariable=batch_var, style="Hint.TLabel").pack(
            side="left", padx=(14, 0)
        )
        ttk.Button(
            top, text="Close", style="Small.TButton", command=self._close_model_manager
        ).pack(side="right")
        ttk.Button(
            top,
            text="Download All Models",
            style="PanelTool.TButton",
            command=self._start_download_all,
        ).pack(side="right", padx=(0, 8))
        dir_row = ttk.Frame(outer, style="Panel.TFrame")
        dir_row.pack(fill="x", pady=(0, 5))
        ttk.Label(
            dir_row, text="Model folder", style="PanelMuted.TLabel", width=12, anchor="w"
        ).pack(side="left")
        self._model_dir_var = tk.StringVar(value=self._model_directory())
        ttk.Entry(dir_row, textvariable=self._model_dir_var, style="Dark.TEntry").pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(
            dir_row,
            text="Apply Folder",
            style="Small.TButton",
            command=self._apply_model_directory_from_ui,
        ).pack(side="left", padx=(6, 0))
        ttk.Button(
            dir_row,
            text="Default Folder",
            style="Small.TButton",
            command=self._reset_model_directory_from_ui,
        ).pack(side="left", padx=(5, 0))
        dep_var = tk.StringVar(value="")
        self._model_dep_status_var = dep_var
        ttk.Label(
            outer,
            textvariable=dep_var,
            style="Hint.TLabel",
            wraplength=1020,
            justify="left",
        ).pack(fill="x", pady=(0, 8))
        body_wrap = ttk.Frame(outer, style="Panel.TFrame")
        body_wrap.pack(fill="both", expand=True)
        canvas = tk.Canvas(body_wrap, bg=PANEL, highlightthickness=0, bd=0)
        canvas.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(
            body_wrap, orient="vertical", command=canvas.yview
        )
        scroll.pack(side="left", fill="y")
        canvas.configure(yscrollcommand=scroll.set)
        inner = ttk.Frame(canvas, style="Panel.TFrame")
        window_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind(
            "<Configure>",
            lambda _e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.bind(
            "<Configure>",
            lambda e: canvas.itemconfigure(window_id, width=e.width),
        )
        self._model_manager_canvas = canvas
        self._model_manager_inner = inner
        self._model_row_widgets = {}
        self._model_advanced_expanded = bool(
            self.ui_prefs.get("model_manager_advanced", False)
        )
        ttk.Label(inner, text="WHISPER MODELS — AUDIO TRANSCRIPTION", style="Section.TLabel").pack(
            anchor="w", pady=(4, 4)
        )
        for model in WHISPER_MODELS:
            self._build_model_row(inner, model)
        self._model_advanced_button = ttk.Button(
            inner,
            text="▶ Advanced Models",
            style="Small.TButton",
            command=self._toggle_model_advanced,
        )
        self._model_advanced_button.pack(anchor="w", pady=(5, 3))
        self._model_advanced_frame = ttk.Frame(inner, style="Panel.TFrame")
        for model in WHISPER_ADVANCED_MODELS:
            self._build_model_row(self._model_advanced_frame, model)
        self._model_background_holder = ttk.Frame(inner, style="Panel.TFrame")
        self._model_background_holder.pack(fill="x", pady=(12, 0))
        ttk.Label(
            self._model_background_holder,
            text="BACKGROUND REMOVAL MODELS — ONNX CPU SEGMENTATION",
            style="Section.TLabel",
        ).pack(anchor="w", pady=(0, 4))
        for model in BACKGROUND_MODELS:
            self._build_model_row(self._model_background_holder, model)
        self._layout_model_advanced()
        self._refresh_model_manager_rows()
        self._model_manager_after = window.after(200, self._model_manager_poll)
        self._bind_model_manager_wheel(canvas)

    def _bind_model_manager_wheel(self, canvas):
        canvas.bind(
            "<Enter>",
            lambda _e: canvas.bind_all(
                "<MouseWheel>",
                lambda ev: canvas.yview_scroll(int(-1 * (ev.delta / 120)), "units"),
            ),
        )
        canvas.bind(
            "<Leave>",
            lambda _e: canvas.unbind_all("<MouseWheel>"),
        )
        canvas.bind(
            "<Button-4>",
            lambda _e: canvas.yview_scroll(-3, "units"),
        )
        canvas.bind(
            "<Button-5>",
            lambda _e: canvas.yview_scroll(3, "units"),
        )

    def _close_model_manager(self):
        if self._model_manager_after is not None:
            try:
                self.root.after_cancel(self._model_manager_after)
            except tk.TclError:
                pass
            self._model_manager_after = None
        window = self._model_manager_window
        self._model_manager_window = None
        self._model_row_widgets = {}
        if window is not None:
            try:
                window.destroy()
            except tk.TclError:
                pass

    def _model_manager_poll(self):
        self._model_manager_after = None
        window = self._model_manager_window
        if window is None or not window.winfo_exists():
            self._model_manager_window = None
            self._model_row_widgets = {}
            return
        self._refresh_model_manager_rows()
        self._model_manager_after = window.after(220, self._model_manager_poll)

    def _apply_model_directory_from_ui(self):
        raw = self._model_dir_var.get().strip() if hasattr(self, "_model_dir_var") else ""
        if not raw:
            self._set_status("Enter a model storage folder", "error")
            return
        path = os.path.abspath(os.path.expanduser(raw))
        try:
            os.makedirs(path, exist_ok=True)
        except OSError as exc:
            self._show_error("Model folder unavailable", str(exc))
            return
        if not os.path.isdir(path):
            self._show_error("Model folder unavailable", f"Not a directory: {path}")
            return
        self.user_settings["model_directory"] = path
        self._save_user_settings()
        self._model_dir_var.set(path)
        self._refresh_whisper_backend_state()
        self._refresh_background_controls()
        self._refresh_model_manager_rows()
        self._set_status(f"Model storage folder set to {path}", "ok")

    def _reset_model_directory_from_ui(self):
        if hasattr(self, "_model_dir_var"):
            self._model_dir_var.set(self._default_model_directory())
        self._apply_model_directory_from_ui()

    def _refresh_model_manager_rows(self):
        if not self._model_row_widgets:
            return
        for model in MODEL_CATALOG:
            mid = model["id"]
            widgets = self._model_row_widgets.get(mid)
            if widgets is None:
                continue
            status = self._model_status(mid)
            try:
                if not widgets["row"].winfo_exists():
                    continue
            except tk.TclError:
                continue
            widgets["status_var"].set(status["label"])
            if status["installed"]:
                widgets["status_label"].configure(fg=OK)
            elif status["state"] in {"downloading", "verifying"}:
                widgets["status_label"].configure(fg=ACCENT)
            elif status["state"] == "failed" or status["source"] == "invalid":
                widgets["status_label"].configure(fg=ERROR)
            else:
                widgets["status_label"].configure(fg=MUTED)
            size_text = f"Download size: {format_data_size(model['size'])}"
            if status["installed"]:
                size_text += f" · Installed size: {format_data_size(status['downloaded'])}"
            elif status["partial_size"]:
                size_text += f" · Partial: {format_data_size(status['partial_size'])}"
            widgets["size_var"].set(size_text)
            widgets["progress"].configure(value=max(0.0, min(100.0, status["progress"])))
            state = status["state"]
            if state in {"downloading", "verifying"}:
                speed = 0.0
                if state == "downloading":
                    stored = self._model_state(mid)
                    speed = float(stored.get("speed", 0.0) or 0.0)
                widgets["speed_var"].set(
                    f"{format_data_size(speed)}/s"
                    if state == "downloading" and speed > 0
                    else ("Hashing…" if state == "verifying" else "")
                )
            else:
                widgets["speed_var"].set("")
            active = state in {"downloading", "verifying"}
            partial = status["partial_size"] > 0
            installed = status["installed"]
            widgets["download"].configure(
                text="Resume Download" if partial and not active else "Download",
                state="disabled" if installed or active else "normal",
            )
            widgets["cancel"].configure(state="normal" if active else "disabled")
            widgets["delete"].configure(
                state="normal"
                if (installed or partial or status["path"]) and not active
                else "disabled"
            )
            selected = False
            if model["kind"] == "whisper_cpp":
                current = str(self.user_settings.get("whisper_cpp_model", "") or "")
                selected = bool(
                    installed
                    and status["path"]
                    and current
                    and os.path.abspath(os.path.expanduser(current))
                    == os.path.abspath(status["path"])
                )
            else:
                selected = installed and self._selected_background_model_id() == mid
            widgets["select"].configure(
                state="normal" if installed and not selected else "disabled",
                text="Selected" if selected else "Select",
            )
            widgets["import"].configure(state="disabled" if active else "normal")
        batch = self._model_batch_state
        if hasattr(self, "_model_batch_var"):
            if batch.get("active"):
                current_name = ""
                if batch.get("current") in MODEL_BY_ID:
                    current_name = MODEL_BY_ID[batch["current"]]["name"]
                self._model_batch_var.set(
                    f"Download All: {batch.get('completed', 0)}/{batch.get('total', 0)} complete"
                    + (f" · current: {current_name}" if current_name else "")
                )
            else:
                self._model_batch_var.set("")
        if hasattr(self, "_model_dep_status_var"):
            self._model_dep_status_var.set(self._model_dependency_summary())

    def _installed_background_models(self):
        installed = []
        for model in BACKGROUND_MODELS:
            path, source = self._installed_model_info(model["id"])
            if path and source != "invalid":
                installed.append((model, path, source))
        return installed

    def _selected_background_model_id(self):
        installed_ids = {
            model["id"] for model, _path, _source in self._installed_background_models()
        }
        selected = str(
            self.user_settings.get("background_model_id", "") or ""
        ).strip()
        if selected in installed_ids:
            return selected
        for model_id in ("u2netp", "u2net", "u2net_human_seg", "isnet-general-use"):
            if model_id in installed_ids:
                return model_id
        return ""

    def _background_model_label(self, model):
        return f"{model['name']} · {format_data_size(model['size'])}"

    def _on_background_model_selected(self, _event=None):
        if self.bg_model_var is None:
            return
        label = self.bg_model_var.get()
        labels = getattr(self, "_background_model_labels", {})
        model_id = labels.get(label)
        if not model_id:
            return
        path, source = self._installed_model_info(model_id)
        if not path or source == "invalid":
            self._set_status("That background removal model is not installed", "error")
            self._refresh_background_controls()
            return
        if self.user_settings.get("background_model_id") != model_id:
            self.user_settings["background_model_id"] = model_id
            self._save_user_settings()
        self._refresh_background_controls()
        self._set_status(
            f"Selected background removal model: {MODEL_BY_ID[model_id]['name']}",
            "ok",
        )

    def _background_job_for_layer(self, layer_id):
        job = self._background_jobs.get(layer_id)
        if not job:
            return None
        cancel_event = job.get("cancel_event")
        if cancel_event is not None and cancel_event.is_set():
            return job
        if job.get("id") is None:
            return None
        return job

    def _refresh_background_controls(self):
        if self.bg_model_var is None or self.bg_model_combo is None:
            return
        layer = self._selected_image_layer()
        installed = self._installed_background_models()
        labels = {}
        for model, _path, _source in installed:
            labels[self._background_model_label(model)] = model["id"]
        self._background_model_labels = labels
        label_list = list(labels)
        selected_id = self._selected_background_model_id()
        selected_label = ""
        if selected_id:
            for label, model_id in labels.items():
                if model_id == selected_id:
                    selected_label = label
                    break
        try:
            self.bg_model_combo.configure(
                values=label_list,
                state="readonly" if label_list else "disabled",
            )
            if self.bg_model_var.get() != selected_label:
                self.bg_model_var.set(selected_label)
        except tk.TclError:
            return
        if layer is None:
            ort = {"available": False}
            dependency_text = (
                "Select an image layer to check background removal models "
                "and ONNX Runtime dependencies."
            )
        else:
            ort = self._detect_onnx_runtime()
            if ort["available"]:
                if installed:
                    model_label = selected_label or "no model selected"
                    dependency_text = (
                        f"CPU ONNX Runtime {ort['version']} ready ({ort['architecture']}). "
                        f"Active model: {model_label}."
                    )
                else:
                    dependency_text = (
                        "ONNX Runtime is ready. No background removal model is installed; "
                        "use Manage Models… to download or import one."
                    )
            else:
                dependency_text = ort["guidance"]
        if self.bg_dependency_var is not None:
            self.bg_dependency_var.set(dependency_text)
        layer_id = layer.get("id") if layer is not None else None
        active_job = (
            self._background_job_for_layer(layer_id) if layer_id else None
        )
        candidate = (
            self._background_candidates.get(layer_id) if layer_id else None
        )
        candidate_path = (
            candidate.get("path", "") if isinstance(candidate, dict) else ""
        )
        has_candidate = bool(candidate_path and os.path.isfile(candidate_path))
        applied_path = ""
        if layer is not None:
            raw_applied = str(layer.get("processed_path", "") or "").strip()
            if raw_applied and os.path.isfile(raw_applied):
                applied_path = raw_applied
        has_applied = bool(applied_path)
        mode = (
            self._background_preview_modes.get(layer_id) if layer_id else None
        )
        if layer is None:
            status_text = "Select an image layer to remove its background."
        elif active_job is not None:
            cancel_event = active_job.get("cancel_event")
            if cancel_event is not None and cancel_event.is_set():
                status_text = "Cancelling background removal…"
            else:
                status_text = str(
                    active_job.get("message", "") or "Running background removal…"
                )
        elif has_candidate:
            status_text = (
                "Result ready — previewing the processed image. "
                "Click Apply Result to keep it, or Restore Original."
            )
        elif has_applied:
            if mode == "original":
                status_text = "Processed image applied; previewing original source."
            else:
                status_text = (
                    "Processed image applied. Preview Original shows the source; "
                    "Restore Original removes the processed asset link."
                )
        else:
            status_text = "Original image active."
        if self.bg_status_var is not None:
            self.bg_status_var.set(status_text)
        model_ready = bool(selected_id and labels)
        can_run = bool(
            layer is not None
            and ort["available"]
            and model_ready
            and active_job is None
        )
        if self.bg_remove_btn is not None:
            self.bg_remove_btn.configure(
                state="normal" if can_run else "disabled"
            )
        if self.bg_cancel_btn is not None:
            self.bg_cancel_btn.configure(
                state="normal" if active_job is not None else "disabled"
            )
        if self.bg_preview_original_btn is not None:
            self.bg_preview_original_btn.configure(
                state="normal"
                if layer is not None and (has_candidate or has_applied)
                else "disabled"
            )
        if self.bg_preview_processed_btn is not None:
            self.bg_preview_processed_btn.configure(
                state="normal"
                if layer is not None and (has_candidate or has_applied)
                else "disabled"
            )
        can_apply = bool(
            layer is not None
            and has_candidate
            and os.path.abspath(candidate_path) != os.path.abspath(applied_path or "")
            and active_job is None
        )
        if self.bg_apply_btn is not None:
            self.bg_apply_btn.configure(
                state="normal" if can_apply else "disabled"
            )
        if self.bg_restore_btn is not None:
            self.bg_restore_btn.configure(
                state="normal" if has_applied and active_job is None else "disabled"
            )
        if self.bg_progress_bar is not None:
            try:
                if active_job is not None:
                    if not self._bg_progress_active:
                        self.bg_progress_bar.configure(mode="indeterminate")
                        self.bg_progress_bar.start(14)
                        self._bg_progress_active = True
                else:
                    if self._bg_progress_active:
                        self.bg_progress_bar.stop()
                        self.bg_progress_bar.configure(mode="determinate")
                        self._bg_progress_active = False
                    self.bg_progress_bar.configure(
                        value=100.0 if (has_candidate or has_applied) else 0.0
                    )
            except tk.TclError:
                self._bg_progress_active = False

    def _render_layers_for_preview(self):
        candidates = self._background_candidates
        modes = self._background_preview_modes
        if not candidates and not modes:
            return self.layers
        rendered = []
        for layer in self.layers:
            layer_id = layer.get("id")
            if layer.get("kind") != "image":
                rendered.append(layer)
                continue
            mode = modes.get(layer_id)
            candidate = candidates.get(layer_id)
            candidate_path = (
                candidate.get("path", "") if isinstance(candidate, dict) else ""
            )
            has_candidate = bool(
                candidate_path and os.path.isfile(candidate_path)
            )
            if mode == "original":
                clone = dict(layer)
                clone["processed_path"] = ""
                rendered.append(clone)
            elif mode == "processed" and has_candidate:
                clone = dict(layer)
                clone["processed_path"] = candidate_path
                rendered.append(clone)
            else:
                rendered.append(layer)
        return rendered

    def _preview_background_result(self, mode):
        layer = self._selected_image_layer()
        if layer is None:
            return
        layer_id = layer["id"]
        candidate = self._background_candidates.get(layer_id)
        candidate_path = (
            candidate.get("path", "") if isinstance(candidate, dict) else ""
        )
        has_candidate = bool(candidate_path and os.path.isfile(candidate_path))
        applied = str(layer.get("processed_path", "") or "").strip()
        has_applied = bool(applied and os.path.isfile(applied))
        if mode == "processed" and not (has_candidate or has_applied):
            self._set_status("No processed background image is available", "normal")
            self._refresh_background_controls()
            return
        if mode == "original" and not (has_candidate or has_applied):
            self._set_status("The original image is already active", "normal")
            self._refresh_background_controls()
            return
        self._background_preview_modes[layer_id] = mode
        self._refresh_background_controls()
        self._request_preview()
        self._set_status(
            f"Previewing {'original' if mode == 'original' else 'processed'} image",
            "normal",
        )

    def _start_background_job_thread(
        self, layer, model, model_path, ort, np_module
    ):
        output_dir = self._processed_asset_directory()
        os.makedirs(output_dir, exist_ok=True)
        safe_layer = re.sub(r"[^A-Za-z0-9_.-]+", "_", layer["id"]) or "image"
        output_name = (
            f"{safe_layer}-{model['id']}-{uuid.uuid4().hex[:10]}.png"
        )
        output_path = os.path.join(output_dir, output_name)
        self.background_job_id += 1
        job_id = self.background_job_id
        cancel_event = threading.Event()
        job = {
            "id": job_id,
            "layer_id": layer["id"],
            "source_path": os.path.abspath(str(layer.get("path", ""))),
            "model_id": model["id"],
            "output_path": output_path,
            "cancel_event": cancel_event,
            "message": f"Running {model['name']} on CPU…",
            "started": time.monotonic(),
        }
        self._background_jobs[layer["id"]] = job
        self._background_preview_modes.pop(layer["id"], None)
        threading.Thread(
            target=self._run_background_removal,
            args=(
                job_id,
                layer["id"],
                job["source_path"],
                model,
                model_path,
                output_path,
                ort["module"],
                np_module,
                cancel_event,
            ),
            daemon=True,
        ).start()
        return job

    def start_background_removal(self):
        layer = self._selected_image_layer()
        if layer is None:
            self._set_status("Select an image layer first", "normal")
            self._refresh_background_controls()
            return
        layer_id = layer["id"]
        if layer_id in self._background_jobs:
            self._set_status("Background removal is already running for this layer", "normal")
            return
        ort = self._detect_onnx_runtime()
        if not ort["available"]:
            self._refresh_background_controls()
            self._show_error("Background removal unavailable", ort["guidance"])
            return
        model_id = self._selected_background_model_id()
        if not model_id:
            self._refresh_background_controls()
            self._show_error(
                "No background removal model",
                "Open the Model Manager with Manage Models… and download or import a background removal model first.",
            )
            return
        model_path, source = self._installed_model_info(model_id)
        if not model_path or source == "invalid":
            self._refresh_background_controls()
            self._set_status(
                "The selected background removal model is missing or invalid",
                "error",
            )
            return
        source_path = str(layer.get("path", "") or "").strip()
        if not source_path or not os.path.isfile(source_path):
            self._refresh_background_controls()
            self._show_error(
                "Image unavailable",
                "The selected image layer's source file could not be found.",
            )
            return
        try:
            job = self._start_background_job_thread(
                layer, MODEL_BY_ID[model_id], model_path, ort, ort["numpy"]
            )
        except Exception as exc:
            self._refresh_background_controls()
            self._show_error("Background removal failed", str(exc))
            return
        self._set_status(
            f"Removing background with {MODEL_BY_ID[model_id]['name']}…",
            "normal",
        )
        self._refresh_background_controls()
        return job

    def cancel_background_removal(self):
        layer = self._selected_image_layer()
        if layer is None:
            return
        job = self._background_jobs.get(layer["id"])
        if job is None:
            return
        cancel_event = job.get("cancel_event")
        if cancel_event is not None:
            cancel_event.set()
        job["message"] = "Cancelling background removal…"
        self._refresh_background_controls()

    def _run_background_removal(
        self,
        job_id,
        layer_id,
        source_path,
        model,
        model_path,
        output_path,
        ort_module,
        np_module,
        cancel_event,
    ):
        tmp_path = ""
        started = time.monotonic()
        try:
            def check_cancel():
                if cancel_event.is_set():
                    raise _BackgroundRemovalCancelled()

            check_cancel()
            self.ui_queue.put(
                (
                    "background_progress",
                    job_id,
                    layer_id,
                    "Opening source image…",
                )
            )
            with Image.open(source_path) as opened:
                opened.load()
                original = opened.convert("RGBA")
            check_cancel()
            self.ui_queue.put(
                (
                    "background_progress",
                    job_id,
                    layer_id,
                    f"Loading {model['name']} model…",
                )
            )
            session_started = time.perf_counter()
            session = ort_module.InferenceSession(
                model_path, providers=["CPUExecutionProvider"]
            )
            session_seconds = time.perf_counter() - session_started
            check_cancel()
            self.ui_queue.put(
                (
                    "background_progress",
                    job_id,
                    layer_id,
                    f"Running {model['name']} inference on CPU…",
                )
            )
            mask, stats = segment_foreground_mask(
                original, session, np_module, model["profile"]
            )
            check_cancel()
            result_image = original.copy()
            result_image.putalpha(
                ImageChops.multiply(original.getchannel("A"), mask)
            )
            self.ui_queue.put(
                (
                    "background_progress",
                    job_id,
                    layer_id,
                    "Writing transparent PNG output…",
                )
            )
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            tmp_path = (
                output_path + f".{uuid.uuid4().hex[:10]}.tmp.png"
            )
            result_image.save(tmp_path, "PNG")
            check_cancel()
            os.replace(tmp_path, output_path)
            tmp_path = ""
            if cancel_event.is_set():
                try:
                    if os.path.isfile(output_path):
                        os.remove(output_path)
                except OSError:
                    pass
                raise _BackgroundRemovalCancelled()
            self.ui_queue.put(
                (
                    "background_done",
                    job_id,
                    layer_id,
                    {
                        "ok": True,
                        "output_path": output_path,
                        "model_id": model["id"],
                        "source_path": os.path.abspath(source_path),
                        "width": result_image.width,
                        "height": result_image.height,
                        "total_seconds": time.monotonic() - started,
                        "session_seconds": session_seconds,
                        "inference_seconds": stats.get("inference_seconds", 0.0),
                        "input_size": stats.get("input_size", 0),
                        "output_bytes": os.path.getsize(output_path),
                    },
                )
            )
        except _BackgroundRemovalCancelled:
            if tmp_path:
                try:
                    if os.path.isfile(tmp_path):
                        os.remove(tmp_path)
                except OSError:
                    pass
            try:
                if os.path.isfile(output_path):
                    os.remove(output_path)
            except OSError:
                pass
            self.ui_queue.put(
                ("background_done", job_id, layer_id, {"cancelled": True})
            )
        except Exception as exc:
            if tmp_path:
                try:
                    if os.path.isfile(tmp_path):
                        os.remove(tmp_path)
                except OSError:
                    pass
            self.ui_queue.put(
                ("background_done", job_id, layer_id, {"error": str(exc)})
            )

    def _on_background_progress(self, job_id, layer_id, message):
        job = self._background_jobs.get(layer_id)
        if job is None or job.get("id") != job_id:
            return
        job["message"] = message
        layer = self._selected_image_layer()
        if (
            layer is not None
            and layer.get("id") == layer_id
            and self.bg_status_var is not None
        ):
            cancel_event = job.get("cancel_event")
            if cancel_event is not None and cancel_event.is_set():
                self.bg_status_var.set("Cancelling background removal…")
            else:
                self.bg_status_var.set(message)

    def _on_background_done(self, job_id, layer_id, result):
        job = self._background_jobs.get(layer_id)
        if job is None or job.get("id") != job_id:
            return
        self._background_jobs.pop(layer_id, None)
        layer = self._find_layer(layer_id)
        if result.get("cancelled"):
            self._set_status("Background removal cancelled", "normal")
            self._refresh_background_controls()
            if self.bg_status_var is not None:
                self.bg_status_var.set("Background removal cancelled.")
            return
        error = result.get("error")
        if error:
            self._set_status(f"Background removal failed: {error}", "error")
            self._refresh_background_controls()
            if self.bg_status_var is not None:
                self.bg_status_var.set(f"Background removal failed: {error}")
            if layer is not None:
                self._show_error("Background removal failed", str(error))
            return
        output_path = str(result.get("output_path", "") or "")
        if layer is None or layer.get("kind") != "image":
            try:
                if output_path and os.path.isfile(output_path):
                    os.remove(output_path)
            except OSError:
                pass
            self._set_status(
                "Background removal finished, but the image layer no longer exists",
                "normal",
            )
            self._refresh_background_controls()
            return
        current_source = os.path.abspath(str(layer.get("path", "") or ""))
        if current_source != result.get("source_path"):
            try:
                if output_path and os.path.isfile(output_path):
                    os.remove(output_path)
            except OSError:
                pass
            self._set_status(
                "Background removal discarded because the layer image changed",
                "normal",
            )
            self._refresh_background_controls()
            return
        old_candidate = self._background_candidates.get(layer_id)
        old_path = (
            old_candidate.get("path", "")
            if isinstance(old_candidate, dict)
            else ""
        )
        self._background_candidates[layer_id] = {
            "path": output_path,
            "model_id": result.get("model_id", ""),
            "total_seconds": float(result.get("total_seconds", 0.0)),
            "inference_seconds": float(result.get("inference_seconds", 0.0)),
            "session_seconds": float(result.get("session_seconds", 0.0)),
            "width": int(result.get("width", 0)),
            "height": int(result.get("height", 0)),
        }
        if (
            old_path
            and os.path.abspath(old_path) != os.path.abspath(output_path)
            and os.path.abspath(old_path)
            != os.path.abspath(str(layer.get("processed_path", "") or ""))
            and os.path.isfile(old_path)
        ):
            try:
                os.remove(old_path)
            except OSError:
                pass
        self._background_preview_modes[layer_id] = "processed"
        self._refresh_image_path_label(layer)
        self._refresh_background_controls()
        self._request_preview()
        self._set_status(
            f"Background removed with {MODEL_BY_ID.get(result.get('model_id', ''), {}).get('name', 'model')} "
            f"in {float(result.get('total_seconds', 0.0)):.2f}s "
            f"(inference {float(result.get('inference_seconds', 0.0)):.2f}s)",
            "ok",
        )

    def apply_background_result(self):
        layer = self._selected_image_layer()
        if layer is None:
            return
        layer_id = layer["id"]
        candidate = self._background_candidates.get(layer_id)
        candidate_path = (
            candidate.get("path", "") if isinstance(candidate, dict) else ""
        )
        if not candidate_path or not os.path.isfile(candidate_path):
            self._set_status("No background removal result to apply", "normal")
            self._refresh_background_controls()
            return
        if os.path.abspath(str(layer.get("processed_path", "") or "")) == os.path.abspath(candidate_path):
            self._set_status("Processed image is already applied", "normal")
            return
        self._record_history()
        layer["processed_path"] = candidate_path
        self._background_candidates.pop(layer_id, None)
        self._background_preview_modes.pop(layer_id, None)
        self._refresh_image_path_label(layer)
        self._refresh_background_controls()
        self._request_preview()
        self._set_status(
            "Background removal applied to the image layer", "ok"
        )

    def restore_original_image(self):
        layer = self._selected_image_layer()
        if layer is None:
            return
        layer_id = layer["id"]
        applied = str(layer.get("processed_path", "") or "").strip()
        if not applied:
            self._set_status("This image layer already uses the original source", "normal")
            self._refresh_background_controls()
            return
        self._record_history()
        layer["processed_path"] = ""
        self._background_candidates.pop(layer_id, None)
        self._background_preview_modes.pop(layer_id, None)
        self._refresh_image_path_label(layer)
        self._refresh_background_controls()
        self._request_preview()
        self._set_status("Restored the original image for this layer", "ok")

    def _refresh_image_path_label(self, layer):
        if self.image_path_var is None or layer is None:
            return
        try:
            path = str(layer.get("path", ""))
            label = Path(path).name or path
            if path and not os.path.isfile(path):
                label = f"{label} (missing)"
            if str(layer.get("processed_path", "") or "").strip():
                label = f"{label} · background removed"
            self.image_path_var.set(label)
        except tk.TclError:
            pass

    def _detect_python_whisper_backends(self):
        found = []
        for module_name, backend in (
            ("faster_whisper", "faster-whisper"),
            ("whisper", "openai-whisper"),
        ):
            try:
                if importlib.util.find_spec(module_name) is not None:
                    found.append(backend)
            except Exception:
                continue
        return found

    def _executable_ready(self, path):
        if not path or not os.path.isfile(path):
            return False
        if os.name == "nt":
            return True
        return os.access(path, os.X_OK)

    def _whisper_cpp_executable_path(self):
        configured = str(
            self.user_settings.get("whisper_cpp_executable", "") or ""
        ).strip()
        if configured:
            return os.path.abspath(os.path.expanduser(configured))
        env_path = str(os.environ.get("TITLEGUI_WHISPER_CLI", "") or "").strip()
        if env_path:
            return os.path.abspath(os.path.expanduser(env_path))
        for name in ("whisper-cli", "whisper-cli.exe"):
            found = shutil.which(name)
            if found:
                return os.path.abspath(found)
        for candidate in (
            "/opt/homebrew/bin/whisper-cli",
            "/usr/local/bin/whisper-cli",
            os.path.expanduser("~/.local/bin/whisper-cli"),
        ):
            if os.path.isfile(candidate):
                return os.path.abspath(candidate)
        return ""

    def _whisper_cpp_model_path(self):
        configured = str(self.user_settings.get("whisper_cpp_model", "") or "").strip()
        if configured:
            return os.path.abspath(os.path.expanduser(configured))
        env_path = str(os.environ.get("TITLEGUI_WHISPER_MODEL", "") or "").strip()
        if env_path:
            return os.path.abspath(os.path.expanduser(env_path))
        return ""

    def _whisper_cpp_status_lines(self, exec_path, model_path):
        if not exec_path:
            exec_line = "Missing executable — whisper-cli not found and no path configured."
        elif not os.path.isfile(exec_path):
            exec_line = f"Missing executable — not found: {exec_path}"
        elif not self._executable_ready(exec_path):
            exec_line = f"Executable not runnable — permission denied: {exec_path}"
        else:
            exec_line = f"Executable found: {exec_path}"
        if not model_path:
            model_line = "Missing GGML model — no model file selected."
        elif not os.path.isfile(model_path):
            model_line = f"Missing GGML model — file not found: {model_path}"
        else:
            model_line = f"GGML model found: {model_path}"
        return exec_line, model_line

    def _whisper_status_text(self):
        backend = self.whisper_backend
        if backend == "whisper.cpp":
            return (
                "Local backend ready: whisper.cpp · model "
                f"{os.path.basename(self.whisper_cpp_model_path)}"
            )
        if backend:
            return (
                f"Local backend ready: {backend}. Optional lyrics can guide spelling."
            )
        preference = str(
            self.user_settings.get("transcription_backend", "auto") or "auto"
        )
        exec_line, model_line = self._whisper_cpp_status_lines(
            self.whisper_cpp_exec_path, self.whisper_cpp_model_path
        )
        parts = []
        if preference == "whisper.cpp" or not self.python_whisper_backends:
            if not self.whisper_cpp_exec_ok:
                parts.append(exec_line)
            if not self.whisper_cpp_model_ok:
                parts.append(model_line)
        if preference in {"faster-whisper", "openai-whisper"}:
            if preference not in self.python_whisper_backends:
                parts.append(f"Preferred Python backend not installed: {preference}.")
        if not parts:
            parts.append("No local Whisper backend ready.")
        if not self.python_whisper_backends:
            parts.append(
                "Install faster-whisper/openai-whisper or configure Whisper.cpp above."
            )
        return " ".join(parts)

    def _refresh_whisper_backend_state(self):
        self.python_whisper_backends = self._detect_python_whisper_backends()
        exec_path = self._whisper_cpp_executable_path()
        model_path = self._whisper_cpp_model_path()
        self.whisper_cpp_exec_path = exec_path
        self.whisper_cpp_model_path = model_path
        self.whisper_cpp_exec_ok = self._executable_ready(exec_path)
        self.whisper_cpp_model_ok = bool(model_path and os.path.isfile(model_path))
        preference = str(
            self.user_settings.get("transcription_backend", "auto") or "auto"
        ).strip()
        backend = None
        if preference == "whisper.cpp":
            if self.whisper_cpp_exec_ok and self.whisper_cpp_model_ok:
                backend = "whisper.cpp"
        elif preference in {"faster-whisper", "openai-whisper"}:
            if preference in self.python_whisper_backends:
                backend = preference
        else:
            if self.python_whisper_backends:
                backend = self.python_whisper_backends[0]
            elif self.whisper_cpp_exec_ok and self.whisper_cpp_model_ok:
                backend = "whisper.cpp"
        self.whisper_backend = backend
        if self.auto_subtitles_btn is not None:
            try:
                self.auto_subtitles_btn.configure(
                    state="normal" if backend else "disabled"
                )
            except tk.TclError:
                pass
        if self.whisper_hint_var is not None:
            self.whisper_hint_var.set(self._whisper_status_text())
        return backend

    def whisper_cpp_setup_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Whisper.cpp Setup")
        dialog.configure(bg=BG)
        dialog.transient(self.root)
        dialog.geometry("700x500")
        body = ttk.Frame(dialog, style="Panel.TFrame", padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(
            body, text="WHISPER.CPP LOCAL TRANSCRIPTION", style="SectionLight.TLabel"
        ).pack(anchor="w")
        ttk.Label(
            body,
            text="Uses a locally installed whisper-cli executable and an existing GGML model file. No models are downloaded and no dependencies are installed automatically.",
            style="Hint.TLabel",
            wraplength=650,
            justify="left",
        ).pack(anchor="w", pady=(6, 10))
        backend_options = ["auto"] + list(self.python_whisper_backends)
        if "whisper.cpp" not in backend_options:
            backend_options.append("whisper.cpp")
        current_pref = str(
            self.user_settings.get("transcription_backend", "auto") or "auto"
        )
        if current_pref not in backend_options:
            backend_options.append(current_pref)
        pref_var = tk.StringVar(value=current_pref)
        exec_var = tk.StringVar(value=self.whisper_cpp_exec_path)
        model_var = tk.StringVar(value=self.whisper_cpp_model_path)
        pref_row = ttk.Frame(body, style="Panel.TFrame")
        pref_row.pack(fill="x", pady=4)
        ttk.Label(
            pref_row, text="Preferred backend", style="PanelMuted.TLabel", width=18, anchor="w"
        ).pack(side="left")
        ttk.Combobox(
            pref_row,
            textvariable=pref_var,
            values=backend_options,
            state="readonly",
            style="Dark.TCombobox",
            width=22,
        ).pack(side="left")
        ttk.Label(
            pref_row,
            text="Auto prefers installed Python Whisper, else whisper.cpp.",
            style="Hint.TLabel",
        ).pack(side="left", padx=(8, 0))
        ttk.Label(body, text="whisper-cli executable", style="PanelMuted.TLabel").pack(
            anchor="w", pady=(8, 2)
        )
        exec_row = ttk.Frame(body, style="Panel.TFrame")
        exec_row.pack(fill="x")
        ttk.Entry(exec_row, textvariable=exec_var, style="Dark.TEntry").pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(
            exec_row, text="Browse…", style="Small.TButton", command=lambda: browse_exec()
        ).pack(side="left", padx=(6, 0))
        exec_status = tk.StringVar(value="")
        exec_status_label = tk.Label(
            body,
            textvariable=exec_status,
            bg=PANEL,
            fg=MUTED,
            font=self.f_small,
            anchor="w",
            justify="left",
            wraplength=650,
        )
        exec_status_label.pack(fill="x", pady=(2, 8))
        ttk.Label(body, text="GGML model file (existing .bin / .gguf)", style="PanelMuted.TLabel").pack(
            anchor="w", pady=(4, 2)
        )
        model_row = ttk.Frame(body, style="Panel.TFrame")
        model_row.pack(fill="x")
        ttk.Entry(model_row, textvariable=model_var, style="Dark.TEntry").pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(
            model_row, text="Browse…", style="Small.TButton", command=lambda: browse_model()
        ).pack(side="left", padx=(6, 0))
        model_status = tk.StringVar(value="")
        model_status_label = tk.Label(
            body,
            textvariable=model_status,
            bg=PANEL,
            fg=MUTED,
            font=self.f_small,
            anchor="w",
            justify="left",
            wraplength=650,
        )
        model_status_label.pack(fill="x", pady=(2, 8))

        def update_status(*_args):
            exec_path = os.path.abspath(os.path.expanduser(exec_var.get().strip())) if exec_var.get().strip() else ""
            model_path = os.path.abspath(os.path.expanduser(model_var.get().strip())) if model_var.get().strip() else ""
            exec_line, model_line = self._whisper_cpp_status_lines(exec_path, model_path)
            exec_status.set(exec_line)
            exec_status_label.configure(
                fg=OK if self._executable_ready(exec_path) else ERROR
            )
            model_status.set(model_line)
            model_status_label.configure(
                fg=OK if model_path and os.path.isfile(model_path) else ERROR
            )

        def browse_exec():
            folder = os.path.dirname(exec_var.get().strip()) if exec_var.get().strip() else self._default_dialog_dir("whisper_cli")
            path = self._ask_open_file(
                "Select whisper-cli executable",
                purpose="whisper_cli",
                initialdir=folder if os.path.isdir(folder) else None,
                filetypes=[("All files", "*.*")],
            )
            if path:
                exec_var.set(path)
                update_status()

        def browse_model():
            folder = os.path.dirname(model_var.get().strip()) if model_var.get().strip() else self._default_dialog_dir("whisper_model")
            path = self._ask_open_file(
                "Select existing GGML model",
                purpose="whisper_model",
                initialdir=folder if os.path.isdir(folder) else None,
                filetypes=[("GGML / GGUF models", "*.bin *.gguf"), ("All files", "*.*")],
            )
            if path:
                model_var.set(path)
                update_status()

        def save():
            exec_path = exec_var.get().strip()
            model_path = model_var.get().strip()
            self.user_settings["whisper_cpp_executable"] = (
                os.path.abspath(os.path.expanduser(exec_path)) if exec_path else ""
            )
            self.user_settings["whisper_cpp_model"] = (
                os.path.abspath(os.path.expanduser(model_path)) if model_path else ""
            )
            self.user_settings["transcription_backend"] = pref_var.get() or "auto"
            self._save_user_settings()
            self._refresh_whisper_backend_state()
            self._set_status(self._whisper_status_text(), "ok" if self.whisper_backend else "error")
            dialog.destroy()

        exec_var.trace_add("write", update_status)
        model_var.trace_add("write", update_status)
        update_status()
        button_row = ttk.Frame(body, style="Panel.TFrame")
        button_row.pack(fill="x", pady=(12, 0))
        ttk.Button(
            button_row,
            text="Model Manager…",
            style="Small.TButton",
            command=self.open_model_manager,
        ).pack(side="left")
        ttk.Button(
            button_row, text="Cancel", style="Small.TButton", command=dialog.destroy
        ).pack(side="right")
        ttk.Button(
            button_row, text="Save", style="Accent.TButton", command=save
        ).pack(side="right", padx=(0, 8))

    def auto_subtitles_dialog(self):
        if not self.whisper_backend:
            self._set_status(
                self._whisper_status_text(), "normal"
            )
            return
        if self.media_kind != "video" or not self.media_path:
            self._show_error(
                "No video loaded",
                "Open a video in Video Overlay Mode before running auto-subtitles.",
            )
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Auto-Subtitles (Local Whisper)")
        dialog.configure(bg=BG)
        dialog.transient(self.root)
        dialog.geometry("640x460")
        body = ttk.Frame(dialog, style="Panel.TFrame", padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(
            body, text="AUTO-SUBTITLES (LOCAL WHISPER)", style="SectionLight.TLabel"
        ).pack(anchor="w")
        ttk.Label(
            body,
            text=f"Backend: {self.whisper_backend}",
            style="Hint.TLabel",
        ).pack(anchor="w", pady=(3, 0))
        ttk.Label(
            body,
            text="Known lyrics (optional) — paste ground-truth lyrics to guide spelling and names. Whisper still determines timestamps from the audio.",
            style="Hint.TLabel",
            wraplength=590,
            justify="left",
        ).pack(anchor="w", pady=(6, 6))
        lyrics_box = tk.Text(
            body,
            height=11,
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
        lyrics_box.pack(fill="both", expand=True, pady=(0, 10))
        model_row = ttk.Frame(body, style="Panel.TFrame")
        model_row.pack(fill="x", pady=(0, 10))
        if self.whisper_backend == "whisper.cpp":
            model_var = tk.StringVar(
                value=os.path.basename(self.whisper_cpp_model_path or "GGML model")
            )
            ttk.Label(
                model_row, text="GGML model", style="PanelMuted.TLabel"
            ).pack(side="left", padx=(0, 8))
            ttk.Label(
                model_row,
                text=f"{model_var.get()} — change it in Whisper.cpp Setup…",
                style="Hint.TLabel",
            ).pack(side="left")
        else:
            ttk.Label(model_row, text="Model", style="PanelMuted.TLabel").pack(
                side="left", padx=(0, 8)
            )
            model_var = tk.StringVar(value="small")
            ttk.Combobox(
                model_row,
                textvariable=model_var,
                values=["small", "medium"],
                state="readonly",
                style="Dark.TCombobox",
                width=12,
            ).pack(side="left")
            ttk.Label(
                model_row,
                text="GPU is used when available, otherwise CPU.",
                style="Hint.TLabel",
            ).pack(side="left", padx=(10, 0))
        button_row = ttk.Frame(body, style="Panel.TFrame")
        button_row.pack(fill="x")
        ttk.Button(
            button_row, text="Cancel", style="Small.TButton", command=dialog.destroy
        ).pack(side="right")
        def start():
            lyrics = lyrics_box.get("1.0", "end-1c").strip()
            model_size = model_var.get() or "small"
            dialog.destroy()
            self.start_auto_subtitles(lyrics, model_size)
        ttk.Button(
            button_row,
            text="Transcribe Locally",
            style="Accent.TButton",
            command=start,
        ).pack(side="right", padx=(0, 8))
        lyrics_box.focus_set()

    def start_auto_subtitles(self, lyrics="", model_size="small"):
        backend = self.whisper_backend
        if not backend:
            self._set_status(self._whisper_status_text(), "error")
            return
        if backend == "whisper.cpp" and not (
            self.whisper_cpp_exec_ok and self.whisper_cpp_model_ok
        ):
            self._show_error(
                "Whisper.cpp not ready", self._whisper_status_text()
            )
            return
        if self.media_kind != "video" or not self.media_path:
            self._set_status("Open a video before running auto-subtitles", "normal")
            return
        self.subtitle_job_id += 1
        job_id = self.subtitle_job_id
        path = self.media_path
        if backend == "whisper.cpp":
            backend_label = (
                f"whisper.cpp ({os.path.basename(self.whisper_cpp_model_path)})"
            )
        else:
            backend_label = f"{backend} ({model_size})"
        self._set_status(
            f"Transcribing audio locally with {backend_label}…",
            "normal",
        )

        def work():
            try:
                segments = self._transcribe_audio(path, lyrics, model_size)
                self.ui_queue.put(("subtitles", job_id, segments, None))
            except Exception as exc:
                self.ui_queue.put(("subtitles", job_id, None, str(exc)))

        threading.Thread(target=work, daemon=True).start()

    def _transcribe_audio(self, video_path, lyrics, model_size):
        os.makedirs(os.path.join(self.tmp_root, "subtitles"), exist_ok=True)
        wav = os.path.join(
            self.tmp_root, "subtitles", f"audio-{uuid.uuid4().hex}.wav"
        )
        try:
            cmd = [
                tool_path("ffmpeg"),
                "-hide_banner",
                "-loglevel",
                "error",
                "-nostdin",
                "-y",
                "-i",
                video_path,
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-c:a",
                "pcm_s16le",
                wav,
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0 or not os.path.isfile(wav):
                lines = (result.stderr or "").strip().splitlines()
                raise RuntimeError(
                    lines[-1] if lines else "Could not extract audio for transcription"
                )
            prompt = lyrics.strip() if lyrics and lyrics.strip() else None
            if self.whisper_backend == "whisper.cpp":
                return self._transcribe_audio_whisper_cpp(wav, prompt)
            try:
                from faster_whisper import WhisperModel

                last_error = None
                for device, compute_type in (("cuda", "float16"), ("cpu", "int8")):
                    try:
                        model = WhisperModel(
                            model_size, device=device, compute_type=compute_type
                        )
                        raw_segments, _info = model.transcribe(
                            wav,
                            beam_size=5,
                            initial_prompt=prompt,
                            word_timestamps=True,
                        )
                        results = []
                        for segment in raw_segments:
                            text = " ".join(str(segment.text).split())
                            words = list(getattr(segment, "words", []) or [])
                            seg_start = words[0].start if words else segment.start
                            seg_end = words[-1].end if words else segment.end
                            if text:
                                results.append(
                                    {
                                        "start": max(0.0, float(seg_start)),
                                        "end": float(seg_end),
                                        "text": text,
                                    }
                                )
                        return results
                    except Exception as exc:
                        last_error = exc
                raise last_error or RuntimeError("faster-whisper failed")
            except ImportError:
                import whisper

                model = whisper.load_model(model_size)
                result = model.transcribe(
                    wav, initial_prompt=prompt, word_timestamps=True
                )
                results = []
                for segment in result.get("segments", []):
                    text = " ".join(str(segment.get("text", "")).split())
                    words = segment.get("words") or []
                    seg_start = words[0].get("start", segment.get("start", 0)) if words else segment.get("start", 0)
                    seg_end = words[-1].get("end", segment.get("end", 0)) if words else segment.get("end", 0)
                    if text:
                        results.append(
                            {
                                "start": max(0.0, float(seg_start)),
                                "end": float(seg_end),
                                "text": text,
                            }
                        )
                return results
        finally:
            try:
                if os.path.exists(wav):
                    os.remove(wav)
            except OSError:
                pass

    def _parse_whisper_cpp_timestamp(self, value):
        if isinstance(value, (int, float)):
            return float(value)
        text = str(value or "").strip().replace(",", ".")
        parts = text.split(":")
        try:
            if len(parts) == 3:
                return float(parts[0]) * 3600.0 + float(parts[1]) * 60.0 + float(parts[2])
            if len(parts) == 2:
                return float(parts[0]) * 60.0 + float(parts[1])
            return float(text)
        except (TypeError, ValueError):
            return 0.0

    def _transcribe_audio_whisper_cpp(self, wav_path, prompt):
        if not self.whisper_cpp_exec_ok or not self.whisper_cpp_exec_path:
            raise RuntimeError(
                "Missing whisper.cpp executable — configure whisper-cli in Whisper.cpp Setup."
            )
        if not self.whisper_cpp_model_ok or not self.whisper_cpp_model_path:
            raise RuntimeError(
                "Missing GGML model — select an existing local GGML model file in Whisper.cpp Setup."
            )
        exec_path = self.whisper_cpp_exec_path
        model_path = self.whisper_cpp_model_path
        prefix = os.path.join(
            self.tmp_root, "subtitles", f"whispercpp-{uuid.uuid4().hex}"
        )
        json_path = prefix + ".json"
        base_args = [exec_path, "-m", model_path, "-f", wav_path]
        if prompt:
            base_args += ["--prompt", str(prompt)]
        variants = [
            base_args + ["--output-json", "--output-file", prefix],
            base_args + ["-oj", "-of", prefix],
        ]
        last_result = None
        try:
            for index, command in enumerate(variants):
                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    timeout=3600,
                )
                last_result = result
                if result.returncode == 0 and os.path.isfile(json_path):
                    break
                error_text = (result.stderr or result.stdout or "").lower()
                option_error = any(
                    token in error_text
                    for token in (
                        "unknown option",
                        "invalid option",
                        "unrecognized",
                        "unexpected argument",
                        "invalid argument",
                    )
                )
                if index == 0 and (
                    option_error
                    or (result.returncode == 0 and not os.path.isfile(json_path))
                ):
                    continue
                lines = (result.stderr or result.stdout or "").strip().splitlines()
                raise RuntimeError(
                    lines[-1]
                    if lines
                    else f"whisper-cli failed with exit code {result.returncode}"
                )
            if not os.path.isfile(json_path):
                if last_result is not None and last_result.returncode == 0:
                    raise RuntimeError(
                        "whisper-cli completed but did not create JSON output."
                    )
                raise RuntimeError("whisper-cli did not produce a transcription.")
            with open(json_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                raw_segments = data.get("transcription")
                if raw_segments is None:
                    raw_segments = data.get("segments", [])
            elif isinstance(data, list):
                raw_segments = data
            else:
                raw_segments = []
            results = []
            for segment in raw_segments or []:
                if not isinstance(segment, dict):
                    continue
                text = str(segment.get("text", "")).strip()
                if not text:
                    continue
                start = None
                end = None
                offsets = segment.get("offsets")
                if isinstance(offsets, dict):
                    if "from" in offsets and "to" in offsets:
                        try:
                            start = float(offsets["from"]) / 1000.0
                            end = float(offsets["to"]) / 1000.0
                        except (TypeError, ValueError):
                            start = end = None
                if start is None or end is None:
                    timestamps = segment.get("timestamps")
                    if isinstance(timestamps, dict):
                        start = self._parse_whisper_cpp_timestamp(
                            timestamps.get("from", 0)
                        )
                        end = self._parse_whisper_cpp_timestamp(
                            timestamps.get("to", start + 0.1)
                        )
                if start is None:
                    start = self._parse_whisper_cpp_timestamp(segment.get("start", 0))
                if end is None:
                    end = self._parse_whisper_cpp_timestamp(
                        segment.get("end", float(start) + 0.1)
                    )
                start = max(0.0, float(start))
                end = float(end)
                if end <= start:
                    end = start + 0.1
                results.append({"start": start, "end": end, "text": text})
            return results
        finally:
            for path in (json_path,):
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except OSError:
                    pass

    def _on_subtitles_event(self, job_id, segments, error):
        if job_id != self.subtitle_job_id:
            return
        if error:
            self._set_status(f"Auto-subtitles failed: {error}", "error")
            messagebox.showerror(
                "Auto-subtitles failed",
                f"Could not transcribe video audio:\n{error}",
                parent=self.root,
            )
            return
        if not segments:
            self._set_status("No speech segments detected by local Whisper", "normal")
            return
        self._add_subtitle_cues(segments, self.whisper_backend or "local Whisper")

    def export_png(self):
        self._on_layer_text_changed()
        if self.base_full is None:
            self._set_status("Nothing to export yet — open an image or select a video frame", "normal")
            return
        if not self.media_path:
            return
        target = self._ask_save_file(
            "Export titled PNG",
            purpose="export_png",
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
        layers = [dict(layer) for layer in self.layers]
        order = list(self.stack_order)
        fmt = self.current_fmt
        self._set_export_enabled(False)
        self._set_status(f"Exporting {Path(target).name}…", "normal")

        def work():
            try:
                rendered = render_title(
                    base, state, fmt, 1.0, layers=layers, order=order
                )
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
        for job in list(self._background_jobs.values()):
            cancel_event = job.get("cancel_event")
            if cancel_event is not None:
                cancel_event.set()
        for attr in (
            "_poll_after",
            "_preview_after",
            "_rail_after",
            "_timeline_after",
            "_play_preview_after",
        ):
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

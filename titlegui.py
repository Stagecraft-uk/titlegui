#!/usr/bin/env python3
import copy
import array
import ctypes.util
import difflib
import fnmatch
import glob
import hashlib
import platform
import importlib.util
import io
import json
import re
import math
import os
import queue
import socket
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import urllib.parse
import uuid
from collections import deque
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

__version__ = "1.4.0"

CANVAS = {
    "portrait": (1080, 1920),
    "landscape": (1920, 1080),
    "hd": (1280, 720),
    "full_hd": (1920, 1080),
    "2k": (2048, 1080),
    "1440p": (2560, 1440),
    "4k": (3840, 2160),
    "8k": (7680, 4320),
    "square": (1080, 1080),
}
ORIENT_LABEL = {
    "portrait": "9:16",
    "landscape": "16:9",
    "hd": "HD 16:9",
    "full_hd": "Full HD 16:9",
    "2k": "2K DCI",
    "1440p": "1440p 16:9",
    "4k": "4K UHD",
    "8k": "8K UHD",
    "square": "1:1",
}
CANVAS_REFERENCE = {"portrait": (1080, 1920), "landscape": (1920, 1080)}
PRESET_SIZE_TO_CODE = {
    (1280, 720): "hd",
    (1920, 1080): "full_hd",
    (2048, 1080): "2k",
    (2560, 1440): "1440p",
    (3840, 2160): "4k",
    (7680, 4320): "8k",
    (1080, 1920): "portrait",
    (1080, 1080): "square",
}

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


BUNDLED_FONTCONFIG_XML = """<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <dir>/usr/share/fonts</dir>
  <dir>/usr/local/share/fonts</dir>
  <dir>~/.local/share/fonts</dir>
  <dir>~/.fonts</dir>
  <match target="pattern">
    <test qual="any" name="family"><string>sans-serif</string></test>
    <edit name="family" mode="assign" binding="strong"><string>Noto Sans</string></edit>
  </match>
  <match target="pattern">
    <test qual="any" name="family"><string>serif</string></test>
    <edit name="family" mode="assign" binding="strong"><string>Noto Serif</string></edit>
  </match>
  <match target="pattern">
    <test qual="any" name="family"><string>monospace</string></test>
    <edit name="family" mode="assign" binding="strong"><string>Noto Sans Mono</string></edit>
  </match>
</fontconfig>
"""


def configure_bundled_fontconfig():
    if not getattr(sys, "frozen", False) or not sys.platform.startswith("linux"):
        return
    if str(env_compat("SKIP_FONTCONFIG_CONFIG", "") or "").strip().lower() in {
        "1", "true", "yes", "on",
    }:
        return
    try:
        target = os.path.join(app_data_directory(), "fontconfig", "fonts.conf")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        existing = ""
        try:
            with open(target, "r", encoding="utf-8") as handle:
                existing = handle.read()
        except OSError:
            pass
        if existing != BUNDLED_FONTCONFIG_XML:
            tmp = target + f".{uuid.uuid4().hex}.tmp"
            with open(tmp, "w", encoding="utf-8") as handle:
                handle.write(BUNDLED_FONTCONFIG_XML)
            os.replace(tmp, target)
        os.environ["FONTCONFIG_FILE"] = target
    except Exception:
        pass


def env_compat(name, default=None):
    for prefix in ("TITLER_", "TITLEGUI_"):
        value = os.environ.get(prefix + name)
        if value is not None:
            return value
    return default


def app_data_directory():
    override = env_compat("DATA_DIR")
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
    ("HD (1280×720)", "hd"),
    ("Full HD (1920×1080)", "full_hd"),
    ("2K DCI (2048×1080)", "2k"),
    ("1440p (2560×1440)", "1440p"),
    ("4K UHD (3840×2160)", "4k"),
    ("8K UHD (7680×4320)", "8k"),
    ("9:16 Portrait (1080×1920)", "portrait"),
    ("16:9 Landscape (1920×1080)", "landscape"),
    ("Square 1:1 (1080×1080)", "square"),
    ("Custom dimensions…", "custom"),
]
FMT_BY_LABEL = dict(FMT_OPTIONS)
FMT_LABEL_BY_CODE = {code: label for label, code in FMT_OPTIONS}


def ratio_label(width, height):
    width = max(1, int(width))
    height = max(1, int(height))
    divisor = math.gcd(width, height) or 1
    return f"{width // divisor}:{height // divisor}"


def register_canvas_size(width, height, label=None):
    width = max(16, int(width))
    height = max(16, int(height))
    code = PRESET_SIZE_TO_CODE.get((width, height))
    if code is None:
        code = f"size_{width}x{height}"
        if code not in CANVAS:
            CANVAS[code] = (width, height)
            ORIENT_LABEL[code] = label or ratio_label(width, height)
    return code


def canvas_code_for_size(width, height):
    if not width or not height:
        return "portrait"
    return register_canvas_size(width, height)


def canvas_base_orientation(fmt):
    width, height = CANVAS[fmt]
    return "portrait" if height > width else "landscape"


def safe_zone_geometry(width, height, include_platform=True):
    width = max(1.0, float(width))
    height = max(1.0, float(height))
    geometry = {
        "title_safe": (
            width * 0.05,
            height * 0.05,
            width * 0.95,
            height * 0.95,
        ),
        "action_safe": (
            width * 0.025,
            height * 0.025,
            width * 0.975,
            height * 0.975,
        ),
        "platform": [],
    }
    if not include_platform:
        return geometry
    if height > width:
        geometry["platform"] = [
            ("SHORTS TOP UI", (0.0, 0.0, 1.0, 0.12), "top"),
            ("SHORTS CAPTION / NAV", (0.0, 0.78, 1.0, 1.0), "bottom"),
            ("ACTIONS", (0.84, 0.50, 1.0, 0.78), "actions"),
        ]
    elif width > height:
        geometry["platform"] = [
            ("YOUTUBE TOP BAR", (0.0, 0.0, 1.0, 0.07), "top"),
            ("YOUTUBE CONTROLS / CAPTIONS", (0.0, 0.84, 1.0, 1.0), "bottom"),
        ]
    else:
        geometry["platform"] = [
            ("YOUTUBE TOP UI", (0.0, 0.0, 1.0, 0.08), "top"),
            ("CAPTIONS / CONTROLS", (0.0, 0.82, 1.0, 1.0), "bottom"),
            ("ACTIONS", (0.86, 0.45, 1.0, 0.82), "actions"),
        ]
    return geometry


def scale_layout_dicts(state, layers, sx, sy, su):
    if not isinstance(state, dict) or not isinstance(layers, list):
        return
    horizontal = {"badge_x", "badge_w", "side_pad"}
    vertical = {"badge_y", "badge_h", "bar_y", "bar_h", "title_gap", "title_top_pad"}
    uniform = {"badge_font", "badge_border", "title_size", "subtitle_size"}
    for key in horizontal:
        if key in state:
            try:
                state[key] = int(round(float(state[key]) * sx))
            except (TypeError, ValueError):
                pass
    for key in vertical:
        if key in state:
            try:
                state[key] = int(round(float(state[key]) * sy))
            except (TypeError, ValueError):
                pass
    for key in uniform:
        if key in state:
            try:
                state[key] = int(round(float(state[key]) * su))
            except (TypeError, ValueError):
                pass
    for layer in layers:
        if not isinstance(layer, dict):
            continue
        for key, factor in (
            ("x", sx),
            ("w", sx),
            ("y", sy),
            ("h", sy),
            ("font_size", su),
            ("shadow_offset_x", sx),
            ("shadow_offset_y", sy),
            ("shadow_blur", su),
            ("shadow_spread", su),
            ("curve_radius", su),
        ):
            if key in layer:
                try:
                    layer[key] = int(round(float(layer[key]) * factor))
                except (TypeError, ValueError):
                    pass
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
    override = env_compat(name.upper())
    if override and os.path.isfile(override):
        return override
    bundled = _bundled_file(name)
    if bundled and os.path.isfile(bundled):
        return bundled
    return shutil.which(name) or name


def playback_ffmpeg_path():
    override = str(env_compat("PLAYBACK_FFMPEG", "") or "").strip()
    if override and os.path.isfile(override):
        return override
    bundled = tool_path("ffmpeg")
    system = shutil.which("ffmpeg")
    if system:
        try:
            if os.path.abspath(system) != os.path.abspath(bundled):
                return system
        except OSError:
            return system
    return bundled


def resolve_font():
    candidates = []
    env_font = env_compat("FONT")
    if env_font:
        candidates.append(env_font)
    bundled = _bundled_file("fonts", "NotoSans-Regular.ttf")
    if bundled:
        candidates.append(bundled)
    if sys.platform == "darwin":
        candidates.extend(
            [
                "/System/Library/Fonts/Supplemental/Arial.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
                "/Library/Fonts/Arial.ttf",
            ]
        )
    elif sys.platform.startswith("win"):
        windir = os.environ.get("WINDIR", r"C:\Windows")
        candidates.extend(
            [
                os.path.join(windir, "Fonts", "segoeui.ttf"),
                os.path.join(windir, "Fonts", "arial.ttf"),
            ]
        )
    else:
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


SUBTITLE_MODE_OPTIONS = [
    ("Line-by-line", "line"),
    ("Phrase-by-phrase", "phrase"),
    ("Word-by-word (karaoke)", "word"),
]
SUBTITLE_MODE_BY_LABEL = dict(SUBTITLE_MODE_OPTIONS)
SUBTITLE_LABEL_BY_MODE = {mode: label for label, mode in SUBTITLE_MODE_OPTIONS}
SUBTITLE_WORD_PATTERN = re.compile(r"[^\W_]+(?:['’][^\W_]+)?", re.UNICODE)


def normalize_lyric_token(text):
    clean = str(text or "").lower().replace("’", "'")
    parts = SUBTITLE_WORD_PATTERN.findall(clean)
    if parts:
        return "".join(parts)
    return "".join(ch for ch in clean if ch.isalnum())


def split_lyric_tokens(text):
    tokens = []
    for raw in re.split(r"\s+", str(text or "").strip()):
        if raw and normalize_lyric_token(raw):
            tokens.append(raw)
    return tokens


def words_from_whisper_tokens(tokens):
    words = []
    for token in tokens or []:
        if not isinstance(token, dict):
            continue
        raw = str(token.get("text", "") or "")
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            continue
        offsets = token.get("offsets")
        if not isinstance(offsets, dict):
            continue
        try:
            start = float(offsets.get("from", 0)) / 1000.0
            end = float(offsets.get("to", 0)) / 1000.0
        except (TypeError, ValueError):
            continue
        if start < 0 or end <= start:
            continue
        leading_space = raw[:1].isspace()
        punctuation_only = not any(ch.isalnum() for ch in stripped)
        if words and (not leading_space or punctuation_only):
            words[-1]["text"] += stripped
            words[-1]["end"] = max(words[-1]["end"], end)
        else:
            words.append({"text": stripped, "start": start, "end": end})
    result = []
    for word in words:
        text = str(word.get("text", "")).strip()
        start = float(word.get("start", 0) or 0)
        end = float(word.get("end", 0) or 0)
        if text and end > start >= 0:
            result.append({"text": text, "start": start, "end": end})
    return result


def words_from_backend_words(raw_words):
    words = []
    for item in raw_words or []:
        if isinstance(item, dict):
            text = item.get("word", item.get("text", ""))
            start = item.get("start", 0)
            end = item.get("end", 0)
        else:
            text = getattr(item, "word", getattr(item, "text", ""))
            start = getattr(item, "start", 0)
            end = getattr(item, "end", 0)
        try:
            start = float(start)
            end = float(end)
        except (TypeError, ValueError):
            continue
        text = " ".join(str(text or "").split())
        if text and end > start >= 0:
            words.append({"text": text, "start": start, "end": end})
    return words


def phrase_segments_for_cue(cue, max_chars=42):
    text = _clean_layer_text(
        cue.get("corrected_text") or cue.get("text") or cue.get("recognized_text") or ""
    ).strip()
    try:
        cue_start = float(cue.get("start", cue.get("start_time", 0)) or 0)
        cue_end = float(cue.get("end", cue.get("end_time", cue_start + 0.1)) or 0)
    except (TypeError, ValueError):
        cue_start, cue_end = 0.0, 0.1
    if cue_end <= cue_start:
        cue_end = cue_start + 0.1
    raw_words = cue.get("words")
    words = []
    if isinstance(raw_words, list):
        for word in raw_words:
            if not isinstance(word, dict):
                continue
            word_text = str(word.get("text", "")).strip()
            try:
                start = float(word.get("start", 0) or 0)
                end = float(word.get("end", 0) or 0)
            except (TypeError, ValueError):
                continue
            if word_text and end > start:
                words.append({"text": word_text, "start": start, "end": end})
    words.sort(key=lambda item: (item["start"], item["end"]))
    if not words:
        return [{"text": text, "start": cue_start, "end": cue_end, "words": []}]
    phrases = []
    current = []
    current_chars = 0
    for index, word in enumerate(words):
        word_text = word["text"].strip()
        added = len(word_text) + (1 if current else 0)
        if current and current_chars + added > max_chars:
            phrases.append(current)
            current = []
            current_chars = 0
            added = len(word_text)
        current.append(word)
        current_chars += added
        ends_sentence = bool(word_text) and word_text[-1] in ".!?;:"
        soft_break = bool(word_text) and word_text[-1] == ","
        enough = current_chars >= max(12, int(max_chars * 0.45))
        if (
            index < len(words) - 1
            and ((ends_sentence and len(current) >= 2) or (soft_break and enough))
        ):
            phrases.append(current)
            current = []
            current_chars = 0
    if current:
        phrases.append(current)
    segments = []
    for index, phrase_words in enumerate(phrases):
        start = min(phrase_words[0]["start"], cue_end)
        end = max(phrase_words[-1]["end"], start + 0.01)
        if index == 0:
            start = min(cue_start, start)
        if index == len(phrases) - 1:
            end = max(cue_end, end)
        segments.append(
            {
                "text": " ".join(word["text"] for word in phrase_words),
                "start": start,
                "end": end,
                "words": phrase_words,
            }
        )
    for index in range(len(segments) - 1):
        next_start = segments[index + 1]["start"]
        if next_start > segments[index]["end"]:
            segments[index]["end"] = min(next_start, cue_end)
        if segments[index + 1]["start"] < segments[index]["start"]:
            segments[index + 1]["start"] = segments[index]["start"]
    return segments


def effective_subtitle_text(layer, current_time=None):
    mode = str(
        layer.get("subtitle_mode")
        or layer.get("subtitle_presentation")
        or "line"
    )
    text = _clean_layer_text(
        layer.get("corrected_text")
        or layer.get("text")
        or layer.get("recognized_text")
        or ""
    )
    if mode == "phrase" and current_time is not None:
        segments = phrase_segments_for_cue(layer)
        if len(segments) > 1:
            try:
                now = float(current_time)
            except (TypeError, ValueError):
                now = -1.0
            for segment in segments:
                if segment["start"] - 1e-4 <= now < segment["end"] - 1e-4:
                    return _clean_layer_text(segment["text"])
            return ""
    return text


def _draw_karaoke_words(
    tile,
    layer,
    draw,
    font,
    font_size,
    scale,
    pad,
    stroke_width,
    shadow,
    shadow_offset,
    align,
    top,
    line_height,
    spacing,
    width,
    height,
    current_time,
):
    raw_words = layer.get("words")
    if not isinstance(raw_words, list) or not raw_words:
        return False
    words = []
    for word in raw_words:
        if not isinstance(word, dict):
            continue
        word_text = str(word.get("text", "")).strip()
        try:
            start = float(word.get("start", 0) or 0)
            end = float(word.get("end", 0) or 0)
        except (TypeError, ValueError):
            continue
        if word_text and end >= start:
            words.append({"text": word_text, "start": start, "end": end})
    if not words:
        return False
    space_width = draw.textlength(" ", font=font)
    usable_width = max(1.0, width - 2 * pad - 2 * stroke_width)
    lines = []
    current = []
    current_width = 0.0
    for word in words:
        word_width = draw.textlength(word["text"], font=font)
        candidate = current_width + (space_width if current else 0.0) + word_width
        if current and candidate > usable_width:
            lines.append(current)
            current = []
            current_width = 0.0
        current.append(word)
        current_width += (space_width if len(current) > 1 else 0.0) + word_width
    if current:
        lines.append(current)
    inactive_color = parse_color(
        layer.get("karaoke_inactive_color", layer.get("color", "#FFFFFF"))
    )
    active_color = parse_color(
        layer.get("karaoke_active_color", "#F5B041")
    )
    shadow_color = (0, 0, 0, 210)
    outline_color = (0, 0, 0, 255)
    try:
        now = float(current_time) if current_time is not None else -1.0
    except (TypeError, ValueError):
        now = -1.0
    placements = []
    for line_index, line_words in enumerate(lines):
        line_text = " ".join(word["text"] for word in line_words)
        line_width = draw.textlength(line_text, font=font)
        if align == "left":
            cursor_x = float(pad)
        elif align == "right":
            cursor_x = float(width - pad - line_width)
        else:
            cursor_x = (width - line_width) / 2.0
        line_y = top + line_index * (line_height + spacing)
        for word_index, word in enumerate(line_words):
            word_width = draw.textlength(word["text"], font=font)
            bbox = draw.textbbox(
                (0, 0), word["text"], font=font, stroke_width=stroke_width
            )
            active = bool(
                now >= 0
                and word["start"] - 1e-4 <= now < max(word["end"], word["start"] + 1e-4)
            )
            placements.append(
                (
                    cursor_x - bbox[0],
                    line_y - bbox[1],
                    word["text"],
                    word_width,
                    active,
                )
            )
            cursor_x += word_width
            if word_index < len(line_words) - 1:
                cursor_x += space_width
    if shadow:
        for x, y, text, _word_width, _active in placements:
            draw.text(
                (x + shadow_offset, y + shadow_offset),
                text,
                font=font,
                fill=shadow_color,
                stroke_width=stroke_width,
                stroke_fill=shadow_color,
            )
    for x, y, text, _word_width, active in placements:
        draw.text(
            (x, y),
            text,
            font=font,
            fill=active_color if active else inactive_color,
            stroke_width=stroke_width,
            stroke_fill=outline_color if stroke_width > 0 else None,
        )
    return True


def subtitle_cue_in_time(cue, current_time):
    try:
        start = float(cue.get("start_time", 0) or 0)
        end = float(cue.get("end_time", start + 0.1) or start + 0.1)
        now = float(current_time)
    except (TypeError, ValueError):
        return False
    if end <= start:
        end = start + 0.1
    return start - 1e-4 <= now <= end + 1e-4


def draw_subtitle_cue(image, cue, scale=1.0, current_time=None):
    if current_time is not None and not subtitle_cue_in_time(cue, current_time):
        return False
    x = int(round(float(cue.get("x", 0)) * scale))
    y = int(round(float(cue.get("y", 0)) * scale))
    width = max(1, int(round(float(cue.get("w", 1)) * scale)))
    height = max(1, int(round(float(cue.get("h", 1)) * scale)))
    tile = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile, "RGBA")
    raw_size = max(1.0, float(cue.get("font_size", 42)))
    font_size = max(1, int(round(raw_size * scale)))
    family = cue.get("font_family") or default_font_family()
    font = get_custom_font(
        font_size,
        family,
        bool(cue.get("bold", False)),
        bool(cue.get("italic", False)),
    )
    bg_enabled = bool(cue.get("bg_enabled", False))
    bg_pad_x = max(0, int(round(float(cue.get("bg_pad_x", 12)) * scale)))
    bg_pad_y = max(0, int(round(float(cue.get("bg_pad_y", 6)) * scale)))
    stroke_width = max(1, int(round(font_size * 0.045))) if bool(cue.get("outline", True)) else 0
    shadow_enabled = bool(cue.get("shadow", True)) and not _uses_legacy_text_shadow(cue)
    shadow_offset = max(1, int(round(font_size * 0.06))) if shadow_enabled else 0
    shadow_color = (0, 0, 0, 210)
    outline_color = (0, 0, 0, 255)
    align = str(cue.get("align", "center") or "center").lower()
    if align not in {"left", "center", "right"}:
        align = "center"
    margin_x = bg_pad_x if bg_enabled else max(2, int(round(font_size * 0.08)))
    margin_y = bg_pad_y if bg_enabled else 0
    usable_width = max(1, width - 2 * margin_x - 2 * stroke_width)
    mode = str(cue.get("subtitle_mode", "line") or "line")
    text_color = parse_color(cue.get("color", "#FFFFFF"))
    inactive_color = parse_color(
        cue.get("karaoke_inactive_color", cue.get("color", "#FFFFFF"))
    )
    active_color = parse_color(cue.get("karaoke_active_color", "#F5B041"))
    try:
        ascent, descent = font.getmetrics()
        line_height = max(1, ascent + descent)
    except Exception:
        bbox = draw.textbbox((0, 0), "Ag", font=font)
        line_height = max(1, bbox[3] - bbox[1])
    spacing = max(0, int(round(font_size * 0.16)))

    raw_words = cue.get("words")
    words = []
    if isinstance(raw_words, list):
        for word in raw_words:
            if not isinstance(word, dict):
                continue
            word_text = str(word.get("text", "")).strip()
            try:
                word_start = float(word.get("start", 0) or 0)
                word_end = float(word.get("end", 0) or 0)
            except (TypeError, ValueError):
                continue
            if word_text and word_end > word_start >= 0:
                words.append(
                    {"text": word_text, "start": word_start, "end": word_end}
                )
    words.sort(key=lambda item: (item["start"], item["end"]))

    layed_out_lines = []
    if mode == "word" and words:
        space_width = draw.textlength(" ", font=font)
        current = []
        current_width = 0.0
        usable = max(1.0, usable_width)
        for word in words:
            word_width = draw.textlength(word["text"], font=font)
            candidate = current_width + (space_width if current else 0.0) + word_width
            if current and candidate > usable:
                layed_out_lines.append(current)
                current = []
                current_width = 0.0
            current.append(word)
            current_width += (space_width if len(current) > 1 else 0.0) + word_width
        if current:
            layed_out_lines.append(current)
    else:
        text = effective_subtitle_text(cue, current_time)
        if not text:
            return False
        wrapped = _wrap_layer_text(draw, text, font, usable_width)
        layed_out_lines = [[line] for line in wrapped if line]
    if not layed_out_lines:
        return False
    total_height = (
        len(layed_out_lines) * line_height
        + max(0, len(layed_out_lines) - 1) * spacing
    )
    top = max(margin_y, (height - total_height) / 2.0)
    min_x = float(width)
    max_x = 0.0
    max_bottom = top + total_height
    placements = []
    space_width = draw.textlength(" ", font=font)
    try:
        now = float(current_time) if current_time is not None else -1.0
    except (TypeError, ValueError):
        now = -1.0
    for line_index, line_parts in enumerate(layed_out_lines):
        if mode == "word" and words:
            line_text = " ".join(word["text"] for word in line_parts)
        else:
            line_text = line_parts[0]
        line_width = draw.textlength(line_text, font=font)
        if align == "left":
            cursor_x = float(margin_x)
        elif align == "right":
            cursor_x = float(width - margin_x - line_width)
        else:
            cursor_x = (width - line_width) / 2.0
        line_min = max(0.0, cursor_x)
        line_max = min(float(width), cursor_x + line_width)
        if line_max > line_min:
            min_x = min(min_x, line_min)
            max_x = max(max_x, line_max)
        line_y = top + line_index * (line_height + spacing)
        if mode == "word" and words:
            for word_index, word in enumerate(line_parts):
                word_width = draw.textlength(word["text"], font=font)
                bbox = draw.textbbox(
                    (0, 0), word["text"], font=font, stroke_width=stroke_width
                )
                active = bool(
                    now >= 0
                    and word["start"] - 1e-4
                    <= now
                    < max(word["end"], word["start"] + 1e-4)
                )
                placements.append(
                    {
                        "x": cursor_x - bbox[0],
                        "y": line_y - bbox[1],
                        "text": word["text"],
                        "width": word_width,
                        "color": active_color if active else inactive_color,
                    }
                )
                cursor_x += word_width
                if word_index < len(line_parts) - 1:
                    cursor_x += space_width
        else:
            bbox = draw.textbbox(
                (0, 0), line_text, font=font, stroke_width=stroke_width
            )
            placements.append(
                {
                    "x": cursor_x - bbox[0],
                    "y": line_y - bbox[1],
                    "text": line_text,
                    "width": line_width,
                    "color": text_color,
                }
            )
    if max_x <= min_x:
        min_x = max(0.0, margin_x)
        max_x = float(width - margin_x)
    if bg_enabled:
        bg_opacity = max(0, min(100, int(round(float(cue.get("bg_opacity", 70))))))
        box = [
            int(round(max(0.0, min_x - bg_pad_x))),
            int(round(max(0.0, top - bg_pad_y))),
            int(round(min(float(width), max_x + bg_pad_x))),
            int(round(min(float(height), max_bottom + bg_pad_y))),
        ]
        if box[2] > box[0] and box[3] > box[1] and bg_opacity > 0:
            radius = int(
                round(
                    min(
                        float(cue.get("bg_corner_radius", 10)) * scale,
                        (box[2] - box[0]) / 2.0,
                        (box[3] - box[1]) / 2.0,
                    )
                )
            )
            radius = max(0, radius)
            bg_fill = parse_color(
                cue.get("bg_color", "#000000"), round(bg_opacity * 255 / 100)
            )
            if radius > 0:
                draw.rounded_rectangle(box, radius=radius, fill=bg_fill)
            else:
                draw.rectangle(box, fill=bg_fill)
    if shadow_enabled:
        for item in placements:
            draw.text(
                (
                    item["x"] + shadow_offset,
                    item["y"] + shadow_offset,
                ),
                item["text"],
                font=font,
                fill=shadow_color,
                stroke_width=stroke_width,
                stroke_fill=shadow_color,
            )
    for item in placements:
        draw.text(
            (item["x"], item["y"]),
            item["text"],
            font=font,
            fill=item["color"],
            stroke_width=stroke_width,
            stroke_fill=outline_color if stroke_width > 0 else None,
        )
    image.paste(tile, (x, y), tile)
    return True


def draw_text_layer(image, layer, scale=1.0, current_time=None):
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

    text = effective_subtitle_text(layer, current_time)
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
        karaoke_drawn = False
        if (
            layer.get("subtitle")
            and str(layer.get("subtitle_mode", "line")) == "word"
            and abs(curve) <= 0.001
        ):
            karaoke_drawn = _draw_karaoke_words(
                tile,
                layer,
                draw,
                font,
                font_size,
                scale,
                pad,
                stroke_width,
                shadow,
                shadow_offset,
                align,
                top,
                line_height,
                spacing,
                width,
                height,
                current_time,
            )
        if karaoke_drawn:
            pass
        elif abs(curve) > 0.001:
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
    current_time=None,
):
    image = base.copy()
    render_layers = layers if layers is not None else text_layers
    image_map = images or {}

    def draw_layer(layer):
        if layer.get("kind") == "image":
            draw_image_layer(image, layer, scale, image_map.get(layer.get("id")))
        else:
            draw_text_layer(image, layer, scale, current_time)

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


def ffmpeg_thread_args():
    value = str(env_compat("FFMPEG_THREADS", "") or "").strip()
    try:
        number = int(value)
    except ValueError:
        return []
    if number <= 0:
        return []
    return ["-threads", str(number)]


def format_timecode(seconds):
    total_ms = max(0, int(round(float(seconds) * 1000.0)))
    hours, remainder = divmod(total_ms, 3600000)
    minutes, remainder = divmod(remainder, 60000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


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


def parse_timestamp_text(value, default=0.0):
    text = str(value or "").strip().replace(",", ".")
    if not text:
        return float(default)
    try:
        if ":" in text:
            parts = text.split(":")
            total = 0.0
            for part in parts:
                total = total * 60.0 + float(part)
            return total
        return float(text)
    except (TypeError, ValueError):
        return float(default)


def format_ass_time(seconds):
    total_cs = max(0, int(round(float(seconds) * 100.0)))
    hours, remainder = divmod(total_cs, 360000)
    minutes, remainder = divmod(remainder, 6000)
    secs, centis = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"


def ass_hex_color(value, opacity=100):
    red, green, blue, _alpha = parse_color(value)
    try:
        opacity = max(0.0, min(100.0, float(opacity)))
    except (TypeError, ValueError):
        opacity = 100.0
    alpha = int(round((100.0 - opacity) * 255.0 / 100.0))
    return f"&H{alpha:02X}{blue:02X}{green:02X}{red:02X}"


def ass_escape_text(text):
    return (
        str(text or "")
        .replace("{", "｛")
        .replace("}", "｝")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "\\N")
        .strip()
    )


def align_subtitle_cues(cues, lyrics, apply_alignment=False):
    recognized_entries = []
    for cue_index, cue in enumerate(cues):
        raw_words = cue.get("words")
        words = []
        if isinstance(raw_words, list):
            for word_index, word in enumerate(raw_words):
                if not isinstance(word, dict):
                    continue
                word_text = str(word.get("text", "")).strip()
                try:
                    start = float(word.get("start", 0) or 0)
                    end = float(word.get("end", 0) or 0)
                except (TypeError, ValueError):
                    continue
                if word_text and end > start:
                    words.append(
                        {
                            "text": word_text,
                            "start": start,
                            "end": end,
                            "word_index": word_index,
                        }
                    )
        if words:
            for word in words:
                for token in split_lyric_tokens(word["text"]) or [word["text"]]:
                    recognized_entries.append(
                        {
                            "raw": token,
                            "norm": normalize_lyric_token(token),
                            "cue_index": cue_index,
                            "word_index": word["word_index"],
                            "start": word["start"],
                            "end": word["end"],
                        }
                    )
        else:
            try:
                start = float(cue.get("start", cue.get("start_time", 0)) or 0)
                end = float(cue.get("end", cue.get("end_time", start + 0.1)) or 0)
            except (TypeError, ValueError):
                start, end = 0.0, 0.1
            for token in split_lyric_tokens(cue.get("text", "")):
                recognized_entries.append(
                    {
                        "raw": token,
                        "norm": normalize_lyric_token(token),
                        "cue_index": cue_index,
                        "word_index": None,
                        "start": start,
                        "end": end,
                    }
                )
    lyric_tokens = split_lyric_tokens(lyrics)
    recognized_norms = [entry["norm"] for entry in recognized_entries]
    lyric_norms = [normalize_lyric_token(token) for token in lyric_tokens]
    matcher = difflib.SequenceMatcher(
        None, recognized_norms, lyric_norms, autojunk=False
    )
    supplied_for_entry = {}
    discrepancies = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                supplied_for_entry[i1 + offset] = lyric_tokens[j1 + offset]
            continue
        if tag == "replace":
            recognized_count = i2 - i1
            lyric_count = j2 - j1
            paired = min(recognized_count, lyric_count)
            for offset in range(paired):
                ri = i1 + offset
                lj = j1 + offset
                entry = recognized_entries[ri]
                supplied_for_entry[ri] = lyric_tokens[lj]
                if recognized_norms[ri] != lyric_norms[lj]:
                    discrepancies.append(
                        {
                            "kind": "substitution",
                            "cue_index": entry["cue_index"],
                            "recognized": entry["raw"],
                            "supplied": lyric_tokens[lj],
                            "start": entry["start"],
                            "end": entry["end"],
                        }
                    )
            for offset in range(paired, recognized_count):
                ri = i1 + offset
                entry = recognized_entries[ri]
                discrepancies.append(
                    {
                        "kind": "extra",
                        "cue_index": entry["cue_index"],
                        "recognized": entry["raw"],
                        "supplied": "",
                        "start": entry["start"],
                        "end": entry["end"],
                    }
                )
            for offset in range(paired, lyric_count):
                lj = j1 + offset
                near_index = (
                    recognized_entries[i1 - 1]["cue_index"]
                    if i1 > 0 and i1 - 1 < len(recognized_entries)
                    else (
                        recognized_entries[0]["cue_index"]
                        if recognized_entries
                        else None
                    )
                )
                discrepancies.append(
                    {
                        "kind": "missing",
                        "cue_index": near_index,
                        "recognized": "",
                        "supplied": lyric_tokens[lj],
                        "start": None,
                        "end": None,
                    }
                )
            continue
        if tag == "delete":
            for ri in range(i1, i2):
                entry = recognized_entries[ri]
                discrepancies.append(
                    {
                        "kind": "extra",
                        "cue_index": entry["cue_index"],
                        "recognized": entry["raw"],
                        "supplied": "",
                        "start": entry["start"],
                        "end": entry["end"],
                    }
                )
        elif tag == "insert":
            for lj in range(j1, j2):
                near_index = (
                    recognized_entries[i1 - 1]["cue_index"]
                    if i1 > 0 and i1 - 1 < len(recognized_entries)
                    else (
                        recognized_entries[0]["cue_index"]
                        if recognized_entries
                        else None
                    )
                )
                discrepancies.append(
                    {
                        "kind": "missing",
                        "cue_index": near_index,
                        "recognized": "",
                        "supplied": lyric_tokens[lj],
                        "start": None,
                        "end": None,
                    }
                )
    updated = copy.deepcopy(cues)
    cues_flags = [[] for _ in updated]
    for item in discrepancies:
        ci = item.get("cue_index")
        if isinstance(ci, int) and 0 <= ci < len(cues_flags):
            if item["kind"] == "substitution":
                label = f"{item['recognized']} → {item['supplied']}"
            elif item["kind"] == "extra":
                label = f"+{item['recognized']} (not in supplied lyrics)"
            else:
                label = f"missing '{item['supplied']}'"
            cues_flags[ci].append(label)
    if apply_alignment:
        entries_by_cue_word = {}
        entries_by_cue = {}
        for entry_index, entry in enumerate(recognized_entries):
            entries_by_cue.setdefault(entry["cue_index"], []).append(entry_index)
            if entry["word_index"] is not None:
                entries_by_cue_word.setdefault(
                    (entry["cue_index"], entry["word_index"]), []
                ).append(entry_index)
        for cue_index, cue in enumerate(updated):
            original_text = _clean_layer_text(cue.get("text", ""))
            raw_words = cue.get("words")
            if isinstance(raw_words, list) and raw_words:
                new_words = copy.deepcopy(raw_words)
                valid_indices = sorted(
                    {
                        word_index
                        for (ci, word_index) in entries_by_cue_word
                        if ci == cue_index
                    }
                )
                for word_index in valid_indices:
                    if word_index < 0 or word_index >= len(new_words):
                        continue
                    tokens = []
                    for entry_index in entries_by_cue_word.get(
                        (cue_index, word_index), []
                    ):
                        token = supplied_for_entry.get(entry_index)
                        if token is None:
                            token = recognized_entries[entry_index]["raw"]
                        tokens.append(token)
                    if tokens:
                        new_words[word_index]["text"] = " ".join(tokens)
                cue["words"] = new_words
                cue["corrected_text"] = " ".join(
                    str(word.get("text", "")).strip()
                    for word in new_words
                    if str(word.get("text", "")).strip()
                )
            else:
                tokens = []
                for entry_index in entries_by_cue.get(cue_index, []):
                    token = supplied_for_entry.get(entry_index)
                    if token is None:
                        token = recognized_entries[entry_index]["raw"]
                    tokens.append(token)
                cue["corrected_text"] = " ".join(tokens) if tokens else original_text
            cue["recognized_text"] = original_text
            if not cue["corrected_text"]:
                cue["corrected_text"] = original_text
            cue["text"] = cue["corrected_text"]
            cue["discrepancies"] = list(cues_flags[cue_index])
    else:
        for cue_index, cue in enumerate(updated):
            original_text = _clean_layer_text(cue.get("text", ""))
            cue["recognized_text"] = original_text
            cue.setdefault("corrected_text", original_text)
            cue["text"] = cue["corrected_text"] or original_text
            cue["discrepancies"] = list(cues_flags[cue_index])
    return {
        "cues": updated,
        "discrepancies": discrepancies,
        "flag_count": len(discrepancies),
    }


def build_ass_subtitles(
    layers,
    style=None,
    width=1920,
    height=1080,
    duration=None,
):
    style = dict(style or {})
    width = max(16, int(width))
    height = max(16, int(height))
    default_font = str(style.get("font_family") or default_font_family())
    default_size = max(8, int(style.get("font_size", 42) or 42))
    text_color = str(style.get("color", "#FFFFFF"))
    inactive_color = str(style.get("inactive_color", "#FFFFFF"))
    active_color = str(style.get("active_color", "#F5B041"))
    mode_default = str(style.get("mode", "line") or "line")
    outline_enabled = bool(style.get("outline", True))
    shadow_enabled = bool(style.get("shadow", True))
    background_enabled = bool(style.get("bg_enabled", False))
    background_color = str(style.get("bg_color", "#000000"))
    background_opacity = style.get("bg_opacity", 70)
    bg_padding = max(
        2,
        int(
            round(
                max(
                    float(style.get("bg_pad_x", 12) or 12) * 0.5,
                    float(style.get("bg_pad_y", 6) or 6),
                )
            )
        ),
    )
    outline_px = max(1, int(round(default_size * 0.045))) if outline_enabled else 0
    if background_enabled:
        outline_px = bg_padding
    shadow_px = max(1, int(round(default_size * 0.06))) if shadow_enabled else 0
    primary = ass_hex_color(active_color if mode_default == "word" else text_color)
    secondary = ass_hex_color(inactive_color)
    outline_colour = (
        ass_hex_color(background_color, background_opacity)
        if background_enabled
        else "&H00000000"
    )
    back_colour = "&H00000000"
    border_style = 3 if background_enabled else 1
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        (
            f"Style: Default,{default_font},{default_size},{primary},{secondary},"
            f"{outline_colour},{back_colour},0,0,0,0,100,100,0,0,"
            f"{border_style},{outline_px},{shadow_px},2,0,0,0,1"
        ),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    subtitle_layers = [
        layer
        for layer in (layers or [])
        if layer.get("subtitle") and layer.get("kind") != "image"
    ]
    subtitle_layers.sort(
        key=lambda item: float(item.get("start_time", 0) or 0)
    )
    for layer in subtitle_layers:
        full_video = bool(layer.get("full_video", False))
        start = 0.0 if full_video else max(0.0, float(layer.get("start_time", 0) or 0))
        end = float(layer.get("end_time", start + 0.1) or start + 0.1)
        if duration:
            start = max(0.0, min(float(duration), start))
            end = max(start + 0.01, min(float(duration), end))
        if end <= start:
            continue
        mode = str(layer.get("subtitle_mode") or mode_default)
        font_size = max(8, int(layer.get("font_size", default_size) or default_size))
        font_name = str(layer.get("font_family") or default_font)
        layer_color = str(layer.get("color", text_color))
        layer_active = str(layer.get("karaoke_active_color", active_color))
        layer_inactive = str(layer.get("karaoke_inactive_color", inactive_color))
        align = str(layer.get("align", style.get("align", "center")) or "center").lower()
        align_num = {"left": 1, "center": 2, "right": 3}.get(align, 2)
        x = float(layer.get("x", style.get("x", 0)) or 0)
        y = float(layer.get("y", style.get("y", 0)) or 0)
        w = float(layer.get("w", style.get("w", width)) or width)
        h = float(layer.get("h", style.get("h", font_size * 1.8)) or font_size * 1.8)
        if align == "left":
            pos_x = x
        elif align == "right":
            pos_x = x + w
        else:
            pos_x = x + w / 2.0
        pos_y = y + h
        layer_outline = bool(layer.get("outline", outline_enabled))
        layer_shadow = bool(layer.get("shadow", shadow_enabled))
        layer_bg = bool(layer.get("bg_enabled", background_enabled))
        bord = max(1, int(round(font_size * 0.045))) if layer_outline else 0
        if background_enabled and layer_bg:
            bord = max(
                2,
                int(
                    round(
                        max(
                            float(layer.get("bg_pad_x", style.get("bg_pad_x", 12)) or 12)
                            * 0.5,
                            float(layer.get("bg_pad_y", style.get("bg_pad_y", 6)) or 6),
                        )
                    )
                ),
            )
        shad = max(1, int(round(font_size * 0.06))) if layer_shadow else 0
        base_tags = [
            f"\\an{align_num}",
            f"\\pos({pos_x:.1f},{pos_y:.1f})",
            f"\\fs{font_size}",
            f"\\bord{bord}",
            f"\\shad{shad}",
        ]
        if font_name != default_font:
            base_tags.append(f"\\fn{font_name}")
        if layer_color != text_color and mode != "word":
            base_tags.append(f"\\1c{ass_hex_color(layer_color)}")
        if mode == "word":
            base_tags.append(f"\\1c{ass_hex_color(layer_active)}")
            base_tags.append(f"\\2c{ass_hex_color(layer_inactive)}")
        prefix = "{" + "".join(base_tags) + "}"

        def add_event(event_start, event_end, body):
            lines.append(
                f"Dialogue: 0,{format_ass_time(event_start)},"
                f"{format_ass_time(event_end)},Default,,0,0,0,,{body}"
            )

        if mode == "phrase":
            segments = phrase_segments_for_cue(layer)
            for segment in segments:
                seg_start = start if segment is segments[0] else segment["start"]
                seg_end = end if segment is segments[-1] else segment["end"]
                if seg_end <= seg_start:
                    continue
                add_event(
                    seg_start,
                    seg_end,
                    prefix + ass_escape_text(segment["text"]),
                )
            continue
        if mode == "word":
            words = []
            raw_layer_words = layer.get("words")
            if isinstance(raw_layer_words, list):
                for word in raw_layer_words:
                    if not isinstance(word, dict):
                        continue
                    word_text = str(word.get("text", "")).strip()
                    try:
                        word_start = float(word.get("start", 0) or 0)
                        word_end = float(word.get("end", 0) or 0)
                    except (TypeError, ValueError):
                        continue
                    if word_text and word_end > word_start >= 0:
                        words.append({"text": word_text, "start": word_start, "end": word_end})
            words.sort(key=lambda item: (item["start"], item["end"]))
            if words:
                parts = []
                cursor = start
                for word in words:
                    gap = max(0.0, word["start"] - cursor)
                    if gap > 0.005:
                        parts.append("{\\k%d} " % max(1, int(round(gap * 100))))
                        cursor = max(cursor, word["start"])
                    word_start = max(start, word["start"])
                    word_end = min(end, max(word["end"], word_start + 0.01))
                    if word_end <= word_start:
                        continue
                    duration_cs = max(1, int(round((word_end - word_start) * 100)))
                    text = ass_escape_text(word.get("text", ""))
                    parts.append("{\\kf%d}%s " % (duration_cs, text))
                    cursor = max(cursor, word_start + duration_cs / 100.0)
                if cursor < end - 0.005:
                    parts.append("{\\k%d} " % max(1, int(round((end - cursor) * 100))))
                add_event(start, end, prefix + "".join(parts).rstrip())
                continue
        text = _clean_layer_text(
            layer.get("corrected_text") or layer.get("text") or ""
        )
        if not text:
            continue
        add_event(start, end, prefix + ass_escape_text(text))
    return "\n".join(lines) + "\n"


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
        self.tmp_root = tempfile.mkdtemp(prefix="titler.")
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
        self.fmt_custom_size = (1920, 1080)
        self.state = {}
        self.state.update(STYLE_DEFAULTS)
        self.state.update(DEFAULTS["portrait"])
        self.state.update({key: "" for key in TEXT_KEYS})
        self.layers = []
        self.stack_order = ["badge", "bar"]
        self.subtitle_style = {}
        self.subtitle_cues = []
        self._init_subtitle_style()
        self.workspace_paned = None
        self.left_pane = None
        self.right_editor_pane = None
        self.left_panel_visible = True
        self.preview_view_mode = "fit"
        self.preview_view_zoom = 1.0
        self.preview_detached_window = None
        self.preview_detached_canvas = None
        self._preview_detached_photo = None
        self.detach_preview_btn = None
        self._subtitles_panel_outer = None
        self.subtitle_panel_vars = {}
        self.subtitle_panel_summary_var = None
        self.subtitle_editor_window = None
        self.subtitle_editor_refresh_pending = False
        self.subtitle_editor_filling = False
        self.subtitle_editor_tree = None
        self.subtitle_editor_selected = None
        self.subtitle_editor_fields = {}
        self.subtitle_editor_status_var = None
        self.subtitle_editor_mode_var = None
        self.subtitle_editor_align_var = None
        self.subtitle_editor_track_message_var = None
        self.last_subtitle_discrepancies = []
        self._drag_snapshot = None
        self._drag_history_recorded = False

        self.mode = "card"
        self.mode_projects = {}
        self.mode_card_btn = None
        self.mode_video_btn = None
        self.safe_zone_var = tk.BooleanVar(value=False)
        self.safe_zone_platform_var = tk.BooleanVar(value=True)
        self.safe_zone_check = None
        self.safe_zone_platform_check = None
        self.snap_guides = set()

        self.ui_prefs = self._load_ui_prefs()
        self.user_settings = self._load_user_settings()
        try:
            custom_w = int(self.user_settings.get("custom_canvas_width", 1920))
            custom_h = int(self.user_settings.get("custom_canvas_height", 1080))
            self.fmt_custom_size = (
                max(16, min(16384, custom_w)),
                max(16, min(16384, custom_h)),
            )
        except (TypeError, ValueError):
            self.fmt_custom_size = (1920, 1080)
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

        self.playback_time = 0.0
        self.playback_paused = True
        self.playback_active = False
        self.playback_preview_fps = 25.0
        self.playback_volume = 100.0
        self.playback_volume_var = None
        self.playback_volume_value_var = None
        self.transport_time_var = None
        self.transport_frame_var = None
        self.play_pause_btn = None
        self.stop_playback_btn = None
        self.prev_frame_btn = None
        self.next_frame_btn = None
        self.prev_subtitle_btn = None
        self.next_subtitle_btn = None
        self.seek_back_btn = None
        self.seek_forward_btn = None
        self.subtitle_burn_in_var = tk.BooleanVar(value=False)
        self._playback_after = None
        self._playback_clock_t0 = 0.0
        self._playback_clock_offset = 0.0
        self._playback_stream_proc = None
        self._playback_stream_thread = None
        self._playback_stream_id = 0
        self._playback_stream_stop = threading.Event()
        self._playback_frames = deque(maxlen=8)
        self._playback_frames_lock = threading.Lock()
        self._playback_frame = None
        self._playback_frame_time = 0.0
        self._playback_preview_dims = (0, 0)
        self._playback_frame_job_id = 0
        self._playback_audio_proc = None
        self._playback_audio_socket = ""
        self._playback_audio_available = False
        self._playback_audio_request_id = 0
        self._playback_audio_bias = None
        self._timeline_scrubbing = False
        self._timeline_scrub_after = None
        self._timeline_pending_time = None
        self._waveform_peaks = []
        self._waveform_media_id = 0
        self.timeline_zoom = 1.0
        self.timeline_view_start = 0.0
        self.timeline_view_end = 0.0
        self.timeline_track_state = {
            "source": {"expanded": True, "hidden": False},
            "audio": {"expanded": True, "hidden": False},
            "titles": {"expanded": True, "hidden": False},
            "overlays": {"expanded": True, "hidden": False},
            "subtitles": {"expanded": True, "hidden": False},
        }
        self._timeline_header_hits = []
        self._timeline_seek_hits = []
        self._timeline_source_photo_cache = {}
        self._timeline_source_photo_media = None
        self.right_paned = None
        self.rail_strip_wrap = None
        self.thumb_collapse_btn = None
        self.fullscreen_btn = None
        self.thumb_strip_expanded = True
        self._thumb_step = 0.0
        self._thumb_count = 0
        self._thumb_inflight = set()
        self._thumb_requested = set()
        self._thumb_photo_cache = {}
        self._thumb_cache_media = None
        self._thumb_pause_event = threading.Event()
        self._rail_redraw_after = None
        self._tile_cache = {}
        self._playback_hwaccel_cache = "unset"
        self.playback_acceleration_mode = "auto"
        self.playback_accel_var = None
        self._playback_hwaccel_candidates = None
        self._playback_hwaccel_index = 0
        self.fullscreen_window = None
        self.fullscreen_canvas = None
        self._fullscreen_photo = None
        self._last_rendered_preview = None
        self._project_dirty = False
        self._timeline_source_photo_refs = []
        self._timeline_geometry = None
        self._pending_subtitle_options = {}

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

        self.root.title("Titler")
        self.root.configure(bg=BG)
        try:
            screen_w = self.root.winfo_screenwidth()
            screen_h = self.root.winfo_screenheight()
        except tk.TclError:
            screen_w, screen_h = 1640, 940
        win_w = max(1024, min(1560, screen_w - 80))
        win_h = max(680, min(940, screen_h - 100))
        pos_x = max(0, (screen_w - win_w) // 2)
        pos_y = max(0, (screen_h - win_h) // 2)
        self.root.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.root.minsize(1024, 680)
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
            "Titler",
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
            "Horizontal.TScrollbar",
            background=PANEL2,
            troughcolor=PANEL,
            bordercolor=PANEL,
            lightcolor=PANEL2,
            darkcolor=PANEL2,
            arrowcolor=MUTED,
        )
        style.map("Horizontal.TScrollbar", background=[("active", BORDER_HI)])
        style.configure(
            "Dark.Treeview",
            background=FIELD,
            fieldbackground=FIELD,
            foreground=TEXT,
            bordercolor=BORDER,
            lightcolor=FIELD,
            darkcolor=FIELD,
            relief="flat",
            rowheight=24,
            font=self.f_small,
        )
        style.map(
            "Dark.Treeview",
            background=[("selected", ACCENT_DIM)],
            foreground=[("selected", "#E6FCFF")],
        )
        style.configure(
            "Dark.Treeview.Heading",
            background=PANEL2,
            foreground=ACCENT,
            bordercolor=BORDER,
            lightcolor=PANEL2,
            darkcolor=PANEL2,
            relief="flat",
            font=self.f_small_bold,
        )
        style.map(
            "Dark.Treeview.Heading",
            background=[("active", "#243847")],
            foreground=[("active", TEXT)],
        )
        style.configure(
            "Treeview",
            background=FIELD,
            fieldbackground=FIELD,
            foreground=TEXT,
            bordercolor=BORDER,
            relief="flat",
            rowheight=24,
            font=self.f_small,
        )
        style.map(
            "Treeview",
            background=[("selected", ACCENT_DIM)],
            foreground=[("selected", "#E6FCFF")],
        )
        style.configure(
            "Treeview.Heading",
            background=PANEL2,
            foreground=ACCENT,
            bordercolor=BORDER,
            relief="flat",
            font=self.f_small_bold,
        )
        style.map(
            "Treeview.Heading",
            background=[("active", "#243847")],
            foreground=[("active", TEXT)],
        )
        style.configure(
            "Dark.TLabelframe",
            background=PANEL,
            foreground=ACCENT,
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER,
            relief="solid",
        )
        style.configure(
            "Dark.TLabelframe.Label",
            background=PANEL,
            foreground=ACCENT,
            font=self.f_small_bold,
        )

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
        ttk.Button(
            left,
            text="◧ Left Panel",
            style="Mode.TButton",
            command=self.toggle_left_panel,
        ).pack(side="left", padx=(14, 0))
        ttk.Button(
            left,
            text="Subtitles ◨",
            style="Mode.TButton",
            command=self.toggle_subtitle_panel,
        ).pack(side="left", padx=(5, 0))
        tk.Label(
            bar,
            text="Clean output · no forced Titler branding",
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
        ttk.Label(brand, text="TITLER", style="Brand.TLabel").pack(anchor="w")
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
        body.grid_columnconfigure(0, weight=1)
        self.workspace_paned = ttk.Panedwindow(body, orient="horizontal")
        self.workspace_paned.grid(row=0, column=0, sticky="nsew")

        left = tk.Frame(self.workspace_paned, bg=PANEL, width=386)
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

        self.workspace_paned.add(left, weight=1)
        self.left_pane = left

        right = tk.Frame(self.workspace_paned, bg=BG)
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)
        self.workspace_paned.add(right, weight=4)
        self.right = right
        self.right_editor_pane = tk.Frame(self.workspace_paned, bg=PANEL, width=560)
        self.right_editor_pane.grid_rowconfigure(0, weight=1)
        self.right_editor_pane.grid_columnconfigure(0, weight=1)

        header = tk.Frame(right, bg=BG)
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(12, 8))
        ttk.Label(header, text="LIVE PREVIEW", style="SectionLight.TLabel").pack(side="left")
        self.header_meta_var = tk.StringVar(value="9:16 · 1080 × 1920")
        ttk.Label(header, textvariable=self.header_meta_var, style="HeaderMuted.TLabel").pack(
            side="left", padx=(10, 0)
        )
        self.preview_fit_btn = ttk.Button(
            header, text="Fit", style="Small.TButton",
            command=lambda: self.set_preview_view_mode("fit"),
        )
        self.preview_fit_btn.pack(side="left", padx=(12, 0))
        self.preview_actual_btn = ttk.Button(
            header, text="100%", style="Small.TButton",
            command=lambda: self.set_preview_view_mode("actual"),
        )
        self.preview_actual_btn.pack(side="left", padx=(4, 0))
        ttk.Button(
            header, text="Zoom −", style="Small.TButton",
            command=lambda: self.preview_zoom(-1),
        ).pack(side="left", padx=(4, 0))
        ttk.Button(
            header, text="Zoom +", style="Small.TButton",
            command=lambda: self.preview_zoom(1),
        ).pack(side="left", padx=(4, 0))
        self.preview_zoom_var = tk.StringVar(value="Fit")
        ttk.Label(header, textvariable=self.preview_zoom_var, style="HeaderMuted.TLabel").pack(
            side="left", padx=(6, 0)
        )
        self.detach_preview_btn = ttk.Button(
            header, text="Detach Preview", style="Small.TButton",
            command=self.detach_preview,
        )
        self.detach_preview_btn.pack(side="right", padx=(0, 8))
        ttk.Button(
            header, text="Full Screen", style="Small.TButton",
            command=self.open_fullscreen_preview,
        ).pack(side="right", padx=(0, 6))
        self.safe_zone_check = tk.Checkbutton(
            header,
            text="Safe zones",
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
        self.safe_zone_check.pack(side="right", padx=(0, 8))
        self.safe_zone_platform_check = tk.Checkbutton(
            header,
            text="Platform UI",
            variable=self.safe_zone_platform_var,
            command=self._on_safe_zone_toggle,
            bg=BG,
            fg=MUTED,
            selectcolor=FIELD,
            activebackground=BG,
            activeforeground=TEXT,
            highlightthickness=0,
            bd=0,
            font=self.f_small,
        )
        self.safe_zone_platform_check.pack(side="right", padx=(0, 14))

        self.right_paned = ttk.Panedwindow(right, orient="vertical")
        self.right_paned.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 12))
        self.preview_wrap = tk.Frame(self.right_paned, bg=BORDER)
        self.preview_wrap.grid_rowconfigure(0, weight=1)
        self.preview_wrap.grid_columnconfigure(0, weight=1)
        self.preview_canvas = tk.Canvas(
            self.preview_wrap, bg=PREVIEW_BG, highlightthickness=0, bd=0, takefocus=1
        )
        self.preview_canvas.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        self.video_empty_frame = ttk.Frame(
            self.preview_wrap, style="Panel.TFrame", padding=18
        )
        ttk.Label(
            self.video_empty_frame,
            text="No video loaded",
            style="SectionLight.TLabel",
        ).pack(anchor="center", pady=(0, 6))
        ttk.Label(
            self.video_empty_frame,
            text="Video Overlay Mode uses its own video source.\nLoad a video to add timed titles, overlays and subtitles.",
            style="Hint.TLabel",
            justify="center",
        ).pack(anchor="center", pady=(0, 10))
        ttk.Button(
            self.video_empty_frame,
            text="Open Video…",
            style="Accent.TButton",
            command=self.open_video_dialog,
        ).pack(anchor="center")
        self.right_paned.add(self.preview_wrap, weight=4)
        self.preview_canvas.bind("<Configure>", self._on_preview_configure)
        self.preview_canvas.bind("<ButtonPress-1>", self._on_preview_press)
        self.preview_canvas.bind("<B1-Motion>", self._on_preview_motion)
        self.preview_canvas.bind("<ButtonRelease-1>", self._on_preview_release)
        self.preview_canvas.bind("<Motion>", self._on_preview_hover)
        self.preview_canvas.bind("<Leave>", self._on_preview_leave)

        self.rail_frame = tk.Frame(
            self.right_paned, bg=RAIL_BG, highlightbackground=BORDER, highlightthickness=1
        )
        self.rail_frame.grid_columnconfigure(0, weight=1)
        rail_head = tk.Frame(self.rail_frame, bg=RAIL_BG)
        rail_head.grid(row=0, column=0, sticky="ew", padx=12, pady=(9, 6))
        ttk.Label(
            rail_head, text="SOURCE THUMBNAILS", style="RailTitle.TLabel"
        ).pack(side="left")
        self.thumb_collapse_btn = ttk.Button(
            rail_head,
            text="Collapse",
            style="Small.TButton",
            command=self.toggle_thumb_strip,
        )
        self.thumb_collapse_btn.pack(side="left", padx=(10, 0))
        ttk.Button(
            rail_head,
            text="Refresh Strip",
            style="Small.TButton",
            command=self._on_reextract,
        ).pack(side="left", padx=(5, 0))
        self.rail_status_var = tk.StringVar(value="")
        ttk.Label(
            rail_head, textvariable=self.rail_status_var, style="Rail.TLabel"
        ).pack(side="right")
        transport = tk.Frame(self.rail_frame, bg=RAIL_BG)
        transport.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 6))
        transport_row = tk.Frame(transport, bg=RAIL_BG)
        transport_row.pack(fill="x")
        self.play_pause_btn = ttk.Button(
            transport_row,
            text="Play",
            style="PanelTool.TButton",
            command=self.toggle_playback,
            state="disabled",
        )
        self.play_pause_btn.pack(side="left")
        self.stop_playback_btn = ttk.Button(
            transport_row,
            text="Stop",
            style="Small.TButton",
            command=self.stop_playback,
            state="disabled",
        )
        self.stop_playback_btn.pack(side="left", padx=(5, 0))
        self.prev_frame_btn = ttk.Button(
            transport_row,
            text="Prev Frame",
            style="Small.TButton",
            command=self.playback_previous_frame,
            state="disabled",
        )
        self.prev_frame_btn.pack(side="left", padx=(10, 0))
        self.next_frame_btn = ttk.Button(
            transport_row,
            text="Next Frame",
            style="Small.TButton",
            command=self.playback_next_frame,
            state="disabled",
        )
        self.next_frame_btn.pack(side="left", padx=(5, 0))
        self.prev_subtitle_btn = ttk.Button(
            transport_row,
            text="Prev Subtitle",
            style="Small.TButton",
            command=self.playback_previous_subtitle,
            state="disabled",
        )
        self.prev_subtitle_btn.pack(side="left", padx=(10, 0))
        self.next_subtitle_btn = ttk.Button(
            transport_row,
            text="Next Subtitle",
            style="Small.TButton",
            command=self.playback_next_subtitle,
            state="disabled",
        )
        self.next_subtitle_btn.pack(side="left", padx=(5, 0))
        self.seek_back_btn = ttk.Button(
            transport_row,
            text="−5s",
            style="Small.TButton",
            command=lambda: self.seek_relative(-5.0),
            state="disabled",
        )
        self.seek_back_btn.pack(side="left", padx=(10, 0))
        self.seek_forward_btn = ttk.Button(
            transport_row,
            text="+5s",
            style="Small.TButton",
            command=lambda: self.seek_relative(5.0),
            state="disabled",
        )
        self.seek_forward_btn.pack(side="left", padx=(5, 0))
        self.fullscreen_btn = ttk.Button(
            transport_row,
            text="Full Screen",
            style="Small.TButton",
            command=self.open_fullscreen_preview,
            state="disabled",
        )
        self.fullscreen_btn.pack(side="left", padx=(10, 0))
        self.transport_time_var = tk.StringVar(value="00:00:00.000 / 00:00:00.000")
        self.transport_frame_var = tk.StringVar(value="Frame 0 / 0")
        ttk.Label(
            transport_row, textvariable=self.transport_frame_var, style="Rail.TLabel"
        ).pack(side="right", padx=(8, 0))
        ttk.Label(
            transport_row, textvariable=self.transport_time_var, style="Rail.TLabel"
        ).pack(side="right")
        volume_row = tk.Frame(transport, bg=RAIL_BG)
        volume_row.pack(fill="x", pady=(5, 0))
        ttk.Label(volume_row, text="VOLUME", style="Rail.TLabel").pack(side="left")
        self.playback_volume_var = tk.DoubleVar(value=100.0)
        self.playback_volume_value_var = tk.StringVar(value="100%")
        volume_scale = ttk.Scale(
            volume_row,
            from_=0,
            to=100,
            orient="horizontal",
            variable=self.playback_volume_var,
            command=self._on_playback_volume_changed,
            style="Accent.Horizontal.TScale",
            length=150,
        )
        volume_scale.pack(side="left", padx=(8, 6))
        ttk.Label(
            volume_row,
            textvariable=self.playback_volume_value_var,
            style="Rail.TLabel",
            width=5,
        ).pack(side="left")
        ttk.Label(volume_row, text="DECODE", style="Rail.TLabel").pack(
            side="left", padx=(12, 4)
        )
        self.playback_accel_var = tk.StringVar(value="Auto")
        accel_combo = ttk.Combobox(
            volume_row,
            textvariable=self.playback_accel_var,
            values=["Auto", "Software", "Hardware"],
            state="readonly",
            style="Dark.TCombobox",
            width=9,
        )
        accel_combo.pack(side="left")
        accel_combo.bind("<<ComboboxSelected>>", self._on_playback_accel_changed)
        self.subtitle_burn_check = tk.Checkbutton(
            volume_row,
            text="Burn subtitles into Export Video",
            variable=self.subtitle_burn_in_var,
            bg=RAIL_BG,
            fg=TEXT,
            selectcolor=FIELD,
            activebackground=RAIL_BG,
            activeforeground=TEXT,
            highlightthickness=0,
            bd=0,
            font=self.f_small,
        )
        self.subtitle_burn_check.pack(side="right")
        self.rail_strip_wrap = tk.Frame(self.rail_frame, bg=RAIL_BG)
        self.rail_strip_wrap.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 8))
        self.rail_strip_wrap.grid_columnconfigure(0, weight=1)
        self.rail_canvas = tk.Canvas(
            self.rail_strip_wrap,
            bg=RAIL_BG,
            highlightthickness=0,
            bd=0,
            height=92,
        )
        self.rail_canvas.grid(row=0, column=0, sticky="ew")
        self.rail_scroll = ttk.Scrollbar(
            self.rail_strip_wrap,
            orient="horizontal",
            command=self._rail_scroll_command,
            style="Horizontal.TScrollbar",
        )
        self.rail_scroll.grid(row=1, column=0, sticky="ew")
        self.rail_canvas.configure(xscrollcommand=self._rail_xscroll_set)
        self.rail_canvas.bind("<Configure>", self._on_rail_configure)
        self.rail_canvas.bind("<Button-1>", self._on_rail_click)
        self.rail_canvas.bind("<Motion>", self._on_rail_hover)
        self.rail_canvas.bind("<MouseWheel>", self._on_rail_wheel)
        self.rail_canvas.bind("<Button-4>", lambda e: self.rail_canvas.xview_scroll(-3, "units"))
        self.rail_canvas.bind("<Button-5>", lambda e: self.rail_canvas.xview_scroll(3, "units"))
        self.rail_canvas.bind("<Shift-MouseWheel>", self._on_rail_wheel)
        self.timeline_frame = tk.Frame(self.right_paned, bg=RAIL_BG)
        timeline_header = tk.Frame(self.timeline_frame, bg=RAIL_BG)
        timeline_header.pack(fill="x", pady=(0, 4))
        ttk.Label(
            timeline_header, text="MULTI-TRACK TIMELINE", style="RailTitle.TLabel"
        ).pack(side="left")
        ttk.Button(
            timeline_header,
            text="Fit",
            style="Small.TButton",
            command=self.timeline_fit,
        ).pack(side="left", padx=(10, 0))
        ttk.Button(
            timeline_header,
            text="Zoom −",
            style="Small.TButton",
            command=self.timeline_zoom_out,
        ).pack(side="left", padx=(5, 0))
        ttk.Button(
            timeline_header,
            text="Zoom +",
            style="Small.TButton",
            command=self.timeline_zoom_in,
        ).pack(side="left", padx=(5, 0))
        ttk.Button(
            timeline_header,
            text="◀ Pan",
            style="Small.TButton",
            command=lambda: self.timeline_pan(-1),
        ).pack(side="left", padx=(10, 0))
        ttk.Button(
            timeline_header,
            text="Pan ▶",
            style="Small.TButton",
            command=lambda: self.timeline_pan(1),
        ).pack(side="left", padx=(5, 0))
        self.timeline_zoom_var = tk.StringVar(value="Fit")
        ttk.Label(
            timeline_header, textvariable=self.timeline_zoom_var, style="Rail.TLabel"
        ).pack(side="right")
        self.timeline_canvas = tk.Canvas(
            self.timeline_frame,
            bg="#081017",
            highlightthickness=1,
            highlightbackground=BORDER,
            bd=0,
            height=170,
        )
        self.timeline_canvas.pack(fill="x")
        self.timeline_canvas.bind("<Configure>", self._on_timeline_configure)
        self.timeline_canvas.bind("<Button-1>", self._on_timeline_click)
        self.timeline_canvas.bind("<B1-Motion>", self._on_timeline_drag)
        self.timeline_canvas.bind("<ButtonRelease-1>", self._on_timeline_release)
        self.timeline_canvas.bind("<MouseWheel>", self._on_timeline_wheel)
        self.timeline_canvas.bind("<Button-4>", lambda e: self.timeline_zoom_in())
        self.timeline_canvas.bind("<Button-5>", lambda e: self.timeline_zoom_out())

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
        self._build_subtitles_section()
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
        override = env_compat("CONFIG_DIR")
        if override:
            return os.path.expanduser(override)
        legacy = os.path.join(
            os.environ.get("XDG_CONFIG_HOME")
            or os.path.join(os.path.expanduser("~"), ".config"),
            "titlegui",
        )
        if os.path.isdir(legacy):
            return legacy
        if sys.platform == "darwin":
            return os.path.join(
                os.path.expanduser("~/Library/Application Support"), "Titler", "config"
            )
        if sys.platform.startswith("win"):
            base = os.environ.get("APPDATA") or os.path.join(
                os.path.expanduser("~"), "AppData", "Roaming"
            )
            return os.path.join(base, "Titler", "config")
        return legacy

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
            text="Runs locally on CPU and writes a transparent PNG alongside Titler's processed assets. Your source image and its alpha are preserved.",
            style="Hint.TLabel",
            wraplength=330,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))

    def _build_subtitles_section(self):
        _wrapper, body = self._build_collapsible(
            self.left_inner,
            "SUBTITLES",
            "subtitles_panel",
            pack_wrapper=False,
            padx=14,
            pady=(11, 0),
            default_expanded=True,
        )
        self._subtitles_panel_outer = self._sections["subtitles_panel"]["wrapper"]
        self.subtitle_panel_summary_var = tk.StringVar(value="")
        ttk.Label(
            body,
            textvariable=self.subtitle_panel_summary_var,
            style="Hint.TLabel",
            wraplength=340,
            justify="left",
        ).pack(anchor="w", pady=(0, 5))
        ttk.Button(
            body,
            text="Open Subtitle Editor…",
            style="PanelTool.TButton",
            command=self.open_subtitle_editor,
        ).pack(fill="x", pady=(0, 4))
        starter_row = ttk.Frame(body, style="Panel.TFrame")
        starter_row.pack(fill="x", pady=(0, 4))
        ttk.Button(
            starter_row, text="Generate…", style="Small.TButton",
            command=self.auto_subtitles_dialog,
        ).pack(side="left", fill="x", expand=True)
        ttk.Button(
            starter_row, text="Import…", style="Small.TButton",
            command=self.import_srt_dialog,
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))
        ttk.Button(
            starter_row, text="Add Cue", style="Small.TButton",
            command=self._add_subtitle_action,
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))
        row = ttk.Frame(body, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        ttk.Label(
            row, text="Mode", style="PanelMuted.TLabel", width=8, anchor="w"
        ).pack(side="left")
        vars_map = {}
        self.subtitle_panel_vars = vars_map
        style = self.subtitle_style
        mode_var = tk.StringVar(
            value=SUBTITLE_LABEL_BY_MODE.get(style.get("mode", "line"), "Line-by-line")
        )
        vars_map["mode"] = mode_var
        ttk.Combobox(
            row,
            textvariable=mode_var,
            values=[label for label, _mode in SUBTITLE_MODE_OPTIONS],
            state="readonly",
            style="Dark.TCombobox",
            width=22,
        ).pack(side="left", fill="x", expand=True)
        row = ttk.Frame(body, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        ttk.Label(
            row, text="Align", style="PanelMuted.TLabel", width=8, anchor="w"
        ).pack(side="left")
        align_var = tk.StringVar(value=str(style.get("align", "center")).capitalize())
        vars_map["align"] = align_var
        ttk.Combobox(
            row,
            textvariable=align_var,
            values=["Left", "Center", "Right"],
            state="readonly",
            style="Dark.TCombobox",
            width=9,
        ).pack(side="left")
        self._subtitle_panel_entry(row, "font_size", "Size", str(style.get("font_size", 42)), 6)
        self._subtitle_panel_entry(row, "x", "X", str(style.get("x", 0)), 6)
        self._subtitle_panel_entry(row, "y", "Y", str(style.get("y", 0)), 6)
        row = ttk.Frame(body, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        self._subtitle_panel_entry(
            row, "font_family", "Font", str(style.get("font_family", default_font_family())), 18
        )
        row = ttk.Frame(body, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        self._subtitle_panel_entry(row, "color", "Text", str(style.get("color", "#FFFFFF")), 8)
        self._subtitle_panel_entry(
            row, "active_color", "Active", str(style.get("active_color", "#F5B041")), 8
        )
        self._subtitle_panel_entry(
            row, "inactive_color", "Inactive", str(style.get("inactive_color", "#FFFFFF")), 8
        )
        row = ttk.Frame(body, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        self._subtitle_panel_entry(
            row, "bg_opacity", "BG %", str(style.get("bg_opacity", 70)), 5
        )
        self._subtitle_panel_entry(
            row, "bg_corner_radius", "Radius", str(style.get("bg_corner_radius", 10)), 5
        )
        self._subtitle_panel_entry(
            row, "bg_pad_x", "Pad X", str(style.get("bg_pad_x", 12)), 5
        )
        self._subtitle_panel_entry(
            row, "bg_pad_y", "Pad Y", str(style.get("bg_pad_y", 6)), 5
        )
        row = ttk.Frame(body, style="Panel.TFrame")
        row.pack(fill="x", pady=3)
        self._subtitle_panel_entry(
            row, "bg_color", "BG", str(style.get("bg_color", "#000000")), 8
        )
        outline_var = tk.BooleanVar(value=bool(style.get("outline", True)))
        shadow_var = tk.BooleanVar(value=bool(style.get("shadow", True)))
        bg_var = tk.BooleanVar(value=bool(style.get("bg_enabled", False)))
        vars_map["outline"] = outline_var
        vars_map["shadow"] = shadow_var
        vars_map["bg_enabled"] = bg_var
        for label, var in (
            ("Outline", outline_var),
            ("Shadow", shadow_var),
            ("Background", bg_var),
        ):
            tk.Checkbutton(
                row,
                text=label,
                variable=var,
                bg=PANEL,
                fg=TEXT,
                selectcolor=FIELD,
                activebackground=PANEL,
                activeforeground=TEXT,
                highlightthickness=0,
                bd=0,
                font=self.f_small,
            ).pack(side="left", padx=(0, 8))
        ttk.Button(
            body,
            text="Apply Style to All Subtitles",
            style="Accent.TButton",
            command=self.apply_subtitle_panel_style,
        ).pack(fill="x", pady=(5, 3))
        ttk.Label(
            body,
            text="Subtitles live on their own track and never render in Title Card Mode. Use the editor for individual cue overrides and word timing.",
            style="Hint.TLabel",
            wraplength=340,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))
        self._load_subtitle_panel_vars()

    def _subtitle_panel_entry(self, parent, key, label, default, width):
        ttk.Label(
            parent, text=label, style="PanelMuted.TLabel", anchor="w"
        ).pack(side="left", padx=(0, 3))
        var = tk.StringVar(value=str(default))
        self.subtitle_panel_vars[key] = var
        ttk.Entry(
            parent, textvariable=var, style="Dark.TEntry", width=width
        ).pack(side="left", padx=(0, 8))

    def _load_subtitle_panel_vars(self):
        vars_map = getattr(self, "subtitle_panel_vars", {}) or {}
        style = getattr(self, "subtitle_style", {})
        if not vars_map or not style:
            return
        try:
            if "mode" in vars_map:
                vars_map["mode"].set(
                    SUBTITLE_LABEL_BY_MODE.get(style.get("mode", "line"), "Line-by-line")
                )
            if "align" in vars_map:
                vars_map["align"].set(str(style.get("align", "center")).capitalize())
            for key in (
                "font_family", "font_size", "x", "y", "color", "active_color",
                "inactive_color", "bg_opacity", "bg_corner_radius", "bg_pad_x",
                "bg_pad_y", "bg_color",
            ):
                if key in vars_map:
                    vars_map[key].set(str(style.get(key, vars_map[key].get())))
            for key in ("outline", "shadow", "bg_enabled"):
                if key in vars_map:
                    vars_map[key].set(bool(style.get(key, False)))
            if self.subtitle_panel_summary_var is not None:
                flags = sum(
                    1 for cue in self._subtitle_layers() for _flag in (cue.get("discrepancies") or [])
                )
                self.subtitle_panel_summary_var.set(
                    f"{len(self._subtitle_layers())} cues · one dedicated subtitle track"
                    + (f" · {flags} flagged" if flags else "")
                )
        except (tk.TclError, TypeError, ValueError):
            pass

    def _subtitle_panel_updates(self):
        vars_map = getattr(self, "subtitle_panel_vars", {}) or {}
        if not vars_map:
            return None
        try:
            updates = {
                "mode": SUBTITLE_MODE_BY_LABEL.get(vars_map["mode"].get(), "line"),
                "align": str(vars_map["align"].get() or "center").lower(),
                "font_family": str(vars_map["font_family"].get() or default_font_family()),
                "font_size": int(round(float(vars_map["font_size"].get()))),
                "x": int(round(float(vars_map["x"].get()))),
                "y": int(round(float(vars_map["y"].get()))),
                "color": normalize_hex_color(vars_map["color"].get(), "#FFFFFF"),
                "active_color": normalize_hex_color(vars_map["active_color"].get(), "#F5B041"),
                "inactive_color": normalize_hex_color(vars_map["inactive_color"].get(), "#FFFFFF"),
                "bg_opacity": int(round(float(vars_map["bg_opacity"].get()))),
                "bg_corner_radius": int(round(float(vars_map["bg_corner_radius"].get()))),
                "bg_pad_x": int(round(float(vars_map["bg_pad_x"].get()))),
                "bg_pad_y": int(round(float(vars_map["bg_pad_y"].get()))),
                "bg_color": normalize_hex_color(vars_map["bg_color"].get(), "#000000"),
                "outline": bool(vars_map["outline"].get()),
                "shadow": bool(vars_map["shadow"].get()),
                "bg_enabled": bool(vars_map["bg_enabled"].get()),
            }
        except (KeyError, TypeError, ValueError):
            return None
        if updates["align"] not in {"left", "center", "right"}:
            updates["align"] = "center"
        return updates

    def apply_subtitle_panel_style(self):
        updates = self._subtitle_panel_updates()
        if updates is None:
            self._set_status("Enter valid subtitle style values", "error")
            return
        self.apply_subtitle_track_style(updates)
        self._load_subtitle_panel_vars()
        self._set_status(
            f"Applied subtitle style to {len(self._subtitle_layers())} cues", "ok"
        )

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
        self.subtitle_editor_btn = ttk.Button(
            body,
            text="Subtitle Editor…",
            style="PanelTool.TButton",
            command=self.open_subtitle_editor,
        )
        self.subtitle_editor_btn.pack(fill="x", pady=(0, 4))
        self.export_ass_btn = ttk.Button(
            body,
            text="Export .ASS (Styled / Karaoke)…",
            style="Small.TButton",
            command=self.export_ass_dialog,
        )
        self.export_ass_btn.pack(fill="x", pady=(0, 4))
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
        self.root.bind("<space>", self._on_space)
        self.root.bind("<F11>", lambda _e: self.open_fullscreen_preview() or "break")
        for key_name in ("Left", "Right", "Up", "Down"):
            self.root.bind(f"<{key_name}>", self._on_arrow)
            self.root.bind(f"<Shift-{key_name}>", self._on_arrow)

    def _on_space(self, event=None):
        if self._focus_in_text_input():
            return None
        widget = self.root.focus_get()
        if widget is not None and widget.winfo_class() in {
            "TButton",
            "Button",
            "TCheckbutton",
            "Checkbutton",
            "TRadiobutton",
            "Radiobutton",
        }:
            return None
        self.toggle_playback()
        return "break"

    def open_fullscreen_preview(self):
        if self.base_full is None and self._playback_frame is None:
            self._set_status("Open media before using full-screen preview", "normal")
            return
        if (
            self.fullscreen_window is not None
            and self.fullscreen_window.winfo_exists()
        ):
            self.fullscreen_window.focus_force()
            return
        window = tk.Toplevel(self.root)
        self.fullscreen_window = window
        window.configure(bg="#000000")
        try:
            window.attributes("-fullscreen", True)
        except tk.TclError:
            pass
        canvas = tk.Canvas(
            window, bg="#000000", highlightthickness=0, bd=0, takefocus=1
        )
        canvas.pack(fill="both", expand=True)
        self.fullscreen_canvas = canvas
        window.protocol("WM_DELETE_WINDOW", self.close_fullscreen_preview)
        window.bind("<Escape>", lambda _e: self.close_fullscreen_preview())
        canvas.bind("<Escape>", lambda _e: self.close_fullscreen_preview())
        window.bind("<space>", lambda _e: self._on_space(_e))
        canvas.bind(
            "<Configure>",
            lambda _e: self._update_fullscreen_image(
                self._last_rendered_preview
            ),
        )
        canvas.focus_set()
        self._set_status(
            "Full-screen preview — press Escape to return to the editor",
            "normal",
        )
        if self._last_rendered_preview is not None:
            self.root.after(
                10, lambda: self._update_fullscreen_image(self._last_rendered_preview)
            )
        else:
            self._refresh_preview()

    def close_fullscreen_preview(self):
        window = self.fullscreen_window
        self.fullscreen_window = None
        self.fullscreen_canvas = None
        self._fullscreen_photo = None
        if window is not None:
            try:
                window.destroy()
            except tk.TclError:
                pass
        try:
            self.preview_canvas.focus_set()
        except tk.TclError:
            pass
        return "break"

    def _update_fullscreen_image(self, rendered):
        window = self.fullscreen_window
        canvas = self.fullscreen_canvas
        if (
            rendered is None
            or window is None
            or canvas is None
            or not window.winfo_exists()
        ):
            return
        cw = max(1, canvas.winfo_width())
        ch = max(1, canvas.winfo_height())
        rw, rh = rendered.size
        if rw <= 0 or rh <= 0:
            return
        scale = min(cw / float(rw), ch / float(rh))
        nw = max(1, int(round(rw * scale)))
        nh = max(1, int(round(rh * scale)))
        try:
            if rendered.mode != "RGB":
                rendered = rendered.convert("RGB")
            resized = (
                rendered.resize((nw, nh), Image.Resampling.LANCZOS)
                if (nw, nh) != rendered.size
                else rendered
            )
            photo = ImageTk.PhotoImage(resized)
        except Exception:
            return
        self._fullscreen_photo = photo
        canvas.delete("all")
        canvas.create_image(
            cw // 2, ch // 2, anchor="center", image=photo
        )

    def _on_escape(self, _event=None):
        if (
            self.fullscreen_window is not None
            and self.fullscreen_window.winfo_exists()
        ):
            return self.close_fullscreen_preview()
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
            "subtitle_cues": copy.deepcopy(getattr(self, "subtitle_cues", [])),
            "subtitle_style": copy.deepcopy(getattr(self, "subtitle_style", {})),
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
        self._project_dirty = True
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
            self.subtitle_cues = copy.deepcopy(snapshot.get("subtitle_cues", []))
            if isinstance(snapshot.get("subtitle_style"), dict):
                self.subtitle_style.update(copy.deepcopy(snapshot["subtitle_style"]))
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
            self._load_subtitle_panel_vars()
            self._refresh_subtitle_editor()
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
        for layer in getattr(self, "subtitle_cues", []):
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
            "subtitles_panel",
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
        if self.mode == "video" and "subtitles_panel" in self._sections:
            blocks.append((self._sections["subtitles_panel"]["wrapper"], (11, 0)))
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
        self._transition_controls_enabled = bool(enabled)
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
        if self.media_kind == "video":
            return float(getattr(self, "playback_time", 0.0) or 0.0)
        if (
            self.media_kind == "video"
            and self.video_timestamps
            and self.selected_frame is not None
            and 0 <= self.selected_frame < len(self.video_timestamps)
        ):
            return float(self.video_timestamps[self.selected_frame])
        return 0.0

    def _preview_layout_metrics(self):
        canvas = self.preview_canvas
        if canvas is None:
            return None
        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        if cw < 20 or ch < 20:
            return None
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
        fit_scale = min(avail_w / full_w, avail_h / full_h)
        mode = getattr(self, "preview_view_mode", "fit")
        if mode == "actual":
            scale = 1.0
            pw = max(2, int(round(full_w * scale)))
            ph = max(2, int(round(full_h * scale)))
        elif mode == "zoom":
            scale = max(0.02, fit_scale * max(0.25, min(8.0, float(self.preview_view_zoom))))
            pw = max(2, int(round(full_w * scale)))
            ph = max(2, int(round(full_h * scale)))
        ox = (cw - pw) // 2
        oy = (ch - ph) // 2
        return cw, ch, pw, ph, float(scale), ox, oy

    def set_preview_view_mode(self, mode):
        if mode == "actual":
            self.preview_view_mode = "actual"
            self.preview_view_zoom = 1.0
            label = "100%"
        else:
            self.preview_view_mode = "fit"
            self.preview_view_zoom = 1.0
            label = "Fit"
        if getattr(self, "preview_zoom_var", None) is not None:
            self.preview_zoom_var.set(label)
        if self.base_full is not None or self._playback_frame is not None:
            self._refresh_preview()

    def preview_zoom(self, direction):
        if self.preview_view_mode != "zoom":
            self.preview_view_mode = "zoom"
            self.preview_view_zoom = 1.0
        self.preview_view_zoom = max(
            0.25, min(8.0, self.preview_view_zoom * (1.25 if direction > 0 else 0.8))
        )
        if getattr(self, "preview_zoom_var", None) is not None:
            self.preview_zoom_var.set(f"{int(round(self.preview_view_zoom * 100))}% of fit")
        if self.base_full is not None or self._playback_frame is not None:
            self._refresh_preview()

    def detach_preview(self):
        if (
            self.preview_detached_window is not None
            and self.preview_detached_window.winfo_exists()
        ):
            self._close_detached_preview()
            return
        window = tk.Toplevel(self.root)
        self.preview_detached_window = window
        window.title("Titler — Detached Preview")
        window.configure(bg="#000000")
        window.geometry("960x600+80+80")
        window.minsize(320, 180)
        canvas = tk.Canvas(window, bg="#000000", highlightthickness=0, bd=0)
        canvas.pack(fill="both", expand=True)
        self.preview_detached_canvas = canvas
        window.protocol("WM_DELETE_WINDOW", self._close_detached_preview)
        window.bind("<Escape>", lambda _e: self._close_detached_preview())
        canvas.bind("<Escape>", lambda _e: self._close_detached_preview())
        window.bind("<space>", lambda _e: self._on_space(_e))
        canvas.bind(
            "<Configure>",
            lambda _e: self._update_detached_preview_image(self._last_rendered_preview),
        )
        if self.detach_preview_btn is not None:
            self.detach_preview_btn.configure(text="Attach Preview")
        if self._last_rendered_preview is not None:
            self.root.after(
                10, lambda: self._update_detached_preview_image(self._last_rendered_preview)
            )
        elif self.base_full is not None:
            self._refresh_preview()

    def _close_detached_preview(self):
        window = self.preview_detached_window
        self.preview_detached_window = None
        self.preview_detached_canvas = None
        self._preview_detached_photo = None
        if window is not None:
            try:
                window.destroy()
            except tk.TclError:
                pass
        if self.detach_preview_btn is not None:
            try:
                self.detach_preview_btn.configure(text="Detach Preview")
            except tk.TclError:
                pass
        return "break"

    def _update_detached_preview_image(self, rendered):
        window = self.preview_detached_window
        canvas = self.preview_detached_canvas
        if rendered is None or window is None or canvas is None:
            return
        try:
            if not window.winfo_exists():
                return
            cw = max(1, canvas.winfo_width()); ch = max(1, canvas.winfo_height())
            rw, rh = rendered.size
            scale = min(cw / float(rw), ch / float(rh))
            nw = max(1, int(round(rw * scale))); nh = max(1, int(round(rh * scale)))
            img = rendered.convert("RGB") if rendered.mode != "RGB" else rendered
            if (nw, nh) != img.size:
                img = img.resize((nw, nh), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self._preview_detached_photo = photo
            canvas.delete("all")
            canvas.create_image(cw // 2, ch // 2, anchor="center", image=photo)
        except tk.TclError:
            pass

    def _update_transport_state(self):
        video_ready = bool(
            self.media_kind == "video"
            and self.video_info is not None
            and self._video_duration() > 0
        )
        state = "normal" if video_ready else "disabled"
        for button in (
            getattr(self, "play_pause_btn", None),
            getattr(self, "stop_playback_btn", None),
            getattr(self, "prev_frame_btn", None),
            getattr(self, "next_frame_btn", None),
            getattr(self, "seek_back_btn", None),
            getattr(self, "seek_forward_btn", None),
            getattr(self, "fullscreen_btn", None),
        ):
            if button is not None:
                try:
                    button.configure(state=state)
                except tk.TclError:
                    pass
        if self.play_pause_btn is not None:
            try:
                self.play_pause_btn.configure(
                    text="Pause" if self.playback_active else "Play"
                )
            except tk.TclError:
                pass
        subtitle_state = (
            "normal"
            if video_ready and self._sorted_subtitle_layers()
            else "disabled"
        )
        for button in (
            getattr(self, "prev_subtitle_btn", None),
            getattr(self, "next_subtitle_btn", None),
        ):
            if button is not None:
                try:
                    button.configure(state=subtitle_state)
                except tk.TclError:
                    pass
        if (
            getattr(self, "playback_volume_var", None) is not None
            and self.playback_volume_value_var is not None
        ):
            try:
                value = int(round(float(self.playback_volume_var.get())))
            except (TypeError, ValueError, tk.TclError):
                value = int(round(float(self.playback_volume)))
            self.playback_volume = max(0.0, min(100.0, float(value)))
            self.playback_volume_value_var.set(f"{int(round(self.playback_volume))}%")

    def _playback_total_frames(self):
        duration = self._video_duration()
        info = self.video_info or {}
        try:
            fps = float(info.get("fps") or 30.0)
        except (TypeError, ValueError):
            fps = 30.0
        if duration <= 0 or fps <= 0:
            return 0, fps
        return max(1, int(round(duration * fps))), fps

    def _update_transport_position(self):
        duration = self._video_duration()
        current = max(0.0, min(duration if duration > 0 else 0.0, float(self.playback_time)))
        total_frames, fps = self._playback_total_frames()
        if total_frames > 0 and fps > 0:
            frame_number = min(
                total_frames, int(current * fps + 1e-6) + 1
            )
        else:
            frame_number = 0
        if self.transport_time_var is not None:
            self.transport_time_var.set(
                f"{format_timecode(current)} / {format_timecode(duration)}"
            )
        if self.transport_frame_var is not None:
            self.transport_frame_var.set(
                f"Frame {frame_number} / {total_frames}"
            )

    def _reset_playback_state(self):
        self._stop_playback_timer()
        self._stop_playback_stream()
        self._stop_playback_audio()
        self.playback_active = False
        self.playback_paused = True
        self.playback_time = 0.0
        self._playback_frame = None
        self._playback_frame_time = 0.0
        self._playback_preview_dims = (0, 0)
        self._playback_frame_job_id += 1
        with self._playback_frames_lock:
            self._playback_frames.clear()
        self._waveform_peaks = []
        if self.playback_volume_var is None:
            pass
        self._update_transport_state()
        self._update_transport_position()

    def _stop_playback_timer(self):
        if self._playback_after is not None:
            try:
                self.root.after_cancel(self._playback_after)
            except tk.TclError:
                pass
            self._playback_after = None

    def _stop_playback_stream(self):
        self._playback_stream_id += 1
        stop = getattr(self, "_playback_stream_stop", None)
        if stop is not None:
            stop.set()
        proc = getattr(self, "_playback_stream_proc", None)
        self._playback_stream_proc = None
        if proc is not None:
            try:
                proc.terminate()
            except OSError:
                pass
            try:
                proc.wait(timeout=1.0)
            except Exception:
                try:
                    proc.kill()
                except OSError:
                    pass
            try:
                if proc.stdout is not None:
                    proc.stdout.close()
            except OSError:
                pass
        with self._playback_frames_lock:
            self._playback_frames.clear()

    def _build_playback_hwaccel_candidates(self):
        override = str(env_compat("PLAYBACK_HWDEC", "") or "").strip().lower()
        if override in {"0", "off", "no", "none", "software"}:
            return []
        ffmpeg = playback_ffmpeg_path()
        try:
            result = subprocess.run(
                [ffmpeg, "-hide_banner", "-hwaccels"],
                capture_output=True,
                text=True,
                timeout=3,
            )
        except Exception:
            return []
        methods = (result.stdout or "").lower()
        candidates = []
        if sys.platform.startswith("linux"):
            env_device = str(env_compat("VAAPI_DEVICE", "") or "").strip()
            devices = []
            if env_device:
                devices = [env_device]
            else:
                try:
                    devices = sorted(glob.glob("/dev/dri/renderD*"))
                except Exception:
                    devices = []
            if "vaapi" in methods:
                for device in devices:
                    if os.path.exists(device):
                        candidates.append(
                            {"type": "vaapi", "device": device, "ffmpeg": ffmpeg}
                        )
            if "qsv" in methods:
                for device in devices:
                    if os.path.exists(device):
                        candidates.append(
                            {"type": "qsv", "device": device, "ffmpeg": ffmpeg}
                        )
            cuda_opt_in = str(env_compat("PLAYBACK_CUDA", "") or "").strip().lower() in {
                "1", "true", "yes", "on",
            }
            if "cuda" in methods and cuda_opt_in:
                candidates.append({"type": "cuda", "ffmpeg": ffmpeg})
        elif sys.platform == "darwin":
            if "videotoolbox" in methods:
                candidates.append({"type": "videotoolbox", "ffmpeg": ffmpeg})
        elif sys.platform.startswith("win"):
            for accel in ("d3d11va", "dxva2"):
                if accel in methods:
                    candidates.append({"type": accel, "ffmpeg": ffmpeg})
        return candidates

    def _detect_playback_hwaccel(self, refresh=False):
        mode = str(getattr(self, "playback_acceleration_mode", "auto") or "auto")
        if mode == "software":
            return None
        if refresh or getattr(self, "_playback_hwaccel_candidates", None) is None:
            self._playback_hwaccel_candidates = self._build_playback_hwaccel_candidates()
            self._playback_hwaccel_index = 0
        candidates = self._playback_hwaccel_candidates or []
        index = int(getattr(self, "_playback_hwaccel_index", 0) or 0)
        if 0 <= index < len(candidates):
            self._playback_hwaccel_cache = candidates[index]
            return candidates[index]
        self._playback_hwaccel_cache = None
        return None

    def _on_playback_accel_changed(self, _event=None):
        if self.playback_accel_var is None:
            return
        label = str(self.playback_accel_var.get() or "Auto").lower()
        self.playback_acceleration_mode = (
            "software" if label.startswith("soft") else
            "hardware" if label.startswith("hard") else "auto"
        )
        self._playback_hwaccel_candidates = None
        self._playback_hwaccel_index = 0
        self._playback_hwaccel_cache = "unset"
        if self.playback_active:
            metrics = self._preview_layout_metrics()
            if metrics is not None:
                self._playback_frame = None
                self._start_playback_stream(
                    self.playback_time, (metrics[2], metrics[3])
                )
        hw = self._detect_playback_hwaccel()
        self._set_status(
            f"Playback decoding: {hw.get('type') if hw else 'software'}"
            + (f" ({hw.get('device')})" if hw and hw.get("device") else ""),
            "normal",
        )

    def _playback_backend_diagnostics(self):
        try:
            python_vlc = importlib.util.find_spec("vlc") is not None
        except Exception:
            python_vlc = False
        libvlc = ctypes.util.find_library("vlc")
        if not libvlc:
            for candidate in (
                "/usr/lib/libvlc.so",
                "/usr/lib/x86_64-linux-gnu/libvlc.so",
                "/opt/homebrew/lib/libvlc.dylib",
                "/usr/local/lib/libvlc.dylib",
            ):
                if os.path.isfile(candidate):
                    libvlc = candidate
                    break
        return {
            "audio_backend": "mpv" if shutil.which("mpv") else "silent-wall-clock",
            "mpv": shutil.which("mpv") or "",
            "python_vlc": python_vlc,
            "libvlc": libvlc or "",
            "ffmpeg": playback_ffmpeg_path(),
            "acceleration_mode": getattr(self, "playback_acceleration_mode", "auto"),
            "hardware_acceleration": self._detect_playback_hwaccel(),
            "hardware_candidates": list(getattr(self, "_playback_hwaccel_candidates", None) or []),
        }

    def _playback_thread_count(self):
        override = str(
            env_compat("PLAYBACK_THREADS", "") or ""
        ).strip()
        if override:
            try:
                value = int(override)
                if value > 0:
                    return min(value, 16)
            except ValueError:
                pass
        cpu = os.cpu_count() or 2
        return max(1, min(4, cpu))

    def _start_playback_stream(self, start_time, dims):
        self._stop_playback_stream()
        if not self.media_path or not dims:
            return False
        pw, ph = int(dims[0]), int(dims[1])
        if pw < 8 or ph < 8:
            return False
        fps_text = f"{float(self.playback_preview_fps):.6f}".rstrip("0").rstrip(".") or "25"
        hw = self._detect_playback_hwaccel()
        ffmpeg = hw["ffmpeg"] if hw else playback_ffmpeg_path()
        src_w, src_h = self.media_natural
        if src_w > 0 and src_h > 0:
            scale_factor = min(pw / float(src_w), ph / float(src_h))
            fit_w = max(2, int(math.floor(src_w * scale_factor / 2.0)) * 2)
            fit_h = max(2, int(math.floor(src_h * scale_factor / 2.0)) * 2)
            fit_w = min(fit_w, pw)
            fit_h = min(fit_h, ph)
        else:
            fit_w, fit_h = pw, ph
        pad_filter = (
            f"pad={pw}:{ph}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
        )
        cmd = [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-threads",
            str(self._playback_thread_count()),
        ]
        hwaccel_used = False
        software_vf = (
            f"scale={fit_w}:{fit_h}:flags=fast_bilinear,format=rgb24,{pad_filter}"
        )
        if hw and hw.get("type") == "vaapi":
            cmd += [
                "-hwaccel",
                "vaapi",
                "-hwaccel_device",
                hw["device"],
                "-hwaccel_output_format",
                "vaapi",
            ]
            vf = (
                f"scale_vaapi=w={fit_w}:h={fit_h},"
                f"hwdownload,format=nv12,format=rgb24,{pad_filter}"
            )
            hwaccel_used = True
        elif hw and hw.get("type") == "qsv":
            cmd += ["-hwaccel", "qsv", "-qsv_device", hw["device"]]
            vf = software_vf
            hwaccel_used = True
        elif hw and hw.get("type") in {
            "cuda", "videotoolbox", "d3d11va", "dxva2",
        }:
            cmd += ["-hwaccel", hw["type"]]
            vf = software_vf
            hwaccel_used = True
        else:
            vf = software_vf
        cmd += [
            "-ss",
            f"{max(0.0, float(start_time)):.6f}",
            "-i",
            self.media_path,
            "-map",
            "0:v:0",
            "-an",
            "-sn",
            "-vf",
            vf,
            "-r",
            fps_text,
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ]
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                bufsize=max(65536, pw * ph * 3),
            )
        except OSError:
            return False
        self._playback_stream_id += 1
        stream_id = self._playback_stream_id
        stop_event = threading.Event()
        self._playback_stream_stop = stop_event
        self._playback_stream_proc = proc
        self._playback_preview_dims = (pw, ph)
        frame_bytes = pw * ph * 3
        preview_fps = max(1.0, float(self.playback_preview_fps))
        base_start = max(0.0, float(start_time))

        def work():
            frame_index = 0
            wall_start = time.monotonic()
            lead_seconds = 0.08
            try:
                while not stop_event.is_set() and stream_id == self._playback_stream_id:
                    data = proc.stdout.read(frame_bytes)
                    if len(data) < frame_bytes:
                        break
                    try:
                        image = Image.frombytes("RGB", (pw, ph), data)
                    except Exception:
                        continue
                    pts = base_start + frame_index / preview_fps
                    frame_index += 1
                    due = (pts - base_start) - lead_seconds
                    delay = due - (time.monotonic() - wall_start)
                    if delay > 0 and stop_event.wait(min(delay, 0.5)):
                        break
                    with self._playback_frames_lock:
                        if stop_event.is_set() or stream_id != self._playback_stream_id:
                            break
                        self._playback_frames.append((pts, image))
            except Exception:
                pass
            if (
                frame_index == 0
                and not stop_event.is_set()
                and stream_id == self._playback_stream_id
                and hwaccel_used
            ):
                self.ui_queue.put(
                    ("playback_stream_failed", stream_id, base_start, (pw, ph))
                )

        thread = threading.Thread(target=work, daemon=True)
        self._playback_stream_thread = thread
        thread.start()
        return True

    def _on_playback_stream_failed(self, stream_id, start_time, dims):
        if stream_id != self._playback_stream_id or not self.playback_active:
            return
        candidates = getattr(self, "_playback_hwaccel_candidates", None) or []
        self._playback_hwaccel_index = int(
            getattr(self, "_playback_hwaccel_index", 0) or 0
        ) + 1
        self._playback_hwaccel_cache = "unset"
        if self._playback_hwaccel_index >= len(candidates):
            self._playback_hwaccel_candidates = []
            self._playback_hwaccel_index = 0
            self._set_status(
                "Hardware playback unavailable or failed; falling back to software decoding",
                "normal",
            )
        self._start_playback_stream(self.playback_time, dims)

    def _playback_audio_command(self, command, timeout=0.15):
        if not self._playback_audio_available or not self._playback_audio_socket:
            return None
        proc = self._playback_audio_proc
        if proc is None or proc.poll() is not None:
            self._playback_audio_available = False
            return None
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            sock.connect(self._playback_audio_socket)
            self._playback_audio_request_id += 1
            request_id = self._playback_audio_request_id
            payload = json.dumps(
                {"command": list(command), "request_id": request_id}
            ).encode("utf-8") + b"\n"
            sock.sendall(payload)
            buffer = b""
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                buffer += chunk
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    try:
                        data = json.loads(line.decode("utf-8"))
                    except Exception:
                        continue
                    if data.get("request_id") == request_id:
                        return data
            return None
        except (OSError, ValueError):
            return None
        finally:
            try:
                sock.close()
            except OSError:
                pass

    def _stop_playback_audio(self):
        proc = getattr(self, "_playback_audio_proc", None)
        self._playback_audio_proc = None
        sock_path = getattr(self, "_playback_audio_socket", "")
        self._playback_audio_socket = ""
        self._playback_audio_available = False
        self._playback_audio_bias = None
        if proc is not None:
            try:
                proc.terminate()
            except OSError:
                pass
            try:
                proc.wait(timeout=0.8)
            except Exception:
                try:
                    proc.kill()
                except OSError:
                    pass
        if sock_path:
            try:
                if os.path.exists(sock_path):
                    os.remove(sock_path)
            except OSError:
                pass

    def _start_playback_audio(self, start_time):
        self._stop_playback_audio()
        mpv = shutil.which("mpv")
        if not mpv or not self.media_path:
            return False
        sock_dir = self.tmp_root or tempfile.gettempdir()
        sock_path = os.path.join(sock_dir, f"mpv-{uuid.uuid4().hex[:8]}.sock")
        if len(sock_path) > 100:
            sock_path = os.path.join("/tmp", f"tg-{uuid.uuid4().hex[:8]}.sock")
        try:
            if os.path.exists(sock_path):
                os.remove(sock_path)
        except OSError:
            pass
        cmd = [
            mpv,
            "--no-config",
            "--no-video",
            "--no-terminal",
            "--really-quiet",
            "--audio-display=no",
            f"--input-ipc-server={sock_path}",
            f"--start={max(0.0, float(start_time)):.3f}",
            f"--volume={int(round(self.playback_volume))}",
            self.media_path,
        ]
        try:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            return False
        deadline = time.monotonic() + 0.6
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                break
            if os.path.exists(sock_path):
                break
            time.sleep(0.02)
        if proc.poll() is not None or not os.path.exists(sock_path):
            try:
                proc.terminate()
            except OSError:
                pass
            return False
        self._playback_audio_proc = proc
        self._playback_audio_socket = sock_path
        self._playback_audio_available = True
        self._playback_audio_bias = None
        deadline = time.monotonic() + 0.5
        while time.monotonic() < deadline:
            if self._query_playback_audio_time() is not None:
                break
            if proc.poll() is not None:
                break
            time.sleep(0.02)
        return True

    def _query_playback_audio_time(self):
        if not self._playback_audio_available:
            return None
        response = self._playback_audio_command(["get_property", "time-pos"])
        if not isinstance(response, dict):
            return None
        if response.get("error") not in {"success", None}:
            return None
        data = response.get("data")
        try:
            return float(data)
        except (TypeError, ValueError):
            return None

    def _start_playback_clock(self, start_time):
        self._playback_clock_t0 = time.monotonic()
        self._playback_clock_offset = max(0.0, float(start_time))

    def _playback_clock_time(self):
        duration = self._video_duration()
        raw_audio_time = self._query_playback_audio_time()
        wall_time = self._playback_clock_offset + (
            time.monotonic() - self._playback_clock_t0
        )
        if raw_audio_time is not None:
            audio_time = max(self._playback_clock_offset, raw_audio_time)
            return max(0.0, audio_time if duration <= 0 else min(duration, audio_time))
        return max(0.0, wall_time)

    def _on_playback_volume_changed(self, value):
        try:
            volume = max(0.0, min(100.0, float(value)))
        except (TypeError, ValueError):
            return
        self.playback_volume = volume
        if self.playback_volume_value_var is not None:
            self.playback_volume_value_var.set(f"{int(round(volume))}%")
        if self._playback_audio_available:
            self._playback_audio_command(
                ["set_property", "volume", float(volume)]
            )

    def toggle_playback(self):
        if self.playback_active:
            self.pause_playback()
        else:
            self.play_playback()

    def play_playback(self):
        if self.media_kind != "video" or self._video_duration() <= 0:
            self._set_status("Open a video before playing", "normal")
            return False
        if self.mode != "video":
            self._set_mode("video", announce=False)
        if self.playback_active:
            return True
        duration = self._video_duration()
        if self.playback_time >= duration - 0.02:
            self.playback_time = 0.0
            self._playback_frame = None
        metrics = self._preview_layout_metrics()
        if metrics is None:
            self._refresh_preview()
            metrics = self._preview_layout_metrics()
        dims = (metrics[2], metrics[3]) if metrics is not None else None
        if dims is None:
            self._set_status("Preview area is not ready for playback", "normal")
            return False
        self.playback_active = True
        self.playback_paused = False
        self._thumb_pause_event.set()
        self._thumb_inflight.clear()
        self._preview_time_override = None
        self._start_playback_clock(self.playback_time)
        self._start_playback_stream(self.playback_time, dims)
        self._start_playback_audio(self.playback_time)
        self._update_transport_state()
        self._set_status("Playing video preview", "normal")
        self._stop_playback_timer()
        self._playback_after = self.root.after(0, self._playback_tick)
        return True

    def pause_playback(self):
        if not self.playback_active:
            return
        self._stop_playback_timer()
        self.playback_active = False
        self.playback_paused = True
        self._thumb_pause_event.clear()
        self._thumb_inflight.clear()
        self._stop_playback_stream()
        self._stop_playback_audio()
        self._update_transport_state()
        self._update_transport_position()
        self._request_playback_preview_frame(self.playback_time)
        self._request_visible_thumbs()
        self._schedule_timeline()
        self._set_status(
            f"Paused at {format_timecode(self.playback_time)}", "normal"
        )

    def _finish_playback(self):
        self._stop_playback_timer()
        self.playback_active = False
        self.playback_paused = True
        self._thumb_pause_event.clear()
        self._thumb_inflight.clear()
        self._stop_playback_stream()
        self._stop_playback_audio()
        self.playback_time = self._video_duration()
        self._playback_frame = None
        self._request_playback_preview_frame(self.playback_time)
        self._update_transport_state()
        self._update_transport_position()
        self._schedule_timeline()
        self._set_status("Playback finished", "normal")

    def stop_playback(self, reset=True):
        self._stop_playback_timer()
        was_active = self.playback_active
        self.playback_active = False
        self.playback_paused = True
        self._thumb_pause_event.clear()
        self._thumb_inflight.clear()
        self._stop_playback_stream()
        self._stop_playback_audio()
        if reset:
            self.playback_time = 0.0
            self._playback_frame = None
            self._playback_frame_time = 0.0
            self.selected_frame = 0 if self.video_timestamps else None
            self._redraw_rail()
            self._request_playback_preview_frame(0.0)
        self._update_transport_state()
        self._update_transport_position()
        self._schedule_timeline()
        if was_active or reset:
            self._set_status("Playback stopped", "normal")

    def _playback_tick(self):
        self._playback_after = None
        if self.closed or not self.playback_active:
            return
        duration = self._video_duration()
        now = self._playback_clock_time()
        if duration > 0 and now >= duration - 0.005:
            self._finish_playback()
            return
        self.playback_time = max(0.0, min(duration if duration > 0 else now, now))
        self._apply_playback_frame(self.playback_time)
        self._update_transport_position()
        view_changed = False
        if (
            self.timeline_zoom > 1.0
            and self.timeline_view_end > self.timeline_view_start
        ):
            span = self.timeline_view_end - self.timeline_view_start
            if (
                self.playback_time < self.timeline_view_start
                or self.playback_time > self.timeline_view_end
            ):
                self.timeline_view_start = max(
                    0.0, min(duration - span, self.playback_time - span * 0.1)
                )
                self.timeline_view_end = self.timeline_view_start + span
                view_changed = True
        metrics = self._preview_layout_metrics()
        if (
            self.playback_active
            and metrics is not None
            and (int(metrics[2]), int(metrics[3])) != tuple(self._playback_preview_dims)
        ):
            self._playback_frame = None
            self._start_playback_stream(self.playback_time, (metrics[2], metrics[3]))
        self._refresh_preview()
        if view_changed:
            self._schedule_timeline()
        else:
            self._update_timeline_playhead_position()
        if self.playback_active:
            interval_ms = max(
                10, int(round(1000.0 / max(1.0, float(self.playback_preview_fps))))
            )
            self._playback_after = self.root.after(interval_ms, self._playback_tick)

    def _apply_playback_frame(self, target_time):
        chosen = None
        with self._playback_frames_lock:
            while (
                self._playback_frames
                and self._playback_frames[0][0] < target_time - 0.35
            ):
                self._playback_frames.popleft()
            for pts, image in self._playback_frames:
                if pts <= target_time + 0.06:
                    chosen = (pts, image)
                else:
                    break
            if chosen is None and self._playback_frames:
                first_pts, first_image = self._playback_frames[0]
                if first_pts - target_time <= 0.35:
                    chosen = (first_pts, first_image)
            if chosen is not None:
                self._playback_frame = chosen[1]
                self._playback_frame_time = chosen[0]
        return chosen is not None

    def _request_playback_preview_frame(self, ts):
        if self.media_kind != "video" or not self.media_path:
            return
        duration = self._video_duration()
        try:
            target = max(0.0, float(ts))
        except (TypeError, ValueError):
            target = 0.0
        if duration > 0:
            target = min(max(0.0, duration - 0.001), target)
        metrics = self._preview_layout_metrics()
        if metrics is None:
            return
        pw, ph = int(metrics[2]), int(metrics[3])
        if pw < 8 or ph < 8:
            return
        self._playback_frame_job_id += 1
        job_id = self._playback_frame_job_id
        media_id = self.media_id
        path = self.media_path
        vf = (
            f"scale={pw}:{ph}:force_original_aspect_ratio=decrease,"
            f"pad={pw}:{ph}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
        )
        tmp_dir = os.path.join(self.tmp_root, "preview")
        os.makedirs(tmp_dir, exist_ok=True)
        dest = os.path.join(tmp_dir, f"frame-{job_id}-{uuid.uuid4().hex[:6]}.png")

        def work():
            try:
                cmd = [
                    playback_ffmpeg_path(),
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-nostdin",
                    "-threads",
                    str(self._playback_thread_count()),
                    "-y",
                    "-ss",
                    f"{target:.6f}",
                    "-i",
                    path,
                    "-map",
                    "0:v:0",
                    "-vf",
                    vf,
                    "-frames:v",
                    "1",
                    "-an",
                    "-sn",
                    "-update",
                    "1",
                    dest,
                ]
                result = subprocess.run(
                    cmd, capture_output=True, text=True, timeout=45
                )
                if result.returncode != 0 or not os.path.isfile(dest):
                    lines = (result.stderr or "").strip().splitlines()
                    raise RuntimeError(
                        lines[-1] if lines else "Could not decode preview frame"
                    )
                with Image.open(dest) as opened:
                    image = opened.convert("RGB")
                try:
                    os.remove(dest)
                except OSError:
                    pass
                self.ui_queue.put(
                    ("preview_frame", job_id, media_id, target, image, None)
                )
            except Exception as exc:
                self.ui_queue.put(
                    ("preview_frame", job_id, media_id, target, None, str(exc))
                )

        self.pool.submit(work)

    def _on_preview_frame_event(self, job_id, media_id, ts, image, error):
        if job_id != self._playback_frame_job_id or media_id != self.media_id:
            return
        if error:
            self._set_status(f"Preview frame unavailable: {error}", "error")
            return
        if image is None:
            return
        self._playback_frame = image
        self._playback_frame_time = float(ts)
        self._playback_preview_dims = image.size
        if self.media_kind == "video":
            self._refresh_preview()

    def seek_to_time(self, seconds, announce=True):
        if self.media_kind != "video" or self._video_duration() <= 0:
            return
        duration = self._video_duration()
        try:
            target = float(seconds)
        except (TypeError, ValueError):
            target = 0.0
        target = max(0.0, min(max(0.0, duration - 0.001), target))
        was_playing = self.playback_active
        if was_playing:
            self._stop_playback_timer()
            self._stop_playback_stream()
            self._stop_playback_audio()
            self.playback_active = False
        self.playback_time = target
        self._preview_time_override = None
        if self.video_timestamps:
            try:
                nearest = min(
                    range(len(self.video_timestamps)),
                    key=lambda index: abs(
                        float(self.video_timestamps[index]) - target
                    ),
                )
                self.selected_frame = nearest
                self._redraw_rail()
            except Exception:
                pass
        if was_playing:
            metrics = self._preview_layout_metrics()
            dims = (metrics[2], metrics[3]) if metrics is not None else None
            self._request_playback_preview_frame(target)
            self.playback_active = True
            self.playback_paused = False
            self._start_playback_clock(target)
            if dims:
                self._start_playback_stream(target, dims)
            self._start_playback_audio(target)
            self._stop_playback_timer()
            self._playback_after = self.root.after(0, self._playback_tick)
        else:
            self.playback_paused = True
            self._request_playback_preview_frame(target)
        self._update_transport_state()
        self._update_transport_position()
        self._schedule_timeline()
        if announce:
            self._set_status(
                f"Seeked to {format_timecode(target)}", "normal"
            )

    def seek_relative(self, delta):
        if self.media_kind != "video":
            return
        self.seek_to_time(float(self.playback_time) + float(delta))

    def playback_previous_frame(self):
        if self.media_kind != "video":
            return
        if self.playback_active:
            self.pause_playback()
        total, fps = self._playback_total_frames()
        if total <= 0 or fps <= 0:
            return
        current_index = int(float(self.playback_time) * fps + 1e-6)
        target_index = max(0, current_index - 1)
        self.seek_to_time(target_index / fps, announce=False)
        self._set_status(f"Frame {target_index + 1} / {total}", "normal")

    def playback_next_frame(self):
        if self.media_kind != "video":
            return
        if self.playback_active:
            self.pause_playback()
        total, fps = self._playback_total_frames()
        if total <= 0 or fps <= 0:
            return
        current_index = int(float(self.playback_time) * fps + 1e-6)
        target_index = min(total - 1, current_index + 1)
        self.seek_to_time(target_index / fps, announce=False)
        self._set_status(f"Frame {target_index + 1} / {total}", "normal")

    def playback_previous_subtitle(self):
        lay = self._sorted_subtitle_layers()
        if not lay:
            self._set_status("No subtitle cues loaded", "normal")
            return
        current = float(self.playback_time)
        candidates = []
        for layer in lay:
            start, _end = self._layer_time_range(layer)
            if start < current - 0.08:
                candidates.append((start, layer))
        if not candidates:
            self._set_status("Already at the first subtitle", "normal")
            return
        start, layer = max(candidates, key=lambda item: item[0])
        self._set_active(layer["id"])
        self.seek_to_time(start, announce=False)
        self._set_status(
            f"Previous subtitle at {format_timecode(start)}: {_clean_layer_text(layer.get('corrected_text') or layer.get('text', ''))[:60]}",
            "normal",
        )

    def playback_next_subtitle(self):
        lay = self._sorted_subtitle_layers()
        if not lay:
            self._set_status("No subtitle cues loaded", "normal")
            return
        current = float(self.playback_time)
        candidates = []
        for layer in lay:
            start, _end = self._layer_time_range(layer)
            if start > current + 0.08:
                candidates.append((start, layer))
        if not candidates:
            self._set_status("Already at the last subtitle", "normal")
            return
        start, layer = min(candidates, key=lambda item: item[0])
        self._set_active(layer["id"])
        self.seek_to_time(start, announce=False)
        self._set_status(
            f"Next subtitle at {format_timecode(start)}: {_clean_layer_text(layer.get('corrected_text') or layer.get('text', ''))[:60]}",
            "normal",
        )

    def _start_waveform_analysis(self):
        if self.media_kind != "video" or not self.media_path:
            return
        path = self.media_path
        media_id = self.media_id
        self._waveform_media_id = media_id
        self._waveform_peaks = []

        def work():
            try:
                result = subprocess.run(
                    [
                        tool_path("ffmpeg"),
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-nostdin",
                        *ffmpeg_thread_args(),
                        "-i",
                        path,
                        "-vn",
                        "-ac",
                        "1",
                        "-ar",
                        "8000",
                        "-f",
                        "s16le",
                        "pipe:1",
                    ],
                    capture_output=True,
                    timeout=120,
                )
                if result.returncode != 0 or not result.stdout:
                    self.ui_queue.put(("waveform", media_id, [], None))
                    return
                samples = array.array("h")
                samples.frombytes(result.stdout[: len(result.stdout) - len(result.stdout) % 2])
                if sys.byteorder != "little":
                    samples.byteswap()
                count = len(samples)
                bins = 1600
                if count <= 0:
                    self.ui_queue.put(("waveform", media_id, [], None))
                    return
                peaks = []
                for index in range(bins):
                    start = int(index * count / bins)
                    end = max(start + 1, int((index + 1) * count / bins))
                    chunk = samples[start:min(count, end)]
                    peak = max((abs(value) for value in chunk), default=0) / 32768.0
                    peaks.append(min(1.0, peak))
                self.ui_queue.put(("waveform", media_id, peaks, None))
            except Exception as exc:
                self.ui_queue.put(("waveform", media_id, [], str(exc)))

        threading.Thread(target=work, daemon=True).start()

    def timeline_fit(self):
        duration = self._video_duration()
        self.timeline_zoom = 1.0
        self.timeline_view_start = 0.0
        self.timeline_view_end = duration
        if self.timeline_zoom_var is not None:
            self.timeline_zoom_var.set("Fit")
        self._schedule_timeline()

    def _clamp_timeline_view(self):
        duration = self._video_duration()
        if duration <= 0:
            self.timeline_zoom = 1.0
            self.timeline_view_start = 0.0
            self.timeline_view_end = 0.0
            return
        if self.timeline_zoom <= 1.0:
            self.timeline_zoom = 1.0
            self.timeline_view_start = 0.0
            self.timeline_view_end = duration
            return
        span = duration / self.timeline_zoom
        start = max(0.0, min(max(0.0, duration - span), self.timeline_view_start))
        self.timeline_view_start = start
        self.timeline_view_end = start + span
        if self.timeline_zoom_var is not None:
            self.timeline_zoom_var.set(
                f"{self.timeline_zoom:.1f}× · {span:.2f}s window"
            )

    def timeline_set_zoom(self, zoom, center_time=None):
        duration = self._video_duration()
        if duration <= 0:
            return
        total_frames, _fps = self._playback_total_frames()
        max_zoom = max(1.0, float(total_frames) / 8.0)
        try:
            new_zoom = max(1.0, min(max_zoom, float(zoom)))
        except (TypeError, ValueError):
            return
        center = (
            float(center_time)
            if center_time is not None
            else float(self.playback_time)
        )
        old_span = self.timeline_view_end - self.timeline_view_start
        if old_span <= 0:
            old_span = duration
        new_span = duration / new_zoom
        self.timeline_zoom = new_zoom
        self.timeline_view_start = max(
            0.0, min(duration - new_span, center - new_span / 2.0)
        )
        self.timeline_view_end = self.timeline_view_start + new_span
        self._clamp_timeline_view()
        self._schedule_timeline()

    def timeline_zoom_in(self):
        self.timeline_set_zoom(self.timeline_zoom * 1.5)

    def timeline_zoom_out(self):
        self.timeline_set_zoom(self.timeline_zoom / 1.5)

    def timeline_pan(self, direction):
        duration = self._video_duration()
        if duration <= 0 or self.timeline_zoom <= 1.0:
            return
        span = self.timeline_view_end - self.timeline_view_start
        self.timeline_view_start = max(
            0.0,
            min(
                duration - span,
                self.timeline_view_start + float(direction) * span * 0.5,
            ),
        )
        self._clamp_timeline_view()
        self._schedule_timeline()

    def _on_timeline_wheel(self, event):
        try:
            delta = int(getattr(event, "delta", 0) or 0)
        except (TypeError, ValueError):
            delta = 0
        if delta > 0:
            self.timeline_zoom_in()
        elif delta < 0:
            self.timeline_zoom_out()

    def set_timeline_track_expanded(self, track, expanded):
        state = self.timeline_track_state.get(track)
        if not isinstance(state, dict):
            return
        state["expanded"] = bool(expanded)
        self._schedule_timeline()

    def set_timeline_track_hidden(self, track, hidden):
        state = self.timeline_track_state.get(track)
        if not isinstance(state, dict):
            return
        state["hidden"] = bool(hidden)
        self._schedule_timeline()

    def toggle_timeline_track(self, track):
        state = self.timeline_track_state.get(track)
        if not isinstance(state, dict):
            return
        self.set_timeline_track_expanded(track, not state.get("expanded", True))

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
        return "titler-template.titlegui"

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
            "Save Titler Template",
            purpose="template",
            initialfile=self._default_template_name(),
            defaultextension=".titlegui",
            filetypes=[
                ("Titler template", "*.titlegui"),
                ("JSON files", "*.json"),
                ("All files", "*.*"),
            ],
        )
        if not target:
            self._set_status("Template save cancelled", "normal")
            return False
        if not os.path.splitext(target)[1]:
            target += ".titlegui"
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        payload = {
            "app": "TitleGUI",
            "version": 5,
            "format": self.current_fmt,
            "format_label": ORIENT_LABEL.get(self.current_fmt, ""),
            "canvas_width": canvas_w,
            "canvas_height": canvas_h,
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
            "subtitle_layers": [
                dict(layer) for layer in getattr(self, "subtitle_cues", [])
            ],
            "subtitle_style": copy.deepcopy(getattr(self, "subtitle_style", {})),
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
            return False
        self._project_dirty = False
        self._set_status(f"Saved Titler template → {target}", "ok")
        return True

    def load_template(self, path=None):
        if path is None:
            path = self._ask_open_file(
                "Load Titler Template",
                purpose="template",
                filetypes=[
                    ("Titler template", "*.titlegui"),
                    ("JSON files", "*.json"),
                    ("All files", "*.*"),
                ],
            )
        if not path:
            self._set_status("Template load cancelled", "normal")
            return False
        try:
            with open(path, "r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except Exception as exc:
            self._show_error("Load template failed", str(exc))
            return False
        if not isinstance(payload, dict) or not isinstance(payload.get("state"), dict):
            self._show_error(
                "Invalid template",
                "The selected file is not a valid Titler template.",
            )
            return False
        source_canvas = (0, 0)
        try:
            source_canvas = (
                int(payload.get("canvas_width", 0) or 0),
                int(payload.get("canvas_height", 0) or 0),
            )
        except (TypeError, ValueError):
            source_canvas = (0, 0)
        if source_canvas[0] <= 0 or source_canvas[1] <= 0:
            saved_fmt = payload.get("format")
            source_canvas = CANVAS.get(saved_fmt, (1920, 1080))
        try:
            new_state = self._sanitize_template_state(
                payload["state"], canvas=source_canvas
            )
            seen_ids = set()
            new_text_layers = self._sanitize_template_layers(
                payload.get("text_layers", []),
                seen_ids,
                canvas=source_canvas,
            )
            new_image_layers = self._sanitize_template_image_layers(
                payload.get("image_layers", []),
                seen_ids,
                payload.get("version", 1),
                canvas=source_canvas,
            )
            raw_subtitle_layers = payload.get("subtitle_layers", [])
            new_subtitle_layers = []
            if isinstance(raw_subtitle_layers, list):
                new_subtitle_layers = self._sanitize_template_layers(
                    raw_subtitle_layers,
                    seen_ids,
                    canvas=source_canvas,
                )
                for layer in new_subtitle_layers:
                    text = _clean_layer_text(
                        layer.get("corrected_text") or layer.get("text", "")
                    )
                    layer["subtitle"] = True
                    layer.setdefault("subtitle_source", "template")
                    layer.setdefault("subtitle_mode", "line")
                    layer.setdefault("recognized_text", text)
                    layer.setdefault("corrected_text", text)
                    layer.setdefault("words", [])
                    layer.setdefault("discrepancies", [])
                    layer.setdefault("subtitle_overrides", [])
                    layer.setdefault("karaoke_inactive_color", "#FFFFFF")
                    layer.setdefault("karaoke_active_color", "#F5B041")
        except Exception as exc:
            self._show_error("Invalid template", str(exc))
            return False
        target_w, target_h = CANVAS[self.current_fmt]
        if (source_canvas[0], source_canvas[1]) != (target_w, target_h):
            scale_layout_dicts(
                new_state,
                new_text_layers + new_image_layers + new_subtitle_layers,
                target_w / float(source_canvas[0]),
                target_h / float(source_canvas[1]),
                min(
                    target_w / float(source_canvas[0]),
                    target_h / float(source_canvas[1]),
                ),
            )
        if float(payload.get("version", 1) or 1) <= 4:
            self._mark_legacy_subtitle_layers(new_text_layers)
        legacy_subtitles = [
            layer for layer in new_text_layers if layer.get("subtitle")
        ]
        if legacy_subtitles:
            new_subtitle_layers.extend(legacy_subtitles)
            legacy_ids = {layer.get("id") for layer in legacy_subtitles}
            new_text_layers = [
                layer for layer in new_text_layers if layer.get("id") not in legacy_ids
            ]
        template_style = payload.get("subtitle_style")
        if isinstance(template_style, dict):
            loaded_style = copy.deepcopy(template_style)
            if (source_canvas[0], source_canvas[1]) != (target_w, target_h):
                self._scale_subtitle_style_dict(
                    loaded_style,
                    target_w / float(source_canvas[0]),
                    target_h / float(source_canvas[1]),
                    min(
                        target_w / float(source_canvas[0]),
                        target_h / float(source_canvas[1]),
                    ),
                )
            for key in self.SUBTITLE_STYLE_KEYS:
                if key in loaded_style:
                    _target, value = self._style_value_for_layer_key(
                        key, loaded_style[key]
                    )
                    self.subtitle_style[key] = value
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
        self.subtitle_cues = new_subtitle_layers
        self._load_subtitle_panel_vars()
        self._refresh_subtitle_editor()
        self.drag_mode = None
        self.drag_layer_id = None
        self.snap_guides = set()
        self.active = stack[-1] if stack else None
        self._sync_vars_from_state()
        self._refresh_field_limits()
        self._update_slide_scale()
        self._sync_layer_ui()
        self._request_preview()
        self._update_transport_state()
        self._update_transport_position()
        saved_fmt = payload.get("format")
        suffix = ""
        if (source_canvas[0], source_canvas[1]) != (target_w, target_h):
            suffix = (
                f" (scaled from {source_canvas[0]} × {source_canvas[1]} to "
                f"{target_w} × {target_h})"
            )
        elif saved_fmt in CANVAS and saved_fmt != self.current_fmt:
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
        self._project_dirty = False
        self._set_status(f"Loaded Titler template → {path}{suffix}", "ok")
        return True

    def _sanitize_template_state(self, raw, canvas=None):
        if canvas is None:
            canvas = CANVAS[self.current_fmt]
        canvas_w, canvas_h = int(canvas[0]), int(canvas[1])
        base = "portrait" if canvas_h > canvas_w else "landscape"
        base_w, base_h = CANVAS[base]
        default_state = dict(DEFAULTS[base])
        if (canvas_w, canvas_h) != (base_w, base_h):
            scale_layout_dicts(
                default_state,
                [],
                canvas_w / float(base_w),
                canvas_h / float(base_h),
                min(canvas_w / float(base_w), canvas_h / float(base_h)),
            )
        state = {}
        state.update(STYLE_DEFAULTS)
        state.update(default_state)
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

    def _sanitize_template_layers(self, raw, seen_ids=None, canvas=None):
        if raw is None:
            return []
        if not isinstance(raw, list):
            raise ValueError("Template text_layers must be a list.")
        if seen_ids is None:
            seen_ids = set()
        canvas_w, canvas_h = (
            (int(canvas[0]), int(canvas[1]))
            if canvas is not None
            else CANVAS[self.current_fmt]
        )
        default_family = default_font_family()
        layers = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            layer_id = self._sanitize_layer_id(item.get("id"), "txt", seen_ids)
            font_size = clamp_int(
                item.get("font_size", TEXT_LAYER_DEFAULTS["font_size"]),
                8,
                2000,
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
            sanitized_words = []
            raw_words = item.get("words")
            if isinstance(raw_words, list):
                for word in raw_words:
                    if not isinstance(word, dict):
                        continue
                    word_text = str(word.get("text", "") or "").strip()
                    try:
                        word_start = float(word.get("start", 0) or 0)
                        word_end = float(word.get("end", 0) or 0)
                    except (TypeError, ValueError):
                        continue
                    if not word_text or word_start < 0 or word_end <= word_start:
                        continue
                    sanitized_words.append(
                        {
                            "text": word_text,
                            "start": round(word_start, 4),
                            "end": round(word_end, 4),
                        }
                    )
            raw_overrides = item.get("subtitle_overrides")
            overrides = []
            if isinstance(raw_overrides, list):
                overrides = [
                    str(key)
                    for key in raw_overrides
                    if str(key) in self.SUBTITLE_STYLE_KEYS
                ]
            raw_flags = item.get("discrepancies")
            flags = (
                [str(flag) for flag in raw_flags if flag]
                if isinstance(raw_flags, list)
                else []
            )
            subtitle_mode = str(item.get("subtitle_mode", "line") or "line")
            if subtitle_mode not in {"line", "phrase", "word"}:
                subtitle_mode = "line"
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
                "subtitle": coerce_bool(item.get("subtitle", False)),
                "subtitle_source": str(item.get("subtitle_source", "") or ""),
                "subtitle_mode": subtitle_mode,
                "recognized_text": str(
                    item.get("recognized_text", text_value) or ""
                ),
                "corrected_text": str(
                    item.get("corrected_text", text_value) or ""
                ),
                "words": sanitized_words,
                "discrepancies": flags,
                "subtitle_overrides": overrides,
                "karaoke_inactive_color": normalize_hex_color(
                    item.get("karaoke_inactive_color", "#FFFFFF"), "#FFFFFF"
                ),
                "karaoke_active_color": normalize_hex_color(
                    item.get("karaoke_active_color", "#F5B041"), "#F5B041"
                ),
                "bg_pad_x": clamp_int(item.get("bg_pad_x", 12), 0, 500, 12),
                "bg_pad_y": clamp_int(item.get("bg_pad_y", 6), 0, 500, 6),
                "bg_corner_radius": clamp_int(
                    item.get("bg_corner_radius", 10), 0, 500, 10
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

    def _sanitize_template_image_layers(
        self, raw, seen_ids=None, template_version=1, canvas=None
    ):
        if raw is None:
            return []
        if not isinstance(raw, list):
            raise ValueError("Template image_layers must be a list.")
        if seen_ids is None:
            seen_ids = set()
        canvas_w, canvas_h = (
            (int(canvas[0]), int(canvas[1]))
            if canvas is not None
            else CANVAS[self.current_fmt]
        )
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
        base = canvas_base_orientation(self.current_fmt)
        base_w, base_h = CANVAS[base]
        target_w, target_h = CANVAS[self.current_fmt]
        defaults = dict(DEFAULTS[base])
        if (target_w, target_h) != (base_w, base_h):
            default_state = dict(defaults)
            scale_layout_dicts(
                default_state,
                [],
                target_w / float(base_w),
                target_h / float(base_h),
                min(target_w / float(base_w), target_h / float(base_h)),
            )
            defaults = default_state
        self.state.update(defaults)

    def _scale_to_canvas(self, old_w, old_h, new_w, new_h):
        if old_w <= 0 or old_h <= 0 or new_w <= 0 or new_h <= 0:
            return
        sx = new_w / float(old_w)
        sy = new_h / float(old_h)
        su = min(sx, sy)
        if abs(sx - 1.0) < 1e-9 and abs(sy - 1.0) < 1e-9:
            return
        scale_layout_dicts(self.state, self.layers, sx, sy, su)
        if hasattr(self, "_scale_subtitle_style_to_canvas"):
            self._scale_subtitle_style_to_canvas(sx, sy, su)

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
            width, height = self.media_natural
            if width and height:
                return canvas_code_for_size(width, height)
            return "portrait"
        if self.fmt_code == "custom":
            width, height = getattr(self, "fmt_custom_size", (1920, 1080))
            return canvas_code_for_size(width, height)
        if self.fmt_code in CANVAS:
            return self.fmt_code
        return "portrait"

    def _current_format_label(self):
        if self.fmt_code == "custom":
            width, height = getattr(self, "fmt_custom_size", (1920, 1080))
            return f"Custom ({int(width)}×{int(height)})"
        return FMT_LABEL_BY_CODE.get(self.fmt_code, FMT_LABEL_BY_CODE["auto"])

    def _prompt_custom_canvas(self, initial=(1920, 1080)):
        result = {"size": None}
        dialog = tk.Toplevel(self.root)
        dialog.title("Custom canvas dimensions")
        dialog.configure(bg=BG)
        dialog.transient(self.root)
        dialog.resizable(False, False)
        dialog.geometry("400x190")
        body = ttk.Frame(dialog, style="Panel.TFrame", padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(
            body, text="CUSTOM EXPORT DIMENSIONS", style="SectionLight.TLabel"
        ).pack(anchor="w", pady=(0, 8))
        width_var = tk.StringVar(value=str(int(initial[0])))
        height_var = tk.StringVar(value=str(int(initial[1])))
        row = ttk.Frame(body, style="Panel.TFrame")
        row.pack(fill="x", pady=4)
        ttk.Label(row, text="Width", style="PanelMuted.TLabel", width=8).pack(side="left")
        ttk.Spinbox(
            row,
            from_=16,
            to=16384,
            increment=1,
            textvariable=width_var,
            width=9,
            style="Dark.TSpinbox",
            justify="center",
        ).pack(side="left")
        ttk.Label(row, text="Height", style="PanelMuted.TLabel", width=8).pack(
            side="left", padx=(12, 0)
        )
        ttk.Spinbox(
            row,
            from_=16,
            to=16384,
            increment=1,
            textvariable=height_var,
            width=9,
            style="Dark.TSpinbox",
            justify="center",
        ).pack(side="left")
        hint = tk.StringVar(value="16–16384 px. Preview remains independent of export size.")
        status = ttk.Label(body, textvariable=hint, style="Hint.TLabel", wraplength=360)
        status.pack(anchor="w", pady=(6, 8))

        def accept(_event=None):
            try:
                width = int(width_var.get().strip())
                height = int(height_var.get().strip())
            except ValueError:
                hint.set("Enter whole-number pixel dimensions.")
                return
            if width < 16 or height < 16 or width > 16384 or height > 16384:
                hint.set("Width and height must be between 16 and 16384 pixels.")
                return
            result["size"] = (width, height)
            dialog.destroy()
            return "break"

        buttons = ttk.Frame(body, style="Panel.TFrame")
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Cancel", style="Small.TButton", command=dialog.destroy).pack(
            side="right"
        )
        ttk.Button(buttons, text="Apply", style="Accent.TButton", command=accept).pack(
            side="right", padx=(0, 8)
        )
        dialog.bind("<Return>", accept)
        dialog.bind("<Escape>", lambda _e: dialog.destroy())
        self.root.wait_window(dialog)
        return result["size"]

    def _set_custom_canvas(self, width, height, announce=True):
        width = max(16, min(16384, int(width)))
        height = max(16, min(16384, int(height)))
        self.fmt_custom_size = (width, height)
        self.user_settings["custom_canvas_width"] = width
        self.user_settings["custom_canvas_height"] = height
        self._save_user_settings()
        self.fmt_code = "custom"
        custom_label = self._current_format_label()
        options = [label for label, _code in FMT_OPTIONS if _code != "custom"]
        options.append(custom_label)
        options.append(FMT_LABEL_BY_CODE["custom"])
        if self.fmt_combo is not None:
            self.fmt_combo.configure(values=options)
        if self.fmt_var is not None:
            self.fmt_var.set(custom_label)
        self._apply_selected_format_code("custom", announce=announce)

    def _on_format_selected(self, _event=None):
        label = self.fmt_var.get() if self.fmt_var is not None else ""
        code = FMT_BY_LABEL.get(label)
        if code is None and label.startswith("Custom ("):
            code = "custom"
        if code is None:
            code = "auto"
        if code == "custom":
            initial = getattr(self, "fmt_custom_size", (1920, 1080))
            chosen = self._prompt_custom_canvas(initial)
            if not chosen:
                self.fmt_var.set(self._current_format_label())
                return
            self._set_custom_canvas(chosen[0], chosen[1])
            return
        self.fmt_code = code
        self._apply_selected_format_code(code)

    def _apply_selected_format_code(self, code, announce=True):
        new_fmt = self._compute_effective_fmt()
        old_w, old_h = CANVAS[self.current_fmt]
        new_w, new_h = CANVAS[new_fmt]
        if new_fmt == self.current_fmt:
            if self.fmt_var is not None and not self.fmt_var.get().startswith("Custom ("):
                self.fmt_var.set(FMT_LABEL_BY_CODE.get(code, FMT_LABEL_BY_CODE["auto"]))
            self._update_header()
            self._update_info_label()
            return
        self._clear_history()
        self._scale_to_canvas(old_w, old_h, new_w, new_h)
        self.current_fmt = new_fmt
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
                "Titler",
                "Open an image or video to start titling",
                f"Output preset: {ORIENT_LABEL[self.current_fmt]} · {CANVAS[self.current_fmt][0]} × {CANVAS[self.current_fmt][1]}",
            )
        if announce:
            self._set_status(
                f"Format set to {ORIENT_LABEL[self.current_fmt]} — {new_w} × {new_h}",
                "normal",
            )

    def _confirm_save_before_source_replace(self, action="replacing the current source"):
        if not getattr(self, "_project_dirty", False):
            return True
        answer = messagebox.askyesnocancel(
            "Unsaved project changes",
            "Save the current project template before "
            f"{action}?\n\n"
            "Yes — save a .titlegui project template\n"
            "No — continue without saving changes\n"
            "Cancel — keep the current source",
            parent=self.root,
        )
        if answer is None:
            return False
        if answer:
            if not self.save_template():
                self._set_status(
                    "New source cancelled — project template was not saved", "normal"
                )
                return False
        self._project_dirty = False
        return True

    def _setup_drag_drop(self):
        self.dnd_enabled = False
        if TkinterDnD is None or self.preview_canvas is None:
            return
        try:
            if not getattr(self.root, "_titlegui_dnd_ready", False):
                TkinterDnD.require(self.root)
                self.root._titlegui_dnd_ready = True
        except Exception:
            return
        for target in (self.preview_canvas, self.root):
            try:
                target.drop_target_register(DND_FILES)
                target.dnd_bind("<<DropEnter>>", self._on_drop_enter)
                target.dnd_bind("<<DropPosition>>", self._on_drop_position)
                target.dnd_bind("<<DropLeave>>", self._on_drop_leave)
                target.dnd_bind("<<Drop>>", self._on_drop_files)
                self.dnd_enabled = True
            except Exception:
                continue

    def _parse_drop_paths(self, data):
        if isinstance(data, (list, tuple)):
            raw_items = [str(item) for item in data]
        else:
            text = str(data or "")
            if not text:
                return []
            try:
                raw_items = [str(item) for item in self.root.tk.splitlist(text)]
            except Exception:
                raw_items = [text]
        paths = []
        for raw in raw_items:
            item = raw.strip()
            if not item:
                continue
            if item.lower().startswith("file://"):
                parsed = urllib.parse.urlparse(item)
                path = urllib.parse.unquote(parsed.path)
                if re.match(r"^/[A-Za-z]:", path):
                    path = path[1:]
                item = path
            item = os.path.expanduser(item)
            if item not in paths:
                paths.append(item)
        return paths

    def _detect_media_kind(self, path):
        suffix = Path(str(path or "")).suffix.lower()
        if suffix in VIDEO_SUFFIXES:
            return "video"
        if suffix in IMAGE_SUFFIXES:
            return "image"
        try:
            probe_image(path)
            return "image"
        except Exception:
            pass
        try:
            probe_video(path)
            return "video"
        except Exception:
            raise RuntimeError(
                f"Unsupported or unreadable media file: {Path(path).name}"
            )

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
        if not paths:
            self._set_status("No file path was present in the drop data", "error")
            return DND_COPY
        accessible = [path for path in paths if os.path.isfile(path)]
        if not accessible:
            dropped = paths[0]
            detail = (
                f"The dropped path is not accessible on this machine:\n{dropped}\n\n"
                "If Titler is running on another host through SSH X11 forwarding, "
                "the window display is forwarded but drag-and-drop does not transfer "
                "file contents between machines. Copy the media to an accessible "
                "local or shared NFS path (for example with scp) and drop/open that "
                "path on the remote host. Titler will not upload files or access "
                "client-only paths implicitly."
            )
            self._show_error("Dropped file is not accessible here", detail)
            return DND_COPY
        chosen = accessible[0]
        try:
            kind = self._detect_media_kind(chosen)
        except Exception as exc:
            self._show_error("Unsupported dropped media", str(exc))
            return DND_COPY
        if not self._confirm_save_before_source_replace(
            f"loading dropped media {Path(chosen).name}"
        ):
            return DND_COPY
        self.open_path(chosen, kind=kind)
        if len(accessible) > 1:
            self._set_status(
                f"Loaded first dropped file {Path(chosen).name}; "
                f"{len(accessible) - 1} additional dropped file(s) were not loaded",
                "ok",
            )
        return DND_COPY

    def _on_safe_zone_toggle(self):
        enabled = bool(self.safe_zone_var.get())
        width, height = CANVAS[self.current_fmt]
        if enabled:
            self._set_status(
                f"Safe zones on — title-safe, action-safe and platform guides for {width}×{height}",
                "normal",
            )
        else:
            self._set_status("Safe zones overlay off", "normal")
        self._refresh_preview()

    MEDIA_STATE_KEYS = (
        "media_kind", "media_path", "media_natural", "media_orientation",
        "video_info", "video_timestamps", "current_frame_count", "selected_frame",
        "base_full", "base_key", "_base_media_id", "preview_base", "preview_base_src",
        "preview_base_dims", "preview_rect", "preview_scale", "_playback_frame",
        "_playback_frame_time", "playback_time", "_playlist_dummy",
    )

    def _empty_media_state(self):
        return {
            "media_kind": None, "media_path": None, "media_natural": (0, 0),
            "media_orientation": None, "video_info": None, "video_timestamps": [],
            "current_frame_count": 10, "selected_frame": None, "base_full": None,
            "base_key": None, "_base_media_id": None, "preview_base": None,
            "preview_base_src": None, "preview_base_dims": None,
            "preview_rect": (0, 0, 1, 1), "preview_scale": 1.0,
            "_playback_frame": None, "_playback_frame_time": 0.0,
            "playback_time": 0.0, "_thumb_pils": {}, "_thumb_errors": {},
            "_frame_results": {}, "_waveform_peaks": [], "_timeline_zoom": 1.0,
            "_timeline_view_start": 0.0, "_timeline_view_end": 0.0,
            "preview_view_mode": "fit", "preview_view_zoom": 1.0,
        }

    def _capture_media_state(self):
        state = self._empty_media_state()
        for key in list(state):
            if key == "_playlist_dummy":
                continue
            if key in {
                "_thumb_pils", "_thumb_errors", "_frame_results", "_waveform_peaks",
                "video_timestamps",
            }:
                state[key] = copy.copy(getattr(self, key, state[key]))
            else:
                state[key] = getattr(self, key, state[key])
        return state

    def _apply_media_state(self, state):
        self._stop_playback_timer()
        self._stop_playback_stream()
        self._stop_playback_audio()
        self._thumb_pause_event.clear()
        self._cancel_thumbnail_jobs()
        if self._frame_cancel is not None:
            self._frame_cancel.set()
            self._frame_cancel = None
        if self._base_cancel is not None:
            self._base_cancel.set()
            self._base_cancel = None
        self.media_id += 1
        self.frame_job_id += 1
        self.base_job_id += 1
        self._playback_frame_job_id += 1
        base = self._empty_media_state()
        if isinstance(state, dict):
            base.update(state)
        for key in (
            "media_kind", "media_path", "media_natural", "media_orientation",
            "video_info", "video_timestamps", "current_frame_count", "selected_frame",
            "base_full", "base_key", "preview_base", "preview_base_src",
            "preview_base_dims", "preview_rect", "preview_scale",
            "_playback_frame", "_playback_frame_time", "playback_time",
            "_thumb_pils", "_thumb_errors", "_frame_results", "_waveform_peaks",
            "_timeline_zoom", "_timeline_view_start", "_timeline_view_end",
            "preview_view_mode", "preview_view_zoom",
        ):
            setattr(self, key, base.get(key))
        self._base_media_id = self.media_id if self.base_full is not None else None
        if self.media_kind == "video":
            self._frame_cancel = threading.Event()
        self.playback_active = False
        self.playback_paused = True
        self._preview_time_override = None
        self._thumb_inflight.clear()
        self._thumb_requested.clear()
        self._thumb_photo_cache = {}
        self._timeline_source_photo_cache = {}
        self._timeline_source_photo_media = None
        self._playback_hwaccel_cache = self._playback_hwaccel_cache
        if self._timeline_view_end <= self._timeline_view_start:
            self._timeline_zoom = max(1.0, float(self._timeline_zoom or 1.0))
            self._clamp_timeline_view()
        if self.media_kind == "video" and self.video_info:
            self._update_rail_status()
            self._redraw_rail()
            if not self._waveform_peaks:
                self._start_waveform_analysis()
        self._update_header()
        self._update_info_label()
        self._update_transport_state()
        self._update_transport_position()
        self._update_timeline_visibility()
        self._update_empty_state()
        self._schedule_timeline()
        if self.media_path:
            self.root.title(f"{Path(self.media_path).name} — Titler")
        else:
            self.root.title("Titler")
        if self.base_full is not None or self._playback_frame is not None:
            self._refresh_preview()
        else:
            self._draw_placeholder()

    def _update_empty_state(self):
        if getattr(self, "video_empty_frame", None) is None:
            return
        show = bool(
            self.mode == "video"
            and (self.media_kind != "video" or not self.media_path)
        )
        try:
            if show:
                self.video_empty_frame.place(relx=0.5, rely=0.5, anchor="center")
                self.video_empty_frame.lift()
            else:
                self.video_empty_frame.place_forget()
        except tk.TclError:
            pass

    def _capture_mode_project(self, mode):
        return {
            "state": copy.deepcopy(self.state),
            "layers": copy.deepcopy(self.layers),
            "stack_order": list(self.stack_order),
            "active": self.active,
            "subtitle_cues": copy.deepcopy(self.subtitle_cues),
            "subtitle_style": copy.deepcopy(self.subtitle_style),
            "fmt_code": self.fmt_code,
            "current_fmt": self.current_fmt,
            "canvas_size": tuple(CANVAS[self.current_fmt]),
            "fmt_custom_size": tuple(self.fmt_custom_size),
            "media": self._capture_media_state(),
            "undo_stack": list(self._undo_stack),
            "redo_stack": list(self._redo_stack),
        }

    def _fresh_mode_project(self, mode, adopt_subtitles=False, adopt_media=False):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        base = canvas_base_orientation(self.current_fmt)
        base_w, base_h = CANVAS[base]
        state = {}
        state.update(STYLE_DEFAULTS)
        defaults = dict(DEFAULTS[base])
        if (canvas_w, canvas_h) != (base_w, base_h):
            scale_layout_dicts(
                defaults,
                [],
                canvas_w / float(base_w),
                canvas_h / float(base_h),
                min(canvas_w / float(base_w), canvas_h / float(base_h)),
            )
        state.update(defaults)
        state.update({key: "" for key in TEXT_KEYS})
        style = self._default_subtitle_style(state=state)
        return {
            "state": state,
            "layers": [],
            "stack_order": [
                token
                for token in ("badge", "bar")
                if state.get(f"{token}_enabled", True)
            ],
            "active": None,
            "subtitle_cues": (
                copy.deepcopy(self.subtitle_cues)
                if adopt_subtitles and mode == "video"
                else []
            ),
            "subtitle_style": (
                copy.deepcopy(self.subtitle_style)
                if adopt_subtitles and mode == "video"
                else style
            ),
            "fmt_code": self.fmt_code,
            "current_fmt": self.current_fmt,
            "canvas_size": tuple(CANVAS[self.current_fmt]),
            "fmt_custom_size": tuple(self.fmt_custom_size),
            "media": (
                self._capture_media_state() if adopt_media else self._empty_media_state()
            ),
            "undo_stack": [],
            "redo_stack": [],
        }

    def _apply_mode_project(self, project):
        self.state.clear()
        self.state.update(copy.deepcopy(project.get("state", {})))
        self.layers = copy.deepcopy(project.get("layers", []))
        self.stack_order = list(project.get("stack_order", self._default_stack_order()))
        self._normalize_stack_order()
        active = project.get("active")
        self.active = active if active in self.stack_order else None
        self.subtitle_cues = copy.deepcopy(project.get("subtitle_cues", []))
        loaded_style = project.get("subtitle_style")
        self.subtitle_style = (
            copy.deepcopy(loaded_style)
            if isinstance(loaded_style, dict) and loaded_style
            else self._default_subtitle_style()
        )
        self.fmt_code = project.get("fmt_code", "auto")
        size = project.get("canvas_size")
        fmt = project.get("current_fmt")
        if fmt and fmt in CANVAS:
            self.current_fmt = fmt
        elif isinstance(size, (list, tuple)) and len(size) == 2:
            self.current_fmt = register_canvas_size(int(size[0]), int(size[1]))
        custom = project.get("fmt_custom_size", (1920, 1080))
        try:
            self.fmt_custom_size = (int(custom[0]), int(custom[1]))
        except (TypeError, ValueError, IndexError):
            self.fmt_custom_size = (1920, 1080)
        self.drag_mode = None
        self.drag_layer_id = None
        self.drag_corner = None
        self.drag_origin = None
        self.drag_start = None
        self.snap_guides = set()
        self._preview_time_override = None
        if self.fmt_combo is not None:
            self.fmt_var.set(self._current_format_label())
        self._sync_vars_from_state()
        self._refresh_field_limits()
        self._update_slide_scale()
        self._load_subtitle_panel_vars()
        self._apply_media_state(project.get("media", {}))
        self._undo_stack = list(project.get("undo_stack", []))
        self._redo_stack = list(project.get("redo_stack", []))
        self._update_history_buttons()
        self._update_header()
        self._update_info_label()
        self._sync_layer_ui()
        self._refresh_subtitle_editor()
        self._update_empty_state()

    def _set_mode(self, mode, announce=True):
        if mode not in {"card", "video"}:
            return
        changed = self.mode != mode
        if changed:
            self._stop_transition_preview(refresh=False)
            if self.mode == "video" and self.playback_active:
                self.pause_playback()
            self.mode_projects[self.mode] = self._capture_mode_project(self.mode)
            if mode not in self.mode_projects:
                self.mode_projects[mode] = self._fresh_mode_project(
                    mode,
                    adopt_subtitles=(mode == "video"),
                    adopt_media=(
                        mode == "video" and self.media_kind == "video"
                    ),
                )
            self.mode = mode
            self._apply_mode_project(self.mode_projects[mode])
        else:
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
        self._update_transport_state()
        if self._layer_detail_wrap is not None:
            self._refresh_layer_inspector()
        self._update_timeline_visibility()
        self._update_empty_state()
        if announce and changed:
            if mode == "video":
                self._set_status(
                    "Video Overlay Mode — independent overlay/subtitle configuration; set per-layer timing and export a clean composited video",
                    "normal",
                )
            else:
                self._set_status(
                    "Title Card Mode — independent title card configuration; subtitles are hidden in this mode",
                    "normal",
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
            was_present = self._paned_has(self.timeline_frame)
            self._paned_add(self.timeline_frame, 2)
            self._schedule_timeline()
            if not was_present:
                self.root.after(120, self._prioritize_right_panes)
        else:
            self._paned_forget(self.timeline_frame)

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

    def _timeline_view_range(self):
        duration = self._video_duration()
        if duration <= 0:
            return 0.0, 0.0
        self._clamp_timeline_view()
        if self.timeline_zoom <= 1.0:
            return 0.0, duration
        start = max(0.0, min(duration, float(self.timeline_view_start)))
        end = min(duration, start + duration / self.timeline_zoom)
        if end <= start:
            end = min(duration, start + duration / max(1.0, self.timeline_zoom))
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
        self._timeline_header_hits = []
        self._timeline_seek_hits = []
        self._timeline_geometry = None
        if width < 60:
            return
        duration = self._video_duration()
        if duration <= 0:
            canvas.configure(height=100)
            canvas.create_text(
                width / 2,
                height / 2,
                text="Open a video to build a timing timeline",
                fill=MUTED,
                font=self.f_small,
            )
            return
        view_start, view_end = self._timeline_view_range()
        span = max(1e-6, view_end - view_start)
        fps = 30.0
        if self.video_info:
            try:
                fps = float(self.video_info.get("fps") or 30.0) or 30.0
            except (TypeError, ValueError):
                fps = 30.0
        left_width = min(170.0, max(120.0, width * 0.16))
        tx0 = left_width + 4.0
        tx1 = max(tx0 + 20.0, width - 10.0)
        ruler_h = 16.0

        def x_for(seconds):
            return tx0 + (tx1 - tx0) * (float(seconds) - view_start) / span

        def time_at(x):
            return view_start + (float(x) - tx0) / max(1.0, tx1 - tx0) * span

        def clipped(x0, x1):
            return max(tx0, x0), min(tx1, x1)

        canvas.create_rectangle(
            0, 0, width, ruler_h, fill="#0b141c", outline=""
        )
        canvas.create_line(
            left_width, ruler_h, left_width, max(ruler_h, height),
            fill=BORDER, width=1,
        )
        canvas.create_line(
            tx0, ruler_h, tx1, ruler_h, fill=BORDER, width=1,
        )
        target_seconds = max(1e-4, span * 78.0 / max(1.0, tx1 - tx0))
        frame_mode = target_seconds < 0.5 or span * fps <= 240.0
        if frame_mode:
            frame_step = max(1, int(math.ceil(target_seconds * fps)))
            nice_frames = [
                1, 2, 5, 10, 15, 20, 25, 30, 40, 50, 60, 100, 120, 150,
                200, 250, 300, 500, 600, 1000, 1500, 2000, 2500, 3000,
                5000, 6000, 10000,
            ]
            for candidate in nice_frames:
                if candidate >= frame_step:
                    frame_step = candidate
                    break
            tick_step = frame_step / fps
        else:
            nice_seconds = [
                0.5, 1, 2, 5, 10, 15, 20, 30, 60, 120, 300, 600, 1200,
                1800, 3600,
            ]
            tick_step = nice_seconds[-1]
            for candidate in nice_seconds:
                if candidate >= target_seconds:
                    tick_step = candidate
                    break
        first_tick = math.floor((view_start + 1e-9) / tick_step) * tick_step
        tick = first_tick
        tick_count = 0
        while tick <= view_end + 1e-9 and tick_count < 600:
            tx = x_for(tick)
            if tx >= tx0 - 0.5 and tx <= tx1 + 0.5:
                canvas.create_line(
                    tx, ruler_h - 4, tx, ruler_h, fill=BORDER_HI, width=1
                )
                label = (
                    f"f{int(round(tick * fps))}"
                    if frame_mode
                    else fmt_timestamp(tick)
                )
                canvas.create_text(
                    tx + 2,
                    2,
                    text=label,
                    anchor="nw",
                    fill=MUTED,
                    font=self.f_tiny,
                )
            tick += tick_step
            tick_count += 1
        canvas.create_text(
            6,
            4,
            text=(
                f"{format_timecode(view_start)} – {format_timecode(view_end)} · {fps:g} fps"
            ),
            anchor="nw",
            fill=MUTED,
            font=self.f_tiny,
        )

        track_specs = [
            ("source", "SOURCE VIDEO", 22.0),
            ("audio", "AUDIO WAVEFORM", 24.0),
            ("titles", "TITLES / BRANDING", 10.0),
            ("overlays", "IMAGE / TEXT OVERLAYS", 12.0),
            ("subtitles", "SUBTITLES", 18.0),
        ]
        header_h = 13.0
        y = ruler_h
        self._timeline_source_photo_refs = []
        if self._timeline_source_photo_media != self.media_id:
            self._timeline_source_photo_cache = {}
            self._timeline_source_photo_media = self.media_id
        nat_w, nat_h = self.media_natural
        aspect = (nat_w / nat_h) if nat_w and nat_h else 16.0 / 9.0

        for track_key, track_title, content_height in track_specs:
            state = self.timeline_track_state.get(
                track_key, {"expanded": True, "hidden": False}
            )
            hidden = bool(state.get("hidden", False))
            expanded = bool(state.get("expanded", True)) and not hidden
            row_content_h = content_height if expanded else 0.0
            row_bottom = y + header_h + row_content_h
            canvas.create_rectangle(
                0,
                y,
                width,
                y + header_h,
                fill="#0d1821" if not hidden else "#080e14",
                outline=BORDER,
                width=1,
            )
            arrow = "▶" if not expanded or hidden else "▼"
            canvas.create_text(
                6,
                y + header_h / 2.0,
                text=f"{arrow} {track_title}",
                anchor="w",
                fill=ACCENT if expanded else MUTED,
                font=self.f_tiny,
            )
            hide_box_x0 = left_width - 24
            canvas.create_rectangle(
                hide_box_x0,
                y + 1,
                left_width - 4,
                y + header_h - 1,
                fill="#182732" if not hidden else "#3a1a1a",
                outline=BORDER_HI,
                width=1,
            )
            canvas.create_text(
                (hide_box_x0 + left_width - 4) / 2.0,
                y + header_h / 2.0,
                text="H",
                fill=ERROR if hidden else MUTED,
                font=self.f_tiny,
            )
            self._timeline_header_hits.append(
                (0, y, hide_box_x0, y + header_h, track_key, "toggle")
            )
            self._timeline_header_hits.append(
                (hide_box_x0, y, left_width, y + header_h, track_key, "hide")
            )
            if expanded:
                canvas.create_rectangle(
                    tx0,
                    y + header_h,
                    tx1,
                    row_bottom,
                    fill="#081017",
                    outline="",
                )
                content_y = y + header_h
                content_center = content_y + row_content_h / 2.0
                if track_key == "source":
                    canvas.create_rectangle(
                        tx0 + 1,
                        content_y + 1,
                        tx1 - 1,
                        row_bottom - 1,
                        fill="#0c141c",
                        outline=BORDER,
                    )
                    thumb_h = max(10, int(row_content_h - 6))
                    thumb_w = max(12, int(round(thumb_h * aspect)))
                    for index, ts in enumerate(self.video_timestamps):
                        thumb = self._thumb_pils.get(index)
                        if thumb is None:
                            continue
                        if ts < view_start - span * 0.08 or ts > view_end + span * 0.08:
                            continue
                        tx = x_for(ts)
                        if tx < tx0 - thumb_w or tx > tx1 + thumb_w:
                            continue
                        cache_key = (index, thumb_w, thumb_h)
                        photo = self._timeline_source_photo_cache.get(cache_key)
                        if photo is None:
                            try:
                                resized = thumb.resize(
                                    (thumb_w, thumb_h), Image.Resampling.LANCZOS
                                )
                                photo = ImageTk.PhotoImage(resized)
                                self._timeline_source_photo_cache[cache_key] = photo
                            except Exception:
                                photo = None
                        if photo is not None:
                            self._timeline_source_photo_refs.append(photo)
                            half = thumb_w / 2.0
                            draw_x0 = max(tx0, tx - half)
                            draw_x1 = min(tx1, tx + half)
                            if draw_x1 > draw_x0:
                                canvas.create_image(
                                    (draw_x0 + draw_x1) / 2.0,
                                    content_center,
                                    image=photo,
                                )
                            canvas.create_line(
                                tx,
                                content_y,
                                tx,
                                row_bottom,
                                fill="#4b6577",
                                width=1,
                            )
                        canvas.create_text(
                            tx + 3,
                            content_y + 2,
                            text=f"{index + 1}",
                            anchor="nw",
                            fill=ACCENT,
                            font=self.f_tiny,
                        )
                elif track_key == "audio":
                    center_y = content_center
                    canvas.create_line(
                        tx0, center_y, tx1, center_y, fill="#243747", width=1
                    )
                    peaks = self._waveform_peaks
                    if peaks:
                        peak_count = len(peaks)
                        px = tx0
                        while px <= tx1:
                            t = time_at(px)
                            idx = int(
                                max(0, min(peak_count - 1, t / duration * (peak_count - 1)))
                            )
                            amplitude = max(0.0, min(1.0, float(peaks[idx])))
                            half = max(0.5, amplitude * (row_content_h / 2.0 - 3.0))
                            if amplitude > 0.005:
                                canvas.create_line(
                                    px,
                                    center_y - half,
                                    px,
                                    center_y + half,
                                    fill="#22d3ee",
                                    width=2,
                                )
                            px += 2.0
                    else:
                        canvas.create_text(
                            (tx0 + tx1) / 2.0,
                            center_y,
                            text="Waveform loading…",
                            fill=MUTED,
                            font=self.f_tiny,
                        )
                elif track_key == "titles":
                    tokens = [
                        token
                        for token in ("badge", "bar")
                        if token in self.stack_order
                        and bool(self.state.get(f"{token}_enabled", True))
                    ]
                    if tokens:
                        lane_h = max(4.0, (row_content_h - 4.0) / len(tokens))
                        for lane, token in enumerate(tokens):
                            x0, x1 = clipped(x_for(0.0), x_for(duration))
                            if x1 - x0 < 2.0:
                                x1 = min(tx1, x0 + 2.0)
                            top = content_y + 2.0 + lane * lane_h
                            color = ACCENT if token == self.active else "#f5b041"
                            canvas.create_rectangle(
                                x0,
                                top,
                                x1,
                                top + max(3.0, lane_h - 1.5),
                                fill=color,
                                outline="#FFFFFF" if token == self.active else "",
                                width=1,
                            )
                            self._timeline_hits.append(
                                (
                                    x0 - 2,
                                    top - 2,
                                    x1 + 2,
                                    top + max(3.0, lane_h - 1.5) + 2,
                                    token,
                                )
                            )
                    else:
                        canvas.create_text(
                            (tx0 + tx1) / 2.0,
                            content_center,
                            text="No quick title/badge layers",
                            fill=MUTED,
                            font=self.f_tiny,
                        )
                elif track_key == "overlays":
                    overlay_layers = [
                        self._find_layer(token)
                        for token in reversed(self.stack_order)
                        if token not in {"badge", "bar"}
                    ]
                    overlay_layers = [
                        layer
                        for layer in overlay_layers
                        if layer is not None and not layer.get("subtitle")
                    ]
                    if overlay_layers:
                        lanes = 3
                        lane_h = max(3.0, (row_content_h - 4.0) / lanes)
                        lane_ends = [view_start - 1.0] * lanes
                        for index, layer in enumerate(overlay_layers):
                            start, end = self._layer_time_range(layer)
                            if end < view_start or start > view_end:
                                continue
                            lane = next(
                                (
                                    idx
                                    for idx in range(lanes)
                                    if lane_ends[idx] <= start + 1e-4
                                ),
                                index % lanes,
                            )
                            lane_ends[lane] = max(lane_ends[lane], end)
                            x0, x1 = clipped(x_for(start), x_for(end))
                            if x1 < tx0 or x0 > tx1:
                                continue
                            if x1 - x0 < 2.0:
                                x1 = min(tx1, x0 + 2.0)
                            top = content_y + 2.0 + lane * lane_h
                            bar_h = max(3.0, lane_h - 1.5)
                            color = "#34d399" if layer.get("kind") == "image" else "#a78bfa"
                            canvas.create_rectangle(
                                x0,
                                top,
                                x1,
                                top + bar_h,
                                fill=color,
                                outline="#FFFFFF" if layer.get("id") == self.active else "",
                                width=1,
                            )
                            self._timeline_hits.append(
                                (x0 - 2, top - 2, x1 + 2, top + bar_h + 2, layer["id"])
                            )
                    else:
                        canvas.create_text(
                            (tx0 + tx1) / 2.0,
                            content_center,
                            text="No image/text overlay layers",
                            fill=MUTED,
                            font=self.f_tiny,
                        )
                elif track_key == "subtitles":
                    cues = self._sorted_subtitle_layers()
                    if cues:
                        lane_count = 3
                        lane_h = max(4.0, (row_content_h - 4.0) / lane_count)
                        lane_ends = [view_start - 1.0] * lane_count
                        for layer in cues:
                            start, end = self._layer_time_range(layer)
                            if end < view_start or start > view_end:
                                continue
                            lane = next(
                                (
                                    idx
                                    for idx in range(lane_count)
                                    if lane_ends[idx] <= start + 1e-4
                                ),
                                len(cues) % lane_count,
                            )
                            lane_ends[lane] = max(lane_ends[lane], end)
                            x0, x1 = clipped(x_for(start), x_for(end))
                            if x1 < tx0 or x0 > tx1:
                                continue
                            if x1 - x0 < 2.0:
                                x1 = min(tx1, x0 + 2.0)
                            top = content_y + 2.0 + lane * lane_h
                            bar_h = max(4.0, lane_h - 1.5)
                            if end <= start + 0.1:
                                color = "#f5b041"
                            else:
                                color = "#f472b6"
                            canvas.create_rectangle(
                                x0,
                                top,
                                x1,
                                top + bar_h,
                                fill=color,
                                outline="#FFFFFF" if layer.get("id") == self.active else "",
                                width=1,
                            )
                            self._timeline_seek_hits.append(
                                (
                                    x0 - 2,
                                    top - 2,
                                    x1 + 2,
                                    top + bar_h + 2,
                                    layer["id"],
                                )
                            )
                    else:
                        canvas.create_text(
                            (tx0 + tx1) / 2.0,
                            content_center,
                            text="No subtitle track",
                            fill=MUTED,
                            font=self.f_tiny,
                        )
            y += header_h + row_content_h
            canvas.create_line(0, y, width, y, fill=BORDER, width=1)

        total_height = int(round(max(100.0, y + 6.0)))
        if abs(height - total_height) >= 2:
            canvas.configure(height=total_height)
        playhead_x = x_for(self.playback_time)
        geometry = {
            "tx0": tx0,
            "tx1": tx1,
            "view_start": view_start,
            "view_end": view_end,
            "top": ruler_h,
            "bottom": max(ruler_h + 1, y),
            "left_width": left_width,
            "playhead_line": None,
            "playhead_marker": None,
        }
        if view_start - 1e-4 <= float(self.playback_time) <= view_end + 1e-4:
            geometry["playhead_line"] = canvas.create_line(
                playhead_x,
                ruler_h,
                playhead_x,
                y,
                fill="#f43f5e",
                width=2,
                tags=("playhead",),
            )
            geometry["playhead_marker"] = canvas.create_polygon(
                playhead_x - 5,
                0,
                playhead_x + 5,
                0,
                playhead_x,
                8,
                fill="#f43f5e",
                outline="",
                tags=("playhead",),
            )
        self._timeline_geometry = geometry

    def _update_timeline_playhead_position(self):
        geometry = self._timeline_geometry
        if not geometry or self.timeline_canvas is None:
            return
        view_start = geometry["view_start"]
        view_end = geometry["view_end"]
        now = float(self.playback_time)
        if now < view_start - 1e-4 or now > view_end + 1e-4:
            self._schedule_timeline()
            return
        span = max(1e-6, view_end - view_start)
        tx0 = geometry["tx0"]
        tx1 = geometry["tx1"]
        x = tx0 + (tx1 - tx0) * (now - view_start) / span
        canvas = self.timeline_canvas
        line_id = geometry.get("playhead_line")
        marker_id = geometry.get("playhead_marker")
        try:
            if line_id is not None:
                canvas.coords(
                    line_id, x, geometry["top"], x, geometry["bottom"]
                )
            if marker_id is not None:
                canvas.coords(
                    marker_id,
                    x - 5,
                    0,
                    x + 5,
                    0,
                    x,
                    8,
                )
            if line_id is None:
                geometry["playhead_line"] = canvas.create_line(
                    x,
                    geometry["top"],
                    x,
                    geometry["bottom"],
                    fill="#f43f5e",
                    width=2,
                    tags=("playhead",),
                )
                geometry["playhead_marker"] = canvas.create_polygon(
                    x - 5,
                    0,
                    x + 5,
                    0,
                    x,
                    8,
                    fill="#f43f5e",
                    outline="",
                    tags=("playhead",),
                )
        except tk.TclError:
            pass

    def _on_timeline_click(self, event):
        if self._timeline_geometry is None:
            self._draw_timeline()
        for x0, y0, x1, y1, track_key, action in getattr(
            self, "_timeline_header_hits", []
        ):
            if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                state = self.timeline_track_state.get(track_key, {})
                if action == "hide":
                    self.set_timeline_track_hidden(
                        track_key, not bool(state.get("hidden", False))
                    )
                else:
                    self.set_timeline_track_expanded(
                        track_key, not bool(state.get("expanded", True))
                    )
                return
        for x0, y0, x1, y1, layer_id in getattr(
            self, "_timeline_seek_hits", []
        ):
            if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                layer = self._find_layer(layer_id)
                if layer is not None:
                    self._set_active(layer_id)
                    start, _end = self._layer_time_range(layer)
                    if self.media_kind == "video":
                        self.seek_to_time(start, announce=False)
                        self._set_status(
                            f"Seeked to subtitle {format_timecode(start)}: {_clean_layer_text(layer.get('corrected_text') or layer.get('text', ''))[:60]}",
                            "normal",
                        )
                return
        geometry = self._timeline_geometry
        if geometry and geometry["tx0"] - 2 <= event.x <= geometry["tx1"] + 2:
            clicked_layer = None
            for x0, y0, x1, y1, layer_id in self._timeline_hits:
                if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                    clicked_layer = layer_id
                    break
            if clicked_layer is not None:
                self._set_active(clicked_layer)
            if self.media_kind == "video":
                self._begin_timeline_scrub(event.x)
            return

    def _timeline_time_at_x(self, x):
        geometry = self._timeline_geometry
        if not geometry:
            return 0.0
        view_start = geometry["view_start"]
        view_end = geometry["view_end"]
        span = max(1e-6, view_end - view_start)
        return max(
            0.0,
            min(
                self._video_duration(),
                view_start
                + (float(x) - geometry["tx0"])
                / max(1.0, geometry["tx1"] - geometry["tx0"])
                * span,
            ),
        )

    def _begin_timeline_scrub(self, x):
        if self.playback_active:
            self.pause_playback()
        self._timeline_scrubbing = True
        self._timeline_scrub_to(x, immediate=True)

    def _timeline_scrub_to(self, x, immediate=False):
        target = self._timeline_time_at_x(x)
        self._timeline_pending_time = target
        self.playback_time = target
        self._update_transport_position()
        self._update_timeline_playhead_position()
        if self._timeline_scrub_after is not None:
            try:
                self.root.after_cancel(self._timeline_scrub_after)
            except tk.TclError:
                pass
            self._timeline_scrub_after = None
        if immediate:
            self.seek_to_time(target, announce=False)
            return
        delay = 0 if time.monotonic() >= getattr(self, "_timeline_scrub_last", 0.0) + 0.09 else 60
        self._timeline_scrub_after = self.root.after(
            delay, self._flush_timeline_scrub
        )

    def _flush_timeline_scrub(self):
        self._timeline_scrub_after = None
        if not self._timeline_scrubbing or self._timeline_pending_time is None:
            return
        target = float(self._timeline_pending_time)
        self._timeline_scrub_last = time.monotonic()
        self.seek_to_time(target, announce=False)

    def _on_timeline_drag(self, event):
        if not self._timeline_scrubbing:
            return None
        self._timeline_scrub_to(event.x)
        return "break"

    def _on_timeline_release(self, event):
        if not self._timeline_scrubbing:
            return None
        if self._timeline_scrub_after is not None:
            try:
                self.root.after_cancel(self._timeline_scrub_after)
            except tk.TclError:
                pass
            self._timeline_scrub_after = None
        target = (
            float(self._timeline_pending_time)
            if self._timeline_pending_time is not None
            else self._timeline_time_at_x(event.x)
        )
        self._timeline_scrubbing = False
        self._timeline_pending_time = None
        self.seek_to_time(target, announce=False)
        self._set_status(f"Seeked to {format_timecode(target)}", "normal")
        return "break"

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
            "Titler",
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
        if self.base_full is None and self._playback_frame is None:
            self._draw_placeholder()
            return
        metrics = self._preview_layout_metrics()
        if metrics is None:
            return
        _cw, _ch, pw, ph, scale, ox, oy = metrics
        canvas = self.preview_canvas
        self.preview_scale = scale
        self.preview_rect = (ox, oy, pw, ph)

        use_playback_frame = (
            self.media_kind == "video" and self._playback_frame is not None
        )
        if use_playback_frame:
            frame_source = self._playback_frame
            if (
                self.preview_base is None
                or self.preview_base_src is not frame_source
                or self.preview_base_dims != (pw, ph)
            ):
                if frame_source.size == (pw, ph):
                    self.preview_base = frame_source
                else:
                    self.preview_base = frame_source.resize(
                        (pw, ph), Image.Resampling.LANCZOS
                    )
                self.preview_base_src = frame_source
                self.preview_base_dims = (pw, ph)
        elif (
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
                current_time=(
                    self._current_preview_time()
                    if self.media_kind == "video"
                    else None
                ),
            )
        if self.mode == "video" and self.media_kind == "video":
            current_time = self._current_preview_time()
            for cue in self._sorted_subtitle_layers():
                draw_subtitle_cue(
                    rendered, cue, self.preview_scale, current_time
                )
        self._last_rendered_preview = rendered
        self._update_fullscreen_image(rendered)
        self._update_detached_preview_image(rendered)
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
        if self.playback_active:
            return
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
        if not self.safe_zone_var.get():
            return
        width, height = CANVAS[self.current_fmt]
        include_platform = bool(
            getattr(self, "safe_zone_platform_var", None) is None
            or self.safe_zone_platform_var.get()
        )
        geometry = safe_zone_geometry(width, height, include_platform)
        sx = pw / float(max(1, width))
        sy = ph / float(max(1, height))

        def mapped(rect):
            x0, y0, x1, y1 = rect
            return (
                ox + x0 * sx,
                oy + y0 * sy,
                ox + x1 * sx,
                oy + y1 * sy,
            )

        for label, rect, kind in geometry["platform"]:
            if not include_platform:
                continue
            x0, y0, x1, y1 = mapped(rect)
            if kind == "top":
                fill, outline, text_fill = "#f87171", "#fca5a5", "#ffe4e6"
            elif kind == "bottom":
                fill, outline, text_fill = "#f59e0b", "#fcd34d", "#fff7ed"
            else:
                fill, outline, text_fill = "#60a5fa", "#93c5fd", "#eff6ff"
            canvas.create_rectangle(
                x0,
                y0,
                x1,
                y1,
                fill=fill,
                stipple="gray25",
                outline=outline,
                width=1,
                dash=(4, 3),
            )
            if kind == "top":
                tx, ty, anchor = x0 + 8, y0 + 6, "nw"
            elif kind == "bottom":
                tx, ty, anchor = x0 + 8, y0 + 6, "nw"
            else:
                tx, ty, anchor = x0 + 6, y0 + 6, "nw"
            canvas.create_text(
                tx,
                ty,
                text=label,
                anchor=anchor,
                fill=text_fill,
                font=self.f_tiny,
            )
        title_rect = mapped(geometry["title_safe"])
        canvas.create_rectangle(
            *title_rect,
            outline="#34d399",
            width=1,
            dash=(5, 4),
        )
        canvas.create_text(
            title_rect[0] + 6,
            title_rect[1] + 6,
            text="TITLE SAFE",
            anchor="nw",
            fill="#a7f3d0",
            font=self.f_tiny,
        )
        action_rect = mapped(geometry["action_safe"])
        canvas.create_rectangle(
            *action_rect,
            outline="#93c5fd",
            width=1,
            dash=(3, 3),
        )
        canvas.create_text(
            action_rect[2] - 6,
            action_rect[1] + 6,
            text="ACTION SAFE",
            anchor="ne",
            fill="#bfdbfe",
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
        cmd = [
            tool_path("ffmpeg"),
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            *ffmpeg_thread_args(),
            "-y",
        ]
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
            if not self._confirm_save_before_source_replace(
                f"replacing the image source with {Path(path).name}"
            ):
                return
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
            if not self._confirm_save_before_source_replace(
                f"replacing the video source with {Path(path).name}"
            ):
                return
            self.open_path(path, kind="video")

    def open_path(self, path, kind=None):
        if not path or not os.path.isfile(path):
            self._show_error("File not found", f"Could not find: {path}")
            return
        if kind is None:
            try:
                kind = self._detect_media_kind(path)
            except Exception as exc:
                self._show_error("Unsupported media", str(exc))
                return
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
        if self.mode == "video":
            self._set_mode("card", announce=False)
        try:
            natural_w, natural_h = probe_image(path)
        except Exception as exc:
            self._show_error("Cannot open image", str(exc))
            return
        self._cancel_old_jobs()
        self._stop_transition_preview(refresh=False)
        self._reset_playback_state()
        self._clear_history()
        self.media_id += 1
        self.frame_job_id += 1
        self.base_job_id += 1
        self.media_kind = "image"
        self.media_path = path
        self.media_natural = (natural_w, natural_h)
        self.preview_view_mode = "fit"
        self.preview_view_zoom = 1.0
        if getattr(self, "preview_zoom_var", None) is not None:
            self.preview_zoom_var.set("Fit")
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
        old_w, old_h = CANVAS[self.current_fmt]
        new_fmt = self._compute_effective_fmt()
        if new_fmt != self.current_fmt:
            new_w, new_h = CANVAS[new_fmt]
            self.current_fmt = new_fmt
            self._apply_layout_defaults()
            if self._subtitle_layers():
                self._scale_subtitle_style_to_canvas(
                    new_w / float(old_w),
                    new_h / float(old_h),
                    min(new_w / float(old_w), new_h / float(old_h)),
                )
            else:
                self._init_subtitle_style()
            self._enforce_geometry()
            self._clamp_layers()
            self._sync_vars_from_state()
            self._refresh_field_limits()
        self._update_header()
        self._update_info_label()
        self.root.title(f"{Path(path).name} — Titler")
        self._set_export_enabled(False)
        self._update_transport_state()
        self._update_transport_position()
        self._update_timeline_visibility()
        self._set_placeholder(
            "Preparing image…",
            Path(path).name,
            f"Fitting into {ORIENT_LABEL[self.current_fmt]} · {CANVAS[self.current_fmt][0]} × {CANVAS[self.current_fmt][1]}",
        )
        self._set_status(f"Loading image: {Path(path).name}", "normal")
        self._project_dirty = False
        self._update_empty_state()
        self._request_image_base()

    def _open_video(self, path):
        try:
            info = probe_video(path)
        except Exception as exc:
            self._show_error("Cannot open video", str(exc))
            return
        self._cancel_old_jobs()
        self._stop_transition_preview(refresh=False)
        self._reset_playback_state()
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
        try:
            source_fps = float(info.get("fps") or 25.0)
        except (TypeError, ValueError):
            source_fps = 25.0
        self.playback_preview_fps = min(60.0, max(24.0, source_fps or 25.0))
        self._tile_cache = {}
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
        self.playback_time = 0.0
        self._playback_frame = None
        self.preview_view_mode = "fit"
        self.preview_view_zoom = 1.0
        if getattr(self, "preview_zoom_var", None) is not None:
            self.preview_zoom_var.set("Fit")
        old_w, old_h = CANVAS[self.current_fmt]
        new_fmt = self._compute_effective_fmt()
        if new_fmt != self.current_fmt:
            new_w, new_h = CANVAS[new_fmt]
            self.current_fmt = new_fmt
            self._apply_layout_defaults()
            if self._subtitle_layers():
                self._scale_subtitle_style_to_canvas(
                    new_w / float(old_w),
                    new_h / float(old_h),
                    min(new_w / float(old_w), new_h / float(old_h)),
                )
            else:
                self._init_subtitle_style()
            self._enforce_geometry()
            self._clamp_layers()
            self._sync_vars_from_state()
            self._refresh_field_limits()
        self._update_header()
        self._update_info_label()
        self.root.title(f"{Path(path).name} — Titler")
        self._set_export_enabled(False)
        try:
            self.thumb_strip_expanded = bool(self.root.winfo_height() >= 760)
        except tk.TclError:
            self.thumb_strip_expanded = True
        self._show_rail()
        self._update_transport_state()
        self._update_transport_position()
        self._update_timeline_visibility()
        self._set_status(f"Probing video frames: {Path(path).name}", "normal")
        self._start_frames()
        self._start_waveform_analysis()
        self._project_dirty = False
        self._update_empty_state()

    def _workspace_has(self, widget):
        if self.workspace_paned is None or widget is None:
            return False
        try:
            return str(widget) in [str(p) for p in self.workspace_paned.panes()]
        except tk.TclError:
            return False

    def toggle_left_panel(self):
        if self.left_pane is None or self.workspace_paned is None:
            return
        self.left_panel_visible = not self.left_panel_visible
        if self.left_panel_visible:
            if not self._workspace_has(self.left_pane):
                self.workspace_paned.insert(0, self.left_pane, weight=1)
        else:
            if self._workspace_has(self.left_pane):
                self.workspace_paned.forget(self.left_pane)

    def toggle_subtitle_panel(self):
        if self.subtitle_editor_window is not None:
            self._close_subtitle_editor()
        else:
            self.open_subtitle_editor()

    def _paned_has(self, widget):
        if self.right_paned is None or widget is None:
            return False
        try:
            return str(widget) in [str(pane) for pane in self.right_paned.panes()]
        except tk.TclError:
            return False

    def _paned_add(self, widget, weight):
        if self.right_paned is None or widget is None:
            return
        if not self._paned_has(widget):
            self.right_paned.add(widget, weight=weight)

    def _paned_forget(self, widget):
        if self.right_paned is None or widget is None:
            return
        if self._paned_has(widget):
            self.right_paned.forget(widget)

    def _show_rail(self):
        self._paned_add(self.rail_frame, 1)
        self._update_timeline_visibility()
        self._update_thumb_strip_visibility()
        self._schedule_rail_redraw()
        self._request_visible_thumbs()
        self.root.after(120, self._prioritize_right_panes)

    def _prioritize_right_panes(self):
        if self.right_paned is None:
            return
        try:
            self.root.update_idletasks()
            total_h = self.right_paned.winfo_height()
            has_rail = self._paned_has(self.rail_frame)
            has_timeline = self._paned_has(self.timeline_frame)
            if total_h < 180:
                return
            rail_req = self.rail_frame.winfo_reqheight() if has_rail else 0
            timeline_req = self.timeline_frame.winfo_reqheight() if has_timeline else 0
            rail_h = max(84, min(max(84, rail_req), max(84, int(total_h * 0.26)))) if has_rail else 0
            timeline_h = (
                max(120, min(max(120, timeline_req), max(120, int(total_h * 0.30))))
                if has_timeline
                else 0
            )
            remaining_for_preview = total_h - rail_h - timeline_h
            if remaining_for_preview < 140:
                deficit = 140 - remaining_for_preview
                reduce_timeline = min(deficit, max(0, timeline_h - 100))
                timeline_h -= reduce_timeline
                deficit -= reduce_timeline
                reduce_rail = min(deficit, max(0, rail_h - 72))
                rail_h -= reduce_rail
            preview_h = max(60, total_h - rail_h - timeline_h)
            if has_rail and has_timeline:
                self.right_paned.sashpos(0, preview_h)
                self.right_paned.sashpos(1, preview_h + rail_h)
            elif has_rail:
                self.right_paned.sashpos(0, preview_h)
            elif has_timeline:
                self.right_paned.sashpos(0, preview_h)
        except tk.TclError:
            pass

    def _hide_rail(self):
        self._paned_forget(self.rail_frame)
        self._paned_forget(self.timeline_frame)
        self._cancel_thumbnail_jobs()
        if self._rail_redraw_after is not None:
            try:
                self.root.after_cancel(self._rail_redraw_after)
            except tk.TclError:
                pass
            self._rail_redraw_after = None

    def toggle_thumb_strip(self):
        self.thumb_strip_expanded = not self.thumb_strip_expanded
        self._update_thumb_strip_visibility()
        if self.thumb_strip_expanded:
            self._schedule_rail_redraw()
            self._request_visible_thumbs()
        self.root.after(10, self._reclaim_rail_pane)

    def _reclaim_rail_pane(self):
        if self.right_paned is None or not self._paned_has(self.rail_frame):
            return
        self.root.update_idletasks()
        try:
            target = max(80, self.rail_frame.winfo_reqheight())
            current = self.rail_frame.winfo_height()
            delta = current - target
            if abs(delta) > 2:
                sash0 = self.right_paned.sashpos(0)
                self.right_paned.sashpos(0, max(40, sash0 + delta))
        except tk.TclError:
            pass

    def _update_thumb_strip_visibility(self):
        if self.rail_strip_wrap is None:
            return
        if self.thumb_strip_expanded:
            if not self.rail_strip_wrap.winfo_manager():
                self.rail_strip_wrap.grid(
                    row=2, column=0, sticky="ew", padx=8, pady=(0, 8)
                )
        elif self.rail_strip_wrap.winfo_manager():
            self.rail_strip_wrap.grid_remove()
        if self.thumb_collapse_btn is not None:
            try:
                self.thumb_collapse_btn.configure(
                    text="Collapse" if self.thumb_strip_expanded else "Expand"
                )
            except tk.TclError:
                pass

    def _cancel_thumbnail_jobs(self):
        if self._frame_cancel is not None:
            try:
                self._frame_cancel.set()
            except Exception:
                pass
        self._thumb_inflight.clear()
        self._thumb_requested.clear()

    def _thumb_geometry(self):
        canvas = self.rail_canvas
        count = len(self.video_timestamps)
        if canvas is None or count <= 0:
            return None
        nat_w, nat_h = self.media_natural
        aspect = (nat_w / nat_h) if nat_w and nat_h else 16.0 / 9.0
        thumb_h = 62.0
        thumb_w = max(18.0, min(116.0, thumb_h * aspect))
        slot_w = max(88.0, thumb_w + 16.0)
        pad_x = 6.0
        total_w = pad_x * 2 + count * slot_w
        return {
            "canvas": canvas,
            "count": count,
            "aspect": aspect,
            "thumb_h": thumb_h,
            "thumb_w": thumb_w,
            "slot_w": slot_w,
            "pad_x": pad_x,
            "total_w": total_w,
            "height": max(84, int(round(thumb_h + 28))),
        }

    def _visible_thumb_range(self):
        geometry = self._thumb_geometry()
        if geometry is None:
            return (0, -1)
        canvas = geometry["canvas"]
        width = max(1, canvas.winfo_width())
        try:
            x0 = float(canvas.canvasx(0))
        except tk.TclError:
            x0 = 0.0
        x1 = x0 + width
        first = int((x0 - geometry["pad_x"]) // geometry["slot_w"]) - 1
        last = int((x1 - geometry["pad_x"]) // geometry["slot_w"]) + 2
        first = max(0, first)
        last = min(geometry["count"] - 1, last)
        return first, last

    def _start_frames(self):
        if self.media_kind != "video" or not self.video_info or not self.media_path:
            return
        self._cancel_thumbnail_jobs()
        self._thumb_pause_event.clear()
        cancel = threading.Event()
        self._frame_cancel = cancel
        self.frame_job_id += 1
        job_id = self.frame_job_id
        media_id = self.media_id
        self._frame_job = job_id
        self._frame_media = media_id
        self.base_job_id += 1
        if self._base_cancel is not None:
            self._base_cancel.set()
            self._base_cancel = None
        self._thumb_pils = {}
        self._thumb_errors = {}
        self._frame_results = {}
        self._thumb_inflight.clear()
        self._thumb_requested.clear()
        self._thumb_photo_cache = {}
        self._thumb_cache_media = media_id
        duration = float(self.video_info.get("duration", 0.0) or 0.0)
        if duration <= 0:
            self.video_timestamps = []
            self._thumb_count = 0
            self._update_rail_status()
            return
        step = max(0.25, duration / 100.0)
        count = max(1, int(math.ceil(duration / step)))
        count = min(count, 600)
        self._thumb_step = step
        self._thumb_count = count
        self.video_timestamps = [
            max(0.0, min(duration - 0.001, index * step))
            for index in range(count)
        ]
        self.current_frame_count = count
        if self.frame_count_var is not None:
            self.frame_count_var.set(str(count))
        self.selected_frame = None
        self.base_full = None
        self.base_key = None
        self.preview_base = None
        self._playback_frame = None
        self._set_export_enabled(False)
        self._redraw_rail()
        self._update_rail_status()
        self._schedule_timeline()
        self._update_info_label()
        self._set_status(
            f"Preparing thumbnails for {Path(self.media_path).name} · {count} positions over {duration:.1f}s",
            "normal",
        )
        self._set_placeholder(
            "Preparing video preview…",
            Path(self.media_path).name,
            f"{duration:.1f} s source · {self.video_info.get('width')}×{self.video_info.get('height')}",
        )
        self._start_video_base_for_frame(0)
        self.root.after(10, self._request_visible_thumbs)
        self.root.after(20, self._schedule_rail_redraw)

    def _submit_thumb_work(self, media_id, job_id, index, ts, path, cancel):
        preview_height = 96
        cmd = [
            tool_path("ffmpeg"),
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            *ffmpeg_thread_args(),
        ]
        if ts > 0:
            cmd += ["-ss", f"{ts:.6f}"]
        cmd += [
            "-i",
            path,
            "-map",
            "0:v:0",
            "-vf",
            f"scale=-2:{preview_height}",
            "-frames:v",
            "1",
            "-an",
            "-sn",
            "-f",
            "image2pipe",
            "-vcodec",
            "mjpeg",
            "-q:v",
            "3",
            "pipe:1",
        ]

        def work():
            try:
                if cancel.is_set() or self._thumb_pause_event.is_set():
                    return
                proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
                while proc.poll() is None:
                    if cancel.is_set() or self._thumb_pause_event.is_set():
                        try:
                            proc.terminate()
                        except OSError:
                            pass
                        try:
                            proc.wait(timeout=1.0)
                        except Exception:
                            try:
                                proc.kill()
                            except OSError:
                                pass
                        return
                    try:
                        proc.wait(timeout=0.08)
                    except subprocess.TimeoutExpired:
                        continue
                output = proc.stdout.read() if proc.stdout is not None else b""
                if proc.returncode != 0 or not output:
                    raise RuntimeError("thumbnail extraction failed")
                image = Image.open(io.BytesIO(output)).convert("RGB")
                if (
                    cancel.is_set()
                    or self._thumb_pause_event.is_set()
                    or media_id != self.media_id
                ):
                    return
                self.ui_queue.put(
                    ("thumb", media_id, job_id, index, ts, image, None)
                )
            except Exception as exc:
                if not cancel.is_set() and media_id == self.media_id:
                    self.ui_queue.put(
                        ("thumb", media_id, job_id, index, ts, None, str(exc))
                    )

        self.pool.submit(work)

    def _on_frame_count_commit(self, _event=None):
        return None

    def _on_reextract(self):
        if self.media_kind != "video":
            return
        self._start_frames()

    def _on_rail_configure(self, _event=None):
        if self.closed or self.media_kind != "video":
            return
        self._schedule_rail_redraw()

    def _schedule_rail_redraw(self):
        if self.closed or self.rail_canvas is None:
            return
        if self._rail_redraw_after is not None:
            return
        self._rail_redraw_after = self.root.after(20, self._rail_resize_redraw)

    def _rail_resize_redraw(self):
        self._rail_redraw_after = None
        if not self.closed and self.media_kind == "video":
            self._redraw_rail()
            self._request_visible_thumbs()

    def _rail_xscroll_set(self, *args):
        if self.rail_scroll is not None:
            self.rail_scroll.set(*args)
        self._schedule_rail_redraw()

    def _rail_scroll_command(self, *args):
        self.rail_canvas.xview(*args)
        self._schedule_rail_redraw()
        self.root.after(30, self._request_visible_thumbs)

    def _on_rail_wheel(self, event):
        try:
            delta = int(getattr(event, "delta", 0) or 0)
        except (TypeError, ValueError):
            delta = 0
        if delta:
            self.rail_canvas.xview_scroll(-3 if delta > 0 else 3, "units")

    def _thumb_photo_for(self, index, width, height):
        key = (index, int(width), int(height))
        cached = self._thumb_photo_cache.get(key)
        if cached is not None:
            return cached
        thumb = self._thumb_pils.get(index)
        if thumb is None:
            return None
        try:
            resized = thumb.resize((int(width), int(height)), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(resized)
        except Exception:
            return None
        self._thumb_photo_cache[key] = photo
        return photo

    def _redraw_rail(self):
        if self.closed or self.media_kind != "video" or self.rail_canvas is None:
            return
        canvas = self.rail_canvas
        canvas.delete("all")
        self._thumb_boxes = []
        if not self.thumb_strip_expanded:
            return
        geometry = self._thumb_geometry()
        if geometry is None:
            canvas.configure(scrollregion=(0, 0, 1, 1), height=88)
            return
        count = geometry["count"]
        cw = max(40, canvas.winfo_width())
        canvas.configure(
            scrollregion=(0, 0, geometry["total_w"], geometry["height"]),
            height=geometry["height"],
        )
        first, last = self._visible_thumb_range()
        if last < first:
            return
        pad_x = geometry["pad_x"]
        slot_w = geometry["slot_w"]
        thumb_w = geometry["thumb_w"]
        thumb_h = geometry["thumb_h"]
        for index in range(first, last + 1):
            if index >= count:
                break
            slot_x0 = pad_x + index * slot_w
            x0 = slot_x0 + (slot_w - thumb_w) / 2.0
            y0 = 4.0
            selected = index == self.selected_frame
            canvas.create_rectangle(
                slot_x0 + 1,
                1,
                slot_x0 + slot_w - 1,
                geometry["height"] - 2,
                fill="#0c141c",
                outline=ACCENT if selected else BORDER,
                width=2 if selected else 1,
            )
            photo = self._thumb_photo_for(index, thumb_w, thumb_h)
            if photo is not None:
                canvas.create_image(x0, y0, anchor="nw", image=photo)
            else:
                blank = "#140f0f" if index in self._thumb_errors else "#070b0f"
                canvas.create_rectangle(
                    x0, y0, x0 + thumb_w, y0 + thumb_h, fill=blank, outline=""
                )
                mark = "!" if index in self._thumb_errors else "…"
                color = ERROR if index in self._thumb_errors else MUTED
                canvas.create_text(
                    x0 + thumb_w / 2.0,
                    y0 + thumb_h / 2.0,
                    text=mark,
                    fill=color,
                    font=self.f_tiny,
                )
            canvas.create_text(
                slot_x0 + slot_w / 2.0,
                y0 + thumb_h + 10.0,
                text=f"{index + 1} · {fmt_timestamp(self.video_timestamps[index])}",
                fill=ACCENT if selected else MUTED,
                font=self.f_tiny,
            )
            self._thumb_boxes.append(
                (slot_x0, 0, slot_x0 + slot_w, geometry["height"], index)
            )
        self._update_rail_status()

    def _update_rail_status(self):
        if self.rail_status_var is None:
            return
        count = len(self.video_timestamps)
        if count == 0:
            self.rail_status_var.set("")
            return
        loaded = len(self._thumb_pils)
        inflight = len(self._thumb_inflight)
        text = f"{loaded}/{count} thumbs loaded"
        if inflight:
            text += f" · extracting {inflight}"
        self.rail_status_var.set(text)

    def _request_visible_thumbs(self):
        if (
            self.closed
            or self.media_kind != "video"
            or not self.media_path
            or self.playback_active
            or not self.thumb_strip_expanded
        ):
            return
        first, last = self._visible_thumb_range()
        if last < first:
            return
        cancel = self._frame_cancel
        if cancel is None or cancel.is_set():
            return
        media_id = self.media_id
        job_id = self.frame_job_id
        max_inflight = 2
        for index in range(first, last + 1):
            if len(self._thumb_inflight) >= max_inflight:
                break
            if index < 0 or index >= len(self.video_timestamps):
                continue
            if index in self._thumb_pils or index in self._thumb_errors:
                continue
            if index in self._thumb_inflight:
                continue
            self._thumb_inflight.add(index)
            self._thumb_requested.add(index)
            self._submit_thumb_work(
                media_id,
                job_id,
                index,
                self.video_timestamps[index],
                self.media_path,
                cancel,
            )
        self._update_rail_status()

    def _on_rail_click(self, event):
        index = self._thumb_index_at(event.x, event.y)
        if index is not None:
            self._select_frame(index)

    def _on_rail_hover(self, event):
        index = self._thumb_index_at(event.x, event.y)
        self.rail_canvas.configure(cursor="hand2" if index is not None else "")

    def _thumb_index_at(self, x, y):
        try:
            x = float(self.rail_canvas.canvasx(x))
        except tk.TclError:
            pass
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
            and abs(
                float(self.playback_time) - float(self.video_timestamps[index])
            )
            < 0.05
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
        ts = self.video_timestamps[index]
        self.playback_time = float(ts)
        self.playback_active = False
        self.playback_paused = True
        self._stop_playback_timer()
        self._stop_playback_stream()
        self._stop_playback_audio()
        self._playback_frame = None
        self._playback_frame_time = float(ts)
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
        self._base_media_id = self.media_id
        self._update_transport_state()
        self._update_transport_position()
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
        if index < 0 or index >= len(self.video_timestamps):
            return
        self._thumb_inflight.discard(index)
        if index in self._frame_results:
            return
        if image is not None:
            self._thumb_pils[index] = image
            self._thumb_errors.pop(index, None)
        else:
            self._thumb_errors[index] = error or "extraction failed"
        self._frame_results[index] = image is not None
        self._schedule_rail_redraw()
        self._schedule_timeline()
        self._update_rail_status()
        self._request_visible_thumbs()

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
            self._update_transport_position()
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
                elif kind == "preview_frame":
                    _, job_id, media_id, ts, image, error = event
                    self._on_preview_frame_event(
                        job_id, media_id, ts, image, error
                    )
                elif kind == "waveform":
                    _, media_id, peaks, error = event
                    if media_id == self.media_id:
                        self._waveform_peaks = peaks or []
                        self._schedule_timeline()
                elif kind == "playback_stream_failed":
                    _, stream_id, start_time, dims = event
                    self._on_playback_stream_failed(stream_id, start_time, dims)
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
        self, token, state, layers_by_id, fmt, width, height, scale, current_time=None
    ):
        layer = layers_by_id.get(token)
        if token in {"badge", "bar"}:
            cache_payload = state
        else:
            if layer is None:
                return None
            cache_payload = layer
        try:
            cache_key = hashlib.sha1(
                json.dumps(
                    {
                        "token": token,
                        "payload": cache_payload,
                        "fmt": fmt,
                        "dims": (int(width), int(height)),
                        "scale": round(float(scale), 6),
                    },
                    sort_keys=True,
                    default=str,
                ).encode("utf-8")
            ).hexdigest()
        except Exception:
            cache_key = None
        if cache_key is not None:
            cached = self._tile_cache.get(cache_key)
            if cached is not None:
                return cached
        tile = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        if token == "badge":
            draw_quick_badge(tile, state, scale)
        elif token == "bar":
            draw_quick_bar(tile, state, fmt, scale)
        elif layer.get("kind") == "image":
            source = load_layer_source(effective_image_layer_path(layer))
            if source is None:
                return None
            draw_image_layer(tile, layer, scale, source)
        else:
            draw_text_layer(tile, layer, scale, current_time)
        if cache_key is not None:
            if len(self._tile_cache) > 96:
                self._tile_cache.clear()
            self._tile_cache[cache_key] = tile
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
                    token, clean_state, layers_by_id, fmt, width, height, scale, current_time
                )
            else:
                layer = layers_by_id.get(token)
                if layer is None:
                    continue
                settings = transition_settings_from(layer, "")
                start, end = self._layer_time_range(layer)
                rect = self._layer_effect_rect(token, state, fmt, layer)
                tile = self._render_token_tile(
                    token, clean_state, layers_by_id, fmt, width, height, scale, current_time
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
        self, source, target, fmt, duration, fps, overlays, subtitle_ass=None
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
        if subtitle_ass:
            escaped_ass = (
                str(subtitle_ass)
                .replace("\\", "\\\\")
                .replace(":", "\\:")
                .replace("'", "\\'")
            )
            filters.append(f"[{current}]subtitles='{escaped_ass}'[subs0]")
            current = "subs0"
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
        ]
        thread_limit = str(env_compat("FFMPEG_THREADS", "") or "").strip()
        if thread_limit:
            cmd += ["-threads", thread_limit]
        cmd += ["-t", f"{duration:.3f}", tmp]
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
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        src_w, src_h = self.media_natural
        try:
            fps = float(self.video_info.get("fps") or 30.0) or 30.0
        except (TypeError, ValueError):
            fps = 30.0
        clean_state = video_overlay_quick_state(self.state)
        badge_visual = bool(
            self.state.get("badge_enabled", True)
            and clean_state.get("badge_text", "").strip()
        )
        bar_visual = bool(
            self.state.get("bar_enabled", True)
            and (
                clean_state.get("title_text", "").strip()
                or clean_state.get("subtitle_text", "").strip()
            )
        )
        overlays_present = bool(self.layers) or badge_visual or bar_visual
        subtitles_count = len(self._subtitle_layers())
        dialog = tk.Toplevel(self.root)
        dialog.title("Export Video — Titler")
        dialog.configure(bg=BG)
        dialog.transient(self.root)
        dialog.geometry("580x500")
        body = ttk.Frame(dialog, style="Panel.TFrame", padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="EXPORT VIDEO", style="SectionLight.TLabel").pack(anchor="w", pady=(0, 4))
        ttk.Label(
            body,
            text="Review the output settings before choosing a file. Subtitle files can be uploaded separately; burning them into video is optional and off by default.",
            style="Hint.TLabel",
            wraplength=540,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))
        info_lines = [
            ("Output resolution", f"{canvas_w} × {canvas_h} (source {src_w} × {src_h})"),
            ("Frame rate", f"{fps:g} fps (source timing preserved)"),
            ("Video codec", "H.264 (libx264, CRF 18) — or stream copy when no compositing is required"),
            ("Audio handling", "Copy source audio unchanged (-c:a copy)"),
            ("Title overlays", f"{'Included' if overlays_present else 'None'} · {len(self.layers)} overlay layer(s)"),
            ("Subtitle track", f"{subtitles_count} cue(s) · exported separately unless burn-in selected"),
        ]
        for label, value in info_lines:
            row = ttk.Frame(body, style="Panel.TFrame")
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label, style="PanelMuted.TLabel", width=18, anchor="w").pack(side="left")
            ttk.Label(row, text=value, style="Hint.TLabel", wraplength=380, justify="left").pack(side="left", fill="x", expand=True)
        burn_var = tk.BooleanVar(value=bool(self.subtitle_burn_in_var.get()))
        if self.subtitle_burn_in_var is not None:
            self.subtitle_burn_in_var.set(False)
            burn_var.set(False)
        burn_check = tk.Checkbutton(
            body,
            text="Explicitly burn subtitles permanently into the exported video",
            variable=burn_var,
            bg=PANEL,
            fg=WARN_COLOR,
            selectcolor=FIELD,
            activebackground=PANEL,
            activeforeground=TEXT,
            highlightthickness=0,
            bd=0,
            font=self.f_small_bold,
        )
        burn_check.pack(anchor="w", pady=(10, 4))
        if subtitles_count == 0:
            burn_check.configure(state="disabled")
        ttk.Label(
            body,
            text="Leave unchecked to keep video clean for separate YouTube subtitle upload.",
            style="Hint.TLabel",
            wraplength=540,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))
        button_row = ttk.Frame(body, style="Panel.TFrame")
        button_row.pack(fill="x", pady=(10, 0))

        def proceed():
            burn_choice = bool(burn_var.get()) if subtitles_count else False
            if self.subtitle_burn_in_var is not None:
                self.subtitle_burn_in_var.set(burn_choice)
            dialog.destroy()
            self._export_video_confirmed(overlays_present, burn_choice)

        ttk.Button(button_row, text="Cancel", style="Small.TButton", command=dialog.destroy).pack(side="right")
        ttk.Button(button_row, text="Choose Output MP4…", style="Accent.TButton", command=proceed).pack(side="right", padx=(0, 8))
        dialog.bind("<Escape>", lambda _e: dialog.destroy())
        self.root.wait_window(dialog)

    def _run_ffmpeg_stream_copy(self, source, target, duration):
        directory = os.path.dirname(os.path.abspath(target)) or "."
        tmp = os.path.join(
            directory, f".{Path(target).name}.{uuid.uuid4().hex}.part.mp4"
        )
        cmd = [
            playback_ffmpeg_path(), "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
            "-i", source, "-map", "0", "-map", "-0:d?", "-c", "copy",
            "-movflags", "+faststart", "-t", f"{duration:.3f}", tmp,
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                lines = (result.stderr or "").strip().splitlines()
                raise RuntimeError(lines[-1] if lines else "ffmpeg stream copy failed")
            os.replace(tmp, target)
        except Exception:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            raise

    def _export_video_confirmed(self, overlays_present=False, burn_in=False):
        duration = self._video_duration()
        target = self._ask_save_file(
            "Export video",
            purpose="export_video",
            initialfile=f"{Path(self.media_path).stem}_titler_overlay.mp4",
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
        all_layers = copy.deepcopy(self.layers)
        order = list(self.stack_order)
        subtitle_layers = sorted(
            copy.deepcopy(self.subtitle_cues),
            key=lambda item: float(item.get("start_time", 0) or 0),
        )
        layers = [layer for layer in all_layers if not layer.get("subtitle")]
        layer_ids = {layer.get("id") for layer in layers}
        order = [
            token
            for token in order
            if token in {"badge", "bar"} or token in layer_ids
        ]
        subtitle_style = copy.deepcopy(self.subtitle_style)
        burn_in = bool(burn_in and subtitle_layers)
        fmt = self.current_fmt
        try:
            fps = float(self.video_info.get("fps") or 30.0) or 30.0
        except (TypeError, ValueError):
            fps = 30.0
        self._video_export_busy = True
        self._update_export_button()
        self._set_status(f"Exporting video {Path(target).name}…", "normal")

        def work():
            tmpdir = tempfile.mkdtemp(prefix="titlegui-overlay.")
            try:
                canvas_w, canvas_h = CANVAS[fmt]
                clean_state = video_overlay_quick_state(state)
                badge_visual = bool(
                    state.get("badge_enabled", True)
                    and clean_state.get("badge_text", "").strip()
                )
                bar_visual = bool(
                    state.get("bar_enabled", True)
                    and (
                        clean_state.get("title_text", "").strip()
                        or clean_state.get("subtitle_text", "").strip()
                    )
                )
                has_visual = bool(layers) or badge_visual or bar_visual
                stream_copy = (
                    not has_visual
                    and not (burn_in and subtitle_layers)
                    and (canvas_w, canvas_h) == tuple(self.media_natural)
                )
                if stream_copy:
                    self._run_ffmpeg_stream_copy(source, target, duration)
                    self.ui_queue.put(("video_export", job_id, target, None))
                    return
                overlays = self._prepare_video_overlays(
                    state, layers, order, fmt, duration, tmpdir, fps
                )
                subtitle_ass = None
                if burn_in and subtitle_layers:
                    canvas_w, canvas_h = CANVAS[fmt]
                    subtitle_ass = os.path.join(tmpdir, "subtitles.ass")
                    content = build_ass_subtitles(
                        subtitle_layers,
                        subtitle_style,
                        width=canvas_w,
                        height=canvas_h,
                        duration=duration,
                    )
                    with open(subtitle_ass, "w", encoding="utf-8") as handle:
                        handle.write(content)
                self._run_ffmpeg_video_export(
                    source,
                    target,
                    fmt,
                    duration,
                    fps,
                    overlays,
                    subtitle_ass=subtitle_ass,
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

    SUBTITLE_STYLE_KEYS = (
        "mode",
        "align",
        "x",
        "y",
        "w",
        "h",
        "font_family",
        "font_size",
        "color",
        "bold",
        "italic",
        "outline",
        "shadow",
        "shadow_color",
        "shadow_opacity",
        "shadow_blur",
        "shadow_offset_x",
        "shadow_offset_y",
        "shadow_spread",
        "bg_enabled",
        "bg_color",
        "bg_opacity",
        "bg_pad_x",
        "bg_pad_y",
        "bg_corner_radius",
        "inactive_color",
        "active_color",
    )

    def _default_subtitle_style(self, state=None):
        state = state if isinstance(state, dict) else self.state
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        font_size = max(16, int(state.get("subtitle_size", 38) or 38))
        side_pad = max(0, int(state.get("side_pad", 48) or 0))
        width = max(48, canvas_w - 2 * side_pad)
        height = max(32, int(round(font_size * 2.1)))
        y = (
            int(state.get("bar_y", 0) or 0)
            + int(state.get("title_top_pad", 0) or 0)
            + int(state.get("title_size", 0) or 0)
            + int(state.get("title_gap", 0) or 0)
        )
        y = max(0, min(max(0, canvas_h - height), y))
        align = str(state.get("align", "center") or "center").lower()
        if align not in {"left", "center", "right"}:
            align = "center"
        return {
            "mode": "line",
            "align": align,
            "x": side_pad,
            "y": y,
            "w": width,
            "h": height,
            "font_family": default_font_family(),
            "font_size": font_size,
            "color": "#FFFFFF",
            "bold": False,
            "italic": False,
            "outline": True,
            "shadow": True,
            "shadow_color": "#000000",
            "shadow_opacity": 80,
            "shadow_blur": 2,
            "shadow_offset_x": 4,
            "shadow_offset_y": 4,
            "shadow_spread": 0,
            "bg_enabled": False,
            "bg_color": "#000000",
            "bg_opacity": 70,
            "bg_pad_x": max(4, int(round(font_size * 0.35))),
            "bg_pad_y": max(3, int(round(font_size * 0.18))),
            "bg_corner_radius": max(4, int(round(font_size * 0.24))),
            "inactive_color": "#FFFFFF",
            "active_color": "#F5B041",
        }

    def _init_subtitle_style(self):
        self.subtitle_style = self._default_subtitle_style()

    def _scale_subtitle_style_dict(self, style, sx, sy, su):
        if not isinstance(style, dict):
            return
        for key, factor in (
            ("x", sx),
            ("w", sx),
            ("y", sy),
            ("h", sy),
            ("font_size", su),
            ("shadow_blur", su),
            ("shadow_spread", su),
            ("shadow_offset_x", sx),
            ("shadow_offset_y", sy),
            ("bg_pad_x", sx),
            ("bg_pad_y", sy),
            ("bg_corner_radius", su),
        ):
            if key in style:
                try:
                    style[key] = int(round(float(style[key]) * factor))
                except (TypeError, ValueError):
                    pass

    def _scale_subtitle_style_to_canvas(self, sx, sy, su):
        self._scale_subtitle_style_dict(self.subtitle_style, sx, sy, su)

    def _style_value_for_layer_key(self, key, value):
        if key == "inactive_color":
            return "karaoke_inactive_color", normalize_hex_color(value, "#FFFFFF")
        if key == "active_color":
            return "karaoke_active_color", normalize_hex_color(value, "#F5B041")
        if key in {"color", "shadow_color", "bg_color"}:
            default = {
                "color": "#FFFFFF",
                "shadow_color": "#000000",
                "bg_color": "#000000",
            }[key]
            return key, normalize_hex_color(value, default)
        if key == "mode":
            mode = str(value or "line")
            return "subtitle_mode", mode if mode in {"line", "phrase", "word"} else "line"
        if key == "align":
            align = str(value or "center").lower()
            return "align", align if align in {"left", "center", "right"} else "center"
        if key in {"x", "y", "w", "h"}:
            return key, int(round(_clamp_float(value, 0, 20000, 0)))
        if key == "font_size":
            return key, int(round(_clamp_float(value, 8, 2000, 42)))
        if key in {"shadow_opacity", "bg_opacity"}:
            return key, int(round(_clamp_float(value, 0, 100, 70)))
        if key in {"shadow_blur", "shadow_spread"}:
            return key, int(round(_clamp_float(value, 0, 80, 2)))
        if key in {"bg_pad_x", "bg_pad_y", "bg_corner_radius"}:
            return key, int(round(_clamp_float(value, 0, 500, 8)))
        if key == "shadow_offset_x":
            return key, int(round(_clamp_float(value, -1000, 1000, 4)))
        if key == "shadow_offset_y":
            return key, int(round(_clamp_float(value, -1000, 1000, 4)))
        if key in {"bold", "italic", "outline", "shadow", "bg_enabled"}:
            return key, bool(value)
        if key == "font_family":
            text = str(value or "").strip()
            return key, text or default_font_family()
        return key, value

    def _apply_style_to_subtitle_layer(
        self, layer, style, keys=None, mark_override=False
    ):
        overrides = list(layer.get("subtitle_overrides", []) or [])
        override_set = set(overrides)
        if keys is None:
            keys = list(self.SUBTITLE_STYLE_KEYS)
        for key in keys:
            if key not in style:
                continue
            if key in override_set and not mark_override:
                continue
            target, value = self._style_value_for_layer_key(key, style[key])
            layer[target] = value
            if mark_override:
                if key not in override_set:
                    override_set.add(key)
        if keys is None or "mode" in keys:
            mode = str(style.get("mode", "line") or "line")
            layer["subtitle_mode"] = mode if mode in {"line", "phrase", "word"} else "line"
        layer["subtitle_overrides"] = sorted(override_set)

    def _subtitle_layers(self):
        return getattr(self, "subtitle_cues", [])

    def _subtitle_layer_count(self):
        return len(self._subtitle_layers())

    def _sorted_subtitle_layers(self):
        return sorted(
            self._subtitle_layers(),
            key=lambda layer: (
                float(layer.get("start_time", 0) or 0),
                float(layer.get("end_time", 0) or 0),
            ),
        )

    def _refresh_after_subtitle_change(self):
        self._sync_vars_from_state()
        self._sync_layer_ui()
        self._request_preview()
        self._schedule_timeline()
        self._update_transport_state()
        self._load_subtitle_panel_vars()
        self._refresh_subtitle_editor()

    def _mark_legacy_subtitle_layers(self, layers):
        canvas_w, canvas_h = CANVAS[self.current_fmt]
        timed_text = [
            layer
            for layer in layers
            if layer.get("kind") != "image"
            and not layer.get("full_video", True)
            and not layer.get("subtitle")
        ]
        if len(timed_text) < 2:
            return
        candidates = []
        for layer in timed_text:
            try:
                center_y = float(layer.get("y", 0)) + float(layer.get("h", 0)) / 2.0
                font_size = float(layer.get("font_size", 0))
            except (TypeError, ValueError):
                continue
            if center_y < canvas_h * 0.55:
                continue
            if font_size > canvas_h * 0.18:
                continue
            candidates.append(layer)
        if len(candidates) < 2:
            return
        if len(candidates) < max(2, int(math.ceil(len(timed_text) * 0.6))):
            return
        for layer in candidates:
            text = _clean_layer_text(layer.get("text", ""))
            layer["subtitle"] = True
            layer.setdefault("subtitle_source", "legacy-template")
            layer.setdefault("subtitle_mode", "line")
            layer.setdefault("recognized_text", text)
            layer.setdefault("corrected_text", text)
            layer.setdefault("words", [])
            layer.setdefault("discrepancies", [])
            layer.setdefault("subtitle_overrides", [])
            layer.setdefault("karaoke_inactive_color", "#FFFFFF")
            layer.setdefault("karaoke_active_color", "#F5B041")
        sample = candidates[0]
        derived = {
            "mode": "line",
            "align": sample.get("align", "center"),
            "x": sample.get("x", self.subtitle_style.get("x", 0)),
            "y": sample.get("y", self.subtitle_style.get("y", 0)),
            "w": sample.get("w", self.subtitle_style.get("w", canvas_w)),
            "h": sample.get("h", self.subtitle_style.get("h", 0)),
            "font_family": sample.get("font_family", default_font_family()),
            "font_size": sample.get("font_size", self.subtitle_style.get("font_size", 42)),
            "color": sample.get("color", "#FFFFFF"),
            "bold": bool(sample.get("bold", False)),
            "italic": bool(sample.get("italic", False)),
            "outline": bool(sample.get("outline", True)),
            "shadow": bool(sample.get("shadow", True)),
            "shadow_color": sample.get("shadow_color", "#000000"),
            "shadow_opacity": sample.get("shadow_opacity", 80),
            "shadow_blur": sample.get("shadow_blur", 2),
            "shadow_offset_x": sample.get("shadow_offset_x", 4),
            "shadow_offset_y": sample.get("shadow_offset_y", 4),
            "shadow_spread": sample.get("shadow_spread", 0),
            "bg_enabled": bool(sample.get("bg_enabled", False)),
            "bg_color": sample.get("bg_color", "#000000"),
            "bg_opacity": sample.get("bg_opacity", 70),
            "bg_pad_x": sample.get("bg_pad_x", self.subtitle_style.get("bg_pad_x", 12)),
            "bg_pad_y": sample.get("bg_pad_y", self.subtitle_style.get("bg_pad_y", 6)),
            "bg_corner_radius": sample.get(
                "bg_corner_radius", self.subtitle_style.get("bg_corner_radius", 10)
            ),
            "inactive_color": sample.get("karaoke_inactive_color", "#FFFFFF"),
            "active_color": sample.get("karaoke_active_color", "#F5B041"),
        }
        for key in self.SUBTITLE_STYLE_KEYS:
            if key in derived:
                _target, value = self._style_value_for_layer_key(key, derived[key])
                self.subtitle_style[key] = value

    def apply_subtitle_track_style(self, updates=None, record_history=True):
        if isinstance(updates, dict):
            for key in self.SUBTITLE_STYLE_KEYS:
                if key in updates:
                    _target, value = self._style_value_for_layer_key(key, updates[key])
                    self.subtitle_style[key] = value
        layers = self._subtitle_layers()
        if layers and record_history:
            self._record_history()
        for layer in layers:
            self._apply_style_to_subtitle_layer(layer, self.subtitle_style)
        self._refresh_after_subtitle_change()
        return self.subtitle_style

    def apply_subtitle_cue_override(self, layer_id, updates, record_history=True):
        layer = self._find_layer(layer_id)
        if layer is None or not layer.get("subtitle"):
            return None
        if not isinstance(updates, dict):
            return layer
        if record_history:
            self._record_history()
        style = dict(self.subtitle_style)
        keys = [key for key in self.SUBTITLE_STYLE_KEYS if key in updates]
        for key in keys:
            style[key] = updates[key]
        self._apply_style_to_subtitle_layer(
            layer, style, keys=keys, mark_override=True
        )
        self._refresh_after_subtitle_change()
        return layer

    def clear_subtitle_cue_override(self, layer_id, record_history=True):
        layer = self._find_layer(layer_id)
        if layer is None or not layer.get("subtitle"):
            return None
        if record_history:
            self._record_history()
        layer["subtitle_overrides"] = []
        self._apply_style_to_subtitle_layer(layer, self.subtitle_style)
        self._refresh_after_subtitle_change()
        return layer

    def _subtitle_layer_from_cue(
        self, text, start, end, source_label="", words=None
    ):
        style = self.subtitle_style
        layer = dict(TEXT_LAYER_DEFAULTS)
        layer.update(
            {
                "kind": "text",
                "id": f"txt-{uuid.uuid4().hex[:10]}",
                "text": text,
                "curve": 0,
                "curve_radius": 360,
                "start_time": round(max(0.0, float(start)), 3),
                "end_time": round(max(float(start) + 0.1, float(end)), 3),
                "full_video": False,
                "fade_in": 0.0,
                "fade_out": 0.0,
                "subtitle": True,
                "subtitle_source": source_label,
                "recognized_text": text,
                "corrected_text": text,
                "words": copy.deepcopy(words) if isinstance(words, list) else [],
                "discrepancies": [],
                "subtitle_overrides": [],
            }
        )
        self._apply_style_to_subtitle_layer(layer, style)
        return layer

    def _add_subtitle_cues(
        self,
        cues,
        source_label,
        replace_subtitles=True,
        lyrics="",
        apply_alignment=False,
    ):
        valid = []
        for cue in cues:
            text = _clean_layer_text(cue.get("text", "")).strip()
            start = float(cue.get("start", 0) or 0)
            end = float(cue.get("end", 0) or 0)
            if not text or end <= start:
                continue
            item = dict(cue)
            item["text"] = text
            item["start"] = max(0.0, start)
            item["end"] = max(start + 0.1, end)
            valid.append(item)
        if not valid:
            self._set_status("No subtitle cues found", "normal")
            return 0
        alignment_info = None
        if lyrics and str(lyrics).strip():
            alignment_info = align_subtitle_cues(
                valid, lyrics, apply_alignment=apply_alignment
            )
            valid = alignment_info["cues"]
            self.last_subtitle_discrepancies = alignment_info["discrepancies"]
        else:
            for cue in valid:
                original = _clean_layer_text(cue.get("text", ""))
                cue["recognized_text"] = original
                cue["corrected_text"] = cue.get("corrected_text") or original
                cue["text"] = cue["corrected_text"]
                cue["discrepancies"] = []
            self.last_subtitle_discrepancies = []
        self._record_history()
        removed = len(self._subtitle_layers()) if replace_subtitles else 0
        added = []
        for cue in valid:
            text = _clean_layer_text(
                cue.get("corrected_text") or cue.get("text", "")
            ).strip()
            layer = self._subtitle_layer_from_cue(
                text,
                cue.get("start", 0),
                cue.get("end", 0),
                source_label=source_label,
                words=cue.get("words"),
            )
            layer["recognized_text"] = _clean_layer_text(
                cue.get("recognized_text") or cue.get("text", "")
            )
            layer["corrected_text"] = text
            layer["discrepancies"] = list(cue.get("discrepancies", []) or [])
            added.append(layer)
        if replace_subtitles:
            self.subtitle_cues = added
        else:
            self.subtitle_cues.extend(added)
        self._refresh_after_subtitle_change()
        flag_count = len(self.last_subtitle_discrepancies)
        suffix = f" · {flag_count} lyric discrepancy(ies) flagged" if flag_count else ""
        if removed:
            self._set_status(
                f"Replaced subtitle track with {len(added)} cues from {source_label}{suffix}",
                "ok",
            )
        else:
            self._set_status(
                f"Added {len(added)} timed subtitle layers from {source_label}{suffix}",
                "ok",
            )
        return len(added)

    def _subtitle_editor_sync(self):
        self._refresh_subtitle_editor()

    def _refresh_subtitle_editor(self):
        window = getattr(self, "subtitle_editor_window", None)
        if window is not None:
            try:
                if window.winfo_exists():
                    self._fill_subtitle_editor_table()
            except tk.TclError:
                pass

    def _fill_subtitle_editor_table(self):
        if getattr(self, "subtitle_editor_tree", None) is None:
            return
        tree = self.subtitle_editor_tree
        self.subtitle_editor_filling = True
        try:
            if getattr(self, "subtitle_editor_empty_var", None) is not None:
                self.subtitle_editor_empty_var.set(
                    ""
                    if self._subtitle_layers()
                    else "No subtitle cues yet — Generate Subtitles…, Import Subtitles…, or Add Subtitle to start."
                )
            tree.tag_configure(
                "flagged",
                background="#3a2323",
                foreground="#FDE68A",
            )
            selected = tree.selection()
            selected_id = selected[0] if selected else self.subtitle_editor_selected
            tree.delete(*tree.get_children())
            layers = self._sorted_subtitle_layers()
            for layer in layers:
                start, end = self._layer_time_range(layer)
                words = layer.get("words") or []
                words_text = (
                    f"{words[0]['text']}…{words[-1]['text']}"
                    if isinstance(words, list) and words
                    else "None"
                )
                flags = layer.get("discrepancies") or []
                tree.insert(
                    "",
                    "end",
                    iid=layer["id"],
                    tags=("flagged",) if flags else (),
                    values=(
                        f"{start:.3f}",
                        f"{end:.3f}",
                        _clean_layer_text(layer.get("recognized_text") or layer.get("text", "")),
                        _clean_layer_text(layer.get("corrected_text") or layer.get("text", "")),
                        words_text,
                        "; ".join(flags),
                    ),
                )
            if selected_id and tree.exists(selected_id):
                tree.selection_set(selected_id)
                tree.focus(selected_id)
            self.subtitle_editor_selected = selected_id
            if self.subtitle_editor_track_message_var is not None:
                flags = sum(
                    1 for layer in layers for _flag in (layer.get("discrepancies") or [])
                )
                self.subtitle_editor_track_message_var.set(
                    f"{len(layers)} cues · mode: {SUBTITLE_LABEL_BY_MODE.get(self.subtitle_style.get('mode', 'line'), 'Line-by-line')}"
                    + (f" · {flags} flagged discrepancy(ies)" if flags else "")
                )
        except tk.TclError:
            pass
        finally:
            self.subtitle_editor_filling = False

    def _workspace_add_editor(self):
        if self.workspace_paned is None or self.right_editor_pane is None:
            return
        if not self._workspace_has(self.right_editor_pane):
            self.workspace_paned.add(self.right_editor_pane, weight=2)

    def open_subtitle_editor(self):
        if (
            self.subtitle_editor_window is not None
            and self.subtitle_editor_window.winfo_exists()
        ):
            self._workspace_add_editor()
            if self.subtitle_editor_tree is not None:
                self.subtitle_editor_tree.focus_set()
            return
        self._workspace_add_editor()
        window = self.right_editor_pane
        for child in list(window.winfo_children()):
            try:
                child.destroy()
            except tk.TclError:
                pass
        self.subtitle_editor_window = window
        editor_canvas = tk.Canvas(window, bg=PANEL, highlightthickness=0, bd=0)
        editor_canvas.grid(row=0, column=0, sticky="nsew")
        editor_scroll = ttk.Scrollbar(
            window,
            orient="vertical",
            command=editor_canvas.yview,
            style="Vertical.TScrollbar",
        )
        editor_scroll.grid(row=0, column=1, sticky="ns")
        editor_canvas.configure(yscrollcommand=editor_scroll.set)
        outer = ttk.Frame(editor_canvas, style="Panel.TFrame", padding=10)
        outer_window = editor_canvas.create_window((0, 0), window=outer, anchor="nw")
        outer.bind(
            "<Configure>",
            lambda _e: editor_canvas.configure(scrollregion=editor_canvas.bbox("all")),
        )
        editor_canvas.bind(
            "<Configure>",
            lambda e: editor_canvas.itemconfigure(outer_window, width=e.width),
        )
        self._subtitle_editor_canvas = editor_canvas
        self.subtitle_editor_filling = False
        header = ttk.Frame(outer, style="Panel.TFrame")
        header.pack(fill="x", pady=(0, 6))
        ttk.Label(
            header, text="SUBTITLE EDITOR", style="SectionLight.TLabel"
        ).pack(side="left")
        self.subtitle_editor_track_message_var = tk.StringVar(value="")
        ttk.Label(
            header,
            textvariable=self.subtitle_editor_track_message_var,
            style="Hint.TLabel",
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            header, text="Close Editor", style="Small.TButton", command=self._close_subtitle_editor
        ).pack(side="right")
        ttk.Button(
            header,
            text="Export Subtitles…",
            style="Small.TButton",
            command=self.export_subtitles_dialog,
        ).pack(side="right", padx=(0, 5))
        action_row = ttk.Frame(outer, style="Panel.TFrame")
        action_row.pack(fill="x", pady=(0, 6))
        ttk.Button(
            action_row,
            text="Generate Subtitles…",
            style="Small.TButton",
            command=self.auto_subtitles_dialog,
        ).pack(side="left", fill="x", expand=True)
        ttk.Button(
            action_row,
            text="Import Subtitles…",
            style="Small.TButton",
            command=self.import_srt_dialog,
        ).pack(side="left", fill="x", expand=True, padx=(5, 0))
        ttk.Button(
            action_row,
            text="Add Subtitle",
            style="Small.TButton",
            command=self._add_subtitle_action,
        ).pack(side="left", fill="x", expand=True, padx=(5, 0))
        self.subtitle_editor_empty_var = tk.StringVar(
            value="No subtitle cues yet — Generate Subtitles…, Import Subtitles…, or Add Subtitle to start."
            if not self._subtitle_layers()
            else ""
        )
        ttk.Label(
            outer,
            textvariable=self.subtitle_editor_empty_var,
            style="Hint.TLabel",
            wraplength=500,
            justify="left",
        ).pack(anchor="w", pady=(0, 4))

        tree_wrap = ttk.Frame(outer, style="Panel.TFrame")
        tree_wrap.pack(fill="both", expand=True, pady=(0, 8))
        columns = ("start", "end", "recognized", "corrected", "words", "flags")
        tree = ttk.Treeview(
            tree_wrap,
            columns=columns,
            show="headings",
            height=10,
            selectmode="browse",
            style="Dark.Treeview",
        )
        headings = {
            "start": "Start",
            "end": "End",
            "recognized": "Recognised text",
            "corrected": "Corrected text",
            "words": "Word timing",
            "flags": "Lyric discrepancy flags",
        }
        widths = {
            "start": 68,
            "end": 68,
            "recognized": 150,
            "corrected": 170,
            "words": 90,
            "flags": 150,
        }
        for column in columns:
            tree.heading(column, text=headings[column])
            tree.column(column, width=widths[column], anchor="w", stretch=True)
        yscroll = ttk.Scrollbar(
            tree_wrap,
            orient="vertical",
            command=tree.yview,
            style="Vertical.TScrollbar",
        )
        xscroll = ttk.Scrollbar(
            tree_wrap,
            orient="horizontal",
            command=tree.xview,
            style="Horizontal.TScrollbar",
        )
        tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        tree_wrap.grid_rowconfigure(0, weight=1)
        tree_wrap.grid_columnconfigure(0, weight=1)
        tree.bind("<<TreeviewSelect>>", self._on_subtitle_editor_select)
        self.subtitle_editor_tree = tree
        self.subtitle_editor_selected = None

        style_frame = ttk.LabelFrame(
            outer,
            text="Track style and cue overrides",
            padding=8,
            style="Dark.TLabelframe",
        )
        style_frame.pack(fill="x", pady=(0, 8))
        style_vars = {}
        self.subtitle_editor_vars = style_vars

        def add_entry(parent, key, label, width=8, default=""):
            ttk.Label(parent, text=label, style="PanelMuted.TLabel").pack(
                side="left", padx=(0, 3)
            )
            var = tk.StringVar(value=str(default))
            entry = ttk.Entry(
                parent, textvariable=var, style="Dark.TEntry", width=width
            )
            entry.pack(side="left", padx=(0, 10))
            style_vars[key] = var
            return entry

        row1 = ttk.Frame(style_frame, style="Panel.TFrame")
        row1.pack(fill="x", pady=3)
        ttk.Label(row1, text="Mode", style="PanelMuted.TLabel").pack(side="left", padx=(0, 3))
        mode_default = self.subtitle_style.get("mode", "line")
        mode_var = tk.StringVar(
            value=SUBTITLE_LABEL_BY_MODE.get(mode_default, "Line-by-line")
        )
        mode_combo = ttk.Combobox(
            row1,
            textvariable=mode_var,
            values=[label for label, _mode in SUBTITLE_MODE_OPTIONS],
            state="readonly",
            style="Dark.TCombobox",
            width=23,
        )
        mode_combo.pack(side="left", padx=(0, 10))
        style_vars["mode"] = mode_var
        self.subtitle_editor_mode_var = mode_var
        ttk.Label(row1, text="Align", style="PanelMuted.TLabel").pack(side="left", padx=(0, 3))
        align_default = str(self.subtitle_style.get("align", "center")).capitalize()
        align_var = tk.StringVar(value=align_default)
        align_combo = ttk.Combobox(
            row1,
            textvariable=align_var,
            values=["Left", "Center", "Right"],
            state="readonly",
            style="Dark.TCombobox",
            width=9,
        )
        align_combo.pack(side="left", padx=(0, 10))
        style_vars["align"] = align_var
        self.subtitle_editor_align_var = align_var
        row_geom = ttk.Frame(style_frame, style="Panel.TFrame")
        row_geom.pack(fill="x", pady=3)
        add_entry(row_geom, "font_family", "Font", width=12, default=self.subtitle_style.get("font_family", default_font_family()))
        add_entry(row_geom, "font_size", "Size", width=5, default=self.subtitle_style.get("font_size", 42))
        add_entry(row_geom, "x", "X", width=5, default=self.subtitle_style.get("x", 0))
        add_entry(row_geom, "y", "Y", width=5, default=self.subtitle_style.get("y", 0))
        add_entry(row_geom, "w", "W", width=5, default=self.subtitle_style.get("w", 1000))

        row2 = ttk.Frame(style_frame, style="Panel.TFrame")
        row2.pack(fill="x", pady=3)
        add_entry(row2, "color", "Text colour", width=9, default=self.subtitle_style.get("color", "#FFFFFF"))
        add_entry(row2, "active_color", "Active word", width=9, default=self.subtitle_style.get("active_color", "#F5B041"))
        add_entry(row2, "inactive_color", "Inactive", width=8, default=self.subtitle_style.get("inactive_color", "#FFFFFF"))
        ttk.Button(
            row2,
            text="Pick colour…",
            style="Small.TButton",
            command=lambda: self._pick_subtitle_editor_color("color"),
        ).pack(side="left", padx=(0, 6))

        row_bg = ttk.Frame(style_frame, style="Panel.TFrame")
        row_bg.pack(fill="x", pady=3)
        add_entry(row_bg, "bg_color", "BG colour", width=8, default=self.subtitle_style.get("bg_color", "#000000"))
        add_entry(row_bg, "bg_opacity", "BG opacity %", width=5, default=self.subtitle_style.get("bg_opacity", 70))
        row3 = ttk.Frame(style_frame, style="Panel.TFrame")
        row3.pack(fill="x", pady=3)
        add_entry(row3, "bg_pad_x", "Pad X", width=5, default=self.subtitle_style.get("bg_pad_x", 12))
        add_entry(row3, "bg_pad_y", "Pad Y", width=5, default=self.subtitle_style.get("bg_pad_y", 6))
        add_entry(row3, "bg_corner_radius", "Corner", width=5, default=self.subtitle_style.get("bg_corner_radius", 10))
        row3_checks = ttk.Frame(style_frame, style="Panel.TFrame")
        row3_checks.pack(fill="x", pady=3)
        outline_var = tk.BooleanVar(value=bool(self.subtitle_style.get("outline", True)))
        shadow_var = tk.BooleanVar(value=bool(self.subtitle_style.get("shadow", True)))
        bg_enabled_var = tk.BooleanVar(value=bool(self.subtitle_style.get("bg_enabled", False)))
        style_vars["outline"] = outline_var
        style_vars["shadow"] = shadow_var
        style_vars["bg_enabled"] = bg_enabled_var
        for label, var in (
            ("Outline", outline_var),
            ("Shadow", shadow_var),
            ("Background box", bg_enabled_var),
        ):
            tk.Checkbutton(
                row3_checks,
                text=label,
                variable=var,
                bg=PANEL,
                fg=TEXT,
                selectcolor=FIELD,
                activebackground=PANEL,
                activeforeground=TEXT,
                highlightthickness=0,
                bd=0,
                font=self.f_small,
            ).pack(side="left", padx=(0, 10))
        ttk.Button(
            row3_checks,
            text="Apply to Entire Track",
            style="Accent.TButton",
            command=self.subtitle_editor_apply_track,
        ).pack(side="left", padx=(10, 6))
        ttk.Button(
            row3_checks,
            text="Apply to Selected Cue (override)",
            style="Small.TButton",
            command=self.subtitle_editor_apply_cue,
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            row3_checks,
            text="Clear Cue Override",
            style="Small.TButton",
            command=self.subtitle_editor_clear_override,
        ).pack(side="left")

        cue_frame = ttk.LabelFrame(
            outer, text="Selected cue", padding=8, style="Dark.TLabelframe"
        )
        cue_frame.pack(fill="x", pady=(0, 8))
        cue_row = ttk.Frame(cue_frame, style="Panel.TFrame")
        cue_row.pack(fill="x", pady=(0, 4))
        cue_fields = {}

        def add_cue_entry(parent, key, label, width=10):
            ttk.Label(parent, text=label, style="PanelMuted.TLabel").pack(side="left", padx=(0, 3))
            var = tk.StringVar(value="")
            entry = ttk.Entry(parent, textvariable=var, style="Dark.TEntry", width=width)
            entry.pack(side="left", padx=(0, 10))
            cue_fields[key] = var
            return entry

        add_cue_entry(cue_row, "start", "Start", 11)
        add_cue_entry(cue_row, "end", "End", 11)
        cue_fields["start_text"] = ttk.Label(cue_row, text="", style="Hint.TLabel")
        cue_fields["start_text"].pack(side="left", padx=(0, 10))
        text_row = ttk.Frame(cue_frame, style="Panel.TFrame")
        text_row.pack(fill="x", pady=3)
        recognized_label = ttk.Frame(text_row, style="Panel.TFrame")
        recognized_label.pack(fill="x", pady=(0, 4))
        ttk.Label(recognized_label, text="Recognised text", style="PanelMuted.TLabel").pack(anchor="w")
        recognized_text = tk.Text(
            recognized_label,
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
            padx=6,
            pady=4,
        )
        recognized_text.pack(fill="x")
        cue_fields["recognized_text"] = recognized_text
        corrected_label = ttk.Frame(text_row, style="Panel.TFrame")
        corrected_label.pack(fill="x", pady=(0, 4))
        ttk.Label(corrected_label, text="Corrected text", style="PanelMuted.TLabel").pack(anchor="w")
        corrected_text = tk.Text(
            corrected_label,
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
            padx=6,
            pady=4,
        )
        corrected_text.pack(fill="x")
        cue_fields["corrected_text"] = corrected_text
        words_label = ttk.Frame(text_row, style="Panel.TFrame")
        words_label.pack(fill="x")
        ttk.Label(
            words_label,
            text="Word timing (word start end per line; optional)",
            style="PanelMuted.TLabel",
        ).pack(anchor="w")
        words_text = tk.Text(
            words_label,
            height=4,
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
            font=self.f_tiny,
            padx=6,
            pady=4,
        )
        words_text.pack(fill="x")
        cue_fields["words"] = words_text
        self.subtitle_editor_cue_fields = cue_fields

        edit_buttons = ttk.Frame(cue_frame, style="Panel.TFrame")
        edit_buttons.pack(fill="x", pady=(4, 0))
        for label, command in (
            ("Update Cue", self.subtitle_editor_update_cue),
            ("Seek to Cue", self.subtitle_editor_seek),
            ("Add Cue", self.subtitle_editor_add_cue),
            ("Delete Cue", self.subtitle_editor_delete_cue),
            ("Split at Playhead / Word", self.subtitle_editor_split_cue),
            ("Merge Next", self.subtitle_editor_merge_cue),
            ("Undo", self._subtitle_editor_undo),
            ("Redo", self._subtitle_editor_redo),
        ):
            ttk.Button(
                edit_buttons, text=label, style="Small.TButton", command=command
            ).pack(side="left", padx=(0, 4))
        self.subtitle_editor_status_var = tk.StringVar(value="")
        ttk.Label(
            outer,
            textvariable=self.subtitle_editor_status_var,
            style="Hint.TLabel",
            wraplength=1180,
            justify="left",
        ).pack(fill="x", pady=(4, 0))
        self._fill_subtitle_editor_table()
        self._populate_subtitle_editor_cue(None)
        layers = self._sorted_subtitle_layers()
        if layers:
            self.subtitle_editor_selected = layers[0]["id"]
            try:
                tree.selection_set(layers[0]["id"])
                tree.focus(layers[0]["id"])
            except tk.TclError:
                pass
            self._populate_subtitle_editor_cue(layers[0])

    def _add_subtitle_action(self):
        if self.subtitle_editor_window is None:
            self.open_subtitle_editor()
        self.subtitle_editor_add_cue()

    def _restore_after_editor_close(self):
        self.drag_mode = None
        self.drag_layer_id = None
        if self._layer_detail_wrap is not None:
            self._refresh_layer_inspector()
        self._load_transition_vars()
        self._update_dynamic_sections()
        if self.mode == "video":
            self._set_transition_controls_state(
                self._transition_target_token() is not None
            )
        else:
            self._set_transition_controls_state(False)
        self._refresh_preview()
        try:
            self.preview_canvas.focus_set()
        except tk.TclError:
            pass

    def _close_subtitle_editor(self):
        window = self.subtitle_editor_window
        self.subtitle_editor_window = None
        self.subtitle_editor_tree = None
        self.subtitle_editor_selected = None
        self.subtitle_editor_vars = {}
        self.subtitle_editor_cue_fields = {}
        self._subtitle_editor_canvas = None
        if self.right_editor_pane is not None:
            if self._workspace_has(self.right_editor_pane):
                self.workspace_paned.forget(self.right_editor_pane)
        if window is not None:
            for child in list(window.winfo_children()):
                try:
                    child.destroy()
                except tk.TclError:
                    pass
        self._restore_after_editor_close()
        return "break"

    def _pick_subtitle_editor_color(self, key):
        vars_map = getattr(self, "subtitle_editor_vars", {}) or {}
        var = vars_map.get(key)
        if var is None:
            return
        chosen = colorchooser.askcolor(
            color=normalize_hex_color(var.get(), "#FFFFFF"),
            parent=self.subtitle_editor_window or self.root,
            title="Choose subtitle colour",
        )
        if chosen and chosen[1]:
            var.set(str(chosen[1]).upper())

    def _populate_subtitle_editor_cue(self, layer):
        fields = getattr(self, "subtitle_editor_cue_fields", {}) or {}
        if not fields:
            return
        if layer is None:
            for key in ("start", "end"):
                fields[key].set("")
            for key in ("recognized_text", "corrected_text", "words"):
                widget = fields[key]
                widget.delete("1.0", "end")
            fields["start_text"].configure(text="")
            return
        start, end = self._layer_time_range(layer)
        fields["start"].set(f"{start:.3f}")
        fields["end"].set(f"{end:.3f}")
        duration = self._video_duration()
        if duration > 0:
            current_frame = int(round((self.playback_time if hasattr(self, "playback_time") else 0.0) * float(self.video_info.get("fps") or 30)))
            fields["start_text"].configure(text=f"Current frame {current_frame + 1}")
        else:
            fields["start_text"].configure(text="")
        fields["recognized_text"].delete("1.0", "end")
        fields["recognized_text"].insert(
            "1.0",
            _clean_layer_text(layer.get("recognized_text") or layer.get("text", "")),
        )
        fields["corrected_text"].delete("1.0", "end")
        fields["corrected_text"].insert(
            "1.0",
            _clean_layer_text(layer.get("corrected_text") or layer.get("text", "")),
        )
        words = layer.get("words") or []
        formatted = []
        if isinstance(words, list):
            for word in words:
                if not isinstance(word, dict):
                    continue
                formatted.append(
                    f"{word.get('text', '')} {float(word.get('start', 0)):.3f} {float(word.get('end', 0)):.3f}"
                )
        fields["words"].delete("1.0", "end")
        fields["words"].insert("1.0", "\n".join(formatted))

    def _on_subtitle_editor_select(self, _event=None):
        if getattr(self, "subtitle_editor_filling", False):
            return
        tree = self.subtitle_editor_tree
        if tree is None:
            return
        selection = tree.selection()
        if not selection:
            return
        layer_id = selection[0]
        self.subtitle_editor_selected = layer_id
        layer = self._find_layer(layer_id)
        self._populate_subtitle_editor_cue(layer)
        if layer is not None and self.media_kind == "video":
            start, _end = self._layer_time_range(layer)
            self.seek_to_time(start)
        if self.subtitle_editor_status_var is not None:
            self.subtitle_editor_status_var.set(
                "Selected cue — seeked to its start time" if layer else "Cue not found"
            )

    def _subtitle_editor_style_updates(self):
        vars_map = getattr(self, "subtitle_editor_vars", {}) or {}
        if not vars_map:
            return {}
        updates = {}
        try:
            mode = SUBTITLE_MODE_BY_LABEL.get(vars_map["mode"].get(), "line")
            updates["mode"] = mode
            align = str(vars_map["align"].get() or "center").lower()
            updates["align"] = align if align in {"left", "center", "right"} else "center"
            updates["font_family"] = str(vars_map["font_family"].get() or default_font_family())
            updates["font_size"] = int(round(float(vars_map["font_size"].get())))
            updates["x"] = int(round(float(vars_map["x"].get())))
            updates["y"] = int(round(float(vars_map["y"].get())))
            updates["w"] = int(round(float(vars_map["w"].get())))
            updates["color"] = normalize_hex_color(vars_map["color"].get(), "#FFFFFF")
            updates["active_color"] = normalize_hex_color(
                vars_map["active_color"].get(), "#F5B041"
            )
            updates["inactive_color"] = normalize_hex_color(
                vars_map["inactive_color"].get(), "#FFFFFF"
            )
            updates["bg_color"] = normalize_hex_color(
                vars_map["bg_color"].get(), "#000000"
            )
            updates["outline"] = bool(vars_map["outline"].get())
            updates["shadow"] = bool(vars_map["shadow"].get())
            updates["bg_enabled"] = bool(vars_map["bg_enabled"].get())
            if "bg_opacity" in vars_map:
                updates["bg_opacity"] = int(round(float(vars_map["bg_opacity"].get())))
            if "bg_pad_x" in vars_map:
                updates["bg_pad_x"] = int(round(float(vars_map["bg_pad_x"].get())))
            if "bg_pad_y" in vars_map:
                updates["bg_pad_y"] = int(round(float(vars_map["bg_pad_y"].get())))
            if "bg_corner_radius" in vars_map:
                updates["bg_corner_radius"] = int(
                    round(float(vars_map["bg_corner_radius"].get()))
                )
        except (KeyError, TypeError, ValueError):
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set("Enter valid numeric/style values.")
            return None
        return updates

    def subtitle_editor_apply_track(self):
        updates = self._subtitle_editor_style_updates()
        if updates is None:
            return
        self.apply_subtitle_track_style(updates)
        if self.subtitle_editor_status_var is not None:
            self.subtitle_editor_status_var.set(
                f"Applied style to {len(self._subtitle_layers())} subtitle cues."
            )

    def subtitle_editor_apply_cue(self):
        layer_id = getattr(self, "subtitle_editor_selected", None)
        if not layer_id:
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set("Select a cue first.")
            return
        updates = self._subtitle_editor_style_updates()
        if updates is None:
            return
        self.apply_subtitle_cue_override(layer_id, updates)
        if self.subtitle_editor_status_var is not None:
            self.subtitle_editor_status_var.set(
                "Applied cue override; other cues keep the track style."
            )

    def subtitle_editor_clear_override(self):
        layer_id = getattr(self, "subtitle_editor_selected", None)
        if not layer_id:
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set("Select a cue first.")
            return
        self.clear_subtitle_cue_override(layer_id)
        if self.subtitle_editor_status_var is not None:
            self.subtitle_editor_status_var.set("Cleared cue override.")

    def _parse_subtitle_word_lines(self, text):
        words = []
        for raw in str(text or "").splitlines():
            line = raw.strip()
            if not line:
                continue
            parts = line.rsplit(None, 2)
            if len(parts) != 3:
                raise ValueError(f"Invalid word timing line: {line}")
            word_text = parts[0].strip()
            start = parse_timestamp_text(parts[1], -1.0)
            end = parse_timestamp_text(parts[2], -1.0)
            if not word_text or start < 0 or end <= start:
                raise ValueError(f"Invalid word timing line: {line}")
            words.append({"text": word_text, "start": round(start, 4), "end": round(end, 4)})
        return words

    def subtitle_editor_update_cue(self):
        layer_id = getattr(self, "subtitle_editor_selected", None)
        layer = self._find_layer(layer_id) if layer_id else None
        fields = getattr(self, "subtitle_editor_cue_fields", {}) or {}
        if layer is None or not fields:
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set("Select a cue to update.")
            return
        try:
            start = parse_timestamp_text(fields["start"].get(), float(layer.get("start_time", 0)))
            end = parse_timestamp_text(fields["end"].get(), float(layer.get("end_time", start + 0.1)))
            words = self._parse_subtitle_word_lines(
                fields["words"].get("1.0", "end-1c")
            )
        except ValueError as exc:
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set(str(exc))
            return
        duration = self._video_duration()
        start = max(0.0, start)
        end = max(start + 0.01, end)
        if duration > 0:
            start = min(duration, start)
            end = min(duration, max(start + 0.01, end))
        recognized = fields["recognized_text"].get("1.0", "end-1c").strip()
        corrected = fields["corrected_text"].get("1.0", "end-1c").strip()
        if not recognized and not corrected:
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set("A cue needs recognised or corrected text.")
            return
        self._record_history()
        layer["full_video"] = False
        layer["start_time"] = round(start, 3)
        layer["end_time"] = round(end, 3)
        layer["recognized_text"] = recognized
        layer["corrected_text"] = corrected or recognized
        layer["text"] = corrected or recognized
        layer["words"] = words
        if self.subtitle_editor_status_var is not None:
            self.subtitle_editor_status_var.set(
                "Updated cue text/timing; timestamps were preserved where unchanged."
            )
        self._refresh_after_subtitle_change()
        self._populate_subtitle_editor_cue(layer)

    def subtitle_editor_seek(self):
        layer_id = getattr(self, "subtitle_editor_selected", None)
        layer = self._find_layer(layer_id) if layer_id else None
        if layer is None:
            return
        start, _end = self._layer_time_range(layer)
        self.seek_to_time(start)

    def subtitle_editor_add_cue(self):
        duration = self._video_duration()
        start = float(getattr(self, "playback_time", 0.0) or 0.0) if duration > 0 else 0.0
        end = start + 2.0
        if duration > 0:
            if start >= duration - 0.05:
                start = max(0.0, duration - 2.0)
            end = min(duration, max(start + 0.5, end))
        self._record_history()
        layer = self._subtitle_layer_from_cue("New cue", start, end, source_label="manual")
        self.subtitle_cues.append(layer)
        self._refresh_after_subtitle_change()
        self.subtitle_editor_selected = layer["id"]
        self._refresh_subtitle_editor()
        if self.subtitle_editor_tree is not None:
            try:
                self.subtitle_editor_tree.selection_set(layer["id"])
            except tk.TclError:
                pass
        self._populate_subtitle_editor_cue(layer)
        if self.subtitle_editor_status_var is not None:
            self.subtitle_editor_status_var.set("Added a new cue; edit its text and timing.")

    def subtitle_editor_delete_cue(self):
        layer_id = getattr(self, "subtitle_editor_selected", None)
        layer = self._find_layer(layer_id) if layer_id else None
        if layer is None:
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set("Select a cue to delete.")
            return
        self._record_history()
        self.subtitle_cues = [
            item for item in self.subtitle_cues if item.get("id") != layer_id
        ]
        self.subtitle_editor_selected = None
        self._refresh_after_subtitle_change()
        remaining = self._sorted_subtitle_layers()
        if remaining:
            self.subtitle_editor_selected = remaining[0]["id"]
            if self.subtitle_editor_tree is not None:
                try:
                    self.subtitle_editor_tree.selection_set(remaining[0]["id"])
                except tk.TclError:
                    pass
            self._populate_subtitle_editor_cue(remaining[0])
        else:
            self._populate_subtitle_editor_cue(None)
        if self.subtitle_editor_status_var is not None:
            self.subtitle_editor_status_var.set("Deleted cue; undo restores it.")

    def subtitle_editor_split_cue(self):
        layer_id = getattr(self, "subtitle_editor_selected", None)
        layer = self._find_layer(layer_id) if layer_id else None
        if layer is None:
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set("Select a cue to split.")
            return
        start, end = self._layer_time_range(layer)
        if end - start < 0.05:
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set("Cue is too short to split.")
            return
        raw_words = layer.get("words") or []
        words = []
        if isinstance(raw_words, list):
            for index, word in enumerate(raw_words):
                if not isinstance(word, dict):
                    continue
                try:
                    ws = float(word.get("start", 0) or 0)
                    we = float(word.get("end", 0) or 0)
                except (TypeError, ValueError):
                    continue
                wt = str(word.get("text", "")).strip()
                if wt and we > ws and end - 1e-4 >= ws >= start - 1e-4:
                    words.append(dict(word, text=wt, start=ws, end=we, _index=index))
        words.sort(key=lambda item: (item["start"], item["end"]))
        split_at = None
        left_words = []
        right_words = []
        if len(words) >= 2:
            boundaries = [
                (index, float(word["start"]))
                for index, word in enumerate(words)
                if index > 0 and start + 0.02 < float(word["start"]) < end - 0.02
            ]
            if not boundaries:
                boundaries = [(max(1, len(words) // 2), float(words[max(1, len(words) // 2)]["start"]))]
            playhead = float(getattr(self, "playback_time", start) or start)
            if start + 0.02 < playhead < end - 0.02:
                split_index, split_at = min(
                    boundaries, key=lambda item: abs(item[1] - playhead)
                )
            else:
                split_index = boundaries[len(boundaries) // 2][0]
                split_at = boundaries[len(boundaries) // 2][1]
            split_index = max(1, min(len(words) - 1, split_index))
            split_at = float(words[split_index]["start"])
            left_words = [
                {k: v for k, v in word.items() if k != "_index"}
                for word in words[:split_index]
            ]
            right_words = [
                {k: v for k, v in word.items() if k != "_index"}
                for word in words[split_index:]
            ]
            left_text = " ".join(word["text"] for word in left_words)
            right_text = " ".join(word["text"] for word in right_words)
        else:
            playhead = float(getattr(self, "playback_time", start) or start)
            if start + 0.02 < playhead < end - 0.02:
                split_at = playhead
            else:
                split_at = (start + end) / 2.0
            split_at = max(start + 0.02, min(end - 0.02, split_at))
            base_text = _clean_layer_text(
                layer.get("corrected_text") or layer.get("text") or ""
            ).strip()
            tokens = base_text.split()
            if len(tokens) < 2:
                if self.subtitle_editor_status_var is not None:
                    self.subtitle_editor_status_var.set(
                        "Cue needs at least two words or word timings to split."
                    )
                return
            fraction = (split_at - start) / max(1e-6, end - start)
            count = max(1, min(len(tokens) - 1, int(round(len(tokens) * fraction))))
            left_text = " ".join(tokens[:count])
            right_text = " ".join(tokens[count:])
        if not left_text or not right_text or not split_at or split_at <= start or split_at >= end:
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set("Could not determine a split boundary for this cue.")
            return
        self._record_history()
        recognized = _clean_layer_text(layer.get("recognized_text") or layer.get("text") or "").strip()
        original_corrected = _clean_layer_text(layer.get("corrected_text") or layer.get("text") or "").strip()
        layer["end_time"] = round(split_at, 3)
        layer["corrected_text"] = left_text
        layer["text"] = left_text
        layer["recognized_text"] = left_text if recognized == original_corrected else recognized
        if words:
            layer["words"] = left_words
        else:
            layer["words"] = []
        layer["subtitle_overrides"] = list(layer.get("subtitle_overrides", []) or [])
        right_layer = copy.deepcopy(layer)
        right_layer["id"] = f"txt-{uuid.uuid4().hex[:10]}"
        right_layer["start_time"] = round(split_at, 3)
        right_layer["end_time"] = round(end, 3)
        right_layer["corrected_text"] = right_text
        right_layer["text"] = right_text
        right_layer["recognized_text"] = right_text
        right_layer["words"] = right_words if words else []
        right_layer["discrepancies"] = []
        right_layer["subtitle_overrides"] = list(layer.get("subtitle_overrides", []) or [])
        self.subtitle_cues.append(right_layer)
        self.subtitle_editor_selected = right_layer["id"]
        self._refresh_after_subtitle_change()
        if self.subtitle_editor_tree is not None:
            try:
                self.subtitle_editor_tree.selection_set(right_layer["id"])
            except tk.TclError:
                pass
        self._populate_subtitle_editor_cue(right_layer)
        if self.subtitle_editor_status_var is not None:
            self.subtitle_editor_status_var.set(
                f"Split cue at {split_at:.3f}s using actual word/playhead timing."
            )

    def subtitle_editor_merge_cue(self):
        layer_id = getattr(self, "subtitle_editor_selected", None)
        layers = self._sorted_subtitle_layers()
        ids = [layer["id"] for layer in layers]
        if not layer_id or layer_id not in ids:
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set("Select a cue to merge.")
            return
        index = ids.index(layer_id)
        if index >= len(layers) - 1:
            if self.subtitle_editor_status_var is not None:
                self.subtitle_editor_status_var.set("No next cue to merge.")
            return
        first = layers[index]
        second = layers[index + 1]
        start_1, end_1 = self._layer_time_range(first)
        start_2, end_2 = self._layer_time_range(second)
        self._record_history()
        merged_start = min(start_1, start_2)
        merged_end = max(end_1, end_2)
        recognized_1 = _clean_layer_text(first.get("recognized_text") or first.get("text", "")).strip()
        recognized_2 = _clean_layer_text(second.get("recognized_text") or second.get("text", "")).strip()
        corrected_1 = _clean_layer_text(first.get("corrected_text") or first.get("text", "")).strip()
        corrected_2 = _clean_layer_text(second.get("corrected_text") or second.get("text", "")).strip()
        words_1 = first.get("words") or []
        words_2 = second.get("words") or []
        combined_words = []
        if isinstance(words_1, list) and isinstance(words_2, list) and words_1 and words_2:
            combined_words = copy.deepcopy(words_1) + copy.deepcopy(words_2)
        first["full_video"] = False
        first["start_time"] = round(merged_start, 3)
        first["end_time"] = round(merged_end, 3)
        first["recognized_text"] = " ".join(part for part in (recognized_1, recognized_2) if part)
        first["corrected_text"] = " ".join(part for part in (corrected_1, corrected_2) if part)
        first["text"] = first["corrected_text"]
        first["words"] = combined_words
        first["discrepancies"] = list(first.get("discrepancies", []) or []) + list(
            second.get("discrepancies", []) or []
        )
        self.subtitle_cues = [
            layer for layer in self.subtitle_cues if layer.get("id") != second["id"]
        ]
        self.subtitle_editor_selected = first["id"]
        self._refresh_after_subtitle_change()
        if self.subtitle_editor_tree is not None:
            try:
                self.subtitle_editor_tree.selection_set(first["id"])
            except tk.TclError:
                pass
        self._populate_subtitle_editor_cue(first)
        if self.subtitle_editor_status_var is not None:
            self.subtitle_editor_status_var.set("Merged selected cue with the next cue; timing spans both.")

    def _subtitle_editor_undo(self):
        self.undo()
        self._refresh_subtitle_editor()
        layer = self._find_layer(getattr(self, "subtitle_editor_selected", None) or "")
        self._populate_subtitle_editor_cue(layer)

    def _subtitle_editor_redo(self):
        self.redo()
        self._refresh_subtitle_editor()
        layer = self._find_layer(getattr(self, "subtitle_editor_selected", None) or "")
        self._populate_subtitle_editor_cue(layer)

    def export_subtitle_video_dialog(self):
        if self.media_kind != "video" or not self.media_path:
            self._set_status("Open a video to export burned-in subtitles", "normal")
            return
        if self.subtitle_burn_in_var is not None:
            self.subtitle_burn_in_var.set(True)
        self.export_video()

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
        subtitle_layers = self._sorted_subtitle_layers()
        if subtitle_layers:
            cues = []
            for layer in subtitle_layers:
                text = _clean_layer_text(
                    layer.get("corrected_text") or layer.get("text", "")
                ).strip()
                if not text:
                    continue
                start, end = self._layer_time_range(layer)
                if end <= start:
                    continue
                cues.append({"start": start, "end": end, "text": text})
            return cues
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

    def export_ass_dialog(self):
        layers = self._sorted_subtitle_layers()
        if not layers:
            self._set_status(
                "No subtitle layers to export — generate or import subtitles first",
                "normal",
            )
            return
        stem = Path(self.media_path).stem if self.media_path else "titlegui"
        target = self._ask_save_file(
            "Export styled karaoke subtitles",
            purpose="srt",
            initialfile=f"{stem}.ass",
            defaultextension=".ass",
            filetypes=[("ASS subtitles", "*.ass"), ("All files", "*.*")],
        )
        if not target:
            self._set_status("ASS export cancelled", "normal")
            return
        if not target.lower().endswith(".ass"):
            target += ".ass"
        try:
            self.export_ass_to(target)
        except Exception as exc:
            self._show_error("ASS export failed", str(exc))
            return
        self._set_status(
            f"Exported {len(layers)} styled subtitle cues ({self.subtitle_style.get('mode', 'line')}) → {target}",
            "ok",
        )

    def export_ass_to(self, target):
        layers = self._sorted_subtitle_layers()
        if not layers:
            raise ValueError("No subtitle layers to export")
        width, height = CANVAS[self.current_fmt]
        duration = self._video_duration() if self.media_kind == "video" else None
        content = build_ass_subtitles(
            layers,
            self.subtitle_style,
            width=width,
            height=height,
            duration=duration,
        )
        directory = os.path.dirname(os.path.abspath(target)) or "."
        tmp = os.path.join(
            directory, f".{Path(target).name}.{uuid.uuid4().hex}.tmp"
        )
        try:
            with open(tmp, "w", encoding="utf-8") as handle:
                handle.write(content)
            os.replace(tmp, target)
        except Exception:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            raise
        return content

    def format_vtt_timestamp(self, seconds):
        total_ms = max(0, int(round(float(seconds) * 1000.0)))
        hours, remainder = divmod(total_ms, 3600000)
        minutes, remainder = divmod(remainder, 60000)
        secs, millis = divmod(remainder, 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"

    def export_vtt_to(self, target, cues=None):
        if cues is None:
            cues = self._timed_text_cues()
        if not cues:
            raise ValueError("No timed subtitle cues to export")
        blocks = ["WEBVTT\n"]
        for cue in cues:
            text = _clean_layer_text(cue["text"]).strip()
            if not text:
                continue
            blocks.append(
                f"{self.format_vtt_timestamp(cue['start'])} --> "
                f"{self.format_vtt_timestamp(cue['end'])}\n{text}\n"
            )
        directory = os.path.dirname(os.path.abspath(target)) or "."
        tmp = os.path.join(directory, f".{Path(target).name}.{uuid.uuid4().hex}.tmp")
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

    def export_subtitles_dialog(self, format_code=None):
        cues = self._timed_text_cues()
        if not cues:
            self._set_status(
                "No subtitle cues yet — generate, import or add subtitles first",
                "normal",
            )
            return
        if format_code is None:
            choice = {"code": None}
            dialog = tk.Toplevel(self.root)
            dialog.title("Export Subtitles")
            dialog.configure(bg=BG)
            dialog.transient(self.root)
            dialog.geometry("420x190")
            body = ttk.Frame(dialog, style="Panel.TFrame", padding=16)
            body.pack(fill="both", expand=True)
            ttk.Label(
                body, text="EXPORT SUBTITLES", style="SectionLight.TLabel"
            ).pack(anchor="w", pady=(0, 8))
            ttk.Label(
                body,
                text="Subtitle files are exported separately, not burned into the video.",
                style="Hint.TLabel",
                wraplength=370,
                justify="left",
            ).pack(anchor="w", pady=(0, 8))
            fmt_var = tk.StringVar(value="SRT — standard subtitles")
            ttk.Combobox(
                body,
                textvariable=fmt_var,
                values=[
                    "SRT — standard subtitles",
                    "WebVTT — web subtitles",
                    "ASS — styled and karaoke subtitles",
                ],
                state="readonly",
                style="Dark.TCombobox",
            ).pack(fill="x", pady=(0, 10))
            row = ttk.Frame(body, style="Panel.TFrame")
            row.pack(fill="x")
            def accept_fmt():
                label = fmt_var.get()
                choice["code"] = (
                    "vtt" if label.startswith("WebVTT") else
                    "ass" if label.startswith("ASS") else "srt"
                )
                dialog.destroy()
            ttk.Button(
                row, text="Cancel", style="Small.TButton", command=dialog.destroy
            ).pack(side="right")
            ttk.Button(
                row, text="Choose File…", style="Accent.TButton", command=accept_fmt
            ).pack(side="right", padx=(0, 8))
            self.root.wait_window(dialog)
            format_code = choice["code"]
            if not format_code:
                return
        if format_code == "ass":
            return self.export_ass_dialog()
        ext = "vtt" if format_code == "vtt" else "srt"
        stem = Path(self.media_path).stem if self.media_path else "titler"
        target = self._ask_save_file(
            "Export subtitles",
            purpose="srt",
            initialfile=f"{stem}.{ext}",
            defaultextension=f".{ext}",
            filetypes=[
                ("WebVTT subtitles", "*.vtt") if ext == "vtt" else ("SRT subtitles", "*.srt"),
                ("All files", "*.*"),
            ],
        )
        if not target:
            self._set_status("Subtitle export cancelled", "normal")
            return
        if not target.lower().endswith(f".{ext}"):
            target += f".{ext}"
        try:
            if ext == "vtt":
                self.export_vtt_to(target, cues)
            else:
                self.export_srt_to(target, cues)
        except Exception as exc:
            self._show_error("Subtitle export failed", str(exc))
            return
        self._set_status(f"Exported {len(cues)} subtitle cues ({ext.upper()}) → {target}", "ok")

    def _ensure_optional_dependency_paths(self):
        candidates = [os.path.join(app_data_directory(), "python-deps")]
        env_paths = env_compat("PYTHON_DEPS", "")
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
        env_path = env_compat("MODEL_DIR", "").strip()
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
                    "running Titler; a native ONNX Runtime library alone is not enough."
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
                    f"{native_note}{frozen_note} Set TITLER_PYTHON_DEPS (or legacy TITLEGUI_PYTHON_DEPS) to a "
                    "compatible directory containing onnxruntime and numpy, or run Titler "
                    "from a Python environment with onnxruntime installed."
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
                    headers = {"User-Agent": f"Titler/{__version__}"}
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
            f"Delete model '{model['name']}' from Titler's model storage?\n\n"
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
        self._set_status(f"Removed model {model['name']} from Titler", "normal")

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
        window.title("Titler — Local AI Model Manager")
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
        env_path = str(env_compat("WHISPER_CLI", "") or "").strip()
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
        env_path = str(env_compat("WHISPER_MODEL", "") or "").strip()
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
        dialog.geometry("700x560")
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
            text="Supply lyrics as optional transcription guidance and/or optional alignment. Alignment corrects matched words from the supplied lyrics while preserving the recognised cue timestamps; discrepancies are flagged, never hidden.",
            style="Hint.TLabel",
            wraplength=650,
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
        lyrics_box.pack(fill="both", expand=True, pady=(0, 8))
        options_row = ttk.Frame(body, style="Panel.TFrame")
        options_row.pack(fill="x", pady=(0, 8))
        align_lyrics_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            options_row,
            text="Align corrected text to supplied lyrics (preserve recognised timestamps)",
            variable=align_lyrics_var,
            bg=PANEL,
            fg=TEXT,
            selectcolor=FIELD,
            activebackground=PANEL,
            activeforeground=TEXT,
            highlightthickness=0,
            bd=0,
            font=self.f_small,
        ).pack(side="left")
        mode_var = tk.StringVar(
            value=SUBTITLE_LABEL_BY_MODE.get(
                self.subtitle_style.get("mode", "line"), "Line-by-line"
            )
        )
        mode_row = ttk.Frame(body, style="Panel.TFrame")
        mode_row.pack(fill="x", pady=(0, 8))
        ttk.Label(
            mode_row, text="Presentation", style="PanelMuted.TLabel", width=13, anchor="w"
        ).pack(side="left")
        ttk.Combobox(
            mode_row,
            textvariable=mode_var,
            values=[label for label, _mode in SUBTITLE_MODE_OPTIONS],
            state="readonly",
            style="Dark.TCombobox",
            width=26,
        ).pack(side="left")
        ttk.Label(
            mode_row,
            text="Retranscription replaces the current subtitle track; cues are never silently appended.",
            style="Hint.TLabel",
        ).pack(side="left", padx=(8, 0))
        model_row = ttk.Frame(body, style="Panel.TFrame")
        model_row.pack(fill="x", pady=(0, 8))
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
            mode = SUBTITLE_MODE_BY_LABEL.get(mode_var.get(), "line")
            self.subtitle_style["mode"] = mode
            dialog.destroy()
            self.start_auto_subtitles(
                lyrics,
                model_size,
                apply_alignment=bool(align_lyrics_var.get()),
            )
        ttk.Button(
            button_row,
            text="Transcribe Locally",
            style="Accent.TButton",
            command=start,
        ).pack(side="right", padx=(0, 8))
        lyrics_box.focus_set()

    def start_auto_subtitles(
        self, lyrics="", model_size="small", apply_alignment=False
    ):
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
        self._pending_subtitle_options = {
            "lyrics": str(lyrics or "").strip(),
            "apply_alignment": bool(apply_alignment),
            "mode": self.subtitle_style.get("mode", "line"),
        }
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
                                        "words": words_from_backend_words(words),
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
                                "words": words_from_backend_words(words),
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
            base_args + ["--output-json-full", "--output-file", prefix],
            base_args + ["-ojf", "-of", prefix],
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
                if index < len(variants) - 1 and (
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
                results.append(
                    {
                        "start": start,
                        "end": end,
                        "text": text,
                        "words": words_from_whisper_tokens(
                            segment.get("tokens") or []
                        ),
                    }
                )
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
        options = getattr(self, "_pending_subtitle_options", {}) or {}
        self._pending_subtitle_options = {}
        self._add_subtitle_cues(
            segments,
            self.whisper_backend or "local Whisper",
            replace_subtitles=True,
            lyrics=options.get("lyrics", ""),
            apply_alignment=bool(options.get("apply_alignment", False)),
        )
        if options.get("mode"):
            self.subtitle_style["mode"] = options["mode"]
            self.apply_subtitle_track_style(record_history=False)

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
        state = copy.deepcopy(self.state)
        layers = copy.deepcopy(self.layers)
        order = list(self.stack_order)
        fmt = self.current_fmt
        media_kind = self.media_kind
        media_path = self.media_path
        export_time = float(self.playback_time)
        export_mode = self.mode
        subtitle_cues = (
            copy.deepcopy(self.subtitle_cues) if export_mode == "video" else []
        )
        self._set_export_enabled(False)
        self._set_status(f"Exporting {Path(target).name}…", "normal")

        def work():
            frame_tmp = None
            try:
                base_image = base
                if media_kind == "video" and export_mode == "video":
                    base_dir = os.path.join(self.tmp_root, "export_png")
                    os.makedirs(base_dir, exist_ok=True)
                    frame_tmp = os.path.join(
                        base_dir, f"frame-{uuid.uuid4().hex}.png"
                    )
                    cmd = self._ffmpeg_base_command(
                        media_path, fmt, "video", export_time, frame_tmp
                    )
                    result = subprocess.run(
                        cmd, capture_output=True, text=True, timeout=120
                    )
                    if result.returncode != 0 or not os.path.isfile(frame_tmp):
                        lines = (result.stderr or "").strip().splitlines()
                        raise RuntimeError(
                            lines[-1] if lines else "Could not extract export frame"
                        )
                    with Image.open(frame_tmp) as opened:
                        base_image = opened.convert("RGB")
                rendered = render_title(
                    base_image,
                    state,
                    fmt,
                    1.0,
                    layers=layers,
                    order=order,
                    current_time=export_time if media_kind == "video" else None,
                )
                if export_mode == "video" and media_kind == "video":
                    for cue in sorted(
                        subtitle_cues,
                        key=lambda item: float(item.get("start_time", 0) or 0),
                    ):
                        draw_subtitle_cue(rendered, cue, 1.0, export_time)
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
            finally:
                try:
                    if frame_tmp and os.path.isfile(frame_tmp):
                        os.remove(frame_tmp)
                except OSError:
                    pass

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
        self._stop_playback_timer()
        self._stop_playback_stream()
        self._stop_playback_audio()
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
            "_playback_after",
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
            print("Usage: titler [MEDIA]")
            print("Open an image or MP4 video in the Titler editor.")
            print("  -V, --version  Show version and exit")
            return 0
        if arg in ("-V", "--version"):
            print(f"Titler {__version__}")
            return 0
        if initial is None:
            initial = arg
    configure_bundled_fontconfig()
    root = tk.Tk()
    app = TitleGuiApp(root, initial_path=initial)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

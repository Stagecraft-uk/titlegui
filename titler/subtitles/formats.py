# SPDX-License-Identifier: GPL-3.0-or-later
"""Subtitle format parsing and serialisation (SRT, WebVTT, ASS)."""

from __future__ import annotations

import re
from pathlib import Path

from .models import SubtitleCue, WordTiming

_SRT_TIME = re.compile(
    r"(\d+):(\d\d):(\d\d)[,.](\d{1,3})\s*-->\s*(\d+):(\d\d):(\d\d)[,.](\d{1,3})"
)
_VTT_TIME = re.compile(
    r"(\d+):(\d\d):(\d\d)[.,](\d{1,3})\s*-->\s*(\d+):(\d\d):(\d\d)[.,](\d{1,3})"
)


def _to_seconds(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000.0


def format_srt_time(seconds: float) -> str:
    total_ms = max(0, int(round(float(seconds) * 1000)))
    ms = total_ms % 1000
    total = total_ms // 1000
    return f"{total // 3600:02d}:{(total % 3600) // 60:02d}:{total % 60:02d},{ms:03d}"


def format_vtt_time(seconds: float) -> str:
    return format_srt_time(seconds).replace(",", ".")


def format_ass_time(seconds: float) -> str:
    total_cs = max(0, int(round(float(seconds) * 100)))
    cs = total_cs % 100
    total = total_cs // 100
    return f"{total // 3600}:{(total % 3600) // 60:02d}:{total % 60:02d}.{cs:02d}"


def parse_timestamp(value: str) -> float:
    text = str(value or "").strip().replace(",", ".")
    parts = text.split(":")
    try:
        if len(parts) == 3:
            return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
        if len(parts) == 2:
            return float(parts[0]) * 60 + float(parts[1])
        return float(text)
    except ValueError:
        return 0.0


def parse_srt(text: str) -> list[SubtitleCue]:
    cues: list[SubtitleCue] = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("\r", "\n").strip())
    for block in blocks:
        if not block.strip():
            continue
        lines = block.splitlines()
        match = None
        match_index = -1
        for index, line in enumerate(lines):
            match = _SRT_TIME.search(line)
            if match:
                match_index = index
                break
        if match is None:
            continue
        start = _to_seconds(*match.groups()[:4])
        end = _to_seconds(*match.groups()[4:])
        body = "\n".join(lines[match_index + 1 :]).strip()
        if body:
            cues.append(SubtitleCue(start=start, end=end, text=body))
    return sorted(cues, key=lambda cue: cue.start)


def parse_vtt(text: str) -> list[SubtitleCue]:
    cues: list[SubtitleCue] = []
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n\s*\n", normalised.strip())
    for block in blocks:
        if not block.strip() or block.strip().startswith("WEBVTT"):
            continue
        lines = block.splitlines()
        match = None
        match_index = -1
        for index, line in enumerate(lines):
            match = _VTT_TIME.search(line)
            if match:
                match_index = index
                break
        if match is None:
            continue
        start = _to_seconds(*match.groups()[:4])
        end = _to_seconds(*match.groups()[4:])
        body = "\n".join(lines[match_index + 1 :]).strip()
        if body:
            cues.append(SubtitleCue(start=start, end=end, text=body))
    return sorted(cues, key=lambda cue: cue.start)


def to_srt(cues: list[SubtitleCue]) -> str:
    chunks = []
    for index, cue in enumerate(sorted(cues, key=lambda item: item.start), start=1):
        chunks.append(
            f"{index}\n{format_srt_time(cue.start)} --> {format_srt_time(cue.end)}\n"
            f"{cue.corrected_text or cue.text}"
        )
    return "\n\n".join(chunks) + ("\n" if chunks else "")


def to_webvtt(cues: list[SubtitleCue]) -> str:
    chunks = ["WEBVTT\n"]
    for cue in sorted(cues, key=lambda item: item.start):
        chunks.append(
            f"{format_vtt_time(cue.start)} --> {format_vtt_time(cue.end)}\n"
            f"{cue.corrected_text or cue.text}\n"
        )
    return "\n".join(chunks)


def _ass_escape(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}").replace("\n", r"\N")


def _ass_colour(value: str, default: str = "&H00FFFFFF") -> str:
    text = str(value or "").strip().lstrip("#")
    if len(text) != 6:
        return default
    try:
        r, g, b = text[0:2], text[2:4], text[4:6]
        int(text, 16)
    except ValueError:
        return default
    return f"&H00{b}{g}{r}".upper()


def to_ass(
    cues: list[SubtitleCue],
    *,
    width: int = 1920,
    height: int = 1080,
    font_family: str = "Noto Sans",
    font_size: int = 48,
    primary_colour: str = "#FFFFFF",
    outline_colour: str = "#000000",
    outline: float = 2.0,
    shadow: float = 1.0,
    alignment: int = 2,
    margin_v: int = 48,
    karaoke: bool = False,
    karaoke_colour: str = "#F5B041",
) -> str:
    header = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {int(width)}",
        f"PlayResY: {int(height)}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{font_family},{int(font_size)},{_ass_colour(primary_colour)},{_ass_colour(karaoke_colour)},"
        f"{_ass_colour(outline_colour)},&H80000000,0,0,0,0,100,100,0,0,1,{outline},{shadow},{int(alignment)},40,40,{int(margin_v)},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    events = []
    for cue in sorted(cues, key=lambda item: item.start):
        body = cue.corrected_text or cue.text
        if karaoke and cue.words:
            pieces = []
            for index, word in enumerate(cue.words):
                start = cue.start if index == 0 else cue.words[index - 1].end
                duration_cs = max(0, int(round((word.end - max(word.start, start)) * 100)))
                pieces.append(f"{{\\kf{duration_cs}}}{_ass_escape(word.text)}")
            body = " ".join(pieces) or _ass_escape(body)
        else:
            body = _ass_escape(body)
        events.append(
            f"Dialogue: 0,{format_ass_time(cue.start)},{format_ass_time(cue.end)},Default,,0,0,0,,{body}"
        )
    return "\n".join(header + events) + "\n"


def save_subtitles(path: str | Path, cues: list[SubtitleCue], fmt: str | None = None) -> Path:
    target = Path(path)
    style = (fmt or target.suffix.lstrip(".")).lower()
    if style in {"vtt", "webvtt"}:
        content = to_webvtt(cues)
    elif style == "ass":
        content = to_ass(cues)
    else:
        content = to_srt(cues)
    target.write_text(content, encoding="utf-8")
    return target

# TitleGUI — Image & Video Titler 🎬✨

**An interactive drag-and-drop image and video title card generator inspired by classic Amiga Video Titler.**

Built in Havant, England for **Stagecraft (`@StageCraft-UK`)** / **AKADATA LIMITED** and gifted to the creator community for Christmas 2026: *Happy Christmas and Happy Humbug to all—now you can make your own titles for your own videos!*

---

## Features

* **Interactive Live Canvas:** Drag the top badge anywhere on screen, resize with corner handles, and slide the lower-third title banner smoothly up and down with real-time preview.
* **Multi-Text Layers:** Add, select, drag, resize and delete custom text boxes above the quick badge and bottom bar. Each layer has its own text, font family, size, colour, bold/italic, drop shadow, outline, optional rounded background pill with `0–100%` opacity, rotation and alignment.
* **Saveable Templates:** Save the complete layer stack—quick badge, bottom bar and every custom text layer—to a lightweight JSON-based `.titlegui` file and load it back for repeatable graphics.
* **Image & Video Support:** Open any `.png` / `.jpg` image or `.mp4` / `.mkv` / `.mov` video directly—automatically extracting a 10-frame filmstrip so you can pick the sharpest frame in one click.
* **Auto Aspect Detection (`9:16` & `16:9`):** Automatically detects vertical YouTube Shorts (`1080 × 1920`) or widescreen (`1920 × 1080`) outputs and scales 4K source footage cleanly.
* **Full Typography & Box Controls:** Customize badge text, title, subtitle, font sizes, border thickness, padding, alignment (`Left`, `Center`, `Right`), colours, and background opacity—plus one-click **Fit text to box**.
* **Instant High-Res PNG Export:** Exports crisp PNG cover graphics ready for YouTube Shorts, YouTube thumbnails, and video overlays, including all custom text layers.

---

## Standalone Download (Linux x86_64)

Grab the self-contained executable from the [latest release](https://github.com/stagecraft-uk/titlegui/releases/latest), make it executable and run it:

```bash
chmod +x TitleGUI-1.1.0-linux-x86_64
./TitleGUI-1.1.0-linux-x86_64 [MEDIA]
```

No Python install, Pillow install, font setup, or system FFmpeg is required. The executable bundles a portable Python 3.12/Tk 9 runtime, Pillow, Noto Sans fonts, plus static `ffmpeg` and `ffprobe`. It targets glibc 2.17 or newer (for example Ubuntu 16.04+, Debian 9+ and RHEL 7+) and needs a Linux desktop with X11 or XWayland.

## Quick Start (from source)

```bash
git clone https://github.com/stagecraft-uk/titlegui.git
cd titlegui
pip install -r requirements.txt
python titlegui.py
```

## System Requirements (from source)

* Python 3.10+
* `ffmpeg` and `ffprobe` installed on `PATH` (for normalising media and extracting filmstrip frames from videos)
* Fontconfig `fc-list` (optional; lists installed font families for custom text layers, otherwise the bundled fallback font is used)

## Build Standalone Executable

On Linux x86_64:

```bash
bash packaging/build_linux.sh
```

The script pins the static FFmpeg build, builds in `.build/linux-x86_64`, and writes `dist/TitleGUI-<version>-linux-x86_64` plus its `.sha256` checksum.

## License & Credits

Licensed under the [Business Source License 1.1](LICENSE) by AKADATA LIMITED / Stagecraft (`@StageCraft-UK`). Each version becomes GNU GPL-2.0-or-later four years after it is first made publicly available. For alternative licensing arrangements, contact AKADATA LIMITED via [akadata.co.uk](https://www.akadata.co.uk/).

The standalone build bundles third-party components under their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Be true to yourself, love everyone, and go make something wonderful! 🐸🎶

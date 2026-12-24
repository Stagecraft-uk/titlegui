# TitleGUI — Image & Video Titler 🎬✨

**An interactive drag-and-drop image and video title card generator inspired by classic Amiga Video Titler.**

Built in Havant, England for **Stagecraft (`@StageCraft-UK`)** / **AKADATA LIMITED** and gifted to the creator community for Christmas 2026: *Happy Christmas and Happy Humbug to all—now you can make your own titles for your own videos!*

---

## Features

* **Two Clean Modes:** Switch at the top between **Title Card Mode** for PNG covers and **Video Overlay Mode** for timed `ffmpeg` video compositing. No forced TitleGUI branding is ever added to output.
* **Drag-and-Drop Media:** Drop `.png`, `.jpg`, `.webp`, `.mp4`, `.mkv`, `.mov` and other supported media directly onto the live preview canvas to load it immediately.
* **Multi-Text Layers with Curve:** Add, select, drag, resize, reorder and delete text layers. Controls include font family/size/colour, bold/italic, outline, background pill opacity, alignment, **Curve / Arc Angle** + **Circle Radius** sliders, signed `-180°…+180°` rotation with a circular compass dial, quick ±90°/reset buttons, and direct on-canvas rotation handles with Shift snapping.
* **Image / Watermark Layers:** Add transparent PNGs, logos, photos or avatar badges with drag-move, rotation-aware corner resize, aspect lock, opacity, its own collapsible **CROP** accordion, **None / Square / Rectangle / Rounded square / Rounded rectangle / Circle / Round-Oval masks** with adjustable corner radius, colour tint/recolour preserving alpha and luminance, and alpha-channel drop shadows (blur, spread, offsets, colour, opacity).
* **Background Removal (Still Images):** Select an image layer, open its **BACKGROUND REMOVAL** accordion, choose an installed ONNX segmentation model, and run **Remove Background** on the local CPU. Preview Original/Processed, **Apply Result**, or **Restore Original**; applied results are written to TitleGUI's persistent `processed/` PNG assets, keep the source alpha and dimensions, work with alpha-aware shadows, and participate in undo/redo and template save/load. Source files are never overwritten.
* **Local AI Model Manager:** Open **AI Models…** from the top bar (also from Whisper.cpp Setup and Manage Models…). Browse 12 core Whisper GGML models, 21 collapsed advanced quantised GGML models, and 4 ONNX background-removal models. Shows download/installed sizes, license/source details, progress, speed and ETA; supports cancel, resumable `.part` downloads, checksum verification, batch **Download All Models**, safe URL downloads, local file import with checksum verification, deletion/unregistration, immediate selection with no restart, and a persistent custom model folder. Nothing is downloaded on startup and model weights are never bundled.
* **Alpha-Aware Shadows:** Image shadows follow the true transparent silhouette (logos and lettering cast contour shadows, not boxes). Text shadows derive from rendered glyphs, with colour, opacity, offset, blur and spread controls; legacy text shadows remain compatible.
* **Workflow Polish:** All overlay layers—including Top Badge and Bottom Bar—can be deleted, reordered and restored; deleting removes its sidebar controls and restoring brings them back. Includes Ctrl+Z / Ctrl+Y undo/redo, arrow nudges, snap-to-center guides, and a Shorts 9:16 safe-zone overlay. Left-sidebar sections are collapsible accordions with remembered state, and a persistent top bar always provides + Add Text / Image / Badge / Bar.
* **Transitions (Video Mode):** Dedicated collapsible TRANSITIONS section with per-layer In/Out effects: cut, fade, slide in four directions, horizontal wipes, centre wipe, zoom; configurable 0.1–3.0s durations, Linear/Ease In/Ease Out/Ease In-Out curves, Play Preview, live-frame preview, and export support for all layers including quick badge/bar.
* **File Dialogs:** Custom high-contrast dialogs (black filename text on white), first-launch defaults under Home/Pictures/Videos, persistent last-used directory, one-click Home/Desktop/Pictures/Videos/Music/Downloads places, and persistent ★ Add/Remove Folder Bookmarks stored in `~/.config/titlegui/bookmarks.json`.
* **Timed Video Overlays:** Per-layer Start/End or Full-video timing, transitions, a visual timeline of active layers, and **Export Video…** with single-pass `overlay` composition, alpha-aware transitions, frame-accurate timing at 25/30/50/60 fps, and `-c:a copy` audio.
* **Optional Local Subtitles:** Import/Export `.srt`, or use **Auto-Subtitles (Local Whisper)…** with `faster-whisper`, `openai-whisper`, or a locally installed `whisper-cli` executable and a GGML model downloaded/imported in the **Model Manager** or selected in **Whisper.cpp Setup…**. Missing executable and missing GGML model are reported separately. No models are downloaded automatically. Paste known lyrics to guide spelling.
* **Saveable Templates:** `.titlegui` v4 JSON templates store layer order and deletion state, curve/rotation/timing/transitions, image paths (including applied processed background-removal assets), crop, mask, corner radius, tint, shadow and opacity, with backward compatibility for older templates.
* **Image & Video Support:** Open images or videos directly, with a 10-frame filmstrip for choosing the best source frame and automatic `9:16` / `16:9` canvas detection.
* **Instant High-Res PNG Export:** Export crisp PNG cover graphics including all custom text and image layers.

---

## Standalone Download (Linux x86_64)

Grab the self-contained executable from the [latest release](https://github.com/stagecraft-uk/titlegui/releases/latest), make it executable and run it:

```bash
chmod +x TitleGUI-1.3.0-linux-x86_64
./TitleGUI-1.3.0-linux-x86_64 [MEDIA]
```

No Python install, Pillow install, font setup, or system FFmpeg is required. The executable bundles a portable Python 3.12/Tk 9 runtime, Pillow, TkinterDnD2, Noto Sans fonts, plus static `ffmpeg` and `ffprobe`. It targets glibc 2.17 or newer (for example Ubuntu 16.04+, Debian 9+ and RHEL 7+) and needs a Linux desktop with X11 or XWayland. Custom file dialogs remember the last folder and bookmarks in `~/.config/titlegui/`.

The standalone executable does **not** bundle AI model weights or optional Python inference dependencies (`onnxruntime`, `numpy`). Models are downloaded or imported on demand from **AI Models…**. For background removal in the standalone, supply a compatible Python binding via **Optional AI dependencies for the standalone** below, or run TitleGUI from source in a Python environment that has `onnxruntime` and `numpy`.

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
* `tkinterdnd2` (included from `requirements.txt`; enables drag-and-drop when running from source)
* Optional local Whisper backend: `faster-whisper`, `openai-whisper`, or `whisper-cli` plus a local GGML model (only needed for Auto-Subtitles; never auto-downloaded)
* Optional background removal: the Python `onnxruntime` binding with `CPUExecutionProvider`, `numpy`, and a downloaded/imported ONNX segmentation model (never auto-downloaded)

## Local AI Models, Dependencies and Storage

### Model Manager

Open **AI Models…** in the top bar. The manager can download models in the background, resume interrupted downloads, verify SHA-256 checksums, cancel transfers, import existing compatible local files, delete or unregister them, select the active model, and change the model storage folder. A fresh install is never downloaded automatically, and downloaded models are selectable immediately without restarting TitleGUI.

Catalog summary (full descriptions, license, size and status are shown per row in the app):

| Family | Count | Notes |
| --- | ---: | --- |
| Whisper.cpp core GGML | 12 | Tiny/Tiny English 74.1 MB; Base/Base English 141.1 MB; Small/Small English 465.0 MB; Medium/Medium English 1.43 GB; Large v1/v2/v3 2.88 GB; Large v3 Turbo 1.51 GB |
| Whisper.cpp advanced quantised GGML | 21 | Tiny, Base, Small, Medium, Large v2, and Large v3 Turbo variants in Q5/Q8 quantisation (32.2 MB to 1.54 GB); collapsed under Advanced Models |
| Background removal ONNX | 4 | See below |

| Background model | File | Download size | Notes |
| --- | --- | ---: | --- |
| U²-NetP (recommended) | `u2netp.onnx` | 4.4 MB | Fastest, lightweight, 320×320 input |
| U²-Net | `u2net.onnx` | 167.8 MB | General-purpose, 320×320 input |
| U²-Net Human Segmentation | `u2net_human_seg.onnx` | 167.8 MB | Human subject, 320×320 input |
| IS-Net General Use | `isnet-general-use.onnx` | 170.4 MB | Higher quality DIS/IS-Net, 1024×1024 input |

Model licenses: Whisper GGML models are MIT (whisper.cpp / OpenAI Whisper); U²-Net/DIS model licensing is Apache-2.0 with redistribution via rembg (MIT). Model weights are not part of TitleGUI releases.

### Optional AI dependencies for the standalone

Background removal runs through the Python `onnxruntime` binding and `numpy`; installing only a native ONNX Runtime shared library (`libonnxruntime.so`, `libonnxruntime.dylib` or `onnxruntime.dll`) is **not** enough. A frozen TitleGUI executable does not embed those optional packages. Provide a directory containing compatible `onnxruntime` and `numpy` packages (matching the standalone's Python 3.12 ABI and CPU architecture) and either:

* place it at `<TitleGUI data dir>/python-deps`, or
* point `TITLEGUI_PYTHON_DEPS` at the directory (one or more paths separated by the platform path separator).

For a normal source checkout, install them in the same Python environment (a virtual environment is recommended).

### Platform notes

**Arch Linux** (source):

```bash
sudo pacman -S ffmpeg tk python-numpy python-onnxruntime
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python titlegui.py
```

**Alpine Linux** (source; `py3-onnxruntime` is in the community repository, use current/edge repositories where needed):

```bash
sudo apk add ffmpeg tk python3 py3-pip py3-pillow py3-numpy py3-onnxruntime
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python titlegui.py
```

**macOS** (source): Homebrew installs on Apple Silicon under `/opt/homebrew` and on Intel under `/usr/local`. TitleGUI checks both `bin` directories for `whisper-cli` and both `lib` directories when diagnosing ONNX Runtime, but the Python `onnxruntime` binding is still required for background removal.

```bash
brew install python ffmpeg whisper-cpp
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt onnxruntime numpy
python titlegui.py
```

**Windows** (source): install Python, FFmpeg (`ffmpeg.exe`/`ffprobe.exe`) and optionally whisper.cpp (`whisper-cli.exe`) on `PATH`, or browse to `whisper-cli.exe` explicitly in Whisper.cpp Setup. The executable lookup recognises `.exe` names and configured paths.

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt onnxruntime numpy
.venv\Scripts\python titlegui.py
```

Whisper.cpp executable lookup order: configured path, `TITLEGUI_WHISPER_CLI`, `whisper-cli` / `whisper-cli.exe` on `PATH`, then `/opt/homebrew/bin`, `/usr/local/bin` and `~/.local/bin`. GGML model lookup uses the configured model, `TITLEGUI_WHISPER_MODEL`, or a model selected from the Model Manager.

### Data and model storage

| Platform | Default TitleGUI data directory |
| --- | --- |
| Linux | `$XDG_DATA_HOME/titlegui` or `~/.local/share/titlegui` |
| macOS | `~/Library/Application Support/TitleGUI` |
| Windows | `%LOCALAPPDATA%\TitleGUI` |

Inside it, downloaded/imported managed models resolve to `models/`, applied background-removal assets to `processed/`, and optional frozen dependencies can live in `python-deps/`. Override the model folder with **AI Models… → Model folder** or the `TITLEGUI_MODEL_DIR` environment variable; override the whole data directory with `TITLEGUI_DATA_DIR`. The model manager never downloads automatically at startup.

### Background removal workflow

1. Open an image, add/select an image layer, and expand **BACKGROUND REMOVAL** in its inspector.
2. Choose a model (or click **Manage Models…** to download/import one) and click **Remove Background**. Inference runs in the background on the CPU; Cancel requests cancellation and discards any in-progress output.
3. Use **Preview Original** / **Preview Processed** to compare. **Apply Result** stores the transparent PNG output under `processed/` and links it to the layer; **Restore Original** removes that link. Both support undo/redo.
4. Source alpha is preserved (the generated mask multiplies the source alpha) and output dimensions match the source. Templates saved after Apply retain `processed_path`, so reloaded projects composite the processed asset.

## Video Overlay Mode

1. Open a video, then choose **Video Overlay Mode** at the top.
2. Add text or image layers. In each layer inspector set **Full video** for persistent watermarks, or set Start/End seconds and Fade In/Out durations.
3. The timeline under the filmstrip shows each active layer range. Safe zones can be toggled on the preview header for YouTube Shorts framing.
4. Click **Export Video…** to create an MP4 in a single `ffmpeg` pass. Video is re-encoded to H.264 at the selected canvas size; source audio is copied with `-c:a copy`.

Auto-Subtitles extracts a temporary 16 kHz mono WAV with `ffmpeg`, runs the chosen local backend (a `faster-whisper`/`openai-whisper` model size or the selected Whisper.cpp GGML model), and creates timed text layers using the current quick-subtitle size, colour, alignment, shadow and outline. Known lyrics can be pasted into the dialog to bias spelling.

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

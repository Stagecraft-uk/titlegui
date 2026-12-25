# Titler — Image & Video Titler 🎬✨

**An interactive drag-and-drop image and video title card generator inspired by classic Amiga Video Titler.**

Built in Havant, England for **Stagecraft (`@StageCraft-UK`)** / **AKADATA LIMITED** and gifted to the creator community for Christmas 2026: *Happy Christmas and Happy Humbug to all—now you can make your own titles for your own videos!*

---

## Features

* **Two Clean Modes:** Switch at the top between **Title Card Mode** for PNG covers and **Video Overlay Mode** for timed `ffmpeg` video compositing. No forced Titler branding is ever added to output.
* **Drag-and-Drop Media:** Drop `.png`, `.jpg`, `.webp`, `.mp4`, `.mkv`, `.mov` and other supported media directly onto the live preview canvas to load it immediately.
* **Multi-Text Layers with Curve:** Add, select, drag, resize, reorder and delete text layers. Controls include font family/size/colour, bold/italic, outline, background pill opacity, alignment, **Curve / Arc Angle** + **Circle Radius** sliders, signed `-180°…+180°` rotation with a circular compass dial, quick ±90°/reset buttons, and direct on-canvas rotation handles with Shift snapping.
* **Image / Watermark Layers:** Add transparent PNGs, logos, photos or avatar badges with drag-move, rotation-aware corner resize, aspect lock, opacity, its own collapsible **CROP** accordion, **None / Square / Rectangle / Rounded square / Rounded rectangle / Circle / Round-Oval masks** with adjustable corner radius, colour tint/recolour preserving alpha and luminance, and alpha-channel drop shadows (blur, spread, offsets, colour, opacity).
* **Background Removal (Still Images):** Select an image layer, open its **BACKGROUND REMOVAL** accordion, choose an installed ONNX segmentation model, and run **Remove Background** on the local CPU. Preview Original/Processed, **Apply Result**, or **Restore Original**; applied results are written to Titler's persistent `processed/` PNG assets, keep the source alpha and dimensions, work with alpha-aware shadows, and participate in undo/redo and template save/load. Source files are never overwritten.
* **Local AI Model Manager:** Open **AI Models…** from the top bar (also from Whisper.cpp Setup and Manage Models…). Browse 12 core Whisper GGML models, 21 collapsed advanced quantised GGML models, and 4 ONNX background-removal models. Shows download/installed sizes, license/source details, progress, speed and ETA; supports cancel, resumable `.part` downloads, checksum verification, batch **Download All Models**, safe URL downloads, local file import with checksum verification, deletion/unregistration, immediate selection with no restart, and a persistent custom model folder. Nothing is downloaded on startup and model weights are never bundled.
* **Alpha-Aware Shadows:** Image shadows follow the true transparent silhouette (logos and lettering cast contour shadows, not boxes). Text shadows derive from rendered glyphs, with colour, opacity, offset, blur and spread controls; legacy text shadows remain compatible.
* **Workflow Polish:** All overlay layers—including Top Badge and Bottom Bar—can be deleted, reordered and restored; deleting removes its sidebar controls and restoring brings them back. Includes Ctrl+Z / Ctrl+Y undo/redo, arrow nudges, snap-to-center guides, and aspect-ratio-aware safe-zone guides (title-safe, action-safe, optional platform/UI/YouTube/Shorts/subtitle obstruction zones for 16:9, 9:16, square and custom canvases; preview-only, never exported). Left-sidebar sections are collapsible accordions with remembered state, and a persistent top bar always provides + Add Text / Image / Badge / Bar.
* **Integrated Video Playback (Video Overlay Mode):** Play/Pause (also Spacebar), Stop, previous/next frame, previous/next subtitle, ±5 s seek, click-anywhere timeline seeking, volume control, synchronised audio via local `mpv`, and **Full Screen** preview (Escape returns). Continuous playback decodes a reduced-resolution preview stream in one process rather than launching FFmpeg per frame; on Linux it automatically uses system FFmpeg VAAPI hardware decoding/scaling when available, falling back to bundled FFmpeg. Thumbnail extraction pauses during playback so playback has priority. Position, duration and source frame number are displayed, overlay tiles are cached, and audio, video, transitions and subtitles stay synchronised. Subtitle styling can be changed live while playing.
* **Multi-Track Zoomable Timeline:** Separate **Source Video**, **Audio Waveform**, **Titles / Branding**, **Image / Text Overlays** and **Subtitles** tracks. Every track can be expanded, collapsed or temporarily hidden; the timeline zooms from full-duration fit down to an individual-frame window with frame-number ruler labels and pan controls.
* **Subtitle Track, Editor and Karaoke:** Subtitles live on one dedicated track/group rather than as individual title overlay layers, with a collapsible **SUBTITLES** section in the left panel. Preview and export skip subtitles in Title Card Mode. The dark-themed editor table shows start, end, recognised text, corrected text, word timing and discrepancy flags; clicking a cue seeks to its start. Supports add/edit/delete/split/merge, undo/redo, track-wide styling and per-cue overrides (left/centre/right alignment, positioning, font family/size/colour, outline, shadow, optional background opacity/corner radius, plus horizontal/vertical text padding so backgrounds fit the rendered text instead of spanning the frame). Three presentation modes: line-by-line, phrase-by-phrase, and word-by-word karaoke using actual word timings (inactive white, active gold or chosen colour). Exports SRT, styled ASS with `\kf` karaoke tags, and optional burned-in subtitles in Export Video.
* **Independent Mode Projects:** Title Card Mode and Video Overlay Mode each keep their own source media, native dimensions/aspect ratio, canvas settings, title/badge/bar state, overlay layers, active selection, preview state, timeline/playback state, subtitle settings and undo/redo history. Loading a 1672×941 image in Title Card Mode never appears or stretches in Video Overlay Mode; an empty Video Overlay Mode shows a clear **Open Video…** state. Switching modes restores each mode independently.
* **Sources, Thumbnails and Workspace:** The source thumbnail strip is a single horizontally scrollable, collapsible row with no 10-thumbnail limit. Thumbnails are extracted asynchronously on demand for visible positions, cached in memory, written without disk intermediate files, paused during playback, and obsolete jobs are cancelled when loading another video. Preview, thumbnail/transport strip and timeline are adjustable panes with draggable dividers, so the live preview stays prioritised on smaller displays. Media can be dropped anywhere on the application; unsaved project changes prompt to save a `.titlegui` template before replacing the source (distinct from Export Video).
* **Native Resolution Output:** Auto (from source) uses the source's actual dimensions — a 3840×2160 source creates a 3840×2160 title card by default. Presets include HD, Full HD, 2K DCI, 1440p, 4K UHD, 8K UHD, portrait, landscape, square and custom dimensions. Layer geometry, fonts, shadows and branding scale proportionally when changing resolutions; exports composite vector/text/image overlays directly at the target resolution rather than upscaling a 1080p card. Preview resolution remains independent of export resolution.
* **Transitions (Video Mode):** Dedicated collapsible TRANSITIONS section with per-layer In/Out effects: cut, fade, slide in four directions, horizontal wipes, centre wipe, zoom; configurable 0.1–3.0s durations, Linear/Ease In/Ease Out/Ease In-Out curves, Play Preview, live-frame preview, and export support for all layers including quick badge/bar.
* **File Dialogs:** Custom high-contrast dialogs (black filename text on white), first-launch defaults under Home/Pictures/Videos, persistent last-used directory, one-click Home/Desktop/Pictures/Videos/Music/Downloads places, and persistent ★ Add/Remove Folder Bookmarks stored in `~/.config/titlegui/bookmarks.json`.
* **Timed Video Overlays:** Per-layer Start/End or Full-video timing, transitions, a visual timeline of active layers, and **Export Video…** with single-pass `overlay` composition, alpha-aware transitions, source-frame-rate preservation and `-c:a copy` audio. Subtitle layers are kept separate from overlay layers and burned in via ASS when enabled.
* **Optional Local Subtitles:** Import `.srt`, use **Auto-Subtitles (Local Whisper)…** with `faster-whisper`, `openai-whisper`, or a locally installed `whisper-cli` executable and a GGML model downloaded/imported in the **Model Manager** or selected in **Whisper.cpp Setup…**, or edit in the **Subtitle Editor…**. Supplied lyrics can guide spelling and optionally align corrected text while preserving recognised timestamps; discrepancies are flagged and never hidden. Retranscription replaces the existing generated/legacy subtitle track by default, so cues are never silently duplicated. Missing executable and missing GGML model are reported separately; no models are downloaded automatically.
* **Saveable Templates:** `.titlegui` v5 JSON templates store explicit canvas dimensions and subtitle style alongside layer order, deletion state, curve/rotation/timing/transitions, image paths (including applied processed background-removal assets), crop, mask, corner radius, tint, shadow and opacity. Older templates load unchanged and are scaled proportionally from their stored reference canvas when resolution differs.
* **Image & Video Support:** Open images or videos directly, with a 10-frame filmstrip for choosing the best source frame, automatic detection of the actual source dimensions, and native-resolution preview/export.
* **Instant High-Res PNG Export:** Export crisp PNG cover graphics including all custom text and image layers.

---

## Standalone Download (Linux x86_64)

Grab the self-contained executable from the [latest release](https://github.com/stagecraft-uk/titlegui/releases/latest), make it executable and run it:

```bash
chmod +x Titler-1.4.0-linux-x86_64
./Titler-1.4.0-linux-x86_64 [MEDIA]
```

No Python install, Pillow install, font setup, or system FFmpeg is required. The executable bundles a portable Python 3.12 with a standalone-safe Tk runtime, Pillow, TkinterDnD2, Noto Sans fonts, plus static `ffmpeg` and `ffprobe`. It targets glibc 2.17 or newer (for example Ubuntu 16.04+, Debian 9+ and RHEL 7+) and needs a Linux desktop with X11 or XWayland. Custom file dialogs remember the last folder and bookmarks in `~/.config/titlegui/`.

The standalone executable also does not bundle `mpv`; install `mpv` locally for synchronised audio playback in Video Overlay Mode (video preview still plays silently using the wall clock without it).

The standalone executable does **not** bundle AI model weights or optional Python inference dependencies (`onnxruntime`, `numpy`). Models are downloaded or imported on demand from **AI Models…**. For background removal in the standalone, supply a compatible Python binding via **Optional AI dependencies for the standalone** below, or run Titler from source in a Python environment that has `onnxruntime` and `numpy`.

## System Installation (Arch Linux)

For normal Arch Linux use, install against system libraries rather than copying a standalone bundle. A `packaging/PKGBUILD` and `packaging/titler.desktop` are provided. From the repository root:

```bash
git archive --format=tar.gz --prefix=titler-1.4.0/ -o titler-1.4.0.tar.gz HEAD
# include local uncommitted work during development with: tar -czf titler-1.4.0.tar.gz --transform='s,^,titler-1.4.0/,' .
cd packaging && makepkg -si
```

The package installs `/usr/bin/titler`, application source/data under `/usr/lib/titler`, and a desktop launcher. Runtime dependencies are system `python`, `tk`, `python-pillow`, `ffmpeg`, `mpv` and `fontconfig`; optional AI/media packages are listed as optdepends. Source and standalone use the same `titlegui.py` code, `.titlegui` projects and legacy `~/.config/titlegui` / data locations so existing user data remains available. New `TITLER_*` environment variables are accepted alongside legacy `TITLEGUI_*` names.

## Quick Start (from source)

```bash
git clone https://github.com/stagecraft-uk/titlegui.git
cd titlegui
pip install -r requirements.txt
python titlegui.py
```

## System Requirements (from source)

* Python 3.10+
* `ffmpeg` and `ffprobe` installed on `PATH` (for normalising media, preview frames, decoding and exporting video)
* `mpv` installed on `PATH` for audio playback, volume and audio-clock synchronisation in Video Overlay Mode (preview video still plays silently without it)
* Optional system `ffmpeg` on `PATH` (in addition to the required executable used for export): when available on Linux with VAAPI, playback automatically uses hardware-accelerated 4K/8K preview decoding and scaling; the portable bundled FFmpeg remains the fallback and is used for export
* Fontconfig `fc-list` (optional; lists installed font families for custom text layers, otherwise the bundled fallback font is used)
* `tkinterdnd2` (included from `requirements.txt`; enables drag-and-drop when running from source)
* Optional local Whisper backend: `faster-whisper`, `openai-whisper`, or `whisper-cli` plus a local GGML model (only needed for Auto-Subtitles; never auto-downloaded)
* Optional background removal: the Python `onnxruntime` binding with `CPUExecutionProvider`, `numpy`, and a downloaded/imported ONNX segmentation model (never auto-downloaded)

## Local AI Models, Dependencies and Storage

### Model Manager

Open **AI Models…** in the top bar. The manager can download models in the background, resume interrupted downloads, verify SHA-256 checksums, cancel transfers, import existing compatible local files, delete or unregister them, select the active model, and change the model storage folder. A fresh install is never downloaded automatically, and downloaded models are selectable immediately without restarting Titler.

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

Model licenses: Whisper GGML models are MIT (whisper.cpp / OpenAI Whisper); U²-Net/DIS model licensing is Apache-2.0 with redistribution via rembg (MIT). Model weights are not part of Titler releases.

### Optional AI dependencies for the standalone

Background removal runs through the Python `onnxruntime` binding and `numpy`; installing only a native ONNX Runtime shared library (`libonnxruntime.so`, `libonnxruntime.dylib` or `onnxruntime.dll`) is **not** enough. A frozen Titler executable does not embed those optional packages. Provide a directory containing compatible `onnxruntime` and `numpy` packages (matching the standalone's Python 3.12 ABI and CPU architecture) and either:

* place it at `<Titler data dir>/python-deps`, or
* point `TITLEGUI_PYTHON_DEPS` at the directory (one or more paths separated by the platform path separator).

For a normal source checkout, install them in the same Python environment (a virtual environment is recommended).

### Platform notes

**Arch Linux** (source):

```bash
sudo pacman -S ffmpeg mpv tk python-numpy python-onnxruntime
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python titlegui.py
```

**Alpine Linux** (source; `py3-onnxruntime` is in the community repository, use current/edge repositories where needed):

```bash
sudo apk add ffmpeg mpv tk python3 py3-pip py3-pillow py3-numpy py3-onnxruntime
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python titlegui.py
```

**macOS** (source): Homebrew installs on Apple Silicon under `/opt/homebrew` and on Intel under `/usr/local`. Titler checks both `bin` directories for `whisper-cli` and both `lib` directories when diagnosing ONNX Runtime, but the Python `onnxruntime` binding is still required for background removal.

```bash
brew install python ffmpeg mpv whisper-cpp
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

| Platform | Default Titler data directory |
| --- | --- |
| Linux | `$XDG_DATA_HOME/titlegui` or `~/.local/share/titlegui` |
| macOS | `~/Library/Application Support/Titler` |
| Windows | `%LOCALAPPDATA%\Titler` |

Inside it, downloaded/imported managed models resolve to `models/`, applied background-removal assets to `processed/`, and optional frozen dependencies can live in `python-deps/`. Override the model folder with **AI Models… → Model folder** or the `TITLEGUI_MODEL_DIR` environment variable; override the whole data directory with `TITLEGUI_DATA_DIR`. The model manager never downloads automatically at startup.

### Background removal workflow

1. Open an image, add/select an image layer, and expand **BACKGROUND REMOVAL** in its inspector.
2. Choose a model (or click **Manage Models…** to download/import one) and click **Remove Background**. Inference runs in the background on the CPU; Cancel requests cancellation and discards any in-progress output.
3. Use **Preview Original** / **Preview Processed** to compare. **Apply Result** stores the transparent PNG output under `processed/` and links it to the layer; **Restore Original** removes that link. Both support undo/redo.
4. Source alpha is preserved (the generated mask multiplies the source alpha) and output dimensions match the source. Templates saved after Apply retain `processed_path`, so reloaded projects composite the processed asset.

## Video Playback and Multi-Track Timeline (Video Overlay Mode)

1. Open a video and switch to **Video Overlay Mode**.
2. Use the transport bar: **Play/Pause** (or Spacebar), **Stop**, **Prev Frame**, **Next Frame**, **Prev Subtitle**, **Next Subtitle**, **−5s**, **+5s**, timeline clicks, and the volume slider. Position, duration and source frame number are displayed above the timeline.
3. The timeline has independent **Source Video**, **Audio Waveform**, **Titles / Branding**, **Image / Text Overlays** and **Subtitles** tracks. Click a track header to collapse/expand it; click **H** to temporarily hide/show it.
4. Use **Fit**, **Zoom −**, **Zoom +** and pan controls (or mouse wheel/button 4–5) to zoom from full duration down to an individual-frame window. Ruler labels switch to frame numbers at high zoom. Clicking a subtitle cue seeks directly to its cue start; clicking elsewhere on the timeline seeks to that time.
5. Playback streams reduced-resolution preview frames from one continuous FFmpeg process (no per-frame launches during playback), uses VAAPI hardware decode/scaling with system FFmpeg when available, and pauses thumbnail extraction so playback and `mpv` audio remain responsive. Export still uses the original source and target resolution.
6. **Full Screen** (or F11) opens a clean full-screen preview; Escape returns to the editor. `libVLC` was evaluated as an alternative backend as well: the host exposes `libvlc.so.5` but no Python VLC binding, and embedding libVLC would add another native window/overlay compositing layer; the selected design uses FFmpeg hardware decode for video, `mpv` for synchronised audio, and cached Tk/Pillow overlay compositing.

## Subtitle Generation, Editing and Karaoke

Subtitles are held in one dedicated track (`subtitle_layers` in v5 templates), not mixed into the title/overlay layer list. The collapsible **SUBTITLES** section in the left sidebar provides track-wide mode, alignment, position, font, colours, outline, shadow, background opacity, corner radius and horizontal/vertical padding controls; the editor supplies per-cue overrides. Backgrounds are fitted to rendered text with the configured padding and rounded corners. Subtitles never render in Title Card Mode.

1. **Auto-Subtitles (Local Whisper)…** accepts optional supplied lyrics. Leave *Align corrected text to supplied lyrics* off for transcription guidance only; enable it to correct matched words from the supplied lyrics while keeping recognised cue and word timestamps. Missing/supplied discrepancies are flagged in the subtitle table and status.
2. Retranscription replaces the current subtitle track (including legacy subtitle-like timed text detected when loading old templates) rather than appending duplicates.
3. **Subtitle Editor…** opens the table of start/end, recognised text, corrected text, optional word timing and flags. Clicking a row seeks to its start. Buttons add, delete, split (at the playhead or a real word boundary), merge, update, undo and redo. Track-wide style controls cover presentation mode, alignment, position, font family/size, text colour, active/inactive karaoke colours, outline, shadow and background; **Apply to Selected Cue (override)** keeps per-cue overrides when track style changes.
4. Presentation modes are **Line-by-line**, **Phrase-by-phrase** (derived from real word timestamps when present) and **Word-by-word (karaoke)**. Karaoke highlights the actual active word using word timings from Whisper/alignment; gaps are not filled with invented equal durations. Edit the word-timing text area to correct uncertain timings manually.
5. Use **Export .SRT…** for conventional captions, **Export .ASS (Styled / Karaoke)…** for styled/karaoke subtitles, or enable **Burn subtitles into Export Video** to burn the ASS track into the exported MP4.

### Drag-and-drop, WebP and SSH X11

Titler accepts dropped files by content/decoder probing, not only a filename extension list; PNG, JPEG, WebP (including alpha), BMP and TIFF are supported wherever images are loaded or added, alongside MP4/MOV/MKV/WebM/AVI video access through FFmpeg. `file://` URIs, percent-encoded and non-ASCII names, paths with spaces and multiple dropped files are decoded; for multiple files the first accessible media is loaded and the status reports the rest. When Titler runs on another host through SSH X11 forwarding, a path from the local Minimer filesystem is not accessible on Homer: a shared/NFS path that exists on Homer works normally, while a client-only path is rejected with an explicit explanation (no implicit upload or client-side transfer). Copy such files to the remote/shared host first with scp or expose them through a mount. Titler itself never uploads files or uses cloud services.

## Native Resolution and Safe Zones

* **Auto (from source)** uses the source's actual dimensions; for example a 3840×2160 MP4 or image produces a 3840×2160 title card/export by default. Presets cover HD (1280×720), Full HD/16:9 (1920×1080), 2K DCI (2048×1080), 1440p (2560×1440), 4K UHD (3840×2160), 8K UHD (7680×4320), portrait 9:16, square 1:1 and custom dimensions.
* Changing format or loading a legacy template scales layer positions/sizes, fonts, shadows and quick branding proportionally so compositions remain consistent across resolutions. Preview is always resolution-independent; exports render source frames and text/image layers directly at the output size (no 1080p intermediate upscale).
* **Safe zones** is available in every format. It draws title-safe and action-safe rectangles plus optional platform obstruction zones tailored to the aspect ratio: Shorts top/caption/action areas in 9:16, YouTube top controls/caption areas in 16:9, and equivalent square/custom zones. All guides scale proportionally from preview to 4K/8K and are never included in exports.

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

The script pins the static FFmpeg build, builds in `.build/linux-x86_64`, and writes `dist/Titler-<version>-linux-x86_64` plus its `.sha256` checksum.

## Fontconfig and Standalone Compatibility

The source/system installation uses the host Tk and Fontconfig libraries. The standalone build supplies a minimal, parser-compatible Fontconfig file (system font directories plus standard sans-serif/serif/monospace aliases) to Tk's embedded legacy Fontconfig parser, resolving the `48-guessfamily.conf` / `49-sansserif.conf` `xsi:nil` incompatibility without editing or deleting system XML configuration. The source/system installation uses the host Tk/Fontconfig libraries directly; standalone system-font testing confirms no Fontconfig warnings and correct font fallback.

## Hardware Acceleration and Cross-Platform Backends

Playback acceleration is selected at runtime with **Auto / Software / Hardware** in the transport bar. Auto is the default and always falls back to software decoding if a hardware backend is unavailable or fails to initialise; Software forces the baseline path. Platform-specific probing is isolated in the playback backend interface:

- Linux: VAAPI devices are discovered from `/dev/dri/renderD*` (or `TITLER_VAAPI_DEVICE`); QSV is offered when FFmpeg reports it and a render device exists. CUDA/NVDEC is opt-in via `TITLER_PLAYBACK_CUDA=1` and remains unverified on Homer while its GPU is occupied by production rendering.
- macOS: VideoToolbox is selected when FFmpeg reports it. Tested on the Apple Silicon M2 host (`ssh m2`) with Homebrew Python 3.15/Tk 9.1, FFmpeg 9.1 and mpv 0.42: VideoToolbox candidate detected, source playback frame matched the software reference (MAD 0.0), WebP/alpha, DnD and fonts passed.
- Windows: D3D11VA/DXVA2 candidates are probed from FFmpeg capabilities; not yet tested on a Windows host.
- Software decoding is always available and is the correctness baseline; every hardware frame path uses the same exact RGB24 packed frame dimensions as the software path.

The Linux VAAPI path uses `scale_vaapi` followed by `hwdownload,format=nv12,format=rgb24` before padding, so odd preview dimensions and NV12 chroma alignment cannot change the output frame size. The regression suite compares raw continuous-playback frames against software reference frames at matching timestamps for portrait 1088×1920 and odd preview sizes (143×253, 446×253, 450×253), and verifies decoder restart on preview resize.

## Playback / Architecture Notes

Playback uses a persistent continuous FFmpeg preview stream with bounded buffering and a 90 ms coalesced timeline scrub timer, `mpv` as the synchronised audio clock, and cached preview overlay tiles. On Linux, VAAPI hardware decode/scaling is used through system FFmpeg (`/dev/dri/renderD128`) when present, with bundled/system software decode as fallback. Detached and full-screen previews mirror the same rendered preview image; no second decode stream or project is created. `libVLC` (`libvlc.so.5`) is available on Minimer but no Python VLC binding is installed; embedding it was evaluated and not adopted because it would add a separate native window/overlay compositing path while FFmpeg VAAPI + mpv already meets the measured production playback targets.

## License & Credits

Licensed under the [Business Source License 1.1](LICENSE) by AKADATA LIMITED / Stagecraft (`@StageCraft-UK`). Each version becomes GNU GPL-2.0-or-later four years after it is first made publicly available. For alternative licensing arrangements, contact AKADATA LIMITED via [akadata.co.uk](https://www.akadata.co.uk/).

The standalone build bundles third-party components under their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Be true to yourself, love everyone, and go make something wonderful! 🐸🎶

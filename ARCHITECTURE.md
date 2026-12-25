# Titler architecture

Titler is a modular Python application with a Qt 6 (PySide6) desktop shell and native media tools. The original Tk implementation is not used by the new package and is retained only while the Qt feature migration is completed; it is not installed by the new packaging metadata.

## Non-negotiable boundaries

1. **Libraries never depend on the GUI.** `titler.core`, `media`, `playback`, `cache`, `timeline`, `render`, `text`, `subtitles`, `ai`, `mcp` and `export` import no PySide6, tkinter or widget code.
2. **One playback clock.** `titler.playback.PlaybackEngine` drives a single libmpv instance for audio, video and presentation time. There is no separate audio player or independent video decoder clock.
3. **Original media is authoritative.** `titler.export.build_export_command()` rejects non-original `MediaRef` values. Proxies are preview-only cache artefacts.
4. **Native processing by default.** FFmpeg/ffprobe perform probing, proxy encoding and export encoding. libmpv performs decoding, audio output and synchronisation. Pillow performs native C image compositing.
5. **Explicit ownership and typed interfaces.** State, media, render layers, timeline clips, subtitle cues, AI requests and export settings are dataclasses. Cross-component notifications use `EventBus` events.
6. **Optional AI.** AI providers are plug-ins behind `AIProvider`; all edits pass through validated `CommandRegistry` commands with confirmation and undo integration. Titler runs with no provider or network.

## Module map

| Package | Responsibility | Main public API |
| --- | --- | --- |
| `titler/core` | Settings, paths, events, project format, undo/redo | `Settings`, `EventBus`, `Project`, `HistoryManager` |
| `titler/platform` | OS paths, tool discovery, hardware capabilities | `AppPaths`, `discover_capabilities()` |
| `titler/media` | ffprobe metadata, FFmpeg tools, hardware selection, persistent proxies | `probe_media()`, `ProxyManager`, `MediaInfo` |
| `titler/playback` | Unified libmpv audio/video playback and source-time mapping | `PlaybackEngine`, `LibMpvBackend`, `PlaybackFrame` |
| `titler/cache` | Persistent cache namespaces and bounded memory LRU | `CacheStore`, `MemoryLRUCache` |
| `titler/timeline` | Tracks, clips, frame mapping, trim/split/move | `Timeline`, `Track`, `Clip` |
| `titler/render` | Typed render layers, compositing, transitions | `RenderDocument`, `LayerSpec`, `composite_frame()` |
| `titler/text` | Font discovery and curved-text geometry | `discover_fonts()`, `resolve_font()`, `curved_text_points()` |
| `titler/subtitles` | Cue/word models, SRT/WebVTT/ASS | `SubtitleCue`, `parse_srt()`, `to_ass()` |
| `titler/ai` | Providers, capabilities, secure credentials, command tools | `AIProvider`, `AIProviderRegistry`, `CommandRegistry` |
| `titler/mcp` | MCP tool exposure for future agents | `MCPToolServer` |
| `titler/export` | Original-source FFmpeg export, burn-in disabled by default | `build_export_command()`, `run_export()` |
| `titler/ui` | Qt 6 docks, preview, timeline, inspector, subtitles | `TitlerMainWindow`, `run_gui()` |
| `titler/cli` | CLI access to the same libraries | `titler info|proxy|migrate|cache|capabilities` |

## Media, proxies and playback

- `ProxyManager` stores real encoded H.264 proxies under `CacheStore/proxies/<key>/proxy.mp4` with a JSON manifest and persisted frame-time map. The cache key contains the source fingerprint (size, mtime and first/last MiB content hash) plus quality and encoding settings, so changed source media invalidates the entry automatically.
- Proxy dimensions preserve aspect ratio and never upscale. 360p/540p/720p/1080p refer to the short side. Auto selects original for very small media, 720p for 4K/1080p-class media and 540p for 8K-class media.
- Proxies use `-g 12 -keyint_min 12 -sc_threshold 0 -fps_mode passthrough` for short GOPs and timestamp preservation. SRT/VFR mapping is built from actual ffprobe frame timestamps.
- Playback runs libmpv in one process with `vo=libmpv`. The default Qt path uses `MPV_RENDER_API_TYPE_OPENGL` inside a `QOpenGLWidget` (`render_gl` → `mpv_opengl_fbo` default framebuffer), avoiding GPU-to-CPU readback, Python pixel processing, QImage copies and texture uploads. A `MPV_RENDER_API_TYPE_SW` backend (`render`) remains as the software fallback (`TITLER_USE_OPENGL_PREVIEW=0` or automatic fallback on OpenGL init/render failure).
- File generation and probing run in background threads; the Qt GUI only schedules repaints and receives Qt signals.

### Measured on Minimer (Intel N100, Linux x86_64, Mesa Intel ADL-N, libmpv 0.42.0, FFmpeg 9.1, PySide6 6.12.1)

Software render API measurements (before GPU integration):

| Source | Proxy | First generation | Cache reuse | Playback measurement (405x720 / 720x1280 preview) |
| --- | --- | --- | --- | --- |
| `she_i_am_a_young_girl_00004_.mp4`, 1088x1920, 25 fps, 149.8 s | Auto -> 720x1270, GOP 12, 126.4 MB | 35.208 s | 0.122 s | 4.032 s sample, 95 render calls, 94 frame changes, all non-black, 23.56 fps, source position 0.04 -> 4.04 s, 49.7% CPU, 236.4 MB max RSS |
| `bodh-2026-12-22_00002_-4k.mp4`, 2160x3840, 25 fps, 14.76 s | Auto -> 720x1280, GOP 12, 19.0 MB | 6.313 s | not repeated in this run | 4.038 s sample, 88 render calls, 87 frame changes, all non-black, 21.79 fps, source position 0.04 -> 4.00 s, 86.0% CPU, 354.6 MB max RSS |

Qt 6 OpenGL libmpv rendering (`QOpenGLWidget`, default framebuffer, measured through `frameSwapped`; audio null in benchmark; concurrent user `whisper-cli` process was using ~263% CPU and was not disturbed):

| Source | Quality | Sample | Presented frames | Present fps | CPU | Max RSS | Position | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1088x1920 production, 25 fps | Auto proxy 720x1270 | 5.009 s | 129 | 25.75 | 55.9% | 295.3 MB | 5.64 s | Pass — frames change, non-black |
| 2160x3840 production, 25 fps | Auto proxy 720x1280 | 5.033 s | 140 | 27.81 | 51.4% | 297.9 MB | 5.64 s | Pass — frames change, non-black |
| 3840x2160 production, 50 fps | Auto proxy 1280x720 | 5.012 s | 245 | 48.89 | 67.2% | 294.9 MB | 5.08 s | Near target — 2.2% below 50 fps under load |
| 3840x2160 production content transcoded to 60 fps | Auto proxy 1280x720 | 5.004 s / 5.011 s | 136 / 188 | 27.18 / 37.52 | 36.5% / 42.2% | 294.4 / 289.7 MB | 4.98 s | **Not sustained** — requires optimisation/retest on idle machine |

These measurements prove actual GPU-path presented frame changes and source-time progression on Minimer for 1080p-class and 4K portrait production media. They are **not** a substitute for the required multi-minute soak, 8K production media, Windows/NVIDIA checks, or human visual acceptance. 8K synthetic proxy verification (7680x4320 0.24 s test pattern) selected Auto 540p (960x540), generated in 0.66 s and rendered non-black frames through libmpv.

## Project format and migration

- New projects use the documented `titler-project` v1 JSON format in `.titler` files. Project content is separated from Qt interface state.
- `Project.migrate_legacy_project()` / `migrate_legacy_file()` explicitly converts legacy `.titlegui` templates, preserving original layer dictionaries, subtitle style, layer order and asset paths. Original files and media are never modified.
- CLI: `python3 -m titler migrate OLD.titlegui --output NEW.titler`; GUI: **File -> Migrate Legacy Project…**. Legacy `.titlegui` files are never read implicitly.
- All environment overrides now use the `TITLER_` prefix only. New storage locations are `titler` / `Titler`; legacy locations are not used implicitly.

## Verification status

- **Tested on Minimer:** 38 pytest tests covering project migration, events/history, settings/paths, cache eviction, proxy generation/cache invalidation/cancellation, native libmpv audio/video rendering, timeline/clip edits, subtitle formats, Pillow compositing/transitions/curved text, AI command validation/confirmation/MCP session commands, CLI commands, real FFmpeg export, offscreen Qt 6 window/docks/playback, and optional real-media integration when local production media is present. The default headless run reported 37 passed / 1 skipped (the OpenGL test skips without a display); `DISPLAY=:0 QT_QPA_PLATFORM=xcb pytest -q tests/test_gpu_playback.py` passed.
- **Tested on Apple Silicon M2 earlier in this branch history:** legacy build/source tests and media probes; the new PySide6/Qt 6 package has not yet been run on M2.
- **Implemented but unverified:** Windows D3D11VA/DXVA2, NVIDIA NVDEC/NVENC, 8K production media, multi-minute playback soak, full Qt feature parity, optional AI providers with live remote/local models, hardware VAAPI/NVENC/QSV encoding paths, standalone Qt packaging. 60 fps presentation is not yet sustained.
- **License:** GPL-3.0-or-later applied to `LICENSE`, packaging metadata and source SPDX headers; see `docs/LICENSING.md`.

## Running and testing (Arch Linux first)

```bash
sudo pacman -S --needed python pyside6 python-pillow python-numpy ffmpeg mpv fontconfig
# optional AI extras
sudo pacman -S --needed python-onnxruntime python-keyring
python3 -m pytest -q
python3 -m titler --version
python3 -m titler capabilities
python3 -m titler info /path/to/video.mp4
```

System package installation is the primary target. `packaging/PKGBUILD` installs the `titler` package, assets and `/usr/bin/titler`. The obsolete Tk monolithic standalone build script was removed; a PySide6-compatible standalone packaging pass remains a separate optional task so standalone bundling does not dictate internal architecture.

# Licensing review (report only; repository licence unchanged)

Titler is now licensed under **GPL-3.0-or-later** by operator approval. This report records the dependency facts and obligations behind that decision.

## Installed dependency facts (Arch Linux, 2026-12-25)

| Component | Package/version inspected | Declared licence | Use in Titler |
| --- | --- | --- | --- |
| PySide6 | `pyside6 6.12.1-2` | `GPL-3.0-only`, `LGPL-3.0-only`, `LicenseRef-Qt-Commercial`, `Qt-GPL-exception-1.0` | Qt 6 GUI binding; linked into the Python process |
| Shiboken6 | `shiboken6 6.12.1-2` | same Qt/PySide6 terms | PySide6 binding runtime |
| Qt 6 Base | `qt6-base 6.12.1-2` | same Qt/PySide6 terms | Core/Gui/Widgets |
| FFmpeg/ffprobe | `ffmpeg 2:9.1-4` | `GPL-3.0-only` | Separate executables invoked by subprocess for probing, proxy encoding and export |
| libmpv/mpv | `mpv 1:0.42.0-4` (`libmpv.so.2`) | `GPL-2.0-or-later AND LGPL-2.1-or-later` | Dynamically loaded via `ctypes`; owns decoding, audio and playback clock |
| Pillow | `python-pillow 13.0.0-1` | `MIT-CMU` | Image loading/compositing |
| NumPy | `python-numpy 2.5.5-1` | upstream BSD-3-Clause (Arch metadata `custom`) | Optional AI/background-removal tensor operations |
| ONNX Runtime | optional Python package | MIT | Optional background removal |
| keyring | optional Python package | MIT | Optional OS credential storage for AI providers |
| whisper.cpp / faster-whisper / openai-whisper | optional, not installed by Titler | MIT | Optional transcription |

## Obligations and options

- **PySide6 / Qt 6:** Qt is available under LGPLv3, GPLv3 or commercial terms; Qt does **not** require Titler to be GPL. LGPLv3-compliant dynamic linking and distribution is possible with notices, licence text, and the ability to replace the Qt libraries. The installed Arch package is dynamic. PySide6's licence metadata also offers GPL-3.0-only.
- **FFmpeg:** The Arch package is built GPLv3 (`GPL-3.0-only`). Invoking the system `ffmpeg`/`ffprobe` as separate executables does not link FFmpeg into Titler. If a standalone bundles a GPLv3 FFmpeg binary, the bundle must provide GPL notices and corresponding source (the existing `THIRD_PARTY_NOTICES.md` lists FFmpeg source and build provider). A custom LGPL-only FFmpeg build would reduce obligations but is not what Arch or the current standalone use.
- **libmpv:** mpv combines GPL-2.0-or-later and LGPL-2.1-or-later components. The Arch `libmpv.so.2` links against Arch's GPLv3 FFmpeg libraries. Dynamic loading is via `ctypes`, but if a distributed binary is used with this GPLv3 libmpv build, the combined distribution should be GPLv3-compatible. The LGPL portions remain available under LGPLv2.1+.
- **Pillow / NumPy / ONNX Runtime / keyring:** permissive MIT/BSD-style terms; include notices if redistributed.
- **Packaging tools:** PyInstaller is GPL-2.0-or-later with a bootloader exception; it is a build tool, not runtime application code.

## Recommendation (not yet applied)

**Recommend GPL-3.0-or-later** if Titler continues to use system libmpv linked to GPLv3 FFmpeg and/or bundles GPLv3 FFmpeg. It is the simplest licence that is clearly compatible with the actual dependency stack while preserving the user's option to build a separate LGPL-only system.

**MIT would only be advisable if all GPL components are kept strictly as separate executables and never bundled or linked** (using an LGPL build of libmpv/Qt and a non-GPL FFmpeg), with full dependency notices. Under the current Arch and standalone reality, MIT is higher risk without changing those components.

The repository `LICENSE`, packaging metadata, README and source SPDX headers now declare GPL-3.0-or-later. Third-party notices are preserved in `THIRD_PARTY_NOTICES.md` and `assets/fonts/OFL.txt`.

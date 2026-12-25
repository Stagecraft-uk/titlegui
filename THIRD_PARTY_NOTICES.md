# Titler third-party notices

Titler itself is currently licensed under the Business Source License 1.1; see
[`LICENSE`](LICENSE). Licensing review and recommendations are in
[`docs/LICENSING.md`](docs/LICENSING.md).

## PySide6 / Qt 6

- Package: PySide6 / Qt 6 (QtCore, QtGui, QtWidgets)
- Licence options: LGPL-3.0-only, GPL-3.0-only, Qt Commercial (Qt GPL exception applies)
- Upstream: https://doc.qt.io/qt-6/ and https://doc.qt.io/qtforpython-6/
- System package used on Arch Linux: `pyside6` (Qt 6 shared libraries are dynamically linked)

## FFmpeg and ffprobe

- System package inspected: `ffmpeg 9.1` on Arch Linux, declared `GPL-3.0-only`
- Used as separate executables for probing, persistent proxy generation and export encoding
- Upstream: https://ffmpeg.org/ (source and build details at the distribution package level)
- If a standalone bundle includes FFmpeg, include its GPL notice and corresponding source offer
- The earlier bundled static build metadata (7.0.2, GPLv3) remains documented in git history; the new Qt architecture does not require bundling FFmpeg

## libmpv / mpv

- System package inspected: `mpv 0.42.0` (`libmpv.so.2`), declared `GPL-2.0-or-later AND LGPL-2.1-or-later`
- Loaded dynamically with `ctypes` for unified audio/video decoding and playback
- Upstream: https://mpv.io/ and https://github.com/mpv-player/mpv

## Pillow

- Licence: HPND / MIT-CMU
- Upstream: https://python-pillow.org/

## Optional Python dependencies (not bundled)

- NumPy: BSD-3-Clause — https://numpy.org
- ONNX Runtime: MIT — https://github.com/microsoft/onnxruntime
- keyring: MIT — https://github.com/jaraco/keyring
- faster-whisper / openai-whisper: MIT
- whisper.cpp: MIT — https://github.com/ggerganov/whisper.cpp
- AI model weights are never bundled; users obtain them separately

## Fonts

- Noto Sans: SIL Open Font License 1.1 (`assets/fonts/OFL.txt`)
- Upstream: https://github.com/notofonts/noto-fonts

## Legacy Tk implementation reference

The transitional `titlegui.py` file in this branch is not part of the new `titler` package or installed entry point. The packaged Qt application does not require Tcl/Tk or TkinterDnD2. TkinterDnD2 0.7.0 (MIT) and Tcl/Tk notices from earlier releases remain in git history and `packaging/LICENSE-tkinterdnd2.txt` until the legacy file is removed after feature parity.

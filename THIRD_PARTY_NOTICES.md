# TitleGUI third-party notices

TitleGUI itself is licensed under the Business Source License 1.1; see
[`LICENSE`](LICENSE). These notices cover components bundled inside the
standalone Linux release executable.

## Noto Sans fonts

- Files: `assets/fonts/NotoSans-Regular.ttf`, `NotoSans-Bold.ttf`,
  `NotoSans-Italic.ttf`, `NotoSans-BoldItalic.ttf`
- Copyright 2018 The Noto Project Authors (github.com/googlei18n/noto-fonts)
- License: SIL Open Font License 1.1 — full text in `assets/fonts/OFL.txt`
- Source: https://github.com/notofonts/noto-fonts

## FFmpeg

- Version: 7.0.2 static build for Linux x86_64
- Build provider: https://johnvansickle.com/ffmpeg/
- License: GNU General Public License version 3 (GPLv3) — full text in
  `packaging/GPL-3.0.txt`
- Corresponding source code: https://ffmpeg.org/releases/ffmpeg-7.0.2.tar.xz
- Build details and library versions: https://johnvansickle.com/ffmpeg/ and
  the `readme.txt` from the provider's release archive. The provider's build
  configuration is reproduced in the upstream release information.

The standalone executable invokes the bundled `ffmpeg` and `ffprobe`
executables for image normalisation and video frame extraction. They remain
separate executable programs bundled alongside TitleGUI.

## TkinterDnD2 / tkdnd

- TkinterDnD2 0.7.0 wraps the tkdnd Tk extension for native drag-and-drop.
- License: MIT (wrapper) — full text in `packaging/LICENSE-tkinterdnd2.txt`
- Upstream: https://github.com/Eliav2/tkinterdnd2 and
  https://github.com/petasis/tkdnd

## Downloadable AI models and optional runtimes (not bundled)

TitleGUI does not bundle model weights or the optional Python inference
packages. When downloaded or imported by the user, the following upstream
licenses apply:

- Whisper.cpp / OpenAI Whisper GGML models: MIT License.
  Upstream: https://github.com/ggerganov/whisper.cpp and
  https://huggingface.co/ggerganov/whisper.cpp
- U-2-Net, U-2-Net Human Segmentation, U-2-NetP and DIS / IS-Net ONNX models:
  Apache License 2.0. The ONNX redistributions are fetched from rembg's
  release assets, which are provided under the MIT License.
  Upstream: https://github.com/xuebinqin/U-2-Net,
  https://github.com/xuebinqin/DIS and https://github.com/danielgatis/rembg
- Optional `onnxruntime` Python binding: MIT License.
  Upstream: https://github.com/microsoft/onnxruntime
- Optional `numpy`: BSD-3-Clause License. Upstream: https://numpy.org
- Optional `faster-whisper` and `openai-whisper`: MIT License, used only if
  the user installs them for the alternative Python transcription backends.
- Optional `whisper-cli` executable: MIT License, used only if the user
  installs/builds whisper.cpp locally.

Users are responsible for reviewing the upstream license files before
redistributing downloaded model files.

## Python, Tcl/Tk and Pillow

The standalone executable includes a portable Python 3.12 runtime, Tcl/Tk 9.0
and Pillow 10.4.0 to run the graphical application. The Python runtime is the
`python-build-standalone` distribution from Astral:
https://github.com/astral-sh/python-build-standalone

- Python: PSF License Agreement — https://docs.python.org/3/license.html
- Tcl/Tk: Tcl/Tk License — https://www.tcl-lang.org/software/tcltk/license.html
- Pillow: HPND License — https://python-pillow.org/HPND/

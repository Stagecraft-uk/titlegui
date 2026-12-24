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

## Python, Tcl/Tk and Pillow

The standalone executable includes a portable Python 3.12 runtime, Tcl/Tk 9.0
and Pillow 10.4.0 to run the graphical application. The Python runtime is the
`python-build-standalone` distribution from Astral:
https://github.com/astral-sh/python-build-standalone

- Python: PSF License Agreement — https://docs.python.org/3/license.html
- Tcl/Tk: Tcl/Tk License — https://www.tcl-lang.org/software/tcltk/license.html
- Pillow: HPND License — https://python-pillow.org/HPND/

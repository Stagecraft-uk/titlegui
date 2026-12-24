# TitleGUI — Image & Video Titler 🎬✨

**An interactive drag-and-drop image and video title card generator inspired by classic Amiga Video Titler.**

Built in Havant, England for **Stagecraft (`@StageCraft-UK`)** / **AKADATA LIMITED** and gifted to the creator community for Christmas 2026: *Happy Christmas and Happy Humbug to all—now you can make your own titles for your own videos!*

---

## Features

* **Interactive Live Canvas:** Drag the top badge anywhere on screen, resize with corner handles, and slide the lower-third title banner smoothly up and down with real-time preview.
* **Image & Video Support:** Open any `.png` / `.jpg` image or `.mp4` / `.mkv` / `.mov` video directly—automatically extracting a 10-frame filmstrip so you can pick the sharpest frame in one click.
* **Auto Aspect Detection (`9:16` & `16:9`):** Automatically detects vertical YouTube Shorts (`1080 × 1920`) or widescreen (`1920 × 1080`) outputs and scales 4K source footage cleanly.
* **Full Typography & Box Controls:** Customize badge text, title, subtitle, font sizes, border thickness, padding, alignment (`Left`, `Center`, `Right`), colours, and background opacity—plus one-click **Fit text to box**.
* **Instant High-Res PNG Export:** Exports crisp PNG cover graphics ready for YouTube Shorts, YouTube thumbnails, and video overlays.

---

## Quick Start

```bash
git clone https://github.com/stagecraft-uk/titlegui.git
cd titlegui
pip install -r requirements.txt
python titlegui.py
```

## System Requirements

* Python 3.10+
* `ffmpeg` installed on `PATH` (for extracting filmstrip frames from video files)

## License & Credits

Licensed under the [Business Source License 1.1](LICENSE) by AKADATA LIMITED / Stagecraft (`@StageCraft-UK`). Each version becomes GNU GPL-2.0-or-later four years after it is first made publicly available. For alternative licensing arrangements, contact AKADATA LIMITED via [akadata.co.uk](https://www.akadata.co.uk/).

Be true to yourself, love everyone, and go make something wonderful! 🐸🎶

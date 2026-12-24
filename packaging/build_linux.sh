#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${PYTHON:-python3}"
BUILD_ROOT="${TITLEGUI_BUILD_ROOT:-$ROOT/.build/linux-x86_64}"
FFMPEG_VERSION="7.0.2"
FFMPEG_URL="https://johnvansickle.com/ffmpeg/releases/ffmpeg-${FFMPEG_VERSION}-amd64-static.tar.xz"
FFMPEG_SHA256="${FFMPEG_SHA256:-abda8d77ce8309141f83ab8edf0596834087c52467f6badf376a6a2a4c87cf67}"
PYINSTALLER_VERSION="6.22.3"

if [[ "$(uname -s)" != "Linux" || "$(uname -m)" != "x86_64" ]]; then
    echo "This build script targets Linux x86_64." >&2
    exit 1
fi

VERSION="$("$PYTHON" - "$ROOT/titlegui.py" <<'PY'
import ast
import sys
module = ast.parse(open(sys.argv[1], encoding="utf-8").read())
for node in module.body:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == "__version__":
                print(ast.literal_eval(node.value))
                raise SystemExit(0)
raise SystemExit("__version__ not found")
PY
)"

mkdir -p "$BUILD_ROOT/downloads" "$BUILD_ROOT/ffmpeg" "$BUILD_ROOT/dist"
ARCHIVE="$BUILD_ROOT/downloads/ffmpeg-${FFMPEG_VERSION}-amd64-static.tar.xz"

if [[ ! -f "$ARCHIVE" ]]; then
    curl -fL --retry 3 --output "$ARCHIVE" "$FFMPEG_URL"
fi
printf '%s  %s\n' "$FFMPEG_SHA256" "$ARCHIVE" | sha256sum --check -

if [[ ! -x "$BUILD_ROOT/ffmpeg/ffmpeg" || ! -x "$BUILD_ROOT/ffmpeg/ffprobe" ]]; then
    tar -xJf "$ARCHIVE" -C "$BUILD_ROOT/ffmpeg" --strip-components=1
fi

if [[ ! -x "$BUILD_ROOT/venv/bin/python" ]]; then
    "$PYTHON" -m venv "$BUILD_ROOT/venv"
fi
"$BUILD_ROOT/venv/bin/python" -m pip install --quiet --upgrade pip
"$BUILD_ROOT/venv/bin/python" -m pip install --quiet \
    -r "$ROOT/requirements.txt" "pyinstaller==$PYINSTALLER_VERSION"

ARGS=(
    --noconfirm
    --clean
    --onefile
    --name titlegui
    --hidden-import PIL._tkinter_finder
    --add-binary "$BUILD_ROOT/ffmpeg/ffmpeg:."
    --add-binary "$BUILD_ROOT/ffmpeg/ffprobe:."
    --add-data "$BUILD_ROOT/ffmpeg/readme.txt:licenses"
    --add-data "$ROOT/assets/titlegui.png:assets"
    --add-data "$ROOT/assets/fonts/NotoSans-Regular.ttf:fonts"
    --add-data "$ROOT/assets/fonts/NotoSans-Bold.ttf:fonts"
    --add-data "$ROOT/assets/fonts/NotoSans-Italic.ttf:fonts"
    --add-data "$ROOT/assets/fonts/NotoSans-BoldItalic.ttf:fonts"
    --add-data "$ROOT/assets/fonts/OFL.txt:licenses"
    --add-data "$ROOT/packaging/GPL-3.0.txt:licenses"
    --add-data "$ROOT/THIRD_PARTY_NOTICES.md:licenses"
    --add-data "$ROOT/LICENSE:licenses"
    --distpath "$BUILD_ROOT/dist"
    --workpath "$BUILD_ROOT/work"
    --specpath "$BUILD_ROOT"
    "$ROOT/titlegui.py"
)

"$BUILD_ROOT/venv/bin/pyinstaller" "${ARGS[@]}"

mkdir -p "$ROOT/dist"
OUTPUT="$ROOT/dist/TitleGUI-${VERSION}-linux-x86_64"
install -m 755 "$BUILD_ROOT/dist/titlegui" "$OUTPUT"
(
    cd "$ROOT/dist"
    sha256sum "$(basename "$OUTPUT")" > "$(basename "$OUTPUT").sha256"
)
"$OUTPUT" --version
ls -lh "$OUTPUT" "$OUTPUT.sha256"

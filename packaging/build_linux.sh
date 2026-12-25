#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_ROOT="${TITLEGUI_BUILD_ROOT:-$ROOT/.build/linux-x86_64}"

FFMPEG_VERSION="7.0.2"
FFMPEG_URL="https://johnvansickle.com/ffmpeg/releases/ffmpeg-${FFMPEG_VERSION}-amd64-static.tar.xz"
FFMPEG_SHA256="abda8d77ce8309141f83ab8edf0596834087c52467f6badf376a6a2a4c87cf67"

PORTABLE_PYTHON_VERSION="3.12.16"
PORTABLE_PYTHON_RELEASE="20261215"
PORTABLE_PYTHON_URL="https://github.com/astral-sh/python-build-standalone/releases/download/${PORTABLE_PYTHON_RELEASE}/cpython-${PORTABLE_PYTHON_VERSION}+${PORTABLE_PYTHON_RELEASE}-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz"
PORTABLE_PYTHON_SHA256="482ab7e324d42b0701f9ae88a8a86e9591b84a9a89d69e91d760796474609aad"

PILLOW_VERSION="10.4.0"
PILLOW_WHEEL_NAME="pillow-${PILLOW_VERSION}-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl"
PILLOW_WHEEL_SHA256="bf2342ac639c4cf38799a44950bbc2dfcb685f052b9e262f446482afaf4bffca"

PYINSTALLER_VERSION="6.22.3"

if [[ "$(uname -s)" != "Linux" || "$(uname -m)" != "x86_64" ]]; then
    echo "This build script targets Linux x86_64." >&2
    exit 1
fi

VERSION="$(python3 - "$ROOT/titlegui.py" <<'PY'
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

mkdir -p "$BUILD_ROOT/downloads" "$BUILD_ROOT/ffmpeg" "$BUILD_ROOT/portable-python" "$BUILD_ROOT/dist"

ARCHIVE="$BUILD_ROOT/downloads/ffmpeg-${FFMPEG_VERSION}-amd64-static.tar.xz"
if [[ ! -f "$ARCHIVE" ]]; then
    curl -fL --retry 3 --output "$ARCHIVE" "$FFMPEG_URL"
fi
printf '%s  %s\n' "$FFMPEG_SHA256" "$ARCHIVE" | sha256sum --check -

if [[ ! -x "$BUILD_ROOT/ffmpeg/ffmpeg" || ! -x "$BUILD_ROOT/ffmpeg/ffprobe" ]]; then
    tar -xJf "$ARCHIVE" -C "$BUILD_ROOT/ffmpeg" --strip-components=1
fi

PYTHON_ARCHIVE="$BUILD_ROOT/downloads/cpython-${PORTABLE_PYTHON_VERSION}-${PORTABLE_PYTHON_RELEASE}-x86_64-linux-gnu-install_only_stripped.tar.gz"
if [[ ! -f "$PYTHON_ARCHIVE" ]]; then
    curl -fL --retry 3 --output "$PYTHON_ARCHIVE" "$PORTABLE_PYTHON_URL"
fi
printf '%s  %s\n' "$PORTABLE_PYTHON_SHA256" "$PYTHON_ARCHIVE" | sha256sum --check -

PYTHON_MARKER="$BUILD_ROOT/portable-python/.runtime-version"
WANTED_PYTHON="${PORTABLE_PYTHON_VERSION}-${PORTABLE_PYTHON_RELEASE}"
if [[ ! -x "$BUILD_ROOT/portable-python/bin/python3.12" || "$(cat "$PYTHON_MARKER" 2>/dev/null || true)" != "$WANTED_PYTHON" ]]; then
    rm -rf "$BUILD_ROOT/portable-python"
    mkdir -p "$BUILD_ROOT/portable-python"
    tar -xzf "$PYTHON_ARCHIVE" -C "$BUILD_ROOT/portable-python" --strip-components=1
    printf '%s' "$WANTED_PYTHON" > "$PYTHON_MARKER"
fi

WHEEL_DIR="$BUILD_ROOT/downloads/pillow-${PILLOW_VERSION}"
mkdir -p "$WHEEL_DIR"
PILLOW_WHEEL="$WHEEL_DIR/$PILLOW_WHEEL_NAME"
if [[ ! -f "$PILLOW_WHEEL" ]]; then
    "$BUILD_ROOT/portable-python/bin/python3.12" -m pip download \
        --quiet \
        --only-binary=:all: \
        --no-deps \
        --platform manylinux2014_x86_64 \
        --python-version 3.12 \
        --implementation cp \
        --abi cp312 \
        --dest "$WHEEL_DIR" \
        "Pillow==$PILLOW_VERSION"
fi
printf '%s  %s\n' "$PILLOW_WHEEL_SHA256" "$PILLOW_WHEEL" | sha256sum --check -

VENV="$BUILD_ROOT/venv-portable"
rm -rf "$VENV"
"$BUILD_ROOT/portable-python/bin/python3.12" -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet --no-deps "$PILLOW_WHEEL"
"$VENV/bin/python" -m pip install --quiet "pyinstaller==$PYINSTALLER_VERSION" "tkinterdnd2==0.7.0"

ARGS=(
    --noconfirm
    --clean
    --onefile
    --name titler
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
    --add-data "$ROOT/packaging/LICENSE-tkinterdnd2.txt:licenses"
    --add-data "$ROOT/THIRD_PARTY_NOTICES.md:licenses"
    --add-data "$ROOT/LICENSE:licenses"
    --distpath "$BUILD_ROOT/dist"
    --workpath "$BUILD_ROOT/work"
    --specpath "$BUILD_ROOT"
    "$ROOT/titlegui.py"
)

"$VENV/bin/pyinstaller" "${ARGS[@]}"

mkdir -p "$ROOT/dist"
OUTPUT="$ROOT/dist/Titler-${VERSION}-linux-x86_64"
install -m 755 "$BUILD_ROOT/dist/titler" "$OUTPUT"
(
    cd "$ROOT/dist"
    sha256sum "$(basename "$OUTPUT")" > "$(basename "$OUTPUT").sha256"
)
"$OUTPUT" --version
ls -lh "$OUTPUT" "$OUTPUT.sha256"

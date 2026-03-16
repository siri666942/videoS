#!/usr/bin/env bash
# 从源图生成 Windows/macOS 图标
# 用法: ./scripts/prepare-icon.sh [源图路径]
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${1:-$ROOT/src-tauri/app-icon.png}"
DEST="$ROOT/src-tauri/app-icon.png"

if [[ ! -f "$SRC" ]]; then
    echo "源图不存在: $SRC"
    echo "用法: ./scripts/prepare-icon.sh [path/to/your-icon.png|jpg]"
    exit 1
fi

ext="${SRC##*.}"
if [[ "$ext" =~ ^(jpg|jpeg)$ ]]; then
    echo "转换 JPG 为正方形 PNG..."
    python3 -c '
import sys
from PIL import Image
src, dest = sys.argv[1], sys.argv[2]
img = Image.open(src).convert("RGBA")
w, h = img.size
s = min(w, h)
img = img.crop(((w-s)//2, (h-s)//2, (w+s)//2, (h+s)//2))
img = img.resize((1024, 1024))
img.save(dest, "PNG")
' "$SRC" "$DEST"
elif [[ "$SRC" != "$DEST" ]]; then
    cp "$SRC" "$DEST"
fi

echo "生成 icon.ico / icon.icns ..."
cd "$ROOT"
npx tauri icon src-tauri/app-icon.png
echo "完成"

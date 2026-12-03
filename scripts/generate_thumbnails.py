#!/usr/bin/env python3
"""Make web-sized images for an artwork folder.

    python3 scripts/generate_thumbnails.py everything/Ghosts

Takes the first image it finds in the folder (your camera file, a screenshot,
whatever) and writes three files next to it:

    image.jpg        1200px wide — the one shown on the artwork page
    image-thumb.jpg   600px wide — the one shown on the gallery grid
    image.webp       1200px wide — smaller, used by browsers that support it

Uses Pillow if it is installed, otherwise ffmpeg. You almost certainly already
have one of them; if not, `brew install ffmpeg`.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

SOURCE_EXTS = ("*.png", "*.jpg", "*.jpeg", "*.JPG", "*.JPEG", "*.PNG",
               "*.tif", "*.tiff", "*.heic", "*.webp")

# Files this script writes — never treat one as the source image.
OUTPUTS = {"image.jpg", "image-thumb.jpg", "image.webp"}


def find_source_image(folder: Path):
    candidates = []
    for pattern in SOURCE_EXTS:
        for path in folder.glob(pattern):
            if path.name not in OUTPUTS:
                candidates.append(path)
    if not candidates:
        return None
    # Biggest file is almost always the original.
    return max(set(candidates), key=lambda p: p.stat().st_size)


# ------------------------------------------------------------- backends ---

def convert_pillow(src: Path, out: Path, max_width: int, quality: int, webp: bool):
    from PIL import Image

    img = Image.open(src)
    if img.mode in ("RGBA", "LA"):
        flat = Image.new("RGB", img.size, (0, 0, 0))
        flat.paste(img, mask=img.split()[-1])
        img = flat
    else:
        img = img.convert("RGB")

    w, h = img.size
    if w > max_width:
        img = img.resize((max_width, round(max_width * h / w)), Image.LANCZOS)

    if webp:
        img.save(out, "WEBP", quality=quality, method=6)
    else:
        img.save(out, "JPEG", quality=quality, optimize=True)


def convert_ffmpeg(src: Path, out: Path, max_width: int, quality: int, webp: bool):
    # Never upscale: scale only when the source is wider than max_width.
    scale = f"scale='min({max_width},iw)':-2:flags=lanczos"
    args = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-frames:v", "1"]
    if webp:
        args += ["-vf", scale, "-c:v", "libwebp", "-quality", str(quality)]
    else:
        # Flatten transparency onto black, to match the site background.
        qv = max(2, min(31, round(31 - (quality / 100) * 29)))  # 2 best, 31 worst
        args += ["-vf", f"{scale},format=yuvj420p", "-q:v", str(qv)]
    args.append(str(out))
    subprocess.run(args, check=True)


def pick_backend():
    try:
        import PIL  # noqa: F401
        return convert_pillow, "Pillow"
    except ImportError:
        pass
    if shutil.which("ffmpeg"):
        return convert_ffmpeg, "ffmpeg"
    sys.exit("Need either Pillow (pip install Pillow) or ffmpeg (brew install ffmpeg).")


# ----------------------------------------------------------------- main ---

def main() -> int:
    if len(sys.argv) < 2:
        sys.exit("Usage: python3 scripts/generate_thumbnails.py <artwork folder>")

    folder = Path(sys.argv[1])
    if not folder.is_dir():
        sys.exit(f"Folder not found: {folder}")

    src = find_source_image(folder)
    if not src:
        sys.exit(f"No source image in {folder}. Drop a photo or screenshot in there first.")

    convert, backend = pick_backend()
    print(f"Source: {src.name}  (using {backend})")

    jobs = [
        (folder / "image.jpg", 1200, 85, False),
        (folder / "image-thumb.jpg", 600, 80, False),
        (folder / "image.webp", 1200, 80, True),
    ]
    for out, width, quality, webp in jobs:
        convert(src, out, width, quality, webp)
        print(f"  wrote {out.name}  ({out.stat().st_size // 1024} KB)")

    print("\nNow point works.json at this folder and run: python3 scripts/build.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

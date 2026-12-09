"""
Shrink and convert photos for websites and e-mail, all at once.

Usage:
    python resize_images.py <input_folder> <output_folder> [--max 1600] [--format webp] [--quality 82]

Every .jpg, .jpeg, .png and .webp in the input folder is:
  - turned the right way up (phones store rotation separately),
  - shrunk so the longer side is at most --max pixels (never enlarged),
  - saved into the output folder as JPEG, PNG or WebP.
The originals are never changed. At the end you see how much space was saved.

Requires: pip install pillow
"""
import argparse
from pathlib import Path

from PIL import Image, ImageOps

EXT = {".jpg", ".jpeg", ".png", ".webp"}


def convert(src: Path, dst_dir: Path, max_side: int, fmt: str, quality: int) -> tuple[int, int]:
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        im.thumbnail((max_side, max_side))
        if fmt in ("jpeg", "jpg") and im.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", im.size, "white")
            bg.paste(im.convert("RGBA"), mask=im.convert("RGBA").split()[-1])
            im = bg
        ext = "jpg" if fmt in ("jpeg", "jpg") else fmt
        out = dst_dir / f"{src.stem}.{ext}"
        save_fmt = "JPEG" if ext == "jpg" else fmt.upper()
        opts = {"optimize": True}
        if save_fmt in ("JPEG", "WEBP"):
            opts["quality"] = quality
        im.save(out, save_fmt, **opts)
    return src.stat().st_size, out.stat().st_size


def main() -> None:
    ap = argparse.ArgumentParser(description="Shrink and convert photos for the web.")
    ap.add_argument("input_folder")
    ap.add_argument("output_folder")
    ap.add_argument("--max", type=int, default=1600, help="longest side in pixels (default 1600)")
    ap.add_argument("--format", default="webp", choices=["webp", "jpeg", "png"])
    ap.add_argument("--quality", type=int, default=82, help="1-100 for JPEG/WebP (default 82)")
    args = ap.parse_args()

    src_dir, dst_dir = Path(args.input_folder), Path(args.output_folder)
    if src_dir.resolve() == dst_dir.resolve():
        raise SystemExit("Choose a different output folder, so the originals stay untouched.")
    dst_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in src_dir.iterdir() if p.suffix.lower() in EXT)
    if not files:
        raise SystemExit(f"No images found in {src_dir}")
    before = after = 0
    for f in files:
        try:
            b, a = convert(f, dst_dir, args.max, args.format, args.quality)
        except Exception as e:  # a broken file should not stop the rest
            print(f"  skipped {f.name}: {e}")
            continue
        before += b
        after += a
        print(f"  {f.name}: {b // 1024} KB -> {a // 1024} KB")
    if before:
        print(f"Done: {before / 1e6:.1f} MB -> {after / 1e6:.1f} MB ({(1 - after / before) * 100:.0f}% smaller)")


if __name__ == "__main__":
    main()

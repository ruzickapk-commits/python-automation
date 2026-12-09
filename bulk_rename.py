"""
Bulk rename files in a folder: add a prefix, number them, change the text,
or sort photos by the date they were taken.

Usage examples:
    python bulk_rename.py photos --prefix "holiday_" --number
    python bulk_rename.py docs --replace "draft" "final"
    python bulk_rename.py photos --by-date
    python bulk_rename.py photos --prefix "img_" --number --dry-run

--dry-run only shows what would happen, without renaming anything.
--by-date names photos like 2026-07-14_001.jpg (uses the file's
modification date; install Pillow to use the real photo date from EXIF).
"""
import argparse
from datetime import datetime
from pathlib import Path


def photo_date(path: Path) -> datetime:
    try:
        from PIL import Image  # optional
        exif = Image.open(path).getexif()
        raw = exif.get(36867) or exif.get(306)  # DateTimeOriginal / DateTime
        if raw:
            return datetime.strptime(str(raw), "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    return datetime.fromtimestamp(path.stat().st_mtime)


def plan(files, args):
    if args.by_date:
        files = sorted(files, key=photo_date)
    new_names = []
    for i, f in enumerate(files, start=1):
        stem = f.stem
        if args.replace:
            stem = stem.replace(args.replace[0], args.replace[1])
        if args.by_date:
            stem = f"{photo_date(f):%Y-%m-%d}_{i:03d}"
        elif args.number:
            stem = f"{i:03d}" if not args.keep_name else f"{i:03d}_{stem}"
        new_names.append(f.with_name(f"{args.prefix}{stem}{f.suffix.lower()}"))
    return list(zip(files, new_names))


def main() -> None:
    ap = argparse.ArgumentParser(description="Bulk rename files in a folder.")
    ap.add_argument("folder")
    ap.add_argument("--prefix", default="")
    ap.add_argument("--number", action="store_true", help="number the files 001, 002, ...")
    ap.add_argument("--keep-name", action="store_true", help="with --number, keep the old name after the number")
    ap.add_argument("--replace", nargs=2, metavar=("OLD", "NEW"))
    ap.add_argument("--by-date", action="store_true", help="name photos by date taken")
    ap.add_argument("--ext", help="only files with this extension, e.g. .jpg")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    folder = Path(args.folder)
    files = sorted(p for p in folder.iterdir() if p.is_file()
                   and (not args.ext or p.suffix.lower() == args.ext.lower()))
    pairs = [(a, b) for a, b in plan(files, args) if a != b]
    taken = {b for _, b in pairs}
    if len(taken) != len(pairs):
        raise SystemExit("Two files would get the same name - add --number.")

    # rename in two steps so names can be swapped safely
    temp = []
    for i, (old, new) in enumerate(pairs):
        print(f"{old.name}  ->  {new.name}")
        if not args.dry_run:
            t = old.with_name(f".__tmp_{i}{old.suffix}")
            old.rename(t)
            temp.append((t, new))
    for t, new in temp:
        if new.exists():
            raise SystemExit(f"{new.name} already exists, stopped.")
        t.rename(new)
    print(("Would rename" if args.dry_run else "Renamed"), len(pairs), "files.")


if __name__ == "__main__":
    main()

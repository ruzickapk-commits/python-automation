"""
Merge many Excel / CSV files into one spreadsheet.

Usage:
    python merge_spreadsheets.py <input_folder> <output.xlsx>

Every .xlsx, .xls and .csv file in the folder is read, a column "source_file"
is added so you can see where each row came from, and everything is saved
into one Excel file. Columns with the same name are lined up automatically.

Requires: pip install pandas openpyxl
"""
import sys
from pathlib import Path

import pandas as pd


def read_any(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        # try the common separators (comma, semicolon)
        for sep in (",", ";"):
            df = pd.read_csv(path, sep=sep, encoding="utf-8-sig")
            if df.shape[1] > 1:
                return df
        return df
    return pd.read_excel(path)


def merge_folder(folder: Path) -> pd.DataFrame:
    files = sorted(p for p in folder.iterdir()
                   if p.suffix.lower() in (".xlsx", ".xls", ".csv") and not p.name.startswith("~$"))
    if not files:
        raise SystemExit(f"No Excel or CSV files found in {folder}")
    frames = []
    for f in files:
        df = read_any(f)
        df.columns = [str(c).strip() for c in df.columns]
        df.insert(0, "source_file", f.name)
        frames.append(df)
        print(f"  read {f.name}: {len(df)} rows")
    return pd.concat(frames, ignore_index=True, sort=False)


def main() -> None:
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    folder, out = Path(sys.argv[1]), Path(sys.argv[2])
    merged = merge_folder(folder)
    merged.to_excel(out, index=False)
    print(f"Done: {len(merged)} rows saved to {out}")


if __name__ == "__main__":
    main()

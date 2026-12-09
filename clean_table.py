"""
Clean a messy Excel or CSV table in one go.

Usage:
    python clean_table.py messy.xlsx clean.xlsx
    python clean_table.py contacts.csv clean.csv --dedupe-on email
    python clean_table.py data.xlsx clean.xlsx --phone-prefix +420 --date-format %d.%m.%Y

What it does:
  - removes empty rows and columns,
  - trims extra spaces in every text cell and in column names,
  - writes e-mails in lower case,
  - unifies phone numbers (e.g. "602 123 456", "00420602123456" -> "+420 602 123 456"),
  - unifies dates in columns whose name contains "date" or "datum",
  - removes duplicate rows (or duplicates by chosen columns with --dedupe-on),
  - prints a short report of what was changed.

Requires: pip install pandas openpyxl
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd


def read_any(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        for sep in (",", ";", "\t"):
            df = pd.read_csv(path, sep=sep, dtype=str, encoding="utf-8-sig", keep_default_na=False)
            if df.shape[1] > 1:
                return df
        return df
    return pd.read_excel(path, dtype=str).fillna("")


def write_any(df: pd.DataFrame, path: Path) -> None:
    if path.suffix.lower() == ".csv":
        df.to_csv(path, index=False, encoding="utf-8-sig")
    else:
        df.to_excel(path, index=False)


def clean_phone(value: str, prefix: str) -> str:
    digits = re.sub(r"\D", "", value)
    if not digits:
        return value
    code = prefix.lstrip("+")
    if digits.startswith("00"):
        digits = digits[2:]
    if len(digits) == 9:  # local number without country code
        digits = code + digits
    if digits.startswith(code) and len(digits) == len(code) + 9:
        local = digits[len(code):]
        return f"+{code} {local[:3]} {local[3:6]} {local[6:]}"
    return "+" + digits if value.strip().startswith(("+", "00")) else value.strip()


def parse_date(value: str):
    """2026-03-07 is read as year-month-day, everything else (5.3.2026, 05/03/2026) as day first."""
    if not value:
        return pd.NaT
    year_first = bool(re.match(r"^\d{4}[-/.]\d{1,2}[-/.]\d{1,2}", value))
    try:
        return pd.to_datetime(value, dayfirst=not year_first, yearfirst=year_first)
    except (ValueError, OverflowError):
        return pd.NaT


def main() -> None:
    ap = argparse.ArgumentParser(description="Clean a messy Excel or CSV table.")
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--dedupe-on", nargs="+", metavar="COLUMN", help="treat rows as duplicates when these columns match")
    ap.add_argument("--phone-prefix", default="+420", help="country code for numbers without one (default +420)")
    ap.add_argument("--date-format", default="%Y-%m-%d", help="output date format (default 2026-12-31)")
    args = ap.parse_args()

    src, dst = Path(args.input), Path(args.output)
    df = read_any(src)
    rows0, cols0 = df.shape
    report = []

    df.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in df.columns]
    df = df.apply(lambda col: col.map(lambda v: re.sub(r"\s+", " ", str(v)).strip()))
    df = df.loc[:, (df != "").any(axis=0)]
    df = df[(df != "").any(axis=1)]
    if df.shape[1] < cols0:
        report.append(f"removed {cols0 - df.shape[1]} empty column(s)")
    if len(df) < rows0:
        report.append(f"removed {rows0 - len(df)} empty row(s)")

    for col in df.columns:
        name = col.lower()
        if "mail" in name:
            df[col] = df[col].str.lower()
            report.append(f"'{col}': e-mails in lower case")
        elif any(k in name for k in ("phone", "tel", "mobil")):
            df[col] = df[col].map(lambda v: clean_phone(v, args.phone_prefix) if v else v)
            report.append(f"'{col}': phone numbers unified")
        elif "date" in name or "datum" in name:
            parsed = df[col].map(parse_date)
            ok = parsed.notna()
            df.loc[ok, col] = parsed[ok].map(lambda d: d.strftime(args.date_format))
            report.append(f"'{col}': {int(ok.sum())} date(s) unified, {int((~ok & (df[col] != '')).sum())} left as they were")

    if args.dedupe_on:
        missing = [c for c in args.dedupe_on if c not in df.columns]
        if missing:
            sys.exit(f"Column(s) not found: {', '.join(missing)}. Columns are: {', '.join(df.columns)}")
        key = df[args.dedupe_on].apply(lambda col: col.str.lower())
        dup = key.duplicated()
    else:
        dup = df.duplicated()
    if dup.any():
        report.append(f"removed {int(dup.sum())} duplicate row(s)")
    df = df[~dup]

    write_any(df, dst)
    print(f"Done: {rows0} rows in, {len(df)} rows out -> {dst}")
    for line in report:
        print("  -", line)


if __name__ == "__main__":
    main()

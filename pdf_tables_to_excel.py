"""
Extract all tables from a PDF into one Excel file (one sheet per table).

Usage:
    python pdf_tables_to_excel.py invoice.pdf tables.xlsx

Works with PDFs that contain real text (not scanned images).
Requires: pip install pdfplumber pandas openpyxl
"""
import sys

import pandas as pd
import pdfplumber


def main() -> None:
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    src, out = sys.argv[1], sys.argv[2]
    count = 0
    with pdfplumber.open(src) as pdf, pd.ExcelWriter(out) as xw:
        for page_no, page in enumerate(pdf.pages, start=1):
            for t_no, table in enumerate(page.extract_tables(), start=1):
                rows = [r for r in table if any(c not in (None, "") for c in r)]
                if len(rows) < 2:
                    continue
                df = pd.DataFrame(rows[1:], columns=[str(c or f"col{i}") for i, c in enumerate(rows[0])])
                df.to_excel(xw, sheet_name=f"p{page_no}_t{t_no}"[:31], index=False)
                count += 1
    print(f"Done: {count} tables saved to {out}" if count else "No tables found in the PDF.")


if __name__ == "__main__":
    main()

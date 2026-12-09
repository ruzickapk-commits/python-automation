# Python automation examples – Nodo Studio

Small, ready-to-use Python scripts that save hours of boring office work.
Need something like this for your own files? Order on Fiverr or see
[Nodo Studio](https://ruzickapk-commits.github.io/nodo-studio/).

| Script | What it does |
| --- | --- |
| `merge_spreadsheets.py` | Merges every Excel and CSV file in a folder into one Excel file and marks where each row came from. |
| `bulk_rename.py` | Renames many files at once: prefix, numbering, text replace, or photos by date taken. Has a safe `--dry-run`. |
| `pdf_tables_to_excel.py` | Pulls all tables out of a PDF into an Excel file, one sheet per table. |

## How to run

1. Install Python 3 (on Windows tick **Add Python to PATH**).
2. Install the libraries:

   ```
   pip install pandas openpyxl pdfplumber
   ```

3. Run a script, for example:

   ```
   python merge_spreadsheets.py my_folder merged.xlsx
   python bulk_rename.py photos --prefix "trip_" --number --dry-run
   python pdf_tables_to_excel.py invoice.pdf tables.xlsx
   ```

Every script prints help when run without arguments.

## License

MIT – free to use and modify.

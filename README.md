# Python automation examples – Nodo Studio

Small, ready-to-use Python scripts that save hours of boring office work.
Prefer buttons to the command line? The [Office Automation Toolkit](https://ruzickapk-commits.github.io/nodo-studio/produkty/toolkit/)
puts five of these tools in one simple window.
Need something like this for your own files? Order on Fiverr or see
[Nodo Studio](https://ruzickapk-commits.github.io/nodo-studio/).

| Script | What it does |
| --- | --- |
| `merge_spreadsheets.py` | Merges every Excel and CSV file in a folder into one Excel file and marks where each row came from. |
| `bulk_rename.py` | Renames many files at once: prefix, numbering, text replace, or photos by date taken. Has a safe `--dry-run`. |
| `pdf_tables_to_excel.py` | Pulls all tables out of a PDF into an Excel file, one sheet per table. |
| `resize_images.py` | Shrinks and converts many photos at once (WebP, JPG or PNG) for websites and e-mail, fixes phone rotation and shows how much space was saved. |
| `clean_table.py` | Cleans a messy Excel or CSV table: removes empty rows, extra spaces and duplicates, unifies e-mails, phone numbers and dates, and prints a report. |
| `invoice_from_excel.py` | Turns one Excel table into ready-to-send PDF invoices, one per customer (Czech, for non-VAT payers). `--example` creates a sample file. |

## How to run

1. Install Python 3 (on Windows tick **Add Python to PATH**).
2. Install the libraries:

   ```
   pip install pandas openpyxl pdfplumber pillow reportlab
   ```

3. Run a script, for example:

   ```
   python merge_spreadsheets.py my_folder merged.xlsx
   python bulk_rename.py photos --prefix "trip_" --number --dry-run
   python pdf_tables_to_excel.py invoice.pdf tables.xlsx
   python invoice_from_excel.py --example invoices.xlsx
   python invoice_from_excel.py invoices.xlsx out --start 2026001
   python resize_images.py photos photos_web --max 1600
   python clean_table.py contacts.xlsx clean.xlsx --dedupe-on email
   ```

Every script prints help when run without arguments.

## License

MIT – free to use and modify.

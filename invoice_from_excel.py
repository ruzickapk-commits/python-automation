"""
invoice_from_excel.py - turn one Excel table into ready-to-send PDF invoices.

The Excel file has two sheets:
  "Supplier"  - two columns: key | value
                keys: name, address, city, ico, account, email, note
  "Items"     - one row per invoiced item, columns:
                customer, customer_address, customer_city, customer_ico,
                description, quantity, unit_price

Every customer gets its own PDF invoice with all of its items and a total.
Invoices are numbered from --start upwards (e.g. 2026001, 2026002, ...).
The invoice text is in Czech and made for a sole trader who is NOT a VAT payer
("neplátce DPH").

Usage:
    python invoice_from_excel.py --example invoices.xlsx      # create a sample file
    python invoice_from_excel.py invoices.xlsx out_folder --start 2026001 --due-days 14

Requires: pip install pandas openpyxl reportlab
"""
import argparse
import datetime as dt
import os
import sys
from pathlib import Path

import pandas as pd
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

FONT_CANDIDATES = [  # fonts with Czech letters (č, ř, ž ...)
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
    ("/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
]
ITEM_COLUMNS = ["customer", "customer_address", "customer_city", "customer_ico",
                "description", "quantity", "unit_price"]


def register_fonts():
    for regular, bold in FONT_CANDIDATES:
        if os.path.exists(regular) and os.path.exists(bold):
            pdfmetrics.registerFont(TTFont("R", regular))
            pdfmetrics.registerFont(TTFont("B", bold))
            return
    sys.exit("No font with Czech letters found. Put a .ttf path into FONT_CANDIDATES.")


def money(x):
    s = f"{x:,.2f}".replace(",", " ").replace(".", ",")
    if s.endswith(",00"):
        s = s[:-3]
    return s + " Kč"


def write_example(path):
    supplier = pd.DataFrame([
        ["name", "Jan Novák"], ["address", "Dlouhá 12"], ["city", "110 00 Praha 1"],
        ["ico", "12345678"], ["account", "123456789/0100"], ["email", "jan@example.com"],
        ["note", "Fyzická osoba zapsaná v živnostenském rejstříku."],
    ], columns=["key", "value"])
    items = pd.DataFrame([
        ["Kavárna U Mlýna", "Mlýnská 3", "252 63 Roztoky", "87654321", "Web – balíček Firma", 1, 5000],
        ["Kavárna U Mlýna", "Mlýnská 3", "252 63 Roztoky", "87654321", "Úprava fotografií", 10, 50],
        ["Autoservis U Mostu", "Mostní 8", "252 63 Roztoky", "11223344", "Web – balíček Vizitka", 1, 2500],
    ], columns=ITEM_COLUMNS)
    with pd.ExcelWriter(path) as w:
        supplier.to_excel(w, sheet_name="Supplier", index=False)
        items.to_excel(w, sheet_name="Items", index=False)
    print(f"Sample file created: {path}")


def load(path):
    try:
        sup = pd.read_excel(path, sheet_name="Supplier", dtype=str)
        items = pd.read_excel(path, sheet_name="Items", dtype={"customer_ico": str})
    except ValueError as e:
        sys.exit(f"Sheet missing: {e}. The file needs sheets 'Supplier' and 'Items'.")
    supplier = {str(k).strip(): ("" if pd.isna(v) else str(v).strip())
                for k, v in zip(sup.iloc[:, 0], sup.iloc[:, 1])}
    missing = [c for c in ITEM_COLUMNS if c not in items.columns]
    if missing:
        sys.exit(f"Columns missing in 'Items': {', '.join(missing)}")
    items = items.dropna(subset=["customer", "description"])
    items["quantity"] = pd.to_numeric(items["quantity"], errors="coerce").fillna(1)
    items["unit_price"] = pd.to_numeric(items["unit_price"], errors="coerce")
    bad = items[items["unit_price"].isna()]
    if len(bad):
        sys.exit(f"Row(s) without a valid unit_price: {', '.join(str(i + 2) for i in bad.index)}")
    return supplier, items


def draw_invoice(path, number, supplier, cust, rows, issued, due):
    c = canvas.Canvas(str(path), pagesize=A4)
    W, H = A4
    dark, grey, acc = HexColor("#1d2b3a"), HexColor("#5b6670"), HexColor("#5b8cff")
    c.setTitle(f"Faktura {number}")
    c.setFillColor(dark); c.setFont("B", 22); c.drawString(20 * mm, H - 25 * mm, "FAKTURA")
    c.setFont("R", 11); c.drawRightString(W - 20 * mm, H - 25 * mm, f"Číslo faktury: {number}")

    def block(x, title, lines):
        y = H - 45 * mm
        c.setFillColor(acc); c.setFont("B", 9); c.drawString(x, y, title)
        c.setFillColor(dark)
        for i, (txt, bold) in enumerate(lines):
            c.setFont("B" if bold else "R", 10); c.drawString(x, y - (6 + i * 5.2) * mm, txt)

    block(20 * mm, "DODAVATEL", [(supplier.get("name", ""), True), (supplier.get("address", ""), False),
                                 (supplier.get("city", ""), False), (f"IČO: {supplier.get('ico', '')}", False),
                                 ("Neplátce DPH", False)])
    cust_lines = [(cust["customer"], True), (cust["customer_address"], False), (cust["customer_city"], False)]
    if cust["customer_ico"]:
        cust_lines.append((f"IČO: {cust['customer_ico']}", False))
    block(110 * mm, "ODBĚRATEL", cust_lines)

    y = H - 90 * mm
    c.setFont("R", 10); c.setFillColor(dark)
    for label, val in [("Datum vystavení:", issued.strftime("%d. %m. %Y")),
                       ("Datum splatnosti:", due.strftime("%d. %m. %Y")),
                       ("Způsob platby:", "bankovním převodem"),
                       ("Číslo účtu:", supplier.get("account", "")),
                       ("Variabilní symbol:", str(number))]:
        c.drawString(20 * mm, y, label); c.setFont("B", 10); c.drawString(60 * mm, y, val); c.setFont("R", 10)
        y -= 5.5 * mm

    y -= 6 * mm
    c.setFillColor(HexColor("#eef1f5")); c.rect(20 * mm, y - 2 * mm, W - 40 * mm, 8 * mm, fill=1, stroke=0)
    c.setFillColor(dark); c.setFont("B", 9)
    c.drawString(23 * mm, y, "Popis"); c.drawRightString(130 * mm, y, "Množství")
    c.drawRightString(160 * mm, y, "Cena za kus"); c.drawRightString(W - 23 * mm, y, "Celkem")
    total = 0.0
    c.setFont("R", 10)
    for _, r in rows.iterrows():
        y -= 8 * mm
        if y < 40 * mm:  # new page for very long invoices
            c.showPage(); c.setFont("R", 10); y = H - 25 * mm
        line = float(r["quantity"]) * float(r["unit_price"])
        total += line
        q = r["quantity"]
        c.drawString(23 * mm, y, str(r["description"])[:60])
        c.drawRightString(130 * mm, y, f"{q:g}")
        c.drawRightString(160 * mm, y, money(float(r["unit_price"])))
        c.drawRightString(W - 23 * mm, y, money(line))
    y -= 5 * mm
    c.setStrokeColor(grey); c.line(20 * mm, y, W - 20 * mm, y)
    y -= 9 * mm
    c.setFont("B", 13); c.drawString(23 * mm, y, "Celkem k úhradě")
    c.drawRightString(W - 23 * mm, y, money(total))

    c.setFont("R", 9); c.setFillColor(grey)
    c.drawString(20 * mm, 30 * mm, "Nejsem plátce DPH.")
    if supplier.get("note"):
        c.drawString(20 * mm, 25 * mm, supplier["note"])
    if supplier.get("email"):
        c.drawString(20 * mm, 20 * mm, f"Kontakt: {supplier['email']}")
    c.showPage(); c.save()
    return total


def main():
    ap = argparse.ArgumentParser(description="Create PDF invoices from an Excel table.")
    ap.add_argument("excel", nargs="?")
    ap.add_argument("out_folder", nargs="?", default="invoices")
    ap.add_argument("--start", type=int, default=int(f"{dt.date.today().year}001"),
                    help="number of the first invoice (default: <year>001)")
    ap.add_argument("--due-days", type=int, default=14, help="days until payment is due (default 14)")
    ap.add_argument("--date", help="issue date YYYY-MM-DD (default: today)")
    ap.add_argument("--example", metavar="FILE", help="only create a sample Excel file and stop")
    a = ap.parse_args()
    if a.example:
        write_example(a.example); return
    if not a.excel:
        ap.error("give the Excel file, or use --example to create one")

    register_fonts()
    supplier, items = load(a.excel)
    issued = dt.date.fromisoformat(a.date) if a.date else dt.date.today()
    due = issued + dt.timedelta(days=a.due_days)
    out = Path(a.out_folder); out.mkdir(parents=True, exist_ok=True)
    items = items.fillna({"customer_address": "", "customer_city": "", "customer_ico": ""})
    number = a.start
    for name, rows in items.groupby("customer", sort=False):
        cust = rows.iloc[0]
        safe = "".join(ch for ch in str(name) if ch.isalnum() or ch in " -_").strip().replace(" ", "_")
        pdf = out / f"faktura_{number}_{safe}.pdf"
        total = draw_invoice(pdf, number, supplier, cust, rows, issued, due)
        print(f"{pdf.name}: {money(total)}")
        number += 1
    print(f"Done: {number - a.start} invoice(s) in '{out}'.")


if __name__ == "__main__":
    main()

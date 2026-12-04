"""Builds the purchase list PDF (off-board parts): one table per supplier, then the total.

Input:  fabrication/purchasing/source/purchase_prices.csv (one line per part)
Output: fabrication/purchasing/Purchase_list_off-board.pdf

Usage from the project root:  python hardware/tools/purchase_list_pdf.py [input.csv output.pdf]
"""
import csv
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "fabrication" / "purchasing"
CSV = DIR / "source" / "purchase_prices.csv"
OUT = DIR / "Purchase_list_off-board.pdf"
SUPPLIERS = ("Mouser", "Newark", "Pulsar", "Walmart")

pdfmetrics.registerFont(TTFont("Arial", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", "C:/Windows/Fonts/arialbd.ttf"))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold")

INK = colors.HexColor("#1f2933")
GREY = colors.HexColor("#52606d")
RED = colors.HexColor("#c0392b")
LINE = colors.HexColor("#d9dde3")
SHADE = colors.HexColor("#e5e7eb")

body = ParagraphStyle("body", fontName="Arial", fontSize=8, leading=10, textColor=INK)
bold = ParagraphStyle("bold", parent=body, fontName="Arial-Bold")
head = ParagraphStyle("head", parent=bold, textColor=colors.white)
title = ParagraphStyle("title", parent=bold, fontSize=14, leading=18, spaceAfter=4)
section = ParagraphStyle("section", parent=bold, fontSize=11, leading=14, spaceBefore=10, spaceAfter=4)
note = ParagraphStyle("note", parent=body, textColor=GREY)

WIDTHS = [212, 112, 28, 46, 52, 40]


def money(x):
    return f"${x:,.2f}"


def table(rows, priced=True):
    data = [[Paragraph(c, head) for c in ("Part", "Part number", "Qty", "Unit", "Total", "Link")]]
    for r in rows:
        price = float(r["unit_price_usd"]) if priced else None
        unit = "" if price is None else (f"${price:.3f}" if price < 1 else money(price))
        total = money(float(r["line_total_usd"])) if priced else ""
        if r["status"] == "approximate":
            total = "~" + total
        link = f'<a href="{escape(r["url"])}" color="#1d4ed8">open</a>' if r["url"] else ""
        data.append([Paragraph(escape(r["component"]), body), Paragraph(escape(r["line_item"]), body),
                     Paragraph(r["qty_to_order"], body), Paragraph(unit, body), Paragraph(total, body), Paragraph(link, body)])
    t = Table(data, colWidths=WIDTHS, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), RED), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.3, LINE)]))
    return t


def main(source=CSV, out=OUT):
    rows = [r for r in csv.DictReader(open(source, encoding="utf-8-sig"), delimiter=";") if r["group"]]
    priced = [r for r in rows if r["line_total_usd"]]
    other = [r for r in rows if not r["line_total_usd"]]
    groups = {s: [r for r in priced if r["supplier_code"].startswith(s)] for s in SUPPLIERS}
    assert sum(len(v) for v in groups.values()) == len(priced), "unknown supplier"
    total = sum(float(r["line_total_usd"]) for r in priced)
    summary = [[Paragraph(c, head) for c in ("Supplier", "Items", "Units", "Total")]]
    for s, g in groups.items():
        if g:
            summary.append([Paragraph(s, body), Paragraph(str(len(g)), body), Paragraph(str(sum(int(r["qty_to_order"]) for r in g)), body),
                            Paragraph(money(sum(float(r["line_total_usd"]) for r in g)), body)])
    summary.append([Paragraph("TOTAL", bold), Paragraph(str(len(priced)), bold), Paragraph(str(sum(int(r["qty_to_order"]) for r in priced)), bold), Paragraph(money(total), bold)])
    st = Table(summary, colWidths=[250, 70, 70, 100])
    st.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), RED), ("BACKGROUND", (0, -1), (-1, -1), SHADE), ("LINEBELOW", (0, 0), (-1, -1), 0.3, LINE)]))
    story = [Paragraph("tFUS RF safety board - off-board purchases", title),
             Paragraph("Everything to buy besides the assembled board. US dollars, excluding tax and shipping. Newark prices include import tariffs, Mouser adds them at checkout.", note),
             Spacer(1, 8), st]
    for s, g in groups.items():
        if g:
            story += [Paragraph(f"{s} - {money(sum(float(r['line_total_usd']) for r in g))}", section), table(g)]
    if other:
        story += [Paragraph("Also needed (no price listed, not in the total)", section), table(other, priced=False)]
    SimpleDocTemplate(str(out), pagesize=A4, leftMargin=52, rightMargin=52, topMargin=40, bottomMargin=36,
                      title="tFUS Safety Board – Off-board purchase list", author="S. Ogulluk").build(story)
    print(f"{Path(out).name}: {len(priced)} priced lines, {len(other)} without price, total {money(total)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])

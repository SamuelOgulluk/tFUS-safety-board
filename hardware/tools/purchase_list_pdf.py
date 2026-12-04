"""Builds the purchase list PDF from the CSV of prices and the notes of each part.

Inputs  (fabrication/purchasing/source/):
  purchase_prices.csv   one line per part: supplier code, quantity, unit price, link
  purchase_notes.json              where each part goes, wiring, role, notes (by_page for the first parts, by_item for the later ones)
Output:
  fabrication/purchasing/Purchase_list_off-board.pdf

Usage from the project root:  python hardware/tools/purchase_list_pdf.py
"""
import csv
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "fabrication" / "purchasing"
CSV = DIR / "source" / "purchase_prices.csv"
NOTES = DIR / "source" / "purchase_notes.json"
OUT = DIR / "Purchase_list_off-board.pdf"

pdfmetrics.registerFont(TTFont("Arial", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", "C:/Windows/Fonts/arialbd.ttf"))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold")

INK = colors.HexColor("#1f2933")
GREY = colors.HexColor("#52606d")
RED = colors.HexColor("#c0392b")
LINE = colors.HexColor("#d9dde3")
ALT = colors.HexColor("#f5f7fa")

body = ParagraphStyle("body", fontName="Arial", fontSize=8.3, leading=10.4, textColor=INK)
small = ParagraphStyle("small", parent=body, fontSize=7.4, leading=9.2)
bold = ParagraphStyle("bold", parent=body, fontName="Arial-Bold")
head = ParagraphStyle("head", parent=body, fontName="Arial-Bold", textColor=colors.white)
title = ParagraphStyle("title", fontName="Arial-Bold", fontSize=15, leading=18, textColor=INK, spaceAfter=4)
intro = ParagraphStyle("intro", parent=body, textColor=GREY, spaceAfter=6)
kicker = ParagraphStyle("kicker", fontName="Arial-Bold", fontSize=7.6, leading=9.4, textColor=colors.white)
itemtitle = ParagraphStyle("itemtitle", fontName="Arial-Bold", fontSize=11, leading=13.4, textColor=INK, spaceBefore=1)
sect = ParagraphStyle("sect", fontName="Arial-Bold", fontSize=10.5, leading=13, textColor=INK, spaceBefore=8, spaceAfter=3)

GROUPS = [
    "Off-board",
    "Off-board - amplifier power cut",
]


def money(x, digits=2):
    try:
        return f"${float(x):,.{digits}f}"
    except (TypeError, ValueError):
        return ""


def unit(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return ""
    return f"${v:.3f}".rstrip("0").rstrip(".") if v < 1 else f"${v:,.2f}"


def link(url, text="open"):
    return f'<a href="{url}" color="#1d4ed8">{text}</a>' if url else "-"


def load():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8-sig"), delimiter=";"))
    notes = json.load(open(NOTES, encoding="utf-8"))
    return [r for r in rows if r["group"]], notes


def build_items(rows, notes):
    """One item per page of the earlier list (same pdf_page), one item per later part."""
    items = []
    by_key = {}
    for r in rows:
        key = ("p", r["pdf_page"]) if r["pdf_page"] else ("n", r["line_item"])
        if key not in by_key:
            n = notes["by_page"].get(r["pdf_page"], {}) if r["pdf_page"] else notes["by_item"].get(r["line_item"], {})
            it = {"group": r["group"], "rows": [], "notes": n, "key": key}
            by_key[key] = it
            items.append(it)
        by_key[key]["rows"].append(r)
    items.sort(key=lambda it: GROUPS.index(it["group"]) if it["group"] in GROUPS else 99)
    return items


def item_block(i, n, it):
    r0 = it["rows"][0]
    nt = it["notes"]
    ttl = nt.get("title") or r0["component"]
    part = nt.get("partline") or f'{r0["line_item"]} {r0["manufacturer"]}'.strip()
    used = nt.get("used") or r0["used_for"]
    head_t = Table([[Paragraph(f'{it["group"].upper()} | item {i} / {n}', kicker)]], colWidths=[500])
    head_t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), RED), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    sup = "<br/>".join(f'{r["supplier_code"]} - {link(r["url"], "supplier page")}' for r in it["rows"] if r["supplier_code"])
    rows_info = [
        ["Part", Paragraph(part, bold)],
        ["Used for", Paragraph(used, body)],
        ["Supplier", Paragraph(sup or "-", body)],
    ]
    for lbl, key in (("Where it goes", "where"), ("Wiring", "wiring"), ("Role", "role"), ("Notes", "notes")):
        if nt.get(key):
            rows_info.append([lbl, Paragraph(nt[key], body)])
    info = Table([[Paragraph(a, small), b] for a, b in rows_info], colWidths=[62, 438])
    info.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.3, LINE), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2), ("TEXTCOLOR", (0, 0), (0, -1), GREY)]))
    pr = [[Paragraph(c, head) for c in ("Item", "Qty", "Unit", "Total", "Status", "Link")]]
    for r in it["rows"]:
        pr.append([Paragraph(f'{r["line_item"]}', small), Paragraph(r["qty_to_order"], small), Paragraph(unit(r["unit_price_usd"]), small), Paragraph(money(r["line_total_usd"]), small), Paragraph(r["status"], small), Paragraph(link(r["url"]), small)])
    tot = sum(float(r["line_total_usd"] or 0) for r in it["rows"])
    if len(it["rows"]) > 1:
        pr.append([Paragraph("Item total", bold), "", "", Paragraph(money(tot), bold), "", ""])
    pt = Table(pr, colWidths=[215, 35, 55, 60, 95, 40], repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), GREY), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.3, LINE), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    pt.setStyle(TableStyle(st))
    return KeepTogether([head_t, Paragraph(ttl, itemtitle), Spacer(1, 3), info, Spacer(1, 4), pt, Spacer(1, 10)])


def main():
    rows, notes = load()
    items = build_items(rows, notes)
    n = len(items)
    tot_by = {g: sum(float(r["line_total_usd"] or 0) for r in rows if r["group"] == g) for g in GROUPS}
    cnt_by = {g: sum(1 for r in rows if r["group"] == g) for g in GROUPS}
    total = sum(tot_by.values())
    unpriced = [r for r in rows if r["status"] in ("not priced", "price on request")]
    story = [
        Paragraph("tFUS RF safety board - purchase list (off-board parts)", title),
        Paragraph(
            "Prices are unit prices in US dollars at the order quantity, read on the supplier pages on 2026-12-04; lines marked not re-checked keep an earlier price. Two main carts: Mouser and Newark. Mouser adds import tariffs at checkout; Newark prices include them. "
            "The assembled board (PCB, all fitted components and assembly) is ordered from PCBWay and is not in this list. Excluding tax, shipping and duties. Lines marked not priced or price on request are not in the totals. "
            "One page block per part with its supplier link; the same lines, with the links, are in source/purchase_prices.csv.",
            intro,
        ),
    ]
    sd = [[Paragraph(c, head) for c in ("Group", "Lines", "Total")]]
    for g in GROUPS:
        sd.append([Paragraph(g, body), Paragraph(str(cnt_by[g]), body), Paragraph(money(tot_by[g]), body)])
    sd.append([Paragraph("TOTAL", bold), Paragraph(str(len(rows)), bold), Paragraph(money(total), bold)])
    stbl = Table(sd, colWidths=[300, 60, 90])
    stbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), RED), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE), ("BACKGROUND", (0, len(sd) - 1), (-1, len(sd) - 1), colors.HexColor("#e5e7eb")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story += [stbl, Spacer(1, 8)]
    story.append(Paragraph(f"{len(unpriced)} lines are not in the totals: " + ", ".join(r["line_item"] for r in unpriced) + ".", intro))
    story.append(PageBreak())
    for i, it in enumerate(items, 1):
        story.append(item_block(i, n, it))
    story.append(PageBreak())
    story.append(Paragraph("Summary of all lines", sect))
    data = [[Paragraph(c, head) for c in ("Group", "Used for", "Part", "Qty", "Unit", "Total", "Status")]]
    for g in GROUPS:
        for r in [x for x in rows if x["group"] == g]:
            data.append([Paragraph(g, small), Paragraph(r["used_for"], small), Paragraph(r["line_item"], small), Paragraph(r["qty_to_order"], small), Paragraph(unit(r["unit_price_usd"]), small), Paragraph(money(r["line_total_usd"]), small), Paragraph(r["status"], small)])
        data.append([Paragraph(f"Subtotal: {g}", bold), "", "", "", "", Paragraph(money(tot_by[g]), bold), ""])
    data.append([Paragraph("TOTAL", bold), "", "", "", "", Paragraph(money(total), bold), ""])
    t = Table(data, colWidths=[105, 120, 110, 28, 42, 52, 55], repeatRows=1)
    sty = [("BACKGROUND", (0, 0), (-1, 0), RED), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.3, LINE), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    for k, row in enumerate(data):
        if k and isinstance(row[0], Paragraph) and row[0].text.startswith(("Subtotal", "TOTAL")):
            sty.append(("BACKGROUND", (0, k), (-1, k), colors.HexColor("#e5e7eb")))
    t.setStyle(TableStyle(sty))
    story.append(t)
    story.append(Spacer(1, 6))
    story.append(Paragraph("Excluding tax, shipping, duties and the assembled board.", intro))

    def foot(c, d):
        c.setFont("Arial", 7.5)
        c.setFillColor(GREY)
        c.drawString(46, 24, "tFUS RF safety board - off-board purchases")
        c.drawRightString(A4[0] - 46, 24, f"page {d.page}")

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=46, rightMargin=46, topMargin=40, bottomMargin=42, title="tFUS Safety Board – Off-board purchase list", author="S. Ogulluk")
    doc.build(story, onFirstPage=foot, onLaterPages=foot)
    print(f"{OUT.name}: {n} items, {len(rows)} lines, total {money(total)}")


if __name__ == "__main__":
    main()

"""Assembly drawing of the board: one overview page and enlarged areas, one reference per part, no values.

Usage from the project root:  python hardware/tools/assembly_drawing.py
The geometry is read from the PCB with the KiCad Python (the board is not modified), the PDF is drawn with reportlab.
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PCB = ROOT / "hardware" / "board_safety" / "board_safety.kicad_pcb"
BOM = ROOT / "fabrication" / "BOM.csv"
OUT = ROOT / "fabrication" / "assembly_drawing.pdf"
# side of the wire openings of the screw terminals, as seen on the drawing (+1 right, -1 left)
WIRE_SIDE = {"J4": 1, "J18": 1, "J19": -1}
KICAD_PYTHON = "C:/Program Files/KiCad/10.0/bin/python.exe"


def extract(target):
    """Runs under the KiCad Python."""
    import pcbnew

    mm = pcbnew.ToMM
    pt = lambda v: [mm(v.x), mm(v.y)]

    def shape(s):
        k = s.GetShape()
        if k == pcbnew.SHAPE_T_SEGMENT:
            return {"k": "line", "p": [pt(s.GetStart()), pt(s.GetEnd())]}
        if k == pcbnew.SHAPE_T_RECT:
            return {"k": "poly", "p": [pt(c) for c in s.GetRectCorners()]}
        if k == pcbnew.SHAPE_T_CIRCLE:
            return {"k": "circle", "c": pt(s.GetCenter()), "r": mm(s.GetRadius())}
        if k == pcbnew.SHAPE_T_ARC:
            return {"k": "arc", "p": [pt(s.GetStart()), pt(s.GetArcMid()), pt(s.GetEnd())]}
        if k == pcbnew.SHAPE_T_POLY:
            o = s.GetPolyShape().Outline(0)
            return {"k": "poly", "p": [pt(o.CPoint(i)) for i in range(o.PointCount())]}
        return None

    board = pcbnew.LoadBoard(str(PCB))
    parts = []
    for f in board.GetFootprints():
        graphics = [shape(g) for g in f.GraphicalItems() if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_Fab]
        pads = []
        for p in f.Pads():
            b = p.GetBoundingBox()
            pads.append({"n": p.GetNumber(), "box": [mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom())],
                         "round": p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE})
        parts.append({"ref": f.GetReference(), "pos": pt(f.GetPosition()), "g": [g for g in graphics if g], "pads": pads})
    edges = [shape(d) for d in board.GetDrawings() if d.GetClass() == "PCB_SHAPE" and d.GetLayer() == pcbnew.Edge_Cuts]
    json.dump({"parts": parts, "edges": edges}, open(target, "w"))


def points(g):
    if g["k"] == "circle":
        (x, y), r = g["c"], g["r"]
        return [[x - r, y - r], [x + r, y + r]]
    return g["p"]


def bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return [min(xs), min(ys), max(xs), max(ys)]


def arc_points(start, mid, end, steps=48):
    """Polyline along the circular arc through the three points."""
    (ax, ay), (bx, by), (cx, cy) = start, mid, end
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return [start, mid, end]
    sa, sb, sc = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    ox = (sa * (by - cy) + sb * (cy - ay) + sc * (ay - by)) / d
    oy = (sa * (cx - bx) + sb * (ax - cx) + sc * (bx - ax)) / d
    r = math.hypot(ax - ox, ay - oy)
    t0, t1, t2 = (math.atan2(y - oy, x - ox) for x, y in (start, mid, end))
    sweep = (t2 - t0) % (2 * math.pi)
    if (t1 - t0) % (2 * math.pi) > sweep:
        sweep -= 2 * math.pi
    return [[ox + r * math.cos(t0 + sweep * i / steps), oy + r * math.sin(t0 + sweep * i / steps)] for i in range(steps + 1)]


def draw(data):
    import csv
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A3, landscape
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfgen import canvas

    fitted = {x.strip() for r in csv.DictReader(open(BOM, encoding="utf-8-sig")) for x in r["Designator"].split(",")}
    parts = [p for p in data["parts"] if not p["ref"].startswith(("TP", "H"))]
    holes = [p for p in data["parts"] if p["ref"].startswith("H")]
    dnp = {p["ref"] for p in parts} - fitted
    assert fitted <= {p["ref"] for p in parts}, fitted - {p["ref"] for p in parts}
    for p in parts:
        body = [q for g in p["g"] for q in points(g)]
        if not body:
            body = [c for d in p["pads"] for c in (d["box"][:2], d["box"][2:])]
        p["body"] = bbox(body)
    outline = bbox([q for g in data["edges"] for q in points(g)])
    everything = bbox([c for p in parts for c in (p["body"][:2], p["body"][2:])] + [outline[:2], outline[2:]])

    W, H = landscape(A3)
    M, TOP = 28, 58
    c = canvas.Canvas(str(OUT), pagesize=(W, H))
    c.setTitle("tFUS RF safety board - assembly drawing (top side)")
    font = "Helvetica-Bold"

    def page(area, title, note):
        x0, y0, x1, y1 = area
        s = min((W - 2 * M) / (x1 - x0), (H - TOP - M) / (y1 - y0))
        ox = (W - (x1 - x0) * s) / 2
        oy = M + (H - TOP - M - (y1 - y0) * s) / 2
        X = lambda x: ox + (x - x0) * s
        Y = lambda y: oy + (y1 - y) * s
        c.setFillColor(colors.black)
        c.setFont(font, 13)
        c.drawString(M, H - 24, title)
        c.setFont("Helvetica", 8.5)
        c.drawString(M, H - 38, note)
        c.drawRightString(W - M, H - 24, f"page {c.getPageNumber()}")
        c.drawRightString(W - M, H - 38, "Black pad: pin 1 (diodes and LEDs: cathode; electrolytic capacitors: +).  Crossed, dashed: do not fit.")
        c.saveState()
        clip = c.beginPath()
        clip.rect(ox, oy, (x1 - x0) * s, (y1 - y0) * s)
        c.clipPath(clip, stroke=0)

        def stroke(g):
            if g["k"] == "circle":
                c.circle(X(g["c"][0]), Y(g["c"][1]), g["r"] * s, stroke=1, fill=0)
                return
            pts = arc_points(*g["p"]) if g["k"] == "arc" else g["p"]
            q = [(X(a), Y(b)) for a, b in pts]
            path = c.beginPath()
            path.moveTo(*q[0])
            for v in q[1:]:
                path.lineTo(*v)
            if g["k"] == "poly":
                path.close()
            c.drawPath(path, stroke=1, fill=0)

        c.setStrokeColor(colors.black)
        c.setLineWidth(1.0)
        for g in data["edges"]:
            stroke(g)
        c.setLineWidth(0.5)
        for h in holes:
            for d in h["pads"]:
                a = d["box"]
                c.circle(X((a[0] + a[2]) / 2), Y((a[1] + a[3]) / 2), (a[2] - a[0]) / 2 * s, stroke=1, fill=0)
        for p in parts:
            ref = p["ref"]
            polar = ref[0] in "DQUJ" or ref in ("C168", "C170", "C172", "RV1")
            for d in p["pads"]:
                a = d["box"]
                first = polar and d["n"] == "1" and len(p["pads"]) > 1
                c.setFillColor(colors.black if first else colors.HexColor("#d4d8de"))
                if d["round"]:
                    c.circle(X((a[0] + a[2]) / 2), Y((a[1] + a[3]) / 2), (a[2] - a[0]) / 2 * s, stroke=0, fill=1)
                else:
                    c.rect(X(a[0]), Y(a[3]), (a[2] - a[0]) * s, (a[3] - a[1]) * s, stroke=0, fill=1)
            c.setStrokeColor(colors.HexColor("#5b6470"))
            c.setLineWidth(0.4)
            if ref in dnp:
                c.setDash(2, 1.5)
            for g in p["g"]:
                stroke(g)
            if ref in dnp:
                a = p["body"]
                c.line(X(a[0]), Y(a[1]), X(a[2]), Y(a[3]))
                c.line(X(a[0]), Y(a[3]), X(a[2]), Y(a[1]))
            c.setDash()
        # references above all the outlines, each one inside its own part
        for p in parts:
            a = p["body"]
            w, h = (a[2] - a[0]) * s, (a[3] - a[1]) * s
            label = p["ref"] + (" DNP" if p["ref"] in dnp else "")
            vertical = h > w * 1.15
            along, across = (h, w) if vertical else (w, h)
            unit = pdfmetrics.stringWidth(label, font, 1)
            size = min(0.9 * along / unit, 0.85 * across / 0.72, 11)
            cx, cy = X((a[0] + a[2]) / 2), Y((a[1] + a[3]) / 2)
            polar = p["ref"][0] in "DQUJ" or p["ref"] in ("C168", "C170", "C172", "RV1")
            black = [d["box"] for d in p["pads"] if polar and d["n"] == "1" and len(p["pads"]) > 1]
            bw, bh = (size * 0.76, unit * size) if vertical else (unit * size, size * 0.76)
            if any(cx - bw / 2 < X(b[2]) and cx + bw / 2 > X(b[0]) and cy - bh / 2 < Y(b[1]) and cy + bh / 2 > Y(b[3]) for b in black):
                # the label would hide the pin 1 mark: write it just outside the part (below, above for the bottom row)
                size, vertical = min(size, 8), False
                below = Y(a[3]) - size * 0.55
                cy = below if below - size * 0.4 > Y(everything[3]) else Y(a[1]) + size * 0.55
            c.saveState()
            c.translate(cx, cy)
            if vertical:
                c.rotate(90)
            tw = unit * size
            c.setFillColor(colors.white)
            c.setFillAlpha(0.8)
            c.rect(-tw / 2 - 0.2, -size * 0.38, tw + 0.4, size * 0.76, stroke=0, fill=1)
            c.setFillAlpha(1)
            c.setFillColor(colors.black)
            c.setFont(font, size)
            c.drawCentredString(0, -size * 0.36, label)
            c.restoreState()
        c.setStrokeColor(colors.HexColor("#c0392b"))
        c.setFillColor(colors.HexColor("#c0392b"))
        c.setLineWidth(0.35 * s)
        for p in parts:
            side = WIRE_SIDE.get(p["ref"])
            if not side:
                continue
            a = p["body"]
            x, y = a[2] if side > 0 else a[0], (a[1] + a[3]) / 2
            if p["ref"] == "J4":  # arrow inside the body, the neighbours are close
                x -= side * 3.4
            tip = x + side * 3.6
            c.line(X(x), Y(y), X(tip - side * 1.4), Y(y))
            head = c.beginPath()
            head.moveTo(X(tip), Y(y))
            head.lineTo(X(tip - side * 1.6), Y(y - 0.9))
            head.lineTo(X(tip - side * 1.6), Y(y + 0.9))
            head.close()
            c.drawPath(head, stroke=0, fill=1)
            c.setFont(font, 1.1 * s)
            c.drawCentredString(X(x + side * 1.8), Y(y) + 1.1 * s, "WIRES")
        c.restoreState()
        return X, Y

    pad = 1.5
    full = [everything[0] - pad, everything[1] - pad, everything[2] + pad, everything[3] + pad]
    cols, rows = 3, 2
    ox0, oy0, ox1, oy1 = outline
    tw, th = (ox1 - ox0) / cols, (oy1 - oy0) / rows
    names = [f"{chr(65 + r)}{k + 1}" for r in range(rows) for k in range(cols)]
    X, Y = page(full, "tFUS RF safety board - assembly drawing, top side (overview)",
                f"All parts on the top side. {len(fitted)} parts to fit; do not fit {', '.join(sorted(dnp))}. Enlarged areas {names[0]} to {names[-1]} on the next pages; values and part numbers: BOM.")
    c.setStrokeColor(colors.HexColor("#c0392b"))
    c.setFillColor(colors.HexColor("#c0392b"))
    c.setDash(4, 3)
    c.setLineWidth(0.7)
    for k in range(1, cols):
        c.line(X(ox0 + k * tw), Y(oy0), X(ox0 + k * tw), Y(oy1))
    c.line(X(ox0), Y(oy0 + th), X(ox1), Y(oy0 + th))
    c.setDash()
    c.setFont(font, 12)
    for i, n in enumerate(names):
        c.drawString(X(ox0 + (i % cols) * tw) + 3, Y(oy0 + (i // cols) * th) - 13, n)
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 9)
    notes = ["Q2, Q3, Q4, Q5, Q7, Q8 (TO-220): form the middle lead to fit the staggered holes (offset 3.81 mm).",
             "J1, J2: end-launch SMA, solder on both sides of the board edge.   J14, J15: empty sockets, no module.",
             "D14 to D17 (LEDs): top of the lens 11.6 mm above the board surface (+/- 0.5 mm).",
             "J4, J18, J19 (screw terminals): wire openings toward the red arrow."]
    for i, t in enumerate(notes):
        c.drawString(M, M + 32 - 12 * i, t)
    c.showPage()
    for i, n in enumerate(names):
        k, r = i % cols, i // cols
        m = 5.0
        area = [everything[0] - pad if k == 0 else ox0 + k * tw - m, everything[1] - pad if r == 0 else oy0 + r * th - m,
                everything[2] + pad if k == cols - 1 else ox0 + (k + 1) * tw + m, everything[3] + pad if r == rows - 1 else oy0 + (r + 1) * th + m]
        page(area, f"Area {n}", "Enlarged view with a 5 mm overlap on the neighbouring areas.")
        c.showPage()
    c.save()
    print(f"{OUT.name}: {1 + len(names)} pages, {len(fitted)} parts, not fitted: {', '.join(sorted(dnp))}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        extract(sys.argv[2])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            j = str(Path(tmp) / "geometry.json")
            subprocess.run([KICAD_PYTHON, __file__, "--extract", j], check=True)
            draw(json.load(open(j)))

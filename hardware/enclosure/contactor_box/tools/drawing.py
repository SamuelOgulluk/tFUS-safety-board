"""Industrial drawing of the contactor box (Hammond 1554VB2GY drilled by hand). Usage, from contactor_box/tools: python drawing.py"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "board_box" / "tools"))
from drawlib import Sheet, View, load  # noqa: E402

A = ROOT / "models" / "assembly"
get = lambda *n: load(*[A / (x + ".stl") for x in n])
INSIDE = ("panel", "rail", "contactor", "terminals", "diode", "plates", "screws", "inlet", "pins", "drawer", "outlet", "bnc", "live", "neutral", "earth", "coil")

(ROOT / "drawings").mkdir(exist_ok=True)
S = Sheet(ROOT / "drawings" / "contactor_box_drawing.pdf", "Contactor box, Hammond 1554VB2GY")
N = 4

# ---- sheet 1: assembly
S.start("General views", "1:2", N, "Polycarbonate UL94-5VA. Outside 240 x 160 x 120; inside 230.2 x 146.2 x 113.3 (Hammond drawing 1554VB). Wiring routing is schematic.")
closed = get("box", "lid", "plates", "screws", "inlet", "pins", "drawer", "outlet", "bnc")
k = 0.5
top, front, side = View(closed, "top"), View(closed, "front"), View(closed, "right")
S.view(top, 30, 180, k, "Top")
S.view(front, 30, 85, k, "Front (coil BNC side)")
S.view(side, 180, 85, k, "Right (outlet end)")
S.view(View(get("box", "lid", *INSIDE), "iso", 4), 270, 150, 0.5, "Isometric")
S.dim_h(30 + (top.w - 240) / 2 * k, 30 + (top.w + 240) / 2 * k, 180, 173, "240")
S.dim_v(180 + (top.h - 160) / 2 * k, 180 + (top.h + 160) / 2 * k, 30, 22, "160")
S.dim_v(85, 85 + 120 * k, 30, 22, "120")

# ---- sheet 2: inside
S.start("Layout inside, lid removed", "1:1.5", N, "1 contactor Finder 22.32   2 DIN rail 35 mm, 70 long   3 steel panel 1554VAPL   4 C14 inlet with fuse   5 NEMA 5-15R outlet   6 printed plates   7 coil BNC jack and wires (1N4007 across A1/A2)")
k2 = 1 / 1.5
inside = get("box", *INSIDE)
vt = View(inside, "top")
S.view(vt, 25, 140, k2, "Top view")
cut = View(get("box_cut", *INSIDE), "front")
S.view(cut, 25, 45, k2, "Section, front wall removed")
S.view(View(inside, "iso", 4), 222, 110, 0.64, "Isometric")


def balloon(v, x0, y0, s, point, n, dx, dy):
    u, w = v.uv(point)
    px, py = x0 + u * s, y0 + w * s
    S.line(px, py, px + dx, py + dy, 0.3)
    S.c.setFillColorRGB(1, 1, 1)
    S.c.circle((px + dx) * 2.834646, (py + dy) * 2.834646, 8.5, fill=1)
    S.c.setFillColorRGB(0, 0, 0)
    S.text(px + dx, py + dy - 1.3, str(n), 9, True, "c")


for p, n, dx, dy in (((115, 73, 76), 1, 12, 18), ((115, 40, 15), 2, -18, -12), ((60, 25, 7.5), 3, -8, -14), ((15, 73, 79), 4, -6, 18), ((215, 73, 78), 5, 6, 18), ((236, 100, 90), 6, 14, 6), ((175, -10, 56), 7, 14, -4)):
    balloon(vt, 25, 140, k2, p, n, dx, dy)

# ---- sheet 3: drilling
S.start("Drilling and cutting of the box", "1:1", N, "Measure heights from the inside floor. Both end walls are identical. Polycarbonate: low speed, no pressure. Use cutting_template.stl to mark the end walls.")
# end wall seen from outside: inside width 146.2, base height to the parting line about 97
ex, ey, IW, H = 35, 110, 146.2, 97
S.rect(ex - 6.9, ey - 3.2, IW + 13.8, H + 3.2)
S.line(ex - 6.9, ey, ex + IW + 6.9, ey, 0.3, (4, 2))
S.text(ex + IW + 9, ey - 1, "inside floor", 7.5)
cx, cz = ex + IW / 2, ey + 55
S.rect(cx - 20, cz - 30, 40, 60, 1.2)
S.rect(cx - 35, cz - 45, 70, 90, 0.35, (3, 2))
for sx in (-30, 30):
    for sz in (-38, 38):
        S.circle(cx + sx, cz + sz, 3.4)
S.line(cx, ey - 8, cx, ey + H + 4, 0.2, (6, 2, 1, 2))
S.dim_h(cx - 20, cx + 20, cz - 30, ey - 10, "40 window")
S.dim_h(cx - 30, cx + 30, cz - 38, ey - 17, "60 (4 x dia 3.4)")
S.dim_h(cx - 35, cx + 35, cz - 45, ey - 24, "70 plate outline")
S.dim_h(ex, cx, ey, ey + H + 8, "73.1 to the inside face of a long wall")
S.dim_v(ey, cz, cx - 35, ex - 14, "55")
S.dim_v(cz - 30, cz + 30, cx + 20, ex + IW + 14, "60 window")
S.dim_v(cz - 38, cz + 38, cx + 30, ex + IW + 22, "76")
S.text(cx, ey + H + 16, "End wall (x2), seen from outside - corners of the window R4", 9, True, "c")
# long wall: coil cable hole
lx, ly = 225, 150
S.rect(lx, ly - 1.6, 120, 48.5 + 1.6)
k3 = 0.5
S.line(lx, ly, lx + 230.2 * k3, ly, 0.3, (4, 2))
hx, hz = lx + 175 * k3, ly + 55 * k3
S.rect(lx - 2.4, ly - 1.6, 230.2 * k3 + 4.8, H * k3 + 1.6)
S.circle(hx, hz, 9.7 * k3)
S.dim_h(lx, hx, ly, ly - 9, "175 from the inside face of the inlet end")
S.dim_v(ly, hz, hx, hx + 12, "55")
S.text(lx + 57, ly + H * k3 + 8, "Front long wall (1:2): dia 9.7 (*) for the BNC jack 031-221-RFX", 9, True, "c")
S.text(225, 129, "(*) Hole size and 3.5 mm wall: to confirm on the Amphenol drawing.", 8.5)
S.text(225, 120, "Steel panel 1554VAPL: DIN rail centred, along the width,", 8.5)
S.text(225, 115, "two screws on the rail centre line, 50 apart (drill after marking).", 8.5)

# ---- sheet 4: plates
S.start("Snap-in plates and cutting template (3D printed)", "1:1", N, "Thickness 1.6 (plates), 3 (template). PETG or ABS. Windows marked (*) are not verified: test the real part in a plate before drilling the box.")
for i, (name, ww, wh, lw, lh) in enumerate((("Outlet plate NEMA", 26.2, 47, "26.2", "47 (*)"), ("Inlet plate C14", 28, 48, "28 (*)", "48 (*)"), ("Cutting template", 40, 60, "40", "60"))):
    cx, cz = 70 + i * 135, 160
    S.rect(cx - 35, cz - 45, 70, 90, 1.0)
    S.rect(cx - ww / 2, cz - wh / 2, ww, wh, 1.0)
    for sx in (-30, 30):
        for sz in (-38, 38):
            S.circle(cx + sx, cz + sz, 3.4)
    S.dim_h(cx - 35, cx + 35, cz - 45, cz - 62, "70")
    S.dim_h(cx - 30, cx + 30, cz - 38, cz - 54, "60")
    S.dim_h(cx - ww / 2, cx + ww / 2, cz - wh / 2, cz + 53, lw)
    S.dim_v(cz - 45, cz + 45, cx - 35, cx - 50, "90")
    S.dim_v(cz - 38, cz + 38, cx - 30, cx - 43, "76")
    S.dim_v(cz - wh / 2, cz + wh / 2, cx + ww / 2, cx + 43, lh)
    S.text(cx, cz + 66, name, 10, True, "c")
S.text(40, 75, "4 holes dia 3.4 (M3 x 12 and nuts). Corner radius of the plates: 5.", 8.5)
S.save()
print("ok")

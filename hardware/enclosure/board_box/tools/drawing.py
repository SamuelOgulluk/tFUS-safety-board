"""Industrial drawing of the board enclosure. Usage, from board_box/tools: python drawing.py"""
import json
from pathlib import Path

import numpy as np

from drawlib import Sheet, View, load

ROOT = Path(__file__).resolve().parents[1]
M = ROOT / "models"
pcb = json.load(open(ROOT / "tools" / "pcb.json"))
dim = json.load(open(M / "dimensions.json"))
C = {c["ref"]: c for c in pcb["comps"]}

full = load(M / "preview_full.stl")
base = load(M / "base_left.stl", M / "base_right.stl")
pts = np.concatenate(base).reshape(-1, 3)
lo, hi = pts.min(0), pts.max(0)
OX, ON = lo[0], -hi[1]                    # outer west face (KiCad x), outer north face (KiCad y)
W, D = hi[0] - lo[0], hi[1] - lo[1]
ZMIN = lo[2]                              # underside of the feet
zpcb = dim["zPcbTop"]
zbnc, zsma = zpcb + 7.1, zpcb + 0.4

(ROOT / "drawings").mkdir(exist_ok=True)
S = Sheet(ROOT / "drawings" / "board_enclosure_drawing.pdf", "RF Safety Board enclosure")
N = 4
f1 = lambda v: f"{v:.1f}"

# ---- sheet 1: assembly
S.start("General views, assembled", "1:2", N, "PLA, two halves. Overall sizes without the panel buttons. Not printed yet.")
k = 0.5
top, front, right, iso = View(full, "top"), View(full, "front"), View(full, "right"), View(full, "iso", 4)
S.view(top, 30, 170, k, "Top (lid)")
S.view(front, 30, 85, k, "Front (south wall)")
S.view(right, 230, 85, k, "Right (east wall)")
S.view(iso, 220, 160, 0.45, "Isometric")
S.dim_h(30, 30 + W * k, 170, 164, f1(W))
S.dim_v(170, 170 + D * k, 30, 22, f1(D))
body = dim["zTop"] - ZMIN
S.dim_v(85, 85 + body * k, 30, 22, f"{body:.1f} (lid, with feet)")

# ---- sheet 2: wall openings
S.start("Base: wall openings", "1:2", N, "Positions measured from the outer west face (north and south walls) or the outer north face (west wall). Heights from the underside of the floor (feet excluded).")
vn, vs, vw = View(base, "back"), View(base, "front"), View(base, "left")
S.view(vs, 20, 225, k, "South wall, seen from the south")
S.view(vn, 20, 168, k, "North wall, seen from the north")
S.view(vw, 20, 111, k, "West wall, seen from the west")
S.dim_h(20, 20 + W * k, 225, 219, f1(W))
south = [("J29", "12 V jack", C["J29"]["x"], zpcb + 6.5, "14.5 x 16.5"), ("J27", "M8 e-stop 1", C["J27"]["x0"] + 9.25, zpcb + 6.0, "8.7 x 11.5"),
         ("J28", "M8 e-stop 2", C["J28"]["x0"] + 9.25, zpcb + 6.0, "8.7 x 11.5"), ("J13", "M8 amplifier shutdown", C["J13"]["x0"] + 4.5, zpcb + 8.0, "dia 8.3 (dia 14 pocket inside)"),
         ("J25", "BNC contactor", C["J25"]["x"], zbnc, "13.6 x 16.5")]
north = [(r, t, C[r]["x"], zbnc, "13.6 x 16.5") for r, t in (("J6", "BNC gate in"), ("J7", "BNC gate out"), ("J22", "BNC transducer"), ("J21", "BNC amplifier"), ("J23", "BNC dummy load"))]
west = [("J1", "SMA forward", C["J1"]["y"], zsma, "11.5 x 14"), ("J2", "SMA reverse", C["J2"]["y"], zsma, "11.5 x 14"), ("J24", "BNC TR input", C["J24"]["y"], zbnc, "13.6 x 16.5")]


def sheet_x(wall, pos):
    if wall == "S":
        return 20 + (pos - OX) * k
    if wall == "N":
        return 20 + (OX + W - pos) * k            # seen from the north: west is on the right
    return 20 + (pos - ON) * k                    # west wall seen from the west: north is on the left


for wall, items, y in (("S", south, 225), ("N", north, 168), ("W", west, 111)):
    for ref, _, pos, z, _ in items:
        x = sheet_x(wall, pos)
        S.line(x, y + (z - ZMIN) * k, x, y + 40 * k, 0.2, (2, 1))
        S.text(x, y + 40 * k - 0.5, ref, 7.5, True, "c")
rows = [("Ref", "Connector", "Wall", "Position", "Height", "Opening")]
for wall, name, items in (("S", "south", south), ("N", "north", north), ("W", "west", west)):
    for ref, text, pos, z, op in items:
        rows.append((ref, text, name, f1(pos - (OX if wall != "W" else ON)), f1(z), op))
S.table(190, 270, (13, 42, 16, 20, 17, 52), rows, 8)
S.text(190, 270 - len(rows) * 5.2 - 7, "Wall 3.6, floor 4. Slots are tall on purpose: connector axis heights to confirm with the parts.", 8)

# ---- sheet 3: lid
lid = load(M / "lid_left.stl", M / "lid_right.stl")
lid = [m * np.array([1, 1, -1]) for m in lid]     # the lids are exported upside down for printing
S.start("Lid: panel cut-outs", "1:1.5", N, "Positions of the centres from the outer north-west corner of the enclosure (X to the east, Y to the south).")
k3 = 1 / 1.5
lv = View(lid, "top")
S.view(lv, 20, 100, k3, "Lid, seen from above")
S.dim_h(20, 20 + lv.w * k3, 100, 92, f1(lv.w))
S.dim_v(100, 100 + lv.h * k3, 20, 13, f1(lv.h))
holes = [("ESTOP", "Emergency stop HW1B-V4F02-R", "dia 22.7"), ("power", "Power rocker R1966", "13.2 x 19.4"), ("ARM", "ARM button HW1B-M1F10-G", "dia 22.7"), ("STOP", "STOP button HW1B-M1F10-R", "dia 22.7")]
rows = [("Cut-out", "Part", "X", "Y", "Size")]
sw = {s["name"]: s for s in dim["sw"]}
for key, text, size in holes:
    s = sw[key]
    X, Y = s["cx"] - OX, s["cy"] - ON
    rows.append((key.upper(), text, f1(X), f1(Y), size))
rows.append(("USB", "Nucleo window", f1(117 - OX), f1(69 - ON), "26 x 22"))
leds = [((C[r]["x0"] + C[r]["x1"]) / 2, (C[r]["y0"] + C[r]["y1"]) / 2) for r in ("D14", "D15", "D16", "D17")]
for (x, y), name in zip(leds, ("OK", "ERR", "ARM", "RF")):
    rows.append((f"LED {name}", "Light-bar hole", f1(x - OX), f1(y - ON), "8.0 x 8.0"))
S.table(250, 262, (20, 62, 18, 18, 30), rows, 8)

# ---- sheet 4: inside
inside = load(M / "preview_without_lid.stl")
S.start("Base with board, lid removed", "1:1.5", N, "Board shown as its plate with the tall components as blocks.")
vi = View(inside, "top")
S.view(vi, 20, 120, k3, "Top view")
S.view(View(inside, "iso", 4), 235, 90, 0.52, "Isometric")
S.dim_h(20, 20 + vi.w * k3, 120, 112, f1(vi.w))
bd = pcb["board"]
S.text(20, 100, f"Board: {bd['x1'] - bd['x0']:.1f} x {bd['y1'] - bd['y0']:.1f} mm, 1.6 mm thick, top face {zpcb:.1f} mm above the underside of the floor. M3 screws into heat-set inserts (holes H4 to H13).", 8.5)
S.save()
print("ok")

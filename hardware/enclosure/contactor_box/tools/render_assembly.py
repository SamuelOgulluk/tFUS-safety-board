"""Colour renders of the contactor box assembly. Usage, from contactor_box/tools: python render_assembly.py"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE.parents[1] / "board_box" / "tools"))
from render import load, render  # noqa: E402

COL = {
    "box": (188, 194, 202), "box_cut": (188, 194, 202), "lid_exploded": (170, 178, 190), "panel": (120, 135, 150), "rail": (215, 218, 222),
    "contactor": (245, 242, 230), "terminals": (190, 160, 70), "diode": (40, 40, 40), "plates": (235, 125, 35), "screws": (90, 90, 90),
    "inlet": (55, 55, 62), "pins": (210, 180, 90), "drawer": (110, 110, 120), "outlet": (55, 55, 62),
    "live": (130, 75, 35), "neutral": (35, 95, 215), "earth": (50, 160, 60), "coil": (210, 40, 40), "bnc": (200, 170, 90),
}
INSIDE = [k for k in COL if k not in ("box", "box_cut", "lid_exploded")]


def tris(n):
    t = load(str(ROOT / "models" / "assembly" / (n + ".stl"))).copy()
    t[..., 1] *= -1  # the renderer is left-handed
    return t


def legend(path, title):
    im = Image.open(path)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 22)
    fb = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 28)
    d.rectangle((0, 0, im.width, 56), fill=(245, 245, 245))
    d.text((16, 12), title, fill=(25, 25, 25), font=fb)
    items = [("contactor", "Finder 22.32 contactor"), ("rail", "DIN rail"), ("panel", "steel panel 1554VAPL"), ("inlet", "C14 inlet (left), NEMA outlet (right)"),
             ("plates", "printed 1.6 mm plates"), ("live", "line"), ("neutral", "neutral"), ("earth", "earth"), ("coil", "12 V coil wires"), ("bnc", "BNC jack (coil)")]
    x, y = 16, im.height - 70
    for key, text in items:
        w = d.textlength(text, font=f) + 52
        if x + w > im.width:
            x, y = 16, y + 32
        d.rectangle((x, y + 3, x + 20, y + 23), fill=COL[key], outline=(60, 60, 60))
        d.text((x + 28, y), text, fill=(25, 25, 25), font=f)
        x += w
    im.save(path)


(ROOT / "previews").mkdir(exist_ok=True)
for name, names, az, el, title in (
    ("box_open", ["box"] + INSIDE, 25, 55, "Contactor box 1554VB2GY, lid removed"),
    ("box_cut", ["box_cut"] + INSIDE, 8, 22, "Front wall cut away"),
    ("box_top", ["box"] + INSIDE, 0, 89, "Top view"),
    ("box_outside", ["box", "lid_exploded"] + INSIDE, 55, 28, "Lid lifted, outlet side"),
):
    out = str(ROOT / "previews" / (name + ".png"))
    render([tris(n) for n in names], [COL[n] for n in names], out, az, el, W=1500, H=1050)
    legend(out, title)
print("ok")

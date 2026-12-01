"""Regenerates the silkscreen figure (black on white, with the board outline) and the In2.Cu figures (planes in two colours).
Run from the project root after dump_in2.py (KiCad Python)."""
import json, subprocess, os, tempfile, shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Patch, Circle
from matplotlib.collections import LineCollection
import pymupdf

K = 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
FIG = 'documentation/board_documentation/figures/'
tmp = tempfile.mkdtemp()

# ---- silkscreen
sp = os.path.join(tmp, 'silk.pdf')
subprocess.run([K, 'pcb', 'export', 'pdf', '--layers', 'F.Silkscreen', '--common-layers', 'Edge.Cuts', '--black-and-white', '--mode-single', '-o', sp,
                'hardware/board_safety/board_safety.kicad_pcb'], check=True, capture_output=True)
d = pymupdf.open(sp)
pg = d[0]
box = pymupdf.Rect()
for dr in pg.get_drawings():
    box |= dr['rect']
box = pymupdf.Rect(box.x0 - 6, box.y0 - 6, box.x1 + 6, box.y1 + 6)
pg.set_cropbox(box)
d.save(FIG + 'pcb_layer_FSilkscreen_crop.pdf')
d.save(FIG + 'pcb_layer_FSilkscreen.pdf')
silk_box = pymupdf.Rect(box.x0 + 6, box.y0 + 6, box.x1 - 6, box.y1 - 6)

# ---- In2.Cu
J = json.load(open('documentation/board_documentation/src/in2.json'))
x0, y0, x1, y1 = J['bbox']
M = 3.0
W, H = x1 - x0 + 2 * M, y1 - y0 + 2 * M + 9
COL = {'+5V': '#f0a35e', '+3.3V': '#8fb8ea'}
TRK = '#5b2a86'


def area(r):
    r = np.array(r)
    return 0.5 * np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1])


def build(path_out, legend=True):
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(x0 - M, x1 + M)
    ax.set_ylim(y1 + M, y0 - M - 9)
    ax.axis('off')
    for z in J['zones']:
        for rings in z['polys']:
            verts, codes = [], []
            sgn = np.sign(area(rings[0]))
            for k, r in enumerate(rings):
                r = list(r)
                if k > 0 and np.sign(area(r)) == sgn:
                    r.reverse()
                verts += r + [r[0]]
                codes += [Path.MOVETO] + [Path.LINETO] * (len(r) - 1) + [Path.CLOSEPOLY]
            ax.add_patch(PathPatch(Path(verts, codes), fc=COL.get(z['net'], '#cccccc'), ec='none', lw=0))
    pt = 72 / 25.4
    ax.add_collection(LineCollection([[(a, b), (c, d_)] for a, b, c, d_, w, n in J['tracks']], colors=TRK, linewidths=[w * pt for *_, w, n in J['tracks']], capstyle='round'))
    for x, y, dia, n in J['vias']:
        ax.add_patch(Circle((x, y), dia / 2, fc='white', ec='#333333', lw=0.3))
    for x, y, dia, n in J['pads']:
        ax.add_patch(Circle((x, y), dia / 2, fc='white', ec='#333333', lw=0.3))
    ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], color='black', lw=0.8)
    if legend:
        ax.legend(handles=[Patch(fc=COL['+5V'], ec='k', lw=.4, label='+5 V plane'), Patch(fc=COL['+3.3V'], ec='k', lw=.4, label='+3.3 V plane'),
                           Patch(fc=TRK, label='tracks (signals and supply links)')], loc='upper left', bbox_to_anchor=(0.0, 1.0), ncol=3, frameon=False, fontsize=7)
    fig.savefig(path_out)
    plt.close(fig)


build(FIG + 'pcb_layer_In2Cu_crop.pdf')
build(FIG + 'pcb_layer_In2Cu.pdf')
# appendix page: same drawing with the top silkscreen on top
bp = os.path.join(tmp, 'in2.pdf')
build(bp)
base = pymupdf.open(bp)
page = base[0]
pw, ph = page.rect.width, page.rect.height
k = pw / W
tgt = pymupdf.Rect((M) * k, (M + 9) * k, (M + x1 - x0) * k, (M + 9 + y1 - y0) * k)
page.show_pdf_page(tgt, pymupdf.open(sp), 0, clip=silk_box)
base.save(FIG + 'layer4_In2Cu.pdf')
print('layers ok')

# ---- schematic: sheets for the appendix (no drawing sheet, cropped to the content) and the source of the block extracts (with drawing sheet)
sa = FIG + 'schematic_all.pdf'
subprocess.run([K, 'sch', 'export', 'pdf', '-o', sa, 'hardware/board_safety/board_safety.kicad_sch'], check=True, capture_output=True)
sn = os.path.join(tmp, 'sch_nosheet.pdf')
subprocess.run([K, 'sch', 'export', 'pdf', '--exclude-drawing-sheet', '--no-background-color', '-o', sn, 'hardware/board_safety/board_safety.kicad_sch'], check=True, capture_output=True)
dd = pymupdf.open(sn)
for pg_ in dd:
    r = pymupdf.Rect()
    for dr in pg_.get_drawings():
        r |= dr['rect']
    pg_.set_cropbox(pymupdf.Rect(r.x0 - 8, r.y0 - 8, r.x1 + 8, r.y1 + 8) & pg_.rect)
dd.save(FIG + 'schematic_sheets.pdf')
print('schematics ok')

# ---- F.Cu, In1.Cu, B.Cu figures (KiCad colours), cropped to the board
for layer, name in (('F.Cu', 'FCu'), ('In1.Cu', 'In1Cu'), ('B.Cu', 'BCu')):
    lp = os.path.join(tmp, name + '.pdf')
    subprocess.run([K, 'pcb', 'export', 'pdf', '--layers', layer + ',Edge.Cuts', '--mode-single', '-o', lp, 'hardware/board_safety/board_safety.kicad_pcb'], check=True, capture_output=True)
    dl = pymupdf.open(lp)
    pl = dl[0]
    bx = pymupdf.Rect()
    for dr in pl.get_drawings():
        bx |= dr['rect']
    pl.set_cropbox(pymupdf.Rect(bx.x0 - 6, bx.y0 - 6, bx.x1 + 6, bx.y1 + 6))
    dl.save(FIG + 'pcb_layer_%s_crop.pdf' % name)
    dl.save(FIG + 'pcb_layer_%s.pdf' % name)
    # appendix page: the layer with the top silkscreen and the outline
    ap = os.path.join(tmp, name + '_s.pdf')
    subprocess.run([K, 'pcb', 'export', 'pdf', '--layers', layer + ',F.Silkscreen,Edge.Cuts', '--mode-single', '-o', ap, 'hardware/board_safety/board_safety.kicad_pcb'], check=True, capture_output=True)
    shutil.copy(ap, FIG + 'layer4_%s.pdf' % name)
print('copper layers ok')

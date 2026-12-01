"""Draws the LTspice sheets of models/full_board/sheets as PNG images (same geometry as in LTspice) for a visual check.

    python hardware/tools/preview_ltspice_sheets.py <sheet> [out.png]      e.g. interface_tomco
"""
import sys, math
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, Arc

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / 'hardware/simulation/models/full_board/sheets'
LT = {'R0': ((1, 0), (0, 1)), 'R90': ((0, -1), (1, 0)), 'R180': ((-1, 0), (0, -1)), 'R270': ((0, 1), (-1, 0)),
      'M0': ((-1, 0), (0, 1)), 'M90': ((0, 1), (1, 0)), 'M180': ((1, 0), (0, -1)), 'M270': ((0, -1), (-1, 0))}
JUST = {'Left': 'left', 'Center': 'center', 'Right': 'right', 'VLeft': 'left', 'VCenter': 'center', 'VRight': 'right'}


def tr(m, o, p):
    return (o[0] + m[0][0] * p[0] + m[0][1] * p[1], o[1] + m[1][0] * p[0] + m[1][1] * p[1])


def draw_text(ax, x, y, j, size, txt, rot=0):
    vert = j.startswith('V')
    ax.text(x, y, txt, fontsize={0: 3, 1: 3.2, 2: 4.4, 3: 5.5, 4: 7, 5: 9}.get(size, 4.4), ha=JUST.get(j, 'left'), va='center',
            rotation=90 if vert else rot, color='#444', clip_on=True)


def main(sheet, out):
    fig, ax = plt.subplots(figsize=(22, 15.5))
    cache = {}

    def asy(name):
        if name not in cache:
            cache[name] = (D / (name + '.asy')).read_text(errors='replace').splitlines()
        return cache[name]
    cur = None
    for l in (D / (sheet + '.asc')).read_text(errors='replace').splitlines():
        t = l.split(None, 5)
        if not t:
            continue
        if t[0] == 'WIRE':
            ax.plot([int(t[1]), int(t[3])], [int(t[2]), int(t[4])], color='#006400', lw=0.8)
        elif t[0] == 'FLAG':
            x, y = int(t[1]), int(t[2])
            ax.plot([x], [y], 's', color='#a00', ms=1.5)
            ax.text(x + 4, y - 6, t[3], fontsize=3.6, color='#a00', ha='left', va='bottom')
        elif t[0] == 'LINE':
            ax.plot([int(t[2]), int(t[4])], [int(t[3]), int(t[5])], color='#555', lw=0.7)
        elif t[0] == 'TEXT':
            parts = l.split(None, 4)
            x, y, j, size = int(parts[1]), int(parts[2]), parts[3], int(parts[4].split()[0]) if parts[4].split()[0].isdigit() else 2
            txt = l.split(';', 1)[1] if ';' in l else ''
            draw_text(ax, x, y, j, size, txt.replace('\\n', '\n'))
        elif t[0] == 'SYMBOL':
            name, ox, oy, code = t[1], int(t[2]), int(t[3]), t[4]
            m = LT[code]
            o = (ox, oy)
            for g in asy(name):
                a = g.split()
                if not a:
                    continue
                if a[0] == 'LINE':
                    p, q = tr(m, o, (int(a[2]), int(a[3]))), tr(m, o, (int(a[4]), int(a[5])))
                    ax.plot([p[0], q[0]], [p[1], q[1]], color='#800', lw=0.7)
                elif a[0] == 'RECTANGLE':
                    xs = [int(a[2]), int(a[4])]; ys = [int(a[3]), int(a[5])]
                    pts = [tr(m, o, (xs[i], ys[j])) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1), (0, 0))]
                    ax.plot([p[0] for p in pts], [p[1] for p in pts], color='#800', lw=0.7)
                elif a[0] == 'CIRCLE':
                    x0, y0, x1, y1 = (int(v) for v in a[2:6])
                    c = tr(m, o, ((x0 + x1) / 2, (y0 + y1) / 2))
                    ax.add_patch(Ellipse(c, abs(x1 - x0), abs(y1 - y0), fill=False, ec='#800', lw=0.7))
                elif a[0] == 'ARC':
                    x0, y0, x1, y1, xs_, ys_, xe_, ye_ = (int(v) for v in a[2:10])
                    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                    r = abs(x1 - x0) / 2
                    a0 = math.degrees(math.atan2(ys_ - cy, xs_ - cx)); a1 = math.degrees(math.atan2(ye_ - cy, xe_ - cx))
                    # arc drawn counter-clockwise on screen (y down): sample points
                    n = 24
                    d = (a0 - a1) % 360
                    pts = [(cx + r * math.cos(math.radians(a0 - d * i / n)), cy + r * math.sin(math.radians(a0 - d * i / n))) for i in range(n + 1)]
                    pts = [tr(m, o, p) for p in pts]
                    ax.plot([p[0] for p in pts], [p[1] for p in pts], color='#800', lw=0.7)
                elif a[0] == 'TEXT':
                    pp = tr(m, o, (int(a[1]), int(a[2])))
                    draw_text(ax, pp[0], pp[1], a[3], 1, ' '.join(a[5:]))
                elif a[0] == 'PIN':
                    p = tr(m, o, (int(a[1]), int(a[2])))
                    ax.plot([p[0]], [p[1]], 'o', color='#00a', ms=1.2)
    ax.set_aspect('equal')
    ax.invert_yaxis()
    ax.axis('off')
    fig.tight_layout()
    fig.savefig(out, dpi=100)
    print(out)


if __name__ == '__main__':
    s = sys.argv[1]
    main(s, sys.argv[2] if len(sys.argv) > 2 else str(D / (s + '_apercu.png')))

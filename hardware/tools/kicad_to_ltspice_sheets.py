"""Converts each KiCad schematic sheet of hardware/board_safety into an LTspice sheet that reproduces it one to one:
symbol graphics and pins at the KiCad positions, wires, global labels, power symbols, notes and reference/value texts.

    python hardware/tools/kicad_to_ltspice_sheets.py            (from the circuit_safety root)

Output: hardware/simulation/models/full_board/sheets/<sheet>.asc and the symbols <ref>.asy used by the sheets.
Coordinates: one KiCad half-grid step (0.635 mm) is 8 LTspice units, so every pin and wire end falls on the same point.
"""
import sys, os, glob, math, re, json, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'hardware/tools'))
import kicad_edit as k

SRC = ROOT / 'hardware/board_safety'
CC = ROOT / 'hardware/simulation/models/full_board'
OUT = CC / 'sheets'
STEP = 0.635
S = 8 / STEP                      # LTspice units per millimetre (12.598)
CONV = dict(mirror_first=False)    # order of mirror and rotation in the KiCad placement (validated by the connectivity check)


def u(v):
    """sheet coordinate (mm) -> LTspice integer on the 8-unit grid"""
    return int(round(float(v) / STEP)) * 8


def g(v):
    """free geometry (mm) -> LTspice integer"""
    return int(round(float(v) * S))


def fl(n):
    return float(n)


# LTspice orientation -> 2x2 matrix in the y-down frame (measured with LTspice -netlist)
LT_MATS = {'R0': ((1, 0), (0, 1)), 'R90': ((0, -1), (1, 0)), 'R180': ((-1, 0), (0, -1)), 'R270': ((0, 1), (-1, 0)),
           'M0': ((-1, 0), (0, 1)), 'M90': ((0, 1), (1, 0)), 'M180': ((1, 0), (0, -1)), 'M270': ((0, -1), (-1, 0))}


def mmul(a, b):
    return tuple(tuple(sum(a[i][k_] * b[k_][j] for k_ in range(2)) for j in range(2)) for i in range(2))


def kicad_matrix(rot, mirror):
    """matrix acting on base coordinates b = (x, -y_up) (y-down), for a KiCad instance (rotation counter-clockwise on screen)"""
    rots = {0: ((1, 0), (0, 1)), 90: ((0, 1), (-1, 0)), 180: ((-1, 0), (0, -1)), 270: ((0, -1), (1, 0))}
    mir = {None: ((1, 0), (0, 1)), 'x': ((1, 0), (0, -1)), 'y': ((-1, 0), (0, 1))}
    R, M = rots[int(rot) % 360], mir[mirror]
    return mmul(R, M) if CONV['mirror_first'] else mmul(M, R)


def lt_code(mat):
    for name, m in LT_MATS.items():
        if m == mat:
            return name
    raise ValueError(mat)


def apply(mat, p):
    return (mat[0][0] * p[0] + mat[0][1] * p[1], mat[1][0] * p[0] + mat[1][1] * p[1])


def xy(n):
    return fl(n[1]), fl(n[2])


def effects(n):
    e = k.get(n, 'effects')
    size, hide, just = 1.27, False, []
    if e:
        f = k.get(e, 'font')
        if f and k.get(f, 'size'):
            size = fl(k.get(f, 'size')[1])
        if k.get(e, 'hide') and k.get(e, 'hide')[1] == 'yes':
            hide = True
        if 'hide' in e:
            hide = True
        j = k.get(e, 'justify')
        if j:
            just = [str(x) for x in j[1:]]
    return size, hide, just


def tsize(mm):
    return 2 if mm <= 1.4 else 3 if mm <= 2.0 else 4 if mm <= 2.8 else 5


def netname(s):
    s = str(s).strip()
    if s in ('GND',):
        return '0'
    return re.sub(r'\s+', '_', s)


# ------------------------------------------------------------------ library symbols
class Lib:
    def __init__(self, node):
        self.name = str(node[1])
        self.node = node
        pn = k.get(node, 'pin_names')
        self.names_offset = 0.508
        self.names_hide = False
        if pn:
            o = k.get(pn, 'offset')
            if o:
                self.names_offset = fl(o[1])
            self.names_hide = ('hide' in pn) or bool(k.get(pn, 'hide') and k.get(pn, 'hide')[1] == 'yes')
        pnum = k.get(node, 'pin_numbers')
        self.numbers_hide = False
        if pnum:
            self.numbers_hide = ('hide' in pnum) or bool(k.get(pnum, 'hide') and k.get(pnum, 'hide')[1] == 'yes')
        self.units = collections.defaultdict(list)       # unit -> sub-symbols
        for s in k.kids(node, 'symbol'):
            m = re.match(r'.*_(\d+)_(\d+)$', str(s[1]))
            u_, st = int(m[1]), int(m[2])
            if st in (0, 1):
                self.units[u_].append(s)
        self.power = False
        pw = k.get(node, 'power')
        self.power = pw is not None

    def parts(self, unit):
        return self.units.get(0, []) + self.units.get(unit, [])


def pin_hidden(p):
    h = k.get(p, 'hide')
    return ('hide' in p) or bool(h and h[1] == 'yes')


def pin_geom(p):
    a = k.get(p, 'at')
    x, y, ang = fl(a[1]), fl(a[2]), fl(a[3])
    L = fl(k.get(p, 'length')[1])
    return x, y, ang, L


def base(x_mm, y_up_mm):
    return (x_mm, -y_up_mm)


def asy_text(lib, parts):
    """body of the .asy for the given sub-symbols (base frame y-down, LTspice units)"""
    L = []
    pins = []
    for sub in parts:
        for it in sub:
            if not isinstance(it, list):
                continue
            t = it[0]
            if t == 'rectangle':
                x1, y1 = xy(k.get(it, 'start')); x2, y2 = xy(k.get(it, 'end'))
                L.append('RECTANGLE Normal %d %d %d %d' % (g(x1), g(-y1), g(x2), g(-y2)))
            elif t == 'polyline':
                pts = [xy(q) for q in k.get(it, 'pts')[1:]]
                for a, b in zip(pts, pts[1:]):
                    L.append('LINE Normal %d %d %d %d' % (g(a[0]), g(-a[1]), g(b[0]), g(-b[1])))
            elif t == 'circle':
                cx, cy = xy(k.get(it, 'center')); r = fl(k.get(it, 'radius')[1])
                L.append('CIRCLE Normal %d %d %d %d' % (g(cx - r), g(-(cy + r)), g(cx + r), g(-(cy - r))))
            elif t == 'arc':
                a, m, b = xy(k.get(it, 'start')), xy(k.get(it, 'mid')), xy(k.get(it, 'end'))
                ax, ay = a; mx, my = m; bx, by = b
                d = 2 * (ax * (my - by) + mx * (by - ay) + bx * (ay - my))
                if abs(d) < 1e-9:
                    L.append('LINE Normal %d %d %d %d' % (g(ax), g(-ay), g(bx), g(-by))); continue
                ux = ((ax * ax + ay * ay) * (my - by) + (mx * mx + my * my) * (by - ay) + (bx * bx + by * by) * (ay - my)) / d
                uy = ((ax * ax + ay * ay) * (bx - mx) + (mx * mx + my * my) * (ax - bx) + (bx * bx + by * by) * (mx - ax)) / d
                r = math.hypot(ax - ux, ay - uy)
                cross = (mx - ax) * (by - my) - (my - ay) * (bx - mx)      # >0 : start -> mid -> end is counter-clockwise (y up)
                s_, e_ = (a, b) if cross > 0 else (b, a)
                L.append('ARC Normal %d %d %d %d %d %d %d %d' % (g(ux - r), g(-(uy + r)), g(ux + r), g(-(uy - r)),
                                                                  g(s_[0]), g(-s_[1]), g(e_[0]), g(-e_[1])))
            elif t == 'pin':
                pins.append(it)
    pin_lines = []
    for p in pins:
        x, y, ang, ln = pin_geom(p)
        ex, ey = x + ln * math.cos(math.radians(ang)), y + ln * math.sin(math.radians(ang))
        L.append('LINE Normal %d %d %d %d' % (u(x), -u(y), g(ex), g(-ey)))
    return L, pins


def build_asy(ref, lib, unit, order):
    parts = lib.parts(unit)
    L, pins = asy_text(lib, parts)
    out = ['Version 4', 'SymbolType CELL'] + L
    for p in pins:
        x, y, ang, ln = pin_geom(p)
        num = str(k.get(p, 'number')[1])
        name = str(k.get(p, 'name')[1])
        side = {0: 'LEFT', 180: 'RIGHT', 90: 'BOTTOM', 270: 'TOP'}.get(int(round(ang)) % 360, 'NONE')
        # PIN justification tells on which side of the pin end the pin name is drawn: outside the body
        out.append('PIN %d %d NONE 0' % (u(x), -u(y)))
        out.append('PINATTR PinName %s' % (num if name in ('~', '') else '%s:%s' % (name, num)))
        out.append('PINATTR SpiceOrder %d' % order.get(num, 100 + len(out)))
    # pin names inside the body, numbers beside the connection end
    for p in pins:
        x, y, ang, ln = pin_geom(p)
        num = str(k.get(p, 'number')[1]); name = str(k.get(p, 'name')[1])
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        hidden = pin_hidden(p)
        if hidden:
            continue
        if name not in ('~', '') and not lib.names_hide:
            ix, iy = x + (ln + lib.names_offset) * dx, y + (ln + lib.names_offset) * dy
            j = 'Left' if dx > 0.5 else 'Right' if dx < -0.5 else 'Center'
            vert = abs(dy) > 0.5
            out.append('TEXT %d %d %s%s 1 %s' % (g(ix), -g(iy) if False else -g(iy), 'V' if vert else '', j, name))
        if not lib.numbers_hide:
            mx, my = x + ln * 0.5 * dx, y + ln * 0.5 * dy
            if abs(dx) > 0.5:
                out.append('TEXT %d %d Center 1 %s' % (g(mx), -g(my + 0.8), num))
            else:
                out.append('TEXT %d %d VCenter 1 %s' % (g(mx - 0.8), -g(my), num))
    out += ['SYMATTR Prefix X', 'SYMATTR InstName U', 'SYMATTR Value %s' % ref]
    return '\n'.join(out) + '\n'


# ------------------------------------------------------------------ sheets
def read_nets():
    """(reference, pin) -> KiCad net name, from the exported netlist stored next to the sheets"""
    import xml.etree.ElementTree as E
    nets = {}
    x = CC / 'model/source_netlist.xml'
    if x.exists():
        for n in E.parse(x).getroot().findall('./nets/net'):
            for nd in n.findall('node'):
                nets[(nd.get('ref'), nd.get('pin'))] = n.get('name')
    return nets


def safe(n):
    return re.sub(r'[^A-Za-z0-9_+.\-]', '_', n)


def read_order():
    """SpiceOrder of every pin of the existing generic wrappers (pin number -> order), kept so the symbols stay usable with parts.lib"""
    order = {}
    d = CC / 'components/symbols'
    for f in d.glob('part_*.asy'):
        ref = f.stem[5:]
        cur = None
        o = {}
        for l in f.read_text(errors='replace').splitlines():
            if l.startswith('PINATTR PinName'):
                nm = l.split(None, 2)[2]
                cur = nm.split(':')[-1]
            elif l.startswith('PINATTR SpiceOrder') and cur is not None:
                o[cur] = int(l.split()[2])
        order[ref] = o
    return order


def convert_sheet(path, order, lib_cache, asy_out):
    r = k.parse(open(path, encoding='utf8').read())
    libs = {}
    for s in k.kids(k.get(r, 'lib_symbols'), 'symbol'):
        libs[str(s[1])] = Lib(s)
    title = k.get(r, 'title_block')
    ttl = str(k.get(title, 'title')[1]) if title and k.get(title, 'title') else path.stem
    paper = str(k.get(r, 'paper')[1])
    W, H = {'A4': (297, 210), 'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594)}.get(paper, (420, 297))
    lines = ['Version 4', 'SHEET 1 %d %d' % (u(W) + 16, u(H) + 16)]
    wires = []
    flags = []
    texts = []
    pinpts = []         # (ref, pin, x, y, hidden)
    syms = []
    dnp_marks = []
    # wires
    for w in k.kids(r, 'wire'):
        pts = [xy(q) for q in k.get(w, 'pts')[1:]]
        for a, b in zip(pts, pts[1:]):
            wires.append(((u(a[0]), u(a[1])), (u(b[0]), u(b[1]))))
    jun = {(u(fl(k.get(j, 'at')[1])), u(fl(k.get(j, 'at')[2]))) for j in k.kids(r, 'junction')}
    # symbols
    for s in k.kids(r, 'symbol'):
        lid = str(k.get(s, 'lib_id')[1])
        lib = libs[lid]
        a = k.get(s, 'at')
        X, Y, rot = fl(a[1]), fl(a[2]), int(round(fl(a[3])))
        mr = k.get(s, 'mirror')
        mirror = str(mr[1]) if mr else None
        unit = int(k.get(s, 'unit')[1]) if k.get(s, 'unit') else 1
        ref = str(k.prop(s, 'Reference')[2])
        val = str(k.prop(s, 'Value')[2])
        mat = kicad_matrix(rot, mirror)
        parts = lib.parts(unit)
        pins = [p for sub in parts for p in k.kids(sub, 'pin')]
        if lib.power and lid.endswith('PWR_FLAG'):
            continue                # ERC marker, not a net
        if lib.power:
            # power symbol: a net flag at its pin
            for p in pins:
                px, py, _, _ = pin_geom(p)
                bx, by = apply(mat, base(px, py))
                x, y = u(X) + int(round(bx * 0)) + 0, 0
                sx, sy = u(X + (bx)), u(Y + by)
                flags.append((sx, sy, netname(val)))
            continue
        multi = len(lib.units) > 2 or (len([x for x in lib.units if x != 0]) > 1)
        name = ref if not multi else '%s_u%d' % (ref, unit)
        if name not in asy_out:
            asy_out[name] = build_asy(ref, lib, unit, {str(k.get(p, 'number')[1]): i + 1 for i, p in enumerate(pins)})
        code = lt_code(mat)
        syms.append((name, u(X), u(Y), code, ref, lid))
        dnp = k.get(s, 'dnp')
        if dnp and dnp[1] == 'yes':
            pts_ = [(u(X + apply(mat, base(pin_geom(p)[0], pin_geom(p)[1]))[0]), u(Y + apply(mat, base(pin_geom(p)[0], pin_geom(p)[1]))[1])) for p in pins]
            if pts_:
                x0_, x1_ = min(q[0] for q in pts_), max(q[0] for q in pts_)
                y0_, y1_ = min(q[1] for q in pts_), max(q[1] for q in pts_)
                cx_, cy_ = (x0_ + x1_) // 2, (y0_ + y1_) // 2
                hx_, hy_ = max((x1_ - x0_) // 2, 24), max((y1_ - y0_) // 2, 24)
                dnp_marks.append((cx_ - hx_, cy_ - hy_, cx_ + hx_, cy_ + hy_))
        for p in pins:
            px, py, _, _ = pin_geom(p)
            bx, by = apply(mat, base(px, py))
            pinpts.append((ref, str(k.get(p, 'number')[1]), u(X + bx), u(Y + by), pin_hidden(p)))
        # reference and value as free texts at the KiCad property positions
        for pn in ('Reference', 'Value'):
            pr = k.prop(s, pn)
            size, hide, just = effects(pr)
            if hide:
                continue
            pa = k.get(pr, 'at')
            tx, ty, tang = fl(pa[1]), fl(pa[2]), fl(pa[3]) if len(pa) > 3 else 0
            txt = str(pr[2])
            if pn == 'Reference' and len([x for x in lib.units if x != 0]) > 1:
                txt += chr(64 + unit)            # KiCad shows U107A, U107B for the units of one part
            j = 'Left' if 'left' in just else 'Right' if 'right' in just else 'Center'
            vert = int(round(tang)) % 180 == 90
            texts.append('TEXT %d %d %s%s %d ;%s' % (u(tx), u(ty), 'V' if vert else '', j, tsize(size), txt))
        # no-connect style: nothing
    # global labels
    for gl in k.kids(r, 'global_label'):
        a = k.get(gl, 'at')
        flags.append((u(fl(a[1])), u(fl(a[2])), netname(gl[1])))
    for gl in k.kids(r, 'label') + k.kids(r, 'hierarchical_label'):
        a = k.get(gl, 'at')
        flags.append((u(fl(a[1])), u(fl(a[2])), netname(gl[1])))
    # no connect marks
    nc = []
    for n_ in k.kids(r, 'no_connect'):
        a = k.get(n_, 'at')
        nc.append((u(fl(a[1])), u(fl(a[2]))))
    # notes
    for t in k.kids(r, 'text'):
        a = k.get(t, 'at')
        size, hide, just = effects(t)
        txt = str(t[1]).replace('\n', '\\n')
        j = 'Left' if 'right' not in just and 'center' not in just else 'Right' if 'right' in just else 'Center'
        texts.append('TEXT %d %d Left %d ;%s' % (u(fl(a[1])), u(fl(a[2])), tsize(size), txt))
    # hierarchical sheet boxes (root sheet)
    for sh in k.kids(r, 'sheet'):
        a = k.get(sh, 'at'); sz = k.get(sh, 'size')
        x0, y0 = u(fl(a[1])), u(fl(a[2])); x1, y1 = u(fl(a[1]) + fl(sz[1])), u(fl(a[2]) + fl(sz[2]))
        nm = str(k.prop(sh, 'Sheetname')[2]); fn = str(k.prop(sh, 'Sheetfile')[2])
        for q in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
            lines.append('LINE Normal %d %d %d %d' % q)
        texts.append('TEXT %d %d Left 2 ;%s' % (x0, y0 - 16, nm))
        texts.append('TEXT %d %d Left 1 ;File: %s' % (x0, y1 + 24, fn))
        for pnode in k.kids(sh, 'pin'):
            pa = k.get(pnode, 'at')
            texts.append('TEXT %d %d Left 1 ;%s' % (u(fl(pa[1])), u(fl(pa[2])), pnode[1]))
    # split wires at junctions and where a pin / wire end lies inside another wire
    cut_points = set(jun) | {(x, y) for _, _, x, y, _ in pinpts} | {(x, y) for x, y, _ in flags}
    for a, b in wires:
        cut_points.add(a); cut_points.add(b)
    final = []
    for a, b in wires:
        pts = [a, b]
        for c in cut_points:
            if c in (a, b):
                continue
            if on_segment(a, b, c):
                pts.append(c)
        pts = sorted(set(pts), key=lambda p: (p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)
        for p, q in zip(pts, pts[1:]):
            final.append((p, q))
    for p, q in sorted(set(final)):
        lines.append('WIRE %d %d %d %d' % (p[0], p[1], q[0], q[1]))
    # LTspice ignores a wire that only joins pins of the same symbol (pin to pin inside the symbol): name those pins with their
    # KiCad net so the connection survives
    by_inst = collections.defaultdict(dict)
    for ref_, pin_, x_, y_, h_ in pinpts:
        by_inst[ref_].setdefault((x_, y_), pin_)
    nets = read_nets()
    have = {(fx, fy) for fx, fy, _ in flags}
    for ref_, pl in by_inst.items():
        for p, q in final:
            if p in pl and q in pl and p != q:
                for pt in (p, q):
                    nm = nets.get((ref_, pl[pt]))
                    if nm and pt not in have:
                        flags.append((pt[0], pt[1], netname(safe(nm))))
                        have.add(pt)
    for x, y, n in flags:
        lines.append('FLAG %d %d %s' % (x, y, n))
    seen_ref = set()
    for name, x, y, code, ref, lid in syms:
        lines.append('SYMBOL %s %d %d %s' % (name, x, y, code))
        # one instance name per placed unit (LTspice refuses two instances with the same name); the suffix is removed by the checks
        lines.append('SYMATTR InstName %s' % (ref if ref not in seen_ref else name))
        seen_ref.add(ref)
        lines.append('WINDOW 0 0 0 Invisible 0')
        lines.append('WINDOW 3 0 0 Invisible 0')
    for x0_, y0_, x1_, y1_ in dnp_marks:
        lines.append('LINE Normal %d %d %d %d' % (x0_, y0_, x1_, y1_))
        lines.append('LINE Normal %d %d %d %d' % (x0_, y1_, x1_, y0_))
    for x, y in nc:
        d = 4
        lines.append('LINE Normal %d %d %d %d' % (x - d, y - d, x + d, y + d))
        lines.append('LINE Normal %d %d %d %d' % (x - d, y + d, x + d, y - d))
    # sheet frame and title block as in KiCad (10 mm margin)
    fx0, fy0, fx1, fy1 = u(10), u(10), u(W - 10), u(H - 10)
    for q in ((fx0, fy0, fx1, fy0), (fx1, fy0, fx1, fy1), (fx1, fy1, fx0, fy1), (fx0, fy1, fx0, fy0)):
        lines.append('LINE Normal %d %d %d %d' % q)
    tx0, ty0 = u(W - 10 - 110), u(H - 10 - 32)
    for q in ((tx0, ty0, fx1, ty0), (tx0, ty0, tx0, fy1)):
        lines.append('LINE Normal %d %d %d %d' % q)
    tb = k.get(r, 'title_block')
    def tbv(key):
        n_ = k.get(tb, key) if tb else None
        return str(n_[1]) if n_ else ''
    texts.append('TEXT %d %d Left 3 ;Title: %s' % (tx0 + 16, ty0 + 40, tbv('title')))
    texts.append('TEXT %d %d Left 2 ;File: %s' % (tx0 + 16, ty0 + 88, path.name))
    texts.append('TEXT %d %d Left 2 ;Size: %s   Date: %s   Rev: %s' % (tx0 + 16, ty0 + 136, paper, tbv('date'), tbv('rev')))
    texts.append('TEXT %d %d Left 2 ;%s' % (tx0 + 16, ty0 + 184, tbv('company')))
    lines += texts
    return '\n'.join(lines) + '\n', dict(symbols=syms, flags=flags, wires=final, pins=pinpts)


def on_segment(a, b, c):
    (x1, y1), (x2, y2), (x, y) = a, b, c
    if x1 == x2 == x:
        return min(y1, y2) < y < max(y1, y2)
    if y1 == y2 == y:
        return min(x1, x2) < x < max(x1, x2)
    return False


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    order = read_order()
    asy_all = {}
    info = {}
    for f in sorted(SRC.glob('*.kicad_sch')):
        txt, meta = convert_sheet(f, order, {}, asy_all)
        (OUT / (f.stem + '.asc')).write_text(txt, encoding='ascii', errors='replace')
        info[f.stem] = meta
        print(f.stem, len(meta['symbols']), 'symbols', len(meta['wires']), 'wire segments', len(meta['flags']), 'flags')
    for n, t in asy_all.items():
        (OUT / (n + '.asy')).write_text(t, encoding='ascii', errors='replace')
    return info


if __name__ == '__main__':
    main()

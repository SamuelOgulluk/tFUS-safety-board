"""Computes, for each block, the crop boxes (in mm on the schematic sheet) used to cut vector extracts out of schematic_all.pdf.
The boxes follow the real extent of the symbols (library body and pins, with rotation and mirroring), plus a margin for labels.
Run from the project root: python documentation/board_documentation/src/gen_crops.py"""
import sys, json, math
sys.path.insert(0, 'hardware/tools')
sys.path.insert(0, 'documentation/board_documentation/src')
from kicad_edit import w, kids, get
from groups import G

PAGE = {'board_safety': 1, 'mesures_rms': 2, 'detection_rapide': 3, 'interverrouillage': 4, 'interface_tomco': 5,
        'monitoring_adc': 6, 'support_nucleo': 7, 'coupure_transducteur': 8}
PW = {1: 420, 2: 297, 3: 594, 4: 420, 5: 297, 6: 420, 7: 420, 8: 420}
PH = {1: 297, 2: 210, 3: 420, 4: 297, 5: 210, 6: 297, 7: 297, 8: 297}
MX, MY = 22.0, 11.0     # margins (labels extend sideways)


def num(x):
    return float(x)


def lib_points(libsym, unit):
    pts = []
    for sub in kids(libsym, 'symbol'):
        name = str(sub[1])
        parts = name.rsplit('_', 2)
        try:
            u = int(parts[-2])
        except Exception:
            u = 0
        if u not in (0, unit):
            continue
        for it in sub:
            if not isinstance(it, list) or not it:
                continue
            k = it[0]
            if k == 'rectangle':
                s, e = get(it, 'start'), get(it, 'end')
                pts += [(num(s[1]), num(s[2])), (num(e[1]), num(e[2]))]
            elif k == 'polyline':
                for xy in kids(get(it, 'pts'), 'xy'):
                    pts.append((num(xy[1]), num(xy[2])))
            elif k == 'circle':
                c, r = get(it, 'center'), num(get(it, 'radius')[1])
                pts += [(num(c[1]) - r, num(c[2]) - r), (num(c[1]) + r, num(c[2]) + r)]
            elif k == 'arc':
                for kk in ('start', 'mid', 'end'):
                    a = get(it, kk)
                    pts.append((num(a[1]), num(a[2])))
            elif k == 'pin':
                at, ln = get(it, 'at'), num(get(it, 'length')[1])
                x, y, a = num(at[1]), num(at[2]), math.radians(num(at[3]))
                pts += [(x, y), (x + ln * math.cos(a), y + ln * math.sin(a))]
    return pts


def inst_bbox(sym, libs):
    lid = str(get(sym, 'lib_id')[1])
    unit = int(get(sym, 'unit')[1]) if get(sym, 'unit') else 1
    at = get(sym, 'at')
    ax_, ay, ang = num(at[1]), num(at[2]), math.radians(num(at[3]) if len(at) > 3 else 0)
    mir = get(sym, 'mirror')
    mir = str(mir[1]) if mir else ''
    ls = libs.get(lid)
    pts = lib_points(ls, unit) if ls is not None else []
    if not pts:
        return [ax_ - 4, ay - 4, ax_ + 4, ay + 4]
    xs, ys = [], []
    for x, y in pts:
        if mir == 'x':
            y = -y
        if mir == 'y':
            x = -x
        xr = x * math.cos(ang) - y * math.sin(ang)
        yr = x * math.sin(ang) + y * math.cos(ang)
        xs.append(ax_ + xr)
        ys.append(ay - yr)
    return [min(xs), min(ys), max(xs), max(ys)]


NET = json.load(open('documentation/board_documentation/src/net.json', encoding='utf8'))['comps']


def is_supply(n):
    return n.startswith(('+', 'GND', 'unconnected')) or n == 'ADC_REF_3V'


def unit_pins(libsym, unit):
    out = []
    for sub in kids(libsym, 'symbol'):
        parts = str(sub[1]).rsplit('_', 2)
        try:
            u = int(parts[-2])
        except Exception:
            u = 0
        if u in (0, unit):
            out += [str(get(p, 'number')[1]) for p in kids(sub, 'pin')]
    return out


boxes = {}
aux = {}   # supply-only units (power pins, unused gates) and decoupling capacitors
for sh in PAGE:
    r = w.parse(open('hardware/board_safety/%s.kicad_sch' % sh, encoding='utf8').read())
    libs = {str(s[1]): s for s in kids(get(r, 'lib_symbols'), 'symbol')}
    d = {}
    for s in kids(r, 'symbol'):
        if not get(s, 'lib_id'):
            continue
        refs = [p for p in kids(s, 'property') if p[1] == 'Reference']
        if not refs:
            continue
        ref = str(refs[0][2])
        box = inst_bbox(s, libs)
        d.setdefault(ref, []).append(box)
        ls = libs.get(str(get(s, 'lib_id')[1]))
        pins = NET.get(ref, {}).get('pins', {})
        used = [pins[p][0] for p in unit_pins(ls, int(get(s, 'unit')[1]) if get(s, 'unit') else 1) if p in pins] if ls is not None else []
        if used and all(is_supply(n) for n in used):
            aux.setdefault(sh, []).append((ref, tuple(box)))
    boxes[sh] = d


def overlap(a, b, gx=2 * MX, gy=2 * MY):
    return a[0] - gx < b[2] and b[0] - gx < a[2] and a[1] - gy < b[3] and b[1] - gy < a[3]


def union(a, b):
    return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]


out = {}
for g in G:
    bb = [b for r in g['refs'] for b in boxes[g['sheet']].get(r, [])]
    # leave supply-only units and decoupling capacitors out of the extract (kept in the power blocks, whose capacitors are functional)
    skip = set(aux.get(g['sheet'], []))
    main = [b for r in g['refs'] for b in boxes[g['sheet']].get(r, []) if (r, tuple(b)) not in skip or (g['id'].startswith('P') and r[0] == 'C')]
    if main:
        bb = main
    # of a multi-unit part, keep only the units drawn next to the other parts of the block
    gap = lambda a, b: math.hypot(max(0, a[0] - b[2], b[0] - a[2]), max(0, a[1] - b[3], b[1] - a[3]))
    single = [boxes[g['sheet']][r][0] for r in g['refs'] if len(boxes[g['sheet']].get(r, [])) == 1 and (r, tuple(boxes[g['sheet']][r][0])) not in skip]
    if len(single) >= 3:
        multi = {tuple(b) for r in g['refs'] if len(boxes[g['sheet']].get(r, [])) > 1 for b in boxes[g['sheet']][r]}
        bb = [b for b in bb if tuple(b) not in multi or min(gap(b, o) for o in single) <= 30] or bb
    if not bb:
        print('no position', g['id'])
        continue
    cl = [list(b) for b in bb]
    merged = True
    while merged:
        merged = False
        for i in range(len(cl)):
            for j in range(i + 1, len(cl)):
                if overlap(cl[i], cl[j]):
                    cl[i] = union(cl[i], cl.pop(j))
                    merged = True
                    break
            if merged:
                break
    while len(cl) > 3:   # keep at most three extracts: merge the two closest
        best = None
        for i in range(len(cl)):
            for j in range(i + 1, len(cl)):
                dx = max(0, max(cl[i][0], cl[j][0]) - min(cl[i][2], cl[j][2]))
                dy = max(0, max(cl[i][1], cl[j][1]) - min(cl[i][3], cl[j][3]))
                dd = math.hypot(dx, dy)
                if best is None or dd < best[0]:
                    best = (dd, i, j)
        _, i, j = best
        cl[i] = union(cl[i], cl.pop(j))
    cl.sort(key=lambda b: (round(b[1] / 40), b[0]))
    pg = PAGE[g['sheet']]
    res = []
    others = [bx for rr, lst in boxes[g['sheet']].items() if not rr.startswith('#') for bx in lst]
    for b in cl:
        x0, y0, x1, y1 = max(b[0] - MX, 0), max(b[1] - MY, 0), min(b[2] + MX, PW[pg]), min(b[3] + MY, PH[pg])
        for _ in range(4):   # never cut a symbol in two: grow the box to take in symbols that it only partly contains
            grown = False
            for o in others:
                inter_w = min(x1, o[2]) - max(x0, o[0])
                inter_h = min(y1, o[3]) - max(y0, o[1])
                if inter_w <= 0.5 or inter_h <= 0.5:
                    continue
                inside = o[0] >= x0 and o[2] <= x1 and o[1] >= y0 and o[3] <= y1
                if inside:
                    continue
                nx0, ny0, nx1, ny1 = min(x0, o[0] - 2), min(y0, o[1] - 2), max(x1, o[2] + 2), max(y1, o[3] + 2)
                nx0, ny0, nx1, ny1 = max(nx0, 0), max(ny0, 0), min(nx1, PW[pg]), min(ny1, PH[pg])
                if nx1 - nx0 > 175 or ny1 - ny0 > 115:
                    continue
                x0, y0, x1, y1 = nx0, ny0, nx1, ny1
                grown = True
            if not grown:
                break
        res.append([round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)])
    out[g['id']] = dict(page=pg, boxes=res, pw=PW[pg], ph=PH[pg])
json.dump(out, open('documentation/board_documentation/src/crops.json', 'w'))
print(len(out), 'blocks')

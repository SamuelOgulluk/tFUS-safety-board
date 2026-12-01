"""Place et route sur le PCB les cinq composants optionnels (DNP) ajoutes au schema par add_options_reglables_20261116.py.

Rien d'existant n'est deplace ni modifie : on ajoute seulement des empreintes, de courtes pistes et, au besoin, un via de masse.
Pour chaque composant, le script cherche autour de l'ancre l'emplacement libre (pastilles, pistes, vias, contour, cour des
autres empreintes) qui donne les liaisons les plus courtes vers le cuivre existant du meme net, en respectant les distances de la carte
(0,25 mm general, 1,25 mm pour les nets haute tension, regle HV_1p25 du fichier .kicad_dru). Aucun via dans une pastille.
Usage : kicad python hardware/tools/pcb_options_reglables_20261116.py <dossier_projet> <netlist.xml>
Les plans 3 et 4 doivent ensuite etre recalcules (zones) avec le nom de fichier du projet pour charger les regles du .kicad_dru.
"""
import sys, math
import xml.etree.ElementTree as E
import pcbnew
from pcbnew import VECTOR2I, FromMM as mm, ToMM

D, NET = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(D + '/board_safety.kicad_pcb')
LIB = 'C:/Program Files/KiCad/10.0/share/kicad/footprints/'

X = E.parse(NET)
pins, comps, path = {}, {}, {}
for n in X.findall('./nets/net'):
    for p in n.findall('node'):
        pins[(p.get('ref'), p.get('pin'))] = n.get('name')
for c in X.findall('./components/comp'):
    comps[c.get('ref')] = c
    sp = c.find('sheetpath').get('tstamps') if c.find('sheetpath') is not None else '/'
    ts = (c.findtext('tstamps') or '').split()
    if ts:
        path[c.get('ref')] = sp.rstrip('/') + '/' + ts[0]

GROUPS = {}
for gid, names in {
    'SER': ['Net-(R177-Pad2)', 'Net-(U86-GOUT)', 'SER_G', 'SER_VH', 'SER_SRC'],
    'SHT': ['Net-(R181-Pad2)', 'Net-(U89-GOUT)', 'SHT_G', 'SHT_VH', 'SHT_SRC'],
    'RFIN': ['RF_AMP_IN', 'Net-(Q4-D)', 'Net-(D4-A1)'],
    'DUM': ['DUM_LOAD', 'DUM_G', 'DUM_SRC', 'DUM_VH', 'Net-(U99-GOUT)'],
}.items():
    for nm in names:
        GROUPS[nm] = gid


def clr(a, c):
    ga, gc = GROUPS.get(a), GROUPS.get(c)
    if (ga or gc) and ga != gc:
        if {ga, gc} == {'DUM', 'RFIN'}:
            return 0.25
        return 1.25
    return 0.25


def col(a, b_, c):
    return pcbnew.SHAPE.Collide(a, b_, c)


def seg(a, c, w):
    return pcbnew.SHAPE_SEGMENT(VECTOR2I(mm(a[0]), mm(a[1])), VECTOR2I(mm(c[0]), mm(c[1])), mm(w))


# ---- cuivre existant (hors zones) : (net, couches, forme, boite, type, objet)
ITEMS = []
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]


def bt(bx):
    return (bx.GetLeft(), bx.GetTop(), bx.GetRight(), bx.GetBottom())


def add_items(board):
    for t in board.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            r = t.GetWidth(pcbnew.F_Cu) / 2
            sh = pcbnew.SHAPE_CIRCLE(t.GetPosition(), int(r))
            ITEMS.append((t.GetNetname(), set(CU), sh, bt(sh.BBox()), 'via', t))
        else:
            ITEMS.append((t.GetNetname(), {t.GetLayer()}, t.GetEffectiveShape(), bt(t.GetBoundingBox()), 'trk', t))
    for fp in board.GetFootprints():
        for p in fp.Pads():
            ls = {l for l in CU if p.IsOnLayer(l)}
            if not ls:
                continue
            ly = next(iter(ls))
            ITEMS.append((p.GetNetname(), ls, p.GetEffectiveShape(ly), bt(p.GetBoundingBox()), 'pad', p))


add_items(b)
bb = b.GetBoardEdgesBoundingBox()
EDGE = [t for t in b.GetDrawings() if t.GetLayer() == pcbnew.Edge_Cuts]
COURT = []
for fp in b.GetFootprints():
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    bx = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
    COURT.append((fp.GetReference(), bx))


LOCAL = []


def collide(shape, layers, net, extra, region):
    """True si 'shape' (sur les couches 'layers', net 'net') viole une distance avec le cuivre existant ou 'extra'."""
    sb = bt(shape.BBox())
    for nm, ls, sh, bx, kind, obj in LOCAL + extra:
        if not (ls & layers):
            continue
        if nm == net and net != '':
            continue
        c = mm(clr(net, nm))
        if bx[0] - c > sb[2] or bx[2] + c < sb[0] or bx[1] - c > sb[3] or bx[3] + c < sb[1]:
            continue
        if col(sh, shape, c):
            return True
    return False


def near_edge(x, y, m=0.6):
    p = VECTOR2I(mm(x), mm(y))
    for t in EDGE:
        if col(t.GetEffectiveShape(), pcbnew.SHAPE_CIRCLE(p, mm(m)), 0):
            return True
    return not bb.Contains(p)


def pad_geom(donor_pads, x, y, ang):
    """position et forme des pastilles pour une empreinte de reference donnee placee en (x, y) avec rotation ang."""
    out = []
    for dp in donor_pads:
        dx, dy = ToMM(dp[0]), ToMM(dp[1])
        a = math.radians(ang)
        out.append((x + dx * math.cos(a) + dy * math.sin(a), y - dx * math.sin(a) + dy * math.cos(a)))
    return out


def load_fp(src):
    if isinstance(src, str):
        f = pcbnew.Cast_to_FOOTPRINT(b.FindFootprintByReference(src).Duplicate(True))
    else:
        f = pcbnew.FootprintLoad(LIB + src[0] + '.pretty', src[1])
        f.SetFPID(pcbnew.LIB_ID(src[0], src[1]))
    f.SetOrientationDegrees(0)
    f.SetPosition(VECTOR2I(0, 0))
    return f


def targets(net, layer, exclude_obj=None):
    """points de connexion possibles sur le cuivre F.Cu existant d'un net : (type, objet, point le plus proche en fonction de q)."""
    return [(k, o) for nm, ls, sh, bx, k, o in LOCAL if nm == net and pcbnew.F_Cu in ls and k != 'via']


def closest(kind, obj, q):
    if kind == 'trk':
        a, c = obj.GetStart(), obj.GetEnd()
        ax, ay, cx, cy = ToMM(a.x), ToMM(a.y), ToMM(c.x), ToMM(c.y)
        dx, dy = cx - ax, cy - ay
        L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((q[0] - ax) * dx + (q[1] - ay) * dy) / L))
        return (ax + t * dx, ay + t * dy)
    return (ToMM(obj.GetPosition().x), ToMM(obj.GetPosition().y))


def route_options(p, q, w):
    yield [p, q]
    yield [p, (q[0], p[1]), q]
    yield [p, (p[0], q[1]), q]


def try_route(p, net, w, extra, region, other_pad):
    best = None
    for kind, obj in targets(net, pcbnew.F_Cu):
        q = closest(kind, obj, p)
        d = math.hypot(q[0] - p[0], q[1] - p[1])
        if d > 12.0:
            continue
        for pts in route_options(p, q, w):
            ok = True
            segs = []
            for a, c in zip(pts, pts[1:]):
                if math.hypot(a[0] - c[0], a[1] - c[1]) < 1e-6:
                    continue
                sh = seg(a, c, w)
                if collide(sh, {pcbnew.F_Cu}, net, extra, region) or col(other_pad, sh, mm(clr(net, other_pad_net[0]))):
                    ok = False
                    break
                segs.append((a, c))
            if ok:
                L = sum(math.hypot(a[0] - c[0], a[1] - c[1]) for a, c in segs)
                if best is None or L < best[0]:
                    best = (L, segs)
    return best


def free_via(p, net, extra, region, avoid_pad):
    """via de masse a 0,9 a 2 mm de la pastille (jamais dans la pastille) ; renvoie (L, segs, position)."""
    best = None
    for r in (0.95, 1.2, 1.5, 1.9, 2.4):
        for k in range(16):
            a = math.radians(k * 22.5)
            v = (p[0] + r * math.cos(a), p[1] + r * math.sin(a))
            if near_edge(*v):
                continue
            vs = pcbnew.SHAPE_CIRCLE(VECTOR2I(mm(v[0]), mm(v[1])), mm(0.3))
            if collide(vs, set(CU), net, extra, region) or col(avoid_pad, vs, mm(0.25)):
                continue
            sh = seg(p, v, 0.25)
            if collide(sh, {pcbnew.F_Cu}, net, extra, region):
                continue
            L = r + 1.0
            if best is None or L < best[0]:
                best = (L, [(p, v)], v)
        if best:
            break
    return best


def place(ref, src, nets, anchor, radius, width, via_for_second=None):
    """nets = (net1, net2) pour les pastilles 1 et 2. Renvoie le meilleur placement trouve."""
    f0 = load_fp(src)
    pads0 = sorted(f0.Pads(), key=lambda p: p.GetNumber())
    offs = [(p.GetPosition().x - f0.GetPosition().x, p.GetPosition().y - f0.GetPosition().y) for p in pads0]
    region = pcbnew.BOX2I(VECTOR2I(mm(anchor[0] - radius - 4), mm(anchor[1] - radius - 4)),
                          VECTOR2I(mm(2 * radius + 8), mm(2 * radius + 8)))
    big = pcbnew.BOX2I(VECTOR2I(mm(anchor[0] - radius - 16), mm(anchor[1] - radius - 16)), VECTOR2I(mm(2 * radius + 32), mm(2 * radius + 32)))
    bg = bt(big)
    LOCAL[:] = [it for it in ITEMS if not (it[3][0] > bg[2] or it[3][2] < bg[0] or it[3][1] > bg[3] or it[3][3] < bg[1])]
    print(ref, "elements locaux", len(LOCAL), flush=True)
    best = None
    steps = int(radius / 0.5)
    for ix in range(-steps, steps + 1):
        for iy in range(-steps, steps + 1):
            x, y = anchor[0] + ix * 0.5, anchor[1] + iy * 0.5
            if math.hypot(x - anchor[0], y - anchor[1]) > radius:
                continue
            for ang in (0, 90, 180, 270):
                pp = pad_geom(offs, x, y, ang)
                if any(near_edge(*q) for q in pp):
                    continue
                # empreinte entiere : forme d'une pastille locale
                shapes = []
                ok = True
                for i, q in enumerate(pp):
                    pd = pads0[i]
                    bw, bh = ToMM(pd.GetSize().x), ToMM(pd.GetSize().y)
                    if ang in (90, 270):
                        bw, bh = bh, bw
                    rect = pcbnew.SHAPE_RECT(VECTOR2I(mm(q[0] - bw / 2), mm(q[1] - bh / 2)), mm(bw), mm(bh))
                    shapes.append(rect)
                    if collide(rect, {pcbnew.F_Cu}, nets[i], [], region):
                        ok = False
                        break
                if not ok:
                    continue
                # cour : boite englobante des pastilles +0,25 mm contre les cours existantes
                xs = [q[0] for q in pp]
                ys = [q[1] for q in pp]
                half = max(ToMM(pads0[0].GetSize().x), ToMM(pads0[0].GetSize().y)) / 2 + 0.3
                cb = pcbnew.BOX2I(VECTOR2I(mm(min(xs) - half), mm(min(ys) - half)),
                                  VECTOR2I(mm(max(xs) - min(xs) + 2 * half), mm(max(ys) - min(ys) + 2 * half)))
                if any(r != ref and bx.Intersects(cb) for r, bx in COURT):
                    continue
                total = 0
                extra = []
                new = []
                for i, q in enumerate(pp):
                    other = shapes[1 - i]
                    other_pad_net[0] = nets[1 - i]
                    res = try_route(q, nets[i], width if i == 0 or not via_for_second else 0.25, extra, region, other)
                    via = None
                    if res is None and nets[i] == via_for_second:
                        v = free_via(q, nets[i], extra, region, other)
                        if v is None:
                            ok = False
                            break
                        res = (v[0], v[1])
                        via = v[2]
                    if res is None:
                        ok = False
                        break
                    total += res[0]
                    for a, c in res[1]:
                        extra.append((nets[i], {pcbnew.F_Cu}, seg(a, c, width), bt(seg(a, c, width).BBox()), 'trk', None))
                    new.append((i, res[1], via))
                if not ok:
                    continue
                score = total + 0.02 * math.hypot(x - anchor[0], y - anchor[1])
                if best is None or score < best[0]:
                    best = (score, x, y, ang, new)
    return best


other_pad_net = ['']
DONOR_C, DONOR_R = 'C47', ('Resistor_SMD', 'R_1206_3216Metric')
JOBS = [
    ('C202', DONOR_C, ('RF_CMP', 'GND'), (100.0, 100.5), 11.0, 0.4, 'GND'),
    ('C203', DONOR_C, ('RF2_CMP', 'GND'), (103.0, 83.0), 12.0, 0.4, 'GND'),
    ('R195', DONOR_R, ('SER_VH', 'SER_SRC'), (225.2, 103.3), 10.0, 0.5, None),
    ('R196', DONOR_R, ('SHT_VH', 'SHT_SRC'), (218.7, 82.8), 10.0, 0.5, None),
    ('R197', DONOR_R, ('DUM_VH', 'DUM_SRC'), (266.9, 94.2), 10.0, 0.5, None),
]
if len(sys.argv) > 3 and sys.argv[3] == 'hv':
    JOBS = []
for pa in ('SER', 'SHT', 'DUM'):
    pass

report = []
for ref, src, nets, anchor, radius, width, vg in JOBS:
    if b.FindFootprintByReference(ref) is not None:
        print(ref, "deja present, ignore")
        continue
    best = place(ref, src, nets, anchor, radius, width, vg)
    report.append((ref, best and best[1:4]))
    if best is None:
        print('AUCUN EMPLACEMENT POUR', ref)
        continue
    _, x, y, ang, new = best
    f = load_fp(src)
    f.SetReference(ref)
    f.SetValue(comps[ref].findtext('value'))
    f.SetOrientationDegrees(ang)
    f.SetPosition(VECTOR2I(mm(x), mm(y)))
    if ref in path:
        f.SetPath(pcbnew.KIID_PATH(path[ref]))
    f.SetDNP(True)
    f.Reference().SetVisible(False)
    for gi in list(f.GraphicalItems()):
        if gi.GetLayer() == pcbnew.F_SilkS:      # composant optionnel DNP : pas de contour de serigraphie, pour ne pas gener celle des voisins
            f.Remove(gi)
    # verification : les pastilles reelles doivent etre la ou la recherche les a calculees
    for i, p in enumerate(sorted(f.Pads(), key=lambda q: q.GetNumber())):
        calc = pad_geom([(pp.GetPosition().x, pp.GetPosition().y) for pp in sorted(load_fp(src).Pads(), key=lambda q: q.GetNumber())], x, y, ang)[i]
        assert abs(ToMM(p.GetPosition().x) - calc[0]) < 0.01 and abs(ToMM(p.GetPosition().y) - calc[1]) < 0.01, (ref, i, ToMM(p.GetPosition().x), calc)
    for p in f.Pads():
        nm = pins.get((ref, p.GetNumber()))
        p.SetNetCode(0)
        if nm is not None:
            n = b.FindNet(nm)
            p.SetNet(n)
    for fld in f.GetFields():
        if fld.GetName() in ('Description', 'Role'):
            fld.SetText('')
    b.Add(f)
    gnd = b.FindNet('GND')
    for i, segs, via in new:
        net = b.FindNet(nets[i])
        w = width if nets[i] != 'GND' else 0.25
        for a, c in segs:
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(VECTOR2I(mm(a[0]), mm(a[1])))
            t.SetEnd(VECTOR2I(mm(c[0]), mm(c[1])))
            t.SetWidth(mm(w))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(net)
            b.Add(t)
        if via:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(VECTOR2I(mm(via[0]), mm(via[1])))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetDrill(mm(0.3))
            v.SetWidth(mm(0.6))
            v.SetNet(net)
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            b.Add(v)
    print(ref, 'place en', round(x, 2), round(y, 2), 'rot', ang, 'liaisons', [(i, [(tuple(round(v, 2) for v in a), tuple(round(v, 2) for v in c)) for a, c in segs], via) for i, segs, via in new])

b.Save(D + '/board_safety.kicad_pcb')
print('sauve')

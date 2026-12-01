"""Ajoute R198-R205, C204-C207 au PCB, place et route. Usage (dans le dossier projet de travail):
python rail_pcb.py netlist.net"""
import sys, re, heapq, math
import numpy as np
import pcbnew
from pcbnew import VECTOR2I, ToMM as MM
FM = lambda v: pcbnew.FromMM(float(v))

NET = sys.argv[1]
b = pcbnew.LoadBoard('board_safety.kicad_pcb')
RES = 0.1
X0, Y0 = 20.0, 23.0
W, H = 2520, 1500
HW, CLR = 0.2, 0.3   # pistes de 0,4 mm (style de la carte), degagement 0,3 mm
VIA_D = 0.6
LAY = {pcbnew.F_Cu: 0, pcbnew.In1_Cu: 1, pcbnew.In2_Cu: 2, pcbnew.B_Cu: 3}
LNAME = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]

# ---------- netlist ----------
import xml.etree.ElementTree as ET
_r = ET.parse(NET).getroot()
comps = {}
sheetpath = None
for c in _r.iter('comp'):
    comps[c.get('ref')] = c.find('tstamps').text
    if c.get('ref') == 'R192': sheetpath = c.find('sheetpath').get('tstamps')
nets = {}
for n_ in _r.iter('net'):
    nets[n_.get('name')] = [(x.get('ref'), x.get('pin')) for x in n_.findall('node')]
NEW = ['U107', 'R212', 'R213', 'R214', 'R215', 'C209', 'J26']
print('sheetpath', sheetpath)
VAL = {'U107': 'SN74AHCT14DR', 'R212': '470', 'R213': '470', 'R214': '470', 'R215': '470', 'C209': '100nF', 'J26': 'FRONT_PANEL_LEDS'}
CHN = ['OK', 'FAULT', 'ARMED', 'RF']
RR = ['R212', 'R213', 'R214', 'R215']

# ---------- grille / obstacles ----------
def ci(x): return int(round((x - X0) / RES - 0.5))
def cj(y): return int(round((y - Y0) / RES - 0.5))
def cx(i): return X0 + (i + 0.5) * RES
def cy(j): return Y0 + (j + 0.5) * RES

def stamp_rect(a, x0, y0, x1, y1):
    i0, i1 = max(0, int(math.floor((x0 - X0) / RES))), min(W, int(math.ceil((x1 - X0) / RES)))
    j0, j1 = max(0, int(math.floor((y0 - Y0) / RES))), min(H, int(math.ceil((y1 - Y0) / RES)))
    if i1 > i0 and j1 > j0: a[j0:j1, i0:i1] = True

def stamp_seg(a, x1, y1, x2, y2, r):
    i0, i1 = max(0, int(math.floor((min(x1, x2) - r - X0) / RES))), min(W, int(math.ceil((max(x1, x2) + r - X0) / RES)) + 1)
    j0, j1 = max(0, int(math.floor((min(y1, y2) - r - Y0) / RES))), min(H, int(math.ceil((max(y1, y2) + r - Y0) / RES)) + 1)
    if i1 <= i0 or j1 <= j0: return
    xs = X0 + (np.arange(i0, i1) + 0.5) * RES
    ys = Y0 + (np.arange(j0, j1) + 0.5) * RES
    X, Y = np.meshgrid(xs, ys)
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    if L2 < 1e-12: tt = np.zeros_like(X)
    else: tt = np.clip(((X - x1) * dx + (Y - y1) * dy) / L2, 0, 1)
    d2 = (X - (x1 + tt * dx)) ** 2 + (Y - (y1 + tt * dy)) ** 2
    a[j0:j1, i0:i1] |= d2 <= r * r

def bbox_mm(bb):
    return MM(bb.GetX()), MM(bb.GetY()), MM(bb.GetRight()), MM(bb.GetBottom())


def pad_bbox(p):
    f = p.GetParentFootprint()
    if f is not None and f.GetReference() in NEW:
        o = round(p.GetOrientationDegrees()) % 180
        sz = p.GetSize(); hx, hy = MM(sz.x) / 2, MM(sz.y) / 2
        if o == 90: hx, hy = hy, hx
        c = p.GetPosition()
        return MM(c.x) - hx, MM(c.y) - hy, MM(c.x) + hx, MM(c.y) + hy
    return bbox_mm(p.GetBoundingBox())

class Item:
    __slots__ = ('net', 'kind', 'layers', 'geom', 'r', 'isnew')

def collect():
    items = []
    for tr in b.GetTracks():
        it = Item(); it.net = tr.GetNetCode(); it.isnew = tr.GetFlags() == 0 and getattr(tr, '_new', False)
        if isinstance(tr, pcbnew.PCB_VIA):
            it.kind = 'via'; it.layers = [0, 1, 2, 3]; p = tr.GetPosition()
            it.geom = (MM(p.x), MM(p.y)); it.r = MM(tr.GetWidth(pcbnew.F_Cu)) / 2
        elif tr.GetClass() == 'PCB_ARC':
            it.kind = 'rect'; it.layers = [LAY[tr.GetLayer()]]; it.geom = bbox_mm(tr.GetBoundingBox()); it.r = 0
        else:
            it.kind = 'seg'; it.layers = [LAY[tr.GetLayer()]]
            s, e = tr.GetStart(), tr.GetEnd()
            it.geom = (MM(s.x), MM(s.y), MM(e.x), MM(e.y)); it.r = MM(tr.GetWidth()) / 2
        items.append(it)
    for f in b.GetFootprints():
        for p in f.Pads():
            it = Item(); it.net = p.GetNetCode(); it.kind = 'rect'; it.isnew = False
            ls = [LAY[l] for l in p.GetLayerSet().Seq() if l in LAY]
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                ls = [0, 1, 2, 3]; it.net = -1
            it.layers = ls
            it.geom = pad_bbox(p); it.r = 0
            items.append(it)
    return items

def build_maps(items, net):
    """blocked[l] pour le trace (l=0,1) + via_block, pour un reseau donne."""
    blk = [np.zeros((H, W), bool) for _ in range(4)]
    own = [np.zeros((H, W), bool) for _ in range(4)]
    for it in items:
        mine = (it.net == net)
        for l in it.layers:
            a = own[l] if mine else blk[l]
            infl = 0 if mine else (HW + CLR)
            if it.kind == 'seg':
                x1, y1, x2, y2 = it.geom; stamp_seg(a, x1, y1, x2, y2, it.r + infl)
            elif it.kind == 'via':
                stamp_seg(a, it.geom[0], it.geom[1], it.geom[0], it.geom[1], it.r + infl)
            else:
                x0, y0, x1, y1 = it.geom; stamp_rect(a, x0 - infl, y0 - infl, x1 + infl, y1 + infl)
    # keepouts + bord
    for z in b.Zones():
        if z.GetIsRuleArea():
            x0, y0, x1, y1 = bbox_mm(z.GetBoundingBox())
            for l in (2, 3): stamp_rect(blk[l], x0, y0, x1, y1)
        elif z.GetNetCode() != net and LAY.get(z.GetFirstLayer()) in (0, 1):
            x0, y0, x1, y1 = bbox_mm(z.GetBoundingBox())
            stamp_rect(blk[LAY[z.GetFirstLayer()]], x0 - .4, y0 - .4, x1 + .4, y1 + .4)
    bx0, by0, bx1, by1 = bbox_mm(b.GetBoardEdgesBoundingBox())
    for a in blk:
        stamp_rect(a, 0, 0, bx0 + 0.8, 999); stamp_rect(a, bx1 - 0.8, 0, 999, 999)
        stamp_rect(a, 0, 0, 999, by0 + 0.8); stamp_rect(a, 0, by1 - 0.8, 999, 999)
    stamp_offboard_all(blk)
    return blk, own

def stamp_offboard_all(blk):
    for a in blk: stamp_offboard(a)
def dil(a, n):
    out = a.copy()
    for k in range(1, n + 1):
        out[:, k:] |= a[:, :-k]; out[:, :-k] |= a[:, k:]
    o2 = out.copy()
    for k in range(1, n + 1):
        o2[k:, :] |= out[:-k, :]; o2[:-k, :] |= out[k:, :]
    return o2

# ---------- placement ----------
items0 = collect()
anyF = np.zeros((H, W), bool)
for it in items0:
    if 0 in it.layers:
        if it.kind == 'seg': stamp_seg(anyF, *it.geom, it.r + HW + CLR)
        elif it.kind == 'via': stamp_seg(anyF, it.geom[0], it.geom[1], it.geom[0], it.geom[1], it.r + HW + CLR)
        else:
            x0, y0, x1, y1 = it.geom; stamp_rect(anyF, x0 - .45, y0 - .45, x1 + .45, y1 + .45)
for f in b.GetFootprints():
    if f.GetLayer() == pcbnew.F_Cu:
        cb = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
        if cb.GetWidth() > 0: stamp_rect(anyF, *[MM(v) for v in (cb.GetX() - FM(.3), cb.GetY() - FM(.3), cb.GetRight() + FM(.3), cb.GetBottom() + FM(.3))])
        else:
            stamp_rect(anyF, *[v for v in bbox_mm(f.GetBoundingBox(False))])
for z in b.Zones():
    if z.GetIsRuleArea() or LAY.get(z.GetFirstLayer()) == 0:
        stamp_rect(anyF, *bbox_mm(z.GetBoundingBox()))
bx0, by0, bx1, by1 = bbox_mm(b.GetBoardEdgesBoundingBox())
for a_ in (anyF,):
    stamp_rect(a_, 0, 0, bx0 + 1.2, 999); stamp_rect(a_, bx1 - 1.2, 0, 999, 999); stamp_rect(a_, 0, 0, 999, by0 + 1.2); stamp_rect(a_, 0, by1 - 1.2, 999, 999)
# zones de refus (keepout) aussi cote composants : on evite y>112 a gauche
for z in b.Zones():
    if z.GetIsRuleArea(): stamp_rect(anyF, *bbox_mm(z.GetBoundingBox()))
ii = np.cumsum(np.cumsum(anyF, 0), 1)  # image integrale
def rect_free(x0, y0, x1, y1):
    i0, i1 = int(math.floor((x0 - X0) / RES)), int(math.ceil((x1 - X0) / RES))
    j0, j1 = int(math.floor((y0 - Y0) / RES)), int(math.ceil((y1 - Y0) / RES))
    if i0 < 1 or j0 < 1 or i1 >= W or j1 >= H: return False
    s = ii[j1 - 1, i1 - 1] - ii[j0 - 1, i1 - 1] - ii[j1 - 1, i0 - 1] + ii[j0 - 1, i0 - 1]
    return s == 0


def restamp():
    global ii
    ii = np.cumsum(np.cumsum(anyF, 0), 1)

def rect_free_edge(x0, y0, x1, y1):
    """comme rect_free mais sans la marge de bord (les LED affleurent le bord de carte)"""
    return rect_free(x0, y0, x1, min(y1, by1 - 1.3))

R_SRC = b.FindFootprintByReference('R192'); C_SRC = b.FindFootprintByReference('C201'); U_SRC = b.FindFootprintByReference('U53')
def padpos(f, n):
    for p in f.Pads():
        if p.GetNumber() == n: return p
def make(ref, src, x, y, rot, fresh=None):
    fp = fresh if fresh is not None else pcbnew.Cast_to_FOOTPRINT(src.Duplicate(False))
    fp.SetReference(ref); fp.SetValue(VAL[ref])
    fp.SetPath(pcbnew.KIID_PATH('/' + sheetpath.strip('/') + '/' + comps[ref]))
    fp.SetPosition(VECTOR2I(FM(x), FM(y)))
    fp.SetOrientationDegrees(rot)
    fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    b.Add(fp)
    return fp
# ---------- languette de carte au bord sud : contour, plan de masse, composants ----------
TAB_X0, TAB_X1, TAB_Y1 = 205.0, 250.0, 158.0
OLD_Y1 = 133.74
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShapeStr() == 'Rect': b.Remove(d)
pts = [(21.0, 24.26), (269.0, 24.26), (269.0, OLD_Y1), (TAB_X1, OLD_Y1), (TAB_X1, TAB_Y1), (TAB_X0, TAB_Y1), (TAB_X0, OLD_Y1), (21.0, OLD_Y1)]
for (xa, ya), (xb_, yb_) in zip(pts, pts[1:] + pts[:1]):
    sg = pcbnew.PCB_SHAPE(b); sg.SetShape(pcbnew.SHAPE_T_SEGMENT); sg.SetLayer(pcbnew.Edge_Cuts); sg.SetWidth(FM(0.05))
    sg.SetStart(VECTOR2I(FM(xa), FM(ya))); sg.SetEnd(VECTOR2I(FM(xb_), FM(yb_))); b.Add(sg)
for z in b.Zones():
    if z.GetNetname() == 'GND' and z.IsOnLayer(pcbnew.B_Cu) and not z.GetIsRuleArea():
        o = z.Outline(); o.RemoveAllContours()
        lc = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in [(21.8, 23.8), (268.2, 23.8), (268.2, 131.7), (TAB_X1 - 0.5, 131.7), (TAB_X1 - 0.5, TAB_Y1 - 0.5), (TAB_X0 + 0.5, TAB_Y1 - 0.5), (TAB_X0 + 0.5, 131.7), (21.8, 131.7)]:
            lc.Append(FM(x), FM(y))
        lc.SetClosed(True); o.AddOutline(lc); z.SetNeedRefill(True)
print('languette de carte ajoutee : x %.0f a %.0f, jusqu a y = %.0f' % (TAB_X0, TAB_X1, TAB_Y1))
bx0, by0, bx1, by1 = bbox_mm(b.GetBoardEdgesBoundingBox())
placed = {}
def stamp_offboard(a):
    stamp_rect(a, 0, OLD_Y1 - 0.8, TAB_X0 + 0.8, 999); stamp_rect(a, TAB_X1 - 0.8, OLD_Y1 - 0.8, 999, 999)
# composants places a la main dans la languette (marges de 1 mm au bord)
fj = pcbnew.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/Connector_JST.pretty', 'JST_PHD_B8B-PHDSS_2x04_P2.00mm_Vertical')
fj.SetFPID(pcbnew.LIB_ID('Connector_JST', 'JST_PHD_B8B-PHDSS_2x04_P2.00mm_Vertical'))
placed['J26'] = make('J26', None, 236.0, 151.0, 0, fresh=fj)
placed['U107'] = make('U107', U_SRC, 215.0, 144.0, 0)
for k, rr in enumerate(RR):
    placed[rr] = make(rr, R_SRC, 229.0 + 4.0 * k, 142.0, 90)
placed['C209'] = make('C209', C_SRC, 222.5, 151.0, 0)
for r_ in placed: 
    bb_ = placed[r_].GetBoundingBox(False)
    print(r_, [round(MM(v), 1) for v in (bb_.GetX(), bb_.GetY(), bb_.GetRight(), bb_.GetBottom())])

def getnet(name):
    ni = b.FindNet(name)
    if ni is None:
        ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni)
    return ni
for nm, pins in nets.items():
    for ref, pin in pins:
        if ref in placed:
            padpos(placed[ref], pin).SetNet(getnet(nm))

# ---------- routage 8 directions ----------
def zone_hit(net, layer, x, y):
    for z in b.Zones():
        if z.GetNetCode() == net and not z.GetIsRuleArea() and z.IsOnLayer(LNAME[layer]):
            if z.HitTestFilledArea(LNAME[layer], VECTOR2I(FM(x), FM(y)), 0): return True
    return False

def manh_dt(tg):
    INF = 10 ** 7
    d = np.where(tg, 0, INF).astype(np.int32)
    k = np.arange(W, dtype=np.int32)
    t1 = d - k[None, :]; t1 = np.minimum.accumulate(t1, axis=1) + k[None, :]
    t2 = d + k[None, :]; t2 = np.minimum.accumulate(t2[:, ::-1], axis=1)[:, ::-1] - k[None, :]
    d = np.minimum(t1, t2)
    kk = np.arange(H, dtype=np.int32)
    t1 = d - kk[:, None]; t1 = np.minimum.accumulate(t1, axis=0) + kk[:, None]
    t2 = d + kk[:, None]; t2 = np.minimum.accumulate(t2[::-1], axis=0)[::-1] - kk[:, None]
    return np.minimum(t1, t2)

def add_track(layer, x1, y1, x2, y2, net):
    if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6: return
    tr = pcbnew.PCB_TRACK(b); tr.SetLayer(LNAME[layer]); tr.SetWidth(FM(2 * HW))
    tr.SetStart(VECTOR2I(FM(x1), FM(y1))); tr.SetEnd(VECTOR2I(FM(x2), FM(y2))); tr.SetNetCode(net)
    b.Add(tr)
def add_via(x, y, net):
    v = pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetPosition(VECTOR2I(FM(x), FM(y))); v.SetWidth(FM(VIA_D)); v.SetDrill(FM(0.3)); v.SetNetCode(net)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); b.Add(v)

DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
STEP = [10, 14, 10, 14, 10, 14, 10, 14]
TURN = {0: 0, 1: 3, 2: 14}
def route(pad_fp, pin, netname, cluster_pads, label=''):
    ni = b.FindNet(netname); net = ni.GetNetCode()
    items = collect()
    blk, own = build_maps(items, net)
    p = padpos(pad_fp, pin)
    sx, sy = MM(p.GetX()), MM(p.GetY())
    smd = p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
    tgt = [np.zeros((H, W), bool), np.zeros((H, W), bool)]
    for it in items:
        if it.net != net: continue
        for l in it.layers:
            if l > 1: continue
            if it.kind == 'seg': stamp_seg(tgt[l], *it.geom, it.r)
            elif it.kind == 'via': stamp_seg(tgt[l], it.geom[0], it.geom[1], it.geom[0], it.geom[1], it.r)
    for f in b.GetFootprints():
        if f.GetReference() == 'J5': continue          # support de service non monte
        for q in f.Pads():
            if q.GetNetCode() != net: continue
            key = (f.GetReference(), q.GetNumber())
            if f.GetReference() in NEW and key not in cluster_pads: continue
            if f.GetReference() == pad_fp.GetReference() and q.GetNumber() == pin: continue
            x0, y0, x1, y1 = pad_bbox(q)
            m_ = min(x1 - x0, y1 - y0) / 2 * 0.7 - 0.02
            qc = q.GetPosition(); qx, qy = MM(qc.x), MM(qc.y)
            for l in [LAY[x] for x in q.GetLayerSet().Seq() if x in LAY]:
                if l <= 1: stamp_rect(tgt[l], qx - m_, qy - m_, qx + m_, qy + m_)
    sl = [0] if smd else [0, 1]
    allblk = blk[0] | blk[1] | blk[2] | blk[3]
    viab = dil(allblk, 3)
    for it in items:
        if it.net == net and it.kind == 'rect' and 0 in it.layers:
            stamp_rect(viab, it.geom[0] - .5, it.geom[1] - .5, it.geom[2] + .5, it.geom[3] + .5)
    plane_layers = [l for l in (2, 3) if any(z.GetNetCode() == net and not z.GetIsRuleArea() and z.IsOnLayer(LNAME[l]) for z in b.Zones())]
    hmap_t = tgt[0] | tgt[1]
    for z in b.Zones():
        if z.GetNetCode() == net and not z.GetIsRuleArea() and z.IsOnLayer(pcbnew.In2_Cu) or (z.GetNetCode() == net and not z.GetIsRuleArea() and z.IsOnLayer(pcbnew.B_Cu)):
            stamp_rect(hmap_t, *bbox_mm(z.GetBoundingBox()))
    dt = manh_dt(hmap_t)
    si, sj = ci(sx), cj(sy)
    cache = {}
    def plane_ok(i, j):
        k = (i, j)
        if k not in cache:
            cache[k] = any(zone_hit(net, l, cx(i), cy(j)) for l in plane_layers) if plane_layers else False
        return cache[k]
    g = {}; par = {}; heap = []
    for l in sl:
        s = (l, sj, si, 8)
        g[s] = 0; par[s] = None
        heapq.heappush(heap, (7 * int(dt[sj, si]), 0, s))
    goal = None; n = 0
    while heap:
        f_, gc, s = heapq.heappop(heap)
        if g.get(s, 1 << 60) < gc: continue
        l, j, i, d = s
        n += 1
        if n > 4_000_000: break
        if d != 8:
            if tgt[l][j, i]: goal = (s, False); break
            if plane_layers and not viab[j, i] and plane_ok(i, j): goal = (s, True); break
        for nd, (dx, dy) in enumerate(DIRS):
            ni_, nj_ = i + dx, j + dy
            if not (0 <= ni_ < W and 0 <= nj_ < H): continue
            near = abs(ni_ - si) < 9 and abs(nj_ - sj) < 9
            if blk[l][nj_, ni_] and not near: continue
            if dx and dy and (blk[l][j, i + dx] or blk[l][j + dy, i]) and not near: continue
            if d != 8:
                a = (nd - d) % 8; a = min(a, 8 - a)
                if a >= 3: continue
                tc = TURN[a]
            else: tc = 0
            c = gc + STEP[nd] + tc
            ns = (l, nj_, ni_, nd)
            if c < g.get(ns, 1 << 60):
                g[ns] = c; par[ns] = s
                heapq.heappush(heap, (c + 7 * int(dt[nj_, ni_]), c, ns))
        if d != 8 and not viab[j, i]:
            for l2 in (0, 1):
                if l2 == l or blk[l2][j, i]: continue
                ns = (l2, j, i, 8)
                c = gc + 150
                if c < g.get(ns, 1 << 60):
                    g[ns] = c; par[ns] = s
                    heapq.heappush(heap, (c + 7 * int(dt[j, i]), c, ns))
    if goal is None:
        print('  ECHEC route', netname, 'depuis', pad_fp.GetReference(), pin, 'expansions', n)
        return False
    s, planevia = goal
    path = []
    while s is not None:
        path.append(s); s = par[s]
    path.reverse()
    nodes = [(q[0], cx(q[2]), cy(q[1])) for q in path]
    pts = [(nodes[0][0], sx, sy)] + nodes
    vias = []; out = []
    for q in pts:
        if out and out[-1][0] != q[0]: vias.append((out[-1][1], out[-1][2]))
        out.append(q)
    runs = []
    for q in out:
        if runs and runs[-1][0][0] == q[0]: runs[-1].append(q)
        else: runs.append([q])
    for k, run in enumerate(runs):
        pl = run[:]
        if k > 0: pl.insert(0, runs[k - 1][-1])
        sp = [pl[0]]
        for a_, b_, c_ in zip(pl, pl[1:], pl[2:]):
            if abs((b_[1] - a_[1]) * (c_[2] - b_[2]) - (b_[2] - a_[2]) * (c_[1] - b_[1])) < 1e-9: continue
            sp.append(b_)
        sp.append(pl[-1])
        for a_, b_ in zip(sp, sp[1:]): add_track(run[0][0], a_[1], a_[2], b_[1], b_[2], net)
    for vx, vy in vias: add_via(vx, vy, net)
    if planevia:
        last = nodes[-1]; add_via(last[1], last[2], net)
    return True

print('PLACEMENT SEUL : aucun routage (decision de Samuel)')
b.Save('board_safety.kicad_pcb')

"""Passe J6, J7, J22, J24 en BNC horizontaux sur le bord de carte, retire les pistes en conflit et les reroute (8 directions).
Usage (dans un dossier de travail contenant le projet) : python bnc_h2.py"""
import sys, math, heapq
import numpy as np
import pcbnew
from pcbnew import VECTOR2I, ToMM as MM
FM = lambda v: pcbnew.FromMM(float(v))

b = pcbnew.LoadBoard('board_safety.kicad_pcb')
RES = 0.1
X0, Y0 = 0.0, 0.0
W, H = 2800, 1450
LAY = {pcbnew.F_Cu: 0, pcbnew.In1_Cu: 1, pcbnew.In2_Cu: 2, pcbnew.B_Cu: 3}
LNAME = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
VIA_D, VIA_DR = 0.6, 0.3
DEFCLR = 0.3
HV = {'Net-(R177-Pad2)', 'Net-(U86-GOUT)', 'SER_G', 'SER_VH', 'SER_SRC', 'Net-(R181-Pad2)', 'Net-(U89-GOUT)', 'SHT_G', 'SHT_VH', 'SHT_SRC',
      'RF_AMP_IN', 'Net-(Q4-D)', 'Net-(D4-A1)', 'DUM_LOAD', 'DUM_G', 'DUM_SRC', 'DUM_VH', 'Net-(U99-GOUT)'}
MRI = {'MRI_SIG', 'MRI_GND', 'TR_LED_A'}
def need_clr(na, nb):
    if (na in HV) != (nb in HV): return 1.3
    if (na in MRI) != (nb in MRI): return 1.05
    return DEFCLR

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
    xs = X0 + (np.arange(i0, i1) + 0.5) * RES; ys = Y0 + (np.arange(j0, j1) + 0.5) * RES
    Xg, Yg = np.meshgrid(xs, ys)
    dx, dy = x2 - x1, y2 - y1; L2 = dx * dx + dy * dy
    tt = np.zeros_like(Xg) if L2 < 1e-12 else np.clip(((Xg - x1) * dx + (Yg - y1) * dy) / L2, 0, 1)
    d2 = (Xg - (x1 + tt * dx)) ** 2 + (Yg - (y1 + tt * dy)) ** 2
    a[j0:j1, i0:i1] |= d2 <= r * r
def bbox_mm(bb): return MM(bb.GetX()), MM(bb.GetY()), MM(bb.GetRight()), MM(bb.GetBottom())

# ---------------------------------------------------------------- remplacement des footprints
LIB = 'C:/Program Files/KiCad/10.0/share/kicad/footprints/Connector_Coaxial.pretty'
FPN = 'BNC_TEConnectivity_1478035_Horizontal'
bb = b.GetBoardEdgesBoundingBox(); ex0, ey0, ex1, ey1 = bbox_mm(bb)
DIST = 9.0
PLAN = [('J6', 'N', 173.23), ('J7', 'N', 201.31), ('J22', 'N', 219.5), ('J24', 'W', 124.0)]
fps = {f.GetReference(): f for f in b.GetFootprints()}
newfp = {}
oldpos = {}
for ref, edge, pos in PLAN:
    old = fps[ref]
    sig = [p for p in old.Pads() if p.GetNumber() == '1'][0]; shd = [p for p in old.Pads() if p.GetNumber() == '2'][0]
    sigNet, shdNet = sig.GetNetname(), shd.GetNetname()
    oldpos[ref] = (MM(sig.GetX()), MM(sig.GetY()), MM(shd.GetX()), MM(shd.GetY()))
    path = old.GetPath(); val = old.GetValue()
    b.Remove(old)
    nf = pcbnew.FootprintLoad(LIB, FPN)
    nf.SetReference(ref); nf.SetValue(val); nf.SetPath(path)
    if edge == 'N': nf.SetPosition(VECTOR2I(FM(pos), FM(ey0 + DIST))); nf.SetOrientationDegrees(0)
    else: nf.SetPosition(VECTOR2I(FM(ex0 + DIST), FM(pos))); nf.SetOrientationDegrees(90)
    nf.Reference().SetVisible(False)
    b.Add(nf)
    got = False
    for p in nf.Pads():
        if p.GetNumber() == '1': p.SetNet(b.FindNet(sigNet))
        elif p.GetNumber() == '2':
            if ref == 'J24':
                if not got: p.SetNet(b.FindNet(shdNet)); got = True
                else: p.SetNumber(''); p.SetNetCode(0)
            else: p.SetNet(b.FindNet(shdNet))
    newfp[ref] = nf

# ---------------------------------------------------------------- conflits : pistes et vias trop proches des nouveaux pads
def seg_pt_dist(x1, y1, x2, y2, px, py):
    dx, dy = x2 - x1, y2 - y1; L2 = dx * dx + dy * dy
    t = 0 if L2 < 1e-12 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))
newpads = []
for ref, nf in newfp.items():
    for p in nf.Pads():
        newpads.append((ref, p.GetNumber(), p.GetNetname(), MM(p.GetX()), MM(p.GetY()), MM(p.GetSizeX()) / 2))
def blocked_at(net, rad, x, y):
    for ref, num, pn, px, py, pr in newpads:
        if pn == net and net != '': continue
        if math.hypot(x - px, y - py) < pr + rad + need_clr(net, pn) - 0.02: return True
    return False
tasks = []      # dict(net, w, A=(x,y,[layers]), B=(x,y,[layers]), tag)
def add_seg(net, layer, p1, p2, w):
    if math.hypot(p2[0] - p1[0], p2[1] - p1[1]) < 0.02: return
    tr = pcbnew.PCB_TRACK(b); tr.SetLayer(LNAME[layer]); tr.SetWidth(FM(w))
    tr.SetStart(VECTOR2I(FM(p1[0]), FM(p1[1]))); tr.SetEnd(VECTOR2I(FM(p2[0]), FM(p2[1]))); tr.SetNetCode(b.FindNet(net).GetNetCode())
    b.Add(tr)
conf_vias = []; conf_segs = []
for t in list(b.GetTracks()):
    net = t.GetNetname()
    if isinstance(t, pcbnew.PCB_VIA):
        c = t.GetPosition(); rad = MM(t.GetWidth(pcbnew.F_Cu)) / 2
        if blocked_at(net, rad, MM(c.x), MM(c.y)): conf_vias.append(t)
        continue
    s_, e_ = t.GetStart(), t.GetEnd(); x1, y1, x2, y2 = MM(s_.x), MM(s_.y), MM(e_.x), MM(e_.y); rad = MM(t.GetWidth()) / 2
    L = math.hypot(x2 - x1, y2 - y1); n = max(2, int(L / 0.1))
    bl = [k / n for k in range(n + 1) if blocked_at(net, rad, x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n)]
    if bl: conf_segs.append((t, bl[0], bl[-1], L))
via_pts = [(MM(v.GetPosition().x), MM(v.GetPosition().y), v.GetNetname()) for v in conf_vias]
print('conflits : %d pistes, %d vias' % (len(conf_segs), len(conf_vias)))
removed_by_via = {}
for t, t0, t1, L in conf_segs:
    net = t.GetNetname(); layer = LAY[t.GetLayer()]; w = MM(t.GetWidth())
    s_, e_ = t.GetStart(), t.GetEnd(); p1 = (MM(s_.x), MM(s_.y)); p2 = (MM(e_.x), MM(e_.y))
    lerp = lambda q, p1=p1, p2=p2: (p1[0] + (p2[0] - p1[0]) * q, p1[1] + (p2[1] - p1[1]) * q)
    touching = [vp for vp in via_pts if vp[2] == net and (math.hypot(vp[0] - p1[0], vp[1] - p1[1]) < 0.05 or math.hypot(vp[0] - p2[0], vp[1] - p2[1]) < 0.05)]
    margin = 1.5 / L
    a_t, b_t = max(0.0, t0 - margin), min(1.0, t1 + margin)
    whole = touching or (b_t - a_t) > 0.7 or L < 8.0
    b.Remove(t)
    if touching:
        vp = touching[0]; far = p2 if math.hypot(vp[0] - p1[0], vp[1] - p1[1]) < 0.05 else p1
        removed_by_via.setdefault((round(vp[0], 2), round(vp[1], 2)), []).append((net, layer, far, w))
        continue
    if whole:
        tasks.append(dict(net=net, w=w, A=(p1[0], p1[1], [layer]), B=(p2[0], p2[1], [layer]), tag='piste entiere'))
    else:
        if a_t > 0.001: add_seg(net, layer, p1, lerp(a_t), w)
        if b_t < 0.999: add_seg(net, layer, lerp(b_t), p2, w)
        qa, qb = lerp(a_t), lerp(b_t)
        tasks.append(dict(net=net, w=w, A=(qa[0], qa[1], [layer]), B=(qb[0], qb[1], [layer]), tag='contournement'))
for v in conf_vias: b.Remove(v)
for key, lst in removed_by_via.items():
    if len(lst) == 2:
        (n1, l1, f1, w1), (n2, l2, f2, w2) = lst
        tasks.append(dict(net=n1, w=min(w1, w2), A=(f1[0], f1[1], [l1]), B=(f2[0], f2[1], [l2]), tag='via retire'))
    else: print('ATTENTION via retire avec', len(lst), 'pistes', key)
for ref in ('J6', 'J7', 'J22', 'J24'):
    nf = newfp[ref]
    sx, sy, hx, hy = oldpos[ref]
    for p in nf.Pads():
        if p.GetNumber() == '1' or (p.GetNumber() == '2' and p.GetNetname() == 'MRI_GND'):
            net = p.GetNetname()
            old = (sx, sy) if p.GetNumber() == '1' else (hx, hy)
            w = {'Net-(D4-A1)': 1.0}.get(net, 0.5 if net in ('TXgateIn', 'TXgateOut') else 0.4)
            tasks.append(dict(net=net, w=w, A=(MM(p.GetX()), MM(p.GetY()), [0, 1]), B=(old[0], old[1], [0, 1]), tag='nouveau pad ' + ref + '.' + p.GetNumber()))
print('taches de routage :', len(tasks))
for t in tasks: print('  ', t['tag'], t['net'], 'w', t['w'], [round(v, 1) for v in t['A'][:2]], '->', [round(v, 1) for v in t['B'][:2]])

# ---------------------------------------------------------------- routeur 8 directions
class Item: pass
def collect():
    items = []
    for tr in b.GetTracks():
        it = Item(); it.net = tr.GetNetname()
        if isinstance(tr, pcbnew.PCB_VIA):
            it.kind = 'via'; it.layers = [0, 1, 2, 3]; p = tr.GetPosition(); it.geom = (MM(p.x), MM(p.y)); it.r = MM(tr.GetWidth(pcbnew.F_Cu)) / 2
        elif tr.GetClass() == 'PCB_ARC':
            it.kind = 'rect'; it.layers = [LAY[tr.GetLayer()]]; it.geom = bbox_mm(tr.GetBoundingBox()); it.r = 0
        else:
            it.kind = 'seg'; it.layers = [LAY[tr.GetLayer()]]; s_, e_ = tr.GetStart(), tr.GetEnd()
            it.geom = (MM(s_.x), MM(s_.y), MM(e_.x), MM(e_.y)); it.r = MM(tr.GetWidth()) / 2
        items.append(it)
    for f in b.GetFootprints():
        for p in f.Pads():
            it = Item(); it.net = p.GetNetname(); it.kind = 'rect'
            ls = [LAY[l] for l in p.GetLayerSet().Seq() if l in LAY]
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: ls = [0, 1, 2, 3]; it.net = '<npth>'
            it.layers = ls
            c = p.GetPosition(); sx_, sy_ = MM(p.GetSizeX()) / 2, MM(p.GetSizeY()) / 2
            if round(p.GetOrientationDegrees()) % 180 == 90: sx_, sy_ = sy_, sx_
            if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
                it.kind = 'seg'; it.geom = (MM(c.x), MM(c.y), MM(c.x), MM(c.y)); it.r = max(sx_, sy_)
            else:
                it.geom = (MM(c.x) - sx_, MM(c.y) - sy_, MM(c.x) + sx_, MM(c.y) + sy_); it.r = 0
            items.append(it)
    return items
def build_maps(items, net, hw):
    blk = [np.zeros((H, W), bool) for _ in range(4)]
    for it in items:
        if it.net == net: continue
        infl = hw + need_clr(net, it.net)
        for l in it.layers:
            a = blk[l]
            if it.kind == 'seg': stamp_seg(a, *it.geom, it.r + infl)
            elif it.kind == 'via': stamp_seg(a, it.geom[0], it.geom[1], it.geom[0], it.geom[1], it.r + infl)
            else:
                x0, y0, x1, y1 = it.geom; stamp_rect(a, x0 - infl, y0 - infl, x1 + infl, y1 + infl)
    for z in b.Zones():
        if z.GetIsRuleArea():
            x0, y0, x1, y1 = bbox_mm(z.GetBoundingBox())
            for l in (2, 3): stamp_rect(blk[l], x0, y0, x1, y1)
        elif z.GetNetname() != net and LAY.get(z.GetFirstLayer()) in (0, 1):
            x0, y0, x1, y1 = bbox_mm(z.GetBoundingBox()); stamp_rect(blk[LAY[z.GetFirstLayer()]], x0 - .4, y0 - .4, x1 + .4, y1 + .4)
    for a in blk:
        stamp_rect(a, 0, 0, ex0 + 0.8, 999); stamp_rect(a, ex1 - 0.8, 0, 999, 999); stamp_rect(a, 0, 0, 999, ey0 + 0.8); stamp_rect(a, 0, ey1 - 0.8, 999, 999)
    return blk
def dil(a, n):
    out = a.copy()
    for k in range(1, n + 1): out[:, k:] |= a[:, :-k]; out[:, :-k] |= a[:, k:]
    o2 = out.copy()
    for k in range(1, n + 1): o2[k:, :] |= out[:-k, :]; o2[:-k, :] |= out[k:, :]
    return o2
def add_via(x, y, net):
    v = pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetPosition(VECTOR2I(FM(x), FM(y))); v.SetWidth(FM(VIA_D)); v.SetDrill(FM(VIA_DR))
    v.SetNetCode(b.FindNet(net).GetNetCode()); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); b.Add(v)
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
STEP = [10, 14, 10, 14, 10, 14, 10, 14]; TURN = {0: 0, 1: 3, 2: 14}
def route_task(tk):
    net = tk['net']; w = tk['w']; hw = w / 2
    items = collect(); blk = build_maps(items, net, hw)
    viab = dil(blk[0] | blk[1] | blk[2] | blk[3], 3 + int(max(0, hw - 0.2) * 10))
    ax, ay, al = tk['A']; bx, by, bl = tk['B']
    si, sj, ti, tj = ci(ax), cj(ay), ci(bx), cj(by)
    tgt = [np.zeros((H, W), bool), np.zeros((H, W), bool)]
    for l in bl:
        if l <= 1: stamp_seg(tgt[l], bx, by, bx, by, 0.35)
    def dist(i, j): return abs(i - ti) + abs(j - tj)
    g = {}; par = {}; heap = []
    for l in al:
        if l > 1: continue
        s = (l, sj, si, 8); g[s] = 0; par[s] = None
        heapq.heappush(heap, (7 * dist(si, sj), 0, s))
    goal = None; n = 0
    while heap:
        f_, gc, s = heapq.heappop(heap)
        if g.get(s, 1 << 60) < gc: continue
        l, j, i, d = s; n += 1
        if n > 3_000_000: break
        if tgt[l][j, i]: goal = s; break
        for nd, (dx, dy) in enumerate(DIRS):
            ni_, nj_ = i + dx, j + dy
            if not (0 <= ni_ < W and 0 <= nj_ < H): continue
            near_end = (abs(ni_ - ti) < 6 and abs(nj_ - tj) < 6) or (abs(ni_ - si) < 6 and abs(nj_ - sj) < 6)
            if blk[l][nj_, ni_] and not near_end: continue
            if dx and dy and (blk[l][j, i + dx] or blk[l][j + dy, i]) and not near_end: continue
            if d != 8:
                a = (nd - d) % 8; a = min(a, 8 - a)
                if a >= 3: continue
                tc = TURN[a]
            else: tc = 0
            c = gc + STEP[nd] + tc; ns = (l, nj_, ni_, nd)
            if c < g.get(ns, 1 << 60): g[ns] = c; par[ns] = s; heapq.heappush(heap, (c + 7 * dist(ni_, nj_), c, ns))
        if d != 8 and not viab[j, i]:
            for l2 in (0, 1):
                if l2 == l or blk[l2][j, i]: continue
                ns = (l2, j, i, 8); c = gc + 150
                if c < g.get(ns, 1 << 60): g[ns] = c; par[ns] = s; heapq.heappush(heap, (c + 7 * dist(i, j), c, ns))
    if goal is None:
        print('  ECHEC', tk['tag'], net, 'expansions', n); return False
    path = []; s = goal
    while s is not None: path.append(s); s = par[s]
    path.reverse()
    nodes = [(q[0], cx(q[2]), cy(q[1])) for q in path]
    pts = [(nodes[0][0], ax, ay)] + nodes + [(nodes[-1][0], bx, by)]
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
        for a_, b_ in zip(sp, sp[1:]): add_seg(net, run[0][0], (a_[1], a_[2]), (b_[1], b_[2]), w)
    for vx, vy in vias: add_via(vx, vy, net)
    return True
ok = True
order = sorted(tasks, key=lambda t: 0 if t['tag'].startswith('nouveau') else 1)
for tk in order:
    r = route_task(tk); ok &= r
    print('  ', 'ok ' if r else 'ECHEC', tk['tag'], tk['net'])
print('TOUT OK' if ok else 'ECHECS')
b.Save('board_safety.kicad_pcb')

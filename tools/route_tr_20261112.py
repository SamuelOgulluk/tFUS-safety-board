"""Routeur A* minimal (F.Cu / In1.Cu, vias traversants) pour les liaisons de l'entree TR.
Ne touche a aucune piste existante : les pistes, vias, pastilles et zones d'autres nets sont des obstacles.
Utilise par pcb_entree_tr_20261112.py (exec dans son espace de noms : b, pcbnew, mm, pad, ...).
"""
import heapq, re
import numpy as np

G = 0.2   # mm, pas de grille
TW = 0.25  # largeur piste
VIA_D, VIA_DR = 0.6, 0.3
CLR = 0.25  # marge par rapport au cuivre d'un autre net (clearance 0,2 + marge)
LAY = [pcbnew.F_Cu, pcbnew.In1_Cu]

bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
X1, Y1 = pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
NX, NY = int((X1 - X0) / G) + 2, int((Y1 - Y0) / G) + 2

dru = open(D + '/board_safety.kicad_dru', encoding='utf8').read()
HV = set(re.findall(r"A\.NetName == '([^']+)'", dru))


def cell(x, y):
    return int(round((x - X0) / G)), int(round((y - Y0) / G))


def paint(grid, cx, cy, rx, ry, shape='rect'):
    """Marque la zone [cx-rx, cx+rx] x [cy-ry, cy+ry] (mm)."""
    i0, j0 = cell(cx - rx, cy - ry)
    i1, j1 = cell(cx + rx, cy + ry)
    i0, j0 = max(i0, 0), max(j0, 0)
    i1, j1 = min(i1, NX - 1), min(j1, NY - 1)
    if i1 < i0 or j1 < j0:
        return
    if shape == 'rect':
        grid[j0:j1 + 1, i0:i1 + 1] = True
    else:
        jj, ii = np.mgrid[j0:j1 + 1, i0:i1 + 1]
        x = X0 + ii * G
        y = Y0 + jj * G
        grid[j0:j1 + 1, i0:i1 + 1] |= ((x - cx) ** 2 / rx ** 2 + (y - cy) ** 2 / ry ** 2) <= 1.0


def build(netname):
    """Grilles d'obstacles (une par couche) vues par un net donne."""
    gr = [np.zeros((NY, NX), bool) for _ in LAY]
    # bord de carte : 0,6 mm
    for g in gr:
        g[:cell(0, Y0 + 0.6)[1], :] = True
        g[cell(0, Y1 - 0.6)[1]:, :] = True
        g[:, :cell(X0 + 0.6, 0)[0]] = True
        g[:, cell(X1 - 0.6, 0)[0]:] = True
    MRI = {'MRI_SIG', 'MRI_GND', 'TR_LED_A'}

    def m(item_net):
        iso = 0.85 if ((netname in MRI) != (item_net in MRI)) else 0.0
        return CLR + (1.25 if item_net in HV else 0.0) + iso + TW / 2
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == netname and netname != '':
                continue
            pos = p.GetPosition()
            x, y = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
            sz = p.GetSize()
            sx, sy = pcbnew.ToMM(sz.x) / 2, pcbnew.ToMM(sz.y) / 2
            ang = round(p.GetOrientationDegrees() + f.GetOrientationDegrees()) % 180
            if ang == 90:
                sx, sy = sy, sx
            mg = m(p.GetNetname())
            circ = p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE
            thru = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
            for k, l in enumerate(LAY):
                if thru or p.IsOnLayer(l):
                    paint(gr[k], x, y, sx + mg, sy + mg, 'ell' if circ else 'rect')
            if thru:
                pass
    for t in b.GetTracks():
        if t.GetNetname() == netname:
            continue
        mg = m(t.GetNetname())
        if t.GetClass() == 'PCB_VIA':
            pos = t.GetPosition()
            r = pcbnew.ToMM(t.GetWidth()) / 2 + mg
            for k in range(len(LAY)):
                paint(gr[k], pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y), r, r, 'ell')
        else:
            k = LAY.index(t.GetLayer()) if t.GetLayer() in LAY else None
            if k is None:
                continue
            a, c = t.GetStart(), t.GetEnd()
            ax, ay, cx, cy = [pcbnew.ToMM(v) for v in (a.x, a.y, c.x, c.y)]
            n = max(2, int(np.hypot(cx - ax, cy - ay) / (G / 2)))
            r = pcbnew.ToMM(t.GetWidth()) / 2 + mg
            for s in range(n + 1):
                paint(gr[k], ax + (cx - ax) * s / n, ay + (cy - ay) * s / n, r, r, 'rect')
    for z in KEEP:  # zones d'interdiction supplementaires (x0, y0, x1, y1, couches)
        pass
    return gr


def astar(gr, src, dst, via_cost=40):
    """src/dst : (x_mm, y_mm). Les cellules source et destination sont liberees sur un petit rayon."""
    s = cell(*src)
    d = cell(*dst)
    for g in gr:
        for (ci, cj) in (s, d):
            g[max(cj - 3, 0):cj + 4, max(ci - 3, 0):ci + 4] = False
    # le via a besoin d'un disque libre (rayon 0,5 mm)
    vr = int((VIA_D / 2 + CLR) / G)
    vfree = [~(_dilate(g, vr)) for g in gr]
    both = vfree[0] & vfree[1]
    for (ci, cj) in (s, d):
        both[max(cj - 6, 0):cj + 7, max(ci - 6, 0):ci + 7] = False
    start = (0, s[1], s[0])
    goal = (0, d[1], d[0])
    h = lambda j, i: (abs(j - d[1]) + abs(i - d[0]))
    pq = [(h(s[1], s[0]), 0, start, None)]
    best = {start: 0}
    prev = {}
    moves = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]
    while pq:
        f, c, cur, par = heapq.heappop(pq)
        if cur in prev:
            continue
        prev[cur] = par
        if cur == goal:
            break
        k, j, i = cur
        for dj, di in moves:
            nj, ni = j + dj, i + di
            if 0 <= nj < NY and 0 <= ni < NX and not gr[k][nj, ni]:
                cost = c + (1.414 if dj and di else 1.0) + (0.0 if (dj, di) in moves[:4] else 0.0)
                nxt = (k, nj, ni)
                if cost < best.get(nxt, 1e18):
                    best[nxt] = cost
                    heapq.heappush(pq, (cost + h(nj, ni), cost, nxt, cur))
        if both[j, i]:
            nxt = (1 - k, j, i)
            cost = c + via_cost
            if cost < best.get(nxt, 1e18) and not gr[1 - k][j, i]:
                best[nxt] = cost
                heapq.heappush(pq, (cost + h(j, i), cost, nxt, cur))
    if goal not in prev:
        return None
    path = []
    cur = goal
    while cur is not None:
        path.append(cur)
        cur = prev[cur]
    return path[::-1]


def _dilate(g, r):
    out = g.copy()
    for dj in range(-r, r + 1, 1):
        for di in range(-r, r + 1, 1):
            if dj * dj + di * di <= r * r:
                out |= np.roll(np.roll(g, dj, 0), di, 1)
    return out


KEEP = []


def emit(path, netname, src, dst):
    """Convertit le chemin en pistes (simplifie les segments colineaires) et vias."""
    net_ = b.FindNet(netname)
    pts = [(k, X0 + i * G, Y0 + j * G) for k, j, i in path]
    segs = []
    start = pts[0]
    prevp = pts[0]
    dirv = None
    for p in pts[1:]:
        if p[0] != prevp[0]:
            segs.append(('seg', prevp[0], start, prevp))
            segs.append(('via', prevp[1], prevp[2]))
            start = p
            dirv = None
        else:
            dv = (round(p[1] - prevp[1], 3), round(p[2] - prevp[2], 3))
            if dirv is not None and dv != dirv:
                segs.append(('seg', prevp[0], start, prevp))
                start = prevp
            dirv = dv
        prevp = p
    segs.append(('seg', prevp[0], start, prevp))
    for s in segs:
        if s[0] == 'seg':
            _, k, a, c = s
            if (a[1], a[2]) == (c[1], c[2]):
                continue
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(VECTOR2I(mm(a[1]), mm(a[2])))
            t.SetEnd(VECTOR2I(mm(c[1]), mm(c[2])))
            t.SetLayer(LAY[k])
            t.SetWidth(mm(TW))
            t.SetNet(net_)
            b.Add(t)
        else:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(VECTOR2I(mm(s[1]), mm(s[2])))
            v.SetWidth(mm(VIA_D))
            v.SetDrill(mm(VIA_DR))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetNet(net_)
            b.Add(v)
    # raccords exacts pastille -> premier point / dernier point
    def stub(pt, xy):
        if abs(pt[1] - xy[0]) + abs(pt[2] - xy[1]) > 1e-6:
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(VECTOR2I(mm(xy[0]), mm(xy[1])))
            t.SetEnd(VECTOR2I(mm(pt[1]), mm(pt[2])))
            t.SetLayer(pcbnew.F_Cu)
            t.SetWidth(mm(TW))
            t.SetNet(net_)
            b.Add(t)
    stub(pts[0], src)
    stub(pts[-1], dst)


def route(netname, a, c):
    """a, c : (ref, numero de pastille)."""
    pa, pc = pad(*a), pad(*c)
    src = (pcbnew.ToMM(pa.GetPosition().x), pcbnew.ToMM(pa.GetPosition().y))
    dst = (pcbnew.ToMM(pc.GetPosition().x), pcbnew.ToMM(pc.GetPosition().y))
    gr = build(netname)
    path = astar(gr, src, dst)
    if path is None:
        print('ECHEC', netname, a, c)
        return False
    emit(path, netname, src, dst)
    print('route', netname, a, c, len(path), 'cellules')
    return True


def reach(netname, xy, label):
    gr = build(netname)
    c = cell(*xy)
    for g in gr:
        g[max(c[1] - 3, 0):c[1] + 4, max(c[0] - 3, 0):c[0] + 4] = False
    vr = int((VIA_D / 2 + CLR) / G)
    vf = [~_dilate(g, vr) for g in gr]
    seen = np.zeros((2, NY, NX), bool)
    st = [(0, c[1], c[0])]
    seen[0, c[1], c[0]] = True
    n = 0
    xs, ys = [], []
    while st:
        k, j, i = st.pop()
        n += 1
        xs.append(i); ys.append(j)
        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nj, ni = j + dj, i + di
            if 0 <= nj < NY and 0 <= ni < NX and not gr[k][nj, ni] and not seen[k, nj, ni]:
                seen[k, nj, ni] = True
                st.append((k, nj, ni))
        if vf[0][j, i] and vf[1][j, i] and not seen[1 - k, j, i] and not gr[1 - k][j, i]:
            seen[1 - k, j, i] = True
            st.append((1 - k, j, i))
    print(label, 'cellules atteintes', n, 'x', round(X0 + min(xs) * G, 1), round(X0 + max(xs) * G, 1), 'y', round(Y0 + min(ys) * G, 1), round(Y0 + max(ys) * G, 1))

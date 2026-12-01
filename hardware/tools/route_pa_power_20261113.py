"""Routage du canal PA_PWR (exec dans l'espace de noms de pcb_pa_power_20261113.py)."""
exec(open('hardware/tools/route_tr_20261112.py', encoding='utf8').read())

pad('J14', '2').SetNet(b.FindNet('PA_PWR_REQ'))


def plane_via(ref, num):
    """via vers le plan (GND -> B.Cu, +3,3 V -> In2) a cote d'une pastille, relie par une courte piste F.Cu."""
    p = pad(ref, num)
    nt = p.GetNet()
    name = p.GetNetname()
    gr = build(name)
    pos = p.GetPosition()
    px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    vr = int((VIA_D / 2 + CLR) / G)
    free0 = ~_dilate(gr[0], vr)
    free1 = ~_dilate(gr[1], vr)
    best = None
    for rad in np.arange(0.9, 8.5, 0.2):
        for a in np.arange(0, 2 * math.pi, 0.2):
            x, y = float(px + rad * math.cos(a)), float(py + rad * math.sin(a))
            ci, cj = cell(x, y)
            if not (0 <= ci < NX and 0 <= cj < NY) or not (free0[cj, ci] and free1[cj, ci]):
                continue
            # la piste droite pastille -> via doit etre libre sur F.Cu
            n = int(rad / (G / 2)) + 1
            ok = True
            for s in range(1, n):
                ii, jj = cell(px + (x - px) * s / n, py + (y - py) * s / n)
                if gr[0][jj, ii] and s > 3:
                    ok = False
                    break
            if ok:
                best = (x, y)
                break
        if best:
            break
    if not best:
        # repli : parcours en largeur sur F.Cu depuis la pastille jusqu'a une cellule ou un via tient
        from collections import deque
        c0 = cell(px, py)
        for gg in (gr[0],):
            gg[max(c0[1] - 3, 0):c0[1] + 4, max(c0[0] - 3, 0):c0[0] + 4] = False
        par = {c0: None}
        dq = deque([c0])
        goal = None
        while dq and goal is None and len(par) < 400000:
            ci, cj = dq.popleft()
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                ni, nj = ci + di, cj + dj
                if (ni, nj) in par or not (0 <= ni < NX and 0 <= nj < NY) or gr[0][nj, ni]:
                    continue
                par[(ni, nj)] = (ci, cj)
                if free0[nj, ni] and free1[nj, ni] and (abs(ni - c0[0]) + abs(nj - c0[1])) > 5:
                    goal = (ni, nj)
                    break
                dq.append((ni, nj))
        if goal is None:
            print('ECHEC via', ref, num, name)
            return False
        path = []
        cur = goal
        while cur is not None:
            path.append(cur)
            cur = par[cur]
        path = path[::-1]
        pts = [(X0 + i * G, Y0 + j * G) for i, j in path]
        # simplification : segments colineaires
        out = [pts[0]]
        for k in range(1, len(pts) - 1):
            d1 = (round(pts[k][0] - pts[k - 1][0], 3), round(pts[k][1] - pts[k - 1][1], 3))
            d2 = (round(pts[k + 1][0] - pts[k][0], 3), round(pts[k + 1][1] - pts[k][1], 3))
            if d1 != d2:
                out.append(pts[k])
        out.append(pts[-1])
        prevp = (px, py)
        for q_ in out:
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(VECTOR2I(mm(float(prevp[0])), mm(float(prevp[1])))); t.SetEnd(VECTOR2I(mm(float(q_[0])), mm(float(q_[1]))))
            t.SetLayer(pcbnew.F_Cu); t.SetWidth(mm(0.25)); t.SetNet(nt); b.Add(t)
            prevp = q_
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(VECTOR2I(mm(float(prevp[0])), mm(float(prevp[1])))); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DR)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(nt); b.Add(v)
        print('via (parcours)', ref, num, name, round(prevp[0], 2), round(prevp[1], 2))
        return True
    x, y = round(best[0], 2), round(best[1], 2)
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pos); t.SetEnd(VECTOR2I(mm(x), mm(y))); t.SetLayer(pcbnew.F_Cu); t.SetWidth(mm(0.25)); t.SetNet(nt); b.Add(t)
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(VECTOR2I(mm(x), mm(y))); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DR)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(nt); b.Add(v)
    print('via', ref, num, name, x, y)
    return True


def pv(ref, num, dx, dy):
    """via de plan impose a (dx, dy) mm de la pastille (broches du milieu des SOT-23 : sortie droite avant les pistes de signal)."""
    p = pad(ref, num)
    nt = p.GetNet()
    pos = p.GetPosition()
    q = VECTOR2I(pos.x + mm(dx), pos.y + mm(dy))
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pos); t.SetEnd(q); t.SetLayer(pcbnew.F_Cu); t.SetWidth(mm(0.25)); t.SetNet(nt); b.Add(t)
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(q); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DR)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(nt); b.Add(v)
    print('via impose', ref, num, round(pcbnew.ToMM(q.x), 2), round(pcbnew.ToMM(q.y), 2))


pv('U104', '2', -2.0, 0.0)
pv('U104', '5', 2.0, 0.0)
pv('U106', '2', 0.0, 2.2)

LINKS = [
    ('PA_PWR_REQ', ('U104', '1'), ('J14', '2')),
    ('PA_PWR_REQ', ('U104', '1'), ('R192', '1')),
    ('PA_PWR_CMD', ('U104', '4'), ('R194', '1')),
    ('PA_PWR_CMD', ('R194', '1'), ('TP35', '1')),
    ('Net-(R194-Pad2)', ('R194', '2'), ('U106', '1')),
    ('PA_PWR_COM', ('U106', '4'), ('J25', '1')),
    ('PA_PWR_NO', ('U106', '3'), ('J25', '2')),
    ('PWR5_OK', ('U104', '3'), ('J20', '1')),
    ('WD_OK', ('U104', '6'), ('J20', '3')),
]
for nm, a, c in LINKS:
    route(nm, a, c)

for ref, num in [('R192', '2'), ('C201', '1'), ('C201', '2')]:
    plane_via(ref, num)

filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())

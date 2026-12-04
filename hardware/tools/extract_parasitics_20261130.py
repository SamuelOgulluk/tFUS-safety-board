"""Extracts the parasitics of the routed PCB for the full-board SPICE run.

Run with the KiCad Python:  "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/tools/extract_parasitics_20261130.py

Output (hardware/simulation/models/full_board/ (inputs) and results/full_board_20261130/ (report)):
  parasitics.inc        capacitance of every net to the plane under it, coupling capacitance between nets, via capacitance,
                        and series R/L (star from the driver) on the six isolated gate-drive nets
  parasitics_report.json  totals per net, assumptions

Assumed stack-up (not specified in the project): F.Cu | 0.10 mm prepreg | In1.Cu | 1.265 mm core | In2.Cu | 0.10 mm prepreg | B.Cu, eps_r 4.4,
copper 35 um outside and 17.5 um inside. Planes: In2.Cu (+3.3V / +5V zones) and B.Cu (GND zone). Capacitances use closed-form microstrip
and parallel-plate formulas: expect +-30 to 50 % accuracy.
"""
import json, math, collections
from pathlib import Path
import pcbnew

ROOT = Path(__file__).resolve().parents[2]
CC = ROOT / 'hardware/simulation/models/full_board'
OUT = CC / 'model'
PAR = OUT / 'parasitics'
PAR.mkdir(parents=True, exist_ok=True)
RES = ROOT / 'hardware/simulation/results/full_board_20261130'
RES.mkdir(parents=True, exist_ok=True)
BOARD = ROOT / 'hardware/board_safety/board_safety.kicad_pcb'
NODES = json.load(open(OUT / 'manifest.json'))['nodes']          # KiCad net name -> SPICE node
NODES = {k: v for k, v in NODES.items()}
EPS0 = 8.854e-15            # F/mm
ER = 4.4
STEP = 0.25                 # mm, sampling along tracks
Z = {'F.Cu': 0.0, 'In1.Cu': 0.1, 'In2.Cu': 1.365, 'B.Cu': 1.465}   # mm below the top, layer centres (copper thickness ignored)
PLANES = ['In2.Cu', 'B.Cu']
STAR = {'SER_G': ['R175', 'U86'], 'SER_SRC': ['U86'], 'SHT_G': ['R179', 'U89'], 'SHT_SRC': ['U89'], 'DUM_G': ['R187', 'U99'], 'DUM_SRC': ['U99']}
RHO = 1.72e-5               # ohm mm


def node(netname):
    n = netname.lstrip('/')
    if n in NODES:
        return NODES[n]
    for k, v in NODES.items():
        if k.replace('/', '') == n.replace('/', ''):
            return v
    return None


b = pcbnew.LoadBoard(str(BOARD))
LN = {b.GetLayerName(i): i for i in range(pcbnew.PCB_LAYER_ID_COUNT) if b.GetLayerName(i)}
mm = lambda v: v / 1e6

segs = []
vias = []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        vias.append((mm(t.GetX()), mm(t.GetY()), t.GetNetname()))
    elif t.GetClass() == 'PCB_TRACK':
        s, e = t.GetStart(), t.GetEnd()
        segs.append(dict(layer=b.GetLayerName(t.GetLayer()), x1=mm(s.x), y1=mm(s.y), x2=mm(e.x), y2=mm(e.y), w=mm(t.GetWidth()), net=t.GetNetname()))
    # arcs are rare; PCB_ARC counted as straight chords through GetClass
for t in b.GetTracks():
    if t.GetClass() == 'PCB_ARC':
        s, e = t.GetStart(), t.GetEnd()
        segs.append(dict(layer=b.GetLayerName(t.GetLayer()), x1=mm(s.x), y1=mm(s.y), x2=mm(e.x), y2=mm(e.y), w=mm(t.GetWidth()), net=t.GetNetname()))

zones = collections.defaultdict(list)
for z in b.Zones():
    for lid in z.GetLayerSet().Seq():
        n = b.GetLayerName(lid)
        if n in PLANES and z.GetNetname():
            zones[n].append(z)


def plane_under(layer, x, y):
    """(plane net name, height in mm) of the nearest plane below/above this point."""
    cands = sorted(((abs(Z[p] - Z[layer]), p) for p in PLANES if p != layer))
    for h, p in cands:
        for z in zones[p]:
            if z.HitTestFilledArea(LN[p], pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6)), 0):
                return z.GetNetname(), h
    return 'GND', abs(Z['B.Cu'] - Z[layer]) or 0.1


def cap_plane(w, h):
    """pF/mm of a strip of width w over a plane at height h (Hammerstad-type fit)."""
    r = w / h
    return EPS0 * ER * (r + 1.393 + 0.667 * math.log(r + 1.444)) * 1e12


# ---- samples ----
samples = []      # (layer, x, y, w, net, segidx)
for i, s in enumerate(segs):
    L = math.hypot(s['x2'] - s['x1'], s['y2'] - s['y1'])
    n = max(1, int(round(L / STEP)))
    for k in range(n):
        f = (k + .5) / n
        samples.append((s['layer'], s['x1'] + f * (s['x2'] - s['x1']), s['y1'] + f * (s['y2'] - s['y1']), s['w'], s['net'], i, L / n))

Cg = collections.defaultdict(float)            # (net, planeNet) -> pF
for layer, x, y, w, net, i, dl in samples:
    if not net:
        continue
    if layer == 'B.Cu':
        continue                                # on the ground plane layer
    pn, h = plane_under(layer, x, y)
    Cg[(net, pn)] += cap_plane(w, h) * dl

CELL = 2.0
grid = collections.defaultdict(list)
for k, sm in enumerate(samples):
    grid[(sm[0], int(sm[1] // CELL), int(sm[2] // CELL))].append(k)

Cc = collections.defaultdict(float)             # (netA, netB) -> pF
T_COPPER = {'F.Cu': .035, 'B.Cu': .035, 'In1.Cu': .0175, 'In2.Cu': .0175}
ADJ = {('F.Cu', 'In1.Cu'): 0.1, ('In1.Cu', 'In2.Cu'): 1.265}
for k, (layer, x, y, w, net, i, dl) in enumerate(samples):
    if not net:
        continue
    cx, cy = int(x // CELL), int(y // CELL)
    seen_lat, seen_vert = {}, {}
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for lay2 in ('F.Cu', 'In1.Cu', 'In2.Cu'):
                for k2 in grid.get((lay2, cx + dx, cy + dy), ()):
                    l2, x2, y2, w2, n2, i2, dl2 = samples[k2]
                    if n2 == net or not n2:
                        continue
                    d = math.hypot(x - x2, y - y2)
                    if lay2 == layer:
                        gap = d - (w + w2) / 2
                        if gap < 1.0 and (i2 not in seen_lat or gap < seen_lat[i2][0]):
                            seen_lat[i2] = (max(gap, .08), n2)
                    elif (layer, lay2) in ADJ or (lay2, layer) in ADJ:
                        if d < (w + w2) / 2 and i2 not in seen_vert:
                            seen_vert[i2] = (n2, ADJ.get((layer, lay2)) or ADJ[(lay2, layer)], min(w, w2))
    for i2, (gap, n2) in seen_lat.items():
        c = EPS0 * 3.0 * (T_COPPER[layer] / gap + .5 / (1 + gap / .3)) * 1e12 * dl / 2     # each pair seen from both sides: halve
        Cc[tuple(sorted((net, n2)))] += c
    for i2, (n2, h, wm) in seen_vert.items():
        Cc[tuple(sorted((net, n2)))] += EPS0 * ER * wm * dl / h * 1e12 / 2

for vx, vy, net in vias:
    if net:
        Cg[(net, 'GND')] += 0.4

# ---- series R/L star on the gate-drive nets ----
pad_of = {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        nn = p.GetNetname()
        if nn:
            pad_of.setdefault(nn, []).append((fp.GetReference(), p.GetNumber(), mm(p.GetX()), mm(p.GetY())))

star = {}
for net, hubs in STAR.items():
    pcbnet = next((n for n in pad_of if n.lstrip('/') == net), None)
    if pcbnet is None:
        continue
    pts = collections.defaultdict(list)
    keyf = lambda x, y: (round(x, 2), round(y, 2))
    adj = collections.defaultdict(list)
    for s in segs:
        if s['net'] != pcbnet:
            continue
        a, c = keyf(s['x1'], s['y1']), keyf(s['x2'], s['y2'])
        L = math.hypot(s['x2'] - s['x1'], s['y2'] - s['y1'])
        adj[a].append((c, L, s['w'], s['layer']))
        adj[c].append((a, L, s['w'], s['layer']))
    for vx, vy, vn in vias:
        pass
    pads = pad_of[pcbnet]

    def nearest_node(px, py):
        best = min(adj, key=lambda k: math.hypot(k[0] - px, k[1] - py)) if adj else None
        return best

    hub = next((p for h in hubs for p in pads if p[0] == h), pads[0])
    start = nearest_node(hub[2], hub[3])
    dist = {start: (0.0, 0.0, 0.0)}      # length, R, C  along the path
    import heapq
    pq = [(0.0, start)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u][0]:
            continue
        for v, L, w, lay in adj[u]:
            nd = d + L
            if v not in dist or nd < dist[v][0]:
                dist[v] = (nd, dist[u][1] + RHO * L / (w * T_COPPER[lay]), 0)
                heapq.heappush(pq, (nd, v))
    res = {}
    for ref, pin, px, py in pads:
        nd = nearest_node(px, py)
        res[(ref, pin)] = dist.get(nd, (0, 0, 0))[:2]
    star[net] = dict(hub=(hub[0], hub[1]), pads=res)

# ---- write ----
lines = ['* Parasitics extracted from board_safety.kicad_pcb (assumed stack-up, see hardware/tools/extract_parasitics_20261130.py)']
report = dict(nets={}, assumptions=__doc__.strip())
for (net, pn), c in sorted(Cg.items()):
    a = node(net)
    p = node(pn) or ('0' if pn == 'GND' else None)
    if a is None or p is None or a == p or c < 0.005:
        continue
    lines.append('CPG_%s_%s %s %s %.4fp' % (a, p, a, p, c))
    report['nets'].setdefault(a, {}).setdefault('c_plane_pF', 0)
    report['nets'][a]['c_plane_pF'] += c
for (n1, n2), c in sorted(Cc.items()):
    a, bb = node(n1), node(n2)
    if a is None or bb is None or a == bb or c < 0.01:
        continue
    if a in ('0', 'V3V3', 'V5') or bb in ('0', 'V3V3', 'V5'):
        # coupling to a rail node = capacitance to that rail
        x, y = (bb, a) if a in ('0', 'V3V3', 'V5') else (a, bb)
        lines.append('CPC_%s_%s %s %s %.4fp' % (x, y, x, y, c))
        continue
    lines.append('CPC_%s_%s %s %s %.4fp' % (a, bb, a, bb, c))
    report['nets'].setdefault(a, {}).setdefault('c_coupling_pF', 0)
    report['nets'][a]['c_coupling_pF'] += c
    report['nets'].setdefault(bb, {}).setdefault('c_coupling_pF', 0)
    report['nets'][bb]['c_coupling_pF'] += c
(PAR / 'parasitics.inc').write_text('\n'.join(lines) + '\n', encoding='ascii')

# star: per-pad series elements and the pin remap table
remap = {}
sl = ['* series R/L of the gate-drive nets (star from the driver pad, 0.45 nH/mm, copper 35/17.5 um)']
LPM = 0.45e-9      # H/mm
for net, d in star.items():
    hubnode = node(net)
    for (ref, pin), (length, r) in d['pads'].items():
        if (ref, pin) == d['hub'] or length < 1.0:
            continue
        pn = 'P_%s_%s_%s' % (hubnode, ref, pin)
        remap[(ref, pin)] = (hubnode, pn)
        sl.append('RPS_%s %s %s_m %.4f' % (pn, hubnode, pn, max(r, 1e-3)))
        sl.append('LPS_%s %s_m %s %.4fn' % (pn, pn, pn, LPM * length * 1e9))
    report['nets'].setdefault(hubnode, {})['star_hub'] = d['hub']
    report['nets'][hubnode]['star_pads_mm'] = {'%s.%s' % k: round(v[0], 1) for k, v in d['pads'].items()}
(PAR / 'parasitics_star.inc').write_text('\n'.join(sl) + '\n', encoding='ascii')
(PAR / 'star_remap.json').write_text(json.dumps({'%s|%s' % k: v for k, v in remap.items()}, indent=1))
report['totals'] = dict(tracks_mm=sum(math.hypot(s['x2'] - s['x1'], s['y2'] - s['y1']) for s in segs), vias=len(vias), c_plane_total_pF=sum(Cg.values()), c_coupling_total_pF=sum(Cc.values()))
(RES / 'parasitics_report.json').write_text(json.dumps(report, indent=1, default=str))
print(len(lines), 'parasitic capacitors;', len(sl) // 2, 'series pads;', report['totals'])

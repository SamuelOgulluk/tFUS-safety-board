"""Pose sur le PCB les 7 composants des moniteurs de la feuille support_nucleo (jamais importes) : R206 + C208 (V_DET_HI vers l'ADC du MCU)
et R207 a R211 (copies PWR5_OK, HW_SUPPLY_OK, TRX_CUT_OK, CLEAR_N, CONFIG_OK vers des GPIO du MCU).

Chaque composant est place au meilleur endroit libre : celui qui minimise la longueur de chevelu totale (pastille cote signal -> pastille la plus proche du meme
reseau ; pastille cote MON -> broche J14/J15 correspondante), a l'ecart des empreintes, des pistes, des vias et du bord de carte.
Les composants gardent le lien avec les symboles du schema (chemin KiCad) et leurs champs. RIEN n'est route.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/place_mon_20261123.py <pcb_entree> <pcb_sortie> <schema support_nucleo>
"""
import math
import re
import sys
import pcbnew

src, dst, sch = sys.argv[1], sys.argv[2], sys.argv[3]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(src)
LIBD = 'C:/Program Files/KiCad/10.0/share/kicad/footprints/'
# (ref, valeur, empreinte, net pastille 1, net pastille 2)
PARTS = [
    ('R206', '10k', 'Resistor_SMD:R_0603_1608Metric', 'V_DET_HI', 'V_DET_HI_MON'),
    ('C208', '100nF', 'Capacitor_SMD:C_0603_1608Metric', 'V_DET_HI_MON', 'GND'),
    ('R207', '47k', 'Resistor_SMD:R_0603_1608Metric', 'PWR5_OK', 'PWR5_OK_MON'),
    ('R208', '47k', 'Resistor_SMD:R_0603_1608Metric', 'HW_SUPPLY_OK', 'HW_SUPPLY_OK_MON'),
    ('R209', '47k', 'Resistor_SMD:R_0603_1608Metric', 'TRX_CUT_OK', 'TRX_CUT_OK_MON'),
    ('R210', '47k', 'Resistor_SMD:R_0603_1608Metric', 'CLEAR_N', 'CLEAR_N_MON'),
    ('R211', '47k', 'Resistor_SMD:R_0603_1608Metric', 'CONFIG_OK', 'CONFIG_OK_MON'),
]
# broche de J14 / J15 a laquelle chaque reseau MON aboutit (netlist du schema)
MONPIN = {'V_DET_HI_MON': ('J15', '33'), 'PWR5_OK_MON': ('J15', '13'), 'HW_SUPPLY_OK_MON': ('J15', '11'),
          'TRX_CUT_OK_MON': ('J14', '4'), 'CLEAR_N_MON': ('J14', '3'), 'CONFIG_OK_MON': ('J14', '1')}

txt = open(sch, encoding='utf8').read()
info = {}
for ref, *_ in PARTS:
    i = txt.index('(property "Reference" "%s"' % ref)
    s = txt.rfind('\n  (symbol\n', 0, i)
    e = txt.index('\n  )\n', i)
    blk = txt[s:e]
    uid = re.search(r'\(uuid "([0-9a-f-]+)"\)', blk).group(1)
    props = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', blk))
    info[ref] = (uid, props)
prefix = b.FindFootprintByReference('R212').GetPath().AsString().rsplit('/', 1)[0]

# --- obstacles
fps = [f for f in b.GetFootprints()]
def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
trk = []
for t in b.GetTracks():
    if type(t).__name__ == 'PCB_VIA':
        p = t.GetPosition(); trk.append((tomm(p.x), tomm(p.y), tomm(p.x), tomm(p.y), tomm(t.GetWidth()) / 2))
    elif type(t).__name__ == 'PCB_ARC':
        bx = t.GetBoundingBox(); trk.append((tomm(bx.GetX()), tomm(bx.GetY()), tomm(bx.GetRight()), tomm(bx.GetBottom()), 0.5))
    else:
        s_, e_ = t.GetStart(), t.GetEnd(); trk.append((tomm(s_.x), tomm(s_.y), tomm(e_.x), tomm(e_.y), tomm(t.GetWidth()) / 2))
board = b.GetBoardEdgesBoundingBox()
bx0, bx1, by0, by1 = [tomm(v) for v in (board.GetX(), board.GetRight(), board.GetY(), board.GetBottom())]
fp_boxes = []
for f in fps:
    bb = f.GetBoundingBox(False)   # sans les textes
    fp_boxes.append((tomm(bb.GetX()), tomm(bb.GetY()), tomm(bb.GetRight()), tomm(bb.GetBottom())))
for d in b.GetDrawings():   # textes de serigraphie du PCB : on evite de poser un composant dessous
    if d.GetClass() == 'PCB_TEXT' and d.IsOnLayer(pcbnew.F_SilkS):
        bb = d.GetBoundingBox()
        fp_boxes.append((tomm(bb.GetX()), tomm(bb.GetY()), tomm(bb.GetRight()), tomm(bb.GetBottom())))
EXCL = [(106 - 3, 62 - 3, 123 + 3, 76 + 3)]   # fenetre USB de la Nucleo dans le couvercle : on n'y pose rien
placed_boxes = []

def pad_xy(f, num):
    for p in f.Pads():
        if p.GetNumber() == num:
            q = p.GetPosition(); return tomm(q.x), tomm(q.y)

# pastilles du PCB par reseau
net_pads = {}
for f in fps:
    for p in f.Pads():
        n = p.GetNetname()
        if n:
            q = p.GetPosition(); net_pads.setdefault(n, []).append((f.GetReference(), p.GetNumber(), tomm(q.x), tomm(q.y)))

def free(cx, cy, rot, margin=0.5):
    # boite du composant (0603 : 3,2 x 1,1 mm) selon l'orientation
    hw, hh = (1.6, 0.55) if rot == 0 else (0.55, 1.6)
    x0, x1, y0, y1 = cx - hw, cx + hw, cy - hh, cy + hh
    if x0 < bx0 + 1.2 or x1 > bx1 - 1.2 or y0 < by0 + 1.2 or y1 > by1 - 1.2:
        return False
    for (a, c, d, e) in fp_boxes + placed_boxes + EXCL:
        if d > x0 - margin and a < x1 + margin and e > y0 - margin and c < y1 + margin:
            return False
    pads = [(cx - 0.825, cy), (cx + 0.825, cy)] if rot == 0 else [(cx, cy - 0.825), (cx, cy + 0.825)]
    for (ax, ay, bx_, by_, hwid) in trk:
        for (px, py) in pads:
            if seg_dist(px, py, ax, ay, bx_, by_) < 0.55 + hwid + 0.3:
                return False
    return True

def nearest(net, px, py, exclude_ref=None, only=None):
    best = None
    for (r, n, x, y) in net_pads.get(net, []):
        if r == exclude_ref:
            continue
        if only and (r, n) != only:
            continue
        d = math.hypot(x - px, y - py)
        if best is None or d < best:
            best = d
    return best if best is not None else 0.0

MONXY = {k: pad_xy(b.FindFootprintByReference(j), n) for k, (j, n) in MONPIN.items()}
print('broches MON :', {k: (round(v[0], 1), round(v[1], 1)) for k, v in MONXY.items()})
results = {}
for ref, val, fpid, n1, n2 in PARTS:
    lib, name = fpid.split(':')
    cands = []
    for rot in (0, 90):
        for iy in range(int(by0 * 2), int(by1 * 2)):
            cy = iy / 2
            for ix in range(int(bx0 * 2), int(bx1 * 2)):
                cx = ix / 2
                if rot == 0:
                    p1, p2 = (cx - 0.825, cy), (cx + 0.825, cy)
                else:
                    p1, p2 = (cx, cy - 0.825), (cx, cy + 0.825)
                if ref == 'C208':
                    r206 = results['R206']
                    jx, jy = MONXY[n1]
                    cost = math.hypot(p1[0] - r206['p2'][0], p1[1] - r206['p2'][1]) + math.hypot(p1[0] - jx, p1[1] - jy)
                else:
                    jx, jy = MONXY[n2]
                    cost = nearest(n1, *p1, exclude_ref=ref) + math.hypot(p2[0] - jx, p2[1] - jy)
                cands.append((cost, cx, cy, rot, p1, p2))
    cands.sort(key=lambda c: c[0])
    bestc = None
    for c in cands:
        if free(c[1], c[2], c[3]):
            bestc = c
            break
    assert bestc, 'aucun emplacement libre pour ' + ref
    cost, cx, cy, rot, p1, p2 = bestc
    hw, hh = (1.6, 0.55) if rot == 0 else (0.55, 1.6)
    placed_boxes.append((cx - hw, cy - hh, cx + hw, cy + hh))
    results[ref] = dict(x=cx, y=cy, rot=rot, p1=p1, p2=p2, cost=cost)
    f = pcbnew.FootprintLoad(LIBD + lib + '.pretty', name)
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    f.SetReference(ref)
    f.SetValue(val)
    uid, props = info[ref]
    f.SetPath(pcbnew.KIID_PATH('%s/%s' % (prefix, uid)))
    f.SetOrientationDegrees(rot)
    f.SetPosition(pcbnew.VECTOR2I(mm(cx), mm(cy)))
    f.SetLayer(pcbnew.F_Cu)
    for k, v in props.items():
        if k not in ('Reference', 'Value', 'Footprint', 'Datasheet'):
            f.SetField(k, v)
            f.GetField(k).SetVisible(False)
    for p in f.Pads():
        nn = n1 if p.GetNumber() == '1' else n2
        net = b.FindNet(nn)
        if net is None:   # reseau MON pas encore dans le PCB : on le cree (il se fusionnera avec la broche J14/J15 a la mise a jour depuis le schema)
            net = pcbnew.NETINFO_ITEM(b, nn)
            b.Add(net)
        p.SetNet(net)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    b.Add(f)
    print(ref, val, 'rot', rot, 'en (%.1f ; %.1f)' % (cx, cy), 'cout de chevelu %.1f mm' % cost, ' reseaux', n1, '/', n2)

zones = {}
for ref, r in results.items():
    a = pcbnew.BOX2I(pcbnew.VECTOR2I(mm(r['x'] - 4), mm(r['y'] - 4)), pcbnew.VECTOR2I(mm(8), mm(8)))
    for z in b.Zones():
        if z.GetBoundingBox().Intersects(a):
            zones[z.m_Uuid.AsString()] = z
pcbnew.ZONE_FILLER(b).Fill(list(zones.values()))
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)

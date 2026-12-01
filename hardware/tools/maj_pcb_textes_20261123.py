"""(1) Mise a jour du PCB depuis le schema (reseaux uniquement) ; (2) sérigraphie : ajout des etiquettes absentes et replacement propre des textes. AUCUN routage touche.

(1) Pour chaque reseau du schema dont les pastilles sont reparties sur plusieurs reseaux du PCB, les elements (pastilles, pistes, vias, zones) du reseau automatique
    'Net-(...)' sont rattaches au reseau nomme du schema (cas ARM_SW : J31.2 etait seule sur ARM_SW, R105.1, R124.1 et SW2 sur Net-(R105-Pad1)). Les pastilles sans reseau
    prennent celui du schema ('unconnected-(...)'). Le champ Description de J23 est aligne sur le schema.
(2) Etiquettes ajoutees quand elles manquent (J24, M8 J27/J28, jack J29, prises J30 a J32, LED D14 a D17, supports Nucleo J14/J15) ; textes qui se chevauchent ou passent sur une
    pastille deplaces a la place libre la plus proche ; references sans place libre envoyees sur la couche F.Fab (elles restent dans la documentation d'assemblage).
Usage (racine du projet, KiCad FERME) :
  passe A : kicad python hardware/tools/maj_pcb_textes_20261123.py <pcb_entree> <pcb_sortie> <netlist .net du schema> A
  passe B : kicad python hardware/tools/maj_pcb_textes_20261123.py <pcb_entree> <pcb_sortie> <netlist .net du schema> B <drc.json>
  (la passe B ne deplace que les textes que le DRC signale ; la passe A fait la mise a jour des reseaux et ajoute les etiquettes)
"""
import math
import re
import sys
import pcbnew

src, dst, netf = sys.argv[1:4]
MODE = sys.argv[4] if len(sys.argv) > 4 else 'A'
DRC = sys.argv[5] if len(sys.argv) > 5 else None
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
V = pcbnew.VECTOR2I
b = pcbnew.LoadBoard(src)

# =========================================================== (1) reseaux
net = open(netf, encoding='utf8').read()
part = net[net.index('\t(nets'):]
sch = {}
for blk in re.split(r'\n\t\t\(net\n', part)[1:]:
    name = re.search(r'\(name "([^"]*)"\)', blk).group(1)
    sch[name] = re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk)
pads = {}
for f in b.GetFootprints():
    for p in f.Pads():
        pads.setdefault((f.GetReference(), p.GetNumber()), []).append(p)

def get_net(name):
    ni = b.FindNet(name)
    if ni is None:
        ni = pcbnew.NETINFO_ITEM(b, name)
        b.Add(ni)
    return ni

merged = []
for name, members in (sch.items() if MODE == 'A' else []):
    groups = {}
    for (r, n) in members:
        for p in pads.get((r, n), []):
            groups.setdefault(p.GetNetname(), []).append(p)
    if not groups or (len(groups) == 1 and list(groups)[0] == name):
        continue
    tgt = get_net(name)
    for m, plist in groups.items():
        if m == name:
            continue
        auto = m.startswith('Net-(') or m == '' or m.startswith('unconnected-')
        if not auto:
            print('CONFLIT reseaux nommes non fusionnes :', name, '<->', m)
            continue
        if m == '':
            for p in plist:
                p.SetNet(tgt)
            merged.append((name, '(sans reseau)', len(plist)))
        else:
            n_items = 0
            for f in b.GetFootprints():
                for p in f.Pads():
                    if p.GetNetname() == m:
                        p.SetNet(tgt); n_items += 1
            for t in b.GetTracks():
                if t.GetNetname() == m:
                    t.SetNet(tgt); n_items += 1
            for z in b.Zones():
                try:
                    if z.GetNetname() == m:
                        z.SetNet(tgt); n_items += 1
                except AttributeError:
                    pass
            merged.append((name, m, n_items))
print('reseaux mis a jour :', merged)
j23 = b.FindFootprintByReference('J23')
if MODE == 'A':
  j23.SetField('Description', 'External 50 ohm / 100 W dummy load (floating resistor to GND on pin 2)')

# =========================================================== (2) serigraphie
bx0, bx1, by0, by1 = 22.0, 268.0, 25.2, 139.0
SILK = pcbnew.F_SilkS

def box(item):
    q = item.GetBoundingBox()
    return (tomm(q.GetX()), tomm(q.GetY()), tomm(q.GetRight()), tomm(q.GetBottom()))

def hits(a, c, m=0.0):
    return a[2] > c[0] - m and a[0] < c[2] + m and a[3] > c[1] - m and a[1] < c[3] + m

def obstacles(skip=None):
    out = []
    for f in b.GetFootprints():
        for p in f.Pads():
            out.append(box(p))
        for g in f.GraphicalItems():
            if g.GetLayer() == SILK and g is not skip:
                out.append(box(g))
        for fld in (f.Reference(), f.Value()):
            if fld is not skip and fld.IsVisible() and fld.GetLayer() == SILK:
                out.append(box(fld))
    for t in b.GetTracks():
        if type(t).__name__ == 'PCB_VIA':
            out.append(box(t))
    for d in b.GetDrawings():
        if d is not skip and d.GetLayer() == SILK:
            out.append(box(d))
    return out

TRK = []
for t_ in b.GetTracks():
    if type(t_).__name__ != 'PCB_VIA' and t_.GetLayer() == pcbnew.F_Cu:
        s0, e0 = t_.GetStart(), t_.GetEnd()
        TRK.append((tomm(s0.x), tomm(s0.y), tomm(e0.x), tomm(e0.y), tomm(t_.GetWidth()) / 2 + 0.1))

def on_track(nb):
    for (ax, ay, bx_, by_, hw) in TRK:
        if max(ax, bx_) + hw < nb[0] or min(ax, bx_) - hw > nb[2] or max(ay, by_) + hw < nb[1] or min(ay, by_) - hw > nb[3]:
            continue
        n = max(1, int(math.hypot(bx_ - ax, by_ - ay) / 0.3))
        for k in range(n + 1):
            x = ax + (bx_ - ax) * k / n; y = ay + (by_ - ay) * k / n
            if nb[0] - hw <= x <= nb[2] + hw and nb[1] - hw <= y <= nb[3] + hw:
                return True
    return False

def free(nb, obs, margin=0.0):
    if nb[0] < bx0 or nb[2] > bx1 or nb[1] < by0 or nb[3] > by1:
        return False
    return not any(hits(nb, o, margin) for o in obs)

def ring(cx, cy, w, h, dists):
    for d in dists:
        for k in range(16):
            a = k * math.pi / 8
            yield (cx + d * math.cos(a), cy + d * math.sin(a))

moved, fab, new_lab, left = [], [], [], []

# ---- etiquettes ajoutees
LABELS = [
    ('J24', 'MRI TR IN', 'E'), ('J27', 'E-STOP EXT 1', 'N'), ('J28', 'E-STOP EXT 2', 'N'), ('J29', '12 V DC', 'N'),
    ('J30', 'STOP', 'N'), ('J31', 'ARM', 'N'), ('J32', 'PWR', 'N'),
    ('D14', 'OK', 'N'), ('D15', 'ERR', 'N'), ('D16', 'ARM', 'N'), ('D17', 'RF', 'N'),
]
have = {d.GetText().strip().upper() for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT'}
for ref, text, side in (LABELS if MODE == 'A' else []):
    f = b.FindFootprintByReference(ref)
    if f is None or text.upper() in have:
        continue
    fb = f.GetBoundingBox(False)
    fx0, fy0, fx1, fy1 = tomm(fb.GetX()), tomm(fb.GetY()), tomm(fb.GetRight()), tomm(fb.GetBottom())
    # pour les pieces qui depassent du bord, on borne a la carte
    fx0, fy0, fx1, fy1 = max(fx0, 21.0), max(fy0, 24.3), min(fx1, 269.0), min(fy1, 140.0)
    cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2
    t = pcbnew.PCB_TEXT(b)
    t.SetLayer(SILK)
    t.SetText(text)
    t.SetTextSize(V(mm(1.0), mm(1.0)))
    t.SetTextThickness(mm(0.15))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    obs = obstacles()
    placed = None
    sides = {'N': ['N', 'E', 'W', 'S'], 'S': ['S', 'E', 'W', 'N'], 'E': ['E', 'N', 'S', 'W'], 'W': ['W', 'N', 'S', 'E']}[side]
    # d'abord sans toucher une piste, puis (si rien) en acceptant une piste ; toujours tout pres du connecteur (6 mm maximum)
    for avoid in (True, False):
        for rot in (0, 90):
            t.SetTextAngleDegrees(rot)
            for d in (0.6, 1.2, 2.0, 3.0):
                for s_ in sides:
                    t.SetPosition(V(mm(cx), mm(cy)))
                    q = box(t); w, h = q[2] - q[0], q[3] - q[1]
                    px, py = {'N': (cx, fy0 - h / 2 - d), 'S': (cx, fy1 + h / 2 + d), 'E': (fx1 + w / 2 + d, cy), 'W': (fx0 - w / 2 - d, cy)}[s_]
                    for dx in (0, -1, 1):
                        t.SetPosition(V(mm(px + (dx if s_ in 'NS' else 0)), mm(py + (dx if s_ in 'EW' else 0))))
                        if free(box(t), obs) and not (avoid and on_track(box(t))):
                            placed = (t.GetPosition().x, t.GetPosition().y, rot)
                            break
                    if placed:
                        break
                if placed:
                    break
            if placed:
                break
        if placed:
            break
    if placed:
        t.SetPosition(V(placed[0], placed[1])); t.SetTextAngleDegrees(placed[2])
        b.Add(t)
        new_lab.append((ref, text, round(tomm(placed[0]), 1), round(tomm(placed[1]), 1)))
    else:
        left.append((ref, text))
print('etiquettes ajoutees :', new_lab)
print('etiquettes sans place libre :', left)

# ---- textes de la carte qui se chevauchent
import json
flag_txt, flag_ref = set(), set()
if MODE == 'B':
    for v in json.load(open(DRC, encoding='utf8'))['violations']:
        if v['type'] in ('silk_overlap', 'silk_over_copper'):
            for i in v['items']:
                m = re.search(r"[Cc]hamp r[ée]f[ée]rence de (\S+)", i['description'])
                if m:
                    flag_ref.add(m.group(1))
                m = re.search(r"Texte PCB '([^']*)'", i['description'])
                if m:
                    flag_txt.add(m.group(1))
    print('textes signales :', sorted(flag_txt), '| references signalees :', sorted(flag_ref))
for d in list(b.GetDrawings()):
    if d.GetClass() != 'PCB_TEXT' or d.GetLayer() != SILK or not any(d.GetText().startswith(t) for t in flag_txt):
        continue
    obs = obstacles(skip=d)
    if free(box(d), obs):
        continue
    p0 = d.GetPosition(); x0, y0 = tomm(p0.x), tomm(p0.y)
    best = None
    for (px, py) in ring(x0, y0, 0, 0, (0.3, 0.6, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)):
        d.SetPosition(V(mm(px), mm(py)))
        if free(box(d), obs):
            best = (px, py); break
    if best:
        d.SetPosition(V(mm(best[0]), mm(best[1])))
        moved.append((d.GetText()[:18], round(x0, 1), round(y0, 1), round(best[0], 1), round(best[1], 1)))
    else:
        d.SetPosition(p0); left.append((d.GetText()[:18], 'non deplace'))
print('textes de la carte deplaces :', moved)

# ---- references qui se chevauchent
moved_ref = []
for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    ref = f.Reference()
    if f.GetReference() not in flag_ref or not ref.IsVisible() or ref.GetLayer() != SILK:
        continue
    obs = obstacles(skip=ref)
    if free(box(ref), obs, 0.0):
        continue
    tb = box(ref); w, h = tb[2] - tb[0], tb[3] - tb[1]
    fb = f.GetBoundingBox(False)
    fx0, fy0, fx1, fy1 = tomm(fb.GetX()), tomm(fb.GetY()), tomm(fb.GetRight()), tomm(fb.GetBottom())
    cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2
    p0 = ref.GetPosition()
    size0, th0 = ref.GetTextSize(), ref.GetTextThickness()
    done = None
    for fac in (1.0, 0.8):
        w2, h2 = w * fac, h * fac
        for d in (0.3, 0.8, 1.5, 2.5, 4.0, 6.0, 8.0):
            for (px, py) in [(cx, fy0 - h2 / 2 - d), (cx, fy1 + h2 / 2 + d), (fx0 - w2 / 2 - d, cy), (fx1 + w2 / 2 + d, cy),
                             (fx0 + w2 / 2, fy0 - h2 / 2 - d), (fx1 - w2 / 2, fy0 - h2 / 2 - d), (fx0 + w2 / 2, fy1 + h2 / 2 + d), (fx1 - w2 / 2, fy1 + h2 / 2 + d)]:
                nb = (px - w2 / 2, py - h2 / 2, px + w2 / 2, py + h2 / 2)
                if free(nb, obs, 0.0):
                    done = (px, py, fac); break
            if done:
                break
        if done:
            break
    if done:
        if done[2] < 1.0:
            ref.SetTextSize(V(int(size0.x * done[2]), int(size0.y * done[2]))); ref.SetTextThickness(int(th0 * done[2]))
        ref.SetPosition(V(mm(done[0]), mm(done[1])))
        moved_ref.append((f.GetReference(), round(done[0], 1), round(done[1], 1), done[2]))
    else:
        ref.SetLayer(pcbnew.F_Fab)
        fab.append(f.GetReference())
print('references deplacees :', moved_ref)
print('references envoyees sur F.Fab (aucune place libre sur la serigraphie) :', fab)

zs = []
for z in b.Zones():
    if not z.GetIsRuleArea():
        zs.append(z)
pcbnew.ZONE_FILLER(b).Fill(zs)
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)

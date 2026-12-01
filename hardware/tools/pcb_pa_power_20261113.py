"""Place le canal de coupure d'alimentation de l'ampli (J25, U104, U106, R192, R194, C201, TP35) sur le PCB.
Les positions sont cherchees automatiquement dans les zones libres de cuivre (F.Cu et In1.Cu pour les traversants), au plus pres d'une ancre.
Usage : kicad python hardware/tools/pcb_pa_power_20261113.py <dossier_projet> <netlist.xml> [fichier_routage.py]
"""
import sys, math
import xml.etree.ElementTree as E
import numpy as np
import pcbnew
from pcbnew import VECTOR2I, FromMM as mm

D = sys.argv[1]
NET = sys.argv[2]
b = pcbnew.LoadBoard(D + '/board_safety.kicad_pcb')
LIB = 'C:/Program Files/KiCad/10.0/share/kicad/footprints/'
X = E.parse(NET)
pins = {}
for n in X.findall('./nets/net'):
    for p in n.findall('node'):
        pins[(p.get('ref'), p.get('pin'))] = n.get('name')
comps = {c.get('ref'): c for c in X.findall('./components/comp')}

# (ref, donneur existant | None, (bibliotheque, empreinte) | None, angle)
PARTS = [
    ('U104', None, ('Package_TO_SOT_SMD', 'SOT-23-6'), 0),
    ('U106', None, ('Package_SO', 'SO-4_4.4x3.9mm_P2.54mm'), 0),
    ('J25', 'J18', None, 0),
    ('R194', 'R189', None, 0),
    ('R192', 'R189', None, 0),
    ('C201', 'C198', None, 0),
    ('TP35', 'TP34', None, 0),
]
import os
MARGIN = float(os.environ.get('PA_MARGIN', '2.0'))
ANCHOR = (float(sys.argv[4]) if len(sys.argv) > 4 else 186.0, float(sys.argv[5]) if len(sys.argv) > 5 else 62.0)

bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
R = 0.25
NX, NY = int(W / R) + 2, int(H / R) + 2
occ = {'F': np.zeros((NY, NX), bool), 'I': np.zeros((NY, NX), bool)}


def mark(g, l, t, r, bt, m):
    i0, i1 = max(int((l - X0 - m) / R), 0), min(int((r - X0 + m) / R) + 1, NX)
    j0, j1 = max(int((t - Y0 - m) / R), 0), min(int((bt - Y0 + m) / R) + 1, NY)
    g[j0:j1, i0:i1] = True


def box(it):
    q = it.GetBoundingBox()
    return [pcbnew.ToMM(v) for v in (q.GetX(), q.GetY(), q.GetRight(), q.GetBottom())]


for f in b.GetFootprints():
    bx = f.GetBoundingBox(False, False)
    c = [pcbnew.ToMM(v) for v in (bx.GetX(), bx.GetY(), bx.GetRight(), bx.GetBottom())]
    mark(occ['F'], *c, 0.7)
    for p in f.Pads():
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            mark(occ['I'], *box(p), 0.8)
for t in b.GetTracks():
    if t.GetLayer() == pcbnew.F_Cu or t.Type() == pcbnew.PCB_VIA_T:
        mark(occ['F'], *box(t), 0.5)
    if t.GetLayer() == pcbnew.In1_Cu or t.Type() == pcbnew.PCB_VIA_T:
        mark(occ['I'], *box(t), 0.5)
for g in occ.values():
    g[:int(3.0 / R), :] = True
    g[-int(3.0 / R):, :] = True
    g[:, :int(3.0 / R)] = True
    g[:, -int(3.0 / R):] = True
# zones d'exclusion materielles : trous de fixation, zone isolation IRM
for f in b.GetFootprints():
    if f.GetReference().startswith('H'):
        bx = f.GetBoundingBox(False, False)
        mark(occ['F'], *[pcbnew.ToMM(v) for v in (bx.GetX(), bx.GetY(), bx.GetRight(), bx.GetBottom())], 3.0)


def make(ref, donor, lib, ang):
    old = b.FindFootprintByReference(ref)
    if old is not None:
        b.Remove(old)
    if donor:
        f = pcbnew.Cast_to_FOOTPRINT(b.FindFootprintByReference(donor).Duplicate(True))
    else:
        f = pcbnew.FootprintLoad(LIB + lib[0] + '.pretty', lib[1])
        f.SetFPID(pcbnew.LIB_ID(lib[0], lib[1]))
    f.SetReference(ref)
    f.SetValue(comps[ref].findtext('value'))
    f.SetOrientationDegrees(ang)
    return f


def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
    return n


placed = []
for ref, donor, lib, ang in PARTS:
    f = make(ref, donor, lib, ang)
    f.SetPosition(VECTOR2I(0, 0))
    bx = f.GetBoundingBox(False, False)
    c0 = [pcbnew.ToMM(v) for v in (bx.GetX(), bx.GetY(), bx.GetRight(), bx.GetBottom())]
    w, h = c0[2] - c0[0], c0[3] - c0[1]
    ox, oy = -(c0[0] + c0[2]) / 2, -(c0[1] + c0[3]) / 2   # decalage centre de la boite -> origine
    th = ref == 'J25'
    best = None
    for rad in np.arange(0, 120, 0.5):
        for a in np.arange(0, 2 * math.pi, max(0.5 / max(rad, 1), 0.02)):
            x, y = ANCHOR[0] + rad * math.cos(a), ANCHOR[1] + rad * math.sin(a)
            l, t, r_, bt = x - w / 2 - 0.3, y - h / 2 - 0.3, x + w / 2 + 0.3, y + h / 2 + 0.3
            i0, i1 = int((l - X0) / R), int((r_ - X0) / R) + 1
            j0, j1 = int((t - Y0) / R), int((bt - Y0) / R) + 1
            if i0 < 0 or j0 < 0 or i1 >= NX or j1 >= NY:
                continue
            if occ['F'][j0:j1, i0:i1].any() or (th and occ['I'][j0:j1, i0:i1].any()):
                continue
            best = (x, y)
            break
        if best:
            break
    if not best:
        print('PAS DE PLACE pour', ref)
        sys.exit(1)
    x, y = round(best[0] * 4) / 4, round(best[1] * 4) / 4
    f.SetPosition(VECTOR2I(mm(x + ox), mm(y + oy)))
    mark(occ['F'], x - w / 2, y - h / 2, x + w / 2, y + h / 2, MARGIN)
    if th:
        mark(occ['I'], x - w / 2, y - h / 2, x + w / 2, y + h / 2, MARGIN)
    for p in f.Pads():
        nm = pins.get((ref, p.GetNumber()))
        p.SetNetCode(0)
        if nm is not None:
            p.SetNet(net(nm))
    for fld in f.GetFields():
        if fld.GetName() == 'Description':
            fld.SetText('')
        if fld.GetName() == 'Role':
            fld.SetText({'TP35': 'Point de test PA_PWR_CMD'}.get(ref, ''))
    if ref == 'C201':
        f.Reference().SetVisible(False)
    b.Add(f)
    placed.append((ref, round(x, 2), round(y, 2), round(w, 1), round(h, 1)))


def pad(ref, num):
    f = b.FindFootprintByReference(ref)
    for p in f.Pads():
        if p.GetNumber() == num:
            return p
    raise KeyError((ref, num))


if __name__ == '__main__':
    print('place', placed)
    pad('J14', '2').SetNet(net('PA_PWR_REQ'))
    if len(sys.argv) > 3 and sys.argv[3] != '-':
        exec(open(sys.argv[3], encoding='utf8').read())
    # chemins de liaison schema <-> PCB pour TOUS les composants (evite que la mise a jour depuis le schema supprime des empreintes)
    want = {}
    for c in X.findall('./components/comp'):
        sp = c.find('sheetpath').get('tstamps') if c.find('sheetpath') is not None else '/'
        ts = (c.findtext('tstamps') or '').split()
        if ts:
            want[c.get('ref')] = sp.rstrip('/') + '/' + ts[0]
    n_set = 0
    for f in b.GetFootprints():
        w = want.get(f.GetReference())
        if w and f.GetPath().AsString() != w:
            f.SetPath(pcbnew.KIID_PATH(w))
            n_set += 1
    print('chemins corriges :', n_set, '| empreintes sans symbole :', [f.GetReference() for f in b.GetFootprints() if f.GetReference() not in want])
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(D + '/board_safety.kicad_pcb')

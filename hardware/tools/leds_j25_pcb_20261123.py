"""PCB : (1) J26 (connecteur JST des voyants) remplace par quatre LED traversantes D14 a D17 soudees sur la carte ;
(2) J25 (SMA du contacteur) deplace sur le bord est, face vers l'est, pour supprimer la saillie du boitier au sud.

Les LED sont posees sur une rangee (pas de 8 mm) dans la zone libre la plus proche de l'ancien J26 ; elles gardent le lien avec les symboles du schema
(chemin KiCad) et les nets LED_x_A / LED_x_N. Rien n'est route : les liaisons restent en chevelu.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/leds_j25_pcb_20261123.py <pcb_entree> <pcb_sortie> <schema support_nucleo>
"""
import math
import re
import sys
import pcbnew

src, dst, sch = sys.argv[1], sys.argv[2], sys.argv[3]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
PITCH = 10.0   # pas des LED (espacement lisible ; corps de 5,8 mm)
b = pcbnew.LoadBoard(src)

# --- uuid des symboles D14..D17 dans le schema
txt = open(sch, encoding='utf8').read()
sym_uuid = {}
for ref in ('D14', 'D15', 'D16', 'D17'):
    i = txt.index('(property "Reference" "%s"' % ref)
    s = txt.rfind('\n  (symbol\n', 0, i)
    m = re.search(r'\(uuid "([0-9a-f-]+)"\)', txt[s:i])
    sym_uuid[ref] = m.group(1)
r212 = b.FindFootprintByReference('R212')
prefix = r212.GetPath().AsString().rsplit('/', 1)[0]

old26 = b.FindFootprintByReference('J26')
c26 = old26.GetPosition()
print('J26 ancien centre', round(tomm(c26.x), 1), round(tomm(c26.y), 1))
b.Remove(old26)

# --- recherche de 4 emplacements libres
fps = [f for f in b.GetFootprints() if f.GetReference() not in ('J25',)]
def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
trk = []
for t in b.GetTracks():
    if type(t).__name__ == 'PCB_VIA':
        p = t.GetPosition(); trk.append((tomm(p.x), tomm(p.y), tomm(p.x), tomm(p.y), 0.35))
    elif type(t).__name__ == 'PCB_ARC':
        bx = t.GetBoundingBox(); trk.append((tomm(bx.GetX()), tomm(bx.GetY()), tomm(bx.GetRight()), tomm(bx.GetBottom()), 0.5))
    else:
        s, e = t.GetStart(), t.GetEnd(); trk.append((tomm(s.x), tomm(s.y), tomm(e.x), tomm(e.y), tomm(t.GetWidth()) / 2))
board = b.GetBoardEdgesBoundingBox()
bx0, bx1, by0, by1 = [tomm(v) for v in (board.GetX(), board.GetRight(), board.GetY(), board.GetBottom())]
def free(cx, cy):
    # corps de la LED : cercle de 5,8 mm autour du centre ; pastilles a +/-1,27 mm
    if cx - 3.4 < bx0 + 1 or cx + 3.4 > bx1 - 1 or cy - 3.4 < by0 + 1 or cy + 3.4 > by1 - 1.5:
        return False
    for f in fps:
        bb = f.GetBoundingBox(False)
        if tomm(bb.GetRight()) > cx - 3.4 - 0.5 and tomm(bb.GetX()) < cx + 3.4 + 0.5 and tomm(bb.GetBottom()) > cy - 3.4 - 0.5 and tomm(bb.GetY()) < cy + 3.4 + 0.5:
            return False
    for (ax, ay, bx_, by_, hw) in trk:
        for px in (cx - 1.27, cx + 1.27):
            if seg_dist(px, cy, ax, ay, bx_, by_) < 0.8 + hw + 0.35:
                return False
    return True
cands = []
for cy in [y / 2 for y in range(2 * 112, 2 * 137)]:
    for cx in [x / 2 for x in range(2 * 150, 2 * 262)]:
        row = [cx + PITCH * k for k in range(4)]
        if all(free(x, cy) for x in row):
            d = math.hypot(tomm(c26.x) - (cx + 1.5 * PITCH), tomm(c26.y) - cy)
            cands.append((d, cx, cy))
cands.sort()
assert cands, 'aucune rangee libre'
d, cx, cy = cands[0]
print('rangee de LED : x', cx, 'a', cx + 3 * PITCH, ', y', cy, '(distance a l ancien J26 :', round(d, 1), 'mm)')
cfg = [('D14', 'OK', 'GREEN'), ('D15', 'FAULT', 'RED'), ('D16', 'ARMED', 'YELLOW'), ('D17', 'RF', 'BLUE')]
for k, (ref, name, color) in enumerate(cfg):
    f = pcbnew.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/LED_THT.pretty', 'LED_D5.0mm')
    f.SetFPID(pcbnew.LIB_ID('LED_THT', 'LED_D5.0mm'))
    f.SetReference(ref)
    f.SetValue(color)
    f.SetPath(pcbnew.KIID_PATH('%s/%s' % (prefix, sym_uuid[ref])))
    f.SetPosition(pcbnew.VECTOR2I(mm(cx + PITCH * k - 1.27), mm(cy)))
    f.SetLayer(pcbnew.F_Cu)
    f.SetField('Role', 'Voyant ' + {'OK': 'verte : tout va bien', 'FAULT': 'rouge : defaut / carte pas prete', 'ARMED': 'jaune : emission autorisee', 'RF': 'bleue : RF presente'}[name])
    f.GetField('Role').SetVisible(False)
    for p in f.Pads():
        p.SetNet(b.FindNet('LED_%s_N' % name) if p.GetNumber() == '1' else b.FindNet('LED_%s_A' % name))
        assert p.GetNet() is not None
    b.Add(f)
    print(ref, color, 'LED_%s' % name, (cx + PITCH * k, cy))

# --- J25 : bord est, face vers l'est
j25 = b.FindFootprintByReference('J25')
old = j25.GetPosition()
j25.SetOrientationDegrees(0)
new_y = 128.0
j25.SetPosition(pcbnew.VECTOR2I(mm(269.0 - 2.54), mm(new_y)))
print('J25 :', (round(tomm(old.x), 2), round(tomm(old.y), 2)), '->', (266.46, new_y), 'face vers l est')

area1 = pcbnew.BOX2I(pcbnew.VECTOR2I(mm(cx - 6), mm(cy - 6)), pcbnew.VECTOR2I(mm(36), mm(12)))
area2 = pcbnew.BOX2I(pcbnew.VECTOR2I(mm(255), mm(118)), pcbnew.VECTOR2I(mm(16), mm(20)))
zones = {}
for a in (area1, area2):
    for z in b.Zones():
        if z.GetBoundingBox().Intersects(a):
            zones[z.m_Uuid.AsString()] = z
pcbnew.ZONE_FILLER(b).Fill(list(zones.values()))
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)

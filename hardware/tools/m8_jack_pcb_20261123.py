"""PCB : carte prolongee de 26 mm vers le sud (bord a y = 165,0 mm) pour recevoir, faces vers le sud : embases M8 J27/J28, jack 12 V J29 et SMA J25 ;
prises debranchables J30 a J32 (boutons du couvercle) ; J18/J19 passent en bornier enfichable.

Le bord sud (y = 139,0 mm) est libre entre x = 50 et x = 170. Les embases M8 (Amphenol M8S-03PMMR-SF8001) et le jack (CUI PJ-102AH) gardent un recul de 8 mm
entre la colonne de broches et le bord ; le canon depasse hors de la carte. Rien n'est route (chevelu).
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/m8_jack_pcb_20261123.py <pcb_entree> <pcb_sortie> <schema support_nucleo>
"""
import re
import sys
import pcbnew

src, dst, sch = sys.argv[1], sys.argv[2], sys.argv[3]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(src)
txt = open(sch, encoding='utf8').read()
def sym_uuid(ref):
    i = txt.index('(property "Reference" "%s"' % ref)
    s = txt.rfind('\n  (symbol\n', 0, i)
    return re.search(r'\(uuid "([0-9a-f-]+)"\)', txt[s:i]).group(1)
prefix = b.FindFootprintByReference('R212').GetPath().AsString().rsplit('/', 1)[0]
OLD_EDGE = tomm(b.GetBoardEdgesBoundingBox().GetBottom())
EDGE = 165.0
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        for get_, set_ in ((d.GetStart, d.SetStart), (d.GetEnd, d.SetEnd)):
            q = get_()
            if abs(tomm(q.y) - OLD_EDGE) < 0.05:
                set_(pcbnew.VECTOR2I(q.x, mm(EDGE)))
print('contour : bord sud', round(OLD_EDGE, 2), '->', EDGE)

ALL_TRACKS = list(b.GetTracks())
# nouveaux nets
for n in ('ESTOP1_A', 'ESTOP1_B', 'ESTOP2_A', 'ARM_SW', '+12V_JACK'):
    if b.FindNet(n) is None:
        b.Add(pcbnew.NETINFO_ITEM(b, n))
def setnet(ref, pad, net):
    f = b.FindFootprintByReference(ref)
    p = [q for q in f.Pads() if q.GetNumber() == pad][0]
    p.SetNet(b.FindNet(net))
# boucles coupees : les pistes directes entre le contact d'arret d'urgence et le reste de la boucle sont retirees (la liaison passe maintenant par l'embase M8)
removed = {}
for net in ('Net-(J18-Pin_2)', 'TOMCO_AUX5_AU'):
    for t_ in ALL_TRACKS:
        if t_.GetNetname() == net:
            b.Remove(t_)
            removed[net] = removed.get(net, 0) + 1
print('pistes retirees (boucles a refaire par les M8) :', removed)
setnet('J18', '2', 'ESTOP1_A')
setnet('R162', '2', 'ESTOP1_B')
setnet('J19', '1', 'ESTOP2_A')
# (ref, bibliotheque, nom, valeur, x, y, rotation, {pastille: net})
JST = ('Connector_JST', 'JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical')
PARTS = [
    ('J27', 'Connector_Amphenol', 'Amphenol_M8S-03PMMR-SF8001', 'M8_ESTOP_EXT1', 60.0, EDGE - 8.0, 90, {'1': 'ESTOP1_A', '3': 'ESTOP1_B'}),
    ('J28', 'Connector_Amphenol', 'Amphenol_M8S-03PMMR-SF8001', 'M8_ESTOP_EXT2', 85.0, EDGE - 8.0, 90, {'1': 'ESTOP2_A', '3': 'TOMCO_AUX5_AU'}),
    ('J29', 'Connector_BarrelJack', 'BarrelJack_CUI_PJ-102AH_Horizontal', 'JACK_12V', 112.0, EDGE - 8.0, 0, {'1': '+12V_JACK', '2': 'GND'}),
    ('J30', JST[0], JST[1], 'STOP_BTN', 165.0, 150.0, 0, {'1': 'STOP_N', '2': 'GND'}),
    ('J31', JST[0], JST[1], 'ARM_BTN', 178.0, 150.0, 0, {'1': '+3.3V', '2': 'ARM_SW'}),
    ('J32', JST[0], JST[1], 'PWR_BTN', 191.0, 150.0, 0, {'1': '+12V_JACK', '2': '+12V_IN'}),
]
import math
def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + u * dx), py - (ay + u * dy))
TR = []
for t_ in ALL_TRACKS:
    if type(t_).__name__ == 'PCB_VIA':
        q = t_.GetPosition(); TR.append((tomm(q.x), tomm(q.y), tomm(q.x), tomm(q.y), 0.4))
    elif type(t_).__name__ == 'PCB_ARC':
        bb = t_.GetBoundingBox(); TR.append((tomm(bb.GetX()), tomm(bb.GetY()), tomm(bb.GetRight()), tomm(bb.GetBottom()), 0.5))
    else:
        s_, e_ = t_.GetStart(), t_.GetEnd(); TR.append((tomm(s_.x), tomm(s_.y), tomm(e_.x), tomm(e_.y), tomm(t_.GetWidth()) / 2))
others = [f for f in b.GetFootprints() if f.GetReference() not in ('J25',)]
placed_boxes = []
def fits(f):
    # pastilles : 0,9 mm de garde autour de toute piste ; encombrement sur la carte : pas de chevauchement avec un autre composant ni une piece deja placee
    for p_ in f.Pads():
        bb = p_.GetBoundingBox()
        cx, cy = tomm(bb.GetX() + bb.GetWidth() // 2), tomm(bb.GetY() + bb.GetHeight() // 2)
        r = max(tomm(bb.GetWidth()), tomm(bb.GetHeight())) / 2 + 0.9
        for (ax, ay, bx_, by_, hw) in TR:
            if seg_dist(cx, cy, ax, ay, bx_, by_) < r + hw:
                return False
    fb = f.GetBoundingBox(False)
    fx0, fx1, fy0, fy1 = tomm(fb.GetX()) - 1.5, tomm(fb.GetRight()) + 1.5, tomm(fb.GetY()) - 1.5, min(tomm(fb.GetBottom()), EDGE) + 1.5
    for o in others + placed_boxes:
        ob = o.GetBoundingBox(False) if hasattr(o, 'GetBoundingBox') else None
        if ob is None:
            continue
        if tomm(ob.GetRight()) > fx0 and tomm(ob.GetX()) < fx1 and tomm(ob.GetBottom()) > fy0 and tomm(ob.GetY()) < fy1:
            return False
    return True
def make(ref, lib, name, val, rot, nets):
    f = pcbnew.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/%s.pretty' % lib, name)
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    f.SetReference(ref); f.SetValue(val)
    f.SetPath(pcbnew.KIID_PATH('%s/%s' % (prefix, sym_uuid(ref))))
    f.SetOrientationDegrees(rot); f.SetLayer(pcbnew.F_Cu)
    f.SetField('Role', ROLE[ref]); f.GetField('Role').SetVisible(False)
    for p_ in f.Pads():
        n = nets.get(p_.GetNumber())
        if n:
            p_.SetNet(b.FindNet(n))
    return f
ROLE = {'J27': 'Embase M8 : arret d urgence externe (en serie dans la boucle)', 'J28': 'Embase M8 : arret d urgence externe (en serie dans la boucle)', 'J29': 'Jack 12 V 5,5 / 2,1 mm centre positif, en parallele sur J4', 'J30': 'Prise debranchable : bouton STOP du couvercle (en parallele sur SW1)', 'J31': 'Prise debranchable : bouton ARM du couvercle (en parallele sur SW2)', 'J32': 'Prise debranchable : bouton marche du couvercle (en serie entre le jack et la carte)'}
for ref, lib, name, val, x, y, rot, nets in PARTS:
    f = make(ref, lib, name, val, rot, nets)
    f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    b.Add(f)
    bx = f.GetBoundingBox(False)
    print(ref, name[:22], 'pos', (x, round(y, 2)), 'rot', rot, 'bbox x', round(tomm(bx.GetX()), 1), round(tomm(bx.GetRight()), 1), 'y', round(tomm(bx.GetY()), 1), round(tomm(bx.GetBottom()), 1))

# J25 (SMA) : retour sur le bord sud, face vers le sud (a 2,54 mm de la pastille centrale, comme J1/J2)
j25 = b.FindFootprintByReference('J25')
j25.SetOrientationDegrees(-90)
j25.SetPosition(pcbnew.VECTOR2I(mm(138.0), mm(EDGE - 2.54)))
print('J25 -> (138,0 ;', round(EDGE - 2.54, 2), ') face vers le sud')

# J18 / J19 : bornier a vis -> bornier enfichable (meme pas de 3,81 mm : memes positions de pastilles)
for ref in ('J18', 'J19'):
    old = b.FindFootprintByReference(ref)
    new = pcbnew.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/Connector_Phoenix_MC.pretty', 'PhoenixContact_MC_1,5_2-G-3.81_1x02_P3.81mm_Horizontal')
    new.SetFPID(pcbnew.LIB_ID('Connector_Phoenix_MC', 'PhoenixContact_MC_1,5_2-G-3.81_1x02_P3.81mm_Horizontal'))
    new.SetReference(ref); new.SetValue(old.GetValue()); new.SetPath(old.GetPath())
    new.SetOrientationDegrees(old.GetOrientationDegrees()); new.SetPosition(old.GetPosition()); new.SetLayer(old.GetLayer())
    for f_ in old.GetFields():
        if f_.GetName() not in ('Reference', 'Value', 'Datasheet', 'Description'):
            new.SetField(f_.GetName(), f_.GetText()); new.GetField(f_.GetName()).SetVisible(False)
    om = {p_.GetNumber(): p_ for p_ in old.Pads()}
    for p_ in new.Pads():
        p_.SetNet(om[p_.GetNumber()].GetNet())
    new.Reference().SetVisible(old.Reference().IsVisible()); new.Value().SetVisible(old.Value().IsVisible())
    b.Remove(old); b.Add(new)
    d_ = max(math.hypot(tomm(p_.GetPosition().x - om[p_.GetNumber()].GetPosition().x), tomm(p_.GetPosition().y - om[p_.GetNumber()].GetPosition().y)) for p_ in new.Pads())
    print(ref, 'bornier enfichable ; ecart maxi des pastilles :', round(d_, 2), 'mm')
area = pcbnew.BOX2I(pcbnew.VECTOR2I(mm(21), mm(OLD_EDGE - 10)), pcbnew.VECTOR2I(mm(248), mm(EDGE - OLD_EDGE + 12)))
zones = [z for z in b.Zones() if z.GetBoundingBox().Intersects(area)]
pcbnew.ZONE_FILLER(b).Fill(zones)
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)

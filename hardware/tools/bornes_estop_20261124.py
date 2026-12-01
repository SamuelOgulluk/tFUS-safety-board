"""J18 et J19 (arret d'urgence CH1 et CH2) : embase Phoenix MC 1,5/2-G-3,81 + fiche enfichable -> bornier a vis HORIZONTAL fixe, Phoenix MKDS 1/2-3,81 (ref. 1727010).

Meme pas (3,81 mm) et memes positions de pastilles : les pistes restent raccordees. Le fil entre PARALLELEMENT a la carte, par le cote ou il y a de la place :
 - J19 (rotation 0) : par le sud ;  J18 (rotation -90) : par l'ouest.
Le bloc MKDS de la bibliotheque KiCad (TerminalBlock_Phoenix_MKDS-1-2-3.81_1x02_P3.81mm_Horizontal) a l'entree de fil du cote -y de l'empreinte ; on cree donc dans Safety.pretty une variante
'Safety:TerminalBlock_Phoenix_MKDS-1-2-3.81_Horizontal_EntreePlusY' (graphismes retournes en y, modele 3D tourne de 180 degres autour du centre du bloc) dont l'entree est du cote +y.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/bornes_estop_20261124.py <pcb_entree> <pcb_sortie> <dossier Safety.pretty>
"""
import os
import sys
import pcbnew

src, dst, libdir = sys.argv[1:4]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
V = pcbnew.VECTOR2I
KLIB = 'C:/Program Files/KiCad/10.0/share/kicad/footprints/TerminalBlock_Phoenix.pretty'
BASE = 'TerminalBlock_Phoenix_MKDS-1-2-3.81_1x02_P3.81mm_Horizontal'
NEW = 'TerminalBlock_Phoenix_MKDS-1-2-3.81_Horizontal_EntreePlusY'

# ------------------------------------------------ 1. variante de l'empreinte (transformation du texte du .kicad_mod)
import re
txt = open(os.path.join(KLIB, BASE + '.kicad_mod'), encoding='utf8').read()

def fmt(v):
    r = ('%.4f' % v).rstrip('0').rstrip('.')
    return '0' if r in ('-0', '') else r

def flip_xy(m):
    return '(%s %s %s)' % (m.group(1), m.group(2), fmt(-float(m.group(3))))
txt = re.sub(r'\((start|end|center|xy|mid) ([-\d.]+) ([-\d.]+)\)', flip_xy, txt)
txt = re.sub(r'\(at ([-\d.]+) ([-\d.]+)( [-\d.]+)?\)', lambda m: '(at %s %s%s)' % (m.group(1), fmt(-float(m.group(2))), m.group(3) or ''), txt)
txt = txt.replace('(footprint "%s"' % BASE, '(footprint "%s"' % NEW, 1)
txt = txt.replace('"%s"' % BASE, '"%s"' % NEW)   # texte de la propriete Value
txt = re.sub(r'\(descr "[^"]*"\)', '(descr "Phoenix MKDS 1/2-3,81 (1727010), bornier a vis horizontal, entree de fil du cote +y (variante retournee de la bibliotheque KiCad). Pas 3,81 mm, 2 pastilles.")', txt, 1)
txt = re.sub(r'\(offset\s*\(xyz 0 0 0\)', '(offset (xyz 3.81 0 0)', txt)
txt = re.sub(r'\(rotate\s*\(xyz 0 0 0\)', '(rotate (xyz 0 0 180)', txt)
assert '(xyz 3.81 0 0)' in txt and '(xyz 0 0 180)' in txt, 'modele 3D non modifie'
os.makedirs(libdir, exist_ok=True)
open(os.path.join(libdir, NEW + '.kicad_mod'), 'w', encoding='utf8').write(txt)
print('empreinte creee :', os.path.join(libdir, NEW + '.kicad_mod'))

# ------------------------------------------------ 2. remplacement dans le PCB
b = pcbnew.LoadBoard(src)
for ref in ('J18', 'J19'):
    old = b.FindFootprintByReference(ref)
    assert old is not None
    rot = old.GetOrientationDegrees()
    pad1 = [p for p in old.Pads() if p.GetNumber() == '1'][0].GetPosition()
    pad2 = [p for p in old.Pads() if p.GetNumber() == '2'][0].GetPosition()
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads()}
    new = pcbnew.FootprintLoad(libdir, NEW)
    new.SetFPID(pcbnew.LIB_ID('Safety', NEW))
    new.SetOrientationDegrees(rot)
    new.SetPosition(pad1)
    new.SetReference(ref)
    new.SetValue(old.GetValue())
    new.SetPath(old.GetPath())
    new.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    new.SetLayer(old.GetLayer())
    for f in old.GetFields():
        if f.GetName() not in ('Reference', 'Value', 'Datasheet', 'Description'):
            new.SetField(f.GetName(), f.GetText())
            new.GetField(f.GetName()).SetVisible(False)
    for p in new.Pads():
        p.SetNet(nets[p.GetNumber()])
    for t_new, t_old in ((new.Reference(), old.Reference()), (new.Value(), old.Value())):
        t_new.SetVisible(t_old.IsVisible())
    got2 = [p for p in new.Pads() if p.GetNumber() == '2'][0].GetPosition()
    assert abs(got2.x - pad2.x) < mm(0.02) and abs(got2.y - pad2.y) < mm(0.02), (ref, tomm(got2.x), tomm(got2.y), tomm(pad2.x), tomm(pad2.y))
    b.Remove(old)
    b.Add(new)
    print(ref, ': remplace, rotation', rot, ', pastilles inchangees')
zs = [z for z in b.Zones() if not z.GetIsRuleArea()]
pcbnew.ZONE_FILLER(b).Fill(zs)
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)

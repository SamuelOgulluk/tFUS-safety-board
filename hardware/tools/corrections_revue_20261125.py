"""Corrections de schema apres la revue externe du 25/11/2026 (aucun routage) :
  - 5 etiquettes de nets de surveillance (PWR5_OK_MON, HW_SUPPLY_OK_MON, TRX_CUT_OK_MON, CLEAR_N_MON, CONFIG_OK_MON) pour que les noms du schema
    et du PCB concordent ;
  - champs Footprint de J18 / J19 alignes sur l'empreinte du PCB ;
  - R216 : 330 -> 301 ohms (courant d'entree de l'AQZ197 >= 10 mA au pire cas, fiche Panasonic : 10 a 30 mA) ; description de R216 et champs RS de U4 retires
    (le PCB ne les porte pas) ;
Usage (racine du projet, KiCad FERME) : python hardware/tools/corrections_revue_20261125.py
"""
import sys
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
import kicad_edit as ke
from kicad_edit import w, kids, get, prop, Q, Sch

ke.BASE = Path('hardware/board_safety')


def load(file, anchor):
    r = w.parse((ke.BASE / file).read_text(encoding='utf8'))
    sym = next(s for s in kids(r, 'symbol') if any(p[1] == 'Reference' and str(p[2]) == anchor for p in kids(s, 'property')))
    path = str(get(get(get(sym, 'instances'), 'project'), 'path')[1])
    return Sch(r, path, file)


# --- support_nucleo : etiquettes des copies de conditions
s = load('support_nucleo.kicad_sch', 'R207')
for ref, name in (('R207', 'PWR5_OK_MON'), ('R208', 'HW_SUPPLY_OK_MON'), ('R209', 'TRX_CUT_OK_MON'), ('R210', 'CLEAR_N_MON'), ('R211', 'CONFIG_OK_MON')):
    p = s.pp(s.syms[ref], 2)
    s.label(name, p, 0)
    print('label', name, p)
s.save()

# --- interverrouillage : J18
s = load('interverrouillage.kicad_sch', 'J18')
prop(s.syms['J18'], 'Footprint')[2] = Q('Safety:TerminalBlock_Phoenix_MKDS-1-2-3.81_Horizontal_EntreePlusY')
s.save()

# --- interface_tomco : J19, R216, U4
s = load('interface_tomco.kicad_sch', 'J19')
prop(s.syms['J19'], 'Footprint')[2] = Q('Safety:TerminalBlock_Phoenix_MKDS-1-2-3.81_Horizontal_EntreePlusY')
r216 = s.syms['R216']
prop(r216, 'Value')[2] = Q('301')
d = prop(r216, 'Description')
d[2] = Q('')
u4 = s.syms['U4']
for k in ('RS Part Number', 'RS Price/Stock'):
    for p in [p for p in kids(u4, 'property') if p[1] == k]:
        u4.remove(p)
s.save()
print('ok')

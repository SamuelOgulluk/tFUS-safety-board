"""Recopie vers le STM32 des conditions qui alimentent CLEAR_N (feuille support_nucleo), pour savoir quelle condition est en defaut.

U74A (CD74HC30) combine huit conditions OK. Ajouts (copies par 47 kohm, comme OV_TRIP_MON/WD_OK_MON) vers des GPIO libres :
  PWR5_OK      -> R207 -> PWR5_OK_MON      -> J15 pastille 13 (CN10 broche 14, PA11)
  HW_SUPPLY_OK -> R208 -> HW_SUPPLY_OK_MON -> J15 pastille 11 (CN10 broche 12, PA12)
  TRX_CUT_OK   -> R209 -> TRX_CUT_OK_MON   -> J14 pastille 4  (CN7 broche 3,  PC12)
  CLEAR_N      -> R210 -> CLEAR_N_MON      -> J14 pastille 3  (CN7 broche 4,  PD2)
  CONFIG_OK    -> R211 -> CONFIG_OK_MON    -> J14 pastille 1  (CN7 broche 2,  PC11)
  WD_OK_MON (existant, R122 47k, jusque-la seulement sur J9) -> J14 pastille 22 (CN7 broche 21, PB7)
GAIN_J1/J2_OK se deduisent de GAIN_Jx_REQ/ACT et OV_OK de OV_TRIP_MON, deja lus par le STM32.
Les pastilles etaient marquees non connectees.
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/add_condition_monitor_20261123.py <dossier_projet>
"""
import sys
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
import kicad_edit as ke
from kicad_edit import w, kids, get, Q, Sch

BASE = Path(sys.argv[1] if len(sys.argv) > 1 else 'hardware/board_safety')
ke.BASE = BASE
FILE = 'support_nucleo.kicad_sch'
r = w.parse((BASE / FILE).read_text(encoding='utf8'))


def conn(ref):
    return next(s for s in kids(r, 'symbol') if str(get(s, 'lib_id')[1]).startswith('Connector_Generic')
                and str([p for p in kids(s, 'property') if p[1] == 'Reference'][0][2]) == ref)


j15_sym = conn('J15')
inst = get(get(get(j15_sym, 'instances'), 'project'), 'path')
PATH = str(inst[1])
sch = Sch(r, PATH, FILE)
RES = 'Resistor_SMD:R_0603_1608Metric'
J = {'J14': sch.syms['J14'], 'J15': sch.syms['J15']}
for ref in ('R207', 'R208', 'R209', 'R210', 'R211'):
    assert ref not in sch.syms

# (net source, net copie, resistance ref, connecteur, pastille)
CH = [('PWR5_OK', 'PWR5_OK_MON', 'R207', 'J15', 13),
      ('HW_SUPPLY_OK', 'HW_SUPPLY_OK_MON', 'R208', 'J15', 11),
      ('TRX_CUT_OK', 'TRX_CUT_OK_MON', 'R209', 'J14', 4),
      ('CLEAR_N', 'CLEAR_N_MON', 'R210', 'J14', 3),
      ('CONFIG_OK', 'CONFIG_OK_MON', 'R211', 'J14', 1)]
WD = ('WD_OK_MON', 'J14', 22)
X0, DX, Y0 = 152.4, 25.4, 215.9

sch.text('SAFETY CONDITIONS READBACK : INPUTS OF U74A / CLEAR_N TO MCU GPIO', X0, 205.74)


def drop_nc(conn_ref, pad):
    p = sch.pp(J[conn_ref], pad)
    for nc in list(kids(r, 'no_connect')):
        a = get(nc, 'at')
        if abs(float(a[1]) - p[0]) < 0.02 and abs(float(a[2]) - p[1]) < 0.02:
            r.remove(nc)
            print('NC supprime sur', conn_ref, 'pastille', pad, p)


def side(pad):
    return 'left' if pad % 2 else 'right'


for i, (src, mon, ref, cr, pad) in enumerate(CH):
    drop_nc(cr, pad)
    x = X0 + DX * i
    rs = sch.add('Device:R', ref, '47k', x, Y0, RES, role='Copie %s vers GPIO MCU' % src)
    sch.net(rs, 1, src, 'up', 2.54)
    sch.net(rs, 2, mon, 'down', 2.54)
    sch.net(J[cr], pad, mon, side(pad), 3.81)
    print(src, '->', ref, '->', mon, '->', cr, pad)

drop_nc(WD[1], WD[2])
sch.net(J[WD[1]], WD[2], WD[0], side(WD[2]), 3.81)
print('WD_OK_MON ->', WD[1], WD[2])

sch.save()
print('ok ->', BASE / FILE)

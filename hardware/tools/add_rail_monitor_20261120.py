"""Surveillance des rails par le STM32, independante des regulateurs de la carte (feuille support_nucleo).

Quatre ponts diviseurs (+12 V, +6,5 V, +5 V, +3,3 V) vers des broches ADC libres du support J15 :
  +12V  : 47k / 10k -> RAIL_12V_MON -> J15 pastille 5  (CN10 broche 6,  PC5)
  +6V5  : 22k / 10k -> RAIL_6V5_MON -> J15 pastille 14 (CN10 broche 13, PA6)
  +5V   : 10k / 10k -> RAIL_5V_MON  -> J15 pastille 16 (CN10 broche 15, PA7)
  +3.3V : 10k / 10k -> RAIL_3V3_MON -> J15 pastille 23 (CN10 broche 24, PB1)
Chaque pont est suivi de 100 nF sur la broche ADC. Les pastilles etaient marquees non connectees.
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/add_rail_monitor_20261120.py <dossier_projet>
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
j15_sym = next(s for s in kids(r, 'symbol') if str(get(s, 'lib_id')[1]).startswith('Connector_Generic')
               and str([p for p in kids(s, 'property') if p[1] == 'Reference'][0][2]) == 'J15')
inst = get(get(get(j15_sym, 'instances'), 'project'), 'path')
PATH = str(inst[1])
sch = Sch(r, PATH, FILE)
RES, CAP = 'Resistor_SMD:R_0603_1608Metric', 'Capacitor_SMD:C_0603_1608Metric'
j15 = sch.syms['J15']

# (rail, net surveille, haut, bas, pastille J15, cote, x)
CH = [('12V', '+12V', '47k', '10k', 5, 'left', 152.4),
      ('6V5', '+6V5', '22k', '10k', 14, 'right', 177.8),
      ('5V', '+5V', '10k', '10k', 16, 'right', 203.2),
      ('3V3', '+3.3V', '10k', '10k', 23, 'left', 228.6)]
RN = [198]
CN = [204]
Y0 = 139.7

sch.text('RAIL MONITOR : MCU ADC, INDEPENDENT OF THE BOARD REGULATORS', 152.4, 128.27)

# supprime les symboles "non connecte" des pastilles utilisees
for ch in CH:
    p = sch.pp(j15, ch[4])
    for nc in list(kids(r, 'no_connect')):
        a = get(nc, 'at')
        if abs(float(a[1]) - p[0]) < 0.02 and abs(float(a[2]) - p[1]) < 0.02:
            r.remove(nc)
            print('NC supprime sur la pastille', ch[4], p)

for rail, net, top, bot, pad, side, x in CH:
    mon = 'RAIL_%s_MON' % rail
    rt = sch.add('Device:R', 'R%d' % RN[0], top, x, Y0, RES); RN[0] += 1
    rb = sch.add('Device:R', 'R%d' % RN[0], bot, x, Y0 + 15.24, RES); RN[0] += 1
    cc = sch.add('Device:C', 'C%d' % CN[0], '100nF', x + 7.62, Y0 + 15.24, CAP); CN[0] += 1
    sch.net(rt, 1, net, 'up', 2.54)
    sch.net(rt, 2, mon, 'down', 2.54)
    sch.net(rb, 1, mon, 'up', 2.54)
    sch.net(rb, 2, 'GND', 'down', 2.54)
    sch.net(cc, 1, mon, 'up', 2.54)
    sch.net(cc, 2, 'GND', 'down', 2.54)
    sch.net(j15, pad, mon, side, 3.81)
    print(rail, 'R/C ajoutes, pin J15', pad, sch.pp(j15, pad))

sch.save()
print('ok ->', BASE / FILE)

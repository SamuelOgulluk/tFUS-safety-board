"""Lecture du seuil de detection RF par le STM32 (feuille support_nucleo).

V_DET_HI (seuil haut du detecteur de presence RF, U14) est ramene vers une broche ADC libre du support J15 :
  V_DET_HI -> R206 10k -> V_DET_HI_MON (+ C208 100 nF vers GND) -> J15 pastille 33 (CN10 broche 34, PC4 = ADC1_IN14)
La demi-fenetre de detection vaut V_DET_HI - VBIAS_RF (1,25 V nominal), donc une seule lecture suffit
(le pont R76/R77/Rx/R79 est symetrique). Les 10 kohm isolent le noeud de detection du cable et de la broche MCU ;
les 100 nF absorbent le courant d'echantillonnage de l'ADC. La pastille etait marquee non connectee.
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/add_vdet_monitor_20261123.py <dossier_projet>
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
assert 'R206' not in sch.syms and 'C208' not in sch.syms

PAD, MON, SRC = 33, 'V_DET_HI_MON', 'V_DET_HI'
X, Y0 = 152.4, 185.42

sch.text('RF DETECTION THRESHOLD READBACK : V_DET_HI TO MCU ADC (PC4)', X, 176.53)

p = sch.pp(j15, PAD)
for nc in list(kids(r, 'no_connect')):
    a = get(nc, 'at')
    if abs(float(a[1]) - p[0]) < 0.02 and abs(float(a[2]) - p[1]) < 0.02:
        r.remove(nc)
        print('NC supprime sur la pastille', PAD, p)

rs = sch.add('Device:R', 'R206', '10k', X, Y0, RES, role='Isolation V_DET_HI vers ADC MCU')
cc = sch.add('Device:C', 'C208', '100nF', X + 7.62, Y0 + 15.24, CAP, role='Filtre ADC V_DET_HI_MON')
sch.net(rs, 1, SRC, 'up', 2.54)
sch.net(rs, 2, MON, 'down', 2.54)
sch.net(cc, 1, MON, 'up', 2.54)
sch.net(cc, 2, 'GND', 'down', 2.54)
sch.net(j15, PAD, MON, 'left', 3.81)
print('R206/C208 ajoutes, pin J15', PAD, p)

sch.save()
print('ok ->', BASE / FILE)

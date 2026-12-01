"""Voyants de face avant sur la carte (feuille support_nucleo) : quatre LED pilotees par un seul 74AHCT14 (SOIC-14), sans le STM32.

  VERT   : CLEAR_N a 1 = toutes les conditions de bon fonctionnement sont reunies
  ROUGE  : CLEAR_N a 0 = une condition manque (defaut ou carte pas prete) ; peut coexister avec les autres
  JAUNE  : Blanking a 1 = l'emission est autorisee (arme)
  BLEU   : RF_PRESENT a 1 = de la RF est effectivement detectee

Chaque voyant : +5 V -> resistance 470 ohm -> LED (en face avant, via J26) -> sortie d'un inverseur du 74AHCT14 (puits de courant).
Entrees a haute impedance, compatibles 3,3 V (AHCT) : aucune charge utile sur les signaux de securite. Sans alimentation, aucune LED ne s'allume.
J26 (JST PHD 2x4, pas 2 mm) : paires anode/cathode des quatre LED, dans l'ordre vert, rouge, jaune, bleu.
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/add_panel_leds_20261124.py <dossier_projet>
"""
import sys
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
import kicad_edit as ke
from kicad_edit import w, kids, get, Sch

BASE = Path(sys.argv[1] if len(sys.argv) > 1 else 'hardware/board_safety')
ke.BASE = BASE
FILE = 'support_nucleo.kicad_sch'
r = w.parse((BASE / FILE).read_text(encoding='utf8'))
j15_sym = next(s for s in kids(r, 'symbol') if str(get(s, 'lib_id')[1]).startswith('Connector_Generic')
               and str([p for p in kids(s, 'property') if p[1] == 'Reference'][0][2]) == 'J15')
PATH = str(get(get(get(j15_sym, 'instances'), 'project'), 'path')[1])
sch = Sch(r, PATH, FILE)
RES, CAP = 'Resistor_SMD:R_0603_1608Metric', 'Capacitor_SMD:C_0603_1608Metric'
SOIC = 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'
JFP = 'Connector_JST:JST_PHD_B8B-PHDSS_2x04_P2.00mm_Vertical'

sch.text('FRONT PANEL INDICATORS : HARDWARE DRIVEN, INDEPENDENT OF THE MCU', 40.0, 205.0)

# unite du 74HC14 (broches : A1=1 Y1=2 ; A2=3 Y2=4 ; A3=5 Y3=6 ; A4=9 Y4=8 ; A5=11 Y5=10 ; A6=13 Y6=12)
UNITS = {1: (1, 2), 2: (3, 4), 3: (5, 6), 4: (9, 8), 5: (11, 10), 6: (13, 12)}
CH = [('OK', 'green', 'CLEAR_N', 1, 'R212'),
      ('FAULT', 'red', 'LED_OK_N', 2, 'R213'),
      ('ARMED', 'yellow', 'Blanking', 3, 'R214'),
      ('RF', 'blue', 'RF_PRESENT', 4, 'R215')]
Y = 226.06
X0 = 40.64
for k, (name, color, sig, unit, rref) in enumerate(CH):
    x = X0 + k * 30.48
    u = sch.add('74xx:74HC14', 'U107', 'SN74AHCT14DR', x, Y, SOIC, unit=unit)
    ain, yout = UNITS[unit]
    sch.net(u, ain, sig, 'left', 3.81)
    sch.net(u, yout, 'LED_%s_N' % name, 'right', 3.81)
    rr = sch.add('Device:R', rref, '470', x + 15.24, Y + 15.24, RES)
    sch.net(rr, 1, '+5V', 'up', 2.54)
    sch.net(rr, 2, 'LED_%s_A' % name, 'down', 2.54)
    print(name, color, 'entree', sig, 'inverseur', unit)
# inverseurs inutilises : entrees a GND, sorties non connectees
for unit in (5, 6):
    x = X0 + 4 * 30.48 + (unit - 5) * 25.4
    u = sch.add('74xx:74HC14', 'U107', 'SN74AHCT14DR', x, Y, SOIC, unit=unit)
    ain, yout = UNITS[unit]
    sch.net(u, ain, 'GND', 'left', 3.81)
    sch.nc(u, yout)
# alimentation du boitier
up = sch.add('74xx:74HC14', 'U107', 'SN74AHCT14DR', X0 + 4 * 30.48 + 68.58, Y, SOIC, unit=7)
sch.net(up, 14, '+5V', 'up', 3.81)
sch.net(up, 7, 'GND', 'down', 3.81)
cc = sch.add('Device:C', 'C209', '100nF', X0 + 4 * 30.48 + 111.76, Y, CAP)
sch.net(cc, 1, '+5V', 'up', 2.54)
sch.net(cc, 2, 'GND', 'down', 2.54)
# connecteur des LED de face avant
j26 = sch.add('Connector_Generic:Conn_02x04_Odd_Even', 'J26', 'FRONT_PANEL_LEDS', X0 + 4 * 30.48 + 160.02, Y, JFP)
for k, (name, color, sig, unit, rref) in enumerate(CH):
    sch.net(j26, 2 * k + 1, 'LED_%s_A' % name, 'left', 3.81)   # anode (apres la resistance)
    sch.net(j26, 2 * k + 2, 'LED_%s_N' % name, 'right', 3.81)  # cathode (sortie de l'inverseur)
sch.save()
print('ok ->', BASE / FILE)

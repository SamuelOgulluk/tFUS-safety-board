"""Ajoute la feuille COUPURE TRANSDUCTEUR (interrupteur RF serie + derivation amortie) au projet board_safety.

Usage (depuis la racine du projet, KiCad ferme) :
    "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/tools/add_coupure_transducteur_20261104.py

Effets :
  - cree hardware/board_safety/coupure_transducteur.kicad_sch
  - ajoute la feuille dans board_safety.kicad_sch (page 8)
  - ajoute le symbole Safety:DCDC_ISO dans Safety.kicad_sym
  - interverrouillage.kicad_sch : la 8e entree de U74 (fixee a +3,3 V) devient TRX_CUT_OK
Sauvegardes prealables : archives/avant_coupure_transducteur_20261104/
"""
import sys, re, uuid
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
import kicad_edit as ke
from kicad_edit import w, kids, get, Q, Sch, newroot

BASE = Path('hardware/board_safety')
ROOT = '2472ee6c-2b58-45e1-8d90-f820df896460'
SHEET = str(uuid.uuid4())
FILE = 'coupure_transducteur.kicad_sch'
ke.counts.update({'R': 173, 'C': 172, 'TP': 30, 'U': 85})
cnt = {'D': 3, 'Q': 1, 'J': 20}


def nxt(p):
    cnt[p] += 1
    return p + str(cnt[p])


# ---------------------------------------------------------------- symbole DC-DC isole (bibliotheque Safety)
def dcdc_symbol(name):
    def fx(size='1.27'):
        return ['effects', ['font', ['size', size, size]]]

    def prop(k, v, y, hide=False):
        p = ['property', Q(k), Q(v), ['at', '0', str(y), '0'], ['show_name', 'no'], ['do_not_autoplace', 'no']]
        if hide:
            p.append(['hide', 'yes'])
        p.append(fx())
        return p

    def pin(typ, x, y, ang, nm, num):
        return ['pin', typ, 'line', ['at', str(x), str(y), str(ang)], ['length', '2.54'],
                ['name', Q(nm), fx()], ['number', Q(num), fx()]]
    short = name.split(':')[-1]
    return ['symbol', Q(name), ['pin_names', ['offset', '1.016']], ['exclude_from_sim', 'no'], ['in_bom', 'yes'],
            ['on_board', 'yes'], ['in_pos_files', 'yes'], ['duplicate_pin_numbers_are_jumpers', 'no'],
            prop('Reference', 'U', 6.35), prop('Value', 'R05P215S/P', -6.35), prop('Footprint', 'Safety:RECOM_R05P2_SIP7', 0, True),
            prop('Datasheet', '', 0, True),
            prop('Description', 'RECOM R05P215S/P : DC-DC isole 2 W, 5 V vers 15 V (non regule), SIP7, 6,4 kVDC, protection court-circuit continue', 0, True),
            ['symbol', Q(short + '_0_1'),
             ['rectangle', ['start', '-7.62', '5.08'], ['end', '7.62', '-5.08'],
              ['stroke', ['width', '0.254'], ['type', 'default']], ['fill', ['type', 'background']]],
             ['polyline', ['pts', ['xy', '0', '5.08'], ['xy', '0', '-5.08']],
              ['stroke', ['width', '0.254'], ['type', 'dash']], ['fill', ['type', 'none']]]],
            ['symbol', Q(short + '_1_1'),
             pin('power_in', -10.16, 2.54, 0, 'VIN+', '1'), pin('power_in', -10.16, -2.54, 0, 'VIN-', '2'),
             pin('power_out', 10.16, 2.54, 180, 'VOUT+', '7'), pin('power_out', 10.16, -2.54, 180, 'VOUT-', '5')]]


sym = dcdc_symbol('DCDC_ISO')
lib_path = BASE / 'Safety.kicad_sym'
lib_txt = lib_path.read_text(encoding='utf8')
if '(symbol "DCDC_ISO"' not in lib_txt:
    block = w.out(sym, 1)
    i = lib_txt.rstrip().rfind(')')
    lib_txt = lib_txt[:i] + '  ' + block + '\n' + lib_txt[i:]
    lib_path.write_text(lib_txt, encoding='utf8')

# ---------------------------------------------------------------- feuille
r = newroot('A3')
sch = Sch(r, f'/{ROOT}/{SHEET}', FILE)
lib_sym = dcdc_symbol('Safety:DCDC_ISO')
sch.libs.append(lib_sym)

_add = sch.add


def _snap(v):
    return round(round(float(v) / 2.54) * 2.54, 4)


sch.add = lambda libid, ref, value, x, y, *a, **k: _add(libid, ref, value, _snap(x), _snap(y), *a, **k)

DIR = {'0': 'left', '180': 'right', '90': 'down', '270': 'up'}


def pin_angle(s, num):
    lib = next(a for a in kids(sch.libs, 'symbol') if a[1] == get(s, 'lib_id')[1])
    un = int(get(s, 'unit')[1])
    for sub in kids(lib, 'symbol'):
        if int(str(sub[1]).split('_')[-2]) in (0, un):
            for p in kids(sub, 'pin'):
                if str(get(p, 'number')[1]) == str(num):
                    return str(int(float(get(p, 'at')[3])))


def conn(s, num, name, length=3.81):
    sch.net(s, num, name, DIR[pin_angle(s, num)], length)


def hook(s, mapping, nc=()):
    for k, v in mapping.items():
        conn(s, k, v)
    for k in nc:
        sch.nc(s, k)


def mpn(s, part, maker):
    i = next(k for k, x in enumerate(s) if isinstance(x, list) and x and x[0] == 'pin')
    for key, val in (('MPN', part), ('Manufacturer', maker)):
        s.insert(i, ['property', Q(key), Q(val), ['at', '0', '0', '0'], ['hide', 'yes'],
                     ['effects', ['font', ['size', '1', '1']]]])
        i += 1


def mos(ref_val, role, x, y, d, g, sr, ref=None):
    s = sch.add('Transistor_FET:Q_NMOS_GDS', ref or nxt('Q'), 'IPD60R360P7', x, y, 'Package_TO_SOT_SMD:TO-252-2', role=role)
    mpn(s, 'IPD60R360P7ATMA1', 'Infineon')
    hook(s, {'1': g, '2': d, '3': sr})
    return s


def gate_ic(lib, value, x, y, a, b, yo, role, dec=(15, -12)):
    s = sch.ic(lib, value, x, y, 'Package_TO_SOT_SMD:SOT-23-5', role=role)
    m = {'3': 'GND', '5': '+3.3V', '4': yo}
    if lib.endswith(('G14', 'G17')):
        m['2'] = a
        sch.nc(s, '1')
    else:
        m['1'] = a
        m['2'] = b
    hook(s, m)
    sch.dec(x + dec[0], y + dec[1], '+3.3V', 'U' + str(ke.counts['U']))
    return s


# ---- titres
sch.text('COUPURE TRANSDUCTEUR - interrupteur RF serie + derivation amortie, pilotes par Blanking', 20, 14, 2.0)
sch.text('Nets : Blanking (U75B), ARMED (U58), +3.3V, +5V, +12V, GND existants. Sortie vers U74 : TRX_CUT_OK. '
         'MOSFET IPD60R360P7 (600 V), pilotes STGAP2SCM, DC-DC RECOM R05P215S/P.', 20, 21, 1.27)

# ---- 1. chemin RF
sch.text('1. CHEMIN RF (domaine 50 ohms, avant le reseau LC)', 20, 32, 1.5)
ja = sch.add('Connector:Conn_Coaxial', nxt('J'), 'BNC 031-5539', 30, 55,
             'Connector_Coaxial:BNC_Amphenol_031-5539_Vertical', role='RF_AMPLI_IN : entree RF depuis la sortie de l ampli (100 W)')
mpn(ja, '031-5539', 'Amphenol RF')
hook(ja, {'1': 'TRX_AMP_IN', '2': 'GND'})
mos('', 'Interrupteur serie A : drain cote ampli, source commune', 70, 55, 'TRX_AMP_IN', 'SER_G', 'SER_SRC')
mos('', 'Interrupteur serie B : drain cote transducteur, source commune', 105, 55, 'TRX_LINE', 'SER_G', 'SER_SRC')
tv = sch.add('Device:D_TVS', nxt('D'), 'SMCJ170CA', 135, 62, 'Diode_SMD:D_SMC', angle=90,
             role='Ecrete la ligne apres l interrupteur : VRWM 170 V, VBR min 189 V, clamp 275 V, 1,5 kW')
mpn(tv, 'SMCJ170CA', 'Littelfuse / Bourns / Vishay')
hook(tv, {'1': 'TRX_LINE', '2': 'GND'})
jt = sch.add('Connector:Conn_Coaxial', nxt('J'), 'BNC 031-5539', 170, 55,
             'Connector_Coaxial:BNC_Amphenol_031-5539_Vertical', role='TRX_OUT : sortie vers relais coaxial externe puis reseau LC et transducteur')
mpn(jt, '031-5539', 'Amphenol RF')
hook(jt, {'1': 'TRX_LINE', '2': 'GND'})
ref_d = ke.counts['R'] + 1
rd = sch.add('Device:R', 'R' + str(ref_d), '4.7R 2W 1%', 75, 100, 'Resistor_SMD:R_2512_6332Metric', angle=90,
             role='Resistance d amortissement de la derivation : ajuster au banc selon le reseau LC')
ke.counts['R'] = ref_d
hook(rd, {'1': 'TRX_LINE', '2': 'SHT_A'})
mos('', 'Derivation A : drain cote amortisseur, source commune', 110, 100, 'SHT_A', 'SHT_G', 'SHT_SRC')
mos('', 'Derivation B : drain a GND, source commune', 145, 100, 'GND', 'SHT_G', 'SHT_SRC')
sch.text('Serie ouvert par defaut. Derivation fermee seulement apres ouverture du serie (delais en section 4).', 25, 125, 1.0)
sch.text('Entree ampli : ne rien ajouter avant cet interrupteur. Relais coaxial de secours : externe (bornier J23).', 25, 130, 1.0)

# ---- 2/3. pilotes de grille isoles


def drive_block(ox, oy, tag, cmd, vh, src, g1, g2, gdrv, ledA, fb, title):
    sch.text(title, ox, oy - 12, 1.5)
    ic = sch.ic('Driver_FET:STGAP2SCM', 'STGAP2SCM', ox + 30, oy + 20, 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
                role='Pilote de grille isole ' + tag)
    hook(ic, {'1': '+3.3V', '2': cmd, '3': 'GND', '4': 'GND', '5': vh, '6': gdrv, '7': g1, '8': src})
    sch.passive('C', '100nF', ox + 5, oy + 5, '+3.3V', 'GND', 'Decouplage VDD pilote ' + tag, tol='10% X7R')
    sch.passive('C', '2.2uF', ox + 55, oy + 45, vh, src, 'Reservoir grille ' + tag, tol='10% X7R')
    sch.passive('C', '100nF', ox + 62, oy + 45, vh, src, 'Decouplage VH ' + tag, tol='10% X7R')
    dc = sch.add('Safety:DCDC_ISO', 'U' + str(ke.counts['U'] + 1), 'R05P215S/P', ox + 95, oy + 20, 'Safety:RECOM_R05P2_SIP7',
                 role='Alimentation isolee ' + tag + ' : VOUT- relie a la source des MOSFET')
    ke.counts['U'] += 1
    mpn(dc, 'R05P215S/P', 'RECOM')
    hook(dc, {'1': '+5V', '2': 'GND', '7': vh, '5': src})
    sch.passive('C', '4.7uF', ox + 95, oy + 45, '+5V', 'GND', 'Entree DC-DC ' + tag, tol='10% X7R')
    sch.passive('R', '4.7', ox + 30, oy + 50, gdrv, g1, 'Resistance de grille commune ' + tag + ' (CLAMP directement sur la grille)')
    sch.passive('R', '100k', ox + 46, oy + 50, g1, src, 'Rappel grille a l ouverture ' + tag)
    # retour d'etat par optocoupleur
    sch.passive('R', '2.2k', ox + 5, oy + 55, g1, ledA, 'Courant LED retour d etat ' + tag)
    op = sch.ic('Isolator:TLP291', 'TLP291', ox + 5, oy + 75, 'Package_SO:SOIC-4_4.55x2.6mm_P1.27mm',
                role='Retour d etat de la grille ' + tag)
    hook(op, {'1': ledA, '2': src, '3': 'GND', '4': fb})
    sch.passive('R', '10k', ox + 30, oy + 75, '+3.3V', fb, 'Rappel haut retour ' + tag)


drive_block(190, 50, 'serie', 'SER_CMD', 'SER_VH', 'SER_SRC', 'SER_G', None, 'SER_GDRV', 'SER_LEDA', 'SER_ON_FB_N',
            '2. PILOTE ISOLE DE L INTERRUPTEUR SERIE')
drive_block(190, 175, 'derivation', 'SHT_CMD', 'SHT_VH', 'SHT_SRC', 'SHT_G', None, 'SHT_GDRV', 'SHT_LEDA', 'SHT_ON_FB_N',
            '3. PILOTE ISOLE DE LA DERIVATION')

# ---- 4. logique de commande (rapide a l'ouverture, retardee a la fermeture)
sch.text('4. LOGIQUE DE COMMANDE : ouverture rapide, fermeture retardee (interdit le chevauchement)', 305, 32, 1.5)
sch.text('Cible : serie ouvert avant fermeture de la derivation, derivation ouverte avant fermeture du serie.', 305, 38, 1.0)
gate_ic('74xGxx:74LVC1G14', '74LVC1G14', 330, 60, 'Blanking', None, 'TRX_BLK_N', 'Inverseur Blanking')
# serie : Blanking -> RC (rapide a la baisse) -> tampon
sch.passive('R', '1k', 305, 90, 'Blanking', 'SER_RC', 'Delai de fermeture serie', horizontal=True)
sd = sch.add('Device:D_Schottky', nxt('D'), 'BAT54', 305, 100, 'Diode_SMD:D_SOD-323', angle=90, role='Decharge rapide du delai serie')
hook(sd, {'1': 'Blanking', '2': 'SER_RC'})
sch.passive('C', '330pF', 320, 100, 'SER_RC', 'GND', 'Delai de fermeture serie (a regler au banc)')
gate_ic('74xGxx:74LVC1G17', '74LVC1G17', 345, 95, 'SER_RC', None, 'SER_CMD', 'Tampon commande serie')
# derivation : /Blanking -> RC -> tampon
sch.passive('R', '1k', 305, 125, 'TRX_BLK_N', 'SHT_RC', 'Delai de fermeture derivation', horizontal=True)
hd = sch.add('Device:D_Schottky', nxt('D'), 'BAT54', 305, 135, 'Diode_SMD:D_SOD-323', angle=90, role='Decharge rapide du delai derivation')
hook(hd, {'1': 'TRX_BLK_N', '2': 'SHT_RC'})
sch.passive('C', '330pF', 320, 135, 'SHT_RC', 'GND', 'Delai de fermeture derivation (a regler au banc)')
gate_ic('74xGxx:74LVC1G17', '74LVC1G17', 345, 130, 'SHT_RC', None, 'SHT_CMD', 'Tampon commande derivation')
sch.tp('SER_CMD', 365, 100)
sch.tp('SHT_CMD', 365, 135)

# ---- 5. controle d'etat vers CLEAR_N
sch.text('5. CONTROLE D ETAT -> TRX_CUT_OK (8e condition de CLEAR_N, U74)', 305, 160, 1.5)
sch.text('Defaut si le serie conduit alors que Blanking est bas, ou si la derivation conduit alors que Blanking est haut.', 305, 166, 1.0)
gate_ic('74xGxx:74LVC1G32', '74LVC1G32', 330, 190, 'SER_ON_FB_N', 'Blanking', 'TRX_OK_S', 'Controle serie (OU)')
gate_ic('74xGxx:74LVC1G32', '74LVC1G32', 330, 220, 'SHT_ON_FB_N', 'TRX_BLK_N', 'TRX_OK_H', 'Controle derivation (OU)')
gate_ic('74xGxx:74LVC1G08', '74LVC1G08', 370, 205, 'TRX_OK_S', 'TRX_OK_H', 'TRX_OK_RAW', 'Regroupement des deux controles (ET)')
sch.passive('R', '47k', 395, 190, 'TRX_OK_RAW', 'TRX_OK_RC', 'Filtre anti-glitch du controle', horizontal=True)
sch.passive('C', '4.7nF', 405, 205, 'TRX_OK_RC', 'GND', 'Filtre anti-glitch du controle (environ 200 us)')
gate_ic('74xGxx:74LVC1G17', '74LVC1G17', 390, 230, 'TRX_OK_RC', None, 'TRX_CUT_OK', 'Sortie TRX_CUT_OK vers U74', dec=(-20, 12))
sch.tp('TRX_CUT_OK', 415, 236)

# ---- 6. relais coaxial de secours (externe)
sch.text('6. COMMANDE DU RELAIS COAXIAL DE SECOURS (externe, lent, suit ARMED)', 305, 255, 1.5)
q = sch.add('Transistor_FET:DMN3404L', nxt('Q'), 'DMN3404L-7', 345, 275, 'Package_TO_SOT_SMD:SOT-23', role='Commande bobine relais coaxial externe')
hook(q, {'1': 'RLY_G', '2': 'GND', '3': 'RLY_RET'})
sch.passive('R', '100', 315, 275, 'ARMED', 'RLY_G', 'Resistance de grille relais', horizontal=True)
sch.passive('R', '10k', 328, 285, 'RLY_G', 'GND', 'Rappel bas relais')
jr = sch.add('Connector_Generic:Conn_01x02', nxt('J'), 'RELAIS_COIL', 385, 275,
             'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
             role='Bobine du relais coaxial externe : 1 = +12 V, 2 = retour commute')
hook(jr, {'1': '+12V', '2': 'RLY_RET'})
fd = sch.add('Device:D', nxt('D'), '1N4148WS', 385, 285, 'Diode_SMD:D_SOD-323', angle=90, role='Diode de roue libre de la bobine')
hook(fd, {'1': '+12V', '2': 'RLY_RET'})

sch.r.append(['embedded_fonts', 'no'])
sch.save()

# ---------------------------------------------------------------- racine : bloc de feuille (page 8)
rp = BASE / 'board_safety.kicad_sch'
root = rp.read_text(encoding='utf8')
assert FILE not in root
blk = f'''
	(sheet
		(at 175.26 162.56)
		(size 96.52 12.7)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(stroke
			(width 0.254)
			(type solid)
		)
		(fill
			(color 0 0 0 0)
		)
		(uuid "{SHEET}")
		(property "Sheetname" "TRANSDUCER CUT-OFF"
			(at 175.26 160.02 0)
			(show_name no)
			(do_not_autoplace no)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(property "Sheetfile" "{FILE}"
			(at 175.26 177.8 0)
			(show_name no)
			(do_not_autoplace no)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(instances
			(project "board_safety"
				(path "/{ROOT}"
					(page "8")
				)
			)
		)
	)'''
i = root.index('\n\t(sheet_instances')
rp.write_text(root[:i] + blk + root[i:], encoding='utf8')

# ---------------------------------------------------------------- U74 : 8e entree = TRX_CUT_OK
ip = BASE / 'interverrouillage.kicad_sch'
t = ip.read_text(encoding='utf8')
pat = '(global_label "+3.3V"'
assert t.count(pat) == 1
ip.write_text(t.replace(pat, '(global_label "TRX_CUT_OK"'), encoding='utf8')
print('OK', SHEET)

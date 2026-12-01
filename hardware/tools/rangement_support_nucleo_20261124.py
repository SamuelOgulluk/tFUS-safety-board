"""Feuille 7/8 (support_nucleo) : rangement de la moitie basse de la feuille, SANS changer aucune connexion ni aucun nom de reseau.

Ce qui est refait (tout ce qui est sous y = 128 mm) : blocs fonctionnels groupes, composants relies par des fils plutot que par des etiquettes, une seule etiquette par reseau a nommer.
  1. lectures ADC : 4 diviseurs de rails (R198-R205, C204-C207) + V_DET_HI (R206, C208) en une rangee de 5 colonnes identiques ;
  2. lecture des conditions de securite (R207-R211) : 5 resistances alignees sous les colonnes ci-dessus ;
  3. voyants de face avant : une ligne par voyant (entree -> inverseur U107 -> LED -> R -> +5V), portes inutilisees et alimentation de U107 + C209 a droite ;
  4. demande de marche (U104, R192, C201), sortie isolee (R194, U106, J25, TP35) ;
  5. prises des boutons du couvercle (J30, J31, J32) en colonne.
Tout le haut de la feuille (J14, J15, entree MRI, M8, jack) est laisse tel quel. Les autres feuilles ne sont pas touchees.
Usage (racine du projet, KiCad FERME) : python hardware/tools/rangement_support_nucleo_20261124.py <schema_entree> <schema_sortie>
"""
import copy
import importlib.util
import math
import sys

spec = importlib.util.spec_from_file_location('ke', 'hardware/tools/kicad_edit.py')
ke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ke)

src, dst = sys.argv[1], sys.argv[2]
r = ke.parse(open(src, encoding='utf8').read())
sch = ke.Sch(r, '', 'support_nucleo.kicad_sch')
num = ke.num
Y0 = 128.0           # tout ce qui est sous cette ordonnee est refait

# ------------------------------------------------------------------ outils
syms = ke.kids(r, 'symbol')
SYM = {}
for s in syms:
    SYM[(str(ke.prop(s, 'Reference')[2]), int(ke.get(s, 'unit')[1]))] = s


def sym(ref, unit=1):
    return SYM[(ref, unit)]


def place(s, x, y, rot=0):
    a = ke.get(s, 'at')
    dx, dy = x - float(a[1]), y - float(a[2])
    a[1], a[2], a[3] = num(x), num(y), str(rot)
    for p in ke.kids(s, 'property'):
        pa = ke.get(p, 'at')
        pa[1], pa[2] = num(float(pa[1]) + dx), num(float(pa[2]) + dy)


def settext(s, key, x, y, justify='left', angle=0):
    p = ke.prop(s, key)
    pa = ke.get(p, 'at')
    pa[1], pa[2], pa[3] = num(x), num(y), str(angle)
    ef = ke.get(p, 'effects')
    j = ke.get(ef, 'justify')
    if j is None:
        ef.append(['justify', justify])
    else:
        j[1:] = [justify]


def pin(s, n):
    return sch.pp(s, str(n))


def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        sch.wire(a, b)


def dot(p):
    sch.dot(p)


def label(name, p, a=0):
    sch.label(name, p, a)


def nc(s, n):
    sch.nc(s, str(n))


# --------------------------------------------------- symboles d'alimentation (clones des symboles du haut de la feuille)
PWR_SRC = {'GND': '#PWR7002', '+5V': '#PWR7001', '+3.3V': '#PWR7102'}
pwr_nodes = {k: sym(v) for k, v in PWR_SRC.items()}
pwr_counter = [7400]
new_syms = []


def power(kind, x, y, rot=0):
    s = copy.deepcopy(pwr_nodes[kind])
    for u in list(s):
        pass

    def renew(n):
        if isinstance(n, list):
            if n and n[0] == 'uuid':
                n[1] = ke.Q(ke.uid()[1])
            for c in n:
                renew(c)
    renew(s)
    pwr_counter[0] += 1
    ref = '#PWR%d' % pwr_counter[0]
    ke.prop(s, 'Reference')[2] = ke.Q(ref)
    inst = ke.get(s, 'instances')
    for pth in ke.kids(ke.get(inst, 'project'), 'path'):
        rf = ke.get(pth, 'reference')
        rf[1] = ke.Q(ref)
    place(s, x, y, rot)
    ve = ke.get(ke.prop(s, 'Value'), 'at')
    ve[1], ve[2], ve[3] = num(x), num(y + (3.81 if kind == 'GND' else -3.81)), '0'
    new_syms.append(s)
    return (x, y)


# ------------------------------------------------------------------ 0. nettoyage de la moitie basse
def ymin_of(n):
    if n[0] == 'wire':
        return min(float(p[2]) for p in ke.kids(ke.get(n, 'pts'), 'xy'))
    return float(ke.get(n, 'at')[2])


removed = {'wire': 0, 'junction': 0, 'global_label': 0, 'no_connect': 0}
for tg in list(removed):
    for n in list(ke.kids(r, tg)):
        if ymin_of(n) >= Y0:
            if tg == 'wire':
                ys = [float(p[2]) for p in ke.kids(ke.get(n, 'pts'), 'xy')]
                assert min(ys) >= Y0, 'fil a cheval sur la limite'
            r.remove(n)
            removed[tg] += 1
print('elements supprimes :', removed)
texts = {str(t[1]): t for t in ke.kids(r, 'text')}
print('textes :', list(texts))
for ref in ('#PWR7301', '#PWR7302', '#PWR7303', '#PWR7304', '#PWR7305'):
    r.remove(sym(ref))


def move_text(prefix, x, y):
    for k, t in texts.items():
        if k.startswith(prefix):
            a = ke.get(t, 'at')
            a[1], a[2] = num(x), num(y)
            return
    raise KeyError(prefix)


# ================================================================== 1. lectures ADC (5 colonnes)
COLS = [40.64, 71.12, 101.6, 132.08, 162.56]
move_text('RAIL MONITOR', 38.1, 135.89)
move_text('RF DETECTION', 149.86, 135.89)
RAILS = [('R198', 'R199', 'C204', '+12V', 'RAIL_12V_MON', 'label'),
         ('R200', 'R201', 'C205', '+6V5', 'RAIL_6V5_MON', 'label'),
         ('R202', 'R203', 'C206', '+5V', 'RAIL_5V_MON', 'power'),
         ('R204', 'R205', 'C207', '+3.3V', 'RAIL_3V3_MON', 'power')]
for x0, (rt, rb, cc, rail, mon, kind) in zip(COLS, RAILS):
    st, sb, sc = sym(rt), sym(rb), sym(cc)
    place(st, x0, 149.86)
    place(sb, x0, 160.02)
    place(sc, x0 + 7.62, 160.02)
    settext(st, 'Reference', x0 - 2.54, 148.59, 'right')
    settext(st, 'Value', x0 - 2.54, 151.13, 'right')
    settext(sb, 'Reference', x0 - 2.54, 158.75, 'right')
    settext(sb, 'Value', x0 - 2.54, 161.29, 'right')
    settext(sc, 'Reference', x0 + 10.16, 158.75, 'left')
    settext(sc, 'Value', x0 + 10.16, 161.29, 'left')
    top = pin(st, 1)
    q = (x0, 143.51)
    wire(top, q)
    if kind == 'label':
        label(rail, q, 0)
    else:
        power(rail, x0, 143.51)
    mid = (x0, 156.21)
    wire(pin(st, 2), mid)                       # R haut -> noeud
    wire(mid, (x0 + 7.62, 156.21))              # noeud -> C
    wire(mid, (x0 - 3.81, 156.21))
    label(mon, (x0 - 3.81, 156.21), 180)
    dot(mid)
    g = 166.37
    wire(pin(sb, 2), (x0, g))
    wire(pin(sc, 2), (x0 + 7.62, g))
    wire((x0, g), (x0 + 3.81, g), (x0 + 7.62, g))
    power('GND', x0 + 3.81, g)
    dot((x0 + 3.81, g))

# V_DET_HI : 5e colonne
x0 = COLS[4]
st, sc = sym('R206'), sym('C208')
place(st, x0, 149.86)
place(sc, x0 + 7.62, 160.02)
settext(st, 'Reference', x0 - 2.54, 148.59, 'right')
settext(st, 'Value', x0 - 2.54, 151.13, 'right')
settext(sc, 'Reference', x0 + 10.16, 158.75, 'left')
settext(sc, 'Value', x0 + 10.16, 161.29, 'left')
q = (x0, 143.51)
wire(pin(st, 1), q)
label('V_DET_HI', q, 0)
mid = (x0, 156.21)
wire(pin(st, 2), mid)
wire(mid, (x0 + 7.62, 156.21))
wire(mid, (x0 - 3.81, 156.21))
label('V_DET_HI_MON', (x0 - 3.81, 156.21), 180)
dot(mid)
power('GND', x0 + 7.62, 163.83)

# ================================================================== 2. conditions de securite -> GPIO
move_text('SAFETY CONDITIONS READBACK', 38.1, 180.34)
COND = [('R207', 'PWR5_OK'), ('R208', 'HW_SUPPLY_OK'), ('R209', 'TRX_CUT_OK'), ('R210', 'CLEAR_N'), ('R211', 'CONFIG_OK')]
for x0, (rr, nom) in zip(COLS, COND):
    s = sym(rr)
    place(s, x0, 195.58)
    settext(s, 'Reference', x0 - 2.54, 194.31, 'right')
    settext(s, 'Value', x0 - 2.54, 196.85, 'right')
    q1 = (x0, 189.23)
    wire(pin(s, 1), q1)
    label(nom, q1, 0)
    q2 = (x0, 201.93)
    wire(pin(s, 2), q2)
    label(nom + '_MON', q2, 0)

# ================================================================== 3. voyants de face avant
move_text('FRONT PANEL INDICATORS', 27.94, 208.28)
move_text('FRONT PANEL LEDS', 27.94, 205.74)
ROWS = [223.52, 236.22, 248.92, 261.62]
# (unite de U107, entree, sortie, LED, R, reseau d'entree, reseau de sortie, reseau anode)
IND = [(1, 'CLEAR_N', 'LED_OK_N', 'D14', 'R212', 'LED_OK_A'),
       (2, 'LED_OK_N', 'LED_FAULT_N', 'D15', 'R213', 'LED_FAULT_A'),
       (3, 'Blanking', 'LED_ARMED_N', 'D16', 'R214', 'LED_ARMED_A'),
       (4, 'RF_PRESENT', 'LED_RF_N', 'D17', 'R215', 'LED_RF_A')]
XU = 60.96
XLED = 106.68
XR = 134.62
for yr, (u, ent, sor, led, rr, ano) in zip(ROWS, IND):
    su = sym('U107', u)
    place(su, XU, yr)
    pin_in = {1: 1, 2: 3, 3: 5, 4: 9}[u]
    pin_out = {1: 2, 2: 4, 3: 6, 4: 8}[u]
    pi, po = pin(su, pin_in), pin(su, pin_out)
    settext(su, 'Reference', XU - 1.27, yr + 4.45, 'left')
    settext(su, 'Value', XU - 1.27, yr + 6.99, 'left')
    # entree
    q = (pi[0] - 3.81, pi[1])
    wire(pi, q)
    label(ent, q, 180)
    # LED (cathode a gauche)
    sl = sym(led)
    place(sl, XLED, yr)
    settext(sl, 'Reference', XLED - 1.27, yr + 3.81, 'left')
    settext(sl, 'Value', XLED - 1.27, yr + 6.35, 'left')
    kpin, apin = pin(sl, 1), pin(sl, 2)
    assert kpin[0] < apin[0], 'LED a l envers'
    wire(po, kpin)
    xs = po[0] + 5.08
    wire((xs, yr), (xs, yr - 2.54))
    label(sor, (xs, yr - 2.54), 0)
    dot((xs, yr))
    # R horizontale vers +5V
    sr = sym(rr)
    place(sr, XR, yr, 270)   # broche 1 (+5V) a droite, broche 2 (anode) a gauche : memes broches qu'avant
    settext(sr, 'Reference', XR - 1.27, yr + 3.81, 'left', 90)
    settext(sr, 'Value', XR - 1.27, yr + 6.35, 'left', 90)
    r2, r1 = pin(sr, 1), pin(sr, 2)    # r1 = cote gauche (broche 2), r2 = cote droit (broche 1)
    assert r1[0] < r2[0]
    wire(apin, r1)
    xa = apin[0] + 5.08
    wire((xa, yr), (xa, yr - 2.54))
    label(ano, (xa, yr - 2.54), 0)
    dot((xa, yr))
    xp = r2[0] + 2.54
    wire(r2, (xp, yr), (xp, yr - 2.54))
    power('+5V', xp, yr - 2.54)

# portes inutilisees (E et F) et alimentation de U107 + C209
XE = 187.96
for yr, u, pi_n, po_n in ((223.52, 5, 11, 10), (236.22, 6, 13, 12)):
    su = sym('U107', u)
    place(su, XE, yr)
    settext(su, 'Reference', XE - 1.27, yr + 4.45, 'left')
    settext(su, 'Value', XE - 1.27, yr + 6.99, 'left')
    pi, po = pin(su, pi_n), pin(su, po_n)
    q = (pi[0] - 3.81, pi[1])
    wire(pi, q, (q[0], q[1] + 2.54))
    power('GND', q[0], q[1] + 2.54)
    nc(su, po_n)
sg = sym('U107', 7)
place(sg, 218.44, 246.38)
settext(sg, 'Reference', 227.33, 245.11, 'left')
settext(sg, 'Value', 227.33, 247.65, 'left')
p14, p7 = pin(sg, 14), pin(sg, 7)
print('U107 G : broche 14', p14, ', broche 7', p7)

# U107 : alimentation (unite G) et C209
Q14 = (p14[0], p14[1] - 2.54)
wire(p14, Q14)
power('+5V', Q14[0], Q14[1])
sc9 = sym('C209')
XC = 233.68
place(sc9, XC, Q14[1] + 3.81)
settext(sc9, 'Reference', XC + 2.54, Q14[1] + 2.54, 'left')
settext(sc9, 'Value', XC + 2.54, Q14[1] + 5.08, 'left')
wire(Q14, (XC, Q14[1]))
dot(Q14)
power('GND', *pin(sc9, 2))
power('GND', *p7)

# ================================================================== 4. demande de marche et sortie isolee
move_text('REQUEST AND SAFETY CONDITIONS', 228.6, 135.89)
move_text('ISOLATED OUTPUT', 330.2, 135.89)
su = sym('U104')
place(su, 297.18, 160.02)
settext(su, 'Reference', 303.53, 168.91, 'left')
settext(su, 'Value', 303.53, 171.45, 'left')
P = {n: pin(su, n) for n in range(1, 7)}
print('U104 broches :', P)
for n, nom in ((3, 'PWR5_OK'), (6, 'WD_OK')):
    q = (P[n][0] - 5.08, P[n][1])
    wire(P[n], q)
    label(nom, q, 180)
N = (P[1][0] - 20.32, P[1][1])
wire(P[1], N)
wire(N, (N[0] - 3.81, N[1]))
label('PA_PWR_REQ', (N[0] - 3.81, N[1]), 180)
s192 = sym('R192')
place(s192, N[0], N[1] + 5.08 + 3.81)
settext(s192, 'Reference', N[0] + 2.54, N[1] + 8.89, 'left')
settext(s192, 'Value', N[0] + 2.54, N[1] + 11.43, 'left')
wire(N, (N[0], N[1] + 5.08))
dot(N)
power('GND', *pin(s192, 2))
power('GND', *P[2])
P5 = (P[5][0], P[5][1] - 5.08)
wire(P[5], P5)
power('+3.3V', *P5)
s201 = sym('C201')
place(s201, P5[0] + 7.62, P5[1] + 3.81)
settext(s201, 'Reference', P5[0] + 10.16, P5[1] + 2.54, 'left')
settext(s201, 'Value', P5[0] + 10.16, P5[1] + 5.08, 'left')
wire(P5, (P5[0] + 7.62, P5[1]))
dot(P5)
power('GND', *pin(s201, 2))
# sortie : TP35 et R194 puis le relais statique
s194 = sym('R194')
x194 = P[4][0] + 17.78
place(s194, x194, P[4][1], 90)
settext(s194, 'Reference', x194 - 1.27, P[4][1] + 3.81, 'left', 90)
settext(s194, 'Value', x194 - 1.27, P[4][1] + 6.35, 'left', 90)
a1, a2 = pin(s194, 1), pin(s194, 2)
wire(P[4], a1)
stp = sym('TP35')
xtp = P[4][0] + 6.35
place(stp, xtp, P[4][1] - 6.35)
settext(stp, 'Reference', xtp + 2.54, P[4][1] - 7.62, 'left')
settext(stp, 'Value', xtp + 2.54, P[4][1] - 10.16, 'left')
tpp = pin(stp, 1)
print('TP35 broche', tpp, ' fil', (xtp, P[4][1]))
wire(tpp, (xtp, P[4][1]))
dot((xtp, P[4][1]))
s106 = sym('U106')
place(s106, a2[0] + 22.86, P[4][1] + 2.54)
settext(s106, 'Reference', a2[0] + 22.86 - 7.62, P[4][1] - 6.35, 'left')
settext(s106, 'Value', a2[0] + 22.86 - 7.62, P[4][1] - 8.89, 'left')
Q = {n: pin(s106, n) for n in range(1, 5)}
print('U106 broches :', Q)
wire(a2, (a2[0] + 5.08, a2[1]), (a2[0] + 5.08, Q[1][1]), Q[1])
q2 = (Q[2][0] - 3.81, Q[2][1])
wire(Q[2], q2, (q2[0], q2[1] + 2.54))
power('GND', q2[0], q2[1] + 2.54)
s25 = sym('J25')
place(s25, Q[4][0] + 25.4, Q[4][1])
settext(s25, 'Reference', Q[4][0] + 25.4 - 2.54, Q[4][1] - 6.35, 'left')
settext(s25, 'Value', Q[4][0] + 25.4 - 2.54, Q[4][1] - 8.89, 'left')
J1, J2 = pin(s25, 1), pin(s25, 2)
print('J25 broches', J1, J2)
wire(Q[4], J1)
wire(Q[3], (Q[3][0] + 5.08, Q[3][1]), (Q[3][0] + 5.08, J2[1] + 5.08), (J2[0], J2[1] + 5.08), J2) if J2[1] < Q[3][1] else wire(Q[3], (J2[0], Q[3][1]), J2)

# ================================================================== 5. prises des boutons du couvercle
move_text('', 0, 0) if False else None
XJ = 327.66
for yj, ref, (n1, k1), (n2, k2) in ((203.2, 'J30', ('STOP_N', 'L'), ('GND', 'P')),
                                    (220.98, 'J31', ('+3.3V', 'P'), ('ARM_SW', 'L')),
                                    (238.76, 'J32', ('+12V_JACK', 'L'), ('+12V_IN', 'L'))):
    sj = sym(ref)
    place(sj, XJ, yj)
    settext(sj, 'Reference', XJ - 2.54, yj - 5.08, 'left')
    settext(sj, 'Value', XJ - 2.54, yj - 7.62, 'left')
    for n, (nom, k) in ((1, (n1, k1)), (2, (n2, k2))):
        pp = pin(sj, n)
        q = (pp[0] - 5.08, pp[1])
        wire(pp, q)
        if k == 'L':
            label(nom, q, 180)
        else:
            if nom == 'GND':
                wire(q, (q[0], q[1] + 2.54)); power('GND', q[0], q[1] + 2.54)
            else:
                wire(q, (q[0], q[1] - 2.54)); power(nom, q[0], q[1] - 2.54)
# trous de fixation Nucleo : en bas a gauche
for i, h in enumerate(('H1', 'H2', 'H3')):
    place(sym(h), 30.48 + 20.32 * i, 276.86)

for s in new_syms:
    r.append(s)
open(dst, 'w', encoding='utf8').write(ke.w.out(r) + chr(10))
print('ok ->', dst)

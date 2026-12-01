"""Refonte de la mise en page de la feuille COUPURE TRANSDUCTEUR (meme circuit, memes reperes, memes nets).

Ne modifie QUE hardware/board_safety/coupure_transducteur.kicad_sch. Reprend valeurs, empreintes et proprietes de la
version precedente (archives/avant_refonte_coupure_20261104/) et la redessine dans le style des autres feuilles :
zones fonctionnelles groupees, fils directs, symboles d'alimentation poses sur les broches, quelques etiquettes
seulement pour les signaux qui traversent la feuille ou une zone.

Usage (depuis la racine du projet) : "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/tools/refonte_coupure_transducteur_20261104.py
"""
import sys, math, uuid
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
import kicad_edit as ke
from kicad_edit import w, kids, get, Q, parse, uid, prop

BASE = Path('hardware/board_safety')
OLD = Path('archives/avant_refonte_coupure_20261104/coupure_transducteur.kicad_sch')
FILE = 'coupure_transducteur.kicad_sch'
ROOT = '2472ee6c-2b58-45e1-8d90-f820df896460'


def fmt(v):
    s = ('%.4f' % float(v)).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def gp(x, y):
    return (round(x, 4), round(y, 4))


# ------------------------------------------------------------------ donnees de l'ancienne feuille
root_tree = parse((BASE / 'board_safety.kicad_sch').read_text(encoding='utf8'))
SHEET = next(str(get(s, 'uuid')[1]) for s in kids(root_tree, 'sheet')
             if any(p[1] == 'Sheetfile' and p[2] == FILE for p in kids(s, 'property')))
PATH = f'/{ROOT}/{SHEET}'

old = parse(OLD.read_text(encoding='utf8'))
OLDLIBS = {str(s[1]): s for s in kids(get(old, 'lib_symbols'), 'symbol')}
OLDSYM = {}
for s in kids(old, 'symbol'):
    if not get(s, 'lib_id'):
        continue
    ref = str(prop(s, 'Reference')[2])
    OLDSYM[ref] = dict(lib=str(get(s, 'lib_id')[1]),
                       props={str(p[1]): str(p[2]) for p in kids(s, 'property')})


def libsym(libid):
    if libid in OLDLIBS:
        return OLDLIBS[libid]
    return ke.loadlib(libid)


def lib_pins(lib, unit=1):
    out = {}
    for sub in kids(lib, 'symbol'):
        if int(str(sub[1]).split('_')[-2]) in (0, unit):
            for p in kids(sub, 'pin'):
                a = get(p, 'at')
                out[str(get(p, 'number')[1])] = (float(a[1]), float(a[2]), int(float(a[3])), str(get(p, 'name')[1]))
    return out


def xform(lx, ly, angle, mirror):
    x, y = lx, -ly
    if mirror == 'y':
        x = -x
    elif mirror == 'x':
        y = -y
    t = math.radians(angle)
    return (x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t))


FIELDS = {
    'Q2': (0, 9.0, 0, 11.5, 'right'), 'Q5': (0, 9.0, 0, 11.5, 'right'),
    'Q3': (0, 9.0, 0, 11.5, 'left'), 'Q4': (0, 9.0, 0, 11.5, 'left'),
    'J21': (0, -9.5, 0, -7.0, None), 'J22': (0, -9.5, 0, -7.0, None),
    'U86': (10.16, 15.24, 10.16, 17.78, 'left'), 'U89': (10.16, 15.24, 10.16, 17.78, 'left'),
    'R176': (-2.54, -1.27, -2.54, 1.27, 'right'), 'R180': (-2.54, -1.27, -2.54, 1.27, 'right'),
    'D4': (6.0, -1.27, 6.0, 1.27, 'left'),
    'TP31': (2.54, 3.5, 2.54, 6.0, 'left'), 'TP32': (2.54, 3.5, 2.54, 6.0, 'left'), 'TP33': (2.54, 3.5, 2.54, 6.0, 'left'),
}


class Sheet:
    def __init__(self):
        self.r = ['kicad_sch', ['version', '20260306'], ['generator', Q('eeschema')], ['generator_version', Q('10.0')],
                  uid(), ['paper', Q('A3')], ['lib_symbols']]
        self.libs = get(self.r, 'lib_symbols')
        self.libnames = set()
        self.pins = {}        # (x,y) -> nombre d'elements (broches, etiquettes)
        self.wires = []       # segments
        self.groups = []
        self.cur = None
        self.syms = {}
        self.pwr_n = 80000

    # -- utilitaires
    def _reg(self, item):
        self.r.append(item)
        if self.cur is not None:
            self.cur.append(str(get(item, 'uuid')[1]))

    def _lib(self, libid):
        if libid not in self.libnames:
            self.libs.append(libsym(libid))
            self.libnames.add(libid)
        return next(s for s in kids(self.libs, 'symbol') if s[1] == libid)

    def zone(self, name):
        self.cur = []
        self.zname = name

    def end_zone(self):
        g = ['group', Q(self.zname), uid(), ['members'] + [Q(u) for u in self.cur]]
        self.groups.append(g)
        self.cur = None

    def text(self, t, x, y, size='1.27'):
        self._reg(['text', Q(t), ['exclude_from_sim', 'no'], ['at', fmt(x), fmt(y), '0'],
                   ['effects', ['font', ['size', size, size]], ['justify', 'left']], uid()])

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            a, b = gp(*a), gp(*b)
            if abs(a[0] - b[0]) < 1e-3 and abs(a[1] - b[1]) < 1e-3:
                continue
            self.wires.append((a, b))
            self._reg(['wire', ['pts', ['xy', fmt(a[0]), fmt(a[1])], ['xy', fmt(b[0]), fmt(b[1])]],
                       ['stroke', ['width', '0'], ['type', 'default']], uid()])

    def label(self, name, pt, angle=0):
        pt = gp(*pt)
        self.pins[pt] = self.pins.get(pt, 0) + 1
        self._reg(['global_label', Q(name), ['shape', 'bidirectional'], ['at', fmt(pt[0]), fmt(pt[1]), str(angle)],
                   ['effects', ['font', ['size', '1', '1']], ['justify', 'right' if angle == 180 else 'left']], uid(),
                   ['property', Q('Intersheetrefs'), Q('${INTERSHEET_REFS}'), ['at', fmt(pt[0]), fmt(pt[1]), '0'],
                    ['hide', 'yes'], ['show_name', 'no'], ['do_not_autoplace', 'no'],
                    ['effects', ['font', ['size', '1.27', '1.27']]]]])

    # -- symboles
    def _make(self, libid, ref, value, center, angle, mirror, extra, power=False):
        lib = self._lib(libid)
        pins = lib_pins(lib, 1)
        s = ['symbol', ['lib_id', Q(libid)], ['at', fmt(center[0]), fmt(center[1]), str(angle)]]
        if mirror:
            s.append(['mirror', mirror])
        s += [['unit', '1'], ['body_style', '1'], ['exclude_from_sim', 'no'], ['in_bom', 'no' if power else 'yes'],
              ['on_board', 'no' if power else 'yes'], ['in_pos_files', 'no' if power else 'yes'], ['dnp', 'no'], uid()]
        # champs
        cx, cy = center
        rel = [xform(p[0], p[1], angle, mirror) for p in pins.values()]
        xs = [r[0] for r in rel] + [0]
        ys = [r[1] for r in rel] + [0]
        two = len(pins) == 2
        ov = FIELDS.get(ref)
        if ov:
            ref_at, val_at, justify = (cx + ov[0], cy + ov[1]), (cx + ov[2], cy + ov[3]), ov[4]
        elif power:
            vp = next(p for p in kids(lib, 'property') if p[1] == 'Value')
            vx, vy = xform(float(get(vp, 'at')[1]), float(get(vp, 'at')[2]), angle, mirror)
            ref_at, val_at, justify = (cx, cy), (cx + vx, cy + vy), None
        elif two and abs(xs[0] - xs[1]) < 1e-6 and len(set(xs)) == 2:
            ref_at, val_at, justify = (cx + 2.54, cy - 1.27), (cx + 2.54, cy + 1.27), 'left'
        elif two and len(set(round(y, 3) for y in ys)) <= 2 and max(ys) - min(ys) < 1e-6:
            ref_at, val_at, justify = (cx, cy - 2.54), (cx, cy + 2.54), None
        elif two:
            ref_at, val_at, justify = (cx + 2.54, cy - 1.27), (cx + 2.54, cy + 1.27), 'left'
        elif len(pins) == 5:
            ref_at, val_at, justify = (cx + 7.62, cy + 6.35), (cx + 7.62, cy + 8.89), 'left'
        else:
            ref_at, val_at, justify = (cx, cy + min(ys) - 3.81), (cx, cy + max(ys) + 3.81), None
        fa = str(angle if angle in (90, 270) else 0)

        def fld(k, v, at, hide=False, just=None, size='1'):
            eff = ['effects', ['font', ['size', size, size]]]
            if just:
                eff.append(['justify', just])
            p = ['property', Q(k), Q(v), ['at', fmt(at[0]), fmt(at[1]), fa], ['show_name', 'no'],
                 ['do_not_autoplace', 'no']]
            if hide:
                p.append(['hide', 'yes'])
            p.append(eff)
            return p
        s.append(fld('Reference', ref, ref_at, hide=power, just=justify))
        s.append(fld('Value', value, val_at, just=justify))
        base = {k: v for k, v in extra.items()}
        fp = base.pop('Footprint', '')
        s.append(fld('Footprint', fp, (cx, cy), hide=True))
        s.append(fld('Datasheet', base.pop('Datasheet', ''), (cx, cy), hide=True))
        s.append(fld('Description', base.pop('Description', ''), (cx, cy), hide=True))
        for k in ('Reference', 'Value'):
            base.pop(k, None)
        for k, v in base.items():
            s.append(fld(k, v, (cx, cy), hide=True))
        for num in pins:
            s.append(['pin', Q(num), uid()])
        s.append(['instances', ['project', Q('board_safety'),
                                ['path', Q(PATH), ['reference', Q(ref)], ['unit', '1']]]])
        self._reg(s)
        pos = {}
        for num, p in pins.items():
            o = xform(p[0], p[1], angle, mirror)
            pt = gp(cx + o[0], cy + o[1])
            pos[num] = pt
            self.pins[pt] = self.pins.get(pt, 0) + 1
        return pos

    def part(self, ref, anchor, angle=0, mirror=None):
        """Place une piece de l'ancienne feuille en calant la broche anchor=(num, (x, y))."""
        o = OLDSYM[ref]
        lib = self._lib(o['lib'])
        pins = lib_pins(lib, 1)
        num, (ax, ay) = anchor
        off = xform(pins[str(num)][0], pins[str(num)][1], angle, mirror)
        center = gp(ax - off[0], ay - off[1])
        extra = {k: v for k, v in o['props'].items() if k not in ('Reference', 'Value')}
        pos = self._make(o['lib'], ref, o['props']['Value'], center, angle, mirror, extra)
        self.syms[ref] = pos
        return pos

    def pwr(self, kind, pt, angle=0, value=None):
        """Symbole d'alimentation dont la broche est posee en pt. kind : GND, +5V, +3.3V, +12V, GNDREF, +15V."""
        self.pwr_n += 1
        pt = gp(*pt)
        self._make('power:' + kind, '#PWR%d' % self.pwr_n, value or kind, pt, angle, None,
                   {'Footprint': '', 'Datasheet': ''}, power=True)

    def junctions(self):
        pts = {}
        for a, b in self.wires:
            for p in (a, b):
                pts[p] = pts.get(p, 0) + 1
        allp = set(pts) | set(self.pins)
        for p in sorted(allp):
            ends = pts.get(p, 0) + self.pins.get(p, 0)
            interior = 0
            for a, b in self.wires:
                if p in (a, b):
                    continue
                if a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1]):
                    interior += 1
                if a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]):
                    interior += 1
            if ends >= 3 or (interior and ends >= 1):
                self.r.append(['junction', ['at', fmt(p[0]), fmt(p[1])], ['diameter', '0'], ['color', '0', '0', '0', '0'], uid()])

    def save(self):
        self.junctions()
        for g in self.groups:
            self.r.append(g)
        self.r.append(['embedded_fonts', 'no'])
        (BASE / FILE).write_text(w.out(self.r) + '\n', encoding='utf8')


S = Sheet()
# symbole DC-DC isole : repris tel quel de la feuille precedente
YA, YB = 55.88, 132.08           # rangees : chaine serie / chaine derivation
XIN = 152.4                      # entree IN+ des pilotes

S.text('TRANSDUCER CUT-OFF - BLANKING OPENS THE RF PATH TO THE TRANSDUCER', 15.24, 15.24)
S.text('Series switch Q2/Q3 opens first, damped shunt Q4/Q5 closes after. Open by default. Gate drivers isolated.', 15.24, 20.32, '1')

# ================================================================== zone 1 : delais de commande
S.zone('COMMAND TIMING')
S.text('COMMAND TIMING FROM BLANKING - fast open, delayed close (no overlap)', 15.24, 27.94)
# ---- chaine serie
S.label('Blanking', (20.32, YA), 180)
S.wire((20.32, YA), (27.94, YA), (35.56, YA))
r183 = S.part('R183', (1, (35.56, YA)), angle=90)
d5 = S.part('D5', (1, (35.56, YA - 12.7)), angle=0)
S.wire(d5['1'], (35.56, YA))
S.wire(d5['2'], (43.18, YA))
S.wire((43.18, YA), (53.34, YA), (63.5, YA))
c182 = S.part('C182', (1, (53.34, YA)))
S.pwr('GND', c182['2'])
u93 = S.part('U93', (2, (63.5, YA)))
S.pwr('+3.3V', u93['5']); S.pwr('GND', u93['3'])
c183 = S.part('C183', (1, (u93['5'][0] + 12.7, YA - 15.24)))
S.pwr('+3.3V', c183['1']); S.pwr('GND', c183['2'])
XTP = 121.92
S.wire(u93['4'], (XTP, YA), (XIN, YA))
tp31 = S.part('TP31', (1, (XTP, YA)), angle=180)

# ---- chaine derivation : inverseur puis RC puis tampon
S.wire((27.94, YA), (27.94, YB), (38.1, YB))
u92 = S.part('U92', (2, (38.1, YB)))
S.pwr('+3.3V', u92['5']); S.pwr('GND', u92['3'])
c181 = S.part('C181', (1, (u92['5'][0] + 12.7, YB - 15.24)))
S.pwr('+3.3V', c181['1']); S.pwr('GND', c181['2'])
nb = (u92['4'][0] + 5.08, YB)
S.wire(u92['4'], nb, (nb[0] + 5.08, YB))
S.wire(nb, (nb[0], YB + 7.62))
S.label('TRX_BLK_N', (nb[0], YB + 7.62), 0)
r184 = S.part('R184', (1, (nb[0] + 5.08, YB)), angle=90)
d6 = S.part('D6', (1, (nb[0] + 5.08, YB - 12.7)), angle=0)
S.wire(d6['1'], (nb[0] + 5.08, YB))
h1 = (r184['2'][0], YB)
S.wire(d6['2'], h1)
S.wire(h1, (h1[0] + 10.16, YB), (h1[0] + 20.32, YB))
c184 = S.part('C184', (1, (h1[0] + 10.16, YB)))
S.pwr('GND', c184['2'])
u94 = S.part('U94', (2, (h1[0] + 20.32, YB)))
S.pwr('+3.3V', u94['5']); S.pwr('GND', u94['3'])
c185 = S.part('C185', (1, (u94['5'][0] + 12.7, YB - 15.24)))
S.pwr('+3.3V', c185['1']); S.pwr('GND', c185['2'])
S.wire(u94['4'], (XTP, YB), (XIN, YB))
tp32 = S.part('TP32', (1, (XTP, YB)), angle=180)
S.end_zone()


# ================================================================== zones 2 et 3 : pilotes isoles
def drive(y, tag, refs, vh, src, gnet, fbnet, title, ty):
    S.zone(title)
    S.text(title, 135.0, ty)
    drv = S.part(refs['drv'], (2, (XIN, y)))                 # IN+
    S.pwr('+3.3V', drv['1'])
    S.pwr('GND', drv['4'])
    S.pwr('GND', drv['3'], angle=270)                        # IN-
    c = S.part(refs['cvdd'], (1, (drv['1'][0] - 12.7, drv['1'][1] - 10.16)))
    S.pwr('+3.3V', c['1']); S.pwr('GND', c['2'])
    # cote isole : VH et GNDISO par un court fil pour ne pas empiler les valeurs
    vh_top = (drv['5'][0], drv['5'][1] - 7.62)
    S.wire(drv['5'], vh_top)
    S.pwr('+15V', vh_top, value=vh)
    src_bot = (drv['8'][0], drv['8'][1] + 7.62)
    S.wire(drv['8'], src_bot)
    S.pwr('GNDREF', src_bot, value=src)
    # sortie : GOUT -> R grille -> noeud de grille
    gout, clamp = drv['6'], drv['7']
    rg = S.part(refs['rg'], (1, (gout[0] + 2.54, gout[1])), angle=90)
    S.wire(gout, rg['1'])
    gx = rg['2'][0] + 2.54
    S.wire(rg['2'], (gx, gout[1]))
    S.wire(clamp, (gx, clamp[1]))
    S.wire((gx, gout[1]), (gx, gout[1] + 10.16))
    S.wire((gx, gout[1]), (gx + 5.08, gout[1]))
    S.label(gnet, (gx + 5.08, gout[1]), 0)
    rpd = S.part(refs['rpd'], (1, (gx, gout[1] + 10.16)))
    S.pwr('GNDREF', rpd['2'], value=src)
    rl = S.part(refs['rled'], (1, (gx + 5.08, gout[1] + 10.16)), angle=90)
    S.wire((gx, gout[1] + 10.16), rl['1'])
    op = S.part(refs['opto'], (1, (rl['2'][0] + 5.08, gout[1] + 10.16)))
    S.wire(rl['2'], op['1'])
    S.pwr('GNDREF', op['2'], angle=270, value=src)
    S.pwr('GND', op['3'], angle=90)
    fx = op['4'][0] + 5.08
    S.wire(op['4'], (fx, op['4'][1]), (fx + 5.08, op['4'][1]))
    rup = S.part(refs['rup'], (2, (fx, op['4'][1])))
    S.pwr('+3.3V', rup['1'])
    S.label(fbnet, (fx + 5.08, op['4'][1]), 0)
    # alimentation isolee, hors du trajet des signaux (reliee par symboles d'alimentation)
    dc = S.part(refs['dc'], (1, (gx + 30.48, y - 22.86)))
    S.pwr('+5V', dc['1'], angle=90); S.pwr('GND', dc['2'], angle=270)
    S.pwr('+15V', dc['7'], angle=270, value=vh); S.pwr('GNDREF', dc['5'], angle=90, value=src)
    cin = S.part(refs['cin'], (1, (dc['1'][0] - 15.24, dc['1'][1] - 2.54)))
    S.pwr('+5V', cin['1']); S.pwr('GND', cin['2'])
    cb1 = S.part(refs['cb1'], (1, (dc['7'][0] + 22.86, dc['7'][1] - 2.54)))
    S.pwr('+15V', cb1['1'], value=vh); S.pwr('GNDREF', cb1['2'], value=src)
    cb2 = S.part(refs['cb2'], (1, (dc['7'][0] + 33.02, dc['7'][1] - 2.54)))
    S.pwr('+15V', cb2['1'], value=vh); S.pwr('GNDREF', cb2['2'], value=src)
    S.end_zone()


drive(YA, 'serie', dict(drv='U86', cvdd='C173', rg='R175', rpd='R176', rled='R177', opto='U88', rup='R178', dc='U87',
                        cin='C176', cb1='C174', cb2='C175'),
      'SER_VH', 'SER_SRC', 'SER_G', 'SER_ON_FB_N', 'ISOLATED GATE DRIVE - SERIES SWITCH', 27.94)
drive(YB, 'derivation', dict(drv='U89', cvdd='C177', rg='R179', rpd='R180', rled='R181', opto='U91', rup='R182', dc='U90',
                             cin='C180', cb1='C178', cb2='C179'),
      'SHT_VH', 'SHT_SRC', 'SHT_G', 'SHT_ON_FB_N', 'ISOLATED GATE DRIVE - DAMPED SHUNT', 90.17)

# ================================================================== zone 4 : chemin RF
S.zone('RF PATH')
S.text('RF PATH - SERIES SWITCH (TOP) AND DAMPED SHUNT (BOTTOM)', 285.0, 38.1)
YR = 66.04
j21 = S.part('J21', (1, (297.18, YR)), mirror='y')
S.pwr('GND', j21['2'])
q2 = S.part('Q2', (2, (309.88, YR)), mirror='y')               # drain a gauche
q3 = S.part('Q3', (1, (322.58, 71.12)))                       # grille a gauche
S.wire(j21['1'], q2['2'])
gm = ((q2['1'][0] + q3['1'][0]) / 2, 71.12)
S.wire(q2['1'], gm, q3['1'])
S.wire(gm, (gm[0], 58.42), (gm[0] + 2.54, 58.42))
S.label('SER_G', (gm[0] + 2.54, 58.42), 0)
sm = (gm[0], q2['3'][1])
S.wire(q2['3'], sm, q3['3'])
S.pwr('GNDREF', sm, value='SER_SRC')
n1 = (342.9, YR)
n2 = (353.06, YR)
S.wire(q3['2'], n1, n2)
j22 = S.part('J22', (1, (363.22, YR)))
S.wire(n2, j22['1'])
S.pwr('GND', j22['2'])
d4 = S.part('D4', (1, (353.06, YR + 5.08)), angle=270)
S.wire(n2, d4['1'])
S.pwr('GND', d4['2'])
# derivation amortie
YD = 104.14
S.wire(n1, (n1[0], YD), (337.82, YD))
r174 = S.part('R174', (1, (337.82, YD)), angle=270)
q4 = S.part('Q4', (2, (325.12, YD)))
S.wire(r174['2'], q4['2'])
q5 = S.part('Q5', (1, (312.42, 109.22)), mirror='y')
gm2 = ((q5['1'][0] + q4['1'][0]) / 2, 109.22)
S.wire(q5['1'], gm2, q4['1'])
S.wire(gm2, (gm2[0], 96.52), (gm2[0] + 2.54, 96.52))
S.label('SHT_G', (gm2[0] + 2.54, 96.52), 0)
sm2 = (gm2[0], q5['3'][1])
S.wire(q5['3'], sm2, q4['3'])
S.pwr('GNDREF', sm2, value='SHT_SRC')
S.pwr('GND', q5['2'], angle=180)
S.end_zone()

# ================================================================== zone 5 : controle d'etat
S.zone('STATE CHECK')
S.text('STATE CHECK -> TRX_CUT_OK (8th condition of CLEAR_N, U74)', 15.24, 177.8)
YF1, YF2 = 198.12, 238.76
S.label('SER_ON_FB_N', (30.48, YF1), 180)
S.label('Blanking', (30.48, YF1 + 5.08), 180)
u95 = S.part('U95', (1, (63.5, YF1)))
S.wire((30.48, YF1), u95['1'])
S.wire((30.48, YF1 + 5.08), u95['2'])
S.label('SHT_ON_FB_N', (30.48, YF2), 180)
S.label('TRX_BLK_N', (30.48, YF2 + 5.08), 180)
u96 = S.part('U96', (1, (63.5, YF2)))
S.wire((30.48, YF2), u96['1'])
S.wire((30.48, YF2 + 5.08), u96['2'])
for u, ref in ((u95, 'C186'), (u96, 'C187')):
    S.pwr('+3.3V', u['5']); S.pwr('GND', u['3'])
    cc = S.part(ref, (1, (u['5'][0] + 12.7, u['5'][1] - 5.08)))
    S.pwr('+3.3V', cc['1']); S.pwr('GND', cc['2'])
ym = (u95['4'][1] + u96['4'][1]) / 2
u97 = S.part('U97', (1, (111.76, ym - 2.54)))
xa = u95['4'][0] + 10.16
S.wire(u95['4'], (xa, u95['4'][1]), (xa, u97['1'][1]), u97['1'])
xb = u96['4'][0] + 10.16
S.wire(u96['4'], (xb, u96['4'][1]), (xb, u97['2'][1]), u97['2'])
S.pwr('+3.3V', u97['5']); S.pwr('GND', u97['3'])
cc = S.part('C188', (1, (u97['5'][0] + 12.7, u97['5'][1] - 5.08)))
S.pwr('+3.3V', cc['1']); S.pwr('GND', cc['2'])
r185 = S.part('R185', (1, (u97['4'][0] + 5.08, u97['4'][1])), angle=90)
S.wire(u97['4'], r185['1'])
nrc = (r185['2'][0] + 5.08, u97['4'][1])
S.wire(r185['2'], nrc, (nrc[0] + 5.08, nrc[1]))
c189 = S.part('C189', (1, nrc))
S.pwr('GND', c189['2'])
u98 = S.part('U98', (2, (nrc[0] + 5.08, nrc[1])))
S.pwr('+3.3V', u98['5']); S.pwr('GND', u98['3'])
cc = S.part('C190', (1, (u98['5'][0] + 12.7, u98['5'][1] - 5.08)))
S.pwr('+3.3V', cc['1']); S.pwr('GND', cc['2'])
xo = u98['4'][0] + 5.08
S.wire(u98['4'], (xo, u98['4'][1]), (xo + 10.16, u98['4'][1]))
tp33 = S.part('TP33', (1, (xo, u98['4'][1])), angle=180)
S.label('TRX_CUT_OK', (xo + 10.16, u98['4'][1]), 0)
S.end_zone()

# (zone relais de secours supprimee le 4 novembre 2026 : Q6, R186, R187, J23, D7 retires)

S.save()
print('OK', len(S.r))

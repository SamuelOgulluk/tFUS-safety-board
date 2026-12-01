"""Corrections issues de la revue du 2 novembre 2026 (documentation/revue_dimensionnement_20261102.md).

Edition textuelle ciblee des .kicad_sch d'une copie de travail : les symboles, fils et textes
existants ne sont ni deplaces ni reformates. Seuls changent des proprietes (valeur, empreinte,
fiche), deux etiquettes renommees, trois elements de fil autour de J13 et une bibliotheque de
symbole (meme dessin, meme brochage). Les nouveaux groupes sont ajoutes dans des zones libres.

Usage : python hardware/tools/review_fixes_20261102.py <dossier_copie_board_safety>
"""
import sys, re, uuid, importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('ke', ROOT / 'hardware/tools/kicad_edit.py')
ke = importlib.util.module_from_spec(spec); spec.loader.exec_module(ke)

D = Path(sys.argv[1])
PWR = {'GND', '+3.3V', '+5V', '+12V', '+6V5'}
counter = {'R': 161, 'C': 160, 'U': 79, 'D': 2, 'J': 17, '#PWR': 2000}


def u(): return str(uuid.uuid4())
def f(v): return ('%.4f' % v).rstrip('0').rstrip('.')


class Sheet:
    def __init__(self, name):
        self.p = D / name
        self.s = self.p.read_text(encoding='utf8')
        self.path = re.search(r'\(path "([^"]+)"', self.s).group(1)
        self.new = []
        self.pins = {}

    # ---- edits of existing content -------------------------------------------------
    def block(self, ref):
        i = self.s.index(f'(property "Reference" "{ref}"')
        j = self.s.rfind('\n\t(symbol\n', 0, i)
        k = self.s.index('\n\t)\n', i) + 4
        return j, k

    def setprop(self, ref, key, value, add_hidden=False):
        """Change (or add, hidden) a property on every unit of `ref`."""
        n = 0
        while True:
            try:
                j, k = self.block_from(ref, n)
            except ValueError:
                break
            b = self.s[j:k]
            m = re.search(r'\(property "%s" "([^"]*)"' % re.escape(key), b)
            if m:
                b = b[:m.start(1)] + value + b[m.end(1):]
            elif add_hidden:
                at = re.search(r'\(at ([-\d.]+) ([-\d.]+)', b)
                ins = (f'\n\t\t(property "{key}" "{value}"\n\t\t\t(at {at.group(1)} {at.group(2)} 0)\n'
                       f'\t\t\t(hide yes)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)')
                pos = b.index('\n\t\t(pin ') if '\n\t\t(pin ' in b else b.index('\n\t\t(instances')
                b = b[:pos] + ins + b[pos:]
            else:
                raise KeyError((ref, key))
            self.s = self.s[:j] + b + self.s[k:]
            n = j + len(b)
        assert n, (self.p.name, ref)
        return self

    def block_from(self, ref, start):
        i = self.s.index(f'(property "Reference" "{ref}"', start)
        j = self.s.rfind('\n\t(symbol\n', 0, i)
        k = self.s.index('\n\t)\n', i) + 4
        return j, k

    def sub(self, old, new, count=1):
        assert self.s.count(old) == count, (self.p.name, old, self.s.count(old))
        self.s = self.s.replace(old, new)

    def drop(self, pattern):
        """Remove exactly one top-level element whose text matches `pattern` (regex)."""
        hits = [m for m in re.finditer(r'\n\t\((wire|junction)\n[\s\S]*?\n\t\)', self.s) if re.search(pattern, m.group(0))]
        assert len(hits) == 1, (pattern, len(hits))
        self.s = self.s[:hits[0].start()] + self.s[hits[0].end():]

    def relabel(self, old, new, x, y):
        pat = re.compile(r'\(global_label "%s"(\s*\(shape \w+\)\s*\(at %s %s )' % (re.escape(old), re.escape(x), re.escape(y)))
        assert len(pat.findall(self.s)) == 1, (old, x, y)
        self.s = pat.sub(lambda m: f'(global_label "{new}"' + m.group(1), self.s)

    # ---- additions -----------------------------------------------------------------
    def ensure_lib(self, libid):
        if f'(symbol "{libid}"' in self.s.split('\n\t(lib_symbols', 1)[1].split('\n\t)\n', 1)[0]:
            return
        text = ke.out(ke.loadlib(libid), 2)
        i = self.s.index('\n\t(lib_symbols') + len('\n\t(lib_symbols')
        self.s = self.s[:i] + '\n\t\t' + text + self.s[i:]

    def libpins(self, libid):
        s = ke.loadlib(libid); out = {}
        for sub in ke.kids(s, 'symbol'):
            for p in ke.kids(sub, 'pin'):
                a = ke.get(p, 'at'); out[str(ke.get(p, 'number')[1])] = (float(a[1]), float(a[2]))
        return out

    def sym(self, libid, prefix, value, x, y, fp='', angle=0, props=(), ref=None, hidden_ref=False, text_at=None):
        self.ensure_lib(libid)
        if ref is None:
            counter[prefix] += 1; ref = f'{prefix}{counter[prefix]}'
        power = prefix == '#PWR'
        pins = self.libpins(libid)
        lines = [f'(symbol (lib_id "{libid}") (at {f(x)} {f(y)} {angle}) (unit 1)'
                 f' (exclude_from_sim no) (in_bom {"no" if power else "yes"}) (on_board {"no" if power else "yes"}) (dnp no)'
                 f' (uuid "{u()}")']
        if power:
            rp, vp = (x, y), (x, y + (5.08 if value == 'GND' else -3.81))
        elif prefix in ('R', 'C'):
            rp, vp = (x + 2.54, y - 1.27), (x + 2.54, y + 1.27)
        elif prefix == 'D':
            rp, vp = (x - 2.54, y - 3.81), (x - 3.81, y + 3.81)
        else:
            rp, vp = text_at or ((x + 2.54, y - 5.08), (x + 2.54, y - 2.54))
        just = 'right' if angle == 180 and prefix == 'J' else ('center' if power else 'left')
        for key, val, hide, px, py in [('Reference', ref, power or hidden_ref, *rp),
                                       ('Value', value, False, *vp),
                                       ('Footprint', fp, True, x, y), ('Datasheet', '', True, x, y),
                                       ('Description', '', True, x, y)] + [(k, v, True, x, y) for k, v in props]:
            lines.append(f'(property "{key}" "{val}" (at {f(px)} {f(py)} 0)' + (' (hide yes)' if hide else '')
                         + f' (effects (font (size 1.27 1.27)) ' + ('' if just == 'center' else f' (justify {just})') + '))')
        for n in pins:
            lines.append(f'(pin "{n}" (uuid "{u()}"))')
        lines.append(f'(instances (project "board_safety" (path "{self.path}" (reference "{ref}") (unit 1))))')
        self.new.append(' '.join(lines) + ')')
        import math
        t = math.radians(angle); pos = {}
        for n, (px, py) in pins.items():
            yy = -py
            pos[n] = (round(x + px * math.cos(t) + yy * math.sin(t), 4), round(y - px * math.sin(t) + yy * math.cos(t), 4))
        self.pins[ref] = pos
        return ref

    def pin(self, ref, n): return self.pins[ref][str(n)]

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            self.new.append(f'(wire (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])})) (stroke (width 0) (type default)) (uuid "{u()}"))')

    def junction(self, p):
        self.new.append(f'(junction (at {f(p[0])} {f(p[1])}) (diameter 0) (color 0 0 0 0) (uuid "{u()}"))')

    def nc(self, p):
        self.new.append(f'(no_connect (at {f(p[0])} {f(p[1])}) (uuid "{u()}"))')

    def power(self, net, p):
        lib = {'GND': 'power:GND', '+3.3V': 'power:+3.3V', '+12V': 'power:+12V', '+6V5': 'power:+12V'}[net]
        self.sym(lib, '#PWR', net, p[0], p[1])

    def label(self, name, p, angle=0):
        just = 'right' if angle == 180 else 'left'
        self.new.append(f'(global_label "{name}" (shape bidirectional) (at {f(p[0])} {f(p[1])} {angle}) (fields_autoplaced yes)'
                        f' (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{u()}")'
                        f' (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {f(p[0])} {f(p[1])} 0)'
                        f' (effects (font (size 1.27 1.27)) (justify {just}) (hide yes))))')

    def text(self, t, p, size=1.27):
        self.new.append(f'(text "{t}" (exclude_from_sim no) (at {f(p[0])} {f(p[1])} 0)'
                        f' (effects (font (size {size} {size})) (justify left)) (uuid "{u()}"))')

    def save(self):
        body = self.s.rstrip()
        assert body.endswith(')')
        idx = body.rfind('\n\t(sheet_instances') if '\n\t(sheet_instances' in body else len(body) - 1
        add = ''.join('\n\t' + e for e in self.new)
        self.s = body[:idx] + add + body[idx:] + '\n'
        self.p.write_text(self.s, encoding='utf8')


R0603 = 'Resistor_SMD:R_0603_1608Metric'; C0603 = 'Capacitor_SMD:C_0603_1608Metric'; C1206 = 'Capacitor_SMD:C_1206_3216Metric'


def res(sh, value, x, y, top, bottom, tol='1%'):
    r = sh.sym('Device:R', 'R', value, x, y, R0603, props=[('Tolerance', tol)])
    return r


def cap(sh, value, x, y, tol, fp=C0603):
    return sh.sym('Device:C', 'C', value, x, y, fp, props=[('Tolerance', tol)])


# =================================================================== racine : alimentation
root = Sheet('board_safety.kicad_sch')
root.setprop('J4', 'Footprint', 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal')
root.setprop('J5', 'Footprint', 'Connector_PinHeader_2.54mm:PinHeader_2x16_P2.54mm_Vertical')
root.setprop('U1', 'Value', 'UA78M33QDCYRG4Q1').setprop('U7', 'Value', 'TPS7A2601DRVT')
# U7 (LDO 5 V) n'est plus alimente en 12 V mais par le pre-regulateur 6,5 V.
root.setprop('#PWR90004', 'Value', '+6V5')

root.text('PRE-REGULATEUR 12 V -> 6,5 V (decharge thermique de U7)', (99.06, 106.68))
tsr = root.sym('Converter_DCDC:TSR0.5-2465', 'U', 'TSR 0.5-2465', 127, 121.92,
               'Converter_DCDC:Converter_DCDC_TRACO_TSR0.5-24xx_TSR0.5-24xxx_THT',
               text_at=((121.92, 111.76), (121.92, 114.3)))
vin, gnd, vout = root.pin(tsr, 1), root.pin(tsr, 2), root.pin(tsr, 3)
root.wire(vin, (106.68, vin[1])); root.power('+12V', (106.68, vin[1]))
c = cap(root, '10uF >=25V', 106.68, vin[1] + 3.81, '10% X7R 25V', C1206); root.power('GND', root.pin(c, 2))
root.power('GND', gnd)
root.wire(vout, (147.32, vout[1])); root.power('+6V5', (147.32, vout[1]))
c = cap(root, '10uF >=16V', 147.32, vout[1] + 3.81, '10% X7R 25V', C1206); root.power('GND', root.pin(c, 2))
root.save()

# =================================================================== interverrouillage
il = Sheet('interverrouillage.kicad_sch')
il.setprop('U74', 'Value', 'CD74HC30M96').setprop('U46', 'Value', 'LTC6993HS6-2#TRMPBF')
for r in ('U18', 'U44', 'U45'): il.setprop(r, 'Value', 'TPS3808G01QDBVRQ1')

# --- Arret d'urgence externe, canal 1 : boucle NC surveillee vers STOP_N
il.text("ARRET D'URGENCE EXTERNE - CANAL 1 (boucle NC : fil coupe = arret)", (22.86, 77.47))
j = il.sym('Connector_Generic:Conn_01x02', 'J', 'ARRET URGENCE CH1', 25.4, 93.98,
           'Connector_Phoenix_MC:PhoenixContact_MC_1,5_2-G-3.81_1x02_P3.81mm_Horizontal', angle=180,
           text_at=((20.32, 101.6), (20.32, 104.14)))
loop, sup = il.pin(j, 1), il.pin(j, 2)
r = res(il, '1k', 38.1, 87.63, None, None)
il.wire(sup, il.pin(r, 2)); il.power('+3.3V', il.pin(r, 1))
buf = il.sym('74xGxx:74LVC1G07', 'U', '74LVC1G07DBVR', 73.66, 93.98, 'Package_TO_SOT_SMD:SOT-23-5')
inp = il.pin(buf, 2)
il.wire(loop, inp)
for x, kind in ((43.18, 'R'), (53.34, 'C')):
    p = (x, loop[1])
    part = res(il, '10k', x, loop[1] + 3.81, None, None) if kind == 'R' else cap(il, '100nF', x, loop[1] + 3.81, '10% X7R 50V')
    il.junction(p); il.power('GND', il.pin(part, 2))
il.power('+3.3V', il.pin(buf, 5)); il.power('GND', il.pin(buf, 3)); il.nc(il.pin(buf, 1))
out = il.pin(buf, 4); il.wire(out, (91.44, out[1])); il.label('STOP_N', (91.44, out[1]), 0)
c = cap(il, '100nF', 109.22, 87.63, '10% X7R 50V'); il.power('+3.3V', il.pin(c, 1)); il.power('GND', il.pin(c, 2))

# --- Etirement des impulsions de surpuissance avant la logique HC
il.relabel('OV_TRIP', 'OV_TRIP_STR', '160.02', '214.63')  # entree U53A
il.text('ETIREMENT OV_TRIP : impulsions de quelques ns -> ~1 us avant la logique HC', (152.4, 229.87))
d = il.sym('Device:D_Schottky', 'D', 'BAT54WS', 167.64, 236.22, 'Diode_SMD:D_SOD-323', angle=180)
a, k = il.pin(d, 2), il.pin(d, 1)
il.wire((157.48, a[1]), a); il.label('OV_TRIP', (157.48, a[1]), 180)
il.wire(k, (198.12, k[1])); il.label('OV_TRIP_STR', (198.12, k[1]), 0)
part = cap(il, '22pF', 177.8, k[1] + 3.81, '5% C0G 50V'); il.junction((177.8, k[1])); il.power('GND', il.pin(part, 2))
part = res(il, '47k', 187.96, k[1] + 3.81, None, None); il.junction((187.96, k[1])); il.power('GND', il.pin(part, 2))
il.save()

# =================================================================== interface Tomco
it = Sheet('interface_tomco.kicad_sch')
dsub = 'Connector_Dsub:DSUB-9_Socket_Vertical_P2.77x2.84mm_MountingHoles'
it.setprop('J3', 'Footprint', dsub).setprop('J8', 'Footprint', dsub)
for r in ('J6', 'J7'): it.setprop(r, 'Footprint', 'Connector_Coaxial:BNC_Amphenol_031-5539_Vertical')
for ref in ('U4', 'U5'):
    it.setprop(ref, 'Value', '34.81.7.005.9024')
    it.setprop(ref, 'Datasheet', 'https://cdn.findernet.com/app/uploads/S34USAEN.pdf')
    it.setprop(ref, 'Description', 'Ultra-Slim Solid-State Relay, 2A, 24V DC output switching')
# meme dessin et meme brochage : 34.81-7048 derive de 34.81-9024 dans la bibliotheque KiCad
i = it.s.index('\n\t\t(symbol "Relay_SolidState:34.81-7048"'); k = it.s.index('\n\t\t)', i + 10) + 4
it.s = it.s[:i] + it.s[k:]
it.s = it.s.replace('Relay_SolidState:34.81-7048', 'Relay_SolidState:34.81-9024')
it.ensure_lib('Relay_SolidState:34.81-9024')
# Canal 2 de l'arret d'urgence en serie dans la ligne d'interlock Tomco (AUX5 -> U4 -> SHUTDOWN_N)
it.drop(r'\(xy 90\.17 116\.84\)\s*\(xy 109\.22 116\.84\)')
it.drop(r'\(xy 109\.22 116\.84\)\s*\(xy 109\.22 125\.73\)')
it.drop(r'\(junction\s*\(at 90\.17 116\.84\)')
it.relabel('TOMCO_AUX5', 'TOMCO_AUX5_AU', '90.17', '114.3')
it.text("ARRET D'URGENCE - CANAL 2 : contact NC en serie avec l'interlock Tomco", (119.38, 110.49))
j = it.sym('Connector_Generic:Conn_01x02', 'J', 'ARRET URGENCE CH2', 129.54, 119.38,
           'Connector_Phoenix_MC:PhoenixContact_MC_1,5_2-G-3.81_1x02_P3.81mm_Horizontal')
it.wire((109.22, 125.73), (109.22, 121.92), it.pin(j, 2))
it.wire(it.pin(j, 1), (116.84, 119.38)); it.label('TOMCO_AUX5_AU', (116.84, 119.38), 180)
it.save()

# =================================================================== detection rapide
dr = Sheet('detection_rapide.kicad_sch')
dr.setprop('U12', 'Value', 'OPA810IDR').setprop('U32', 'Value', 'OPA810IDR').setprop('U17', 'Value', 'DAC80504RTET')
dr.save()
print('ok', counter)

"""U4 : Finder 34.81.7.005.9024 -> Panasonic AQZ197 (PhotoMOS, sortie DC 200 V / 5 A).
Schema (feuille interface_tomco) : valeur/empreinte de U4 changees ; resistance R216 de 330 ohm ajoutee en serie avec l'entree LED
(entree LED : +5V sur A1, A2 vers SSR_RETURN : R216 entre l'etiquette SSR_RETURN et la broche A2). Les numeros de broche A1, A2, 11, 14 sont conserves.
Usage (racine du projet, KiCad FERME) : python hardware/tools/aqz197_schema_20261124.py
"""
import re, uuid, shutil, pathlib
P = pathlib.Path('hardware/board_safety/interface_tomco.kicad_sch')
t = P.read_text(encoding='utf8')

# ---- U4
i = t.index('(property "Reference" "U4"')
s = t.rfind('\t(symbol\n', 0, i)
e = t.index('\n\t)\n', i) + 4
u4 = t[s:e]
n = u4
n = n.replace('(property "Value" "34.81.7.005.9024"', '(property "Value" "AQZ197"')
n = n.replace('"OptoDevice:Finder_34.81"', '"Safety:AQZ197_SIL4"')
n = re.sub(r'\(property "Datasheet" "[^"]*"', '(property "Datasheet" "https://industry.panasonic.com/global/en/products/control/relay/photomos/number/aqz197"', n, 1)
n = re.sub(r'\(property "Description" "[^"]*"', '(property "Description" "PhotoMOS Power SIL4 1 Form A, 200 V / 5 A DC output, LED input 10-30 mA (R216 in series)"', n, 1)
assert n != u4
t = t[:s] + n + t[e:]

# ---- fil A2 : (60.96,121.92) -> (72.39,121.92) remplace par deux fils autour de R216
m = re.search(r'\t\(wire\n\t\t\(pts\n\t\t\t\(xy 60\.96 121\.92\) \(xy 72\.39 121\.92\)\n.*?\n\t\)\n', t, re.S)
assert m, 'fil introuvable'
wire = m.group(0)
w1 = wire.replace('(xy 72.39 121.92)', '(xy 62.865 121.92)', 1).replace(re.search(r'\(uuid "[^"]+"\)', wire).group(0), '(uuid "%s")' % uuid.uuid4())
w2 = wire.replace('(xy 60.96 121.92)', '(xy 70.485 121.92)', 1).replace(re.search(r'\(uuid "[^"]+"\)', wire).group(0), '(uuid "%s")' % uuid.uuid4())

# ---- R216
root_path = '/2472ee6c-2b58-45e1-8d90-f820df896460/db53c8f8-45a8-4c38-bb25-fedf8419b9cd'


def prop(name, val, x, y, hide=False, size=1.0, just=''):
    return ('\t\t(property "%s" "%s"\n\t\t\t(at %s %s 0)\n%s\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size %s %s)\n\t\t\t\t)\n%s\t\t\t)\n\t\t)\n'
            % (name, val, x, y, '\t\t\t(hide yes)\n' if hide else '', size, size, '\t\t\t\t(justify left)\n' if just else ''))


r = ('\t(symbol\n\t\t(lib_id "Device:R")\n\t\t(at 66.675 121.92 90)\n\t\t(unit 1)\n\t\t(body_style 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n\t\t(dnp no)\n\t\t(uuid "%s")\n' % uuid.uuid4()
     + prop('Reference', 'R216', 66.675, 119.38, size=1.0)
     + prop('Value', '330', 66.675, 124.46, size=1.0)
     + prop('Footprint', 'Resistor_SMD:R_0603_1608Metric', 66.675, 121.92, hide=True)
     + prop('Datasheet', '', 66.675, 121.92, size=1.27)
     + prop('Description', 'Series resistor for AQZ197 LED input (about 11 mA at 5 V)', 66.675, 121.92, hide=True)
     + '\t\t(pin "1"\n\t\t\t(uuid "%s")\n\t\t)\n\t\t(pin "2"\n\t\t\t(uuid "%s")\n\t\t)\n' % (uuid.uuid4(), uuid.uuid4())
     + '\t\t(instances\n\t\t\t(project "board_safety"\n\t\t\t\t(path "%s"\n\t\t\t\t\t(reference "R216")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n' % root_path)

t = t.replace(wire, w1 + w2, 1)
# R216 insere juste avant U4 (apres le fil)
j = t.index('(property "Reference" "U4"')
s2 = t.rfind('\t(symbol\n', 0, j)
t = t[:s2] + r + t[s2:]
P.write_text(t, encoding='utf8')
print('ok : U4 -> AQZ197, R216 330 ohm ajoutee')

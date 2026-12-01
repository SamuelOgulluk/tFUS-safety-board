"""Protection surtension : zener BZT52C3V9 sur +3.3V et BZT52C7V5 sur +6V5 (feuille detection_rapide).
Un regulateur en court-circuit fait conduire la zener, qui ecrase le rail et declenche les superviseurs UV (etat sur).
Usage : python hardware/tools/eighth_pass_20261103.py <dossier>"""
import sys
from pathlib import Path
src = Path(__file__).with_name('seventh_pass_20261103.py').read_text(encoding='utf8')
exec(src[:src.index('# 1. symbole')])
exec(src[src.index('def inst('):src.index('FP = ')])
lib = Path('C:/Program Files/KiCad/10.0/share/kicad/symbols/Device.kicad_sym').read_text(encoding='utf8')
i = lib.index('(symbol "D_Zener"')
sym = lib[i:block_end(lib, i)].replace('(symbol "D_Zener"', '(symbol "Device:D_Zener"', 1)
sym = '\n'.join('\t' + l for l in sym.split('\n'))
pw = Path('C:/Program Files/KiCad/10.0/share/kicad/symbols/power.kicad_sym').read_text(encoding='utf8')
j = pw.index('(symbol "+12V"')
p12 = pw[j:block_end(pw, j)].replace('(symbol "+12V"', '(symbol "power:+12V"', 1)
sym += chr(10) + chr(10).join(chr(9) + l for l in p12.split(chr(10)))
ls = s.index('(lib_symbols')
le = block_end(s, ls)
s = s[:le - 1].rstrip() + '\n' + sym + '\n\t' + s[le - 1:]
new = ''
FPD = 'Diode_SMD:D_SOD-123'
for n, (cx, val, rail, pwr) in enumerate((
        (673.1, 'BZT52C3V9-13-F', '+3.3V', 'power:+3.3V'), (689.61, 'BZT52C7V5-7-F', '+6V5', 'power:+12V')), 1):
    ref, k, a = f'D{60 + n}', cx - 3.81, cx + 3.81
    new += inst('Device:D_Zener', (cx, 330.2), 1, ref, val, FPD, pins(['1', '2']))
    new += inst(pwr, (k, 320.04), 1, f'#PWR9500{30 + n}', rail, '', pins(['1']))
    new += inst('power:GND', (a, 340.36), 1, f'#PWR9500{40 + n}', 'GND', '', pins(['1']))
    new += wire((k, 330.2), (k, 320.04)) + wire((a, 330.2), (a, 340.36))
end = s.rstrip().rindex(')')
s = s[:end].rstrip('\n') + '\n' + new + s[end:]
p.write_text(s, encoding='utf8')
print('ok')

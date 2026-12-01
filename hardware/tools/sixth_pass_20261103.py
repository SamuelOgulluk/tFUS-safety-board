"""TPS3808G01 (U18, U44, U45) : boitier SOT-23-6 (DBV) en rupture -> boitier WSON-6 2x2 (DRV), meme circuit.
Brochage DRV (fiche SBVS050N, fig. 5-2) : 1 VDD, 2 SENSE, 3 CT, 4 MR, 5 GND, 6 RESET, pastille thermique a GND.
Correspondance DBV -> DRV : 1 RESET->6, 2 GND->5, 3 MR->4, 4 CT->3, 5 SENSE->2, 6 VDD->1.
Le symbole garde la meme geometrie : le cablage existant reste valable. Ajoute aussi le symbole a RF_Verified.kicad_sym.
Usage : python hardware/tools/sixth_pass_20261103.py <dossier>"""
import re
import sys
import uuid
from pathlib import Path

D = Path(sys.argv[1])
MAP = {'1': '6', '2': '5', '3': '4', '4': '3', '5': '2', '6': '1'}
NEWID = 'RF_Verified:TPS3808G01DRV'
FP = 'Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm'
VALUE = 'TPS3808G01QDRVRQ1'


def block_end(s, i):
    d = 0
    for k in range(i, len(s)):
        if s[k] == '(':
            d += 1
        elif s[k] == ')':
            d -= 1
            if d == 0:
                return k + 1


p = D / 'interverrouillage.kicad_sch'
s = p.read_text(encoding='utf8')
i = s.index('(symbol "Power_Supervisor:TPS3808DBV"')
src = s[i:block_end(s, i)]
new = src.replace('Power_Supervisor:TPS3808DBV', NEWID).replace('TPS3808DBV', 'TPS3808G01DRV')
new = new.replace('Package_TO_SOT_SMD:SOT-23-6', FP).replace('SOT-23-6', 'WSON-6 2x2 (DRV)').replace('SOT?23*', 'WSON*')
new = new.replace('(pin output line', '(pin open_collector line')
new = re.sub(r'\(number "(\d)"', lambda m: '(number "%s"' % MAP[m.group(1)], new)
ep = ('\n\t\t\t\t(pin passive line\n\t\t\t\t\t(at 0 -7.62 90)\n\t\t\t\t\t(length 2.54)\n\t\t\t\t\t(hide yes)\n'
      '\t\t\t\t\t(name "EP"\n\t\t\t\t\t\t(effects\n\t\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t\t)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n'
      '\t\t\t\t\t(number "7"\n\t\t\t\t\t\t(effects\n\t\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t\t)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)')
at = new.index('\n\t\t\t)\n\t\t\t(embedded_fonts')
new = new[:at] + ep + new[at:]
s = s[:i] + new + '\n\t\t' + s[i:]

for ref in ('U18', 'U44', 'U45'):
    a = s.index(f'(property "Reference" "{ref}"')
    j = s.rfind('\n\t(symbol\n', 0, a)
    k = s.index('\n\t)\n', a) + 4
    b = s[j:k]
    b = re.sub(r'\(lib_id "[^"]+"\)', f'(lib_id "{NEWID}")', b, count=1)
    b = re.sub(r'\(property "Footprint" "[^"]*"', f'(property "Footprint" "{FP}"', b, count=1)
    b = re.sub(r'\(property "Value" "[^"]*"', f'(property "Value" "{VALUE}"', b, count=1)
    b = re.sub(r'\(pin "(\d)"', lambda m: '(pin "%s"' % MAP[m.group(1)], b)
    last = b.rindex('\n\t\t(pin "')
    pinend = b.index('\n\t\t)', last) + 4
    b = b[:pinend] + f'\n\t\t(pin "7"\n\t\t\t(uuid "{uuid.uuid4()}")\n\t\t)' + b[pinend:]
    s = s[:j] + b + s[k:]
    print(ref, 'ok')
p.write_text(s, encoding='utf8')

lib = D / 'RF_Verified.kicad_sym'
t = lib.read_text(encoding='utf8')
if '"TPS3808G01DRV"' not in t:
    sym = new.replace(NEWID, 'TPS3808G01DRV')
    sym = '\n'.join(l[2:] if l.startswith('\t\t') else l for l in sym.split('\n'))
    end = t.rstrip().rindex(')')
    t = t[:end] + '\t' + sym + '\n' + t[end:]
    lib.write_text(t, encoding='utf8')
    print('lib ok')

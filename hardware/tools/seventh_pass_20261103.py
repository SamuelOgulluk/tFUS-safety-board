"""Controle de gamme sur le vrai signal de selection du TMUX1136.
Avant : XOR(REQ, /Q de la bascule U78) : un court-circuit sur la ligne ACT (= broche SEL) etait invisible.
Apres : un inverseur U82 (74LVC2G04) relit GAIN_Jx_ACT, donc la broche SEL elle-meme ; ses sorties GAIN_Jx_ACT_N alimentent U79.
Les sorties /Q de U78 passent en no-connect. Usage : python hardware/tools/seventh_pass_20261103.py <dossier>"""
import re
import sys
import uuid
from pathlib import Path

D = Path(sys.argv[1])
p = D / 'detection_rapide.kicad_sch'
s = p.read_text(encoding='utf8')
PATH = '/2472ee6c-2b58-45e1-8d90-f820df896460/00abc52f-4150-47d7-a295-8b83f65bf180'
u = lambda: str(uuid.uuid4())


def block_end(t, i):
    d = 0
    for k in range(i, len(t)):
        if t[k] == '(':
            d += 1
        elif t[k] == ')':
            d -= 1
            if d == 0:
                return k + 1


# 1. symbole de bibliotheque
lib = Path('C:/Program Files/KiCad/10.0/share/kicad/symbols/74xGxx.kicad_sym').read_text(encoding='utf8')
i = lib.index('(symbol "74LVC2G04"')
sym = lib[i:block_end(lib, i)]
sym = sym.replace('(symbol "74LVC2G04"', '(symbol "74xGxx:74LVC2G04"', 1)
sym = '\n'.join('\t' + l for l in sym.split('\n'))
ls = s.index('(lib_symbols')
le = block_end(s, ls)
s = s[:le - 1].rstrip() + '\n' + sym + '\n\t' + s[le - 1:]


def inst(libid, at, unit, ref, value, fp, extra=''):
    return f'''	(symbol
		(lib_id "{libid}")
		(at {at[0]} {at[1]} 0)
		(unit {unit})
		(body_style 1)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(in_pos_files yes)
		(dnp no)
		(uuid "{u()}")
		(property "Reference" "{ref}"
			(at {at[0] + 5} {at[1] - 6} 0)
			(show_name no)
			(do_not_autoplace no)
			(effects
				(font
					(size 1 1)
				)
				(justify left)
			)
		)
		(property "Value" "{value}"
			(at {at[0] + 5} {at[1] - 4} 0)
			(show_name no)
			(do_not_autoplace no)
			(effects
				(font
					(size 1 1)
				)
				(justify left)
			)
		)
		(property "Footprint" "{fp}"
			(at {at[0]} {at[1]} 0)
			(hide yes)
			(show_name no)
			(do_not_autoplace no)
			(effects
				(font
					(size 1 1)
				)
			)
		)
		(property "Datasheet" ""
			(at {at[0]} {at[1]} 0)
			(hide yes)
			(show_name no)
			(do_not_autoplace no)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
		(property "Description" ""
			(at {at[0]} {at[1]} 0)
			(hide yes)
			(show_name no)
			(do_not_autoplace no)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
{extra}		(instances
			(project "board_safety"
				(path "{PATH}"
					(reference "{ref}")
					(unit {unit})
				)
			)
		)
	)
'''


def pins(ns):
    return ''.join(f'\t\t(pin "{n}"\n\t\t\t(uuid "{u()}")\n\t\t)\n' for n in ns)


def glabel(name, at, ang, just, shape):
    return f'''	(global_label "{name}"
		(shape {shape})
		(at {at[0]} {at[1]} {ang})
		(effects
			(font
				(size 1 1)
			)
			(justify {just})
		)
		(uuid "{u()}")
		(property "Intersheetrefs" "${{INTERSHEET_REFS}}"
			(at {at[0]} {at[1]} 0)
			(hide yes)
			(show_name no)
			(do_not_autoplace no)
			(effects
				(font
					(size 1.27 1.27)
				)
			)
		)
	)
'''


def wire(a, b):
    return (f'	(wire\n		(pts\n			(xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})\n		)\n'
            f'		(stroke\n			(width 0)\n			(type default)\n		)\n		(uuid "{u()}")\n	)\n')


FP = 'Package_TO_SOT_SMD:SOT-23-6'
V = 'SN74LVC2G04DBVT'
new = ''
new += inst('74xGxx:74LVC2G04', (604.52, 307.34), 1, 'U82', V, FP, pins('1 6'.split()))
new += inst('74xGxx:74LVC2G04', (604.52, 355.6), 2, 'U82', V, FP, pins('3 4'.split()))
new += inst('74xGxx:74LVC2G04', (635, 330.2), 3, 'U82', V, FP, pins('2 5'.split()))
new += inst('power:+3.3V', (635, 320.04), 1, '#PWR950020', '+3.3V', '', pins(['1']))
new += inst('power:GND', (635, 340.36), 1, '#PWR950021', 'GND', '', pins(['1']))
new += inst('Device:C', (650.24, 330.2), 1, 'C166', '100nF', 'Capacitor_SMD:C_0603_1608Metric', pins(['1', '2']))
new += wire((650.24, 326.39), (650.24, 320.04)) + wire((650.24, 320.04), (635, 320.04))
new += wire((650.24, 334.01), (650.24, 340.36)) + wire((650.24, 340.36), (635, 340.36))
for j, y in (('1', 307.34), ('2', 355.6)):
    new += glabel(f'GAIN_J{j}_ACT', (589.28, y), 180, 'right', 'bidirectional')
    new += glabel(f'GAIN_J{j}_ACT_N', (617.22, y), 0, 'left', 'bidirectional')

# 2. cote U79 : GAIN_Jx_N -> GAIN_Jx_ACT_N ; cote U78 : etiquette -> no-connect
for j, y in (('1', 307.34), ('2', 355.6)):
    for x, keep in ((490.22, False), (436.88, True)):
        key = f'(global_label "GAIN_J{j}_N"'
        pos = 0
        while True:
            a = s.find(key, pos)
            assert a >= 0, (j, x)
            b = block_end(s, a)
            blk = s[a:b]
            if f'(at {x} {y} ' in blk:
                break
            pos = b
        a0 = s.rfind('\n', 0, a) + 1
        if keep:
            nc = f'(no_connect\n\t\t(at {x} {y})\n\t\t(uuid "{u()}")\n\t)'
            s = s[:a] + nc + s[b:]
        else:
            s = s[:a] + blk.replace(f'GAIN_J{j}_N', f'GAIN_J{j}_ACT_N') + s[b:]
end = s.rstrip().rindex(')')
s = s[:end].rstrip('\n') + '\n' + new + s[end:]
p.write_text(s, encoding='utf8')
print('ok')

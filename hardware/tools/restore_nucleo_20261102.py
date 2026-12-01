"""Remet la Nucleo-F401RE en montage superpose : feuille SUPPORT NUCLEO (J14/J15 + H1-H3) dans la hierarchie.

Reprend support_nucleo.kicad_sch (deja dessine et verifie le 20/10) et remplace ses anciens noms de net par
ceux de la revision active, d'apres firmware/stm32f401/pinmap.csv : chaque signal J5 est repris sur la broche
Morpho de la broche MCU correspondante. J5 devient un acces de service DNP.

Usage : python hardware/tools/restore_nucleo_20261102.py <dossier_copie_board_safety>
"""
import sys, re
from pathlib import Path

D = Path(sys.argv[1])
SHEET_UUID = '80220d7a-be26-445f-8cc2-5a68badd2099'      # deja present dans les chemins d'instance du fichier
RENAME = {  # ancien nom de net -> nom actuel (broche MCU inchangee)
    'Analog1': 'Analog1_MCU', 'Analog2': 'Analog2_MCU',
    'V_OV_HI': 'GAIN_J1_REQ', 'V_OV_LO': 'GAIN_J2_REQ', 'V_DET_HI': 'GAIN_J1_ACT', 'V_DET_LO': 'GAIN_J2_ACT',
    'OV_TRIP': 'OV_TRIP_MON', 'ARMED': 'ARMED_MON', 'RF_PRESENT': 'RF_PRESENT_MON',
    'RF_EVENTS': 'RF_EVENTS_MON', 'Reset': 'RESERVED_RESET',
}

sn = (D / 'support_nucleo.kicad_sch').read_text(encoding='utf8')
for old, new in RENAME.items():
    pat = re.compile(r'\(global_label "%s"' % re.escape(old))
    assert len(pat.findall(sn)) == 1, old
    sn = pat.sub(f'(global_label "{new}"', sn)
    sn = sn.replace(f'"Intersheetrefs"', '"Intersheetrefs"')
(D / 'support_nucleo.kicad_sch').write_text(sn, encoding='utf8')

root = (D / 'board_safety.kicad_sch').read_text(encoding='utf8')
assert SHEET_UUID not in root
block = f'''
	(sheet
		(at 175.26 142.24)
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
		(uuid "{SHEET_UUID}")
		(property "Sheetname" "SUPPORT NUCLEO F401RE"
			(at 175.26 139.7 0)
			(show_name no)
			(do_not_autoplace no)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left)
			)
		)
		(property "Sheetfile" "support_nucleo.kicad_sch"
			(at 175.26 157.48 0)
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
				(path "/2472ee6c-2b58-45e1-8d90-f820df896460"
					(page "7")
				)
			)
		)
	)'''
i = root.index('\n\t(sheet_instances')
root = root[:i] + block + root[i:]
# J5 : acces de service, non monte
j = root.index('(property "Reference" "J5"')
a = root.rfind('\n\t(symbol\n', 0, j); b = root.index('\n\t)\n', j)
blk = root[a:b].replace('(in_bom yes)', '(in_bom no)', 1).replace('(dnp no)', '(dnp yes)', 1)
root = root[:a] + blk + root[b:]
(D / 'board_safety.kicad_sch').write_text(root, encoding='utf8')
print('ok')

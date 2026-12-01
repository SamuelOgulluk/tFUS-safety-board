"""BOM de fabrication avec le canal PA_PWR (ajout de U104, U106, R192, R194, C201, J25). Ne modifie pas fabrication/ : ecrit dans un dossier a part.
Usage : python hardware/tools/bom_pa_power_20261113.py <dossier_sortie>"""
import csv, re, shutil, sys
from pathlib import Path
SRC = Path('documentation/archives/avant_copie_pa_power_20261113/fabrication_avant/fabrication_files/02_BOM')   # BOM stable, sans le canal
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)


def nat(ref):
    m = re.match(r'([A-Z]+)(\d+)', ref.strip())
    return (m.group(1), int(m.group(2)))


def load(f):
    return list(csv.reader(open(SRC / f, encoding='utf-8-sig')))


def add_to(rows, mpn, refs, col_refs=1, col_qty=2, col_mpn=4):
    for r in rows[1:]:
        if r[col_mpn] == mpn:
            lst = sorted(set([x.strip() for x in r[col_refs].split(',')] + refs), key=nat)
            r[col_refs], r[col_qty] = ', '.join(lst), str(len(lst))
            return True
    raise KeyError(mpn)


smd = load('BOM_SMD.csv')
n = int(smd[-1][0])
add_to(smd, 'CC0603KRX7R9BB104', ['C201'])       # 100 nF
add_to(smd, 'RC0603FR-07100KL', ['R192'])        # 100 kohm 1 %
new_smd = [
    ['Yageo', 'RC0603FR-07270RL', 'Resistor 270 ohm 1 %, thick film 0603 (LED series resistor of U106)', '0603', 'SMD', ['R194']],
    ['Texas Instruments', 'SN74LVC1G11DBVR', 'Single 3-input AND gate (PA_PWR_REQ and PWR5_OK and WD_OK)', 'SOT-23-6', 'SMD', ['U104']],
    ['Panasonic', 'AQY212GSZ', 'PhotoMOS relay 1 Form A, 60 V (isolated dry contact to the mains contactor coil)', 'SOP-4 (4.4 x 4.3 mm body, 2.54 mm pitch)', 'SMD', ['U106']],
]
for mfr, mpn, desc, pkg, typ, refs in new_smd:
    n += 1
    smd.append([str(n), ', '.join(refs), str(len(refs)), mfr, mpn, desc, pkg, typ])
with open(OUT / 'BOM_SMD.csv', 'w', encoding='utf-8-sig', newline='') as f:
    csv.writer(f).writerows(smd)

tht = load('BOM_THT.csv')
add_to(tht, '132289', ['J25'])    # SMA de bord (comme J1, J2)
with open(OUT / 'BOM_THT.csv', 'w', encoding='utf-8-sig', newline='') as f:
    csv.writer(f, quoting=csv.QUOTE_ALL).writerows(tht)

try:
    import openpyxl
    wb = openpyxl.load_workbook(SRC / 'BOM_SMD.xlsx')
    ws = wb.active
    for i, row in enumerate(smd):
        for j, v in enumerate(row, start=1):
            ws.cell(row=i + 1, column=j).value = int(v) if (j in (1, 3) and i > 0 and v.isdigit()) else v
    wb.save(OUT / 'BOM_SMD.xlsx')
except Exception as e:
    print('xlsx non mis a jour :', e)

(OUT / 'LISEZMOI.txt').write_text(
    'BOM avec le canal PA_PWR (13/11/2026). Ajouts : U104 SN74LVC1G11DBVR, U106 AQY212GSZ, R194 270 ohm, R192 (100 kohm), C201 (100 nF), J25 (SMA de bord 132289, comme J1 et J2).\n'
    'TP35 est un point de test sans composant. A verifier avant commande : empreinte et pastilles du AQY212GS (plan de pose Panasonic), stock et prix.\n'
    'Le fichier de pose (pick and place) sera a regenerer apres ton routage.\n', encoding='utf-8')
print('ok', n, 'lignes SMD')

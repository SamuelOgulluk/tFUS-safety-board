"""Ajoute U82, C166, D61, D62 a la BOM d'achat du 3/11 (stocks Mouser oemstrade 3/11/2026)."""
from pathlib import Path
import openpyxl
R = Path(__file__).resolve().parents[2]
f = R / 'fabrication/purchasing/BOM_achat_safety_20261103.xlsx'
wb = openpyxl.load_workbook(f)
ws = wb.worksheets[0]
for row in ws.iter_rows(min_row=6):
    if row[3].value == 'CC0603KRX7R9BB104':
        row[1].value += ', C166'
        row[5].value += 1
        row[6].value += 1
new = [('Carte - circuits integres et semi-conducteurs', 'U82', 'Texas Instruments', 'SN74LVC2G04DBVT',
        'Double inverseur 3,3 V, SOT-23-6 : relecture de la ligne de selection de gamme (broches SEL du TMUX1136)', 1, 2,
        'Mouser 6609 | Mouser SN74LVC2G04DBVRG4 4717', 'SOT-23-6. Meme puce que DBVR (bobine), reference Mouser en stock.'),
       ('Carte - circuits integres et semi-conducteurs', 'D61', 'Diodes Inc', 'BZT52C3V9-13-F',
        'Zener 3,9 V 500 mW SOD-123 : protection surtension du rail +3,3 V', 1, 3,
        'Mouser 14340 | Newark 2970 | TME 2285', 'D_SOD-123. -7-F : Mouser 175.'),
       ('Carte - circuits integres et semi-conducteurs', 'D62', 'Diodes Inc', 'BZT52C7V5-7-F',
        'Zener 7,5 V 500 mW SOD-123 : protection surtension du rail +6,5 V', 1, 3,
        'Mouser 812 | TME 215', 'D_SOD-123. Court-circuit en fin de vie : le rail s effondre, les superviseurs UV coupent GATE.')]
for cat, refs, m, mpn, d, q, o, stock, note in new:
    ws.append([cat, refs, m, mpn, d, q, o, None, None, stock, 'Mouser', note])
    r = ws.max_row
    ws.cell(r, 9).value = f'=IF(H{r}="","",G{r}*H{r})'
    ws.cell(r, 11).hyperlink = 'https://www.mouser.com/c/?q=' + mpn
    ws.cell(r, 11).style = 'Hyperlink'
wb.save(f)
print(ws.max_row)

"""Met a jour la BOM d'achat du 2/11 : remplacements de pieces en rupture, stocks Mouser/Newark/TME (oemstrade, 3/11/2026).
Entree : fabrication/achats/BOM_achat_safety_20261102.xlsx + output/audit_20261103/stock.json. Sortie : fabrication/achats/BOM_achat_safety_20261103.xlsx"""
import json
from pathlib import Path
import openpyxl
from openpyxl.styles import PatternFill

R = Path(__file__).resolve().parents[2]
STOCK = json.loads((R / 'output/audit_20261103/stock.json').read_text(encoding='utf8'))
wb = openpyxl.load_workbook(R / 'fabrication/achats/BOM_achat_safety_20261102.xlsx')
ws = wb.worksheets[0]

# ancienne reference -> (fabricant, nouvelle reference, note)
SUB = {
    'BAT54HT1G': ('Vishay', 'BAT54WS-G3-18', 'Remplace BAT54HT1G (pas de stock Mouser). SOD-323, meme brochage (cathode broche 1).'),
    'AO3400A': ('Diodes Inc', 'DMN3404L-7', 'Remplace AO3400A (pas de stock Mouser). SOT-23 G1/S2/D3.'),
    '74LVC1G175GW,125': ('Texas Instruments', 'SN74LVC1G175DCKT', 'Remplace Nexperia 74LVC1G175GW (Newark seul). SC-70-6, brochage TI identique. Schema : valeur SN74LVC1G175DCKR (meme puce, bobine).'),
    'UA78M33QDCYRG4Q1': ('Texas Instruments', 'UA78M33CDCYR', 'Remplace la version automobile Q1. Alimente depuis le rail 6,5 V.'),
    'TPS3808G01QDBVRQ1': ('Texas Instruments', 'TPS3808G01QDRVRQ1', 'SOT-23 en rupture partout : version WSON-6 2x2 (DRV), meme circuit, brochage remappe (VDD1 SENSE2 CT3 MR4 GND5 RESET6, pastille GND). Stock DigiKey 224 (releve par l utilisateur le 3/11). Alternative : TPS3808G01DRVT (DigiKey 60). Empreinte WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm.'),
    'LTC6993HS6-2#TRMPBF': ('Analog Devices', 'LTC6993MPS6-2#TRMPBF', 'Remplace le grade H sans stock. Meme boitier TSOT-23-6, meme brochage. Newark.'),
    'PPPC192LFBN-RC': ('Samtec', 'SSW-119-02-G-D', 'Support 2x19 pour la Nucleo (CN7 et CN10). Remplace Sullins PPPC192LFBN-RC introuvable.'),
    'C2012X7R1C475K125AC': ('KEMET', 'C2012X7R1C475K125AB', 'Remplace le suffixe AC sans stock.'),
}
SUB.update({
    'RT0603BRD07237KL': ('Yageo', 'RC0603FR-07237KL', 'Remplace la serie RT (sans stock).'),
    'RT0603BRD07348KL': ('Yageo', 'RC0603FR-07348KL', 'Remplace la serie RT (sans stock).'),
    'RT0603BRD0748K7L': ('Yageo', 'RC0603FR-0748K7L', 'Remplace la serie RT (sans stock).'),
    'RT0603BRD07536RL': ('Vishay', 'CRCW0603536RFKEA', 'Remplace la serie RT (sans stock).'),
    'SN74HC14DR': ('Texas Instruments', 'SN74HC14DRG3', 'Meme puce que SN74HC14DR (reference Mouser en stock : DRG3).'),
    'SN74HC74DR': ('Texas Instruments', 'SN74HC74DRG4', 'Meme puce que SN74HC74DR (reference Mouser en stock : DRG4).'),
})
STOCK.update({'TPS3808G01QDRVRQ1': {'DigiKey': 224}, 'RC0603FR-07237KL': {'Mouser': 488356}, 'RC0603FR-07348KL': {'Mouser': 393465}, 'RC0603FR-0748K7L': {'Mouser': 29954},
              'CRCW0603536RFKEA': {'Mouser': 40290}, 'SN74HC14DRG3': {'Mouser': 2447}, 'SN74HC74DRG4': {'Mouser': 5117}})

new_rows = []
for row in ws.iter_rows(min_row=6):
    mpn = row[3].value
    if not mpn:
        continue
    if mpn in SUB:
        m, n, note = SUB[mpn]
        row[2].value, row[3].value = m, n
        row[7].value = None
        row[11].value = note + ' ' + (row[11].value or '')
        mpn = n
    if mpn in ('PRPC040DAAN-RC', 'PRPC040SAAN-RC'):
        row[2].value = 'Wurth Elektronik'
        row[3].value = '61300211121'
        row[1].value = 'J10,J11,J17'
        row[4].value = 'Barrette 1x2 2,54 mm'
        row[7].value = None
        row[11].value = 'Remplace les barrettes Sullins introuvables. + 61300311121 (1x3, J13), 61300611121 (1x6, J16), 61303221121 (2x16, J5), 61302021121 (2x10, J9).'
        mpn = '61300211121'
        row[5].value = 3
        row[6].value = 4
    s = STOCK.get(mpn if mpn != 'TL3342F160QG/TR' else 'TL3342F160QG', {})
    if isinstance(s, dict) and s:
        row[9].value = ' | '.join(f'{k} {v}' for k, v in sorted(s.items(), key=lambda kv: -kv[1]))
        site = 'Mouser' if 'Mouser' in s else ('Newark' if 'Newark' in s else next(iter(s)))
        url = {'Mouser': 'https://www.mouser.com/c/?q=', 'Newark': 'https://www.newark.com/search?st=', 'TME': 'https://www.tme.eu/en/katalog/?search=', 'DigiKey': 'https://www.digikey.com/en/products/result?keywords='}.get(site, 'https://www.mouser.com/c/?q=')
        row[10].value = site
        row[10].hyperlink = url + mpn
        row[10].style = 'Hyperlink'
        if site != 'Mouser':
            row[11].value = (row[11].value or '') + f' Pas de stock Mouser : {site}.'
            for c in row:
                c.fill = PatternFill('solid', fgColor='FFF2CC')
    else:
        row[9].value = 'aucun stock distributeur approuve trouve'
        row[10].value = 'a confirmer'
        for c in row:
            c.fill = PatternFill('solid', fgColor='F8CBAD')

# lignes ajoutees pour les nouvelles references de barrettes
last = ws.max_row
extra = [('Wurth Elektronik', '61300311121', 'Barrette 1x3 2,54 mm (J13)', 'J13', 1, 2),
         ('Wurth Elektronik', '61300611121', 'Barrette 1x6 2,54 mm (J16)', 'J16', 1, 2),
         ('Wurth Elektronik', '61303221121', 'Barrette 2x16 2,54 mm (J5)', 'J5', 1, 2),
         ('Wurth Elektronik', '61302021121', 'Barrette 2x10 2,54 mm (J9)', 'J9', 1, 2),
         ('Yageo', 'RC0603FR-07464RL', 'Resistance 464 ohm 1 % 0603 (R146)', 'R146', 1, 5),
         ('Yageo', 'RC0603FR-0763K4L', 'Resistance 63,4 kohm 1 % 0603 (R83)', 'R83', 1, 5)]
for m, p, d, refs, q, o in extra:
    ws.append(['Carte - connecteurs' if p.startswith('613') else 'Carte - resistances', refs, m, p, d, q, o, None, None, '', '', ''])
    r = ws.max_row
    s = STOCK.get(p, {})
    ws.cell(r, 10).value = ' | '.join(f'{k} {v}' for k, v in sorted(s.items(), key=lambda kv: -kv[1])) or 'a confirmer'
    site = 'Mouser' if 'Mouser' in s else ('Newark' if 'Newark' in s else 'Mouser')
    ws.cell(r, 11).value = site
    ws.cell(r, 11).hyperlink = ('https://www.mouser.com/c/?q=' if site == 'Mouser' else 'https://www.newark.com/search?st=') + p
    ws.cell(r, 11).style = 'Hyperlink'

for row in ws.iter_rows(min_row=6):
    if row[3].value == 'REF3025AIDBZR':
        row[9].value = 'DigiKey 0 (3000 attendus le 5/11) | Mouser 0 | Newark 0'
        row[10].value = 'DigiKey'
        row[10].hyperlink = 'https://www.digikey.com/en/products/detail/texas-instruments/REF3025AIDBZR/1573911'
        row[10].style = 'Hyperlink'
        row[11].value = 'Brochage DBZ verifie sur la fiche REF30 SBVS032K (dec. 2025) : 1 IN, 2 OUT, 3 GND. Rupture courte, reapprovisionnement DigiKey annonce le 5/11/2026 ; a recommander a ce moment.'
        for c in row:
            c.fill = PatternFill('solid', fgColor='FFF2CC')
ws['A1'] = 'Carte de securite tFUS - nomenclature d achat (revision du 3 novembre 2026)'
ws['A2'] = ('Site principal : Mouser. Stocks releves le 3/11/2026 via oemstrade.com (a revalider a la commande sur le site du distributeur). '
            'Jaune : pas de stock Mouser, autre distributeur indique. Rouge : aucun stock trouve. Pulsar et Mini-Circuits : achat direct. '
            'Prix : colonne H a remplir au devis (les prix de la revision du 2/11 etaient ceux de DigiKey).')
ws.cell(5, 10).value = 'Stock (oemstrade 3/11/2026)'
out = R / 'fabrication/achats/BOM_achat_safety_20261103.xlsx'
wb.save(out)
print(out, ws.max_row)

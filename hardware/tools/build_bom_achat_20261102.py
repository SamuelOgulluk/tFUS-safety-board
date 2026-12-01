"""Nomenclature d'achat (DigiKey) de la carte de securite, revision du 2 novembre 2026.

Lit la BOM exportee du schema (output/review_fixes_20261102/bom_raw.csv), associe chaque ligne a une
reference fabricant commandable, ajoute le materiel hors carte, et ecrit un classeur .xlsx.
Usage : python hardware/tools/build_bom_achat_20261102.py
"""
import csv, json, math, re
from pathlib import Path
from urllib.parse import quote
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / 'output/review_fixes_20261102/bom_raw.csv'
INFO = json.loads((ROOT / 'output/review_fixes_20261102/digikey_info.json').read_text(encoding='utf8'))
OUT = ROOT / 'fabrication/achats/BOM_achat_safety_20261102.xlsx'


def dk(mpn):
    i = INFO.get(mpn, {})
    return i.get('url') or 'https://www.digikey.com/en/products/result?keywords=' + quote(mpn, safe='')


def ycode(value):
    """Code de valeur Yageo : 2.49k -> 2K49, 10k -> 10K, 100 -> 100R, 499k -> 499K."""
    mult = 'K' if value.endswith('k') else 'R'
    v = value.rstrip('k')
    return v.replace('.', mult) if '.' in v else v + mult


def resistor(value, fp, tol):
    if '1206' in fp:
        return 'Yageo', 'RC1206FR-07' + ycode(value) + 'L', f'Resistance {value} ohm 1 % 1206 (terminaison des prelevements)'
    if tol.startswith('0.1'):
        return 'Yageo', 'RT0603BRD07' + ycode(value) + 'L', f'Resistance {value} 0,1 % 25 ppm/C 0603 couche mince'
    return 'Yageo', 'RC0603FR-07' + ycode(value) + 'L', f'Resistance {value} 1 % 0603'


CAPS = {  # valeur, empreinte -> (fabricant, MPN, description)
    ('100nF', '0603'): ('Murata', 'GRM188R71H104KA93D', '100 nF 50 V X7R 10 % 0603'),
    ('1uF', '0603'): ('Murata', 'GRM188R71E105KA12D', '1 uF 25 V X7R 10 % 0603'),
    ('1nF', '0603'): ('Murata', 'GRM1885C1H102JA01D', '1 nF 50 V C0G 5 % 0603 (C0G pour toutes les positions 1 nF)'),
    ('100pF', '0603'): ('Murata', 'GRM1885C1H101JA01D', '100 pF 50 V C0G 5 % 0603'),
    ('47pF', '0603'): ('Murata', 'GRM1885C1H470JA01D', '47 pF 50 V C0G 5 % 0603'),
    ('22nF', '0603'): ('KEMET', 'C0603C223J5RACTU', '22 nF 50 V X7R 5 % 0603 (FLT4 ADL5511)'),
    ('8.2nF', '0603'): ('KEMET', 'C0603C822J5RACTU', '8,2 nF 50 V X7R 5 % 0603 (FLT3 ADL5511)'),
    ('4.7nF', '0603'): ('KEMET', 'C0603C472J5RACTU', '4,7 nF 50 V X7R 5 % 0603 (FLT2 ADL5511)'),
    ('22pF', '0603'): ('Murata', 'GRM1885C1H220JA01D', '22 pF 50 V C0G 5 % 0603 (etirement OV_TRIP)'),
    ('10nF', '0603'): ('KEMET', 'C0603C103K5RACTU', '10 nF 50 V X7R 10 % 0603'),
    ('33nF', '0603'): ('KEMET', 'C0603C333K5RACTU', '33 nF 50 V X7R 10 % 0603'),
    ('330nF', '0805'): ('KEMET', 'C0805C334K5RACTU', '330 nF 50 V X7R 10 % 0805'),
    ('2.2uF >=25V', '0805'): ('TDK', 'C2012X7R1H225K125AC', '2,2 uF 50 V X7R 0805 (entree U7, Ceff >= 1 uF sous 6,5 V)'),
    ('4.7uF >=16V', '0805'): ('TDK', 'C2012X7R1C475K125AC', '4,7 uF 16 V X7R 0805 (sortie U7)'),
    ('10uF', '1206'): ('Murata', 'GRM31CR71E106KA12L', '10 uF 25 V X7R 1206'),
    ('10uF >=25V', '1206'): ('Murata', 'GRM31CR71E106KA12L', '10 uF 25 V X7R 1206'),
    ('10uF >=16V', '1206'): ('Murata', 'GRM31CR71E106KA12L', '10 uF 25 V X7R 1206'),
}

PARTS = {  # valeur schema -> (fabricant, MPN, description)
    'UA78M33QDCYRG4Q1': ('Texas Instruments', 'UA78M33QDCYRG4Q1', 'Regulateur 3,3 V SOT-223 (remplace UA78M33QDCYRQ1 obsolete)'),
    'TPS7A2601DRVT': ('Texas Instruments', 'TPS7A2601DRVT', 'LDO 5 V, alimente en 6,5 V'),
    'LTC6993HS6-2#TRMPBF': ('Analog Devices', 'LTC6993HS6-2#TRMPBF', 'Monostable presence RF, grade H (I/C en rupture)'),
    'TPS3808G01QDBVRQ1': ('Texas Instruments', 'TPS3808G01QDBVRQ1', 'Superviseurs 5 V / logique / reference'),
    '1N4148WS': ('Diodes Inc', '1N4148WS-7-F', 'Diode roue libre bobines SSR, SOD-323'),
    'BAT54HT1G': ('onsemi', 'BAT54HT1G', 'Schottky etirement OV_TRIP, SOD-323 (BAT54WS-7-F : 44 semaines)'),
    'AO3400A': ('Alpha & Omega', 'AO3400A', 'MOSFET N commande SSR, SOT-23'),
    'UA78M33CDCYR': ('Texas Instruments', 'UA78M33CDCYR', 'Regulateur 3,3 V 500 mA SOT-223 (remplace UA78M33QDCYRQ1 obsolete)'),
    '34.81.7.005.9024': ('Finder', '34.81.7.005.9024', 'Relais statique 5 V, sortie DC 24 V (interlock Tomco / statut AWG)'),
    'TPS7A2601DRVR': ('Texas Instruments', 'TPS7A2601DRVR', 'LDO 5 V, desormais alimente en 6,5 V'),
    'ADL5511ACPZ-R7': ('Analog Devices', 'ADL5511ACPZ-R7', 'Detecteur RMS/enveloppe J1/J2'),
    'OPA810IDR': ('Texas Instruments', 'OPA810IDR', 'AOP voie rapide J1/J2 (OPA810ID n existe pas)'),
    'TLV3502AIDR': ('Texas Instruments', 'TLV3502AIDR', 'Comparateurs fenetre 4,5 ns'),
    'DAC80504RTET': ('Texas Instruments', 'DAC80504RTET', 'DAC 4 voies seuils (RTER = meme puce en grosse bobine, 26 sem.)'),
    'TPS3808G01DBVR': ('Texas Instruments', 'TPS3808G01DBVR', 'Superviseurs 5 V / logique / reference'),
    'SN74AHCT1G08DBVR': ('Texas Instruments', 'SN74AHCT1G08DBVR', 'ET GATE Tomco'),
    'MCP3208-CI/SL': ('Microchip', 'MCP3208-CI/SL', 'ADC 12 bits 8 voies'),
    'MCP6004-I/SL': ('Microchip', 'MCP6004-I/SL', 'Tampons ADC'),
    'REF3030AIDBZR': ('Texas Instruments', 'REF3030AIDBZR', 'Reference ADC 3,0 V'),
    'SN74LVC2G17DBVR': ('Texas Instruments', 'SN74LVC2G17DBVR', 'Tampons Schmitt'),
    'REF3025AIDBZR': ('Texas Instruments', 'REF3025AIDBZR', 'Reference 2,5 V (VBIAS / surveillance)'),
    'TPS3430WDRCR': ('Texas Instruments', 'TPS3430WDRCR', 'Watchdog a fenetre'),
    'LTC6993IS6-2#TRMPBF': ('Analog Devices', 'LTC6993IS6-2#TRMPBF', 'Monostable presence RF'),
    'SN74HC32DR': ('Texas Instruments', 'SN74HC32DR', 'OU logique'),
    'SN74HC14DR': ('Texas Instruments', 'SN74HC14DR', 'Inverseurs Schmitt'),
    '74LVC1G175GW': ('Nexperia', '74LVC1G175GW,125', 'Bascule ARMED'),
    'TPS3702AX33DDCR': ('Texas Instruments', 'TPS3702AX33DDCR', 'Fenetre 5 V'),
    'TPS3700DDCR': ('Texas Instruments', 'TPS3700DDCR', 'Fenetre 12 V'),
    'SN74AHCT1G14DBVR': ('Texas Instruments', 'SN74AHCT1G14DBVR', 'Validation ADL5511'),
    'CD74HC30M96': ('Texas Instruments', 'CD74HC30M96', 'NAND 8 entrees CLEAR_N'),
    'SN74HC21DR': ('Texas Instruments', 'SN74HC21DR', 'ET 4 entrees Blanking / CONFIG_OK'),
    'SN74LVC32ADR': ('Texas Instruments', 'SN74LVC32ADR', 'OU rapide sorties comparateurs'),
    'TMUX1136DGSR': ('Texas Instruments', 'TMUX1136DGSR', 'Commutateur de gamme'),
    'SN74HC74DR': ('Texas Instruments', 'SN74HC74DR', 'Memoire des gammes'),
    'SN74LVC2G86DCUR': ('Texas Instruments', 'SN74LVC2G86DCUR', 'Concordance des gammes'),
    'TSR 0.5-2465': ('TRACO Power', 'TSR 0.5-2465', 'Pre-regulateur a decoupage 12 V -> 6,5 V 0,5 A (nouveau)'),
    '74LVC1G07DBVR': ('Texas Instruments', 'SN74LVC1G07DBVR', 'Tampon drain ouvert boucle arret d urgence (nouveau)'),
    'STOP / DESARMEMENT': ('C&K', 'TL3342F160QG', 'Bouton local de desarmement (pas un arret d urgence)'),
    'ACK PHYSIQUE': ('Omron', 'B3F-1000', 'Bouton de rearmement 6x6 THT'),
}

CONN = {  # (valeur, empreinte contient) -> lignes (fabricant, MPN, description, qte par position)
    'SMA_Amphenol_132134': [('Amphenol RF', '132134', 'SMA femelle vertical, entrees prelevements J1/J2', 1)],
    'DSUB-9_Socket_Vertical': [('Wurth Elektronik', '61800929321', 'DE9 femelle vertical CI avec verrous (J3 UART 3,3 V, J8 statut AWG)', 1)],
    'PinSocket_2x19': [('Sullins', 'PPPC192LFBN-RC', 'Support femelle 2x19 2,54 mm : Nucleo CN7 (J14) et CN10 (J15)', 1)],
    'MKDS-1,5-2-5.08': [('Phoenix Contact', '1715721', 'Bornier a vis 2 points 5,08 mm, entree 12 V', 1)],
    'BNC_': [('Amphenol RF', '031-5539', 'BNC femelle vertical CI 50 ohm (J6 GATE AWG, J7 GATE Tomco)', 1)],
    'PhoenixContact_MC_1,5_2-G-3.81': [('Phoenix Contact', '1803277', 'Embase 2 points 3,81 mm arret d urgence', 1),
                                       ('Phoenix Contact', '1803578', 'Fiche 2 points 3,81 mm (cote cable)', 1)],
}


def main():
    rows = []
    for r in csv.DictReader(RAW.open(encoding='utf-8-sig')):
        ref, val, fp, tol, q = r['Reference'], r['Value'], r['Footprint'], r['Tolerance'], int(r['QUANTITY'])
        if fp.startswith(('TestPoint', 'MountingHole')):
            continue
        if fp.startswith('Resistor_SMD'):
            m, mpn, d = resistor(val, fp, tol); sec = 'Carte - resistances'
        elif fp.startswith('Capacitor_SMD'):
            size = re.search(r'C_(\d{4})_', fp).group(1)
            m, mpn, d = CAPS[(val, size)]; sec = 'Carte - condensateurs'
        elif 'PinHeader' in fp:
            n = [int(x) for x in re.search(r'PinHeader_(\d+)x(\d+)', fp).groups()]
            continue
        elif val in PARTS:
            m, mpn, d = PARTS[val]; sec = 'Carte - circuits integres et semi-conducteurs' if ref[0] in 'UQD' else 'Carte - interface operateur'
        else:
            key = next(k for k in CONN if k in fp)
            for m, mpn, d, per in CONN[key]:
                rows.append(dict(sec='Carte - connecteurs', refs=ref, q=q * per, m=m, mpn=mpn, d=d, fp=fp.split(':')[-1]))
            continue
        rows.append(dict(sec=sec, refs=ref, q=q, m=m, mpn=mpn, d=d, fp=fp.split(':')[-1]))
    # Regrouper les lignes qui partagent la meme reference fabricant
    merged = {}
    for r in rows:
        if r['mpn'] in merged:
            o = merged[r['mpn']]; o['refs'] += ',' + r['refs']; o['q'] += r['q']
        else:
            merged[r['mpn']] = dict(r)
    rows = list(merged.values())
    rows.append(dict(sec='Carte - connecteurs', refs='J5,J9', q=1, m='Sullins', mpn='PRPC040DAAN-RC',
                     d='Barrette male 2x40 secable 2,54 mm, a couper en 2x16 (J5) et 2x10 (J9)', fp='PinHeader 2,54 mm'))
    rows.append(dict(sec='Carte - connecteurs', refs='J10,J11,J13,J16,J17', q=1, m='Sullins', mpn='PRPC040SAAN-RC',
                     d='Barrette male 1x40 secable 2,54 mm, a couper : 1x02 x3, 1x03, 1x06 (15 broches)', fp='PinHeader 2,54 mm'))
    rows += [dict(sec='Hors carte', refs='', m=m, mpn=mpn, d=d, q=q, fp='') for m, mpn, d, q in INFO['_offboard']]
    order = ['Carte - circuits integres et semi-conducteurs', 'Carte - connecteurs', 'Carte - interface operateur',
             'Carte - resistances', 'Carte - condensateurs', 'Hors carte']
    rows.sort(key=lambda r: (order.index(r['sec']), r['refs'].split(',')[0][:1], r['mpn']))
    for r in rows:
        i = INFO.get(r['mpn'], {})
        if 'mpn' in i: r['mpn_order'] = i['mpn']
        r['q_order'] = r['q'] if r['sec'] == 'Hors carte' else (r['q'] + (5 if r['sec'].endswith(('resistances', 'condensateurs')) else 1))
    write(rows)


def write(rows):
    wb = Workbook(); ws = wb.active; ws.title = 'BOM achat'
    F = 'Arial'; thin = Side(style='thin', color='BFBFBF')
    ws['A1'] = 'Carte de securite tFUS - nomenclature d achat (revision schema du 2 novembre 2026)'
    ws['A1'].font = Font(name=F, bold=True, size=13)
    ws['A2'] = ('Distributeur unique : DigiKey (stocks et prix releves le 2/11/2026, a revalider a la commande). '
                'Exception : coupleur Pulsar C40-112-481/5N, achete chez Pulsar (devis recu). '
                'Qte a commander = qte carte + marge (5 pour les passifs, 1 pour les CI). Colonne G modifiable.')
    ws['A2'].font = Font(name=F, size=9, italic=True); ws.merge_cells('A2:L2'); ws['A2'].alignment = Alignment(wrap_text=True)
    ws.row_dimensions[2].height = 30
    head = ['Section', 'References', 'Fabricant', 'Reference fabricant', 'Description', 'Qte carte', 'Qte a commander',
            'Prix unitaire (USD)', 'Total (USD)', 'Stock DigiKey', 'Lien', 'Notes / empreinte']
    hr = 4
    for c, h in enumerate(head, 1):
        x = ws.cell(hr, c, h); x.font = Font(name=F, bold=True, color='FFFFFF'); x.fill = PatternFill('solid', fgColor='1F4E78')
        x.alignment = Alignment(wrap_text=True, vertical='center')
    r0 = hr + 1
    for n, r in enumerate(rows):
        i = INFO.get(r['mpn'], {}); row = r0 + n
        mpn = r.get('mpn_order', r['mpn'])
        url = i.get('url') or (dk(mpn) if r['sec'] != 'Hors carte' or i.get('digikey', True) else '')
        vals = [r['sec'], r['refs'].replace(',', ', '), i.get('maker', r['m']), mpn, i.get('desc', r['d']), r['q'], r['q_order'],
                i.get('price'), f'=IF(H{row}="","",G{row}*H{row})', i.get('stock', ''), url,
                '; '.join(x for x in (i.get('note', ''), r['fp']) if x)]
        for c, v in enumerate(vals, 1):
            x = ws.cell(row, c, v); x.font = Font(name=F, size=9); x.border = Border(top=thin, bottom=thin)
            x.alignment = Alignment(wrap_text=c in (2, 5, 12), vertical='top')
        ws.cell(row, 7).font = Font(name=F, size=9, color='0000FF')
        ws.cell(row, 8).number_format = '$#,##0.00'; ws.cell(row, 9).number_format = '$#,##0.00'
        if url:
            ws.cell(row, 11).hyperlink = url; ws.cell(row, 11).value = 'DigiKey' if 'digikey' in url else 'Fabricant'
            ws.cell(row, 11).font = Font(name=F, size=9, color='0563C1', underline='single')
        if i.get('warn'):
            for c in range(1, 13): ws.cell(row, c).fill = PatternFill('solid', fgColor='FFF2CC')
    last = r0 + len(rows) - 1
    t = Table(displayName='BOM', ref=f'A{hr}:L{last}')
    t.tableStyleInfo = TableStyleInfo(name='TableStyleLight1', showRowStripes=False); ws.add_table(t)
    ws.cell(last + 2, 8, 'Total estime').font = Font(name=F, bold=True)
    ws.cell(last + 2, 9, f'=SUM(I{r0}:I{last})').font = Font(name=F, bold=True); ws.cell(last + 2, 9).number_format = '$#,##0.00'
    ws.cell(last + 3, 1, 'Fond jaune : ligne a verifier (rupture, delai, ou choix a confirmer). Prix vides : non releves, total partiel.').font = Font(name=F, size=9, italic=True)
    for c, w in enumerate([22, 26, 16, 24, 48, 8, 9, 11, 11, 12, 10, 52], 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.freeze_panes = f'E{r0}'
    OUT.parent.mkdir(parents=True, exist_ok=True); wb.save(OUT); print(OUT, len(rows), 'lignes')


main()

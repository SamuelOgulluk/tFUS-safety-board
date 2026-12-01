"""Build the hierarchical viewer from functional drawings and active requirements."""
from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[2]
NS = {'x': 'http://schematics.openxmlformats.org/spreadsheetml/2006/main'}

def remove_page_references(value):
    if isinstance(value, list): return [remove_page_references(v) for v in value]
    if isinstance(value, dict): return {k: remove_page_references(v) for k, v in value.items()}
    if not isinstance(value, str): return value
    labels = {2: 'Safety1', 3: 'RF section', 4: 'measurement circuits', 5: 'trip circuits',
              6: 'shutdown circuit', 7: 'gate-driver circuits', 8: 'threshold circuits',
              9: 'shared knobs', 10: 'local shutdown circuit', 11: 'PC supervision'}
    value = re.sub(r'\bPages?\s+(\d+)\s*/\s*(\d+)',
                   lambda m: labels.get(int(m[1]), 'circuit') + ' / ' + labels.get(int(m[2]), 'circuit'), value, flags=re.I)
    return re.sub(r'\bPage\s+(\d+)', lambda m: labels.get(int(m[1]), 'circuit'), value, flags=re.I)

def requirements(filename):
    with zipfile.ZipFile(ROOT / filename) as z:
        sheet = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        strings = []
        if 'xl/sharedStrings.xml' in z.namelist():
            strings = [''.join(si.itertext()) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        groups = []
        for row in sheet.findall('x:sheetData/x:row', NS)[1:]:
            values = {}
            for c in row.findall('x:c', NS):
                value = c.findtext('x:v', '', NS)
                if c.get('t') == 's': value = strings[int(value)]
                if c.get('t') == 'inlineStr': value = ''.join(c.find('x:is', NS).itertext())
                values[c.get('r').rstrip('0123456789')] = value
            if values.get('B'):
                groups.append({'area': values.get('A', ''), 'name': values['B'], 'reference': values.get('C', ''), 'requirements': []})
            if values.get('D') and groups: groups[-1]['requirements'].append(values['D'])
        return groups

def build_explorer(pages, output):
    data = {'pages': [{'title': title, 'svg': svg, 'notes': notes, 'name': name} for title, svg, notes, name in pages],
            'hardware': requirements(max((p for p in [ROOT/'materiel.xlsx',ROOT/'materiel-updated.xlsx'] if p.exists()), key=lambda p:p.stat().st_mtime).name),
            'integration': requirements('integration.xlsx')}
    template = Path(__file__).with_name('safety_explorer.html').read_text(encoding='utf-8')
    payload = json.dumps(remove_page_references(data), ensure_ascii=False).replace('</', '<\\/')
    output.write_text(template.replace('__EXPLORER_DATA__', payload), encoding='utf-8')

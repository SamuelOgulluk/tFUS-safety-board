#!/bin/bash
# Regenere fabrication/fabrication (Gerbers, percages, BOM, placement, documentation, DRC, manifeste, zip).
# Usage depuis la racine du projet, KiCad ferme : bash hardware/tools/fabrication_package_20261130.sh
set -e
K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
PCB=hardware/board_safety/board_safety.kicad_pcb
SCH=hardware/board_safety/board_safety.kicad_sch
O=fabrication/fabrication
DRC_REPORT=$(mktemp)
trap 'rm -f "$DRC_REPORT"' EXIT
"$K" pcb drc --schematic-parity --refill-zones --severity-all --exit-code-violations --format report -o "$DRC_REPORT" $PCB > /dev/null
rm -rf $O
G=$O/01_Gerbers_and_drill
D=$O/04_Documentation
mkdir -p $G $O/02_BOM $O/03_Assembly $D
cp "$DRC_REPORT" $D/DRC_report.rpt
"$K" pcb export gerbers --check-zones --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts -o $G/ $PCB > /dev/null
"$K" pcb export drill --format excellon --drill-origin absolute --excellon-units mm --excellon-separate-th --generate-map --map-format pdf -o $G/ $PCB > /dev/null
"$K" pcb export ipcd356 -o $G/board_safety_netlist.ipc $PCB > /dev/null
"$K" pcb export pos --format csv --units mm --side front --smd-only --exclude-dnp -o $O/03_Assembly/pos_raw.csv $PCB > /dev/null
cp fabrication/purchasing/BOM_SMD.csv $O/02_BOM/BOM_SMD.csv
cp fabrication/purchasing/BOM_THT.csv $O/02_BOM/BOM_THT.csv
# Pieces non montees : source maintenue a la main (le dossier du paquet est supprime au debut du script).
cp fabrication/purchasing/DNP_optional_parts.csv $O/02_BOM/DNP_optional_parts.csv
for l in "F.Cu:Layer1_top_copper" "In1.Cu:Layer2_inner_signals" "In2.Cu:Layer3_supply_planes" "B.Cu:Layer4_GND_plane"; do
  "$K" pcb export pdf --check-zones --layers ${l%%:*},F.Silkscreen,Edge.Cuts --mode-single -o $D/${l##*:}.pdf $PCB > /dev/null
done
"$K" pcb export pdf --layers F.Fab,F.Silkscreen,Edge.Cuts --mode-single -o $O/03_Assembly/Assembly_drawing_top.pdf $PCB > /dev/null
"$K" sch export pdf -o $D/Schematic_all_sheets.pdf $SCH > /dev/null
"$K" pcb render --side top --width 2400 --height 1300 --quality high -o $D/3D_top.png $PCB > /dev/null
"$K" pcb render --side bottom --width 2400 --height 1300 --quality high -o $D/3D_bottom.png $PCB > /dev/null
python - <<'EOF'
import csv, os, hashlib, zipfile
import openpyxl
O = 'fabrication/fabrication/'
raw = O + '03_Assembly/pos_raw.csv'
rows = list(csv.DictReader(open(raw, encoding='utf8')))
smd = {x.strip() for r in csv.DictReader(open(O + '02_BOM/BOM_SMD.csv', encoding='utf-8-sig'), delimiter=',') for x in r['Reference designators'].split(',')}
rows = [r for r in rows if r['Ref'] in smd]
assert len(rows) == len(smd), sorted(smd - {r['Ref'] for r in rows})
with open(O + '03_Assembly/pick_and_place_SMD.csv', 'w', encoding='utf8', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Designator', 'Val', 'Package', 'Mid X', 'Mid Y', 'Rotation', 'Layer'])
    for r in rows:
        w.writerow([r['Ref'], r['Val'], r['Package'], '%.6fmm' % float(r['PosX']), '%.6fmm' % float(r['PosY']), '%.6f' % float(r['Rot']), r['Side'].capitalize()])
os.remove(raw)
wb = openpyxl.Workbook()
ws = wb.active
ws.title = 'BOM_SMD'
for row in csv.reader(open(O + '02_BOM/BOM_SMD.csv', encoding='utf-8-sig')):
    ws.append(row)
for col, wd in zip('ABCDEFGH', (6, 60, 6, 18, 26, 44, 12, 8)):
    ws.column_dimensions[col].width = wd
wb.save(O + '02_BOM/BOM_SMD.xlsx')
files = [os.path.join(d, fn) for d, _, fs in os.walk(O) for fn in fs]
lines = ['%s *./%s' % (hashlib.md5(open(p, 'rb').read()).hexdigest(), os.path.relpath(p, O).replace(os.sep, '/')) for p in files]
open(O + 'MANIFEST_md5.txt', 'w', newline='\n').write('\n'.join(sorted(lines, key=lambda s: s.split('*')[1])) + '\n')
with zipfile.ZipFile('fabrication/fabrication.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for p in files + [O + 'MANIFEST_md5.txt']:
        z.write(p, 'fabrication/' + os.path.relpath(p, O).replace(os.sep, '/'))
print('components placed:', len(rows), '- files:', len(files) + 1)
EOF
grep "Found" $D/DRC_report.rpt

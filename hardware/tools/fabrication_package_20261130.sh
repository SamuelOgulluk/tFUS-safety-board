#!/bin/bash
# Regenere les fichiers de fabrication a partir du PCB : gerbers.zip, pick_and_place.csv, assembly_drawing.pdf et
# reference/. fabrication/BOM.csv (nomenclature unique) et fabrication/purchasing sont tenus a la main.
# Usage depuis la racine du projet, KiCad ferme : bash hardware/tools/fabrication_package_20261130.sh
set -e
K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
PCB=hardware/board_safety/board_safety.kicad_pcb
SCH=hardware/board_safety/board_safety.kicad_sch
F=fabrication
R=$F/reference
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/gerbers" "$TMP/ref"
"$K" pcb drc --schematic-parity --refill-zones --severity-all --exit-code-violations --format report -o "$TMP/ref/drc_report.rpt" $PCB > /dev/null
"$K" pcb export gerbers --check-zones --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts -o "$TMP/gerbers/" $PCB > /dev/null
"$K" pcb export drill --format excellon --drill-origin absolute --excellon-units mm --excellon-separate-th --generate-map --map-format pdf -o "$TMP/gerbers/" $PCB > /dev/null
mv "$TMP"/gerbers/*.pdf "$TMP/ref/"
"$K" pcb export ipcd356 -o "$TMP/ref/netlist.ipc" $PCB > /dev/null
"$K" pcb export pos --format csv --units mm --side both --exclude-dnp -o "$TMP/pos.csv" $PCB > /dev/null
for l in "F.Cu:layer1_top_copper" "In1.Cu:layer2_inner_signals" "In2.Cu:layer3_supply_planes" "B.Cu:layer4_ground_plane"; do
  "$K" pcb export pdf --check-zones --layers ${l%%:*},F.Silkscreen,Edge.Cuts --mode-single -o "$TMP/ref/${l##*:}.pdf" $PCB > /dev/null
done
"$K" sch export pdf -o "$TMP/ref/schematic.pdf" $SCH > /dev/null
"$K" pcb render --side top --width 2400 --height 1300 --quality high -o "$TMP/ref/3d_top.png" $PCB > /dev/null
"$K" pcb render --side bottom --width 2400 --height 1300 --quality high -o "$TMP/ref/3d_bottom.png" $PCB > /dev/null
TMPW=$(cygpath -m "$TMP") python - <<'PYEOF'
import csv, os, zipfile
T = os.environ['TMPW'] + '/'
F = 'fabrication/'
bom = {x.strip() for r in csv.DictReader(open(F + 'BOM.csv', encoding='utf-8-sig')) for x in r['Designator'].split(',')}
parts = [r for r in csv.DictReader(open(T + 'pos.csv', encoding='utf8')) if r['Ref'] in bom]
assert len(parts) == len(bom), sorted(bom - {r['Ref'] for r in parts})
# En-tete attendu par les assembleurs.
with open(F + 'pick_and_place.csv', 'w', encoding='utf8', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Designator', 'Val', 'Package', 'Mid X', 'Mid Y', 'Rotation', 'Layer'])
    for r in parts:
        w.writerow([r['Ref'], r['Val'], r['Package'], '%.6fmm' % float(r['PosX']), '%.6fmm' % float(r['PosY']), '%.6f' % float(r['Rot']), r['Side'].capitalize()])
with zipfile.ZipFile(F + 'gerbers.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for fn in sorted(os.listdir(T + 'gerbers')):
        z.write(T + 'gerbers/' + fn, fn)
    print('components placed:', len(parts), '- files in gerbers.zip:', len(z.namelist()))
PYEOF
python hardware/tools/assembly_drawing.py
rm -rf $R
cp -r "$TMP/ref" $R
grep "Found" $R/drc_report.rpt

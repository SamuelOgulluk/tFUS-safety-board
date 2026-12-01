"""Local, reviewable corrections identified during the 2026-10-23 audit."""
from pathlib import Path
import shutil, sys, json
from kicad_edit import parse, kids, get, prop, out, Q

base = Path(__file__).resolve().parents[2]
backup = base / 'tmp/before_medical_audit_20261023'
backup.mkdir(exist_ok=True)
for folder in ['board_safety', 'docs', 'output/budget']:
    dest = backup / folder
    if not dest.exists():
        shutil.copytree(base / folder, dest)
change_path = base / 'tmp/medical_audit_local_changes.json'
changes = json.loads(change_path.read_text(encoding='utf8')) if change_path.exists() else []
for path in sorted((base / 'hardware/board_safety').glob('*.kicad_sch')):
    if path.name == 'support_nucleo.kicad_sch':
        continue
    root = parse(path.read_text(encoding='utf8'))
    modified = False
    for s in kids(root, 'symbol'):
        ref = str(prop(s, 'Reference')[2])
        if ref in ['C32', 'C33', 'C34']:
            p = prop(s, 'Footprint')
            new = 'Capacitor_SMD:C_0603_1608Metric'
        elif ref in ['R56', 'R57']:
            p = prop(s, 'Value')
            new = '10k'
        else:
            continue
        if str(p[2]) != new:
            changes.append(dict(ref=ref, field=str(p[1]), before=str(p[2]), after=new))
            p[2] = Q(new)
            modified = True
    if path.name == 'rms_measurement.kicad_sch':
        uuids = {'29de0c8c-af90-4201-8661-6cd1723d29b6', '10650836-9174-41e7-971f-680c62c7fa34'}
        for item in list(root):
            if isinstance(item, list) and get(item, 'uuid') and str(get(item, 'uuid')[1]) in uuids:
                assert item[0] in ['global_label', 'label']
                changes.append(dict(removed_dangling_label=str(item[1])))
                root.remove(item)
                modified = True
    if modified:
        path.write_text(out(root) + '\n', encoding='utf8')
(base / 'tmp/medical_audit_local_changes.json').write_text(json.dumps(changes, indent=2), encoding='utf8')
print(json.dumps(changes, indent=2))

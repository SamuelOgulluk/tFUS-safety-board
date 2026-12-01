"""Remplacements de pieces en rupture (verifies sur oemstrade/Mouser le 3/11/2026). Valeur seulement : empreintes et brochages inchanges.
Usage : python hardware/tools/fourth_pass_20261103.py <dossier>"""
import sys, glob
from pathlib import Path

D = Path(sys.argv[1])
CH = {'D3': ('BAT54HT1G', 'BAT54WS-G3-18'), 'Q1': ('AO3400A', 'DMN3404L-7'),
      'U58': ('74LVC1G175GW', 'SN74LVC1G175DCKR'), 'U1': ('UA78M33QDCYRG4Q1', 'UA78M33CDCYR')}
done = set()
for f in glob.glob(str(D / '*.kicad_sch')):
    p = Path(f)
    lines = p.read_text(encoding='utf8').split('\n')
    ch = False
    for ref, (old, new) in CH.items():
        for i, l in enumerate(lines):
            if l.strip() == f'(property "Reference" "{ref}"':
                j = next(k for k in range(i, i + 40) if lines[k].strip().startswith('(property "Value"'))
                assert f'"Value" "{old}"' in lines[j], (ref, lines[j])
                lines[j] = lines[j].replace(f'"Value" "{old}"', f'"Value" "{new}"')
                done.add(ref)
                ch = True
    if ch:
        p.write_text('\n'.join(lines), encoding='utf8')
print(sorted(done))
assert done == set(CH)

"""Deuxieme passe apres simulation LTspice de l'etirement OV_TRIP (hardware/simulation/ltspice/ov_trip_20261102).

C165 47 pF -> 22 pF et R164 22 k -> 47 k : tenue des impulsions de 2 ns (pic >= 2,6 V pour une sortie LVC32 a 3,0 V,
maintien 0,6-0,95 us au-dessus de 1,2 V). D3 BAT54WS-7-F (44 semaines) -> BAT54HT1G (SOD-323, meme brochage).
Usage : python hardware/tools/second_pass_20261102.py <dossier>
"""
import sys
from pathlib import Path

D = Path(sys.argv[1])
p = D / 'interverrouillage.kicad_sch'
lines = p.read_text(encoding='utf8').split('\n')
for ref, old, new in (('C165', '47pF', '22pF'), ('R164', '22k', '47k'), ('D3', 'BAT54WS', 'BAT54HT1G')):
    hit = [i for i, l in enumerate(lines) if f'"Reference" "{ref}"' in l and l.lstrip().startswith('(symbol')]
    assert len(hit) == 1, (ref, hit)
    assert f'"Value" "{old}"' in lines[hit[0]], (ref, old)
    lines[hit[0]] = lines[hit[0]].replace(f'"Value" "{old}"', f'"Value" "{new}"')
p.write_text('\n'.join(lines), encoding='utf8')
print('ok')

"""Pont de sortie des ADL5511 : R1/R2 10 k -> 4,99 k (alpha 2/3 -> 0,80).

La fiche ADL5511 rev. E donne VRMS = 0-3,8 V nominal (pente 2 V/V). Avec 20 k en bas, alpha = 0,80 ramene
3,8 V a 3,0 V = pleine echelle du MCP3208 (REF3030 3,0 V) : toute l'excursion est utilisee (gain de resolution x1,2)
et le tampon MCP6004 (3,3 V) n'est jamais depasse. 4,99 k 0,1 % existe deja dans la nomenclature (R76, R79).
Usage : python hardware/tools/third_pass_20261102.py <dossier>
"""
import sys, re
from pathlib import Path

p = Path(sys.argv[1]) / 'mesures_rms.kicad_sch'
s = p.read_text(encoding='utf8')
for ref in ('R1', 'R2'):
    i = s.index(f'(property "Reference" "{ref}"')
    a = s.rfind('\n\t(symbol\n', 0, i); b = s.index('\n\t)\n', i)
    blk = s[a:b]
    assert '(property "Value" "10k"' in blk, ref
    s = s[:a] + blk.replace('(property "Value" "10k"', '(property "Value" "4.99k"', 1) + s[b:]
p.write_text(s, encoding='utf8'); print('ok')

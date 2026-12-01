"""Escapes bare underscores inside net{...} arguments of the generated and static TeX files."""
import re, glob, sys

BS = chr(92)
pat = re.compile(re.escape(BS + 'net{') + r'([^{}]*)\}')


def fix(m):
    inner = re.sub(r'(?<!\\)_', lambda _: BS + '_', m.group(1))
    return BS + 'net{' + inner + '}'


for f in glob.glob('documentation/board_documentation/generated/*.tex') + glob.glob('documentation/board_documentation/chapters/*.tex'):
    t = open(f, encoding='utf8').read()
    u = pat.sub(fix, t)
    if u != t:
        open(f, 'w', encoding='utf8').write(u)
        print('fixed', f)

"""BOM corrections found by the documentation review: U95/U96 part number (XOR 74LVC1G86), R176/R180/R188 (10 k, not the 100 k part),
R174 tolerance (5 %). Run from the project root."""
import csv, io, re

A = 'fabrication/purchasing/'
ALL = A + 'BOM_board_all_2026-11-24.csv'
SMD = A + 'BOM_SMD_2026-11-24.csv'


def nat(r):
    m = re.match(r'([A-Z]+)(\d+)', r)
    return (m.group(1), int(m.group(2)))


# ---- BOM_board_all (semicolon separated, no quoting)
raw = open(ALL, encoding='utf-8-sig').read()
lines = raw.split('\n')
r178 = next(l for l in lines if l.startswith('R178;')).split(';')
for i, l in enumerate(lines):
    f = l.split(';')
    if f[0] in ('U95', 'U96'):
        f[3] = 'SN74LVC1G86DBVR'
        lines[i] = ';'.join(f)
    if f[0] in ('R176', 'R180', 'R188'):
        f[3], f[4] = r178[3], r178[4]
        lines[i] = ';'.join(f)
    if f[0] == 'R174':
        f[1] = '4.7R 2W 5%'
        lines[i] = ';'.join(f)
open(ALL, 'w', encoding='utf-8-sig', newline='').write('\n'.join(lines))
print('R178 part:', r178[3], r178[4])

# ---- BOM_SMD (grouped, comma separated, quoted)
raw = open(SMD, encoding='utf-8-sig').read()
rows = list(csv.reader(io.StringIO(raw)))
hdr, body = rows[0], rows[1:]
for row in body:
    refs = [x.strip() for x in row[1].split(',')]
    if 'U95' in refs:
        row[4] = 'SN74LVC1G86DBVR'
        row[5] = 'Single 2-input XOR gate'
# move R176, R180, R188 to the group of R178
move = ['R176', 'R180', 'R188']
dst = next(r for r in body if 'R178' in [x.strip() for x in r[1].split(',')])
for row in body:
    refs = [x.strip() for x in row[1].split(',')]
    if any(m in refs for m in move) and row is not dst:
        refs = [x for x in refs if x not in move]
        row[1] = ', '.join(refs)
        row[2] = str(len(refs))
d = [x.strip() for x in dst[1].split(',')] + move
d = sorted(set(d), key=nat)
dst[1] = ', '.join(d)
dst[2] = str(len(d))
out = io.StringIO()
w = csv.writer(out, lineterminator='\n')
w.writerow(hdr)
for row in body:
    w.writerow(row)
open(SMD, 'w', encoding='utf-8-sig', newline='').write(out.getvalue())
print('SMD rows', len(body), 'dst', dst[4], dst[2])

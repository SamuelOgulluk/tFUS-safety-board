"""Post-processing: adds full grid lines to every tabular/longtable of the generated and static TeX files, crops the title image.
Run from the project root after gen_tables.py / gen_tex.py / fix_net.py."""
import re, glob
from PIL import Image, ImageChops

BS = chr(92)
ENV = re.compile(r'(' + re.escape(BS) + r'begin\{(?:tabular|longtable)\})\{((?:[^{}]|\{[^{}]*\})*)\}(.*?)(' + re.escape(BS) + r'end\{(?:tabular|longtable)\})', re.S)
COL = re.compile(r'[lcr]|[Lp]\{[^}]*\}')


def grid(m):
    if m.group(2).startswith('|') or '>{' in m.group(2):
        return m.group(0)
    cols = COL.findall(m.group(2))
    spec = '|' + '|'.join(cols) + '|'
    body = m.group(3)
    lines = body.split('\n')
    out = []
    for i, ln in enumerate(lines):
        out.append(ln)
        s = ln.rstrip()
        if s.endswith(BS + BS):
            nxt = next((x.strip() for x in lines[i + 1:] if x.strip()), '')
            if not nxt.startswith((BS + 'bottomrule', BS + 'midrule', BS + 'hline', BS + 'end')):
                out[-1] = s + ' ' + BS + 'hline'
    body = '\n'.join(out)
    return m.group(1) + '{' + spec + '}' + body + m.group(4)


files = glob.glob('documentation/board_documentation/chapters/*.tex') + glob.glob('documentation/board_documentation/generated/*.tex') + glob.glob('documentation/board_documentation/tables/*.tex')
for f in files:
    t = open(f, encoding='utf8').read()
    u = ENV.sub(grid, t)
    if u != t:
        open(f, 'w', encoding='utf8').write(u)

im = Image.open('documentation/board_documentation/figures/pcb3d_top.png').convert('RGBA')
bb = im.getchannel('A').getbbox()
im = im.crop(bb)
bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
bg.alpha_composite(im)
bg.convert('RGB').save('documentation/board_documentation/figures/pcb3d_top_crop.png')
print('grid ok', bb)

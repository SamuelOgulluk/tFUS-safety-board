"""English top-view plan of the enclosure with labelled inputs/outputs.
Usage: python plan_en.py <stl_dir> <out.png>   (reads <stl_dir>/plan.json and pcb.json)"""
import json, sys, os
from PIL import Image, ImageDraw, ImageFont

d, out = sys.argv[1], sys.argv[2]
P = json.load(open(d + '/plan.json'))
pcb = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pcb.json')))
C = {c['ref']: c for c in pcb['comps']}
S = 4.2
X0, Y0, X1, Y1 = -80.0, -68.0, 372.0, 228.0
W, H = int((X1 - X0) * S), int((Y1 - Y0) * S)
im = Image.new('RGB', (W, H), 'white')
g = ImageDraw.Draw(im)
f = ImageFont.truetype('arial.ttf', 15)
fb = ImageFont.truetype('arialbd.ttf', 15)
X = lambda x: (x - X0) * S
Y = lambda y: (y - Y0) * S


def rect(r, **k):
    g.rectangle([X(r[0]), Y(r[1]), X(r[2]), Y(r[3])], **k)


for r in P['outer']:
    rect(r, fill=(120, 126, 138))
for r in P['inner']:
    rect(r, fill=(250, 250, 252))
b = P['board']
rect([b['x0'], b['y0'], b['x1'], b['y1']], outline=(20, 130, 60), width=2, fill=(226, 240, 228))
for c in P['comps']:
    rect(c[:4], fill=(244, 205, 160) if c[4] < 17 else (235, 140, 110), outline=(190, 120, 70))
for v in P['floorVents']:
    rect([v[0] - v[2] / 2, v[1] - v[3] / 2, v[0] + v[2] / 2, v[1] + v[3] / 2], outline=(70, 70, 200))
for v in P['lidVentsA'] + P['lidVentsB']:
    rect([v[0] - v[2] / 2 - 0.4, v[1] - v[3] / 2 - 0.4, v[0] + v[2] / 2 + 0.4, v[1] + v[3] / 2 + 0.4], outline=(200, 60, 60))
for x, y in P['posts']:
    g.ellipse([X(x) - 17, Y(y) - 17, X(x) + 17, Y(y) + 17], outline=(0, 0, 0), width=2)
for p_ in P['inPosts']:
    g.ellipse([X(p_['cx']) - 14, Y(p_['cy']) - 14, X(p_['cx']) + 14, Y(p_['cy']) + 14], outline=(255, 255, 255), width=2, fill=(60, 60, 70))
# horizontal BNC barrels (north wall J6 J7 J21 J22 J23, west wall J24)
for r in ('J6', 'J7', 'J21', 'J22', 'J23'):
    c = C[r]
    rect([c['x'] - 6.4, c['y0'] - 1, c['x'] + 6.4, c['y1']], outline=(0, 60, 200), width=2)
c = C['J25']
rect([c['x'] - 6.4, c['y0'], c['x'] + 6.4, c['y1'] + 1], outline=(0, 60, 200), width=2)
c = C['J24']
rect([c['x0'] - 1, c['y'] - 6.4, c['x1'], c['y'] + 6.4], outline=(0, 60, 200), width=2)
for s in P['sw']:
    if s['name'] == 'power':   # rocker: rectangular cut-out 13.2 x 19.4 mm (x, y)
        rect([s['cx'] - 6.6, s['cy'] - 9.7, s['cx'] + 6.6, s['cy'] + 9.7], outline=(200, 0, 0), width=3)
        continue
    r = s['hole'] / 2 * S
    g.ellipse([X(s['cx']) - r, Y(s['cy']) - r, X(s['cx']) + r, Y(s['cy']) + r], outline=(200, 0, 0), width=3)
# USB window in the lid
UW = [104, 58, 130, 80]
rect(UW, outline=(130, 0, 160), width=3)


def label(text, x, y, anchor, color=(20, 20, 20), bold=True):
    """anchor: 'N' text above (rotated 90), 'S' below (rotated 90), 'W' left, 'E' right. (x, y) = point on the wall/edge."""
    fnt = fb if bold else f
    tw = int(g.textlength(text, font=fnt)) + 6
    th = 20
    t = Image.new('RGBA', (tw, th), (255, 255, 255, 0))
    ImageDraw.Draw(t).text((3, 1), text, fill=color, font=fnt)
    px, py = X(x), Y(y)
    if anchor == 'N':
        t = t.rotate(90, expand=True)
        g.line([px, py, px, py - 14], fill=color, width=2)
        im.paste(t, (int(px - th / 2), int(py - 14 - t.size[1])), t)
    elif anchor == 'S':
        t = t.rotate(-90, expand=True)
        g.line([px, py, px, py + 14], fill=color, width=2)
        im.paste(t, (int(px - th / 2), int(py + 14)), t)
    elif anchor == 'W':
        g.line([px, py, px - 14, py], fill=color, width=2)
        im.paste(t, (int(px - 14 - tw), int(py - th / 2)), t)
    else:
        g.line([px, py, px + 14, py], fill=color, width=2)
        im.paste(t, (int(px + 14), int(py - th / 2)), t)


top = P['outer'][0][1]
bot = P['outer'][0][3]
left = P['outer'][0][0]
right = P['outer'][0][2]
label('J6  GATE IN (from generator)', C['J6']['x'], top, 'N')
label('J7  GATE OUT (to amplifier)', C['J7']['x'], top, 'N')
label('J22  TO TRANSDUCER', C['J22']['x'], top, 'N')
label('J21  FROM AMPLIFIER', C['J21']['x'], top, 'N')
label('J23  DUMMY LOAD', C['J23']['x'], top, 'N')
label('J24  MRI TR INPUT', left, C['J24']['y'], 'W')
label('J1  RF SAMPLE FORWARD', left, (C['J1']['y0'] + C['J1']['y1']) / 2, 'W')
label('J2  RF SAMPLE REVERSE', left, (C['J2']['y0'] + C['J2']['y1']) / 2, 'W')
label('J29  12 V INPUT', C['J29']['x'], bot, 'S')
label('J27  E-STOP LOOP 1', C['J27']['x0'] + 9.25, bot, 'S')
label('J28  E-STOP LOOP 2', C['J28']['x0'] + 9.25, bot, 'S')
label('J25  CONTACTOR OUTPUT', C['J25']['x'], bot, 'S')
label('TO AMPLIFIER: SHUTDOWN (J13)', C['J13']['x0'] + 4.5, bot, 'S')
label('USB (Nucleo)', UW[0] + 13, UW[1], 'N', color=(110, 0, 140))
names = {'ESTOP': 'EMERGENCY STOP', 'power': 'POWER', 'ARM': 'ARM', 'STOP': 'STOP'}
for s in P['sw']:
    label(names[s['name']], s['cx'] + s['hole'] / 2 + 0.5, s['cy'], 'E', color=(160, 0, 0))
leds = [C[r] for r in ('D14', 'D15', 'D16', 'D17')]
lx = sum((c['x0'] + c['x1']) / 2 for c in leds) / 4
lx2 = C['J13']['x0'] + 4.5 - 22   # label moved left of the SHUTDOWN label to avoid overlap
g.line([X(lx), Y(max(c['y1'] for c in leds) + 1), X(lx2), Y(bot)], fill=(0, 90, 40), width=2)
label('STATUS LEDs (OK / ERR / ARM / RF)', lx2, bot, 'S', color=(0, 90, 40))
im.save(out)
print('ok', im.size)

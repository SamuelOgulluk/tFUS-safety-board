import json, sys
from PIL import Image, ImageDraw, ImageFont
d = sys.argv[1]
P = json.load(open(d + '/plan.json'))
S = 4.6
X0, Y0 = 0, 0
W, H = int(325 * S), int(212 * S)
im = Image.new('RGB', (W, H + 70), 'white')
g = ImageDraw.Draw(im)
try:
    f = ImageFont.truetype('arial.ttf', 12); fb = ImageFont.truetype('arialbd.ttf', 14)
except Exception:
    f = fb = ImageFont.load_default()
X = lambda x: (x - X0) * S
Y = lambda y: (y - Y0) * S
def rect(r, **k): g.rectangle([X(r[0]), Y(r[1]), X(r[2]), Y(r[3])], **k)
for r in P['outer']: rect(r, fill=(120, 126, 138))
for l in P['lugs']: rect(l['box'], fill=(120, 126, 138))
for r in P['inner']: rect(r, fill=(250, 250, 252))
b = P['board']
rect([b['x0'], b['y0'], b['x1'], b['y1']], outline=(20, 130, 60), width=2, fill=(226, 240, 228))
if P.get('tab'):
    t_ = P['tab']; rect([t_['x0'], t_['y0'] - 0.3, t_['x1'], t_['y1']], outline=(20, 130, 60), width=2, fill=(226, 240, 228))
    g.text((X(t_['x0']) + 6, Y(t_['y1']) - 16), 'languette : voyants (U107, J26)', fill=(0, 100, 40), font=f)
for c in P['comps']:
    rect(c[:4], fill=(244, 205, 160) if c[4] < 17 else (235, 140, 110), outline=(190, 120, 70))
for l in P['lugs']:
    g.ellipse([X(l['cx']) - 6, Y(l['cy']) - 6, X(l['cx']) + 6, Y(l['cy']) + 6], outline=(255, 255, 255), width=2, fill=(60, 60, 70))
for v in P['floorVents']:
    rect([v[0] - v[2] / 2, v[1] - v[3] / 2, v[0] + v[2] / 2, v[1] + v[3] / 2], outline=(70, 70, 200))
for v in P['lidVentsA'] + P['lidVentsB']:
    rect([v[0] - v[2] / 2 - 0.4, v[1] - v[3] / 2 - 0.4, v[0] + v[2] / 2 + 0.4, v[1] + v[3] / 2 + 0.4], outline=(200, 60, 60))
for x, y in P['posts']:
    g.ellipse([X(x) - 17, Y(y) - 17, X(x) + 17, Y(y) + 17], outline=(0, 0, 0), width=2)
for x, y in P['modPosts']:
    g.ellipse([X(x) - 9, Y(y) - 9, X(x) + 9, Y(y) + 9], outline=(120, 0, 120), width=2)
for p_ in P['inPosts']:
    g.ellipse([X(p_['cx']) - 14, Y(p_['cy']) - 14, X(p_['cx']) + 14, Y(p_['cy']) + 14], outline=(255, 255, 255), width=2, fill=(60, 60, 70))
for q in P['bncs']:
    r = 8.6 * S
    g.ellipse([X(q['x']) - r, Y(q['y']) - r, X(q['x']) + r, Y(q['y']) + r], outline=(0, 60, 200), width=3)
    g.text((X(q['x']) - 10, Y(q['y']) - 6), q['r'], fill=(0, 40, 160), font=f)
for s in P['sw']:
    r = s['hole'] / 2 * S
    g.ellipse([X(s['cx']) - r, Y(s['cy']) - r, X(s['cx']) + r, Y(s['cy']) + r], outline=(200, 0, 0), width=3)
    g.text((X(s['cx']) - 14, Y(s['cy']) + r + 2), s['name'], fill=(160, 0, 0), font=f)
for x, y in P['sma']:
    g.ellipse([X(x) - 12, Y(y) - 12, X(x) + 12, Y(y) + 12], outline=(0, 120, 0), width=3)
g.line([X(P['seamX']), Y(15), X(P['seamX']), Y(212)], fill=(220, 0, 220), width=2)
g.text((X(P['seamX']) + 4, Y(16)), 'joint des deux demi-boitiers', fill=(160, 0, 160), font=f)
for it in P['items']:
    x = it['x']
    rect([x - it['w'] / 2, P['wallY'] - 1.5, x + it['w'] / 2, P['wallY']], fill=(30, 100, 190))
    g.text((X(x) - 12, Y(P['wallY']) + 8), it['id'], fill=(10, 60, 140), font=f)
for c_ in P['comps']:
    pass
g.text((12, 6), 'Plan de dessus (couvercle retire) : echelle 1 mm = %d px ; Nord en haut, face avant en bas' % S, fill=(0, 0, 0), font=fb)
leg = [('vert : carte (%.1f x %.1f mm)' % (b['x1'] - b['x0'], b['y1'] - b['y0'])).replace('.', ','), 'orange : composants hauts (>3 mm), rouge : > 17 mm', 'bleu : BNC J6, J7, J21, J22, J23, J24 horizontaux, canon dans un trou de paroi', 'rouge : boutons IDEC 22 mm (arret d urgence, marche, ARM, STOP) dans la bande est', 'cercles noirs : vis de carte H4-H7 ; disques sombres : vis de couvercle', 'rouge fin : events couvercle ; bleu fin : events plancher']
for i, t in enumerate(leg):
    g.text((12 + (i % 2) * 520, H + 8 + (i // 2) * 18), t, fill=(0, 0, 0), font=f)
im.save(d + '/plan_boitier.png')
print('ok', im.size)

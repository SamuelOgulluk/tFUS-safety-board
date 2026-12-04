"""Generates texts.json: vector outlines (Arial bold) of the engraved labels of the enclosure, read by build_enclosure.mjs.
Usage: python texts_enclosure.py texts.json"""
import json, sys
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

fp = FontProperties(fname='C:/Windows/Fonts/arialbd.ttf')
TEXTS = [  # (key, text, font size in mm: capital height ~ 0.72 x size)
    ('STOP', 'STOP', 6.0), ('ARM', 'ARM', 6.0),
    ('LED_OK', 'OK', 3.6), ('LED_ERR', 'ERR', 3.6), ('LED_ARM', 'ARM', 3.6), ('LED_RF', 'RF', 3.6),
    ('J6', 'GATE IN', 2.8), ('J7', 'GATE OUT', 2.8), ('J22', 'TRANSDUCER', 2.8), ('J21', 'AMPLIFIER', 2.8), ('J23', 'LOAD', 2.8),
    ('J1', 'J1 FWD', 3.8), ('J2', 'J2 REV', 3.8), ('J24', 'TR INPUT', 3.8), ('J25', 'CONTACTOR ONLY', 3.2),
    ('warn12V', '! 12 V OUT !', 4.2), ('warnJ25', '! NEVER J25 CABLE !', 3.0), ('warnLoop', '! LOOP PLUGS ONLY !', 3.0), ('warnShut', '! NO LOOP PLUG !', 3.0),
    ('power', 'POWER', 4.2), ('estopbtn', 'E-STOP', 4.8), ('estop1', 'EXT 1', 4.2), ('estop2', 'EXT 2', 4.2), ('dc', '12 V', 4.2), ('USB', 'USB', 4.8), ('shutdown', 'AMP SHUTDOWN', 3.8),
]
out = {}
for key, text, size in TEXTS:
    path = TextPath((0, 0), text, size=size, prop=fp)
    polys = [[[round(float(x), 3), round(float(y), 3)] for x, y in p] for p in path.to_polygons(closed_only=True)]
    bb = path.get_extents()
    out[key] = dict(text=text, x0=float(bb.x0), x1=float(bb.x1), y0=float(bb.y0), y1=float(bb.y1), polys=polys)
json.dump(out, open(sys.argv[1], 'w'))
print(len(out), 'inscriptions ;', {k: round(v['x1'] - v['x0'], 1) for k, v in out.items()})

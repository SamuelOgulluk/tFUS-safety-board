import sys, struct, math
import numpy as np
from PIL import Image, ImageDraw

def load(fn):
    d = open(fn, 'rb').read()
    n = struct.unpack('<I', d[80:84])[0]
    a = np.frombuffer(d[84:84 + n * 50], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    return a['v'].astype(np.float64)

def render(tris_list, colors, fn, az=35, el=30, W=1500, H=950, title=''):
    allv = np.concatenate(tris_list)
    c = (allv.reshape(-1, 3).max(0) + allv.reshape(-1, 3).min(0)) / 2
    az, el = math.radians(az), math.radians(el)
    ca, sa, ce, se = math.cos(az), math.sin(az), math.cos(el), math.sin(el)
    # rotation: z up ; azimuth around z, elevation tilt
    def proj(v):
        x, y, z = v[..., 0] - c[0], v[..., 1] - c[1], v[..., 2] - c[2]
        x1 = x * ca - y * sa
        y1 = x * sa + y * ca
        X = x1
        Y = -(z * ce - y1 * se)      # screen y down
        D = y1 * ce + z * se          # depth (larger = nearer)
        return X, Y, D
    P = [proj(t) for t in tris_list]
    xs = np.concatenate([p[0].ravel() for p in P]); ys = np.concatenate([p[1].ravel() for p in P])
    s = min((W - 40) / (xs.max() - xs.min()), (H - 40) / (ys.max() - ys.min()))
    ox, oy = W / 2 - (xs.max() + xs.min()) / 2 * s, H / 2 - (ys.max() + ys.min()) / 2 * s
    img = np.full((H, W, 3), 245, np.uint8)
    zb = np.full((H, W), -1e18)
    light = np.array([0.3, -0.5, 0.8]); light /= np.linalg.norm(light)
    for tris, (X, Y, D), col in zip(tris_list, P, colors):
        u = tris[:, 1] - tris[:, 0]; w = tris[:, 2] - tris[:, 0]
        nrm = np.cross(u, w); ln = np.linalg.norm(nrm, axis=1); ln[ln == 0] = 1; nrm /= ln[:, None]
        shade = 0.45 + 0.55 * np.clip(np.abs(nrm @ light), 0, 1)
        sx = X * s + ox; sy = Y * s + oy
        for i in range(len(tris)):
            x0, x1, x2 = sx[i]; y0, y1, y2 = sy[i]; d = D[i]
            minx, maxx = int(max(0, math.floor(min(x0, x1, x2)))), int(min(W - 1, math.ceil(max(x0, x1, x2))))
            miny, maxy = int(max(0, math.floor(min(y0, y1, y2)))), int(min(H - 1, math.ceil(max(y0, y1, y2))))
            if maxx < minx or maxy < miny: continue
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
            a = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den
            b = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den
            cc = 1 - a - b
            m = (a >= 0) & (b >= 0) & (cc >= 0)
            if not m.any(): continue
            dep = a * d[0] + b * d[1] + cc * d[2]
            sub = zb[miny:maxy + 1, minx:maxx + 1]
            upd = m & (dep > sub)
            sub[upd] = dep[upd]
            img[miny:maxy + 1, minx:maxx + 1][upd] = (np.array(col) * shade[i]).astype(np.uint8)
    im = Image.fromarray(img)
    if title:
        ImageDraw.Draw(im).text((12, 10), title, fill=(30, 30, 30))
    im.save(fn)

if __name__ == '__main__':
    d = sys.argv[1]
    o = sys.argv[2] if len(sys.argv) > 2 else d
    import os
    # the renderer above uses a left-handed frame (depth = +y towards the viewer); the STL files are now right-handed (mirrored in y at export):
    # y is flipped here so that the views match the printed part
    def L(n):
        t = load(os.path.join(d, n + '.stl')).copy(); t[..., 1] *= -1; return t
    render([L('preview_full')], [(200, 205, 215)], os.path.join(o, 'view_full_iso.png'), 215, 32, title='Complete enclosure (lid in place)')
    render([L('preview_without_lid')], [(200, 205, 215)], os.path.join(o, 'view_open_iso.png'), 215, 38, title='Open enclosure (board and tall components as a block)')
    render([L('preview_without_lid')], [(200, 205, 215)], os.path.join(o, 'view_open_top.png'), 180, 89, title='Top view, lid removed')
    render([L('preview_full')], [(200, 205, 215)], os.path.join(o, 'view_full_front.png'), 0, 14, title='Front')
    print('ok')

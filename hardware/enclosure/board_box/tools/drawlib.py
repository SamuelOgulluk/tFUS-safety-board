"""Small mechanical-drawing helper: orthographic views of STL meshes with hidden edges removed, dimensions and a title block, as vector PDF (A3)."""
import math
import struct

import numpy as np
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

pdfmetrics.registerFont(TTFont("Arial", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", "C:/Windows/Fonts/arialbd.ttf"))

PW, PH = 420.0, 297.0  # A3 landscape, mm

# view name -> rows: u (right on the sheet), v (up on the sheet), w (towards the viewer), in model axes (right handed, z up)
VIEWS = {
    "top": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "front": ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "back": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    "right": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
    "left": ((0, -1, 0), (0, 0, 1), (-1, 0, 0)),
    "iso": ((0.7071, 0.7071, 0), (-0.4082, 0.4082, 0.8165), (0.5774, -0.5774, 0.5774)),
}


def load(*files):
    out = []
    for fn in files:
        d = open(fn, "rb").read()
        n = struct.unpack("<I", d[80:84])[0]
        a = np.frombuffer(d[84:84 + n * 50], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
        out.append(a["v"].astype(np.float64))
    return out


def feature_edges(tris, angle=28.0):
    """Sharp edges, silhouette edges (view direction = z) and open edges of one mesh given in view axes."""
    key = np.round(tris.reshape(-1, 3), 3)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    f = inv.reshape(-1, 3)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1)
    n = n / np.where(ln == 0, 1, ln)[:, None]
    edges = {}
    for t in range(len(f)):
        if ln[t] < 1e-9:
            continue
        for a, b in ((0, 1), (1, 2), (2, 0)):
            i, j = f[t, a], f[t, b]
            if i != j:
                edges.setdefault((min(i, j), max(i, j)), []).append(t)
    lim = math.cos(math.radians(angle))
    keep = [k for k, ts in edges.items() if len(ts) != 2 or float(n[ts[0]] @ n[ts[1]]) < lim or (n[ts[0], 2] > 1e-6) != (n[ts[1], 2] > 1e-6)]
    return np.array([[uniq[i], uniq[j]] for i, j in keep])


class View:
    def __init__(self, meshes, view, res=5.0):
        R = np.array(VIEWS[view], float)
        self.tris = np.concatenate([m @ R.T for m in meshes])
        self.edges = np.concatenate([feature_edges(m @ R.T) for m in meshes])
        lo = self.tris.reshape(-1, 3).min(0)
        hi = self.tris.reshape(-1, 3).max(0)
        self.R, self.lo, self.hi, self.res = R, lo, hi, res
        self.w, self.h = hi[0] - lo[0], hi[1] - lo[1]
        self._zbuffer()

    def uv(self, p):
        q = self.R @ np.array(p, float)
        return q[0] - self.lo[0], q[1] - self.lo[1]

    def _zbuffer(self):
        r = self.res
        W, H = int(self.w * r) + 3, int(self.h * r) + 3
        z = np.full((H, W), -1e18)
        for t in self.tris:
            x = (t[:, 0] - self.lo[0]) * r + 1
            y = (t[:, 1] - self.lo[1]) * r + 1
            x0, x1 = int(x.min()), int(math.ceil(x.max()))
            y0, y1 = int(y.min()), int(math.ceil(y.max()))
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
            b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
            c = 1 - a - b
            m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
            if not m.any():
                continue
            d = a * t[0, 2] + b * t[1, 2] + c * t[2, 2]
            sub = z[y0:y1 + 1, x0:x1 + 1]
            u = m[: sub.shape[0], : sub.shape[1]] & (d[: sub.shape[0], : sub.shape[1]] > sub)
            sub[u] = d[: sub.shape[0], : sub.shape[1]][u]
        # an edge point is hidden only if every neighbouring pixel is covered by something clearly nearer
        pad = np.pad(z, 2, constant_values=-1e18)
        self.zmin = np.min([pad[2 + dy: 2 + dy + H, 2 + dx: 2 + dx + W] for dy in (-2, 0, 2) for dx in (-2, 0, 2)], axis=0)

    def segments(self):
        """Visible pieces of the feature edges, in view mm (origin at the lower left of the view)."""
        out = []
        seen = set()
        for p, q in self.edges:
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            if L < 0.15:
                continue
            n = max(2, int(L / 0.4) + 1)
            s = np.linspace(0, 1, n)[:, None]
            pts = p + s * (q - p)
            ix = ((pts[:, 0] - self.lo[0]) * self.res + 1).astype(int)
            iy = ((pts[:, 1] - self.lo[1]) * self.res + 1).astype(int)
            vis = pts[:, 2] >= self.zmin[iy, ix] - 0.35
            i = 0
            while i < n:
                if not vis[i]:
                    i += 1
                    continue
                j = i
                while j + 1 < n and vis[j + 1]:
                    j += 1
                if j > i:
                    seg = tuple(np.round([pts[i, 0] - self.lo[0], pts[i, 1] - self.lo[1], pts[j, 0] - self.lo[0], pts[j, 1] - self.lo[1]], 1))
                    if seg not in seen:
                        seen.add(seg)
                        out.append(seg)
                i = j + 1
        return out


class Sheet:
    def __init__(self, path, project):
        self.c = canvas.Canvas(str(path), pagesize=landscape(A3))
        self.c.setTitle("tFUS Safety Board – " + project.replace("RF Safety Board enclosure", "Board enclosure"))
        self.c.setAuthor("S. Ogulluk")
        self.project = project
        self.n = 0

    def start(self, title, scale, total, note=""):
        if self.n:
            self.c.showPage()
        self.n += 1
        c = self.c
        c.setLineWidth(0.7)
        c.rect(8 * mm, 8 * mm, (PW - 16) * mm, (PH - 16) * mm)
        x, y, w, h = PW - 8 - 150, 8, 150, 30
        c.rect(x * mm, y * mm, w * mm, h * mm)
        c.line(x * mm, (y + 18) * mm, (x + w) * mm, (y + 18) * mm)
        c.line(x * mm, (y + 9) * mm, (x + w) * mm, (y + 9) * mm)
        c.line((x + 75) * mm, y * mm, (x + 75) * mm, (y + 18) * mm)
        self.text(x + 3, y + 22.5, self.project, 11, True)
        self.text(x + 3, y + 19.8, "", 7)
        self.text(x + 3, y + 12, title, 8.5, True)
        self.text(x + 78, y + 12, f"Scale {scale}   A3", 8.5)
        self.text(x + 3, y + 3, "Dimensions in mm", 8.5)
        self.text(x + 78, y + 3, f"Sheet {self.n} / {total}", 8.5)
        if note:
            for k, line in enumerate(note.split("\n")):
                self.text(14, 24 - 4.6 * k, line, 8)

    def text(self, x, y, s, size=8, bold=False, anchor="l", rot=0):
        c = self.c
        c.saveState()
        c.translate(x * mm, y * mm)
        c.rotate(rot)
        c.setFont("Arial-Bold" if bold else "Arial", size)
        {"l": c.drawString, "c": c.drawCentredString, "r": c.drawRightString}[anchor](0, 0, s)
        c.restoreState()

    def line(self, x0, y0, x1, y1, w=0.25, dash=None, color=(0, 0, 0)):
        c = self.c
        c.saveState()
        c.setStrokeColorRGB(*color)
        c.setLineWidth(w)
        if dash:
            c.setDash(list(dash))
        c.line(x0 * mm, y0 * mm, x1 * mm, y1 * mm)
        c.restoreState()

    def rect(self, x, y, w, h, lw=0.8, dash=None):
        for seg in ((x, y, x + w, y), (x + w, y, x + w, y + h), (x + w, y + h, x, y + h), (x, y + h, x, y)):
            self.line(*seg, lw, dash)

    def circle(self, x, y, d, lw=0.8, cross=True):
        self.c.saveState()
        self.c.setLineWidth(lw)
        self.c.circle(x * mm, y * mm, d / 2 * mm)
        self.c.restoreState()
        if cross:
            e = d / 2 + 1.5
            self.line(x - e, y, x + e, y, 0.2, (3, 1.5))
            self.line(x, y - e, x, y + e, 0.2, (3, 1.5))

    def view(self, v, x, y, s, label):
        """Draws a View with its lower left corner at (x, y) mm and scale s."""
        c = self.c
        c.saveState()
        c.setLineWidth(0.35)
        c.setLineCap(1)
        p = c.beginPath()
        for u0, v0, u1, v1 in v.segments():
            p.moveTo((x + u0 * s) * mm, (y + v0 * s) * mm)
            p.lineTo((x + u1 * s) * mm, (y + v1 * s) * mm)
        c.drawPath(p)
        c.restoreState()
        self.text(x + v.w * s / 2, y + v.h * s + 4, label, 9, True, "c")

    def _arrow(self, x, y, ang):
        c = self.c
        p = c.beginPath()
        p.moveTo(x * mm, y * mm)
        for d in (0.18, -0.18):
            p.lineTo((x + 2.4 * math.cos(ang + d)) * mm, (y + 2.4 * math.sin(ang + d)) * mm)
        p.close()
        c.drawPath(p, fill=1, stroke=0)

    def dim_h(self, x0, x1, y_obj, y_dim, value):
        for x in (x0, x1):
            self.line(x, y_obj, x, y_dim + (1.5 if y_dim > y_obj else -1.5), 0.2)
        self.line(x0, y_dim, x1, y_dim, 0.25)
        if abs(x1 - x0) > 6:
            self._arrow(x0, y_dim, 0)
            self._arrow(x1, y_dim, math.pi)
        self.text((x0 + x1) / 2, y_dim + 0.9, value, 7.5, False, "c")

    def dim_v(self, y0, y1, x_obj, x_dim, value):
        for y in (y0, y1):
            self.line(x_obj, y, x_dim + (1.5 if x_dim > x_obj else -1.5), y, 0.2)
        self.line(x_dim, y0, x_dim, y1, 0.25)
        if abs(y1 - y0) > 6:
            self._arrow(x_dim, y0, math.pi / 2)
            self._arrow(x_dim, y1, -math.pi / 2)
        self.text(x_dim - 0.9, (y0 + y1) / 2, value, 7.5, False, "c", 90)

    def table(self, x, y, widths, rows, size=8, rh=5.2):
        W = sum(widths)
        for k, row in enumerate(rows):
            yy = y - k * rh
            cx = x
            for w, cell in zip(widths, row):
                self.text(cx + 1.5, yy - rh + 1.6, str(cell), size, k == 0)
                cx += w
            self.line(x, yy - rh, x + W, yy - rh, 0.2)
        self.line(x, y, x + W, y, 0.5)

    def save(self):
        self.c.save()

"""LDraw renderer for building-instruction pages.

Renders a set of placed parts with flat shading and edge lines, keeps a per-pixel part id,
and outlines the parts added in the current step in red (like printed instruction booklets).
Also renders single parts for the parts callouts at a fixed scale.

Library use:  from instr_render import Lib, render
"""
import os, math
import numpy as np
from PIL import Image

class Lib:
    def __init__(self, root):
        self.root = root
        self.index = {}
        for d in ('parts', 'p'):
            b = os.path.join(root, d)
            for r, _, fs in os.walk(b):
                rel = os.path.relpath(r, b)
                for f in fs:
                    self.index.setdefault((f if rel == '.' else rel + '/' + f).lower(), os.path.join(r, f))
        self.col = {}
        for line in open(os.path.join(root, 'LDConfig.ldr'), encoding='utf-8', errors='ignore'):
            t = line.split()
            if len(t) > 3 and t[1] == '!COLOUR':
                try:
                    code = int(t[t.index('CODE') + 1]); v = t[t.index('VALUE') + 1]
                except ValueError:
                    continue
                self.col[code] = tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
        self.cache = {}
        self.geo = {}

    def rgb(self, c):
        if c in self.col: return self.col[c]
        if c >= 0x2000000:
            c &= 0xFFFFFF; return ((c >> 16) & 255, (c >> 8) & 255, c & 255)
        return (128, 128, 128)

    def desc(self, part):
        p = self.index.get(part.lower())
        return open(p, errors='ignore').readline().strip()[2:] if p else part

    def load(self, name):
        if name in self.cache: return self.cache[name]
        p = self.index.get(name.replace('\\', '/').lower())
        items = []
        if p:
            for line in open(p, encoding='utf-8', errors='ignore'):
                t = line.split()
                if not t: continue
                if t[0] == '1' and len(t) >= 15:
                    v = list(map(float, t[2:14]))
                    M = np.array([[v[3], v[4], v[5], v[0]], [v[6], v[7], v[8], v[1]], [v[9], v[10], v[11], v[2]], [0, 0, 0, 1]])
                    items.append(('1', int(t[1]), M, ' '.join(t[14:])))
                elif t[0] in ('2', '3', '4') and len(t) >= 2 + 3 * int(t[0]):
                    n = int(t[0])
                    items.append((t[0], int(t[1]), np.array(list(map(float, t[2:2 + 3 * n]))).reshape(n, 3), None))
        self.cache[name] = items
        return items

    def geometry(self, part):
        """Flattened (polys, lines) of one part in its own space; colour 16 left as 16."""
        if part in self.geo: return self.geo[part]
        polys, lines = [], []
        def walk(name, M, col):
            for ty, c, data, sub in self.load(name):
                cc = col if c in (16, 24) else c
                if ty == '1':
                    walk(sub, M @ data, cc)
                else:
                    P = (M[:3, :3] @ data.T).T + M[:3, 3]
                    (lines if ty == '2' else polys).append((P, cc))
        walk(part, np.eye(4), 16)
        self.geo[part] = (polys, lines)
        return polys, lines


def read_steps(path):
    """Return list of steps; each step = (comment, [(colour, 4x4 matrix, part)])."""
    steps, cur, note = [], [], ''
    for line in open(path, encoding='utf-8', errors='ignore'):
        t = line.split()
        if not t: continue
        if t[0] == '0' and len(t) > 1 and t[1] == 'STEP':
            steps.append((note, cur)); cur, note = [], ''
        elif t[0] == '0' and len(t) > 1 and t[1] == '//':
            note = note or ' '.join(t[2:])
        elif t[0] == '1' and len(t) >= 15:
            v = list(map(float, t[2:14]))
            M = np.array([[v[3], v[4], v[5], v[0]], [v[6], v[7], v[8], v[1]], [v[9], v[10], v[11], v[2]], [0, 0, 0, 1]])
            cur.append((int(t[1]), M, ' '.join(t[14:])))
    if cur: steps.append((note, cur))
    return steps


def view_matrix(lat=28, lon=-40):
    lon, lat = math.radians(lon), math.radians(lat)
    Ry = np.array([[math.cos(lon), 0, math.sin(lon)], [0, 1, 0], [-math.sin(lon), 0, math.cos(lon)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(lat), -math.sin(lat)], [0, math.sin(lat), math.cos(lat)]])
    return Rx @ Ry


def render(lib, placed, new_ids=(), scale=None, max_px=(1400, 900), lat=28, lon=-40, ss=2,
           outline=(222, 30, 36), edge_dark=(40, 40, 40), fit_ids=None):
    """placed: list of (colour, M, part). new_ids: indices into placed to outline in red.
    scale: pixels per LDU (final image). If None, fit into max_px. Returns RGBA image."""
    R = view_matrix(lat, lon)
    polys, lines = [], []
    for i, (c, M, part) in enumerate(placed):
        gp, gl = lib.geometry(part)
        for P, cc in gp:
            polys.append(((M[:3, :3] @ P.T).T + M[:3, 3], c if cc == 16 else cc, i))
        for P, cc in gl:
            lines.append(((M[:3, :3] @ P.T).T + M[:3, 3], c if cc == 16 else cc, i))
    if not polys:
        return Image.new('RGBA', (10, 10), (0, 0, 0, 0))
    fit = [p for p in polys if fit_ids is None or p[2] in fit_ids] or polys
    Q = np.vstack([(R @ P.T).T for P, _, _ in fit])
    lo, hi = Q.min(0), Q.max(0)
    pad = 14 * ss
    if scale is None:
        s = min((max_px[0] * ss - 2 * pad) / max(np.ptp(Q[:, 0]), 1), (max_px[1] * ss - 2 * pad) / max(np.ptp(Q[:, 1]), 1))
    else:
        s = scale * ss
    Qall = np.vstack([(R @ P.T).T for P, _, _ in polys])
    lo, hi = Qall.min(0), Qall.max(0)
    W = int(np.ptp(Qall[:, 0]) * s + 2 * pad); H = int(np.ptp(Qall[:, 1]) * s + 2 * pad)
    off = np.array([pad, pad]) - lo[:2] * s
    cbuf = np.zeros((H, W, 3)); zbuf = np.full((H, W), np.inf); ibuf = np.full((H, W), -1, int)
    light = np.array([-0.35, -0.85, -0.4]); light /= np.linalg.norm(light)

    def tri(A, B, C, fill, pid):
        xs = (A[0], B[0], C[0]); ys = (A[1], B[1], C[1])
        x0, x1 = max(int(min(xs)), 0), min(int(math.ceil(max(xs))), W - 1)
        y0, y1 = max(int(min(ys)), 0), min(int(math.ceil(max(ys))), H - 1)
        if x0 > x1 or y0 > y1: return
        den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
        if abs(den) < 1e-9: return
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w1 = ((B[1] - C[1]) * (gx - C[0]) + (C[0] - B[0]) * (gy - C[1])) / den
        w2 = ((C[1] - A[1]) * (gx - C[0]) + (A[0] - C[0]) * (gy - C[1])) / den
        w3 = 1 - w1 - w2
        m = (w1 >= -1e-6) & (w2 >= -1e-6) & (w3 >= -1e-6)
        if not m.any(): return
        z = w1 * A[2] + w2 * B[2] + w3 * C[2]
        zb = zbuf[y0:y1 + 1, x0:x1 + 1]
        m &= z < zb
        zb[m] = z[m]
        cbuf[y0:y1 + 1, x0:x1 + 1][m] = fill
        ibuf[y0:y1 + 1, x0:x1 + 1][m] = pid

    for P, c, pid in polys:
        q = (R @ P.T).T
        n = np.cross(P[1] - P[0], P[2] - P[0]); nl = np.linalg.norm(n)
        shade = 0.8
        if nl > 1e-9:
            n = n / nl
            if (R @ n)[2] > 0: n = -n
            shade = 0.55 + 0.45 * abs(float(np.dot(n, light)))
        base = np.array(lib.rgb(c), float)
        fill = np.clip(base * shade + (255 - base) * 0.06, 0, 255)
        T = q.copy(); T[:, :2] = q[:, :2] * s + off
        tri(T[0], T[1], T[2], fill, pid)
        if len(T) == 4: tri(T[0], T[2], T[3], fill, pid)
    # edge lines
    for P, c, pid in lines:
        q = (R @ P.T).T; T = q.copy(); T[:, :2] = q[:, :2] * s + off
        b = lib.rgb(c); dark = sum(b) < 160
        e = np.array((110, 110, 110) if dark else edge_dark, float)
        L = math.hypot(*(T[1, :2] - T[0, :2])); n = max(2, int(L * 1.5))
        for t in np.linspace(0, 1, n):
            p = T[0] + (T[1] - T[0]) * t
            X, Y = int(p[0]), int(p[1])
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)) if ss > 1 else ((0, 0),):
                x, y = X + dx, Y + dy
                if 0 <= x < W and 0 <= y < H and p[2] <= zbuf[y, x] + 1.5:
                    cbuf[y, x] = e
    alpha = (ibuf >= 0).astype(float) * 255
    # silhouette outline for everything (thin dark), red outline for the new parts
    from scipy import ndimage
    occ = ibuf >= 0
    sil = ndimage.binary_dilation(occ, iterations=ss) & ~occ
    cbuf[sil] = edge_dark; alpha[sil] = 255
    if len(new_ids):
        newm = np.isin(ibuf, list(new_ids))
        # boundary of each new part: pixel whose neighbour has another id
        b = np.zeros_like(newm)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            sh = np.roll(np.roll(ibuf, dy, 0), dx, 1)
            b |= newm & (sh != ibuf)
        b = ndimage.binary_dilation(b, iterations=max(1, ss)) & (newm | ndimage.binary_dilation(newm, iterations=ss))
        cbuf[b] = outline; alpha[b] = 255
    img = Image.fromarray(np.dstack([cbuf.clip(0, 255), alpha]).astype('uint8'), 'RGBA')
    return img.resize((max(1, W // ss), max(1, H // ss)), Image.LANCZOS)

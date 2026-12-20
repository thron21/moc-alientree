"""Compose a sub-step picture for the interactive instructions, Mountain Base style.

Colour pass (earlier pieces already faded) + id pass -> dark edge lines between parts; the
new-pieces-only id pass -> a red box around where this sub-step's pieces go, and one outline
polygon per new piece (convex hull of its whole silhouette, so a piece hidden behind others
still shows where it goes). Rendered at 2x, returned at the output width.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import ConvexHull

BG = (255, 255, 255)

def _ids(png):
    I = np.asarray(Image.open(png).convert('RGBA')).astype(np.int32)
    return np.where(I[..., 3] > 0, I[..., 0] + 256 * I[..., 1], 0)

def _hull(xs, ys, k, maxpts=10):
    pts = np.stack([xs, ys], 1).astype(float)
    if len(pts) < 3: return []
    try: h = pts[ConvexHull(pts).vertices]
    except Exception: return []
    while len(h) > maxpts:                      # drop the vertex that matters least
        a = np.roll(h, 1, 0); b = np.roll(h, -1, 0)
        area = np.abs((h[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]) - (b[:, 0] - a[:, 0]) * (h[:, 1] - a[:, 1]))
        h = np.delete(h, int(area.argmin()), 0)
    return [(round(x * k), round(y * k)) for x, y in h]

def compose(c_png, i_png, n_png=None, new=(), out_w=900, bg=BG, edge=(34, 34, 34), red=(214, 32, 39), zoom=True, fit=False):
    C = np.asarray(Image.open(c_png).convert('RGBA')).astype(np.float32)
    ids = _ids(i_png)
    rgb = C[..., :3]; a = C[..., 3:4] / 255
    img = rgb * a + np.array(bg, np.float32) * (1 - a)
    e = np.zeros(ids.shape, bool)
    e[:, 1:] |= ids[:, 1:] != ids[:, :-1]; e[1:, :] |= ids[1:, :] != ids[:-1, :]
    e = ndimage.binary_dilation(e)             # 2 px at 2x = 1 px at output
    img[e] = img[e] * 0.3 + np.array(edge) * 0.7
    H0, W0 = ids.shape
    x0 = y0 = 0; cw, ch = W0, H0
    nid = _ids(n_png) if n_png is not None and len(new) else None
    if nid is not None and zoom:
        ys, xs = np.nonzero(nid)
        if len(xs):                              # zoom in on the new pieces: same aspect, at least half the frame
            asp = W0 / H0
            need_w = max((xs.max() - xs.min()) * 2.4, (ys.max() - ys.min()) * 2.4 * asp)
            cw = int(np.clip(need_w, W0 * 0.5, W0)); ch = int(round(cw / asp))
            cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
            x0 = int(np.clip(cx - cw / 2, 0, W0 - cw)); y0 = int(np.clip(cy - ch / 2, 0, H0 - ch))
            img = img[y0:y0 + ch, x0:x0 + cw]; nid = nid[y0:y0 + ch, x0:x0 + cw]
    elif nid is None and fit:                    # whole-model pictures: crop to the model
        ys, xs = np.nonzero(ids)
        if len(xs):
            pad = 30; y0, y1 = max(0, ys.min() - pad), min(H0, ys.max() + pad); x0, x1 = max(0, xs.min() - pad), min(W0, xs.max() + pad)
            img = img[y0:y1, x0:x1]; cw, ch = x1 - x0, y1 - y0
    k = out_w / cw
    im = Image.fromarray(img.clip(0, 255).astype(np.uint8)).resize((out_w, round(ch * k)), Image.LANCZOS)
    polys = {}
    if nid is not None:
        ys, xs = np.nonzero(nid)
        if len(xs):
            d = ImageDraw.Draw(im)
            pad = 10
            box = (max(2, xs.min() * k - pad), max(2, ys.min() * k - pad), min(im.width - 3, xs.max() * k + pad), min(im.height - 3, ys.max() * k + pad))
            d.rectangle(box, outline=red, width=4)
            vals = nid[ys, xs]
            order = np.argsort(vals, kind='stable'); vals, xs2, ys2 = vals[order], xs[order], ys[order]
            cuts = np.flatnonzero(np.diff(vals)) + 1
            for v, xa, ya in zip(np.split(vals, cuts), np.split(xs2, cuts), np.split(ys2, cuts)):
                polys[int(v[0]) - 1] = _hull(xa, ya, k)
    return im, polys

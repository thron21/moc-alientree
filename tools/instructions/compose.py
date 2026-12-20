"""Turn a WebGL colour pass + part-id pass into an instruction-style picture.

Dark edge lines where the visible part changes, a dark silhouette, and (optionally) a red outline
around the parts added in this step - the same look as the printed booklets.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

BG = (228, 228, 228)

def compose(c_png, i_png, new=None, bg=BG, edge=(34, 34, 34), red=(222, 30, 36), out_w=None, pad=24, crop=True):
    C = np.asarray(Image.open(c_png).convert('RGBA')).astype(np.float32)
    I = np.asarray(Image.open(i_png).convert('RGBA')).astype(np.int32)
    ids = np.where(I[..., 3] > 0, I[..., 0] + 256 * I[..., 1], 0)          # 0 = background
    rgb = C[..., :3]; a = C[..., 3:4] / 255
    img = rgb * a + np.array(bg, np.float32) * (1 - a)
    # part boundaries (id changes) -> dark lines
    e = np.zeros(ids.shape, bool)
    e[:, 1:] |= ids[:, 1:] != ids[:, :-1]; e[1:, :] |= ids[1:, :] != ids[:-1, :]
    img[e] = img[e] * 0.25 + np.array(edge) * 0.75
    if new is not None and len(new):
        m = np.isin(ids, np.asarray(list(new)) + 1)
        ring = ndimage.binary_dilation(m, iterations=4) & ~ndimage.binary_dilation(m, iterations=1)
        img[ring] = red
    im = Image.fromarray(img.clip(0, 255).astype(np.uint8))
    if crop:
        ys, xs = np.nonzero(ids)
        if len(xs):
            im = im.crop((max(0, xs.min() - pad), max(0, ys.min() - pad), min(im.width, xs.max() + pad), min(im.height, ys.max() + pad)))
    if out_w and im.width > out_w:
        im = im.resize((out_w, int(im.height * out_w / im.width)), Image.LANCZOS)
    return im

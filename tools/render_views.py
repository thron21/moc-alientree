#!/usr/bin/env python3
"""Render the model from the four reference angles.

    python3 render_views.py LDRAWDIR model.ldr outdir [width]
"""
import sys, os, time
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from instr_render import Lib, read_steps, render

lib = Lib(sys.argv[1])
steps = read_steps(sys.argv[2])
out = sys.argv[3]; os.makedirs(out, exist_ok=True)
W = int(sys.argv[4]) if len(sys.argv) > 4 else 1500
placed = [p for _, ps in steps for p in ps]
VIEWS = [('01-high-3quarter', 30, -35), ('02-opposite-3quarter', 18, 145),
         ('03-front-3quarter', 12, -20), ('04-side-3quarter', 14, 70)]
only = os.environ.get('VIEWS')
for name, lat, lon in VIEWS:
    if only and name[:2] not in only.split(','): continue
    t = time.time()
    im = render(lib, placed, max_px=(int(W * .86), int(W * .52)), lat=lat, lon=lon, ss=2, outline=None)
    bg = Image.new('RGB', (W, int(W * .5625)), 'white')
    bg.paste(im, ((bg.width - im.width) // 2, (bg.height - im.height) // 2), im)
    bg.save(os.path.join(out, name + '.png'))
    print(name, f'{time.time() - t:.0f}s', flush=True)

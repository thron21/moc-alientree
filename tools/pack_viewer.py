#!/usr/bin/env python3
"""Pack the LDraw model into one JSON file for the web viewer.

    python3 pack_viewer.py LDRAWDIR model.ldr out.json

Output: {"parts": {name: base64 Int16 triangle positions (LDU*4)}, "colours": {code: "#rrggbb"},
         "groups": [name...], "inst": [[part, colour, group, m00..m23 (12 floats)]...]}
"""
import sys, os, json, base64
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from instr_render import Lib

lib = Lib(sys.argv[1])
SECTION = [('Base', 'Base'), ('Ground', 'Ground'), ('Trunk', 'Trunk & roots'), ('Roots', 'Trunk & roots'),
           ('Limbs', 'Limbs & canopy frame'), ('Canopy: platform', 'Limbs & canopy frame'), ('Canopy: hanging', 'Lanterns'), ('Canopy', 'Leaves')]
groups, inst, used = [], [], {}
group = 'Base'
for line in open(sys.argv[2]):
    t = line.split()
    if line.startswith('0 //'):
        name = line[5:].strip()
        group = next(g for k, g in SECTION if name.startswith(k))
        if group not in groups: groups.append(group)
    elif len(t) == 15 and t[0] == '1':
        v = list(map(float, t[2:14])); part = t[14][:-4]
        used.setdefault(part, 0)
        inst.append([part, int(t[1]), groups.index(group)] + [round(x, 4) for x in v])
parts = {}
ntri = 0
for p in used:
    polys, _ = lib.geometry(p + '.dat')
    tris = []
    for P, c in polys:
        for k in range(1, len(P) - 1):
            tris.append(np.vstack([P[0], P[k], P[k + 1]]))
    arr = np.clip(np.round(np.array(tris).reshape(-1) * 4), -32767, 32767).astype('<i2')
    parts[p] = base64.b64encode(arr.tobytes()).decode()
    ntri += len(tris) * sum(1 for i in inst if i[0] == p)
cols = {c: '#%02x%02x%02x' % lib.rgb(c) for c in sorted({i[1] for i in inst})}
json.dump({'parts': parts, 'colours': cols, 'groups': groups, 'inst': inst}, open(sys.argv[3], 'w'), separators=(',', ':'))
print(len(inst), 'instances', len(parts), 'parts', f'{ntri / 1e6:.2f}M triangles', f'{os.path.getsize(sys.argv[3]) / 1e6:.1f} MB')

#!/usr/bin/env python3
"""Split the generated model into booklet steps in build order.

    python3 stepper.py model.ldr steps.json

The generator's sections are in design order and can be hundreds of parts. Here they're put in
the order you'd build: base -> trunk core -> braided strands -> inner limbs -> each platform with
its own leaves and lanterns -> ground detail. Each section is then cut into steps of a size a
builder can follow. Part indices are line order in the .ldr (the same order as viewer/model.json).
"""
import sys, json, math
import numpy as np

src, out = sys.argv[1:3]
P = []          # dicts: idx, sec, col, pos, part
sec = ''
for line in open(src):
    t = line.split()
    if line.startswith('0 //'):
        sec = line[5:].strip()
    elif len(t) == 15 and t[0] == '1':
        P.append(dict(idx=len(P), sec=sec, col=int(t[1]), pos=np.array(list(map(float, t[2:5]))), part=t[14][:-4]))

def of(prefix): return [p for p in P if p['sec'].startswith(prefix)]

# ---- assign leaves / lanterns / shoots to the platform they sit on (nearest platform plate)
plat_secs = sorted({p['sec'] for p in P if p['sec'].startswith('Canopy: platform')}, key=lambda s: int(s.split()[-1]))
plates = [(p['pos'], s) for s in plat_secs for p in P if p['sec'] == s]
PP = np.array([q for q, _ in plates]); PS = [s for _, s in plates]
by_plat = {s: [] for s in plat_secs}
for p in P:
    if p['sec'].startswith('Canopy:') and not p['sec'].startswith('Canopy: platform'):
        d = np.linalg.norm(PP - p['pos'], axis=1)
        by_plat[PS[int(d.argmin())]].append(p)

def chunk(parts, n):
    return [parts[i:i + n] for i in range(0, len(parts), n)] if parts else []
def spatial(parts):
    return sorted(parts, key=lambda p: (round(p['pos'][0] / 120), p['pos'][2]))

PHASES = []      # (title, phase, list of chunks)
for s, title, n in [('Base: bottom frame', 'Island base: bottom frame', 30),
                    ('Base: rock wall course 1', 'Rock walls: course 1', 30),
                    ('Base: rock wall course 2', 'Rock walls: course 2', 30),
                    ('Base: rock wall course 3', 'Rock walls: course 3', 30),
                    ('Base: hidden deck', 'Hidden deck', 24),
                    ('Base: rock rim', 'Rock rim', 30),
                    ('Base: moss and path', 'Moss and path', 32),
                    ('Base: rock chips', 'Rock chips', 40)]:
    PHASES.append((title, 'base', chunk(spatial(of(s)), n)))
PHASES.append(('Trunk core', 'trunk', chunk(of('Trunk: hollow core'), 14)))
PHASES.append(('Braided strands', 'trunk', chunk(of('Trunk: braided strands'), 16)))
PHASES.append(('Inner limbs', 'trunk', chunk(of('Limbs:'), 16)))
for k, s in enumerate(plat_secs):
    frame = [p for p in P if p['sec'] == s]
    leaves = sorted(by_plat[s], key=lambda p: (-p['pos'][1], p['pos'][0]))       # lowest layer first
    lan = [p for p in leaves if p['sec'].startswith('Canopy: hanging')]
    leaves = [p for p in leaves if not p['sec'].startswith('Canopy: hanging')]
    under = [p for p in leaves if p['sec'].startswith('Canopy: leaf pads hung')]
    top = [p for p in leaves if p not in under]
    PHASES.append((f'Leaf platform {k + 1}', f'plat{k}', chunk(frame, 26) + chunk(under, 16) + chunk(top, 16) + chunk(lan, 18)))
PHASES.append(('Ferns, crystals and boulder', 'ground', chunk(of('Ground: ferns'), 14)))
PHASES.append(('Flowers and shoots', 'ground', chunk(of('Ground: flowers'), 20)))
PHASES.append(('Dangling roots', 'ground', chunk(of('Roots:'), 8)))

def bbox(parts):
    A = np.array([p['pos'] for p in parts]); return A.min(0), A.max(0)
phase_parts = {}
for title, ph, chunks in PHASES:
    phase_parts.setdefault(ph, []).extend(p for c in chunks for p in c)
CTX = {'base': phase_parts['base'], 'ground': phase_parts['base'],
       'trunk': phase_parts['trunk'] + [p for p in phase_parts['base'] if np.hypot(p['pos'][0], p['pos'][2]) < 200]}

QUAD = [-35, 55, 145, 235]
def view_for(ph, parts):
    if ph in ('base', 'ground'): return -35, 34
    c = np.mean([p['pos'] for p in parts], axis=0)
    if np.hypot(c[0], c[2]) < 60: return -35, 26 if ph == 'trunk' else 40
    lon = math.degrees(math.atan2(c[0], -c[2]))        # LDraw z -> three.js -z: camera on the parts' side
    lon = min(QUAD, key=lambda q: abs((q - lon + 180) % 360 - 180))
    secs = {p['sec'] for p in parts}
    if all(s.startswith('Canopy: hanging') for s in secs): return lon, 4             # lanterns hang under the platform
    if all(s.startswith('Canopy: leaf pads hung') for s in secs): return lon, 10      # pads under the rim
    return lon, (22 if ph == 'trunk' else 38)

steps = []; done = 0
for title, ph, chunks in PHASES:
    for i, c in enumerate(chunks):
        if not c: continue
        lon, lat = view_for(ph, c)
        ctx = CTX.get(ph, phase_parts[ph])
        lo1, hi1 = bbox(c); lo2, hi2 = bbox(ctx)
        lo, hi = np.minimum(lo1, lo2), np.maximum(hi1, hi2)
        steps.append(dict(title=title if i == 0 else '', phase=ph, idx=[p['idx'] for p in c], lon=lon, lat=lat,
                          box=[(lo - 30).round(1).tolist(), (hi + 30).round(1).tolist()]))
json.dump(steps, open(out, 'w'))
print(len(steps), 'steps,', sum(len(s['idx']) for s in steps), 'of', len(P), 'parts')
missing = set(range(len(P))) - {i for s in steps for i in s['idx']}
if missing: print('UNASSIGNED', len(missing), {P[i]['sec'] for i in missing})

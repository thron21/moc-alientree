#!/usr/bin/env python3
"""Plan the interactive (3D) instructions: numbered steps split into sub-steps of up to 14 pieces.

    python3 stepper3d.py model.ldr substeps.json

Same build order as stepper.py (base -> trunk core -> strands -> inner limbs -> each platform with
its leaves and lanterns -> ground detail), but laid out like the Mountain Base instructions:
a numbered step per building stage, cut into lettered sub-steps of at most 14 pieces, each with
a tick row per piece. The braided strands are split into their six strands (a strand ends where
the next elbow jumps back to the roots).
"""
import sys, os, json, math, runpy, tempfile
import numpy as np

src, out = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
tmp = tempfile.mktemp(suffix='.json')
sys.argv = ['stepper.py', src, tmp]
G = runpy.run_path(os.path.join(HERE, 'stepper.py'))
P, PHASES, view_for, CTX, phase_parts, bbox = (G[k] for k in ('P', 'PHASES', 'view_for', 'CTX', 'phase_parts', 'bbox'))
os.remove(tmp)

MAXN = 14
def split(parts):
    """Cut a run of parts into near-equal sub-steps of at most MAXN."""
    if not parts: return []
    n = math.ceil(len(parts) / MAXN); k = math.ceil(len(parts) / n)
    return [parts[i:i + k] for i in range(0, len(parts), k)]

# ---- strands: the braided-strand section in generator order, cut where an elbow jumps far away
br = [p for p in P if p['sec'].startswith('Trunk: braided strands')]
strands, cur, last = [], [], None
for p in br:
    if p['part'] == '65473' and last is not None and np.linalg.norm(p['pos'] - last) > 120 and len(cur) > 20:
        strands.append(cur); cur = []
    cur.append(p)
    if p['part'] == '65473': last = p['pos']
if cur: strands.append(cur)

GROUPS = [('base', 'Island base', 'The floating rock island: a frame, three courses of rock wall, a hidden deck and the rim. '
           'Lime pieces are hidden; build them in any spare colour.'),
          ('trunk', 'Trunk', 'A hollow Dark Brown core, then six braided strands of 65473 elbows that wind up the core and '
           'out to the platforms, then the inner limbs from the crown.'),
          ('canopy', 'Canopy', 'Ten leaf platforms. Each one is a plate disc on the end of a limb, then leaves under the rim, '
           'leaves on top and the hanging gem lanterns.'),
          ('ground', 'Ground detail', 'Ferns, crystals, flowers and the roots that dangle over the island edge.')]

STEPS = []           # dicts: group, title, phase, subs (list of part lists)
for title, ph, chunks in PHASES:
    grp = 'base' if ph == 'base' else 'trunk' if ph == 'trunk' else 'ground' if ph == 'ground' else 'canopy'
    if title == 'Braided strands':
        for k, s in enumerate(strands):
            subs = [c for i in range(0, len(s), 16) for c in split(s[i:i + 16])]
            STEPS.append(dict(group=grp, title=f'Braided strand {k + 1}', phase=ph, subs=subs))
        continue
    subs = [c for ch in chunks for c in split(ch)]
    STEPS.append(dict(group=grp, title=title, phase=ph, subs=subs))

def letters(i):
    s = ''
    i += 1
    while i: i, r = divmod(i - 1, 26); s = chr(97 + r) + s
    return s

res = []
for n, st in enumerate(STEPS, 1):
    subs = []
    for i, c in enumerate(st['subs']):
        lon, lat = view_for(st['phase'], c)
        ctx = CTX.get(st['phase'], phase_parts[st['phase']])
        lo1, hi1 = bbox(c)
        cen = (lo1 + hi1) / 2
        half = np.maximum((hi1 - lo1) / 2 + 40, 250 if st['phase'] != 'base' else 330)   # close-up, at least 25 studs across
        lo, hi = cen - half, cen + half
        subs.append(dict(label=f'{n}{letters(i)}' if len(st['subs']) > 1 else f'{n}', idx=[p['idx'] for p in c],
                         lon=lon, lat=lat, box=[(lo - 30).round(1).tolist(), (hi + 30).round(1).tolist()],
                         t=[round(cen[0], 1), round(-cen[1], 1), round(-cen[2], 1)],       # three.js coords
                         r=round(float(0.5 * np.linalg.norm(hi - lo)), 1)))
    res.append(dict(n=n, group=st['group'], title=st['title'], phase=st['phase'], subs=subs))

json.dump(dict(groups=GROUPS, steps=res), open(out, 'w'))
ns = sum(len(s['subs']) for s in res)
print(len(res), 'steps,', ns, 'sub-steps,', sum(len(x['idx']) for s in res for x in s['subs']), 'of', len(P), 'parts;',
      'strand sizes', [len(s) for s in strands])

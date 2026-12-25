#!/usr/bin/env python3
"""Generate the Alien Tree MOC v0.3 as an LDraw model (the "enhanced" blessed view of 2026-12-25).

    python3 gen_tree_v3.py LDRAWDIR out.ldr

What is new against v0.2 (gen_tree_v2.py):
  * Base: a wide, low diorama plinth (about 76 x 46 studs) instead of a floating island. A stream runs
    down the right half from a raised rock outcrop, with three waterfalls (trans-light-blue brick
    columns, white foam), two tan arch bridges, a stepping-stone path, grey slope rocks along the
    banks and a Medium Azure overflow apron at the front-right edge. The bottom band shows Technic
    brick holes, as in the picture.
  * Trunk: eight braided 65473 strands round a 6x6 hollow core (was six round a 4x4), so the trunk is
    about 10 studs wide. An Olive Green ribbed hose winds round it (wrapped ribbed vine). Roots are
    longer and end in three tail tips each (forked roots).
  * Canopy: a broad dome of 21 leaf platforms (was 10 in stacked tiers). Each strand forks once on a
    57585 three-axle bush, so 8 thick limbs become 16 branches; four inner limbs rise from the crown.
    Bent liftarms (6629, 32348) hang under the outer platforms as thin twigs.
  * Hanging: gem lanterns on long clip chains and Olive whip vines.
  * Repair pass folded in: orderable colours only (see SUBST), 3941 for the round connector bricks,
    18+ Technic ties from strands to the core (4519 + 6536 + 2780 into 3700), 3034 bracing plates
    between neighbouring platforms, and a 32016 angle connector on every limb end more than 15 degrees
    off vertical.
Frame: x = right, y = down (LDraw), z = back. The picture's viewer stands at -z.
"""
import sys, math, random
import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from instr_render import Lib

LIB = Lib(sys.argv[1] if len(sys.argv) > 1 else '/tmp/ldraw')
OUT = sys.argv[2] if len(sys.argv) > 2 else 'alien-tree.ldr'
rng = random.Random(25)

# ---------------------------------------------------------------- colours (LDraw codes)
LIME, GREEN, BGREEN, DKGREEN, OLIVE, YGREEN = 27, 2, 10, 288, 330, 326
RBROWN, DKBROWN, TAN, DKTAN, LBG, DBG = 70, 308, 19, 28, 71, 72
TR_BGREEN, TR_LBLUE, TR_GREEN, TR_CLEAR = 35, 43, 34, 47
PINK, BPINK, MBLUE, BLACK, WHITE = 29, 5, 73, 0, 15
MAZURE, BLBLUE, DKRED, DKTURQ = 322, 212, 320, 3

# Repair pass: lots that can't be ordered in that colour are swapped (part, colour) -> colour.
SUBST = {('2417', OLIVE): DKGREEN, ('2423', BGREEN): LIME, ('2423', YGREEN): LIME,
         ('2518', DKGREEN): GREEN, ('6148', BGREEN): GREEN, ('24866', MBLUE): BLBLUE,
         ('3021', OLIVE): DKGREEN, ('3022', DKGREEN): GREEN, ('3031', DKGREEN): GREEN,
         ('10178', TR_LBLUE): TR_BGREEN, ('3460', DKGREEN): GREEN}

# ---------------------------------------------------------------- part catalogue
BRICKS = {(1, 1): '3005', (1, 2): '3004', (1, 3): '3622', (1, 4): '3010',
          (2, 2): '3003', (2, 3): '3002', (2, 4): '3001'}
TBRICKS = {(1, 1): '6541', (1, 2): '3700', (1, 4): '3701'}           # Technic bricks: holes show
PLATES = {(1, 1): '3024', (1, 2): '3023', (1, 3): '3623', (1, 4): '3710', (1, 6): '3666',
          (1, 8): '3460', (2, 2): '3022', (2, 3): '3021', (2, 4): '3020', (2, 6): '3795',
          (2, 8): '3034', (4, 4): '3031', (4, 6): '3032', (4, 8): '3035', (6, 6): '3958',
          (6, 8): '3036', (8, 8): '41539', (6, 10): '3033', (8, 16): '92438'}
SMALL_PLATES = {k: v for k, v in PLATES.items() if k[0] <= 2 and k[1] <= 4}
TILES = {(1, 1): '3070b', (1, 2): '3069b', (2, 2): '3068b', (1, 3): '63864', (1, 4): '2431'}
WTILES = {(1, 1): '3070b', (1, 2): '3069b', (2, 2): '3068b', (1, 4): '2431'}

_long_x = {}
def long_axis_x(part):
    if part not in _long_x:
        P = np.vstack([p for p, c in LIB.geometry(part + '.dat')[0]])
        ext = P.max(0) - P.min(0)
        _long_x[part] = ext[0] >= ext[2]
    return _long_x[part]

def rotY(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rotX(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rotZ(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

STEPS = []
def step(name):
    STEPS.append((name, [])); return STEPS[-1][1]
def put(lst, colour, pos, part, R=None):
    lst.append((colour, np.asarray(pos, float), np.eye(3) if R is None else R, part))

def put_block(lst, colour, i0, j0, ni, nj, y, cat):
    key = (min(ni, nj), max(ni, nj))
    part = cat[key]
    x = (i0 + ni / 2) * 20; z = (j0 + nj / 2) * 20
    want_x = ni >= nj
    R = np.eye(3) if (long_axis_x(part) == want_x or ni == nj) else rotY(90)
    put(lst, colour, (x, y, z), part, R)

def tile_cells(cells, cat, flip=False, maxsize=None):
    sizes = sorted(cat.keys(), key=lambda s: -s[0] * s[1])
    if maxsize: sizes = [s for s in sizes if s[0] * s[1] <= maxsize]
    left = dict(cells); out = []
    order = sorted(left, key=(lambda c: (c[1], c[0])) if flip else (lambda c: (c[0], c[1])))
    for c in order:
        if c not in left: continue
        col = left[c]; done = False
        for a, b in sizes:
            for ni, nj in (((b, a), (a, b)) if not flip else ((a, b), (b, a))):
                ok = all(left.get((c[0] + di, c[1] + dj)) == col for di in range(ni) for dj in range(nj))
                if ok:
                    for di in range(ni):
                        for dj in range(nj): del left[(c[0] + di, c[1] + dj)]
                    out.append((col, c[0], c[1], ni, nj)); done = True; break
            if done: break
    return out

def noise2(seed, sc=1.0):
    r = random.Random(seed); waves = [(r.uniform(.15, .5) * sc, r.uniform(0, 6.3), r.uniform(0, 6.3)) for _ in range(5)]
    def f(x, z):
        return sum(math.sin(fr * (x * math.cos(th) + z * math.sin(th)) + ph) for fr, th, ph in waves) / 5
    return f

nbr4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
FACE = {(0, -1): 0, (1, 0): 90, (0, 1): 180, (-1, 0): 270}    # rotY(-FACE[d]) turns a slope to face d

def dist_out(cells):
    d = {}; frontier = []
    for c in cells:
        if any((c[0] + a, c[1] + b) not in cells for a, b in nbr4):
            d[c] = 1; frontier.append(c)
    while frontier:
        nf = []
        for c in frontier:
            for a, b in nbr4:
                n = (c[0] + a, c[1] + b)
                if n in cells and n not in d: d[n] = d[c] + 1; nf.append(n)
        frontier = nf
    return d

def seg_dist(x, z, pts):
    best, bt = 99, 0; acc = 0
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        dx, dz = bx - ax, bz - az; L = math.hypot(dx, dz)
        t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (L * L)))
        d = math.hypot(x - ax - t * dx, z - az - t * dz)
        if d < best: best, bt = d, acc + t * L
        acc += L
    return best, bt

# ================================================================ BASE LAYOUT (studs)
I0, I1, J0, J1 = -44, 48, -28, 28
RX, RZ = 38.0, 23.0
def island_r(th):
    return 1 + 0.07 * math.sin(3 * th + 1.0) + 0.05 * math.sin(5 * th + 2.2) + 0.03 * math.sin(9 * th + .4)
def in_mask(i, j):
    x, z = i + .5, j + .5
    th = math.atan2(z / RZ, x / RX)
    return (x / RX) ** 2 + (z / RZ) ** 2 < island_r(th) ** 2
MASK = {(i, j) for i in range(I0, I1) for j in range(J0, J1) if in_mask(i, j)}
DMASK = dist_out(MASK)

# stream: source under the outcrop (back right) -> round past the tree -> out at the front right
STREAM = [(24.5, 13.5), (20, 11), (15, 8), (11.2, 3), (10.8, -3), (12, -9), (18, -12.5), (25, -14), (40, -16)]
STREAM_LEN = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(STREAM, STREAM[1:]))
def stream_hw(x, z, t):
    hw = 2.1 + 0.9 * min(1, t / 18)
    if abs(x - 17) < 2.5 and z > 5: hw = 2.0        # back bridge
    if abs(z + 7.5) < 2.5 and x < 15: hw = 2.0      # front bridge
    return hw
STREAMC = set()
for i in range(I0, I1):
    for j in range(J0, J1):
        d, t = seg_dist(i + .5, j + .5, STREAM)
        if d < stream_hw(i + .5, j + .5, t) and (i, j) in MASK: STREAMC.add((i, j))
CHANNEL = {(i, j) for (i, j) in MASK if seg_dist(i + .5, j + .5, [(4.5, 1.5), (9.5, 1.0)])[0] < 1.05} - STREAMC
OUTCROP = {(i, j) for (i, j) in MASK if ((i + .5 - 26) / 8.0) ** 2 + ((j + .5 - 16.5) / 5.5) ** 2 < 1} - STREAMC
# exit: where the stream centre line leaves the base; the apron pool spreads out from there
EXIT = None
for (ax, az), (bx, bz) in zip(STREAM, STREAM[1:]):
    for t in np.linspace(0, 1, 40):
        x, z = ax + (bx - ax) * t, az + (bz - az) * t
        if EXIT is None and not in_mask(int(math.floor(x)), int(math.floor(z))) and x > 20: EXIT = (x, z)
APRON = set()
for i in range(I0, I1):
    for j in range(J0, J1):
        if (i, j) in MASK: continue
        x, z = i + .5, j + .5
        if ((x - EXIT[0] - 3.5) / 6.5) ** 2 + ((z - EXIT[1] + .5) / 4.5) ** 2 < 1 + .15 * math.sin(3 * x + z): APRON.add((i, j))
GROUND = MASK - STREAMC - CHANNEL
DGROUND = dist_out(GROUND)

# bridges: (axis, fixed coordinate cells, run cells)
def bridge_cells(axis, fixed, centre):
    """6-long, 2-wide bridge over the stream. axis 'x': runs along x at z rows `fixed`."""
    out = []
    for k in range(-3, 3):
        for f in fixed:
            out.append((centre + k, f) if axis == 'x' else (f, centre + k))
    return out
def stream_centre(axis, fixed):
    xs = [c[0] if axis == 'x' else c[1] for c in STREAMC if (c[1] if axis == 'x' else c[0]) == fixed]
    return int(round((min(xs) + max(xs) + 1) / 2))
FB_ROWS = (-8, -7); FB_C = stream_centre('x', -8)
BB_COLS = (16, 17); BB_C = stream_centre('z', 16)
BRIDGES = [('x', FB_ROWS, FB_C), ('z', BB_COLS, BB_C)]
BRIDGE_LEGS = set()
for axis, fixed, cen in BRIDGES:
    for f in fixed:
        for k in (-3, 2):
            BRIDGE_LEGS.add((cen + k, f) if axis == 'x' else (f, cen + k))
for c in BRIDGE_LEGS:            # legs stand on ground
    STREAMC.discard(c); GROUND.add(c)
DGROUND = dist_out(GROUND)

PATH = [[(-13, -23), (-9, -16), (-5, -11), (-2.5, -7.5)],
        [(-5, -11), (1, -9.5), (FB_C - 3.5, -7.5)],
        [(FB_C + 3.5, -7.5), (19, -6), (23, -3)],
        [(14, 3), (16.5, BB_C - 3.5)], [(16.5, BB_C + 3.5), (19, 15)]]
def on_path(i, j):
    return any(seg_dist(i + .5, j + .5, p)[0] < 1.3 for p in PATH)

# ================================================================ BASE BUILD
nrock = noise2(11, 1.4); nmoss = noise2(5, 1.0); nmoss2 = noise2(8, 2.0); nsoil = noise2(17, .8)
s = step('Base: bottom frame')
bottom = {c: DBG for c in MASK if DMASK[c] >= 3}
bottom.update({c: MAZURE for c in APRON})
bottom.update({c: DBG for c in MASK if DMASK[c] < 3 and any((c[0] + a, c[1] + b) in APRON for a, b in nbr4)})
for col, i, j, ni, nj in tile_cells(bottom, PLATES):
    put_block(s, col, i, j, ni, nj, 88, PLATES)

def rock_col(c, n):
    v = nrock(c[0] * 0.7, c[1] * 0.7 + n * 3)
    col = LBG if v > 0.05 else DBG
    if v < -0.45: col = DKTAN
    if 0.45 < v: col = TAN if n == 2 else LBG
    return col

for n in (2, 1, 0):          # n=0 top course (16..40 LDU), n=2 bottom course (64..88)
    s = step(f'Base: wall course {3 - n}')
    region = MASK if n == 2 else (MASK - STREAMC)
    taper = [0.0, 0.3, 0.8][n]
    m = {c for c in region if c not in MASK or DMASK[c] > taper * (0.5 + 0.5 * nrock(c[0] * 1.3 + n * 7, c[1] * 1.3))}
    dm = dist_out(m)
    cells, tcells = {}, {}
    for c in m:
        rim = DMASK[c] <= 2 and dm[c] <= 2
        bank = n < 2 and any((c[0] + a, c[1] + b) in STREAMC for a, b in nbr4)
        if dm[c] == 1 and n == 2 and DMASK[c] <= 2:
            tcells[c] = rock_col(c, n) if nrock(c[0] * .4, c[1] * .4) > -.2 else RBROWN   # Technic band
        elif (dm[c] == 1) or bank:
            cells[c] = rock_col(c, n)
        elif dm[c] == 2 or (rim and dm[c] <= 2):
            cells[c] = LIME
        elif c[0] % 6 == 0 or c[1] % 6 == 0:
            cells[c] = LIME                                  # hidden ribs (T13)
    for col, i, j, ni, nj in tile_cells(tcells, TBRICKS, flip=bool(n % 2)):
        put_block(s, col, i, j, ni, nj, 16 + 24 * n, TBRICKS)
    for col, i, j, ni, nj in tile_cells(cells, BRICKS, flip=bool(n % 2)):
        put_block(s, col, i, j, ni, nj, 16 + 24 * n, BRICKS)

s = step('Base: hidden deck and rock rim')
for col, i, j, ni, nj in tile_cells({c: LIME for c in GROUND | CHANNEL if DGROUND.get(c, 2) >= 2 or c in CHANNEL}, PLATES, flip=True):
    put_block(s, col, i, j, ni, nj, 8, PLATES)
rim = {c: (DBG if nrock(c[0], c[1] * 2) > 0 else LBG) for c in GROUND if DGROUND[c] == 1}
for col, i, j, ni, nj in tile_cells(rim, PLATES):
    put_block(s, col, i, j, ni, nj, 8, PLATES)

# ---------------------------------------------------------------- water
s = step('Stream: bed plates')
for col, i, j, ni, nj in tile_cells({c: MAZURE for c in STREAMC}, PLATES, flip=True):
    put_block(s, col, i, j, ni, nj, 56, PLATES)

# waterfall columns: stream cells right below a drop
FALL1 = {c for c in STREAMC if any((c[0] + a, c[1] + b) in CHANNEL for a, b in nbr4)}
FALL2 = {c for c in STREAMC if any((c[0] + a, c[1] + b) in OUTCROP for a, b in nbr4) and
         math.hypot(c[0] + .5 - STREAM[0][0], c[1] + .5 - STREAM[0][1]) < 3.2}
FALL3 = {c for c in APRON if any((c[0] + a, c[1] + b) in STREAMC for a, b in nbr4)}
FALLS = FALL1 | FALL2

s = step('Stream: water tiles and ripples')
water = {c: TR_LBLUE for c in STREAMC - FALLS}
for col, i, j, ni, nj in tile_cells(water, WTILES):
    put_block(s, col, i, j, ni, nj, 48, WTILES)
for c in rng.sample(sorted(STREAMC - FALLS), 14):                  # ripples: clear 1x2 slopes
    put(s, TR_CLEAR, ((c[0] + .5) * 20, 48, (c[1] + .5) * 20), '54200', rotY(rng.choice((0, 90, 180, 270))))

def fall_column(lst, cells, y_top, y_base):
    """Trans-light-blue brick sheet from the water (y_base) up to the lip (y_top)."""
    for col, i, j, ni, nj in tile_cells({c: TR_LBLUE for c in cells}, PLATES, maxsize=2):
        put_block(lst, col, i, j, ni, nj, y_base, PLATES)
    y = y_base - 24
    while y >= y_top:
        for col, i, j, ni, nj in tile_cells({c: TR_LBLUE for c in cells}, BRICKS, maxsize=2, flip=bool((y // 24) % 2)):
            put_block(lst, col, i, j, ni, nj, y, BRICKS)
        y -= 24

s = step('Waterfall 1: from the tree terrace')
fall_column(s, FALL1, 0, 48)
s = step('Waterfall 2: out of the rock outcrop')
fall_column(s, FALL2, -48, 48)
s = step('Overflow apron and waterfall 3')
for c in FALL3:
    x, z = (c[0] + .5) * 20, (c[1] + .5) * 20
    put(s, TR_LBLUE, (x, 56, z), '3024'); put(s, TR_LBLUE, (x, 48, z), '3024')
    put(s, TR_LBLUE, (x, 64, z), '3005')
apron_ring = dist_out(APRON)
for col, i, j, ni, nj in tile_cells({c: TR_LBLUE for c in APRON - FALL3 if apron_ring[c] > 1}, WTILES):
    put_block(s, col, i, j, ni, nj, 80, WTILES)
s = step('Water: foam at the waterfall feet')
for cells, y in ((FALL1, 48), (FALL2, 48), (FALL3, 88)):
    feet = set()
    for c in cells:
        for a, b in nbr4:
            n_ = (c[0] + a, c[1] + b)
            if (n_ in STREAMC - FALLS) or (y == 88 and n_ in APRON - FALL3 and apron_ring[n_] > 1): feet.add(n_)
    for c in sorted(feet):
        x, z = (c[0] + .5) * 20, (c[1] + .5) * 20
        yy = y if y == 48 else 80
        if rng.random() < .55: put(s, WHITE, (x, yy - 8, z), '6141')
        if rng.random() < .25: put(s, WHITE, (x, yy - 16, z), '3062b')
s = step('Tree terrace: spring channel')
for col, i, j, ni, nj in tile_cells({c: MAZURE for c in CHANNEL}, PLATES):
    put_block(s, col, i, j, ni, nj, 8, PLATES)
for col, i, j, ni, nj in tile_cells({c: TR_LBLUE for c in CHANNEL}, WTILES):
    put_block(s, col, i, j, ni, nj, 0, WTILES)

# ---------------------------------------------------------------- rock outcrop (back right, 2 bricks up)
s = step('Rock outcrop')
dmo = dist_out(OUTCROP)
for k, y in enumerate((-24, -48)):
    cells = {}
    for c in OUTCROP:
        if dmo[c] == 1 or (k == 0 and dmo[c] == 2): cells[c] = rock_col(c, k) if dmo[c] == 1 else LIME
        elif c[0] % 4 == 0 or c[1] % 4 == 0: cells[c] = LIME
    for col, i, j, ni, nj in tile_cells(cells, BRICKS, flip=bool(k)):
        put_block(s, col, i, j, ni, nj, y, BRICKS)
top = {c: (OLIVE if nmoss(c[0], c[1]) > .1 else DKGREEN) for c in OUTCROP if dmo[c] >= 2}
for col, i, j, ni, nj in tile_cells(top, SMALL_PLATES, flip=True):
    put_block(s, col, i, j, ni, nj, -56, PLATES)
for c in OUTCROP:                                        # rim of 45 degree rock slopes
    if dmo[c] != 1: continue
    outs = [(a, b) for a, b in nbr4 if (c[0] + a, c[1] + b) not in OUTCROP]
    if not outs: continue
    a, b = outs[0]
    put(s, LBG if nrock(c[0], c[1]) > 0 else DBG, ((c[0] + .5) * 20, -48, (c[1] + .5) * 20),
        '54200' if rng.random() < .5 else '3070b', rotY(-FACE[(a, b)]))
OUTCROP_TOP = {c for c in OUTCROP if dmo[c] >= 2}

# ---------------------------------------------------------------- moss and path
covered = {(i, j) for i in range(-7, 7) for j in range(-7, 7) if math.hypot(i + .5, j + .5) < 6.2}
s = step('Base: moss and stepping-stone path')
surf = {}
for c in GROUND:
    if c in OUTCROP: surf[c] = LIME if DGROUND[c] > 1 else rock_col(c, 0); continue
    if DGROUND[c] == 1 and nrock(c[0] * 2, c[1]) > 0.25: continue          # bare rock rim
    if on_path(*c) and c not in covered and c not in BRIDGE_LEGS:
        surf[c] = 'path'; continue
    v = nmoss(c[0], c[1]) + 0.5 * nmoss2(c[0], c[1])
    col = OLIVE if v > 0.3 else (GREEN if v < -0.45 else DKGREEN)
    if nsoil(c[0], c[1]) > .55: col = DKTAN
    if math.hypot(c[0], c[1]) < 9 and nsoil(c[0] * 2, c[1] * 2) > .3: col = RBROWN
    surf[c] = col
plates = {c: v for c, v in surf.items() if v != 'path'}
for col, i, j, ni, nj in tile_cells(plates, SMALL_PLATES, flip=True):
    put_block(s, col, i, j, ni, nj, 0, PLATES)
path = {c: (TAN if nmoss2(c[0] * 3, c[1] * 3) > -0.2 else DKTAN) for c, v in surf.items() if v == 'path'}
for col, i, j, ni, nj in tile_cells(path, TILES):
    put_block(s, col, i, j, ni, nj, 0, TILES)
s = step('Base: raised moss tufts')
for c in sorted(plates):
    if c in covered or c in OUTCROP or DGROUND[c] < 2 or rng.random() > .10: continue
    put(s, rng.choice((OLIVE, GREEN, DKGREEN, LIME)), ((c[0] + .5) * 20, -8, (c[1] + .5) * 20), '3024')

s = step('Bridges')
for axis, fixed, cen in BRIDGES:
    R = np.eye(3) if axis == 'x' else rotY(90)
    for f in fixed:
        p = (cen * 20, -24, (f + .5) * 20) if axis == 'x' else ((f + .5) * 20, -24, cen * 20)
        put(s, TAN, p, '3455', R)
    for k in range(-3, 3, 2):
        p = ((cen + k + 1) * 20, -32, (fixed[0] + 1) * 20) if axis == 'x' else ((fixed[0] + 1) * 20, -32, (cen + k + 1) * 20)
        put(s, DKTAN if k == -1 else TAN, p, '3068b')

s = step('Base: rocks on the banks and rim')
bank = [c for c in GROUND if any((c[0] + a, c[1] + b) in STREAMC for a, b in nbr4) and c not in BRIDGE_LEGS and not on_path(*c)]
for c in sorted(bank, key=lambda c: rng.random()):
    if rng.random() > .45: continue
    a, b = [(a, b) for a, b in nbr4 if (c[0] + a, c[1] + b) in STREAMC][0]
    inner = (c[0] - a, c[1] - b)
    if inner not in GROUND or inner in covered: continue
    # stud on the inner cell, slope down over the bank cell, facing the water
    put(s, LBG if nrock(c[0] * 3, c[1]) > 0 else DBG, ((inner[0] + .5) * 20, 0, (inner[1] + .5) * 20), '3040b', rotY(-FACE[(a, b)]))
for c in sorted(GROUND):
    if DGROUND[c] == 1 and c not in surf and rng.random() < 0.6:
        outs = [(a, b) for a, b in nbr4 if (c[0] + a, c[1] + b) not in MASK]
        if not outs: continue
        put(s, DBG if rng.random() < .5 else LBG, ((c[0] + .5) * 20, 0, (c[1] + .5) * 20), '54200', rotY(-FACE[outs[0]]))
for cx, cz in ((-30, -14), (-34, 6), (6, -20), (28, -20), (33, -4), (24, 9)):
    if (cx, cz) not in GROUND: continue
    put(s, DBG, ((cx + .5) * 20, 0, (cz + .5) * 20), '3040b', rotY(rng.choice((0, 90, 180, 270))))
    put(s, LBG, ((cx + 1.5) * 20, 0, (cz + 1) * 20), '3039', rotY(rng.choice((0, 90, 180, 270))))

# ================================================================ TRUNK: 8 BRAIDED 65473 STRANDS
E_T = np.eye(4); E_T[:3, :3] = rotZ(45); E_T[:3, 3] = (21.0883, -50.9117, 0)
def roll4(M, deg):
    R = np.eye(4); R[:3, :3] = rotY(deg); return M @ R
def fwd(M): return M[:3, :3] @ np.array([0, -1.0, 0])
def frame(pos, f):
    f = np.asarray(f, float); f /= np.linalg.norm(f); y = -f
    h = np.array([0, 0, 1.0]) if abs(y[2]) < .9 else np.array([1.0, 0, 0])
    x = np.cross(h, y); x /= np.linalg.norm(x); z = np.cross(x, y)
    M = np.eye(4); M[:3, :3] = np.column_stack([x, y, z]); M[:3, 3] = pos; return M
def densify(pts, step_=4.0):
    pts = [np.asarray(p, float) for p in pts]; out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step_))
        out += [a + (b - a) * (k / n) for k in range(1, n + 1)]
    return np.array(out)
def smooth(pts, n=60):
    P = [np.asarray(p, float) for p in pts]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out

ELBOWS = []                      # (colour, M, own)
JOINTS = {}                      # own -> list of (index in step list, step list, M) for every 32062
def clash(M, own):
    p = M[:3, 3]
    for c, Q, o in ELBOWS:
        if o != own and np.linalg.norm(Q[:3, 3] - p) < 34: return True
    return False
def place_elbow(lst, colour, A, own, axle=True):
    put(lst, colour, A[:3, 3], '65473', A[:3, :3]); ELBOWS.append((colour, A, own))
    if axle:
        put(lst, BLACK, A[:3, 3], '32062', A[:3, :3] @ rotZ(90))
        JOINTS.setdefault(own, []).append((len(lst) - 1, lst, A))
def grow(lst, M, target, colour, own, max_n=40, ground=True, finish=True, first_axle=True):
    T = densify(target); idx = 0
    for n in range(max_n):
        p = M[:3, 3]
        d = np.linalg.norm(T[idx:idx + 60] - p, axis=1); idx += int(d.argmin())
        if np.linalg.norm(T[-1] - p) < 40 or idx >= len(T) - 3: break
        best = None
        for r1 in (0, 90, 180, 270):
            A = roll4(M, r1); E1 = A @ E_T
            for r2 in (0, 90, 180, 270):
                E2 = roll4(E1, r2) @ E_T
                j = min(idx + 27, len(T) - 1); j1 = min(idx + 14, len(T) - 1)
                tan = T[min(j + 4, len(T) - 1)] - T[max(j - 4, 0)]; tan /= max(np.linalg.norm(tan), 1e-9)
                c = np.linalg.norm(E2[:3, 3] - T[j]) + .6 * np.linalg.norm(E1[:3, 3] - T[j1]) + 40 * (1 - fwd(E2) @ tan)
                if ground: c += 6 * max(0, E1[1, 3] + 19) + 6 * max(0, E2[1, 3] + 19)
                if clash(E1, own): c += 300
                if best is None or c < best[0]: best = (c, A, E1)
        _, A, E1 = best
        place_elbow(lst, colour, A, own, axle=first_axle or n > 0)
        M = E1
    if finish:
        def cost(Mx): return 3 * math.degrees(math.acos(max(-1, min(1, -fwd(Mx)[1])))) + np.linalg.norm(Mx[:3, 3] - T[-1]) * .6
        best = (cost(M), []); stack = [(M, [])]
        while stack:
            Mx, seq = stack.pop()
            if len(seq) == 3: continue
            for r in (0, 90, 180, 270):
                A = roll4(Mx, r); E1 = A @ E_T
                if clash(E1, own): continue
                c = cost(E1)
                if c < best[0]: best = (c, seq + [A])
                stack.append((E1, seq + [A]))
        for A in best[1]:
            place_elbow(lst, colour, A, own); M = A @ E_T
    return M

CHORD = 55.1
def reach(lst, M, target, own, want=None, n_min=2, n_max=7, colour=RBROWN, first_axle=True, max_tilt=None):
    """Exhaustive search over elbow roll sequences (4 rolls per elbow) for the chain that ends closest to
    `target`, pointing along `want` (default: straight up). Prunes branches that can no longer arrive.
    Places the best chain and returns its end frame."""
    want = np.array([0, -1.0, 0]) if want is None else np.asarray(want, float) / np.linalg.norm(want)
    target = np.asarray(target, float)
    best = [None, None]
    def cost(Mx, n):
        ang = math.degrees(math.acos(max(-1, min(1, fwd(Mx) @ want))))
        return np.linalg.norm(Mx[:3, 3] - target) + 2.2 * ang + 6 * n
    def dfs(Mx, seq):
        n = len(seq)
        if n >= n_min:
            c = cost(Mx, n)
            if best[0] is None or c < best[0]: best[0], best[1] = c, list(seq)
        if n == n_max: return
        rem = np.linalg.norm(Mx[:3, 3] - target) - CHORD * (n_max - n)
        if best[0] is not None and rem > best[0]: return
        for r in (0, 90, 180, 270):
            A = roll4(Mx, r)
            if clash(A @ E_T, own): continue
            seq.append(A); dfs(A @ E_T, seq); seq.pop()
    dfs(M, [])
    if best[1] is None: return M
    for k, A in enumerate(best[1]):
        place_elbow(lst, colour, A, own, axle=first_axle or k > 0); M = A @ E_T
    return M

# --- dome of leaf platforms: (angle deg, radius LDU, approx top y, rx studs, tiers)
NS = 8
TWIST = 1.15
def a_top(st): return math.radians(st * 45 + 10) + .35 + TWIST
PLATS = {}
for st in range(NS):
    a = math.degrees(a_top(st))
    PLATS[('o', st)] = (a + 6, 380 + rng.uniform(-15, 15), -300 + (st % 2) * 24, 7.0, 3)
    PLATS[('m', st)] = (a - 20, 235 + rng.uniform(-10, 10), -430 + (st % 2) * 40, 5.5, 3)
for q in range(3):
    PLATS[('i', q)] = (q * 120 + 40, 115, -520 + q * 12, 6.0, 3)
PLATS[('t', 0)] = (0, 0, -585, 6.0, 3)

CORE_TOP = -264
limb_ends = {}
ROOT_TIPS = []
def ground_ok(x, z):
    c = (int(math.floor(x / 20)), int(math.floor(z / 20)))
    return c in GROUND and c not in BRIDGE_LEGS and DGROUND.get(c, 0) >= 2
def plat_xyz(key):
    a, r, y, _, _ = PLATS[key]; a = math.radians(a)
    return np.array([r * math.cos(a), y + 40, r * math.sin(a)])

for st in range(NS):
    s = step(f'Trunk: strand {st + 1} (root, trunk, limb and fork)')
    a0 = math.radians(st * 45 + 10)
    tip_r = 400 if st % 2 else 340
    while tip_r > 150 and not (ground_ok(tip_r * math.cos(a0), tip_r * math.sin(a0)) and
                               ground_ok(.7 * tip_r * math.cos(a0 + .1), .7 * tip_r * math.sin(a0 + .1))):
        tip_r -= 15
    wig = .18 if st % 2 else -.15
    pts = [(tip_r * math.cos(a0), -19, tip_r * math.sin(a0)),
           (.62 * tip_r * math.cos(a0 + wig), -19, .62 * tip_r * math.sin(a0 + wig)),
           (150 * math.cos(a0 + .12), -30, 150 * math.sin(a0 + .12)),
           (104 * math.cos(a0 + .35), -70, 104 * math.sin(a0 + .35))]
    for h in range(100, 251, 30):
        a = a0 + .35 + TWIST * (h - 100) / 150
        pts.append((86 * math.cos(a), -h, 86 * math.sin(a)))
    at = a_top(st)
    po, pm = plat_xyz(('o', st)), plat_xyz(('m', st))
    fa = math.atan2(po[2] + pm[2], po[0] + pm[0])
    fork = np.array([165 * math.cos(fa), -300 + (st % 2) * 12, 165 * math.sin(fa)])
    target = smooth(pts, 30)
    start = frame(target[0], np.array(target[3]) - np.array(target[0]))
    M = grow(s, start, target, RBROWN, own=st, max_n=60, finish=False)
    ROOT_TIPS.append(start)
    out = -fwd(start); yaw = math.degrees(math.atan2(-out[2], out[0]))
    for dyaw, back in ((0, 0), (38, 14), (-38, 14)):          # forked root tip: three tail ends (T897)
        p = start[:3, 3] + np.array([0, 8, 0]) - out * back
        put(s, RBROWN, p, '40379', rotY(yaw + 90 + dyaw) @ rotZ(90))
    # limb: from the top of the braid out to the fork, arriving heading outward and up
    hdir = np.array([math.cos(fa), -0.9, math.sin(fa)])
    M = reach(s, M, fork, own=st, want=hdir, n_min=2, n_max=6)
    # fork: 57585 bush, one axle back into this elbow, two out at +/-60 degrees
    f = fwd(M); u = (po - pm) - ((po - pm) @ f) * f
    if np.linalg.norm(u) < 1e-6: u = np.cross(f, [0, 1.0, 0])
    u /= np.linalg.norm(u)
    n_ = np.cross(-f, u)
    put(s, BLACK, M[:3, 3] + f * 10, '57585', np.column_stack([u, n_, -f]))
    hub = M[:3, 3] + f * 10
    for child, sgn in ((('o', st), 1), (('m', st), -1)):
        d = .5 * f + sgn * .866 * u
        Mc = reach(s, frame(hub + d * 10, d), plat_xyz(child), own=100 + st * 2 + (sgn < 0), n_min=2, n_max=7, first_axle=False)
        limb_ends[child] = Mc

s = step('Trunk: hollow core with Technic tie bricks')
TIE_K = (3, 6, 9)
TIES = []                       # (k, face dir, cells, strand)
for k in range(11):
    y = -(k + 1) * 24
    ring = {(i, j): RBROWN for i in range(-3, 3) for j in range(-3, 3) if not (-2 <= i < 2 and -2 <= j < 2)}
    if k in TIE_K:
        for st in range(NS):
            if (st + k) % 3 == 0: continue                  # 2 of every 3 strands get a tie per height
            hgt = -y - 12
            ang = math.radians(st * 45 + 10) + .35 + TWIST * max(0, hgt - 100) / 150
            dx, dz = math.cos(ang), math.sin(ang)
            if abs(dx) > abs(dz):
                face = (1 if dx > 0 else -1, 0); i = 2 if dx > 0 else -3
                j = max(-3, min(1, int(math.floor(dz * 3))))
                cells = [(i, j), (i, j + 1)]
            else:
                face = (0, 1 if dz > 0 else -1); j = 2 if dz > 0 else -3
                i = max(-3, min(1, int(math.floor(dx * 3))))
                cells = [(i, j), (i + 1, j)]
            if all(c in ring for c in cells):
                for c in cells: del ring[c]
                TIES.append((k, face, cells, st, ang))
    for col, i, j, ni, nj in tile_cells(ring, BRICKS, flip=bool(k % 2)):
        put_block(s, col, i, j, ni, nj, y, BRICKS)
    for (kk, face, cells, st, ang) in TIES:
        if kk != k: continue
        cx = (cells[0][0] + cells[1][0] + 1) / 2 * 20; cz = (cells[0][1] + cells[1][1] + 1) / 2 * 20
        R = np.eye(3) if face[0] == 0 else rotY(90)
        put(s, RBROWN, (cx, y, cz), '3700', R)
put_block(s, RBROWN, -3, -3, 6, 6, CORE_TOP - 8, PLATES)

s = step('Trunk: ties from the strands to the core')
NTIE = 0
for (k, face, cells, st, ang) in TIES:
    y = -(k + 1) * 24 + 10                                   # hole centre of the 3700
    cx = (cells[0][0] + cells[1][0] + 1) / 2 * 20 + face[0] * 10; cz = (cells[0][1] + cells[1][1] + 1) / 2 * 20 + face[1] * 10
    # nearest strand joint: swap its 32062 for a 4519 3L axle carrying a 6536 cross block
    best = None
    for idx, lst, A in JOINTS.get(st, []):
        d = np.linalg.norm(A[:3, 3] - np.array([cx, y, cz]))
        if best is None or d < best[0]: best = (d, idx, lst, A)
    if best is None or best[0] > 120: continue
    _, idx, lst, A = best
    col, p, R, part = lst[idx]
    lst[idx] = (col, p, R, '4519')
    face3 = np.array([face[0], 0, face[1]], float)
    put(s, BLACK, A[:3, 3] - face3 * 0, '6536', A[:3, :3] @ rotZ(90))
    put(s, BLACK, np.array([cx, y, cz]) + face3 * 10, '2780', np.eye(3) if face[0] else rotY(90))
    NTIE += 1

s = step('Limbs: inner limbs from the crown')
for q, (cx, cz) in enumerate(((-20, -20), (20, -20), (20, 20), (-20, 20))):
    put(s, RBROWN, (cx, CORE_TOP - 32, cz), '3941')
    key = ('i', q) if q < 3 else ('t', 0)
    tgt = plat_xyz(key)
    ox, oz = cx / 20, cz / 20
    pts = [(cx, CORE_TOP - 32, cz), (cx + ox * 30, CORE_TOP - 110, cz + oz * 30),
           ((tgt[0] + cx) / 2 + ox * 20, (tgt[1] + CORE_TOP) / 2 - 20, (tgt[2] + cz) / 2 + oz * 20),
           tuple(tgt + np.array([0, 70, 0])), tuple(tgt)]
    M = reach(s, frame(np.array(pts[0], float), (ox * .4, -1, oz * .4)), tgt, own=50 + q, n_min=2, n_max=7)
    limb_ends[key] = M

# --- wrapped ribbed vine (Olive Green ribbed hose, segments every 6.25 LDU), two hoses
s = step('Trunk: wrapped ribbed vine')
HOSES = []
def hose_run(lst, pts, colour):
    P = densify(pts, 1.0); acc = [0]
    for a, b in zip(P, P[1:]): acc.append(acc[-1] + np.linalg.norm(b - a))
    acc = np.array(acc); L = acc[-1]; n = int(L // 6.25)
    for k in range(n + 1):
        i = int(np.searchsorted(acc, k * 6.25)); i = min(i, len(P) - 2)
        t = P[i + 1] - P[max(i - 1, 0)]; t /= np.linalg.norm(t)
        y = t; h = np.array([1.0, 0, 0]) if abs(y[0]) < .9 else np.array([0, 0, 1.0])
        x = np.cross(y, h); x /= np.linalg.norm(x); z = np.cross(x, y)
        put(lst, colour, P[i], '71944k01' if k in (0, n) else '71944k02', np.column_stack([x, y, z]))
    HOSES.append((colour, n + 1))
ph0 = math.radians(205)
vine1 = [(150 * math.cos(ph0 - .3), -8, 150 * math.sin(ph0 - .3)), (118 * math.cos(ph0), -20, 118 * math.sin(ph0))]
vine1 += [(114 * math.cos(ph0 + t * 3.4), -20 - t * 150, 114 * math.sin(ph0 + t * 3.4)) for t in np.linspace(.05, 1, 16)]
hose_run(s, smooth(vine1, 12), OLIVE)
ph1 = ph0 + 3.4
vine2 = [(114 * math.cos(ph1 + t * 2.6), -172 - t * 110, 114 * math.sin(ph1 + t * 2.6)) for t in np.linspace(0, 1, 12)]
vine2 += [(150 * math.cos(ph1 + 2.8), -300, 150 * math.sin(ph1 + 2.8))]
hose_run(s, smooth(vine2, 12), OLIVE)

# ================================================================ CANOPY PLATFORMS
PLATFORM_CELLS = []
COLUMN_CELLS = {}
ENDS = {}
NANGLE = 0
order = sorted(limb_ends, key=lambda k: PLATS[k][2], reverse=True)
for key in order:
    M = limb_ends[key]
    p = M[:3, 3]
    tilt = math.degrees(math.acos(max(-1, min(1, -fwd(M)[1]))))
    ci, cj = int(round(p[0] / 20)), int(round(p[2] / 20))
    _, _, _, rx, tiers = PLATS[key]
    s = step(f'Canopy: platform {key[0]}{key[1] + 1}')
    ytop = p[1] - 40
    if tilt > 15:                                  # 157.5 degree angle connector + axle to straighten it
        put(s, BLACK, p, '32016', M[:3, :3]); put(s, BLACK, p, '32062', M[:3, :3] @ rotZ(90)); NANGLE += 1
    put(s, RBROWN, (ci * 20, ytop + 16, cj * 20), '3941')
    ENDS[key] = (ci, cj, ytop, tilt)
    nz = noise2(40 + 'omit'.index(key[0]) * 10 + key[1], 1.6)
    for t in range(tiers):
        r = rx * (1, .68, .38)[t]
        yt = ytop - 40 * t
        cells = {(i, j) for i in range(ci - 10, ci + 10) for j in range(cj - 10, cj + 10)
                 if math.hypot(i + .5 - ci, j + .5 - cj) < r * (1 + .2 * nz(i, j))}
        if t:
            put(s, RBROWN, (ci * 20, yt + 16, cj * 20), '3941')
        for col, i, j, ni, nj in tile_cells({c: DKGREEN for c in cells}, PLATES, flip=False):
            put_block(s, col, i, j, ni, nj, yt + 8, PLATES)
        for col, i, j, ni, nj in tile_cells({c: DKGREEN for c in cells}, PLATES, flip=True):
            put_block(s, col, i, j, ni, nj, yt, PLATES)
        PLATFORM_CELLS.append((key, t, cells, yt))
        if t < tiers - 1:
            COLUMN_CELLS[(key, t)] = {(ci + a, cj + b) for a, b in ((-1, -1), (-1, 0), (0, -1), (0, 0))}

UPPER = {}                      # cells under the next tier up (+1 margin): no tall layers there
for key, t, cells, yt in PLATFORM_CELLS:
    up = [c2 for k2, t2, c2, _ in PLATFORM_CELLS if k2 == key and t2 == t + 1]
    if up: UPPER[(key, t)] = {(i + a, j + b) for (i, j) in up[0] for a in (-1, 0, 1) for b in (-1, 0, 1)}

# bracing: 2x8 plates under neighbouring platforms at the same height (repair pass)
s = step('Canopy: bracing plates between platforms')
NBRACE = 0
base_tiers = [(k, cells, yt) for k, t, cells, yt in PLATFORM_CELLS if t == 0]
for a in range(len(base_tiers)):
    for b in range(a + 1, len(base_tiers)):
        ka, ca, ya = base_tiers[a]; kb, cb, yb = base_tiers[b]
        if abs(ya - yb) > 8: continue
        pairs = [(p, q) for p in ca for q in cb if abs(p[0] - q[0]) + abs(p[1] - q[1]) <= 3]
        if not pairs: continue
        p, q = min(pairs, key=lambda pq: abs(pq[0][0] - pq[1][0]) + abs(pq[0][1] - pq[1][1]))
        mx, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        along_x = abs(p[0] - q[0]) >= abs(p[1] - q[1])
        i0 = int(round(mx - 3.5)) if along_x else int(round(mx - .5))
        j0 = int(round(mz - .5)) if along_x else int(round(mz - 3.5))
        put_block(s, GREEN, i0, j0, 8 if along_x else 2, 2 if along_x else 8, max(ya, yb) + 16, PLATES)
        NBRACE += 1

# ================================================================ LEAVES
LEAF_COLS = {'2417': [DKGREEN] * 3 + [GREEN] * 4 + [BGREEN] * 3 + [LIME] * 2 + [GREEN] * 3,
             '2423': [GREEN] * 3 + [LIME] * 2 + [DKGREEN] * 2}
FOOT = {'2417': [(x, z) for x in range(-2, 3) for z in range(-3, 3)],
        '2423': [(x, z) for x in range(-1, 2) for z in range(-3, 1)]}
TOPSTUDS = {'2417': [(2, 2), (1, 2), (-1, 2), (-2, 2), (2, 1), (-2, 1), (2, 0), (0, 0), (-2, 0), (1, -1), (-1, -1), (1, -2), (-1, -2), (0, -3)],
            '2423': [(0, 0), (-1, -1), (1, -1), (-1, -2), (1, -2), (0, -3)]}
def rot_cell(dx, dz, r):
    for _ in range(r // 90): dx, dz = -dz, dx
    return dx, dz
used = {}
def try_leaf(lst, i, j, key, y, part, r, col, block=()):
    cells = [(i + a, j + b) for a, b in (rot_cell(dx, dz, r) for dx, dz in FOOT[part])]
    if any((c, key) in used or c in block for c in cells): return False
    for c in cells: used[(c, key)] = 1
    put(lst, col, ((i + .5) * 20, y, (j + .5) * 20), part, rotY(r))
    return True
def leaf_col(part, skip=0):
    return rng.choice(LEAF_COLS[part][skip:] if part == '2417' else LEAF_COLS[part])
placed_leaves = []
s = step('Canopy: leaf pads')
for key, t, cells, yt in PLATFORM_CELLS:
    block = COLUMN_CELLS.get((key, t), set())
    for (i, j) in sorted(cells, key=lambda c: rng.random()):
        if (i, j) in block: continue
        for part in ('2417', '2417', '2417', '2423'):
            r = rng.choice((0, 90, 180, 270))
            if try_leaf(s, i, j, (key, t, 0), yt - 8, part, r, leaf_col(part), block):
                placed_leaves.append((key, t, i, j, yt, part, r)); break
s = step('Canopy: second leaf layer, accents and curly shoots')
for (key, t, i, j, yt, part, r) in placed_leaves:
    block = COLUMN_CELLS.get((key, t), set()) | UPPER.get((key, t), set())
    studs = TOPSTUDS[part][:]; rng.shuffle(studs); done = False
    for sx, sz in studs[:4]:
        dx, dz = rot_cell(sx, sz, r)
        p2 = '2417' if rng.random() < .8 else '2423'
        if try_leaf(s, i + dx, j + dz, (key, t, 1), yt - 16, p2, rng.choice((0, 90, 180, 270)), leaf_col(p2, 3), block):
            done = True; break
    dx, dz = rot_cell(*rng.choice(TOPSTUDS[part]), r)
    x, z, y = (i + dx + .5) * 20, (j + dz + .5) * 20, yt - 16
    roll = rng.random()
    if (i + dx, j + dz) in block: roll = 1
    if not done and roll < 0.30:
        if rng.random() < .65:
            put(s, LIME, (x, y, z), '85861'); put(s, LIME, (x, y, z), '1997', rotY(rng.randrange(0, 360, 45)))
        else:
            put(s, GREEN, (x, y, z), '85861'); put(s, GREEN, (x, y - 4, z), '28870', rotY(rng.randrange(0, 360, 45)))
    elif not done and roll < .55:
        put(s, rng.choice((LIME, YGREEN, OLIVE, BGREEN)), (x, y, z), '6141')       # round accent dots
s = step('Canopy: third leaf layer')
for (key, t, i, j, yt, part, r) in placed_leaves:
    if rng.random() < .5: continue
    block = COLUMN_CELLS.get((key, t), set()) | UPPER.get((key, t), set())
    dx, dz = rot_cell(*rng.choice(TOPSTUDS[part]), r)
    p3 = '2417' if rng.random() < .7 else '2423'
    try_leaf(s, i + dx + rng.choice((-1, 1)), j + dz, (key, t, 2), yt - 24, p3, rng.choice((0, 90, 180, 270)), leaf_col(p3, 3), block)
s = step('Canopy: leaf pads hung under the platform rims')
OUTR = {rot_cell(0, -1, r): r for r in (0, 90, 180, 270)}
for key, t, cells, yt in PLATFORM_CELLS:
    rim = [c for c in cells if any((c[0] + a, c[1] + b) not in cells for a, b in nbr4)]
    rng.shuffle(rim)
    for c in rim:
        outs = [(a, b) for a, b in nbr4 if (c[0] + a, c[1] + b) not in cells]
        p_ = '2417' if rng.random() < .75 else '2423'
        try_leaf(s, c[0], c[1], (key, t, 'u'), yt + 16, p_, OUTR[outs[0]], leaf_col(p_))

# ================================================================ TWIGS, LANTERNS, HANGING VINES
s = step('Canopy: bent liftarm twigs under the outer platforms')
NTWIG = 0
for key, t, cells, yt in PLATFORM_CELLS:
    if t != 0 or key[0] not in 'om': continue
    ci, cj, _, _ = ENDS[key]
    ox, oz = ci, cj; n = math.hypot(ox, oz)
    d = (1 if ox > 0 else -1, 0) if abs(ox) > abs(oz) else (0, 1 if oz > 0 else -1)
    perp = (d[1], d[0])
    for side in ((-2,) if key[0] == 'm' else (-3, 2)):
        # 2x4 Technic plate under the rim, long side pointing out, 4 cells ending one cell in from the rim
        rim_k = max(k for k in range(0, 12) if (ci + d[0] * k + perp[0] * side, cj + d[1] * k + perp[1] * side) in cells)
        cells4 = [(ci + d[0] * (rim_k - 3 - m) + perp[0] * (side + w), cj + d[1] * (rim_k - 1 - m) + perp[1] * (side + w)) for m in range(4) for w in (0, 1)]
        if not all(c in cells for c in cells4): continue
        cx = (sum(c[0] for c in cells4) / 8 + .5) * 20; cz = (sum(c[1] for c in cells4) / 8 + .5) * 20
        Rp = np.eye(3) if d[1] == 0 else rotY(90)
        put(s, BLACK, (cx, yt + 16, cz), '3709b', Rp)
        dv = np.array([d[0], 0, d[1]], float); pv = np.array([perp[0], 0, perp[1]], float)
        hole0 = np.array([cx, yt + 34, cz])                       # plate centre hole
        theta = math.degrees(math.atan2(d[0], d[1]))
        RL = rotY(theta) @ (rotZ(180) if rng.random() < .5 else np.eye(3))
        put(s, RBROWN, hole0, '6629' if key[0] == 'o' else '32348', RL)
        for k in (0, 1):
            put(s, BLACK, hole0 + dv * 20 * k + np.array([0, -10, 0]), '2780', rotZ(90))
        NTWIG += 1

s = step('Canopy: hanging gem lanterns')
NLANT = 0
for key, t, cells, yt in PLATFORM_CELLS:
    if t != 0 or key[0] not in 'om' or (key[0] == 'm' and key[1] % 2): continue
    edge = [c for c in cells if math.hypot(c[0], c[1]) > (14 if key[0] == 'o' else 8)]
    rng.shuffle(edge); taken = []
    for (i, j) in edge:
        if len(taken) >= (2 if key[0] == 'o' else 1): break
        if any(math.hypot(i - a, j - b) < 6 for a, b in taken): continue
        if any((i + a, j + b) not in cells for a in (-1, 0, 1) for b in (-1, 0, 1)): continue
        taken.append((i, j))
        x, z, yb = (i + .5) * 20, (j + .5) * 20 + 10, yt + 16
        put(s, BLACK, (x, yb + 8, z - 10), '2540', rotX(180))
        links = rng.choice((3, 4, 5))
        for n in range(links):
            put(s, BLACK, (x, yb + 22 + 31 * n, z), '48729b', rotY(90 * (n % 2)))
        yl = yb + 22 + 31 * (links - 1)
        put(s, BLACK, (x, yl + 28, z), '85861', rotX(180))
        put(s, TR_BGREEN, (x, yl + 34, z), '30153', rotX(180))
        NLANT += 1

s = step('Canopy: hanging vines')
NVINE = 0
for key, t, cells, yt in PLATFORM_CELLS:
    if t != 0 or key[0] != 'o' or key[1] % 2 == 0: continue
    ci, cj, _, _ = ENDS[key]
    inner = [c for c in cells if math.hypot(c[0], c[1]) < math.hypot(ci, cj) - 2 and
             all((c[0] + a, c[1] + b) in cells for a in (-1, 0, 1) for b in (-1, 0, 1))]
    if not inner: continue
    c = min(inner, key=lambda c: math.hypot(c[0], c[1]))
    x, z = (c[0] + .5) * 20, (c[1] + .5) * 20
    yaw = math.degrees(math.atan2(-cj, ci))
    put(s, OLIVE, (x, yt + 16, z), '4085c', rotX(180) @ rotY(yaw))
    put(s, OLIVE, (x, yt + 30, z), '2488', rotY(yaw + 90))
    NVINE += 1

# ================================================================ GROUND DETAIL
def free(i, j, r=30):
    c = (i, j)
    if c not in surf or surf[c] == 'path' or c in covered or c in OUTCROP: return False
    return all(np.linalg.norm(Q[:3, 3][[0, 2]] - ((i + .5) * 20, (j + .5) * 20)) > r or Q[1, 3] < -60 for _, Q, _ in ELBOWS)

s = step('Ground: palm and fern trees')
for (fx, fz, hgt) in ((-13, -15, 2), (-31, 5, 4)):
    for k in range(hgt):
        put(s, RBROWN, ((fx + .5) * 20, -24 * (k + 1), (fz + .5) * 20), '3062b')
    ytop = -24 * hgt
    for n, ang in enumerate(range(0, 360, 60)):
        put(s, GREEN, ((fx + .5) * 20, ytop - 8 * (n % 2), (fz + .5) * 20), '2518', rotY(ang + 15) @ rotZ(-14))
    put(s, DKGREEN, ((fx + .5) * 20, ytop - 24, (fz + .5) * 20), '3062b')
    for n, ang in enumerate(range(30, 390, 90)):
        put(s, GREEN, ((fx + .5) * 20, ytop - 24, (fz + .5) * 20), '6148', rotY(ang) @ rotZ(-30))
for (fx, fz) in ((-24, -9), (-20, 12), (5, 16), (28, 2), (-36, -4)):
    if not free(fx, fz): continue
    put(s, DKGREEN, ((fx + .5) * 20, -24, (fz + .5) * 20), '3062b')
    for n, ang in enumerate(range(0, 360, 90)):
        put(s, GREEN, ((fx + .5) * 20, -24, (fz + .5) * 20), '6148', rotY(ang + 20) @ rotZ(-20))

s = step('Ground: crystal clusters')
def cluster(cx, cz, crystals, small):
    """Crystals stand on a little grey rock mound: 2x2 bricks under the tall ones, 45 degree slopes round it."""
    for dx, dz, col, h in crystals:
        x, z = (cx + dx + 1) * 20, (cz + dz + 1) * 20
        for k in range(h):
            put(s, DBG if (dx + k) % 2 else LBG, (x, -24 * (k + 1), z), '3003')
        y = -24 * h
        put(s, col, (x, y, z), '30213', rotY(rng.randrange(0, 360, 90)))
    for dx, dz, col in small:
        put(s, col, ((cx + dx + .5) * 20, 0, (cz + dz + .5) * 20), '30385', rotY(rng.randrange(0, 360, 90)))
    for (dx, dz, face) in ((-1, 0, (-1, 0)), (3, 0, (1, 0)), (1, -1, (0, -1)), (0, 3, (0, 1))):
        put(s, LBG, ((cx + dx + .5) * 20, 0, (cz + dz + .5) * 20), '3040b', rotY(-FACE[face]))
cluster(15, 1, [(0, 0, TR_LBLUE, 1), (2, 1, TR_LBLUE, 2), (1, -2, TR_BGREEN, 0)],
        [(-1, 1, TR_LBLUE), (3, -1, TR_BGREEN), (0, 3, TR_LBLUE)])
cluster(33, 6, [(0, 0, TR_BGREEN, 2), (2, -1, TR_BGREEN, 1), (-2, 1, TR_BGREEN, 0), (0, 2, TR_BGREEN, 1)],
        [(1, 3, TR_BGREEN), (-1, -2, TR_BGREEN), (3, 1, TR_GREEN)])

s = step('Ground: boulder, coral and fiddleheads')
put(s, DBG, ((-9 + 1.5) * 20, 0, (-13 + 1.5) * 20), '44359')
for dx, dz in ((0, 0), (1, 0), (0, 1), (1, 1)):                     # teal coral clump
    x, z = (-5 + dx + .5) * 20, (-16 + dz + .5) * 20
    put(s, DKTURQ, (x, 0, z), '85861'); put(s, DKTURQ, (x, 0, z), '1997', rotY(rng.randrange(0, 360, 45)))
spots = [c for c in GROUND if DGROUND[c] > 2 and free(*c)]
rng.shuffle(spots)
for c in spots[:60]:
    x, z = (c[0] + .5) * 20, (c[1] + .5) * 20
    r = rng.random()
    if r < .22: put(s, rng.choice((BPINK, PINK, BLBLUE)), (x, -8, z), '24866')
    elif r < .30: put(s, rng.choice((BPINK, PINK)), (x, -2, z), '3742')
    elif r < .48: put(s, rng.choice((BGREEN, LIME, DKGREEN)), (x, 0, z), '15279', rotY(rng.randrange(0, 360, 90)))
    elif r < .58: put(s, DKRED, (x, -8, z), '32607', rotY(rng.randrange(0, 360, 90)))
    elif r < .68: put(s, rng.choice((BGREEN, LIME)), (x, 0, z), '33183', rotY(rng.randrange(0, 360, 90)))
    elif r < .76: put(s, MAZURE, (x, 0, z), '15279', rotY(rng.randrange(0, 360, 90)))
    else:
        if rng.random() < .5: continue
        col = rng.choice((LIME, OLIVE, OLIVE, BPINK, DKTURQ))
        put(s, col, (x, -8, z), '85861'); put(s, col, (x, -8, z), '1997', rotY(rng.randrange(0, 360, 90)))

# ================================================================ write
lines = ['0 FILE alien-tree.ldr', '0 Alien Tree', '0 Name: alien-tree.ldr',
         '0 Author: Chief Ara MOC pipeline (generated by tools/gen_tree_v3.py)', '0 !LDRAW_ORG Unofficial_Model', '']
total = 0
from collections import Counter
cnt = Counter()
for name, lst in STEPS:
    if not lst: continue
    lines.append(f'0 // {name}')
    for col, p, R, part in lst:
        col = SUBST.get((part, col), col)
        if col == DKBROWN: col = RBROWN
        lines.append('1 %d %s %s %s.dat' % (col, ' '.join('%g' % round(v, 3) for v in p), ' '.join('%g' % round(v, 6) for v in R.flatten()), part))
        total += 1; cnt[(part, col)] += 1
    lines.append('0 STEP')
open(OUT, 'w').write('\n'.join(lines) + '\n')
print(f'{total} placements, {len(cnt)} part/colour lines, {len([1 for n, l in STEPS if l])} steps, {len(ELBOWS)} elbows -> {OUT}')
print(f'base {len(MASK)} cells, stream {len(STREAMC)}, falls {len(FALL1)}/{len(FALL2)}/{len(FALL3)}, apron {len(APRON)}, outcrop {len(OUTCROP)}')
print(f'ties {NTIE}, angle connectors {NANGLE}, bracing plates {NBRACE}, twigs {NTWIG}, lanterns {NLANT}, vines {NVINE}, hoses {HOSES}')
for key in order:
    ci, cj, ytop, tilt = ENDS[key]
    print('platform', key, 'at', (ci, cj, round(ytop)), 'limb tilt %.0f' % tilt)

#!/usr/bin/env python3
"""Generate the Alien Tree MOC as an LDraw model.

    python3 gen_tree.py LDRAWDIR out.ldr

Approach (SNOT Bot techniques in brackets):
  * Island base: Lime-27 bottom frame, rock walls 2 studs thick in LBG/DBG/Dark Tan/Reddish Brown
    bricks (2x4 max), hidden Lime-27 ribs (T13/T16), a hidden Lime plate deck and a moss surface
    of plates with a tan tile path (T105, T74, T174).
  * Trunk, limbs, roots and the canopy frame are voxel-sculpted on the stud grid: one voxel is
    1 stud x 1 stud x 1 brick. Visible voxels get the show colour; the next layer in is Lime 27;
    deeper voxels are left out, so everything is hollow (T300, T436).
    Trunk = 6 twisting strands with Dark Brown seams + an Olive spiral vine (braided trunk,
    NEEDS ENTRY). Corner voxels use 1x1 round bricks so the strands read as ropes.
  * Canopy = overlapping dome rafts carried on the limbs, carpeted with 2417/2423 leaf pads in
    six greens (T996, T898), plus 1997/28870 curly shoots on 85861 open studs.
  * Lanterns: 2540 handle plate under a raft -> 48729b clip -> 85861 stud-down -> 30153 gem
    (SNOT Bot's fix). Dangling roots: 80497 over the cliff edge (T897).
"""
import sys, math, random
import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from instr_render import Lib

LIB = Lib(sys.argv[1] if len(sys.argv) > 1 else '/tmp/ldraw')
OUT = sys.argv[2] if len(sys.argv) > 2 else 'alien-tree.ldr'
rng = random.Random(21)

# ---------------------------------------------------------------- colours
LIME, GREEN, BGREEN, DKGREEN, OLIVE, YGREEN = 27, 2, 10, 288, 330, 326
RBROWN, DKBROWN, TAN, DKTAN, LBG, DBG = 70, 308, 19, 28, 71, 72
TR_BGREEN, TR_LBLUE, TR_GREEN = 35, 43, 34
PINK, BPINK, MBLUE, BLACK = 29, 5, 73, 0

# ---------------------------------------------------------------- part catalogue
BRICKS = {(1, 1): '3005', (1, 2): '3004', (1, 3): '3622', (1, 4): '3010',
          (2, 2): '3003', (2, 3): '3002', (2, 4): '3001'}
PLATES = {(1, 1): '3024', (1, 2): '3023', (1, 3): '3623', (1, 4): '3710', (1, 6): '3666',
          (1, 8): '3460', (2, 2): '3022', (2, 3): '3021', (2, 4): '3020', (2, 6): '3795',
          (2, 8): '3034', (4, 4): '3031', (4, 6): '3032', (4, 8): '3035', (6, 6): '3958',
          (6, 8): '3036', (8, 8): '41539', (6, 10): '3033', (8, 16): '92438'}
SMALL_PLATES = {k: v for k, v in PLATES.items() if k[0] <= 2 and k[1] <= 4}
TILES = {(1, 1): '3070b', (1, 2): '3069b', (2, 2): '3068b', (1, 3): '63864', (1, 4): '2431'}

_long_x = {}
def long_axis_x(part):
    """True if the part's longer footprint side runs along LDraw X."""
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

STEPS = []          # list of (name, [(colour, pos, R, part)])
def step(name):
    STEPS.append((name, [])); return STEPS[-1][1]
def put(lst, colour, pos, part, R=None):
    lst.append((colour, np.asarray(pos, float), np.eye(3) if R is None else R, part))

def put_block(lst, colour, i0, j0, ni, nj, y, cat):
    """Place a rectangular brick/plate covering cells [i0,i0+ni) x [j0,j0+nj); y = top face (LDU)."""
    key = (min(ni, nj), max(ni, nj))
    part = cat[key]
    x = (i0 + ni / 2) * 20; z = (j0 + nj / 2) * 20
    want_x = ni >= nj
    R = np.eye(3) if (long_axis_x(part) == want_x or ni == nj) else rotY(90)
    put(lst, colour, (x, y, z), part, R)

def tile_cells(cells, cat, flip=False, maxsize=None):
    """Greedy tiling. cells: dict (i,j)->colour. Returns list of (colour,i0,j0,ni,nj)."""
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
    r = random.Random(seed); waves = [(r.uniform(.15, .5) * sc, r.uniform(0, 6.3), r.uniform(0, 6.3), r.uniform(0, 6.3)) for _ in range(5)]
    def f(x, z):
        return sum(math.sin(fr * (x * math.cos(th) + z * math.sin(th)) + ph) for fr, th, ph, _ in waves) / 5
    return f

# ---------------------------------------------------------------- grid
I0, I1, J0, J1, K = -34, 34, -30, 30, 40
NI, NJ = I1 - I0, J1 - J0
def cell_ok(i, j): return I0 <= i < I1 and J0 <= j < J1

# ---------------------------------------------------------------- island mask
RX, RZ = 21.0, 17.0
nb = noise2(3)
def island_r(th):
    return 1 + 0.10 * math.sin(3 * th + 1.0) + 0.07 * math.sin(5 * th + 2.2) + 0.04 * math.sin(9 * th + .4)
def in_mask(i, j, shrink=0.0):
    x, z = i + .5, j + .5
    th = math.atan2(z / RZ, x / RX)
    return (x / RX) ** 2 + (z / RZ) ** 2 < (island_r(th) - shrink / RZ) ** 2
MASK = {(i, j) for i in range(I0, I1) for j in range(J0, J1) if in_mask(i, j)}
def dist_out(cells):
    """Chebyshev-ish distance (4-neighbour BFS) from outside, for a set of cells."""
    d = {}; frontier = []
    for c in cells:
        if any((c[0] + a, c[1] + b) not in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            d[c] = 1; frontier.append(c)
    while frontier:
        nf = []
        for c in frontier:
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + a, c[1] + b)
                if n in cells and n not in d: d[n] = d[c] + 1; nf.append(n)
        frontier = nf
    return d
DMASK = dist_out(MASK)

# path: polyline from the front edge to the trunk
PATH_PTS = [(6, 17), (5, 13), (3, 10), (4, 7), (2.5, 4.5)]
def near_path(i, j, w=1.25):
    x, z = i + .5, j + .5; best = 99
    for (ax, az), (bx, bz) in zip(PATH_PTS, PATH_PTS[1:]):
        dx, dz = bx - ax, bz - az; t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(x - ax - t * dx, z - az - t * dz))
    return best < w

# ================================================================ BASE
nrock = noise2(11, 1.4); nmoss = noise2(5, 1.0); nmoss2 = noise2(8, 2.0)
s = step('Base: bottom frame')
bottom = {c: DBG for c in MASK if DMASK[c] >= 3}
for col, i, j, ni, nj in tile_cells(bottom, PLATES):
    put_block(s, col, i, j, ni, nj, 88, PLATES)

layer_masks = []
for n in range(3):           # n=0 is the top brick layer
    taper = [0.0, 0.6, 1.6][n]
    m = {c for c in MASK if DMASK[c] > taper + 1.2 * (0.5 + 0.5 * nrock(c[0] * 1.3 + n * 7, c[1] * 1.3))}
    layer_masks.append(m)
for n in (2, 1, 0):
    s = step(f'Base: rock wall course {3 - n}')
    m = layer_masks[n]; dm = dist_out(m); cells = {}
    for c in m:
        if dm[c] <= 2:
            v = nrock(c[0] * 0.7, c[1] * 0.7 + n * 3)
            col = LBG if v > 0.05 else DBG
            if n == 0 and v < -0.35: col = DKTAN
            if (c[0] - 6) ** 2 + (c[1] - 12) ** 2 < 30 and dm[c] == 1: col = RBROWN    # brown soil chunk
            if dm[c] == 2: col = LIME
            cells[c] = col
        elif c[0] % 6 == 0 or c[1] % 6 == 0:
            cells[c] = LIME                                                      # hidden ribs (T13)
    for col, i, j, ni, nj in tile_cells(cells, BRICKS, flip=bool(n % 2)):
        put_block(s, col, i, j, ni, nj, 16 + 24 * n, BRICKS)

s = step('Base: hidden deck')
for col, i, j, ni, nj in tile_cells({c: LIME for c in MASK if DMASK[c] >= 2}, PLATES, flip=True):
    put_block(s, col, i, j, ni, nj, 8, PLATES)
s = step('Base: rock rim')
rim = {c: (DBG if nrock(c[0], c[1] * 2) > 0 else LBG) for c in MASK if DMASK[c] == 1}
for col, i, j, ni, nj in tile_cells(rim, PLATES):
    put_block(s, col, i, j, ni, nj, 8, PLATES)

# ================================================================ VOXELS (trunk, limbs, roots, canopy)
gi, gj, gk = np.meshgrid(np.arange(I0, I1), np.arange(J0, J1), np.arange(K), indexing='ij')
X, Z, Y = gi + .5, gj + .5, (gk + .5) * 1.2           # studs; Y up
label = np.zeros(X.shape, int); best = np.full(X.shape, 9.0); second = np.full(X.shape, 9.0)

def stamp_segment(p, q, r0, r1, lab, yscale=1.0):
    """Capsule from p to q (studs, Y up) with radius r0->r1; nearest-strand bookkeeping."""
    global label, best, second
    p = np.array(p, float); q = np.array(q, float); d = q - p
    lo = np.minimum(p, q) - max(r0, r1) - 1; hi = np.maximum(p, q) + max(r0, r1) + 1
    sel = (X >= lo[0]) & (X <= hi[0]) & (Z >= lo[2]) & (Z <= hi[2]) & (Y >= lo[1] - 2) & (Y <= hi[1] + 2)
    px, py, pz = X[sel] - p[0], Y[sel] - p[1], Z[sel] - p[2]
    t = np.clip((px * d[0] + py * d[1] + pz * d[2]) / max(d @ d, 1e-9), 0, 1)
    ex, ey, ez = px - t * d[0], (py - t * d[1]) * yscale, pz - t * d[2]
    rr = r0 + (r1 - r0) * t
    nd = np.sqrt(ex * ex + ey * ey + ez * ez) / rr           # <1 inside
    b = best[sel]; l = label[sel]; s2 = second[sel]
    closer = nd < b
    same = l == lab
    s2 = np.where(closer & ~same, b, np.where(~closer & ~same, np.minimum(s2, nd), s2))
    l = np.where(closer, lab, l); b = np.where(closer, nd, b)
    best[sel] = b; label[sel] = l; second[sel] = s2

def stamp_path(pts, r0, r1, lab, yscale=1.0, n=10):
    pts = np.array(pts, float)
    # quadratic/cubic bezier through control points
    def bez(t):
        P = pts.copy()
        while len(P) > 1: P = P[:-1] * (1 - t) + P[1:] * t
        return P[0]
    prev = bez(0)
    for k in range(1, n + 1):
        t = k / n; cur = bez(t)
        stamp_segment(prev, cur, r0 + (r1 - r0) * (k - 1) / n, r0 + (r1 - r0) * t, lab, yscale)
        prev = cur

# --- trunk strands
TRUNK_TOP = 14
NS = 6
def strand_pos(s_, k):
    t = k / TRUNK_TOP
    a = 2 * math.pi * s_ / NS + 2.6 * t
    rc = 2.3 + 2.6 * max(0, 1 - k / 5.0) ** 2 + 1.6 * max(0, (k - 9) / 5) ** 2
    return (rc * math.cos(a), k * 1.2, rc * math.sin(a))
for s_ in range(NS):
    for k in range(TRUNK_TOP):
        stamp_segment(strand_pos(s_, k), strand_pos(s_, k + 1), 1.75 - .25 * k / TRUNK_TOP + .5 * max(0, 1 - k / 4), 1.75 - .25 * (k + 1) / TRUNK_TOP + .5 * max(0, 1 - (k + 1) / 4), 1 + s_)
# spiral vine (opposite twist), sits on the trunk skin
def vine_pos(k):
    a = 1.0 - 4.2 * k / TRUNK_TOP
    rc = 3.85 + 2.9 * max(0, 1 - k / 5.0) ** 2
    return (rc * math.cos(a), k * 1.2 + .6, rc * math.sin(a))
for k in range(1, 12):
    stamp_segment(vine_pos(k), vine_pos(k + 1), .62, .62, 50)

# --- canopy rafts: flat leaf platforms at staggered heights, each carried by its own limb
#     (cx, cz, base layer, rx, rz, ry studs)
RAFTS = []
def ring(n, rad, k0, kvar, rx, phase, sq=0.92):
    for a in range(n):
        th = math.radians(a * 360 / n + phase + rng.uniform(-7, 7)); rr = rad + rng.uniform(-1.2, 1.2)
        RAFTS.append((rr * math.cos(th), rr * math.sin(th) * sq, k0 + rng.randint(0, kvar), rx + rng.uniform(-.8, .8), rx + rng.uniform(-.8, .8), 1.25))
ring(12, 21.5, 18, 2, 7.0, 10)
ring(8, 13.5, 23, 1, 6.8, 35)
ring(4, 6.0, 28, 1, 6.2, 80)
RAFTS.append((0.0, 0.0, 32, 5.5, 5.5, 1.25))
nraft = noise2(17, 1.3)
for r_i, (cx, cz, k0, rx, rz, ry) in enumerate(RAFTS):
    cy = k0 * 1.2 + ry
    nd = np.sqrt(((X - cx) / rx) ** 2 + ((Z - cz) / rz) ** 2 + ((Y - cy) / ry) ** 4)
    nd = nd - 0.07 * np.sin(X * 1.7 + r_i) * np.cos(Z * 1.3)
    m = nd < best
    lab = 100
    second = np.where(m & (label != lab), best, second)
    label = np.where(m, lab, label); best = np.where(m, nd, best)

# --- limbs: from the trunk crown out to each raft's underside
for r_i, (cx, cz, k0, rx, rz, ry) in enumerate(RAFTS):
    th = math.atan2(cz, cx)
    s_ = int(round(((th - 2.6) % (2 * math.pi)) / (2 * math.pi) * NS)) % NS
    p0 = strand_pos(s_, TRUNK_TOP - 3)
    p1 = strand_pos(s_, TRUNK_TOP)
    mid = (p1[0] + (cx - p1[0]) * .45, (p1[1] + k0 * 1.2) / 2 + 1.5, p1[2] + (cz - p1[2]) * .45)
    end = (cx, k0 * 1.2 + .5, cz)
    stamp_path([p0, p1, mid, end], 1.5, 0.85, 10 + r_i, n=14)

# --- roots: flat, from the strand feet out over the ground; some run off the edge
ROOTS = []
for a, L in ((15, 13), (60, 10), (100, 15), (140, 9), (185, 14), (225, 11), (265, 16), (300, 10), (335, 12)):
    th = math.radians(a)
    end = (L * math.cos(th) * RX / 17, L * math.sin(th))
    ROOTS.append((th, end))
for r_i, (th, (ex, ez)) in enumerate(ROOTS):
    sx, sz = 3.2 * math.cos(th), 3.2 * math.sin(th)
    wob = 1.5 * (1 if r_i % 2 else -1)
    mx = (sx + ex) / 2 - wob * math.sin(th); mz = (sz + ez) / 2 + wob * math.cos(th)
    stamp_path([(sx, 2.4, sz), (sx * 1.6, 0.9, sz * 1.6), (mx, 0.6, mz), (ex, 0.4, ez)], 2.3, 0.8, 200 + r_i, yscale=1.0, n=12)

occ = best < 1.0
# roots only on the island (the canopy may overhang it)
for (i, j) in [(i, j) for i in range(I0, I1) for j in range(J0, J1) if (i, j) not in MASK]:
    occ[i - I0, j - J0, :] &= label[i - I0, j - J0, :] < 200      # roots stay on the island

def colour_of(ii, jj, kk):
    lab = label[ii, jj, kk]
    if lab == 50: return OLIVE
    if lab == 100: return DKGREEN
    if lab >= 200: return RBROWN
    if 1 <= lab <= NS and second[ii, jj, kk] - best[ii, jj, kk] < 0.16: return DKBROWN   # seam between strands
    return RBROWN

def empty(ii, jj, kk):
    if not (0 <= ii < NI and 0 <= jj < NJ): return True
    if kk < 0: return False          # the ground
    if kk >= K: return True
    return not occ[ii, jj, kk]

VOX = {}      # (i,j,k) -> colour  (only bricks actually placed)
nbr4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
for ii, jj, kk in zip(*np.nonzero(occ)):
    vis = any(empty(ii + a, jj + b, kk) for a, b in nbr4) or empty(ii, jj, kk + 1) or empty(ii, jj, kk - 1)
    if vis:
        VOX[(ii + I0, jj + J0, kk)] = colour_of(ii, jj, kk)
        continue
    # one layer in: hidden Lime filler; deeper: hollow, except the T890-style spine
    near = any(empty(ii + a, jj + b, kk) for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2)) or empty(ii, jj, kk + 2)
    spine = abs(ii + I0 + .5) < 1.1 and abs(jj + J0 + .5) < 1.1 and kk <= TRUNK_TOP + 6
    if near or spine:
        VOX[(ii + I0, jj + J0, kk)] = LIME

# SNOT side studs (87087) on the canopy frame's outer walls, each carrying a 2417 leaf pad flat
# against the wall, so the walls disappear under leaves
SIDE = {}          # (i,j,k) -> (dx,dz)
side_c = [(c, d) for c, col in VOX.items() if col == DKGREEN for d in nbr4
          if (c[0] + d[0], c[1] + d[1], c[2]) not in VOX and occ[c[0] - I0, c[1] - J0, c[2]]
          and (c[0], c[1], c[2] + 1) in VOX]
rng.shuffle(side_c)
side_acc = []
for c, d in side_c:
    if c in SIDE: continue
    plane = c[0] if d[0] else c[1]; u = c[1] if d[0] else c[0]
    if any(dd == d and abs(pl - plane) <= 2 and abs(uu - u) < 3 and abs(kk - c[2]) < 3 for dd, pl, uu, kk in side_acc): continue
    side_acc.append((d, plane, u, c[2])); SIDE[c] = d

def is_round_corner(i, j, k, col):
    if col in (LIME, DKGREEN): return False
    ex = [(i + a, j + b, k) not in VOX for a, b in nbr4]
    return (ex[0] or ex[1]) and (ex[2] or ex[3])

groups = [('Trunk & roots', lambda k: k <= TRUNK_TOP), ('Limbs & canopy frame', lambda k: k > TRUNK_TOP)]
for gname, gsel in groups:
    for k in range(K):
        if not gsel(k): continue
        layer = {(i, j): c for (i, j, kk), c in VOX.items() if kk == k}
        if not layer: continue
        s = step(f'{gname}: layer {k + 1}')
        y = -(k + 1) * 24
        rest = {}
        for (i, j), c in layer.items():
            if (i, j, k) in SIDE:
                dx, dz = SIDE[(i, j, k)]
                put(s, c, ((i + .5) * 20, y, (j + .5) * 20), '87087', rotY(math.degrees(math.atan2(-dx, -dz))))
                continue
            if is_round_corner(i, j, k, c):
                put(s, c, ((i + .5) * 20, y, (j + .5) * 20), '3062b')
            else:
                rest[(i, j)] = c
        for col, i, j, ni, nj in tile_cells(rest, BRICKS, flip=bool(k % 2)):
            put_block(s, col, i, j, ni, nj, y, BRICKS)

# ================================================================ SURFACE (moss + path), after voxels so we know what's covered
s = step('Base: moss and path')
covered = {(i, j) for (i, j, k) in VOX if k == 0}
surf = {}
for c in MASK:
    if DMASK[c] == 1 and nrock(c[0] * 2, c[1]) > 0.25:
        continue                              # bare rock rim shows
    if near_path(*c) and c not in covered:
        surf[c] = 'path'; continue
    v = nmoss(c[0], c[1]) + 0.5 * nmoss2(c[0], c[1])
    surf[c] = OLIVE if v > 0.35 else (GREEN if v < -0.45 else DKGREEN)
plates = {c: v for c, v in surf.items() if v != 'path'}
for col, i, j, ni, nj in tile_cells(plates, SMALL_PLATES, flip=True):
    put_block(s, col, i, j, ni, nj, 0, PLATES)
path = {c: (TAN if nmoss2(c[0] * 3, c[1] * 3) > -0.2 else DKTAN) for c, v in surf.items() if v == 'path'}
for col, i, j, ni, nj in tile_cells(path, TILES, flip=False):
    put_block(s, col, i, j, ni, nj, 0, TILES)
# rim cheese slopes (rock chips) on bare rim cells
s = step('Base: rock chips')
for c in MASK:
    if DMASK[c] == 1 and c not in surf and rng.random() < 0.55:
        # outward direction
        out = [(a, b) for a, b in nbr4 if (c[0] + a, c[1] + b) not in MASK]
        a, b = out[0]
        ang = {(0, -1): 0, (1, 0): 90, (0, 1): 180, (-1, 0): 270}[(a, b)]
        put(s, DBG if rng.random() < .5 else LBG, ((c[0] + .5) * 20, 0, (c[1] + .5) * 20), '54200', rotY(-ang))

# ================================================================ LEAVES
topk = {}
for (i, j, k), c in VOX.items():
    if c == DKGREEN or (k > TRUNK_TOP + 1 and c != LIME):
        topk[(i, j)] = max(topk.get((i, j), -1), k)
# only columns whose top voxel really is exposed
leafy = {c: k for c, k in topk.items() if (c[0], c[1], k + 1) not in VOX}
LEAF_COLS = [DKGREEN] * 3 + [GREEN] * 4 + [BGREEN] * 3 + [LIME] * 2 + [YGREEN] * 2 + [OLIVE]
FOOT = {'2417': [(x, z) for x in range(-2, 3) for z in range(-3, 3)],
        '2423': [(x, z) for x in range(-1, 2) for z in range(-3, 1)]}
TOPSTUDS = {'2417': [(2, 2), (1, 2), (-1, 2), (-2, 2), (2, 1), (-2, 1), (2, 0), (0, 0), (-2, 0), (1, -1), (-1, -1), (1, -2), (-1, -2), (0, -3)],
            '2423': [(0, 0), (-1, -1), (1, -1), (-1, -2), (1, -2), (0, -3)]}
def rot_cell(dx, dz, r):
    for _ in range(r // 90): dx, dz = -dz, dx
    return dx, dz
used = {}
def try_leaf(lst, i, j, lvl, y, part, r, col, need_frame):
    cells = [rot_cell(dx, dz, r) for dx, dz in FOOT[part]]
    for dx, dz in cells:
        c = (i + dx, j + dz)
        if need_frame is not None and topk.get(c, -9) > need_frame: return False   # would hit higher frame
        if used.get((c, lvl), 0) >= 1: return False
    for dx, dz in cells: used[((i + dx, j + dz), lvl)] = 1
    put(lst, col, ((i + .5) * 20, y, (j + .5) * 20), part, rotY(r))
    return True
s = step('Canopy: leaf pads')
cands = list(leafy.items()); rng.shuffle(cands)
placed_leaves = []
for (i, j), k in cands:
    for part in ('2417', '2417', '2417', '2423'):
        r = rng.choice((0, 90, 180, 270)); col = rng.choice(LEAF_COLS)
        if try_leaf(s, i, j, (k, 0), -(k + 1) * 24 - 8, part, r, col, k):
            placed_leaves.append((i, j, k, part, r)); break
s = step('Canopy: side leaf pads on SNOT studs')
for (i, j, k), (dx, dz) in SIDE.items():
    yaw = math.degrees(math.atan2(-dz, dx))
    R = rotY(yaw) @ rotZ(90) @ rotY(rng.choice((0, 90, 180, 270)))
    pos = ((i + .5) * 20 + dx * 18, -(k + 1) * 24 + 12, (j + .5) * 20 + dz * 18)
    put(s, rng.choice(LEAF_COLS), pos, '2417' if rng.random() < .85 else '2423', R)
s = step('Canopy: second leaf layer and shoots')
for (i, j, k, part, r) in placed_leaves:
    studs = TOPSTUDS[part][:]; rng.shuffle(studs)
    done = False
    for sx, sz in studs[:4]:
        dx, dz = rot_cell(sx, sz, r)
        p2 = '2417' if rng.random() < .8 else '2423'
        if try_leaf(s, i + dx, j + dz, (k, 1), -(k + 1) * 24 - 16, p2, rng.choice((0, 90, 180, 270)), rng.choice(LEAF_COLS[3:]), None):
            done = True; break
    if not done and rng.random() < 0.25:
        # curly shoot on an open-stud round plate (fiddlehead), on one of the pad's studs
        dx, dz = rot_cell(*rng.choice(TOPSTUDS[part]), r)
        x, z, y = (i + dx + .5) * 20, (j + dz + .5) * 20, -(k + 1) * 24 - 16
        if rng.random() < .6:
            put(s, LIME, (x, y, z), '85861'); put(s, LIME, (x, y, z), '1997', rotY(rng.randrange(0, 360, 45)))
        else:
            put(s, GREEN, (x, y, z), '85861'); put(s, GREEN, (x, y - 4, z), '28870', rotY(rng.randrange(0, 360, 45)))

# ================================================================ LANTERNS (under raft edges)
s = step('Canopy: hanging gem lanterns')
under = {}
for (i, j, k), c in VOX.items():
    if c == DKGREEN and (i, j, k - 1) not in VOX and k <= 20:
        under[(i, j)] = min(under.get((i, j), 99), k)
lan_cands = [(c, k) for c, k in under.items() if 14 < math.hypot(c[0], c[1]) < 22]
rng.shuffle(lan_cands)
taken = []
for (i, j), k in lan_cands:
    if len(taken) >= 9: break
    if any(math.hypot(i - a, j - b) < 8 for a, b in taken): continue
    taken.append((i, j))
    x, z, yb = (i + .5) * 20, (j + .5) * 20 + 10, -k * 24        # underside of that voxel
    put(s, BLACK, (x, yb + 8, z - 10), '2540', rotX(180))          # handle plate under the raft
    links = rng.choice((2, 3, 3, 4))
    for n in range(links):                                         # clip-and-bar chain (T177)
        put(s, BLACK, (x, yb + 22 + 31 * n, z), '48729b', rotY(90 * (n % 2)))
    yl = yb + 22 + 31 * (links - 1)
    put(s, BLACK, (x, yl + 28, z), '85861', rotX(180))             # open stud facing down
    put(s, TR_BGREEN, (x, yl + 34, z), '30153', rotX(180))         # gem pushed into it

# ================================================================ GROUND DETAIL
def surface_free(i, j):
    return (i, j) in surf and surf[(i, j)] != 'path' and (i, j) not in covered and (i, j, 0) not in VOX
s = step('Ground: ferns, crystals, boulder')
# fern clump front-left (palm leaves on a round-brick hub)
fx, fz = -14, 9
for c in [(fx, fz), (fx + 1, fz)]:
    pass
put(s, DKGREEN, ((fx + .5) * 20, -24, (fz + .5) * 20), '3062b')
for n, ang in enumerate(range(0, 360, 60)):
    put(s, GREEN if n % 2 else DKGREEN, ((fx + .5) * 20, -24 - 8 * (n % 2), (fz + .5) * 20), '2518', rotY(ang) @ rotZ(-12))
put(s, DKGREEN, ((fx + .5) * 20, -48, (fz + .5) * 20), '3062b')
for n, ang in enumerate(range(30, 390, 90)):
    put(s, BGREEN, ((fx + .5) * 20, -48, (fz + .5) * 20), '6148', rotY(ang) @ rotZ(-25))
# boulder
put(s, LBG, ((-10 + 1.5) * 20, 0, (12 + 1.5) * 20), '44359')
# crystal cluster back-right
for dx, dz, part, col, yaw in ((12, -6, '10178', TR_BGREEN, 30), (13, -5, '30385', TR_LBLUE, 0), (11, -5, '30385', TR_LBLUE, 70),
                               (13, -7, '30385', TR_BGREEN, 140), (12, -4, '30385', TR_LBLUE, 200)):
    put(s, col, ((dx + .5) * 20, 0, (dz + .5) * 20), part, rotY(yaw))
s = step('Ground: flowers and shoots')
spots = [c for c in MASK if surface_free(*c) and DMASK[c] > 2]
rng.shuffle(spots)
for c in spots[:60]:
    x, z = (c[0] + .5) * 20, (c[1] + .5) * 20
    r = rng.random()
    if r < .36: put(s, rng.choice((BPINK, PINK, MBLUE)), (x, -8, z), '24866')
    elif r < .45: put(s, rng.choice((BPINK, PINK)), (x, -2, z), '3742')
    elif r < .70: put(s, rng.choice((BGREEN, LIME, DKGREEN)), (x, 0, z), '15279', rotY(rng.randrange(0, 360, 90)))
    elif r < .85: put(s, rng.choice((BGREEN, LIME)), (x, 0, z), '33183', rotY(rng.randrange(0, 360, 90)))
    elif r < .93:
        put(s, LIME, (x, -8, z), '85861'); put(s, LIME, (x, -8, z), '1997', rotY(rng.randrange(0, 360, 90)))
    else:
        put(s, DKGREEN, (x, -8, z), '24866')

# ================================================================ ROOT TIPS (dangling over the cliff, T897)
s = step('Roots: dangling tips over the edge')
for th, (ex, ez) in ROOTS:
    ii, jj = int(math.floor(ex)), int(math.floor(ez))
    if (ii, jj) not in MASK or DMASK.get((ii, jj), 9) <= 2:
        # walk inward to the last island cell on the ray
        for t in np.linspace(1, 0, 40):
            c = (int(math.floor(ex * t)), int(math.floor(ez * t)))
            if c in MASK: break
        x, z = (c[0] + .5) * 20, (c[1] + .5) * 20
        put(s, RBROWN, (x + 14 * math.cos(th), 0, z + 14 * math.sin(th)), '80497', rotY(-math.degrees(th) + 90))

# ================================================================ write
lines = ['0 FILE alien-tree.ldr', '0 Alien Tree', '0 Name: alien-tree.ldr', '0 Author: Chief Ara MOC pipeline (generated by tools/gen_tree.py)', '0 !LDRAW_ORG Unofficial_Model', '']
total = 0
for name, lst in STEPS:
    if not lst: continue
    lines.append(f'0 // {name}')
    for col, p, R, part in lst:
        lines.append('1 %d %s %s %s.dat' % (col, ' '.join('%g' % round(v, 3) for v in p), ' '.join('%g' % round(v, 6) for v in R.flatten()), part))
        total += 1
    lines.append('0 STEP')
open(OUT, 'w').write('\n'.join(lines) + '\n')
from collections import Counter
cnt = Counter((p[3], p[0]) for _, l in STEPS for p in l)
print(f'{total} parts, {len(cnt)} lots, {len([1 for n, l in STEPS if l])} steps -> {OUT}')

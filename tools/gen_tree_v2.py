#!/usr/bin/env python3
"""Generate the Alien Tree MOC as an LDraw model.

    python3 gen_tree_v2.py LDRAWDIR out.ldr  (v2: braided trunk and limbs from 65473 elbow chains)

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

# ================================================================ v2: BRAIDED TRUNK + LIMBS FROM REAL CURVED PARTS
# Every strand is a chain of 65473 (Brick Round 2x2 Curved 45, axle hole at each end), joined
# end-to-end with 32062 axles (T511). One elbow = a 45 degree arc of radius 72 LDU; its far end
# sits at (21.0883, -50.9117, 0) turned 45 degrees about Z. The axle lets each next elbow roll in
# 90 degree steps, and a small solver picks the rolls that follow a target curve.
# Each strand starts as a root on the ground, twists up the trunk around a hollow core, and
# carries on out as a limb that ends under a leaf platform (T891 / T983 / T78).
nbr4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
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
    """Catmull-Rom through the control points."""
    P = [np.asarray(p, float) for p in pts]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out

ELBOWS = []                     # (colour, M) - every 65473 placed, for collision checks
def clash(M, own):
    p = M[:3, 3]
    for c, Q, o in ELBOWS:
        if o != own and np.linalg.norm(Q[:3, 3] - p) < 34: return True
    return False
def grow(lst, M, target, colour, own, max_n=40, ground=True, finish=True):
    T = densify(target); idx = 0; placed = 0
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
                if ground: c += 6 * max(0, E1[1, 3] + 19) + 6 * max(0, E2[1, 3] + 19)      # stay above the moss
                if clash(E1, own): c += 300
                if best is None or c < best[0]: best = (c, A, E1)
        _, A, E1 = best
        put(lst, colour, A[:3, 3], '65473', A[:3, :3]); ELBOWS.append((colour, A, own)); put(lst, BLACK, A[:3, 3], '32062', A[:3, :3] @ rotZ(90))
        M = E1; placed += 1
    if finish is not None:
        # try 0-3 more elbows so the limb arrives (near) vertical, close to the target end
        def cost(Mx): return 3 * math.degrees(math.acos(max(-1, min(1, -fwd(Mx)[1])))) + np.linalg.norm(Mx[:3, 3] - T[-1]) * .6
        best = (cost(M), [])
        stack = [(M, [])]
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
            put(lst, colour, A[:3, 3], '65473', A[:3, :3]); ELBOWS.append((colour, A, own)); put(lst, BLACK, A[:3, 3], '32062', A[:3, :3] @ rotZ(90)); M = A @ E_T
    return M, placed

# --- platforms (where the limbs go): (angle deg, radius LDU, top-face y, rx studs, tiers)
PLATS = []
for a in range(6):
    PLATS.append((a * 60 + 40 + rng.uniform(-6, 6), 370 + rng.uniform(-20, 20), -440 + rng.randint(-1, 1) * 24, 10.0, 3))
for a in range(3):
    PLATS.append((a * 120 + 10, 190, -620 + a * 16, 9.5, 3))
PLATS.append((0, 0, -790, 8.0, 3))

STRAND_COL = [RBROWN, RBROWN, OLIVE, RBROWN, RBROWN, RBROWN]
CORE_TOP = -336
limb_ends = {}
s = step('Trunk: braided strands (roots, trunk and outer limbs)')
for st in range(6):
    a0 = math.radians(st * 60 + 15)
    tip_r = 250 if st % 2 else 300
    # root on the ground -> into the trunk -> twist up -> out to its platform
    pa = math.radians(PLATS[st][0]); pr = PLATS[st][1]; py = PLATS[st][2]
    pts = [(tip_r * math.cos(a0), -19, tip_r * math.sin(a0)),
           (150 * math.cos(a0 + .12), -19, 150 * math.sin(a0 + .12)),
           (92 * math.cos(a0 + .35), -60, 92 * math.sin(a0 + .35))]
    for h in range(100, 321, 30):
        a = a0 + .35 + 1.7 * (h - 100) / 220; r = 66
        pts.append((r * math.cos(a), -h, r * math.sin(a)))
    a_top = a0 + .35 + 1.7
    # steer the limb toward its platform
    mid_a = a_top + ((pa - a_top + math.pi) % (2 * math.pi) - math.pi) * .5
    pts += [(150 * math.cos(mid_a), -395, 150 * math.sin(mid_a)),
            ((pr - 40) * math.cos(pa), py + 110, (pr - 40) * math.sin(pa)),
            (pr * math.cos(pa), py + 40, pr * math.sin(pa))]
    target = smooth(pts, 30)
    start = frame(target[0], np.array(target[3]) - np.array(target[0]))
    M, n = grow(s, start, target, STRAND_COL[st], own=st, max_n=60)
    limb_ends[st] = M
    # root tip: a tapered tail end continuing outward along the ground (T897)
    out = -fwd(start); yaw = math.degrees(math.atan2(-out[2], out[0]))
    put(s, RBROWN, start[:3, 3] + np.array([0, 8, 0]), '40379', rotY(yaw + 90) @ rotZ(90))

s = step('Trunk: hollow core and crown')
# 4x4 hollow core column (Dark Brown shows as the deep seams between strands), Lime centre spine
for k in range(14):
    y = -(k + 1) * 24
    ring = {(i, j): DKBROWN for i in range(-2, 2) for j in range(-2, 2) if not (-1 <= i < 1 and -1 <= j < 1)}
    for col, i, j, ni, nj in tile_cells(ring, BRICKS, flip=bool(k % 2)):
        put_block(s, col, i, j, ni, nj, y, BRICKS)
put_block(s, DKBROWN, -2, -2, 4, 4, CORE_TOP - 8, PLATES)
# four inner limbs start on 2x2 round bricks (axle hole) on the crown
s2 = step('Limbs: inner limbs to the upper platforms')
for q, (cx, cz) in enumerate(((-20, -20), (20, -20), (20, 20), (-20, 20))):
    put(s2, RBROWN, (cx, CORE_TOP - 32, cz), '6143')
    pl = PLATS[6 + q]
    pa = math.radians(pl[0]); pr = pl[1]; py = pl[2]
    ox, oz = cx / 20, cz / 20
    pts = [(cx, CORE_TOP - 32, cz), (cx + ox * 30, CORE_TOP - 110, cz + oz * 30),
           ((pr * .6) * math.cos(pa) + ox * 20, (py + CORE_TOP) / 2 - 30, (pr * .6) * math.sin(pa) + oz * 20),
           (pr * math.cos(pa), py + 100, pr * math.sin(pa)), (pr * math.cos(pa), py + 40, pr * math.sin(pa))]
    target = smooth(pts, 30)
    M, n = grow(s2, frame(target[0], (0, -1, 0)), target, RBROWN, own=10 + q, max_n=40, ground=False)
    limb_ends[6 + q] = M

s = step('Trunk: root buttresses')
for b in range(0):
    a = math.radians(b * 60 + 45)
    # 30099 inverted arch: top end against the core, sweeping out and down to the ground (T892)
    put(s, RBROWN, (62 * math.cos(a), -96, 62 * math.sin(a)), '30099', rotY(-math.degrees(a)))

# --- leaf platforms on the limb ends: a 2-plate disc + raised tiers on 2x2 round-brick columns
PLATFORM_CELLS = []      # (platform id, tier, cells set, top y)
COLUMN_CELLS = {}
for pid, M in limb_ends.items():
    p = M[:3, 3]
    ci, cj = int(round(p[0] / 20)), int(round(p[2] / 20))     # snap centre to the stud grid
    _, _, _, rx, tiers = PLATS[pid]
    ytop = p[1] - 40                                      # connector brick sits on the limb's end
    s = step(f'Canopy: platform {pid + 1}')
    put(s, RBROWN, (ci * 20, ytop + 16, cj * 20), '6143')
    nz = noise2(40 + pid, 1.6)
    for t in range(tiers):
        r = rx * (1, .62, .32)[t]
        yt = ytop - 64 * t
        cells = {(i, j) for i in range(ci - 12, ci + 12) for j in range(cj - 12, cj + 12)
                 if math.hypot(i + .5 - ci, j + .5 - cj) < r * (1 + .18 * nz(i, j))}
        if t:
            for dz in (24, 48):
                put(s, RBROWN, (ci * 20, yt + 16 + dz, cj * 20), '6143')
        for col, i, j, ni, nj in tile_cells({c: DKGREEN for c in cells}, PLATES, flip=False):
            put_block(s, col, i, j, ni, nj, yt + 8, PLATES)
        for col, i, j, ni, nj in tile_cells({c: DKGREEN for c in cells}, PLATES, flip=True):
            put_block(s, col, i, j, ni, nj, yt, PLATES)
        PLATFORM_CELLS.append((pid, t, cells, yt))
        if t < tiers - 1:
            COLUMN_CELLS[(pid, t)] = {(ci + a, cj + b) for a in (-1, 0) for b in (-1, 0)}

# ================================================================ SURFACE (moss + path)
s = step('Base: moss and path')
covered = {(i, j) for i in range(-6, 6) for j in range(-6, 6) if math.hypot(i + .5, j + .5) < 5.5}
surf = {}
for c in MASK:
    if DMASK[c] == 1 and nrock(c[0] * 2, c[1]) > 0.25:
        continue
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
s = step('Base: rock chips')
for c in MASK:
    if DMASK[c] == 1 and c not in surf and rng.random() < 0.55:
        out = [(a, b) for a, b in nbr4 if (c[0] + a, c[1] + b) not in MASK]
        a, b = out[0]
        ang = {(0, -1): 0, (1, 0): 90, (0, 1): 180, (-1, 0): 270}[(a, b)]
        put(s, DBG if rng.random() < .5 else LBG, ((c[0] + .5) * 20, 0, (c[1] + .5) * 20), '54200', rotY(-ang))

# ================================================================ LEAVES (2417 carpet on every tier)
LEAF_COLS = [DKGREEN] * 3 + [GREEN] * 4 + [BGREEN] * 3 + [LIME] * 2 + [YGREEN] * 2 + [OLIVE]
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
placed_leaves = []
s = step('Canopy: leaf pads')
for pid, t, cells, yt in PLATFORM_CELLS:
    block = COLUMN_CELLS.get((pid, t), set())
    cand = sorted(cells, key=lambda c: rng.random())
    for (i, j) in cand:
        if (i, j) in block: continue
        for part in ('2417', '2417', '2417', '2423'):
            r = rng.choice((0, 90, 180, 270))
            if try_leaf(s, i, j, (pid, t, 0), yt - 8, part, r, rng.choice(LEAF_COLS), block):
                placed_leaves.append((pid, t, i, j, yt, part, r)); break
s = step('Canopy: second leaf layer and shoots')
for (pid, t, i, j, yt, part, r) in placed_leaves:
    block = COLUMN_CELLS.get((pid, t), set())
    studs = TOPSTUDS[part][:]; rng.shuffle(studs); done = False
    for sx, sz in studs[:4]:
        dx, dz = rot_cell(sx, sz, r)
        p2 = '2417' if rng.random() < .8 else '2423'
        if try_leaf(s, i + dx, j + dz, (pid, t, 1), yt - 16, p2, rng.choice((0, 90, 180, 270)), rng.choice(LEAF_COLS[3:]), block):
            done = True; break
    if not done and rng.random() < 0.2:
        dx, dz = rot_cell(*rng.choice(TOPSTUDS[part]), r)
        x, z, y = (i + dx + .5) * 20, (j + dz + .5) * 20, yt - 16
        if rng.random() < .6:
            put(s, LIME, (x, y, z), '85861'); put(s, LIME, (x, y, z), '1997', rotY(rng.randrange(0, 360, 45)))
        else:
            put(s, GREEN, (x, y, z), '85861'); put(s, GREEN, (x, y - 4, z), '28870', rotY(rng.randrange(0, 360, 45)))

s = step('Canopy: third leaf layer')
for (pid, t, i, j, yt, part, r) in placed_leaves:
    if rng.random() < .5: continue
    block = COLUMN_CELLS.get((pid, t), set())
    dx, dz = rot_cell(*rng.choice(TOPSTUDS[part]), r)
    try_leaf(s, i + dx + rng.choice((-1, 1)), j + dz, (pid, t, 2), yt - 24, '2417' if rng.random() < .7 else '2423',
             rng.choice((0, 90, 180, 270)), rng.choice(LEAF_COLS[3:]), block)
s = step('Canopy: leaf pads hung under the platform rims')
OUTR = {}
for r in (0, 90, 180, 270):
    OUTR[rot_cell(0, -1, r)] = r          # rotation that points the pad's long side outward
for pid, t, cells, yt in PLATFORM_CELLS:
    rim = [c for c in cells if any((c[0] + a, c[1] + b) not in cells for a, b in nbr4)]
    rng.shuffle(rim)
    for c in rim:
        outs = [(a, b) for a, b in nbr4 if (c[0] + a, c[1] + b) not in cells]
        r = OUTR[outs[0]]
        try_leaf(s, c[0], c[1], (pid, t, 'u'), yt + 16, '2417' if rng.random() < .75 else '2423', r, rng.choice(LEAF_COLS[:10]))

# ================================================================ LANTERNS (under the outer platforms)
s = step('Canopy: hanging gem lanterns')
for pid, t, cells, yt in PLATFORM_CELLS:
    if t != 0 or pid >= 6: continue
    edge = [c for c in cells if math.hypot(c[0], c[1]) > 12]
    rng.shuffle(edge); taken = []
    for (i, j) in edge:
        if len(taken) >= 2: break
        if any(math.hypot(i - a, j - b) < 7 for a, b in taken): continue
        taken.append((i, j))
        x, z, yb = (i + .5) * 20, (j + .5) * 20 + 10, yt + 16
        put(s, BLACK, (x, yb + 8, z - 10), '2540', rotX(180))
        links = rng.choice((2, 3, 3, 4))
        for n in range(links):
            put(s, BLACK, (x, yb + 22 + 31 * n, z), '48729b', rotY(90 * (n % 2)))
        yl = yb + 22 + 31 * (links - 1)
        put(s, BLACK, (x, yl + 28, z), '85861', rotX(180))
        put(s, TR_BGREEN, (x, yl + 34, z), '30153', rotX(180))

# ================================================================ GROUND DETAIL
def surface_free(i, j):
    return (i, j) in surf and surf[(i, j)] != 'path' and (i, j) not in covered and \
        all(np.linalg.norm(Q[:3, 3][[0, 2]] - ((i + .5) * 20, (j + .5) * 20)) > 30 or Q[1, 3] < -60 for _, Q, _ in ELBOWS)
s = step('Ground: ferns, crystals, boulder')
fx, fz = -14, 9
put(s, DKGREEN, ((fx + .5) * 20, -24, (fz + .5) * 20), '3062b')
for n, ang in enumerate(range(0, 360, 60)):
    put(s, GREEN if n % 2 else DKGREEN, ((fx + .5) * 20, -24 - 8 * (n % 2), (fz + .5) * 20), '2518', rotY(ang) @ rotZ(-12))
put(s, DKGREEN, ((fx + .5) * 20, -48, (fz + .5) * 20), '3062b')
for n, ang in enumerate(range(30, 390, 90)):
    put(s, BGREEN, ((fx + .5) * 20, -48, (fz + .5) * 20), '6148', rotY(ang) @ rotZ(-25))
put(s, LBG, ((-10 + 1.5) * 20, 0, (12 + 1.5) * 20), '44359')
for dx, dz, part, col, yaw in ((12, -6, '10178', TR_BGREEN, 30), (13, -5, '30385', TR_LBLUE, 0), (11, -5, '30385', TR_LBLUE, 70),
                               (13, -7, '30385', TR_BGREEN, 140), (12, -4, '30385', TR_LBLUE, 200), (14, -6, '10178', TR_LBLUE, 100)):
    put(s, col, ((dx + .5) * 20, 0, (dz + .5) * 20), part, rotY(yaw))
s = step('Ground: flowers and shoots')
spots = [c for c in MASK if DMASK[c] > 2 and surface_free(*c)]
rng.shuffle(spots)
for c in spots[:50]:
    x, z = (c[0] + .5) * 20, (c[1] + .5) * 20
    r = rng.random()
    if r < .40: put(s, rng.choice((BPINK, PINK, MBLUE)), (x, -8, z), '24866')
    elif r < .50: put(s, rng.choice((BPINK, PINK)), (x, -2, z), '3742')
    elif r < .75: put(s, rng.choice((BGREEN, LIME, DKGREEN)), (x, 0, z), '15279', rotY(rng.randrange(0, 360, 90)))
    elif r < .90: put(s, rng.choice((BGREEN, LIME)), (x, 0, z), '33183', rotY(rng.randrange(0, 360, 90)))
    else:
        put(s, LIME, (x, -8, z), '85861'); put(s, LIME, (x, -8, z), '1997', rotY(rng.randrange(0, 360, 90)))

s = step('Roots: dangling tips over the edge')
for k in range(7):
    th = math.radians(k * 51 + 20)
    for t in np.linspace(1.3, 0, 60):
        c = (int(math.floor(RX * t * math.cos(th))), int(math.floor(RZ * t * math.sin(th))))
        if c in MASK: break
    x, z = (c[0] + .5) * 20, (c[1] + .5) * 20
    put(s, RBROWN, (x + 14 * math.cos(th), 0, z + 14 * math.sin(th)), '80497', rotY(-math.degrees(th) + 90))

# ================================================================ write
lines = ['0 FILE alien-tree.ldr', '0 Alien Tree', '0 Name: alien-tree.ldr', '0 Author: Chief Ara MOC pipeline (generated by tools/gen_tree_v2.py)', '0 !LDRAW_ORG Unofficial_Model', '']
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
print(f'{total} parts, {len(cnt)} lots, {len([1 for n, l in STEPS if l])} steps, {len(ELBOWS)} elbows -> {OUT}')
for pid, M in limb_ends.items():
    print('limb', pid, 'end', M[:3, 3].round(0), 'tilt from vertical %.0f deg' % math.degrees(math.acos(max(-1, min(1, -fwd(M)[1])))))

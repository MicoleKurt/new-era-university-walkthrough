"""Food and drinks on the tables of the Trade Center, for the page. unlad.glb already holds a coarse version of every one of them, with its light baked in;
the things here are a few millimetres larger and close round it, so that a visitor nearby sees only them. Where they stand follows from the same lists.

Models look south, metres, z up, standing on the table. Colours are given for every point.
"""
import math

import numpy as np

import vehicles as V
from kit import lin
from vehicles import Model, TAU, bspline, grid_faces, smooth_normals

# how these surfaces shine; their colour comes from the points
V.WEB_EXTRA.update(t_ceramic=("#ffffff", 0.14, 0), t_paper=("#ffffff", 0.78, 0), t_food=("#ffffff", 0.52, 0), t_glaze=("#ffffff", 0.20, 0), t_steel=("#ffffff", 0.20, 1.2), t_plastic=("#ffffff", 0.32, 0), t_brass=("#ffffff", 0.28, 1.0))
rgb = lambda h: np.array(lin(h)[:3])


def tint(M, start, colour):
    """Colours what was added since `start`: one colour, or a function of the points."""
    for p in M.parts[start:]: p[4] = np.clip(colour(p[1]) if callable(colour) else np.tile(rgb(colour), (len(p[1]), 1)), 0, 1)


def turned(M, mat, colour, prof, seg=28, at=(0, 0, 0), sharp=40): i = M.mark(); M.lathe(mat, prof, at, (0, 0, 1), seg, sharp); tint(M, i, colour)


def rod(M, mat, colour, pts, r, seg=7, caps=True, squash=None): i = M.mark(); M.tube(mat, pts, r, seg, caps, squash); tint(M, i, colour)


def blend(a, b, t): t = np.clip(t, 0, 1)[:, None]; return rgb(a) * (1 - t) + rgb(b) * t


def heap(M, mat, colour, R, H, rough, seed, z=0.0, n=26, m=10, shape=lambda t: (1 - t**2.2) ** 0.7, at=(0, 0), sx=1.0, sy=1.0, cells=0.006):
    """A mound with a grained surface. `colour`(points, grain 0..1)."""
    rng = np.random.default_rng(seed); i = M.mark(); t = np.linspace(0, 1, m); a = np.arange(n) * TAU / n; A, T = np.meshgrid(a, t); r = R * T; x, y = r * np.cos(A), r * np.sin(A); k = rng.uniform(150, 420, (7, 2)) * rng.choice((-1, 1), (7, 2)); ph = rng.random(7) * TAU
    g = sum(np.sin(k[j, 0] * x + k[j, 1] * y + ph[j]) for j in range(7)) / 7 + rng.normal(0, 0.35, x.shape) * (T < 0.98); g[0] = g[0, 0]; h = H * shape(T) + rough * g * np.clip(1.2 - T, 0, 1)
    P = np.stack([x * sx * (1 + 0.03 * np.sin(3 * A + seed)) + at[0], y * sy * (1 + 0.03 * np.sin(2 * A + seed)) + at[1], z + h], -1).reshape(-1, 3); F = grid_faces(m, n, wrap_m=True); f = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); ok = np.linalg.norm(f, axis=1) > 1e-12; F, f = F[ok], f[ok]; F = np.where((f[:, 2] < 0)[:, None], F[:, ::-1], F)
    N = smooth_normals(P, F); N = np.where(N[:, 2:] < 0, -N, N); M.add(mat, P, F, N); s = np.clip(0.5 + 0.5 * g.ravel(), 0, 1); tint(M, i, colour if isinstance(colour, str) else (lambda V_: colour(V_, s)))


def rice(M, seed, R, H, z, at=(0, 0), sx=1.0, sy=1.0):
    heap(M, "t_food", lambda P, s: blend("#cfc8b2", "#fbf8ec", s * 1.2), R, H, 0.0022, seed, z, 34, 13, at=at, sx=sx, sy=sy); rng = np.random.default_rng(seed)
    for _ in range(46):      # single grains on top give the mound its outline
        a, t = rng.random() * TAU, math.sqrt(rng.random()) * 0.88; p = np.array((at[0] + R * sx * t * math.cos(a), at[1] + R * sy * t * math.sin(a), z + H * (1 - t**2.2) ** 0.7 + 0.0010)); b = rng.random() * TAU; d = np.array((math.cos(b), math.sin(b), rng.uniform(-0.3, 0.3))) * 0.0034; rod(M, "t_food", "#faf6e8", [p - d, p, p + d], [0.0008, 0.0014, 0.0008], 4, False)


def noodles(M, seed, R, z, H, n=26, colours=("#d9a441", "#c98a2e", "#e6bd62")):
    """Strands that lie in loops over a mound."""
    heap(M, "t_glaze", "#bd8536", R, H * 0.72, 0.001, seed, z, 22, 6); rng = np.random.default_rng(seed)
    for j in range(n):
        c, a0, r = rng.uniform(-0.35, 0.35, 2) * R, rng.random() * TAU, R * rng.uniform(0.35, 0.62); a = a0 + np.linspace(0, rng.uniform(3.0, 5.5), 7); q = np.stack([c[0] + r * np.cos(a) * rng.uniform(0.7, 1), c[1] + r * np.sin(a)], 1); d = np.hypot(*q.T) / R; q = q / np.maximum(1, d / 0.97)[:, None]; d = np.minimum(d, 0.97); w = z + H * (1 - d**2.2) ** 0.7 * 0.8 + H * 0.22 * rng.random(7)
        rod(M, "t_glaze", colours[j % 3], bspline(np.column_stack([q, w]), 12), 0.0020, 3, False)


def bits(M, seed, R, z, H, kinds, n):
    """Chopped spring onion, carrot and the like on top. `kinds`: colour, half sizes."""
    rng = np.random.default_rng(seed)
    for j in range(n):
        c, s = kinds[j % len(kinds)]; a, t = rng.random() * TAU, math.sqrt(rng.random()) * 0.75; i = M.mark(); M.box("t_glaze", -np.array(s), s, min(s) * 0.5); tint(M, i, c); M.move(i, V.turn("z", rng.uniform(0, 360)) @ V.turn("x", rng.uniform(-25, 25)), (R * t * math.cos(a), R * t * math.sin(a), z + H * (1 - t**2.2) ** 0.7 + s[2]))


def meat(M, seed, at, size, z, n=4):
    """Slices of grilled meat, laid like tiles: dark crust, lighter cut, sauce."""
    rng = np.random.default_rng(seed)
    for j in range(n):
        x = at[0] + size[0] * ((j + 0.5) / n - 0.5) * 2; a, b, h = size[0] / n * 1.35, size[1], 0.0055; i = M.mark(); u = np.linspace(0, TAU, 14, False); ring = lambda k, w: np.column_stack([a * k * np.sign(np.cos(u)) * np.abs(np.cos(u)) ** 0.7, b * k * np.sign(np.sin(u)) * np.abs(np.sin(u)) ** 0.7 * (1 + 0.06 * np.sin(3 * u + j)), np.full(14, w)])
        M.loft("t_glaze", [ring(0.9, -h), ring(1.0, -h * 0.4), ring(1.0, h * 0.5), ring(0.88, h), ring(0.4, h * 1.12)]); tint(M, i, lambda P, j=j: blend("#4a1c0c", "#a5582b", 0.25 + 0.5 * np.exp(-((P[:, 0] / a) ** 2) * 2) * (0.6 + 0.4 * np.sin(P[:, 1] * 420 + j)))); M.move(i, V.turn("z", rng.uniform(-8, 8)) @ V.turn("y", -16), (x, at[1] + rng.normal(0, 0.002), z + h))


def ice(M, seed, r, z, n):
    rng = np.random.default_rng(seed)
    for j in range(n):
        a = j * 2.4 + rng.random(); q = r * math.sqrt((j + 0.4) / n) * 0.72; s = rng.uniform(0.0085, 0.0115); i = M.mark(); M.box("t_glaze", (-s, -s, -s), (s, s, s), 0.0025); tint(M, i, "#dfeaec"); M.move(i, V.turn("z", rng.uniform(0, 90)) @ V.turn("x", rng.uniform(-35, 35)), (q * math.cos(a), q * math.sin(a), z + rng.uniform(-0.003, 0.004)))


# ------------------------------------------------------------------ the things
def dome_cup(low, high, foam, seed):
    """Clear plastic cup with a dome lid: a drink in two tones, foam and ice under the lid, a black straw."""
    M = Model(); turned(M, "t_glaze", lambda P: blend(low, high, (P[:, 2] - 0.02) / 0.11 + 0.10 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 3 + P[:, 2] * 60)), [(0, 0.0015), (0.0325, 0.0015), (0.0390, 0.06), (0.0460, 0.131)], 30)
    heap(M, "t_food", lambda P, s: blend(high, foam, 0.55 + 0.6 * s), 0.0470, 0.0495, 0.0016, seed, 0.1305, 30, 11, lambda t: (1 - t**2.4) ** 0.62); ice(M, seed, 0.036, 0.158, 5)
    turned(M, "clear", "#ffffff", [(0, 0.0005), (0.0332, 0.0005), (0.0338, 0.004), (0.0400, 0.06), (0.0475, 0.128), (0.0500, 0.1295), (0.0505, 0.1325), (0.0490, 0.1345), (0.0488, 0.142), (0.0455, 0.164), (0.0350, 0.1815), (0.0180, 0.1895), (0, 0.191)], 30)
    rod(M, "t_plastic", "#151515", [(0.0005, 0, 0.128), (0.021, -0.0105, 0.246)], 0.0056, 10); return M


def paper_bowl(seed):
    """Paper cup of noodle soup with a rolled rim and a printed band; spring onion, carrot, half an egg."""
    M = Model(); turned(M, "t_paper", lambda P: np.where(((P[:, 2] > 0.020) & (P[:, 2] < 0.05205))[:, None], rgb("#a8322a"), rgb("#f3f0e8")), [(0, 0.001), (0.0470, 0.001), (0.0520, 0.020), (0.05201, 0.0201), (0.0590, 0.052), (0.05901, 0.0521), (0.0655, 0.085), (0.0672, 0.0862), (0.0676, 0.0885), (0.0660, 0.0900), (0.0640, 0.0890), (0.0615, 0.0760)], 34)
    noodles(M, seed, 0.0618, 0.0745, 0.013, 24, ("#e8cf8a", "#dcb963", "#f0dca2")); bits(M, seed, 0.056, 0.080, 0.013, (("#4f8a2c", (0.0030, 0.0030, 0.0012)), ("#d8702a", (0.0050, 0.0016, 0.0010)), ("#7a3a1a", (0.0070, 0.0050, 0.0016))), 18)
    heap(M, "t_glaze", "#f6f2e6", 0.019, 0.007, 0.0, seed, 0.0885, 18, 6, at=(0.022, 0.016), sx=1.25); heap(M, "t_glaze", "#e59a1f", 0.0095, 0.0042, 0.0, seed, 0.0935, 14, 5, at=(0.022, 0.016)); fork(M, (-0.018, -0.02, 0.086), 38, 24, "t_plastic", "#f2f2ee"); return M


def fork(M, at, yaw, lift, mat="t_steel", colour="#d9dcdd", spoon=False, L=0.165):
    """Fork or spoon along +y, its head at the origin."""
    i = M.mark(); t = np.linspace(0, 1, 14); w = np.interp(t, (0, 0.05, 0.14, 0.27, 0.34, 0.80, 0.96, 1), (0.006, 0.0125, 0.0155, 0.0105, 0.0034, 0.0050, 0.0085, 0.004) if spoon else (0.0105, 0.0112, 0.0115, 0.0095, 0.0034, 0.0050, 0.0085, 0.004)); z = np.interp(t, (0, 0.14, 0.30, 0.5, 1), (0.004, 0.001 if spoon else 0.0, 0.006, 0.009, 0.004)); u = np.linspace(-1, 1, 7); deep = np.interp(t, (0, 0.14, 0.28, 1), (0.001, 0.0045 if spoon else 0.0012, 0.001, 0.0006))
    P = np.stack([np.outer(w, u), np.repeat(t[:, None] * L, 7, 1), z[:, None] + deep[:, None] * u**2], -1)
    for s in (0, 1): Q = (P - (0, 0, 0.0012 * s)).reshape(-1, 3); F = grid_faces(14, 7); n = smooth_normals(Q, F); up = n[:, 2].mean() > 0; flip = up == bool(s); M.add(mat, Q, F[:, ::-1] if flip else F, -n if flip else n)
    if not spoon:      # slots between the tines, as dark lines
        for x in (-0.0056, 0.0, 0.0056): M.box(mat, (x - 0.0008, 0.0005, 0.0012), (x + 0.0008, 0.034, 0.0030))
    tint(M, i, colour)
    if not spoon: [p.__setitem__(4, np.tile(rgb("#3b3d3e"), (len(p[1]), 1))) for p in M.parts[i + 2 :]]
    M.move(i, V.turn("z", yaw) @ V.turn("x", lift), at)


def paper_box(kind, seed):
    """Folded paper tray with rice or noodles, slices of meat and a plastic fork. The middle of the coarse one is its origin."""
    M = Model(); a, b, h = 0.0765, 0.0915, 0.046; i = M.mark(); ring = lambda x, y, z, r=0.012: np.array([(sx * (x - r) + r * math.cos(q), sy * (y - r) + r * math.sin(q), z) for sx, sy, q0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for q in np.linspace(q0, q0 + 1, 4) * math.pi / 2])
    M.loft("t_paper", [ring(a, b, 0.0008), ring(a + 0.0015, b + 0.0015, 0.031), ring(a + 0.007, b + 0.007, h), ring(a + 0.0085, b + 0.0085, h + 0.001), ring(a + 0.0070, b + 0.0070, h + 0.0014), ring(a - 0.001, b - 0.001, 0.034), ring(a - 0.004, b - 0.004, 0.0315)]); tint(M, i, lambda P: np.where((P[:, 2] < 0.0315)[:, None], rgb("#c9a472"), rgb("#efe6d2")))
    turned_ = (0.0, 0.032)      # the coarse rice fills the northern part, the meat the southern one
    if kind == "rice": rice(M, seed, 0.056, 0.0235, 0.0312, turned_, 1.18, 0.92)
    else: i = M.mark(); noodles(M, seed, 0.060, 0.0312, 0.022, 26); M.move(i, None, (0, turned_[1], 0)); i = M.mark(); bits(M, seed, 0.05, 0.034, 0.024, (("#4f8a2c", (0.004, 0.004, 0.0013)), ("#d8702a", (0.007, 0.0018, 0.0012))), 14); M.move(i, None, (0, turned_[1], 0))
    heap(M, "t_glaze", "#4a2410", 0.056, 0.0125, 0.0008, seed, 0.0312, 24, 5, lambda t: (1 - t**6) ** 0.5, (0, -0.046), 1.15, 0.52); meat(M, seed, (0.002, -0.046), (0.052, 0.022), 0.0435, 5)
    [turned(M, "t_glaze", c, [(0.0115, 0.0), (0.0115, 0.0028), (0, 0.0034)], 14, (0.056, -0.012 + 0.020 * k, 0.040 + 0.002 * k)) for k, c in enumerate(("#8fb35a", "#9bbd63"))]; fork(M, (-0.046, -0.052, 0.049), 14, 1.5, "t_plastic", "#f2f2ee", spoon=seed % 2 == 0, L=0.150); return M


def plate(colour, seed):
    """Glazed plate with a turned foot and a raised rim."""
    M = Model(); turned(M, "t_ceramic", lambda P: rgb(colour) * (1 - 0.14 * np.clip((np.hypot(P[:, 0], P[:, 1]) - 0.074) / 0.004, 0, 1) * np.clip((0.092 - np.hypot(P[:, 0], P[:, 1])) / 0.01, 0, 1))[:, None], [(0.062, 0.0004), (0.0770, 0.0004), (0.0830, 0.0030), (0.1190, 0.0172), (0.1215, 0.0190), (0.1218, 0.0202), (0.1205, 0.0210), (0.1180, 0.0204), (0.0900, 0.0112), (0.0800, 0.0084), (0.0720, 0.0076), (0, 0.0074)], 44, sharp=60); return M


def glass_of(colour, top, seed):
    """Clear cup without a lid: a cold drink with ice and a straw in red and white."""
    M = Model(); turned(M, "t_glaze", lambda P: blend(colour, top, (P[:, 2] - 0.05) / 0.045), [(0, 0.0015), (0.0300, 0.0015), (0.0404, 0.0905), (0.0388, 0.0915), (0, 0.0915)], 26); ice(M, seed, 0.034, 0.0925, 6)
    turned(M, "clear", "#ffffff", [(0, 0.0005), (0.0312, 0.0005), (0.0418, 0.0925), (0.0430, 0.1065), (0.0438, 0.1078), (0.0428, 0.1088)], 26); p, q = np.array((0.0, 0, 0.055)), np.array((0.031, 0.0105, 0.170)); i = M.mark(); n = 13; M.tube("t_plastic", [p + (q - p) * t for t in np.linspace(0, 1, n)], 0.0048, 9); tint(M, i, lambda P: np.where((np.floor((P[:, 2] - 0.055) / 0.0095) % 2 == 0)[:, None], rgb("#c5272d"), rgb("#f6f6f2"))); return M


def cutlery():
    """Spoon on the right and fork on the left of a plate."""
    M = Model(); fork(M, (0.155, 0.086, 0.0068), 180, 0, spoon=True); fork(M, (-0.155, 0.086, 0.0068), 180, 0); return M


def brass_bowl(seed):
    """The wide bowl of noodles in the middle of the first table."""
    M = Model(); turned(M, "t_brass", "#a8793f", [(0, 0.001), (0.0480, 0.001), (0.0500, 0.004), (0.0760, 0.0150), (0.0940, 0.0350), (0.1115, 0.0690), (0.1130, 0.0715), (0.1125, 0.0735), (0.1105, 0.0725), (0.0985, 0.0520)], 44); noodles(M, seed, 0.1000, 0.0550, 0.030, 52); bits(M, seed, 0.080, 0.062, 0.028, (("#4f8a2c", (0.005, 0.005, 0.0014)), ("#d8702a", (0.010, 0.002, 0.0014)), ("#74300f", (0.010, 0.007, 0.002))), 26); fork(M, (0.050, 0.060, 0.078), 150, 14, "t_steel", "#d9dcdd", spoon=True, L=0.20); return M


def rice_mound(seed): M = Model(); rice(M, seed, 0.0545, 0.0445, 0.0060); return M


def noodle_mound(seed): M = Model(); noodles(M, seed, 0.0785, 0.0070, 0.036, 40); bits(M, seed, 0.062, 0.012, 0.034, (("#4f8a2c", (0.004, 0.004, 0.0013)), ("#d8702a", (0.008, 0.0018, 0.0012)), ("#74300f", (0.009, 0.006, 0.002))), 22); return M


KINDS = dict(
    brass_bowl=lambda: brass_bowl(9),
    cup_pink=lambda: dome_cup("#c9515c", "#f3a79c", "#fdeee6", 3), cup_lime=lambda: dome_cup("#9fae22", "#e4e070", "#f7f6df", 5), noodle_cup=lambda: paper_bowl(7), box_rice=lambda: paper_box("rice", 11), box_noodle=lambda: paper_box("noodle", 12),
    plate_white=lambda: plate("#eeede8", 1), plate_black=lambda: plate("#1c1d1f", 2), plate_green=lambda: plate("#5f9b43", 3), rice_mound=lambda: rice_mound(4), noodle_mound=lambda: noodle_mound(6), cutlery=cutlery,
    glass_tea=lambda: glass_of("#7a3411", "#c9762c", 1), glass_berry=lambda: glass_of("#6d1230", "#b83355", 2), glass_mango=lambda: glass_of("#d98a12", "#f2bd3a", 3), glass_lime=lambda: glass_of("#5f8a35", "#a9c65a", 4),
)


def places():
    """Where everything stands on the page: kind -> [x, y, z, turn, size]."""
    import b_unlad_in as U
    from parts import turned as frame
    Y, out = 4.70, {}      # the yard lies this high on the page
    def put(kind, x, y, z, yaw=0.0): out.setdefault(kind, []).append([round(float(v), 4) for v in (x, y, z, yaw, 1.0)])
    h = Y + 0.74
    for i, (x, z, d, taken) in enumerate(U._hall_seats()):
        if not taken: continue
        q = frame(x, z, d)(0.0, 0, 0.44); k = i % 5; s = 1 if d < 0 else -1
        if k in (0, 2, 3): put("cup_pink" if k else "cup_lime", q[0] + 0.03 * s, h, q[2] + 0.17)
        if k in (1, 4): put("noodle_cup", q[0], h, q[2])
        else: put("box_rice" if k else "box_noodle", q[0], h, q[2] - 0.04)

    put("brass_bowl", -97.05, h, 141.05)

    def meal(x, z, y, deg, kind):
        yaw = -math.radians(deg); put(("plate_white", "plate_black", "plate_green")[kind % 3], x, y, z, yaw); T = frame(x, z, deg); r = T(-0.028, 0, 0.012); c = T(0.20 * (1 if kind % 2 else -1), 0, 0.13); put("cutlery", x, y, z, yaw)
        if kind % 4 != 3: put("rice_mound", r[0], y, r[2], yaw + kind)
        else: put("noodle_mound", x, y, z, yaw + kind)
        put(("glass_tea", "glass_berry", "glass_mango", "glass_lime")[kind % 4], c[0], y, c[2], yaw)
    f = Y + U.CAFE["floor"]
    for n, (x, z, deg, taken) in enumerate(U.CAFE_CHAIRS):
        if taken: q = frame(x, z, deg)(0, 0, 0.46); meal(q[0], q[2], f + 0.751, deg, n)
    for n, t in enumerate(U.TABLES):
        x, z, deg, taken = t; T = frame(x, z, deg)
        for i in taken: s = -1 if i < 2 else 1; p = T(-0.3 if i % 2 == 0 else 0.3, 0, s * 0.225); meal(p[0], p[2], Y + 0.735, deg + (180 if s > 0 else 0), i + n * 3)
    return out

"""Grows the plants of the campus as geometry: leaves, bark, branching, palms and clipped shrubs.

Everything here works in Blender's frame (x east, y north, z up) with the foot of the plant at the origin, in metres.
`Geo` collects vertices, faces, texture coordinates and one colour per vertex for each material. Leaves are real little
surfaces cut to the outline of the leaf, so no ray ever has to look up a cut-out mask. Their pictures come from the CC0
plant scans of polyhaven.com: every scanned leaf is straightened until it fills one cell of a small atlas and its average
colour is divided out, so a species only has to say what colour its leaves are.
"""
import math
import os

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

import assets

UP = np.array([0.0, 0.0, 1.0])
LIGHT = False       # the same recipes with coarse wood and picture cards, for the browser
THIN = 0.16         # and without branches thinner than this share of the trunk
MINI = None         # radius of the small bunches that are photographed for those cards
PIC = {}            # where the photographed leaves of a palm sit in their atlas: "frond" and "dry" -> (u0, v0, u1, v1)
CACHE = os.path.join(assets.DIR, "plants")
TAU = 2 * math.pi


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def lin(h):
    """Linear colour of a hex string, for albedos."""
    c = np.array([int(h.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(a):
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055)


def _lin(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


# ------------------------------------------------------------------ leaf pictures
COLS, ROWS, CW, CH = 8, 4, 128, 256
# scan, mask and colour map, component boxes on a 1024 grid, and on which side the leaf stalk is
SOURCES = {
    "long": ("anthurium_botany_01", "anthurium_botany_01_alpha_2k.png", "anthurium_botany_01_diff_2k.jpg",
             [(493, 31, 1011, 242, "l"), (37, 58, 464, 224, "l"), (641, 261, 1006, 412, "l"), (231, 329, 658, 495, "l"), (789, 434, 982, 976, "b"), (23, 503, 704, 743, "r"), (47, 742, 734, 999, "l")]),
    "broad": ("island_tree_01", "island_tree_01_leaves_alpha_2k.png", "island_tree_01_leaves_diff_2k.png",
              [(169, 21, 346, 401, "b"), (16, 22, 149, 411, "b"), (710, 22, 836, 424, "b"), (369, 37, 495, 370, "b"), (529, 51, 665, 371, "b"), (222, 596, 364, 1024, "b"), (432, 627, 575, 1024, "b"), (17, 645, 187, 1006, "b")]),
    "gloss": ("periwinkle_plant", "periwinkle_plant_opacity_2k.png", "periwinkle_plant_diff_2k.jpg",
              [(210, 122, 377, 204, "l"), (585, 273, 775, 370, "r"), (562, 676, 763, 776, "l"), (619, 817, 897, 993, "l"), (325, 819, 624, 992, "l")]),
    "small": ("searsia_lucida", "searsia_lucida_alpha_2k.png", "searsia_lucida_diff_2k.jpg", [(56, 79, 193, 216, "b"), (33, 213, 176, 397, "b"), (186, 239, 330, 404, "b")]),
}
CELL = {}
_i = 0
for _k, _s in SOURCES.items():
    CELL[_k] = list(range(_i, _i + len(_s[3]))); _i += len(_s[3])
CELL.update(croton=[23, 24, 25, 28, 29], blade=[26], grass=[27], petal=[30], plain=[31])


def _straighten(mask, img, box, side):
    """One scanned leaf unrolled: the outline fills the cell from edge to edge, the stalk is at the bottom."""
    k = mask.shape[0] / 1024; x0, y0, x1, y1 = (int(v * k) for v in box)
    m = ndimage.binary_opening(mask[y0:y1, x0:x1], iterations=3); lab, n = ndimage.label(m)
    m = lab == 1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1)))
    ys, xs = np.nonzero(m); P = np.stack([xs, ys], 1).astype(float); c = P.mean(0)
    w, v = np.linalg.eigh(np.cov((P - c).T)); a = v[:, 1]
    want = {"b": (0, -1), "t": (0, 1), "l": (1, 0), "r": (-1, 0)}[side]     # direction from stalk to tip in the picture
    if a @ np.array(want) < 0: a = -a
    s = np.array([-a[1], a[0]]); t, q = (P - c) @ a, (P - c) @ s
    lo, hi = np.quantile(t, 0.012), np.quantile(t, 0.997); bins = np.clip(((t - lo) / (hi - lo) * 63).astype(int), 0, 63)
    L, R = np.zeros(64), np.zeros(64)
    for b in range(64):
        g = q[bins == b]; L[b], R[b] = (g.min(), g.max()) if len(g) else (0, 0)
    L, R = ndimage.gaussian_filter1d(L, 1.2) + 2, ndimage.gaussian_filter1d(R, 1.2) - 2
    v_, u_ = np.mgrid[0:CH, 0:CW]; tt = 1 - (v_ + 0.5) / CH; uu = (u_ + 0.5) / CW
    l, r = np.interp(tt, np.linspace(0, 1, 64), L), np.interp(tt, np.linspace(0, 1, 64), R)
    xy = c + a * (lo + tt * (hi - lo))[..., None] + s * (l + uu * (r - l))[..., None]
    near = ndimage.distance_transform_edt(~ndimage.binary_erosion(m, iterations=3), return_indices=True, return_distances=False); full = img[y0:y1, x0:x1][near[0], near[1]]   # leaf colour carried past the outline
    out = np.dstack([ndimage.map_coordinates(full[..., ch], [xy[..., 1], xy[..., 0]], order=1, mode="nearest") for ch in range(3)]); out /= out.mean((0, 1))
    return np.clip(out.mean(2, keepdims=True) * 0.6 + out * 0.4, 0, 2)


def _stripes(seed, veins, mid):
    """Parallel-veined blade: palm leaflets, grass, bamboo."""
    rng = np.random.default_rng(seed); u = (np.arange(CW) + 0.5) / CW; g = np.ones(CW)
    for f in veins: g += 0.07 * np.sin(TAU * f * u + rng.random() * 6) * (0.6 + 0.4 * np.sin(TAU * 3 * u + rng.random() * 6))
    g += mid * np.exp(-(((u - 0.5) / 0.03) ** 2)) - 0.12 * np.exp(-(((u - 0.5) / 0.09) ** 2))
    n = ndimage.gaussian_filter(rng.normal(0, 1, (CH, CW)), (40, 1.2), mode="wrap"); a = g[None] * (1 + n / n.std() * 0.07)
    return np.dstack([a * 1.0, a, a * 0.95])


def _croton(seed, src):
    """Yellow and orange veins and blotches on a green blade."""
    rng = np.random.default_rng(seed); v, u = np.mgrid[0:CH, 0:CW]; t = 1 - (v + 0.5) / CH; s = (u + 0.5) / CW - 0.5
    vein = np.exp(-((s / 0.05) ** 2)) + 0.9 * np.exp(-(((((t - abs(s) * 0.5) * 11) % 1 - 0.5) / 0.13) ** 2)) * (1 - abs(s) * 1.2)
    blot = ndimage.gaussian_filter(rng.normal(0, 1, (CH, CW)), (9, 7)); blot = np.clip(blot / blot.std() - 0.55, 0, 1)
    k = np.clip(vein * 0.85 + blot, 0, 1)[..., None]
    g, y = lin(("#3f7a1e", "#4d8a22", "#5b2a1c", "#3a6a1c", "#a8401c")[seed - 1]), lin(("#f0c02a", "#f3d23c", "#e06a24", "#e8a02c", "#f2b02c")[seed - 1])
    return (g * (1 - k) + y * k) * src.mean(2, keepdims=True)


def atlas():
    """Path of the leaf atlas. Values are relative to the mean of each leaf, halved and stored as sRGB."""
    path = os.path.join(CACHE, "leaf_atlas_4.png")
    if os.path.exists(path): return path
    os.makedirs(CACHE, exist_ok=True); out = np.ones((ROWS * CH, COLS * CW, 3)); root = os.path.join(assets.DIR, "model"); cells = {}
    for kind, (scan, a, d, boxes) in SOURCES.items():
        assets.model(scan); t = os.path.join(root, scan + "_2k", "textures")
        m = np.asarray(Image.open(os.path.join(t, a)).convert("L")) > 128; img = _lin(np.asarray(Image.open(os.path.join(t, d)).convert("RGB"), np.float32) / 255)
        for i, b in zip(CELL[kind], boxes): cells[i] = _straighten(m, img, b[:4], b[4])
    cells[26] = _stripes(3, (9, 17, 31), 0.35); cells[27] = _stripes(4, (6, 11, 19), 0.2)
    grey = cells[CELL["broad"][0]]
    for j, i in enumerate(CELL["croton"]): cells[i] = _croton(j + 1, grey) * 2
    v, u = np.mgrid[0:CH, 0:CW] / np.array([CH, CW])[:, None, None]; cells[30] = np.dstack([0.85 + 0.3 * np.abs(np.sin(u * 9 * np.pi)) * (1 - v) ** 0.5] * 3); cells[31] = np.ones((CH, CW, 3))
    for i, c in cells.items(): y, x = divmod(i, COLS); out[y * CH : (y + 1) * CH, x * CW : (x + 1) * CW] = np.clip(c, 0, 2) / 2
    tmp = path + f".{os.getpid()}.png"; Image.fromarray((np.clip(_srgb(out), 0, 1) * 255).astype(np.uint8)).save(tmp); os.replace(tmp, path)
    return path


# ------------------------------------------------------------------ geometry
class Geo:
    """Vertices, triangles, texture coordinates and colours per material."""

    def __init__(self):
        self.p, self.n = {}, {}

    def add(self, mat, V, F, UV, C, N=None):
        V = np.asarray(V, np.float32).reshape(-1, 3); q = self.p.setdefault(mat, [[], [], [], [], 0])
        if LIGHT: self.n.setdefault(mat, []).append(np.zeros_like(V) if N is None else np.asarray(N, np.float32).reshape(-1, 3))
        C = np.broadcast_to(np.asarray(C, np.float32), (len(V), np.shape(C)[-1])); C = C if C.shape[1] == 4 else np.hstack([C, np.ones((len(V), 1), np.float32)])
        q[0].append(V); q[1].append(np.asarray(F, np.int32).reshape(-1, 3) + q[4]); q[2].append(np.asarray(UV, np.float32).reshape(-1, 2)); q[3].append(C.astype(np.float32)); q[4] += len(V)

    def merged(self):
        return {m: [np.concatenate(a) for a in q[:4]] for m, q in self.p.items()}

    def tris(self):
        return sum(len(f) for q in self.p.values() for f in q[1])

    # ---- leaves
    def leaves(self, mat, P, A, N, L, W, cell, col, shape="lance", curl=0.5, fold=0.25, sag=0.0):
        """n leaves at once. P foot of the blade, A direction, N upper side, L and W size, cell picture, col albedo.
        curl bends the blade towards its underside (radians at the tip), sag lets it hang."""
        n = len(P)
        if not n: return
        if shape == "kite" or LIGHT: return self.kites(mat, P, A, N, L, W, cell, col, fold, sag if shape == "kite" else np.asarray(sag) * 0.5 + np.asarray(curl) * 0.35)
        t, w = SHAPE[shape]; K = len(t); f = lambda x: np.broadcast_to(np.asarray(x, float), (n,))[:, None]
        L, W, curl, fold, sag = f(L), f(W), f(curl), f(fold), f(sag)
        A = unit(A); N = unit(N - (N * A).sum(1, keepdims=True) * A); S = np.cross(A, N)
        m = 2 + 3 * (K - 2); V = np.empty((n, m, 3)); UV = np.empty((n, m, 2)); V[:, 0] = p = np.asarray(P, float)
        cell = np.broadcast_to(np.asarray(cell), (n,)); cx, cy = (cell % COLS)[:, None], (ROWS - 1 - cell // COLS)[:, None]
        uv = lambda u, v: np.concatenate([(cx + 0.03 + 0.94 * u) / COLS, (cy + 0.015 + 0.97 * v) / ROWS], 1); UV[:, 0] = uv(0.5, t[0])
        for k in range(1, K):
            tm = (t[k] + t[k - 1]) / 2; a = curl * tm; d = unit(A * np.cos(a) - N * np.sin(a) - UP * sag * tm); p = p + d * (t[k] - t[k - 1]) * L
            if k == K - 1: V[:, m - 1] = p; UV[:, m - 1] = uv(0.5, 1.0); break
            nn = unit(np.cross(S, d)); h = W / 2 * w[k]; j = 3 * k - 2
            V[:, j], V[:, j + 1], V[:, j + 2] = p - S * h * np.cos(fold) + nn * h * np.sin(fold), p, p + S * h * np.cos(fold) + nn * h * np.sin(fold)
            UV[:, j], UV[:, j + 1], UV[:, j + 2] = uv(0.0, t[k]), uv(0.5, t[k]), uv(1.0, t[k])
        T = [(0, 1, 2), (0, 2, 3)]
        for k in range(1, K - 2): a, b = 3 * k - 2, 3 * k + 1; T += [(a, b, b + 1), (a, b + 1, a + 1), (a + 1, b + 1, b + 2), (a + 1, b + 2, a + 2)]
        a = m - 4; T += [(a, m - 1, a + 1), (a + 1, m - 1, a + 2)]
        F = (np.arange(n)[:, None, None] * m + np.array(T)[None]).reshape(-1, 3)
        col = np.asarray(col, float); col = np.broadcast_to(col, (n, col.shape[-1])); self.add(mat, V.reshape(-1, 3), F, UV.reshape(-1, 2), np.repeat(col, m, 0))

    def kites(self, mat, P, A, N, L, W, cell, col, fold=0.3, sag=0.0):
        """Small leaves as two triangles that share the midrib."""
        n = len(P); f = lambda x: np.broadcast_to(np.asarray(x, float), (n,))[:, None]; L, W, fold = f(L), f(W), f(fold); A = unit(np.asarray(A, float) - UP * f(sag)); N = unit(N - (N * A).sum(1, keepdims=True) * A); S = np.cross(A, N); P = np.asarray(P, float)
        m, h = P + A * L * 0.45, W / 2; V = np.stack([P, m - S * h * np.cos(fold) + N * h * np.sin(fold), P + A * L, m + S * h * np.cos(fold) + N * h * np.sin(fold)], 1); cell = np.broadcast_to(np.asarray(cell), (n,)); cx, cy = (cell % COLS)[:, None], (ROWS - 1 - cell // COLS)[:, None]
        UV = np.concatenate([(cx + np.array([0.5, 0.03, 0.5, 0.97])[None])[..., None] / COLS, (cy + np.array([0.015, 0.45, 0.985, 0.45])[None])[..., None] / ROWS], 2)
        F = (np.arange(n)[:, None, None] * 4 + np.array([(0, 2, 1), (0, 3, 2)])[None]).reshape(-1, 3); col = np.asarray(col, float); col = np.broadcast_to(col, (n, col.shape[-1])); self.add(mat, V.reshape(-1, 3), F, UV.reshape(-1, 2), np.repeat(col, 4, 0), np.repeat(unit(N + UP * 0.5), 4, 0) if LIGHT else None)

    def feathers(self, mat, rng, P, A, N, L, pairs, ll, lw, cell, col, shape="kite", foot=0.2, spread=1.1, sag=0.5, tip=True, light=0.08):
        """Compound leaves: `pairs` leaflets on both sides of a stalk of length L that hangs by `sag`."""
        n = len(P); k = 2 * pairs + (1 if tip else 0); L = np.broadcast_to(np.asarray(L, float), (n,)); s = np.repeat(np.linspace(foot, 0.97, pairs), 2); sg = np.tile([1.0, -1.0], pairs)
        if tip: s, sg = np.append(s, 1.0), np.append(sg, 0.0)
        A = unit(A); N = unit(N - (N * A).sum(1, keepdims=True) * A); S = np.cross(A, N); D = unit(A[:, None] - UP * (sag * s[None, :, None])); Q = np.asarray(P)[:, None] + (A[:, None] - UP * (sag * 0.5 * s[None, :, None])) * (s[None, :, None] * L[:, None, None])
        W = S[:, None] * sg[None, :, None]; th = spread * np.abs(sg) * (1 - 0.35 * s); B = D * np.cos(th)[None, :, None] + W * np.sin(th)[None, :, None] + rng.normal(0, 0.12, (n, k, 3)); M = np.broadcast_to(N[:, None], B.shape) + rng.normal(0, 0.22, B.shape)
        z = rng.uniform(0.85, 1.12, (n, k)); C = np.repeat(np.broadcast_to(col, (n, 3)), k, 0) * np.exp(rng.normal(0, light, (n * k, 1))); cell = rng.choice(np.atleast_1d(cell), n * k)
        self.leaves(mat, Q.reshape(-1, 3), B.reshape(-1, 3), M.reshape(-1, 3), (ll * z).ravel(), (lw * z).ravel(), cell, C, shape, 0.5, 0.3, 0.25)

    def pinnate2(self, mat, rng, P, A, N, L, arms, pairs, ll, lw, cell, col, sag=0.5):
        """Double-feathered leaves of the acacia family: `arms` pairs of side stalks, each with `pairs` pairs of leaflets."""
        n = len(P); A = unit(A); N = unit(N - (N * A).sum(1, keepdims=True) * A); S = np.cross(A, N); s = np.repeat(np.linspace(0.32, 1.0, arms), 2); sg = np.tile([1.0, -1.0], arms); L = np.asarray(L, float)[:, None, None]
        D = unit(A[:, None] - UP * (sag * s[None, :, None])); Q = np.asarray(P)[:, None] + (A[:, None] - UP * (sag * 0.5 * s[None, :, None])) * s[None, :, None] * L; th = 1.05 - 0.45 * s; B = unit(D * np.cos(th)[None, :, None] + S[:, None] * (sg * np.sin(th))[None, :, None] + rng.normal(0, 0.12, (n, 2 * arms, 3)))
        size = np.broadcast_to(L * 0.52 * (0.75 + 0.45 * np.sin(s * 2.6))[None, :, None], (n, 2 * arms, 1)); self.feathers(mat, rng, Q.reshape(-1, 3), B.reshape(-1, 3), np.repeat(N, 2 * arms, 0) + rng.normal(0, 0.15, (n * 2 * arms, 3)), size.reshape(-1), pairs, ll, lw, cell, np.repeat(col, 2 * arms, 0), "kite", 0.1, 1.1, sag * 0.6, light=0.05)

    def foliage(self, mat, P, A, N, L, W, cell, col, shape, curl, fold, sag, fine):
        """Leaves in two grades: `fine` ones with the full outline, the others as a folded rhombus."""
        for k, sh in ((fine, shape), (~fine, "rhomb")): self.leaves(mat, P[k], A[k], N[k], L[k], W[k] * (1 if sh == shape else 1.15), cell[k], col[k], sh, curl[k], fold[k], sag[k])

    # ---- wood
    def tube(self, mat, pts, r, seg=6, col=(1, 1, 1), v0=0.0, tile=1.0, wrap=None, bump=None, cap=False):
        """Tapered tube through points. Bark repeats every `tile` metres along it and a whole number of times around it."""
        if LIGHT: seg = 3 if seg < 8 else 5 if seg < 14 else 8
        pts = np.asarray(pts, float); r = np.broadcast_to(np.asarray(r, float), (len(pts),)); n = len(pts)
        d = np.gradient(pts, axis=0); d = unit(d); s = unit(np.cross(d[0], [0.31, 0.95, 0.05] if abs(d[0][2]) > 0.5 else UP)); ring, nor = [], []
        th = np.arange(seg + 1) / seg * TAU; c, si = np.cos(th)[:, None], np.sin(th)[:, None]
        for i in range(n):
            s = unit(s - d[i] * (s @ d[i])); b = np.cross(d[i], s); q = r[i] if bump is None else r[i] * bump(th, i)[:, None]
            ring.append(pts[i] + (s * c + b * si) * q); nor.append(s * c + b * si)
        V = np.concatenate(ring); nor = np.concatenate(nor); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]) + v0
        k = wrap or max(1, round(TAU * float(r.max()) / tile)); UV = np.stack([np.tile(np.arange(seg + 1) / seg * k, n), np.repeat(run / tile, seg + 1)], 1)
        i = np.arange(n - 1)[:, None] * (seg + 1) + np.arange(seg)[None]; i = i.ravel(); j = i + seg + 1
        F = np.concatenate([np.stack([i, i + 1, j + 1], 1), np.stack([i, j + 1, j], 1)])
        if cap: nor = np.vstack([nor, d[-1:]]); V = np.vstack([V, pts[-1:] + d[-1:] * r[-1] * 0.3]); UV = np.vstack([UV, UV[-1:]]); a = (n - 1) * (seg + 1) + np.arange(seg); F = np.vstack([F, np.stack([a, a + 1, np.full(seg, len(V) - 1)], 1)])
        if np.ndim(col) == 2 and len(col) != len(V): col = np.repeat(col[:: max(1, len(col) // n)][:n], seg + 1, 0); col = np.vstack([col, col[-1:]])[: len(V)]
        self.add(mat, V, F, UV, col, nor)

    # ---- pictures of leaves
    def cards(self, mat, P, N, U, w, h, rect, col, cup=0.16, rows=1, centre=None, soft=0.7):
        """Bent cards showing photographed bunches: P middle, N facing side, U upwards on the picture, rect = its place in the atlas."""
        n = len(P)
        if not n: return
        f = lambda x: np.broadcast_to(np.asarray(x, float), (n,))[:, None, None]; w, h = f(w), f(h); N = unit(N); U = unit(U - (U * N).sum(1, keepdims=True) * N); R = np.cross(U, N); g, k = 3, rows + 1; b, a = np.meshgrid(np.linspace(-0.5, 0.5, k), np.linspace(-0.5, 0.5, g), indexing="ij"); a, b = a.ravel()[None, :, None], b.ravel()[None, :, None]
        V = P[:, None] + R[:, None] * a * w + U[:, None] * b * h - N[:, None] * (a * a + (b * b if rows > 1 else 0)) * 4 * cup * w * 0.5; rect = np.broadcast_to(np.asarray(rect, float), (n, 4))[:, None]; UV = np.concatenate([rect[..., 0:1] + (a + 0.5) * (rect[..., 2:3] - rect[..., 0:1]), rect[..., 1:2] + (b + 0.5) * (rect[..., 3:4] - rect[..., 1:2])], 2)
        out = unit(V - centre) if centre is not None else np.repeat(N[:, None], g * k, 1); M = unit(out * soft + N[:, None] * (1 - soft) + R[:, None] * a * 0.5 + U[:, None] * b * 0.5); q = np.array([(i * g + j, i * g + j + 1, (i + 1) * g + j + 1, (i + 1) * g + j) for i in range(rows) for j in range(2)]); T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        F = (np.arange(n)[:, None, None] * g * k + T[None]).reshape(-1, 3); col = np.asarray(col, float); self.add(mat, V.reshape(-1, 3), F, UV.reshape(-1, 2), np.repeat(np.broadcast_to(col, (n, col.shape[-1])), g * k, 0), M.reshape(-1, 3))

    def strip(self, mat, pts, S, U, half, drop, rect, col, seg=6):
        """A long leaf as a bent strip with its sides hanging by `drop` radians."""
        k = np.linspace(0, len(pts) - 1, seg + 1); at = lambda A: np.stack([np.interp(k, np.arange(len(pts)), A[:, i]) for i in range(3)], 1); P, S, U = at(pts), unit(at(S)), unit(at(U)); t = k / k[-1]; V, N, UV = [], [], []
        for x in (-1, 0, 1): V.append(P + (S * x * math.cos(drop) - U * abs(x) * math.sin(drop)) * half); N.append(unit(U + S * x * 0.6)); UV.append(np.stack([np.full(seg + 1, rect[0] + (x + 1) / 2 * (rect[2] - rect[0])), rect[1] + t * (rect[3] - rect[1])], 1))
        m = seg + 1; F = [t for c in (0, 1) for i in range(seg) for t in ((c * m + i, (c + 1) * m + i, (c + 1) * m + i + 1), (c * m + i, (c + 1) * m + i + 1, c * m + i + 1))]
        if (np.cross(S, np.gradient(P, axis=0)) * U).sum() < 0: F = [t[::-1] for t in F]          # faces look the way their normals do
        self.add(mat, np.concatenate(V), F, np.concatenate(UV), col, np.concatenate(N))


# where the edge of a leaf runs: distance from the stalk and share of the full width
SHAPE = {
    "lance": ((0, 0.30, 0.68, 1), (0, 0.97, 0.80, 0)), "ovate": ((0, 0.28, 0.65, 1), (0, 1.0, 0.78, 0)), "obovate": ((0, 0.40, 0.76, 1), (0, 0.72, 1.0, 0)), "oval": ((0, 0.25, 0.72, 1), (0, 0.92, 0.92, 0)),
    "rhomb": ((0, 0.48, 1), (0, 1.0, 0)), "kite": ((0, 0.45, 1), (0, 1.0, 0)), "strap": ((0, 0.08, 0.60, 1), (0, 0.8, 1.0, 0)), "blade": ((0, 0.35, 1), (0, 1.0, 0)), "fine": ((0, 0.12, 0.42, 0.72, 0.90, 1), (0, 0.55, 1.0, 0.86, 0.45, 0)),
}


def jitter(rng, col, n, light=0.16, hue=0.10):
    """Leaf to leaf differences: lighter and darker, yellower and bluer."""
    k = np.exp(rng.normal(0, light, (n, 1))); h = rng.normal(0, hue, (n, 1))
    return np.clip(np.broadcast_to(col, (n, 3)) * k * np.exp(np.hstack([h, h * 0.35, -h * 0.6])), 0.002, 0.95)


MOOD = {}           # state of the bough being grown: more fresh leaves, more dry ones, share of its twigs that still carry leaves


def aged(rng, col, group, share=0.11, olive="#746f35", dry="#75603f"):
    """Leaves past their best: olive and yellow ones everywhere, more on some twigs than on others, and a few brown ones."""
    n = len(col); k = np.exp(rng.normal(-0.6, 1.4, int(group.max()) + 1 if n else 1))[group] if n else np.zeros(0); r = rng.random(n) / np.maximum(k, 1e-3); share = min(0.95, share + MOOD.get("dry", 0.0)); col = np.array(col)
    a = r < share; t = rng.uniform(0.35, 1.0, int(a.sum()))[:, None]; col[a] = col[a] * (1 - t) + jitter(rng, lin(olive), int(a.sum()), 0.22, 0.12) * t
    b = r < share * 0.13 + 0.9 * MOOD.get("dry", 0.0); col[b] = jitter(rng, lin(dry), int(b.sum()), 0.25, 0.12); return col


# ------------------------------------------------------------------ branching
def colonise(pos, par, targets, step, kill, rng, lift=0.0, wander=0.18, reach=99.0, rounds=260):
    """Space colonisation: branches grow towards the nearest free targets until every target is reached (Runions 2007)."""
    pos, par = np.asarray(pos, float), list(par); A = np.asarray(targets, float); d, near = cKDTree(pos).query(A); alive = d > kill; stuck = np.zeros(len(A), bool)
    for _ in range(rounds):
        act = np.nonzero(alive & (d < reach) & ~stuck)[0]
        if not len(act): break
        u, inv = np.unique(near[act], return_inverse=True); s = np.zeros((len(u), 3)); np.add.at(s, inv, unit(A[act] - pos[near[act]]))
        new = pos[u] + unit(unit(s) + UP * lift + rng.normal(0, wander, (len(u), 3))) * step
        q, _i = cKDTree(pos).query(new); ok = q > 0.5 * step
        stuck[act[~ok[inv]]] = True
        if not ok.any(): continue
        base = len(pos); pos = np.vstack([pos, new[ok]]); par += list(u[ok])
        d2, n2 = cKDTree(new[ok]).query(A); better = d2 < d; d[better], near[better] = d2[better], base + n2[better]; stuck &= ~better
        alive &= d > kill
    return pos, np.array(par)


def pipe(par, tip, base, power=2.35):
    """Thickness of every node from the twigs it carries, scaled so that the trunk gets its measured radius."""
    n = len(par); a = np.zeros(n)
    for i in range(n - 1, 0, -1):
        a[i] = max(a[i], tip**power); a[par[i]] += a[i]
    r = a ** (1 / power); r[0] = r[1] if n > 1 else base
    return tip + (r - tip) * (base - tip) / max(r[0] - tip, 1e-9)


def chains(pos, par, r):
    """Splits a branching into unbroken runs, each following its thickest child."""
    n = len(par); kids = [[] for _ in range(n)]
    for i in range(1, n): kids[par[i]].append(i)
    out, todo = [], [(None, 0)]
    while todo:
        p, i = todo.pop(); run = [i] if p is None else [p, i]
        while kids[i]:
            k = sorted(kids[i], key=lambda j: -r[j]); todo += [(i, j) for j in k[1:]]; i = k[0]; run.append(i)
        out.append(run)
    return out


def relax(pos, par, fixed, times=2):
    """Takes the jitter of the growth steps out of the branches."""
    n = len(par); par = np.asarray(par); free = np.arange(n) > fixed
    for _ in range(times):
        s, c = np.zeros_like(pos), np.zeros(n); np.add.at(s, par[1:], pos[1:]); np.add.at(c, par[1:], 1)
        k = free & (c > 0); pos[k] = pos[k] * 0.5 + 0.25 * pos[par[k]] + 0.25 * s[k] / c[k][:, None]
    return pos


def wood(G, mat, pos, par, r, col=(1, 1, 1), flare=0.35, tile=1.0, rng=None, thin=0.0):
    """Skin for a branching. The trunk gets root flare and an uneven section."""
    rng = rng or np.random.default_rng(0)
    for run in chains(pos, par, r):
        P, R = pos[run], r[run].copy()
        if run[0] != 0 and len(run) > 1: R[0] = min(R[0], R[1] * 1.25)
        if LIGHT and R.max() < max(0.034 * THIN / 0.16, THIN * r[0]): continue
        keep = [0]; gap = lambda i: max(5.5 * R[i], 0.8) if LIGHT else max(1.4 * R[i], 0.10)
        for i in range(1, len(run)):
            if np.linalg.norm(P[i] - P[keep[-1]]) > gap(i) or i == len(run) - 1: keep.append(i)
        P, R = P[keep], R[keep]
        if len(P) < 2 or R.max() < thin: continue
        big = float(R[: max(1, len(R) // 3)].mean()); seg = 3 if big < 0.010 else 4 if big < 0.02 else 5 if big < 0.045 else 8 if big < 0.11 else 14 if big < 0.24 else 22
        R[-1] *= 0.6; bump = None
        if run[0] == 0 and flare:
            if not LIGHT:          # close rings at the foot, and a skirt that goes into the soil
                s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.unique(np.concatenate([[0, 0.04, 0.09, 0.15, 0.22, 0.31, 0.42, 0.56], s[s > 0.6]])); t = t[t <= s[-1]]; R = np.interp(t, s, R); P = np.stack([np.interp(t, s, P[:, i]) for i in range(3)], 1); P, R, seg = np.vstack([P[:1] - UP * 0.16, P]), np.append(R[0], R), 34
            ph, k = rng.random(4) * TAU, rng.integers(4, 7); h = np.maximum(P[:, 2] - max(P[0, 2], 0.0), 0)
            bump = lambda th, i: 1 + (flare * (0.4 if LIGHT else 1.0) * np.exp(-h[i] / 0.34)) * (0.85 + 0.45 * np.cos(k * th + ph[0]) + 0.2 * np.cos((k + 2) * th + ph[1])) + (0 if LIGHT else 1.5) * flare * np.exp(-h[i] / 0.13) * np.clip(np.cos(k * th + ph[0]), 0, 1) ** 1.5 + 0.05 * np.cos(2 * th + ph[2] + h[i] * 0.7) + 0.035 * np.cos(5 * th + ph[3] - h[i] * 0.5)
        G.tube(mat, P, R, seg, col, tile=tile, bump=bump, v0=rng.random())


def rosettes(rng, tip, axis, count, spread=(0.45, 1.55), stagger=0.05):
    """Leaves round the end of a twig on the golden angle. Returns foot, direction, upper side and age (0 young, 1 old)."""
    n = len(tip); k = np.asarray(count); I = np.repeat(np.arange(n), k); j = np.concatenate([np.arange(c) for c in k]) if n else np.zeros(0)
    age = (j + rng.random(len(j))) / k[I]; ax = unit(axis)[I]; s = unit(np.cross(ax, UP + 0.01)); b = np.cross(ax, s)
    phi = j * 2.39996 + rng.random(n)[I] * TAU + rng.normal(0, 0.18, len(j)); th = spread[0] + (spread[1] - spread[0]) * age**0.8 + rng.normal(0, 0.13, len(j))
    side = s * np.cos(phi)[:, None] + b * np.sin(phi)[:, None]; A = ax * np.cos(th)[:, None] + side * np.sin(th)[:, None]; N = ax * np.sin(th)[:, None] - side * np.cos(th)[:, None]
    return tip[I] - ax * (age * stagger)[:, None], A, N, age, I


def twigs(G, mat, pos, r, tips, out, rng, r0=0.006, bow=0.15, col=(1, 1, 1), reach=None):
    """A short bent twig from the nearest branch to every leaf bunch. Returns the direction in which each one ends."""
    d, i = cKDTree(pos).query(tips); a = pos[i]; L = np.linalg.norm(tips - a, axis=1, keepdims=True); mid = (a + tips) / 2 + (rng.normal(0, 1, a.shape) * 0.5 - out * 0.8 + UP * -0.2) * bow * L
    n = len(tips); seg = 3; R = np.stack([np.minimum(r[i], r0 * 1.6), np.full(n, r0), np.full(n, r0 * 0.6)], 1); P = np.stack([a, mid, tips], 1); D = unit(np.stack([mid - a, tips - a, tips - mid], 1))
    s = unit(np.cross(D, UP + np.array([0.02, 0.01, 0]))); b = np.cross(D, s); th = np.arange(seg) / seg * TAU
    V = P[:, :, None] + (s[:, :, None] * np.cos(th)[None, None, :, None] + b[:, :, None] * np.sin(th)[None, None, :, None]) * R[:, :, None, None]
    F = [(k * seg + q, k * seg + (q + 1) % seg, (k + 1) * seg + (q + 1) % seg, (k + 1) * seg + q) for k in range(2) for q in range(seg)]; F = np.array([t for f in F for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])
    F = (np.arange(n)[:, None, None] * 9 + F[None]).reshape(-1, 3); UV = np.tile(np.stack([np.tile(th / TAU, 3), np.repeat([0, 0.1, 0.2], 3)], 1), (n, 1)); G.add(mat, V.reshape(-1, 3), F, UV, col)
    return D[:, 2]


def lumps(rng, a, b, zc, up, down, n, size, flat=1.0, low=-0.45, loose=0.13, gaps=0.10):
    """Centres and radii of the bunches that make up a crown, spread unevenly over a dome with half axes a, b, up and down."""
    i = np.arange(n) + 0.5; z = 1 - (1 - low) * i / n; ph = i * 2.39996 + rng.random() * 6; h = np.sqrt(np.maximum(0, 1 - z * z))
    D = unit(np.stack([h * np.cos(ph), h * np.sin(ph), z], 1) + rng.normal(0, 0.17, (n, 3))); s = (size[0] + (size[1] - size[0]) * rng.random(n) ** 1.3) * (0.80 + 0.30 * np.sqrt(np.clip(1 - D[:, 2], 0, 1)))
    ax = np.stack([np.full(n, a), np.full(n, b), np.where(D[:, 2] > 0, up, down)], 1); k = 0.95 * np.exp(np.clip(rng.normal(0, loose, n), -2 * loose, 1.25 * loose))[:, None]
    # slow waves in the outline, so that one side bulges and another is thin
    w = rng.normal(0, 1, (3, 3)); k *= 1 + 0.10 * np.clip(np.sin(D @ w.T * 1.7 + rng.random(3) * 6).sum(1), -1.4, 1.4)[:, None]
    C = D * ax * k - D * s[:, None] * 0.75; C[:, 2] += zc; go = rng.random(n) > gaps
    return C[go], s[go], np.array([1, 1, flat])


def masses(rng, R, H, zc, up, down, n, size, low, gaps, flat):
    """Centres and radii of the bunches of a crown that has several heads, one for every big limb, with air between them."""
    m = int(np.clip(round(2.3 + R * 0.40 + rng.uniform(-0.8, 0.8)), 3, 7)); i = np.arange(m); q = np.sqrt((i + 0.35) / m); a = i * 2.39996 + rng.random() * TAU + rng.normal(0, 0.28, m); r = R * rng.uniform(0.42, 0.60, m) * (1.06 - 0.20 * q); d = np.maximum(0, (R - r)) * q * rng.uniform(0.82, 1.08, m)
    top = zc + up * (1 - 0.62 * q**2) * rng.uniform(0.86, 1.03, m); z = H * top - r * 0.78; M = np.stack([np.cos(a) * d, np.sin(a) * d, np.maximum(z, H * (zc - 0.6 * down))], 1); f = np.array([1, 1, 0.74 * flat ** 0.5])
    skirt = rng.random(m) < 0.75; S = M[skirt] * [1.03, 1.03, 1] - UP * (H * down * rng.uniform(0.55, 1.0, int(skirt.sum())))[:, None]; M, r = np.vstack([M, S]), np.append(r, r[skirt] * rng.uniform(0.62, 0.85, int(skirt.sum())))      # a lower storey hangs under most heads
    k = rng.choice(len(M), n * 26, p=r**2 / (r**2).sum()); D = unit(rng.normal(0, 1, (len(k), 3))); P = M[k] + D * f * (r[k] * rng.uniform(0.92, 1.0, len(k)))[:, None]; c = M.mean(0); deep = np.zeros(len(P))
    for b, w in zip(M, r): deep = np.maximum(deep, 1 - np.linalg.norm((P - b) / f, axis=1) / w)
    s = (size[0] + (size[1] - size[0]) * rng.random(len(P)) ** 1.5) * rng.uniform(0.68, 0.92, len(P)); go = (deep < 0.12) & (P[:, 2] > H * (zc - down) * 0.95) & ((D @ [0, 0, 1] > low) | (rng.random(len(P)) < 0.12)) & (((P - c) * D).sum(1) > -0.35 * r[k]); P, s = P[go], s[go]
    lo, hi = 0.25, 1.6
    for _ in range(9):          # as many bunches as asked for, evenly packed
        g = (lo + hi) / 2; pick = []; X, Y = np.empty((0, 3)), np.empty(0)
        for j in range(len(P)):
            if not len(X) or (np.linalg.norm(X - P[j], axis=1) > g * (Y + s[j]) * 0.5).all(): pick.append(j); X, Y = np.vstack([X, P[j]]), np.append(Y, s[j])
            if len(pick) > n * 1.1: break
        lo, hi = (g, hi) if len(pick) > n else (lo, g)
    C, s = P[pick], s[pick] * 1.0; thin = np.sin(C @ (rng.normal(0, 1, (3, 3)).T * 2.2 / R) + rng.random(3) * 6).sum(1) / 3; go = rng.random(len(C)) > gaps * np.clip(1 + 3.2 * thin, 0, 4); return C[go], s[go]


def hull(rng, C, s, flat, density, inside=0.16, below=0.35, thick=0.22):
    """Points for leaf bunches on the outer skin of a set of lumps, with their outward direction."""
    pts, nor, own = [], [], []
    mid = C.mean(0)
    for k, (c, r) in enumerate(zip(C, s)):
        n = int(density * 4 * math.pi * r * r); D = unit(rng.normal(0, 1, (n, 3))); out = unit(c - mid + UP * 0.6)
        D = D[(D @ out > -below) | (D[:, 2] > 0.55)]; p = c + D * r * flat * rng.uniform(1 - thick, 1.05, (len(D), 1)); pts.append(p); nor.append(D); own.append(np.full(len(D), k))
    P, N, K = np.concatenate(pts), np.concatenate(nor), np.concatenate(own); deep = np.zeros(len(P))
    for c, r in zip(C, s): q = (P - c) / flat; deep = np.maximum(deep, 1 - np.linalg.norm(q, axis=1) / r)
    keep = (deep < 0.26) | (rng.random(len(P)) < inside)
    return P[keep], N[keep], K[keep]


def spaced(rng, P, gap):
    """Subset of points at least about `gap` apart."""
    i = rng.permutation(len(P)); T = cKDTree(P); dead = np.zeros(len(P), bool); out = []
    for k in i:
        if not dead[k]: out.append(k); dead[T.query_ball_point(P[k], gap)] = True
    return P[np.array(out)]


def stem(rng, top, lean=0.12, step=0.22, kink=0.03):
    """Trunk from the ground to the first fork, slightly bent."""
    n = max(3, int(top / step) + 1); h = np.linspace(0, top, n); a = rng.random() * TAU; b = rng.random() * TAU
    x = lean * top * (h / top) ** 1.4; w = kink * np.sin(h / top * 4.2 + b)
    return np.stack([x * np.cos(a) - w * np.sin(a), x * np.sin(a) + w * np.cos(a), h], 1), [0] + list(range(n - 1))


def limbs(rng, pos, par, count, tilt, length, step=0.24, rise=0.5, start=None):
    """First big limbs from the top of the stem. They leave at `tilt` from upright and bend back up by `rise`."""
    pos, par = [np.asarray(p, float) for p in pos], list(par); top = len(pos) - 1; a0 = rng.random() * TAU
    for i in range(count):
        a = a0 + TAU * (i + rng.uniform(-0.22, 0.22)) / count; t = rng.uniform(*tilt); L = rng.uniform(*length); k = max(2, int(L / step)); j = top - (0 if start is None else int(rng.integers(0, start + 1))); p = pos[j]
        for q in range(k):
            th = t * (1 - rise * q / k) + rng.normal(0, 0.06); a += rng.normal(0, 0.07); p = p + np.array([math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)]) * step
            par.append(j); pos.append(p); j = len(pos) - 1
    return np.array(pos), par


# ------------------------------------------------------------------ round-crowned trees
# A tree is its own trunk and limbs plus copies of a few leafy boughs, one bough for every bunch of the crown. Boughs point
# along +x and are only ever turned about the vertical, so leaves always hang the right way. Three belong to the top of a crown,
# three to its sides and three to the skirt below.
LEAF = "leaf_gloss"      # leathery leaves, "leaf_matt" for thin ones
RISE = (1.15, 0.30, -0.35)


def flush(rng, K, n, mean, spread, own=0.16):
    """Share of fresh light leaves in every bunch; neighbours in one lump go together."""
    return np.clip(rng.normal(mean + MOOD.get("fresh", 0.0), spread, n)[K] + rng.normal(0, own, len(K)), 0, 1)


def blend(a, b, t):
    return lin(a) * (1 - t[:, None]) + lin(b) * t[:, None]


def crown_tree(rng, bark, H, R, fork, trunk, full, size, r0, zc=0.48, up=0.52, down=0.27, low=-0.65, tilt=(0.35, 0.95), first=(1.2, 2.6), count=(2, 5), step=0.3, gaps=0.06, loose=0.12, flat=1.0, floor=1.4, lean=(0.05, 0.2),
               tile=0.8, tip=0.021, flare=0.35, wander=0.20, lift=0.05, start=2, bare=0.0, pale=False):
    """Trunk and limbs up to the foot of every bough, and the list of boughs: which one, where, turn, tilt, size, mirrored.
    `full` says how many times the boughs cover the skin of the crown; nothing hangs lower than `floor`, as on pruned campus trees."""
    u = H * (up + down * 0.5); skin = TAU * R * (R + u) * 0.5 * (1 - low) * 0.95; n = int(full * skin / (math.pi * (0.5 * (size[0] + size[1])) ** 2))
    G = Geo(); pos, par = stem(rng, fork, rng.uniform(*lean)); k0 = len(pos); pos, par = limbs(rng, pos, par, int(rng.integers(*count)), tilt, first, step, start=start)
    C, s = masses(rng, R, H, zc, up, down, n, size, low, gaps + 0.09, flat); k = C[:, 2] - s * flat * 1.12 - 0.22 > floor * rng.uniform(1.0, 1.28, len(C)); C, s = C[k], s[k]
    mid = np.array([0, 0, H * (zc - 0.10)]); out = unit((C - mid) * np.array([1, 1, 1.25])); foot = C - out * s[:, None] * 0.80 * np.array([1, 1, flat]) - UP * 0.10 * s[:, None]
    inner = np.vstack([foot, foot * 0.62 + pos[k0 - 1] * 0.38 + rng.normal(0, 0.25, foot.shape)]); pos, par = colonise(pos, par, inner, step, step * 0.9, rng, lift, wander); d, near = cKDTree(pos).query(foot)
    add = np.arange(len(foot)) + len(pos); pos = np.vstack([pos, foot]); par = np.append(par, near); pos = relax(pos, par, k0); par = np.asarray(par); used = np.zeros(len(pos), bool); used[-len(foot):] = used[:k0] = True
    for j in range(len(pos) - 1, 0, -1): used[par[j]] |= used[j]          # limbs that carry nothing are cut off, as on any pruned tree
    new = np.cumsum(used) - 1; pos, par = pos[used], np.append(0, new[par[1:]])[used]; r = pipe(par, tip, trunk); wood(G, bark, pos, par, r, rng=rng, tile=tile, flare=flare)
    el = np.arcsin(np.clip(out[:, 2], -1, 1)); cls = np.abs(el[:, None] - np.array(RISE)[None]).argmin(1); az = np.arctan2(out[:, 1], out[:, 0]) + rng.normal(0, 0.35, len(C)) + np.where(cls == 0, rng.random(len(C)) * TAU, 0)
    which = cls * 3 + rng.integers(0, 3, len(C)); odd = rng.random(len(C)); side = unit(rng.normal(0, 1, 3) * [1, 1, 0.6]); near = (C - C.mean(0)) @ side / R + 0.30 * np.sin(C @ rng.normal(0, 2.6 / R, 3) + rng.random() * 6); edge = rng.uniform(0.05, 0.40) if rng.random() < 0.30 or pale else 9.0;          # one tree in three has a pale side
    which = np.where(odd < 0.022 + 0.34 * bare, 9, np.where(odd < 0.21 + 0.62 * bare, 10, np.where((near > edge) & (odd > 0.25), 11, which)))      # dead, thin and freshly flushed boughs
    return G, np.stack([which, *C.T, az, rng.normal(0, 0.09, len(C)), np.clip(s / r0, 0.62, 1.45), rng.integers(0, 2, len(C))], 1)


def bough(rng, i, bark, r, density, leaf, sub=5, share=(0.46, 0.62), flat=1.0, inside=0.22, gap=0.30, step=0.15, twig=0.005, tip=0.006, base=0.022, below=0.45, up=0.50, noise=0.36):
    """One leafy bunch of radius r, centred on the origin and fed by a branch from the inner side."""
    if MINI: r, sub, share, inside = MINI if isinstance(MINI, tuple) else (MINI, 3, (0.55, 0.75), 0.4)
    global MOOD
    MOOD = {9: dict(keep=0.07, dry=0.8), 10: dict(keep=0.55, dry=0.05), 11: dict(fresh=0.50)}.get(i, {}); G = Geo(); el = RISE[i // 3] if i < 9 else 0.45; out = np.array([math.cos(el), 0, math.sin(el)]); C = unit(rng.normal(0, 1, (sub, 3)) + out * 0.5) * r * rng.uniform(0.30, 0.62, (sub, 1)) * np.array([1, 1, flat]); s = rng.uniform(*share, sub) * r
    P, N, K = hull(rng, C, s, np.array([1, 1, flat]), density, inside, below, 0.25); foot = -out * r * 0.80 * np.array([1, 1, flat]) - UP * 0.10 * r; pos = foot + (C.mean(0) - foot) * np.linspace(0, 0.55, 4)[:, None]
    pos, par = colonise(pos, [0, 0, 1, 2], spaced(rng, P - N * gap * 0.6, gap), step, step * 1.45, rng, 0.0, 0.2); pos = relax(pos, par, 1); q = pipe(par, tip, base); wood(G, bark, pos, par, q, flare=0, rng=rng, tile=0.6)
    d = twigs(G, bark, pos, q, P, N, rng, twig); k = rng.random(len(P)) < MOOD.get("keep", 1.0); P, N, K, d = P[k], N[k], K[k], np.asarray(d)[k]
    leaf(G, rng, P, unit(d * 0.35 + N * 0.38 + UP * up + rng.normal(0, noise, P.shape)), N, K, sub); MOOD = {}; return G


def mango(rng, H=9.4, R=5.5, fork=2.0, trunk=0.25, full=1.65, floor=2.3, low=-0.74, pale=False):
    """Dense dome of drooping lance-shaped leaves, bunched in stars at the twig ends."""
    return crown_tree(rng, "bark_mango", H, R, fork, trunk, full, (0.95, 1.75), 1.35, low=low, floor=floor, pale=pale)


def mango_bough(rng, i=0):
    def leaf(G, rng, P, ax, N, K, m):
        p, a, nn, age, j = rosettes(rng, P, ax, rng.integers(8, 20, len(P)), (0.35, 1.75), 0.11); a = unit(a - UP * (0.15 + 0.75 * age * rng.uniform(0.5, 1.4, len(p)))[:, None] + rng.normal(0, 0.10, a.shape)); k = len(p); f = flush(rng, K, m, 0.08, 0.13, 0.06)[j] * (1 - 0.6 * age); col = aged(rng, jitter(rng, blend("#45602c", "#8c9c42", f), k, 0.14, 0.06), j, 0.12)
        if MOOD.get("fresh"): red = rng.random(len(P))[j] < 0.05; col[red] = jitter(rng, lin("#6a4c38"), int(red.sum()), 0.2, 0.1)          # shoots of the last days hang limp and copper-coloured
        L = rng.uniform(0.115, 0.200, k) * np.exp(rng.normal(0, 0.24, len(P)))[j].clip(0.55, 1.5); G.leaves(LEAF, p, a, nn, L, L * rng.uniform(0.19, 0.27, k), rng.choice(CELL["long"], k), col, "lance", rng.uniform(0.3, 1.1, k), rng.uniform(0.15, 0.55, k), 0.3 + 1.1 * age)
    return bough(rng, i, "bark_mango", 1.35, 14, leaf)


def rain_tree(rng, H=13.0, R=10.0, fork=2.8, trunk=0.44, full=1.5, bare=0.0):
    """Samanea: huge umbrella on rising limbs, fine double-feathered leaves."""
    return crown_tree(rng, "bark_mango", H, R, fork, trunk, full, (1.6, 3.0), 2.2, zc=0.72, up=0.25, down=0.14, low=-0.30, tilt=(0.55, 1.05), first=(3.0, 5.0), count=(3, 6), step=0.45, flat=0.55, floor=3.0, tile=1.1, tip=0.030, lean=(0.02, 0.12), gaps=0.08, bare=bare)


def rain_bough(rng, i=0):
    def leaf(G, rng, P, ax, N, K, m):
        p, a, nn, age, j = rosettes(rng, P, ax, rng.integers(3, 6, len(P)), (0.5, 1.6), 0.22); f = flush(rng, K, m, 0.10, 0.14)[j]; col = aged(rng, jitter(rng, blend("#48642f", "#8a9d45", f), len(p), 0.16, 0.10), j, 0.09); G.pinnate2("leaf_matt", rng, p, a, unit(nn + UP * 0.9), rng.uniform(0.24, 0.36, len(p)), 4, 4, 0.062, 0.031, CELL["small"], col, 0.5)
    return bough(rng, i, "bark_mango", 2.2, 3.4, leaf, sub=6, flat=0.55, gap=0.55, step=0.26, twig=0.007, base=0.030, inside=0.16)


def narra(rng, H=11.0, R=6.2, fork=2.4, trunk=0.32, full=1.5, floor=2.4, bare=0.0):
    """Pterocarpus: wide dome with hanging branch ends, feathered leaves of oval leaflets, light new growth."""
    return crown_tree(rng, "bark_mango", H, R, fork, trunk, full, (1.1, 2.1), 1.6, zc=0.56, up=0.42, down=0.30, low=-0.70, tilt=(0.4, 1.0), first=(1.8, 3.2), count=(3, 6), step=0.34, tile=1.0, floor=floor, bare=bare)


def narra_bough(rng, i=0):
    def leaf(G, rng, P, ax, N, K, m):
        p, a, nn, age, j = rosettes(rng, P, ax, rng.integers(4, 7, len(P)), (0.5, 1.8), 0.22); f = flush(rng, K, m, 0.14, 0.26)[j] * (1 - 0.5 * age); col = aged(rng, jitter(rng, blend("#466631", "#93aa45", f), len(p), 0.16, 0.11), j, 0.09, "#8f8a34"); G.feathers("leaf_gloss", rng, p, a, unit(nn + UP * 0.5), rng.uniform(0.20, 0.30, len(p)), 4, 0.082, 0.050, CELL["gloss"], col, "rhomb", 0.25, 1.15, 0.9)
    return bough(rng, i, "bark_mango", 1.6, 7.0, leaf, gap=0.40, step=0.2)


def mahogany(rng, H=11.0, R=4.6, fork=2.6, trunk=0.23, full=1.5, floor=2.4):
    """Swietenia: tall oval crown, dark shining leaves in bunches, a few bronze old ones."""
    return crown_tree(rng, "bark_mango", H, R, fork, trunk, full, (0.9, 1.7), 1.3, zc=0.60, up=0.40, down=0.33, low=-0.85, tilt=(0.2, 0.75), first=(1.5, 3.2), count=(3, 5), step=0.3, lift=0.15, lean=(0.0, 0.08), floor=floor)


def mahogany_bough(rng, i=0):
    def leaf(G, rng, P, ax, N, K, m):
        p, a, nn, age, j = rosettes(rng, P, ax, rng.integers(5, 9, len(P)), (0.5, 1.8), 0.16); k = len(p); f = flush(rng, K, m, 0.05, 0.16)[j] * (1 - 0.5 * age); col = aged(rng, jitter(rng, blend("#40592b", "#84953e", f), k, 0.17, 0.11), j, 0.11, "#87702c")
        G.feathers("leaf_gloss", rng, p, a, nn, rng.uniform(0.16, 0.24, k), 3, 0.115, 0.043, CELL["long"], col, "rhomb", 0.25, 0.95, 0.8, tip=False)
    return bough(rng, i, "bark_mango", 1.3, 9.5, leaf)


def small_tree(rng, H=4.6, R=1.7, fork=1.3, trunk=0.065, full=1.35, floor=0.9):
    """Young or clipped tree with plain oval leaves."""
    return crown_tree(rng, "bark_grey", H, R, fork, trunk, full, (0.50, 0.88), 0.68, zc=0.60, up=0.40, down=0.30, low=-0.85, tilt=(0.25, 0.7), first=(0.5, 1.0), count=(3, 5), step=0.15, floor=floor, tip=0.008, flare=0.2)


def small_bough(rng, i=0, col=("#456b2b", "#8aa83c"), leaf=(0.07, 0.11), kind="broad"):
    def leaves(G, rng, P, ax, N, K, m):
        p, a, nn, age, j = rosettes(rng, P, ax, rng.integers(6, 11, len(P)), (0.4, 1.6), 0.09); k = len(p); f = flush(rng, K, m, 0.12, 0.2)[j] * (1 - 0.6 * age); C = aged(rng, jitter(rng, blend(*col, f), k, 0.18, 0.11), j, 0.08); L = rng.uniform(*leaf, k); G.leaves(LEAF, p, a, nn, L, L * rng.uniform(0.40, 0.50, k), rng.choice(CELL[kind], k), C, "rhomb", 0.6, 0.3, 0.2 + 0.3 * age)
    return bough(rng, i, "bark_grey", 0.68, 42, leaves, gap=0.18, step=0.09, twig=0.0028, tip=0.003, base=0.009)


def airy_tree(rng, H=7.5, R=3.4, fork=2.0, trunk=0.10, full=1.15, floor=1.9):
    """Ipil-ipil and young acacias: thin leaning stems and see-through feathery leaves."""
    return crown_tree(rng, "bark_grey", H, R, fork, trunk, full, (0.8, 1.6), 1.15, zc=0.62, up=0.40, down=0.25, low=-0.45, tilt=(0.25, 0.8), first=(1.2, 2.4), count=(2, 5), step=0.26, floor=floor, gaps=0.15, loose=0.2, lean=(0.1, 0.35), tip=0.012)


def airy_bough(rng, i=0):
    def leaf(G, rng, P, ax, N, K, m):
        p, a, nn, age, j = rosettes(rng, P, ax, rng.integers(4, 7, len(P)), (0.5, 1.7), 0.2); f = flush(rng, K, m, 0.25, 0.25)[j]; col = aged(rng, jitter(rng, blend("#5a743b", "#95a652", f), len(p), 0.15, 0.10), j, 0.10); G.pinnate2("leaf_matt", rng, p, a, unit(nn + UP * 0.8), rng.uniform(0.18, 0.28, len(p)), 4, 5, 0.040, 0.014, CELL["small"], col, 0.6)
    return bough(rng, i, "bark_grey", 1.15, 4.6, leaf, gap=0.36, step=0.17, twig=0.004, tip=0.005, base=0.013, inside=0.25)


# ------------------------------------------------------------------ trees with level branches
def tiered(rng, bark, H, trunk, tiers, span, prof, count, r0, kinds, lean=0.03, tile=0.8, flare=0.25, rise=0.0, low=0.24, shrink=0.93):
    """A straight stem with storeys of branches: the branch copies reach `span` times the profile over the height."""
    G = Geo(); pos, par = stem(rng, H * 0.99, lean, 0.12, 0.03); G.tube(bark, pos, np.interp(np.linspace(0, 1, len(pos)), [0, 0.04, 1], [trunk * (1 + flare), trunk, trunk * 0.12]), 12, tile=tile); out = []
    for q in range(tiers):
        t = q / max(1, tiers - 1); z = H * (low + (shrink - low) * t) + rng.normal(0, 0.03 * H / tiers * 2); k = int(rng.integers(*count)); a0 = rng.random() * TAU; reach = span * np.interp(t, prof[0], prof[1])
        for b in range(k): out.append([rng.integers(0, kinds), np.interp(z, pos[:, 2], pos[:, 0]), np.interp(z, pos[:, 2], pos[:, 1]), z + rng.normal(0, 0.03), a0 + TAU * (b + rng.uniform(-0.2, 0.2)) / k, rng.normal(rise, 0.05), reach * rng.uniform(0.82, 1.1) / r0, rng.integers(0, 2)])
    return G, np.array(out)


def spray(rng, bark, L, per, width, thick, arch, leaf, gap, step, tip, base, twig, wander=0.12):
    """Level branch along +x with side shoots; leaf bunches stand on its upper side."""
    G = Geo(); n = int(per * L * L * width); u = np.sqrt(rng.uniform(0.02, 1, n)) * L; w = rng.uniform(-1, 1, n) * width * (0.35 + 0.65 * np.sqrt(np.clip(1 - (u / L - 0.55) ** 2 / 0.35, 0, 1))); z = lambda x: arch * np.sin(np.clip(x / L, 0, 1.1) * 2.6) * L
    T = np.stack([u, w * u.clip(0.25 * L), z(u) + rng.normal(0, thick, n) + 0.04 * L * np.sin(u * 9 / L + w * 5)], 1); x = np.linspace(0, 0.45 * L, max(4, int(0.45 * L / step))); pos = np.stack([x, 0 * x, z(x)], 1); par = [0] + list(range(len(x) - 1))
    pos, par = colonise(pos, par, spaced(rng, T, gap), step, step * 1.45, rng, 0.0, wander); pos = relax(pos, par, 1); r = pipe(par, tip, base, 2.2); wood(G, bark, pos, par, r, flare=0, rng=rng, tile=0.6, col=(0.85, 0.75, 0.68))
    d = twigs(G, bark, pos, r, T, unit(T * [1, 1, 0] + 1e-6), rng, twig, bow=0.05); leaf(G, rng, T, d); return G


def talisay(rng, H=8.5, R=4.4, trunk=0.17, tiers=8, r0=3.2):
    """Terminalia catappa: storeys of level branches, big paddle leaves, some of them red."""
    return tiered(rng, "bark_grey", H, trunk, tiers, R, ([0, 0.2, 0.6, 1], [0.92, 1.0, 0.75, 0.25]), (5, 8), r0, 4, rise=-0.06, low=0.36)


def talisay_branch(rng, i=0, L=3.2):
    def leaf(G, rng, T, d):
        ax = unit(d * 0.35 + UP + rng.normal(0, 0.22, T.shape)); p, a, nn, age, j = rosettes(rng, T, ax, rng.integers(7, 13, len(T)), (0.45, 1.65), 0.05); m = len(p); f = np.clip(rng.normal(0.2, 0.25, len(T))[j] * (1 - age), 0, 1); col = aged(rng, jitter(rng, blend("#4a682e", "#92aa46", f), m, 0.17, 0.11), j, 0.12, "#a08a30")
        red = (rng.random(m) < 0.045) & (age > 0.35); col[red] = jitter(rng, lin("#a8481f"), int(red.sum()), 0.25, 0.2); L = rng.uniform(0.16, 0.25, m); G.leaves(LEAF, p, a, nn, L, L * rng.uniform(0.46, 0.56, m), rng.choice(CELL["broad"], m), col, "obovate", rng.uniform(0.2, 0.8, m), rng.uniform(0.1, 0.35, m), 0.1 + 0.6 * age)
    return spray(rng, "bark_grey", L, 9.0, 0.62, 0.13, 0.05, leaf, 0.34, 0.2, 0.008, 0.038, 0.007)


def mantaly(rng, H=4.8, R=1.75, trunk=0.045, tiers=6):
    """Terminalia mantaly 'Tricolor': thin stem, plates of tiny cream-edged leaves with air between them."""
    return tiered(rng, "bark_grey", H, trunk, tiers, R, ([0, 0.25, 0.7, 1], [0.85, 1.0, 0.66, 0.28]), (5, 7), 1.4, 5, lean=0.04, tile=0.6, flare=0.15, rise=-0.10, low=0.20, shrink=0.96)


def mantaly_branch(rng, i=0):
    def leaf(G, rng, T, d):
        ax = unit(UP + d * 0.5 + rng.normal(0, 0.3, T.shape)); p, a, nn, age, j = rosettes(rng, T, ax, rng.integers(5, 9, len(T)), (0.6, 1.7), 0.02); m = len(p); C = jitter(rng, blend("#8c9c55", "#dfe0a8", rng.random(m) ** 1.1), m, 0.10, 0.05); L = rng.uniform(0.026, 0.045, m)
        G.leaves("leaf_matt", p, a, unit(nn + UP), L, L * 0.55, rng.choice(CELL["small"], m), C, "kite", 0, 0.2, 0.05)
    return spray(rng, "bark_grey", 1.4, 330, 0.50, 0.040, 0.075, leaf, 0.10, 0.065, 0.0022, 0.013, 0.0016, 0.10)


def mast_tree(rng, H=7.0, R=0.62, trunk=0.075, density=105, bare=0.20, fresh=0.10):
    """Polyalthia: narrow green spire, wavy leaves hanging straight down."""
    G = Geo(); pos, par = stem(rng, H * 0.985, 0.02, 0.2, 0.03); r = np.interp(np.linspace(0, 1, len(pos)), [0, 0.1, 1], [trunk * 1.25, trunk, 0.008]); G.tube("bark_grey", pos, r, 9, tile=0.5)
    n = int(density * TAU * R * H * 0.55); t = rng.uniform(0.0, 1.0, n); z = (bare + (1 - bare) * t**0.95) * H; prof = lambda t: np.interp(t, [0.0, 0.10, 0.25, 0.6, 0.85, 1.0], [0.55, 0.85, 1.0, 0.86, 0.45, 0.05]); w = rng.random(3) * TAU; a = rng.random(n) * TAU
    q = R * prof(z / H) * (1 + 0.10 * np.sin(2 * a + w[0] + z) + 0.10 * np.sin(z * 3.1 + w[1]) + 0.08 * np.sin(z * 7 + 3 * a + w[2]) + rng.normal(0, 0.06, n)) * rng.uniform(0.35, 1.05, n) ** 0.5; c = np.stack([np.interp(z, pos[:, 2], pos[:, k]) for k in (0, 1)] + [z], 1); out = np.stack([np.cos(a), np.sin(a), 0 * a], 1); T = c + out * q[:, None]
    root = c + UP * (0.35 * q[:, None]); L3 = np.stack([root, (root + T) / 2 + UP * 0.05, T], 1)
    for k in L3[:: max(1, n // 200)]: G.tube("bark_grey", k, [0.008, 0.006, 0.003], 3)
    ax = unit(out * 0.7 - UP * 0.6 + rng.normal(0, 0.2, T.shape)); p, A, nn, age, i = rosettes(rng, T, ax, rng.integers(5, 9, n), (0.25, 1.05), 0.16); m = len(p); f = np.clip(rng.normal(fresh, 0.22, n)[i] + 0.35 * np.clip((z[i] / H - 0.6) * 2, 0, 1) + 0.25 * (q[i] > 0.8 * R * prof(z[i] / H)), 0, 1); col = aged(rng, jitter(rng, blend("#415f2b", "#90a845", f), m, 0.18, 0.10), i, 0.06)
    L = rng.uniform(0.13, 0.21, m); G.foliage(LEAF, p, A, unit(nn + out[i] * 0.8 + UP * 0.5), L, L * rng.uniform(0.20, 0.26, m), rng.choice(CELL["long"], m), col, "lance", rng.uniform(0.1, 0.5, m), rng.uniform(0.2, 0.5, m), rng.uniform(0.9, 2.2, m), rng.random(m) < 0.45); return G


# ------------------------------------------------------------------ palms
SHOTS = None        # set to a list to collect the arguments of every leaf of a palm instead of building it


def frond(G, rng, base, az, elev, L, bend, n=80, foot=0.14, ll=0.75, lw=0.036, ranks=((0.6,), (-0.4,)), fan=(1.25, 0.55), sag=0.7, col="#3d5f2a", rib="#7d9550", thick=0.022, twist=0.0,
          stiff=0.35, rows="strap", prof=(0.55, 0.32, 0.30), dead=0.0, side=0.0, cell="blade", power=1.6):
    """One feather leaf. The rib starts at `elev` above the horizon and bends down by `bend` radians towards the tip; leaflets stand
    in `ranks` (angles out of the plane of the leaf, one tuple for each row) and hang by `sag`."""
    if SHOTS is not None: SHOTS.append({k: v for k, v in locals().items() if k not in ("G", "rng", "base", "az", "elev", "bend", "twist", "side")}); return np.zeros((15, 3))
    m = 15; t = np.linspace(0, 1, m); e = elev - bend * t**power; a = az + side * t**2; d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1); pts = base + np.vstack([np.zeros(3), np.cumsum((d[1:] + d[:-1]) / 2 * L / (m - 1), 0)])
    if not LIGHT: G.tube("stalk", pts, thick * (1 - 0.86 * t) + 0.0015, 5, lin(rib) * rng.uniform(0.85, 1.15))
    S0 = np.stack([-np.sin(a), np.cos(a), 0 * a], 1); U0 = np.cross(d, S0); U0 *= np.sign(U0[:, 2:3] + 1e-6); roll = twist * t; S = S0 * np.cos(roll)[:, None] + U0 * np.sin(roll)[:, None]; U = U0 * np.cos(roll)[:, None] - S0 * np.sin(roll)[:, None]
    if LIGHT:
        c = np.asarray(lin(col) if isinstance(col, str) else col); g = float(np.clip((c / PIC["base"]).mean(), 0.6, 1.0)) if dead < 0.2 else 1.0; G.strip("LEAF_palms", pts, S, U, L / 4, 0.25 + 0.45 * sag, PIC["dry" if dead > 0.2 and "dry" in PIC else "frond"], np.full(3, g))
        if len(ranks) > 3: G.strip("LEAF_palms", pts, unit(U + S * 0.25), unit(S - U * 0.25), L / 4.4, 0.10, PIC["frond"], np.full(3, g * 0.92))
        return pts
    s = foot + (0.995 - foot) * np.linspace(0, 1, n) ** 0.92; f = lambda A: np.stack([np.interp(s, t, A[:, i]) for i in range(3)], 1); P, D, SS, UU = f(pts), unit(f(d)), unit(f(S)), unit(f(U)); q = np.clip((s - foot) / (1 - foot), 0, 1)
    size = np.where(q < prof[1], prof[0] + (1 - prof[0]) * (q / prof[1]) ** 0.8, 1 - (1 - prof[2]) * (np.maximum(q - prof[1], 0) / (1 - prof[1])) ** 1.8); out = []
    for sg in (1, -1):
        k = np.arange(n) % len(ranks); rho = np.array([ranks[i][int(rng.integers(len(ranks[i])))] for i in k]) + rng.normal(0, 0.10, n); al = fan[0] + (fan[1] - fan[0]) * q + rng.normal(0, 0.05, n)
        W = SS * sg * np.cos(rho)[:, None] + UU * np.sin(rho)[:, None]; A = D * np.cos(al)[:, None] + W * np.sin(al)[:, None]; N = UU * np.cos(rho)[:, None] - SS * sg * np.sin(rho)[:, None]; out.append((P + W * 0.004, A, N))
    P, A, N = (np.concatenate(x) for x in zip(*out)); size = np.tile(size, 2) * rng.uniform(0.88, 1.08, 2 * n); go = rng.random(2 * n) > dead; P, A, N, size, q = P[go], A[go], N[go], size[go], np.tile(q, 2)[go]; k = len(P)
    c = jitter(rng, lin(col) if isinstance(col, str) else col, k, 0.14, 0.09); old = rng.random(k) < 0.03 + 0.10 * q**4; c[old] = jitter(rng, lin("#94823e"), int(old.sum()), 0.25, 0.12); G.leaves("leaf_palm", P, A, N, ll * size, lw * (0.65 + 0.35 * size), CELL[cell][0], c, rows, rng.uniform(0.2, 0.5, k) * stiff * 2, 0.35, sag * rng.uniform(0.7, 1.3, k) * (0.6 + 0.5 * size))
    return pts


def ringed(G, mat, rng, top, r, lean=0.0, wave=0.0, seg=18, step=0.35, rings=0.0, pitch=0.16, col=(1, 1, 1), tile=0.8, curve=1.7):
    """Palm trunk from a radius profile (share of height, radius). Returns its top and the direction there."""
    if LIGHT: rings, step = 0, max(0.6, top / 6)
    n = max(6, int(top / step)) if not rings else int(top / pitch) * 3 + 1; h = np.linspace(0, 1, n); a, b = rng.random(2) * TAU; x = lean * top * h**curve; w = wave * np.sin(h * 5 + b) * h
    P = np.stack([x * np.cos(a) - w * np.sin(a), x * np.sin(a) + w * np.cos(a), h * top], 1); R = np.interp(h, [q[0] for q in r], [q[1] for q in r])
    if rings: R = R * (1 + rings * np.where(np.arange(n) % 3 == 0, 1.0, np.where(np.arange(n) % 3 == 1, -0.6, 0.2)))
    ph = rng.random(2) * TAU; G.tube(mat, P, R, seg, col, tile=tile, bump=lambda th, i: 1 + 0.02 * np.cos(2 * th + ph[0]) + 0.03 * np.exp(-h[i] * 14) * np.cos(5 * th + ph[1])); return P[-1], unit(P[-1] - P[-2])


def crown(rng, n, low, high, power=1.0):
    """Azimuth, height angle and age (0 newest) of the leaves of a palm on the golden angle."""
    i = np.arange(n); age = (i + 0.5) / n; return i * 2.39996 + rng.random() * TAU + rng.normal(0, 0.10, n), high + (low - high) * age**power + rng.normal(0, 0.06, n), age


def palm_royal(rng, H=6.2, L=3.3, n=15, r=0.21):
    """Roystonea: pale smooth trunk, green sleeve under the crown, heavy arching leaves with leaflets in several rows."""
    G = Geo(); H *= rng.uniform(0.92, 1.08); top, d = ringed(G, "bark_palm", rng, H, [(0, r * 1.35), (0.05, r * 1.1), (0.35, r * 1.12), (0.7, r), (1, r * 0.78)], 0.015, 0.03, rings=0.012, pitch=0.17)
    sl = 1.45; z = np.linspace(0, 1, 9); G.tube("stalk", top + d * (z * sl)[:, None], np.interp(z, [0, 0.12, 0.5, 1], [r * 0.80, r * 0.95, r * 0.70, r * 0.42]), 16, lin("#6f9344")[None] * np.interp(np.repeat(z, 17), [0, 0.15, 1], [0.75, 1, 1.05])[:, None])
    c0 = top + d * sl; az, el, age = crown(rng, n, -0.35, 1.32, 1.1)
    for i in range(n):
        k = L * rng.uniform(0.86, 1.06) * (0.8 + 0.2 * min(1, age[i] * 4)); yellow = age[i] > 0.78 and rng.random() < 0.45; frond(G, rng, c0 + d * (-0.05 - 0.25 * age[i]) + np.array([np.cos(az[i]), np.sin(az[i]), 0]) * r * 0.30, az[i], el[i], k, rng.uniform(1.15, 1.6) * (1 - 0.3 * age[i]), n=118, foot=0.12, ll=0.86, lw=0.042,
              ranks=((0.75, 0.55), (-0.15,), (0.25,), (-0.6, -0.4)), sag=0.75 + 0.9 * age[i], col=lin("#8f8f3a") * rng.uniform(0.8, 1.1) if yellow else lin("#42602f") * (1.15 - 0.25 * age[i]) * rng.uniform(0.85, 1.15), rib="#a39a4c" if yellow else "#7f9a4c", dead=0.12 if yellow else 0.03 * age[i], thick=0.034, twist=rng.normal(0, 0.45), side=rng.normal(0, 0.15), prof=(0.5, 0.35, 0.35))
    for j in range(int(rng.integers(0, 3)) if not LIGHT else 0):          # dry leaves that have not dropped yet, hanging along the trunk
        a = rng.random() * TAU; frond(G, rng, top + d * 0.10 + np.array([np.cos(a), np.sin(a), 0]) * r, a, -0.95, L * rng.uniform(0.65, 0.9), 0.55, n=80, foot=0.14, ll=0.6, lw=0.034, ranks=((0.5,), (-0.2,)), sag=2.2, col="#8c7248", rib="#93764a", thick=0.030, dead=0.35, prof=(0.5, 0.35, 0.35))
    G.tube("stalk", c0 + np.array([[0, 0, 0], [0.01, 0.02, 0.9], [0.05, 0.03, 1.9]]), [0.045, 0.03, 0.004], 6, lin("#86a554")); return G


def palm_foxtail(rng, H=4.6, L=2.25, n=10, r=0.105, old=0.12):
    """Wodyetia: slim ringed trunk and leaves like bottle brushes."""
    G = Geo(); H *= rng.uniform(0.9, 1.1); top, d = ringed(G, "bark_palm", rng, H, [(0, r * 1.45), (0.06, r * 1.15), (0.4, r * 1.15), (1, r * 0.72)], 0.03, 0.03, 14, rings=0.02, pitch=0.12, tile=0.6)
    sl = 0.85; z = np.linspace(0, 1, 7); G.tube("stalk", top + d * (z * sl)[:, None], np.interp(z, [0, 0.15, 0.6, 1], [r * 0.75, r * 0.98, r * 0.65, r * 0.4]), 12, lin("#8aa860")); c0 = top + d * sl; az, el, age = crown(rng, n, -0.05, 1.25)
    for i in range(n): frond(G, rng, c0 - d * 0.15 * age[i] + np.array([np.cos(az[i]), np.sin(az[i]), 0]) * 0.03, az[i], el[i], L * rng.uniform(0.9, 1.06), rng.uniform(1.6, 2.3) * (1 - 0.2 * age[i]), n=230, foot=0.13, ll=0.50, lw=0.024, ranks=((1.4, 1.1), (0.7,), (0.25,), (-0.2,), (-0.7,), (-1.2, -0.95)), fan=(1.1, 0.65),
              sag=0.35 + 0.4 * age[i], col=(lin("#4d6f38") if age[i] < 1 - old else lin("#97893a")) * (1.1 - 0.2 * age[i]), rib="#8ea856", thick=0.022, stiff=0.5, side=rng.normal(0, 0.2), prof=(0.6, 0.25, 0.5), power=1.4)
    G.tube("stalk", c0 + np.array([[0, 0, 0], [0.01, 0.0, 0.6], [0.04, 0.02, 1.2]]), [0.025, 0.018, 0.003], 5, lin("#9ab55c")); return G


def palm_coconut(rng, H=9.0, L=4.6, n=26, r=0.15):
    """Coconut: leaning ringed trunk, long hanging leaves, nuts, a few dry leaves below."""
    G = Geo(); H *= rng.uniform(0.9, 1.1); top, d = ringed(G, "bark_palm", rng, H, [(0, r * 1.9), (0.04, r * 1.35), (0.15, r * 1.05), (1, r * 0.75)], rng.uniform(0.08, 0.22), 0.12, 14, rings=0.02, pitch=0.11, tile=0.7, col=(0.85, 0.8, 0.75))
    d = unit(d + UP * 0.8); c0 = top + d * 0.25; az, el, age = crown(rng, n, -1.05, 1.35, 1.05)
    for i in range(n):
        old = age[i] > 0.90; c = lin("#8b7a48") if old else lin("#46692a") * (1 - age[i] * 0.3) + lin("#8c9440") * max(0, age[i] - 0.45) * 0.9
        frond(G, rng, c0 + np.array([np.cos(az[i]), np.sin(az[i]), 0]) * 0.10, az[i], el[i], L * rng.uniform(0.88, 1.05) * (0.7 + 0.3 * min(1, age[i] * 4)), rng.uniform(1.2, 1.75) * (1 - 0.35 * age[i]), n=108, foot=0.18, ll=0.92, lw=0.046, ranks=((0.15,), (-0.10,)), fan=(1.2, 0.4), sag=1.0 + 1.3 * age[i], col=c,
              rib="#a0a552" if not old else "#8a7548", thick=0.040, twist=rng.normal(0, 0.9), side=rng.normal(0, 0.25), prof=(0.6, 0.25, 0.3), dead=0.35 if old else 0.02, power=1.5)
    for i in range(rng.integers(5, 10)): a = rng.random() * TAU; nut(G, c0 + np.array([np.cos(a) * 0.24, np.sin(a) * 0.24, -0.30 - 0.18 * rng.random()]), 0.105, lin("#7f8f3a") if rng.random() < 0.7 else lin("#a07a35"))
    G.tube("stalk", c0 + np.array([[0, 0, 0], [0.01, 0.0, 0.9], [0.03, 0.02, 1.7]]), [0.05, 0.03, 0.004], 5, lin("#a9b566")); return G


def nut(G, c, r, col, seg=8, squash=1.2):
    th = np.linspace(0, math.pi, 6); G.tube("stalk", c + np.stack([0 * th, 0 * th, -np.cos(th) * r * squash], 1), np.maximum(np.sin(th) * r, 0.002), seg, col)


def palm_triangle(rng, H=0.9, L=2.7, n=21):
    """Dypsis decaryi: leaf bases in three ranks make a triangular trunk, long blue-green leaves arch out of it."""
    G = Geo(); H *= rng.uniform(0.85, 1.25); G.tube("bark_palm", np.array([[0, 0, 0], [0, 0, H * 0.6], [0, 0, H]]), [0.20, 0.17, 0.12], 12, lin("#a89c88") * 1.6, tile=0.5); a0 = rng.random() * TAU
    for i in range(n):
        age = (i + 0.5) / n; az = a0 + TAU * (i % 3) / 3 + 0.12 * (i // 3) + rng.normal(0, 0.10); out = np.array([np.cos(az), np.sin(az), 0]); z = H * (1.15 - 0.65 * age); e = 1.38 - 0.62 * age + rng.normal(0, 0.05)
        b = np.array([0, 0, z]) + out * (0.05 + 0.10 * age); dd = out * math.cos(e) + UP * math.sin(e)      # broad pale foot of the leaf
        G.tube("stalk", np.array([b - UP * 0.35, b - UP * 0.1 + out * 0.03, b + dd * 0.35]), [0.10, 0.075, 0.035], 7, lin("#b9b39c") * rng.uniform(0.8, 1.1))
        frond(G, rng, b + dd * 0.3, az + rng.normal(0, 0.15), e, L * rng.uniform(0.85, 1.08) * (0.75 + 0.25 * min(1, age * 5)), rng.uniform(1.1, 1.55), n=88, foot=0.16, ll=0.46, lw=0.022, ranks=((0.75,), (0.6,)), fan=(1.0, 0.45), sag=0.35 + 0.45 * age, col=lin("#5d7a4a") * (1.05 - 0.15 * age) if age < 0.93 else lin("#8f7a4d"), rib="#aeb488", thick=0.026,
              stiff=0.4, side=rng.normal(0, 0.12), prof=(0.75, 0.2, 0.35), power=2.0, dead=0.25 if age > 0.93 else 0.02)
    return G


def palm_fan(rng, H=2.4, n=26, R=0.62, r=0.11):
    """Livistona: round pleated leaves on long thorny stalks, split half way."""
    G = Geo(); H *= rng.uniform(0.7, 1.3); top, d = ringed(G, "bark_palm", rng, H, [(0, r * 1.5), (0.08, r * 1.1), (1, r)], 0.03, 0.02, 12, rings=0.03, pitch=0.10, tile=0.6); az, el, age = crown(rng, n, -0.75, 1.35)
    for i in range(n): fan_leaf(G, rng, top - UP * 0.25 * age[i], az[i], el[i], 1.25 * rng.uniform(0.8, 1.1), R * rng.uniform(0.85, 1.1), lin("#3f6a2c") * (1.1 - 0.25 * age[i]) if age[i] < 0.93 else lin("#93804e"), droop=0.4 + 0.8 * age[i])
    return G


def fan_leaf(G, rng, base, az, e, stalk, R, col, droop=0.6, n=44, split=0.55, width=None):
    out = np.array([np.cos(az), np.sin(az), 0]); t = np.linspace(0, 1, 6)[:, None]; a = e - 0.55 * t; d = out * np.cos(a) + UP * np.sin(a); P = base + np.vstack([np.zeros(3), np.cumsum((d[1:] + d[:-1]) / 2 * stalk / 5, 0)]); G.tube("stalk", P, np.linspace(0.014, 0.008, 6), 4, lin("#7d9550"))
    c, ax = P[-1], unit(d[-1] - UP * droop * 0.5); S = unit(np.cross(ax, UP)); N = np.cross(S, ax)
    if LIGHT: G.cards("LEAF_palms", c[None], N[None], ax[None], R * 2.17, R * 2.17, PIC["fan"], np.full(3, min(1.0, float((np.asarray(col) / PIC["base"]).mean()))), 0.12 + 0.12 * droop, 2, soft=0.0); return
    th = np.linspace(-2.65, 2.65, n); A = ax * np.cos(th)[:, None] + S * np.sin(th)[:, None] + N * 0.12; L = R * (1 - 0.22 * (np.abs(th) / 2.65) ** 2) * rng.uniform(0.95, 1.05, n)
    G.leaves("leaf_palm", np.repeat(c[None], n, 0), A, np.repeat(N[None], n, 0), L, width or 2.3 * R * math.sin(2.65 / n) * 1.25, CELL["blade"][0], jitter(rng, col, n, 0.06, 0.03), "fanseg", rng.uniform(0.25, 0.5, n), 0.45, droop * rng.uniform(0.6, 1.3, n))


SHAPE["fanseg"] = ((0, 0.52, 0.78, 1), (0.0, 1.0, 0.62, 0))


def palm_clump(rng, stems=9, H=2.4, L=1.7, col="#5f8a35"):
    """Areca or MacArthur palm: many thin canes in one clump."""
    G = Geo()
    for k in range(stems):
        a = rng.random() * TAU; q = 0.32 * math.sqrt(rng.random()); h = H * rng.uniform(0.25, 1.0); b = np.array([np.cos(a) * q, np.sin(a) * q, 0]); lean = np.array([np.cos(a), np.sin(a), 0]) * rng.uniform(0.05, 0.28); z = np.linspace(0, 1, 8)[:, None]; P = b + lean * h * z**1.6 + UP * h * z
        G.tube("stalk", P, 0.024 * (1 - 0.25 * z[:, 0]), 6, lin("#9aa35c") * rng.uniform(0.8, 1.1)); n = int(rng.integers(5, 9)); az, el, age = crown(rng, n, 0.25, 1.35)
        for i in range(n): frond(G, rng, P[-1], az[i], el[i], L * rng.uniform(0.75, 1.1), rng.uniform(0.9, 1.4), n=38, foot=0.22, ll=0.42, lw=0.030, ranks=((0.45,), (0.3,)), sag=0.35 + 0.4 * age[i], col=lin(col) * rng.uniform(0.85, 1.1), rib="#b3b05a", thick=0.013, side=rng.normal(0, 0.2))
    return G


# ------------------------------------------------------------------ banana and bamboo
def banana(rng, stems=3, H=2.3, L=1.9):
    """Clump of banana plants with wind-torn leaves."""
    G = Geo()
    for k in range(stems):
        a = rng.random() * TAU; q = 0.55 * math.sqrt(k / max(1, stems - 1)); h = H * (1.0 if k == 0 else rng.uniform(0.35, 0.9)); b = np.array([np.cos(a) * q, np.sin(a) * q, 0]); z = np.linspace(0, 1, 6); P = b + np.stack([0.10 * z**2 * np.cos(a), 0.10 * z**2 * np.sin(a), z * h], 1); G.tube("stalk", P, np.interp(z, [0, 1], [0.12, 0.065]) * (0.6 + 0.4 * h / H), 10, lin("#8f9a5a"))
        n = int(rng.integers(6, 10)); az, el, age = crown(rng, n, -0.35, 1.45)
        for i in range(n):
            dry = age[i] > 0.88; frond(G, rng, P[-1], az[i], el[i], L * rng.uniform(0.8, 1.1) * (0.5 + 0.5 * h / H), rng.uniform(1.0, 1.6), n=21, foot=0.2, ll=0.29, lw=0.125, ranks=((0.25,),), fan=(1.45, 1.1), sag=0.25 + 0.5 * age[i], col=lin("#8a6c3c") if dry else lin("#5f8f34") * (1.1 - 0.25 * age[i]), rib="#a5b560" if not dry else "#8a6c3c", thick=0.026, stiff=0.3, side=rng.normal(0, 0.2), prof=(0.6, 0.3, 0.35), dead=0.12)
    return G


def bamboo(rng, culms=26, H=7.0, spread=0.55):
    """Clump of arching canes with drooping sprays of narrow leaves."""
    G = Geo(); T, A = [], []
    for k in range(culms if not LIGHT else 15):
        a = rng.random() * TAU; q = spread * math.sqrt(rng.random()); h = H * rng.uniform(0.55, 1.05); lean = rng.uniform(0.15, 0.55); z = np.linspace(0, 1, 16 if not LIGHT else 6); x = q + lean * h * 0.55 * z**2.4; P = np.stack([x * np.cos(a), x * np.sin(a), h * (z - 0.16 * lean * z**4)], 1); R = 0.028 * (1 - 0.82 * z) * rng.uniform(0.7, 1.1); G.tube("stalk", P, R * (1 + 0.10 * (np.arange(len(z)) % 2)), 7, lin("#8a9a45") * rng.uniform(0.75, 1.15))
        m = int(38 * h / H); s = rng.uniform(0.28, 1.0, m); c = np.stack([np.interp(s, z, P[:, i]) for i in range(3)], 1); b = rng.random(m) * TAU; o = np.stack([np.cos(b), np.sin(b), rng.uniform(-0.1, 0.6, m)], 1); e = c + o * rng.uniform(0.25, 0.85, (m, 1)) * (1.15 - s[:, None] * 0.6) - UP * 0.12
        for u, v in zip(c, e) if not LIGHT else (): G.tube("stalk", np.array([u, (u + v) / 2 + UP * 0.05, v]), [0.005, 0.004, 0.002], 3, lin("#8a9a45"))
        T += [c + (e - c) * t for t in (0.55, 0.8, 1.0)]; A += [o] * 3
    T, A = np.concatenate(T), np.concatenate(A); c = rng.integers(5, 10, len(T)); p, a, nn, age, i = rosettes(rng, T, unit(A - UP * 0.5), c, (0.2, 1.2), 0.10); m = len(p); L = rng.uniform(0.12, 0.21, m); G.leaves("leaf_matt", p, a, unit(nn + UP), L, L * 0.14, CELL["grass"][0], jitter(rng, blend("#58812e", "#9fb04a", rng.random(m) ** 2), m, 0.14, 0.06), "rhomb", 0.4, 0.2, rng.uniform(0.4, 1.4, m)); return G


# ------------------------------------------------------------------ shrubs and hedges
def shell(rng, kind, size, n):
    """Random points and normals on a clipped shape: 'ball' (half axes), 'hedge' (width, height, a metre long)."""
    if kind == "ball":
        D = unit(rng.normal(0, 1, (int(n * 1.7), 3))); a = np.array(size, float); D = D[rng.random(len(D)) < np.linalg.norm(D * a.prod() / a / a, axis=1) / (a.prod() / a.min() ** 2) ** 1.0 * 1.3]; P = D * a; N = unit(D / a); P[:, 2] += a[2] * 0.86; k = P[:, 2] > 0.02; return P[k][:n], N[k][:n]
    w, h, q = size[0] / 2, size[1], 0.10; side = 2 * h; total = side + 2 * w + 0.0; u = rng.random(n) * total; x = rng.uniform(-0.5, 0.5, n); P, N = np.empty((n, 3)), np.empty((n, 3)); top = u > side; s = np.where(rng.random(n) < 0.5, -1.0, 1.0)
    P[~top] = np.stack([x, s * w, u / 2], 1)[~top]; N[~top] = np.stack([0 * x, s, 0 * x], 1)[~top]; P[top] = np.stack([x, (u - side) - w, 0 * x + h], 1)[top]; N[top] = UP
    d = np.minimum(w - np.abs(P[:, 1]) + 1e-4, q), np.minimum(h - P[:, 2] + 1e-4, q); edge = (d[0] < q) & (d[1] < q)       # rounded shoulders
    N[edge] = unit(np.stack([0 * x, np.sign(P[:, 1]) * (1 - d[0] / q), 1 - d[1] / q], 1)[edge] + 1e-3); P[edge] -= N[edge] * 0.03; return P, N


def clipped(rng, kind="ball", size=(0.5, 0.5, 0.46), n=17000, leaf=(0.024, 0.036), lw=0.5, cell="gloss", col=("#46682f", "#8aa544"), fresh=0.18, tips=None, fuzz=0.022, bumps=0.035, shoots=40, mat="leaf_matt", core="#2a2618", stems=0, thin=0.30, holes=0.0, shape="kite", lift=0.0, up=0.5):
    """Trimmed shrub: a dense skin of small leaves over a dark twiggy core. `tips` colours the sunny side, `stems` stands it on legs `lift` high."""
    G = Geo(); P, N = shell(rng, kind, size, n); w = rng.normal(0, 1, (4, 3)) * (2.2 / max(size[0], 0.4)); ph = rng.random(4) * TAU
    if kind == "hedge": w[:, 0] = np.round(w[:, 0] / TAU) * TAU          # neighbouring metres fit together
    wave = np.sin(P @ w.T + ph).sum(1) / 2; go = rng.random(len(P)) < 1 - thin * np.clip(wave - 0.4, 0, 1) - 0.45 * np.clip(0.12 - P[:, 2] / size[-1] * 0.5, 0, 1) * 4 * (lift == 0); P, N, wave = P[go], N[go], wave[go]
    # holes where shears or drought went too deep: the skin is gone, brown twigs and dry leaves show
    v = rng.normal(0, 1, (3, 3)) * (3.4 / max(size[0], 0.4)); q = rng.random(3) * TAU
    if kind == "hedge": v[:, 0] = np.round(v[:, 0] / TAU) * TAU
    gap = np.clip((np.sin(P @ v.T + q).sum(1) / 1.7 - 1.25 + holes) * 2.2, 0, 1) * (holes > 0) + 0.5 * np.clip(0.16 - (P[:, 2] / size[-1]), 0, 1) * 6 * (lift == 0) * rng.random(len(P)); go = rng.random(len(P)) > 0.80 * gap; root = P[rng.choice(len(P), min(len(P), 170 + int(900 * gap.mean())), p=(gap + 0.04) / (gap + 0.04).sum())]
    P, N, wave, gap = P[go], N[go], wave[go], gap[go]; m = len(P); deep = rng.random(m) ** 1.6 * 0.09; P = P + N * (wave * bumps + rng.normal(0, fuzz, m) - deep)[:, None]
    A = unit(N * 0.55 + rng.normal(0, 0.62, (m, 3)) + UP * 0.25); U = unit(N + UP * up + rng.normal(0, 0.35, (m, 3))); f = np.clip(rng.normal(fresh, 0.22, m) + 0.25 * (N[:, 2] - 0.3) - deep * 4, 0, 1); C = blend(*col, f)
    if tips: t = np.clip((N[:, 2] * 0.7 + 0.25 + wave * 0.35 + rng.normal(0, 0.3, m)) * (1 - deep * 9), 0, 1)[:, None] * tips[1]; C = C * (1 - t) + lin(tips[0]) * t
    L = rng.uniform(*leaf, m); C = jitter(rng, C, m, 0.19, 0.10); q = rng.random(m) < 0.015 + 0.45 * gap; C[q] = jitter(rng, lin("#80663a"), int(q.sum()), 0.25, 0.12); q = rng.random(m) < 0.05; C[q] = C[q] * 0.4 + jitter(rng, lin("#8c8636"), int(q.sum()), 0.2, 0.1) * 0.6; G.leaves(mat, P + UP * lift, A, U, L, L * lw * rng.uniform(0.85, 1.15, m), rng.choice(CELL[cell], m), C, shape, 0.4, 0.25, 0.1)
    if not LIGHT:
        mid = np.column_stack([root[:, 0] if kind == "hedge" else 0 * root[:, 0], 0 * root[:, 0], np.full(len(root), size[-1] * (0.45 if kind == "hedge" else 0.8))]); foot = mid + (root - mid) * rng.uniform(0.55, 0.75, (len(root), 1)); end = mid + (root - mid) * rng.uniform(0.92, 1.0, (len(root), 1)) + rng.normal(0, 0.025, root.shape)
        for a, b in zip(foot, end): G.tube("stalk", np.array([a, (a + b) / 2 + rng.normal(0, 0.008, 3), b]) + UP * lift, [0.0032, 0.0024, 0.0012], 3, lin("#6b5a42") * rng.uniform(0.7, 1.3))
    if shoots:
        j = rng.choice(np.nonzero(N[:, 2] > -0.1)[0], shoots); b, d = P[j] + UP * lift, unit(N[j] * 0.8 + UP * 0.7 + rng.normal(0, 0.25, (shoots, 3))); H = 0.035 + 0.17 * rng.random(shoots) ** 1.8
        for p, q, h in zip(b, d, H): G.tube("stalk", np.array([p, p + q * h]), [0.002, 0.001], 3, lin("#6a7a35"))
        p, a, nn, age, i = rosettes(rng, b + d * H[:, None], d, np.full(shoots, 7), (0.4, 1.4), 0.09); L = rng.uniform(*leaf, len(p)) * 1.1; G.leaves(mat, p, a, nn, L, L * lw, rng.choice(CELL[cell], len(p)), jitter(rng, blend(col[0], col[1], np.full(len(p), 0.75)) if not tips else lin(tips[0]), len(p), 0.15, 0.06), shape, 0.4, 0.25, 0.1)
    th = np.linspace(-1.35, 1.45, 9)
    if kind == "ball": G.tube("core", np.stack([0 * th, 0 * th, lift + size[2] * (0.86 + 0.75 * np.sin(th))], 1), np.cos(th) * size[0] * 0.76, 16, lin(core), cap=True)
    else:
        w_, h_ = size[0] / 2 * 0.62, size[1] * 0.78; Y, Z = np.array([-w_, -w_, -w_ * 0.8, w_ * 0.8, w_, w_]), np.array([0.0, h_ * 0.9, h_, h_, h_ * 0.9, 0.0]); V = np.array([(x, y, z + lift) for x in (-0.5, 0.5) for y, z in zip(Y, Z)]); F = [t for i in range(5) for t in ((i, i + 6, i + 7), (i, i + 7, i + 1))]; G.add("core", V, F, np.zeros((12, 2)), lin(core))
    for s in range(stems):
        a = rng.random() * TAU; q = size[0] * 0.45 * math.sqrt(rng.random()); z = np.linspace(0, 1, 6); G.tube("bark_grey", np.stack([np.cos(a) * q * (0.25 + 0.75 * z) + 0.05 * np.sin(z * 7 + a), np.sin(a) * q * (0.25 + 0.75 * z) + 0.05 * np.cos(z * 6 + a), z * (lift + 0.25)], 1), np.linspace(0.028, 0.016, 6), 6, tile=0.4)
    return G


def bush(rng, H=1.1, R=0.6, stems=16, leaf=(0.07, 0.11), lw=0.42, cell="gloss", col=("#3c6424", "#86a83a"), fresh=0.2, per=(7, 12), nodes=4, shape="rhomb", mat=LEAF, spread=(0.4, 1.5), sag=0.3, curl=0.6, flowers=None, wild=0.25, bark="stalk", woodcol="#6d6a45", stalk=0.10, dead=0.01, bare=0.25):
    """Loose shrub: stems fan out of the ground, forked, with leaves along their upper part. `flowers` = colour, size, share, heads."""
    G = Geo(); T, D = [], []
    for k in range(stems):
        a = k * 2.39996 + rng.normal(0, 0.3); q = math.sqrt((k + 0.5) / stems); h = H * (1.08 - 0.45 * q**2) * rng.uniform(1 - wild, 1.08); b = np.array([np.cos(a), np.sin(a), 0]); z = np.linspace(0, 1, 6)[:, None]; P = b * (0.12 * R * q) + b * R * q * 0.85 * z**1.25 + UP * h * z * (1 - 0.10 * q * z) + rng.normal(0, 0.012, (6, 3)) * z
        G.tube(bark, P, np.linspace(0.011, 0.004, 6) * (0.6 + 0.5 * H) * min(1, H / 0.6), 4, lin(woodcol)); t = np.linspace(bare, 1, nodes); c = np.stack([np.interp(t, z[:, 0], P[:, i]) for i in range(3)], 1); d = unit(P[-1] - P[-2]); T.append(c); D.append(np.repeat(d[None], nodes, 0) * 0.7 + UP * 0.3)
        for v in range(int(rng.integers(1, 4))):      # side shoots
            s = rng.uniform(0.35, 0.85); o = np.array([np.interp(s, z[:, 0], P[:, i]) for i in range(3)]); w = unit(rng.normal(0, 1, 3) * [1, 1, 0.3] + b * 0.6 + UP * 0.7); e = o + w * rng.uniform(0.14, 0.34) * H; G.tube(bark, np.array([o, (o + e) / 2 + UP * 0.01, e]), np.array([0.005, 0.004, 0.002]) * min(1, H / 0.6), 3, lin(woodcol)); T.append(np.array([(o + e * 2) / 3, e])); D.append(np.array([w, w]))
    T, D = np.concatenate(T), np.concatenate(D); p, a, nn, age, i = rosettes(rng, T, unit(D + rng.normal(0, 0.2, D.shape)), rng.integers(*per, len(T)), spread, stalk); m = len(p); f = np.clip(rng.normal(fresh, 0.25, len(T))[i] + 0.25 * (T[i, 2] / H - 0.6), 0, 1); C = aged(rng, jitter(rng, blend(*col, f), m, 0.19, 0.10), i, 0.05 + dead); L = rng.uniform(*leaf, m); G.leaves(mat, p, a, nn, L, L * lw * rng.uniform(0.85, 1.15, m), rng.choice(CELL[cell], m), C, shape, rng.uniform(0.5, 1.3, m) * curl, 0.3, sag * (0.5 + age))
    if flowers: heads(G, rng, T[(T[:, 2] > H * 0.45) & (rng.random(len(T)) < flowers[2])], *flowers)
    return G


def heads(G, rng, at, col, size, share, petals):
    """Round flower heads made of small petals."""
    if not len(at): return
    p, a, nn, age, i = rosettes(rng, at + UP * 0.03, np.repeat(UP[None], len(at), 0) + rng.normal(0, 0.25, at.shape), np.full(len(at), petals), (0.1, 1.5), 0.0); m = len(p); G.leaves("leaf_matt", p + a * size * 0.55, unit(a * 0.3 + rng.normal(0, 1, a.shape)), a, size * 0.55, size * 0.42, CELL["petal"][0], jitter(rng, lin(col), m, 0.16, 0.08), "kite", 0, 0.2, 0)


def croton(rng, H=0.75, R=0.42, stems=9, palette=("#ffffff",), cells=(0, 1, 3), leaf=(0.13, 0.20), lw=0.34):
    """Croton: whorls of stiff leaves patterned in green, yellow and red; the old ones below are the reddest."""
    G = Geo(); T, D = [], []
    for k in range(stems):
        a = k * 2.39996 + rng.normal(0, 0.3); q = math.sqrt((k + 0.5) / stems); h = H * rng.uniform(0.62, 1.0) * (1.05 - 0.3 * q); b = np.array([np.cos(a), np.sin(a), 0]) * R * q; z = np.linspace(0, 1, 5)[:, None]; P = b * (0.25 + 0.6 * z) + UP * h * z; G.tube("bark_grey", P, np.linspace(0.010, 0.006, 5), 5, tile=0.3)
        for t in np.linspace(0.38, 1, max(2, int(h / 0.11))): T.append(np.array([np.interp(t, z[:, 0], P[:, i]) for i in range(3)])); D.append(unit(b * 0.5 + UP * 1.0))
    T, D = np.array(T), np.array(D); p, a, nn, age, i = rosettes(rng, T, D, rng.integers(7, 12, len(T)), (0.45, 1.6), 0.10); m = len(p); L = rng.uniform(*leaf, m); low = np.clip(1.1 - T[i, 2] / H + rng.normal(0, 0.15, m), 0, 1); a = unit(a + UP * 0.35); c = np.array(CELL["croton"])[rng.choice(cells, m)]
    c = np.where((low > 0.80) & (rng.random(m) < 0.22), CELL["croton"][4], c); C = jitter(rng, np.ones(3) * 0.62, m, 0.14, 0.08) * (1 - 0.25 * low[:, None]); G.leaves(LEAF, p, a, nn, L, L * lw * rng.uniform(0.85, 1.15, m), c, C, "ovate", rng.uniform(0.3, 1.0, m), rng.uniform(0.1, 0.4, m), 0.25 + 0.4 * age); return G


def swordplant(rng, heads_=5, H=1.3, leaf=(0.42, 0.62), lw=0.055, n=60, col=("#3f6a35", "#8aa85a"), stiff=0.35):
    """Dracaena and yucca: bare forked stems with dense globes of sword leaves."""
    G = Geo()
    for k in range(heads_):
        a = k * 2.4 + rng.random(); q = 0.0 if heads_ == 1 else 0.32 * math.sqrt(k / heads_); h = H * rng.uniform(0.45, 1.0) if k else H; b = np.array([np.cos(a), np.sin(a), 0]) * q; z = np.linspace(0, 1, 6)[:, None]; P = b * (0.3 + 1.0 * z) + UP * h * z + rng.normal(0, 0.01, (6, 3)); G.tube("bark_grey", P, np.linspace(0.038, 0.028, 6), 8, tile=0.4)
        i = np.arange(n); age = (i + 0.5) / n; e = 1.45 - 1.9 * age; az = i * 2.39996; A = np.stack([np.cos(az) * np.cos(e), np.sin(az) * np.cos(e), np.sin(e)], 1); N = np.stack([-np.cos(az) * np.sin(e), -np.sin(az) * np.sin(e), np.cos(e)], 1); L = rng.uniform(*leaf, n) * (0.7 + 0.3 * np.sin(age * 3.1))
        C = jitter(rng, blend(*col, rng.random(n) ** 2), n, 0.12, 0.05); C[age > 0.93] = lin("#8f7a4d"); G.leaves("leaf_palm", P[-1] - UP * 0.18 * age[:, None] + A * 0.02, A, N, L, L * lw * 2, CELL["blade"][0], C, "strap", stiff, 0.5, 0.15 + 0.5 * age)
    return G


def agave(rng, n=26, L=0.62, col=("#5c7a48", "#c9cc8a")):
    G = Geo(); i = np.arange(n); age = (i + 0.5) / n; e = 1.4 - 1.25 * age; az = i * 2.39996; A = np.stack([np.cos(az) * np.cos(e), np.sin(az) * np.cos(e), np.sin(e)], 1); N = np.stack([-np.cos(az) * np.sin(e), -np.sin(az) * np.sin(e), np.cos(e)], 1); S = L * rng.uniform(0.85, 1.1, n)
    G.leaves("leaf_palm", A * 0.03 + UP * 0.05, A, N, S, 0.085, CELL["blade"][0], jitter(rng, blend(*col, 0.2 + 0.5 * rng.random(n)), n, 0.08, 0.04), "strap", 0.35, 0.55, 0.12); return G


def patch(rng, H=0.30, W=1.0, D=0.6, n=230, leaf=(0.05, 0.085), lw=0.30, cell="small", col=("#4d2447", "#8a4a78"), per=(5, 9), shape="rhomb", flowers=None, mat="leaf_matt", spread=(0.4, 1.5), fresh=0.25):
    """A metre of low ground cover for beds and borders."""
    G = Geo(); q = rng.uniform(-0.5, 0.5, (n, 2)) * [W * 1.06, D]; h = H * (1 - 0.55 * np.clip(np.abs(q[:, 1]) / (D / 2) * 1.05, 0, 1) ** 3) * rng.uniform(0.6, 1.1, n); lean = rng.normal(0, 0.22, (n, 2)) + np.stack([0 * h, q[:, 1] / D * 0.8], 1); foot = np.column_stack([q, 0 * h]); top = foot + np.column_stack([lean * h[:, None], h])
    for a, b in zip(foot, top): G.tube("stalk", np.array([a, (a + b) / 2 + rng.normal(0, 0.01, 3), b]), [0.003, 0.0025, 0.0015], 3, lin(col[0]) * 0.8 + 0.02)
    P = np.concatenate([top, foot + (top - foot) * 0.68, foot + (top - foot) * 0.38]); ax = unit(np.concatenate([top - foot] * 3) + 1e-6); p, a, nn, age, i = rosettes(rng, P, ax, rng.integers(*per, len(P)), spread, 0.03); m = len(p); L = rng.uniform(*leaf, m)
    G.leaves(mat, p, a, nn, L, L * lw * rng.uniform(0.85, 1.15, m), rng.choice(CELL[cell], m), aged(rng, jitter(rng, blend(*col, np.clip(rng.normal(fresh, 0.25, len(P))[i], 0, 1)), m, 0.19, 0.10), i, 0.05), shape, 0.6, 0.3, 0.3)
    if flowers: heads(G, rng, top[rng.random(n) < flowers[2]], *flowers)
    return G


def weeds(rng, R=1.0, H=0.65, n=330, col=("#4f6f2c", "#9aae4c"), broad=0.45):
    """Tangle of weeds: broad leaves, creepers and long grass in one round mound with a ragged rim."""
    G = Geo(); a, q = rng.random(n) * TAU, np.sqrt(rng.random(n)); w = rng.random(3) * TAU; rim = R * (1 + 0.22 * np.sin(2 * a + w[0]) + 0.16 * np.sin(3 * a + w[1]) + 0.10 * np.sin(7 * a + w[2])); foot = np.stack([np.cos(a) * q * rim, np.sin(a) * q * rim, 0 * a], 1); h = H * (1.05 - 0.75 * q**2) * rng.uniform(0.35, 1.15, n); lean = rng.normal(0, 0.28, (n, 2)); top = foot + np.column_stack([lean * h[:, None], h])
    b = rng.random(n) < broad
    for u, v in zip(foot[b], top[b]): G.tube("stalk", np.array([u, (u + v) / 2 + rng.normal(0, 0.02, 3), v]), [0.004, 0.003, 0.0015], 3, lin("#6d7a40"))
    P = np.concatenate([foot[b] + (top[b] - foot[b]) * t for t in (0.35, 0.65, 1.0)]); p, A, nn, age, i = rosettes(rng, P, unit(np.concatenate([top[b] - foot[b]] * 3)), rng.integers(3, 7, len(P)), (0.5, 1.5), 0.05); m = len(p); L = rng.uniform(0.05, 0.13, m); G.leaves("leaf_matt", p, A, nn, L, L * rng.uniform(0.4, 0.7, m), rng.choice(CELL["broad"] + CELL["gloss"], m), aged(rng, jitter(rng, blend(*col, rng.random(m) ** 1.6), m, 0.20, 0.12), i, 0.10), "rhomb", 0.6, 0.3, 0.4)
    f = np.repeat(foot[~b], 5, 0) + rng.normal(0, 0.03, (5 * int((~b).sum()), 3)) * [1, 1, 0]; k = len(f); d = unit(np.column_stack([rng.normal(0, 0.42, (k, 2)), np.ones(k)])); L = rng.uniform(0.35, 1.0, k) * H * 1.2; c = jitter(rng, blend("#667d3c", "#bcb070", rng.random(k) ** 1.5), k, 0.16, 0.08); G.leaves("leaf_matt", f, d, unit(np.column_stack([rng.normal(0, 1, (k, 2)), 0.3 * np.ones(k)])), L, 0.012, CELL["grass"][0], c, "lance", rng.uniform(0.5, 1.8, k), 0.3, rng.uniform(0.2, 1.2, k)); return G


def bougainvillea(rng, H=2.2, R=1.4, canes=26, col="#b82a78"):
    """Arching canes covered in paper-thin coloured bracts."""
    G = Geo(); T, D = [], []
    for k in range(canes):
        a = rng.random() * TAU; h = H * rng.uniform(0.6, 1.05); r = R * rng.uniform(0.3, 1.1); z = np.linspace(0, 1, 9); q = rng.uniform(0.0, 0.28) * R; P = np.stack([np.cos(a) * (q + r * z**1.3), np.sin(a) * (q + r * z**1.3), h * np.sin(z * 2.2) / math.sin(1.57)], 1) + rng.normal(0, 0.02, (9, 3)) * z[:, None]; G.tube("bark_grey", P, np.linspace(0.014, 0.004, 9), 4, tile=0.3)
        m = 78; t = rng.uniform(0.02, 1, m) ** 0.9; c = np.stack([np.interp(t, z, P[:, i]) for i in range(3)], 1); o = unit(rng.normal(0, 1, (m, 3)) + UP * 0.4); T.append(c + o * rng.uniform(0.03, 0.34, (m, 1))); D.append(o)
    T, D = np.concatenate(T), np.concatenate(D); p, a, nn, age, i = rosettes(rng, T, D, rng.integers(6, 11, len(T)), (0.5, 1.6), 0.06); m = len(p); end = np.clip(np.hypot(T[:, 0], T[:, 1]) / R * 0.7 + T[:, 2] / H * 0.5 - 0.25 + rng.normal(0, 0.22, len(T)), 0, 1); fl = (end[i] ** 1.4 > rng.random(m) * 0.8); C = aged(rng, jitter(rng, blend("#4a6a34", "#8fa548", rng.random(m) ** 2), m, 0.18, 0.10), i, 0.07); pale = rng.random(len(T))[i][:, None] ** 2; C[fl] = (jitter(rng, lin(col), m, 0.16, 0.05) * (1 - 0.45 * pale) + lin("#e59ac0") * 0.45 * pale)[fl]; L = rng.uniform(0.035, 0.055, m)
    G.leaves("leaf_matt", p, a, nn, L, L * 0.72, np.where(fl, CELL["petal"][0], rng.choice(CELL["gloss"], m)), C, "rhomb", 0.4, 0.3, 0.2); return G


# ------------------------------------------------------------------ grass and what lies in it
def turf(rng, W=0.5, n=620, h=(0.030, 0.085), w=0.0065, col=("#687d35", "#a0aa56"), dry=0.08, lean=0.55, shape="rhomb", weeds_=5):
    """A mat of carabao grass: short blades in tufts, some straw, a few flat weeds. Edges are ragged so that mats run into each other."""
    G = Geo(); k = max(6, n // 14); c = rng.uniform(-0.5, 0.5, (k, 2)) * W * 1.04; P = c[rng.integers(0, k, n)] + rng.normal(0, W * 0.075, (n, 2)); s = rng.normal(0, 1, (3, 2)) * 6 / W; bare = np.sin(P @ s.T + rng.random(3) * 6).sum(1); go = rng.random(n) < 0.96 - 0.25 * np.clip(bare - 0.6, 0, 1); P = P[go]; bare = bare[go]; m = len(P)
    d = unit(np.column_stack([rng.normal(0, lean, (m, 2)), np.ones(m)])); L = rng.uniform(*h, m) * (1 + 0.18 * bare); C = jitter(rng, blend(*col, np.clip(rng.normal(0.25, 0.25, m) + 0.1 * bare, 0, 1)), m, 0.15, 0.07); q = rng.random(m) < dry; C[q] = jitter(rng, lin("#b39f68"), int(q.sum()), 0.2, 0.08); d[q] = unit(d[q] * [1.6, 1.6, 0.35])
    G.leaves("leaf_matt", np.column_stack([P, np.full(m, -0.004)]), d, unit(np.column_stack([rng.normal(0, 1, (m, 2)), np.full(m, 0.4)])), L, w * rng.uniform(0.7, 1.25, m), CELL["grass"][0], C, shape, rng.uniform(0.4, 1.6, m), 0.35, rng.uniform(0.1, 0.9, m))
    if weeds_: f = np.column_stack([rng.uniform(-0.5, 0.5, (weeds_, 2)) * W, np.full(weeds_, 0.008)]); p, a, nn, age, i = rosettes(rng, f, np.repeat(UP[None], weeds_, 0), rng.integers(4, 9, weeds_), (1.05, 1.45), 0.0); L = rng.uniform(0.012, 0.035, len(p)); G.leaves("leaf_matt", p, a, nn, L, L * 0.6, rng.choice(CELL["gloss"], len(p)), jitter(rng, lin("#557a2c"), len(p), 0.15, 0.06), "kite", 0, 0.2, 0.0)
    return G


def tallgrass(rng, H=0.75, R=0.20, n=120, col=("#6b8238", "#b5b266"), dry=0.10, heads_=3):
    """Clump of uncut grass with a few seed heads."""
    G = Geo(); P = np.column_stack([rng.normal(0, R * 0.5, (n, 2)), np.zeros(n)]); o = unit(P + 1e-6); d = unit(o * rng.uniform(0.05, 0.7, (n, 1)) + UP + rng.normal(0, 0.12, (n, 3))); L = H * rng.uniform(0.45, 1.25, n); C = jitter(rng, blend(*col, rng.random(n) ** 1.8), n, 0.15, 0.07); q = rng.random(n) < dry; C[q] = jitter(rng, lin("#b8a26a"), int(q.sum()), 0.2, 0.08)
    G.leaves("leaf_matt", P, d, unit(np.cross(d, np.column_stack([-o[:, 1], o[:, 0], 0 * o[:, 0]])) * -1 + 1e-6), L, 0.010 * (0.7 + 0.5 * H), CELL["grass"][0], C, "lance", rng.uniform(0.5, 1.9, n), 0.35, rng.uniform(0.3, 1.4, n))
    for k in range(heads_):
        a = rng.random() * TAU; t = np.linspace(0, 1, 5)[:, None]; l = H * rng.uniform(1.1, 1.5); S = np.array([np.cos(a), np.sin(a), 0]) * 0.28 * l * t**2 + UP * l * t; G.tube("stalk", S, np.linspace(0.0022, 0.001, 5), 3, lin("#a8a060")); m = 26; u = rng.uniform(0.72, 1.0, m); p = np.stack([np.interp(u, t[:, 0], S[:, i]) for i in range(3)], 1); G.leaves("leaf_matt", p, unit(rng.normal(0, 0.6, (m, 3)) + UP), rng.normal(0, 1, (m, 3)), 0.035, 0.006, CELL["grass"][0], jitter(rng, lin("#c3b27a"), m, 0.12, 0.06), "kite", 0, 0.2, 0.0)
    return G


def jointweed(rng, n=14, broad=0.35, H=0.055):
    """What grows in a crack: a few short blades and small flat leaves in a line along x, with a crumb of soil."""
    G = Geo(); x = rng.normal(0, 0.02, n); f = np.column_stack([x, rng.normal(0, 0.006, n), np.full(n, 0.001)]); b = rng.random(n) < broad; k = int((~b).sum()); d = unit(np.column_stack([rng.normal(0, 0.6, (k, 2)), np.ones(k)]))
    G.leaves("leaf_matt", f[~b], d, unit(np.column_stack([rng.normal(0, 1, (k, 2)), 0.4 * np.ones(k)])), H * rng.uniform(0.5, 1.6, k), 0.004, CELL["grass"][0], jitter(rng, blend("#61793a", "#b0a765", rng.random(k) ** 1.5), k, 0.16, 0.08), "rhomb", rng.uniform(0.5, 1.6, k), 0.3, 0.6)
    if b.any(): p, a, nn, age, i = rosettes(rng, f[b], np.repeat(UP[None], int(b.sum()), 0), rng.integers(4, 9, int(b.sum())), (0.9, 1.45), 0.0); L = rng.uniform(0.010, 0.030, len(p)); G.leaves("leaf_matt", p, a, nn, L, L * 0.62, rng.choice(CELL["gloss"], len(p)), jitter(rng, lin("#58772f"), len(p), 0.18, 0.10), "kite", 0, 0.2, 0.0)
    return G


def fallen(rng, n=9, R=0.45, L=(0.07, 0.17), twigs_=2):
    """Dry leaves and twigs lying about."""
    G = Geo(); a, q = rng.random(n) * TAU, np.sqrt(rng.random(n)) * R; P = np.column_stack([np.cos(a) * q, np.sin(a) * q, rng.uniform(0.006, 0.018, n)]); b = rng.random(n) * TAU; d = np.column_stack([np.cos(b), np.sin(b), rng.normal(0.0, 0.05, n)]); l = rng.uniform(*L, n); pal = np.array([lin(c) for c in ("#6f5a42", "#8b734c", "#5a4a38", "#9c875a", "#7a5a42", "#8f864f")])
    G.leaves("leaf_matt", P, d, unit(np.column_stack([rng.normal(0, 0.16, (n, 2)), np.ones(n)])), l, l * rng.uniform(0.26, 0.5, n), rng.choice(CELL["long"] + CELL["broad"], n), np.hstack([jitter(rng, pal[rng.integers(0, 6, n)], n, 0.18, 0.06), np.full((n, 1), 0.12)]), "lance", rng.uniform(-0.35, 0.45, n), rng.uniform(0.15, 0.6, n), 0.0)
    for k in range(twigs_): p = np.append(rng.normal(0, R * 0.6, 2), 0.008); t = unit(np.append(rng.normal(0, 1, 2), 0.02)); u = p + t * rng.uniform(0.10, 0.35); G.tube("bark_grey", np.array([p, (p + u) / 2 + [0.01, -0.01, 0.01], u]), [0.004, 0.003, 0.002], 4, tile=0.2)
    return G


def rubbish(rng, k=0):
    """What people drop: sweet wrappers, a flattened cup, a scrap of paper, a bottle cap."""
    G = Geo(); c = [("#c23a2e", 0.05, 0.035), ("#e8e6df", 0.11, 0.08), ("#2f6fb5", 0.06, 0.03), ("#d9b13a", 0.045, 0.03)][k % 4]; g = 5; x, y = np.meshgrid(np.linspace(-0.5, 0.5, g), np.linspace(-0.5, 0.5, g), indexing="ij"); z = 0.006 + np.abs(rng.normal(0, 0.10, (g, g))) * c[2]; V = np.stack([x.ravel() * c[1] * 2, y.ravel() * c[2] * 2, z.ravel()], 1); V[:, :2] += rng.normal(0, 0.05, (g * g, 2)) * c[2]
    F = [t for i in range(g - 1) for j in range(g - 1) for t in ((i * g + j, (i + 1) * g + j, (i + 1) * g + j + 1), (i * g + j, (i + 1) * g + j + 1, i * g + j + 1))]; G.add("stalk", V, F, V[:, :2], lin(c[0])); return G


# ------------------------------------------------------------------ light versions
def light_crown(rng, wood_, at, r0, flat, H, cells, card, most, mat="LEAF_trees", shade=0.42):
    """Picture cards over the same bunches that carry the boughs of the detailed tree. cells = (side, top, skirt) pictures."""
    G = wood_; at = at[at[:, 0] != 9]; C, s = at[:, 1:4], at[:, 6] * r0; fresh = at[:, 0] == 11; near = cKDTree(C).query(C, 3)[0][:, 2]; k = near < 1.35 * s + 0.6 * s.mean(); C, s, fresh = C[k], s[k], fresh[k]       # a bunch off by itself would seem to float once its twigs are gone
    fl = np.array([1, 1, flat]); mid = np.array([C[:, 0].mean(), C[:, 1].mean(), C[:, 2].min() * 0.6 + C[:, 2].mean() * 0.4]); P, N, K = hull(rng, C, s * 0.92, fl, 9.0 / card**2 * 1.6, 0.10, 0.45, 0.30)
    lo, hi = 0.2 * card, 1.2 * card
    for _ in range(12):          # as many cards as the budget allows, evenly spread
        g = (lo + hi) / 2; Q = np.random.default_rng(5).permutation(len(P)); T = cKDTree(P); dead = np.zeros(len(P), bool); pick = []
        for i in Q:
            if not dead[i]: pick.append(i); dead[T.query_ball_point(P[i], g)] = True
        lo, hi = (g, hi) if len(pick) > most else (lo, g)
        if most * 0.93 < len(pick) <= most: break
    k = np.array(pick)[:most]; P, N, K = P[k], N[k], K[k]; n = len(k); F = unit(N + rng.normal(0, 0.42, (n, 3)) + UP * 0.10); up = np.where((F[:, 2] > 0.75)[:, None], unit(rng.normal(0, 1, (n, 3)) * [1, 1, 0.01]), unit(UP + rng.normal(0, 0.24, (n, 3)))); which = np.where(F[:, 2] > 0.62, 1, np.where(F[:, 2] < -0.15, 2, 0))
    deep = np.zeros(n)
    for c, r in zip(C, s): deep = np.maximum(deep, 1 - np.linalg.norm((P - c) / fl, axis=1) / r)
    low = np.clip((P[:, 2] - C[:, 2].min() + 0.5) / max(np.ptp(C[:, 2]) + 0.5, 0.5), 0, 1); tone = (1 - shade * np.clip(deep * 1.5, 0, 1)) * (0.66 + 0.34 * low) * np.clip(rng.normal(1, 0.07, n), 0.8, 1.15)
    rect = np.array([cells[w][int(rng.integers(len(cells[w])))] for w in which]); z = card * rng.uniform(0.88, 1.14, n); own = rng.normal(0, 0.45, len(C))[K] + rng.normal(0, 0.35, n) + 1.1 * fresh[K]; hue = np.exp(np.clip(own, -1.2, 1.6)[:, None] * np.array([0.22, 0.07, -0.10])); G.cards(mat, P - F * card * 0.30, F, up, z, z, rect, np.clip(tone[:, None] * hue, 0, 1), 0.20, 1, mid, 0.75); return G


def light_skin(rng, kind, size, skin, bunch, tone=1.0, lift=0.0, stems=0, cards=80, w=0.20, div=4, most_low=0.02):
    """Clipped shrub for the browser: a closed shape with a photographed skin and small tufts that break its outline."""
    G = Geo(); mat = "LEAF_shrubs"; u0, v0, u1, v1 = skin
    def face(o, a, b):          # one side of a cube, blown up to the shape
        g = np.linspace(-1, 1, div + 1); B, A = np.meshgrid(g, g, indexing="ij"); Q = o + a * A.ravel()[:, None] + b * B.ravel()[:, None]; D = unit(Q); X = np.array(size)
        if kind == "ball": V = D * X * 0.96 + UP * (X[2] * 0.86 + lift); N = unit(D / X); V[:, 2] = np.maximum(V[:, 2], lift + most_low)
        else:
            h = np.array([0.5, size[0] / 2, size[1] / 2]); R = 0.07; I = np.clip(Q * h, -(h - [0, R, R]), h - [0, R, R]); E = unit(Q * h - I + 1e-6 * Q); E[:, 0] = 0; V = I + unit(E + 1e-9) * R * (np.linalg.norm(E, axis=1, keepdims=True) > 0.5) + UP * size[1] / 2; N = unit(unit(E + 1e-9) + o * 0.6)
        i = np.arange(div)[:, None] * (div + 1) + np.arange(div)[None]; i = i.ravel(); j = i + div + 1; F = np.concatenate([np.stack([i, i + 1, j + 1], 1), np.stack([i, j + 1, j], 1)]); c = tone * ((0.62 if kind == "ball" else 0.74) + (0.38 if kind == "ball" else 0.26) * np.clip((V[:, 2] - lift) / (size[-1] * 0.9), 0, 1)); G.add(mat, V, F, np.stack([u0 + (A.ravel() + 1) / 2 * (u1 - u0), v0 + (B.ravel() + 1) / 2 * (v1 - v0)], 1), c[:, None] * np.ones(3), N)
    X, Y, Z = np.eye(3); sides = [(X, Y, Z), (-X, -Y, Z), (Y, -X, Z), (-Y, X, Z), (Z, X, Y)] + ([(-Z, X, -Y)] if lift else []); [face(o, a, b) for o, a, b in (sides if kind == "ball" else ())]
    if kind == "hedge":          # rounded shoulders and a slightly uneven middle; the ends are closed and match the next piece
        w2, h = size[0] / 2, size[1]; prof = np.array([(-1, 0, -1, 0), (-1.02, 0.45, -1, 0.1), (-0.97, 0.80, -0.9, 0.45), (-0.80, 0.95, -0.5, 0.85), (-0.42, 1.0, -0.1, 1), (0.42, 1.0, 0.1, 1), (0.80, 0.95, 0.5, 0.85), (0.97, 0.80, 0.9, 0.45), (1.02, 0.45, 1, 0.1), (1, 0, 1, 0)]); V, N, UV = [], [], []
        run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(prof[:, 0]) * w2, np.diff(prof[:, 1]) * h))])
        for x, wob in ((-0.5, 0), (0.0, 0.022), (0.5, 0)): e = rng.normal(0, 1, (10, 2)) * wob; V.append(np.column_stack([np.full(10, x), prof[:, 0] * w2 + e[:, 0], prof[:, 1] * h + e[:, 1] * (prof[:, 1] > 0)])); N.append(unit(np.column_stack([0 * run, prof[:, 2], prof[:, 3] + 0.35]))); UV.append(np.column_stack([np.full(10, u0 + (x + 0.5) * (u1 - u0)), v0 + np.abs((run / 0.95 + 1) % 2 - 1) * (v1 - v0)]))
        F = [t for r in (0, 10) for i in range(9) for t in ((r + i, r + i + 10, r + i + 11), (r + i, r + i + 11, r + i + 1))]; V, N, UV = np.concatenate(V), np.concatenate(N), np.concatenate(UV); shade = lambda z: tone * (0.72 + 0.28 * np.clip(z / h, 0, 1))[:, None] * np.ones(3); G.add(mat, V, F, UV, shade(V[:, 2]), N)
        for x, sg in ((-0.5, -1), (0.5, 1)): E = np.column_stack([np.full(10, x), prof[:, 0] * w2, prof[:, 1] * h]); G.add(mat, E, [(0, i, i + 1) if sg < 0 else (0, i + 1, i) for i in range(1, 9)], np.column_stack([u0 + (E[:, 1] / 0.9 + 0.5) * (u1 - u0), v0 + E[:, 2] / 0.9 * (v1 - v0)]), shade(E[:, 2]), np.tile(unit([sg, 0, 0.35]), (10, 1)))
    P, N = shell(rng, kind, size, cards * 3); k = P[:, 2] > 0.06; P, N = P[k][:cards], N[k][:cards]
    if kind == "hedge":          # hide the edges of the box: along the top, down the corners and over the ends
        w2, h = size[0] / 2, size[1]; q = [((x, y * w2, h - 0.03), (0, y, 1)) for y in (-1, 1) for x in np.linspace(-0.46, 0.46, 8) + rng.normal(0, 0.03, 8)] + [((x * 0.49, y * w2 * 0.96, z), (x, y, 0.3)) for x in (-1, 1) for y in (-1, 1) for z in (0.22 * h, 0.62 * h)] + [((x * 0.49, y, h - 0.04), (x, 0, 1)) for x in (-1, 1) for y in (-0.5 * w2, 0.5 * w2)]
        P = np.vstack([P, [a for a, _ in q]]); N = np.vstack([N, unit(np.array([b for _, b in q], float))])
    n = len(P); t = unit(np.cross(N, rng.normal(0, 1, (n, 3)))); F = unit(N * rng.uniform(0.35, 0.9, (n, 1)) + t); up = unit(N + UP * 0.35 + rng.normal(0, 0.2, (n, 3))); z = w * rng.uniform(0.8, 1.25, n)
    c = tone * (0.62 if kind == "ball" else 0.40) * (0.75 + 0.35 * np.clip(P[:, 2] / size[-1], 0, 1)) * np.exp(rng.normal(0, 0.10, n)); G.cards(mat, P + UP * lift + N * w * 0.16, F, up, z, z, np.array([bunch[int(rng.integers(len(bunch)))] for _ in range(n)]), np.clip(c[:, None] * np.exp(rng.normal(0, 0.5, (n, 1)) * [0.22, 0.07, -0.10]), 0, 1), 0.1, 1, np.array([0, 0, lift + size[-1] * 0.4]) if kind == "ball" else np.stack([P[:, 0], 0 * P[:, 0], 0 * P[:, 0] - 0.25 * size[-1]], 1)[:, None], 0.85 if kind == "ball" else 0.60)
    for q in range(stems): a = rng.random() * TAU; r = size[0] * 0.45 * math.sqrt(rng.random()); z = np.linspace(0, 1, 4); G.tube("BARK_grey", np.stack([np.cos(a) * r * (0.25 + 0.75 * z) + 0.05 * np.sin(z * 7 + a), np.sin(a) * r * (0.25 + 0.75 * z) + 0.05 * np.cos(z * 6 + a), z * (lift + 0.25)], 1), np.linspace(0.028, 0.016, 4), 4)
    return G


def light_bush(rng, H, R, rects, cards, w, tone=1.0, flat=False, aspect=1.0):
    """Loose shrub or ground cover: overlapping tufts filling a dome."""
    G = Geo(); D = unit(rng.normal(0, 1, (cards, 3))); D[:, 2] = np.abs(D[:, 2]) * 1.1 - 0.15; q = rng.uniform(0.45, 0.95, cards) ** 0.6; P = np.stack([D[:, 0] * R * q * aspect, D[:, 1] * R * q, np.clip((0.30 + 0.62 * np.clip(D[:, 2], -0.3, 1) * q) * H, w * 0.36, H)], 1)
    F = unit(D * [1, 1, 0.45] + rng.normal(0, 0.35, (cards, 3)) + UP * 0.15); up = unit(UP + D * 0.35 + rng.normal(0, 0.12, (cards, 3))); z = w * rng.uniform(0.85, 1.15, cards); c = tone * (0.58 + 0.42 * np.clip(P[:, 2] / H, 0, 1)) * np.clip(rng.normal(1, 0.06, cards), 0.85, 1.1)
    G.cards("LEAF_shrubs", P, F, up, z, z, np.array([rects[int(rng.integers(len(rects)))] for _ in range(cards)]), np.clip(c[:, None] * np.exp(rng.normal(0, 0.5, (cards, 1)) * [0.22, 0.07, -0.10]), 0, 1), 0.18, 1, np.array([0, 0, H * 0.15 if not flat else -1.6 * H]), 0.85); return G


def light_tiers(rng, wood_, at, L, plate, bunch, w, per, two=True, tone=1.0):
    """Trees with level branches: one or two photographed plates for every branch and, if given, upright tufts on them."""
    G = wood_
    for k, x, y, z, yaw, tilt, s, flip in at:
        d = np.array([math.cos(yaw), math.sin(yaw), 0]); q = np.array([-d[1], d[0], 0]); l = L * s; t = np.linspace(0, 1, 6); rise = 0.05 if per else 0.075; P = np.array([x, y, z]) + d * (t * l)[:, None] + UP * (rise * np.sin(t * 2.6) * l - math.sin(tilt) * t * l)[:, None]; S = np.repeat(q[None], 6, 0) * (-1 if flip else 1)
        for j in range(2 if two else 1): e = rng.uniform(-0.25, 0.25) * j; dd = d * math.cos(e) + q * math.sin(e); G.strip("LEAF_trees", np.array([x, y, z]) + (P - [x, y, z]) @ np.outer(d, dd) + UP * (P[:, 2:3] - z) - UP * 0.07 * j * l / 2, S, np.repeat(UP[None], 6, 0), l / 2, 0.05 + 0.10 * j, plate, np.full(3, tone * (1.0 - 0.28 * j)), 3)
        if per: u = np.sqrt(rng.uniform(0.12, 1, per)) * l; a = rng.uniform(-0.45, 0.45, per); T = np.array([x, y, z]) + (d * np.cos(a)[:, None] + q * np.sin(a)[:, None]) * u[:, None] + UP * (rise * np.sin(u / l * 2.6) * l + 0.10)[:, None]; F = unit(rng.normal(0, 1, (per, 3)) * [1, 1, 0.3] + UP * 0.8 + d * 0.5); G.cards("LEAF_trees", T, F, np.repeat(UP[None], per, 0) + d * 0.2, w, w, np.array([bunch[int(rng.integers(len(bunch)))] for _ in range(per)]), np.full(3, tone * 0.95), 0.2, 1, np.array([x, y, z - l * 0.4]), 0.7)
    return G


def light_column(rng, wood_, H, R, rects, cards, w):
    """Mast tree: hanging tufts round a spire with a dark core, so that no stem shows through."""
    G = wood_; prof = lambda t: np.interp(t, [0.0, 0.10, 0.25, 0.6, 0.85, 1.0], [0.45, 0.72, 0.85, 0.72, 0.38, 0.03]); h = np.array([0.13, 0.2, 0.35, 0.6, 0.85, 0.97]); G.tube("core", np.stack([0 * h, 0 * h, h * H], 1), np.maximum(R * 0.66 * prof(h) * [0.5, 1, 1, 1, 1, 0.6], 0.012), 9, lin("#17240e"), cap=True)
    t = (np.arange(cards) + rng.random(cards)) / cards; z = (0.10 + 0.89 * t**1.1) * H; a = np.arange(cards) * 2.39996 + rng.normal(0, 0.3, cards); q = R * prof(z / H) * rng.uniform(0.72, 1.0, cards); o = np.stack([np.cos(a), np.sin(a), 0 * a], 1); k = w * np.interp(z / H, [0, 0.8, 1], [1.0, 0.85, 0.5]) * rng.uniform(0.85, 1.15, cards)
    G.cards("LEAF_trees", o * q[:, None] * 0.86 + UP * (z - k * 0.35)[:, None], unit(o + UP * 0.25 + rng.normal(0, 0.28, (cards, 3))), np.repeat(UP[None], cards, 0) + rng.normal(0, 0.10, (cards, 3)), k * 0.85, k, np.array([rects[int(rng.integers(len(rects)))] for _ in range(cards)]), np.clip(rng.normal(0.92, 0.08, cards), 0, 1)[:, None] * np.ones(3), 0.2, 1, None); return G


def hanging(rng, n=11, L=(0.13, 0.21)):
    """A few drooping mast-tree twigs, for the picture cards."""
    G = Geo(); T = np.stack([rng.uniform(-0.17, 0.17, n), rng.uniform(-0.06, 0.06, n), rng.uniform(-0.05, 0.42, n)], 1); p, A, nn, age, i = rosettes(rng, T, unit(np.array([0, -0.5, -0.7]) + rng.normal(0, 0.3, (n, 3))), rng.integers(6, 10, n), (0.25, 1.05), 0.16); m = len(p); l = rng.uniform(*L, m)
    G.leaves(LEAF, p, A, unit(nn + [0, -0.8, 0.5]), l, l * 0.24, rng.choice(CELL["long"], m), jitter(rng, blend("#3b5f22", "#8aa83c", np.clip(rng.normal(0.08, 0.2, n)[i], 0, 1)), m, 0.15, 0.06), "lance", 0.3, 0.3, rng.uniform(0.9, 2.2, m)); return G


def bamboo_tuft(rng, n=9):
    G = Geo(); T = np.stack([rng.uniform(-0.28, 0.28, n), rng.uniform(-0.05, 0.05, n), rng.uniform(0.0, 0.42, n)], 1); G.tube("stalk", np.array([[-0.35, 0, 0.1], [0, 0, 0.32], [0.36, 0, 0.26]]), [0.005, 0.004, 0.002], 4, lin("#8a9a45")); p, a, nn, age, i = rosettes(rng, T, unit(rng.normal(0, 0.6, (n, 3)) - UP * 0.5), rng.integers(6, 11, n), (0.2, 1.2), 0.1); m = len(p); L = rng.uniform(0.12, 0.21, m)
    G.leaves("leaf_matt", p, a, unit(nn + UP - [0, 0.5, 0]), L, L * 0.14, CELL["grass"][0], jitter(rng, blend("#58812e", "#9fb04a", rng.random(m) ** 2), m, 0.14, 0.06), "rhomb", 0.4, 0.2, rng.uniform(0.4, 1.4, m)); return G

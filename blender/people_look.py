"""What people.py puts on the bodies: skin, eyes, brows, lashes, hair, the small parts of the uniform, shoes and things carried, with their materials.

Soft things are described once in the rest pose and tied to the surface they sit on (Bind), so the same description follows every frame of a clip.
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial import cKDTree

from people_body import DIR, V, C, Sn, base, catmull, n_, rot, source, ss
from people_cloth import nearest_on, vnormals

lin = lambda h: np.array([(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))])


# ---- following a surface
class Bind:
    """Points held by the triangle under them; `root` gives the point that chooses the triangle, so that a whole hair turns together."""
    def __init__(s, pts, V_, T, root=None, reach=.05):
        root = np.arange(len(pts)) if root is None else root; t, b = nearest_on(pts[root], V_, T, reach); t = np.where(t < 0, 0, t); s.T = T[t]; s.b = b; c, F = s.frames(V_); s.d = np.einsum("nij,ni->nj", F, pts - c)
    def frames(s, V_):
        a, b, c = (V_[s.T[:, k]] for k in range(3)); e = b - a; e = e / (np.linalg.norm(e, axis=1, keepdims=True) + 1e-12); n = np.cross(b - a, c - a); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-15; return a * s.b[:, :1] + b * s.b[:, 1:2] + c * s.b[:, 2:], np.stack([e, np.cross(n, e), n], 2)
    def at(s, V_): c, F = s.frames(V_); return c + np.einsum("nij,nj->ni", F, s.d)


def strips(P, width, normal=None):
    """Hairs (n, k, 3) as thin ribbons facing outwards: vertices and quads."""
    n, k = P.shape[:2]; t = np.gradient(P, axis=1); m = np.asarray(normal)[:, None] if normal is not None else V(0, -1, 0); w = np.cross(t, m); w /= np.linalg.norm(w, axis=2, keepdims=True) + 1e-12; w = w * (np.asarray(width) * np.linspace(1, .25, k)[None, :, None] / 2); v = np.stack([P - w, P + w], 2).reshape(-1, 3)
    i = (np.arange(n)[:, None] * k + np.arange(k - 1)[None]).ravel() * 2; return v, np.stack([i, i + 1, i + 3, i + 2], 1)


# ---- head, scalp and hair
class Scalp:
    """Skin of the head as it is rendered, in the rest pose, with a hairline."""
    LINE = dict(m=[(0, .60), (15, .60), (28, .585), (40, .56), (50, .49), (58, .34), (64, .08), (70, -.06), (78, -.08), (85, .19), (96, .25), (106, .22), (116, .05), (126, -.25), (140, -.42), (160, -.50), (180, -.52)],
                f=[(0, .585), (15, .58), (28, .565), (40, .53), (50, .46), (58, .33), (64, .12), (70, .0), (78, -.02), (85, .19), (96, .25), (106, .22), (116, .03), (126, -.28), (140, -.45), (160, -.54), (180, -.56)])

    def __init__(s, p):
        B = p.B; n = len(p.v); q = p.q[(p.part["head"] | p.part["neck"])[p.q].all(1)]; S1, Q = catmull(q, n); S2, Q = catmull(Q, S1.shape[0]); u, inv = np.unique(Q, return_inverse=True); s.S = (S2 @ S1)[u].tocsr(); Q = inv.reshape(-1, 4); s.T = np.r_[Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]; s.V = s.S @ p.v; s.N = vnormals(s.V, s.T); s.tree = cKDTree(s.V)
        s.E = (p.v[B.joints["eye.L____head"]].mean(0) + p.v[B.joints["eye.R____head"]].mean(0)) / 2; hd = p.v[p.part["head"] & (np.arange(n) < 13380)] - s.E; s.hh = hd[:, 2].max(); e = hd[(np.abs(hd[:, 2]) < .025) & (hd[:, 1] > .03)]; e = e[np.abs(e[:, 0]) > np.abs(e[:, 0]).max() - .008]; s.ear = V(np.abs(e[:, 0]).max(), e[:, 1].mean(), 0); s.hw = np.abs(hd[np.abs(hd[:, 2] - .05) < .012][:, 0]).max(); s.sex = p.sex

    def polar(s, P): d = P - s.E; return np.degrees(np.arctan2(np.abs(d[:, 0]), -(d[:, 1] - s.ear[1] + .012))), d[:, 2] / s.hh
    def inside(s, P): th, z = s.polar(P); a = np.array(s.LINE[s.sex]); return (z - np.interp(th, a[:, 0], a[:, 1])) * s.hh
    def height(s, P): d, i = s.tree.query(P); return ((P - s.V[i]) * s.N[i]).sum(1), s.N[i], d

    def roots(s, n, rng, where=None, soft=.006):
        """n points on the scalp, thinning out along the hairline."""
        a, b, c = (s.V[s.T[:, k]] for k in range(3)); area = np.linalg.norm(np.cross(b - a, c - a), axis=1); ctr = (a + b + c) / 3; w = area * (s.inside(ctr) > -.01); w = w * (where(ctr) if where else 1); t = rng.choice(len(w), int(n * 1.5), p=w / w.sum()); r = np.sqrt(rng.random(len(t))); q = rng.random(len(t)); P = a[t] * (1 - r)[:, None] + b[t] * (r * (1 - q))[:, None] + c[t] * (r * q)[:, None]
        N = s.N[s.T[t]].mean(1); d = s.inside(P) + rng.normal(0, .0022, len(P)); k = rng.random(len(P)) < ss(-.001, soft, d); return P[k][:n], N[k][:n] / np.linalg.norm(N[k][:n], axis=1, keepdims=True)


def clump(P, size, amount, rng, power=1.4):
    """Draws neighbouring hairs together towards their tips."""
    n, k = P.shape[:2]; c = rng.choice(n, max(8, n // size), replace=False); _, i = cKDTree(P[c, 0]).query(P[:, 0]); t = np.linspace(0, 1, k) ** power; j = rng.normal(0, .0011, (n, 1, 3)) * t[None, :, None]; return P + (P[c][i] - P + j) * (amount * t)[None, :, None] * (.75 + .5 * rng.random((n, 1, 1)))


def grow(s, P0, N0, L, K, aim, lift, floor, rng, jitter=.12):
    """Hairs that leave the skin at an angle and bend towards aim(points, share of length) while staying `floor` above it."""
    n = len(P0); P = np.empty((n, K, 3)); P[:, 0] = P0; seg = (L / (K - 1))[:, None]; J = rng.normal(0, jitter, (n, 3))
    for k in range(1, K):
        t = (k - 1) / (K - 2) if K > 2 else 0; h, N, _ = s.height(P[:, k - 1]); a = aim(P[:, k - 1], t) + J; a = a - np.minimum((a * N).sum(1, keepdims=True), 0) * N * .9; a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; l = lift(t); d = (N0 if k == 1 else N) * l + a * (1 - l); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; q = P[:, k - 1] + d * seg; h, N, _ = s.height(q); m = np.maximum(floor * min(1, k / 2) - h, 0)[:, None]; P[:, k] = q + N * m
    return P


CUTS = {  # men: length on top, how it is combed, how it stands, and where the fade ends (share of the height from eye to crown)
    "crop": dict(top=.036, aim=(.22, -1, -.10), lift=(.62, .10), fade=(-.05, .62), side=.0045, messy=.55, clump=(42, .72), floor=.0050),
    "side": dict(top=.058, aim=(.95, -.30, -.05), lift=(.72, .04), fade=(-.10, .66), side=.0065, messy=.16, clump=(60, .55), floor=.0100, part=-.030),
    "quiff": dict(top=.056, aim=(.25, .55, .55), lift=(.80, .10), fade=(-.02, .68), side=.0040, messy=.22, clump=(55, .62), floor=.0120, up=True),
    "curtain": dict(top=.102, aim=(1.0, -.62, -.50), lift=(.62, .02), fade=(-.15, .56), side=.0100, messy=.14, clump=(70, .60), floor=.0085, part=.008, both=True),
    "short": dict(top=.019, aim=(.10, -.80, .25), lift=(.70, .40), fade=(-.12, .58), side=.0060, messy=.40, clump=(30, .40), floor=.0030),
}


def hair_m(s, cut, n_top, n_side, rng, radius=.00007):
    """Barber's cut: a skin fade round the sides that grows into the length on top."""
    c = CUTS[cut]; lo, hi = c["fade"]; topness = lambda P: ss(hi - .10, hi + .06, s.polar(P)[1]); P, N = s.roots(n_top, rng, lambda q: topness(q) + .02); t = topness(P); keep = rng.random(len(P)) < t + .15; P, N, t = P[keep], N[keep], t[keep]; x = P[:, 0] - s.E[0]; pt = c.get("part"); sg = np.ones(len(P)) if pt is None else np.where(x > pt + .004 * np.sin((P[:, 1] - s.E[1]) * 90), 1., -1.)
    th = rng.normal(0, 1, len(P)); q = rng.choice(len(P), max(8, len(P) // c["clump"][0]), replace=False); _, i = cKDTree(P[q]).query(P); th = th[q][i] * .75 + th * .25; a0 = np.array(c["aim"], float); y = P[:, 1] - s.E[1]; back = ss(.09, .17, y)
    def aim(X, u):
        a = np.tile(a0, (len(X), 1)); a[:, 0] *= sg; a[:, 1] = np.where(back > 0, a[:, 1] * (1 - back) + .55 * back, a[:, 1]); a[:, 2] -= back * .7 * u
        if c.get("up"): a[:, 2] += (1 - u) * .7 - u * .5; a[:, 1] -= (1 - u) * .45
        if c.get("both"): a[:, 2] -= u * .9
        w = th * c["messy"]; cs, sn = np.cos(w), np.sin(w); return np.stack([a[:, 0] * cs - a[:, 1] * sn, a[:, 0] * sn + a[:, 1] * cs, a[:, 2]], 1)
    front = ss(.03, -.02, y); L = (c["side"] * 1.6 * (1 - t) + c["top"] * t) * (.80 + .32 * rng.random(len(P))) * (1 + .18 * front) * (1 - .35 * back); l0, l1 = c["lift"]; A = grow(s, P, N, L, 9, aim, lambda u: l0 + (l1 - l0) * u ** .7, c["floor"] * (.25 + .75 * rng.random(len(P)) ** .7) * t + .0008, rng, .10 + .10 * c["messy"]); A = clump(A, *c["clump"], rng)
    P, N = s.roots(n_side, rng, lambda q: 1 - .9 * topness(q)); z = s.polar(P)[1]; g = ss(lo, hi, z); L = (.0003 + (c["side"] - .0003) * g ** 1.5) * (.8 + .4 * rng.random(len(P))); down = lambda X, u: np.stack([0 * X[:, 0], .35 + 0 * X[:, 0], -1 + 0 * X[:, 0]], 1); B = grow(s, P, N, L, 4, down, lambda u: .62 - .15 * u, .0002, rng, .22)
    return [(A, radius), (B, radius * .8)]


def shade_m(s, cut, P):
    """How dark the scalp looks between the hairs of a fade, 0..1."""
    lo, hi = CUTS[cut]["fade"]; z = s.polar(P)[1]; return ss(-.004, .010, s.inside(P)) * (.10 + .80 * ss(lo, hi - .08, z))


STYLES = {  # women: length from the root, parting, how far the front falls forward of the ear, short front hair
    "long": dict(length=.50, part=.012, front=72), "long_side": dict(length=.54, part=.032, front=76), "tucked": dict(length=.46, part=-.010, front=104), "bangs": dict(length=.48, part=.0, front=74, bangs=.092),
    "bob": dict(length=.245, part=-.024, front=70, curl=.35), "shoulder": dict(length=.335, part=.020, front=74, curl=.15), "pony": dict(length=.36, part=.0, front=110, tie=(.158, .030)),
}


def guides_f(s, style, rng, n=460, K=24):
    """Leading hairs combed over the skull from the parting, then hanging. Returns points and how many of each lie on the head."""
    c = STYLES[style]; P, N = s.roots(6000, rng); i = [0]; d = np.full(len(P), 9.)
    for _ in range(min(n, len(P)) - 1): d = np.minimum(d, ((P - P[i[-1]]) ** 2).sum(1)); i.append(int(d.argmax()))
    P, N = P[i], N[i]; n = len(P); L = np.full(n, c["length"]) * (.97 + .06 * rng.random(n)); tie = c.get("tie"); x = P[:, 0] - s.E[0]; y = P[:, 1] - s.E[1]; sg = np.where(x > c["part"] * ss(.16, .06, y), 1., -1.); th0, _ = s.polar(P); th0 = np.where(np.sign(x) == sg, th0, -th0); drop = np.interp(th0, [-60, 0, 45, 60, 90, 130, 180], [c["front"] - 8, c["front"] - 4, c["front"], c["front"] + 6, max(100, c["front"] + 8), 136, 172]) + rng.normal(0, 3, n)
    G = np.empty((n, K, 3)); G[:, 0] = P; seg = L / (K - 1); on = np.ones(n, int); alive = np.ones(n, bool)
    if tie is not None:
        T_ = s.E + V(0, tie[0], tie[1]); G = np.empty((n, K, 3)); G[:, 0] = P
        for k in range(1, K): u = k / (K - 1); q = G[:, k - 1]; d = T_ - q; r = np.linalg.norm(d, axis=1, keepdims=True); q = q + d / r * r / (K - k); h, M, _ = s.height(q); fl = .004 + .007 * min(1, 3 * u) * (1 - .3 * u); G[:, k] = q + M * np.maximum(fl - h, 0)[:, None] * (1 if k < K - 1 else 0)
        return G, np.full(n, K), None
    for k in range(1, K):
        q = G[:, k - 1]; h, M, _ = s.height(q); d = q - s.E; th = np.degrees(np.arctan2(d[:, 0] * sg, -(d[:, 1] - s.ear[1] + .012))); around = np.stack([-d[:, 1] + s.ear[1] - .012, d[:, 0], 0 * h], 1) * sg[:, None]; around /= np.linalg.norm(around, axis=1, keepdims=True) + 1e-9; w = np.clip((drop - th) / 24, -.6, 1); z = d[:, 2] / s.hh; steep = ss(.95, .1, z)
        a = around * (w * (1.15 - .75 * steep))[:, None] + V(0, 0, -1) * (.35 + .9 * steep)[:, None]; a = a - (a * M).sum(1, keepdims=True) * M * (alive * 1.0)[:, None]; a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; a = np.where(alive[:, None], a, V(0, 0, -1)); q = q + a * seg[:, None]; h, M, dd = s.height(q); fl = .0035 + .0110 * np.clip(k * seg / .11, 0, 1); q = q + M * np.where(dd < .035, np.maximum(fl - h, 0), 0)[:, None]; G[:, k] = q
        alive &= ~((z < -.12) | (np.abs(M[:, 2]) < .12) & (z < .15)); on = np.where(alive, k + 1, on)
    if c.get("curl"): u = np.linspace(0, 1, K); tip = ss(.62, 1, u)[None, :, None] ** 1.2 * c["curl"] * .05; ctr = np.r_[s.E[0], s.E[1] + s.ear[1] - .01]; d = ctr - G[:, :, :2]; d /= np.linalg.norm(d, axis=2, keepdims=True) + 1e-9; G[:, :, :2] += d * tip
    return G, on, L


def strands_f(s, style, G, rng, n=24000, spread=.0034, flyaway=.03):
    """Every hair as a mix of its three nearest guides plus its own small distance from them: (guide numbers, weights, offsets)."""
    c = STYLES[style]; m, K = G.shape[:2]; P, N = s.roots(n, rng); g0 = G[:, 0]; x = lambda q: q[:, 0] - s.E[0]; y = lambda q: q[:, 1] - s.E[1]; side = lambda q: np.where(x(q) > c["part"] * ss(.16, .06, y(q)), 1., -1.); w3 = np.c_[g0, side(g0) * .05]; d, i = cKDTree(w3).query(np.c_[P, side(P) * .05], 3); w = 1 / (d + .002) ** 1.5; w /= w.sum(1, keepdims=True); u = np.linspace(0, 1, K); root = P - (g0[i] * w[:, :, None]).sum(1)
    lock = rng.choice(len(P), len(P) // 55, replace=False); _, j = cKDTree(P[lock]).query(P); J = rng.normal(0, 1, (len(P), 3)); JL = rng.normal(0, 1, (len(lock), 3))[j]; a = spread * (.25 + 1.0 * ss(0, .5, u)); o = root[:, None] * (1 - ss(0, .30, u))[None, :, None] + (JL * .75)[:, None] * a[None, :, None] + J[:, None] * (a * (.62 - .34 * ss(.3, 1, u)))[None, :, None]; ph = rng.random((len(P), 1)) * 6.28; fr = .0006 * np.stack([np.sin(u[None] * 21 + ph), np.cos(u[None] * 17 + ph * 1.7), 0 * u[None] + 0 * ph], 2); o = o + fr * u[None, :, None]
    f = rng.random(len(P)) < flyaway; W = np.cumsum(rng.normal(0, .0045, (f.sum(), K, 3)), 1) * u[None, :, None]; W[..., 2] = np.abs(W[..., 2]) * .6; o[f] += W; return i, w, o


def mix(G, i, w, o): return (G[i] * w[:, :, None, None]).sum(1) + o


def bangs_f(s, L, rng, n=1500):
    """See-through fringe over the forehead."""
    P, N = s.roots(n * 3, rng, lambda q: ((np.abs(q[:, 0] - s.E[0]) < .040) & (q[:, 1] - s.E[1] < .035) & (s.polar(q)[1] > .55)) * 1.0 + 1e-9); P, N = P[:n], N[:n]; x = P[:, 0] - s.E[0]; aim = lambda X, u: np.stack([x * 7 * (.4 + u), -1.0 + .7 * u, -.35 - 1.5 * u], 1); A = grow(s, P, N, L * (.86 + .2 * rng.random(len(P))) * (1 + 6 * np.abs(x)), 10, aim, lambda u: .55 * (1 - u) ** 2, .0045, rng, .07); return clump(A, 26, .72, rng)


# ---- face details in the rest pose
def card(n, side):
    """Lash strip of the base mesh as triangles with its own coordinates: u along the lid, v from the root (0) to the tip (1)."""
    B = base(); q = B.q[B.group(n)]; uv = B.uv[B.quv[B.group(n)]]; return np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]], np.r_[uv[:, [0, 1, 2]], uv[:, [0, 2, 3]]]


def lashes(p, rng, upper=95, lower=42, long=1.0):
    P, W = [], []
    for sd in "lr":
        e = p.v[p.B.joints[f"eye.{sd.upper()}____head"]].mean(0)
        for nm, n, l in ((f"helper-{sd}-eyelashes-2", upper, .0078 * long), (f"helper-{sd}-eyelashes-1", lower, .0042 * long)):
            T, _ = card(nm, sd); u = np.unique(T); c = p.v[u]; r = np.linalg.norm(c - e, axis=1); x = c[:, 0] - e[0]; k = np.linspace(x.min() + .0012, x.max() - .0022, 15); root, tip = [], []
            for a in k: w = np.exp(-((x - a) / .0016) ** 2); near = w * (r < np.average(r, weights=w)); far = w * (r > np.average(r, weights=w)); root.append((c * near[:, None]).sum(0) / near.sum()); tip.append((c * far[:, None]).sum(0) / far.sum())
            root, tip = np.array(root), np.array(tip); up = 1 if nm.endswith("2") else -1; t = np.sort(rng.random(n)); a = np.stack([np.interp(t, np.linspace(0, 1, 15), root[:, j]) for j in range(3)], 1); d = np.stack([np.interp(t, np.linspace(0, 1, 15), (tip - root)[:, j]) for j in range(3)], 1); d /= np.linalg.norm(d, axis=1, keepdims=True); sx = np.sign(e[0]); d = d + V(1, 0, 0) * ((t if sx > 0 else 1 - t)[:, None] - .45) * .8 * sx + rng.normal(0, .10, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
            ll = l * (.75 + .4 * rng.random(n)) * (.65 + .5 * np.sin(np.pi * np.clip(t * .9 + .08, 0, 1))); s = np.linspace(0, 1, 5)[None, :, None]; a = a - d * .0010; q = a[:, None] + d[:, None] * ll[:, None, None] * s + V(0, 0, up) * ll[:, None, None] * .42 * s ** 2; P.append(q); W.append(np.full(n, .00016 if up > 0 else .00011))
    P = np.concatenate(P); v, f = strips(P, np.concatenate(W)[:, None, None]); return v, f, np.repeat(np.arange(len(P)) * 10, 10)


def brows(p, scalp, kind, rng, n=330, dark=1.0, long=.0072):
    d = json.load(open(source(f"brow{kind:03d}.json"))); ref = np.array(d["ref_vIdxs"]).reshape(-1, 3); w = np.array(d["weights"], float).reshape(-1, 3); v = (p.v[ref] * w[:, :, None]).sum(1); from people_body import faces_v3
    q, uq, _ = faces_v3(d["faces"]); T = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; U = np.array(d["uvs"][0]).reshape(-1, 2)[np.r_[uq[:, [0, 1, 2]], uq[:, [0, 2, 3]]]]; al = np.asarray(Image.open(source(f"textures/eyebrows-eyebrow{kind:03d}.webp")).convert("RGBA").filter(ImageFilter.GaussianBlur(1.5)), float)[..., 3] / 255; a, b, c = (v[T[:, k]] for k in range(3)); ar = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    t = rng.choice(len(T), n * 14, p=ar / ar.sum()); r = np.sqrt(rng.random(len(t))); s_ = rng.random(len(t)); W = np.stack([1 - r, r * (1 - s_), r * s_], 1); P = (v[T[t]] * W[:, :, None]).sum(1); uv = (U[t] * W[:, :, None]).sum(1); H, Wd = al.shape; k = rng.random(len(t)) < al[np.clip(((1 - uv[:, 1]) * H).astype(int), 0, H - 1), np.clip((uv[:, 0] * Wd).astype(int), 0, Wd - 1)] ** 1.3 * 1.1; P = P[k][:2 * n]; sg = np.sign(P[:, 0] - scalp.E[0]); x = np.abs(P[:, 0] - scalp.E[0]); lo, hi = np.percentile(x, (2, 98)); u = np.clip((x - lo) / (hi - lo), 0, 1); mid = np.poly1d(np.polyfit(u, P[:, 2], 3))(u); off = (P[:, 2] - mid) / .004
    an = np.radians(np.interp(u, [0, .12, .35, .65, 1], [72, 52, 28, 6, -16]) - off * 14 + rng.normal(0, 8, len(P))); _, i = scalp.tree.query(P); N = scalp.N[i]; P = scalp.V[i] + (P - scalp.V[i]) - ((P - scalp.V[i]) * N).sum(1, keepdims=True) * N; d = np.stack([np.cos(an) * sg, 0 * an, np.sin(an)], 1); d = d - (d * N).sum(1, keepdims=True) * N; d /= np.linalg.norm(d, axis=1, keepdims=True); ll = long * (.75 + .4 * rng.random(len(P))) * np.interp(u, [0, .2, 1], [.75, 1, .8]); s = np.linspace(0, 1, 4)[None, :, None]
    Q = P[:, None] + d[:, None] * ll[:, None, None] * s + N[:, None] * (.0002 + .0011 * np.sin(np.pi * s * .75)); v, f = strips(Q, .00013 * dark, N); return v, f, np.repeat(np.arange(len(Q)) * 8, 8)


def eyeball(R, cornea=False, n=26, m=36):
    """Eye looking along -y. Polar coordinates in uv: (angle from the axis / 180, turn)."""
    a = np.concatenate([np.linspace(0, .50, 11), np.linspace(.56, .85, 5), np.linspace(1.0, 2.2, n - 16)]); al = .50; v, uv = [], []        # the iris ends at half a radian
    for t in a:
        r = R
        if cornea: r = R * (1.003 + .072 * max(0, 1 - (t / (al * 1.12)) ** 2) ** 1.3)
        elif t < al: r = R * (1 - .13 * (1 - (t / al) ** 2) ** .5 * .8 - .012)                    # iris lies behind the cornea, slightly hollow
        for j in range(m): b = 2 * np.pi * j / m; v.append((r * math.sin(t) * math.cos(b), -r * math.cos(t), r * math.sin(t) * math.sin(b))); uv.append((t / math.pi, j / m))
    i = np.arange((n - 1) * m).reshape(n - 1, m); j = np.roll(i, -1, 1); f = np.stack([i, j, j + m, i + m], 2).reshape(-1, 4); return np.array(v), f, np.array(uv)


# ---- shoes
def shoes_m(p):
    """Black leather shoes with dark socks (MakeHuman, CC0), fitted to the feet: rest vertices, quads, uv, corners' uv, bones, weights."""
    from people_body import faces_v3
    d = json.load(open(source("shoes_m.json"))); ref = np.array(d["ref_vIdxs"]).reshape(-1, 3); w = np.array(d["weights"], float).reshape(-1, 3); off = np.array(d["offsets"], float).reshape(-1, 3) * p.k; v = (p.v[ref] * w[:, :, None]).sum(1) + np.stack([off[:, 0], -off[:, 2], off[:, 1]], 1); q, uq, _ = faces_v3(d["faces"]); r = p.rig; k = r.ix; toe = np.array([n.startswith("toe") for n in r.order]); i = ref[np.arange(len(ref)), w.argmax(1)]
    t = (r.ww[i] * toe[r.wi[i]]).sum(1); L = v[:, 0] > 0; bone = lambda a, b: np.where(L, k[a], k[b]); z = v[:, 2]; leg = ss(.105, .135, z); t = t * ss(.0, -.03, v[:, 1] - r.bn["toe1-1.L"][0][1] + .012); return v, q, np.array(d["uvs"][0]).reshape(-1, 2), uq, np.stack([bone("foot.L", "foot.R"), bone("toe1-1.L", "toe1-1.R"), bone("lowerleg02.L", "lowerleg02.R")], 1), np.stack([(1 - t) * (1 - leg), t * (1 - leg), leg], 1)


def flats_f(p, thick=.0016, sole=.008):
    """Closed black flats: the foot's own outline with a smooth toe box, cut low round the instep. Returns the same as shoes_m plus the faces of skin that stay visible."""
    r = p.rig; k = r.ix; parts = []; o = 0; cover = []
    for sd, sg in (("L", 1), ("R", -1)):
        c = p.v[p.part["foot"] & (np.sign(p.v[:, 0]) == sg)]; c = c[c[:, 2] < .062]; y0, y1 = c[:, 1].max(), c[:, 1].min(); Lf = y0 - y1; m = 56; st = np.linspace(0, 1, 15); prof = []
        for t in st: k_ = np.abs((y0 - c[:, 1]) / Lf - t) < .05; x = c[k_][:, 0]; prof.append((x.min(), x.max(), c[k_][:, 2].max()))
        prof = np.array(prof); ang = np.linspace(0, 2 * np.pi, m, endpoint=False); tt = .5 - .5 * np.cos(ang); side = np.where(ang < np.pi, 1, -1); end = np.sqrt(np.clip(1 - (2 * np.clip(tt, 0, 1) - 1) ** 6, 0, 1)); a, b, h = (np.interp(tt, st, prof[:, j]) for j in range(3)); mid = (a + b) / 2; hw = (b - a) / 2 + thick; mid = np.convolve(np.r_[mid[-3:], mid, mid[:3]], np.ones(7) / 7, "valid"); hw = np.convolve(np.r_[hw[-2:], hw, hw[:2]], np.ones(5) / 5, "valid"); y = y0 + .004 - tt * (Lf + .011)
        low = np.stack([mid + side * hw * end * .97, y, np.full(m, .0)], 1); vamp = .74; tv = np.minimum(tt, vamp); q = tt > vamp; top_z = np.interp(tt, [0, .06, .22, .5, vamp, 1], [.052, .048, .034, .030, .036, .036]); top = np.stack([np.interp(tv, tt[:m // 2], mid[:m // 2]) + side * np.interp(tv, tt[:m // 2 + 1], (hw * end)[:m // 2 + 1]) * np.where(q, np.clip(1 - (tt - vamp) / (1 - vamp), 0, 1) ** .55, 1) * .93, y0 + .003 - tv * (Lf + .011) - np.where(q, 0, 0), top_z + np.where(q, .020 * (1 - np.abs(side * np.clip(1 - (tt - vamp) / (1 - vamp), 0, 1) ** .55) ** 2), 0)], 1)
        u = np.linspace(0, 1, 11)[:, None, None]; bow = low[None] * (1 - u) + top[None] * u; H = (top[:, 2] - low[:, 2])[None, :, None]; bow = bow + (low - low.mean(0))[None] * V(1, .6, 0) * (np.sin(np.pi * u ** .8) * .085); zz = np.sin(u * np.pi / 2) ** .85; bow[:, :, 2] = (low[None, :, 2:] + H * zz)[:, :, 0] + 0; near = q[None, :, None] * np.sin(np.pi * u) * .010; bow[:, :, 2:] += near
        inn = top + (mid.mean() - top[:, :1]) * V(.06, 0, 0); rows = np.concatenate([(low * V(1, 1, 0) + V(0, 0, -sole))[None], (low + V(0, 0, -.0012))[None], bow, (top + V(0, 0, -.010) + (np.c_[mid, y, 0 * y] - top) * V(.05, .02, 0))[None]]); rows[:, :, 2] += .0005; n = len(rows); i = np.arange((n - 1) * m).reshape(n - 1, m); j = np.roll(i, -1, 1); f = np.stack([i, j, j + m, i + m], 2).reshape(-1, 4); v = rows.reshape(-1, 3); ctr = np.array([[mid.mean(), y.mean(), -sole + .0005]]); cap = np.stack([np.arange(m), np.roll(np.arange(m), -1), np.full(m, len(v)), np.full(m, len(v))], 1)
        if sg < 0: f = f[:, ::-1]
        v = np.r_[v, ctr]; f = np.r_[f, cap[:, [1, 0, 2, 3]] if sg > 0 else cap]; t = ss(r.bn["toe1-1.L"][0][1] + .012, r.bn["toe1-1.L"][0][1] - .030, v[:, 1]); parts.append((v, f + o, np.stack([np.full(len(v), k[f"foot.{sd}"]), np.full(len(v), k[f"toe1-1.{sd}"])], 1), np.stack([1 - t, t], 1), np.repeat(np.arange(n), m)[:len(v) - 1])); o += len(v)
        d = p.v; hide = p.part["foot"] & (np.sign(d[:, 0]) == sg) & ((d[:, 2] < np.interp((y0 - d[:, 1]) / Lf, [0, .06, .22, .5, vamp - .03, vamp + .02, 1], [.044, .040, .026, .022, .024, .2, .2])) | ((y0 - d[:, 1]) / Lf > vamp + .01)); cover.append(hide)
    v = np.concatenate([q[0] for q in parts]); f = np.concatenate([q[1] for q in parts]); return v, f, v[:, :2] * 8, f, np.concatenate([q[2] for q in parts]), np.concatenate([q[3] for q in parts]), cover[0] | cover[1]

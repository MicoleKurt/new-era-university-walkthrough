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
    LINE = dict(m=[(0, .60), (15, .60), (28, .585), (40, .56), (50, .49), (58, .40), (65, .33), (70, .26), (78, .20), (85, .20), (96, .25), (106, .22), (116, .05), (126, -.25), (140, -.42), (160, -.50), (180, -.52)],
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


def grow(s, P0, N0, L, K, aim, lift, floor, rng, jitter=.12, ceil=9.0):
    """Hairs that leave the skin at an angle and bend towards aim(points, share of length) while staying `floor` above it and, if combed down, not much higher than `ceil`."""
    n = len(P0); P = np.empty((n, K, 3)); P[:, 0] = P0; seg = (L / (K - 1))[:, None]; J = rng.normal(0, jitter, (n, 3))
    for k in range(1, K):
        t = (k - 1) / (K - 2) if K > 2 else 0; h, N, _ = s.height(P[:, k - 1]); a = aim(P[:, k - 1], t) + J; a = a - np.minimum((a * N).sum(1, keepdims=True), 0) * N * .9; a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; l = lift(t); d = (N0 if k == 1 else N) * l + a * (1 - l); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; q = P[:, k - 1] + d * seg; h, N, _ = s.height(q); m = (np.maximum(floor * min(1, k / 2) - h, 0) - np.maximum(h - ceil, 0) * .75)[:, None]; P[:, k] = q + N * m
    return P


CUTS = {  # men: length on top, how it is combed, how it stands, and where the fade ends (share of the height from eye to crown)
    "crop": dict(top=.036, aim=(.22, -1, -.10), lift=(.62, .10), fade=(-.05, .62), side=.0045, messy=.55, clump=(42, .72), floor=.0050),
    "side": dict(top=.058, aim=(.95, -.30, -.05), lift=(.72, .04), fade=(-.10, .66), side=.0065, messy=.16, clump=(60, .55), floor=.0085, part=-.030, ceil=.0150),
    "quiff": dict(top=.056, aim=(.25, .55, .55), lift=(.80, .10), fade=(-.02, .68), side=.0040, messy=.22, clump=(55, .62), floor=.0120, up=True),
    "curtain": dict(top=.102, aim=(1.0, -.62, -.50), lift=(.62, .02), fade=(-.15, .56), side=.0100, messy=.14, clump=(70, .60), floor=.0080, part=.008, both=True, ceil=.0135),
    "short": dict(top=.019, aim=(.10, -.80, .25), lift=(.70, .40), fade=(-.12, .58), side=.0060, messy=.40, clump=(30, .40), floor=.0030),
}


def hair_m(s, cut, n_top, n_side, rng, radius=.00007):
    """Barber's cut: a skin fade round the sides that grows into the length on top."""
    c = CUTS[cut]; lo, hi = c["fade"]; topness = lambda P: ss(hi - .10, hi + .06, s.polar(P)[1]); P, N = s.roots(n_top, rng, lambda q: topness(q) + .02); t = topness(P); keep = rng.random(len(P)) < 1.4 * t - .05; P, N, t = P[keep], N[keep], t[keep]; x = P[:, 0] - s.E[0]; pt = c.get("part"); sg = np.ones(len(P)) if pt is None else np.where(x > pt + .004 * np.sin((P[:, 1] - s.E[1]) * 90), 1., -1.)
    th = rng.normal(0, 1, len(P)); q = rng.choice(len(P), max(8, len(P) // c["clump"][0]), replace=False); _, i = cKDTree(P[q]).query(P); th = th[q][i] * .75 + th * .25; a0 = np.array(c["aim"], float); y = P[:, 1] - s.E[1]; back = ss(.09, .17, y)
    def aim(X, u):
        a = np.tile(a0, (len(X), 1)); a[:, 0] *= sg; a[:, 1] = np.where(back > 0, a[:, 1] * (1 - back) + .55 * back, a[:, 1]); a[:, 2] -= back * .7 * u
        if c.get("up"): a[:, 2] += (1 - u) * .7 - u * .5; a[:, 1] -= (1 - u) * .45
        if c.get("both"): a[:, 2] -= 1.9 * u ** .8
        w = th * c["messy"]; cs, sn = np.cos(w), np.sin(w); return np.stack([a[:, 0] * cs - a[:, 1] * sn, a[:, 0] * sn + a[:, 1] * cs, a[:, 2]], 1)
    front = ss(.03, -.02, y); L = (c["side"] * 1.6 * (1 - t) + c["top"] * t * (.50 + .50 * ss(hi - .02, hi + .24, s.polar(P)[1]))) * (.80 + .32 * rng.random(len(P))) * (1 + .18 * front) * (1 - .35 * back); l0, l1 = c["lift"]; A = grow(s, P, N, L, 9, aim, lambda u: l0 + (l1 - l0) * u ** .7, c["floor"] * (.25 + .75 * rng.random(len(P)) ** .7) * t + .0008, rng, .10 + .10 * c["messy"], c.get("ceil", 9.0)); A = clump(A, *c["clump"], rng)
    P, N = s.roots(n_side, rng, lambda q: 1 - .9 * topness(q)); z = s.polar(P)[1]; g = ss(lo, hi, z); L = (.0003 + (c["side"] - .0003) * g ** 1.5) * (.8 + .4 * rng.random(len(P))); down = lambda X, u: np.stack([0 * X[:, 0], .35 + 0 * X[:, 0], -1 + 0 * X[:, 0]], 1); B = grow(s, P, N, L, 4, down, lambda u: .62 - .15 * u, .0002, rng, .22)
    return [(A, radius), (B, radius * .8)]


def shade_m(s, cut, P):
    """How dark the scalp looks between the hairs of a fade, 0..1."""
    lo, hi = CUTS[cut]["fade"]; z = s.polar(P)[1]; return ss(-.004, .010, s.inside(P)) * (.10 + .80 * ss(lo, hi - .08, z))


STYLES = {  # women: length from the root, parting, how far the front falls forward of the ear, short front hair
    "long": dict(length=.50, part=.006, front=67), "long_side": dict(length=.54, part=.032, front=76), "tucked": dict(length=.46, part=-.010, front=104), "bangs": dict(length=.48, part=.0, front=74, bangs=.068),
    "bob": dict(length=.245, part=-.024, front=70, curl=.35), "shoulder": dict(length=.335, part=.020, front=74, curl=.15), "pony": dict(length=.36, part=.0, front=110, tie=(.158, .030)),
}


def guides_f(s, style, rng, n=460, K=24, body=None):
    """Leading hairs combed over the skull from the parting, then hanging. Returns points and how many of each lie on the head.
    body: vertices and normals of the trunk, so that hair starts on the shoulders and not inside them."""
    c = STYLES[style]; tree = cKDTree(body[0]) if body is not None else None; P, N = s.roots(6000, rng); i = [0]; d = np.full(len(P), 9.)
    for _ in range(min(n, len(P)) - 1): d = np.minimum(d, ((P - P[i[-1]]) ** 2).sum(1)); i.append(int(d.argmax()))
    P, N = P[i], N[i]; n = len(P); L = np.full(n, c["length"]) * (.97 + .06 * rng.random(n)); tie = c.get("tie"); x = P[:, 0] - s.E[0]; y = P[:, 1] - s.E[1]; sg = np.where(x > c["part"] * ss(.16, .06, y), 1., -1.); th0, _ = s.polar(P); th0 = np.where(np.sign(x) == sg, th0, -th0); drop = np.interp(th0, [-60, 0, 45, 60, 90, 130, 180], [c["front"] - 8, c["front"] - 4, c["front"], c["front"] + 10, 104, 140, 174]) + rng.normal(0, 3, n)
    G = np.empty((n, K, 3)); G[:, 0] = P; seg = L / (K - 1); on = np.ones(n, int); alive = np.ones(n, bool)
    part = np.where(drop < 96, np.minimum(drop, c["front"] + 6), np.maximum(drop, 131))                      # below the ear it parts at the shoulder: to the front or down the back, never over the arm
    q = np.maximum(drop, 96); q = np.radians(q + (np.interp(y - s.ear[1], [-.08, -.03, .02, .06], [96, 108, 142, 174]) - q) * ss(.80, .95, (P[:, 2] - s.E[2]) / s.hh)); away = np.stack([np.sin(q) * sg, -np.cos(q), 0 * q], 1)          # each hair sets out in the direction where it will hang; along the parting they fan out from sideways to backwards
    if tie is not None:
        T_ = s.E + V(0, tie[0], tie[1]); G = np.empty((n, K, 3)); G[:, 0] = P
        for k in range(1, K): u = k / (K - 1); q = G[:, k - 1]; d = T_ - q; r = np.linalg.norm(d, axis=1, keepdims=True); q = q + d / r * r / (K - k); h, M, _ = s.height(q); fl = .004 + .007 * min(1, 3 * u) * (1 - .3 * u); G[:, k] = q + M * np.maximum(fl - h, 0)[:, None] * (1 if k < K - 1 else 0)
        return G, np.full(n, K), None
    for k in range(1, K):
        q = G[:, k - 1]; h, M, _ = s.height(q); d = q - s.E; th = np.degrees(np.arctan2(d[:, 0] * sg, -(d[:, 1] - s.ear[1] + .012))); around = np.stack([-d[:, 1] + s.ear[1] - .012, d[:, 0], 0 * h], 1) * sg[:, None]; around /= np.linalg.norm(around, axis=1, keepdims=True) + 1e-9; w = np.clip((drop - th) / 24, -.6, 1); z = d[:, 2] / s.hh; steep = ss(.95, .1, z)
        a = around * (w * (1.15 - .75 * steep))[:, None] + V(0, 0, -1) * (.35 + .9 * steep)[:, None] + away * (.9 * (1 - steep))[:, None]; a = a - (a * M).sum(1, keepdims=True) * M * (alive * 1.0)[:, None]; a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; a = np.where(alive[:, None], a, V(0, 0, -1)) + around * (np.clip((part - th) / 20, -1, 1) * ss(-.055, -.115, d[:, 2]) * 1.2)[:, None]; a[:, 0] -= np.sign(d[:, 0]) * np.where(alive, 0, np.clip((np.abs(d[:, 0]) - .092) / .03, 0, 1) * .8); a /= np.linalg.norm(a, axis=1, keepdims=True); q = q + a * seg[:, None]; h, M, dd = s.height(q); fl = .0030 + .0070 * np.clip(k * seg / .11, 0, 1); q = q + M * np.where(dd < .035, np.maximum(fl - h, 0), 0)[:, None]
        if tree is not None:
            for _ in range(3): d, j = tree.query(q); h = ((q - body[0][j]) * body[1][j]).sum(1); q = q + body[1][j] * np.where((d < .09) & ~alive, np.maximum(.020 - h, 0), 0)[:, None]; e = q - G[:, k - 1]; q = G[:, k - 1] + e / (np.linalg.norm(e, axis=1, keepdims=True) + 1e-9) * seg[:, None]
        G[:, k] = q
        alive &= ~((z < -.12) | (np.abs(M[:, 2]) < .12) & (z < .15)); on = np.where(alive, k + 1, on)
    h, _, _ = s.height(G.reshape(-1, 3)); k = ~((h.reshape(n, K) > .024) & (G[..., 2] - s.E[2] > .03)).any(1); d = G - s.E; k &= ~((np.abs(d[..., 0]) < .040) & (d[..., 1] < .05) & (d[..., 2] < -.12)).any(1); G, on, L = G[k], on[k], L[k]          # none arches above the head or crosses the chest
    if c.get("curl"): u = np.linspace(0, 1, K); tip = ss(.62, 1, u)[None, :, None] ** 1.2 * c["curl"] * .05; ctr = np.r_[s.E[0], s.E[1] + s.ear[1] - .01]; d = ctr - G[:, :, :2]; d /= np.linalg.norm(d, axis=2, keepdims=True) + 1e-9; G[:, :, :2] += d * tip
    return G, on, L


def strands_f(s, style, G, rng, n=24000, spread=.0034, flyaway=.03):
    """Every hair as a mix of its three nearest guides plus its own small distance from them: (guide numbers, weights, offsets)."""
    c = STYLES[style]; m, K = G.shape[:2]; P, N = s.roots(n, rng); g0 = G[:, 0]; x = lambda q: q[:, 0] - s.E[0]; y = lambda q: q[:, 1] - s.E[1]; side = lambda q: np.where(x(q) > c["part"] * ss(.16, .06, y(q)), 1., -1.); w3 = np.c_[g0, side(g0) * .05]; d, i = cKDTree(w3).query(np.c_[P, side(P) * .05], 3); w = 1 / (d + .002) ** 1.5; far = np.linalg.norm(G[i][:, :, [K // 2, K - 1]] - G[i[:, 0]][:, None][:, :, [K // 2, K - 1]], axis=3).max(2); w = np.where(far > .055, 0, w); w /= w.sum(1, keepdims=True); u = np.linspace(0, 1, K); root = P - (g0[i] * w[:, :, None]).sum(1)
    lock = rng.choice(len(P), len(P) // 55, replace=False); _, j = cKDTree(P[lock]).query(P); J = rng.normal(0, 1, (len(P), 3)); JL = rng.normal(0, 1, (len(lock), 3))[j]; a = spread * (.25 + 1.0 * ss(0, .5, u)); o = root[:, None] * (1 - ss(0, .30, u))[None, :, None] + (JL * .75)[:, None] * a[None, :, None] + J[:, None] * (a * (.62 - .34 * ss(.3, 1, u)))[None, :, None]; ph = rng.random((len(P), 1)) * 6.28; fr = .0006 * np.stack([np.sin(u[None] * 21 + ph), np.cos(u[None] * 17 + ph * 1.7), 0 * u[None] + 0 * ph], 2); o = o + fr * u[None, :, None]
    f = rng.random(len(P)) < flyaway; W = np.cumsum(rng.normal(0, .0045, (f.sum(), K, 3)), 1) * u[None, :, None]; W[..., 2] = np.abs(W[..., 2]) * .6; o[f] += W; return i, w, o


def clear_face(s, G, a, part=0.0):
    """Moves locks of long hair (points around the head joint a, in head axes) sideways where they would cross the face or hang in front of the throat."""
    d = G + a - s.E; sg = np.where(d[:, 0, 0] > part, 1.0, -1.0)[:, None]; x, y, z = d[..., 0] * sg, d[..., 1], d[..., 2]; need = np.interp(z, [-.37, -.33, -.14, -.10, .015, .045], [0, .050, .048, .064, .062, 0]) * ss(.075, .050, y + .020 * ss(-.14, -.10, z)); dx = np.maximum(need - x, 0); k = np.array([.1, .25, .3, .25, .1]); q = np.pad(dx, ((0, 0), (2, 2)), mode="edge"); dx = np.maximum(dx, sum(k[j] * q[:, j:j + dx.shape[1]] for j in range(5))); dx[:, :2] = 0; G = G.copy(); G[..., 0] += sg * dx; return G


def mix(G, i, w, o): return (G[i] * w[:, :, None, None]).sum(1) + o


def bangs_f(s, L, rng, n=1500):
    """See-through fringe over the forehead."""
    P, N = s.roots(n * 3, rng, lambda q: ((np.abs(q[:, 0] - s.E[0]) < .040) & (q[:, 1] - s.E[1] < .035) & (s.polar(q)[1] > .55)) * 1.0 + 1e-9); P, N = P[:n], N[:n]; x = P[:, 0] - s.E[0]; aim = lambda X, u: np.stack([x * 7 * (.4 + u), 0 * x - 1.0 + .7 * u, 0 * x - .35 - 1.5 * u], 1); A = grow(s, P, N, L * (.86 + .2 * rng.random(len(P))) * (1 + 6 * np.abs(x)), 10, aim, lambda u: .55 * (1 - u) ** 2, .0045, rng, .07); return clump(A, 26, .72, rng)


# ---- face details in the rest pose
def card(n, side):
    """Lash strip of the base mesh as triangles with its own coordinates: u along the lid, v from the root (0) to the tip (1)."""
    B = base(); q = B.q[B.group(n)]; uv = B.uv[B.quv[B.group(n)]]; return np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]], np.r_[uv[:, [0, 1, 2]], uv[:, [0, 2, 3]]]


def lashes(p, rng, upper=95, lower=0, long=1.0, thick=.00011):
    """Fine upper lashes; the lower ones are so thin that they are left out or only hinted at."""
    P, W = [], []
    for sd in "lr":
        e = p.v[p.B.joints[f"eye.{sd.upper()}____head"]].mean(0)
        for nm, n, l in ((f"helper-{sd}-eyelashes-2", upper, .0078 * long), (f"helper-{sd}-eyelashes-1", lower, .0024)):
            if not n: continue
            T, _ = card(nm, sd); u = np.unique(T); c = p.v[u]; r = np.linalg.norm(c - e, axis=1); x = c[:, 0] - e[0]; k = np.linspace(x.min() + .0012, x.max() - .0022, 15); root, tip = [], []
            for a in k: w = np.exp(-((x - a) / .0016) ** 2); near = w * (r < np.average(r, weights=w)); far = w * (r > np.average(r, weights=w)); root.append((c * near[:, None]).sum(0) / near.sum()); tip.append((c * far[:, None]).sum(0) / far.sum())
            root, tip = np.array(root), np.array(tip); up = 1 if nm.endswith("2") else -1; t = np.sort(rng.random(n)); a = np.stack([np.interp(t, np.linspace(0, 1, 15), root[:, j]) for j in range(3)], 1); d = np.stack([np.interp(t, np.linspace(0, 1, 15), (tip - root)[:, j]) for j in range(3)], 1); d /= np.linalg.norm(d, axis=1, keepdims=True); sx = np.sign(e[0]); d = d + V(1, 0, 0) * ((t if sx > 0 else 1 - t)[:, None] - .45) * .8 * sx + rng.normal(0, .10, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
            ll = l * (.75 + .4 * rng.random(n)) * (.65 + .5 * np.sin(np.pi * np.clip(t * .9 + .08, 0, 1))); s = np.linspace(0, 1, 5)[None, :, None]; a = a - d * .0010; q = a[:, None] + d[:, None] * ll[:, None, None] * s + V(0, 0, up) * ll[:, None, None] * .42 * s ** 2; P.append(q); W.append(np.full(n, thick if up > 0 else thick * .6))
    P = np.concatenate(P); v, f = strips(P, np.concatenate(W)[:, None, None]); return v, f, np.repeat(np.arange(len(P)) * 10, 10)


def brows(p, scalp, kind, rng, n=330, dark=1.0, long=.0072):
    d = json.load(open(source(f"brow{kind:03d}.json"))); ref = np.array(d["ref_vIdxs"]).reshape(-1, 3); w = np.array(d["weights"], float).reshape(-1, 3); v = (p.v[ref] * w[:, :, None]).sum(1); from people_body import faces_v3
    q, uq, _ = faces_v3(d["faces"]); T = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; U = np.array(d["uvs"][0]).reshape(-1, 2)[np.r_[uq[:, [0, 1, 2]], uq[:, [0, 2, 3]]]]; al = np.asarray(Image.open(source(f"textures/eyebrows-eyebrow{kind:03d}.webp")).convert("RGBA").filter(ImageFilter.GaussianBlur(1.5)), float)[..., 3] / 255; a, b, c = (v[T[:, k]] for k in range(3)); ar = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    t = rng.choice(len(T), n * 14, p=ar / ar.sum()); r = np.sqrt(rng.random(len(t))); s_ = rng.random(len(t)); W = np.stack([1 - r, r * (1 - s_), r * s_], 1); P = (v[T[t]] * W[:, :, None]).sum(1); uv = (U[t] * W[:, :, None]).sum(1); H, Wd = al.shape; k = rng.random(len(t)) < al[np.clip(((1 - uv[:, 1]) * H).astype(int), 0, H - 1), np.clip((uv[:, 0] * Wd).astype(int), 0, Wd - 1)] ** 1.3 * 1.1; P = P[k][:2 * n]; sg = np.sign(P[:, 0] - scalp.E[0]); x = np.abs(P[:, 0] - scalp.E[0]); lo, hi = np.percentile(x, (2, 98)); u = np.clip((x - lo) / (hi - lo), 0, 1); mid = np.poly1d(np.polyfit(u, P[:, 2], 3))(u); off = (P[:, 2] - mid) / .004
    an = np.radians(np.interp(u, [0, .12, .35, .65, 1], [72, 52, 28, 6, -16]) - off * 14 + rng.normal(0, 8, len(P))); _, i = scalp.tree.query(P); N = scalp.N[i]; P = scalp.V[i] + (P - scalp.V[i]) - ((P - scalp.V[i]) * N).sum(1, keepdims=True) * N; d = np.stack([np.cos(an) * sg, 0 * an, np.sin(an)], 1); d = d - (d * N).sum(1, keepdims=True) * N; d /= np.linalg.norm(d, axis=1, keepdims=True); ll = long * (.75 + .4 * rng.random(len(P))) * np.interp(u, [0, .2, 1], [.75, 1, .8]); s = np.linspace(0, 1, 4)[None, :, None]
    Q = P[:, None] + d[:, None] * ll[:, None, None] * s + N[:, None] * (.0002 + .0011 * np.sin(np.pi * s * .75)); v, f = strips(Q, .00013 * dark, N); return v, f, np.repeat(np.arange(len(Q)) * 8, 8)


def eyeball(R, cornea=False, n=30, m=48, rings=None):
    """Eye looking along -y. Polar coordinates in uv: (angle from the axis / 180, turn)."""
    a = np.array(rings) if rings else np.concatenate([[0, .06, .11, .145, .165, .185, .21], np.linspace(.25, .50, 8), np.linspace(.56, .85, 5), np.linspace(1.0, 2.2, n - 20)]); al = .50; v, uv = [], []; n = len(a)          # the iris ends at half a radian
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
        low = np.stack([mid + side * hw * end * .97, y, np.full(m, .0)], 1); vamp = .74; tv = np.minimum(tt, vamp); q = tt > vamp; top_z = np.interp(tt, [0, .06, .22, .5, vamp, 1], [.052, .048, .034, .030, .036, .036]); top = np.stack([np.interp(tv, tt[:m // 2], mid[:m // 2]) + side * np.interp(tv, tt[:m // 2 + 1], (hw * end)[:m // 2 + 1]) * np.where(q, np.clip(1 - (tt - vamp) / (1 - vamp), 0, 1) ** .55, 1) * .93, y0 + .003 - tv * (Lf + .011) - np.where(q, 0, 0), top_z + np.where(q, .012 * (1 - np.abs(side * np.clip(1 - (tt - vamp) / (1 - vamp), 0, 1) ** .55) ** 2), 0)], 1)
        u = np.linspace(0, 1, 11)[:, None, None]; bow = low[None] * (1 - u) + top[None] * u; H = (top[:, 2] - low[:, 2])[None, :, None]; bow = bow + (low - low.mean(0))[None] * V(1, .6, 0) * (np.sin(np.pi * u ** .8) * .085); toe = .021 * np.sqrt(np.clip(1 - (1 - np.minimum(u / .30, 1)) ** 2, 0, 1)) + (H - .021) * ss(.08, 1, u); bow[:, :, 2] = np.where(q[None], toe[:, :, 0], (H * np.sin(u * np.pi / 2) ** .85)[:, :, 0])
        inn = top + (mid.mean() - top[:, :1]) * V(.06, 0, 0); rows = np.concatenate([(low * V(1, 1, 0) + V(0, 0, -sole))[None], (low + V(0, 0, -.0012))[None], bow, (top + V(0, 0, -.010) + (np.c_[mid, y, 0 * y] - top) * V(.05, .02, 0))[None]]); rows[:, :, 2] += .0005; n = len(rows); i = np.arange((n - 1) * m).reshape(n - 1, m); j = np.roll(i, -1, 1); f = np.stack([i, j, j + m, i + m], 2).reshape(-1, 4); v = rows.reshape(-1, 3); ctr = np.array([[mid.mean(), y.mean(), -sole + .0005]]); cap = np.stack([np.arange(m), np.roll(np.arange(m), -1), np.full(m, len(v)), np.full(m, len(v))], 1)
        if sg < 0: f = f[:, ::-1]
        v = np.r_[v, ctr]; f = np.r_[f, cap[:, [1, 0, 2, 3]] if sg > 0 else cap]; t = ss(r.bn["toe1-1.L"][0][1] + .012, r.bn["toe1-1.L"][0][1] - .030, v[:, 1]); parts.append((v, f + o, np.stack([np.full(len(v), k[f"foot.{sd}"]), np.full(len(v), k[f"toe1-1.{sd}"])], 1), np.stack([1 - t, t], 1), np.repeat(np.arange(n), m)[:len(v) - 1])); o += len(v)
        d = p.v; hide = p.part["foot"] & (np.sign(d[:, 0]) == sg) & ((d[:, 2] < np.interp((y0 - d[:, 1]) / Lf, [0, .06, .22, .5, vamp - .03, vamp + .02, 1], [.044, .040, .026, .022, .024, .2, .2])) | ((y0 - d[:, 1]) / Lf > vamp + .01)); cover.append(hide)
    v = np.concatenate([q[0] for q in parts]); f = np.concatenate([q[1] for q in parts]); return v, f, v[:, :2] * 8, f, np.concatenate([q[2] for q in parts]), np.concatenate([q[3] for q in parts]), cover[0] | cover[1]


# ---- small parts of the uniform, laid out on the flat pattern and carried by the simulated cloth
class Trim:
    """Collects solid bits: vertices as functions of the moment, faces, uv and material names."""
    def __init__(s): s.items = []
    def add(s, mat, at, faces, uv=None): s.items.append((mat, at, np.asarray(faces), uv))


def on_pattern(g, panel, pts):
    """Triangles and barycentric weights of points given on the flat pattern of one panel (nearest triangle for points past the edge)."""
    k = np.where(g["tp"] == g["names"].index(panel))[0]; R = g["rest"][k]; o = np.zeros((len(k) * 3, 3)); o[:, :2] = R.reshape(-1, 2); T = np.arange(len(k) * 3).reshape(-1, 3); q = np.c_[pts, np.zeros(len(pts))]; a, b, c = R[:, 0], R[:, 1], R[:, 2]; _, i = cKDTree(R.mean(1)).query(pts, 12); best = np.full(len(pts), 9.); t = np.zeros(len(pts), int); w = np.zeros((len(pts), 3))
    for j in range(i.shape[1]):
        n = i[:, j]; v0, v1, v2 = b[n] - a[n], c[n] - a[n], pts - a[n]; d = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]; u = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / d; v = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / d; l = np.stack([1 - u - v, u, v], 1); e = -l.min(1); m = e < best; best = np.where(m, e, best); t = np.where(m, n, t); w = np.where(m[:, None], l, w)
    return g["T"][k[t]], w


def patch(g, name, panel, X, Y, lift, soft=0, rim=True, mirror=False):
    """A piece of cloth on top of a garment: grid of pattern points raised by lift, with its edge turned down. Returns (function of the cloth, faces, uv)."""
    ny, nx = X.shape; P = np.stack([X.ravel(), Y.ravel()], 1); T, W = on_pattern(g, panel, P) if isinstance(panel, str) else panel; up = np.full((ny, nx), lift)
    if rim: up[[0, -1]] = lift * .1; up[:, [0, -1]] = lift * .1
    up = up.ravel()[:, None]; i = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel(); f = np.stack([i, i + 1, i + nx + 1, i + nx], 1)
    def at(m):
        x = m.cloth[name]; n = m.normal(name); p = (x[T] * W[:, :, None]).sum(1); q = (n[T] * W[:, :, None]).sum(1); q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-9; p = p + q * up
        for _ in range(soft): c = p.reshape(ny, nx, 3); c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4; c[:, 1:-1] = (c[:, :-2] + 2 * c[:, 1:-1] + c[:, 2:]) / 4; p = c.reshape(-1, 3)
        return p
    return at, f, P


def disc(g, name, panel, xy, r, h, seg=12):
    """Button: a small dish set on the cloth."""
    T, W = on_pattern(g, panel, np.array([xy])); a = np.linspace(0, 2 * np.pi, seg, endpoint=False); prof = [(1, 0), (1, .7), (.86, 1), (.62, .72), (0, .70)]; v = np.array([(r * q * math.cos(t), r * q * math.sin(t), h * z) for q, z in prof for t in a]); i = np.arange((len(prof) - 1) * seg).reshape(-1, seg); j = np.roll(i, -1, 1); f = np.stack([i, j, j + seg, i + seg], 2).reshape(-1, 4)
    def at(m): x, n = m.cloth[name], m.normal(name); c = (x[T] * W[:, :, None]).sum(1)[0]; z = n_((n[T] * W[:, :, None]).sum(1)[0]); u = n_(np.cross(V(0, 0, 1), z)); return c + v @ np.stack([u, np.cross(z, u), z])
    return at, f


def box_mesh(w, h, d, r=.0, seg=3):
    """Upright box with rounded outline, centred, thin along y."""
    a = []
    for cx, cz, t0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)): a += [(cx + r * math.cos(math.radians(t0 + 90 * i / seg)), cz + r * math.sin(math.radians(t0 + 90 * i / seg))) for i in range(seg + 1)]
    n = len(a); a = np.array(a); b = min(r, d) * .35; rows = [(a * (1 - 2 * b / max(w, h)), -d / 2), (a, -d / 2 + b), (a, d / 2 - b), (a * (1 - 2 * b / max(w, h)), d / 2)]; v = np.array([(x, y, z) for q, y in rows for x, z in q] + [(0, -d / 2, 0), (0, d / 2, 0)]); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)]; f += [(j, 4 * n, 4 * n, (j + 1) % n) for j in range(n)] + [(3 * n + (j + 1) % n, 4 * n + 1, 4 * n + 1, 3 * n + j) for j in range(n)]; return v, np.array(f)


def ribbon(m, P, w, th, flat=None):
    """Band with rounded edges along the points P (k, 3) with normals flat."""
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; n = flat - (flat * t).sum(1, keepdims=True) * t; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; s = np.cross(t, n); w = np.broadcast_to(w, len(P))[:, None] / 2; return np.stack([P - s * w, P - s * w * .96 + n * th, P + s * w * .96 + n * th, P + s * w], 1).reshape(-1, 3)


def band_faces(k): i = (np.arange(k - 1)[:, None] * 4 + np.arange(3)[None]).ravel(); return np.stack([i, i + 1, i + 5, i + 4], 1)


def polo_trim(D, T, name="shirt"):
    """Placket, buttons, chest pocket with its dark edge."""
    g = D.g[name]; i = g["info"]; top, bot = -i["neck_d"] - i["slit"] + .006, -i["long"] + .001; ys = np.arange(top, bot, -.008); X, Y = np.meshgrid([.0, .004, .010, .0145, .0155], ys); T.add("shirt_plain", *patch(g, name, "front_L", X, Y, .0011)); T.add("shirt_plain", *patch(g, name, "front_R", -X[:, ::-1], Y, .0011))
    for k in range(6): T.add("button", *disc(g, name, "front_L" if k % 2 else "front_R", (.0004 if k % 2 else -.0004, top - .012 - k * .088), .0052, .0024))
    x0, y0, w, h = .040, -.190, .105, .125; xs, ys = np.linspace(x0, x0 + w, 14), np.linspace(y0, y0 - h, 17); X, Y = np.meshgrid(xs, ys); Y = np.where(np.arange(17)[:, None] == 16, Y + .010 * np.abs(np.linspace(-1, 1, 14))[None], Y); T.add("shirt_plain", *patch(g, name, "front_L", X, Y, .0010)); X, Y = np.meshgrid(xs, y0 + np.array([.0012, .0004, -.0022, -.0030])); T.add("navy", *patch(g, name, "front_L", X, Y, .0017))


def blouse_trim(D, T, name="blouse"):
    """Necktie with its knot, and the front fly."""
    g = D.g[name]; i = g["info"]; top, bot = -i["neck_d"] - .010, -i["long"] - .004; k = 34; ys = np.linspace(top - .016, bot, k); w = np.interp(ys, [bot, bot + .034, bot + .036, top], [.0, .033, .033, .0125]); w = np.maximum(w, .0006); u = np.linspace(-1, 1, 9); X, Y = u[None] * w[:, None], np.repeat(ys[:, None], 9, 1); P = np.stack([X.ravel(), Y.ravel()], 1); L = P[:, 0] >= 0; T0 = np.zeros((len(P), 3), int); W0 = np.zeros((len(P), 3))
    for pan, m in (("front_L", L), ("front_R", ~L)): T0[m], W0[m] = on_pattern(g, pan, np.c_[P[m, 0], np.maximum(P[m, 1], -i["long"] + .001)])
    below = np.minimum(P[:, 1] + i["long"] - .001, 0); at0, f, _ = patch(g, name, (T0, W0), X, Y, .0062, soft=10, rim=True); T.add("tie", lambda m: at0(m) + np.c_[0 * below, 0 * below, below], f, P)
    a = np.linspace(0, 2 * np.pi, 14, endpoint=False); prof = [(.0068, .014), (.0125, .011), (.0135, .004), (.0115, -.006), (.0088, -.012), (.0060, -.014)]; v = np.array([(r * math.cos(t), -.0085 * r / .0135 * math.sin(t) - .002, z) for r, z in prof for t in a]); q = np.arange((len(prof) - 1) * 14).reshape(-1, 14); j = np.roll(q, -1, 1); fk = np.stack([q, q + 14, j + 14, j], 2).reshape(-1, 4); Tk, Wk = on_pattern(g, "front_L", np.array([[.001, top - .012]]))
    def knot(m): x, n = m.cloth[name], m.normal(name); c = (x[Tk] * Wk[:, :, None]).sum(1)[0]; z = n_((n[Tk] * Wk[:, :, None]).sum(1)[0] * V(1, 1, .4)); s = n_(np.cross(V(0, 0, 1), -z)); return c + z * .011 + v @ np.stack([s, -z, np.cross(s, -z) * -1 if np.cross(s, -z)[2] < 0 else np.cross(s, -z)])
    T.add("tie", knot, fk, v[:, [0, 2]])


def lanyard(D, T, name, colour="lanyard"):
    """Printed ribbon round the neck with an ID card, resting on the chest."""
    g = D.g[name]; i = g["info"]; k = 30; low = -.40 if D.p.sex == "m" else -.355; parts = []; x0, n0 = D.state[0][D.C.parts[name]], None; n0 = vnormals(x0, g["T"]); tree = cKDTree(x0[g["panel"] == g["names"].index("collar")])
    for sd, sg in (("L", 1), ("R", -1)):
        run = lambda y: on_pattern(g, f"front_{sd}", (lambda x: np.stack([np.where(np.abs(x) < .0005, .0005 * sg, x), y], 1))(np.interp(y, [low, -i["neck_d"] - .06, -.04, -.012], [.004, .040, .074, .080]) * sg))
        y = np.linspace(-.012, low, 160); Tr, W = run(y); q = (x0[Tr] * W[:, :, None]).sum(1) + (n0[Tr] * W[:, :, None]).sum(1) * .004; hid = np.where(tree.query(q)[0] < .0062)[0]; a = y[max(0, hid[-1] - 2)] if len(hid) else y[0]; parts.append(run(np.linspace(a, low, k)))      # nobody sees the part under the collar
    lift = np.interp(np.arange(k), [0, 2, 6], [.0012, .0022, .0042])[:, None]
    def path(m, j):
        x, n = m.cloth[name], m.normal(name); Tr, W = parts[j]; p = (x[Tr] * W[:, :, None]).sum(1); q = (n[Tr] * W[:, :, None]).sum(1)
        for _ in range(14): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4; q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        q /= np.linalg.norm(q, axis=1, keepdims=True); return p + q * lift, q
    for j in (0, 1): T.add(colour, lambda m, j=j: ribbon(m, *(lambda a: (a[0], .015, .0011, a[1]))(path(m, j))), band_faces(k), np.stack([np.tile([0, .1, .9, 1], k), np.repeat(np.linspace(0, 20, k), 4)], 1))
    v, f = box_mesh(.058, .090, .0022, .004); c, fc = box_mesh(.012, .022, .005, .003)
    under = [on_pattern(g, f"front_{sd}", np.array([[sg * .026, low - q] for q in (.015, .045, .075, .108)])) for sd, sg in (("L", 1), ("R", -1))]
    def frame_(m):                                          # the card hangs from the ribbon and rests on the outermost points of the shirt below
        (a, n), (b, _) = path(m, 0), path(m, 1); o = (a[-1] + b[-1]) / 2; y = n_(n[-1] * V(1, 1, 0)); x = m.cloth[name]; P = np.concatenate([(x[t] * w[:, :, None]).sum(1) for t, w in under]) - o; t = float(np.clip(np.arctan2(P @ y + .0055, np.maximum(-P[:, 2], .01)).max(), -.05, .5)); z = V(0, 0, 1) * math.cos(t) - y * math.sin(t); s = n_(np.cross(z, -y)); s = s if s[0] > 0 else -s; return o, np.stack([s, -n_(y * math.cos(t) + V(0, 0, 1) * math.sin(t)), z])
    T.add("card", lambda m: (lambda o, F: o + (v + V(0, -.0012, -.064)) @ F)(*frame_(m)), f, np.c_[v[:, 0] / .058 + .5, v[:, 2] / .090 + .5]); T.add("steel", lambda m: (lambda o, F: o + (c + V(0, 0, -.012)) @ F)(*frame_(m)), fc)


def watch(D, T, sd="L"):
    """Wristwatch on a dark strap."""
    r = D.p.rig; w, e = r.bn[f"wrist.{sd}"][0], r.bn[f"lowerarm01.{sd}"][0]; ax = n_(w - e); c = w - ax * .022; v = D.p.v; near = v[(D.p.part["arm"] | D.p.part["hand"]) & (np.abs((v - c) @ ax) < .012) & (np.linalg.norm(v - c, axis=1) < .06)]; a1 = n_(np.cross(ax, V(0, 0, 1))); a2 = np.cross(ax, a1); q = near - near.mean(0); ra, rb = np.percentile(np.abs(q @ a1), 96) + .002, np.percentile(np.abs(q @ a2), 96) + .002; o = near.mean(0); t = np.linspace(0, 2 * np.pi, 28, endpoint=False); rows = [(-.009, 0), (-.0085, .0018), (.0085, .0018), (.009, 0)]; vs = np.array([o + ax * z + a1 * (ra + d) * math.cos(b) + a2 * (rb + d) * math.sin(b) for z, d in rows for b in t]); i = np.arange(3 * 28).reshape(3, 28); j = np.roll(i, -1, 1); f = np.stack([i, j, j + 28, i + 28], 2).reshape(-1, 4)
    up = n_(a2 * np.sign((a2 @ (r.bn[f"finger3-1.{sd}"][0] - r.bn[f"wrist.{sd}"][0])) or 1)); face = a2 if (np.cross(ax, V(0, 0, 1)) @ a2) else a2; _, _, pn = __import__("people_body").Poser(r).palm(sd); face = -(pn - (pn @ ax) * ax); face = n_(face); s = np.cross(ax, face); cy = [(0, .0), (.0165, .0), (.0165, .0065), (.0145, .0078), (0, .0078)]; vd = np.array([o + face * ((ra + rb) / 2 - .001 + h) + (ax * math.cos(b) + s * math.sin(b)) * max(rr, 1e-5) for rr, h in cy for b in t]); i = np.arange(4 * 28).reshape(4, 28); j = np.roll(i, -1, 1); fd = np.stack([i, i + 28, j + 28, j], 2).reshape(-1, 4); k = r.ix[f"lowerarm02.{sd}"]; wi = np.full((len(vs), 1), k); one = np.ones((len(vs), 1)); wd = np.full((len(vd), 1), k); od = np.ones((len(vd), 1)); T.add("strap", lambda m: r.skin(vs, m.G, wi, one), f); T.add("watch", lambda m: r.skin(vd, m.G, wd, od), fd)


def backpack(D, T, name, colour="bag_a", size=1.0):
    """School backpack on both shoulders. It hangs from the straps, so it follows the chest and the cloth under it."""
    p = D.p; r = p.rig; M = D.M; h = .42 * size; w = .29 * size; d = .145 * size; g = D.g[name]; n_u, n_v = 40, 30; back = M.hull(M.chest_z)[:, 1].max(); o = V(0, back + .022 + d / 2, M.sh[2] - .035 - h / 2); rng = np.random.default_rng(3)
    a = np.linspace(0, 2 * np.pi, n_u, endpoint=False); v = []
    for i in range(n_v):
        t = i / (n_v - 1); z = -h / 2 + h * t; taper = 1 - .16 * ss(.55, 1, t) - .05 * ss(.2, 0, t); cap = (1 - (2 * abs(t - .5)) ** 7) ** .5 if 0 < t < 1 else .02; bulge = 1 + .16 * ss(.05, .30, t) * ss(.62, .45, t)
        for b in a: c, s_ = math.cos(b), math.sin(b); q = 2 / 4.2; x = np.sign(c) * abs(c) ** q * w / 2 * taper * cap; y = np.sign(s_) * abs(s_) ** q * d / 2 * cap * (bulge if s_ > 0 else 1); v.append((x, y, z))
    v = np.array(v); nz = sum(np.sin(v @ rng.normal(0, k, 3) + rng.random() * 6) * m for k, m in ((18, .0016), (30, .0012), (44, .0010), (60, .0007))); v = v + (v / (np.linalg.norm(v * [1 / w, 1 / d, 1 / h], axis=1, keepdims=True) + 1e-6)) * [1 / w, 1 / d, 1 / h] * nz[:, None] * .12; i = np.arange((n_v - 1) * n_u).reshape(-1, n_u); j = np.roll(i, -1, 1); f = np.stack([i, j, j + n_u, i + n_u], 2).reshape(-1, 4)
    pv, pf = box_mesh(w * .74, h * .40, .045, .035, 6); pv = pv + V(0, d / 2 + .012, -h * .20); hv, hf = [], []
    for k in range(11): t = k / 10; hv += [(-.045 + .09 * t, -d * .10 + e, h / 2 - .006 + .032 * math.sin(math.pi * t) + q) for e, q in ((-.009, 0), (0, .004), (.009, 0), (0, -.004))]
    hf = [(4 * k + q, 4 * k + (q + 1) % 4, 4 * k + 4 + (q + 1) % 4, 4 * k + 4 + q) for k in range(10) for q in range(4)]; bone = "spine01"; pivot = V(0, back, M.sh[2] - .03)
    def place(m, x): G = m.G; R = G[0][r.ix[bone]]; lag = rot("x", 3.0 + 1.3 * m.bounce); return r.at(G, bone, pivot) + ((x + o - pivot) @ lag.T) @ R.T
    T.add(colour, lambda m: place(m, v), f, np.c_[np.tile(a, n_v) * .05, v[:, 2]]); T.add(colour, lambda m: place(m, pv), pf); T.add("bag_trim", lambda m: place(m, np.array(hv)), np.array(hf))
    for sd, sg in (("L", 1), ("R", -1)):                    # straps lie on the shirt from the shoulder seam to under the arm
        q = .088 if p.sex == "m" else .076; yf = np.linspace(-.020, -.215, 20); xf = np.interp(yf, [-.215, -.12, -.02], [q + .036, q + .004, q]) * sg; yb = np.linspace(-.13, -.022, 10); xb = np.interp(yb, [-.13, -.022], [q - .020, q]) * sg; A, B = on_pattern(g, "back", np.stack([xb, yb], 1)), on_pattern(g, f"front_{sd}", np.stack([xf, yf], 1))
        def strap(m, A=A, B=B, sg=sg):
            x, n = m.cloth[name], m.normal(name); P = np.r_[(x[A[0]] * A[1][:, :, None]).sum(1), (x[B[0]] * B[1][:, :, None]).sum(1)]; N = np.r_[(n[A[0]] * A[1][:, :, None]).sum(1), (n[B[0]] * B[1][:, :, None]).sum(1)]; top = place(m, V(sg * .055, -d / 2 + .004, h / 2 - .045)[None])[0]; low = place(m, V(sg * w * .40, -d / 2 + .012, -h / 2 + .05)[None])[0]; e = np.linspace(0, 1, 9)[1:, None]; end = P[-1]; side = end * (1 - e) + low * e + np.c_[sg * .055 * np.sin(np.pi * e), 0 * e, 0 * e]; P = np.r_[top[None], P, side]; N = np.r_[N[:1], N, np.tile(V(sg, -.25, 0), (8, 1)) * e + N[-1] * (1 - e)]
            for _ in range(8): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4; N[1:-1] = (N[:-2] + 2 * N[1:-1] + N[2:]) / 4
            N /= np.linalg.norm(N, axis=1, keepdims=True); wd = np.interp(np.arange(len(P)), [0, 26, 30, len(P)], [.052, .050, .024, .024]); return ribbon(m, P + N * .006, wd, np.interp(np.arange(len(P)), [0, 27, 31], [.009, .009, .002])[:, None], N)
        T.add("bag_trim" if colour != "bag_black" else colour, strap, band_faces(39))


def held(D, T, what, sd="R"):
    """Phone, bottle, books or umbrella fixed in the hand."""
    r = D.p.rig; from people_body import Poser; ax, side, pn = Poser(r).palm(sd); w = r.bn[f"wrist.{sd}"][0]; k3 = r.bn[f"finger3-1.{sd}"][0]; c = w + (k3 - w) * .92 + pn * .030; F = np.stack([side, pn, ax]); k = r.ix[f"wrist.{sd}"]; fix = lambda v: (np.full((len(v), 1), k), np.ones((len(v), 1)))
    def put(mat, v, f, M=np.eye(3), o=V(0, 0, 0), uv=None): x = c + (v @ M.T + o) @ F; i, q = fix(x); T.add(mat, lambda m: r.skin(x, m.G, i, q), f, uv)
    if what == "phone": v, f = box_mesh(.072, .150, .0085, .009, 5); put("phone", v, f, rot("x", 0), V(0, -.004, .035)); v, f = box_mesh(.067, .143, .0008, .007, 5); put("screen", v, f, o=V(0, .0046, .035), uv=np.c_[v[:, 0] / .067 + .5, v[:, 2] / .143 + .5])
    elif what == "bottle":
        a = np.linspace(0, 2 * np.pi, 24, endpoint=False); pr = [(.001, -.10), (.030, -.10), (.0325, -.092), (.0325, .055), (.030, .075), (.018, .092), (.018, .098)]; cap = [(.021, .094), (.0215, .118), (.019, .124), (.001, .124)]
        for mat, q in (("bottle", pr), ("bag_trim", cap)): v = np.array([(x * math.cos(t), x * math.sin(t), z) for x, z in q for t in a]); i = np.arange((len(q) - 1) * 24).reshape(-1, 24); j = np.roll(i, -1, 1); put(mat, v, np.stack([i, j, j + 24, i + 24], 2).reshape(-1, 4), rot("y", 90), V(0, .002, .0))


def books(D, T, name, sd="L"):
    """Two books and a folder held against the chest by the forearm."""
    r = D.p.rig; k = r.ix[f"lowerarm02.{sd}"]
    sets = ((.205, .270, .012, "folder", 0), (.170, .240, .022, "book_a", .018), (.150, .215, .016, "book_b", .038))
    def place(m, v): G = m.G; w = r.at(G, f"wrist.{sd}"); e = r.at(G, f"lowerarm01.{sd}"); ch = r.at(G, "spine02"); out = n_((w + e) / 2 * V(1, 1, 0) - ch * V(1, 1, 0)); up = V(0, 0, 1); s = np.cross(out, up); o = (w * .62 + e * .38) - out * .040 + V(0, 0, .055); return o + v @ np.stack([s, out, up])
    for w, h, d, mat, y in sets: v, f = box_mesh(w, h, d, .004, 2); v = v @ rot("y", 4 - 60 * y).T + V(0, -y, y * .4); T.add(mat, lambda m, v=v: place(m, v), f)


def umbrella(D, T, colour="umbrella_a", sd="R"):
    """Open umbrella: eight panels between ribs, held upright."""
    r = D.p.rig; k = r.ix[f"wrist.{sd}"]; n = 8; rad = .50; seg = 6; v, f = [], []; m_ = n * seg
    for i in range(9):
        t = i / 8; ph = t * 1.02
        for j in range(m_): a = 2 * np.pi * j / m_; u = abs(((j / seg) % 1) - .5) * 2; sag = (1 - u) * .030 * t ** 2; q = rad * math.sin(ph) / math.sin(1.02) * (1 - (1 - u) * .055 * t ** 2); v.append((q * math.cos(a), q * math.sin(a), .24 * math.cos(ph) / 1 - sag))
    f = [(i * m_ + j, i * m_ + (j + 1) % m_, (i + 1) * m_ + (j + 1) % m_, (i + 1) * m_ + j) for i in range(8) for j in range(m_)]; v = np.array(v) - V(0, 0, .24); a = np.linspace(0, 2 * np.pi, 8, endpoint=False); tube = lambda q0, q1, rr: (np.array([(rr * math.cos(t), rr * math.sin(t), z) for z in (q0, q1) for t in a]), np.array([(j, (j + 1) % 8, 8 + (j + 1) % 8, 8 + j) for j in range(8)]))
    def place(m, x): G = m.G; from people_body import Poser; ax, side, pn = Poser(r).palm(sd); w = r.bn[f"wrist.{sd}"][0]; k3 = r.bn[f"finger3-1.{sd}"][0]; c = r.at(G, f"wrist.{sd}", w + (k3 - w) * .95 + pn * .022); tilt = rot("x", 9) @ rot("y", -5 if sd == "R" else 5); return c + x @ tilt.T
    T.add(colour, lambda m: place(m, v + V(0, 0, .66)), np.array(f)); s, sf = tube(-.02, .70, .0055); T.add("steel", lambda m: place(m, s), sf); h, hf = tube(-.11, .03, .0125); T.add("bag_trim", lambda m: place(m, h), hf)


def glasses(D, T):
    """Thin dark frame with clear lenses, resting on the nose."""
    p = D.p; s = D.scalp; r = p.rig; E = s.E; v = p.v[p.part["head"]] - E; nose = v[(np.abs(v[:, 0]) < .004) & (np.abs(v[:, 2] + .004) < .006)][:, 1].min(); y = nose - .004; w, h, gap = .0245, .0195, .0095; k = 28; t = np.linspace(0, 2 * np.pi, k, endpoint=False); sq = lambda a: np.sign(a) * np.abs(a) ** (2 / 2.7); put = lambda x: (lambda m: r.at(m.G, "head", x))
    for sg in (1, -1):
        c = V(sg * (gap + w), y, -.004); curve = lambda q: .10 * (q[:, 0] - 0) ** 2 / .06; ring = np.stack([c[0] + w * sq(np.cos(t)), c[1] + 0 * t, c[2] + h * sq(np.sin(t))], 1); ring[:, 1] += 1.6 * ring[:, 0] ** 2; rows = []
        for a in np.linspace(0, 2 * np.pi, 8, endpoint=False): n = np.stack([np.cos(t), 0 * t, np.sin(t)], 1); rows.append(ring + n * .0013 * math.cos(a) + V(0, 1, 0) * .0016 * math.sin(a))
        rows = np.array(rows).transpose(1, 0, 2); i = np.arange(k * 8).reshape(k, 8); j = np.roll(i, -1, 0); f = np.stack([i, np.roll(i, -1, 1), np.roll(j, -1, 1), j], 2).reshape(-1, 4); T.add("strap", put(rows.reshape(-1, 3) + E), f); lens = np.r_[ring, [c + V(0, 1.6 * c[0] ** 2, 0)]]; T.add("lens", put(lens + E), np.stack([np.arange(k), np.roll(np.arange(k), -1), np.full(k, k), np.full(k, k)], 1))
        a, b = V(sg * (gap + 2 * w - .001), y + 1.6 * (gap + 2 * w) ** 2, .003), V(sg * (s.ear[0] - .010), s.ear[1] - .006, .012); e = V(sg * (s.ear[0] - .012), s.ear[1] + .022, -.012); P = np.array([a, a * .5 + b * .5 + V(sg * .004, 0, .001), b, e]); q = np.stack([P + V(0, 0, .0018), P + V(sg * .0011, 0, 0), P - V(0, 0, .0018), P - V(sg * .0011, 0, 0)], 1).reshape(-1, 3); T.add("strap", put(q + E), np.array([(4 * m + n, 4 * m + (n + 1) % 4, 4 * m + 4 + (n + 1) % 4, 4 * m + 4 + n) for m in range(3) for n in range(4)]))
    x = np.linspace(-gap - .001, gap + .001, 6); P = np.stack([x, y + 1.6 * x ** 2 - .0005, .002 + .0035 * (1 - (x / gap) ** 2)], 1); q = np.stack([P + V(0, 0, .0012), P + V(0, -.0012, 0), P - V(0, 0, .0012), P + V(0, .0012, 0)], 1).reshape(-1, 3); T.add("strap", put(q + E), np.array([(4 * m + n, 4 * m + (n + 1) % 4, 4 * m + 4 + (n + 1) % 4, 4 * m + 4 + n) for m in range(5) for n in range(4)]))

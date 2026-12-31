"""What makes the uniform look sewn: hems that are folded in, a collar with two layers, button band, pocket, tie, and the ribbon with the ID card.

Flat pieces are laid out on the pattern and carried by the simulated cloth. Tie, ribbon and card are simulated along with the clothes they lie on.
Every edge has normals of its own: cloth is thin, and an edge that shares its shading with the surface looks like clay.
"""
import json
import math

import numpy as np
from scipy.spatial import cKDTree

import people_look as L
from people_body import V, faces_v3, n_, source, ss
from people_cloth import nearest_on, vnormals

at_ = lambda x, T, W: (x[T] * W[:, :, None]).sum(1)          # points given by triangles and barycentric weights


class Trim(L.Trim):
    """Collects solid bits: material, points as a function of the moment, faces, uv, and distances to the nearest hem and seam where stitches are to be drawn."""
    def add(s, mat, at, faces, uv=None, lines=None): s.items.append((mat, at, np.asarray(faces), uv, lines))


def front(g, pts):
    """Places on the two halves of the front, divided at the middle."""
    T, W = np.zeros((len(pts), 3), int), np.zeros((len(pts), 3)); left = pts[:, 0] >= 0
    for pan, k in (("front_L", left), ("front_R", ~left)):
        if k.any(): T[k], W[k] = L.on_pattern(g, pan, pts[k])
    return T, W


# ---- edges
def lining(g, dist, deep=.021, t=.0009):
    """The turned-in side of hems, the second layer of the collar, and the narrow edge between outside and inside.
    Returns a function (points, normals) -> new points, triangles and quads into them, and the pattern corners whose colour they show."""
    T = g["T"]; n = len(g["x"]); d0 = dist.reshape(-1, 2)[:, 0]; pick = np.where((np.array(g["names"])[g["tp"]] == "collar") | (dist[:, :, 0].min(1) < deep))[0]; use, inv = np.unique(T[pick], return_inverse=True); inner = inv.reshape(-1, 3)[:, ::-1]; ci = (pick[:, None] * 3 + np.arange(3))[:, ::-1]
    c = np.arange(3 * len(T)).reshape(-1, 3); A, B = c.ravel(), c[:, [1, 2, 0]].ravel(); a, b = T.ravel()[A], T.ravel()[B]; _, first, cnt = np.unique(np.minimum(a, b) * n + np.maximum(a, b), return_index=True, return_counts=True); e = first[cnt == 1]; w = np.zeros(n, bool)
    for k, v in g["edges"].items(): w[v] |= k[1] == "waist"
    e = e[~(w[a[e]] & w[b[e]])]; A, B, a, b = A[e], B[e], a[e], b[e]; rv, ri = np.unique(np.r_[a, b], return_inverse=True); ia, ib = ri[:len(a)] + len(use), ri[len(a):] + len(use); k = len(rv)
    return lambda x, q: np.concatenate([x[use] - q[use] * t, x[rv], x[rv] - q[rv] * t]), inner, np.stack([ib, ia, ia + k, ib + k], 1), ci, np.stack([B, A, A, B], 1)


def applied(g, name, where, X, Y, lift, stitch=True):
    """A second layer of cloth sewn on top: a sheet `lift` metres above the garment (a number or one per point) and walls down to it. Returns (function of the moment, faces, uv, lines)."""
    ny, nx = X.shape; P = np.stack([X.ravel(), Y.ravel()], 1); T, W = front(g, P) if where == "front" else L.on_pattern(g, where, P); up = np.broadcast_to(lift, X.shape).ravel()[:, None]; I = np.arange(ny * nx).reshape(ny, nx); i, j = I[:-1, :-1].ravel(), I[1:, :-1].ravel(); f = [np.stack([i, j, j + 1, i + 1], 1)]; rim, o = [], ny * nx
    for e in (I[0, ::-1], I[:, 0], I[-1], I[::-1, -1]): k = len(e); rim.append(e); q = np.arange(k - 1) + o; f.append(np.stack([q, q + k, q + k + 1, q + 1], 1)); o += 2 * k
    def at(m): x, n = m.cloth[name], m.normal(name); p = at_(x, T, W); q = at_(n, T, W); q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-9; top = p + q * up; low = p - q * .0002; return np.concatenate([top] + [a for e in rim for a in (top[e], low[e])])
    a, b = np.minimum(X - X[:, :1], X[:, -1:] - X), np.minimum(Y[:1] - Y, Y - Y[-1:]); d = np.minimum(a, b).ravel(); d = np.concatenate([d] + [d[e] for e in rim for _ in (0, 1)]); return at, np.concatenate(f), np.concatenate([P] + [P[e] for e in rim for _ in (0, 1)]), np.c_[d if stitch else np.full(len(d), .5), np.full(len(d), .5)]


# ---- shirt
def polo(D, T, name="shirt"):
    """Button band with its free edge, buttons with four holes, and the chest pocket with a navy line along its mouth."""
    g = D.g[name]; i = g["info"]; top, bot = -i["neck_d"] - i["slit"] + .006, -i["long"] + .0006; xs = np.array([-.0160, -.0135, -.009, -.004, 0, .004, .009, .0135, .0160]); X, Y = np.meshgrid(xs, np.arange(top, bot - .003, -.0065)); Y = np.maximum(Y, bot); T.add("band", *applied(g, name, "front", X, Y, .0010))
    ys = np.arange(-i["neck_d"] - .004, top - .003, -.0065)          # above the first button both halves of the band go their own way
    for sg, pan in ((1, "front_L"), (-1, "front_R")): X, Y = np.meshgrid(np.array([.0004, .004, .009, .0135, .0160])[::sg] * sg, ys); T.add("band", *applied(g, name, pan, X, Y, .0010))
    for k in range(6):
        y = top - .010 - k * .084
        if y > bot + .05: at, f, uv = button(g, name, (0.0, y)); T.add("button", at, f, uv)
    x0, y0, w, h = .038, -.188, .105, .122; u, v = np.linspace(0, 1, 17), np.linspace(0, 1, 20); X = np.tile(x0 + w * u, (20, 1)); Y = y0 - h * np.tile(v[:, None], (1, 17)); cut = .016 * np.clip((np.abs(u - .5) - .28) / .22, 0, 1); Y = Y + cut[None] * np.clip((v[:, None] - .55) / .45, 0, 1); lift = .0008 + .0030 * np.sin(np.pi * u)[None] * np.exp(-v[:, None] * h / .022); T.add("pocket", *applied(g, name, "front_L", X, Y, lift))
    X, Y = np.meshgrid(x0 + w * u, y0 + np.array([.0006, -.0012, -.0030])); T.add("navy", *applied(g, name, "front_L", X, Y, lift[:1] + .0004, False))


def button(g, name, xy, r=.0056, h=.0025, seg=20):
    """A small pearly dish; its uv is the distance from the middle in units of the radius, where the material puts the holes and the thread."""
    P, W = front(g, np.array([xy])); a = np.linspace(0, 2 * np.pi, seg, endpoint=False); prof = [(1, .2), (1.0, .62), (.93, .92), (.84, 1), (.74, .93), (.64, .72), (.35, .66), (.001, .66)]; v = np.array([(r * q * math.cos(t), r * q * math.sin(t), h * z) for q, z in prof for t in a]); i = np.arange((len(prof) - 1) * seg).reshape(-1, seg); j = np.roll(i, -1, 1); f = np.stack([i, j, j + seg, i + seg], 2).reshape(-1, 4)
    def at(m): x, n = m.cloth[name], m.normal(name); c = at_(x, P, W)[0]; z = n_(at_(n, P, W)[0]); u = n_(np.cross(V(0, 0, 1), z)); return c + v @ np.stack([u, np.cross(z, u), z])
    return at, f, v[:, :2] / r


def core(D, T, n=28):
    """A plain egg-shaped tube inside the top, a centimetre under it. It has no form of a body, it only keeps the sun from shining through an empty shirt."""
    M, p = D.M, D.p; zs = np.linspace(M.crotch + .09, M.sh[2] - .012, 9); v = []
    from people_cloth import ring_point
    for z in zs: q, m = ring_point(M.hull(z), np.arange(n) / n, -.012); v.append(np.c_[q, np.full(n, z)])
    v = np.array(v); v[-1] = v[-1].mean(0) + (v[-1] - v[-1].mean(0)) * V(.80, .80, 1) + V(0, 0, .012); v = np.r_[v.reshape(-1, 3), [v[0].mean(0)], [v[-1].mean(0) + V(0, 0, .006)]]; a = np.arange(n); b = np.roll(a, -1); o = 9 * n; f = np.r_[loft(9, n), np.stack([b, a, np.full(n, o), np.full(n, o)], 1), np.stack([a + 8 * n, b + 8 * n, np.full(n, o + 1), np.full(n, o + 1)], 1)]
    use = np.where(~(p.part["arm"] | p.part["hand"] | p.part["head"] | p.part["leg"]) & np.isin(np.arange(len(p.v)), p.q))[0]; _, i = cKDTree(p.v[use]).query(v); i = use[i]; T.add("core", lambda m: p.rig.skin(v, m.G, p.rig.wi[i], p.rig.ww[i]), f)


# ---- collar
COLLARS = {  # stand: height at the back and at the front end. fall: width at the back and at the point. lean: degrees by which the front edge runs away from the middle. lift: how high the lower edge lies above the cloth
    "shirt": dict(stand=(.028, .015), fall=(.043, .072), lean=34, lift=.0022), "blouse": dict(stand=(.022, .004), fall=(.062, .094), lean=17, lift=.0024), "polo": dict(stand=(.026, .012), fall=(.044, .058), lean=30, lift=.0026)}


def collar(D, style, K_=72, nf=9, t=.0012):
    """A pressed collar: stiff, smooth and with sharp edges, so it is laid on the sewn top instead of being simulated. It stands up from the neck seam, folds over and lies on the shirt, where every point is tied to the place below it.
    Returns (function of the moment, faces, uv, lines). uv: along the neck seam and across, in metres; lines: distance to the outer edge. t: thickness, 0 for a single sheet."""
    c = COLLARS[style]; g = D.g[D.top]; x = D.state[0][D.C.parts[D.top]]; T = g["T"]; N = vnormals(x, T); E = g["edges"]; e = np.r_[E[("front_R", "neck_hem")][::-1], E[("back", "neck_hem")], E[("front_L", "neck_hem")][::-1]]; e = e[np.r_[True, e[1:] != e[:-1]]]
    def ring(a, n):                                         # even steps along the seam, without the small waves of the cloth
        for _ in range(n): a = np.r_[a[:1], (a[:-2] + 2 * a[1:-1] + a[2:]) / 4, a[-1:]]
        return a
    p = ring(x[e], 6); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; s = np.linspace(0, l[-1], K_); pick = lambda a: np.stack([np.interp(s, l, a[:, j]) for j in range(3)], 1); b, n = pick(p), pick(ring(N[e], 12)); n /= np.linalg.norm(n, axis=1, keepdims=True); tg = np.gradient(b, axis=0); tg = ring(tg, 4); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    u = 2 * s / l[-1] - 1; mid = b.mean(0); out = np.cross(tg, n); out *= np.sign((out * (b - mid)).sum(1).sum()); w = np.abs(u); q = ss(.35, 1, w); hs = c["stand"][0] * (1 - q) + c["stand"][1] * q; fall = c["fall"][0] * (1 - q ** 1.6) + c["fall"][1] * q ** 1.6; ang = np.radians(c["lean"]) * ss(.62, 1, w); front = tg * np.sign(u)[:, None]; way = out * np.cos(ang)[:, None] - front * np.sin(ang)[:, None]
    inward = mid - b; inward[:, 2] = 0; inward /= np.linalg.norm(inward, axis=1, keepdims=True); up = V(0, 0, 1) + .30 * inward; up /= np.linalg.norm(up, axis=1, keepdims=True); o = out - (out * up).sum(1, keepdims=True) * up; o /= np.linalg.norm(o, axis=1, keepdims=True); r = .0030; top = b + up * hs[:, None]
    def ground(P, lift): k, bb = nearest_on(P.reshape(-1, 3), x, T, .09); a = (x[T[k]] * bb[:, :, None]).sum(1); m = (N[T[k]] * bb[:, :, None]).sum(1); m /= np.linalg.norm(m, axis=1, keepdims=True); return (a + m * lift).reshape(P.shape)
    rows = [b + up * (hs * h)[:, None] for h in (0, .55, 1.0)] + [top + o * (r * (1 - math.cos(a))) + up * (r * math.sin(a)) for a in (.9, 1.57, 2.3)] + [None]; f0 = .010
    for h in np.linspace(0, 1, nf): d = f0 + (np.maximum(fall - hs, .012) - f0) * h; rows.append(ground(b + way * d[:, None], c["lift"] + .0016 * math.sin(math.pi * h)))
    rows[6] = (top + o * 2 * r) * .55 + rows[7] * .45 + o * .0016; P = np.array(rows).transpose(1, 0, 2); R = P.shape[1]; root = np.arange(K_ * R).reshape(K_, R); root[:, 1:7] = root[:, :1]; bind = L.Bind(P.reshape(-1, 3), x, T, root.ravel(), .09); I = np.arange(K_ * R).reshape(K_, R); f = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], 2).reshape(-1, 4)
    a = np.linalg.norm(np.diff(P, axis=1), axis=2); a = np.c_[np.zeros(K_), np.cumsum(a, 1)]; uv = np.stack([np.repeat(s[:, None], R, 1), a], 2).reshape(-1, 2); end = np.minimum(s, l[-1] - s); d = np.where(np.arange(R)[None] >= 6, np.minimum(a[:, -1:] - a, end[:, None]), .5); lines = np.stack([d.ravel(), np.full(d.size, .5)], 1)
    fn = np.cross(P[:-1, 1:] - P[:-1, :-1], P[1:, :-1] - P[:-1, :-1])[:, 9:].sum((0, 1)); f = f if (np.cross(P.reshape(-1, 3)[f[:, 1]] - P.reshape(-1, 3)[f[:, 0]], P.reshape(-1, 3)[f[:, 2]] - P.reshape(-1, 3)[f[:, 0]])[np.arange(len(f)) % (R - 1) >= 8] * (N[e].mean(0) + V(0, -.2, .3))).sum() > 0 else f[:, ::-1]
    def sheet(m):
        q = bind.at(m.cloth[D.top]).reshape(K_, R, 3)
        for _ in range(3): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4          # stiff along the seam
        return q.reshape(-1, 3)
    if not t: return sheet, f, uv, lines
    tri = np.r_[f[:, [0, 1, 2]], f[:, [0, 2, 3]]]; n_v = K_ * R; rim = np.r_[I[0, 6:], I[1:, -1], I[-1, 6:-1][::-1]]; k = len(rim); w0 = np.arange(k - 1) + 2 * n_v; wall = np.stack([w0, w0 + 1, w0 + k + 1, w0 + k], 1)
    def solid(m): q = sheet(m); nn = vnormals(q, tri); return np.r_[q, q - nn * t, q[rim], (q - nn * t)[rim]]
    q = solid(type("M", (), dict(cloth={D.top: x}))()); c0 = q[rim].mean(0); nw = np.cross(q[wall[:, 1]] - q[wall[:, 0]], q[wall[:, 2]] - q[wall[:, 0]]); wall = wall if (nw * (q[wall[:, 0]] - c0)).sum() > 0 else wall[:, ::-1]
    return solid, np.r_[f, f[:, ::-1] + n_v, wall], np.r_[uv, uv, uv[rim], uv[rim]], np.r_[lines, lines, lines[rim], lines[rim]]


def over_collar(D, cloth, p, clear):
    """Points of hair that would lie inside the collar, moved out over it, the way one lifts long hair out after dressing. cloth: the top at this moment."""
    if not D.neck: return p
    if not hasattr(D, "collar_"): D.collar_ = collar(D, D.neck, 40, 5, 0)[0]
    q = D.collar_(type("M", (), dict(cloth={D.top: cloth}))()); c = q[:, :2].mean(0); n = 48; an = lambda a: np.arctan2(a[:, 0] - c[0], -(a[:, 1] - c[1])); rad = lambda a: np.hypot(a[:, 0] - c[0], a[:, 1] - c[1])
    ends = [q[i] * (1 - t) + q[i + 1] * t for i in [np.where(np.arange(len(q)) % (len(q) // 40) < len(q) // 40 - 1)[0]] for t in np.linspace(0, 1, 6)[:-1]]; e = np.concatenate(ends); ta, ra = an(e), rad(e); zs = np.arange(e[:, 2].min(), e[:, 2].max() + .004, .004); th = np.arange(n) * 2 * np.pi / n - np.pi; R = np.zeros((n, len(zs))); top = np.zeros(n)
    for i, a in enumerate(th):
        k = np.abs((ta - a + np.pi) % (2 * np.pi) - np.pi) < .11
        if not k.any(): continue
        top[i] = e[k, 2].max()
        for j, z in enumerate(zs): h = k & (np.abs(e[:, 2] - z) < .005); R[i, j] = ra[h].max() if h.any() else 0
    for _ in range(2): top = (np.roll(top, 1) + 2 * top + np.roll(top, -1)) / 4
    a, r = an(p), rad(p); i = np.round((a + np.pi) / (2 * np.pi) * n).astype(int) % n; z = p[:, 2]; j = np.clip(np.round((z - zs[0]) / .004).astype(int), 0, len(zs) - 1); crest = np.array([R[k, max(0, min(len(zs) - 1, int((top[k] - zs[0]) / .004) - 1))] for k in range(n)]); need = np.where(z <= top[i], np.where(z < zs[0], 0, R[i, j]), crest[i] - .55 * (z - top[i])) + clear; need = np.where((need > clear) & (z < top[i] + .09) & (np.abs(a) > .75) & (top[i] > 0), need, 0); out = p.copy(); k = r < need; out[k, :2] = c + (p[k, :2] - c) * (need[k] / np.maximum(r[k], .01))[:, None]; return out


# ---- shoes
def proxy(p, name, top=(.105, .135)):
    """Shoes of MakeHuman (CC0) fitted to the feet: rest vertices, quads, uv, corners' uv, bones, weights. top: heights between which socks begin to follow the shin."""
    r = p.rig; d = json.load(open(source(name))); ref = np.array(d["ref_vIdxs"]).reshape(-1, 3); w = np.array(d["weights"], float).reshape(-1, 3); off = np.array(d["offsets"], float).reshape(-1, 3) * p.k; v = (p.v[ref] * w[:, :, None]).sum(1) + np.stack([off[:, 0], -off[:, 2], off[:, 1]], 1); q, uq, _ = faces_v3(d["faces"]); k = r.ix; toe = np.array([n.startswith("toe") for n in r.order]); i = ref[np.arange(len(ref)), w.argmax(1)]
    t = (r.ww[i] * toe[r.wi[i]]).sum(1); L_ = v[:, 0] > 0; bone = lambda a, b: np.where(L_, k[a], k[b]); leg = ss(*top, v[:, 2]); t = t * ss(.0, -.03, v[:, 1] - r.bn["toe1-1.L"][0][1] + .012); return v, q, np.array(d["uvs"][0]).reshape(-1, 2), uq, np.stack([bone("foot.L", "foot.R"), bone("toe1-1.L", "toe1-1.R"), bone("lowerleg02.L", "lowerleg02.R")], 1), np.stack([(1 - t) * (1 - leg), t * (1 - leg), leg], 1)


def shoes(p, kind):
    """leather, sneakers or flats: the same six things as `proxy`, and the skin that disappears in them."""
    if kind == "flats": f = L.flats_f(p); return f[:6], f[6]
    s = proxy(p, "shoes_s.json" if kind == "sneakers" else "shoes_m.json"); top = s[0][:, 2].max(); d = p.v; return s, (p.part["foot"] | p.part["leg"]) & (d[:, 2] < top - .016)


# ---- strips that are simulated
def strip(D, name, path, normal, width, nx, layer, rho, bend, thick=.002, shear=2e-5):
    """A band of cloth laid along a path on the finished clothes, nx cells wide; width may change from row to row."""
    path = np.asarray(path, float); t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; n = normal - (normal * t).sum(1, keepdims=True) * t; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; s = np.cross(n, t); k = len(path); u = np.linspace(-.5, .5, nx + 1); w = np.broadcast_to(np.asarray(width, float), (k,)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    x = (path[:, None] + s[:, None] * (u[None] * w[:, None])[..., None]).reshape(-1, 3); uv = np.stack([(u[None] * w[:, None]).ravel(), -np.repeat(l, nx + 1)], 1); I = np.arange(k * (nx + 1)).reshape(k, nx + 1); T = []
    for a in range(k - 1):
        for b in range(nx): q = (I[a, b], I[a + 1, b], I[a + 1, b + 1], I[a, b + 1]); T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if (a + b) % 2 else [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
    T = np.array(T)
    if (np.cross(x[T[:, 1]] - x[T[:, 0]], x[T[:, 2]] - x[T[:, 0]]) @ n.mean(0)).sum() < 0: T = T[:, ::-1]
    o = D.C.add(name, x, T, uv[T], uv, np.zeros(len(x), int), layer=layer, rho=rho, bend=bend, thick=thick, shear=shear, tape=[(int(p), int(q)) for c in (I[:, 0], I[:, -1]) for p, q in zip(c[:-1], c[1:])]); return dict(o=o, k=k, nx=nx, l=l, w=w, name=name)


def tack(D, idx, name, near=4, give=1e-6):
    """Sews points to the nearest points of a garment at the distance they have now."""
    c = D.C.parts[name]; d, j = cKDTree(D.C.x[c]).query(D.C.x[idx], near)
    for a, dd, jj in zip(np.asarray(idx), d, j):
        for l, b in zip(dd, jj): D.C.link(a, c.start + b, l, give)


def rows(D, h, x): g = x[D.C.parts[h["name"]]].reshape(h["k"], h["nx"] + 1, 3); return g


def spine(g, l, at):
    """Middle line, direction to the side and outward normal of a strip, at the lengths `at`, as smooth curves."""
    from scipy.interpolate import CubicSpline
    c = g[:, g.shape[1] // 2]; s = g[:, -1] - g[:, 0]; ln = np.linalg.norm(s, axis=1); k = np.where(ln > .35 * np.median(ln))[0]; s = s[k] / ln[k][:, None]; f = CubicSpline(l, c); C_, t = f(at), f(at, 1); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; s = np.stack([np.interp(at, l[k], s[:, j]) for j in range(3)], 1); s -= (s * t).sum(1, keepdims=True) * t; s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9; return C_, s, np.cross(t, s)


def section(C_, s, n, w, prof):
    """Sweeps a flat cross-section (points across -1..1 and heights in metres) along a strip: points (rows, points, 3)."""
    return C_[:, None] + s[:, None] * (prof[None, :, 0] * np.asarray(w)[:, None] / 2)[..., None] + n[:, None] * np.broadcast_to(prof[None, :, 1], (len(C_), len(prof)))[..., None]


def loft(k, m, closed=True): i = np.arange((k - 1) * m).reshape(k - 1, m); j = np.roll(i, -1, 1); i, j = (i, j) if closed else (i[:, :-1], j[:, :-1]); return np.stack([i, j, j + m, i + m], 2).reshape(-1, 4)


# ---- tie
def hang_tie(D, name="blouse"):
    """Cut as one stiff strip that is sewn on under the knot and falls free from there, down to just below the hem."""
    g = D.g[name]; i = g["info"]; x = D.C.x[D.C.parts[name]]; n = vnormals(x, g["T"]); ys = np.linspace(-i["neck_d"] - .006, -i["long"] + .012, 36); P, W = front(g, np.c_[0 * ys + 1e-5, ys]); p, q = at_(x, P, W), at_(n, P, W); p[:, 0] = p[:, 0].mean(); q = q * V(0, 1, 1); q /= np.linalg.norm(q, axis=1, keepdims=True)
    for _ in range(12): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4; q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    p = p + q * .006; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; at = np.linspace(0, l[-1], 38); p, q = (np.stack([np.interp(at, l, a[:, j]) for j in range(3)], 1) for a in (p, q)); L_ = at[-1]
    w = np.interp(at, [0, .02, L_ - .030, L_], [.024, .030, .060, .006]); h = D.hung["tie"] = strip(D, "tie", p, q, w, 4, 1.25, .55, 1.5e-4); h["on"] = name; tack(D, h["o"] + np.arange(10), name)


def tie(D, T):
    """The strip with folded edges and a dimple under the knot, and the knot itself."""
    h = D.hung["tie"]; L_ = h["l"][-1]; at = np.unique(np.r_[np.linspace(0, L_ - .030, 58), np.linspace(L_ - .030, L_, 9)]); w = np.interp(at, [0, .02, L_ - .030, L_], [.024, .030, .060, .0012]); u = np.array([-1, -.985, -.90, -.62, -.30, 0, .30, .62, .90, .985, 1]); top = np.array([-.0002, .0004, .0008, .00105, .00115, .0012, .00115, .00105, .0008, .0004, -.0002]); prof = np.r_[np.c_[u, top], [[.9, -.0006], [0, -.0007], [-.9, -.0006]]]; m = len(prof)
    a = np.exp(-at / .020); dim = -.0034 * a[:, None] * np.exp(-(u[None] / .30) ** 2) + .0014 * a[:, None] * np.exp(-((np.abs(u[None]) - .62) / .25) ** 2)
    def body(M):
        c, s, n = spine(rows(D, h, M.x), h["l"], at); x = section(c - n * .0008, s, n, w, prof); x[:, :11] += n[:, None] * dim[..., None]; return x.reshape(-1, 3)
    uv = np.stack([(prof[None, :, 0] * w[:, None] / 2).ravel(), np.repeat(-at, m)], 1); T.add("tie", body, loft(len(at), m), uv, np.c_[np.full(len(uv), .5), np.full(len(uv), .5)])
    # the knot: a rounded wedge, wider above, with the turn of cloth that wraps round it
    seg, kz = 24, np.linspace(0, 1, 11); t = np.linspace(0, 2 * np.pi, seg, endpoint=False); hw = np.interp(kz, [0, .12, .5, .9, 1], [.0150, .0172, .0150, .0120, .0100]); hd = np.interp(kz, [0, .12, .5, .9, 1], [.0050, .0072, .0074, .0062, .0046]); cs, sn = np.cos(t), np.sin(t); r = (np.abs(cs) ** 2.6 + np.abs(sn) ** 2.6) ** (-1 / 2.6); v = np.stack([hw[:, None] * (r * cs)[None], hd[:, None] * (r * sn)[None], np.repeat((.017 - .034 * kz)[:, None], seg, 1)], 2)
    v[..., 2] += .0035 * (v[..., 0] / .016) * (1 - kz)[:, None]; v[..., 1] += .0006 * np.sin((v[..., 2] - .5 * v[..., 0]) * 330) * (v[..., 1] > 0) * np.sin(np.pi * kz)[:, None]; v = np.r_[v.reshape(-1, 3), [[0, 0, .0165], [0, 0, -.0165]]]; o = 11 * seg; f = np.r_[loft(11, seg)[:, ::-1], np.stack([np.arange(seg), np.roll(np.arange(seg), -1), np.full(seg, o), np.full(seg, o)], 1), np.stack([np.roll(np.arange(seg), -1), np.arange(seg), np.full(seg, o + 1), np.full(seg, o + 1)], 1) + np.array([10 * seg, 10 * seg, 0, 0])]
    def knot(M): c, s, n = spine(rows(D, h, M.x), h["l"], np.array([0, .012])); z = n_(c[0] - c[1]); y = n_(n.mean(0)); q = n_(np.cross(y, z)); return c[0] + y * .0040 + z * .002 + v @ np.stack([q, np.cross(z, q), z])
    T.add("tie", knot, f, np.c_[np.r_[np.tile(t * .012, 11), 0, 0], v[:, 2] + .1], np.full((len(v), 2), .5))


# ---- ribbon with the ID card
CARD, RIBBON = (.056, .088), .019          # millimetres of a usual lanyard; the width follows from its letters in the photo

def hang_lanyard(D, name):
    """Two flat ribbons from under the collar to the clip, and the card on it, which swings and pulls them down."""
    g = D.g[name]; i = g["info"]; low = -i["long"] + (.175 if D.p.sex == "m" else .060); x = D.C.x[D.C.parts[name]]; n = vnormals(x, g["T"]); H = D.hung["lanyard"] = dict(on=name); ends = []
    for sd, sg in (("L", 1), ("R", -1)):
        ys = np.linspace(-.014, low, 60); xs = np.interp(ys, [low, -.20, -.04, -.014], [.007, .043, .077, .083]) * sg; P, W = L.on_pattern(g, f"front_{sd}", np.c_[xs, ys]); p, q = at_(x, P, W), at_(n, P, W)
        for _ in range(10): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4; q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        q /= np.linalg.norm(q, axis=1, keepdims=True); p = p + q * (.0045 + .0010 * (sg > 0)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; k = int(l[-1] / .0085) + 1; at = np.linspace(0, l[-1], k); p, q = (np.stack([np.interp(at, l, a[:, j]) for j in range(3)], 1) for a in (p, q)); h = H[sd] = strip(D, f"ribbon_{sd}", p, q, RIBBON, 2, 1.30 + .04 * (sg > 0), .45, 6e-5); tack(D, h["o"] + np.arange(6), name); ends.append((h["o"] + (h["k"] - 1) * 3 + 1, p[-1], q[-1]))
    (a, pa, qa), (b, pb, _) = ends; c = (pa + pb) / 2; out = n_(qa * V(1, 1, 0)); D.C.link(a, b, .0045, 1e-6); D.C.link(a - 3, b - 3, max(.0045, np.linalg.norm(D.C.x[a - 3] - D.C.x[b - 3])), 1e-6); w, h_ = CARD; u, v = np.linspace(-.5, .5, 3), np.linspace(0, 1, 5); side = np.cross(V(0, 0, 1), out); X = np.array([c + out * .006 + side * w * p - V(0, 0, 1) * (.036 + h_ * q) for q in v for p in u]); uv = np.array([(w * p, -h_ * q) for q in v for p in u]); I = np.arange(15).reshape(5, 3); T = []
    for r in range(4):
        for s in range(2): q = (I[r, s], I[r + 1, s], I[r + 1, s + 1], I[r, s + 1]); T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    T = np.array(T); T = T[:, ::-1] if (np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]) @ out).sum() < 0 else T; o = H["card"] = D.C.add("card", X, T, uv[T], uv, np.zeros(15, int), layer=1.6, rho=3.6, bend=4e-3, shear=2e-7, thick=.003)
    for r in range(4):                                      # the card does not bend or shear
        for s in range(2): D.C.link(o + I[r, s], o + I[r + 1, s + 1], math.hypot(w / 2, h_ / 4), 1e-7); D.C.link(o + I[r, s + 1], o + I[r + 1, s], math.hypot(w / 2, h_ / 4), 1e-7)
    for s in (0, 2): D.C.link(o + s, o + 12 + s, h_, 1e-7); D.C.link(o + s, o + 14 - s, math.hypot(w, h_), 1e-7)
    D.C.link(a, o + 1, .036, 1e-6); D.C.link(b, o + 1, .036, 1e-6)


def lanyard(D, T, colour="lanyard"):
    H = D.hung["lanyard"]; prof = np.array([[-1, 0], [-1, .0007], [1, .0007], [1, 0]]); idx = np.array([0, 1, 1, 2, 2, 3])          # every side of the ribbon keeps its own normals
    for sd in "LR":
        h = H[sd]; at = np.linspace(0, h["l"][-1], h["k"] * 2); k = len(at); f = np.concatenate([np.stack([i + a, i + a + 1, i + a + 7, i + a + 6], 1) for i in [np.arange(k - 1) * 6] for a in (0, 2, 4)]); L_ = h["l"][-1]; wd = np.interp(at, [0, L_ - .030, L_ - .008, L_], [RIBBON, RIBBON, .0130, .0115]); flip = D.C.x[h["o"] + 2, 0] < D.C.x[h["o"], 0]; u = prof[idx, 0] * .5 + .5; u = 1 - u if flip else u          # letters stand on the wearer's left edge on both sides
        def body(M, h=h, at=at, wd=wd): c, s, n = spine(rows(D, h, M.x), h["l"], at); return section(c + n * .0016, s, n, wd, prof)[:, idx].reshape(-1, 3)
        T.add(colour, body, f, np.stack([np.repeat((L_ - at) / .165, 6), np.tile(1 - u, k)], 1))
    c0 = D.C.parts["card"]; w, h_ = CARD
    def frame(M):
        g = M.x[c0].reshape(5, 3, 3); s = n_((g[:, 2] - g[:, 0]).mean(0)); z = (g[0] - g[-1]).mean(0); z = n_(z - (z @ s) * s); return g[0].mean(0), np.stack([s, np.cross(z, s), z])
    def end(M): a, b = (rows(D, H[sd], M.x)[-1, 1] for sd in "LR"); return (a + b) / 2
    bx, bf = L.box_mesh(w, h_, .0012, .0035, 4); T.add("card", lambda M: (lambda o, F: o + (bx + V(0, 0, -h_ / 2)) @ F)(*frame(M)), bf, np.c_[bx[:, 0] / w + .5, bx[:, 2] / h_ + .5])
    hx, hf = L.box_mesh(w + .007, h_ + .012, .0026, .006, 5); T.add("holder", lambda M: (lambda o, F: o + (hx + V(0, 0, -h_ / 2 + .003)) @ F)(*frame(M)), hf)
    cx, cf = L.box_mesh(.0135, .015, .0052, .002, 3)
    def crimp(M): e = end(M); o, F = frame(M); z = n_(e - (o + F[2] * .008)); s = n_(F[0] - (F[0] @ z) * z); return e - z * .004 + F[1] * 0 + cx @ np.stack([s, np.cross(z, s), z])
    T.add("clip", crimp, cf); r = .0011; t = np.linspace(0, 2 * np.pi, 8, endpoint=False); a = np.linspace(-2.6, 2.6, 15); loop = np.r_[np.stack([.0042 * np.sin(a), 0 * a, -.0070 * np.cos(a)], 1), [[0, 0, .012], [0, 0, .019]]]; loop = np.stack([np.interp(np.linspace(0, 1, 26), np.linspace(0, 1, 17), loop[:, j]) for j in range(3)], 1); tg = np.gradient(loop, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); e2 = np.tile(V(0, 1, 0), (26, 1)); e1 = np.cross(e2, tg); wire = (loop[:, None] + r * (np.cos(t)[None, :, None] * e1[:, None] + np.sin(t)[None, :, None] * e2[:, None])).reshape(-1, 3)
    def hook(M): e = end(M); o, F = frame(M); b = o + F[2] * .010; z = n_(e - b); s = n_(F[0] - (F[0] @ z) * z); return b + wire @ np.stack([s, np.cross(z, s), z])
    T.add("steel", hook, loft(26, 8))

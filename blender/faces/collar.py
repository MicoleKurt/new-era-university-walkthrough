"""collar.py DUMP OUT : collars that read as cloth. Writes OUT/<look>_wear_*.bin and OUT/wear.json for shape.mjs.

boys' shirts: a new collar with a stand, a rolled fold, a flap with two layers, an edge and a seam, laid onto the shirt of that body (no torn pieces, nothing that sinks in)
girls' blouses: collar and navy piping are lifted clear of the shirt, so the line no longer breaks; f2, whose collar had been cut away below her school bag, gets a whole one
school bags: the straps lie on the collar instead of cutting through it"""
import json, sys
import numpy as np
import bpy  # noqa: F401 (brings mathutils)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from shape import FILES, load, normals, step, unit, weld
BOYS = {'m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm11', 'm12'}; GIRLS = {'f1', 'f2', 'f3', 'f4', 'f5', 'f6'}; KEYS = ('v', 'n', 'uv', 'c', 'j', 'w')


def pieces(v, t):
    k = weld(v); m = k.max() + 1; q = k[t]; return connected_components(coo_matrix((np.ones(len(q) * 2), (np.r_[q[:, 0], q[:, 1]], np.r_[q[:, 1], q[:, 2]])), (m, m)), directed=False)[1][k]


def bvh(*ms):
    v, t, n = [], [], 0
    for a, b in ms: v.append(a); t.append(b + n); n += len(a)
    return BVHTree.FromPolygons(np.vstack(v).tolist(), np.vstack(t).tolist())


def outward(shirt, p):
    """Away from the body at p: the normal of the cloth next to it, turned away from the middle."""
    co, n, _, _ = shirt.find_nearest(Vector(p)); n = np.array(n); c = np.array(co); return n if n @ (c - (0, -.10, .02)) > 0 else -n


def need(tree, p, o, gap, reach=.035):
    """How far p has to go along o to lie `gap` above what is there."""
    hit = tree.ray_cast(Vector(p + o * reach), Vector(-o), reach + .03); return max(0., gap + reach - hit[3]) if hit[3] is not None else 0.


def spread(v, f, r):
    """The same push for the whole neighbourhood, running out softly."""
    t = cKDTree(v); near = t.query_ball_point(v, r); top = np.array([f[i].max() for i in near]); return np.maximum(f, np.array([top[i].mean() for i in near]) * .999)


def lift(v, shirt, tree, gap, r, most=.006):
    o = np.array([outward(shirt, p) for p in v]); f = np.array([min(need(tree, p, d, g, max(.012, most)), most) for p, d, g in zip(v, o, np.broadcast_to(gap, len(v)))]); f = spread(v, f, r); return v + unit(np.array([o[i].mean(0) for i in cKDTree(v).query_ball_point(v, r)])) * f[:, None], f


def shirt_collar(old, shirt, over, wide=False):
    """A collar for a shirt. `old`: points of the one that it takes the place of, from the neck joint. `shirt`: the cloth alone, `over`: cloth and lace."""
    th = np.arctan2(old[:, 0], old[:, 2]); r = np.hypot(old[:, 0], old[:, 2]); A, H, Z = [], [], []
    for a in np.radians(np.arange(14, 181, 8)):
        m = np.abs(np.abs(th) - a) < .12
        if m.sum() > 2: i = np.argsort(-old[m][:, 1])[:max(2, m.sum() // 12)]; A.append(a); H.append(old[m][i, 1].mean()); Z.append(r[m][i].mean())
    F = lambda a: np.stack([np.cos(k * a) for k in range(5)], 1); fit = lambda y: np.linalg.solve(F(np.array(A)).T @ F(np.array(A)) + np.diag([0, 1, 2, 4, 6.]) * .02, F(np.array(A)).T @ np.array(y)); fh, fr = fit(H), fit(Z)
    n = 45; u = np.linspace(-1, 1, n); u = np.sign(u) * np.abs(u) ** .9; start = .215; a = np.pi - np.abs(u) * (np.pi - start); s = np.sign(u); h, rr = F(a) @ fh, F(a) @ fr + .001; ring = np.stack([np.sin(a) * s, 0 * a, np.cos(a)], 1); up = np.array([0, 1., 0]); ridge = ring * rr[:, None] + up * h[:, None]
    rows, tone = [], []
    deep = .024 + .008 * (1 - np.cos(a)) / 2
    for q, c in ((1., .50), (.66, .62), (.33, .78), (.08, .92)): rows.append(ridge - up * (deep * q)[:, None] - ring * (.0005 + .0010 * q)); tone.append(c)
    rows.append(ridge + up * .0016 + ring * .0008); tone.append(1.); rows.append(ridge + up * .0018 + ring * .0028); tone.append(1.)
    L = np.interp(a, [start, .6, 1.2, 1.9, np.pi], [.064, .060, .057, .052, .046] if wide else [.064, .054, .044, .040, .040]); lean = np.interp(a, [start, .55, 1.3, np.pi], [.50, .34, .06, 0]); side = np.stack([np.cos(a) * s, 0 * a, -np.sin(a)], 1)
    edge = np.stack([0 * L, .10 + 0 * L, .24 + 0 * L, .40 + 0 * L, .56 + 0 * L, .72 + 0 * L, 1 - .0070 / L, 1 - .0050 / L, 1 + 0 * L]); p = ridge + ring * .0050 + up * .0004; flap = [p]
    fine = 24; path = [p]; N = [ring]
    for k in range(fine):
        d = unit(ring * float(np.interp(k / fine, [0, .15, .5, 1], [.55, .42, .30, .2])) - up + side * lean[:, None]); nx = []; nn = []
        for i in range(n):
            x = path[-1][i] + d[i] * L[i] / fine; o = outward(shirt, x); x = x + o * need(over, x, o, .0050 if k < fine * .8 else .0042); way = x - path[-1][i]; x = path[-1][i] + way / max(np.linalg.norm(way), 1e-6) * L[i] / fine; nx.append(x); nn.append(o)
        q = np.array(nx); m = gaussian_filter1d(q, 1.0, axis=0, mode='nearest'); m[:2], m[-2:] = q[:2], q[-2:]; path.append(m); N.append(np.array(nn))
    path = np.array(path)
    # cotton with a stiff lining bends in one sweep
    for _ in range(4): path[1:-1] = path[1:-1] * .5 + .25 * (path[:-2] + path[2:])
    top = np.array([[[np.interp(edge[k, i] * fine, np.arange(fine + 1), path[:, i, c]) for c in range(3)] for i in range(n)] for k in range(len(edge))]); shape = top.shape
    if wide:          # the opening of this shirt is wide: the lower half of the flap comes down onto the shoulder
        pull = np.zeros(shape)
        for g in range(3, shape[0]):
            for h in range(n): co, _, _, far = over.find_nearest(Vector(top[g, h])); pull[g, h] = (np.array(co) - top[g, h]) * max(0, 1 - .0048 / max(far, 1e-6)) * float(step(2, 7, g))
        top = top + gaussian_filter1d(pull, 1.2, axis=1, mode='nearest')
    for _ in range(2):          # the points, and the middle between them, where a fold of the shirt could come through
        flat = top.reshape(-1, 3); o = np.array([outward(shirt, x) for x in flat]); gap = np.repeat(np.array([.0040] * 5 + [.0050] * 4), n); f = np.array([need(over, x, d, z) for x, d, z in zip(flat, o, gap)]).reshape(shape[:2]); O = o.reshape(shape)
        for ax in (0, 1):
            m = (np.take(top, range(1, shape[ax]), ax) + np.take(top, range(shape[ax] - 1), ax)) / 2; d = unit(np.take(O, range(1, shape[ax]), ax) + np.take(O, range(shape[ax] - 1), ax)); z = np.array([need(over, x, y, .0036) for x, y in zip(m.reshape(-1, 3), d.reshape(-1, 3))]).reshape(m.shape[:2]); f[1:] = np.maximum(f[1:], z) if ax == 0 else f[1:]; f[:-1] = np.maximum(f[:-1], z) if ax == 0 else f[:-1]
            if ax: f[:, 1:] = np.maximum(f[:, 1:], z); f[:, :-1] = np.maximum(f[:, :-1], z)
        f = np.minimum(f, .016); top = (flat + o * spread(flat, f.ravel(), .014)[:, None]).reshape(shape)
    g = np.stack([np.gradient(top, axis=0), np.gradient(top, axis=1)]); nor = unit(np.cross(g[1], g[0])); nor *= np.sign((nor * ring).sum(-1).mean()) or 1
    rows += list(top); tone += [1.] * 6 + [.97, .84, 1.]; low = top - nor * .0024; rows.append(top[-1] - nor[-1] * .0012 + unit(top[-1] - top[-2]) * .0008); tone.append(.9); K0 = len(rows); under = [8, 7, 6, 5, 4, 3, 2, 1]; rows += [low[k] for k in under]; tone += [.50, .46, .42, .39, .36, .33, .31, .30]
    P = np.array(rows); K = len(P); id_ = np.arange(K * n).reshape(K, n); a_, b_, c_, d_ = id_[:-1, :-1], id_[:-1, 1:], id_[1:, :-1], id_[1:, 1:]; T = np.vstack([np.stack([a_.ravel(), c_.ravel(), b_.ravel()], 1), np.stack([b_.ravel(), c_.ravel(), d_.ravel()], 1)])
    # the two front ends are closed
    first = 6; pair = [(first + k, K0 + i) for i, k in enumerate(under)][::-1]; V = P.reshape(-1, 3); C = np.repeat(np.array(tone), n); way = s * (np.pi - a) * rr / .42 + .5; U = np.stack([np.repeat(way[None], K, 0), np.repeat((lambda l: np.r_[0, np.cumsum(l)] / l.sum())(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))[:, None], n, 1)], -1).reshape(-1, 2); extra, tri = [], []
    for col, turn in ((0, 1), (n - 1, 0)):
        base = len(V) + len(extra); ids = []
        for x, y in pair: extra += [x * n + col, y * n + col]
        for k in range(len(pair) - 1): q = base + 2 * k; z = [(q, q + 1, q + 2), (q + 1, q + 3, q + 2)]; tri += [w[::-1] if turn else w for w in z]
    V = np.vstack([V, V[extra]]); C = np.r_[C, C[extra] * .9 + .05]; U = np.vstack([U, U[extra]]); cap = len(extra)
    # which way is out
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); mid = V[T].mean(1); m = (T[:, 0] // n >= 7) & (T[:, 0] // n < 13)
    if (f[m] * np.stack([mid[m][:, 0], 0 * mid[m][:, 0], mid[m][:, 2]], 1)).sum() < 0: T = T[:, ::-1]
    nr = np.zeros_like(V); nr[:K * n] = normals(V[:K * n], T, np.arange(K * n)); E = np.array(tri); nr[K * n:] = normals(V, E, np.arange(len(V)))[K * n:]; return V, np.vstack([T, E]), nr, U, C


def main():
    dump, out = sys.argv[1:3]; info = {}; store = {}
    for f in FILES:
        bones, parts = load(dump, f); neck = bones['neck']
        for p in parts:
            p['c'] = np.fromfile(f"{dump}/{f}/{p['id']}_COLOR_0.f32", 'f4').reshape(len(p['v']), -1) if 'COLOR_0' in p['attrs'] else None
        looks = {'student_f': ['f1'], 'student_m': ['m1']}.get(f) or sorted({p['node'][6:] for p in parts if p['node'].startswith('Crowd_')}, key=lambda k: (k == 'f2', k))
        for k in looks:
            if k not in BOYS | GIRLS: continue
            mine = [p for p in parts if p['node'] in ('Student_Mesh', 'Crowd_' + k)]; lace = [(p['v'] - neck, p['t']) for p in mine if p['mat'] == 'LACE']; body = next(p for p in mine if p['mat'] in ('TRIM', 'BODY_' + k)); B = {x: body[x].astype(float) for x in KEYS}; B['v'] = B['v'] - neck; T = body['t']; c = pieces(B['v'], T); L = B['c'][:, :3] @ [.3, .5, .2]
            if body['mat'] == 'TRIM': q = next(p for p in mine if p['mat'] == 'CLOTH'); cv, ct = q['v'] - neck, q['t']
            else: u = B['uv'][T].mean(1); z = (u[:, 1] > .4385) | ((u[:, 0] > .4385) & (u[:, 0] < .722) & (u[:, 1] > .366)); cv, ct = B['v'], T[z]
            shirt = bvh((cv, ct)); over = bvh((cv, ct), *lace); G = {}
            kind = lambda i: (lambda s, V: 'strap' if L[s].mean() < .03 and np.ptp(V[:, 1]) > .3 and V[:, 1].max() > 0 else 'none' if body['mat'] != 'TRIM' and (B['uv'][s, 1].max() > .12 or B['uv'][s, 0].min() < .7) else 'collar' if L[s].mean() > .4 and V[:, 1].max() > -.06 and V[:, 1].min() > -.20 and len(V) > 20 else 'pipe' if .03 < L[s].mean() < .09 and np.ptp(V[:, 0]) > .04 and V[:, 1].max() > -.04 and V[:, 1].min() > -.20 and V[:, 1].max() < .05 else 'none')(c == i, B['v'][c == i])
            for i in np.unique(c): G.setdefault(kind(i), []).append(i)
            sel = lambda n: np.isin(c, G.get(n, [])); N = {x: B[x].copy() for x in KEYS}; drop = np.zeros(len(B['v']), bool); add = []; report = {n: int(sel(n).sum()) for n in G}
            if k in BOYS:
                s = sel('collar'); V, E, nr, U, C = shirt_collar(B['v'][s], shirt, over, k == 'm1'); near = cKDTree(B['v'][s]).query(V)[1]; drop |= s; base = np.median(B['c'][s], 0); col = np.repeat(base[None], len(V), 0); col[:, :3] *= C[:, None]; uo = B['uv'][s]; lo, hi = np.percentile(uo, 4, 0), np.percentile(uo, 96, 0)
                add.append(dict(v=V, n=nr, uv=U if body['mat'] == 'TRIM' else lo + U * (hi - lo), c=col, j=B['j'][s][near], w=B['w'][s][near], t=E))
            else:
                if k == 'f2':          # takes the collar of f3, which was made on the same pattern
                    S = store['f3']; drop |= sel('collar') | sel('pipe'); cs, ps = S['collar'], S['pipe']
                else: take = lambda s: dict({x: B[x][s].copy() for x in KEYS}, t=(lambda at: at[T[s[T].all(1)]])(np.cumsum(s) - 1)); cs, ps = take(sel('collar')), take(sel('pipe')); drop |= sel('collar') | sel('pipe'); store[k] = {'collar': {x: y.copy() for x, y in cs.items()}, 'pipe': {x: y.copy() for x, y in ps.items()}}
                cs, ps = {x: y.copy() for x, y in cs.items()}, {x: y.copy() for x, y in ps.items()}
                for _ in range(2): o = np.array([outward(shirt, p) for p in cs['v']]); top = (cs['n'] * o).sum(1) > 0; cs['v'], g = lift(cs['v'], shirt, over, np.where(top, .0042, .0020), .012, .016 if k == 'f2' else .006)
                both = bvh((cs['v'], cs['t']), (cv, ct)); ps['v'], g2 = lift(ps['v'], shirt, both, .0036, .010, .012 if k == 'f2' else .006); report['lifted mm'] = [round(float(x.max() * 1e3), 1) for x in (g, g2)]
                for e in (cs, ps): e['n'] = normals(e['v'], e['t'], weld(e['v'])); add.append(e)
            if 'strap' in G:
                s = sel('strap'); new = bvh(*[(e['v'], e['t']) for e in add]); V = B['v'][s]; up = V[:, 1] > -.16; f_ = np.zeros(len(V)); o = np.array([outward(shirt, p) for p in V]); f_[up] = [need(new, p, d, .0050) for p, d in zip(V[up], o[up])]; f_ = np.minimum(spread(V, f_, .035), .024); N['v'][s] = V + o * f_[:, None]; report['strap mm'] = round(float(f_.max() * 1e3), 1)
            keep = ~drop; at = np.cumsum(keep) - 1; t = [at[T[keep[T].all(1)]]]; n0 = keep.sum(); A = {x: [N[x][keep]] for x in KEYS}
            for e in add:
                for x in KEYS: A[x].append(e[x])
                t.append(e['t'] + n0); n0 += len(e['v'])
            A = {x: np.vstack(y) for x, y in A.items()}; A['v'] += neck; w = np.round(A['w'] / A['w'].sum(1, keepdims=True) * 255).astype(int); w[:, 0] += 255 - w.sum(1); A['w'] = w; t = np.vstack(t)
            for x, y in (('v', 'f4'), ('n', 'f4'), ('uv', 'f4'), ('c', 'f4'), ('j', 'u1'), ('w', 'u1')): A[x].astype(y).tofile(f'{out}/{k}_wear_{x}.bin')
            t.astype('u4').tofile(f'{out}/{k}_wear_t.bin'); info[k] = dict(mat=body['mat'], channels=A['c'].shape[1], before=[len(B['v']), len(T)], after=[len(A['v']), len(t)], **report); print(k, info[k], flush=True)
    json.dump(info, open(f'{out}/wear.json', 'w'))


if __name__ == '__main__': main()

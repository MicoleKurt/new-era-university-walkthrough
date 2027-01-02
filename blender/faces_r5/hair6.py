"""hair6.py DUMP [look ...] : the hair of the girls as a shape. Reads the heads after shape5.py (dumped again) and writes <id>_*.full, which put6.mjs puts in.
long: the tail goes and long loose hair falls from behind the ears down the back, with locks over the shoulders where said. high: puff, tail or bun sits higher, so it is seen from the front.
volume: hair stands off the skull. round: how far around the head long hair reaches, 90 is behind the ears. ears: under a bob they go into the head."""
import json, os, sys, bpy  # noqa: F401 (brings mathutils)
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter1d, maximum_filter, minimum_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from line5 import Line
from looks import HAIR6
from shape5 import marks, normals, step, unit, weld
RECT = (.640, .815, .985, .985)          # the place of long hair in the picture of a head, where the tail was
HEADW = [(.116, (1, 0, 0)), (.086, (.91, .09, 0)), (.056, (.64, .31, .05)), (.026, (.25, .38, .37)), (-.004, (0, .06, .94)), (-.03, (0, 0, 1))]


def islands(uv, t):
    w = np.unique(np.round(uv * 8192).astype(int), axis=0, return_inverse=True)[1].ravel(); q = w[t]; n = w.max() + 1
    return connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[q[:, 0], q[:, 1]], np.r_[q[:, 1], q[:, 2]])), shape=(n, n)), False)[1][w]


class Part:
    def __init__(me, base, attrs):
        R = lambda s, t='f4': np.fromfile(f'{base}_{s}', t); me.base = base; n = len(R('POSITION.f32')) // 3; me.a = {s: R(s + '.f32').reshape(n, -1).astype(float) for s in attrs}; me.t = R('I.u32', 'u4').reshape(-1, 3).astype(int)
    v = property(lambda me: me.a['POSITION'], lambda me, x: me.a.__setitem__('POSITION', x))
    def keep(me, tri):
        me.t = me.t[tri]; used = np.unique(me.t); to = np.full(len(me.v), -1); to[used] = np.arange(len(used)); me.a = {s: x[used] for s, x in me.a.items()}; me.t = to[me.t]
    def add(me, v, n, uv, j, w, t):
        b = len(me.v); m = len(v); new = dict(POSITION=v, NORMAL=n, TEXCOORD_0=uv, JOINTS_0=j, WEIGHTS_0=w); me.a = {s: np.r_[x, new[s] if s in new else np.zeros((m, x.shape[1]))] for s, x in me.a.items()}; me.t = np.r_[me.t, t + b]
    def save(me):
        for s, x in me.a.items(): x.astype('f4').tofile(f'{me.base}_{s}.full')
        me.t.astype('u4').tofile(f'{me.base}_I.full')


def loops(t, key):
    """Open edges, as rings of points."""
    e = {}; out = []
    for a, b in np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]):
        k = (key[b], key[a])
        if k in e: del e[k]
        else: e[(key[a], key[b])] = (a, b)
    nxt = {k[0]: (k[1], v[0]) for k, v in e.items()}
    while nxt:
        s = next(iter(nxt)); q, r = s, []
        while q in nxt: q_, i = nxt.pop(q); r.append(i); q = q_
        out.append(r)
    return out


class Head:
    def __init__(me, k, near, far, hair, body, neck):
        me.k, me.near, me.far, me.hair, me.neck, me.o = k, near, far, hair, neck, HAIR6[k]; h = dict(v=near.v, uv=near.a['TEXCOORD_0']); me.M = marks(h); me.eye = me.M['eye']; me.r = np.random.default_rng(sum(map(ord, k)) * 11); me.line = Line(k, me.eye); me.body = BVHTree.FromPolygons(body.v.tolist(), body.t.tolist())
        me.names = None
    def tail(me, p):
        """Triangles of tail, puff or bun and what ties them."""
        uv, c = p.a['TEXCOORD_0'], islands(p.a['TEXCOORD_0'], p.t); out = np.zeros(len(p.v), bool)
        for i in np.unique(c):
            m = c == i; z = p.v[m]
            if z[:, 2].max() < .035 and z[:, 1].min() > me.neck[1] - .25 and m.sum() > 5 and uv[m][:, 1].std() < .2 and not (uv[m].min(0)[0] < .3 and uv[m].max(0)[0] > .7): out |= m
        return out[p.t].any(1)
    def patch(me, p, loose=False):
        """Closes what the tail left open at the back of the head."""
        for r in loops(p.t, weld(p.v)):
            v = p.v[r]
            if len(r) < 4 or v[:, 2].max() > .02 or v[:, 1].mean() < me.eye[1] - .06 or np.ptp(v, 0).max() > .09: continue
            # hair beside the hole lends its paint
            n = unit(p.a['NORMAL'][r].mean(0)) if not loose else unit(v.mean(0) - p.v.mean(0)); m = v.mean(0) + n * (np.linalg.norm(v - v.mean(0), axis=1).mean() ** 2 / .15 + .0005); uv = np.repeat(me.dark[None], len(r) + 1, 0); i = np.arange(len(r)); j = np.r_[p.a['JOINTS_0'][r], p.a['JOINTS_0'][r[:1]]]; w = np.r_[p.a['WEIGHTS_0'][r], p.a['WEIGHTS_0'][r[:1]]]; t = np.stack([np.roll(i, -1), i, np.full(len(r), len(r))], 1); p.add(np.r_[v, m[None]], np.r_[unit(p.a['NORMAL'][r] * .5 + n), n[None]], uv, j, w, t)
    def sheet(me, p, X, soft=3):
        """X: rows x columns x 3, seen from outside with the columns running to the right of the person's left.. Two sides."""
        m, n, _ = X.shape; du = np.gradient(X, axis=1); dv = np.gradient(X, axis=0); N = unit(np.cross(du, -dv)); i, k = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing='ij'); a = (i * n + k).ravel(); t = np.r_[np.stack([a, a + n, a + 1], 1), np.stack([a + 1, a + n, a + n + 1], 1)]
        mid = np.array([0, 0, .03]); out = ((X - mid) * N * [1, 0, 1]).sum(-1).mean()
        if out < 0: N = -N; t = t[:, ::-1]
        s = np.cumsum(np.r_[0, np.linalg.norm(np.diff(X, axis=0), axis=2).mean(1)]); s /= s[-1]; u = np.linspace(0, 1, n); uv = np.stack([np.broadcast_to(RECT[0] + (RECT[2] - RECT[0]) * u, (m, n)), np.broadcast_to((RECT[1] + (RECT[3] - RECT[1]) * s)[:, None], (m, n))], -1)
        y = X[..., 1].ravel() - me.neck[1]; hw = np.stack([np.interp(-y, [-a for a, _ in HEADW], [b[c] for _, b in HEADW]) for c in range(3)], 1); hw /= hw.sum(1)[:, None]; names = me.names[id(p)]; J = np.zeros((m * n, 4)); J[:, :3] = [names.index('head'), names.index('neck'), names.index('chest')]; W = np.c_[hw, np.zeros(m * n)]
        V = X.reshape(-1, 3); N = N.reshape(-1, 3); uv = uv.reshape(-1, 2); th = .004; edge = np.zeros((m, n)); edge[:, 1:-1] = 1; edge = edge.ravel()[:, None]
        p.add(V, N, uv, J, W, t); p.add(V - N * th * edge, unit(-N), uv, J, W, t[:, ::-1])
    def long(me, p, L, cols, rows):
        """L: how far below the neck joint it ends."""
        o = me.o; y0 = me.eye[1] + .078; y1 = me.neck[1] - L; w = o.get('round', 90); a = np.radians(np.linspace(-w, w, cols)); ys = np.r_[np.linspace(y0, me.eye[1] - .05, rows // 3, endpoint=False), np.linspace(me.eye[1] - .05, y1, rows - rows // 3)]; X = np.zeros((rows, cols, 3)); c = np.array([0, 0., .000])
        down = .050 * step(95, 130, abs(np.degrees(a)))          # beside the face it begins lower, below the hair that is combed over it
        R = np.zeros((rows, cols)); YS = ys[:, None] - down[None] * np.clip((ys - me.eye[1] + .05) / (y0 - me.eye[1] + .05), 0, 1)[:, None]
        for i in range(rows):
            for k, b in enumerate(a):
                y = YS[i, k]
                d = Vector((np.sin(b), 0, -np.cos(b))); hit = me.skull.ray_cast(Vector((c[0], y, c[2])) + d * .2, -d, .2); R[i, k] = .2 - hit[3] if hit[0] is not None else 0
        low = ys < me.eye[1] + .004; top = ~low
        for k in range(cols): R[:, k] = gaussian_filter1d(R[:, k], .7)
        R[top] = gaussian_filter1d(R[top], 1.0, axis=1); wide = np.maximum.accumulate(R, axis=0)
        t = np.clip((y0 - ys) / (y0 - y1), 0, 1)[:, None]; fall = np.clip((me.eye[1] - .02 - ys) / .12, 0, 1)[:, None]; off = -.005 + (.0185 if o.get('round', 90) > 100 else .0150) * step(0, .075, y0 - ys)[:, None]; edge = step(.86, 1, abs(np.linspace(-1, 1, cols)))[None]; off = off - (off + .004) * edge * step(-.03, .0, ys - me.eye[1])[:, None]; bob = w > 100; fall = fall * (0 if bob else 1); r = np.where(low[:, None], wide * (1 - .05 * fall), R); r = gaussian_filter1d(r, rows / (11 if L > .05 else 6), axis=0, mode='nearest') * step(.0, .03, me.eye[1] + .03 - ys)[:, None] + r * (1 - step(.0, .03, me.eye[1] + .03 - ys)[:, None]); r = r + off
        side = abs(np.sin(a))[None]; wav = o.get('wavy', 0) * np.sin(t * o.get('turns', 3) * 2 * np.pi + 1.3 * np.sin(a * 3)[None]) * step(.25, .6, t)
        x = r * np.sin(a) * (1 - .10 * fall) + wav * .5; z = c[2] - r * np.cos(a) - wav * .6
        # locks of different thickness
        ph = me.r.uniform(0, 6.3, 3); z -= (.0022 * np.sin(a * 11 + ph[0]) + .0016 * np.sin(a * 19 + ph[1])) * step(.1, .5, t); X[..., 0] = x; X[..., 1] = YS; X[..., 2] = z
        # over neck, shoulders and back, and never into the shirt: seen from behind
        ends = (.018 * np.sin(a * 2.3 + ph[2]) + .010 * np.sin(a * 7) + o.get('layer', .03) * abs(np.sin(a)) ** 3)[None] * step(.55, 1, t) * min(1, .25 + L / .15 if L > 0 else .25); X[..., 1] += ends
        front, rear = np.full((rows, cols), -9.), np.full((rows, cols), 9.)
        for i in range(rows):
            for k in range(cols):
                q = X[i, k].copy(); back = me.behind(q[0], q[1])
                if q[2] >= .01 and L > .05 and q[1] < me.neck[1] + .03:          # in front of the shoulder
                    hit = me.body.ray_cast(Vector((q[0], q[1], .5)), Vector((0, 0, -1)), .6)
                    if hit[0] is not None: front[i, k] = hit[0][2] + .011
                elif back is not None and q[2] < .01: rear[i, k] = back - .009 - .004 * np.cos(a[k])
        fore = X[..., 2] >= .01; front = maximum_filter(front, 3); rear = minimum_filter(rear, 3); X[..., 2] = np.where(fore, np.maximum(X[..., 2], front), np.minimum(X[..., 2], rear))          # the edge of a collar may lie between two columns
        b = X[..., 2]
        for _ in range(3 if w < 100 or L < .05 else 0): b = np.minimum(b, gaussian_filter1d(gaussian_filter1d(b, 1.0, axis=0, mode='nearest'), .8, axis=1, mode='nearest') * .6 + b * .4) if True else b
        # the way down is smooth: from the head to the back hair does not jump
        z = X[..., 2].copy()
        for i in range(rows - 2, -1, -1): slope = .95 * (ys[i] - ys[i + 1]); z[i] = np.where(low[i] & (z[i + 1] < .01), np.minimum(z[i], z[i + 1] + slope), z[i])
        X[..., 2] = np.minimum(z, b) * .5 + gaussian_filter1d(np.minimum(z, b), 1.2, axis=0, mode='nearest') * .5; me.sheet(p, X)
    def behind(me, x, y):
        """Where the back of somebody is at this height."""
        hit = me.body.ray_cast(Vector((x, y, -.5)), Vector((0, 0, 1)), .62)
        return None if hit[0] is None or hit[0][2] > .06 else hit[0][2]
    def lock(me, p, s, L, cols, rows, width=.056):
        """Hair that falls in front of the shoulder, from behind the ear on side s."""
        y0, y1 = me.eye[1] - .012, me.neck[1] - L; ys = np.linspace(y0, y1, rows); X = np.zeros((rows, cols, 3)); g = np.linspace(-1, 1, cols); ph = me.r.uniform(0, 6.3, 2); nk = me.neck[1]
        mx = np.interp(-ys, [-y0, -(y0 - .05), -(nk + .03), -(nk - .03), -(nk - .12), -(nk - .3)], [.071, .078, .083, .087, .079, .074]); mz = np.interp(-ys, [-y0, -(y0 - .05), -(nk + .04), -(nk + .005), -(nk - .03)], [-.014, -.006, .012, .045, .060])
        for i, y in enumerate(ys):
            w = width * np.interp((y0 - y) / (y0 - y1), [0, .25, .6, .85, 1], [.45, .85, 1, .62, .16])
            for k, q in enumerate(g):
                turn = np.radians(np.interp(y, [nk - .04, nk + .05], [12, 62])); x = mx[i] - q * w / 2 * np.cos(turn) + .0055 * np.sin(y * 42 + ph[0]) + .0025 * np.sin(y * 95 + ph[1] + q); z = mz[i] + q * w / 2 * np.sin(turn) + .007 * (1 - q * q); hit = me.body.ray_cast(Vector((s * x, y, .5)), Vector((0, 0, -1)), .6)
                if hit[0] is not None and y < nk + .02: z = max(z, hit[0][2] + .007 + .006 * (1 - q * q))
                X[i, k] = s * x, y, z
        for q in range(3): X[..., 2] = np.maximum(X[..., 2], gaussian_filter1d(gaussian_filter1d(X[..., 2], 1.1, axis=0, mode='nearest'), .7, axis=1, mode='nearest'))
        X[..., 0] = gaussian_filter1d(X[..., 0], .8, axis=0, mode='nearest')
        if s > 0: X = X[:, ::-1]
        me.sheet(p, X)
    def lift(me, v, uv):
        """Hair has a height of its own. Nothing where skin is."""
        H = me.o.get('volume', 0) / 1000; over = me.line.over(v); turn = abs(me.line.turn(v)); y = v[:, 1] - me.eye[1]; c = np.array([0, me.eye[1] + .012, .035]); d = unit((v - c) * [1, 1, 1.]); ear = (abs(abs(uv[:, 0] - .5) - .257) < .045) & (uv[:, 1] > .27) & (uv[:, 1] < .44); crown = step(-.012, .050, y); share = step(0, 42, over) * np.where(turn < 92, 1, 1.) * crown * (1 - .45 * step(.0, .06, -v[:, 2] - .02)) * ~ear
        return v + d * (share * H)[:, None] * ([1, 1.1, 1] if True else 1)
    def ears(me, p, mm):
        uv, v = p.a['TEXCOORD_0'], p.v; c = abs(uv[:, 0] - .5); w = step(.050, .030, abs(c - .257)) * step(.27, .30, uv[:, 1]) * step(.44, .415, uv[:, 1]) * (abs(v[:, 0]) > .04); p.v = v - np.sign(v[:, :1]) * [1, 0, 0] * (w * mm / 1000)[:, None]
    def high(me, p, tri):
        """Puff, tail or bun goes up and forward."""
        o = me.o; q = np.zeros(len(p.v), bool); q[np.unique(p.t[tri])] = True; free = Part.__new__(Part); free.a = {s: x.copy() for s, x in p.a.items()}; free.t = p.t.copy(); free.keep(tri); me.patch(free, True)
        # pieces of a bun that lie beside the mouth in the picture were lit like a mouth, red: they get hair from the large piece
        uv = free.a['TEXCOORD_0']; c = islands(uv, free.t)
        for i in np.unique(c):
            m = c == i; lo, hi = uv[m].min(0), uv[m].max(0)
            if lo[0] < .37 and lo[1] > .55: uv[m] = (uv[m] - (lo + hi) / 2) * min(1, .16 / max(hi - lo)) + [.80, .84]
        up, size, lean = o['high']; v = free.v; at = v[v[:, 2] > np.percentile(v[:, 2], 88)].mean(0) if 'root' not in o else np.array(o['root']); a = np.radians(lean); rel = (v - at) * size; rot = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); v = rel @ rot.T + np.array(up) + [0, me.eye[1], 0]; n = free.a['NORMAL'] @ rot.T
        v[:, 0] += o.get('aside', 0) * step(.0, .09, up[1] + me.eye[1] - v[:, 1]); nm = me.names[id(p)]; J = np.zeros((len(v), 4)); J[:, 0] = nm.index('head'); W = np.zeros((len(v), 4)); W[:, 0] = 1; return v, n, free.a['TEXCOORD_0'], J, W, free.t
    def work(me):
        o, near = me.o, me.near; lum = None
        for p in (near, me.far): p.before = p.v.copy(); p.n0 = normals(p.v, p.t, weld(p.v))
        uv = near.a['TEXCOORD_0']; me.skull = BVHTree.FromPolygons(near.v.tolist(), near.t.tolist()); me.dark = np.array([.30, .05]); cut = {id(p): me.tail(p) for p in (near, me.far)}
        for p in (near, me.far) if me.far is not near else (near,):
            tri = cut[id(p)]; held = me.high(p, tri) if 'high' in o else None
            if 'high' in o or 'long' in o: p.keep(~tri); me.patch(p)
            if p is near: me.skull = BVHTree.FromPolygons(p.v.tolist(), p.t.tolist())
            if o.get('ears'): me.ears(p, o['ears'])
            v0 = p.v.copy(); n0 = normals(v0, p.t, weld(v0))
            if o.get('volume'): p.v = me.lift(p.v, p.a['TEXCOORD_0'])
            n = normals(p.v, p.t, weld(v0)); old = p.a['NORMAL']; moved = np.linalg.norm(p.v - v0, axis=1) > 1e-5; p.a['NORMAL'] = np.where(moved[:, None], unit(old + n - n0), old)
            if p is near: me.skull = BVHTree.FromPolygons(p.v.tolist(), p.t.tolist())
            if held: p.add(*held)
            if 'long' in o:
                f = p is not near; me.r = np.random.default_rng(sum(map(ord, me.k)) * 11); me.long(p, o['long'] / 1000, 17 if f else 33, 13 if f else 26)
                for s, L in o.get('locks', ()): me.r = np.random.default_rng(int(7 + s * 3)); me.lock(p, s, L / 1000, 4 if f else 8, 9 if f else 20)
            p.save()
        # large flat locks further away, which told of a tail or a fringe: only the lashes stay
        for h in me.hair if {'long', 'high'} & set(o) else ():
            c = connected_components(coo_matrix((np.ones(len(h.t) * 2), (np.r_[h.t[:, 0], h.t[:, 1]], np.r_[h.t[:, 1], h.t[:, 2]])), shape=(len(h.v),) * 2), False)[1]; keep = np.zeros(len(h.v), bool)
            for i in np.unique(c):
                m = c == i; q = h.v[m]
                if q[:, 2].min() > .085 and abs(q[:, 1] - me.eye[1]).max() < .03: keep |= m
            h.keep(keep[h.t].all(1)); h.save()
        print(me.k, 'points', len(near.v), len(me.far.v), 'triangles', len(near.t), len(me.far.t), 'cards left', [len(h.t) for h in me.hair], flush=True)


if __name__ == '__main__':
    dump, *only = sys.argv[1:]
    for f in sorted(os.listdir(dump)):
        if not os.path.exists(f'{dump}/{f}/parts.json'): continue
        j = json.load(open(f'{dump}/{f}/parts.json')); neck = np.array(next(b['w'] for b in j['bones'] if b['n'] == 'neck')); got = {}
        for p in j['parts']:
            k = p['mat'].split('_')[-1]; kind = p['mat'].split('_')[0]
            if f == 'student_f' and p['mat'] in ('CLOTH', 'TRIM'): k, kind = 'f1', 'BODY'
            if k not in HAIR6 or not p['node'].startswith(('Crowd', 'Far', 'Student')): continue
            far = p['node'].startswith('Far'); q = Part(f"{dump}/{f}/{p['id']}", p['attrs']); q.names = p['joints']; got.setdefault(k, {}).setdefault(kind + ('far' if far else ''), []).append(q)
        for k, g in got.items():
            if only and k not in only: continue
            far = g.get('SKINfar', g['SKIN'])[0]; H = Head(k, g['SKIN'][0], far, g.get('HAIR', []) + g.get('HAIRfar', []), g['BODY'][0], neck); H.names = {id(q): q.names for q in (g['SKIN'][0], far)}; H.work()

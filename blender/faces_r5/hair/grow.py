"""grow.py [who ...] : lays strands over the painted hair of every head -> made/WHO.npz. The hair that is modelled and painted on the head gives the shape,
so the near version has the outline of the far one. Each strand card starts somewhere on it, runs along the way the hair is combed and ends in thin tips."""
import sys, bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from heads import *
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from looks import DROP, HAIR6
from line5 import Line, SPEC
from shape5 import marks
from PIL import ImageFilter
BUZZ = ('m7', 'm8', 'm11', 'm12')
from strands import COLUMNS, W as TW
# Combed how. tie: where it is held together, tail: which way it leaves there; bun: centre and size; part: where it is parted (x); fringe: runs forward from the crown
STYLE = {
    'f1': dict(kind='loose', part=.025, over=.035), 'f3': dict(kind='loose', part=-.018, over=.03), 'f5': dict(kind='loose', part=.03, over=.014), 'f7': dict(kind='loose', part=-.022, over=.014), 'f10': dict(kind='loose', part=-.026, over=.02),
    'f2': dict(kind='tied', tail=(0, .45, -.9), wavy=.004, over=.018), 'f6': dict(kind='tied', tail=(0, .35, -.94), over=.025), 'f12': dict(kind='tied', bun=.040, part=.02, over=.012),
    'f4': dict(kind='tucked', part=.020, over=.03), 'f8': dict(kind='tucked', part=-.022, over=.03), 'f9': dict(kind='tucked', part=.025, over=.03, wavy=.004), 'f11': dict(kind='tucked', part=.003, over=.03, wavy=.003),
    'm1': dict(kind='short', top=.032, lift=.50, side=.011, quiff=.5), 'm2': dict(kind='short', top=.026, lift=.45, side=.007), 'm3': dict(kind='short', top=.034, lift=.34, side=.010, sweep=-.8), 'm4': dict(kind='short', top=.040, lift=.24, side=.026, fringe=True),
    'm5': dict(kind='short', top=.032, lift=.34, side=.012, sweep=.9), 'm6': dict(kind='short', top=.024, lift=.32, side=.009, sweep=.5), 'm7': dict(kind='short', top=.036, lift=.36, side=.006, sweep=-.9), 'm8': dict(kind='short', top=.012, lift=.10, side=.006),
    'm9': dict(kind='short', top=.045, lift=.12, side=.024, part=.03), 'm10': dict(kind='short', top=.040, lift=.30, side=.022, back=True), 'm11': dict(kind='short', top=.026, lift=.42, side=.006, quiff=.4), 'm12': dict(kind='short', top=.024, lift=.45, side=.006, quiff=-.3)}
unit = lambda a: a / (np.linalg.norm(a) + 1e-9)
DOWN = np.array([0, -1., 0])
class Grower:
    def __init__(me, k, h):
        me.k, me.h, me.st, s = k, h, STYLE[k], h['skin']; me.r = np.random.default_rng(sum(map(ord, k)) * 7)
        me.v, me.t, me.uv = s['v'].astype(float), s['t'], s['uv']; me.bvh = BVHTree.FromPolygons(me.v.tolist(), me.t.tolist())
        me.n = me.smooth(s); im = Image.open(s['tex']).convert('RGB'); me.img = np.asarray(im.resize((256, 256), Image.BOX)).astype(float) / 255; me.soft = np.asarray(im.resize((256, 256), Image.BOX).filter(ImageFilter.GaussianBlur(6))).astype(float) / 255
        me.girl = k[0] == 'f'; me.way = None
        if 'high' in HAIR6.get(k, {}):          # where hair6.py put the tail or the bun
            (_, up, back), _, lean = HAIR6[k]['high']; e = marks(s)['eye'][1]; T = np.array([0, e + up, back]); me.st = {**me.st, 'tie': tuple(T)}
            if 'bun' in me.st: a = np.radians(lean); me.st['bun'] = (tuple(T + np.array([0, np.sin(a), -np.cos(a)]) * .026), me.st['bun'])
        me.eye = h['head'][1] + (.040 if me.girl else .049)
        # hair: dark and high up at the back; skin: the cheeks
        P, N, D0, _ = me.scatter(20000); hi = (P[:, 1] > me.eye + .02) & (P[:, 2] < h['head'][2] + .03); ck = (abs(P[:, 0]) < .055) & (abs(P[:, 1] - me.eye + .045) < .015) & (P[:, 2] > h['head'][2] + .06)
        me.Lh, me.Ls = np.median(D0[hi]), np.percentile(D0[ck], 78); me.base = np.median(me.colour[hi], 0); me.top = P[:, 1].max()
        me.edge = Line(k, marks(s)['eye']) if k in SPEC else None; me.sway = (sum(map(ord, k)) % 7)
        me.parts = []; me.nv = 0; me.fringe = .012
    def smooth(me, s):
        q, inv = np.unique(np.round(me.v, 4), axis=0, return_inverse=True); inv = inv.reshape(-1); a = np.cross(me.v[me.t[:, 1]] - me.v[me.t[:, 0]], me.v[me.t[:, 2]] - me.v[me.t[:, 0]]); n = np.zeros((len(q), 3))
        for i in range(3): np.add.at(n, inv[me.t[:, i]], a)
        n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12); return n[inv]
    def scatter(me, count):
        a, b, c = (me.v[me.t[:, i]] for i in range(3)); area = np.linalg.norm(np.cross(b - a, c - a), axis=1); me.area = area.sum() / 2; i = me.r.choice(len(area), count, p=area / area.sum()); u, w = me.r.random(count), me.r.random(count); f = u + w > 1; u[f], w[f] = 1 - u[f], 1 - w[f]; B = np.stack([1 - u - w, u, w], 1)
        P = np.einsum('ij,ijk->ik', B, me.v[me.t[i]]); N = np.einsum('ij,ijk->ik', B, me.n[me.t[i]]); U = np.einsum('ij,ijk->ik', B, me.uv[me.t[i]]); me.colour = sample(me.img, U); return P, N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9), me.colour @ [.3, .5, .2], U
    def density(me, P, L, U):
        """1 where there is hair, 0 on skin."""
        P = np.atleast_2d(P); C = sample(me.img, U); red = (C[:, 0] - C[:, 2]) / (C[:, 0] + .02); L = L + np.clip((red - .46) / .08, 0, 1) * (L > .20) * (P[:, 1] < me.eye + .03) * (P[:, 1] > me.eye - .10); d = np.clip((me.Ls * .92 - L) / (me.Ls * .92 - me.Lh * 1.6 - .01), 0, 1); z = P[:, 2] - me.h['head'][2]
        d = np.where((abs(P[:, 0]) < .062) & (z > .045) & (P[:, 1] < me.eye + (.010 if me.st.get('fringe') and me.girl else .026)) & (P[:, 1] > me.eye - .16), 0, d)
        d = np.where((P[:, 1] < me.eye - (.075 if me.st['kind'] != 'loose' else .11)) & (z > -.045 if me.st['kind'] != 'loose' else (z > .0) & (abs(P[:, 0]) < .055)), 0, d)
        if me.st['kind'] != 'loose': d = np.where((abs(P[:, 0]) > .052) & (z > -.032) & (z < .018) & (P[:, 1] < me.eye + (-.008 if me.girl else .006 if me.st.get('side', 0) < .02 else -.012)) & (P[:, 1] > me.eye - .070), 0, d)
        if not me.girl: d = np.where(P[:, 1] < me.eye - .085, 0, d)
        d = np.where((U[:, 0] < .16) & (U[:, 1] > .6), 0, d); return np.where((U[:, 0] > .635) & (U[:, 1] > .81), 1., d) if 'long' in HAIR6.get(me.k, {}) else d
    def on(me, p):
        """The next point of the head: place, normal, hair there, and the corner of the mesh beside it."""
        q, _, i, far = me.bvh.find_nearest(Vector(p)); t = me.t[i]; q = np.array(q); a, b, c = me.v[t]; e0, e1, e2 = b - a, c - a, q - a; d00, d01, d11, d20, d21 = e0 @ e0, e0 @ e1, e1 @ e1, e2 @ e0, e2 @ e1; k = d00 * d11 - d01 * d01 + 1e-18; y = (d11 * d20 - d01 * d21) / k; z = (d00 * d21 - d01 * d20) / k; B = np.clip([1 - y - z, y, z], 0, 1)
        n = unit(B @ me.n[t]); u = B @ me.uv[t]; return q, n, float(me.density(q, sample(me.img, u[None]) @ [.3, .5, .2], u[None])[0]), t[int(np.argmax(B))], far
    def comb(me, p, n):
        """Which way the hair lies at a place."""
        if me.way is not None: w = me.way(p); return unit(w - n * (w @ n))
        st, r = me.st, me.r
        top = max(0, n[1]) ** 1.5; z = p[2] - me.h['head'][2]; C = np.array([.008, me.top, me.h['head'][2] - (.045 if me.girl else .055)]); rad = unit((p - C) * [1, 0, 1])
        side = lambda: unit(np.array([np.sign(p[0] - st['part'] + 1e-6), 0, -.35 if me.girl else .3]))
        if st['kind'] == 'loose':
            w = DOWN * 1. + top * 2.2 * (side() * .85 + rad * .25 if st['part'] is not None else rad)
            if st['part'] is not None:          # above the forehead hair leaves the parting to both sides, like a curtain
                f = np.clip((z - .040) / .025, 0, 1) * np.clip((p[1] - me.eye - .040) / .015, 0, 1); w = w * (1 - f) + f * (side() * 1.25 + DOWN * .42)
        elif st['kind'] == 'tucked':          # from the parting back over the ears, then down
            if p[1] < me.eye - .03 or (p[2] < .004 and p[1] < me.eye + .055): w = DOWN + np.array([0, 0, -.05]); f = 0
            else: f = np.clip((z - .0) / .05, 0, 1); w = np.array([0, -.38 - .5 * (1 - top), -1.]) * (1 - .35 * f * top) + side() * [1, 0, 0] * (.35 + 1.1 * f) * top
        elif st['kind'] == 'tied':
            T = np.array(st['tie']); bun = st.get('bun')
            if bun is not None and np.linalg.norm(p - bun[0]) < bun[1]: a = unit(np.array([.25, .35, -1.])); w = np.cross(a, p - np.array(bun[0])); w = unit(w) + .25 * unit(np.array(bun[0]) - p)
            elif bun is None and (p - T) @ st['tail'] > 0: w = DOWN + 1.5 * unit(np.array(st['tail'])) * np.exp(-np.linalg.norm(p - T) / .025)
            else:
                w = unit(T - p)
                if st.get('fringe') and z > .052: w = DOWN + 1.5 * top * rad
                elif st.get('part') is not None and z > .03: f = np.clip((z - .03) / .05, 0, 1); w = unit(w + f * (side() * [1, 0, 0] * 1.3 + DOWN * .5))
        else:
            if st.get('part') is not None: w = DOWN + 2.2 * top * (side() * .9 + rad * .3)
            elif st.get('back'): w = DOWN * .6 + np.array([.12 * np.sign(p[0]), 0, -1.]) * 1.4
            else:
                w = DOWN + 2.4 * top * rad + (np.array([0, 0, -.35]) if z < .05 else 0); f = float(np.clip((z - .01) / .05, 0, 1) * np.clip((p[1] - me.eye - .035) / .02, 0, 1))
                if 'sweep' in st: w = w * (1 - .55 * f) + f * np.array([st['sweep'] * 1.3, -.1, .15])
                if 'quiff' in st: w = w * (1 - f) + f * np.array([st['quiff'], .8, -.9])
        w = w - n * (w @ n); return unit(w)
    def card(me, p, col, length, width, h0, h1, tone, free=.0, wave=0., start=0., steps=None, lift=0., turn=0., tip=.35, bow=.22):
        """One card from the surface point p. h0, h1: height over the head at the root and further on; free: how far it may hang beyond the painted hair."""
        r = me.r; q, n, d, c, _ = me.on(p)
        if me.edge and me.way is None and col == 'dense' and -30 < me.edge.over(q)[0] < 24: col, width = 'middle', width * .55          # no broad strand next to the skin
        n_steps = steps or max(3, int(round(length / .019))); ds = length / n_steps; rows = []; w = me.comb(q, n); gone = 0.; air = False; ph = r.uniform(0, 6.28); pos = q
        if turn: s = np.cross(n, w); w = unit(w * np.cos(turn) + s * np.sin(turn))
        for i in range(n_steps + 1):
            t = i / n_steps; s = np.cross(n, w); hgt = .0009 + h0 + (h1 - h0) * min(1, t * 2.5) + lift * length * t * (1.15 - .6 * t); rows.append((pos + n * hgt + s * wave * np.sin(ph + t * length / .021) * t, n, s, w, c))
            if i == n_steps: break
            nxt = pos + w * ds
            if not air:
                q, m, d, c2, far = me.on(nxt)
                if far > ds * .55 or m @ n < -.1: air = True
                else:
                    pos, n, c = q, unit(n * .35 + m), c2; v = me.comb(pos, n); v = unit(v * np.cos(turn * .5) + np.cross(n, v) * np.sin(turn * .5)); w = unit(w * .45 + v - n * ((w * .45 + v) @ n))
            # Nothing hangs over eyes, nose and cheeks: a fringe ends at the brows, in tips of many lengths.
            if me.girl and nxt[2] > me.h['head'][2] + .035 and nxt[1] < me.eye + me.fringe + .010 * np.sin(p[0] * 190) + .006 * np.sin(p[0] * 530 + 1) and abs(nxt[0]) < .050: break
            if air: pos = nxt; w = unit(w + DOWN * .35); n = unit(n - w * (n @ w))
            if air or d < .25:
                gone += ds
                if gone > free: break
        m = len(rows)
        if m < 3: return False
        a, b, *_ = COLUMNS[col]; mid = r.uniform(.0, 1); u0, u1 = a / TW, b / TW
        if col in ('dense', 'middle', 'line', 'wispy'): f = r.uniform(*((.22, .40) if col == 'line' else (.38, .65))); o = r.uniform(0, 1 - f); u0, u1 = u0 + (u1 - u0) * o, u0 + (u1 - u0) * (o + f)
        if col == 'tuft': f = r.uniform(.6, .9); o = (1 - f) * r.random(); u0, u1 = u0 + (u1 - u0) * o, u0 + (u1 - u0) * (o + f)
        if r.random() < .5: u0, u1 = u1, u0
        V, N, U, Cc, J = [], [], [], [], []
        for e, u in ((-.5, u0), (.5, u1)):          # one side after the other, which packs best
            for i, (x, n_, s, w_, c) in enumerate(rows[::1 if e < 0 else -1]):
                t = i / (m - 1); t = t if e < 0 else 1 - t; ww = width * (.75 + .25 * min(1, t * 4)) * (1 - tip * t ** 2)
                V.append(x + s * e * ww - n_ * abs(e) * ww * .07); N.append(unit(n_ + s * e * 2 * bow)); U.append((u, start + (1 - start) * t)); Cc.append(tone * (.80 + .20 * min(1, t * 3))); J.append(c)
        i = np.arange(m - 1); a_, b_, c_, d_ = i + me.nv, i + 1 + me.nv, me.nv + 2 * m - 1 - i, me.nv + 2 * m - 2 - i; T = np.stack([a_, b_, c_, c_, b_, d_], 1).reshape(-1, 3); me.nv += 2 * m; me.parts.append((V, N, U, Cc, J, T, m)); return True
    def inside(me, p):
        """0 at the edge of the hair, 1 a finger further in."""
        q, _, i, _ = me.bvh.find_nearest(Vector(p)); t = me.t[i]; u = me.uv[t].mean(0); l = sample(me.soft, u[None])[0] @ [.3, .5, .2]; return float(np.clip((me.Ls * .55 - l) / (me.Ls * .55 - me.Lh * 1.15 - .004), 0, 1))
    def seeds(me, count, gap, lo=.5, hi=1.01, where=None, near=False):
        P, N, L, U = me.scatter(count * 14 + 4000); d = me.density(P, L, U); ok = (d >= lo) & (d <= hi)
        if where is not None: ok &= where(P, N)
        if me.edge and not near: ok &= ~((me.edge.over(P) < ((9 if me.st['kind'] in ('tied', 'tucked') else 3) if me.girl else 6) + 4 * np.sin(P[:, 0] * 420 + me.sway)) & (me.edge.over(P) > -25) & (abs(me.edge.turn(P)) < me.edge.o['cut']))          # the first finger's width belongs to single hairs
        P = P[ok]; keep, grid = [], {}
        for p in P:
            c = tuple((p / gap).astype(int)); near = [q for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) for q in grid.get((c[0] + x, c[1] + y, c[2] + z), ())]
            if any(np.sum((p - q) ** 2) < gap * gap for q in near): continue
            grid.setdefault(c, []).append(p); keep.append(p)
            if len(keep) >= count: break
        return keep
    def beside(me, count, gap, reach=.011):
        """Places in the hair right next to the skin of the face, and how steeply a strand from there has to turn to lie over the cheek."""
        P, N, L, U = me.scatter(60000); d = me.density(P, L, U); z = P[:, 2] - me.h['head'][2]; zone = (z > -.004) & (abs(P[:, 0]) > np.where(P[:, 1] > me.eye + .025, .047, .030)) & (P[:, 1] > me.eye - .092) & (P[:, 1] < me.eye + .075); skin = P[zone & (d < .15) & (abs(P[:, 0]) < .075)]; hair = P[zone & (d > .55)]; out, grid = [], {}
        for p in hair:
            q = skin[np.argmin(((skin - p) ** 2).sum(1))]; far = np.linalg.norm(q - p)
            if far > reach: continue
            c = tuple((p / gap).astype(int))
            if any(np.sum((p - o) ** 2) < gap * gap for x in (-1, 0, 1) for y in (-1, 0, 1) for z_ in (-1, 0, 1) for o in grid.get((c[0] + x, c[1] + y, c[2] + z_), ())): continue
            grid.setdefault(c, []).append(p); out.append(p)
            if len(out) >= count: break
        return out
    def group(me, p):
        """Hairs side by side lean the same way, those a finger further on another way. -1 to 1."""
        return float(np.sin(p[0] * 260 + me.sway) * .55 + np.sin(p[0] * 610 + p[1] * 200 + 2 * me.sway) * .45)
    def front(me):
        """A fringe one can see through (f1), or hair swept over the forehead from the parting (f10)."""
        r = me.r
        if not me.edge: return          # f5, f9 and m9: more strands over the rim of hair swept to one side made it look like a saw
        on = lambda a, b, lo, hi: (lambda P, N: (lambda o, t: (o > a) & (o < b) & (t > lo) & (t < hi))(me.edge.over(P), me.edge.turn(P)))
        if me.st['kind'] in ('tied', 'tucked'):          # thin locks that came loose in front of the ears
            for s in (-1, 1):
                out = r.uniform(-.1, .35); me.way = lambda p: np.array([s * .12, -1, out + .35 * np.sin(p[1] * 60 + s)])
                for p in me.seeds(int(r.integers(8, 14)), .0026, -1, 2, where=on(-1, 9, *sorted((s * 52, s * 70))), near=True): me.card(p, ('wispy', 'fly')[int(r.integers(2))], r.uniform(.035, .115 if me.st['kind'] == 'tied' else .085), r.uniform(.0025, .0045), .0008, r.uniform(.002, .0045), 1., .12, .0026, tip=.5, steps=8, turn=r.normal(0, .09))
            me.way = None; return
        if me.k != 'f10': return
        if me.k == 'f1':
            me.fringe = -.003; me.way = lambda p: np.array([.22 * np.tanh(p[0] / .03) + .16 * np.sin(p[0] * 300), -1, .0])
            for p in me.seeds(250, .0026, .3, where=on(3, 26, -33, 33), near=True): me.card(p, ('wispy', 'middle', 'middle')[int(r.integers(3))], r.uniform(.070, .125), r.uniform(.0014, .0032), .0010, r.uniform(.0035, .0060), float(np.clip(r.normal(1, .06), .85, 1.15)), .09, .0012, tip=.5, steps=6, turn=r.normal(0, .15))
            for p in me.seeds(34, .008, .3, where=on(2, 16, -38, 38), near=True): me.card(p, 'fly', r.uniform(.05, .09), r.uniform(.004, .008), .0012, r.uniform(.004, .007), 1., .09, .002, tip=.3, steps=6, turn=r.normal(0, .25))
        else:
            me.fringe = .020; me.way = lambda p: np.array([1.25, -.50 - 9 * max(p[0] - me.st['part'], 0), .0])
            for p in me.seeds(150, .0050, .3, where=on(5, 28, -32, 22), near=True): me.card(p, 'middle' if r.random() < .6 else 'dense', r.uniform(.060, .098), r.uniform(.006, .011), .0010, r.uniform(.0030, .0060), float(np.clip(r.normal(1, .06), .85, 1.15)), .06, .0012, tip=.5, steps=7, turn=r.normal(0, .09))
            for p in me.seeds(40, .008, .3, where=on(5, 20, -28, 30), near=True): me.card(p, 'wispy', r.uniform(.05, .09), r.uniform(.004, .008), .0012, r.uniform(.004, .007), 1., .06, .002, tip=.5, steps=7, turn=r.normal(.08, .2))
        me.way = None; me.fringe = .012
    def veil(me, count, gap=.0052, long=(.035, .085), turn=.30):
        """Thin locks and single hairs in front of the edge of the hair, out over temples and cheeks. Most stay close, a few go a finger's width."""
        r = me.r
        for p in me.beside(count, gap):
            k = r.random(); col, w = ('wispy', r.uniform(.0035, .0065)) if k < .62 else ('middle', r.uniform(.003, .005)) if k < .84 else ('fly', r.uniform(.003, .007)); L = r.uniform(*long)
            # it starts further up in the hair, so its root is not seen
            q, n, *_ = me.on(p); up = me.on(q - me.comb(q, n) * L * r.uniform(.25, .5))[0]; me.card(up, col, L, w, .0012, r.uniform(.0018, .0050), float(np.clip(r.normal(1, .07), .8, 1.2)), .075, .0015, turn=-np.sign(p[0]) * abs(r.normal(0, turn)) + r.normal(0, .06), tip=.55, steps=6)
    def line(me, count, gap):
        """Places on the skin just before the hair begins."""
        out = []
        if me.edge: return me.seeds(int(count * 1.3), gap, -1, 2, lambda P, N: (lambda o, t: (o > (6 if me.st['kind'] in ('tied', 'tucked') else -1)) & (o < (16 if me.st['kind'] in ('tied', 'tucked') else 12)) & (t < me.edge.o['cut'] - 4) & ((abs(P[:, 0] - (me.st.get('part') or 9)) > .008) | (not me.girl)))(me.edge.over(P), abs(me.edge.turn(P))), True)
        for p in me.seeds(count, gap, .12, .75, lambda P, N: P[:, 1] > me.eye - .05):
            q, n, d, c, _ = me.on(p); w = me.comb(q, n); q2, _, d2, _, _ = me.on(q + w * .010)
            if d2 > d + .1: out.append(p)
        return out
    def grow(me):
        r, st = me.r, me.st; tone = lambda s=.13: float(np.clip(r.normal(1, s * .45), .8, 1.25))
        if st['kind'] == 'short': me.short()
        else:
            loose = st['kind'] in ('loose', 'tucked'); T = np.array(st.get('tie', (0, 9, 9))); wavy = st.get('wavy', .0015)
            tail = (lambda P, N: (P - T) @ np.array(st['tail']) > 0) if 'tail' in st else (lambda P, N: np.zeros(len(P), bool))
            scalp = lambda P, N: ~tail(P, N)
            crown = lambda P, N: (N[:, 1] > .62) & (P[:, 1] > me.top - .06)
            for p in me.seeds(90, .0095, .4, where=crown): me.card(p, 'dense', r.uniform(.05, .11), r.uniform(.011, .017), .0004, .0014, tone() * .92, .012, .001)
            for p in me.seeds(50, .012, .4, where=crown): me.card(p, 'middle', r.uniform(.05, .10), r.uniform(.009, .012), .0008, .0026, tone(.17), .012, .0015)
            if loose:
                more = 1.5 if me.k == 'f3' or 'long' in HAIR6.get(me.k, {}) else 1          # the longest hair
                for p in me.seeds(int(235 * more), .011 / more ** .5): me.card(p, 'dense', r.uniform(.09, .17), r.uniform(.013, .019), .0006, .002, tone() * .86, st['over'] * r.uniform(.3, 1), wavy)
                for p in me.seeds(int(235 * more), .010 / more ** .5): me.card(p, 'middle', r.uniform(.09, .19), r.uniform(.009, .014), .001, r.uniform(.002, .0055), tone(.17), st['over'] * r.uniform(.4, 1.3), wavy * 1.5)
                for p in me.seeds(130, .011): me.card(p, 'wispy', r.uniform(.08, .16), r.uniform(.008, .013), .002, r.uniform(.005, .009), tone(.2) * 1.05, st['over'] * r.uniform(.8, 1.8), .003)
            else:
                for p in me.seeds(190, .0095, where=scalp): me.card(p, 'dense', r.uniform(.05, .10), r.uniform(.011, .016), .0004, .0012, tone() * .9, .012 * r.random(), .0008)
                for p in me.seeds(120, .011, where=scalp): me.card(p, 'middle', r.uniform(.06, .11), r.uniform(.008, .012), .0008, r.uniform(.0014, .0028), tone(.17), .012 * r.random(), .0012)
                bun = st.get('bun')
                if bun is not None:
                    b = lambda P, N: np.linalg.norm(P - np.array(bun[0]), axis=1) < bun[1]
                    for p in me.seeds(80, .007, .3, where=b): me.card(p, 'dense', r.uniform(.04, .075), r.uniform(.009, .013), .001, r.uniform(.002, .006), tone(.2), .01, .002, bow=.6)
                    for p in me.seeds(26, .011, .3, where=b): me.card(p, 'wispy', r.uniform(.04, .08), .011, .003, .009, tone(.2), .035, .006, lift=.12)
                else:
                    for p in me.seeds(110, .0085, .3, where=tail): me.card(p, 'dense', r.uniform(.07, .13), r.uniform(.011, .017), .0008, r.uniform(.002, .005), tone(.15) * .92, st['over'] * r.uniform(.4, 1.2), wavy * 1.5, bow=.6)
                    for p in me.seeds(80, .010, .3, where=tail): me.card(p, 'middle', r.uniform(.07, .15), r.uniform(.008, .013), .002, r.uniform(.004, .008), tone(.18), st['over'] * r.uniform(.8, 1.8), wavy * 2, bow=.6)
            for p in me.line(230, .0040):
                if me.edge: me.card(p, 'line' if r.random() < .6 else 'wispy', r.uniform(.014, .044), r.uniform(.0030, .0075), .0003, r.uniform(.0008, .0016), tone(.12), .012, .0008, steps=3, turn=r.normal(0, .24) + me.group(p) * .35)
                else: me.card(p, 'line', r.uniform(.020, .038), r.uniform(.0040, .0075), .0003, .0011, tone(.12), .012, .0006, steps=3, turn=r.normal(0, .22))
            me.front()
            if loose: me.veil(330 if me.k == 'f3' else 190)
            else: me.veil(70, .007, (.025, .05), .22)
            # single hairs that got away
            for p in me.seeds(75, .012, where=lambda P, N: P[:, 2] < me.h['head'][2] + .040): me.card(p, 'fly', r.uniform(.03, .085), r.uniform(.005, .012), .001, r.uniform(.003, .008), tone(.2) * 1.05, .03, .006, lift=r.uniform(.02, .16), turn=r.normal(0, .35), tip=0)
        V, N, U, C, J = (np.concatenate([np.array(p[i]) for p in me.parts]) for i in range(5)); T = np.concatenate([p[5] for p in me.parts]); s = me.h['skin']; lin = np.where(me.base < .04045, me.base / 12.92, ((me.base + .055) / 1.055) ** 2.4)
        lum = lin @ [.21, .72, .07]; lin = lin * .75 + lum * np.array([1.12, .98, .90]) * .25; J = J.astype(int)
        np.savez(f'{K}/made/{me.k}.npz', v=V, n=N, uv=U, c=np.clip(C[:, None] * lin[None] * 2.9, 0, 1), t=T, rows=np.array([p[6] for p in me.parts]), j=s['j'][J], w=s['w'][J], names=np.array(s['joints'])); print(me.k, len(me.parts), 'cards', len(V), 'points', len(T), 'triangles; base', np.round(me.base, 3), 'skin', round(float(me.Ls), 2), 'hair', round(float(me.Lh), 2))
    def short(me):
        r, st = me.r, me.st; tone = lambda s=.10: float(np.clip(r.normal(1, s * .4), .8, 1.2)); brow = me.eye + .062
        cap = st.get('cap'); on_top = lambda P, N: (not cap) & (N[:, 1] > .45) & (P[:, 1] > brow - .01); nape = lambda P: (P[:, 1] < me.eye - .030) & (P[:, 2] < me.h['head'][2] - .02) & (st['side'] < .02); beside = lambda P, N: ~on_top(P, N) & ~nape(P) & ((not cap) | (P[:, 1] < me.eye + .030)); L = st['top']; big = L > .02
        buzz = me.k in BUZZ; few = me.k == 'm8'
        for p in me.seeds(0 if few else 150 if big else 190, .0085 if big else .007, .55, where=on_top): me.card(p, 'dense', L * r.uniform(.8, 1.2), r.uniform(.010, .014), .0004, .001, tone() * .85, .006, .001, steps=3, lift=st['lift'] * .2, turn=r.normal(0, .3))
        for p in me.seeds(560 if big else 700 if few else 430, .0036 if not few else .0029, .55, where=on_top):
            e = me.inside(p); e = .35 + .65 * e; me.card(p, 'tuft' if r.random() < .6 * e else 'middle', L * r.uniform(.6, 1.3) * (.55 + .45 * e) * (1 + .45 * me.group(p * 1.7)), r.uniform(.0030, .0055), .0006, .0018 * e, tone(.18), .008 * e, .002, steps=4 if big else 3, lift=st['lift'] * r.uniform(.2, .8) * e * e, turn=r.normal(0, .24) + .38 * me.group(p), tip=.3, bow=.15)
        S = st['side']; firm = (lambda P, N: beside(P, N) & np.array([me.inside(p) > .72 for p in P])) if buzz else beside
        for p in me.seeds(0 if buzz else 430, .0054, .8, where=firm): me.card(p, 'dense', max(S, .011) * r.uniform(1.1, 2.0), r.uniform(.0045, .0075), .0002, .0007, tone(.16) * 1.0, .004, .0006, steps=3 if S > .015 else 2, lift=.03, turn=r.normal(0, .10) + .14 * me.group(p), bow=.08, tip=.6)
        for p in me.seeds(0 if few else 300 if S > .008 else 120, .0058, .85, where=firm): me.card(p, 'middle', S * r.uniform(1.1, 2.1), r.uniform(.0024, .0042), .0003, .0010, tone(.2) * 1.08, .006, .0008, steps=3 if S > .015 else 2, lift=.07 * me.inside(p), turn=r.normal(0, .14) + .18 * me.group(p), bow=.08, tip=.6)
        # the hair line in front is soft; the fade at the sides is painted
        for p in (me.line(260, .0040) if me.edge else me.seeds(260, .0042, .30, .85, where=lambda P, N: (P[:, 1] > me.eye + (.045 if S < .02 else -.07)) & (not cap))): me.card(p, 'line' if r.random() < .55 else 'wispy', r.uniform(.006, .022) * (1 + .5 * me.group(p)), r.uniform(.002, .005), .0002, r.uniform(.0004, .0016), tone(.1), .004, .0006, steps=2, turn=r.normal(0, .30) + .55 * me.group(p), tip=.5)
        for p in me.seeds(0 if L < .018 else 24, .012, .6, where=on_top): me.card(p, 'fly', L * r.uniform(1, 1.5), .007, .001, .003, tone(.2), .015, .003, steps=4, lift=.2, turn=r.normal(0, .7), tip=0)
        if not me.edge: me.front()
        if S > .015: me.veil(90, .006, (.022, .045), .25)
if __name__ == '__main__':
    H = all_heads(); os.makedirs(f'{K}/made', exist_ok=True)
    for k in sys.argv[1:] or H: Grower(k, H[k]).grow()

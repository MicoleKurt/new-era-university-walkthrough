"""shape5.py DUMP [look ...] : gives every head a shape of its own. Reads what pdump.mjs wrote, writes <id>_POSITION.new and _NORMAL.new beside it; put5.mjs puts them in.
The same soft ways hold for the near head, the far head, lashes and glasses, so they stay together. Balls of the eyes are only moved and scaled, and the lids with them."""
import json, os, sys
import numpy as np
from scipy.interpolate import LinearNDInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from looks import *
OLD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../face/looks.json')))
step = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(t) - a) / (b - a), 0, 1))
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
weld = lambda v: np.unique(np.round(v * 1e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()


def normals(v, t, key):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); s = np.zeros((key.max() + 1, 3))
    for i in range(3): np.add.at(s, key[t[:, i]], f)
    return unit(s)[key]


def marks(h):
    """Middle of the eyes, size of this head, line of the mouth, in metres."""
    v, uv = h['v'], h['uv']; ball = np.hypot(uv[:, 0] - .2647, uv[:, 1] - .9307) < .0605; b = [v[ball & (v[:, 0] * s > .01) & (v[:, 2] > .08)] for s in (1, -1)]; c = [(q.min(0) + q.max(0)) / 2 for q in b]; R = np.mean([np.ptp(q[:, 1]) / 2 for q in b]); face = (abs(uv[:, 0] - .5) < .2) & (uv[:, 1] > .15) & (uv[:, 1] < .55)
    at = LinearNDInterpolator(uv[face], v[face]); z = [q[:, 2].max() - R for q in b]; return dict(eye=np.array([(c[0][0] - c[1][0]) / 2, (c[0][1] + c[1][1]) / 2, (z[0] + z[1]) / 2]), R=R, own=[np.array([q[0], q[1], e]) for q, e in zip(c, z)], mouth=float(at(.5, .4115)[1]), ball=ball)


def even(h, M):
    """Both halves of the face become alike: lids hung unevenly and all mouths smiled to one side."""
    v, uv = h['v'], h['uv']; X, Y = uv.T; c = abs(X - .5); zone = (c < .22) & (Y > .17) & (Y < .53); w = step(.21, .15, c) * step(.18, .215, Y) * step(.52, .47, Y) * zone; i = np.nonzero(zone)[0]; d, j = cKDTree(uv[i]).query(np.c_[1 - X[i], Y[i]]); ok = d < .0016; other = v[i[j]] * [-1, 1, 1]; move = (other - v[i]) / 2; good = np.nonzero(ok)[0]; D, J = cKDTree(uv[i][good]).query(uv[i], k=4); q = 1 / (D + 1e-6) ** 2; fill = (move[good][J] * q[..., None]).sum(1) / q.sum(1)[:, None]; move = np.where(ok[:, None], move, fill); out = np.zeros_like(v); out[i] = move * w[i][:, None]
    for s, o in zip((1, -1), M['own']):
        m = M['ball'] & (v[:, 0] * s > 0); out[m] = M['eye'] * [s, 1, 1] - o
    return out


def field(p, L, M, man, glass=False):
    """Where each place goes, in metres. p: places."""
    s = 1.16 if man else 1.; q = (p - [0, M['eye'][1], M['eye'][2]]) * 1000 / s; x, y, z = q.T; ax, side = abs(x), np.sign(x); d = np.zeros_like(q); mo = (M['mouth'] - M['eye'][1]) * 1000 / s
    G = lambda u, c, r: np.exp(-((u - c) / r) ** 2); front = step(-30, -5, z); ramp = lambda a, b: step(a, b, ax); face = front * step(75, 55, ax)
    ex = M['eye'][0] * 1000 / s; er = np.sqrt((ax - ex) ** 2 + (y * 1.15) ** 2 + (np.minimum(z, 0) * .6) ** 2); R = M['R'] * 1000 / s; rigid = step(R * 2.0, R * 1.22, er)          # lids stay on their balls
    d[:, 0] += side * L['temple'] * ramp(25, 62) * G(y, 28, 24)
    if glass: d[:, 0] += side * L['bone'] * .6 * ramp(30, 62) * G(y, -5, 26); d[:, 2] += min(L['bridge'], 0) * .35 * front * step(60, 30, ax); return d * s / 1000
    # the outline
    d[:, 0] += side * L['jaw'] * ramp(18, 52) * G(y, -76, 30) * step(-95, -62, z) + side * L['bone'] * ramp(28, 62) * G(y, -24, 22) * step(-90, -50, z)
    low = step(-14, -40, y) * step(-85, -45, z); d[:, 1] += (L['long'] - 1) * np.maximum(-y - 24, 0) * step(-90, -40, z) * step(-150, -100, y) + 0 * low
    chin = G(y, -98, 20) * front; d[:, 0] += x * (L['chin'] - 1) * chin * step(60, 25, ax); d[:, 2] += L['chinout'] * chin * G(ax, 0, 22); d[:, 1] += L['chinup'] * step(mo - 8, mo - 30, y) * step(-30, 0, z) * G(ax, 0, 38) * step(-135, -108, y)
    # cheeks
    d[:, 2] += L['cheek'] * .80 * G(ax, 37, 17) * G(y, -38, 17) * face; d[:, 0] += side * L['cheek'] * .55 * G(ax, 46, 18) * G(y, -42, 19) * front; d[:, 2] += L['hollow'] * .55 * G(ax, 42, 15) * G(y, -62, 17) * face; d[:, 0] += side * L['hollow'] * .75 * G(ax, 52, 17) * G(y, -62, 18) * step(-60, -25, z)
    # nose
    wing = G(y, -43, 13) * step(2, 12, z); d[:, 0] += x * (L['nose'] - 1) * wing * step(34, 21, ax); bridge = step(16, 2, y) * step(-44, -26, y); d[:, 2] += L['bridge'] * bridge * G(ax, 0, 9.5) * front; d[:, 0] += -x * .016 * L['bridge'] * bridge * G(ax, 6, 9); d[:, 2] += L['tip'] * G(y, -37, 10) * G(ax, 0, 13) * step(6, 18, z); d[:, 1] += L['noseup'] * G(y, -46, 13) * step(28, 14, ax) * step(2, 12, z)
    # mouth
    area = G(y, mo, 15) * step(42, 27, ax) * front; d[:, 0] += x * (L['mouth'] - 1) * area; lip = (ax / 30) ** 2; lips = np.exp(-((y - mo) / 10.5) ** 2 - lip ** 2) * step(4, 11, z); d[:, 1] += (y - mo) * (L['lips'] - 1) * 1.25 * lips; d[:, 2] += (L['lips'] - 1) * 5.5 * lips * (abs(y - mo) > 0) + L['lipout'] * np.exp(-((y - mo) / 15) ** 2 - (ax / 24) ** 2) * front; d[:, 1] += L['mouthup'] * area
    # brow and forehead
    d[:, 2] += L['ridge'] * G(y, 15, 9) * G(ax, 24, 20) * front + L['brow'] * G(y, 42, 17) * G(ax, 0, 34) * front
    # eyes: what was said so far must not push lids off the balls, so it fades there and one way for the whole eye takes its place
    d *= 1 - rigid[:, None]; a = np.radians(L['tilt']) * side; u, w = x - side * ex, y; k = L['eye'] - 1; turn = rigid * 1.; d[:, 0] += rigid * (side * L['apart'] + u * k) + turn * (-np.sin(a) * w + (np.cos(a) - 1) * u); d[:, 1] += rigid * w * k + turn * (np.sin(a) * u + (np.cos(a) - 1) * w); d[:, 2] += rigid * (z * k) * (z > -R)
    return d * s / 1000


def up_(h):
    return h['fa'][:, 0] >= 0


def drop(p, neck, M, man):
    """The head comes down, and the neck gets shorter by as much."""
    low, high = neck[1] + .012, M['eye'][1] - (.100 if man else .088); d = np.zeros_like(p); d[:, 1] = -DROP['m' if man else 'f'] * np.clip((p[:, 1] - low) / (high - low), 0, 1); return d


def calm(v, t, key, w, rounds=10):
    """Cords and hollows of the neck go."""
    m = key.max() + 1; V = np.zeros((m, 3)); V[key] = v; W = np.zeros(m); np.maximum.at(W, key, w); e = np.unique(np.sort(key[np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])], 1), axis=0); e = e[e[:, 0] != e[:, 1]]; n = np.bincount(e.ravel(), minlength=m)
    for k in range(rounds * 2):          # there and a little back, so the neck keeps its width
        s = np.zeros((m, 3)); np.add.at(s, e[:, 0], V[e[:, 1]]); np.add.at(s, e[:, 1], V[e[:, 0]]); V += (s / np.maximum(n, 1)[:, None] - V) * (W * (.55 if k % 2 == 0 else -.57))[:, None] * (n > 0)[:, None]
    return V[key]


def fringe(v, t):
    """Points of the flat locks in front of a face, which are seen from far away only. Lashes are the small ones."""
    n = len(v); c = connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(n, n)), False)[1]; out = np.zeros(n, bool)
    for i in range(c.max() + 1):
        q = v[c == i]
        if q[:, 2].max() > .09 and np.ptp(q[:, 1]) > .03: out |= c == i
    return out


def main():
    dump, *only = sys.argv[1:]; P, heads = [], {}
    for f in sorted(os.listdir(dump)):
        if not os.path.exists(f'{dump}/{f}/parts.json'): continue
        j = json.load(open(f'{dump}/{f}/parts.json')); neck = np.array(next(b['w'] for b in j['bones'] if b['n'] == 'neck'))
        for p in j['parts']:
            R = lambda s, z, t='f4': np.fromfile(f"{dump}/{f}/{p['id']}_{s}", t).reshape(-1, z); k = p['mat'].split('_')[-1]; k = k if k in LOOKS else None
            if k is None or not p['node'].startswith(('Crowd', 'Far', 'Student')): continue
            h = dict(p, k=k, f=f, neck=neck, v=R('POSITION.f32', 3).astype(float), n=R('NORMAL.f32', 3).astype(float), uv=R('TEXCOORD_0.f32', 2), t=R('I.u32', 3, 'u4').astype(int), far=p['node'].startswith('Far'), kind=p['mat'].split('_')[0])
            if '_FACE_A' in p['attrs']: h['fa'], h['fb'] = R('_FACE_A.f32', 4), R('_FACE_B.f32', 4)
            h['j'], h['w'] = R('JOINTS_0.f32', 4).astype(int), R('WEIGHTS_0.f32', 4); P.append(h)
            if h['kind'] == 'SKIN' and not h['far']: heads[k] = h
    for h in P:
        k = h['k']
        if only and k not in only: continue
        man = k[0] == 'm'; L = LOOKS[k]; M = marks(heads[k]); v0 = h['v']; v = v0.copy(); take = np.ones(len(v), bool)
        if h['kind'] == 'BODY': at = h['joints'].index('head'); take = (h['w'] * (h['j'] == at)).sum(1) > .6; d = field(v, L, M, man, True) + drop(v, h['neck'], M, man); v = v + d * take[:, None]
        else:
            M2 = marks(h) if h['kind'] == 'SKIN' else M
            if h['kind'] == 'SKIN': v = v + even(h, M2)
            if 'fa' in h:
                was = OLD.get(k, {}).get('smile', .42 if man else .34); ds = (L['smile'] if L['smile'] is not None else was) - was; up = h['fa'][:, 0] > 0; d = h['fb'][:, :3] * .02 * ds; d[:, 1:] += h['fa'][:, :2] * .02 * .38 * max(ds, 0) * up[:, None]; d[:, 1:] -= h['fa'][:, :2] * .02 * L['open'] * (~up)[:, None]; v = v + d
                if L['teeth']:          # lips apart as face.ts does it: wide in the middle, hardly at the corners
                    U, Y = h['uv'].T; side = abs(U - .5); behind = (U < .205) & (Y > .62); corner = step(.008, .0265, abs(v0[:, 0])) * np.where(behind, 1., np.where(side < .07, step(.395, .404, Y) * (1 - step(.409, .432, Y)), 0)); v[:, 1:] += h['fa'][:, 2:4] * .02 * (L['teeth'] * (1 - .8 * corner) * up_(h))[:, None]
            v = v + field(v, L, M, man); v = v + drop(v, h['neck'], M, man)
            if k == 'f4' and h['kind'] == 'HAIR': v[fringe(v0, h['t'])] = [0, M['eye'][1], 0]          # she ties her hair back
            if h['kind'] == 'SKIN':          # nobody is the same on both sides, but only just
                r = np.random.default_rng(sum(map(ord, k)) * 3).uniform(-1, 1, 3); y = (v[:, 1] - M['eye'][1]) * 1000; g = step(20, 60, (v[:, 2] - M['eye'][2]) * 1000 + 60); v[:, 0] += g * (r[0] * .0006 * np.exp(-((y + 42) / 22) ** 2) + r[1] * .0008 * np.exp(-((y + 95) / 25) ** 2)); v[:, 1] += g * r[2] * .0005 * np.tanh(v[:, 0] / .02) * np.exp(-((y + 66) / 18) ** 2)
                if not h['far']:
                    X, Y = h['uv'].T; c = (v0[:, 1] - h['neck'][1]); w = step(.008, .022, c) * step((M['eye'][1] - h['neck'][1]) - .085, (M['eye'][1] - h['neck'][1]) - .105, c) * (Y > .49) * (Y < .80) * ((X > .22) & (X < .78)) * (v0[:, 2] > h['neck'][2] - .01); v = calm(v, h['t'], weld(v0), w * (.5 if man else 1.))
        key = weld(v0); a, b = normals(v0, h['t'], key), normals(v, h['t'], key); n = unit(h['n'] + (b - a)); n = np.where(take[:, None] & (np.linalg.norm(v - v0, axis=1) > 1e-6)[:, None], n, h['n']); base = f"{dump}/{h['f']}/{h['id']}"; v.astype('f4').tofile(base + '_POSITION.new'); n.astype('f4').tofile(base + '_NORMAL.new')
        if h['kind'] == 'SKIN' and not h['far']: print(k, 'most', round(1000 * np.linalg.norm(v - v0, axis=1).max(), 1), 'mm', 'without the neck', round(1000 * np.linalg.norm(v - v0 - drop(v0, h['neck'], M, man), axis=1).max(), 1), flush=True)


if __name__ == '__main__': main()

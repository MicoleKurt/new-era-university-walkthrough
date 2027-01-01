"""shape.py DUMP OUT : new near heads (and moved far heads) for every look, from what pdump.mjs wrote into DUMP. Writes OUT/<look>.npz and OUT/<look>_head.webp; shape.mjs puts them in.

1 expression: a trace of a smile, inner brows let go, small differences between left and right, corrections per look (LOOKS)
2 outline: long edges on rounded skin are split once and pulled onto the curve, so jaw, ears, nose and neck show no corners
3 neck: the flat tube below the neck goes; a throat with collarbones and shoulders takes its place, below the cloth of every body the head may stand on
4 picture: the painted shadow of a collar at the foot of the neck goes"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
import bpy  # noqa: F401 (brings mathutils)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
FILES = ['people_f_1', 'people_f_2', 'people_f_3', 'people_m_1', 'people_m_2', 'people_m_3', 'student_f', 'student_m']
step = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1))
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
# smile: share of the way of a smile that stays in the face at rest. brow: inner brows up, mm. open: upper lids up, share of a blink. jaw: width of the lower face. chin: height of the chin.
# lip: fuller lips. cheek: fuller cheeks, mm. nose: width of the wings. tilt: side that smiles more (+ left of the person) and by how much.
BASE = dict(smile=.34, brow=.5, open=.0, jaw=1.0, chin=1.0, lip=1.0, cheek=.4, nose=1.0, tilt=.12)
LOOKS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'looks.json')))


def load(dump, f):
    j = json.load(open(f'{dump}/{f}/parts.json')); out = []
    for p in j['parts']:
        R = lambda s, t='f4', z=None: np.fromfile(f"{dump}/{f}/{p['id']}_{s}", t)
        p = dict(p, v=R('POSITION.f32').reshape(-1, 3), n=R('NORMAL.f32').reshape(-1, 3), t=R('I.u32', 'u4').reshape(-1, 3).astype(int))
        for s, k in (('TEXCOORD_0', 'uv'), ('JOINTS_0', 'j'), ('WEIGHTS_0', 'w'), ('_FACE_A', 'fa'), ('_FACE_B', 'fb')):
            if s in p['attrs']: p[k] = R(s + '.f32').reshape(len(p['v']), -1)
        out.append(p)
    return {b['n']: np.array(b['w']) for b in j['bones']}, out


def weld(v, tol=1e4):
    return np.unique(np.round(v * tol).astype(np.int64), axis=0, return_inverse=True)[1].ravel()


def normals(v, t, key):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); s = np.zeros((key.max() + 1, 3))
    for i in range(3): np.add.at(s, key[t[:, i]], f)
    return unit(s)[key]


def express(h, L, eyes):
    """Moves the face. The picture of every head has the same places for eyes, nose and mouth."""
    v, uv, fa, fb = h['v'], h['uv'], h['fa'], h['fb']; X, Y = uv[:, 0], uv[:, 1]; bump = lambda x, y, rx, ry: np.exp(-(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2)); pair = lambda x, y, rx, ry: np.minimum(bump(.5 - x, y, rx, ry) + bump(.5 + x, y, rx, ry), 1)
    mid = eyes.mean(0); side = np.sign(v[:, 0]); d = np.zeros_like(v); skin = ((X > .2) & (X < .8) & (Y > .12) & (Y < .58)).astype(float)
    d += fb[:, :3] * .02 * (L['smile'] * (1 + L['tilt'] * np.tanh(v[:, 0] / .012)))[:, None]
    d[:, 1] += fb[:, 3] * .02 * L['brow'] * .15; d[:, 1] += pair(.040, .236, .026, .020) * .001 * L['brow']
    d[:, 1:] -= fa[:, :2] * .02 * L['open']
    low = step(.34, .46, Y) * skin; d[:, 0] += v[:, 0] * (L['jaw'] - 1) * low
    mouth = np.median(v[(abs(X - .5) < .02) & (abs(Y - .413) < .012)], axis=0)[1] if ((abs(X - .5) < .02) & (abs(Y - .413) < .012)).any() else mid[1] - .068
    chin = skin * bump(.5, .50, .16, .055); d[:, 1] += (v[:, 1] - mouth) * (L['chin'] - 1) * chin * (v[:, 1] < mouth)
    lip = bump(.5, .413, .060, .022) * skin; d[:, 1] += (v[:, 1] - mouth) * (L['lip'] - 1) * 1.5 * lip; d[:, 2] += .012 * (L['lip'] - 1) * lip
    cheek = pair(.098, .372, .050, .050) * skin; d[:, 2] += .001 * L['cheek'] * cheek; d[:, 0] += side * .0006 * L['cheek'] * cheek
    d[:, 0] += v[:, 0] * (L['nose'] - 1) * bump(.5, .352, .075, .035) * skin
    # nobody is the same on both sides. Large soft ways only, so lids stay on their balls.
    s = L['seed']; r = np.random.default_rng(s).uniform(-1, 1, 6); near = skin * np.exp(-((v[:, 1] - mid[1] + .03) / .07) ** 2)
    d[:, 1] += near * np.tanh(v[:, 0] / .03) * (.00045 * r[0]) + bump(.5, .413, .09, .04) * skin * np.tanh(v[:, 0] / .02) * .0005 * r[1]; d[:, 0] += bump(.5, .36, .06, .06) * skin * .0006 * r[2] + low * .0007 * r[3] * bump(.5, .47, .15, .07); d[:, 2] += near * np.tanh(v[:, 0] / .03) * .0005 * r[4]
    return d


def split(h, flesh):
    """One round of cuts. The new point lies on the curve that the normals of both ends describe."""
    v, n, t, key = h['v'], h['n'], h['t'], weld(h['v']); m = key.max() + 1; N = np.zeros((m, 3)); np.add.at(N, key, n); N = unit(N); V = np.zeros((m, 3)); V[key] = v
    # a fold or a hard seam must stay as it is: points whose own normals disagree do not bend
    soft = np.ones(m); np.minimum.at(soft, key, (n * N[key]).sum(1)); ok = np.zeros(m, bool); ok[key] = flesh; ok &= soft > .80
    e = np.sort(key[np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])], 1); u, back = np.unique(e, axis=0, return_inverse=True); back = back.ravel().reshape(3, -1).T
    a, b = u[:, 0], u[:, 1]; way = V[b] - V[a]; l = np.linalg.norm(way, axis=1); rise = -.25 * ((way * N[a]).sum(1)[:, None] * N[a] - (way * N[b]).sum(1)[:, None] * N[b])
    lift = np.linalg.norm(rise, axis=1); cut = ok[a] & ok[b] & (lift > .00040) & (l > .0055) & (l < .05); rise *= np.minimum(1, .22 * l / np.maximum(lift, 1e-9))[:, None]; mid = (V[a] + V[b]) / 2 + np.where(cut[:, None], rise, 0)
    at = {}; A = {k: [] for k in ('v', 'n', 'uv', 'j', 'w', 'fa', 'fb')}; count = len(v)
    def half(i, j, eid):
        nonlocal count
        k = (min(i, j), max(i, j))
        if k not in at:
            at[k] = count; count += 1; A['v'].append(mid[eid]); A['n'].append(unit(n[i] + n[j])); A['uv'].append((h['uv'][i] + h['uv'][j]) / 2); A['fa'].append((h['fa'][i] + h['fa'][j]) / 2); A['fb'].append((h['fb'][i] + h['fb'][j]) / 2)
            w = {}
            for q in (i, j):
                for J, W in zip(h['j'][q], h['w'][q]): w[int(J)] = w.get(int(J), 0) + W / 2
            best = sorted(w.items(), key=lambda x: -x[1])[:4]; best += [(0, 0)] * (4 - len(best)); A['j'].append([x[0] for x in best]); A['w'].append([x[1] for x in best])
        return at[k]
    T = []
    for i, tri in enumerate(t):
        c = [cut[x] for x in back[i]]; k = sum(c)
        if k == 0: T.append(tri); continue
        m3 = [half(tri[q], tri[(q + 1) % 3], back[i][q]) if c[q] else None for q in range(3)]; a_, b_, c_ = tri
        if k == 3: T += [(a_, m3[0], m3[2]), (m3[0], b_, m3[1]), (m3[2], m3[1], c_), (m3[0], m3[1], m3[2])]
        elif k == 1: q = c.index(True); x, y, z = tri[q], tri[(q + 1) % 3], tri[(q + 2) % 3]; T += [(x, m3[q], z), (m3[q], y, z)]
        else: q = c.index(False); x, y, z = tri[q], tri[(q + 1) % 3], tri[(q + 2) % 3]; p, r = m3[(q + 1) % 3], m3[(q + 2) % 3]; T += [(p, z, r)] + ([(x, y, p), (x, p, r)] if np.linalg.norm(v[x] - mid[back[i][(q + 1) % 3]]) < np.linalg.norm(v[y] - mid[back[i][(q + 2) % 3]]) else [(x, y, r), (y, p, r)])
    return {**h, **{k: np.vstack([h[k], np.array(x)]) if x else h[k] for k, x in A.items()}, 't': np.array(T)}, len(u[cut])


def rim(h, neck):
    """The open edge at the foot of the neck, as one ring of points from the back over the person's left to the front and on."""
    key = weld(h['v']); t = h['t']; e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); s = np.sort(key[e], 1); _, ix, c = np.unique(s, axis=0, return_index=True, return_counts=True); e = e[ix[c == 1]]; e = e[(h['v'][e, 1] < neck[1] + .07).all(1)]; go = {}
    for a, b in e: go.setdefault(key[a], []).append((key[b], a))
    best = []
    for s in go:
        ring, x, seen = [], s, set()
        while x in go and x not in seen: seen.add(x); nx = go[x][0]; ring.append(nx[1]); x = nx[0]
        if x == s and len(ring) > len(best): best = ring
    return best


def tree(parts, off):
    v, t, n = [], [], 0
    for p in parts: v.append(p['v'] - off); t.append(p['t'] + n); n += len(p['v'])
    v, t = np.vstack(v), np.vstack(t); use = (np.abs(v[t]).max(1) < .32).all(1); return BVHTree.FromPolygons(v.tolist(), t[use].tolist())


def worn(parts, who, made):
    """The clothes of one body without skin, straps and laces that hang outside."""
    out = []
    for p in parts:
        if who and p['node'] != 'Crowd_' + who: continue
        if p['mat'].startswith('BODY'): u = p['uv'][p['t']].mean(1); keep = (u[:, 1] > .4385) | ((u[:, 0] > .4385) & (u[:, 0] < .722) & (u[:, 1] > .366)); out.append(dict(v=p['v'], t=p['t'][keep]))
        elif p['mat'] in ('CLOTH',): out.append(p)
    # the collar that collar.py made for this body
    k = who or ('f1' if any(p['mat'] == 'SKIN_f1' for p in parts) else 'm1'); f = f'{made}/{k}_wear_'
    if os.path.exists(f + 'v.bin'):
        R = lambda s, z, t='f4': np.fromfile(f + s + '.bin', t).reshape(-1, z); v, c, t = R('v', 3), R('c', json.load(open(f'{made}/wear.json'))[k]['channels']), R('t', 3, 'u4').astype(int); l = c[:, :3].mean(1); keep = (l[t] > .15).all(1) & (v[t][..., 1].min(1) > v[l > .2, 1].max() - .16); u = R('uv', 2)[t].mean(1)
        if who: keep &= (u[:, 0] > .7) & (u[:, 1] < .12)
        out.append(dict(v=v, t=t[keep]))
    return out


CENTRE = np.array([0, -.115, .018])          # inside the chest, from the neck joint
ROWS = np.array([0, .035, .085, .15, .23, .33, .45, .60, .78, 1.0])


PATCH = (.605, .805, .985, .985)          # left, top, right, bottom: in the pictures of all boys nothing lies here


def skirt(h, R, pos, th, bone, pit, joints):
    """The throat of a boy, with a place of its own in the picture, which foot() paints."""
    K, n = pos.shape[:2]; s = int(np.argmin(np.cos(th))); order = (s + np.arange(n + 1)) % n
    if np.sin(th[order[1]] - th[order[0]]) < 0: order = (s - np.arange(n + 1)) % n
    R = np.array(R)[order]; a = np.unwrap(th[order]); a = (a - a[0]) / (a[-1] - a[0]) * 2 - 1; x = np.clip(np.sign(a) * np.interp(np.abs(a), [0, .35, 1], [0, .70, 1]), -1, 1); P = pos[:, order]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, (n + 1) // 2], axis=0), axis=1))]; y = d / d[-1]
    l, t, r, b = PATCH; uv = np.stack([np.repeat((l + (r - l) * (x + 1) / 2)[None], K, 0), np.repeat((t + (b - t) * y)[:, None], n + 1, 1)], -1); base = len(h['v']); i = base + np.arange(K * (n + 1)).reshape(K, n + 1); p, q, c, e = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(); T = np.vstack([np.stack([p, c, q], 1), np.stack([q, c, e], 1)]); V = np.vstack([h['v'], P.reshape(-1, 3)])
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); mid = V[T].mean(1)
    if (f * (mid - P.reshape(-1, 3).mean(0)) * (1, 0, 1)).sum() < 0: T = T[:, ::-1]
    w, j = [], []; f = step(0, .6, ROWS)
    for k in range(K):
        for g in R:
            z = {}
            for J, W in zip(h['j'][g], h['w'][g]): z[int(J)] = z.get(int(J), 0) + W * (1 - f[k])
            z[joints['chest']] = z.get(joints['chest'], 0) + f[k]; o = sorted(z.items(), key=lambda m: -m[1])[:4]; o += [(0, 0)] * (4 - len(o)); j.append([m[0] for m in o]); w.append([m[1] for m in o])
    zero = np.zeros((K * (n + 1), 4)); out = dict(v=V, uv=np.vstack([h['uv'], uv.reshape(-1, 2)]), t=np.vstack([h['t'], T]), j=np.vstack([h['j'], j]), w=np.vstack([h['w'], w]), fa=np.vstack([h['fa'], zero]), fb=np.vstack([h['fb'], zero])); key = weld(V, 2e4); N = normals(V, out['t'], key); n2 = N.copy(); n2[:base] = h['n']; ring = np.isin(key, key[R]); n2[ring] = N[ring]
    return {**h, **out, 'n': n2, 'ring': list(dict.fromkeys(R.tolist())), 'patch': dict(x=(x + 1) / 2, y=y, rim=h['uv'][R], bone=bone[:, order], pit=pit[:, order])}


def throat(h, neck, cloths, man, joints):
    """A skin from the rim of the neck to below the shirt."""
    R = rim(h, neck); P = h['v'][R] - neck - CENTRE; n = len(R); th = np.arctan2(P[:, 0], P[:, 2]); el = np.arctan2(P[:, 1], np.hypot(P[:, 0], P[:, 2])); r0 = np.linalg.norm(P, axis=1); K = len(ROWS); front = (np.cos(th) + 1) / 2
    low = np.radians(np.interp(np.abs(th), [0, .5, 1.1, 1.8, np.pi], [-14, -12, 14, 36, 42])); low = np.minimum(low, el - .12); E = el + (low - el) * ROWS[:, None]; D = np.stack([np.sin(th) * np.cos(E), np.sin(E), np.cos(th) * np.cos(E)], -1); own = BVHTree.FromPolygons((h['v'] - neck).tolist(), h['t'].tolist()); ub = np.full((K, n), np.nan)
    for k in range(1, K):
        for i in range(n):
            for c in cloths:
                x = c.ray_cast(Vector(CENTRE), Vector(D[k, i]))[3]
                if x and x > .045: ub[k, i] = np.nanmin([ub[k, i], x - .0035 - ROWS[k] * (.003 + .010 * (1 - front[i]))])
    # where no shirt is, in the opening of a collar, the chest runs on between what the shirt covers
    known = ~np.isnan(ub); T = np.where(known, ub, 0); W = known.astype(float)
    for s in (1, 2, 4, 8):
        g = gaussian_filter(np.where(known, ub, 0), (s * .6, s), mode=('nearest', 'wrap')); q = gaussian_filter(known.astype(float), (s * .6, s), mode=('nearest', 'wrap')); m = (W < .5) & (q > .05); T[m] = g[m] / q[m]; W[m] = 1
    T[W < .5] = np.nanmedian(ub) if known.any() else .12
    # going on in the direction in which the neck ends
    up = []
    for i in range(n):
        e = el[i] + .05; d = Vector((np.sin(th[i]) * np.cos(e), np.sin(e), np.cos(th[i]) * np.cos(e))); x = own.ray_cast(Vector(CENTRE), d)[3]; up.append(x if x and abs(x - r0[i]) < .03 else r0[i])
    lean = gaussian_filter1d(np.clip((r0 - np.array(up)) / .05, -.02, .30), 1.5, mode='wrap'); arc = (el - E); free = r0 + lean * arc; q = step(0, .75, ROWS)[:, None]; r = free * (1 - q) + np.maximum(T - .002, .045) * q; r[0] = r0
    top = np.where(known, ub, 9.)
    for _ in range(60):
        s = gaussian_filter1d(r, .8, axis=1, mode='wrap'); s[1:-1] = s[1:-1] * .5 + .25 * (s[:-2] + s[2:]); r[1:] = np.minimum(s[1:], top[1:]); r[-1] = np.minimum(T[-1], top[-1])
    # collarbones from the pit of the throat to the shoulders
    pos = D * r[..., None] + CENTRE; x, y = np.abs(pos[..., 0]), pos[..., 1]
    if man:
        line = -.052 + .16 * np.clip(x - .012, 0, 1); bone = np.exp(-((y - line) / .010) ** 2) * step(.006, .02, x) * (1 - step(.085, .13, x)) * (pos[..., 2] > 0); pit = np.exp(-(x / .015) ** 2 - ((y + .045) / .014) ** 2) * (pos[..., 2] > 0); r[1:] = np.minimum(r + .0022 * bone - .0014 * pit, top)[1:]; pos = D * r[..., None] + CENTRE
    if man: return skirt(h, R, pos + neck, th, bone, pit, joints)
    # its picture is the neck above it, turned upside down
    uv = np.zeros((K, n, 2)); tri = h['t']; V = h['v'] - neck; U = h['uv']; uv[0] = U[R]; last = uv[0].copy(); dist = np.cumsum(np.vstack([np.zeros(n), np.linalg.norm(np.diff(pos, axis=0), axis=2)]), 0)
    c, most, least = (.60, .022, .018) if man else (.30, .010, 0)
    for k in range(1, K):
        for i in range(n):
            e = el[i] + (min(dist[k, i] * 1.5, least) + most - abs(dist[k, i] * c % (2 * most) - most)) / r0[i]; d = Vector((np.sin(th[i]) * np.cos(e), np.sin(e), np.cos(th[i]) * np.cos(e))); hit = own.ray_cast(Vector(CENTRE), d)
            if hit[3] and abs(hit[3] - r0[i]) < .035:
                a, b, g = tri[hit[2]]; p = np.array(hit[0]); M = np.stack([V[b] - V[a], V[g] - V[a]], 1); s = np.linalg.lstsq(M, p - V[a], rcond=None)[0]; z = U[a] + M.shape[0] * 0 + s[0] * (U[b] - U[a]) + s[1] * (U[g] - U[a])
                if np.linalg.norm(z - last[i]) < .05: last[i] = z
            uv[k, i] = last[i]
    base = len(h['v']); idx = np.vstack([np.array(R)[None], base + np.arange((K - 1) * n).reshape(K - 1, n)]); nx = np.roll(idx, -1, 1); q = lambda a, b, c: np.stack([a.ravel(), b.ravel(), c.ravel()], 1); a, b, c_, d = idx[:-1], nx[:-1], idx[1:], nx[1:]
    # a seam of the picture at the back: its two sides have points of their own
    T2 = np.vstack([q(b, a, c_), q(b, c_, d)]); U2 = np.vstack([U, uv[1:].reshape(-1, 2)]); jump = np.ptp(U2[T2][..., 0], axis=1) > .3; 
    v2 = np.vstack([h['v'], (pos[1:] + neck).reshape(-1, 3)]); W0, J0 = h['w'][R], h['j'][R]; f = step(0, .6, ROWS[1:]); w, j = [], []
    for k in range(K - 1):
        for i in range(n):
            z = {}
            for J, x in zip(J0[i], W0[i]): z[int(J)] = z.get(int(J), 0) + x * (1 - f[k])
            z[joints['chest']] = z.get(joints['chest'], 0) + f[k]; s = sorted(z.items(), key=lambda x: -x[1])[:4]; s += [(0, 0)] * (4 - len(s)); j.append([x[0] for x in s]); w.append([x[1] for x in s])
    zero = np.zeros(((K - 1) * n, 4)); out = dict(v=v2, uv=U2, t=np.vstack([h['t'], T2[~jump]]), j=np.vstack([h['j'], j]), w=np.vstack([h['w'], w]), fa=np.vstack([h['fa'], zero]), fb=np.vstack([h['fb'], zero]))
    if jump.any():          # copies of the points at the seam, a whole picture further on
        J = T2[jump]; cnt = len(v2); m = {}; add = []
        for tri_ in J:
            hi = U2[tri_, 0].max(); new = []
            for x in tri_:
                if hi - U2[x, 0] > .3:
                    if x not in m: m[x] = cnt + len(add); add.append(x)
                    x = m[x]
                new.append(x)
            out['t'] = np.vstack([out['t'], new])
        for k in ('v', 'uv', 'j', 'w', 'fa', 'fb'): out[k] = np.vstack([out[k], out[k][add]])
        far = U2[J][..., 0].max(); out['uv'][-len(add):, 0] = np.minimum(far, .999)
    key = weld(out['v']); N = normals(out['v'], out['t'], key); n2 = np.zeros_like(out['v']); n2[:len(h['n'])] = h['n']; n2[len(h['n']):] = N[len(h['n']):]; ring = np.isin(key, key[R]); n2[ring] = unit(N[ring]); return {**h, **out, 'n': n2, 'ring': R}


def places(h, size, rows):
    """Where each pixel of the head's picture lies, from the neck joint."""
    out = np.full((size, size, 3), np.nan, 'f4'); uv, v = h['uv'] * size - .5, h['v']
    for i in h['t'][rows]:
        p = uv[i]; lo = np.maximum(np.floor(p.min(0)).astype(int) - 1, 0); hi = np.minimum(np.ceil(p.max(0)).astype(int) + 2, size)
        if (hi <= lo).any(): continue
        e, f = p[1] - p[0], p[2] - p[0]; d = e[0] * f[1] - e[1] * f[0]
        if abs(d) < 1e-6: continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); x, y = X - p[0][0], Y - p[0][1]; b = (x * f[1] - y * f[0]) / d; c = (y * e[0] - x * e[1]) / d; s = 2.0 / max(np.sqrt(abs(d)), 2); ok = (b > -s) & (c > -s) & (b + c < 1 + s); out[Y[ok], X[ok]] = (1 - b - c)[ok][:, None] * v[i[0]] + b[ok][:, None] * v[i[1]] + c[ok][:, None] * v[i[2]]
    return out


def foot(pic, h, neck, man, R, patch=None):
    """Takes the shadow of a collar out of the foot of the neck. `pic`: the head's picture, 0 to 1. Works on any picture with this layout."""
    size = len(pic); q = size / 1024; small = 512; at = places(h, small, slice(None)); P = at - neck; th = np.arctan2(P[..., 0], P[..., 2]); rp = h['v'][R] - neck; order = np.argsort(np.arctan2(rp[:, 0], rp[:, 2])); a = np.arctan2(rp[:, 0], rp[:, 2])[order]; y = rp[order, 1]
    above = P[..., 1] - np.interp(np.nan_to_num(th), a, y, period=2 * np.pi); known = ~np.isnan(P[..., 0]); zone = known & (P[..., 1] < .075)          # below the chin
    big = lambda m: np.asarray(Image.fromarray(m.astype('f4')).resize((size, size), Image.BILINEAR)); above = big(np.where(known, above, 9)); Z = big(zone) > .5; lum = pic @ [.2126, .7152, .0722]
    flesh = Z & (lum > .18) & (pic[..., 0] > pic[..., 2] * 1.15); flesh |= Z & (above < .035) & (np.abs(np.arange(size) / size - .5) < .27) & man; goalzone = flesh & (above > .018) & (above < .060) & (np.abs(np.arange(size) / size - .5) < .22); goal = np.median(pic[goalzone], axis=0) if goalzone.sum() > 200 else np.median(pic[flesh], axis=0)
    w = flesh.astype(float); s = (5 if man else 16) * q; m = gaussian_filter(w, s) + 1e-3; low = np.stack([gaussian_filter(pic[..., i] * w, s) / m for i in range(3)], -1); wide = np.stack([gaussian_filter(pic[..., i] * w * (above > .016), 40 * q) / (gaussian_filter(w * (above > .016), 40 * q) + 1e-3) for i in range(3)], -1); near = np.clip(gaussian_filter(w * (above > .016), 40 * q) * 6, 0, 1)[..., None]; aim = goal * (1 - .7 * near) + wide * .7 * near
    share = (1 - step(.006, .046 if man else .016, above)) * gaussian_filter(w, 1.0 * q) * Z; out = pic * np.clip(1 + share[..., None] * (aim / np.maximum(low, .05) - 1), .6, 2.2)
    if man:          # the last rows were drawn out in stripes: they take the grain of the skin above them
        yy, xx = np.mgrid[:size, :size].astype('f4'); slope = np.median(-np.gradient(above, axis=0)[goalzone]) if goalzone.sum() > 200 else .0004; up = np.clip((.027 - above) * 2 / max(slope, 1e-5), 0, 130 * q); take = np.stack([map_coordinates(out[..., i], [yy - up, xx], order=1, mode='nearest') for i in range(3)], -1); calm = np.stack([map_coordinates(gaussian_filter(out[..., i], 5 * q), [yy - up, xx], order=1, mode='nearest') for i in range(3)], -1)
        m = ((1 - step(.018, .028, above)) * Z)[..., None]; fit = gaussian_filter(((calm @ [.2126, .7152, .0722]) > .86 * (aim @ [.2126, .7152, .0722])).astype('f4'), 4 * q); fit = np.clip(fit * 2 - 1, 0, 1)[..., None]; out = out * (1 - m) + aim * (1 + (np.clip(take / np.maximum(calm, .05), .92, 1.10) - 1) * fit) * m
    xx0 = (np.arange(size) + .5)[None] / size
    # nothing dark beyond the edge of the skin, or it would bleed into the smaller sizes of the picture
    inner = gaussian_filter(Z.astype('f4'), 2.5 * q) > .93; w = (inner & (above < .03) & (out.min(-1) > .12)).astype(float); g = gaussian_filter(w, 11 * q); rest = (~inner & ((above < .03) | (above > 8)) | (out.min(-1) < .12) & (above < .03) & (np.abs(xx0 - .5) < .27)) & (g > .002) & (lum < .9); fill = np.stack([gaussian_filter(out[..., i] * w, 11 * q) for i in range(3)], -1) / (g[..., None] + 1e-5); out = np.clip(np.where(rest[..., None], fill, out), 0, 1)
    if patch:
        l, t, r, b = [int(round(z * size)) for z in PATCH]; pad = int(8 * q); X, Y = np.meshgrid(np.clip((np.arange(l - pad, r + pad) + .5 - l) / (r - l), 0, 1), np.clip((np.arange(t - pad, b + pad) + .5 - t) / (b - t), 0, 1)); blur = np.stack([gaussian_filter(out[..., i], 3 * q) for i in range(3)], -1); uv = np.clip((patch['rim'] * size).astype(int), 0, size - 1); edge = gaussian_filter1d(blur[uv[:, 1], uv[:, 0]], .7, axis=0, mode='wrap'); edge = np.stack([np.interp(X[0], patch['x'], edge[:, i]) for i in range(3)], -1)[None]
        k = step(0, .45, Y)[..., None]; tone = edge * (1 - k) + goal * k; col = np.interp(X, patch['x'], np.arange(len(patch['x']))); row = np.interp(Y, patch['y'], np.arange(len(patch['y']))); at = lambda a: gaussian_filter(map_coordinates(a, [row, col], order=1, mode='nearest'), 2 * q)
        g = int(56 * q); calm = np.stack([gaussian_filter(pic[..., i], 5 * q) for i in range(3)], -1); spots = [(x, y) for x in (.335, .36, .385, .46, .55, .60) for y in (.13, .15, .17, .34, .36)]; rough = [np.ptp(calm[int(y * size):int(y * size) + g, int(x * size):int(x * size) + g].mean(-1)) + (calm[int(y * size) + g // 2, int(x * size) + g // 2].mean() < .3) for x, y in spots]; cx, cy = [int(z * size) for z in spots[int(np.argmin(rough))]]; tile = pic[cy:cy + g, cx:cx + g]; tile = np.clip(tile / np.stack([gaussian_filter(tile[..., i], 7 * q) for i in range(3)], -1), .88, 1.12); tile = np.concatenate([tile, tile[:, ::-1]], 1); tile = np.concatenate([tile, tile[::-1]], 0); H_, W_ = X.shape; grain = np.tile(tile, (H_ // len(tile) + 1, W_ // len(tile) + 1, 1))[:H_, :W_]
        out[t - pad:b + pad, l - pad:r + pad] = np.clip(tone * grain * (1 + .05 * at(patch['bone']) - .08 * at(patch['pit']))[..., None] * (1 - .02 * np.sin(X * 23 + 2 * np.sin(Y * 5)))[..., None], 0, 1)
    return out



def paint(pic, L):
    """Brows that are too thin and lips that are too pale, for single looks. LOOKPIC=0 leaves this out."""
    size = len(pic); X, Y = np.meshgrid((np.arange(size) + .5) / size, (np.arange(size) + .5) / size); bump = lambda x, y, rx, ry: np.exp(-(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2)); q = size / 1024
    if L.get('brows'):
        around = np.stack([gaussian_filter(pic[..., i], 14 * q) for i in range(3)], -1); near = np.minimum((bump(.425, .242, .055, .0115) + bump(.575, .242, .055, .0115)) * 1.4, 1); dark = np.clip((around - pic).mean(-1) / .10 - .22, 0, 1) * near; pic = pic * (1 - L['brows'] * np.clip(gaussian_filter(dark, 1.5 * q) * 1.6, 0, 1))[..., None]
    if L.get('rosy'):
        lip = np.clip(bump(.5, .413, .046, .0125) * 1.7 - .35, 0, 1)[..., None] * L['rosy']; pic = pic * (1 - lip * np.array([.06, .24, .20]))
    return np.clip(pic, 0, 1)


def main():
    dump, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); D = {f: load(dump, f) for f in FILES}; only = sys.argv[3].split(',') if len(sys.argv) > 3 else None; report = {}
    for f in FILES:
        bones, parts = D[f]; neck = bones['neck']; sex = 'f' if '_f' in f else 'm'; J = [p for p in parts if p['mat'].startswith('SKIN_')][0]['joints']
        if f.startswith('student'): cloths = [tree(worn(parts, None, out), neck)]
        else: cloths = [tree(worn(D[g][1], k, out), D[g][0]['neck']) for g in FILES[:6] if f'_{sex}_' in g for k in sorted({p['node'][6:] for p in D[g][1] if p['node'].startswith('Crowd_')})]
        eyes = np.stack([bones['eyelid_L'], bones['eyelid_R']])
        for p in parts:
            k = p['mat'][5:]
            if not p['mat'].startswith('SKIN_') or k in ('BODY', 'HAND') or p['node'].startswith('Far') or (only and k not in only): continue
            L = {**BASE, **(dict(smile=.42, brow=.7) if sex == 'm' else {}), **LOOKS.get(k, {})}; L['seed'] = sum(ord(c) * (i + 3) for i, c in enumerate(k)) if 'seed' not in L else L['seed']; h = {x: p[x].astype(float) for x in ('v', 'n', 'uv', 'j', 'w', 'fa', 'fb')}; h['t'] = p['t']; n0 = len(h['v'])
            d = express(h, L, eyes); key = weld(h['v']); before = normals(h['v'], h['t'], key); h['v'] = h['v'] + d; h['n'] = unit(h['n'] + normals(h['v'], h['t'], key) - before); far = dict(v=h['v'].astype('f4'), n=h['n'].astype('f4'))
            # the tube: triangles without any picture
            q = h['uv'][h['t']]; flat = np.ptp(q, axis=1).max(1) < 2e-3; flat &= h['v'][h['t']][..., 1].max(1) < neck[1] + .075; h['t'] = h['t'][~flat]
            X, Y = h['uv'].T; lum = None; pic = np.asarray(Image.open(f"{dump}/{f}/t{p['tex']}.webp").convert('RGB')).astype('f4') / 255; S = len(pic); c = pic[np.clip((Y * S).astype(int), 0, S - 1), np.clip((X * S).astype(int), 0, S - 1)]
            inside = (X < .22) & (Y > .62) | (X < .36) & (Y > .83); flesh = ~inside & (h['v'][:, 1] < eyes[0, 1] + .075); h, cuts = split(h, flesh); R = None
            tri0 = len(h['t']); h = throat(h, neck, cloths, sex == 'm', {n: i for i, n in enumerate(J)}); new = foot(pic, {'v': h['v'][:0], **{x: h[x] for x in ('uv', 'v')}, 't': h['t'][:tri0]}, neck, sex == 'm', h['ring'], h.get('patch'))
            if os.environ.get('LOOKPIC') != '0': new = paint(new, L)
            use = np.unique(h['t']); at = np.full(len(h['v']), -1); at[use] = np.arange(len(use)); w = np.round(h['w'][use] / h['w'][use].sum(1, keepdims=True) * 255).astype(int); w[:, 0] += 255 - w.sum(1)
            np.savez(f'{out}/{k}.npz', src=f, far_v=far['v'], far_n=far['n'], v=h['v'][use], n=h['n'][use], uv=h['uv'][use], j=h['j'][use], w=w, fa=h['fa'][use], fb=h['fb'][use], t=at[h['t']])
            Image.fromarray((new * 255 + .5).astype('u1')).save(f'{out}/{k}_head.webp', quality=int(os.environ.get('Q', 86)), method=6)
            if sex == 'm':          # relief and shine of the throat
                for s, tex in (('nor', p['nor']), ('rough', p['rough'])):
                    a = np.asarray(Image.open(f"{dump}/{f}/t{tex}.webp").convert('RGB')).copy(); z = len(a); l, t, r, b = [int(round(x * z)) for x in PATCH]; c = max(2, z // 128); a[t - c:b + c, l - c:r + c] = (128, 128, 255) if s == 'nor' else (0, int(.50 * 255), 0); Image.fromarray(a).save(f'{out}/{k}_{s}.webp', quality=86, method=6)
            report[k] = dict(file=f, before=[n0, len(p['t'])], after=[len(use), len(h['t'])], cuts=cuts, rim=len(h['ring'])); print(k, report[k], flush=True)
            for s, x, t in (('v', h['v'][use], 'f4'), ('n', h['n'][use], 'f4'), ('uv', h['uv'][use], 'f4'), ('j', h['j'][use], 'u1'), ('w', w, 'u1'), ('fa', h['fa'][use], 'f4'), ('fb', h['fb'][use], 'f4'), ('t', at[h['t']], 'u4'), ('farv', far['v'], 'f4'), ('farn', far['n'], 'f4')): np.asarray(x).astype(t).tofile(f'{out}/{k}_{s}.bin')
    json.dump(report, open(f'{out}/heads_{"_".join(only or ["all"])[:40]}.json', 'w'))


if __name__ == '__main__': main()

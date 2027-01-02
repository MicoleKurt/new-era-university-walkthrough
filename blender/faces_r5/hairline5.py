"""hairline5.py DUMP IN OUT [look ...] : a hair line as it grows. IN holds <look>_head/_nor/_rough.webp at full size; those that change are written to OUT.
Where the hair begins is said in millimetres on the head (line5.py), not in points of the picture. Every hair is drawn by itself along the way it is combed; the first ones are short, thin and go their own way."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/hair']; DUMP, SRC, OUT, *KS = sys.argv[1:]; os.environ['DUMP'] = DUMP; os.environ['PICS'] = os.path.abspath(SRC)
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, gaussian_filter as exact, distance_transform_edt, map_coordinates, zoom
from grow import Grower, all_heads, unit
from shape5 import marks
from line5 import BUZZ, Line, SPEC
FRINGE = ()          # f1 had a thin one. On a phone it was ink scratches on the forehead
S, SS, LUM = 2048, 2, np.array([.2126, .7152, .0722])
step = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1))
mixed = lambda a, b, m: a * (1 - m[..., None]) + b * m[..., None]


def blur(z, s):
    if s < 9: return exact(z, s)
    q = z.reshape(S // 4, 4, S // 4, 4).mean((1, 3)).astype('f4'); return np.asarray(Image.fromarray(exact(q, s / 4)).resize((S, S), Image.BILINEAR))


def even(pic, good, s):
    w = blur(good.astype('f4'), s) + 1e-7; return np.stack([blur((pic[..., i] * good).astype('f4'), s) for i in range(3)], -1) / w[..., None], w


def places(v, uv, t, size):
    out = np.full((size, size, 3), np.nan, 'f4'); p = uv * size - .5
    for i in t:
        q = p[i]; lo = np.maximum(np.floor(q.min(0)).astype(int) - 1, 0); hi = np.minimum(np.ceil(q.max(0)).astype(int) + 2, size); e, f = q[1] - q[0], q[2] - q[0]; d = e[0] * f[1] - e[1] * f[0]
        if (hi <= lo).any() or abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); x, y = X - q[0][0], Y - q[0][1]; b = (x * f[1] - y * f[0]) / d; c = (y * e[0] - x * e[1]) / d; ok = (b > -.05) & (c > -.05) & (b + c < 1.05); out[Y[ok], X[ok]] = (1 - b - c)[ok][:, None] * v[i[0]] + b[ok][:, None] * v[i[1]] + c[ok][:, None] * v[i[2]]
    return out


def edge(k, over_turn, height, hairy, zone):
    """How far down hair came at the sides of a boy, for every angle."""
    from scipy.ndimage import gaussian_filter1d, binary_opening, label
    solid = binary_opening(hairy > .55, iterations=5); lab, n = label(solid & zone); big = np.bincount(lab.ravel()); big[0] = 0; solid = (lab == big.argmax()) | (big > 12000)[lab]; A = np.arange(46, 93, 2.); out = []
    for s in (1, -1):
        y = [np.percentile(height[m], 3) if (m := solid & (abs(over_turn * s - a) < 1.5)).sum() > 60 else np.nan for a in A]; y = np.array(y); ok = ~np.isnan(y); y = np.interp(A, A[ok], y[ok]) if ok.any() else A * 0 + 99; y = np.maximum(np.minimum.accumulate(y), np.interp(A, [46, 70, 80, 92], [0, -12, -26, -42])); out.append(gaussian_filter1d(y, 1.2).round(1).tolist())
    return [[34, *A.tolist()], [60, *out[0]], [60, *out[1]]]


def main(k, h):
    o = SPEC[k]; s = h['skin']; M = marks(s); L = Line(k, M['eye']); G = Grower(k, h); r = np.random.default_rng(sum(map(ord, k)) * 5); girl = k[0] == 'f'
    pic = np.asarray(Image.open(f'{SRC}/{k}_head.webp').convert('RGB')).astype('f4') / 255; lum = pic @ LUM; warm = pic[..., 0] - pic[..., 2]; X, Y = np.meshgrid((np.arange(S) + .5) / S, (np.arange(S) + .5) / S); c = abs(X - .5)
    Q = places(s['v'], s['uv'], s['t'], 512); known = ~np.isnan(Q[..., 0]); idx = distance_transform_edt(~known, return_distances=False, return_indices=True); Q = Q[idx[0], idx[1]]; known = binary_dilation(known, iterations=3); flat = Q.reshape(-1, 3); big = lambda z: np.asarray(Image.fromarray(z.reshape(512, 512).astype('f4')).resize((S, S), Image.BILINEAR))
    if L.man and k not in BUZZ:
        hb = big((flat[:, 1] - M['eye'][1]) * 1000 / L.s); own_zone = (Y < .44) & (Y > .05) & (c < .33) & ~((c > .195) & (Y > .285)) & ~((c < .15) & (Y > .20)) & (hb > -45); L.low = None; low = edge(k, big(L.turn(flat)), hb, np.clip((.33 - lum) / .12, 0, 1) * step(.30, .20, warm), own_zone); f = HERE + '/made/edge.json'
        import fcntl
        with open(f + '.lock', 'w') as lock: fcntl.flock(lock, fcntl.LOCK_EX); z = json.load(open(f)) if os.path.exists(f) else {}; z[k] = low; json.dump(z, open(f, 'w'))
        L.low = low
    over, turn = big(L.over(flat)), big(L.turn(flat)); known = np.asarray(Image.fromarray((known * 255).astype('u1')).resize((S, S))) > 127
    zone = known & (Y < .44) & (Y > .03) & (c < .33) & ~((c > (.195 if girl else .214)) & (Y > .285)); wide = L.o['wide']; zone = blur(zone.astype('f4'), 14) * step(wide, wide - (26 if k in BUZZ else 9), abs(turn)) * step(-40, -25, over) * step(54, 40, over); side = step(48, 78, abs(turn)) * (1. if girl else 1.9 if k in BUZZ else 0); cut = step(L.o['cut'], L.o['cut'] - 8, abs(turn))
    hairy = np.clip((.33 - lum) / .12, 0, 1) * step(.30, .20, warm); skin = (lum > .33) & (pic[..., 0] > pic[..., 2] * 1.15) & (Y < .6)
    brow = (c > .01) & (c < .14) & (Y > .205) & (Y < .300); deep = distance_transform_edt(skin & ~brow) > 9
    tone, w = even(pic, deep & (Y < .42), 34); far, _ = even(pic, deep & (Y < .42), 110); tone = np.where((w > .02)[..., None], tone, far); grain, _ = even(pic, deep, 5); grain = np.where(deep[..., None], np.clip(pic / np.maximum(grain, .05), .93, 1.07), 1)
    give = np.roll(grain, (int(.16 * S) if girl else int(.12 * S)) * -1, 0); grain = np.where(deep[..., None], grain, give)
    # 1. nothing but skin below the line
    low = step(3, -1, over) * zone * cut * (np.clip(blur(hairy, 4) * 3, 0, 1)); pic = mixed(pic, tone * grain, np.clip(low, 0, 1) * ~brow)
    odd = np.clip(blur((np.clip(abs(pic @ LUM - tone @ LUM) - .018, 0, .05) / .05).astype('f4'), 3) * 2.2, 0, 1); pic = mixed(pic, tone * grain, step(1, -2, over) * step(-34, -24, over) * zone * cut * odd * ~brow * step(.212, .195, Y * (c < .14)))
    # what lies in the last finger's width before the old line was shaded for it
    near = zone * cut * step(2, -2, over) * step(-26, -14, over) * ~brow; here, hw = even(pic, skin, 12); pic = pic * (1 + (near * .7)[..., None] * (np.clip(tone / np.maximum(here, .05), .8, 1.3) - 1))
    # 2. hair above it. The skin between the first hairs gets darker and then is no longer seen
    own = (hairy > .8) & (over > 12); hair = np.median(pic[own], axis=0) if own.sum() > 3000 else np.array([.10, .09, .08]); hair = np.minimum(hair, .15); soft = L.o['soft'] * (1 + .7 * side)
    a = step(-1.5, soft, over); light = (((over < soft * 1.7) & ((cut > .5) | (hairy < .6))) | (blur((hairy < .75).astype('f4'), 7) > .06)); under = mixed(tone * grain * (1 - .26 * step(-7, soft * .8, over))[..., None], np.broadcast_to(hair * 1.05, pic.shape), step(4., soft * 1.75, over)); m = zone * step(-9, -2, over) * np.maximum((1 - step(soft * 1.5, soft * 2.0, over)) * np.maximum(cut, step(-2, 3, over) * (hairy < .6)), np.clip(blur(light.astype('f4'), 5.) * 1.3, 0, 1)); pic = mixed(pic, under, np.clip(m, 0, 1))
    # 3. single hairs
    P, N, _, U = G.scatter(400000); ov, tu = L.over(P), L.turn(P); ok = (abs(tu) < wide) & (ov > -4) & (ov < 44) & (U[:, 1] < .44) & ~((abs(U[:, 0] - .5) > (.195 if girl else .214)) & (U[:, 1] > .285)); i = np.nonzero(ok)[0]; part_ = G.st.get('part'); i = i if part_ is None or not girl else i[~((abs(P[i, 0] - part_) < .009) & (ov[i] < 9))]; p_ = np.clip(step(-5, 12, ov[i]), .0, 1) * .9 + .035; i = i[r.random(len(i)) < p_]; i = i[:int(15000 if girl else 14000)]
    A = Image.new('L', (S * SS, S * SS), 0); B = Image.new('L', (S * SS, S * SS), 128); da, db = ImageDraw.Draw(A), ImageDraw.Draw(B); kind = G.st['kind']; short = kind == 'short'; wob = lambda p: np.sin(p[0] * 310 + p[1] * 120 + 1) * .6 + np.sin(p[0] * 90 + 3 * L.o['skew']) * .7
    # a fringe is painted thinly as well, for those who are too far away to have strands
    j = np.nonzero((abs(tu) < 33) & (ov > 0) & (ov < 9))[0][:420] if k in FRINGE else np.zeros(0, int); hang = set(j.tolist())
    for q in [*i, *j]:
        p, baby = P[q], ov[q] < 3.5; fringe = q in hang; mm = (r.gamma(3, 2.6) + 3) * (1.1 if girl else .9) if baby else (r.uniform(9, 26) if not short else r.uniform(6, 15)); pos = p; n = N[q]; G.way = (lambda p: np.array([.22 * np.tanh(p[0] / .03) + .12 * np.sin(p[0] * 300), -1, 0])) if fringe else None; mm = r.uniform(18, 46) if fringe else mm; way = G.comb(p, n); ang = wob(p) * (.45 if short else .22) + r.normal(0, .55 if baby else .30 if short else .13); bend = r.normal(0, .06 if baby else .02); steps = max(3, int(mm / 2.2)); pts = []
        for j in range(steps + 1):
            y = G.bvh.find_nearest(pos.tolist()); tri = G.t[y[2]]; va, vb, vc = G.v[tri]; e0, e1, e2 = vb - va, vc - va, np.array(y[0]) - va; d00, d01, d11, d20, d21 = e0 @ e0, e0 @ e1, e1 @ e1, e2 @ e0, e2 @ e1; den = d00 * d11 - d01 * d01 + 1e-18; f = (d11 * d20 - d01 * d21) / den; g = (d00 * d21 - d01 * d20) / den; pts.append((1 - f - g) * G.uv[tri[0]] + f * G.uv[tri[1]] + g * G.uv[tri[2]])
            n = unit((1 - f - g) * G.n[tri[0]] + f * G.n[tri[1]] + g * G.n[tri[2]]); w = unit(way - n * (way @ n)); side = np.cross(n, w); an = ang + bend * j; d = w * np.cos(an) + side * np.sin(an); pos = np.array(y[0]) + d * mm / 1000 / steps
            if j % 3 == 2: way = unit(way + G.comb(pos, n))
        pts = np.array(pts) * S * SS; jump = np.linalg.norm(np.diff(pts, axis=0), axis=1).max() > .02 * S * SS
        if jump: continue
        strong = r.uniform(.25, .55) if fringe else r.uniform(.35, .75) if baby else r.uniform(.6, 1.); thick = (r.uniform(.5, .95) if baby else r.uniform(.9, 1.8)) * SS; shade = int(np.clip(r.normal(118, 34), 40, 230))
        for j in range(steps):
            t = j / steps; fade = min(1, .35 + 2.5 * t) * (1 - t) ** .55; wd = max(1, int(round(thick * (1 - .6 * t)))); seg = [tuple(pts[j]), tuple(pts[j + 1])]; da.line(seg, fill=int(255 * strong * fade), width=wd); db.line(seg, fill=shade, width=wd)
    A = np.asarray(A.resize((S, S), Image.BOX)).astype('f4') / 255 * (blur(zone, 1.) > .02) * np.clip(zone * 3, 0, 1); B = np.asarray(B.resize((S, S), Image.BOX)).astype('f4') / 128; pic = mixed(pic, np.clip(hair * np.array([1.06, 1., .94])[None, None] * (.35 + .75 * B)[..., None], 0, 1), np.clip(A * 1.1, 0, .96))
    Image.fromarray((np.clip(pic, 0, 1) * 255 + .5).astype('u1')).save(f'{OUT}/{k}_head.webp', quality=97, method=2)
    # 4. the parting: a narrow line of skin from the forehead to the crown, not quite straight
    if girl and G.st.get('part') is not None:
        x3, z3, y3 = big(flat[:, 0]), big(flat[:, 2]), big(flat[:, 1]); way = G.st['part'] + .0012 * np.sin(z3 * 160) + .0008 * np.sin(z3 * 420 + 1); near = np.exp(-((x3 - way) / .0016) ** 2) * step(4, 16, over) * step(-.035, .01, z3) * (y3 > M['eye'][1] + .03) * (Y < .44); near = near * (.62 + .38 * np.clip(blur(r.normal(size=(S, S)).astype('f4'), 3) * 9 + .5, 0, 1)); pic = mixed(pic, np.broadcast_to(tone.reshape(-1, 3)[::97].mean(0) * 0 + np.median(pic[(abs(c - .1) < .03) & (abs(Y - .36) < .03)], 0) * .60, pic.shape), np.clip(near * .62, 0, 1))
    Image.fromarray((np.clip(pic, 0, 1) * 255 + .5).astype('u1')).save(f'{OUT}/{k}_head.webp', quality=97, method=2)
    # relief and dullness go along: 0.47 is skin, 0.86 hair
    R = np.asarray(Image.open(f'{SRC}/{k}_rough.webp').convert('RGB')).astype('f4'); z = R.shape[0]; down = lambda x: np.asarray(Image.fromarray(x.astype('f4')).resize((z, z), Image.BOX)); zz = np.clip(down(zone * step(54, 40, over)) * 1.5, 0, 1); so = L.o['soft']; cov = step(so * .15, so * .55, down(over)); R[..., 1] = R[..., 1] * (1 - zz) + zz * (np.where(down(cut) > .5, np.minimum(R[..., 1], 128), R[..., 1]) * (1 - cov) + 219 * cov) if True else 0; sk = down(((over < 0) & (cut > .5)).astype('f4')) * zz; R[..., 1] = np.where((sk > .5) & (R[..., 1] > 130), 120, R[..., 1]); Image.fromarray(R.clip(0, 255).astype('u1')).save(f'{OUT}/{k}_rough.webp', quality=95, method=4)
    Z = np.asarray(Image.open(f'{SRC}/{k}_nor.webp').convert('RGB')).astype('f4'); z = Z.shape[0]; w = np.clip(down(zone * step(14, 8, over) * step(-22, -12, over)), 0, 1)[..., None]; soft_ = np.array([128, 128, 255.]); Z = Z * (1 - .75 * w) + soft_ * .75 * w; Image.fromarray(Z.clip(0, 255).astype('u1')).save(f'{OUT}/{k}_nor.webp', quality=95, method=4); print(k, 'hairs', len(i), flush=True)


if __name__ == '__main__':
    H = all_heads(); os.makedirs(OUT, exist_ok=True)
    for k in KS or SPEC: main(k, H[k])

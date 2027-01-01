"""hairline.py MESHES IN OUT [look ...] : lets the hair of every head run out onto the skin in single hairs, where it ended like the rim of a cap.
IN and OUT hold <look>_head.webp at 2048. A point of the skin counts as covered where hair is painted, or where a part of the head with hair on it
lies over it. Across the edge of that grow fine hairs, each with a length and way of its own, and the skin below gets the shade of the hair."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_closing, binary_fill_holes, binary_opening, distance_transform_edt, label
from scipy.ndimage import gaussian_filter as exact
import bpy  # noqa: F401 (brings mathutils)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = 2048; SS = 2


def gaussian_filter(z, s, mode='reflect'):
    """Wide blurs work on a quarter of the points."""
    if np.ndim(s) or s < 9 or z.shape != (S, S): return exact(z, s, mode=mode)
    q = z.reshape(S // 4, 4, S // 4, 4).mean((1, 3)).astype('f4'); return np.asarray(Image.fromarray(exact(q, s / 4, mode=mode)).resize((S, S), Image.BILINEAR))


step = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1))
# How the hair lies: back from the forehead, down over it, or short. Long fringes hang further and denser.
FRINGE = {'f1', 'f4', 'f10', 'f5', 'f9', 'f7'}
# Marks that the originals have: place and radius. And a strip of bare skin between long and short hair.
SPOTS = {'f1': [(1212, 419, 13)], 'm11': [(1290, 483, 30)], 'm2': [(1503, 730, 17), (545, 730, 17)]}
# Boxes, the same on both sides. Hair: what is light there gets dark. Skin: what is dark there gets light.
HAIR = {'m7': [(1395, 288, 1730, 415)], 'm6': [(1645, 615, 1728, 690)]}
SKIN = {'f1': [(1268, 1025, 1500, 1135)], 'f8': [(1600, 845, 1760, 1040)]}
# Boys whose sides are cut very short: there the fade is wider.
BUZZ = {'m7', 'm8', 'm11', 'm12'}
LONG = {'m4', 'm9', 'm10'}
# Dark strokes behind an ear: boxes in the picture, both sides.
CLEAN = {'f1': [(1024, 398, 1090, 482)], 'f10': [(1068, 436, 1185, 530)], 'f4': [(1275, 770, 1490, 1075)], 'f8': [(1650, 585, 1785, 850), (1430, 880, 1700, 1090), (1470, 640, 1530, 720)], 'f12': [(1560, 860, 1800, 1075)], 'm6': [(1375, 690, 1462, 870)], 'm7': [(1350, 600, 1462, 810)], 'm2': [(1385, 590, 1476, 870)], 'm12': [(1385, 600, 1476, 860)], 'f2': [(1412, 640, 1492, 930)], 'm3': [(1385, 640, 1455, 800)], 'm9': [(1700, 900, 1800, 1075)]}
mixed = lambda pic, other, m: pic * (1 - m[..., None]) + other * m[..., None]


def even(pic, good, s):
    """The mean colour of the good places around every point."""
    w = gaussian_filter(good.astype('f4'), s) + 1e-7
    return np.stack([gaussian_filter((pic[..., i] * good).astype('f4'), s) for i in range(3)], -1) / w[..., None], w


def box(t, soft=10):
    m = np.zeros((S, S), 'f4')
    for x0, y0, x1, y1 in t: m[y0:y1, x0:x1] = 1; m[y0:y1, S - x1:S - x0] = 1
    return np.clip(gaussian_filter(m, soft), 0, 1)


def stubble(r, a, long=(1.5, .62)):
    """Cut hairs, each a dot or a short stroke, in `a` of all places."""
    z = gaussian_filter(r.normal(size=a.shape).astype('f4'), long); z = z / z.std(); q = .5 * (1 + np.tanh(.85 * z))
    return np.clip((a - q) / .16 + .5, 0, 1)


def skin_first(k, pic, r):
    """What gave the pictures away: torn specks where short hair ends, strokes behind ears, a grey upper lip, seams of the mixed heads."""
    Y, X = np.mgrid[:S, :S].astype('f4') / S; c = abs(X - .5); lum = pic @ [.2126, .7152, .0722]; warm = pic[..., 0] - pic[..., 2]
    flesh_ = (lum > .33) & (pic[..., 0] > pic[..., 2] * 1.15) & (Y < .62)
    if k in CLEAN:
        flat, w = even(pic, flesh_, 24); m = box(CLEAN[k], 9) * (w > .03); ear = 0 * c
        odd = np.clip((abs(lum - flat @ [.2126, .7152, .0722]) - .012) / .03, 0, 1); m = m * (1 - ear) * np.clip(gaussian_filter(odd, 4) * 1.6, 0, 1); pic = mixed(pic, flat, np.clip(m * 1.4, 0, 1))
    if k == 'f10':                             # her brows were cut off by the fringe of the original, so she gets those of f5, which lie in the same place
        other = np.asarray(Image.open(f'{SRC}/f5_head.webp').convert('RGB')).astype('f4') / 255; l2 = other @ [.2126, .7152, .0722]; ok = (l2 > .30) & (Y > .15) & (Y < .5); base = even(other, ok, 30)[0]; m = np.clip(gaussian_filter(((c > .022) & (c < .128) & (Y > .212) & (Y < .2585)).astype('f4'), 5), 0, 1); pic = pic * (1 + m[..., None] * (np.clip(other / np.maximum(base, .05), .1, 1.05) - 1))
    # the upper lip: shade of a shaven beard, which reads as dirt when there is no sun. It keeps its grain and loses its grey.
    flat, _ = even(pic, flesh_ & (Y < .5) & ~((c < .06) & (Y > .33) & (Y < .46)) & ~((c < .13) & (Y > .20) & (Y < .315)), 60); own_, _ = even(pic, flesh_, 9)
    m = np.exp(-((c / .060) ** 4) - ((Y - .385) / .017) ** 4) * (lum > .25); pic = pic * (1 + m[..., None] * (np.clip(flat / np.maximum(own_, .05), .9, 1.35) - 1) * .75)
    if k in ('f7', 'f3', 'm7', 'm3'):           # an arc on the cheek, left from two heads
        mid, _ = even(pic, flesh_, 12); wide, _ = even(pic, flesh_, 46); m = np.clip(gaussian_filter(((c > .075) & (c < .145) & (Y > .31) & (Y < .46)).astype('f4'), 16), 0, 1) * (lum > .33); pic = pic * (1 + m[..., None] * (np.clip(wide / np.maximum(mid, .05), .7, 1.4) - 1) * .8)
    lum = pic @ [.2126, .7152, .0722]; warm = pic[..., 0] - pic[..., 2]; flesh_ = (lum > .33) & (pic[..., 0] > pic[..., 2] * 1.15) & (Y < .62)
    if k[0] == 'm' and k not in LONG:
        dark = ((lum < .25) | (lum < .30) & (warm < .12)).astype('f4'); buzz = k in BUZZ; s = 46 if buzz else 20
        d = gaussian_filter(dark, s, mode=('nearest', 'wrap')); a = step(.10, .80, d) if buzz else step(.16, .80, d)
        ears = gaussian_filter(((c > .205) & (c < .315) & (Y > .288) & (Y < .44)).astype('f4'), 6); temple = gaussian_filter(((c > .115) & (c < .32) & (Y > (.10 if buzz else .19)) & (Y < .43)).astype('f4'), 14); nape = gaussian_filter(((c > .33) & (Y > .30) & (Y < .50)).astype('f4'), 18, mode=('nearest', 'wrap'))
        where = np.clip(temple + nape, 0, 1) * (1 - ears) * step(.004, .05, d); flat, w = even(pic, flesh_, 40); flat = np.where((w > .004)[..., None], flat, np.median(pic[flesh_], axis=0)); dots = stubble(r, a * .96 + .02 * (a > .03)); black = lum < .15; full = np.where((gaussian_filter(black.astype('f4'), 24) > .01)[..., None], even(pic, black, 24)[0], np.median(pic[black], axis=0)); full = np.minimum(full, .125)
        grain = np.clip(pic / np.maximum(even(pic, flesh_, 8)[0], .05), .8, 1.2) * flesh_[..., None] + ~flesh_[..., None]; cut = flat * grain * (1 - .42 * a[..., None] * np.array([1, .97, .92])); cut = mixed(cut, full * (1 + .5 * (1 - a[..., None])) * np.array([1.06, 1., .93]), dots); solid = step(.86, .97, d)
        pic = mixed(pic, cut, where * (1 - solid))
    return np.clip(pic, 0, 1)


disc = lambda r: np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r


def places(v, uv, t, size):
    out = np.full((size, size, 3), np.nan, 'f4'); p = uv * size - .5
    for i in t:
        q = p[i]; lo = np.maximum(np.floor(q.min(0)).astype(int), 0); hi = np.minimum(np.ceil(q.max(0)).astype(int) + 1, size); e, f = q[1] - q[0], q[2] - q[0]; d = e[0] * f[1] - e[1] * f[0]
        if (hi <= lo).any() or abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); x, y = X - q[0][0], Y - q[0][1]; b = (x * f[1] - y * f[0]) / d; c = (y * e[0] - x * e[1]) / d; ok = (b > -.02) & (c > -.02) & (b + c < 1.02); out[Y[ok], X[ok]] = (1 - b - c)[ok][:, None] * v[i[0]] + b[ok][:, None] * v[i[1]] + c[ok][:, None] * v[i[2]]
    return out


def main(mesh, src, out, k):
    global SRC; SRC = src
    R = lambda s, t, z: np.fromfile(f'{mesh}/{k}_{s}', t).reshape(-1, z); v, uv, t = R('v.f32', 'f4', 3), R('uv.f32', 'f4', 2), R('t.u32', 'u4', 3).astype(int)
    pic = np.asarray(Image.open(f'{src}/{k}_head.webp').convert('RGB')).astype('f4') / 255; lum = pic @ [.2126, .7152, .0722]; r = np.random.default_rng(sum(map(ord, k)) * 7)
    for x, y, a in SPOTS.get(k, []):
        yy, xx = np.mgrid[:S, :S]; d = np.hypot(xx - x, yy - y); m = gaussian_filter((d < a).astype('f4'), 7)[..., None]; ring = ((d > a * 1.3) & (d < a * 2.1)).astype('f4'); far = gaussian_filter(ring, a) + 1e-4; pic = pic * (1 - m) + np.stack([gaussian_filter(pic[..., i] * ring, a) / far for i in range(3)], -1) * m
    X, Y = np.meshgrid((np.arange(S) + .5) / S, (np.arange(S) + .5) / S); face = (X > .22) & (X < .78) & (Y < .56)
    warm = pic[..., 0] - pic[..., 2]; dark = gaussian_filter((lum < .24) & (warm < .16), 1.) > .5
    for table in (HAIR, SKIN):
        for x0, y0, x1, y1 in table.get(k, []):
            box = ((X * S > x0) & (X * S < x1) | (X * S > S - x1) & (X * S < S - x0)) & (Y * S > y0) & (Y * S < y1); box = np.clip(gaussian_filter(box.astype('f4'), 10), 0, 1)[..., None]
            if table is HAIR: pic = pic * (1 - .80 * box * gaussian_filter((lum > .2).astype('f4'), 2)[..., None])
            else:
                good = ((lum > .34) & (pic[..., 0] > pic[..., 2] * 1.15)).astype('f4'); far = gaussian_filter(good, 26) + 1e-4; flat = np.stack([gaussian_filter(pic[..., i] * good, 26) for i in range(3)], -1) / far[..., None]; odd = np.clip(gaussian_filter(np.abs(lum - flat @ [.2126, .7152, .0722]), 3) / .03, 0, 1)[..., None] * (far > .02)[..., None]; pic = pic * (1 - box * odd) + flat * box * odd
    pic = skin_first(k, pic, r).astype('f4')
    lum = pic @ [.2126, .7152, .0722]; warm = pic[..., 0] - pic[..., 2]; dark = gaussian_filter((lum < .24) & (warm < .16), 1.) > .5
    own = binary_opening(np.pad(dark, 30), disc(20))[30:-30, 30:-30]; lab, n = label(own); big = np.bincount(lab.ravel()); big[0] = 0; own = (big > 15000)[lab] & ~((np.abs(X - .5) < .14) & (Y > .262)); own = binary_closing(np.pad(own, 50), disc(36 if k in FRINGE else 9))[50:-50, 50:-50]
    # Hair that has a shape of its own and hangs over the skin.
    tone = lum[np.clip((uv[:, 1] * S).astype(int), 0, S - 1), np.clip((uv[:, 0] * S).astype(int), 0, S - 1)]; mid = uv[t].mean(1); ml = np.stack([gaussian_filter(lum, 4)[np.clip((mid[:, 1] * S).astype(int), 0, S - 1), np.clip((mid[:, 0] * S).astype(int), 0, S - 1)]], 0)[0]
    inside = (mid[:, 0] < .36) & (mid[:, 1] > .83) | (mid[:, 0] < .22) & (mid[:, 1] > .62); hair = (ml < .24) & ~inside & (v[t][..., 1].mean(1) > v[:, 1].max() - .40)
    small = 512; P = places(v, uv, t, small); cover = np.zeros((small, small), bool); q = S // small
    if hair.sum() > 20:
        tree = BVHTree.FromPolygons(v.tolist(), t[hair].tolist()); head = np.array([0, v[:, 1].max() - .11, .02])
        for y, x in zip(*np.nonzero(~np.isnan(P[..., 0]) & face[::q, ::q] & ~own[::q, ::q])):
            a = P[y, x]; d = a - head; d /= np.linalg.norm(d); d = d * .7 + np.array([0, 0, .5]) * (a[2] > .03); hit = tree.ray_cast(Vector((a + d * .0012).tolist()), Vector(d.tolist()), .05)
            cover[y, x] = hit[0] is not None
    cov = np.asarray(Image.fromarray((binary_closing(np.pad(cover, 8), disc(2))[8:-8, 8:-8] * 255).astype('u1')).resize((S, S), Image.BICUBIC)) > 127; H = own | cov
    known = np.asarray(Image.fromarray((~np.isnan(P[..., 0]) * 255).astype('u1')).resize((S, S))) > 127
    D = distance_transform_edt(~H); inner = distance_transform_edt(H); gy, gx = np.gradient(gaussian_filter(D - inner, 7)); tint = np.median(pic[own], axis=0) if own.sum() > 1000 else np.array([.10, .09, .08]); tint = np.minimum(tint, .17)
    skin = ~H & (lum > .24)
    # shade
    shade = np.exp(-D / 22) * .17 * face * (1 - step(.0, 1., (np.abs(X - .5) < .1) * (Y > .30))); pic2 = pic * (1 - shade[..., None] * np.array([.75, 1., 1.08]) * skin[..., None])
    # closed gaps of the painted hair become hair
    fill = own & (lum > .26); pic2 = np.where(gaussian_filter(fill.astype('f4'), 1.5)[..., None] > .5, tint * 1.3, pic2)
    c = np.abs(X - .5); eyes = (c < .125) & (Y > .262) | (c < .05) & (Y > .262); holes = ((c - .066) / .050) ** 2 + ((Y - .283) / .017) ** 2 < 1; ears = (c > .20) & (c < .30) & (Y > .285); edge = face & known & (D > 0) & (D <= 1.5) & ~eyes & ~ears & (Y < (.40 if k[0] == 'f' or k in LONG else .20)); ys, xs = np.nonzero(edge); fringe = k in FRINGE
    if len(ys):
        noise = lambda s: (lambda z: z / z.std())(gaussian_filter(r.normal(size=(S, S)), s)); locks, sway = noise(13), noise(26)
        def hairs(m, into):
            """Single hairs across the edge: out over the skin, or gaps between them that reach into the hair."""
            im = Image.new('L', (S * SS, S * SS), 0); dr = ImageDraw.Draw(im)
            for i in r.integers(0, len(ys), int(m)):
                y, x = ys[i], xs[i]; g = np.array([gx[y, x], gy[y, x]]); g /= np.linalg.norm(g) + 1e-6; hang = fringe and g[1] > .45; side = abs(g[0]) > .55 and y > .2 * S; lock = np.clip(locks[y, x], -1.5, 2)
                way = g * (.28 if side else .55) + np.array([0, 1.]) * (1.1 if hang else .9 if side else .30) + np.array([-g[1], g[0]]) * (.40 * sway[y, x] + r.normal(0, .12 if hang else .25)); way /= np.linalg.norm(way)
                L = min(r.gamma(1.5, 15 if hang else 12) * (1 + .5 * (lock if not into else -lock)) + 3, 95) * (.7 if into else 1); way = -way if into else way
                bend = r.normal(0, .009); a0 = np.arctan2(way[1], way[0]); p = np.array([x, y], float) - way * r.uniform(3, 9); w0 = r.uniform(.7, 1.7); N = max(3, int(L / 4)); light = r.uniform(.5, 1.)
                for j in range(N):
                    u = j / N; a = a0 + bend * u * L; nx = p + np.array([np.cos(a), np.sin(a)]) * ((L + 6) / N); dr.line([tuple(p * SS), tuple(nx * SS)], fill=int(255 * light * (1 - u) ** .6), width=max(1, round(w0 * SS * (1 - .6 * u)))); p = nx
            return np.asarray(im.resize((S, S), Image.BOX)).astype('f4')[..., None] / 255 * (face & ~holes)[..., None]
        if k != 'f5':
            # Where a hair line really is, hair gets thinner over a finger's width and runs in and out.
            solid = binary_fill_holes(binary_closing(np.pad(own, 50), disc(26 if k in BUZZ else 12))[50:-50, 50:-50]); reach_ = .62 if k in BUZZ or fringe else 1; into = distance_transform_edt(solid) - distance_transform_edt(~solid)
            front = ((step(.285, .262, Y) if k != 'f10' else step(.245, .222, Y)) * (c < .185) if fringe else step(.225, .190, Y) * (step(.150, .105, c) if k in BUZZ else c < .2)) * (face & known) * step(-26., -12., into); reach = np.maximum(34 + 12 * np.clip(locks, -1.6, 2) + 12 * np.clip(noise(40), -1.5, 1.5), 12) * reach_; flat, fw = even(pic2, skin & (D > 14), 40); a = np.clip((into + 10) / reach, 0, 1) ** .75
            hair_, _ = even(pic2, own & (inner > 12), 16); dots = stubble(r, a * .97 + .015, (6.5, .62)); thin = mixed(flat * (1 - .38 * a[..., None]), np.minimum(hair_, .16) * np.array([1.16, 1.04, .93]), dots); pic2 = mixed(pic2, thin, front * (a < 1) * (fw > 1e-4) * step(1., .80, a))
        w = gaussian_filter(skin.astype('f4'), 14); flesh = np.stack([gaussian_filter(pic2[..., i] * skin, 14) for i in range(3)], -1) / (w[..., None] + 1e-4) * .86
        A = hairs(len(ys) * (.8 if fringe else .35), True) * .8 * (w > .01)[..., None] * own[..., None]; pic2 = pic2 * (1 - A) + flesh * A
        A = hairs(len(ys) * (1.1 if fringe else .40), False) * .85; near_ = np.where(gaussian_filter(own.astype('f4'), 24)[..., None] > .01, even(pic2, own & (inner > 10), 24)[0], tint); pic2 = pic2 * (1 - A) + np.minimum(near_, .2) * np.array([1.08, 1., .93]) * A
    Image.fromarray((np.clip(pic2, 0, 1) * 255 + .5).astype('u1')).save(f'{out}/{k}_head.webp', quality=97, method=2); print(k, 'painted', int(own.sum()), 'covered', int(cov.sum()), 'edge', len(ys), flush=True)


if __name__ == '__main__':
    mesh, src, out, *ks = sys.argv[1:]; os.makedirs(out, exist_ok=True)
    for k in ks or sorted(f[:-10] for f in os.listdir(src) if f.endswith('_head.webp')): main(mesh, src, out, k)

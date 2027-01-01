"""hairline.py MESHES IN OUT [look ...] : lets the hair of every head run out onto the skin in single hairs, where it ended like the rim of a cap.
IN and OUT hold <look>_head.webp at 2048. A point of the skin counts as covered where hair is painted, or where a part of the head with hair on it
lies over it. Across the edge of that grow fine hairs, each with a length and way of its own, and the skin below gets the shade of the hair."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_closing, binary_opening, distance_transform_edt, gaussian_filter, label
import bpy  # noqa: F401 (brings mathutils)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = 2048; SS = 2
step = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1))
# How the hair lies: back from the forehead, down over it, or short. Long fringes hang further and denser.
FRINGE = {'f1', 'f4', 'f10', 'f5', 'f9', 'f7'}
# Marks that the originals have: place and radius. And a strip of bare skin between long and short hair.
SPOTS = {'m11': [(1290, 483, 30)], 'm2': [(1503, 730, 17), (545, 730, 17)]}
# Boxes, the same on both sides. Hair: what is light there gets dark. Skin: what is dark there gets light.
HAIR = {'m7': [(1395, 288, 1730, 415)], 'm6': [(1645, 615, 1728, 705), (1692, 700, 1735, 830)]}
SKIN = {'f1': [(1268, 1025, 1500, 1135)], 'f8': [(1600, 845, 1800, 1040)]}
disc = lambda r: np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r


def places(v, uv, t, size):
    out = np.full((size, size, 3), np.nan, 'f4'); p = uv * size - .5
    for i in t:
        q = p[i]; lo = np.maximum(np.floor(q.min(0)).astype(int), 0); hi = np.minimum(np.ceil(q.max(0)).astype(int) + 1, size); e, f = q[1] - q[0], q[2] - q[0]; d = e[0] * f[1] - e[1] * f[0]
        if (hi <= lo).any() or abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); x, y = X - q[0][0], Y - q[0][1]; b = (x * f[1] - y * f[0]) / d; c = (y * e[0] - x * e[1]) / d; ok = (b > -.02) & (c > -.02) & (b + c < 1.02); out[Y[ok], X[ok]] = (1 - b - c)[ok][:, None] * v[i[0]] + b[ok][:, None] * v[i[1]] + c[ok][:, None] * v[i[2]]
    return out


def main(mesh, src, out, k):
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
    D = distance_transform_edt(~H); inner = distance_transform_edt(H); gy, gx = np.gradient(gaussian_filter(D - inner, 7)); tint = np.median(pic[own], axis=0) if own.sum() > 1000 else np.array([.10, .09, .08]); tint = np.minimum(tint, .17) * .8
    skin = ~H & (lum > .24)
    # shade
    shade = np.exp(-D / 16) * .30 * face * (1 - step(.0, 1., (np.abs(X - .5) < .1) * (Y > .30))); pic2 = pic * (1 - shade[..., None] * np.array([.75, 1., 1.08]) * skin[..., None])
    # closed gaps of the painted hair become hair
    fill = own & (lum > .26); pic2 = np.where(gaussian_filter(fill.astype('f4'), 1.5)[..., None] > .5, tint * 1.3, pic2)
    c = np.abs(X - .5); eyes = (c < .125) & (Y > .262) | (c < .05) & (Y > .262); holes = ((c - .066) / .050) ** 2 + ((Y - .283) / .017) ** 2 < 1; ears = (c > .20) & (c < .30) & (Y > .285); edge = face & known & (D > 0) & (D <= 1.5) & ~eyes & ~ears & (Y < .40); ys, xs = np.nonzero(edge); fringe = k in FRINGE
    if len(ys):
        noise = lambda s: (lambda z: z / z.std())(gaussian_filter(r.normal(size=(S, S)), s)); locks, sway = noise(13), noise(26)
        def hairs(m, into):
            """Single hairs across the edge: out over the skin, or gaps between them that reach into the hair."""
            im = Image.new('L', (S * SS, S * SS), 0); dr = ImageDraw.Draw(im)
            for i in r.integers(0, len(ys), int(m)):
                y, x = ys[i], xs[i]; g = np.array([gx[y, x], gy[y, x]]); g /= np.linalg.norm(g) + 1e-6; hang = fringe and g[1] > .45; side = abs(g[0]) > .55 and y > .2 * S; lock = np.clip(locks[y, x], -1.5, 2)
                way = g * (.28 if side else .55) + np.array([0, 1.]) * (1.1 if hang else .9 if side else .30) + np.array([-g[1], g[0]]) * (.40 * sway[y, x] + r.normal(0, .12 if hang else .25)); way /= np.linalg.norm(way)
                L = min(r.gamma(1.5, 15 if hang else 12) * (1 + .5 * (lock if not into else -lock)) + 3, 95) * (.7 if into else 1); way = -way if into else way
                bend = r.normal(0, .009); a0 = np.arctan2(way[1], way[0]); p = np.array([x, y], float) - way * r.uniform(3, 9); w0 = r.uniform(1.1, 2.6); N = max(3, int(L / 4)); light = r.uniform(.5, 1.)
                for j in range(N):
                    u = j / N; a = a0 + bend * u * L; nx = p + np.array([np.cos(a), np.sin(a)]) * ((L + 6) / N); dr.line([tuple(p * SS), tuple(nx * SS)], fill=int(255 * light * (1 - u) ** .6), width=max(1, round(w0 * SS * (1 - .6 * u)))); p = nx
            return np.asarray(im.resize((S, S), Image.BOX)).astype('f4')[..., None] / 255 * (face & ~holes)[..., None]
        w = gaussian_filter(skin.astype('f4'), 14); flesh = np.stack([gaussian_filter(pic2[..., i] * skin, 14) for i in range(3)], -1) / (w[..., None] + 1e-4) * .86
        A = hairs(len(ys) * (.8 if fringe else .7), True) * .8 * (w > .01)[..., None] * own[..., None]; pic2 = pic2 * (1 - A) + flesh * A
        A = hairs(len(ys) * (1.5 if fringe else 1.0), False) * .92; pic2 = pic2 * (1 - A) + tint * A
    Image.fromarray((np.clip(pic2, 0, 1) * 255 + .5).astype('u1')).save(f'{out}/{k}_head.webp', quality=97, method=2); print(k, 'painted', int(own.sum()), 'covered', int(cov.sum()), 'edge', len(ys), flush=True)


if __name__ == '__main__':
    mesh, src, out, *ks = sys.argv[1:]; os.makedirs(out, exist_ok=True)
    for k in ks or sorted(f[:-10] for f in os.listdir(src) if f.endswith('_head.webp')): main(mesh, src, out, k)

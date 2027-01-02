"""under6.py DUMP PICTURES [look ...] : in place, before hairline5.py. Long hair gets its own paint (strands that run down), and skin that lies under hair gets dark, so that no gap between two locks shows light skin."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/hair']; DUMP, PICS, *KS = sys.argv[1:]; os.environ['DUMP'] = DUMP
import bpy  # noqa: F401
import numpy as np
from PIL import Image
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter
from heads import all_heads
from looks import HAIR6
MIRROR = dict(f5=1, f9=-1, f3=-1)
S, LUM = 2048, np.array([.2126, .7152, .0722]); RECT = (.640, .815, .985, .985); step = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1))
save = lambda a, f, q: Image.fromarray((a.clip(0, 255) + .5).astype('u1')).save(f, quality=q, method=3)


def places(v, uv, t, size):
    out = np.full((size, size, 3), np.nan, 'f4'); p = uv * size - .5
    for i in t:
        q = p[i]; lo = np.maximum(np.floor(q.min(0)).astype(int), 0); hi = np.minimum(np.ceil(q.max(0)).astype(int) + 1, size); e, f = q[1] - q[0], q[2] - q[0]; d = e[0] * f[1] - e[1] * f[0]
        if (hi <= lo).any() or abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); x, y = X - q[0][0], Y - q[0][1]; b = (x * f[1] - y * f[0]) / d; c = (y * e[0] - x * e[1]) / d; ok = (b > -.05) & (c > -.05) & (b + c < 1.05); out[Y[ok], X[ok]] = (1 - b - c)[ok][:, None] * v[i[0]] + b[ok][:, None] * v[i[1]] + c[ok][:, None] * v[i[2]]
    return out


def main(k, h):
    o = HAIR6[k]; s = h['skin']; r = np.random.default_rng(sum(map(ord, k)) * 17); load = lambda n: np.asarray(Image.open(f'{PICS}/{k}_{n}.webp').convert('RGB')).astype('f4'); pic, rough, nor = load('head'), load('rough'), load('nor'); lum = pic @ LUM / 255
    crown = (slice(int(.04 * S), int(.20 * S)), slice(int(.06 * S), int(.28 * S))); q = pic[crown].reshape(-1, 3); q = q[q @ LUM < 64]; hair = np.median(q, 0) if len(q) > 1000 else np.array([38, 33, 30.]); hair = np.minimum(hair, 44)
    # A fringe lay over one brow: that side becomes the other one, mirrored
    if k in MIRROR:
        Y, X = (np.mgrid[:S, :S] + .5) / S; w = step(.268, .256, Y) * step(.0, .040, (X - .5) * MIRROR[k]) * step(.20, .17, abs(X - .5)); other = pic[:, ::-1]; ring = (abs(Y - .275) < .012) & (abs(abs(X - .5) - .10) < .05); gain = np.median(pic[ring & ((X - .5) * MIRROR[k] > 0)], 0) / np.median(pic[ring & ((X - .5) * MIRROR[k] < 0)], 0); pic = pic * (1 - w[..., None]) + other * gain * w[..., None]
    if k in MIRROR or k == 'f1':          # loose dark marks of an old fringe go
        Y, X = (np.mgrid[:S, :S] + .5) / S; c = abs(X - .5); lum = pic @ LUM / 255; zone = ((Y > .15) & (Y < .222) & (c < .19)) | ((c > .146) & (c < .19) & (Y > .15) & (Y < .29)); good = (lum > .36).astype('f4'); wide = gaussian_filter(good, 26) + 1e-4; fill = np.stack([gaussian_filter(pic[..., i] * good, 26) for i in range(3)], -1) / wide[..., None]; mark = gaussian_filter(((lum < .84 * (fill @ LUM / 255)) & zone).astype('f4'), 4); m = (np.clip(mark * 3, 0, 1) * (wide > .03) * gaussian_filter(zone.astype('f4'), 6))[..., None]; pic = pic * (1 - m) + fill * m; lum = pic @ LUM / 255
    if k in ('f3', 'f5'):          # they have the shape of f4's head, so scalp, ears and nape come from her picture, in their own tones
        Y, X = (np.mgrid[:S, :S] + .5) / S; c = abs(X - .5); got4 = [np.asarray(Image.open(f'{os.environ["BASE"]}/f4_{n}.webp').convert('RGB')).astype('f4') for n in ('head', 'rough', 'nor')]; at = (abs(c - .105) < .03) & (abs(Y - .375) < .03); h4 = got4[0]; l4 = h4 @ LUM / 255; isle = gaussian_filter((l4 < .27).astype('f4'), 2)[..., None]; q4 = h4[int(.05 * S):int(.2 * S), int(.08 * S):int(.25 * S)].reshape(-1, 3); q4 = np.median(q4[q4 @ LUM < 64], 0); new = h4 * (isle * (np.array([38, 29, 23.] if k == 'f3' else [30, 25, 22.]) / q4) + (1 - isle) * (np.median(pic[at], 0) / np.median(h4[at], 0)))
        w = np.maximum.reduce([step(.185, .205, c), step(.17, .145, Y), step(.160, .180, c) * step(.25, .22, Y), step(.135, .150, c) * step(.205, .18, Y)]) * step(.60, .55, Y); pic = pic * (1 - w[..., None]) + new * w[..., None]; lum = pic @ LUM / 255
        for a, b in ((rough, got4[1]), (nor, got4[2])): z = np.asarray(Image.fromarray(w.astype('f4')).resize((a.shape[0],) * 2, Image.BOX))[..., None]; a[:] = a * (1 - z) + b * z
    if k == 'f8':          # grey behind the ears
        Y, X = (np.mgrid[:S, :S] + .5) / S; c = abs(X - .5); tone = np.median(pic[(abs(c - .1) < .03) & (abs(Y - .40) < .03)], 0); w = gaussian_filter(((c > .27) & (Y > .26) & (Y < .47) & (pic[..., 0] < pic[..., 2] * 1.28) & (lum > .3)).astype('f4'), 3)[..., None]; pic = pic * (1 - w) + w * tone * (lum / (tone @ LUM / 255))[..., None].clip(.6, 1.1)
    # blots of old hair on the neck
    Y, X = (np.mgrid[:S, :S] + .5) / S; blot = (k in ('f5', 'f7', 'f3')) & (Y > (.47 if k != 'f3' else .55)) & (Y < .82) & ~((X < .215) & (Y > .57)) & ~((X > .60) & (Y > .655)); dark = blot & (lum < .26); good = (blot & (lum > .32)).astype('f4'); wide = gaussian_filter(good, 30) + 1e-4; fill = np.stack([gaussian_filter(pic[..., i] * good, 30) for i in range(3)], -1) / wide[..., None]; m = (np.clip(gaussian_filter(dark.astype('f4'), 5) * 3.5, 0, 1) * blot * (wide > .03))[..., None]; pic = pic * (1 - m) + fill * m; rough[..., 1] = np.where(np.asarray(Image.fromarray(m[..., 0].astype('f4')).resize((rough.shape[0],) * 2, Image.BOX)) > .2, np.minimum(rough[..., 1], 122), rough[..., 1])
    # under hair
    v, uv, t = s['v'].astype(float), s['uv'], s['t']; tree = BVHTree.FromPolygons(v.tolist(), t.tolist()); M = 256; Q = places(v, uv, t[uv[t][:, :, 1].max(1) < .8], M); got = ~np.isnan(Q[..., 0]); cover = np.zeros((M, M)); eye = h['head'][1] + .03; small = np.asarray(Image.fromarray((lum * 255).astype('u1')).resize((M, M), Image.BOX)) / 255.
    for y, x in np.argwhere(got):
        p = Q[y, x]; d = np.array([p[0], 0, p[2] - .03]); d /= np.linalg.norm(d) + 1e-9
        if p[1] < eye - .17 or np.degrees(abs(np.arctan2(d[0], d[2]))) < (52 if p[1] > eye - .05 else 40): continue
        if p[1] < eye - .075 and p[2] > .012: continue
        hit = tree.ray_cast(Vector(p + d * .0035), Vector(d), .060); cover[y, x] = hit[0] is not None
    ear = (abs(abs((np.arange(M) + .5) / M - .5) - .257) < .045)[None] & ((np.arange(M) + .5) / M > .27)[:, None] & ((np.arange(M) + .5) / M < .43)[:, None]
    if o.get('ears') and not ('long' in o and o.get('round', 90) < 100): cover = np.maximum(cover, ear)
    else: cover = np.where(ear, 0, cover)
    idx = distance_transform_edt(~got, return_distances=False, return_indices=True); cover = cover[idx[0], idx[1]]; w = np.asarray(Image.fromarray(gaussian_filter(cover, 1.3).astype('f4')).resize((S, S), Image.BICUBIC)).clip(0, 1); w = step(.35, .8, w)[..., None]; pic = pic * (1 - w) + w * np.minimum(pic, hair * 1.0 + .10 * pic)
    g = rough.shape[0]; wr = np.asarray(Image.fromarray(w[..., 0].astype('f4')).resize((g, g), Image.BOX)); rough[..., 1] = np.where(wr > .6, 219, rough[..., 1])
    if 'long' in o:
        x0, y0, x1, y1 = [int(a * S) for a in (RECT[0] - .014, RECT[1] - .014, RECT[2] + .013, RECT[3] + .013)]; H, W = y1 - y0, x1 - x0; n = lambda a, b: (lambda z: z / z.std())(gaussian_filter(r.normal(size=(H, W)), (a, b))); z = .45 * n(70, 1.0) + .55 * n(90, 2.6) + .5 * n(110, 9); lock = np.clip(z / 2, -1, 1)
        pic[y0:y1, x0:x1] = hair * (1 + .34 * lock)[..., None]
        for a, c in ((rough, 219),): f = a.shape[0] / S; a[int(y0 * f):int(y1 * f), int(x0 * f):int(x1 * f), 1] = c
        f = S // nor.shape[0]; zz = gaussian_filter(z, 1.5)[::f, ::f]; gx = np.gradient(zz, axis=1); a, b = y0 // f, x0 // f; nor[a:a + zz.shape[0], b:b + zz.shape[1]] = np.stack([128 - 70 * gx.clip(-.7, .7), np.full_like(gx, 128), np.full_like(gx, 250)], -1)
    save(pic, f'{PICS}/{k}_head.webp', 97); save(rough, f'{PICS}/{k}_rough.webp', 95); save(nor, f'{PICS}/{k}_nor.webp', 95); print(k, 'under hair', round(float(cover[got].mean()), 3), 'hair', hair.round(0), flush=True)


if __name__ == '__main__':
    H = all_heads()
    for k in KS or HAIR6:
        if k in HAIR6: main(k, H[k])

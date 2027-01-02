"""paint5.py IN OUT : changes of the pictures that belong to who somebody is now: tone of the skin, brows, lips, a calmer neck. All 24 heads, head/nor/rough at full size."""
import os, shutil, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, binary_fill_holes, gaussian_filter, label, map_coordinates
from looks import TONE, LOOKS
SRC, OUT = sys.argv[1:3]; KS = sys.argv[3:] or list(LOOKS); S = 2048; LUM = np.array([.2126, .7152, .0722])
step = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1))
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
# arch: the top of the bow comes down, mm. tail: the outer end goes up, mm. full: above 0 fuller and darker.
BROW = {'m2': (1.7, .5, -.10), 'm6': (1.4, .4, -.10), 'm1': (.9, .2, 0), 'm3': (.5, .2, -.05), 'f2': (.5, .3, -.28), 'f1': (.9, .6, .15), 'f3': (.3, 0, .1), 'f4': (1.3, .9, .55), 'f6': (.5, 0, .2), 'f7': (.3, .4, .1), 'f8': (1.1, .6, .25), 'f10': (1.4, .8, .0), 'f11': (.8, .5, -.15), 'f12': (1.3, .7, .5), 'f9': (.3, 0, .15), 'f5': (.7, .3, .15), 'm5': (0, .5, -.10), 'm9': (.3, .6, -.16), 'm11': (.6, .5, 0), 'm8': (.4, .4, 0), 'm4': (0, .3, -.08)}
# marks that hair left on the skin in front of the ears: boxes, the same on both sides (from and to, across and down)
MARKS = {'m10': (.150, .212, .285, .350), 'm11': (.150, .214, .300, .470), 'm8': (.125, .160, .175, .262), 'f4': (.150, .206, .300, .420), 'f11': (.160, .205, .300, .400), 'f12': (.160, .205, .300, .400)}
LIP = {'m8': .55, 'm11': .35, 'm2': .35, 'm9': .25}


def one(k):
    pic = np.asarray(Image.open(f'{SRC}/{k}_head.webp').convert('RGB')).astype('f4') / 255; Y, X = (np.mgrid[:S, :S].astype('f4') + .5) / S; c = abs(X - .5); own = (Y < .62) | (X > .36) | (X > .22) & (Y < .83)
    # light islands inside painted hair
    dark = np.pad(binary_closing((pic @ LUM < .25)[:int(.25 * S)], iterations=7), ((0, 0), (0, 0))); hole = binary_fill_holes(dark) & (pic @ LUM > .2)[:int(.25 * S)]; lab, n = label(hole); big = np.bincount(lab.ravel()); ok = (big < 40000) & (big > 60); ok[0] = False; m = np.clip(gaussian_filter(ok[lab].astype('f4'), 4) * 2.2, 0, 1)[..., None]; h_ = pic[:int(.25 * S)]; h_[:] = h_ * (1 - m) + np.median(h_[dark & ~hole], axis=0) * (1 + .25 * np.random.default_rng(1).normal(size=m.shape[:2] + (1,)).astype('f4')) * m
    if k in BROW:
        arch, tail, full = BROW[k]; mm = .00165; zone = step(.205, .220, Y) * step(.266, .250, Y) * step(.008, .02, c) * step(.145, .130, c); way = mm * (arch * np.exp(-((c - .082) / .026) ** 2) - tail * step(.095, .125, c)) * zone; yy, xx = np.mgrid[:S, :S].astype('f4'); pic = np.stack([map_coordinates(pic[..., i], [yy - way * S, xx], order=1, mode='nearest') for i in range(3)], -1)
        good = ((pic @ LUM > .33) & ~((c > .012) & (c < .137) & (Y > .212) & (Y < .268))).astype('f4'); w = gaussian_filter(good, 26) + 1e-6; flat = np.stack([gaussian_filter(pic[..., i] * good, 26) for i in range(3)], -1) / w[..., None]; m = zone * step(.256, .248, Y); q = np.clip(pic / np.maximum(flat, .05), .1, 1); pic = pic * (1 + m[..., None] * (q ** full - 1))
    if k in MARKS:
        a, b, t, u = MARKS[k]; m = gaussian_filter(((c > a) & (c < b) & (Y > t) & (Y < u)).astype('f4'), 7); lum = pic @ LUM; good = ((lum > .33) & (pic[..., 0] > pic[..., 2] * 1.15)); good &= gaussian_filter((~good).astype('f4'), 4) < .05; w = gaussian_filter(good.astype('f4'), 24) + 1e-5; flat = np.stack([gaussian_filter(pic[..., i] * good, 24) for i in range(3)], -1) / w[..., None]; odd = np.clip(gaussian_filter((np.clip(abs(lum - flat @ LUM) - .012, 0, .05) / .05).astype('f4'), 3) * 2.5, 0, 1); pic = pic + (flat - pic) * (m * odd * (w > .02))[..., None]
    L = lin(pic); skin = step(.035, .08, L @ LUM) * step(1.05, 1.18, pic[..., 0] / np.maximum(pic[..., 2], .02)) * own
    if k in LIP:
        m = np.exp(-((c / .048) ** 4) - ((Y - .414) / .019) ** 4) * LIP[k]; near = np.median(L[(abs(c - .09) < .02) & (abs(Y - .40) < .02)], axis=0); aim = near * np.array([.90, .66, .62]); soft = np.stack([gaussian_filter(L[..., i], 9) for i in range(3)], -1); red = step(.30, .40, (soft[..., 0] - soft[..., 1]) / soft[..., 0]); L = L * (1 + (m * np.maximum(red, .5))[..., None] * (np.clip(aim / np.maximum(soft, .01), .5, 1.6) - 1))
    if k in TONE: L = L * (1 + skin[..., None] * (np.array(TONE[k]) - 1))
    Image.fromarray((np.clip(srgb(np.clip(L, 0, 1)), 0, 1) * 255 + .5).astype('u1')).save(f'{OUT}/{k}_head.webp', quality=97, method=2)
    n = np.asarray(Image.open(f'{SRC}/{k}_nor.webp').convert('RGB')).astype('f4'); s = n.shape[0]; Y, X = (np.mgrid[:s, :s].astype('f4') + .5) / s; c = abs(X - .5); z = step(.50, .55, Y) * step(.80, .72, Y) * step(.28, .2, c) * (.7 if k[0] == 'f' else .45); wide = np.stack([gaussian_filter(n[..., i], 5) for i in range(3)], -1); n = n - (wide - np.array([128, 128, 255])) * z[..., None]; Image.fromarray(n.clip(0, 255).astype('u1')).save(f'{OUT}/{k}_nor.webp', quality=95, method=4); shutil.copy(f'{SRC}/{k}_rough.webp', OUT)


os.makedirs(OUT, exist_ok=True)
with ThreadPoolExecutor(2) as e: list(e.map(one, KS))

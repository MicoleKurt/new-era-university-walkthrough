"""relief.py BIG OUT [look ...] : calms the lines that make a face old in the relief pictures: from the nose to the mouth, below the eyes, across the forehead. Pores stay."""
import glob, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from hairline import FOREHEAD, PRESS, window
src, out, *ks = sys.argv[1:]; os.makedirs(out, exist_ok=True); KEEP = {'m3': .30, 'm7': .28, 'm5': .45, 'm11': .5, 'f6': .5, 'f11': .5, 'f1': .5}
for f in sorted(glob.glob(src + '/*_nor.webp')):
    k = os.path.basename(f)[:-9]
    if ks and k not in ks: continue
    n = np.asarray(Image.open(f).convert('RGB')).astype('f4') / 127.5 - 1; s = n.shape[0]
    if k in FOREHEAD:                         # the forehead that hairline.py puts in, without the relief of the painted fringe
        o = np.asarray(Image.open(f'{src}/{FOREHEAD[k][0]}_nor.webp').convert('RGB').resize((s, s))).astype('f4') / 127.5 - 1; y = np.arange(s) + .5; y = np.where(y / s < .222, .222 * s - (.222 * s - y) * PRESS.get(k, 1), y).clip(0, s - 1).astype(int); o = o[y]; w = np.clip(gaussian_filter(window(k, s).astype('f4'), 7 * s / 2048), 0, 1)[..., None]; n = n * (1 - w) + o * w
    Y, X = np.mgrid[:s, :s].astype('f4') / s; c = abs(X - .5)
    fold = np.exp(-((c - .030 - .55 * (Y - .33)) / .020) ** 2) * np.exp(-((Y - .385) / .040) ** 4); bag = np.exp(-((c - .066) / .050) ** 4 - ((Y - .318) / .016) ** 4); brow = np.exp(-(c / .12) ** 4 - ((Y - .185) / .045) ** 4)
    m = np.clip(fold + .8 * bag + .6 * brow, 0, 1) * (1 - KEEP.get(k, .62)); e = s / 1024
    for i in (0, 1): wide = gaussian_filter(n[..., i], 4 * e); n[..., i] -= wide * m
    n[..., 2] = np.sqrt(np.clip(1 - n[..., 0] ** 2 - n[..., 1] ** 2, .05, 1)); Image.fromarray(((n + 1) * 127.5 + .5).clip(0, 255).astype('u1')).save(f'{out}/{k}_nor.webp', quality=95, method=4)
    if k in FOREHEAD:                         # and how dull it is: hair where hair is painted now, skin elsewhere
        g = np.asarray(Image.open(f'{src}/{k}_rough.webp').convert('RGB')).astype('f4'); s = g.shape[0]; w = window(k, s); pic = np.asarray(Image.open(f'{out}/{k}_head.webp').convert('L').resize((s, s), Image.BOX)).astype('f4'); skin = gaussian_filter((w & (pic > 70)).astype('f4'), .8)[..., None]
        Y, X = np.mgrid[:s, :s] / s; cheek = np.median(g[(abs(abs(X - .5) - .06) < .02) & (abs(Y - .37) < .02)], axis=0); Image.fromarray((g * (1 - skin) + cheek * skin + .5).clip(0, 255).astype('u1')).save(f'{out}/{k}_rough.webp', quality=95, method=4)

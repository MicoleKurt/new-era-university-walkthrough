"""relief.py BIG OUT [look ...] : calms the lines that make a face old in the relief pictures: from the nose to the mouth, below the eyes, across the forehead. Pores stay."""
import glob, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
src, out, *ks = sys.argv[1:]; os.makedirs(out, exist_ok=True); KEEP = {'m3': .30, 'm7': .28, 'm5': .45, 'm11': .5, 'f6': .5, 'f11': .5, 'f1': .5}
for f in sorted(glob.glob(src + '/*_nor.webp')):
    k = os.path.basename(f)[:-9]
    if ks and k not in ks: continue
    n = np.asarray(Image.open(f).convert('RGB')).astype('f4') / 127.5 - 1; s = n.shape[0]; Y, X = np.mgrid[:s, :s].astype('f4') / s; c = abs(X - .5)
    fold = np.exp(-((c - .030 - .55 * (Y - .33)) / .020) ** 2) * np.exp(-((Y - .385) / .040) ** 4); bag = np.exp(-((c - .066) / .050) ** 4 - ((Y - .318) / .016) ** 4); brow = np.exp(-(c / .12) ** 4 - ((Y - .185) / .045) ** 4)
    m = np.clip(fold + .8 * bag + .6 * brow, 0, 1) * (1 - KEEP.get(k, .62)); e = s / 1024
    for i in (0, 1): wide = gaussian_filter(n[..., i], 4 * e); n[..., i] -= wide * m
    n[..., 2] = np.sqrt(np.clip(1 - n[..., 0] ** 2 - n[..., 1] ** 2, .05, 1)); Image.fromarray(((n + 1) * 127.5 + .5).clip(0, 255).astype('u1')).save(f'{out}/{k}_nor.webp', quality=95, method=4)

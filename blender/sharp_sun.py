"""Doubles the side of the pictures that tell where the sun reaches: python blender/sharp_sun.py OLD_LIGHT_DIR OUT_DIR map ...

At half the size a point on the edge of one surface was mixed with the next one on the map, so the sun leaked into corners of dark rooms. Here every
surface takes only points that are its own."""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

import fit_light as F
import trace_shipped

old, out, *names = sys.argv[1:]; head = trace_shipped.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shipped"))
for name in names:
    half = np.asarray(Image.open(os.path.join(old, name + "_sun.webp")).convert("L")).astype(np.float32); side = half.shape[0] * 2; own, _ = F.patches([p for p in head["parts"] if p.get("map") == name], side)
    c = own.reshape(side // 2, 2, side // 2, 2); pure = (c[:, 0, :, 0] == c[:, 1, :, 1]) & (c[:, 0, :, 1] == c[:, 1, :, 0]) & (c[:, 0, :, 0] == c[:, 0, :, 1]); full = np.repeat(np.repeat(pure, 2, 0), 2, 1) & (own > 0)
    y, x = np.mgrid[0:side, 0:side]; soft = map_coordinates(half, [(y - 0.5) / 2, (x - 0.5) / 2], order=1, mode="nearest"); value = np.repeat(np.repeat(half, 2, 0), 2, 1)
    # Deep inside a surface the even blend is right. Along its edge the nearest pure point counts, and patches too thin to have one keep what they had.
    from scipy.ndimage import minimum_filter
    deep = minimum_filter(full, 5); a = F.fill(np.repeat(value[..., None], 3, 2), full, own)[..., 0]; none = np.ones(own.max() + 1, bool); none[own[full]] = False; a = np.where(deep, soft, np.where(none[own], value, a))
    f = os.path.join(out, name + "_sun.webp"); Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).convert("RGB").save(f, quality=72, method=6); print(name, side, os.path.getsize(os.path.join(old, name + "_sun.webp")) // 1000, "->", os.path.getsize(f) // 1000, flush=True)

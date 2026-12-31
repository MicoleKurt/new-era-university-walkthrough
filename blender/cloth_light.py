"""Adds what tents let through to the map of the Trade Center: python blender/cloth_light.py TRACE_WITHOUT TRACE_WITH OLD_LIGHT_DIR OUT_DIR

The first trace took tent cloth for solid. The second, at half the size, lets a fifth through. The difference is smooth, so it is added to the first."""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import zoom

import fit_light as F
import trace_shipped

plain, cloth, old, out = sys.argv[1:]
parts = [p for p in trace_shipped.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shipped"))["parts"] if p.get("map") == "unlad"]
light = np.load(os.path.join(out, "unlad.npy")).astype(np.float32); side = light.shape[0]; half = side // 2; own, look = F.patches(parts, half); both = []
for folder in (plain, cloth):
    a, hit, _ = F.measured(folder, "unlad", "sky"); b, *_ = F.measured(folder, "unlad", "sun"); a = a + b
    if a.shape[0] == side: w = hit.reshape(half, 2, half, 2).astype(np.float32); a = (a.reshape(half, 2, half, 2, 3) * w[..., None]).sum((1, 3)) / np.maximum(w.sum((1, 3)), 1)[..., None]; hit = w.sum((1, 3)) > 2
    g = a @ F.LUMA; both.append(F.steady(F.denoise(F.fill(a, hit & (g > 0.004) & (g < 4), own), own, look), own))
more = np.clip(both[1] - both[0], 0, 0.6) * (own > 0)[..., None]; more[more.max(-1) < 0.008] = 0; print("cloth adds", more[own > 0].mean(0), "on average,", (more.max(-1) > 0).mean(), "of the map")
light = light + np.stack([zoom(more[..., k], 2, order=1) for k in range(3)], -1); wear = np.asarray(Image.open(os.path.join(old, "unlad.webp")).getchannel("A")); f = os.path.join(out, "unlad.webp")
Image.fromarray(np.dstack([(F.show(light) * 255 + 0.5).astype(np.uint8), wear]), "RGBA").save(f, quality=87, alpha_quality=70, exact=True, method=6, use_sharp_yuv=True); print(os.path.getsize(f))

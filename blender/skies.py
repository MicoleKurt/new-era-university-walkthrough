"""Turns the scanned skies (polyhaven.com, CC0) into files for the web page: public/sky/<time>.webp, <time>.hdr and sky.json.

The picture holds the upper half of the sky with bright parts compressed. The small .hdr lights the scene; the sun is taken
out of it and measured instead, because the page draws sunlight as a separate light that casts shadows.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from PIL import Image

import assets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIES = dict(morning="kloofendal_38d_partly_cloudy_puresky", golden="kloppenheim_06_puresky", night="qwantani_moonrise_puresky")
FIT = dict(morning=60, golden=60, night=94)      # share of the sky, in percent, that gets fine steps; the rest is compressed
W, H = 6144, 3072


# Metro Manila is hazier than the place of the scan, so the band above the horizon is brighter and milky.
HAZE = dict(morning=[0.6, 0.655, 0.735])
VEIL = dict(morning=[0.38, 0.56, 0.84, 0.08])      # colour and share of the bright humid air in front of the whole sky, sun included


def load(name):
    img = bpy.data.images.load(assets.hdri(name, "8k" if name == SKIES["morning"] else "4k")); w, h = img.size
    a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1, :, :3].copy()          # row 0 is the zenith


def write_hdr(path, a):
    """Radiance RGBE without run-length coding."""
    m = np.maximum(a.max(2), 1e-32); e = np.ceil(np.log2(m)); s = 255.0 / 2 ** e * (1 - 1e-4)
    out = np.dstack([a * s[..., None], e + 128]).clip(0, 255).astype(np.uint8); out[a.max(2) < 1e-30] = 0
    open(path, "wb").write(f"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {a.shape[0]} +X {a.shape[1]}\n".encode() + out.tobytes())


def main():
    out = os.path.join(ROOT, "public/sky"); os.makedirs(out, exist_ok=True); note = os.path.join(out, "sky.json"); info = json.load(open(note)) if os.path.exists(note) else {}
    for t, name in SKIES.items():
        if sys.argv[1:] and t not in sys.argv[1:]: continue
        a = load(name); h, w = a.shape[:2]
        el = (0.5 - (np.arange(h) + 0.5) / h) * math.pi; dom = (2 * math.pi / w) * (math.pi / h) * np.cos(el)[:, None]
        lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32); y, x = np.unravel_index(np.argmax(np.where(el[:, None] > -0.01, lum, 0)), lum.shape)
        yy, xx = np.mgrid[0:h, 0:w]; az = (xx + 0.5) / w * 2 * math.pi; e2 = el[yy]
        # refine the sun position as the centre of the brightest patch
        a0, e0 = (x + 0.5) / w * 2 * math.pi, el[y]
        cosd = np.sin(e2) * math.sin(e0) + np.cos(e2) * math.cos(e0) * np.cos(az - a0)
        disc = cosd > math.cos(math.radians(2.6)); ring = (cosd > math.cos(math.radians(6))) & ~disc
        around = np.median(a[ring], 0); sun = np.maximum(a - around, 0) * disc[..., None]
        E = (sun * dom[..., None]).sum((0, 1))                                   # sunlight on a surface facing it
        sky = np.where(disc[..., None], np.minimum(a, around * 1.5), a)
        if t in VEIL: v, far = VEIL[t][3], np.array(VEIL[t][:3], np.float32); a, sky, E = a * (1 - v) + far * v, sky * (1 - v) + far * v, E * (1 - v)
        up = np.sin(e2).clip(0); Esky = (sky * (up * dom)[..., None]).sum((0, 1))   # skylight on level ground
        info[t] = dict(azimuthInPicture=round(math.degrees(a0), 2), elevation=round(math.degrees(e0), 2), sun=[round(float(v), 3) for v in E], sky=[round(float(v), 3) for v in Esky])
        low = (el > math.radians(0.3)) & (el < math.radians(5)); info[t]["haze"] = [round(float(v), 4) for v in np.median(a[low].reshape(-1, 3), 0)]
        if t in HAZE: info[t]["haze"] = HAZE[t]
        if t in VEIL: info[t]["veil"] = VEIL[t]
        info[t]["scan"] = name
        k = 0.9 / max(float(np.percentile(lum[: h // 2], FIT[t])), 1e-6)            # brings the middle of the sky to a comfortable code value
        info[t]["k"] = round(k, 5)
        top = a[: int(h * 0.56)]; c = 1 - np.exp(-top * k); c = np.clip(c, 0, 1) ** (1 / 2.2)
        c = np.dstack([np.asarray(Image.fromarray(c[:, :, i]).resize((W, int(H * 0.56)), Image.LANCZOS)) for i in range(3)])
        c = c + np.random.default_rng(3).uniform(-0.8, 0.8, c.shape) / 255           # noise hides the steps between two code values
        Image.fromarray((c.clip(0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(out, t + ".webp"), quality=90, method=6)
        s = sky.reshape(h // 16, 16, w // 16, 16, 3).mean((1, 3)); write_hdr(os.path.join(out, t + ".hdr"), s)
        print(t, info[t], round(os.path.getsize(os.path.join(out, t + ".webp")) / 1e6, 2), "MB")
    json.dump(info, open(os.path.join(out, "sky.json"), "w"), indent=1)


if __name__ == "__main__":
    main()

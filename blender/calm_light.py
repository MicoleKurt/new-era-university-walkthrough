"""Takes the clouds out of traced room light: python calm_light.py outlines.json map.webp ...

outlines.json: {map: [[x0, y0, x1, y1], ...]}, the part of the map that each surface owns, 0 to 1 from the top left. Light never crosses from one to the next.

Few samples per texel leave soft patches a few percent brighter or darker, which show as stains on plain walls. Neighbours with nearly the
same light are averaged over about half a metre; pools of lamp light, corners and the borders between surfaces differ more and stay.
The wear in the alpha channel is not touched.
"""
import json
import os
import sys
import numpy as np
from PIL import Image

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def within(a, own):
    """Mean of three by three texels of the same surface."""
    total, sum_ = np.ones_like(a), a.copy()
    for y in (-1, 0, 1):
        for x in (-1, 0, 1):
            if x or y: same = np.roll(own, (y, x), (0, 1)) == own; sum_ += np.roll(a, (y, x), (0, 1)) * same; total += same
    return sum_ / total


def owners(boxes, side):
    """Number of the surface that each texel belongs to, with its margin of one texel. 0: none."""
    own = np.zeros((side, side), np.int32)
    for i, (x0, y0, x1, y1) in enumerate(boxes, 1): own[max(0, int(y0 * side) - 1) : int(np.ceil(y1 * side)) + 1, max(0, int(x0 * side) - 1) : int(np.ceil(x1 * side)) + 1] = i
    return own


def pass_over(img, own, reach, step, share):
    """One averaging along rows and columns, weighted by how alike the softened brightness is."""
    for axis in (1, 0):
        guide = np.log(np.maximum(within(img @ LUMA, own), 2e-3)); total = np.ones_like(guide); out = img.copy()
        for k in range(step, reach + 1, step):
            for d in (k, -k):
                g = np.roll(guide, d, axis); w = np.exp(-((g - guide) / share) ** 2 * 0.5 - (k / reach) ** 2 * 1.5); w[(w < 0.02) | (np.roll(own, d, axis) != own)] = 0
                edge = [slice(None)] * 2; edge[axis] = slice(0, k) if d > 0 else slice(-k, None); w[tuple(edge)] = 0
                out += np.roll(img, d, axis) * w[..., None]; total += w
        img = out / total[..., None]
    return img


def calm(rgb, own):
    """`rgb`: the encoded light, 0 to 1."""
    for reach, step, share in ((8, 1, 0.045), (24, 2, 0.04), (40, 3, 0.03)): rgb = pass_over(rgb, own, reach, step, share)
    return rgb


if __name__ == "__main__":
    boxes = json.load(open(sys.argv[1]))
    for f in sys.argv[2:]:
        a = np.asarray(Image.open(f).convert("RGBA"), np.float32) / 255; own = owners(boxes[os.path.basename(f)[:-5]], a.shape[0]); out = np.dstack([np.where(own[..., None] > 0, calm(a[..., :3].copy(), own), a[..., :3]), a[..., 3]])
        Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA").save(f, quality=92, alpha_quality=80, exact=True, method=5); print("calm", f, flush=True)

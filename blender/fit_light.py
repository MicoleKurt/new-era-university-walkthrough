"""Cleans what trace_shipped.py measured and puts it into the light maps: python blender/fit_light.py DIR_WITH_NPZ OLD_LIGHT_DIR OUT_DIR [map ...]

The noise goes with Open Image Denoise (pip install oidn, Apache 2.0), which is told where one surface ends and the next begins. The wear in the
alpha channel and the pictures of the sun are kept from the old maps.
"""
import ctypes
import glob
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SCALE = 2.6
ROOMS = ("gym", "unlad", "library", "sports", "management", "entrance_in")
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def patches(parts, side):
    """Number of the flat patch that every texel belongs to, 0 for none, and the direction the patch looks in. Corners of one patch share their coordinates."""
    uv = np.concatenate([p["uv"][p["idx"]] for p in parts]) * side; pos = np.concatenate([p["pos"][p["idx"]] for p in parts]); n = len(uv)
    _, ids = np.unique(np.round(uv.reshape(-1, 2) * 16).astype(np.int64), axis=0, return_inverse=True); ids = ids.reshape(-1, 3)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    k = ids.max() + 1; e = np.concatenate([ids[:, [0, 1]], ids[:, [1, 2]]]); _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (k, k)), directed=False); lab = lab[ids[:, 0]]
    count = lab.max() + 1; lo = np.full((count, 2), 1e9); hi = np.full((count, 2), -1e9)
    for c in range(3): np.minimum.at(lo, lab, uv[:, c]); np.maximum.at(hi, lab, uv[:, c])
    nor = np.cross(pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0]); look = np.zeros((count, 3)); np.add.at(look, lab, nor); look /= np.maximum(np.linalg.norm(look, axis=1, keepdims=True), 1e-12)
    own = np.zeros((side, side), np.int32); order = np.argsort(-np.prod(hi - lo, axis=1))          # small ones last
    a = np.clip(np.floor(lo - 0.6).astype(int), 0, side); b = np.clip(np.ceil(hi + 0.6).astype(int), 0, side)
    for i in order: own[a[i, 1] : b[i, 1], a[i, 0] : b[i, 0]] = i + 1
    return own, np.vstack([np.zeros((1, 3)), look]).astype(np.float32)


def fill(light, hit, own):
    """Texels without a measure take the nearest one of their own patch, or of any patch if it has none."""
    at = distance_transform_edt(~hit, return_distances=False, return_indices=True); near = (at[0], at[1]); out = light[near]; same = own[near] == own
    todo = ~same & (own > 0)
    if todo.any():
        # Grow patch by patch: every round takes over from neighbours of the same patch.
        known = hit.copy(); a = np.where(hit[..., None], light, 0)
        for _ in range(64):
            grown = np.zeros_like(a); w = np.zeros(own.shape, np.float32)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): k = np.roll(known, (dy, dx), (0, 1)) & (np.roll(own, (dy, dx), (0, 1)) == own); grown += np.roll(a, (dy, dx), (0, 1)) * k[..., None]; w += k
            new = ~known & (w > 0) & (own > 0)
            if not new.any(): break
            a[new] = grown[new] / w[new][:, None]; known |= new
        out = np.where((todo & known)[..., None], a, out)
    return out


def denoise(img, own, look):
    import oidn
    side = img.shape[0]; rng = np.random.default_rng(1); paint = np.vstack([np.zeros((1, 3)), rng.uniform(0.15, 0.95, (own.max(), 3))]).astype(np.float32)[own]; way = look[own]
    high = getattr(oidn, "__lib_oidn").oidnSetFilter1b; high.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_bool]; d = oidn.NewDevice(); oidn.CommitDevice(d); out = np.zeros_like(img); tile, pad = 1024, 48
    for y in range(0, side, tile):
        for x in range(0, side, tile):
            y0, x0, y1, x1 = max(0, y - pad), max(0, x - pad), min(side, y + tile + pad), min(side, x + tile + pad); cut = lambda q: np.ascontiguousarray(q[y0:y1, x0:x1], np.float32)
            c, p, w = cut(img), cut(paint), cut(way); r = np.zeros_like(c); f = oidn.NewFilter(d, "RT")
            for key, q in (("color", c), ("albedo", p), ("normal", w), ("output", r)): oidn.SetSharedFilterImage(f, key, q, oidn.FORMAT_FLOAT3, q.shape[1], q.shape[0])
            high(ctypes.c_void_p(f), b"hdr", True); oidn.CommitFilter(f); oidn.ExecuteFilter(f)
            e = oidn.GetDeviceError(d)
            if e and e[0]: print(e)
            oidn.ReleaseFilter(f); out[y : y + tile, x : x + tile] = r[y - y0 : y - y0 + tile, x - x0 : x - x0 + tile]
    oidn.ReleaseDevice(d); return out


def measured(folder, name, what):
    v = n = hit = None
    for f in sorted(glob.glob(os.path.join(folder, f"{name}_{what}*.npz"))):
        z = np.load(f); a = z["v"]; top = 2047 if a.max() <= 2047 and "_%s_" % what in f else 4095; a = (a.astype(np.float32) / top) ** 2 * 5.2; k = float(z["n"])
        h = np.unpackbits(z["hit"])[: a.shape[0] * a.shape[1]].reshape(a.shape[:2]).astype(bool); v, n, hit = (a * k, k, h) if v is None else (v + a * k, n + k, hit | h)
    return v / n, hit, n


def steady(light, own):
    """Takes out the soft patches that are left on plain walls: neighbours on one surface with nearly the same light share it."""
    from calm_light import pass_over
    a = show(np.minimum(light, SCALE)).astype(np.float32)
    for reach, step, share in ((6, 1, 0.12), (20, 2, 0.08), (32, 4, 0.05)): a = pass_over(a, own, reach, step, share)
    return np.where(light.max(-1, keepdims=True) > SCALE, light, a * a * SCALE)


def show(light): return np.sqrt(np.clip(light / SCALE, 0, 1))


def panes(light, parts, own):
    """One even light for every small pane of a window. The bars around it shade its edge, but the points of a map are as wide as that shade, and it would look like a cushion."""
    side = own.shape[0]; ids = set()
    for p in parts:
        if not p["mat"].startswith(("pane", "GLASS")): continue
        c = p["uv"][p["idx"]].mean(1) * side; ids.update(np.unique(own[np.clip(c[:, 1].astype(int), 0, side - 1), np.clip(c[:, 0].astype(int), 0, side - 1)]).tolist())
    ids.discard(0); from scipy.ndimage import find_objects
    n = 0; boxes = find_objects(own)
    for i in ids:
        b = boxes[i - 1]
        if b is None: continue
        at = own[b] == i; v = light[b][at]
        if len(v) > 2500: continue
        g = v @ LUMA; light[b][at] = v[g >= np.quantile(g, 0.5)].mean(0); n += 1
    print(n, "panes made even", flush=True); return light


def store(light, wear, f):
    """Writes a map. Its colours stand three times as far from grey as they are, because eight bits and packing are too coarse for faint tints. The page takes that back, see bakeHue() in src/world/baked-light.ts."""
    a = show(light); grey = a.mean(-1, keepdims=True); far = a - grey; room = np.where(far > 0, 1 - grey, grey) / np.maximum(np.abs(far), 1e-5); a = grey + far * np.clip(room.min(-1, keepdims=True), 1, 3)
    Image.fromarray(np.dstack([(a * 255 + 0.5).astype(np.uint8), wear]), "RGBA").save(f, quality=87, alpha_quality=70, exact=True, method=6, use_sharp_yuv=True)


def fit(folder, old, name, parts):
    """The clean light of one map, encoded like the old one."""
    sky, hit, n = measured(folder, name, "sky"); sun, *_ = measured(folder, name, "sun"); side = sky.shape[0]; light = sky + sun
    if name == "ground": own = np.where(hit, 1, 0).astype(np.int32); look = np.array([[0, 0, 0], [0, 0, 1]], np.float32)
    else: own, look = patches(parts, side)
    # A texel inside something that stands against the wall gets no light at all. It takes a dimmer share of the light beside it, which draws the
    # shadow in the joint, instead of black that would show as a rim.
    grey = light @ LUMA; near = np.zeros_like(grey)
    from scipy.ndimage import maximum_filter
    near = maximum_filter(np.where(hit, grey, 0), 5 if name == "ground" else 41); inside = hit & (grey < 0.004) & (near > 0.02); behind = hit & (maximum_filter(grey * hit, 3) > 4) & (grey > 0.9) & (name != "ground")          # the other: covered by a lamp
    filled = fill(light, hit & ~inside & ~behind, own)
    if name in ROOMS:
        # A few rays that found a small lamp by chance leave single points far too bright. They are held to what their neighbours got.
        from scipy.ndimage import median_filter
        g = filled @ LUMA; most = np.maximum(median_filter(g, 5) * 1.25, 0.01); filled = filled * np.minimum(1, most / np.maximum(g, 1e-6))[..., None]
    clean = denoise(filled, own, look)
    if name in ROOMS: clean = steady(clean, own) * np.where(look[own][..., 2:] < -0.9, 1.3, 1.0)          # white ceilings look dimmer from below than a camera shows them
    # A camera takes a part of the tint of a coloured floor out of the whole room.
    if name in ROOMS: g = (clean @ LUMA)[..., None]; clean = g + (clean - g) * 0.7
    clean[inside & (own > 0)] *= 0.6
    empty = own == 0; clean[empty] = 0
    # Around every patch runs a margin of one texel. It repeats the edge, for the smooth filter of the page reads across it.
    clean = np.where(empty[..., None], fill(clean, ~empty, np.zeros_like(own)), clean)
    print(name, side, f"{n:.0f} rays, {len(look)} patches, {inside.mean():.3f} hidden, mean {clean[hit].mean(0).round(3)}", flush=True)
    return np.maximum(clean if name == "ground" else panes(clean, parts, own), 0)


def even(place, look, light):
    """Corners close to each other that look the same way and got nearly the same light share it. The rest is noise of few rays, which would also cost bytes."""
    from scipy.spatial import cKDTree
    key = np.unique(np.hstack([np.round(place * 100), np.round(look * 8)]).astype(np.int32), axis=0, return_index=True, return_inverse=True); first, back = key[1], key[2].ravel(); p, n, v = place[first], look[first], show(light[first])
    d, i = cKDTree(np.hstack([p, n * 2.0])).query(np.hstack([p, n * 2.0]), k=min(16, len(p)), distance_upper_bound=0.8); gone = ~np.isfinite(d); i = np.where(gone, 0, i)
    for _ in range(2): g = v @ LUMA; w = np.exp(-(((g[i] - g[:, None]) / (0.05 * g[:, None] + 0.012)) ** 2) - (d / 0.5) ** 2); w[gone] = 0; v = (v[i] * w[..., None]).sum(1) / w.sum(1, keepdims=True)
    return v[back]


def small(f, parts, out):
    """Light of small parts for put_small.mjs: eight bits for each colour, and a list that says which part it belongs to."""
    name = os.path.basename(f)[6:-4]; mine = [p for p in parts if p.get("small") and p["file"] == name]; rows, k = [], 0; light = even(np.concatenate([p["pos"] for p in mine]), np.concatenate([p["nor"] for p in mine]), np.load(f)["light"]); light = np.minimum(light * 127 + 0.5, 127).astype(np.uint8) * 2
    for p in mine: n = len(p["pos"]); at = p["pos"].astype(np.float64).mean(0)[[0, 2, 1]] * [1, 1, -1]; rows.append(dict(name=p["name"], mat=p["mat"], count=n, at=[int(np.round(v * 100)) for v in at], **{"from": k * 3})); k += n
    assert k == len(light); light.tofile(os.path.join(out, f"small_{name}.bin")); json.dump(rows, open(os.path.join(out, f"small_{name}.json"), "w")); print("small", name, len(rows), "parts")


if __name__ == "__main__":
    import trace_shipped
    folder, old, out, *names = sys.argv[1:]; os.makedirs(out, exist_ok=True); head = trace_shipped.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shipped"))
    for name in names or sorted({os.path.basename(f).rsplit("_", 2)[0] for f in glob.glob(os.path.join(folder, "*_sky_*.npz"))}):
        light = fit(folder, old, name, [p for p in head["parts"] if p.get("map") == name]); np.save(os.path.join(out, name + ".npy"), light.astype(np.float16)); wear = np.asarray(Image.open(os.path.join(old, name + ".webp")).getchannel("A")); f = os.path.join(out, name + ".webp")
        store(light, wear, f)
        print(f, os.path.getsize(f) // 1000, "kB, was", os.path.getsize(os.path.join(old, name + ".webp")) // 1000, flush=True)
    for f in glob.glob(os.path.join(folder, "small_*.npz")): small(f, head["parts"], out)

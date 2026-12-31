"""New people from photographed heads (Microsoft Rocketbox, MIT licence): python photo_faces.py AVATARS OUT CACHE [kind ...]

All heads share one layout of the picture, so the same spot is the same part of the face on each of them. A new face takes its eyes, nose, mouth and
build from different heads, in shape as well as in skin, and its hair from another one. Noses are brought near the width that is usual in the
Philippines (mean nasal index 86, Int. J. Morphol. 2026). Writes the same files as photo_heads.py, for photo_heads.mjs."""
import glob
import json
import os
import pickle
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

import photo_heads as H

A, B, C, D, E, F, G = "Male_Adult_10", "Business_Male_02", "Male_Adult_07", "Male_Adult_09", "Male_Adult_17", "Sports_Male_03", "Police_Male_05"
I, J, K, L, M, N, O = "Female_Adult_03", "Female_Adult_11", "Sports_Female_02", "Business_Female_01", "Business_Female_03", "Female_Adult_08", "Female_Adult_09"
P, Q, R, T = "Business_Male_06", "Male_Adult_20", "Sports_Male_04", "Police_Male_07"
U, V, Z = "Female_Adult_05", "Business_Female_04", "Female_Adult_07"
# Filipinos look very different from each other, and so do these: mestizo (Spanish or American forebears: lighter, narrow and high nose, some brown in the hair),
# chinito (Chinese forebears: fair, narrow lids), moreno (the mixture most people are), and original (deep brown, broad nose, full lips).
# person -> hair and head, eyes, nose, mouth, build, tone of the skin (luminance, linear), width of the nose, height of its bridge, fullness of the lips, width of the jaw, lids lowered, brown in the hair
CAST = dict(
    m1=("Business_Male_02", A, F, A, C, 0.190, 1.04, 0.92, 1.06, 1.00, 0.08, 0.0),        # moreno
    m2=("Male_Adult_07", A, F, F, C, 0.138, 1.14, 0.83, 1.10, 1.03, 0.06, 0.0),           # original
    m3=("Business_Male_03", G, B, B, D, 0.255, 1.02, 0.92, 1.02, 1.00, 0.22, 0.0),        # chinito
    m4=("Male_Adult_01", Q, A, R, C, 0.262, 1.00, 1.00, 1.02, 0.98, 0.02, 0.55),           # mestizo
    m5=("Business_Male_06", P, R, D, C, 0.235, 1.02, 0.98, 1.04, 1.00, 0.06, 0.3),        # mestizo
    m6=("Sports_Male_04", F, D, B, C, 0.170, 1.08, 0.90, 1.08, 1.03, 0.08, 0.0),          # moreno
    m7=("Male_Adult_08", B, D, D, B, 0.240, 1.04, 0.90, 1.02, 0.97, 0.26, 0.0),           # chinito
    m8=("Business_Male_05", F, A, F, A, 0.142, 1.18, 0.82, 1.10, 1.03, 0.07, 0.0),        # original
    m9=("Business_Male_01", T, C, C, A, 0.225, 1.00, 0.98, 1.03, 1.00, 0.04, 0.25),          # mestizo
    m10=("Male_Adult_10", D, G, G, B, 0.245, 1.05, 0.89, 1.03, 0.97, 0.20, 0.0),          # chinito
    m11=("Construction_Male_08", E, F, A, F, 0.148, 1.12, 0.84, 1.10, 1.04, 0.05, 0.0),   # original
    m12=("Police_Male_06", C, A, A, A, 0.200, 1.08, 0.88, 1.06, 1.02, 0.08, 0.0),         # moreno
    f1=("Female_Adult_03", I, K, K, J, 0.245, 1.03, 0.92, 1.05, 0.97, 0.12, 0.0),         # chinita
    f2=("Female_Adult_11", J, L, J, J, 0.150, 1.02, 0.86, 1.08, 1.02, 0.06, 0.0),         # original
    f3=("Female_Adult_08", N, J, N, K, 0.270, 1.00, 0.99, 1.05, 0.97, 0.02, 0.6),         # mestiza
    f4=("Female_Adult_12", K, I, K, J, 0.258, 1.04, 0.90, 1.00, 0.98, 0.22, 0.0),         # chinita
    f5=("Female_Adult_14", I, L, K, J, 0.185, 1.00, 0.94, 1.02, 0.98, 0.08, 0.2),         # morena
    f6=("Female_Adult_07", Z, J, U, J, 0.240, 1.00, 0.98, 1.05, 0.98, 0.04, 0.35),         # mestiza
    f7=("Female_Adult_05", K, K, I, I, 0.250, 1.02, 0.91, 1.03, 0.95, 0.24, 0.0),         # chinita
    f8=("Business_Female_04", V, J, I, V, 0.225, 1.00, 0.98, 1.05, 1.00, 0.02, 0.3),      # mestiza
    f9=("Sports_Female_02", J, L, J, K, 0.142, 1.03, 0.86, 1.08, 1.00, 0.05, 0.0),        # original
    f10=("Business_Female_03", I, K, J, L, 0.180, 1.10, 0.86, 1.06, 1.02, 0.10, 0.0),     # morena
    f11=("Female_Adult_02", J, K, L, J, 0.135, 1.14, 0.84, 1.04, 1.00, 0.05, 0.0),        # original
    f12=("Female_Adult_09", O, J, I, J, 0.195, 1.04, 0.93, 1.06, 0.99, 0.06, 0.2))        # morena
# hair falls over the left half of these faces, so their right half stands for both
HALF = {I, K}
SIDE = int(os.environ.get("SIDE", 1024))
W = H.W


def hue(tone):
    """Deep skin is redder and richer in colour than fair skin."""
    f = np.clip((tone - 0.18) / 0.16, 0, 1); d = np.clip((0.15 - tone) / 0.05, 0, 1); h = np.array([1.56, 0.895, 0.52]) * (1 - f) + np.array([1.40, 0.925, 0.66]) * f + np.array([0.06, -0.01, -0.03]) * d; return h / (h @ W)


Y, X = (np.mgrid[:SIDE, :SIDE] + 0.5) / SIDE          # y from the top, x from the left
bump = lambda x, y, rx, ry: np.exp(-(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2))
step = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1))


def raster(p, z, tri, size):
    """Which triangle covers each pixel, the nearest first, with its weights."""
    deep = np.full((size, size), -1e9); own = np.full((size, size), -1); bary = np.zeros((size, size, 3)); q = p[tri]; lo = np.floor(q.min(1)).astype(int); hi = np.ceil(q.max(1)).astype(int) + 1
    for i in range(len(tri)):
        x0, y0 = np.maximum(lo[i], 0); x1, y1 = np.minimum(hi[i], size)
        if x0 >= x1 or y0 >= y1: continue
        a, b, c = q[i]; d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9: continue
        x, y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5); w1 = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / d; w2 = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d; w0 = 1 - w1 - w2
        near = w0 * z[tri[i, 0]] + w1 * z[tri[i, 1]] + w2 * z[tri[i, 2]]; m = (np.minimum(np.minimum(w0, w1), w2) >= -1e-3) & (near > deep[y0:y1, x0:x1]); deep[y0:y1, x0:x1][m] = near[m]; own[y0:y1, x0:x1][m] = i; bary[y0:y1, x0:x1][m] = np.stack([w0, w1, w2], -1)[m]
    return own, bary


def fill(a, known, r=(1, 2, 4, 8, 16, 32, 64)):
    """Carries what is known over the edge, so that reading beside it finds something sensible."""
    out = np.where(known[..., None], a, 0.0); have = known.astype(float)
    for s in r:
        g = gaussian_filter(known.astype(float), s); m = (have < 0.5) & (g > 0.02)
        if m.any(): out[m] = np.stack([gaussian_filter(np.where(known, a[..., c], 0), s)[m] / g[m] for c in range(a.shape[2])], -1); have[m] = 1
    return out


class Head:
    """One photographed head: mesh, position of every spot of the picture, skin."""

    known = {}

    def __new__(cls, root, cache, name):
        if name not in cls.known: h = super().__new__(cls); h.read(root, cache, name); cls.known[name] = h
        return cls.known[name]

    def read(self, root, cache, name):
        f = f"{cache}/{name}.pkl"
        if not os.path.exists(f):
            d, eyes, joints, parts = H.avatar(root, name); G = {}
            for k in parts: off = np.cumsum([0] + [len(g[0]) for g in parts[k]]); G[k] = [np.vstack([g[i] for g in parts[k]]) for i in range(4)] + [np.vstack([g[4] + o for g, o in zip(parts[k], off)])]
            os.makedirs(cache, exist_ok=True); pickle.dump((d, eyes, joints, G), open(f, "wb"))
        self.name = name; self.dir, eyes, joints, self.parts = pickle.load(open(f, "rb")); self.eyes = np.array(eyes, float); self.mid = self.eyes.mean(0); self.joints = joints
        v, n, uv, w, t = self.parts["head"]; at = np.stack([uv[:, 0], 1 - uv[:, 1]], 1); face = ((at[t] > (0.12, 0.02)) & (at[t] < (0.88, 0.60))).all((1, 2)); t = t[face]
        own, bary = raster(at * 512, v[:, 2], t, 512); T = t[np.maximum(own, 0)]; pos = (v[T] * bary[..., None]).sum(2) - self.mid; pos = fill(pos, own >= 0); self.place = np.stack([map_coordinates(pos[..., c], [Y * 512 - 0.5, X * 512 - 0.5], order=1, mode="nearest") for c in range(3)], -1)
        self.color = self.picture("head_color"); self.normal = self.picture("head_normal", False); lum = self.color @ W
        if name in HALF:
            m = (1 - step(0.485, 0.505, X))[..., None]; flip = self.normal[:, ::-1].copy(); flip[..., 0] = 1 - flip[..., 0]; self.half = [self.color * (1 - m) + self.color[:, ::-1] * m, self.normal * (1 - m) + flip * m]
        else: self.half = [self.color, self.normal]
        core = (bump(0.5, 0.33, 0.10, 0.10) > 0.35) & (bump(0.43, 0.27, 0.05, 0.03) < 0.4) & (bump(0.57, 0.27, 0.05, 0.03) < 0.4) & (bump(0.5, 0.41, 0.05, 0.03) < 0.4); px = self.color[core]; l = lum[core]; self.mean = px[(l > np.percentile(l, 30)) & (l < np.percentile(l, 95))].mean(0)
        chroma = self.color / np.maximum(lum, 1e-4)[..., None]; off = ((chroma - self.mean / (self.mean @ W)) ** 2).sum(-1); self.skin = np.clip((lum / (self.mean @ W) - 0.22) / 0.2, 0, 1) * np.exp(-off / 0.9)

    def picture(self, kind, light=True):
        f = glob.glob(f"{self.dir}/Textures/*_{kind}.tga"); a = np.asarray(Image.open(f[0]).convert("RGB").resize((SIDE, SIDE), Image.LANCZOS), np.float64) / 255; return H.lin(a) if light else a

    def even(self):
        """Skin around its own mean, so that skins of different people meet without a seam."""
        c = self.half[0] / self.mean
        if self.name in (I, M, V): l = (c @ W)[..., None]; lid = np.maximum(bump(0.42, 0.262, 0.07, 0.035), bump(0.58, 0.262, 0.07, 0.035))[..., None]; c = c + (l - c) * 0.75 * lid          # no make-up
        return c


# where each part of the face lies in the picture
PARTS = dict(eyes=np.maximum(bump(0.425, 0.265, 0.075, 0.050), bump(0.575, 0.265, 0.075, 0.050)) * 3, nose=bump(0.5, 0.335, 0.055, 0.075) * 3.2, mouth=bump(0.5, 0.413, 0.075, 0.045) * 3, build=np.full((SIDE, SIDE), 0.35), top=40 * (1 - step(0.150, 0.225, Y)))
total = sum(PARTS.values()); PARTS = {k: v / total for k, v in PARTS.items()}
FACE = step(0.0, 1.0, (0.215 - np.abs(X - 0.5)) / 0.075) * step(0.0, 1.0, (Y - 0.13) / 0.06) * step(0.0, 1.0, (0.60 - Y) / 0.10)


def read(img, at):
    """Values of a picture at places given as x and y from the top."""
    p = [at[:, 1] * SIDE - 0.5, at[:, 0] * SIDE - 0.5]; return np.stack([map_coordinates(img[..., c], p, order=1, mode="nearest") for c in range(img.shape[2])], -1)


def muscles(root, cache, name):
    """How strongly each corner follows the bones of the face, in the order of Head.parts, and where those bones sit."""
    f = f"{cache}/{name}.muscles.pkl"
    if os.path.exists(f): return pickle.load(open(f, "rb"))
    import bpy
    H.avatar(root, name); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); up = lambda p: (p.x, p.z, -p.y); bones = [b.name for b in arm.data.bones if any(k in b.name for k in ("Mouth", "Lip", "Jaw", "Blink", "Cheek", "Eyebrow", "MNose"))]; at = {b[6:]: up(arm.matrix_world @ arm.data.bones[b].head_local) for b in bones}; parts = {}
    for o in (o for o in bpy.data.objects if o.type == "MESH"):
        me = o.data; lv = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", lv); w = {b[6:]: np.zeros(len(me.vertices), np.float32) for b in bones}; names = [g.name for g in o.vertex_groups]
        for x in me.vertices:
            for g in x.groups:
                if names[g.group] in bones: w[names[g.group][6:]][x.index] = g.weight
        for s in o.material_slots:
            k = "head" if "head" in s.material.name.lower() else "hair" if "opac" in s.material.name.lower() else "body"; parts.setdefault(k, []).append({b: x[lv] for b, x in w.items()})
    out = at, {k: {b: np.concatenate([p[b] for p in ps]) for b in ps[0]} for k, ps in parts.items()}; pickle.dump(out, open(f, "wb")); return out


def turn(v, centre, angle):
    """Way of points that turn about an axis from ear to ear. Positive opens the mouth and shuts the upper lid."""
    y, z = v[:, 1] - centre[1], v[:, 2] - centre[2]; c, s = np.cos(angle), np.sin(angle); return np.stack([np.zeros(len(v)), y * c - z * s - y, y * s + z * c - z], 1)


def moves(v, w, at, eyes, jaw):
    """Two sets of four numbers for each corner, in metres: way of a blink and of an open mouth (up and forward), and way of a smile and lift of the brows."""
    a, b = np.zeros((len(v), 4)), np.zeros((len(v), 4)); smile = np.zeros((len(v), 3))
    for side, eye in zip("LR", eyes):
        top, low = np.clip(w[side + "EyeBlinkTop"] / 0.75, 0, 1), np.clip(w[side + "EyeBlinkBottom"] / 0.32, 0, 1);
        # two bones share the lids with the head
        lean = np.degrees(np.arctan2(v[:, 1] - eye[1], v[:, 2] - eye[2])); mid = np.abs(v[:, 0] - eye[0]) < 0.006; near = np.linalg.norm(v - eye, axis=1) < 0.024
        t, l = lean[mid & near & (top > 0.6)], lean[mid & near & (low > 0.6)]
        if not len(t) or not len(l): print("  no lids"); continue
        shut = np.radians(np.clip(np.percentile(t, 3) - np.percentile(l, 97), 8, 50)); a[:, :2] += (turn(v, eye, (shut * 1.06 + 0.05) * top) + turn(v, eye, -shut * 0.10 * low))[:, 1:]; smile += turn(v, eye, -shut * 0.16 * low); out = np.sign(eye[0])
        smile += w[side + "MouthCorner"][:, None] * (0.0038 * out, 0.0046, -0.0034) + w[side + "Cheek"][:, None] * (0.0010 * out, 0.0024, 0.0012) + w[side + "MouthBottom"][:, None] * (0.0016 * out, 0.0014, -0.0010); b[:, 3] += w[side + "InnerEyebrow"] * 0.0026 + w[side + "OuterEyebrow"] * 0.0034
    b[:, 3] += w["MMiddleEyebrow"] * 0.0014; smile += w["MUpperLip"][:, None] * (0, 0.0010, -0.0010); a[:, 2:] = turn(v, at["MJaw"], np.radians(6.5) * jaw)[:, 1:]; b[:, :3] = smile; return np.hstack([a, b])


def vertex_normals(v, t):
    key = np.unique(np.round(v * 2e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); s = np.zeros((key.max() + 1, 3))
    for i in range(3): np.add.at(s, key[t[:, i]], f)
    s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-12); return s[key]


def plain(v, n, uv, w, t):
    """The triangles without the ring in the lip: a small loose piece right at the mouth."""
    key = np.unique(np.round(v * 2e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); up = np.arange(key.max() + 1); q = key[t]
    while True:
        low = up[q].min(1); new = up.copy(); np.minimum.at(new, q.ravel(), np.repeat(low, 3)); new = new[new]
        if (new == up).all(): break
        up = new
    piece = up[q[:, 0]]; at = np.stack([uv[:, 0], 1 - uv[:, 1]], 1); lips = v[(np.abs(at[:, 0] - 0.5) < 0.05) & (np.abs(at[:, 1] - 0.413) < 0.03)].mean(0); drop = np.zeros(len(t), bool)
    for i in np.unique(piece):
        m = piece == i; c = v[t[m]].mean((0, 1))
        if m.sum() < 120 and np.linalg.norm(c - lips) < 0.032 and c[2] > lips[2] - 0.012: drop |= m; print("  loose piece of", m.sum(), "triangles taken out")
    return t[~drop]


def index(place):
    """Nasal index: width of the wings against the height from the root to the base."""
    at = lambda x, y: place[int(y * SIDE), int(x * SIDE)]; return 100 * np.linalg.norm(at(0.543, 0.352) - at(0.457, 0.352)) / np.linalg.norm(at(0.5, 0.272) - at(0.5, 0.378))


def young(e, man):
    """The face of a student of about twenty: a shorter and softer lower face, full cheeks, a smaller nose, eyes that take more room."""
    e = e.copy(); y = e[..., 1].copy(); side = np.abs(X - 0.5)
    low = 1 - step(-0.085, -0.030, y); e[..., 1] = y + low * (-0.030 - y) * (0.075 if man else 0.050)          # nose to chin
    corner = bump(0.36, 0.47, 0.07, 0.07) + bump(0.64, 0.47, 0.07, 0.07); e[..., 0] *= 1 - (0.050 if man else 0.040) * np.minimum(corner, 1)          # the angle of the jaw
    cheek = np.minimum(bump(0.405, 0.375, 0.050, 0.045) + bump(0.595, 0.375, 0.050, 0.045), 1); e[..., 2] += 0.0030 * cheek; e[..., 0] += np.sign(e[..., 0]) * 0.0012 * cheek
    fold = np.minimum(bump(0.445, 0.385, 0.022, 0.030) + bump(0.555, 0.385, 0.022, 0.030), 1); e[..., 2] += 0.0014 * fold          # no crease from nose to mouth
    under = np.minimum(bump(0.43, 0.302, 0.035, 0.014) + bump(0.57, 0.302, 0.035, 0.014), 1); e[..., 2] += 0.0011 * under          # nor bags below the eyes
    nose = bump(0.5, 0.345, 0.045, 0.045); e[..., 2] -= 0.0016 * nose; e[..., 1] += 0.0014 * bump(0.5, 0.36, 0.04, 0.03)
    if man: e[..., 2] -= 0.0016 * np.exp(-((Y - 0.235) / 0.022) ** 2) * (side < 0.14)          # less of a ridge above the eyes
    return np.stack([gaussian_filter(e[..., c], 2.0 * SIDE / 1024) for c in range(3)], -1)


def fresh(skin, relief, man, own):
    """Even skin: spots, folds and the shadow of a beard fade, lips, brows, lashes and nostrils stay sharp. `own`: skin and not hair."""
    q = SIDE / 1024; keep = np.maximum.reduce([bump(0.5, 0.413, 0.075, 0.028), bump(0.43, 0.262, 0.075, 0.042), bump(0.57, 0.262, 0.075, 0.042), 0.8 * bump(0.5, 0.362, 0.045, 0.020)]); keep = np.clip(keep * 1.7 - 0.25, 0, 1); area = FACE * own * (1 - keep)
    w = np.clip(area, 1e-3, 1); mean = lambda s: np.stack([gaussian_filter(skin[..., c] * w, s * q) for c in range(3)], -1) / gaussian_filter(w, s * q)[..., None]
    fine, wide = mean(5), mean(34); out = wide + (fine - wide) * 0.42 + (skin - fine) * 0.60          # half of what is as large as a fold or a stain
    if man:
        beard = np.maximum(bump(0.5, 0.455, 0.13, 0.055), bump(0.5, 0.388, 0.065, 0.016)) * (1 - keep); cheek = (skin * (bump(0.40, 0.34, 0.03, 0.03) + bump(0.60, 0.34, 0.03, 0.03))[..., None]).sum((0, 1)) / (bump(0.40, 0.34, 0.03, 0.03) + bump(0.60, 0.34, 0.03, 0.03)).sum(); lift = np.clip(cheek * 0.95 / np.maximum(mean(12), 1e-3), 1, 1.8); out *= 1 + (lift - 1) * (0.85 * np.clip(beard * 1.4, 0, 1))[..., None]
    skin = skin * (1 - area[..., None]) + out * area[..., None]; soft = np.stack([gaussian_filter(relief[..., c], 6 * q) for c in range(3)], -1); flat = np.array([0.5, 0.5, 1.0]); calm = flat + (soft - flat) * 0.45 + (relief - soft) * 0.55; return skin, relief * (1 - area[..., None]) + calm * area[..., None]


def make(k, spec, root, cache, out):
    hair, eyes, nose, mouth, build, tone, wide, bridge, lips, jaw, lids, brown = spec; get = lambda n: Head(root, cache, n); base = get(hair); src = dict(eyes=get(eyes), nose=get(nose), mouth=get(mouth), build=get(build), top=base)
    # ---- shape
    place = sum(PARTS[p][..., None] * src[p].place for p in src); e = place.copy()
    wing = bump(0.5, 0.352, 0.075, 0.035); e[..., 0] *= 1 + (wide - 1) * wing
    root_ = bump(0.5, 0.285, 0.028, 0.045); cheek = src["build"].place[int(0.30 * SIDE), int(0.40 * SIDE), 2]; e[..., 2] = np.where(root_ > 0, cheek + (e[..., 2] - cheek) * (1 - (1 - bridge) * root_), e[..., 2])
    lip = bump(0.5, 0.413, 0.060, 0.024); line = e[int(0.413 * SIDE), SIDE // 2, 1]; e[..., 1] = line + (e[..., 1] - line) * (1 + (lips - 1) * 1.6 * lip); e[..., 2] += 0.0016 * (lips - 1) / 0.1 * lip
    e[..., 0] *= 1 + (jaw - 1) * step(0.34, 0.46, Y)
    e = young(e, k[0] == "m")
    move = (e - base.place) * FACE[..., None]; move = np.stack([gaussian_filter(move[..., c], 3) for c in range(3)], -1)
    # the lids stay on the eyeballs of the head that carries them
    lid = np.maximum(bump(0.43, 0.281, 0.030, 0.014), bump(0.57, 0.281, 0.030, 0.014)); move[..., 2] *= 1 - lid; move *= 1 - 0.45 * lid[..., None]
    G = {}; v, n, uv, w, t = base.parts["head"]; at = np.stack([uv[:, 0], 1 - uv[:, 1]], 1); front = ((at > (0.2, 0.05)) & (at < (0.8, 0.56))).all(1); d = np.zeros_like(v); d[front] = read(move, at[front])
    # lips, gums and lids behind the surface go along with what lies in front of them
    inner = np.where(~front)[0]; far, near = cKDTree(v[front]).query(v[inner]); d[inner] = d[np.where(front)[0][near]] * np.exp(-far / 0.012)[:, None]
    before = vertex_normals(v, t); v2 = v + d; after = vertex_normals(v2, t); n2 = n + after - before
    # lids that cover a little more of the eye, as far as a slow blink would bring them
    bones, pull = muscles(root, cache, hair); v2 = v2 + np.hstack([np.zeros((len(v), 1)), moves(v, pull["head"], bones, base.eyes, w[:, 1])[:, :2]]) * lids; n2 /= np.maximum(np.linalg.norm(n2, axis=1, keepdims=True), 1e-9); G["head"] = [v2, n2, uv, w, t]
    if "hair" in base.parts:
        v, n, uv, w, t = base.parts["hair"]; far, near = cKDTree(base.parts["head"][0]).query(v, 6); g = 1 / (far + 0.002); G["hair"] = [v + (d[near] * (g / g.sum(1, keepdims=True) * np.exp(-far / 0.03))[..., None]).sum(1), n, uv, w, t]
        # strands take their light like the round head below them, and all face outwards: else some turn black
        v = G["hair"][0]; way = v - (base.mid + (0, 0.015, -0.085)); way /= np.linalg.norm(way, axis=1, keepdims=True); n = np.where((n * way).sum(1, keepdims=True) < 0, -n, n); n = 0.75 * way + 0.25 * n; n /= np.linalg.norm(n, axis=1, keepdims=True); G["hair"][1] = n
        flat = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); back = (flat * n[t].mean(1)).sum(1) < 0; t = t.copy(); t[back] = t[back][:, [0, 2, 1]]; G["hair"][4] = t
    # ---- skin: every head gives what is skin on it, the hair of the first one stays on top
    gain = tone * hue(tone); share = {p: PARTS[p] * (0.02 + gaussian_filter(src[p].skin, 2)) if p == "build" else PARTS[p] * (1 - step(0.110, 0.135, np.abs(X - 0.5))) if p == "eyes" and src[p].name == I else PARTS[p] for p in src}; band = (np.abs(X - 0.5) < 0.05) & (np.abs(Y - 0.200) < 0.018); below = sum((PARTS[p][..., None] * src[p].even())[band].sum(0) for p in src if p != "top") / sum(PARTS[p][band].sum() for p in src if p != "top"); fit = np.clip(below / (base.color / base.mean)[band].mean(0), 0.75, 1.35) if base.skin[band].mean() > 0.6 else 1.0
    look = lambda p: base.color / base.mean * fit if p == "top" else src[p].even(); s = sum(share.values()); new = sum((share[p] / s)[..., None] * look(p) for p in src); nor = sum((share[p] / s)[..., None] * (base.normal if p == "top" else src[p].half[1]) for p in src)
    own = base.color / base.mean; keep = np.minimum(FACE, step(0.0, 1.0, (0.175 - np.abs(X - 0.5)) / 0.06)) * np.clip(gaussian_filter(np.maximum(base.skin, (bump(0.5, 0.33, 0.12, 0.12) > 0.5) | (bump(0.5, 0.47, 0.13, 0.09) > 0.4)), 2.5) * 1.6 - 0.35, 0, 1); skin = own * (1 - keep[..., None]) + new * keep[..., None]; relief = base.normal * (1 - keep[..., None]) + nor * keep[..., None]
    skin, relief = fresh(skin, relief, k[0] == "m", keep)
    lum = own @ W; is_skin = np.maximum(base.skin, keep); color = skin * gain
    # hair becomes black and keeps its strands
    v, _, uv, _, t = base.parts["head"]; top = H.scalp(uv, v, t, base.eyes, SIDE); back = H.scalp(uv, v, t, base.eyes, SIDE, top=0.085); dark = np.clip(top * (1 - gaussian_filter(is_skin, 1.2)) * 1.5, 0, 1); dark = np.maximum(dark, back * np.clip((0.75 - lum) / 0.2, 0, 1)); m = dark > 0.5
    if m.any(): shine = np.clip(lum / max(1e-4, np.median(lum[m])), 0, 4); black = (0.0085 * shine**0.7)[..., None] * (np.array([1.12, 0.98, 0.90]) * (1 - brown) + np.array([2.9, 1.55, 0.85]) * brown); color = color * (1 - dark[..., None]) + black * dark[..., None]
    # brows and lashes as dark as the hair
    brow = np.maximum(bump(0.425, 0.243, 0.07, 0.022), bump(0.575, 0.243, 0.07, 0.022)) * np.clip((0.62 - (skin @ W)) / 0.35, 0, 1); color = color * (1 - 0.6 * brow[..., None])
    # eyes: brown ones, from one photograph
    cx, cy = 0.2647, 0.9307; r = np.hypot(X - cx, Y - cy); give = get(A).color; ring = 1 - step(0.0250, 0.0290, r); eye = give * 0.60; l = (give @ W)[..., None]; iris = np.clip(l * 0.20, 0.003, 0.034) * np.array([1.75, 0.92, 0.45]) + 0.8 * step(0.35, 0.6, l); eye = eye * (1 - ring[..., None]) + iris * ring[..., None]; near = (1 - step(0.060, 0.070, r))[..., None]; color = color * (1 - near) + eye * near
    # the upper lid and its lashes shade the ball below them
    color = color * (1 - near * (0.50 * (1 - step(cy - 0.017, cy - 0.003, Y)) + 0.18 * step(0.010, 0.024, np.abs(X - cx)))[..., None])
    # inside of the mouth and the rest of the corner come as they are
    rest = ((X < 0.20) & (Y > 0.59) | (X < 0.36) & (Y > 0.83))[..., None] * (1 - near); color = color * (1 - rest) + base.color * rest * 0.42          # little light gets in there
    pic = (np.clip(H.srgb(np.clip(color, 0, 1)), 0, 1) * 255 + 0.5).astype(np.uint8); Image.fromarray(pic).save(f"{out}/{k}_head.webp", quality=88, method=6); Image.fromarray((np.clip(relief, 0, 1) * 255).astype(np.uint8)).resize((SIDE // 2, SIDE // 2), Image.LANCZOS).save(f"{out}/{k}_nor.webp", quality=84, method=6)
    # wet eyes, moist lips, dull hair; three.js reads the roughness from the green channel
    gloss = 0.50 - 0.05 * bump(0.5, 0.30, 0.03, 0.10) - 0.05 * bump(0.5, 0.17, 0.10, 0.05) - 0.12 * bump(0.5, 0.413, 0.045, 0.018); gloss = gloss * (1 - dark) + 0.86 * dark; gloss = np.where(near[..., 0] > 0.5, 0.10, np.where(rest[..., 0] > 0.5, 0.92, gloss)); a = np.zeros((SIDE, SIDE, 3), np.uint8); a[..., 1] = gloss * 255; Image.fromarray(a).resize((256, 256), Image.BOX).save(f"{out}/{k}_rough.webp", quality=80, method=6)
    info = dict(avatar=f"{hair} + {eyes}, {nose}, {mouth}, {build}", eyes=base.eyes.tolist(), joints=base.joints, parts={}, tone=tone, skin=gain.tolist(), nor=True)
    if "hair" in G:
        f = glob.glob(f"{base.dir}/Textures/*_opacity_color.tga")[0]; a = np.asarray(Image.open(f).convert("RGBA").resize((512, 512), Image.LANCZOS), np.float64) / 255; l = H.lin(a[..., :3]) @ W; mean = (l * a[..., 3]).sum() / max(1e-6, a[..., 3].sum()); c = (0.0085 * np.clip(l / max(mean, 1e-4), 0, 4) ** 0.5)[..., None] * (np.array([1.12, 0.98, 0.90]) * (1 - brown) + np.array([2.9, 1.55, 0.85]) * brown)
        Image.fromarray((np.dstack([H.srgb(np.clip(c, 0, 1)), a[..., 3]]) * 255).astype(np.uint8), "RGBA").save(f"{out}/{k}_hair.webp", quality=86, method=6, exact=True)
    if hair == "Female_Adult_12": G["head"][4] = plain(*G["head"])
    for p in G:
        way = moves(G[p][0], pull[p], bones, base.eyes, G[p][3][:, 1]); far = cKDTree(np.hstack([G[p][0], G[p][2]]))
        v, n, uv, w, t = H.weld(*G[p]); way = way[far.query(np.hstack([v, uv]))[1]]; uv = uv.copy(); uv[:, 1] = 1 - uv[:, 1]
        for s, x in (("v", v), ("n", n), ("uv", uv), ("w", w), ("m", way)): x.astype(np.float32).tofile(f"{out}/{k}_{p}_{s}.f32")
        t.astype(np.uint32).tofile(f"{out}/{k}_{p}_t.u32"); info["parts"][p] = [len(v), len(t)]
    print(k, info["avatar"], "nasal index %.0f, base %.0f" % (index(e), index(base.place)), flush=True); return info


if __name__ == "__main__":
    root, out, cache, *kinds = sys.argv[1:]; os.makedirs(out, exist_ok=True); info = {k: make(k, CAST[k], root, cache, out) for k in kinds or CAST}; f = f"{out}/part_{'_'.join(kinds) or 'all'}.json"; json.dump(info, open(f, "w"))

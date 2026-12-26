"""Heads of the students, taken from Microsoft Rocketbox (MIT licence, https://github.com/microsoft/Microsoft-Rocketbox): real skin, real hair.

    python photo_heads.py AVATARS OUT [kind ...]       # AVATARS: the folder Assets/Avatars, OUT: arrays and pictures for photo_heads.mjs

Every avatar is moved so that its eyes meet the eyes of our skeleton, and its bones are named after ours. Skin is brought to the tones of the campus,
eyes and hair to brown and black."""
import glob
import json
import os
import sys

import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates

# person -> avatar, height of the skin's tone (luminance, linear)
CAST = dict(
    m1=("Male_Adult_10", 0.165), m2=("Male_Adult_07", 0.150), m3=("Business_Male_02", 0.200), m4=("Male_Adult_20", 0.160), m5=("Male_Adult_09", 0.185), m6=("Business_Male_06", 0.165), m7=("Business_Male_02", 0.150),
    m8=("Male_Adult_09", 0.145), m9=("Male_Adult_10", 0.140), m10=("Male_Adult_07", 0.175), m11=("Business_Male_05", 0.150), m12=("Male_Adult_07", 0.160),
    f1=("Female_Adult_03", 0.200), f2=("Female_Adult_11", 0.170), f3=("Female_Adult_08", 0.200), f4=("Medical_Female_01", 0.215), f5=("Business_Female_01", 0.150), f6=("Female_Adult_07", 0.185), f7=("Female_Adult_05", 0.200),
    f8=("Female_Adult_11", 0.150), f9=("Female_Adult_03", 0.165), f10=("Medical_Female_01", 0.165), f11=("Business_Female_04", 0.165), f12=("Female_Adult_08", 0.160))
lin = lambda a: np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
srgb = lambda a: np.where(a <= 0.0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, None) ** (1 / 2.4) - 0.055)
W = np.array([0.2126, 0.7152, 0.0722])


def ours(bone):
    b = bone.replace("Bip01 ", "")
    if b in ("MJaw", "MBottomLip", "MTongue", "LMouthBottom", "RMouthBottom"): return "jaw"
    if b == "Neck": return "neck"
    if b.startswith(("Spine", "L ", "R ", "Pelvis")): return "chest"
    return "head"


def avatar(root, name):
    bpy.ops.wm.read_factory_settings(use_empty=True); d = glob.glob(f"{root}/*/{name}")[0]; bpy.ops.import_scene.fbx(filepath=f"{d}/Export/{name}.fbx")
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); arm.animation_data_clear()
    for b in arm.pose.bones: b.matrix_basis.identity()
    bpy.context.view_layer.update(); up = lambda p: (p.x, p.z, -p.y); eyes = [up(arm.matrix_world @ arm.data.bones[f"Bip01 {s}Eye"].head_local) for s in "LR"]; joints = {k: up(arm.matrix_world @ arm.data.bones["Bip01 " + k].head_local) for k in ("Neck", "Head")}
    parts = {}
    for o in (o for o in bpy.data.objects if o.type == "MESH"):
        me = o.data; me.calc_loop_triangles(); M = np.array(o.matrix_world); n = len(me.vertices); v = np.empty(n * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        lv = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", lv); no = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get("vector", no); R = M[:3, :3] / np.linalg.norm(M[:3, 0]); no = no.reshape(-1, 3) @ R.T
        uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); names = [ours(g.name) for g in o.vertex_groups]; order = ["head", "jaw", "neck", "chest"]; w = np.zeros((n, 4))
        for x in me.vertices:
            for g in x.groups: w[x.index, order.index(names[g.group])] += g.weight
        w /= np.maximum(w.sum(1, keepdims=True), 1e-6); tri = np.array([t.loops[:] for t in me.loop_triangles]); mat = np.array([t.material_index for t in me.loop_triangles])
        for i, s in enumerate(o.material_slots):
            k = "head" if "head" in s.material.name.lower() else "hair" if "opac" in s.material.name.lower() else "body"; t = tri[mat == i]
            if len(t): parts.setdefault(k, []).append((v[lv][:, [0, 2, 1]] * (1, 1, -1), no[:, [0, 2, 1]] * (1, 1, -1), uv, w[lv], t))
    return d, eyes, joints, parts


def weld(v, n, uv, w, t):
    """One vertex for corners that agree."""
    use = np.unique(t); key = np.round(np.hstack([v[use] * 2e4, n[use] * 200, uv[use] * 8192])).astype(np.int64); _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True); at = np.zeros(len(v), int); at[use] = back.ravel()
    return v[use][first], n[use][first], uv[use][first], w[use][first], at[t]


def scalp(uv, v, t, eyes, size=1024, top=None):
    """Where the picture covers the head above the forehead and behind the ears."""
    e = np.mean(eyes, 0); m = Image.new("L", (size, size), 0); d = ImageDraw.Draw(m); on = (v[:, 1] > e[1] + 0.050) | ((v[:, 2] < e[2] - 0.085) & (v[:, 1] > e[1] - 0.075))
    if top is not None: on = v[:, 1] > e[1] + top
    for q in t[on[t].all(1)]: d.polygon([(float(x) % 1.0001 * size, (1 - float(y)) % 1.0001 * size) for x, y in uv[q]], fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(5)), np.float64) / 255


def skin(path, uv, v, t, eyes, tone):
    """The head's picture with skin of the wanted tone, brown eyes and dark hair."""
    a = lin(np.asarray(Image.open(path).convert("RGB").resize((1024, 1024), Image.LANCZOS), np.float64) / 255); L = a @ W; h = len(a)
    # middle of the face: cheeks and forehead tell the tone of the skin
    e = np.mean(eyes, 0); face = (np.abs(v[:, 0] - e[0]) < 0.06) & (np.abs(v[:, 1] - (e[1] - 0.04)) < 0.05) & (v[:, 2] > e[2] - 0.03); at = (uv[face] * (1, -1) + (0, 1)) % 1; px = a[(at[:, 1] * (h - 1)).astype(int), (at[:, 0] * (h - 1)).astype(int)]; px = px[px @ W > np.percentile(px @ W, 30)]; mean = px.mean(0)
    hue = np.array([1.56, 0.895, 0.52]); hue = hue / (hue @ W); want = tone * hue; close = np.exp(-((a / np.maximum(L[..., None], 1e-4) - mean / (mean @ W)) ** 2).sum(-1) / 0.55) * np.clip((L - 0.03) / 0.05, 0, 1)          # how much a pixel is skin
    out = a * (1 + close[..., None] * (want / mean - 1)); lo = out @ W; out = out * (1 - 0.40 * close[..., None]) + 0.40 * close[..., None] * lo[..., None] * hue
    dark = np.clip((0.17 - L) / 0.07, 0, 1) * np.clip((2.35 - a[..., 0] / np.maximum(L, 1e-3)) / 0.3, 0, 1); out = out * (1 - dark[..., None] * 0.72)          # brown hair becomes black
    blue = (a[..., 2] > a[..., 0] * 1.02) & (L < 0.35); g = (L * 0.55)[..., None] * np.array([1.9, 0.95, 0.45]); out = np.where(blue[..., None], g, out)            # grey, blue and green irises
    # the eye lies in one corner of the picture: a wider, dark brown iris and a duller white
    cy, cx = 0.9307 * h, 0.2647 * h          # the same in every avatar
    Y, X = np.mgrid[:h, :h]; r = np.hypot(Y - cy, X - cx) / h; k = 1.0 + 0.38 * np.clip((0.050 - r) / 0.018, 0, 1); big = np.stack([map_coordinates(a[..., c], [cy + (Y - cy) / k, cx + (X - cx) / k], order=1, mode="nearest") for c in range(3)], -1); near = np.clip((0.055 - r) / 0.006, 0, 1)[..., None]
    lb = big @ W; ring = np.clip((0.0285 - r) / 0.003, 0, 1)[..., None]; eye = big * 0.80 * (1 - ring) + ((np.clip(lb * 0.11, 0.004, 0.045) * (1 - 0.88 * np.clip((0.0125 - r) / 0.0025, 0, 1)) * (1 - 0.55 * np.clip((r - 0.0235) / 0.004, 0, 1)))[..., None] * np.array([1.75, 0.92, 0.42])) * ring; shine = np.clip((lb - 0.62) / 0.2, 0, 1)[..., None] * ring; out = out * (1 - near) + (eye * (1 - shine) + 0.8 * shine) * near
    hair = scalp(uv, v, t, eyes) * np.clip((0.30 - L) / 0.14, 0, 1) * np.clip((2.0 - a[..., 0] / np.maximum(L, 1e-3)) / 0.35, 0, 1); hair = np.maximum(hair, scalp(uv, v, t, eyes, top=0.105)); black = np.minimum(L * 0.32, 0.045)[..., None] * np.array([1.10, 0.98, 0.90]); out = out * (1 - hair[..., None]) + black * hair[..., None]
    return np.clip(srgb(np.clip(out, 0, 1)) * 255, 0, 255).astype(np.uint8), (want, mean)


def main(root, out, kinds):
    os.makedirs(out, exist_ok=True); info = {}
    for k in kinds or CAST:
        name, tone = CAST[k]; d, eyes, joints, parts = avatar(root, name); info[k] = dict(avatar=name, eyes=[list(e) for e in eyes], joints=joints, parts={}, tone=tone); T = lambda kind: (glob.glob(f"{d}/Textures/*_{kind}.tga") + [None])[0]
        for p in ("head", "hair"):
            if p not in parts: continue
            G = parts[p]; off = np.cumsum([0] + [len(g[0]) for g in G]); v, n, uv, w = (np.vstack([g[i] for g in G]) for i in range(4)); t = np.vstack([g[4] + o for g, o in zip(G, off)]); v, n, uv, w, t = weld(v, n, uv, w, t)
            if p == "head": pic, tones = skin(T("head_color"), uv, v, t, eyes, tone); Image.fromarray(pic).save(f"{out}/{k}_head.webp", quality=86, method=6); info[k]["skin"] = [float(x) for x in tones[0]]
            for kind, q in (("head_normal", "nor"),):
                if p == "head" and T(kind): Image.open(T(kind)).convert("RGB").resize((512, 512), Image.LANCZOS).save(f"{out}/{k}_nor.webp", quality=84, method=6); info[k]["nor"] = True
            if p == "hair":
                a = np.asarray(Image.open(T("opacity_color")).convert("RGBA").resize((512, 512), Image.LANCZOS), np.float64) / 255; c = lin(a[..., :3]); l = (c @ W)[..., None]; c = l * np.array([1.12, 0.98, 0.88]) * min(1.0, 0.010 / max(1e-4, float((l[..., 0] * a[..., 3]).sum() / max(1e-6, a[..., 3].sum())))); Image.fromarray((np.dstack([srgb(np.clip(c, 0, 1)), a[..., 3]]) * 255).astype(np.uint8)).save(f"{out}/{k}_hair.webp", quality=84, method=6, exact=True)
            uv = uv.copy(); uv[:, 1] = 1 - uv[:, 1]
            for s, x in (("v", v), ("n", n), ("uv", uv), ("w", w)): x.astype(np.float32).tofile(f"{out}/{k}_{p}_{s}.f32")
            t.astype(np.uint32).tofile(f"{out}/{k}_{p}_t.u32"); info[k]["parts"][p] = [len(v), len(t)]
        print(k, name, info[k]["parts"], "eyes", np.round(eyes[0], 3), "neck", np.round(joints["Neck"], 3), "head", np.round(joints["Head"], 3), flush=True)
    old = json.load(open(out + "/heads.json")) if os.path.exists(out + "/heads.json") else {}; json.dump({**old, **info}, open(out + "/heads.json", "w"))


if __name__ == "__main__": main(sys.argv[1], sys.argv[2], sys.argv[3:])

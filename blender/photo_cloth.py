"""Folds, seams and shading of photographed clothes (Microsoft Rocketbox, MIT licence) laid over the uniforms of the crowd, and one skin for face, arms and hands.

    [HANDS=folder of photo_hands.py] python photo_cloth.py AVATARS DUMPS HEADS OUT [file ...]     # DUMPS: folders written by gt/pdump.mjs, HEADS: heads.json of photo_heads.py

Every texel of a person's picture is looked up at the same place of the body of an avatar: along the same bone, at the same side."""
import json
import os
import sys

import bpy  # noqa: F401  (first: it brings the modules that photo_heads needs)
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import cKDTree

import photo_heads as H

DONOR = dict(m=("Business_Male_06", "Business_Male_06"), f=("Medical_Female_01", "Female_Adult_02"))
SEG = (("upperArm", "foreArm"), ("foreArm", "hand"), ("hand", "index1"), ("thigh", "shin"), ("shin", "foot"), ("foot", "toe"))
BIP = dict(upperArm="UpperArm", foreArm="Forearm", hand="Hand", index1="Finger2", thigh="Thigh", shin="Calf", foot="Foot", toe="Toe0")


def frame(a, b, fwd=(0, 0, 1)):
    y = b - a; l = np.linalg.norm(y); y = y / l; z = np.asarray(fwd, float) - y * np.dot(fwd, y); z /= np.linalg.norm(z); return np.stack([np.cross(y, z), y, z]), l


def donor(root, name, rng=np.random.default_rng(5)):
    d, eyes, _, parts = H.avatar(root, name); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); up = lambda p: np.array((p.x, p.z, -p.y)); J = {b.name[6:]: up(arm.matrix_world @ b.head_local) for b in arm.data.bones}
    import glob
    a = np.asarray(Image.open(glob.glob(f"{d}/Textures/*_body_color.tga")[0]).convert("RGB"), np.float64) / 255; L = H.lin(a) @ H.W + 0.004; h = len(a); lg = np.log(L)
    soft = gaussian_filter(lg, 46); keep = np.exp(-((lg - soft) / 0.55) ** 2); base = gaussian_filter(lg * keep, 40) / np.maximum(gaussian_filter(keep, 40), 1e-3); D = np.exp(np.clip(gaussian_filter(lg, 0.8) - base, -0.75, 0.22))
    # height of the folds, integrated from the normal map; in metres
    q = np.asarray(Image.open(glob.glob(f"{d}/Textures/*_body_normal.tga")[0]).convert("RGB").resize((h, h)), np.float64) / 127.5 - 1; z = np.maximum(q[..., 2], 0.25); sx, sy = -q[..., 0] / z, q[..., 1] / z; kx, ky = np.meshgrid(np.fft.fftfreq(h), np.fft.fftfreq(h)); k2 = (kx ** 2 + ky ** 2) * 2j * np.pi; k2[0, 0] = 1
    hi = np.real(np.fft.ifft2((kx * np.fft.fft2(sx) + ky * np.fft.fft2(sy)) / k2)); hi -= gaussian_filter(hi, 55)
    v, n, uv, _, t = (parts["body"][0][i] for i in range(5)); p = v[t]; u3 = uv[t]; aw = np.abs((u3[:, 1, 0] - u3[:, 0, 0]) * (u3[:, 2, 1] - u3[:, 0, 1]) - (u3[:, 2, 0] - u3[:, 0, 0]) * (u3[:, 1, 1] - u3[:, 0, 1])).sum(); hi *= np.sqrt(np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1).sum() / aw) / h; print(name, "folds mm", np.percentile(np.abs(hi), (50, 90, 99)).round(5) * 1000); area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1); k = rng.choice(len(t), 420000, p=area / area.sum()); r = np.sort(rng.random((len(k), 2)), 1); b = np.stack([r[:, 0], r[:, 1] - r[:, 0], 1 - r[:, 1]], 1)[..., None]
    P = (p[k] * b).sum(1); N = (n[t][k] * b).sum(1); q = (uv[t][k] * b).sum(1); x = np.clip((q[:, 0] % 1) * h, 0, h - 1).astype(int); y = np.clip((1 - q[:, 1] % 1) * h, 0, h - 1).astype(int); return dict(J=J, P=P, N=N, D=D[y, x], H=hi[y, x])


def place(P, N, J, names, sides):
    """Coordinates that both bodies share: part number, how far along the bone, and the offset from it in metres."""
    out = np.zeros((len(P), 7)); best = np.full(len(P), 1e9); hip, neck = J[names["hip"]], J[names["neck"]]; y = (P[:, 1] - hip[1]) / (neck[1] - hip[1])
    T = np.stack([P[:, 0], y * 0.55, P[:, 2] - (hip[2] + (neck[2] - hip[2]) * np.clip(y, 0, 1))], 1); out[:, 1:4] = T; out[:, 4:] = N; far = np.where(y > -0.05, np.maximum(0, np.abs(P[:, 0]) - 0.165) * 6, 0.30 - y); best = far + 0.0
    for s in (1, -1):
        for i, (a, b) in enumerate(SEG):
            A, B = J[sides(a, s)], J[sides(b, s)]; F, l = frame(A, B, (0, 1, 0) if a == "foot" else (0, 0, 1)); q = (P - A) @ F.T; u = q[:, 1] / l; e = np.hypot(q[:, 0], q[:, 2]) + np.maximum(0, np.abs(u - 0.5) - 0.5) * l * 2 + (0.06 if a == "upperArm" else 0); ok = (e < best) & (P[:, 0] * s > -0.02)
            best[ok] = e[ok]; out[ok, 0] = (i + 1) * s * 3; out[ok, 1:4] = np.stack([q[:, 0] * s, u * 0.27, q[:, 2]], 1)[ok]; out[ok, 4:] = (N @ F.T)[ok] * (s, 1, 1)
    out[:, 4:] *= 0.03; return out


def raster(uv, tri, vals, size):
    """Values at the corners of a mesh, drawn into its picture."""
    out = np.zeros((size, size, vals.shape[1])); hit = np.zeros((size, size), bool); q = uv * size - 0.5
    for t in tri:
        a, b, c = q[t]; x0, y0 = np.maximum(np.floor(np.min((a, b, c), 0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(np.max((a, b, c), 0)).astype(int) + 1, size); det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9 or x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); u = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / det; w = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / det; m = (u > -0.02) & (w > -0.02) & (u + w < 1.02); s = np.stack([1 - u - w, u, w], -1)[m]; out[Y[m], X[m]] = s @ vals[t]; hit[Y[m], X[m]] = True
    return out, hit


def stitch(p, n, J, sex, shirt, tee, legs):
    """Seams, hems and buttons that a tailor would put there: height in metres and shade for every point of the cloth."""
    h = np.zeros(len(p)); dark = np.zeros(len(p)); X, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; arm, neck, hip = J["upperArm_L"], J["neck"], J["hips"]; low = y[shirt].min() if shirt.any() else 0
    def line(d, on, deep=0.0005, wide=0.0016):          # a groove with a raised edge beside it
        g = np.exp(-(d / wide) ** 2) * on; e = np.exp(-((d - 0.006) / 0.004) ** 2) * on; h[:] += e * deep * 0.6 - g * deep; dark[:] = np.maximum(dark, g * 0.30)
    def thread(d, on): g = np.exp(-(d / 0.0011) ** 2) * on; h[:] -= g * 0.00025; dark[:] = np.maximum(dark, g * 0.13)
    hole = X - (arm[0] - 0.004 - 0.10 * (arm[1] - y)); line(hole, shirt & (y > arm[1] - 0.11) & (y < arm[1] + 0.05) & (X < 0.20)); torso = shirt & (hole < 0)
    line(y - (neck[1] - 0.105 - 0.25 * X * X), torso & (n[:, 2] < -0.2) & ~tee)                                  # yoke across the back
    a, l = arm, np.linalg.norm(J["foreArm_L"] - arm); q = np.stack([X, y, z], 1); u = (q - a) @ (J["foreArm_L"] - a) / l; sleeve = shirt & (hole > 0.01)
    if sleeve.any(): end = np.percentile(u[sleeve], 99.5); thread(u - end + (0.022 if sex == "m" or tee.mean() > 0.3 else 9), sleeve)
    line(z - arm[2] + 0.012, torso & (np.abs(n[:, 0]) > 0.6) & (y < arm[1] - 0.10), 0.0004)                       # side seam
    if sex == "m" or tee[shirt].mean() > 0.3: thread(y - low - 0.020, torso)
    if sex == "m" and not tee[shirt].mean() > 0.3:
        front = torso & (n[:, 2] > 0.35) & (y < neck[1] - 0.10); thread(X - 0.017, front); line(p[:, 0] + 0.019, front, 0.0005)
        for i in range(7):
            r = np.hypot(p[:, 0], y - (neck[1] - 0.135 - 0.082 * i)); b = front & (r < 0.0062); h[b] += 0.0011 * np.clip((0.0062 - r[b]) / 0.0015, 0, 1); dark[front] = np.maximum(dark[front], 0.34 * np.exp(-((r[front] - 0.0066) / 0.0011) ** 2)); dark[front] = np.maximum(dark[front], 0.3 * (np.hypot(np.abs(p[front, 0]) - 0.0013, y[front] - (neck[1] - 0.135 - 0.082 * i)) < 0.0007))
    if sex == "m" and legs.any():
        line(z - J["thigh_L"][2] - (J["shin_L"][2] - J["thigh_L"][2]) * np.clip((J["thigh_L"][1] - y) / (J["thigh_L"][1] - J["shin_L"][1]), 0, 1.6) * 0.6, legs & (n[:, 0] * np.sign(p[:, 0]) > 0.6), 0.0004)
        mid = J["thigh_L"][0] + (J["foot_L"][0] - J["thigh_L"][0]) * np.clip((J["thigh_L"][1] - y) / (J["thigh_L"][1] - J["foot_L"][1]), 0, 1); d = X - mid; h += 0.0016 * np.exp(-np.abs(d) / 0.005) * (legs & (np.abs(n[:, 2]) > 0.5))       # pressed crease
    return h, dark


def person(o, part, bones, D, want, out, name):
    f = lambda s, z, tp=np.float32: np.fromfile(f"{o}/{part['id']}_{s}", tp).reshape(-1, z).astype(np.float64 if tp == np.float32 else int); P, N, uv, tri = f("POSITION.f32", 3), f("NORMAL.f32", 3), f("TEXCOORD_0.f32", 2), f("I.u32", 3, np.uint32)
    im = np.asarray(Image.open(f"{o}/t{part['tex']}.webp").convert("RGBA").resize((1024, 1024), Image.LANCZOS), np.float64) / 255; S = 1024; J = {b["n"]: np.linalg.inv(np.array(b["ib"]).reshape(4, 4).T)[:3, 3] for b in bones}
    V, hit = raster(uv, tri, np.hstack([P, N]), S); head = np.zeros((S, S), bool); head[: int(0.4375 * S), : int(0.4375 * S)] = True; hit &= ~head; ys, xs = np.nonzero(hit); p, n = V[ys, xs, :3], V[ys, xs, 3:]; mine = dict(hip="hips", neck="neck"); side = lambda b, s: b + ("_L" if s > 0 else "_R"); c = place(p, n, J, mine, side)
    d = np.ones(len(p)); hm = np.zeros(len(p)); low = p[:, 1] < J["hips"][1] + 0.02
    for use, k in ((~low, 0), (low, 1)):
        G = D[k]; his = dict(hip="Pelvis", neck="Neck"); hs = lambda b, s: ("L " if s > 0 else "R ") + BIP[b]
        if k and D[0] is not D[1]: continue            # skirts keep their own pleats
        if "tree" not in G: G["tree"] = cKDTree(place(G["P"], G["N"], G["J"], his, hs))
        up = (p[:, 1] - J["hips"][1]) / (J["neck"][1] - J["hips"][1]); wide = np.clip((up - 0.27) / 0.08, 0, 1) if name[0] == "m" and k == 0 else np.ones(len(p))      # the donor wears a belt, our shirts hang over it
        dist, i = G["tree"].query(c[use], k=6); w = 1 / (dist + 0.004) ** 2; w /= w.sum(1, keepdims=True); q = np.exp((np.log(G["D"][i]) * w).sum(1)); f_ = np.clip(1.6 - dist[:, 0] / 0.035, 0, 1); d[use] = 1 + (q - 1) * f_ * wide[use]; hm[use] = (G["H"][i] * w).sum(1) * f_ * wide[use]
    F = np.ones((S, S)); F[ys, xs] = d; Z = np.zeros((S, S)); Z[ys, xs] = hm; near = distance_transform_edt(~hit, return_distances=False, return_indices=True); F = F[near[0], near[1]]; F[head] = 1; Z = Z[near[0], near[1]]; Z[head] = 0; cav = Z - gaussian_filter(Z, 14); F = F * np.exp(np.clip(cav / 0.0040, -0.40, 0.08))
    a = H.lin(im[..., :3]); L = a @ H.W; card = np.zeros((S, S), bool); card[: int(0.4375 * S), int(0.72 * S):] = True; band = np.zeros((S, S), bool); band[int(0.28 * S): int(0.36 * S), int(0.4375 * S): int(0.73 * S)] = True
    flesh = np.zeros((S, S), bool); flesh[: int(0.281 * S), int(0.4375 * S): int(0.72 * S)] = True; cloth = ~(card | band | flesh | head)
    skirt = p[:, 1] < J["hips"][1] - 0.02; on = cloth[ys, xs]; pale = (L[ys, xs] > 0.40) | (im[ys, xs, 3] > 0.5); torso = on & (p[:, 1] > J["hips"][1] - 0.12) & (pale | ~skirt); legs = on & ~torso & (p[:, 1] > J["foot_L"][1] + 0.05); sh, sd = stitch(p, n, J, name[0], torso & pale, im[ys, xs, 3] > 0.5, legs & (np.abs(p[:, 0]) < 0.3)); SH, SD = np.zeros((S, S)), np.zeros((S, S)); SH[ys, xs] = sh; SD[ys, xs] = sd; SH, SD = SH[near[0], near[1]], SD[near[0], near[1]]
    white = np.clip((L - 0.45) / 0.3, 0, 1)[..., None]; tee = im[..., 3] > 0.5; e = np.where(tee, 0.40, np.where(white[..., 0] > 0.5, 0.42, 0.75)); a = np.where(card[..., None], a * (1 - 0.20 * white), a); b = a * (1 - 0.20 * white) * (np.clip(F, 0.3, 1.2) ** e)[..., None] * (1 - SD[..., None]); a = np.where(cloth[..., None], b, a)
    m = a[flesh].mean(0); g = np.asarray(want) / m; a = np.where(flesh[..., None], np.clip((L / max(1e-3, L[flesh].mean())), 0.6, 1.35)[..., None] ** 1.0 * np.asarray(want) * (np.clip(F, 0.55, 1.15) ** 0.6)[..., None], a); hands = [np.linalg.norm(p - J[f"hand_{q}"], axis=1) for q in "LR"]; fade = np.ones((S, S)); fade[ys, xs] = np.clip((np.minimum(*hands) - 0.02) / 0.07, 0, 1); fade = np.where(flesh, fade[near[0], near[1]], 1)[..., None]; a = np.where(flesh[..., None], np.asarray(want) + (a - np.asarray(want)) * fade, a)      # towards the wrist it meets the tone of the hand
    HD = os.environ.get("HANDS"); hand = HD and np.load(f"{HD}/hand_{name[0]}.npy"); al = im[..., 3] + 0
    if HD: a[60:444, :448] = np.clip(hand * np.asarray(want), 0, 1); al[60:444, :448] = 0
    Image.fromarray((np.dstack([H.srgb(np.clip(a, 0, 1)), al]) * 255).round().astype(np.uint8)).save(f"{out}/{name}_body.webp", quality=88, alpha_quality=90, method=5, exact=True)
    # relief from the same folds, twice as deep as measured: the page has no other shading at this scale
    tp, tu = P[tri], uv[tri]; cl = ~((tu[..., 0].mean(1) < 0.73) & (tu[..., 1].mean(1) < 0.4375)); m_px = np.sqrt(np.linalg.norm(np.cross(tp[:, 1] - tp[:, 0], tp[:, 2] - tp[:, 0]), axis=1)[cl].sum() / np.abs((tu[:, 1, 0] - tu[:, 0, 0]) * (tu[:, 2, 1] - tu[:, 0, 1]) - (tu[:, 2, 0] - tu[:, 0, 0]) * (tu[:, 1, 1] - tu[:, 0, 1]))[cl].sum()) / S
    h = gaussian_filter(Z, 0.9) * np.where(cloth, np.where(tee, 0.65, 1.05), np.where(flesh, 0.5, 0)) / m_px + gaussian_filter(SH, 0.55) * cloth / m_px * 1.0; gy, gx = np.gradient(h); nn = np.dstack([-gx, gy, np.ones_like(h)]); nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    if HD: nn[60:444, :448] = np.load(f"{HD}/hand_{name[0]}_nor.npy")
    Image.fromarray(((nn * 0.5 + 0.5) * 255).round().astype(np.uint8)).save(f"{out}/{name}_bnor.webp", quality=86, method=5)
    print(name, "texels", hit.sum(), "detail", d.min().round(2), np.percentile(d, 10).round(2), d.max().round(2), flush=True)


if __name__ == "__main__":
    root, dumps, heads, out = sys.argv[1:5]; info = json.load(open(heads + "/heads.json")); os.makedirs(out, exist_ok=True); cache = {}
    for file in sys.argv[5:]:
        o = f"{dumps}/{file}"; j = json.load(open(o + "/parts.json")); sex = file.split("_")[1]
        for a in DONOR[sex]:
            if a not in cache: cache[a] = donor(root, a)
        for part in j["parts"]:
            if part["node"].startswith("Crowd_") and part["mat"].startswith("BODY"): k = part["node"][6:]; os.environ.get("ONLY", k).find(k) < 0 or person(o, part, j["bones"], [cache[a] for a in DONOR[sex]], info[k]["skin"], out, k)

"""Hands with real fingers from photographed people (Microsoft Rocketbox, MIT licence), fitted to the arms of our students.

    CLOTH=... python photo_hands.py AVATARS DUMPS HEADS OUT [file ...]     # DUMPS: folders written by gt/pdump.mjs from the finished files, HEADS: folder with heads.json

Writes for every person two hands on our skeleton for photo_hands.mjs, and one picture of a hand for women and one for men.
Then photo_cloth.py puts the pictures into those of the clothes (HANDS=OUT), and photo_hands.mjs puts everything into the files."""
import glob
import json
import os
import re
import sys

import bpy
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import photo_cloth as C
import photo_heads as H

# sex -> avatar, and the part of its picture with the left hand: left, top, right, bottom
DONOR = dict(f=("Medical_Female_01", (0.812, 0.0, 1.0, 0.262)), m=("Male_Adult_10", (0.752, 0.828, 1.0, 1.0)))
SIZE = (448, 384)                       # the hand in the picture of a body stands where the old face was, below its first 60 lines
FINGERS = ("thumb", "index", "middle", "ring", "pinky")
unit = lambda a: a / np.linalg.norm(a, axis=-1, keepdims=True)


def turn(a, b):
    """The smallest rotation from one direction to another."""
    a, b = unit(a), unit(b); v = np.cross(a, b); c = a @ b; k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + k + k @ k / (1 + c)


def donor(root, sex):
    name, box = DONOR[sex]; d, *_ = H.avatar(root, name); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); o = next(o for o in bpy.data.objects if o.type == "MESH"); me = o.data; me.calc_loop_triangles(); up = lambda p: np.array((p.x, p.z, -p.y))
    J = {b.name[6:]: up(arm.matrix_world @ b.head_local) for b in arm.data.bones}; M = np.array(o.matrix_world); n = len(me.vertices); v = np.empty(n * 3); me.vertices.foreach_get("co", v); v = (v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])[:, [0, 2, 1]] * (1, 1, -1)
    lv = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", lv); no = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get("vector", no); no = (no.reshape(-1, 3) @ (M[:3, :3] / np.linalg.norm(M[:3, 0])).T)[:, [0, 2, 1]] * (1, 1, -1); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2) * (1, -1) + (0, 1)
    order = ["Hand"] + [f"Finger{i}{s}" for i in range(5) for s in ("", "1", "2")]; at = {g.index: order.index(g.name[8:]) for g in o.vertex_groups if g.name.startswith("Bip01 L ") and g.name[8:] in order}; w = np.zeros((n, 17))
    for x in me.vertices:
        for g in x.groups: w[x.index, at.get(g.group, 16)] += g.weight
    w /= w.sum(1, keepdims=True); body = [i for i, s in enumerate(o.material_slots) if s.material.name.endswith("body")]; near = np.linalg.norm(v - J["L Hand"], axis=1) < 0.3
    T = np.array([t.loops[:] for t in me.loop_triangles if t.material_index in body]); T = T[near[lv[T]].all(1) & (w[lv[T], :16].sum(2) > 0.02).any(1)]; c = uv[T]; T = T[((c > (box[0], box[1])) & (c < (box[2], box[3]))).all((1, 2))]
    P, N, U, Wt, t = H.weld(v[lv], no, uv, w[lv], T)
    a = np.asarray(Image.open(glob.glob(f"{d}/Textures/*_body_color.tga")[0]).convert("RGB")); h, wd = a.shape[:2]; q = [int(box[0] * wd), int(box[1] * h), int(box[2] * wd), int(box[3] * h)]; q = [q[0], q[1], q[2], q[3]]
    nm = Image.open(glob.glob(f"{d}/Textures/*_body_normal.tga")[0]).convert("RGB").resize((wd, h)); U = (U - box[:2]) / (box[2] - box[0], box[3] - box[1])
    im, nm = Image.fromarray(a).crop(q), nm.crop(q); flip = im.height > im.width
    nm = np.asarray(nm, float) / 127.5 - 1
    if flip: im = im.transpose(Image.ROTATE_270); nm = np.rot90(nm, -1).copy(); nm[..., :2] = np.stack([nm[..., 1], -nm[..., 0]], -1); U = np.stack([1 - U[:, 1], U[:, 0]], 1)
    im = np.asarray(im.resize(SIZE, Image.LANCZOS), float) / 255; nm = np.stack([np.asarray(Image.fromarray(nm[..., i].astype(np.float32)).resize(SIZE, Image.LANCZOS)) for i in range(3)], -1); nm = unit(nm)
    print(name, "corners", len(P), "triangles", len(t), "size", (P.max(0) - P.min(0)).round(3)); return dict(J=J, P=P, N=N, U=U, W=Wt, t=t, im=im, nm=nm)


def picture(D, out, sex):
    """Skin of one hand without its own tone: a ratio around 1, and its relief. Towards the wrist both fade out, where the arm goes on."""
    a = H.lin(D["im"]); S = np.zeros(SIZE[::-1], bool); px = np.clip((D["U"] * SIZE).astype(int), 0, np.array(SIZE) - 1); S[px[:, 1], px[:, 0]] = True; m = np.array([np.median(a[S][:, i]) for i in range(3)]); r = a / m
    L = r @ H.W; soft = gaussian_filter(L, 40); r = r / np.maximum(soft, 0.35)[..., None] ** 0.55; L = r @ H.W; r = L[..., None] + (r - L[..., None]) * 0.8        # large shadows out, some of the redness of the knuckles stays
    w0 = D["J"]["L Hand"]; axis = unit((D["J"]["L Finger1"] + D["J"]["L Finger4"]) / 2 - w0); t = (D["P"] - w0) @ axis; T, hit = C.raster(D["U"] * (1, SIZE[1] / SIZE[0]), D["t"], t[:, None], SIZE[0]); T, hit = T[:SIZE[1], :, 0], hit[:SIZE[1]]; i = distance_transform_edt(~hit, return_distances=False, return_indices=True); T = T[i[0], i[1]]; m = H_smooth(t.min() + 0.004, t.min() + 0.045, T)[..., None]
    r = 1 + (r - 1) * m; np.save(f"{out}/hand_{sex}.npy", np.clip(r, 0.3, 1.7)); n = D["nm"] * np.concatenate([m, m, np.ones_like(m)], -1); np.save(f"{out}/hand_{sex}_nor.npy", unit(n))


def fit(D, J, skin, side, size):
    """The donor's left hand on our left or right arm. J: our joints. skin: points, normals, bones, weights and shades of our arm."""
    s = 1 if side == "L" else -1; flip = np.array((s, 1, 1)); j = lambda n: J.get(f"{n}_{side}", np.zeros(3)) * flip; G = lambda n: D["J"]["L " + n]
    full = f"middle1_{side}" in J; k = {f: ([j(f"{f}1"), j(f"{f}2"), j(f"{f}3")] if full else [j(f"{f}1"), j(f"{f}2")]) for f in (FINGERS if full else ("thumb", "index", "others"))}
    if not full: k["middle"] = k["ring"] = k["pinky"] = k["others"]
    W0, w0 = j("hand"), G("Hand"); mid = (k["index"][0] + k["pinky"][0]) / 2 if full else k["index"][0] * 0.4 + k["others"][0] * 0.6; dmid = (G("Finger1") + G("Finger4")) / 2 if full else G("Finger1") * 0.4 + G("Finger3") * 0.6
    side_o = (k["index"][0] - (k["pinky"][0] if full else k["others"][0])); side_d = G("Finger1") - (G("Finger4") if full else G("Finger3"))
    def basis(y, x): y = unit(y); x = unit(x - y * (x @ y)); return np.stack([x, y, np.cross(x, y)])
    R = basis(mid - W0, side_o).T @ basis(dmid - w0, side_d); sc = np.linalg.norm(mid - W0) / np.linalg.norm(dmid - w0); sc = min(sc, size)
    base = lambda p: W0 + (p - w0) @ R.T * sc
    names, X = ["hand"], [base(D["P"])]
    for i, f in enumerate(FINGERS):
        Rf, at, name = R, base(G(f"Finger{i}")), f if full or i < 2 else "others"; q = k[f]
        for n in range(3):
            b = f"Finger{i}" + ("" if n == 0 else str(n)); g = G(b)
            if n < 2:
                d = G(f"Finger{i}{n + 1}") - g
                if n + 1 < len(q): want = q[n + 1] - q[n]; want = unit(want) + 0.9 * unit(mid - W0) if i == 0 else want; Rf = turn(Rf @ d, unit(unit(Rf @ d) * (1 - BEND) + unit(want) * BEND)) @ Rf
            X.append(at + (D["P"] - g) @ Rf.T * sc); names.append(f"{name}{min(n + 1, 3 if full else 2)}")
            if n < 2: at = at + Rf @ d * sc
    W = D["W"][:, :16] + 0; W[:, 0] += D["W"][:, 16]; P = np.einsum("pb,bpc->pc", W, np.array(X))
    # the wrist takes the size of our arm, its bones and its shade
    axis = unit(W0 - j("foreArmTwist")); t = (P - W0) @ axis; top = t.min(); _, one = np.unique(np.round(D["P"] * 2e4).astype(int), axis=0, return_inverse=True); one = one.ravel(); E = np.sort(one[D["t"]][:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1); E, n_ = np.unique(E, axis=0, return_counts=True); rim = np.isin(one, E[n_ == 1]) & (t < top + 0.03); P[rim] += axis * (top - 0.009 - t[rim])[:, None]; t = (P - W0) @ axis; top = t.min(); aP = skin["P"] * flip; aN = skin["N"] * flip; tree = cKDTree(aP); near = 1 - H_smooth(top + 0.012, top + 0.045, t)
    dist, ix = tree.query(P, k=8); w = 1 / (dist + 0.002) ** 2; w /= w.sum(1, keepdims=True); Q, NQ = (aP[ix] * w[..., None]).sum(1), unit((aN[ix] * w[..., None]).sum(1)); Q = P - NQ * ((P - Q) * NQ).sum(1, keepdims=True) + NQ * 0.0006
    P = P + (Q - P) * near[:, None]
    used = D["t"]; e = np.cross(P[used[:, 1]] - P[used[:, 0]], P[used[:, 2]] - P[used[:, 0]]); _, same = np.unique(np.round(D["P"] * 2e4).astype(int), axis=0, return_inverse=True); same = same.ravel(); N = np.zeros((same.max() + 1, 3))
    for i in range(3): np.add.at(N, same[used[:, i]], e)
    N = unit(N[same] + 1e-12); N = unit(N + (NQ - N) * near[:, None])
    order = sorted(set(names) | set(skin["names"])); B = np.zeros((len(P), len(order)))
    for i, n in enumerate(names): B[:, order.index(n)] += W[:, i]
    A = np.zeros_like(B)
    for i, n in enumerate(skin["names"]): A[:, order.index(n)] += (skin["W"][ix][..., i] * w).sum(1)
    B = B + (A - B) * near[:, None]; top4 = np.argsort(-B, 1)[:, :4]; Wt = np.take_along_axis(B, top4, 1); Wt[Wt < 0.01] = 0; Wt /= Wt.sum(1, keepdims=True); shade = 1 + ((skin["C"][ix] * w[..., None]).sum(1) - 1) * near[:, None]
    tri = used if s > 0 else used[:, ::-1]; cut = top + 0.005; print(f"   {side} scale {sc:.3f} wrist from {top:.3f} to {t.max():.3f} moved {np.abs(Q - P)[near > 0.9].max() if (near > .9).any() else 0:.4f}")
    # our own hand ends where this one begins
    return dict(P=P * flip, N=N * flip, U=D["U"], C=shade, W=Wt, tri=tri, joints=[order[i] + f"_{side}" if order[i] + f"_{side}" in J else order[i] for i in range(len(order))], Q=top4, origin=(W0 * flip).tolist(), axis=(axis * flip).tolist(), cut=float(cut))


def shells(P, I):
    """Which connected piece each triangle belongs to."""
    w = np.unique(np.round(P * 1e4).astype(int), axis=0, return_inverse=True)[1].ravel(); t = w[I]; n = w.max() + 1
    return connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)), False)[1][t[:, 0]]


def load(o, part):
    f = lambda s, z, tp=np.float32: np.fromfile(f"{o}/{part['id']}_{s}", tp).reshape(-1, z); C = np.fromfile(f"{o}/{part['id']}_COLOR_0.f32", np.float32); P = f("POSITION.f32", 3).astype(float)
    return P, f("NORMAL.f32", 3).astype(float), f("TEXCOORD_0.f32", 2), C.reshape(len(P), -1)[:, :3], f("JOINTS_0.f32", 4).astype(int), f("WEIGHTS_0.f32", 4), f("I.u32", 3, np.uint32).astype(int)


def collar(dumps, sex, P, U, Cl, I, J):
    """The collar of the player's shirt has no holes, unlike those of the crowd, which lost what long hair used to hide. Gives it, with its dark edge, and the triangles that it replaces."""
    o = f"{dumps}/student_{sex}"; j = json.load(open(o + "/parts.json")); part = next(p for p in j["parts"] if p["mat"] == "TRIM"); p, n, _, c, q, w, i = load(o, part); k = shells(p, i); own = {b["n"]: np.array(b["w"]) for b in j["bones"]}; s = J["neck"][1] / own["neck"][1]
    p = (p - (0, own["neck"][1], own["neck"][2])) * s + (0, J["neck"][1], J["neck"][2]); size = lambda t: (p[t].reshape(-1, 3).min(0), p[t].reshape(-1, 3).max(0)); high = lambda x: (lambda a, b: b[1] > J["neck"][1] - 0.02 and a[1] > J["neck"][1] - 0.17 and b[0] - a[0] > 0.18)(*size(i[k == x])); main = max((x for x in np.unique(k) if high(x)), key=lambda x: size(i[k == x])[1][1]); parts = [x for x in np.unique(k) if high(x)]
    t = i[np.isin(k, parts)]; edge = ~np.isin(np.arange(len(p)), i[k == main]); box = size(t); tree = cKDTree(p[t].mean(1)); mine = shells(P, I); found = []
    for x in np.unique(mine):
        at = I[mine == x]; u = U[at].reshape(-1, 2)
        if (u[:, 1].max() < 0.37 and u[:, 0].min() > 0.43 and u[:, 0].max() < 0.73) or len(at) < 12 or np.abs(P[at][..., 0]).max() < 0.03: continue        # skin, lanyard, tie
        d = tree.query(P[at].mean(1))[0]
        if np.percentile(d, 85) < 0.03: found.append(x)
    if sum((mine == x).sum() for x in found) < 78: return None
    low, high_ = (g(P[I[np.isin(mine, found)]].reshape(-1, 3), axis=0) for g in (np.min, np.max)); a, b = size(t); p = low + (p - a) * (high_ - low) / (b - a); box = low, high_                 # as long and as wide as the old one
    names = [b["n"] for b in j["bones"]]; use, tri = np.unique(t, return_inverse=True); p, n, c, q, w, edge = p[use], n[use], c[use], q[use], w[use], edge[use]; have = sorted(set(q[w > 0])); V = np.stack([0.745 + (p[:, 0] - box[0][0]) * 0.75, 0.03 + (p[:, 1] - box[0][1]) * 0.45], 1); V[edge] = (0.76, 0.06); dark = np.array([Cl[I[mine == x]].reshape(-1, 3).mean(0) for x in found]); c = c + 0; c[edge] = dark[dark.sum(1).argmin()]
    pack = P[(P[:, 1] > J["spine"][1]) & (np.abs(P[:, 0]) < 0.2)][:, 2].min() < J["spine"][2] - 0.24; lie = H_smooth(0.045, 0.062, np.abs(p[:, 0]))[:, None] * pack      # straps of a bag press it down
    return dict(P=p + n * (0.0014 - 0.010 * lie * (sex == "m")), N=n, U=V, C=c, W=w, Q=np.array([[have.index(a) if a in have else 0 for a in r] for r in q]), tri=tri.reshape(-1, 3)[~((lie[:, 0] > 0.4)[tri.reshape(-1, 3)].any(1) & (sex == "f"))], knot=[int(i) for x in np.unique(mine) if (lambda q: np.abs(q[:, 0]).max() < 0.025 and q[:, 1].min() > J["neck"][1] - 0.13 and q[:, 2].min() > 0.09)(P[I[mine == x]].reshape(-1, 3)) for i in np.unique(I[mine == x])], joints=[names[a] for a in have]), np.nonzero(np.isin(mine, found))[0]


# How thick an arm is along its bones (0 shoulder, 1 elbow, 2 wrist): across, to front and back, and where its middle lies in front of the bone; in metres for a man
ARM = np.array([(0.10, .041, .049, .004), (0.45, .038, .045, .006), (0.75, .0345, .0405, .006), (0.92, .034, .038, .003), (1.0, .0345, .0385, .001), (1.12, .0365, .0385, .004), (1.28, .0365, .0365, .005), (1.5, .031, .0325, .004), (1.7, .026, .0275, .002), (1.88, .0215, .0240, .001), (2.12, .0190, .0225, 0)])
# which bones carry it there: upperArm, elbowBend, foreArm, foreArmTwist, hand
CARRY = np.array([(0.0, 1, 0, 0, 0, 0), (0.6, .97, .03, 0, 0, 0), (0.75, .9, .1, 0, 0, 0), (0.85, .6, .38, .02, 0, 0), (0.95, .17, .70, .13, 0, 0), (1.05, .03, .30, .67, 0, 0), (1.17, 0, .02, .98, 0, 0), (1.35, 0, 0, .9, .1, 0), (1.5, 0, 0, .77, .23, 0), (1.65, 0, 0, .65, .35, 0), (1.8, 0, 0, .5, .5, 0), (1.9, 0, 0, .32, .52, .16), (2.0, 0, 0, .15, .40, .45), (2.12, 0, 0, .03, .20, .77)])


def arms(sex, P, U, Q, W, I, J, bones, around=14, shirt=None):
    """Smooth arms from inside the sleeve down to the wrist, and the triangles of the old ones, which had holes. `shirt`: the points, bones, weights and triangles of clothes that are a part of their own."""
    limb = np.array([bool(re.match(r"(upperArm|armBend|elbowBend|foreArm|foreArmTwist|hand|thumb|index|middle|ring|pinky|others)", x)) for x in bones]); mine = (limb[Q] * W).sum(1) > 0.5
    flesh = np.ones(len(P), bool) if shirt else (U[:, 0] > 0.4375) & (U[:, 0] < 0.722) & (U[:, 1] < 0.2815); drop = np.nonzero((mine & flesh)[I].all(1))[0]
    if shirt: here = P[np.unique(I[drop])]; u_ = U[np.unique(I[drop])]; spot = u_[np.argmin(np.abs(here[:, 1] - (J["foreArm_L"][1] * 0.4 + J["hand_L"][1] * 0.6)) + np.abs(here[:, 2] - here[:, 2].mean()) * 0.2)]; P, Q, W, I = shirt; mine = (limb[Q] * W).sum(1) > 0.5; ct = I[mine[I].any(1) & (P[I][:, :, 1].min(1) > J["foreArm_L"][1] - 0.08)]
    else: ct = I[(mine & ~flesh)[I].any(1) & (U[I][:, :, 1] > 0.4375).all(1)]
    cloth = np.unique(ct); bary = np.array([(i, j, 5 - i - j) for i in range(6) for j in range(6 - i)]) / 5; sheet = np.einsum("bk,tkc->btc", bary, P[ct]).reshape(-1, 3); slim = dict(f=0.80, m=1)[sex]; out = {k: [] for k in "PNUCWQ"}; tris = []; base = 0
    for side in "LR":
        s = 1 if side == "L" else -1; A, B, C_ = J[f"upperArm_{side}"], J[f"foreArm_{side}"], J[f"hand_{side}"]; d1, d2 = unit(B - A), unit(C_ - B); own = cloth[P[cloth][:, 0] * s > 0.1]; full = np.zeros((len(own), len(bones))); np.add.at(full, (np.arange(len(own))[:, None], Q[own]), W[own]); own = P[own]; ends = (own - A) @ d1 / np.linalg.norm(B - A); hem = np.percentile(ends, 99); print("   sleeve ends at", hem.round(2)); ids = np.array([bones.index(f"{b}_{side}") for b in ("upperArm", "elbowBend", "foreArm", "foreArmTwist", "hand")]); t = np.unique(np.r_[np.linspace(hem - (0.09 if hem < 0.75 and sex == "f" else 0.15), hem, 3), np.linspace(hem, 0.86, 3)[1:] if hem < 0.8 else [], (0.86, 0.94, 1.0, 1.06, 1.14), np.linspace(1.26, 2.1, 8)].round(3))
        rings = []; carry = []
        for x in t:
            c = A + (B - A) * x if x < 1 else B + (C_ - B) * (x - 1); d = unit(d1 + (d2 - d1) * H_smooth(0.8, 1.2, x)); z = unit(np.array((0, 0, 1.0)) - d * d[2]); a = unit(np.cross(d, z)) * s; rx, rz, off = (np.interp(x, ARM[:, 0], ARM[:, i]) * slim for i in (1, 2, 3)); w = np.arange(around) / around * 2 * np.pi
            r = np.stack([np.cos(w), np.sin(w)], 1); r = r * (rx, rz); r[:, 1] += off; r[:, 1] -= 0.005 * slim * np.exp(-((x - 1.0) / 0.07) ** 2) * np.exp(-((w - 1.5 * np.pi) / 0.6) ** 2)
            if x < hem + 0.06:                    # inside the sleeve it keeps away from the cloth
                q = sheet[sheet[:, 0] * s > 0.1]; q = q[np.abs((q - A) @ d1 / np.linalg.norm(B - A) - x) < 0.06] - c; q2 = np.stack([q @ a, q @ z], 1); wide = np.hypot(*q2.T); to = np.arctan2(q2[:, 1], q2[:, 0])
                for k in range(around):
                    m = np.abs((to - w[k] + np.pi) % (2 * np.pi) - np.pi) < 0.35
                    if m.any(): lim = np.percentile(wide[m], 4) * (0.70 if hem < 0.75 and sex == "f" and x < hem + 0.01 else 0.90) - 0.003; l = np.hypot(*r[k]); r[k] *= min(1, max(lim, 0.012) / l)
            rings.append(c + r[:, :1] * a + r[:, 1:] * z); share = np.zeros((around, len(bones))); share[:, ids] = [np.interp(x, CARRY[:, 0], CARRY[:, i]) for i in range(1, 6)]
            if x < hem + 0.02 and hem > 0.75:     # and moves along with it
                far, i = cKDTree(own).query(rings[-1], k=6); g = 1 / (far + 0.004); share += ((full[i] * g[..., None]).sum(1) / g.sum(1, keepdims=True) - share) * (1 - H_smooth(hem - 0.12, hem + 0.04, x))
            carry.append(share)
        X = np.array(rings); n, m = X.shape[:2]; along = np.gradient(X, axis=0); round_ = np.roll(X, -1, 1) - np.roll(X, 1, 1); N = unit(np.cross(round_, along)); mid = X.mean(1, keepdims=True); N *= np.sign(((X - mid) * N).sum(2, keepdims=True).mean())
        share = np.vstack(carry); four = np.argsort(-share, 1)[:, :4]; val = np.take_along_axis(share, four, 1); val /= val.sum(1, keepdims=True)
        w = np.arange(m) / m * 2 * np.pi; shade = 1 - 0.13 * np.exp(-((t[:, None] - 1.0) / 0.06) ** 2) * np.exp(-((w - 1.5 * np.pi) / 0.7) ** 2) - 0.07 * np.exp(-((t[:, None] - 1.0) / 0.025) ** 2) * np.exp(-((w - 0.5 * np.pi) / 0.8) ** 2) - 0.10 * (1 - H_smooth(hem - 0.22, hem - 0.02, t))[:, None]
        p = X.reshape(-1, 3); out["P"].append(p); out["N"].append(N.reshape(-1, 3)); out["U"].append(np.stack([0.197 + p[:, 2] * 0.10, 0.081 + (p[:, 1] - J["upperArm_L"][1] + 0.2) * 0.03], 1)); out["C"].append(np.repeat(shade.reshape(-1, 1), 3, 1)); out["W"].append(val); out["Q"].append(four)
        for i in range(n - 1):
            for k in range(m): a_, b_ = base + i * m + k, base + i * m + (k + 1) % m; tris += [(a_, b_, a_ + m), (b_, b_ + m, a_ + m)] if s < 0 else [(a_, a_ + m, b_), (b_, a_ + m, b_ + m)]
        base += n * m
    out = {k: np.vstack(v) for k, v in out.items()}; out["U"] = np.repeat(spot[None], len(out["P"]), 0) if shirt else out["U"]; tri = np.array(tris); e = np.cross(out["P"][tri[:, 1]] - out["P"][tri[:, 0]], out["P"][tri[:, 2]] - out["P"][tri[:, 0]]); wrong = (e * out["N"][tri[:, 0]]).sum(1) < 0; tri[wrong] = tri[wrong][:, ::-1]
    return dict(out, tri=tri, joints=bones), drop


H_smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
SCALE, BEND = dict(f=0.94, m=0.97), 0.75

if __name__ == "__main__":
    root, dumps, heads, out = sys.argv[1:5]
    who_ = lambda part: part["node"][6:]
    def save(h, key):
        for n, tp in (("P", np.float32), ("N", np.float32), ("U", np.float32), ("C", np.float32), ("W", np.float32), ("Q", np.uint32), ("tri", np.uint32)): h.pop(n).astype(tp).tofile(f"{out}/{key}_{n}")
    os.makedirs(out, exist_ok=True); info = {}; D = {}
    for s in "fm": D[s] = donor(root, s); picture(D[s], out, s)
    for file in sys.argv[5:]:
        o = f"{dumps}/{file}"; j = json.load(open(o + "/parts.json")); sex = file.split("_")[1]; bones = [b["n"] for b in j["bones"]]; J = {b["n"]: np.linalg.inv(np.array(b["ib"]).reshape(4, 4).T)[:3, 3] for b in j["bones"]}
        for part in j["parts"]:
            if part["node"].startswith(("Far_", "Item_")) or not part["mat"].startswith(("BODY", "SKIN_BODY")): continue
            P, N, U, Cl, Q, W, I = load(o, part)
            shirt = None
            if file.startswith("student"): q = load(o, next(p for p in j["parts"] if p["mat"] == "CLOTH")); shirt = (q[0], q[4], q[5], q[6])
            who_ = lambda part: part["node"][6:] if shirt is None else {"f": "f1", "m": "m1"}[sex]
            new, drop = arms(sex, P, U, Q, W, I, J, bones, shirt=shirt); full = I; I = np.vstack([np.delete(I, drop, 0), new["tri"] + len(P)]); P, N, U, Cl, Q, W = (np.vstack([a, new[k].astype(a.dtype)]) for a, k in ((P, "P"), (N, "N"), (U, "U"), (Cl, "C"), (Q, "Q"), (W, "W"))); print(file, who_(part), "arms", len(drop), "->", len(new["tri"])); extra = len(new["P"]); save(new, f"{file}_{who_(part)}_arms"); info[f"{file}_{who_(part)}_arms"] = new | dict(drop=drop.tolist())
            skin = np.ones(len(P), bool) if part["mat"].startswith("SKIN") else ((U[:, 0] > 0.4375) & (U[:, 0] < 0.722) & (U[:, 1] < 0.2815)) | (np.arange(len(P)) >= len(P) - extra); who = part["node"][6:] if part["node"].startswith("Crowd_") else {"f": "f1", "m": "m1"}[sex]
            for side in "LR":
                at = J["hand_" + side]; T = I[skin[I].all(1) & (np.linalg.norm(P[I].mean(1) - at, axis=1) < 0.16)]; rng = np.random.default_rng(1); ar = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); k = rng.choice(len(T), 40000, p=ar / ar.sum()); r = np.sort(rng.random((40000, 2)), 1); b = np.stack([r[:, 0], r[:, 1] - r[:, 0], 1 - r[:, 1]], 1)[..., None]
                mix = lambda a: (a[T[k]] * b).sum(1); used = sorted(set(Q[T][W[T] > 0].ravel())); dense = np.zeros((len(P), len(used)))
                for i, u in enumerate(used): dense[:, i] = np.where(Q == u, W, 0).sum(1)
                short = [bones[u][:-2] if bones[u].endswith("_" + side) else bones[u] for u in used]; print(file, who, end=""); h = fit(D[sex], J, dict(P=mix(P), N=unit(mix(N)), C=mix(Cl), W=mix(dense), names=short), side, SCALE[sex]); key = f"{file}_{who}_{side}"
                save(h, key)
                info[key] = h
            if file.startswith("student"): continue
            got = collar(dumps, sex, P, U, Cl, full, J)
            if got: save(got[0], f"{file}_{who}_collar"); info[f"{file}_{who}_collar"] = got[0] | dict(drop=got[1].tolist()); print(file, who, "collar for", len(got[1]), "triangles")
    skin = json.load(open(heads + "/heads.json"))
    for k in ("f1", "m1"):          # the player's hands have a picture of their own
        r, n = np.load(f"{out}/hand_{k[0]}.npy"), np.load(f"{out}/hand_{k[0]}_nor.npy"); w = os.environ.get("CLOTH", out); os.makedirs(w, exist_ok=True); byte = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8))
        byte(H.srgb(np.clip(r * np.array(skin[k]["skin"]), 0, 1))).save(f"{w}/{k}_hand.webp", quality=88, method=6); byte(n * 0.5 + 0.5).save(f"{w}/{k}_hnor.webp", quality=84, method=6)
    L = lambda a: np.log(np.maximum(a, 0.002))
    for k, v in skin.items():       # where the picture of a head shows plain skin, for the lower end of the neck
        a = H.lin(np.asarray(Image.open(f"{heads}/{k}_head.webp").convert("RGB").resize((96, 96), Image.BOX), float) / 255); info["plain_" + k] = np.abs(L(a) - L(np.array(v["skin"]))).mean(2).round(2).ravel().tolist()
    json.dump(info, open(out + "/hands.json", "w"))

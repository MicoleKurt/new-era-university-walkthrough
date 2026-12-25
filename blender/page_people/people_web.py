"""People for the web page: few triangles, folds and pores in pictures, one skeleton for the four people of a file, looping clips.

The coarse garments are sewn from the same flat patterns as the fine ones, so both share the pattern as their texture space and the folds
of the draped cloth are baked point by point without casting rays. Called by people.py --web.
"""
import io
import json
import math
import os
import struct
import time
from functools import partial

import bpy
import numpy as np
import scipy.sparse as sp
import shapely
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.sparse.csgraph import connected_components

import people as P
import people_body as B
import people_cloth as K
import people_face as H
import people_look as L
import people_moves as M
import people_scene as S
import people_trim as X
from people_body import C, Poser, Run, Sn, V, Walk, n_, quat, rot, slerp, ss, standing, swing
from people_cloth import njit

OUT = os.path.join(os.path.dirname(P.HERE), "public", "models")
FPS = 15                                                  # keys a second; the page reads the clips at the same rate
HEIGHT = dict(f=1.62, m=1.73)                             # everybody in a file has this height, the node says by how much to scale
FILES = {"people_f_1": ("f2", "f3", "f4", "f5"), "people_f_2": ("f6", "f7", "f8", "f9"), "people_f_3": ("f10", "f11", "f12"), "people_m_1": ("m2", "m3", "m4", "m5"), "people_m_2": ("m6", "m7", "m8", "m9"), "people_m_3": ("m10", "m11", "m12")}
HAIR_TURN = (.25, .75, 1.0)                               # how far the three hair bones turn with the back instead of the head: what lies on the back moves with it
DOWN = V(0, 0, -1.0)


# ---- skeleton
def skeleton(few=True, skirt=False, hair=False):
    """name -> (MakeHuman bone that turns it, parent, MakeHuman bones whose skin it takes). few: fingers move as thumb, index finger and the others.
    Joints ending in Bend turn half as far as the joint they belong to; they keep elbows, knees, hips and armpits round, which plain linear skinning would crush."""
    b = {"root": (None, None, ()), "hips": ("root", "root", ("root", "pelvis", "spine05")), "spine": ("spine03", "hips", ("spine04", "spine03")), "chest": ("spine01", "spine", ("spine02", "spine01", "breast")), "neck": ("neck02", "chest", ("neck",)), "head": ("head", "neck", ("head", "jaw", "special", "oculi", "oris", "levator", "temporalis", "risorius", "tongue", "eye", "orbicularis04")), "jaw": (None, "head", ())}
    for s in "LR":
        q = lambda *n: tuple(f"{x}.{s}" for x in n); b |= {f"eyelid_{s}": ("head", "head", q("orbicularis03")), f"shoulder_{s}": (f"shoulder01.{s}", "chest", q("clavicle", "shoulder01")), f"armBend_{s}": (None, f"shoulder_{s}", ()), f"upperArm_{s}": (f"upperarm02.{s}", f"shoulder_{s}", q("upperarm01", "upperarm02")), f"elbowBend_{s}": (None, f"upperArm_{s}", ()), f"foreArm_{s}": (f"lowerarm01.{s}", f"upperArm_{s}", q("lowerarm01")), f"foreArmTwist_{s}": (f"lowerarm02.{s}", f"foreArm_{s}", q("lowerarm02")), f"hand_{s}": (f"wrist.{s}", f"foreArm_{s}", q("wrist", "metacarpal1", "metacarpal2", "metacarpal3", "metacarpal4"))}
        if few: b |= {f"thumb1_{s}": (f"finger1-1.{s}", f"hand_{s}", q("finger1-1")), f"thumb2_{s}": (f"finger1-2.{s}", f"thumb1_{s}", q("finger1-2", "finger1-3")), f"index1_{s}": (f"finger2-1.{s}", f"hand_{s}", q("finger2-1")), f"index2_{s}": (f"finger2-2.{s}", f"index1_{s}", q("finger2-2", "finger2-3")), f"others1_{s}": (f"finger4-1.{s}", f"hand_{s}", q("finger3-1", "finger4-1", "finger5-1")), f"others2_{s}": (f"finger4-2.{s}", f"others1_{s}", q(*(f"finger{i}-{j}" for i in (3, 4, 5) for j in (2, 3))))}
        else:
            for i, n in enumerate(("thumb", "index", "middle", "ring", "pinky")): b |= {f"{n}{j}_{s}": (f"finger{i + 1}-{j}.{s}", f"hand_{s}" if j == 1 else f"{n}{j - 1}_{s}", q(f"finger{i + 1}-{j}")) for j in (1, 2, 3)}
        b |= {f"hipBend_{s}": (None, "hips", ()), f"thigh_{s}": (f"upperleg02.{s}", "hips", q("upperleg01", "upperleg02")), f"kneeBend_{s}": (None, f"thigh_{s}", ()), f"shin_{s}": (f"lowerleg01.{s}", f"thigh_{s}", q("lowerleg01", "lowerleg02")), f"foot_{s}": (f"foot.{s}", f"shin_{s}", q("foot")), f"toe_{s}": (f"toe2-1.{s}", f"foot_{s}", q(*(f"toe{i}-{j}" for i in range(1, 6) for j in (1, 2, 3))))}
    if skirt: b |= {f"skirt{k}{c}": (None, "hips" if c == "a" else f"skirt{k}{'ab'['bc'.index(c)]}", ()) for k in range(8) for c in "abc"}
    if hair: b |= {f"hair{k}": (None, "head" if k == 1 else f"hair{k - 1}", ()) for k in (1, 2, 3)}
    return b


HALF = {f"{n}_{s}": (f"{a}_{s}" if a != "hips" else a, f"{c}_{s}") for s in "LR" for n, a, c in (("armBend", "shoulder", "upperArm"), ("elbowBend", "upperArm", "foreArm"), ("hipBend", "hips", "thigh"), ("kneeBend", "thigh", "shin"))}


@njit(fastmath=True, cache=True)
def _fill(uv, T, val, W, H, out, hit):
    """Rasterises triangles in texture space, interpolating corner values."""
    n = val.shape[2]
    for t in range(len(T)):
        x0, y0, x1, y1, x2, y2 = uv[t, 0, 0] * W, (1 - uv[t, 0, 1]) * H, uv[t, 1, 0] * W, (1 - uv[t, 1, 1]) * H, uv[t, 2, 0] * W, (1 - uv[t, 2, 1]) * H; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-12: continue
        for j in range(max(int(min(y0, y1, y2) - 1), 0), min(int(max(y0, y1, y2) + 2), H)):
            for i in range(max(int(min(x0, x1, x2) - 1), 0), min(int(max(x0, x1, x2) + 2), W)):
                px, py = i + .5, j + .5; a = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / d; b = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / d; c = 1 - a - b
                if a < -.02 or b < -.02 or c < -.02: continue
                hit[j, i] = 1
                for k in range(n): out[j, i, k] = a * val[t, 0, k] + b * val[t, 1, k] + c * val[t, 2, k]


def fill(uv, val, size):
    W, H = size; out = np.zeros((H, W, val.shape[2])); hit = np.zeros((H, W), np.uint8); _fill(np.asarray(uv, float), np.zeros((len(uv), 1), np.int64), np.asarray(val, float), W, H, out, hit); return out, hit > 0


def flood(a, hit):
    """Every empty pixel takes the colour of the nearest covered one, so that small versions of the picture, which the browser uses at a distance, do not darken the seams."""
    i = distance_transform_edt(~hit, return_distances=False, return_indices=True); return a[i[0], i[1]]


@njit(fastmath=True, cache=True)
def _noise(p, scale, seed, octaves, out):
    for n in range(len(p)):
        amp = 1.0; tot = 0.0; v = 0.0
        for o in range(octaves):
            k = scale * 2 ** o; x, y, z = p[n, 0] * k + 17.3 * (o + seed), p[n, 1] * k + 17.3 * (o + seed), p[n, 2] * k + 17.3 * (o + seed); i, j, l = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); f, g, h = x - i, y - j, z - l; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); h = h * h * (3 - 2 * h); s = 0.0
            for a in (0, 1):
                for b in (0, 1):
                    for c in (0, 1): q = (i + a) * 374761393 + (j + b) * 668265263 + (l + c) * 2147483647 + seed * 1274126177; q = (q ^ (q >> 13)) * 1274126177 & 0x7fffffff; q = (q ^ (q >> 16)) & 0xffff; s += (f if a else 1 - f) * (g if b else 1 - g) * (h if c else 1 - h) * q / 32767.5
            v += (s - 1) * amp; tot += amp; amp *= .5
        out[n] = v / tot


def noise(p, scale, seed=0, octaves=3):
    """Smooth value noise in space, -1..1."""
    q = np.asarray(p, float).reshape(-1, 3); out = np.empty(len(q)); _noise(q, float(scale), seed, octaves, out); return out.reshape(p.shape[:-1])


srgb = lambda c: np.where(np.clip(c, 0, 1) <= .0031308, np.clip(c, 0, 1) * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055)
unlin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def normals_from(h, px):
    """Tangent-space normal map of a height field; px is the size of a pixel in the units of h."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px); dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * px); n = np.dstack([-dx, -dy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True)


class Part:
    """Triangles with corner uv, colours per vertex, a material and weights on the page's bones."""
    def __init__(s, mat, v, T, uv=None, w=None, n=None, col=None): s.mat, s.v, s.T = mat, np.asarray(v, float), np.asarray(T, int); s.uv = np.zeros((*s.T.shape, 2)) if uv is None else np.asarray(uv, float); s.w = w; s.n = K.vnormals(s.v, s.T) if n is None else n; s.col = np.ones((len(s.v), 3)) if col is None else np.broadcast_to(col, (len(s.v), 3))


def faced(q):
    """Turns every triangle so that its front is where its normals point, and the normals of solid pieces outwards. Browsers cull or relight what looks away."""
    if q.mat in ("EYES", "LEATHER", "TRIM", "CARD"):
        _, k = connected_components(sp.coo_matrix((np.ones(2 * len(q.T)), (np.r_[q.T[:, 0], q.T[:, 1]], np.r_[q.T[:, 1], q.T[:, 2]])), (len(q.v),) * 2), directed=False); c = np.stack([np.bincount(k, q.v[:, i]) for i in range(3)], 1) / np.bincount(k)[:, None]; inn = np.bincount(k, (q.n * (q.v - c[k])).sum(1))[k] < 0; q.n = np.where(inn[:, None], -q.n, q.n)
    f = np.cross(q.v[q.T[:, 1]] - q.v[q.T[:, 0]], q.v[q.T[:, 2]] - q.v[q.T[:, 0]]); r = (f * q.n[q.T].sum(1)).sum(1) < 0; q.T, q.uv = np.where(r[:, None], q.T[:, ::-1], q.T), np.where(r[:, None, None], q.uv[:, ::-1], q.uv); return q


def tris(q): q = np.asarray(q); return (q, np.arange(3)[None].repeat(len(q), 0)) if q.shape[1] == 3 else (np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]], np.r_[np.tile([0, 1, 2], (len(q), 1)), np.tile([0, 2, 3], (len(q), 1))])
def quad_uv(uq): return np.r_[uq[:, [0, 1, 2]], uq[:, [0, 2, 3]]]


class Web:
    def __init__(s, kind, height=None, dense=.32, few=True, skirt=False, hair=False, log=print):
        c = s.c = dict(P.CAST[kind]); s.kind, s.dense, s.log, s.own_height = kind, dense, log, c["height"]
        if height: P.CAST[kind]["height"] = height
        s.F = c["sex"] == "f"; s.bones = skeleton(few, skirt, hair); s.ix = {n: i for i, n in enumerate(s.bones)}; D = s.D = P.dress(kind, log=log, hang=c["outfit"] == "uniform" and s.F, coarse=1.0 if dense >= .6 else 1.75); p = s.p = D.p; r = p.rig; P.CAST[kind]["height"] = s.own_height; own = {}          # own: MakeHuman bone -> page bone
        for n, (_, _, pre) in s.bones.items():
            for b in r.order:
                if pre and b.startswith(pre) and not any(b.startswith(q) and len(q) > max(len(x) for x in pre if b.startswith(x)) for m, (_, _, o) in s.bones.items() if m != n for q in o): own[b] = n
        s.own = np.array([s.ix[own.get(b, "head")] for b in r.order]); s.half = {h: v for h, v in HALF.items() if h in s.bones}; s.tex = 512; D.to_pose(s.bind(), 60, 60); s.G = D.G; s.m = P.Moment(D, D.G, D.C.x.copy(), {}, 0.0); s.parts = []; s.images = {}; s.has_skirt = D.legs == "skirt"

    def bind(s):
        """Arms hanging a little out, legs straight: near every clip, so that skinning has little to do."""
        p = s.p; a = p.rig.bn["foot.L"][0]; Q = Poser(p.rig, (0, 0, p.shoe - .004)); Q.trunk()
        for sd, sg in (("L", 1), ("R", -1)): Q.leg(sd, (sg * abs(a[0]) * .62, a[1], a[2] + p.shoe), yaw=7); Q.shoulder(sd, up=-3, fwd=1); Q.arm(sd, (sg * .20, -.02, -1), (sg * .10, -.22, -1), pron=8, hand=(4, 2)); Q.fingers(sd, (16, 21, 25, 29), close=.95, thumb=(13, 17, 17))
        return Q

    # ---- weights
    def body_w(s, idx=None):
        r = s.p.rig; wi, ww = (r.wi, r.ww) if idx is None else (r.wi[idx], r.ww[idx]); W = np.zeros((len(wi), len(s.bones))); np.add.at(W, (np.repeat(np.arange(len(wi)), wi.shape[1]), s.own[wi].ravel()), ww.ravel()); return W

    def cloth_w(s, name):
        """Fine cloth takes the weights of the body under it while the arms are still away from the trunk."""
        D = s.D; x = D.state[0][D.C.parts[name]]; b = s.p.v; W = s.body_w(); use = np.unique(s.p.q[~(s.p.part["hand"] | s.p.part["head"])[s.p.q].any(1)]); d, i = K.cKDTree(b[use]).query(x, 6); k = 1 / (d + .01) ** 2; k /= k.sum(1, keepdims=True); w = (W[use][i] * k[:, :, None]).sum(1); ix = s.ix
        if D.g[name]["kind"] == "shirt":                    # the hem hangs from the hips; in front the thighs lift it when they come up, at the back they only brush it
            keep = (.62 if not s.has_skirt else .15) * ss(.03, -.05, x[:, 1] - np.median(x[:, 1])) + .20
            for sd in "LR": q = w[:, ix[f"thigh_{sd}"]] * (1 - keep); w[:, ix[f"thigh_{sd}"]] -= q; w[:, ix["hips"]] += q
            q = (w[:, ix["neck"]] + w[:, ix["head"]]) * .7; w[:, ix["neck"]] *= .3; w[:, ix["head"]] = 0; w[:, ix["chest"]] += q
        T = D.g[name]["T"]; e = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]; e = np.r_[e, e[:, ::-1]]; A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(x), len(x))); A.data[:] = 1; A = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
        for _ in range(8): w = .5 * w + .5 * (A @ w)
        return w / w.sum(1, keepdims=True)

    def rounded(s, w):
        """Gives the joints that turn half way their share: most where a bone hands over to the next."""
        w = np.pad(w, ((0, 0), (0, len(s.bones) - w.shape[1]))) if w.shape[1] < len(s.bones) else w.copy()
        lost = w.sum(1) < 1e-6; w[lost, s.ix["hips"]] = 1
        for h, (a, c) in s.half.items(): i, j, k = s.ix[a], s.ix[c], s.ix[h]; m = .92 * np.minimum(w[:, i], w[:, j]); w[:, i] -= m; w[:, j] -= m; w[:, k] += 2 * m
        return w / w.sum(1, keepdims=True)

    # ---- skin
    def skin(s):
        D, p, m = s.D, s.p, s.m; F = s.F; knee = p.rig.bn["lowerleg01.L"][0][2]; f = p.shown(D.g[D.top]["info"]["sleeve"] - .10, .150, knee - .042 if D.legs == "skirt" else D.leg_top and D.leg_top - .030); q, uq = p.q[f], p.quv[f]
        k = ~D.hide[q].all(1); q, uq = q[k], uq[k]
        uv = p.B.uv; hd = np.isin(f[k], H.region(p)); Z = P.zones(D); E = D.scalp.E; W = s.body_w(); src = np.asarray(Image.open(S.skin_picture(p.sex)).convert("RGB"), np.float32) / 255; N = src.shape[0]
        ref = np.median(unlin(src[900:1020, 1560:1640].reshape(-1, 3)), 0); gain = L.lin(s.c["tone"]) / ref; lips = L.lin(s.c.get("lips", "#9c5049")); mk = s.c.get("makeup", 0)
        e = np.r_[p.q[:, [0, 1]], p.q[:, [1, 2]], p.q[:, [2, 3]], p.q[:, [3, 0]]]; e = np.r_[e, e[:, ::-1]]; A_ = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(p.v),) * 2); A_ = sp.diags(1 / np.maximum(np.asarray(A_.sum(1)).ravel(), 1)) @ A_; nv = K.vnormals(p.v, tris(p.q)[0]); sm = p.v; hol = []
        for k in range(1, 31):                              # how hollow each place is, finely and broadly: corners of eyes, nose and mouth are darker and redder
            sm = A_ @ sm
            if k in (4, 30): hol.append(((sm - p.v) * nv).sum(1) / (.0014 if k == 4 else .0060))
        Z = np.c_[Z[:, :3], np.clip(hol[0], -1, 1), np.clip(hol[1], -1, 1)]
        for nm, sel, size in (("SKIN_BODY", ~hd, s.tex),):
            Q, U = q[sel], uv[uq[sel]]; T, _ = tris(Q); TU = quad_uv(U)
            lo, hi = TU.reshape(-1, 2).min(0) - .004, TU.reshape(-1, 2).max(0) + .004; side = (hi - lo).max(); TU = (TU - lo) / side
            val, hit = fill(TU, np.concatenate([np.repeat((p.v - E)[T].reshape(-1, 3), 1, 0).reshape(-1, 3, 3), Z[T]], 2), (size, size)); yy, xx = np.mgrid[0:size, 0:size]; u = lo[0] + (xx + .5) / size * side; v = lo[1] + (1 - (yy + .5) / size) * side; im = Image.fromarray((src * 255).astype(np.uint8)); x0, y0, w = lo[0] * N, (1 - lo[1] - side) * N, side * N; a = unlin(np.asarray(im.transform((size, size), Image.EXTENT, (x0, y0, x0 + w, y0 + w), Image.BICUBIC), float) / 255); pos, oil, lip, sc = val[..., :3], val[..., 3:4], val[..., 4:5], val[..., 5:6]
            n0, n1, n2 = noise(pos, 38, 4, 2)[..., None], noise(pos, 190, 1)[..., None], noise(pos, 900, 2, 2)[..., None]; c = a * gain * (1 + n0 * V(.030, .055, .060) + n1 * V(.050, .075, .085) + n2 * V(.045, .055, .060)); fine_, broad = val[..., 6:7], val[..., 7:8]
            c = c * (1 - np.clip(fine_, 0, 1) * V(.20, .30, .32) - np.clip(broad, 0, 1) * V(.10, .16, .17) + np.clip(-fine_, 0, 1) * .05)
            if nm == "SKIN": d = pos; g_ = np.exp(-((np.abs(d[..., 0]) - .036) / .017) ** 2 - ((d[..., 2] + .036) / .016) ** 2) * (d[..., 1] < .03) + .7 * np.exp(-(d[..., 0] / .010) ** 2 - ((d[..., 2] + .036) / .010) ** 2) * (d[..., 1] < -.01); c = c * (1 + g_[..., None] * (.5 + mk) * V(.030, -.065, -.055))          # a little blood in cheeks and nose
            k = lip * (.30 + .45 * mk); c = c * (1 - k) + lips * k; c = c * .90 + .10 * (c @ V(.25, .65, .10))[..., None]; c = c * (1 - .55 * sc) + c.mean(2, keepdims=True) * V(.95, .97, 1.0) * .55 * sc; stub = np.clip(sc * (1 + .5 * noise(pos, 1500, 5, 2)[..., None]), 0, 1); c = c * (1 - stub) + V(.013, .010, .009) * stub
            if nm == "SKIN": c = s.paint_brows(c, T, TU, size)
            c = flood(srgb(c), hit); s.images[nm] = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8))
            if nm == "SKIN": h = noise(pos, 520, 7, 3) * .00010 + np.abs(noise(pos, 1000, 8, 2)) * .00006 * (1 + oil[..., 0]) + sc[..., 0] * noise(pos, 1300, 9, 1) * .00012; s.images[nm + "_N"] = Image.fromarray(((normals_from(np.where(hit, h, 0), side * 1.35 / size) * .5 + .5) * 255).astype(np.uint8))
            us, inv = np.unique(T, return_inverse=True); x = m.v[us].copy()
            if s.dense < .6 and nm == "SKIN_BODY":
                for sd in "LR": a0, a1 = (p.rig.at(m.G, f"{n}.{sd}") for n in ("upperarm01", "lowerarm01")); u = (a1 - a0) / np.linalg.norm(a1 - a0); t = (x - a0) @ u; ax_ = a0 + t[:, None] * u; k = (np.linalg.norm(x - ax_, axis=1) < .09) & (t > 0); x = np.where(k[:, None], x + (ax_ - x) * (.24 * (1 - ss(D.g[D.top]["info"]["sleeve"] - .035, D.g[D.top]["info"]["sleeve"] + .005, t)))[:, None], x)
            s.parts.append(Part(nm, x, inv.reshape(-1, 3), TU, W[us]))

    # ---- clothes
    def coarse(s, name):
        """The same garment cut again with long stitches, laid on the fine one."""
        g = s.D.g[name]; h = (.017 if g["kind"] == "shirt" else .021) / math.sqrt(s.dense)
        if g["kind"] == "skirt": return s.apron(g)
        f = g["again"](h); T, w = np.zeros((len(f["x"]), 3), int), np.zeros((len(f["x"]), 3))
        for k, n in enumerate(f["names"]): j = np.where(f["panel"] == k)[0]; T[j], w[j] = L.on_pattern(g, n, f["uv"][j])
        return None, f["T"], f["rest"], f["tp"], (T, w)

    def apron(s, g):
        """Skirt of the page: the outline of the draped cloth as a smooth A-line with four inverted pleats that open below the hips. Nothing lies on anything else, so nothing can cut through it.
        Returns points, triangles, flat pattern, panel and how deep each corner lies."""
        i = g["info"]; x = s.m.cloth["skirt"].reshape(i["rows"], i["cols"], 3); fine = s.dense >= .6; nz = 24 if fine else 14; f = np.linspace(0, 1, nz); z0, z1 = x[0][:, 2].mean(), np.median(x[-1][:, 2]); zs = z0 + (z1 - z0) * f; rf = np.linspace(0, 1, i["rows"]); ctr = np.stack([np.interp(f, rf, np.poly1d(np.polyfit(rf, x[:, :, k].mean(1), 2))(rf)) for k in (0, 1)], 1); X_ = x.reshape(-1, 3)
        four = lambda t: np.stack([np.ones(len(t))] + [q(k * t) for k in (1, 2, 3) for q in (np.cos, np.sin)], 1); co = []; g_ = np.linspace(-np.pi, np.pi, 72, endpoint=False)
        nf = 56; ff = np.linspace(0, 1, nf); cf = np.stack([np.interp(ff, f, ctr[:, k]) for k in (0, 1)], 1)
        for z, c in zip(z0 + (z1 - z0) * ff, cf):            # outermost cloth in every direction, as a round and even curve
            q = X_[np.abs(X_[:, 2] - z) < .012]; q = q if len(q) > 200 else X_[np.argsort(np.abs(X_[:, 2] - z))[:600]]; t = np.arctan2(q[:, 0] - c[0], -(q[:, 1] - c[1])); r = np.hypot(q[:, 0] - c[0], q[:, 1] - c[1]); near = [np.abs((t - a + np.pi) % (2 * np.pi) - np.pi) < .16 for a in g_]; Rr = np.array([np.percentile(r[k], 80) if k.any() else np.nan for k in near]); k = ~np.isnan(Rr); co.append(np.linalg.lstsq(four(g_[k]), Rr[k], rcond=None)[0])
        W_ = np.exp(-.5 * ((ff[None] - f[:, None]) * abs(z1 - z0) / .022) ** 2); co = (W_ / W_.sum(1, keepdims=True)) @ np.array(co); n_in = 9 if fine else 5; pl = np.pi / 4 + np.arange(4) * np.pi / 2; X = []; dp = []          # smooth from ring to ring over two centimetres
        gt = s.D.g[s.D.top]; body = np.unique(gt["T"][~np.char.startswith(np.array(gt["names"])[gt["tp"]], "sleeve")]); bx = s.m.cloth[s.D.top][body]
        def under(th, r, j):
            """The waist of the skirt stays inside the blouse, which is worn over it."""
            t = np.arctan2(bx[:, 0] - ctr[j, 0], -(bx[:, 1] - ctr[j, 1])); rb = np.hypot(bx[:, 0] - ctr[j, 0], bx[:, 1] - ctr[j, 1]); out = r.copy()
            for i, a in enumerate(th):
                k = np.abs((t - a + np.pi) % (2 * np.pi) - np.pi) < .14; k2 = k & (np.abs(bx[:, 2] - zs[j]) < (.045 if zs[j] < bx[:, 2].min() + .01 else .022))
                if k2.any(): out[i] = min(r[i], rb[k2].min() - .013)
            return out
        for j in range(nz):
            op = float(ss(.16, 1, f[j])); wide, deep = .0015 + .021 * op, .0004 + .024 * op; row, d = [], []; r0 = float(four(pl[:1])[0] @ co[j])
            for a in pl: w = wide / r0; row += [a - w, a - w * .72, a + w * .72, a + w]; d += [0, 1, 1, 0]; e = np.linspace(a + w, a + np.pi / 2 - w, n_in + 2)[1:-1]; row += e.tolist(); d += [0] * n_in
            th = np.array(row); d = np.array(d, float); r = four(th) @ co[j] + .003 + .008 * f[j] ** 1.5 - d * deep; r = under(th, r, j) if zs[j] > bx[:, 2].min() - .045 else r; flat_ = r + d * deep; flat_ = flat_ if j == 0 else np.minimum(flat_, last + .50 * (zs[j - 1] - zs[j])); last = flat_; r = flat_ - d * deep; X.append(np.stack([ctr[j, 0] + r * np.sin(th), ctr[j, 1] - r * np.cos(th), np.full(len(th), zs[j])], 1)); dp.append(d * op)
        X, dp = np.array(X), np.array(dp); m = X.shape[1]; U = np.r_[0, np.cumsum(np.linalg.norm(np.roll(X[-1], -1, 0) - X[-1], axis=1))]; I = np.arange(nz * m).reshape(nz, m); a, b = np.meshgrid(np.arange(nz - 1), np.arange(m), indexing="ij"); a, b = a.ravel(), b.ravel(); c = (b + 1) % m; q = np.stack([I[a, b], I[a + 1, b], I[a + 1, c], I[a, c]], 1); ya, yb = -i["long"] * f[a], -i["long"] * f[a + 1]; uq = np.stack([np.stack([U[b], ya], 1), np.stack([U[b], yb], 1), np.stack([U[b + 1], yb], 1), np.stack([U[b + 1], ya], 1)], 1); dq = np.stack([dp[a, b], dp[a + 1, b], dp[a + 1, c], dp[a, c]], 1); T, _ = tris(q); s.skirt_curve = lambda t, j: ctr[j] + (four(np.array([t])) @ co[j])[0] * np.array([math.sin(t), -math.cos(t)]); s.skirt_z = zs, f
        return X.reshape(-1, 3), T, quad_uv(uq), np.zeros(len(T), int), quad_uv(dq[..., None])

    def clothes(s):
        """Packs all panels into one picture, bakes folds, seams, buttons and stripes, and adds the coarse garments."""
        D, m = s.D, s.m; fine = s.dense >= .6; W, H = (1024, 1024) if fine else (1024, 576); low = {n: s.coarse(n) for n in D.g}; rects = {}
        for n in D.g:
            for k in np.unique(low[n][3]): u = low[n][2][low[n][3] == k].reshape(-1, 2); lo, sz = u.min(0), np.ptp(u, axis=0); rects[(n, int(k))] = (lo, sz, sz[1] > sz[0])          # tall pieces lie down
        def pack(ppm):
            x = y = 3; shelf = 0; out = {}
            for key, (lo, sz, turn) in sorted(rects.items(), key=lambda r: -min(r[1][1])):
                w, h = (sz[::-1] if turn else sz) * ppm + 8
                if x + w > W - 3: x, y, shelf = 3, y + shelf, 0
                if y + h > H - 3 or x + w > W - 3: return None
                out[key] = (x + 4, y + 4); x += w; shelf = max(shelf, h)
            return out
        ppm = 1400.
        while not (place := pack(ppm)): ppm *= .985
        s.log(f"  cloth picture: {ppm:.0f} pixels a metre")
        def atlas(n, tp, u):
            o = np.empty_like(u)
            for k in np.unique(tp):
                lo, sz, turn = rects[(n, int(k))]; x, y = place[(n, int(k))]; q = tp == k; v = (u[q] - lo) * ppm; v = np.stack([v[..., 1], v[..., 0]], -1) if turn else np.stack([v[..., 0], sz[1] * ppm - v[..., 1]], -1); o[q, :, 0] = (v[..., 0] + x) / W; o[q, :, 1] = 1 - (v[..., 1] + y) / H
            return o
        nrm = np.zeros((H, W, 3)); nrm[..., 2] = 1; col = np.zeros((H, W, 3)); alpha = np.zeros((H, W)); mask = np.zeros((H, W), bool); Whole = {}; unit = lambda a: a / (np.linalg.norm(a, axis=2, keepdims=True) + 1e-9)
        for n, g in D.g.items():
            fx = m.cloth[n]; fn = m.normal(n); flat = g["kind"] == "skirt"
            if flat: X_, T, rest, tp, sunk = low[n]; w = np.zeros((len(X_), len(s.bones)))          # its bones are set in make()
            else: _, T, rest, tp, (Bt, Bw) = low[n]; X_ = (fx[Bt] * Bw[:, :, None]).sum(1); X_ = X_ + K.vnormals(X_, T) * .0008; W_ = s.cloth_w(n); w = (W_[Bt] * Bw[:, :, None]).sum(1)
            Nl = K.vnormals(X_, T); AU = atlas(n, tp, rest); s.parts.append(Part("CLOTH", X_, T, AU, w, Nl)); Whole[n] = [X_, T, w, s.parts[-1]]; size = (W, H)
            e1, e2 = X_[T[:, 1]] - X_[T[:, 0]], X_[T[:, 2]] - X_[T[:, 0]]; d1, d2 = AU[:, 1] - AU[:, 0], AU[:, 2] - AU[:, 0]; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]; tu, tv = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det, (e2 * d1[:, :1] - e1 * d2[:, :1]) / det; val = np.concatenate([Nl[T], np.repeat(unit(tu[:, None]), 3, 1), np.repeat(unit(tv[:, None]), 3, 1), rest, X_[T]], 2); a, hit = fill(AU, val, size)
            if flat: hi = a[..., :3]
            else: hv, hh = fill(atlas(n, g["tp"], g["rest"]), fn[g["T"]], size); hi = np.where(hh[..., None], hv, a[..., :3])
            N, hi = unit(a[..., :3]), unit(hi); t = a[..., 3:6]; t = unit(t - (t * N).sum(2, keepdims=True) * N); bt = a[..., 6:9]; bt = unit(bt - (bt * N).sum(2, keepdims=True) * N - (bt * t).sum(2, keepdims=True) * t); tn = np.stack([(hi * t).sum(2), (hi * bt).sum(2), np.maximum((hi * N).sum(2), .15)], 2)
            pid, _ = fill(AU, np.repeat(tp[:, None, None], 3, 1).astype(float), size); c, ht, al = s.finish(n, g, a[..., 9:11], np.round(pid[..., 0]).astype(int), hit, ppm); dn = normals_from(ht, 1 / ppm); tn = np.stack([tn[..., 0] / tn[..., 2] + dn[..., 0] / dn[..., 2], tn[..., 1] / tn[..., 2] + dn[..., 1] / dn[..., 2], np.ones(tn.shape[:2])], 2); tn = unit(tn); ao = 1 - .66 * np.clip(fill(AU, sunk, size)[0][..., 0], 0, 1) if flat else s.shade(n, a[..., 11:14], hi, hit); nrm[hit] = tn[hit]; col[hit] = (c * ao[..., None])[hit]; alpha[hit] = al[hit]; mask |= hit
        X_, T, w, part = Whole[D.top]; hem = np.percentile(X_[:, 2], 3); k = ss(hem + .16, hem, X_[:, 2])[:, None]; c_ = np.median(X_[X_[:, 2] < hem + .03], 0); d = (X_ - c_) * V(1, 1, 0); part.v = X_ + d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9) * .006 * k          # the hem stands off a little from what moves under it
        q = Whole[D.legs][3]; k = q.v[q.T][:, :, 2].min(1) < hem + .075; q.T, q.uv = q.T[k], q.uv[k]          # what the top always hides
        rgb = flood(np.dstack([srgb(col), alpha]), mask); s.images["CLOTH"] = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), "RGBA"); s.images["CLOTH_N"] = Image.fromarray(((flood(nrm, mask) * .5 + .5) * 255).clip(0, 255).astype(np.uint8)); s.low = {n: (q[0] if n != D.top else part.v, q[1], q[2]) for n, q in Whole.items()}

    def inside(s, gap=.009):
        """What is worn under the top stays under it, also where long stitches cut a corner."""
        D = s.D; X_, T, _ = s.low[D.top]; N = K.vnormals(X_, T); hem = np.percentile(X_[:, 2], 3)
        for q in s.parts:
            if q.mat != "CLOTH" or q.v is X_: continue
            for _ in range(3):
                t, b = K.nearest_on(q.v, X_, T, .06); a = (X_[T[t]] * b[:, :, None]).sum(1); n = (N[T[t]] * b[:, :, None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; k = (t >= 0) & (q.v[:, 2] > hem - .004); over = ((q.v - a) * n).sum(1) + gap; q.v[k] -= (n * np.clip(over, 0, .05)[:, None] * V(1, 1, 0))[k]

    def covered(s):
        """Skin that lies under cloth is left out, but for a hand's breadth inside every opening: it could only show where it should not."""
        D = s.D; keep_ = []
        for q in s.parts:
            if q.mat not in ("SKIN", "SKIN_BODY"): keep_.append(q); continue
            hide = np.zeros(len(q.v), bool)
            for n, g in D.g.items():
                if g["kind"] == "skirt": continue
                x = s.m.cloth[n]; T = g["T"]; t, b = K.nearest_on(q.v, x, T, .05); ok = t >= 0; rim = np.unique(np.concatenate([e for (p_, k), e in g["edges"].items() if "hem" in k or k == "open"])); d = K.cKDTree(x[rim]).query(q.v)[0]; a = (x[T[t]] * b[:, :, None]).sum(1); nn = (s.m.normal(n)[T[t]] * b[:, :, None]).sum(1); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; over = ((q.v - a) * nn).sum(1); near = ok & (np.linalg.norm(q.v - a, axis=1) < .030) & (d > .006); q.v = q.v - nn * (np.clip(over + .006, 0, .03) * near)[:, None]; hide |= ok & (d > (.040 if n == D.top else .030)) & (over < .012)
            k = ~hide[q.T].all(1); q.T, q.uv = q.T[k], q.uv[k]
            if len(q.T): us, inv = np.unique(q.T, return_inverse=True); q.v, q.n, q.col, q.w, q.T = q.v[us], q.n[us], q.col[us], q.w[us], inv.reshape(-1, 3); keep_.append(q)
        s.parts = keep_

    def finish(s, name, g, uv, pid, hit, ppm):
        """Colour, share of tint and fine relief that the pattern carries: hems, seams, stripes, front band, pocket, buttons, prints. Tinted cloth is nearly white in the picture."""
        c_ = s.c; o = c_["outfit"]; W = S.COLOURS; shape = hit.shape; lin = L.lin; tee = g["kind"] == "shirt" and (o in ("jersey", "vendor") or o == "shirt"); jeans = name == "trousers" and "jeans" in c_; shorts = name == "trousers" and o == "jersey"
        base = lin("#f0f1f2") if tee else lin(W["white"]) if g["kind"] == "shirt" else lin(c_["jeans"]) if jeans else lin("#f0f1f2") if shorts else lin(c_.get("trousers", W["trousers"])) if name == "trousers" else lin(c_.get("skirt", W["skirt"])); nv = lin(W["navy"]); col = np.ones((*shape, 3)) * base; h = np.zeros(shape); al = np.where(hit, 1.0 if tee or shorts else 0.0, 0.0); q3 = np.dstack([uv, pid * 3.1]); on = q3[hit]; col[hit] *= (1 + .030 * noise(on, 38, 1, 3))[:, None]
        if jeans: col[hit] *= (1 + .16 * noise(on * V(1, .25, 1), 90, 7, 3) + .10 * noise(on, 9, 8, 2))[:, None]
        h[hit] = noise(on * V(1, .42, 1), 14, 2, 3) * (.0012 if g["kind"] == "shirt" else .0010) + noise(on * V(1, .5, 1), 50, 3, 3) * .00028; step = ss; i = g["info"]
        for k, n in enumerate(g["names"]):
            m = hit & (pid == k)
            if not m.any(): continue
            x, y = uv[m].T; E = g["outline"][n]; pt = shapely.points(np.stack([x, y], 1)); dist = lambda L_: shapely.distance(shapely.MultiLineString([shapely.LineString(c) for c in L_]), pt) if L_ else np.full(len(x), 1.); neck = dist([c for e, c in E.items() if e == "neck_hem"]); hem = y + i["long"] if n == "skirt" else dist([c for e, c in E.items() if e == "hem"]); sewn = {q for a in g["seams"] for q in a}; seam = dist([c for e, c in E.items() if (n, e) in sewn and e != "cf"] + g.get("drawn", {}).get(n, [])); st = .021; line = np.exp(-((hem - st) / .0013) ** 2); gr = np.exp(-(seam / .0013) ** 2); pk = np.exp(-np.minimum(seam, np.abs(hem - st)) / .010); hh = h[m] - .0004 * line - .0007 * gr + noise(q3[m], 120, 6, 1) * .0007 * pk; c = col[m] * (1 - .24 * np.maximum(line * (.5 if g["kind"] == "shirt" else 1), gr))[:, None]; a = al[m]
            def band(p, q, d=None, to=nv): nonlocal c; d = hem if d is None else d; t = (step(p - .0008, p + .0008, d) * step(q + .0008, q - .0008, d))[:, None]; c = c * (1 - t) + to * t; return t[:, 0]
            if name == "blouse": (band(-.01, .022), band(.032, .054)) if n.startswith("sleeve") else band(.030, .040)
            if name == "shirt" and i["slit"] and n.startswith("front"):          # button band, buttons, pocket
                f = np.abs(x); top = -i["neck_d"]; end = -i["neck_d"] - i["slit"] - .055 if c_.get("polo") else -9; on_ = (y < top) * (y > end); hh = hh + .0010 * step(.0170, .0150, f) * on_; c = c * (1 - .22 * np.exp(-((f - .0160) / .0013) ** 2) * on_)[:, None]; first = top - i["slit"] + .006
                for b in range(3 if c_.get("polo") else 7): yb = first + .010 - b * (.045 if c_.get("polo") else .084); d = np.hypot(x, y - yb); c = c * (1 - .42 * np.exp(-((d - .0056) / .0010) ** 2) * (yb > end))[:, None]; hh = hh + .0014 * step(.0060, .0046, d)
                for sg in ((1,) if n == "front_L" else (-1,)) if o == "guard" or n == "front_L" else ():
                    if c_.get("polo"): break
                    x0, y0, w, hp = .038, -.188, .105, .122; u = x * sg - x0 - w / 2; ins = np.minimum(w / 2 - np.abs(u), hp / 2 - np.abs(y - y0 + hp / 2)); hh = hh + .0010 * step(-.0006, .0010, ins); c = c * (1 - .24 * np.exp(-(ins / .0013) ** 2))[:, None]
                    if o == "uniform": t = (step(.0034, .0022, np.abs(y - y0 + .0012)) * (np.abs(u) < w / 2))[:, None]; c = c * (1 - t) + nv * t
                    else: t = step(.0014, .0006, np.abs(y - y0 + .045)) * (np.abs(u) < w / 2); c = c * (1 - .25 * t)[:, None]
            if tee and not i["slit"]: hh = hh + .0011 * step(.0185, .0165, neck) * (1 + .25 * np.sin(x * 2200)); c = c * (1 - .16 * np.exp(-((neck - .0178) / .0012) ** 2) - .05 * (neck < .017))[:, None]          # ribbed neck
            if tee and c_.get("blouse"): t = .5 + .5 * np.cos(2 * np.pi * x / .013); c = c * (1 - .16 * t ** 6)[:, None]
            if tee and o == "jersey":                       # white shoulders that run into the colour of the team, dark side pieces, numbers
                # white with fine pin stripes, dark green at neck and arms, the name in two lines and a number, as the university's team wears it; white takes the tint for a second team
                sl = n.startswith("sleeve"); green, ink = lin("#12402c"), lin("#17241f"); pin = step(.0016, .0008, np.abs((x + .013) % .026 - .013)); c = c * (1 - .20 * pin)[:, None]; e = np.maximum(step(.0185, .0170, neck), step(.017, .0155, hem) if sl else 0 * x); c = c * (1 - e)[:, None] + green * e[:, None]; a = a * (1 - e)
                if not sl:
                    num = np.zeros(len(x)) if n == "back" else np.maximum(s.glyph("NEW ERA", x, y, (0, -.172), .036), s.glyph("UNIVERSITY", x, y, (0, -.215), .036))          # the number is a patch of its own, see numbered()
                    if getattr(s, "whole", False): num = np.maximum(num, s.glyph(str(c_["number"]), -x if n == "back" else x, y, (0, -.265 if n == "back" else -.300), .19 if n == "back" else .100))          # renders have it in the cloth
                    c = c * (1 - num)[:, None] + ink * num[:, None]; a = a * (1 - num)
            if tee and c_.get("print") and n.startswith("front"):
                u, v_ = x, y + .235; ink = np.zeros(len(x))
                if c_["print"] == "sun": r = np.hypot(u, v_); th = np.arctan2(v_, u); ink = np.maximum((r < .036), (r > .046) * (r < .078 - .010 * (np.floor(th / (np.pi / 8)) % 2)) * (np.abs((th / (np.pi / 8)) % 1 - .5) < .26)) * 1.0
                else: ink = ((np.abs(u) < .095) & (np.abs(v_) < .052) & ((v_ / .021 + .5) % 1 < .56) & (np.abs(u) < .095 - .35 * np.maximum(v_, 0))) * 1.0
                ink = ink * (.86 + .14 * noise(q3[m], 260, 11, 2)); c = c * (1 - ink)[:, None] + lin("#20242e" if c_["print"] == "sun" else "#c9502f") * ink[:, None]; a = a * (1 - ink)
            if name == "trousers":
                if not jeans and not shorts: cr = np.exp(-(x / .0035) ** 2) * (y < i["rise"] - .10); c = c * (1 + .10 * np.exp(-((x - .003) / .003) ** 2) * (y < i["rise"] - .10))[:, None] * (1 - .10 * cr)[:, None]; hh = hh + .0014 * np.exp(-np.abs(x) / .006) * (y < i["rise"] - .10)
                if jeans: worn = np.exp(-((x) / .055) ** 2) * (step(-.02, -.12, y) * step(-.46, -.30, y) + .55 * step(-.42, -.47, y) * step(-.60, -.53, y)); c = c * (1 + (.55 if n.startswith("front") else .28) * worn)[:, None]; wh = np.sin(140 * y + 30 * np.abs(x)) * np.exp(-((y + .02) / .06) ** 2) * (n.startswith("front")); c = c * (1 + .10 * wh)[:, None]; stitch = np.maximum(np.exp(-((seam - .006) / .0011) ** 2), np.exp(-((hem - .016) / .0011) ** 2)); c = c * (1 - .35 * stitch)[:, None] + lin("#a8763f") * (.35 * stitch)[:, None]
                if jeans and n.startswith("back"): u, v_ = np.abs(x + .012) - .068, y - i["rise"] + .135; e = np.maximum(np.abs(x + .012) - .068, np.abs(v_ + .01) - .070); t = np.exp(-(e / .0014) ** 2); c = c * (1 - .30 * t)[:, None] + lin("#a8763f") * (.25 * t)[:, None]; hh = hh + .0008 * step(.001, -.001, e)
                if shorts: e = dist([v for q_, v in E.items() if q_ == "out"]); t = step(.017, .0155, e); pin = step(.0016, .0008, np.abs((x + .013) % .026 - .013)); c = c * (1 - .20 * pin)[:, None]; c = c * (1 - t)[:, None] + lin("#12402c") * t[:, None]; a = a * (1 - t)
            col[m] = c; h[m] = hh; al[m] = np.clip(a, 0, 1)
        return col, h, al

    def glyph(s, text, x, y, at, size):
        """Share of ink of a number printed `size` metres high round the point `at`."""
        key = ("glyph", text); f = ImageFont.load_default(220)
        if key not in s.images: b = f.getbbox(text, stroke_width=9); im = Image.new("L", (b[2] - b[0] + 20, b[3] - b[1] + 20), 0); ImageDraw.Draw(im).text((10 - b[0], 10 - b[1]), text, fill=255, font=f, stroke_width=9, stroke_fill=255); s.images[key] = np.asarray(im, float) / 255
        a = s.images[key]; k = a.shape[0] / size; u, v = ((x - at[0]) * k + a.shape[1] / 2).astype(int), (a.shape[0] / 2 - (y - at[1]) * k).astype(int); ok = (u >= 0) & (v >= 0) & (u < a.shape[1]) & (v < a.shape[0]); out = np.zeros(len(x)); out[ok] = a[v[ok], u[ok]]; return out

    # ---- solid things
    def solid(s):
        """Collar, tie, ribbon with card, watch, bag, glasses, cap, apron and shoes; their colours stand in the vertices."""
        D, p, m, c, F = s.D, s.p, s.m, s.c, s.F; fine = s.dense >= .6; nb = len(s.bones); cl = np.concatenate([s.low[n][0] for n in s.low]); cw = np.concatenate([s.low[n][2] for n in s.low]); tree = K.cKDTree(cl); one = lambda n, b: np.eye(nb)[s.ix[b]][None].repeat(n, 0); lin = L.lin
        def near(x, rigid=False): d, i = tree.query(x, 5); k = 1 / (d + .004) ** 2; w = (cw[i] * (k / k.sum(1, keepdims=True))[:, :, None]).sum(1); return np.tile(w.mean(0), (len(x), 1)) if rigid else w
        def put(mat, x, f, w, colour, uv=None): f = np.asarray(f); t = f if f.shape[1] == 3 else np.r_[f[:, [0, 1, 2]], f[:, [0, 2, 3]]]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 0] != t[:, 2]) & (t[:, 1] != t[:, 2])]; s.parts.append(Part(mat, x, t, uv[t] if uv is not None else None, w, col=np.broadcast_to(lin(colour) if isinstance(colour, str) else colour, (len(x), 3))))
        def strapped(x): d = tree.query(x)[0]; k = (ss(.045, .020, d) * (x[:, 1] < p.rig.at(s.G, "neck01")[1] + .03))[:, None]; return near(x) * k + one(len(x), "chest") * (1 - k)          # the bag hangs on the chest, its straps lie on the shirt
        if D.neck:
            at, f, _, ln = X.collar(D, D.neck, 72 if fine else 30, 9 if fine else 4, 0); x = at(m); x = x + K.vnormals(x, tris(f)[0]) * .001; R = len(x) // (72 if fine else 30); e = ln[:, 0]; white = lin("#f0f1f2" if D.neck == "polo" else S.COLOURS["white"]); col = np.tile(white, (len(x), 1)) * (1 - .10 * (np.arange(len(x)) % R < 3))[:, None]; put("TRIM" if D.neck != "polo" else "TINT", x, f, near(x), col)
            if D.neck == "blouse": I = np.arange(len(x)).reshape(-1, R); path = np.r_[x[I[0, 6:]], x[I[1:, -1]], x[I[-1, 6:-1][::-1]]]; nn = K.vnormals(x, tris(f)[0]); nn = np.r_[nn[I[0, 6:]], nn[I[1:, -1]], nn[I[-1, 6:-1][::-1]]]; r = L.ribbon(m, path + nn * .0006, .0042, .0006, nn); put("TRIM", r, L.band_faces(len(path)), near(r), S.COLOURS["navy"])
        T = L.Trim(); T2 = X.Trim()
        if "tie" in D.hung: X.tie(D, T2)
        if c.get("watch", not F): L.watch(D, T)
        if "backpack" in c.get("carry", ()): L.backpack(D, T, D.top, c.get("bag", "bag_a"))
        paint = dict(tie=S.COLOURS["tie"], steel="#b9bcc0", strap="#15120f", watch="#1a1d22", bag_a="#20242c", bag_b="#2f4058", bag_c="#5b2a31", bag_trim="#17181b", bag_black="#121214")
        for mt, fn, f, *_ in [*T.items, *T2.items]: x = fn(m); put("LEATHER" if mt in ("watch", "steel") else "TRIM", x, f, one(len(x), "foreArmTwist_L") if mt in ("strap", "watch") else strapped(x) if mt.startswith("bag") else near(x), paint[mt])
        if c.get("card", True): s.ribbon(put, near)
        if c.get("glasses"):
            G_ = L.Trim(); L.glasses(D, G_)
            for mt, fn, f, *_ in G_.items: x = fn(m); mt == "lens" or put("LEATHER", x, f, one(len(x), "head"), paint["strap"])
        if c["outfit"] == "guard": s.cap(put, one); s.belt(put, near)
        if c["outfit"] == "vendor": s.apron_cloth(put, near)
        v, q, uv, uq, wi, ww = D.shoes; x = p.rig.skin(v, m.G, wi, ww); w = np.zeros((len(x), nb)); np.add.at(w, (np.repeat(np.arange(len(x)), wi.shape[1]), s.own[wi].ravel()), ww.ravel()); z = v[:, 2] - v[:, 2].min()
        if D.shoe_kind == "sneakers":                       # the edges of sole and sock run level, not along the zigzag of the triangles
            for lv in (.025, .092): e = np.abs(z - lv) < .0065; x = x.copy(); x[e, 2] += lv - z[e]; z = np.where(e, lv, z)
        t = tris(q)[0]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; zc, yc, xc = z[t].mean(1), v[t][:, :, 1].mean(1), np.abs(v[t][:, :, 0].mean(1)); kind_ = np.zeros(len(t), int); tones = {0: "#0f0e0e", 1: "#1b1c20"}
        if D.shoe_kind == "leather": kind_[(ww[t][:, :, 2] > .5).all(1)] = 1
        if D.shoe_kind == "sneakers": body, sole = [("#d9d9d6", "#f0efec"), ("#23252b", "#e4e3df"), ("#3b4558", "#e9e8e4"), ("#8f9296", "#efeeea")][c["seed"] % 4]; tones = {0: body, 1: sole, 2: "#f2f2ef", 3: "#e8e8e6"}; front = p.rig.bn["toe1-1.L"][0][1]; kind_[zc < .025] = 1; kind_[zc > .092] = 3
        if D.leg_top is None: k = z[t].min(1) < (.070 if D.shoe_kind == "sneakers" else .088); t, kind_ = t[k], kind_[k]          # trousers hide the socks
        for k in np.unique(kind_):                          # every colour is a piece of its own, or the few triangles would blend them
            f = t[kind_ == k]; us, inv = np.unique(f, return_inverse=True); q_ = Part("LEATHER", x[us], inv.reshape(-1, 3), None, w[us], col=np.tile(lin(tones[k]), (len(us), 1))); s.parts.append(q_ if fine else thinned(q_, max(60, int(640 * len(f) / len(t)))))
        s.images["CARD"] = Image.open(S.card_picture()).convert("RGB")

    def ribbon(s, put, near):
        """Printed ribbon from under the collar to the clip above the waist, with the card on it, laid on the draped top."""
        D, m = s.D, s.m; g = D.g[D.top]; i = g["info"]; low = -i["long"] + (.150 if not s.F else .085); k = 26 if s.dense >= .6 else 13; ends = []; nk = i["nw"]
        for sd, sg in (("L", 1), ("R", -1)):
            ys = np.linspace(-.030, low, 60); xs = np.interp(ys, [low, -.20, -.05, -.030], [.007, .040, nk - .004, nk + .002]) * sg; Tr, W = L.on_pattern(g, f"front_{sd}", np.c_[xs, ys]); x, n = m.cloth[D.top], m.normal(D.top); p, q = X.at_(x, Tr, W), X.at_(n, Tr, W)
            for _ in range(24): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4; q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
            q /= np.linalg.norm(q, axis=1, keepdims=True); p = p + q * (.0065 + .0012 * (sg > 0)); e = np.linspace(0, 59, k); p, q = (np.stack([np.interp(e, np.arange(60), a[:, j]) for j in range(3)], 1) for a in (p, q)); r = L.ribbon(m, p, .019, .0013, q); b = np.zeros(k); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; uv = np.stack([np.repeat(l / .165, 4) % 1.0 * 0 + np.repeat(l, 4), np.tile([0, .05, .95, 1], k)], 1); put("LANYARD", r, L.band_faces(k), near(r), "#ffffff", uv); ends.append((p[-1], q[-1]))
        o = (ends[0][0] + ends[1][0]) / 2; y = n_(ends[0][1] * V(1, 1, 0)); side = n_(np.cross(DOWN, -y)); side = side if side[0] > 0 else -side; F_ = np.stack([side, -y, V(0, 0, 1)]); w, h = .058, .090; r_ = (np.concatenate([s.low[n][0] for n in s.low]) - o) @ F_.T; r_ = -r_[(np.abs(r_[:, 0]) < w / 2 + .012) & (r_[:, 2] < .0) & (r_[:, 2] > -h - .045) & (np.abs(r_[:, 1]) < .06)][:, 1]; out_ = float(np.clip(r_.max() + .004, .004, .035)) if len(r_) else .004          # the card lies on the shirt, also where that bulges
        v, f = L.box_mesh(w, h, .0024, .004, 2); x = o + (v + V(0, -out_, -h / 2 - .030)) @ F_; put("CARD", x, f, near(x, True), "#ffffff", np.c_[np.clip(v[:, 0] / w + .5, 0, 1), np.clip(v[:, 2] / h + .5, 0, 1)]); v, f = L.box_mesh(.012, .036, .005, .003, 1); x = o + (v + V(0, -.002 - .5 * (out_ - .004), -.014)) @ F_; put("LEATHER", x, f, near(x, True), "#3a3c40")

    def cap(s, put, one):
        """Dark cap with a short peak."""
        D, m = s.D, s.m; sc = D.scalp; r = s.p.rig; go = lambda x: r.at(m.G, "head", x + sc.E); n = 28; a = np.linspace(0, 2 * np.pi, n, endpoint=False); cy = sc.ear[1] - .012; rim = sc.V[np.abs(sc.V[:, 2] - sc.E[2] - .042) < .008] - sc.E; hw, hd = np.abs(rim[:, 0]).max() + .008, np.ptp(rim[:, 1]) / 2 + .009; cy = (rim[:, 1].max() + rim[:, 1].min()) / 2; top = sc.hh + .020; rows = []
        for t in np.linspace(0, 1, 7): z = .036 + (top - .036) * math.sin(t * np.pi / 2) ** .85; k = math.cos(t * np.pi / 2) ** .42 if t < 1 else .02; rows.append(np.stack([hw * k * np.sin(a), cy - hd * k * np.cos(a), np.full(n, z) + .006 * np.cos(a) * (1 - t)], 1))
        v = np.array(rows).reshape(-1, 3); put("TRIM", go(v), X.loft(7, n), one(len(v), "head"), "#1a1d24"); b = np.linspace(-1.05, 1.05, 13); inner = np.stack([hw * np.sin(b), cy - hd * np.cos(b), np.full(13, .043)], 1); outer = inner + np.stack([.10 * hw * np.sin(b), -.068 * np.cos(b * .92) ** .8, -.016 * np.cos(b)], 1); v = np.r_[inner, (inner + outer) / 2 + V(0, 0, .004), outer]; put("TRIM", go(v), X.loft(3, 13, False), one(len(v), "head"), "#1a1d24"); v2 = v - V(0, 0, .003); put("TRIM", go(v2), X.loft(3, 13, False)[:, ::-1], one(len(v2), "head"), "#111318")

    def belt(s, put, near):
        pass

    def apron_cloth(s, put, near):
        """Apron of a vendor: a sheet over chest and thighs, tied at the waist, with a band round the neck. Laid on the draped clothes and joined to them, so it moves with them."""
        D, m = s.D, s.m; cl = np.concatenate([m.cloth[n] for n in D.g]); tr = np.concatenate([D.g[n]["T"] + o for n, o in zip(D.g, np.r_[0, np.cumsum([len(D.g[n]["x"]) for n in D.g])[:-1]])]); wz = D.M.waist_z + s.G[1][s.p.rig.ix["root"]][2] - s.p.rig.bn["root"][0][2]; top = wz + .27; end = wz - .46; nz, nx = 15, 13; zs = np.linspace(top, end, nz); X_ = []; pts = cl
        for z in zs:
            half = np.interp(z, [end, wz - .02, wz + .02, wz + .10, top], [.27, .25, .235, .15, .115]); row = pts[np.abs(pts[:, 2] - z) < .025]; row = row if z > D.M.crotch + .03 else row; cx = np.median(row[:, 0]) * 0; a = np.linspace(-1, 1, nx); mx = np.abs(row[:, 0] - cx).max() + .004; my = np.median(row[:, 1]); x = np.clip(half * a, -mx * .99, mx * .99); near_x = np.array([row[np.abs(row[:, 0] - q) < .03][:, 1].min() if (np.abs(row[:, 0] - q) < .03).any() else my for q in x]); X_.append(np.stack([x, near_x - .012, np.full(nx, z)], 1))
        X_ = np.array(X_); y = X_[..., 1]
        for _ in range(6): y[1:-1] = np.minimum(y[1:-1], (y[:-2] + 2 * y[1:-1] + y[2:]) / 4); y[:, 1:-1] = np.minimum(y[:, 1:-1], (y[:, :-2] + 2 * y[:, 1:-1] + y[:, 2:]) / 4)
        low = zs < D.M.crotch - .02; y[low] = np.minimum(y[low], np.minimum.accumulate(y, 0)[low] * .5 + y[low] * .5); v = X_.reshape(-1, 3); f = X.loft(nz, nx, False); c = L.lin(s.c["apron"]); col = np.tile(c, (len(v), 1)) * (1 + .06 * noise(v, 12, 3, 2))[:, None]; edge = (np.arange(len(v)) % nx == 0) | (np.arange(len(v)) % nx == nx - 1); col[edge] *= .72; w = near(v); put("TRIM", v, f, w, col)
        for sg in (1, -1):                                 # bands: over the shoulders to the neck, and round the waist
            a = X_[0, 0 if sg < 0 else -1]; g = D.g[D.top]; q = m.cloth[D.top]; path = np.stack([a, a * .6 + V(sg * .085, a[1] + .02, D.M.hps + 0) * .4]); hp = q[(np.abs(q[:, 0] - sg * .095) < .02)]; b = hp[hp[:, 2].argmax()] + V(0, 0, .006); mid = (a + b) / 2 + V(0, -.028, .02); t = np.linspace(0, 1, 7)[:, None]; path = (1 - t) ** 2 * a + 2 * t * (1 - t) * mid + t * t * b; r = L.ribbon(m, path, .024, .0015, np.tile(V(0, -1, .3), (7, 1))); put("TRIM", r, L.band_faces(7), near(r), s.c["apron"])
        q = m.cloth[D.top]; ring = q[np.abs(q[:, 2] - wz) < .012]; cen = ring.mean(0); an = np.arctan2(ring[:, 0] - cen[0], -(ring[:, 1] - cen[1])); a = np.linspace(-np.pi, np.pi, 25); rr = np.array([np.hypot(*(ring[np.abs((an - t + np.pi) % (2 * np.pi) - np.pi) < .25][:, :2] - cen[:2]).T).max() for t in a]) + .007; path = np.stack([cen[0] + rr * np.sin(a), cen[1] - rr * np.cos(a), np.full(25, wz)], 1); r = L.ribbon(m, path[:, :], .022, .0015, np.stack([np.sin(a), -np.cos(a), 0 * a], 1)); put("TRIM", r, L.band_faces(25), near(r), s.c["apron"])

    def shade(s, name, pos, nor, hit):
        """Soft shade where cloth faces the body or other cloth closely: under the arms, below the collar, inside pleats."""
        D, m = s.D, s.m; pts = np.concatenate([m.cloth[n] for n in D.g] + [m.v[np.unique(s.p.q)]]); tree = K.cKDTree(pts); out = np.ones(hit.shape); i = np.where(hit.ravel())[0]; j = i[::1]; st = max(1, len(j) // 60000); k = j[::st]; P_ = pos.reshape(-1, 3)[k]; N = nor.reshape(-1, 3)[k]; o = np.zeros(len(k))
        for d, w in ((.012, .30), (.03, .35), (.065, .30)): r, _ = tree.query(P_ + N * d); o += w * np.clip(1 - r / d, 0, 1)
        g = np.zeros(hit.size); q = np.zeros(hit.size); g[k] = o; q[k] = 1; f = lambda x: gaussian_filter(x.reshape(hit.shape), max(1.5, math.sqrt(st))); return np.where(hit, 1 - (.50 if D.g[name]["kind"] == "shirt" else .70) * f(g) / np.maximum(f(q), 1e-6), out)

    # ---- bones that carry cloth and hair
    def chains(s):
        """Places of all joints in the bind pose. Skirt: eight chains of three, down to the hips, to the knees and to the hem. Hair: three in a row down the back."""
        D, m, G = s.D, s.m, s.G; r = s.p.rig; at = lambda b: r.at(G, b); s.rest = {n: at(pre[0] if pre and pre[0] in r.bn else b) for n, (b, _, pre) in s.bones.items() if b}; s.rest |= {"spine": at("spine04"), "chest": at("spine02"), "neck": at("neck01")}; s.rest["root"] = V(0, 0, 0)
        for sd, e in zip("LR", ("eye.L", "eye.R")): s.rest[f"eyelid_{sd}"] = r.at(G, "head", s.p.v[s.p.B.joints[f"{e}____head"]].mean(0))
        s.rest["jaw"] = r.at(G, "head", D.scalp.E + V(0, D.scalp.ear[1] - .012, -.018))
        for h, (_, c) in s.half.items(): s.rest[h] = s.rest[c]
        for sd in "LR":
            if f"others1_{sd}" in s.bones: s.rest[f"others1_{sd}"], s.rest[f"others2_{sd}"] = (np.mean([at(f"finger{i}-{j}.{sd}") for i in (3, 4, 5)], 0) for j in (1, 2))
        s.ring0 = None
        if "skirt0a" in s.bones and s.has_skirt:
            zs, f = s.skirt_z; pick = lambda a: int(np.argmin(np.abs(f - a))); lv = [pick(a) for a in (.05, .42, .81, 1.0)]; s.ring0 = np.array([[np.r_[s.skirt_curve(math.atan2(math.cos(k * np.pi / 4), -math.sin(k * np.pi / 4)), j), zs[j]] for j in lv] for k in range(8)]); i = D.g["skirt"]["info"]; x = m.cloth["skirt"].reshape(i["rows"], i["cols"], 3); out = np.where(np.asarray(i["col"])[:, 3] == 0)[0]; c = x[int(i["rows"] * .5)][out]; c = c[:, :2] - c[:, :2].mean(0); an = np.arctan2(c[:, 1], c[:, 0]); s.sect = [out[np.argsort(np.abs((an - k * np.pi / 4 + np.pi) % (2 * np.pi) - np.pi))[:5]] for k in range(8)]; rows = [int((i["rows"] - 1) * a) for a in (.05, .42, .81, 1.0)]; s.ring = lambda y: np.array([[y[l][e].mean(0) for l in rows] for e in s.sect]); s.ring1 = s.ring(x)
            for k in range(8):
                for j, c in enumerate("abc"): s.rest[f"skirt{k}{c}"] = s.ring0[k, j]
        elif "skirt0a" in s.bones:
            for k in range(8):
                for c in "abc": s.rest[f"skirt{k}{c}"] = s.rest["hips"]
        if "hair1" in s.bones and not D.hair: s.rest |= {f"hair{k + 1}": s.rest["head"] for k in range(3)}
        elif "hair1" in s.bones: h = m.x[D.C.parts["hair"]].reshape(*D.hair["shape"], 3); K_ = h.shape[1]; s.hl = [int(K_ * f) for f in (.34, .55, .76, .99)]; s.lock0 = s.lock(h); s.rest |= {f"hair{k + 1}": s.lock0[k] for k in range(3)}

    def lock(s, h): b = h[:, -1, 1] > np.median(h[:, -1, 1]) - .02; return np.array([h[b, l].mean(0) for l in s.hl])

    def skirt_w(s, x):
        q = s.ring0; c = x[:, :2] - q[:, 1, :2].mean(0); a = (np.arctan2(c[:, 1], c[:, 0]) / (np.pi / 4)) % 8; z0, z1, z2 = q[:, 0, 2].mean(), q[:, 1, 2].mean(), q[:, 2, 2].mean(); z = x[:, 2]; w = np.zeros((len(z), len(s.bones))); hz = min(z0 - .015, np.percentile(s.low[s.D.top][0][:, 2], 3) - .004); up = ss(hz, hz - .085, z); b = ss(z1 + .05, z1 - .05, z); lo = ss(z2 + .035, z2 - .035, z); k = np.floor(a).astype(int) % 8; t = a - np.floor(a); w[:, s.ix["hips"]] = 1 - up; n = np.arange(len(z))
        for j, share in ((k, 1 - t), ((k + 1) % 8, t)):
            for ch, sh in (("a", 1 - b), ("b", b * (1 - lo)), ("c", b * lo)): np.add.at(w, (n, np.array([s.ix[f"skirt{q_}{ch}"] for q_ in range(8)])[j]), share * up * sh)
        return w

    # ---- clips
    def turns(s, G, x, seated=False):
        """Rotation of every bone in the world against the bind pose, and the way of the hips."""
        r = s.p.rig; R = {n: G[0][r.ix[b]] @ s.G[0][r.ix[b]].T for n, (b, _, _) in s.bones.items() if b}; R["root"] = np.eye(3); R["jaw"] = R["head"]
        for h, (a, c) in s.half.items(): R[h] = slerp(R[a], R[c], .5)
        hips = r.at(G, "root") - r.at(s.G, "root"); h = R["hips"]; o = s.rest["hips"]
        if s.ring0 is not None:
            q = (s.ring0 - o) @ h.T + o + hips
            if x is not None: now = s.ring((s.D.relax["skirt"] @ x[s.D.C.parts["skirt"]]).reshape(s.D.g["skirt"]["info"]["rows"], -1, 3)); d0, d1 = np.diff((s.ring1 - o) @ h.T, axis=1), np.diff(now, axis=1); own = np.diff(q, axis=1); steps = np.array([[swing(a, b) @ c for a, b, c in zip(*z)] for z in zip(d0, d1, own)]); q[:, 1:] = q[:, :1] + np.cumsum(steps, 1)
            q = s.lap(G, q, h) if seated else s.legroom(G, q, h)
            for k in range(8):
                for j, c in enumerate("abc"): R[f"skirt{k}{c}"] = swing(h @ (s.ring0[k, j + 1] - s.ring0[k, j]), q[k, j + 1] - q[k, j]) @ h
        else: R |= {n: h for n in s.bones if n.startswith("skirt")}
        if "hair1" in s.bones and not s.D.hair: R |= {f"hair{k}": R["head"] for k in (1, 2, 3)}
        elif "hair1" in s.bones:
            H_, C_ = R["head"], R["chest"]; cb, hb = (s.bones[n][0] for n in ("chest", "head")); c0, c1 = r.at(s.G, cb), r.at(G, cb); at_ = r.at(G, hb) + H_ @ (s.lock0[0] - r.at(s.G, hb))
            for k in range(3):
                w = slerp(H_, R["chest"], HAIR_TURN[k]); a = w @ (s.lock0[k + 1] - s.lock0[k]); d = n_(.35 * n_(a) + .65 * DOWN) if x is None else None
                if x is not None: q = s.lock(x[s.D.C.parts["hair"]].reshape(*s.D.hair["shape"], 3)); d = q[k + 1] - q[k]
                l = np.linalg.norm(a); tip = (at_ + n_(d) * l - c1) @ C_ + c0; tip[1] = max(tip[1], s.lock0[k + 1][1] + .003); d = C_ @ (tip - c0) + c1 - at_; at_ = at_ + n_(d) * l          # hair lies on the back, however the back bends
                R[f"hair{k + 1}"] = swing(a, d) @ w
        return R, hips

    def legroom(s, G, q, h):
        """Legs push the cloth outwards, by as much as they reach further than in the pose in which the cloth was draped; and the air of a run does not lift it beyond a limit."""
        r = s.p.rig; L_ = np.linalg.norm(np.diff(s.ring0, axis=1), axis=2); side = [V(math.cos(k * np.pi / 4), math.sin(k * np.pi / 4), 0) for k in range(8)]
        def bent(d, lim): d = n_(d); f = math.acos(np.clip(d @ DOWN, -1, 1)); a = d * V(1, 1, 0); return d if f < lim else n_(a) * math.sin(lim) + DOWN * math.cos(lim)
        def push(G, p, b, e):
            """How far the thighs and shins stand out beyond the line from p to b."""
            u = np.linspace(0, 1, 13)[:, None]; at, w = [], []
            for sd in "LR": H, N, A = (r.at(G, f"{n}.{sd}") for n in ("upperleg01", "lowerleg01", "foot")); at += [H + (N - H) * u, N + (A - N) * u[:11]]; w += [.090 - .020 * u, .066 - .018 * u[:11]]
            at, w = np.concatenate(at), np.concatenate(w)[:, 0]
            def room(p): z = np.abs(at[:, 2] - p[2]); k = z < w + .02; return max(-1.0, ((at[k] - p) @ e + np.sqrt(np.maximum(w[k] ** 2 - np.maximum(z[k] - .03, 0) ** 2, 0))).max() + .010) if k.any() else -1.0
            return max(room(b), room(p + (b - p) * .6) / .6)
        if not hasattr(s, "room0"): s.room0 = np.array([[push(s.G, s.ring0[k, j - 1], s.ring0[k, j], side[k]) for j in (1, 2, 3)] for k in range(8)])
        def outwards(q):
            out = q.copy()
            for k in range(8):
                e = h @ side[k] * V(1, 1, 0); e /= np.linalg.norm(e)
                for j, lim in ((1, 50), (2, 60), (3, 78)):
                    p = out[k, j - 1]; b = p + bent(q[k, j] - q[k, j - 1], math.radians(lim)) * L_[k, j - 1]; b = b + e * max(0, push(G, p, b, e) - max(0, s.room0[k, j - 1])) * (1.2, 1.35, 1.7)[j - 1]; out[k, j] = p + n_(b - p) * L_[k, j - 1]
            return out
        out = outwards(q)
        for _ in range(2): d = np.diff(out, axis=1); d /= np.linalg.norm(d, axis=2, keepdims=True); d = np.roll(d, 1, 0) + 2 * d + np.roll(d, -1, 0); d /= np.linalg.norm(d, axis=2, keepdims=True); out = np.concatenate([q[:, :1], q[:, :1] + np.cumsum(d * L_[..., None], 1)], 1)          # one sheet of cloth: neighbours do not go different ways
        out = outwards(out)
        return out

    def lap(s, G, q, h):
        """The skirt of somebody who sits lies on the thighs and falls over the knees; its back is pressed flat between thighs and seat."""
        r = s.p.rig; H, N = (np.array([r.at(G, f"{n}.{sd}") for sd in "LR"]) for n in ("upperleg01", "lowerleg01")); o, u = H.mean(0), n_((N - H).mean(0)); l = np.linalg.norm(N - H, axis=1).mean(); x = n_(H[0] - H[1]); up = n_(np.cross(u, x)); up = up if up[2] > 0 else -up; L_ = np.linalg.norm(np.diff(s.ring0, axis=1), axis=2); wide = lambda t: np.linalg.norm((H + (N - H) * t)[0] - (H + (N - H) * t)[1]) / 2 + .092 - .012 * t; high = lambda t: .100 - .018 * t; out = q.copy()
        for k in range(8):
            c, f = math.cos(k * np.pi / 4), -math.sin(k * np.pi / 4); t1, t2 = (.30, 1.04) if f > .3 else (.18, .86) if f > -.3 else (.04, .66); pt = lambda t: o + u * l * t + x * c * wide(t) + up * (f * high(t) if f > 0 else f * .080 - (.020 if f > -.3 else 0)); fall = n_(DOWN + u * .22 + x * c * .10) if f > .3 else n_(DOWN * .85 + u * .55 + x * c * .06) if f > -.3 else n_(u + DOWN * .45)
            for j, d in ((1, None), (2, None), (3, fall)): p = out[k, j - 1]; out[k, j] = p + (d if d is not None else n_(pt(t1 if j == 1 else t2) - p)) * L_[k, j - 1]
        return out

    def clip(s, pose, T, rate=FPS, sim=False, lids=(), mouth=None, seated=False):
        """Rotations of all bones along a clip. Only skirt and long hair need the cloth to run, and only when somebody walks."""
        n = int(round(T * rate)); D = s.D; X_, Gs = {}, {}; out = []
        if sim:
            sub = max(1, round(60 / rate)); D.rewind(); fr = D.C.frame; D.C.frame = partial(fr, fps=rate * sub)
            for i in range(36): k = (i + 1) / 36; D.step(pose(0.0), k * k * (3 - 2 * k))
            for i in range(-n, n):
                for j in range(sub): D.step(pose(((i - 1 + (j + 1) / sub) / n) % 1))
                X_[i] = D.C.x.copy(); Gs[i] = D.G
            D.C.frame = fr
        else:
            for i in range(n): Q = pose(i / n); Gs[i] = s.p.rig.fk(Q.L, Q.root); X_[i] = None
        for i in range(n):
            w = float(ss(.6, 1, (i + 1) / n)); x = X_[i] if X_[i] is None or i - n not in X_ else X_[i] * (1 - w) + X_[i - n] * w; R, hp = s.turns(Gs[i], x, seated); t = i / rate
            for sd in "LR": R[f"eyelid_{sd}"] = R["head"] @ rot("x", getattr(s, "lid", 30) * P.blink(t, lids, .22))
            if mouth: R["jaw"] = R["head"] @ rot("x", mouth(t))
            out.append((R, hp))
        return out + [out[0]]

    def clips(s, main=False):
        """All clips: the four gaits and moods of every student, and what people do at events."""
        p, c = s.p, s.c; seed = c["seed"]; side = -1 if seed % 2 else 1; f = s.F; Tw, Tr = (30 if f else 32) / 30, (21 if f else 22) / 30; sim = s.ring0 is not None or bool(s.D.hair); rate = 30 if main else FPS; syl = lambda a, b, T: lambda t: 9 * max(0, math.sin(2 * math.pi * t * 2.6) * math.sin(2 * math.pi * t * .9 + 1)) * float(ss(a, a + .3, t % T) * (1 - ss(b, b + .4, t % T))); chew = lambda t: (12 * float(ss(1.30, 1.5, t % 4) * (1 - ss(1.75, 1.95, t % 4))) + 3.0 * (.5 - .5 * math.cos(2 * math.pi * 1.5 * t)) * float(ss(2.1, 2.3, t % 4) * (1 - ss(3.7, 3.9, t % 4))))
        J = {"Idle": (standing(p, side, 6.0, seed), 6.0, 10, False, (1.2, 4.1), None), "Walk": (Walk(p, 1.4, Tw, seed=seed).pose, Tw, 30, sim, (), None), "Run": (Run(p, 4.0, Tr, seed=seed).pose, Tr, 30, sim, (), None), "Wave": (P.wave(p, side, 2.5, seed), 2.5, rate, False, (1.9,), None)}
        blinks = {"Talk": (1.0, 3.4, 5.9), "Phone": (.9, 3.2, 5.1), "Clap": (1.6,), "Cheer": (2.2,), "Sit": (1.1, 3.0, 6.3), "SitClap": (.8, 3.1), "SitTalk": (1.3, 4.4, 6.2), "Eat": (2.7, 6.0), "Speak": (.9, 3.9, 6.5, 8.4), "Serve": (1.1, 3.0, 5.1)}; talks = {"Talk": syl(.3, 3.8, 8), "SitTalk": syl(.4, 3.9, 8), "Speak": lambda t: max(syl(.6, 3.5, 10)(t), syl(4.9, 8.0, 10)(t)), "Cheer": lambda t: 13 * (.5 - .5 * math.cos(2 * math.pi * t)), "Eat": chew, "Serve": syl(2.7, 3.7, 6)}
        for n in M.CLIPS if not main else ("Sit", "Talk", "Clap"): T, pose = M.CLIPS[n](p, seed); J[n] = (pose, T, rate if main else FPS, False, blinks.get(n, ()), talks.get(n))
        out = {}; t = time.time()
        for n, (pose, T, rt, si, lids, mouth) in J.items(): out[n] = (s.clip(pose, T, rt, si, lids, mouth, n in M.SEATED), rt)
        s.log(f"  {len(out)} clips, {time.time() - t:.0f} s"); return out

    def throat(s, parts):
        """Locks that lie across the throat are taken out: hair falls beside the neck, never in front of it."""
        r = s.p.rig; a, b = r.at(s.G, "neck01"), r.at(s.G, "head")
        for q in parts:
            if q.mat != "HAIR" and not (q.mat == "TRIM" and s.F): continue
            if s.D.hair: k = q.v[:, 2] < b[2] - .03; cl = s.m.cloth[s.D.top]; q.v = X.over_collar(s.D, cl, np.where(k[:, None], K.lifted(q.v, cl, s.D.g[s.D.top]["T"], .009, .045), q.v), .008)
            c = q.v[q.T].mean(1); t = np.clip((c[:, 2] - a[2]) / (b[2] - a[2]), -.6, 1); o = a + (b - a) * t[:, None]; k = (np.abs(c[:, 0] - o[:, 0]) < .052) & (c[:, 1] < o[:, 1] + .01) & (c[:, 1] > o[:, 1] - .085) & (c[:, 2] < b[2] + .015) & (c[:, 2] > a[2] - .075)
            if k.any(): q.T, q.uv = q.T[~k], (q.uv[~k] if q.uv is not None else None)
        return [q for q in parts if len(q.T)]

    def make(s):
        s.skin(); s.clothes(); s.chains()
        if s.has_skirt:
            for q in s.parts:
                if q.mat == "CLOTH" and q.v is s.low["skirt"][0]: q.w = s.skirt_w(q.v); s.low["skirt"] = (q.v, q.T, q.w)
        s.inside(); s.solid(); s.parts += s.throat(H.web(s)); s.covered()
        for q in s.parts: q.w = s.rounded(q.w)
        s.parts = [faced(q) for q in s.parts]
        s.log("  triangles " + ", ".join(f"{m} {sum(len(q.T) for q in s.parts if q.mat == m)}" for m in dict.fromkeys(q.mat for q in s.parts)) + f", all {sum(len(q.T) for q in s.parts)}"); return s


def thinned(q, n):
    """Fewer triangles with the same outline: texture seams are kept, weights and normals come from the old surface."""
    if len(q.T) <= n: return q
    me = bpy.data.meshes.new("t"); me.from_pydata(q.v.tolist(), [], q.T.tolist()); me.uv_layers.new(name="u").data.foreach_set("uv", q.uv.astype("f4").ravel()); o = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(o); md = o.modifiers.new("d", "DECIMATE"); md.ratio = n / len(q.T)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); v = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", v); v = v.reshape(-1, 3); t = np.empty(len(e.loop_triangles) * 3, int); e.loop_triangles.foreach_get("vertices", t); l = np.empty(len(t), int); e.loop_triangles.foreach_get("loops", l); u = np.empty(len(e.loops) * 2); e.uv_layers[0].data.foreach_get("uv", u); bpy.data.objects.remove(o)
    k, b = K.nearest_on(v, q.v, q.T, .03); mix = lambda a: (a[q.T[k]] * b[:, :, None]).sum(1); return Part(q.mat, v, t.reshape(-1, 3), u.reshape(-1, 2)[l].reshape(-1, 3, 2), mix(q.w), mix(q.n), mix(q.col))


# ---- pictures: one for everything opaque, so that the page draws a person in two calls
ATLAS = {"SKIN": (0, 0, 448, 448), "SKIN_BODY": (448, 0, 288, 288), "CARD": (448, 290, 100, 156), "LANYARD": (740, 4, 276, 14), "NUMBER": (744, 120, 270, 300), "CLOTH": (0, 448, 1024, 576)}
WHITE, TINT = (780, 66), (960, 66)                       # a white place that is never tinted, and one that always is
RIBBON = .495                                             # metres of ribbon in the picture, three repeats


def packed(parts, pics, kind=""):
    """All opaque surfaces of one person in one picture of 1024 pixels. Its alpha channel says how much of the tint a place takes. The relief is half as large."""
    N_ = 1024; A = np.zeros((N_, N_, 4), np.uint8); A[..., :3] = 255; R = np.zeros((N_, N_, 3), np.uint8); R[:] = (128, 128, 255); A[TINT[1] - 40:TINT[1] + 40, TINT[0] - 40:TINT[0] + 40, 3] = 255; out = []
    pics = dict(pics); r = Image.open(S.lanyard_picture(kind)).convert("RGB"); t = Image.new("RGB", (r.width * 3, r.height)); [t.paste(r, (r.width * k, 0)) for k in range(3)]; pics["LANYARD"] = t
    for k, (x, y, w, h) in ATLAS.items():
        if k in pics: a = np.asarray(pics[k].resize((w, h), Image.LANCZOS)); A[y:y + h, x:x + w, :a.shape[2]] = a; A[y:y + h, x:x + w, 3] = a[..., 3] if a.shape[2] == 4 else 0
        if k + "_N" in pics: R[y:y + h, x:x + w] = np.asarray(pics[k + "_N"].convert("RGB").resize((w, h), Image.LANCZOS))
    for q in parts:
        if q.mat == "HAIR": out.append(q); continue
        if q.mat == "NUMBER": out.append(Part("BODY", q.v, q.T, q.uv, q.w, q.n, q.col)); continue
        if q.mat == "LANYARD": u = np.stack([1 - (q.uv[..., 0] - q.uv[..., 0].min()) / RIBBON, q.uv[..., 1]], 2)
        else: u = q.uv
        if q.mat in ATLAS: x, y, w, h = ATLAS[q.mat]; uv = np.stack([(x + np.clip(u[..., 0], .002, .998) * w) / N_, 1 - (y + (1 - np.clip(u[..., 1], .002, .998)) * h) / N_], 2)
        else: c = TINT if q.mat == "TINT" else WHITE; uv = np.zeros(q.uv.shape) + V(c[0] / N_, 1 - c[1] / N_)          # these things carry their colour themselves
        out.append(Part("BODY", q.v, q.T, uv, q.w, q.n, q.col))
    return out, Image.fromarray(A, "RGBA"), Image.fromarray(R).resize((512, 512), Image.LANCZOS)


NUMBERS = 3, 4                                            # columns and rows of the strip with the numbers 1 to 12


def number_picture():
    """The numbers 1 to 12 for the backs and chests of a team, on the white cloth that takes the tint."""
    c, r = NUMBERS; W, H = ATLAS["NUMBER"][2:]; k = 4; f = ImageFont.load_default(230); w, h = W * k // c, H * k // r; cloth, ink = np.array([.871, .879, .888]), L.lin("#17241f"); m = Image.new("L", (W * k, H * k), 0)
    for i in range(c * r): t = str(i + 1); b = ImageDraw.Draw(m).textbbox((0, 0), t, font=f, stroke_width=8); g = Image.new("L", (int(b[2] - b[0] + 4), int(b[3] - b[1] + 4)), 0); ImageDraw.Draw(g).text((2 - b[0], 2 - b[1]), t, fill=255, font=f, stroke_width=8, stroke_fill=255); z = h * .84 / g.height; g = g.resize((int(g.width * z), int(g.height * z)), Image.LANCZOS); m.paste(g, (i % c * w + (w - g.width) // 2, i // c * h + (h - g.height) // 2))
    a = np.asarray(m.resize((W, H), Image.BOX), float)[..., None] / 255; col = cloth * (1 - a) + ink * a; col = np.where(col <= .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-9) ** (1 / 2.4) - .055); return Image.fromarray((np.dstack([col, 1 - a]) * 255).round().astype(np.uint8), "RGBA")


def numbered(w, parts, lift):
    """Chest and back number of a player as two patches that lie on the jersey. They show one field of the strip; the page or Blender shows another one by moving their texture coordinates."""
    if w.c["outfit"] != "jersey": return []
    D, m = w.D, w.m; g = D.g[D.top]; x = m.cloth[D.top]; q = [p for p in parts if p.mat == "CLOTH"]; v = np.concatenate([p.v for p in q]); T = np.concatenate([p.T + o for p, o in zip(q, np.r_[0, np.cumsum([len(p.v) for p in q])[:-1]])]); W = np.concatenate([p.w for p in q]); N = K.vnormals(v, T); c, r = NUMBERS; i = w.c["number"] - 1; ax, ay, aw, ah = ATLAS["NUMBER"]; out = []
    for where, cy, wd, hg in (("back", -.250, .240, .200), ("front", -.302, .126, .105)):
        nx, ny = 9, 8; a, b = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny)); a, b = a.ravel(), b.ravel(); sg = -1 if where == "back" else 1; P2 = np.c_[sg * (a - .5) * wd + 1e-5, cy + (.5 - b) * hg]; t, bw = X.front(g, P2) if where == "front" else L.on_pattern(g, "back", P2); p = X.at_(x, t, bw); t, bw = K.nearest_on(p, v, T, .25); assert (t >= 0).all(), (w.kind, where, int((t < 0).sum()), p.min(0), p.max(0)); at = X.at_(v, T[t], bw); nn = X.at_(N, T[t], bw); nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        up = np.maximum(((p - at) * nn).sum(1), 0); z = at + nn * (up + lift)[:, None]; I = np.arange(nx * ny).reshape(ny, nx); f = np.r_[np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:]], 2).reshape(-1, 3), np.stack([I[:-1, :-1], I[1:, 1:], I[:-1, 1:]], 2).reshape(-1, 3)]; uv = np.stack([(ax + aw * (i % c + .03 + .94 * a) / c) / 1024, 1 - (ay + ah * (i // c + .03 + .94 * b) / r) / 1024], 1); out.append(faced(Part("NUMBER", z, f, uv[f], X.at_(W, T[t], bw), nn)))
    w.images["NUMBER"] = number_picture(); return out


def distant(w, parts):
    """The same person with about 1,200 triangles and one material, for more than 16 metres."""
    out = []; most = dict(SKIN_BODY=230, CLOTH=420, TRIM=60, LEATHER=90, TINT=20, CARD=12, LANYARD=24)
    for m, n in most.items():
        g = [q for q in parts if q.mat == m]; have = sum(len(q.T) for q in g)
        for q in g: k = int(n * len(q.T) / have); (k >= 6) and out.append(thinned(q, max(k, 6)))
    for i, q in enumerate(out):                             # so few triangles would smear the picture across its seams: arms and legs take their colour from the old surface
        if q.mat == "SKIN_BODY":
            im = np.asarray(w.images[q.mat].convert("RGB"), float) / 255; p = next(p for p in parts if p.mat == q.mat); t, b = K.nearest_on(q.v, p.v, p.T, .05); u = (p.uv[t] * b[:, :, None]).sum(1); out[i] = Part("TRIM", q.v, q.T, None, q.w, q.n, unlin(im[np.clip(((1 - u[:, 1]) * im.shape[0]).astype(int), 0, im.shape[0] - 1), np.clip((u[:, 0] * im.shape[1]).astype(int), 0, im.shape[1] - 1)]))
    return out


def items(w):
    """What people hold or have in front of them during one clip: name -> parts, on the joints of the hands or on the joint that never moves."""
    p, G = w.p, w.G; r = p.rig; nb = len(w.bones); one = lambda n, b: np.eye(nb)[w.ix[b]][None].repeat(n, 0); Q0 = Poser(r); out = {}
    def hand(sd, v, f, colour, frame=np.eye(3), at=V(0, 0, 0)):
        ax, side, pn = Q0.palm(sd); q = v @ frame + at; x = r.bn[f"wrist.{sd}"][0] + q[:, :1] * side + q[:, 1:2] * pn + q[:, 2:] * ax; x = r.at(G, f"wrist.{sd}", x); return made(x, f, colour, one(len(x), f"hand_{sd}"))
    def made(x, f, colour, W): f = np.asarray(f); t = f if f.shape[1] == 3 else np.r_[f[:, [0, 1, 2]], f[:, [0, 2, 3]]]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; return Part("TRIM", x, t, None, W, col=np.broadcast_to(L.lin(colour) if isinstance(colour, str) else colour, (len(x), 3)))
    def still(x, f, colour): return made(x, f, colour, one(len(x), "root"))
    def lathe(prof, n=20, c=V(0, 0, 0)): a = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.array([(q * math.cos(t), q * math.sin(t), z) for q, z in prof for t in a]) + c, X.loft(len(prof), n)
    def spoon(sd, big=1.0, fork=False, colour="#c9ccd0"):
        g, d, l = M.SPOON; z = d; y = n_(V(1, 0, 0) - z * z[0]); x = np.cross(y, z); t = np.array([-.075, -.02, .04, l - .035, l - .022, l - .008, l]); wd = np.array([.006, .0045, .004, .006, .016 if not fork else .011, .015 if not fork else .011, .004 if not fork else .010]) * big; dip = np.array([0, 0, 0, 0, -.004, -.004, 0]) * (0 if fork else 1); v = np.array([(s * a, h + e, b) for a, b, h in zip(wd, t, dip) for s, e in ((-1, 0), (1, 0), (1, -.0012), (-1, -.0012))]); F_ = np.stack([y, x, z]); return hand(sd, v @ F_, X.loft(7, 4), colour, at=g)
    bx = lambda *a: L.box_mesh(*a); v, f = bx(.073, .152, .0088, .009, 3); at = V(.006, .034, .098); scr, sf = bx(.067, .143, .0010, .006, 3); out["Item_Phone"] = [hand("R", v, f, "#17181b", at=at), hand("R", scr + V(0, .0049, 0), sf, "#a9bccb", at=at)]
    d = M.plate(p); rng = np.random.default_rng(5); pv, pf = lathe([(.001, .006), (.070, .006), (.112, .020), (.115, .020), (.114, .016), (.072, .001), (.001, .001)], 24, d)
    a = np.linspace(0, 2 * np.pi, 16, endpoint=False); mound = np.array([(q * math.cos(t) * .050, q * math.sin(t) * .044, h) for q, h in ((1, .006), (.85, .022), (.5, .034), (.02, .038)) for t in a]) * (1 + .06 * rng.random((64, 1))) + d + V(-.030, .005, 0); meat = np.array([(q * math.cos(t) * .036, q * math.sin(t) * .046, h) for q, h in ((1, .006), (.8, .019), (.02, .024)) for t in a]) * (1 + .12 * rng.random((48, 1))) + d + V(.055, -.008, 0); cup, cf = lathe([(.001, .001), (.030, .001), (.037, .110), (.035, .110), (.034, .085), (.001, .085)], 16, d + V(.150, -.130, 0))
    out["Item_Eat"] = [still(pv, pf, "#e8e6df"), still(mound, X.loft(4, 16), "#e9e5d8"), still(meat, X.loft(3, 16), "#6e3d1e"), still(cup, cf, np.where(np.arange(len(cup))[:, None] >= 64, L.lin("#8a4a1c"), L.lin("#cfd8da"))), spoon("R"), spoon("L", fork=True)]
    fy = r.bn["foot.L"][0][1]; near = V(.005, .020, .085); pv, pf = lathe([(.001, .004), (.066, .004), (.104, .018), (.107, .018), (.104, .013), (.068, 0), (.001, 0)], 22); mv = np.array([(q * math.cos(t) * .052, q * math.sin(t) * .046, h) for q, h in ((1, .004), (.8, .024), (.02, .034)) for t in a]); tilt = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) @ np.eye(3)          # the plate lies on the open left hand
    out["Item_Serve"] = [hand("L", pv, pf, "#e8e6df", tilt, V(.012, .030, .105)), hand("L", mv, X.loft(3, 16), "#8a4d22", tilt, V(.012, .030, .105)), spoon("R", 1.6)]
    return out


# ---- glTF
class Glb:
    """Writes the file itself, because Blender's exporter knows neither small number formats nor how alpha is meant. x, y, z of Blender become x, z, -y."""
    def __init__(s): s.bin = bytearray(); s.j = dict(asset=dict(version="2.0", generator="people_web.py"), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], skins=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], accessors=[], bufferViews=[], animations=[], extensionsUsed=["KHR_mesh_quantization", "EXT_texture_webp"], extensionsRequired=["KHR_mesh_quantization", "EXT_texture_webp"])
    def view(s, b, target=None, stride=None): s.bin += b"\0" * (-len(s.bin) % 4); s.j["bufferViews"].append({"buffer": 0, "byteOffset": len(s.bin), "byteLength": len(b), **({"target": target} if target else {}), **({"byteStride": stride} if stride else {})}); s.bin += b; return len(s.j["bufferViews"]) - 1
    def acc(s, a, kind, norm=False, target=None, pad=0, span=False):
        """a: numpy array already in its final number type; pad: unused bytes after every row, so that rows start at multiples of four."""
        a = np.ascontiguousarray(a); n = len(a); k = 1 if a.ndim == 1 else a.shape[1]; b = a.reshape(n, k); raw = np.zeros((n, b.itemsize * k + pad), np.uint8); raw[:, :b.itemsize * k] = b.view(np.uint8).reshape(n, -1); d = dict(bufferView=s.view(raw.tobytes(), target, raw.shape[1] if target == 34962 else None), componentType={"int8": 5120, "uint8": 5121, "int16": 5122, "uint16": 5123, "uint32": 5125, "float32": 5126}[a.dtype.name], count=n, type=kind)
        if norm: d["normalized"] = True
        if span: d["min"], d["max"] = ([float(x) for x in f(0)] for f in (b.min, b.max))
        s.j["accessors"].append(d); return len(s.j["accessors"]) - 1
    def picture(s, im, q=82): b = io.BytesIO(); im.save(b, "WEBP", quality=q, method=6, exact=True, alpha_quality=90); s.j["images"].append(dict(bufferView=s.view(b.getvalue()), mimeType="image/webp")); s.j["textures"].append(dict(sampler=0, extensions={"EXT_texture_webp": dict(source=len(s.j["images"]) - 1)})); return len(s.j["textures"]) - 1
    def material(s, name, im=None, relief=None, rough=.7, hair=False, two=True):
        m = dict(name=name, doubleSided=two, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=rough))
        if im is not None: m["pbrMetallicRoughness"]["baseColorTexture"] = dict(index=s.picture(im))
        if relief is not None: m["normalTexture"] = dict(index=s.picture(relief, 78))
        if hair: m.update(alphaMode="MASK", alphaCutoff=.38)
        s.j["materials"].append(m); return len(s.j["materials"]) - 1
    def primitive(s, parts, material):
        """Corners that share place and picture coordinate become one vertex."""
        P_, N_, U_, C_, W_, T_, o = [], [], [], [], [], [], 0
        for q in parts:
            uv = np.round(np.clip(q.uv, 0, 1) * 65535).astype(np.int64); key = (q.T.astype(np.int64) << 32) | (uv[..., 0] << 16) | uv[..., 1]; k, first, inv = np.unique(key.ravel(), return_index=True, return_inverse=True); vi = q.T.ravel()[first]; P_.append(q.v[vi]); N_.append(q.n[vi]); U_.append(uv.reshape(-1, 2)[first]); C_.append(q.col[vi]); W_.append(q.w[vi]); T_.append(inv.reshape(-1, 3) + o); o += len(k)
        x, n, u, c, w, t = map(np.concatenate, (P_, N_, U_, C_, W_, T_)); a = np.linalg.norm(np.cross(x[t[:, 1]] - x[t[:, 0]], x[t[:, 2]] - x[t[:, 0]]), axis=1); t = t[a > 1e-10]; ax = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1); n = ax(n); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; J = np.argsort(-w, 1)[:, :4]; Wt = np.take_along_axis(w, J, 1); Wt = np.where(Wt < .01, 0, Wt); Wt /= Wt.sum(1, keepdims=True); Wi = np.round(Wt * 255).astype(int); Wi[:, 0] += 255 - Wi.sum(1); J = np.where(Wi > 0, J, 0); A = 34962
        u = np.stack([u[:, 0], 65535 - u[:, 1]], 1); at = dict(POSITION=s.acc(ax(x).astype("f4"), "VEC3", target=A, span=True), NORMAL=s.acc(np.round(n * 127).astype("i1"), "VEC3", True, A, 1), TEXCOORD_0=s.acc(u.astype("u2"), "VEC2", True, A), COLOR_0=s.acc(np.c_[np.round(np.clip(c, 0, 1) * 65535), np.full(len(c), 65535)].astype("u2"), "VEC4", True, A), JOINTS_0=s.acc(J.astype("u1"), "VEC4", target=A), WEIGHTS_0=s.acc(Wi.astype("u1"), "VEC4", True, A)); return dict(attributes=at, indices=s.acc(t.ravel().astype("u2" if o < 65535 else "u4"), "SCALAR", target=34963), material=material)
    def skeleton(s, name, bones, rest):
        at = {n: len(s.j["nodes"]) + i for i, n in enumerate(bones)}; s.at = at; ax = lambda v: [round(float(x), 6) for x in (v[0], v[2], -v[1])]
        for n, (_, par, _) in bones.items(): kids = [at[m] for m, (_, q, _) in bones.items() if q == n]; s.j["nodes"].append({"name": n, "translation": ax(rest[n] - (rest[par] if par else 0)), **({"children": kids} if kids else {})})
        M_ = np.tile(np.eye(4, dtype="f4"), (len(bones), 1, 1)); M_[:, 3, :3] = [[-x for x in ax(rest[n])] for n in bones]; s.j["skins"].append(dict(name=name, joints=list(at.values()), skeleton=at["root"], inverseBindMatrices=s.acc(M_.reshape(-1, 16), "MAT4")))
    def node(s, name, prims, extras=None): s.j["meshes"].append(dict(name=name, primitives=prims)); s.j["nodes"].append({"name": name, "mesh": len(s.j["meshes"]) - 1, "skin": 0, **({"extras": extras} if extras else {})}); return len(s.j["nodes"]) - 1
    def clip(s, name, frames, rate, bones):
        """Turns against the parent as four 16-bit numbers. Joints that do not move get no track."""
        A = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]]); t = s.acc((np.arange(len(frames)) / rate).astype("f4"), "SCALAR", span=True); sam, ch = [], []
        def track(node, path, a, kind, norm): sam.append(dict(input=t, output=s.acc(a, kind, norm))); ch.append(dict(sampler=len(sam) - 1, target=dict(node=node, path=path)))
        for b, (_, par, _) in bones.items():
            if par is None: continue
            Lr = np.array([A @ (R[par].T @ R[b]) @ A.T for R, _ in frames]); q = quat(Lr)[:, [1, 2, 3, 0]]
            for i in range(1, len(q)): q[i] = -q[i] if q[i] @ q[i - 1] < 0 else q[i]
            if np.abs(q - [0, 0, 0, 1]).max() > 2e-4: track(s.at[b], "rotation", np.round(q * 32767).astype("i2"), "VEC4", True)
            if b == "hips": track(s.at[b], "translation", np.array([(A @ h) + A @ (s.rest_[b] - s.rest_[par]) for _, h in frames]).astype("f4"), "VEC3", False)
        s.j["animations"].append(dict(name=name, samplers=sam, channels=ch))
    def write(s, path, name, tops): s.j["nodes"].append(dict(name=name, children=[s.at["root"], *tops])); s.j["scenes"][0]["nodes"] = [len(s.j["nodes"]) - 1]; s.bin += b"\0" * (-len(s.bin) % 4); s.j["buffers"] = [dict(byteLength=len(s.bin))]; t = json.dumps({k: v for k, v in s.j.items() if v != []}, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4); open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(t) + len(s.bin)) + struct.pack("<II", len(t), 0x4E4F534A) + t + struct.pack("<II", len(s.bin), 0x004E4942) + bytes(s.bin)); print(f"wrote {path} {os.path.getsize(path) / 1e6:.2f} MB, text {len(t) / 1e3:.0f} kB", flush=True)


# ---- files
MOST = dict(SKIN_BODY=1900, CLOTH=3300, TRIM=900, LEATHER=760, TINT=300)


def lean(w):
    """Keeps every kind of part within its share of 10,000 triangles."""
    out = []; have = {m: sum(len(q.T) for q in w.parts if q.mat == m) for m in MOST}
    for q in w.parts: out.append(thinned(q, max(24, int(len(q.T) * MOST[q.mat] / have[q.mat]))) if q.mat in MOST and have[q.mat] > MOST[q.mat] else q)
    return out


def group(name, out, log=print):
    """One file: the people of FILES[name] on the skeleton of the first of them who wears a skirt, or else the first. Everybody is moved onto it by the difference between the joints."""
    kinds = FILES[name]; sex = name[7]; skirts = [k for k in kinds if P.CAST[k]["outfit"] == "uniform" and sex == "f"]; hangs = lambda k: sex == "m" or P.CAST[k]["hair"] not in ("bun", "lowbun"); first = ([k for k in skirts or kinds if hangs(k)] or kinds)[0]; ref = None; g = Glb(); prims = {}; hair = None
    for k in (first, *(q for q in kinds if q != first)):
        t = time.time(); w = Web(k, HEIGHT[sex], skirt=bool(skirts), hair=sex == "f", log=log).make(); w.parts = lean(w)
        if ref is None: ref = w; g.rest_ = w.rest; g.skeleton(name, w.bones, w.rest); hair = g.material("HAIR", w.images["HAIR"], rough=.46, hair=True); own = items(w)
        shift = np.array([ref.rest[b] - w.rest[b] if not b.startswith(("skirt", "hair")) else ref.rest["hips" if b[0] == "s" else "head"] - w.rest["hips" if b[0] == "s" else "head"] for b in ref.bones]); near_ = w.parts; w.parts = [faced(q) for q in w.throat(H.web(w, far=True))]; w.covered(); head, w.parts = w.parts, near_; far = distant(w, w.parts); far += [thinned(q, 40) for q in numbered(w, far, .010)] + head; w.parts = w.parts + numbered(w, w.parts, .0035)
        for q in head: q.w = w.rounded(q.w)
        for q in {id(q): q for q in (*w.parts, *far)}.values(): q.v = q.v + q.w @ shift
        parts, im, relief = packed(w.parts, w.images, k); mat = g.material(f"BODY_{k}", im, relief, .78); fp, _, _ = packed(far, {}, k); h = w.own_height / HEIGHT[sex]; ex = dict(height=w.own_height, scale=round(h, 4)); ex |= dict(number=w.c["number"], numbers=dict(columns=NUMBERS[0], rows=NUMBERS[1], box=[round(z / 1024, 6) for z in ATLAS["NUMBER"]])) if w.c["outfit"] == "jersey" else {}; prims[k] = ([g.primitive([q for q in parts if q.mat == "BODY"], mat), *([g.primitive([q for q in parts if q.mat == "HAIR"], hair)] if any(q.mat == "HAIR" for q in parts) else [])], [g.primitive(fp, mat)], ex)
        if k == first: extra = {n: g.primitive(packed(v, {})[0], mat) for n, v in own.items()}
        log(f"[{k}] {sum(len(q.T) for q in parts)} triangles, far {sum(len(q.T) for q in fp)}, {time.time() - t:.0f} s")
        if "NEU_KEEP" in os.environ: im.save(os.path.join(os.environ["NEU_KEEP"], f"{k}.png"))
    tops = []
    for k in kinds: a, b, ex = prims[k]; tops += [g.node(f"Crowd_{k}", a, ex), g.node(f"Far_{k}", b, ex)]
    tops += [g.node(n, [q]) for n, q in extra.items()]
    for n, (fr, rate) in ref.clips().items(): g.clip(n, fr, rate, ref.bones)
    g.write(os.path.join(out, name + ".glb"), name, tops)


def visitor(sex, out):
    """student_f.glb and student_m.glb: the visitor's own characters, finer, with every finger."""
    k = sex + "1"; w = Web(k, HEIGHT[sex], dense=1.0, few=False, skirt=sex == "f", hair=sex == "f").make(); g = Glb(); g.rest_ = w.rest; g.skeleton("Student", w.bones, w.rest); order = []; prims = []
    look = {"SKIN": (.52, False), "SKIN_BODY": (.56, False), "CARD": (.25, True), "CLOTH": (.80, True), "HAIR": (.46, True)}
    for m, (r, two) in look.items():
        q = [q for q in w.parts if q.mat == m]
        if q: im = w.images[m]; im = im if m == "HAIR" else im.convert("RGB"); prims.append(g.primitive(q, g.material(m, im.resize((min(im.width, 1024), min(im.height, 1024)), Image.LANCZOS), w.images.get(m + "_N"), r, m == "HAIR", two)))
    rest = [Part("BODY", q.v, q.T, None, q.w, q.n, q.col) for q in w.parts if q.mat not in (*look, "LANYARD")]; prims.append(g.primitive(rest, g.material("TRIM", None, None, .55)))
    if any(q.mat == "LANYARD" for q in w.parts): q = [Part("L", q.v, q.T, np.stack([1 - (q.uv[..., 0] - q.uv[..., 0].min()) / RIBBON, q.uv[..., 1]], 2), q.w, q.n, q.col) for q in w.parts if q.mat == "LANYARD"]; r = Image.open(S.lanyard_picture(k)).convert("RGB"); t = Image.new("RGB", (r.width * 3, r.height)); [t.paste(r, (r.width * k, 0)) for k in range(3)]; prims.append(g.primitive(q, g.material("LANYARD", t.resize((1024, 48), Image.LANCZOS), None, .6)))
    top = g.node("Student_Mesh", prims)
    for n, (fr, rate) in w.clips(True).items(): g.clip(n, fr, rate, w.bones)
    g.write(os.path.join(out, f"student_{sex}.glb"), "Student", [top])


def main(which=()):
    out = os.environ.get("NEU_WEB_OUT", OUT); os.makedirs(out, exist_ok=True)
    for s in which or ("f", "m", *FILES): visitor(s, out) if s in ("f", "m") else group(s, out)

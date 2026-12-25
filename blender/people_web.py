"""The same students for the web page: few triangles, folds and pores in normal maps, one skeleton with looping clips.

The coarse garments are sewn from the same flat patterns as the fine ones, so both share the pattern as their texture space and the folds
of the draped cloth are baked point by point without casting rays. Called by people.py --web.
"""
import json
import math
import os
import struct
import tempfile
import time
from functools import partial

import bpy
import numpy as np
import scipy.sparse as sp
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.sparse.csgraph import connected_components

import people as P
import people_body as B
import people_cloth as K
import people_look as L
import people_scene as S
from people_body import C, Poser, Run, Sn, V, Walk, n_, rot, ss, standing
from people_cloth import njit

OUT = os.path.join(os.path.dirname(P.HERE), "public", "models")
FPS = 30

# bones of the page's skeleton: name -> (MakeHuman bone that turns it, parent, MakeHuman bones whose skin it takes)
def skeleton():
    b = {"hips": ("root", None, ("root", "pelvis", "spine05")), "spine": ("spine03", "hips", ("spine04", "spine03")), "chest": ("spine01", "spine", ("spine02", "spine01", "breast")), "neck": ("neck02", "chest", ("neck",)), "head": ("head", "neck", ("head", "jaw", "special", "oculi", "oris", "levator", "temporalis", "risorius", "tongue", "eye", "orbicularis04"))}
    for s in "LR":
        q = lambda *n: tuple(f"{x}.{s}" for x in n); b |= {f"eyelid_{s}": (f"head", "head", q("orbicularis03")), f"shoulder_{s}": (f"shoulder01.{s}", "chest", q("clavicle", "shoulder01")), f"upperArm_{s}": (f"upperarm02.{s}", f"shoulder_{s}", q("upperarm01", "upperarm02")), f"foreArm_{s}": (f"lowerarm01.{s}", f"upperArm_{s}", q("lowerarm01")), f"foreArmTwist_{s}": (f"lowerarm02.{s}", f"foreArm_{s}", q("lowerarm02")), f"hand_{s}": (f"wrist.{s}", f"foreArm_{s}", q("wrist", "metacarpal1", "metacarpal2", "metacarpal3", "metacarpal4"))}
        for i, n in enumerate(("thumb", "index", "middle", "ring", "pinky")): b |= {f"{n}{j}_{s}": (f"finger{i + 1}-{j}.{s}", f"hand_{s}" if j == 1 else f"{n}{j - 1}_{s}", q(f"finger{i + 1}-{j}")) for j in (1, 2, 3)}
        b |= {f"thigh_{s}": (f"upperleg02.{s}", "hips", q("upperleg01", "upperleg02")), f"shin_{s}": (f"lowerleg01.{s}", f"thigh_{s}", q("lowerleg01", "lowerleg02")), f"foot_{s}": (f"foot.{s}", f"shin_{s}", q("foot")), f"toe_{s}": (f"toe2-1.{s}", f"foot_{s}", q(*(f"toe{i}-{j}" for i in range(1, 6) for j in (1, 2, 3))))}
    return b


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


def spread(a, hit, r=6):
    """Grows colours past the edges of the islands so that small mip levels do not pick up the background."""
    a = a.copy(); m = hit.copy()
    for _ in range(r):
        s = np.zeros_like(a); c = np.zeros(m.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): q = np.roll(m, (dy, dx), (0, 1)); s += np.roll(a, (dy, dx), (0, 1)) * q[..., None]; c += q
        n = ~m & (c > 0); a[n] = s[n] / c[n][:, None]; m |= n
    return a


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
    def __init__(s, kind, height=None, dense=1.0, tex=1024, log=print):
        c = P.CAST[kind]; s.kind, s.c, s.dense, s.tex, s.log = kind, c, dense, tex, log
        if height: c["height"] = height
        s.F = c["sex"] == "f"; D = s.D = P.dress(kind); p = s.p = D.p; r = p.rig; s.bones = skeleton(); s.ix = {n: i for i, n in enumerate(s.bones)}
        own = {}                                            # MakeHuman bone -> page bone
        for n, (_, _, pre) in s.bones.items():
            for b in r.order:
                if b.startswith(pre) and not any(b.startswith(q) and len(q) > max(len(x) for x in pre if b.startswith(x)) for m, (_, _, o) in s.bones.items() if m != n for q in o): own[b] = n
        s.own = np.array([s.ix[own.get(b, "head")] for b in r.order]); D.to_pose(s.bind(), 60, 60); s.G = D.G; s.m = P.Moment(D, D.G, D.C.x.copy(), {}, 0.0); s.parts = []; s.images = {}; s.extra = {}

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
        if D.g[name]["kind"] == "shirt":                    # the hem hangs from the hips, legs only brush it; the collar does not follow the neck far
            for sd in "LR": q = w[:, ix[f"thigh_{sd}"]] * .35; w[:, ix[f"thigh_{sd}"]] -= q; w[:, ix["hips"]] += q
            q = (w[:, ix["neck"]] + w[:, ix["head"]]) * .7; w[:, ix["neck"]] *= .3; w[:, ix["head"]] = 0; w[:, ix["chest"]] += q
        T = D.g[name]["T"]; e = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]; e = np.r_[e, e[:, ::-1]]; A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(x), len(x))); A.data[:] = 1; A = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
        for _ in range(12): w = .5 * w + .5 * (A @ w)
        return w / w.sum(1, keepdims=True)

    # ---- skin
    def skin(s):
        D, p, m = s.D, s.p, s.m; F = s.F; f = p.shown((.150 if F else .135) + (.035 if s.dense < .6 else 0), .050 if F else .115, (p.rig.bn["lowerleg01.L"][0][2] - .012) if F else None); q, uq = p.q[f], p.quv[f]
        if D.hide is not None: k = ~D.hide[q].all(1); q, uq = q[k], uq[k]
        uv = p.B.uv; hd = (p.part["head"] | p.part["neck"])[q].any(1) | (p.v[q][:, :, 2].min(1) > p.rig.bn["neck01"][0][2] - .14); Z = P.zones(D); E = D.scalp.E; W = s.body_w(); src = np.asarray(Image.open(S.skin_picture(p.sex)).convert("RGB"), np.float32) / 255; N = src.shape[0]
        ref = np.median(unlin(src[900:1020, 1560:1640].reshape(-1, 3)), 0); gain = L.lin(s.c["tone"]) / ref; lips = L.lin(s.c.get("lips", "#9c5049")); mk = s.c.get("makeup", 0)
        e = np.r_[p.q[:, [0, 1]], p.q[:, [1, 2]], p.q[:, [2, 3]], p.q[:, [3, 0]]]; e = np.r_[e, e[:, ::-1]]; A_ = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(p.v),) * 2); A_ = sp.diags(1 / np.maximum(np.asarray(A_.sum(1)).ravel(), 1)) @ A_; nv = K.vnormals(p.v, tris(p.q)[0]); sm = p.v; hol = []
        for k in range(1, 31):                              # how hollow each place is, finely and broadly: corners of eyes, nose and mouth are darker and redder
            sm = A_ @ sm
            if k in (4, 30): hol.append(((sm - p.v) * nv).sum(1) / (.0014 if k == 4 else .0060))
        Z = np.c_[Z[:, :3], np.clip(hol[0], -1, 1), np.clip(hol[1], -1, 1)]
        for nm, sel, size in (("SKIN", hd, s.tex * 2), ("SKIN_BODY", ~hd, s.tex)):
            Q, U = q[sel], uv[uq[sel]]; T, _ = tris(Q); TU = quad_uv(U)
            if nm == "SKIN": lo, hi = TU.reshape(-1, 2).min(0) - .004, TU.reshape(-1, 2).max(0) + .004; side = (hi - lo).max(); TU = (TU - lo) / side
            else: lo, side = np.zeros(2), 1.0
            val, hit = fill(TU, np.concatenate([np.repeat((p.v - E)[T].reshape(-1, 3), 1, 0).reshape(-1, 3, 3), Z[T]], 2), (size, size)); yy, xx = np.mgrid[0:size, 0:size]; u = lo[0] + (xx + .5) / size * side; v = lo[1] + (1 - (yy + .5) / size) * side; im = Image.fromarray((src * 255).astype(np.uint8)); x0, y0, w = lo[0] * N, (1 - lo[1] - side) * N, side * N; a = unlin(np.asarray(im.transform((size, size), Image.EXTENT, (x0, y0, x0 + w, y0 + w), Image.BICUBIC), float) / 255); pos, oil, lip, sc = val[..., :3], val[..., 3:4], val[..., 4:5], val[..., 5:6]
            n0, n1, n2 = noise(pos, 38, 4, 2)[..., None], noise(pos, 190, 1)[..., None], noise(pos, 900, 2, 2)[..., None]; c = a * gain * (1 + n0 * V(.030, .055, .060) + n1 * V(.050, .075, .085) + n2 * V(.045, .055, .060)); fine_, broad = val[..., 6:7], val[..., 7:8]
            c = c * (1 - np.clip(fine_, 0, 1) * V(.20, .30, .32) - np.clip(broad, 0, 1) * V(.10, .16, .17) + np.clip(-fine_, 0, 1) * .05)
            if nm == "SKIN": d = pos; g_ = np.exp(-((np.abs(d[..., 0]) - .036) / .017) ** 2 - ((d[..., 2] + .036) / .016) ** 2) * (d[..., 1] < .03) + .7 * np.exp(-(d[..., 0] / .010) ** 2 - ((d[..., 2] + .036) / .010) ** 2) * (d[..., 1] < -.01); c = c * (1 + g_[..., None] * (.5 + mk) * V(.030, -.065, -.055))          # a little blood in cheeks and nose
            k = lip * (.30 + .45 * mk); c = c * (1 - k) + lips * k; c = c * .90 + .10 * (c @ V(.25, .65, .10))[..., None]; c = c * (1 - .55 * sc) + c.mean(2, keepdims=True) * V(.95, .97, 1.0) * .55 * sc; stub = np.clip(sc * (1 + .5 * noise(pos, 1500, 5, 2)[..., None]), 0, 1); c = c * (1 - stub) + V(.013, .010, .009) * stub
            if nm == "SKIN": c = s.paint_brows(c, T, TU, size)
            c = spread(srgb(c), hit); s.images[nm] = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8))
            if nm == "SKIN": h = noise(pos, 520, 7, 3) * .00010 + np.abs(noise(pos, 1000, 8, 2)) * .00006 * (1 + oil[..., 0]) + sc[..., 0] * noise(pos, 1300, 9, 1) * .00012; s.images[nm + "_N"] = Image.fromarray(((normals_from(np.where(hit, h, 0), side * 1.35 / size) * .5 + .5) * 255).astype(np.uint8))
            us, inv = np.unique(T, return_inverse=True); x = m.v[us].copy()
            if s.dense < .6 and nm == "SKIN_BODY":
                for sd in "LR": a0, a1 = (p.rig.at(m.G, f"{n}.{sd}") for n in ("upperarm01", "lowerarm01")); u = (a1 - a0) / np.linalg.norm(a1 - a0); t = (x - a0) @ u; ax_ = a0 + t[:, None] * u; k = (np.linalg.norm(x - ax_, axis=1) < .09) & (t > 0); x = np.where(k[:, None], x + (ax_ - x) * (.24 * (1 - ss(D.g["blouse" if F else "shirt"]["info"]["sleeve"] - .035, D.g["blouse" if F else "shirt"]["info"]["sleeve"] + .005, t)))[:, None], x)
            s.parts.append(Part(nm, x, inv.reshape(-1, 3), TU, W[us]))

    def paint_brows(s, c, T, TU, size):
        """Draws every brow hair into the skin picture."""
        p = s.p; rng = np.random.default_rng(s.c["seed"] + 5); v, f, r = L.brows(p, s.D.scalp, s.c["brow"], rng, n=330 if s.F else 480, long=.0066 if s.F else .0078); v = v.reshape(-1, 4, 2, 3).mean(2); t, b = K.nearest_on(v.reshape(-1, 3), p.v, T, .03); k = 4; u = (TU[t] * b[:, :, None]).sum(1).reshape(-1, 4, 2); lay = Image.new("L", (size * k // 2, size * k // 2), 0); d = ImageDraw.Draw(lay); q = size * k / 2
        for a in u:
            if np.ptp(a, 0).max() < .05: d.line([(float(x) * q, (1 - float(y)) * q) for x, y in a], fill=235, width=2)
        a = np.asarray(lay.resize((size, size), Image.LANCZOS), float)[..., None] / 255 * (.80 if s.F else .92); return c * (1 - a) + V(.018, .013, .010) * a

    # ---- clothes
    def coarse(s, name):
        """The same garment cut again with long stitches, laid on the fine one."""
        g = s.D.g[name]; h = (.019 if g["kind"] == "shirt" else .024) / math.sqrt(s.dense)
        if g["kind"] == "skirt": return s.apron(g)
        f = g["again"](h); T, w = np.zeros((len(f["x"]), 3), int), np.zeros((len(f["x"]), 3))
        for k, n in enumerate(f["names"]): j = np.where(f["panel"] == k)[0]; T[j], w[j] = L.on_pattern(g, n, f["uv"][j])
        return None, f["T"], f["rest"], f["tp"], (T, w)

    def apron(s, g):
        """Skirt of the page: the outline of the draped cloth as a smooth A-line with shallow box pleats. Nothing lies on anything else, so nothing can cut through it. Returns points, triangles, flat pattern, panel and how deep each corner lies."""
        i = g["info"]; x = s.m.cloth["skirt"].reshape(i["rows"], i["cols"], 3); fine = s.dense >= .6; nz = 15 if fine else 8; f = np.linspace(0, 1, nz); z0, z1 = x[0][:, 2].mean(), np.median(x[-1][:, 2]); zs = z0 + (z1 - z0) * f; rf = np.linspace(0, 1, i["rows"]); ctr = np.stack([np.interp(f, rf, np.poly1d(np.polyfit(rf, x[:, :, k].mean(1), 2))(rf)) for k in (0, 1)], 1)
        n = 8; share, deep = (np.array([0, .04, .30, .56, .60, .655, .69, .80, .91, .945]), np.array([0, 0, 0, 0, 0, 1, 1, 1, 1, 1.])) if fine else (np.array([0, .30, .60, .66, .94]), np.array([0, 0, 0, 1, 1.])); th = ((np.arange(n)[:, None] + share[None] - .30) * 2 * np.pi / n).ravel(); dp = np.tile(deep, n); four = lambda t: np.stack([np.ones(len(t))] + [q(k * t) for k in (1, 2, 3) for q in (np.cos, np.sin)], 1); X = np.zeros((nz, len(th), 3)); co = []
        for z, c in zip(zs, ctr):                           # outermost cloth in every direction, as a round and even curve
            q = x.reshape(-1, 3); q = q[np.abs(q[:, 2] - z) < .014]; q = q if len(q) > 200 else x.reshape(-1, 3)[np.argsort(np.abs(x.reshape(-1, 3)[:, 2] - z))[:600]]; t = np.arctan2(q[:, 0] - c[0], -(q[:, 1] - c[1])); r = np.hypot(q[:, 0] - c[0], q[:, 1] - c[1]); g_ = np.linspace(-np.pi, np.pi, 72, endpoint=False); R = np.array([np.percentile(r[np.abs((t - a + np.pi) % (2 * np.pi) - np.pi) < .22], 80) if (np.abs((t - a + np.pi) % (2 * np.pi) - np.pi) < .22).any() else np.nan for a in g_]); k = ~np.isnan(R); co.append(np.linalg.lstsq(four(g_[k]), R[k], rcond=None)[0])
        co = np.array(co); co = np.stack([np.poly1d(np.polyfit(f, co[:, k], 3))(f) for k in range(co.shape[1])], 1)
        for j in range(nz): r = four(th) @ co[j] + .004 + .010 * f[j] ** 1.5 - dp * (.003 + .017 * f[j] ** .8); X[j] = np.stack([ctr[j, 0] + r * np.sin(th), ctr[j, 1] - r * np.cos(th), np.full(len(th), zs[j])], 1)
        m = len(th); e = np.linalg.norm(np.roll(X[-1], -1, 0) - X[-1], axis=1); U = np.r_[0, np.cumsum(e)]; I = np.arange(nz * m).reshape(nz, m); q, uq, dq = [], [], []
        for a in range(nz - 1):
            for b in range(m): c = (b + 1) % m; q.append((I[a, b], I[a + 1, b], I[a + 1, c], I[a, c])); ya, yb = -i["long"] * f[a], -i["long"] * f[a + 1]; uq.append([(U[b], ya), (U[b], yb), (U[b + 1], yb), (U[b + 1], ya)]); dq.append([dp[b] * f[a], dp[b] * f[a + 1], dp[c] * f[a + 1], dp[c] * f[a]])
        T, _ = tris(np.array(q)); return X.reshape(-1, 3), T, quad_uv(np.array(uq)), np.zeros(len(T), int), quad_uv(np.array(dq)[..., None])

    def clothes(s):
        """Packs all panels into one picture, bakes folds, seams, buttons and stripes, and adds the coarse garments."""
        D, m = s.D, s.m; size = s.tex * 2 if s.dense >= .6 else s.tex; low = {n: s.coarse(n) for n in D.g}; rects = []
        for n, g in D.g.items():
            for k in np.unique(low[n][3]): u = low[n][2][low[n][3] == k].reshape(-1, 2); rects.append([n, int(k), u.min(0), np.ptp(u, axis=0)])
        def pack(ppm):
            x = y = shelf = 6; out = []
            for r in sorted(rects, key=lambda r: -r[3][1]):
                w, h = r[3] * ppm + 10
                if x + w > size - 6: x, y, shelf = 6, y + shelf, 0
                if y + h > size - 6 or x + w > size - 6: return None
                out.append((r[0], r[1], r[2], x, y)); x += w; shelf = max(shelf, h)
            return out
        ppm = size / .5
        while not (place := pack(ppm)): ppm *= .985
        at = {(n, k): (lo, x, y) for n, k, lo, x, y in place}; s.log(f"  cloth picture: {ppm / 1000:.2f} pixels a millimetre")
        def atlas(n, tp, u):
            o = np.empty_like(u)
            for k in np.unique(tp): lo, x, y = at[(n, int(k))]; h = next(r[3][1] for r in rects if r[0] == n and r[1] == k); q = tp == k; o[q, :, 0] = (u[q, :, 0] - lo[0]) * ppm + x + 5; o[q, :, 1] = size - ((lo[1] + h - u[q, :, 1]) * ppm + y + 5)
            return o / size
        nrm = np.zeros((size, size, 3)); nrm[..., 2] = 1; col = np.zeros((size, size, 3)); mask = np.zeros((size, size), bool); Whole = {}
        for n, g in D.g.items():
            fx = m.cloth[n]; fn = m.normal(n); flat = g["kind"] == "skirt"
            if flat: X, T, rest, tp, sunk = low[n]; Nl = K.vnormals(X, T); w = np.zeros((len(X), len(s.bones)))          # its bones are set in make()
            else: _, T, rest, tp, (Bt, Bw) = low[n]; X = (fx[Bt] * Bw[:, :, None]).sum(1); X = X + K.vnormals(X, T) * .0008
            if not flat and n == "shirt":                   # the folded collar covers its seam at the back, which long stitches would leave open
                c_ = tp == g["names"].index("collar"); q = np.full((len(X), 2), -9.); q[T[c_]] = rest[c_]; k = ss(g["info"]["hc"] - .020, g["info"]["hc"] - .008, q[:, 1]) * ss(.150, .110, np.abs(q[:, 0])); o_ = (X - np.median(X[q[:, 1] > -1], 0)) * V(1, 1, 0); X = X + k[:, None] * (V(0, 0, -.009) + .0022 * o_ / (np.linalg.norm(o_, axis=1, keepdims=True) + 1e-9))
            if not flat: Nl = K.vnormals(X, T); W = s.cloth_w(n); w = (W[Bt] * Bw[:, :, None]).sum(1)
            AU = atlas(n, tp, rest); s.parts.append(Part("CLOTH", X, T, AU, w, Nl)); Whole[n] = (X, T, w)
            # folds of the fine surface in the same picture
            e1, e2 = X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]; d1, d2 = rest[:, 1] - rest[:, 0], rest[:, 2] - rest[:, 0]; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; tu = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; val = np.concatenate([Nl[T], np.repeat(tu[:, None], 3, 1), rest, X[T]], 2); a, hit = fill(AU, val, (size, size))
            if flat: hi = a[..., :3]
            else: hv, hh = fill(atlas(n, g["tp"], g["rest"]), fn[g["T"]], (size, size)); hi = np.where(hh[..., None], hv, a[..., :3])
            N = a[..., :3]; N = N / (np.linalg.norm(N, axis=2, keepdims=True) + 1e-9); hi = hi / (np.linalg.norm(hi, axis=2, keepdims=True) + 1e-9); t = a[..., 3:6]; t = t - (t * N).sum(2, keepdims=True) * N; t /= np.linalg.norm(t, axis=2, keepdims=True) + 1e-9; bt = np.cross(N, t); sgn = np.sign((bt[hit] * 1).sum()) or 1
            tn = np.stack([(hi * t).sum(2), (hi * bt).sum(2), np.maximum((hi * N).sum(2), .05)], 2); inn = np.sign(det).mean() > 0
            if not inn: tn[..., 1] *= 1
            pid, _ = fill(AU, np.repeat(tp[:, None, None], 3, 1).astype(float), (size, size)); c, ht = s.finish(n, g, a[..., 6:8], np.round(pid[..., 0]).astype(int), hit, ppm); dn = normals_from(ht, 1 / ppm); tn = np.stack([tn[..., 0] / tn[..., 2] + dn[..., 0] / dn[..., 2], tn[..., 1] / tn[..., 2] + dn[..., 1] / dn[..., 2], np.ones(tn.shape[:2])], 2); tn /= np.linalg.norm(tn, axis=2, keepdims=True); ao = 1 - .62 * np.clip(fill(AU, sunk, (size, size))[0][..., 0], 0, 1) if flat else s.shade(n, a[..., 8:11], hi, hit); nrm[hit] = tn[hit]; col[hit] = (c * ao[..., None])[hit]; mask |= hit
        top = next(n for n in Whole if D.g[n]["kind"] == "shirt"); hem = np.percentile(Whole[top][0][:, 2], 3)
        for q in s.parts:
            if q.mat == "CLOTH" and q.v is Whole[top][0]:   # and the hem stands off a little from what moves under it
                k = ss(hem + .16, hem, q.v[:, 2])[:, None]; c_ = np.median(q.v[q.v[:, 2] < hem + .03], 0); d = (q.v - c_) * V(1, 1, 0); q.v += d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9) * .007 * k
            elif q.mat == "CLOTH": k = q.v[q.T][:, :, 2].min(1) < hem + .055; q.T, q.uv = q.T[k], q.uv[k]
        s.images["CLOTH"] = Image.fromarray((np.clip(spread(srgb(col), mask, 8), 0, 1) * 255).astype(np.uint8)).resize((size // 2, size // 2), Image.LANCZOS) if s.dense >= .6 else Image.fromarray((np.clip(spread(srgb(col), mask, 6), 0, 1) * 255).astype(np.uint8)); s.images["CLOTH_N"] = Image.fromarray(((spread(nrm, mask, 6) * .5 + .5) * 255).clip(0, 255).astype(np.uint8)); s.low = Whole

    def shade(s, name, pos, nor, hit):
        """Soft shade where cloth faces the body or other cloth closely: under the arms, below the collar, inside pleats."""
        D, m = s.D, s.m; pts = np.concatenate([m.cloth[n] for n in D.g] + [m.v[np.unique(s.p.q)]]); tree = K.cKDTree(pts); out = np.ones(hit.shape); i = np.where(hit.ravel())[0]; j = i[::1]; st = max(1, len(j) // 60000); k = j[::st]; P_ = pos.reshape(-1, 3)[k]; N = nor.reshape(-1, 3)[k]; o = np.zeros(len(k))
        for d, w in ((.012, .30), (.03, .35), (.065, .30)): r, _ = tree.query(P_ + N * d); o += w * np.clip(1 - r / d, 0, 1)
        g = np.zeros(hit.size); q = np.zeros(hit.size); g[k] = o; q[k] = 1; f = lambda x: gaussian_filter(x.reshape(hit.shape), max(1.5, math.sqrt(st))); return np.where(hit, 1 - .75 * f(g) / np.maximum(f(q), 1e-6), out)

    def finish(s, name, g, uv, pid, hit, ppm):
        """Colour and fine relief that the pattern carries: hems, seams, stripes, front band, pocket, buttons."""
        import shapely
        W = S.COLOURS; shape = hit.shape; base = {"shirt": W["white"], "trousers": W["trousers"], "skirt": W["skirt"]}[g["kind"]]; col = np.ones((*shape, 3)) * L.lin(base); h = np.zeros(shape); q3 = np.dstack([uv, pid * 3.1]); on = q3[hit]; col[hit] *= (1 + .035 * noise(on, 55, 1, 3))[:, None]; h[hit] = noise(on * V(1, .42, 1), 16, 2, 3) * (.0016 if g["kind"] == "shirt" else .0010) + noise(on * V(1, .5, 1), 62, 3, 3) * .00035 + noise(on, 700, 4, 1) * .00003; nv = L.lin(W["navy"]); step = lambda a, b, x: ss(a, b, x)
        for k, n in enumerate(g["names"]):
            m = hit & (pid == k)
            if not m.any(): continue
            x, y = uv[m].T; E = g["outline"][n]; pt = shapely.points(np.stack([x, y], 1)); dist = lambda L_: shapely.distance(shapely.MultiLineString([shapely.LineString(c) for c in L_]), pt) if L_ else np.full(len(x), 1.); hem = dist([c for e, c in E.items() if "hem" in e or (n == "collar" and e.startswith(("outer", "end")))]) if n != "skirt" else y + g["info"]["long"]; sewn = {q for a in g["seams"] for q in a}; seam = dist([c for e, c in E.items() if (n, e) in sewn and e != "cf"]); st = .005 if n == "collar" else .021; line = np.exp(-((hem - st) / .0011) ** 2); gr = np.exp(-(seam / .0011) ** 2); pk = np.exp(-np.minimum(seam, np.abs(hem - st)) / .009); hh = h[m] - .0004 * line - .0006 * gr + noise(q3[m], 150, 6, 1) * .0007 * pk; c = col[m] * (1 - .22 * np.maximum(line, gr))[:, None]
            def band(a, b): nonlocal c; t = (step(a - .0006, a + .0006, hem) * step(b + .0006, b - .0006, hem))[:, None]; c = c * (1 - t) + nv * t
            if name == "blouse": (band(-.01, .0165), band(.0245, .0300)) if n.startswith("sleeve") else band(.020, .0265) if n != "collar" else None
            if name == "shirt" and n.startswith("front"):
                i = g["info"]; top = -i["neck_d"] - i["slit"] + .006; f = np.abs(x); edge = np.exp(-((f - .0155) / .0010) ** 2) * (y < top); hh = hh + .0009 * step(.0165, .0150, f) * (y < top); c = c * (1 - .18 * edge)[:, None]; bx = .0004
                for b in range(6): d = np.hypot(f - bx, y - (top - .012 - b * .088)); hh = hh + .0016 * step(.0058, .0046, d) - .0008 * step(.0036, .0028, d); r_ = np.exp(-((d - .0056) / .0008) ** 2); c = c * (1 - .40 * r_)[:, None]
                if n == "front_L": x0, y0, w, hp = .040, -.190, .105, .125; dx = np.maximum(np.abs(x - x0 - w / 2) - w / 2, 0); dy = np.maximum(np.abs(y - y0 + hp / 2) - hp / 2, 0); ins = np.minimum(w / 2 - np.abs(x - x0 - w / 2), hp / 2 - np.abs(y - y0 + hp / 2)); hh = hh + .0009 * step(-.0006, .0008, ins); e = np.exp(-(ins / .0010) ** 2); c = c * (1 - .22 * e)[:, None]; t = (step(.0030, .0022, np.abs(y - y0 + .0010)) * (np.abs(x - x0 - w / 2) < w / 2))[:, None]; c = c * (1 - t) + nv * t
            if name == "trousers": cr = np.exp(-(x / .0022) ** 2) * (y < g["info"]["rise"] - .10); hh = hh + .0010 * np.exp(-(np.abs(x) / .006)) * (y < g["info"]["rise"] - .10)
            col[m] = c; h[m] = hh
        return col, h

    # ---- solid things
    def solid(s):
        D, p, m = s.D, s.p, s.m; T = L.Trim(); c = s.c; top = "blouse" if s.F else "shirt"; col = {}
        if s.F: L.blouse_trim(D, T)
        if c.get("card", True): L.lanyard(D, T, top)
        if c.get("watch", not s.F): L.watch(D, T)
        if "backpack" in c.get("carry", ()): L.backpack(D, T, top, c.get("bag", "bag_a"))
        paint = dict(tie=S.COLOURS["tie"], lanyard="#93a83a", steel="#b9bcc0", strap="#15120f", watch="#1a1d22", bag_a="#20242c", bag_b="#2f4058", bag_c="#5b2a31", bag_trim="#17181b", bag_black="#121214"); cl = np.concatenate([s.low[n][0] for n in s.low]); cw = np.concatenate([s.low[n][2] for n in s.low]); tree = K.cKDTree(cl)
        for mt, fn, f, uv in T.items:
            x = fn(m); q = np.asarray(f); t = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 0] != t[:, 2]) & (t[:, 1] != t[:, 2])]          # lids are fans of flat quads
            if mt in ("strap", "watch"): w = np.zeros((len(x), len(s.bones))); w[:, s.ix["foreArmTwist_L"]] = 1
            elif mt.startswith("bag"): w = np.zeros((len(x), len(s.bones))); w[:, s.ix["chest"]] = 1
            else:
                d, i = tree.query(x, 5); k = 1 / (d + .004) ** 2; w = (cw[i] * (k / k.sum(1, keepdims=True))[:, :, None]).sum(1)
                if mt in ("card", "steel"): w = np.tile(w.mean(0), (len(x), 1))
            s.parts.append(Part("CARD" if mt == "card" else "LEATHER" if mt in ("watch", "steel") else "TRIM", x, t, uv[t] if mt == "card" else None, w, col=L.lin("#ffffff") if mt == "card" else L.lin(paint[mt])))
        if c.get("glasses"):
            G_ = L.Trim(); L.glasses(D, G_)
            for mt, fn, f, _ in G_.items:
                if mt == "lens": continue
                x = fn(m); w = np.zeros((len(x), len(s.bones))); w[:, s.ix["head"]] = 1; s.parts.append(Part("LEATHER", x, np.r_[f[:, [0, 1, 2]], f[:, [0, 2, 3]]], None, w, col=L.lin(paint["strap"])))
        v, q, uv, uq, wi, ww = D.shoes; x = p.rig.skin(v, m.G, wi, ww); t = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; t = t[np.linalg.norm(np.cross(x[t[:, 1]] - x[t[:, 0]], x[t[:, 2]] - x[t[:, 0]]), axis=1) > 1e-10]; w = np.zeros((len(x), len(s.bones))); np.add.at(w, (np.repeat(np.arange(len(x)), wi.shape[1]), s.own[wi].ravel()), ww.ravel()); sock = ww[:, 2] > .5 if ww.shape[1] > 2 else np.zeros(len(x), bool); s.parts.append(Part("LEATHER", x, t, None, w, col=np.where(sock[:, None], L.lin("#1b1c20"), L.lin("#0d0c0c")))); s.images["CARD"] = Image.open(S.card_picture()).convert("RGB")
        if s.dense < .6: s.parts[-1] = s.thin(s.parts[-1], 700)

    def thin(s, part, n):
        """Quadric collapse for things whose outline matters more than their mesh."""
        me = bpy.data.meshes.new("t"); me.from_pydata(part.v.tolist(), [], part.T.tolist()); o = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(o); md = o.modifiers.new("d", "DECIMATE"); md.ratio = min(1, n / len(part.T)); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); v = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", v); t = np.empty(len(e.loop_triangles) * 3, int); e.loop_triangles.foreach_get("vertices", t); v = v.reshape(-1, 3); bpy.data.objects.remove(o); _, i = K.cKDTree(part.v).query(v); return Part(part.mat, v, t.reshape(-1, 3), None, part.w[i], part.n[i], part.col[i])

    # ---- head
    def eyes(s):
        p, m = s.p, s.m; r = p.rig; R = np.linalg.norm(p.v[np.unique(p.B.q[p.B.group("helper-l-eye")])] - p.v[p.B.joints["eye.L____head"]].mean(0), axis=1).mean() * .99; v, q, uv = L.eyeball(R, True, 21, 20) if s.dense >= .6 else L.eyeball(R, True, m=10, rings=(0, .16, .50, 1.0, 1.55)); keep = uv[q][:, :, 0].max(1) < .55; q = q[keep]; t = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; xy = np.stack([.5 + uv[:, 0] * .9 * np.cos(uv[:, 1] * 2 * np.pi), .5 + uv[:, 0] * .9 * np.sin(uv[:, 1] * 2 * np.pi)], 1); N = 256; yy, xx = np.mgrid[0:N, 0:N]; X, Y = (xx + .5) / N - .5, .5 - (yy + .5) / N; a = np.hypot(X, Y) / .9; th = np.arctan2(Y, X); q3 = np.dstack([np.cos(th) * 1.6, np.sin(th) * 1.6, a * 3]); fib = noise(q3, 9, 3, 4); ir = L.lin(s.c.get("iris", "#3a2115")) * (1 + .75 * fib[..., None]) * 1.25; ir = ir * (1 - .85 * ss(.118, .152, a))[..., None] * (1 + .5 * ss(-.2, -.9, np.sin(th)))[..., None]; ir = ir * ss(.050, .056, a)[..., None] + .0015; sc = V(.60, .555, .525) * (1 - ss(.24, .48, a)[..., None] * V(.20, .42, .46)) * (1 - .58 * ss(.03, .24, np.sin(th) * a)[..., None]); k = ss(.150, .168, a)[..., None]; c = ir * (1 - k) + sc * k; s.images["EYES"] = Image.fromarray((srgb(c) * 255).astype(np.uint8)); w = np.zeros((len(v), len(s.bones))); w[:, s.ix["head"]] = 1
        for sd, sg in (("L", 1), ("R", -1)): e = p.v[p.B.joints[f"eye.{sd}____head"]].mean(0); x = r.at(m.G, "head", e + v @ rot("z", -2.0 * sg).T); s.parts.append(Part("EYES", x, t, xy[t], w))

    def shell(s, sc, A, part):
        """Closed surface that follows long hair from the parting to its ends. A: hairs, measured from the point between the eyes. On the skull it lies a few millimetres over the scalp and both halves meet in one line, below it runs just inside
        the outermost hair. Returns points, normals, triangles and picture coordinates."""
        z0 = .030; c = V(part, sc.ear[1] + .010, 0); A = A - c; tip = np.percentile(A[:, -1, 2], 25); cyl = np.linspace(z0, tip, 15)[1:]; M = 49; q = sc.V - sc.E - c; k = (sc.inside(sc.V) > 0) & (np.abs(q[:, 0]) < .012) & (q[:, 1] < 0); front_ = np.arctan2(q[k][:, 2] - z0, np.hypot(q[k][:, 0], q[k][:, 1])).min() + .015; dome = np.radians([90, 78, 66, 55, 45, 36, 28, 14, 7, 0]); dome = np.sort(np.r_[dome, front_])[::-1]; nd = len(dome); el = np.r_[dome, 0 * cyl]; zc = np.r_[0 * dome, cyl]; n = len(el)
        B_ = np.concatenate([A[:, :-1] * (1 - t) + A[:, 1:] * t for t in np.linspace(0, 1, 6)[:-1]], 1).reshape(-1, 3); C_ = sc.V - sc.E - c; grown = sc.inside(sc.V) > 0; pol = lambda q: (np.arctan2(q[:, 0], q[:, 1]), np.arctan2(q[:, 2] - z0, np.hypot(q[:, 0], q[:, 1])), np.hypot(q[:, 0], q[:, 1])); tb, eb, rb = pol(B_); ts, es, rs = pol(C_); dz = abs(cyl[1] - cyl[0]); edge = np.zeros(n)
        for i in range(n):                                  # how far each row reaches to the front: the hairline on the skull, the outermost hair below it
            if i < nd: k = grown & (np.abs(es - el[i]) < .06); e = np.abs(ts[k]).max() if k.any() else np.pi; edge[i] = np.pi if e > 3.0 or el[i] >= front_ else e
            if i >= nd - 3: k = np.abs(B_[:, 2] - (zc[i] if i >= nd else z0)) < dz * .6; edge[i] = max(edge[i] if i < nd else 0, min(np.percentile(np.abs(tb[k]), 98.5), np.radians(125)))
        T_ = edge[:, None] * np.linspace(-1, 1, M)[None]; R, N_ = np.zeros((n, M)), np.ones((n, M)); unit = (C_ - V(0, 0, z0)) / np.linalg.norm(C_ - V(0, 0, z0), axis=1, keepdims=True); tree = K.cKDTree(unit); ln = np.linalg.norm(C_ - V(0, 0, z0), axis=1)
        for i in range(n):
            if i < nd: d = np.stack([math.cos(el[i]) * np.sin(T_[i]), math.cos(el[i]) * np.cos(T_[i]), np.full(M, math.sin(el[i]))], 1); _, j = tree.query(d, 5); r = ln[j].mean(1); side = np.abs(r * d[:, 0]); front = ss(1.75, 2.1, np.abs(T_[i])); R[i] = r + .0066 - .0050 * front * ss(.030, .0, side) + .0040 * ss(.70, .05, el[i]) * (1 - .8 * ss(.94, 1.0, np.abs(np.linspace(-1, 1, M))))
            else:
                k = np.abs(B_[:, 2] - zc[i]) < dz * .6; o = np.argsort(rb[k]); t, r = tb[k][o], rb[k][o]
                for j in range(M): w = np.exp(-(((t - T_[i, j] + np.pi) % (2 * np.pi) - np.pi) / .13) ** 2); cw = np.cumsum(w); N_[i, j] = cw[-1] / len(A); R[i, j] = r[min(np.searchsorted(cw, .70 * cw[-1]), len(r) - 1)] if cw[-1] > 1e-3 else 0
                if zc[i] > -.06: R[i] = np.maximum(R[i], (sc.ear[0] + .005) * ss(.75, .25, np.abs(np.abs(T_[i]) - np.pi / 2)))          # over the ears
        sure = ((N_ > .008) & (R > .02)) * 1.0; wide = lambda q: gaussian_filter(q, (1.0, 3.0), mode="nearest"); R = np.where(sure > 0, R, wide(R * sure) / np.maximum(wide(sure), 1e-6)); Rs = gaussian_filter(R, (.8, 1.1), mode="nearest"); R = np.where(np.arange(n)[:, None] < nd - 2, R, Rs); R[0] = R[0].mean()
        ok = N_ > .05; ok[:, 1:-1] &= (N_[:, 2:] > .03) & (N_[:, :-2] > .03); low = zc < -.055; ok[~low] = True; q = ok.copy(); q[:, 1:-1] &= ok[:, 2:] & ok[:, :-2]; ok = np.where(low[:, None], q, ok)          # closed down to the ear lobe; where hair parts at the shoulder its edge hides behind the cards
        x = np.stack([R * np.cos(el)[:, None] * np.sin(T_), R * np.cos(el)[:, None] * np.cos(T_), np.where(np.arange(n)[:, None] < nd, z0 + R * np.sin(el)[:, None], zc[:, None])], 2); I = np.arange(n * M).reshape(n, M); f_ = x + c; ok &= ~((np.abs(f_[..., 0]) < .058) & (f_[..., 1] < .016) & (f_[..., 2] < .040) & (f_[..., 2] > -.14)); keep = (ok[:-1, :-1] & ok[1:, :-1] & ok[1:, 1:] & ok[:-1, 1:]).ravel(); a, b, c_, d = (q.ravel()[keep] for q in (I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:])); T = np.r_[np.stack([a, b, c_], 1), np.stack([a, c_, d], 1)]; v = x.reshape(-1, 3) + c; nn = K.vnormals(v, T); out_ = (v - c) * V(1, 1, 0); nn = -nn if (nn * out_).sum() < 0 else nn; nn[:M] = V(0, 0, 1); nn = np.where(np.linalg.norm(nn, axis=1, keepdims=True) < .5, out_ / (np.linalg.norm(out_, axis=1, keepdims=True) + 1e-9), nn)
        l = np.r_[np.zeros((1, M)), np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=2), 0)]; l /= l[-1:].max(); p = np.arange(M) % 8; lane = np.where(p > 4, 8 - p, p) / 8 * 1.0; return v, nn, T, np.stack([np.broadcast_to(lane[None] * .996 + .002, l.shape), 1 - l * .97], 2).reshape(-1, 2)

    def hair(s):
        """Cards cut along the simulated or grown hairs, three layers deep, with strands painted on them."""
        D, p, m = s.D, s.p, s.m; rng = np.random.default_rng(3); G = m.G; hd = s.ix["head"]; a, R, h = p.rig.bn["head"][0], G[0][p.rig.ix["head"]], G[1][p.rig.ix["head"]]; go = lambda x: (x - a) @ R.T + h; sc = D.scalp; N = 1024 if s.dense >= .6 else 512; im = Image.new("RGBA", (N * 2, N * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); lanes = 8; q = N * 2
        def strand(x, w, g, ln, wob, width):
            ph = rng.random() * 6; pts = [(x(np.clip(t * wob + .012 * math.sin(ph + t * 7), -1, 1), t), q * t * ln) for t in np.linspace(0, 1, 14)]; c = (.0042 + .0125 * g ** 3 + .0030 * rng.random()) * (1 if s.F else 2.2); d.line(pts, fill=(int(255 * srgb(c)), int(255 * srgb(c * .78)), int(255 * srgb(c * .68)), 255), width=width)
        if s.F:                                             # women: lanes 0 to 3 are one closed sheet for the shell, 4 to 6 are locks that fray at both sides
            for k in range(1500): u = rng.random() * 4; strand(lambda o, t, u=u: q / lanes * np.clip(u + o, 0, 4), 0, rng.random(), 1 - .30 * rng.random() ** 2, rng.normal(0, .05), int(rng.choice([2, 3, 4])))
            for lane in (4, 5, 6):
                for k in range(170): u = np.clip(rng.normal(.5, .20), .02, .98); strand(lambda o, t, u=u, lane=lane: q / lanes * (lane + np.clip(u + o + (.5 - u) * .30 * t, .01, .99)), 0, rng.random(), 1 - .34 * rng.random() ** 2 - .30 * abs(u - .5), rng.normal(0, .07), int(rng.choice([2, 3])))
        else:
            for lane in range(7):
                for k in range(150 if lane < 4 else 76): u = rng.random(); strand(lambda o, t, u=u, lane=lane: q / lanes * (lane + .05 + .90 * np.clip(u + o + (.5 - u) * .22 * t * (lane >= 4), 0, 1)), 0, rng.random(), 1 - .32 * rng.random() ** 2 - .50 * abs(u - .5) * (lane >= 4), rng.normal(0, .035) * (1 if lane < 4 else 2.2), int(rng.choice([2, 3, 4])))
        x0 = q * 7 / lanes; w = q / lanes
        for k in range(64 if s.F else 40): u = .02 + .95 * rng.random(); e = (.30 + .34 * rng.random()) * (.55 + .45 * math.sin(math.pi * min(1, u * .8 + .12))) * (1 if s.F else .62); d.line([(x0 + w * (u + .05 * t * (1 if u > .4 else -1) + .03 * t * t), q * (1 - e * t)) for t in np.linspace(0, 1, 6)], fill=(20, 14, 12, 255) if s.F else (44, 31, 25, 255), width=1)
        im = im.resize((N, N), Image.LANCZOS); al = np.asarray(im, float); rgb, A = al[..., :3], al[..., 3]; f = lambda x: gaussian_filter(x, 5); back = np.stack([f(rgb[..., k] * (A / 255)) for k in range(3)], 2) / np.maximum(f(A / 255), .02)[..., None]; back = np.where(A[..., None] > 200, rgb, np.clip(back, 6, 60))
        if s.F: t = (np.arange(N) + .5) / N; A = A.copy(); A[:, :N // 2] = np.maximum(A[:, :N // 2], 255 * (1 - ss(.66, .80, t))[:, None])          # the sheet has no holes above its ends
        u = (np.arange(N) + .5) / N * lanes; f_ = ss(0, .06, u % 1) * ss(0, .06, 1 - u % 1); A = A * np.where((u < 4) & s.F | (u >= 7), 1, f_)[None]          # no row of dots along the edge of a card
        s.images["HAIR"] = Image.fromarray(np.dstack([back, A]).clip(0, 255).astype(np.uint8), "RGBA")
        def cards(Pt, Nm, width, lane, u=None, shade=None, wgt=None, tilt=0.0, flat=False):
            """Strips along Pt (n, k, 3) facing Nm; flat ones have two triangles a piece, others bulge in the middle."""
            n, k = Pt.shape[:2]; t = np.gradient(Pt, axis=1); t /= np.linalg.norm(t, axis=2, keepdims=True) + 1e-9; nn = Nm - (Nm * t).sum(2, keepdims=True) * t; nn /= np.linalg.norm(nn, axis=2, keepdims=True) + 1e-9; sd = np.cross(t, nn); an = tilt * np.ones(n) if np.ndim(tilt) == 0 else tilt; sd = sd * np.cos(an)[:, None, None] + nn * np.sin(an)[:, None, None]; w = np.asarray(width).reshape(n, -1, 1) * np.ones((n, k, 1)) / 2; j = 2 if flat else 3
            v = np.stack([Pt - sd * w, Pt + sd * w] if flat else [Pt - sd * w, Pt + nn * w * .22, Pt + sd * w], 2).reshape(-1, 3); i = (np.arange(n)[:, None] * k + np.arange(k - 1)[None]).ravel() * j; Q = np.concatenate([np.stack([i + e, i + e + 1, i + e + j + 1, i + e + j], 1) for e in range(j - 1)]); u = np.linspace(0, 1, k) if u is None else u; uu = np.stack([np.repeat((lane[:, None, None] + np.linspace(.02, .98, j)[None, None]) / lanes, k, 1), np.broadcast_to((1 - u)[None, :, None], (n, k, j))], 3).reshape(-1, 2); T = np.r_[Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]; sh = np.ones((n, k)) if shade is None else shade; c = np.repeat(sh.reshape(-1), j)[:, None] * np.ones(3); W = np.zeros((len(v), len(s.bones))); W[:, hd] = 1
            if wgt is not None: W = np.repeat(wgt.reshape(-1, wgt.shape[-1]), j, 0)
            nv = np.repeat((nn + t * .36 if s.F else nn * .75 + np.array([0, 0, .25])).reshape(-1, 3), j, 0); nv /= np.linalg.norm(nv, axis=1, keepdims=True); s.parts.append(Part("HAIR", v, T, uu[T], W, nv, c))          # leaning along the hair keeps hanging lengths dark and leaves one band of shine round the crown
        if s.F:
            # cards are spread like the hairs of the render: each is a mix of the simulated guides around its root
            st = s.c["hair"]; tie = L.STYLES[st].get("tie"); shp = D.hair["shape"]; X = (m.x[D.C.parts["hair"]].reshape(*shp, 3) - h) @ R; n = int((1250 if tie is None else 420) * (1 if s.dense >= .6 else .26)); sp = [0, .03, .065, .105, .15, .21, .29, .41, .57, .77, 1.0] if s.dense >= .6 else [0, .07, .16, .28, .50, 1.0]
            def along(A):                                   # points where the hair bends, few where it hangs straight
                l = np.r_["1,2", np.zeros((len(A), 1)), np.cumsum(np.linalg.norm(np.diff(A, axis=1), axis=2), 1)]; l /= l[:, -1:]; return np.stack([[np.interp(sp, l[k], A[k, :, d]) for d in range(3)] for k in range(len(A))]).transpose(0, 2, 1)
            if tie is None:
                i, w, o = L.strands_f(sc, st, D.guides, rng, 5000, spread=.0036, flyaway=0); X = L.clear_face(sc, X, a, L.STYLES[st]["part"]); A = L.mix(X, i, w, o); Sv, Sn_, Sf, Su = s.shell(sc, A + a - sc.E, L.STYLES[st]["part"]); C0 = sc.E - a          # everything below is measured from the point between the eyes
                fine = s.dense >= .6; n = 420 if fine else 90; q0 = A[:, 0] - C0; y0 = q0[:, 1]; line = np.abs(q0[:, 0] - L.STYLES[st]["part"] * ss(.16, .06, y0)); rim = sc.inside(A[:, 0] + a); pick = rng.choice(len(A), n, replace=False)
                for near_, key, lo, hi, cnt in ((line, y0, y0.min(), .13, 60), (rim, np.arctan2(q0[:, 0], -y0), -1.9, 1.9, 70)):          # the hair that starts closest to the line, station by station
                    st_ = np.linspace(lo, hi, max(cnt * (1 if fine else .25), 4).__int__()); w0 = (hi - lo) / len(st_)
                    for sg in ((1, -1) if near_ is line else (0,)): pick = np.r_[pick, [i_ for z in st_ for i_ in [int(np.argmin(near_ + 9 * (np.abs(key - z) > w0) + (9 * (np.sign(q0[:, 0] - L.STYLES[st]["part"] * ss(.16, .06, y0)) != sg) if sg else 0)))]]]
                A = along(A[np.unique(pick)]) - C0; A = A[~((np.abs(A[..., 0]) < .054) & (A[..., 1] < .012) & (A[..., 2] < .030) & (A[..., 2] > -.13) | (np.abs(A[..., 0]) < .060) & (A[..., 1] < .045) & (A[..., 2] < -.13)).any(1)]; lay = rng.integers(0, 3, len(A)); tr = K.cKDTree(Sv); _, j = tr.query(A.reshape(-1, 3), 3); q_ = Sv[j].mean(1); nn = Sn_[j].mean(1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); f = A.reshape(-1, 3); r_ = ((f - q_) * nn).sum(1).reshape(A.shape[:2]); ramp = np.interp(sp, [0, .03, .12], [.10, .45, 1])[None] * (.45 + .55 * ss(.075, .0, A[..., 2])); lift = (np.array([.0014, .0030, .0048])[lay][:, None] + .0010 * rng.random((len(A), 1))) * ramp; A = A + nn.reshape(A.shape) * (np.clip(r_, lift, lift + .0035 * ramp) - r_)[..., None]          # cards lie on the shell in three layers and rise out of it at their roots
                wd = ((.0150 + .0090 * rng.random(len(A))) * (1 if fine else 1.9))[:, None] * np.interp(sp, [0, .10, .7, 1], [.60, 1, 1, .85])[None]; nm = nn.reshape(A.shape) + rng.normal(0, .05, (len(A), 1, 3)); go2 = lambda x: go(x + C0 + a)
                cards(go2(A), nm @ R.T, wd, rng.integers(4, 7, len(A)).astype(float), u=np.array(sp), shade=np.array([.80, .92, 1.0])[lay][:, None] * np.interp(sp, [0, .1, 1], [.8, 1, 1])[None], wgt=s.hair_w(go2(A)), flat=True)
                w_ = s.hair_w(go2(Sv)[:, None])[:, 0]; ns = Sn_ - V(0, 0, 1) * .36 * ss(.06, -.02, Sv[:, 2:]); ns /= np.linalg.norm(ns, axis=1, keepdims=True); q = Part("HAIR", go2(Sv), Sf, Su[Sf], w_, ns @ R.T, col=np.full((len(Sv), 3), .72)); s.parts.append(q if fine else thinned(q, 760))
            else:
                T0 = sc.E + V(0, tie[0], tie[1]); f = (sc.inside(sc.V) > -.001)[sc.T].all(1); us, inv = np.unique(sc.T[f], return_inverse=True); cv = sc.V[us] + sc.N[us] * (.0008 + .0032 * ss(.0, .02, sc.inside(sc.V[us])))[:, None]; d = cv - T0; dist = np.linalg.norm(d, axis=1); an = np.arctan2(d[:, 0], d[:, 2]) / (2 * np.pi) + .5; tri = inv.reshape(-1, 3); q = an[tri]; q = np.where((np.ptp(q, axis=1) > .5)[:, None] & (q < .5), q + 1, q); lane = 4 * np.abs(((q * 6) % 2) - 1); wt = np.zeros((len(cv), len(s.bones))); wt[:, hd] = 1
                s.parts.append(thinned(Part("HAIR", go(cv), tri, np.stack([lane / 8 * .996 + .002, .36 + .62 * np.clip(dist / dist.max(), 0, 1)[tri]], 2), wt, sc.N[us] @ R.T, col=np.full((len(cv), 3), .72)), 1500 if s.dense >= .6 else 420))
                i = rng.integers(0, shp[0], (n, 2)); w = rng.dirichlet((1, 1), n); A = along(L.mix(X, i, w, rng.normal(0, .003, (n, 1, 3)) * np.linspace(.3, 1, shp[1])[None, :, None])); d = A + a - sc.E - V(0, sc.ear[1], 0); nm = d * V(1, .4, 0) + V(0, .02, 0); nm /= np.linalg.norm(nm, axis=2, keepdims=True) + 1e-9
                cards(go(A + a), nm @ R.T, (.0165 if s.dense >= .6 else .034) * (.8 + .4 * rng.random(len(A))), rng.integers(4, 7, len(A)).astype(float), u=np.array(sp), wgt=s.hair_w(go(A + a)), tilt=rng.normal(0, .5, len(A)), flat=True)
            if tie is not None:
                i, w, o = L.strands_f(sc, st, D.guides, rng, int(520 * (1 if s.dense >= .6 else .3)), spread=.0030, flyaway=0); B_ = along(L.mix(D.guides, i, w, o * (1 - np.linspace(0, 1, D.guides.shape[1]) ** 3)[None, :, None])); _, j = sc.tree.query(B_.reshape(-1, 3)); cards(go(B_), sc.N[j].reshape(B_.shape) @ R.T, np.full(len(B_), .0150 if s.dense >= .6 else .028), rng.integers(0, 4, len(B_)).astype(float), u=np.array(sp) * .8, shade=np.full((len(B_), len(sp)), .85), tilt=rng.normal(0, .10, len(B_)), flat=True)
                v_, f_ = P.tie_ring(sc.E + V(0, tie[0] + .014, tie[1])); wt = np.zeros((len(v_), len(s.bones))); wt[:, hd] = 1; s.parts.append(Part("TRIM", go(v_), np.r_[f_[:, [0, 1, 2]], f_[:, [0, 2, 3]]], None, wt, col=L.lin(S.COLOURS["navy"])))
            if L.STYLES[st].get("bangs"): B_ = L.bangs_f(sc, L.STYLES[st]["bangs"], rng, 150 if s.dense >= .6 else 70)[:, [0, 2, 4, 6, 9]]; _, j = sc.tree.query(B_.reshape(-1, 3)); cards(go(B_), sc.N[j].reshape(B_.shape) @ R.T, np.full(len(B_), .009 if s.dense >= .6 else .012), rng.integers(4, 7, len(B_)).astype(float), tilt=rng.normal(0, .2, len(B_)), flat=True)
        else:
            cut = L.CUTS[s.c["hair"]]; n = 900 if s.dense >= .6 else 220; st = L.hair_m(sc, s.c["hair"], 9000, 10, rng)[0][0]; i = rng.choice(len(st), min(n, len(st)), replace=False); q_ = st[i][:, [0, 2, 5, 8]]; _, j = sc.tree.query(q_.reshape(-1, 3)); nm = sc.N[j].reshape(q_.shape); q_ = q_ - nm * np.array([.0010, 0, 0, 0])[None, :, None]; ln = np.linalg.norm(q_[:, -1] - q_[:, 0], axis=1); cards(go(q_), nm @ R.T, np.clip(ln * .42, .007, .017) * (.8 + .4 * rng.random(len(i))) * (1 if s.dense >= .6 else 1.9), rng.integers(4, 7, len(i)).astype(float), shade=np.tile([.55, .85, 1, 1], (len(i), 1)), tilt=rng.normal(0, .45, len(i)), flat=s.dense < .6)
        for sd in "lr":                                     # upper lashes on the strips that the base mesh carries for them; lower ones would read as make-up
            T, U = L.card(f"helper-{sd}-eyelashes-2", sd); e = m.v[p.B.joints[f"eye.{sd.upper()}____head"]].mean(0); us, inv = np.unique(T, return_inverse=True); x = m.v[us].copy(); lo, hi = U.reshape(-1, 2).min(0), U.reshape(-1, 2).max(0); u = (U - lo) / (hi - lo); r = np.linalg.norm(m.v[T] - e, axis=2); v_ = u[..., 1] if np.corrcoef(u[..., 1].ravel(), r.ravel())[0, 1] > 0 else 1 - u[..., 1]
            s.parts.append(Part("HAIR", x, inv.reshape(-1, 3), np.stack([(7 + .03 + .94 * u[..., 0]) / lanes, v_ * .62], 2), s.lid_w(us), col=np.full((len(x), 3), .8)))

    def lid_w(s, us): w = s.body_w(us); return w
    def hair_w(s, pts):
        """Share of head and of three hanging bones for points of long hair."""
        z = pts[..., 2]; top = s.G[1][s.p.rig.ix["head"]][2] + .02; low = pts[:, :, 2].min(); t = np.clip((top - z) / (top - low + 1e-6), 0, 1) * 3; w = np.zeros((*z.shape, len(s.bones)))
        for k, n in enumerate(("head", "hair1", "hair2", "hair3")): w[..., s.ix[n]] = np.clip(1 - np.abs(np.minimum(t, 3) - k), 0, 1)
        return w

    # ---- bones that carry cloth and hair
    def chains(s):
        """Skirt: eight chains of two bones. Hair: three in a row down the back."""
        D, m = s.D, s.m; r = s.p.rig; s.rest = {n: (r.at(s.G, b), None) for n, (b, _, _) in s.bones.items()}
        for sd, e in zip("LR", ("eye.L", "eye.R")): s.rest[f"eyelid_{sd}"] = (r.at(s.G, "head", s.p.v[s.p.B.joints[f"{e}____head"]].mean(0)), None)
        if not s.F: return
        def outer(q, k): r = q @ V(math.cos(k * np.pi / 4), math.sin(k * np.pi / 4), 0); return q[r >= np.percentile(r, 62)].mean(0)          # where a leg pushes, the bone follows the cloth that is pushed out furthest
        i = D.g["skirt"]["info"]; x = m.cloth["skirt"].reshape(i["rows"], i["cols"], 3); lv = [int(i["rows"] * f) for f in (.16, .55, .985)]; s.ring = lambda y: np.array([[outer(y[l][e], k) for l in lv] for k, e in enumerate(s.sect)]); a = np.arctan2(x[0][:, 1] - x[0][:, 1].mean(), x[0][:, 0]); s.sect = [np.where(np.abs((a - 2 * np.pi * k / 8 + np.pi) % (2 * np.pi) - np.pi) < np.pi / 8)[0] for k in range(8)]; q = s.ring(x)
        for k in range(8): s.bones[f"skirt{k}a"] = (None, "hips", ()); s.bones[f"skirt{k}b"] = (None, f"skirt{k}a", ()); s.rest[f"skirt{k}a"] = (q[k, 0], q[k, 1]); s.rest[f"skirt{k}b"] = (q[k, 1], q[k, 2])
        h = m.x[D.C.parts["hair"]].reshape(*D.hair["shape"], 3); K_ = h.shape[1]; s.hl = [int(K_ * f) for f in (.34, .55, .76, .99)]; q = s.lock(h)
        for k in range(3): s.bones[f"hair{k + 1}"] = (None, "head" if k == 0 else f"hair{k}", ()); s.rest[f"hair{k + 1}"] = (q[k], q[k + 1])
        s.ix = {n: i for i, n in enumerate(s.bones)}

    def lock(s, h): b = h[:, -1, 1] > np.median(h[:, -1, 1]) - .02; return np.array([h[b, l].mean(0) for l in s.hl])

    def skirt_w(s, part_x):
        z = part_x[:, 2]; q = np.array([s.rest[f"skirt{k}a"][0] for k in range(8)]); mid = np.mean([s.rest[f"skirt{k}b"][0][2] for k in range(8)]); top = q[:, 2].mean(); c = part_x[:, :2] - q[:, :2].mean(0); a = (np.arctan2(c[:, 1] / np.ptp(q[:, 1]), c[:, 0] / np.ptp(q[:, 0])) / (2 * np.pi) * 8) % 8; b = np.array([(np.arctan2(*( (q[k, :2] - q[:, :2].mean(0)) / np.ptp(q[:, :2], axis=0))[::-1]) / (2 * np.pi) * 8) % 8 for k in range(8)]); w = np.zeros((len(z), len(s.bones))); up = ss(top + .03, top - .07, z); lo = ss(mid + .06, mid - .06, z); d = np.abs((a[:, None] - b[None] + 4) % 8 - 4); k = np.clip(1 - d, 0, 1); k /= k.sum(1, keepdims=True) + 1e-9; w[:, s.ix["hips"]] = 1 - up
        for i in range(8): w[:, s.ix[f"skirt{i}a"]] = k[:, i] * up * (1 - lo); w[:, s.ix[f"skirt{i}b"]] = k[:, i] * up * lo
        return w

    # ---- clips
    def turns(s, G, x):
        """Global rotation of every bone against the bind pose, and the place of the hips."""
        r = s.p.rig; R = {n: G[0][r.ix[b]] @ s.G[0][r.ix[b]].T for n, (b, _, _) in s.bones.items() if b}
        if s.F and x is None: R |= {n: R["hips"] if n.startswith("skirt") else R["head"] for n, (b, _, _) in s.bones.items() if not b}
        elif s.F:
            i = s.D.g["skirt"]["info"]; q = s.ring((s.D.relax["skirt"] @ x[s.D.C.parts["skirt"]]).reshape(i["rows"], i["cols"], 3))
            h = R["hips"]; down = V(0, 0, -1.0); legs = [[r.at(G, f"{n}.{sd}") for n in ("upperleg01", "lowerleg01", "foot")] for sd in "LR"]
            def bent(d, lim):                               # the air of a run presses the cloth back, so it never swings further than this
                d = d / np.linalg.norm(d); f = math.acos(np.clip(d @ down, -1, 1)); side = d * V(1, 1, 0); return d if f < lim else side / (np.linalg.norm(side) + 1e-9) * math.sin(lim) + down * math.cos(lim)
            def room(p, e):                                 # how far a point of the skirt lies inside the legs, seen along e: cloth pulled over two legs is convex
                out = 0.0
                for H, N, A in legs:
                    if p[2] >= N[2]: t = np.clip((H[2] - p[2]) / max(H[2] - N[2], .05), 0, 1); c, w = H + (N - H) * t, .082 - .022 * t
                    elif A[2] < p[2] - .02: t = (N[2] - p[2]) / (N[2] - A[2]); c, w = N + (A - N) * t, .060 - .012 * t
                    elif N[2] - p[2] < .06: c, w = N, .055
                    else: continue
                    out = max(out, (c - p) @ e + w + .026)
                return out
            for k in range(8):
                e = h @ V(math.cos(k * np.pi / 4), math.sin(k * np.pi / 4), 0) * V(1, 1, 0); e /= np.linalg.norm(e); (a0, a1), (_, b1) = s.rest[f"skirt{k}a"], s.rest[f"skirt{k}b"]; la, lb = np.linalg.norm(a1 - a0), np.linalg.norm(b1 - a1); top = q[k, 0]
                m_ = top + bent(q[k, 1] - top, math.radians(50)) * la; m_ = m_ + e * max(room(m_, e), room(top + (m_ - top) * .75, e) / .75); da = (m_ - top) / np.linalg.norm(m_ - top); m_ = top + da * la; end = m_ + bent(q[k, 2] - q[k, 1], math.radians(26)) * lb
                end = end + e * max(room(m_ + (end - m_) * f, e) / f for f in (.4, .7, 1.0)); R[f"skirt{k}a"] = B.swing(h @ (a1 - a0), da) @ h; R[f"skirt{k}b"] = B.swing(h @ (b1 - a1), end - m_) @ h
            q = s.lock(x[s.D.C.parts["hair"]].reshape(*s.D.hair["shape"], 3))
            for k in range(3): a, b = s.rest[f"hair{k + 1}"]; h = R["head"]; w = B.swing(h @ (b - a), q[k + 1] - q[k]); R[f"hair{k + 1}"] = w @ B.slerp(h, R["chest"], .3 * k)
        return R, r.at(G, "root") - r.at(s.G, "root")

    def carrier(s, R, bone): return R["hips"] if bone.startswith("skirt") else B.slerp(R["head"], R["chest"], .3 * int(bone[-1]))

    def clip(s, pose, T, rate, sim=True, lids=()):
        """Rotations of all bones along a clip. Only skirt and long hair need the cloth to run, and only when somebody moves."""
        n = int(round(T * rate)); D = s.D; out = []; X, Gs = {}, {}
        if sim:
            sub = max(1, round(60 / rate)); D.rewind(); fr = D.C.frame; D.C.frame = partial(fr, fps=rate * sub)
            for i in range(36): k = (i + 1) / 36; D.step(pose(0.0), k * k * (3 - 2 * k))
            for i in range(-n, n):
                for j in range(sub): D.step(pose(((i - 1 + (j + 1) / sub) / n) % 1))
                X[i] = D.C.x.copy(); Gs[i] = D.G
            D.C.frame = fr
        else:
            for i in range(n): Q = pose(i / n); Gs[i] = s.p.rig.fk(Q.L, Q.root); X[i] = None
            if s.F and not hasattr(s, "rest_"):
                D.rewind(); D.to_pose(pose(0.0), 40, 34); R, _ = s.turns(D.G, D.C.x.copy()); s.rest_ = {b: s.carrier(R, b).T @ R[b] for b, (q, _, _) in s.bones.items() if not q}
        for i in range(n):
            w = float(ss(.6, 1, (i + 1) / n)); x = X[i] if X[i] is None or i - n not in X else X[i] * (1 - w) + X[i - n] * w; R, h = s.turns(Gs[i], x)
            if s.F and x is None: R |= {b: s.carrier(R, b) @ q for b, q in s.rest_.items()}
            b = P.blink(i / rate, lids, .22)
            for sd in "LR": R[f"eyelid_{sd}"] = R["head"] @ rot("x", 30 * b)
            out.append((R, h))
        return out + [out[0]]

    def clips(s):
        p, c = s.p, s.c; side = -1 if c["seed"] % 2 else 1; f = s.F; Tw, Tr = (30 if f else 32) / FPS, (21 if f else 22) / FPS; h = P.holds(c); C_ = {"Idle": (standing(p, side, 6.0, c["seed"], hold=h), 6.0, 10, False, (1.2, 4.1)), "Walk": (Walk(p, 1.4, Tw, seed=c["seed"], hold=h).pose, Tw, FPS, f, (.5,))}
        C_ |= {"Run": (Run(p, 4.0, Tr, seed=c["seed"]).pose, Tr, FPS, f, ()), "Wave": (P.wave(p, side, 2.5, c["seed"]), 2.5, 15, False, (1.9,))}
        out = {}
        for n, (pose, T, rate, sim, lids) in C_.items(): t = time.time(); out[n] = (s.clip(pose, T, rate, sim, lids), rate); s.log(f"  clip {n}: {len(out[n][0])} poses, {time.time() - t:.0f} s")
        return out

    def make(s):
        s.chains(); s.skin(); s.clothes()
        if s.F:
            for q in s.parts:
                if q.mat == "CLOTH" and q.v is s.low["skirt"][0]: q.w = s.skirt_w(q.v); s.low["skirt"] = (q.v, q.T, q.w)
        s.solid(); s.eyes(); s.hair()
        for q in s.parts:
            if q.w.shape[1] < len(s.bones): q.w = np.pad(q.w, ((0, 0), (0, len(s.bones) - q.w.shape[1])))
        s.parts = [faced(q) for q in s.parts]
        s.log("  triangles " + ", ".join(f"{m} {sum(len(q.T) for q in s.parts if q.mat == m)}" for m in dict.fromkeys(q.mat for q in s.parts)) + f", all {sum(len(q.T) for q in s.parts)}"); return s


MATS = {  # roughness, metalness, picture, normal picture, how alpha is used, seen from both sides
    "SKIN": (.50, 0, "SKIN", "SKIN_N", None, False), "SKIN_BODY": (.54, 0, "SKIN_BODY", None, None, False), "EYES": (.07, 0, "EYES", None, None, False), "HAIR": (.46, 0, "HAIR", None, "MASK", True), "CLOTH": (.86, 0, "CLOTH", "CLOTH_N", None, True), "TRIM": (.72, 0, None, None, None, True), "LEATHER": (.34, 0, None, None, None, True), "CARD": (.25, 0, "CARD", None, None, True), "SKIN_ALL": (.66, 0, "SKIN_ALL", "SKIN_ALL_N", None, True)}


def save_image(name, im, q):
    path = os.path.join(tempfile.gettempdir(), f"_{os.getpid()}_{name}.{'png' if im.mode == 'RGBA' else 'jpg'}"); im.save(path, **({} if im.mode == "RGBA" else dict(quality=q, subsampling=0 if name.endswith("_N") else 2))); b = bpy.data.images.load(path); b.name = name; b.pack(); os.remove(path); return b


def export(models, path, clips, rest, bones, name):
    """models: (mesh name, parts, pictures). One armature, one mesh for each, clips as actions."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; ar = bpy.data.armatures.new(name + "Rig"); ob = bpy.data.objects.new(name, ar); sc.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode="EDIT"); kids = {n: [m for m, (_, q, _) in bones.items() if q == n] for n in bones}
    for n, (_, par, _) in bones.items():
        e = ar.edit_bones.new(n); h, t = rest[n]; e.head = h; t = t if t is not None else rest[kids[n][0]][0] if kids[n] and np.linalg.norm(rest[kids[n][0]][0] - h) > .008 else h + V(0, -.03, 0) if n.startswith(("toe", "eyelid")) else h + V(0, 0, .16) if n == "head" else h + (h - rest[par][0]) * .7; e.tail = t; z = V(0, -1, 0) if abs(n_(t - h)[1]) < .8 else V(0, 0, 1); e.align_roll(Vector(z.tolist()))
        if par: e.parent = ar.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT"); made = {}
    def mat(k, pics, tag):
        key = k if k == "HAIR" else k + tag               # hair of all people shares one picture of strands
        if key in made: return made[key]
        r, me, a, b, al, two = MATS[k]; m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = r; bs.inputs["Metallic"].default_value = me; m.use_backface_culling = not two
        if a: t = nt.nodes.new("ShaderNodeTexImage"); t.image = save_image(key, pics[a], 88); nt.links.new(t.outputs[0], bs.inputs["Base Color"]); (al and nt.links.new(t.outputs[1], bs.inputs["Alpha"]))
        if b and b in pics: t = nt.nodes.new("ShaderNodeTexImage"); t.image = save_image(key + "_N", pics[b], 86); t.image.colorspace_settings.name = "Non-Color"; q = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(t.outputs[0], q.inputs["Color"]); nt.links.new(q.outputs[0], bs.inputs["Normal"])
        made[key] = m; return m
    names = list(bones)
    for mname, parts, pics, tag in models:
        order = [k for k in MATS if any(p.mat == k for p in parts)]; Vv, Nn, Cc, Tt, Uu, Mi, Ww, o = [], [], [], [], [], [], [], 0
        for p in parts: Vv.append(p.v); Nn.append(p.n); Cc.append(p.col); Tt.append(p.T + o); Uu.append(p.uv); Mi += [order.index(p.mat)] * len(p.T); Ww.append(p.w); o += len(p.v)
        Vv, Nn, Cc, Tt, Uu, Ww = map(np.concatenate, (Vv, Nn, Cc, Tt, Uu, Ww)); Mi = np.array(Mi); ok = np.linalg.norm(np.cross(Vv[Tt[:, 1]] - Vv[Tt[:, 0]], Vv[Tt[:, 2]] - Vv[Tt[:, 0]]), axis=1) > 1e-11; Tt, Uu, Mi = Tt[ok], Uu[ok], Mi[ok]; me = bpy.data.meshes.new(mname); me.vertices.add(len(Vv)); me.vertices.foreach_set("co", Vv.astype('f4').ravel()); me.loops.add(len(Tt) * 3); me.loops.foreach_set("vertex_index", Tt.ravel().astype('i4')); me.polygons.add(len(Tt)); me.polygons.foreach_set("loop_start", np.arange(0, len(Tt) * 3, 3, dtype='i4'))
        for k in order: me.materials.append(mat(k, pics, tag))
        me.polygons.foreach_set("material_index", Mi.astype('i4')); me.update(calc_edges=True); u = me.uv_layers.new(name="UVMap"); u.data.foreach_set("uv", Uu.astype('f4').ravel()); ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[Cc, np.ones(len(Cc))].astype('f4').ravel()); me.color_attributes.active_color = ca; me.polygons.foreach_set("use_smooth", np.ones(len(Tt), bool)); Nn = Nn / (np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12); me.normals_split_custom_set_from_vertices(Nn.tolist())
        mo = bpy.data.objects.new(mname, me); sc.collection.objects.link(mo); mo.parent = ob; W = np.where(Ww < .01, 0, Ww); th = -np.sort(-W, 1)[:, 3:4]; W = np.where(W >= np.maximum(th, 1e-9), W, 0); W /= W.sum(1, keepdims=True)
        for k in np.where(W.any(0))[0]:
            vg = mo.vertex_groups.new(name=names[k]); i = np.where(W[:, k] > 0)[0]
            for a, b in zip(i.tolist(), W[i, k].tolist()): vg.add([a], b, "REPLACE")
        mo.modifiers.new("Armature", "ARMATURE").object = ob
    ob.animation_data_create(); mat3 = {b.name: np.array(b.matrix_local)[:3, :3] for b in ar.bones}
    for pb in ob.pose.bones: pb.rotation_mode = "QUATERNION"
    for cname, (fr, rate) in clips.items():
        act = bpy.data.actions.new(cname); act.use_fake_user = True; ob.animation_data.action = act; X = np.arange(len(fr)) * FPS / rate
        for b, (_, par, _) in bones.items():
            M = mat3[b]; Q = []; last = None
            for R, _h in fr:
                q = B.quat(M.T @ ((R[par].T if par else np.eye(3)) @ R[b]) @ M)[0]; q = -q if last is not None and q @ last < 0 else q; last = q; Q.append(q)
            ch = [(f'pose.bones["{b}"].rotation_quaternion', np.array(Q))] + ([(f'pose.bones["{b}"].location', np.array([M.T @ h for _, h in fr]))] if par is None else [])
            for dp, Y in ch:
                if dp.endswith("quaternion") and np.abs(Y - Y[0]).max() < 1e-5 and par: Y, X_ = Y[:1], X[:1]
                else: X_ = X
                for i in range(Y.shape[1]): fc = act.fcurve_ensure_for_datablock(ob, dp, index=i); fc.keyframe_points.add(len(X_)); fc.keyframe_points.foreach_set("co", np.stack([X_, Y[:, i]], 1).astype('f4').ravel()); fc.keyframe_points.foreach_set("interpolation", np.ones(len(X_), 'i4')); fc.update()
    ob.animation_data.action = bpy.data.actions["Idle"]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_apply=False, export_texcoords=True, export_normals=True, export_tangents=False, export_vertex_color="ACTIVE", export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_frame_step=2, export_optimize_animation_size=True, export_skins=True, export_influence_nb=4, export_all_influences=False, export_def_bones=False, export_morph=False, export_image_format="AUTO", export_draco_mesh_compression_enable=False, export_reset_pose_bones=True, export_anim_single_armature=True, export_cameras=False, export_lights=False)
    b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); rest_ = b[28 + n:]        # the exporter cannot be told how alpha is meant
    for m in j["materials"]:
        k = next((k for k in MATS if m["name"].startswith(k) and MATS[k][4]), None)
        if k: m["alphaMode"] = MATS[k][4]; m["alphaCutoff"] = .38; m["doubleSided"] = True
    t = json.dumps(j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4); open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(t) + len(rest_)) + struct.pack("<II", len(t), 0x4E4F534A) + t + struct.pack("<II", len(rest_), 0x004E4942) + rest_); print(f"wrote {path} {os.path.getsize(path) / 1e6:.2f} MB", flush=True)


# ---- people in the distance
CROWD = dict(f=("f2", "f3", "f4", "f5"), m=("m2", "m3", "m4", "m5"))
HEIGHT = dict(f=1.62, m=1.73)                              # the page's people, metres


def thinned(q, n, keep=None):
    """Fewer triangles with the same outline: texture seams are kept, weights and normals come from the old surface. keep: 0..1 a vertex, where detail matters."""
    if len(q.T) <= n: return q
    me = bpy.data.meshes.new("t"); me.from_pydata(q.v.tolist(), [], q.T.tolist()); me.uv_layers.new(name="u").data.foreach_set("uv", q.uv.astype("f4").ravel()); o = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(o); md = o.modifiers.new("d", "DECIMATE"); md.ratio = n / len(q.T)
    if keep is not None: g = o.vertex_groups.new(name="k"); [g.add([i], float(1 - w), "REPLACE") for i, w in enumerate(keep)]; md.vertex_group = "k"; md.vertex_group_factor = 1.5
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); v = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", v); v = v.reshape(-1, 3); t = np.empty(len(e.loop_triangles) * 3, int); e.loop_triangles.foreach_get("vertices", t); l = np.empty(len(t), int); e.loop_triangles.foreach_get("loops", l); u = np.empty(len(e.loops) * 2); e.uv_layers[0].data.foreach_get("uv", u); bpy.data.objects.remove(o)
    k, b = K.nearest_on(v, q.v, q.T, .03); mix = lambda a: (a[q.T[k]] * b[:, :, None]).sum(1); return Part(q.mat, v, t.reshape(-1, 3), u.reshape(-1, 2)[l].reshape(-1, 3, 2), mix(q.w), mix(q.n), mix(q.col))


def packed(parts, pics):
    """All opaque surfaces of one person in one picture, so that the page draws a person in two calls."""
    size = 1536; at = {"SKIN": (0, 0, 1024), "CLOTH": (1024, 0, 512), "SKIN_BODY": (1024, 512, 512), "CARD": (0, 1024, 256), "EYES": (256, 1024, 256)}; A, N = Image.new("RGB", (size, size), "white"), Image.new("RGB", (size, size), (128, 128, 255)); out = []
    for k, (x, y, w) in at.items():
        if k in pics: A.paste(pics[k].convert("RGB").resize((w, w), Image.LANCZOS), (x, y))
        if k + "_N" in pics: N.paste(pics[k + "_N"].convert("RGB").resize((w, w), Image.LANCZOS), (x, y))
    for q in parts:
        if q.mat == "HAIR": out.append(q); continue
        if q.mat in at: x, y, w = at[q.mat]; uv = np.stack([(x + q.uv[..., 0] * w) / size, 1 - (y + (1 - q.uv[..., 1]) * w) / size], 2)
        else: uv = np.zeros(q.uv.shape) + V(.80, .17)           # the white corner; these things carry their colour themselves
        out.append(Part("SKIN_ALL", q.v, q.T, uv, q.w, q.n, q.col))
    return out, {"SKIN_ALL": A, "SKIN_ALL_N": N.resize((768, 768), Image.LANCZOS), "HAIR": pics["HAIR"]}


def crowd(out):
    """Four light women and four light men, a file for each: one skeleton with the clips and names of student_f and student_m, and four meshes of which the page shows one.
    Every person is moved onto the shared skeleton by the difference between its joints and theirs."""
    for sex, kinds in CROWD.items():
        models, ref = [], None
        for k in kinds:
            c = P.CAST[k]; c.update(carry=tuple(x for x in c.get("carry", ()) if x == "backpack"), strap=False); w = Web(k, HEIGHT[sex], .32, 512).make(); most = dict(SKIN=2300, SKIN_BODY=1000 if w.F else 850, CLOTH=2000, TRIM=800, LEATHER=750); d = lambda q: q.v - w.p.rig.at(w.G, "head", w.D.scalp.E); face = lambda q: (lambda e: np.exp(-(np.maximum(np.abs(e[:, 0]) - .036, 0) / .014) ** 2 - (np.maximum(np.abs(e[:, 2] + .028) - .040, 0) / .012) ** 2) * (e[:, 1] < .03))(d(q)); have = {m: sum(len(q.T) for q in w.parts if q.mat == m) for m in most}
            w.parts = [thinned(q, max(40, int(len(q.T) * most[q.mat] / have[q.mat])), face(q) if q.mat == "SKIN" else None) if q.mat in most and have[q.mat] > most[q.mat] else q for q in w.parts]
            if ref is None: ref = w
            else:
                at = lambda b: {"s": "hips", "h": "head"}[b[0]] if b.startswith(("skirt", "hair")) else b; shift = np.array([ref.rest[at(b)][0] - w.rest[at(b)][0] for b in ref.bones])          # skirts and hair keep their own shape
                for q in w.parts: q.v = q.v + q.w @ shift
            parts, pics = packed(w.parts, w.images); models.append((f"Crowd_{k}", parts, pics, "_" + k)); w.log(f"  [{k}] {sum(len(q.T) for q in parts)} triangles, " + ", ".join(f"{m} {sum(len(q.T) for q in w.parts if q.mat == m)}" for m in dict.fromkeys(q.mat for q in w.parts)))
        export(models, os.path.join(out, f"people_crowd_{sex}.glb"), ref.clips(), ref.rest, ref.bones, "Crowd_" + sex.upper())


def main(which=()):
    out = os.environ.get("NEU_WEB_OUT", OUT); os.makedirs(out, exist_ok=True)
    for s in which or ("f", "m", "crowd"):
        if s == "crowd": crowd(out); continue
        w = Web({"f": "f1", "m": "m1"}[s], HEIGHT[s]).make(); c = w.clips(); export([("Student_Mesh", w.parts, w.images, "")], os.path.join(out, f"student_{s}.glb"), c, w.rest, w.bones, "Student_" + s.upper())

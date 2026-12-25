"""Bodies for people.py: MakeHuman's base mesh and morphs, the rig, poses, and gaits built on published joint curves.

Everything is in Blender's axes and metres: x to the person's left, -y is where they look, z up, feet at the origin.
The mesh is only ever drawn where clothes leave skin bare; under clothes a smoothed dummy without detail carries the cloth.
"""
import io
import json
import math
import os
import tarfile
import urllib.request

import numpy as np
import scipy.sparse as sp
from scipy.optimize import least_squares

import assets

DIR = os.path.join(assets.DIR, "people")
# MakeHuman data as JSON (npm), and its skins at full size; both are MakeHuman's own CC0 assets, see NOTICE.md
NPM = "https://registry.npmjs.org/makehuman-data/-/makehuman-data-0.0.2.tgz"
SKINS = "https://raw.githubusercontent.com/abdulrehman043/humanforge/b629cbc9106f0565c909c4fa15cd91e5c98b38cf/assets/human/"
V = lambda *a: np.array(a, float)


def fetch(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=assets.UA), timeout=180) as r: return r.read()
        except OSError:
            if i == tries - 1: raise


def source(name):
    """Path of one source file, fetched and unpacked when it is first needed."""
    src = os.path.join(DIR, "src"); path = os.path.join(src, name)
    if os.path.exists(path): return path
    os.makedirs(src, exist_ok=True)
    if name.endswith(".webp"): data = {name: fetch(SKINS + name)}
    else:
        want = {"package/public/data/models/human_full_size.json": "human.json", "package/public/data/targets/targets.bin": "targets.bin", "package/src/json/targets/target-list.json": "targets.json", "package/src/json/rigs/default.json": "rig.json",
                "package/public/data/proxies/clothes/shoes03/shoes03.json": "shoes_m.json", "package/public/data/proxies/clothes/shoes06/shoes06.json": "shoes_s.json"} | {f"package/public/data/proxies/eyebrows/eyebrow{i:03d}/eyebrow{i:03d}.json": f"brow{i:03d}.json" for i in range(1, 13)}
        with tarfile.open(fileobj=io.BytesIO(fetch(NPM))) as t: data = {want[m.name]: t.extractfile(m).read() for m in t if m.name in want}
    for n, b in data.items():
        p = os.path.join(src, n); os.makedirs(os.path.dirname(p), exist_ok=True); tmp = f"{p}.{os.getpid()}"; open(tmp, "wb").write(b); os.replace(tmp, p)
    return path


def faces_v3(f):
    """three.js JSON v3 face list -> corners, uv corners and material of every quad."""
    f = np.array(f); k = 4 if f[0] & 1 else 3; f = f.reshape(-1, 2 + 2 * k); return f[:, 1:1 + k], f[:, 2 + k:2 + 2 * k], f[:, 1 + k]


class Base:
    def __init__(s):
        d = json.load(open(source("human.json"))); s.meta = d["metadata"]; s.v = np.array(d["vertices"], float).reshape(-1, 3); s.uv = np.array(d["uvs"][0], float).reshape(-1, 2)
        s.q, s.quv, s.m = faces_v3(d["faces"]); s.parts = [x["DbgName"] for x in d["materials"]]; names = sorted(json.load(open(source("targets.json")))["targets"]); s.idx = {n[13:-7]: i for i, n in enumerate(names)}
        s.raw = np.memmap(source("targets.bin"), np.int16, "r").reshape(len(names), -1, 3); s.wi = np.array(d["skinIndices"]).reshape(-1, 4); s.ww = np.array(d["skinWeights"], float).reshape(-1, 4); s.wn = [b["name"] for b in d["bones"]]
        s.rig = json.load(open(source("rig.json")))["bones"]; s.joints = s.meta["joint_pos_idxs"]; s.body = np.unique(s.q[s.m == 0])

    def group(s, name): return s.m == s.parts.index(name)

    def morph(s, spec):
        """spec: target -> weight; '?' in a name stands for both sides."""
        v = s.v.copy()
        for k, w in spec.items():
            for n in ([k.replace("?", c) for c in "lr"] if "?" in k else [k]) if abs(w) > 1e-4 else (): v += s.raw[s.idx[n]] * (1e-3 * w)
        return v


_base = None
def base():
    global _base
    _base = _base or Base(); return _base


def tri(x, lo, mid, hi): return {lo: max(0, 1 - 2 * x), mid: 1 - abs(2 * x - 1), hi: max(0, 2 * x - 1)}


def macro(sex, race, age=23, muscle=.5, weight=.5, height=.5, prop=.5, cup=.3, firm=.6):
    """MakeHuman's own mixing rules: shares of asian, caucasian and african features, age in years, sliders 0..1."""
    g = "female" if sex == "f" else "male"; out = {}; y = float(np.clip((age - 11) / 14, 0, 1)); o = float(np.clip((age - 25) / 65, 0, 1)); M = tri(muscle, "minmuscle", "averagemuscle", "maxmuscle"); W = tri(weight, "minweight", "averageweight", "maxweight"); tot = sum(race.values())
    for a, wa in {"child": 1 - y, "young": y * (1 - o), "old": o}.items():
        if not wa: continue
        for r, wr in race.items(): out[f"macrodetails/{r}-{g}-{a}"] = wa * wr / tot
        for m, wm in M.items():
            for w, ww in W.items():
                k = wa * wm * ww
                if k < 1e-4: continue
                out[f"macrodetails/universal-{g}-{a}-{m}-{w}"] = k; out[f"macrodetails/proportions/{g}-{a}-{m}-{w}-idealproportions"] = k * prop
                if abs(height - .5) > 1e-3: out[f"macrodetails/height/{g}-{a}-{m}-{w}-{'maxheight' if height > .5 else 'minheight'}"] = k * abs(2 * height - 1)
                if sex == "f":
                    for c, wc in tri(cup, "mincup", "averagecup", "maxcup").items():
                        for f, wf in tri(firm, "minfirmness", "averagefirmness", "maxfirmness").items():
                            if wc * wf > 1e-4 and not (c == "averagecup" and f == "averagefirmness"): out[f"breast/{g}-{a}-{m}-{w}-{c}-{f}"] = k * wc * wf
    if sex == "f": out["breast/nipple-size-min"] = out["breast/nipple-point-in"] = 1.0
    return out


# ---- rotations
def rot(axis, deg):
    a = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[axis] if isinstance(axis, str) else np.asarray(axis, float); a = a / (np.linalg.norm(a) + 1e-12); t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def quat(R):
    m = np.asarray(R).reshape(-1, 3, 3); d = np.stack([m[:, 0, 0], m[:, 1, 1], m[:, 2, 2]], 1); q = np.empty((len(m), 4)); q[:, 0] = np.sqrt(np.maximum(0, 1 + d.sum(1))) / 2
    for k in range(3): q[:, k + 1] = np.sqrt(np.maximum(0, 1 + 2 * d[:, k] - d.sum(1))) / 2; i, j = (2, 1) if k == 0 else (0, 2) if k == 1 else (1, 0); q[:, k + 1] = np.copysign(q[:, k + 1], m[:, i, j] - m[:, j, i])
    return q


def qmat(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(A, B, t):
    a, b = quat(A)[0], quat(B)[0]; d = a @ b
    if d < 0: b, d = -b, -d
    if d > .9995: return qmat(a + t * (b - a))
    o = math.acos(d); return qmat((math.sin((1 - t) * o) * a + math.sin(t * o) * b) / math.sin(o))


def qmul(a, b):
    w0, x0, y0, z0 = a.T; w1, x1, y1, z1 = b.T
    return np.stack([w0 * w1 - x0 * x1 - y0 * y1 - z0 * z1, w0 * x1 + x0 * w1 + y0 * z1 - z0 * y1, w0 * y1 - x0 * z1 + y0 * w1 + z0 * x1, w0 * z1 + x0 * y1 - y0 * x1 + z0 * w1], 1)


class Rig:
    def __init__(s, v, B):
        """Bones keep MakeHuman's names; joints come from the helper cubes of the morphed mesh."""
        J = {k: v[i].mean(0) for k, i in B.joints.items()}; s.bn = {}; todo = dict(B.rig)
        while todo:
            for n in list(todo):
                p = todo[n]["parent"]
                if p is None or p in s.bn: s.bn[n] = (J[n + "____head"], J[n + "____tail"], p); del todo[n]
        s.order = list(s.bn); s.ix = {n: i for i, n in enumerate(s.order)}; m = np.array([s.ix.get(n.split("____")[0], 0) for n in B.wn]); s.wi = m[B.wi]; s.ww = B.ww / np.maximum(B.ww.sum(1, keepdims=True), 1e-9)

    def fk(s, L, root=(0, 0, 0)):
        """L: bone -> rotation relative to its parent, written in standing axes. Returns rotations and joint positions."""
        R = np.empty((len(s.order), 3, 3)); h = np.empty((len(s.order), 3)); I = np.eye(3)
        for i, n in enumerate(s.order):
            a, _, p = s.bn[n]; l = L.get(n, I)
            if p is None: R[i] = l; h[i] = a + root
            else: j = s.ix[p]; R[i] = R[j] @ l; h[i] = h[j] + R[j] @ (a - s.bn[p][0])
        return R, h

    def at(s, G, n, p=None):
        """Where a rest-pose point goes when it is fixed to bone n."""
        i = s.ix[n]; a = s.bn[n][0]; return ((a if p is None else np.asarray(p)) - a) @ G[0][i].T + G[1][i]

    def skin(s, v, G, wi=None, ww=None):
        """Dual quaternions, so that joints keep their volume when they bend and twist."""
        wi = s.wi if wi is None else wi; ww = s.ww if ww is None else ww; R, h = G; q = quat(R); a = np.array([s.bn[n][0] for n in s.order]); t = h - np.einsum("nij,nj->ni", R, a); d = .5 * qmul(np.c_[np.zeros(len(t)), t], q)
        Q, D = q[wi], d[wi]; piv = Q[np.arange(len(wi)), ww.argmax(1)]; sg = np.sign((Q * piv[:, None]).sum(2)); sg[sg == 0] = 1; w = (ww * sg)[..., None]; Q, D = (Q * w).sum(1), (D * w).sum(1); l = np.linalg.norm(Q, axis=1, keepdims=True); Q /= l; D /= l
        w0, u = Q[:, :1], Q[:, 1:]; c = np.cross(u, v) + w0 * v; return v + 2 * np.cross(u, c) + 2 * (w0 * D[:, 1:] - D[:, :1] * u + np.cross(u, D[:, 1:]))


def catmull(q, n):
    """Catmull-Clark subdivision as a sparse matrix (new x old) with the new quads."""
    m = len(q); e = np.sort(np.stack([q, np.roll(q, -1, 1)], 2).reshape(-1, 2), 1); u, inv, cnt = np.unique(e[:, 0] * n + e[:, 1], return_inverse=True, return_counts=True); ea, eb = u // n, u % n; k = len(u); inv = inv.reshape(m, 4); D = sp.diags
    Fm = sp.csr_matrix((np.full(4 * m, .25), (np.repeat(np.arange(m), 4), q.ravel())), (m, n)); ef = sp.csr_matrix((np.ones(4 * m), (inv.ravel(), np.repeat(np.arange(m), 4))), (k, m)); mid = sp.csr_matrix((np.full(2 * k, .5), (np.tile(np.arange(k), 2), np.r_[ea, eb])), (k, n)); inner = cnt == 2
    Em = D(np.where(inner, .5, 1.)) @ mid + D(np.where(inner, .25, 0.)) @ ef @ Fm; val = np.maximum(np.bincount(q.ravel(), minlength=n).astype(float), 1); used = np.bincount(q.ravel(), minlength=n) > 0
    vf = sp.csr_matrix((np.ones(4 * m), (q.ravel(), np.repeat(np.arange(m), 4))), (n, m)); ve = sp.csr_matrix((np.ones(2 * k), (np.r_[ea, eb], np.tile(np.arange(k), 2))), (n, k)); ev = np.maximum(np.asarray(ve.sum(1)).ravel(), 1); b = np.zeros(n, bool); b[ea[~inner]] = b[eb[~inner]] = True; it = used & ~b
    Vm = D(np.where(it, 1 / val ** 2, 0)) @ vf @ Fm + D(np.where(it, 2 / (val * ev), 0)) @ ve @ mid + D(np.where(it, (val - 3) / val, 0)) + D(np.where(b, .25, 0)) @ ve @ D((~inner).astype(float)) @ mid + D(np.where(b, .5, 0)) + D(np.where(used, 0., 1.))
    f = np.arange(m) + n + k; ei = inv + n; return sp.vstack([Vm, Em, Fm]).tocsr(), np.stack([np.stack([q[:, i], ei[:, i], f, ei[:, i - 1]], 1) for i in range(4)], 1).reshape(-1, 4)


class Person:
    def __init__(s, sex, height, race, detail=None, shoe=.022, slouch=1.0, **sliders):
        B = s.B = base(); s.sex = sex; s.slouch = slouch; s.shoe = shoe; m = macro(sex, race, **sliders); m.update(detail or {}); v = B.morph(m); v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) / 10; b = v[B.body]; v = s.head_size(v * (height / np.ptp(b[:, 2])), B); v = v * (height / np.ptp(v[B.body][:, 2])); v[:, 2] -= v[B.body][:, 2].min(); s.v = v; s.height = height; s.morphs = m; s.k = height / np.ptp(b[:, 2]) / 10
        s.rig = Rig(v, B); s.q = B.q[B.m == 0]; s.quv = B.quv[B.m == 0]; s.dom = d = np.array(s.rig.order)[s.rig.wi[np.arange(len(v)), s.rig.ww.argmax(1)]]; has = lambda *k: np.char.startswith(d, k[0]) if len(k) == 1 else np.any([np.char.startswith(d, x) for x in k], 0)
        s.part = dict(hand=has("wrist", "metacarpal", "finger"), arm=has("upperarm", "lowerarm"), foot=has("foot", "toe"), leg=has("lowerleg", "upperleg"), neck=has("neck"), head=has("head", "special", "oculi", "oris", "levator", "temporalis", "risorius", "orbicularis", "jaw", "tongue", "eye")); s.v = s.plain(v)

    @staticmethod
    def head_size(v, B, k=1.04):
        """MakeHuman's heads are a little small for people of this height. Everything above the neck, joints and eyes included, grows round the lowest neck joint."""
        c, top = (v[B.joints[f"{n}____head"]].mean(0) for n in ("neck01", "head")); return v + (v - c) * ((k - 1) * ss(c[2], top[2], v[:, 2]))[:, None]

    def target(s, name):
        """Displacement of all vertices for a face target, in metres."""
        r = sum(s.B.raw[s.B.idx[n]] for n in ([name.replace("?", c) for c in ("left", "right")] if "?" in name else [name])) * 1e-3 * s.k; return np.stack([r[:, 0], -r[:, 2], r[:, 1]], 1)

    def plain(s, v):
        """The figure under its clothes is a tailor's dummy: trunk, hips and thighs are smoothed away and the chest becomes one flat curved sheet. Head, neck, arms and lower legs stay as they are."""
        n = len(v); d = s.dom; w = np.array([1. if k.startswith(("spine", "root", "pelvis", "breast", "upperleg01", "clavicle")) else .8 if k.startswith(("upperleg02", "shoulder")) else 0. for k in d]); e = np.r_[s.q[:, [0, 1]], s.q[:, [1, 2]], s.q[:, [2, 3]], s.q[:, [3, 0]]]; e = np.r_[e, e[:, ::-1]]; A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); A.data[:] = 1; A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; body = np.zeros(n, bool); body[s.q] = True; v = v.copy(); x = v.copy()
        for _ in range(2): w = w * .5 + .5 * (A @ w)
        w = (w * body)[:, None]
        for _ in range(8): x = x + w * (A @ x - x) * .60; x = x - w * (A @ x - x) * .55
        for _ in range(6): x = x + w * (A @ x - x) * .5
        # front of the chest: a low polynomial in breadth and height, blended in towards the sides, the collarbones and the waist
        sh, wz = s.rig.bn["upperarm01.L"][0], s.rig.bn["spine03"][0][2]; X, Y, Z = x.T; ax = abs(sh[0]); z0, z1 = wz + .02, sh[2] + .005; mid = s.rig.bn["spine02"][0][1]; k = body & (Y < mid - .015) & (np.abs(X) < ax * .72) & (Z > z0 - .05) & (Z < z1 + .03) & (w[:, 0] > .5)
        B = lambda X, Z: np.stack([((Z - z0) / (z1 - z0)) ** j for j in range(4)] + [(X / ax) ** 2, (X / ax) ** 4], 1); c = np.linalg.lstsq(B(X[k], Z[k]), Y[k], rcond=None)[0]; m = body & (Y < mid) & (w[:, 0] > .3); t = lambda a, b, q: np.clip((q - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((q - a) / (b - a), 0, 1)); g = np.where(m, t(ax * .97, ax * .74, np.abs(X)) * t(z0 - .05, z0 + .02, Z) * t(z1 + .04, z1 - .01, Z) * t(mid, mid - .03, Y), 0); Y = Y * (1 - g) + (B(np.clip(X, -ax, ax), Z) @ c) * g; x[:, 1] = np.where(m, Y, x[:, 1])
        for _ in range(12): x = x + w * (A @ x - x) * .5
        nrm = np.zeros((n, 3)); f = s.q; np.add.at(nrm, f.ravel(), np.repeat(np.cross(x[f[:, 2]] - x[f[:, 0]], x[f[:, 3]] - x[f[:, 1]]), 4, 0)); return x + nrm / (np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12) * w * .006          # smoothing shrinks a form, this gives the girth back

    def dummy(s):
        """The same form refined for cloth to lie on, without forearms, hands and toes: matrix from the base vertices, and triangles."""
        if not hasattr(s, "_c"): q = s.q[~np.array([k.startswith(("finger", "toe", "wrist", "metacarpal", "lowerarm02")) for k in s.dom])[s.q].any(1)]; S, Q = catmull(q, len(s.v)); use = np.unique(Q); mp = -np.ones(S.shape[0], int); mp[use] = np.arange(len(use)); Q = mp[Q]; s._c = (S[use].tocsr(), np.r_[Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
        return s._c

    def shown(s, arm_from, neck_low=.115, leg_top=None, half=.104):
        """Faces of skin that a dressed person shows, chosen in the rest pose: head and neck with the open collar, arms from `arm_from` metres below the shoulder joint, hands, and lower legs below height leg_top."""
        v, z0, y0 = s.v, s.rig.bn["neck01"][0][2], s.rig.bn["neck01"][0][1]; keep = s.part["head"] | s.part["neck"] | s.part["hand"]; keep |= (np.abs(v[:, 0]) < half) & ~s.part["arm"] & ((v[:, 2] > z0 - .032) | (v[:, 2] > z0 - neck_low) & (v[:, 1] < y0 + .05))
        for sd in "LR": a, b = s.rig.bn[f"upperarm01.{sd}"][0], s.rig.bn[f"lowerarm01.{sd}"][0]; keep |= s.part["arm"] & (v[:, 0] * a[0] > 0) & ((v - a) @ ((b - a) / np.linalg.norm(b - a)) > arm_from)
        if leg_top is not None: keep |= (s.part["leg"] | s.part["foot"]) & (v[:, 2] < leg_top)
        return np.where(keep[s.q].all(1))[0]


# ---- poses from a few human controls
n_ = lambda a: a / (np.linalg.norm(a) + 1e-12)


def swing(a, b):
    a, b = n_(a), n_(b); c = np.cross(a, b); l = np.linalg.norm(c); d = a @ b
    if l < 1e-8: return np.eye(3) if d > 0 else rot(np.cross(a, V(.3, .5, .8)), 180)
    return rot(c / l, np.degrees(np.arctan2(l, d)))


def frame(z, x): z = n_(z); x = n_(x - (x @ z) * z); return np.stack([x, np.cross(z, x), z], 1)


class Poser:
    """Collects local rotations L for Rig.fk. Angles in degrees, directions in standing axes."""

    def __init__(s, rig, root=(0, 0, 0)): s.r = rig; s.L = {}; s.root = np.array(root, float); s.reach = -9
    def g(s): return s.r.fk(s.L, s.root)
    def R(s, G, n): return G[0][s.r.ix[n]]
    def set(s, G, n, R): p = s.r.bn[n][2]; s.L[n] = (s.R(G, p).T if p else np.eye(3)) @ R
    def head(s, n): return s.r.bn[n][0]

    def trunk(s, hips=(0, 0, 0), bend=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0)):
        """Each is (pitch forward, tilt to the person's left, turn to the left)."""
        E = lambda p, t, y: rot("z", y) @ rot("y", t) @ rot("x", p); k = lambda a, f: tuple(x * f for x in a); s.L["root"] = E(*hips); s.L["spine01"] = E(*chest); s.L["head"] = E(*head)
        for n, f in (("spine05", .2), ("spine04", .3), ("spine03", .3), ("spine02", .2)): s.L[n] = E(*k(bend, f))
        for n, f in (("neck01", .45), ("neck02", .30), ("neck03", .25)): s.L[n] = E(*k(neck, f))
        return s

    def leg(s, sd, ankle, yaw=0, pitch=0, toe=0, knee_out=3, roll=0):
        """Ankle joint at a world position, foot turned out by yaw, heel raised by pitch, toes bent by toe."""
        sg = 1 if sd == "L" else -1; u, l, f = f"upperleg01.{sd}", f"lowerleg01.{sd}", f"foot.{sd}"; G = s.g(); Rp = s.R(G, f"pelvis.{sd}"); H = s.r.at(G, u); h0, k0, a0 = s.head(u), s.head(l), s.head(f)
        l1, l2 = np.linalg.norm(k0 - h0), np.linalg.norm(a0 - k0); D = np.asarray(ankle, float) - H; dist = np.linalg.norm(D); s.reach = max(s.reach, dist - (l1 + l2)); dd = min(dist, (l1 + l2) * .9992); e = D / dist; Rf = rot("z", sg * yaw)
        pole = rot("z", sg * knee_out) @ n_(.5 * (Rf @ V(0, -1, 0)) + .5 * (Rp @ V(0, -1, 0))); pole = n_(pole - (pole @ e) * e); ca = (l1 * l1 + dd * dd - l2 * l2) / (2 * l1 * dd); K = H + e * l1 * ca + pole * l1 * np.sqrt(max(0, 1 - ca * ca)); A = H + e * dd
        hinge, h_ = n_(np.cross(pole, e)), n_(np.cross(V(0, -1, 0), n_(a0 - h0))); R1 = frame(K - H, hinge) @ frame(k0 - h0, h_).T; R2 = frame(A - K, hinge) @ frame(a0 - k0, h_).T
        s.set(G, u, R1); G = s.g(); s.set(G, f"upperleg02.{sd}", R1); G = s.g(); s.set(G, l, R2); G = s.g(); s.set(G, f, Rf @ rot("y", sg * roll) @ rot("x", pitch))
        for i in range(1, 6): s.L[f"toe{i}-1.{sd}"] = rot("x", -toe)
        return s

    def shoulder(s, sd, up=0, fwd=0):
        sg = 1 if sd == "L" else -1; s.L[f"clavicle.{sd}"] = rot("y", -sg * up * .6) @ rot("z", -sg * fwd * .6); s.L[f"shoulder01.{sd}"] = rot("y", -sg * up * .4) @ rot("z", -sg * fwd * .4); return s

    def arm(s, sd, upper, fore, pron=0, hand=(0, 0), rel="chest", hinge=None):
        """Directions of upper arm and forearm in chest axes (or world). pron turns the palm; hand is (bend towards the palm, tilt towards the little finger)."""
        sg = 1 if sd == "L" else -1; G = s.g(); C = s.R(G, "spine01") if rel == "chest" else np.eye(3); u, f = n_(C @ np.asarray(upper, float)), n_(C @ np.asarray(fore, float)); a, b, w = (s.head(f"{n}.{sd}") for n in ("upperarm01", "lowerarm01", "wrist"))
        u0, f0 = n_(b - a), n_(w - b); h0 = n_(np.cross(u0, f0)); h = n_(np.cross(u, f) if hinge is None else C @ np.asarray(hinge, float)); Ru = frame(u, h) @ frame(u0, h0).T; Rf = frame(f, h) @ frame(f0, h0).T
        s.set(G, f"upperarm01.{sd}", slerp(swing(C @ u0, u) @ C, Ru, .5)); G = s.g(); s.set(G, f"upperarm02.{sd}", Ru); G = s.g(); s.set(G, f"lowerarm01.{sd}", rot(f, sg * pron * .30) @ Rf); G = s.g(); s.set(G, f"lowerarm02.{sd}", rot(f, sg * pron * .72) @ Rf); G = s.g()
        Rw = rot(f, sg * pron) @ Rf; ax, side, pn = s.palm(sd); ax, side, pn = Rw @ ax, Rw @ side, Rw @ pn; s.set(G, f"wrist.{sd}", rot(pn, -sg * hand[1]) @ rot(np.cross(ax, pn), hand[0]) @ Rw); return s

    def palm(s, sd):
        """Rest axes of the hand: along the fingers, towards the index side, out of the palm."""
        ax = n_(s.head(f"finger3-1.{sd}") - s.head(f"wrist.{sd}")); side = n_(s.head(f"finger2-1.{sd}") - s.head(f"finger5-1.{sd}")); side = n_(side - (side @ ax) * ax); sg = 1 if sd == "L" else -1; return ax, side, np.cross(ax, side) * sg

    def reach_arm(s, sd, wrist, pole, pron=0, hand=(0, 0)):
        """Wrist at a world position with the elbow towards pole."""
        G = s.g(); H = s.r.at(G, f"upperarm01.{sd}"); a, b, w = (s.head(f"{n}.{sd}") for n in ("upperarm01", "lowerarm01", "wrist")); l1, l2 = np.linalg.norm(b - a), np.linalg.norm(w - b); D = np.asarray(wrist, float) - H; dist = np.linalg.norm(D); dd = np.clip(dist, abs(l1 - l2) * 1.05, (l1 + l2) * .995); e = D / dist
        p = np.asarray(pole, float); p = n_(p - (p @ e) * e); ca = (l1 * l1 + dd * dd - l2 * l2) / (2 * l1 * dd); K = H + e * l1 * ca + p * l1 * np.sqrt(max(0, 1 - ca * ca)); return s.arm(sd, K - H, H + e * dd - K, pron, hand, "world")

    def fingers(s, sd, curl=(9, 12, 15, 18), close=.75, thumb=(6, 9, 10), bend=(1.0, 1.2, .75), tuck=0.0):
        """curl from index to little finger; close brings the spread fingers of the rest pose together; tuck lays the thumb beside the index finger."""
        ax, side, pn = s.palm(sd)
        for i, c in enumerate(curl):
            a = [s.head(f"finger{i + 2}-{j}.{sd}") for j in (1, 2, 3)]; d = n_(a[1] - a[0]); f = n_(d - (d @ pn) * pn); lean = np.degrees(np.arctan2(f @ side, f @ ax)); hinge = n_(np.cross(d, pn))
            for j in range(3): s.L[f"finger{i + 2}-{j + 1}.{sd}"] = rot(hinge, c * bend[j]) @ (rot(np.cross(side, ax), lean * close) if j == 0 else np.eye(3))
        d = n_(s.head(f"finger1-3.{sd}") - s.head(f"finger1-1.{sd}")); hinge = n_(np.cross(d, n_(pn * .5 - side)))
        for j in range(3): s.L[f"finger1-{j + 1}.{sd}"] = rot(hinge, thumb[j])
        if tuck: s.L[f"finger1-1.{sd}"] = slerp(np.eye(3), swing(d, ax * .90 + side * .30 + pn * .30), tuck) @ s.L[f"finger1-1.{sd}"]
        return s

    def loose(s, sd, n=(0, 0, 0, 0), curl=1.0):
        """A hand that hangs with nothing in it: each finger bends a little more than the one before, most in the middle joint. n: four numbers -1..1 that make every hand different."""
        return s.fingers(sd, tuple((c + 3 * n[i % 4]) * curl for i, c in enumerate((11, 15, 18, 20))), close=.62 + .15 * n[3], thumb=(2 + 2 * n[0], 7 + 3 * n[1], 9 + 3 * n[2]), bend=(.62, 1.55, .95), tuck=.55 + .12 * n[1])


def blend(L, t):
    I = np.eye(3); return {k: slerp(I, R, t) for k, R in L.items()}


# ---- walking: joint angles against the percentage of the stride, 0 = heel strike
HIP = [(0, 29), (6, 28), (12, 24), (20, 15), (30, 4), (40, -5), (50, -11), (56, -9), (62, -1), (70, 14), (78, 26), (86, 33), (93, 32), (100, 29)]
KNEE = [(0, 4), (6, 11), (13, 18), (22, 14), (32, 7), (40, 4), (47, 7), (54, 19), (60, 36), (66, 52), (72, 60), (78, 56), (86, 34), (93, 11), (97, 4), (100, 4)]
FOOT = [(0, -21), (4, -10), (8, -1), (15, 0), (28, 0), (37, 1), (44, 7), (50, 18), (55, 33), (60, 51), (64, 63), (69, 67), (75, 56), (81, 33), (87, 9), (92, -9), (96, -18), (100, -21)]      # foot against the ground, heel up positive
C = lambda a: math.cos(2 * math.pi * a)
Sn = lambda a: math.sin(2 * math.pi * a)


def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def curve(K, x):
    k = np.array(K, float); X, Y = k[:-1, 0], k[:-1, 1]; X = np.r_[X[-3:] - 100, X, X[:3] + 100]; Y = np.r_[Y[-3:], Y, Y[:3]]; m = np.gradient(Y, X); x = x % 100; i = np.clip(np.searchsorted(X, x, side="right") - 1, 0, len(X) - 2); h = X[i + 1] - X[i]; t = (x - X[i]) / h
    return (1 + 2 * t) * (1 - t) ** 2 * Y[i] + t * (1 - t) ** 2 * h * m[i] + t * t * (3 - 2 * t) * Y[i + 1] + t * t * (t - 1) * h * m[i + 1]


class Walk:
    """One stride of T seconds at v metres per second, on the spot: feet on the ground move back at exactly v."""
    HIP, KNEE, FOOT, stance, push, flat, bob, reach = HIP, KNEE, FOOT, .615, (.485, .64), (.08, .36), .020, .52
    low = .02                                               # when the hips are lowest
    HAB = dict(f=dict(yaw=5.5, list=4.0, sway=.018), m=dict(yaw=4.0, list=2.6, sway=.015))

    def __init__(s, p, v, T=26 / 24, arms=(1.0, .85), hold=None, seed=0):
        s.r, s.sex, s.v, s.T, s.shoe, s.arms, s.hold = p.rig, p.sex, v, T, p.shoe, arms, hold or {}; F = p.sex == "f"; r = np.random.default_rng(seed); s.rn = r.uniform(-1, 1, 12); b = p.rig.bn
        s.L1 = np.linalg.norm(b["lowerleg01.L"][0] - b["upperleg01.L"][0]); s.L2 = np.linalg.norm(b["foot.L"][0] - b["lowerleg01.L"][0]); s.ank = b["foot.L"][0]; s.hip = b["upperleg01.L"][0]; s.ball_y = b["toe1-1.L"][0][1] - s.ank[1]; s.heel_y = .055
        s.width = (.040 if F else .052) + .004 * s.rn[0]; s.out = (5 if F else 8) + 2 * s.rn[1]; st = s.stance; s.A = s.HAB[p.sex]
        # step length in front of the hips and height of the hips: chosen so that the standing knee bends the way knees do
        ph = np.linspace(0, st - .015, 50); want = np.radians([curve(s.KNEE, q * 100) for q in ph]); hx = abs(s.hip[0]); w = np.where(ph < st * .82, 1., .5)
        def err(z):
            s.lead, s.hz = z[0], (z[1], z[2], z[3]); e = []
            for q, k0 in zip(ph, want):
                a, _, _ = s.plant(q); hy = -hx * math.sin(math.radians(s.A["yaw"])) * C(q); up = hx * math.sin(math.radians(s.A["list"])) * Sn(q); l2 = (a[1] - hy) ** 2 + (s.pz(q) + up - a[2]) ** 2 + .035 ** 2; c = (l2 - s.L1 ** 2 - s.L2 ** 2) / (2 * s.L1 * s.L2); e.append((math.acos(np.clip(c, -1, 1)) if c < 1 else -30 * (c - 1)) - k0)
            return np.r_[np.array(e) * w, 18 * (z[2] + s.bob * C(2 * s.low)), 18 * (z[3] + s.bob * Sn(2 * s.low)), 4 * (z[0] - v * T * st * .81 * s.reach)]
        s.lead = .28; err(least_squares(err, [v * T * st * .36, (s.L1 + s.L2) * (.985 if st > .5 else .95) + s.ank[2] + s.shoe, .0, -.015]).x)
        # swing: the ankle path that the usual joint angles would draw, bent to meet the planted ends
        s.sw = np.linspace(st, 1, 61); P = np.array([s.free(q) for q in s.sw]); a0, a1 = s.plant(st)[0], s.plant(0.0)[0]; t = (s.sw - st) / (1 - st); w = ss(0, 1, t)[:, None]; s.path = P + (a0[1:] - P[0]) * (1 - w) + (a1[1:] - P[-1]) * w

    def pitch(s, p): a = curve(s.FOOT, (p % 1) * 100); return 0.0 if s.flat[0] < p % 1 < s.flat[1] and abs(a) < 1.2 else a

    def plant(s, p):
        """Ankle relative to the point under the hips, foot pitch and toe bend while the foot is down: heel, ball and toe take turns as pivots."""
        y = -s.lead + s.v * p * s.T; th = s.pitch(p); a = V(0, 0, s.ank[2] + s.shoe)
        if th > 0: tau = 33 * ss(*s.push, p); tip = V(0, s.ball_y - .052, .010 + s.shoe * .4); b = tip + rot("x", tau) @ V(0, .052, .008); a = b + rot("x", th) @ (a - V(0, s.ball_y, .018 + s.shoe * .4)); return V(0, a[1] + y, a[2]), th, max(th - tau, 0)
        b = V(0, s.heel_y, 0); a = b + rot("x", th) @ (a - b); return V(0, a[1] + y, a[2]), th, 0.0

    def free(s, p): h, k = math.radians(curve(s.HIP, p * 100)), math.radians(curve(s.KNEE, p * 100)); return np.array([-s.L1 * math.sin(h) - s.L2 * math.sin(h - k), s.pz(p) - s.L1 * math.cos(h) - s.L2 * math.cos(h - k)])
    def pz(s, p): return s.hz[0] + s.hz[1] * math.cos(4 * math.pi * p) + s.hz[2] * math.sin(4 * math.pi * p)

    def foot(s, p):
        p = p % 1
        if p <= s.stance: return s.plant(p)
        t = (p - s.stance) / (1 - s.stance); return V(0, *(np.interp(p, s.sw, s.path[:, k]) for k in (0, 1))), s.pitch(p), (s.pitch(s.stance) - 33 * ss(*s.push, s.stance)) * (1 - ss(0, .28, t)) - 9 * ss(.55, .95, t)

    def pose(s, ph):
        n = s.rn; yaw = s.A["yaw"] * C(ph); lst = -s.A["list"] * Sn(ph); lean = 2.2 + n[2]; c = (5.0 + n[3]) * C(ph - .03); P = Poser(s.r, (s.A["sway"] * Sn(ph - .04), .006 * Sn(2 * ph + .1), s.pz(ph) - s.hip[2]))
        P.trunk(hips=(lean * .4 + .8 * C(2 * ph - .1), lst, -yaw), bend=(lean * .4 - .8 * C(2 * ph - .1), -lst * .95, yaw * .55 + c * .35), chest=(lean * .2, -lst * .35, yaw * .45 + c * .65), neck=(-lean * .3 - 1 + .5 * C(2 * ph), lst * .2, -c * .5), head=(-lean * .5 - 1 - .8 * C(2 * ph + .08), .5 * n[4], -c * .45))
        for sd, o, sg in (("L", 0, 1), ("R", .5, -1)): a, th, toe = s.foot(ph + o); P.leg(sd, V(sg * s.width, a[1] + s.hip[1], a[2]), yaw=s.out, pitch=th, toe=toe, knee_out=2)
        for i, (sd, o, sg) in enumerate((("L", .5, 1), ("R", 0, -1))):
            k = s.arms[i]
            if sd in s.hold: s.hold[sd](P, ph); continue
            w = C(ph + o - .03); f = math.radians((3 + 15 * w) * k + 2 * n[5]); e = math.radians((15 + 13 * (C(ph + o - .10) + 1) / 2) * (.75 + .25 * k)); ab = math.radians((10.0 if s.sex == "f" else 7.0) + 1.2 * n[6 + i] + w * w); P.shoulder(sd, up=-3.0 + .8 * w, fwd=1.5 + 3 * w * k); q = 3 * n[8 + i]
            P.arm(sd, (sg * math.sin(ab), -math.sin(f), -math.cos(f)), (sg * ((.215 if s.sex == "f" else .040) - .05 * max(w, 0)), -math.sin(f + e), -math.cos(f + e)), pron=10 + 6 * w, hand=(6 - 5 * C(ph + o - .16), 2)); P.fingers(sd, (18 + q, 24 + q, 28 + q, 32), close=.95, thumb=(13, 17, 17))
        return P


class Run(Walk):
    HIP = [(0, 38), (8, 36), (16, 24), (26, 6), (35, -8), (42, -6), (52, 14), (64, 40), (75, 52), (86, 50), (94, 42), (100, 38)]
    KNEE = [(0, 17), (7, 32), (14, 42), (22, 37), (30, 24), (35, 19), (42, 36), (52, 76), (62, 100), (70, 98), (80, 66), (90, 30), (96, 18), (100, 17)]
    FOOT = [(0, -7), (4, -1), (8, 0), (14, 0), (19, 5), (25, 24), (30, 45), (35, 64), (42, 84), (52, 98), (62, 90), (72, 60), (82, 26), (91, 2), (96, -6), (100, -7)]
    stance, push, flat, bob, reach = .35, (.25, .37), (.04, .16), .038, .50
    low = .12
    HAB = dict(f=dict(yaw=8, list=3.0, sway=.008), m=dict(yaw=7, list=2.4, sway=.008))

    def pose(s, ph):
        yaw = s.A["yaw"] * C(ph); lst = -s.A["list"] * Sn(ph); c = 11 * C(ph - .03); P = Poser(s.r, (s.A["sway"] * Sn(ph - .04), .004 * Sn(2 * ph), s.pz(ph) - s.hip[2])); P.trunk(hips=(5, lst, -yaw), bend=(3, -lst * .9, yaw * .55 + c * .35), chest=(2, -lst * .3, yaw * .45 + c * .65), neck=(-4, 0, -c * .5), head=(-3 - 1.2 * C(2 * ph), 0, -c * .45))
        for sd, o, sg in (("L", 0, 1), ("R", .5, -1)): a, th, toe = s.foot(ph + o); P.leg(sd, V(sg * s.width * .75, a[1] + s.hip[1], a[2]), yaw=3, pitch=th, toe=toe, knee_out=1)
        for sd, o, sg in (("L", .5, 1), ("R", 0, -1)): w = C(ph + o - .03); f = math.radians(-6 + 34 * w); e = math.radians(84 + 14 * w); ab = math.radians(11); P.shoulder(sd, up=1, fwd=4 * w); P.arm(sd, (sg * math.sin(ab), -math.sin(f), -math.cos(f)), (sg * (.02 - .28 * max(w, 0)), -math.sin(f + e), -math.cos(f + e)), pron=-8, hand=(4, 0)); P.fingers(sd, (30, 34, 38, 42), thumb=(8, 18, 20))
        return P


def standing(p, side=1, T=7.0, seed=0, amount=0.0, gesture="R", hold=None, stance=.86):
    """Standing as people do when nobody looks: the weight on one leg, that hip pushed out, the other knee slack, shoulders low and a little forward, head in front of the chest.
    Breathing, small shifts and looks; amount > 0 adds nods and a speaking hand. Returns f(phase) -> Poser."""
    rig = p.rig; r = np.random.default_rng(seed); n = r.uniform(-1, 1, 24); ank = rig.bn["foot.L"][0]; shoe = p.shoe; hold = hold or {}; F = p.sex == "f"; lat = .15 if F else .02          # women's forearms point outwards a little, so hands hang beside the skirt
    slouch = p.slouch * (1.0 + .20 * n[11]); hip = 4.6 + .9 * n[12]
    def f(ph):
        br = Sn(ph * 2 + .1); sh = Sn(ph + n[1]); g = lambda c, w: math.exp(-(((ph - c + .5) % 1) - .5) ** 2 / w); P = Poser(rig, (side * (.034 + .005 * sh), .004 * Sn(ph + .3), shoe - .017 - .002 * sh * sh))
        nod = amount * (5 * g(.10 + .03 * n[2], .0008) + 4 * g(.17 + .03 * n[2], .0008) + 6 * g(.62 + .05 * n[3], .0012)); look = 5 * n[6] + 4 * Sn(ph + n[7])
        P.trunk(hips=(-1, -side * (hip + .5 * sh), 3 * n[4] + 1.2 * sh), bend=(-1 - .4 * br + 1.5 * slouch, side * (hip * 1.05 + .5 * sh), -2.5 * n[4]), chest=(4.5 * slouch - .8 * br, side * (1.6 + n[13]), -1.2 * sh + 2 * n[5]), neck=(5.0 * slouch + nod * .5, -side * 2.2, look * .5), head=(-7.5 * slouch + nod, 2.5 * n[8] - side * 1.0 + 1.2 * Sn(ph + n[9]), look * .6)); x = abs(ank[0]) * .60 * stance
        for sd, sg in (("L", 1), ("R", -1)): free = sg != side; P.leg(sd, (sg * x * (1.55 + .25 * n[14] if free else .72), ank[1] + (-.075 - .025 * n[15] if free else .014), ank[2] + shoe), yaw=(21 + 5 * n[16] if free else 8), knee_out=(12 if free else 3))
        for i, (sd, sg) in enumerate((("L", 1), ("R", -1))):
            P.shoulder(sd, up=-4.5 + .5 * br - sg * side * .8, fwd=5 * slouch)
            if sd in hold: hold[sd](P, ph); continue
            m = n[17 + 3 * i:20 + 3 * i]; a = (sg * (.125 + .02 * m[0] + .25 * lat), .03 + .03 * m[1], -1); b = (sg * (.03 + lat), -.25 - .06 * m[2] - .02 * br, -1); pr = -20 + 7 * m[0]
            if amount and sd == gesture:
                e = min(1.1, amount * (g(.18, .006) + .85 * g(.40, .004) + g(.72, .006))); w = Sn(ph * 6 + n[10]); P.arm(sd, (a[0] + sg * .10 * e, a[1] - .32 * e, -1), (b[0] + sg * (.07 + .16 * w) * e, b[1] - 1.7 * e, -1 + 1.05 * e + .12 * w * e), pron=pr - 30 * e, hand=(2 - 12 * e + 6 * w * e, 3)); P.loose(sd, np.roll(n, 5 * i), .85 - .45 * e)
            else: P.arm(sd, a, b, pron=pr, hand=(1 + 2 * m[1], 3)); P.loose(sd, np.roll(n, 5 * i), .85)
        return P
    return f


def sheet(frames, path, view="side", size=(1800, 420)):
    """Joint lines of several frames side by side: enough to judge knees, hips and feet."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", size, "white"); d = ImageDraw.Draw(im); k = size[1] / 1.95; w = size[0] / len(frames)
    for i, (r, G) in enumerate(frames):
        q = lambda p: (w * (i + .5) + p[1 if view == "side" else 0] * k, size[1] - 25 - p[2] * k); J = lambda n: r.at(G, n); tail = lambda n: r.at(G, n, r.bn[n][1])
        for sd, c in (("R", (150, 160, 200)), ("L", (200, 60, 40))):
            for ch in (["upperleg01", "lowerleg01", "foot", "toe1-1"], ["upperarm01", "lowerarm01", "wrist", "finger3-1", "finger3-2", "finger3-3"]): d.line([q(J(f"{n}.{sd}")) for n in ch] + [q(tail(f"{ch[-1]}.{sd}"))], fill=c, width=4)
            a = r.bn[f"foot.{sd}"][0]; d.line([q(J(f"foot.{sd}")), q(r.at(G, f"foot.{sd}", V(a[0], a[1] + .055, 0)))], fill=c, width=3)
        d.line([q(J(n)) for n in ("root", "spine04", "spine02", "neck01", "head")] + [q(tail("head"))], fill=(30, 30, 30), width=5); d.line([(w * i, size[1] - 25), (w * (i + 1), size[1] - 25)], fill=(120, 120, 120))
    im.save(path)

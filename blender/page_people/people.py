"""The students: who they are, how they move, and the files made from them.

    python people.py --caches [film|stills|f1:Walk ...]   # high-detail people for Blender, stored in blender/.assets/people (all when none is named)
    python people.py --web [f|m|crowd]                    # student_f.glb, student_m.glb, people_crowd_f.glb and people_crowd_m.glb for the page

Bodies come from MakeHuman (CC0, fetched on first use), clothes are cut and draped by people_cloth.py, hair, trims and materials are made here.
Needs numba besides requirements.txt; it is fetched into blender/.assets when it is missing. One person and clip takes two to five minutes on one core.
"""
import hashlib
import math
import os
import subprocess
import sys
import time
from functools import partial

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
import numpy as np

import people_body as B
import people_cloth as K
import people_face as H
import people_look as L
import people_moves as M
import people_scene as S
import people_trim as X
from people_body import C, V, Person, Poser, Sn, Walk, n_, rot, ss, standing

FPS = 24
VERSION = hashlib.sha1(b"".join(open(os.path.join(HERE, f), "rb").read() for f in ("people.py", "people_body.py", "people_cloth.py", "people_look.py", "people_face.py", "people_scene.py", "people_trim.py", "people_moves.py"))).hexdigest()[:10]

try: from people_face import FACES                          # heads: features, skin, hair
except ImportError: from people_faces0 import FACES
# Twenty-four adults: who they are, how they are built, what they wear and carry. f1 and m1 are the visitor's own characters.
# outfit: uniform, shirt (T-shirt and jeans, or what teachers wear), jersey, guard, vendor. weight, muscle: 0..1, .5 is the average. girth: how much MakeHuman's measures of chest, waist and hips are changed so that the tape shows what people of this figure have (62 to 100 cm at the waist). build: further morphs of the body. slouch: 1 is usual.
SLIM = {"torso/torso-scale-horiz-decr": .20, "measure/measure-shoulder-decrease": .80, "torso/torso-vshape-less": .40, "armslegs/?-hand-scale-decr": .45, "armslegs/?-foot-scale-decr": .35}          # students, not athletes
SOFT = {"measure/measure-shoulder-decrease": .45, "torso/torso-vshape-less": .60, "stomach/stomach-tone-decr": .55, "armslegs/?-upperarm-fat": .30, "armslegs/?-hand-scale-decr": .30, "armslegs/?-foot-scale-decr": .30}
FIT = {"measure/measure-shoulder-decrease": .35, "torso/torso-vshape-less": .10, "armslegs/?-hand-scale-decr": .25, "armslegs/?-foot-scale-decr": .25}
CAST = {
    "f1": dict(sex="f", role="student", outfit="uniform", age=20, height=1.58, weight=.46, muscle=.40, girth=(0.15, 0.24, 0.36), speed=1.18, seed=1, skirt="#424958", note="long straight hair", card=False),
    "f2": dict(sex="f", role="student", outfit="uniform", age=19, height=1.54, weight=.62, muscle=.40, girth=(0.88, 0.91, 0.88), speed=1.14, seed=3, skirt="#3f4a57", card=False, carry=("backpack",), bag="bag_b", strap=True, note="shoulder-length hair, blue backpack"),
    "f3": dict(sex="f", role="student", outfit="uniform", age=21, height=1.64, weight=.38, muscle=.45, girth=(-0.02, 0.09, 0.2), speed=1.22, seed=5, skirt="#464757", carry=("books",), note="books on her arm, ID card"),
    "f4": dict(sex="f", role="student", outfit="uniform", age=20, height=1.51, weight=.48, muscle=.38, girth=(0.39, 0.59, 0.57), speed=1.12, seed=6, skirt="#4a5262", carry=("phone",), watch=True, note="reads her phone, ID card"),
    "f5": dict(sex="f", role="student", outfit="uniform", age=22, height=1.60, weight=.50, muscle=.42, girth=(0.23, 0.36, 0.45), speed=1.16, seed=8, skirt="#3d4452", carry=("umbrella",), umbrella="umbrella_a", note="umbrella, ID card"),
    "f6": dict(sex="f", role="student", outfit="uniform", age=18, height=1.49, weight=.40, muscle=.36, girth=(0.24, 0.31, 0.46), speed=1.10, seed=11, skirt="#474f5e", note="small, glasses, ID card"),
    "f7": dict(sex="f", role="student", outfit="shirt", age=23, height=1.66, weight=.44, muscle=.50, girth=(0.1, 0.21, 0.35), speed=1.24, seed=12, jeans="#5b7391", print="sun", shoes="sneakers", card=False, note="T-shirt with a print, blue jeans"),
    "f8": dict(sex="f", role="player", outfit="jersey", age=21, height=1.69, weight=.46, muscle=.64, girth=(0.16, 0.36, 0.42), speed=1.28, seed=13, number=7, card=False, shoes="sneakers", note="volleyball, number 7"),
    "f9": dict(sex="f", role="teacher", outfit="shirt", age=47, height=1.56, weight=.70, muscle=.42, girth=(1.53, 1.9, 1.01), speed=1.08, seed=14, blouse=True, trousers="#33363d", build={"stomach/stomach-tone-decr": .45, "armslegs/?-upperarm-fat": .25}, slouch=1.2, note="pinstriped blouse, slacks, ID card"),
    "f10": dict(sex="f", role="student", outfit="shirt", age=20, height=1.57, weight=.60, muscle=.42, girth=(0.65, 0.83, 0.77), speed=1.14, seed=15, jeans="#2f3440", shoes="sneakers", card=False, note="plain T-shirt, dark jeans"),
    "f11": dict(sex="f", role="vendor", outfit="vendor", age=45, height=1.52, weight=.82, muscle=.48, girth=(1.9, 2.2, 1.65), speed=1.02, seed=16, jeans="#3a4658", apron="#7d2f2c", shoes="sneakers", card=False, build={"stomach/stomach-tone-decr": .60, "armslegs/?-upperarm-fat": .45}, slouch=1.3, note="red apron, hair in a bun"),
    "f12": dict(sex="f", role="vendor", outfit="vendor", age=33, height=1.57, weight=.45, muscle=.45, girth=(0.4, 0.86, 0.53), speed=1.14, seed=17, jeans="#2b2f38", apron="#2f5140", shoes="sneakers", card=False, note="green apron"),
    "m1": dict(sex="m", role="student", outfit="uniform", age=21, height=1.71, weight=.42, muscle=.46, girth=(0.09, 0.12, 0.36), speed=1.30, seed=2, trousers="#363c42", build=SLIM, note="ID card, watch"),
    "m2": dict(sex="m", role="student", outfit="uniform", age=20, height=1.67, weight=.54, muscle=.58, girth=(0.61, 0.7, 0.79), speed=1.26, seed=4, trousers="#3f464d", build=SLIM, card=False, carry=("backpack",), bag="bag_a", note="backpack"),
    "m3": dict(sex="m", role="student", outfit="uniform", age=19, height=1.76, weight=.30, muscle=.42, girth=(-0.14, -0.13, 0.19), speed=1.34, seed=7, trousers="#474e55", build=SLIM, slouch=1.4, carry=("bottle",), note="tall and thin, water bottle, ID card"),
    "m4": dict(sex="m", role="student", outfit="uniform", age=22, height=1.65, weight=.74, muscle=.50, girth=(1.05, 1.87, 1.31), speed=1.20, seed=10, trousers="#3a3f44", build=SOFT, watch=False, note="heavy, glasses, ID card"),
    "m5": dict(sex="m", role="student", outfit="uniform", age=24, height=1.73, weight=.45, muscle=.55, girth=(0.28, 0.44, 0.59), speed=1.32, seed=9, trousers="#42474e", build=SLIM, card=False, carry=("backpack", "phone"), bag="bag_black", note="black backpack, phone"),
    "m6": dict(sex="m", role="student", outfit="uniform", age=18, height=1.61, weight=.36, muscle=.42, girth=(0.08, 0.05, 0.46), speed=1.22, seed=18, trousers="#3c4248", build=SLIM, note="small and slight, ID card"),
    "m7": dict(sex="m", role="student", outfit="shirt", age=23, height=1.74, weight=.50, muscle=.56, girth=(0.28, 0.42, 0.59), speed=1.30, seed=19, jeans="#23262d", print="bars", shoes="sneakers", build=SLIM, card=False, note="T-shirt with a print, black jeans"),
    "m8": dict(sex="m", role="player", outfit="jersey", age=22, height=1.82, weight=.46, muscle=.70, girth=(0.07, 0.27, 0.63), speed=1.38, seed=20, number=11, card=False, watch=False, shoes="sneakers", build=FIT, note="volleyball, number 11"),
    "m9": dict(sex="m", role="player", outfit="jersey", age=20, height=1.72, weight=.40, muscle=.62, girth=(-0.01, 0.22, 0.52), speed=1.32, seed=21, number=4, card=False, watch=False, shoes="sneakers", build=FIT, note="volleyball, number 4"),
    "m10": dict(sex="m", role="player", outfit="jersey", age=26, height=1.68, weight=.56, muscle=.70, girth=(0.57, 0.97, 1.02), speed=1.28, seed=22, number=9, card=False, watch=False, shoes="sneakers", build=FIT, note="volleyball, number 9"),
    "m11": dict(sex="m", role="teacher", outfit="shirt", age=53, height=1.68, weight=.78, muscle=.48, girth=(0.72, 1.9, 1.01), speed=1.12, seed=23, polo=True, trousers="#4a4438", build={**SOFT, "stomach/stomach-tone-decr": .80, "stomach/stomach-pregnant-incr": .10}, slouch=1.4, note="polo shirt, slacks, ID card"),
    "m12": dict(sex="m", role="guard", outfit="guard", age=38, height=1.73, weight=.66, muscle=.62, girth=(0.57, 1.31, 0.96), speed=1.18, seed=24, trousers="#1d2026", build=FIT, card=False, note="white shirt, cap, belt"),
}
for _k, _s in dict(f7="#2f5d49", f9="#8296ab", f10="#24262c", f11="#d8d4ca", f12="#3a4a68", m7="#26282d", m11="#2c5a47").items(): CAST[_k]["shade"] = _s          # colour of the shirt in renders
for _k, _c in CAST.items(): CAST[_k] = {**FACES[_k], **_c, "own": tuple(q for q in ("skirt", "trousers", "jeans", "apron") if q in _c)}


def sunlit(tone):
    """Dark skin a little lighter than it was first chosen: under the roofs of the campus it became nearly black in pictures."""
    c = L.lin(tone); y = float(c @ V(.2126, .7152, .0722)); k = 1 + .32 * max(0, .25 - y) / y; c = np.minimum(c * k, 1); c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055); return "#" + "".join(f"{int(round(q * 255)):02x}" for q in c)


for _c in CAST.values(): _c["tone"] = sunlit(_c["tone"])


def person(kind):
    c = CAST[kind]; d = dict(c.get("build", {})); fat = max(0.0, c["girth"][1] - .5)
    for n, w in zip(("bust", "waist", "hips"), c["girth"]): d[f"measure/measure-{n}-{'increase' if w > 0 else 'decrease'}"] = abs(w)
    for n, w in (("upperarm-fat", .42), ("lowerarm-fat", .30), ("upperleg-fat", .34), ("lowerleg-fat", .30)): d[f"armslegs/?-{n}"] = d.get(f"armslegs/?-{n}", 0) + w * fat          # arms and legs grow along
    d.update(c["face"]); d.update({f"expression/units/asian/{k}": w for k, w in c.get("smile", {"mouth-corner-puller": .20, "mouth-compression": .16}).items()})
    return Person(c["sex"], c["height"], dict(zip(("asian", "caucasian", "african"), c["race"])), detail=d, age=c["age"], weight=c["weight"], muscle=c["muscle"], prop=c.get("prop", .45), cup=0.0, slouch=c.get("slouch", 1.0))


# ---- hair that hangs
def long_hair(p, style, rng):
    s = L.Scalp(p); M, T_ = p.dummy(); b = M @ p.v; low = b[:, 2] < s.E[2] - .10; G, on, _ = L.guides_f(s, style, rng, body=(b[low], K.vnormals(b, T_)[low])); n, k = G.shape[:2]; tail = L.STYLES[style].get("tie")
    if tail:                                                # a tied tail hangs from the ribbon, its root ring is held by the head
        T = s.E + V(0, tail[0] + .012, tail[1]); m = 40; a = rng.random(m) * 2 * np.pi; r = .011 * np.sqrt(rng.random(m)); u = np.linspace(0, 1, 18); ln = L.STYLES[style]["length"]; H = np.zeros((m, 18, 3)); fan = 1 + 1.5 * np.sin(np.pi * np.minimum(u * 1.3, 1)); H[:, :, 0] = T[0] + (r * np.cos(a))[:, None] * fan; H[:, :, 2] = T[2] + (r * np.sin(a))[:, None] * (1 - u) + .018 * np.sin(np.pi * np.minimum(u * 3, 1)) - ln * np.maximum(u - .08, 0); H[:, :, 1] = T[1] + .040 * np.sin(np.pi / 2 * np.minimum(u * 5, 1)) + (r * np.sin(a))[:, None] * fan * .6; hang, first = H, np.full(m, 2)
    else: hang, first = G, on
    def add(D):
        c = D.C; h, q = hang.shape[:2]; o = c.points("hair", hang.reshape(-1, 3), np.stack([np.repeat(np.arange(h) * 9., q), np.tile(np.arange(q) * 9., h)], 1), 0, 9.0, 4e-6, .0045); i = o + (np.arange(h)[:, None] * q + np.arange(q - 1)[None]).ravel(); l = np.linalg.norm(hang[:, 1:] - hang[:, :-1], axis=2).ravel(); c.E += [(int(a), int(a) + 1) for a in i]; c.L += l.tolist(); c.Ea += [1e-9] * len(i)
        for a in range(h):
            for b in range(max(0, first[a] - 2), q - 2): c.link(o + a * q + b, o + a * q + b + 2, np.linalg.norm(hang[a, b + 2] - hang[a, b]), 1.2e-3)
        for b in range(4, q, 2):                            # neighbours drift apart only slowly, so the hair moves in sheets
            d, j = L.cKDTree(hang[:, b]).query(hang[:, b], 4)
            for a in range(h):
                for e in range(1, 4):
                    if d[a, e] < .03 and b >= first[a]: c.link(o + a * q + b, o + j[a, e] * q + b, d[a, e], 2.5e-2)
        def pin(D): idx = np.concatenate([o + a * q + np.arange(max(2, min(first[a], q))) for a in range(h)]); D.C.pin(idx, D.rest, D.T)
        return dict(pin=pin, shape=(h, q))
    return s, G, hang, add


# ---- moving and recording
def holds(c, clip="Idle"):
    """Hands that are busy: side -> pose of that arm. Who holds a phone looks at it, except while talking."""
    out = {}; what = c.get("carry", ())
    def reads(P):
        if clip != "Talk": P.L["neck02"] = P.L["neck02"] @ rot("x", 9); P.L["head"] = P.L["head"] @ rot("x", 15)
    if "phone" in what: out["R"] = lambda P, ph: (P.shoulder("R", up=-2, fwd=4), P.arm("R", (-.13, -.30, -1), (.42, -1.05, .72), pron=-62, hand=(-4, 0)), P.fingers("R", (38, 42, 46, 48), thumb=(6, 22, 28)), reads(P))
    if "umbrella" in what: out["R"] = lambda P, ph: (P.shoulder("R", up=0, fwd=6), P.arm("R", (-.16, -.32, -1), (.10, -1.0, .62), pron=-20, hand=(0, -6)), P.fingers("R", (62, 66, 70, 72), thumb=(14, 34, 34)))
    if "books" in what: out["L"] = lambda P, ph: (P.shoulder("L", up=0, fwd=4), P.arm("L", (.26, -.10, -1), (-.42, -1.0, .24), pron=-75, hand=(12, -6)), P.fingers("L", (30, 32, 34, 38), thumb=(6, 14, 14)))
    if "bottle" in what: out["R"] = lambda P, ph: (P.shoulder("R", up=-3, fwd=2), P.arm("R", (-.16, -.02 - .10 * C(ph), -1), (-.03, -.28 - .16 * C(ph), -1), pron=12, hand=(8, 3)), P.fingers("R", (52, 56, 60, 62), thumb=(12, 26, 26)))
    if "backpack" in what and "L" not in out and c.get("strap"): out["L"] = lambda P, ph: (P.shoulder("L", up=2, fwd=8), P.arm("L", (.34, -.22, -1), (-.38, -.62, 1), pron=-105, hand=(28, 0)), P.fingers("L", (58, 64, 68, 70), thumb=(10, 26, 26)))
    return out


def wave(p, side, T, seed):
    f0 = standing(p, side, T, seed)
    def f(ph):
        t = ph * T; k = float(ss(.10, .70, t) * (1 - ss(T - .72, T - .10, t))); w = math.sin(2 * math.pi * (t - .62) / .44) * float(ss(.55, .75, t) * (1 - ss(T - .80, T - .55, t))); P = f0(ph)
        if k > 0: Q = f0(ph); Q.L["spine01"] = Q.L["spine01"] @ rot("y", 2.5); Q.L["head"] = Q.L["head"] @ rot("y", -4); Q.shoulder("R", up=9, fwd=4); Q.arm("R", (-.80, -.42, -.36), (-.18 - .34 * w, -.30, 1), pron=-85, hand=(-6 + 8 * w, 4 * w)); Q.fingers("R", (6, 8, 11, 15), close=.35, thumb=(-4, 4, 4)); I = np.eye(3); P.L = {n: B.slerp(P.L.get(n, I), Q.L.get(n, I), k) for n in {**P.L, **Q.L}}
        return P
    return f


def bench(D, P, k0, k1):
    """The seat during one step from k0 to k1 of sitting down: it comes along behind the thighs, so that the cloth lies flat between both as it does when people sit."""
    r = D.p.rig; m, n = 17, 15
    def at(k):
        G = r.fk(B.blend(P.L, k) if k < 1 else P.L, P.root * k); H, N = (sum(r.at(G, f"{b}.{sd}") for sd in "LR") / 2 for b in ("upperleg01", "lowerleg01")); l = np.linalg.norm(N - H); u = (N - H) / l; x, q = np.meshgrid(np.linspace(-.40, .40, m), np.linspace(-.05 - .17 * k, .78 * l, n)); return H + u * q.reshape(-1, 1) + V(0, -u[2], u[1]) * (.190 - .088 * float(ss(.1, 1, k))) + V(1, 0, 0) * x.reshape(-1, 1)
    i = np.arange(n * m).reshape(n, m); a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); D.slab = (at(k0), at(k1), np.r_[np.stack([a, c, b], 1), np.stack([a, d, c], 1)])


def blink(t, at, dur=.20):
    for a in at:
        x = (t - a) / dur
        if 0 <= x <= 1: return math.sin(math.pi * x ** .7) ** .8
    return 0.0


def script(kind, clip, p):
    """What a clip does: seconds, poses, moments a second, face (name -> weight as a function of time), up and down of the bag."""
    c = CAST[kind]; h = holds(c, clip); side = -1 if c["seed"] % 2 else 1; none = lambda t: 0
    lids = lambda at: {f"eye-{s}-closure": lambda t: blink(t, at) for s in ("left", "right")}
    if clip == "Walk": w = Walk(p, c["speed"], 26 / 24, hold=h, seed=c["seed"], arms=(1.0, .86) if c["seed"] % 2 else (.88, 1.0)); return 26 / 24, w.pose, FPS, lids([.45]), lambda ph: C(2 * ph - .16)
    if clip == "Idle": return 6.0, standing(p, side, 6.0, c["seed"], hold=h), 6, lids([1.2, 4.1]), none
    if clip in M.CLIPS and not (clip == "Talk" and h):       # the movements of the events
        T, f = M.CLIPS[clip](p, c["seed"]); at = np.random.default_rng(c["seed"]).uniform(.3, .7, 4); blinks = [T * (i + at[i % 4]) / max(1, round(T / 2.7)) for i in range(max(1, round(T / 2.7)))]; syl = lambda t: max(0, math.sin(2 * math.pi * t * 2.6) * math.sin(2 * math.pi * t * .9 + 1)); on = dict(Talk=(.3, 3.8), SitTalk=(.4, 3.9), Speak=(.6, 7.8), Serve=(2.7, 3.7)).get(clip); g = lids(blinks)
        if on: g |= {"mouth-open": lambda t: .32 * syl(t) * float(ss(on[0], on[0] + .3, t) * (1 - ss(on[1], on[1] + .4, t))), "mouth-parling": lambda t: .35 * syl(t + .1) * float(ss(on[0], on[0] + .3, t) * (1 - ss(on[1], on[1] + .4, t)))}
        if clip == "Eat": g["mouth-open"] = lambda t: .45 * float(ss(1.30, 1.5, t % 4) * (1 - ss(1.75, 1.95, t % 4))) + .10 * (.5 - .5 * math.cos(3 * math.pi * t)) * float(ss(2.1, 2.3, t % 4) * (1 - ss(3.7, 3.9, t % 4)))
        if clip == "Cheer": g["mouth-open"] = lambda t: .42 * (.5 - .5 * math.cos(2 * math.pi * t))
        return T, f, 24 if clip.startswith("Volley") else 12 if clip in ("Clap", "SitClap", "Cheer", "Serve", "Eat", "Talk") else 8, g, none
    if clip == "Talk":
        g = "L" if "R" in h else "R"; syl = lambda t: max(0, math.sin(2 * math.pi * t * 2.6) * math.sin(2 * math.pi * t * .9 + 1)) * float(ss(.4, .8, t % 7) * (1 - ss(4.6, 5.2, t % 7))); return 7.0, standing(p, side, 7.0, c["seed"], amount=0 if g in h else 1.0, gesture=g, hold=h), 12, {**lids([.9, 3.3, 5.8]), "mouth-open": lambda t: .30 * syl(t), "mouth-parling": lambda t: .35 * syl(t + .1), "eyebrows-left-up": lambda t: .35 * float(ss(1, 1.3, t) * (1 - ss(2, 2.5, t))), "eyebrows-right-up": lambda t: .35 * float(ss(1, 1.3, t) * (1 - ss(2, 2.5, t)))}, none
    if clip == "Wave": return 2.5, wave(p, side, 2.5, c["seed"]), 12, {**lids([1.9]), "mouth-corner-puller": lambda t: .35 * float(ss(.2, .7, t) * (1 - ss(2.0, 2.4, t)))}, none
    raise KeyError(clip)


class Moment:
    """Everything a trim needs to know about one instant."""
    def __init__(s, D, G, x, face, bounce):
        s.G = G; s.r = D.p.v + sum((D.face[k] * w for k, w in face.items() if w), 0); s.v = D.p.rig.skin(s.r, G); s.cloth = {n: D.relax[n] @ x[D.C.parts[n]] for n in D.g}; s.g = D.g; s.x = x; s._n = {}; s.bounce = bounce
        if D.hair:                                          # the solver keeps single hairs three millimetres off the cloth; collar and thickness of a lock need more
            i = D.C.parts["hair"]; q = x[i].reshape(*D.hair["shape"], 3); d = X.over_collar(D, s.cloth[D.top], K.lifted(q.reshape(-1, 3), s.cloth[D.top], D.g[D.top]["T"], .012, .05), .012).reshape(q.shape) - q
            for _ in range(2): d[:, 1:-1] = (d[:, :-2] + 2 * d[:, 1:-1] + d[:, 2:]) / 4
            s.x = x.copy(); s.x[i] = (q + d).reshape(-1, 3)
    def normal(s, n):
        if n not in s._n: s._n[n] = K.vnormals(s.cloth[n], s.g[n]["T"])
        return s._n[n]


def outfit(c):
    """What a person wears: garments as (name, cut, layer, fabric), the kind of shoes, the collar (see people_trim.collar), and what hangs on the clothes. The cuts follow the photographs in the notes; everybody wears clothes of the own size."""
    F, H, o = c["sex"] == "f", c["height"], c["outfit"]; big = max(0.0, c["girth"][1] - .5) * .02; leg = lambda **k: ("trousers", partial(K.trousers, **k), 0, {}); top = lambda name="shirt", **k: (name, partial(K.shirt, **k), 1, {}); hung = []; neck = None
    jeans = dict(rise=.215 if F else .200, ease_hip=.030 if F else .050, knee=.375 if F else .400, hem=.315 if F else .345, hem_z=.030, creased=1.0); slacks = dict(ease_hip=.060, knee=.42, hem=.36)
    tee = dict(ease=.10 + big if F else .13 + big, long=(.365 if F else .385) * H + .012, sleeve=.165 if F else .215, sleeve_w=.72, neck_d=.088, neck_w=.080 if F else .084, drop=.012, band=.020, creased=False)
    if o == "uniform" and F: G = [("skirt", partial(K.skirt, pleats=c.get("pleats", 4)), 0, {}), top("blouse", long=.445 + .2 * (H - 1.5), sleeve=.262, neck_d=.070, v_neck=.058, neck_w=.076, ease=.16 + big, sleeve_w=.68, band=.050, nip=.10, cuff=.054, tucks=[(x, -.21) for x in (.056, .064, .072, .080)])]; shoes = "flats"; neck = "blouse"; hung.append(X.hang_tie)
    elif o in ("uniform", "guard"): G = [leg(ease_hip=.055 + big), top(long=.362 * H, yoke=.085, ease=.15 + big, neck_d=.074, slit=.085)]; shoes = "leather"; neck = "shirt"
    elif o == "jersey": G = [leg(rise=.205, ease_hip=.13, hem=.60 if F else .64, cut=.055 if F else .015, creased=1.0), top(**{**tee, "ease": .17, "long": .405 * H, "sleeve": .215 if F else .250, "sleeve_w": .76, "neck_d": .080, "v_neck": .034})]; shoes = "sneakers"
    elif c.get("polo"): G = [leg(**slacks), top(long=.385 * H, ease=.12 + big, sleeve=.225, neck_d=.074, slit=.060, creased=False)]; shoes = "leather"; neck = "polo"
    elif c.get("blouse"): G = [leg(**slacks), top(**{**tee, "ease": .13 + big, "long": .375 * H, "sleeve": .235, "sleeve_w": .70, "neck_d": .080, "v_neck": .060, "waist_in": .012, "neck_w": .086})]; shoes = "flats"
    else: G = [leg(**jeans), top(**tee)]; shoes = "sneakers"
    return G, c.get("shoes", shoes), neck, hung


def dress(kind, log=print, hang=True, coarse=1.0):
    """Person with clothes, shoes and hanging hair, sewn in the rest pose. hang: simulate tie and ribbon as well. coarse: how much longer than usual the stitches are."""
    c = CAST[kind]; p = person(kind); F = c["sex"] == "f"; rng = np.random.default_rng(c["seed"]); t = time.time(); K.WORN = 5.0 if coarse < 1.3 else 2.0; G, how, neck, hung = outfit(c); G = [(n, partial(f, h=coarse * dict(skirt=.009, trousers=.008).get(n, .0055)), l, q) for n, f, l, q in G]; shoes, hide = X.shoes(p, how); p.neck_low = .150 if neck else .125; p.shoe = .0095 if how == "flats" else max(.012, -shoes[0][:, 2].min())
    if c.get("card", True): hung.append(partial(X.hang_lanyard, name=G[1][0]))
    v, q, uv, uq, wi, ww = shoes; tq = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; tq = tq[(tq[:, 0] != tq[:, 1]) & (tq[:, 1] != tq[:, 2]) & (tq[:, 0] != tq[:, 2])]; hair = None
    look = dict(c, id=kind)
    if F: sc, Gd, stray, hair = H.hanging(p, look, rng)
    D = K.Dressed(p, G, extra=None if how == "flats" else (v, tq, wi, ww), hair=hair, hung=hung if hang else (), log=log); D.shoes, D.shoe_kind, D.hide, D.kind, D.rng = shoes, how, hide, kind, rng; D.relax = {n: S.relaxer(g) for n, g in D.g.items()}; D.look = look; D.scalp = sc if F else L.Scalp(p); D.guides = Gd if F else None; D.face = {}
    D.neck = neck; [g.__setitem__("collared", bool(neck)) for g in D.g.values()]; D.top = G[1][0]; D.legs = G[0][0]; knee = p.rig.bn["lowerleg01.L"][0][2]; D.leg_top = knee - .055 if D.legs == "skirt" else knee + .12 if c["outfit"] == "jersey" else None          # where bare legs begin
    if log: log(f"[{kind}] dressed in {time.time() - t:.0f} s")
    return D


def record(D, clip):
    """Runs a clip through the cloth and returns its moments, closed into a loop, and its length in seconds."""
    D.clip = clip
    T, pose, rate, face, bounce = script(D.kind, clip, D.p); D.face = {k: D.p.target(f"expression/units/asian/{k}") for k in face}; n = int(round(T * rate)); sub = 3 if clip == "Walk" else max(1, int(round(48 / rate))); fps = rate * sub; t0 = time.time(); D.rewind(); fr = D.C.frame; D.C.frame = partial(fr, fps=fps); first = pose(0.0); lead = 2 if clip == "Walk" else 0; pre = n if clip == "Walk" else int(n * .30)
    go = lambda i: (lambda k: k * k * (3 - 2 * k))(i / 48); start = pose((-pre - 1) / n % 1 if clip != "Walk" else 0.0)
    for i in range(48):
        if clip in M.SEATED: bench(D, start, go(i), go(i + 1))
        D.step(start, go(i + 1))
    if clip in M.SEATED: bench(D, start, 1, 1)
    for i in range(20 if clip != "Walk" else 0): D.step(pose((-pre - 1) / n % 1), damp=.992)
    X, Gs = {}, {}
    for i in range(-pre - lead * n if clip == "Walk" else -pre, n):
        for j in range(sub): D.step(pose(((i - 1 + (j + 1) / sub) / n) % 1))
        X[i] = D.C.x.copy(); Gs[i] = D.G
    C_ = D.C; pull = lambda x: float(np.percentile(np.linalg.norm(x[C_.eE[:, 0]] - x[C_.eE[:, 1]], axis=1) / C_.eL, 99)); D.strain = max(pull(X[i]) for i in range(n))          # beyond about 1.45 the cloth has caught somewhere
    D.C.frame = fr; out = []
    for i in range(n): u = i / n; w = float(ss(.62, 1.0, (i + 1) / n)); x = X[i] * (1 - w) + X[i - n] * w if i - n in X and w > 0 else X[i]; t = u * T; out.append(Moment(D, Gs[i], x, {k: f(t) for k, f in face.items()}, bounce(u)))
    D.say(f"{D.kind} {clip}: {n} moments", t0); return out, T


# ---- clothes that are not the uniform
def shade(c): return c.get("shade", "#f0f1f2")               # colour of T-shirt, blouse or polo in renders; the page chooses its own


def panels(D, px=1300):
    """Pictures of the panels of all clothes that carry more than one colour: (garment, panel) -> file, corner and size on the cloth as the uv of build() counts it."""
    import people_web as W
    from PIL import Image
    c = CAST[D.kind]; w = object.__new__(W.Web); w.c, w.D, w.images, w.whole, w.dense = c, D, {}, True, 1.0; out = {}; os.makedirs(B.DIR, exist_ok=True); tint = L.lin(shade(c) if c["outfit"] != "jersey" else "#ffffff")
    for name, g in D.g.items():
        if c["outfit"] == "uniform" or (name == "trousers" and "jeans" not in c and c["outfit"] != "jersey"): continue
        for k, n in enumerate(g["names"]):
            P_ = np.concatenate(list(g["outline"][n].values())); lo, hi = P_.min(0) - .012, P_.max(0) + .012; sz = hi - lo; path = os.path.join(B.DIR, f"cloth_{D.kind}_{name}_{n}_{VERSION}.png"); W_, H_ = (sz * px).astype(int); out[(name, n)] = (path, lo + k * 1.37, sz)
            if os.path.exists(path): continue
            x, y = np.meshgrid(lo[0] + (np.arange(W_) + .5) / px, hi[1] - (np.arange(H_) + .5) / px); hit = np.ones((H_, W_), bool); col, _, al = w.finish(name, g, np.dstack([x, y]), np.full((H_, W_), k), hit, px); col = np.clip(col * (1 + (tint - 1) * al[..., None]), 0, 1); col = np.where(col <= .0031308, col * 12.92, 1.055 * col ** (1 / 2.4) - .055); tmp = f"{path}.{os.getpid()}.png"; Image.fromarray((col * 255 + .5).astype(np.uint8)).save(tmp); os.replace(tmp, path)
    return out


def worn(D, T, m0):
    """Cap and apron. They are laid out once, on the first moment, and then follow the head or the clothes under them."""
    import people_web as W
    c = CAST[D.kind]; w = object.__new__(W.Web); w.c, w.D, w.p, w.m, w.G, w.F, w.dense, w.bones, w.ix, w.parts, w.images = c, D, D.p, m0, m0.G, D.p.sex == "f", 1.0, {"head": None}, {"head": 0}, [], {}; got = []
    put = lambda mat, x, f, wt, colour, uv=None: got.append((np.asarray(x, float), np.asarray(f), colour)); one = lambda n, b: None; near = lambda x, rigid=False: None; h = D.p.rig.ix["head"]
    if c["outfit"] == "guard":
        w.cap(put, one)
        for x, f, colour in got: q = (x - m0.G[1][h]) @ m0.G[0][h]; T.add("@cloth" + (colour if isinstance(colour, str) else "#1a1d24"), lambda m, q=q: q @ m.G[0][h].T + m.G[1][h], f)
    if c["outfit"] == "vendor":
        cat = lambda m: np.concatenate([m.cloth[n] for n in D.g]); o = np.r_[0, np.cumsum([len(D.g[n]["x"]) for n in D.g])[:-1]]; tr = np.concatenate([D.g[n]["T"] + k for n, k in zip(D.g, o)]); w.apron_cloth(put, near)
        for x, f, colour in got: b = L.Bind(x, cat(m0), tr, None, .30); b.d[:, 2] = np.maximum(b.d[:, 2], 0) + .005; T.add("@cloth" + c["apron"], lambda m, b=b: b.at(cat(m)), f)


def holding(D, T):
    """Phone, meal or plate and ladle, for the clips that need them: the same things as on the page."""
    clip = getattr(D, "clip", None)
    if clip not in ("Phone", "Eat", "Serve"): return
    import people_web as W
    r = D.p.rig; w = object.__new__(W.Web); w.p, w.G, w.bones = D.p, r.fk({}), {"hand_L": None, "hand_R": None, "root": None}; w.ix = {n: i for i, n in enumerate(w.bones)}
    for q in W.items(w)["Item_" + clip]:
        k = int(q.w[0].argmax()); f = np.c_[q.T, q.T[:, 2]]; cols, inv = np.unique(np.round(q.col, 3), axis=0, return_inverse=True); of = inv.ravel()[q.T[:, 0]]
        for j, c in enumerate(cols):
            if not (of == j).any(): continue
            h = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055); us, i2 = np.unique(f[of == j], return_inverse=True); v = q.v[us]; b = r.ix["wrist.L" if k == 0 else "wrist.R"]; T.add("@#" + "".join(f"{int(round(z * 255)):02x}" for z in h) + ":.35", (lambda m, v=v: v) if k == 2 else (lambda m, v=v, b=b: r.skin(v, m.G, np.full((len(v), 1), b), np.ones((len(v), 1)))), i2.reshape(-1, 4))


def shod(D, T):
    """Shoes; sneakers have a body, a light sole and socks."""
    p, c = D.p, CAST[D.kind]; v, qs, uv, uqs, wi, ww = D.shoes; at = lambda m: p.rig.skin(v, m.G, wi, ww)
    if D.shoe_kind != "sneakers": T.add("flats" if D.shoe_kind == "flats" else "leather", at, qs, uv); return
    z = v[:, 2] - v[:, 2].min(); z = z[qs].mean(1); body, sole = [("#d9d9d6", "#f0efec"), ("#23252b", "#e4e3df"), ("#3b4558", "#e9e8e4"), ("#8f9296", "#efeeea")][c["seed"] % 4]
    for k, mt in ((z < .025, f"@{sole}:.55"), ((z >= .025) & (z <= .092), f"@{body}:.6"), ((z > .092) & (D.leg_top is not None), "@cloth#ecece9")):
        if k.any(): k = k & ((D.leg_top is not None) | (z < .070)); us, inv = np.unique(qs[k], return_inverse=True); T.add(mt, lambda m, us=us: at(m)[us], inv.reshape(-1, 4))


# ---- from moments to Blender
def zones(D):
    """Per vertex of the base mesh: oily skin, lips, dark scalp."""
    p, s = D.p, D.scalp; d = p.v - s.E; x, y, z = d.T; k = s.hh / .108; f = y < .02; g = lambda x0, z0, sx, sz: np.exp(-((np.abs(x) - x0 * k) / (sx * k)) ** 2 - ((z - z0 * k) / (sz * k)) ** 2) * f; oil = np.clip(g(0, -.030, .014, .022) + g(0, .048, .040, .020) * .8 + g(.040, -.024, .014, .012) * .6 + g(0, -.092, .014, .010) * .5, 0, 1)
    from PIL import Image
    a = np.asarray(Image.open(S.skin_picture(p.sex)).convert("RGB"), float); W = a.shape[0]; uv = np.zeros((len(p.v), 2)); uv[p.q.ravel()] = p.B.uv[p.quv.ravel()]; c = a[np.clip(((1 - uv[:, 1]) * W).astype(int), 0, W - 1), np.clip((uv[:, 0] * W).astype(int), 0, W - 1)]; r = c[:, 0] / np.maximum(c[:, 1], 1); lip = ss(1.52, 1.80, r) * (np.abs(x) < .034 * k) * (z < -.040 * k) * (z > -.090 * k) * f
    c = CAST[D.kind]; hd = p.part["head"] | p.part["neck"]; sh = (L.shade_m(s, c["hair"], p.v) if p.sex == "m" else ss(-.002, .012, s.inside(p.v)) * .82) * hd; ear = (np.abs(x) > s.ear[0] - .016) & (np.abs(z) < .034) & (np.abs(y - s.ear[1]) < .03); return np.stack([oil, lip, np.where(ear, 0, sh), np.ones(len(x))], 1)


def build(D, moments, seconds=None, name="p", fine=1.0):
    """Makes the objects of one person. With `seconds` the moments become a clip that loops; otherwise the first moment stands still. Returns the root."""
    p, c = D.p, CAST[D.kind]; F = p.sex == "f"; look = dict(c, id=D.kind, panels=panels(D)); uniform = c["outfit"] == "uniform"; rng = np.random.default_rng(c["seed"] + 5); mat = lambda n: S.material(n, look); m0 = moments[0]; frames = seconds * FPS if seconds else 0
    root = bpy.data.objects.new(name, None); root.empty_display_size = .2; bpy.context.scene.collection.objects.link(root); made = [root]
    def add(o, at=None):
        o.parent = o.parent or root; made.append(o)
        if seconds and at is not None: S.keys(o, [at(m) for m in moments], frames)
        return o
    # skin that shows
    f = np.setdiff1d(p.shown(.085, p.neck_low, D.leg_top), H.region(p)); q = p.q[f]; uq = p.quv[f]          # the head comes from people_face
    k = ~D.hide[q].all(1); q, uq = q[k], uq[k]          # skin reaches one row into the shoe
    use, inv = np.unique(q, return_inverse=True); at = lambda m: m.v[use]; o = add(S.mesh(name + "_skin", at(m0), [inv.reshape(-1, 4)], [mat("skin")], uv=p.B.uv[uq])); S.attribute(o, "rest", "FLOAT_VECTOR", (p.v - D.scalp.E)[use]); S.attribute(o, "zones", "FLOAT_COLOR", zones(D)[use]); md = o.modifiers.new("smooth", "SUBSURF"); md.levels = md.render_levels = 1; md.uv_smooth = "PRESERVE_BOUNDARIES"
    if seconds: S.keys(o, [at(m) for m in moments], frames)
    # clothes: one sheet each, with hems and collars folded in; no thickness is added elsewhere, cotton is thinner than a pixel
    faces, uvs, lines, idx, mats, off, tail, lin_, sharp = [[], []], [[], []], [[], []], [[], []], [], 0, sum(len(g["x"]) for g in D.g.values()), [], []
    for n, g in D.g.items():
        dist = S.distances(g).reshape(-1, 2); uv = (g.get("cuv", g["rest"]) + (np.arange(len(g["names"]))[g["tp"]] * 1.37)[:, None, None]).reshape(-1, 2); T = g["T"].ravel(); nm = np.array(g["names"])
        slot = {x: x for x in ("trousers", "skirt")}.get(g["kind"]); per = [f"@{n}/{x}" for x in nm] if (n, nm[0]) in look["panels"] else [slot or (("collar_f" if n == "blouse" else "collar") if x == "collar" else "blouse_sleeve" if n == "blouse" and x.startswith("sleeve") else n) for x in nm]; mats += [x for x in dict.fromkeys(per) if x not in mats]; of = np.array([mats.index(x) for x in per]); Q4, Q3 = S.quads(g); fold, in3, in4, c3, c4 = X.lining(g, dist.reshape(-1, 3, 2))
        for j, fc, cn in ((0, T[Q4] + off, Q4), (1, T[Q3] + off, Q3), (1, in3 + tail, c3), (0, in4 + tail, c4)): faces[j].append(fc); uvs[j].append(uv[cn]); lines[j].append(dist[cn]); idx[j].append(of[g["tp"][cn[:, 0] // 3]] if len(cn) else np.zeros(0, int))
        sharp += [(p_ + off, q_ + off) for p_, q_ in g.get("sharp", ())]; lin_.append((n, fold)); tail += in4.max() + 1; off += len(g["x"])
    at = lambda m: np.concatenate([m.cloth[n] for n in D.g] + [f(m.cloth[n], m.normal(n)) for n, f in lin_]); cat = lambda a: [np.concatenate(x) for x in a]; o = add(S.mesh(name + "_cloth", at(m0), cat(faces), [mat(x) for x in mats], np.concatenate(cat(idx)), np.concatenate([a.reshape(-1, 2) for a in cat(uvs)]), layers={"lines": np.concatenate([a.reshape(-1, 2) for a in cat(lines)])}), at); S.sharpen(o, sharp)
    # solid bits
    T = X.Trim(); shod(D, T); top = D.top
    if D.neck: T.add("collar_f" if D.neck == "blouse" else "collar" if D.neck == "shirt" else "@cloth" + shade(c), *X.collar(D, D.neck))
    if "tie" in D.hung: X.tie(D, T)
    if "skirt" in D.g: g = D.g["skirt"]; r = int(g["info"]["rows"] * .80) * g["info"]["cols"]; k = g["info"]["cols"]; T.add("lining", lambda m: (lambda a: np.r_[a, a.mean(0)[None]])(m.cloth["skirt"][r:r + k] * V(.985, .985, 1)), np.stack([np.arange(k), (np.arange(k) + 1) % k, np.full(k, k), np.full(k, k)], 1))
    if uniform and not F: X.polo(D, T)
    worn(D, T, m0); holding(D, T)
    X.core(D, T)
    if "lanyard" in D.hung: X.lanyard(D, T, c.get("lanyard", "lanyard"))
    if c.get("watch", not F): L.watch(D, T)
    carry = c.get("carry", ()); clip = getattr(D, "clip", None)
    if clip in M.CLIPS and not (clip == "Talk" and holds(c, clip)): carry = tuple(x for x in carry if x == "backpack")          # both hands are needed
    if "backpack" in carry: L.backpack(D, T, top, c.get("bag", "bag_a"))
    for x in ("phone", "bottle"):
        if x in carry: L.held(D, T, x)
    if "books" in carry: L.books(D, T, top)
    if "umbrella" in carry: L.umbrella(D, T, c.get("umbrella", "umbrella_a"))
    if c.get("glasses"): L.glasses(D, T)
    P = p.rig; head = P.ix["head"]
    names, vs, fs, ix, us, ls_, o_ = [], [], [], [], [], [], 0
    for mt, fn, fc, uv_, ln_ in T.items:
        x = fn(m0); vs.append(len(x)); fc = fc if fc.shape[1] == 4 else np.c_[fc, fc[:, 2]]; fs.append(fc + o_); o_ += len(x); names.append(mt) if mt not in names else None; ix.append(np.full(len(fc), names.index(mt))); us.append(np.asarray(uv_)[fc] if uv_ is not None and mt not in ("leather",) else np.zeros((*fc.shape, 2))); ls_.append(np.asarray(ln_)[fc] if ln_ is not None else np.full((*fc.shape, 2), .5))
    at = lambda m: np.concatenate([q[1](m) for q in T.items]); o = add(S.mesh(name + "_trim", at(m0), [np.concatenate(fs)], [mat(x) for x in names], np.concatenate(ix), np.concatenate(us).reshape(-1, 2), layers={"lines": np.concatenate(ls_).reshape(-1, 2)}), at); i = np.empty(len(o.data.polygons), int); o.data.polygons.foreach_get("material_index", i); o.data.polygons.foreach_set("use_smooth", ~np.isin(i, [k for k, x in enumerate(names) if x in ("folder", "book_a", "book_b", "phone", "screen", "card", "holder", "clip", "lens")]))          # flat covers and glass
    # hair is fixed to the head; what hangs follows its guides
    hd = bpy.data.objects.new(name + "_head", None); hd.empty_display_size = .1; bpy.context.scene.collection.objects.link(hd); hd.parent = root; made.append(hd); a = P.bn["head"][0]; pose = [(m.G[0][head], m.G[1][head]) for m in moments]
    if seconds: S.turnlist(hd, pose, frames)
    else: hd.rotation_mode = "QUATERNION"; hd.rotation_quaternion = B.quat(pose[0][0])[0]; hd.location = pose[0][1]
    made += H.head(D, moments, root, name, seconds, fine) + H.hair(D, moments, hd, name, seconds, fine)
    return root, made


# ---- stored people
def cache(job): return os.path.join(B.DIR, job.replace(":", "_") + f"_{VERSION}.blend")


def jobs(what="all"):
    """The clips that film.py (film) and b_people.STILLS (stills) show, or both."""
    out = []
    if what != "stills": import film; out += [f"{q[0]}:{q[1]}" for s in film.shots().values() for q in s["people"]]
    if what != "film": import b_people; out += [f"{r[0]}:{r[1]}" for v in b_people.STILLS.values() for g in v for r in g]
    return sorted(set(out))


def store(job, objects):
    path = cache(job); os.makedirs(B.DIR, exist_ok=True); tmp = f"{path}.{os.getpid()}.blend"; bpy.data.libraries.write(tmp, set(objects), fake_user=False, compress=True); os.replace(tmp, path)
    for f in os.listdir(B.DIR):                             # caches of older versions are of no use
        if f.startswith(job.replace(":", "_") + "_") and f.endswith(".blend") and VERSION not in f and f.count("_") == os.path.basename(path).count("_"): os.remove(os.path.join(B.DIR, f))
    print(f"stored {path} {os.path.getsize(path) / 1e6:.1f} MB", flush=True)


def recorded(kind, clip, worn):
    """(person, moments, seconds) of a clip with fine cloth; where that gets caught between arm and body, with longer stitches, which slip out. worn: people dressed before, by length of stitch."""
    for h in (1.0, 1.4, 1.8):
        if h not in worn: worn[h] = dress(kind, coarse=h)
        D = worn[h]; m, T = record(D, clip); print(f"{kind} {clip}: stitches x {h}, pulled by {D.strain:.2f}", flush=True)
        if D.strain < 1.45: break
    return D, m, T


def make(group):
    """All wanted jobs of one person, so that sewing is done only once."""
    kind = group[0].split(":")[0]; worn = {}
    for j in group: bpy.ops.wm.read_factory_settings(use_empty=True); clip = j.split(":")[1]; D, m, T = recorded(kind, clip, worn); root, made = build(D, m, T, j.replace(":", "_")); store(j, made)


def caches(want):
    want = [j for j in (jobs(*want) if len(want) < 2 and ":" not in "".join(want) else want) if not os.path.exists(cache(j))]; groups = {}
    for j in sorted(want, key=lambda j: j[0] == "m"): groups.setdefault(j.split(":")[0], []).append(j)          # women take twice as long, so they start first
    if not groups: print("people are ready"); return
    for f in ("human.json", "targets.bin"): B.source(f)
    run = [[sys.executable, os.path.abspath(__file__), "--make", *g] for g in groups.values()]; n = max(1, int(os.environ.get("NEU_JOBS", os.cpu_count() or 1))); live = []; bad = 0
    if len(run) == 1: make(next(iter(groups.values()))); return
    while run or live:
        while run and len(live) < n: live.append(subprocess.Popen(run.pop(0), env={**os.environ, "OMP_NUM_THREADS": "1"}))
        time.sleep(1); bad += sum(p.poll() not in (None, 0) for p in live); live = [p for p in live if p.poll() is None]
    if bad: raise SystemExit(f"{bad} people failed")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--caches"]: caches(a[1:])
    elif a[:1] == ["--make"]: make(a[1:])
    elif a[:1] == ["--web"]: import people_web; people_web.main(a[1:])
    else: print(__doc__)

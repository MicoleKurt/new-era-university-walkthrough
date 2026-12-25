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
import people_look as L
import people_scene as S
from people_body import C, V, Person, Poser, Sn, Walk, n_, rot, ss, standing

FPS = 24
VERSION = hashlib.sha1(b"".join(open(os.path.join(HERE, f), "rb").read() for f in ("people.py", "people_body.py", "people_cloth.py", "people_look.py", "people_scene.py"))).hexdigest()[:10]

# Faces are mixtures of MakeHuman's morphs chosen by eye for this cast; they follow no real person.
# race: shares of asian, caucasian and african features. face: further morphs. tone: colour of the cheek in neutral light.
CAST = {
    "f1": dict(sex="f", height=1.58, race=(.56, .26, .18), age=25, weight=.46, muscle=.40, tone="#aa7d5f", hair="long", brow=1, makeup=.45, speed=1.18, seed=1, melanin=.90, note="long straight hair", card=False,
               face={"head/head-oval": .55, "head/head-scale-vert-more": .12, "cheek/?-cheek-bones-out": .15, "chin/chin-width-min": .30, "chin/chin-prominent-more": .10, "eyes/?-eye-size-big": .22, "eyes/?-eye-height2-max": .15, "eyes/?-eye-corner2-up": .15, "eyebrows/eyebrows-trans-vert-more": .20, "nose/nose-scale-horiz-decr": .30, "nose/nose-scale-vert-decr": .15, "nose/nose-point-up": .20, "nose/nose-hump-lesshump": .3, "mouth/mouth-lowerlip-volume-inflate": .35, "mouth/mouth-upperlip-volume-inflate": .30, "mouth/mouth-scale-horiz-decr": .10, "mouth/mouth-angles-up": .30, "head/head-age-less": .10, "forehead/forehead-scale-vert-less": .20}),
    "m1": dict(sex="m", height=1.71, race=(.54, .26, .20), age=25, weight=.40, muscle=.46, tone="#a57b5e", hair="crop", brow=4, speed=1.30, seed=2, melanin=.92, note="skin fade, ID card, watch",
               face={"chin/chin-jaw-drop-less": .20, "chin/chin-width-max": .10, "chin/chin-prominent-more": .25, "cheek/?-cheek-bones-out": .25, "cheek/?-cheek-volume-deflate": .20, "eyes/?-eye-size-big": .22, "eyebrows/eyebrows-trans-vert-less": .15, "nose/nose-hump-lesshump": .2, "nose/nose-width1-min": .2, "nose/nose-scale-horiz-decr": .22, "nose/nose-scale-vert-decr": .10, "mouth/mouth-angles-up": .30, "mouth/mouth-scale-vert-incr": .10, "head/head-age-less": .25, "head/head-rectangular": .15, "neck/neck-scale-horiz-more": .10}),
    "f2": dict(sex="f", height=1.55, race=(.46, .20, .34), age=25, weight=.58, muscle=.40, tone="#9b6646", hair="shoulder", brow=3, makeup=.25, speed=1.14, seed=3, melanin=.91, card=False, carry=("backpack",), bag="bag_b", strap=True, note="shoulder-length hair, blue backpack",
               face={"head/head-round": .45, "head/head-scale-vert-more": .10, "cheek/?-cheek-volume-inflate": .15, "chin/chin-width-min": .10, "eyes/?-eye-size-big": .20, "eyebrows/eyebrows-angle-down": .15, "nose/nose-width2-max": .20, "nose/nose-scale-vert-decr": .10, "mouth/mouth-scale-horiz-incr": .20, "mouth/mouth-lowerlip-volume-inflate": .30, "mouth/mouth-upperlip-volume-inflate": .30, "mouth/mouth-angles-up": .40, "forehead/forehead-scale-vert-less": .25}),
    "f3": dict(sex="f", height=1.63, race=(.60, .30, .10), age=26, weight=.40, muscle=.45, tone="#b57c58", hair="pony", brow=2, makeup=.35, speed=1.22, seed=5, melanin=.88, redness=.45, carry=("books",), note="ponytail, books on her arm, ID card",
               face={"head/head-diamond": .35, "head/head-scale-vert-more": .20, "cheek/?-cheek-bones-out": .35, "chin/chin-width-min": .35, "chin/chin-prominent-more": .20, "eyes/?-eye-size-big": .15, "eyes/?-eye-corner2-up": .30, "eyebrows/eyebrows-angle-up": .20, "nose/nose-scale-horiz-decr": .35, "nose/nose-scale-vert-incr": .10, "mouth/mouth-lowerlip-volume-inflate": .20, "mouth/mouth-angles-up": .25}),
    "f4": dict(sex="f", height=1.52, race=(.72, .18, .10), age=25, weight=.50, muscle=.38, tone="#b88863", hair="bob", brow=7, makeup=.50, speed=1.12, seed=6, melanin=.85, redness=.5, card=False, carry=("phone",), watch=True, note="short bob, reads her phone",
               face={"head/head-oval": .20, "head/head-round": .25, "head/head-scale-vert-more": .10, "cheek/?-cheek-volume-inflate": .08, "chin/chin-width-min": .20, "eyes/?-eye-size-big": .22, "eyes/?-eye-epicanthus-in": .20, "eyebrows/eyebrows-trans-vert-more": .25, "nose/nose-scale-vert-decr": .20, "nose/nose-point-up": .20, "nose/nose-scale-horiz-decr": .15, "mouth/mouth-scale-horiz-decr": .15, "mouth/mouth-lowerlip-volume-inflate": .35, "mouth/mouth-angles-up": .35}),
    "f5": dict(sex="f", height=1.60, race=(.50, .22, .28), age=27, weight=.48, muscle=.42, tone="#ad7450", hair="bangs", brow=5, makeup=.30, speed=1.16, seed=8, melanin=.91, carry=("umbrella",), umbrella="umbrella_a", note="long hair with a fringe, umbrella, ID card",
               face={"head/head-oval": .35, "head/head-rectangular": .15, "cheek/?-cheek-bones-out": .15, "chin/chin-height-max": .15, "eyes/?-eye-size-big": .10, "eyes/?-eye-height2-max": .10, "nose/nose-width1-max": .15, "nose/nose-hump-lesshump": .2, "mouth/mouth-upperlip-volume-inflate": .35, "mouth/mouth-lowerlip-volume-inflate": .25, "mouth/mouth-scale-horiz-incr": .10, "mouth/mouth-angles-up": .45}),
    "m2": dict(sex="m", height=1.67, race=(.42, .20, .38), age=26, weight=.50, muscle=.55, tone="#8d5b3d", hair="side", brow=6, speed=1.26, seed=4, melanin=.93, card=False, carry=("backpack",), bag="bag_a", note="side parting, backpack",
               face={"head/head-square": .30, "chin/chin-width-max": .25, "chin/chin-prominent-more": .20, "cheek/?-cheek-volume-deflate": .10, "eyes/?-eye-size-big": .15, "eyebrows/eyebrows-trans-vert-less": .25, "nose/nose-width2-max": .25, "nose/nose-scale-vert-decr": .10, "mouth/mouth-scale-horiz-incr": .20, "mouth/mouth-lowerlip-volume-inflate": .25, "mouth/mouth-angles-up": .35}),
    "m3": dict(sex="m", height=1.74, race=(.66, .26, .08), age=24, weight=.34, muscle=.42, tone="#bd8a63", hair="curtain", brow=1, speed=1.34, seed=7, melanin=.87, redness=.45, carry=("bottle",), note="parted fringe, water bottle, ID card",
               face={"head/head-oval": .40, "chin/chin-width-min": .15, "chin/chin-prominent-more": .15, "cheek/?-cheek-bones-out": .20, "cheek/?-cheek-volume-deflate": .25, "eyes/?-eye-corner2-up": .20, "nose/nose-scale-horiz-decr": .25, "nose/nose-scale-vert-incr": .10, "mouth/mouth-lowerlip-volume-inflate": .15, "mouth/mouth-angles-up": .30, "head/head-age-less": .10}),
    "m4": dict(sex="m", height=1.64, race=(.50, .18, .32), age=27, weight=.64, muscle=.52, tone="#9a6846", hair="short", brow=9, speed=1.20, seed=10, melanin=.93, watch=False, glasses=True, build={}, note="cropped hair, glasses, ID card",
               face={"head/head-round": .40, "head/head-fat": .15, "chin/chin-width-max": .15, "cheek/?-cheek-volume-inflate": .15, "eyes/?-eye-size-big": .10, "eyebrows/eyebrows-angle-down": .10, "nose/nose-width2-max": .20, "nose/nose-volume-potato": .15, "mouth/mouth-lowerlip-volume-inflate": .20, "mouth/mouth-angles-up": .45}),
    "m5": dict(sex="m", height=1.77, race=(.48, .38, .14), age=25, weight=.42, muscle=.58, tone="#b27d57", hair="quiff", brow=12, speed=1.32, seed=9, melanin=.90, card=False, carry=("backpack", "phone"), bag="bag_black", note="hair brushed up, black backpack, phone",
               face={"head/head-rectangular": .30, "chin/chin-width-max": .15, "chin/chin-prominent-more": .35, "chin/chin-height-max": .10, "cheek/?-cheek-bones-out": .30, "cheek/?-cheek-volume-deflate": .20, "eyebrows/eyebrows-trans-vert-less": .25, "nose/nose-scale-vert-incr": .15, "nose/nose-scale-horiz-decr": .20, "mouth/mouth-scale-horiz-incr": .10, "mouth/mouth-angles-up": .25}),
}
SLIM = {"torso/torso-scale-horiz-decr": .22, "measure/measure-shoulder-decrease": .25}


def person(kind):
    c = CAST[kind]; d = dict(c.get("build", SLIM) if c["sex"] == "m" else {}); d.update(c["face"]); d.update({f"expression/units/asian/{k}": w for k, w in c.get("smile", {"mouth-corner-puller": .20, "mouth-compression": .16}).items()})
    return Person(c["sex"], c["height"], dict(zip(("asian", "caucasian", "african"), c["race"])), detail=d, age=c["age"], weight=c["weight"], muscle=c["muscle"], prop=c.get("prop", .45), cup=0.0)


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


SEAT = .44                                                  # height of the benches that people sit on


def sitting(p, T, seed, hold=None):
    """On a bench without a back: feet on the ground, forearms on the thighs, breath and small looks. For men only: pleats that are pressed between thighs and seat do not come to rest."""
    r = p.rig; n = np.random.default_rng(seed + 60).uniform(-1, 1, 12); hold = hold or {}; hip, knee, ank = (r.bn[f"{x}.L"][0] for x in ("upperleg01", "lowerleg01", "foot")); thigh = np.linalg.norm(knee - hip); z = SEAT + .092
    def f(ph):
        br = Sn(ph * 2); look = 5 * n[0] + 5 * Sn(ph + n[1]); P = Poser(r, (0, 0, z - hip[2])); P.trunk(hips=(-10, 0, 2 * n[2]), bend=(17 - .5 * br, 2 * n[3], 0), chest=(6 - .8 * br, 0, 2 * n[4]), neck=(2, 0, look * .5), head=(2 * n[5], 2 * n[6], look * .6))
        for sd, sg in (("L", 1), ("R", -1)): P.leg(sd, (sg * .135, hip[1] - thigh * .97 + (.05 * sg * n[7]), ank[2] + p.shoe), yaw=8, knee_out=7)
        for sd, sg in (("L", 1), ("R", -1)):
            P.shoulder(sd, up=-3 + .5 * br, fwd=5)
            if sd in hold: hold[sd](P, ph)
            else: P.reach_arm(sd, (sg * .085, hip[1] - .235, z + .098), (sg * .8, .5, -.15), pron=62, hand=(4, 0)); P.fingers(sd, (16, 20, 24, 28), close=.95, thumb=(10, 14, 14))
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
    if clip == "Talk":
        g = "L" if "R" in h else "R"; syl = lambda t: max(0, math.sin(2 * math.pi * t * 2.6) * math.sin(2 * math.pi * t * .9 + 1)) * float(ss(.4, .8, t % 7) * (1 - ss(4.6, 5.2, t % 7))); return 7.0, standing(p, side, 7.0, c["seed"], amount=0 if g in h else 1.0, gesture=g, hold=h), 12, {**lids([.9, 3.3, 5.8]), "mouth-open": lambda t: .30 * syl(t), "mouth-parling": lambda t: .35 * syl(t + .1), "eyebrows-left-up": lambda t: .35 * float(ss(1, 1.3, t) * (1 - ss(2, 2.5, t))), "eyebrows-right-up": lambda t: .35 * float(ss(1, 1.3, t) * (1 - ss(2, 2.5, t)))}, none
    if clip == "Sit": return 6.0, sitting(p, 6.0, c["seed"], hold=h), 6, lids([1.2, 4.1]), none
    if clip == "Wave": return 2.5, wave(p, side, 2.5, c["seed"]), 12, {**lids([1.9]), "mouth-corner-puller": lambda t: .35 * float(ss(.2, .7, t) * (1 - ss(2.0, 2.4, t)))}, none
    raise KeyError(clip)


class Moment:
    """Everything a trim needs to know about one instant."""
    def __init__(s, D, G, x, face, bounce): s.G = G; s.v = D.p.rig.skin(D.p.v + sum((D.face[k] * w for k, w in face.items() if w), 0), G); s.cloth = {n: D.relax[n] @ x[D.C.parts[n]] for n in D.g}; s.g = D.g; s.x = x; s._n = {}; s.bounce = bounce
    def normal(s, n):
        if n not in s._n: s._n[n] = K.vnormals(s.cloth[n], s.g[n]["T"])
        return s._n[n]


def dress(kind, log=print):
    """Person with uniform, shoes and hanging hair, sewn in the rest pose."""
    c = CAST[kind]; p = person(kind); F = c["sex"] == "f"; rng = np.random.default_rng(c["seed"]); t = time.time()
    if F: fl = L.flats_f(p); p.shoe = .0095; shoes = fl[:6]; hide = fl[6]; G = [("skirt", partial(K.skirt, pleats=c.get("pleats", 8), kind=c.get("pleat", "box")), 0, {}), ("blouse", partial(K.shirt, collar="flat", long=.44 + .02 * (c["height"] - 1.5) * 10, sleeve=.265, collar_h=.064, neck_d=.072, slit=.02, ease=.15, flare=.010, sleeve_w=.66), 1, {})]
    else: shoes = L.shoes_m(p); p.shoe = max(.012, -shoes[0][:, 2].min()); hide = None; G = [("trousers", K.trousers, 0, {}), ("shirt", partial(K.shirt, long=.415 * c["height"] - .005), 1, {})]
    v, q, uv, uq, wi, ww = shoes; tq = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; tq = tq[(tq[:, 0] != tq[:, 1]) & (tq[:, 1] != tq[:, 2]) & (tq[:, 0] != tq[:, 2])]; hair = None
    if F: sc, Gd, hang, hair = long_hair(p, c["hair"], rng)
    D = K.Dressed(p, G, extra=None if F else (v, tq, wi, ww), hair=hair, log=log); D.shoes, D.hide, D.kind, D.rng = shoes, hide, kind, rng; D.relax = {n: S.relaxer(g) for n, g in D.g.items()}; D.scalp = sc if F else L.Scalp(p); D.guides = Gd if F else None; D.face = {}
    if log: log(f"[{kind}] dressed in {time.time() - t:.0f} s")
    return D


def record(D, clip):
    """Runs a clip through the cloth and returns its moments, closed into a loop, and its length in seconds."""
    T, pose, rate, face, bounce = script(D.kind, clip, D.p); D.face = {k: D.p.target(f"expression/units/asian/{k}") for k in face}; n = int(round(T * rate)); sub = 3 if clip == "Walk" else max(1, int(round(48 / rate))); fps = rate * sub; t0 = time.time(); D.rewind(); fr = D.C.frame; D.C.frame = partial(fr, fps=fps); first = pose(0.0); lead = 2 if clip == "Walk" else 0; pre = n if clip == "Walk" else int(n * .30)
    go = lambda i: (lambda k: k * k * (3 - 2 * k))(i / 48); start = pose((-pre - 1) / n % 1 if clip != "Walk" else 0.0)
    for i in range(48):
        if clip == "Sit": bench(D, start, go(i), go(i + 1))
        D.step(start, go(i + 1))
    if clip == "Sit": bench(D, start, 1, 1)
    for i in range(20 if clip != "Walk" else 0): D.step(pose((-pre - 1) / n % 1), damp=.992)
    X, Gs = {}, {}
    for i in range(-pre - lead * n if clip == "Walk" else -pre, n):
        for j in range(sub): D.step(pose(((i - 1 + (j + 1) / sub) / n) % 1))
        X[i] = D.C.x.copy(); Gs[i] = D.G
    D.C.frame = fr; out = []
    for i in range(n): u = i / n; w = float(ss(.62, 1.0, (i + 1) / n)); x = X[i] * (1 - w) + X[i - n] * w if i - n in X and w > 0 else X[i]; t = u * T; out.append(Moment(D, Gs[i], x, {k: f(t) for k, f in face.items()}, bounce(u)))
    D.say(f"{D.kind} {clip}: {n} moments", t0); return out, T


# ---- from moments to Blender
def zones(D):
    """Per vertex of the base mesh: oily skin, lips, dark scalp."""
    p, s = D.p, D.scalp; d = p.v - s.E; x, y, z = d.T; k = s.hh / .108; f = y < .02; g = lambda x0, z0, sx, sz: np.exp(-((np.abs(x) - x0 * k) / (sx * k)) ** 2 - ((z - z0 * k) / (sz * k)) ** 2) * f; oil = np.clip(g(0, -.030, .014, .022) + g(0, .048, .040, .020) * .8 + g(.040, -.024, .014, .012) * .6 + g(0, -.092, .014, .010) * .5, 0, 1)
    from PIL import Image
    a = np.asarray(Image.open(S.skin_picture(p.sex)).convert("RGB"), float); W = a.shape[0]; uv = np.zeros((len(p.v), 2)); uv[p.q.ravel()] = p.B.uv[p.quv.ravel()]; c = a[np.clip(((1 - uv[:, 1]) * W).astype(int), 0, W - 1), np.clip((uv[:, 0] * W).astype(int), 0, W - 1)]; r = c[:, 0] / np.maximum(c[:, 1], 1); lip = ss(1.52, 1.80, r) * (np.abs(x) < .034 * k) * (z < -.040 * k) * (z > -.090 * k) * f
    c = CAST[D.kind]; hd = p.part["head"] | p.part["neck"]; sh = (L.shade_m(s, c["hair"], p.v) if p.sex == "m" else ss(-.002, .012, s.inside(p.v)) * .82) * hd; ear = (np.abs(x) > s.ear[0] - .016) & (np.abs(z) < .034) & (np.abs(y - s.ear[1]) < .03); return np.stack([oil, lip, np.where(ear, 0, sh), np.ones(len(x))], 1)


def build(D, moments, seconds=None, name="p", fine=1.0):
    """Makes the objects of one person. With `seconds` the moments become a clip that loops; otherwise the first moment stands still. Returns the root."""
    p, c = D.p, CAST[D.kind]; F = p.sex == "f"; look = dict(c, id=D.kind); rng = np.random.default_rng(c["seed"] + 5); mat = lambda n: S.material(n, look); m0 = moments[0]; frames = seconds * FPS if seconds else 0
    root = bpy.data.objects.new(name, None); root.empty_display_size = .2; bpy.context.scene.collection.objects.link(root); made = [root]
    def add(o, at=None):
        o.parent = o.parent or root; made.append(o)
        if seconds and at is not None: S.keys(o, [at(m) for m in moments], frames)
        return o
    # skin that shows
    f = p.shown(.125 if F else .115, .055 if F else .120, (p.rig.bn["lowerleg01.L"][0][2] - .105 + .05) if F else None); q = p.q[f]; uq = p.quv[f]
    if D.hide is not None: k = ~D.hide[q].all(1); q, uq = q[k], uq[k]          # skin reaches one row into the shoe
    use, inv = np.unique(q, return_inverse=True); at = lambda m: m.v[use]; o = add(S.mesh(name + "_skin", at(m0), [inv.reshape(-1, 4)], [mat("skin")], uv=p.B.uv[uq])); S.attribute(o, "rest", "FLOAT_VECTOR", (p.v - D.scalp.E)[use]); S.attribute(o, "zones", "FLOAT_COLOR", zones(D)[use]); md = o.modifiers.new("smooth", "SUBSURF"); md.levels = md.render_levels = 1; md.uv_smooth = "PRESERVE_BOUNDARIES"
    if seconds: S.keys(o, [at(m) for m in moments], frames)
    # clothes
    at = lambda m: np.concatenate([m.cloth[n] for n in D.g]); faces, uvs, lines, idx, mats, off = [[], []], [[], []], [[], []], [[], []], [], 0
    for n, g in D.g.items():
        dist = S.distances(g).reshape(-1, 2); uv = (g.get("cuv", g["rest"]) + (np.arange(len(g["names"]))[g["tp"]] * 1.37)[:, None, None]).reshape(-1, 2); T = g["T"].ravel(); nm = np.array(g["names"])
        slot = {x: x for x in ("trousers", "skirt")}.get(g["kind"]); per = [slot or ("collar" if x == "collar" else "blouse_sleeve" if n == "blouse" and x.startswith("sleeve") else n) for x in nm]
        for j, Q in enumerate(S.quads(g)):
            faces[j].append(T[Q] + off); uvs[j].append(uv[Q]); lines[j].append(dist[Q]); tp = g["tp"][Q[:, 0] // 3] if len(Q) else np.zeros(0, int)
            for x in per:
                if x not in mats: mats.append(x)
            idx[j].append(np.array([mats.index(x) for x in per])[tp])
        off += len(g["x"])
    cat = lambda a: [np.concatenate(x) for x in a]; o = add(S.mesh(name + "_cloth", at(m0), cat(faces), [mat(x) for x in mats], np.concatenate(cat(idx)), np.concatenate([a.reshape(-1, 2) for a in cat(uvs)]), layers={"lines": np.concatenate([a.reshape(-1, 2) for a in cat(lines)])}), at); md = o.modifiers.new("cloth", "SOLIDIFY"); md.thickness = .0011; md.offset = -1; md.use_rim = True
    # solid bits
    T = L.Trim(); v, qs, uv, uqs, wi, ww = D.shoes; soc = "strap" if F else None; T.add("flats" if F else "leather", lambda m: p.rig.skin(v, m.G, wi, ww), qs, uv)
    if F:
        L.blouse_trim(D, T); g = D.g["skirt"]; r = int(g["info"]["rows"] * .80) * g["info"]["cols"]; k = g["info"]["cols"]; T.add("lining", lambda m: (lambda a: np.r_[a, a.mean(0)[None]])(m.cloth["skirt"][r:r + k] * V(.985, .985, 1)), np.stack([np.arange(k), (np.arange(k) + 1) % k, np.full(k, k), np.full(k, k)], 1))
    else: L.polo_trim(D, T)
    top = "blouse" if F else "shirt"
    if c.get("card", True): L.lanyard(D, T, top, c.get("lanyard", "lanyard"))
    if c.get("watch", not F): L.watch(D, T)
    carry = c.get("carry", ())
    if "backpack" in carry: L.backpack(D, T, top, c.get("bag", "bag_a"))
    for x in ("phone", "bottle"):
        if x in carry: L.held(D, T, x)
    if "books" in carry: L.books(D, T, top)
    if "umbrella" in carry: L.umbrella(D, T, c.get("umbrella", "umbrella_a"))
    if c.get("glasses"): L.glasses(D, T)
    P = p.rig; head = P.ix["head"]; st = lambda m, x: P.at(m.G, "head", x); Es = [p.v[p.B.joints[f"eye.{x}____head"]].mean(0) for x in "LR"]; R = np.linalg.norm(p.v[np.unique(p.B.q[p.B.group("helper-l-eye")])] - Es[0], axis=1).mean() * .985
    for nm, cor in (("eye", False), ("cornea", True)):
        ev, ef, euv = L.eyeball(R, cor)
        for e, sg in zip(Es, (1, -1)): x = e + ev @ rot("z", -2.0 * sg).T; T.add(nm, lambda m, x=x: st(m, x), ef, euv)
    vl, fl, rl = L.lashes(p, rng, **(dict(upper=100) if F else dict(upper=64, lower=9, long=.70, thick=.00009))); vb, fb, rb = L.brows(p, D.scalp, c["brow"], rng, n=300 if F else 380, dark=.95 if F else 1.15, long=.0066 if F else .0078); lid = np.r_[p.q[:, [0, 1, 2]], p.q[:, [0, 2, 3]]][np.r_[p.part["head"][p.q].all(1), p.part["head"][p.q].all(1)]]; ls = np.concatenate([L.card(f"helper-{s}-eyelashes-{k}", s)[0] for s in "lr" for k in (1, 2)]); bl, bb = L.Bind(vl, p.v, ls, rl), L.Bind(vb, p.v, lid, rb); T.add("lash", lambda m: bl.at(m.v), fl); T.add("brow", lambda m: bb.at(m.v), fb)
    names, vs, fs, ix, us, o_ = [], [], [], [], [], 0
    for mt, fn, fc, uv_ in T.items:
        x = fn(m0); vs.append(len(x)); fc = fc if fc.shape[1] == 4 else np.c_[fc, fc[:, 2]]; fs.append(fc + o_); o_ += len(x); names.append(mt) if mt not in names else None; ix.append(np.full(len(fc), names.index(mt))); us.append(np.asarray(uv_)[fc] if uv_ is not None and mt not in ("leather",) else np.zeros((*fc.shape, 2)))
    at = lambda m: np.concatenate([fn(m) for _, fn, _, _ in T.items]); o = add(S.mesh(name + "_trim", at(m0), [np.concatenate(fs)], [mat(x) for x in names], np.concatenate(ix), np.concatenate(us).reshape(-1, 2)), at); i = np.empty(len(o.data.polygons), int); o.data.polygons.foreach_get("material_index", i); o.data.polygons.foreach_set("use_smooth", ~np.isin(i, [k for k, x in enumerate(names) if x in ("folder", "book_a", "book_b", "phone", "screen", "card", "lens")]))          # flat covers and glass
    # hair is fixed to the head; what hangs follows its guides
    hd = bpy.data.objects.new(name + "_head", None); hd.empty_display_size = .1; bpy.context.scene.collection.objects.link(hd); hd.parent = root; made.append(hd); a = P.bn["head"][0]; pose = [(m.G[0][head], m.G[1][head]) for m in moments]
    if seconds: S.turnlist(hd, pose, frames)
    else: hd.rotation_mode = "QUATERNION"; hd.rotation_quaternion = B.quat(pose[0][0])[0]; hd.location = pose[0][1]
    s = D.scalp
    if not F: st_ = L.hair_m(s, c["hair"], int(30000 * fine), int(26000 * fine), rng, .000070 / fine ** .5); add(S.hair(name + "_hair", [(x - a, r_) for x, r_ in st_], mat("hair"), hd))
    else:
        style = c["hair"]; tie = L.STYLES[style].get("tie"); shape = D.hair["shape"]; loc = lambda m: (lambda q: q if tie else L.clear_face(s, q.reshape(*shape, 3), a, L.STYLES[style]["part"]).reshape(-1, 3))((m.x[D.C.parts["hair"]] - m.G[1][head]) @ m.G[0][head]); G0 = loc(m0).reshape(*shape, 3); st_ = []
        if tie: i, w, o3 = L.strands_f(s, style, D.guides, rng, int(20000 * fine), spread=.0022); st_.append((L.mix(D.guides, i, w, o3 * (1 - np.linspace(0, 1, D.guides.shape[1]) ** 3)[None, :, None]) - a, .000066 / fine ** .5)); n = int(9000 * fine); i = rng.integers(0, shape[0], (n, 3)); w = rng.dirichlet((1, 1, 1), n); o3 = rng.normal(0, 1, (n, 1, 3)) * (.0022 + .0030 * np.linspace(0, 1, shape[1]))[None, :, None]
        else: i, w, o3 = L.strands_f(s, style, D.guides, rng, int(27000 * fine))
        A = L.mix(G0, i, w, o3)
        j = np.arange(shape[1]) if tie else np.array([0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 23]); ob = add(S.hair(name + "_hair", [(A[:, j], .000066 / fine ** .5)], mat("hair"), hd)); extra = st_          # close points where hair bends over the head
        if L.STYLES[style].get("bangs"): extra.append((L.bangs_f(s, L.STYLES[style]["bangs"], rng, int(1500 * fine)) - a, .000062))
        if extra: add(S.hair(name + "_fixed", extra, mat("hair"), hd))
        if tie: v_, f_ = tie_ring(s.E + V(0, tie[0] + .014, tie[1]) - a); r_ = S.mesh(name + "_tie", v_, [f_], [mat("navy")]); r_.parent = hd; made.append(r_)
        if seconds: gd = S.mesh(name + "_guides", G0.reshape(-1, 3), [np.stack([np.arange(shape[0] * shape[1] - 1)] * 2 + [np.arange(1, shape[0] * shape[1])] * 1, 1)[:1]]); S.attribute(gd, "rest", "FLOAT_VECTOR", G0.reshape(-1, 3)); S.keys(gd, [loc(m) for m in moments], frames); gd.parent = hd; gd.hide_render = True; made.append(gd); S.follow_guides(ob, gd, (i[:, None] * shape[1] + j[None, :, None]).reshape(-1, 3), np.repeat(w, len(j), 0), G0)
    return root, made


def tie_ring(c, r=.0125, t=.0045):
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False); b = np.linspace(0, 2 * np.pi, 8, endpoint=False); v = np.array([(c[0] + (r + t * math.cos(y)) * math.cos(x), c[1] + t * 1.6 * math.sin(y), c[2] + (r + t * math.cos(y)) * math.sin(x)) for x in a for y in b]); i = np.arange(160).reshape(20, 8); j = np.roll(i, -1, 0); return v, np.stack([i, np.roll(i, -1, 1), np.roll(j, -1, 1), j], 2).reshape(-1, 4)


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


def make(group):
    """All wanted jobs of one person, so that sewing is done only once."""
    kind = group[0].split(":")[0]; D = dress(kind)
    for j in group:
        bpy.ops.wm.read_factory_settings(use_empty=True); clip = j.split(":")[1]; m, T = record(D, clip); root, made = build(D, m, T, j.replace(":", "_")); store(j, made)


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

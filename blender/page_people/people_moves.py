"""What people do at the events of the school: clapping, cheering, sitting, eating, speaking at a lectern, serving food, volleyball.

Every movement is a function of the phase of a loop that returns a Poser. It is built from key moments joined by smooth curves, with hands and feet
at places in the world, so that palms meet, spoons reach the mouth and shoes stand still. People face -y, z is up, the root lies on the ground.
Seated people sit on an edge at y = 0 that is SEAT high. In the volleyball clips the ball is met at exactly 1.0 s, see `ball`.
"""
import math

import numpy as np
from scipy.interpolate import PchipInterpolator

from people_body import C, Poser, Sn, V, n_, qmat, quat, rot, slerp, ss

SEAT = .43                                                  # height of chairs, steps and benches
TABLE = .74                                                 # table top in front of people who eat
COUNTER = 1.02                                              # counter of a food stall
LECTERN = 1.10                                              # where the hands of a speaker lie
BALL = .105                                                 # radius of a volleyball
SPOON = (V(.030, .030, .098), n_(V(.10, .60, .75)), .105)   # where a spoon is held in the hand, where it points and how far it reaches: towards the index finger, out of the palm, along the fingers


# ---- tools
def loop(T, **rows):
    """rows: name -> [(seconds, value or values), ...]. Returns f(t) -> values on curves that come to rest where the values do and close after T seconds."""
    f = {}
    for n, r in rows.items(): t = np.array([q[0] for q in r], float); v = np.array([np.atleast_1d(q[1]) for q in r], float); f[n] = PchipInterpolator(np.r_[t - T, t, t + T], np.r_[v, v, v], axis=0)
    def at(t):
        out = {n: g(t % T) for n, g in f.items()}; return {n: a if len(a) > 1 else float(a[0]) for n, a in out.items()}
    return at


def joint(P, n, p=None): return P.r.at(P.g(), n, p)
def side_of(sd): return 1 if sd == "L" else -1
def out_(sd, v): return V(v[0] * side_of(sd), v[1], v[2])     # x counts outwards, away from the middle of the body


def hand_at(P, sd, wrist, fingers, palm, pole=(.5, .35, -.8), curl=None, thumb=(8, 12, 12), spread=.8):
    """Wrist at a place in the world and the hand turned so that fingers and palm point in the given directions. The forearm turns along as far as forearms do, the elbow points towards `pole` (x outwards)."""
    sg = side_of(sd); P.reach_arm(sd, wrist, out_(sd, pole)); G = P.g(); r = P.r; e, w = r.at(G, f"lowerarm01.{sd}"), r.at(G, f"wrist.{sd}"); f = n_(w - e); Rf = G[0][r.ix[f"lowerarm02.{sd}"]]; ax, side, pn = P.palm(sd)
    a = n_(np.asarray(fingers, float)); bend = math.degrees(math.acos(np.clip(a @ f, -1, 1)))
    if bend > 62: a = n_(rot(np.cross(f, a), 62) @ f)       # wrists do not bend further
    q = np.asarray(palm, float); q = n_(q - (q @ a) * a); R = np.stack([a, np.cross(q, a) * sg, q], 1) @ np.stack([ax, side, pn], 1).T; d = quat(R @ Rf.T)[0]; tw = math.degrees(2 * math.atan2(d[1:] @ f, d[0])); tw = (tw + 180) % 360 - 180; tw = float(np.clip(tw, -115, 115))
    P.set(G, f"lowerarm01.{sd}", rot(f, tw * .30) @ Rf); G = P.g(); P.set(G, f"lowerarm02.{sd}", rot(f, tw * .72) @ Rf); G = P.g(); P.set(G, f"wrist.{sd}", R); P.turned = max(getattr(P, "turned", 0), abs(tw)); P.bent = max(getattr(P, "bent", 0), bend)
    if curl is not None: P.fingers(sd, curl if np.ndim(curl) else (curl, curl * 1.1, curl * 1.2, curl * 1.3), close=spread, thumb=thumb)
    return P


def held_point(P, sd, local):
    """World place of a point given in the hand: towards the index finger, out of the palm, along the fingers, from the wrist."""
    ax, side, pn = P.palm(sd); n = f"wrist.{sd}"; return P.r.at(P.g(), n, P.head(n) + side * local[0] + pn * local[1] + ax * local[2])


def tip_at(P, sd, place, fingers, palm, pole, curl, thumb, tool=SPOON):
    """Brings the tip of a held spoon to a place."""
    sg = side_of(sd); a = n_(np.asarray(fingers, float)); q = np.asarray(palm, float); q = n_(q - (q @ a) * a); s = np.cross(q, a) * sg; g, d, l = tool; t = g + d * l; w = np.asarray(place, float) - (s * t[0] + q * t[1] + a * t[2]); return hand_at(P, sd, w, a, q, pole, curl, thumb)


def ankle(p, sd, x, y, yaw=8, heel=0.0):
    """Where the ankle is when a shoe stands on the ground over (x, y), x outwards, with the heel `heel` degrees up over the ball of the foot, or the toes up if negative."""
    b = p.rig.bn; sg = side_of(sd); a = b[f"foot.{sd}"][0]; up = V(0, 0, a[2] + p.shoe); piv = V(0, b[f"toe1-1.{sd}"][0][1] - a[1], .018 + p.shoe * .4) if heel > 0 else V(0, .045, p.shoe * .3); return V(sg * x, y, up[2]) + rot("z", sg * yaw) @ (piv + rot("x", heel) @ (up - piv) - up)


def foot(P, p, sd, x, y, yaw=8, heel=0.0, knee_out=4): return P.leg(sd, ankle(p, sd, x, y, yaw, heel), yaw=yaw, pitch=heel, toe=max(heel, 0), knee_out=knee_out)


def stand(P, p, feet, low=0.0, straight=.9965):
    """Lifts the hips until the straighter leg is nearly stretched, less `low` metres, and puts the shoes down. feet: side -> (x, y, yaw, heel, knee_out)."""
    G = P.g(); b = p.rig.bn; L = sum(np.linalg.norm(b[f"{m}.L"][0] - b[f"{n}.L"][0]) for n, m in (("upperleg01", "lowerleg01"), ("lowerleg01", "foot"))) * straight; up = []
    for sd, a in feet.items(): A, H = ankle(p, sd, *a[:4]), P.r.at(G, f"upperleg01.{sd}"); up.append(A[2] + math.sqrt(max(L * L - (H[0] - A[0]) ** 2 - (H[1] - A[1]) ** 2, .01)) - H[2])
    P.root = P.root + V(0, 0, min(up) - low)
    for sd, a in feet.items(): foot(P, p, sd, *a)
    return P


def hips_to(P, place):
    """Moves the whole figure so that the middle between the hip joints comes to `place`."""
    m = (joint(P, "upperleg01.L") + joint(P, "upperleg01.R")) / 2; P.root = P.root + (np.asarray(place, float) - m); return P


def life(seed, T):
    """Small movements that never quite stop: f(t, k) -> about -1..1, closed over T seconds, a different curve for every k."""
    r = np.random.default_rng(seed * 101 + 7); a = r.normal(0, 1, (24, 4)) * [1, .8, .5, .3]; a /= np.abs(a).sum(1, keepdims=True); h = r.random((24, 4)); return lambda t, k: float(sum(a[k % 24, i] * Sn((i + 1) * t / T + h[k % 24, i]) for i in range(4))) * 1.5


def arms_between(p, P, Q, e):
    """Arms and hands e of the way from pose P to pose Q; everything else as in Q."""
    I = np.eye(3); arm = lambda b: b[-2:] in (".L", ".R") and not b.startswith(("upperleg", "lowerleg", "foot", "toe")); P.L = {b: slerp(P.L.get(b, I), Q.L.get(b, I), e) if arm(b) else R for b, R in {**P.L, **Q.L}.items()}; return P


def one_arm(p, P, sd, e, move):
    """Lets `move` place one hand, taking the arm only e of the way there."""
    if e < .02: return P
    old = dict(P.L); move(P); I = np.eye(3); P.L = {b: slerp(old.get(b, I), R, min(e, 1)) if b.endswith("." + sd) and not b.startswith(("upperleg", "lowerleg", "foot", "toe")) else R for b, R in P.L.items()}; return P


# ---- sitting
class Chair:
    """A person on a chair: pelvis, back, legs and hands at rest. The habit: hands on the thighs, hands folded in the lap, or one hand on the other wrist."""
    def __init__(s, p, seed, T, habit=None):
        s.p, s.T = p, T; s.r = np.random.default_rng(seed + 60); s.n = s.r.uniform(-1, 1, 20); s.live = life(seed, T); s.F = p.sex == "f"; s.habit = seed % 3 if habit is None else habit; b = p.rig.bn
        s.L1 = np.linalg.norm(b["lowerleg01.L"][0] - b["upperleg01.L"][0]); s.hy = -.080 + s.L1 * .985; s.feet = {sd: (.018 * s.n[i] - .012 + (.075 * (s.n[3] > 0) if (i == 0) == (s.n[2] > 0) else 0)) for i, sd in enumerate("LR")}; s.wide = (.062 if s.F else .115) + .012 * s.n[4]

    def pose(s, t, lean=0.0, turn=0.0, tilt=0.0, head=(0, 0, 0), knees=0.0, lift=0.0):
        """lean: degrees forward from the easy position against the back of the chair. turn: of chest and head together."""
        p, n, L = s.p, s.n, s.live; br = Sn(t / s.T * max(1, round(s.T / 3.2))); P = Poser(p.rig); f = max(0.0, lean)
        P.trunk(hips=(-15 + .45 * lean + .8 * L(t, 0), .8 * tilt + 1.2 * n[5], .22 * turn), bend=(13 + 1.0 * n[6] + .35 * lean - .5 * br, 2 * n[7] + tilt, .30 * turn), chest=(4 + .20 * lean - .8 * br, n[8] + .5 * tilt, .22 * turn + 1.0 * L(t, 1)), neck=(4 - .25 * f + .4 * head[0], .4 * head[1], .15 * turn + .45 * head[2]), head=(-5 - .35 * f + .6 * head[0] + .8 * L(t, 2), .6 * head[1] + 1.5 * n[9] + 1.0 * L(t, 3), .11 * turn + .55 * head[2] + 2.0 * L(t, 4)))
        hips_to(P, (.008 * L(t, 5), s.hy - .010 * f / 20, SEAT + .090 + lift))
        for i, sd in enumerate("LR"): foot(P, p, sd, s.wide + .006 * L(t, 6 + i) + knees, -.085 - s.feet[sd] - .02, yaw=(5 if s.F else 11) + 3 * n[10 + i], heel=0.0, knee_out=(1 if s.F else 7) + 4 * n[12 + i])
        for i, sd in enumerate("LR"): P.shoulder(sd, up=-4 + .5 * br, fwd=4 + 2 * n[14 + i])
        return P

    def on_thigh(s, P, sd, f=.60, inward=.0, lift=.0):
        """Wrist, fingers and palm of a hand that lies on the thigh, f of the way from hip to knee."""
        G = P.g(); a, b = P.r.at(G, f"upperleg01.{sd}"), P.r.at(G, f"lowerleg01.{sd}"); u = n_(b - a); up = n_(V(0, 0, 1) - u * u[2]); sg = side_of(sd); return a + (b - a) * f + up * (.100 - .028 * f + lift) - V(sg * inward, 0, 0), n_(u + V(-sg * (.25 + 4 * inward), 0, 0) - up * .10), -up

    def rest(s, P, sd, t):
        """A hand at rest in the way of this person."""
        n = s.n; i = "LR".index(sd); slow = s.live(t, 9 + i)
        if s.habit == 1 or (s.habit == 2 and sd == "L"):    # hands folded in the lap, right over left
            G = P.g(); a = (P.r.at(G, "upperleg01.L") + P.r.at(G, "upperleg01.R")) / 2; b = (P.r.at(G, "lowerleg01.L") + P.r.at(G, "lowerleg01.R")) / 2; o = a + (b - a) * (.42 + .02 * slow) + V(0, 0, .118 if sd == "L" else .150); return hand_at(P, sd, o + V(side_of(sd) * .070, .030, 0), V(-side_of(sd) * .78, -.60, -.16), V(-side_of(sd) * .10, .30, -1 if sd == "R" else -.75), (.75, .55, -.6), (20, 24, 27, 30), (6, 10, 10))
        w, f, q = s.on_thigh(P, sd, .56 + .05 * n[16 + i] + .012 * slow, .012); return hand_at(P, sd, w, f, q, (.8, .55, -.2), tuple(np.array([14, 17, 20, 23]) + 3 * n[18 + i]), (6, 10, 10))


def sit(p, seed, T=8.0):
    """Watching and listening: long looks to one side, a small shift of the weight, breath."""
    s = Chair(p, seed, T); n = s.n; to = np.sign(n[2]); q_ = loop(T, yaw=[(0, 4 * n[0]), (2.2, 5 * n[1]), (3.1, 16 * to), (4.9, 14 * to), (5.8, -4 * n[0]), (7.2, 4 * n[0])], nod=[(0, 1), (2.6, 3), (3.4, -1), (5.4, 5), (6.6, 1)], lean=[(0, 0), (3.0, 1), (5.6, 5), (7.0, 1)], side=[(0, 0), (4.5, 1.6 * n[3]), (7.0, 0)])
    def f(ph): t = ph * T; q = q_(t); P = s.pose(t, lean=q["lean"] + 2 * n[4], turn=q["yaw"] * .25, tilt=q["side"], head=(q["nod"], 0, q["yaw"])); return s.rest(s.rest(P, "L", t), "R", t)
    return T, f


def claps(P, c, t, left, right, fl, fr, rate=3.0, wide=.115, poles=((.55, .30, -.75), (.60, .30, -.70))):
    """Palms that meet at `c` three times a second. left, right: directions of the palms; fl, fr: of the fingers."""
    o = abs(math.sin(math.pi * rate * t))
    for sd, q, a, w, pole in (("L", left, fl, .030, poles[0]), ("R", right, fr, wide, poles[1])): a = n_(np.asarray(a, float)); q = np.asarray(q, float); q = n_(q - (q @ a) * a); hand_at(P, sd, np.asarray(c, float) - a * .082 - q * (.021 + w * o), a, q, pole, (5 + 3 * o, 6 + 4 * o, 8 + 4 * o, 10 + 4 * o), (4, 8, 8), .55)
    return P


def sit_clap(p, seed, T=4.0):
    s = Chair(p, seed, T); n = s.n
    def f(ph):
        t = ph * T; P = s.pose(t, lean=8 + 2 * n[4] + 1.5 * s.live(t, 12), turn=3 * n[0], head=(-1 + 2 * s.live(t, 13), 1.5 * n[2], 4 * n[1] + 4 * s.live(t, 14))); ch = joint(P, "spine02"); c = ch + V(.012 * n[3], -.275, .035 + .012 * s.live(t, 15)); return claps(P, c, t, (-.85, -.05, .50), (.85, .05, -.50), (-.12, -.62, .78), (.30, -.78, .52))
    return T, f


def sit_talk(p, seed, T=8.0):
    """Turned to the neighbour, one hand tells the story, the other stays in the lap."""
    s = Chair(p, seed, T, 0 if seed % 3 else 1); n = s.n; to = 1 if seed % 2 else -1; sd, od = ("R", "L") if to > 0 else ("L", "R"); g = side_of(sd)
    q_ = loop(T, turn=[(0, 21), (2.0, 25), (4.3, 20), (5.2, 9), (6.4, 10), (7.3, 20)], nod=[(0, 0), (.5, 5), (.9, -1), (1.7, 4), (2.2, 0), (3.6, 5), (4.0, 0), (6.0, 2), (7.0, 0)], tilt=[(0, 3), (3.5, 6), (5.5, 0), (7.4, 3)], e=[(0, 0), (.55, 1), (1.0, .72), (1.4, 1), (2.0, .85), (2.5, 1.05), (3.2, .9), (4.1, 0), (6.2, 0), (6.8, .45), (7.5, 0)], w=[(0, 0), (.7, -.5), (1.2, .8), (1.7, -.3), (2.5, 1.0), (3.2, .2), (4.0, 0), (6.8, .3)], lean=[(0, 3), (1.5, 7), (4.4, 4), (5.6, 1), (7.2, 3)])
    def f(ph):
        t = ph * T; k = q_(t); P = s.pose(t, lean=k["lean"], turn=to * k["turn"], head=(k["nod"], to * k["tilt"], to * k["turn"] * .9)); s.rest(P, od, t); e = float(np.clip(k["e"], 0, 1.1)); rw, rf, rq = s.on_thigh(P, sd, .55, .012); ch = joint(P, "spine02"); aim = ch + V(g * (.155 + .075 * k["w"]), -.285 - .02 * k["w"], -.045 + .065 * abs(k["w"])); w = rw * (1 - e) + aim * e + V(0, 0, .05 * math.sin(math.pi * min(e, 1)))
        a = n_(rf * (1 - e) + V(-g * (.42 - .55 * k["w"]), -.80, .28) * e); q = n_(rq * (1 - e) + V(-g * .50, .18, .62) * e + V(-g * .8, 0, 0) * e * (1 - e)); return hand_at(P, sd, w, a, q, (.75, .45, -.45), tuple(np.array([15, 18, 21, 24]) * (1 - .45 * e)), (6, 10, 10), .8 - .35 * e)
    return T, f


def plate(p): b = p.rig.bn; return V(0, -.080 + np.linalg.norm(b["lowerleg01.L"][0] - b["upperleg01.L"][0]) * .985 - .425, TABLE)          # middle of the plate, on the table


def eat(p, seed, T=8.0):
    """Spoon in the right hand, fork in the left, as people eat in the canteen: the fork pushes food onto the spoon, the head comes a little towards the spoon, then there is time to chew. Two mouthfuls a round."""
    s = Chair(p, seed, T, 0); n = s.n; dish = plate(p) + V(0, 0, .022); u = T / 2; to = np.sign(n[1])
    bite = lambda o, k: [(o + 0, 0), (o + .95, 0), (o + 1.55, 1), (o + 1.92 + .06 * k, 1), (o + 2.55, 0)]
    q_ = loop(T, up=bite(0, 1) + bite(u, -1), scoop=[(0, 0), (.30, .2), (.75, 1), (1.0, .8), (2.6, 0), (u, 0), (u + .30, .15), (u + .80, 1), (u + 1.0, .8), (u + 2.7, 0)], lean=[(0, 13), (1.0, 14), (1.6, 19), (1.95, 19), (2.7, 13), (u - .3, 11), (u + .6, 13), (u + 1.6, 18), (u + 1.95, 18), (u + 2.7, 11), (T - .4, 11)], nod=[(0, 14), (1.0, 15), (1.62, 6), (1.95, 6), (2.6, 9), (3.4, 5), (u, 12), (u + 1.0, 15), (u + 1.62, 6), (u + 1.95, 6), (u + 2.6, 4), (u + 3.3, 7)], look=[(0, 0), (2.4, 0), (3.1, 9 * to), (u - .1, 2), (u + 2.5, 0), (u + 3.0, -12 * to), (u + 3.6, -6 * to)])
    def f(ph):
        t = ph * T; k = q_(t); P = s.pose(t, lean=k["lean"], turn=k["look"] * .15, head=(k["nod"], 1.5 * n[2], k["look"])); G = P.g(); r = P.r; E = (r.bn["eye.L"][0] + r.bn["eye.R"][0]) / 2; mouth = r.at(G, "head", E + V(0, -.012, -.066)); up = k["up"]; j = k["scoop"]
        place = dish + V(.030 - .055 * j, .012 - .015 * j, .006 + .030 * (1 - j) * (1 - up) + .008 * Sn(3 * t) * (1 - up) * (1 - j)); way = place * (1 - up) + mouth * up + V(-.035, -.045, -.01) * math.sin(math.pi * up); a = n_(V(.36, -.80, -.42) * (1 - up) + V(.86, .20, .30) * up); q = n_(V(.62, -.16, -.75) * (1 - up) + V(-.10, .93, -.10) * up + V(.55, .35, 0) * up * (1 - up)); tip_at(P, "R", way, a, q, (.75, .25, -.55 + .20 * up), (46, 50, 56, 60), (18, 30, 24))
        return tip_at(P, "L", dish + V(-.012 + .040 * (1 - j), -.010, .010 + .045 * (1 - j) + .025 * up), V(-.36, -.80, -.42), V(-.62, -.16, -.75), (.75, .25, -.55), (46, 50, 56, 60), (18, 30, 24))
    return T, f


# ---- standing
def upright(p, seed, T, wide=.105, stagger=.0, yaw=9):
    """Standing on both feet with small shifts from one to the other. Returns f(t, controls) -> Poser with legs, trunk and head set."""
    n = np.random.default_rng(seed + 9).uniform(-1, 1, 20); L = life(seed + 3, T); ank = p.rig.bn["foot.L"][0]
    def f(t, shift=0.0, down=.0, pitch=0.0, turn=0.0, tilt=0.0, hips=0.0, head=(0, 0, 0), heels=(0.0, 0.0), y=0.0):
        """shift: weight towards the left foot (-1..1). down: how far the knees give, in metres. pitch, turn: of the trunk. hips: turn of the pelvis."""
        br = Sn(t / T * max(1, round(T / 3.4))); sh = shift + .25 * L(t, 0); P = Poser(p.rig, (.046 * sh, y + .004 * L(t, 1), 0)); sl = p.slouch * (1 + .2 * n[0])
        P.trunk(hips=(-1 + .35 * pitch, -3.0 * sh, hips), bend=(1 * sl + .40 * pitch - .4 * br, 3.2 * sh + tilt * .6, .45 * turn), chest=(4 * sl + .25 * pitch - .8 * br, .6 * n[1] + tilt * .4, .55 * turn), neck=(4 * sl + .4 * head[0] - .15 * pitch, .4 * head[1] - .4 * tilt, .4 * head[2] - .1 * turn), head=(-6 * sl + .6 * head[0] - .30 * pitch + .8 * L(t, 2), .6 * head[1] + 1.5 * n[2] - .4 * tilt + L(t, 3), .6 * head[2] + 2 * L(t, 4) - .1 * turn))
        stand(P, p, {sd: (wide + .01 * n[3 + i], ank[1] + (stagger if sd == "R" else -stagger) + .02 * n[5 + i], yaw + 4 * n[7 + i], heels[i], 6 + 3 * n[9 + i]) for i, sd in enumerate("LR")}, down)
        for i, sd in enumerate("LR"): P.shoulder(sd, up=-4 + .5 * br, fwd=4 * sl)
        return P
    f.n, f.L = n, L; return f


def hang(P, sd, n):
    """An arm that hangs with nothing in the hand."""
    sg = side_of(sd); P.arm(sd, (sg * (.135 + .02 * n[0]), .02 + .03 * n[1], -1), (sg * .05, -.24 - .05 * n[2], -1), pron=-18 + 6 * n[0], hand=(2 + 2 * n[1], 3)); return P.loose(sd, tuple(n[i % len(n)] for i in range(4)), .85)


def clap(p, seed, T=4.0):
    s = upright(p, seed, T); n = s.n
    def f(ph):
        t = ph * T; P = s(t, shift=.35 * Sn(t / T + .2 * n[11]), pitch=1.5 + 1.0 * s.L(t, 5), turn=3 * n[12], head=(-3 + 2 * s.L(t, 6), 2 * n[13], 6 * s.L(t, 7))); ch = joint(P, "spine02"); return claps(P, ch + V(.010 * n[14], -.285, .045 + .015 * n[15] + .012 * s.L(t, 8)), t, (-.80, -.05, .58), (.80, .05, -.58), (-.12, -.60, .78), (.32, -.80, .48))
    return T, f


def cheer(p, seed, T=4.0):
    """Both arms up, fists that pump twice a second, heels that leave the ground with every shout; for a while one arm rests half way."""
    s = upright(p, seed, T, wide=.12); n = s.n; to = np.sign(n[11]); k_ = loop(T, one=[(0, 0), (1.9, 0), (2.4, 1), (3.4, 1), (3.9, 0)], back=[(0, -8), (1.2, -12), (2.6, -4), (3.4, -9)], turn=[(0, 0), (1.0, 9 * to), (2.4, -9 * to), (3.5, 0)]); far = "L" if seed % 2 else "R"
    def f(ph):
        t = ph * T; k = k_(t); b = .5 - .5 * C(2 * t); hop = float(ss(.45, 1, b)); P = s(t, shift=.3 * Sn(t / 2), down=.050 - .050 * b, pitch=-3 + 4 * (1 - b), turn=k["turn"], head=(k["back"] + 4 * (1 - b), 0, k["turn"] * .4), heels=(26 * hop, 24 * hop)); top = joint(P, "head")
        for sd in "LR":
            low = k["one"] if sd == far else 0.0; q = b if sd != far else .5 - .5 * C(2 * t - .06); P.shoulder(sd, up=20 - 12 * low, fwd=3); w = (top + out_(sd, V(.215 + .02 * n[12] - .03 * q, -.10 - .05 * q, .235 + .130 * q))) * (1 - low) + (top + out_(sd, V(.175, -.245, -.115 + .05 * q))) * low; hand_at(P, sd, w, out_(sd, V(-.10, -.22 - .25 * q, 1)), out_(sd, V(-.35 - .6 * low, -.85, -.1)), (.80, -.10, -.55), (76, 80, 84, 86), (24, 44, 40))
        return P
    return T, f


def talk(p, seed, T=8.0):
    """Talking to people at both sides: beats with one hand, once with both, and a listening pause with nods."""
    s = upright(p, seed, T, wide=.095, stagger=.03 * (1 if seed % 2 else -1)); n = s.n; m = "R" if seed % 2 else "L"; o = "L" if m == "R" else "R"
    q_ = loop(T, shift=[(0, .7), (2.4, .8), (3.4, -.6), (6.4, -.75), (7.3, .7)], look=[(0, 9), (1.6, 11), (2.4, -10), (4.3, -12), (5.0, 5), (6.6, 7), (7.5, 9)], nod=[(0, 0), (.45, 5), (.8, -1), (1.35, 4), (1.7, 0), (2.9, 5), (3.3, -1), (5.4, 0), (5.7, 6), (6.0, 0), (6.3, 6), (6.7, 0)], a=[(0, .15), (.45, 1), (.85, .75), (1.25, 1.05), (1.8, .9), (2.5, 1), (3.0, 1.1), (3.6, 1), (4.5, .15), (6.9, 0), (7.6, .1)], w=[(0, 0), (.45, -.4), (.85, .3), (1.25, -.6), (1.8, .5), (2.5, .2), (3.0, 1), (3.6, .7), (4.5, 0)], b=[(0, 0), (2.2, 0), (2.9, 1), (3.6, .95), (4.4, 0)], pit=[(0, 1), (1.2, 4), (2.6, 2), (3.0, 5), (4.6, 0), (6.0, -1)])
    def f(ph):
        t = ph * T; k = q_(t); w = k["w"]; P = s(t, shift=k["shift"], pitch=k["pit"], turn=k["look"] * .35, hips=k["look"] * .12, head=(k["nod"], 2 * n[11], k["look"]))
        for sd, e in ((m, k["a"]), (o, k["b"])): hang(P, sd, n[12:16] if sd == m else n[14:18]); ch = joint(P, "spine02"); one_arm(p, P, sd, e, lambda Q: hand_at(Q, sd, ch + out_(sd, V(.150 + .060 * w, -.300 - .02 * w, -.075 + .06 * abs(w))), out_(sd, V(-.40 + .55 * w, -.80, .30)), out_(sd, V(-.55, .15, .62)), (.55, .55, -.65), (8, 11, 14, 18), (2, 8, 8), .45))
        return P
    return T, f


def phone(p, seed, T=6.0):
    """Reading on a phone in the right hand, the thumb pushes the page up now and then; the left hand comes to help for a while."""
    s = upright(p, seed, T, stagger=.035 * (1 if seed % 2 else -1)); n = s.n; q_ = loop(T, shift=[(0, .75), (2.6, .7), (3.6, -.7), (5.2, -.6)], nod=[(0, 21), (2.0, 23), (3.2, 19), (4.6, 24)], th=[(0, 0), (.6, 0), (.8, 1), (1.05, 0), (1.9, 0), (2.1, 1), (2.35, 0), (4.1, 0), (4.3, 1), (4.55, 0)], help=[(0, 0), (2.7, 0), (3.5, 1), (5.0, 1), (5.7, 0)])
    def f(ph):
        t = ph * T; k = q_(t); P = s(t, shift=k["shift"], pitch=3, head=(k["nod"], 1.5 * n[11], -3)); ch = joint(P, "spine02"); hand_at(P, "R", ch + V(-.055, -.245, -.035 + .008 * s.L(t, 9)), V(.42, -.40, .82), V(.18, .82, .52), (.45, .45, -.75), (30, 34, 38, 44), (8 + 8 * k["th"], 18 + 12 * k["th"], 22 + 10 * k["th"])); hang(P, "L", n[12:16])
        return one_arm(p, P, "L", k["help"], lambda Q: hand_at(Q, "L", ch + V(.090, -.235, -.050), V(-.62, -.42, .60), V(-.15, .60, .72), (.55, .45, -.70), (34, 38, 42, 46), (6, 14, 18)))
    return T, f


def speak(p, seed, T=10.0):
    """At a lectern: hands on its edges, looks to both halves of the room, gestures that go with the words."""
    s = upright(p, seed, T, wide=.11); n = s.n; q_ = loop(T, shift=[(0, .5), (3.6, .6), (4.8, -.6), (8.6, -.5)], look=[(0, 0), (1.0, 20), (3.0, 24), (4.0, 2), (4.8, -20), (7.2, -25), (8.2, -4), (9.2, 0)], nod=[(0, 7), (.6, 6), (1.2, -1), (1.8, 4), (2.2, -1), (3.2, 3), (3.9, 9), (4.8, -1), (5.6, 4), (6.0, -1), (7.4, 3), (8.0, 9), (9.2, 8)], a=[(0, 0), (1.0, 0), (1.5, 1), (1.95, .75), (2.35, 1), (3.0, .9), (3.8, 0), (9.0, 0)], wa=[(0, 0), (1.5, -.3), (1.95, .4), (2.35, -.2), (3.0, .9), (3.8, 0)], b=[(0, 0), (4.9, 0), (5.5, 1), (6.0, .8), (6.4, 1.05), (7.1, .95), (7.9, 0)], wb=[(0, 0), (5.5, .1), (6.0, .7), (6.4, .2), (7.1, 1), (7.9, 0)], pit=[(0, 5), (1.6, 7), (3.6, 4), (6.2, 8), (8.4, 5)])
    def f(ph):
        t = ph * T; k = q_(t); P = s(t, shift=k["shift"], pitch=k["pit"], turn=k["look"] * .28, hips=k["look"] * .08, head=(k["nod"], 1.5 * n[11], k["look"]))
        for sd, e, w in (("R", max(k["a"], k["b"] * .97), k["wa"] + k["wb"]), ("L", k["b"], k["wb"])): hand_at(P, sd, V(side_of(sd) * .235, p.rig.bn["foot.L"][0][1] - .315, LECTERN + .030), out_(sd, V(-.28, -.92, -.22)), out_(sd, V(-.40, .0, -.9)), (.75, .45, -.45), (28, 32, 36, 40), (4, 10, 14)); ch = joint(P, "spine02"); one_arm(p, P, sd, e, lambda Q: hand_at(Q, sd, ch + out_(sd, V(.165 + .07 * w, -.325, .015 + .05 * abs(w))), out_(sd, V(-.32 + .5 * w, -.72, .52)), out_(sd, V(-.62, .02, .55)), (.65, .45, -.60), (9, 12, 15, 19), (2, 8, 8), .45))
        return P
    return T, f


def serve(p, seed, T=6.0):
    """Behind the counter: the right hand takes two spoonfuls from the tray onto the plate in the left, then both hands pass the plate over the counter and come back."""
    s = upright(p, seed, T, wide=.13); fy = p.rig.bn["foot.L"][0][1]; tray = V(-.27, fy - .40, COUNTER - .02); near = V(.085, fy - .305, COUNTER + .115); over = V(.03, fy - .60, COUNTER + .095)
    q_ = loop(T, pitch=[(0, 5), (.5, 11), (.95, 6), (1.5, 11), (2.0, 6), (2.9, 15), (3.5, 15), (4.3, 3), (5.4, 3)], turn=[(0, 0), (.5, -14), (.95, -2), (1.5, -14), (2.0, -2), (3.0, 0), (4.6, 4), (5.4, 2)], look=[(0, -6), (.5, -16), (.95, 0), (1.5, -16), (2.05, 0), (2.8, 0), (4.4, 0), (5.5, -4)], nod=[(0, 12), (.5, 19), (1.0, 17), (1.5, 19), (2.1, 14), (2.8, -1), (3.6, -3), (3.9, 3), (4.2, -2), (5.3, 8)], sc=[(0, 0), (.45, 1), (.62, 1), (1.0, 0), (1.15, 0), (1.5, 1), (1.66, 1), (2.05, 0), (4.0, 0)], go=[(0, 0), (2.25, 0), (2.95, 1), (3.55, 1), (4.35, 0)], shift=[(0, -.2), (.5, -.6), (1.0, 0), (1.5, -.6), (2.2, .2), (3.2, 0), (4.6, .4)])
    def f(ph):
        t = ph * T; k = q_(t); P = s(t, shift=k["shift"], pitch=k["pitch"], turn=k["turn"], hips=k["turn"] * .25, head=(k["nod"], 0, k["look"])); g, sc = k["go"], k["sc"]; pl = near * (1 - g) + over * g + V(0, 0, .035 * math.sin(math.pi * g)); hand_at(P, "L", pl + V(.075, .055, -.012), V(-.62, -.76, .05), V(-.10, .10, .98), (.70, .50, -.55), (22, 25, 28, 32), (10, 16, 16))
        rest = tray + V(.03, .06, .075); at = (near + V(-.035, -.005, .050)) * (1 - g) + rest * g; tip_at(P, "R", at * (1 - sc) + tray * sc + V(0, 0, .085 * math.sin(math.pi * sc)), V(.30, -.85, -.35), V(.70, .10, -.62), (.70, .40, -.50), (52, 56, 60, 64), (18, 32, 26)); return P
    return T, f


# ---- volleyball
def athletic(p, seed):
    """Low, on the balls of the feet. f(controls) -> Poser with legs, trunk and head."""
    n = np.random.default_rng(seed + 31).uniform(-1, 1, 20); ank = p.rig.bn["foot.L"][0]; k_ = p.height / 1.73
    def f(low=.13, y=0.0, x=0.0, pitch=26, turn=0.0, hips=0.0, head=-14, look=0.0, heels=(9, 11), wide=.200, stagger=.05, yaw=9, knee_out=7):
        P = Poser(p.rig, (x, y, 0)); P.trunk(hips=(.50 * pitch, 0, hips), bend=(.32 * pitch, 0, .45 * turn), chest=(.18 * pitch, 0, .55 * turn), neck=(.35 * head, 0, .4 * look), head=(.65 * head, 0, .6 * look))
        return stand(P, p, {"L": (wide * k_, ank[1] - stagger * k_, yaw, heels[0], knee_out), "R": (wide * k_, ank[1] + stagger * k_, yaw, heels[1], knee_out)}, low * k_)
    f.n, f.k = n, k_; return f


READY = dict(low=.130, y=.075, pitch=27, head=-15, heels=(10, 12))          # everybody starts and ends a rally like this


def ready_arms(P, k, e=0.0):
    ch = joint(P, "spine02")
    for sd in "LR": P.shoulder(sd, up=-2, fwd=9); hand_at(P, sd, ch + out_(sd, V(.185, -.330, -.180 + .02 * e)) * k, out_(sd, V(-.22, -.92, .16)), out_(sd, V(-.72, .0, .25)), (.75, .50, -.55), (18, 21, 24, 28), (4, 10, 12))
    return P


def volley_ready(p, seed, T=2.0):
    """Waiting for the ball: the weight goes from one foot to the other, knees never straight."""
    s = athletic(p, seed)
    def f(ph): w = Sn(ph); q = dict(READY, low=.130 + .010 * (C(2 * ph) - 1), heels=(10 + 7 * max(-w, 0), 12 + 7 * max(w, 0)), look=3 * Sn(ph), x=.022 * w); return ready_arms(s(**q), s.k, Sn(2 * ph))
    return T, f


def contact(p, clip):
    """Middle of the ball at the moment it is met, in metres from the root (Blender's axes: -y is forward)."""
    k = p.height / 1.73; sh = p.rig.bn["upperarm01.R"][0]; ank = p.rig.bn["foot.L"][0][1]
    return {"VolleyServe": V(-.150, ank - .34, sh[2] + .715 * k), "VolleyDig": V(0, ank - .60 * k, .845 * k), "VolleySet": V(0, ank - .150 * k, sh[2] + .570 * k)}[clip]


def volley_dig(p, seed, T=2.0):
    """Forearm pass: hands join early, the platform goes under the ball with straight arms, and the legs do the lifting."""
    s = athletic(p, seed); k = s.k; c = contact(p, "VolleyDig")
    q_ = loop(T, low=[(0, .130), (.55, .205), (.85, .220), (1.0, .185), (1.18, .085), (1.45, .085)], y=[(0, .075), (.6, .070), (1.0, .040), (1.2, .005), (1.6, .05)], pitch=[(0, 27), (.6, 37), (.9, 38), (1.0, 35), (1.22, 24), (1.6, 23)], head=[(0, -15), (.55, -18), (.95, -12), (1.05, -14), (1.4, -26), (1.7, -20)], heel=[(0, 10), (.6, 6), (.95, 4), (1.2, 20), (1.5, 14)], join=[(0, 0), (.42, 1), (1.45, 1), (1.85, 0)], up=[(0, -.02), (.6, -.13), (.88, -.095), (1.0, 0), (1.22, .205), (1.5, .15), (1.8, .0)], out=[(0, 0), (.6, .02), (1.0, 0), (1.22, -.06), (1.6, 0)])
    def f(ph):
        t = ph * T; v = q_(t); P = s(low=v["low"], y=v["y"], pitch=v["pitch"], head=v["head"], heels=(v["heel"], v["heel"] + 2)); e = v["join"]; ready_arms(P, k)
        if e > .01:                                         # the ball rests on the forearms a hand's breadth above the wrists
            Q = Poser(p.rig, P.root); Q.L = dict(P.L); [Q.shoulder(sd, up=5, fwd=17) for sd in "LR"]; G = Q.g(); sh = (P.r.at(G, "upperarm01.L") + P.r.at(G, "upperarm01.R")) / 2; b = c + V(0, v["out"], v["up"] - BALL); d = n_(b - sh); o = b + d * .105 * k - n_(np.cross(V(1, 0, 0), d)) * .036
            for sd in "LR": hand_at(Q, sd, o + out_(sd, V(.034, 0, 0)), n_(d + out_(sd, V(-.16, 0, -.42))), out_(sd, V(-.80, .10, .42)), (.55, .30, -.75), (42, 46, 50, 54), (0, 4, 4))
            arms_between(p, P, Q, e)
        return P
    return T, f


def volley_set(p, seed, T=2.0):
    """Overhead pass: hands wait open above the forehead, take the ball with the finger tips while knees and elbows straighten, and follow it up."""
    s = athletic(p, seed); k = s.k; c = contact(p, "VolleySet")
    q_ = loop(T, low=[(0, .130), (.55, .115), (.82, .130), (1.0, .060), (1.2, .002), (1.45, .020), (1.8, .11)], y=[(0, .075), (.6, .035), (1.0, .010), (1.2, -.012), (1.6, .03)], pitch=[(0, 27), (.55, 9), (.9, 3), (1.2, 2), (1.5, 8), (1.8, 22)], head=[(0, -15), (.5, -27), (1.0, -31), (1.25, -27), (1.7, -18)], heel=[(0, 10), (.6, 6), (.9, 6), (1.2, 30), (1.5, 16)], hands=[(0, 0), (.48, 1), (1.5, 1), (1.88, 0)], up=[(0, -.02), (.60, -.02), (.86, -.045), (1.0, 0), (1.22, .185), (1.42, .15), (1.7, .0)], open=[(0, 1), (.8, 1), (1.0, .9), (1.2, .15), (1.6, .5)])
    def f(ph):
        t = ph * T; v = q_(t); P = s(low=v["low"], y=v["y"], pitch=v["pitch"], head=v["head"], heels=(v["heel"], v["heel"] + 2)); e = v["hands"]; b = c + V(0, 0, v["up"]); ch = joint(P, "spine02"); mix = lambda a, m, z: a * (1 - e) ** 2 + m * 2 * e * (1 - e) + z * e * e          # hands go up close in front of the chest
        for sd in "LR":
            P.shoulder(sd, up=-2 + 19 * e, fwd=9 - e); g = n_(out_(sd, V(.74, .42, -.52))); a = n_(out_(sd, V(-.10 + .12 * v["open"], -.10, 1))); q = n_(-g - V(0, .25, 0)); o = v["open"]; w0 = ch + out_(sd, V(.185, -.330, -.180)) * k; w1 = b + g * (BALL + .020) - a * .128 * k
            hand_at(P, sd, mix(w0, ch + out_(sd, V(.165, -.400, .190)) * k, w1), n_(mix(out_(sd, V(-.22, -.92, .16)), out_(sd, V(-.15, -.55, .90)), a)), n_(mix(out_(sd, V(-.72, .0, .25)), out_(sd, V(-.80, -.35, .10)), q)), mix(V(.75, .50, -.55), V(.85, .10, -.60), V(.85, -.35, -.55)), tuple(np.array([18, 21, 24, 28]) * (1 - e) + np.array([20, 20, 22, 24]) * (.4 + .6 * o) * e), (4 - 10 * e, 10 + 4 * e, 12 + 2 * e), .8 - .65 * e)
        return P
    return T, f


def swing_through(t, a, hit, b):
    """The fast part of the arm swing: a smooth path that passes the ball at exactly 1.0 s."""
    return PchipInterpolator([.86, .93, 1.0, 1.10, 1.17], np.array([a + (a - hit) * .6, a, hit, b, b + (b - hit) * .45]), axis=0)(t)


def volley_serve(p, seed, T=2.0):
    """Standing float serve with the right hand: the left hand lifts the ball, the elbow goes back high, hips and chest turn before the arm, and the palm meets the ball in front of the shoulder at full reach."""
    k = p.height / 1.73; c = contact(p, "VolleyServe"); ank = p.rig.bn["foot.L"][0][1]
    q_ = loop(T, x=[(0, -.030), (.45, -.045), (.95, .018), (1.15, .035), (1.5, .02), (1.85, -.02)], y=[(0, .035), (.45, .075), (.80, .010), (1.0, -.085), (1.2, -.125), (1.55, -.06), (1.85, .02)], low=[(0, .012), (.42, .042), (.75, .026), (1.0, .004), (1.2, .030), (1.6, .018)], hips=[(0, -20), (.45, -34), (.74, -24), (.92, 2), (1.08, 12), (1.5, -4), (1.85, -18)], turn=[(0, -10), (.50, -26), (.80, -26), (.97, 0), (1.12, 17), (1.35, 14), (1.8, -8)], pitch=[(0, 7), (.5, -3), (.80, -9), (1.0, 6), (1.22, 24), (1.55, 14), (1.9, 7)], tilt=[(0, 0), (.6, 6), (1.0, 11), (1.3, 3), (1.7, 0)], look=[(0, 22), (.5, 46), (.85, 36), (1.05, 0), (1.4, -4), (1.85, 18)], nod=[(0, 2), (.45, -12), (.85, -22), (1.05, -14), (1.4, -4), (1.8, 2)], heel=[(0, 2), (.6, 0), (.9, 16), (1.1, 38), (1.4, 30), (1.75, 6)])
    way = loop(T, lw=[(0, (.045, -.375, 1.015)), (.18, (.045, -.360, .955)), (.44, (-.035, -.470, 1.40)), (.56, (-.045, -.450, 1.545)), (.80, (.050, -.400, 1.46)), (1.02, (.110, -.215, 1.10)), (1.35, (.170, -.150, .955)), (1.72, (.085, -.330, .99))], rw=[(0, (-.075, -.350, 1.115)), (.20, (-.140, -.300, 1.08)), (.44, (-.345, .045, 1.30)), (.70, (-.305, .150, 1.545)), (.84, (-.300, .175, 1.560)), (.93, (-.270, -.045, 1.80)), (1.10, (-.125, -.600, 1.63)), (1.26, (-.035, -.560, 1.10)), (1.45, (-.090, -.340, .93)), (1.72, (-.095, -.330, 1.04))])
    m = lambda a, b, u: n_(np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u); held, cocked, lag, hit_, down = (((.42, -.80, -.10), (.45, .10, -.85), (.75, .45, -.40)), ((-.30, .25, .92), (.75, -.62, .10), (.80, .55, .10)), ((-.10, .62, .70), (.10, -.75, .60), (.92, .10, .25)), ((.02, -.20, 1), (0, -1, -.12), (.95, -.10, -.10)), ((.10, -.72, -.70), (.15, .70, -.70), (.85, .30, -.30)))
    def f(ph):
        t = ph * T; v = q_(t); P = Poser(p.rig, (v["x"] * k, v["y"] * k, 0)); P.trunk(hips=(.30 * v["pitch"], .3 * v["tilt"], v["hips"]), bend=(.40 * v["pitch"], .4 * v["tilt"], .45 * v["turn"]), chest=(.30 * v["pitch"], .3 * v["tilt"], .55 * v["turn"]), neck=(.4 * v["nod"], -.3 * v["tilt"], .45 * v["look"]), head=(.6 * v["nod"], -.3 * v["tilt"], .55 * v["look"]))
        stand(P, p, {"L": (.085 * k, ank - .20 * k, 6, 0.0, 4), "R": (.115 * k, ank + .17 * k, 32 - 18 * float(ss(10, 38, v["heel"])), v["heel"], 6)}, v["low"] * k); h = way(t); up = float(ss(.52, .98, t) * (1 - ss(1.02, 1.35, t))); lift = float(ss(.2, .5, t) * (1 - ss(.7, 1.0, t)))
        P.shoulder("R", up=3 + 24 * up, fwd=2 - 10 * float(ss(.2, .5, t) * (1 - ss(.75, .95, t))) + 16 * float(ss(.9, 1.05, t) * (1 - ss(1.3, 1.6, t)))); P.shoulder("L", up=14 * lift, fwd=6 + 6 * lift); hand_at(P, "L", h["lw"] * k, V(-.35, -.90, .25 + .2 * lift), V(-.10, .10, .98), (.55, .40, -.75), (16, 19, 22, 25), (0, 8, 10), .5)
        a0, q0 = n_(V(*hit_[0])), n_(V(*hit_[1])); hit = c + V(0, BALL, 0) - a0 * .085 - q0 * .012; rw = h["rw"] * k if not .93 < t < 1.10 else swing_through(t, way(.93)["rw"] * k, hit, way(1.10)["rw"] * k)          # the palm meets the back of the ball
        A, B_, u = (held, cocked, ss(.1, .45, t)) if t < .5 else (cocked, lag, ss(.55, .90, t)) if t < .90 else (lag, hit_, ss(.90, 1.0, t)) if t < 1.0 else (hit_, down, ss(1.0, 1.26, t)) if t < 1.30 else (down, held, ss(1.30, 1.90, t)); return hand_at(P, "R", rw, *(m(a, b, float(u)) for a, b in zip(A, B_)), (10, 11, 13, 16) if .5 < t < 1.2 else (18, 21, 24, 28), (2, 8, 10), .6)
    return T, f


def ball(p, clip, t):
    """Middle of the ball while this person holds it or has thrown it up, before the contact of a serve; otherwise None."""
    if clip != "VolleyServe" or t > 1.0: return None
    c, rel = contact(p, clip), .56
    if t <= rel: return held_point(volley_serve(p, 0)[1](t / 2.0), "L", V(0, .118, .085))
    a = ball(p, clip, rel); v = (c - a) / (1 - rel) + V(0, 0, 9.81 * (1 - rel) / 2); return a + v * (t - rel) - V(0, 0, 9.81 * (t - rel) ** 2 / 2)


CLIPS = {"Talk": talk, "Phone": phone, "Clap": clap, "Cheer": cheer, "Sit": sit, "SitClap": sit_clap, "SitTalk": sit_talk, "Eat": eat, "Speak": speak, "Serve": serve, "VolleyReady": volley_ready, "VolleyServe": volley_serve, "VolleyDig": volley_dig, "VolleySet": volley_set}
SEATED = ("Sit", "SitClap", "SitTalk", "Eat")

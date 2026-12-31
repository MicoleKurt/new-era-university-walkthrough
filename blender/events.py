"""What goes on at school: who takes part, where they stand or sit, and what they do. The page, the tour pictures and the film read it from here.

    python blender/events.py          # counts people and checks that nobody stands inside somebody else

Places come from the modules that build them (chairs, net, stage, stalls). Every scene follows a photograph; see docs/CONTRACT.md for the format.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.geometry import Point, Polygon

import places

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOUTH, EAST, NORTH, WEST = 0.0, math.pi / 2, math.pi, -math.pi / 2
SHIRTS = ("#ffffff", "#2f5fa8", "#c8402f", "#f0c233", "#2d7a4a", "#23272e", "#7fb4dd", "#e7a7b8", "#8a5fae", "#d9d2c0")
# what the cast wears, until people.py says so itself
OUTFITS = dict(uniform=["f2", "f3", "f4", "f5", "f6", "m2", "m3", "m4", "m5", "m6"], jersey=["f8", "m8", "m9", "m10"], shirt=["f7", "f10", "m7", "f9", "m11"], vendor=["f11", "f12"], guard=["m12"])


def cast(outfit):
    """Names of everybody who wears it, women and men mixed."""
    try:
        import people
        names = [n for n, p in people.CAST.items() if p.get("outfit") == outfit and n not in ("f1", "m1")]
    except Exception: names = []
    return names or OUTFITS[outfit]


class Scene:
    def __init__(self, name, period=60.0, ball=()):
        self.name, self.period, self.ball, self.people, self.r, self.turn = name, period, list(ball), [], random.Random(name), {}

    def who(self, *outfits):
        """The next person of these outfits. Everybody has a turn before a face comes back. Half wear their own clothes, as at the fair of 2026."""
        if not self.turn.get(outfits): names = [n for o in outfits for n in cast(o) * (2 if o == "shirt" and "uniform" in outfits else 1)]; self.r.shuffle(names); self.turn[outfits] = names
        return self.turn[outfits].pop()

    def add(self, who, spot, yaw, *do, acts=(), tint=None):
        """`spot`: x, height above the ground, z, or a finished point with an "=" in front. `do`: what they mostly do, then what else."""
        p = list(spot[1:]) if spot[0] == "=" else places.at(*spot)
        self.people.append({k: v for k, v in dict(model=who, at=[round(c, 3) for c in p], yaw=round(yaw, 3), do=list(do), acts=[[round(t, 2), c] for t, c in sorted(acts)], tint=tint).items() if v})

    def group(self, x, z, n, size=0.75, h=0.0, outfits=("uniform", "shirt"), do=("Talk", "Idle", "Phone")):
        """People who stand together and talk."""
        turn = self.r.uniform(0, 6.28)
        for i in range(n): a = turn + 2 * math.pi * i / n + self.r.uniform(-.2, .2); d = list(do); self.r.shuffle(d); self.add(self.who(*outfits), (x + size * math.sin(a), h, z + size * math.cos(a)), a + math.pi + self.r.uniform(-.25, .25), *d)

    def json(self): return {k: v for k, v in dict(id=self.name, period=self.period, ball=[[round(c, 3) for c in b] for b in self.ball], people=self.people).items() if v}


def spread(r, area, n, gap):
    """n points inside a polygon that keep their distance from each other."""
    x0, z0, x1, z1 = area.bounds; out = []
    for _ in range(n * 400):
        p = (r.uniform(x0, x1), r.uniform(z0, z1))
        if area.contains(Point(p)) and all(math.dist(p, q) > gap for q in out): out.append(p)
        if len(out) == n: break
    return out


def seated(x, z, w, reach=0.22):
    """Where somebody belongs who sits on a chair whose middle is at x, z: the seated clips have their root on the floor below the front edge of the seat."""
    return x + reach * math.sin(w), z + reach * math.cos(w)


def part(module, name, default):
    """A constant that the builder of a place has written into its module."""
    try: return getattr(__import__(module), name)
    except Exception: return default


# Where the ball meets the hands one second into a movement (to the left, up and in front of the feet, metres), and its way from the hand up to the serve.
BALL = dict(
    m=dict(VolleyServe=(-0.15, 2.09, 0.35), VolleyDig=(0.0, 0.84, 0.61), VolleySet=(0.0, 1.94, 0.16),
           toss=[(0.0, 0.01, 1.15, 0.42), (0.2, 0.01, 1.09, 0.41), (0.33, -0.03, 1.32, 0.46), (0.47, -0.06, 1.58, 0.49), (0.6, -0.08, 1.8, 0.46), (0.73, -0.1, 2.07, 0.42), (0.87, -0.13, 2.17, 0.39), (1.0, -0.15, 2.09, 0.35)]),
    f=dict(VolleyServe=(-0.15, 1.95, 0.37), VolleyDig=(0.0, 0.79, 0.59), VolleySet=(0.0, 1.81, 0.17),
           toss=[(0.0, 0.01, 1.08, 0.39), (0.2, 0.01, 1.03, 0.38), (0.33, -0.03, 1.25, 0.44), (0.47, -0.06, 1.49, 0.46), (0.6, -0.07, 1.7, 0.43), (0.73, -0.1, 1.96, 0.41), (0.87, -0.12, 2.04, 0.39), (1.0, -0.15, 1.95, 0.37)]),
)


# ------------------------------------------------------------------ volleyball in the covered court
def volleyball():
    """Six against six. The rally: serve, dig, set, spike, dig, set, over the net, dig, set, spike, out. Then somebody at the edge throws the ball back."""
    (xa, za), (xb, zb) = part("b_sports", "NET", ((-79.95, -65.7), (-79.95, -56.1))); cx, cz = (xa + xb) / 2, (za + zb) / 2; L = math.dist((xa, za), (xb, zb)); u = ((xb - xa) / L, (zb - za) / L); v = (-u[1], u[0]); F = part("b_sports", "COURT_FLOOR", 0.12)
    level = places.floor(cx, cz) + F          # the court is level, while the ground around it slopes
    on = lambda a, b, h=0.0: [round(cx + u[0] * a + v[0] * b, 3), round(level + h, 3), round(cz + u[1] * a + v[1] * b, 3)]; yaw = lambda a, b, a2, b2: math.atan2(u[0] * (a2 - a) + v[0] * (b2 - b), u[1] * (a2 - a) + v[1] * (b2 - b))
    s = Scene("volleyball", 24.0); r = s.r; spot = {("A", 1): (3.0, 8.6), ("A", 2): (3.0, 2.3), ("A", 3): (0.3, 2.0), ("A", 4): (-3.0, 2.4), ("A", 5): (-2.9, 6.2), ("A", 6): (0.2, 6.9)}; spot |= {("B", k): (-a, -b if k != 1 else -6.3) for (_, k), (a, b) in list(spot.items())}; spot["C", 1] = (6.3, 11.6)
    who = {k: s.who("jersey") for k in spot}; face = {k: yaw(a, b, 0.0, b + (6 if k[0] == "B" else -6)) if k[0] != "C" else yaw(a, b, 3.0, 8.4) for k, (a, b) in spot.items()}

    def ball(k, q):
        """A point given from somebody's feet, on the campus."""
        x, y, z = on(*spot[k]); w = face[k]; return x + q[0] * math.cos(w) + q[2] * math.sin(w), y + q[1], z - q[0] * math.sin(w) + q[2] * math.cos(w)

    # moment of the contact, player, movement
    rally = [(1.0, ("A", 1), "VolleyServe"), (2.6, ("B", 6), "VolleyDig"), (4.0, ("B", 3), "VolleySet"), (5.1, ("B", 2), "VolleyServe"), (6.1, ("A", 5), "VolleyDig"), (7.5, ("A", 3), "VolleySet"), (8.7, ("A", 4), "VolleySet"),
             (10.3, ("B", 1), "VolleyDig"), (11.7, ("B", 3), "VolleySet"), (12.8, ("B", 4), "VolleyServe"), (19.0, ("C", 1), "VolleyServe")]
    acts = {k: [] for k in spot}; way = []
    for t, k, clip in rally: acts[k].append((t - 1.0, clip)); way.append((t, *ball(k, BALL[who[k][0]][clip])))
    toss = lambda k, t: [(t + q[0], *ball(k, q[1:])) for q in BALL[who[k][0]]["toss"][:-1]]; held = ball(("A", 1), BALL[who["A", 1][0]]["toss"][0][1:]); caught = ball(("C", 1), BALL[who["C", 1][0]]["toss"][0][1:])
    # the last ball lands outside, bounces and rolls to the helper, who throws it back to the server
    way += [(t, *on(a, b, 0.11)) for t, a, b in ((13.7, 1.6, 7.7), (14.5, 3.0, 9.2), (15.05, 3.9, 10.0), (15.45, 4.6, 10.6), (15.75, 5.1, 10.9), (16.0, 5.7, 11.25), (16.9, 5.7, 11.25))] + [(17.4, *caught)] + toss(("C", 1), 18.0) + toss(("A", 1), 0.0) + [(20.4, *held), (24.0, *held)]
    s.ball = sorted(set(way))
    for k, (a, b) in spot.items():
        if k[0] == "C": s.add(who[k], ("=", *on(a, b)), face[k], "Idle", acts=acts[k] + [(15.9, "VolleyDig")], tint="#f2f2ee"); continue
        s.add(who[k], ("=", *on(a, b)), face[k], "VolleyReady", acts=acts[k] + [(14.0 + 0.13 * k[1], "Cheer" if k[0] == "B" else "Idle")], tint="#ffffff" if k[0] == "A" else "#2f62b5")
    ref = part("b_sports", "REFEREE", None); s.add(s.who("shirt"), ("=", *on(-L / 2 - 0.6, 0.0)) if ref is None else ref, yaw(-L / 2 - 0.6, 0, 0, 0), "Idle", acts=[(13.9, "Wave")], tint="#23272e"); chair = lambda x, z, w: (lambda q: ("=", q[0], level, q[1]))(seated(x, z, w))
    chairs = part("b_sports", "CHAIRS", [(cx + a * 1.15 + r.uniform(-.12, .12), cz + d * (L / 2 + 5.2 + 0.95 * row), 0 if d < 0 else math.pi) for d in (-1, 1) for row in (0, 1) for a in range(-6, 7)])
    for x, z, w, *_ in chairs:
        if r.random() < 0.86: t = 13.6 + r.uniform(0, 0.9); s.add(s.who("uniform", "shirt"), chair(x, z, w), w, "Sit", "SitTalk", acts=[(t, "SitClap"), (5.0 + r.uniform(0, .5), "SitTalk")] if r.random() < 0.8 else [], tint=r.choice(SHIRTS))
    for x, z, w in part("b_sports", "TABLE", []): s.add(s.who("shirt"), chair(x, z, w), w, "Sit", "SitTalk", tint="#ffffff")
    for x, z, w in part("b_sports", "STAND", []): s.add(s.who("uniform", "shirt"), (x, 0.0, z), w, "Idle", "Clap", "Phone", "Talk", acts=[(13.8 + r.uniform(0, .8), "Cheer")], tint=r.choice(SHIRTS))
    return s


# ------------------------------------------------------------------ program on the stage of the open field
def program():
    s = Scene("program", 40.0); r = s.r; stage = part("b_field", "STAGE_PLACES", None)
    if stage:
        for i, (x, h, z, w) in enumerate(stage): s.add(s.who("shirt") if i == 0 else s.who("uniform"), (x, h, z), w, *(("Speak",) if i == 0 else ("Clap", "Idle", "Wave")), tint="#ffffff")
    area = part("b_field", "CROWD", None)
    if area:
        area = Polygon(area); front = part("b_field", "FRONT", None) or area.centroid.coords[0]
        for x, z in spread(r, area, 84, 0.72): d = [["Clap", "Cheer", "Idle"], ["Idle", "Clap", "Phone"], ["Cheer", "Clap"], ["Talk", "Clap"]][r.choices(range(4), (4, 3, 2, 1))[0]]; s.add(s.who("uniform", "shirt"), (x, 0.0, z), math.atan2(front[0] - x, front[1] - z) + r.uniform(-.2, .2), *d, tint=r.choice(SHIRTS))
    for x, z, w, *_ in part("b_field", "CHAIRS", []):          # under the tents
        if r.random() < 0.8: a, b = seated(x, z, w); s.add(s.who("uniform", "shirt"), (a, 0.0, b), w, "Sit", "SitClap", "SitTalk", tint=r.choice(SHIRTS))
    for x, z, w in part("b_field", "SIT", []): s.add(s.who("uniform"), (x, 0.0, z), w, "Idle", "Phone")
    return s


# ------------------------------------------------------------------ forum in University Hall
def forum():
    s = Scene("forum", 60.0); r = s.r; h = json.load(open(os.path.join(ROOT, "docs/hall.json"))); put = lambda q: ("=", *(a + b for a, b in zip(q, places.HALL))); taken = 0
    P_ = h.get("places", {}); mid = P_.get("lectern", [0, 1, -34, 0])
    if "lectern" in P_: s.add(s.who("shirt"), put(P_["lectern"][:3]), P_["lectern"][3], "Speak", tint="#ffffff")
    for k in ("guest1", "guest2"):
        if k in P_: s.add(s.who("shirt"), put(P_[k][:3]), P_[k][3], "Sit", "SitTalk", tint=r.choice(SHIRTS))
    if "camera" in P_: s.add(s.who("shirt"), put(P_["camera"][:3]), P_["camera"][3], "Idle", tint="#23272e")
    seats = h.get("seats", []); near = sorted(seats, key=lambda q: math.dist((q[0], q[2]), (mid[0], mid[2])))
    for i, (x, y, z, w) in enumerate(near):
        # full in front, thinning out towards the back, and always a few free seats
        if r.random() > (0.86 if i < 0.45 * len(near) else 0.38): continue
        d = [["Sit"], ["Sit", "SitClap"], ["Sit", "SitTalk"], ["SitTalk", "Sit"]][r.choices(range(4), (5, 2, 2, 1))[0]]; s.add(s.who("uniform"), put((x, y, z)), w, *d, acts=[(30 + r.uniform(0, 1.2), "SitClap"), (32 + r.uniform(0, 1.2), "SitClap")] if r.random() < 0.9 else []); taken += 1
        if taken >= 170: break
    return s


# ------------------------------------------------------------------ food stalls and shops of UTC
def food():
    s = Scene("food", 60.0); r = s.r; m = "b_unlad_in"
    for x, z, w, *h in part(m, "EAT", []): s.add(s.who("uniform", "shirt"), (x, h[0] if h else 0.0, z), w, *(("Eat", "SitTalk") if r.random() < 0.75 else ("SitTalk", "Eat")), tint=r.choice(SHIRTS))
    for x, z, w, *h in part(m, "VENDORS", []): s.add(s.who("vendor"), (x, h[0] if h else 0.0, z), w, "Serve", "Idle", tint=r.choice(SHIRTS))
    for x, z, w, *h in part(m, "QUEUE", []) + part(m, "INSIDE", []): s.add(s.who("uniform", "shirt"), (x, h[0] if h else 0.0, z), w, "Idle", "Phone", "Talk", tint=r.choice(SHIRTS))
    for x, z, w, *h in part(m, "SEATED", []): s.add(s.who("uniform"), (x, h[0] if h else 0.0, z), w, "Sit")
    for p in s.people:                                   # one stands on the 5 cm base of the grill, one had the bag in the cloth of a tent
        x, y, z = p["at"]
        if math.dist((x, z), (-135.10, 170.65)) < 0.1: p["at"] = [x, round(y + 0.05, 3), z]
        if math.dist((x, z), (-94.87, 133.30)) < 0.1: p["at"] = [round(x - 0.25, 3), y, z]
    return s


def library():
    """Readers at the tables of the library hall and visitors along its shelves."""
    s = Scene("library", 60.0); r = s.r; import b_library
    if not b_library.OPEN: return s
    import relief; from b_library_in import SEATS, INSIDE; low = lambda x, z: places.P.LOW + float(relief.lift(x, z))
    for x, z, w, h in SEATS:
        if r.random() < 0.6: a, b = seated(x, z, w); s.add(s.who("uniform"), ("=", a, low(x, z) + h, b), w, "Sit", "SitTalk")
    for x, z, w, h in INSIDE: s.add(s.who("uniform", "shirt"), ("=", x, low(x, z) + h, z), w, "Idle", "Phone", "Talk", tint=r.choice(SHIRTS))
    return s


# ------------------------------------------------------------------ entrance, covered walk, gate
def welcome():
    s = Scene("welcome", 60.0)
    # beside the lines of the walkers, clear of walls, kerbs and plants
    for x, z, n in ((6.0, 17.5, 3), (18.0, 17.5, 4), (11.5, 59.5, 3), (15.8, 96.0, 2), (8.0, 45.5, 3), (-45.0, 17.5, 2), (-131.0, 8.6, 2), (-146.0, 8.6, 3), (-131.5, -48.0, 2), (-100.5, 157.0, 2), (8.6, 177.0, 2)): s.group(x, z, n)
    # On the front steps: treads of 0.30 m and risers of 0.2175 m, so whoever sits on one tread has the feet two treads lower, and the root lies seven centimetres inside the tread between them.
    top, band = part("b_main", "TERRACE", 1.92), part("b_main", "BAND", 1.05)
    for x, h, z, w in ((5.35, top - 0.435, 9.13, 0.1), (4.5, top - 0.435, 9.13, -0.2), (-5.2, band, 9.73, 0.2), (-4.3, band, 9.73, -0.1), (-3.5, band, 9.73, 0.0)): s.add(s.who("uniform"), (x, h, z), w, "Sit", "SitTalk")
    for x, h, z, w in ((9.2, 0.29, 171.0, 2.6), (-3.4, 0.0, 171.6, 0.3)): s.add(s.who("guard"), (x, h, z), w, "Idle", "Wave")
    # bag check under the terrace, at the entrance below the front stairs: the guard at the table and the queue
    for role, x, h, z, w, *do in (("guard", 2.3, -1.5, 3.95, -1.57, "Talk", "Idle"), ("uniform", 0.72, -1.5, 4.0, 1.57, "Talk", "Idle"), ("uniform", 0.7, -1.5, 5.05, 3.14, "Idle"),
                                  ("uniform", 0.78, -1.5, 6.1, 3.14, "Phone", "Idle"), ("uniform", 0.7, -1.5, 7.2, 3.14, "Idle"), ("uniform", 0.85, -1.5, 8.35, 2.94, "Talk", "Idle"), ("uniform", 1.45, -1.5, 8.6, -1.87, "Talk", "Idle")): s.add(s.who(role), (x, h, z), w, *do)
    return s


def everything():
    out = []
    for make in (volleyball, program, forum, food, library, welcome):
        s = make()
        if s.people: out.append(s.json())
    return out


def check():
    total = 0
    for s in everything():
        P_ = s["people"]; total += len(P_); close = [(a["at"], b["at"]) for i, a in enumerate(P_) for b in P_[:i] if math.dist(a["at"], b["at"]) < 0.42]; names = {}
        for p in P_: names[p["model"]] = names.get(p["model"], 0) + 1
        print(s["id"], len(P_), "people,", len(names), "faces, most often", max(names.values()), "times;", len(close), "too close", close[:2])
    print(total, "people take part")


if __name__ == "__main__":
    check()

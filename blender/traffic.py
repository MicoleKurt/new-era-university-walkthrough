"""Moving vehicles on the roads of the campus: where they drive, the rules they keep, and where each of them is at a moment.

    python blender/traffic.py                 # writes the key "traffic" of public/data/campus.json, and checks the paths
    python blender/traffic.py --drive 300     # lets them drive for some seconds and counts mistakes
    python blender/traffic.py --models        # writes public/models/traffic.glb, bodies and wheels apart

The directions follow the traffic plan that the university published with its campus map: in and out at the main gate, around the rotunda
against the clock, east on the lower road, west past the Main Building, and out over the exit road. src/world/traffic.ts drives by the
same rules as `Traffic` below, which is there for the film and the pictures.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.ndimage import gaussian_filter1d

import site_plan as P

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KMH = 1 / 3.6
SEAT = 0.35                       # room a car keeps to its sides, half of it for a motorcycle

# ------------------------------------------------------------------ who drives
# share of the traffic on the avenue, pull in m/s2, cruising speed against the others, paints as (name in vehicles.PAINT, weight)
CAR = (("white", 38), ("silver", 17), ("grey", 14), ("black", 16), ("darkred", 4), ("darkblue", 4), ("bronze", 4), ("beige", 3))
KINDS = dict(
    sedan=dict(share=17, pull=1.5, pace=1.0, paint=CAR), hatch=dict(share=8, pull=1.4, pace=0.98, paint=CAR), mpv=dict(share=11, pull=1.3, pace=0.96, paint=CAR), suv=dict(share=9, pull=1.5, pace=1.02, paint=CAR),
    pickup=dict(share=4, pull=1.4, pace=1.0, paint=(("white", 30), ("grey", 25), ("silver", 15), ("black", 20), ("bronze", 10))), van=dict(share=4, pull=1.1, pace=0.94, paint=(("white", 8), ("silver", 2))),
    truck=dict(share=2.5, pull=0.8, pace=0.85, paint=(("white", 1),)), jeepney=dict(share=5, pull=0.9, pace=0.86, paint=(("red", 3), ("darkblue", 3), ("green", 2), ("steel", 3), ("yellow", 1))), tricycle=dict(share=2, pull=1.0, pace=0.72, paint=(("darkblue", 1),)),
    motorcycle=dict(share=30, pull=2.3, pace=1.14, paint=(("black", 5), ("grey", 3), ("white", 3), ("darkblue", 2), ("darkred", 2), ("silver", 1))),
)
MODEL = dict(motorcycle="motorcycle_ridden")
GUESTS = ("sedan", "hatch", "mpv", "suv", "pickup", "van", "motorcycle")      # who has business on the campus


def shapes():
    """Sizes and axles of every kind, from the models: length, width, height, z of the front and rear axle, half track, wheel radius."""
    import vehicles as V
    out = {}
    for k in KINDS:
        if k in V.CARS: c = V.CARS[k]; L = c["L"]; f = L / 2 - c["front"]; out[k] = (L, 2 * max(x for x, _ in c["plan"]), c["H"], f, f - c["base"], c["track"], c["tyre"][0] / 2 - 0.004)
    out["truck"] = (6.2, 2.1, 3.06, 6.2 / 2 - V.CAB["front"], 6.2 / 2 - 4.46, 0.82, 0.3835); out["jeepney"] = (6.35, 1.96, 2.3, 6.35 / 2 - 0.78, 6.35 / 2 - 4.55, 0.74, 0.366)
    out["tricycle"] = (2.3, 1.95, 1.72, 0.92, -0.42, 0.6, 0.27); out["motorcycle"] = (1.9, 0.78, 1.7, 0.65, -0.625, 0.0, 0.256)
    return out


# ------------------------------------------------------------------ the roads, as points (x, z) the middle of a vehicle passes
_C = ((-700, 200.6), (-500, 198.8), (-420, 197.75), (-345, 197.0), (-305, 196.7), (-255, 196.1), (-180, 195.2), (-100, 194.5), (-50, 193.9), (0, 193.6), (50, 193.2), (100, 192.85), (150, 192.4), (200, 192.15), (240, 191.05), (390, 192.4), (534, 193.1))
EAST, WEST = 430.0, -470.0


def avenue(x, off):
    return (x, float(np.interp(x, *zip(*_C))) + off)


def stretch(x0, x1, off, step=30.0):
    n = max(2, int(abs(x1 - x0) / step) + 1)
    return [avenue(float(x), off) for x in np.linspace(x0, x1, n)]


OUTER, INNER = 5.35, 2.2          # middle of the lanes from the middle of the avenue; the lane line lies at 3.8
RX, RZ, RR = P.ROTUNDA[0], P.ROTUNDA[1], 12.0


def ring(a0, a1, r=RR):
    """Around the rotunda against the clock, from one compass direction to another (0 south, 90 east, 180 north, 270 west)."""
    return [(RX + r * math.sin(math.radians(a)), RZ + r * math.cos(math.radians(a))) for a in np.linspace(a0, a1, max(2, int(abs(a1 - a0) / 12) + 1))]


IN = [*stretch(EAST, 32, -OUTER), (22, 188.2), (14.5, 187.6), (9.0, 184.6), (5.6, 180.0), (3.9, 174.5), (3.7, 169), (3.7, 158), (3.7, 120), (3.7, 80), (3.8, 64), (4.9, 57.8), (7.6, 53.0)]
ACROSS = [*stretch(WEST, -26, INNER), (-14, 195.9), (-7, 195.0), (-1.2, 191.8), (2.4, 186.8), (3.6, 181), (3.8, 174.5), *IN[IN.index((3.7, 169)):]]
OUT = [(-7.0, 54.6), (-5.4, 60.0), (-5.1, 66), (-5.1, 100), (-5.1, 140), (-5.1, 168), (-5.15, 178), (-5.9, 183.2), (-8.6, 186.8), (-13.5, 188.3), (-22, 188.6), *stretch(-34, WEST, -OUTER)]
# past the Main Building: the lower road eastwards, up at its end and back on the road at the steps
FRONT = [(11.6, 28.9), (17, 26.6), (24, 25.6), (34, 25.4), (60, 25.4), (100, 25.3), (140, 25.2), (150, 24.9), (155.6, 22.3), (156.3, 18.6), (152, 16.4), (140, 17.6), (100, 18.3), (60, 18.4), (30, 18.4), (0, 18.4), (-22, 18.4), (-31, 18.6), (-35.0, 21.2), (-33.4, 25.8), (-26.0, 29.4), (-17.8, 34.2), (-13.6, 40.2), (-11.8, 46.6), (-9.3, 51.2)]
SCHOOL = [(-6, 28.8), (-14, 28.2), (-23, 28.2), (-30.0, 26.6), (-32.4, 22.2), (-35.4, 18.9), (-42, 18.4), (-60, 18.3), (-92, 18.1), (-110, 17.6), (-150, 17.2), (-196, 14.8), (-206.6, 14.8), (-211.4, 19.6), (-208.0, 28.5), (-207.2, 36), (-208.4, 46), (-212.0, 60), (-214.6, 74), (-216.0, 88), (-217.0, 104), (-217.0, 150), (-216.4, 166), (-216.1, 172), (-215.6, 178), (-215.5, 184), (-215.7, 187.2), (-218.2, 190.2), (-224, 190.8), (-234, 190.4), *stretch(-250, WEST, -OUTER)]
MANAGEMENT = [*stretch(EAST, -140, -OUTER), (-157, 189.9), (-165.2, 189.9), (-167.6, 187.5), (-166.0, 183.0), (-165.3, 179.0), (-161.6, 174.0), (-159.1, 168), (-159.2, 163), (-161.4, 158.4), (-166.5, 156.5), (-176, 156.1), (-196, 156.1), (-205.5, 155.6), (-210.0, 151), (-210.9, 144), (-210.9, 126), (-209.2, 121.8), (-203.5, 119.0), (-190, 118.9), (-150, 119.0), (-131, 119.0), (-124.8, 121.4), (-122.6, 127), (-122.6, 148), (-123.6, 154.2), (-129, 157.0), (-140, 157.0), (-155, 157.0), (-160.4, 159.0), (-162.7, 164), (-162.9, 170.5), (-164.6, 175.0), (-167.2, 180), (-167.4, 183.0), (-168.8, 187.2), (-171.6, 190.2), (-179, 190.3), *stretch(-196, WEST, -OUTER)]
JEEPNEYS = ("jeepney",)
RESTING = ()


def journeys():
    """name -> points, seconds between two vehicles, who, and where they stop: x, z, share of the vehicles, seconds, kinds, metres to the right."""
    curb = lambda x, side: dict(at=avenue(x, side * OUTER), share=0.7, wait=(6, 15), who=JEEPNEYS, aside=0.75); guard = dict(at=(3.75, 171.6), share=0.85, wait=(2.5, 6), who=None, aside=0.0)
    steps = dict(at=ring(0, 172)[-1], share=0.55, wait=(8, 18), who=None, aside=0.9); inn = [*IN, *ring(48, 172)]; home = [*ring(184, 320), *OUT]
    return {
        "west": dict(p=stretch(EAST, WEST, -OUTER), every=9.5, beside="west_inner", line=-1, stops=[curb(52, -1), curb(-54, -1), curb(-242, -1)]), "west_inner": dict(p=stretch(EAST, WEST, -INNER), every=9.0, beside="west", line=1),
        "east": dict(p=stretch(WEST, EAST, OUTER), every=9.5, beside="east_inner", line=-1, stops=[curb(-214, 1), curb(-36, 1), curb(66, 1)]), "east_inner": dict(p=stretch(WEST, EAST, INNER), every=9.0, beside="east", line=1),
        "visit": dict(p=[*inn, *home], every=70, who=GUESTS, stops=[guard, steps]), "visit_across": dict(p=[*ACROSS, *ring(48, 172), *home], every=115, who=GUESTS, stops=[guard, steps]),
        "front": dict(p=[*IN, *ring(48, 138), *FRONT, *OUT], every=120, who=GUESTS, stops=[guard, dict(at=(-1.0, 18.4), share=0.4, wait=(6, 12), who=None, aside=0.0)]),
        "school": dict(p=[*inn, *SCHOOL], every=150, who=GUESTS, stops=[guard, dict(at=(-215.5, 181.6), share=0.7, wait=(2, 4), who=None, aside=0.0)]),
        "management": dict(p=MANAGEMENT, every=95, who=GUESTS, stops=[dict(at=(-165.4, 180.0), share=0.8, wait=(2, 5), who=None, aside=0.0), dict(at=(-176, 156.1), share=0.6, wait=(8, 16), who=None, aside=0.0)]),
    }


LIMIT = dict(west=42, west_inner=45, east=42, east_inner=45)      # km/h on the avenue; everywhere else by the place
SLOW = 17.0                       # km/h on the campus
STEP = 1.0


def along(points, soft=2.2):
    """A smooth path with a point every metre through or close to the given ones."""
    p = np.array(points, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.arange(0, s[-1], 0.25); q = np.stack([np.interp(t, s, p[:, i]) for i in (0, 1)], 1); q = gaussian_filter1d(q, soft / 0.25, axis=0, mode="nearest")
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t = np.arange(0, s[-1], STEP); return np.stack([np.interp(t, s, q[:, i]) for i in (0, 1)], 1)


TRACK = 0.75                      # metres from the middle of a vehicle to its wheels


def bed(p):
    """Height of the road under the path, and how much it rises towards the driver's left in metres per metre. Both come from the two tracks
    in which wheels roll: in a hollow or on a crown the middle of the lane says little about them, and wheels would sink in on one side.
    Kerbs beside the road do not count, and dropped kerbs are smoothed as a wheel and its spring would."""
    import terrain
    d = np.gradient(gaussian_filter1d(p, 1.5, axis=0, mode="nearest"), axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9; l = np.stack([d[:, 1], -d[:, 0]], 1) * TRACK          # to the left of (x, z) lies (z, -x)
    plan = lambda x, z: P.ground(x, z) if x > -420 else P.LOW
    def road(q):
        y = np.array([plan(x, z) for x, z in q]); m = np.array([plan(x, z) for x, z in p]); return np.where(np.abs(y - m) < 0.13, y, m) + np.asarray(terrain.ground(q[:, 0], q[:, 1]), float)
    a, b = road(p + l), road(p - l); soft = lambda v: gaussian_filter1d(v, 0.8, mode="nearest"); return soft((a + b) / 2), soft(np.clip((a - b) / (2 * TRACK), -0.25, 0.25))


def speeds(p, name):
    """What the place allows, in m/s: slower in bends, with the time it takes to slow down before them."""
    d = np.gradient(gaussian_filter1d(p, 1.5, axis=0, mode="nearest"), axis=0); a = np.unwrap(np.arctan2(d[:, 0], d[:, 1])); bend = np.abs(np.gradient(a)) / STEP; street = np.abs(p[:, 1] - np.interp(p[:, 0], *zip(*_C))) < 7.0
    v = np.minimum(np.where(street, LIMIT.get(name, 40) * KMH, SLOW * KMH), np.sqrt(1.5 / np.maximum(bend, 1e-4))); v = np.maximum(v, 1.9)
    for i in range(len(v) - 2, -1, -1): v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * 1.3 * STEP))
    return v


_routes = {}


def routes():
    """Every journey as arrays with a point per metre, its stops as distances, and where it gives way."""
    if _routes: return _routes
    out = {}
    for name, j in journeys().items():
        if name in RESTING: continue
        p = along(j["p"]); y, lean = bed(p); r = dict(id=name, p=p, y=y, lean=lean, v=speeds(p, name), every=j["every"], beside=j.get("beside"), line=j.get("line", 0), who=j.get("who"), stops=[])
        for s in j.get("stops", ()): r["stops"].append(dict(at=int(np.hypot(*(p - s["at"]).T).argmin()), share=s["share"], wait=s["wait"], who=s["who"], aside=s["aside"]))
        out[name] = r
    rank = lambda r, i: 3 if abs(r["p"][i, 1] - np.interp(r["p"][i, 0], *zip(*_C))) < 7.0 and abs(math.cos(heading(r, i))) < 0.12 else 2 if 9 < math.hypot(r["p"][i, 0] - RX, r["p"][i, 1] - RZ) < 13.2 else 1
    for a in out.values():
        a["yield"] = []
        for b in out.values():
            if a is b: continue
            D = np.hypot(a["p"][:, None, 0] - b["p"][None, :, 0], a["p"][:, None, 1] - b["p"][None, :, 1]); near = D.min(1) < 2.3; edge = np.flatnonzero(near & ~np.r_[True, near[:-1]])      # where a comes into the way of b
            for i in edge:
                k = i
                while k + 1 < len(near) and near[k + 1] and k - i < 9: k += 1
                before = max(0, i - 4); j0, j1 = int(D[i].argmin()), int(D[k].argmin()); j0, j1 = min(j0, j1), max(j0, j1); bb = max(0, j0 - 4)
                if rank(a, before) < rank(b, bb) or (rank(a, before) == rank(b, bb) and j0 - bb > 2 and D[before].min() > 2.3 and a["id"] > b["id"] and rank(a, before) < 3): a["yield"].append(dict(at=int(i) - 2, to=b["id"], span=(int(j0), int(j1) + 1), way=int(k - i) + 3))
        # nobody waits between two lanes that belong together: all of them have to be free before the first
        a["yield"].sort(key=lambda y: y["at"])
        for y, z in zip(a["yield"], a["yield"][1:]):
            if z["at"] - y["at"] < 14: z["way"] += z["at"] - y["at"]; z["at"] = y["at"]
    # the gate of the School of Management is as wide as one car: whoever is in it goes first
    m = out.get("management")
    if m:
        k = lambda x, z, a, b: a + int(np.hypot(*(m["p"][a:b] - (x, z)).T).argmin()); n = len(m["p"]); half = int(np.hypot(*(m["p"] - (-150, 119)).T).argmin())
        into, inside, back, gone = k(-157.0, 189.9, 0, half), k(-159.8, 169.2, 0, half), k(-162.7, 166.0, half, n), k(-170.8, 188.9, half, n)
        m["yield"] += [dict(at=into, to="management", span=(back + 6, gone), way=inside - into), dict(at=back, to="management", span=(into + 6, inside), way=gone - back)]; m["yield"].sort(key=lambda y: y["at"])
    _routes.update(out); return _routes


def heading(r, i):
    p = r["p"]; a, b = p[max(0, i - 1)], p[min(len(p) - 1, i + 1)]; return math.atan2(b[0] - a[0], b[1] - a[1])


# ------------------------------------------------------------------ driving
RATE = 0.1                        # seconds between two decisions of a driver
GAP = 1.9                         # metres between two standing cars
AHEAD = 1.15                      # seconds a driver stays behind the next one


class Vehicle:
    def __init__(self, kind, paint, size, route, at, r):
        self.kind, self.paint, (self.L, self.W, self.H, self.zf, self.zr, self.track, self.radius) = kind, paint, size; self.route, self.at, self.r = route, at, r; c = KINDS[kind]; self.pull = c["pull"]; self.pace = c["pace"] * r.uniform(0.93, 1.08)
        self.moto = kind == "motorcycle"; self.v = route["v"][min(int(at), len(route["v"]) - 1)] * self.pace; self.a = self.turn = 0.0; self.side = self.home = route["line"] * (1.6 if r.random() < 0.6 else -0.9) if self.moto and route["line"] else 0.0
        self.stops = self.plan(route); self.wait = 0.0; self.calm = r.uniform(2, 8); self.idle = 0.0

    def plan(self, route):
        return [dict(s, seconds=self.r.uniform(*s["wait"])) for s in route["stops"] if s["at"] > self.at + 25 and (s["who"] is None or self.kind in s["who"]) and self.r.random() < s["share"]]

    def spot(self, d=0.0):
        """x, y, z and direction of the path `d` metres before the middle of the vehicle, moved to its side of the lane."""
        r = self.route; s = min(max(self.at + d, 0.0), len(r["p"]) - 1.001); i = int(s); f = s - i; p, q = r["p"][i], r["p"][i + 1]; u, w = q - p; n = math.hypot(u, w); u, w = u / n, w / n
        return p[0] + (q[0] - p[0]) * f - w * self.side, r["y"][i] + (r["y"][i + 1] - r["y"][i]) * f, p[1] + (q[1] - p[1]) * f + u * self.side, math.atan2(u, w)

    def settle(self):
        """Both axles run on the path. Keeps the middle, the direction and the points that others look out for."""
        a, b = self.spot(self.zf), self.spot(self.zr); self.yaw = math.atan2(a[0] - b[0], a[2] - b[2]); t = -self.zr / (self.zf - self.zr); self.x, self.y, self.z = (b[i] + (a[i] - b[i]) * t for i in range(3)); self.climb = math.atan2(a[1] - b[1], self.zf - self.zr)
        self.steer = math.atan2(math.sin(a[3] - self.yaw), math.cos(a[3] - self.yaw)); s, c = math.sin(self.yaw), math.cos(self.yaw); n = max(2, math.ceil(self.L / 2)); self.body = [(self.x + s * d, self.z + c * d) for d in np.linspace(-self.L / 2, self.L / 2, n + 1)]


def place(r, x, z, a, b):
    """Nearest place of a route between two distances: how far along, and how far to the right. None when it lies beyond them."""
    a, b = max(0, int(a)), min(len(r["p"]) - 1, int(b))
    if b - a < 2: return None
    p = r["p"][a:b]; i = int(((p[:, 0] - x) ** 2 + (p[:, 1] - z) ** 2).argmin())
    if i == 0 or i == len(p) - 1: return None
    q = r["p"][a + i]; u, w = r["p"][a + i + 1] - r["p"][a + i - 1]; n = math.hypot(u, w); u, w = u / n, w / n; dx, dz = x - q[0], z - q[1]; return a + i + dx * u + dz * w, dz * u - dx * w


class Traffic:
    """Everybody on the road. `people()` returns x, z and speed along both of whoever is on foot nearby."""

    def __init__(self, seed=1, people=lambda: (), share=1.0):
        self.r = random.Random(seed); self.people, self.share = people, share; self.sizes = shapes(); self.cars = []; self.due = {}; self.clock = 0.0; self.late = 0.0; self.kinds = list(KINDS)
        for r in routes().values():      # the road is already full when somebody looks
            s = len(r["p"]) - 20.0; street = r["beside"]
            while s > 10:
                if (street or s < 380) and not any(math.hypot(c.x - r["p"][int(s)][0], c.z - r["p"][int(s)][1]) < 13 for c in self.cars): self.enter(r, s)
                s -= max(14.0, self.pause(r) * 10.5) if street else max(200, self.pause(r) * 10)
            self.due[r["id"]] = self.pause(r)

    def pause(self, r):
        return 1.8 + self.r.expovariate(1 / max(0.1, r["every"] / self.share - 1.8))

    def enter(self, r, at=3.5):
        names = [k for k in self.kinds if r["who"] is None or k in r["who"]]; kind = self.r.choices(names, [KINDS[k]["share"] for k in names])[0]; paint = self.r.choices(*zip(*KINDS[kind]["paint"]))[0]; c = Vehicle(kind, paint, self.sizes[kind], r, at, self.r); c.settle(); self.count = getattr(self, "count", 0) + 1; c.number = self.count; self.cars.append(c); return c

    def leader(self, c, r, at, side, room=0.0):
        """Free metres before a vehicle on a route, and how fast what limits them moves away."""
        look = 14 + c.v * 3.2 + c.L / 2; gap, speed = math.inf, 0.0
        for o in self.cars:
            if o is c or abs(o.x - c.x) > look + 8 or abs(o.z - c.z) > look + 8: continue
            wide = (c.W + o.W) / 2 + (0.18 if c.moto or o.moto else SEAT) + room; m = place(r, o.x, o.z, at - 4, at + look)
            if not m or m[0] < at + 0.3: continue
            for x, z in o.body:
                q = place(r, x, z, at - 2, at + look)
                if q and q[0] > at and abs(q[1] - side) < wide and q[0] - at - c.L / 2 < gap: gap = q[0] - at - c.L / 2; i = min(int(q[0]), len(r["p"]) - 2); speed = o.v * math.cos(o.yaw - heading(r, i))
        for x, z, u, w in self.people():
            if abs(x - c.x) > look or abs(z - c.z) > look: continue
            for t in (0.0, 0.8, 1.6, 2.4):
                q = place(r, x + u * t, z + w * t, at - 2, at + look)
                if q and q[0] > at + c.L / 2 - 0.5 and abs(q[1] - side) < c.W / 2 + (0.6 if t == 0 else 0.3) and q[0] - at - c.L / 2 - 0.9 < gap: gap, speed = q[0] - at - c.L / 2 - 0.9, 0.0
        return gap, max(0.0, speed)

    def pull(self, c, gap, speed, want):
        """Intelligent driver model (Treiber, Hennecke, Helbing 2000)."""
        free = 1 - (c.v / max(want, 0.1)) ** 4
        if gap == math.inf: return c.pull * max(free, -1.5)
        s = GAP * (0.7 if c.moto else 1) + max(0.0, c.v * AHEAD + c.v * (c.v - speed) / (2 * math.sqrt(c.pull * 2.0))); return c.pull * max(min(free, 1 - (s / max(gap, 0.1)) ** 2), -7 / c.pull)

    def think(self, c):
        r = c.route; i = min(int(c.at), len(r["v"]) - 1); want = r["v"][i] * c.pace; front = c.at + c.L / 2; gap, speed = self.leader(c, r, c.at, c.side); a = self.pull(c, gap, speed, want); aside = c.home; room = GAP * (0.7 if c.moto else 1)
        if c.stops:
            s = c.stops[0]; left = s["at"] - front
            if left < 30 and s["aside"]: aside = s["aside"] * step01((30 - left) / 22)
            if left < 45: a = min(a, self.pull(c, max(left, 0.05) + room - 0.2, 0.0, want))
            if left < 1.2 and c.v < 0.15:
                s["seconds"] -= RATE
                if s["seconds"] <= 0: c.stops.pop(0)
            elif left < -2: c.stops.pop(0)
        for y in r["yield"]:
            left = y["at"] - front
            if not -0.8 < left < 28: continue
            # metres until the tail is out of the way, and the seconds that takes from the present speed
            o_ = routes()[y["to"]]; d = max(left, 0) + y["way"] + c.L + 1; clear = 1.4 + min(d / max(2.5, c.v), (math.sqrt(c.v**2 + 2 * c.pull * 0.8 * d) - c.v) / (c.pull * 0.8))
            if any(o.route is o_ and y["span"][0] - max(o.v, 1.0) * clear - o.L / 2 - 2 < o.at < y["span"][1] + o.L / 2 + 0.5 and not (o.v < 0.2 and (o.at < y["span"][0] - 6 or c.idle > o.idle > 8)) for o in self.cars if o is not c): a = min(a, self.pull(c, max(left, 0.05) + room - 0.4, 0.0, want))
        c.calm -= RATE
        if r["beside"] and c.calm < 0 and not c.stops and c.v < want * 0.75 and gap < 30 and (c.v > 1.5 or gap > 6) and 30 < c.at < len(r["p"]) - 60: self.change(c, a, want)
        c.side_to = c.side if self.beside(c, aside) else aside; c.a += (max(a, -7.0) - c.a) * 0.55

    def beside(self, c, aside):
        """Is somebody next to a vehicle on the side it wants to move to?"""
        if abs(aside - c.side) < 0.05: return False
        for o in self.cars:
            if o is c or abs(o.x - c.x) > 12 or abs(o.z - c.z) > 12: continue
            q = place(c.route, o.x, o.z, c.at - 14, c.at + 14)
            if q and abs(q[0] - c.at) < (c.L + o.L) / 2 + 0.6 and 0 < (q[1] - c.side) * (1 if aside > c.side else -1) < (c.W + o.W) / 2 + 0.35 + abs(aside - c.side): return True
        return False

    def change(self, c, now, want):
        """Moves over to the other lane when that is quicker and leaves the one behind enough room."""
        o_ = routes()[c.route["beside"]]; m = place(o_, c.x, c.z, c.at - 25, c.at + 25); c.calm = 1.0
        if not m: return
        at, side = m; gap, speed = self.leader(c, o_, at, 0.0)
        if self.pull(c, gap, speed, want) < now + 0.5 or gap < 5: return
        for o in self.cars:
            if o is c or abs(o.x - c.x) > 45: continue
            q = place(o_, o.x, o.z, at - 45, at + c.L)
            if q and abs(q[1]) < 1.9 and at - q[0] < (c.L + o.L) / 2 + 3 + max(0.0, o.v - c.v) * 2.5 + o.v * 0.4: return
        c.route, c.at, c.side, c.stops, c.calm = o_, at, side, [], 7.0; c.home = o_["line"] * (1.6 if c.home * o_["line"] < 0 else -0.9) if c.moto and c.home else 0.0

    def move(self, dt):
        self.clock += dt; self.late += dt
        while self.late >= RATE:
            self.late -= RATE
            for c in self.cars: self.think(c)
        for c in self.cars:
            v = max(0.0, c.v + c.a * dt); d = (c.v + v) / 2 * dt; c.v = 0.0 if v < 0.03 and c.a <= 0 else v; c.at += d; c.turn += d / c.radius; go = min(1.0, dt * 1.4) * min(1.0, c.v / 3); c.side += max(-1.3 * dt, min(1.3 * dt, (c.side_to - c.side) * go)) if hasattr(c, "side_to") else 0; c.settle(); c.idle = 0.0 if c.v > 0.3 else c.idle + dt
        self.cars = [c for c in self.cars if c.at < len(c.route["p"]) - c.L / 2 - 1]
        for n, r in routes().items():
            self.due[n] -= dt
            if self.due[n] <= 0 and all(math.hypot(c.x - r["p"][4][0], c.z - r["p"][4][1]) > c.L / 2 + 9 for c in self.cars): self.enter(r); self.due[n] = self.pause(r)


def step01(t):
    t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def moving(t0, t1, fps=24, seed=1, people=lambda: (), warm=60.0):
    """Every vehicle between two moments: a list of (kind of model, paint, frames, its number, which stays the same whatever the moments), a frame being (number, x, y, z, yaw, climb, wheel angle, steering angle, share of the brakes).
    Coordinates are those of the campus: y up, z south, yaw 0 facing south. The road has been busy for `warm` seconds before."""
    T = Traffic(seed, people); dt = 1 / fps; first, last = int(round(t0 * fps)), int(round(t1 * fps)); seen = {}
    for _ in range(int(warm / RATE)): T.move(RATE)
    for n in range(last + 1):
        if n >= first:
            for c in T.cars: seen.setdefault(id(c), (MODEL.get(c.kind, c.kind), c.paint, [], c))[2].append((n, float(c.x), float(c.y), float(c.z), float(c.yaw), float(c.climb), float(c.turn), float(c.steer), min(1.0, max(0.0, -c.a - 0.4))))
        T.move(dt)
    return [(*q[:3], q[3].number) for q in seen.values()]


PEOPLE = ("motorcycle_ridden", "jeepney", "tricycle")      # their riders and passengers can be seen, and have no faces


def scene(t0, t1, fps=24, seed=1, near=None, warm=60.0, first=0, without=(), clear=0.0, path=()):
    """Puts the traffic between two moments into the Blender scene: bodies on their springs, wheels that turn and steer. One frame for t0 == t1, keys for
    every frame otherwise, the first of them at frame `first`. `near`: x, z, metres; whoever never comes that close is left out.
    `without`: kinds that stay away. `clear`: whoever has visible people on board and would come closer than this many metres to the camera is left out.
    `path`: the way of the camera over the whole shot, (second, x, z) in order. Who is left out is decided over all of it, so that parts of a shot which
    are rendered on different machines show the same vehicles."""
    import bpy
    import b_street as B, vehicles as V
    S = bpy.context.scene.collection.objects; bikes = {}; count = 0; r = None

    def parts(kind, paint):
        """Objects of the body, and wheels as (objects, x, y, z in the vehicle's frame, does it steer)."""
        if kind == "motorcycle_ridden":
            i = r.randrange(len(B.RIDERS))
            if i not in bikes: M, W = split(B._rider_bike(i), ((-0.65, 0.252), (0.625, 0.260)), (0.252, 0.260)); mats = lambda n: B.mats(n) if n in B.look.SPEC else V.surface(n); bikes[i] = M.mesh(f"moving_bike{i}", mats), [w.mesh(f"moving_bike{i}_wheel{j}", mats) for j, w in enumerate(W)]
            m, w = bikes[i]; return [bpy.data.objects.new("rider", m)], [([bpy.data.objects.new("wheel", q)], 0.0, y, z, y < 0) for q, (y, z) in zip(w, ((-0.65, 0.252), (0.625, 0.260)))]
        objs = V.model(kind, paint, 3) if kind in V.CARS else V.model(kind, paint) if kind in V.HEAVY else V.model(kind); rolling = [o for o in objs if "_wheel" in o.name]; return [o for o in objs if o not in rolling], [([o], *o.location, o.location.y < -0.3) for o in rolling]

    a, b = (min(t0, path[0][0]), max(t1, path[-1][0])) if path else (t0, t1); way = np.array(path, float) if path else None; f0, f1 = round(t0 * fps), round(t1 * fps); left = 0
    for kind, paint, frames, number in moving(a, max(b, a + 0.01), fps, seed, warm=warm):
        gap = lambda f: math.hypot(f[1] - np.interp(f[0] / fps, way[:, 0], way[:, 1]), f[3] - np.interp(f[0] / fps, way[:, 0], way[:, 2])) if path else math.hypot(f[1] - near[0], f[3] - near[1]) if near else math.inf
        if near and min(math.hypot(f[1] - near[0], f[3] - near[1]) for f in frames) > near[2]: continue
        if kind in without or clear and kind in PEOPLE and min(map(gap, frames)) < clear + 1.5: left += 1; continue      # measured from the middle of the vehicle
        frames = [f for f in frames if f0 <= f[0] <= max(f1, f0)]
        if not frames: continue
        r = random.Random(seed * 1000 + number)
        body, wheels = parts(kind, paint); e, spring = (bpy.data.objects.new(n, None) for n in (f"moving_{number}", f"spring_{number}")); S.link(e); S.link(spring); spring.parent = e; hubs = []; count += 1
        for k, o in enumerate([*body, *(q for w in wheels for q in w[0])]): o.name = f"vehicle_{number}_{k}"      # dirt, film and number plate follow from the name
        for o in body: S.link(o); o.parent = spring
        for objs, x, y, z, front in wheels:
            h = bpy.data.objects.new(f"hub_{number}", None); S.link(h); h.parent = spring if kind.startswith("motorcycle") else e; h.location = (x, y, z); hubs.append((h, front))
            for o in objs: S.link(o); o.parent = h; o.location = (0, 0, 0)
        start = round(t0 * fps); still = t0 == t1
        for n, x, y, z, yaw, climb, turn, steer, brake in frames[:1] if still else frames:
            f = first + n - start; e.location = (x, -z, y); e.rotation_euler = (-climb, 0, yaw); spring.rotation_euler = (0.018 * brake, 0, 0); moved = [(e, "location"), (e, "rotation_euler"), (spring, "rotation_euler")]
            for h, front in hubs: h.rotation_euler = (turn, 0, steer if front else 0); moved.append((h, "rotation_euler"))
            if not still: [o.keyframe_insert(k, frame=f) for o, k in moved]
    print("moving vehicles in the scene:", count, "left out:", left, flush=True)


# ------------------------------------------------------------------ for the page
def data():
    """The key "traffic" of campus.json, see docs/CONTRACT.md."""
    from shapely.geometry import LineString
    S = shapes(); out = []
    for r in routes().values():
        lean = r["lean"]; q = np.column_stack([r["p"][:, 0], r["y"], r["p"][:, 1], r["v"] * 1.6, lean]); keep = [0]; i = 0      # as few points as describe the path to 2 cm and the speed to 0.05 m/s
        while i < len(q) - 1:
            j = min(i + 40, len(q) - 1)
            while j > i + 1:
                t = np.linspace(0, 1, j - i + 1)[:, None]
                if np.abs(q[i] + (q[j] - q[i]) * t - q[i : j + 1]).max() < 0.025 and np.abs(q[i, 1] + (q[j, 1] - q[i, 1]) * t[:, 0] - q[i : j + 1, 1]).max() < 0.008 and np.abs(q[i, 4] + (q[j, 4] - q[i, 4]) * t[:, 0] - q[i : j + 1, 4]).max() < 0.008: break
                j = i + max(1, (j - i) * 2 // 3)
            keep.append(j); i = j
        p = [[round(float(a), 2) for a in (x, y, z)] + [round(float(v), 2)] + ([round(float(c), 3)] if abs(c) >= 0.004 else []) for (x, z), y, v, c in ((r["p"][i], r["y"][i], r["v"][i], lean[i]) for i in keep)]
        out.append({k: v for k, v in dict(id=r["id"], points=p, every=r["every"], beside=r["beside"], line=r["line"], who=list(r["who"] or []), stops=[dict(at=s["at"], share=s["share"], wait=list(s["wait"]), who=list(s["who"] or []), aside=s["aside"]) for s in r["stops"]], give=[dict(at=y["at"], to=y["to"], span=list(y["span"]), way=y["way"]) for y in r["yield"]]).items() if v})
    from vehicles import PAINT
    kinds = {k: dict(size=[round(v, 3) for v in S[k]], share=c["share"], pull=c["pull"], pace=c["pace"], paint=[[*PAINT[n], w] for n, w in c["paint"]]) for k, c in KINDS.items()}
    return dict(model="models/traffic.glb", kinds=kinds, routes=out)


def split(M, at, R):
    """Takes the wheels at `at` (y, z) with radius R out of a two-wheeler. Returns what stays and one model per wheel, standing at the origin."""
    import vehicles as V
    rest, out = V.Model(), [V.Model() for _ in at]
    for mat, V_, T, N, uv in M.parts:
        home = np.full(len(T), -1)
        for i, ((y, z), q) in enumerate(zip(at, R)): d = (np.hypot(V_[:, 1] - y, V_[:, 2] - z) < q + 0.006) & (np.abs(V_[:, 0]) < 0.062); home[d[T].all(1)] = i
        for i, m in enumerate([*out, rest]):
            t = T[home == (i if i < len(at) else -1)]
            if len(t): k, inv = np.unique(t, return_inverse=True); m.parts.append([mat, V_[k] - (0, *at[i]) if i < len(at) else V_[k], inv.reshape(-1, 3), N[k], uv[k]])
    return rest, out


def lamps(M, L):
    """Where a vehicle shines: thin sheets just before its lamps. Head, tail, and the outer parts of both that blink, left and right."""
    import vehicles as V
    def sheet(test, most):
        P = [[p[0], p[1] + p[3] * 0.006, p[2], p[3], p[4]] for p in M.parts if test(p)]; m = V.Model(); m.parts = P
        return V.slim(m, most) if P else m
    front, back = (lambda p: p[1][:, 1].mean() < L * 0.3), (lambda p: p[1][:, 1].mean() > L * 0.7); head = sheet(lambda p: p[0] == "lens_clear" and front(p), 90); tail = sheet(lambda p: (p[0] == "lens_red" or p[0] == "red_plastic" and 0.5 < p[1][:, 2].mean() < 1.3 and np.ptp(p[1][:, 0]) < 0.35 and np.ptp(p[1][:, 1]) < 0.1) and back(p), 70); out = dict(head=head, tail=tail)
    for name, s in (("left", 1), ("right", -1)):
        m = V.Model(); m.parts = []
        for q in (head, tail):
            if not q.parts: continue
            P, N = np.vstack([p[1] for p in q.parts]), np.vstack([p[3] for p in q.parts]); far = (P[:, 0] * s).max(); k = P[:, 0] * s > max(far * 0.86, 0.02); c, n = np.median(P[k], 0), V.unit(N[k].mean(0)); a = V.unit(np.cross((0, 0, 1.0), n)); b = np.cross(n, a); t = np.arange(12) * 2 * math.pi / 12
            big = 0.045 if L > 2.5 else 0.022; m.flat("lens_amber", [c + n * 0.012 + a * big * np.cos(t)[:, None] + b * big * 0.6 * np.sin(t)[:, None]])      # a small round lamp at the outer end
        out[name] = m
    return out


def models():
    """public/models/traffic.glb: every kind as drive_<kind> with its body, a simple body for the distance (far_), its wheels standing at the origin and
    its lamps (glow_). Paint is white; every vehicle on the page brings its colour."""
    import copy
    import bpy
    import b_street as B, campus, close_ups as C, tableware, vehicles as V      # tableware: its colours belong to the picture that all vehicles share
    bpy.ops.wm.read_factory_settings(use_empty=True); B.web("cone"); S = shapes(); objs = []

    def put(parent, name, M, mid=0.0, kind="", clear=False):
        if not M.parts: return
        o = bpy.data.objects.new(f"{name}_{parent.name}", V.web_mesh(f"{name}_{parent.name}", M, kind, "any", (0, mid, 0), sum(map(ord, parent.name)), clear)); o.parent = parent; bpy.context.scene.collection.objects.link(o); objs.append(o)

    for k in KINDS:
        for i in range(len(B.RIDERS) if k == "motorcycle" else 1):
            e = bpy.data.objects.new(f"drive_{k}" + (f"_{i}" if i else ""), None); bpy.context.scene.collection.objects.link(e); objs.append(e); L, W, H, zf, zr, track, rad = S[k]
            if k in ("motorcycle", "tricycle"):
                was, V.LIGHT[0] = V.LIGHT[0], True
                try: M = B._rider_bike(i) if k == "motorcycle" else V.tricycle()
                finally: V.LIGHT[0] = was
                full = V.build("scooter", B.RIDERS[i][0])[0][1] if k == "motorcycle" else V.build("tricycle")[0][1]; mid = 0.0 if k == "motorcycle" else 1.20
                for p in M.parts: p[0] = "paint" if p[0].startswith("paint_") else p[0]
                if k == "motorcycle": M, wheels = split(M, ((0.300 - 0.95, 0.252), (1.575 - 0.95, 0.260)), (0.252, 0.260)); shift = 0.95
                else: wheels = []; shift = 1.20
                M = V.slim(M, 2100 if k == "motorcycle" else 3600); shine = lamps(full, 1.9 if k == "motorcycle" else 2.3)
                for q in shine.values():
                    for p in q.parts: p[1] = p[1] - (0, shift - mid, 0)
            else:
                Q = V.light(k); n = 4 * (6 if k == "truck" else 4); M, w = V.Model(), V.Model(); M.parts = [*Q.parts[:-n], *Q.parts[-n + 16 :]] if k == "truck" else Q.parts[:-n]; w.parts = Q.parts[-n : -n + 4] if k != "truck" else Q.parts[-n : -n + 4]; mid = L / 2
                c = np.array((track, mid - zf, rad)); w = copy.deepcopy(w); wheels = [w]
                for p in w.parts: p[1] = p[1] - c
                shine = lamps(V.build(k)[0][1], L)
            put(e, "body", M, mid, k); put(e, "far_body", V.slim(copy.deepcopy(M), 620), mid, k)
            for j, w in enumerate(wheels): put(e, f"wheel{j}", w, 0.0, k)
            if k in V.CARS: q = C.car(k); put(e, "close_body", q, mid, k, True); put(e, "close_wheel0", q.wheels[0][0], 0.0, k)
            elif k == "motorcycle":
                q = B._rider_bike(i)
                for p in q.parts: p[0] = "paint" if p[0].startswith("paint_") else p[0]
                q, two = split(q, ((0.300 - 0.95, 0.252), (1.575 - 0.95, 0.260)), (0.252, 0.260)); put(e, "close_body", C.two_wheeler(q, 5000), 0.0, k, True); [put(e, f"close_wheel{j}", C.two_wheeler(w, 1100), 0.0, k) for j, w in enumerate(two)]
            for n, m in shine.items(): put(e, f"glow_{n}", m, mid, k)
            print(k, i, M.tris(), "triangles, lamps", {n: m.tris() for n, m in shine.items()}, flush=True)
    campus.export(objs, "traffic", 2048)


def check(seconds):
    """Lets everybody drive and counts who touches whom."""
    from shapely.geometry import Polygon
    T = Traffic(3); touch = {}; stuck = 0; n = []; done = {}; t = 0.0
    box = lambda c: Polygon([(c.x + u * c.L / 2 * math.sin(c.yaw) + v * c.W / 2 * math.cos(c.yaw), c.z + u * c.L / 2 * math.cos(c.yaw) - v * c.W / 2 * math.sin(c.yaw)) for u, v in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
    while t < seconds:
        T.move(RATE); t += RATE; n.append(len(T.cars))
        for c in T.cars:
            done.setdefault(c.route["id"], [0, 0.0]); done[c.route["id"]][1] += c.v; done[c.route["id"]][0] += 1
            if c.idle > 40: stuck += 1; c.idle = -1e9; print("standing for 40 s:", c.kind, c.route["id"], round(c.x, 1), round(c.z, 1), "at", round(c.at, 1), "t", round(t, 1))
        for i, a in enumerate(T.cars):
            for b in T.cars[:i]:
                if abs(a.x - b.x) + abs(a.z - b.z) < 9 and (id(a), id(b)) not in touch and box(a).intersection(box(b)).area > 0.02: touch[id(a), id(b)] = 1; print("touch", a.kind, a.route["id"], round(a.at, 1), round(a.side, 1), round(a.v, 1), "|", b.kind, b.route["id"], round(b.at, 1), round(b.side, 1), round(b.v, 1), "at", round(a.x, 1), round(a.z, 1), "t", round(t, 1))
    print(len(touch), "touches,", stuck, "stuck,", round(np.mean(n), 1), "vehicles on average, at most", max(n), {k: round(v[1] / v[0] * 3.6, 1) for k, v in done.items()})


def write():
    p = os.path.join(ROOT, "public/data/campus.json"); d = json.load(open(p)); d["traffic"] = data(); q = p + ".new"; json.dump(d, open(q, "w"), separators=(",", ":")); os.replace(q, p); print("traffic:", len(json.dumps(d["traffic"], separators=(",", ":"))) // 1000, "KB,", len(d["traffic"]["routes"]), "routes")


if __name__ == "__main__":
    if "--drive" in sys.argv: check(float(sys.argv[sys.argv.index("--drive") + 1]))
    elif "--models" in sys.argv: models()
    else: write()

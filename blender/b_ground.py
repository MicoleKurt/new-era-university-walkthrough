"""Everything people walk and drive on: roads, car parks, walks, kerbs, lawns, walls and fences, traced in ground.json.

outlines() gives the same shapes to the plants, street and web work, level(x, z) the finished height including kerbs.
Neighbouring faces share their corner points, so the whole surface can be bent by a relief function without gaps.
"""
import json
import math
import os
import random
from functools import lru_cache

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union

import look
import site_plan as P
from site_plan import ground

LOW = P.LOW
KERB = 0.14
RIM = -0.97                    # top of the rotunda wall; it is level while the road round it falls half a metre to the north
HERE = os.path.dirname(os.path.abspath(__file__))
# poured concrete, kept out of the slab families of look.py because those draw their own joints: roads, old blotched slabs, smooth walks and kerbs
CONC = dict(tex="gravel_concrete_03", m=2.1, keep=0.1, var=0.8, rough=(0.75, 1.0), relief=3.0, streak=0, dirt=0.45)
OLD = dict(tex="concrete_floor_02", m=2.0, keep=0.1, var=0.7, rough=(0.7, 1.0), relief=2.5, streak=0, dirt=0.5)
FINE = dict(tex="concrete_floor_worn_001", m=3.0, keep=0.2, var=1.0, rough=(0.7, 0.98), relief=2.0, streak=0, dirt=0.45)
TAR = dict(tex="clean_asphalt", m=2.1, keep=0.3, var=0.9, relief=4.0)      # the cracks of other scans would repeat every few metres
DIRT = dict(m=3.4, keep=0.3, var=0.9)      # the scan is orange, the bare ground here is grey-brown
STONES = dict(tex="brick_pavement", m=2.0, keep=0.12, var=0.65)
for _n, _f, _c, _o in (
    ("g_road_a", "concrete", "#98938a", CONC), ("g_psb_a", "concrete", "#a09684", CONC), ("g_psb_b", "concrete", "#9c9280", CONC), ("g_psb_c", "concrete", "#a59b8a", CONC), ("g_road_b", "concrete", "#928d84", CONC), ("g_road_c", "concrete", "#9f9a90", CONC), ("g_road_d", "concrete", "#8b867d", CONC), ("g_drive_brown", "concrete", "#82786a", dict(OLD, dirt=0.7)),
    ("g_old_a", "concrete", "#75726a", OLD), ("g_old_b", "concrete", "#706d65", OLD), ("g_old_c", "concrete", "#7b776f", OLD), ("g_lot_a", "concrete", "#8f8b82", OLD), ("g_lot_b", "concrete", "#858178", OLD), ("g_lot_c", "concrete", "#97938a", CONC),
    ("g_walk", "concrete", "#a8a399", FINE), ("g_walk_old", "concrete", "#918c82", dict(OLD, dirt=0.4)), ("g_path", "concrete", "#8c8172", OLD), ("g_apron", "concrete", "#9b978f", FINE), ("g_gutter", "concrete", "#b4ad9d", FINE), ("g_kerb", "concrete", "#c6bfb0", dict(FINE, dirt=0.6)),
    ("g_kerb_white", "paint", "#e2ded5", dict(wear=0.18)), ("g_kerb_yellow", "paint", "#dca226", dict(wear=0.35)), ("g_kerb_black", "paint", "#23221f", dict(wear=0.25)),
    ("g_asphalt", "asphalt", "#6b6c69", dict(TAR, dirt=0.3)), ("g_asphalt_dark", "asphalt", "#62635f", dict(TAR, dirt=0.4)), ("g_lane_dark", "asphalt", "#55575a", dict(TAR, dirt=0.35)), ("g_scuff", "asphalt", "#66686a", dict(TAR, dirt=0.3)), ("g_gutter_old", "concrete", "#77756e", OLD), ("g_asphalt_old", "asphalt", "#73726d", dict(TAR, dirt=0.5)), ("g_gravel", "soil", "#6a6d69", dict(tex="asphalt_04", m=4.0, keep=0.2, var=0.8, rough=(0.8, 1.0), relief=6.0)),
    # zigzag stones of 11 x 22 cm, nearly even in tone (roam_1.jpg, neu_header.jpg)
    ("g_paver", "pavers", "#7a7169", dict(STONES)), ("g_paver_dark", "pavers", "#6b645e", dict(STONES)), ("g_paver_brown", "pavers", "#8b8072", dict(STONES)), ("g_paver_walk", "pavers", "#786c65", dict(STONES)), ("g_paver_pale", "pavers", "#a59c8b", dict(STONES)), ("g_brick", "brickpave", "#a07866", dict(keep=0.3, var=0.8)),
    ("g_grime", "concrete", "#6a6456", OLD), ("g_moss", "soil", "#6a6a4a", dict(m=1.4)), ("g_oil", "concrete", "#625d54", OLD), ("g_oil_b", "concrete", "#7a756c", OLD), ("g_joint", "plain", "#5b564c", {}), ("g_tar", "asphalt", "#5a5750", dict(TAR, dirt=0.2)), ("g_crack", "plain", "#24211d", {}),
    ("g_white", "paint", "#d9d6cc", dict(wear=0.6)), ("g_white_old", "paint", "#c4c1b7", dict(wear=0.9)), ("g_yellow", "paint", "#dfa32a", dict(wear=0.5)), ("g_yellow_old", "paint", "#c9a257", dict(wear=0.9)),
    ("g_grass", "lawn", "#6d7a3c", {}), ("g_field", "lawn", "#6c7d3a", dict(m=2.6, keep=0.25, var=0.7)), ("g_field_dry", "lawn", "#8f8454", dict(m=2.6)), ("g_grass_worn", "lawn", "#83824a", {}), ("g_wild", "wildgrass", "#6f7a45", {}), ("g_soil", "soil", "#7d6a50", {}), ("g_soil_dark", "soil", "#5d4c3a", {}), ("g_verge", "wildgrass", "#827a60", {}), ("g_dust", "soil", "#8f7f66", {}),
    ("g_wall_cream", "stucco", "#dfcdb6", dict(dirt=0.6, streak=0.6, base=LOW)), ("g_cap_cream", "stucco", "#e6d8c4", dict(dirt=0.5, streak=0.5)), ("g_red", "stucco", "#79342a", dict(dirt=0.35, streak=0.35, base=LOW)), ("g_step", "castcrete", "#8f7b70", dict(dirt=0.7, streak=0.4, base=LOW)), ("g_nose", "castcrete", "#b3a294", dict(dirt=0.5)),
    ("g_tile_cream", "castcrete", "#cfc4ae", dict(dirt=0.7, streak=0.6, base=LOW)), ("g_block", "concrete", "#8f8b82", dict(dirt=0.9, streak=0.9, base=LOW)), ("g_steel", "steel", "#a3a5a4", {}), ("g_white_steel", "metal", "#e4e3de", {}), ("g_wire", "metal", "#7d8181", dict(dirt=0)), ("g_iron", "metal", "#26272a", {}),
    ("g_lamp", "light", "#ffd9a0", dict(power=3.0)), ("g_door", "wood", "#4a3327", {}), ("g_brown", "stucco", "#c9a184", dict(dirt=0.6, streak=0.6, base=LOW)), ("g_block_cap", "concrete", "#9c978c", dict(dirt=0.8)), ("g_pink", "stucco", "#c9a294", dict(dirt=0.6, streak=0.6, base=LOW)), ("g_pinkbar", "metal", "#c9aa9e", {}),
    ("g_util", "smooth", "#e2e2de", dict(dirt=0.45, streak=0.65, base=LOW)), ("g_pipe_white", "metal", "#dcddda", dict(dirt=0.35)), ("g_cap_white", "smooth", "#dedfda", dict(dirt=0.5, streak=0.3)), ("g_louvre", "shutter", "#8f959b", dict(dirt=0.4)), ("g_louvre_bar", "metal", "#83898f", dict(dirt=0.3)), ("g_rust", "metal", "#8a4f30", dict(dirt=0.6, rust=0.5)), ("g_wall_sand", "stucco", "#b9a78f", dict(dirt=0.7, streak=0.7, base=LOW)),
    ("g_sheet_white", "seam", "#dcdfdd", dict(pitch=0.25, dirt=0.6)), ("g_sheet_grey", "seam", "#8d959b", dict(pitch=0.25, dirt=0.7)), ("g_sheet_sand", "seam", "#b5ada0", dict(pitch=0.25, dirt=0.8)), ("g_sheet_brown", "seam", "#7f786f", dict(pitch=0.25, dirt=0.8)), ("g_sheet_blue", "seam", "#4c62a0", dict(pitch=0.25, dirt=0.5)), ("g_sheet_green", "seam", "#5f8f80", dict(pitch=0.25, dirt=0.7)), ("g_sheet_mauve", "seam", "#8a8590", dict(pitch=0.25, dirt=0.6)),
    # tones of single places, measured in the aerial view against the drive: median, tan walk of the avenue, embankment road, staff car park, yards, bare lot
    ("g_walk_b", "concrete", "#a29d93", FINE), ("g_walk_c", "concrete", "#aca79d", FINE), ("g_pave_b", "concrete", "#8b867c", dict(OLD, dirt=0.4)), ("g_grey_a", "concrete", "#8d887f", CONC), ("g_grey_b", "concrete", "#87827a", CONC), ("g_grey_c", "concrete", "#928d84", CONC),
    ("g_tan_a", "concrete", "#968f80", FINE), ("g_tan_b", "concrete", "#90897a", FINE), ("g_tan_c", "concrete", "#9c9585", FINE), ("g_median", "concrete", "#74705f", dict(OLD, dirt=0.6)), ("g_up_a", "concrete", "#626158", OLD), ("g_up_b", "concrete", "#5d5c54", OLD), ("g_up_c", "concrete", "#67665d", OLD),
    ("g_staff_a", "concrete", "#7c786e", CONC), ("g_staff_b", "concrete", "#767269", CONC), ("g_staff_c", "concrete", "#827e74", CONC), ("g_yard_a", "concrete", "#7e7a6e", CONC), ("g_yard_b", "concrete", "#78756a", CONC),
    ("g_dirt", "soil", "#7b7361", DIRT), ("g_dirt_grey", "soil", "#827c6d", DIRT), ("g_dirt_dark", "soil", "#6b6455", DIRT), ("g_dirt_track", "soil", "#7f7460", DIRT), ("g_utc_a", "concrete", "#7d776c", dict(CONC, dirt=0.8)), ("g_utc_b", "concrete", "#797368", dict(CONC, dirt=0.8)), ("g_plank", "wood", "#8a7458", {}), ("g_tarp", "fabric", "#3f5f94", {}), ("g_tarp_white", "seam", "#dfe0dc", dict(pitch=0.25, dirt=0.8)),
    ("g_line", "concrete", "#aaa79d", dict(CONC, var=1.0)), ("g_line_worn", "concrete", "#928f85", dict(CONC, var=1.0)),
    ("g_base", "wildgrass", "#77785a", {}),
): look.define(_n, _f, _c, **_o)

# traced surface -> tones, picked slab by slab
TONES = dict(road_psb=("g_psb_a", "g_psb_b", "g_psb_a", "g_psb_c"), lane_dark=("g_lane_dark",), drive_brown=("g_drive_brown",), paver_pale=("g_paver_pale",), walk_smooth=("g_walk",), road=("g_road_a", "g_road_a", "g_road_b", "g_road_c", "g_road_a", "g_road_d"), road_even=("g_road_a",), paver_walk=("g_paver_walk",), road_old=("g_old_a", "g_old_b", "g_old_a", "g_old_c"), road_grey=("g_grey_a", "g_grey_b", "g_grey_a", "g_grey_c"), lot=("g_lot_a", "g_lot_b", "g_lot_a", "g_lot_c"), paving=("g_walk_old", "g_pave_b", "g_walk_old"),
             apron=("g_apron",), walk=("g_walk", "g_walk_b", "g_walk", "g_walk_c"), walk_tan=("g_tan_a", "g_tan_b", "g_tan_a", "g_tan_c"), road_upper=("g_up_a", "g_up_b", "g_up_a", "g_up_c"), road_staff=("g_staff_a", "g_staff_b", "g_staff_a", "g_staff_c"), road_yard=("g_yard_a", "g_yard_b", "g_yard_a"), road_utc=("g_utc_a", "g_utc_b", "g_utc_a"), dirt=("g_dirt",), path=("g_path",), concrete_old=("g_walk_old",), median=("g_median",), asphalt=("g_asphalt_dark",), asphalt_new=("g_asphalt",), asphalt_gravel=("g_gravel",), paver=("g_paver",), brickpave=("g_brick",),
             grass=("g_grass",), field=("g_field",), wild=("g_wild",), soil=("g_soil",), verge=("g_verge",))
SOFT = {"grass", "field", "wild", "soil", "verge", "dirt"}


# ------------------------------------------------------------------ outlines
def _curve(p):
    """Straight between corners, a Catmull-Rom curve between points marked with a third value."""
    n, out = len(p), []
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]; out.append((a[0], a[1]))
        if len(a) > 2 and len(b) > 2:
            o = p[i - 1]; e = p[(i + 2) % n]; A, B, O, E = (np.array(q[:2], float) for q in (a, b, o, e)); d = np.linalg.norm(B - A)
            # corners next to a curve pull with the length of the curve piece only
            O = A + (O - A) * min(1, d / max(1e-6, np.linalg.norm(O - A))); E = B + (E - B) * min(1, d / max(1e-6, np.linalg.norm(E - B)))
            k = max(2, int(d / 0.9))
            for j in range(1, k):
                t = j / k; q = 0.5 * (2 * A + (B - O) * t + (2 * O - 5 * A + 4 * B - E) * t * t + (3 * A - O - 3 * B + E) * t ** 3); out.append((float(q[0]), float(q[1])))
    return out


def _parts(g):
    return [q for q in getattr(g, "geoms", [g]) if isinstance(q, Polygon) and q.area > 0.004]


def _poly(g):
    """Only the area parts of a shape."""
    v = _parts(g); return unary_union(v) if v else Polygon()


@lru_cache(None)
def data():
    return json.load(open(os.path.join(HERE, "ground.json")))


@lru_cache(None)
def areas():
    """Every traced area with what lies on top of it cut away: list of dicts with n(ame), c(lass), m (surface), h(eight) and g(eometry)."""
    out, taken = [], Polygon()
    for a in data()["areas"]:
        p = a["p"]
        if "r" in a: g = Point(p[0]).buffer(a["r"], 24)
        elif "w" in a: g = LineString(_curve(p + [p[-1]])[:-1]).buffer(a["w"] / 2, 8, cap_style=2)
        else: g = Polygon(_curve(p)).buffer(0)
        g = _poly(shapely.set_precision(g.difference(taken), 0.001)); taken = unary_union([taken, g]); out.append({**a, "g": g})
    gaps = _poly(shapely.set_precision(taken.buffer(0.45, join_style=2).buffer(-0.45, join_style=2).difference(taken), 0.001))
    # slivers and small left-over corners join the neighbour they touch most; what is larger stays bare ground
    floor = next(a for a in out if a["n"] == "campus floor"); rest = [q for q in _parts(floor["g"]) if q.area >= 40]; loose = [q for q in _parts(floor["g"]) if q.area < 40] + _parts(gaps); floor["g"] = _poly(unary_union(rest)); more = {}
    tree = STRtree([a["g"] for a in out])
    for q in loose:
        b = q.buffer(0.06); i = max(tree.query(b), key=lambda k: 0.0 if out[k]["g"].is_empty else out[k]["g"].intersection(b).area); more.setdefault(int(i), []).append(q)
    for i, v in more.items(): out[i]["g"] = _poly(shapely.set_precision(unary_union([out[i]["g"], *v]), 0.001))
    return out


KIND = dict(road="roads", lot="lots", walk="walks", lawn="lawns", wild="wild", soil="soil", field="field", yard="yards", bed="beds")
CLOSED = ("ministry", "mid road bank", "rear bank", "garden", "psb palms", "avenue south walk", "south entrance", "west garden", "dorm road", "dorm strip")   # not open to visitors


@lru_cache(None)
def outlines():
    """Shapely shapes in (x, z), none overlapping: roads, lots, yards, walks, lawns, wild, soil, field, beds; `extent` is their union
    and `walkable` where visitors may go: one polygon with holes for closed ground (building footprints inside it are not cut out)."""
    A = areas(); out = {v: unary_union([a["g"] for a in A if a["c"] == k]) for k, v in KIND.items()}
    out["extent"] = unary_union([a["g"] for a in A]).buffer(0.4, join_style=2).buffer(-0.4, join_style=2)
    ok = [a["g"] for a in A if not a["n"].startswith(CLOSED)] + [Polygon(q) for q in data()["open"]]
    w = unary_union(ok).buffer(1.6, join_style=2).buffer(-1.6, join_style=2); w = max(getattr(w, "geoms", [w]), key=lambda g: g.area)
    w = Polygon(w.exterior).intersection(unary_union([box(-345, -300, 165, 300), Polygon([(145, -82), (158.7, -79.3), (158.8, -71.6), (163.4, -45), (166.3, -27), (169.0, 0), (170.75, 13), (170.75, 28.5), (156.35, 28.5), (150, 28.4)])])).difference(unary_union([Polygon(q) for q in data()["shut"]]))
    w = max(getattr(w, "geoms", [w]), key=lambda g: g.area).simplify(0.15).intersection(unary_union([a["g"] for a in A]).buffer(-0.06, join_style=2))      # never beyond the ground that is built
    w = max(getattr(w, "geoms", [w]), key=lambda g: g.area); out["walkable"] = Polygon(w.exterior, [r for r in w.interiors if Polygon(r).area > 30])      # the wood and the houses in the middle stay a hole
    return out


@lru_cache(None)
def _raised():
    return [(h, unary_union([a["g"] for a in areas() if a["h"] == h])) for h in sorted({a["h"] for a in areas()} - {0.0})]


def level(x, z):
    """Finished height at a point: kerbed walks, lawns and beds lie 14 cm above the road beside them, the soil of the rotunda just
    below its rim. Also takes arrays."""
    if np.ndim(x):
        x, z = np.asarray(x, float), np.asarray(z, float); y = np.array([ground(a, b) for a, b in zip(x.ravel(), z.ravel())]).reshape(x.shape) + sum(h * shapely.contains_xy(g, x, z) for h, g in _raised())
        return np.where(np.hypot(x - P.ROTUNDA[0], z - P.ROTUNDA[1]) < P.ROTUNDA[2] - 0.4, RIM - 0.08, y)
    if math.hypot(x - P.ROTUNDA[0], z - P.ROTUNDA[1]) < P.ROTUNDA[2] - 0.4: return RIM - 0.08
    return ground(x, z) + sum(h for h, g in _raised() if shapely.contains_xy(g, x, z))


# ------------------------------------------------------------------ surface, cut into pieces that share their corner points
HIDDEN = ("ministry yard", "ministry shed row", "campus floor", "unlad yard")     # seen from far away only: no joints
UPPER = ("upper road", "plaza apron", "walk south edge", "walk north edge")
STAIR, BOXW, PLANT = (2.42, 6.05), 2.42, (6.05, 8.2)      # lower stairs: flights, half width of the box between them, planters (x, both sides)
SZ = (21.66, 24.36)                                        # top and foot of the flights
PED = ((-12.4, 23.25), (11.7, 23.5))                       # stepped pedestals beside the lower stairs, 0.56 m above the bed


def climb(x):
    """How far the road in front of the Main Building has risen at x: 0 to 1."""
    return min(P._ease((x + 29.4) / 19.4), P._ease((133 - x) / 39))


def _height(name):
    """Road level of one area as a smooth function, so that both sides of a wall keep their own level."""
    if name.startswith(UPPER): return lambda x, z: LOW * (1 - climb(x))
    if name.startswith("front bank"): return lambda x, z: LOW + max(0.0, -LOW * climb(x) - 0.25) * min(1.0, max(0.0, z - 9.4) / 2.0)
    return P.lower


def lifts(x, z):
    """What terrain.shape() will add to the ground at these points."""
    try: import terrain
    except ImportError: return np.zeros(np.shape(x))
    return np.asarray(terrain.ground(np.ravel(x), np.ravel(z)), float).reshape(np.shape(x))


_vlower = np.vectorize(P.lower, otypes=[float]); _vclimb = np.vectorize(climb, otypes=[float])
FLAT = 0.010                   # terrain.shape() cuts faces that bend by more than 12 mm; these cells stay below that


@lru_cache(None)
def cells(upper=False, x0=-448, z0=-256, x1=224, z1=224, big=32, small=2, far=False):
    """Squares over which the finished ground is flat within a centimetre, or as small as terrain.shape() leaves alone. All surfaces
    are cut along them. With `far`, 3 cm are enough beyond 150 m from the campus."""
    n = 9; u = np.linspace(0, 1, n); U, V = (q.ravel() for q in np.meshgrid(u, u)); A = np.c_[U, V, np.ones(n * n)]; Q = np.eye(n * n) - A @ np.linalg.pinv(A); done = []; c = np.array([(x, z) for x in range(x0, x1, big) for z in range(z0, z1, big)], float); s = float(big)
    if far: E = outlines()["extent"]; shapely.prepare(E)
    while len(c):
        X, Z = c[:, :1] + U * s, c[:, 1:] + V * s; h = lifts(X, Z); y = h + (LOW * (1 - _vclimb(X)) if upper else _vlower(X, Z)); limit = np.full(len(c), FLAT if s > 4 else 2.5 * FLAT)      # 4 m squares are never cut again
        if far: limit[shapely.distance(E, shapely.points(c + s / 2)) > 150 + s] = 0.03
        bad = np.maximum(np.abs(y @ Q.T), np.abs(h @ Q.T)).max(1) > limit
        if s <= small: bad[:] = False
        done += [(x, z, s) for x, z in c[~bad]]; c = c[bad]; s /= 2; c = np.concatenate([c + (dx * s, dz * s) for dx in (0, 1) for dz in (0, 1)]) if len(c) else c
    return np.array(done)


def _cut(shapes, c):
    """Cuts shapes along squares: list of (index of the shape, index of the square, piece)."""
    B = shapely.box(c[:, 0], c[:, 1], c[:, 0] + c[:, 2], c[:, 1] + c[:, 2]); g = np.array(shapes, object); shapely.prepare(g); a, b = STRtree(B).query(g, predicate="intersects"); q = B[b].copy(); k = ~shapely.covers(g[a], B[b]); q[k] = shapely.intersection(g[a[k]], B[b[k]], grid_size=0.001)
    return [(int(i), int(j), r) for i, j, q_ in zip(a, b, q) for r in _parts(q_)]


def _bend(shapes, upper=False):
    """Cuts shapes along the squares that stay flat: list of (index of the shape, piece)."""
    return [(i, r) for i, _, r in _cut(shapes, cells(upper))]


def _ragged(p, seed, amp=0.55, step=0.7, jitter=0.12):
    """Natural outline for a patch that was traced with a few points."""
    rnd = random.Random(seed); l = LineString(list(p.exterior.coords)); n = max(12, int(l.length / step)); f = [(rnd.uniform(0, 6.28), rnd.uniform(0.6, 1.0)) for _ in range(5)]; out = []
    for i in range(n):
        q, r = l.interpolate(i / n, True), l.interpolate(min(1, i / n + 0.004), True); t = 2 * math.pi * i / n; w = sum(b * math.sin(k * t + a) / (j + 1.4) for j, ((a, b), k) in enumerate(zip(f, (5, 11, 17, 29, 43)))) * amp + rnd.uniform(-jitter, jitter)
        d = math.hypot(r.x - q.x, r.y - q.y) or 1; out.append((q.x - (r.y - q.y) / d * w, q.y + (r.x - q.x) / d * w))
    return Polygon(out).buffer(0)


@lru_cache(None)
def patches():
    """Repairs, stains and bare spots: list of (shape, surface, sealed). Sealed ones are broken out and filled by hand: ragged edge, tar round it."""
    out = []
    for i, q in enumerate(data()["patches"]):
        g, m = Polygon(_curve(q["p"])).buffer(0), q["m"]; sealed = m in ("g_asphalt_old", "g_old_c", "g_road_d") and g.area < 60 and g.area < 0.98 * g.envelope.area
        if m in ("g_field_dry", "g_grass_worn", "g_dust", "g_verge", "g_wild", "g_soil") or m.startswith("g_dirt"): g = _ragged(g, i, 0.16 if q.get("on") == "drive median" else 0.35 if m == "g_verge" else 0.55)
        elif sealed: g = _ragged(g, i, 0.05, 0.3, 0.04)
        out.append((g, m, sealed, q.get("on")))
    return out


def turned_box(cx, cz, length, width, heading):
    """Rectangle whose long side points `heading` degrees east of north."""
    a = math.radians(heading); u, v = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a))
    return Polygon([(cx + u[0] * s * length / 2 + v[0] * t * width / 2, cz + u[1] * s * length / 2 + v[1] * t * width / 2) for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))])


@lru_cache(None)
def buildings():
    """Footprints of closed buildings, drawn in by a metre so that a small correction of a wall never opens a hole."""
    B = P.BUILDINGS; r = lambda q: box(*q[:4]); m = unary_union([r(q["walls"]) for q in B["main"]["parts"].values()]).buffer(6, join_style=2).buffer(-6, join_style=2); g = [Polygon(m.exterior)]
    for n in ("integrated_a", "integrated_b"): g += [r(B[n]["walls"])] + [r(w) for w in B[n]["wings"]]
    for n in ("covered_court", "management", "management_annex", "management_flat", "library", "recreation", "integrated_stage"): g.append(r(B[n]["walls"]))
    g += [r(B["ministry"][k]) for k in ("north", "south", "centre")] + [r(B["hall_lokal"]["roof"]).buffer(-1.5, join_style=2)]
    for n in ("professional", "lokal"): b = B[n]; g.append(turned_box(*b["centre"], b["length"], b["width"], b.get("heading", b.get("turn", 0))))
    return unary_union(g).buffer(-1.0, join_style=2).difference(box(-76.0, -6.8, -67.2, 3.0))      # open yard at the gym door, between annex and tower


@lru_cache(None)
def cuts():
    """Walls, steps and beds that bring their own faces."""
    g = [box(-28.0, 11.4, -6.45, 11.7), box(6.45, 11.4, 133.6, 11.7), box(-6.45, 2.4, 6.45, 11.8), box(-29.4, 21.1, 152.2, 21.4), box(-PLANT[1], 21.1, PLANT[1], SZ[1]), Point(P.ROTUNDA[:2]).buffer(7.6, 24)]
    g += [Point(p).buffer(1.2, 2) for p in PED]
    return unary_union(g + [buildings()])


def _grid(g, deg, du, dv, ox=0.0, oz=0.0):
    """Joint lines of a slab field: u runs `deg` degrees clockwise from east."""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); x0, z0, x1, z1 = g.bounds; q = [((x - ox) * c + (z - oz) * s, -(x - ox) * s + (z - oz) * c) for x in (x0, x1) for z in (z0, z1)]
    (ua, ub), (va, vb) = ((min(t) - 0.5, max(t) + 0.5) for t in zip(*q)); W = lambda u, v: (ox + u * c - v * s, oz + u * s + v * c); L = []
    if du: L += [LineString([W(i * du, va), W(i * du, vb)]) for i in range(math.ceil(ua / du), math.floor(ub / du) + 1)]
    if dv: L += [LineString([W(ua, i * dv), W(ub, i * dv)]) for i in range(math.ceil(va / dv), math.floor(vb / dv) + 1)]
    return L


def _along(line, step=4.6, half=4.0):
    """Joints of a bending road: its centre line and cuts square to it."""
    l = LineString(line).simplify(0.01); l = LineString(_curve([(*q, 1) for q in l.coords] + [(*l.coords[-1], 1)])[:-1]) if len(line) > 2 else l; out = [l]
    for i in range(1, int(l.length / step)):
        a, b = l.interpolate(i * step - 0.2), l.interpolate(i * step + 0.2); d = np.array([b.x - a.x, b.y - a.y]) / 0.4; m = l.interpolate(i * step); out.append(LineString([(m.x - d[1] * half, m.y + d[0] * half), (m.x + d[1] * half, m.y - d[0] * half)]))
    return out


def _joints(name, g, m):
    """Where the concrete of one area is jointed. None: poured asphalt, pavers or earth without joints."""
    if m in SOFT or m in ("lane_dark", "paver", "paver_walk", "asphalt", "asphalt_new", "asphalt_gravel"): return None
    C = data()["centres"]; k = next((k for k in C if name.startswith(k)), None)
    if k: return _along(C[k]["p"], C[k].get("step", 4.6), C[k]["w"] / 2 + 0.9)
    if name == "forecourt":      # few joints show round the rotunda, regular ones along the drive
        x, z, _ = P.ROTUNDA; v = [LineString([(q, 56.5), (q, 168.4)]) for q in (-5.1, 3.7)]; rays = [LineString([(x + 7 * math.cos(t), z + 7 * math.sin(t)), (x + 34 * math.cos(t), z + 34 * math.sin(t))]) for t in np.radians((-158, -122, -88, -52, -8, 34, 152))]
        return v + rays + [LineString([(-30, 56.5), (30, 56.5)])] + [LineString([(-9, q), (8, q)]) for q in np.arange(61, 168, 4.6)]
    G = data()["slabs"]; k = next((k for k in G if name.startswith(k)), None)
    return _grid(g, *G[k]) if k else None


def _slabs(name, g, lines):
    """(tone index source, shape) for every slab."""
    m = unary_union([g.boundary] + lines); pg = shapely.prepared.prep(g); return [c for c in polygonize(m) if c.area > 0.01 and pg.contains(c.representative_point())]


@lru_cache(None)
def pieces():
    """The finished surface: list of (surface, polygon, height function, height above the road, area name), plus the joint lines."""
    rnd = random.Random(4); C = cuts(); A = [{**a, "g": _poly(a["g"].difference(C))} for a in areas()]; hard = unary_union([a["g"] for a in A if a["h"] == 0 and a["m"] not in SOFT and a["n"] != "campus floor"])
    near = hard.buffer(0.15, join_style=2, mitre_limit=2.0); up = unary_union([a["g"] for a in A if a["h"] > 0]); rim = up.buffer(0.34, join_style=2, mitre_limit=2.0)
    zones = [(Polygon(q["p"]), q["m"]) for q in data()["kerb_paint"]]; fixes = patches(); out, joints = [], []
    for a in A:
        g, h, n, f = a["g"], a["h"], a["n"], _height(a["n"])
        if g.is_empty: continue
        add = lambda m, s: out.extend((m, q, f, h, n) for q in _parts(s))
        if h > 0:
            k = _poly(g.intersection(near)); g = _poly(g.difference(k)); base = {"white": "g_kerb_white", "yellow": "g_kerb_yellow"}.get(a.get("kerb"), "g_kerb")
            for z, m in zones: q = _poly(k.intersection(z)); add(m, q); k = _poly(k.difference(q))
            add(base, k)
        elif a["c"] == "road" and n not in ("gate forecourt", "exit road asphalt", "exit road south") and not n.startswith("dropped"):
            k = _poly(g.intersection(rim)); g = _poly(g.difference(k)); add("g_gutter", k)
        for z, m, _, on in fixes:
            if (h == 0 or a["m"] == "field" or n == on) and g.intersects(z): q = _poly(g.intersection(z)); add(m, q); g = _poly(g.difference(q))
        J = _joints(n, a["g"], a["m"]); T = TONES.get(a["m"], (a["m"],))
        if J and not g.is_empty:
            by = {}
            for c in _slabs(n, g, J): by.setdefault(T[rnd.randrange(len(T))], []).append(c)
            for m, v in by.items(): add(m, unary_union(v))
            if not n.startswith(HIDDEN): joints.append((n, shapely.MultiLineString([q for l in J for q in _lines(l.intersection(g.buffer(-0.02)))])))
        elif len(T) > 1 and not g.is_empty:
            x0, z0, x1, z1 = g.bounds; by = {}
            for c in _slabs(n, g, _grid(g, 0, 40 if n == "central avenue" else 7.5, 0 if n == "central avenue" else 7.5, x0, z0)): by.setdefault(T[rnd.randrange(len(T))], []).append(c)
            for m, v in by.items(): add(m, unary_union(v))
        else: add(T[0], g)
    done = []
    for up in (False, True):
        P_ = [q for q in out if q[4].startswith(UPPER) == up]; done += [(P_[i][0], r, *P_[i][2:]) for i, g in _bend([q[1] for q in P_], up) for r in _sound(g)]
    return _share(done), joints


def _tri(g):
    """Triangles that use every corner of the outline, or None where a hole touches the rim and the library gives up."""
    try: return [t for t in shapely.constrained_delaunay_triangles(g).geoms if t.area > 1e-5]
    except shapely.errors.GEOSException: return None


def _sound(g, depth=0):
    """Cuts shapes with awkward holes in two until they can be triangulated."""
    out = []
    for q in _parts(g):
        if not q.interiors: out.append(q); continue
        if depth > 8 or (_tri(q) is not None and (len(q.interiors) < 1 or depth or not any(q.exterior.distance(i) < 0.004 for i in q.interiors))): out.append(q); continue
        x0, z0, x1, z1 = q.bounds; xs = sorted({c[0] for i in q.interiors for c in i.coords} or {(x0 + x1) / 2}); zs = sorted({c[1] for i in q.interiors for c in i.coords} or {(z0 + z1) / 2})
        a, b = (box(x0 - 1, z0 - 1, xs[len(xs) // 2], z1 + 1), box(xs[len(xs) // 2], z0 - 1, x1 + 1, z1 + 1)) if x1 - x0 > z1 - z0 else (box(x0 - 1, z0 - 1, x1 + 1, zs[len(zs) // 2]), box(x0 - 1, zs[len(zs) // 2], x1 + 1, z1 + 1))
        out += _sound(shapely.set_precision(q.intersection(a), 0.001), depth + 1) + _sound(shapely.set_precision(q.intersection(b), 0.001), depth + 1)
    return out


def _lines(g):
    return [q for q in getattr(g, "geoms", [g]) if isinstance(q, LineString) and q.length > 0.25]


def _share(L):
    """Gives neighbours the same corner points along their common edges."""
    L = [(m, q, *r) for m, g, *r in L for q in _parts(g)]; pts = np.unique(np.concatenate([shapely.get_coordinates(q) for _, q, *_ in L]), axis=0); V = shapely.points(pts); tree = STRtree(V); out = []
    rings, own = [], []
    for i, (_, q, *_) in enumerate(L):
        for r in [q.exterior] + list(q.interiors): rings.append(np.asarray(r.coords)[:, :2]); own.append(i)
    seg = np.concatenate([np.stack([r[:-1], r[1:]], 1) for r in rings]); start = np.cumsum([0] + [len(r) - 1 for r in rings]); hit = tree.query(shapely.linestrings(seg), predicate="dwithin", distance=0.006); extra = {}
    for s, p in zip(*hit):
        a, b = seg[s]; d = b - a; l2 = float(d @ d); t = float((pts[p] - a) @ d) / l2 if l2 else 0.0
        if 0.004 < t * math.sqrt(l2) < math.sqrt(l2) - 0.004: extra.setdefault(int(s), []).append((t, p))
    new = {}
    for k, r in enumerate(rings):
        c = []
        for j in range(len(r) - 1): c.append(tuple(r[j])); c += [tuple(pts[p]) for _, p in sorted(extra.get(start[k] + j, ()))]
        new.setdefault(own[k], []).append(c)
    for i, (m, q, *r) in enumerate(L):
        g = Polygon(new[i][0], new[i][1:]); out.append((m, g if g.is_valid else q, *r))
    return out


def lay(K, mat, g, f):
    """Triangles over a flat shape at height f(x, z); every corner point of the outline is used."""
    for q in _parts(g):
        T = _tri(q)
        if T is None: K.flat(mat, q, f); continue
        for t in T: K.poly(mat, [(x, f(x, z), z) for x, z, *_ in list(t.exterior.coords)[:3]], (0, 1, 0))


class Sheet:
    """The finished triangles, so that markings, joints and dirt can be laid on them without sinking in when the ground is bent."""

    def __init__(self): self.t, self.y = [], []

    def add(self, p): self.t.append([(x, z) for x, _, z in p]); self.y.append([y for _, y, _ in p])

    def close(self):
        self.t, self.y = np.array(self.t, float), np.array(self.y, float); self.h = self.y + lifts(self.t[:, :, 0], self.t[:, :, 1]); self.g = shapely.polygons(self.t); self.tree = STRtree(self.g)
        M = np.concatenate([self.t, np.ones((len(self.t), 3, 1))], 2); self.plane = np.linalg.solve(M, self.h[:, :, None])[:, :, 0]; return self

    def drape(self, K, items, lift):
        """items: (surface, convex polygon as points (x, z)). Heights are given so that they fit after the relief is added."""
        if not items: return
        g = shapely.polygons([shapely.linearrings(q) for _, q in items]); a, b = self.tree.query(g, predicate="intersects"); r = shapely.intersection(g[a], self.g[b]); P3 = []
        for i, k, q in zip(a, b, r):
            for v in getattr(q, "geoms", [q]):
                if isinstance(v, Polygon) and v.area > 2e-6: P3.append((items[i][0], np.asarray(v.exterior.coords)[:-1, :2], k))
        if not P3: return
        c = np.concatenate([v for _, v, _ in P3]); h = lifts(c[:, 0], c[:, 1]); n = 0
        for m, v, k in P3: y = v @ self.plane[k][:2] + self.plane[k][2] + lift - h[n : n + len(v)]; n += len(v); K.poly(m, [(x, e, z) for (x, z), e in zip(v, y)], (0, 1, 0))


def band(a, b, w):
    """Corners of a flat strip from a to b."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; l = np.linalg.norm(d); n = np.array([-d[1], d[0]]) / max(l, 1e-9) * w / 2; return [a + n, b + n, b - n, a - n]


# ------------------------------------------------------------------ building it
def surface(K, seed=8):
    """Roads, walks and lawns with their kerb faces, slab joints and cracks. Returns the triangles and the foot of every kerb."""
    L, joints = pieces(); K.group = "ground"; S = Sheet()
    for m, g, f, h, n in L:
        for t in _tri(g) or [q for q in shapely.delaunay_triangles(g).geoms if g.contains(q.representative_point())]: p = [(x, f(x, z) + h, z) for x, z, *_ in list(t.exterior.coords)[:3]]; K.poly(m, p, (0, 1, 0)); S.add(p)
    S.close(); low = unary_union([a["g"] for a in areas() if a["h"] == 0]); tall = dict(_raised()); gone = cuts().buffer(0.05); E = []; shapely.prepare([low, gone, *tall.values()])
    for m, g, f, h, n in L:
        if h == 0: continue
        for j, r in enumerate([g.exterior, *g.interiors]):
            c = np.asarray(r.coords)[:, :2]; a, b = c[:-1], c[1:]; d = b - a; l = np.hypot(*d.T); k = l > 1e-4; a, b, d, l = a[k], b[k], d[k], l[k]
            s = 1 if r.is_ccw == (j == 0) else -1; nn = np.stack([d[:, 1], -d[:, 0]], 1) / l[:, None] * s; q = (a + b) / 2 + nn * 0.03      # outward side of every edge
            y = np.full(len(q), -0.06); y[shapely.contains_xy(gone, q[:, 0], q[:, 1])] = 9
            for t, u in tall.items(): y[shapely.contains_xy(u, q[:, 0], q[:, 1])] = t
            y[shapely.contains_xy(low, q[:, 0], q[:, 1])] = 0
            for i in np.nonzero(y < h - 1e-6)[0]:
                (x0, z0), (x1, z1) = a[i], b[i]; K.poly(m, [(x0, f(x0, z0) + y[i], z0), (x1, f(x1, z1) + y[i], z1), (x1, f(x1, z1) + h, z1), (x0, f(x0, z0) + h, z0)], (nn[i][0], 0, nn[i][1]))
                if y[i] == 0 and l[i] > 0.4: E.append((a[i], b[i], nn[i]))
    # joints run along edges of the slabs, so they take their heights from the corners there
    K.group = "ground_d"; by = {}
    for m, g, f, h, n in L: by.setdefault(n, []).append((g, f, h))
    for n, J in joints:
        e = np.concatenate([np.stack([c[:-1], c[1:]], 1) for g, _, _ in by.get(n, ()) for r in [g.exterior, *g.interiors] for c in [np.asarray(r.coords)[:, :2]]] or [np.zeros((0, 2, 2))]); f, h = by[n][0][1:]; shapely.prepare(J)
        on = np.ones(len(e), bool)
        for t in (0.02, 0.5, 0.98): q = e[:, 0] * (1 - t) + e[:, 1] * t; on &= shapely.dwithin(J, shapely.points(q), 0.004)
        seen = set()
        for a, b in e[on]:
            k = tuple(sorted((tuple(np.round(a, 3)), tuple(np.round(b, 3)))))
            if k in seen or np.hypot(*(b - a)) < 0.05: continue
            seen.add(k); ya, yb = f(*a) + h + 0.004, f(*b) + h + 0.004; p, q, r, s = band(a, b, 0.014); K.poly("g_joint", [(p[0], ya, p[1]), (q[0], yb, q[1]), (r[0], yb, r[1]), (s[0], ya, s[1])], (0, 1, 0))
    cracks(K, S, random.Random(seed)); return S, E


def cracks(K, S, rnd):
    """Broken slabs: a few traced from tiktok_tour_a.jpg beside the stairs, the others scattered over the old concrete."""
    start = [(8.6, 27.4, 60, 7.5), (12.4, 31.6, 40, 5.0), (14.2, 33.5, 100, 4.0), (16.2, 26.4, 35, 5.5), (-9.5, 27.6, 170, 6.0), (-17.5, 28.4, 15, 5.0), (-14.6, 36.6, 118, 11.0), (4.0, 28.2, 20, 5.0), (-6.5, 183.4, 25, 4.5), (3.5, 185.6, 200, 5.0), (9.6, 183.0, 70, 3.0), (13.0, 185.4, 170, 4.0)]; items = []
    old = [a["g"] for a in areas() if a["n"] in ("upper road", "mid road", "lower road", "staff parking", "north lane", "rear lane", "front lane west", "front lane east", "east lane", "west road", "library lane", "Lokal south yard", "field road", "forecourt", "school front yard", "library pavement", "library pavement")]
    for g in old:
        x0, z0, x1, z1 = g.bounds
        for _ in range(max(2, int(g.area / 130))):
            for _ in range(20):
                x, z = rnd.uniform(x0, x1), rnd.uniform(z0, z1)
                if g.contains(Point(x, z)): start.append((x, z, rnd.choice((0, 90, 180, 270)) + rnd.uniform(-35, 35), rnd.uniform(1.6, 5.5))); break
    ok = unary_union([a["g"] for a in areas() if a["h"] == 0 and a["m"] not in SOFT]).difference(cuts()).buffer(-0.1).union(next(a["g"] for a in areas() if a["n"] == "library pavement").difference(cuts()).buffer(-0.2)); shapely.prepare(ok)
    while start:          # fine lines that wander and now and then fork
        x, z, t, l, *fork = start.pop(); p = [(x, z)]; w = rnd.uniform(0.004, 0.010) * (0.6 if fork else 1); a = 0.0; L = l
        while l > 0:
            s = rnd.uniform(0.09, 0.22); a = 0.55 * a + rnd.gauss(0, 15); t += rnd.gauss(0, 3.5); q = math.radians(t + a); p.append((p[-1][0] + s * math.cos(q), p[-1][1] + s * math.sin(q))); l -= s
            if not fork and rnd.random() < 0.035: start.append((*p[-1], t + rnd.choice((-1, 1)) * rnd.uniform(35, 80), rnd.uniform(0.5, 0.4 * L + 0.6), 1))
        n = len(p) - 1; items += [("g_crack", band(a, b, max(0.0015, w * rnd.uniform(0.4, 1.6) * (1 - i / n) ** 0.7))) for i, (a, b) in enumerate(zip(p, p[1:])) if ok.contains(LineString([a, b])) and (i < 0.5 * n or rnd.random() > 0.18)]
    S.drape(K, items, 0.005)


def grime(K, S, feet, rnd=random.Random(12)):
    """What collects on concrete: moss and dust along the foot of the kerbs, oil under parked cars, dark inlets in the kerbs."""
    K.group = "ground_d"; W = outlines()["walkable"]; shapely.prepare(W); items, wide, dark = [], [], []
    for a, b, n in feet:
        if not shapely.contains_xy(W, *((a + b) / 2)): continue
        l = float(np.linalg.norm(b - a)); u = (b - a) / l; s = rnd.uniform(0, 1.6)
        while s < l - 0.25:
            e = min(l, s + rnd.uniform(0.3, 1.5)); k = max(3, int((e - s) / 0.26)); t = "g_moss" if rnd.random() < 0.55 else "g_grime"; W1 = rnd.uniform(0.018, 0.055); w = [0.0] + [W1 * rnd.uniform(0.25, 1.0) for _ in range(k - 1)] + [0.0]; P0 = [a + u * (s + (e - s) * i / k) for i in range(k + 1)]
            for i in range(k):
                q = [P0[i], P0[i + 1]] + ([P0[i + 1] + n * w[i + 1]] if w[i + 1] else []) + ([P0[i] + n * w[i]] if w[i] else [])
                if len(q) > 2: items.append((t, q))
            s = e + rnd.uniform(1.4, 8.0)
    for x, z, a, w in data()["bays"]:
        if x < -240 or rnd.random() < 0.62: continue
        a = math.radians(a); d = rnd.uniform(0.4, 1.2); x, z = x + math.cos(a) * d, z + math.sin(a) * d
        for r, L in ((rnd.uniform(0.3, 0.55), wide), (rnd.uniform(0.12, 0.25), dark)):
            q = Polygon([(x + r * k * math.cos(t), z + r * k * math.sin(t)) for t, k in ((2 * math.pi * i / 10, rnd.uniform(0.75, 1.2)) for i in range(10))]).convex_hull; L.append(("g_oil_b" if L is wide else "g_oil", list(q.exterior.coords)[:-1]))
    ok = unary_union([a["g"] for a in areas() if a["h"] == 0 and a["m"] not in SOFT]).buffer(-0.05); shapely.prepare(ok); tar = []
    for g, m, sealed, _ in patches():
        if not sealed: continue
        c = list(g.exterior.coords); w = [0.0] * len(c); v = 0.035
        for i in range(len(c)): v = min(0.075, max(0.018, v + rnd.uniform(-0.016, 0.016))); w[i] = v
        w[-1] = w[0]
        for (a, b), u0, u1 in zip(zip(c, c[1:]), w, w[1:]):
            d = np.array(b) - np.array(a); l = np.linalg.norm(d)
            if l > 0.02 and ok.contains(LineString([a, b])): n = np.array([-d[1], d[0]]) / l / 2; tar.append(("g_tar", [np.array(a) + n * u0, np.array(b) + n * u1, np.array(b) - n * u1, np.array(a) - n * u0]))
    lane = next(a["g"] for a in areas() if a["m"] == "lane_dark").buffer(-0.5); x0, z0, x1, z1 = lane.bounds; r2 = random.Random(24); scuff = []       # pale scrapes on the dark lane (2024-02-03_road_chainlink_fence.jpg)
    for _ in range(170):       # small ragged rubbed spots, no lines
        x, z, t, l = r2.uniform(x0, x1), r2.uniform(z0, z1), r2.uniform(0, math.pi), r2.uniform(0.03, 0.13); w = l * r2.uniform(0.35, 0.8); c, d = math.cos(t), math.sin(t)
        q = Polygon([(x + l * k * math.cos(v) * c - w * k * math.sin(v) * d, z + l * k * math.cos(v) * d + w * k * math.sin(v) * c) for v, k in ((2 * math.pi * i / 9, r2.uniform(0.45, 1.25)) for i in range(9))]).convex_hull
        if lane.contains(q): scuff.append(("g_scuff", list(q.exterior.coords)[:-1]))
    S.drape(K, scuff, 0.003); S.drape(K, tar, 0.005); S.drape(K, items, 0.004); S.drape(K, wide, 0.003); S.drape(K, dark, 0.006)
    for n in ("psb kerb block", "som block"):
        c = next(a["g"] for a in areas() if a["n"] == n); l = c.exterior
        for i in range(1, int(l.length / 5.2)):
            q, r = l.interpolate(i * 5.2), l.interpolate(i * 5.2 + 0.2); u = np.array([r.x - q.x, r.y - q.y]) / 0.2; v = np.array([u[1], -u[0]]); v = -v if c.contains(Point(*(np.array([q.x, q.y]) + v * 0.1))) else v; y = LOW
            A, B = np.array([q.x, q.y]) - u * 0.2 + v * 0.004, np.array([q.x, q.y]) + u * 0.2 + v * 0.004; K.poly("g_crack", [(A[0], y + 0.01, A[1]), (B[0], y + 0.01, B[1]), (B[0], y + 0.10, B[1]), (A[0], y + 0.10, A[1])], (v[0], 0, v[1]))


def worn_line(l, w):
    """Painted line that has worn off: its edges wander, it gets thinner and fainter towards both ends, small pieces are missing."""
    rnd = random.Random(int(l.coords[0][0] * 97 + l.coords[0][1] * 13)); n = max(4, int(l.length / 0.15)); near = lambda t: min(1.0, min(t, 1 - t) * l.length / 0.9 + 0.12); P, a, b = [], 0.0, 0.0
    for i in range(n + 1):
        t = i / n; c, d = l.interpolate(max(0, t - 0.01), True), l.interpolate(min(1, t + 0.01), True); m = l.interpolate(t, True); k = math.hypot(d.x - c.x, d.y - c.y); q = np.array((-(d.y - c.y) / k, (d.x - c.x) / k)); a, b = 0.6 * a + rnd.gauss(0, 0.05), 0.6 * b + rnd.gauss(0, 0.05); h = w / 2 * near(t) ** 0.6
        P.append((np.array((m.x, m.y)) + q * h * min(1, 0.9 + a), np.array((m.x, m.y)) - q * h * min(1, 0.9 + b)))
    out, tone = [], 0.0
    for i, ((p, q), (r, s)) in enumerate(zip(P, P[1:])):
        f = near((i + 0.5) / n); tone = 0.7 * tone + rnd.gauss(0, 0.16)
        if rnd.random() > 0.55 + 0.43 * f: continue
        out.append(("g_line" if f + tone > 0.75 else "g_line_worn", [p, r, s, q]))
    return out


def markings(K, S):
    K.group = "ground"; low = unary_union([a["g"] for a in areas() if a["h"] == 0 and a["m"] not in SOFT]).buffer(0.01).buffer(-0.06); shapely.prepare(low); items, thin = [], []
    for q in data()["marks"]:
        for l in _lines(LineString(q["p"]).intersection(low)):
            c = list(l.coords)
            if q["m"] in ("g_line", "g_line_worn"): thin += worn_line(l, q["w"]); continue
            items += [(q["m"], band(a, b, q["w"])) for a, b in zip(c, c[1:])]
    S.drape(K, items, 0.006); S.drape(K, thin, 0.003); K.group = "ground_d"; plate, slots, top = [], [], []
    for x, z, w, d, t in data()["grates"]:       # cast covers and gutter grates
        a = math.radians(t); T = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), z + u * math.sin(a) + v * math.cos(a)); n = 9 if w > 0.7 else 7; b = (w - 0.1) / n * 0.32
        if w == d:
            plate.append(("g_iron", [T(-w / 2, -d / 2), T(w / 2, -d / 2), T(w / 2, d / 2), T(-w / 2, d / 2)])); e = w / 2 - 0.035; slots.append(("g_walk_old", [T(-e, -e), T(e, -e), T(e, e), T(-e, e)])); top += [("g_crack", [T(u - 0.05, -0.012), T(u + 0.05, -0.012), T(u + 0.05, 0.012), T(u - 0.05, 0.012)]) for u in (-0.15, 0.15)]; continue
        plate.append(("g_kerb", [T(-w / 2, -d / 2), T(w / 2, -d / 2), T(w / 2, d / 2), T(-w / 2, d / 2)]))
        for u in (-w / 2 + 0.05 + (w - 0.1) * (i + 0.5) / n for i in range(n)): slots.append(("g_crack", [T(u - b, -d / 2 + 0.05), T(u + b, -d / 2 + 0.05), T(u + b, d / 2 - 0.05), T(u - b, d / 2 - 0.05)]))
    for x, z in data()["manholes"]:
        for r, m, L in ((0.40, "g_kerb", plate), (0.32, "g_iron", slots)): L.append((m, [(x + r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 15)[:-1]]))
    S.drape(K, plate, 0.006); S.drape(K, slots, 0.010); S.drape(K, top, 0.014)


def ring(K, mat, c, r0, r1, y, n=96):
    """Flat ring between two radii."""
    for i in range(n): a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; K.poly(mat, [(c[0] + r * math.cos(t), y, c[1] + r * math.sin(t)) for r, t in ((r0, a), (r1, a), (r1, b), (r0, b))], (0, 1, 0))


def rotunda(K):
    """Red planter wall with a cream moulding and black and yellow blocks at its foot (paano.jpg, neu_header.jpg, som_fact38b.jpg)."""
    K.group = "ground_rotunda"; x, z, R = P.ROTUNDA; c = (x, z); n = 96; y = RIM
    at = lambda r, t: (x + r * math.cos(t), z + r * math.sin(t))
    def drum(m, r, y0, y1, inside=False, r1=None, n=n, pick=None):
        r1 = r if r1 is None else r1; f = lambda v, t: v(*at(r, t)) if callable(v) else v; L = R * 2 * math.pi / n
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; q = pick(i) if pick else m; T = K.tile[q]; s = -1 if inside else 1; (A, B), (C, D) = (at(r, a), at(r, b)), (at(r1, a), at(r1, b)); ya, yb, yc, yd = f(y0, a), f(y0, b), f(y1, a), f(y1, b)
            K.poly(q, [(A[0], ya, A[1]), (B[0], yb, B[1]), (D[0], yd, D[1]), (C[0], yc, C[1])], (s * math.cos((a + b) / 2), 0.01 if r1 < r else 0, s * math.sin((a + b) / 2)), [(i * L / T, ya / T), ((i + 1) * L / T, yb / T), ((i + 1) * L / T, yd / T), (i * L / T, yc / T)], True)
    foot = lambda u, v: P.lower(u, v) - 0.02; k = R - 0.17
    drum("g_red", k, foot, y - 0.20); drum("g_cap_cream", R - 0.08, y - 0.20, y - 0.11); drum("g_cap_cream", R, y - 0.11, y - 0.03); drum("g_cap_cream", R, y - 0.03, y, r1=R - 0.03); ring(K, "g_cap_cream", c, R - 0.42, R - 0.03, y); drum("g_cap_cream", R - 0.42, y - 0.09, y, True)
    for r0, r1, h in ((k, R - 0.08, y - 0.20), (R - 0.08, R, y - 0.11)):         # shadow side of the moulding
        for i in range(n): a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; K.poly("g_cap_cream", [(u, h, v) for u, v in (at(r0, a), at(r1, a), at(r1, b), at(r0, b))], (0, -1, 0))
    m, r = 236, k + 0.035; top = lambda u, v: P.lower(u, v) + 0.18; drum("", r, foot, top, n=m, pick=lambda i: "g_kerb_yellow" if i % 2 else "g_kerb_black")
    for i in range(m):
        a, b = 2 * math.pi * i / m, 2 * math.pi * (i + 1) / m; K.poly("g_kerb_yellow" if i % 2 else "g_kerb_black", [(u, top(u, v), v) for u, v in (at(k, a), at(r, a), at(r, b), at(k, b))], (0, 1, 0))
    K.poly("g_soil_dark", [(u, y - 0.08, v) for u, v in (at(R - 0.42, t) for t in np.linspace(0, 2 * math.pi, 49)[:-1])], (0, 1, 0))
    g, K.group = K.group, "COL"; K.cyl("none", c, R - 0.1, y - 1.3, y + 0.4, 24); K.group = g


def col(K, *b):
    g, K.group = K.group, "COL"; K.box("none", *b); K.group = g


def run(K, mat, pts, t, y0, y1, cap=None, capt=0.0, caph=0.0, solid=True):
    """Wall of thickness t along points (x, z), mitred at the corners. y0 and y1 are numbers or functions of the running length;
    `cap` lies on top, capt wider on each side and caph high."""
    p = [np.array(q, float) for q in pts]; n = len(p); N = []; f = lambda v, s: v(s) if callable(v) else v
    for i in range(n):
        d = [q / np.linalg.norm(q) for q in ([p[i] - p[i - 1]] if i else []) + ([p[i + 1] - p[i]] if i < n - 1 else [])]; m = sum(np.array([-q[1], q[0]]) for q in d); m = m / np.linalg.norm(m); N.append(m / max(0.5, float(m @ np.array([-d[0][1], d[0][0]]))))
    s = 0.0
    for i in range(n - 1):
        A, B = p[i], p[i + 1]; l = float(np.linalg.norm(B - A)); a, b = s, s + l; s = b; u = (B - A) / l; layers = [(t, mat, f(y0, a), f(y0, b), f(y1, a), f(y1, b))]
        if cap: layers.append((t + 2 * capt, cap, f(y1, a), f(y1, b), f(y1, a) + caph, f(y1, b) + caph))
        for w, m, l0, l1, h0, h1 in layers:
            T = K.tile[m]; q = [A + N[i] * w / 2, B + N[i + 1] * w / 2, B - N[i + 1] * w / 2, A - N[i] * w / 2]
            for (c, d, nn) in ((q[0], q[1], N[i]), (q[3], q[2], -N[i])): K.poly(m, [(c[0], l0, c[1]), (d[0], l1, d[1]), (d[0], h1, d[1]), (c[0], h0, c[1])], (nn[0], 0, nn[1]), [(a / T, l0 / T), (b / T, l1 / T), (b / T, h1 / T), (a / T, h0 / T)])
            if m == cap or not cap: K.poly(m, [(v[0], h, v[1]) for v, h in zip(q, (h0, h1, h1, h0))], (0, 1, 0))
            if m == cap and capt: K.poly(m, [(v[0], h, v[1]) for v, h in zip(q, (l0, l1, l1, l0))], (0, -1, 0))
            if i == 0: K.poly(m, [(q[0][0], l0, q[0][1]), (q[3][0], l0, q[3][1]), (q[3][0], h0, q[3][1]), (q[0][0], h0, q[0][1])], (-u[0], 0, -u[1]))
            if i == n - 2: K.poly(m, [(q[1][0], l1, q[1][1]), (q[2][0], l1, q[2][1]), (q[2][0], h1, q[2][1]), (q[1][0], h1, q[1][1])], (u[0], 0, u[1]))
        if solid:
            g, K.group = K.group, "COL"; v = np.array([-u[1], u[0]]) * (t / 2 + 0.02); lo = min(f(y0, a), f(y0, b)); hi = max(f(y1, a), f(y1, b)) + caph
            for c, d, nn in ((A + v, B + v, v), (B - v, A - v, -v), (A - v, A + v, -u), (B + v, B - v, u)): K.poly("none", [(c[0], lo, c[1]), (d[0], lo, d[1]), (d[0], hi, d[1]), (c[0], hi, c[1])], (nn[0], 0, nn[1]))
            K.group = g


def embankment(K):
    """Retaining wall, parapet and the twin stairs down to the rotunda (bar2025.jpg, li_cover.jpg, _f5.jpg, _cb.jpg)."""
    K.group = "ground_wall"; X = [-29.4 + 1.94 * i for i in range(11)]; XE = [94 + 3.9 * i for i in range(11)]; road = lambda x: LOW * (1 - climb(x)); low = lambda x: P.lower(x, 23.0)
    def wall(x0, x1, z, top, foot):
        xs = sorted({x0, x1, *[v for v in X + XE + list(range(-28, 153, 4)) if x0 + 0.3 < v < x1 - 0.3]}); run(K, "g_wall_cream", [(x, z) for x in xs], 0.30, lambda s: foot(x0 + s) - 0.12, lambda s: road(x0 + s) + top)
    wall(-29.4, -PLANT[1], 21.25, 0.85, low); wall(PLANT[1], 152.2, 21.25, 0.85, low); wall(-28.0, -6.45, 11.55, 1.0, lambda x: LOW); wall(6.45, 133.0, 11.55, 1.0, lambda x: LOW)
    K.group = "ground_wall_d"
    for z, x0, x1, top in ((21.25, 8.2, 152, 0.85), (21.25, -29, -8.2, 0.85), (11.55, 6.45, 133, 1.0), (11.55, -28, -6.45, 1.0)):      # shrinkage grooves
        for x in np.arange(x0 + 2.4, x1, 2.4):
            for sd in (-1, 1):
                e = z + sd * 0.153; y0 = road(x) if (z > 20) == (sd < 0) else low(x) if z > 20 else LOW; K.poly("g_joint", [(x - 0.009, y0 + 0.02, e), (x + 0.009, y0 + 0.02, e), (x + 0.009, road(x) + top - 0.02, e), (x - 0.009, road(x) + top - 0.02, e)], (0, 0, sd))
    K.group = "ground_wall"; f, t = P.lower(0, SZ[1]) + KERB, KERB; zt, zf = SZ; n = 10; rise, tread = (t - f) / n, (zf - zt) / (n - 1)
    for s in (-1, 1):
        a, b = sorted((STAIR[0] * s, STAIR[1] * s)); K.poly("g_walk", [(a, t, 21.1), (b, t, 21.1), (b, t, zt), (a, t, zt)], (0, 1, 0))
        for i in range(n):
            y, z = t - (i + 1) * rise, zt + i * tread; K.poly("g_step", [(a, y, z), (b, y, z), (b, y + rise - 0.03, z), (a, y + rise - 0.03, z)], (0, 0, 1)); K.box("g_nose", a, b, y + rise - 0.03, y + rise + 0.002, z - 0.05, z + 0.018, "yxX")
            if i < n - 1: K.poly("g_step", [(a, y, z), (b, y, z), (b, y, z + tread), (a, y, z + tread)], (0, 1, 0))
        g, K.group = K.group, "COL"; K.poly("none", [(a, t, 21.1), (b, t, 21.1), (b, t, zt), (a, t, zt)], (0, 1, 0)); K.poly("none", [(a, t, zt), (b, t, zt), (b, f, zf), (a, f, zf)], (0, 1, 0)); K.group = g
        for x, d in ((STAIR[0] * s, s), (STAIR[1] * s, -s)):       # strings on both sides of a flight, pipe rail above
            q = [(zt - 0.35, t), (zf + 0.02, f), (zf + 0.02, f + 0.17), (zt - 0.02, t + 0.24), (zt - 0.35, t + 0.24)]; e = x + d * 0.10
            K.poly("g_cap_cream", [(e, y, z) for z, y in q], (d, 0, 0)); K.poly("g_cap_cream", [(x, y, z) for z, y in (q[3], q[2])] + [(e, y, z) for z, y in (q[2], q[3])], (0, 1, 0.5)); K.poly("g_cap_cream", [(x, y, z) for z, y in (q[1], q[2])] + [(e, y, z) for z, y in (q[2], q[1])], (0, 0, 1)); K.poly("g_cap_cream", [(x, y, z) for z, y in (q[4], q[3])] + [(e, y, z) for z, y in (q[3], q[4])], (0, 1, 0))
            K.group = "ground_wall_d"; r = x + d * 0.09; P0, P1 = (r, t + 0.86, zt - 0.12), (r, f + 0.86, zf - 0.32); K.tube("g_steel", P0, P1, 0.021, 7); K.tube("g_steel", (r, P0[1], zt - 0.34), P0, 0.021, 7); K.tube("g_steel", P1, (r, P1[1], zf - 0.10), 0.021, 7)
            for k in (0.06, 0.5, 0.94): q0 = np.array(P0) + (np.array(P1) - np.array(P0)) * k; K.tube("g_steel", tuple(q0), (x, q0[1] - 0.05, q0[2]), 0.011, 5)
            if abs(x) > 4:       # step lights in the planter wall
                for k in range(5): z = zt + 0.05 + k * 0.62; y = t - (z - zt) / (zf - zt) * (t - f) + 0.38; K.box("g_lamp", x, x + d * 0.012, y, y + 0.07, z - 0.08, z + 0.08, "X" if d < 0 else "x")
            K.group = "ground_wall"
        a, b = sorted((PLANT[0] * s, PLANT[1] * s)); z0, z1, y1 = 21.1, 24.42, 1.30; c0 = y1 - 0.33                               # planter that carries a flagpole
        K.box("g_red", a, b, f - 0.2, c0, z0, z1, "yY"); K.box("g_cap_cream", a - 0.03, b + 0.03, c0, y1, z0 - 0.03, z1 + 0.03, "yY"); K.box("g_cap_cream", a - 0.015, b + 0.015, f - 0.2, f + 0.12, z1 - 0.2, z1 + 0.015, "yz")
        K.poly("g_cap_cream", [(a - 0.03, c0, z0 - 0.03), (b + 0.03, c0, z0 - 0.03), (b + 0.03, c0, z1 + 0.03), (a - 0.03, c0, z1 + 0.03)], (0, -1, 0)); lay(K, "g_cap_cream", box(a - 0.03, z0 - 0.03, b + 0.03, z1 + 0.03).difference(box(a + 0.24, z0 + 0.24, b - 0.24, z1 - 0.24)), lambda x, z: y1)
        i0, i1, d0 = a + 0.24, b - 0.24, y1 - 0.6
        for q, nn in (([(i0, z0 + 0.24), (i0, z1 - 0.24)], (1, 0, 0)), ([(i1, z0 + 0.24), (i1, z1 - 0.24)], (-1, 0, 0)), ([(i0, z0 + 0.24), (i1, z0 + 0.24)], (0, 0, 1)), ([(i0, z1 - 0.24), (i1, z1 - 0.24)], (0, 0, -1))): K.poly("g_cap_cream", [(q[0][0], d0, q[0][1]), (q[1][0], d0, q[1][1]), (q[1][0], y1, q[1][1]), (q[0][0], y1, q[0][1])], nn)
        K.poly("g_walk_old", [(i0, d0, z0 + 0.24), (i1, d0, z0 + 0.24), (i1, d0, z1 - 0.24), (i0, d0, z1 - 0.24)], (0, 1, 0)); K.cyl("g_walk", ((a + b) / 2, 22.6), 0.42, d0, d0 + 0.44, 16, 0.30)
        K.box("g_cap_cream", a + 0.02, b - 0.02, t, c0, z0 - 0.012, z0, "yYZ"); K.box("g_red", a + 0.28, b - 0.28, t + 0.17, c0 - 0.16, z0 - 0.02, z0 - 0.012, "yYZxX"); col(K, a, b, f - 0.2, y1, z0, z1)
    w, y1, z0, z1 = BOXW, 1.0, 21.1, 24.3; c0 = y1 - 0.30; o, sp, ar = 2.12, 0.30, 0.42                                      # cream box between the flights, open to the rotunda
    # inside, measured in 2019_front_1946.jpg: back wall 2.9 m behind the front, door x 1.06..1.75 with its top at -0.31 (also in bar2025.jpg), short sloping rails, floor lower than the sill (three steps are an estimate)
    zi, fl, d0, d1, dt = 21.42, f - 0.44, 1.02, 1.80, -0.31
    arch = [(o * math.cos(u) if 0 < u < math.pi else math.copysign(o, math.cos(u)), sp + (ar - sp) * math.sin(u)) for u in np.linspace(0, math.pi, 13)]
    K.box("g_cap_cream", -w - 0.03, w + 0.03, c0, y1, z0 - 0.03, z1 + 0.03, "y")
    for p, q in zip(arch, arch[1:]): K.poly("g_wall_cream", [(p[0], p[1], z1), (q[0], q[1], z1), (q[0], c0, z1), (p[0], c0, z1)], (0, 0, 1)); K.poly("g_wall_cream", [(p[0], p[1], z1), (q[0], q[1], z1), (q[0], q[1], z1 - 0.3), (p[0], p[1], z1 - 0.3)], (0, -1, 0))
    for s in (-1, 1):
        x0, x1 = sorted((o * s, w * s)); K.poly("g_wall_cream", [(x0, f, z1), (x1, f, z1), (x1, c0, z1), (x0, c0, z1)], (0, 0, 1)); K.poly("g_brown", [(o * s, f - 0.46, z1), (o * s, f - 0.46, zi), (o * s, ar, zi), (o * s, ar, z1 - 0.3), (o * s, sp, z1)], (-s, 0, 0))
        # side towards the flight: red between a cream post in front and cream above
        K.poly("g_red", [(w * s, f, z1 - 0.34), (w * s, f + rise * 1.2, z1 - 0.34), (w * s, c0, z1 - 0.34), (w * s, c0, zt - 0.4), (w * s, t, zt - 0.4)], (s, 0, 0)); K.poly("g_wall_cream", [(w * s, f, z1), (w * s, f, z1 - 0.34), (w * s, c0, z1 - 0.34), (w * s, c0, z1)], (s, 0, 0)); K.poly("g_wall_cream", [(w * s, t, z0), (w * s, t, zt - 0.4), (w * s, c0, zt - 0.4), (w * s, c0, z0)], (s, 0, 0))
    for a, b, lo in ((-o, d0, fl), (d0, d1, dt), (d1, o, fl)): K.poly("g_brown", [(a, lo, zi), (b, lo, zi), (b, ar, zi), (a, ar, zi)], (0, 0, 1))
    K.poly("g_wall_cream", [(-o, ar, zi), (o, ar, zi), (o, ar, z1 - 0.3), (-o, ar, z1 - 0.3)], (0, -1, 0)); K.poly("g_walk_old", [(-w, f, z1 - 0.12), (w, f, z1 - 0.12), (w, f, zf), (-w, f, zf)], (0, 1, 0))
    for i in range(3):
        y, z = f - i * (f - fl) / 3, z1 - 0.12 - 0.30 * i; b = z - 0.30 if i < 2 else zi; e = y - (f - fl) / 3; K.poly("g_step", [(-o, e, z), (o, e, z), (o, y, z), (-o, y, z)], (0, 0, -1)); K.poly("g_step" if i < 2 else "g_walk_old", [(-o, e, b), (o, e, b), (o, e, z), (-o, e, z)], (0, 1, 0))
    for a, b in ((d0 - 0.05, d0), (d1, d1 + 0.05)): K.box("g_door", a, b, fl, dt + 0.05, zi, zi + 0.03, "yz")
    K.box("g_door", d0, d1, dt, dt + 0.05, zi, zi + 0.03, "xXz")
    for s in (-1, 1):
        K.poly("g_cap_cream", [(w * s, f, z1), (w * s, f, zf + 0.02), (w * s, f + 0.17, zf + 0.02), (w * s, f + 0.24, z1)], (-s, 0, 0))                    # back of the stair string beside the post
        r = s * (o - 0.07); A, C = (r, -1.02, z1 - 0.38), (r, -1.42, z1 - 1.16); E = [(r, A[1], A[2] + 0.14), A, C, (r, C[1], C[2] - 0.14)]; [K.tube("g_dark" if "g_dark" in look.SPEC else "g_door", p, q, 0.022, 7) for p, q in zip(E, E[1:])]
        for p in (A, C): K.tube("g_door", p, (s * o, p[1] - 0.05, p[2]), 0.011, 5)
    K.poly("g_wall_cream", [(-w, t, z0), (w, t, z0), (w, c0, z0), (-w, c0, z0)], (0, 0, -1)); K.poly("g_red", [(-w + 0.35, t + 0.12, z0 - 0.01), (w - 0.35, t + 0.12, z0 - 0.01), (w - 0.35, c0 - 0.10, z0 - 0.01), (-w + 0.35, c0 - 0.10, z0 - 0.01)], (0, 0, -1)); [col(K, *v) for v in ((-w, -o, f - 0.7, y1, z0, z1), (o, w, f - 0.7, y1, z0, z1), (-o, d0, f - 0.7, y1, z0, zi), (d1, o, f - 0.7, y1, z0, zi), (d0, d1, 0.02, y1, z0, zi))]
    g, K.group = K.group, "COL"; K.poly("none", [(-o, f, z1 - 0.1), (o, f, z1 - 0.1), (o, f, zf + 0.1), (-o, f, zf + 0.1)], (0, 1, 0)); K.poly("none", [(-o, fl, z1 - 1.0), (o, fl, z1 - 1.0), (o, f, z1 - 0.1), (-o, f, z1 - 0.1)], (0, 1, 0)); K.poly("none", [(-o, fl, zi - 0.1), (o, fl, zi - 0.1), (o, fl, z1 - 1.0), (-o, fl, z1 - 1.0)], (0, 1, 0)); K.group = g
    for cx, cz in PED:       # stepped pedestals with an arm to the wall; the eastern one carries the directory board
        b0 = P.lower(cx, cz) + KERB; y = b0
        for r, h in ((1.18, 0.20), (0.90, 0.19), (0.62, 0.17)):
            K.cyl("g_tile_cream", (cx, cz), r, y - (0.1 if r > 1 else 0), y + h - 0.05, 8, caps=False); K.cyl("g_cap_cream", (cx, cz), r + 0.03, y + h - 0.05, y + h, 8); y += h
        K.box("g_tile_cream", cx - 0.55, cx + 0.55, b0 - 0.1, b0 + 0.51, 21.4, cz - 0.55, "yzZ"); K.box("g_cap_cream", cx - 0.58, cx + 0.58, b0 + 0.51, b0 + 0.56, 21.4, cz - 0.5, "yzZ"); col(K, cx - 0.9, cx + 0.9, b0, y, 21.4, cz + 0.9)


def fences(K):
    """Campus walls and fences of ground.json."""
    def stations(p, step):
        for (a, b), (c, d) in zip(p, p[1:]):
            l = math.hypot(c - a, d - b); n = max(1, round(l / step)); yield [((a + (c - a) * i / n, b + (d - b) * i / n)) for i in range(n + 1)], (c - a) / l, (d - b) / l
    def slab(m, a, b, y0, y1, ux, uz, off=0.0):        # a bar or wire as a flat strip seen from both sides
        n = (-uz, ux)
        for s, o in ((1, off + 0.0008), (-1, off - 0.0008)): K.poly(m, [(a[0] + n[0] * o, y0, a[1] + n[1] * o), (b[0] + n[0] * o, y0, b[1] + n[1] * o), (b[0] + n[0] * o, y1, b[1] + n[1] * o), (a[0] + n[0] * o, y1, a[1] + n[1] * o)], (n[0] * s, 0, n[1] * s))
    def post(m, x, z, w, y0, y1, ux, uz, cap=None):
        c = [(x + ux * i * w / 2 - uz * j * w / 2, z + uz * i * w / 2 + ux * j * w / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; g = Polygon(c)
        K.prism(m, g, y0, y1); (K.prism(cap, g.buffer(0.035, join_style=2), y1, y1 + 0.06, bottom=False) if cap else None)
    for W in data()["walls"]:
        k, h, p = W["t"], W["h"], W["p"]; y = LOW
        if k in ("block", "whitecap", "cream", "low", "curb", "brownlow"):
            m, t, cap, ct, ch = {"block": ("g_block", 0.16, "g_block_cap", 0.03, 0.07), "whitecap": ("g_block", 0.18, "g_cap_cream", 0.05, 0.10), "cream": ("g_wall_cream", 0.18, "g_cap_cream", 0.04, 0.08), "low": ("g_wall_cream", 0.22, "g_cap_cream", 0.05, 0.08), "curb": ("g_walk_old", 0.22, None, 0, 0), "brownlow": ("g_brown", 0.18, "g_cap_cream", 0.04, 0.07)}[k]
            K.group = "ground_fence"; top = y + h - ch
            if k == "brownlow":      # its top is level at the library end while the ground climbs, then it follows the slope
                l = LineString(p); d = np.unique(np.concatenate([np.arange(0, l.length, 4.0), [l.project(Point(q)) for q in p], [l.length]])); p = [tuple(l.interpolate(v).coords[0]) for v in d]; hh = np.maximum(y + h, 2.25 - lifts(*np.array(p).T)) - ch; top = lambda v, d=d, hh=hh: float(np.interp(v, d, hh))
            run(K, m, p, t, y - 0.3, top, cap, ct, ch)
            if k in ("block", "whitecap", "cream"):
                K.group = "ground_fence_d"       # lit at their corners: in the shared light map the narrow sides take the darkness inside the wall
                for q, ux, uz in stations(p, 3.8):
                    for x, z in q[:-1]: post(m, x, z, t + 0.14, y - 0.2, y + h - ch - 0.02, ux, uz)
        elif k == "mesh":        # low block wall that carries chain link in a pipe frame (2026-02-28_open_field_a.jpg)
            K.group = "ground_fence"; w = W.get("wall", 0.85); run(K, "g_block", p, 0.16, y - 0.6, y + w, "g_block_cap", 0.02, 0.05); K.group = "ground_fence_d"; lo, hi, pitch, r = w + 0.10, h - 0.03, 0.115, 0.0028
            for q, ux, uz in stations(p, 2.7):
                for i, (x, z) in enumerate(q):
                    K.cyl("g_steel", (x, z), 0.027, y + w, y + h, 7)
                    if i == len(q) - 1: continue
                    X, Z = q[i + 1]; l = math.hypot(X - x, Z - z); at = lambda d, v, o=0.0: (x + ux * d - uz * o, y + v, z + uz * d + ux * o)
                    for v in (h - 0.02, w + 0.09): K.tube("g_steel", at(0, v), at(l, v), 0.020, 6)
                    for sg in (1, -1):
                        for j in range(int((l + hi - lo) / pitch)):       # one strand climbs from the lower to the upper rail
                            s = j * pitch - (hi - lo); t0, t1 = max(0.0, -s / (hi - lo)), min(1.0, (l - s) / (hi - lo))
                            if t1 < t0 + 0.03: continue
                            (d0, v0), (d1, v1) = ((s + (hi - lo) * c, lo + (hi - lo) * (c if sg > 0 else 1 - c)) for c in (t0, t1))
                            for o in (1, -1): K.poly("g_wire", [at(d0 - r, v0 + sg * r, o * 0.001), at(d1 - r, v1 + sg * r, o * 0.001), at(d1 + r, v1 - sg * r, o * 0.001), at(d0 + r, v0 - sg * r, o * 0.001)], (-uz * o, 0, ux * o))
            g, K.group = K.group, "COL"
            for c, d in zip(p, p[1:]): run(K, "none", [c, d], 0.12, y, y + h, solid=False)
            K.group = g
        elif k == "pink":        # posts and flat bars on a low wall
            K.group = "ground_fence"; w, base = 0.28, 0.30; run(K, "g_pink", p, 0.16, y - 0.2, y + base)
            for q, ux, uz in stations(p, 2.6):
                for i, (x, z) in enumerate(q):
                    K.group = "ground_fence"; post("g_pink", x, z, w, y - 0.1, y + h, ux, uz, "g_pink")
                    if i == len(q) - 1: continue
                    l = math.hypot(q[i + 1][0] - x, q[i + 1][1] - z); A = lambda d: (x + ux * d, z + uz * d)
                    for v in (base + 0.08, h - 0.32): slab("g_pinkbar", A(w / 2), A(l - w / 2), y + v, y + v + 0.05, ux, uz, 0.012)
                    K.group = "ground_fence_d"
                    for b in range(11): d = w / 2 + (l - w) * (b + 0.5) / 11; slab("g_pinkbar", A(d - 0.011), A(d + 0.011), y + base + 0.02, y + h - 0.22, ux, uz)
            g, K.group = K.group, "COL"
            for a, b in zip(p, p[1:]): run(K, "none", [a, b], 0.2, y - 0.2, y + h, solid=False)
            K.group = g
    K.group = "ground_fence_d"
    for x, z, t in data()["barriers"]:        # white crowd barriers on the parking kerb
        a = math.radians(t); ux, uz = math.cos(a), math.sin(a); y = level(x, z); A = lambda d, v: (x + ux * d, y + v, z + uz * d)
        for p, q in ((A(-1.05, 0.02), A(-1.05, 1.02)), (A(1.05, 0.02), A(1.05, 1.02)), (A(-1.05, 1.02), A(1.05, 1.02)), (A(-1.05, 0.22), A(1.05, 0.22))): K.tube("g_white_steel", p, q, 0.019, 6)
        for i in range(1, 10): d = -1.05 + 2.1 * i / 10; K.tube("g_white_steel", A(d, 0.22), A(d, 1.02), 0.008, 4)
        for d in (-0.9, 0.9): K.tube("g_white_steel", (x + ux * d - uz * 0.28, y + 0.015, z + uz * d + ux * 0.28), (x + ux * d + uz * 0.28, y + 0.015, z + uz * d - ux * 0.28), 0.016, 5)
        g, K.group = K.group, "COL"; run(K, "none", [(x - ux * 1.05, z - uz * 1.05), (x + ux * 1.05, z + uz * 1.05)], 0.1, y - 0.1, y + 1.0, solid=False); K.group = g


def goal(K):
    """Small goal on the west side of the open field, frame only."""
    K.group = "ground_d"; y = LOW + KERB; F = ((-223.7, -143.0), (-228.2, -139.9)); B = ((-224.7, -144.7), (-229.2, -141.6)); r = 0.045
    for f, b in zip(F, B): K.tube("g_white_steel", (f[0], y, f[1]), (f[0], y + 2.0, f[1]), r, 7); K.tube("g_white_steel", (f[0], y + 2.0, f[1]), (b[0], y + 0.05, b[1]), r * 0.7, 6); K.tube("g_white_steel", (f[0], y + 0.05, f[1]), (b[0], y + 0.05, b[1]), r * 0.7, 6)
    K.tube("g_white_steel", (F[0][0], y + 2.0, F[0][1]), (F[1][0], y + 2.0, F[1][1]), r, 7); K.tube("g_white_steel", (B[0][0], y + 0.05, B[0][1]), (B[1][0], y + 0.05, B[1][1]), r * 0.7, 6)


def upright(T, x, z):
    """Places a small building as one block: takes out the slope that terrain.shape() adds to every corner. Its group starts with ground_far, so its faces are not cut."""
    h = float(lifts(x, z))
    def f(u, v, w): a, b, c = T(u, v, w); return a, b + h - float(lifts(a, c)), c
    return f


def lane_steps(K):
    """Steps from the lane beside the school down to the covered walk, under the link to the Main Building (2024-02-03_walk_portico.jpg). Collision is the slope below them."""
    K.group = "ground_far_steps"; z0, z1, n = -25.3, -19.2, 7; hi, lo = LOW + 1.34 + KERB, LOW + 0.14 + KERB; rise = (hi - lo) / n; tread = 2.3 / n; p = lambda x, y, z: (x, y - float(lifts(x, z)), z)
    for i in range(n):
        x, y = -104.6 + tread * i, hi - rise * i; X = x + tread; K.poly("g_walk", [p(x, y + .004, z0), p(X, y + .004, z0), p(X, y + .004, z1), p(x, y + .004, z1)], (0, 1, 0)); K.poly("g_step", [p(X, y - rise, z0), p(X, y - rise, z1), p(X, y + .004, z1), p(X, y + .004, z0)], (1, 0, 0))
        for z, s in ((z0, -1), (z1, 1)): K.poly("g_step", [p(x, y - rise - .3, z), p(X, y - rise - .3, z), p(X, y + .004, z), p(x, y + .004, z)], (0, 0, s))


def utility_house(K):
    """Two-storey-high grey house of the pumps and generators north-east of the Professional Schools Building, measured in fac6.jpg and the aerial view."""
    from kit import Face
    from parts import turned, wall_with_openings
    x0, x1, z0, z1, H = 30.35, 41.0, -60.9, -48.75, 7.3; T = upright(turned(-269.5, -164.0, 33.5), -209.4, -190.0); K.group = "ground_far_shed"
    with K.transform(lambda x, y, z: T(x, y + LOW, z)):
        W = Face(K, (x0, 0, z0), "x"); L = z1 - z0; doors = ((1.75, 5.2), (7.3, 10.8)); wall_with_openings(K, W, "g_util", 0, L, -0.4, H, [(a, b, 0.45, 4.45) for a, b in doors] + [(2.9, 4.2, 4.92, 5.25)], 0.14)
        for a, b in doors:
            m = (a + b) / 2; W.quad("g_louvre", a, b, 0.45, 4.45, -0.12)
            for u in (a + 0.04, m, b - 0.04): W.box("g_louvre_bar", u - 0.05, u + 0.05, 0.45, 4.45, -0.12, -0.04, "xX")
            for v in (0.50, 1.62, 3.58, 4.40): W.box("g_louvre_bar", a, b, v - 0.05, v + 0.05, -0.12, -0.045)
        W.quad("g_louvre", 2.9, 4.2, 4.92, 5.25, -0.12)
        for f, o, l in (("Z", (x0, 0, z1), x1 - x0), ("X", (x1, 0, z1), L), ("z", (x1, 0, z0), x1 - x0)): Face(K, o, f).quad("g_util", 0, l, -0.4, H)
        for v, t in ((6.16, 0.16), (1.47, 0.14)):       # mouldings run round the house, the lower one stops at the doors
            for f, o, l, gaps in (("x", (x0, 0, z0), L, doors if v < 3 else ()), ("Z", (x0, 0, z1), x1 - x0, ()), ("X", (x1, 0, z1), L, ()), ("z", (x1, 0, z0), x1 - x0, ())):
                q = [0.0, *[c for g in gaps for c in g], l]
                for a, b in zip(q[::2], q[1::2]): Face(K, o, f).box("g_util", a - (0.05 if a == 0 else 0), b + (0.05 if b == l else 0), v, v + t, 0, 0.05)
        S_, E_ = Face(K, (x0, 0, z1), "Z"), Face(K, (x1, 0, z1), "X"); E_.quad("g_louvre", 1.5, 4.4, 3.3, 4.2, 0.012); [E_.box("g_louvre_bar", a, b, c, d, 0.012, 0.05) for a, b, c, d in ((1.44, 4.46, 4.2, 4.27), (1.44, 4.46, 3.23, 3.3), (2.92, 2.98, 3.3, 4.2))]       # both views of 10 April 2026
        S_.quad("g_louvre_bar", 1.0, 1.9, 0.1, 2.25, 0.012); S_.box("g_util", 0.92, 1.0, 0.1, 2.33, 0, 0.04); S_.box("g_util", 1.9, 1.98, 0.1, 2.33, 0, 0.04); S_.box("g_util", 1.0, 1.9, 2.25, 2.33, 0, 0.04); S_.box("g_util", 0.3, 2.15, 2.52, 2.62, 0, 0.55)       # small door under a flat slab (NEU Fair 2024)
        K.tube("g_iron", (x1 + 0.09, -0.3, z1 + 0.09), (x1 + 0.09, H - 0.1, z1 + 0.09), 0.055, 9)
        for f, o, l in (("x", (x0, 0, z0), L), ("Z", (x0, 0, z1), x1 - x0), ("X", (x1, 0, z1), L), ("z", (x1, 0, z0), x1 - x0)): Face(K, o, f).box("g_util", -0.04, l + 0.04, 6.32, H, 0, 0.04, "Y")
        t = 0.2; K.poly("g_block_cap", [(x0 + t, H - 0.75, z0 + t), (x1 - t, H - 0.75, z0 + t), (x1 - t, H - 0.75, z1 - t), (x0 + t, H - 0.75, z1 - t)], (0, 1, 0))
        for f, o, l in (("X", (x0 + t, 0, z1), L), ("x", (x1 - t, 0, z0), L), ("Z", (x0, 0, z0 + t), x1 - x0), ("z", (x1, 0, z1 - t), x1 - x0)): Face(K, o, f).quad("g_util", t, l - t, H - 0.75, H)
        for a, b, c, d in ((x0 - .03, x1 + .03, z0 - .03, z0 + t), (x0 - .03, x1 + .03, z1 - t, z1 + .03), (x0 - .03, x0 + t, z0 + t, z1 - t), (x1 - t, x1 + .03, z0 + t, z1 - t)): K.box("g_cap_white", a, b, H, H + 0.07, c, d)
        for z in (-52.25, -51.5): K.tube("g_pipe_white", (x0 - 0.24, 5.15, z), (x0 - 0.24, 8.4, z), 0.13, 12); K.tube("g_pipe_white", (x0 - 0.24, 5.15, z), (x0 + 0.02, 5.05, z), 0.12, 10); K.poly("g_iron", [(x0 - 0.24 + 0.13 * math.cos(q), 8.4, z + 0.13 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 13)[:-1]], (0, 1, 0))
        col(K, x0, x1, -0.3, H, z0, z1)


def sheds(K):
    """Small roofs of the yards, listed in ground.json. Place, size and roof colour come from the aerial view, walls and posts are an estimate."""
    from parts import slope, turned
    utility_house(K)
    for q in data()["sheds"]:
        (cx, cz), (w, l), e, r = q["c"], q["s"], q["e"], q["r"]; T = upright(turned(cx, cz, q.get("turn", 0)), cx, cz); y = LOW; a, b = w / 2, l / 2; m, k = q["roof"], q["t"]; K.group = "ground_far_shed"
        with K.transform(lambda x, v, z: T(x, v + y, z)):
            if k == "gable":       # ridge along the length
                slope(K, m, [(a, e, b), (a, e, -b), (0, e + r, -b), (0, e + r, b)]); slope(K, q.get("roof2", m), [(-a, e, -b), (-a, e, b), (0, e + r, b), (0, e + r, -b)])
                for z, s in ((-b + 0.25, -1), (b - 0.25, 1)): K.poly(q["wall"], [(-a + 0.25, e, z), (a - 0.25, e, z), (0, e + r - 0.06, z)], (0, 0, s))
            elif k == "lean": slope(K, m, [(a, e, b), (a, e, -b), (-a, e + r, -b), (-a, e + r, b)])
            elif k == "tent":
                c = [(-a, -b), (a, -b), (a, b), (-a, b)]
                for p, n in zip(c, c[1:] + c[:1]): slope(K, m, [(p[0], e, p[1]), (n[0], e, n[1]), (0, e + r, 0)]); K.box("g_louvre_bar", min(p[0], n[0]) - 0.02, max(p[0], n[0]) + 0.02, e - 0.14, e, min(p[1], n[1]) - 0.02, max(p[1], n[1]) + 0.02, "Y")
            K.poly(q.get("under", "g_louvre_bar"), [(-a, e - 0.02, -b), (a, e - 0.02, -b), (a, e - 0.02, b), (-a, e - 0.02, b)], (0, -1, 0)) if k != "tent" else K.poly("g_louvre_bar", [(-a, e - 0.02, -b), (a, e - 0.02, -b), (a, e - 0.02, b), (-a, e - 0.02, b)], (0, -1, 0))
            if k == "lean": [K.poly(q["wall"], [(-a + 0.2, e - 0.02, z), (a - 0.2, e - 0.02, z), (a - 0.2, e + r * 0.2 / w, z), (-a + 0.2, e + r - r * 0.2 / w - 0.02, z)], (0, 0, s)) for z, s in ((-b + 0.2, -1), (b - 0.2, 1))]; K.poly(q["wall"], [(-a + 0.2, e - 0.02, -b + 0.2), (-a + 0.2, e - 0.02, b - 0.2), (-a + 0.2, e + r - 0.06, b - 0.2), (-a + 0.2, e + r - 0.06, -b + 0.2)], (-1, 0, 0))
            shut = q.get("shut", ""); i = 0.25 if k != "tent" else 0.12       # closed sides, the others stand on posts
            for f, p in (("x", ((-a + i, -b + i), (-a + i, b - i))), ("X", ((a - i, -b + i), (a - i, b - i))), ("z", ((-a + i, -b + i), (a - i, -b + i))), ("Z", ((-a + i, b - i), (a - i, b - i)))):
                if f in shut: run(K, q["wall"], p, 0.14, -1.0, e - 0.02, solid=True); continue
                n = max(1, round(math.dist(*p) / 3.4))
                for j in range(n + 1): u, v = p[0][0] + (p[1][0] - p[0][0]) * j / n, p[0][1] + (p[1][1] - p[0][1]) * j / n; K.cyl("g_steel", (u, v), 0.05, -0.8, e - 0.02, 8, caps=False); col(K, u - 0.08, u + 0.08, 0, 2, v - 0.08, v + 0.08)


def junk(K):
    """What stands about at the south end of the staff car park: stacks of blocks, planks, sheets and covered heaps. The aerial view shows heaps of that
    size and tone there; what they consist of is an estimate."""
    from parts import turned
    rnd = random.Random(31)
    for q in data()["junk"]:
        (cx, cz), k = q["c"], q["t"]; T = turned(cx, cz, q.get("turn", 0)); y = float(P.lower(cx, cz)); w, l, h = q["s"]; K.group = "ground_shed_d"
        with K.transform(lambda x, v, z: T(x, v + y, z)):
            if k == "blocks":        # hollow blocks, the top row partly taken away
                n = round(h / 0.2)
                for i in range(n): a = l / 2 - (rnd.uniform(0.2, 0.6) * l if i == n - 1 else rnd.uniform(0, 0.06)); K.box("g_block", -w / 2 + rnd.uniform(0, 0.03), w / 2 - rnd.uniform(0, 0.03), i * 0.2, i * 0.2 + 0.192, -l / 2, a, "y")
            elif k == "planks":
                for u in (-0.35, 0.35): K.box("g_plank", -w / 2, w / 2, 0, 0.09, u * l - 0.05, u * l + 0.05, "y")
                n = max(1, round(w / 0.2)); m = max(1, round(h / 0.05))
                for i in range(m):
                    for j in range(n):
                        if i > m - 3 and rnd.random() < 0.45: continue
                        o = rnd.uniform(-0.12, 0.12); x = -w / 2 + (j + 0.5) * w / n; K.box("g_plank", x - w / n * 0.46, x + w / n * 0.46, 0.09 + i * 0.05, 0.133 + i * 0.05, -l / 2 + o, l / 2 + o)
            elif k == "sheets":
                for i in range(4): a = rnd.uniform(-0.12, 0.12); K.box(("g_sheet_grey", "g_sheet_white", "g_rust")[i % 3], -w / 2 + a, w / 2 + a, 0.03 + i * 0.03, 0.05 + i * 0.03, -l / 2 - a, l / 2 - a)
            elif k == "heap":        # tarpaulin over something
                N = 18; f = [rnd.uniform(0.82, 1.12) for _ in range(N)]; R_ = [[(w / 2 * c * math.cos(2 * math.pi * i / N) * f[i], h * v * (0.9 + 0.1 * f[(i * 5) % N]), l / 2 * c * math.sin(2 * math.pi * i / N) * f[i]) for i in range(N)] for c, v in ((1.0, 0.0), (0.93, 0.45), (0.80, 0.78), (0.48, 0.95))]
                for a, b in zip(R_, R_[1:] + [None]):
                    for i in range(N): u = (i + 1) % N; K.poly(q.get("m", "g_tarp"), [a[i], a[u], b[u], b[i]] if b else [a[i], a[u], (0, h, 0)], (a[i][0], 0.6 * h, a[i][2]), smooth=True)
            col(K, -w / 2, w / 2, 0, h, -l / 2, l / 2)


def surroundings(K):
    """Plain ground under the neighbourhood out to 700 m, and the avenue beyond the traced stretch."""
    E = outlines()["extent"]; out = []; K.group = "ground"
    for p in ([(-420, 197.75), (-500, 198.8), (-700, 200.6)], [(200, 192.15), (240, 191.05), (390, 192.4), (534, 193.1), (581, 190.0), (665, 185.1), (700, 183.2)]):
        l = LineString(p); r = l.buffer(6.95, cap_style=2); w = l.buffer(9.8, cap_style=2).difference(r); lay(K, "g_asphalt", _poly(r.difference(E)), lambda x, z: LOW); lay(K, "g_walk_old", _poly(w.difference(E)), lambda x, z: LOW + 0.12); out += [r, w]
    B = _sound(shapely.set_precision(box(-700, -700, 700, 700).difference(unary_union([E.buffer(0.02), *out])), 0.01)); c = cells(False, -704, -704, 704, 704, 128, 4, True); away = shapely.distance(E, shapely.points(c[:, :2] + c[:, 2:] / 2)) > 150 + c[:, 2]
    for m, q, *_ in _share([("ground_far" if away[j] else "ground_base", t, P.lower, 0.0, "base") for _, j, r in _cut(B, c) for t in _sound(r)]): K.group = m; lay(K, "g_base", q, lambda x, z: LOW - 0.02)


def _banks(g):
    """The walking surface joins areas of one height; along the lane beside the school it must break where the bank does."""
    return [q for a, b in zip((-1e3, -104.6, -103.5, -102.3, -100.8, -97.6), (-104.6, -103.5, -102.3, -100.8, -97.6, 1e3)) for q in _parts(shapely.set_precision(g.intersection(box(a, -1e3, b, 1e3)), 0.001))]


def collision(K):
    """Walking surface with kerbs as short ramps, and a wall 14 m high round the area open to visitors."""
    g, K.group = K.group, "COL"; W = outlines()["walkable"]; by = {}; C = cuts()
    for a in areas(): by.setdefault((a["n"] if a["n"].startswith(UPPER + ("front bank",)) else "", a["h"]), []).append(a["g"])
    for (n, h), v in by.items():
        f = _height(n); u = _poly(unary_union(v).buffer(0.01).difference(C).intersection(W)); flat = lambda g: [r for _, r in _bend(_banks(g), bool(n) and n.startswith(UPPER))]
        if n or h == 0:
            for q in flat(u if n else _poly(u.simplify(0.08))): lay(K, "none", _clean(q), lambda x, z: f(x, z) + h)
            continue
        u = _poly(u.simplify(0.08)); inner = _poly(u.buffer(-0.16, join_style=2)); rim = u.boundary; shapely.prepare(rim)
        for q in _parts(inner):
            for r in flat(q): lay(K, "none", _clean(r), lambda x, z: f(x, z) + h)
        for q in _parts(u.difference(inner)):
            for r in flat(q):
                for t in _sound(shapely.set_precision(r, 0.001)):
                    for tri in _tri(t) or (): K.poly("none", [(x, f(x, z) + (0 if rim.distance(Point(x, z)) < 0.02 else h), z) for x, z, *_ in list(tri.exterior.coords)[:3]], (0, 1, 0))
    for r in [W.exterior, *W.interiors]:
        for (a, b), (c, d) in zip(r.coords, r.coords[1:]):
            q = [(a, -6.0, b), (c, -6.0, d), (c, 14.0, d), (a, 14.0, b)]; K.poly("none", q, (d - b, 0, a - c)); K.poly("none", q, (b - d, 0, c - a))
    K.group = g


def _clean(g):
    v = _sound(shapely.set_precision(g, 0.001)); return shapely.MultiPolygon(v) if len(v) != 1 else v[0]


def build(K, D):
    S, feet = surface(K); grime(K, S, feet); markings(K, S); rotunda(K); embankment(K); fences(K); goal(K); lane_steps(K); sheds(K); junk(K); surroundings(K); collision(K)

"""python blender/ground_wear.py [OUT.webp] : what use has done to the ground, as one picture seen from above, for src/world/ground-wear.ts.

Red is rubber and oil from traffic, green how near the edge of a surface is (1 at the edge, 0 at 1.6 m and beyond), blue how much a tree drops there.
Everything follows from ground.json (lanes, bays, outlines) and from where campus.json puts the trees. The picture has the bounds of the light maps.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from shapely.geometry import LineString, Polygon

import b_ground as G
import site_plan as P

HERE = os.path.dirname(os.path.abspath(__file__))
SIDE, UP = 2048, 2
REACH = 1.6
CAMPUS = json.load(open(os.path.join(HERE, "..", "public", "data", "campus.json")))
X0, Z0, X1, Z1 = CAMPUS["light"]["bounds"]
N = SIDE * UP
SX, SZ = N / (X1 - X0), N / (Z1 - Z0)
M = (SX + SZ) / 2          # pixels in a metre
# radius of the crown in metres at size 1, and how much falls from it
TREES = dict(mango=(3.6, 0.8), mango_big=(5.2, 0.9), mango_big_high=(5.4, 0.9), mango_high=(3.8, 0.8), mango_young=(2.2, 0.6), narra=(4.4, 0.9), narra_high=(4.6, 0.9), narra_dry=(4.4, 1.0), narra_young=(2.4, 0.7), airy_tree=(3.6, 0.7),
             talisay=(4.4, 1.0), talisay_big=(6.0, 1.0), rain_tree=(7.5, 0.9), mahogany=(3.8, 1.0), mahogany_high=(4.2, 1.0), mahogany_young=(2.2, 0.7), small_tree=(2.2, 0.6), small_tree_high=(2.6, 0.6), mantaly=(3.0, 0.7), bamboo=(3.2, 1.0),
             mast_tree=(1.3, 0.6), mast_young=(1.0, 0.5), palm_clump=(1.8, 0.4), palm_coconut=(2.6, 0.4), palm_royal=(2.2, 0.35), palm_royal_tall=(2.2, 0.35), palm_foxtail=(2.0, 0.3))


def at(p): return [((x - X0) * SX, (z - Z0) * SZ) for x, z, *_ in p]


def fill(shapes):
    im = Image.new("L", (N, N)); d = ImageDraw.Draw(im)
    for g in shapes:
        for q in getattr(g, "geoms", [g]):
            if not isinstance(q, Polygon) or q.is_empty: continue
            if not q.interiors: d.polygon(at(q.exterior.coords), fill=255); continue
            x0, z0, x1, z1 = q.bounds; a, b = at([(x0, z0)])[0]; c, e = at([(x1, z1)])[0]; a, b, c, e = max(0, int(a) - 1), max(0, int(b) - 1), min(N, int(c) + 2), min(N, int(e) + 2)
            if c <= a or e <= b: continue
            m = Image.new("L", (c - a, e - b)); k = ImageDraw.Draw(m); s = lambda r: [(u - a, v - b) for u, v in at(r.coords)]; k.polygon(s(q.exterior), fill=255)
            for r in q.interiors: k.polygon(s(r), fill=0)
            im.paste(255, (a, b), m)
    return np.asarray(im) > 127


def smooth(a, metres): return ndimage.gaussian_filter(a.astype(np.float32), metres * M)


def tyres(hard):
    """Two dark bands in every lane, the drip line between them, and what stands in the parking bays."""
    D = G.data(); track = Image.new("L", (N, N)); drip = Image.new("L", (N, N)); t, o = ImageDraw.Draw(track), ImageDraw.Draw(drip)
    def draw(d, l, w, v):
        if not l.is_empty:
            for q in getattr(l, "geoms", [l]): d.line(at(q.coords), fill=v, width=max(1, int(w * M)), joint="curve")
    roads = [(r["p"], r["w"], "oneway" in r, 2 if r["w"] > 8 else 1) for r in D["roads"]] + [(c["p"], c["w"], "oneway" in c, 1) for c in D["centres"].values()]
    for p, w, one, _ in roads:
        l = LineString(G._curve([(*q[:2], 1) for q in p] + [(*p[-1][:2], 1)])[:-1]) if len(p) > 2 else LineString([q[:2] for q in p])
        lanes = 4 if w > 12 else 2 if (not one or w > 7.5) else 1
        for i in range(lanes):
            c = (i + 0.5) * w / lanes - w / 2
            if lanes == 2 and w < 6.5: c *= 0.62          # on a narrow road people drive in the middle
            for s in (-0.78, 0.78): draw(t, l.offset_curve(c + s), 0.34, 230)
            draw(o, l.offset_curve(c), 0.30, 150)
    x, z, R = P.ROTUNDA          # round the rotunda
    for r in (R + 2.2, R + 3.8, R + 5.2, R + 6.7): draw(t, LineString([(x + r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 90)]), 0.5, 170)
    rnd = np.random.default_rng(5)
    for x, z, a, w in D["bays"]:
        a = math.radians(a); u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)); T = lambda s, q: (x + u[0] * s + v[0] * q, z + u[1] * s + v[1] * q); k = rnd.uniform(0.4, 1.0)
        for q in (-0.72, 0.72): draw(t, LineString([T(-3.0, q), T(1.9, q)]), 0.24, int(150 * k))
        draw(o, LineString([T(0.6, 0.0), T(1.5, rnd.uniform(-0.25, 0.25))]), rnd.uniform(0.3, 0.6), int(255 * k))
    a = np.maximum(smooth(np.asarray(track), 0.16), 0.8 * smooth(np.asarray(drip), 0.16)) / 255
    wide = smooth(np.asarray(track), 0.9) / 255          # the whole lane is darker than the rest of the road
    n = smooth(rnd.standard_normal((N, N)), 1.6); n /= n.std()          # nobody drives in the same place all along
    return np.clip(a * np.clip(0.85 + 0.35 * n, 0.15, 1.3) + wide * 0.7, 0, 1) * smooth(hard, 0.05)


def mends():
    """Rims of repairs in the road: crumbled and full of sand, so that their outline is lost here and there."""
    im = Image.new("L", (N, N), 255); d = ImageDraw.Draw(im)
    for g, _, sealed, _ in G.patches():
        if sealed: d.line(at(g.exterior.coords), fill=0, width=1)
    return 0.86 * np.clip(1 - ndimage.distance_transform_edt(np.asarray(im)) / M / 0.7, 0, 1)


def edges(hard_shapes, tone_groups, patches):
    """Distance to the nearest place where one kind of ground ends, walls and kerbs included."""
    label = np.zeros((N, N), np.uint8)
    for i, g in enumerate(tone_groups, 1): label[fill(g)] = i
    bare = fill(patches) & ~hard_shapes; label[bare] = len(tone_groups) + 1
    b = np.zeros((N, N), bool); dx = label[:, 1:] != label[:, :-1]; dz = label[1:] != label[:-1]; b[:, 1:] |= dx; b[:, :-1] |= dx; b[1:] |= dz; b[:-1] |= dz
    return np.clip(1 - ndimage.distance_transform_edt(~b) / M / REACH, 0, 1)


def trunks():
    """Bare earth or damp dirt round the foot of every tree, as at the edge of a surface."""
    s = np.zeros((SIDE, SIDE), np.float32); k = M / UP; zz, xx = np.mgrid[0:SIDE, 0:SIDE]; R = int(REACH * k) + 3
    for kind, places in CAMPUS["instances"].items():
        name = kind.split("-")[0]
        if name not in TREES: continue
        for q in places:
            c, e = (q[0] - X0) * SX / UP, (q[2] - Z0) * SZ / UP; a, b = int(c) - R, int(e) - R
            if a < 0 or b < 0 or a + 2 * R >= SIDE or b + 2 * R >= SIDE: continue
            w = (slice(b, b + 2 * R), slice(a, a + 2 * R)); s[w] = np.maximum(s[w], np.clip(1 - (np.hypot(xx[w] + 0.5 - c, zz[w] + 0.5 - e) / k - 0.09 * TREES[name][0] * q[4]) / 1.3, 0, 1))
    return s


def litter():
    s = np.zeros((SIDE, SIDE), np.float32); k = M / UP; zz, xx = np.mgrid[0:SIDE, 0:SIDE]
    for kind, places in CAMPUS["instances"].items():
        T = TREES.get(kind.split("-")[0])
        if not T: continue
        for q in places:
            x, z, size = q[0], q[2], q[4]; r = T[0] * size * 1.15; c, e = (x - X0) * SX / UP, (z - Z0) * SZ / UP; R = int(r * k * 1.5) + 2; a, b = int(c) - R, int(e) - R
            if a < 0 or b < 0 or a + 2 * R >= SIDE or b + 2 * R >= SIDE: continue
            w = (slice(b, b + 2 * R), slice(a, a + 2 * R)); d = np.hypot((xx[w] - c), (zz[w] - e)) / k / r; f = T[1] * np.clip((1.35 - d) / 0.75, 0, 1); s[w] = 1 - (1 - s[w]) * (1 - f)
    return s


def main(out):
    A = G.areas(); C = G.buildings(); cut = lambda q: q.difference(C)
    asphalt = ("lane_dark", "asphalt", "asphalt_new", "asphalt_gravel"); paver = ("paver", "paver_walk", "paver_pale", "brickpave")
    hard = [cut(a["g"]) for a in A if a["m"] not in G.SOFT and a["h"] == 0]; walk = [cut(a["g"]) for a in A if a["m"] not in G.SOFT and a["h"] > 0]
    pick = lambda f: [cut(a["g"]) for a in A if a["h"] == 0 and a["m"] not in G.SOFT and f(a["m"])]
    groups = [pick(lambda m: m not in asphalt and m not in paver), pick(lambda m: m in asphalt), pick(lambda m: m in paver), walk, [cut(a["g"]) for a in A if a["m"] in ("grass", "field", "wild", "verge")], [cut(a["g"]) for a in A if a["m"] in ("soil", "dirt")]]
    H = fill(hard + walk); bare = [g for g, m, _, _ in G.patches() if m in ("g_field_dry", "g_grass_worn", "g_dust", "g_verge", "g_wild", "g_soil") or m.startswith("g_dirt")]
    # two roads of another age meet in a line of sand as well, a weaker one: nothing grows or rots there
    meet = [pick(lambda m, k=k: m == k) for k in sorted({a["m"] for a in A if a["h"] == 0 and a["m"] not in G.SOFT})]; seams = 0.84 * edges(H, meet, [])
    small = lambda a: a.reshape(SIDE, UP, SIDE, UP).mean((1, 3))
    rgb = np.stack([small(tyres(fill(hard))), np.maximum.reduce([small(edges(H, groups, bare)), small(mends()), small(seams), trunks()]), litter()], 2) * (1 - small(fill([C]).astype(np.float32)))[..., None]          # nothing falls indoors
    if "--png" in sys.argv: Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out + ".png")
    Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out, quality=90, method=6, use_sharp_yuv=True); print(out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "public", "light", "wear.webp"))

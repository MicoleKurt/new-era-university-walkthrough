"""NEU Library, the former INC library turned over to the university in 2024.

Measured in two photographs of the north-west corner and the long west side, whose cameras were solved together with the satellite plan; the
cladding panels come out at 1.20 m, which confirms the scale. The letters stand on the west side at its north end. The pavement climbs 1.6 m
from the north-west to the south-west corner: heights in here count from the pavement at the north-west corner, and all walls go down to it.
"""
import math
import random

import look
import numpy as np
import shapely
import site_plan as P
from b_management import fitted
from b_professional import bar, panes
from kit import Face
from parts import UV, col, picture, rail, slope, wall_with_openings
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import LineString, Polygon

R = random.Random(2024)
for _n, _f, _c, _o in (
    ("lib_panel", "metal", "#c9c8cc", dict(dirt=0.15, streak=0.15)), ("lib_panel_b", "metal", "#c2c1c6", dict(dirt=0.18, streak=0.18)), ("lib_panel_c", "metal", "#d0cfd2", dict(dirt=0.12, streak=0.12)), ("lib_spot", "light", "#d9d6cc", dict(power=0.1)), ("lib_navy", "metal", "#3c4590", dict(dirt=0.40, streak=0.70)), ("lib_soffit", "metal", "#10173a", dict(dirt=0.15, streak=0.0)), ("lib_plinth", "smooth", "#404457", dict(dirt=1.0, streak=0.5)),
    ("lib_joint", "metal", "#7d7f86", dict(dirt=0.2)), ("lib_navy_joint", "metal", "#2a3068", dict(dirt=0.2)), ("lib_beige", "metal", "#b4ada5", dict(dirt=0.20, streak=0.20)), ("lib_mirror", "mirror", "#97a5a8", {}), ("lib_glass", "glass", "#0c1516", {}), ("lib_glass2", "glass", "#15262a", {}),
    ("lib_frame", "metal", "#c4c7ca", dict(dirt=0.2)), ("lib_dark", "metal", "#1a1c20", {}), ("lib_green", "plastic", "#176560", dict(dirt=0.2)), ("lib_white", "plastic", "#c9d0d8", dict(dirt=0.2)), ("lib_red", "plastic", "#e0131b", dict(dirt=0.05, rough=(0.55, 0.75))),
    ("lib_clear", "clear", "#dfe9e8", {}), ("lib_frost", "plastic", "#dfe2e3", dict(dirt=0.15)), ("lib_letter", "metal", "#e4e4e4", dict(dirt=0.25, streak=0.3)), ("lib_roof", "seam", "#50836f", dict(pitch=0.32, dirt=0.35)), ("lib_teal", "metal", "#2c8784", dict(dirt=0.4)), ("lib_step", "slab", "#aaa59b", dict(dirt=0.5)), ("lib_floor", "tile", "#b3ada4", dict(dirt=0.3)),
    ("lib_rail", "steel", "#c6c9cb", {}), ("lib_cream", "smooth", "#cdbf9f", dict(dirt=0.25, streak=0.22)), ("lib_inside", "smooth", "#d6d0c0", dict(dirt=0.2, streak=0.0)), ("lib_yellow", "plastic", "#d9b21c", dict(dirt=0.4)), ("lib_brass", "metal", "#4b2a22", dict(dirt=0.4)),
): look.define(_n, _f, _c, **_o)

XW, XE, ZN, ZS = 84.0, 124.5, 37.0, 69.3                       # outer faces
SOFFIT, BAND, TOP, OUT = 8.76, (8.95, 10.75), 14.55, 0.62      # navy band all round, parapet
FLOOR, SILL, HEAD, LEDGE, UPPER = 1.42, 1.85, 3.70, (5.08, 5.50), (5.72, 7.67)
RECESS, FRONT, RISE = 0.78, 0.15, 1.6 / 32.3                   # windows and columns behind the face, slope of the pavement
OPEN = True                                                   # lets visitors in: brings the hall of b_library_in.py; False closes the doors behind a picture of the lobby
SLOTS = ((1.30, 2.20, 6.33, "lib_green"), (3.70, 4.55, 5.17, "lib_white"), (6.05, 6.88, 3.97, "lib_red"))


def _lobby():
    """Entrance hall behind the doors: dark by day, a few warm lights, an ochre panel in the middle."""
    r = random.Random(11); w, h = 1536, 400; im = Image.new("RGB", (w, h), (20, 19, 17)); d = ImageDraw.Draw(im); d.rectangle([0, 70, w, 310], fill=(38, 34, 28)); d.rectangle([0, 310, w, h], fill=(52, 48, 42))
    for i in range(12): x = 60 + i * 126 + r.uniform(-20, 20); y = r.uniform(24, 62); d.ellipse([x, y, x + 26, y + 9], fill=(214, 186, 132))
    for i in range(16): x = r.uniform(0, w); l = r.uniform(30, 110); g = r.randint(20, 58); d.rectangle([x, r.uniform(140, 220), x + l, 326], fill=(g + 8, g + 3, g - 4))
    d.rectangle([700, 60, 840, 330], fill=(122, 90, 36)); return picture("lib_lobby", im.filter(ImageFilter.GaussianBlur(3)))


def _zone():
    """The sign on the pavement. Its last line cannot be read in the photograph, so it stays a blur here too."""
    im = Image.new("RGB", (512, 512), "#eceeee"); d = ImageDraw.Draw(im); d.rectangle([10, 10, 502, 340], fill="#1d5688"); from PIL import ImageFont
    f = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", 108)
    for t, y in (("LIBRARY", 102), ("ZONE", 246)): d.text((256, y), t, font=f, fill="#f4f6f7", anchor="mm")
    b = Image.new("RGB", (512, 512), "#eceeee"); q = ImageDraw.Draw(b); r = random.Random(1); [q.rectangle([84 + i * 32 + (14 if i > 6 else 0), 392 + r.randint(0, 6), 84 + i * 32 + 20 + (14 if i > 6 else 0), 446 - r.randint(0, 6)], fill="#5c7088") for i in range(10)]
    im.paste(b.filter(ImageFilter.GaussianBlur(9)).crop((20, 352, 492, 496)), (20, 352)); return picture("lib_zone", im)


def _board():
    """White notice board behind the doors. Its writing cannot be read in the photograph and is only hinted at."""
    im = Image.new("RGB", (768, 384), "#e9ebec"); d = ImageDraw.Draw(im); r = random.Random(8)
    for x0 in (56, 416):
        for i in range(12):
            x, e = x0, x0 + r.randint(170, 290)
            while x < e: w = r.randint(8, 34); d.rectangle([x, 48 + 25 * i, min(e, x + w), 54 + 25 * i], fill="#5a6684" if i == 0 else "#82888f"); x += w + r.randint(5, 9)
    return picture("lib_board", im.filter(ImageFilter.GaussianBlur(2.2)))


def _band():
    """Eight panels of the navy band: every sheet has faded differently, lime and soot run down from the joints of the parapet (lib_fact45, lib_4)."""
    n, a, h = 8, 160, 240; r = random.Random(77); im = Image.new("RGB", (n * a, h)); d = ImageDraw.Draw(im)
    for i in range(n): f = r.uniform(0.92, 1.08); d.rectangle([i * a, 0, i * a + a, h], fill=tuple(int(c * f) for c in (66, 63, 116)))
    run = Image.new("RGBA", im.size, (0, 0, 0, 0)); q = ImageDraw.Draw(run)
    for _ in range(95):
        x, w, l = r.uniform(0, n * a), r.uniform(2, 11), h * r.uniform(0.35, 1.05); pale = r.random() < 0.62; top = r.randint(24, 74)
        for k in range(24): q.rectangle([x, l * k / 24, x + w, l * (k + 1) / 24], fill=(*((158, 162, 182) if pale else (30, 32, 48)), int(top * (1 - k / 24) ** 0.7)))
    im.paste(run, (0, 0), run.split()[3]); return picture("lib_band", im.filter(ImageFilter.GaussianBlur(1.4)))


def surfaces():
    look.define("lib_band", "image", image=_band(), roughness=0.45)
    look.define("lib_board", "image", image=_board(), roughness=0.35); look.define("lib_lobby", "image", image=_lobby(), roughness=0.05); look.define("lib_zone", "image", image=_zone(), roughness=0.4)


def joints(K, F, shape, us, vs, mat="lib_joint", w=0.005, d=0.003):
    """Open joints between cladding panels: thin dark lines cut to the outline of a face."""
    x0, y0, x1, y1 = shape.bounds
    for l in [LineString([(u, y0 - 1), (u, y1 + 1)]) for u in us] + [LineString([(x0 - 1, v), (x1 + 1, v)]) for v in vs]:
        q = l.buffer(w, cap_style=2).intersection(shape)
        for g in getattr(q, "geoms", [q]):
            if isinstance(g, Polygon) and g.area > 1e-4: F.poly(mat, list(g.exterior.coords)[:-1], d)


GRID = [0.54 + 1.2 * k for k in range(7)]


def sheets(K, F, shape, us, vs, d=0.0):
    """Cladding sheets of a face one by one, because no two of them have kept the same tone."""
    x0, y0, x1, y1 = shape.bounds; X, Y = ([a, *[c for c in q if a < c < b], b] for a, q, b in ((x0, us, x1), (y0, vs, y1)))
    for a, b in zip(X, X[1:]):
        for c, e in zip(Y, Y[1:]):
            g = shape.intersection(Polygon([(a, c), (b, c), (b, e), (a, e)])); mat = R.choice(("lib_panel", "lib_panel", "lib_panel_b", "lib_panel_c"))
            for p in getattr(g, "geoms", [g]):
                if not isinstance(p, Polygon) or p.area < 1e-4: continue
                for t in [p] if p.convex_hull.area - p.area < 1e-6 else shapely.constrained_delaunay_triangles(p).geoms: F.poly(mat, list(t.exterior.coords)[:-1], d)


def mass(K, F, L, foot, top, left, ground, slots=()):
    """Leaning corner mass: upright at the corner of the building, its inner edge sloping from a wide foot to a narrow head."""
    m = lambda s: s if left else L - s; y0 = -0.25; at = lambda v: foot + (top - foot) * v / SOFFIT; columns = [m(1.1 + 1.2 * k) for k in range(8)] if foot > 8 else [m(1.0 + 0.95 * k) for k in range(7)]
    K.poly("lib_panel", [F.p(m(at(y0)), y0, 0), F.p(m(top), SOFFIT, 0), F.p(m(top), SOFFIT, -RECESS), F.p(m(at(y0)), y0, -RECESS)], tuple(c * (1 if left else -1) for c in (F.u[0], 0.45 * (1 if left else -1), F.u[1])))
    shape = Polygon([(m(s), v) for s, v in ((0, y0), (at(y0), y0), (top, SOFFIT), (0, SOFFIT))])
    for a, b, h, mat in slots:
        u0, u1 = sorted((m(a), m(b))); shape = shape.difference(Polygon([(u0, y0), (u1, y0), (u1, h), (u0, h)])); D = 0.38; F.quad(mat, u0 - 0.02, u1 + 0.02, y0, h + 0.02, -D)
        for w, s in ((u0 - 0.004, 1), (u1 + 0.004, -1)): K.poly("lib_panel", [F.p(w, y0, -D), F.p(w, h + 0.02, -D), F.p(w, h + 0.02, 0), F.p(w, y0, 0)], (s * F.u[0], 0, s * F.u[1]))
        K.poly("lib_dark", [F.p(u0, h, -D), F.p(u1, h, -D), F.p(u1, h, 0), F.p(u0, h, 0)], (0, -1, 0)); g = ground(u0) + 0.32; bar(K, F, "lib_dark", u0, u1, y0, g, -D, -0.02, "fu"); bar(K, F, "lib_dark", u0, u1, h - 0.10, h, -D, -D + 0.05, "fd")
    for t in shapely.constrained_delaunay_triangles(shape).geoms: F.poly("lib_joint", list(t.exterior.coords)[:-1], -0.02)        # behind the sheets, so that no sky shows through a hair between them
    sheets(K, F, shape, sorted(columns), GRID); grp, K.group = K.group, "library_d"; joints(K, F, shape, columns, GRID); K.group = grp
    # painted plinth that follows the pavement
    s = 0.0
    for a, b in [(q[0], q[1]) for q in slots] + [(at(0.2), None)]:
        if a - s > 0.05:
            u0, u1 = sorted((m(s), m(a))); g0, g1 = ground(u0), ground(u1); K.poly("lib_plinth", [F.p(u0, g0 - 0.35, 0.015), F.p(u1, g1 - 0.35, 0.015), F.p(u1, g1 + 0.37, 0.015), F.p(u0, g0 + 0.37, 0.015)], (F.n[0], 0, F.n[1])); K.poly("lib_plinth", [F.p(u0, g0 + 0.37, 0.0), F.p(u1, g1 + 0.37, 0.0), F.p(u1, g1 + 0.37, 0.015), F.p(u0, g0 + 0.37, 0.015)], (0, 1, 0))
        s = b


def bay(K, F, u0, u1, ground, hide=(0.0, 0.0), floors=(True, True), v=(SILL, HEAD)):
    """Between two columns: glass over a ledge over glass, on a plane set back behind the face and as wide as the bay, so that the columns
    show again in the panes. `hide` trims the ends that lie behind a leaning mass, `floors` tells which storeys have a window."""
    d = -RECESS; a, b = u0 + hide[0], u1 - hide[1]; v0, v1 = UPPER; n = max(2, round((b - a) / 1.12)); us = [a + (b - a) * i / n for i in range(n + 1)]
    if floors[1]:
        F.quad("lib_beige", a, b, LEDGE[1] - 0.02, v0, d); F.quad("lib_beige", u0, u1, v1, SOFFIT, d); bar(K, F, "lib_dark", a, b, v1 - 0.01, v1 + 0.07, d, d + 0.05, "fd")
        panes(K, F, us, [v0, (v0 + v1) / 2, v1], d + 0.03, "lib_mirror", "lib_frame", 0.03, 0.02, 0.05, 0.004)
    else: F.quad("lib_panel", a, b, LEDGE[1] - 0.02, SOFFIT, d)
    if floors[0] is None: F.quad("lib_beige", a, b, HEAD, LEDGE[0] + 0.02, d); return               # the entrance fills the rest
    if floors[0]:
        F.quad("lib_beige", a, b, v[1], LEDGE[0] + 0.02, d); F.quad("lib_panel", a, b, -0.25, v[0], d); bar(K, F, "lib_dark", a, b, v[1] - 0.01, v[1] + 0.07, d, d + 0.05, "fd")
        panes(K, F, us, [v[0], v[1]], d + 0.03, ["lib_glass", "lib_glass2"], "lib_frame", 0.04, 0.02, 0.05, 0.004)
    else: F.quad("lib_panel", a, b, -0.25, LEDGE[0] + 0.02, d)
    g0, g1 = ground(a), ground(b); K.poly("lib_plinth", [F.p(a, g0 - 0.3, d + 0.015), F.p(b, g1 - 0.3, d + 0.015), F.p(b, g1 + 0.37, d + 0.015), F.p(a, g0 + 0.37, d + 0.015)], (F.n[0], 0, F.n[1]))


def side(K, F, L, foot, top, columns, w, ground, slots=(), entrance=None, masses=(True, True), blank=(), v=(SILL, HEAD)):
    """One elevation: a leaning mass or a plain pier at each end, columns, bays, ledge, soffit, navy band and parapet. `entrance` is the bay
    with the doors, `blank` maps bays to the storeys that have a window (lower, upper)."""
    K.group = "library"; P1 = 1.10; e = foot + (top - foot) * UPPER[1] / SOFFIT - 0.05 - top; s0 = lambda y: foot + (top - foot) * y / SOFFIT
    for left, there in ((True, masses[0]), (False, masses[1])):
        if there: mass(K, F, L, foot, top, left, ground, slots if left else ())
    piers = [(u - w / 2, u + w / 2, "flr") for u in columns] + ([] if masses[0] else [(FRONT, P1, "fr")]) + ([] if masses[1] else [(L - P1, L - FRONT, "fl")])
    ends = [top if masses[0] else P1] + [c for u in columns for c in (u - w / 2, u + w / 2)] + [L - top if masses[1] else L - P1]; m = len(ends) - 2
    for i in range(0, len(ends), 2): bay(K, F, ends[i], ends[i + 1], ground, (e if i == 0 and masses[0] else 0, e if i == m and masses[1] else 0), (None, True) if entrance == i // 2 else dict(blank).get(i // 2, (True, True)), v)
    for a, b, q in piers:
        bar(K, F, "lib_panel", a, b, -0.25, SOFFIT, -RECESS, -FRONT, q); g = ground((a + b) / 2); bar(K, F, "lib_plinth", a - (0.012 if "l" in q else 0), b + (0.012 if "r" in q else 0), -0.3, g + 0.37, -RECESS, -FRONT + 0.012, q + "u"); c, d = F.p(a, 0, -RECESS), F.p(b, 3, -FRONT); col(K, c[0], d[0], 0, 6, c[2], d[2])
    l0, l1 = s0(LEDGE[0]) if masses[0] else 0.05, L - s0(LEDGE[0]) if masses[1] else L - 0.05
    for a, b in ([(l0, l1)] if entrance is None else [(l0, columns[entrance - 1] - w / 2), (columns[entrance] + w / 2, l1)]): bar(K, F, "lib_navy", a, b, *LEDGE, -RECESS, -0.05, "fud")
    a, b = top if masses[0] else 0, L - top if masses[1] else L; a1, b1 = a if masses[0] else RECESS, b if masses[1] else L - RECESS
    K.poly("lib_soffit", [F.p(a1, SOFFIT, -RECESS), F.p(b1, SOFFIT, -RECESS), F.p(b, SOFFIT, 0), F.p(a, SOFFIT, 0)], (0, -1, 0))
    K.poly("lib_soffit", [F.p(0, SOFFIT, 0), F.p(L, SOFFIT, 0), F.p(L + OUT, BAND[0], OUT), F.p(-OUT, BAND[0], OUT)], (0, -1, 0)); n = round((L + 2 * OUT) / 9.6); [F.quad("lib_band", -OUT + (L + 2 * OUT) * i / n, -OUT + (L + 2 * OUT) * (i + 1) / n, *BAND, OUT, UV) for i in range(n)]; K.poly("lib_navy", [F.p(0, BAND[1], 0), F.p(L, BAND[1], 0), F.p(L + OUT, BAND[1], OUT), F.p(-OUT, BAND[1], OUT)], (0, 1, 0))
    sheets(K, F, Polygon([(0, BAND[1]), (L, BAND[1]), (L, TOP), (0, TOP)]), [1.1 + 1.2 * k for k in range(int(L / 1.2))], [11.37, 12.57, 13.77]); t = 0.25; K.poly("lib_panel", [F.p(0, TOP, 0), F.p(L, TOP, 0), F.p(L - t, TOP, -t), F.p(t, TOP, -t)], (0, 1, 0)); K.poly("lib_teal", [F.p(t, 12.1, -t), F.p(L - t, 12.1, -t), F.p(L - t, TOP, -t), F.p(t, TOP, -t)], (-F.n[0], 0, -F.n[1]))
    K.group = "library_d"; joints(K, F, Polygon([(0, BAND[1]), (L, BAND[1]), (L, TOP), (0, TOP)]), [1.1 + 1.2 * k for k in range(int(L / 1.2))], [11.37, 12.57, 13.77]); joints(K, F, Polygon([(-OUT, BAND[0]), (L + OUT, BAND[0]), (L + OUT, BAND[1]), (-OUT, BAND[1])]), [0.5 + 1.2 * k for k in range(int(L / 1.2) + 1)], [], "lib_navy_joint", 0.008, OUT + 0.003)
    for a, b, q in piers: joints(K, F, Polygon([(a, 0), (b, 0), (b, SOFFIT), (a, SOFFIT)]), [], GRID, d=-FRONT + 0.003)
    for i, f in dict(blank).items():                                        # panel joints of the blank walls
        a, b = ends[2 * i], ends[2 * i + 1]
        for ok, y0, y1 in ((f[0], 0, LEDGE[0]), (f[1], LEDGE[1], SOFFIT)): ok or joints(K, F, Polygon([(a, y0), (b, y0), (b, y1), (a, y1)]), [a + 1.2 * k for k in range(1, int((b - a) / 1.2) + 1)], GRID, d=-RECESS + 0.003)
    K.group = "library"


def entrance(K, F, ground):
    """Canopy, glass doors with the pale panel between them, landing, three low steps, ramp and railings on the west side."""
    a, b, d = 11.0 - 0.6, 21.3 + 0.6, 2.35; lo, hi = 4.80, 5.24; K.group = "library"
    q = lambda u, v, w: F.p(u, v, w); f = -FRONT
    K.poly("lib_navy", [q(a, LEDGE[1], f), q(b, LEDGE[1], f), q(b, LEDGE[1], d), q(a, LEDGE[1], d)], (0, 1, 0)); K.poly("lib_navy", [q(a, hi, d), q(b, hi, d), q(b, LEDGE[1], d), q(a, LEDGE[1], d)], (F.n[0], 0, F.n[1])); K.poly("lib_soffit", [q(a, lo, f), q(b, lo, f), q(b, hi, d), q(a, hi, d)], (0, -1, 0))
    for u, s in ((a, -1), (b, 1)): K.poly("lib_navy", [q(u, lo, f), q(u, hi, d), q(u, LEDGE[1], d), q(u, LEDGE[1], f)], (s * F.u[0], 0, s * F.u[1]))
    K.poly("lib_soffit", [q(11.58, LEDGE[0], -RECESS), q(20.72, LEDGE[0], -RECESS), q(20.72, lo, f), q(11.58, lo, f)], (0, -1, 0))
    for i in range(5): u = 12.2 + i * 1.98; c = 1.05; v = lo + (hi - lo) * (c - f) / (d - f) - 0.006; K.poly("lib_spot", [q(u + 0.09 * math.cos(t), v, c + 0.09 * math.sin(t)) for t in [math.pi * k / 6 for k in range(12)]], (0, -1, 0))
    if OPEN:
        # doors: dark frames, a translucent panel between the two groups (white by day, lit from inside in the evening), a notice board
        u0, u1, e = 11.58, 20.72, -RECESS - 0.10; F.quad("lib_panel", u0, u1, -0.25, FLOOR, -RECESS); us = [u0 + (15.35 - u0) * i / 4 for i in range(5)], [16.95 + (u1 - 16.95) * i / 4 for i in range(5)]; F.quad("lib_frost", 15.35, 16.95, FLOOR, HEAD, -RECESS); bar(K, F, "lib_frame", 12.45, 14.0, 1.52, 2.36, -RECESS + 0.10, -RECESS + 0.125, "fudlr"); F.quad("lib_board", 12.48, 13.97, 1.55, 2.33, -RECESS + 0.127, UV)
        for i, g in enumerate(us):                         # clear panes; the middle pair straight ahead of the steps stands open, the notice board leans on the other one
            for k, (x, y) in enumerate(zip(g, g[1:])):
                for v0, v1 in ((FLOOR, 3.12), (3.12, HEAD)):
                    if (i, k) in ((1, 1), (1, 2)) and v0 == FLOOR: continue
                    F.quad("lib_clear", x, y, v0, v1, e)
        for x, s in ((us[1][1], 1), (us[1][3], -1)):       # open leaves, swung into the hall
            w = 0.90; K.poly("lib_clear", [q(x + s * 0.03, FLOOR + 0.02, e - 0.05), q(x + s * 0.03, FLOOR + 0.02, e - w), q(x + s * 0.03, 3.08, e - w), q(x + s * 0.03, 3.08, e - 0.05)], (s * F.u[0], 0, s * F.u[1]))
            for d0, d1, v0, v1 in ((e - 0.10, e - 0.04, FLOOR + 0.02, 3.08), (e - w, e - w + 0.06, FLOOR + 0.02, 3.08), (e - w + 0.06, e - 0.10, FLOOR + 0.02, FLOOR + 0.12), (e - w + 0.06, e - 0.10, 3.02, 3.08)): bar(K, F, "lib_dark", x + s * 0.03 - 0.02, x + s * 0.03 + 0.02, v0, v1, d0, d1, "fbudlr")
            K.tube("lib_rail", q(x + s * 0.08, 2.1, e - w + 0.12), q(x + s * 0.08, 2.9, e - w + 0.12), 0.016)
            for x in g: bar(K, F, "lib_dark", max(g[0], x - 0.035), min(g[-1], x + 0.035), 3.12 if x == us[1][2] else FLOOR, HEAD, e, -RECESS + 0.02, "fblr")
            for v in (FLOOR + 0.05, 3.12, HEAD - 0.04): [bar(K, F, "lib_dark", p0, p1, v - 0.04, v + 0.04, e, -RECESS + 0.014, "fbud") for p0, p1 in (((g[0], g[1]), (g[3], g[4])) if g is us[1] and v < 2 else ((g[0], g[-1]),))]
            for s in (-0.10, 0.10) if g is us[0] else (): K.tube("lib_rail", q(g[2] + s, 2.1, -RECESS + 0.08), q(g[2] + s, 2.9, -RECESS + 0.08), 0.016)
    else:
        # doors: dark frames, a translucent panel between the two groups (white by day, lit from inside in the evening), a notice board
        u0, u1, e = 11.58, 20.72, -RECESS - 0.10; F.quad("lib_panel", u0, u1, -0.25, FLOOR, -RECESS); us = [u0 + (15.35 - u0) * i / 4 for i in range(5)], [16.95 + (u1 - 16.95) * i / 4 for i in range(5)]; F.quad("lib_frost", 15.35, 16.95, FLOOR, HEAD, -RECESS); t = lambda u: (u - u0) / (u1 - u0); bar(K, F, "lib_frame", 17.60, 19.15, 1.52, 2.36, -RECESS + 0.10, -RECESS + 0.125, "fudlr"); F.quad("lib_board", 17.63, 19.12, 1.55, 2.33, -RECESS + 0.127, UV)
        for g in us:
            for x, y in zip(g, g[1:]):
                for v0, v1 in ((FLOOR, 3.12), (3.12, HEAD)): K.poly("lib_lobby", [q(x, v0, e), q(y, v0, e), q(y, v1, e), q(x, v1, e)], (F.n[0], 0, F.n[1]), [(t(x), (v0 - FLOOR) / 2.3), (t(y), (v0 - FLOOR) / 2.3), (t(y), (v1 - FLOOR) / 2.3), (t(x), (v1 - FLOOR) / 2.3)])
            for x in g: bar(K, F, "lib_dark", max(g[0], x - 0.035), min(g[-1], x + 0.035), FLOOR, HEAD, e, -RECESS + 0.02)
            for v in (FLOOR + 0.05, 3.12, HEAD - 0.04): bar(K, F, "lib_dark", g[0], g[-1], v - 0.04, v + 0.04, e, -RECESS + 0.014, "fud")
            for s in (-0.10, 0.10): K.tube("lib_rail", q(g[2] + s, 2.1, -RECESS + 0.08), q(g[2] + s, 2.9, -RECESS + 0.08), 0.016)
    # landing and steps down to the pavement, ramp along the wall
    r0, s0, s1 = 10.6, 15.2, 21.6; w = 0.80; K.poly("lib_floor", [q(s0, FLOOR, -RECESS), q(20.72, FLOOR, -RECESS), q(20.72, FLOOR, f), q(s0, FLOOR, f)], (0, 1, 0)); K.poly("lib_floor", [q(s0, FLOOR, f), q(s1, FLOOR, f), q(s1, FLOOR, w), q(s0, FLOOR, w)], (0, 1, 0))
    for i in range(3):
        v, g = FLOOR - 0.16 * (i + 1), w + 0.32 * i; low = v if i < 2 else -0.2; F.quad("lib_step", s0, s1, low, v + 0.16, g); bar(K, F, "lib_step", s0, s1, v + 0.12, v + 0.165, g - 0.03, g + 0.02, "fud")
        if i < 2: K.poly("lib_step", [q(s0, v, g), q(s1, v, g), q(s1, v, g + 0.32), q(s0, v, g + 0.32)], (0, 1, 0))
    for u, s in ((s0, -1), (s1, 1)):
        for i in range(3): v, g = FLOOR - 0.16 * i, (f if i == 0 else w + 0.32 * (i - 1)); K.poly("lib_plinth", [q(u, -0.2, g), q(u, v, g), q(u, v, w + 0.32 * i), q(u, -0.2, w + 0.32 * i)], (s * F.u[0], 0, s * F.u[1]))
    y0 = ground(r0); K.poly("lib_step", [q(r0, y0, f), q(s0, FLOOR, f), q(s0, FLOOR, w), q(r0, y0, w)], (0, 1, 0)); K.poly("lib_plinth", [q(r0, -0.2, w), q(s0, -0.2, w), q(s0, FLOOR, w), q(r0, y0, w)], (F.n[0], 0, F.n[1])); K.poly("lib_step", [q(11.58, FLOOR, -RECESS), q(s0, FLOOR, -RECESS), q(s0, FLOOR, f), q(11.58, FLOOR, f)], (0, 1, 0)); K.poly("lib_plinth", [q(11.58, -0.2, f), q(s0, -0.2, f), q(s0, FLOOR, f), q(11.58, FLOOR, f)], (F.n[0], 0, F.n[1]))
    grp, K.group = K.group, "COL"; flat = lambda *p: K.poly("none", [q(*c) for c in p], (0, 1, 0)); OPEN and flat((11.58, FLOOR, -1.2), (20.72, FLOOR, -1.2), (20.72, FLOOR, -RECESS), (11.58, FLOOR, -RECESS)); flat((11.58, FLOOR, -RECESS), (s1, FLOOR, -RECESS), (s1, FLOOR, f), (11.58, FLOOR, f)); flat((s0, FLOOR, f), (s1, FLOOR, f), (s1, FLOOR, w), (s0, FLOOR, w)); flat((r0, y0, f), (s0, FLOOR, f), (s0, FLOOR, w), (r0, y0, w)); flat((s0, FLOOR, w), (s1, FLOOR, w), (s1, ground(s1), w + 0.98), (s0, ground(s0), w + 0.98)); K.group = "library_d"
    p = lambda u, v, c: tuple(q(u, v, c)); rail(K, "lib_rail", [p(r0 + 0.1, y0, w - 0.06), p(s0, FLOOR, w - 0.06)], 0.95, 0.022, 2, 1.2); rail(K, "lib_rail", [p(11.7, FLOOR, f + 0.05), p(s0 - 0.1, FLOOR, f + 0.05)], 0.95, 0.022, 2, 1.2); rail(K, "lib_rail", [p(s0 + 0.06, FLOOR, w), p(s0 + 0.06, ground(s0), w + 0.95)], 0.92, 0.022, 1, 1.0); rail(K, "lib_rail", [p(s1 - 0.06, FLOOR, f), p(s1 - 0.06, FLOOR, w), p(s1 - 0.06, ground(s1), w + 0.95)], 0.92, 0.022, 1, 1.0); K.group = "library"


def roof(K):
    """Shallow teal roof sunk behind the parapet, with the braces that hold the parapet up."""
    t, zc, r, e = 0.25, (ZN + ZS) / 2, 14.32, 12.35; a, b, c, d = XW + t, XE - t, ZN + t, ZS - t
    slope(K, "lib_roof", [(a, e, d), (b, e, d), (b, r, zc), (a, r, zc)]); slope(K, "lib_roof", [(b, e, c), (a, e, c), (a, r, zc), (b, r, zc)]); K.box("lib_teal", a, b, r - 0.02, r + 0.04, zc - 0.18, zc + 0.18, "yxX"); K.box("lib_white", 86.6, 88.6, 12.6, 15.5, 54.6, 58.2, "y"); K.group = "library_d"
    for x in (92.0, 99.7, 107.4, 115.2):
        for z, s in ((c, 1), (d, -1)):
            y = e + (r - e) * 4.0 / (zc - c)
            for i in range(5): K.tube("lib_frame", (x, y + 0.02, z + 4.0 * s), (x + (i - 2) * 1.25, TOP - 0.25, z + 0.03 * s), 0.028, 4)
    K.group = "library"


def small_things(K):
    """Letters, fire inlet, the sign on the pavement, the guard house by the hedge."""
    K.group = "library"
    with K.transform(lambda x, y, z: (XW - z, y, ZN + x)):        # drawn facing +z, turned to face the west
        fitted(K, "LIBRARY", "lib_letter", 1.35, 8.55, 11.66, 12.90, 0.02, 0.12, "sans"); fitted(K, "NEW ERA UNIVERSITY", "lib_letter", 1.15, 8.50, 13.35, 13.86, 0.02, 0.09, "sans")
    K.group = "library_d"
    for x in (86.55, 87.05): K.tube("lib_brass", (x, 0.97, ZN), (x, 0.97, ZN - 0.16), 0.055, 10); K.tube("lib_dark", (x, 0.97, ZN - 0.16), (x, 0.97, ZN - 0.24), 0.085, 10); K.poly("lib_dark", [(x + 0.085 * math.cos(t), 0.97 + 0.085 * math.sin(t), ZN - 0.24) for t in [math.pi * k / 5 for k in range(10)]], (0, 0, -1))
    g = 0.085; c, s = math.cos(math.radians(-18)), math.sin(math.radians(-18))
    with K.transform(lambda x, y, z: (82.05 + x * c - z * s, g + y, ZN + 4.5 + x * s + z * c)):       # LIBRARY ZONE
        K.box("lib_dark", -0.34, 0.02, 0.0, 0.17, -0.13, 0.13, "y"); K.box("lib_yellow", 0.02, 0.38, 0.0, 0.17, -0.13, 0.13, "y"); [K.cyl(m, (0.02, 0.0), 0.026, a, b, 8, caps=False) for m, a, b in (("lib_dark", 0.17, 0.62), ("lib_yellow", 0.62, 0.98), ("lib_dark", 0.98, 1.62))]
        K.box("lib_frame", -0.39, 0.39, 1.60, 2.38, -0.045, -0.028); F = Face(K, (0.38, 1.61, -0.047), "z"); F.quad("lib_zone", 0, 0.76, 0, 0.76, 0, UV)
    # guard house on the parking lot: thin walls, windows one looks through, navy roof slab (lib_1; its rear side is an estimate)
    K.group = "library"; x0, x1, z0, z1, h, t = 72.75, 75.40, 36.75, 41.20, 2.70, 0.14; v = (1.20, 2.16); m = z1 - z0
    for org, f, L, hh in (((x0, 0, z0), "x", m, [(0.18, 0.61, *v), (1.49, 2.62, *v)]), ((x1, 0, z1), "X", m, [(0.95, 1.85, 0.02, 2.16), (m - 0.95, m - 0.15, *v)]), ((x0, 0, z1), "Z", x1 - x0, [(0.8, 1.9, *v)]), ((x1, 0, z0), "z", x1 - x0, [(0.8, 1.9, *v)])):
        F = Face(K, org, f); wall_with_openings(K, F, "lib_cream", 0, L, -0.25, h, hh, t, "lib_cream"); I = Face(K, (org[0] - F.n[0] * t, 0, org[2] - F.n[1] * t), f)
        for a, b, c_, d_ in _solid(t, L - t, 0.05, h, hh): K.poly("lib_inside", [I.p(a, c_, 0), I.p(b, c_, 0), I.p(b, d_, 0), I.p(a, d_, 0)], (-F.n[0], 0, -F.n[1]))
        for a, b, c_, d_ in hh:
            if c_ < 1: continue
            for q in ((a, a + 0.05, c_, d_), (b - 0.05, b, c_, d_), (a + 0.05, b - 0.05, c_, c_ + 0.05), (a + 0.05, b - 0.05, d_ - 0.05, d_)) + ((((a + b) / 2 - 0.025, (a + b) / 2 + 0.025, c_ + 0.05, d_ - 0.05),) if b - a > 0.6 else ()): bar(K, F, "lib_frame", *q, -t + 0.02, -0.02)
            F.box("lib_frame", a - 0.05, b + 0.05, c_ - 0.05, c_, 0, 0.03)
    K.poly("lib_floor", [(x0 + t, 0.05, z0 + t), (x1 - t, 0.05, z0 + t), (x1 - t, 0.05, z1 - t), (x0 + t, 0.05, z1 - t)], (0, 1, 0)); K.poly("lib_inside", [(x0 + t, h - 0.01, z0 + t), (x1 - t, h - 0.01, z0 + t), (x1 - t, h - 0.01, z1 - t), (x0 + t, h - 0.01, z1 - t)], (0, -1, 0))
    K.box("lib_navy", x0 - 0.38, x1 + 0.38, h, h + 0.27, z0 - 0.28, z1 + 0.55, "", top="lib_joint"); K.box("lib_frame", x0 - 0.24, x0 - 0.14, 0, h, z0 - 0.17, z0 - 0.07, "yY"); col(K, x0, x1, 0, 2.6, z0, z1)
    for z in (39.05, 41.45): K.box("lib_spot", x0 - 0.30, x0 - 0.12, h - 0.03, h, z - 0.05, z + 0.05, "Y")


def _solid(u0, u1, v0, v1, holes):
    """Rectangles that cover a wall but not its openings."""
    us = sorted({u0, u1, *[min(max(q, u0), u1) for h in holes for q in h[:2]]}); vs = sorted({v0, v1, *[min(max(q, v0), v1) for h in holes for q in h[2:]]})
    return [(a, b, c, d) for a, b in zip(us, us[1:]) for c, d in zip(vs, vs[1:]) if not any(h[0] < (a + b) / 2 < h[1] and h[2] < (c + d) / 2 < h[3] for h in holes)]


def build(K, D):
    surfaces(); base = P.BUILDINGS["library"].get("base", P.LOW); L, M = ZS - ZN, XE - XW; up = lambda u: RISE * u
    grid = (92.4, 100.3, 108.1, 115.9); south = lambda u: float(np.interp(u, (0, 13, 20, 30, 41), (1.6, 2.1, 2.1, 2.35, 3.0)))     # column lines; pavement in the drone photo
    with K.transform(lambda x, y, z: (x, y + base, z)):
        W, N, E, S = Face(K, (XW, 0, ZN), "x"), Face(K, (XE, 0, ZN), "z"), Face(K, (XE, 0, ZS), "X"), Face(K, (XW, 0, ZS), "Z")
        side(K, W, L, 9.25, 4.95, (11.0, 21.3), 1.16, up, SLOTS, 1); entrance(K, W, up)
        side(K, N, M, 7.0, 2.35, [XE - x for x in grid[::-1]], 1.10, lambda u: 0.0, masses=(False, True))
        side(K, S, M, 7.0, 2.35, [x - XW for x in grid], 1.10, south, masses=(True, False), blank={4: (False, False)}, v=(2.35, 3.60))
        # the rear is hidden in every photograph: columns as in front, windows above, a plain wall with a steel door below
        side(K, E, L, 9.25, 4.95, (11.0, 21.3), 1.16, lambda u: 3.0 - 2.7 * u / L, masses=(False, False), blank={0: (False, True), 1: (False, True), 2: (False, True)})
        E.box("lib_plinth", 23.4, 25.3, -0.2, 3.25, -RECESS, -RECESS + 0.05, "yz"); E.quad("lib_navy", 23.5, 24.33, 0.9, 3.15, -RECESS + 0.055); E.quad("lib_navy", 24.37, 25.2, 0.9, 3.15, -RECESS + 0.055)
        roof(K); small_things(K)
        for x0, x1, z0, z1 in ((XW, XW + 0.9, ZN, ZN + 8.6), (XW, XW + 0.9, ZS - 8.6, ZS), (XW, XW + 6.4, ZN, ZN + 0.9), (XW, XW + 6.4, ZS - 0.9, ZS)): col(K, x0, x1, 0, 6, z0, z1)
    if OPEN: import b_library_in; b_library_in.rooms(K, base)          # brings its own walls for people
    else: col(K, XW + 0.8, XE - 0.8, 0, 6, ZN + 0.8, ZS - 0.8)

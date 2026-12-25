"""Lokal ng New Era University, the Iglesia ni Cristo chapel on campus, with its walled lot.

Built in the chapel's own frame: X to the right as seen from the street, Y up from the ground, Z towards the street, Z = 0 at the front of the
raking eave. place() turns that into the campus frame. The dimensions come from about 40 points followed through eight photographs, solved
together with the camera positions; the spacing of the wall pillars on the satellite picture gives the scale.
"""
import math

import bpy
import mapbox_earcut as earcut
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

import look
import parts
from kit import Face
from site_plan import BUILDINGS, ground

ORIGIN, TURN = (-183.85, 65.2), 8.4
PLAN = BUILDINGS["lokal"]
SLOPE, EX, EY = 0.8222, 5.509, 5.745           # raking eave: rise per metre and its lower end
ROOF = 9.50                                    # ridge of the metal roof, which lies 0.77 below the raking parapet
WALL, BAY, SIDE, REAR = -0.58, -0.50, 5.35, -22.45
FLOOR = 0.35                                   # landing in front of the door
TX, TZ = 7.255, -1.751                         # tower centres
FENCE = 10.48                                  # centre line of the front lot wall
PLANTER = (0.0, 5.95)
SHEDS = ((12.35, 0.40), (12.35, -5.30), (12.25, -14.35), (-12.35, 0.40), (-12.35, -5.30), (-12.30, -14.8), (-11.70, -20.6))     # shelters
SIDE_GATE = (-7.85, -12.75)                    # between these pillars of the west wall

for _n, _f, _c, _o in (
    ("lokal_tan", "stucco", "#c4a67a", dict(dirt=0.14, streak=0.12)), ("lokal_eave", "stucco", "#c6a878", dict(dirt=0.16, streak=0.14)), ("lokal_cream", "stucco", "#ddc29d", dict(dirt=0.14, streak=0.14)),
    ("lokal_band", "stucco", "#cfb18c", dict(dirt=0.14, streak=0.14)),
    ("lokal_spire", "stucco", "#d5ba98", dict(dirt=0.14, streak=0.16)), ("lokal_flute", "stucco", "#e2ceae", dict(dirt=0.12, streak=0.10)), ("lokal_white", "stucco", "#e8ddc4", dict(dirt=0.12, streak=0.12)), ("lokal_brown", "stucco", "#b38b5d", dict(dirt=0.12, streak=0.07)), ("lokal_joint", "plain", "#7d6243", dict(dirt=0.0)), ("lokal_crack", "plain", "#94805f", dict(dirt=0.0)),
    ("lokal_roof", "seam", "#eee0bf", dict(pitch=0.20, dirt=0.30)), ("lokal_sheeting", "metal", "#efd9a4", dict(rough=(0.68, 0.88), dirt=0.30, streak=0.25)), ("lokal_rib", "metal", "#d6bb85", dict(rough=(0.68, 0.88), dirt=0.2)), ("lokal_screw", "plain", "#94713c", dict(dirt=0.0)), ("lokal_board", "smooth", "#f1eee3", dict(dirt=0.04, streak=0.03)), ("lokal_bronze", "metal", "#cf8f2f", dict(rough=(0.22, 0.38), dirt=0.05)), ("lokal_door", "smooth", "#e9e8e1", dict(dirt=0.2, streak=0.1)),
    ("lokal_crazy", "crazy", "#87917b", dict(keep=0.25, m=0.95, relief=4.0)), ("lokal_path", "slab", "#cdb5a4", {}), ("lokal_ramp", "slab", "#bcafa2", {}), ("lokal_terra", "stucco", "#c9976c", {}), ("lokal_mat", "plain", "#595b61", dict(rough=(0.9, 1.0))), ("lokal_office", "seam", "#cbd2be", dict(pitch=0.30, dirt=0.35)), ("lokal_unit", "metal", "#e6e6e0", dict(dirt=0.4, streak=0.3)),
    ("lokal_hedge", "lawn", "#4c6b28", {}), ("lokal_lawn", "lawn", "#6c7c38", {}), ("lokal_iron", "metal", "#17181b", {}), ("lokal_lamp", "metal", "#363a43", {}), ("lokal_rail", "metal", "#3b3836", {}), ("lokal_steel", "metal", "#d9d8d3", {}), ("lokal_glass", "plastic", "#e8ebe6", {}),
    ("lokal_pane", "glass", "#2a2229", {}), ("lokal_floor", "slab", "#b3aca0", {}), ("lokal_pot", "plastic", "#0f7a45", {}), ("lokal_bench", "smooth", "#c9a78a", {}), ("lokal_sheet", "corrugated", "#e8ddc6", dict(dirt=0.4)), ("lokal_gate", "metal", "#59636f", dict(rust=0.12)),
):
    look.define(_n, _f, _c, **_o)


# ------------------------------------------------------------------ outlines in a wall plane, all closed counter-clockwise
def fillet(a, b, c, r, n=6):
    """The corner b between a and c, rounded with radius r."""
    a, b, c = (np.array(p, float) for p in (a, b, c)); u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u /= lu; v /= lv
    half = math.acos(np.clip(u @ v, -1, 1)) / 2; t = min(r / math.tan(half), 0.98 * lu, 0.98 * lv); r = t * math.tan(half)
    m = (u + v) / np.linalg.norm(u + v); o = b + m * r / math.sin(half); p, q = b + u * t - o, b + v * t - o
    a0 = math.atan2(p[1], p[0]); d = (math.atan2(q[1], q[0]) - a0 + math.pi) % (2 * math.pi) - math.pi
    return [(o[0] + r * math.cos(a0 + d * i / n), o[1] + r * math.sin(a0 + d * i / n)) for i in range(n + 1)]


def mirrored(right, tip=None):
    """Closes the right half of an outline, given from bottom to top."""
    return Polygon(right + ([tip] if tip else []) + [(-x, y) for x, y in reversed(right)])


def lancet(half, tip, spring, bottom=0.0, n=7):
    h = tip - spring; r = (h * h + half * half) / (2 * half); a = math.atan2(h, r - half)
    return mirrored([(half, bottom)] + [(half - r + r * math.cos(a * i / n), spring + r * math.sin(a * i / n)) for i in range(n)], (0, tip))


def tudor(half, tip, slope, r, bottom=0.0, n=4):
    """Pointed arch with straight upper sides that bend into the uprights, the shape used all over this building."""
    return mirrored([(half, bottom)] + fillet((half, bottom), (half, tip - slope * half), (0, tip), r, n), (0, tip))


def slot(half, top, bottom=0.0, n=5):
    return mirrored([(half, bottom)] + [(half * math.cos(math.pi / 2 * i / n), top - half + half * math.sin(math.pi / 2 * i / n)) for i in range(n)], (0, top))


def rake_y(x, t=0.0): return EY + SLOPE * (EX - x) - t


def under(t, xv, r, n=9):
    """Area below a line that runs t below the top of the raking eave and bends down into the upright xv."""
    return mirrored([(xv, 0.0)] + fillet((xv, 0), (xv, rake_y(xv, t)), (0, rake_y(0, t)), r, n), (0, rake_y(0, t)))


def panel(t, xv, r, xin, n=9):
    """The same on the right-hand side only, closed by the upright xin."""
    return Polygon([(xin, 0.0), (xv, 0.0)] + fillet((xv, 0), (xv, rake_y(xv, t)), (xin, rake_y(xin, t)), r, n) + [(xin, rake_y(xin, t))])


def move(s, dx, dy=0.0): return affinity.translate(s, dx, dy)
def flip(s): return affinity.scale(s, -1, 1, origin=(0, 0))
def above(s, y): return s.intersection(box(-50, y, 50, 60))


class Wall(Face):
    """A wall frame (u along, v up, d outwards) that takes shapely shapes. Faces to leave out of a box are named in the frame's own axes:
    Z front, z back, X and x the ends at high and low u, Y top, y bottom."""
    AXES = {"Z": "XxZz", "z": "xXzZ", "X": "zZXx", "x": "ZzxX"}

    def __init__(self, kit, origin, facing):
        super().__init__(kit, origin, facing); self.names = dict(zip("XxZz", self.AXES[facing]), Y="Y", y="y")

    def box(self, mat, u0, u1, v0, v1, d0, d1, skip="", top=None): super().box(mat, u0, u1, v0, v1, d0, d1, "".join(self.names[c] for c in skip), top)

    def plate(self, mat, shape, d, back=None, side=None, keep=None, skip_foot=True):
        """The shape at depth d with edges running back to `back`. Depths may be functions of (u, v)."""
        k = self.k; n3 = (self.n[0], 0, self.n[1]); D = d if callable(d) else lambda u, v: d; B = back if callable(back) else lambda u, v: back
        for g in getattr(shape, "geoms", [shape]):
            if not isinstance(g, Polygon) or g.area < 1e-6: continue
            g = orient(g); rings = [np.array(r.coords)[:-1] for r in [g.exterior, *g.interiors]]; v = np.concatenate(rings)
            idx = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32))
            for i in range(0, len(idx), 3):
                t = v[idx[i:i + 3]]
                if abs(np.linalg.det([t[1] - t[0], t[2] - t[0]])) > 1e-7: k.poly(mat, [self.p(a, b, D(a, b)) for a, b in t], n3)
            if back is None: continue
            for r in rings:
                for (a, b), (c, e) in zip(r, np.roll(r, -1, 0)):
                    if math.hypot(c - a, e - b) < 1e-5 or (skip_foot and max(b, e) < 1e-3) or (keep and not keep((a + c) / 2, (b + e) / 2)): continue
                    q = [(a, b, B(a, b)), (c, e, B(c, e)), (c, e, D(c, e)), (a, b, D(a, b))]
                    if max(abs(q[0][2] - q[3][2]), abs(q[1][2] - q[2][2])) < 1e-4: continue
                    k.poly(side or mat, [self.p(*w) for w in q], ((e - b) * self.u[0], -(c - a), (e - b) * self.u[1]))

    def ledge(self, mat, u0, prof, sides=(1, -1)):
        """Moulding with profile [(d, v)...] that runs from u0 round the corner of a square tower, mitred there."""
        for s in sides:
            for (d0, v0), (d1, v1) in zip(prof, prof[1:]):
                self.k.poly(mat, [self.p(s * u0, v0, d0), self.p(s * d0, v0, d0), self.p(s * d1, v1, d1), self.p(s * u0, v1, d1)], (self.n[0] * (v1 - v0 + 1e-6), d0 - d1, self.n[1] * (v1 - v0 + 1e-6)))
            self.k.poly(mat, [self.p(s * u0, v, d) for d, v in prof], (-s * self.u[0], 0, -s * self.u[1]))


def frame(K, x=0.0, z=0.0, facing="Z"): return Wall(K, (x, 0.0, z), facing)


def crack(f, a, b, d, seed, wander=0.05, w=0.0016):
    """Hairline crack in the plaster from a to b in (u, v), a little proud of the depth d (number or function)."""
    rng = np.random.default_rng(seed); a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); q = np.array([-(b - a)[1], (b - a)[0]]) / L; n = max(4, int(L / 0.07)); D = d if callable(d) else lambda u, v: d
    line = [a + (b - a) * i / n + q * (rng.normal(0, wander * 0.35) + wander * math.sin(3.1 * i / n + seed)) * (0 < i < n) for i in range(n + 1)]
    for i, (p, r) in enumerate(zip(line, line[1:])):
        t = q * w * (1.0 if 0 < i < n - 1 else 0.6); f.k.poly("lokal_crack", [f.p(*v, D(*v) + 0.0015) for v in (p - t, r - t, r + t, p + t)], (f.n[0], 0.2, f.n[1]))


# ------------------------------------------------------------------ small building blocks
def stack(K, mat, x, z, secs, cap=False):
    """Square sections (half width, y) joined to a tapering block."""
    for (h0, y0), (h1, y1) in zip(secs, secs[1:]):
        for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            p = lambda h, y, s: (x + h * a - s * h * b, y, z + h * b + s * h * a)
            q = [p(h0, y0, -1), p(h0, y0, 1), p(h1, y1, 1), p(h1, y1, -1)] if min(h0, h1) > 1e-4 else [p(h0, y0, -1), p(h0, y0, 1), (x, y1, z)] if h1 < h0 else [p(h1, y1, -1), p(h1, y1, 1), (x, y0, z)]
            up = 1 if h0 >= h1 else -1; K.poly(mat, q, (a * max(y1 - y0, 0.01), up * abs(h0 - h1), b * max(y1 - y0, 0.01)))
    if cap: h, y = secs[-1]; K.poly(mat, [(x - h, y, z - h), (x + h, y, z - h), (x + h, y, z + h), (x - h, y, z + h)], (0, 1, 0))


def lathe(K, mat, prof, seg=10, round_=True):
    """Turned post at the origin from its profile [(radius, height), ...], collars and undersides included."""
    P = lambda r, i, y: (r * math.cos(2 * math.pi * i / seg), y, r * math.sin(2 * math.pi * i / seg))
    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
        for i in range(seg):
            a = 2 * math.pi * (i + 0.5) / seg; q = [P(r0, i, y0), P(r0, i + 1, y0), P(r1, i + 1, y1), P(r1, i, y1)]; q = [q[0], q[1], q[2]] if r1 < 1e-4 else [q[0], q[2], q[3]] if r0 < 1e-4 else q
            K.poly(mat, q, ((y1 - y0) * math.cos(a), r0 - r1, (y1 - y0) * math.sin(a)), smooth=round_ and y1 > y0)


def pipe(K, mat, pts, r, seg=5):
    """One tube along a line of points, mitred at the bends and closed at the ends if it is thick enough to look into."""
    P = [np.array(p, float) for p in pts]; P = [P[0]] + [b for a, b in zip(P, P[1:]) if np.linalg.norm(b - a) > 1e-4]; D = [(b - a) / np.linalg.norm(b - a) for a, b in zip(P, P[1:])]
    n = np.cross(D[0], (0, 1, 0) if abs(D[0][1]) < 0.9 else (1, 0, 0)); n /= np.linalg.norm(n); m = np.cross(D[0], n)
    ring = [P[0] + r * (n * math.cos(2 * math.pi * i / seg) + m * math.sin(2 * math.pi * i / seg)) for i in range(seg)]; first = ring
    for i, d in enumerate(D):
        t = d + D[i + 1] if i + 1 < len(D) else d; new = [q + d * float((P[i + 1] - q) @ t) / float(d @ t) for q in ring]
        for j in range(seg): k = (j + 1) % seg; o = (ring[j] + ring[k]) / 2 - P[i]; K.poly(mat, [ring[j], ring[k], new[k], new[j]], o - d * float(o @ d), smooth=True)
        ring = new
    if r > 0.015: K.poly(mat, first, -D[0]); K.poly(mat, ring, D[-1])


def letters(K, mat, row, y0, y1, z0, z1, font="/usr/share/fonts/truetype/freefont/FreeSerif.ttf", weight=0.012):
    """Raised capitals, each fitted to its measured width: row = [(letter, x0, x1), ...]."""
    f = bpy.data.fonts.load(font, check_existing=True)
    for ch, x0, x1 in row:
        c = bpy.data.curves.new("letter", "FONT"); c.body, c.font, c.size, c.extrude, c.resolution_u, c.offset = ch, f, 1.0, 0.5, 3, weight
        o = bpy.data.objects.new("letter", c); bpy.context.scene.collection.objects.link(o); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        v = np.array([p.co for p in me.vertices]); lo, hi = v.min(0), v.max(0); flat = ch in "OCGS"      # round letters overshoot the line a little
        sx, sy = (x1 - x0) / (hi[0] - lo[0]), (y1 - y0) / (hi[1] - lo[1]) * (1.03 if flat else 1.0); q = np.c_[x0 + (v[:, 0] - lo[0]) * sx, (y0 + y1) / 2 + (v[:, 1] - (lo[1] + hi[1]) / 2) * sy, z0 + (v[:, 2] + 0.5) * (z1 - z0)]
        for p in me.polygons:
            if p.normal.z > -0.5: K.poly(mat, [tuple(q[i]) for i in p.vertices], tuple(p.normal))
        bpy.data.objects.remove(o)


# ------------------------------------------------------------------ pictures for the emblem and the signs
def _font(size, kind="FreeSerifBold"): return ImageFont.truetype(f"/usr/share/fonts/truetype/freefont/{kind}.ttf", int(size))


def emblem(n=1536):
    """The seal as it hangs there today, simplified: 1.0 is the outer edge of the blue ring, y up."""
    s = 2; N = n * s; R = N / 2; im = Image.new("RGB", (N, N), "#ddc29d"); d = ImageDraw.Draw(im); P = lambda x, y: (R + x * R, R - y * R)
    poly = lambda pts, c: d.polygon([P(*p) for p in pts], fill=c); disc = lambda x, y, r, c: d.ellipse([*P(x - r, y + r), *P(x + r, y - r)], fill=c)
    pol = lambda a, r: (r * math.cos(a), r * math.sin(a))
    line = lambda pts, w, c: d.line([P(*p) for p in pts], fill=c, width=max(1, int(w * R)), joint="curve")
    disc(0, 0, 0.985, "#2a86c3"); disc(0, 0, 0.965, "#3a9bd5"); disc(0, 0, 0.93, "#4aabdf"); disc(0, 0, 0.88, "#3a9bd5"); disc(0, 0, 0.84, "#2a86c3")
    for i in range(62):         # the ring is modelled as a wreath of small clouds: slanting creases, a bulge between two of them
        t = 2 * math.pi * i / 62; line([pol(t + 0.035, 0.968), pol(t + 0.062, 0.935), pol(t + 0.066, 0.885), pol(t + 0.045, 0.835)], 0.020, "#66bce9"); line([pol(t, 0.985), pol(t + 0.030, 0.945), pol(t + 0.036, 0.895), pol(t + 0.018, 0.845), pol(t - 0.012, 0.815)], 0.012, "#1b6ba6")
        disc(*pol(t + 0.05, 0.978), 0.021, "#3f9fd8"); disc(*pol(t + 0.03, 0.822), 0.020, "#2f8dca")
    im.paste(im.filter(ImageFilter.GaussianBlur(3 * s))); disc(0, 0, 0.805, "#f7f3e6")
    for i in range(48): a = 2 * math.pi * (i + 0.5) / 48; w = 0.033; poly([pol(a - w, 0.802), pol(a + w, 0.802), pol(a + w, 0.40), pol(a - w, 0.40)], "#d9ab55")
    # shield: white head over a green and a red half
    horn = [(-0.525, 0.425), (-0.43, 0.47), (-0.335, 0.55), (-0.285, 0.625)]; poly(horn + [(-x, y) for x, y in horn[::-1]] + [(0.0, 0.10)], "#fbfaf4")
    side = [(0.0, 0.115), (0.525, 0.425), (0.505, 0.33), (0.50, 0.20), (0.50, -0.43)] + [(0.28 + 0.22 * math.cos(q), -0.43 - 0.235 * math.sin(q)) for q in np.linspace(0, math.pi / 2, 10)] + [(0.0, -0.665)]
    poly([(-x, y) for x, y in side], "#0c8a43"); poly(side, "#d3202b")
    gold, deep, pale = "#dd9f30", "#a8701c", "#f0c566"
    # balance on a tall foot, with the torch above and the crown on its post
    poly([(-0.215, -0.735), (0.215, -0.735), (0.16, -0.690), (0.055, -0.655), (-0.055, -0.655), (-0.16, -0.690)], gold); line([(-0.20, -0.732), (0.20, -0.732)], 0.012, deep)
    line([(0, -0.66), (0, 0.24)], 0.046, deep); line([(-0.004, -0.66), (-0.004, 0.24)], 0.030, gold)
    beam = [(-0.32, 0.165), (-0.27, 0.150), (-0.20, 0.175), (-0.12, 0.225), (0, 0.245), (0.12, 0.225), (0.20, 0.175), (0.27, 0.150), (0.32, 0.165)]; line(beam, 0.040, deep); line([(x, y + 0.004) for x, y in beam], 0.026, pale); disc(0, 0.235, 0.038, gold)
    for x in (-0.29, 0.29):
        disc(x, 0.145, 0.020, gold)
        for q in (-0.105, 0.0, 0.105): line([(x, 0.135), (x + q, -0.155)], 0.013, deep if q else pale)
        d.pieslice([*P(x - 0.125, -0.095), *P(x + 0.125, -0.225)], 0, 180, fill=gold); line([(x - 0.128, -0.158), (x + 0.128, -0.158)], 0.018, pale)
    poly([(-0.085, -0.075), (-0.105, 0.055), (-0.055, 0.005), (0.0, 0.075), (0.055, 0.005), (0.105, 0.055), (0.085, -0.075)], gold); line([(-0.085, -0.060), (0.085, -0.060)], 0.024, pale); [disc(x, y, 0.014, pale) for x, y in ((-0.105, 0.06), (0, 0.082), (0.105, 0.06))]
    poly([(-0.045, 0.375), (0.045, 0.375), (0.034, 0.255), (-0.034, 0.255)], "#f3d9a0"); line([(-0.050, 0.372), (0.050, 0.372)], 0.020, gold)
    poly([(0.0, 0.565), (0.030, 0.500), (0.062, 0.520), (0.066, 0.445), (0.040, 0.385), (-0.040, 0.385), (-0.066, 0.445), (-0.058, 0.505), (-0.026, 0.480)], "#e8552a"); poly([(0.004, 0.500), (0.034, 0.440), (0.018, 0.390), (-0.022, 0.390), (-0.032, 0.440)], "#f7b64a")
    # the lamb on the closed book, head to the left
    poly([(-0.245, -0.365), (-0.050, -0.500), (-0.050, -0.625), (-0.245, -0.455)], "#15171f"); poly([(-0.050, -0.500), (0.265, -0.435), (0.265, -0.550), (-0.050, -0.625)], "#e9747f"); line([(-0.045, -0.622), (0.265, -0.548)], 0.016, "#15171f"); poly([(-0.245, -0.365), (0.055, -0.305), (0.265, -0.435), (-0.050, -0.500)], "#2a2d3a")
    lamb, wool = "#fbfaf6", "#b9b8b4"; curls = [(0.045 + 0.115 * math.cos(q), -0.325 + 0.058 * math.sin(q), 0.036) for q in np.linspace(0, 2 * math.pi, 13)[:-1]] + [(0.0, -0.32, 0.058), (0.09, -0.32, 0.058), (-0.045, -0.265, 0.042)]
    for c, g in ((wool, 0.009), (lamb, 0.0)):
        for x, y, r in curls: disc(x, y, r + g, c)
        poly([(-0.030, -0.195 + g), (-0.085, -0.200 + g), (-0.135 - g, -0.232), (-0.130 - g, -0.258 - g), (-0.085, -0.268 - g), (-0.020, -0.250)], c); poly([(0.13, -0.372 + g), (0.13, -0.398 - g), (-0.090 - g, -0.398 - g), (-0.090 - g, -0.372 + g)], c)
    poly([(-0.040, -0.200), (-0.018, -0.212), (-0.026, -0.262), (-0.050, -0.246)], wool); disc(-0.098, -0.226, 0.007, "#4a443a")
    for x in (0.0, 0.05, 0.10): line([(x - 0.02, -0.312), (x, -0.324), (x + 0.02, -0.312)], 0.007, wool)
    # medallion with the dove
    disc(0, 0.795, 0.205, "#f9f7ef"); disc(0, 0.795, 0.168, "#c98f2c"); disc(0, 0.795, 0.160, "#eebb58")
    for t in (1, -1):
        for i in range(6): q = math.radians(34 - 15 * i); r = 0.152 - 0.010 * i; x, y = t * (0.012 + r * math.cos(q)), 0.800 + r * math.sin(q) * 0.62; m = (t * 0.012, 0.800); poly([m, (x * 0.6, m[1] + (y - m[1]) * 0.6 + 0.017), (x, y + 0.005), (x * 0.94, y - 0.013), (x * 0.55, m[1] + (y - m[1]) * 0.55 - 0.010)], "#f4f4f1"); line([m, (x, y - 0.008)], 0.004, "#8e9296")
    poly([(-0.020, 0.825), (0.020, 0.825), (0.026, 0.775), (0.012, 0.735), (0.032, 0.700), (-0.032, 0.700), (-0.012, 0.735), (-0.026, 0.775)], "#f4f4f1"); disc(0, 0.836, 0.021, "#f4f4f1")
    return im.resize((n, n), Image.LANCZOS)


def lokal_sign():
    """Hanging sign at the corner. The lettering on the red band cannot be read in the photo, so it is only worn paint here."""
    im = Image.new("RGB", (1300, 640), "#e9e9e4"); d = ImageDraw.Draw(im); mid = lambda s, y, size, c, sx=1.0, kind="FreeSansBold": _wide(im, s, 650, y, size, c, sx, kind)
    d.rectangle((26, 26, 1274, 178), fill="#0f7f58"); d.rectangle((26, 486, 1274, 614), fill="#b5243a"); d.rectangle((6, 6, 1293, 633), outline="#b9bab5", width=10)
    mid("IGLESIA NI CRISTO", 102, 118, "#eef0ea", 0.92, "FreeSerifBold"); mid("LOKAL NG", 236, 66, "#1c2a2a"); mid("NEW ERA UNIVERSITY", 372, 138, "#16241f", 0.80)
    rng = np.random.default_rng(7); g = Image.new("L", im.size, 0); q = ImageDraw.Draw(g); x = 190; f = _font(84, "FreeSansBold")
    for c in rng.choice(list("DNORSTECALUG"), 19):
        if rng.random() < 0.84: q.text((x, 550), c, fill=255, font=f, anchor="mm")
        x += int(rng.integers(44, 56))
    n = np.asarray(Image.fromarray((rng.random((40, 81)) * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC), np.float32); g = Image.fromarray((np.asarray(g) * (n > 138)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)); im.paste("#d9a3a6", (0, 0), g)
    return im.filter(ImageFilter.GaussianBlur(1.2))


def _wide(im, s, x, y, size, c, sx, kind):
    f = _font(size, kind); w = int(f.getlength(s)) + 20; g = Image.new("L", (w, int(size * 1.3)), 0); ImageDraw.Draw(g).text((w / 2, g.height / 2), s, fill=255, font=f, anchor="mm")
    g = g.resize((int(w * sx), g.height), Image.LANCZOS); im.paste(c, (int(x - g.width / 2), int(y - g.height / 2)), g)


def zone_sign():
    im = Image.new("RGB", (640, 960), "#e8e9ee"); d = ImageDraw.Draw(im); d.rectangle((14, 14, 626, 390), fill="#e0a818")
    _wide(im, "SLOW DOWN", 320, 205, 230, "#17181c", 0.42, "FreeSansBold"); _wide(im, "CHURCH", 320, 530, 230, "#23242e", 0.60, "FreeSansBold"); _wide(im, "ZONE", 320, 780, 230, "#23242e", 0.70, "FreeSansBold")
    d.rectangle((4, 4, 635, 955), outline="#b7b8bd", width=8); return im


def pictures():
    look.define("lokal_emblem", "image", "#e6dfcf", image=parts.picture("lokal_emblem", emblem())); look.define("lokal_sign_img", "image", image=parts.picture("lokal_sign", lokal_sign())); look.define("lokal_zone_img", "image", image=parts.picture("lokal_zone", zone_sign()))


# ------------------------------------------------------------------ the front
def niche(f, x, tip, stop, plane, back, half=0.35, w=0.13, spring=0.816, bottom=0.0, marks=()):
    """White pointed border with a narrow round-headed slot, a thin rod with a kite on top, and small square plates."""
    K = f.k; s = move(slot(w, stop, bottom), x); a = move(lancet(half, tip, tip - spring, bottom), x); inner = move(slot(w + 0.065, stop + 0.065, bottom), x)
    K.group = "lokal"; f.plate("lokal_white", a.difference(inner), plane + 0.030, lambda u, v: plane + (0.042 if abs(u - x) < w + 0.08 and v < stop + 0.08 else 0.0), keep=lambda u, v: not (abs(u - x) < w + 0.08 and v < stop + 0.08))
    K.group = "lokal_d"; f.plate("lokal_white", inner.difference(s), plane + 0.042, lambda u, v: back if abs(u - x) < w + 0.01 and v < stop + 0.005 else plane + 0.03)
    f.box("lokal_white", x - 0.015, x + 0.015, bottom, stop - 0.24, back, back + 0.03, "zyY"); kite = Polygon([(0, -0.05), (-0.068, -0.155), (-0.02, -0.215), (-0.022, -0.27), (0.022, -0.27), (0.02, -0.215), (0.068, -0.155)])
    f.plate("lokal_white", move(kite, x, stop), back + 0.045, back)
    for y in marks: f.box("lokal_white", x - 0.045, x + 0.045, y - 0.05, y + 0.05, back, back + 0.05, "z")


def facade(K):
    f = frame(K); K.group = "lokal"
    # raking eave with pilasters, the peak and the pointed notch for the keystone
    right = [(5.937, 5.17), (5.937, EY), (EX, EY), (0.435, rake_y(0.435)), (0.435, 10.203)]; notch = Polygon([(-0.17, 9.3), (0.17, 9.3), (0.17, 10.04), (0, 10.175), (-0.17, 10.04)])
    face, lip, throat = under(0.363, 5.576, 2.20), under(0.449, 5.510, 2.14), notch.buffer(-0.055, join_style=2)
    f.plate("lokal_eave", above(mirrored(right, (0, 10.546)), 5.17).difference(face).difference(notch), 0.0, -0.07, keep=lambda u, v: v < rake_y(abs(u), 0.30) - 0.02 and v > 5.171 or (abs(u) < 0.2 and v < 10.2))
    f.plate("lokal_cream", face.union(notch).difference(lip.union(throat)), -0.05, -0.10, side="lokal_eave", keep=lambda u, v: v < rake_y(abs(u), 0.42) or abs(u) < 0.15)
    hexa = Polygon([(-0.112, 9.77), (0, 9.665), (0.112, 9.77), (0.112, 10.02), (0, 10.105), (-0.112, 10.02)]); K.group = "lokal_d"
    f.plate("lokal_cream", Polygon([(-0.165, 9.72), (0, 9.575), (0.165, 9.72), (0.165, 9.98), (0, 10.12), (-0.165, 9.98)]).difference(hexa), -0.035, -0.12); f.plate("lokal_board", hexa, -0.06); K.group = "lokal"
    for s in (1, -1):
        for a, b, m in (((5.937, EY), (EX, EY), "lokal_cream"), ((EX, EY), (0.435, rake_y(0.435)), "lokal_cream"), ((5.937, 5.17), (5.937, EY), "lokal_eave")):       # top of the parapet and the outer end of the cap
            K.poly(m, [(s * a[0], a[1], 0), (s * b[0], b[1], 0), (s * b[0], b[1], -1.0), (s * a[0], a[1], -1.0)], (s * 0.3, 1, 0) if m == "lokal_cream" else (s, 0, 0))
        K.poly("lokal_eave", [(s * 5.51, 5.17, 0), (s * 5.937, 5.17, 0), (s * 5.937, 5.17, -0.04), (s * 5.51, 5.17, -0.04)], (0, -1, 0))
        shaft = lambda u, v: abs(u) > 5.56 or v > 5.16         # only the outer edges of the pilaster can be seen
        up = box(5.3, 4.43, 5.937, 5.17).difference(face); lo = box(5.576, 0, 5.937, 4.38); band = box(5.5, 4.38, 5.955, 4.43).difference(lip)
        for g, d0, m in ((up, -0.04, "lokal_cream"), (lo, -0.055, "lokal_cream"), (band, -0.015, "lokal_white")): f.plate(m, g if s > 0 else flip(g), d0, WALL, keep=lambda u, v: abs(u) > 5.93 or (m == "lokal_white" and 4.40 != v))
        K.group = "lokal_d"; [crack(f, (s * a[0], a[1]), (s * b[0], b[1]), d, k + 40 * (s > 0)) for a, b, d, k in (((5.60, 4.95), (5.90, 4.80), -0.04, 21), ((5.60, 2.6), (5.92, 2.72), -0.055, 22), ((5.45, 5.72), (5.62, 5.20), 0.0, 23), ((3.35, 6.93), (3.50, 7.36), 0.0, 24), ((2.95, 3.1), (3.28, 3.02), WALL - 0.02, 25), ((1.25, 4.5), (1.0, 4.42), BAY + 0.035, 26), ((4.42, 3.4), (4.72, 3.48), WALL - 0.02, 27))]; K.group = "lokal"
        # cove between the eave and the wall
        C = [(0.449, -0.10, 5.510, 2.14), (0.50, -0.33, 5.470, 2.05), (0.64, -0.50, 5.360, 1.88), (0.70, WALL, 5.300, 1.80)]
        L = [[(xv, 0.0)] + fillet((xv, 0), (xv, rake_y(xv, t)), (0, rake_y(0, t)), r, 9) + [(0, rake_y(0, t))] for t, _, xv, r in C]
        for (_, z0, _, _), (_, z1, _, _), A, B in zip(C, C[1:], L, L[1:]):
            for i in range(len(A) - 1): K.poly("lokal_eave", [(s * A[i][0], A[i][1], z0), (s * A[i + 1][0], A[i + 1][1], z0), (s * B[i + 1][0], B[i + 1][1], z1), (s * B[i][0], B[i][1], z1)], (-s * 0.7, -0.5, 0.5), smooth=True)
        # wall: cream margin, two white beads, tan field with a joint and two niches
        p0, p1, p2 = panel(1.45, 4.765, 1.27, 1.863), panel(1.325, 4.87, 1.37, 1.77), panel(1.14, 4.98, 1.49, 1.70); m = (lambda g: g) if s > 0 else flip
        f.plate("lokal_band", m(panel(0.70, 5.30, 1.80, 1.60).difference(p2).difference(box(0, 0, 1.673, 20))), WALL)
        f.plate("lokal_cream", m(p2.difference(p1)), WALL + 0.045, WALL - 0.03); f.plate("lokal_white", m(p1.difference(p0)), WALL + 0.028, WALL - 0.03)
        cut = unary_union([move(slot(0.13, 5.79), 2.548), move(slot(0.13, 4.58), 4.024), box(3.293, -1, 3.307, 9)]); f.plate("lokal_tan", m(p0.difference(cut)), WALL - 0.02, WALL - 0.055, keep=lambda u, v: abs(abs(u) - 3.3) < 0.02)
        f.quad("lokal_joint", s * 3.28, s * 3.32, 0, 6.12, WALL - 0.05)
        for x, tip, stop, marks in ((2.548, 6.406, 5.79, (5.12, 3.92, 2.66, 1.42)), (4.024, 5.182, 4.58, (3.92, 2.66, 1.42))):
            K.group = "lokal"; f.plate("lokal_tan", m(move(slot(0.13, stop), x)), WALL - 0.055); niche(f, s * x, tip, stop, WALL - 0.02, WALL - 0.055, marks=marks)
        K.group = "lokal"
    bay(K, f)


def bay(K, f):
    """The projecting centre: stepped arch, emblem, sign band, fluted panel, door."""
    top = [(1.673, 0.0), (1.673, rake_y(1.673, 0.655))]; body = mirrored(top, (0, rake_y(0, 0.655)))
    a1, a2 = tudor(1.40, 9.47, 0.80, 0.85, 6.2, 6), tudor(1.045, 9.02, 0.82, 0.58, 6.2, 6); b1, b2 = (g.buffer(-0.052, join_style=2).union(box(-w, 6.0, w, 6.4)) for g, w in ((a1, 1.348), (a2, 0.993)))
    b1, b2 = above(b1, 6.2), above(b2, 6.2); cut = unary_union([a1, box(-1.6, 5.56, 1.6, 6.21), box(-1.36, -1, 1.36, 5.57)])
    f.plate("lokal_cream", body.difference(cut), BAY, WALL - 0.02, keep=lambda u, v: abs(u) > 1.67)
    f.plate("lokal_white", a1.difference(b1), BAY + 0.022, BAY - 0.03, skip_foot=False); f.plate("lokal_cream", b1.difference(a2), BAY - 0.028); f.plate("lokal_white", a2.difference(b2), BAY - 0.004, BAY - 0.06)
    N = ((0.0, 8.750, 8.32), (0.666, 8.200, 7.76), (-0.666, 8.200, 7.76)); field, back = BAY - 0.055, BAY - 0.095
    f.plate("lokal_tan", b2.difference(unary_union([move(slot(0.17, t, 6.2), x) for x, _, t in N])), field)
    for x, tip, stop in N:
        s = move(slot(0.17, stop, 6.2), x); K.group = "lokal_d"; core = move(lancet(0.10, stop - 0.05, stop - 0.21, 6.2, 4), x)
        f.plate("lokal_tan", s.difference(core), back); f.plate("lokal_cream", core, back + 0.022, back)
        f.plate("lokal_white", move(lancet(0.245, tip, tip - 0.60, 6.2), x).difference(s), field + 0.03, lambda u, v, x=x, stop=stop: back if abs(u - x) < 0.18 and v < stop + 0.005 else field)
        f.box("lokal_white", x - 0.012, x + 0.012, 6.2, stop - 0.30, back + 0.022, back + 0.045, "zyY"); f.plate("lokal_white", move(Polygon([(0, -0.10), (-0.052, -0.19), (-0.016, -0.24), (-0.016, -0.31), (0.016, -0.31), (0.016, -0.24), (0.052, -0.19)]), x, stop), back + 0.055, back + 0.022)
        for y in ((7.45,) if x == 0 else (7.12, 6.62)): f.box("lokal_white", x - 0.035, x + 0.035, y - 0.045, y + 0.045, back + 0.022, back + 0.06, "z")
        K.group = "lokal"
    # emblem: a plaster disc with a raised ring that carries the picture
    y0, n = 7.107, 48; P = lambda r, i, z: (r * math.cos(2 * math.pi * i / n), y0 + r * math.sin(2 * math.pi * i / n), z); U = lambda r, i: (0.5 + 0.5 * r / 0.612 * math.cos(2 * math.pi * i / n), 0.5 + 0.5 * r / 0.612 * math.sin(2 * math.pi * i / n))
    for i in range(n):
        o = (math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n), 0)
        for r0, z0, r1, z1, h in ((0.640, field, 0.634, -0.445, o), (0.634, -0.445, 0.616, -0.435, (0, 0, 1))): K.poly("lokal_cream", [P(r0, i, z0), P(r0, i + 1, z0), P(r1, i + 1, z1), P(r1, i, z1)], h, smooth=True)
        for r0, z0, r1, z1, h in ((0.616, -0.435, 0.600, -0.415, (0, 0, 1)), (0.600, -0.415, 0.505, -0.415, (0, 0, 1)), (0.505, -0.415, 0.488, -0.440, (0, 0, 1)), (0.488, -0.440, 0.0, -0.440, (0, 0, 1))):
            q = [(r0, i, z0), (r0, i + 1, z0), (r1, i + 1, z1), (r1, i, z1)][: 4 if r1 else 3]; K.poly("lokal_emblem", [P(*w) for w in q], h, [U(a, b) for a, b, _ in q])
    # sign band between its ledges
    for u, v0, v1, d, m in ((1.685, 6.13, 6.275, -0.27, "lokal_eave"), (1.645, 6.055, 6.13, -0.33, "lokal_eave"), (1.605, 5.715, 6.055, -0.41, "lokal_board"), (1.685, 5.59, 5.715, -0.30, "lokal_eave"), (1.655, 5.525, 5.59, -0.34, "lokal_eave")):
        f.box(m, -u, u, v0, v1, BAY, d, "z" + ("yY" if m == "lokal_board" else ""))
    K.group = "lokal_d"; px = (("I", 210, 245), ("G", 262, 345), ("L", 368, 430), ("E", 443, 503), ("S", 518, 570), ("I", 590, 612), ("A", 635, 720), ("N", 780, 868), ("I", 890, 915), ("C", 985, 1070), ("R", 1095, 1162), ("I", 1175, 1200), ("S", 1212, 1262), ("T", 1275, 1340), ("O", 1358, 1458))
    letters(K, "lokal_bronze", [(c, (a - 834) / 422, (b - 834) / 422) for c, a, b in px], 5.787, 5.977, -0.41, -0.375); K.group = "lokal"
    # pilaster strips with small capitals, fluted panel
    for s in (1, -1):
        f.box("lokal_tan", s * 0.985, s * 1.36, 0.0, 5.24, BAY - 0.02, BAY + 0.035, "zyY"); K.group = "lokal_d"; f.box("lokal_joint", s * 1.196, s * 1.204, 0.35, 3.0, BAY + 0.033, BAY + 0.038, "zyY"); K.group = "lokal"
        f.box("lokal_white", s * 0.935, s * 1.385, 5.24, 5.44, BAY, BAY + 0.075, "z"); f.box("lokal_white", s * 0.875, s * 1.40, 5.44, 5.525, BAY, BAY + 0.115, "zY")
    xs = [0.2735 * k for k in range(-3, 4)]; fl = box(-0.985, 3.30, 0.985, 5.56).difference(unary_union([move(slot(0.07, 5.45, 3.40, 4), x) for x in xs]))
    f.plate("lokal_flute", fl, BAY, BAY - 0.055, keep=lambda u, v: abs(u) < 0.97 and 3.41 < v < 5.5); f.quad("lokal_tan", -0.95, 0.95, 3.40, 5.46, BAY - 0.055); K.group = "lokal_d"
    for x in xs: f.box("lokal_white", x - 0.027, x + 0.027, 3.40, 5.37, BAY - 0.055, BAY - 0.018, "zy")
    K.group = "lokal"; door(K, f)


def door(K, f):
    surround = box(-0.985, 0.0, 0.985, 3.30).difference(box(-0.85, -1, 0.85, 2.60)).difference(box(-0.85, 2.73, 0.85, 3.27)); f.plate("lokal_cream", surround, BAY, BAY - 0.12, keep=lambda u, v: abs(u) < 0.98 and v < 3.28)
    f.quad("lokal_brown", -0.85, 0.85, 2.73, 3.27, BAY - 0.12); z = BAY - 0.12
    for s in (1, -1):         # two panelled leaves: arched flutes over a row of crosses, plain panels below
        c = s * 0.425; f.quad("lokal_door", min(0, s * 0.85), max(0, s * 0.85), 0.38, 2.60, z); K.group = "lokal_d"; g = lambda q, d: f.plate("lokal_door", move(q, c), z + d, z)
        for y0, y1, w in ((2.42, 2.46, 0.30), (0.50, 0.54, 0.30)): f.box("lokal_door", c - w, c + w, y0, y1, z, z + 0.012, "z")
        for x in (-0.20, 0.0, 0.20):
            o = slot(0.085, 2.36, 1.66, 4); g(move(o.difference(o.buffer(-0.018, join_style=2)), x), 0.014); o = box(-0.085, 0.60, 0.085, 1.24); g(move(o.difference(o.buffer(-0.018, join_style=2)), x), 0.014)
            for a in (45, -45): g(move(affinity.rotate(box(-0.10, -0.011, 0.10, 0.011), a, origin=(0, 0)), x, 1.45), 0.012 + 0.003 * (a > 0))
        f.box("lokal_joint", s * 0.003, 0, 0.38, 2.60, z, z + 0.004, "zyY"); f.box("lokal_steel", s * 0.055, s * 0.10, 1.32, 1.36, z, z + 0.05, "z"); f.box("lokal_steel", s * 0.045, s * 0.075, 1.18, 1.52, z + 0.045, z + 0.065); K.group = "lokal"
    canopy(K, f)


def canopy(K, f):
    """Shallow barrel over the door with a gutter and an upstand on each side, open white bell corbels at the wall."""
    zf, r, w = 1.76, 2.02, 1.07; crest, n = 3.745, 10; a = math.asin(w / r); arc = [(r * math.sin(-a + 2 * a * i / n), crest - r + r * math.cos(-a + 2 * a * i / n)) for i in range(n + 1)]; low = arc[0][1]
    prof = [(-1.335, low), (-1.335, low - 0.20)] + [(x, y - 0.20) for x, y in arc] + [(1.335, low - 0.20), (1.335, low)] + arc[::-1]; front = Polygon(prof)
    f.plate("lokal_cream", front, zf); K.group = "lokal"
    for (x0, y0), (x1, y1) in zip(arc, arc[1:]):
        K.poly("lokal_cream", [(x0, y0, BAY), (x1, y1, BAY), (x1, y1, zf), (x0, y0, zf)], (0, 1, 0), smooth=True); K.poly("lokal_eave", [(x0, y0 - 0.20, BAY), (x1, y1 - 0.20, BAY), (x1, y1 - 0.20, zf), (x0, y0 - 0.20, zf)], (0, -1, 0), smooth=True)
    for s in (1, -1):
        K.box("lokal_cream", s * 1.335, s * 1.245, low - 0.20, low, BAY, zf, "yzZ" + ("x" if s > 0 else "X")); K.box("lokal_cream", s * 1.27, s * 1.245, low - 0.10, low, BAY, zf - 0.08, "yzY")
        K.box("lokal_cream", s * 1.27, s * w, low - 0.16, low - 0.001, zf - 0.08, zf, "yXxZ"); K.poly("lokal_joint", [(s * 1.27, low - 0.10, BAY), (s * w, low - 0.10, BAY), (s * w, low - 0.10, zf - 0.08), (s * 1.27, low - 0.10, zf - 0.08)], (0, 1, 0))
        K.poly("lokal_cream", [(s * w, low - 0.10, BAY), (s * w, low, BAY), (s * w, low, zf - 0.08), (s * w, low - 0.10, zf - 0.08)], (s, 0, 0)); K.poly("lokal_eave", [(s * 1.335, low - 0.20, BAY), (s * w, low - 0.20, BAY), (s * w, low - 0.20, zf), (s * 1.335, low - 0.20, zf)], (0, -1, 0))
        K.group = "lokal_d"
        for h, y0, y1, h1, m in ((0.0, 2.94, 2.95, 0.035, "lokal_white"), (0.035, 2.95, 3.00, 0.05, "lokal_white"), (0.05, 3.00, 3.10, 0.085, "lokal_white"), (0.085, 3.10, 3.19, 0.122, "lokal_white"), (0.122, 3.19, low - 0.20, 0.122, "lokal_white")): stack(K, m, s * 1.20, BAY + 0.16, [(h, y0), (h1, y1)])
        f.box("lokal_white", s * 1.20 - 0.10, s * 1.20 + 0.10, 3.06, low - 0.20, BAY + 0.03, BAY + 0.10, "zY"); K.group = "lokal"
    K.group = "lokal_d"; K.cyl("lokal_steel", (0, -0.09), 0.13, 3.28, 3.36, 14, 0.10); K.cyl("lokal_steel", (0, -0.09), 0.02, 3.36, crest - 0.20, 8, caps=False); K.poly("lamp", [(0.13 * math.cos(2 * math.pi * i / 14), 3.28, -0.09 + 0.13 * math.sin(2 * math.pi * i / 14)) for i in range(14)], (0, -1, 0))
    with K.transform(lambda x, y, z: (x, crest + 0.02 + y * 0.80 - (z - 1.45) * 0.60, 1.45 + y * 0.60 + (z - 1.45) * 0.80)): K.box("lokal_iron", -0.14, 0.14, 0.03, 0.09, 1.36, 1.56)       # floodlight that lights the emblem at night
    K.tube("lokal_iron", (-0.10, crest, 1.46), (-0.10, crest + 0.08, 1.46), 0.012, 4); K.tube("lokal_iron", (0.10, crest, 1.46), (0.10, crest + 0.08, 1.46), 0.012, 4); K.group = "lokal"


# ------------------------------------------------------------------ towers and spires
def lantern(K, x, z, y, h, spire, corner, tip, rec_tip, inner=None):
    """Square lantern with a gablet over a pointed recess on each side, carrying a slender spire. Heights are above its foot y."""
    face = Polygon([(-h, y), (h, y), (h, y + corner), (0, y + tip), (-h, y + corner)]); rec = tudor(0.58 * h, y + rec_tip, 0.95, 0.5 * h, y, 3); inn = tudor(0.33 * h, y + inner, 0.95, 0.25 * h, y, 2) if inner else None
    for side in "ZzXx":
        f = frame(K, x, z, side); f.plate("lokal_white", face.difference(rec), h, lambda u, v: h - 0.05 if (abs(u) < 0.59 * h and v < y + rec_tip + 0.01) else h - 0.30 * h, keep=lambda u, v: v > y + 0.01 and abs(u) < 0.99 * h)
        f.plate("lokal_tan", rec.difference(inn) if inn else rec, h - 0.05, h - 0.08, keep=lambda u, v: abs(u) < 0.34 * h and v > y + 0.01)
        if inn: f.plate("lokal_cream", inn, h - 0.08)
    stack(K, "lokal_spire", x, z, spire, cap=True); h1, y1 = spire[-1]; stack(K, "lokal_spire", x, z, [(h1, y1), (h1 * 1.5, y1 + 0.03), (h1 * 1.2, y1 + 0.09), (0.0, y1 + 0.15)])


def tower(K, s):
    x = s * TX; H, pyr = 0.75, lambda u, v: 0.79 - max(0.0, v - 6.943) * 0.2752; K.group = "lokal"
    hood, rec, inn = tudor(0.605, 7.83, 0.95, 0.71, 6.54, 5), tudor(0.357, 7.486, 0.95, 0.34, 6.54), tudor(0.20, 7.243, 0.90, 0.15, 6.0, 3); arch = Polygon([(-0.254, 5.9), (0.254, 5.9), (0.254, 6.12), (0, 6.314), (-0.254, 6.12)])
    neck = box(-0.254, 6.0, 0.254, 6.6).difference(arch); r1, r2 = tudor(0.182, 6.19, 0.90, 0.18, 0, 3), tudor(0.138, 6.13, 0.90, 0.14, 0, 3); boss = affinity.scale(Point(0, 5.88).buffer(1.0, 3), 0.058, 0.105)
    outer = tudor(0.70, 8.20, 0.95, 0.90, 6.943, 5); O, Q = ([p for p in list(orient(g).exterior.coords)[:-1]] for g in (outer, tudor(0.605, 7.83, 0.95, 0.71, 6.943, 5)))
    for side in "ZzXx":
        f = frame(K, x, TZ, side)
        for q in (box(0.4555, 0, H, 6.36), box(-H, 0, -0.4555, 6.36), box(0.605, 6.54, H, 6.85), box(-H, 6.54, -0.605, 6.85)): f.plate("lokal_cream", q, H)
        f.ledge("lokal_white", 0.4555, [(H, 6.36), (0.815, 6.36), (0.815, 6.45), (0.765, 6.54), (H, 6.54)]); f.ledge("lokal_white", 0.605, [(H, 6.85), (0.80, 6.85), (0.845, 6.875), (0.845, 6.943), (0.76, 6.943)])
        f.plate("lokal_spire", Polygon([(-0.79, 6.943), (0.79, 6.943), (0.279, 8.80), (-0.279, 8.80)]).difference(outer), pyr)
        for (a, b), (c, e), (a1, b1), (c1, e1) in zip(Q, Q[1:], O, O[1:]):            # each hood flares back and up into the pyramid
            f.k.poly("lokal_spire", [f.p(a, b, 0.79), f.p(c, e, 0.79), f.p(c1, e1, pyr(c1, e1)), f.p(a1, b1, pyr(a1, b1))], (f.n[0] * 0.6 + f.u[0] * (a + c), 0.8, f.n[1] * 0.6 + f.u[1] * (a + c)))
        inside = lambda u, v: rec.buffer(0.004).contains(Point(u, v))
        f.plate("lokal_white", hood.difference(rec), 0.79, lambda u, v: 0.72 if inside(u, v) else H, skip_foot=False, keep=lambda u, v: inside(u, v) or v < 6.95)
        f.plate("lokal_white", box(-0.4555, 0, 0.4555, 6.54).difference(neck).difference(r1), 0.78, lambda u, v: H if abs(u) > 0.45 else 0.715, keep=lambda u, v: v < 6.53)
        f.plate("lokal_tan", rec.union(neck).difference(inn), 0.72); K.group = "lokal_d"; f.plate("lokal_white", inn.intersection(rec.union(neck).buffer(0.001)), 0.752, 0.72, keep=lambda u, v: v > 6.33)
        K.group = "lokal"; f.plate("lokal_tan", r1.difference(r2), 0.735, 0.71, keep=lambda u, v: abs(u) < 0.14); f.plate("lokal_cream", r2, 0.71); K.group = "lokal_d"; f.box("lokal_cream", -0.02, 0.02, 0, 5.80, 0.71, 0.735, "zyY"); f.plate("lokal_white", boss, 0.755, 0.71); K.group = "lokal"
    K.group = "lokal_d"; f = frame(K, x, TZ, "Z"); g = frame(K, x, TZ, "x" if s < 0 else "X"); r = 17 + s          # cracks as seen in the photographs, a different set on each tower
    for q, a, b, d, k in ((f, (-0.19, 6.56), (0.19, 6.50), 0.752, 1), (f, (-0.02, 8.46), (0.30, 8.38), pyr, 2), (f, (-0.44, 5.05), (-0.20, 4.92), 0.78, 3), (f, (0.47, 4.4), (0.74, 4.31), H, 4), (f, (0.21, 2.25), (0.45, 2.38), 0.78, 5), (g, (-0.74, 3.4), (-0.47, 3.47), H, 6), (g, (0.20, 5.4), (0.45, 5.31), 0.78, 7), (g, (-0.3, 8.0), (0.05, 8.32), pyr, 8)): crack(q, (a[0] * s, a[1]), (b[0] * s, b[1]), d, r * k)
    K.group = "lokal"; lantern(K, x, TZ, 8.80, 0.279, [(0.222, 9.40), (0.202, 9.80), (0.156, 10.20), (0.091, 11.0), (0.075, 11.70), (0.052, 12.60), (0.034, 13.42)], 0.62, 0.98, 0.84); K.box("lokal_white", x - 0.30, x + 0.30, 8.775, 8.815, TZ - 0.30, TZ + 0.30)


def peak(K):
    """Stepped base on the gable and the middle spire."""
    w, y, zb = 0.435, 10.203, -1.07; q0 = [(-w, y, 0), (w, y, 0), (w, y, zb), (-w, y, zb)]; z0, z1, h, y1 = -0.835, -0.215, 0.32, 10.60; q1 = [(-h, y1, z1), (h, y1, z1), (h, y1, z0), (-h, y1, z0)]
    for i in range(4): j = (i + 1) % 4; K.poly("lokal_cream", [q0[i], q0[j], q1[j], q1[i]], (sum(q0[i][0:1] + q0[j][0:1]), 1.0, (0, 0, -1, 0)[i]))
    for s in (1, -1):
        K.poly("lokal_cream", [(s * w, rake_y(w), 0), (s * w, y, 0), (s * w, y, zb), (s * w, rake_y(w), zb)], (s, 0, 0)); K.poly("lokal_cream", [(s * w, y, 0), (0, 10.546, 0), (0, 10.546, -0.17), (s * w, y, -0.05)], (s, 1, 0))
    K.poly("lokal_cream", [(-w, rake_y(w), zb), (w, rake_y(w), zb), (w, y, zb), (-w, y, zb)], (0, 0, -1)); K.poly("lokal_cream", [(-w, rake_y(w), zb), (w, rake_y(w), zb), (w, 9.0, zb), (-w, 9.0, zb)], (0, 0, -1))
    K.box("lokal_white", -h, h, y1, y1 + 0.03, z0, z1, "y")
    lantern(K, 0, -0.525, 10.63, 0.304, [(0.222, 11.20), (0.195, 11.50), (0.15, 11.75), (0.105, 12.10), (0.082, 12.56), (0.061, 13.42), (0.042, 14.30), (0.034, 14.97)], 0.59, 0.926, 0.803, 0.606)


def joint_pier(K, s):
    """Rusticated link between the front pilaster and the tower, with a small kite under its pointed coping."""
    x0, x1, z = 5.937, TX - 0.75, WALL; f = frame(K); K.group = "lokal"; cuts = [4.68 - 0.405 * i for i in range(12)]
    cop = Polygon([(x0, 5.0), (x1 + 0.05, 5.0), (x1 + 0.05, 5.13), (6.365, 5.13), (6.20, 5.345), (6.035, 5.13), (x0, 5.13)]); kite = Polygon([(6.20, 5.165), (6.035, 5.0), (6.105, 4.90), (6.165, 4.735), (6.235, 4.735), (6.295, 4.90), (6.365, 5.0)])
    face = box(x0, 0, x1, 5.0).difference(unary_union([box(0, y - 0.007, 9, y + 0.007) for y in cuts])); m = (lambda g: g) if s > 0 else flip
    f.plate("lokal_tan", m(face), z); f.quad("lokal_joint", s * x0, s * x1, 0, 5.0, z - 0.012); f.plate("lokal_cream", m(cop), z + 0.07, -1.0, keep=lambda u, v: abs(u) > x0 + 0.01)
    side = frame(K, s * x1, 0, "X" if s > 0 else "x")       # u runs towards the back on the right-hand side and towards the street on the left
    for y0, y1 in zip([-0.007] + [c for c in sorted(cuts)], sorted(cuts) + [5.0]): side.k.poly("lokal_tan", [(s * x1, y0 + 0.007, z), (s * x1, y1 - 0.007, z), (s * x1, y1 - 0.007, -1.0), (s * x1, y0 + 0.007, -1.0)], (s, 0, 0))
    xj = s * (x1 - 0.012); K.poly("lokal_joint", [(xj, 0, z), (xj, 5.0, z), (xj, 5.0, -1.0), (xj, 0, -1.0)], (s, 0, 0))
    K.group = "lokal_d"; f.plate("lokal_white", m(kite), z + 0.10, z); K.group = "lokal"
    b = frame(K, 0, -1.0, "z"); g = unary_union([box(SIDE, 0, x1, 5.02), box(SIDE, 5, x1 + 0.05, 5.13), box(SIDE, 5, x0, EY), Polygon([(6.365, 5.13), (6.20, 5.345), (6.035, 5.13)])]).difference(Polygon([(0, ROOF), (SIDE, ROOF - SLOPE * SIDE), (EX, EY), (0, rake_y(0))])); b.plate("lokal_cream", flip(g) if s > 0 else g, 0.0)


# ------------------------------------------------------------------ hall behind the front
PIERS = [-3.75 - 3.0 * i for i in range(7)]


def window(K, f, u):
    """Tall pointed light with a white grille of flat bars, set almost flush with the wall, under a pointed hood."""
    outer, glass = lancet(0.29, 3.60, 3.02, 0.90, 5), lancet(0.19, 3.43, 3.02, 0.96, 4); hood, hole = lancet(0.50, 3.92, 3.00, 3.00, 6), lancet(0.40, 3.74, 3.00, 2.9, 6)
    K.group = "lokal"; f.plate("lokal_white", move(outer.difference(glass), u), 0.030, lambda a, b: 0.006 if abs(a - u) < 0.20 and 0.95 < b < 3.44 else 0.0); f.plate("lokal_pane", move(glass, u), 0.006); K.group = "lokal_d"
    for i in range(9): f.box("lokal_white", u - 0.19, u + 0.19, 1.17 + 0.25 * i - 0.024, 1.17 + 0.25 * i + 0.024, 0.006, 0.024, "zxX")
    f.plate("lokal_white", move(hood.difference(hole), u), 0.065, 0.0, skip_foot=False)
    for s in (1, -1): f.box("lokal_white", u + s * 0.38, u + s * 0.52, 2.95, 3.005, 0, 0.085, "z"); f.box("lokal_cream", u + s * 0.405, u + s * 0.495, 0.92, 2.95, 0, 0.03, "zy")
    f.box("lokal_white", u - 0.34, u + 0.34, 0.83, 0.90, 0, 0.08, "z")


def hall(K):
    K.group = "lokal"; back = REAR + 0.45
    for s in (1, -1):
        f = frame(K, s * SIDE, 0, "X" if s > 0 else "x"); U = lambda z: -s * z       # u grows towards the back on the right-hand side
        west_door = s < 0; places = [U(p - d) for p in PIERS[:6] for d in (0.80, 2.20) if not (west_door and p == PIERS[4])]
        holes = [box(U(-17.25) - 0.75, FLOOR, U(-17.25) + 0.75, 2.75)] if west_door else []
        lo, hi = sorted((U(-1.0), U(back))); f.plate("lokal_tan", box(lo, 0, hi, 4.5).difference(unary_union(holes)), 0.0)
        for u in places: window(K, f, u)
        K.group = "lokal"; f.box("lokal_cream", lo, hi, 0.0, 0.42, 0.0, 0.05, "zyxX")
        K.poly("lokal_cream", [f.p(lo, 4.5, 0), f.p(hi, 4.5, 0), f.p(hi, 4.5, 0.44), f.p(lo, 4.5, 0.44)], (0, -1, 0)); f.box("lokal_cream", lo, hi, 4.5, 4.95, 0.36, 0.44, "yxXz"); f.quad("lokal_joint", lo, hi, 4.72, 5.03, 0.09)
        K.poly("lokal_joint", [f.p(lo, 4.72, 0.09), f.p(hi, 4.72, 0.09), f.p(hi, 4.72, 0.36), f.p(lo, 4.72, 0.36)], (0, 1, 0))
        K.poly("lokal_cream", [f.p(lo, 4.72, 0.36), f.p(hi, 4.72, 0.36), f.p(hi, 4.95, 0.36), f.p(lo, 4.95, 0.36)], (-s, 0, 0))
        e = (s * 5.47, ROOF - SLOPE * 5.47); q = [(e[0], e[1], -1.0), (e[0], e[1], back), (0, ROOF, back), (0, ROOF, -1.0)]; parts.slope(K, "lokal_sheeting", q if s < 0 else [q[1], q[0], q[3], q[2]])
        K.poly("lokal_sheeting", [(0, ROOF + 0.035, -1.0), (0, ROOF + 0.035, back), (s * 0.24, ROOF + 0.035 - 0.24 * SLOPE, back), (s * 0.24, ROOF + 0.035 - 0.24 * SLOPE, -1.0)], (s * 0.5, 1, 0))
        # rows of roofing screws at every purlin and the pressed lines of the ridge flashing, both plain to see from the street
        K.group = "lokal_d"; C = math.cos(math.atan(SLOPE)); on = lambda d, h=0.006: (s * (d * C + h * C * SLOPE), ROOF - d * C * SLOPE + h * C)
        for j in range(1, 9):
            (xa, ya), (xb, yb) = on(0.83 * j - 0.022), on(0.83 * j + 0.022)
            for i in range(int((-1.1 - back) / 0.2)): z = -1.15 - 0.2 * i; K.poly("lokal_screw", [(xb, yb, z), (xb, yb, z - 0.085), (xa, ya, z - 0.085), (xa, ya, z)], (s * SLOPE, 1, 0))
        for i in range(int((-1.1 - back) / 0.25)): z = -1.2 - 0.25 * i; (xa, ya), (xb, yb) = on(0.31, 0.004), on(7.05, 0.004); K.poly("lokal_rib", [(xb, yb, z), (xb, yb, z - 0.022), (xa, ya, z - 0.022), (xa, ya, z)], (s * SLOPE, 1, 0))
        for d in (0.18, 0.265, 0.45): (xa, ya), (xb, yb) = on(d - 0.007, 0.040 if d < 0.30 else 0.006), on(d + 0.007, 0.040 if d < 0.30 else 0.006); K.poly("lokal_screw", [(xb, yb, -1.0), (xb, yb, back), (xa, ya, back), (xa, ya, -1.0)], (s * SLOPE, 1, 0))
        K.group = "lokal"
        # back of the front parapet and the rear parapet
        for z, n in ((-1.0, -1), (back, 1)): K.poly("lokal_eave", [(s * 5.35, ROOF - SLOPE * 5.35, z), (0, ROOF, z), (0, rake_y(0) if n < 0 else 10.52, z), (s * (EX if n < 0 else 5.35), EY if n < 0 else 6.11, z)], (0, 0, n))
        K.group = "lokal_d"
        for i, p in enumerate(PIERS):
            u = U(p); f.box("lokal_cream", u - 0.13, u + 0.13, 0.42, 3.80, 0, 0.045, "zyY"); prof = [(0, 4.5), (0.43, 4.5), (0.43, 4.43), (0.33, 4.34), (0.25, 4.20), (0.24, 4.08), (0, 4.08)]
            for a in (-0.15, 0.15): K.poly("lokal_cream", [f.p(u + a, v, d) for d, v in prof], (a * f.u[0], 0, a * f.u[1]))
            for (d0, v0), (d1, v1) in zip(prof[1:], prof[2:]): K.poly("lokal_cream", [f.p(u - 0.15, v0, d0), f.p(u + 0.15, v0, d0), f.p(u + 0.15, v1, d1), f.p(u - 0.15, v1, d1)], (s, -0.6, 0))
            f.box("lokal_white", u - 0.20, u + 0.20, 4.03, 4.08, 0, 0.29, "z"); f.box("lokal_white", u - 0.17, u + 0.17, 3.98, 4.03, 0, 0.25, "zY"); f.box("lokal_white", u - 0.07, u + 0.07, 3.80, 3.98, 0, 0.13, "zY")
            if i < 6 and not (west_door and i == 4): c = U(p - 1.5); f.plate("lokal_white", Polygon([(c - 0.025, 3.02), (c + 0.025, 3.02), (c + 0.065, 3.74), (c - 0.065, 3.74)]), 0.05, 0.0)
        K.group = "lokal"
    # rear gable. No photo shows this side below the parapet: plain wall with corner piers, coping and downpipes
    f = frame(K, 0, REAR, "z"); out = mirrored([(5.85, 0.0), (5.85, 6.11), (5.35, 6.11)], (0, 10.52)); top = lambda x: 10.30 - (10.30 - 5.89) / 5.35 * abs(x) - 0.05; cuts = [box(x - 0.007, 0.42, x + 0.007, top(x)) for x in (-3.3, -1.1, 1.1, 3.3)] + [box(-5.35, 4.72, 5.35, 4.734)]        # plaster joints as on the front
    f.plate("lokal_tan", out.difference(unary_union([box(5.35, -1, 6, 7), box(-6, -1, -5.35, 7)] + cuts)), 0.0); [f.quad("lokal_joint", x - 0.16, x + 0.16, 0.42, top(x) - 0.12, -0.010) for x in (-3.3, -1.1, 1.1, 3.3)]; f.quad("lokal_joint", -5.35, 5.35, 4.58, 4.88, -0.012)
    for s in (1, -1):
        f.box("lokal_cream", s * 5.35, s * 5.85, 0, 6.11, -0.45, 0.06, "y"); K.poly("lokal_cream", [(s * 5.35, 6.11, REAR + 0.45), (s * 5.35, 6.11, REAR - 0.09), (0, 10.52, REAR - 0.09), (0, 10.52, REAR + 0.45)], (s * 0.6, 1, 0))
        K.poly("lokal_cream", [(s * 5.35, 6.11, REAR - 0.09), (0, 10.52, REAR - 0.09), (0, 10.30, REAR - 0.09), (s * 5.35, 5.89, REAR - 0.09)], (0, 0, -1)); K.poly("lokal_cream", [(s * 5.35, 5.89, REAR - 0.09), (0, 10.30, REAR - 0.09), (0, 10.30, REAR), (s * 5.35, 5.89, REAR)], (-s * 0.6, -1, 0))
        parts.downspout(K, s * 5.2, REAR - 0.07, 0.05, 5.6, 0.05, "lokal_cream")
    f.box("lokal_cream", -5.35, 5.35, 0, 0.42, 0, 0.05, "zyxX")
    porch(K)


def porch(K):
    """Side entrance on the west, under a flat canopy, with steps at both ends of a small landing."""
    x0, x1, z0, z1 = -6.75, -SIDE, -18.75, -15.75; f = frame(K, x1, 0, "x"); zc = (z0 + z1) / 2; K.group = "lokal"
    for a, b in ((-0.70, -0.004), (0.004, 0.70)): f.quad("lokal_door", zc + a, zc + b, FLOOR, 2.70, -0.08); K.group = "lokal_d"; [f.box("lokal_door", zc + a + 0.12, zc + b - 0.12, p, q, -0.08, -0.06, "z") for p, q in ((0.55, 1.30), (1.45, 2.55))]; K.group = "lokal"
    f.quad("lokal_joint", zc - 0.01, zc + 0.01, FLOOR, 2.70, -0.085)
    f.plate("lokal_white", box(zc - 0.82, FLOOR, zc + 0.82, 2.82).difference(box(zc - 0.70, 0, zc + 0.70, 2.70)), 0.04, -0.09, keep=lambda u, v: v > FLOOR + 0.01)
    K.box("lokal_ramp", x0, x1, 0, FLOOR, z0 + 0.35, z1 - 0.35, "yX"); K.box("lokal_cream", x0 - 0.10, x0, 0, 1.15, z0 + 0.35, z1 - 0.35, "y"); K.box("lokal_white", x0 - 0.13, x0 + 0.03, 1.15, 1.21, z0 + 0.32, z1 - 0.32)
    K.group = "COL"; K.poly("none", [(x0, FLOOR, z0 + 0.35), (x1, FLOOR, z0 + 0.35), (x1, FLOOR, z1 - 0.35), (x0, FLOOR, z1 - 0.35)], (0, 1, 0)); K.group = "lokal"
    for s, z in ((1, z1 - 0.35), (-1, z0 + 0.35)):
        for i in range(2): h = FLOOR * (2 - i) / 3; K.box("lokal_ramp", x0, x1, 0, h, z + s * 0.30 * i, z + s * 0.30 * (i + 1), "yX" + ("z" if s > 0 else "Z"))
        g = K.group; K.group = "COL"; K.poly("none", [(x0, FLOOR, z), (x1, FLOOR, z), (x1, 0, z + s * 0.75), (x0, 0, z + s * 0.75)], (0, 1, 0)); K.group = g
    K.box("lokal_sheet", x0 - 0.25, x1, 3.02, 3.06, z0 - 0.05, z1 + 0.05); K.box("lokal_cream", x0 - 0.27, x0 - 0.23, 2.92, 3.08, z0 - 0.07, z1 + 0.07); [K.box("lokal_cream", x0 - 0.23, x1 - 0.002, 2.925, 3.075, z - 0.018, z + 0.018, "x") for z in (z0 - 0.05, z1 + 0.05)]
    for z in (z0 + 0.42, zc, z1 - 0.42): K.tube("lokal_steel", (x0 - 0.05, 1.21, z), (x0 - 0.05, 3.02, z), 0.025, 6)


# ------------------------------------------------------------------ garden inside the wall
def garden(K):
    K.group = "lokal"; cx, cz = PLANTER; ring = Point(cx, cz).buffer(2.2, 16); inner = box(-8.30, 1.0, 8.30, 5.60)
    frame_ = unary_union([box(-9.20, 0.0, 9.20, 6.50).buffer(-0.45).buffer(0.45, 5), box(-9.20, -1.0, -8.30, 2.0), box(8.30, -1.0, 9.20, 2.0), box(-9.20, -21.9, -6.90, -1.0), box(6.70, -21.9, 9.20, -1.0), box(-14.9, -12.0, -9.0, -8.0), box(9.0, -12.0, 15.3, -8.0)]).difference(box(-8.30, -1.0, 8.30, 5.60)); axis = unary_union([ring, box(-0.85, 1.75, 0.85, 4.2), Polygon([(-1.95, 6.9), (1.95, 6.9), (1.15, 8.3), (0.80, FENCE + 0.1), (-0.80, FENCE + 0.1), (-1.15, 8.3)])])
    towers = unary_union([box(s * TX - 0.80, TZ - 0.80, s * TX + 0.80, TZ + 0.80) for s in (1, -1)]); path = frame_.union(axis).difference(towers); K.prism("lokal_path", path, 0.0, 0.06); K.group = "COL"; K.flat("none", path, 0.06); K.group = "lokal"; K.flat("lokal_lawn", box(-6.9, -21.9, -5.40, -2.6).union(box(5.40, -21.9, 6.7, -2.6)).difference(box(-6.9, -19.2, -5.3, -15.3)).difference(towers), 0.05); K.group = "lokal"; K.flat("lokal_crazy", inner.difference(box(-9, 0, 9, 1.9)).difference(axis), 0.03)
    slabs = unary_union([box(x - 1.95, z - 1.95, x + 1.95, z + 1.95) for x, z in SHEDS])
    lawn = unary_union([box(-14.85, 6.0, 13.35, FENCE - 0.10), box(-14.85, -8.0, -9.2, 6.6), box(9.2, -8.0, 13.3, 6.6), box(12, -8, 15.4, 4.3), box(-14.85, -24.0, -9.2, -12.0), box(9.2, -13.0, 15.6, -12.0)]).difference(path).difference(slabs); K.flat("lokal_lawn", lawn, 0.035)
    # round planter: tan drum with a cream rim, clipped ring hedge, second rim, soil in the middle
    P = lambda r0, r1: Point(cx, cz).buffer(r1, 10).difference(Point(cx, cz).buffer(r0, 10)) if r0 else Point(cx, cz).buffer(r1, 10)
    K.prism("lokal_terra", P(0, 1.45), 0.06, 0.29, topmat="lokal_lawn"); K.prism("lokal_white", P(1.37, 1.48), 0.29, 0.345); K.prism("lokal_white", P(1.09, 1.17), 0.29, 0.355)
    n = 40
    for i in range(n):          # the hedge is clipped with slightly uneven, rounded shoulders
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; w = lambda t, k: 0.012 * math.sin(7 * t + k) + 0.010 * math.sin(17 * t + 2 * k)
        prof = lambda t: [(1.18, 0.30), (1.175 + w(t, 1), 0.44), (1.22, 0.53 + w(t, 2)), (1.30, 0.54 + w(t, 3)), (1.355 + w(t, 4), 0.45), (1.36, 0.30)]
        A, B = prof(a), prof(b)
        for (r0, y0), (r1, y1), (q0, v0), (q1, v1) in zip(A, A[1:], B, B[1:]):
            m = (a + b) / 2; o = (y1 - y0, -(r1 - r0)); o = (-o[0], -o[1]); K.poly("lokal_hedge", [(cx + r0 * math.cos(a), y0, cz + r0 * math.sin(a)), (cx + q0 * math.cos(b), v0, cz + q0 * math.sin(b)), (cx + q1 * math.cos(b), v1, cz + q1 * math.sin(b)), (cx + r1 * math.cos(a), y1, cz + r1 * math.sin(a))], (o[0] * math.cos(m), o[1], o[0] * math.sin(m)), smooth=True)
    approach(K)


def approach(K):
    """Landing at the door with a mat and two steps on the axis, a long ramp to each side, beds between the ramps and the wall."""
    zb, zf, w, end = 0.45, 1.90, 1.45, 8.30; G = "lokal_ramp"
    K.poly(G, [(-w, FLOOR, BAY), (w, FLOOR, BAY), (w, FLOOR, zf), (-w, FLOOR, zf)], (0, 1, 0)); K.box(G, -0.985, 0.985, FLOOR, 0.39, BAY - 0.12, BAY + 0.16, "yz")
    K.box(G, -0.85, 0.85, 0.06, 0.205, zf, zf + 0.33, "yz"); K.poly("lokal_terra", [(-w, 0, zf), (w, 0, zf), (w, FLOOR, zf), (-w, FLOOR, zf)], (0, 0, 1))
    for s in (1, -1):
        K.box("lokal_terra", s * 0.85, s * 0.97, 0.0, 0.40, zf + 0.001, zf + 0.42, "yz"); K.poly(G, [(s * w, FLOOR, zb), (s * end, 0.062, zb), (s * end, 0.062, zf), (s * w, FLOOR, zf)], (0, 1, 0))
        for z, n in ((zf, 1), (zb, -1)): K.poly("lokal_terra", [(s * w, 0, z), (s * end, 0, z), (s * end, 0.062, z), (s * w, FLOOR, z)], (0, 0, n))
        K.poly("lokal_terra", [(s * w, 0, BAY), (s * w, 0, zb), (s * w, FLOOR, zb), (s * w, FLOOR, BAY)], (s, 0, 0)); K.poly("soil", [(s * w, 0.05, WALL), (s * end, 0.05, WALL), (s * end, 0.05, zb), (s * w, 0.05, zb)], (0, 1, 0))
        # terracotta planters with a white coping beside the door, open steel rails along the ramp and down the steps
        x0, x1 = sorted((s * 1.08, s * 1.96)); K.box("lokal_terra", x0, x1, 0.05, 0.61, WALL + 0.02, 0.44, "yYz"); parts.ring(K, "lokal_white", x0 - 0.02, x1 + 0.02, WALL + 0.02, 0.46, 0.61, 0.73, 0.10); K.poly("soil", [(x0 + 0.05, 0.66, WALL + 0.06), (x1 - 0.05, 0.66, WALL + 0.06), (x1 - 0.05, 0.66, 0.40), (x0 + 0.05, 0.66, 0.40)], (0, 1, 0)); K.group = "lokal_d"
        y = lambda x: FLOOR - (FLOOR - 0.062) * max(0.0, (x - w) / (end - w)); zr = zf - 0.05; xs = [1.0, 2.9, 4.6, 6.3, 8.05]
        for h, r in ((0.80, 0.022), (0.60, 0.019)):
            pipe(K, "lokal_steel", [(s * end, y(end) + h - 0.10, zr), (s * 8.05, y(8.05) + h, zr), (s * w, FLOOR + h, zr), (s * 0.91, FLOOR + h, zr), (s * 0.91, FLOOR + h, zr + 0.10), (s * 0.91, 0.06 + h, zr + 0.72)], r, 6)
        pipe(K, "lokal_steel", [(s * 0.91, 0.86, zr + 0.72), (s * 0.91, 0.84, zr + 0.88), (s * 0.91, 0.68, zr + 0.88), (s * 0.91, 0.66, zr + 0.72)], 0.021, 6)
        for x in xs: K.tube("lokal_steel", (s * x, y(x), zr), (s * x, y(x) + 0.80, zr), 0.02, 6)
        K.tube("lokal_steel", (s * 0.91, 0.06, zr + 0.66), (s * 0.91, 0.88, zr + 0.66), 0.02, 6); K.group = "lokal"
        g = K.group; K.group = "COL"; K.poly("none", [(s * w, FLOOR, zb), (s * end, 0.06, zb), (s * end, 0.06, zf), (s * w, FLOOR, zf)], (0, 1, 0)); K.group = g
    g = K.group; K.group = "COL"; K.poly("none", [(-w, FLOOR, BAY), (w, FLOOR, BAY), (w, FLOOR, zf), (-w, FLOOR, zf)], (0, 1, 0)); K.poly("none", [(-0.85, FLOOR, zf), (0.85, FLOOR, zf), (0.85, 0.06, zf + 0.62), (-0.85, 0.06, zf + 0.62)], (0, 1, 0)); K.group = g
    K.poly("lokal_mat", [(-w, FLOOR + 0.012, 0.50), (w, FLOOR + 0.012, 0.50), (w, FLOOR + 0.012, 1.80), (-w, FLOOR + 0.012, 1.80)], (0, 1, 0))          # grey runner from one ramp to the other, as in g1.jpg; the older photos show a green mat here
    for z, n in ((1.80, 1), (0.50, -1)): K.poly("lokal_mat", [(-w, FLOOR, z), (w, FLOOR, z), (w, FLOOR + 0.012, z), (-w, FLOOR + 0.012, z)], (0, 0, n))
    for s in (1, -1):
        e = 8.10; ye = FLOOR - (FLOOR - 0.062) * (e - w) / (end - w); K.poly("lokal_mat", [(s * w, FLOOR + 0.012, 0.50), (s * e, ye + 0.012, 0.50), (s * e, ye + 0.012, 1.80), (s * w, FLOOR + 0.012, 1.80)], (0, 1, 0)); K.poly("lokal_mat", [(s * e, ye, 0.50), (s * e, ye, 1.80), (s * e, ye + 0.012, 1.80), (s * e, ye + 0.012, 0.50)], (s, 0, 0))
        for z, n in ((1.80, 1), (0.50, -1)): K.poly("lokal_mat", [(s * w, FLOOR, z), (s * e, ye, z), (s * e, ye + 0.012, z), (s * w, FLOOR + 0.012, z)], (0, 0, n))
    for s in (1, -1):          # potted crotons stand beside the steps (the plants come from the plants module)
        K.group = "lokal_d"
        with K.transform(lambda x, y, z: (x + s * 1.27, y + 0.03, z + 2.22)): lathe(K, "lokal_pot", [(0.15, 0), (0.198, 0.33), (0.225, 0.33), (0.225, 0.38), (0.205, 0.38), (0.202, 0.35)], 14); K.poly("soil", [(0.204 * math.cos(2 * math.pi * i / 14), 0.352, 0.204 * math.sin(2 * math.pi * i / 14)) for i in range(14)], (0, 1, 0))
        K.group = "lokal"
    # notice board right of the door: black panel under a rounded white pediment
    f = frame(K); z = WALL - 0.02; cap = Polygon([(2.79, 2.23)] + [(2.79 + 0.98 * i / 8, 2.32 + 0.105 * math.sin(math.pi * i / 8)) for i in range(9)] + [(3.77, 2.23)]); f.box("lokal_white", 2.815, 3.745, 0.80, 2.24, z, z + 0.075, "z"); f.plate("lokal_white", cap, z + 0.14, z); f.box("lokal_white", 2.76, 3.80, 0.70, 0.80, z, z + 0.15, "z")
    K.group = "lokal_d"; f.quad("lokal_pane", 2.87, 3.69, 0.87, 2.17, z + 0.078); f.box("lokal_iron", 2.86, 3.70, 1.50, 1.515, z + 0.076, z + 0.088, "z"); K.group = "lokal"


# ------------------------------------------------------------------ lot wall, gate, lamps
def pillar(K, x, z, top=1.80, w=0.18):
    """Wall pillar: shaft with a sunk channel on the street and garden sides, moulded shoulder, head arched towards all four sides
    (the four arches meet on the diagonals)."""
    y0 = top - 0.26; h = w - 0.03; q = lambda t: (w * max(0.0, math.cos(t)) ** 0.62, y0 + 0.10 + 0.16 * max(0.0, math.sin(t)) ** 0.72); arch = Polygon([(-w, y0), (w, y0)] + [q(math.pi / 2 * i / 7) for i in range(8)] + [(-a, b) for a, b in (q(math.pi / 2 * i / 7) for i in range(6, -1, -1))]); eye = slot(0.062, top - 0.075, y0 + 0.02, 4)
    K.group = "lokal"; K.box("lokal_white", x - h - 0.015, x + h + 0.015, y0 - 0.05, y0, z - h - 0.015, z + h + 0.015, "Y"); K.poly("lokal_white", [(x - w, y0, z - w), (x + w, y0, z - w), (x + w, y0, z + w), (x - w, y0, z + w)], (0, -1, 0))
    for side in "XxZz":
        f = frame(K, x, z, side); open_ = box(-0.065, 0.10, 0.065, y0 - 0.10); street = side in "Zz"
        f.plate("lokal_cream", box(-h, 0, h, y0 - 0.05).difference(open_) if street else box(-h, 0, h, y0 - 0.05), h, h - 0.02 if street else None, keep=lambda u, v: abs(u) < 0.07)
        if street: f.quad("lokal_white", -0.065, 0.065, 0.10, y0 - 0.10, h - 0.02)
        f.plate("lokal_white", arch.difference(eye), w, lambda u, v: w - 0.035 if abs(u) < 0.07 and v < top - 0.07 else abs(u), keep=lambda u, v: v > y0 + 0.001 and abs(u) < w - 0.001); K.group = "lokal_d"; f.plate("lokal_eave", eye, w - 0.035); K.group = "lokal"


def gate_lantern(K, x, z, y):
    K.group = "lokal_d"; stack(K, "lokal_iron", x, z, [(0.0, y), (0.07, y), (0.055, y + 0.03), (0.025, y + 0.07), (0.05, y + 0.13), (0.06, y + 0.15)]); stack(K, "lokal_glass", x, z, [(0.045, y + 0.15), (0.072, y + 0.37)]); stack(K, "lokal_iron", x, z, [(0.070, y + 0.37), (0.095, y + 0.371), (0.085, y + 0.39), (0.045, y + 0.46), (0.022, y + 0.48), (0.018, y + 0.52), (0.0, y + 0.55)])
    for a in (1, -1):
        for b in (1, -1): K.tube("lokal_iron", (x + a * 0.047, y + 0.15, z + b * 0.047), (x + a * 0.075, y + 0.37, z + b * 0.075), 0.007, 4)
    K.group = "lokal"


def lot_wall(K, p, q, arches=True, hoops=True, ends="xX"):
    """Low wall from p to q with coping, arched relief panels between small squares, and a rail of hoops in three heights."""
    p, q = np.array(p, float), np.array(q, float); L = float(np.linalg.norm(q - p)); u = (q - p) / L; T = lambda x, y, z: (p[0] + x * u[0] - z * u[1], y, p[1] + x * u[1] + z * u[0])
    with K.transform(T):
        K.group = "lokal"; f = frame(K); K.poly("lokal_tan", [(0, 0, 0.09), (L, 0, 0.09), (L, 0.77, 0.09), (0, 0.77, 0.09)], (0, 0, 1)); K.poly("lokal_cream", [(0, 0, -0.09), (L, 0, -0.09), (L, 0.77, -0.09), (0, 0.77, -0.09)], (0, 0, -1)); K.box("lokal_cream", 0, L, 0.77, 0.87, -0.14, 0.14, ends); K.group = "lokal_d"
        if arches:
            K.box("lokal_cream", 0, L, 0.0, 0.09, 0.09, 0.115, "xXzy")
            n = max(1, round(L / 0.66)); step = L / n
            for i in range(n):
                c = step * (i + 0.5); a = slot(0.115, 0.68, 0.16, 5); b = slot(0.075, 0.64, 0.16, 5); f.plate("lokal_cream", move(a.difference(b), c), 0.115, 0.09); f.plate("lokal_white", move(b, c), 0.096)
                if i < n - 1: x = c + step / 2; f.plate("lokal_cream", box(x - 0.075, 0.18, x + 0.075, 0.60).difference(box(x - 0.045, 0.21, x + 0.045, 0.57)), 0.105, 0.09); f.box("lokal_cream", x - 0.02, x + 0.02, 0.40, 0.45, 0.09, 0.105, "z")
        if hoops:
            n = max(2, round(L / 0.173)); step = L / n; r = 0.0052
            for i in range(n):
                x = step * (i + 0.5); h = (1.70, 1.58, 1.475, 1.58)[i % 4]; y = h - 0.055; c = [(x + 0.055 * math.cos(math.pi * k / 4), y + 0.055 * math.sin(math.pi * k / 4), 0) for k in range(5)]
                pipe(K, "lokal_rail", [(x + 0.055, 0.87, 0)] + c + [(x - 0.055, 0.87, 0)], r, 3)
                if i % 4 == 0: K.tube("lokal_rail", (x, 0.87, 0), (x, 1.84, 0), 0.007, 3)
            for y in (0.925, 1.39): K.box("lokal_rail", 0, L, y - 0.007, y + 0.007, -0.010, 0.010, "xX")
    K.group = "lokal"


def fence(K):
    xs = [-11.95, -8.955, -5.985, -3.015]; z = FENCE
    for x in xs + [-x for x in xs]: pillar(K, x, z)
    for s in (1, -1): pillar(K, s * 0.90, z, 1.95); gate_lantern(K, s * 0.90, z, 1.95)
    edge = [-13.73] + xs + [-0.90]
    for a, b in zip(edge, edge[1:]): lot_wall(K, (a + 0.15 * (a > -13), z), (b - 0.15, z), ends="xX" if a > -13 else "X")
    edge = [0.90, 3.015, 5.985, 8.955, 11.95, 13.90]
    for a, b in zip(edge, edge[1:]): lot_wall(K, (a + 0.15, z), (b - 0.15, z))
    pillar(K, 13.90, z)
    K.box("lokal_tan", -15.20, -13.73, 0, 1.86, z - 0.10, z + 0.10, "y"); K.box("lokal_cream", -15.24, -13.69, 1.86, 1.93, z - 0.14, z + 0.14)
    K.group = "lokal_d"; f = frame(K, 0, z + 0.10); [crack(f, a, b, 0.0, k, 0.07, 0.0022) for a, b, k in (((-14.95, 1.62), (-14.25, 1.72), 31), ((-14.25, 1.72), (-13.95, 1.66), 32), ((-14.62, 1.70), (-14.50, 1.36), 33), ((-14.05, 1.55), (-13.78, 1.44), 34))]; K.group = "lokal"
    # west side along the road: plain low wall, then the double sheet gate of the side entrance, standing open
    w = [z, 7.85, 4.70, 1.55, -1.60, -5.05]; X = -15.0; g0, g1 = SIDE_GATE
    for i, (a, b) in enumerate(zip(w, w[1:])): lot_wall(K, (X, b + 0.15), (X, a - 0.15), arches=False, hoops=i > 2)
    for a in w[1:]: pillar(K, X, a)
    for a in (g0, g1): pillar(K, X, a, 1.95)
    pillar(K, X, -17.40); lot_wall(K, (X, -26.5), (X, -17.55), arches=False, hoops=False); K.group = "lokal"
    for a, b in ((-5.20, g0 + 0.15), (g1 - 0.15, -17.25)): K.box("lokal_gate", X - 0.012, X + 0.012, 0.06, 1.74, a, b); K.box("lokal_steel", X - 0.03, X + 0.03, 1.74, 1.78, a, b); K.box("lokal_cream", X - 0.09, X + 0.09, 0, 0.06, a, b, "yzZ")
    for zh, d in ((g0 - 0.18, -1), (g1 + 0.18, 1)):          # leaves of the side gate, folded back into the lot
        K.group = "lokal"; K.box("lokal_iron", X + 0.07, X + 2.19, 0.11, 1.29, zh - 0.012, zh + 0.012); K.group = "lokal_d"
        for y in (0.10, 1.28, 1.80): K.box("lokal_iron", X + 0.06, X + 2.20, y, y + 0.03, zh - 0.02, zh + 0.02)
        for i in range(13): x = X + 0.08 + 2.09 * i / 12; K.box("lokal_iron", x - 0.008, x + 0.008, 1.30, 1.88, zh - 0.008, zh + 0.008, "y")
    K.group = "lokal"
    # east side: plain wall with the bends seen from above, no pillars known there
    line = LineString([(13.90, z - 0.1), (13.6, 7.9), (13.35, 6.2), (15.4, 4.6), (15.6, 1.7), (16.0, -14.0), (16.3, -27.5)]); K.group = "lokal"          # one piece, closed at the bends
    K.prism("lokal_tan", line.buffer(0.09, cap_style=2, join_style=2), -0.3, 0.77); K.prism("lokal_cream", line.buffer(0.14, cap_style=2, join_style=2), 0.77, 0.87, bottom=True)
    gate(K)


def gate(K):
    """Double gate on the axis, black sheet below and bars above, both leaves swung into the lot."""
    z = FENCE; w = 0.688; t = math.radians(94)
    for s in (1, -1):
        c, q = -s * math.cos(t), -math.sin(t); hx = s * 0.70
        with K.transform(lambda a, y, b: (hx + a * c - b * q, y, z - 0.03 + a * q + b * c)):
            K.group = "lokal"; K.box("lokal_iron", 0.012, w - 0.012, 0.10, 1.17, -0.012, 0.012); K.group = "lokal_d"
            for a in (0, w - 0.03): K.box("lokal_iron", a, a + 0.03, 0.08, 1.715, -0.018, 0.018)
            for y in (0.08, 1.155, 1.27, 1.69): K.box("lokal_iron", 0.004, w - 0.004, y, y + 0.022, -0.016, 0.016)
            for i in range(1, 6): x = w * i / 6; K.box("lokal_iron", x - 0.006, x + 0.006, 1.17, 1.80, -0.006, 0.006, "y")
            for b in (-1, 1): K.box("lokal_steel", w - 0.10, w - 0.06, 0.92, 0.95, b * 0.012, b * 0.03)
            parts.col(K, 0, w, 0, 1.8, -0.03, 0.03)
    K.box("lokal_floor", -0.72, 0.72, 0.0, 0.05, z - 0.18, z + 0.20, "y"); K.group = "lokal"


def lamp_post(K, x, z, yaw=0.0):
    """Slate-grey post with two six-sided lanterns under bell-shaped hoods, on scrolled arms."""
    c, s = math.cos(yaw), math.sin(yaw); K.group = "lokal_d"; m = "lokal_lamp"
    with K.transform(lambda a, y, b: (x + a * c - b * s, y, z + a * s + b * c)):
        lathe(K, m, [(0.12, 0), (0.12, 0.10), (0.105, 0.10), (0.08, 0.30), (0.066, 0.30), (0.060, 0.42), (0.080, 0.42), (0.080, 0.46), (0.058, 0.46), (0.035, 2.594), (0.046, 2.594), (0.046, 2.625), (0.030, 2.625), (0.044, 2.75), (0.073, 2.765), (0.073, 2.78), (0.040, 2.81), (0.037, 2.83), (0.028, 2.835), (0.037, 2.935), (0.050, 2.935), (0.050, 3.015), (0.030, 3.035), (0.0, 3.053)])
        for t in (1, -1):
            pipe(K, m, [(t * a, y, 0) for a, y in ((0.04, 2.985), (0.085, 3.025), (0.137, 3.037), (0.21, 3.016), (0.273, 2.967), (0.337, 2.944), (0.385, 2.965), (0.408, 3.01), (0.410, 3.065))], 0.017, 6); pipe(K, m, [(t * a, y, 0) for a, y in ((0.255, 2.965), (0.19, 2.924), (0.131, 2.916), (0.088, 2.948), (0.098, 2.994), (0.137, 3.002), (0.158, 2.976), (0.137, 2.953))], 0.010, 4)
            with K.transform(lambda a, y, b, t=t: (a + t * 0.41, y, b)):
                lathe(K, m, [(0.022, 3.055), (0.034, 3.06), (0.034, 3.075), (0.046, 3.12), (0.062, 3.135), (0.062, 3.142)], 6, False); lathe(K, "lokal_glass", [(0.056, 3.142), (0.128, 3.362)], 6, False)
                lathe(K, m, [(0.120, 3.355), (0.152, 3.355), (0.152, 3.366), (0.130, 3.385), (0.104, 3.405), (0.090, 3.43), (0.078, 3.455), (0.055, 3.478), (0.034, 3.488), (0.034, 3.503), (0.012, 3.506), (0.012, 3.524), (0.0, 3.532)], 6, False)
                for i in range(6): q = math.pi * i / 3; K.tube(m, (0.058 * math.cos(q), 3.14, 0.058 * math.sin(q)), (0.131 * math.cos(q), 3.362, 0.131 * math.sin(q)), 0.0065, 4)
    K.group = "lokal"


# ------------------------------------------------------------------ shelters and the other buildings on the lot
def shelter(K, x, z, room=False):
    """Open waiting shed: low pyramid roof of cream sheet over a tan fascia, four slim posts on a raised concrete slab, benches on two sides.
    `room`: walled up between the posts, as the second shed in the east is in g1.jpg."""
    h, y0, y1 = 1.97, 2.32, 2.62; K.group = "lokal"
    for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1)): e = h + 0.09; p = [(x + e * a - t * e * b, y1, z + e * b + t * e * a) for t in (-1, 1)]; parts.slope(K, "lokal_sheeting", [*p, (x, 3.25, z)]); K.poly("lokal_eave", [(x + h * a - h * b, y0, z + h * b + h * a), (x + h * a + h * b, y0, z + h * b - h * a), (x + h * a + h * b, y1, z + h * b - h * a), (x + h * a - h * b, y1, z + h * b + h * a)], (a, 0, b))
    e = h + 0.09; K.flat("lokal_cream", box(x - e, z - e, x + e, z + e).difference(box(x - h, z - h, x + h, z + h)), y1, -1); K.poly("lokal_cream", [(x - h, y0, z - h), (x + h, y0, z - h), (x + h, y0, z + h), (x - h, y0, z + h)], (0, -1, 0)); K.box("lokal_floor", x - 1.95, x + 1.95, 0, 0.14, z - 1.95, z + 1.95, "y"); out = 1 if x > 0 else -1; K.group = "COL"; K.poly("none", [(x - 1.95, 0.14, z - 1.95), (x + 1.95, 0.14, z - 1.95), (x + 1.95, 0.14, z + 1.95), (x - 1.95, 0.14, z + 1.95)], (0, 1, 0)); K.group = "lokal"
    if room: parts.col(K, x - 1.66, x + 1.66, 0, 2.6, z - 1.66, z + 1.66)
    else: parts.col(K, *sorted((x + out * 0.94, x + out * 1.45)), 0.14, 1.0, z - 1.40, z + 1.40); parts.col(K, x - out * 0.27 - 1.05, x - out * 0.27 + 1.05, 0.14, 1.0, z - 1.45, z - 0.94)
    for a in (1, -1):
        for b in (1, -1):
            px, pz = x + a * 1.62, z + b * 1.62; K.group = "lokal"; K.box("lokal_eave", px - 0.055, px + 0.055, 0.14, y0, pz - 0.055, pz + 0.055, "yY"); K.group = "lokal_d"
            for u, w in ((-a, 0), (0, -b)): pipe(K, "lokal_iron", [(px + u * r, y, pz + w * r) for r, y in ((0.055, 1.98), (0.13, 2.01), (0.21, 2.10), (0.25, 2.21), (0.26, 2.32))], 0.010, 4)
    if room:          # tan walls, louvred window and outdoor unit towards the street as photographed; the door to the chapel side is assumed
        K.group = "lokal"; S, N, E, W = (frame(K, x + a * 1.60, z + b * 1.60, q) for q, a, b in (("Z", 0, 1), ("z", 0, -1), ("X", 1, 0), ("x", -1, 0)))
        for f in (S, N, E, W): f.quad("lokal_tan", -1.60, 1.60, 0.14, y0, 0)
        jalousie(K, S, 0.75, 1.05, 2.12, 0.68); jalousie(K, E, 0.0, 1.05, 2.12, 0.68); W.quad("lokal_door", 0.18, 1.06, 0.16, 2.12, 0.02); [W.box("lokal_cream", *q, 0, 0.06, "z") for q in ((0.09, 0.18, 0.14, 2.21), (1.06, 1.15, 0.14, 2.21), (0.18, 1.06, 2.12, 2.21))]
        K.group = "lokal_d"; W.box("lokal_steel", 0.25, 0.35, 1.05, 1.09, 0.02, 0.07, "z")
        for v in (1.12, 0.40):
            S.box("lokal_unit", -1.22, -0.36, v, v + 0.60, 0.10, 0.42); c = S.p(-0.72, v + 0.30, 0.424); K.poly("lokal_iron", [(c[0] + 0.24 * math.cos(math.pi * i / 9), c[1] + 0.24 * math.sin(math.pi * i / 9), c[2]) for i in range(18)], (0, 0, 1)); [S.box("lokal_unit", -0.97, -0.47, v + 0.30 + q - 0.008, v + 0.30 + q + 0.008, 0.42, 0.432, "z") for q in (-0.16, -0.08, 0, 0.08, 0.16)]; [S.box("lokal_steel", a - 0.02, a + 0.02, v - 0.05, v, 0, 0.42) for a in (-1.1, -0.48)]
        K.group = "lokal"; return
    for T, L in ((lambda a, y, b: (x + out * (1.18 + b), y, z - out * a), 1.35), (lambda a, y, b: (x - out * 0.27 - a, y, z - 1.18 - b), 1.05)):       # slatted benches, backs to the outside and to the rear
        with K.transform(T):
            for i in range(4): K.box("lokal_bench", -L, L, 0.56, 0.585, -0.22 + 0.10 * i, -0.14 + 0.10 * i)
            for i in range(3): K.box("lokal_bench", -L, L, 0.70 + 0.12 * i, 0.79 + 0.12 * i, 0.21, 0.235)
            for t in (-L + 0.15, L - 0.15): K.box("lokal_iron", t - 0.02, t + 0.02, 0.52, 0.56, -0.22, 0.24); K.box("lokal_iron", t - 0.02, t + 0.02, 0.14, 0.52, -0.21, -0.17, "yY"); K.box("lokal_iron", t - 0.02, t + 0.02, 0.14, 1.03, 0.235, 0.265, "y")
    K.group = "lokal"


def jalousie(K, f, u, v0, v1, w=0.62, leaves=2):
    """Louvred glass window in a cream frame."""
    K.group = "lokal"; W = w * leaves; f.box("lokal_cream", u - W / 2 - 0.07, u + W / 2 + 0.07, v0 - 0.07, v1 + 0.07, 0, 0.05, "z"); f.quad("lokal_pane", u - W / 2, u + W / 2, v0, v1, 0.052); K.group = "lokal_d"; n = int((v1 - v0) / 0.115)
    for i in range(leaves):
        a = u - W / 2 + w * i
        for j in range(n): v = v0 + (v1 - v0) * (j + 0.5) / n; K.poly("glass", [f.p(a + 0.03, v - 0.05, 0.085), f.p(a + w - 0.03, v - 0.05, 0.085), f.p(a + w - 0.03, v + 0.045, 0.056), f.p(a + 0.03, v + 0.045, 0.056)], (f.n[0], 0.3, f.n[1]))
        if i: f.box("lokal_cream", a - 0.03, a + 0.03, v0, v1, 0.052, 0.09, "z")
    K.group = "lokal"


def annexes(K):
    """Office east of the chapel and the long building behind it, both known from the aerial photos and the satellite picture."""
    x0, x1, z0, z1, e, r = 7.8, 14.7, -29.4, -16.2, 3.2, 3.62; K.group = "lokal"; xc = (x0 + x1) / 2; i = 0.45; parts.gable(K, "lokal_office", x0, x1, z0, z1, e, r - e, "z", soffit="lokal_cream", thick=0.08)          # the drone photos show an older, steeper roof; from above it is now almost flat and pale green grey
    for x, s in ((x0, -1), (x1, 1)): K.box("lokal_cream", x - 0.02 * (s < 0), x + 0.02 * (s > 0), e - 0.22, e, z0, z1, "z")
    y = lambda x: e + (r - e) * (1 - abs(x - xc) / ((x1 - x0) / 2))
    for z, s, d in ((z1 - i, 1, "Z"), (z0 + i, -1, "z")):
        K.poly("lokal_tan", [(x0 + i, 0, z), (x1 - i, 0, z), (x1 - i, y(x1 - i) - 0.08, z), (xc, r - 0.08, z), (x0 + i, y(x0 + i) - 0.08, z)], (0, 0, s))
        for a, b in ((x0, xc), (xc, x1)): ze = z1 if s > 0 else z0; [K.poly("lokal_eave", [(a, y(a) - 0.24, ze - t), (b, y(b) - 0.24, ze - t), (b, y(b) - q, ze - t), (a, y(a) - q, ze - t)], (0, 0, v)) for t, v, q in ((0, s, 0), (s * 0.03, -s, 0.08))]; K.poly("lokal_eave", [(a, y(a) - 0.24, ze), (b, y(b) - 0.24, ze), (b, y(b) - 0.24, ze - s * 0.03), (a, y(a) - 0.24, ze - s * 0.03)], (0, -1, 0))
    fw, fe, fs = frame(K, x0 + i, 0, "x"), frame(K, x1 - i, 0, "X"), frame(K, 0, z1 - i, "Z"); fw.quad("lokal_tan", z0 + i, z1 - i, 0, y(x0 + i) - 0.08); fe.quad("lokal_tan", -(z1 - i), -(z0 + i), 0, y(x1 - i) - 0.08)
    for u in (z0 + 2.2, z0 + 5.2, z0 + 11.0): jalousie(K, fw, u, 1.05, 2.35)
    for u in (17.8, 20.8, 23.8, 26.8): jalousie(K, fe, u, 1.05, 2.35)
    jalousie(K, fs, 9.6, 1.05, 2.35); fw.quad("lokal_door", z0 + 7.6, z0 + 8.6, 0.05, 2.15, 0.02); fw.box("lokal_cream", z0 + 7.5, z0 + 7.6, 0, 2.15, 0, 0.06, "zY"); fw.box("lokal_cream", z0 + 8.6, z0 + 8.7, 0, 2.15, 0, 0.06, "zY"); fw.box("lokal_cream", z0 + 7.5, z0 + 8.7, 2.15, 2.25, 0, 0.06, "z")
    # long building across the rear: one slope that falls towards the chapel
    x0, x1, z0, z1, h0, h1 = -14.5, 7.7, -30.5, -27.5, 4.60, 2.72; parts.slope(K, "lokal_roof", [(x0, h1, z1), (x1, h1, z1), (x1, h0, z0), (x0, h0, z0)]); K.poly("lokal_cream", [(x0, h1 - 0.10, z1), (x1, h1 - 0.10, z1), (x1, h0 - 0.10, z0), (x0, h0 - 0.10, z0)], (0, -1, 0))
    K.box("lokal_cream", x0, x1, h1 - 0.20, h1 + 0.01, z1 - 0.02, z1 + 0.01); K.box("lokal_cream", x0, x1, h0 - 0.16, h0 + 0.01, z0 - 0.01, z0 + 0.02); a, b = x0 + 0.3, x1 - 0.3; yb = lambda z: h1 + (h0 - h1) * (z1 - z) / (z1 - z0) - 0.10
    K.poly("lokal_tan", [(a, 0, z1 - 0.7), (b, 0, z1 - 0.7), (b, yb(z1 - 0.7), z1 - 0.7), (a, yb(z1 - 0.7), z1 - 0.7)], (0, 0, 1)); K.poly("lokal_tan", [(a, 0, z0 + 0.3), (b, 0, z0 + 0.3), (b, yb(z0 + 0.3), z0 + 0.3), (a, yb(z0 + 0.3), z0 + 0.3)], (0, 0, -1))
    for x, s in ((a, -1), (b, 1)): K.poly("lokal_tan", [(x, 0, z1 - 0.7), (x, 0, z0 + 0.3), (x, yb(z0 + 0.3), z0 + 0.3), (x, yb(z1 - 0.7), z1 - 0.7)], (s, 0, 0))
    f = frame(K, 0, z1 - 0.7, "Z")
    for u in (-12.5, -9.3, -3.2, 0.2, 3.6): jalousie(K, f, u, 1.05, 2.15)
    for u in (-6.4,): f.quad("lokal_door", u - 0.48, u + 0.48, 0.05, 2.10, 0.02); f.box("lokal_cream", u - 0.58, u + 0.58, 2.10, 2.20, 0, 0.06, "z"); [f.box("lokal_cream", u + q, u + q + 0.10, 0, 2.10, 0, 0.06, "z") for q in (-0.58, 0.48)]


def rear_house(K):
    """Small cream-roofed house at the north-west corner of the lot."""
    x0, z0, x1, z1 = PLAN["rear_house"]; b = ground(x0, z1); K.group = "lokal"; parts.gable(K, "lokal_roof", x0, x1, z0, z1, b + 3.1, 1.0, "x", soffit="lokal_cream", thick=0.08); i = 0.35; zc = (z0 + z1) / 2
    for z, n in ((z0, -1), (z1, 1)): K.box("lokal_cream", x0, x1, b + 2.95, b + 3.1, *sorted((z, z - n * 0.02)), "Y")
    for x, n in ((x0, -1), (x1, 1)):
        for a in (z0, z1): K.poly("lokal_eave", [(x, b + 2.95, a), (x, b + 3.95, zc), (x, b + 4.1, zc), (x, b + 3.1, a)], (n, 0, 0)); K.poly("lokal_eave", [(x - n * 0.03, b + 2.95, a), (x - n * 0.03, b + 3.95, zc), (x - n * 0.03, b + 4.03, zc), (x - n * 0.03, b + 3.03, a)], (-n, 0, 0)); K.poly("lokal_eave", [(x, b + 2.95, a), (x, b + 3.95, zc), (x - n * 0.03, b + 3.95, zc), (x - n * 0.03, b + 2.95, a)], (0, -1, 0))
    K.box("lokal_tan", x0 + i, x1 - i, b, b + 3.12, z0 + i, z1 - i, "yY")
    for x, s in ((x0 + i, -1), (x1 - i, 1)): zc = (z0 + z1) / 2; K.poly("lokal_tan", [(x, b + 3.12, z0 + i), (x, b + 3.12, z1 - i), (x, b + 4.0, zc)], (s, 0, 0))
    f = Wall(K, (0, b, z1 - i), "Z"); jalousie(K, f, x0 + 1.8, 1.05, 2.3); jalousie(K, f, x1 - 1.8, 1.05, 2.3); f.quad("lokal_door", (x0 + x1) / 2 - 0.42, (x0 + x1) / 2 + 0.42, 0.05, 2.05, 0.015)


# ------------------------------------------------------------------ signs outside the wall
def signs(K):
    K.group = "lokal_d"; x, z = -205.33, 69.5; b = ground(x, z); T = parts.turned(x, z, TURN)       # the lokal's sign hangs from an arm that points west, readable from the avenue
    with K.transform(lambda a, y, c: (lambda p: (p[0], y + b, p[2]))(T(a, 0, c))):
        K.tube("lokal_steel", (0, 0, 0), (0, 3.32, 0), 0.030, 8); K.tube("lokal_steel", (0, 3.14, 0), (-1.52, 3.14, 0), 0.020, 6); K.tube("lokal_steel", (0, 3.31, 0), (-0.42, 3.15, 0), 0.014, 5)
        f = frame(K); K.poly("lokal_sign_img", [(-1.46, 2.42, 0.012), (-0.18, 2.42, 0.012), (-0.18, 3.05, 0.012), (-1.46, 3.05, 0.012)], (0, 0, 1), parts.UV); K.poly("lokal_sign_img", [(-0.18, 2.42, -0.012), (-1.46, 2.42, -0.012), (-1.46, 3.05, -0.012), (-0.18, 3.05, -0.012)], (0, 0, -1), parts.UV)
        K.box("lokal_steel", -1.475, -0.165, 2.405, 3.065, -0.011, 0.011, "zZ"); [K.tube("lokal_steel", (a, 3.06, 0), (a, 3.14, 0), 0.006, 4) for a in (-1.30, -0.34)]
    x, z = -209.1, 80.4; b = ground(x, z); T = parts.turned(x, z, 32.0)       # church zone sign beside the road, facing south-west
    with K.transform(lambda a, y, c: (lambda p: (p[0], y + b, p[2]))(T(a, 0, c))):
        K.tube("lokal_steel", (0, 0, 0), (0, 1.60, 0), 0.022, 7); w = 0.18; y0, y1 = 1.08, 1.62; K.poly("lokal_zone_img", [(-w, y0, 0.034), (w, y0, 0.034), (w, y1, 0.034), (-w, y1, 0.034)], (0, 0, 1), parts.UV); K.poly("lokal_steel", [(-w, y0, 0.026), (w, y0, 0.026), (w, y1, 0.026), (-w, y1, 0.026)], (0, 0, -1))
        K.cyl("lokal_floor", (0, 0), 0.16, 0, 0.06, 10)
    K.group = "lokal"


def colliders(K):
    C = lambda *a: parts.col(K, *a); C(-5.47, 5.47, 0, 6, -21.9, -1.0); C(-5.90, 5.90, 0, 6, REAR - 0.1, -21.9); C(-5.95, 5.95, 0, 6, -1.1, BAY)
    for s in (1, -1):
        x0, x1 = sorted((s * 5.4, s * 6.5)); C(x0, x1, 0, 6, -2.5, 0.0); C(s * TX - 0.82, s * TX + 0.82, 0, 8, TZ - 0.82, TZ + 0.82)
        C(*sorted((s * 1.06, s * 1.98)), 0, 0.9, BAY, 0.48)
    parts.col_poly(K, list(Point(*PLANTER).buffer(1.48, 5).exterior.coords)[:-1], 0, 0.8); C(-6.9, -6.72, 0, 1.3, -18.4, -16.1); C(8.25, 14.25, 0, 4, -28.95, -16.65); C(-14.2, 7.4, 0, 4, -30.2, -28.2)
    # lot wall: open at the gate on the axis and at the side entrance in the west
    C(-15.2, -0.70, 0, 2.2, FENCE - 0.15, FENCE + 0.15); C(0.70, 13.95, 0, 2.2, FENCE - 0.15, FENCE + 0.15); C(-15.15, -14.85, 0, 2.2, SIDE_GATE[0] - 0.18, FENCE); C(-15.15, -14.85, 0, 2.2, -26.5, SIDE_GATE[1] + 0.18)
    C(13.4, 14.0, 0, 2.2, 6.0, FENCE); C(13.4, 15.7, 0, 2.2, 4.5, 6.3); C(15.35, 16.4, 0, 2.2, -27.5, 4.6)


def build(K, D):
    pictures(); base = ground(*ORIGIN); T = parts.turned(*ORIGIN, TURN)
    with K.transform(lambda x, y, z: (lambda p: (p[0], y + base, p[2]))(T(x, 0, z))):
        facade(K); peak(K)
        for s in (1, -1): tower(K, s); joint_pier(K, s)
        hall(K); garden(K); fence(K); lamp_post(K, -12.2, 9.75); annexes(K); colliders(K)
        for i, (x, z) in enumerate(SHEDS): shelter(K, x, z, i == 1)
    rear_house(K); signs(K); K.group = "lokal"

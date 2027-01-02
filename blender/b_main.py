"""Main Building with its entrance: front and back wings around three courtyards, the hall block, two end pavilions and the lobby.

Dimensions come from seven photographs whose cameras were solved together against the satellite plan (about 10 cm at the entrance,
0.5 m on the pavilions). Height 0 is the upper road in front of the steps; the ground behind and beside the building lies at -1.5.
"""
import json
import math
import os
import random
from contextlib import contextmanager

import mapbox_earcut as earcut
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Polygon, box as rect
from shapely.ops import unary_union

import look
from kit import Face, Kit
from parts import FONTS, UV, col, gable, hip, picture, rail, slope, text

POWER_IN = 9.0                                          # of the tubes on the way in: from the road its doorways look dark by day, as in every photograph
for _n, _f, _c, _o in (
    ("main_wall", "stucco", "#cdbdae", dict(dirt=0.22, streak=0.18)), ("main_pil", "stucco", "#d2c1b0", dict(dirt=0.20, streak=0.15)), ("main_stain", "stucco", "#c4b4a4", dict(dirt=0.25, streak=0.25)), ("main_stain_b", "stucco", "#b9a999", dict(dirt=0.30, streak=0.30)), ("main_stain_c", "stucco", "#97806a", dict(dirt=0.9, streak=1.0)),
    ("main_trim", "smooth", "#e9e2da", dict(dirt=0.18, streak=0.15)), ("main_field", "stucco", "#cbbdb0", dict(dirt=0.12, streak=0.10)), ("main_column", "smooth", "#d3c4b6", dict(dirt=0.12, streak=0.10)), ("main_groove", "smooth", "#b8a390", dict(dirt=0.20, streak=0.15)), ("main_red", "tilebrick", "#a64e3b", dict(dirt=0.12, streak=0.08)), ("main_redpaint", "smooth", "#a24630", dict(dirt=0.15, streak=0.12)),
    ("main_algae", "castcrete", "#423f38", dict(dirt=0.6, streak=0.6)), ("main_algae_b", "castcrete", "#4c4941", dict(dirt=0.6, streak=0.6)), ("main_soffit", "smooth", "#6a3d2f", dict(dirt=0.20)), ("main_joist", "smooth", "#7a5444", dict(dirt=0.3)), ("main_fascia", "castcrete", "#57534b", dict(dirt=0.85, streak=0.85)), ("main_ledge", "concrete", "#b3a598", dict(dirt=0.50, streak=0.35)), ("main_plinth", "castcrete", "#a89c90", dict(dirt=0.45, streak=0.35)),
    ("main_roof", "seam", "#ebe9e2", dict(dirt=0.45)), ("main_roof_grey", "seam", "#c6c7c2", dict(dirt=0.55)), ("main_cap", "metal", "#c9c6bd", dict(dirt=0.8, streak=0.5)), ("main_corner", "stucco", "#cfc6bb", dict(dirt=0.25, streak=0.20)),
    ("main_frame", "metal", "#e6dfd3", dict(dirt=0.25, streak=0.20)), ("main_munt", "metal", "#7f796e", dict(dirt=0.5)), ("main_glass", "glass", "#141b1a", {}), ("main_pane", "plastic", "#c3beb2", dict(dirt=0.30, streak=0.20)), ("main_pane_b", "plastic", "#aeaea4", dict(dirt=0.30, streak=0.20)), ("main_pane_c", "plastic", "#7f857f", dict(dirt=0.30, streak=0.20)), ("main_pane_m", "plastic", "#a9bdb5", dict(dirt=0.5, streak=0.4)), ("main_pane_sky", "plastic", "#8f979a", dict(dirt=0.5, streak=0.4)), ("main_pane_tan", "plastic", "#968a7b", dict(dirt=0.5, streak=0.4)), ("main_void", "plain", "#11100e", dict(dirt=0.0)),
    ("main_ac", "metal", "#d8d4c9", dict(dirt=0.40, streak=0.25, rust=0.03)), ("main_ac_dark", "metal", "#2b2c2a", {}), ("main_ac_blue", "metal", "#8db9c4", dict(dirt=0.5)), ("main_iron", "metal", "#4b3a30", dict(rust=0.5)), ("main_pipe", "plastic", "#6f665b", dict(dirt=0.5)), ("main_pvc", "plastic", "#cfc8ba", dict(dirt=0.7, streak=0.6)),
    ("main_step", "smooth", "#98969a", dict(dirt=0.40, streak=0.15, rough=(0.30, 0.55), var=0.7)), ("main_riser", "smooth", "#908e90", dict(dirt=0.30, streak=0.15, rough=(0.30, 0.55), var=0.35)), ("main_joint", "plain", "#55524e", {}), ("main_band", "slab", "#dcd8d0", dict(dirt=0.4)), ("main_tile", "tile", "#ddd6c8", dict(dirt=0.4)), ("main_tile_b", "tile", "#d3c8bf", dict(dirt=0.4)), ("main_tileband", "slab", "#978f84", dict(dirt=0.5)), ("main_floor", "granite", "#b3aa9d", {}),
    ("main_gate", "steel", "#947a55", dict(dirt=0.5)), ("main_copper", "metal", "#c49080", dict(dirt=0.25)), ("main_gold", "light", "#86522a", dict(power=0.05)), ("main_spot", "light", "#ffe9cc", dict(power=1.2)), ("main_tube", "light", "#eef4ff", dict(power=3.0)), ("main_cove", "light", "#a87848", dict(power=0.05)), ("main_strip", "light", "#d8bf9c", dict(power=0.05)), ("main_halo", "light", "#5b56ff", dict(power=0.4)),
    ("main_inner", "smooth", "#d6ccbb", dict(dirt=0.25, streak=0.15)), ("main_ceiling", "smooth", "#d9cdb8", dict(dirt=0.25)), ("main_maroon", "smooth", "#5d2620", dict(dirt=0.3)), ("main_door", "wood", "#5c3c2b", {}), ("main_rail", "metal", "#8f9193", dict(dirt=0.5)), ("main_lattice", "stucco", "#d3c3b2", dict(dirt=0.25, streak=0.20)), ("main_slab", "slab", "#a8a297", {}),
    ("main_deck", "slab", "#86887b", dict(dirt=0.7)), ("main_dome", "plastic", "#d5d7d4", dict(dirt=0.5)), ("main_tank", "steel", "#c3c6c8", {}), ("main_white", "metal", "#e6e6e1", dict(dirt=0.6, streak=0.5)), ("main_black", "metal", "#1d1d1f", {}), ("main_blue", "metal", "#2d78b0", dict(dirt=0.4)), ("main_sign", "metal", "#11703f", {}),
    ("main_cement", "castcrete", "#a39b8e", dict(dirt=0.6, streak=0.4)), ("main_panel", "stucco", "#cdbdae", dict(dirt=0.20, streak=0.15)), ("main_woodframe", "metal", "#bb9a7a", dict(dirt=0.4)), ("main_milk", "glass", "#6f7f79", {}), ("main_mauve", "smooth", "#a58783", dict(dirt=0.3)), ("main_awning", "castcrete", "#726c62", dict(dirt=1.0, streak=1.0)),
    ("main_duct", "steel", "#b4babb", dict(dirt=0.5)), ("main_galv", "metal", "#969b9c", dict(dirt=0.5, streak=0.3)), ("main_frp", "plastic", "#9db0b6", dict(dirt=0.5, streak=0.4)), ("main_conduit", "metal", "#b2502f", dict(dirt=0.3)), ("main_brownpost", "metal", "#5f4535", dict(dirt=0.4)), ("main_strip_walk", "asphalt", "#5e5f5b", dict(dirt=0.5)),
    ("main_corr", "smooth", "#dfc3a5", dict(dirt=0.25, streak=0.15)), ("main_steeldoor", "metal", "#c5a283", dict(dirt=0.3)), ("main_jamb", "metal", "#85594a", dict(dirt=0.3)), ("main_green", "slab", "#807c69", dict(dirt=0.6)), ("main_terr", "concrete", "#cfc6b4", dict(dirt=0.4, relief=0.8)), ("main_navy", "smooth", "#3d444f", dict(dirt=0.5, streak=0.4)), ("main_greenroof", "smooth", "#1d5a41", dict(dirt=0.8, streak=0.3)), ("main_stagefloor", "slab", "#9a917f", dict(dirt=0.8)), ("main_yellow", "smooth", "#cfa62c", dict(dirt=0.6)), ("main_plum", "smooth", "#2c211e", dict(dirt=0.5)), ("main_redpipe", "metal", "#b8452f", dict(dirt=0.3)), ("main_bench", "wood", "#b59a72", {}),
    ("main_peach", "smooth", "#d9b48e", dict(dirt=0.25, streak=0.1)), ("main_archwhite", "smooth", "#e9e6de", dict(dirt=0.2)), ("main_hexiron", "metal", "#d9d3c4", {}), ("main_string", "smooth", "#74271c", dict(dirt=0.25)), ("main_handrail", "wood", "#6a2417", {}), ("main_marblefloor", "smooth", "#dcc7ab", dict(rough=(0.10, 0.26), dirt=0.15, streak=0.0, var=0.5)), ("main_marblestrip", "smooth", "#a96f55", dict(rough=(0.10, 0.26), dirt=0.15, streak=0.0, var=0.5)), ("main_nosing", "smooth", "#c99a2c", dict(dirt=0.5)),
    ("main_drain", "concrete", "#5f5e5a", dict(dirt=0.5)), ("main_stageroof", "seam", "#84918f", dict(dirt=0.7)), ("main_marble", "terrazzo", "#a8957d", {}), ("main_paper", "plain", "#e4e0d4", {}), ("main_cork", "plain", "#8d6b47", {}),
    ("entr_wall", "smooth", "#dfc3a5", dict(dirt=0.12, streak=0.0)), ("entr_white", "smooth", "#f0ece2", dict(dirt=0.08)), ("entr_skirt", "smooth", "#b7a990", dict(dirt=0.1)), ("entr_floor", "tile", "#d6cebf", dict(dirt=0.18)), ("entr_step", "granite", "#b9b0a2", {}), ("entrance_tube", "light", "#fff6e6", dict(power=POWER_IN)),
    ("main_board", "smooth", "#a9b8b8", dict(dirt=0.3)), ("main_brownleaf", "metal", "#65463a", dict(dirt=0.3)),
    ("main_lift", "metal", "#b9b4aa", dict(dirt=0.15)), ("main_liftframe", "metal", "#7f8386", dict(dirt=0.15)), ("main_liftskirt", "smooth", "#25282a", dict(dirt=0.1)), ("main_liftfloor", "slab", "#5a5147", dict(dirt=0.3)), ("main_liftplate", "metal", "#e9e9e4", dict(dirt=0.05)), ("main_undershed", "plain", "#d3cfc6", {}), ("entrance_led", "light", "#ff2a14", dict(power=1.0)), ("main_extinguisher", "metal", "#a51f18", dict(dirt=0.1)),
):
    look.define(_n, _f, _c, **_o)

FOOT = -1.6                                             # walls go down to the lane
FL = (-0.97, 2.50, 5.97, 9.44)                          # floors of the wings, 3.47 m apart
LOBBY, CEIL = 2.40, 8.60
ROWS = ((0.0, 1.82), (3.47, 5.30), (6.94, 8.76), (10.40, None))     # sill and head of the window rows; the top row is gabled
SPRING, APEX, TRANSOM = 11.88, 12.47, 11.72
SOF, FA0, FA1 = 12.80, 12.82, 13.47                     # soffit, underside and top of the concrete fascia
TOPS = (2.34, 5.81, 9.28, 12.92)                        # ceilings of the galleries
OVER = 1.79                                             # fascia in front of the wall
PIL_W, PIL_D = 0.48, 0.40
X0, BAY_W, BAY_E = 10.05, 4.47, 4.50                    # first pilaster and bays of the west and east wing
N_FRONT, N_WEST, N_EAST = -10.1, -33.2, -30.3           # wall lines towards the courts: front wing, back wing west, back wing east
B_WEST, B_EAST = -43.3, -40.0                           # rear walls
GAL = 3.25                                              # depth of the galleries: 2.9 m clear between post and room wall in 2023_main_corridor_inctv.jpg (835 px where the eye, 1.53 m up, is 440 px above the floor)
HALL_W, HALL_E = -9.6, 10.05
WEST_X, C1_E, C2_W, C2_E = -54.5, 24.1, 41.8, 55.5      # west side of the large court; east side of the first, west and east side of the second small court
COURTS = ((-52.9, -31.6, -11.1, -11.7), (11.6, -28.7, 22.5, -11.7), (43.4, -28.7, 53.9, -11.7))     # roof openings
STAGE_C, STAGE_Y = -22.35, -0.25                        # axis and floor of the stage on the west side of the large court
BLOCK = (-14.30, -14.30, -11.80, N_FRONT, 13.76)        # lift shaft, standing free in the large court as on the evacuation plan and in fair_2.jpg; open court between it and the canteen
RECESS = (-14.00, -12.00, -12.10)                       # x of both sides and z of the door wall of the recess in front of the lift
LIGHT = (-11.50, -10.60, 0.95, 2.35)                    # window in both side walls of the recess: z, sill and head above the floor
SHUT, CROSS = ((C1_E, C2_W), (30.2, 34.1))              # first floor: both galleries between the small courts are rooms there (CEA, CSD), with one cross corridor between them
PAV_W, PAV_E = (-87.5, -36.2, -58.1, -7.0), (58.6, -32.8, 84.6, -7.2)
PAV_W_FLOOR, PAV_W_SOFFIT, PAV_W_TOP = 9.45, 16.40, 17.30      # the gym's floor, underside and top of the pavilion's eave
TI, TO, TZ = 6.14, 9.75, 1.76                           # entrance towers: inner and outer side, front
T_RED, T_TOP = 14.94, 16.01                             # where the cream cap begins and ends
SP, COL_Z = 2.03, 1.26                                  # tulip columns: spacing and axis
WALK, BAND, TERRACE = 0.18, 1.05, 1.92                  # walk at the road, white landing, terrace
OPEN_SPANS = (0, 1, 2, 3, 4)                            # all gates stand folded against the columns, as in firedrill2026.jpg
R = random.Random(1975)
_X = str.maketrans("xX", "Xx")


@contextmanager
def fine(K):
    """Detail that may vanish in the distance."""
    g, K.group = K.group, "main_d"
    try: yield
    finally: K.group = g


@contextmanager
def entrance(K, small=False):
    """The way in under the terrace has a light map of its own and lamps that stay on, like a room (see bake.py)."""
    g, K.group = K.group, "entrance_in_d" if small else "entrance_in"
    try: yield
    finally: K.group = g


class Wall(Face):
    """Facade frame with its origin on the axis of the building: u is x, -x, -z or z, whatever runs to the right."""

    def __init__(self, K, at, facing):
        super().__init__(K, (0, 0, at) if facing in "zZ" else (at, 0, 0), facing); self.back = facing.swapcase(); self.f = facing; self.ends = "xX" if facing in "zZ" else "zZ"

    def bar(self, mat, u0, u1, v0, v1, d0, d1, skip="", top=None):
        """Box without its back; skip takes e (ends), y (bottom), Y (top)."""
        self.box(mat, u0, u1, v0, v1, d0, d1, self.back + skip.replace("e", self.ends), top)

    def lay(self, mat, u0, u1, d0, d1, v, up=1): self.k.poly(mat, [self.p(u0, v, d0), self.p(u1, v, d0), self.p(u1, v, d1), self.p(u0, v, d1)], (0, up, 0))

    def side(self, mat, u, v0, v1, d0, d1, s): self.k.poly(mat, [self.p(u, v0, d0), self.p(u, v0, d1), self.p(u, v1, d1), self.p(u, v1, d0)], (s * self.u[0], 0, s * self.u[1]))

    def inside(self, mat, u0, u1, v0, v1, d): self.k.poly(mat, [self.p(u0, v0, d), self.p(u1, v0, d), self.p(u1, v1, d), self.p(u0, v1, d)], (-self.n[0], 0, -self.n[1]))

    def flat(self, u0, u1, d0, d1): a, b = self.p(u0, 0, d0), self.p(u1, 0, d1); return rect(min(a[0], b[0]), min(a[2], b[2]), max(a[0], b[0]), max(a[2], b[2]))

    def stop(self, u0, u1, v0, v1, d0, d1): a, b = self.p(u0, 0, d0), self.p(u1, 0, d1); col(self.k, a[0], b[0], v0, v1, a[2], b[2])


class Half:
    """Boxes and polygons drawn for the east half; s = -1 builds them mirrored."""

    def __init__(self, K, s): self.k, self.s = K, s

    def box(self, mat, x0, x1, y0, y1, z0, z1, skip="", top=None): self.k.box(mat, self.s * x0, self.s * x1, y0, y1, z0, z1, skip if self.s > 0 else skip.translate(_X), top)

    def poly(self, mat, pts, n, smooth=False): self.k.poly(mat, [(self.s * x, y, z) for x, y, z in pts], (self.s * n[0], n[1], n[2]), None, smooth)

    def col(self, x0, x1, y0, y1, z0, z1): col(self.k, self.s * x0, self.s * x1, y0, y1, z0, z1)

    def tube(self, mat, a, b, r, seg=6): self.k.tube(mat, (self.s * a[0], a[1], a[2]), (self.s * b[0], b[1], b[2]), r, seg)

    def area(self, x0, z0, x1, z1): return rect(min(self.s * x0, self.s * x1), z0, max(self.s * x0, self.s * x1), z1)


def deck(K, shape, y):
    """Floor to walk on."""
    g, K.group = K.group, "COL"; K.flat("none", shape, y); K.group = g


def ramp(K, *pts):
    g, K.group = K.group, "COL"; K.poly("none", pts, (0, 1, 0)); K.group = g


def even(a, b, n): return [a + (b - a) * i / n for i in range(n + 1)]


# ------------------------------------------------------------------ windows
STYLE = {"open": ("odcpqgb", (16, 22, 8, 12, 14, 12, 16)), "pale": ("pqgdo", (62, 18, 10, 6, 4)), "grey": ("gqpdcob", (30, 20, 14, 14, 6, 4, 12)), "mint": ("mqo", (80, 14, 6)), "rear": ("dgcoqb", (34, 20, 12, 10, 14, 10)), "frost": ("pq", (85, 15)), "sky": ("bg", (82, 18)), "tan": ("nqd", (80, 12, 8))}
TOPLIGHT = {"mint": ("m", (1,)), "frost": ("pq", (70, 30)), "sky": ("bg", (70, 30)), "tan": ("nq", (75, 25)), "pale": ("pqgd", (54, 24, 14, 8))}
PANE = dict(d="main_glass", p="main_pane", q="main_pane_b", g="main_pane_c", m="main_pane_m", b="main_pane_sky", n="main_pane_tan", o="main_void")


def curtain(name, hexv, rng, short):
    """Picture of a faded curtain behind dusty glass, dark where it does not reach the sill."""
    n = 256; x = np.arange(n) / n; f = sum(a * np.sin(2 * np.pi * (k * x + p)) for a, k, p in ((0.5, 7, 0.1), (0.35, 11, rng.random()), (0.25, 17, rng.random()), (0.15, 29, rng.random()))); y = np.linspace(0, 1, n)[:, None]
    c = np.array([int(hexv[i:i + 2], 16) for i in (1, 3, 5)], np.float32) * (0.62 + 0.20 * f[None, :, None] + 0.10 * (1 - y[..., None])); c = np.where((y > 1 - short + 0.012 * f[None])[..., None], np.array([24, 26, 25.0]), c)
    look.define(name, "image", image=picture(name, Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))), roughness=0.25)


CURTAINS = ("main_curtain", "main_curtain_b", "main_curtain_c")


def leaf(F, u, v0, v1, w, turn, side, d):
    """Casement standing open: hinged at u, reaching towards `side`."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); P = lambda t, v: F.p(u + side * t * c, v, d + 0.03 + t * s); K = F.k
    nx, nz = F.n[0] * c - side * F.u[0] * s, F.n[1] * c - side * F.u[1] * s
    for q in (1, -1):
        n = (nx * q, 0, nz * q); S = lambda t, v: (P(t, v)[0] + nx * 0.006 * q, v + 0.0, P(t, v)[2] + nz * 0.006 * q)
        K.poly("main_pane_c", [P(0, v0), P(w, v0), P(w, v1), P(0, v1)], n)
        for a, b, y0, y1 in ((0, 0.035, v0, v1), (w - 0.04, w, v0, v1), (0.035, w - 0.04, v0, v0 + 0.035), (0.035, w - 0.04, v1 - 0.035, v1)): K.poly("main_frame", [S(a, y0), S(b, y0), S(b, y1), S(a, y1)], n)
        if q > 0:
            for i in (1, 2, 3): y = v0 + (v1 - v0) * i / 4; K.poly("main_frame", [S(0.035, y - 0.011), S(w - 0.04, y - 0.011), S(w - 0.04, y + 0.011), S(0.035, y + 0.011)], n)


def glazing(F, a, b, s, h, rng, style, d=-0.12, frame="main_frame"):
    """Steel casement window between a and b: a row of large lights over four rows of small panes. Without a head it ends in the gable of the top row."""
    g = h is None; n = 2 * max(1, round((b - a) / 0.8)); w = (b - a) / n; m = (a + b) / 2; vt = TRANSOM if g else h - 0.37
    top = (lambda u: SPRING + (APEX - SPRING) * (1 - abs(u - m) / (m - a))) if g else (lambda u: h)
    st, tl = [], []
    for i in range(n // 2):
        k = st[-1] if st and rng.random() < 0.5 else rng.choices(*STYLE[style])[0]; st += [k, k]
        tl.append(tl[-1] if tl and rng.random() < 0.6 else rng.choices(*TOPLIGHT.get(style, ("pqgdb", (20, 22, 24, 22, 12))))[0])
    i = 0
    while i < n:
        j = i
        while j < n and st[j] == st[i]: j += 1
        if st[i] == "c": q = rng.random(); F.quad(rng.choice(CURTAINS), a + i * w, a + j * w, s, vt, d, [(q, 0), (q + (j - i) * 0.22, 0), (q + (j - i) * 0.22, 1), (q, 1)])
        else: F.quad(PANE[st[i]], a + i * w, a + j * w, s, vt, d)
        i = j
    for i in range(n // 2):
        p, q = a + 2 * i * w, a + 2 * (i + 1) * w; F.poly(PANE[tl[i]], [(p, vt), (q, vt), (q, top(q))] + ([(m, APEX)] if g and p + 1e-6 < m < q - 1e-6 else []) + [(p, top(p))], d)
    with fine(F.k):
        for i in range(n + 1):
            u = a + i * w; e = 0.03 if i % 2 == 0 else 0.019; u0, u1 = max(a, u - e), min(b, u + e); F.bar(frame, u0, u1, s, vt, d, d + 0.05, "yY")
            if i % 2 == 0: F.bar(frame, u0, u1, vt, max(vt + 0.05, top(u) - 0.02), d, d + 0.045, "yY")
        F.bar(frame, a, b, vt - 0.03, vt + 0.03, d, d + 0.056, "e"); F.bar(frame, a, b, s, s + 0.045, d, d + 0.054, "ey")
        if g:
            for p, q in ((a, m), (m, b)): F.poly(frame, [(p, top(p) - 0.05), (q, top(q) - 0.05), (q, top(q)), (p, top(p))], d + 0.047)
        else: F.bar(frame, a, b, h - 0.045, h, d, d + 0.05, "eY")
        pale = st.count("p") + st.count("m") > n / 2
        for k in (1, 2, 3):
            y = s + (vt - s) * k / 4; i = 0
            while i < n:
                j = i
                while j < n and (st[j] == "o") == (st[i] == "o"): j += 1
                if st[i] != "o": F.quad("main_munt" if pale else frame, a + i * w, a + j * w, y - 0.011, y + 0.011, d + 0.012)
                i = j
        for i in range(n):
            if st[i] == "o": side = 1 if i % 2 == 0 else -1; leaf(F, a + (i if side > 0 else i + 1) * w, s + 0.04, vt - 0.03, w - 0.03, rng.uniform(48, 88), side, d)


def aircon(F, u, v, rng, face="main_ac_dark"):
    """Window air conditioner on two steel struts."""
    w, h, d1 = 0.68, 0.44, 0.44 + rng.uniform(-0.04, 0.12); K = F.k
    with fine(K):
        F.bar("main_ac", u - w / 2, u + w / 2, v, v + h, -0.11, d1); F.quad(face, u - w / 2 + 0.045, u + w / 2 - 0.045, v + 0.045, v + h - 0.045, d1 + 0.004)
        for i in range(4): F.quad("main_ac", u - w / 2 + 0.045, u + w / 2 - 0.045, v + 0.10 + i * 0.075, v + 0.118 + i * 0.075, d1 + 0.009)
        for s in (-1, 1):
            for i in range(3): F.side("main_ac_dark", u + s * (w / 2 + 0.003), v + 0.12 + i * 0.09, v + 0.16 + i * 0.09, 0.10, d1 - 0.08, s)
            K.tube("main_iron", F.p(u + s * 0.27, v - 0.03, d1 - 0.05), F.p(u + s * 0.27, v - 0.36, 0.0), 0.013, 3); F.bar("main_iron", u + s * 0.27 - 0.016, u + s * 0.27 + 0.016, v - 0.035, v, 0.0, d1 - 0.02, "Y")


def drip(F, u, v0, v1, rng, w=0.5):
    """Runs of dirty water below v1: slim tongues side by side, longest in the middle."""
    if rng.random() > 0.17: return                                             # the walls of April 2026 are clean, a few windows excepted
    x = u - w / 2
    with fine(F.k):
        while x < u + w / 2:
            a = rng.uniform(0.022, 0.075); m = x + a / 2; L = (v1 - v0) * rng.uniform(0.35, 1.0) * (1 - 0.75 * abs(m - u) / (w / 2 + 0.05)); q = rng.uniform(-0.2, 0.2) * a
            F.poly(rng.choice(("main_stain", "main_stain", "main_stain_b", "main_stain_b")), [(x, v1), (x + a, v1), (x + a * 0.86 + q, v1 - L * 0.6), (m + q, v1 - L), (x + a * 0.12 + q, v1 - L * 0.55)], 0.008); x += a + rng.uniform(0.0, 0.03)


def gabled(F, a, b, mat="main_wall", d0=-0.12, d1=0.0, spring=SPRING, apex=APEX):
    """Wall over an opening with a shallow pointed head, with the underside of the head."""
    m = (a + b) / 2
    for p, q in (((a, spring), (m, apex)), ((m, apex), (b, spring))): F.poly(mat, [p, q, (q[0], SOF), (p[0], SOF)], d1); F.k.poly(mat, [F.p(*p, d0), F.p(*q, d0), F.p(*q, d1), F.p(*p, d1)], (0, -1, 0))


def window_row(F, a, b, r, low, rng, style, ac=None):
    """Wall from `low` to the sill and the window of row r above it, with ledge, sill and air conditioner (ac: 0..1 across the bay, or that and its height)."""
    K = F.k; s, h = ROWS[r]; F.quad("main_wall", a, b, low, s); F.lay("main_trim", a, b, -0.12, 0.0, s); glazing(F, a, b, s, h, rng, style)
    with fine(K):
        F.bar("main_trim", a, b, s - 0.045, s, 0.0, 0.035, "e")
        if h: F.bar("main_ledge", a, b, h, h + 0.05, 0.0, 0.13, "e")
    if h: F.lay("main_wall", a, b, -0.12, 0.0, h, -1)
    else: gabled(F, a, b)
    if ac is None: return
    ac, v = ac if isinstance(ac, tuple) else (ac, s + (rng.uniform(0.52, 0.70) if h is None else rng.choice((0.05, 0.40, 0.72, 0.74, 0.78, 0.80, 0.82)) + rng.uniform(-0.02, 0.04))); u = min(max(a + (b - a) * ac, a + 0.36), b - 0.36)
    aircon(F, u, v, rng, "main_ac_blue" if (r, round(u)) == (3, -12) else "main_ac_dark"); foot = low + 0.06
    if rng.random() < 0.7: drip(F, u + rng.uniform(-0.15, 0.15), max(foot, s - rng.uniform(0.7, 1.6)), s - 0.045, rng, rng.uniform(0.35, 0.7))
    if rng.random() < 0.45:
        with fine(K): p = u + rng.choice((-0.2, 0.2)); F.bar("main_pipe", p - 0.009, p + 0.009, foot, v, 0.0, 0.03, "yY")


def bay(F, a, b, rng, style, acs={}, looks={}):
    F.quad("main_plinth", a, b, FOOT, -0.98); low = -0.98
    for r in range(4): window_row(F, a, b, r, low, rng, looks.get(r, style), acs.get(r)); low = ROWS[r][1]


def bracket(F, u, end=1.70, w=0.25):
    """Curved arm that carries the eave, with the pointed corbel under it."""
    K = F.k; S = [(0.28, 12.22), (0.80, 12.22), (0.95, 12.35), (1.25, 12.48), (end, 12.56)]; h = w / 2
    for (d0, y0), (d1, y1) in zip(S, S[1:]):
        for s in (-1, 1): K.poly("main_trim", [F.p(u + s * h, y0, d0), F.p(u + s * h, y1, d1), F.p(u + s * h, SOF, d1), F.p(u + s * h, SOF, d0)], (s * F.u[0], 0, s * F.u[1]))
        K.poly("main_trim", [F.p(u - h, y0, d0), F.p(u + h, y0, d0), F.p(u + h, y1, d1), F.p(u - h, y1, d1)], (0, -1, 0))
    F.quad("main_trim", u - h, u + h, 12.56, SOF, end); d = PIL_D
    A, B = [(-0.15, d), (0.15, d), (0.15, 0.86), (-0.15, 0.86)], [(-0.06, d), (0.06, d), (0.06, 0.47), (-0.06, 0.47)]
    for i, n in ((1, (F.u[0], -0.3, F.u[1])), (2, (F.n[0], -0.5, F.n[1])), (3, (-F.u[0], -0.3, -F.u[1]))):
        j = (i + 1) % 4; K.poly("main_trim", [F.p(u + A[i][0], 12.23, A[i][1]), F.p(u + A[j][0], 12.23, A[j][1]), F.p(u + B[j][0], 11.62, B[j][1]), F.p(u + B[i][0], 11.62, B[i][1])], n)
    K.poly("main_trim", [F.p(u + p, 11.62, q) for p, q in B], (0, -1, 0))
    with fine(K): K.tube("main_white", F.p(u + 0.04, SOF - 0.05, end + 0.12), F.p(u + 0.04, FA1 + 0.16, end + 0.12), 0.02, 4)


def pilaster(F, u, w=PIL_W, end=1.70):
    F.bar("main_pil", u - w / 2, u + w / 2, -0.98, SOF, -0.12, PIL_D, "yY"); F.bar("main_plinth", u - w / 2, u + w / 2, FOOT, -0.98, -0.12, PIL_D + 0.015, "y"); bracket(F, u, end)


def algae(F, u0, u1, v0, v1, d, rng):
    """Dark runs that rain leaves on bare concrete, starting at the upper edge."""
    u = u0 + 0.02
    with fine(F.k):
        while u < u1 - 0.08:
            w = min(rng.choice((0.05, 0.08, 0.13, 0.2, 0.32)) * rng.uniform(0.7, 1.3), u1 - u - 0.01); L = (v1 - v0) * min(0.99, rng.choice((0.3, 0.5, 0.7, 0.9, 1.1)) * rng.uniform(0.8, 1.2)); m = w * rng.uniform(0.3, 0.7)
            F.poly(rng.choice(("main_algae", "main_algae_b", "main_algae_b")), [(u, v1 - 0.004), (u + w, v1 - 0.004), (u + w * 0.9, v1 - L * 0.55), (u + m, v1 - L), (u + w * 0.08, v1 - L * 0.5)], d + 0.005); u += w + rng.choice((0.0, 0.0, 0.03, 0.12, 0.3)) * rng.uniform(0.6, 1.3)


def eave(F, u0, u1, over=OVER, soffit=True):
    if soffit: F.lay("main_soffit", u0, u1, -0.05, over - 0.09, SOF, -1)
    F.bar("main_fascia", u0, u1, FA0, FA1, over - 0.10, over); algae(F, u0, u1, FA0, FA1, over, random.Random(int(u0 * 7))); F.quad("main_fascia", u0, u1, SOF, FA0, over - 0.10)


# ------------------------------------------------------------------ galleries towards the courts
def lattice(F, a, b, v0, v1, d, pitch=0.17, solid=False, w=0.035):
    """Pierced balustrade: two layers of slanting bars, three-sided where people walk past them."""
    K = F.k; H = v1 - v0
    for k, s in ((0, 1), (1, -1)):
        o = d + (0.018 if k else -0.018) if solid else d + (0.0215 if k else 0.020); x = a - H
        while x < b:
            p, q = (x, x + H) if s > 0 else (x + H, x); t0, t1 = 0.0, 1.0            # foot and head of the bar, then the part inside the panel
            for lim, lo in ((a, True), (b, False)):
                t = (lim - p) / (q - p)
                if (q > p) == lo: t0 = max(t0, t)
                else: t1 = min(t1, t)
            x += pitch
            if t1 - t0 < 0.12: continue
            A, B = (p + (q - p) * t0, v0 + H * t0), (p + (q - p) * t1, v0 + H * t1)
            if solid:
                f, g = ([F.p(c[0] - w, c[1], o), F.p(c[0] + w, c[1], o), F.p(c[0], c[1], o - 0.05)] for c in (A, B))
                for i, j, n in ((0, 1, (F.n[0], 0, F.n[1])), (1, 2, (F.u[0], -0.7 * s, F.u[1])), (2, 0, (-F.u[0], 0.7 * s, -F.u[1]))): K.poly("main_lattice", [f[i], f[j], g[j], g[i]], n)
            else:
                for q2, n in ((0.0, 1), (-0.040 - (0.003 if k else 0.0), -1)): K.poly("main_lattice", [F.p(A[0] - w, A[1], o + q2), F.p(A[0] + w, A[1], o + q2), F.p(B[0] + w, B[1], o + q2), F.p(B[0] - w, B[1], o + q2)], (n * F.n[0], 0, n * F.n[1]))


def pierced(F, a, b, y, d=-0.20, solid=False, step=0.50, rail=("main_cement", 0.10, 0.14)):
    """Balustrade as in the corridor film of 2023 and on the west pavilion: cast panels with diamond holes between thin posts, a slot, and a thick rough rail 1.16 m above the floor y."""
    K = F.k; m, half, tall = rail; n = max(2, round((b - a) / step))
    with fine(K):
        lattice(F, a, b, y + 0.30, y + 0.90, d, 0.19, False, 0.062); [F.box("main_panel", a, b, y + v, y + v + 0.05, d - 0.030, d + 0.030, F.ends) for v in (0.26, 0.89)]; F.bar(m, a, b, y + 1.16 - tall, y + 1.16, d - half, d + half, "e"); F.inside(m, a, b, y + 1.16 - tall, y + 1.16, d - half)
        for i in range(n + 1): u = min(max(a + (b - a) * i / n, a + 0.026), b - 0.026); F.box("main_panel", u - 0.026, u + 0.026, y + 0.18, y + 1.16 - tall, d - 0.045, d + 0.045, "yY")


PANELS = []                                             # terrazzo fields of the gallery floors as (storey, shape), collected by gallery() for corridors()
SLIT = [(0, 0), (1, 0), (1, 1), (0, 1)]


def corridor_pictures():
    """Signs, floor arrows and the cast vents of the galleries, wording and layout from the corridor films of 2023 and 2024."""
    f = lambda n, k="sans": ImageFont.truetype(FONTS[k], n)
    im = Image.new("RGB", (512, 296), "#b99f84"); d = ImageDraw.Draw(im); x = np.arange(512) % 64
    for i in range(8): c = 64 * i + 32; d.rounded_rectangle([c - 13, 14, c + 13, 282], 13, fill="#2b241d"); d.line([(c + 13, 26), (c + 13, 270)], fill="#d8c0a4", width=4)
    d.rectangle([0, 288, 511, 295], fill="#8d765f"); look.define("main_slits", "image", image=picture("main_slits", im), roughness=0.8)
    im = Image.new("RGB", (420, 280), "#17150f"); d = ImageDraw.Draw(im); ink = "#e8d48a"
    d.rectangle([5, 5, 414, 136], outline=ink, width=4); d.text((210, 45), "AVOID ACCIDENTS", ink, font=f(43), anchor="mm"); d.text((210, 98), "WALK, DON'T RUN!", ink, font=f(42), anchor="mm"); d.rectangle([5, 146, 414, 274], outline=ink, width=4); d.text((210, 210), "WALK TO THE RIGHT", ink, font=f(39), anchor="mm")
    look.define("main_walk", "image", image=picture("main_walk", im), roughness=0.5)
    im = Image.new("RGB", (128, 128), "#d9a520"); d = ImageDraw.Draw(im); d.polygon([(64, 24), (104, 66), (80, 66), (80, 100), (48, 100), (48, 66), (24, 66)], fill="#2a2618"); look.define("main_arrow", "image", image=picture("main_arrow", im), roughness=0.7)
    im = Image.new("RGB", (336, 696), "#1f242b"); d = ImageDraw.Draw(im); d.arc([6, 6, 330, 240], 180, 360, fill="#8d9296", width=5); d.text((168, 122), "COMMANDANT AND STAFF", "#e6e6e0", font=f(24), anchor="mm")
    for v in range(170, 690, 104): d.rectangle([14, v, 322, v + 92], fill="#4a4d4b", outline="#8d9296", width=4)
    look.define("main_commandant", "image", image=picture("main_commandant", im), roughness=0.5)
    im = Image.new("RGB", (200, 84), "#1b1a18"); ImageDraw.Draw(im).text((100, 42), "M301", "#e9e3d2", font=f(62), anchor="mm"); look.define("main_m301", "image", image=picture("main_m301", im), roughness=0.5)


def steel_door(F, u, y, d, s=1, w=0.86, h=2.10, leaf="main_steeldoor"):
    """Door with a narrow glass slit, knob and overhead closer. s: side of the knob."""
    v = u + w; k = v - 0.17 if s > 0 else u + 0.17; F.quad(leaf, u, v, y, y + h, d + 0.022)
    for a, b in ((u - 0.045, u), (v, v + 0.045)): F.bar("main_jamb", a, b, y, y + h + 0.045, d, d + 0.05, "yY")
    F.bar("main_jamb", u, v, y + h, y + h + 0.045, d, d + 0.05, "eY"); F.quad("main_jamb", k - 0.075, k + 0.075, y + 1.17, y + 1.73, d + 0.027); F.quad("main_milk", k - 0.05, k + 0.05, y + 1.20, y + 1.70, d + 0.032)
    n = v - 0.07 if s > 0 else u + 0.07; F.bar("alu", n - 0.03, n + 0.03, y + 0.96, y + 1.02, d + 0.022, d + 0.085); c = u + w / 2 + s * 0.1; F.bar("main_rail", c - 0.11, c + 0.11, y + h - 0.09, y + h - 0.02, d + 0.022, d + 0.09, "Y"); F.bar("main_rail", c - s * 0.35 - 0.16, c - s * 0.35 + 0.16, y + h - 0.02, y + h, d + 0.10, d + 0.12, "eY")


def bench(F, u, y, d, w=1.9):
    for i in range(3): F.box("main_bench", u - w / 2, u + w / 2, y + 0.42, y + 0.455, d + 0.05 + 0.125 * i, d + 0.15 + 0.125 * i, F.ends if i == 1 else "")
    for q in (-1, 1): F.box("main_bench", u + q * (w / 2 - 0.16) - 0.03, u + q * (w / 2 - 0.16) + 0.03, y, y + 0.42, d + 0.07, d + 0.37, "yY")
    F.stop(u - w / 2, u + w / 2, y, y + 0.46, d, d + 0.40)


def noticeboard(F, u, y, d, w=1.55):
    """Glazed cabinet on scrolled brackets."""
    F.box("main_black", u - w / 2, u + w / 2, y + 1.10, y + 2.18, d + 0.001, d + 0.15, F.back); F.quad("main_glass", u - w / 2 + 0.05, u + w / 2 - 0.05, y + 1.15, y + 2.13, d + 0.156)
    for i in range(4): c = u - w / 2 + 0.15 + (w - 0.3) * i / 3; F.bar("main_black", c - 0.018, c + 0.018, y + 0.86, y + 1.10, d, d + 0.09, "Y")


# ------------------------------------------------------------------ first floor, after the posted evacuation plan
ROOM_W = (-10.05, -18.99, -27.93, -36.87, -45.81, -54.75)          # partitions of the front row, on every second pilaster
ROOM_E = (10.05, 19.05, 28.05, 37.05, 46.05, 55.05)
REAR_W = ((-54.6, "E"), (-54.6, "W"), (-45.7, "E"), (-45.7, "W"), (-36.7, "E"), (-36.7, "W"), (-27.8, "E"), (-27.8, "W"), (-14.3, "E"), (-14.3, "W"))          # partition, and the side of its room on which the door lies seen from that room: E the room's east end
REAR_E = (10.05, 18.3, 27.5, 36.8, 46.1, 55.4)
PLATES = ["M107", "M108", "M109", "M110", "M111", "M112", "M112A", "M112B", "M113A", "M113B", "M114", "M115", "M117", "M118", "M119", "M120", "M121", "M122", "M123", "ELEVATOR", "1", "2", "3", "4"]


def first_pictures():
    """Room plates of the kind seen at M301, and the two evacuation plans, drawn anew from the lines in evac_plan.json."""
    f = lambda n: ImageFont.truetype(FONTS["sans"], n); im = Image.new("RGB", (1024, 1024), "#1b1a18"); d = ImageDraw.Draw(im)
    for i, s in enumerate(PLATES): d.text((256 * (i % 4) + 128, 108 * (i // 4) + 54), s, "#e9e3d2" if len(s) > 1 else "#ff3b24", font=f(74 if len(s) < 5 else 62 if len(s) < 6 else 40), anchor="mm")
    d.text((256, 750), "M106", "#e9e3d2", font=f(84), anchor="mm"); d.text((256, 835), "ADMISSION OFFICE", "#e9e3d2", font=f(46), anchor="mm"); look.define("main_plates", "image", image=picture("main_plates", im), roughness=0.5)
    data = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "evac_plan.json"))); im = Image.new("RGB", (1024, 1024), "#e9e6df"); d = ImageDraw.Draw(im)
    for n, k in enumerate(("west", "east")):
        q = data[k]; top = 512 * n; x0, x1, z0, z1 = q["box"]; w = 696; s = min((w - 30) / (x1 - x0), 306 / (z1 - z0)); ox, oy = (w - s * (x1 - x0)) / 2, top + 76; at = lambda x, z: (ox + (x - x0) * s, oy + (z - z0) * s)
        d.rectangle([0, top, w, top + 62], fill="#a13932"); d.text((w / 2, top + 31), "EMERGENCY EVACUATION PLAN", "#f0ece2", font=f(34), anchor="mm"); d.rectangle([0, top + 418, w, top + 511], fill="#1f2d6d")
        for a, b, c, e in q["walls"]: d.line([*at(a, b), *at(c, e)], fill="#4a4a48", width=3)
        for x, z, t in q["names"]: d.text(at(x, z), t, "#4a4a48", font=f(12 if len(t) < 5 else 11), anchor="mm")
        x, z = at(*q["here"]); d.ellipse([x - 7, z - 7, x + 7, z + 7], fill="#c2402f"); d.text((w / 2, top + 398), "GROUND FLOOR  MAIN BUILDING", "#4a4a48", font=f(20), anchor="mm")
        for i, c in enumerate(("#e9e6df", "#a8402f", "#e9e6df")): d.rectangle([24 + i * 222, top + 432, 226 + i * 222, top + 498], fill=c)
    look.define("main_evac", "image", image=picture("main_evac", im), roughness=0.25)


def plate(F, u, v, name, d, w=0.26, h=0.11):
    """Dark plate with pale letters. u: middle, v: lower edge."""
    if name == "M106": a, b, c, e = 0, 512, 692, 880; w, h = 0.46, 0.17
    else: i = PLATES.index(name); a, c = 256 * (i % 4), 108 * (i // 4); b, e = a + 256, c + 108; (a, b) = (a + 76, b - 76) if len(name) == 1 else (a, b)
    F.bar("main_black", u - w / 2 - 0.008, u + w / 2 + 0.008, v - 0.008, v + h + 0.008, d, d + 0.012); uv = [(x / 1024, 1 - y / 1024) for x, y in ((a + 2, e - 2), (b - 2, e - 2), (b - 2, c + 2), (a + 2, c + 2))]; F.quad("main_plates", u - w / 2, u + w / 2, v, v + h, d + 0.016, uv)


def plan_board(F, u, y, which, w=0.90, h=0.66):
    """The posted plan. That it hangs here is its own "you are here"; its size is an estimate."""
    v = y + 1.22; n = ("west", "east").index(which); F.bar("main_black", u - w / 2 - 0.02, u + w / 2 + 0.02, v - 0.02, v + h + 0.02, 0.0, 0.016); t = 1 - n / 2; F.quad("main_evac", u - w / 2, u + w / 2, v, v + h, 0.020, [(0, t - 0.4995), (696 / 1024, t - 0.4995), (696 / 1024, t - 0.0005), (0, t - 0.0005)])


def extinguisher(F, u, y, d):
    """Red cylinder on the wall where the plan marks one. No label."""
    K = F.k; c = F.p(u, 0, d + 0.10); b = y + 0.75; K.cyl("main_extinguisher", (c[0], c[2]), 0.072, b, b + 0.42, 14); K.cyl("main_extinguisher", (c[0], c[2]), 0.072, b + 0.42, b + 0.48, 14, r1=0.025); K.cyl("main_black", (c[0], c[2]), 0.022, b + 0.48, b + 0.54, 8)
    K.tube("main_black", F.p(u, b + 0.53, d + 0.05), F.p(u, b + 0.57, d + 0.19), 0.010, 5); K.tube("main_black", F.p(u + 0.02, b + 0.50, d + 0.10), F.p(u + 0.085, b + 0.38, d + 0.12), 0.009, 5); K.tube("main_black", F.p(u + 0.085, b + 0.38, d + 0.12), F.p(u + 0.085, b + 0.12, d + 0.12), 0.009, 5); F.bar("main_liftframe", u - 0.05, u + 0.05, b + 0.30, b + 0.34, d, d + 0.09)


def room_doors(F, doors, y):
    """doors: (x of the western edge, side of the knob in x, plate). F faces north or south."""
    s = F.u[0]
    for x, k, name in doors:
        u = x if s > 0 else -x - 0.86; steel_door(F, u, y, 0.0, k * s)
        if name: plate(F, u + 0.43, y + 2.20, name, 0.0)


def first_floor(K):
    """Doors, room numbers, fire extinguishers and the lift's neighbours of the first floor. Rooms, partitions and the two doors at the ends of every room: SEEN on the two photographed boards
    "GROUND FLOOR MAIN BUILDING". Numbers M101 to M105 stand only in a student's plan and are left out. Which of a room's two doors carries the number is an ESTIMATE, and ROOM 118 is printed on both boards, once on each side of the canteen: only the western one has a plate. Leaves, frames and plates are those of the upper floors (ESTIMATE here)."""
    y = FL[0]; e = 0.35; w = 0.86; S = Wall(K, N_FRONT + GAL, "z"); A, B = Wall(K, N_WEST - GAL, "Z"), Wall(K, N_EAST - GAL, "Z")
    left, right = lambda p: (p - e - w, -1), lambda p: (p + e, 1)          # door at the east end of the room west of the partition; at the west end of the room east of it
    with fine(K):
        row = [(*left(-10.05), "M107")]
        for i, p in enumerate(ROOM_W[1:]): row += [(*right(p), None), (*left(p), f"M{108 + i}")]
        for i, p in enumerate(ROOM_E): row += ([(*left(p), None)] if i else []) + [(*right(p), "M106" if i == 0 else None)]
        row += [(*right(-63.56), None), (*left(64.0), None)]; room_doors(S, row, y); names = {(-54.6, "E"): "M112B", (-54.6, "W"): "M113A", (-45.7, "E"): "M113B", (-45.7, "W"): "M114", (-36.7, "W"): "M115", (-27.8, "W"): "M117", (-14.3, "W"): "M118"}
        room_doors(A, [(*(left(p) if s == "E" else right(p)), names.get((p, s))) for p, s in REAR_W] + [(*right(-63.30), "M112A")], y)
        room_doors(B, [q for i, p in enumerate(REAR_E) for q in ([(*left(p), None)] if i else []) + [(*right(p), (None, "M119", "M120", "M121", "M122", "M123")[i])]] + [(*left(64.24), None)], y)
        F = Wall(K, 58.6, "x"); steel_door(F, -15.69, y, 0.0, 1, 0.925); steel_door(F, -14.715, y, 0.0, -1, 0.925)          # double door of the large hall at the east end
        for F, u in ((Wall(K, HALL_W, "x"), -35.85), (Wall(K, HALL_E, "X"), 30.87)): steel_door(F, u, y, 0.0, 1, 0.915); steel_door(F, u + 0.925, y, 0.0, -1, 0.915)          # double doors of the canteen to both rear corridors, on both boards
        extinguisher(S, 32.9, y, 0.0)


def middle(K, ze, c, d):
    """First floor between the small courts: CEA and CSD fill both galleries, one corridor runs between them, and the back corridor goes through. SEEN on the east board; the finishes are those of the other corridors."""
    y, t = FL[0], TOPS[0]; x0, x1 = CROSS; a, b = C1_E + 0.32, C2_W - 0.32; n, s = N_EAST, N_FRONT; m = "main_corr"; way = unary_union([rect(x0, n, x1, s), rect(c, ze, d, n)])
    K.flat("main_green", way, y); K.flat("main_ceiling", way, t, -1); deck(K, way.buffer(0.2, join_style=2), y)
    for F, L in ((Wall(K, s, "Z"), ((a, x0), (x1, b))), (Wall(K, n, "z"), ((-x0, -a), (-b, -x1))), (Wall(K, ze, "Z"), ((c, d),)), (Wall(K, x0, "X"), ((-s, -n),)), (Wall(K, x1, "x"), ((n, s),))):
        for p, q in L:
            F.quad(m, p, q, y, t)
            with fine(K): F.bar("main_maroon", p, q, y, y + 0.14, 0.0, 0.02, "ey")
    with fine(K):
        for z, k in ((-26.27, 1), (-21.21, 1), (-19.40, 1), (-11.53, -1)): steel_door(Wall(K, x0, "X"), -z - 0.86, y, 0.0, k)
        steel_door(Wall(K, x1, "x"), -21.25, y, 0.0, -1); extinguisher(Wall(K, x1, "x"), -19.26, y, 0.0); extinguisher(Wall(K, s, "Z"), 35.67, y, 0.0); plan_board(Wall(K, s, "Z"), 25.76, y, "east")
        for z in (-27.5, -22.9, -18.3, -13.7): K.box("main_white", 31.53, 32.77, t - 0.09, t, z - 0.09, z + 0.09, "Y"); [K.box("main_tube", 31.55, 32.75, t - 0.125, t - 0.095, z + o - 0.016, z + o + 0.016, "Y") for o in (-0.045, 0.045)]
        for x in (28.4, 33.0, 37.6): K.box("main_white", x - 0.09, x + 0.09, t - 0.09, t, (ze + n) / 2 - 0.62, (ze + n) / 2 + 0.62, "Y"); [K.box("main_tube", x + o - 0.016, x + o + 0.016, t - 0.125, t - 0.095, (ze + n) / 2 - 0.60, (ze + n) / 2 + 0.60, "Y") for o in (-0.045, 0.045)]
    for p, q in ((a - 0.3, x0), (x1, b + 0.3)): col(K, p, q, FOOT, t + 0.2, n, s)


def ends(K):
    """First floor: both corridors go on past the last rooms, as on the evacuation boards. In the west to a double door, in the east to the covered walk round the large hall, where two steps lead down to the walk's floor. Beside the
    front corridor a bay with the doors of a toilet, a small room and the stairs at each end; in the north-west the same doors stand in one wall. What lies behind them is not built, and how they look is taken from the other doors (ESTIMATE)."""
    y, t, m = FL[0], TOPS[0], "main_corr"; zi, zw, ze = N_FRONT + GAL, N_WEST - GAL, N_EAST - GAL; low = 1.94; W0, E0 = -67.20, 68.20; g = K.group; K.group = "main"
    def wall(at, f, p, q, top=t, lo=y):
        F = Wall(K, at, f); F.quad(m, p, q, lo, top)
        with fine(K): F.bar("main_maroon", p, q, lo, lo + 0.14, 0.0, 0.02, "ey")
        return F
    def floor(x0, x1, z0, z1, top, more=()):
        S = unary_union([rect(x0, z0, x1, z1), *more]); n = round((x1 - x0) / 4.5); s = (x1 - x0) / n; T = unary_union([rect(x0 + s * k + 0.22, z0 + 0.40, x0 + s * (k + 1) - 0.22, z1 - 0.40) for k in range(n)])
        K.flat("main_terr", T, y); K.flat("main_green", S.difference(T), y); K.flat("main_ceiling", S, top, -1); deck(K, S.buffer(0.1, join_style=2), y)
        with fine(K):
            for k in range(n):
                x, z = x0 + s * (k + 0.5), (z0 + z1) / 2; K.box("main_white", x - 0.09, x + 0.09, top - 0.09, top, z - 0.62, z + 0.62, "Y"); [K.box("main_tube", x + o - 0.016, x + o + 0.016, top - 0.125, top - 0.095, z - 0.60, z + 0.60, "Y") for o in (-0.045, 0.045)]
    def two(F, u, lo=y):
        with fine(K): steel_door(F, u, lo, 0.0, 1, 0.915); steel_door(F, u + 0.925, lo, 0.0, -1, 0.915)
    for s, xa, xo, top in ((-1, 63.70, -W0, t), (1, 64.10, E0, low)):          # bay beside the front corridor, inside the foot of the end tower
        xc = xa + 1.92; z1, z2 = -5.70, -3.85; H = Half(K, s); bay_ = [H.area(xa, zi, xc, z1), H.area(xc, zi, xo, z2)]
        floor(*((W0, -58.1) if s < 0 else (58.6, E0)), N_FRONT, zi, top, bay_)
        face = lambda a, b: (a, b) if s < 0 else (-b, -a)          # from the middle of the building outwards, seen from the corridor
        small = wall(z1, "z", *face(xa, xc), top); back = wall(z2, "z", *face(xc, xo), top); out = "x" if s < 0 else "X"; v = lambda f, a, b: (a, b) if f == "x" else (-b, -a)
        wall(s * xa, out, *v(out, zi, z1), top); wall(s * xc, out, *v(out, z1, z2), top)
        F = Wall(K, s * xo, "X" if s < 0 else "x")          # towards the stairs
        a, b = v("X" if s < 0 else "x", zi, z2); F.quad(m, a, b, y, top)
        with fine(K): F.bar("main_maroon", a, b, y, y + 0.14, 0.0, 0.02, "ey"); steel_door(small, (xa + 0.55) if s < 0 else -(xa + 0.55) - 0.86, y, 0.0, 1); steel_door(back, (xc + 0.62) if s < 0 else -(xc + 0.62) - 0.86, y, 0.0, 1)
        two(F, (a + b) / 2 - 0.92)
    # front corridor: west
    wall(N_FRONT, "Z", W0, -58.1); wall(zi, "z", 58.1, 63.70); two(wall(W0, "X", -zi, -N_FRONT), 7.40)
    col(K, W0, -58.1, FOOT, t, N_FRONT - 0.2, N_FRONT); col(K, W0 - 0.2, W0, FOOT, t, N_FRONT - 0.2, zi)
    # back corridor: west. Behind x -63.5 the wall steps in, because the closed rooms of the pavilion end there
    zn = -35.70; floor(W0, -58.1, zw, N_WEST, t); wall(N_WEST, "z", 58.1, -W0); wall(zw, "Z", -63.54, -58.1); wall(-63.54, "X", -zn, -zw); F = wall(zn, "Z", W0, -63.54)
    with fine(K): steel_door(F, -66.95, y, 0.0, 1); steel_door(F, -65.00, y, 0.0, -1)
    two(wall(W0, "X", -N_WEST, -zn), 33.50); col(K, W0, -58.1, FOOT, t, N_WEST, N_WEST + 0.2); col(K, W0 - 0.2, W0, FOOT, t, zw, N_WEST); col(K, W0, -63.54, FOOT, t, zw, zn)
    # front corridor: east, under the lower ceiling of the walk
    wall(N_FRONT, "Z", 58.6, E0, low); wall(zi, "z", -64.10, -58.6, low); Wall(K, 58.6, "x").quad(m, N_FRONT, zi, low, t); Wall(K, E0, "X").quad(m, -N_FRONT, 10.62, -1.36, low); col(K, 58.6, E0, FOOT, t, -10.6, N_FRONT); col(K, 58.6, 64.1, TOPS[0], 13.0, N_FRONT, zi)
    # back corridor: east
    X1 = 64.40; z3 = -33.05; floor(58.6, X1, ze, N_EAST, low); wall(N_EAST, "z", -X1, -58.6, low); wall(ze, "Z", 58.6, 64.30, low); Wall(K, 58.6, "x").quad(m, ze, N_EAST, low, t); Wall(K, X1, "X").quad(m, 29.38, -N_EAST, -1.36, low); K.box(m, X1 - 0.16, X1, y, low, ze, z3, "yYz"); col(K, X1 - 0.16, X1, FOOT, t, ze, z3); col(K, 58.6, X1, FOOT, t, N_EAST, -29.4)
    for x, a, b in ((E0, -10.60, zi), (X1, z3, -29.40)):          # two steps down to the walk
        K.poly("main_slab", [(x, -1.16, a), (x, -1.16, b), (x, y, b), (x, y, a)], (1, 0, 0)); K.box("main_slab", x, x + 0.32, -1.36, -1.16, a, b, "yx"); ramp(K, (x - 0.05, y, a), (x - 0.05, y, b), (x + 0.64, -1.35, b), (x + 0.64, -1.35, a))
    two(Wall(K, -10.58, "Z"), 68.60, -1.35)          # double door of the large hall towards the walk
    K.group = g


def lift(K):
    """The lift in the corner of the large court, on all four floors. Place and plan: evacuation plan, a student's word and his picture of the place. Look: a video picture of a single lift in a narrow recess with a steel window
    in each side wall, two brushed leaves set back in the plaster and a white plate with a red display at the right (95JtXQUU2jI). The barred windows in the side of the shaft are seen from the court (fair_2.jpg).
    That the picture shows this lift, and the same on every floor, is INFERRED. No lamp is seen in the recess: its light comes from the windows, and in the evening from a lamp of the corridor."""
    x0, x1, zb = RECESS; z1 = N_FRONT; m = "main_corr"; F, B = Wall(K, z1, "Z"), Wall(K, zb, "Z"); c = (x0 + x1) / 2; w, h, r = 0.47, 2.12, 0.12; za, zc, sill, head = LIGHT
    for l, (y, t) in enumerate(zip(FL, TOPS)):
        K.group = "main"; F.quad(m, BLOCK[0] - 0.1, x0, y, t + 0.06); F.quad(m, x1, -TO, y, t + 0.06); K.flat("main_ceiling", rect(BLOCK[0], z1 - 0.06, -TO + 0.05, z1 + 0.05), t + 0.008, -1); [B.quad(m, p, q, lo, t) for p, q, lo in ((x0, c - w, y), (c - w, c + w, y + h), (c + w, x1, y))]
        for x, xo, n in ((x0, BLOCK[0], 1), (x1, BLOCK[2], -1)):          # side walls with their window
            side = lambda p, q, lo, hi: K.poly(m, [(x, lo, p), (x, lo, q), (x, hi, q), (x, hi, p)], (n, 0, 0)); side(zb, za, y, t); side(zc, z1, y, t); side(za, zc, y, y + sill); side(za, zc, y + head, t)
            K.poly(m, [(x, y + sill, za), (x, y + sill, zc), (xo, y + sill, zc), (xo, y + sill, za)], (0, 1, 0)); K.poly(m, [(x, y + head, za), (x, y + head, zc), (xo, y + head, zc), (xo, y + head, za)], (0, -1, 0))
            for z, k in ((za, 1), (zc, -1)): K.poly(m, [(x, y + sill, z), (xo, y + sill, z), (xo, y + head, z), (x, y + head, z)], (0, 0, k))
            u = xo + n * 0.055; g = (zc - za) / 3
            with fine(K):
                for i in range(4): z = min(max(za + g * i, za + 0.02), zc - 0.02); e = 0.02 if i in (0, 3) else 0.012; K.box("main_frame", u - 0.018, u + 0.018, y + sill, y + head, z - e, z + e, "yY")
                for i in range(8): v = min(max(y + sill + (head - sill) * i / 7, y + sill + 0.02), y + head - 0.02); e = 0.02 if i in (0, 7) else 0.022 if i == 5 else 0.010; K.box("main_frame", u - 0.016, u + 0.016, v - e, v + e, za, zc, "zZ")
        for x, k in ((c - w, 1), (c + w, -1)): K.poly(m, [(x, y, zb), (x, y, zb - r), (x, y + h, zb - r), (x, y + h, zb)], (k, 0, 0))          # plaster reveal of the door
        K.poly(m, [(c - w, y + h, zb), (c + w, y + h, zb), (c + w, y + h, zb - r), (c - w, y + h, zb - r)], (0, -1, 0))
        K.flat("main_liftfloor", rect(x0, zb - r, x1, z1 + 0.05), y + 0.004); (l and K.flat("main_ceiling", rect(x0, zb, x1, z1 + 0.02), t, -1)); deck(K, rect(x0, zb, x1, z1).buffer(0.15), y)          # over the corridor's floor, so that no light comes through the joint
        with fine(K):
            for p, q in ((BLOCK[0], x0), (x1, -TO)): F.bar("main_maroon", p, q, y, y + 0.14, 0.0, 0.02, "y")
            for p, q in ((x0, c - w), (c + w, x1)): B.bar("main_liftskirt", p, q, y, y + 0.12, 0.0, 0.015, "ey")
            K.box("main_liftskirt", x0, x0 + 0.015, y, y + 0.12, zb, z1, "yxz"); K.box("main_liftskirt", x1 - 0.015, x1, y, y + 0.12, zb, z1, "yXz")
            B.quad("main_lift", c - w, c - 0.003, y, y + h, -r + 0.004); B.quad("main_lift", c + 0.003, c + w, y, y + h, -r + 0.004); B.quad("main_black", c - w, c + w, y, y + h, -r); K.flat("main_liftframe", rect(c - w, zb - r, c + w, zb - r + 0.06), y + 0.008)
            e = c + w + 0.20; B.bar("main_liftplate", e - 0.06, e + 0.06, y + 1.24, y + 1.64, 0.0, 0.018); B.quad("main_black", e - 0.040, e + 0.040, y + 1.50, y + 1.60, 0.020)
            for k, (a0, a1, b0, b1) in enumerate(((-1, 1, 2, 2), (1, 1, 1, 2), (1, 1, 0, 1), (-1, 1, 0, 0), (-1, -1, 0, 1), (-1, -1, 1, 2), (-1, 1, 1, 1))):          # seven strokes, red as in the picture
                if k in ((1, 2), (0, 1, 6, 4, 3), (0, 1, 6, 2, 3), (5, 6, 1, 2))[l]: B.quad("entrance_led", e + 0.017 * a0 - 0.0035, e + 0.017 * a1 + 0.0035, y + 1.515 + 0.035 * b0 - 0.0035, y + 1.515 + 0.035 * b1 + 0.0035, 0.022)
            q = B.p(e, y + 1.36, 0.022); K.poly("main_black", [(q[0] + 0.020 * math.cos(math.pi * i / 6), q[1] + 0.020 * math.sin(math.pi * i / 6), q[2]) for i in range(12)], (0, 0, 1)); K.poly("main_lift", [(q[0] + 0.015 * math.cos(math.pi * i / 6), q[1] + 0.015 * math.sin(math.pi * i / 6), q[2] + 0.002) for i in range(12)], (0, 0, 1))
            plate(F, x1 + 0.45, y + 1.72, "ELEVATOR", 0.0, 0.34, 0.11)
            if l < 3: x = -12.10; K.box("main_white", x - 0.09, x + 0.09, t - 0.09, t, -9.10, -7.86, "Y"); [K.box("main_tube", x + o - 0.016, x + o + 0.016, t - 0.125, t - 0.095, -9.08, -7.88, "Y") for o in (-0.045, 0.045)]          # the bay before the lift had none (ESTIMATE)
    K.group = "main"


def porch_wall(K, z):
    """Back wall of the porch under the front stairs: a wide dark doorway in its west half with a small red sign above (SEEN, 2017) and a second opening in the east half (SEEN 2019 as a narrow dark doorway; its width is INFERRED).
    Both stand open, as the client says. Same paint as the porch."""
    w, y, top = 2.13, WAY[2], 0.43; h = y + 2.10; m = "g_wall_cream"; L = ((-1.70, -0.20), (0.20, 1.70)); E = [-w] + [v for q in L for v in q] + [w]; z0, z1 = z - 0.14, z + 0.012
    for s, zz, hi in ((1, z1, top), (-1, z0, -0.25)):
        K.group = "main" if s > 0 else "entrance_in"; F = Wall(K, zz, "Z" if s > 0 else "z")          # the front gets dark in the evening like everything outside
        for a, b, lo in [(a, b, y - 0.02) for a, b in zip(E[::2], E[1::2])] + [(a, b, h) for a, b in L]: F.quad(m, *((a, b) if s > 0 else (-b, -a)), lo, hi)
    K.group = "main"
    with entrance(K):
        for a, b in L:
            K.poly(m, [(a, h, z0), (b, h, z0), (b, h, z1), (a, h, z1)], (0, -1, 0))
            for x, n in ((a, 1), (b, -1)): K.poly(m, [(x, y, z0), (x, y, z1), (x, h, z1), (x, h, z0)], (n, 0, 0))
    with fine(K): K.box("main_redpaint", -1.08, -0.83, h + 0.16, h + 0.28, z1, z1 + 0.015, "z"); K.tube("main_pvc", (-2.11, h + 0.07, z1 + 0.012), (2.11, h + 0.07, z1 + 0.012), 0.012, 5)
    for a, b in zip(E[::2], E[1::2]): col(K, a, b, y - 0.2, 0.0, z0, z1)
    for a, b in L: col(K, a, b, h, 0.0, z0, z1)


def rooms(F, a, b, y, top, d, i, l, rng, counters=False, windows=False):
    """Inner wall of a gallery bay: plain apricot wall over a brown-red skirting, cast vents high up, and either a pair of doors or what hangs and stands on the wall."""
    m = (a + b) / 2; F.quad("main_corr", a, b, y, top, d); hi = min(top - 0.20, y + 3.05); v0, v1 = a + 0.20, b - 0.20; w = v1 - v0
    for p, q in ([(v0, v0 + 0.37 * w), (v1 - 0.37 * w, v1)] if l == 3 and w > 2.5 else [(v0, v1)]):          # two groups in every bay of the top floor (NEU Fair 2026)
        n = max(1, round((q - p) / 1.04 * 4) / 4); F.quad("main_slits", p, q, y + 2.46, hi, d + 0.006, [(0, 0), (n, 0), (n, 1), (0, 1)])
    window = counters and l == 1 and i < 3; door = (i + l) % 2 == 1 and not window; m301 = counters and (i, l) == (1, 2)
    with fine(F.k):
        F.bar("main_maroon", a, b, y, y + 0.14, d, d + 0.018, "ey")
        if l == 3: F.bar("main_black", a, b, y + 2.33, y + 2.375, d, d + 0.03, "e")
        if l == 0:                                                             # doors of the first floor: see first_floor()
            if door: rng.uniform(-0.4, 0.4)
        elif windows:                                                          # west side of the large court: louvre window beside a door in nearly every bay (d79Td4TBNj0)
            s = 1 if (i + l) % 3 else -1; x0, x1 = (a + 0.45, a + 2.55) if s > 0 else (b - 2.55, b - 0.45); steel_door(F, b - 1.55 if s > 0 else a + 0.69, y, d, s)
            F.quad("main_glass", x0, x1, y + 1.02, y + 2.20, d + 0.012); F.bar("main_frame", x0 - 0.05, x1 + 0.05, y + 0.96, y + 1.02, d, d + 0.06); F.bar("main_frame", x0 - 0.05, x1 + 0.05, y + 2.20, y + 2.26, d, d + 0.045)
            for k in range(5): u = x0 + (x1 - x0) * k / 4; F.bar("main_frame", u - 0.025, u + 0.025, y + 1.02, y + 2.20, d, d + 0.04, "yY")
        elif door:
            u = m - 1.10 + rng.uniform(-0.4, 0.4); steel_door(F, u, y, d, 1, leaf="main_brownleaf" if m301 else "main_steeldoor"); steel_door(F, u + 1.32, y, d, -1)
            if m301: F.bar("main_door", u - 0.56, u - 0.21, y + 1.35, y + 1.85, d, d + 0.02); F.quad("main_paper", u - 0.53, u - 0.24, y + 1.38, y + 1.82, d + 0.023); F.bar("main_black", u + 0.29, u + 0.57, y + 2.20, y + 2.32, d, d + 0.05); F.quad("main_m301", u + 0.30, u + 0.56, y + 2.205, y + 2.315, d + 0.055, SLIT)     # the one number seen in a photo; which door carries it is not known
        elif window:                                                                      # service windows with a wooden counter in the three bays next to the arch of the lobby, small plates above, one long board (INCTV film; its words cannot be read)
            x0, x1 = a + 0.25, b - 0.25; F.quad("main_milk", x0, x1, y + 1.08, y + 2.02, d + 0.012); F.bar("main_door", x0 - 0.05, x1 + 0.05, y + 1.02, y + 1.08, d, d + 0.24)
            for k in range(6): u = x0 + (x1 - x0) * k / 5; F.bar("main_frame", u - 0.03, u + 0.03, y + 1.08, y + 2.02, d, d + 0.045, "yY")
            F.bar("main_frame", x0 - 0.03, x1 + 0.03, y + 2.02, y + 2.07, d, d + 0.045)
            for u in (x0 + (x1 - x0) * q for q in (0.1, 0.5, 0.9)): F.bar("main_black", u - 0.13, u + 0.13, y + 2.12, y + 2.22, d, d + 0.03)
            if i == 1: F.bar("main_frame", m - 1.03, m + 1.03, y + 2.40, y + 2.88, d, d + 0.05); F.quad("main_board", m - 1.0, m + 1.0, y + 2.43, y + 2.85, d + 0.055)
        else:
            if (i // 2 + l) % 2: noticeboard(F, m + 0.9, y, d)
            else: bench(F, m + rng.uniform(-0.5, 0.5), y, d)
            c = m - 1.3; F.quad("main_paper", c - 0.12, c + 0.12, y + 1.40, y + 1.74, d + 0.006)


def red_pipes(F, u0, u1, y, d):
    """Four red conduits on hanging struts along the wall."""
    K = F.k
    with fine(K):
        for i in range(4): c = d + 0.26 + 0.075 * i; K.tube("main_redpipe", F.p(u0, y + 2.78, c), F.p(u1, y + 2.78, c), 0.021, 5)
        n = round((u1 - u0) / 1.5)
        for i in range(n):
            u = u0 + (u1 - u0) * (i + 0.5) / n; F.box("main_ac_dark", u - 0.02, u + 0.02, y + 2.715, y + 2.755, d + 0.16, d + 0.72, "Y")
            for c in (0.20, 0.68): K.tube("main_ac_dark", F.p(u, y + 2.755, d + c), F.p(u, y + 3.31, d + c), 0.006, 3)


def gallery(F, us, seed, depth=GAL, low=(), solid=True, end=1.50, pipes=(2,)):
    """Four storeys of open corridor. us: axes of the piers. low: bays without balustrade on the ground floor. Floors and ceilings come from corridors()."""
    K = F.k; rng = random.Random(seed); pw = 0.23
    for u in us:
        F.box("main_pil", u - pw, u + pw, -0.99, SOF, -0.36, 0.0, "yY"); F.box("main_plinth", u - pw - 0.01, u + pw + 0.01, FOOT, -0.985, -0.37, 0.012, "y"); bracket(F, u, end); F.box("main_corr", u - pw - 0.004, u + pw + 0.004, SOF - 0.01, TOPS[3], -0.37, -0.005, "yY"); F.stop(u - pw, u + pw, FOOT, SOF, -0.36, 0.0)
    for l in pipes: red_pipes(F, us[0], us[-1], FL[l], -depth)
    if seed == 101: red_pipes(F, us[5], us[-1], FL[1], -depth)                    # fair_2.jpg (2026) shows them on the second floor too, away from the corner block
    for i, u in enumerate(us[1:-1]):                                             # blue bins at every fourth post of the upper floors
        for l in (1, 2, 3):
            if (i + 2 * l) % 4 == 1:
                with fine(K): F.box("main_blue", u - 0.21, u + 0.21, FL[l], FL[l] + 0.90, -0.80, -0.38, "y"); F.box("main_blue", u - 0.225, u + 0.225, FL[l] + 0.90, FL[l] + 1.0, -0.815, -0.365)
                F.stop(u - 0.225, u + 0.225, FL[l], FL[l] + 1.0, -0.815, -0.36)
    for i, u in enumerate(us[1:-1]):                                             # house rules on the posts, facing whoever keeps to the right
        for l in range(1, 4 if seed == 110 else 3):                              # on the first floor no picture shows one
            v = FL[l] + 1.75; s = -1 if (i + l) % 2 else 1; e = u + s * (pw + 0.006); w = [F.p(e, v, -0.34), F.p(e, v, -0.02), F.p(e, v + 0.22, -0.02), F.p(e, v + 0.22, -0.34)]
            with fine(K): K.poly("main_walk", w, (s * F.u[0], 0, s * F.u[1]), SLIT if s < 0 else [SLIT[k] for k in (1, 0, 3, 2)])
    for i, (p, q) in enumerate(zip(us, us[1:])):
        a, b = p + pw, q - pw; m = (a + b) / 2
        for l, y in enumerate(FL):
            PANELS.append((l, F.flat(p + 0.22, q - 0.22, -depth + 0.40, -0.70)))
            if l < 3:
                with fine(K):                                                    # joists between the beams
                    for k in range(6): c = p + 0.13 + (q - p - 0.26) * (k + 0.5) / 6; F.box("main_ceiling", c - 0.035, c + 0.035, TOPS[l] - 0.10, TOPS[l], -depth, -0.32, "Y" + F.f + F.back)
                    if l and (i + l) % 2:
                        for s in (-1, 1):
                            x, o = q - 0.75, (-depth - 0.30) / 2 + 0.42 * s; e = [(math.cos(math.pi * k / 5), math.sin(math.pi * k / 5)) for k in range(10)]; K.poly("main_arrow", [F.p(x + 0.13 * c, y + 0.004, o + 0.13 * z) for c, z in e], (0, 1, 0), [(0.5 + 0.5 * z * s, 0.5 + 0.5 * c * s) for c, z in e])
            top = TOPS[l]; free = l == 0 and i in low
            if l == 0 and seed in (106, 109): F.quad("main_wall", p, q, y - 0.01, FL[1] - 0.72, -0.098); F.stop(a, b, FOOT, top, -0.32, -0.10)          # wall of CEA and CSD towards their court
            if l or not free: F.bar("main_wall", a, b, y - 0.73 if l else FOOT, y + 0.20, -0.32, -0.10, "e" if l else "ey"); F.inside("main_plum", a, b, y, y + 0.20, -0.32); F.inside("main_wall", a, b, y - 0.73 if l else y - 0.02, y, -0.32)
            elif seed == 103:          # behind the stage: a landing up to the stage wall with two short steps to each side (the boards draw steps both ways; that they lead down, and how many there are, is an ESTIMATE)
                F.bar("main_plinth", a, b, FOOT, y, -0.32, -0.10, "ey", top="main_slab"); x0, x1 = WEST_X - 0.10, -52.42; z0, z1 = sorted((-a, -b)); K.box("main_slab", x0, x1, FOOT, y, z0, z1, "yxX"); deck(K, rect(x0 - 0.3, z0, x1, z1), y)
                for za, zb in ((z0 - 0.30, z0), (z1, z1 + 0.30)): K.box("main_slab", x0 + 0.12, x1, FOOT, y - 0.14, za, zb, "yX"); deck(K, rect(x0 + 0.12, za, x1, zb), y - 0.14)
            else: F.bar("main_plinth", a, b, FOOT, y, -0.32, -0.10, "ey", top="main_slab"); F.bar("main_slab", a + 0.1, b - 0.1, FOOT, -1.11, -0.10, 0.25, "y"); deck(K, F.flat(a, b, -0.5, 0.0), y); deck(K, F.flat(a, b, -0.05, 0.25), -1.11)
            F.box("main_corr", p - 0.13, p + 0.13, top - 0.42, top, -depth, -0.34, F.back + F.f + "Y")
            if not free:
                with fine(K):
                    pierced(F, a, b, y, -0.21, solid and l == 1)
                    if l == 1 and seed in (106, 109): F.bar("main_panel", a, b, y + 0.19, y + 0.50, -0.285, -0.262, "e"); F.inside("main_panel", a, b, y + 0.19, y + 0.50, -0.285)          # seen from the court its slot and its lowest holes were a row of dots on the wall
                F.stop(a, b, y - 0.1, y + 1.15, -0.32, -0.10)
            if l == 3:
                gabled(F, a, b, d0=-0.32, d1=-0.10, spring=12.12, apex=12.62)
                for s, t in (((a, 12.12), (m, 12.62)), ((m, 12.62), (b, 12.12))): K.poly("main_ceiling", [F.p(*s, -0.32), F.p(*t, -0.32), F.p(t[0], top, -0.32), F.p(s[0], top, -0.32)], (-F.n[0], 0, -F.n[1]))
            if seed == 110 and l == 3: continue                                  # University Hall, see hall_front()
            rooms(F, p, q, y, top, -depth, i, l, rng, seed == 101, seed == 103)
            if l == 3 or (i + l) % 2 == 0:                                       # tubes lie across the corridor (fair_2.jpg, "Hallway 1"), on the top floor in every bay
                with fine(K):
                    F.box("main_white", m - 0.09, m + 0.09, top - 0.09, top, -depth / 2 - 0.62 - 0.17, -depth / 2 + 0.62 - 0.17, "Y")
                    for o in (-0.045, 0.045): F.box("main_tube", m + o - 0.016, m + o + 0.016, top - 0.125, top - 0.095, -depth / 2 - 0.77, -depth / 2 + 0.43, "Y")


def corridors(K):
    """Floors and ceilings of the galleries on all four storeys, the plain walls at their corners, and the passage through the cross block."""
    K.group = "main"; g, e = GAL, 0.32; zi, zw, ze = N_FRONT + g, N_WEST - g, N_EAST - g; a, b, c, d = -58.1, 58.6, C1_E + g, C2_W - g
    S = unary_union([rect(a, N_FRONT + e, -TO, zi), rect(a, zw, WEST_X - e, zi), rect(a, zw, HALL_W, N_WEST - e), rect(TO, N_FRONT + e, b, zi), rect(HALL_E, ze, c, N_EAST - e), rect(C1_E + e, ze, c, zi), rect(C1_E + e, N_FRONT, C2_W - e, zi), rect(d, ze, C2_W - e, zi), rect(d, ze, b, N_EAST - e), rect(C2_E + e, ze, b, zi), rect(BLOCK[0], N_FRONT, -TO, zi), rect(TO, N_FRONT, HALL_E, zi)])
    walls = [("z", zi, ((a, -54.27), (-14.53, 0.06 - TO), (TO - 0.06, HALL_E + 0.23), (C1_E - 0.23, C2_W + 0.23), (C2_E - 0.23, b))), ("X", a, ((-zi, -N_FRONT + 0.23), (-N_WEST - 0.23, -zw))), ("Z", zw, ((a, -54.27), (-9.83, HALL_W))), ("x", HALL_W, ((zw, N_WEST),)),
             ("x", c, ((ze, N_EAST + 0.23), (N_FRONT - 0.23, N_FRONT))), ("Z", ze, ((HALL_E, HALL_E + 0.23), (C1_E - 0.23, c), (d, C2_W + 0.23), (C2_E - 0.23, b))), ("X", HALL_E, ((-N_EAST, -ze),)), ("X", d, ((-N_FRONT, -N_FRONT + 0.23), (-N_EAST - 0.23, -ze))), ("x", b, ((ze, N_EAST + 0.23), (N_FRONT - 0.23, zi))), ("Z", N_FRONT, ((c, d), (TO, HALL_E))), ("X", -TO, ((-N_FRONT, 10.30),)), ("x", TO, ((-10.30, N_FRONT),)), ("x", -TO, ((-7.71, zi),)), ("X", TO, ((-zi, 7.71),))]          # the passage behind the lobby is narrower than the galleries, because of the stairs
    for y, t in zip(FL, TOPS):
        T = unary_union([q for l, q in PANELS if FL[l] == y] + [rect(x, N_FRONT + 0.45, x + 3.9, zi - 0.45) for x in (24.6, 29.0, 33.4, 37.8)]); K.flat("main_deck" if y == FL[1] else "main_terr", T, y); K.flat("main_green", S.difference(T), y); K.flat("main_ceiling", S, t, -1); deck(K, S.buffer(0.2, join_style=2), y)
        for f, at, L in walls:
            F = Wall(K, at, f)
            for p, q in L:
                if y == FL[0] and (f, at) in (("x", c), ("X", d), ("Z", N_FRONT)) and (p, q) not in ((N_FRONT - 0.23, N_FRONT), (-N_FRONT, -N_FRONT + 0.23), (TO, HALL_E)): continue          # open on the first floor, see middle()
                if y == FL[0] and (f, at, p, q) in (("X", -TO, -N_FRONT, 10.30), ("x", TO, -10.30, N_FRONT)): continue          # no step in the wall there, see cross_corridor()
                if y == FL[0] and (f, at) in (("X", a), ("x", b)): p, q = {(-zi, -N_FRONT + 0.23): (-N_FRONT, -N_FRONT + 0.23), (-N_WEST - 0.23, -zw): (-N_WEST - 0.23, -N_WEST), (ze, N_EAST + 0.23): (N_EAST, N_EAST + 0.23), (N_FRONT - 0.23, zi): (N_FRONT - 0.23, N_FRONT)}[p, q]          # goes on at both ends, see ends()
                if y == FL[0] and (f, at) == ("z", zi): p, q = (p, 0.05 - TO) if q == 0.06 - TO else (TO - 0.05, q) if p == TO - 0.06 else (p, q)          # a hair behind the wall of the stairs, not through it
                p, q = sorted((-p, -q)) if f == "z" else (p, q); F.quad("main_corr", p, q, y, t)
                with fine(K): F.bar("main_maroon", p, q, y, y + 0.14, 0.0, 0.02, "ey")
        with fine(K):
            for x in (28.4, 33.0, 37.6):
                if y > FL[0]: steel_door(Wall(K, N_FRONT, "Z"), x - 0.43, y, 0.0)
                K.box("main_tube", x - 0.95, x - 0.85, t - 0.06, t - 0.02, (N_FRONT + zi) / 2 - 0.6, (N_FRONT + zi) / 2 + 0.6, "Y")
    PANELS.clear()
    for x0, z0, x1, z1 in ((HALL_W, zw, HALL_W + 0.3, N_WEST), (HALL_E - 0.3, ze, HALL_E, N_EAST), (a - 0.3, N_WEST, a, N_FRONT), (b, N_EAST, b + 0.3, N_FRONT)): col(K, x0, x1, FOOT, 13.0, z0, z1)
    for x0, z0, x1, z1 in ((a - 0.3, zw, a, N_WEST), (a - 0.3, N_FRONT, a, zi), (b, ze, b + 0.3, N_EAST), (b, N_FRONT, b + 0.3, zi)): col(K, x0, x1, TOPS[0], 13.0, z0, z1)
    col(K, c, d, TOPS[0], 13.0, ze, N_FRONT); middle(K, ze, c, d); ends(K); first_floor(K)


# ------------------------------------------------------------------ roofs
def halfplane(a, b, c, S=5e4):
    """Region where a x + b z + c >= 0."""
    n = math.hypot(a, b); a, b, c = a / n, b / n, c / n; px, pz, tx, tz = -a * c, -b * c, -b, a
    return Polygon([(px - tx * S, pz - tz * S), (px + tx * S, pz + tz * S), (px + (tx + a) * S, pz + (tz + b) * S), (px + (a - tx) * S, pz + (b - tz) * S)])


def above(p, q): return halfplane(*np.subtract(p, q))


def sheet(K, mat, shape, plane):
    """Roof plane y = a x + b z + c over a shape, ribs running down the slope."""
    a, b, c = plane; t = K.tile[mat]; along = abs(a) > abs(b); k = math.hypot(1, a if along else b)
    for g in getattr(shape, "geoms", [shape]):
        if g.geom_type != "Polygon" or g.area < 0.02: continue
        rings = [list(g.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in g.interiors]; v = np.array([p[:2] for r in rings for p in r], np.float64); idx = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32))
        for i in range(0, len(idx), 3):
            P = [v[j] for j in idx[i:i + 3]]
            if abs((P[1][0] - P[0][0]) * (P[2][1] - P[0][1]) - (P[1][1] - P[0][1]) * (P[2][0] - P[0][0])) > 1e-5: K.poly(mat, [(p[0], a * p[0] + b * p[1] + c, p[1]) for p in P], (0, 1, 0), [((p[1] if along else p[0]) / t, (p[0] if along else p[1]) * k / t) for p in P])


def envelope(K, mat, region, inner, outer):
    """Roof over a region: the inner planes fall towards a court, the outer ones towards an outside eave. Ridges and hips get a folded cap."""
    P = []
    for i, p in enumerate(inner):
        s = region
        for q in inner[:i] + inner[i + 1:]: s = s.intersection(above(p, q))
        for q in outer: s = s.intersection(above(q, p))
        P.append((s, p))
    for i, p in enumerate(outer):
        s = region.intersection(unary_union([above(q, p) for q in inner]))
        for q in outer[:i] + outer[i + 1:]: s = s.intersection(above(q, p))
        P.append((s, p))
    for s, p in P: sheet(K, mat, s, p)
    h = lambda p, x, z: p[0] * x + p[1] * z + p[2]
    for i, (s, p) in enumerate(P):
        for t, q in P[i + 1:]:
            L = s.buffer(1e-4).intersection(t.boundary)
            for g in getattr(L, "geoms", [L]):
                if g.geom_type != "LineString" or g.length < 0.8: continue
                (xa, za), (xb, zb) = g.coords[0], g.coords[-1]; d = math.hypot(xb - xa, zb - za); nx, nz = -(zb - za) / d, (xb - xa) / d; k = 1 if h(p, xa + nx, za + nz) < h(q, xa + nx, za + nz) else -1
                if h(p, xa + nx * k, za + nz * k) < h(p, xa, za) and h(q, xa - nx * k, za - nz * k) < h(q, xa, za):
                    for r, e in ((p, k), (q, -k)): K.poly("main_cap", [(x + nx * e * o, h(r, x + nx * e * o, z + nz * e * o) + 0.035, z + nz * e * o) for x, z, o in ((xa, za, 0), (xb, zb, 0), (xb, zb, 0.2), (xa, za, 0.2))], (0, 1, 0))


def roofs(K):
    """White ribbed sheets over wings, hall and cross block, with soffits and weathered fascias."""
    K.group = "main"; e = FA1 - 0.05; kf, kh, kb, kc = 0.226, 0.213, 0.220, 0.19; zs = lambda z, k: (0.0, k, e - k * z); xs = lambda x, k: (k, 0.0, e - k * x)    # plane through an eave line, rising with z or x
    A, B, C = COURTS; f0 = OVER - 0.1; rw, re = B_WEST - 1.6, B_EAST - 1.6; front, m = zs(f0, -kf), "main_roof"; ridge = 32.95
    holes = unary_union([rect(*c).buffer(0.1, join_style=2) for c in COURTS])
    envelope(K, m, unary_union([rect(-63.6, -7.0, -TO, f0), rect(-58.1, -10.4, -TO, -6.9), rect(-58.1, rw, 0.25, -10.4), rect(-63.4, rw, -58.0, -36.2)]).difference(holes), [zs(A[3], kf), xs(A[0], -0.20), xs(A[2], kh), zs(A[1], -kb)], [front, zs(rw, kb)])
    envelope(K, m, rect(0.25, rw, 6.4, -10.4).difference(holes), [xs(B[0], -kh), zs(B[1], -kb)], [zs(rw, kb)])
    envelope(K, m, unary_union([rect(6.4, re, ridge, -10.1), rect(TO, -10.2, ridge, f0)]).difference(holes), [zs(B[3], kf), xs(B[0], -kh), xs(B[2], kc), zs(B[1], -kb)], [front, zs(re, kb)])
    envelope(K, m, unary_union([rect(ridge, re, 58.6, -10.1), rect(ridge, -10.2, 58.6, f0), rect(58.5, -7.2, 64.1, f0), rect(58.5, re, 64.7, -32.8)]).difference(holes), [zs(C[3], kf), xs(C[0], -kc), xs(C[2], 0.20), zs(C[1], -kb)], [front, zs(re, kb)])
    for i, (x0, z0, x1, z1) in enumerate(COURTS):
        S = rect(x0 - 1.72, z0 - 1.72, x1 + 1.72, z1 + 1.72).difference(rect(x0 - 0.1, z0 - 0.1, x1 + 0.1, z1 + 0.1)); K.flat("main_soffit", S.difference(rect(*BLOCK[:4])), SOF, -1)
        for F, a, b in (*(((Wall(K, z1, "z"), -BLOCK[0], -x0), (Wall(K, z1, "z"), -x1, -BLOCK[2])) if i == 0 else ((Wall(K, z1, "z"), -x1, -x0),)), (Wall(K, z0, "Z"), x0, x1), (Wall(K, x0, "X"), -z1, -z0), (Wall(K, x1, "x"), z0, z1)): F.bar("main_fascia", a, b, FA0, FA1, -0.10, 0.0); algae(F, a, b, FA0, FA1, 0.0, random.Random(int(a * 7))); F.quad("main_fascia", a, b, SOF, FA0, -0.10)
    F = Wall(K, 0, "Z"); eave(F, -63.10, -10.46); eave(F, 10.46, 63.55); eave(Wall(K, B_WEST, "z"), -6.4, 63.4, 1.70); eave(Wall(K, B_EAST, "z"), -64.5, -10.8, 1.70)
    r = e + kh * (0.25 - A[2])                                                  # gable of the hall over the entrance terrace
    for x0, y0, x1, y1 in ((A[2], e, 0.25, r), (0.25, r, B[0], e)): K.poly("main_wall", [(x0, 13.1, -10.38), (x1, 13.1, -10.38), (x1, y1, -10.38), (x0, y0, -10.38)], (0, 0, 1))


# ------------------------------------------------------------------ long facades
AC_FRONT = {(-1, 0, 3): (0.52, 11.06), (-1, 0, 2): (0.50, 7.78), (-1, 0, 1): (0.52, 4.18), (-1, 1, 3): (0.44, 11.11), (-1, 1, 2): (0.44, 7.77), (-1, 1, 1): (0.45, 4.27), (1, 0, 3): (0.46, 10.98), (1, 0, 2): (0.05, 7.32), (1, 1, 3): (0.48, 10.94), (1, 1, 2): (0.73, 7.42), (1, 1, 1): (0.09, 3.54), (1, 2, 3): (0.42, 10.92), (1, 2, 1): (0.44, 4.19), (1, 3, 1): (0.42, 3.52)}   # (side, bay, row) -> place across the bay and height, from entrance.jpg
LOOK_FRONT = {-1: ("pale sky grey sky", "frost pale sky sky", "sky sky pale grey", "grey grey sky sky"), 1: ("tan tan tan tan", "tan frost frost sky", "frost frost frost pale", "frost frost frost frost")}     # glazing of the first four bays, rows from below


def front(K):
    K.group = "main"; F = Wall(K, 0, "Z")
    for s, B in ((-1, BAY_W), (1, BAY_E)):
        rng = random.Random(7 + s); us = [s * (X0 + B * k) for k in range(13)]
        for k in range(12):
            a, b = sorted((us[k], us[k + 1])); acs = {r: AC_FRONT[s, k, r] for r in range(4) if (s, k, r) in AC_FRONT}
            if k > 1:
                for r in range(4):
                    if rng.random() < (0.45, 0.75, 0.85, 0.85)[r]: acs.setdefault(r, rng.choice((0.18, 0.3, 0.42, 0.5, 0.58, 0.72, 0.85)) + rng.uniform(-0.05, 0.05))
            looks = {r: LOOK_FRONT[s][r].split()[k] for r in range(4)} if k < 4 else {r: "mint" for r in (1, 2) if rng.random() < 0.08}
            bay(F, a + PIL_W / 2, b - PIL_W / 2, rng, rng.choices(("open", "grey", "pale"), (6, 4, 2) if s < 0 else (1, 2, 7))[0], acs, looks)
        for u in us[:-1]: pilaster(F, u)
        F.bar("main_pil", us[-1] - PIL_W / 2, us[-1] + PIL_W / 2, -0.98, SOF, -0.12, PIL_D, "yY"); F.bar("main_plinth", us[-1] - PIL_W / 2, us[-1] + PIL_W / 2, FOOT, -0.98, -0.12, PIL_D + 0.015, "y")
        with fine(K):
            for z, r in ((1.0, 0.045), (1.25, 0.022)): K.tube("main_pvc", (s * (TO + 0.10), FOOT, z), (s * (TO + 0.10), FA0, z), r, 7)
        col(K, s * TO, us[-1], FOOT, 13.0, N_FRONT + GAL + 0.02, 0.42); col(K, s * 58.6, us[-1], FOOT, 13.0, N_FRONT + GAL + 0.02, 0.42)


def balcony(F, a, b, r, low, rng):
    """Rear bay with a narrow window and a recessed balcony, as in preschool_playground.jpg."""
    K = F.k; s, h = ROWS[r]; y = FL[r]; c = a + (b - a) * 0.50; p, q = c + 0.26, b - 0.12
    F.quad("main_wall", a, c, low, s); F.quad("main_wall", c, b, low, y + 0.9); glazing(F, a, c, s, h, rng, "rear"); F.lay("main_trim", a, c, -0.12, 0, s); F.lay("main_wall", a, c, -0.12, 0, h, -1); F.quad("main_wall", c, p, y + 0.9, h); F.quad("main_wall", q, b, y + 0.9, h); F.side("main_wall", c, s, h, -0.12, 0, -1)
    F.quad("main_inner", p, q, y, h, -1.15); F.side("main_inner", p, y, h, -1.15, 0, 1); F.side("main_inner", q, y, h, -1.15, 0, -1); F.lay("main_ceiling", p, q, -1.15, 0, h, -1); F.lay("main_slab", p, q, -1.15, 0.0, y); F.inside("main_wall", p, q, y, y + 0.9, -0.10); F.lay("main_trim", p, q, -0.10, 0.0, y + 0.9)
    with fine(K): F.quad("main_door", p + 0.12, p + 0.92, y, y + 2.05, -1.14); F.bar("main_ledge", a, b, h, h + 0.05, 0.0, 0.13, "e"); F.bar("main_trim", a, c, s - 0.045, s, 0.0, 0.035, "e")


def rear(K):
    """North side: the same bays, fewer air conditioners, balconies here and there."""
    K.group = "main"
    for z, depth, us, bal in ((B_WEST, 10.1, [-6.16] + [X0 + BAY_W * k for k in range(-3, 12)] + [63.2], (5, 13)), (B_EAST, 9.7, [-64.3] + [-(14.5 + BAY_E * k) for k in range(10, -1, -1)] + [-11.0], ())):
        F = Wall(K, z, "z"); rng = random.Random(int(-z))
        for i, (p, q) in enumerate(zip(us, us[1:])):
            a, b = p + PIL_W / 2, q - PIL_W / 2; acs = {r: rng.uniform(0.12, 0.88) for r in range(4) if rng.random() < (0.3, 0.5, 0.55, 0.6)[r]}; style = rng.choices(("rear", "grey", "open", "pale"), (6, 2, 2, 1))[0]
            if i in bal:
                F.quad("main_plinth", a, b, FOOT, -0.98); window_row(F, a, b, 0, -0.98, rng, style); [balcony(F, a, b, r, ROWS[r - 1][1], rng) for r in (1, 2)]; window_row(F, a, b, 3, ROWS[2][1], rng, style, 0.4); aircon(F, a + 0.5, 4.42, rng); drip(F, a + 0.5, 2.2, 3.42, rng)
            else: bay(F, a, b, rng, style, acs)
        for u in us: pilaster(F, u, end=1.58)
        with fine(K):
            for u in us[2::4]: K.tube("main_pvc", F.p(u + 0.32, FOOT, 0.07), F.p(u + 0.32, SOF, 0.07), 0.05, 7)
        F.stop(us[0], us[-1], FOOT, 13.0, GAL + 0.02 - depth, 0.42)


def courts(K):
    """Galleries, hall walls, the corner block and what stands in the courts."""
    K.group = "main"; n, w, e = N_FRONT, N_WEST, N_EAST
    gallery(Wall(K, n, "z"), [14.53] + [18.96 + 4.47 * k for k in range(8)] + [54.27], 101, low=(3,)); gallery(Wall(K, w, "Z"), [-54.27] + [-50.02 + 4.47 * k for k in range(9)] + [-9.83], 102, low=(5,)); gallery(Wall(K, WEST_X, "X"), even(-n + 0.23, -w - 0.23, 5), 103, 58.1 + WEST_X, low=(2,))
    gallery(Wall(K, n, "z"), even(-C1_E + 0.23, -HALL_E - 0.23, 3), 104, low=(1,)); gallery(Wall(K, e, "Z"), even(HALL_E + 0.23, C1_E - 0.23, 3), 105, low=(1,), solid=False); gallery(Wall(K, C1_E, "x"), even(e + 0.23, n - 0.23, 5), 106, solid=False)
    gallery(Wall(K, n, "z"), even(-C2_E + 0.23, -C2_W - 0.23, 3), 107, solid=False); gallery(Wall(K, e, "Z"), even(C2_W + 0.23, C2_E - 0.23, 3), 108, solid=False); gallery(Wall(K, C2_W, "X"), even(-n + 0.23, -e - 0.23, 5), 109, solid=False); gallery(Wall(K, C2_E, "x"), even(e + 0.23, n - 0.23, 5), 110, 58.6 - C2_E, solid=False)
    # the hall between the courts has windows and pilasters like the wings
    for x, f, us in ((HALL_W, "x", [w + 0.1, -28.65, -24.2, -19.75, -15.3]), (HALL_E, "X", [10.36, 14.75, 19.2, 23.65, 28.1, 30.2])):
        F = Wall(K, x, f); rng = random.Random(41 + len(us)); u1 = n - 0.20 if f == "x" else -e
        for p, q in zip(us, us[1:] + [u1 + PIL_W / 2]):
            a, b = p + PIL_W / 2, q - PIL_W / 2
            if b - a > 1.7: bay(F, a, b, rng, rng.choice(("grey", "open", "rear")), {r: rng.uniform(0.15, 0.85) for r in (1, 2, 3) if rng.random() < 0.7})
            elif b > a: F.quad("main_wall", a, b, -0.98, SOF); F.quad("main_plinth", a, b, FOOT, -0.98)
        for u in us: pilaster(F, u, end=1.42)
        F.stop(us[0], u1, FOOT, 13.0, -0.6, 0.3)
    # block with the lift (left edge of fair_2.jpg): small barred windows, storey joints
    x0, z0, x1, z1, t = BLOCK; zr = COURTS[0][3]; za, zb, sill, head = LIGHT; zo = z1 - 0.15                        # only the part inside the roof opening rises above the eave
    Gz, Wx, Ex = Wall(K, z0, "z"), Wall(K, x0, "x"), Wall(K, x1, "X"); Gz.quad("main_wall", -x1, -x0, FOOT, t)
    for F, lo, hi, a, b in ((Wx, z0, z1, za, zb), (Ex, -zo, -z0, -zb, -za)):          # both sides, with one window on every floor
        F.quad("main_wall", lo, a, FOOT, SOF); F.quad("main_wall", b, hi, FOOT, SOF); ys = [FOOT] + [v for y in FL for v in (y + sill, y + head)] + [SOF]
        for p, q in zip(ys[::2], ys[1::2]): F.quad("main_wall", a, b, p, q)
        F.quad("main_wall", *((z0, zr) if F is Wx else (-zr, -z0)), SOF, t)
    K.box("main_wall", x0, x1, SOF, t, z0, zr, "yYxXz"); K.box("main_slab", x0 - 0.05, x1 + 0.05, t, t + 0.12, z0 - 0.05, zr + 0.05, "y"); col(K, x0, RECESS[0], FOOT, t, z0, z1); col(K, RECESS[1], x1, FOOT, t, z0, z1); col(K, x0, x1, FOOT, t, z0, RECESS[2])
    B = Wall(K, zo, "z"); B.quad("main_wall", -HALL_W, -x1, -0.98, SOF); B.quad("main_plinth", -HALL_W, -x1, FOOT, -0.98); col(K, x1, HALL_W, FOOT, 13.0, zo, z1)          # wall of the corridor between the shaft and the canteen
    lift(K)
    with fine(K):
        for y in FL:
            for v in (y - 0.60, y + 0.12): Wx.quad("main_pipe", z0, z1, v, v + 0.025, 0.003); Ex.quad("main_pipe", -zo, -z0, v, v + 0.025, 0.003); Gz.quad("main_pipe", -x1, -x0, v, v + 0.025, 0.003)
            R.random()
    for i, (x0, x1, z0, z1) in enumerate(((WEST_X, HALL_W, w, n), (HALL_E, C1_E, e, n), (C2_W, C2_E, e, n))):
        S = rect(x0, z0, x1, z1).buffer(0.12, join_style=2)
        if i == 0:          # lawn: the client says real grass (December 2026)
            corner = rect(BLOCK[0], BLOCK[1], HALL_W, N_FRONT); S = S.difference(unary_union([stage_plan()[2], corner] + [rect(a, z - (0.42 if z < -20 else 0.80), b, z + (0.80 if z < -20 else 0.42)) for a, b, z in COURT_BEDS])); K.flat("grass", rect(BLOCK[2] - 0.02, BLOCK[1] - 0.02, HALL_W + 0.1, N_FRONT - 0.1), -1.25)          # and beside the shaft
        K.flat("main_slab" if i else "grass", S, -1.25); deck(K, rect(x0, z0, x1, z1), -1.25)
    court_things(K)


def post(K, x, z, y0, y1, r=0.05, seg=8): K.cyl("main_white", (x, z), r, y0, y1, seg, caps=False); col(K, x - r, x + r, y0, y1, z - r, z + r)


def canopy(K, x0, x1, z0, z1, y=0.86, rise=0.62):
    """White event tent on four thin legs."""
    hip(K, "tent", x0, x1, z0, z1, y, rise, "tent", 0.22); [post(K, x, z, -1.25, y - 0.2, 0.025, 6) for x in (x0 + 0.08, x1 - 0.08) for z in (z0 + 0.08, z1 - 0.08)]
    with fine(K): [K.tube("main_white", p, q, 0.018, 4) for p, q in (((x0 + 0.08, y - 0.24, z0 + 0.08), (x1 - 0.08, y - 0.24, z0 + 0.08)), ((x0 + 0.08, y - 0.24, z1 - 0.08), (x1 - 0.08, y - 0.24, z1 - 0.08)))]


def stage_plan():
    """Roof, platform, and the hole in the court floor for platform and lower stairs: a shallow arc of 10.6 m radius with straight shoulders (satellite view, d79Td4TBNj0)."""
    c = STAGE_C; R0 = 10.6; arc = lambda x, h: [(x - R0 + math.sqrt(R0 * R0 - t * t), c + t) for t in even(-h, h, 20)]
    roof = Polygon([(-50.5, c - 9.05), (-46.6, c - 9.05), (-46.6, c - 6.05)] + arc(-44.7, 6.05) + [(-46.6, c + 6.05), (-46.6, c + 9.05), (-50.5, c + 9.05)]).union(rect(-53.0, c - 6.2, -50.4, c + 6.2))
    plat = Polygon([(-52.4, c - 8.2), (-46.95, c - 8.2), (-46.95, c - 6.8), (-46.3, c - 6.8), (-46.3, c - 5.3)] + arc(-44.95, 5.3) + [(-46.3, c + 5.3), (-46.3, c + 6.8), (-46.95, c + 6.8), (-46.95, c + 8.2), (-52.4, c + 8.2)])
    return roof, plat, unary_union([plat, rect(-46.95, c - 8.05, -44.7, c - 6.9), rect(-46.95, c + 6.9, -44.7, c + 8.05)])


def stage(K):
    """Concrete stage: green ribbed roof slab, curved platform, at both ends a stair with yellow edges and beside it a stair down. Heights and the closed back are estimates."""
    c, Y, y = STAGE_C, STAGE_Y, -1.25; roof, plat, foot = stage_plan(); x = -46.3; n = 6; r = (Y - y) / n
    K.prism("main_navy", plat, y, Y - 0.24, topmat="main_navy"); K.prism("main_cement", plat, Y - 0.24, Y, topmat="main_stagefloor"); deck(K, plat, Y); K.prism("main_cement", plat.intersection(rect(-46.3, c - 5.3, -44, c + 5.3)).difference(plat.buffer(-0.30)), Y, Y + 0.05)
    K.prism("main_cement", roof, 2.88, 3.16, topmat="main_greenroof"); K.flat("main_ceiling", roof, 2.88, -1); K.prism("main_cement", roof.difference(roof.buffer(-0.13, join_style=2)), 3.16, 3.21)
    ribs = [rect(-54, c + s * t - w, -44, c + s * t + w) for s in (-1, 1) for t, w in ((8.55, 0.13), (5.15, 0.27), (2.35, 0.22))] + [rect(-50.65, c - 8.6, -50.3, c + 8.6), rect(-48.8, c - 8.6, -48.4, c - 2.3), rect(-48.8, c + 2.3, -48.4, c + 8.6), rect(-46.3, c - 2.3, -46.0, c + 2.3)]
    K.prism("main_greenroof", unary_union(ribs).intersection(roof.buffer(-0.13, join_style=2)), 3.16, 3.40)
    K.box("main_navy", -52.4, -52.25, Y, 2.88, c - 8.2, c + 8.2, "yY"); col(K, -52.5, -52.25, y, 2.9, c - 8.2, c + 8.2)
    pts = list(plat.exterior.coords)
    for (a, b), (e, f) in zip(pts, pts[1:]):                                     # edge of the platform for whoever stands in the court
        if min(a, e) > -47: K_ = K.group; K.group = "COL"; q = [(a, y, b), (e, y, f), (e, Y - 0.02, f), (a, Y - 0.02, b)]; m = (f - b, 0, a - e); K.poly("none", q, m); K.poly("none", q, tuple(-v for v in m)); K.group = K_
    for s in (-1, 1):
        Z = lambda u, v: sorted((c + s * u, c + s * v)); wall = lambda x0, x1, u, v, y0, y1, k="y": (K.box("main_navy", x0, x1, y0, y1, *Z(u, v), k), col(K, x0, x1, y0, y1, *Z(u, v)))
        wall(-50.5, -46.95, 8.03, 8.2, Y, 2.88, "yY"); wall(-47.15, -46.95, 6.95, 8.03, Y, 2.88, "yY"); wall(x, -44.7, 5.30, 5.45, y, Y + 0.10); wall(-46.95, -44.7, 6.75, 6.90, y, Y + 0.10); wall(-46.95, -44.7, 8.05, 8.2, y, Y + 0.10)
        a, b = Z(5.45, 6.75)
        for i in range(1, n):
            K.box("main_stagefloor", x + (i - 1) * 0.28, x + i * 0.28, y, Y - i * r, a, b, "yxzZ")
        with fine(K): [K.box("main_yellow", x + i * 0.28 - 0.07, x + i * 0.28 + 0.006, Y - i * r - 0.05, Y - i * r + 0.005, a, b, "xyzZ") for i in range(n)]
        ramp(K, (x - 0.02, Y, a), (x - 0.02, Y, b), (x + 0.28 * n, y, b), (x + 0.28 * n, y, a))
        a, b = Z(6.90, 8.05); K.box("main_void", -46.95, -46.94, y - 0.9, Y - 0.24, a, b, "xyYzZ"); col(K, -46.95, -44.7, y - 0.1, Y + 0.10, a, b)      # stair down, closed for visitors
        for i in range(5): K.box("main_stagefloor", -44.7 - (i + 1) * 0.42, -44.7 - i * 0.42, y - 0.2 * (i + 1) - 0.2, y - 0.2 * (i + 1), a, b, "yXzZ")
        K.poly("main_cement", [(-44.7, y - 0.2, a), (-44.7, y - 0.2, b), (-44.7, y, b), (-44.7, y, a)], (-1, 0, 0))
        for t, k in ((a, 1), (b, -1)): K.poly("main_navy", [(-46.95, y - 1.1, t), (-44.7, y - 1.1, t), (-44.7, y, t), (-46.95, y, t)], (0, 0, k))
        if s > 0:                                                                # board beside the south stair, its wording readable in the photo
            with fine(K):
                F = Wall(K, -46.95, "X"); F.bar("main_black", -(c + 7.95), -(c + 7.05), Y + 0.55, Y + 2.35, 0.0, 0.05); words_x = [(0, 0), (1, 0), (1, 1), (0, 1)]; F.quad("main_commandant", -(c + 7.92), -(c + 7.08), Y + 0.58, Y + 2.32, 0.056, words_x)


def court_things(K):
    """Stage and white canopies of the large court, shed and tent in the small ones. Outlines come from the satellite view, the canopies' height from fair_2.jpg."""
    K.group = "main"; y = -1.25
    stage(K)
    for q in ((-31.1, -27.8, -30.0, -25.3), (-31.1, -27.8, -25.2, -20.9), (-31.0, -23.4, -20.8, -14.3), (-23.3, -15.7, -20.8, -14.3)): canopy(K, *q)
    gable(K, "main_roof_grey", 13.6, 18.1, -28.2, -18.7, 1.35, 0.55, "z", "main_undershed", 0.05); [post(K, x, z, y, 1.33) for x in (13.8, 17.9) for z in (-28.0, -25.0, -21.9, -18.9)]
    canopy(K, 44.9, 49.0, -23.9, -19.1, 1.0, 1.2); K.box("main_deck", 44.9, 47.2, y, 0.95, -28.6, -25.2, "y"); col(K, 44.9, 47.2, y, 0.95, -28.6, -25.2)


# ------------------------------------------------------------------ end pavilions
def louvres(F, u0, u1, s, h, rows, rng, d=-0.10):
    """Five tall frames of glass louvres."""
    n = 5; w = (u1 - u0) / n; i = 0
    while i < n: j = min(n, i + rng.choice((1, 2, 2, 5))); F.quad(rng.choice(("main_glass", "main_glass", "main_glass", "main_pane_c", "main_pane_c", "main_pane_b")), u0 + i * w, u0 + j * w, s, h, d); i = j
    with fine(F.k):
        for i in range(n + 1): u = u0 + i * w; F.bar("main_frame", max(u0, u - 0.045), min(u1, u + 0.045), s, h, d, d + 0.07, "yY")
        for k in range(rows + 1): v = s + (h - s) * k / rows; F.bar("main_frame", u0, u1, max(s, v - 0.02), min(h, v + 0.02), d, d + 0.045, "e")
        F.bar("main_trim", u0 - 0.06, u1 + 0.06, s - 0.05, s, 0.0, 0.05)


BEAM, BAND_LO, BAND_HI = 5.25, 1.95, 2.66          # underside of the closed storeys; the solid band below the balustrade of the open one


def loggia(K, F, piers, a, b, inn, rng, gaps=()):
    """Open storey of a pavilion between its piers: band, pierced balustrade, rooms behind it, joists under the ceiling, the red conduit. Read off the volleyball picture and the one from the lane."""
    y = FL[1]
    for p, q in zip(piers, piers[1:]):
        p0, q0 = p + 0.25, q - 0.25; w = q0 - p0; e = [p0] + [v for g in gaps if p0 < g[0] < q0 for v in g] + [q0]
        for u0, u1 in zip(e[1::2], e[2::2]): F.bar("main_wall", u0, u1, BAND_LO, y, 0.0, 0.16, "e", top="main_slab")                 # doorway of the outside stair
        for u0, u1 in zip(e[::2], e[1::2]):
            F.bar("main_wall", u0, u1, BAND_LO, BAND_HI, 0.0, 0.16, "e" if len(e) == 2 else "", top="main_trim"); F.inside("main_wall", u0, u1, y, BAND_HI, 0.0); F.stop(u0, u1, BAND_LO, y + 1.16, 0.0, 0.16)
            if u1 - u0 > 0.3: pierced(F, u0, u1, y, 0.06, step=0.46)
        if w < 2.8: continue
        d = -inn + 0.012; door = rng.random() < 0.35; u0, u1 = p0 + 0.35, q0 - 0.35                                                    # a row of casements with fixed lights above, or a door beside a shorter row
        with fine(K):
            if door: F.quad("main_mauve", u0, u0 + 1.5, y, y + 2.1, d); [F.bar("main_woodframe", u - 0.03, u + 0.03, y, y + 2.1, d, d + 0.04, "yY") for u in (u0, u0 + 0.75, u0 + 1.5)]; F.bar("main_woodframe", u0, u0 + 1.5, y + 2.1, y + 2.16, d, d + 0.04, "e"); u0 += 1.9
            n = 2 * max(1, round((u1 - u0) / 0.95)); t = (u1 - u0) / n; v0, v1, v2 = y + 0.95, y + 2.10, y + 2.48
            for i in range(n): F.quad(rng.choice(("main_milk", "main_pane", "main_pane_b", "main_glass")), u0 + i * t, u0 + (i + 1) * t, v0, v1, d)
            for i in range(n // 2): F.quad(rng.choice(("main_pane_b", "main_pane_tan", "main_glass")), u0 + 2 * i * t, u0 + 2 * (i + 1) * t, v1, v2, d)
            for i in range(n + 1): u = u0 + i * t; F.bar("main_woodframe", u - 0.03, u + 0.03, v0, v2 if i % 2 == 0 else v1, d, d + 0.05, "yY")
            for v in (v0, (v0 + v1) / 2, v1, v2): F.bar("main_woodframe", u0, u1, v - 0.025, v + 0.025, d, d + 0.045, "e")
    with fine(K):
        a0, b0 = (a, b) if F.f in "zZ" else (a + inn, b - inn); n = int((b0 - a0 - 0.5) / 0.55)
        for i in range(n + 1): u = a0 + 0.3 + 0.55 * i; F.box("main_ceiling", u - 0.055, u + 0.055, BEAM + 0.04, BEAM + 0.30, -inn, 0.0, F.back + F.f + "Y")
        K.tube("main_conduit", F.p(a + 0.1, BEAM - 0.12, -inn + 0.10), F.p(b - 0.1, BEAM - 0.12, -inn + 0.10), 0.032, 6)


def ground_rooms(K, F, piers, rng, door=None):
    """Closed ground storey of the west pavilion: strip windows under the band, a stained concrete ledge, wood-framed openings set back below it, a dark plinth."""
    for i, (p, q) in enumerate(zip(piers, piers[1:])):
        a, b = p + 0.25, q - 0.25; n = 3; w = (b - a - 0.16) / n; s0, s1, l0, y0 = 1.13, BAND_LO, 0.72, -0.98; d = -0.10
        F.quad("main_wall", a, a + 0.08, s0, s1); F.quad("main_wall", b - 0.08, b, s0, s1); F.side("main_wall", a + 0.08, s0, s1, d, 0.0, 1); F.side("main_wall", b - 0.08, s0, s1, d, 0.0, -1); F.lay("main_trim", a + 0.08, b - 0.08, d, 0.0, s0)
        for k in range(n):
            for v0, v1 in ((s0, 1.53), (1.53, s1)): F.quad(rng.choice(("main_milk", "main_milk", "main_pane_c", "main_glass")), a + 0.08 + k * w, a + 0.08 + (k + 1) * w, v0, v1, d)
        F.bar("main_awning", a, b, l0, s0 - 0.03, -0.45, 0.32, "e"); F.lay("main_plinth", a, b, -0.45, 0.02, y0); F.bar("main_awning", a, b, FOOT, y0, -0.02, 0.02, "eyY")
        for u, sg in ((a, 1), (b, -1)): F.side("main_wall", u, y0, l0, -0.45, -0.25, sg); F.side("main_awning", u, l0, s0 - 0.03, 0.0, 0.32, -sg)
        m = max(3, round((b - a) / 0.62)); t = (b - a) / m; dr = door == i
        for k in range(m):
            if dr and k in (1, 2): continue
            F.quad(rng.choice(("main_glass", "main_glass", "main_milk", "main_void")), a + k * t, a + (k + 1) * t, y0, l0, -0.44)
        with fine(K):
            for k in range(n + 1): u = a + 0.08 + k * w; F.bar("main_woodframe", u - 0.03, u + 0.03, s0, s1, d, d + 0.05, "yY")
            for v in (s0 + 0.02, 1.53, s1 - 0.02): F.bar("main_woodframe", a + 0.08, b - 0.08, v - 0.025, v + 0.025, d, d + 0.045, "e")
            for k in range(m + 1): u = min(max(a + k * t, a + 0.045), b - 0.045); F.bar("main_woodframe", u - 0.045, u + 0.045, y0, l0, -0.44, -0.36, "yY")
            F.bar("main_woodframe", a, b, 0.10, 0.16, -0.44, -0.38, "e")
        if dr: F.quad("main_mauve", a + t, a + 3 * t, y0, l0, -0.43)


def pavilion(K, P, sides, top, seed, roof, closed=False, gaps={}):
    """Three closed storeys over an open one and the ground storey, under a wide hip roof. sides: facing -> (window groups, rows, part of the wall that stands free, free corners)."""
    x0, z0, x1, z1 = P; K.group = "main"; rng = random.Random(seed); B, HI, soffit, c, out, inn = BEAM, 12.90, PAV_W_SOFFIT, 3.0, 0.45, 3.4; ring = rect(x0, z0, x1, z1)
    for f, at, a, b in (("Z", z1, x0, x1), ("z", z0, -x1, -x0), ("x", x0, z0, z1), ("X", x1, -z1, -z0)):
        F = Wall(K, at, f)
        if f not in sides: 
            p, q = (-N_FRONT, -N_WEST) if f == "X" else (N_EAST, N_FRONT); F.quad("main_wall", a, b, HI + 0.02, soffit); F.inside("main_inner", a, b, TOPS[0], B, -0.04); F.inside("main_inner", p, q, FOOT, TOPS[0], -0.04); continue          # the corridors of the first floor go through on both sides
        G, rows, (lo, hi), free = sides[f]; lo, hi = max(a, lo), min(b, hi); u0, u1 = a + c if free[0] else a, b - c if free[1] else b
        q0, q1 = max(u0, lo), min(u1, hi)                                        # window field: plain where nothing is open, windows between
        for p, q in ((u0, q0), (q1, u1)):
            if q - p > 0.01: F.quad("main_wall", p, q, HI, 15.35)
        ys = [B] + [v for r in rows for v in r[:2]] + [15.35]
        for p, q in zip(ys[::2], ys[1::2]): F.quad("main_wall", q0, q1, p, q)
        for s, h, k in rows:
            L = [g for g in G if g[0] > q0 - 0.01 and g[1] < q1 + 0.01]; e = [q0] + [v for g in L for v in g] + [q1]
            for p, q in zip(e[::2], e[1::2]): F.quad("main_wall", p, q, s, h)
            for p, q in L: louvres(F, p, q, s, h, k, rng); F.lay("main_trim", p, q, -0.10, 0.0, s); F.lay("main_wall", p, q, -0.10, 0.0, h, -1); F.side("main_wall", p, s, h, -0.10, 0.0, 1); F.side("main_wall", q, s, h, -0.10, 0.0, -1)
        F.bar("main_corner", u0, u1, 15.35, soffit, 0.0, out, "eY"); ends = []
        for ok, p, q, s in ((free[0], a - out, u0, 1), (free[1], u1, b + out, -1)):
            if ok: F.quad("main_corner", p, q, B, soffit, out); F.side("main_corner", u0 if s > 0 else u1, B, 15.35, 0.0, out, s); w = sorted((F.p(p, 0, 0), F.p(q, 0, out))); ring = ring.union(rect(min(w[0][0], w[1][0]), min(w[0][2], w[1][2]), max(w[0][0], w[1][0]), max(w[0][2], w[1][2]))); ends.append(p + 0.25 if s > 0 else q - 0.25)
        for ok, p, q in ((free[0], u0, u0 + 0.28), (free[1], u1 - 0.28, u1)):
            if ok: F.bar("main_pil", p, q, B, 15.35, 0.0, 0.22, "Y")
        F.bar("main_pil", q0 + (0.28 if free[0] else 0), q1 - (0.28 if free[1] else 0), 15.17, 15.35, 0.0, 0.22, "eY"); F.bar("main_wall", q0 + (0.28 if free[0] else 0), q1 - (0.28 if free[1] else 0), B, B + 0.64, 0.0, 0.20, "e", top="main_ledge")       # beam over the open storey
        with fine(K): F.quad("main_ledge", q0, q1, PAV_W_FLOOR, PAV_W_FLOOR + 0.03, 0.004)
        # open storey: columns between the window groups
        last = [u0 + 0.25 if free[0] else lo + 0.25, u1 - 0.25 if free[1] else hi - 0.25]; mid = [v for v in ((q + p) / 2 for (_, q), (p, _) in zip(G, G[1:])) if min(abs(v - e) for e in last) > 1.5]; piers = sorted(set([round(v, 2) for v in ends + mid + [u0 if free[0] else lo + 0.25, u1 if free[1] else hi - 0.25] if lo - out <= v <= hi + out]))
        for u in piers: F.box("main_pil", u - 0.25, u + 0.25, FOOT, B, -0.25, 0.25 if u in (piers[0], piers[-1]) else 0.20, "yY"); F.stop(u - 0.25, u + 0.25, FOOT, B, -0.25, 0.25)
        F.inside("main_wall", a, b, B, B + 0.30, 0.0); loggia(K, F, piers, a, b, inn, rng, gaps.get(f, ())); F.quad("main_inner", a + inn, b - inn, FL[1], B + 0.30, -inn); F.stop(a + inn, b - inn, FL[1] - 0.1, B, -inn - 0.2, -inn)
        if closed: ground_rooms(K, F, piers, rng, 2 if f == "z" else None); F.stop(lo, hi, FOOT, 1.9, -0.5, 0.33); continue
        F.quad("main_inner", a + inn, b - inn, FOOT, BAND_LO, -inn); F.stop(a + inn, b - inn, FOOT, BAND_LO, -inn - 0.2, -inn)
        for p, q in zip(piers, piers[1:]):
            m, d = (p + q) / 2, rng.random() < 0.4
            if q - p > 2.5: F.quad("main_door" if d else "main_glass", m - (0.5 if d else 1.1), m + (0.5 if d else 1.1), -1.35 + (0 if d else 0.95), 0.75, -inn + 0.02)
    core = rect(x0 + inn, z0 + inn, x1 - inn, z1 - inn); whole = rect(x0, z0, x1, z1); K.flat("main_ceiling", whole.difference(core), B + 0.30, -1); K.flat("main_wall", ring.difference(whole), B, -1); K.flat("main_deck", rect(x0, z0, x1, z1).difference(core), FL[1]); deck(K, rect(x0 - 0.5, z0 - 0.5, x1 + 0.5, z1 + 0.5), FL[1])
    if not closed:
        K.flat("main_ceiling", whole.difference(core), BAND_LO, -1); K.flat("main_slab", rect(x0 - 0.45, z0 - 0.45, x1 + 0.45, z1 + 0.45).difference(core), -1.35); deck(K, rect(x0 - 0.5, z0 - 0.5, x1 + 0.5, z1 + 0.5), -1.35)
        for f, at, a, b in (("Z", z1 + 0.45, x0 - 0.45, x1 + 0.45), ("z", z0 - 0.45, -x1 - 0.45, -x0 + 0.45), ("x", x0 - 0.45, z0 - 0.45, z1 + 0.45), ("X", x1 + 0.45, -z1 - 0.45, -z0 + 0.45)): Wall(K, at, f).quad("main_slab", a, b, FOOT, -1.35)
    e0, f0, e1, f1 = x0 - 2, z0 - 2, x1 + 2, z1 + 2; K.flat("main_soffit", rect(e0 + 0.1, f0 + 0.1, e1 - 0.1, f1 - 0.1).difference(rect(x0, z0, x1, z1)), soffit, -1)
    for F, a, b in ((Wall(K, f1, "Z"), e0, e1), (Wall(K, f0, "z"), -e1, -e0), (Wall(K, e0, "x"), f0 + 0.12, f1 - 0.12), (Wall(K, e1, "X"), 0.12 - f1, -0.12 - f0)): F.bar("main_fascia", a, b, soffit + 0.02, top, -0.12, 0.0, "e" if F.f in "xX" else ""); algae(F, a, b, soffit + 0.02, top, 0.0, rng); F.quad("main_fascia", a, b, soffit, soffit + 0.02, -0.12)
    roof(e0 + 0.1, f0 + 0.1, e1 - 0.1, f1 - 0.1, top - 0.05)


STAIR = dict(foot=-14.20, mid=-17.35, end=-19.75, top=-12.95, outer=-90.32, well=-89.10, wall=-87.86)       # z of the lower flight's foot, of the landing, of the platform before the door; x of the outer edge, between the flights, at the wall


def west_stair(K):
    """Outside stair along the west wall beside the covered link, up to the open storey: two flights of twelve risers, pierced balustrades, stepped cream soffits. Seen past the crowd under the link in
    February 2024; its place and pitch are read from that one picture."""
    q = STAIR; za, zb, zc = q["outer"], q["well"], q["wall"]; x0, x1, xw, xt = -q["foot"], -q["mid"], -q["end"], -q["top"]; n = 12; y0, ym, y1 = -1.5, 0.5, FL[1]; r = (y1 - ym) / n; t = (x1 - x0) / (n - 1); K.group = "main"

    def run(z0, z1, xa, ya, sx):
        """Flight that starts at xa on level ya and climbs along x in direction sx."""
        for i in range(n):
            x, y = xa + sx * i * t, ya + i * r; K.poly("main_slab", [(x, y, z0), (x, y, z1), (x, y + r, z1), (x, y + r, z0)], (-sx, 0, 0))
            if i == n - 1: break
            u = x + sx * t; K.poly("main_slab", [(x, y + r, z0), (x, y + r, z1), (u, y + r, z1), (u, y + r, z0)], (0, 1, 0)); lo = lambda k: max(y0 - 0.05, ya + (k - 1.2) * r)
            for z, s in ((z0, -1), (z1, 1)): K.poly("main_wall", [(x, lo(i), z), (u, lo(i), z), (u, y + r, z), (x, y + r, z)], (0, 0, s))
            K.poly("main_ceiling", [(x, lo(i), z0), (x, lo(i), z1), (u, lo(i), z1), (u, lo(i), z0)], (0, -1, 0))
            if lo(i + 1) > lo(i) + 0.01: K.poly("main_ceiling", [(u, lo(i), z0), (u, lo(i), z1), (u, lo(i + 1), z1), (u, lo(i + 1), z0)], (sx, 0, 0))
        ramp(K, (xa - sx * 0.02, ya, z0), (xa - sx * 0.02, ya, z1), (xa + sx * (n - 1) * t, ya + n * r, z1), (xa + sx * (n - 1) * t, ya + n * r, z0))

    def slanted(z, xa, ya, sx):
        """Balustrade of a flight: sloping rail, posts, and panels with diamond holes as crossed bars that follow the steps."""
        L = (n - 1) * t; Y = lambda p: ya + r + (n - 1) * r * p / L; m = 7
        for o in (-0.08, 0.08): K.poly("main_cement", [(xa, Y(0) + 0.98, z + o), (xa + sx * L, Y(L) + 0.98, z + o), (xa + sx * L, Y(L) + 1.12, z + o), (xa, Y(0) + 1.12, z + o)], (0, 0, o))
        for v, up in ((1.12, 1), (0.98, -1)): K.poly("main_cement", [(xa, Y(0) + v, z - 0.08), (xa + sx * L, Y(L) + v, z - 0.08), (xa + sx * L, Y(L) + v, z + 0.08), (xa, Y(0) + v, z + 0.08)], (0, up, 0))
        for i in range(m + 1): p = min(max(L * i / m, 0.03), L - 0.03); K.box("main_panel", *sorted((xa + sx * (p - 0.026), xa + sx * (p + 0.026))), Y(p) - 0.05, Y(p) + 0.99, z - 0.045, z + 0.045, "yY")
        with fine(K):
            v0, v1, w, g = 0.10, 0.84, 0.062, 0.19; H = v1 - v0
            for v in (0.06, 0.82):
                for d in (1, -1): K.poly("main_panel", [(xa, Y(0) + v, z + d * 0.028), (xa + sx * L, Y(L) + v, z + d * 0.028), (xa + sx * L, Y(L) + v + 0.05, z + d * 0.028), (xa, Y(0) + v + 0.05, z + d * 0.028)], (0, 0, d))
            for s, o in ((1, 0.0), (-1, 0.0015)):
                for k in range(int((L + H) / g) + 1):
                    a = k * g - H; t0, t1 = max(0.0, -a / H), min(1.0, (L - a) / H)
                    if t1 - t0 < 0.1: continue
                    A, B = ((a + H * u, v0 + H * u if s > 0 else v1 - H * u) for u in (t0, t1))
                    for d in (1, -1): K.poly("main_panel", [(xa + sx * (p + e), Y(p + e) + v, z + d * (0.020 + o)) for p, v, e in ((*A, -w), (*A, w), (*B, w), (*B, -w))], (0, 0, d))
        k, K.group = K.group, "COL"
        for i in range(4): a, b = L * i / 4, L * (i + 1) / 4; K.box("none", *sorted((xa + sx * a, xa + sx * b)), Y(a) - 0.3, Y(b) + 1.1, z - 0.05, z + 0.05)
        K.group = k

    def level_(z, f, a, b, y):
        F = Face(K, (0, 0, z) if f in "zZ" else (z, 0, 0), f); pierced(Wall(K, z, f), a, b, y, 0.0, step=0.46); a_, b_ = F.p(a, 0, -0.06), F.p(b, 0, 0.06); col(K, a_[0], b_[0], y - 0.2, y + 1.16, a_[2], b_[2])
    with K.transform(lambda x, y, z: (z, y, -x)):                                                                             # drawn with x running north, then turned
        run(zb, zc, x0, y0, 1); run(za, zb, x1, ym, -1); slanted(zb + 0.09, x0, y0, 1); slanted(zb - 0.09, x1, ym, -1); slanted(za + 0.09, x1, ym, -1)
        K.box("main_wall", x1 + 0.004, xw, ym - 0.24, ym, za, zc, "", top="main_slab"); deck(K, rect(x1 - 0.03, za, xw, zc), ym); K.box("main_wall", xt, x0 - 0.004, y1 - 0.24, y1, za, -87.66, "Z", top="main_slab"); deck(K, rect(xt, za, x0 + 0.05, -87.2), y1)
        for a, b in ((xw - 0.32, xw - 0.02), (xt + 0.02, xt + 0.32)): K.box("main_pil", a, b, FOOT, (ym if a > x0 else y1) - 0.24, za + 0.02, za + 0.32, "yY"); col(K, a, b, FOOT, ym - 0.3, za, za + 0.34)
        level_(xw - 0.09, "X", -zc, -za - 0.02, ym); level_(za + 0.09, "z", -xw + 0.18, -x1, ym); level_(xt + 0.09, "x", za + 0.02, -87.82, y1); level_(za + 0.09, "z", -x0, -xt - 0.18, y1)
        col(K, x0 + 0.1, x1 - 0.9, FOOT, 0.35, za + 0.05, zb - 0.1)                                                            # nobody walks into the wedge below the upper flight
        col(K, x0, x0 + 0.1, y1, y1 + 1.16, zb - 0.1, -87.8)                                                                   # nor off the platform onto the lower flight


def west_yard(K):
    """What stands between the west pavilion and the lane in the picture of February 2024: a fenced strip with a gate, a cooling tower, exhaust ducts, and a raised strip with a kerb along the lane."""
    from b_sports import chainlink
    g0 = -1.5; x = -90.5; za, g_a, g_b, zb = -36.62, -34.35, -32.95, -28.45; top = 1.12; K.group = "main"
    K.box("main_plinth", -92.16, -92.0, g0 - 0.1, g0 + 0.14, -38.6, -25.9, "y"); K.box("main_strip_walk", -92.0, x - 0.08, g0 - 0.1, g0 + 0.13, -38.6, -25.9, "yxX"); deck(K, rect(-92.16, -38.6, x - 0.05, -25.9), g0 + 0.135)
    for p, q in (((-87.7, za), (x, za)), ((x, za), (x, g_a)), ((x, g_b), (x, zb)), ((x, zb), (-87.7, zb))):
        (xa, z0), (xb, z1) = p, q; K.box("main_plinth", min(xa, xb) - 0.09, max(xa, xb) + 0.09, g0 - 0.1, g0 + 0.28, min(z0, z1) - 0.09, max(z0, z1) + 0.09, "y"); K.group = "main_d"; chainlink(K, [p, q], top - g0 - 0.28, g0 + 0.28, 0.115, step=2.3, low=0.04, mid=1.12, pipe=0.030, mat="main_galv", wire="main_galv"); K.group = "main"
    K.group = "main_d"
    for z in (g_a, g_b): K.tube("main_galv", (x, g0, z), (x, top, z), 0.036, 8)
    K.tube("main_galv", (x, top - 0.03, g_a), (x, top - 0.03, g_b), 0.028, 6); K.tube("main_galv", (x, 0.82, g_a), (x, 0.82, g_b), 0.028, 6); chainlink(K, [(x, g_a + 0.02), (x, g_b - 0.02)], top - 0.84, 0.82, 0.115, step=9, low=0.0, pipe=0.01, mat="main_galv", wire="main_galv", stop=False)
    chainlink(K, [(x + 0.02, g_a + 0.05), (x + 0.02, g_b - 0.05)], 0.74 - g0 - 0.06, g0 + 0.06, 0.115, step=9, low=0.04, mid=1.2, pipe=0.026, mat="main_galv", wire="main_galv")                                       # leaf of the gate
    # cooling tower of glass fibre on four blocks
    a, b = -89.15, -35.15; K.group = "main"; q = [(0.80, -1.10), (0.87, -1.04), (0.87, -0.52), (0.82, -0.40), (0.66, -0.26), (0.53, -0.16), (0.49, -0.08), (0.49, 0.06), (0.53, 0.07), (0.53, 0.11)]
    for (r0, v0), (r1, v1) in zip(q, q[1:]): K.cyl("main_frp", (a, b), r0, v0, v1, 20, r1=r1, caps=False)
    K.poly("main_black", [(a + 0.50 * math.cos(math.pi * i / 10), 0.02, b + 0.50 * math.sin(math.pi * i / 10)) for i in range(20)], (0, 1, 0)); col(K, a - 0.8, a + 0.8, FOOT, 0.1, b - 0.8, b + 0.8)
    for i in range(4): t = math.pi * (0.25 + 0.5 * i); K.box("main_plinth", a + 0.6 * math.cos(t) - 0.12, a + 0.6 * math.cos(t) + 0.12, g0, -1.08, b + 0.6 * math.sin(t) - 0.12, b + 0.6 * math.sin(t) + 0.12, "y")
    K.group = "main_d"; [K.tube("main_galv", (a + 0.5 * math.cos(t), 0.06, b + 0.5 * math.sin(t)), (a - 0.5 * math.cos(t), 0.06, b - 0.5 * math.sin(t)), 0.012, 4) for t in (0.4, 1.97)]; K.cyl("main_frp", (a, b), 0.11, 0.02, 0.20, 10); K.tube("main_pvc", (a + 0.86, -0.95, b), (-87.9, -0.95, b), 0.05, 6)
    # exhaust ducts: one goes up the wall, its branch comes back to a window
    K.group = "main"; d = (-89.05, -32.30); K.cyl("main_duct", d, 0.20, g0, 12.35, 14, caps=False); K.cyl("main_duct", d, 0.34, 12.52, 12.80, 14, r1=0.05); K.poly("main_duct", [(d[0] + 0.34 * math.cos(math.pi * i / 7), 12.52, d[1] + 0.34 * math.sin(math.pi * i / 7)) for i in range(14)], (0, -1, 0)); col(K, d[0] - 0.2, d[0] + 0.2, FOOT, 1.5, d[1] - 0.2, d[1] + 0.2)
    P = [(-89.05, 2.28, -32.38), (-89.22, 1.42, -34.25), (-89.12, 1.33, -34.38), (-88.95, 1.31, -34.36), (-87.58, 1.42, -33.55)]; [K.tube("main_duct", p, q, 0.155, 12) for p, q in zip(P, P[1:])]
    K.group = "main_d"
    for i in range(6): v = -0.55 + 2.33 * i; K.cyl("main_duct", d, 0.226, v, v + 0.035, 14); K.poly("main_duct", [(d[0] + 0.226 * math.cos(math.pi * j / 7), v, d[1] + 0.226 * math.sin(math.pi * j / 7)) for j in range(14)], (0, -1, 0)); K.box("main_iron", d[0], -87.5, v + 0.3, v + 0.34, d[1] - 0.02, d[1] + 0.02)
    for q in (0.0, 2.1, 4.2): K.tube("main_duct", (d[0] + 0.30 * math.cos(q), 12.60, d[1] + 0.30 * math.sin(q)), (d[0] + 0.19 * math.cos(q), 12.20, d[1] + 0.19 * math.sin(q)), 0.012, 4)
    K.group = "main"


def hipped(K, mat, x0, z0, x1, z1, y, inset, k):
    """Four sloping planes up to an inner rectangle; returns that rectangle and its height."""
    a, b, c, d, Y = x0 + inset, z0 + inset, x1 - inset, z1 - inset, y + inset * k; q = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]; t = [(a, Y, b), (c, Y, b), (c, Y, d), (a, Y, d)]
    for i in range(4): j = (i + 1) % 4; slope(K, mat, [q[i], q[j], t[j], t[i]])
    for i, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):                 # folded cap along each hip
        for ox, oz in ((0.28 * sx, 0), (0, 0.28 * sz)): (xa, ya, za), (xb, yb, zb) = q[i], t[i]; m = 0.0 if inset > 5 or c - a > 1 else 0.3; K.poly("main_cap", [(xa, ya + 0.035, za), (xb - m * sx, yb - m * k + 0.035, zb - m * sz), (xb - m * sx + ox, yb - m * k + 0.035, zb - m * sz + oz), (xa + ox, ya + 0.035, za + oz)], (0, 1, 0))
    return a, b, c, d, Y


def west_roof(K, x0, z0, x1, z1, y):
    """Grey metal roof in two tiers: the raised cap leaves a slot for air all round."""
    m = "main_roof_grey"; a, b, c, d, Y = hipped(K, m, x0, z0, x1, z1, y, 8.4, 0.19); u0, u1, w0, w1, lo, hi = -79.2, -66.4, -27.1, -14.1, 20.08, 20.45; p, q, r, s, T = hipped(K, m, a, b, c, d, Y, 2.6, 0.19)
    for f, at, i, j in (("Z", s, p, r), ("z", q, -r, -p), ("x", p, q, s), ("X", r, -s, -q)): Wall(K, at, f).quad("main_ac_dark", i, j, T, lo)
    K.flat("main_ac_dark", rect(u0, w0, u1, w1).difference(rect(p, q, r, s)), lo, -1); K.box(m, u0, u1, lo, hi, w0, w1, "yY"); hipped(K, m, u0, w0, u1, w1, hi, min(u1 - u0, w1 - w0) / 2 - 0.01, 0.20)
    with fine(K): [K.tube("main_white", (x, Y + 0.02, z), (p if x < -72 else r, T + 0.05, q if z < -20 else s), 0.06, 5) for x in (a, c) for z in (b, d)]


def pavilions(K):
    K.group = "main"; [K.tube("main_pvc", (-89.2, 16.30, a), (-89.2, 16.30, b), 0.07, 7) for a, b in ((-37.0, -13.2), (-9.6, -6.3))]
    S = [(-84.1 + 4.15 * k, -80.6 + 4.15 * k) for k in range(5)]; N = [(80.6 - 4.15 * k, 84.1 - 4.15 * k) for k in range(5, -1, -1)]; W = [(-33.0 + 4.62 * k, -29.1 + 4.62 * k) for k in range(5)]; low = [(6.90, 8.81, 5), (10.55, 12.29, 5)]
    pavilion(K, PAV_W, dict(Z=(S, low + [(13.14, 14.87, 5)], (-99, -67.2), (True, False)), z=(N, low + [(13.14, 14.87, 5)], (63.6, 99), (False, True)), x=(W, [(6.90, 8.81, 5), (10.50, 12.15, 5), (13.95, 15.12, 3)], (-99, 99), (True, True))), PAV_W_TOP, 51, lambda *a: west_roof(K, *a), True, {"x": [(STAIR["foot"], STAIR["top"])]})
    rows = [(6.60, 8.60, 5), (10.48, 12.20, 5), (13.90, 14.77, 2)]; g = [(72.45 + 4.6 * k, 76.4 + 4.6 * k) for k in range(2)]; e = [(10.4 + 4.75 * k, 14.3 + 4.75 * k) for k in range(4)]; n = [(-81.4 + 4.6 * k, -77.45 + 4.6 * k) for k in range(4)]
    pavilion(K, PAV_E, dict(Z=(g, rows, (68.2, 99), (False, True)), X=(e, rows, (-99, 99), (True, True)), z=(n, rows, (-99, -64.7), (True, False))), 17.40, 52, lambda x0, z0, x1, z1, y: hipped(K, "main_roof", x0, z0, x1, z1, y, (z1 - z0) / 2 - 0.02, 0.258))
    # stair blocks behind tall white fins between the pavilions and the end towers; the west one leads up to the gym
    for x0, x1, s in ((-72.0, -67.2, -1), (68.2, 72.3, 1)):
        z0, z1 = -7.0, -3.3; K.group = "main"; K.box("main_wall", x0, x1, FOOT, 13.1, z0 - 0.2, z1, "yYz" + ("X" if s < 0 else "x")); col(K, x0, x1, FOOT, 13.1, z0, z1); K.box("main_fascia", x0 - (0.3 if s < 0 else 0), x1 + (0.3 if s > 0 else 0), 13.1, 13.8, z0, z1 + 0.65)
        F = Wall(K, z1, "Z"); n = 5; w = (x1 - x0) / n; a, b = x0 + 0.15, x0 + 1.75
        for i in range(n + 1): u = x0 + w * i; F.bar("main_trim", max(x0, u - 0.12), min(x1, u + 0.12), 1.16 if s < 0 and i in (0, 1) else FOOT, 13.1, 0.0, 0.36, "yY")
        for i in range(n):
            p, q = x0 + w * i + 0.12, x0 + w * (i + 1) - 0.12; door = s < 0 and i < 2; F.quad("main_glass", p, q, 1.2 if door else -0.6, 13.0, 0.02)
            with fine(K):
                for k in range(24 if door else 28): v = 13.0 - 0.475 * (k + 1); F.bar("main_trim", p, q, v, v + 0.13, 0.02, 0.10, "e")
        if s < 0:
            F.quad("main_door", a, b, -1.35, 0.85, 0.015); F.bar("main_trim", a - 0.10, b + 0.10, 0.85, 0.97, 0.0, 0.12); F.bar("main_fascia", a - 0.2, b + 0.3, 1.02, 1.16, 0.0, 1.1); K.box("main_slab", x0 - 0.2, x0 + 2.2, FOOT, -1.35, z1, z1 + 1.3, "yz"); col(K, x0 - 0.2, x0 + 2.2, FOOT, -1.35, z1, z1 + 1.3)
            with fine(K):
                for u in (a, (a + b) / 2, b): F.bar("main_trim", u - 0.04, u + 0.04, -1.35, 0.85, 0.0, 0.05, "yY")
                for q in (-0.10, 0.10): F.bar("alu", (a + b) / 2 + q - 0.012, (a + b) / 2 + q + 0.012, -0.45, -0.20, 0.02, 0.08)


# ------------------------------------------------------------------ red towers
def fins(H, x0, x1, z, slits, back=0.25):
    """Tall opening with three white uprights, glass louvres and plain panels between them."""
    w = 0.23; g = (x1 - x0 - 3 * w) / 2; K = H.k
    for i in range(3): a = x0 + i * (w + g); H.box("main_trim", a, a + w, FOOT, SOF, z - back, z + 0.03, "yYz")
    F = Wall(K, z - back, "Z")
    for i in range(2):
        a = x0 + w + i * (w + g); u0, u1 = sorted((H.s * a, H.s * (a + g))); y = FOOT
        for lo, hi, n in slits + [(SOF, SOF, 0)]:
            F.quad("main_field", u0, u1, y, lo, 0.03); y = hi
            if hi > lo:
                for k in range(n): F.quad(R.choice(("main_glass", "main_pane_c", "main_pane_c", "main_pane_c", "main_pane_sky", "main_pane_sky", "main_pane_tan", "main_pane_b")), u0, u1, lo + (hi - lo) * k / n, lo + (hi - lo) * (k + 1) / n, -0.04)
                with fine(K):
                    for k in range(n + 1): v = lo + (hi - lo) * k / n; F.bar("main_trim", u0, u1, v - 0.022, v + 0.022, -0.04, 0.05, "e")


def end_towers(K):
    """Plain red towers at both ends of the front, and three at the back."""
    slits = [(-0.2, 0.65, 2), (1.90, 4.11, 6), (5.35, 7.58, 6), (8.81, 11.03, 6), (12.28, 12.72, 1)]
    for s, xa, xb in ((-1, 63.65, 67.2), (1, 64.1, 68.2)):
        K.group = "main"; H = Half(K, s); xm = xa + 1.95; T, z0, z1 = 15.00, -6.7, 1.80
        H.poly("main_red", [(xm, FOOT, z1), (xb, FOOT, z1), (xb, T, z1), (xm, T, z1)], (0, 0, 1)); H.poly("main_red", [(xa, 13.4, z1), (xm, 13.4, z1), (xm, T, z1), (xa, T, z1)], (0, 0, 1)); H.poly("main_red", [(xb, FOOT, z1), (xb, FOOT, z0), (xb, T, z0), (xb, T, z1)], (1, 0, 0))
        H.poly("main_red", [(xa, 13.3, z1), (xa, 13.3, z0), (xa, T, z0), (xa, T, z1)], (-1, 0, 0)); H.poly("main_red", [(xa, 12.9, z0), (xb, 12.9, z0), (xb, T, z0), (xa, T, z0)], (0, 0, -1)); H.poly("main_red", [(xm, FOOT, z1), (xm, SOF, z1), (xm, SOF, z1 - 0.3), (xm, FOOT, z1 - 0.3)], (-1, 0, 0))
        fins(H, xa, xm, z1 - 0.03, slits); H.poly("main_trim", [(xa, FOOT, 0.0), (xa, SOF, 0.0), (xa, SOF, z1 - 0.28), (xa, FOOT, z1 - 0.28)], (-1, 0, 0)); H.box("main_fascia", xa - 0.55, xm + 0.25, FA0, FA1 + 0.02, 1.6, 2.40, "z")
        K.flat("main_deck", H.area(xa, z0, xb, z1), T + 0.02); c = s * (xa + xb) / 2
        for q0, q1, w0, w1 in ((xa, xb, z1 - 0.18, z1), (xa, xb, z0, z0 + 0.18), (xa, xa + 0.18, z0 + 0.18, z1 - 0.18), (xb - 0.18, xb, z0 + 0.18, z1 - 0.18)): H.box("main_red", q0, q1, T, T + 0.30, w0, w1, "y", top="main_fascia")
        H.col(xa, xb, TOPS[0], T, z0, z1); H.col(xa, xb, FOOT, TOPS[0], -3.85, z1); H.col(xa, xa + 1.97, FOOT, TOPS[0], -5.70, -3.85)          # the bay beside the corridor stays open, see ends()
        for z in (-3.6, -0.4) if s < 0 else ():          # two white domed tanks, the only ones left in the drone picture of 22 February 2026
            K.cyl("main_dome", (c + 0.2, z), 0.62, T, T + 0.95, 16, caps=False)
            for a, b in ((0, 1), (1, 2), (2, 3)): K.cyl("main_dome", (c + 0.2, z), 0.62 * math.cos(math.pi * a / 6), T + 0.95 + 0.42 * math.sin(math.pi * a / 6), T + 0.95 + 0.42 * math.sin(math.pi * b / 6), 16, r1=max(0.02, 0.62 * math.cos(math.pi * b / 6)))
    for x0, x1, z0, z1, T in ((-67.0, -63.4, -45.3, -38.7, 15.6), (6.4, 10.8, -45.0, -36.0, 15.6), (64.5, 68.8, -42.0, -36.0, 15.6)):
        K.box("main_red", x0, x1, FOOT, T, z0, z1, "y", top="main_deck"); col(K, x0, x1, FOOT, T, z0, z1); F = Wall(K, z0, "z"); u0, u1 = -x1 + 1.2, -x0 - 1.2
        for v in (0.8, 4.3, 7.8, 11.2):
            F.bar("main_trim", u0 - 0.1, u1 + 0.1, v - 0.1, v + 1.5, 0.0, 0.06); F.quad("main_glass", u0, u1, v, v + 1.4, 0.065)
            with fine(K): [F.bar("main_trim", u0, u1, v + 0.19 * k, v + 0.03 + 0.19 * k, 0.06, 0.12, "e") for k in range(1, 8)]
        F.quad("main_door", -x1 + 1.3, -x1 + 2.4, -1.45, 0.62, 0.02)
    K.box("main_white", 64.9, 68.2, 15.62, 15.95, -38.8, -36.4, "y")


def towers(K):
    """The two entrance towers with cream caps, rails, slit windows and the stairs inside them."""
    slits = [(-1.0, 0.65, 4), (1.90, 4.11, 6), (5.35, 7.58, 6), (8.81, 11.03, 6), (12.28, 12.76, 1)]; fa, zb = 7.97, -10.1; red = "main_red"
    for s in (-1, 1):
        K.group = "main"; H = Half(K, s)
        for x0, x1, y0, y1 in ((TI, fa, FOOT, T_RED), (fa, TO, 13.40, T_RED)): H.poly(red, [(x0, y0, TZ), (x1, y0, TZ), (x1, y1, TZ), (x0, y1, TZ)], (0, 0, 1))
        for x, y, z0, z1, n in ((TO, 13.3, zb, TZ, 1), (TI, 13.05, zb, TZ, -1), (TI, 1.90, -2.05, TZ, -1), (fa, FOOT, TZ - 0.3, TZ, 1)): t = 13.05 if (y, z0) == (1.90, -2.05) else SOF if x == fa else T_RED; H.poly(red, [(x, y, z0), (x, y, z1), (x, t, z1), (x, t, z0)], (n, 0, 0))
        H.poly(red, [(TI, 13.05, zb), (TO, 13.05, zb), (TO, T_RED, zb), (TI, T_RED, zb)], (0, 0, -1)); H.poly("main_trim", [(TO + 0.03, FOOT, 0.0), (TO + 0.03, SOF, 0.0), (TO + 0.03, SOF, TZ - 0.27), (TO + 0.03, FOOT, TZ - 0.27)], (1, 0, 0)); fins(H, fa, TO + 0.03, TZ - 0.02, slits)
        H.box("main_trim", 7.77, 10.46, FA0, FA1 + 0.03, TZ - 0.12, 2.52, "z"); H.poly("main_soffit", [(7.85, FA0 - 0.004, TZ), (10.38, FA0 - 0.004, TZ), (10.38, FA0 - 0.004, 2.44), (7.85, FA0 - 0.004, 2.44)], (0, -1, 0))
        for x0, x1, z0, z1 in ((TI - 0.05, TO + 0.05, TZ - 0.17, TZ + 0.05), (TI - 0.05, TO + 0.05, zb - 0.05, zb + 0.17), (TI - 0.05, TI + 0.17, zb + 0.17, TZ - 0.17), (TO - 0.17, TO + 0.05, zb + 0.17, TZ - 0.17)): H.box("main_trim", x0, x1, T_RED, T_TOP, z0, z1)
        K.flat("main_deck", H.area(TI, zb, TO, TZ), T_TOP - 0.5)
        with fine(K):
            r = [(TI, TZ - 0.06), (TO, TZ - 0.06), (TO, zb + 0.06), (TI, zb + 0.06), (TI, TZ - 0.06)]
            for (xa, za), (xb, zc) in zip(r, r[1:]):
                n = max(2, round(math.hypot(xb - xa, zc - za) / 1.25))
                for i in range(7): y = T_TOP + 0.12 + 0.135 * i; H.tube("main_rail", (xa, y, za), (xb, y, zc), 0.026 if i == 6 else 0.011, 5 if i == 6 else 3)
                for i in range(n): x, z = xa + (xb - xa) * i / n, za + (zc - za) * i / n; H.tube("main_rail", (x, T_TOP, z), (x, T_TOP + 0.93, z), 0.024, 5)
        H.box("main_door", 6.45, 7.65, -1.5, 0.6, TZ, TZ + 0.03, "z"); H.box("main_trim", 6.35, 7.75, 0.6, 0.72, TZ, TZ + 0.10, "z"); H.col(TI, TO, FOOT, 13.0, -2.05, TZ)
        stairwell(K, H)
    aircon(Wall(K, TZ - 0.02, "Z"), 9.14, 8.84, R)                                # one unit sits in the east tower's slit window
    with fine(K): K.tube("main_white", (8.4, T_TOP - 0.5, -3.5), (8.4, 21.6, -3.5), 0.03, 6); K.tube("main_white", (8.4, 19.6, -3.5), (8.4, 19.6, -2.7), 0.012, 4); K.tube("main_white", (11.7, FA1, 1.7), (11.7, FA1 + 0.95, 1.7), 0.02, 5)
    with fine(K):                                                                # cable from the mast along the east wing (tiktok_tour_a.jpg, bar2025.jpg)
        P = [(8.4 + 56.6 * i / 12, 18.9 - 3.3 * i / 12 - 5.2 * (i / 12) * (1 - i / 12), -3.5 + 2.0 * i / 12) for i in range(13)]; [K.tube("main_black", a, b, 0.012, 3) for a, b in zip(P, P[1:])]


def ornament(K, A, B):
    """Balustrade of the lobby from floor point A to floor point B: elongated hexagons of flat white iron side by side under a dark red handrail (2019_forum_lobby_stairs_b.jpg, 2019_mexico_lobby_court.jpg:
    one hexagon every 0.30 m, 0.65 m high)."""
    A, B = np.array(A, float), np.array(B, float); D = B - A; L = math.hypot(D[0], D[2]); ux, uz = D[0] / L, D[2] / L; n = max(1, round(L / 0.30)); g = L / n; rise = lambda t: A[1] + D[1] * t / L
    P = lambda t, v: (A[0] + ux * t, v, A[2] + uz * t); N = (-uz, 0.0, ux); m = "main_hexiron"; w = 0.0075

    def bar(p, q):
        """Flat iron between two points of the rail's plane, seen from both sides."""
        dt, dv = q[0] - p[0], q[1] - p[1]; l = math.hypot(dt, dv); a, b = -dv / l * w, dt / l * w; R4 = [P(p[0] + a, p[1] + b), P(q[0] + a, q[1] + b), P(q[0] - a, q[1] - b), P(p[0] - a, p[1] - b)]
        [K.poly(m, [(x + N[0] * o, y, z + N[2] * o) for x, y, z in R4], (N[0] * o, 0.0, N[2] * o)) for o in (0.006, -0.006)]
    H, S = 0.92, 0.10
    with fine(K):
        for i in range(n):
            t = (i + 0.5) * g; y = rise(t) + S; c = 0.095; ring = lambda o: [(t, y + o * 1.35), (t + c - o, y + 0.10 + o * 0.55), (t + c - o, y + 0.55 - o * 0.55), (t, y + 0.65 - o * 1.35), (t - c + o, y + 0.55 - o * 0.55), (t - c + o, y + 0.10 + o * 0.55)]
            q = ring(0.0); [bar(a, b) for a, b in zip(q, q[1:] + q[:1])]
            q = [(t, y + 0.17), (t + 0.047, y + 0.21), (t + 0.047, y + 0.44), (t, y + 0.48), (t - 0.047, y + 0.44), (t - 0.047, y + 0.21)]; [bar(a, b) for a, b in zip(q, q[1:] + q[:1])]
            for v in (0.105, 0.545): q = [(t, y + v - 0.045), (t + 0.05, y + v), (t, y + v + 0.045), (t - 0.05, y + v)]; [bar(a, b) for a, b in zip(q, q[1:] + q[:1])]
            bar((t, y - S), (t, y)); bar((t, y + 0.65), (t, y + H - S - 0.05))
            if i < n - 1: d = rise(t + g) - rise(t); [bar((t + c, y + v), (t + g - c, y + v + (d if abs(d) < 0.02 else 0.0))) for v in (0.16, 0.49)]
        h = 0.045
        for o in (-h, h): K.poly("main_handrail", [tuple(np.add(p, (N[0] * o, 0, N[2] * o))) for p in (P(0, rise(0) + H - 0.075), P(L, rise(L) + H - 0.075), P(L, rise(L) + H), P(0, rise(0) + H))], (N[0] * o, 0, N[2] * o))
        for v, up in ((H, 1), (H - 0.075, -1)): K.poly("main_handrail", [tuple(np.add(P(t, rise(t) + v), (N[0] * o, 0, N[2] * o))) for t, o in ((0, -h), (L, -h), (L, h), (0, h))], (0, up, 0))
        for t, s in ((0, -1), (L, 1)): K.poly("main_handrail", [tuple(np.add(P(t, rise(t) + v), (N[0] * o, 0, N[2] * o))) for v, o in ((H - 0.075, -h), (H - 0.075, h), (H, h), (H, -h))], (ux * s, 0, uz * s))


NS = 9                                                  # risers of a flight: 0.193 m high, treads of 0.30 m (measured on the rail of the first flight)


def flight(H, x0, x1, za, ya, zb, yb, n=NS, show=False):
    """Stairs along z from (za, ya) up to (zb, yb) with a stepped dark red string over a cream soffit; show: the hexagon balustrade on the inner side, otherwise a plain rail."""
    K = H.k; r = (yb - ya) / n; t = (zb - za) / (n - 1); q = -1 if t > 0 else 1; e = math.copysign(0.05, t); face = lambda m, y, z, u, w, up: H.poly(m, [(x0, y, z), (x1, y, z), (x1, u, w), (x0, u, w)], up)
    for i in range(n):
        y, z = ya + i * r, za + i * t                                          # the last riser is the edge of the landing
        if i < n - 1: face("main_slab", y, z, y + r, z, (0, 0, q)); face("main_nosing", y + r, z, y + r, z + e, (0, 1, 0)); face("main_floor", y + r, z + e, y + r, z + t, (0, 1, 0))
    under = lambda i: ya + (i + 1) * r - 0.50; H.poly("main_ceiling", [(x0, under(0), za), (x1, under(0), za), (x1, under(n - 1), zb), (x0, under(n - 1), zb)], (0, -1, 0))
    for x, s in ((x0, -1), (x1, 1)):
        for i in range(n - 1): y, z = ya + (i + 1) * r, za + i * t; H.poly("main_string", [(x, y - 0.28, z), (x, y - 0.28, z + t), (x, y, z + t), (x, y, z)], (s, 0, 0)); H.poly("main_trim", [(x, under(i), z), (x, min(under(i + 1), y - 0.28), z + t), (x, y - 0.28, z + t), (x, y - 0.28, z)], (s, 0, 0))
    ramp(K, *((H.s * x, y, z) for x, y, z in ((x0, ya, za - e), (x1, ya, za - e), (x1, yb, zb), (x0, yb, zb)))); x = x0 + 0.06
    if show: ornament(K, (H.s * x, ya + r, za), (H.s * x, yb, zb))
    else:
        with fine(K):
            H.tube("main_handrail", (x, ya + 0.92 + r, za), (x, yb + 0.92, zb), 0.03, 6); H.tube("main_black", (x, ya + 0.50 + r, za), (x, yb + 0.50, zb), 0.012, 4)
            for i in range(0, n, 2): y, z = ya + min(i + 1, n) * r, za + i * t; H.tube("main_black", (x, y, z), (x, y + 0.90, z), 0.014, 4)
    for i in range(3): a, b = i / 3, (i + 1) / 3; H.col(x0 - 0.02, x0 + 0.09, ya + (yb - ya) * a, ya + (yb - ya) * b + 1.1, za + (zb - za) * a, za + (zb - za) * b)


def stairwell(K, H):
    """Two flights per storey, open to the lobby: the inner one climbs towards the front, the outer one back. Edge of the landing z -3.15 and foot of the flights z -5.55 follow from the solved camera of 2019_mexico_lobby_court.jpg."""
    i0, i1, o0, o1 = TI + 0.03, 7.88, 8.03, TO - 0.06; zf, zb, zl, zr = -3.15, -5.55, -2.05, -7.50; x = o1; zi = -7.70
    for l in range(3):
        ym = (FL[l] + FL[l + 1]) / 2; flight(H, i0, i1, zb, FL[l], zf, ym, show=l > 0); flight(H, o0, o1, zf, ym, zb, FL[l + 1], show=l > 0)
        H.box("main_trim", TI, TO, ym - 0.42, ym - 0.28, zl, zf, "xXZyY" if l == 0 else "XZY"); H.box("main_string", TI, TO, ym - 0.28, ym, zl, zf, "xXZyY" if l == 0 else "XZyY"); H.poly("main_floor", [(TI, ym, zl), (TO, ym, zl), (TO, ym, zf), (TI, ym, zf)], (0, 1, 0)); deck(K, H.area(TI, zf - 0.02, TO, zl), ym)
        if l == 0: H.poly("main_ceiling", [(TI, ym - 0.42, zl), (TO, ym - 0.42, zl), (TO, ym - 0.42, zf), (TI, ym - 0.42, zf)], (0, -1, 0))
        else: ornament(K, (H.s * (TI + 0.06), ym, zf), (H.s * (TI + 0.06), ym, zl)); H.col(TI, TI + 0.12, ym - 0.3, ym + 1.1, zf, zl)
    for l, y in enumerate(FL):
        t = FL[l + 1] if l < 3 else TOPS[3]; stone = "main_floor" if l else "main_green"; H.box(stone, TI, TO, y - (0.35 if l else 0.18), y, zr, zb, "XyYz" if l in (1, 2) else "xXyYz"); H.poly(stone, [(TI, y, zr), (TO, y, zr), (TO, y, zb), (TI, y, zb)], (0, 1, 0)); deck(K, H.area(TI, zr, TO, zb), y)
        if l: H.poly("main_ceiling", [(TI, y - 0.35, zr), (TO, y - 0.35, zr), (TO, y - 0.35, zb), (TI, y - 0.35, zb)], (0, -1, 0))
        H.poly("main_peach" if l in (1, 2) else "main_inner" if l else "main_corr", [(x, y, zl), (x, y, zi), (x, t, zi), (x, t, zl)], (-1, 0, 0))
        for a, b, lo in ((zl, zi, y),) if l == 3 else ((zl, zi, y),) if l == 0 else (): H.poly("main_inner" if l else "main_corr", [(TI + 0.02, lo, a), (TI + 0.02, lo, b), (TI + 0.02, t, b), (TI + 0.02, t, a)], (1, 0, 0))
    H.poly("main_ceiling", [(TI, TOPS[3], zl), (TO, TOPS[3], zl), (TO, TOPS[3], zr), (TI, TOPS[3], zr)], (0, -1, 0)); H.poly("main_peach", [(TI, FL[0], zl), (TO, FL[0], zl), (TO, TOPS[3], zl), (TI, TOPS[3], zl)], (0, 0, -1)); H.box("main_wall", TI + 0.02, o0 - 0.1, FL[3], FL[3] + 1.05, zb, zb + 0.10, "y"); H.poly("main_slab", [(i0, FL[0], zl), (o1, FL[0], zl), (o1, FL[0], zb), (i0, FL[0], zb)], (0, 1, 0))
    H.box("main_ceiling", TI, TI + 0.16, CEIL - 0.30, FL[3], zr + 0.2, zl, "zZY")                                                # beam that closes the lobby's ceiling towards the stairs
    ornament(K, (H.s * (TI + 0.06), LOBBY, zf - 0.35), (H.s * (TI + 0.06), LOBBY, zl)); H.poly("main_trim", [(TI + 0.01, LOBBY, zb), (TI + 0.01, LOBBY, zf - 0.35), (TI + 0.01, FL[1] + 1.25, zf - 0.35)], (-1, 0, 0)); H.poly("main_trim", [(TI + 0.015, LOBBY, zb), (TI + 0.015, LOBBY, zf - 0.35), (TI + 0.015, FL[1] + 1.25, zf - 0.35)], (1, 0, 0))     # guard round the way down
    ornament(K, (H.s * (TI + 0.06), FL[2], BAL_Z), (H.s * (TI + 0.06), FL[2], zb)); H.col(TI, TI + 0.12, FL[2] - 0.1, FL[2] + 1.1, BAL_Z, zb)
    H.col(x, TO, FOOT, 13.0, zi, zl); [H.col(TI - 0.1, TI + 0.1, lo, LOBBY - 0.3, a, b) for a, b, lo in ((-7.6, zl, FOOT),)]; H.col(TI - 0.02, TI + 0.12, LOBBY - 0.3, LOBBY + 1.2, zb, zl); H.col(TI - 0.1, TI + 0.1, CEIL + 0.2, 13.0, zb + 0.05, zl); H.col(TI - 0.1, TI + 0.1, FL[3] - 0.24, 13.0, zr - 0.05, zb + 0.05); H.col(TI, o0 - 0.1, FL[3], FL[3] + 1.1, zb, zb + 0.1); H.col(o0 - 0.15, o1, FL[0] - 0.2, FL[0] + 1.2, zb + 0.9, zb + 1.0)


# ------------------------------------------------------------------ entrance front
def seal(size=1024):
    """The university's emblem, simplified: green ring, lettered white band, half sun, open book, 1975."""
    im = Image.new("RGB", (size, size), "#e9e2d6"); d = ImageDraw.Draw(im); c = k = size / 2; ink = "#141815"
    for r, f in ((1.0, "#2f6b45"), (0.915, "#f6f4ee"), (0.70, "#8c2f33"), (0.675, "#f7f5ef")): d.ellipse([c - r * k, c - r * k, c + r * k, c + r * k], fill=f)
    f = ImageFont.truetype(FONTS["serif"], int(size * 0.122)); at = lambda a, r: (c + r * k * math.sin(math.radians(a)), c - r * k * math.cos(math.radians(a)))
    for s, mid, span, up in (("NEW ERA UNIVERSITY", 0, 226, True), ("PHILIPPINES", 180, 104, False)):
        W = [f.getlength(ch) for ch in s]; run = 0
        for ch, w in zip(s, W):
            a = mid + ((run + w / 2) / sum(W) - 0.5) * span * (1 if up else -1); run += w; t = Image.new("L", (size // 5, size // 5)); ImageDraw.Draw(t).text((size / 10, size / 10), ch, 255, font=f, anchor="mm", stroke_width=2)
            t = t.rotate(-a if up else 180 - a, Image.BICUBIC, True); x, y = at(a, 0.807); im.paste(ink, (int(x - t.width / 2), int(y - t.height / 2)), t)
    for a in (-122, 122): x, y = at(a, 0.807); d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=ink)
    g, b = "#e2b93b", c - 0.02 * k; d.pieslice([c - 0.27 * k, b - 0.27 * k, c + 0.27 * k, b + 0.27 * k], 180, 360, fill=g); q = lambda a, r, o: (c + r * k * math.sin(math.radians(a + o)), b - r * k * math.cos(math.radians(a + o)))
    for a in (-72, -36, 0, 36, 72): d.polygon([q(a, 0.31, -8), q(a, 0.31, 8), q(a, 0.55, 9), q(a, 0.55, -9)], fill=g)
    d.polygon([(c - 0.52 * k, b + 0.05 * k), (c + 0.52 * k, b + 0.05 * k), (c + 0.45 * k, b), (c - 0.45 * k, b)], fill=g); y = c + 0.27 * k
    for s in (-1, 1): d.polygon([(c, y + 0.05 * k), (c + s * 0.18 * k, y), (c + s * 0.42 * k, y + 0.04 * k), (c + s * 0.40 * k, y - 0.13 * k), (c + s * 0.18 * k, y - 0.17 * k), (c, y - 0.10 * k)], fill="#ffffff", outline="#4a4a4a", width=4); d.line([(c, y + 0.06 * k), (c + s * 0.18 * k, y + 0.015 * k), (c + s * 0.45 * k, y + 0.055 * k)], fill="#5a1d22", width=int(0.035 * k))
    d.text((c, c + 0.47 * k), "1975", "#23201f", font=ImageFont.truetype(FONTS["serif"], int(size * 0.115)), anchor="mm", stroke_width=1)
    return im


def words(K, s, x0, x1, y0, y1, z, mat, depth, spacing=1.0):
    """Raised letters that fill the rectangle x0..x1, y0..y1 exactly and stand `depth` out of the wall at z."""
    T = Kit(); T.tile = K.tile; T.group = "t"; text(T, s, 0, 0, 0, 1.0, mat, 1.0, 1.0, spacing=spacing); V, F, _, _ = T.parts["t", mat]; V = np.array(V); a, b = V.min(0), V.max(0)
    V = np.array([x0, y0, z]) + (V - a) / (b - a) * np.array([x1 - x0, y1 - y0, depth])
    for f in F: q = V[list(f)]; n = sum(np.cross(q[i] - q[0], q[i + 1] - q[0]) for i in range(1, len(q) - 1)); K.poly(mat, q, n)


def rim(K, mat, y, r, z0, z1, n=48):
    for i in range(n):
        t, u = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; K.poly(mat, [(r * math.cos(t), y + r * math.sin(t), z0), (r * math.cos(u), y + r * math.sin(u), z0), (r * math.cos(u), y + r * math.sin(u), z1), (r * math.cos(t), y + r * math.sin(t), z1)], (math.cos(t), math.sin(t), 0), smooth=True)


def parapet(K):
    """Beige panel with cream cornices between the towers, the seal, and the gallery with pointed windows below it."""
    K.group = "main"; Z = 1.42; F = Wall(K, 0, "Z"); a, b = -TI, TI; circle = lambda r, n=48: [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    F.quad("main_field", a, b, 12.80, 14.07, Z - 0.06); F.bar("main_trim", a, b, 12.39, 12.80, Z - 0.20, Z, "e"); F.bar("main_trim", a, b, 14.07, 14.49, Z - 0.22, Z, "e"); F.inside("main_trim", a, b, 13.0, 14.49, Z - 0.22)
    with fine(K): F.quad("main_ledge", a, b, 14.03, 14.07, Z - 0.056)
    y = 14.36; r = 1.60; A = [(r * math.cos(math.pi * i / 28), y + 0.10 + r * math.sin(math.pi * i / 28)) for i in range(29)]                      # the wall swells round the upper half of the seal
    for z, n in ((Z + 0.02, 1), (Z - 0.20, -1)): K.poly("main_trim", [(x, v, z) for x, v in A], (0, 0, n))
    for (x0, v0), (x1, v1) in zip(A, A[1:]): K.poly("main_trim", [(x0, v0, Z - 0.2), (x1, v1, Z - 0.2), (x1, v1, Z + 0.02), (x0, v0, Z + 0.02)], (x0 + x1, v0 + v1 - 2 * y, 0), smooth=True)
    look.define("main_seal", "image", image=picture("main_seal", seal()), roughness=0.45); C = circle(1.15)
    K.poly("main_trim", [(x, y + v, Z + 0.05) for x, v in circle(1.27)], (0, 0, 1)); rim(K, "main_trim", y, 1.27, Z - 0.06, Z + 0.05); K.poly("main_seal", [(x, y + v, Z + 0.17) for x, v in C], (0, 0, 1), [(0.5 + x / 2.3, 0.5 + v / 2.3) for x, v in C]); rim(K, "main_sign", y, 1.15, Z + 0.05, Z + 0.17)
    # gallery behind the sign: boarded ceiling, wall with twelve pointed windows
    G = Wall(K, -0.34, "Z"); G.quad("main_field", a, b, 10.0, 12.95); K.poly("main_soffit", [(a, 12.95, -0.34), (b, 12.95, -0.34), (b, 12.95, Z - 0.20), (a, 12.95, Z - 0.20)], (0, -1, 0)); F.inside("main_soffit", a, b, 12.39, 12.95, Z - 0.20)
    with fine(K):
        for i in range(21): x = -6.0 + 0.6 * i; K.box("main_joist", x - 0.05, x + 0.05, 12.78, 12.95, -0.34, Z - 0.20, "YzZ")
        for i in range(12):
            c = -5.6265 + 1.023 * i; hw, sp, ap, sl = 0.38, 11.72, 12.38, 10.95; arc = [(c - hw + 2 * hw * math.cos(math.pi * j / 15), sp + 2 * hw * math.sin(math.pi * j / 15)) for j in range(6)]; L = [(2 * c - x, v) for x, v in arc]
            G.poly("main_pane" if i in (2, 9) else "main_glass", [(c - hw, sl), (c + hw, sl)] + arc + L[::-1][1:], 0.012)
            for q in (arc, L):
                O = [(c + (x - c) * 1.18, sp + (v - sp) * 1.13) for x, v in q]
                for j in range(5): G.poly("main_trim", [q[j], O[j], O[j + 1], q[j + 1]], 0.05)
            for s in (-1, 1):
                G.bar("main_trim", min(c + s * hw, c + s * (hw + 0.07)), max(c + s * hw, c + s * (hw + 0.07)), sl, sp, 0.0, 0.05, "yY"); p = [(c - s * hw * (1 - t) + s * hw * 0.72 * t, sp - 0.05 + (ap - sp) * 0.72 * math.sin(t * math.pi / 2)) for t in (0, 0.33, 0.66, 1.0)]
                for (x0, v0), (x1, v1) in zip(p, p[1:]): G.poly("main_trim", [(x0, v0 - 0.013), (x1, v1 - 0.013), (x1, v1 + 0.013), (x0, v0 + 0.013)], 0.024 + 0.004 * s)
            G.bar("main_trim", c - hw, c + hw, 11.59, 11.63, 0.012, 0.04, "e"); G.quad("main_trim", c - 0.012, c + 0.012, sl, 11.59, 0.03)


def sign_box(K):
    """Projecting box with the raised copper letters; its ends are canted back to the towers."""
    K.group = "main"; P = [(-6.80, 1.76), (-6.21, 2.54), (6.21, 2.54), (6.80, 1.76)]; O = [(-6.88, 1.76), (-6.245, 2.61), (6.245, 2.61), (6.88, 1.76)]; y0, y1, y2, y3 = 8.38, 8.80, 9.99, 10.41; N = ((-0.78, 0, 0.6), (0, 0, 1), (0.78, 0, 0.6))
    for m, lo, hi, Q in (("main_field", y1, y2, P), ("main_trim", y0, y1, O), ("main_trim", y2, y3, O)):
        for (xa, za), (xb, zb), n in zip(Q, Q[1:], N): K.poly(m, [(xa, lo, za), (xb, lo, zb), (xb, hi, zb), (xa, hi, za)], n)
    for y, up in ((y1, 1), (y2, -1)):
        for (xa, za), (xb, zb), (ua, wa), (ub, wb) in zip(P, P[1:], O, O[1:]): K.poly("main_trim", [(xa, y, za), (xb, y, zb), (ub, y, wb), (ua, y, wa)], (0, up, 0))
    K.flat("main_trim", Polygon(O + [(TI, 1.76), (TI, 2.2), (-TI, 2.2), (-TI, 1.76)]), y3); Wall(K, 2.2, "Z").inside("main_trim", -TI, TI, 9.9, y3, 0.0); K.poly("soil", [(-TI, 10.12, -0.34), (TI, 10.12, -0.34), (TI, 10.12, 2.2), (-TI, 10.12, 2.2)], (0, 1, 0))
    for w, a, b in (("NEW", -5.41, -3.23), ("ERA", -2.74, -0.81), ("UNIVERSITY", -0.31, 5.36)): words(K, w, a, b, 8.98, 9.79, 2.54, "main_copper", 0.14, 0.97)
    with fine(K): K.box("main_strip", -5.6, 5.55, 8.80, 8.85, 2.56, 2.60, "yz")


FLARE = ((6.50, 0.0), (6.85, 0.035), (7.15, 0.11), (7.42, 0.23), (7.65, 0.38), (7.84, 0.55), (8.00, 0.76), (8.12, 1.0))     # height and opening of a column head


def tulips(K):
    """Six flared columns under the sign, the zigzag edge of the soffit and the gold light in the slot above the heads."""
    K.group = "main"; low, high = 8.12, 8.38; xs = [(i - 2.5) * SP for i in range(6)]; a = [(0.0, 0.17), (0.07, 0.26), (0.26, 0.26)]; b = [(0.0, 0.92), (0.33, 0.62), (0.80, 0.13)]        # half outline of shaft and head: groove, inner and outer edge of a rib

    def outline(t):
        r = [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(a, b)]; q = r + [(x, -z) for x, z in r[::-1]]; return q + [(-x, z) for x, z in q[::-1] if x > 1e-9]
    levels = [(LOBBY, 0.0), (5.6, 0.0), *FLARE]
    for x in xs:
        for (y0, t0), (y1, t1) in zip(levels, levels[1:]):
            A, B = outline(t0), outline(t1)
            for i in range(len(A)):
                j = (i + 1) % len(A); p, q, r, s = A[i], A[j], B[j], B[i]; n = np.cross((q[0] - p[0], 0, q[1] - p[1]), (s[0] - p[0], y1 - y0, s[1] - p[1])); n = n if n[0] * (p[0] + q[0]) + n[2] * (p[1] + q[1]) > 0 else -n
                K.poly("main_groove" if abs(p[0]) < 1e-6 or abs(q[0]) < 1e-6 else "main_column", [(x + p[0], y0, COL_Z + p[1]), (x + q[0], y0, COL_Z + q[1]), (x + r[0], y1, COL_Z + r[1]), (x + s[0], y1, COL_Z + s[1])], n)
        col(K, x - 0.30, x + 0.30, LOBBY - 0.2, 8.0, COL_Z - 0.30, COL_Z + 0.30)
    Z = [(-TI, COL_Z)] + [p for x in xs for p in ((x, COL_Z + 1.0), (x + SP / 2, COL_Z + 0.02))][:-1] + [(TI, COL_Z)]                       # peaks in front of the columns, valleys between them
    for (xa, za), (xb, zb) in zip(Z, Z[1:]):
        n = (-(zb - za), 0, xb - xa); K.poly("main_maroon", [(xa, low, za), (xb, low, zb), (xb, high, zb), (xa, high, za)], n); t0, t1 = (0.42, 1.0) if zb > za else (0.0, 0.58); P = lambda t: (xa + (xb - xa) * t + n[0] * 0.006, za + (zb - za) * t + n[2] * 0.006); (p, q), (r, s) = P(t0), P(t1)
        K.poly("main_gold", [(p, low + 0.05, q), (r, low + 0.05, s), (r, high - 0.05, s), (p, high - 0.05, q)], n)                   # light washes the slot near each peak
    K.flat("main_field", Polygon(Z + [(TI, 1.76), (6.86, 1.76), (6.22, 2.58), (-6.22, 2.58), (-6.86, 1.76), (-TI, 1.76)]), high, -1); K.flat("main_field", Polygon(Z + [(TI, 0.13), (-TI, 0.13)]), low, -1); K.poly("main_field", [(-TI, low, 0.13), (TI, low, 0.13), (TI, CEIL, 0.13), (-TI, CEIL, 0.13)], (0, 0, -1))


def gate_leaf(K, x0, z0, x1, z1, y=LOBBY + 0.03, h=3.15):
    """One leaf of the ornamental gates: close bars, six bands of rings and a frieze of scrolls."""
    L = math.hypot(x1 - x0, z1 - z0); ux, uz = (x1 - x0) / L, (z1 - z0) / L; nx, nz = -uz, ux; g = "main_gate"; P = lambda t, v, o=0.0: (x0 + ux * t + nx * o, y + v, z0 + uz * t + nz * o)
    def both(pts, o):
        for s in (1, -1): K.poly(g, [P(t, v, o * s) for t, v in pts], (nx * s, 0, nz * s))
    with fine(K):
        for t in (0.02, L - 0.02): K.tube(g, P(t, 0), P(t, h), 0.02, 4)
        for v in (0.06, h - 0.29, h): K.tube(g, P(0, v), P(L, v), 0.016, 4)
        n = max(4, round(L / 0.085)); m = max(2, round(L / 0.19)); w = h - 0.145
        for i in range(1, n):
            t = L * i / n; both([(t - 0.008, 0.06), (t + 0.008, 0.06), (t + 0.008, h - 0.29), (t - 0.008, h - 0.29)], 0.014)
            for e in (-1, 1): K.poly(g, [P(t + 0.008 * e, 0.06, -0.014), P(t + 0.008 * e, 0.06, 0.014), P(t + 0.008 * e, h - 0.29, 0.014), P(t + 0.008 * e, h - 0.29, -0.014)], (ux * e, 0, uz * e))
        for k in range(6):
            v = 0.30 + k * 0.445
            for o in (-0.055, 0.055): both([(0.02, v + o - 0.007), (L - 0.02, v + o - 0.007), (L - 0.02, v + o + 0.007), (0.02, v + o + 0.007)], 0.017)
            for i in range(n): t = L * (i + 0.5) / n; both([(t - 0.028, v), (t, v - 0.045), (t + 0.028, v), (t, v + 0.045)], 0.020)
        for i in range(m):
            for a0, r, o in ((200, 0.085, -1), (20, 0.085, 1), (80, 0.045, 0)):
                c = L * (i + 0.5) / m + 0.03 * o; pts = [(c + r * math.cos(math.radians(a0 + 52 * j)), w + 0.035 * o + r * math.sin(math.radians(a0 + 52 * j))) for j in range(6)]
                for (t0, v0), (t1, v1) in zip(pts, pts[1:]): d = math.hypot(t1 - t0, v1 - v0) / 0.008; ox, oy = -(v1 - v0) / d, (t1 - t0) / d; both([(t0 - ox, v0 - oy), (t1 - ox, v1 - oy), (t1 + ox, v1 + oy), (t0 + ox, v0 + oy)], 0.007)


def gates(K):
    xs = [(i - 2.5) * SP for i in range(6)]; stop = lambda a, b: col(K, a, b, LOBBY, LOBBY + 3.2, COL_Z - 0.05, COL_Z + 0.05)
    for i in range(5):
        a, b = xs[i] + 0.27, xs[i + 1] - 0.27; m = (a + b) / 2
        if i in OPEN_SPANS: [gate_leaf(K, x, COL_Z + 0.25, x, COL_Z + 0.25 - (b - a) / 2) for x in (a + 0.02, b - 0.02)]
        else: gate_leaf(K, a, COL_Z, m - 0.006, COL_Z); gate_leaf(K, m + 0.006, COL_Z, b, COL_Z); stop(a, b)
    for s in (-1, 1): a, b = sorted((s * (xs[5] + 0.27), s * TI)); gate_leaf(K, a, COL_Z, b, COL_Z); stop(a, b)


# ------------------------------------------------------------------ steps, terrace and planters
def steps(K):
    K.group = "main"; W = 6.20

    def run(z, y, n, t, r, nose="main_step", W=W):
        for i in range(n):
            q = y - (i + 1) * r; w = z + i * t; K.poly("main_riser", [(-W, q, w), (W, q, w), (W, q + r, w), (-W, q + r, w)], (0, 0, 1))
            with fine(K):
                for j in range(int(2 * W / 0.6) + 1):
                    x = -W + 0.3 * (i % 2) + 0.6 * j + 0.02
                    if x < W - 0.01: K.poly("main_joint", [(x, q, w + 0.003), (x + 0.007, q, w + 0.003), (x + 0.007, q + r, w + 0.003), (x, q + r, w + 0.003)], (0, 0, 1)); K.poly("main_joint", [(x, q + 0.003, w), (x + 0.007, q + 0.003, w), (x + 0.007, q + 0.003, w + t - 0.055), (x, q + 0.003, w + t - 0.055)], (0, 1, 0)) if i < n - 1 else None
            if i < n - 1: K.poly("main_step", [(-W, q, w), (W, q, w), (W, q, w + t - 0.055), (-W, q, w + t - 0.055)], (0, 1, 0)); K.poly(nose, [(-W, q, w + t - 0.055), (W, q, w + t - 0.055), (W, q, w + t), (-W, q, w + t)], (0, 1, 0))
    run(10.95, BAND, 4, (11.80 - 10.95) / 3, (BAND - WALK) / 4); run(8.90, TERRACE, 4, 0.30, (TERRACE - BAND) / 4); run(1.76, LOBBY, 3, 0.32, (LOBBY - TERRACE) / 3, "main_band", TI); K.poly("main_band", [(-W, BAND, 9.80), (W, BAND, 9.80), (W, BAND, 10.95), (-W, BAND, 10.95)], (0, 1, 0))
    # terrace: cream tiles framed by washed-concrete bands, a diamond in the middle
    z0, z1, c = 2.40, 8.90, (0.05, 5.55); dia = lambda r: Polygon([(c[0] - r, c[1]), (c[0], c[1] - r), (c[0] + r, c[1]), (c[0], c[1] + r)])
    tile = rect(-2.82, z0 + 0.12, 2.92, z1 - 0.32).difference(dia(2.62).difference(dia(2.32))).difference(dia(1.06).difference(dia(0.76))).union(unary_union([rect(a, p, b, q) for a, b in ((-5.90, -3.37), (3.47, 5.95)) for p, q in ((z0 + 0.12, 5.40), (5.62, z1 - 0.32))]))
    mid = rect(-3, 0, 3.2, 20); K.flat("main_tile", tile.intersection(mid), TERRACE); K.flat("main_tile_b", tile.difference(mid), TERRACE); K.flat("main_tileband", rect(-W, z0, W, z1).difference(tile), TERRACE)
    for za, ya, zb, yb in ((11.86, WALK, 10.93, BAND), (9.86, BAND, 8.88, TERRACE), (2.46, TERRACE, 1.74, LOBBY)): ramp(K, (-W, ya, za), (W, ya, za), (W, yb, zb), (-W, yb, zb))
    deck(K, rect(-W, 9.80, W, 11.0), BAND); deck(K, rect(-W, 2.40, W, 8.95), TERRACE); deck(K, rect(-W, 11.75, W, 12.2), WALK)
    for s in (-1, 1): side_stairs(K, Half(K, s), W); Half(K, s).poly("main_step", [(TI, 1.6, 1.76), (TI, 1.6, 2.40), (TI, TERRACE, 2.40), (TI, LOBBY, 1.76)], (1, 0, 0)); K.flat("main_tileband", Half(K, s).area(TI, 1.76, W, 2.40), TERRACE)
    z = 9.62                                                                     # green name plate on two posts in the east planter
    for x in (6.94, 7.37): K.tube("main_black", (x, 2.6, z), (x, 3.76, z), 0.028, 6)
    K.box("main_sign", 6.68, 7.76, 3.44, 3.77, z + 0.03, z + 0.06)
    with fine(K): words(K, "MAIN BUILDING", 6.78, 7.66, 3.54, 3.67, z + 0.06, "main_white", 0.008, 1.05)


WAY = (-2.12, 2.12, -2.55)                              # x of both walls and floor of the way under the upper road
POSTS = (-5.16, -3.10, -1.02, 1.07, 3.17, 5.26)         # front of the first-floor lobby: posts of the evacuation plan at z 0.97, and the three steps across its whole width just inside
RISE = (0.48, 0.215, -0.05)
HALL_TOP = 2.12                                         # ceiling of the entrance hall; the lobby's floor lies 0.28 m higher


def tubes(K, x, y, z, along="z", l=1.2):
    """Ceiling fitting with two bare tubes. y: ceiling."""
    def bar(m, a, b, y0, y1, w0, w1, skip=""): K.box(m, *((w0, w1, y0, y1, a, b) if along == "z" else (a, b, y0, y1, w0, w1)), skip)
    c, o = (z, x) if along == "z" else (x, z)
    with entrance(K, True):
        bar("main_white", c - l / 2 - 0.03, c + l / 2 + 0.03, y - 0.05, y, o - 0.09, o + 0.09, "Y")
        for q in (o - 0.05, o + 0.05): bar("entrance_tube", c - l / 2, c + l / 2, y - 0.085, y - 0.055, q - 0.016, q + 0.016)


def under_terrace(K):
    """Open space under the terrace, from one side stair to the other, where visitors and students enter. That students queue here with their bags is seen in bar2025.jpg, that it is open to the front, to the side and into the
    building the client confirmed (December 2026). ESTIMATE: no photograph shows the place itself, so paint, tiles, lamps, the width of the entrance and its steps are plain guesses in the colours of the building."""
    K.group = "main"; W, X, S, zs = 6.20, 6.45, 1.62, 8.60; m = "entr_white"; x0, x1 = WAY[:2]
    K.box("main_slab", -X, X, FOOT, -1.49, TZ, 9.80, "zZyY"); deck(K, rect(-X - 0.2, TZ - 0.1, X + 0.2, 9.85), -1.5)
    for x in (-6.33, 6.33):
        K.box(m, x - 0.17, x + 0.17, 1.14, 1.67, TZ, 9.80, "zZ"); [K.box("main_pil", x - 0.165, x + 0.165, -1.49, 1.14, a, b, "yY" + c) for a, b, c in ((9.30, 9.80, "Z"), (5.43, 5.77, ""), (TZ, TZ + 0.34, "z"))]; [col(K, x - 0.17, x + 0.17, FOOT, 1.6, a, b) for a, b in ((9.30, 9.80), (5.43, 5.77), (TZ, TZ + 0.34))]
    F, B = Wall(K, TZ, "Z"), Wall(K, 9.80, "z")
    with entrance(K):
        K.flat("entr_floor", rect(-X, TZ, X, 9.80), -1.49); K.flat(m, rect(-W, TZ, W, zs), S, -1); K.poly(m, [(-W, S, zs), (W, S, zs), (W, 0.72, 9.80), (-W, 0.72, 9.80)], (0, -1, -1))
        for s in (-1, 1): F.quad("entr_wall", *sorted((s * TI, s * (TI - 0.10))), -1.5, 1.70)
        for a, b in ((-X, x0), (x1, X)): B.quad("entr_wall", -b, -a, -1.5, BAND)
        B.quad("entr_wall", x0, x1, 0.72, BAND)
        for x in (-2.1, 2.1): K.box("entr_wall", x - 0.17, x + 0.17, -1.49, 1.12, 5.43, 5.77, "yY"); K.box(m, x - 0.14, x + 0.14, 1.14, S, TZ, 9.18, "zY"); col(K, x - 0.17, x + 0.17, FOOT, 1.6, 5.43, 5.77)
        K.box(m, -6.16, 6.16, 1.12, S, 5.45, 5.75, "xXY"); [K.box(m, -6.16, 6.16, 1.27, S, z - 0.11, z + 0.11, "xXY") for z in (3.65, 7.45)]
    with entrance(K, True):
        for a, b in ((-X, x0), (x1, X)): B.bar("entr_skirt", -b, -a, -1.49, -1.35, 0.0, 0.015, "ey")
        for x in (-2.1, 2.1): K.box("entr_skirt", x - 0.182, x + 0.182, -1.49, -1.35, 5.418, 5.782, "y")
    for x in (-4.2, 0.0, 4.2): [tubes(K, x, S, z) for z in (2.75, 4.55, 6.60)]
    col(K, -X, x0, FOOT, 1.0, 9.80, 10.1); col(K, x1, X, FOOT, 1.0, 9.80, 10.1); col(K, x0, x1, 0.75, 1.0, 9.80, 10.1)


def underpass(K):
    """Way from the opening between the lower stairs, under the upper road and the front steps, to the space under the terrace: as wide as the opening, which bar2025.jpg shows with a queue of students walking in.
    ESTIMATE: everything north of z 21.4 (length, floor, seven low steps, paint, lamps); it joins the measured levels of the road, the steps and the passage. Head room 2.2 m or more."""
    x0, x1, y = WAY; zs, n, t, za = 21.42, 7, 0.32, 11.72; r = (-1.5 - y) / n; zt = za - t * (n - 1); top = [(zs, -0.25), (11.9, -0.25), (10.75, 0.72), (9.80, 0.72)]
    K.group = "main"
    with entrance(K):
        for x, s in ((x0, 1), (x1, -1)):
            for (a, ya), (b, yb) in zip(top, top[1:]): K.poly("entr_wall", [(x, y - 0.02, a), (x, y - 0.02, b), (x, yb, b), (x, ya, a)], (s, 0, 0))
        for (a, ya), (b, yb) in zip(top, top[1:]): K.poly("entr_white", [(x0, ya, a), (x1, ya, a), (x1, yb, b), (x0, yb, b)], (0, -1, 0))
        K.flat("entr_floor", rect(x0, za, x1, zs), y)
        for i in range(n):
            z = za - t * i; q = y + (i + 1) * r; K.poly("entr_step", [(x0, q - r, z), (x1, q - r, z), (x1, q, z), (x0, q, z)], (0, 0, 1))
            if i < n - 1: K.poly("entr_step", [(x0, q, z - t), (x1, q, z - t), (x1, q, z), (x0, q, z)], (0, 1, 0))
    with entrance(K, True):
        for i in range(n): z = za - t * i; q = y + (i + 1) * r; K.box("main_nosing", x0, x1, q, q + 0.003, z - 0.045, z, "yxX")
        for x, s in ((x0, 1), (x1, -1)):
            K.box("entr_skirt", *sorted((x, x + s * 0.015)), y, y + 0.14, za + 0.05, zs, "y"); e = x + s * 0.015; K.poly("entr_skirt", [(e, y, za + 0.05), (e, -1.5, zt), (e, -1.36, zt), (e, y + 0.32, za), (e, y + 0.14, za + 0.05)], (s, 0, 0))
    for z in (17.4, 13.4): tubes(K, 0.0, -0.25, z)
    tubes(K, 0.0, 0.72, 10.25, "x")
    for x, s in ((x0, 1), (x1, -1)): col(K, *sorted((x, x - s * 0.2)), y - 0.2, 0.0, 9.85, zs + 0.02)
    porch_wall(K, zs)
    deck(K, rect(x0 - 0.1, za + 0.05, x1 + 0.1, zs + 0.15), y); ramp(K, (x0 - 0.1, y, za + 0.05), (x1 + 0.1, y, za + 0.05), (x1 + 0.1, -1.5, zt), (x0 - 0.1, -1.5, zt))


def guard_post(K):
    """Where the guard sits: a bare table and a chair. ESTIMATE: a guard at the entrance is the client's word, no picture shows the place."""
    K.group = "main"; y = -1.5; a, b, z0, z1 = 1.20, 1.88, 3.10, 4.80; t = y + 0.75
    with entrance(K, True):
        K.box("main_bench", a, b, t - 0.04, t, z0, z1); [K.box("main_white", x - 0.02, x + 0.02, y, t - 0.04, z - 0.02, z + 0.02, "yY") for x in (a + 0.06, b - 0.06) for z in (z0 + 0.06, z1 - 0.06)]; [K.box("main_white", x - 0.012, x + 0.012, t - 0.09, t - 0.04, z0 + 0.08, z1 - 0.08, "Y") for x in (a + 0.06, b - 0.06)]
        x, z = 2.72, 4.55; K.box("main_navy", x - 0.21, x + 0.21, y + 0.43, y + 0.47, z - 0.21, z + 0.21); K.box("main_navy", x + 0.19, x + 0.22, y + 0.60, y + 0.90, z - 0.20, z + 0.20)     # chair, looks west over the table
        for i in (-1, 1): K.tube("main_black", (x - 0.19, y, z + i * 0.19), (x - 0.19, y + 0.43, z + i * 0.19), 0.011, 6); K.tube("main_black", (x + 0.21, y, z + i * 0.19), (x + 0.21, y + 0.88, z + i * 0.19), 0.011, 6)
    col(K, a, b, y - 0.1, y + 0.9, z0, z1); col(K, 2.50, 2.95, y - 0.1, y + 0.9, 4.33, 4.77)


def entrance_hall(K):
    """Lobby of the first floor, after the posted evacuation plan: one room between two stairs, closed towards them, open over its full width to the corridor with one post, six posts at the front and three steps across the whole
    width just inside. The plan also draws gates between the front posts; whether they are on this floor or on the one above is not known, so there are none. Height of the steps INFERRED (three times 0.18 m between the space
    under the terrace and this floor). That one enters the building here is a student's word; no photograph shows the room, so paint, tiles and lamps are plain and nothing hangs on the walls (ESTIMATE)."""
    K.group = "main"; y, t, zc = FL[0], HALL_TOP, -7.60; X = TI - 0.10; m = "entr_wall"; z0 = RISE[-1]; r = (y + 1.5) / 3
    sides = [(s, Wall(K, s * X, "x" if s > 0 else "X")) for s in (-1, 1)]                    # u of a side wall is s * z
    with entrance(K):
        K.flat("entr_floor", rect(-TI - 0.02, zc, TI + 0.02, z0), y); K.flat("entr_floor", rect(-X, RISE[0], X, TZ), -1.49); K.flat("entr_white", rect(-X, zc, X, TZ), t, -1); Wall(K, TZ, "z").quad("entr_white", -X, X, 1.60, t)
        for a, b in ((-3.05, -2.75), (0.82, 1.12)): K.box("entr_white", -X, X, t - 0.26, t, a, b, "xXY")
        for s, S in sides: S.quad(m, *sorted((s * zc, s * z0)), y, t); S.quad(m, *sorted((s * z0, s * TZ)), -1.5, t)                  # closed towards the stairs
        for s, S in sides: K.poly(m, [(s * X, y, zc), (s * TI, y, zc), (s * TI, TOPS[0], zc), (s * X, TOPS[0], zc)], (0, 0, -1))
        for x, z, lo, hi in [(x, 0.97, -1.5, t - 0.26) for x in POSTS] + [(-2.20, -6.85, y, t)]: K.box(m, x - 0.19, x + 0.19, lo, hi, z - 0.19, z + 0.19, "yY"); col(K, x - 0.19, x + 0.19, lo - 0.1, hi, z - 0.19, z + 0.19)
        for i, z in enumerate(RISE):
            v = -1.5 + i * r; K.poly("entr_step", [(-X, v, z), (X, v, z), (X, v + r, z), (-X, v + r, z)], (0, 0, 1))
            if i < 2: K.poly("entr_step", [(-X, v + r, RISE[i + 1]), (X, v + r, RISE[i + 1]), (X, v + r, z), (-X, v + r, z)], (0, 1, 0))
    for s in (-1, 1): col(K, *sorted((s * X, s * TI)), FOOT, t, -2.05, TZ + 0.02)
    with entrance(K, True):
        for i, z in enumerate(RISE): K.box("main_nosing", -X, X, -1.5 + (i + 1) * r, -1.5 + (i + 1) * r + 0.003, z - 0.045, z, "yxX")
        for s, S in sides:
            S.bar("entr_skirt", *sorted((s * zc, s * z0)), y, y + 0.14, 0.0, 0.015, "ey"); S.bar("entr_skirt", *sorted((s * RISE[0], s * TZ)), -1.49, -1.35, 0.0, 0.015, "ey"); extinguisher(S, s * -6.3, y, 0.0)
        for x, z, lo in [(x, 0.97, -1.49) for x in POSTS] + [(-2.20, -6.85, y)]: K.box("entr_skirt", x - 0.202, x + 0.202, lo, lo + 0.14, z - 0.202, z + 0.202, "y")
    for x in (-4.2, -1.4, 1.4, 4.2): tubes(K, x, TOPS[0], -8.9, "x")
    for x in (-4.6, 0.0, 4.6): [tubes(K, x, t, z) for z in (-1.2, -4.6)]
    deck(K, rect(-TI - 0.1, zc - 0.1, TI + 0.1, z0), y); deck(K, rect(-TI, RISE[0], TI, TZ), -1.5); ramp(K, (-TI, -1.5, RISE[0] + 0.10), (TI, -1.5, RISE[0] + 0.10), (TI, y, z0), (-TI, y, z0))


def side_stairs(K, H, W):
    """Cheek wall, the narrow stairs down behind the parapet, and the red planter that hangs over them."""
    c, m = 6.45, "main_trim"; quad = lambda mat, a, b, y0, y1, z0, z1, n: H.poly(mat, [(a, y0, z0), (b, y0, z0 if a != b else z1), (b, y1, z1), (a, y1, z1 if a != b else z0)], n)
    for x, n in ((W, -1), (c, 1)): H.poly(m, [(x, FOOT, 10.95), (x, FOOT, 11.70), (x, 1.00, 11.70), (x, 1.95, 10.95)], (n, 0, 0))
    quad(m, W, c, 1.00, 1.95, 11.70, 10.95, (0, 1, 0.8)); quad(m, W, c, FOOT, 1.00, 11.70, 11.70, (0, 0, 1)); quad(m, W, c, FOOT, 1.95, 10.95, 10.95, (0, 0, -1)); quad("main_riser", W, W, FOOT, WALK + (BAND - WALK) / 4, 11.70, 11.80, (1, 0, 0)); H.col(W, c, FOOT, 1.95, 10.95, 11.72)
    b, z0, z1, n = 9.5, 9.80, 10.95, 14; r = (BAND + 1.5) / n; t = (b - c) / (n - 1); quad("main_band", W, c, BAND, BAND, z0, z1, (0, 1, 0))
    for i in range(n):
        x, y = c + i * t, BAND - (i + 1) * r; quad("main_riser", x, x, y, y + r, z0, z1, (1, 0, 0))
        if i < n - 1: quad("main_step", x, x + t, y, y, z0, z1, (0, 1, 0)); quad("main_plinth", x, x + t, FOOT, y, z0, z0, (0, 0, -1)); quad("main_plinth", x, x + t, FOOT, y, z1, z1, (0, 0, 1))
    ramp(K, *((H.s * x, BAND, z) for x, z in ((W, z0), (W, z1), (c, z1), (c, z0)))); ramp(K, *((H.s * x, y, z) for x, y, z in ((c, BAND, z0), (c, BAND, z1), (b, -1.5, z1), (b, -1.5, z0))))
    with fine(K):                                                                # blue rails over a cream grille
        for z in (z0 + 0.06, z1 - 0.06):
            H.tube("main_blue", (c - 0.1, BAND + 0.92, z), (c + 0.15, BAND + 0.92, z), 0.032, 6); H.tube("main_blue", (c + 0.15, BAND + 0.92, z), (b + 0.1, -0.58, z), 0.032, 6); H.tube("main_blue", (c + 0.15, BAND + 0.60, z), (b + 0.1, -0.90, z), 0.026, 6)
            for i in range(0, n + 1, 2):
                x, y = c + i * t, BAND - i * r; H.tube(m, (x, y, z), (x, y + 0.60, z), 0.012, 4)
                for q in (-0.09, 0.09): H.tube(m, (x + q, y, z), (x + q, y + 0.40, z), 0.008, 3); H.tube(m, (x + q, y + 0.40, z), (x, y + 0.52, z), 0.008, 3)
            for x, y in ((c - 0.1, BAND), (b + 0.1, -1.5)): H.tube("main_blue", (x, y, z), (x, y + 0.92, z), 0.03, 6)
    H.col(c, b, FOOT, BAND + 0.9, z0 - 0.05, z0 + 0.02)
    H.col(c, b, FOOT, BAND + 0.9, z1 - 0.02, z1 + 0.05)
    p0, p1, w0, w1 = W, 8.00, 2.40, 9.75; red = "main_redpaint"; H.box(red, p0, p1, 1.66, 2.42, w0, w1, "Yx"); quad(red, p0, p0, TERRACE, 2.42, w0, 8.90, (-1, 0, 0)); quad(red, p0, p0, BAND + 0.15, 2.42, 8.90, w1, (-1, 0, 0))
    for u0, u1, v0, v1 in ((p0 - 0.03, p1 + 0.05, w1 - 0.16, w1 + 0.05), (p0 - 0.03, p1 + 0.05, w0, w0 + 0.16), (p0 - 0.03, p0 + 0.16, w0 + 0.16, w1 - 0.16), (p1 - 0.16, p1 + 0.05, w0 + 0.16, w1 - 0.16)): H.box(m, u0, u1, 2.42, 2.73, v0, v1)
    K.flat("soil", H.area(p0 + 0.1, w0 + 0.1, p1 - 0.1, w1 - 0.1), 2.56); H.box("main_plinth", 7.5, 7.95, FOOT, 1.66, 2.4, 2.9, "yY"); H.col(7.5, 7.95, FOOT, 1.66, 2.4, 2.9)
    H.col(p0, p1, 1.4, 2.75, w0, w1); H.col(W, W + 0.15, 1.5, LOBBY + 1.2, TZ, w0 + 0.02)          # and the slot between the planter and the tower
    with fine(K):
        for z in (3.9, 5.65, 7.40, 9.12): H.box("main_black", p0 - 0.02, p0, 2.02, 2.17, z - 0.16, z + 0.16, "X"); quad("main_paper", p0 - 0.024, p0 - 0.024, 2.045, 2.145, z - 0.13, z + 0.13, (-1, 0, 0))       # step lights


# ------------------------------------------------------------------ lobby
def arch(a, b, f, s, p, o=0.0, R=0.32, seg=4):
    """Outline of a lobby opening from its left foot over the ridge to the right foot: straight jamb, round shoulder, straight slope. s: height where jamb and slope would meet, p: ridge, o: distance inside the outline."""
    m = (a + b) / 2; T = math.atan2(p - s, m - a); k = R / math.tan((math.pi / 2 + T) / 2); cx, cy = a + R, s - k; r = R - o; q = [(a + o, f)] + [(cx - r * math.cos(w), cy + r * math.sin(w)) for w in ((math.pi / 2 - T) * i / seg for i in range(seg + 1))]
    return q + [(m, p - o / math.cos(T))] + [(a + b - x, y) for x, y in reversed(q)]


def openings(F, mat, u0, u1, v0, v1, holes, back=0.30):
    """Wall with arched holes (a, b, foot, shoulder, ridge), closed on both sides. Each hole has a white band on the wall and a reveal that goes back in three steps, as in 2018_lobby_court_arches.jpg."""
    K = F.k; flip = (-F.n[0], 0, -F.n[1]); w = "main_archwhite"; E = 0.07
    for d, o in ((0.0, 0.0), (-back, 2 * E)):
        def face(q): F.poly(mat, q) if d == 0 else K.poly(mat, [F.p(u, v, d) for u, v in q], flip)
        x = u0
        for a, b, f, s, p in holes:
            face([(x, v0), (a + o, v0), (a + o, v1), (x, v1)]); P = arch(a, b, f, s, p, o); x = b - o
            if f > v0 + 1e-4: face([(a + o, v0), (b - o, v0), (b - o, f), (a + o, f)])
            for (xa, ya), (xb, yb) in zip(P, P[1:]):
                if xb - xa > 1e-5: face([(xa, ya), (xb, yb), (xb, v1), (xa, v1)])
        face([(x, v0), (u1, v0), (u1, v1), (x, v1)])
    for a, b, f, s, p in holes:
        for i in range(3):
            P = arch(a, b, f, s, p, i * E); d0, d1 = -back * i / 3, -back * (i + 1) / 3
            for (xa, ya), (xb, yb) in zip(P, P[1:]): K.poly(w, [F.p(xa, ya, d0), F.p(xb, yb, d0), F.p(xb, yb, d1), F.p(xa, ya, d1)], (F.u[0] * (yb - ya), xa - xb, F.u[1] * (yb - ya)))
            if i < 2:
                Q = arch(a, b, f, s, p, (i + 1) * E); [F.poly(w, [p0, p1, q1, q0], d1) for p0, p1, q0, q1 in zip(P, P[1:], Q, Q[1:])]
        with fine(K):
            P, Q = arch(a, b, f, s, p), arch(a, b, f, s, p, -0.12)
            for p0, p1, q0, q1 in zip(P, P[1:], Q, Q[1:]): F.poly(w, [p0, p1, q1, q0], 0.03); K.poly(w, [F.p(*q0, 0.0), F.p(*q1, 0.0), F.p(*q1, 0.03), F.p(*q0, 0.03)], (F.u[0] * (q0[1] - q1[1]), q1[0] - q0[0], F.u[1] * (q0[1] - q1[1])))


def spot(K, x, y, z, r=0.055): K.poly("main_white", [(x + r * 1.7 * math.cos(math.pi * i / 4), y - 0.006, z + r * 1.7 * math.sin(math.pi * i / 4)) for i in range(8)], (0, -1, 0)); K.poly("main_spot", [(x + r * math.cos(math.pi * i / 4), y - 0.010, z + r * math.sin(math.pi * i / 4)) for i in range(8)], (0, -1, 0))


BAL_Z = -6.18                                           # front edge of the balcony along the rear wall of the lobby
PIERS_L = (-6.14, -2.265, 2.265, 6.14)                  # flat pilasters of the rear wall


def lobby(K):
    """Hall behind the tulip columns: rear wall with five openings on two floors, balcony in front of the upper ones, stairs standing free on both sides, floor of polished marble."""
    K.group = "main"; zr, zc = -7.30, -7.60; m, yb, yt = "main_peach", FL[2] - 0.35, FL[2]; X = TO - 0.06; K.flat("main_marblefloor", rect(-TI, zc, TI, 1.76), LOBBY); deck(K, rect(-TI, zc, TI, 1.8), LOBBY); F = Wall(K, zr, "Z")
    with fine(K):
        for x in (-3.2, 3.2): K.flat("main_marblestrip", rect(x - 0.17, -7.3, x + 0.17, 0.75), LOBBY + 0.003)
        for z in (-6.0, -2.9): [K.flat("main_marblestrip", rect(a, z - 0.17, b, z + 0.17), LOBBY + 0.003) for a, b in ((-TI, -3.37), (-3.03, 3.03), (3.37, TI))]
    side = (6.55, 9.27); mid = (2.76, 5.64); L = [(-side[1], -side[0]), (-mid[1], -mid[0]), (-1.75, 1.75), mid, side]
    openings(F, m, -X, X, LOBBY, yb, [(a, b, LOBBY, 4.24 if a != -1.75 else 4.28, 4.66 if a != -1.75 else 4.74) for a, b in L])
    openings(F, m, -X, X, yt, CEIL, [(a, b, yt, 7.98, 8.22) if a != -1.75 else (-1.90, 1.90, yt, 8.00, 8.30) for a, b in L]); [F.quad(m, *q, CEIL, FL[3] - 0.35) for q in ((-X, -TI), (TI, X))]
    J = [v for a, b in L for v in (a, b)]
    for i, (a, b) in enumerate(zip([-TO] + J[1::2], J[::2] + [TO])): q = 0.15 if i in (2, 3) else 0.0; F.stop(a, b, LOBBY, yb, -0.30, 0.0); F.stop(a + (q if i == 3 else 0), b - (q if i == 2 else 0), yt, CEIL, -0.30, 0.0)
    for x in PIERS_L: F.bar("main_pil", x - 0.27, x + 0.27, LOBBY, yb, 0.0, 0.07, "yY"); F.bar("main_pil", x - 0.27, x + 0.27, yt, CEIL, 0.0, 0.07, "yY")
    with fine(K):
        for a, b in zip((-X,) + tuple(x + 0.27 for x in PIERS_L), tuple(x - 0.27 for x in PIERS_L) + (X,)): F.bar("main_joint", a, b, 5.075, 5.105, 0.0, 0.004, "e")
    # balcony: cream edge (repainted since 2019, when it was dark red), soffit with a round lamp over each side opening
    K.box("main_trim", -TI, TI, yb, yt, zc, BAL_Z, "xXzyY"); K.flat("main_floor", rect(-TI, zc, TI, BAL_Z), yt); K.flat("main_ceiling", rect(-TI, zr, TI, BAL_Z), yb, -1); deck(K, rect(-TI, zc - 0.05, TI, BAL_Z), yt); ornament(K, (-TI, yt, BAL_Z - 0.06), (TI, yt, BAL_Z - 0.06)); col(K, -TI, TI, yt - 0.1, yt + 1.1, BAL_Z - 0.12, BAL_Z)
    with fine(K): [K.cyl("main_white", (x, (zr + BAL_Z) / 2), 0.16, yb - 0.07, yb, 14) for x in (-4.6, 0.0, 4.6)]
    # ceiling: dark boards between cream ribs, two long lit coves on each side
    K.poly("main_soffit", [(-4.25, CEIL, 0.13), (4.25, CEIL, 0.13), (4.25, CEIL, zr), (-4.25, CEIL, zr)], (0, -1, 0))
    for s in (-1, 1):
        H = Half(K, s); H.poly("main_ceiling", [(4.25, CEIL, 0.13), (TI, CEIL, 0.13), (TI, CEIL, zr), (4.25, CEIL, zr)], (0, -1, 0))
        with fine(K):
            H.box("main_ceiling", 4.20, 4.32, CEIL - 0.12, CEIL, zr, 0.13, "YzZ")
            for x0, x1 in ((4.50, 4.78), (5.20, 5.48)): H.box("main_cove", x0, x1, CEIL - 0.02, CEIL, -7.0, -2.5, "Y"); [H.box("main_soffit", q, q + 0.05, CEIL - 0.10, CEIL, -7.05, -2.45, "Y") for q in (x0 - 0.05, x1)]
            for z in (-2.6, -3.75, -4.9, -6.0, -7.05): spot(K, s * 4.99, CEIL, z)
    with fine(K):
        for z in (-0.5, -1.5, -2.62, -3.83, -4.90, -6.37): K.box("main_joist", -4.2, 4.2, CEIL - 0.16, CEIL, z - 0.06, z + 0.06, "YxX")
        for z, xs in ((-1.0, (0, 2.05)), (-2.1, (0.55, 2.69)), (-3.2, (0, 2.1, 3.2)), (-4.35, (0.55, 2.69)), (-5.15, (0, 2.1, 3.2)), (-5.8, (1.08, 3.2)), (-6.75, (0.5, 2.7))): [spot(K, x, CEIL, z) for x in {q * v for v in xs for q in (-1, 1)}]
    cross_corridor(K, zc)


def cross_corridor(K, zc):
    """Passage behind the lobby that joins the galleries of both wings on all four floors.
    On the first floor one ceiling runs on to the first beam on both sides and into the recess of the lift, a little under that of the galleries: where the two met in the open there was a seam."""
    K.group = "main"; B = Wall(K, zc, "z"); m = "main_inner"
    for l, (y, top) in enumerate(zip(FL, TOPS)):
        ze = -10.30 if l else N_FRONT; F = Wall(K, ze, "Z")          # on the first floor one straight wall from the lift to the far end, as on the evacuation plan
        K.flat("main_floor" if l else "main_green", rect(-TO, ze, TO, zc).union(rect(-TO, ze, -TI, -7.5)).union(rect(TI, ze, TO, -7.5)), y); K.flat("main_ceiling", rect(-TO, ze, TO, -7.5).union(rect(BLOCK[0] - 0.05, ze, -TO + 0.1, N_FRONT + GAL)).union(rect(RECESS[0], RECESS[2], RECESS[1], ze + 0.05)).union(rect(TO - 0.1, ze, HALL_E, N_FRONT + GAL)).union(rect(HALL_E - 0.1, ze + 0.32, 14.35, N_FRONT + GAL)) if l == 0 else rect(-TO, ze, TO, zc if l < 3 else -7.5), top - (0.004 if l == 0 else 0.0), -1); deck(K, rect(-TO, ze, TO, zc).union(rect(-TO, ze, -TI, -7.4)).union(rect(TI, ze, TO, -7.4)), y)
        F.quad(m if l else "main_corr", -TO, TO, y, top)
        if l == 0:          # the floor of the corridors runs through: pale fields between green borders
            K.flat("main_terr", unary_union([rect(-TO + 0.25 + 3.24 * i, ze + 0.45, -TO + 3.05 + 3.24 * i, zc - 0.45) for i in range(6)]), y + 0.004); col(K, -TO, TO, FOOT, top, ze - 0.3, ze)
            with fine(K): steel_door(F, -0.50, y, 0.0, 1, 0.925); steel_door(F, 0.475, y, 0.0, -1, 0.925); plan_board(F, 3.8, y, "west")          # canteen, without a name; the posted evacuation plan at its "you are here"
        if l == 0:
            for s in (-1, 1): K.box("main_corr", *sorted((s * (TI - 0.05), s * (TO - 0.03))), FL[1] - 0.36, FL[1], -7.53, -7.44, "xX")          # edge of the slab over the stairs, which stood open above the ceiling
            K.flat("main_ceiling", rect(-TO - 0.05, ze - 0.06, TO + 0.05, ze + 0.05), top + 0.008, -1); F.quad("main_corr", -TO, TO, top - 0.01, top + 0.06, -0.004)          # the joint of ceiling and wall stays closed
        if l == 3: B.quad(m, -TI, TI, y, top)
        elif l == 0: B.quad("main_corr", -TI, TI, HALL_TOP, top)                  # open to the hall over its full width, as on the evacuation plan
        elif l == 2: B.quad(m, -TI, TI, CEIL, top)
        for x in (-7.5, 7.5) if l == 1 else (-7.5, 0.0, 7.5):
            with fine(K): K.box("main_white", x - 0.62, x + 0.62, top - 0.09, top, -8.99, -8.81, "Y"); K.box("main_tube", x - 0.6, x + 0.6, top - 0.12, top - 0.09, -8.95, -8.85, "Y")
    K.poly("main_trim", [(-TI, LOBBY, zc), (TI, LOBBY, zc), (TI, FL[1], zc), (-TI, FL[1], zc)], (0, 0, 1)); ramp(K, (-TI, LOBBY, zc + 0.35), (TI, LOBBY, zc + 0.35), (TI, FL[1], zc), (-TI, FL[1], zc)); col(K, -TO, TO, FOOT, 13.0, ze - 0.4, ze); col(K, -TI, TI, FL[3], FL[3] + 2.6, zc - 0.05, zc + 0.3); col(K, -TI, TI, HALL_TOP, FL[0] + 3.3, zc, zc + 0.3)
    for s in (-1, 1): F2 = Wall(K, s * TO, "x" if s < 0 else "X"); u0, u1 = (-10.29, -7.71) if s < 0 else (7.71, 10.29); openings(F2, m, u0, u1, FL[1], TOPS[1], [(u0 + 0.22, u1 - 0.22, FL[1], FL[1] + 2.20, FL[1] + 2.62)], 0.2)      # pointed arches seen in the corridor film
    with fine(K):
        for r, a, b in ((0.30, 7.72, 7.78), (0.22, 7.60, 7.66), (0.12, 7.49, 7.55)): K.cyl("main_spot", (0, -8.9), r, a, b, 14, r1=r * 0.94)          # chandelier over the middle of the upper floor
        K.tube("gold", (0, 7.78, -8.9), (0, TOPS[2], -8.9), 0.02, 5); K.cyl("gold", (0, -8.9), 0.10, 7.78, 8.1, 8, r1=0.02)


def hall_pictures():
    """Window picture and ceiling slats in front of University Hall, drawn anew after a video of about 2024."""
    f = lambda n: ImageFont.truetype(FONTS["sans"], n); W, H = 1400, 660; im = Image.new("RGB", (W, H), "#1d2b63"); d = ImageDraw.Draw(im); hexa = lambda x, y, r: [(x + r * math.cos(math.pi * k / 3), y + r * math.sin(math.pi * k / 3)) for k in range(6)]
    for i in range(34):
        for j in range(5): d.polygon(hexa(20 + 42 * i, 470 + 44 * j + 22 * (i % 2), 9), outline="#3a4c92")
    for x, y, r in ((250, 330, 190), (640, 250, 150), (930, 440, 170), (1210, 230, 150)):
        d.polygon(hexa(x, y, r + 12), fill="#d8604c"); d.polygon(hexa(x, y, r), fill="#a9cfe6"); a = r * 0.62; d.rectangle([x - a, y - 0.05 * r, x + a, y + 0.55 * r], fill="#e9e4da"); [d.rectangle([x + s * a * 0.62 - 0.11 * r, y - 0.38 * r, x + s * a * 0.62 + 0.11 * r, y + 0.55 * r], fill="#b8452f") for s in (-1, 1)]; [d.rectangle([x + q * 0.12 * r - 3, y + 0.10 * r, x + q * 0.12 * r + 3, y + 0.55 * r], fill="#8f8a80") for q in (-2, -1, 0, 1, 2)]
    d.text((W / 2, 52), "NEW ERA UNIVERSITY", "#f2f2ee", font=f(58), anchor="mm"); look.define("main_hallpic", "image", image=picture("main_hallpic", im), roughness=0.12)
    im = Image.new("RGB", (256, 256), "#17130f"); d = ImageDraw.Draw(im); [d.rectangle([32 * k + 4, 0, 32 * k + 17, 255], fill="#5b4e40") for k in range(8)]; look.define("main_slats", "image", image=picture("main_slats", im), roughness=0.7)
    look.define("main_greydoor", "metal", "#7e7570", dirt=0.2); look.define("main_stone", "plastic", "#171311", dirt=0.15, rough=(0.12, 0.30)); look.define("main_shop", "metal", "#b9c3b8", dirt=0.2); look.define("main_shopblue", "smooth", "#a9cbd0", dirt=0.2); look.define("main_tan", "smooth", "#b38c55", dirt=0.15); look.define("main_wave", "smooth", "#e2d2b4", dirt=0.12)


def hall_front(K):
    """Front of University Hall at the far east end of the fourth floor, opposite the gym in the west: floor and end of the building were named by a student, the front follows
    a video of about 2024. The gallery with the open court on one side and the closed wall with a grey door at its end fits only this place."""
    hall_pictures(); K.group = "main"; F = Wall(K, 58.6, "x"); y, top = FL[3], TOPS[3]; A = even(N_EAST + 0.23, N_FRONT - 0.23, 5); lo, hi = y + 2.82, y + 3.14; w = 0.28
    F.quad("main_corr", A[0], A[-1], hi - 0.05, top); F.quad("main_corr", A[4], A[5], y, hi)
    edge = []                                                                    # cream soffit that swings out over every bay
    for a, b in zip(A[:4], A[1:5]): edge += [(a + (b - a) * k / 14, 0.62 + 0.88 * math.sin(math.pi * k / 14) ** 0.8) for k in range(15 if b == A[4] else 14)]
    for (u0, d0), (u1, d1) in zip(edge, edge[1:]):
        F.k.poly("main_wave", [F.p(u0, lo, 0), F.p(u1, lo, 0), F.p(u1, lo, d1), F.p(u0, lo, d0)], (0, -1, 0)); F.k.poly("main_wave", [F.p(u0, hi, 0), F.p(u1, hi, 0), F.p(u1, hi, d1), F.p(u0, hi, d0)], (0, 1, 0))
        F.k.poly("main_wave", [F.p(u0, lo, d0), F.p(u1, lo, d1), F.p(u1, hi, d1), F.p(u0, hi, d0)], (F.n[0], 0, F.n[1]))
    F.side("main_wave", A[0], lo, hi, 0, 0.62, -1); F.side("main_wave", A[4], lo, hi, 0, 0.62, 1)
    for u in A[1:-1]:                                                            # pillars of black stone with pale joints and a cream cap
        F.bar("main_stone", u - w, u + w, y, lo - 0.10, 0, 0.40, "yY"); F.bar("main_wave", u - w - 0.02, u + w + 0.02, lo - 0.10, lo, 0, 0.42, "Y"); F.stop(u - w, u + w, y, lo, 0, 0.40)
        with fine(K): [F.bar("main_band", u - w - 0.002, u + w + 0.002, y + v, y + v + 0.014, 0, 0.403, "") for v in (0.68, 1.36, 2.04)]
    F.quad("main_corr", A[0], A[0] + 0.3, y, hi)
    def frames(a, b, pic):                                                       # shop window in a pale frame over a light blue base, tan panels above
        m = (a + b) / 2; F.quad("main_shopblue", a, b, y, y + 0.55, 0.06); F.quad("main_tan", a, b, y + 2.12, lo, 0.06)
        if pic: F.quad("main_hallpic", a, b, y + 0.60, y + 2.06, 0.05, UV)
        else: F.quad("main_glass", a, b, y + 0.60, y + 2.06, 0.05)
        for v, t in ((y + 0.53, 0.08), (y + 2.04, 0.10), (lo - 0.07, 0.07)): F.bar("main_shop", a, b, v, v + t, 0, 0.14, "e")
        for u in (a, b - 0.12): F.bar("main_shop", u, u + 0.12, y, lo, 0, 0.15, "yY")
        with fine(K): F.bar("main_black", m - 0.012, m + 0.012, y + 0.62, lo - 0.07, 0.04, 0.075, "yY")
    frames(A[1] + w, A[2] - w, True); frames(A[0] + 0.3, A[1] - w, False)
    for i in (2, 3):                                                             # dark glazed front, the doors in the second bay
        a, b = A[i] + w, A[i + 1] - w; m = (a + b) / 2; F.quad("main_glass", a, b, y, lo, 0.05); cuts = [a, m - 1.0, m, m + 1.0, b] if i == 2 else [a, (2 * a + b) / 3, (a + 2 * b) / 3, b]
        F.bar("main_black", a, b, y + 2.16, y + 2.24, 0, 0.12, "e"); F.bar("main_black", a, b, lo - 0.06, lo, 0, 0.12, "eY"); F.bar("main_black", a, b, y, y + 0.07, 0, 0.10, "ey")
        for u in cuts: F.bar("main_black", max(a, u - 0.035), min(b, u + 0.035), y, lo, 0, 0.13, "yY")
        if i == 2:
            with fine(K):
                for s in (-1, 1):
                    for q in (0.11, 0.19, 0.27): K.tube("alu", F.p(m + s * q, y + 0.62, 0.19), F.p(m + s * q, y + 1.72, 0.19), 0.014, 8)
                    for v in (0.72, 1.62): K.tube("alu", F.p(m + s * 0.09, y + v, 0.19), F.p(m + s * 0.29, y + v, 0.19), 0.010, 5); K.tube("alu", F.p(m + s * 0.19, y + v, 0.05), F.p(m + s * 0.19, y + v, 0.19), 0.010, 5)
    for i, (a, b) in enumerate(zip(A, A[1:])):                                   # plain gallery floor (the pattern in the video is sun through the pierced balustrade), slatted fields with a round lamp between the beams
        p, q = a + 0.38, b - 0.38; n = (q - p) / 0.5; F.k.poly("main_slats", [F.p(p, top - 0.03, 0.55), F.p(q, top - 0.03, 0.55), F.p(q, top - 0.03, 2.55), F.p(p, top - 0.03, 2.55)], (0, -1, 0), [(0, 0), (n, 0), (n, 4), (0, 4)])
        c = F.p((a + b) / 2, 0, 1.95); K.cyl("main_white", (c[0], c[2]), 0.20, top - 0.10, top - 0.03, 20); K.cyl("main_spot", (c[0], c[2]), 0.175, top - 0.115, top - 0.10, 20)
    with fine(K): F.bar("main_maroon", A[4] + w, A[5], y, y + 0.14, 0, 0.02, "ey")
    steel_door(Wall(K, N_FRONT + GAL, "z"), -57.65, y, 0.0, leaf="main_greydoor")


def terrace_roof(K):
    """Flat roof between the towers with the roof house, the dome and the canopy seen in the satellite view."""
    K.group = "main"; y = 13.05; K.flat("main_deck", rect(-TI, -10.38, TI, 1.20), y); K.box("main_wall", -5.90, 6.05, y, 15.35, -10.0, -4.70, "yY"); K.box("main_fascia", -6.05, 6.12, 15.35, 15.90, -10.1, -4.45); F = Wall(K, -4.70, "Z")
    F.quad("main_white", -4.5, -0.6, y + 0.2, 14.9, 0.03); F.quad("main_white", 0.9, 4.6, y + 0.2, 14.9, 0.03); F.quad("main_door", -0.45, 0.75, y, 15.0, 0.02); q = [(1.0, 15.90), (1.0, 16.9), (0.93, 17.3), (0.72, 17.65), (0.40, 17.9), (0.05, 18.0)]
    for (r0, a), (r1, b) in zip(q, q[1:]): K.cyl("main_dome", (0.25, -7.2), r0, a, b, 20, r1=r1, caps=False)
    hip(K, "tent", -0.5, 2.85, -3.9, -0.5, 15.0, 0.75, "tent", 0.12); [K.cyl("main_white", (x, z), 0.03, y, 14.88, 6, caps=False) for x in (-0.4, 2.75) for z in (-3.8, -0.6)]
    for x, z in ((-4.6, -2.9), (-3.4, -2.9), (-4.1, -1.6)):
        K.box("main_ac", x - 0.42, x + 0.42, y + 0.1, y + 0.75, z - 0.16, z + 0.16, "y"); K.poly("main_ac_dark", [(x - 0.08 + 0.25 * math.cos(math.pi * i / 7), y + 0.42 + 0.25 * math.sin(math.pi * i / 7), z + 0.164) for i in range(14)], (0, 0, 1))


# ------------------------------------------------------------------ small buildings beside the pavilions
def outbuildings(K):
    K.group = "main"
    A = Polygon([(-91.6, -9.0), (-88.0, -9.0), (-88.0, -6.2), (-76.0, -6.2), (-76.0, 1.4), (-90.4, 1.4), (-91.25, 1.05), (-91.6, 0.2)]); B = A.buffer(0.85, join_style=1).intersection(rect(-95, -9.0, -75.9, 5))      # flat-roofed annex with a white edge band and a rounded corner
    walls = A.buffer(-0.3, join_style=2); K.prism("main_wall", walls, FOOT, 0.72); K.prism("main_white", A, 0.72, 0.95, bottom=True); K.prism("main_white", B.difference(A.buffer(-0.02)), 0.38, 0.52, bottom=True); F = Wall(K, 1.1, "Z")
    for u in (-88.6, -85.4, -82.2, -79.0):
        F.bar("main_trim", u - 1.05, u + 1.05, -0.75, 0.30, 0.0, 0.05); F.quad("main_glass", u - 0.98, u + 0.98, -0.68, 0.24, 0.055)
        with fine(K): [F.bar("main_trim", u + q - 0.02, u + q + 0.02, -0.68, 0.24, 0.05, 0.08, "yY") for q in (-0.49, 0, 0.49)]
    F.quad("main_door", -77.6, -76.6, -1.5, 0.45, 0.03); col(K, -91.3, -76.0, FOOT, 0.9, -6.0, 1.1); col(K, -91.3, -88.0, FOOT, 0.9, -8.9, -6.0)
    gable(K, "main_roof", -90.9, -74.6, -45.2, -39.0, 1.42, 0.84, "x", "main_white", 0.06); [K.box("main_white", -90.95, -74.55, 1.24, 1.45, *sorted((z, z + q)), "") for z, q in ((-45.2, -0.07), (-39.0, 0.07))]              # white sheets on brown posts behind the west pavilion, seen from the court
    for x in (-90.4, -86.5, -82.6, -78.7, -74.9):
        for z in (-44.7, -39.4): K.box("main_brownpost", x - 0.05, x + 0.05, FOOT, 1.38, z - 0.05, z + 0.05, "yY"); col(K, x - 0.07, x + 0.07, FOOT, 1.4, z - 0.07, z + 0.07)
        with fine(K): K.tube("main_brownpost", (x, 1.36, -45.0), (x, 1.36, -39.2), 0.035, 5); K.tube("main_brownpost", (x, 1.36, -42.1), (x, 2.20, -42.1), 0.03, 5)
    A = Polygon([(80.6, -4.9), (80.6, -1.0), (95.2, -1.0), (93.8, -3.6), (91.9, -7.2), (89.8, -7.4), (89.6, -4.9)]); sheet(K, "main_roof", A, (0.0, 0.06, 1.62)); K.flat("main_white", A, lambda x, z: 1.56 + 0.06 * z, -1)          # low white roof beside the east pavilion
    P = list(A.exterior.coords); [K.poly("main_white", [(xa, 1.56 + 0.06 * za, za), (xb, 1.56 + 0.06 * zb, zb), (xb, 1.63 + 0.06 * zb, zb), (xa, 1.63 + 0.06 * za, za)], (xa + xb - 176, 0, za + zb + 6)) for (xa, za), (xb, zb) in zip(P, P[1:])]
    [post(K, x, z, FOOT, 1.36, 0.05, 6) for x, z in ((80.9, -4.6), (85.2, -4.6), (89.5, -4.6), (80.9, -1.3), (85.2, -1.3), (90.0, -1.3), (94.5, -1.3), (91.2, -6.9))]


def wing_beds(K, D):
    """Beds at the foot of the front wings. West: clipped hedge with small round-headed trees, one or two to a bay (wikipedia_main.jpg, several years old; the bays next to the entrance are bare in 2026).
    East: loose shrubs and two slender trees (fb_cover_a.jpg)."""
    q = random.Random(12); y = -1.37; K.group = "main_d"
    for x in np.arange(-63.0, -34.0, 0.95): D.put("hedge_low", x, 1.45, q.choice((0, math.pi)), 0.95, y)
    for x in (-62.9, -59.5, -55.1, -50.2, -41.7, -38.0):
        h = q.uniform(1.55, 1.8); z = 1.15; K.tube("main_brownpost", (x, y - 0.05, z), (x + 0.04, y + h + 0.3, z), 0.045, 7); D.put("ball_green", x, z, q.uniform(0, 6.28), q.uniform(1.15, 1.35), y + h - 0.1); col(K, x - 0.1, x + 0.1, y, y + 2.0, z - 0.1, z + 0.1)
    for x in (34.0, 36.1, 47.2, 52.6, 54.0, 59.0): D.put("bush_green", x, 1.5, q.uniform(0, 6.28), q.uniform(1.25, 1.7), y)
    for x, w in ((38.5, 4.3), (42.8, 3.2)): D.put("small_tree_high", x, 1.7, q.uniform(0, 6.28), w / 5, y); col(K, x - 0.12, x + 0.12, y, y + 2.0, 1.58, 1.82)


def planting(D):
    for s in (-1, 1):
        for i in range(9 if s > 0 else 5): D.put("weeds", s * (7.1 + R.uniform(-0.4, 0.4)), 3.0 + 0.72 * (i if s > 0 else i * 1.7) + R.uniform(-0.2, 0.2), R.uniform(0, 6.28), R.uniform(0.28, 0.42), 2.56)
    for i in range(17): D.put("bush_green", -5.7 + 0.71 * i + R.uniform(-0.12, 0.12), 1.35 + R.uniform(-0.2, 0.25), R.uniform(0, 6.28), R.uniform(0.30, 0.46), 10.10)


COURT_BEDS = [(a, b, z) for z in (N_WEST + 0.85, N_FRONT - 0.85) for a, b in ((-41.5, -33.2), (-26.9, -17.2))]          # strips along both long galleries, open where steps lead up


def court_shrubs(K, D):
    """Low shrubs along the foot of both long galleries of the large court with a dark strip in front, as in a picture of the NEU Fair 2026. Sizes and gaps are read off the rail of the gallery, about 0.3 m."""
    q = random.Random(12); K.group = "main"
    for a, b, z in COURT_BEDS:
        s = 1 if z < -20 else -1; K.flat("soil", rect(a, z - 0.42, b, z + 0.42), -1.235); K.flat("main_drain", rect(a, min(z + s * 0.42, z + s * 0.80), b, max(z + s * 0.42, z + s * 0.80)), -1.238); x = a + 0.35; col(K, a, b, -1.5, -0.55, z - 0.35, z + 0.35)
        while x < b - 0.2:
            if q.random() > 0.08: D.put("bush_green", x, z + q.uniform(-0.12, 0.12), q.uniform(0, 6.28), q.uniform(0.55, 0.85), -1.24)
            x += q.uniform(0.52, 0.78)


def build(K, D):
    corridor_pictures(); first_pictures(); PANELS.clear()
    rng = random.Random(3); curtain("main_curtain", "#c9bda2", rng, 0.0); curtain("main_curtain_b", "#8fa58f", rng, 0.12); curtain("main_curtain_c", "#a58f80", rng, 0.28)
    front(K); rear(K); courts(K); corridors(K); roofs(K); pavilions(K); west_stair(K); west_yard(K); end_towers(K); towers(K); parapet(K); sign_box(K); tulips(K); gates(K); steps(K); under_terrace(K); underpass(K); guard_post(K); entrance_hall(K); lobby(K); terrace_roof(K); hall_front(K); outbuildings(K); planting(D); court_shrubs(K, D); wing_beds(K, D)

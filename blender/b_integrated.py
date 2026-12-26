"""Integrated School: Building A (five storeys) and Building B (four), the round-fronted ramp tower that joins them at the east end of
the lawn, the block that closes its west end, the canteen stalls south of A and the covered walks beside the school.

Proportions were measured in photographs: bays of 4.42 m (22 on each long side), storeys of 3.42 m, and every trim of a bay in a
nearly frontal view of B's north side. Plans come from the satellite view. All heights count from BASE, the road around the school.
"""
import math
import random
from contextlib import contextmanager

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import Polygon

import look
from kit import Face
from parts import UV, col, col_poly, picture, slope, turned
from site_plan import ground

BASE = ground(-166.0, -48.0)


def level(x, z):
    """Finished height with kerbs, or plain road level when the ground module is not there to ask."""
    try: from b_ground import level as f; return f(x, z)
    except Exception: return ground(x, z)


for _n, _f, _c, _o in (
    ("is_wall", "stucco", "#d6cbb7", dict(dirt=0.32, streak=0.25)), ("is_pier", "stucco", "#dad0bd", dict(dirt=0.30, streak=0.22)), ("is_trim", "smooth", "#e8e4da", dict(dirt=0.40, streak=0.30)), ("is_oldpaint", "stucco", "#cfc5b5", dict(dirt=0.45, streak=0.35)),
    ("is_frame", "metal", "#c89d88", dict(dirt=0.4, streak=0.2)), ("is_frame_pale", "metal", "#d2c9be", dict(dirt=0.5, streak=0.3)), ("is_bar", "metal", "#76818a", dict(dirt=0.4)),
    ("is_slate", "plastic", "#64788a", dict(dirt=0.35, streak=0.3)), ("is_slate_b", "plastic", "#586c7f", dict(dirt=0.35, streak=0.3)), ("is_slate_c", "plastic", "#728490", dict(dirt=0.4, streak=0.3)), ("is_milky", "plastic", "#a6abac", dict(dirt=0.4, streak=0.3)), ("is_milky_b", "plastic", "#959fa3", dict(dirt=0.4, streak=0.3)), ("is_panewhite", "plastic", "#c2ccc4", dict(dirt=0.4)),
    ("is_pane", "plastic", "#cfd0b8", dict(dirt=0.45, streak=0.4)), ("is_pane_out", "plastic", "#c8c7bd", dict(dirt=0.45, streak=0.4)), ("is_pane_b", "plastic", "#bcc3ae", dict(dirt=0.45, streak=0.4)), ("is_pane_c", "plastic", "#d6d0b5", dict(dirt=0.5, streak=0.5)), ("is_pane_sky", "plastic", "#8ea4aa", dict(dirt=0.3, streak=0.3)),
    ("is_curtain", "plastic", "#979c99", dict(dirt=0.2, streak=0.2)), ("is_curtain_b", "plastic", "#aca699", dict(dirt=0.2, streak=0.2)), ("is_veil", "plastic", "#b3b3b5", dict(dirt=0.2, streak=0.2)), ("is_dark", "plain", "#15140f", dict(dirt=0.0)), ("is_core", "smooth", "#7d756a", dict(dirt=0.6)),
    ("is_soffit", "seam", "#653a32", dict(pitch=0.17, dirt=0.35)), ("is_fascia", "castcrete", "#63646a", dict(dirt=0.9, streak=0.9)), ("is_beamend", "castcrete", "#d3d0ca", dict(dirt=1.0, streak=1.0)), ("is_mould", "stucco", "#5a544a", dict(dirt=0.8, streak=0.6)), ("is_mould_edge", "stucco", "#a69c8b", dict(dirt=0.8, streak=0.6)), ("is_plinth", "castcrete", "#8b7e6c", dict(dirt=0.7, streak=0.4)),
    ("is_ac", "metal", "#d5d6d2", dict(dirt=0.45, streak=0.30, rust=0.03)), ("is_ac_cream", "metal", "#cdb98c", dict(dirt=0.7, streak=0.5, rust=0.12)), ("is_ac_grey", "metal", "#83878a", dict(dirt=0.7, streak=0.5, rust=0.08)), ("is_ac_brown", "metal", "#6b533c", dict(dirt=0.6, streak=0.5, rust=0.2)), ("is_run", "stucco", "#9b8268", dict(dirt=0.40, streak=0.45)), ("is_broken", "concrete", "#8f8a80", dict(dirt=0.8)), ("is_mesh", "metal", "#2b2a27", {}), ("is_louvre", "metal", "#4d5258", dict(dirt=0.6)), ("is_fan", "metal", "#2f3338", dict(dirt=0.4)), ("is_slat", "metal", "#8f8877", dict(dirt=0.6, streak=0.5)), ("is_shelf", "metal", "#8d8674", dict(dirt=0.9, streak=0.6, rust=0.35)), ("is_strut", "metal", "#7f8286", dict(rust=0.3)),
    ("is_stain", "stucco", "#cbbda3", dict(dirt=0.30, streak=0.35)), ("is_rust", "stucco", "#c3a684", dict(dirt=0.30, streak=0.35)), ("is_cement", "concrete", "#aeaaa0", dict(dirt=0.8, streak=0.9)), ("is_cement_pale", "concrete", "#c3c0b8", dict(dirt=0.7, streak=0.9)),
    ("is_cap", "metal", "#cfcdc6", dict(dirt=0.8)), ("is_flash", "metal", "#9b9990", dict(dirt=0.9)), ("is_vent", "metal", "#a39d92", dict(dirt=0.6)), ("is_barge", "metal", "#d9d2b4", dict(dirt=0.6)), ("is_inner", "smooth", "#b39a8a", dict(dirt=0.4)), ("is_pipe", "plastic", "#c9c3b4", dict(dirt=0.6)),
    ("is_globe", "plastic", "#eeeae0", dict(dirt=0.2)), ("is_grid", "metal", "#dddad2", dict(dirt=0.5, rust=0.1)), ("is_walkroof", "seam", "#84aba1", dict(pitch=0.22, dirt=0.6)), ("is_purlin", "metal", "#a8a294", dict(dirt=0.6, rust=0.15)), ("is_liner", "metal", "#c6c4b8", dict(dirt=0.5)), ("is_post", "metal", "#d8d4c8", dict(dirt=0.6, rust=0.1)), ("is_barge_white", "metal", "#dcd8ce", dict(dirt=0.6)),
    ("is_greyroof", "corrugated", "#97968f", dict(dirt=0.9)), ("is_soffit_pale", "smooth", "#cfc6b5", dict(dirt=0.4)), ("lamp_off", "plastic", "#e8e8e2", {}), ("is_bench", "wood", "#3a2f28", {}),
    ("is_mint", "metal", "#55b999", dict(dirt=0.6, streak=0.5, rust=0.12)), ("is_roofgrey", "metal", "#77746c", dict(dirt=1.0, rust=0.25)), ("is_roofred", "metal", "#6e4540", dict(dirt=0.9, rust=0.2)), ("is_redroof", "seam", "#75423b", dict(pitch=0.25, dirt=0.7)), ("is_whiteroof", "seam", "#dedace", dict(pitch=0.3, dirt=0.6)),
    ("is_shutter", "shutter", "#b9bab4", dict(dirt=0.6)), ("is_shutter_red", "metal", "#a63f30", dict(dirt=0.4)), ("is_shutter_b", "shutter", "#5f8f86", dict(dirt=0.6)), ("is_tile", "tile", "#d8d4c6", dict(m=0.75)), ("is_counter", "terrazzo", "#a9a59b", {}), ("is_steel", "steel", "#c3c5c4", {}), 
    ("is_tarp_blue", "fabric", "#3b6fa3", dict(dirt=0.5)), ("is_tarp_white", "fabric", "#d9d6cb", dict(dirt=0.5)), ("is_sheet", "plastic", "#b9beb7", dict(dirt=0.8)), ("is_cloth_red", "fabric", "#a83a35", {}), ("is_cloth_blue", "fabric", "#3f6f9c", {}),
    ("is_chair_white", "plastic", "#e4e1d8", dict(dirt=0.4)), ("is_chair_red", "plastic", "#a8322c", dict(dirt=0.3)), ("is_chair_blue", "plastic", "#2f5f9a", dict(dirt=0.3)), ("is_crate", "plastic", "#c98a2b", dict(dirt=0.5)), ("is_food", "plastic", "#7c4a2a", {}), ("is_food_b", "plastic", "#5f7a3a", {}), ("is_bin", "plastic", "#2f6f45", dict(dirt=0.6)), ("is_tank", "metal", "#8aa6b8", dict(dirt=0.5, rust=0.2)), ("is_wire", "steel", "#a9acac", {}), ("is_pipe_rail", "metal", "#b4b6b2", dict(dirt=0.5, rust=0.2)),
    ("is_boardframe", "metal", "#5b4a3a", dict(dirt=0.4)), ("is_gate", "metal", "#d9d5c9", dict(rust=0.15, dirt=0.5)), ("is_grille", "metal", "#c9c4b6", dict(rust=0.2, dirt=0.5)), ("is_cable", "metal", "#23221f", {}),
):
    look.define(_n, _f, _c, **_o)

# one bay, measured from the axis of its left pier
STOREY, FIRST = 3.44, 3.46              # floor to floor; underside of the lowest ledge
PIER, GAP, FIN = 0.39, 0.295, 0.15      # width of pier, of the bare wall beside it and of the pale upright that frames the bay
OUT_PIER, OUT_FIN, OUT_LEDGE, OUT_BEAM = 0.50, 0.11, 0.42, 1.80
PLINTH = 0.32
FOOT, POST = -0.45, -0.9                # how far walls and posts reach below the road, for ground that falls away once the relief is applied
GLASS = -0.13                           # window plane behind the wall face
EDGE = PIER / 2 + GAP                   # pier axis to the outer edge of the frame
SOFFIT, FALL, BOARD = 3.57, 0.14, (3.41, 4.17)      # above the ledge below the top storey: ceiling at the wall, its fall to the eave board, the board itself


@contextmanager
def fine(K):
    """Detail that may vanish in the distance."""
    g, K.group = K.group, "integrated_d"
    try: yield
    finally: K.group = g


class Wall(Face):
    """Face that knows which side of a box touches the wall."""

    def __init__(self, K, origin, facing):
        super().__init__(K, origin, facing); self.f = facing; self.back = facing.swapcase(); self.ends = "xX" if facing in "zZ" else "zZ"

    def bar(self, mat, u0, u1, v0, v1, d0, d1, skip="", top=None):
        """Box without its back; skip takes e (ends), y (bottom), Y (top)."""
        s = self.back + skip.replace("e", self.ends); self.box(mat, u0, u1, v0, v1, d0, d1, s, top)

    def quad3(self, mat, pts):
        """Polygon from (u, v, d) points, facing outwards or, where it lies flat, the way the points turn."""
        self.k.poly(mat, [self.p(*q) for q in pts])


# ------------------------------------------------------------------ air conditioners and stains
VARIED = [True]                                                         # off for the side towards the field, whose windows are taken one by one from a photograph


def spot(F, u, v):
    """Random numbers that belong to one place of a wall."""
    return random.Random("%.2f %.2f %.2f" % tuple(F.p(u, v, 0)))


def ledge_wear(F, u0, u1, vL):
    """Ends of a ledge: rust and dirt that run down the upright below it, a darkened end of the front, here and there a broken lower edge (fac8.jpg)."""
    for u, s in ((u0, 1), (u1, -1)):
        r = spot(F, u, vL); c = u + s * (0.02 + FIN / 2)
        if r.random() < 0.42:
            h = r.uniform(0.30, 1.10); m = r.choice(("is_run", "is_run", "is_rust", "is_stain")); t = r.uniform(0.018, 0.045); q = r.uniform(-0.02, 0.02)
            F.poly(m, [(c + q - t * 0.3, vL - h), (c + q + t * 0.3, vL - h), (c + t, vL - h * 0.4), (c + t * 1.1, vL), (c - t * 1.1, vL), (c - t * 0.8, vL - h * 0.5)], OUT_FIN + 0.004)
        if r.random() < 0.35: l = r.uniform(0.12, 0.5); F.poly("is_run", sorted_pair(u, u + s * l, vL + 0.002, vL + r.uniform(0.05, 0.11)), OUT_LEDGE + 0.004)
        if r.random() < 0.05: l = r.uniform(0.25, 0.5); x = u + s * r.uniform(0.0, 0.5); F.poly("is_broken", [(x, vL), (x + l, vL), (x + l * 0.8, vL + 0.05), (x + l * 0.45, vL + 0.085), (x + l * 0.2, vL + 0.04)], OUT_LEDGE + 0.006)


def sorted_pair(a, b, v0, v1):
    """Mark on the end of a ledge, full height at a and running out at b, as an outline from left to right."""
    q = [(a, v0), (b, v0), (a, v1)]; return q if b > a else [(b, v0), (a, v0), (a, v1)]


def aircon(F, u, v, w=0.65, h=0.47, fan=True):
    """Window unit on a hung shelf; v is the underside of the shelf. Pale frame, dark grille and the fan behind it as in the photograph of 2026."""
    d0, d1 = GLASS, 0.47; box = "is_ac"
    if VARIED[0]:                                                       # makes and ages differ from window to window (fac8.jpg); its own generator, so that nothing else shifts
        r = spot(F, u, v); w = r.choice((0.58, 0.62, 0.65, 0.68, 0.72)); h = r.choice((0.42, 0.45, 0.47, 0.49)); d1 = r.uniform(0.38, 0.52); u += r.uniform(-0.05, 0.05); fan = r.random() < 0.6; box = r.choice(("is_ac",) * 3 + ("is_ac_cream",) * 4 + ("is_ac_grey",) * 2 + ("is_ac_brown",) * 2)
    a, b = u - w / 2, u + w / 2; v0 = v + 0.03; v1 = v0 + h; c = (v0 + v1) / 2
    F.box(box, a, b, v0, v1, d0, d1, F.back + "y"); F.bar("is_shelf", a - 0.03, b + 0.03, v, v0, d0, d1 + 0.04)
    F.quad("is_louvre", a + 0.055, b - 0.055, v0 + 0.055, v1 - 0.05, d1 + 0.006)
    if fan: F.poly("is_fan", [(u + 0.155 * math.cos(math.pi * i / 5), c + 0.155 * math.sin(math.pi * i / 5)) for i in range(10)], d1 + 0.012)
    for i in range(5): y = v0 + 0.085 + (h - 0.16) * i / 4; F.quad("is_slat", a + 0.055, b - 0.055, y - 0.004, y + 0.004, d1 + 0.018)
    for x, s in ((a - 0.008, -1), (b + 0.008, 1)):
        F.k.poly("is_mesh", [F.p(x, v0 + 0.06, 0.12), F.p(x, v0 + 0.06, d1 - 0.05), F.p(x, v1 - 0.06, d1 - 0.05), F.p(x, v1 - 0.06, 0.12)], (s * F.u[0], 0, s * F.u[1]))
        x += s * 0.03; F.k.tube("is_strut", F.p(x, v1 + 0.02, 0.0), F.p(x, v + 0.01, d1 + 0.02), 0.011, 3)


def mould(F, u, vL, rng):
    """Black growth where a unit drips: on the ledge whose underside is at vL and on the foot of the wall above it."""
    if rng.random() > 0.55: return
    w = rng.uniform(0.28, 0.52); u += rng.uniform(-0.12, 0.12); h = rng.uniform(0.09, 0.20)
    for m, k, d in (("is_mould_edge", 1.45, 0.006), ("is_mould", 0.8, 0.010)): F.poly(m, [(u - w * k, vL + 0.13), (u + w * k, vL + 0.13), (u + w * k * 0.72, vL + 0.13 + h * k * 0.55), (u + w * k * 0.2, vL + 0.13 + h * k), (u - w * k * 0.35, vL + 0.13 + h * k * 0.9), (u - w * k * 0.8, vL + 0.13 + h * k * 0.4)], d)
    n = 9; e = [vL + 0.128 - rng.uniform(0.02, 0.12) * math.sin(math.pi * (i + 0.4) / (n + 0.8)) ** 0.6 for i in range(n + 1)]; x = [u + w * 1.5 * (2 * i / n - 1) + rng.uniform(-0.02, 0.02) for i in range(n + 1)]      # a ragged edge along the front of the ledge
    for i in range(n): F.poly("is_mould" if 1 < i < n - 2 else "is_mould_edge", [(x[i], e[i]), (x[i + 1], e[i + 1]), (x[i + 1], vL + 0.129), (x[i], vL + 0.129)], OUT_LEDGE + 0.005)


def drips(F, u, v0, v1, rng, mat="is_stain", w=0.5, d=0.009):
    """Faint water marks that taper down a wall from v1 towards v0. Most units drain without a trace."""
    if rng.random() > 0.4: return
    for i in range(rng.choice((1, 1, 2, 3))):
        c = u + rng.uniform(-w / 2, w / 2); a = rng.uniform(0.008, 0.035); L = (v1 - v0) * rng.uniform(0.5, 1.0); q = rng.uniform(-0.4, 0.4) * a
        F.poly(mat, [(c - a * 0.3 + q, v1 - L), (c + a * 0.3 + q, v1 - L), (c + a * 0.9, v1 - L * 0.45), (c + a, v1), (c - a, v1), (c - a * 0.8, v1 - L * 0.55)], d + i * 0.004)


# ------------------------------------------------------------------ windows
def leaf(F, u, v0, v1, w, turn, side, mat, glass):
    """Casement standing open. The hinge is at u, side is the way the closed leaf runs, turn its opening angle in degrees."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); P = lambda t, v, o: F.p(u + side * (t * c + o * s), v, GLASS + 0.05 + t * s - o * c)
    n = np.array(F.p(u + side * s, 0, -c)) - np.array(F.p(u, 0, 0))
    for o, m in ((0.012, 1), (-0.012, -1)):
        N = tuple(n * m); Q = lambda mt, t0, t1, a, b, e=0.0: F.k.poly(mt, [P(t0, a, o + m * e), P(t1, a, o + m * e), P(t1, b, o + m * e), P(t0, b, o + m * e)], N)
        Q(glass, 0.03, w - 0.03, v0 + 0.03, v1 - 0.03)
        for t in (0.0, w - 0.045): Q(mat, t, t + 0.045, v0, v1, 0.008)
        for v in (v0, v1 - 0.045): Q(mat, 0.045, w - 0.045, v, v + 0.045, 0.008)
        for i in (1, 2, 3): y = v0 + (v1 - v0) * i / 4; Q(mat, 0.045, w - 0.045, y - 0.009, y + 0.009, 0.006)


def glazing(F, u0, u1, v0, vt, v1, n, rng, look_, frame, ac, lights=None):
    """Glass, panes, bars and air conditioner of one window. Casements stand from v0 to the transom vt, fixed lights above it to v1.
    look_ is slate (blue-grey panes, the north side in 2026), patch (pale panes among dark ones, its top storey), frost (greenish obscured glass), milk (grey obscured glass),
    clear (dark glass, some curtains), drawn (nearly all curtains closed), louvre or open (bars only). ac is the casement pair that holds the unit."""
    K, w = F.k, (u1 - u0) / n; top = lights or (lambda u: v1); g = dict(frost="is_pane", milk="is_pane_out", slate="is_slate").get(look_, "glass"); rows = 4 if vt - v0 > 1.3 else 3; north = look_ in ("slate", "patch")
    if lights is None and look_ != "open": F.quad(g, u0, u1, v0, v1, GLASS)
    gone = set() if ac is None else {ac, ac + 1}
    ay = vt - 0.02 - 0.50
    with fine(K):
        if look_ == "louvre":
            F.quad("is_dark", u0, u1, v0, vt, GLASS + 0.010)
            for i in range(9): y = v0 + 0.1 + (vt - v0 - 0.12) * i / 9; F.bar("is_frame_pale", u0, u1, y, y + 0.035, GLASS, GLASS + 0.05, "e")
        else:
            opened = {}
            glassy = look_ in ("clear", "drawn"); share, least = (0.90, 0.75) if look_ == "drawn" else (0.55, 0.35)
            if glassy and rng.random() < 0.30:
                for i in rng.sample(range(n), rng.randint(1, 4)):
                    if i not in gone: opened[i] = rng.choice((58, 72, 84, 40))
            pale = set(range(rng.randint(1, 3))) | set(range(n - rng.randint(1, 3), n)) if rng.random() < 0.7 else set(range(n)) - gone      # obscured panes at the sides or all over
            for i in range(n):
                a, b = u0 + i * w + 0.02, u0 + (i + 1) * w - 0.02; hi = ay if i in gone and lights is None else vt
                if i in opened:
                    F.quad("is_dark", a, b, v0, vt, GLASS + 0.010); s = 1 if i % 2 == 0 else -1; leaf(F, a if s > 0 else b, v0 + 0.03, vt - 0.03, w - 0.05, opened[i], s, frame, rng.choice(("glass", "glass", "is_pane_sky")))
                elif glassy and rng.random() < share:
                    k = rng.uniform(least, 1.0) * (b - a); s = rng.choice((0, 1)); F.quad(rng.choice(("is_veil", "is_veil", "is_curtain") if look_ == "drawn" else ("is_curtain", "is_curtain", "is_curtain_b")), a if s else b - k, a + k if s else b, v0 + 0.02, hi, GLASS + 0.010)
                elif look_ == "patch" and i in pale: F.quad(rng.choice(("is_milky", "is_milky", "is_milky_b")), a, b, v0, hi, GLASS + 0.010)
                elif look_ in ("frost", "milk", "slate") and rng.random() < (0.30 if north else 0.34):
                    j = rng.randrange(rows); y = v0 + (vt - v0) * j / rows; y1 = min(hi, y + (vt - v0) / rows)
                    if y1 - y > 0.1: F.quad(rng.choice(("is_slate_b", "is_slate_b", "is_slate_c", "is_slate_c", "is_slate_c", "is_panewhite") if north else ("is_pane_b", "is_pane_b", "is_pane_c", "is_pane_c", "is_pane_sky", "glass")), a, b, y, y1, GLASS + 0.010)
            for j in range(1, rows):                                       # thin glazing bars, broken where a leaf is open or the unit sits
                y = v0 + (vt - v0) * j / rows; run = None; t = 0.008 if north else 0.011
                for i in range(n + 1):
                    solid = i < n and i not in opened and not (i in gone and y > ay - 0.03)
                    if solid and run is None: run = i
                    if not solid and run is not None: F.bar("is_bar" if look_ == "slate" else frame, u0 + run * w, u0 + i * w, y - t, y + t, GLASS, GLASS + 0.022, "eY"); run = None
        for i in range(n + 1):                                             # uprights
            u = u0 + i * w; e = (0.042 if north else 0.036) if 0 < i < n else 0.045; hi = ay if (ac is not None and i == ac + 1 and lights is None) else vt
            F.bar(frame, max(u0, u - e), min(u1, u + e), v0, hi, GLASS, GLASS + 0.05, "yY")
            if i % 2 == 0 or n < 5 or (north and lights): F.bar(frame, max(u0, u - 0.028), min(u1, u + 0.028), vt, max(vt + 0.03, top(u) + 0.02), GLASS, GLASS + 0.045, "yY")
        t = 0.022 if north else 0.035
        F.bar(frame, u0, u1, vt - t, vt + t, GLASS, GLASS + 0.06, "e"); F.bar(frame, u0, u1, v0, v0 + 0.045, GLASS, GLASS + 0.055, "ey")
        if lights is None: F.bar(frame, u0, u1, v1 - 0.05, v1, GLASS, GLASS + 0.055, "eY")
        if ac is not None and lights is None:
            c = u0 + (ac + 1) * w; F.quad("is_mesh", c - w + 0.03, c + w - 0.03, ay, vt - 0.03, GLASS + 0.012); aircon(F, c, ay)


def rect_storey(F, a, b, v0, vL, rng, look_, frame, ac, ledge=True):
    """One storey of a bay between pier axes a and b: spandrel from v0, sill, window, lintel and the ledge whose underside is at vL."""
    K = F.k; u0, u1 = a + EDGE + FIN, b - EDGE - FIN; head, foot = vL - 0.33, vL - 2.22; n = max(2, round((u1 - u0) / 0.391))
    F.quad("is_wall", u0, u1, v0, foot - 0.15); F.quad("is_wall", u0, u1, head, vL); F.bar("is_trim", u0, u1, foot - 0.15, foot, GLASS, 0.07, "e")
    K.poly("is_wall", [F.p(u0, head, GLASS), F.p(u1, head, GLASS), F.p(u1, head, 0), F.p(u0, head, 0)], (0, -1, 0))
    for u, s in ((u0, 1), (u1, -1)): K.poly("is_trim", [F.p(u, foot, GLASS), F.p(u, head, GLASS), F.p(u, head, 0), F.p(u, foot, 0)], (s * F.u[0], 0, s * F.u[1]))
    if ledge:
        F.bar("is_trim", a + EDGE - 0.02, b - EDGE + 0.02, vL, vL + 0.13, 0, OUT_LEDGE)
        if VARIED[0]:
            with fine(K): ledge_wear(F, a + EDGE - 0.02, b - EDGE + 0.02, vL)
    glazing(F, u0, u1, foot, head - 0.385, head, n, rng, look_, frame, ac if n >= 6 else None)
    if ac is not None and n >= 6:
        with fine(K):
            c = u0 + (ac + 1) * (u1 - u0) / n; drips(F, c, v0, foot - 0.15, rng, rng.choice(("is_stain", "is_stain", "is_stain", "is_rust")), 0.6)


def arch(hw, spring, apex, r=0.50):
    """Outline of a flattened pointed arch, left to right: upright, full rounded shoulder, straight rise."""
    r = min(r, hw * 0.42); L = [(-hw, spring), (-hw + r * 0.04, spring + r * 0.34), (-hw + r * 0.17, spring + r * 0.62), (-hw + r * 0.38, spring + r * 0.84), (-hw + r * 0.66, spring + r * 1.0)]
    return L + [(0.0, apex)] + [(-u, v) for u, v in reversed(L)]


def arch_storey(F, a, b, S, soffit, rng, look_, frame, ac, opened=None):
    """Top storey: pointed window in a pale frame that runs on down the bay. S is the underside of the ledge below. ac may name two casement pairs."""
    K = F.k; c = (a + b) / 2; ho = (b - a) / 2 - EDGE; hi = ho - FIN; foot = S + 1.20; flat = min(1.0, ho / 1.7)
    O = arch(ho, S + 2.27, S + 2.77 + 0.66 * flat); I = arch(hi, S + 2.21, S + 2.71 + 0.56 * flat, 0.47)
    F.quad("is_wall", c - hi, c + hi, S + 0.13, foot - 0.15); F.bar("is_trim", c - hi, c + hi, foot - 0.15, foot, GLASS, 0.07, "e")
    for (p, q), (r, s), (g, h), (k, l) in zip(O, O[1:], I, I[1:]):          # wall above the arch, then the three visible sides of the frame
        F.poly("is_wall", [(c + p, q), (c + r, s), (c + r, soffit), (c + p, soffit)]); F.poly("is_trim", [(c + g, h), (c + k, l), (c + r, s), (c + p, q)], OUT_FIN)
        nu, nv = -(s - q), r - p; N = (nu * F.u[0], nv, nu * F.u[1]); K.poly("is_trim", [F.p(c + p, q, 0), F.p(c + r, s, 0), F.p(c + r, s, OUT_FIN), F.p(c + p, q, OUT_FIN)], N)
        K.poly("is_trim", [F.p(c + g, h, GLASS), F.p(c + k, l, GLASS), F.p(c + k, l, OUT_FIN), F.p(c + g, h, OUT_FIN)], tuple(-x for x in N))
    for u, s in ((c - hi, 1), (c + hi, -1)): K.poly("is_trim", [F.p(u, foot, GLASS), F.p(u, S + 2.21, GLASS), F.p(u, S + 2.21, 0), F.p(u, foot, 0)], (s * F.u[0], 0, s * F.u[1]))
    for x, y0 in ((c - ho, 1), (c + ho, -1)): F.bar("is_trim", *sorted((x, x + y0 * FIN)), S + 2.20, S + 2.21, 0, OUT_FIN, "yY"); F.quad("is_trim", *sorted((x, x + y0 * FIN)), S + 2.21, S + 2.27, OUT_FIN); K.poly("is_trim", [F.p(x, S + 2.21, 0), F.p(x, S + 2.27, 0), F.p(x, S + 2.27, OUT_FIN), F.p(x, S + 2.21, OUT_FIN)], (-y0 * F.u[0], 0, -y0 * F.u[1]))
    xs, ys = zip(*I); top = lambda u: float(np.interp(u - c, xs, ys)); vt = S + 2.325; n = max(2, round(2 * hi / 0.391)); w = 2 * hi / n; reach = lambda y: float(np.interp(y, ys[:6], [-x for x in xs[:6]]))
    if opened: opened(c - hi, c + hi, foot, [(c + p, q) for p, q in I]); return
    if look_ != "open": F.poly({"frost": "is_pane", "slate": "is_slate"}.get(look_, "glass"), [(c - hi, foot), (c + hi, foot)] + [(c + p, q) for p, q in reversed(I)], GLASS)
    units = () if ac is None or n < 6 else ac if isinstance(ac, tuple) else (ac,)
    glazing(F, c - hi, c + hi, foot, vt, vt, n, rng, look_, frame, units[0] if units else None, top)
    with fine(K):
        if look_ == "patch": F.poly("is_milky_b", [(c - reach(vt), vt), (c + reach(vt), vt)] + [(c + p, q) for p, q in reversed(I) if q > vt + 0.01], GLASS + 0.010)
        for y, e in ((S + 2.725, 9), (S + 2.94, 1.05 * w)) if n >= 6 else ((S + 2.725, 9),): e = min(e, reach(y)); F.bar(frame, c - e, c + e, y - 0.016, y + 0.016, GLASS, GLASS + 0.045, "e")
        for q in units:
            u = c - hi + (q + 1) * w; F.quad("is_mesh", u - w + 0.05, u + w - 0.05, S + 1.58, S + 2.11, GLASS + 0.055); aircon(F, u, S + 1.57, fan=False); mould(F, u, S, rng)


# ------------------------------------------------------------------ facades
def pier(F, u, S, soffit, w=PIER, foot=PLINTH, beam=OUT_BEAM, block=True, old=0.0):
    """Pier with its stone foot and the roof beam it carries, whose pale end shows in front of the eave. Below `old` it still has its former paint."""
    if old: F.bar("is_oldpaint", u - w / 2, u + w / 2, foot, old, 0, OUT_PIER, "yY")
    F.bar("is_pier", u - w / 2, u + w / 2, old or foot, soffit, 0, OUT_PIER, "yY")
    if block: F.bar("is_plinth", u - w / 2 - 0.10, u + w / 2 + 0.10, FOOT, foot, 0, OUT_PIER + 0.09, "y")
    if not beam: return
    q = [(OUT_PIER, S + 2.88), (OUT_PIER + 0.16, S + 2.99), (beam, S + 3.14), (beam, S + 3.44), (OUT_PIER, soffit)]
    for s in (-1, 1): F.k.poly("is_pier", [F.p(u + s * w / 2, v, d) for d, v in q], (s * F.u[0], 0, s * F.u[1]))
    for (d, v), (e, x) in zip(q, q[1:3]): F.k.poly("is_pier", [F.p(u - w / 2, v, d), F.p(u + w / 2, v, d), F.p(u + w / 2, x, e), F.p(u - w / 2, x, e)], (0, -1, 0))
    beam_end(F, u, S, beam, w)


def beam_end(F, u, S, d, w=PIER):
    """Pale end block of a roof beam, its paint flaking: stands proud of the eave board and has a small pointed top."""
    a, b, y0, y1 = u - w / 2 - 0.012, u + w / 2 + 0.012, S + 3.13, S + 3.83
    F.extrude("is_beamend", [(a, y0), (b, y0), (b, y1), (u + 0.03, y1 + 0.13), (u - 0.03, y1 + 0.13), (a, y1)], d - 0.12, d + 0.05)


def facade(F, us, n, looks, frames, ac, first=FIRST, storey=STOREY, seed=0, beams=True, special=None, slots=(2, 5), units=None, old=None):
    """A wall of n storeys divided by piers at us. looks and frames give the glazing and frame colour of each storey, ac the share of
    windows with a unit, slots the casement pairs it takes in turn from bay to bay, units the pairs known for single windows (bay, storey), old the
    height up to which a pier was not repainted. special maps (bay, storey) to a function that fills that place instead. A look may depend on the bay."""
    K = F.k; L = [first + storey * k for k in range(n - 1)]; S = L[-1]; soffit = S + SOFFIT; rng = random.Random(seed); special = special or {}; units = units or {}; old = old or {}
    for i, u in enumerate(us): pier(F, u, S, soffit, beam=OUT_BEAM if beams else 0, old=old.get(i, 0.0))
    for i, (a, b) in enumerate(zip(us, us[1:])):
        slot = slots[i % len(slots)]; u0, u1 = a + EDGE, b - EDGE
        F.bar("is_plinth", a + PIER / 2 + 0.1, b - PIER / 2 - 0.1, FOOT, PLINTH, 0, 0.05, "ey")
        for p, q, h in ((a + PIER / 2, u0, old.get(i, 0.0)), (u1, b - PIER / 2, old.get(i + 1, 0.0))):
            if h: F.quad("is_oldpaint", p, q, PLINTH, h)
            F.quad("is_wall", p, q, h or PLINTH, soffit)
        for p in (u0, u1 - FIN):
            F.bar("is_trim", p, p + FIN, PLINTH + 0.03, S + 2.20, 0, OUT_FIN, "yY")
            with fine(K): F.bar("is_trim", p - 0.01, p + FIN + 0.01, PLINTH, PLINTH + 0.06, 0, OUT_FIN + 0.04)
        below = PLINTH
        for k in range(n):
            unit = units.get((i, k), slot if rng.random() < ac else None); seen = looks[k](i) if callable(looks[k]) else looks[k]; put = special.get((i, k)) or special.get((i, None))
            if put: put(F, a, b, below, L[k] if k < n - 1 else soffit, k)
            elif k < n - 1: rect_storey(F, a, b, below, L[k], rng, seen, frames[k], unit)
            else: arch_storey(F, a, b, S, soffit, rng, seen, frames[k], unit)
            if k < n - 1: below = L[k] + 0.13
    return L, S, soffit


# ------------------------------------------------------------------ roofs
SLOPE = 0.30


def eaves(K, roof, wall, y0, y1, soffit):
    """Eave board around a closed outline of (x, z) corners and the ribbed ceiling between it and the wall line (same number of corners), which falls a little towards the board."""
    out = Polygon(roof).area >= Polygon(wall).area                                    # false around a court, where the wall lies outside the roof edge
    P = Polygon(roof); A = P.buffer(-0.10 if out else 0.10, join_style=2); B = P.buffer(-0.22 if out else 0.22, join_style=2)
    K.prism("is_fascia", (A.difference(B) if out else B.difference(A)), y0, y1, bottom=True)
    rim = [(x + math.copysign(0.2, a - x), z + math.copysign(0.2, b - z)) for (x, z), (a, b) in zip(roof, wall)]        # the ceiling ends behind the board
    for i in range(len(roof)):
        a, b, c, d = (np.array(q, float) for q in (rim[i], rim[(i + 1) % len(rim)], wall[(i + 1) % len(wall)], wall[i])); e = (b - a) / np.linalg.norm(b - a); h = (d - a) - e * np.dot(d - a, e); h = h / np.linalg.norm(h)
        uv = lambda q: (float(np.dot(q - a, h)), float(np.dot(q - a, e)))            # ribs run along the wall
        K.poly("is_soffit", [(q[0], soffit - f, q[1]) for q, f in ((a, FALL), (b, FALL), (c, 0), (d, 0))], (0, -1, 0), [uv(q) for q in (a, b, c, d)])


def ribbon(K, pts, w=0.30, up=0.035, mat="is_flash"):
    """Flat flashing along a crease of the roof."""
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a, float), np.array(b, float); d = b - a; s = np.cross(d, (0, 1, 0)); s = s / np.linalg.norm(s) * w / 2; o = np.array([0, up, 0])
        K.poly(mat, [a - s + o, b - s + o, b + s + o, a + s + o], (0, 1, 0))


RX = dict(ww=-230.5, w0=-216.95, w1=-215.0, c1=(-201.3, -176.4), c2=(-155.9, -135.9), e1=-117.3, e0=-115.35, ee=-111.0, wwall=-228.6, ewall=-112.9)      # x of the plan, the same for A and B
HZ, WZ, CZ, WGZ, WGW = 17.95, 16.05, 5.55, 10.8, 9.83      # half depths: roof edge, wall, court, wing roof, wing wall


def roof(K, zc, E):
    """Hipped ring roof around two courts. Every plane rises at the same slope from its own eave; the cross range and the wings end in
    small gables with a louvred vent. E is the height of the eave."""
    Y = lambda r: E + SLOPE * r; w0, e0, ww, ee = RX["w0"], RX["e0"], RX["ww"], RX["ee"]; (a1, b1), (a2, b2) = RX["c1"], RX["c2"]; R = (HZ - CZ) / 2; zr = HZ - R
    rw, re, rc = (a1 - w0) / 2, (e0 - b2) / 2, (a2 - b1) / 2; xw, xe, xc = w0 + rw, e0 - re, (b1 + a2) / 2; m = "roof_white"; ov = 0.55
    def P(x, z, r): return (x, Y(r), zc + z)
    def S(pts, eave=(0, 1)): slope(K, m, [P(*p) for p in pts], eave)
    for s in (-1, 1):                                                        # s = -1 north half, 1 south half
        def T(pts): S([(x, s * z, r) for x, z, r in (pts if s > 0 else [pts[1], pts[0]] + pts[:1:-1])])
        T([(w0, HZ, 0), (e0, HZ, 0), (e0 - R, zr, R), (w0 + R, zr, R)])
        S([(w0 + R, s * zr, R), (a1 - R, s * zr, R), (xw, s * (HZ - rw), rw)]); S([(b2 + R, s * zr, R), (e0 - R, s * zr, R), (xe, s * (HZ - re), re)])
        T([(b1, CZ, 0), (a1, CZ, 0), (a1 - R, zr, R), (b1 + R, zr, R)]); T([(b2, CZ, 0), (a2, CZ, 0), (a2 - R, zr, R), (b2 + R, zr, R)])
        # west and east slopes of the main block beside the wings
        T([(w0, WGZ, 0), (w0, HZ, 0), (xw, HZ - rw, rw), (xw, WGZ - rw, rw)]); T([(e0, HZ, 0), (e0, WGZ, 0), (xe, WGZ - re, re), (xe, HZ - re, re)])
        # wings
        gw, ge = 8.6, 8.0; x, y = ww + gw, ee - ge; t = a1 - WGZ; u = b2 + WGZ
        T([(ww, WGZ, 0), (x, WGZ, 0), (x, WGZ - gw, gw)]); T([(x, WGZ, 0), (w0, WGZ, 0), (xw, WGZ - rw, rw), (t, 0, WGZ), (x, 0, WGZ)])
        T([(e0, WGZ, 0), (ee, WGZ, 0), (y, WGZ - ge, ge), (e0 - ge, WGZ - ge, ge)]); T([(e0 - ge, WGZ - ge, ge), (y, WGZ - ge, ge), (y, 0, WGZ), (u, 0, WGZ), (xe, WGZ - re, re)])
        for g, o, q in ((gw, -ov, x), (ge, ov, y)):                          # gable end of a wing: roof edge, vent and barge board
            v = WGZ - g; T([(q + o, v, g), (q, v, g), (q, 0, WGZ), (q + o, 0, WGZ)] if o < 0 else [(q, v, g), (q + o, v, g), (q + o, 0, WGZ), (q, 0, WGZ)])
            K.poly("is_barge", [P(q + o * 1.02, s * v, g - 0.9), P(q + o * 1.02, s * v, g + 0.1), P(q + o * 1.02, 0, WGZ + 0.1), P(q + o * 1.02, 0, WGZ - 0.9)], (o, 0, 0))
            K.poly("is_vent", [P(q, s * v, g), P(q, 0, g), P(q, 0, WGZ)], (o, 0, 0)); ribbon(K, [P(ww if o < 0 else ee, s * WGZ, 0), P(q, s * v, g)])
        ribbon(K, [P(w0, s * HZ, 0), P(xw, s * (HZ - rw), rw)]); ribbon(K, [P(e0, s * HZ, 0), P(xe, s * (HZ - re), re)]); ribbon(K, [P(w0 + R, s * zr, R), P(e0 - R, s * zr, R)])
        ribbon(K, [P(w0, s * WGZ, 0), P(xw, s * (WGZ - rw), rw), P(t, 0, WGZ)]); ribbon(K, [P(e0, s * WGZ, 0), P(xe, s * (WGZ - re), re), P(u, 0, WGZ)])
        ribbon(K, [P(xw, s * (HZ - rw), rw), P(xw, s * (WGZ - rw), rw)]); ribbon(K, [P(xe, s * (HZ - re), re), P(xe, s * (WGZ - re), re)])
        for x, d in ((a1, -1), (b1, 1), (a2, -1), (b2, 1)): ribbon(K, [P(x, s * CZ, 0), P(x + d * R, s * zr, R)])
        ribbon(K, [P(a1 - R, s * zr, R), P(xw, s * (HZ - rw), rw)]); ribbon(K, [P(b2 + R, s * zr, R), P(xe, s * (HZ - re), re)])
        # gable at the end of the cross range
        h = rc - R; z0, z1 = zr, zr + ov
        T([(xc + h, z0, R), (xc + h, z1, R), (xc, z1, rc), (xc, z0, rc)]); T([(xc - h, z1, R), (xc - h, z0, R), (xc, z0, rc), (xc, z1, rc)])
        for g in (-1, 1): K.poly("is_barge", [P(xc + g * h, s * z1 * 1.001, R - 1.0), P(xc + g * h, s * z1 * 1.001, R + 0.1), P(xc, s * z1 * 1.001, rc + 0.1), P(xc, s * z1 * 1.001, rc - 1.0)], (0, 0, s))
        K.poly("is_vent", [P(xc - h, s * z0, R), P(xc + h, s * z0, R), P(xc, s * z0, rc)], (0, 0, s))
        with fine(K):
            for i in range(6): q = i / 6.5; e = (h - 0.9) * (1 - q); K.box("is_cap", xc - e, xc + e, Y(R) + 0.10 + q * (rc - R) * SLOPE, Y(R) + 0.14 + q * (rc - R) * SLOPE, *sorted((zc + s * z0, zc + s * (z0 + 0.06))), "yxX")
    # slopes that fall into the courts from the east and west, and the ends of the wings
    S([(a1, CZ, 0), (a1, -CZ, 0), (a1 - R, -zr, R), (xw, -(HZ - rw), rw), (xw, HZ - rw, rw), (a1 - R, zr, R)]); S([(xw, WGZ - rw, rw), (xw, -(WGZ - rw), rw), (a1 - WGZ, 0, WGZ)])
    S([(b2, -CZ, 0), (b2, CZ, 0), (b2 + R, zr, R), (xe, HZ - re, re), (xe, -(HZ - re), re), (b2 + R, -zr, R)]); S([(xe, -(WGZ - re), re), (xe, WGZ - re, re), (b2 + WGZ, 0, WGZ)])
    S([(b1, -CZ, 0), (b1, CZ, 0), (b1 + R, zr, R), (xc, zr, rc), (xc, -zr, rc), (b1 + R, -zr, R)]); S([(a2, CZ, 0), (a2, -CZ, 0), (a2 - R, -zr, R), (xc, -zr, rc), (xc, zr, rc), (a2 - R, zr, R)])
    S([(ww, -WGZ, 0), (ww, WGZ, 0), (ww + 8.6, WGZ - 8.6, 8.6), (ww + 8.6, 8.6 - WGZ, 8.6)]); S([(ee, WGZ, 0), (ee, -WGZ, 0), (ee - 8.0, 8.0 - WGZ, 8.0), (ee - 8.0, WGZ - 8.0, 8.0)])
    ribbon(K, [P(xc, -zr - ov, rc), P(xc, zr + ov, rc)]); ribbon(K, [P(ww + 8.6 - ov, 0, WGZ), P(a1 - WGZ, 0, WGZ)]); ribbon(K, [P(ee - 8.0 + ov, 0, WGZ), P(b2 + WGZ, 0, WGZ)])


# ------------------------------------------------------------------ the two school blocks
def court(K, x0, x1, zc, n, L, S, soffit):
    """Inner court as it shows from above: open corridors with columns and parapets on every floor. x0, x1 are the roof edges."""
    y = lambda v: BASE + v; gx0, gx1, gz = x0 - 1.55, x1 + 1.55, CZ + 1.55; deep = 2.4
    K.poly("paving", [(gx0 - deep, y(0.06), zc - gz - deep), (gx1 + deep, y(0.06), zc - gz - deep), (gx1 + deep, y(0.06), zc + gz + deep), (gx0 - deep, y(0.06), zc + gz + deep)], (0, 1, 0))
    b = (RX["e1"] - RX["w1"] - PIER) / 22; grid = [RX["w1"] + PIER / 2 + b * i for i in range(23)]
    for F, a, c, at in ((Wall(K, (gx0, BASE, zc - gz), "Z"), gx0, gx1, [g - gx0 for g in grid if gx0 + 1 < g < gx1 - 1]), (Wall(K, (gx1, BASE, zc + gz), "z"), gx0, gx1, [gx1 - g for g in grid if gx0 + 1 < g < gx1 - 1]),
                        (Wall(K, (gx0, BASE, zc + -gz), "X"), 0, 2 * gz, []), (Wall(K, (gx1, BASE, zc - gz), "x"), 0, 2 * gz, [])):
        long = c - a; at = at or [long * i / 3 for i in (1, 2)]
        if F.f == "X": F.o = (gx0, BASE, zc + gz)
        F.quad("is_wall", -deep, long + deep, 0.06, soffit, -deep)
        for u in at + [0.0, long]:
            F.bar("is_pier", max(0, u - 0.2), min(long, u + 0.2), 0.06, soffit, -0.4, 0.06, "yY")
            if 0 < u < long: F.extrude("is_trim", [(u - 0.2, S + 3.2), (u + 0.2, S + 3.2), (u + 0.2, S + 3.98), (u, S + 4.1), (u - 0.2, S + 3.98)], 1.35, 1.52)
        for k in range(n):
            v = 0.06 if k == 0 else L[k - 1] + 0.12
            if k: F.box("is_wall", 0, long, v - 0.45, v + 1.0, -0.22, 0, F.ends); F.k.poly("is_cement", [F.p(-deep, v, -deep), F.p(long + deep, v, -deep), F.p(long, v, -0.2), F.p(0, v, -0.2)], (0, 1, 0))
            for p, q in zip([0.0] + sorted(at), sorted(at) + [long]):
                m = (p + q) / 2; F.quad("is_dark", m - 1.5, m - 0.2, v + 1.1, v + 2.3, -deep + 0.02); F.quad("door", m + 0.3, m + 1.2, v, v + 2.1, -deep + 0.02)


def stair(K, x, side, zs, zn, L):
    """Open stair in a re-entrant corner. x is the end wall it leans on, side the way it stands out (1 east, -1 west), zs the free
    side with the half landings, zn the side of the wing. Parapets are bare cement, steel bars close the openings above them."""
    W = 5.4; top = L[-1] + 0.12 + 2.45; y = lambda v: BASE + v; s = 1 if zs > zn else -1; mid = zs - s * 1.45; x1 = x + side * W; xm = x + side * W / 2
    B = lambda m, a, b, v0, v1, c, d, skip="": K.box(m, a, b, y(v0), y(v1), c, d, skip); hid = "x" if side > 0 else "X"
    floors = [0.12] + [v + 0.12 for v in L]; mids = [(a + b) / 2 for a, b in zip(floors, floors[1:])]
    B("is_cement_pale", x, x1, top - 1.15, top, zn, zs)                                                          # head wall and flat roof
    for a, b, c, d in ((x1 - side * 0.32, x1 + side * 0.03, zs - s * 0.32, zs + s * 0.03), (x1 - side * 0.32, x1 + side * 0.03, zn, zn + s * 0.35), (x, x + side * 0.35, zs - s * 0.32, zs + s * 0.03)): B("is_pier", a, b, -0.12, top - 1.13, c, d, "yY")
    for v in floors[1:]:                                                 # doors from the corridors behind
        c = x + side * W * 0.27; K.poly("is_dark", [(c - 0.55, y(v), zn + s * 0.02), (c + 0.55, y(v), zn + s * 0.02), (c + 0.55, y(v + 2.1), zn + s * 0.02), (c - 0.55, y(v + 2.1), zn + s * 0.02)], (0, 0, s))
    for k, (lo, m, hi) in enumerate(zip(floors, mids, floors[1:])):
        o = x1 - side * 0.12
        B("is_cement_pale", x, x1, m - 0.55, m + 0.85, zs, zs - s * 0.12, hid); B("is_cement", x, x1 - side * 0.12, m - 0.16, m, zs - s * 0.12, mid, "zZxX")       # half landing with its parapet
        B("is_cement_pale", o, x1, m - 0.55, m + 0.85, zs - s * 0.12, mid, "zZ")
        N = (side, 0, 0)                                                                                                                            # outer flight down to the floor below, its parapet seen from outside
        for q, nn in ((x1, N), (o, (-side, 0, 0))): K.poly("is_cement_pale", [(q, y(lo - 0.45), zn), (q, y(m - 0.55), mid), (q, y(m + 0.85), mid), (q, y(lo + 0.95), zn)], nn)
        K.poly("is_cement_pale", [(o, y(lo + 0.95), zn), (x1, y(lo + 0.95), zn), (x1, y(m + 0.85), mid), (o, y(m + 0.85), mid)], (0, 1, 0))
        K.poly("is_cement_pale", [(o, y(lo - 0.45), zn), (x1, y(lo - 0.45), zn), (x1, y(m - 0.55), mid), (o, y(m - 0.55), mid)], (0, -1, 0))
        for a, b, p, q in ((xm, o, lo, m), (x, xm, hi, m)):
            K.poly("is_cement", [(a, y(p), zn), (b, y(p), zn), (b, y(q), mid), (a, y(q), mid)], (0, 1, 0)); K.poly("is_cement", [(a, y(p - 0.2), zn), (b, y(p - 0.2), zn), (b, y(q - 0.2), mid), (a, y(q - 0.2), mid)], (0, -1, 0))
        with fine(K):                                                    # welded grid of flat bars, 0.36 m square, from parapet to parapet (photograph of 22 November 2025)
            up = (m + STOREY - 0.55) if k < len(mids) - 1 else top - 1.15; c, h = 0.36, 0.013
            def strip(p, q, r, t, n):                                    # flat bar seen from both sides
                for g in (1, -1): K.poly("is_grid", [(v[0] + n[0] * g * 0.005, v[1], v[2] + n[1] * g * 0.005) for v in (p, q, r, t)], (n[0] * g, 0, n[1] * g))      # apart, or both sides shade each other black
            z = zs - s * 0.06; lo_, hi_ = m + 0.85, up
            for i in range(1, round(W / c)): a = x + side * c * i; strip((a - h, y(lo_), z), (a + h, y(lo_), z), (a + h, y(hi_), z), (a - h, y(hi_), z), (0, 1))
            for i in range(1, round((hi_ - lo_) / c) + 1): v = lo_ + c * i - 0.1; strip((x, y(v - h), z), (x1, y(v - h), z), (x1, y(v + h), z), (x, y(v + h), z), (0, 1)) if v < hi_ - 0.05 else None
            X = x1 - side * 0.06; D_ = abs(zn - zs); fl = 1.45           # side: level part at the half landing, then down along the flight
            foot = lambda t: m + 0.85 - max(0.0, t - fl) / (D_ - fl) * (m - lo - 0.1); head = lambda t: min(top - 1.15, foot(t) + up - m - 0.85)
            for i in range(1, round(D_ / c)): t = c * i; q = zs - s * t; strip((X, y(foot(t)), q - h), (X, y(foot(t)), q + h), (X, y(head(t)), q + h), (X, y(head(t)), q - h), (1, 0))
            for i in range(-6, 8):
                v = m + 0.75 + c * i; ts = [t for t in np.linspace(0.0, D_, 40) if foot(t) < v < head(t)]
                if len(ts) > 2: p, q = zs - s * ts[0], zs - s * ts[-1]; strip((X, y(v - h), p), (X, y(v - h), q), (X, y(v + h), q), (X, y(v + h), p), (1, 0))
    col(K, *sorted((x, x1)), y(0), y(4), *sorted((zs, zn)))


def entrance(F, a, b, v0, vL, k):
    """Ground-floor bay of the east wing with the way in: folding steel gates in front of a dark hall."""
    K = F.k; u0, u1 = a + EDGE + FIN, b - EDGE - FIN; head = vL - 0.45; F.quad("is_wall", u0, u1, head, vL); F.bar("is_trim", a + EDGE - 0.02, b - EDGE + 0.02, vL, vL + 0.13, 0, OUT_LEDGE)
    F.quad("is_dark", u0, u1, 0.1, head, -0.9); K.poly("is_cement", [F.p(u0, 0.16, -0.9), F.p(u1, 0.16, -0.9), F.p(u1, 0.16, 0.3), F.p(u0, 0.16, 0.3)], (0, 1, 0)); K.poly("is_wall", [F.p(u0, head, -0.9), F.p(u1, head, -0.9), F.p(u1, head, 0), F.p(u0, head, 0)], (0, -1, 0))
    for u, s in ((u0, 1), (u1, -1)): K.poly("is_wall", [F.p(u, 0.1, -0.9), F.p(u, head, -0.9), F.p(u, head, 0), F.p(u, 0.1, 0)], (s * F.u[0], 0, s * F.u[1]))
    F.bar("is_cement", u0, u1, FOOT, 0.16, 0.05, 0.3, "eyY")
    with fine(K):
        n = 26
        for i in range(n + 1): u = u0 + 0.02 + (u1 - u0 - 0.04) * i / n; F.bar("is_gate", u - 0.012, u + 0.012, 0.2, head - 0.05, -0.12, -0.10, "yY")
        for i in range(0, n, 2):
            u = u0 + 0.02 + (u1 - u0 - 0.04) * i / n; w = 2 * (u1 - u0 - 0.04) / n
            for j in range(5): v = 0.3 + j * (head - 0.6) / 5; h = (head - 0.6) / 5; F.quad3("is_gate", [(u, v, -0.095), (u + 0.02, v, -0.095), (u + w, v + h, -0.095), (u + w - 0.02, v + h, -0.095)])
        F.bar("is_gate", u0, u1, head - 0.07, head, -0.14, -0.06, "e"); F.bar("is_gate", (u0 + u1) / 2 - 0.03, (u0 + u1) / 2 + 0.03, 0.2, head - 0.05, -0.13, -0.07, "yY")


def grille(F, a, b, vL):
    """Welded bars in front of a ground-floor window."""
    u0, u1, lo, hi = a + EDGE + 0.05, b - EDGE - 0.05, vL - 2.38, vL - 0.25; n = round((u1 - u0) / 0.17)
    with fine(F.k):
        for i in range(n + 1): u = u0 + (u1 - u0) * i / n; F.bar("is_grille", u - 0.008, u + 0.008, lo, hi, 0.125, 0.141, "yY")
        for t in (0.0, 0.34, 0.68, 1.0): v = lo + (hi - lo) * t; F.bar("is_grille", u0 - 0.03, u1 + 0.03, v - 0.013, v + 0.013, 0.112, 0.127, "e")


def spout(F, u, soffit):
    """Rain pipe in the narrow strip beside a pier, with its shoe and brackets."""
    x, z = F.p(u, 0, 0.085)[::2]; K = F.k; y = F.o[1]; K.cyl("is_pipe", (x, z), 0.048, y + 0.25, y + soffit, 10, caps=False); K.tube("is_pipe", F.p(u, 0.27, 0.085), F.p(u, 0.12, 0.30), 0.048, 8)
    with fine(K):
        for i in range(int(soffit // 2.4) + 1): K.cyl("is_pipe", (x, z), 0.062, y + 0.6 + i * 2.4, y + 0.68 + i * 2.4, 10)


def hang(K, a, b, sag, r=0.007, n=7, mat="is_cable"):
    """Cable between two points."""
    a, b = np.array(a, float), np.array(b, float); P = [a + (b - a) * t - np.array([0, sag * 4 * t * (1 - t), 0]) for t in np.linspace(0, 1, n + 1)]
    for p, q in zip(P, P[1:]): K.tube(mat, p, q, r, 3)


def services(F, us, n, L, soffit, rng, pipes, conduit=()):
    """Rain pipes beside every few piers, a conduit clipped along the lowest ledge and cables that tenants of the wall left behind."""
    K = F.k
    for i in pipes: spout(F, us[i] + PIER / 2 + 0.13, soffit)
    with fine(K):
        if conduit:
            i, j = conduit; v = L[0] - 0.07; K.tube("is_pipe", F.p(us[i], v, OUT_PIER + 0.035), F.p(us[j], v, OUT_PIER + 0.035), 0.022, 6)
            for k in range(i, j + 1): F.box("is_strut", us[k] - 0.035, us[k] + 0.035, v - 0.035, v + 0.035, OUT_PIER, OUT_PIER + 0.065)
            for k in range(i + 1, j, 2): u = us[k] + PIER / 2 + 0.02; K.tube("is_pipe", F.p(u, v, OUT_PIER + 0.03), F.p(u, v - 1.1, 0.02), 0.014, 5)
        for k in range(max(2, len(us) // 4)):
            i = rng.randrange(1, len(us) - 1); f = rng.randrange(n - 1); v = L[f] + rng.uniform(0.25, 0.8); m = rng.choice((1, 1, 2)); j = min(len(us) - 1, i + m)
            hang(K, F.p(us[i], v, OUT_PIER + 0.01), F.p(us[j], v + rng.uniform(-0.3, 0.3), OUT_PIER + 0.01), rng.uniform(0.15, 0.4))
            u = us[i] - PIER / 2 - 0.012; K.tube("is_cable", F.p(u, L[f] + 0.1, 0.30), F.p(u, L[min(f + 1, n - 2)] + 1.0, 0.30), 0.007, 3)


def board(F, u, v, w, h, paper):
    """Notice board behind glass doors, with papers nobody can read from here."""
    F.box("is_boardframe", u - w / 2, u + w / 2, v, v + h, 0.0, 0.07, F.back); F.quad(paper, u - w / 2 + 0.06, u + w / 2 - 0.06, v + 0.06, v + h - 0.06, 0.080, UV); F.bar("is_boardframe", u - 0.015, u + 0.015, v + 0.06, v + h - 0.06, 0.07, 0.085, "yY")


def papers(seed):
    """Cork board with pinned sheets."""
    r = random.Random(seed); im = Image.new("RGB", (640, 400), (150, 118, 78)); d = ImageDraw.Draw(im)
    for _ in range(2600): x, y = r.randrange(640), r.randrange(400); c = r.randrange(-22, 22); d.point((x, y), (150 + c, 118 + c, 78 + c))
    for i in range(11):
        w = r.choice((92, 92, 128)); h = 128 if w == 92 else 92; x, y = 18 + (i % 6) * 102 + r.randrange(-6, 6), 20 + (i // 6) * 190 + r.randrange(-8, 30); t = r.choice(((236, 234, 226), (236, 234, 226), (226, 220, 170), (196, 214, 226), (228, 196, 190)))
        d.rectangle((x + 3, y + 3, x + w + 3, y + h + 3), (108, 84, 55)); d.rectangle((x, y, x + w, y + h), t); d.rectangle((x + 10, y + 8, x + w - 10, y + 16), tuple(int(v * 0.45) for v in t))
        for j in range(int((h - 34) / 7)): d.line((x + 10, y + 25 + j * 7, x + w - 10 - r.randrange(0, 40), y + 25 + j * 7), tuple(int(v * 0.62) for v in t), 2)
    return im


def shop():
    """Shelves of a canteen stall: jars, bottles, packs and strips of sachets, without any lettering."""
    r = random.Random(12); W, H = 1200, 760; im = Image.new("RGB", (W, H), (98, 88, 74)); d = ImageDraw.Draw(im); tones = ((196, 60, 44), (214, 164, 60), (228, 222, 204), (72, 116, 70), (60, 92, 140), (146, 88, 52), (204, 120, 58), (170, 176, 176), (120, 52, 44))
    for k in range(4):
        y = 190 + k * 180; x = 10
        d.rectangle((0, y - 168, W, y), (70, 62, 52)); d.rectangle((0, y, W, y + 12), (150, 138, 116)); d.rectangle((0, y + 12, W, y + 20), (52, 46, 38))
        while x < W - 30:
            t = r.choice(tones); kind = r.random(); n = r.randint(2, 6)
            for _ in range(n):
                v = tuple(max(0, min(255, c + r.randint(-14, 14))) for c in t)
                if kind < 0.4: w, h = 26, 92; d.rectangle((x, y - h + 24, x + w, y), v); d.polygon([(x + 2, y - h + 24), (x + w - 2, y - h + 24), (x + w - 8, y - h + 6), (x + 8, y - h + 6)], v); d.rectangle((x + 8, y - h - 2, x + w - 8, y - h + 6), (225, 222, 214))
                elif kind < 0.75: w, h = 48, r.choice((70, 96, 118)); d.rectangle((x, y - h, x + w, y), v); d.rectangle((x + 6, y - h * 0.72, x + w - 6, y - h * 0.38), tuple(min(255, int(c * 0.45 + 140)) for c in v))
                else: w, h = 40, 66; d.rounded_rectangle((x, y - h, x + w, y), 8, v); d.rectangle((x + 4, y - h - 9, x + w - 4, y - h + 2), (190, 60, 50))
                x += w + r.randint(2, 6)
                if x > W - 30: break
            x += r.randint(6, 40)
    for x in range(20, W, 64):                                               # sachets hanging from the top
        if r.random() < 0.7:
            t = r.choice(tones)
            for i in range(r.randint(2, 5)): d.rectangle((x, 4 + i * 34, x + 30, 34 + i * 34), tuple(max(0, c - i * 6) for c in t)); d.line((x, 34 + i * 34, x + 30, 34 + i * 34), (230, 226, 214), 2)
    return im.filter(ImageFilter.GaussianBlur(1.6))


def pebbles(n=768, seed=6):
    """One square metre of pebble-dash: rounded stones in brick red, rose and cream on pale mortar."""
    r = random.Random(seed); im = Image.new("RGB", (n, n), (203, 186, 172)); d = ImageDraw.Draw(im); tones = ((150, 84, 70), (176, 112, 94), (196, 140, 122), (214, 176, 158), (226, 208, 190), (128, 78, 66), (188, 128, 106))
    for _ in range(5200):
        x, y, a, b = r.randrange(n), r.randrange(n), r.uniform(4, 9), r.uniform(4, 7); t = tuple(c + r.randint(-14, 14) for c in r.choice(tones)); k = tuple(int(c * 0.62) for c in t)
        for i in (0, -n):
            for j in (0, -n): d.ellipse((x + i - a, y + j - b + 2, x + i + a, y + j + b + 2), k); d.ellipse((x + i - a, y + j - b, x + i + a, y + j + b), t)
    return Image.blend(im.filter(ImageFilter.GaussianBlur(0.8)), Image.new("RGB", im.size, (232, 208, 196)), 0.42)      # washed out by the weather


look.define("is_pebble", "image", "#f2ece6", image=picture("is_pebble", pebbles()), roughness=0.9)
look.define("is_shop", "image", "#b5aea2", image=picture("is_shop", shop()))
for _i in range(3): look.define(f"is_papers_{_i}", "image", "#ffffff", image=picture(f"is_papers_{_i}", papers(40 + _i)))


def grid(u0, u1, bays):
    """Pier axes for bays of the given relative widths between two outer corners."""
    t = (u1 - u0 - PIER) / sum(bays); p = [u0 + PIER / 2]
    for w in bays: p.append(p[-1] + w * t)
    return p


def block(K, zc, n, seed):
    """One school block of n storeys around z = zc."""
    x0, x1 = RX["w1"], RX["e1"]; long = x1 - x0; us = grid(0, long, [1] * 22); L = [FIRST + STOREY * k for k in range(n - 1)]; S = L[-1]; soffit = S + SOFFIT
    pale, pink = "is_frame_pale", "is_frame"; lower = 3 if n == 5 else 2
    outer = ["milk"] * lower + ["drawn"] * (n - lower); inner = ["frost"] * 2 + ["clear"] * (n - 2); s = 1 if n == 5 else -1      # s: the side away from the lawn
    louvre = lambda F, a, b, v0, vL, k: rect_storey(F, a, b, v0, vL, random.Random(k), "louvre", pale, None) if k < n - 1 else arch_storey(F, a, b, S, soffit, random.Random(k), "louvre", pale, None)
    for side in (1, -1):
        F = Wall(K, (x0 if side > 0 else x1, BASE, zc + side * WZ), "Z" if side > 0 else "z"); away = side == s
        field = away and n == 4                                          # towards the open field: bays counted from the east, 11 to 18 stand in the photograph of 28 February 2026
        now = dict(units={(11, 3): 4, (12, 3): 2, (13, 3): 3, (14, 3): (1, 6), (15, 3): 5, (16, 3): 3, (17, 3): 3, (18, 3): 3}, old={15: 9.05, 16: 8.97, 18: 9.15}) if field else {}
        VARIED[0] = not field
        if not away: t = random.Random(seed + 77 + side); now = dict(units={(i, k): t.choice((1, 2, 3, 4, 5)) if t.random() > 0.05 else None for i in range(22) for k in range(n)})      # towards the lawn no two bays are alike
        # the bay at the east end lights the stair hall and has louvres instead of rooms with units
        facade(F, us, n, ["slate"] * 3 + [lambda i: "slate" if i in (2, 5, 6, 11, 12, 20) else "patch"] if field else outer if away else inner, [pale] * n if away else [pink] * n, 0.96 if away else 0.95, seed=seed + side, special={((21 if side > 0 else 0), None): louvre, **({(11, 0): entrance} if n == 5 else {})} if away else None, slots=(2, 4) if field else (2, 5) if away else (3,), **now)
        VARIED[0] = True; rng = random.Random(seed + 40 * side); None if field else services(F, us, n, L, soffit, rng, (3, 8, 13, 18) if away else (5, 11, 17), (4, 19) if not away and n == 5 else (12, 20) if away and n == 5 else ())
        if away and n == 5:                                              # the side towards the canteen
            for i in (0, 1, 2, 5, 6, 9, 10, 12, 14, 17, 20, 21): grille(F, us[i], us[i + 1], L[0])
    # ends of the main block, solid beside the stairs
    for x, f, g in ((x1, "X", RX["ewall"]), (x0, "x", RX["wwall"])):
        for sg in (1, -1):
            z0, z1 = zc + sg * WZ, zc + sg * WGW; F = Wall(K, (x, BASE, max(z0, z1) if f == "X" else min(z0, z1)), f); w = abs(z0 - z1); a = 0 if (sg > 0) == (f == "X") else w - 1.5; F.quad("is_pier", *((1.5, w) if a == 0 else (0, a)), 0, soffit)
            F.quad("is_pebble", a, a + 1.5, PLINTH, soffit, 0.0, [(0, 0), (1.5, 0), (1.5, soffit - PLINTH), (0, soffit - PLINTH)]); F.bar("is_plinth", a, a + 1.5, FOOT, PLINTH, 0, 0.05, "y")
            # sides of the wing: hidden by the stair in the east, two bays free in the west
            G = Wall(K, (min(x, g) if sg > 0 else max(x, g), BASE, z1), "Z" if sg > 0 else "z"); wide = abs(g - x)
            if f == "x":
                p = [0.0, wide - 5.4] if sg > 0 else [5.4, wide]; ax = grid(*p, [1, 1]); facade(G, ax, n, outer, [pale] * n, 0.6, seed=seed + 11 * sg, beams=False)
                q = (wide - 5.4, wide) if sg > 0 else (0, 5.4); G.quad("is_pier", *q, 0, soffit)
            else: G.quad("is_pier", 0, wide, 0, soffit)
            for u in ((0.9, 3.7) if f == "X" else (1.0, 5.4, 9.2, 12.4)):
                u = u if (sg > 0) == (f == "X") else wide - u; beam_end(G, u, S, 0.88); G.bar("is_pier", u - PIER / 2, u + PIER / 2, S + 3.18, soffit - 0.1, 0, 0.76, "Y")
            stair(K, x, 1 if f == "X" else -1, zc + sg * (WZ - 1.5), z1, L)
        F = Wall(K, (g, BASE, zc + WGW if f == "X" else zc - WGW), f); ax = grid(0, 2 * WGW, [0.65, 1, 1, 1, 0.65])
        facade(F, ax, n, ["clear"] * n, [pale] * n, 0.0, seed=seed + (5 if f == "X" else 6), special={(2, 0): entrance})
        for i in (0, 1, 3, 4): grille(F, ax[i], ax[i + 1], L[0])
        services(F, ax, n, L, soffit, random.Random(seed + ord(f)), (1, 4))
    # roof line: wall outline and roof outline with matching corners
    def outline(w0, e0, ww, ee, h, g): return [(w0, zc - h), (e0, zc - h), (e0, zc - g), (ee, zc - g), (ee, zc + g), (e0, zc + g), (e0, zc + h), (w0, zc + h), (w0, zc + g), (ww, zc + g), (ww, zc - g), (w0, zc - g)]
    y0, y1 = BASE + S + BOARD[0], BASE + S + BOARD[1]
    eaves(K, outline(RX["w0"], RX["e0"], RX["ww"], RX["ee"], HZ, WGZ), outline(x0, x1, RX["wwall"], RX["ewall"], WZ, WGW), y0, y1, BASE + soffit)
    for a, b in (RX["c1"], RX["c2"]):
        q = lambda e: [(a - e, zc - CZ - e), (b + e, zc - CZ - e), (b + e, zc + CZ + e), (a - e, zc + CZ + e)]; eaves(K, q(0), q(1.55), y0, y1, BASE + soffit); court(K, a, b, zc, n, L, S, soffit)
    roof(K, zc, y1)
    p = OUT_PIER                                                         # people are stopped at the face of the piers
    col(K, x0, x1, BASE, BASE + 6, zc - WZ - p, zc + WZ + p); col(K, RX["wwall"] - p, RX["ewall"] + p, BASE, BASE + 6, zc - WGW - 0.1, zc + WGW + 0.1)


# ------------------------------------------------------------------ ramp tower
def sheet(K, mat, A, B, hint):
    """Band of quads between two lines with equally many points; hint is a normal or a function of the segment number."""
    for i, (a, b, c, d) in enumerate(zip(A, A[1:], B[1:], B)):
        if max(math.dist(a[::2], b[::2]), math.dist(c[::2], d[::2])) < 1e-3: continue
        q = [p for j, p in enumerate((a, b, c, d)) if math.dist(p, (a, b, c, d)[j - 1]) > 1e-4]
        if len(q) > 2: K.poly(mat, q, hint(i) if callable(hint) else hint)


TX = dict(w=-135.45, e=-116.95, n=-56.85, s=-41.6, hall=-120.8)       # ramp tower: parapet faces and the hall that links the two blocks
DECK = 14.92                                                          # south edge of the roof deck; it falls with the ramp to 14.07 in the north


HALL = (0.57, 3.33, 6.42, 10.75, 15.08, 18.17, 20.93)                  # pier axes of the hall's east front, counted from A's corner (z -37.75) to B


def hall_front(K, lv):
    """The hall between A and B as the lane shows it (photograph of 22 November 2025): five storeys flush with the ends of the two blocks, an open ground floor for cars, cement
    bands over it and under the top storey, pointed windows in the fourth, a flat roof. Two wide bays in the middle, narrower ones beside them, a plain window next to each block.
    The southern half was seen, the northern half mirrors it; roof slab and top storey follow the satellite view."""
    e, hall = TX["e"], TX["hall"]; z0, z1 = -37.75, -59.25; F = Wall(K, (e, BASE, z0), "X"); us = HALL; long = z0 - z1; L2, L3, L4 = (FIRST + STOREY * k for k in (1, 2, 3)); rng = random.Random(2511); pale = "is_frame_pale"
    band, upper, top, low, cut = (3.42, 4.30), (14.12, 14.74), 17.15, L3 + SOFFIT, 19.55                 # the front stops below the eaves of B, whose roof begins at u = cut
    B = Wall(K, (e - 0.3, BASE, z1), "x"); inside = lambda a, b, v0, v1: B.quad("is_core", long - b, long - a, v0, v1)      # the same wall from behind, seen from the lawn through the ramp
    for i, u in enumerate(us):
        w = PIER / 2; hi = low if u > cut else top
        F.box("is_pier", u - w, u + w, 0.30, band[0] - 0.67, -0.30, OUT_PIER, "yY"); F.box("is_plinth", u - w - 0.07, u + w + 0.07, FOOT, 0.30, -0.37, OUT_PIER + 0.07, "y"); F.bar("is_pier", u - w, u + w, band[1], hi, 0, OUT_PIER, "yY"); col(K, e - 0.4, e + OUT_PIER, BASE, BASE + 3, z0 - u - w - 0.1, z0 - u + w + 0.1)
    F.box("is_wall", us[0] - 0.2, us[-1] + 0.2, band[0] - 0.67, band[0], -0.30, 0.0, "Y"); F.box("is_cement", us[0] - 0.2, us[-1] + 0.2, band[0], band[1], 0, OUT_PIER + 0.06, F.back)
    F.quad("is_wall", 0, us[0] - PIER / 2, 0, top); F.quad("is_wall", us[-1] + PIER / 2, long, 0, low)
    for i, (a, b) in enumerate(zip(us, us[1:])):
        wide = 0 < i < 5; u0, u1 = a + EDGE, b - EDGE; hi = low if i == 5 else top
        for p, q in ((a + PIER / 2, u0), (u1, b - PIER / 2)): F.quad("is_wall", p, q, band[1], hi if q < cut else low)
        for p in (u0, u1 - FIN): F.bar("is_trim", p, p + FIN, band[1], L3 + 2.20 if wide else L4 - 0.21, 0, OUT_FIN, "y")
        rect_storey(F, a, b, band[1], L2, rng, "clear", pale, None); rect_storey(F, a, b, L2 + 0.13, L3, rng, "clear", pale, None)
        if wide:
            arch_storey(F, a, b, L3, upper[0], rng, "clear", pale, None); F.bar("is_cement", a + PIER / 2, b - PIER / 2, *upper, 0, 0.42, "e"); rect_storey(F, a, b, upper[1], top, rng, "clear", pale, None, False)
        else: rect_storey(F, a, b, L3 + 0.13, L4, rng, "clear", pale, None, False); F.bar("is_trim", u0 + FIN, u1 - FIN, L4 - 0.33, L4 - 0.21, 0, OUT_FIN, "e"); [F.quad("is_wall", g, g + FIN, L4 - 0.24, L4) for g in (u0, u1 - FIN)]; F.quad("is_wall", u0, u1 if i == 0 else min(u1, cut), L4, top); (F.quad("is_wall", cut, u1, L4, low) if i == 5 and cut < u1 else None)
        # behind: solid between the windows, open where they are
        inside(a, u0 + FIN, lv[1], top if i < 5 else low); inside(u1 - FIN, b, lv[1], top if i < 5 else low); v = lv[1]
        for h in (L2, L3): inside(u0 + FIN, u1 - FIN, v, h - 2.22); v = h - 0.33
        if wide:
            c = (a + b) / 2; hw = (u1 - u0) / 2 - FIN; inside(u0 + FIN, u1 - FIN, v, L3 + 1.20); A = arch(hw, L3 + 2.21, L3 + 2.71 + 0.56 * min(1.0, (hw + FIN) / 1.7), 0.47)
            for (g, h), (k, l) in zip(A, A[1:]): B.poly("is_core", [(long - c + g, h), (long - c + k, l), (long - c + k, top - 2.22), (long - c + g, top - 2.22)])
            inside(u0 + FIN, u1 - FIN, top - 0.33, top)
        else: inside(u0 + FIN, u1 - FIN, v, L4 - 2.22); inside(u0 + FIN, u1 - FIN, L4 - 0.33, top if i == 0 else low)
    # floors, ground floor with its back wall and the slab of the roof with a low upstand
    for k in (2, 3): K.box("is_cement", hall, e, BASE + lv[k] - 0.3, BASE + lv[k], z1, z0, "xXzZ")
    K.box("is_cement", hall, e, BASE + lv[1] - 0.32, BASE + lv[1], z1, z0, "xXzZ"); K.box("is_cement", hall, e, BASE + L4 - 0.18, BASE + L4 + 0.12, -57.3, z0, "xXzZ"); K.poly("is_cement", [(hall, BASE + 0.08, z1), (e + 0.3, BASE + 0.08, z1), (e + 0.3, BASE + 0.08, z0), (hall, BASE + 0.08, z0)], (0, 1, 0)); K.box("is_cement", e + 0.1, e + 0.3, BASE - 0.4, BASE + 0.08, z1, z0, "yYx")
    G = Wall(K, (hall, BASE, TX["s"]), "X"); w = TX["s"] - TX["n"]; G.quad("is_inner", 0, w, 0.08, lv[1] - 0.32); G.quad("is_dark", 5.2, 6.7, 0.08, 2.25, 0.01); G.bar("is_frame_pale", 5.12, 6.78, 2.25, 2.33, 0, 0.05); [G.bar("is_frame_pale", u, u + 0.08, 0.08, 2.25, 0, 0.05, "yY") for u in (5.12, 6.70)]
    zs = (-57.30, -40.95); x0, x1 = hall - 0.5, e + 1.45; K.box("is_cement_pale", x0, x1, BASE + top, BASE + top + 0.42, *zs); y = BASE + top + 0.42
    for a, b, c, d in ((x0, x1, zs[0], zs[0] + 0.15), (x0, x1, zs[1] - 0.15, zs[1]), (x1 - 0.15, x1, zs[0] + 0.15, zs[1] - 0.15), (x0, x0 + 0.15, zs[0] + 0.15, zs[1] - 0.15)): K.box("is_cement_pale", a, b, y, y + 0.35, c, d, "y")
    H = Wall(K, (hall, BASE, -57.3), "x"); H.quad("is_wall", 0, z0 + 57.3, 14.0, top); N_ = Wall(K, (e, BASE, -57.3), "z"); N_.quad("is_wall", 0, e - hall, 14.0, top); S_ = Wall(K, (hall, BASE, zs[1]), "Z"); S_.quad("is_wall", 0, e - hall, top - 0.05, top)


def tower(K):
    """Open ramp with a rounded west front between A and B. Each turn climbs one storey: west along the north side, round the front
    and back east along the south side to a hall with windows, from which both blocks are reached. Heights, columns and the slope of 6 in
    100 along the front are read from fac8.jpg, the outline from the satellite view."""
    w, e, n, s, hall = (TX[k] for k in ("w", "e", "n", "s", "hall")); W = 3.0; ra, rb = 3.8, 2.3; F0 = 0.12; lv = [F0] + [FIRST + STOREY * k + 0.12 for k in range(4)]
    O, I = [], []                                                       # outer and inner edge of the ramp, same number of points
    for t in np.linspace(0, 1, 5): x = hall + (w + ra - hall) * t; O.append((x, n)); I.append((x, n + W))
    for t in np.linspace(0, math.pi / 2, 10)[1:]: O.append((w + ra - ra * math.sin(t), n + ra - ra * math.cos(t))); I.append((w + ra - (ra - W) * math.sin(t), n + ra - (ra - W) * math.cos(t)))
    for t in np.linspace(0, 1, 4)[1:]: z = n + ra + (s - rb - n - ra) * t; O.append((w, z)); I.append((w + W, min(z, s - W)))
    for t in np.linspace(0, math.pi / 2, 8)[1:]: O.append((w + rb - rb * math.cos(t), s - rb + rb * math.sin(t))); I.append((w + W, s - W))
    for t in np.linspace(0, 1, 5)[1:]: x = w + rb + (hall - w - rb) * t; O.append((x, s)); I.append((max(x, w + W), s - W))
    run = np.cumsum([0] + [math.dist(a, b) for a, b in zip(O, O[1:])]); f0, f1 = run[4] + 1.9, run[-5] - 1.3       # the outer columns of the front
    climb = [float(np.interp(r, [0, f0, f1, run[-1]], [0, 0.88, 1.83, STOREY])) for r in run]                       # height gained since the hall
    out = lambda i: (O[i][1] - O[i + 1][1], 0, O[i + 1][0] - O[i][0])
    inn = lambda i: tuple(-v for v in out(i))
    def off(d):                                                         # outer edge moved outwards by d
        r = []
        for i, (x, z) in enumerate(O):
            k = [np.array(out(j)) for j in (i - 1, i) if 0 <= j < len(O) - 1]; m = sum(v / np.linalg.norm(v) for v in k); m = m / np.linalg.norm(m); r.append((x + m[0] * d, z + m[2] * d))
        return r
    def at(line, f): return [(x, BASE + f(c), z) for (x, z), c in zip(line, climb)]
    E = off(0.34); N1 = off(-0.12); J = [(x + (a - x) * 0.04, z + (b - z) * 0.04) for (x, z), (a, b) in zip(I, O)]
    roof_y = lambda c: DECK - 0.85 * (1 - min(1.0, max(0.0, (c - 0.88) / 0.95)))                                 # follows the ramp along the front
    sheet(K, "is_cement_pale", at(O, lambda c: -0.12), at(O, lambda c: F0 + c - 0.12), out)                       # closed foot under the first turn
    for k in range(4):
        y = lambda c: lv[k] + min(c, lv[min(k + 1, 4)] - lv[k]) if k < 3 else min(lv[3] + c, 13.1)
        up = (lambda c: min(lv[k + 1] + c, 13.1) - 0.12) if k < 3 else (lambda c: roof_y(c) - 0.24)
        sheet(K, "is_cement", at(O, y), at(I, y), (0, 1, 0)); sheet(K, "is_cement", at(O, lambda c: y(c) - 0.2), at(I, lambda c: y(c) - 0.2), (0, -1, 0))
        sheet(K, "is_trim", at(E, lambda c: y(c) - 0.13), at(E, y), out)                                          # thin ledge at the foot of the parapet
        sheet(K, "is_trim", at(O, y), at(E, y), (0, 1, 0)); sheet(K, "is_trim", at(O, lambda c: y(c) - 0.13), at(E, lambda c: y(c) - 0.13), (0, -1, 0))
        sheet(K, "is_pier", at(O, y), at(O, lambda c: y(c) + 1.12), out); sheet(K, "is_pier", at(N1, y), at(N1, lambda c: y(c) + 1.12), inn); sheet(K, "is_pier", at(O, lambda c: y(c) + 1.12), at(N1, lambda c: y(c) + 1.12), (0, 1, 0))
        deep = 0.66 if k < 3 else 0.38                                  # edge beam over the opening
        sheet(K, "is_wall", at(O, lambda c: up(c) - deep), at(O, up), out); sheet(K, "is_wall", at(O, lambda c: up(c) - deep), at(N1, lambda c: up(c) - deep), (0, -1, 0)); sheet(K, "is_wall", at(N1, lambda c: up(c) - deep), at(N1, up), inn)
        sheet(K, "is_core", at(I, y), at(I, lambda c: y(c) + 1.0), out); sheet(K, "is_core", at(J, y), at(J, lambda c: y(c) + 1.0), out)
    # columns stand in front of the parapets, five of them on the front
    cap = lambda z: BASE + DECK - 0.85 * min(1.0, max(0.0, (-43.0 - z) / 12.0)) - 0.45                            # up into the beam under the deck
    for x, z, a, b in [(w, zz, 0.17, 0.24) for zz in (-52.93, -49.23, -45.53)] + [(x, zz, 0.24, 0.17) for x in (w + ra + 0.4, w + ra + 4.9, w + ra + 9.4) for zz in (n, s)]:
        K.box("is_pier", x - a, x + a, BASE - 0.12, cap(z), z - b, z + b, "yY")
    for cx, cz, r, t in ((w + ra, n + ra, ra, math.radians(62)), (w + rb, s - rb, rb, math.radians(-60))):          # and on the two rounded corners
        x, z = cx - r * math.cos(t), cz - r * math.sin(t); d = math.degrees(math.atan2(z - cz, x - cx))
        with K.transform(turned(x, z, d)): K.box("is_pier", -0.2, 0.17, BASE - 0.12, cap(z), -0.24, 0.24, "yY")
    for x, z in ((w + W + 0.3, n + W + 1.2), (w + W + 0.3, s - W - 0.3), (hall - 5, n + W + 0.3), (hall - 5, s - W - 0.3)): K.box("is_core", x - 0.2, x + 0.2, BASE, BASE + DECK - 1.2, z - 0.2, z + 0.2, "yY")
    C = Wall(K, (hall - 0.1, BASE, n + W), "x"); long = s - n - 2 * W   # core wall with one opening on every floor, through which a wide window of the hall shines
    for k in range(1, 4):
        lo, hi = lv[k], lv[k + 1]
        for a, b, v0, v1 in ((0, 1.1, lo, hi), (4.5, long, lo, hi), (1.1, 4.5, lo, lo + 0.9), (1.1, 4.5, lo + 2.6, hi)): C.quad("is_core", a, b, v0, v1)
        for a in (-W, long):
            for b, c, v0, v1 in ((0, 0.7, lo, hi), (W - 0.7, W, lo, hi), (0.7, W - 0.7, lo + 2.3, hi)): C.quad("is_core", a + b, a + c, v0, v1)
        C.quad("is_dark", -W + 0.7, -0.7, lo, lo + 2.3)                  # the northern doorways stay dark in the photograph
    C.quad("is_core", -W, long + W, 0, lv[1])
    # deck: sloping along the front, level behind; pale edge with a trough
    T0, T1, T2 = off(0.46), off(0.0), off(-0.62); top = lambda c: roof_y(c); tr = lambda c: roof_y(c) + 0.16
    sheet(K, "is_trim", at(T0, lambda c: top(c) - 0.24), at(T0, tr), out); sheet(K, "is_trim", at(T0, lambda c: top(c) - 0.24), at(T1, lambda c: top(c) - 0.24), (0, -1, 0)); sheet(K, "is_cement_pale", at(T0, tr), at(off(0.34), tr), (0, 1, 0))
    sheet(K, "is_cement_pale", at(off(0.34), top), at(off(0.34), tr), inn); sheet(K, "is_cement", at(off(0.34), top), at(T2, top), (0, 1, 0)); sheet(K, "is_cement", at(N1, lambda c: top(c) - 0.24), at(T2, lambda c: top(c) - 0.24), (0, -1, 0))
    yn, ys = BASE + DECK - 0.85, BASE + DECK; inner = off(-0.62)
    a = [(x, BASE + top(c), z) for (x, z), c in zip(inner, climb)]; b = [(hall + 0.0 if x > hall - 0.01 else x + (hall - x) * 0.55, BASE + top(c), min(max(z, n + 4.2), s - 4.2)) for (x, z), c in zip(inner, climb)]
    sheet(K, "is_cement", a, b, (0, 1, 0)); sheet(K, "is_cement", [(p[0], p[1] - 0.24, p[2]) for p in a], [(p[0], p[1] - 0.24, p[2]) for p in b], (0, -1, 0))
    for y, up_ in ((0.0, 1), (-0.25, -1)): K.poly("is_cement", [(-126.0, yn + y, n + 4.2), (hall, yn + y, n + 4.2), (hall, ys + y, s - 4.2), (-126.0, ys + y, s - 4.2)], (0, up_, 0))
    hall_front(K, lv)
    with fine(K):                                                       # a blue sheet on the foot wall, in fac8.jpg
        H = Wall(K, (w, BASE, -47.1), "x"); H.quad3("is_tarp_blue", [(0.0, 0.40, 0.05), (0.85, 0.34, 0.07), (0.92, 1.05, 0.03), (0.08, 1.12, 0.03)]); H.quad3("is_tarp_blue", [(0.78, 0.34, 0.072), (1.12, 0.52, 0.09), (1.05, 0.98, 0.04), (0.9, 1.05, 0.032)])
    # west side of the passages to B and A above the two ways through, each floor with one window
    for z0, z1, up_ in ((-59.25, n, 3), (s, -37.75, 4)):
        for k in range(1, up_ + 1):
            y = lv[k]; H = Wall(K, (hall, BASE, z0), "x"); t = z1 - z0; hi = y + (STOREY - 0.35 if k < up_ else 3.1)
            for g in (H, Wall(K, (hall + 0.15, BASE, z1), "X")):
                for a, b, v0, v1 in ((0, t, y - 0.35, y + 1.0), (0, 0.35, y + 1.0, y + 2.3), (t - 0.35, t, y + 1.0, y + 2.3), (0, t, y + 2.3, hi)): g.quad("is_wall", a, b, v0, v1)
            H.bar("is_trim", 0.3, t - 0.3, y + 0.9, y + 1.0, -0.15, 0.08, "e")
            with fine(K):
                for i in range(4): a = 0.35 + (t - 0.7) * i / 3; H.bar("is_frame_pale", a - 0.03, a + 0.03, y + 1.0, y + 2.3, -0.10, -0.05, "yY")
                for i in range(4): v = y + 1.03 + 1.24 * i / 3; H.bar("is_frame_pale", 0.35, t - 0.35, v - 0.02, v + 0.02, -0.09, -0.06, "e")
    # hut on the deck: walls, broad dark eave board, low hipped roof that runs on down to B
    x0, x1, z0, z1, ye = -132.4, -120.4, -53.6, -43.6, BASE + 16.85; zr, h = -48.6, 0.8
    a, b, c, m, d, hi = x0 + 0.9, x1 - 0.9, z0 + 0.8, -45.7, z1 - 0.8, ye - 0.5                                    # its walls stand on the sloping deck
    front = [(z, BASE + top(k)) for (_, z), k in zip(inner, climb)][4:-4]; low = [(z, float(np.interp(z, *zip(*front))) - 0.1) for z in np.linspace(c, d, 9)]
    sheet(K, "is_wall", [(a, y, z) for z, y in low], [(a, hi, z) for z, y in low], (-1, 0, 0))
    K.poly("is_wall", [(b, yn - 0.1, c), (b, ys - 0.1, m), (b, hi, m), (b, hi, c)], (1, 0, 0)); K.poly("is_wall", [(b, ys - 0.1, m), (b, ys - 0.1, d), (b, hi, d), (b, hi, m)], (1, 0, 0))
    for z, y0, sg in ((c, yn, -1), (d, ys - 0.1, 1)): K.poly("is_wall", [(a, y0, z), (b, y0, z), (b, hi, z), (a, hi, z)], (0, 0, sg))
    K.box("is_fascia", x0, x1, ye - 0.72, ye, z0, z1, "Y")
    slope(K, "roof_white", [(x0, ye, z1), (x1, ye, z1), (x1 - 2.7, ye + h, zr), (x0 + 2.7, ye + h, zr)]); slope(K, "roof_white", [(x1, ye, z0), (x0, ye, z0), (x0 + 2.7, ye + h, zr), (x1 - 2.7, ye + h, zr)])
    slope(K, "roof_white", [(x0, ye, z0), (x0, ye, z1), (x0 + 2.7, ye + h, zr)]); slope(K, "roof_white", [(x1, ye, z1), (x1, ye, z0), (x1 - 2.7, ye + h, zr)])
    for g in ((x0, z0, x0 + 2.7), (x0, z1, x0 + 2.7), (x1, z0, x1 - 2.7), (x1, z1, x1 - 2.7)): ribbon(K, [(g[0], ye, g[1]), (g[2], ye + h, zr)], 0.22)
    a, b, za, zb = -131.0, -121.8, -51.4, -57.2; ya, yb = ye + h * (za - z0) / (zr - z0) + 0.05, ye - 0.95
    slope(K, "roof_white", [(b, yb, zb), (a, yb, zb), (a, ya, za), (b, ya, za)]); K.box("is_fascia", a, b, yb - 0.35, yb - 0.02, zb, zb + 0.1, "Y")
    for x, sg in ((a + 0.02, -1), (b - 0.02, 1)): K.poly("is_fascia", [(x, yb - 0.35, zb + 0.05), (x, ye - 0.72, z0 + 0.02), (x, ye, z0 + 0.02), (x, yb, zb + 0.05)], (sg, 0, 0)); K.poly("is_wall", [(x - sg * 0.5, yn, zb + 0.8), (x - sg * 0.5, yn, z0 + 0.8), (x - sg * 0.5, ye - 0.6, z0 + 0.8), (x - sg * 0.5, yb - 0.1, zb + 0.8)], (sg, 0, 0))
    K.poly("is_wall", [(a + 0.5, yn, zb + 0.8), (b - 0.5, yn, zb + 0.8), (b - 0.5, yb - 0.1, zb + 0.8), (a + 0.5, yb - 0.1, zb + 0.8)], (0, 0, -1))
    col_poly(K, off(0.17) + [(hall, s), (hall, n)], BASE, BASE + 5)
    return [(x, BASE + top(c), z) for (x, z), c in zip(off(-0.05), climb)]


def pots(K, D, line, rng):
    """Row of plant pots along the front edge of the tower's deck."""
    P = np.array(line[5:-5]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = 0.3
    while s < L[-1]:
        x, y, z = (float(np.interp(s, L, P[:, i])) for i in range(3)); t = s / L[-1]; r = rng.uniform(0.13, 0.20)
        if t < 0.86:
            with fine(K): K.cyl(rng.choice(("is_cement_pale", "is_tarp_white", "is_chair_red", "is_chair_blue", "is_cement_pale")), (x, z), r * 0.72, y, y + r * 1.7, 9, r, topmat="soil")
            D.put(rng.choice(("bush_gold", "bush_gold", "bush_green", "bush_pale", "croton")), x, z, rng.uniform(0, 6.28), rng.uniform(1.0, 1.5) * (1.15 - 0.55 * t), y + r * 1.6)
        s += rng.uniform(0.42, 0.95)


# ------------------------------------------------------------------ block at the west end of the lawn
def low_wall(K):
    """Parapet between the lawn and the passage in front of the west block, seen as a pale band below the windows in chosen_hdr.jpg; its shadow in the satellite view is 0.45 m wide."""
    x, z0, z1, h = -217.58, -59.4, -41.4, 0.92
    K.box("is_wall", x - 0.09, x + 0.09, BASE - 0.3, BASE + h - 0.08, z0, z1, "yY"); K.box("is_trim", x - 0.14, x + 0.14, BASE + h - 0.08, BASE + h, z0 - 0.04, z1 + 0.04); col(K, x - 0.14, x + 0.14, BASE, BASE + h + 0.3, z0, z1)
    for i in range(7): z = z0 + 0.12 + (z1 - z0 - 0.24) * i / 6; K.box("is_pier", x - 0.15, x + 0.15, BASE - 0.3, BASE + h - 0.08, z - 0.15, z + 0.15, "yY")


def west_block(K):
    """Four storeys with a hipped roof. The side towards the lawn has open galleries over a closed floor and a deep canopy above the ground
    floor (chosen_hdr.jpg); the other sides repeat the window walls of the school."""
    x0, x1, z0, z1 = -242.4, -225.3, -61.4, -35.8; first = 4.13; L = [first + STOREY * k for k in range(3)]; S = L[-1]; soffit = S + SOFFIT; n = 4
    looks, fr = ["milk", "milk", "clear", "clear"], ["is_frame_pale"] * 4
    F = Wall(K, (x0, BASE, z0), "x"); facade(F, grid(0, z1 - z0, [0.55, 1, 1, 1, 1, 0.55]), n, looks, fr, 0.55, first=first, seed=301)
    for f, o in (("Z", (x0, BASE, z1)), ("z", (x1, BASE, z0))): facade(Wall(K, o, f), grid(0, x1 - x0, [1, 1, 1, 1]), n, looks, fr, 0.4, first=first, seed=303 + ord(f))
    F = Wall(K, (x1, BASE, z1), "X"); us = grid(0, z1 - z0, [0.52, 1, 1, 1, 1, 0.52]); deep = -2.3

    def back(F, a, b, lo, hi, tone="is_inner", face=0.0):                # dark gallery behind an opening
        F.quad(tone, a, b, lo, hi, deep); K.poly("is_cement", [F.p(a, hi, deep), F.p(b, hi, deep), F.p(b, hi, -0.2), F.p(a, hi, -0.2)], (0, -1, 0)); K.poly("is_cement", [F.p(a, lo, deep), F.p(b, lo, deep), F.p(b, lo, -0.2), F.p(a, lo, -0.2)], (0, 1, 0))
        for u, s in ((a, 1), (b, -1)): K.poly("is_wall", [F.p(u, lo, deep), F.p(u, hi, deep), F.p(u, hi, face), F.p(u, lo, face)], (s * F.u[0], 0, s * F.u[1]))

    def ground_floor(F, a, b, v0, vL, k):
        c, h = (a + b) / 2, 1.6; lo, hi = 1.5, 2.95
        if b - a < 3.5:                                                 # dark ways through at both ends
            p, q = a + EDGE + 0.05, b - EDGE - 0.05; F.quad("is_wall", a + EDGE, p, v0, 5.4); F.quad("is_wall", q, b - EDGE, v0, 5.4); F.quad("is_wall", p, q, 2.75, 5.4); F.quad("is_dark", p, q, 0.02, 2.75, -1.6); K.poly("is_cement", [F.p(p, 0.05, -1.6), F.p(q, 0.05, -1.6), F.p(q, 0.05, 0.05), F.p(p, 0.05, 0.05)], (0, 1, 0)); K.poly("is_wall", [F.p(p, 2.75, -1.6), F.p(q, 2.75, -1.6), F.p(q, 2.75, 0), F.p(p, 2.75, 0)], (0, -1, 0))
            for u, s in ((p, 1), (q, -1)): K.poly("is_wall", [F.p(u, 0.05, -1.6), F.p(u, 2.75, -1.6), F.p(u, 2.75, 0), F.p(u, 0.05, 0)], (s * F.u[0], 0, s * F.u[1]))
            return
        for q in ((a + EDGE, c - h, v0, 5.4), (c + h, b - EDGE, v0, 5.4), (c - h, c + h, v0, lo), (c - h, c + h, hi, 5.4)): F.quad("is_wall", *q)
        for u, s in ((c - h, 1), (c + h, -1)): K.poly("is_wall", [F.p(u, lo, GLASS), F.p(u, hi, GLASS), F.p(u, hi, 0), F.p(u, lo, 0)], (s * F.u[0], 0, s * F.u[1]))
        K.poly("is_wall", [F.p(c - h, hi, GLASS), F.p(c + h, hi, GLASS), F.p(c + h, hi, 0), F.p(c - h, hi, 0)], (0, -1, 0)); F.bar("is_trim", c - h - 0.05, c + h + 0.05, lo - 0.1, lo, GLASS, 0.07); F.quad("glass", c - h, c + h, lo, hi, GLASS)
        with fine(K):
            for i in range(9): y = lo + 0.08 + (hi - lo - 0.1) * i / 9; F.bar("is_frame", c - h, c + h, y, y + 0.06, GLASS, GLASS + 0.045, "e")
            for i in range(5): u = c - h + 2 * h * i / 4; F.bar("is_frame", max(c - h, u - 0.03), min(c + h, u + 0.03), lo, hi, GLASS, GLASS + 0.06, "yY")

    def closed_floor(F, a, b, v0, vL, k):
        i = min(range(len(us)), key=lambda j: abs(us[j] - a)); p, q = a + EDGE + FIN, b - EDGE - FIN; F.quad("is_wall", p, q, 5.4, vL); F.bar("is_trim", a + EDGE - 0.02, b - EDGE + 0.02, vL, vL + 0.13, 0, OUT_LEDGE)
        if i in (1, 4):                                                 # ribbed sheets close the outer bays
            for j in range(int((q - p - 0.3) / 0.2)): u = p + 0.15 + j * 0.2; F.bar("is_cap", u, u + 0.1, 5.75, vL - 0.45, 0, 0.03, "yY")
        if i in (2, 3):                                                 # small white sliding window
            c = a + 3.1 if i == 2 else b - 3.1; F.quad("glass", c - 0.85, c + 0.85, 5.75, 7.05, 0.02)
            for u in (c - 0.85, c, c + 0.85): F.bar("white", u - 0.07, u + 0.07, 5.7, 7.1, 0, 0.09)
            for v in (5.7, 6.72, 6.98): F.bar("white", c - 0.85, c + 0.85, v, v + 0.12, 0, 0.08, "e")

    def gallery(F, a, b, v0, vL, k):
        p, q = a + EDGE + FIN, b - EDGE - FIN; lo, hi = vL - 1.98, vL - 0.62; F.quad("is_wall", p, q, v0, lo); F.quad("is_wall", p, q, hi, vL); F.bar("is_trim", a + EDGE - 0.02, b - EDGE + 0.02, vL, vL + 0.13, 0, OUT_LEDGE)
        F.bar("is_trim", p, q, lo - 0.08, lo, -0.18, 0.04, "e"); back(F, p, q, vL - 3.2, vL - 0.62)

    def top_floor(F, a, b, v0, vL, k):
        def opening(p, q, foot, I):
            F.poly("is_wall", [(p, foot), (q, foot), (q, foot + 0.35), (p, foot + 0.35)]); F.bar("is_trim", p, q, foot + 0.3, foot + 0.37, -0.18, 0.04, "e"); back(F, p, q, foot - 1.0, S + 3.5, face=GLASS)
        arch_storey(F, a, b, S, soffit, None, "open", fr[0], None, opening)
    N5 = range(6); facade(F, us, n, looks, fr, 0, first=first, seed=310, special={**{(i, 0): ground_floor for i in N5}, **{(i, 1): closed_floor for i in N5}, **{(i, 2): gallery for i in N5}, **{(i, 3): top_floor for i in N5}})
    # canopy: beams, slab, front board and the pale kerbs that show from above
    out = 5.5; a, b = 0.6, z1 - z0 - 0.6; F.box("is_wall", a, b, 4.42, 5.36, out - 0.18, out); F.box("is_cement", a, b, 4.62, 4.78, 0.0, out - 0.18, "xX"); F.box("is_cap", a, b, 5.36, 5.43, out - 0.24, out + 0.04)
    for u in us[1:-1]:
        F.box("is_wall", u - 0.15, u + 0.15, 4.2, 4.62, 0.5, out - 0.18, "Y"); c = F.p(u, 4.02, out - 0.9)
        with fine(K): K.tube("is_pipe", F.p(u, 4.2, out - 0.9), F.p(u, 4.12, out - 0.9), 0.03, 6); K.cyl("is_globe", (c[0], c[2]), 0.09, c[1] - 0.10, c[1] - 0.02, 12, 0.14, False); K.cyl("is_globe", (c[0], c[2]), 0.14, c[1] - 0.02, c[1] + 0.10, 12, 0.07)
    for i in range(1, 5):
        p, q = us[i] + 0.65, us[i + 1] - 0.65; F.box("white", p, q, 4.78, 5.30, out - 0.62, out - 0.40, "y"); [F.box("white", u - 0.1, u + 0.1, 4.78, 5.30, 1.9, out - 0.62, "y") for u in (p + 0.1, q - 0.1)]
    F.box("is_cement", us[1], us[-2], -0.1, 0.47, 0.5, 0.95, "y")           # long bench at the foot of the wall
    # eaves and roof
    R = (-244.1, -223.7, -63.1, -34.1); q = [(R[0], R[2]), (R[1], R[2]), (R[1], R[3]), (R[0], R[3])]; w = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; y1 = BASE + S + BOARD[1]
    eaves(K, q, w, BASE + S + BOARD[0], y1, BASE + soffit); r = (R[1] - R[0]) / 2; xc = (R[0] + R[1]) / 2; Y = y1 + SLOPE * r; P0, P1 = (xc, Y, R[2] + r), (xc, Y, R[3] - r); c = [(x, y1, z) for x, z in q]
    for f in ([c[0], c[1], P0], [c[1], c[2], P1, P0], [c[2], c[3], P1], [c[3], c[0], P0, P1]): slope(K, "roof_white", f)
    for g in ([c[0], P0, P1, c[3]], [c[1], P0], [c[2], P1]): ribbon(K, g)
    p = OUT_PIER; col(K, x0 - p, x1 + p, BASE, BASE + 6, z0 - p, z1 + p); col(K, x1, x1 + 0.98, BASE, BASE + 1, z0 + us[1], z0 + us[-2]); low_wall(K)


# ------------------------------------------------------------------ covered walks
def boards(K):
    """Notice boards between the posts of the covered walk, facing the lane and the walk."""
    for i, z in enumerate((-46.0, -33.8, 5.6)):
        for f, o, u in (("x", (-101.95, BASE, z - 1.0), 1.0), ("X", (-101.95, BASE, z + 1.0), 1.0)): board(Wall(K, o, f), u, 0.95, 1.9, 1.15, f"is_papers_{i}")
        for a in (-0.98, 0.98): K.box("is_boardframe", -101.98, -101.92, BASE + POST, BASE + 2.2, z + a - 0.03, z + a + 0.03, "yY")
        col(K, -102.05, -101.85, BASE, BASE + 2.1, z - 1.0, z + 1.0)


def walks(K):
    """Gabled walk beside the school (tiktok_tour_b.jpg, aerial.jpg), the higher hipped link to the Main Building that crosses it and the
    low grey canopy over the lane at the east door of Building B."""
    x0, x1, z0, z1 = -102.4, -98.1, -50.5, 11.7; xc = (x0 + x1) / 2; y = lambda v: BASE + v; e, t = 2.46, 3.16; fl = level(xc, 0.0) - BASE
    for a, b in ((z0, -26.2), (-18.4, z1)):                              # the walk stops under the link's own roof
        slope(K, "is_walkroof", [(x1, y(e), b), (x1, y(e), a), (xc, y(t), a), (xc, y(t), b)]); slope(K, "is_walkroof", [(x0, y(e), a), (x0, y(e), b), (xc, y(t), b), (xc, y(t), a)])
        for s, x in ((1, x1), (-1, x0)): K.poly("is_liner", [(x, y(e - 0.03), a), (x, y(e - 0.03), b), (xc, y(t - 0.03), b), (xc, y(t - 0.03), a)], (0, -1, 0)); K.box("is_purlin", *sorted((x - s * 0.05, x)), y(e - 0.26), y(e - 0.02), a, b)
        for z, s in ((a, -1), (b, 1)):                                   # white ribbed boards along the gable
            for g, x in ((1, x1), (-1, x0)):
                o = z + s * 0.03; K.poly("is_barge_white", [(x + g * 0.03, y(e - 0.10), o), (xc, y(t + 0.04), o), (xc, y(t - 0.30), o), (x + g * 0.03, y(e - 0.40), o)], (0, 0, s)); K.poly("is_barge_white", [(x + g * 0.03, y(e - 0.10), o - s * 0.05), (xc, y(t + 0.04), o - s * 0.05), (xc, y(t - 0.30), o - s * 0.05), (x + g * 0.03, y(e - 0.40), o - s * 0.05)], (0, 0, -s))
        n = round((b - a) / 3.05)
        for i in range(n + 1):
            z = a + 0.25 + (b - a - 0.5) * i / n
            for x in (x0 + 0.42, x1 - 0.42): K.cyl("is_post", (x, z), 0.055, y(POST), y(e + 0.12), 10, caps=False); K.cyl("is_cement", (x, z), 0.15, y(POST), y(fl + 0.10), 10, 0.13); col(K, x - 0.1, x + 0.1, y(0), y(2.2), z - 0.1, z + 0.1)
            with fine(K):
                K.box("is_purlin", x0 + 0.05, x1 - 0.05, y(e - 0.05), y(e + 0.03), z - 0.04, z + 0.04)
                for s in (-1, 1): K.tube("is_purlin", (xc + s * 1.75, y(e + 0.02), z), (xc, y(t - 0.08), z), 0.025, 4)
                K.tube("is_purlin", (xc, y(e), z), (xc, y(t - 0.05), z), 0.025, 4)
        with fine(K):
            for s in (-1, 1):
                for q in (0.35, 0.72): K.box("is_purlin", xc + s * 2.1 * q - 0.025, xc + s * 2.1 * q + 0.025, y(t - (t - e) * q - 0.10), y(t - (t - e) * q - 0.04), a, b, "zZ")
            for i in range(int((b - a) // 9)):
                z = a + 4.5 + 9 * i; K.box("is_purlin", xc - 0.05, xc + 0.05, y(e - 0.10), y(e - 0.05), z - 0.6, z + 0.6); K.box("lamp_off", xc - 0.02, xc + 0.02, y(e - 0.14), y(e - 0.10), z - 0.58, z + 0.58)
    with fine(K):                                                        # benches between the western posts near the south end
        for z in (8.4, 5.3, 2.2, -4.0, -10.1): K.box("is_bench", x0 + 0.55, x0 + 0.92, y(fl + 0.42), y(fl + 0.47), z - 1.25, z + 1.25); col(K, x0 + 0.55, x0 + 0.92, y(fl), y(fl + 0.5), z - 1.25, z + 1.25); [K.box("is_purlin", x0 + 0.70, x0 + 0.76, y(fl - 0.4), y(fl + 0.42), z + s - 0.03, z + s + 0.03, "yY") for s in (-1.0, 1.0)]
    # link to the Main Building
    a, b, c, d = -104.6, -92.0, -25.65, -18.85; e = 3.65; h = (d - c) / 2; r = 1.15
    q = [(a, y(e), c), (b, y(e), c), (b, y(e), d), (a, y(e), d)]; m0, m1 = (a + h, y(e + r), c + h), (b, y(e + r), c + h)
    for f in ([q[0], q[1], m1, m0], [q[2], q[3], m0, m1], [q[3], q[0], m0]): slope(K, "roof_white", f)
    K.box("is_fascia", a, b, y(e - 0.35), y(e), c, d, "yY"); K.poly("is_soffit_pale", [(a, y(e - 0.2), c), (b, y(e - 0.2), c), (b, y(e - 0.2), d), (a, y(e - 0.2), d)], (0, -1, 0)); K.poly("is_wall", [q[1], q[2], m1], (1, 0, 0)); ribbon(K, [q[0], m0, m1], 0.25); ribbon(K, [q[3], m0], 0.25)
    for x in (a + 0.6, -97.6, b - 0.5):                                  # the walk passes between the first two pairs
        west = x < -103; o, w, f = (0.17, 0.15, 1.52) if west else (0.75, 0.18, 0.35)      # the western pair stands beside the steps to the lane, on the level of the lane
        for z in (c + o, d - o): K.box("is_pier", x - w, x + w, y(f - 0.05), y(e - 0.2), z - w, z + w, "yY"); K.box("is_plinth", x - w - 0.06, x + w + 0.06, y(POST), y(f), z - w - 0.06, z + w + 0.06, "y"); col(K, x - 0.2, x + 0.2, y(0), y(3), z - w, z + w)
    # canopy over the lane
    a, b, c, d = RX["ee"] - 0.1, -100.8, -79.6, -71.9; e = 3.2; zc = (c + d) / 2; q = [(a, y(e), c), (b, y(e), c), (b, y(e), d), (a, y(e), d)]; m0, m1 = (a, y(e + 0.42), zc), (b - 3.6, y(e + 0.42), zc)
    for f in ([q[0], q[1], m1, m0], [q[2], q[3], m0, m1], [q[1], q[2], m1]): slope(K, "is_greyroof", f)
    K.box("is_purlin", a, b, y(e - 0.18), y(e), c, d, "yY"); K.poly("is_purlin", [(p[0], y(e - 0.02), p[2]) for p in q], (0, -1, 0))
    for x in (a + 2.6, b - 0.3):
        for z in (c + 0.3, d - 0.3): K.box("is_post", x - 0.06, x + 0.06, y(0.2), y(e), z - 0.06, z + 0.06, "yY"); K.box("is_cement", x - 0.2, x + 0.2, y(POST - 0.4), y(0.25), z - 0.2, z + 0.2, "y"); col(K, x - 0.2, x + 0.2, y(0), y(2.6), z - 0.2, z + 0.2)
    with fine(K):
        for i in range(7): x = a + 0.6 + (b - a - 1.2) * i / 6; K.box("is_post", x - 0.03, x + 0.03, y(e - 0.12), y(e - 0.03), c + 0.05, d - 0.05, "Y")


# ------------------------------------------------------------------ canteen stalls
def ribbed(F, mat, u0, u1, v0, v1, d=0.0, pitch=0.28, deep=0.036):
    """Pressed steel wall of a shipping container; d is the outer face."""
    n = max(1, round((u1 - u0) / pitch)); p = (u1 - u0) / n; q = p / 4
    for i in range(n):
        u = u0 + i * p; x = [(u, d - deep), (u + q, d - deep), (u + 1.7 * q, d), (u + 3.3 * q, d), (u + 4 * q, d - deep)]
        for (a, e), (b, f) in zip(x, x[1:]):
            m = (-(f - e) * F.u[0] + (b - a) * F.n[0], 0, -(f - e) * F.u[1] + (b - a) * F.n[1]); F.k.poly(mat, [F.p(a, v0, e), F.p(b, v0, f), F.p(b, v1, f), F.p(a, v1, e)], m)


def container(K, x0, x1, z0, z1, y0, h=2.59, sides="xXzZ", doors="", roof="is_roofgrey", mint="is_mint"):
    """Shipping container used as a stall. sides lists the walls to draw, doors those that are the door end."""
    y = BASE + y0; t = 0.14
    for a in (x0, x1 - t):
        for b in (z0, z1 - t): K.box(mint, a, a + t, y, y + h, b, b + t, "yY")
    for f, o, w in (("Z", (x0, y, z1), x1 - x0), ("z", (x1, y, z0), x1 - x0), ("X", (x1, y, z1), z1 - z0), ("x", (x0, y, z0), z1 - z0)):
        F = Wall(K, o, f); F.box(mint, t, w - t, 0, 0.16, -0.12, 0); F.box(mint, t, w - t, h - 0.12, h, -0.12, 0, "Y")
        if f in doors:
            F.quad(mint, t, w - t, 0.16, h - 0.12, -0.05)
            with fine(K):
                for i in range(8):
                    if i != 4: v = 0.3 + (h - 0.6) * i / 7.6; F.bar(mint, t + 0.03, w / 2 - 0.03, v, v + 0.12, -0.05, -0.02, "e"); F.bar(mint, w / 2 + 0.03, w - t - 0.03, v, v + 0.12, -0.05, -0.02, "e")
                for g in (0.26, 0.42, 0.58, 0.74): F.k.tube(mint, F.p(w * g, 0.1, 0.01), F.p(w * g, h - 0.08, 0.01), 0.02, 6); F.bar("is_strut", w * g - 0.12, w * g + 0.04, 1.02, 1.06, 0, 0.05)
                F.bar("is_cable", w / 2 - 0.012, w / 2 + 0.012, 0.16, h - 0.12, -0.05, -0.012, "yY")
        elif f in sides: ribbed(F, mint, t, w - t, 0.16, h - 0.12, -0.02)
    K.poly(roof, [(x0, y + h, z0), (x1, y + h, z0), (x1, y + h, z1), (x0, y + h, z1)], (0, 1, 0))


def shutter(F, u0, u1, v0, v1, down, tone):
    """Roller shutter in its opening, let down by the share `down`, with the box it rolls into; behind it a dark shop."""
    K = F.k; y = v1 - (v1 - v0) * down
    if down < 0.95:                                                      # shelves at the back of the stall
        d = -1.7; F.quad("is_shop", u0, u1, v0 - 0.1, v1 + 0.15, d, UV)
        K.poly("is_core", [F.p(u0, v1 + 0.15, d), F.p(u1, v1 + 0.15, d), F.p(u1, v1 + 0.15, -0.05), F.p(u0, v1 + 0.15, -0.05)], (0, -1, 0)); K.poly("is_core", [F.p(u0, v0 - 0.1, d), F.p(u1, v0 - 0.1, d), F.p(u1, v0 - 0.1, -0.05), F.p(u0, v0 - 0.1, -0.05)], (0, 1, 0))
        for u, s in ((u0, 1), (u1, -1)): K.poly("is_core", [F.p(u, v0 - 0.1, d), F.p(u, v1 + 0.15, d), F.p(u, v1 + 0.15, -0.05), F.p(u, v0 - 0.1, -0.05)], (s * F.u[0], 0, s * F.u[1]))
    if down: F.quad(tone, u0, u1, y, v1, -0.06); F.bar("is_strut", u0, u1, y, y + 0.05, -0.07, -0.03, "e")
    F.box("is_cap", u0 - 0.05, u1 + 0.05, v1, v1 + 0.28, -0.1, 0.18); [F.bar("is_strut", u, u + 0.06, v0, v1, -0.1, 0.02, "yY") for u in (u0 - 0.03, u1 - 0.03)]


def goods(F, a, b, rng):
    """On a counter: a steel case with trays of food behind glass, jars and bottles beside it."""
    K = F.k; w = 0.70; u = a + 0.12 if rng.random() < 0.5 else b - 0.12 - w; v = 1.05
    F.box("is_steel", u, u + w, v, v + 0.07, -0.40, -0.03, F.back + "y"); F.box("is_steel", u - 0.02, u + w + 0.02, v + 0.45, v + 0.49, -0.42, -0.01); F.quad("is_dark", u, u + w, v + 0.07, v + 0.45, -0.39)
    for x in (u + 0.012, u + w - 0.012): F.box("is_steel", x - 0.012, x + 0.012, v + 0.07, v + 0.45, -0.055, -0.03, "yY")
    for i in range(3): F.box(rng.choice(("is_food", "is_food_b", "is_crate")), u + 0.05 + i * 0.215, u + 0.22 + i * 0.215, v + 0.07, v + rng.uniform(0.12, 0.19), -0.36, -0.08, F.back + "y")
    c = a + 0.15 if u > a + 0.3 else u + w + 0.16
    while c < (u - 0.1 if u > a + 0.3 else b - 0.12):
        x, y, z = F.p(c, v, rng.uniform(-0.30, -0.10)); r = rng.choice((0.05, 0.065, 0.08)); h = rng.uniform(0.14, 0.26); K.cyl(rng.choice(("is_food", "is_crate", "is_tarp_white", "is_tarp_white", "is_food")), (x, z), r, y, y + h, 9); K.cyl(rng.choice(("is_chair_blue", "is_tarp_white", "is_chair_red")), (x, z), r * 0.8, y + h, y + h + 0.03, 9)
        c += rng.uniform(0.17, 0.30)


def chair(K, x, z, yaw, tone):
    """Moulded plastic chair: seat with rounded corners, splayed legs, curved back with slots. It faces +z before it is turned."""
    c, s = math.cos(yaw), math.sin(yaw)
    def bar(a, b, w, t, side=(1, 0, 0)):                                 # tapering strip from a to b, w wide along side, t thick
        a, b, e = np.array(a, float), np.array(b, float), np.array(side, float); n = np.cross(b - a, e); n = n / np.linalg.norm(n); q = [(p + e * h * k / 2, m * t / 2 * n) for p, k in ((a, w[0]), (b, w[1])) for h in (-1, 1) for m in (1,)]
        A, B = [v + o for v, o in q], [v - o for v, o in q]
        for f, m in (((A[0], A[1], A[3], A[2]), n), ((B[0], B[1], B[3], B[2]), -n), ((A[0], B[0], B[2], A[2]), -e), ((A[1], B[1], B[3], A[3]), e)): K.poly(tone, f, m)
    with K.transform(lambda a, b, d: (x + a * c - d * s, BASE + b, z + a * s + d * c)):
        seat = [(-0.15, -0.21), (0.15, -0.21), (0.21, -0.14), (0.22, 0.15), (0.16, 0.22), (-0.16, 0.22), (-0.22, 0.15), (-0.21, -0.14)]
        K.poly(tone, [(a, 0.435, d) for a, d in seat], (0, 1, 0)); K.poly(tone, [(a * 0.9, 0.41, d * 0.9) for a, d in seat], (0, -1, 0))
        for (a, d), (e, g) in zip(seat, seat[1:] + seat[:1]): K.poly(tone, [(a, 0.435, d), (e, 0.435, g), (e, 0.395, g), (a, 0.395, d)], (a + e, 0, d + g))
        for a in (-1, 1): bar((a * 0.17, 0.40, 0.18), (a * 0.215, 0, 0.225), (0.055, 0.035), 0.04); bar((a * 0.16, 0.40, -0.17), (a * 0.205, 0, -0.245), (0.055, 0.035), 0.04); bar((a * 0.185, 0.42, -0.17), (a * 0.205, 0.80, -0.245), (0.045, 0.04), 0.025)
        arc = [(-0.225, -0.243), (-0.09, -0.285), (0.09, -0.285), (0.225, -0.243)]
        for (a, d), (e, g) in zip(arc, arc[1:]):                         # top rail
            n = (g - d, 0, -(e - a)); K.poly(tone, [(a, 0.74, d), (e, 0.74, g), (e, 0.835, g), (a, 0.835, d)], n); K.poly(tone, [(a, 0.74, d + 0.02), (e, 0.74, g + 0.02), (e, 0.835, g + 0.02), (a, 0.835, d + 0.02)], tuple(-v for v in n)); K.poly(tone, [(a, 0.835, d), (e, 0.835, g), (e, 0.835, g + 0.02), (a, 0.835, d + 0.02)], (0, 1, 0))
        for a, d in ((-0.105, -0.268), (-0.035, -0.275), (0.035, -0.275), (0.105, -0.268)): bar((a * 0.9, 0.42, -0.195), (a, 0.75, d), (0.045, 0.05), 0.014)


def table(K, x, z, cloth):
    """Folding table under a cloth whose hem hangs unevenly."""
    y = BASE; K.poly(cloth, [(x - 0.6, y + 0.75, z - 0.36), (x + 0.6, y + 0.75, z - 0.36), (x + 0.6, y + 0.75, z + 0.36), (x - 0.6, y + 0.75, z + 0.36)], (0, 1, 0)); r = random.Random(int(x * 100)); hem = lambda: y + 0.75 - r.uniform(0.12, 0.24)
    ring = [(x - 0.6 + 0.3 * i, z - 0.36) for i in range(4)] + [(x + 0.6, z - 0.36 + 0.36 * i) for i in range(2)] + [(x + 0.6 - 0.3 * i, z + 0.36) for i in range(4)] + [(x - 0.6, z + 0.36 - 0.36 * i) for i in range(2)]; low = [(a + (a - x) * 0.03 + r.uniform(-0.012, 0.012), hem(), b + (b - z) * 0.05 + r.uniform(-0.012, 0.012)) for a, b in ring]
    for i in range(len(ring)):
        (a, b), (c, d), p, q = ring[i], ring[(i + 1) % len(ring)], low[i], low[(i + 1) % len(ring)]; n = ((a + c) / 2 - x if abs(a - c) < 1e-6 else 0, 0, (b + d) / 2 - z if abs(b - d) < 1e-6 else 0)
        for f in ([(a, y + 0.75, b), (c, y + 0.75, d), p], [(c, y + 0.75, d), q, p]): K.poly(cloth, f, n); K.poly(cloth, f, tuple(-v for v in n))
    for a in (-0.52, 0.49):
        for b in (-0.3, 0.27): K.box("is_strut", x + a, x + a + 0.03, y, y + 0.74, z + b, z + b + 0.03, "yY")
    col(K, x - 0.6, x + 0.6, y, y + 0.8, z - 0.4, z + 0.4)


def glazed_front(F, w, h):
    """Front of a container stall: framed windows cut into the ribbed steel on both sides of the container's own door. After a picture of 2019 taken close to such a front; which
    of the containers it shows is not known, sill height and widths are estimates. The sheets on the glass carry no words."""
    K = F.k; lo, hi = 0.95, 2.15; wins = ((0.45, 3.75), (6.85, 9.65)); d0, d1 = 4.15, 6.45
    F.bar("is_mint", 0, 0.13, 0, h, -0.05, 0.02, "yY"); ribbed(F, "is_mint", 0.13, wins[0][0], 0.0, h - 0.1); ribbed(F, "is_mint", wins[0][1], d0, 0.0, h - 0.1); ribbed(F, "is_mint", d1, wins[1][0], 0.0, h - 0.1); ribbed(F, "is_mint", wins[1][1], w - 0.05, 0.0, h - 0.1); F.bar("is_mint", 0, w, h - 0.12, h, -0.05, 0.02)
    for a, b in wins:
        ribbed(F, "is_mint", a, b, 0.0, lo); ribbed(F, "is_mint", a, b, hi, h - 0.1); F.quad("is_shop", a, b, lo, hi, -0.9, [(0, 0), (1, 0), (1, 1), (0, 1)]); F.quad("glass", a, b, lo, hi, -0.04); K.poly("is_core", [F.p(a, lo, -0.9), F.p(b, lo, -0.9), F.p(b, lo, -0.04), F.p(a, lo, -0.04)], (0, 1, 0))
        for p, q, r, t in ((a - 0.07, b + 0.07, lo - 0.07, lo), (a - 0.07, b + 0.07, hi, hi + 0.07), (a - 0.07, a, lo, hi), (b, b + 0.07, lo, hi)): F.bar("is_cap", p, q, r, t, -0.05, 0.035)
        c = (a + b) / 2
        with fine(K):
            for p, q, r, t in ((a, b, lo, lo + 0.035), (a, b, hi - 0.035, hi), (a, a + 0.035, lo, hi), (b - 0.035, b, lo, hi), (c - 0.025, c + 0.025, lo, hi)): F.bar("is_strut", p, q, r, t, -0.04, 0.0)
    F.bar("is_mint", d0, d1, 0, 0.13, -0.05, 0.02); ribbed(F, "is_mint", d0, d1, 0.12, h - 0.1, 0.01); m = (d0 + d1) / 2
    with fine(K):
        F.bar("is_strut", m - 0.012, m + 0.012, 0.12, h - 0.12, 0, 0.035, "yY")
        for u in (m - 0.32, m + 0.32): K.tube("is_strut", F.p(u, 0.1, 0.05), F.p(u, h - 0.14, 0.05), 0.016, 6); F.bar("is_strut", u - 0.03, u + 0.20, 1.03, 1.07, 0.03, 0.07)
        for v in (0.45, 1.25, 2.05): F.bar("is_mint", d0 - 0.06, d0 + 0.10, v, v + 0.12, 0, 0.05); F.bar("is_mint", d1 - 0.10, d1 + 0.06, v, v + 0.12, 0, 0.05)
        F.quad("is_tarp_white", 0.62, 0.92, 1.62, 2.02, -0.03); F.quad("is_chair_red", 0.68, 0.86, 1.70, 1.86, -0.026); F.quad("is_tarp_white", 7.02, 7.26, 1.70, 2.02, -0.03); F.quad("is_tarp_white", 7.03, 7.21, 1.52, 1.66, -0.03); F.quad("is_tarp_white", 7.03, 7.21, 1.38, 1.49, -0.03)


def stalls(K):
    """Canteen row south of Building A: two red-roofed sheds with a frame of posts towards the school, then mint-green containers, two of
    them stacked on top of the others, a sheet-roofed gap and a white tent-like roof at the east end. Chain-link fence along the road."""
    y = lambda v: BASE + v; rng = random.Random(9)
    for x0, x1, bays, downs in ((-161.5, -152.6, 3, (0.0, 1.0, 0.35)), (-151.4, -140.6, 4, (1.0, 0.0, 0.2, 1.0))):
        z0, z1 = 3.8, 10.4; h0, h1 = 2.95, 2.55                         # roof falls towards the road
        slope(K, "is_redroof", [(x0 - 0.1, y(h1), z1 + 0.25), (x1 + 0.1, y(h1), z1 + 0.25), (x1 + 0.1, y(h0), z0 - 0.15), (x0 - 0.1, y(h0), z0 - 0.15)]); K.poly("is_purlin", [(x0 - 0.1, y(h1 - 0.05), z1 + 0.25), (x1 + 0.1, y(h1 - 0.05), z1 + 0.25), (x1 + 0.1, y(h0 - 0.05), z0 - 0.15), (x0 - 0.1, y(h0 - 0.05), z0 - 0.15)], (0, -1, 0))
        K.box("is_purlin", x0 - 0.1, x1 + 0.1, y(h0 - 0.22), y(h0 - 0.03), z0 - 0.15, z0 - 0.10, "Y"); K.box("is_purlin", x0 - 0.1, x1 + 0.1, y(h1 - 0.18), y(h1 - 0.03), z1 + 0.20, z1 + 0.25, "Y")
        ribbed(Wall(K, (x0, BASE, z1), "Z"), "is_mint", 0, x1 - x0, 0.25, h1 - 0.05, 0.0); K.box("is_cement", x0, x1, y(-0.1), y(0.25), z1 - 0.1, z1 + 0.05, "y")
        for x, f, o in ((x0 - 0.02, "x", z0), (x1 + 0.02, "X", z1)):
            F = Wall(K, (x, BASE, o), f); w = z1 - z0; ribbed(F, "is_mint", 0.12, w - 0.12, 0.16, h1 - 0.1, 0.03); F.poly("is_mint", [(0, h1 - 0.1), (w, h1 - 0.1), (w, h1 if f == "x" else h0), (0, h0 if f == "x" else h1)], 0.03)
            F.bar("is_mint", 0, w, 0, 0.16, -0.05, 0.04); [F.bar("is_mint", u, u + 0.13, 0, h1 - 0.05, -0.05, 0.05, "yY") for u in (-0.03, w - 0.1)]
        F = Wall(K, (x1, BASE, z0), "z"); w = (x1 - x0) / bays
        for i, dn in enumerate(downs):
            a, b = i * w, (i + 1) * w; F.bar("is_mint", a, a + 0.22, 0, h0 - 0.05, -0.05, 0.03, "yY"); F.quad("is_mint", a + 0.22, b, 2.42, h0 - 0.05); F.box("is_tile", a + 0.22, b - (0.0 if i < bays - 1 else 0.03), 0, 1.0, -0.45, 0.0, "yY"); F.box("is_counter", a + 0.18, b + (0.02 if i < bays - 1 else -0.03), 1.0, 1.05, -0.5, 0.12); shutter(F, a + 0.25, b - 0.09, 1.05, 2.2, dn, rng.choice(("is_shutter", "is_shutter_b")))
            if dn < 0.9:
                with fine(K): goods(F, a + 0.25, b - 0.03, rng)
        F.bar("is_mint", bays * w - 0.02, bays * w, 0, h0 - 0.05, -0.05, 0.03, "yY")
        # frame of posts in front, partly under tarpaulin
        n = bays * 2
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n; K.box("is_strut", x - 0.03, x + 0.03, y(2.42), y(2.50), 1.35, z0 - 0.1, "zZ")
            if i % 2 == 0: K.box("is_strut", x - 0.03, x + 0.03, y(0), y(2.42), 1.32, 1.38, "yY"); col(K, x - 0.08, x + 0.08, y(0), y(2.2), 1.27, 1.43)
        for z in (1.35, 2.55): K.box("is_strut", x0, x1, y(2.36), y(2.42), z - 0.03, z + 0.03)
        for i in range(n):
            if rng.random() < 0.6:
                a, b = x0 + (x1 - x0) * i / n + 0.04, x0 + (x1 - x0) * (i + 1) / n - 0.04; m = rng.choice(("is_tarp_blue", "is_tarp_white", "is_tarp_white", "is_sheet")); sag = rng.uniform(0.03, 0.10); zs = [1.3, 2.1, 2.9, z0 - 0.12]; ys = [2.51, 2.52 - sag, 2.53 - sag * 0.8, 2.56]
                for (p, r), (q, t) in zip(zip(zs, ys), zip(zs[1:], ys[1:])): K.poly(m, [(a, y(r), p), (b, y(r), p), (b, y(t), q), (a, y(t), q)], (0, 1, 0)); K.poly(m, [(a, y(r - 0.006), p), (b, y(r - 0.006), p), (b, y(t - 0.006), q), (a, y(t - 0.006), q)], (0, -1, 0))
        col(K, x0, x1, y(0), y(3), z0 - 0.15, z1 + 0.1)
        with fine(K):
            for x, z, m in ((x0 + 0.45, 3.35, "is_chair_red"), (x1 - 0.4, 3.3, "is_crate")):
                for j in range(rng.randint(2, 4)): o = rng.uniform(-0.03, 0.03); K.box(m, x - 0.2 + o, x + 0.2 + o, y(0.31 * j), y(0.31 * j + 0.28), z - 0.15, z + 0.15, "y"); [K.box("is_dark", x + q + o, x + q + 0.12 + o, y(0.31 * j + 0.17), y(0.31 * j + 0.22), z - 0.158, z - 0.15, "yYxXZ") for q in (-0.15, 0.03)]
            x = x1 + (0.55 if x1 < -150 else 0.6); K.cyl("is_bin", (x, 4.6), 0.24, y(0), y(0.72), 14, 0.28, topmat="is_dark"); K.cyl("is_chair_blue", (x, 5.3), 0.24, y(0), y(0.72), 14, 0.28, topmat="is_dark"); K.cyl("is_tank", (x - 0.02, 9.6), 0.19, y(0.02), y(0.95), 14, topmat="is_tank"); K.cyl("is_strut", (x - 0.02, 9.6), 0.09, y(0.95), y(1.1), 8)
            for i in range(bays):
                x, z = x0 + (i + 0.5) * w + rng.uniform(-0.2, 0.2), 2.2 + rng.uniform(-0.15, 0.15); table(K, x, z, rng.choice(("is_cloth_red", "is_cloth_blue", "is_tarp_white"))); tone = rng.choice(("is_chair_white", "is_chair_white", "is_chair_red", "is_chair_blue"))
                for a, b, r in ((-0.35, -0.62, 0.0), (0.35, -0.64, 0.1), (-0.32, 0.66, math.pi), (0.36, 0.62, math.pi - 0.2)): chair(K, x + a, z + b, r + rng.uniform(-0.2, 0.2), tone)
    # broad container stall with a flat grey roof
    x0, x1, z0, z1 = -139.2, -129.0, 2.9, 10.1; h = 2.6
    K.box("is_roofgrey", x0 - 0.2, x1 + 0.2, y(h), y(h + 0.09), z0 - 0.35, z1 + 0.15); 
    for f, o, w in (("Z", (x0, BASE, z1), x1 - x0), ("x", (x0, BASE, z0), z1 - z0), ("X", (x1, BASE, z1), z1 - z0)): F = Wall(K, o, f); ribbed(F, "is_mint", 0.12, w - 0.12, 0.14, h - 0.1); F.bar("is_mint", 0, w, h - 0.12, h, -0.05, 0.02); F.bar("is_mint", 0, w, 0, 0.15, -0.05, 0.02); [F.bar("is_mint", a, a + 0.13, 0, h, -0.05, 0.03, "yY") for a in (0, w - 0.13)]
    F = Wall(K, (x1, BASE, z0), "z"); w = (x1 - x0) / 4; glazed_front(F, 4 * w, h)
    F.bar("is_mint", 4 * w - 0.05, 4 * w, 0, h, -0.05, 0.02, "yY"); col(K, x0, x1, y(0), y(3), z0 - 0.1, z1 + 0.1)
    with fine(K):
        for x, z, c in ((-137.4, 1.4, "is_cloth_red"), (-134.4, 1.3, "is_cloth_blue"), (-131.2, 1.5, "is_tarp_white")): table(K, x, z, c); [chair(K, x + a, z + b, r, "is_chair_white") for a, b, r in ((-0.35, -0.62, 0.05), (0.35, -0.6, -0.1), (0.0, 0.64, math.pi))]
    # narrow container with its end to the road, and the two-storey stall beside it
    container(K, -125.25, -122.85, 3.3, 10.4, 0.0, sides="xXz"); col(K, -125.25, -122.85, y(0), y(3), 3.3, 10.4)
    F = Wall(K, (-125.25, BASE, 10.4), "Z"); ribbed(F, "is_mint", 0.14, 1.72, 0.16, 1.0, -0.02); F.box("is_counter", 0.12, 1.74, 1.0, 1.05, -0.5, 0.12); shutter(F, 0.17, 1.68, 1.05, 2.12, 0.12, "is_shutter"); F.quad("is_mint", 0.14, 1.72, 2.12, 2.47, -0.03); F.quad("is_mint", 1.72, 2.26, 0.16, 2.47, -0.02)
    with fine(K): goods(F, 0.17, 1.68, rng); F.box("is_cap", 0.2, 1.65, 2.14, 2.42, 0.18, 0.21)                      # blank sign board
    with fine(K): F.bar("is_cap", 1.80, 2.18, 1.15, 1.75, 0, 0.03); F.quad("is_mesh", 1.84, 2.14, 1.19, 1.71, 0.036); [F.bar("is_cap", 1.84, 2.14, 1.24 + j * 0.1, 1.26 + j * 0.1, 0.03, 0.055, "e") for j in range(5)]
    with K.transform(lambda px, py, pz: (px, py, pz - 0.6)):             # leaves a strip for the mast trees in front, as photographed
        for a in (-122.75, -120.3): container(K, a, a + 2.42, 4.8, 10.85, 2.75, sides="xXz", doors="Z", roof="is_roofred")
        K.box("is_dark", -121.6, -119.2, y(5.34), y(5.36), 7.0, 8.6, "y"); K.box("is_strut", -122.75, -117.9, y(2.62), y(2.75), 4.7, 10.95)
        for a in (-122.6, -120.35, -118.05):
            for b in (4.85, 10.7): K.box("is_mint", a - 0.07, a + 0.07, y(0), y(2.62), b - 0.07, b + 0.07, "yY"); col(K, a - 0.1, a + 0.1, y(0), y(2.6), b - 0.1, b + 0.1)
        container(K, -120.3, -117.88, 4.95, 10.7, 0.0, h=2.6, sides="xXzZ"); col(K, -120.3, -117.88, y(0), y(2.6), 4.95, 10.7)
        F = Wall(K, (-120.3, BASE, 10.72), "Z")                              # its end towards the road: a small window and a unit
        with fine(K): F.bar("is_cap", 1.15, 2.05, 1.05, 1.85, 0, 0.05); F.quad("glass", 1.21, 1.99, 1.11, 1.79, 0.055); F.bar("is_cap", 1.58, 1.62, 1.11, 1.79, 0.05, 0.075, "yY"); aircon(Wall(K, (-120.3, BASE, 10.35), "Z"), 0.6, 1.62)
        K.box("is_dark", -122.7, -120.32, y(0.0), y(2.6), 6.2, 6.3, "yxX"); K.box("is_counter", -122.6, -120.35, y(1.0), y(1.06), 5.0, 5.6); ribbed(Wall(K, (-120.35, BASE, 5.05), "z"), "is_mint", 0, 2.25, 0, 1.0); K.box("is_mint", -122.7, -120.3, y(2.2), y(2.62), 4.9, 4.98)
        with fine(K): table(K, -121.5, 8.0, "is_cloth_blue"); [chair(K, -121.5 + a, 8.0 + b, r, "is_chair_white") for a, b, r in ((-0.35, -0.6, 0.1), (0.3, 0.62, math.pi))]; [K.box("is_mint", -122.68, -122.62, y(v), y(v + 0.09), 6.4, 10.6) for v in (0.35, 0.65, 0.95)]
        with fine(K): condenser_unit(K, -120.4, 4.62)
    # translucent sheet over the gap and the white hipped roof at the end
    K.box("is_sheet", -117.7, -115.3, y(2.72), y(2.75), 2.9, 10.2)
    for x in (-117.5, -115.45):
        for z in (3.1, 6.6, 10.0): K.box("is_strut", x - 0.03, x + 0.03, y(0), y(2.72), z - 0.03, z + 0.03, "yY")
    a, b, c, d = -115.1, -111.8, 4.2, 10.5; e = 2.45; h = (b - a) / 2; q = [(a, y(e), c), (b, y(e), c), (b, y(e), d), (a, y(e), d)]; m0, m1 = (a + h, y(e + 0.75), c + h), (a + h, y(e + 0.75), d - h)
    for f in ([q[0], q[1], m0], [q[1], q[2], m1, m0], [q[2], q[3], m1], [q[3], q[0], m0, m1]): slope(K, "is_whiteroof", f)
    K.box("is_tarp_white", a, b, y(e - 0.28), y(e), c, d, "yY"); K.poly("is_tarp_white", [(p[0], y(e - 0.02), p[2]) for p in q], (0, -1, 0))
    for x in (a + 0.08, b - 0.08):
        for z in (c + 0.08, (c + d) / 2, d - 0.08): K.box("is_post", x - 0.035, x + 0.035, y(0), y(e), z - 0.035, z + 0.035, "yY"); col(K, x - 0.08, x + 0.08, y(0), y(2.2), z - 0.08, z + 0.08)
    with fine(K):
        for z, t in ((5.6, "is_cloth_blue"), (8.9, "is_cloth_red")): table(K, -113.45, z, t); [chair(K, -113.45 + p, z + q, r, "is_chair_white") for p, q, r in ((-0.35, -0.62, 0.0), (0.35, -0.62, 0.15), (-0.3, 0.64, math.pi), (0.4, 0.62, math.pi + 0.2))]
        K.box("is_chair_blue", -114.8, -114.2, y(0), y(0.55), 6.7, 7.7, "y"); K.box("is_tarp_white", -114.82, -114.18, y(0.55), y(0.62), 6.68, 7.72, "y")
    fence(K, [(-160.0, 11.4), (-114.5, 11.4), (-111.1, 9.7), (-111.1, 5.0)])


def condenser_unit(K, x, z):
    """Split unit on the north side of the stacked containers."""
    F = Wall(K, (x + 0.45, BASE + 3.4, z + 0.18), "z"); F.box("is_ac", 0, 0.8, 0, 0.56, 0.0, 0.3); F.quad("is_mesh", 0.08, 0.56, 0.06, 0.5, 0.304)


def fence(K, pts, h=1.62):
    """Chain-link fence in a pipe frame on a low kerb, along (x, z) points."""
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.dist((ax, az), (bx, bz)); c, s = (bx - ax) / L, (bz - az) / L; y = lambda v: BASE + v
        with K.transform(lambda px, py, pz: (ax + px * c - pz * s, py, az + px * s + pz * c)):
            K.box("is_cement", 0, L, y(-0.1), y(0.16), -0.09, 0.09, "y"); n = max(1, round(L / 2.55))
            for i in range(n + (bx == pts[-1][0] and bz == pts[-1][1])): K.cyl("is_pipe_rail", (L * i / n, 0), 0.03, y(0.1), y(h), 8)
            for v in (0.24, h - 0.02): K.tube("is_pipe_rail", (0, y(v), 0), (L, y(v), 0), 0.022, 6)
            with fine(K):
                p, lo, hi = 0.105, 0.26, h - 0.04; H = hi - lo; w = 0.0022
                for sg in (1, -1):
                    for i in range(int((L + H) / p)):
                        a = i * p - H; t0, t1 = max(0.0, -a / H), min(1.0, (L - a) / H)
                        if t1 <= t0 + 0.02: continue
                        P, Q = ((a + H * t, lo + H * t if sg > 0 else hi - H * t) for t in (t0, t1))
                        for o in (1, -1): K.poly("is_wire", [(P[0] - w, y(P[1] + sg * w), o * 0.001), (Q[0] - w, y(Q[1] + sg * w), o * 0.001), (Q[0] + w, y(Q[1] - sg * w), o * 0.001), (P[0] + w, y(P[1] - sg * w), o * 0.001)], (0, 0, o))
            col(K, 0, L, y(0), y(1.6), -0.08, 0.08)


def fence_line(K, pts, h, foot, step=2.95, p=0.105, solid=1.75):
    """Chain-link fence in a frame of galvanised pipe that stands in the grass: posts, top and bottom rail, wire, and a wall that stops people."""
    y = lambda v: BASE + foot + v
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.dist((ax, az), (bx, bz)); c, s = (bx - ax) / L, (bz - az) / L; last = (bx, bz) == pts[-1]; n = max(1, round(L / step))
        with K.transform(lambda px, py, pz: (ax + px * c - pz * s, py, az + px * s + pz * c)):
            for i in range(n + last): u = L * i / n; K.cyl("is_pipe_rail", (u, 0), 0.029, y(-0.25), y(h + 0.012), 8); K.cyl("is_cement", (u, 0), 0.11, y(-0.12), y(0.03), 8, 0.09)
            K.tube("is_pipe_rail", (0, y(h - 0.029), 0), (L, y(h - 0.029), 0), 0.029, 8); K.tube("is_pipe_rail", (0, y(0.10), 0), (L, y(0.10), 0), 0.019, 6)
            with fine(K): mesh(K, 0.0, L, y(0.11), y(h - 0.04), p)
            col(K, 0, L, y(-0.2), y(solid), -0.07, 0.07)


def mesh(K, u0, u1, lo, hi, p=0.105, w=0.0021):
    """Woven wire between two heights, drawn along x: crossing strands as thin strips seen from both sides."""
    H, L = hi - lo, u1 - u0
    for sg in (1, -1):
        for i in range(int((L + H) / p)):
            a = i * p - H; t0, t1 = max(0.0, -a / H), min(1.0, (L - a) / H)
            if t1 <= t0 + 0.02: continue
            P, Q = ((u0 + a + H * t, lo + H * t if sg > 0 else hi - H * t) for t in (t0, t1))
            for o in (1, -1): K.poly("is_wire", [(P[0] - w, P[1] + sg * w, o * 0.001), (Q[0] - w, Q[1] + sg * w, o * 0.001), (Q[0] + w, Q[1] - sg * w, o * 0.001), (P[0] + w, P[1] - sg * w, o * 0.001)], (0, 0, o))


def wicket(K, a, b, h, foot):
    """Closed gate in such a fence between two (x, z) points: a pipe frame with a brace, wire, two hinges and a chain."""
    y = lambda v: BASE + foot + v; L = math.dist(a, b); c, s = (b[0] - a[0]) / L, (b[1] - a[1]) / L; q = 0.06
    with K.transform(lambda px, py, pz: (a[0] + px * c - pz * s, py, a[1] + px * s + pz * c)):
        for u in (0.0, L): K.cyl("is_pipe_rail", (u, 0), 0.036, y(-0.25), y(h + 0.10), 8); K.cyl("is_cement", (u, 0), 0.13, y(-0.12), y(0.03), 8, 0.10)
        for m, n in (((q, 0.12), (q, h)), ((L - q, 0.12), (L - q, h)), ((q, 0.12), (L - q, 0.12)), ((q, h), (L - q, h)), ((q, 0.62 * h), (L - q, 0.62 * h)), ((q, 0.12), (L - q, 0.62 * h))): K.tube("is_pipe_rail", (m[0], y(m[1]), 0), (n[0], y(n[1]), 0), 0.02, 6)
        with fine(K):
            mesh(K, q, L - q, y(0.14), y(h - 0.02))
            for v in (0.3, h - 0.2): K.box("is_strut", 0.0, q, y(v), y(v + 0.05), -0.03, 0.03)
            hang(K, (L - q, y(0.98), 0.03), (L, y(1.0), 0.045), 0.10, 0.008, 5, "is_strut")
        col(K, 0, L, y(-0.2), y(1.75), -0.07, 0.07)


def lane_fence(K, D):
    """East side of the lane: pipe posts with a rail at the top and one close to the plants, woven wire between them. Seen in 2022-09_school_road_fence_trees.jpg; its height,
    2.3 m, is measured in the photograph of 22 November 2025. Open where people cross: under the link to the Main Building and at both ends."""
    x = -103.56; rng = random.Random(9); g0, K.group = K.group, "ground_lane_d"                  # a group that follows the ground, not the level of the school
    for z0, z1 in ((-50.2, -26.2), (-18.2, 8.6)):
        g = lambda z: float(level(x, z)) - BASE; n = round((z1 - z0) / 3.0); zs = [z0 + (z1 - z0) * i / n for i in range(n + 1)]
        for z in zs: K.cyl("is_pipe_rail", (x, z), 0.030, BASE + g(z) - 0.25, BASE + g(z) + 2.33, 8); K.cyl("is_cement", (x, z), 0.12, BASE + g(z) - 0.10, BASE + g(z) + 0.05, 8, 0.10)
        y = BASE + g((z0 + z1) / 2)
        for h, r in ((2.28, 0.024), (0.30, 0.024)): K.tube("is_pipe_rail", (x, y + h, z0), (x, y + h, z1), r, 7)
        for z in zs[:-1]: K.box("is_strut", x - 0.10, x - 0.02, y + 0.02, y + 0.30, z + 1.45, z + 1.49)
        with K.transform(lambda a, b, c: (x - c, b, z0 + a)): mesh(K, 0.0, z1 - z0, y + 0.31, y + 2.26, 0.115)
        hang(K, (x + 0.03, y + 2.24, z0 + 2.0), (x + 0.03, y + 2.27, z1 - 2.0), 0.14, 0.006, 9); col(K, x - 0.06, x + 0.06, y - 0.5, y + 2.6, z0, z1)
        for i in range(int((z1 - z0) / 1.22)): D.put("hedge_green", x + 0.42 + rng.uniform(-0.03, 0.03), z0 + 0.65 + 1.22 * i, math.pi / 2 + rng.choice((0.0, math.pi)), rng.uniform(1.18, 1.30), BASE + g(z0 + 1.0))
    for z, w in ((-37.2, 0.04), (-34.9, -0.03), (-12.6, 0.06)): D.put("barrier_white", -103.95, z, math.pi / 2 + w)      # they stand on the walk in 2022-09_school_road_white_fence.jpg
    K.group = g0


KERB_N = -96.8                                                          # edge of the grass strip towards the lane north of B, see "school north strip" in ground.json


def north_strip(K, D):
    """Between Building B and the lane along the open field: a clipped hedge at the foot of the wall between the pier feet, grass with a row of mast trees and, along the kerb,
    a pipe-framed fence that keeps people from the wall. Hedge, trees and kerb line are measured in the older photograph from the Professional Schools Building, the rail of the
    fence, 1.6 m above the road, and four of the trees in the photograph of 28 February 2026. Gates and the ends of the fence are an estimate."""
    x0, x1 = RX["w1"], RX["e1"]; z = -75.3 - WZ; g = 0.14; b = (x1 - x0 - PIER) / 22; rng = random.Random(77); y = float(level(-160.0, -94.0))
    for i in range(22):
        c = x0 + PIER / 2 + b * (i + 0.5)
        for j in (-1, 0, 1): D.put("hedge_low", c + j * 1.27 + rng.uniform(-0.02, 0.02), z - 0.47 + rng.uniform(-0.02, 0.02), rng.choice((0.0, math.pi)), rng.uniform(1.26, 1.33), y)
    seen = {-209.2: 0.85, -206.25: 0.80, -197.4: 0.86, -194.45: 0.80, -170.85: 0.68, -167.9: 0.60}                       # heights of those that show in the photographs
    for k in range(-1, 31):
        x = -209.2 + 2.95 * k; s = next((v for q, v in seen.items() if abs(q - x) < 0.2), rng.uniform(0.62, 0.88)); u, w = x + rng.uniform(-0.08, 0.08), -94.65 + rng.uniform(-0.10, 0.10)
        D.put("mast_tree", u, w, rng.uniform(0, 6.28), s, y); col(K, u - 0.12, u + 0.12, y, y + 2.4, w - 0.12, w + 0.12)
    zk, zw, a, e = KERB_N + 0.20, z - OUT_PIER - 0.08, x0 - 0.22, x1 + 0.22; h = 1.46; m = zk + 1.35
    fence_line(K, [(a, zw), (a, m + 1.1)], h, g); wicket(K, (a, m + 1.1), (a, m), h, g); fence_line(K, [(a, m), (a, zk), (e, zk), (e, m)], h, g); wicket(K, (e, m), (e, m + 1.1), h, g); fence_line(K, [(e, m + 1.1), (e, zw)], h, g)
    D.put("small_tree", -111.3, -94.1, 0.4, 0.62, y); col(K, -111.45, -111.15, y, y + 2.4, -94.25, -93.95)               # planted corner at the lane, one crown in the satellite view
    for u, w, s in ((-113.6, -92.6, 0.8), (-115.6, -93.4, 0.7), (-110.4, -92.4, 0.75)): D.put("bush_green", u, w, rng.uniform(0, 6.28), s, y)


def lawn_things(K, D):
    """Drain covers in the grass, low plants at the foot of the walls and wires across the lanes. A picture of about 2021 from the ramp tower shows covers in a row near both walls
    and small shrubs between the pier feet on both sides; single places are estimates."""
    y = float(level(-166.0, -48.0))
    for x, z, a, b in ((-198.6, -57.0, 0.75, 0.32), (-204.2, -39.6, 0.6, 0.3), (-183.0, -57.4, 0.5, 0.4), (-170.4, -39.4, 0.7, 0.3), (-156.2, -56.9, 0.7, 0.32), (-143.0, -39.8, 0.5, 0.35), (-147.4, -57.3, 0.42, 0.42), (-151.8, -39.6, 0.40, 0.40), (-160.6, -39.5, 0.45, 0.35), (-165.0, -57.2, 0.42, 0.42), (-174.0, -57.4, 0.40, 0.40), (-179.2, -39.5, 0.42, 0.42), (-191.8, -57.3, 0.45, 0.35), (-188.0, -39.5, 0.40, 0.40)): K.box("is_cement_pale", x - a, x + a, y - 0.08, y + 0.035, z - b, z + b, "y")
    r = random.Random(21)
    for i in range(38):
        x, side = -140.5 - 1.95 * i + r.uniform(-0.6, 0.6), i % 2; near = x > -178
        if r.random() < (0.8 if near else 0.4): D.put(r.choice(("bush_green", "bush_green", "bush_pale")), x, -58.55 if side else -38.45, r.uniform(0, 6.28), r.uniform(0.28, 0.5), float(level(x, -48.0)) - 0.03)
    for a, b, sag in (((-117.0, BASE + 11.0, -5.6), (-101.9, BASE + 3.0, 2.0), 1.1), ((-129.0, BASE + 4.6, -5.2), (-128.9, BASE + 2.75, 3.2), 0.25), ((-141.0, BASE + 4.2, -5.2), (-140.8, BASE + 2.9, 3.6), 0.3), ((-111.4, BASE + 5.4, -58.2), (-102.0, BASE + 3.1, -49.5), 0.5)): hang(K, a, b, sag, 0.009, 9)


def parked(K, D):
    """Cars at the school: two white ones side by side beside the north-east stair, seen in the satellite view, a white pickup in the yard before the hall and a dark car under it, both in the
    photograph of 22 November 2025."""
    for kind, x, z, yaw in (("mpv_white", -110.45, -90.05, math.pi / 2), ("sedan_white", -110.2, -87.75, math.pi / 2), ("pickup_white", -114.1, -47.9, 0.02), ("sedan_black", -119.0, -46.3, math.pi)):
        D.put(kind, x, z, yaw); a, b = (2.3, 0.95) if abs(math.sin(yaw)) > 0.7 else (0.95, 2.4); col(K, x - a, x + a, BASE, BASE + 1.5, z - b, z + b)


def build(K, D):
    K.group = "integrated"; rng = random.Random(4)
    block(K, -21.7, 5, 100); block(K, -75.3, 4, 200)
    # flat sheet roof along the north side of B's east court, lit in the satellite view
    K.box("is_roofgrey", -153.0, -140.4, BASE + 2.95, BASE + 3.03, -81.6, -77.5); [K.box("is_strut", x - 0.04, x + 0.04, BASE + 0.06, BASE + 2.95, -77.7, -77.62, "yY") for x in (-152.8, -146.7, -140.6)]
    pots(K, D, tower(K), rng); west_block(K); walks(K); stalls(K); north_strip(K, D); lane_fence(K, D); parked(K, D)
    with fine(K): boards(K); lawn_things(K, D)

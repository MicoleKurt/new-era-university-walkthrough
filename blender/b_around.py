"""What stands around the campus and is seen from it: named neighbours in detail here, the neighbourhood in around_town.py.

Positions come from site_plan.py, details from photographs whose camera positions were solved (see the notes of the build).
Groups: around_<name> and around_<name>_d (fine parts). Walls reach below the ground so that slopes never show a gap.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import look
import parts
import site_plan as P
from kit import Face

B = P.BUILDINGS
ONLY = [n for n in os.environ.get("NEU_AROUND", "").split(",") if n]        # build a few parts only, while working on them

for _n, _f, _c, _o in (
    ("ar_white", "stucco", "#e8e2d9", dict(dirt=0.45, streak=0.5)), ("ar_white_old", "stucco", "#d9d5cb", dict(dirt=0.8, streak=0.8)), ("ar_blush", "stucco", "#d6c3b4", dict(dirt=0.5, streak=0.45)), ("ar_tan", "stucco", "#cdb995", dict(dirt=0.5, streak=0.5)),
    ("ar_terra", "granite", "#b4714c", dict(keep=0.04, m=2.6, rough=(0.35, 0.7), dirt=0.4, streak=0.35)), ("ar_terra_dark", "smooth", "#7d4433", {}), ("ar_stone", "stucco", "#aaa59b", dict(dirt=0.6, streak=0.5)),
    ("ar_gold", "tile", "#a87d2e", dict(m=1.1, keep=0.04, rough=(0.22, 0.5), dirt=0.5, streak=0.6)), ("ar_gold_top", "tile", "#6e4a3a", dict(m=1.1, keep=0.04, dirt=0.4)),
    ("ar_glass", "glass", "#0d211f", {}), ("ar_glass_grey", "glass", "#1b2226", {}), ("ar_screen", "glass", "#5a6d74", {}), ("ar_frame", "metal", "#dcdad4", {}), ("ar_dark", "metal", "#24262a", {}), ("ar_letters", "metal", "#2b2a2b", {}),
    ("ar_roof_pale", "seam", "#cfcdc6", dict(pitch=0.45, dirt=0.6)), ("ar_roof_grey", "seam", "#8d8a88", dict(pitch=0.5, dirt=0.7)), ("ar_roof_teal", "seam", "#4f7a75", dict(pitch=0.45)), ("ar_deck", "concrete", "#a39d92", dict(dirt=0.8)), ("ar_porch", "smooth", "#bfa99a", dict(dirt=0.5)),
    ("ar_step", "castcrete", "#b79f84", {}), ("ar_step_dark", "granite", "#5b4238", {}), ("ar_door", "smooth", "#7e2f28", {}), ("ar_pool", "clear", "#2f6f70", {}), ("ar_steel", "metal", "#c9ccd0", {}), ("ar_concrete", "concrete", "#aaa59c", dict(dirt=0.9, streak=0.9)),
):
    look.define(_n, _f, _c, **_o)


# ------------------------------------------------------------------ helpers
class Shift:
    """Builds with y counted from the ground at (x, z)."""

    def __new__(cls, K, x, z): y = P.ground(x, z); return K.transform(lambda a, b, c: (a, b + y, c))


def groups(K, name): K.group = "around_" + name; return K.group, K.group + "_d"


def fine(K, on=True): K.group = K.group.removesuffix("_d") + ("_d" if on else "")


def pane(K, F, u0, u1, v0, v1, cols=2, rows=2, glass="ar_glass", frame="ar_frame", d=0.0, bar=0.05, edge=0.07):
    """Window as flat faces: glass and, a little in front, its frame and bars."""
    F.quad(glass, u0, u1, v0, v1, d); g = K.group; fine(K); e = d + 0.03
    for a, b, c, f in ((u0, u1, v0, v0 + edge), (u0, u1, v1 - edge, v1), (u0, u0 + edge, v0 + edge, v1 - edge), (u1 - edge, u1, v0 + edge, v1 - edge)): F.quad(frame, a, b, c, f, e)
    for i in range(1, cols): u = u0 + (u1 - u0) * i / cols; F.quad(frame, u - bar / 2, u + bar / 2, v0 + edge, v1 - edge, e)
    for j in range(1, rows): v = v0 + (v1 - v0) * j / rows; F.quad(frame, u0 + edge, u1 - edge, v - bar / 2, v + bar / 2, e + 0.004)
    K.group = g


def slab(F, mat, u0, u1, v0, v1, d0, d1, ends=False): F.box(mat, u0, u1, v0, v1, d0, d1, "" if ends else {"Z": "zxX", "z": "ZxX", "X": "xzZ", "x": "XzZ"}[F.facing])


class Wall(Face):
    def __init__(self, K, x, y, z, facing): super().__init__(K, (x, y, z), facing); self.facing = facing


def arch(F, mat, u0, u1, spring, top, d=0.0, n=8, soffit=0.0, soffit_mat=None, rise=None):
    """Wall piece above a round arch between u0 and u1, up to `top`, with the underside of the arch."""
    c, r = (u0 + u1) / 2, (u1 - u0) / 2; h = rise or r; q = [(c - r * math.cos(math.pi * i / n), spring + h * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (a, b), (e, f) in zip(q, q[1:]):
        F.poly(mat, [(a, b), (e, f), (e, top), (a, top)], d)
        if soffit: F.k.poly(soffit_mat or mat, [F.p(a, b, d), F.p(e, f, d), F.p(e, f, d - soffit), F.p(a, b, d - soffit)], (c - (a + e) / 2) * np.array([F.u[0], 0, F.u[1]]) + np.array([0, spring - (b + f) / 2 - 1e-3, 0]))
    return q


# ------------------------------------------------------------------ College of Evangelical Ministry, School for Ministers
ROWS = ((0.75, 2.85), (5.0, 6.95), (9.35, 11.25), (13.75, 15.65), (18.05, 19.85), (22.0, 24.45))        # sills and heads of the six floors
PANELS = ((3.25, 4.6), (7.4, 8.9), (11.8, 13.3), (16.15, 17.65), (20.2, 21.6))


def bays(K, F, centres, half=1.4, near=True):
    """Six floors between white pilasters that join in round arches; the windows lie half a metre back."""
    D = 0.55; spring, top = 24.6 - half, 25.2; edges = sorted(centres); seg = 8 if near else 5
    for a, b in zip(edges, edges[1:]): F.quad("ar_white", a + half, b - half, 0, top)
    for c in edges:
        u0, u1 = c - half, c + half; arch(F, "ar_white", u0, u1, spring, top, 0.0, seg, D if near else 0.0)
        for u, s in ((u0, 1), (u1, -1)): K.poly("ar_white", [F.p(u, 0, 0), F.p(u, spring, 0), F.p(u, spring, -D), F.p(u, 0, -D)], (s * F.u[0], 0, s * F.u[1]))
        F.quad("ar_blush", u0, u1, 0, spring + half, -D)
        for i, (v0, v1) in enumerate(ROWS):
            w = 1.02
            if i < 5: pane(K, F, c - w, c + w, v0, v1, 3 if near else 2, 3 if near else 2, d=-D + 0.03, bar=0.055)
            else:                                             # top floor: arched window
                n = 8 if near else 5; r = 1.12; s = v1 - r + 0.12; q = [(c + r * math.cos(math.pi * k / n), s + r * math.sin(math.pi * k / n)) for k in range(n + 1)]; F.poly("ar_glass", [(c - r, v0), (c + r, v0)] + q, -D + 0.03)
                g = K.group; fine(K)
                for u in (c - r / 3, c + r / 3): F.quad("ar_frame", u - 0.028, u + 0.028, v0, s + r * 0.93, -D + 0.06)
                for v in (v0 + 0.03, v0 + 0.62, s, ): F.quad("ar_frame", c - r, c + r, v - 0.03, v + 0.03, -D + 0.064)
                for (a, b), (e, f) in zip(q, q[1:]): F.poly("ar_frame", [(a, b), (e, f), (c + (e - c) * 0.94, s + (f - s) * 0.94), (c + (a - c) * 0.94, s + (b - s) * 0.94)], -D + 0.062)
                K.group = g
        for v0, v1 in PANELS: slab(F, "ar_tan", u0, u1, v0, v1, -D, -D + 0.16)


def attic(K, F, length, y=25.62, pitch=3.5):
    """Screen round the roof: kerb, pillars, grey glass and a beam on top."""
    slab(F, "ar_stone", 0, length, y - 0.02, y + 0.42, -0.75, -0.25); slab(F, "ar_stone", 0, length, 27.65, 28.35, -0.8, -0.2); F.quad("ar_screen", 0, length, y + 0.42, 27.65, -0.5)
    n = max(1, round(length / pitch)); g = K.group
    for i in range(n + 1): u = length * i / n; F.box("ar_stone", max(0, u - 0.24), min(length, u + 0.24), y + 0.42, 27.65, -0.75, -0.25, "yY")
    fine(K)
    for i in range(n * 3): u = length * (i + 0.5) / (n * 3); F.quad("ar_frame", u - 0.03, u + 0.03, y + 0.42, 27.65, -0.47)
    K.group = g


def stair_tower(K, x, z0, z1, side):
    """Terracotta block at the end of a wing: grey bands, slit windows under small hoods, a tall glazed strip over the door."""
    d = 3.5; T = 26.2; F = Wall(K, x + side * d, 0, z1 if side > 0 else z0, "X" if side > 0 else "x"); L = z1 - z0; c = L / 2
    bands = ((22.75, 23.17), (18.67, 19.2), (14.41, 14.99), (10.22, 10.86), (5.7, 6.36), (0.0, 1.5)); K.box("ar_terra", min(x, x + side * d), max(x, x + side * d), 0, T, z0, z1, "y", "ar_deck")
    K.box("ar_terra_dark", min(x - side * 0.2, x + side * (d + 0.12)), max(x - side * 0.2, x + side * (d + 0.12)), T - 0.05, T + 0.16, z0 - 0.12, z1 + 0.12)
    for v0, v1 in bands:
        for a, b in ((0, 1.05), (L - 1.05, L)): F.quad("ar_stone", a, b, v0, v1, 0.02)
        for z, f in ((z1, "Z"), (z0, "z")):
            S = Wall(K, min(x, x + side * d) if f == "Z" else max(x, x + side * d), 0, z, f); S.quad("ar_stone", 0, d, v0, v1, 0.02)
    # the strip: grey side walls, white frame, green glass
    slab(F, "ar_stone", c - 3.85, c + 3.85, 2.4, 25.0, 0, 0.25, True); slab(F, "ar_white", c - 3.1, c + 3.1, 3.0, 24.7, 0.2, 0.42, True); pane(K, F, c - 2.02, c + 2.02, 4.1, 23.95, 4, 14, "ar_glass", d=0.44, bar=0.06, edge=0.10)
    slab(F, "ar_white", c - 4.4, c + 4.4, 24.75, 25.35, 0, 0.95, True); slab(F, "ar_white", c - 4.0, c + 4.0, 2.55, 2.8, 0, 1.9, True)
    F.quad("ar_white", c - 2.9, c + 2.9, 0, 2.55, 0.03); F.quad("ar_door", c + 1.0, c + 2.1, 0, 2.2, 0.05); F.quad("ar_glass", c - 1.7, c + 0.5, 0, 2.3, 0.05)
    g = K.group; fine(K)
    for v0, v1 in bands:
        for u in (2.0, L - 2.0):
            if v0 > 0 or True: v = max(v0, 1.75); F.quad("ar_glass", u - 1.05, u + 1.05, v - 0.12, v + 0.55, 0.03); slab(F, "ar_white", u - 1.25, u + 1.25, v + 0.6, v + 0.72, 0, 0.55, True); [F.quad("ar_frame", u + o - 0.03, u + o + 0.03, v - 0.12, v + 0.55, 0.05) for o in (-0.35, 0.35)]
    for v in np.arange(4.2, 24, 4.13):
        for s in (-1, 1): F.box("ar_white", c + s * 3.35 - 0.28, c + s * 3.35 + 0.28, v, v + 0.12, 0.25, 0.85); F.box("ar_dark", c + s * 3.35 - 0.16, c + s * 3.35 + 0.16, v - 0.55, v - 0.2, 0.25, 0.32)
    K.group = g


def ministry(K, D):
    b = B["ministry"]; groups(K, "ministry"); xw, _, xe, _ = b["south"]; xe = -243.4; xw = -321.2; N0, N1, S0, S1 = 97.7, 119.0, 129.0, 149.0; T = 25.2
    with Shift(K, -282, 123):
        east = [xe + 2.18 + 0 - 3.546 * i - 4.36 for i in range(8)]; west = [-295.6 - 3.41 * i for i in range(8)]; full = [xe - 2.2 - 3.5 * i for i in range(22)]
        # ---- south wing, front
        F = Wall(K, 0, 0, S1, "Z"); bays(K, F, east); bays(K, F, west)
        for a, c in ((max(east) + 1.4, xe), (xw, min(west) - 1.4), (max(west) + 1.4, -292.6), (-269.9, min(east) - 1.4)): F.quad("ar_white", a, c, 0, T)
        # ---- south wing, back; north wing, both sides
        inner = [x for x in full if not -293.5 < x < -263.5]
        for z, f in ((S0, "z"), (N1, "Z")):
            F = Wall(K, 0, 0, z, f); s = 1 if f == "Z" else -1; q = sorted(s * x for x in inner); bays(K, F, q[: 7 if s > 0 else 6], near=False); e = q[7 if s > 0 else 6 :]; bays(K, F, e, near=False)
            u0, u1 = sorted((s * xw, s * xe)); F.quad("ar_white", u0, q[0] - 1.4, 0, T); F.quad("ar_white", q[-1] + 1.4, u1, 0, T); F.quad("ar_white", q[6 if s > 0 else 5] + 1.4, e[0] - 1.4, 0, T)
        F = Wall(K, 0, 0, N0, "z"); q = sorted(-x for x in [-245.4 - 3.49 * i for i in range(10)]); r = sorted(-x for x in [-287.9 - 3.45 * i for i in range(10)]); bays(K, F, q); bays(K, F, r)
        F.quad("ar_white", -xe, q[0] - 1.4, 0, T); F.quad("ar_white", r[-1] + 1.4, -xw, 0, T); a, c = q[-1] + 1.4, r[0] - 1.4
        # glazed stair in the middle of the north front, round at the top
        F.quad("ar_tan", a, c, 0, T); m = 281.9; slab(F, "ar_tan", m - 3.3, m + 3.3, 0, 26.6, 0, 0.7, True); arch(F, "ar_tan", m - 3.3, m + 3.3, 26.6, 26.62, 0.7, 2, rise=0.01); n = 10
        cap = [(m + 3.3 * math.cos(math.pi * i / n), 26.6 + 2.6 * math.sin(math.pi * i / n)) for i in range(n + 1)]; F.poly("ar_tan", cap, 0.7)
        for (u, v), (w, y) in zip(cap, cap[1:]): K.poly("ar_tan", [F.p(u, v, 0.7), F.p(w, y, 0.7), F.p(w, y, -0.6), F.p(u, v, -0.6)], (((u + w) / 2 - m) * F.u[0], (v + y) / 2 - 26.6 + 0.01, 0))
        pane(K, F, m - 2.0, m + 2.0, 1.8, 27.2, 4, 18, d=0.73, bar=0.06)
        # ---- ends of the wings
        for z0, z1, a, c in ((N0, N1, 101.3, 116.8), (S0, S1, 131.0, 146.5)):
            for x, f, s in ((xe, "X", 1), (xw, "x", -1)): K.poly("ar_blush", [(x, 0, z0), (x, 0, z1), (x, T, z1), (x, T, z0)], (s, 0, 0)); stair_tower(K, x, a, c, s)
        # ---- cornice, screens and roofs
        for z0, z1 in ((N0, N1), (S0, S1)):
            K.box("ar_terra_dark", xw - 0.12, xe + 0.12, T, T + 0.2, z0 - 0.12, z1 + 0.12, "Y"); K.box("ar_stone", xw - 0.05, xe + 0.05, T + 0.2, 25.62, z0 - 0.05, z1 + 0.05, "y", "ar_deck")
            for f, x, z, L in (("Z", xw, z1, xe - xw), ("z", xe, z0, xe - xw), ("X", xe, z1, z1 - z0), ("x", xw, z0, z1 - z0)): attic(K, Wall(K, x, 0, z, f), L)
            parts.hip(K, "ar_roof_pale", xw + 1.4, xe - 1.4, z0 + 1.4, z1 - 1.4, 26.3, 1.9, thick=0.5)
        # link between the wings: roof with condensers
        K.box("ar_white", -293, -264, 0, 23.6, N1, S0, "yzZ", "ar_deck"); g = K.group; fine(K); [K.box("ar_frame", x, x + 1.1, 23.6, 24.9, z, z + 0.8, "y") for x in np.arange(-290.5, -272, 2.1) for z in (120.6, 122.6, 124.6, 126.6)]; K.group = g
        # ---- middle of the south front: six gold columns under the sign
        x0, x1, zf = -292.6, -269.9, 151.6; K.box("ar_terra", x0, x1, 5.4, 28.7, S0 + 9, S1 + 0.25, "yYz"); W = Wall(K, 0, 0, S1 + 0.3, "Z"); W.quad("ar_glass_grey", x0 + 1.5, x1 - 1.5, 5.4, 28.7, 0.02)
        for i in range(6):
            x = -289.65 + 3.36 * i; K.cyl("ar_gold", (x, S1 + 0.35), 1.28, 5.4, 26.45, 16, caps=False); K.cyl("ar_gold_top", (x, S1 + 0.35), 1.285, 26.45, 28.75, 16, caps=False)
        K.box("ar_blush", x0, x1, 28.7, 33.3, 145.4, zf, "z", "ar_deck"); K.box("ar_blush", -287.4, -275.2, 33.3, 34.0, zf - 0.7, zf, "y"); K.box("ar_stone", x0 - 0.08, x1 + 0.08, 28.62, 28.72, 145.4, zf + 0.08, "z")
        W = Wall(K, 0, 0, zf, "Z"); c = -281.3; n = 24; disc = [(c + 2.45 * math.cos(2 * math.pi * i / n), 33.9 + 2.45 * math.sin(2 * math.pi * i / n)) for i in range(n)]; W.extrude("ar_blush", disc, -0.7, 0.10)
        for r, m, d in ((1.75, "ar_letters", 0.13), (1.55, "ar_blush", 0.15), (0.0, None, 0)):
            if m: W.poly(m, [(c + r * math.cos(2 * math.pi * i / n), 33.6 + r * math.sin(2 * math.pi * i / n)) for i in range(n)], d)
        W.poly("ar_letters", [(c - 0.8, 34.4), (c - 0.8, 33.2), (c, 32.5), (c + 0.8, 33.2), (c + 0.8, 34.4)][::-1], 0.17); W.poly("ar_blush", [(c - 0.55, 34.15), (c - 0.55, 33.3), (c, 32.85), (c + 0.55, 33.3), (c + 0.55, 34.15)][::-1], 0.19)
        for v in (29.9, 31.1, 32.2): slab(W, "ar_stone", x0, x1, v, v + 0.035, 0, 0.012)
        parts.text(K, "IGLESIA NI CRISTO (CHURCH OF CHRIST)", c, 31.55, zf + 0.06, 0.92, "ar_letters", 0.92, 0.10); parts.text(K, "SCHOOL FOR MINISTERS", c, 30.15, zf + 0.06, 1.9, "ar_letters", 0.82, 0.12)
        for x, s in ((x0, -1), (x1, 1)): K.poly("ar_blush", [(x, 26, 145.4), (x, 26, S0 + 1), (x, 28.6, S0 + 1), (x, 31.6, 145.4)], (s, 0, 0))
        parts.slope(K, "ar_roof_pale", [(x1, 28.6, S0 + 1), (x0, 28.6, S0 + 1), (x0, 31.6, 145.4), (x1, 31.6, 145.4)]); K.poly("ar_blush", [(x0, 26, S0 + 1), (x1, 26, S0 + 1), (x1, 28.6, S0 + 1), (x0, 28.6, S0 + 1)], (0, 0, -1))
        # ---- porch: a thin slab on slim columns, a landing and banded steps
        K.box("ar_porch", -294.8, -272.4, 5.05, 5.5, S1 + 0.02, 156.0, "z", "ar_porch"); K.box("ar_porch", -294.8, -272.4, 0.0, 0.9, S1 + 0.02, 153.2, "yz", "ar_step"); [K.cyl("ar_white", (x, 152.6), 0.28, 0.9, 5.05, 12, caps=False) for x in (-293.2, -286.8, -280.4, -274.0)]
        for i in range(5): K.box("ar_step" if i % 2 else "ar_step_dark", -293.5, -271.5, 0, 0.9 - 0.17 * (i + 1), 153.2 + 0.9 * i, 153.2 + 0.9 * (i + 1), "yz")
        W = Wall(K, 0, 0, S1, "Z"); W.quad("ar_blush", x0, x1, 0, 5.4, 0.02); pane(K, W, x0 + 2, x1 - 2, 0.9, 4.4, 9, 2, "ar_glass_grey", d=0.05)
        # planters and the long pool along the front
        K.box("ar_blush", -322.6, -296.2, 0, 0.55, 151.2, 156.2, "y", "ar_pool"); K.box("ar_blush", -322.9, -295.9, 0, 0.7, 156.2, 156.5, "y"); K.box("ar_blush", -322.9, -322.6, 0, 0.7, 151.2, 156.5, "y")
        # flags
        g = K.group; fine(K)
        for i, (x, z, c) in enumerate(((-292.9, 175.4, "flag_green"), (-290.2, 174.4, "flag_blue"), (-287.6, 173.4, "flag_white"))):
            K.cyl("ar_steel", (x, z), 0.07, 0, 11.5, 8, 0.04)
            for j in range(4):
                a, e = 0.55 * j, 0.55 * (j + 1); y = 9.4 - 0.22 * j; dz = 0.18 * math.sin(j * 1.7 + i); m = {0: ("flag_green", "flag_white", "flag_red")[min(2, j)], 1: "flag_blue", 2: c}[i]
                for s in (1, -1): K.poly(m, [(x + 0.06 + a, y, z + dz), (x + 0.06 + e, y - 0.22, z + dz * 0.3), (x + 0.06 + e, y + 1.55, z + dz * 0.3), (x + 0.06 + a, y + 1.8, z + dz)], (0, 0, s))
        K.group = g
    parts.col(K, xw - 3.6, xe + 3.6, LOW, 30, N0, N1); parts.col(K, xw - 3.6, xe + 3.6, LOW, 30, S0, S1); parts.col(K, -293, -264, LOW, 30, N1, S0)


LOW = P.LOW
TIER_A = dict(ministry=ministry)


def build(K, D):
    for n, f in TIER_A.items():
        if not ONLY or n in ONLY: f(K, D)

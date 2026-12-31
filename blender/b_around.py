"""What stands around the campus and is seen from it: named neighbours in detail here, the neighbourhood in around_town.py.

Positions come from site_plan.py, details from photographs whose camera positions were solved (see the notes of the build).
Groups: around_<name> and around_<name>_d (fine parts). Walls reach below the ground so that slopes never show a gap.
"""
import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import look
import relief
import terrain
import parts
import site_plan as P
from kit import Face

B = P.BUILDINGS
ONLY = [n for n in os.environ.get("NEU_AROUND", "").split(",") if n]        # build a few parts only, while working on them

for _n, _f, _c, _o in (
    ("ar_white", "stucco", "#e8e2d9", dict(dirt=0.45, streak=0.5)), ("ar_white_old", "stucco", "#d9d5cb", dict(dirt=0.8, streak=0.8)), ("ar_blush", "stucco", "#d6c3b4", dict(dirt=0.5, streak=0.45)), ("ar_tan", "stucco", "#cdb995", dict(dirt=0.5, streak=0.5)),
    ("ar_joint", "plain", "#8a5a43", {}), ("ar_terra", "granite", "#c08663", dict(keep=0.04, m=2.6, rough=(0.35, 0.7), dirt=0.4, streak=0.35)), ("ar_terra_dark", "smooth", "#7d4433", {}), ("ar_stone", "stucco", "#aaa59b", dict(dirt=0.6, streak=0.5)), ("ar_end_wall", "smooth", "#e9dfc9", dict(dirt=0.35, streak=0.30)), ("ar_attic", "stucco", "#d3ccbf", dict(dirt=0.6, streak=0.6)), ("ar_house_roof", "corrugated", "#73777a", dict(dirt=0.9)),
    ("ar_gold", "tile", "#c9ac86", dict(m=1.1, keep=0.04, rough=(0.30, 0.55), dirt=0.5, streak=0.6)), ("ar_glass_teal", "glass", "#17555e", {}), ("ar_fence", "stucco", "#e0ccb2", dict(dirt=0.7, streak=0.6)), ("ar_picket", "metal", "#4a4039", dict(dirt=0.4)), ("ar_gold_top", "tile", "#8d6a55", dict(m=1.1, keep=0.04, dirt=0.4)),
    ("ar_glass", "glass", "#14352f", {}), ("ar_glass_grey", "glass", "#1b2226", {}), ("ar_screen", "glass", "#4b626c", {}), ("ar_frame", "metal", "#dcdad4", {}), ("ar_dark", "metal", "#24262a", {}), ("ar_letters", "metal", "#2b2a2b", {}),
    ("ar_roof_pale", "seam", "#cfcdc6", dict(pitch=0.45, dirt=0.6)), ("ar_roof_grey", "seam", "#8d8a88", dict(pitch=0.5, dirt=0.7)), ("ar_roof_teal", "seam", "#4f7a75", dict(pitch=0.45)), ("ar_deck", "concrete", "#a39d92", dict(dirt=0.8)), ("ar_porch", "smooth", "#bfa99a", dict(dirt=0.5)),
    ("ar_step", "castcrete", "#b79f84", {}), ("ar_step_dark", "granite", "#5b4238", {}), ("ar_door", "smooth", "#7e2f28", {}), ("ar_pool", "clear", "#2f6f70", {}), ("ar_steel", "metal", "#c9ccd0", {}), ("ar_louvre", "metal", "#8f9092", dict(dirt=0.3)), ("ar_concrete", "concrete", "#aaa59c", dict(dirt=0.9, streak=0.9)),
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


BACK = dict(Z="z", z="Z", X="x", x="X"); ENDS = dict(Z="xX", z="xX", X="zZ", x="zZ")


def gable(K, mat, x0, x1, z0, z1, y, rise, along="x", soffit=None, thick=0.10):
    """Gable roof with closed edges, so that it has a thickness from every side."""
    parts.gable(K, mat, x0, x1, z0, z1, y, rise, along, soffit, thick); t = lambda x, h, z: (x, h, z) if along == "x" else (z, h, x); a, b, c, d = (x0, x1, z0, z1) if along == "x" else (z0, z1, x0, x1); m = (c + d) / 2
    for z, s in ((c, -1), (d, 1)):
        K.poly(mat, [t(a, y - thick, z), t(b, y - thick, z), t(b, y, z), t(a, y, z)], t(0, 0, s))
        for x, e in ((a, -1), (b, 1)): K.poly(mat, [t(x, y - thick, z), t(x, y, z), t(x, y + rise, m), t(x, y + rise - thick, m)], t(e, 0, 0))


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
    F.box("ar_attic", 0, length, y - 0.02, y + 0.42, -0.75, -0.25, ENDS[F.facing]); F.box("ar_attic", 0, length, 27.65, 28.35, -0.8, -0.2, ENDS[F.facing]); F.quad("ar_screen", 0, length, y + 0.42, 27.65, -0.5)
    K.poly("ar_screen", [F.p(u, v, -0.51) for u, v in ((0, y + 0.42), (length, y + 0.42), (length, 27.65), (0, 27.65))], (-F.n[0], 0, -F.n[1]))
    n = max(1, round(length / pitch)); g = K.group
    for i in range(n + 1): u = length * i / n; F.box("ar_attic", max(0, u - 0.24), min(length, u + 0.24), y + 0.42, 27.65, -0.75, -0.25, "yY")
    fine(K)
    for i in range(n * 3): u = length * (i + 0.5) / (n * 3); F.quad("ar_frame", u - 0.03, u + 0.03, y + 0.42, 27.65, -0.47)
    K.group = g


def stair_tower(K, x, z0, z1, side):
    """Terracotta block at the end of a wing: grey bands, slit windows under small hoods, a tall glazed strip over the door."""
    d = 3.5; T = 26.2; F = Wall(K, x + side * d, 0, z1 if side > 0 else z0, "X" if side > 0 else "x"); L = z1 - z0; c = L / 2
    bands = ((22.75, 23.17), (18.67, 19.2), (14.41, 14.99), (10.22, 10.86), (5.7, 6.36), (0.0, 1.5)); K.box("ar_terra", min(x, x + side * d), max(x, x + side * d), 0, T, z0, z1, "y", "ar_deck")
    K.box("ar_terra_dark", min(x - side * 0.2, x + side * (d + 0.12)), max(x - side * 0.2, x + side * (d + 0.12)), T - 0.05, T + 0.16, z0 - 0.12, z1 + 0.12)
    for v0, v1 in bands:
        for a, b in ((0, 1.05), (L - 1.05, L)): F.quad("ar_attic", a, b, v0, v1, 0.02)
        for z, f in ((z1, "Z"), (z0, "z")):
            S = Wall(K, min(x, x + side * d) if f == "Z" else max(x, x + side * d), 0, z, f); S.quad("ar_attic", 0, d, v0, v1, 0.02)
    g = K.group; fine(K); edges = [T] + [q for r in bands for q in r[::-1]]          # two joints between every pair of bands, on the sides and beside the glass strip (street_sfm_video_3.jpg)
    for hi, lo in zip(edges[::2], edges[1::2]):
        for v in (lo + (hi - lo) / 3, lo + (hi - lo) * 2 / 3):
            for a, b in ((0, c - 3.86), (c + 3.86, L)): F.quad("ar_joint", a, b, v - 0.012, v + 0.012, 0.012)
            for z, f in ((z1, "Z"), (z0, "z")): Wall(K, min(x, x + side * d) if f == "Z" else max(x, x + side * d), 0, z, f).quad("ar_joint", 0, d, v - 0.012, v + 0.012, 0.012)
    K.group = g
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
        for a, c in ((max(east) + 1.4, xe), (xw, min(west) - 1.4), (max(west) + 1.4, -293.4), (-272.4, min(east) - 1.4)): F.quad("ar_white", a, c, 0, T)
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
            for x, f, s in ((xe, "X", 1), (xw, "x", -1)): [K.poly("ar_blush", [(x, 0, p), (x, 0, q), (x, T, q), (x, T, p)], (s, 0, 0)) for p, q in ((z0, a), (c, z1))]; stair_tower(K, x, a, c, s)
        for z0, z1 in ((N0, N1), (S0, S1)):                                                          # plinth, reaches below the ground
            K.box("ar_stone", xw - 0.06, xe + 0.06, -1.0, 0.35, z1 - 0.3, z1 + 0.06, "yz"); K.box("ar_stone", xw - 0.06, xe + 0.06, -1.0, 0.35, z0 - 0.06, z0 + 0.3, "yZ"); [K.box("ar_stone", min(x, x + s * 3.56), max(x, x + s * 3.56), -1.0, 0.02, a - 0.05, c + 0.05, "yY") for x, s in ((xe, 1), (xw, -1)) for a, c in (((101.3, 116.8),) if z0 == N0 else ((131.0, 146.5),))]
        # ---- cornice, screens and roofs
        for z0, z1 in ((N0, N1), (S0, S1)):
            K.box("ar_terra_dark", xw - 0.12, xe + 0.12, T, T + 0.2, z0 - 0.12, z1 + 0.12); K.box("ar_stone", xw - 0.05, xe + 0.05, T + 0.2, 25.62, z0 - 0.05, z1 + 0.05, "y", "ar_deck")
            for f, x, z, L in (("Z", xw, z1, xe - xw), ("z", xe, z0, xe - xw), ("X", xe, z1, z1 - z0), ("x", xw, z0, z1 - z0)): attic(K, Wall(K, x, 0, z, f), L)
            parts.hip(K, "ar_roof_pale", xw + 1.4, xe - 1.4, z0 + 1.4, z1 - 1.4, 26.3, 1.9, thick=0.5)
        # link between the wings: roof with condensers
        K.box("ar_white", -293, -264, 0, 23.6, N1, S0, "yzZ", "ar_deck"); g = K.group; fine(K); [K.box("ar_frame", x, x + 1.1, 23.6, 24.9, z, z + 0.8, "y") for x in np.arange(-290.5, -272, 2.1) for z in (120.6, 122.6, 124.6, 126.6)]; K.group = g
        # ---- middle of the south front: six gold columns under the sign
        x0, x1, zf = -293.4, -272.4, 150.9; K.box("ar_terra", x0, x1, 5.4, 28.7, S0 + 9, S1 + 0.25, "yYz"); W = Wall(K, 0, 0, S1 + 0.3, "Z"); W.quad("ar_glass_teal", x0 + 1.5, x1 - 1.5, 5.4, 28.7, 0.02)          # tall teal panes between the columns, as in street_sfm_video_2.jpg
        for i in range(6):
            x = -291.3 + 3.36 * i; zc = S1 + 1.02; K.cyl("ar_gold", (x, zc), 0.70, 5.4, 25.55, 16, caps=False); K.cyl("ar_blush", (x, zc), 0.70, 25.55, 26.0, 16, 0.84, caps=False); K.cyl("ar_blush", (x, zc), 0.84, 26.0, 26.35, 16, topmat="ar_blush"); K.cyl("ar_gold_top", (x, zc), 0.70, 26.35, 28.70, 16, caps=False); slab(W, "ar_terra", x - 0.42, x + 0.42, 5.4, 28.7, 0.02, 0.30, True)
        for v in (9.3, 13.6, 17.9, 22.2): slab(W, "ar_stone", x0 + 1.5, x1 - 1.5, v - 0.09, v + 0.09, 0.02, 0.12, True)
        K.box("ar_blush", x0 - 0.7, x1 + 0.7, 28.7, 33.4, 145.4, zf, "", "ar_deck"); K.box("ar_blush", -289.0, -276.8, 33.4, 34.1, zf - 0.7, zf, "y"); K.box("ar_stone", x0 - 0.78, x1 + 0.78, 28.62, 28.72, 145.4, zf + 0.08, "z")
        W = Wall(K, 0, 0, zf, "Z"); c = -282.9; n = 24; disc = [(c + 2.45 * math.cos(2 * math.pi * i / n), 33.9 + 2.45 * math.sin(2 * math.pi * i / n)) for i in range(n)]; W.extrude("ar_blush", disc, -0.7, 0.10); K.poly("ar_blush", [W.p(u, v, -0.7) for u, v in disc], (0, 0, -1))
        for r, m, d in ((1.75, "ar_letters", 0.13), (1.55, "ar_blush", 0.15), (0.0, None, 0)):
            if m: W.poly(m, [(c + r * math.cos(2 * math.pi * i / n), 33.6 + r * math.sin(2 * math.pi * i / n)) for i in range(n)], d)
        W.poly("ar_letters", [(c - 0.8, 34.4), (c - 0.8, 33.2), (c, 32.5), (c + 0.8, 33.2), (c + 0.8, 34.4)][::-1], 0.17); W.poly("ar_blush", [(c - 0.55, 34.15), (c - 0.55, 33.3), (c, 32.85), (c + 0.55, 33.3), (c + 0.55, 34.15)][::-1], 0.19)
        for v in (29.9, 31.1, 32.2): slab(W, "ar_stone", x0 - 0.7, x1 + 0.7, v, v + 0.035, 0, 0.012)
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
                a, e = 0.55 * j, 0.55 * (j + 1); wave = lambda t: (9.6 - 0.10 * t - 0.05 * t * t, 0.16 * t**0.5 * math.sin(t * 1.5 + i)); (y, dz), (y1, dz1) = wave(j), wave(j + 1); m = {0: ("flag_green", "flag_white", "flag_red")[min(2, j)], 1: "flag_blue", 2: c}[i]
                for s in (1, -1): K.poly(m, [(x + 0.06 + a, y, z + dz), (x + 0.06 + e, y1, z + dz1), (x + 0.06 + e, y1 + 1.35, z + dz1), (x + 0.06 + a, y + 1.35, z + dz)], (0, 0, s))
        K.group = g
    parts.col(K, xw - 3.6, xe + 3.6, LOW, 30, N0, N1); parts.col(K, xw - 3.6, xe + 3.6, LOW, 30, S0, S1); parts.col(K, -293, -264, LOW, 30, N1, S0)



def fence(K, x0, z0, x1, z1, mat="ar_fence", step=3.0):
    """Fence of the Ministers' grounds as in the street pictures (street_sfm_video_*.jpg): square posts with a chamfered cap, a low wall, flat dark pickets
    that rise above the last of three thin rails, a round disc on the rails at every fourth picket."""
    L = math.hypot(x1 - x0, z1 - z0); n = max(1, round(L / step)); w = L / n; a = math.degrees(math.atan2(z1 - z0, x1 - x0)); g = K.group; p = 26
    with K.transform(parts.turned(x0, z0, a)):
        for i in range(n): K.box(mat, w * i, w * (i + 1), -0.4, 0.44, -0.09, 0.09, "yxX"); K.box(mat, w * i, w * (i + 1), 0.44, 0.50, -0.12, 0.12, "xX")
        for i in range(n + 1):
            u = w * i; K.box(mat, u - 0.21, u + 0.21, -0.4, 2.08, -0.21, 0.21, "yY"); q = [[(u + s * r, y, t * r) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for r, y in ((0.21, 2.08), (0.09, 2.20))]
            for k in range(4): b, c = q[0][k], q[0][(k + 1) % 4]; K.poly(mat, [b, c, q[1][(k + 1) % 4], q[1][k]], ((b[0] + c[0]) / 2 - u, 0.12, (b[2] + c[2]) / 2))
            K.poly(mat, q[1], (0, 1, 0))
        parts.col(K, 0, L, -0.4, 2.1, -0.12, 0.12); fine(K)
        for i in range(n):
            a0, a1 = w * i + 0.21, w * (i + 1) - 0.21; d = (a1 - a0) / p
            for k in range(p):
                u = a0 + d * (k + 0.5)
                for s in (1, -1): K.poly("ar_picket", [(u - 0.032, 0.55, s * 0.006), (u + 0.032, 0.55, s * 0.006), (u + 0.032, 1.95, s * 0.006), (u - 0.032, 1.95, s * 0.006)], (0, 0, s))
            for v in (0.72, 1.20, 1.70): K.box(mat, a0, a1, v - 0.012, v + 0.012, -0.022, 0.022, "xX")
            K.box(mat, a0, a1, 1.822, 1.838, -0.014, 0.014, "xX")
            for v in (0.72, 1.20, 1.70):
                for k in range(2, p, 4):
                    u = a0 + d * (k + 0.5)
                    for s in (1, -1): K.poly(mat, [(u + 0.062 * math.cos(math.pi * m / 3), v + 0.055 * math.sin(math.pi * m / 3), s * 0.030) for m in range(6)], (0, 0, s))
    K.group = g


def ministry_grounds(K, D):
    """Covered parking, gates and the fence along Central Avenue."""
    b = B["ministry"]; groups(K, "ministry_yard"); y = LOW
    with Shift(K, -282, 160):
        x0, z0, x1, z1 = b["long_shed"]; n = 9; w = (x1 - x0) / n
        for i in range(n):
            a = x0 + w * i; parts.slope(K, "ar_shed_cream", [(a + 0.05, 3.0, z1), (a + w - 0.05, 3.0, z1), (a + w - 0.05, 3.5, z0), (a + 0.05, 3.5, z0)]); K.poly("ar_steel", [(a + 0.05, 2.94, z1), (a + w - 0.05, 2.94, z1), (a + w - 0.05, 3.44, z0), (a + 0.05, 3.44, z0)], (0, -1, 0)); K.box("ar_steel", a + 0.05, a + w - 0.05, 2.86, 3.02, z1 - 0.02, z1 + 0.04)
            for z, h in ((z0 + 0.3, 3.4), (z1 - 1.2, 3.0)): K.cyl("ar_steel", (a + 0.3, z), 0.06, 0, h, 6, caps=False)
        for a, c in ((-257.3, -250.5), (-266.0, -257.7), (-275.4, -266.4), (-284.8, -275.8), (-314.0, -296.0)):
            parts.slope(K, "ar_roof_teal", [(c, 2.3, 91.6), (a, 2.3, 91.6), (a, 2.75, 96.4), (c, 2.75, 96.4)]); K.poly("ar_dark", [(a, 2.24, 91.6), (c, 2.24, 91.6), (c, 2.69, 96.4), (a, 2.69, 96.4)], (0, -1, 0))
            for x in (a + 0.3, c - 0.3): K.cyl("ar_dark", (x, 92.0), 0.05, 0, 2.3, 6, caps=False)
        x0, z0, x1, z1 = b["parking"]; parts.slope(K, "ar_roof_teal", [(x1, 2.5, z1), (x1, 2.5, z0), (x0, 3.0, z0), (x0, 3.0, z1)]); K.poly("ar_dark", [(x1, 2.43, z1), (x1, 2.43, z0), (x0, 2.93, z0), (x0, 2.93, z1)], (0, -1, 0))
        for z in np.arange(z0 + 0.4, z1, 4.65): K.cyl("ar_dark", (x0 + 0.5, z), 0.06, 0, 2.95, 6, caps=False); K.cyl("ar_dark", (x1 - 0.6, z), 0.06, 0, 2.55, 6, caps=False)
        # east gate: guard house under a wedge-shaped slab, a second slab over the driveway, steel gate
        q = [(-257.7, 188.2), (-260.0, 180.2), (-259.6, 174.8), (-253.2, 174.8), (-252.9, 183.6), (-254.3, 188.2)]
        from shapely.geometry import Polygon
        K.prism("ar_porch", Polygon(q), 3.0, 3.65, True, "ar_deck"); K.prism("ar_blush", Polygon(q).buffer(-0.7, join_style=2), -0.4, 3.0); K.box("ar_glass_grey", -253.72, -253.62, 1.0, 2.3, 177.0, 182.0, "x"); K.box("ar_terra", -258.6, -257.4, -0.4, 3.0, 183.0, 185.6)
        K.box("ar_white", -253.4, -243.6, 3.9, 4.3, 174.6, 184.2, "", "ar_deck"); [K.box("ar_terra", x, x + 0.7, -0.4, 3.9, z, z + 0.7, "yY") for x in (-252.6, -244.8) for z in (175.4, 182.6)]
        g = K.group; fine(K)
        for u0, u1 in ((-252.0, -248.5), (-248.3, -244.8)):
            for x in np.arange(u0, u1 + 0.01, 0.175): [K.poly("ar_dark", [(x - 0.014, 0.12, z), (x + 0.014, 0.12, z), (x + 0.014, 2.2, z), (x - 0.014, 2.2, z)], (0, 0, s)) for z, s in ((184.45, 1), (184.446, -1))]
            for v in (0.15, 1.1, 2.15): K.box("ar_dark", u0, u1, v, v + 0.06, 184.40, 184.47)
        K.group = g
        K.box("ar_porch", -321.0, -313.0, 3.0, 3.5, 175.0, 183.0, "", "ar_deck"); K.box("ar_blush", -319.8, -316.4, -0.4, 3.0, 176.2, 181.6, "yY"); K.box("ar_glass_grey", -316.42, -316.36, 1.0, 2.2, 177.0, 181.0, "x")
        av = lambda x: P.avenue(x) - 2.53          # south face on the edge of the planted strip in ground.json
        for a, c in ((-329.6, -321.2), (-312.6, -305.6), (-303.4, -260.6), (-243.4, -222.6)): fence(K, a, av(a), c, av(c))
        fence(K, -222.6, av(-222.6), -222.8, 158.0)


# ------------------------------------------------------------------ grey hall east of the chapel
def rendered_wall(px=51.2, w=40.0, h=12.2):
    """Painted plaster of the grey hall as in g1.jpg and lokal_4.jpg, 40 by 12.2 m from 0.6 m below the ground: pale blue grey, a few long cracks, rain runs
    below the gutter, damp at the foot."""
    rng = np.random.default_rng(11); W, H = int(w * px), int(h * px); Y = lambda v: (h - 0.6 - v) * px; up = lambda n, m: np.asarray(Image.fromarray((rng.random((m, n)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255 - 0.5
    a = np.ones((H, W, 3), np.float32) * np.array([194, 198, 200]); tone = 0.075 * up(9, 4) + 0.055 * up(40, 12) + 0.030 * up(340, 90) + 0.018 * up(1000, 24); a *= 1 + tone[..., None]; a *= 1 + np.dstack([up(7, 3)] * 3) * np.array([0.030, 0.012, -0.010])
    soft = np.convolve(rng.random(W + 60), np.ones(41) / 41, "same")[30 : 30 + W]; soft = (soft - soft.min()) / np.ptp(soft)
    for y0, n, reach in ((Y(9.4), 520, 2.4), (Y(6.4), 90, 1.4), (Y(3.2), 60, 1.0)):                    # runs of dirt, longest below the gutter
        for _ in range(n):
            x = int(rng.integers(0, W)); L = int(rng.exponential(reach) * px * (0.25 + soft[x])) + 6; k = rng.uniform(0.02, 0.16) * (0.35 + soft[x]) * (1 if rng.random() < 0.8 else -0.5); t = int(rng.integers(1, 6)); q = a[int(y0) : int(y0) + L, x : x + t]; q *= 1 - k * np.linspace(1, 0, L)[: q.shape[0], None, None]
    yy = (np.arange(H) - Y(1.1)) / (1.7 * px); damp = np.clip(yy, 0, 1)[:, None] * np.clip(0.55 + 1.6 * up(120, 20), 0, 1); a *= 1 - damp[..., None] * np.array([0.26, 0.24, 0.27]); a[: int(Y(9.25))] *= 0.985
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
    for x, v, dx, dv in ((6.2, 8.9, 0.5, -1.5), (9.4, 8.2, 1.1, -1.7), (11.6, 8.6, 0.9, -1.2), (12.2, 5.2, 0.4, -3.6), (17.5, 9.0, -0.6, -1.9), (21.8, 6.6, 0.3, -2.8), (26.4, 8.7, 1.4, -1.3), (30.1, 4.6, -0.3, -2.6), (34.6, 8.8, 0.7, -2.2), (37.2, 3.9, 0.2, -2.4)):
        p = [(x * px, Y(v))]; n = 26
        for i in range(n): p.append((p[-1][0] + (dx / n + rng.normal(0, 0.035)) * px, p[-1][1] - (dv / n + rng.normal(0, 0.02)) * px))
        d.line([(u + 1, w_ + 1) for u, w_ in p], fill=(235, 240, 243, 90), width=2); d.line(p, fill=(92, 98, 102, 165), width=1)
    return im


def rendered(K, W, u0, u1, v0, v1, holes=(), step=5.8, deep=0.16, shift=0.0):
    """Wall of the painted plaster with real openings (a, b, c, d), cut into bays so that light and dirt vary along it."""
    uv = lambda u, v: ((u + shift) / 40.0, (v + 0.6) / 12.2); n = max(1, round((u1 - u0) / step)); us = sorted({u0, u1, *(round(u0 + (u1 - u0) * i / n, 3) for i in range(n + 1)), *(q for h in holes for q in h[:2])}); vs = sorted({v0, v1, *(v for v in (0.02, 3.2, 6.4) if v0 + 0.3 < v < v1 - 0.3), *(q for h in holes for q in h[2:] if q > v0)})
    us = [u for u in us if not any(a + 0.01 < u < b - 0.01 for a, b, *_ in holes)] if holes else us; us = [u for i, u in enumerate(us) if i == 0 or u - us[i - 1] > 0.01]
    for a, b in zip(us, us[1:]):
        for c, d in zip(vs, vs[1:]):
            if not any(p - 0.01 < (a + b) / 2 < q + 0.01 and r < (c + d) / 2 < t for p, q, r, t in holes): W.quad("ar_hall_wall", a, b, c, d, 0, [uv(a, c), uv(b, c), uv(b, d), uv(a, d)])
    for a, b, c, d in holes:
        for u, s in ((a, 1), (b, -1)): K.poly("ar_clad_base", [W.p(u, c, 0), W.p(u, d, 0), W.p(u, d, -deep), W.p(u, c, -deep)], (s * W.u[0], 0, s * W.u[1]))
        K.poly("ar_clad_base", [W.p(a, d, 0), W.p(b, d, 0), W.p(b, d, -deep), W.p(a, d, -deep)], (0, -1, 0))
        if c > 0.05: K.poly("ar_clad_base", [W.p(a, c, 0), W.p(b, c, 0), W.p(b, c, -deep), W.p(a, c, -deep)], (0, 1, 0))


def roller(K, W, a, b, h, deep=0.16):
    """Roller shutter in its guide rails, a little uneven at the foot, with a padlock plate."""
    W.quad("ar_shutter", a, b, 0.04, h, -deep); g = K.group; fine(K); W.box("ar_clad_trim", a, a + 0.07, 0, h, -deep, -deep + 0.07, "yY"); W.box("ar_clad_trim", b - 0.07, b, 0, h, -deep, -deep + 0.07, "yY"); W.box("ar_dark", a + 0.07, b - 0.07, 0.0, 0.10, -deep, -deep + 0.045, "y"); W.box("ar_dark", (a + b) / 2 - 0.09, (a + b) / 2 + 0.09, 0.10, 0.17, -deep, -deep + 0.05); K.group = g


def grilled(K, W, u0, u1, v0, v1, cols=2, deep=0.10):
    """Sliding window behind a welded burglar grille, as on nearly every ground floor in the city."""
    pane(K, W, u0, u1, v0, v1, cols, 1, "ar_glass_grey", d=-deep + 0.01); g = K.group; fine(K); W.box("ar_stone", u0 - 0.06, u1 + 0.06, v0 - 0.07, v0 + 0.004, -deep, 0.06)
    for i in range(1, round((u1 - u0) / 0.13)): u = u0 + 0.13 * i; W.box("ar_steel", u - 0.007, u + 0.007, v0 + 0.02, v1 - 0.02, -0.015, -0.001, "yY")
    for v in (v0 + 0.03, (v0 + v1) / 2, v1 - 0.03): W.box("ar_steel", u0 + 0.01, u1 - 0.01, v - 0.010, v + 0.010, -0.03, -0.015, "xX")
    K.group = g


def louvred(K, W, u0, u1, v0, v1, deep=0.10):
    """Wide opening closed by sloping grey slats."""
    W.quad("ar_dark", u0, u1, v0, v1, -deep); g = K.group; fine(K); W.box("ar_stone", u0 - 0.06, u1 + 0.06, v0 - 0.07, v0 + 0.004, -deep, 0.05); n = round((v1 - v0) / 0.12); h = (v1 - v0) / n
    for i in range(n): v = v0 + h * i; K.poly("ar_louvre", [W.p(u0, v, -0.012), W.p(u1, v, -0.012), W.p(u1, v + h * 0.95, -deep + 0.015), W.p(u0, v + h * 0.95, -deep + 0.015)], (W.p(0, 0, 1)[0] - W.p(0, 0, 0)[0], 0.8, W.p(0, 0, 1)[2] - W.p(0, 0, 0)[2]))
    for u in (u0 + 0.02, (u0 + u1) / 2, u1 - 0.02): W.box("ar_louvre", u - 0.02, u + 0.02, v0, v1, -deep, -0.005, "yY")
    K.group = g


def wall_frame(K, W, u, v0, v1, w=1.5):
    """Steel frame that stands flat against the wall: two posts, rails and crossed rods. A picture of April 2025 shows it south of the hood on the low block; its place along the wall is good to about 2 m."""
    g = K.group; fine(K); n = 4; h = (v1 - v0) / n; t = lambda a, b, d, r: K.tube("ar_steel", W.p(*a, d), W.p(*b, d), r, 5)
    for a in (u - w / 2, u + w / 2): W.box("ar_steel", a - 0.04, a + 0.04, v0, v1, 0.04, 0.12)
    for i in range(n + 1): W.box("ar_steel", u - w / 2, u + w / 2, v0 + h * i - 0.03, v0 + h * i + 0.03, 0.05, 0.11, "xX")
    for i in range(n): t((u - w / 2, v0 + h * i), (u + w / 2, v0 + h * (i + 1)), 0.07, 0.011); t((u + w / 2, v0 + h * i), (u - w / 2, v0 + h * (i + 1)), 0.09, 0.011)
    K.group = g


def hall_lokal(K, D):
    b = B["hall_lokal"]; groups(K, "hall"); x0, z0, x1, z1 = b["roof"]; x0 += 0.9; x1 -= 0.9; e, r = 9.4, b["top"] - 0.1; xc = (x0 + x1) / 2; Lz, Lx = z1 - z0, x1 - x0
    if "ar_hall_wall" not in look.SPEC: look.define("ar_hall_wall", "image", image=parts.picture("ar_hall_wall", rendered_wall()), roughness=0.88)
    with Shift(K, -142, 60):
        ax0, az0, ax1, az1 = b["annex"]; rendered(K, Wall(K, x0, 0, z0, "x"), 0, Lz, -0.6, e); W = Wall(K, x1, 0, z1, "X"); a0, a1 = z1 - az1, z1 - az0            # the annex stands in front of a part of the east wall
        rendered(K, W, 0, a0, -0.6, e, shift=3.0); rendered(K, W, a0, a1, 8.4, e, shift=3.0); rendered(K, W, a1, Lz, -0.6, e, step=2.0)
        doors = [(u - 2.2, u + 2.2, 0.0, 4.0) for u in (4.0, 11.5, 19.0, 26.2)]; side = (30.0, 30.95, 0.0, 2.1)
        for z, f, holes in ((z1, "Z", doors + [side]), (z0, "z", [])):
            W = Wall(K, x0 if f == "Z" else x1, 0, z, f); s = 1 if f == "Z" else -1; rendered(K, W, 0, Lx, -0.6, e, holes, shift=5.0); q = lambda u, v: ((u + 5.0) / 40.0, (v + 0.6) / 12.2)
            for tri in ([(0, e), (Lx / 2, e), (Lx / 2, r)], [(Lx / 2, e), (Lx, e), (Lx / 2, r)]): W.poly("ar_hall_wall", tri, 0, [q(*p) for p in tri])
            for a, c in ((0, Lx / 2), (Lx, Lx / 2)):          # verge flashing, closed towards the wall
                K.poly("ar_clad_trim", [W.p(a, e - 0.05, 0.12), W.p(c, r - 0.05, 0.12), W.p(c, r + 0.2, 0.12), W.p(a, e + 0.2, 0.12)], (0, 0, s)); K.poly("ar_clad_trim", [W.p(a, e - 0.05, 0.12), W.p(c, r - 0.05, 0.12), W.p(c, r - 0.05, 0), W.p(a, e - 0.05, 0)], (0, -1, 0))
        for x, f, s in ((x0, "x", -1), (x1, "X", 1)):          # thin gutter under the edge of the roof
            W = Wall(K, x, 0, z0 if s < 0 else z1, f); W.box("ar_clad_trim", -0.12, Lz + 0.12, e, e + 0.17, 0.0, 0.30); K.poly("ar_dark", [W.p(-0.12, e + 0.172, 0.03), W.p(Lz + 0.12, e + 0.172, 0.03), W.p(Lz + 0.12, e + 0.172, 0.27), W.p(-0.12, e + 0.172, 0.27)], (0, 1, 0))
        g = K.group; fine(K); [parts.downspout(K, x1 + 0.10, z, 0, e, 0.07, "ar_clad_trim") for z in (z1 - 0.6, z1 - 13.0, z1 - 25.4)]; K.group = g
        gable(K, "ar_roof_mauve", x0 - 0.33, x1 + 0.33, z0 - 0.12, z1 + 0.12, e + 0.20, r - e, along="z", soffit="ar_roof_mauve", thick=0.05)
        # front to the lane: roller doors, a side door and three canopies, outlines from the satellite view. No photograph shows this side
        W = Wall(K, x0, 0, z1, "Z"); [roller(K, W, *h[:2], h[3]) for h in doors]; W.quad("ar_door_dark", side[0], side[1], 0.02, side[3], -0.10); g = K.group; fine(K); [W.box("ar_frame", *q, -0.10, 0.03, "yz") for q in ((side[0], side[0] + 0.07, 0, side[3]), (side[1] - 0.07, side[1], 0, side[3]), (side[0], side[1], side[3] - 0.07, side[3]))]; W.box("ar_steel", side[0] + 0.12, side[0] + 0.24, 1.0, 1.04, -0.10, -0.04); K.group = g
        for a, c, out, ha, hb, m in ((-158.2, -147.5, 2.7, 4.55, 4.05, "ar_roof_pale"), (-147.3, -133.2, 3.1, 4.40, 4.30, "ar_deck"), (-133.0, -126.0, 2.7, 4.55, 4.05, "ar_shed_cream")):
            zf, zb = z1 + out, z1 + 0.13; q = [(a, hb, zf), (c, hb, zf), (c, ha, zb), (a, ha, zb)]
            parts.slope(K, m, q) if m != "ar_deck" else K.poly(m, q, (0, 1, 0)); K.poly("ar_clad_trim", [(x, y - 0.06, z) for x, y, z in q], (0, -1, 0)); K.box("ar_stone" if m == "ar_deck" else "ar_clad_trim", a, c, hb - (0.20 if m == "ar_deck" else 0.10), hb + 0.02, zf - 0.02, zf + 0.03)
            for x, s in ((a, -1), (c, 1)): K.poly("ar_clad_trim", [(x, hb - 0.06, zf), (x, ha - 0.06, zb), (x, ha, zb), (x, hb, zf)], (s, 0, 0))
            for x in np.linspace(a + 0.3, c - 0.3, 3 if c - a < 12 else 4): K.cyl("ar_clad_trim", (x, zf - 0.25), 0.055, 0, hb - 0.06, 8, caps=False); K.box("ar_concrete", x - 0.14, x + 0.14, 0, 0.12, zf - 0.39, zf - 0.11, "y"); parts.col(K, x - 0.07, x + 0.07, LOW - 1, 4, zf - 0.32, zf - 0.18)
        # annex in the east
        for f, x, z, L, holes in (("X", ax1, az1, az1 - az0, ()), ("z", ax1, az0, ax1 - x1, ()), ("Z", x1, az1, ax1 - x1, ((2.0, 6.0, 0.0, 3.6), (8.0, 9.9, 1.15, 2.35)))):
            W = Wall(K, x, 0, z, f); rendered(K, W, 0, L, -0.6, 7.35, holes, deep=0.12, shift={"X": 21.0, "z": 9.0, "Z": 14.0}[f])
        roller(K, W, 2.0, 6.0, 3.6, 0.12); grilled(K, W, 8.0, 9.9, 1.15, 2.35, deep=0.12)
        for z, s in ((az0, -1), (az1, 1)): K.poly("ar_clad_trim", [(x1, 7.35, z), (ax1, 7.35, z), (x1, 8.5, z)], (0, 0, s))
        parts.slope(K, "ar_roof_mauve", [(ax1 + 0.3, 7.42, az1 + 0.2), (ax1 + 0.3, 7.42, az0 - 0.2), (x1, 8.62, az0 - 0.2), (x1, 8.62, az1 + 0.2)]); K.poly("ar_roof_mauve", [(ax1 + 0.3, 7.36, az0 - 0.2), (ax1 + 0.3, 7.36, az1 + 0.2), (x1, 8.56, az1 + 0.2), (x1, 8.56, az0 - 0.2)], (0, -1, 0)); K.box("ar_clad_trim", ax1 + 0.3, ax1 + 0.44, 7.26, 7.43, az0 - 0.2, az1 + 0.2); [K.poly("ar_roof_mauve", [(ax1 + 0.3, 7.36, z), (x1, 8.56, z), (x1, 8.62, z), (ax1 + 0.3, 7.42, z)], (0, 0, s)) for z, s in ((az0 - 0.2, -1), (az1 + 0.2, 1))]
        # low grey block next to the chapel: walls 4 m high under a projecting slab, its north corner measured in g1.jpg; the louvres of the west side as in a picture of April 2025, sizes about 0.4 m; doors and the south side are an estimate
        sx0, _, sx1, sz1 = b["strip"]; sz0 = 62.6; H, L, w = 3.95, sz1 - sz0, sx1 - sx0; from_west = [(1.2, 3.3, 2.05, 3.35), (4.6, 6.7, 2.05, 3.35), (7.6, 9.7, 2.05, 3.35), (10.8, 11.75, 0.0, 2.1)]; south = [(0.9, 2.4, 1.05, 2.25), (3.1, 4.0, 0.0, 2.1)]
        for f, x, z, u1, holes in (("x", sx0, sz0, L, from_west), ("Z", sx0, sz1, w, south), ("X", sx1, sz1, L, []), ("z", sx1, sz0, w, [])):
            W = Wall(K, x, 0, z, f); parts.wall_with_openings(K, W, "ar_render", 0, u1, 0.3, H, [(p, q, max(0.3, c), d) for p, q, c, d in holes], 0.10)
            for p, q in zip([0.0] + [h[1] for h in holes if h[2] == 0], [h[0] for h in holes if h[2] == 0] + [u1]): W.quad("ar_render_foot", p, q, -0.6, 0.3)
            [(W.quad("ar_render_foot", p, q, -0.6, 0.02), W.box("ar_concrete", p - 0.12, q + 0.12, -0.5, 0.09, 0.0, 0.40, "y")) for p, q, c, _ in holes if c == 0]          # sill and doorstep
            for p, q, c, d in holes:
                if c: (louvred if f == "x" else grilled)(K, W, p, q, c, d); continue
                W.quad("ar_door_dark", p, q, 0.02, d, -0.10); [K.poly("ar_render", [W.p(o, 0, 0), W.p(o, 0.3, 0), W.p(o, 0.3, -0.10), W.p(o, 0, -0.10)], (t * W.u[0], 0, t * W.u[1])) for o, t in ((p, 1), (q, -1))]; g = K.group; fine(K); [W.box("ar_frame", *o, -0.10, 0.025, "yz") for o in ((p, p + 0.06, 0, d), (q - 0.06, q, 0, d), (p, q, d - 0.06, d))]; W.box("ar_steel", q - 0.20, q - 0.10, 0.98, 1.02, -0.10, -0.03); K.group = g
        K.box("ar_stone", sx0 - 0.35, sx1 + 0.25, H, H + 0.22, sz0 - 0.35, sz1 + 0.35, "", "ar_deck"); K.box("ar_white_old", -162.9, -161.0, H + 0.22, H + 1.15, 62.7, 64.5, "y", "ar_deck"); g = K.group; fine(K)
        W = Wall(K, sx0, 0, sz0, "x"); parts.condenser(K, W, 3.95, 2.55); parts.condenser(K, W, 13.4, 2.45); parts.downspout(K, sx0 - 0.07, sz1 - 0.3, 0, H, 0.045, "ar_white_old"); K.group = g
        wall_frame(K, Wall(K, x0, 0, z0, "x"), 68.5 - z0, H + 0.24, e + 0.35)
    parts.col(K, x0, x1, LOW, 12, z0, z1); parts.col(K, x1, ax1, LOW, 9, az0, az1); parts.col(K, sx0, sx1, LOW, 5, sz0, sz1)


# ------------------------------------------------------------------ west side: brown roofs, grey sheds, water tower
def rows(K, F, u0, u1, floors, y0, fh, step, w, h, sill=0.95, cols=2, rows_=2, glass="ar_glass_grey", frame="ar_frame", ac=0.0, rnd=None, ledge=None):
    """Regular windows over several floors."""
    n = max(1, int((u1 - u0) / step)); m = (u1 - u0 - n * step) / 2
    for k in range(floors):
        if ledge: slab(F, ledge, u0, u1, y0 + k * fh - 0.09, y0 + k * fh + 0.09, 0, 0.09)
        for i in range(n):
            u = u0 + m + step * (i + 0.5); v = y0 + k * fh + sill; pane(K, F, u - w / 2, u + w / 2, v, v + h, cols, rows_, glass, frame, d=0.03)
            if ac and rnd.random() < ac: g = K.group; fine(K); F.box("grille", u - 0.33, u + 0.33, v + h - 0.5, v + h - 0.08, 0.03, 0.45, BACK[F.facing]); K.group = g


def brown(K, D):
    import random
    b = B["brown"]; groups(K, "brown"); rnd = random.Random(4); (ax0, az0, ax1, az1), (bx0, bz0, bx1, bz1) = b["roofs"]; e = 19.6          # the shadow in the satellite view gives 20 m, the drone photograph of February 2026 19.5 to 20; site_plan has 15
    with Shift(K, -305, -8):
        for x0, z0, x1, z1 in b["roofs"]:
            w = (x0 + 1.3, z0 + 1.3, x1 - 1.3, z1 - 1.3); K.box("ar_white_old", w[0], w[2], -0.8, e, w[1], w[3], "yY"); parts.hip(K, "ar_roof_brown", x0, x1, z0, z1, e + 0.05, 3.4, soffit="ar_white_old", thick=0.22)
            for f, x, z, L in (("Z", w[0], w[3], w[2] - w[0]), ("z", w[2], w[1], w[2] - w[0]), ("x", w[0], w[1], w[3] - w[1])): rows(K, Wall(K, x, 0, z, f), 0.6, L - 0.6, 5, 0, 3.8, 3.6, 2.1, 1.5, 1.0, 3, 2, ac=0.35, rnd=rnd, ledge="ar_tan")
        for x0, z0, x1, z1 in b["roofs"]:                    # the east ends have no windows, only joints
            W = Wall(K, x1 - 1.3, 0, z1 - 1.3, "X"); L = z1 - z0 - 2.6; W.quad("ar_end_wall", 0, L, -0.8, e, 0.01); [slab(W, "ar_cream", 0.0, L, v - 0.07, v + 0.07, 0, 0.06) for v in (2.9, 5.8, 8.7, 11.6, 14.5, 17.4)]          # joints and shallow piers as in the drone photograph
            [slab(W, "ar_end_wall", u - 0.22, u + 0.22, -0.8, e - 0.05, 0, 0.09, True) for u in (0.25, L * 0.28, L * 0.72, L - 0.25)]; g = K.group; fine(K)          # pipes and small vents are an estimate
            [parts.downspout(K, x1 - 1.18, z1 - 1.3 - u, -0.5, e - 0.1, 0.06, "ar_white_old") for u in (0.75, L - 0.75)]; [W.box("grille", u - 0.16, u + 0.16, v, v + 0.24, 0.01, 0.04, "x") for u in (L * 0.17, L * 0.83) for v in (5.0, 10.8, 16.6)]; K.group = g
        x0, z0, x1, z1 = min(b["roofs"], key=lambda r: r[1]); W = Wall(K, x1 - 1.3, 0, z1 - 1.3, "X"); c = (z1 - z0 - 2.6) / 2          # dark upright recess in the east front of the northern block (drone, February 2026)
        slab(W, "ar_white_old", c - 1.75, c - 1.35, -0.8, e, 0, 0.62, True); slab(W, "ar_white_old", c + 1.35, c + 1.75, -0.8, e, 0, 0.62, True); W.quad("ar_dark", c - 1.35, c + 1.35, -0.8, e, 0.12); [slab(W, "ar_white_old", c - 1.35, c + 1.35, v - 0.10, v + 0.10, 0.12, 0.55) for v in (2.9, 5.8, 8.7, 11.6, 14.5, 17.4)]
        K.box("ar_white_old", -311.0, -302.4, -0.8, e, az1 - 1.3, bz0 + 1.3, "yYzZ"); K.box("ar_white_old", -311.0, -302.4, e, e + 3.2, az1 - 5.5, bz0 + 5.5, "y", "ar_deck"); parts.ring(K, "ar_white_old", -311.0, -302.4, az1 - 5.5, bz0 + 5.5, e + 3.2, e + 4.0, 0.18); [(K.cyl("ar_white", (x, z), 0.95, e + 3.3, e + 5.0, 14, caps=False), K.cyl("ar_white", (x, z), 0.95, e + 5.0, e + 5.5, 14, 0.25)) for x, z in ((-304.2, -15.5), (-304.2, -11.0), (-304.2, -8.6), (-304.2, -4.2))]          # four white domed tanks


def warehouse(K, D):
    b = B["warehouse"]; groups(K, "warehouse"); x0, z0, x1, z1 = b["roof"]; m = (z0 + z1) / 2; e, r = 6.0, 7.9
    with Shift(K, -292, -71):
        for a, c in ((z0, m), (m, z1)):
            gable(K, "ar_roof_shed", x0, x1, a, c, e, r - e, along="x", soffit="ar_roof_shed", thick=0.06); q = (a + c) / 2
            for i, x in enumerate(np.arange(x0 + 5, x1 - 3, 7.4)):                                   # translucent sheets
                for s in (-1, 1): y0, y1 = e + (r - e) * 0.12, e + (r - e) * 0.9; za, zb = q + s * (c - a) / 2 * 0.88, q + s * (c - a) / 2 * 0.1; K.poly("ar_sky", [(x, y0 + 0.05, za), (x + 1.2, y0 + 0.05, za), (x + 1.2, y1 + 0.05, zb), (x, y1 + 0.05, zb)], (0, 1, 0))
            for x, f, s in ((x0 + 0.3, "x", -1), (x1 - 0.3, "X", 1)): W = Wall(K, x, 0, a if s < 0 else c, f); L = c - a; W.poly("ar_clad_old", [(0, -0.8), (L, -0.8), (L, e), (L / 2, r), (0, e)]); W.quad("ar_shutter", L / 2 - 2.6, L / 2 + 2.6, 0, 4.4, 0.04)
        for z, f in ((z0 + 0.3, "z"), (z1 - 0.3, "Z")): W = Wall(K, x0 if f == "Z" else x1, 0, z, f); W.quad("ar_clad_old", 0, x1 - x0, -0.8, e); [pane(K, W, u, u + 2.2, 3.4, 4.4, 3, 1, d=0.03) for u in np.arange(4, x1 - x0 - 4, 7.4)]
        K.box("ar_white_old", -335.5, -327.0, -0.8, 3.6, -89.0, -58.0, "y", "ar_roof_cream")


def lattice(K, mat, legs, ys, r=0.07, brace=0.035, seg=5, cross=True):
    """Braced frame: `legs` gives the corner points at height fraction t."""
    P_ = [[np.array(q, float) for q in legs(y)] for y in ys]; n = len(P_[0])
    for a, b in zip(P_, P_[1:]):
        for i in range(n):
            j = (i + 1) % n; K.tube(mat, a[i], b[i], r, seg); K.tube(mat, b[i], b[j], brace * 1.2, min(4, seg)); K.tube(mat, a[i], b[j], brace, min(4, seg))
            if cross: K.tube(mat, a[j], b[i], brace, min(4, seg))


def water_tower(K, D):
    b = B["water_tower"]; groups(K, "tower"); x, z = b["at"]; r = b["tank"]; n = 28
    with Shift(K, x, z):
        K.cyl("ar_tank_paint", (x, z), r, 19.3, 23.7, n, caps=False)
        for i in range(5): a, c = i / 5 * math.pi / 2, (i + 1) / 5 * math.pi / 2; K.cyl("ar_tank_paint", (x, z), r * math.cos(a), 23.7 + 1.4 * math.sin(a), 23.7 + 1.4 * math.sin(c), n, max(0.02, r * math.cos(c)), caps=False)
        for i in range(3): a, c = i / 3 * math.pi / 2, (i + 1) / 3 * math.pi / 2; K.cyl("ar_tank_paint", (x, z), r * math.cos(c) if i < 2 else 0.4, 19.3 - 0.7 * math.sin(c), 19.3 - 0.7 * math.sin(a), n, r * math.cos(a), caps=False)
        for y in (20.3, 21.9, 23.4): K.cyl("ar_tank_paint", (x, z), r + 0.03, y, y + 0.06, n, caps=False)
        q = [(x + 4.35 * math.cos(2 * math.pi * i / n), z + 4.35 * math.sin(2 * math.pi * i / n)) for i in range(n)]; p = [(x + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            for y, s in ((19.75, 1), (19.69, -1)): K.poly("ar_steel", [(p[i][0], y, p[i][1]), (q[i][0], y, q[i][1]), (q[j][0], y, q[j][1]), (p[j][0], y, p[j][1])], (0, s, 0))
        g = K.group; fine(K); o = [np.array([a, 19.75, c]) for a, c in q[::2]]; up = np.array([0, 1.0, 0])
        for a, c in zip(o, o[1:] + o[:1]): K.tube("ar_steel", a, a + up, 0.022, 4); [K.tube("ar_steel", a + up * v, c + up * v, 0.018, 4) for v in (0.5, 1.0)]
        # words run round the tank
        for word, mid in (("NEW ERA", math.radians(35)), ("NEW ERA", math.radians(155)), ("NEW ERA", math.radians(275))):
            for i, ch in enumerate(word):
                if ch == " ": continue
                t = mid - (i - 3) * 0.265; me = [(px, py) for px, py in GLYPH[ch]]
                for stroke in me:
                    (u0, v0), (u1, v1) = stroke; d = math.hypot(u1 - u0, v1 - v0); ox, oy = -(v1 - v0) / d * 0.11, (u1 - u0) / d * 0.11; quad = []
                    for u, v in ((u0 + ox, v0 + oy), (u0 - ox, v0 - oy), (u1 - ox, v1 - oy), (u1 + ox, v1 + oy)): a = t - (u - 0.4) / r; quad.append((x + (r + 0.05) * math.cos(a), 21.45 + v, z + (r + 0.05) * math.sin(a)))
                    K.poly("ar_letter_blue", quad, (math.cos(t), 0, math.sin(t)))
        K.group = g
        legs = lambda y: [(x + (3.1 + (19.0 - y) * 0.055) * math.cos(math.pi / 4 + i * math.pi / 3), y, z + (3.1 + (19.0 - y) * 0.055) * math.sin(math.pi / 4 + i * math.pi / 3)) for i in range(6)]
        lattice(K, "ar_steel", legs, (-1.0, 4.4, 9.4, 14.3, 19.0), 0.13, 0.055, 6); K.cyl("ar_steel", (x, z), 0.28, -1, 18, 8, caps=False)
        fine(K); lx, lz = x - r - 0.55, z + 0.6
        for s in (-0.22, 0.22): K.tube("ar_steel", (lx, 0, lz + s), (lx, 25.2, lz + s), 0.028, 4)
        for y in np.arange(0.4, 25, 0.6): K.tube("ar_steel", (lx, y, lz - 0.22), (lx, y, lz + 0.22), 0.014, 3)
        K.group = g


# strokes of the letters on the tank, 0.8 m wide and 1.05 m high
GLYPH = {"N": [((0, 0), (0, 1.05)), ((0, 1.05), (0.7, 0)), ((0.7, 0), (0.7, 1.05))], "E": [((0, 0), (0, 1.05)), ((0, 0.05), (0.65, 0.05)), ((0, 0.53), (0.55, 0.53)), ((0, 1.0), (0.65, 1.0))],
         "W": [((0, 1.05), (0.2, 0)), ((0.2, 0), (0.42, 0.8)), ((0.42, 0.8), (0.64, 0)), ((0.64, 0), (0.84, 1.05))], "R": [((0, 0), (0, 1.05)), ((0, 1.0), (0.6, 1.0)), ((0.6, 1.0), (0.6, 0.55)), ((0, 0.55), (0.6, 0.55)), ((0.2, 0.55), (0.7, 0))], "A": [((0, 0), (0.36, 1.05)), ((0.36, 1.05), (0.72, 0)), ((0.14, 0.35), (0.58, 0.35))]}


# ------------------------------------------------------------------ east side: The Barn, radio station, dormitories
def barn(K, D):
    """Hall with an arched roof of cream ribbed sheets; the ridge runs north to south. Eave and top come from its shadow and from the terrace photo."""
    b = B["barn"]; groups(K, "barn"); x0, z0, x1, z1 = b["roof"]; e, r = 5.3, 1.85; n = 12; w0, w1, a0, a1 = x0 + 0.35, x1 - 0.35, z0 + 0.3, z1 - 0.3; c = (x0 + x1) / 2; h = (x1 - x0) / 2
    y = lambda x: e + r * (1 - ((x - c) / h) ** 2)
    with Shift(K, c, 40):
        xs = np.linspace(x0, x1, n + 1)
        for a, d in zip(xs, xs[1:]): parts.slope(K, "ar_roof_cream", [(d, y(d), z1), (d, y(d), z0), (a, y(a), z0), (a, y(a), z1)] if a >= c - 0.01 else [(a, y(a), z0), (a, y(a), z1), (d, y(d), z1), (d, y(d), z0)]); K.poly("ar_clad_trim", [(a, y(a) - 0.07, z0), (d, y(d) - 0.07, z0), (d, y(d) - 0.07, z1), (a, y(a) - 0.07, z1)], (0, -1, 0))
        for z, f, s in ((a0, "z", -1), (a1, "Z", 1)):
            W = Wall(K, 0, 0, z, f); q = [((x if s > 0 else -x), y(x) - 0.05) for x in xs[1:-1]]; u0, u1 = sorted((s * w0, s * w1)); W.poly("ar_clad_pale", [(u0, -1.6), (u1, -1.6), (u1, y(w0) - 0.05)] + sorted(q, reverse=True) + [(u0, y(w0) - 0.05)])
            for a, d in zip(xs, xs[1:]): K.poly("ar_clad_trim", [(a, y(a) - 0.12, z + s * 0.32), (d, y(d) - 0.12, z + s * 0.32), (d, y(d) + 0.1, z + s * 0.32), (a, y(a) + 0.1, z + s * 0.32)], (0, 0, s))
        for x, f, s in ((w0, "x", -1), (w1, "X", 1)):
            L = a1 - a0; W = Wall(K, x, 0, a0 if s < 0 else a1, f); W.quad("ar_clad_pale", 0, L, 2.2, y(w0)); W.quad("ar_clad_low", 0, L, -1.6, 2.2, 0.0); slab(W, "ar_clad_trim", 0, L, 2.14, 2.24, 0, 0.07); slab(W, "ar_clad_trim", -0.3, L + 0.3, y(w0) - 0.14, y(w0) + 0.08, 0, 0.45, True)
            for u in np.arange(0.1, L + 0.2, (L - 0.2) / 4): W.box("ar_clad_trim", u - 0.05, u + 0.05, -1.6, y(w0) - 0.1, 0, 0.06, "yY")
            g = K.group; fine(K); [parts.downspout(K, x + s * 0.16, a0 + q * L, -0.6, y(w0) - 0.1, 0.06, "ar_clad_trim") for q in (0.02, 0.5, 0.98)]; K.group = g
        W = Wall(K, w0, 0, a1, "Z"); W.quad("ar_door_dark", 8.0, 11.0, -0.2, 2.4, 0.04); W = Wall(K, w1, 0, a0, "z"); W.quad("ar_clad_trim", 13.4, 16.2, -1.4, 2.0, 0.04); pane(K, W, 2.0, 4.0, 1.0, 2.0, 2, 1, "ar_glass_grey", d=0.03)
        K.box("ar_white_old", 143.0, 150.2, -1.6, 3.2, z1, z1 + 2.6, "yz", "ar_roof_cream")
    parts.col(K, w0, w1, LOW - 1, 10, a0, a1)


def dzem(K, D):
    """Radio station: a long hall with a light ribbed roof and, south of it, a white office block with a dish."""
    import random
    b = B["dzem"]; groups(K, "dzem"); x0, z0, x1, z1 = b["roof"]; rnd = random.Random(9)
    with Shift(K, 160, 70):
        K.box("ar_white_old", x0 + 0.4, x1 - 0.4, -1.8, 7.0, z0 + 0.4, z1 - 0.4, "yY"); gable(K, "ar_roof_cream", x0, x1, z0, z1, 7.0, 1.7, along="x", soffit="ar_white_old", thick=0.1)
        for x, s in ((x0 + 0.4, -1), (x1 - 0.4, 1)): K.poly("ar_white_old", [(x, 7.0, z0 + 0.4), (x, 7.0, z1 - 0.4), (x, 8.65, (z0 + z1) / 2)], (s, 0, 0))
        for f, x, z, L in (("x", x0 + 0.4, z0 + 0.4, z1 - z0 - 0.8), ("z", x1 - 0.4, z0 + 0.4, x1 - x0 - 0.8), ("Z", x0 + 0.4, z1 - 0.4, x1 - x0 - 0.8)): rows(K, Wall(K, x, 0, z, f), 0.5, L - 0.5, 2, 0, 3.4, 3.4, 1.8, 1.2, 1.1, 2, 1, ac=0.5, rnd=rnd)
        K.box("ar_sky", 151.6, 154.6, 8.0, 8.12, 54.5, 59.6, "y")
        # white block
        q = (146.2, 71.0, 160.6, 92.4); K.box("ar_white", q[0], q[2], -1.8, 14.2, q[1], q[3], "y", "ar_deck"); parts.ring(K, "ar_white", *(q[0], q[2], q[1], q[3]), 14.2, 15.0, 0.2)
        for f, x, z, L in (("x", q[0], q[1], 21.4), ("z", q[2], q[1], 14.4), ("Z", q[0], q[3], 14.4), ("X", q[2], q[3], 21.4)): rows(K, Wall(K, x, 0, z, f), 0.8, L - 0.8, 4, 0, 3.55, 3.3, 1.9, 1.4, 1.0, 3, 1, ac=0.25, rnd=rnd)
        K.box("ar_white", 151.0, 156.0, 14.2, 17.0, 78, 83, "y", "ar_deck"); K.box("ar_white_old", 161.2, 168.0, -1.8, 10.5, 71.0, 85.0, "y", "ar_deck"); rows(K, Wall(K, 168.0, 0, 85.0, "X"), 0.6, 13.4, 3, 0, 3.4, 3.2, 1.7, 1.3, 1.0, 2, 1); rows(K, Wall(K, 161.2, 0, 85.0, "Z"), 0.3, 6.5, 3, 0, 3.4, 3.1, 1.7, 1.3, 1.0, 2, 1)
        dish(K, 164.6, 11.0, 77.5, 1.9, 40, 62); K.cyl("ar_tank", (157.6, 88.5), 0.95, 14.3, 16.8, 12); K.cyl("ar_tank", (155.2, 88.5), 0.95, 14.3, 16.8, 12)


def dish(K, x, y, z, r, yaw, tilt):
    """Satellite dish: a shallow bowl on a post, facing `yaw` degrees east of north and `tilt` degrees up."""
    a, t = math.radians(yaw), math.radians(tilt); d = np.array([math.sin(a) * math.cos(t), math.sin(t), -math.cos(a) * math.cos(t)]); u = np.cross(d, (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(u, d); c = np.array([x, y + r, z]); n = 16; R_ = (0.0, 0.55, 1.0)
    ring = lambda q: [c + d * (q * q * 0.32 * r) + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r * q for i in range(n)]
    A = [ring(q) for q in R_]
    for p, q in zip(A, A[1:]):
        for i in range(n):
            j = (i + 1) % n
            for s in (1, -1): f = [w + d * (0 if s > 0 else -0.02) for w in ([p[i], q[i], q[j], p[j]] if q is not A[1] else [p[0], q[i], q[j]])]; K.poly("ar_white", f, d * s, smooth=True)
    K.tube("ar_steel", (x, y, z), c, 0.09, 6); [K.tube("ar_steel", c + d * 0.32 * r + (u * math.cos(k) + v * math.sin(k)) * r, c + d * r * 0.95, 0.025, 4) for k in (0.5, 2.6, 4.7)]


def dorm(K, x0, z0, x1, z1, floors, fh, rnd, upper="ar_white", lower="ar_cream", split=2, roof="ar_roof_brick", bal=2.2, notch=None):
    """Dormitory with recessed balconies along its west side, small paired windows beside them and a low hip roof."""
    H = floors * fh; ys = split * fh; walls = [(x0, z0, x1, z1)]
    for a, b, c, d in walls:
        for m, v0, v1 in ((lower, -2.2, ys), (upper, ys, H)): K.box(m, a, c, v0, v1, b, d, "yYx"); 
        slab(Wall(K, a, 0, d, "Z"), "ar_tan", 0, c - a, ys - 0.12, ys + 0.12, 0, 0.1); slab(Wall(K, c, 0, b, "z"), "ar_tan", 0, c - a, ys - 0.12, ys + 0.12, 0, 0.1); slab(Wall(K, c, 0, d, "X"), "ar_tan", 0, d - b, ys - 0.12, ys + 0.12, 0, 0.1)
    # west side: solid strips and balconies in turn
    W = Wall(K, x0, 0, z0, "x"); L = z1 - z0; e = 2.3; n = max(2, round((L - 2 * e) / 3.7)); w = (L - 2 * e) / n; g = K.group
    for a, b in ((0, e), (L - e, L)):
        for m, v0, v1 in ((lower, -2.2, ys), (upper, ys, H)): W.quad(m, a, b, v0, v1, bal)
        for k in range(floors): [W.quad("ar_glass_grey", a + o, a + o + 0.42, k * fh + 1.5, k * fh + 2.0, bal + 0.02) for o in (0.6, 1.3)]
    for a, s in ((0, 1), (L, -1)):
        for m, v0, v1 in ((lower, -2.2, ys), (upper, ys, H)): K.poly(m, [W.p(a, v0, 0), W.p(a, v0, bal), W.p(a, v1, bal), W.p(a, v1, 0)], (0, 0, -s)); K.poly(m, [W.p(a + s * e, v0, 0), W.p(a + s * e, v0, bal), W.p(a + s * e, v1, bal), W.p(a + s * e, v1, 0)], (0, 0, s))
    W.quad("ar_blush", e, L - e, 0, H, 0.0); W.quad(lower, e, L - e, -2.2, 0, bal)
    for k in range(floors):
        v = k * fh; m = lower if k < split else upper; slab(W, m, e, L - e, v - 0.16, v + 0.95, bal - 0.12, bal); W.k.poly("ar_white_old", [W.p(e, v, 0), W.p(L - e, v, 0), W.p(L - e, v, bal - 0.12), W.p(e, v, bal - 0.12)], (0, 1, 0)); W.k.poly("ar_white_old", [W.p(e, v + fh - 0.16, 0), W.p(L - e, v + fh - 0.16, 0), W.p(L - e, v + fh - 0.16, bal), W.p(e, v + fh - 0.16, bal)], (0, -1, 0))
        for i in range(n):
            u = e + w * i; W.quad("ar_door_dark", u + 0.35, u + 1.15, v, v + 2.05, 0.02); W.quad("ar_glass_grey", u + 1.5, u + w - 0.4, v + 0.9, v + 2.05, 0.02)
            if rnd.random() < 0.34:
                fine(K); q = u + 0.4
                while q < u + w - 0.7: h = rnd.uniform(0.5, 0.95); c = rnd.uniform(0.35, 0.6); W.quad(rnd.choice(CLOTHES), q, q + c, v + 2.1 - h, v + 2.1, bal - 0.35); q += c + rnd.uniform(0.05, 0.3)
                K.group = g
    for i in range(n + 1): u = e + w * i; W.box(upper, u - 0.1, u + 0.1, 0, H, 0, bal - 0.01, "yYX")
    rows(K, Wall(K, x1, 0, z1, "X"), 1.0, z1 - z0 - 1.0, floors, 0, fh, 3.7, 1.7, 1.25, 0.95, 2, 1, ac=0.3, rnd=rnd)
    for f, x, z in (("Z", x0, z1), ("z", x1, z0)): rows(K, Wall(K, x, 0, z, f), 2.0, x1 - x0 - 2.0, floors, 0, fh, 5.4, 1.1, 1.1, 1.0, 2, 1)
    if roof: parts.hip(K, roof, x0 - bal - 0.7, x1 + 0.7, z0 - 0.7, z1 + 0.7, H + 0.25, 3.0, soffit="ar_white_old", thick=0.25)


CLOTHES = ["flag_white", "ar_cloth_a", "ar_cloth_b", "ar_cloth_c", "ar_cloth_d", "ar_cloth_e", "flag_white"]


def dorms_east(K, D):
    import random
    rnd = random.Random(77); groups(K, "dorms_east")
    for x0, z0, x1, z1, fl, sp, base in ((126.2, 112.0, 143.8, 137.4, 7, 2, (135, 125)), (128.4, 142.2, 145.8, 167.6, 7, 2, (137, 155)), (154.6, 148.6, 172.0, 174.2, 7, 2, (163, 160)), (106.9, 152.8, 124.6, 178.8, 7, 2, (116, 166))):
        with Shift(K, *base): dorm(K, x0, z0, x1, z1, fl, 3.0, rnd, split=sp)
    with Shift(K, 160, 128): dorm(K, 155.6, 124.0, 171.6, 144.0, 7, 3.0, rnd, roof=None); dorm(K, 150.4, 111.6, 171.6, 124.0, 7, 3.0, rnd, roof=None); parts.hip(K, "ar_roof_brick", 152.6, 172.4, 111.0, 144.7, 21.25, 3.2, soffit="ar_white_old", thick=0.25); parts.hip(K, "ar_roof_brick", 147.4, 160.0, 110.9, 124.7, 21.24, 2.2, soffit="ar_white_old", thick=0.25)
    # yellow and blue block: two halves with a service slot between them
    with Shift(K, 114, 126):
        x0, x1, bal = 107.2, 122.2, 1.8; H = 15.8
        for z0, z1 in ((112.0, 125.4), (128.8, 141.4)):
            K.box("ar_apricot", x0, x1, -2.0, 12.8, z0, z1, "yYx"); K.box("ar_peach", x0, x1, 12.8, H, z0, z1, "yYx"); parts.hip(K, "ar_roof_cream", x0 - bal - 0.8, x1 + 0.8, z0 - 0.8, z1 + 0.8, H + 0.2, 2.2, soffit="ar_white_old", thick=0.25)
            W = Wall(K, x0, 0, z0, "x"); L = z1 - z0; W.quad("ar_peach", 0, L, 12.8, H, bal); W.quad("ar_blush", 0, L, 0, 12.8, 0.0); W.quad("ar_apricot", 0, L, -2.0, 0, bal); slab(W, "ar_white", -0.1, L + 0.1, 12.7, 12.95, 0, bal + 0.12, True)
            for a, s in ((0, 1), (L, -1)): K.poly("ar_apricot", [W.p(a, -2, 0), W.p(a, -2, bal), W.p(a, 12.8, bal), W.p(a, 12.8, 0)], (0, 0, -s)); K.poly("ar_apricot", [W.p(a + s * 0.1, 0, 0), W.p(a + s * 0.1, 0, bal - 0.12), W.p(a + s * 0.1, 12.7, bal - 0.12), W.p(a + s * 0.1, 12.7, 0)], (0, 0, s)); K.poly("ar_peach", [W.p(a, 12.8, 0), W.p(a, 12.8, bal), W.p(a, H, bal), W.p(a, H, 0)], (0, 0, -s))
            edges = (0.0, 1.9, 4.3, 5.7, 8.7, 10.1, L); kinds = ("strip", "bal", "sky", "bal", "sky", "bal")
            for a, b, k in zip(edges, edges[1:], kinds):
                if k == "sky": W.box("ar_sky_blue", a, b, 0, 12.7, 0, bal + 0.1, "yYX"); continue
                for f in range(4):
                    v = 3.2 * f; m = "ar_sky_blue" if k == "strip" else "ar_apricot"; slab(W, m, a, b, v - 0.2, v + 1.15, bal - 0.12, bal); W.quad("ar_white_old", a, b, v + 1.15, v + 1.16, bal)
                    W.k.poly("ar_white_old", [W.p(a, v, 0), W.p(b, v, 0), W.p(b, v, bal - 0.12), W.p(a, v, bal - 0.12)], (0, 1, 0)); W.k.poly("ar_white_old", [W.p(a, v + 3.0, 0), W.p(b, v + 3.0, 0), W.p(b, v + 3.0, bal), W.p(a, v + 3.0, bal)], (0, -1, 0)); W.quad("ar_door_dark", a + 0.3, a + 1.1, v, v + 2.05, 0.02)
                    if b - a > 2: W.quad("ar_navy", a + 1.3, b - 0.3, v + 0.9, v + 2.2, 0.02); g = K.group; fine(K); W.box("grille", a + 1.5, a + 2.1, v + 1.2, v + 1.6, bal - 0.05, bal + 0.4); K.group = g
                    W.box("ar_white_old", a - 0.08, a + 0.08, v, v + 3, 0, bal - 0.02, "yYX")
            for u in (2.4, 6.4, 10.4): pane(K, W, u, u + 1.5, 13.7, 14.8, 2, 1, "ar_glass_grey", d=bal + 0.03)
            for f, x, z, L2 in (("X", x1, z1, L), ("Z", x0, z1, x1 - x0), ("z", x1, z0, x1 - x0)): rows(K, Wall(K, x, 0, z, f), 0.8, L2 - 0.8, 5, 0, 3.2, 3.3, 1.6, 1.2, 0.95, 2, 1, ac=0.35, rnd=rnd)
        K.box("ar_white_old", x0 + 1.2, x1, -2, 14.4, 125.4, 128.8, "yzZ", "ar_deck"); [K.cyl("ar_tank", (x, 127.1), 0.8, 14.5, 16.7, 12) for x in (110.5, 112.6)]; K.box("ar_white_old", 116, 121.5, 14.4, 17.0, 125.6, 128.6, "y", "ar_deck")


def houses_east(K, D):
    """Grey apartment block with pale blue towers and the red-roofed building beside it; the house with blue and red hips north of them."""
    import random
    rnd = random.Random(31); groups(K, "houses_east")
    with Shift(K, 72, 160):
        x0, x1, z0, z1 = 61.6, 78.4, 144.0, 179.6; H = 12.6; K.box("ar_ivory", x0, x1, -1.6, H, z0 + 3.6, z1, "y", "ar_deck"); parts.ring(K, "ar_ivory", x0, x1, z0 + 3.6, z1, H, H + 0.8, 0.15)
        for u in (62.0, 67.4, 74.2): K.box("ar_pale_blue", u, u + 2.6, -1.6, H + 1.6, z0 + 1.2, z0 + 3.6, "y")
        K.box("ar_pale_blue", 67.4, 70.4, H, H + 3.4, z0 + 1.2, z0 + 5.4, "y", "ar_deck"); K.box("ar_ivory", 64.6, 77.0, -1.6, H - 0.4, z0 + 2.4, z0 + 3.6, "yZ", "ar_deck")
        for k in range(4):
            for a, b in ((64.8, 67.2), (70.2, 74.0)): W = Wall(K, b, 0, z0 + 2.4, "z"); pane(K, W, 0.15, b - a - 0.15, 3.1 * k + 1.0, 3.1 * k + 2.4, 3, 2, "ar_glass_grey", d=0.03)
        for f, x, z, L in (("x", x0, z0 + 3.6, 32.0), ("X", x1, z1, 32.0)):
            W = Wall(K, x, 0, z, f); rows(K, W, 0.8, L - 0.8, 4, 0, 3.1, 3.5, 2.4, 1.35, 1.0, 3, 2, ac=0.4, rnd=rnd, ledge="ar_ivory")
        W = Wall(K, x0, 0, z1, "Z"); rows(K, W, 0.6, 16.2, 3, 3.1, 3.1, 3.2, 1.9, 1.3, 1.0, 2, 2, ac=0.4, rnd=rnd); W.quad("ar_shutter", 1.0, 4.4, 0, 2.7, 0.06); W.quad("ar_shutter", 5.0, 8.4, 0, 2.7, 0.06); W.quad("ar_glass_grey", 9.4, 14.6, 0.3, 2.7, 0.06)
        g = K.group; fine(K); [K.cyl("ar_tank", (62.9 + 2.1 * i, 146.4 + 3.4), 0.75, H, H + 2.1, 12) for i in range(2)]; [K.cyl("ar_steel", (68.0 + 0.9 * i, z0 + 3), 0.03, H + 3.4, H + 6.2 - i * 0.6, 5) for i in range(3)]; K.box("roof_corr", 64, 74, H + 0.9, H + 1.0, 156, 166); [K.cyl("ar_steel", (x, z), 0.05, H, H + 0.9, 5) for x in (64.3, 73.7) for z in (156.3, 165.7)]; K.group = g
        # red roof
        K.box("ar_ivory", 80.4, 98.4, -1.6, 9.8, 150.4, 177.8, "yY"); gable(K, "ar_roof_red", 80.0, 98.8, 150.0, 178.2, 9.8, 2.0, along="z", soffit="ar_white_old"); [K.poly("ar_ivory", [(80.4, 9.8, z), (98.4, 9.8, z), (89.4, 11.7, z)], (0, 0, s)) for z, s in ((150.4, -1), (177.8, 1))]
        for f, x, z, L in (("x", 80.4, 150.4, 27.4), ("X", 98.4, 177.8, 27.4), ("z", 98.4, 150.4, 18.0)): rows(K, Wall(K, x, 0, z, f), 0.8, L - 0.8, 3, 0, 3.2, 3.8, 1.8, 1.3, 1.0, 2, 2, ac=0.35, rnd=rnd)
        K.box("ar_ivory", 82.4, 93.4, -1.6, 7.0, 177.8, 179.4, "yz", "ar_roof_cream"); W = Wall(K, 82.4, 0, 179.4, "Z"); W.quad("ar_glass_grey", 0.8, 10.2, 0.2, 2.8, 0.03); W.quad("ar_sign_white", 0.4, 10.6, 3.0, 4.1, 0.06); rows(K, W, 0.6, 10.4, 1, 4.0, 3, 3.2, 1.9, 1.2, 0.9, 2, 1)
    groups(K, "house_north")
    with Shift(K, 85, 122):
        for q, h, m, r in (((82.0, 107.6, 98.0, 118.0), 7.2, "ar_roof_slate", 2.0), ((82.8, 118.0, 96.6, 126.8), 7.0, "ar_roof_red", 2.4), ((73.2, 128.2, 92.8, 140.2), 6.0, "ar_roof_blue", 2.6)):
            x0, z0, x1, z1 = q; K.box("ar_white_old", x0, x1, -1.4, h, z0, z1, "yY"); parts.hip(K, m, x0 - 0.8, x1 + 0.8, z0 - 0.8, z1 + 0.8, h, r, soffit="ar_white_old", thick=0.18)
            for f, x, z, L in (("x", x0, z0, z1 - z0), ("X", x1, z1, z1 - z0), ("Z", x0, z1, x1 - x0), ("z", x1, z0, x1 - x0)): rows(K, Wall(K, x, 0, z, f), 0.5, L - 0.5, 2, 0, 3.1, 2.9, 1.7, 1.25, 0.95, 3, 1, ac=0.2, rnd=rnd)
        groups(K, "house_long")
        with K.transform(parts.turned(71.5, 118.8, -37)): K.box("ar_white_old", -13.4, 12.6, -1.4, 5.17, -4.6, 4.6, "yY"); gable(K, "ar_roof_slate", -14, 13, -5.3, 5.3, 5.0, 2.1, along="x", soffit="ar_white_old"); [K.poly("ar_white_old", [(x, 5.17, -4.6), (x, 5.17, 4.6), (x, 7.0, 0)], (s, 0, 0)) for x, s in ((-13.4, -1), (12.6, 1))]; W = Wall(K, -13.4, 0, 4.6, "Z"); rows(K, W, 0.6, 25.4, 1, 0, 3, 3.2, 1.8, 1.2, 1.0, 3, 1)
        groups(K, "house_rose")
        with K.transform(parts.turned(52.4, 133.2, -43)): K.box("ar_rose", -10.2, 10.2, -1.4, 6.32, -2.9, 2.9, "yY"); gable(K, "ar_roof_brown", -10.8, 10.8, -3.5, 3.5, 6.2, 1.3, along="x", soffit="ar_white_old"); [K.poly("ar_rose", [(x, 6.32, -2.9), (x, 6.32, 2.9), (x, 7.4, 0)], (s, 0, 0)) for x, s in ((-10.2, -1), (10.2, 1))]; [rows(K, Wall(K, x, 0, z, f), 0.4, 20.0, 2, 0, 3, 3.3, 1.5, 1.2, 0.95, 2, 1, ac=0.3, rnd=rnd) for x, z, f in ((-10.2, 2.9, "Z"), (10.2, -2.9, "z"))]


def front_walls(K, D):
    """Plastered walls and gates of the houses and dormitories along the avenue, east of the main gate."""
    groups(K, "front_walls"); z = lambda x: P.avenue(x) - 2.6
    def run(a, c, h, mat, cap="ar_white_old"):
        n = max(1, round((c - a) / 4.2))
        for i in range(n): u, v = a + (c - a) * i / n, a + (c - a) * (i + 1) / n; K.box(mat, u, v, LOW - 0.6, LOW + h, z(u) - 0.16, z(u), "yxX", cap); K.box(cap, u - 0.16, u + 0.16, LOW - 0.6, LOW + h + 0.25, z(u) - 0.24, z(u) + 0.08, "y")
        K.box(cap, c - 0.16, c + 0.16, LOW - 0.6, LOW + h + 0.25, z(c) - 0.24, z(c) + 0.08, "y")
    def gate(a, c, h=2.1, mat="ar_dark"):
        K.box(mat, a, c, LOW + 0.1, LOW + 0.9, z(a) - 0.1, z(a) - 0.06, "xX"); g = K.group; fine(K)
        for u in np.arange(a + 0.08, c, 0.16): K.poly(mat, [(u - 0.014, LOW + 0.9, z(a) - 0.07), (u + 0.014, LOW + 0.9, z(a) - 0.07), (u + 0.014, LOW + h, z(a) - 0.07), (u - 0.014, LOW + h, z(a) - 0.07)], (0, 0, 1))
        for v in (0.9, h): K.box(mat, a, c, LOW + v, LOW + v + 0.05, z(a) - 0.1, z(a) - 0.05, "xX")
        K.group = g
    run(33.5, 45.0, 1.9, "ar_white_old"); gate(45.2, 49.6); run(49.8, 61.0, 1.9, "ar_concrete"); run(104.0, 132.0, 2.0, "ar_cream"); gate(132.2, 137.6); run(137.8, 146.0, 2.0, "ar_cream"); gate(146.2, 152.6); run(152.8, 175.0, 2.0, "ar_cream")


def tall_house(K, D):
    """Narrow white house of five floors beside the main gate, blank towards the south and east, a roof terrace in the north."""
    groups(K, "tall_house")
    with Shift(K, -53, 151):
        x0, x1, z0, m, z1 = -57.2, -48.8, 144.6, 151.0, 157.4; K.box("ar_white", x0, x1, -1, 14.6, z0, m, "yZ", "ar_deck"); K.box("ar_white", x0, x1, -1, 18.4, m, z1, "yz", "ar_deck"); K.poly("ar_white", [(x0, 14.6, m), (x1, 14.6, m), (x1, 18.4, m), (x0, 18.4, m)], (0, 0, -1)); parts.ring(K, "ar_white", x0, x1, m, z1, 18.4, 19.0, 0.15)
        K.box("ar_white", x0, x1, 14.6, 15.5, z0, z0 + 0.15, "y"); K.box("ar_white", x0, x0 + 0.15, 14.6, 15.5, z0 + 0.15, m, "yzZ"); K.box("ar_white", x1 - 0.15, x1, 14.6, 15.5, z0 + 0.15, m, "yzZ")
        W = Wall(K, x0, 0, z0, "x")
        for k in range(1, 5):
            for a, b in ((0.6, 2.0), (2.6, 5.3), (5.8, 7.0)): pane(K, W, a, b, 3.0 * k + 0.9, 3.0 * k + 2.2, 2, 1, "ar_glass_grey", d=0.03)
        W = Wall(K, x0, 0, z1, "Z"); [pane(K, W, 3.8 + 1.4 * i, 4.9 + 1.4 * i, 16.6, 17.7, 1, 1, "ar_glass_grey", d=0.03) for i in range(3)]; W = Wall(K, x1, 0, z1, "X"); W.quad("ar_glass_grey", 0.6, 4.4, 17.0, 17.9, 0.03); W = Wall(K, x1, 0, z0, "z"); rows(K, W, 0.5, 7.9, 4, 2.7, 3.0, 2.6, 1.4, 1.2, 0.9, 2, 1)
        K.cyl("ar_steel", (-55.0, 147.4), 0.05, 14.6, 17.0, 5); [K.cyl("ar_steel", (x, z), 0.05, 14.6, 16.8, 5) for x in (-56, -52.6) for z in (145.6, 148.6)]; parts.hip(K, "ar_roof_slate", -56.6, -52.0, 145.0, 149.2, 16.8, 0.9, thick=0.05, soffit="ar_white")
        with K.transform(lambda x, y, z: (-50.6 + z, 20.3 + x, 154.3 + y)): K.cyl("ar_tank", (0, 0), 0.62, -1.3, 1.3, 14)            # tank lying on the roof
        for z in (153.4, 155.1): K.box("ar_steel", -51.2, -50.0, 18.4, 19.7, z, z + 0.08)


# ------------------------------------------------------------------ north side: Dorm 4 and the blocks with light blue roofs
def dorm_4(K, D):
    import random
    rnd = random.Random(8); groups(K, "dorm_4"); b = B["dorm_4"]; L, W2, H = 27.2, 11.6, 13.9
    with Shift(K, -121, -205), K.transform(parts.turned(-121.0, -205.0, 90 + b["heading"])):      # long side along x, x+ towards the south-east
        K.box("ar_white", -L, L, -1.2, H + 0.05, -W2, W2, "yY"); gable(K, "ar_roof_green", -L - 0.9, L + 0.9, -W2 - 0.9, W2 + 0.9, H, 3.6, along="x", soffit="ar_white_old", thick=0.2)
        for x, s in ((-L, -1), (L, 1)): K.poly("ar_white", [(x, H + 0.05, -W2), (x, H + 0.05, W2), (x, H + 3.4, 0)], (s, 0, 0))
        for f, x, z in (("Z", -L, W2), ("z", L, -W2)):
            F = Wall(K, x, 0, z, f)
            for a, c in ((0.8, 20.6), (33.8, 53.6)):
                rows(K, F, a, c, 4, 0, 3.4, 3.3, 2.5, 1.45, 0.95, 4, 2, ac=0.12, rnd=rnd); [F.box("ar_white", u - 0.22, u + 0.22, -1.2, H, 0, 0.35, "yY") for u in np.arange(a, c + 0.1, 3.3)]
            # middle bay with its own gable and a tall arched window
            F.box("ar_white", 21.4, 33.0, -1.2, H, 0, 1.6, "yz" if f == "Z" else "yZ"); F.poly("ar_white", [(21.4, H), (33.0, H), (27.2, H + 2.6)], 1.6); s = 1 if f == "Z" else -1
            K.poly("ar_roof_green", [F.p(21.0, H - 0.15, 1.9), F.p(27.2, H + 2.75, 1.9), F.p(27.2, H + 2.75, -8.0)], (0, 1, 0)); K.poly("ar_roof_green", [F.p(33.4, H - 0.15, 1.9), F.p(27.2, H + 2.75, 1.9), F.p(27.2, H + 2.75, -8.0)], (0, 1, 0))
            n = 10; r = 1.9; q = [(27.2 + r * math.cos(math.pi * k / n), 10.6 + r * math.sin(math.pi * k / n)) for k in range(n + 1)]; F.poly("ar_glass_grey", [(27.2 - r, 3.6), (27.2 + r, 3.6)] + q, 1.63); g = K.group; fine(K)
            [F.quad("ar_frame", 27.2 + o - 0.05, 27.2 + o + 0.05, 3.6, 12.2 if abs(o) < 1 else 11.0, 1.66) for o in (-1.27, -0.63, 0, 0.63, 1.27)]; [F.quad("ar_white", 27.2 - r, 27.2 + r, v - 0.09, v + 0.09, 1.67) for v in (5.6, 7.2, 8.9, 10.6)]; K.group = g
            for u in (23.2, 31.2): [pane(K, F, u - 0.7, u + 0.7, 3.4 * k + 1.0, 3.4 * k + 2.3, 2, 2, "ar_glass_grey", d=1.63) for k in range(4)]
        for f, x, z in (("X", L, W2), ("x", -L, -W2)):
            F = Wall(K, x, 0, z, f); rows(K, F, 1.0, 2 * W2 - 1.0, 4, 0, 3.4, 4.2, 1.9, 1.4, 0.95, 3, 2, ac=0.2, rnd=rnd); [F.box("ar_white", u - 1.1, u + 1.1, -1.2, H, 0, 0.8, "yY") for u in (5.6, 17.6)]
        for x in (-16, 0, 16):                                                                         # vents on the ridge
            for s in (-1, 1): K.poly("ar_dark", [(x - 0.7, H + 2.9, s * 2.9), (x + 0.7, H + 2.9, s * 2.9), (x, H + 3.6, s * 2.9)], (0, 0, s)); [K.poly("ar_roof_green", [(x + o * 0.85, H + 2.82, s * 3.1), (x, H + 3.75, s * 3.1), (x, H + 3.75, s * 0.4)], (0, 1, 0)) for o in (-1, 1)]


# centre, half length, half width, degrees of the long side from east: pairs of hip roofs measured on the satellite view
BLUE = ((-84.5, -221.5, 21.0, 10.8, -49), (-52.5, -237.5, 20.5, 10.8, -47), (-110.5, -233.0, 18.0, 10.6, -44), (-74.5, -256.5, 18.0, 10.6, -44), (-30.0, -268.0, 30.0, 6.6, 42), (-113.0, -262.0, 16.0, 10.0, -44), (-140.0, -245.0, 16.0, 9.5, -44))


def blue_dorms(K, D):
    """Four floors, pinkish white walls, windows in pairs, light blue hip roofs with small gable vents."""
    groups(K, "dorms_blue"); H = 13.6
    for i, (x, z, a, c, t) in enumerate(BLUE):
        with Shift(K, x, z), K.transform(parts.turned(x, z, t)):
            for x0, x1 in ((-a, -0.25), (0.25, a)):
                K.box("ar_rose_white", x0, x1, -1.5, H, -c, c, "yY"); parts.hip(K, "ar_roof_sky", x0 - 0.7, x1 + 0.7, -c - 0.7, c + 0.7, H, 2.7, thick=0.2, soffit="ar_white_old")
                for f, px, pz, L in (("Z", x0, c, x1 - x0), ("z", x1, -c, x1 - x0), ("X", x1, c, 2 * c), ("x", x0, -c, 2 * c)):
                    F = Wall(K, px, 0, pz, f); n = max(2, round(L / 4.6)); g = K.group
                    if (f == "X" and x1 < 0) or (f == "x" and x0 > 0): continue
                    for k in range(4):
                        for j in range(n):
                            u = L * (j + 0.5) / n; v = 3.4 * k + 1.0
                            for o in (-0.72, 0.72): F.quad("ar_glass_grey", u + o - 0.55, u + o + 0.55, v, v + 1.35, 0.03)
                            slab(F, "ar_white", u - 1.4, u + 1.4, v - 0.16, v - 0.04, 0, 0.14); fine(K); F.quad("ar_white", u - 0.16, u + 0.16, v, v + 1.35, 0.05); F.quad("ar_white", u - 1.27, u + 1.27, v + 0.62, v + 0.69, 0.05); K.group = g
                m = (x0 + x1) / 2
                for s in (-1, 1): K.poly("ar_sky_dark", [(m - 0.8, H + 1.25, s * c * 0.52), (m + 0.8, H + 1.25, s * c * 0.52), (m, H + 2.0, s * c * 0.52)], (0, 0, s)); [K.poly("ar_roof_sky", [(m + o * 1.0, H + 1.2, s * c * 0.55), (m, H + 2.15, s * c * 0.55), (m, H + 2.15, s * c * 0.2)], (0, 1, 0)) for o in (-1, 1)]


def north_sheds(K, D):
    """Low pale sheds between the covered court and the houses, and the small depot north of them."""
    groups(K, "sheds"); from_ = [((-99.6, -103.6), (-79.6, -103.6), (-72.8, -90.4), (-99.6, -90.4)), ((-99.6, -89.4), (-72.2, -89.4), (-63.4, -75.8), (-99.6, -75.8))]
    with Shift(K, -84, -90):
        for q in from_:
            z0, z1 = q[0][1], q[2][1]; y = lambda x, z: 5.0 + 0.9 * (z1 - z) / (z1 - z0); parts.slope(K, "ar_roof_zinc", [(x, y(x, z), z) for x, z in (q[3], q[2], q[1], q[0])]); n = len(q)
            for (a, b), (c, d) in zip(q, q[1:] + q[:1]): nx, nz = (d - b), -(c - a); s = 1 if nx * ((a + c) / 2 + 84) + nz * ((b + d) / 2 + (90 if False else -(z0 + z1) / 2)) > 0 else -1; K.poly("ar_clad_old", [(a, -1, b), (c, -1, d), (c, y(c, d) - 0.03, d), (a, y(a, b) - 0.03, b)], (nx * s, 0, nz * s))
        W = Wall(K, -99.6, 0, -89.4, "x"); W.quad("ar_shutter", 4, 9, 0, 3.6, 0.05); W = Wall(K, -99.6, 0, -103.6, "x"); W.quad("ar_shutter", 3, 8, 0, 3.6, 0.05)
        K.box("ar_clad_base", 21.2, 34.6, -1.5, 0.5, -62.4, -56.3, "y", "ar_deck")                       # concrete slab behind the campus wall
        import around_town; around_town.depot(K)


# ------------------------------------------------------------------ farther landmarks
def striped(K, D):
    """Office building south of the avenue, on the axis of the driveway: grey and black upright stripes on six floors."""
    groups(K, "striped"); x0, x1, z0, z1 = 2.0, 68.0, 227.0, 268.6; H = 21.0
    with Shift(K, 35, 247):
        K.box("ar_deck", x0, x1, -1, H, z0, z1, "yxXzZ"); seq = (1.6, 3.0, 1.0, 2.2, 1.6, 3.6, 2.4, 1.2, 2.0, 2.8, 1.4, 3.8)
        for f, x, z, L in (("z", x1, z0, x1 - x0), ("Z", x0, z1, x1 - x0), ("x", x0, z0, z1 - z0), ("X", x1, z1, z1 - z0)):
            F = Wall(K, x, 0, z, f); u = 0.0; i = 0
            while u < L - 0.4: w = min(seq[i % len(seq)], L - u); slab(F, "ar_panel_light" if i % 3 else "ar_panel", u, u + w, 0.0, H + 0.4, 0, 0.35, True); q = min(L, u + w + (0.9, 1.6, 2.4, 1.2)[i % 4]); q - u - w < 0.05 or F.quad("ar_glass_grey", u + w, q, -1, H); u += w + (0.9, 1.6, 2.4, 1.2)[i % 4]; i += 1
        K.box("ar_panel", 8, 30, H, H + 3.2, 236, 256, "y", "ar_deck")


def ministry_wall_south(K, D):
    """Wall of the nuclear research institute and the university land along the south side of the avenue, with its gate."""
    groups(K, "south_wall"); z = lambda x: P.avenue(x) + 17.4
    def run(a, c):
        n = max(1, round(abs(c - a) / 3.4)); g = K.group
        for i in range(n):
            u, v = a + (c - a) * i / n, a + (c - a) * (i + 1) / n; K.box("ar_wall_drab", u, v, LOW - 0.5, LOW + 1.75, z(u), z(u) + 0.16, "yxX", "ar_stone"); K.box("ar_stone", u - 0.17, u + 0.17, LOW - 0.5, LOW + 2.5, z(u) - 0.08, z(u) + 0.24, "y"); K.cyl("ar_stone", (u, z(u) + 0.08), 0.16, LOW + 2.5, LOW + 2.78, 8, 0.05)
            fine(K); [K.poly("ar_dark", [(q - 0.014, LOW + 1.75, z(u) + 0.08), (q + 0.014, LOW + 1.75, z(u) + 0.08), (q + 0.014, LOW + 2.4, z(u) + 0.08), (q - 0.014, LOW + 2.4, z(u) + 0.08)], (0, 0, -1)) for q in np.arange(u + 0.25, v - 0.1, 0.19)]; K.box("ar_dark", u, v, LOW + 2.2, LOW + 2.25, z(u) + 0.06, z(u) + 0.11, "xX"); K.group = g
    for a, c in ((-330, -262.5), (-258.0, -217.5), (-212.5, -95.6), (-74.0, -12.0)): run(a, c); K.box("ar_stone", c - 0.17, c + 0.17, LOW - 0.5, LOW + 2.5, z(c) - 0.08, z(c) + 0.24, "y")
    # gate as seen from the avenue: lettering on the left, drive with a boom, guard house, steel gate
    x = -89.0; q = z(x); g = K.group
    for a in (-85.3, -95.5): K.box("ar_stone", a, a + 1.9, LOW - 0.5, LOW + 3.5, q, q + 0.8, "y"); K.box("ar_brick", a + 0.35, a + 0.85, LOW, LOW + 3.3, q - 0.04, q, "yZ"); K.box("ar_brick", a + 1.05, a + 1.55, LOW, LOW + 3.3, q - 0.04, q, "yZ"); K.box("ar_terra_dark", a - 0.1, a + 2.0, LOW + 3.5, LOW + 3.62, q - 0.1, q + 0.9)
    K.box("ar_stone", -91.4, -89.6, LOW, LOW + 2.9, q + 0.2, q + 2.0, "y"); K.box("ar_brick", -91.6, -89.4, LOW - 0.4, LOW + 0.9, q, q + 2.2, "y"); K.box("ar_glass_grey", -91.1, -89.9, LOW + 1.2, LOW + 2.2, q + 0.16, q + 0.2, "Z"); parts.hip(K, "ar_roof_brown", -92.0, -89.0, q - 0.4, q + 2.6, LOW + 2.9, 1.5, thick=0.3)
    K.box("ar_brick", -83.4, -74.0, LOW - 0.4, LOW + 0.75, q - 1.0, q - 0.75, "y"); K.box("ar_leaf", -83.4, -74.0, LOW, LOW + 1.0, q - 0.75, q - 0.1, "yZ"); K.box("ar_stone", -83.4, -74.0, LOW - 0.5, LOW + 2.1, q, q + 0.2, "y")
    im = Image.new("RGB", (1024, 128), "#aaa395"); d = ImageDraw.Draw(im); f = "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf"
    d.text((512, 44), "PHILIPPINE NUCLEAR RESEARCH INSTITUTE", fill="#2a5a94", font=ImageFont.truetype(f, 45), anchor="mm"); d.text((512, 96), "DEPARTMENT OF SCIENCE AND TECHNOLOGY", fill="#2b2a2b", font=ImageFont.truetype(f, 32), anchor="mm")
    look.define("ar_sign_pnri", "image", image=parts.picture("ar_sign_pnri", im)); W = Wall(K, -74.6, 0, q - 0.02, "z"); W.quad("ar_sign_pnri", 0, 8.4, LOW + 1.0, LOW + 2.02, 0, uv=parts.UV); fine(K)
    for u in np.arange(-93.5, -91.7, 0.16): K.poly("ar_dark", [(u - 0.014, LOW + 0.1, q + 0.4), (u + 0.014, LOW + 0.1, q + 0.4), (u + 0.014, LOW + 2.3, q + 0.4), (u - 0.014, LOW + 2.3, q + 0.4)], (0, 0, -1))
    for v in (0.12, 2.2): K.box("ar_dark", -93.6, -91.6, LOW + v, LOW + v + 0.06, q + 0.38, q + 0.45)
    K.box("ar_white", -89.3, -85.4, LOW + 0.95, LOW + 1.03, q + 1.0, q + 1.06); K.box("ar_door", -89.6, -89.3, LOW, LOW + 1.1, q + 0.9, q + 1.2, "y"); K.group = g


for _n, _f, _c, _o in (
    ("ar_shed_cream", "seam", "#cdc3b6", dict(pitch=0.4, dirt=0.7)), ("ar_roof_cream", "seam", "#d8d0ba", dict(pitch=0.35, dirt=0.7)), ("ar_roof_mauve", "seam", "#8f898a", dict(pitch=0.6, dirt=0.5)), ("ar_roof_shed", "seam", "#8e9294", dict(pitch=0.3, dirt=0.9)), ("ar_roof_zinc", "seam", "#b9b7ae", dict(pitch=0.25, dirt=1.0, rust=0.12)), ("ar_sky", "plastic", "#c4c8c0", {}),
    ("ar_roof_brown", "seam", "#5c4a42", dict(pitch=0.45)), ("ar_roof_brick", "seam", "#876150", dict(pitch=0.4, dirt=0.6)), ("ar_roof_red", "seam", "#8f3f39", dict(pitch=0.4, dirt=0.6)), ("ar_roof_slate", "seam", "#55656f", dict(pitch=0.4, dirt=0.7)), ("ar_roof_blue", "seam", "#4d7ea6", dict(pitch=0.4, dirt=0.6)), ("ar_roof_green", "seam", "#4c7a5c", dict(pitch=0.45, dirt=0.7)), ("ar_roof_sky", "seam", "#7ba3bd", dict(pitch=0.45, dirt=0.5)),
    ("ar_clad", "seam", "#b9c0c8", dict(pitch=0.9, dirt=0.5)), ("ar_clad_pale", "seam", "#ccd6db", dict(pitch=1.5, dirt=0.4)), ("ar_clad_low", "smooth", "#cbd4d8", dict(dirt=0.7, streak=0.6)), ("ar_clad_old", "seam", "#9ba0a0", dict(pitch=0.25, dirt=0.9, rust=0.1)), ("ar_clad_base", "stucco", "#a6a8a8", dict(dirt=0.9, streak=0.7)), ("ar_render", "stucco", "#b2b5b3", dict(dirt=0.9, streak=0.9)), ("ar_render_foot", "stucco", "#8e908c", dict(dirt=1.0, streak=0.6)), ("ar_clad_trim", "metal", "#c3c8cd", {}), ("ar_shutter", "shutter", "#a9adb0", dict(dirt=0.7)),
    ("ar_tank", "steel", "#c4c8cb", {}), ("ar_tank_paint", "steel", "#c3c8cc", dict(dirt=0.6)), ("ar_letter_blue", "metal", "#2f5f8f", {}), ("ar_door_dark", "wood", "#4c3a30", {}), ("ar_cream", "stucco", "#dccb9c", dict(dirt=0.6, streak=0.7)), ("ar_apricot", "stucco", "#e0ab5c", dict(dirt=0.5, streak=0.5)), ("ar_peach", "stucco", "#e3cbb4", dict(dirt=0.5, streak=0.6)), ("ar_sky_blue", "stucco", "#6fb0dd", dict(dirt=0.45, streak=0.5)), ("ar_navy", "glass", "#1b2f63", {}),
    ("ar_ivory", "stucco", "#dcd3bd", dict(dirt=0.8, streak=0.9)), ("ar_pale_blue", "stucco", "#a5bdd6", dict(dirt=0.7, streak=0.7)), ("ar_rose", "stucco", "#d9a9a0", dict(dirt=0.7, streak=0.7)), ("ar_rose_white", "stucco", "#ddd0cd", dict(dirt=0.6, streak=0.6)), ("ar_sky_dark", "metal", "#2d4c5e", {}), ("ar_sign_white", "smooth", "#e9e6df", {}),
    ("ar_panel", "smooth", "#6f747b", {}), ("ar_panel_light", "smooth", "#b3b5b8", {}), ("ar_wall_drab", "stucco", "#aaa395", dict(dirt=0.9, streak=0.9)), ("ar_brick", "tilebrick", "#b9774f", {}), ("ar_leaf", "lawn", "#4e6b30", {}),
    ("ar_cloth_a", "fabric", "#b89a63", {}), ("ar_cloth_b", "fabric", "#7d8a70", {}), ("ar_cloth_c", "fabric", "#a87f86", {}), ("ar_cloth_d", "fabric", "#7a7f92", {}), ("ar_cloth_e", "fabric", "#46597c", {}),
): look.define(_n, _f, _c, **_o)

LOW = P.LOW
def walk_house(K, D):
    """Low house with a dark grey sheet roof beside the covered walk. Outline from the satellite view, height from its shadow; walls and openings are an estimate."""
    groups(K, "walk_house"); x0, z0, x1, z1 = 18.0, 120.2, 29.6, 131.6; e = 3.1
    with Shift(K, 24, 126):
        parts.slope(K, "ar_house_roof", [(x0, e, z1), (x1, e, z1), (x1, e + 0.75, z0), (x0, e + 0.75, z0)]); K.poly("ar_dark", [(x0, e - 0.06, z1), (x1, e - 0.06, z1), (x1, e + 0.69, z0), (x0, e + 0.69, z0)], (0, -1, 0))
        for (u, h, v), (w, i, q), n in (((x0, e, z1), (x1, e, z1), (0, 0, 1)), ((x0, e + 0.75, z0), (x1, e + 0.75, z0), (0, 0, -1)), ((x0, e, z1), (x0, e + 0.75, z0), (-1, 0, 0)), ((x1, e, z1), (x1, e + 0.75, z0), (1, 0, 0))): K.poly("ar_dark", [(u, h - 0.06, v), (w, i - 0.06, q), (w, i + 0.03, q), (u, h + 0.03, v)], n)
        a, b, c, d = x0 + 0.45, x1 - 0.45, z0 + 0.4, z1 - 0.45; y = lambda z: e - 0.05 + 0.75 * (z1 - z) / (z1 - z0)
        for f, x, z, L in (("Z", a, d, b - a), ("z", b, c, b - a)): Wall(K, x, 0, z, f).quad("ar_render", 0, L, -0.8, y(z))
        for x, s in ((a, -1), (b, 1)): K.poly("ar_render", [(x, -0.8, d), (x, -0.8, c), (x, y(c), c), (x, y(d), d)], (s, 0, 0))
        W = Wall(K, a, 0, c, "x"); W.quad("ar_door_dark", 4.6, 5.5, 0.02, 2.1, 0.03); [pane(K, W, u, u + 1.3, 1.0, 2.1, 2, 1, "ar_glass_grey", d=0.03) for u in (1.6, 7.6)]
        W = Wall(K, a, 0, d, "Z"); W.quad("ar_door_dark", 4.4, 5.3, 0.02, 2.1, 0.03); pane(K, W, 6.6, 7.9, 1.0, 2.1, 2, 1, "ar_glass_grey", d=0.03)
        for p, q, r, t, h in ((19.0, 129.2, 21.6, 131.9, 2.5), (27.0, 128.8, 29.9, 134.6, 2.6)):          # two white lean-tos
            parts.slope(K, "ar_roof_cream", [(p, h, t), (r, h, t), (r, h + 1.25, q), (p, h + 1.25, q)]); [K.cyl("ar_steel", (x, t - 0.15), 0.04, -0.3, h, 6, caps=False) for x in (p + 0.15, r - 0.15)] if t > z1 else None
    parts.col(K, a, b, LOW - 1, 4, c, d)


TIER_A = dict(walk_house=walk_house, ministry=ministry, yard=ministry_grounds, hall=hall_lokal, brown=brown, warehouse=warehouse, tower=water_tower, barn=barn, dzem=dzem, dorms_east=dorms_east, houses_east=houses_east, front_walls=front_walls, tall_house=tall_house, dorm_4=dorm_4, blue=blue_dorms, sheds=north_sheds, striped=striped, south_wall=ministry_wall_south)


def count(K, before={}):
    return sum(len(f) - 2 for (g, _), v in K.parts.items() if g.startswith("around") for f in v[1])


def open_walls(K):
    """Cuts the panes, doors and bands that lie on a wall out of it, and cuts walls at the ground line.

    What is cut away cannot be seen. The web page needs it: it takes the light of a face at points close to its corners, and a point
    behind a pane or below the ground would turn a whole wall black.
    """
    solid = ("stucco", "smooth", "concrete", "castcrete", "granite", "tile", "tilebrick", "seam"); flat = {}; walls = []; face = []
    for (g, m), (V, F, U, S) in K.parts.items():
        if not g.startswith("around_") or re.match(r"around_(f?-?\d|far|mast)", g): continue        # only buildings with a name
        for k, f in enumerate(F):
            if len(f) != 4: continue
            p = np.array([V[i] for i in f]); n = np.cross(p[1] - p[0], p[2] - p[0]); a = float(np.linalg.norm(n))
            if a < 0.2: continue
            n /= a; ys = np.unique(p[:, 1].round(3))
            if abs(n[1]) > 0.01 or len(ys) != 2: continue
            u = p[:, 0] * n[2] - p[:, 2] * n[0]
            if len(np.unique(u.round(3))) != 2: continue
            r = (float(p[0] @ n), float(u.min()), float(u.max()), float(ys[0]), float(ys[1])); key = (round(float(n[0]), 2) + 0.0, round(float(n[2]), 2) + 0.0)
            if not g.endswith("_d") or a > 1.0: flat.setdefault(key, []).append((*r, not g.endswith("_d"), len(face))); face.append((g, m, k, n))        # fine parts vanish far away, the wall behind them stays
            if a > 3.0 and look.SPEC[m]["family"] in solid: walls.append((g, m, k, n, key, r))
    flat = {k: np.array(v) for k, v in flat.items()}; gone = {}; back = {}; edges = {}
    def loose(h, w, j):
        """A plate of its own, not the front of a box: none of its edges belongs to another face of the same surface."""
        if (h, w) not in edges:
            V, F, *_ = K.parts[h, w]; e = edges[h, w] = {}; at = [tuple(round(c, 3) for c in p) for p in V]
            for f in F:
                for a, b in zip(f, f[1:] + f[:1]): k = (at[a], at[b]) if at[a] < at[b] else (at[b], at[a]); e[k] = e.get(k, 0) + 1
        V, F, *_ = K.parts[h, w]; p = [tuple(round(c, 3) for c in V[i]) for i in F[j]]; return all(edges[h, w][(a, b) if a < b else (b, a)] == 1 for a, b in zip(p, p[1:] + p[:1]))
    for g, m, k, n, key, (d, u0, u1, v0, v1) in walls:
        c = flat[key]; c = c[(c[:, 0] > d + 0.004) & (c[:, 0] < d + 0.27) & (c[:, 1] < u1 - 0.05) & (c[:, 2] > u0 + 0.05) & (c[:, 3] < v1 - 0.05) & (c[:, 4] > v0 + 0.05)]; lines = [v for v in (LOW - 1.2, LOW - 0.5, LOW + 0.22) if v0 + 0.1 < v < v1 - 0.1]
        if len(c) or lines: gone.setdefault((g, m), {})[k] = (n, d, u0, u1, v0, v1, c, lines)
        for q in c[(c[:, 5] > 0) & (c[:, 0] < d + 0.065)]:
            h, w, j, _ = face[int(q[6])]
            if (look.SPEC[w]["family"] in ("glass", "mirror", "shutter") or loose(h, w, j)) and q[1] > u0 - 0.01 and q[2] < u1 + 0.01 and q[3] > v0 - 0.01 and q[4] < v1 + 0.01 and not ((c[:, 0] < q[0] - 0.001) & (c[:, 1] < q[2] - 0.01) & (c[:, 2] > q[1] + 0.01) & (c[:, 3] < q[4] - 0.01) & (c[:, 4] > q[3] + 0.01)).any(): back[h, w, j] = max(back.get((h, w, j), (-1e9, n))[0], d), n
    for (g, m, k), (d, n) in back.items():
        V, F, *_ = K.parts[g, m]
        for i in F[k]: p = np.array(V[i]); V[i] = tuple((p + n * (d - p @ n)).tolist())
    for (g, m), cut in gone.items():
        V, F, U, S = K.parts.pop((g, m)); start = np.cumsum([0] + [len(f) for f in F]); K.group = g; keep = K._p(m)
        for k, f in enumerate(F):
            if k not in cut: i = len(keep[0]); keep[0].extend(V[j] for j in f); keep[1].append(tuple(range(i, i + len(f)))); keep[2].extend(U[start[k] : start[k + 1]]); keep[3].append(S[k]); continue
            n, d, u0, u1, v0, v1, c, lines = cut[k]; us = sorted({u0, u1, *(round(float(q), 3) for r in c for q in r[1:3] if u0 + 0.01 < q < u1 - 0.01)}); vs = sorted({v0, v1, *lines, *(round(float(q), 3) for r in c for q in r[3:5] if v0 + 0.01 < q < v1 - 0.01)}); at = lambda u, v: (u * n[2] + d * n[0], v, -u * n[0] + d * n[2])
            for a, b in zip(vs, vs[1:]):
                run = None; y = (a + b) / 2; hit = c[(c[:, 3] < y) & (c[:, 4] > y) & (c[:, 5] > 0)] if len(c) else c
                for p, q in [*zip(us, us[1:]), (None, None)]:
                    if p is not None and not (len(hit) and ((hit[:, 1] < (p + q) / 2) & (hit[:, 2] > (p + q) / 2)).any()): run = (run[0], q) if run else (p, q)
                    elif run: K.poly(m, [at(run[0], a), at(run[1], a), at(run[1], b), at(run[0], b)], n); run = None


def settle(K):
    """Houses whose outlines overlap: takes off what terrain.shape will add at each corner and adds the level of the house itself."""
    level = {n: h for n, _, h in relief.HOLD}
    for (g, _), (V, *_) in K.parts.items():
        n = g.removeprefix("around_").removesuffix("_d")
        if g.startswith("around_") and n in ("house_north", "house_long", "house_rose"): v = np.array(V); v[:, 1] += level[n] - terrain.building(v[:, 0], v[:, 2]); V[:] = [tuple(p) for p in v.tolist()]


def tiles(K, side=240.0):
    """Cuts groups that reach over more than 400 m into squares. The web file stores positions in 65535 steps over its largest mesh: one mesh of 2 km
    makes steps of 3 cm for every house in the file, and window bars of 5 cm come out twice as wide or vanish."""
    for g, m in [k for k in K.parts if k[0].startswith("around_") and not k[0].startswith("around_far")]:
        V, F, U, S = K.parts[g, m]; v = np.array(V)
        if not len(F) or np.ptp(v[:, [0, 2]], axis=0).max() < 400: continue
        del K.parts[g, m]; k = 0; name = g.removesuffix("_d"); tail = "_d" if g.endswith("_d") else ""
        for f, s in zip(F, S):
            c = v[list(f)].mean(0); out = K.parts.setdefault((f"{name}_{int(c[0] // side)}_{int(c[2] // side)}{tail}", m), ([], [], [], [])); i = len(out[0])
            out[0].extend(V[j] for j in f); out[1].append(tuple(range(i, i + len(f)))); out[2].extend(U[k : k + len(f)]); out[3].append(s); k += len(f)


def build(K, D):
    for n, f in TIER_A.items():
        if ONLY and n not in ONLY: continue
        a = count(K); f(K, D); print(f"  around {n:12s} {count(K) - a:6d} triangles")
    if not ONLY or "town" in ONLY: import around_town; a = count(K); around_town.build(K, D); print(f"  around town         {count(K) - a:6d} triangles")
    a = count(K); open_walls(K); settle(K); tiles(K); print(f"  around openings      {count(K) - a:+6d} triangles")

"""Gates, fences and barriers at the edge of the campus that belong to no building: the exit gate with its guard house, the fence and the
closed gates along Saint Joseph Street in the east, the gate of the garden road, the field road, the Ministers' yard and the back yard of the
School of Management, and movable barriers where a road runs on beyond the model.

Where they stand: barrier nodes of OpenStreetMap (ODbL) checked against the satellite view. How they look: the fence is measured in the
picture of the old entrance on Saint Joseph Street, the sheet gate in the first-day-of-classes video of August 2022. Everything else is an
estimate, see GATES below. Inside is always the campus: a leaf that is closed stops people, one that stands open leaves the way free.
"""
import math

import numpy as np

import look
from b_ground import level
from parts import col, turned, wall_with_openings, window
from kit import Face

for _n, _f, _c, _o in (
    ("bar_post", "castcrete", "#aaa28e", dict(dirt=1.0, streak=0.9)), ("bar_plinth", "castcrete", "#98917f", dict(dirt=1.0, streak=1.0)), ("bar_spear", "metal", "#cfc6a8", dict(rust=0.12, dirt=0.8, streak=0.5)), ("bar_foot", "metal", "#4a4136", dict(rust=0.5)),
    ("bar_cream", "metal", "#d8c9a0", dict(rust=0.10, dirt=0.5, streak=0.5)), ("bar_sheet", "metal", "#d3c291", dict(rust=0.12, dirt=0.7, streak=0.7)), ("bar_pier", "stucco", "#cbb99f", dict(dirt=0.7, streak=0.8)), ("bar_pier_low", "stucco", "#b8946a", dict(dirt=0.8, streak=0.6)),
    ("bar_dark", "metal", "#34312e", dict(rust=0.25, dirt=0.4)), ("bar_steel", "steel", "#8d9092", {}), ("bar_white", "metal", "#e6e4dc", dict(dirt=0.5, rust=0.05)), ("bar_red", "metal", "#b3262b", dict(dirt=0.4)), ("bar_box", "metal", "#c9ccca", dict(dirt=0.6, rust=0.05)),
    ("bar_wall", "stucco", "#dccdb0", dict(dirt=0.6, streak=0.6)), ("bar_band", "smooth", "#ebe8df", dict(dirt=0.6, streak=0.6)), ("bar_deck", "concrete", "#8d8a83", dict(dirt=1.0)), ("bar_frame", "metal", "#4a3b31", {}), ("bar_glass", "glass", "#151b1d", {}), ("bar_door", "wood", "#6b4a33", {}), ("bar_pinkbar", "metal", "#c9aa9e", dict(rust=0.08, dirt=0.4)), ("bar_pink", "stucco", "#c9a294", dict(dirt=0.6, streak=0.6)),
): look.define(_n, _f, _c, **_o)

# name, place (x, z), what, closed, source of the place, source of the look. Checked by S/out/gates/TABLE.md; other modules may read it.
GATES = (
    ("exit", (-215.7, 186.0), "double gate", False, "OpenStreetMap node 508427234 (2022), satellite view", "estimate"),
    ("exit boom", (-215.9, 183.2), "lift gate, arm up", False, "OpenStreetMap node 13200005834 (October 2025)", "estimate"),
    ("east, upper road", (170.8, 20.2), "double gate with wicket", True, "OpenStreetMap node 5407782390 (2023, no access)", "video frame of August 2022; that it shows this gate is a conclusion from the street map"),
    ("east, lower road", (170.8, 25.9), "double gate", True, "OpenStreetMap node 11442008228 (2023, no access)", "as above"),
    ("garden road", (158.8, -71.7), "double gate", True, "OpenStreetMap node 13161323530 (September 2025)", "estimate"),
    ("field road", (-169.8, -200.7), "double gate", False, "OpenStreetMap node 2884658996 (2021)", "estimate"),
    ("Ministers' yard", (-225.35, 84.6), "double gate", True, "OpenStreetMap node 5407808607 (2018)", "estimate"),
    ("Ministers, west drive", (-316.9, 184.45), "sliding gate", True, "OpenStreetMap node 5407808605 (2024)", "estimate"),
    ("School of Management, back", (-134.2, 115.4), "double gate", False, "OpenStreetMap node 8674225753 (2021)", "estimate"),
)
# runs with the street on their right hand side
FENCE = [(158.8, -74.6), (158.75, -79.2)], [(170.8, 17.3), (170.7, 13.0), (169.0, 0.0), (166.3, -27.0), (163.4, -45.0), (158.8, -69.0)], [(170.8, 28.65), (164.0, 28.75), (156.35, 28.65)]


# ------------------------------------------------------------------ helpers
def fine(K):
    """What is added next may disappear in the distance."""
    K.group = "barriers_d"


def flat(m, K, a, b, y0, y1, w, d=0.0):
    """Upright bar between two heights at u = a..b, w deep."""
    K.box(m, a, b, y0, y1, d - w / 2, d + w / 2, "yY")


def spear(K, m, u, y0, y1, w=0.011):
    """Square bar with a drawn-out point."""
    flat(m, K, u - w, u + w, y0, y1, 2 * w); q = [(u - w, y1, -w), (u + w, y1, -w), (u + w, y1, w), (u - w, y1, w)]
    for p, r in zip(q, q[1:] + q[:1]): K.poly(m, [p, r, (u, y1 + 0.09, 0.0)], (p[0] + r[0] - 2 * u, 0.02, p[2] + r[2]))


def diamond(K, m, u, y, w=0.036, h=0.062, d=0.013):
    for s in (1, -1): K.poly(m, [(u - w, y, s * d), (u, y - h, s * d), (u + w, y, s * d), (u, y + h, s * d)], (0, 0, s))


def lay(K, a, b):
    """Frame from point a to point b: x runs along, z = 0 on the line, front to the right hand side when looking from a to b."""
    return K.transform(turned(a[0], a[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))


# ------------------------------------------------------------------ fence of Saint Joseph Street
def spear_panel(K, L, y0, top, rows, m="bar_spear", pitch=0.103):
    """Bars with points, a rail near the top, and rails with a small diamond on every other gap."""
    n = max(3, round(L / pitch))
    for y in rows + [top - 0.10]: K.box(m, 0, L, y - 0.010, y + 0.010, -0.007, 0.007, "xX")
    for i in range(1, n):
        u = L * i / n; spear(K, m, u, y0, top)
        if i % 2:
            for y in rows: diamond(K, m, u, y)
    return n


def street_fence(K, pts, step=2.75, ends=(True, True)):
    """Concrete posts with a gabled head, a low wall, steel panels. The gable and its sunk panel look to the street, z > 0 in the frame of each bay."""
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        L = math.dist(a, b); n = max(1, round(L / step)); w = L / n
        for i in range(n):
            p, q = [(a[0] + (b[0] - a[0]) * (i + j) / n, a[1] + (b[1] - a[1]) * (i + j) / n) for j in (0, 1)]; y = max(float(level(*p)), float(level(*q)))
            with lay(K, p, q):
                K.group = "barriers"; first, last = i == 0 and k == 0 and ends[0], (k == len(pts) - 2 and i == n - 1 and ends[1])
                K.box("bar_plinth", 0, w, y - 0.7, y + 0.42, -0.075, 0.075, "xXy")
                for u in ([0.0] if k or i or first else []) + ([w] if last else []): fence_post(K, u, y)
                fine(K)
                with K.transform(lambda x, h, z: (x + 0.14, h, z)):
                    m = spear_panel(K, w - 0.28, y + 0.50, y + 2.02, [y + 0.60, y + 1.14, y + 1.74])
                    for j in range(2, m, 4): u = (w - 0.28) * j / m; K.box("bar_foot", u - 0.012, u + 0.012, y + 0.41, y + 0.51, -0.012, 0.012, "yY")
                col(K, 0, w, y - 0.7, y + 2.2, -0.10, 0.10)


def fence_post(K, u, y):
    a, b, e, r = 0.14, 0.12, y + 2.06, y + 2.22; m = "bar_post"; K.box(m, u - a, u + a, y - 0.7, e, -b, b, "yYZ")
    for s in (1, -1): K.poly(m, [(u + s * a, e, -b), (u + s * a, e, b), (u, r, b), (u, r, -b)], (s, 1.2, 0))
    K.poly(m, [(u - a, e, -b), (u + a, e, -b), (u, r, -b)], (0, 0, -1))
    # front with the sunk, pointed panel
    c, d, o, t, k = 0.075, y + 1.98, 0.022, y + 2.08, y + 0.10
    for q in ([(u - a, y - 0.7), (u + a, y - 0.7), (u + a, k), (u - a, k)], [(u - a, k), (u - c, k), (u - c, d), (u - a, e)], [(u + c, k), (u + a, k), (u + a, e), (u + c, d)], [(u - a, e), (u - c, d), (u, t), (u, r)], [(u + a, e), (u, r), (u, t), (u + c, d)]): K.poly(m, [(v, h, b) for v, h in q], (0, 0, 1))
    K.poly(m, [(u - c, k, b - o), (u + c, k, b - o), (u + c, d, b - o), (u, t, b - o), (u - c, d, b - o)], (0, 0, 1))
    for (p, h), (q, g), nn in (((u - c, k), (u - c, d), (1, 0, 0)), ((u + c, k), (u + c, d), (-1, 0, 0)), ((u - c, k), (u + c, k), (0, 1, 0)), ((u - c, d), (u, t), (0.5, -1, 0)), ((u + c, d), (u, t), (-0.5, -1, 0))): K.poly(m, [(p, h, b - o), (q, g, b - o), (q, g, b), (p, h, b)], nn)


# ------------------------------------------------------------------ gate leaves, in a frame with the hinge at u = 0
def frame(K, L, y0, y1, m, r=0.024, mids=()):
    for u in (0.0, L): K.tube(m, (u, y0, 0), (u, y1, 0), r, 8)
    for y in (y0, *mids, y1): K.tube(m, (0, y, 0), (L, y, 0), r, 8)


# ornament round a bar, one side: two S scrolls, read from the video frame in units of 0.51 mm (270 units = one bar spacing)
SCROLL = [(80, 217), (108, 228), (113, 250), (98, 280), (72, 286), (40, 272), (14, 240), (6, 200), (30, 140), (80, 80), (130, 38), (185, 18), (235, 28), (262, 62), (258, 100), (225, 122), (192, 110), (184, 86), (202, 68)], \
         [(203, -66), (214, -94), (240, -92), (254, -58), (232, -26), (185, -14), (118, -26), (56, -95), (20, -155), (18, -215), (45, -265), (86, -283), (118, -250), (106, -217), (72, -222)]


def scroll(K, m, u, y, s, w=0.0034):
    for q in SCROLL:
        p = [(u + s * a * 0.00051, y + b * 0.00051, 0.0) for a, b in q]
        for a, b in zip(p, p[1:]): K.tube(m, a, b, w, 4)


def sheet_leaf(K, L, y, wicket=False):
    """Cream pipe frame, folded sheet below, bars with scrolls above (video of August 2022)."""
    m, lo, mid, hi = "bar_cream", y + 0.07, y + 1.17, y + 2.06; K.group = "barriers"; frame(K, L, lo, hi, m, 0.026, (mid,))
    n = max(1, round(L / 1.15))
    for i in range(n):              # sheets with a cross fold: four faces that meet 12 mm in front
        a, b = L * i / n + 0.012, L * (i + 1) / n - 0.012; c = ((a + b) / 2, (lo + mid) / 2)
        q = [(a, lo), (b, lo), (b, mid), (a, mid)]
        for s in (1, -1):
            for p, r in zip(q, q[1:] + q[:1]): K.poly("bar_sheet", [(p[0], p[1], s * 0.004), (r[0], r[1], s * 0.004), (c[0], c[1], s * 0.016)], (0, 0, s))
    K.box("bar_sheet", 0.02, L - 0.02, mid - 0.075, mid - 0.030, -0.014, 0.014, "xX"); fine(K); k = max(3, round(L / 0.138))
    for i in range(1, k): K.tube(m, (L * i / k, mid, 0), (L * i / k, hi, 0), 0.0100, 6)
    for i in range(2, k - 1, 4):
        for s in (1, -1): scroll(K, m, L * i / k, mid + 0.455, s)
    for i in range(1, n): K.box(m, L * i / n - 0.014, L * i / n + 0.014, lo, mid, -0.018, 0.018, "yY")
    if wicket:                      # the small door for people inside the leaf has its own frame, a bolt and a plate
        a, b = L - 1.08, L - 0.10
        for u in (a, b): K.box(m, u - 0.018, u + 0.018, lo + 0.05, hi - 0.03, -0.034, 0.034, "")
        K.box("bar_dark", b - 0.20, b + 0.05, mid - 0.16, mid - 0.13, 0.034, 0.052); K.box("bar_dark", b - 0.13, b - 0.05, mid - 0.19, mid - 0.10, 0.030, 0.036)
        for v in (lo + 0.25, hi - 0.30): K.cyl("bar_dark", (a - 0.03, 0.026), 0.013, v, v + 0.11, 8)


def spear_leaf(K, L, y, m="bar_spear", kick=True):
    """Leaf in the manner of the main gate and of the street fence: points, diamonds, a plate at the foot."""
    K.group = "barriers"; lo, hi = y + 0.07, y + 1.98
    for u in (0.0, L): K.box(m, u - 0.025, u + 0.025, lo, hi, -0.025, 0.025, "y")
    fine(K)
    spear_panel(K, L, y + (0.40 if kick else 0.10), y + 2.02, [y + 0.52, y + 1.16, y + 1.76], m, 0.112)
    if kick:
        for s in (1, -1): K.poly(m, [(0, lo, s * 0.010), (L, lo, s * 0.010), (L, y + 0.40, s * 0.010), (0, y + 0.40, s * 0.010)], (0, 0, s))
        K.box(m, 0, L, y + 0.385, y + 0.425, -0.018, 0.018, "xX")
    K.box(m, 0, L, lo - 0.02, lo + 0.02, -0.02, 0.02, "xX")


def bar_leaf(K, L, y, h=1.9, m="bar_cream", pitch=0.125, w=0.012, mid=0.62):
    """Plain frame with upright flat bars and one rail."""
    K.group = "barriers"; lo, hi = y + 0.08, y + h
    for v in (lo, y + h * mid, hi - 0.05): K.box(m, 0, L, v, v + 0.05, -0.022, 0.022, "xX")
    for u in (0.0, L - 0.05): K.box(m, u, u + 0.05, lo, hi, -0.022, 0.022, "y")
    fine(K); n = max(3, round(L / pitch))
    for i in range(1, n): u = L * i / n; K.box(m, u - w, u + w, lo + 0.05, hi - 0.05, -0.008, 0.008, "yY")


def hang(K, leaf, hinge, tip, y, tall, **o):
    """One leaf from its hinge towards tip, with hinges and collision."""
    L = math.dist(hinge, tip)
    with lay(K, hinge, tip):
        leaf(K, L, y, **o); fine(K)
        for v in (0.32, tall - 0.35): K.cyl("bar_dark", (-0.045, 0.0), 0.022, y + v, y + v + 0.13, 8); K.box("bar_dark", -0.05, 0.10, y + v + 0.04, y + v + 0.09, -0.032, 0.032)
        K.box("bar_dark", L - 0.075, L - 0.055, y + 0.01, y + 0.52, 0.026, 0.044, "y"); col(K, -0.04, L + 0.04, y - 0.3, y + max(2.2, tall), -0.07, 0.07)


def lock(K, p, y, facing=(1, 0)):
    """Chain round two stiles and a padlock, on the campus side."""
    fine(K); x, z = p; (nx, nz) = facing; tx, tz = -nz, nx; last = None
    for i in range(9):
        a = math.pi * i / 8; q = (x + tx * 0.075 * math.cos(a) + nx * (0.035 + 0.05 * math.sin(a)), y - 0.075 * math.sin(a), z + tz * 0.075 * math.cos(a) + nz * (0.035 + 0.05 * math.sin(a)))
        if last: K.tube("bar_steel", last, q, 0.0075 if i % 2 else 0.0045, 5)
        last = q
    c = (x + nx * 0.095, z + nz * 0.095); K.box("bar_dark", c[0] - 0.026, c[0] + 0.026, y - 0.165, y - 0.105, c[1] - 0.026, c[1] + 0.026); K.tube("bar_steel", (c[0], y - 0.105, c[1]), (x + nx * 0.085, y - 0.072, z + nz * 0.085), 0.005, 5)


def pier(K, x, z, y, h=2.42, w=0.21):
    """Rendered gate post, ochre to breast height, with a flat cap."""
    K.group = "barriers"; K.box("bar_pier", x - w, x + w, y + 1.18, y + h, z - w, z + w, "yY"); K.box("bar_pier_low", x - w - 0.012, x + w + 0.012, y - 0.6, y + 1.18, z - w - 0.012, z + w + 0.012, "y"); K.box("bar_pier", x - w - 0.05, x + w + 0.05, y + h, y + h + 0.09, z - w - 0.05, z + w + 0.05); col(K, x - w, x + w, y - 0.6, y + h, z - w, z + w)


def steel_post(K, x, z, y, h=2.05, m="bar_spear", r=0.055):
    K.group = "barriers"; K.cyl(m, (x, z), r, y - 0.4, y + h, 12, caps=False); K.cyl(m, (x, z), r + 0.012, y + h, y + h + 0.03, 12); K.cyl("bar_plinth", (x, z), 0.17, y - 0.3, y + 0.05, 10, 0.14); col(K, x - 0.08, x + 0.08, y - 0.4, y + h, z - 0.08, z + 0.08)


# ------------------------------------------------------------------ places
def east(K):
    """Fence along the old entrance street; both roads end at closed gates between rendered posts."""
    for p in FENCE[:2]: street_fence(K, p)
    street_fence(K, FENCE[2])
    x = 170.8; Y = lambda z: float(level(x, z)) if z > 17.2 else -1.5; z = (17.55, 22.95, 23.55, 28.35)
    for v in (17.55, 23.25, 28.42): pier(K, x, v, Y(max(v, 17.6)) if v < 28.4 else -1.5)
    for a, b, wick in ((17.80, 22.99, True), (23.51, 28.16, False)):
        m = (a + b) / 2; hang(K, sheet_leaf, (x, a), (x, m - 0.03), -1.5, 2.06, wicket=wick); hang(K, sheet_leaf, (x, b), (x, m + 0.03), -1.5, 2.06); lock(K, (x, m), -1.5 + 1.42, (-1, 0))
        col(K, x - 0.1, x + 0.1, -2.0, 0.9, a - 0.1, b + 0.1)
    # gate of the garden road
    x = 158.8
    for v in (-74.45, -69.15): steel_post(K, x, v, -1.5, 2.12)
    m = -71.8; hang(K, spear_leaf, (x, -74.34), (x, m - 0.03), -1.5, 2.0); hang(K, spear_leaf, (x, -69.26), (x, m + 0.03), -1.5, 2.0); lock(K, (x, m), -1.5 + 1.0, (-1, 0)); col(K, x - 0.1, x + 0.1, -2.0, 0.9, -74.5, -69.1)


def exit_gate(K):
    """End of the exit road on Central Avenue: guard house, lift gate with its arm up, both leaves of the gate folded back."""
    y = -1.5; x0, x1, z0, z1 = -223.60, -217.62, 180.05, 184.70; K.group = "barriers"; f, H = y + 0.12, 2.45
    # guard house: outline from the satellite view, a pale rim round a grey deck; walls, door and windows are an estimate
    S, N, W, E = Face(K, (x0, f, z1), "Z"), Face(K, (x1, f, z0), "z"), Face(K, (x0, f, z0), "x"), Face(K, (x1, f, z1), "X"); w, d = x1 - x0, z1 - z0
    win = dict(S=[(0.7, 2.1, 0.95, 2.05)], N=[(0.6, 2.2, 0.95, 2.05)], W=[], E=[(0.45, 1.95, 0.95, 2.05), (3.1, 3.95, 0.02, 2.08)])
    for F, k, m in ((S, "S", w), (N, "N", w), (W, "W", d), (E, "E", d)): wall_with_openings(K, F, "bar_wall", 0, m, -0.6, H, win[k], 0.10)
    K.box("bar_band", x0 - 0.30, x1 + 0.30, f + H, f + H + 0.32, z0 - 0.30, z1 + 0.30, "Y"); r = 0.22; a, b, c, e, t = x0 - 0.30, x1 + 0.30, z0 - 0.30, z1 + 0.30, f + H + 0.32
    for q in ([(a, c), (b, c), (b, c + r), (a, c + r)], [(a, e - r), (b, e - r), (b, e), (a, e)], [(a, c + r), (a + r, c + r), (a + r, e - r), (a, e - r)], [(b - r, c + r), (b, c + r), (b, e - r), (b - r, e - r)]): K.poly("bar_band", [(u, t, v) for u, v in q], (0, 1, 0))
    a, b, c, e = a + r, b - r, c + r, e - r; K.poly("bar_deck", [(a, t - 0.14, c), (b, t - 0.14, c), (b, t - 0.14, e), (a, t - 0.14, e)], (0, 1, 0))
    for p, q, n in (((a, c), (b, c), (0, 0, 1)), ((a, e), (b, e), (0, 0, -1)), ((a, c), (a, e), (1, 0, 0)), ((b, c), (b, e), (-1, 0, 0))): K.poly("bar_band", [(p[0], t - 0.14, p[1]), (q[0], t - 0.14, q[1]), (q[0], t, q[1]), (p[0], t, p[1])], n)
    fine(K)
    for F, k in ((S, "S"), (N, "N"), (E, "E")):
        for p, q, v0, v1 in win[k]:
            if v0 < 0.5: F.quad("bar_door", p, q, v0, v1, -0.10); F.box("bar_steel", q - 0.12, q - 0.08, 0.98, 1.04, -0.10, -0.04)
            else: window(K, F, p, q, v0, v1, 2, 1, "bar_frame", "bar_glass", 0.09, 0.05, "bar_band")
    col(K, x0, x1, y - 0.5, y + 2.9, z0, z1)
    # lift gate: cabinet on a plinth, counterweight, arm of 3 m with red bands, fork on the other side
    K.group = "barriers"; bx, bz = -217.20, 183.20; K.box("bar_plinth", bx - 0.22, bx + 0.22, y - 0.3, y + 0.10, bz - 0.24, bz + 0.24, "y"); K.box("bar_box", bx - 0.16, bx + 0.16, y + 0.10, y + 1.02, bz - 0.17, bz + 0.17, "y"); K.box("bar_red", bx - 0.165, bx + 0.165, y + 0.86, y + 0.94, bz - 0.175, bz + 0.175, "yY")
    fine(K); g = math.radians(84); P = lambda u, v: (bx + u * math.cos(g) - v * math.sin(g), y + 0.90 + u * math.sin(g) + v * math.cos(g)); zz = bz + 0.21; n = 8
    K.cyl("bar_steel", (bx, bz + 0.17), 0.001, y + 0.9, y + 0.901, 4)
    def arm(m, u0, u1, h, t0, t1):
        q = [P(u0, -h), P(u1, -h), P(u1, h), P(u0, h)]
        for z, s in ((t0, -1), (t1, 1)): K.poly(m, [(a, b, z) for a, b in q], (0, 0, s))
        for (a, b), (c, e) in zip(q, q[1:] + q[:1]): K.poly(m, [(a, b, t0), (c, e, t0), (c, e, t1), (a, b, t1)], (a + c - q[0][0] - q[2][0], b + e - q[0][1] - q[2][1], 0))
    arm("bar_dark", -0.55, 0.10, 0.075, zz - 0.035, zz + 0.045)
    for i in range(n): arm("bar_white" if i % 2 else "bar_red", 0.10 + 2.95 * i / n, 0.10 + 2.95 * (i + 1) / n, 0.045, zz - 0.012, zz + 0.022)
    col(K, bx - 0.22, bx + 0.22, y - 0.3, y + 1.5, bz - 0.24, bz + 0.28)
    # gate: posts at the corner of the guard house and at the fence of the School of Management, leaves folded back
    steel_post(K, -217.95, 186.0, y, 2.1); steel_post(K, -213.62, 186.0, y, 2.1)
    hang(K, spear_leaf, (-217.95, 186.12), (-220.05, 186.30), y, 2.0); hang(K, spear_leaf, (-213.50, 186.12), (-211.42, 186.42), y, 2.0)


def field_road(K):
    """Two leaves that stand open at the junction behind the open field."""
    y = float(level(-169.8, -200.7)); a, b = np.array((-173.05, -198.35)), np.array((-166.45, -203.20)); u = (b - a) / np.linalg.norm(b - a); v = np.array((-u[1], u[0])) if np.dot((-u[1], u[0]), (-1, -1)) > 0 else np.array((u[1], -u[0]))
    for p, s in ((a, 1), (b, -1)): steel_post(K, *p, y, 2.1); q = p + v * 0.10; hang(K, bar_leaf, tuple(q), tuple(q + v * 3.55 - u * s * 0.35), y, 1.95, h=1.95, m="bar_spear")


def ministers(K):
    """Side gate from the exit road into the Ministers' yard, a short piece of the pink fence beside it, and the gate of the west drive."""
    x = -225.35; y = float(level(x, 85.0)); K.group = "barriers"
    for z in (78.80, 82.55, 86.30): K.box("bar_pink", x - 0.14, x + 0.14, y - 0.6, y + 1.55, z - 0.14, z + 0.14, "yY"); K.box("bar_pink", x - 0.175, x + 0.175, y + 1.55, y + 1.61, z - 0.175, z + 0.175); col(K, x - 0.16, x + 0.16, y - 0.6, y + 1.9, z - 0.16, z + 0.16)
    K.box("bar_pink", x - 0.08, x + 0.08, y - 0.6, y + 0.30, 78.94, 82.41, "yzZ"); col(K, x - 0.1, x + 0.1, y - 0.6, y + 1.9, 78.5, 82.5)
    with lay(K, (x, 78.94), (x, 82.41)), K.transform(lambda u, h, v: (u, h + 0.30, v)): bar_leaf(K, 3.47, y - 0.05, 1.18, "bar_pinkbar", 0.24, 0.011, 0.5)
    m = 84.42; hang(K, bar_leaf, (x, 82.76), (x, m - 0.03), y - 0.14 + 0.06, 1.6, h=1.6, m="bar_pinkbar"); hang(K, bar_leaf, (x, 86.09), (x, m + 0.03), y - 0.14 + 0.06, 1.6, h=1.6, m="bar_pinkbar"); lock(K, (x, m), y + 0.9, (1, 0)); col(K, x - 0.1, x + 0.1, y - 0.6, y + 1.9, 82.5, 86.4)
    y = -1.5; z = 184.45; a, b = -321.05, -312.75; fine(K)
    for u in np.arange(a + 0.05, b, 0.175): K.box("bar_dark", u - 0.013, u + 0.013, y + 0.16, y + 2.2, z - 0.007, z + 0.007, "yY")
    K.group = "barriers"
    for v in (0.12, 1.1, 2.15): K.box("bar_dark", a, b, y + v, y + v + 0.06, z - 0.03, z + 0.03)
    for u in (a, (a + b) / 2, b - 0.06): K.box("bar_dark", u, u + 0.06, y + 0.12, y + 2.21, z - 0.03, z + 0.03, "yY")
    K.box("bar_steel", a - 0.3, b + 0.3, y - 0.01, y + 0.018, z - 0.03, z + 0.03, "y"); col(K, a - 0.3, b + 0.3, y - 0.3, y + 2.4, z - 0.1, z + 0.1); col(K, -252.2, -244.6, y - 0.3, y + 2.4, z - 0.1, z + 0.1)
    fine(K)
    for u in (a + 0.8, b - 0.8): K.cyl("bar_dark", (u, z), 0.055, y + 0.02, y + 0.12, 10)


def management_back(K):
    """Back way between the yard of the School of Management and the Lokal: the opening is in the fence, the leaves stand open."""
    y = float(level(-134.2, 115.2)); z = 115.25
    for a, s in ((-136.78, -0.04), (-131.36, -0.10)): hang(K, bar_leaf, (a, z), (a + s, z - 2.55), y, 2.0, h=2.0, m="bar_cream", pitch=0.135, w=0.016)


def road_ends(K, D):
    """White crowd barriers, as the university uses them, where a road runs on beyond the model. Nothing shows how these places look."""
    for pts in ([(-164.45, -195.75), (-165.15, -199.9), (-166.7, -203.9)], [(-264.9, -236.0), (-277.2, -236.0)], [(-280.9, -227.9), (-282.95, -223.1)]):
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b); n = max(1, round(L / 2.08)); d = math.atan2(b[1] - a[1], b[0] - a[0]); g, K.group = K.group, "COL"
            for i in range(n): x, z = a[0] + (b[0] - a[0]) * (i + 0.5) / n, a[1] + (b[1] - a[1]) * (i + 0.5) / n; D.put("barrier_white", x, z, -d + 0.03 * (-1) ** i)
            K.group = g; y = float(level(*a))
            with lay(K, a, b): col(K, -0.1, L + 0.1, y - 0.5, y + 1.9, -0.12, 0.12)


def build(K, D):
    east(K); exit_gate(K); field_road(K); ministers(K); management_back(K); road_ends(K, D)

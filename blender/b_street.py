"""Vehicles, street lamps, poles with their wires, flags, signs and small street furniture.

Cars, motorcycles and traffic stand where the satellite view shows them (read off by eye on a 2 to 5 m grid), lamps and poles where their
shadows or photographs put them. hires(kind) and web(kind) return the models behind D.put(kind, ...); every kind faces south at yaw 0.
"""
import math
import os
import random

import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

import look
import parts
import vehicles as V
from vehicles import TAU, Model, Shell, bspline, capsule, fn, sd_poly, smax, smin, soft, step, turn, unit

for _n, _f, _c, _o in (
    ("st_galv", "metal", "#90959a", dict(dirt=0.5)), ("st_concrete", "castcrete", "#a49e93", dict(dirt=0.9, streak=0.9)), ("st_plinth", "concrete", "#a9a398", dict(dirt=0.8)), ("st_beige", "stucco", "#cdb799", dict(dirt=0.7, streak=0.7)),
    ("st_yellow", "metal", "#e2a91a", dict(dirt=0.35, rust=0.12)), ("st_black", "metal", "#1b1c1e", dict(dirt=0.3)), ("st_white", "metal", "#dddcd6", dict(dirt=0.4, rust=0.08)), ("st_bin", "plastic", "#214a36", dict(dirt=0.7)), ("st_rubber", "plastic", "#1a1a1b", {}),
    ("st_orange", "plastic", "#d8531b", dict(dirt=0.4)), ("st_band", "plastic", "#dcdddb", dict(dirt=0.3)), ("st_paper", "plain", "#d3d0c4", {}), ("st_clay", "plastic", "#6d4a39", {}), ("st_tank", "metal", "#8f9793", dict(dirt=0.6, rust=0.12)),
    ("st_steel", "metal", "#767b80", dict(dirt=0.6, rust=0.15)), ("st_cable", "plastic", "#141415", {}), ("st_wire", "plastic", "#3a3b3d", {}), ("st_bag", "plastic", "#0f1011", {}), ("st_boardgreen", "metal", "#0b5a37", dict(dirt=0.2)), ("st_red", "metal", "#a81a1c", dict(dirt=0.3)), ("st_slat", "wood", "#7a5a3e", {}),
    ("st_ball", "plastic", "#e8b01c", {}), ("st_ballblue", "plastic", "#1c2f80", {}), ("st_chair", "plastic", "#efede6", dict(dirt=0.25, streak=0)),
): look.define(_n, _f, _c, **_o)
_look = {}


def mats(n):
    """Cycles material for a name from look.py or from the vehicle list."""
    if n not in look.SPEC: return V.surface(n)
    try: _look[n].name
    except (KeyError, ReferenceError): _look[n] = look.cycles(n)
    return _look[n]


# ------------------------------------------------------------------ lamps
def cobra(M, p, d, size=1.0, tilt=0.10):
    """Road lamp head that points along the flat direction d, clear bowl below."""
    d = np.array([d[0], d[1], tilt], float); d = unit(d); s = unit(np.cross(d, (0, 0, 1.0))); u = np.cross(s, d); t = np.arange(14) * TAU / 14; rings = []
    for a, w, h in ((0, 0.032, 0.030), (0.09, 0.042, 0.040), (0.20, 0.095, 0.058), (0.36, 0.132, 0.068), (0.52, 0.120, 0.058), (0.62, 0.070, 0.034), (0.655, 0.012, 0.008)):
        z = np.sin(t); rings.append(np.array(p) + size * (d * a + s * (w * np.cos(t))[:, None] + u * (h * np.where(z > 0, z, z * 0.45))[:, None]))
    M.loft("st_galv", rings, caps=False); c = np.array(p) + size * (d * 0.40 - u * 0.022); q = np.linspace(0, math.pi / 2, 5); M.loft("globe", [c + size * (d * (0.150 * math.cos(a) * np.cos(t))[:, None] + s * (0.098 * math.cos(a) * np.sin(t))[:, None] - u * 0.062 * math.sin(a)) for a in q], caps=False)


def pole(M, h, r0=0.062, r1=0.038, mat="st_galv", plinth=0.32, seg=14):
    if plinth: M.box("st_plinth", (-0.19, -0.19, -0.25), (0.19, 0.19, plinth), 0.02); M.box("st_galv", (-0.13, -0.13, plinth), (0.13, 0.13, plinth + 0.014)); [M.lathe("st_steel", [(0, 0.035), (0.011, 0.033), (0.011, 0)], (x, y, plinth + 0.014), (0, 0, 1), 6) for x in (-0.095, 0.095) for y in (-0.095, 0.095)]
    M.tube(mat, [(0, 0, plinth), (0, 0, h * 0.5), (0, 0, h)], [r0, (r0 + r1) / 2, r1], seg); M.lathe(mat, [(0, 0.035), (r1 * 0.7, 0.026), (r1 * 1.12, 0.004), (r1 * 1.12, -0.03)], (0, 0, h), (0, 0, 1), seg)


def lamp_double(h=5.9, reach=1.75, arms=(1, -1)):
    """Grey road lamp of the drive and the staff car park, arms rising to both sides."""
    M = Model(); pole(M, h)
    for s in arms:
        q = bspline([(0, 0, h - 0.36), (s * 0.45, 0, h - 0.22), (s * 1.05, 0, h - 0.02), (s * reach, 0, h + 0.05)], 12); M.tube("st_galv", q, np.linspace(0.027, 0.021, 12), 8); cobra(M, q[-1] - (s * 0.03, 0, 0), (s, 0), 1.0, 0.04); M.tube("st_galv", [(0, 0, h - 0.62), (s * 0.40, 0, h - 0.245)], 0.012, 6)
    M.box("st_steel", (-0.052, -0.085, 1.05), (0.052, -0.055, 1.33), 0.006); return M


def lamp_curved():
    """School of Management type: the pole bends over into the arm, two LED panels, striped foot."""
    M = Model(); q = bspline([(0, 0, 0.0), (0, 0, 1.6), (0, 0, 3.4), (0.02, 0, 4.7), (0.30, 0, 5.75), (0.95, 0, 6.35), (1.35, 0, 6.55)], 30); M.tube("st_galv", q, np.linspace(0.075, 0.030, 30), 14); M.box("st_plinth", (-0.24, -0.24, -0.25), (0.24, 0.24, 0.05), 0.01)
    for i in range(4): M.box("st_yellow" if i % 2 else "st_black", (-0.21, -0.21, 0.05 + i * 0.165), (0.21, 0.21, 0.05 + (i + 1) * 0.165), 0.0)       # square block, 0.5 m high at the size it is placed
    for i in range(8): M.lathe("st_yellow" if i % 2 == 0 else "st_black", [(0.0785, 0.71 + i * 0.18), (0.0785, 0.89 + i * 0.18)], (0, 0, 0), (0, 0, 1), 16)
    d = unit(q[-1] - q[-3]); R = turn("y", -math.degrees(math.atan2(d[2], d[0]))); i = M.mark(); M.box("st_black", (-0.02, -0.045, -0.03), (0.16, 0.045, 0.03), 0.012)
    for a in (0.17, 0.44): M.box("st_black", (a, -0.125, -0.022), (a + 0.25, 0.125, 0.030), 0.018); M.box("globe", (a + 0.02, -0.105, -0.026), (a + 0.23, 0.105, -0.021)); [M.box("st_black", (a + 0.03 + j * 0.032, -0.10, 0.030), (a + 0.036 + j * 0.032, 0.10, 0.048)) for j in range(7)]
    M.move(i, R, q[-1]); return M


def lamp_globe(h=2.72, d=0.42):
    """Slender post with a clear acrylic ball, as in the rotunda bed and on the median of the avenue."""
    M = Model(); M.tube("st_galv", [(0, 0, -0.2), (0, 0, h - d - 0.10)], [0.036, 0.030], 12); z = h - d; M.lathe("st_black", [(0.030, -0.13), (0.034, -0.12), (0.034, -0.05), (0.075, -0.02), (0.090, 0.018), (0.072, 0.022), (0, 0.022)], (0, 0, z), (0, 0, 1), 18); t = np.linspace(-1.22, math.pi / 2, 15); M.lathe("globe", [(max(0, d / 2 * math.cos(a)), z + d / 2 + d / 2 * math.sin(a) - 0.008) for a in t], (0, 0, 0), (0, 0, 1), 28)
    M.lathe("st_band", [(0.014, 0.02), (0.016, 0.09), (0.034, 0.14), (0.036, 0.18), (0.020, 0.22), (0, 0.23)], (0, 0, z), (0, 0, 1), 14); return M


def lamp_twin(h=3.05):
    """White post with two dark domed lanterns and a floodlight, along the wall in front of the Main Building."""
    M = Model(); M.tube("st_white", [(0, 0, -0.1), (0, 0, h)], [0.045, 0.036], 12); M.lathe("st_white", [(0.046, 0.0), (0.085, 0.0), (0.085, 0.05), (0.048, 0.10)], (0, 0, 0), (0, 0, 1), 14)
    for s in (1, -1): M.tube("st_white", bspline([(0, 0, h - 0.10), (s * 0.12, 0, h + 0.02), (s * 0.30, 0, h + 0.02), (s * 0.30, 0, h + 0.10)], 9), 0.016, 7); M.lathe("st_black", [(0.030, 0.10), (0.050, 0.12), (0.165, 0.34), (0.215, 0.355), (0.205, 0.385), (0.130, 0.455), (0.045, 0.490), (0, 0.495)], (s * 0.30, 0, h), (0, 0, 1), 20); M.lathe("globe", [(0.046, 0.125), (0.155, 0.335)], (s * 0.30, 0, h), (0, 0, 1), 20)
    M.box("st_black", (-0.10, -0.16, h - 0.74), (0.10, -0.06, h - 0.60), 0.012); M.box("globe", (-0.085, -0.163, h - 0.725), (0.085, -0.159, h - 0.615)); M.tube("st_black", [(0, 0, h - 0.67), (0, -0.08, h - 0.67)], 0.012, 6); return M


# ------------------------------------------------------------------ utility poles
def side_arms(M, z, r, deg, reach=1.45, gap=0.10, pins=2):
    """Pair of steel channels that stick out to one side, with two braces, as on the poles by the Lokal."""
    i = M.mark()
    for y in (-r - 0.02, r + 0.02): M.box("st_steel", (-0.16, y - 0.022, z - 0.05), (reach, y + 0.022, z + 0.05), 0.004); M.tube("st_steel", [(reach - 0.22, y, z - 0.04), (0.10, y * 0.9, z - 0.98)], 0.013, 5)
    M.box("st_steel", (reach - 0.10, -r - 0.04, z - 0.03), (reach - 0.05, r + 0.04, z + 0.03)); M.lathe("st_steel", [(r + 0.012, -0.04), (r + 0.012, 0.04)], (0, 0, z - 0.98), (0, 0, 1), 14)
    for k in range(pins): x = reach - 0.12 - k * (reach - 0.45) / max(1, pins - 1); M.tube("st_steel", [(x, 0, z + 0.0), (x, 0, z + 0.14)], 0.010, 5); M.lathe("st_clay", [(0.018, 0.10), (0.050, 0.11), (0.052, 0.13), (0.030, 0.145), (0.045, 0.165), (0.045, 0.185), (0.026, 0.20), (0.030, 0.225), (0, 0.235)], (x, 0, z), (0, 0, 1), 12)
    M.move(i, turn("z", deg))


def transformer(M, z, r, deg):
    """Drum transformer hung on the pole with bushings, lifting lugs and a dangling lead."""
    i = M.mark(); x = r + 0.36; M.lathe("st_tank", [(0, -0.42), (0.255, -0.42), (0.265, -0.40), (0.265, 0.36), (0.282, 0.365), (0.282, 0.395), (0.245, 0.425), (0, 0.455)], (x, 0, z), (0, 0, 1), 26); [M.box("st_tank", (r - 0.03, -0.06, z + k - 0.04), (x - 0.22, 0.06, z + k + 0.04), 0.004) for k in (-0.24, 0.22)]
    M.lathe("st_clay", [(0.030, 0.42), (0.052, 0.45), (0.030, 0.47), (0.052, 0.51), (0.030, 0.53), (0.050, 0.57), (0.028, 0.60), (0.012, 0.66), (0, 0.665)], (x + 0.05, 0.02, z), (0, 0, 1), 12)
    for a in (-0.5, 0.0, 0.5): c = np.array((x + 0.262 * math.cos(a), 0.262 * math.sin(a), z + 0.22)); d = np.array((math.cos(a), math.sin(a), 0)); M.lathe("st_clay", [(0.030, 0), (0.030, 0.05), (0.014, 0.06), (0.010, 0.10), (0, 0.102)], c, d, 10); M.tube("st_cable", bspline([c + d * 0.09, c + d * 0.22 - (0, 0, 0.10), c + d * 0.16 - (0, 0, 0.62), (r + 0.16, 0.10 * a, z - 0.95), (r + 0.02, 0, z - 1.25)], 16), 0.009, 5)
    M.move(i, turn("z", deg))


def coil(M, z, r, deg, R=0.30, n=6, seed=1):
    """Spare cable rolled up and tied to the pole."""
    rnd = random.Random(seed); i = M.mark(); t = np.linspace(0, n * TAU, n * 22); w = R * (1 + 0.07 * np.sin(t * 0.37 + rnd.random() * 6)); M.tube("st_cable", np.stack([r + 0.05 + 0.030 * np.sin(t * 0.83), w * np.sin(t), z + w * np.cos(t) * 1.08], 1), 0.011, 5); M.move(i, turn("z", deg))


def utility_pole(h=11.5, r0=0.175, r1=0.105, kind="t", seed=0):
    """Round spun-concrete pole. `kind`: t transformer and low arm, x crossed double arms, c telecom pole with clamps and coils,
    m several cross arms, s tall pole with one long side arm."""
    M = Model(); rnd = random.Random(seed); M.tube("st_concrete", [(0, 0, z) for z in np.linspace(-0.4, h, 7)], np.linspace(r0, r1, 7), 22); R = lambda z: r0 + (r1 - r0) * z / h
    if kind == "t": low = h > 12; za, zb, zc = (8.0, 5.9, 5.3) if low else (h - 2.3, h - 4.7, h - 5.3); transformer(M, za, R(za), 180); side_arms(M, zb, R(zb), 0, 1.25); coil(M, zc, R(zc), 200, 0.34, 7, seed)
    if kind == "x": side_arms(M, 5.35, R(5.35), 200, 1.5); side_arms(M, 5.0, R(5.0), -35, 1.4)
    z = h - 0.45      # three primary conductors on a cross arm at the top
    M.box("st_steel", (-0.05, -1.05, z - 0.05), (0.05, 1.05, z + 0.05), 0.004); [M.tube("st_steel", [(0.03, s * 0.75, z - 0.03), (0.05, s * 0.06, z - 0.62)], 0.012, 5) for s in (1, -1)]
    for y in (-0.95, 0.0, 0.95): b = z + 0.05 if y else h; M.lathe("st_clay", [(0.012, 0.0), (0.012, 0.10), (0.055, 0.11), (0.058, 0.14), (0.032, 0.155), (0.050, 0.18), (0.050, 0.20), (0.028, 0.22), (0.032, 0.25), (0, 0.26)], (0, y, b), (0, 0, 1), 12)
    for z in (h - 5.0, h - 4.5, h - 6.1): M.lathe("st_steel", [(R(z) + 0.002, z - 0.03), (R(z) + 0.010, z - 0.028), (R(z) + 0.010, z + 0.028), (R(z) + 0.002, z + 0.03)], (0, 0, 0), (0, 0, 1), 18)
    if kind == "s": side_arms(M, h - 2.1, R(h - 2.1), 200, 2.5)
    if kind == "m":       # several levels of arms, as on the pole beside the annex
        for q, y in ((90, h - 1.9), (0, h - 2.9), (90, h - 3.7), (0, h - 4.6)): i = M.mark(); M.box("st_steel", (-0.05, -0.95, y - 0.05), (0.05, 0.95, y + 0.05), 0.004); [M.lathe("st_clay", [(0.012, 0.0), (0.012, 0.06), (0.055, 0.07), (0.032, 0.115), (0.050, 0.14), (0, 0.20)], (0, s * u, y + 0.05), (0, 0, 1), 10) for s in (1, -1) for u in (0.45, 0.85)]; M.move(i, turn("z", q))
    if kind == "c": [coil(M, h - 5.4 - 0.35 * j, R(h - 5.5), 90 + 150 * j, 0.26 + 0.05 * j, 5 + j, seed + j) for j in range(2)]; [M.box("st_black", (R(h - 5) + 0.01, y, h - 5.2), (R(h - 5) + 0.13, y + 0.16, h - 4.85), 0.02) for y in (-0.22, 0.05)]; M.tube("st_black", [(-R(h - 6) - 0.06, -0.24, h - 6.0), (-R(h - 6) - 0.06, 0.28, h - 6.02)], 0.075, 12)
    # conduit with a meter box, and what people paste on poles at eye level
    M.tube("st_galv", [(0.02, -R(2) - 0.03, 0.0), (0.02, -R(5) - 0.03, h - 6.0)], 0.022, 7); M.box("st_galv", (-0.13, -R(1.7) - 0.17, 1.55), (0.15, -R(1.7) - 0.02, 1.95), 0.01)
    for z, a, w, k in ((2.15, 0.4, 0.55, 0.38), (1.62, 0.9, 0.42, 0.30), (2.62, 0.1, 0.36, 0.26)):
        if rnd.random() < 0.75: t = np.linspace(a, a + w / R(z), 7) + rnd.random() * 0.6; q = np.stack([np.sin(t), np.cos(t)], 1) * (R(z) + 0.003); M.loft("st_paper", [np.column_stack([q, np.full(7, z)]), np.column_stack([q, np.full(7, z + k)])], caps=False, closed=False)
    return M


def corner_mast(h=18.0):
    """Tall square mast at the south-west corner of the Lokal's lot; its height comes from its shadow."""
    M = Model(); t = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float); M.flat("st_beige", [q for z0, z1 in zip(np.linspace(-0.3, h, 7)[:-1], np.linspace(-0.3, h, 7)[1:]) for a, b in zip(t, np.roll(t, -1, 0)) for q in [[(*(a * (0.225 - 0.005 * z0)), z0), (*(b * (0.225 - 0.005 * z0)), z0), (*(b * (0.225 - 0.005 * z1)), z1), (*(a * (0.225 - 0.005 * z1)), z1)]]]); M.box("st_beige", (-0.15, -0.15, h - 0.01), (0.15, 0.15, h + 0.03))
    for z in (15.0, 15.7): M.box("st_steel", (-0.85, -0.20, z - 0.04), (0.85, -0.14, z + 0.04), 0.004); [M.box("st_galv", (x - 0.09, -0.34, z - 0.45), (x + 0.09, -0.21, z + 0.45), 0.03) for x in (-0.72, 0.72)]
    M.box("st_galv", (0.24, -0.16, 1.15), (0.36, 0.14, 1.70), 0.01); M.tube("st_galv", [(0.27, 0.0, 1.70), (0.25, 0.0, 8.0)], 0.022, 6); return M


# ------------------------------------------------------------------ barriers, bins, signs
def barrier_yellow():
    """Welded steel caution frame of the Lokal road: yellow sheet between two black legs on splayed feet. The sticker is unreadable in the photo."""
    M = Model(); w, h = 0.29, 1.02
    for s in (1, -1): x = s * w; M.tube("st_yellow", [(x, 0, 0.42), (x, 0, h)], 0.013, 8); M.tube("st_black", [(x, 0, 0.0), (x, 0, 0.42)], 0.013, 8); M.box("st_black", (x - 0.014, -0.38, 0.0), (x + 0.014, 0.38, 0.022)); [M.tube("st_black", [(x, k * 0.33, 0.02), (x, 0, 0.40)], 0.007, 5) for k in (1, -1)]
    M.tube("st_yellow", [(-w, 0, h), (w, 0, h)], 0.013, 8); M.tube("st_yellow", [(-w, 0, 0.80), (w, 0, 0.80)], 0.011, 6); M.box("st_yellow", (-w, -0.003, 0.42), (w, 0.003, 0.80))
    for s in (1, -1): y = s * 0.0045; q = [(-0.07, y, 0.49), (0.07, y, 0.49), (0.07, y, 0.73), (-0.07, y, 0.73)]; M.flat("img_sticker", [q if s < 0 else q[::-1]], [(0, 0), (1, 0), (1, 1), (0, 1)] if s < 0 else [(0, 1), (1, 1), (1, 0), (0, 0)])
    return M


def barrier_white(w=1.05, h=1.05):
    """White crowd barrier of steel tube."""
    M = Model(); q = bspline([(-w, 0, 0.0), (-w, 0, 0.55), (-w, 0, h), (-w + 0.12, 0, h), (0, 0, h), (w - 0.12, 0, h), (w, 0, h), (w, 0, 0.55), (w, 0, 0.0)], 40); M.tube("st_white", q, 0.019, 8); M.tube("st_white", [(-w, 0, 0.24), (w, 0, 0.24)], 0.015, 7)
    for x in np.linspace(-w, w, 14)[1:-1]: M.tube("st_white", [(x, 0, 0.24), (x, 0, h)], 0.008, 6)
    for s in (1, -1): M.tube("st_white", [(s * (w - 0.15), -0.28, 0.012), (s * (w - 0.15), 0.28, 0.012)], 0.015, 6); M.tube("st_white", [(s * (w - 0.15), 0, 0.012), (s * (w - 0.15), 0, 0.24)], 0.014, 6)
    return M


def cone():
    M = Model(); M.box("st_rubber", (-0.19, -0.19, 0), (0.19, 0.19, 0.035), 0.012); r = lambda z: 0.135 - 0.108 * (z - 0.035) / 0.665
    for m, a, b, o in (("st_orange", 0.035, 0.34, 0), ("st_band", 0.34, 0.48, 0.001), ("st_orange", 0.48, 0.56, 0), ("st_band", 0.56, 0.62, 0.001), ("st_orange", 0.62, 0.70, 0)): M.lathe(m, [(r(a) + o, a), (r(b) + o, b)], (0, 0, 0), (0, 0, 1), 24)
    M.lathe("st_orange", [(0.027, 0.70), (0.022, 0.705), (0.018, 0.69)], (0, 0, 0), (0, 0, 1), 16); return M


def wheeled_bin(bag=False, seed=0):
    """Green 240 litre bin, some with full bags on top (roam_2.jpg)."""
    M = Model(); F = lambda P: smax(smax(np.abs(P[:, 0]) - 0.225 - 0.075 * (P[:, 2] / 0.95), np.abs(P[:, 1] + 0.02) - 0.235 - 0.095 * (P[:, 2] / 0.95), 0.05), np.abs(P[:, 2] - 0.50) - 0.45, 0.03); M.blob("st_bin", F, (-0.36, -0.42, 0.0), (0.36, 0.40, 1.0), 0.045); M.box("st_bin", (-0.305, -0.365, 0.915), (0.305, 0.335, 0.965), 0.014)
    for x in (-0.16, 0, 0.16): M.box("st_bin", (x - 0.012, -0.352, 0.28), (x + 0.012, -0.300, 0.88), 0.006)
    L = lambda P: smax(smax(np.abs(P[:, 0]) - 0.305, np.abs(P[:, 1]) - 0.365, 0.06), np.abs(P[:, 2] - 0.995 - 0.05 * (1 - (P[:, 1] / 0.37) ** 2)) - 0.028, 0.02); M.blob("st_bin", L, (-0.36, -0.42, 0.93), (0.36, 0.42, 1.10), 0.04)
    M.tube("st_bin", [(-0.25, 0.40, 0.985), (0.25, 0.40, 0.985)], 0.017, 8); [M.box("st_bin", (x - 0.012, 0.32, 0.955), (x + 0.012, 0.41, 1.0)) for x in (-0.24, 0, 0.24)]; M.tube("st_black", [(-0.26, 0.25, 0.10), (0.26, 0.25, 0.10)], 0.011, 6)
    for s in (1, -1): M.lathe("st_rubber", [(0, 0.028), (0.045, 0.026), (0.075, 0.030), (0.098, 0.024), (0.100, 0), (0.098, -0.024), (0.075, -0.030), (0, -0.028)], (s * 0.275, 0.25, 0.10), (1, 0, 0), 22)
    if bag:      # slack plastic: creases run towards the knot and the bag sags over the lid
        rnd = np.random.default_rng(seed); ph = rnd.random(6) * 6
        def F(P):
            d = 9.0
            for c, r, k in (((-0.09, -0.04), 0.215, 0.24), ((0.15, 0.06), 0.165, 0.19)):
                x, y, z = P[:, 0] - c[0], P[:, 1] - c[1], P[:, 2] - 1.02; q = np.arctan2(y, x); h = np.clip(z / k, 0, 1.4); w = r * np.sqrt(np.clip(1.05 - (h - 0.32) ** 2 * 1.55, 0.02, 1)); pleat = np.abs(np.sin(q * 6.5 + ph[0] + 2.2 * h)) * 0.55 + np.abs(np.sin(q * 11 + ph[1] - 3 * h)) * 0.3 + np.abs(np.sin(z * 34 + 3 * np.sin(q * 3 + ph[2]))) * 0.35
                d = np.minimum(d, smax(np.hypot(x, y) - w + 0.030 * pleat * (0.4 + h), np.abs(z - k * 0.47) - k * 0.55, 0.05))
            return d * 0.7
        M.blob("st_bag", F, (-0.38, -0.34, 0.98), (0.38, 0.32, 1.36), 0.016 if not V.LIGHT[0] else 0.04)
        for c, z in (((-0.09, -0.04), 1.255), ((0.15, 0.06), 1.205)): M.tube("st_bag", [(*c, z - 0.03), (c[0] + 0.01, c[1], z + 0.03), (c[0] + 0.035, c[1] + 0.02, z + 0.075)], [0.030, 0.014, 0.030], 7)
    return M


def bench():
    """Slatted bench on two cast frames."""
    M = Model()
    for x in (-0.68, 0.68): M.tube("st_black", bspline([(x, -0.22, 0), (x, -0.21, 0.24), (x, -0.20, 0.41), (x, 0.02, 0.41), (x, 0.20, 0.42), (x, 0.25, 0.62), (x, 0.30, 0.84)], 16), 0.019, 8); M.tube("st_black", [(x, 0.18, 0.41), (x, 0.26, 0)], 0.019, 8)
    for i in range(5): M.box("st_slat", (-0.80, -0.215 + i * 0.090, 0.430), (0.80, -0.140 + i * 0.090, 0.456), 0.006)
    for i in range(3): j = M.mark(); M.box("st_slat", (-0.80, -0.013, -0.036), (0.80, 0.013, 0.036), 0.006); M.move(j, turn("x", -13), (0, 0.232 + i * 0.026, 0.545 + i * 0.105))
    return M


def monobloc():
    """Armless white stacking chair, as it stands in the lobby and round the covered court. The seat is 0.43 m high, its front edge 0.21 m before the origin."""
    M = Model(); c = "st_chair"; P = lambda x, y, z: np.array((x, -y, z))                                # y towards the front, which looks south

    def plate(q, t=0.010):
        """Curved strip of two rows of points, seen from both sides, with its edges closed."""
        a, b = (np.array([P(*v) for v in r]) for r in q)
        if not V.LIGHT[0] and len(a) != 2:      # moulded in one piece: soft bends and round edges
            a, b = bspline(a, 14), bspline(b, 14)
        if not V.LIGHT[0]: d = unit(np.gradient(a, axis=0)); e = unit(b - a); m = unit(np.cross(d, e)) * t / 2; r = e * t * 0.4; return M.loft(c, np.stack([a + m + r, a, a - m + r, b - m - r, b, b + m - r], 1))
        n = np.cross(a[1] - a[0], b[0] - a[0]); n = unit(n) * t / 2; F = []
        for i in range(len(a) - 1): u, v, w, x = a[i], a[i + 1], b[i + 1], b[i]; F += [[u + n, v + n, w + n, x + n], [x - n, w - n, v - n, u - n], [u - n, v - n, v + n, u + n], [x + n, w + n, w - n, x - n]]
        F += [[a[0] - n, a[0] + n, b[0] + n, b[0] - n], [a[-1] + n, a[-1] - n, b[-1] - n, b[-1] + n]]; M.flat(c, F)
    # seat, a little hollow, with a lip in front
    plate(([(-0.205, 0.17, 0.432), (-0.07, 0.17, 0.422), (0.07, 0.17, 0.422), (0.205, 0.17, 0.432)], [(-0.190, -0.20, 0.418), (-0.07, -0.20, 0.408), (0.07, -0.20, 0.408), (0.190, -0.20, 0.418)]))
    plate(([(-0.205, 0.21, 0.400), (-0.07, 0.212, 0.392), (0.07, 0.212, 0.392), (0.205, 0.21, 0.400)], [(-0.205, 0.17, 0.432), (-0.07, 0.17, 0.422), (0.07, 0.17, 0.422), (0.205, 0.17, 0.432)]))
    back = lambda z: -0.205 - 0.115 * ((z - 0.41) / 0.44) ** 1.2                                        # leans back
    for s in (-1, 1):
        plate(([(s * 0.200, 0.19, 0.425), (s * 0.198, -0.20, 0.415)], [(s * 0.205, 0.19, 0.372), (s * 0.203, -0.20, 0.365)]))                                                  # skirt
        plate(([(s * 0.172, back(0.41), 0.41), (s * 0.176, back(0.62), 0.62), (s * 0.172, back(0.76), 0.76)], [(s * 0.214, back(0.41) + 0.012, 0.41), (s * 0.217, back(0.62) + 0.012, 0.62), (s * 0.208, back(0.76) + 0.012, 0.76)]))    # uprights of the back
        for y, o, w in ((0.195, 0.045, 1), (-0.200, -0.060, -1)):                                        # legs of two flanges, spread outwards
            plate(([(s * 0.206, y, 0.40), (s * 0.236, y + o, 0.0)], [(s * 0.150, y + 0.004 * w, 0.40), (s * 0.204, y + o, 0.0)])); plate(([(s * 0.206, y, 0.40), (s * 0.236, y + o, 0.0)], [(s * 0.206, y - 0.055 * w, 0.40), (s * 0.236, y + o - 0.032 * w, 0.0)]))
        plate(([(s * 0.050, back(0.45), 0.45), (s * 0.058, back(0.60), 0.60), (s * 0.050, back(0.775), 0.775)], [(s * 0.092, back(0.45), 0.45), (s * 0.104, back(0.60), 0.60), (s * 0.092, back(0.775), 0.775)]))      # two slats
    x = [-0.208, -0.196, -0.165, -0.08, 0.08, 0.165, 0.196, 0.208]; low = [0.760, 0.765, 0.770, 0.775, 0.775, 0.770, 0.765, 0.760]; top = [0.770, 0.805, 0.832, 0.848, 0.848, 0.832, 0.805, 0.770]; bow = lambda v: 0.020 * (v / 0.2) ** 2
    plate(([(v, back(a) + bow(v) * 0.6, a) for v, a in zip(x, low)], [(v, back(b) + bow(v) * 0.6, b) for v, b in zip(x, top)])); plate(([(v, back(0.41) + bow(v) * 0.6, 0.41) for v in x[1:-1]], [(v, back(0.46) + bow(v) * 0.6, 0.46) for v in x[1:-1]]))
    return M


def volleyball(r=0.105):
    """Yellow ball with six blue sweeps, one across every side of a rounded cube, as in the photograph of the finals. The origin is its middle."""
    M = Model(); n = 8 if V.LIGHT[0] else 20; u = np.linspace(-1, 1, n + 1); a, b = 0.40 * np.sin(1.5 * u) - 0.27, 0.40 * np.sin(1.5 * u) + 0.27; one = np.ones(n + 1); m = 2 if V.LIGHT[0] else 4
    for k in range(6):
        s, i = (1, -1)[k % 2], k // 2
        for mat, lo, hi, q in (("st_ball", -one, a, m), ("st_ballblue", a, b, 1 if V.LIGHT[0] else 3), ("st_ball", b, one, m)):
            t = np.linspace(0, 1, q + 1)[:, None]; v = lo * (1 - t) + hi * t; p = np.zeros((q + 1, n + 1, 3)); p[..., i] = s; p[..., (i + 1) % 3] = u * s; p[..., (i + 2) % 3] = v; p = p / np.sqrt(1 + 1.0 * (p[..., (i + 1) % 3] ** 2 + p[..., (i + 2) % 3] ** 2))[..., None]
            at = lambda y, x: y * (n + 1) + x; T = [f for y in range(q) for x in range(n) for f in ((at(y, x), at(y, x + 1), at(y + 1, x + 1)), (at(y, x), at(y + 1, x + 1), at(y + 1, x)))]; p = p.reshape(-1, 3); M.add(mat, p * r, T, p)
    return M


def sign_post(image, w, h, z, frame="st_boardgreen", post="st_galv"):
    """Flat sign on one tube, readable from the south."""
    M = Model(); M.tube(post, [(0, 0.03, -0.2), (0, 0.03, z + h - 0.02)], 0.024, 10); M.box(frame, (-w / 2, -0.004, z), (w / 2, 0.006, z + h), 0.003); M.flat("img_" + image, [[(-w / 2 + 0.008, -0.0052, z + 0.008), (w / 2 - 0.008, -0.0052, z + 0.008), (w / 2 - 0.008, -0.0052, z + h - 0.008), (-w / 2 + 0.008, -0.0052, z + h - 0.008)]], [(0, 0), (1, 0), (1, 1), (0, 1)]); M.lathe("st_plinth", [(0.14, 0.0), (0.13, 0.05), (0.03, 0.06)], (0, 0.03, 0), (0, 0, 1), 12); return M


def directory_board():
    """Green board with the building list on two black posts (tiktok_tour_a.jpg)."""
    M = Model(); w, z0, z1 = 0.78, 0.98, 1.92
    for x in (-0.40, 0.40): M.box("st_black", (x - 0.026, 0.004, 0), (x + 0.026, 0.056, z1 - 0.06), 0.004); M.box("st_black", (x - 0.07, -0.05, 0), (x + 0.07, 0.11, 0.012))
    M.box("st_boardgreen", (-w, -0.028, z0), (w, 0.004, z1), 0.005); M.flat("img_directory", [[(-w + 0.006, -0.0292, z0 + 0.006), (w - 0.006, -0.0292, z0 + 0.006), (w - 0.006, -0.0292, z1 - 0.006), (-w + 0.006, -0.0292, z1 - 0.006)]], [(0, 0), (1, 0), (1, 1), (0, 1)]); return M


def hose_cabinet():
    M = Model(); M.box("st_red", (-0.33, 0.0, 0.75), (0.33, 0.20, 1.55), 0.008); M.box("st_red", (-0.30, -0.012, 0.78), (0.30, 0.002, 1.52), 0.004); M.box("glass_dark", (-0.23, -0.0135, 0.98), (0.23, -0.0125, 1.44)); M.box("chrome", (0.245, -0.03, 1.10), (0.270, -0.012, 1.20), 0.004); [M.box("st_red", (x - 0.02, 0.03, 0), (x + 0.02, 0.07, 0.75)) for x in (-0.28, 0.28)]; return M


# ------------------------------------------------------------------ pictures
def font(size, bold=True): return ImageFont.truetype("/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", size)


def seal(d, x, y, r):
    """The university seal in simple form: green ring, white band, red ring, half sun over an open book."""
    for q, c in ((1.0, "#0b6b3c"), (0.93, "#f3f2ea"), (0.68, "#a5232b"), (0.63, "#f3f2ea")): d.ellipse((x - r * q, y - r * q, x + r * q, y + r * q), fill=c)
    for i in range(9): a = math.pi * (i + 0.5) / 9; d.line((x, y + r * 0.08, x + r * 0.52 * math.cos(a), y + r * 0.08 - r * 0.52 * math.sin(a)), fill="#d99a1e", width=max(1, int(r * 0.06)))
    d.pieslice((x - r * 0.30, y - r * 0.22, x + r * 0.30, y + r * 0.38), 180, 360, fill="#e0a526"); d.polygon([(x - r * 0.42, y + r * 0.12), (x, y + r * 0.22), (x + r * 0.42, y + r * 0.12), (x + r * 0.42, y + r * 0.36), (x, y + r * 0.46), (x - r * 0.42, y + r * 0.36)], fill="#ffffff", outline="#8d1f26")
    for i in range(26): a = TAU * i / 26; d.ellipse((x + r * 0.80 * math.cos(a) - r * 0.035, y + r * 0.80 * math.sin(a) - r * 0.045, x + r * 0.80 * math.cos(a) + r * 0.035, y + r * 0.80 * math.sin(a) + r * 0.045), fill="#1c2b22")


def pictures():
    """Draws the images once per run and tells the vehicle materials about them."""
    if "directory" in V.IMAGES and os.path.exists(V.IMAGES["directory"]): return
    im = Image.new("RGB", (1560, 940), "#0b5a37"); d = ImageDraw.Draw(im); d.rectangle((14, 14, 1545, 925), outline="#e8ece6", width=5); seal(d, 780, 100, 66); t = "New Era University"; f = font(52); d.text(((1560 - d.textlength(t, font=f)) / 2, 174), t, font=f, fill="#f2f4ee"); d.line((60, 246, 1500, 246), fill="#dfe6dc", width=4)
    for i, t in enumerate(("NEU Library", "NEU Museum", "College of Communication Building", "Integrated School Building A & B", "Open Field", "Professional Schools Building", "School of Management")): d.text((120, 268 + i * 90), t, font=font(70, True), fill="#f4f6f0")
    V.IMAGES["directory"] = parts.picture("st_directory", im)
    im = Image.new("RGB", (280, 480), "#e7e4da"); d = ImageDraw.Draw(im); d.ellipse((60, 40, 220, 200), fill="#b8242a"); d.rectangle((84, 104, 196, 136), fill="#eeeae0"); [d.rectangle((40, 250 + i * 50, 240 - (i % 3) * 30, 270 + i * 50), fill="#7c7f86" if i % 2 else "#a8454a") for i in range(4)]; V.IMAGES["sticker"] = parts.picture("st_sticker", im.resize((56, 96), Image.BOX).resize((280, 480), Image.BICUBIC))
    im = Image.new("RGB", (600, 760), "#0b6b3c"); d = ImageDraw.Draw(im); d.rounded_rectangle((16, 16, 584, 744), 26, outline="#f0f3ec", width=9); [d.text(((600 - d.textlength(t, font=font(s))) / 2, y), t, font=font(s), fill="#f4f6f0") for t, s, y in (("NO", 230, 120), ("PARKING", 142, 380))]; V.IMAGES["noparking"] = parts.picture("st_noparking", im)
    # Philippine flag, 1:2, and the green, white and red flag of the university
    W, H = 1200, 600; im = Image.new("RGB", (W, H), "#0038a8"); d = ImageDraw.Draw(im); d.rectangle((0, H // 2, W, H), fill="#ce1126"); k = H * math.sqrt(3) / 2; d.polygon([(0, 0), (k, H / 2), (0, H)], fill="#ffffff"); c = (k / 3, H / 2); gold = "#fcd116"
    for i in range(8):
        for o in (-0.13, 0, 0.13): a = TAU * i / 8 + o; q = H * (0.175 if o == 0 else 0.150); d.line((c[0], c[1], c[0] + q * math.cos(a), c[1] + q * math.sin(a)), fill=gold, width=11)
    d.ellipse((c[0] - H * 0.095, c[1] - H * 0.095, c[0] + H * 0.095, c[1] + H * 0.095), fill=gold)
    for x, y, a0 in ((H * 0.075, H * 0.13, 0.3), (H * 0.075, H * 0.87, 0.9), (k - H * 0.13, H / 2, 0.0)): d.polygon([(x + H * (0.050 if j % 2 == 0 else 0.020) * math.cos(a0 + math.pi * j / 5), y + H * (0.050 if j % 2 == 0 else 0.020) * math.sin(a0 + math.pi * j / 5)) for j in range(10)], fill=gold)
    V.IMAGES["flag_ph"] = parts.picture("st_flag_ph", im); im = Image.new("RGB", (1050, 700), "#f5f4ee"); d = ImageDraw.Draw(im); d.rectangle((0, 0, 1050, 233), fill="#0b7a43"); d.rectangle((0, 467, 1050, 700), fill="#c8202c"); seal(d, 525, 350, 180); V.IMAGES["flag_neu"] = parts.picture("st_flag_neu", im)


# ------------------------------------------------------------------ flags
def drape(L, H, wind=1.22, seed=3, nx=46, nz=24, steps=620):
    """Cloth hung from its hoist in a light breeze, relaxed until it falls in folds. Returns points (nz, nx, 3), fly along +x."""
    rnd = np.random.default_rng(seed); X, Z = np.meshgrid(np.linspace(0, L, nx), np.linspace(0, -H, nz)); P = np.stack([X, 0.02 * np.sin(X * 9 / L + Z * 4) * X / L, Z], -1); Q = P.copy(); dx, dz = L / (nx - 1), H / (nz - 1); dt = 1 / 60; pin = P[:, 0].copy(); pin[:, 0] = 0
    links = [(np.s_[:, a:nx - s:2], np.s_[:, a + s:nx:2], s * dx) for s in (1, 2) for a in (0, 1)] + [(np.s_[a:nz - s:2, :], np.s_[a + s:nz:2, :], s * dz) for s in (1, 2) for a in (0, 1)] + [(np.s_[a:nz - 1:2, :-1], np.s_[a + 1:nz:2, 1:], math.hypot(dx, dz)) for a in (0, 1)] + [(np.s_[a:nz - 1:2, 1:], np.s_[a + 1:nz:2, :-1], math.hypot(dx, dz)) for a in (0, 1)]
    for k in range(steps):
        t = k * dt; gust = wind * (1 + 0.35 * math.sin(t * 1.3)); w = np.array([gust * 5.2, 1.5 * math.sin(t * 2.1) + 0.6, 0.35]); side = 2.6 * np.sin(6.5 * t - 5.0 * X / L * 2.2 + 1.7 * Z / H)[..., None] * np.array([0, 1.0, 0]); a = np.array([0, 0, -9.8]) + w + side * wind; N = P + (P - Q) * 0.972 + a * dt * dt; Q = P; P = N
        for _ in range(9):
            for i, j, r in links:
                if P[i].shape != P[j].shape: m = tuple(min(p, q) for p, q in zip(P[i].shape[:2], P[j].shape[:2])); A, B = P[i][: m[0], : m[1]], P[j][: m[0], : m[1]]
                else: A, B = P[i], P[j]
                d = B - A; l = np.linalg.norm(d, axis=-1, keepdims=True); c = d * (0.5 * np.clip(1 - r / np.maximum(l, 1e-6), -0.1 if r in (dx, dz) else 0.0, 1)); A += c; B -= c
            P[:, 0] = pin
    return P


_cloth = {}


def flagpole(image, L, H, h=9.2, seed=3):
    """Steel pole with a ball finial and halyard; the flag drapes in real folds."""
    M = Model(); M.lathe("st_plinth", [(0.24, 0.0), (0.24, 0.10), (0.15, 0.32), (0.09, 0.34)], (0, 0, 0), (0, 0, 1), 16); M.tube("st_galv", [(0, 0, 0.0), (0, 0, h * 0.5), (0, 0, h)], [0.062, 0.050, 0.034], 14); M.lathe("gold", [(0.0, 0.15), (0.045, 0.135), (0.062, 0.09), (0.045, 0.045), (0.02, 0.03), (0.036, 0.0), (0.036, -0.03)], (0, 0, h), (0, 0, 1), 16)
    if image not in _cloth: _cloth[image] = drape(L, H, seed=seed)
    P = _cloth[image]; P = P[::3, ::3] if V.LIGHT[0] else P; nz, nx = P.shape[:2]; W = P.reshape(-1, 3) + (0.075, 0, h - 0.22); T = V.grid_faces(nz, nx); uv = np.stack([np.tile(np.linspace(0, 1, nx), nz), np.repeat(np.linspace(1, 0, nz), nx)], 1); N = V.smooth_normals(W, T); M.add("img_" + image, W + N * 0.0015, T, N, uv); M.add("img_" + image, W - N * 0.0015, T[:, ::-1], -N, uv)
    M.tube("st_wire", bspline([(0.060, 0, h - 0.06), (0.075, 0, h - 0.22), (0.075, 0, h - 0.22 - H), (0.072, 0.01, h * 0.45), (0.066, 0, 1.35)], 14), 0.003, 4); M.tube("st_wire", [(-0.045, 0.03, h - 0.06), (-0.066, 0.03, 1.35)], 0.003, 4); M.box("st_steel", (0.045, -0.02, 1.25), (0.080, 0.02, 1.45), 0.005); return M


# ------------------------------------------------------------------ riders
def rider(shirt="cloth_b", pants="jeans", lid="gloss"):
    """Somebody riding a scooter, only for moving traffic seen from the pavement or farther."""
    M = Model(); sm = lambda *f: __import__("functools").reduce(lambda a, b: smin(a, b, 0.05), f); hip, neck = (0, 1.22, 0.90), (0, 1.03, 1.42)
    torso = lambda P: sm(capsule(P * (0.72, 1, 1), hip, (0, 1.10, 1.27), 0.125), capsule(P, (-0.13, 1.07, 1.34), (0.13, 1.07, 1.34), 0.085), *(capsule(P, (s * 0.19, 1.06, 1.34), (s * 0.30, 0.99, 1.10), 0.052) for s in (1, -1)), *(capsule(P, (s * 0.30, 0.99, 1.10), (s * 0.31, 0.76, 1.04), 0.042) for s in (1, -1)))
    legs = lambda P: sm(capsule(P, (-0.09, 1.22, 0.88), (0.09, 1.22, 0.88), 0.125), *(capsule(P, (s * 0.10, 1.18, 0.86), (s * 0.17, 0.80, 0.78), 0.082) for s in (1, -1)), *(capsule(P, (s * 0.17, 0.80, 0.78), (s * 0.13, 0.86, 0.42), 0.058) for s in (1, -1)))
    M.blob(shirt, torso, (-0.45, 0.62, 0.70), (0.45, 1.45, 1.52), 0.045); M.blob(pants, legs, (-0.33, 0.66, 0.32), (0.33, 1.42, 1.06), 0.045)
    for s in (1, -1): M.blob("trim", lambda P: capsule(P, (s * 0.13, 0.90, 0.385), (s * 0.13, 0.76, 0.375), 0.045), (s * 0.13 - 0.08, 0.66, 0.30), (s * 0.13 + 0.08, 1.0, 0.46), 0.03); M.blob("skin", lambda P: capsule(P, (s * 0.31, 0.75, 1.04), (s * 0.31, 0.69, 1.02), 0.036), (s * 0.31 - 0.07, 0.62, 0.95), (s * 0.31 + 0.07, 0.82, 1.11), 0.026)
    M.blob("skin", lambda P: capsule(P, neck, (0, 1.00, 1.55), 0.055), (-0.1, 0.9, 1.34), (0.1, 1.15, 1.64), 0.03); V.helmet(M, (0, 0.985, 1.61), lid); return M


V.PLAIN["skin"] = ("#8a5a40", 0.7, 0)


# ------------------------------------------------------------------ the list of kinds
def _haven(name, keep=lambda n: True, seat=True):
    """CC0 model from polyhaven.com as fresh objects standing on their origin."""
    import assets
    with bpy.data.libraries.load(assets.model(name)) as (a, b): b.objects = [n for n in a.objects if keep(n)]
    obs = [o for o in b.objects if o and o.type == "MESH" and len(o.data.polygons)]
    for o in obs: o.parent = None; o.modifiers.clear() if len(o.modifiers) else None
    return obs


FURNITURE = dict(
    lamp_double=[lamp_double], lamp_single=[lambda: lamp_double(6.7, 1.95, (1,))], lamp_curved=[lamp_curved], lamp_globe=[lamp_globe], lamp_twin=[lamp_twin],
    pole_transformer=[lambda: utility_pole(12.6, 0.19, 0.115, "t", 3)], pole_arms=[lambda: utility_pole(12.6, 0.20, 0.12, "x", 5)], pole_line=[lambda: utility_pole(11.5, 0.175, 0.105, "c", 7), lambda: utility_pole(11.5, 0.175, 0.105, "c", 11), lambda: utility_pole(11.5, 0.175, 0.105, "t", 13)], pole_mast=[corner_mast], pole_tall=[lambda: utility_pole(17.0, 0.235, 0.15, "s", 9)], pole_multi=[lambda: utility_pole(12.5, 0.19, 0.115, "m", 4)],
    barrier_yellow=[barrier_yellow], barrier_white=[barrier_white], cone=[cone], volleyball=[volleyball], chair_white=[monobloc], bin_green=[wheeled_bin, lambda: wheeled_bin(True, 2), wheeled_bin, lambda: wheeled_bin(True, 5)], bench=[bench], sign_noparking=[lambda: sign_post("noparking", 0.45, 0.57, 1.55)], board_directory=[directory_board], hose_cabinet=[hose_cabinet],
    flag_ph=[lambda: flagpole("flag_ph", 2.0, 1.0, seed=3)], flag_neu=[lambda: flagpole("flag_neu", 1.8, 1.2, seed=8)],
)
HAVEN = dict(car_covered=("covered_car", None), chair=("plastic_monobloc_chair_01", None), cctv=("security_camera_01", lambda n: n == "security_camera_01"), bin_steel=("metal_trash_can", lambda n: n.startswith("metal_trash_can_rust")))
RIDERS = ((0, "cloth_b", "jeans", "gloss"), (1, "cloth_c", "jeans", "white_plastic"), (3, "cloth_a", "jeans", "red_plastic"), (2, "cloth_d", "jeans", "gloss"))
_models = {}


def _objects(name, build):
    """One object from a Model, its mesh kept for the next caller."""
    me = bpy.data.meshes.get("street_" + name)
    if me is None:
        if name not in _models: _models[name] = build()
        me = _models[name].mesh("street_" + name, mats)
    return [bpy.data.objects.new(name, me)]


def _rider_bike(i):
    v, shirt, pants, lid = RIDERS[i]; M = Model(); M.merge(V.scooter({**V.SCOOTERS[v], "lean": 0, "steer": 0, "helmet": None})); M.merge(rider(shirt, pants, lid)); p = "paint_" + V.SCOOTERS[v]["paint"]
    for q in M.parts: q[0] = p if q[0] == "paint" else q[0]; q[1] = q[1] - (0, 0.95, 0)
    return M


def hires(kind):
    """Variants of a kind, each a list of Blender objects standing on the origin. Kinds: motorcycle, motorcycle_ridden, <body>_<colour> and the furniture above."""
    body, _, colour = kind.partition("_")
    if kind == "motorcycle": n = [("scooter", i) for i in range(len(V.SCOOTERS))] + [("underbone", i) for i in range(len(V.UNDERBONES))]; order = [0, 7, 1, 2, 8, 3, 4, 9, 5, 6, 10]; return [V.model(n[k][0], variant=n[k][1]) for k in order]
    if kind == "motorcycle_ridden": return [_objects(f"ridden{i}", lambda: _rider_bike(i)) for i in range(len(RIDERS))]
    if kind == "bicycle": return [V.model("bicycle", variant=i) for i in range(2)]
    if kind == "tricycle": return [V.model("tricycle", variant=i) for i in range(2)]
    if (body in V.CARS or body in V.HEAVY) and colour in V.PAINT: return [V.model(body, colour, i) for i in ((0, 1, 0, 2) if body in V.CARS else (0,))]
    if kind in HAVEN: name, keep = HAVEN[kind]; return [_haven(name, keep or (lambda n: True))]
    if kind in FURNITURE: pictures(); return [_objects(f"{kind}{i}", f) for i, f in enumerate(FURNITURE[kind])]
    return None


def _scan(kind, most):
    """Scanned model as one light mesh with one small picture."""
    me = bpy.data.meshes.get("web_" + kind)
    if me is None:
        import kit
        obs = _haven(HAVEN[kind][0], HAVEN[kind][1] or (lambda n: True)); n = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs); C = bpy.context.scene.collection; M = Model()
        im = next(q.image for q in obs[0].data.materials[0].node_tree.nodes if q.type == "TEX_IMAGE" and "diff" in q.image.name).copy(); im.scale(512, 512); im.filepath_raw = V.IMAGES[kind] = os.path.join(kit.TEX, f"scan_{kind}.png"); im.file_format = "PNG"; im.save()
        for o in obs:
            m = o.modifiers.new("fewer", "DECIMATE"); m.ratio = min(1.0, most / n); C.objects.link(o); q = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); q.validate(); q.calc_loop_triangles(); read = lambda data, field, k, kind=np.float32: (lambda a: (data.foreach_get(field, a), a)[1])(np.empty(len(data) * k, kind))
            T, vi, co = read(q.loop_triangles, "loops", 3, np.int32), read(q.loops, "vertex_index", 1, np.int32), read(q.vertices, "co", 3).reshape(-1, 3); A = np.array(o.matrix_basis); rows, inv = np.unique(np.round(np.hstack([co[vi] @ A[:3, :3].T + A[:3, 3], read(q.corner_normals, "vector", 3).reshape(-1, 3) @ A[:3, :3].T, read(q.uv_layers[0].data, "uv", 2).reshape(-1, 2)]), 5), axis=0, return_inverse=True)
            M.parts.append(["img_" + kind, rows[:, :3], inv.ravel()[T].reshape(-1, 3), rows[:, 3:6], rows[:, 6:]]); C.objects.unlink(o)
        me = V.web_mesh("web_" + kind, M)
    return bpy.data.objects.new("web_" + kind, me)


def for_web(rows):
    """On the page every colour of a body costs draw calls, so rare ones join their neighbours."""
    near = dict(darkblue="grey", bronze="grey", beige="silver", red="darkred"); out = {}
    for kind, q in rows.items():
        body, _, tone = kind.partition("_"); out.setdefault(f"{body}_{near[tone]}" if body in ("hatch", "mpv", "suv", "pickup", "van", "vanlow") and tone in near else kind, []).extend(q)
    return out


def web(kind):
    """The same kinds for the web page, one object per variant."""
    if not V.WEB_EXTRA.get("st_galv"):      # the furniture colours join the shared picture before it is drawn
        for n, s in look.SPEC.items():
            if n.startswith("st_"): f = look.FAMILY[s["family"]]; V.WEB_EXTRA[n] = (s["color"], sum(f["rough"]) / 2, f.get("metallic", 0) or (0.15 if s["family"] == "metal" else 0))
        V.WEB_EXTRA["img_sticker"] = ("#c9a59b", 0.6, 0)
    body, _, colour = kind.partition("_"); pictures()
    if kind == "motorcycle": return [[V.web_model("scooter" if k < 7 else "underbone", variant=k if k < 7 else k - 7)] for k in (0, 7, 1, 2, 8, 3, 4, 9, 5, 6, 10)]
    if kind in ("bicycle", "tricycle"): return [[V.web_model(kind, variant=i)] for i in range(2)]
    if (body in V.CARS or body in V.HEAVY) and colour in V.PAINT: return [[V.web_model(body, colour)]]
    if kind in HAVEN: return [[_scan(kind, {"car_covered": 3400, "chair": 420, "cctv": 500, "bin_steel": 700}[kind])]]
    build_ = {"motorcycle_ridden": [lambda i=i: _rider_bike(i) for i in range(len(RIDERS))]}.get(kind) or FURNITURE.get(kind)
    if not build_: return None
    out = []; big = {"pole_line": 700, "pole_transformer": 760, "pole_arms": 530, "pole_multi": 790, "pole_tall": 420, "pole_mast": 160, "bin_green": 380, "motorcycle_ridden": 2300, "flag_ph": 700, "flag_neu": 700, "lamp_globe": 170, "lamp_twin": 260, "lamp_double": 330, "lamp_curved": 260, "volleyball": 600, "chair_white": 420}
    for i, f in enumerate(build_):
        name = f"web_{kind}{i}"; me = bpy.data.meshes.get(name)
        if me is None:
            was, V.LIGHT[0] = V.LIGHT[0], True
            try: M = V.slim(f(), big.get(kind, 300))
            finally: V.LIGHT[0] = was
            me = V.web_mesh(name, M, "", None, number=i * 5)
        out.append([bpy.data.objects.new(name, me)])
    return out


# ------------------------------------------------------------------ where everything stands
BODY = dict(s="sedan", h="hatch", m="mpv", u="suv", p="pickup", v="van", l="vanlow"); COLOUR = dict(w="white", s="silver", g="grey", k="black", r="red", b="blue", n="brown")
# The satellite view tells light from dark but not the tone. These shares come from two photographs of the same car park and rotunda with 60 cars
# (2018_philsat_10.jpg, 2019_forum_front_steps_carpark.jpg): a quarter each white, silver and dark grey to black, one red in ten, and a few blue, brown and beige ones.
TONE = dict(w=(("white", 78), ("silver", 17), ("beige", 5)), s=(("silver", 80), ("beige", 20)), g=(("grey", 76), ("darkblue", 24)), k=(("black", 48), ("grey", 26), ("darkblue", 18), ("bronze", 8)), r=(("darkred", 72), ("red", 28)), b=(("darkblue", 1),), n=(("bronze", 1),))
SIZE = dict({k: (c["L"], 2 * max(x for x, _ in c["plan"])) for k, c in V.CARS.items()}, truck=(6.2, 2.1), bus=(10.6, 2.49), jeepney=(6.35, 1.9), tricycle=(2.3, 1.9), motorcycle=(1.9, 0.75), motorcycle_ridden=(1.9, 0.75), car=(4.38, 1.79))
# body and colour, x, z, heading of the front in degrees (0 south, 90 east). Read from the satellite view; the car park of a weekday morning.
# The truck and two vans at the School of Management come from the drone photo; the strip along the Lokal's front wall stays free on request.
CARS = """
ss -57.1 34.0 0; uw -54.8 34.1 0; hw -52.6 33.5 0; sk -49.9 33.7 0; ms -47.7 33.8 0; mw -45.0 33.7 180; sr -42.6 33.4 0; uw -39.7 34.4 0; mw -37.2 33.9 -12; sg -32.5 36.8 255
hr -59.2 45.9 0; sw -57.1 45.5 0; uk -55.0 44.8 180; uw -51.8 45.4 180; ms -49.6 44.9 180; hs -47.2 45.1 180; mw -44.8 45.2 180; sk -42.7 45.2 0; ss -40.1 45.2 180; mw -34.7 45.3 180; ms -32.2 45.1 180; sr -29.8 45.0 180; hg -27.4 45.2 180
vw -56.6 51.9 4; sk -51.9 51.4 0; mw -46.7 51.9 0; sw -44.4 51.5 188; mw -38.9 51.7 0; sg -36.8 51.3 0; sr -34.2 51.4 0; sk -32.2 51.4 0; sk -26.7 51.5 0
sw -55.2 63.2 188; hr -52.7 62.7 180; mw -49.8 63.0 180; sk -39.9 62.6 180; uk -37.4 62.5 180; sg -35.0 63.0 180; uw -32.5 62.9 180; hw -30.2 62.8 180; ms -24.8 62.8 180; mn -22.3 62.6 180; sr -19.7 62.3 196
vw -46.7 69.5 180; sk -44.3 69.1 0; mw -39.4 68.9 0; hw -37.0 68.7 0; uk -35.0 69.1 0; sg -31.9 69.2 0; sk -29.0 69.0 0; hw -26.5 69.2 180; mw -24.0 69.4 0; uw -21.6 69.2 0; mw -31.1 79.5 90; sk -24.8 79.1 90; hw -18.8 78.6 0
sk 31.4 30.9 90; sr 30.8 33.5 90; uk 30.6 35.8 90; hr 30.6 38.8 90; mg 30.3 41.5 90; sw 30.6 44.4 90; ms 30.1 47.0 90; hw 29.8 49.7 90; mw 29.9 52.3 90; sg 29.3 54.9 90; sw 29.1 57.6 90; sw 28.9 60.3 90; sk 28.7 62.9 90; hg 28.7 65.4 90; ur 28.5 68.3 90; pw 32.6 80.6 270
sw 41.3 30.7 270; sk 41.0 33.0 270; uk 40.5 35.4 270; hk 40.4 38.4 270; sg 39.4 46.4 270; sk 39.7 49.0 270; hw 39.6 52.2 270; sr 39.2 54.8 270; uk 38.8 57.3 270; sg 38.8 60.1 270; mw 38.3 63.0 270; mn 37.6 67.8 270; sk 43.3 76.0 90
hw 45.9 30.9 90; sk 45.8 33.1 90; un 45.6 35.8 90; sw 45.6 38.8 90; hr 44.9 44.4 90; sw 45.2 47.4 90
sr 56.0 30.6 270; sk 55.9 32.9 270; mw 55.4 35.6 270; uw 55.4 38.4 270; sk 55.4 41.0 270; ug 54.9 43.3 270; mg 55.1 46.1 270; hr 55.0 49.0 90; sr 54.6 51.8 270; mw 54.4 54.7 270; uw 54.3 57.2 270; mn 53.9 62.3 270; lw 53.2 81.1 270; sk 52.6 83.5 270; sk 52.6 85.8 270; mg 58.3 85.0 0
sw -83.0 10.0 -26; mr -80.2 9.9 -26; hr -77.6 10.2 -26; uw -71.3 9.4 -26; sk -68.9 9.9 -26; mw -66.2 9.7 -26; ss -63.2 10.0 -26; sk -60.6 10.0 -26; uw -57.2 9.6 -26; sk -52.0 10.0 -26; sg -48.9 9.7 -26; pw -45.7 9.2 -26; sw -42.4 10.2 -26; sw -81.3 2.9 270
sw -96.7 2.1 8; sr -96.2 -40.0 0; ss -94.6 -46.1 310
sk -175.05 83.2 0; uk -172.9 84.0 10; sr -165.3 83.0 0; ss -157.9 83.5 0; mw -155.7 83.4 0; hr -153.3 83.3 0; vw -150.7 84.2 0; lw -148.3 83.5 0; sw -143.5 84.0 0; mr -140.8 84.2 0; sw -140.9 88.6 62; mw -137.4 83.6 0; hr -135.2 83.4 0; sk -132.8 83.2 0; sk -130.2 82.6 0; uk -127.8 82.9 0
sk -192.8 92.2 90; hw -165.1 92.6 180; sk -145.5 92.4 90; sk -116.6 82.7 100
sw -212.7 48.6 313; sg -202.2 56.0 98; hr -202.6 59.5 90; mw -203.0 64.6 95; hg -204.0 71.9 90; sw -221.4 61.8 90; hr -222.0 64.5 90; sr -221.7 67.1 90; sn -222.0 69.7 90; hw -222.2 72.3 90; sw -238.9 54.0 30; hr -233.6 53.4 35; sk -242.5 94.2 0; sk -240.3 97.0 0
sk -221.5 99.2 0; pw -221.6 106.6 0; sw -222.1 113.4 0; sk -221.9 119.0 0; hr -222.0 124.1 0; sr -222.0 129.0 0; sw -222.1 133.7 0; hw -221.9 139.6 0; sk -221.7 148.3 0; sg -221.6 154.0 0; sk -221.8 160.0 0; sr -221.6 166.2 0; mw -233.1 139.6 0; ss -229.1 152.7 90; mn -229.2 155.1 90
sw -227.6 163.9 90; sr -227.6 166.2 90; sb -227.6 168.7 90; mw -227.6 171.3 90; sr -227.6 173.6 90; uk -227.6 176.1 90; sg -227.6 178.7 90; ss -227.6 181.3 90; sk -237.8 168.6 90; sw -237.8 171.1 90; hr -237.8 173.5 90; hr -237.8 178.4 90; ss -243.0 168.5 90; mn -243.0 171.2 90; mw -236.8 162.8 90; sr -207.9 144.6 10
sk -203.4 168.9 0; sr -198.4 169.0 0; sg -195.5 169.0 0; sw -193.0 169.0 0; hw -190.6 169.0 0; mg -187.7 168.8 0; sk -185.4 169.0 0; sg -182.3 168.9 0; sk -180.0 169.2 0; mw -174.7 169.0 0; sg -172.2 169.0 0; ss -195.0 121.9 270; lw -164.4 153.7 89; lg -153.3 153.85 88
uk -226.4 -171.4 237; mw -227.8 -169.1 238; sk -229.5 -167.1 238; sw -230.7 -164.9 55; pw -232.2 -162.8 57; uw -233.5 -160.7 236; mw -235.1 -158.4 237; sr -242.2 -147.8 55; sw -250.5 -135.0 55; vw -252.9 -131.2 236; sk -254.5 -128.8 236; hw -255.9 -126.6 57; ss -260.4 -120.3 237; uw -263.2 -115.6 56; sk -265.7 -112.2 236
uk -282.9 -207.4 57; sg -290.3 -196.3 56; hw -293.4 -191.4 56; uw -296.0 -187.5 57; hw -297.6 -185.3 55; hn -298.8 -183.1 55; sk -300.1 -180.9 57; ss -302.5 -177.8 56; vw -305.6 -172.5 237; sw -307.2 -170.2 56; ss -296.8 -159.2 147; ms -300.6 -153.3 146; ss -266.6 -208.0 147; sw -237.2 -212.2 58; sw -225.6 -98.3 90; sw -307.8 -95.3 90
pw 87.4 71.3 270; sk 88.0 82.0 225; sg 92.7 79.5 240; uw 76.6 62.2 0; ls 90.0 34.7 90; vw 126.6 32.6 0; sk 127.9 38.9 180; sk 127.4 49.0 0; ug 127.5 57.6 0
mw -120.4 -137.4 90; mw -116.5 -127.2 0; sk -119.8 -127.5 90; uk -120.7 -117.6 90; sw -120.9 -114.6 90; sk -120.9 -112.2 90
sk 37.5 164.4 0; uk 40.3 167.2 0; sw 43.4 170.9 -15; sw 67.8 182.7 0; mw 95.5 183.3 0
"""
BIG = [("truck_white", -171.7, 153.7, 269), ("truck_white", -174.3, 92.2, 270), ("truck_white", -123.4, 90.5, 270), ("truck_white", -120.9, 57.0, 0), ("truck_white", -120.9, 65.4, 180), ("truck_white", 84.2, 86.4, 225), ("truck_white", 85.9, 83.2, 225), ("bus_lightblue", 76.0, 76.3, 0), ("bus_white", -318.6, -153.9, 327), ("bus_white", -321.1, -137.0, 334), ("bus_white", -316.9, -122.8, 236), ("bus_white", -305.2, -114.8, 56),
       ("car_covered", -37.4, 45.3, 180)]
RIDDEN = []      # x, z, heading. Whatever drives comes from traffic.py, so nothing stands in a lane
# rows of motorcycles in the staff car park: x at z = 28, drift per metre, and the stretches that are occupied
ROWS = [(60.9, -0.066, 90, ((27.6, 36.4), (37.9, 54.0), (55.9, 57.6), (58.5, 60.0), (61.1, 62.4), (64.3, 65.1), (66.1, 66.3))), (64.8, -0.059, 90, ((27.9, 53.0), (54.4, 60.4))), (66.9, -0.043, 270, ((27.9, 54.4), (55.6, 59.0))), (72.6, 0.0, 90, ((27.8, 31.5),)), (71.2, -0.032, 90, ((33.6, 41.7), (42.5, 68.0)))]
BIKES = [(68.6, 50.0, 0), (57.0, 28.2, 90), (84.7, 35.9, 20), (86.0, 36.1, 8), (87.2, 36.0, -4)] + [(-189.6 + 0.72 * i, 160.0, 180 if i % 3 else 0) for i in range(8)] + [(x, 157.8, 90) for x in (-198.5, -195.5, -182.7, -180.5)] + [(x, 163.0, 0) for x in (-192.6, -191.2, -186.0, -184.4)] + [(x, z, h) for x, z, h in ((-279.9, -215.3, 56), (-280.3, -214.5, 56), (-280.9, -213.8, 56), (-276.8, -212.0, 236), (-277.3, -211.0, 236), (-278.2, -209.8, 236), (-278.8, -208.9, 56))] + [(x, -110.6 + 0.8 * i, h) for x, h in ((-121.7, 90), (-119.3, 270)) for i in range(8 if h == 90 else 7)]
# lamps: kind, x, z, degrees the arm is turned from east towards north
LAMPS = [("lamp_single", 28.0, 28.9, 0), ("lamp_single", 26.4, 51.0, 0), ("lamp_single", 24.8, 73.0, 0)] + [("lamp_double", x, z, 0) for x, z in ((43.5, 30.4), (42.4, 51.0), (41.1, 73.0), (59.6, 29.0), (58.9, 51.0), (56.6, 70.5))] + [("lamp_double", -0.7, z, 0) for z in (62.6, 86.8, 109.8, 132.8, 155.6)] \
    + [("lamp_globe", x, z, 0) for x, z in ((-3.5, 46.1), (-5.6, 37.8), (5.7, 42.6), (3.2, 36.4))] + [("lamp_twin", x, 10.95, 0) for x in (-11.0, -26.0, 13.0, 31.0, 49.0, 67.0, 85.0, 103.0)] + [("lamp_curved", x, z, a) for x, z, a in ((-176.6, 159.8, 122), (-168.9, 159.3, 122), (-147.8, 158.6, 122), (-197.9, 158.9, 138), (-206.7, 158.9, 138), (-199.0, 165.6, 60))] \
    + [("lamp_single", x, z, a) for x, z, a in ((-260.0, -224.1, 236.5), (-222.9, -206.9, 236.5), (-237.6, -216.6, 236.5), (-218.5, -187.2, 146.5), (-223.2, -167.8, 146.5), (-235.7, -148.9, 146.5), (-248.1, -130.2, 146.5), (-260.5, -111.4, 146.5))] + [("lamp_globe", x, 193.45, 0) for x in (-77.0, -67.0, -57.0, -47.0, -37.0)] + [("lamp_globe", x, 192.75, 0) for x in (26.9, 38.9, 51.8, 64.8, 76.2)]
AVENUE = [(-304.0, 188.3), (-283.0, 188.7), (-271.8, 188.5), (-243.0, 188.2), (-193.0, 185.8), (-143.0, 186.9), (-113.0, 186.6), (-80.0, 186.4), (-45.8, 186.0), (-10.9, 185.3), (20.6, 183.7), (47.3, 184.0), (82.0, 184.6), (116.0, 184.4), (146.5, 184.2)]
SOUTH = [(-94.0, 202.3), (-8.0, 202.6), (78.0, 201.4)]
LANE = [("pole_tall", -224.0, 151.0), ("pole_multi", -204.7, 94.0), ("pole_arms", -205.6, 75.2), ("pole_transformer", -204.9, 69.4), ("pole_line", -200.0, 45.0)]
DROPS = [((20.6, 183.7), (15.5, 4.9, 171.6)), ((47.3, 184.0), (57.0, 6.0, 177.0)), ((-45.8, 186.0), (-41.0, 5.4, 179.5)), ((-80.0, 186.4), (-80.0, 5.2, 183.6)), ((-113.0, 186.6), (-104.5, 4.4, 160.2)), ((-143.0, 186.9), (-144.0, 4.2, 181.2)), ((-204.9, 69.4), (-192.5, 5.2, 57.5)), ((-204.9, 69.4), (-225.0, 7.4, 62.0)), ((-224.0, 151.0), (-230.0, 3.2, 156.0)), ((-204.7, 94.0), (-200.5, 4.7, 97.2)), ((-243.0, 188.2), (-244.6, 4.4, 181.6))]


def cable(K, mat, a, b, sag, r, n=9, rnd=None):
    """One hanging wire as a thin three-sided tube."""
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, n + 1); P = a + (b - a) * t[:, None]; P[:, 1] -= 4 * sag * t * (1 - t)
    if rnd: P[1:-1] += np.array([[rnd.gauss(0, 0.012) for _ in range(3)] for _ in range(n - 1)])
    d = b - a; s = unit(np.cross(d, (0, 1, 0))); o = [s * r * math.cos(q) + np.array((0, r * math.sin(q), 0)) for q in (math.pi / 2, math.pi / 2 + TAU / 3, math.pi / 2 + 2 * TAU / 3)]
    for p, q in zip(P, P[1:]):
        for i in range(3): j = (i + 1) % 3; K.poly(mat, [p + o[i], p + o[j], q + o[j], q + o[i]], o[i] + o[j], smooth=True)


def bundle(K, a, b, sag, rnd, n=12, strands=7, flat=0):
    """Telecom cables lashed together over the years: strands that wander round a core, some hang lower, now and then a cut end."""
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, n + 1); C = a + (b - a) * t[:, None]; s = unit(np.cross(b - a, (0, 1, 0))); C[:, 1] -= 4 * sag * t * (1 - t) - np.interp(t, np.linspace(0, 1, 6), [0, *[rnd.gauss(0, 0.05) for _ in range(4)], 0])
    def tube(P, r):
        for p, q in zip(P, P[1:]):
            o = [s * r * math.cos(w) + np.array((0, r * math.sin(w), 0)) for w in (math.pi / 2, math.pi / 2 + TAU / 3, math.pi / 2 + 2 * TAU / 3)]
            for i in range(3): j = (i + 1) % 3; K.poly("st_cable", [p + o[i], p + o[j], q + o[j], q + o[i]], o[i] + o[j], smooth=True)
    tube(C, 0.055)
    for i in range(strands):
        w = rnd.uniform(0, TAU) + np.cumsum([rnd.gauss(0.5, 0.5) for _ in t]); r = np.array([rnd.uniform(0.045, 0.125) for _ in t]); low = rnd.uniform(0.08, 0.50) if i > strands - 6 else 0.0
        tube(C + s * (r * np.cos(w))[:, None] + np.c_[0 * t, r * np.sin(w) - low * 4 * t * (1 - t) * (1 + 0.3 * np.sin(5 * t + i)), 0 * t], rnd.choice((0.007, 0.009, 0.013, 0.018)))
    for i in range(flat): y = rnd.uniform(-0.65, 0.65); tube(C + np.c_[0 * t, y - rnd.uniform(-0.12, 0.2) * 4 * t * (1 - t), 0 * t], rnd.choice((0.007, 0.009, 0.012)))          # a band of single cables, one above the other
    k = rnd.randrange(2, n - 1); tube([C[k] - unit(b - a) * 0.16, C[k], C[k] + unit(b - a) * 0.16], 0.075)          # splice box
    if rnd.random() < 0.6: p = C[rnd.randrange(2, n - 1)]; l = rnd.uniform(0.5, 1.5); tube([p, p + s * 0.05 - (0, l * 0.5, 0), p + s * 0.09 - (0, l, 0)], 0.006)


def wires(K, level):
    """Overhead lines: thin wires at the top of the poles, two that cross on their way, and one ragged bundle of telecom cables below them (roam_1.jpg)."""
    K.group = "street_wires"; rnd = random.Random(12); H = dict(pole_line=11.5, pole_transformer=12.6, pole_arms=12.6, pole_multi=12.5, pole_tall=17.0); low = lambda h: 5.0 if h == 11.5 else h - 5.8      # the bundle hangs 6.5 m above the avenue, 5.8 m above the lane
    def run(p, q, along_x):
        (hp, xp, zp), (hq, xq, zq) = p, q; yp, yq = level(xp, zp) + hp, level(xq, zq) + hq; L = math.hypot(xq - xp, zq - zp); k = (L / 33) ** 2; n = 9 if L < 45 else 14; side = lambda u: (0, u) if along_x else (u, 0)
        for u, up in ((-0.95, -0.16), (0.1, 0.24), (0.95, -0.16)): dx, dz = side(u); cable(K, "st_wire", (xp + dx, yp + up, zp + dz), (xq + dx, yq + up, zq + dz), 0.55 * k + rnd.uniform(0, 0.25), 0.007, n)
        for u, v, h, g in ((0.16, -0.12, 2.9, 3.6), (-0.10, 0.20, 3.9, 3.0)): (dx, dz), (ex, ez) = side(u), side(v); cable(K, "st_cable", (xp + dx, yp - h, zp + dz), (xq + ex, yq - g, zq + ez), 0.6 * k + rnd.uniform(0, 0.35), 0.009, n)
        dx, dz = side(-0.16); bundle(K, (xp + dx, yp - low(hp), zp + dz), (xq + dx, yq - low(hq), zq + dz), 0.8 * k, rnd, 10 if L < 45 else 15, 12, 16 if along_x and max(xp, xq) < -190 else 0)
    P = [(11.5, x, z) for x, z in AVENUE]; [run(a, b, True) for a, b in zip(P, P[1:])]; Q = [(H[k], x, z) for k, x, z in LANE]; [run(a, b, False) for a, b in zip([P[4]] + Q, Q)]
    for x, z in SOUTH:      # lines crossing the avenue to the poles on the other side
        a = min(AVENUE, key=lambda p: abs(p[0] - x)); [cable(K, "st_cable", (a[0], level(*a) + 6.6 - 0.2 * i, a[1]), (x, level(x, z) + 6.9 - 0.2 * i, z), rnd.uniform(0.3, 0.8), rnd.choice((0.008, 0.012, 0.02)), 8, rnd) for i in range(4)]
    for (x, z), (u, v, w) in DROPS: [cable(K, "st_cable", (x, level(x, z) + (5.7 if (x, z) in [q[1:] for q in LANE] else 6.5) - 0.12 * i, z), (u + 0.25 * i, level(u, w) + v, w), rnd.uniform(0.25, 0.6), rnd.choice((0.006, 0.009, 0.012)), 7, rnd) for i in range(3)]
    x, z = -200.3, 73.1; [cable(K, "st_cable", (LANE[2][1], level(*LANE[2][1:]) + 5.4 - 0.25 * i, LANE[2][2]), (x, level(x, z) + 8.6 - 0.3 * i, z), 0.12, 0.009, 5, rnd) for i in range(3)]


def build(K, D):
    from b_ground import level, outlines
    walk = outlines()["walkable"]; rnd = random.Random(77); pick = random.Random(5); block = []
    def put(kind, x, z, head, base=None):
        """A vehicle on its wheels: where the traced kerb runs under it, the level of the road counts."""
        L, W = SIZE[base or kind.split("_")[0]]; a = math.radians(head); s, c = math.sin(a), math.cos(a); at = lambda u, v: (x + u * s + v * c, z + u * c - v * s); ys = [level(*at(i * L * 0.33, j * W * 0.4)) for i in (1, -1) for j in (1, -1)]
        D.put(kind, x, z, a, 1.0, None if max(ys + [level(x, z)]) - min(ys + [level(x, z)]) < 0.02 else sorted(ys)[1]); q = Polygon([at(i * L / 2, j * W / 2) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
        if walk.intersects(q): block.append((q, min(ys), 1.0 if "motorcycle" in kind else 1.5))
    for e in CARS.replace("\n", ";").split(";"):
        if e.strip(): k, x, z, h = e.split(); tone = pick.choices(*zip(*TONE[k[1]]))[0]; a, along, side = math.radians(float(h)), max(-0.32, min(0.32, pick.gauss(0, 0.17))), max(-0.12, min(0.12, pick.gauss(0, 0.07))); put(f"{BODY[k[0]]}_{tone}", float(x) + along * math.sin(a) + side * math.cos(a), float(z) + along * math.cos(a) - side * math.sin(a), float(h) + max(-4.5, min(4.5, pick.gauss(0, 1.9))))
    for k, x, z, h in BIG: put(k, x, z, h)
    for x, z, h in RIDDEN: put("motorcycle_ridden", x, z, h, "motorcycle")
    for x0, drift, head, runs in ROWS:
        for a, b in runs:
            z = a + 0.31
            while z < b - 0.2:      # people park as it comes: closer, wider, a gap where somebody has just left
                if pick.random() > 0.11: put("motorcycle", x0 + drift * (z - 28) + max(-0.28, min(0.28, pick.gauss(0, 0.13))), z, head + (180 if pick.random() < 0.22 else 0) + max(-15, min(15, pick.gauss(0, 6.5))))
                z += pick.uniform(0.66, 0.88)
    for x, z, h in BIKES: put("motorcycle", x, z, h + rnd.gauss(0, 5))
    posts = []
    for k, x, z, a in LAMPS: D.put(k, x, z, math.radians(a), 0.70 if k == "lamp_curved" else 1.0); posts.append((x, z, 0.2))
    for i, (x, z) in enumerate(AVENUE + SOUTH): D.put("pole_line", x, z, 0.0); posts.append((x, z, 0.2))
    for k, x, z in LANE: D.put(k, x, z, math.radians(90)); posts.append((x, z, 0.22))
    D.put("pole_line", -244.7, 188.3, 0.4); posts.append((-244.7, 188.3, 0.2))          # the group in front of the School for Ministers, sfm_video_3
    for x, z in ((-243.9, 188.3), (-283.9, 188.6)): D.put("lamp_single", x, z, math.radians(-90)); posts.append((x, z, 0.2))
    D.put("pole_multi", -195.9, -185.5, math.radians(120)); posts.append((-195.9, -185.5, 0.22))      # behind the utility house, two sight lines of 2024 and 2026 cross there, +-5 m
    D.put("pole_mast", -200.3, 73.1, math.radians(35)); posts.append((-200.3, 73.1, 0.26))
    D.put("flag_ph", -7.1, 22.7, 0.45, 1.0, 0.95); D.put("flag_neu", 7.1, 22.7, 0.45, 1.0, 0.95)      # they stand in the planters of the lower stairs
    D.put("board_directory", 11.7, 23.62, math.radians(-6), 1.0, level(11.7, 26.4) + 0.56)              # on the stepped pedestal
    for x, z, h in ((-208.6, 76.8, 62), (-209.1, 72.9, 75), (-209.4, 67.5, 20)): D.put("barrier_yellow", x, z, math.radians(h)); posts.append((x, z, 0.35))
    for x, z, h in ((-245.8, -217.2, -7),): D.put("barrier_white", x, z, math.radians(h)); posts.append((x, z, 0.5))
    for x, z in ((1.2, 170.6), (6.3, 170.9), (-2.4, 170.4), (24.9, 28.0), (47.9, 28.2), (62.6, 28.0)): D.put("cone", x, z, x)
    for i, (x, z, h) in enumerate(((74.1, 88.6, 90), (74.1, 89.4, 86), (74.2, 90.3, 94), (-202.4, 95.2, 0), (-201.6, 95.2, 5))): D.put("bin_green", x, z, math.radians(h)); posts.append((x, z, 0.36))
    wires(K, level)
    # neighbours that leave less than 0.6 m become one block, so nobody gets caught between two motorcycles or cars
    for h in sorted({h for _, _, h in block}):
        mine = [(q, y) for q, y, hh in block if hh == h]; g = unary_union([q.buffer(0.31, join_style=2) for q, _ in mine]).buffer(-0.27, join_style=2)
        for p in getattr(g, "geoms", [g]): ys = [y for q, y in mine if q.intersects(p)]; parts.col_poly(K, list(Polygon(p.exterior).simplify(0.08).exterior.coords)[:-1], min(ys) - 0.05, max(ys) + h)
    for x, z, r in posts:
        if walk.contains(Point(x, z)): y = level(x, z); parts.col(K, x - r, x + r, y - 0.05, y + 2.2, z - r, z + r)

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
    ("st_yellow", "metal", "#e2a91a", dict(dirt=0.35, rust=0.12)), ("st_black", "metal", "#1b1c1e", dict(dirt=0.3)), ("st_white", "metal", "#dddcd6", dict(dirt=0.4, rust=0.08)), ("st_bin", "plastic", "#2c6643", dict(dirt=0.4)), ("st_rubber", "plastic", "#1a1a1b", {}),
    ("st_orange", "plastic", "#d8531b", dict(dirt=0.4)), ("st_band", "plastic", "#dcdddb", dict(dirt=0.3)), ("st_paper", "plain", "#d3d0c4", {}), ("st_clay", "plastic", "#6d4a39", {}), ("st_tank", "metal", "#8f9793", dict(dirt=0.6, rust=0.12)),
    ("st_steel", "metal", "#767b80", dict(dirt=0.6, rust=0.15)), ("st_cable", "plastic", "#141415", {}), ("st_wire", "plastic", "#3a3b3d", {}), ("st_bag", "plastic", "#0f1011", {}), ("st_boardgreen", "metal", "#0b5a37", dict(dirt=0.2)), ("st_red", "metal", "#a81a1c", dict(dirt=0.3)), ("st_slat", "wood", "#7a5a3e", {}),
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
    M = Model(); q = bspline([(0, 0, 0.0), (0, 0, 1.6), (0, 0, 3.4), (0.02, 0, 4.7), (0.30, 0, 5.75), (0.95, 0, 6.35), (1.35, 0, 6.55)], 30); M.tube("st_galv", q, np.linspace(0.075, 0.030, 30), 14); M.box("st_plinth", (-0.17, -0.17, -0.25), (0.17, 0.17, 0.04), 0.01)
    for i in range(5): M.lathe("st_yellow" if i % 2 == 0 else "st_black", [(0.0785, 0.05 + i * 0.13), (0.0785, 0.18 + i * 0.13)], (0, 0, 0), (0, 0, 1), 16)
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
    """Round spun-concrete pole. `kind`: t transformer and low arm, x crossed double arms, c telecom pole with clamps and coils."""
    M = Model(); rnd = random.Random(seed); M.tube("st_concrete", [(0, 0, z) for z in np.linspace(-0.4, h, 7)], np.linspace(r0, r1, 7), 22); R = lambda z: r0 + (r1 - r0) * z / h
    if kind == "t": transformer(M, h - 2.3, R(h - 2.3), 180); side_arms(M, h - 4.7, R(h - 4.7), 0, 1.25); coil(M, h - 5.3, R(h - 5.3), 200, 0.34, 7, seed)
    if kind == "x": side_arms(M, h - 3.9, R(h - 3.9), 200, 1.5); side_arms(M, h - 4.25, R(h - 4.25), -35, 1.4)
    if kind in "tc":      # three primary conductors on a cross arm at the top
        z = h - 0.45; M.box("st_steel", (-0.05, -1.05, z - 0.05), (0.05, 1.05, z + 0.05), 0.004); [M.tube("st_steel", [(0.03, s * 0.75, z - 0.03), (0.05, s * 0.06, z - 0.62)], 0.012, 5) for s in (1, -1)]
        for y in (-0.95, 0.0, 0.95): b = z + 0.05 if y else h; M.lathe("st_clay", [(0.012, 0.0), (0.012, 0.10), (0.055, 0.11), (0.058, 0.14), (0.032, 0.155), (0.050, 0.18), (0.050, 0.20), (0.028, 0.22), (0.032, 0.25), (0, 0.26)], (0, y, b), (0, 0, 1), 12)
    for z in (h - 5.0, h - 4.5, h - 6.1): M.lathe("st_steel", [(R(z) + 0.002, z - 0.03), (R(z) + 0.010, z - 0.028), (R(z) + 0.010, z + 0.028), (R(z) + 0.002, z + 0.03)], (0, 0, 0), (0, 0, 1), 18)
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
    L = lambda P: smax(smax(np.abs(P[:, 0]) - 0.305, np.abs(P[:, 1]) - 0.365, 0.06), np.abs(P[:, 2] - 0.995 - 0.05 * (1 - (P[:, 1] / 0.37) ** 2)) - 0.028, 0.02); i = M.mark(); M.blob("st_bin", L, (-0.36, -0.42, 0.93), (0.36, 0.42, 1.10), 0.04); M.move(i, turn("x", -9 if bag else 0), about=(0, 0.36, 1.0))
    M.tube("st_bin", [(-0.25, 0.40, 0.985), (0.25, 0.40, 0.985)], 0.017, 8); [M.box("st_bin", (x - 0.012, 0.32, 0.955), (x + 0.012, 0.41, 1.0)) for x in (-0.24, 0, 0.24)]; M.tube("st_black", [(-0.26, 0.25, 0.10), (0.26, 0.25, 0.10)], 0.011, 6)
    for s in (1, -1): M.lathe("st_rubber", [(0, 0.028), (0.045, 0.026), (0.075, 0.030), (0.098, 0.024), (0.100, 0), (0.098, -0.024), (0.075, -0.030), (0, -0.028)], (s * 0.275, 0.25, 0.10), (1, 0, 0), 22)
    if bag:
        rnd = np.random.default_rng(seed); K = rnd.normal(0, 1, (10, 3)) * 7; ph = rnd.random(10) * 6; F = lambda P: smin(np.linalg.norm((P - (-0.08, -0.03, 1.16)) / (1.15, 1.2, 0.85), axis=1) - 0.185, np.linalg.norm((P - (0.13, 0.05, 1.15)) / (1.0, 1.15, 0.8), axis=1) - 0.150, 0.04) + 0.010 * sum(np.abs(np.sin(P @ k + p)) for k, p in zip(K, ph)) / 3; M.blob("st_bag", F, (-0.40, -0.36, 0.94), (0.42, 0.36, 1.44), 0.030)
    return M


def bench():
    """Slatted bench on two cast frames."""
    M = Model()
    for x in (-0.68, 0.68): M.tube("st_black", bspline([(x, -0.22, 0), (x, -0.21, 0.24), (x, -0.20, 0.41), (x, 0.02, 0.41), (x, 0.20, 0.42), (x, 0.25, 0.62), (x, 0.30, 0.84)], 16), 0.019, 8); M.tube("st_black", [(x, 0.18, 0.41), (x, 0.26, 0)], 0.019, 8)
    for i in range(5): M.box("st_slat", (-0.80, -0.215 + i * 0.090, 0.430), (0.80, -0.140 + i * 0.090, 0.456), 0.006)
    for i in range(3): j = M.mark(); M.box("st_slat", (-0.80, -0.013, -0.036), (0.80, 0.013, 0.036), 0.006); M.move(j, turn("x", -13), (0, 0.232 + i * 0.026, 0.545 + i * 0.105))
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
def drape(L, H, wind=1.55, seed=3, nx=46, nz=24, steps=620):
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
    P = _cloth[image]; nz, nx = P.shape[:2]; W = P.reshape(-1, 3) + (0.075, 0, h - 0.22); T = V.grid_faces(nz, nx); uv = np.stack([np.tile(np.linspace(0, 1, nx), nz), np.repeat(np.linspace(1, 0, nz), nx)], 1); N = V.smooth_normals(W, T); M.add("img_" + image, W + N * 0.0015, T, N, uv); M.add("img_" + image, W - N * 0.0015, T[:, ::-1], -N, uv)
    M.tube("st_wire", bspline([(0.060, 0, h - 0.06), (0.075, 0, h - 0.22), (0.075, 0, h - 0.22 - H), (0.072, 0.01, h * 0.45), (0.066, 0, 1.35)], 14), 0.003, 4); M.tube("st_wire", [(-0.045, 0.03, h - 0.06), (-0.066, 0.03, 1.35)], 0.003, 4); M.box("st_steel", (0.045, -0.02, 1.25), (0.080, 0.02, 1.45), 0.005); return M


# ------------------------------------------------------------------ riders
def rider(shirt="#23324a", pants="#1c1d22", lid="gloss"):
    """Somebody riding a scooter, only for moving traffic seen from the pavement or farther."""
    for n, c in (("st_shirt" + shirt[1:], shirt), ("st_pants" + pants[1:], pants)):
        if n not in look.SPEC: look.define(n, "plain", c)
    M = Model(); sm = lambda *f: __import__("functools").reduce(lambda a, b: smin(a, b, 0.05), f); hip, neck = (0, 1.22, 0.90), (0, 1.03, 1.42)
    torso = lambda P: sm(capsule(P * (0.72, 1, 1), hip, (0, 1.10, 1.27), 0.125), capsule(P, (-0.13, 1.07, 1.34), (0.13, 1.07, 1.34), 0.085), *(capsule(P, (s * 0.19, 1.06, 1.34), (s * 0.30, 0.99, 1.10), 0.052) for s in (1, -1)), *(capsule(P, (s * 0.30, 0.99, 1.10), (s * 0.31, 0.76, 1.04), 0.042) for s in (1, -1)))
    legs = lambda P: sm(capsule(P, (-0.09, 1.22, 0.88), (0.09, 1.22, 0.88), 0.125), *(capsule(P, (s * 0.10, 1.18, 0.86), (s * 0.17, 0.80, 0.78), 0.082) for s in (1, -1)), *(capsule(P, (s * 0.17, 0.80, 0.78), (s * 0.13, 0.86, 0.42), 0.058) for s in (1, -1)))
    M.blob("st_shirt" + shirt[1:], torso, (-0.45, 0.62, 0.70), (0.45, 1.45, 1.52), 0.045); M.blob("st_pants" + pants[1:], legs, (-0.33, 0.66, 0.32), (0.33, 1.42, 1.06), 0.045)
    for s in (1, -1): M.blob("trim", lambda P: capsule(P, (s * 0.13, 0.90, 0.385), (s * 0.13, 0.76, 0.375), 0.045), (s * 0.13 - 0.08, 0.66, 0.30), (s * 0.13 + 0.08, 1.0, 0.46), 0.03); M.blob("skin", lambda P: capsule(P, (s * 0.31, 0.75, 1.04), (s * 0.31, 0.69, 1.02), 0.036), (s * 0.31 - 0.07, 0.62, 0.95), (s * 0.31 + 0.07, 0.82, 1.11), 0.026)
    M.blob("skin", lambda P: capsule(P, neck, (0, 1.00, 1.55), 0.055), (-0.1, 0.9, 1.34), (0.1, 1.15, 1.64), 0.03); V.helmet(M, (0, 0.985, 1.61), lid); return M


V.PLAIN["skin"] = ("#8a5a40", 0.6, 0)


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
    pole_transformer=[lambda: utility_pole(12.6, 0.19, 0.115, "t", 3)], pole_arms=[lambda: utility_pole(12.6, 0.20, 0.12, "x", 5)], pole_line=[lambda: utility_pole(11.5, 0.175, 0.105, "c", 7), lambda: utility_pole(11.5, 0.175, 0.105, "c", 11), lambda: utility_pole(11.5, 0.175, 0.105, "t", 13)], pole_mast=[corner_mast],
    barrier_yellow=[barrier_yellow], barrier_white=[barrier_white], cone=[cone], bin_green=[wheeled_bin, lambda: wheeled_bin(True, 2), wheeled_bin, lambda: wheeled_bin(True, 5)], bench=[bench], sign_noparking=[lambda: sign_post("noparking", 0.45, 0.57, 1.55)], board_directory=[directory_board], hose_cabinet=[hose_cabinet],
    flag_ph=[lambda: flagpole("flag_ph", 2.0, 1.0, seed=3)], flag_neu=[lambda: flagpole("flag_neu", 1.8, 1.2, seed=8)],
)
HAVEN = dict(car_covered=("covered_car", None), chair=("plastic_monobloc_chair_01", None), cctv=("security_camera_01", lambda n: n == "security_camera_01"), bin_steel=("metal_trash_can", lambda n: n.startswith("metal_trash_can_rust")))
RIDERS = ((0, "#2b3f63", "#1c1d22", "gloss"), (1, "#7d2a2c", "#26282d", "white_plastic"), (3, "#c9c6bb", "#2a2f3a", "red_plastic"), (2, "#30383a", "#3b3a36", "gloss"))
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
    for q in M.parts: q[0] = p if q[0] == "paint" else "img_plate0" if q[0] == "img_plate_a" else q[0]; q[1] = q[1] - (0, 0.95, 0)
    V.IMAGES["plate0"] = V.plate_image(V.PLATES[0]); return M


def hires(kind):
    """Variants of a kind, each a list of Blender objects standing on the origin. Kinds: motorcycle, motorcycle_ridden, <body>_<colour> and the furniture above."""
    body, _, colour = kind.partition("_")
    if kind == "motorcycle": n = [("scooter", i) for i in range(len(V.SCOOTERS))] + [("underbone", i) for i in range(len(V.UNDERBONES))]; order = [0, 7, 1, 2, 8, 3, 4, 9, 5, 6, 10]; return [V.model(n[k][0], plate=j, variant=n[k][1]) for j, k in enumerate(order)]
    if kind == "motorcycle_ridden": return [_objects(f"ridden{i}", lambda: _rider_bike(i)) for i in range(len(RIDERS))]
    if kind == "bicycle": return [V.model("bicycle", variant=i) for i in range(2)]
    if kind == "tricycle": return [V.model("tricycle", plate=i, variant=i) for i in range(2)]
    if (body in V.CARS or body in V.HEAVY) and colour in V.PAINT: return [V.model(body, colour, plate=j + sum(map(ord, kind))) for j in range(3)]
    if kind in HAVEN: name, keep = HAVEN[kind]; return [_haven(name, keep or (lambda n: True))]
    if kind in FURNITURE: pictures(); return [_objects(f"{kind}{i}", f) for i, f in enumerate(FURNITURE[kind])]
    return None


def build(K, D):
    pass

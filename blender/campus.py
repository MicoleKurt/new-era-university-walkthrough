"""Builds the New Era University main campus: public/models/campus.glb and public/data/campus.json.

Building outlines, roads and the rotunda follow OpenStreetMap (© OpenStreetMap contributors, ODbL).
Bay counts, storeys, facades and materials follow the university's published photographs. Heights are estimated.
Model x runs east and z runs south; the origin is the foot of the main entrance facade.
Run: python blender/campus.py
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from kit import Face, Kit
from surfaces import TILE, material, textures
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = random.Random(1975)
K = Kit()

FLOOR = 2.4          # entrance floor; the ground floor sits half a storey into the slope
FH = 3.6             # storey height
EAVE = FLOOR + 3 * FH
LOW = -1.5           # rotunda and parking level
BAY = 3.83
PX = 13.2             # half width of the entrance block; the front wings start here
XC = PX + 12 * BAY + 5.5  # inner face of the end pavilions
NB = 12              # bays per front wing, counted from the aerial photograph
X_MIN, X_MAX, Z_MIN, Z_MAX = -326, 140, -240, 200


# ------------------------------------------------------------------ materials
def materials(T):
    st = dict(albedo=T["stucco"], normal=T["stucco_n"], orm=T["stucco_orm"])
    co = dict(albedo=T["concrete"], normal=T["concrete_n"], orm=T["concrete_orm"])
    sl = dict(albedo=T["slab"], normal=T["slab_n"], orm=T["slab_orm"])
    se = dict(albedo=T["seam"], normal=T["seam_n"], orm=T["seam_orm"])
    M = {
        "wall": material("wall", "#dfc9b2", **st),
        "wall_is": material("wall_is", "#e6cfa9", **st),
        "trim": material("trim", "#efe6d6", **st),
        "white": material("white", "#f6f4ee", **st),
        "red": material("red", "#f0dcd6", albedo=T["tile_red"], normal=T["tile_red_n"], orm=T["tile_red_orm"]),
        "red_paint": material("red_paint", "#9c2f22", **st),
        "soffit": material("soffit", "#7a4335", 0.75),
        "concrete": material("concrete", "#b9b4aa", **co),
        "concrete_dark": material("concrete_dark", "#7f7b74", **co),
        "blue": material("blue", "#1c4aac", **st),
        "green": material("green", "#07834c", **st),
        "green_dark": material("green_dark", "#07603c", rough=0.5),
        "roof_white": material("roof_white", "#f3f2ee", 0.5, **se),
        "roof_teal": material("roof_teal", "#5fa9ac", 0.45, **se),
        "roof_grey": material("roof_grey", "#7a7d80", 0.5, **se),
        "capiz": material("GLASS_capiz", "#ffffff", albedo=T["capiz"], normal=T["capiz_n"], orm=T["capiz_orm"]),
        "alu": material("GLASS_alu", "#ffffff", albedo=T["alu"], normal=T["alu_n"], orm=T["alu_orm"]),
        "glass": material("GLASS_dark", "#16262b", 0.06),
        "grille": material("grille", "#d8d6ce", 0.7, albedo=T["grille"]),
        "metal": material("metal", "#c9ccce", 0.35, 0.8),
        "iron": material("iron", "#d9d6cf", 0.5, 0.2),
        "steel_blue": material("steel_blue", "#3d6f9e", 0.45, 0.1),
        "floor": material("floor", "#ffffff", albedo=T["floor"], normal=T["floor_n"], orm=T["floor_orm"]),
        "asphalt": material("asphalt", "#ffffff", albedo=T["asphalt"], normal=T["asphalt_n"], orm=T["asphalt_orm"]),
        "paving": material("paving", "#d6cfc1", **sl),
        "paver": material("paver", "#ffffff", albedo=T["paver"], normal=T["paver_n"], orm=T["paver_orm"]),
        "grass": material("grass", "#ffffff", albedo=T["grass"], normal=T["grass_n"], orm=T["grass_orm"]),
        "paint": material("paint", "#e9e7df", 0.8),
        "yellow": material("yellow", "#e2b21c", 0.7),
        "black": material("black", "#1c1c1c", 0.7),
        "copper": material("copper", "#b9785a", 0.42, 0.35), "beige": material("beige", "#e0d2c0", **st), "navy": material("navy", "#253974", **st), "grey": material("grey", "#c9c9d0", **st),
        "gold": material("gold", "#e39a1f", 0.38, 0.25),
        "door": material("door", "#5b3a26", 0.55),
        "lamp": material("LAMP_warm", "#fff3dc", 0.5, emit="#ffe2b0", estr=1.0),
        "flag_blue": material("flag_blue", "#0038a8", 0.8), "flag_red": material("flag_red", "#ce1126", 0.8),
        "flag_white": material("flag_white", "#f7f7f5", 0.8), "flag_green": material("flag_green", "#0b7a43", 0.8),
        "sign_green": material("sign_green", "#0d5f3a", 0.45),
        "city": material("city", "#cfc6b8", 0.95, albedo=T["city"]), "city2": material("city2", "#b7c0bd", 0.95, albedo=T["city"]), "city_road": material("city_road", "#5d5f5e", 0.95), "city_grey": material("city_grey", "#8d9294", 0.9), "city_ground": material("city_ground", "#66724a", 1.0), "city_roof": material("city_roof", "#8a5a4c", 0.95), "city_blue": material("city_blue", "#6f8f9e", 0.95),
    }
    same = dict(stucco="wall wall_is trim white blue green red_paint beige navy grey", concrete="concrete concrete_dark", slab="paving", seam="roof_white roof_teal roof_grey",
                tile_red="red", paver="paver", floor="floor", asphalt="asphalt", grass="grass", grille="grille", city="city city2")
    for tex, names in same.items():
        for k in names.split():
            K.tile[k] = TILE[tex]
    return M


# ------------------------------------------------------------------ building parts
def col(x0, x1, y0, y1, z0, z1):
    g, K.group = K.group, "COL"
    K.box("none", x0, x1, y0, y1, z0, z1)
    K.group = g


def col_ramp(x0, x1, z0, y0, z1, y1):
    g, K.group = K.group, "COL"
    K.poly("none", [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0))
    K.group = g


def atlas_uv(q=None):
    q = R.randrange(4) if q is None else q
    u, v = (q % 2) * 0.5, (q // 2) * 0.5
    e = 0.002
    return [(u + e, v + e), (u + 0.5 - e, v + e), (u + 0.5 - e, v + 0.5 - e), (u + e, v + 0.5 - e)]


def aircon(F, u, v):
    F.box("grille", u - 0.36, u + 0.36, v, v + 0.46, 0.0, 0.42, "")
    F.box("concrete", u - 0.40, u + 0.40, v - 0.06, v, 0.0, 0.46)


def bay(F, u0, w, v, h, wall, peak=False, ac=0.75, wh=1.95, sill=0.95, win="capiz", ledge=True):
    """One window bay with a recessed window, sill ledge and optional gabled head."""
    a, b = u0 + 0.52, u0 + w - 0.52
    s, t = v + sill, v + sill + wh
    d = -0.16
    m = (a + b) / 2
    F.quad(wall, u0, u0 + w, v, s)
    F.quad(wall, u0, a, s, v + h)
    F.quad(wall, b, u0 + w, s, v + h)
    q = atlas_uv()
    if peak:
        s2 = t - 0.45
        F.poly(wall, [(a, s2), (m, t + 0.12), (m, v + h), (a, v + h)])
        F.poly(wall, [(m, t + 0.12), (b, s2), (b, v + h), (m, v + h)])
        full = t + 0.12 - s
        vv = lambda y: q[0][1] + (y - s) / full * 0.496
        F.poly(win, [(a, s), (b, s), (b, s2), (m, t + 0.12), (a, s2)], d, [(q[0][0], vv(s)), (q[1][0], vv(s)), (q[1][0], vv(s2)), ((q[0][0] + q[1][0]) / 2, vv(t + 0.12)), (q[0][0], vv(s2))])
        top = s2
        for p, r in (((a, s2), (m, t + 0.12)), ((m, t + 0.12), (b, s2))):
            F.k.poly(wall, [F.p(*p, d), F.p(*r, d), F.p(*r, 0), F.p(*p, 0)], (0, -1, 0))
    else:
        F.quad(wall, a, b, t, v + h)
        F.quad(win, a, b, s, t, d, q)
        F.k.poly(wall, [F.p(a, t, d), F.p(b, t, d), F.p(b, t, 0), F.p(a, t, 0)], (0, -1, 0))
        top = t
    for u, sgn in ((a, 1), (b, -1)):
        F.k.poly(wall, [F.p(u, s, d), F.p(u, top, d), F.p(u, top, 0), F.p(u, s, 0)], (sgn * F.u[0], 0, sgn * F.u[1]))
    F.box("trim", a - 0.12, b + 0.12, s - 0.12, s, -0.16, 0.14)
    if ledge:
        F.box("trim", u0 + 0.22, u0 + w - 0.22, top + 0.42 if not peak else t + 0.45, (top + 0.42 if not peak else t + 0.45) + 0.1, 0, 0.34)
    if R.random() < ac:
        aircon(F, m + R.choice([-0.55, 0, 0, 0.55]), s + wh * 0.42)


def wing(F, u0, nb, bw, v0, floors, fh, wall, eave=1.7, **kw):
    """Repeated bays with full-height pilasters, curved eave brackets, soffit and fascia."""
    L = nb * bw
    top = v0 + floors * fh
    core(F, 0.0 + u0, u0 + L, 0, top)
    if v0 > 2:
        for i in range(nb):
            bay(F, u0 + i * bw, bw, 0, v0, wall, ac=0.15, wh=1.1, sill=0.75, ledge=False)
        F.box("concrete_dark", u0, u0 + L, 0, 0.35, 0, 0.08)
    elif v0 > 0.2:
        F.box("concrete_dark", u0, u0 + L, 0, v0, -0.02, 0.06)
    for i in range(nb):
        for f in range(floors):
            bay(F, u0 + i * bw, bw, v0 + f * fh, fh, wall, peak=f == floors - 1, **kw)
    for i in range(nb + 1):
        u = u0 + i * bw
        F.box(wall, u - 0.24, u + 0.24, 0, top - 0.9, 0, 0.42, "")
        pts = [(0, top - 1.9), (0.42, top - 1.35), (0.72, top - 0.75), (eave - 0.1, top - 0.28), (eave - 0.1, top), (0, top)]
        F.profile("trim", pts, u - 0.17, u + 0.17)
    F.k.poly("soffit", [F.p(u0 - 0.2, top, 0), F.p(u0 + L + 0.2, top, 0), F.p(u0 + L + 0.2, top, eave), F.p(u0 - 0.2, top, eave)], (0, -1, 0))
    F.box("concrete_dark", u0 - 0.2, u0 + L + 0.2, top, top + 0.5, eave - 0.15, eave + 0.1)


def core(F, u0, u1, v0, v1):
    F.quad("soffit", u0, u1, v0, v1, -0.34)


def corridor(F, u0, nb, bw, v0, floors, fh, depth=2.4):
    """Open gallery facing a courtyard, with doors and windows behind."""
    L = nb * bw
    for f in range(floors):
        v = v0 + f * fh
        F.quad("wall", u0, u0 + L, v, v + fh, -depth)
        if f:
            F.box("trim", u0, u0 + L, v - 0.35, v, -0.02, 0.12)
            F.box("wall", u0, u0 + L, v, v + 1.0, -0.14, 0.0)
            F.box("trim", u0, u0 + L, v + 1.0, v + 1.1, -0.2, 0.06)
        K.poly("floor", [F.p(u0, v, -depth), F.p(u0 + L, v, -depth), F.p(u0 + L, v, 0), F.p(u0, v, 0)], (0, 1, 0))
        K.poly("white", [F.p(u0, v + fh - 0.35, -depth), F.p(u0 + L, v + fh - 0.35, -depth), F.p(u0 + L, v + fh - 0.35, 0), F.p(u0, v + fh - 0.35, 0)], (0, -1, 0))
        for i in range(nb):
            u = u0 + i * bw
            F.box("door", u + 0.5, u + 1.45, v, v + 2.15, -depth, -depth + 0.06)
            F.quad("capiz", u + 1.9, u + bw - 0.5, v + 1.0, v + 2.6, -depth + 0.03, atlas_uv())
            if i % 2 == 0:
                F.box("lamp", u + bw - 0.6, u + bw + 0.6, v + fh - 0.41, v + fh - 0.35, -depth / 2 - 0.08, -depth / 2 + 0.08)
    top = v0 + floors * fh
    for i in range(nb + 1):
        u = u0 + i * bw
        F.box("wall", u - 0.2, u + 0.2, v0, top, -0.2, 0.2)
        F.profile("trim", [(0.2, top - 1.1), (1.2, top - 0.2), (1.2, top), (0.2, top)], u - 0.14, u + 0.14)
    K.poly("soffit", [F.p(u0, top, 0), F.p(u0 + L, top, 0), F.p(u0 + L, top, 1.3), F.p(u0, top, 1.3)], (0, -1, 0))
    F.box("concrete_dark", u0, u0 + L, top, top + 0.45, 1.2, 1.4)
    a, b = F.p(u0, v0, -depth), F.p(u0 + L, top, -depth - 0.4)
    col(a[0], b[0], v0 - 0.5, top, a[2], b[2])


def hip(mat, x0, x1, z0, z1, y, rise, over=0.0, ends=True):
    """Hip roof with seams running down the slope."""
    x0, x1, z0, z1 = x0 - over, x1 + over, z0 - over, z1 + over
    along_x = (x1 - x0) >= (z1 - z0)
    t = K.tile[mat]
    half = (min(x1 - x0, z1 - z0)) / 2
    Y = y + rise
    if along_x:
        zc, a, b = (z0 + z1) / 2, x0 + (half if ends else 0), x1 - (half if ends else 0)
        r0, r1 = (a, Y, zc), (b, Y, zc)
    else:
        xc, a, b = (x0 + x1) / 2, z0 + (half if ends else 0), z1 - (half if ends else 0)
        r0, r1 = (xc, Y, a), (xc, Y, b)
    c = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    faces = ([c[0], c[1], r1, r0], [c[2], c[3], r0, r1], [c[1], c[2], r1], [c[3], c[0], r0]) if along_x else (
        [c[1], c[2], r1, r0], [c[3], c[0], r0, r1], [c[0], c[1], r0], [c[2], c[3], r1])
    for f in faces:
        horiz_x = abs(f[0][0] - f[1][0]) > abs(f[0][2] - f[1][2])
        k = math.hypot(half, rise) / half
        uv = [((p[0] if horiz_x else p[2]) / t, (abs(p[2] - f[0][2]) if horiz_x else abs(p[0] - f[0][0])) * k / t) for p in f]
        n = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))
        K.poly(mat, f, (0, 1, 0), uv)
    if over:
        K.poly("soffit", c, (0, -1, 0))


def eave_ring(x0, x1, z0, z1, y, over, mat="concrete_dark", h=0.5):
    o, i = over + 0.1, over - 0.15
    K.box(mat, x0 - o, x1 + o, y, y + h, z1 + i, z1 + o)
    K.box(mat, x0 - o, x1 + o, y, y + h, z0 - o, z0 - i)
    K.box(mat, x0 - o, x0 - i, y, y + h, z0 - i, z1 + i)
    K.box(mat, x1 + i, x1 + o, y, y + h, z0 - i, z1 + i)


def text(s, x, y, z, size, mat, sx=1.0, depth=0.06, face="Z"):
    c = bpy.data.curves.new("txt", "FONT")
    c.body, c.size, c.align_x, c.align_y, c.extrude, c.resolution_u = s, size, "CENTER", "CENTER", depth, 3
    for f in ("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(f):
            c.font = bpy.data.fonts.load(f, check_existing=True)
            break
    o = bpy.data.objects.new("txt", c)
    bpy.context.scene.collection.objects.link(o)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    for p in me.polygons:
        pts = []
        for vi in p.vertices:
            v = me.vertices[vi].co
            if face == "Z":
                pts.append((x + v.x * sx, y + v.y, z + v.z))
            elif face == "z":
                pts.append((x - v.x * sx, y + v.y, z - v.z))
            elif face == "x":
                pts.append((x - v.z, y + v.y, z + v.x * sx))
            else:
                pts.append((x + v.z, y + v.y, z - v.x * sx))
        n = p.normal
        nn = {"Z": (n.x, n.y, n.z), "z": (-n.x, n.y, -n.z), "X": (n.z, n.y, -n.x), "x": (-n.z, n.y, n.x)}[face]
        K.poly(mat, pts, nn)
    bpy.data.objects.remove(o)


def stairs(x0, x1, ztop, ytop, n, rise, run, mat="concrete"):
    for i in range(n):
        y = ytop - (i + 1) * rise
        K.box(mat, x0, x1, ytop - n * rise, y + (0 if i == n - 1 else 0), ztop + i * run, ztop + (i + 1) * run, "yzZ") if i < n - 1 else None
        K.poly(mat, [(x0, y, ztop + i * run), (x1, y, ztop + i * run), (x1, y + rise, ztop + i * run), (x0, y + rise, ztop + i * run)], (0, 0, 1))
        K.box("trim", x0, x1, y + rise - 0.03, y + rise + 0.004, ztop + i * run - 0.04, ztop + i * run + 0.02, "yz")
    col_ramp(x0, x1, ztop - 0.02, ytop, ztop + n * run, ytop - n * rise)


# ------------------------------------------------------------------ main building
def main_building():
    K.group = "main"
    # front wings
    for side in (-1, 1):
        xa = -PX - NB * BAY if side < 0 else PX
        F = Face(K, (xa, 0, 0), "Z")
        wing(F, 0, NB, BAY, FLOOR, 3, FH, "wall", ac=0.85)
        xb = xa + NB * BAY
        # roof of the front wing: a low ridge parallel to the road
        t = K.tile["roof_white"]
        e, r = EAVE + 0.5, EAVE + 2.3
        for z0, z1, n in ((1.75, -6.5, 1), (-14.4, -6.5, -1)):
            y0 = e if n > 0 else e - 0.05
            K.poly("roof_white", [(xa, y0, z0), (xb, y0, z0), (xb, r, z1), (xa, r, z1)], (0, 1, 0), [(xa / t, 0), (xb / t, 0), (xb / t, 8.3 / t), (xa / t, 8.3 / t)])
        # louvred stair bay beside each tower, white fins and a projecting cap slab
        for u0 in ((10.7, PX) if side > 0 else (-PX, -10.7)), ((xb, xb + 2.2) if side > 0 else (xa - 2.2, xa)):
            a, b = u0
            K.box("red", a, b, 0, EAVE + 0.4, -6, 0.1, "yz")
            for i in range(3):
                u = a + 0.25 + i * (b - a - 0.5) / 2
                K.box("white", u - 0.16, u + 0.16, 0, EAVE + 0.4, 0.1, 0.75, "yz")
            for i in range(2):
                u = a + 0.25 + (i + 0.5) * (b - a - 0.5) / 2
                w = (b - a - 0.5) / 2 - 0.34
                for f in range(4):
                    v = 0.5 + f * 3.3
                    K.box("glass", u - w / 2, u + w / 2, v, v + 2.3, 0.1, 0.16, "yz")
                    for j in range(6):
                        K.box("trim", u - w / 2, u + w / 2, v + 0.15 + j * 0.38, v + 0.2 + j * 0.38, 0.16, 0.34, "z")
            K.box("concrete_dark", a - 0.5, b + 0.5, EAVE + 0.4, EAVE + 1.1, -4, 1.9)
        # end tower
        ta, tb = (xb + 2.2, xb + 5.5) if side > 0 else (xa - 5.5, xa - 2.2)
        K.box("red", ta, tb, 0, EAVE + 2.6, -6, 2.2, "y", top="concrete_dark")
        K.box("concrete_dark", ta - 0.15, tb + 0.15, EAVE + 2.6, EAVE + 2.85, -6.1, 2.35)
        col(-XC if side < 0 else 18.6, -18.6 if side < 0 else XC, 0, EAVE, -10.6, 0.45)
        for z0, z1 in ((-13, -6), (-46, -33)):
            K.box("wall", *sorted((XC * side, (XC - 0.3) * side)), 0, EAVE + 0.45, z0, z1)
        col(min(ta, tb), max(ta, tb), 0, EAVE, -6, 2.2)
        # end pavilion with its own large hip roof
        pa, pb = (XC, XC + 25) if side > 0 else (-XC - 25, -XC)
        z0, z1, H = (-36, -6, 15.2) if side > 0 else (-42, -9, 15.2)
        for face, org, L in (("Z", (pa, 0, z1), pb - pa), ("z", (pb, 0, z0), pb - pa), ("X", (pb, 0, z1), z1 - z0), ("x", (pa, 0, z0), z1 - z0)):
            G = Face(K, org, face)
            core(G, 0.35, L - 0.35, 3.9 if side < 0 else 0, H - 0.3)
            nb = round(L / 4.7)
            bw = L / nb
            for i in range(nb):
                K_open = i in (0, nb - 1)
                for f in range(4):
                    v = 0.35 + f * 3.5
                    if side < 0 and f == 0:
                        G.quad("wall", i * bw, (i + 1) * bw, v, v + 3.5, -3.2)
                        K.poly("white", [G.p(i * bw, v + 3.4, -3.2), G.p((i + 1) * bw, v + 3.4, -3.2), G.p((i + 1) * bw, v + 3.4, 0), G.p(i * bw, v + 3.4, 0)], (0, -1, 0))
                        G.box("wall", i * bw, (i + 1) * bw, v + 2.9, v + 3.5, -0.3, 0)
                    elif K_open:
                        G.quad("wall", i * bw, (i + 1) * bw, v, v + 3.5)
                    else:
                        bay(G, i * bw, bw, v, 3.5, "wall", ac=0.35, wh=1.5 if f < 3 else 0.9, sill=1.0 if f < 3 else 1.5, ledge=False)
            G.box("concrete_dark", 0, L, 0, 0.35, 0, 0.08)
            for i in range(nb + 1):
                G.box("trim", max(0, i * bw - 0.2), min(L, i * bw + 0.2), 0, H - 0.25, 0, 0.3)
            G.box("trim", 0, L, 7.2, 7.4, 0, 0.36)
        eave_ring(pa, pb, z0, z1, H - 0.25, 2.0)
        hip("roof_white", pa, pb, z0, z1, H + 0.25, 4.2, 2.0)
        if side < 0:
            cx, cz = (pa + pb) / 2, (z0 + z1) / 2
            hip("roof_white", cx - 5, cx + 5, cz - 5, cz + 5, H + 4.3, 1.4, 0.4)
            K.box("trim", cx - 4.6, cx + 4.6, H + 3, H + 4.3, cz - 4.6, cz + 4.6)
        col(pa, pb, 0, H, z0, z1)

    # courtyards: galleries on the front and back wings, open to the sky
    for side in (-1, 1):
        x0, x1 = (18.8, XC) if side > 0 else (-XC, -18.8)
        nb, bw = 10, (x1 - x0) / 10
        corridor(Face(K, (x1, 0, -13), "z"), 0, nb, bw, FLOOR, 3, FH)
        corridor(Face(K, (x0, 0, -33), "Z"), 0, nb, bw, FLOOR, 3, FH)
        # pavilion side of the courtyard and hall side
        for x, f in ((14.5 * side, "X" if side > 0 else "x"),):
            G = Face(K, (x, 0, -33 if f == "x" else -13), f)
            for i in range(4):
                for fl in range(3):
                    bay(G, i * 5, 5, FLOOR + fl * FH, FH, "wall", ac=0.4, wh=1.4, sill=1.3, ledge=False)
            for i in range(5):
                G.box("trim", max(0, i * 5 - 0.2), min(20, i * 5 + 0.2), FLOOR, EAVE, 0, 0.35)
        col(*sorted((14.5 * side, 14.0 * side)), 0, EAVE, -33, -9)
        col(*sorted((XC * side, (XC + 0.8) * side)), 0, EAVE, -46, -9)
        # back wing beyond the galleries
        ga, gb = (14.5, XC) if side > 0 else (-XC, -14.5)
        B = Face(K, (gb, 0, -46), "z")
        n2 = 12
        wing(B, 0, n2, (gb - ga) / n2, FLOOR, 3, FH, "wall", ac=0.6)
        col(ga, gb, 0, EAVE, -46.4, -35.8)
        t = K.tile["roof_white"]
        for za, zb in ((-31.6, -39.5), (-47.7, -39.5)):
            K.poly("roof_white", [(ga, EAVE + 0.45, za), (gb, EAVE + 0.45, za), (gb, EAVE + 2.3, zb), (ga, EAVE + 2.3, zb)], (0, 1, 0), [(ga / t, 0), (gb / t, 0), (gb / t, 8 / t), (ga / t, 8 / t)])
        # short link walls beside the stair at the lobby passage
        s0, s1 = sorted((14.5 * side, 18.8 * side))
        K.box("wall", s0, s1, 8.0, EAVE + 0.45, -13.0, -12.6, "")
        K.box("wall", *sorted((18.6 * side, 18.8 * side)), FLOOR, 8.0, -13.0, -10.4)

    # block between the two eastern courtyards
    a, b = 28.0, 45.5
    for f, org in (("X", (b, 0, -13)), ("x", (a, 0, -33))):
        G = Face(K, org, f)
        core(G, 0.2, 19.8, 0, EAVE)
        for i in range(4):
            for fl in range(3):
                bay(G, i * 5, 5, FLOOR + fl * FH, FH, "wall", ac=0.3, wh=1.4, sill=1.3, ledge=False)
    hip("roof_white", a - 1, b + 1, -36, -10, EAVE + 1.4, 3.0, 0.8)
    eave_ring(a - 1, b + 1, -36, -10, EAVE + 0.95, 0.8)
    col(a, b, 0, EAVE, -33, -13)

    # hall block behind the lobby
    for f, org, L in (("z", (14.5, 0, -52), 29.0),):
        G = Face(K, org, f)
        for i in range(6):
            for fl in range(3):
                bay(G, i * L / 6, L / 6, FLOOR + fl * FH, FH, "wall", ac=0.5, ledge=False)
        G.box("concrete_dark", 0, L, 0, FLOOR, -0.1, 0.05)
    for s in (-1, 1):
        G = Face(K, (14.5 * s, 0, -46 if s > 0 else -52), "X" if s > 0 else "x")
        G.quad("wall", 0, 6, 0, EAVE)
    col(-14.5, 14.5, 0, EAVE, -52.4, -51.6)
    eave_ring(-14.5, 14.5, -52, -9, EAVE + 0.5, 1.2)
    hip("roof_white", -14.5, 14.5, -52, -9, EAVE + 1.0, 3.4, 1.2)

    with K.transform(lambda x, y, z: (narrow(x), y, z) if z > -4.15 else (x, y, z)):
        portico()


def narrow(x):
    """The entrance is drawn 26 m wide and drawn in to the surveyed 21.4 m; the lobby behind keeps its size."""
    a = abs(x)
    if a <= 13.2:
        v = a * 0.82
    elif a < 18.6:
        v = 10.82 + (a - 13.2) * (18.6 - 10.82) / 5.4
    else:
        v = a
    return math.copysign(v, x)


def portico():
    K.group = "portico"
    y = FLOOR
    TH = 18
    # red towers with cream caps and a rail, as repainted
    for s in (-1, 1):
        a, b = sorted((8 * s, 13 * s))
        K.box("red", a, b, 0, TH, -4, 2.2, "y", top="concrete_dark")
        K.box("trim", a - 0.1, b + 0.1, TH - 1.7, TH + 0.22, -4.1, 2.32)
        for i in range(8):
            x = a + 0.1 + i * (b - a - 0.2) / 7
            K.box("metal", x - 0.02, x + 0.02, TH + 0.22, TH + 1.3, 2.18, 2.22)
        for h in (0.5, 0.85, 1.25):
            K.box("metal", a + 0.1, b - 0.1, TH + 0.2 + h, TH + 0.24 + h, 2.17, 2.23)
            for x in (a + 0.1, b - 0.1):
                K.box("metal", x - 0.03, x + 0.03, TH + 0.2 + h, TH + 0.24 + h, -4, 2.2)
        col(a, b, 0, TH, -4, 2.2)
        # upper wall behind the towers, closing the wing roof ends
        K.box("wall", *sorted((10.7 * s, PX * s)), FLOOR + 5.4, EAVE + 0.4, -12.6, -6, "y")
    # half-round crest on the parapet with a plain ring in the school colours; the official seal is not reproduced
    for rad, m, z in ((1.75, "trim", 1.02), (1.42, "green", 1.12), (1.26, "white", 1.16), (1.02, "red_paint", 1.2), (0.92, "white", 1.24)):
        n = 36; cy = 16.75
        ring = [(rad * math.cos(2 * math.pi * k / n), cy + rad * math.sin(2 * math.pi * k / n)) for k in range(n)]
        K.poly(m, [(x, yy, z) for x, yy in ring], (0, 0, 1))
        if m == "trim":
            K.poly(m, [(x, yy, 0.3) for x, yy in ring], (0, 0, -1))
            for (xa, ya), (xb, yb) in zip(ring, ring[1:] + ring[:1]):
                K.poly(m, [(xa, ya, 0.3), (xb, yb, 0.3), (xb, yb, z), (xa, ya, z)], (xa + xb, ya + yb - 2 * cy, 0))
    # recessed third floor with pointed windows, and the high parapet
    K.box("trim", -8, 8, 14.2, 16.5, 0.2, 1.0)
    K.box("trim", -8.0, 8.0, 16.5, 16.7, 0.1, 1.15)
    K.box("wall", -8, 8, 10, 14.2, -2.2, -1.9)
    K.poly("soffit", [(-8, 14.2, -2), (8, 14.2, -2), (8, 14.2, 0.6), (-8, 14.2, 0.6)], (0, -1, 0))
    K.box("concrete", -13, 13, 15, 15.2, -9, 0.2)
    G = Face(K, (-8, 0, -1.9), "Z")
    for i in range(10):
        c = 0.8 + i * 1.6
        G.poly("glass", [(c - 0.45, 11), (c + 0.45, 11), (c + 0.45, 12.5), (c, 13.35), (c - 0.45, 12.5)], 0.05)
        for sgn in (-1, 1):
            G.box("trim", c + sgn * 0.5 - 0.06, c + sgn * 0.5 + 0.06, 10.9, 12.5, 0, 0.14)
        G.box("trim", c - 0.6, c + 0.6, 10.8, 10.95, 0, 0.18)
    for i in range(27):
        K.box("soffit", -7.9 + i * 0.6, -7.8 + i * 0.6, 13.95, 14.2, -1.9, 0.9)
    # sign canopy, slightly splayed, with raised letters
    pts = [(-8.9, 3.6), (8.9, 3.6), (10, 2.2), (-9.4, 2.2)]
    front = Polygon([(-9.0, 2.1), (9.0, 2.1), (9.0, 4.4), (-9.0, 4.4)])
    K.box("white", -9.0, 9.0, 8.05, 10.35, -1.9, 4.4)
    K.box("trim", -9.15, 9.15, 10.2, 10.4, -1.9, 4.55)
    K.box("trim", -9.15, 9.15, 7.95, 8.15, 2.21, 4.55)
    K.box("beige", -8.5, 8.5, 8.3, 10.1, 4.4, 4.46)
    text("NEW ERA UNIVERSITY", 0, 9.2, 4.52, 1.3, "copper", 1.14, 0.11)
    # tulip columns: shaft flares into a pointed arch
    n = 6
    sp = 2.62
    prof = [(0, .36, .36), (.25, .36, .36), (.26, .26, .26), (2.6, .27, .27), (3.4, .33, .30), (4.0, .47, .36), (4.6, .72, .46), (5.1, 1.0, .58), (5.45, 1.22, .68), (5.65, sp / 2, .74)]
    for i in range(n):
        x = (i - (n - 1) / 2) * sp
        for (h0, w0, d0), (h1, w1, d1) in zip(prof, prof[1:]):
            c0 = [(x - w0, y + h0, 2.9 - d0), (x + w0, y + h0, 2.9 - d0), (x + w0, y + h0, 2.9 + d0), (x - w0, y + h0, 2.9 + d0)]
            c1 = [(x - w1, y + h1, 2.9 - d1), (x + w1, y + h1, 2.9 - d1), (x + w1, y + h1, 2.9 + d1), (x - w1, y + h1, 2.9 + d1)]
            for a in range(4):
                b = (a + 1) % 4
                mid = np.add(c0[a], c0[b]) / 2 - np.array([x, y + h0, 2.9])
                K.poly("white", [c0[a], c0[b], c1[b], c1[a]], (mid[0], -0.01, mid[2]), smooth=False)
        col(x - 0.3, x + 0.3, y - 0.1, y + 5, 2.6, 3.2)
    # iron gates between columns, centre three spans open
    for i in range(-1, n):
        xa = (i - (n - 1) / 2) * sp + 0.3
        xb = xa + sp - 0.6
        if i == -1: xa = -8
        if i == n - 1: xb = 8
        if i in (1, 2, 3):
            for xg, d in ((xa - 0.02, 1), (xb + 0.02, 1)):
                gate(xg, xg, y, 2.7, 1.55)
            continue
        gate_span(xa, xb, y, 2.7)
        col(xa, xb, y, y + 2.4, 2.6, 2.8)

    # floor, lobby and passages
    reg = Polygon([(-8, 3.6), (8, 3.6), (8, -4), (18.6, -4), (18.6, -13), (14.8, -13), (14.8, -9), (-14.8, -9), (-14.8, -13), (-18.6, -13), (-18.6, -4), (-8, -4)])
    K.flat("floor", reg, y)
    K.group = "COL"; K.flat("none", reg, y); K.group = "portico"
    ceil = Polygon([(-8, 2.2), (8, 2.2), (8, -4), (18.6, -4), (18.6, -13), (14.8, -13), (14.8, -9), (-14.8, -9), (-14.8, -13), (-18.6, -13), (-18.6, -4), (-8, -4)])
    CH = 8.0
    K.flat("white", ceil, CH, -1)
    h = CH - y
    B = Face(K, (-14.8, y, -9), "Z")
    B.quad("wall", 0, 13.0, 0, h); B.quad("wall", 16.6, 29.6, 0, h); B.quad("wall", 13.0, 16.6, 2.6, h)
    for s in (-1, 1):
        K.box("trim", *sorted((1.8 * s, 2.1 * s)), y, y + 2.6, -9, -8.82, "Yyz")
    K.box("trim", -2.1, 2.1, y + 2.6, y + 2.9, -9, -8.82)
    text("UNIVERSITY HALL", 0, y + 3.35, -8.9, 0.5, "gold", 1, 0.03)
    for s in (-1, 1):
        for (x0, z0, x1, z1), nrm in (((7.96, 3, 7.96, -4.04), (-s, 0, 0)), ((7.96, -4.04, 18.6, -4.04), (0, 0, -1)), ((18.6, -4, 18.6, -13), (-s, 0, 0)), ((14.8, -9, 14.8, -13), (s, 0, 0))):
            K.poly("wall", [(x0 * s, y, z0), (x1 * s, y, z1), (x1 * s, CH, z1), (x0 * s, CH, z0)], nrm)
            K.poly("door" if False else "trim", [(x0 * s + nrm[0] * .03, y, z0 + nrm[2] * .03), (x1 * s + nrm[0] * .03, y, z1 + nrm[2] * .03), (x1 * s + nrm[0] * .03, y + .18, z1 + nrm[2] * .03), (x0 * s + nrm[0] * .03, y + .18, z0 + nrm[2] * .03)], nrm)
        col(*sorted((1.8 * s, 14.8 * s)), y - 0.5, CH, -9.3, -9)
        col(*sorted((14.5 * s, 14.8 * s)), y - 0.5, CH, -13, -9)
        col(*sorted((8 * s, 18.9 * s)), y - 0.5, CH, -4, 0.4)
        col(*sorted((18.6 * s, 18.9 * s)), y - 0.5, CH, -13, -4)
        # notice boards and arched niches on the rear lobby wall
        for x in (4.6, 7.6, 10.6):
            K.box("trim", x * s - 1.05, x * s + 1.05, y + 0.95, y + 2.65, -9, -8.92)
            K.box("sign_green", x * s - 0.95, x * s + 0.95, y + 1.05, y + 2.55, -8.92, -8.9)
            for i in range(8):   # pinned notices
                px, py = x * s - 0.72 + (i % 4) * 0.45 + R.uniform(-.03, .03), y + 1.18 + (i // 4) * 0.66 + R.uniform(-.03, .03)
                K.box(R.choice(["flag_white", "flag_white", "paint", "gold"]), px, px + 0.3, py, py + 0.42, -8.9, -8.893, "z")
    for x in (-5.4, 0, 5.4):
        K.box("soffit", x - 1.9, x + 1.9, CH - 0.12, CH, -7.2, 0.6, "Y")
        K.box("lamp", x - 1.2, x + 1.2, CH - 0.16, CH - 0.12, -3.2, -2.9)
        K.box("lamp", x - 1.2, x + 1.2, CH - 0.16, CH - 0.12, -6.0, -5.7)
    for s in (-1, 1):
        K.box("lamp", *sorted((12 * s, 14 * s)), CH - 0.05, CH - 0.01, -6.6, -6.3)
    # stair base, steps and concrete planters
    K.box("concrete", -8, 8, 0, y - 0.01, 3.2, 3.6, "Yz")
    stairs(-8, 8, 3.6, y, 15, 0.16, 0.36, "concrete")
    for s in (-1, 1):
        a, b = sorted((8 * s, 15.5 * s))
        K.box("concrete_dark", a, b, 0, 3.1, 2.2, 5.6, "y")
        K.box("concrete", a, b, 3.1, 3.22, 2.1, 5.75)
        col(a, b, 0, 3.22, 2.2, 5.7)
        c, d = sorted((8 * s, 8.5 * s))
        G = Face(K, (c, 0, 0), "Z")
        G.profile("trim", [(5.6, 0), (9.4, 0), (9.4, 0.95), (5.6, 3.1)], 0, 0.5)
        col(c, d, 0, 2.0, 5.6, 9.4)
        K.tube("steel_blue", (7.7 * s, y + 0.95, 3.7), (7.7 * s, 0.95, 8.9), 0.045)
        K.tube("steel_blue", (7.7 * s, y + 0.5, 3.7), (7.7 * s, 0.5, 8.9), 0.03)
        for i in range(5):
            zz = 3.7 + i * 1.3
            yy = y - y * i / 4
            K.tube("steel_blue", (7.7 * s, yy, zz), (7.7 * s, yy + 0.95, zz), 0.03)


def gate_span(xa, xb, y, z):
    for h in (0.12, 1.15, 2.3):
        K.box("iron", xa, xb, y + h, y + h + 0.06, z - 0.03, z + 0.03)
    n = max(3, round((xb - xa) / 0.16))
    for i in range(n + 1):
        x = xa + (xb - xa) * i / n
        K.box("iron", x - 0.012, x + 0.012, y + 0.05, y + 2.42 + 0.12 * math.sin(math.pi * i / n), z - 0.012, z + 0.012, "yY")


def gate(x, _, y, z, w):
    """Open leaf folded back into the lobby."""
    for h in (0.12, 1.15, 2.3):
        K.box("iron", x - 0.03, x + 0.03, y + h, y + h + 0.06, z - w, z)
    for i in range(11):
        zz = z - w * i / 10
        K.box("iron", x - 0.012, x + 0.012, y + 0.05, y + 2.42, zz - 0.012, zz + 0.012, "yY")


# ------------------------------------------------------------------ other buildings
def integrated_school():
    """Two four-storey courtyard blocks (B north, A south) with a long lawn between them and a ramp at the far end."""
    K.group = "integrated"
    x0, x1 = -214.0, -109.0
    fh, H = 3.6, 0.3 + 4 * 3.6
    for z0, z1 in ((-52.5, -13.5), (-106.5, -67.5)):
        nl, ns = 22, 8
        for f, org, n, L in (("Z", (x0, 0, z1), nl, x1 - x0), ("z", (x1, 0, z0), nl, x1 - x0), ("X", (x1, 0, z1), ns, z1 - z0), ("x", (x0, 0, z0), ns, z1 - z0)):
            wing(Face(K, org, f), 0, n, L / n, 0.3, 4, fh, "wall_is", eave=1.8, ac=0.75, wh=2.05)
        holes = [(-200.0, -171.0), (-157.0, -129.0)]
        h0, h1 = z0 + 14, z1 - 11
        for a, b in holes:
            for f, org, L in (("Z", (a, 0, h0), b - a), ("z", (b, 0, h1), b - a), ("X", (a, 0, h1), h1 - h0), ("x", (b, 0, h0), h1 - h0)):
                G = Face(K, org, f)
                n = round(L / 4.8)
                core(G, 0.2, L - 0.2, 0, H)
                for i in range(n):
                    for fl in range(4):
                        bay(G, i * L / n, L / n, 0.3 + fl * fh, fh, "wall_is", ac=0.3, ledge=False)
                G.box("concrete_dark", 0, L, H, H + 0.5, 0.6, 0.8)
                K.poly("soffit", [G.p(0, H, 0), G.p(L, H, 0), G.p(L, H, 0.8), G.p(0, H, 0.8)], (0, -1, 0))
            K.flat("grass", box(a, h0, b, h1), 0.05)
        hip("roof_white", x0, x1, z0, h0, H + 0.5, 2.4, 0)
        hip("roof_white", x0, x1, h1, z1, H + 0.5, 2.0, 0)
        for a, b in ((x0, holes[0][0]), (holes[0][1], holes[1][0]), (holes[1][1], x1)):
            hip("roof_white", a, b, z0 + 3, z1 - 3, H + 0.5, 2.6, 0)
            cx, cz = (a + b) / 2, (z0 + z1) / 2
            hip("roof_white", cx - 4.5, cx + 4.5, cz - 4.5, cz + 4.5, H + 2.7, 1.5, 0.3)
            K.box("trim", cx - 4.2, cx + 4.2, H + 1.2, H + 2.7, cz - 4.2, cz + 4.2, "yY")
        # overhanging edge of the outer roof
        for za, zb, xa, xb in ((z1, z1 + 1.9, x0 - 1.9, x1 + 1.9), (z0 - 1.9, z0, x0 - 1.9, x1 + 1.9), (z0, z1, x0 - 1.9, x0), (z0, z1, x1, x1 + 1.9)):
            K.poly("roof_white", [(xa, H + 0.5, za), (xb, H + 0.5, za), (xb, H + 0.5, zb), (xa, H + 0.5, zb)], (0, 1, 0))
        # stair block on the west end
        K.box("wall_is", x0 - 13, x0 - 1.9, 0, H + 0.8, z0 + 7, z0 + 27, "y", top="concrete")
        K.box("concrete_dark", x0 - 13.3, x0 - 1.6, H + 0.8, H + 1.2, z0 + 6.7, z0 + 27.3)
        W_ = Face(K, (x0 - 13, 0, z0 + 7), "x")
        for fl in range(4):
            for i in range(4):
                W_.box("glass", 1.2 + i * 4.8, 4.2 + i * 4.8, 1.3 + fl * fh, 2.9 + fl * fh, 0, 0.05)
                W_.box("trim", 1.0 + i * 4.8, 4.4 + i * 4.8, 1.1 + fl * fh, 1.3 + fl * fh, 0, 0.2)
        col(x0, x1, 0, H, z0, z1)
        col(x0 - 13, x0, 0, H, z0 + 7, z0 + 27)
    # open ramp block closing the west end of the lawn
    a, b, za, zb = x0 - 9, x0 + 1.5, -67.5, -52.5
    for f in range(5):
        v = 0.2 + f * 3.1
        K.box("concrete", a, b, v - 0.28, v, za, zb)
        K.box("wall_is", b - 0.15, b, v, v + 1.05, za, zb)
        for i in range(4):
            K.box("wall_is", b - 0.5, b - 0.05, v, v + 2.82, za + 0.3 + i * 4.6, za + 0.75 + i * 4.6)
    K.box("wall_is", a, a + 0.3, 0, 14.6, za, zb)
    K.box("concrete_dark", a - 0.4, b + 0.4, 14.6, 15.0, za, zb)
    col(a, b, 0, 14, za, zb)


def professional_schools():
    K.group = "professional"
    x0, x1, zf, zb = -237.3, -210.7, -164, -78   # drawn facing north, then turned onto its outline
    H, fh = 15.6, 3.6
    K.box("blue", x0, x1, 0, H, zf, zf + 16, "yY")
    K.box("white", x0 + 1.2, x1 - 1.2, 0, H - 0.6, zf + 16, zb - 7, "yY")
    K.box("blue", x0, x1, 0, H + 1.5, zb - 7, zb, "yY")
    K.box("roof_grey", x0, x1, H, H + 0.15, zf, zb)
    K.box("concrete", x0, x1, H + 1.5, H + 1.6, zb - 7, zb)
    F = Face(K, (x1, 0, zf), "z")       # u runs towards -X
    for v in (3.7, 7.3, 10.9):
        K.box("white", x0 - 0.06, x1 + 0.06, v, v + 0.16, zf - 0.06, zf + 16, "yY")
    K.box("white", x0 - 0.08, x1 + 0.08, H - 0.3, H + 0.75, zf - 0.08, zf + 16.05)
    # stair tower on one front corner (viewer's right)
    tx0, tx1 = x0, x0 + 11.5
    K.box("blue", tx0, tx1, H, H + 8.4, zf, zf + 9, "y", top="concrete")
    for v in (H + 3.4,):
        K.box("white", tx0 - 0.06, tx1 + 0.06, v, v + 0.16, zf - 0.06, zf + 9.06, "yY")
    K.box("white", tx0 - 0.08, tx1 + 0.08, H + 7.8, H + 8.5, zf - 0.08, zf + 9.08)
    # windows on the front, three per floor
    for f in range(1, 4):
        v = f * fh + 1.0
        for u0, u1, k in ((8.0, 11.6, 1), (12.4, 20.0, 2), (17 + 3.9, 25.0, 1)):
            u0, u1 = u0 - 1.0, u1 - 1.0
            F.box("white", u0 - 0.12, u1 + 0.12, v - 0.12, v + 2.02, 0, 0.1)
            for j in range(k):
                w = (u1 - u0) / k
                F.quad("alu", u0 + j * w, u0 + (j + 1) * w, v, v + 1.9, 0.11, atlas_uv())
    F.box("white", 19.8, 24.1, H + 1.0, H + 3.0, 0, 0.1)
    F.quad("alu", 19.9, 24.0, H + 1.1, H + 2.9, 0.11, atlas_uv())
    # glazed entrance and sloping porch
    F.quad("alu", 7.0, 12.5, 0.4, 3.2, 0.05, atlas_uv()); F.quad("alu", 13.0, 19.0, 0.4, 3.2, 0.05, atlas_uv()); F.quad("alu", 19.4, 24.4, 0.4, 3.2, 0.05, atlas_uv())
    F.profile("metal", [(0, 3.55), (6.2, 3.1), (6.2, 3.95), (0, 4.9)], 5.4, 25.2)
    F.k.poly("roof_grey", [F.p(5.4, 4.95, 0), F.p(25.2, 4.95, 0), F.p(25.2, 4.0, 6.25), F.p(5.4, 4.0, 6.25)], (0, 1, 0))
    for u in (6.4, 12.6, 18.6, 24.2):
        F.box("white", u - 0.25, u + 0.25, 0, 3.3, 5.0, 5.5)
        a = F.p(u - .25, 0, 5.0); b = F.p(u + .25, 3, 5.5)
        col(a[0], b[0], 0, 3, a[2], b[2])
    F.box("paving", 4.5, 26, 0, 0.3, 0, 6.6)
    a, b = F.p(4.5, 0, 0), F.p(26, .3, 6.6)
    col(a[0], b[0], 0, 0.3, a[2], b[2])
    # long sides
    for f, org in (("X", (x1 - 1.2, 0, zb - 7)), ("x", (x0 + 1.2, 0, zf + 16))):
        G = Face(K, org, f)
        L = (zb - 7) - (zf + 16)
        n = 13
        for i in range(n):
            for fl in range(4):
                u = i * L / n
                v = fl * fh + 1.0
                G.quad("alu", u + 0.35, u + L / n - 0.35, v, v + 1.8, 0.04, atlas_uv())
                G.box("trim", u + 0.25, u + L / n - 0.25, v - 0.14, v, 0, 0.16)
        G.profile("roof_grey", [(0, 3.7), (4.6, 3.1), (4.6, 3.3), (0, 4.0)], 0, L)
        for i in range(7):
            G.box("metal", i * L / 6 - 0.08, i * L / 6 + 0.08, 0, 3.15, 4.3, 4.46)
    # rooftop plant
    for i in range(6):
        K.box("grille", x1 - 14 + i * 2, x1 - 12.4 + i * 2, H + 0.15, H + 1.7, zf + 3, zf + 4.2)
    for z in (zf + 7, zf + 10):
        for a in range(1):
            K.tube("metal", (x1 - 7, H + 1.7, z), (x1 - 1.5, H + 1.7, z), 1.1, 14)
    col(x0, x1, 0, H, zf, zb)


def management():
    K.group = "management"
    y, x0, x1, z0, z1 = 0.0, -209, -133, 120.5, 143.5
    H, fh = 17.6, 3.5
    F = Face(K, (x0, y, z1), "Z")
    B = Face(K, (x1, y, z0), "z")
    E_, W_ = Face(K, (x1, y, z1), "X"), Face(K, (x0, y, z0), "x")
    K.box("white", x0, x1, y, y + H, z0, z1, "yY")
    def win(G, u, v, w=2.9, h=1.45):
        G.box("trim", u - w / 2 - 0.1, u + w / 2 + 0.1, v - 0.1, v + h + 0.1, 0, 0.09)
        for j in range(2):
            G.quad("alu", u - w / 2 + j * w / 2, u - w / 2 + (j + 1) * w / 2, v, v + h, 0.1, atlas_uv())
    for f in range(5):
        v = 1.1 + f * fh
        for u in (5, 11, 17, 52, 58, 64, 70):
            win(F, u, v)
        for u in (21.6,):
            win(F, u, v, 1.4)
        for u in (25.5, 29.5):
            win(F, u, v + 0.6, 1.6, 0.6)
        win(F, 33.2, v, 1.4)
        for i in range(13):
            win(B, 5 + i * 5.5, v)
        for u in (4.5, 18.0):
            win(E_, u, v, 1.4); win(W_, u, v + 0.4, 1.3, 0.6)
    # full-height glazed entrance framed in green
    F.box("green_dark", 36.0, 37.8, 0, H, 0, 1.1); F.box("green_dark", 46.2, 48.0, 0, H, 0, 1.1)
    F.box("green", 36.0, 48.0, 5.0, 5.7, 0, 5.2); F.box("concrete", 36.2, 47.8, 5.7, 5.78, 0, 5.0)
    F.quad("glass", 37.8, 46.2, 0.2, H, 0.15)
    for i in range(1, 7):
        F.box("green_dark", 37.8 + i * 1.2 - 0.04, 37.8 + i * 1.2 + 0.04, 0.2, H, 0.15, 0.27)
    for v in range(1, 12):
        F.box("green_dark", 37.8, 46.2, v * 1.5 - 0.04, v * 1.5 + 0.04, 0.15, 0.25)
    F.box("paving", 35.5, 48.5, 0, 0.15, 0, 5.4)
    for u0, u1 in ((8.2, 10.2), (12.6, 14.6)):
        W_.box("green_dark", u0, u1, 0, H, 0, 0.5)
    W_.quad("glass", 10.2, 12.6, 3.4, H, 0.12); W_.box("green", 7.8, 15, 3.0, 3.4, 0, 2.6)
    # teal roof with a deep green eave
    eave_ring(x0, x1, z0, z1, y + H - 0.1, 1.9, "green", 0.75)
    K.poly("green", [(x0 - 1.9, y + H, z0 - 1.9), (x1 + 1.9, y + H, z0 - 1.9), (x1 + 1.9, y + H, z1 + 1.9), (x0 - 1.9, y + H, z1 + 1.9)], (0, -1, 0))
    hip("roof_teal", x0, x1, z0, z1, y + H + 0.6, 3.4, 1.95)
    col(x0, x1, y, y + H, z0, z1)


def library_block():
    """Two storeys of glass between leaning corner masses, under a navy band and a tall parapet hiding a teal roof."""
    K.group = "library"
    x0, x1, z0, z1, y = 83, 122, 40, 70, LOW
    lo, band, top = 6.4, 8.0, 12.0
    for f, org, L in (("z", (x1, y, z0), 39), ("x", (x0, y, z0), 30), ("Z", (x0, y, z1), 39), ("X", (x1, y, z1), 30)):
        G = Face(K, org, f)
        G.quad("grey", 0, L, band - y - 0.4, top - y)
        G.quad("glass", 0, L, 0, lo - y, -0.9)
        for u0, u1, w0, w1 in ((0, 0, 8.5, 5.0), (L, L, L - 8.5, L - 5.0)):   # wide at the foot, narrow at the top
            pts = [(u0, 0), (w0, 0), (w1, lo - y), (u1, lo - y)]
            G.extrude("grey", pts if w0 > u0 else pts[::-1], -0.9, 0.05)
        for i in range(1, 5):
            u = 5 + i * (L - 10) / 5
            G.box("white", u - 0.35, u + 0.35, 0, lo - y, -0.9, -0.1)
        G.box("navy", 5.5, L - 5.5, 3.3, 3.75, -0.95, 0.25)
        for i in range(12):
            u = 6 + i * (L - 12) / 11
            G.box("metal", u - 0.03, u + 0.03, 0, lo - y, -0.9, -0.82)
    K.box("navy", x0 - 0.7, x1 + 0.7, lo, band, z0 - 0.7, z1 + 0.7)
    for xa, xb, za, zb in ((x0 + .02, x1 - .02, z0 + .02, z0 + 0.4), (x0 + .02, x1 - .02, z1 - 0.4, z1 - .02), (x0 + .02, x0 + 0.4, z0 + 0.4, z1 - 0.4), (x1 - 0.4, x1 - .02, z0 + 0.4, z1 - 0.4)):
        K.box("grey", xa, xb, 9.6, top + 0.02, za, zb, "y")
    hip("roof_teal", x0 + 0.4, x1 - 0.4, z0 + 0.4, z1 - 0.4, 9.7, 1.9, 0)
    W_ = Face(K, (x0, y, z0), "x")
    for u, m in ((1.2, "blue"), (3.0, "white"), (4.8, "red_paint")):
        W_.box(m, u - 0.25, u + 0.25, 0.4, 4.4 - (u - 1.2) * 0.35, 0.05, 0.22)
    text("LIBRARY", x0 - 0.02, 10.4, z0 + 6.5, 1.5, "white", 1.0, 0.08, "x")
    col(x0, x1, y, top, z0, z1)


# ------------------------------------------------------------------ site
ROT = (-1.0, 41.0)
OSM = json.load(open(os.path.join(ROOT, "blender", "osm_context.json")))
PSB_AT, PSB_TURN = (-263.5, -176.0), math.atan2(0.573, 0.82)


def psb(x, y, z):
    """Turns the Professional Schools Building from its drawing position onto its surveyed outline."""
    dx, dz = x + 224.0, z + 121.0
    c, s = math.cos(PSB_TURN), math.sin(PSB_TURN)
    return (PSB_AT[0] + dx * c - dz * s, y, PSB_AT[1] + dx * s + dz * c)


def height(x, z):
    """The entrance road is a storey-half above the rotunda; the two levels meet towards the west."""
    if z <= 20 or x <= -95:
        return 0.0
    return LOW * min(1.0, (x + 95) / 47)


def line(pts, w):
    return LineString(pts).buffer(w / 2, 12, cap_style=2, join_style=1)


def campus_area():
    """Ground that can be walked on."""
    field = Polygon([(-326, -64), (-326, -240), (-190, -240), (-150, -207), (-116, -181), (-96, -110), (-96, -64)])
    a = unary_union([field, box(-326, -66, -96, 200), box(-98, -66, 106, 92), box(-130, 18, 16, 141), box(104, -30, X_MAX, 92), box(-16, 90, 18, 184), box(-326, 181, X_MAX, 200)])
    return a.difference(unary_union([box(-326, 20, -227, 181.5), box(-326, -108, -257, 20.1), box(-126, 141, -16, 181), box(-326, -240, -318, -60)])).buffer(0)


def road_shapes():
    c = Point(ROT)
    r = [
        box(-107, 10, X_MAX, 18), box(-107, -110, -99, 22),
        line([(-103, 12), (-165, 8), (-208, 5), (-238, -8), (-250, -22), (-251.5, -28), (-248.5, -110)], 7),
        line([(-250, -108), (-103, -106.5)], 7),
        line([(-103, -106), (-106, -110), (-110, -149), (-115, -170), (-121, -180), (-126, -186), (-148, -200), (-159, -209), (-188, -229), (-220, -232), (-234, -225)], 6.5),
        line([(-248.5, -109), (-265, -113), (-272, -118), (-209, -206), (-226, -222), (-256, -227), (-300, -163)], 7),
        line([(-206, 4), (-205, 25), (-209, 48), (-216, 76), (-219, 108), (-220, 186)], 8),
        line([(-217, 83), (-187, 84), (-131, 85), (-129, 90), (-129, 146)], 6), line([(-219, 111), (-126, 111)], 6), box(-219, 147, -126, 156),
        c.buffer(14, 48), box(4, 23, X_MAX, 31),
        line([(-11, 33), (-30, 27), (-60, 26), (-100, 24), (-150, 17), (-200, 12)], 7),
        box(-9.5, 52, -3.5, 188), box(-0.5, 52, 5.5, 188), box(-10, 170, 6, 184),
        box(-326, 183.5, X_MAX, 196.5), box(X_MAX - 8, 9, X_MAX, 92), box(-96, -63, 100, -56.5), box(93, -62, 100, 12),
    ]
    return unary_union(r).buffer(-1.5).buffer(1.5, 8).buffer(2.0, 8).buffer(-2.0)


def site():
    K.group = "ground"
    area = campus_area()
    c = Point(ROT)
    roads = road_shapes()
    lots = unary_union([box(27, 33, 79, 88), box(-205, 158, -140, 172), box(-168, 62, -140, 82)])
    paint = []
    for i in range(16):
        z = 42 + i * 2.9
        for x0, x1 in ((27.3, 32.3), (38.2, 43.2), (45.0, 50.0), (53.0, 58.0), (59.8, 64.8), (73.7, 78.7)):
            paint.append(box(x0, z - 0.06, x1, z + 0.06))
    for i in range(22):
        paint.append(box(-203 + i * 2.9, 158.3, -202.88 + i * 2.9, 163.2))
    for x in [v for v in np.arange(-94, X_MAX - 10, 7) if not -9 < v < 7]:
        paint.append(box(x, 13.93, x + 3, 14.07))
    for z in np.arange(-100, 4, 7):
        paint.append(box(-103.07, z, -102.93, z + 3))
    for x in np.arange(-320, 134, 8):
        paint += [box(x, 189.9, x + 3.5, 190.1)]
    paint += [box(-326, 184.1, X_MAX, 184.25), box(-326, 195.8, X_MAX, 195.95)]
    paint += [box(-5.6 + i, 10.4, -5.1 + i, 17.6) for i in range(12)]
    paint += [box(-106.4, -62 + i, -99.6, -61.5 + i) for i in range(5)]
    paint = unary_union(paint)
    walk = covered_path()
    pavers = unary_union([walk.buffer(2.3, cap_style=2), c.buffer(21.5, 48).difference(c.buffer(13, 48)).intersection(box(-2, 34, 24, 62)),
                          line([(-57, 36.5), (-14, 38)], 3), line([(-55, 37), (-53, 70), (-14, 73)], 3), line([(-35, 37), (-34, 71)], 3)]).difference(roads)
    psbq = lambda x0, z0, x1, z1: Polygon([psb(x, 0, z)[::2] for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))])
    paving = unary_union([box(-10, 0, 10, 10), box(-98, 18, X_MAX, 20), box(-7.2, 20, 7.2, 25), psbq(-239, -176, -209, -76), box(-174, 143, -160, 148), box(-209, 143.4, -133, 147),
                          line([(-111, -60), (-106, -60)], 12), box(-109, -112, -107, 5), box(-222, -13.5, -109, -11.5), box(-326, 181, X_MAX, 183.5), box(-326, 196.5, X_MAX, 200), box(-13, 53, -9.5, 181)]).difference(roads).difference(pavers)
    solid = unary_union([box(-10.66, -9, 10.66, 3.6), box(-18.6, -13, 18.6, -4), box(-14.4, -52, 14.4, -9), box(-6.56, 3, 6.56, 9.0), box(-5.4, 20, -2.3, 23.5), box(2.3, 20, 5.4, 23.5)])
    yards = unary_union([box(14.5, -33, XC, -13), box(-XC, -33, -14.5, -13)])
    main_ = unary_union([box(-XC, -46, XC, 0), box(XC, -36, XC + 25, -6), box(-XC - 25, -42, -XC, -9)])
    blocks = unary_union([box(-214, -52.5, -109, -13.5), box(-214, -106.5, -109, -67.5), box(-209, 120.5, -133, 143.5), box(83, 40, 122, 70), psbq(-237, -163.7, -211, -78.3)])
    keep = area.difference(solid).difference(main_.buffer(-0.4)).difference(blocks.buffer(-0.4)).difference(c.buffer(7.6, 48))
    layers = [("paint", paint.intersection(unary_union([roads, lots]))), ("asphalt", roads), ("paving", lots), ("paver", pavers), ("paving", paving), ("grass", keep)]
    zones = [box(X_MIN, Z_MIN, X_MAX, 20), box(X_MIN, 20, -95, Z_MAX), box(-95, 20, -48, Z_MAX), box(-48, 20, X_MAX, Z_MAX)]
    fns = [lambda x, z: 0.0, lambda x, z: 0.0, lambda x, z: LOW * (x + 95) / 47, lambda x, z: LOW]
    taken = None
    for mat, shp in layers:
        shp = shp.intersection(keep)
        if taken is not None:
            shp = shp.difference(taken)
        taken = shp if taken is None else unary_union([taken, shp])
        for zn, fn in zip(zones, fns):
            part = shp.intersection(zn).buffer(0)
            if mat == "grass":   # smaller pieces give the renderer something to cull
                for gx in range(X_MIN, X_MAX, 60):
                    for gz in range(Z_MIN, Z_MAX, 60):
                        K.flat(mat, part.intersection(box(gx, gz, gx + 60, gz + 60)), fn)
            else:
                K.flat(mat, part, fn)
    K.group = "COL"
    for zn, fn in zip(zones, fns):
        K.flat("none", keep.intersection(zn), fn)
    for s in (-1, 1):
        for a, b, z0, z1 in ((14.5, XC, -33, -13), (14.5, XC, -35.4, -33), (18.6, XC, -13, -10.6)):
            K.flat("none", box(min(a * s, b * s), z0, max(a * s, b * s), z1), FLOOR)
    K.group = "ground"
    # courtyards: one large court west, two small ones east of the hall
    for q, lawns, disc in ((box(-XC, -33, -14.5, -13), [box(-61, -30, -46, -16), box(-35, -30, -18, -16)], (-40.5, -23)),
                           (box(14.5, -33, 28, -13), [box(17, -29, 26, -17)], None), (box(45.5, -33, XC, -13), [box(48.5, -29.5, 61.5, -16.5)], None)):
        lawn = unary_union(lawns).buffer(-1).buffer(1)
        d = Point(disc).buffer(5.0, 32) if disc else Polygon()
        K.flat("grass", lawn.difference(d), FLOOR)
        K.flat("paver", d, FLOOR)
        K.flat("paving", q.difference(lawn).difference(d), FLOOR)
    # kerbs
    edge = unary_union([roads, lots]).intersection(keep)
    open_ = unary_union([solid, main_, blocks, box(-8, 0, 8, 26), psbq(-239, -178, -209, -160), box(-174, 143, -160, 149), box(-111, -68, -104, -52), box(5, 30, 13, 46)])
    kerb = edge.buffer(0.22, join_style=2).difference(edge).intersection(area.buffer(-0.4)).difference(open_)
    K.group = "kerb"
    for zn, fn, flat in zip(zones, fns, (1, 1, 0, 1)):
        part = kerb.intersection(zn)
        if flat:
            K.prism("concrete", part, fn(0, 60) - 0.05, fn(0, 60) + 0.13, topmat="paint")
        else:
            K.flat("paint", part, lambda x, z: height(x, z) + 0.13)
    retaining()
    rotunda()
    covered_walk()
    fences(area)
    chapel()


def chapel():
    """Local INC chapel south of the entrance road, simplified from the background of an aerial photograph."""
    K.group = "chapel"
    x0, x1, z0, z1 = -191, -175, 36, 60
    xc, H = (x0 + x1) / 2, 7.0
    for f, org, L in (("Z", (x0, 0, z1), x1 - x0), ("z", (x1, 0, z0), x1 - x0), ("X", (x1, 0, z1), z1 - z0), ("x", (x0, 0, z0), z1 - z0)):
        G = Face(K, org, f)
        G.quad("wall_is", 0, L, 0, H)
        if f in "Zz":
            G.poly("wall_is", [(0, H), (L, H), (L / 2, H + 6)])
            for u, h in ((L / 2 - 4, 4.6), (L / 2 + 4, 4.6)):
                G.poly("glass", [(u - 0.7, 1.4), (u + 0.7, 1.4), (u + 0.7, h), (u, h + 1.1), (u - 0.7, h)], 0.06)
            G.box("door", L / 2 - 1.3, L / 2 + 1.3, 0, 3.0, 0, 0.12)
            G.poly("glass", [(L / 2 - 1.6, 4.2), (L / 2 + 1.6, 4.2), (L / 2 + 1.6, 7.4), (L / 2, 9.6), (L / 2 - 1.6, 7.4)], 0.06)
        else:
            for i in range(6):
                u = (i + 0.5) * L / 6
                G.poly("glass", [(u - 0.6, 1.4), (u + 0.6, 1.4), (u + 0.6, 4.8), (u, 5.8), (u - 0.6, 4.8)], 0.06)
                G.box("trim", i * L / 6 - 0.2, i * L / 6 + 0.2, 0, H, 0, 0.5)
    t = K.tile["roof_grey"]
    for s in (-1, 1):
        e = xc + s * (x1 - x0) / 2 + s * 0.7
        K.poly("wall_is", [(e, H - 0.5, z0 - 0.5), (e, H - 0.5, z1 + 0.5), (xc, H + 6.1, z1 + 0.5), (xc, H + 6.1, z0 - 0.5)], (0, 1, 0), [(z0 / t, 0), (z1 / t, 0), (z1 / t, 3), (z0 / t, 3)])
    for x in (x0, x1):
        for z in (z1,):
            K.box("trim", x - 0.8, x + 0.8, 0, H + 2.4, z - 0.8, z + 0.8, "y")
            K.cyl("trim", (x, z), 0.85, H + 2.4, H + 9.5, 8, 0.04, caps=False)
    K.cyl("trim", (xc, z1 - 1), 0.7, H + 5.4, H + 12.5, 8, 0.04, caps=False)
    col(x0 - 0.8, x1 + 0.8, 0, H, z0 - 0.8, z1 + 0.8)


def retaining():
    """Low walls along the road, and the stair from the road down to the rotunda."""
    K.group = "walls"
    def wall(x0, x1, z, y0, y1, t=0.3, mat="trim"):
        K.box(mat, x0, x1, y0, y1, z, z + t, "y")
        K.box("white", x0 - 0.05, x1 + 0.05, y1, y1 + 0.1, z - 0.06, z + t + 0.06)
        col(x0, x1, y0, y1 + 0.1, z, z + t)
    wall(7.0, 88, 9.2, 0, 0.95); wall(-88, -7.0, 9.2, 0, 0.95)
    wall(7.0, 130, 20, LOW - 0.1, 0.85); wall(-70, -7.0, 20, LOW - 0.1, 0.85)
    for k in (-1, 1):
        a, b = sorted((2.3 * k, 5.4 * k))
        K.box("concrete", a, b, LOW - 0.1, -0.01, 20, 20.05, "Yz")
        stairs(a, b, 20.0, 0.0, 10, 0.15, 0.35)
        a, b = sorted((5.4 * k, 7.0 * k))
        K.box("red_paint", a, b, LOW - 0.1, 0.75, 19.8, 24.2, "y"); K.box("trim", a - 0.08, b + 0.08, 0.75, 0.95, 19.7, 24.3)
        K.box("grass", a + 0.2, b - 0.2, 0.95, 0.99, 20.0, 24.0)
        col(a, b, LOW - 0.1, 0.95, 19.8, 24.2)
        a, b = sorted((2.0 * k, 2.3 * k))
        K.box("red_paint", a, b, LOW - 0.1, 0.75, 20.0, 23.5, "y"); K.box("trim", a - 0.02, b + 0.02, 0.75, 0.92, 19.95, 23.6)
        K.box("trim", a, b, LOW - 0.1, 0.75, 23.5, 23.75, "y")
        K.tube("metal", (5.2 * k, 0.95, 20), (5.2 * k, LOW + 0.95, 23.5), 0.035)
        for i in range(4):
            t = i / 3
            K.tube("metal", (5.2 * k, LOW * t, 20 + 3.5 * t), (5.2 * k, LOW * t + 0.95, 20 + 3.5 * t), 0.025)
    K.box("trim", -2.3, 2.3, 0.55, 0.92, 20.0, 23.75)
    K.box("beige", -2.0, 2.0, LOW - 0.1, 0.55, 20.3, 20.5, "yY")
    K.box("grass", -1.8, 1.8, 0.92, 0.96, 20.4, 23.4)
    K.box("concrete", -1.8, 1.8, LOW, LOW + 0.45, 20.6, 21.1, "y")
    col(-2.3, 2.3, 0.5, 0.95, 20, 23.75); col(-2.3, -2.0, LOW, 0.95, 20, 23.75); col(2.0, 2.3, LOW, 0.95, 20, 23.75); col(-2.3, 2.3, LOW, 0.95, 20, 20.5)


def rotunda():
    K.group = "rotunda"
    x, z = ROT
    K.cyl("red_paint", ROT, 7.6, LOW - 0.1, LOW + 0.95, 64, caps=False)
    K.cyl("white", ROT, 7.75, LOW + 0.95, LOW + 1.12, 64)
    K.cyl("grass", ROT, 7.3, LOW + 1.0, LOW + 1.2, 48)
    n = 72
    for i in range(n):   # black and yellow kerb
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        r = 7.68
        K.poly("yellow" if i % 2 else "black", [(x + r * math.cos(a), LOW, z + r * math.sin(a)), (x + r * math.cos(b), LOW, z + r * math.sin(b)), (x + r * math.cos(b), LOW + 0.3, z + r * math.sin(b)), (x + r * math.cos(a), LOW + 0.3, z + r * math.sin(a))], (math.cos(a), 0, math.sin(a)))
    g, K.group = K.group, "COL"
    K.cyl("none", ROT, 7.7, LOW - 0.2, LOW + 1.4, 24)
    K.group = g


def covered_path():
    """Runs up beside the driveway from Central Avenue and wraps the east side of the rotunda."""
    x, z = ROT
    r = 19.5
    arc = [(x + r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0.95, -0.42, 18)]
    straight = [(8.6, 176 - i * 5) for i in range(22)]
    return LineString(straight + [(8.9, 66), (9.4, 61.5)] + arc)


def covered_walk():
    """White curved canopy that wraps the front of the rotunda."""
    K.group = "walkway"
    path = [np.array(p) for p in covered_path().coords]
    prof = [(-2.5, 2.72), (-2.62, 2.86), (-2.5, 3.02), (-1.5, 3.2), (0, 3.28), (1.5, 3.2), (2.5, 3.02), (2.62, 2.86), (2.5, 2.72)]
    under = [(-2.5, 2.72), (-1.4, 2.98), (0, 3.04), (1.4, 2.98), (2.5, 2.72)]
    nrm = []
    for i in range(len(path)):
        d = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        d = d / np.linalg.norm(d)
        nrm.append(np.array([-d[1], d[0]]))
    def P(i, o, h):
        q = path[i] + nrm[i] * o
        return (q[0], height(q[0], q[1]) + h, q[1])
    run = 0
    for i in range(len(path) - 1):
        L = np.linalg.norm(path[i + 1] - path[i])
        for (a, ha), (b, hb) in zip(prof, prof[1:]):
            K.poly("roof_white", [P(i, a, ha), P(i, b, hb), P(i + 1, b, hb), P(i + 1, a, ha)], (0, 1, 0) if abs(a) < 2.5 or abs(b) < 2.5 else tuple(np.sign(a) * np.array([nrm[i][0], 0.01, nrm[i][1]])), [(run / 3, a / 3), (run / 3, b / 3), ((run + L) / 3, b / 3), ((run + L) / 3, a / 3)], True)
        for (a, ha), (b, hb) in zip(under, under[1:]):
            K.poly("white", [P(i, a, ha), P(i, b, hb), P(i + 1, b, hb), P(i + 1, a, ha)], (0, -1, 0))
        run += L
    for e, k in ((0, 1), (len(path) - 1, -1)):
        d = (path[1] - path[0]) if e == 0 else (path[-1] - path[-2])
        K.poly("white", [P(e, *p) for p in prof], (-d[0] * k, 0, -d[1] * k))
    for i in list(range(0, 22, 1)) + list(range(23, len(path), 3)):
        for o in (-1.9, 1.9):
            b = P(i, o, 0)
            K.cyl("red_paint", (b[0], b[2]), 0.24, b[1], b[1] + 0.34, 10, 0.11)
            K.cyl("metal", (b[0], b[2]), 0.07, b[1] + 0.3, b[1] + 2.9, 8, caps=False)
            col(b[0] - 0.15, b[0] + 0.15, b[1], b[1] + 2.6, b[2] - 0.15, b[2] + 0.15)
        K.tube("metal", P(i, -2.4, 2.72), P(i, 2.4, 2.72), 0.05)
        if i % 2 == 0:
            q = P(i, 0, 2.9)
            K.box("lamp", q[0] - 0.5, q[0] + 0.5, q[1], q[1] + 0.05, q[2] - 0.08, q[2] + 0.08)


def fences(area):
    """Perimeter wall that follows the walkable outline, with collision high enough that nobody leaves."""
    K.group = "perimeter"
    for poly in getattr(area, "geoms", [area]):
        for ring in [poly.exterior] + list(poly.interiors):
            pts = list(ring.coords)
            for (ax, az), (bx, bz) in zip(pts, pts[1:]):
                L = math.hypot(bx - ax, bz - az)
                if L < 0.05:
                    continue
                n = max(1, round(L / 5))
                nx, nz = (bz - az) / L * 0.1, -(bx - ax) / L * 0.1
                on_avenue = (abs(ax - bx) < 0.1 and (abs(ax - X_MIN) < 1 or abs(ax - X_MAX) < 1) and min(az, bz) > 179)
                for i in range(n):
                    p0, p1 = (ax + (bx - ax) * i / n, az + (bz - az) * i / n), (ax + (bx - ax) * (i + 1) / n, az + (bz - az) * (i + 1) / n)
                    y0, y1 = height(*p0), height(*p1)
                    if on_avenue:
                        continue
                    for k in (-1, 1):
                        K.poly("wall", [(p0[0] + nx * k, y0 - 0.5, p0[1] + nz * k), (p1[0] + nx * k, y1 - 0.5, p1[1] + nz * k), (p1[0] + nx * k, y1 + 2.0, p1[1] + nz * k), (p0[0] + nx * k, y0 + 2.0, p0[1] + nz * k)], (nx * k, 0, nz * k))
                    K.poly("trim", [(p0[0] + nx * 1.5, y0 + 2.02, p0[1] + nz * 1.5), (p1[0] + nx * 1.5, y1 + 2.02, p1[1] + nz * 1.5), (p1[0] - nx * 1.5, y1 + 2.02, p1[1] - nz * 1.5), (p0[0] - nx * 1.5, y0 + 2.02, p0[1] - nz * 1.5)], (0, 1, 0))
                    K.box("trim", p0[0] - 0.2, p0[0] + 0.2, y0 - 0.5, y0 + 2.35, p0[1] - 0.2, p0[1] + 0.2, "y")
                g, K.group = K.group, "COL"
                K.poly("none", [(ax, -4, az), (bx, -4, bz), (bx, 14, bz), (ax, 14, az)])
                K.poly("none", [(ax, -4, az), (bx, -4, bz), (bx, 14, bz), (ax, 14, az)][::-1])
                K.group = g


def signs():
    K.group = "signs"
    q = psb(-207.5, 0, -170.5)
    for x, y, z, s, f in ((11.5, 0, 9.9, "MAIN BUILDING", "Z"), (-108.2, 0, -51, "INTEGRATED SCHOOL", "X"), (q[0], 0, q[2], "PROFESSIONAL SCHOOLS", "z"), (-156, 0, 147.4, "SCHOOL OF MANAGEMENT", "Z")):
        w = 0.17 * len(s) + 0.4
        d = {"Z": (0, 1), "z": (0, -1), "X": (1, 0)}[f]
        if f == "X":
            K.box("sign_green", x - 0.04, x + 0.04, y + 1.75, y + 2.4, z - w / 2, z + w / 2)
            for k in (-1, 1): K.box("metal", x - 0.03, x + 0.03, y, y + 1.75, z + k * w * .4 - .03, z + k * w * .4 + .03)
        else:
            K.box("sign_green", x - w / 2, x + w / 2, y + 1.75, y + 2.4, z - 0.04, z + 0.04)
            for k in (-1, 1): K.box("metal", x + k * w * .4 - .03, x + k * w * .4 + .03, y, y + 1.75, z - 0.03, z + 0.03)
        text(s, x + d[0] * 0.05, y + 2.07, z + d[1] * 0.05, 0.25, "flag_white", 0.9, 0.006, f)


def flags():
    """The Philippine flag and a plain green-white-red banner in the school colours."""
    K.group = "flags"
    W, H, n = 2.4, 1.2, 14
    for px, kind in ((-12, "ph"), (12, "neu")):
        z0, top = 21.6, LOW + 8.7
        off = lambda u: (0.16 * math.sin(u * 3.1) * u / W, -0.10 * u * u / W)
        def strip(mat, u0f, u1f, v0f, v1f):
            for i in range(n):
                a, b = i / n, (i + 1) / n
                quad = [(u0f(v0f) + (u1f - u0f(v0f)) * a, v0f), (u0f(v0f) + (u1f - u0f(v0f)) * b, v0f), (u0f(v1f) + (u1f - u0f(v1f)) * b, v1f), (u0f(v1f) + (u1f - u0f(v1f)) * a, v1f)]
                pts = [(px + 0.06 + u, top - H + v + off(u)[1], z0 + off(u)[0]) for u, v in quad]
                if quad[0] == quad[3] or abs(quad[0][0] - quad[1][0]) < 1e-6: pts = pts[1:]
                K.poly(mat, pts, (0, 0, 1)); K.poly(mat, [(p[0], p[1], p[2] - 0.006) for p in pts], (0, 0, -1))
        if kind == "ph":
            ap = H * 0.866
            strip("flag_blue", lambda v: ap * (1 - abs(v - H / 2) / (H / 2)), W, H / 2, H)
            strip("flag_red", lambda v: ap * (1 - abs(v - H / 2) / (H / 2)), W, 0, H / 2)
            for s, nn in ((0, 1), (-0.006, -1)):
                K.poly("flag_white", [(px + 0.06, top - H, z0 + s), (px + 0.06, top, z0 + s), (px + 0.06 + ap, top - H / 2 + off(ap)[1], z0 + off(ap)[0] + s)], (0, 0, nn))
                K.poly("yellow", [(px + 0.06 + ap * 0.36 + 0.13 * math.cos(a), top - H / 2 - 0.01 + 0.13 * math.sin(a), z0 + 0.02 * nn + 0.02) for a in np.linspace(0, 2 * math.pi, 13)[:-1]], (0, 0, nn))
        else:
            for m, a, b in (("flag_green", 0.8, 1.2), ("flag_white", 0.4, 0.8), ("flag_red", 0, 0.4)):
                strip(m, lambda v: 0, W, a, b)


def city():
    """The surrounding streets and houses, extruded from OpenStreetMap footprints with typical heights."""
    r = random.Random(7)
    area = campus_area().buffer(1.5)
    K.group = "cityground"
    around = box(-1100, -1100, 1100, 1100).difference(campus_area())
    streets = unary_union([LineString(w["p"]).buffer({"secondary": 5.5, "residential": 3.0}.get(w["k"], 2.6), 2) for w in OSM["roads"]]).simplify(0.4).difference(area)
    K.flat("city_ground", around, LOW - 0.12)
    K.flat("city_road", streets, LOW - 0.06)
    for b in OSM["buildings"]:
        g = Polygon(b["p"])
        if not g.is_valid or g.area < 18 or g.intersects(area):
            continue
        c = g.centroid
        d = math.hypot(c.x + 80, c.y)
        if d > 330 and g.area < 60 and r.random() < 0.5:
            continue
        g = g.simplify(0.6 if d < 300 else 1.5)
        K.group = f"city{int((c.x + 700) // 260)}{int((c.y + 700) // 260)}"
        lv = b["l"] or (r.choice([1, 2, 2, 2, 3]) if g.area < 250 else r.choice([2, 3, 3, 4]) if g.area < 1500 else r.choice([3, 4]))
        h = LOW + lv * 3.0 + 0.4
        K.prism(r.choice(["city", "city", "city2"]), g, LOW - 0.5, h, topmat=r.choice(["city_roof", "city_roof", "city_blue", "roof_white", "city_grey"]))


def data():
    inst = {}
    def put(k, x, z, yaw=0.0, s=1.0, y=None):
        inst.setdefault(k, []).append([round(x, 2), round(height(x, z) if y is None else y, 3), round(z, 2), round(yaw, 3), round(s, 3)])
    r = random.Random(42)
    yaw = lambda: r.uniform(0, 6.28)
    walk = campus_area().buffer(-1.6)
    busy = unary_union([road_shapes().buffer(1.6), box(27, 33, 79, 88), box(-205, 158, -140, 172), box(-168, 62, -140, 82), covered_path().buffer(3.6), Point(ROT).buffer(17),
                        box(-XC - 26, -47, XC + 26, 1), box(-228, -108, -107, -12), box(-210, 119, -132, 149), box(82, 39, 123, 71), box(-193, 34, -173, 63), Polygon([psb(x, 0, z)[::2] for x, z in ((-243, -172), (-205, -172), (-205, -74), (-243, -74))])])
    free = walk.difference(busy)
    placed = []
    def scatter(shape, kinds, gap, n, lo=0.8, hi=1.15):
        """Natural spacing: random points kept only where nothing else grows."""
        area = free.intersection(shape)
        if area.is_empty:
            return
        x0, z0, x1, z1 = area.bounds
        k = 0
        for _ in range(n * 30):
            x, z = r.uniform(x0, x1), r.uniform(z0, z1)
            if area.contains(Point(x, z)) and all((x - a) ** 2 + (z - b) ** 2 > gap * gap for a, b in placed):
                placed.append((x, z)); put(r.choice(kinds), x, z, yaw(), r.uniform(lo, hi)); k += 1
                if k == n:
                    return
    # trees in front of the main building, as in the photographs
    for x in (-60, -44, -31, 24, 33, 47, 58, 72, 84):
        put("tree_mango", x + r.uniform(-1, 1), 4.8, yaw(), r.uniform(0.7, 0.95)); placed.append((x, 4.8))
    for x in (-18, 18, -52, 40, -75):
        put("palm_small", x, 4.5, yaw(), r.uniform(0.9, 1.2))
    for x in list(range(-62, -13, 3)) + list(range(15, 64, 3)):
        put("shrub_round", x + r.uniform(-.4, .4), 1.6, yaw(), r.uniform(0.6, 0.95))
    # garden west of the driveway: lawn in the middle, shade trees thickening to the west
    for x in range(56, 178, 9):
        put("palm_royal", -15.0, x, yaw(), r.uniform(0.8, 1.0)); placed.append((-15, x))
        put("shrub_flower", -14.6, x + 4.5, yaw(), r.uniform(0.8, 1.1))
    for z in range(60, 178, 8):
        put("palm_small", 13.4, z, yaw(), r.uniform(0.8, 1.1)); put("shrub_flower", 13.2, z + 4, yaw(), 0.9)
    for x in np.arange(-52, -18, 1.0): put("hedge_1m", x, 34.2)
    for z in np.arange(76, 134, 1.0): put("hedge_1m", -17.6, z, math.pi / 2)
    for z in np.arange(56, 168, 1.0):
        put("hedge_1m", -2.0, z, math.pi / 2, 0.7)
    scatter(box(-130, 30, -58, 140), ["tree_mango", "tree_mango", "tree_acacia"], 9, 40)
    scatter(box(-58, 78, -18, 140), ["tree_mango", "palm_royal", "tree_mango"], 12, 12, 0.8, 1.05)
    scatter(box(-52, 40, -20, 70), ["shrub_flower", "shrub_round"], 7, 10, 1.0, 1.6)
    # rotunda planting
    for i in range(38):
        a = 2 * math.pi * i / 38
        put("hedge_1m", ROT[0] + 6.6 * math.cos(a), ROT[1] + 6.6 * math.sin(a), -a - math.pi / 2, 1.0, LOW + 1.15)
    put("shrub_round", *ROT, 0, 1.5, LOW + 1.15)
    for i in range(6):
        a = i * math.pi / 3
        put("shrub_flower", ROT[0] + 3.6 * math.cos(a), ROT[1] + 3.6 * math.sin(a), a, 1.1, LOW + 1.15)
    # clipped shrubs beside the lower stair
    for i in range(5):
        for s in (-1, 1): put("shrub_round", s * (8.4 + i * 1.6), 21.7, i, 0.9 + 0.2 * (i % 2))
    # portico planters, canopy hedge and tower planting
    for s in (-1, 1):
        for i in range(5):
            put("planter_teal", s * (7.4 + i * 1.1), 4.9, i, 1.0, 3.22)
        put("palm_small", s * 5.9, 1.2, 1, 0.75, FLOOR)
        for i in range(4): put("shrub_flower", s * 6.2, 20.6 + i * 0.95, i, 0.55, 0.96)
    for i in range(4): put("planter_teal", -1.35 + i * 0.9, 22.6, i, 0.75, 0.94)
    # lamps
    for x in (-56, -34, -13, 13, 36, 60, 82): put("lamp_globe", x, 8.4)
    for a in (2.3, 3.6): put("lamp_globe", ROT[0] + 15.4 * math.cos(a), ROT[1] + 15.4 * math.sin(a))
    for x in (-80, -50, -20, 20, 50, 80, 110): put("lamp_street", x, 19.75, math.pi)
    for z in range(66, 180, 28): put("lamp_street", -12.0, z, math.pi / 2)
    for z in range(-96, 6, 25): put("lamp_street", -97.6, z, -math.pi / 2)
    for x in range(-310, 136, 32): put("lamp_street", x, 182.3, 0)
    for z in range(40, 180, 30): put("lamp_street", -213.2 if z > 60 else -201, z, -math.pi / 2)
    # parking islands and vehicles
    slots = []
    for x in (44.1, 58.9):
        for z in np.arange(42, 86, 1.0):
            if all(abs(z - t) > 1.3 for t in (50, 64, 78)): put("hedge_1m", x, z, math.pi / 2, 0.7)
        for z in (50, 64, 78): put("tree_mango", x, z, yaw(), r.uniform(0.5, 0.62))
        put("lamp_street", x, 41, 0)
    for i in range(15):
        z = 43.45 + i * 2.9
        slots += [(29.9, z, math.pi / 2), (40.6, z, -math.pi / 2), (47.6, z, math.pi / 2), (55.4, z, -math.pi / 2), (62.4, z, math.pi / 2), (76.1, z, -math.pi / 2)]
    r.shuffle(slots)
    cars = []
    for i, (x, z, y) in enumerate(slots[:38]):
        put(("car_a", "car_b", "car_a", "van")[i % 4], x, z, y); cars.append((x, z, 1))
    for i, k in ((1, "car_a"), (4, "van"), (5, "car_b"), (9, "car_a"), (14, "car_b"), (17, "van")):
        x = -201.55 + i * 2.9; put(k, x, 160.7, 0); cars.append((x, 160.7, 0))
    for x, z, k, y in ((-60, 187, "jeepney", -math.pi / 2), (40, 192.5, "jeepney", math.pi / 2), (-150, 192.6, "car_b", math.pi / 2), (-230, 187, "van", -math.pi / 2), (-40, 12, "van", -math.pi / 2)):
        put(k, x, z, y); cars.append((x, z, 1))
    K.group = "COL"
    for x, z, turned in cars:
        y = height(x, z)
        a, b = (2.4, 1.0) if turned else (1.0, 2.4)
        K.box("none", x - a, x + a, y, y + 1.7, z - b, z + b)
    # courtyards
    for x, z, k, s in ((-56, -23, "tree_mango", 0.6), (-48, -19, "palm_royal", 0.6), (-31, -27, "palm_royal", 0.6), (-23, -21, "tree_mango", 0.55), (21.5, -23, "palm_royal", 0.55), (55, -23, "tree_mango", 0.6)):
        put(k, x, z, yaw(), s, FLOOR)
    put("shrub_flower", -40.5, -23, 0, 1.8, FLOOR)
    for dx, dz, y in ((-4.1, 0, math.pi / 2), (4.1, 0, -math.pi / 2), (0, 4.1, math.pi), (0, -4.1, 0)):
        put("bench", -40.5 + dx, -23 + dz, y, 1, FLOOR)
    for x in (-62, -40.5, -20, 24, 58): put("lamp_globe", x, -14.8, 0, 0.95, FLOOR)
    for x in (-38, 60): put("bin", x, -14.0, 0, 1, FLOOR)
    # integrated school lawn, quadrangle edge and field
    for x in range(-206, -112, 12):
        put("shrub_round", x, -53.7, yaw(), 0.8); put("shrub_round", x + 6, -66.3, yaw(), 0.8)
    for x in range(-210, -110, 11): put("palm_small", x, -10.4, yaw(), 1.0)
    scatter(box(-256, -240, -100, -112).difference(box(-232, -205, -122, -118)), ["tree_mango", "tree_acacia"], 11, 34)
    scatter(box(-326, -240, -232, -64), ["tree_mango", "tree_acacia", "palm_royal"], 11, 26)
    scatter(box(-96, -66, 106, -48), ["tree_mango", "palm_small"], 8, 16, 0.6, 0.8)
    scatter(box(104, -30, 140, 92), ["tree_mango", "tree_acacia"], 9, 14)
    scatter(box(80, 72, 126, 92), ["tree_mango"], 9, 6, 0.8, 1.0)
    # management, chapel and avenue
    for x in range(-206, -136, 7):
        if not -176 < x < -158: put("shrub_flower", x, 145.6, yaw(), 1.0)
    for x in range(-203, -138, 13): put("palm_small", x, 157.2, yaw(), 0.9)
    scatter(box(-226, 22, -126, 120), ["tree_mango", "tree_mango", "palm_royal"], 10, 26)
    scatter(box(-226, 148, -126, 181), ["palm_royal", "tree_mango"], 9, 12, 0.7, 0.95)
    for x in range(-318, 136, 11): put("tree_mango" if (x // 11) % 3 else "palm_royal", x, 198.2, yaw(), r.uniform(0.55, 0.75))
    for x, z in ((-40, 40), (-28, 40), (-48, 74)): put("bench", x, z, 0)
    for z in (70, 95, 120, 145): put("bench", 6.7, z, math.pi / 2, 0.95)
    q = psb(-218, 0, -170.2); put("planter_teal", q[0], q[2], 0, 1.4)
    # trees on the neighbouring lots, clear of the mapped houses and streets
    ring = campus_area().buffer(75).difference(campus_area().buffer(3))
    houses = unary_union([Polygon(b["p"]).buffer(3.5) for b in OSM["buildings"] if Polygon(b["p"]).is_valid] + [LineString(w["p"]).buffer(5) for w in OSM["roads"]])
    free = ring.difference(houses)
    n0 = {k: len(v) for k, v in inst.items()}
    scatter(box(-420, -330, 240, 280), ["tree_mango", "tree_acacia", "tree_mango"], 12, 110, 0.8, 1.2)
    outside = {k: v[n0.get(k, 0):] for k, v in inst.items()}
    for v in outside.values():
        for t in v: t[1] = LOW - 0.12
    put("flagpole", -12, 21.6); put("flagpole", 12, 21.6)
    # tree trunks collide
    campus_area_ = campus_area()
    for k in ("tree_mango", "tree_acacia", "palm_royal", "flagpole", "lamp_street"):
        for x, y, z, _, s in [t for t in inst[k] if campus_area_.contains(Point(t[0], t[2]))]:
            w = 0.3 * s if k.startswith("tree") else 0.18
            K.box("none", x - w, x + w, y, y + 3, z - w, z + w, "yY")
    for x, y, z, _, s in inst["bench"]:
        K.box("none", x - 0.8, x + 0.8, y, y + 0.45, z - 0.35, z + 0.35, "y")

    ABOUT = "https://neu.edu.ph/main/about-us"
    stop = lambda id, title, sub, body, pos, rad, cam, tgt, src=ABOUT: dict(id=id, title=title, subtitle=sub, body=body, position=pos, radius=rad, camera=dict(position=cam, target=tgt), sourced=bool(src), source=src)
    stops = [
        stop("rotunda", "Rotunda", "Arrival", "Cars turn around this planted island below the main entrance. The covered walkway follows its curve, so you can cross the campus out of the rain.", [-1, LOW, 51.8], 9, [-23, 4.4, 62], [0, 5, 10]),
        stop("main", "Main Building", "Inaugurated May 10, 1986", "The permanent campus opened here in 1986, when the school was still New Era College. It became New Era University on June 30, 1995. Its four floors house Arts and Sciences, Communication, Criminology, Engineering and Architecture, and Informatics and Computing Studies.", [0, 0, 12], 9, [-19, 2.6, 23], [1, 7.8, 0]),
        stop("courtyard", "Inner courtyard", "Main Building", "Open galleries look onto courtyards behind the front wing. The outline comes from OpenStreetMap; the planting and benches are invented.", [-40.5, FLOOR, -17.2], 9, [-21, 7.4, -30], [-56, 4, -19], None),
        stop("hall", "University Hall", "Auditorium", "Raked seating in crimson faces a wide timber stage, with a balcony above. The interior follows the university's own photographs. Its position inside the building is a guess.", [0, FLOOR, -24], 10, [0, FLOOR + 4.4, -20], [0, FLOOR + 0.5, -46], None),
        stop("integrated", "Integrated School Building", "Basic education", "Elementary and high school moved into their own buildings on campus in 1991. The colleges of Education and Music are based here too. Two long blocks face each other across a narrow lawn.", [-118, 0, -60], 10, [-104.5, 2.4, -60], [-160, 6, -60]),
        stop("professional", "Professional Schools Building", "Inaugurated June 17, 2014", "The College of Law began its Juris Doctor program here in June 2014, the same year the College of Medicine was launched. Medical Technology is here as well. The blue walls and white bands make it easy to spot from the field.", [round(v, 2) for v in psb(-224, 0, -171)], 11, [round(v, 2) for v in psb(-196, 8, -188)], [round(v, 2) for v in psb(-222, 6, -150)]),
        stop("management", "School of Management Building", "Inaugurated August 9, 2019", "Home of Business Administration, Accountancy and the School of International Relations. A tall glazed entrance framed in green sits under a teal roof.", [-167, 0, 150.5], 10, [-134, 6.5, 171], [-172, 7, 138]),
    ]
    p = lambda pts: [[x, height(x, z) if y is None else y, z] for x, z, y in pts]
    def loop(model, speed, tint, pts, back=1.3, y=None):
        """Walk out along the points and back beside them."""
        L = LineString(pts)
        side = L.parallel_offset(back, "left")
        ret = list(side.coords)
        if math.dist(ret[0], pts[-1]) > math.dist(ret[-1], pts[-1]): ret.reverse()
        return dict(model=model, speed=speed, tint=tint, path=[[round(x, 2), round(height(x, z), 3) if y is None else y, round(z, 2)] for x, z in list(pts) + ret])
    f0, f1 = psb(-212, 0, -173)[::2], psb(-236, 0, -173)[::2]
    npcs = [
        loop("student_f", 1.25, 0.1, [(-60, 18.3), (0, 18.3), (60, 18.3)], 0.5),
        loop("student_m", 1.35, 0.6, [(8.6, 150), (8.6, 110), (8.6, 72)], 1.0),
        loop("student_f", 1.3, 0.35, [(9.2, 75), (9.2, 120), (9.2, 165)], 1.0),
        loop("student_f", 1.2, 0.8, [(-60, -11.8), (-40, -11.8), (-21, -11.8)], 0.6, FLOOR),
        loop("student_m", 1.3, 0.3, [(-21, -34.2), (-60, -34.2)], 0.6, FLOOR),
        loop("student_f", 1.2, 0.45, [(-114, -57.5), (-200, -57.5)], 3.0),
        loop("student_m", 1.3, 0.7, [(-200, -64), (-114, -64)], 1.5),
        loop("student_m", 1.4, 0.9, [f0, f1], 1.2),
        loop("student_f", 1.3, 0.2, [(-178, 148.5), (-150, 148.5)], 1.2),
        loop("student_m", 1.3, 0.15, [(-10, -6.8), (10, -6.8)], 1.2, FLOOR),
        loop("student_m", 1.3, 0.5, [(-106.6, -100), (-106.6, -20)], 0.6),
        loop("student_f", 1.25, 0.65, [(-40, 37.0), (-20, 37.6)], 1.0),
    ]
    rect = lambda a, b, c, d: [[a, b], [c, b], [c, d], [a, d]]
    rnd = lambda pts: [[round(x, 1), round(z, 1)] for x, z in pts]
    mp = dict(bounds=[X_MIN, Z_MIN, X_MAX, Z_MAX], buildings=[
        dict(name="Main Building", polygon=rnd([(-XC, 0), (XC, 0), (XC, -6), (XC + 25, -6), (XC + 25, -36), (XC, -36), (XC, -46), (14.5, -46), (14.5, -52), (-14.5, -52), (-14.5, -46), (-XC, -46), (-XC, -42), (-XC - 25, -42), (-XC - 25, -9), (-XC, -9)])),
        dict(name="Integrated School", polygon=rect(-227, -52.5, -109, -13.5)), dict(name="Integrated School", polygon=rect(-227, -106.5, -109, -67.5)),
        dict(name="Professional Schools", polygon=rnd([psb(x, 0, z)[::2] for x, z in ((-237, -164), (-211, -164), (-211, -78), (-237, -78))])),
        dict(name="School of Management", polygon=rect(-209, 120.5, -133, 143.5)), dict(name="Library", polygon=rect(83, 40, 122, 70)), dict(name="Chapel", polygon=rect(-191, 36, -175, 60))],
        paths=[rnd(p) for p in ([(-103, 14), (136, 14)], [(-103, 14), (-103, -106.5)], [(-103, 12), (-165, 8), (-208, 5), (-238, -8), (-250, -22), (-248.5, -110)], [(-250, -108), (-103, -106.5)],
               [(-103, -106), (-110, -149), (-126, -186), (-159, -209), (-220, -232)], [(-265, -113), (-209, -206), (-226, -222)], [(-206, 4), (-205, 25), (-216, 76), (-220, 186)], [(-217, 84), (-129, 86), (-129, 150), (-219, 151)],
               [(-1, 29), (136, 27)], [(-11, 33), (-60, 26), (-150, 17), (-200, 12)], [(-6.5, 52), (-6.5, 188)], [(2.5, 52), (2.5, 188)], [(-326, 190), (140, 190)], [(-96, -60), (97, -60), (97, 12)])])
    hall = os.path.join(ROOT, "docs", "hall.json")
    interiors = [dict(name="Lobby", min=[-18.6, 1, -13], max=[18.6, 8.0, 1.5], exposure=1.0, envIntensity=0.55, lights=[dict(position=[0, 7.2, -4], color="#ffe0b0", intensity=40, distance=18), dict(position=[13.5, 7.2, -6.5], color="#ffe0b0", intensity=18, distance=12), dict(position=[-13.5, 7.2, -6.5], color="#ffe0b0", intensity=18, distance=12)])]
    models = []
    if os.path.exists(hall):
        h = json.load(open(hall))
        o = [0, FLOOR, -9]
        mv = lambda q: [round(q[i] + o[i], 3) for i in range(3)]
        interiors.append(dict(name="University Hall", min=[-13.5, FLOOR - 3, -51], max=[13.5, FLOOR + 9.5, -9.2], exposure=h.get("exposure", 1), envIntensity=h.get("envIntensity", 0.3), lights=[{**l, "position": mv(l["position"])} for l in h.get("lights", [])]))
        cam = h.get("camera") or h.get("tourCamera") or h.get("tour_camera")
        if cam:
            next(s for s in stops if s["id"] == "hall")["camera"] = dict(position=mv(cam["position"]), target=mv(cam["target"]))
        models.append(dict(url="models/hall.glb", position=o, yaw=0))
    return dict(spawn=dict(position=[2.4, LOW, 57], yaw=math.pi), stops=stops, instances=inst, npcs=npcs, map=mp, models=models, interiors=interiors)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    T = textures()
    M = materials(T)
    main_building(); integrated_school()
    with K.transform(psb):
        professional_schools()
    management(); library_block(); site(); signs(); flags(); city()
    d = data()
    objs = K.emit(M)
    for o in objs:
        if o.name.startswith("COL_"):
            o.data.materials.clear()
    tris = sum(len(p.vertices) - 2 for o in objs if not o.name.startswith("COL_") for p in o.data.polygons)
    os.makedirs(os.path.join(ROOT, "public/data"), exist_ok=True)
    json.dump(d, open(os.path.join(ROOT, "public/data/campus.json"), "w"), separators=(",", ":"))
    if "--no-bake" not in sys.argv:
        from bake import bake
        from kit import TEX
        bake(objs, ROOT, TEX, d, (X_MIN, -Z_MAX, X_MAX, -Z_MIN))
    out = os.path.join(ROOT, "public/models/campus.glb")
    if "--no-export" not in sys.argv:
        bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_image_format="AUTO", export_animations=False)
        print("GLB MB", round(os.path.getsize(out) / 1e6, 2))
    print("objects", len(objs), "render tris", tris, "instances", {k: len(v) for k, v in d["instances"].items()})


if __name__ == "__main__":
    main()

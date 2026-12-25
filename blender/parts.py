"""Building parts shared by the modules. Everything takes the Kit first and works in campus coordinates (see site_plan.py)."""
import math
import os
import random

import bpy
import numpy as np
from kit import Face, Kit
from shapely.geometry import Polygon

FONTS = {"sans": "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", "serif": "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf"}
R = random.Random(1975)


def col(K, x0, x1, y0, y1, z0, z1):
    """Invisible box that stops people."""
    g, K.group = K.group, "COL"; K.box("none", x0, x1, y0, y1, z0, z1); K.group = g


def col_poly(K, pts, y0, y1):
    """Invisible walls around a closed outline of (x, z)."""
    g, K.group = K.group, "COL"; K.prism("none", Polygon(pts), y0, y1); K.group = g


def col_ramp(K, x0, x1, z0, y0, z1, y1):
    """Invisible slope to walk on, for stairs that run along z."""
    g, K.group = K.group, "COL"; K.poly("none", [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)); K.group = g


def turned(cx, cz, deg):
    """For K.transform(): builds something square at the origin, then turns it clockwise seen from above and moves it to (cx, cz)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y, z: (cx + x * c - z * s, y, cz + x * s + z * c)


def text(K, s, x, y, z, size, mat, sx=1.0, depth=0.06, face="Z", font="sans", spacing=1.0, align="CENTER", bevel=0.0):
    """Raised letters centred on (x, y, z), readable from `face` (Z south, z north, X east, x west). `size` is the letter height in metres / 0.7."""
    c = bpy.data.curves.new("txt", "FONT")
    c.body, c.size, c.align_x, c.align_y, c.extrude, c.resolution_u, c.space_character, c.bevel_depth = s, size, align, "CENTER", depth / 2, 4, spacing, bevel
    f = FONTS.get(font, font)
    if os.path.exists(f): c.font = bpy.data.fonts.load(f, check_existing=True)
    o = bpy.data.objects.new("txt", c); bpy.context.scene.collection.objects.link(o)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    P = {"Z": lambda v: (x + v.x * sx, y + v.y, z + v.z), "z": lambda v: (x - v.x * sx, y + v.y, z - v.z), "x": lambda v: (x - v.z, y + v.y, z + v.x * sx), "X": lambda v: (x + v.z, y + v.y, z - v.x * sx)}[face]
    Q = {"Z": lambda n: (n.x, n.y, n.z), "z": lambda n: (-n.x, n.y, -n.z), "X": lambda n: (n.z, n.y, -n.x), "x": lambda n: (-n.z, n.y, n.x)}[face]
    for p in me.polygons: K.poly(mat, [P(me.vertices[i].co) for i in p.vertices], Q(p.normal))
    bpy.data.objects.remove(o)


def slope(K, mat, pts, eave=(0, 1)):
    """One roof plane. pts[eave] are the two eave corners; ribs run up from the eave. Texture coordinates are in metres."""
    a, b = np.array(pts[eave[0]], float), np.array(pts[eave[1]], float); u = (b - a) / np.linalg.norm(b - a)
    n = np.cross(b - a, np.array(pts[(eave[1] + 1) % len(pts)], float) - a); n = n / np.linalg.norm(n); v = np.cross(n, u)
    if v[1] < 0: v = -v
    t = K.tile[mat]; uv = [(float(np.dot(np.array(p) - a, u)) / t, float(np.dot(np.array(p) - a, v)) / t) for p in pts]
    K.poly(mat, pts, (0, 1, 0), uv)


def hip(K, mat, x0, x1, z0, z1, y, rise, soffit=None, thick=0.12):
    """Hip roof over a rectangle given by its eaves."""
    c = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]; h = min(x1 - x0, z1 - z0) / 2; Y = y + rise
    if x1 - x0 >= z1 - z0:
        zc = (z0 + z1) / 2; p, q = (x0 + h, Y, zc), (x1 - h, Y, zc); F = ([c[0], c[1], q, p], [c[2], c[3], p, q], [c[1], c[2], q], [c[3], c[0], p])
    else:
        xc = (x0 + x1) / 2; p, q = (xc, Y, z0 + h), (xc, Y, z1 - h); F = ([c[1], c[2], q, p], [c[3], c[0], p, q], [c[0], c[1], p], [c[2], c[3], q])
    for f in F: slope(K, mat, f)
    if thick: K.box(mat, x0, x1, y - thick, y, z0, z1, "yY")
    if soffit: K.poly(soffit, [(a, y - thick, b) for a, _, b in c], (0, -1, 0))


def gable(K, mat, x0, x1, z0, z1, y, rise, along="x", soffit=None, thick=0.10):
    """Gable roof over a rectangle given by its eaves; the ridge runs along x or z."""
    Y = y + rise
    if along == "x":
        zc = (z0 + z1) / 2; slope(K, mat, [(x0, y, z1), (x1, y, z1), (x1, Y, zc), (x0, Y, zc)]); slope(K, mat, [(x1, y, z0), (x0, y, z0), (x0, Y, zc), (x1, Y, zc)])
        if soffit: K.poly(soffit, [(x0, y - thick, z1), (x1, y - thick, z1), (x1, Y - thick, zc), (x0, Y - thick, zc)], (0, -1, 0)); K.poly(soffit, [(x0, y - thick, z0), (x1, y - thick, z0), (x1, Y - thick, zc), (x0, Y - thick, zc)], (0, -1, 0))
    else:
        xc = (x0 + x1) / 2; slope(K, mat, [(x1, y, z1), (x1, y, z0), (xc, Y, z0), (xc, Y, z1)]); slope(K, mat, [(x0, y, z0), (x0, y, z1), (xc, Y, z1), (xc, Y, z0)])
        if soffit: K.poly(soffit, [(x1, y - thick, z1), (x1, y - thick, z0), (xc, Y - thick, z0), (xc, Y - thick, z1)], (0, -1, 0)); K.poly(soffit, [(x0, y - thick, z0), (x0, y - thick, z1), (xc, Y - thick, z1), (xc, Y - thick, z0)], (0, -1, 0))


def ring(K, mat, x0, x1, z0, z1, y0, y1, t):
    """Band of thickness t just inside a rectangle: gutters, parapets, kerbs."""
    K.box(mat, x0, x1, y0, y1, z1 - t, z1); K.box(mat, x0, x1, y0, y1, z0, z0 + t); K.box(mat, x0, x0 + t, y0, y1, z0 + t, z1 - t); K.box(mat, x1 - t, x1, y0, y1, z0 + t, z1 - t)


def stairs(K, x0, x1, ztop, ytop, n, rise, run, mat="concrete", nose="trim"):
    """Flight that descends towards +z from (ztop, ytop)."""
    for i in range(n):
        y, z = ytop - (i + 1) * rise, ztop + i * run
        if i < n - 1: K.poly(mat, [(x0, y, z), (x1, y, z), (x1, y, z + run), (x0, y, z + run)], (0, 1, 0))
        K.poly(mat, [(x0, y, z), (x1, y, z), (x1, y + rise, z), (x0, y + rise, z)], (0, 0, 1))
        for x, s in ((x0, -1), (x1, 1)): K.poly(mat, [(x, ytop - n * rise, z), (x, ytop - n * rise, z + run), (x, y, z + run), (x, y, z)], (s, 0, 0)) if i < n - 1 else None
        if nose: K.box(nose, x0, x1, y + rise - 0.03, y + rise + 0.004, z - 0.05, z + 0.015, "yz")
    col_ramp(K, x0, x1, ztop - 0.02, ytop, ztop + n * run, ytop - n * rise)


def rail(K, mat, pts, h=0.95, r=0.024, mid=1, post=1.5):
    """Tube railing along points (x, y, z) at floor level."""
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); up = np.array([0, 1, 0.0])
        for j in range(mid + 1): K.tube(mat, a + up * h * (1 - j / (mid + 1)), b + up * h * (1 - j / (mid + 1)), r if j == 0 else r * 0.75)
        n = max(1, round(L / post))
        for i in range(n + 1): p = a + (b - a) * i / n; K.tube(mat, p, p + up * h, r)


def aircon(K, F, u, v, w=0.66, h=0.42, d=0.46):
    """Window-type air conditioner sticking out of a wall on a small steel bracket."""
    F.box("grille", u - w / 2, u + w / 2, v, v + h, 0.0, d); F.box("iron_black", u - w / 2 + 0.05, u + w / 2 - 0.05, v + 0.05, v + h - 0.05, d, d + 0.004, "")
    for i in range(7): F.box("grille", u - w / 2 + 0.05, u + w / 2 - 0.05, v + 0.07 + i * 0.045, v + 0.085 + i * 0.045, d, d + 0.012)
    for s in (-1, 1):
        for i in range(4): F.box("iron_black", u + s * w / 2 - 0.002, u + s * w / 2 + 0.002, v + 0.10 + i * 0.07, v + 0.125 + i * 0.07, d * 0.35, d * 0.9)
    F.box("metal", u - w / 2 - 0.03, u - w / 2, v - 0.03, v, 0, d + 0.02); F.box("metal", u + w / 2, u + w / 2 + 0.03, v - 0.03, v, 0, d + 0.02)


def condenser(K, F, u, v, w=0.85, h=0.62, d=0.32, gap=0.12):
    """Outdoor unit of a split air conditioner on wall brackets."""
    F.box("grille", u - w / 2, u + w / 2, v, v + h, gap, gap + d); c = F.p(u - w * 0.12, v + h / 2, gap + d + 0.003); n = 18; r = h * 0.40
    F.k.poly("iron_black", [tuple(np.array(c) + np.array([F.u[0], 0, F.u[1]]) * r * math.cos(2 * math.pi * i / n) + np.array([0, r * math.sin(2 * math.pi * i / n), 0])) for i in range(n)], (F.n[0], 0, F.n[1]))
    for s in (-1, 1): F.box("metal", u + s * w * 0.32 - 0.02, u + s * w * 0.32 + 0.02, v - 0.05, v, 0, gap + d)


def window(K, F, u0, u1, v0, v1, cols=2, rows=1, frame="alu", glass="glass", depth=0.10, bar=0.05, sill="trim"):
    """Recessed framed window with reveals. The wall must have an opening or the window sits in front of it: depth is the recess behind the wall face."""
    d = -depth; F.quad(glass, u0, u1, v0, v1, d)
    for i in range(cols + 1): u = u0 + (u1 - u0) * i / cols; F.box(frame, max(u0, u - bar / 2), min(u1, u + bar / 2), v0, v1, d, d + 0.045)
    for j in range(rows + 1): v = v0 + (v1 - v0) * j / rows; F.box(frame, u0, u1, max(v0, v - bar / 2), min(v1, v + bar / 2), d, d + 0.04)
    if sill: F.box(sill, u0 - 0.08, u1 + 0.08, v0 - 0.07, v0 + 0.005, d, 0.07)       # a trace above the edge of the opening, so that the two never flicker


def wall_with_openings(K, F, mat, u0, u1, v0, v1, holes, reveal=0.12, reveal_mat=None):
    """Flat wall from (u0, v0) to (u1, v1) with rectangular holes [(a, b, c, d)] in (u, v), reveals included."""
    us = sorted({u0, u1, *[h[0] for h in holes], *[h[1] for h in holes]}); vs = sorted({v0, v1, *[h[2] for h in holes], *[h[3] for h in holes]})
    inside = lambda u, v: any(a < u < b and c < v < d for a, b, c, d in holes)
    for a, b in zip(vs, vs[1:]):
        run = None
        for c, d in list(zip(us, us[1:])) + [(None, None)]:
            solid = c is not None and not inside((c + d) / 2, (a + b) / 2)
            if solid: run = (run[0], d) if run else (c, d)
            elif run: F.quad(mat, run[0], run[1], a, b); run = None
    m = reveal_mat or mat
    for a, b, c, d in holes:
        for p, q, n in (((a, c), (b, c), (0, 1)), ((a, d), (b, d), (0, -1))): K.poly(m, [F.p(*p, -reveal), F.p(*q, -reveal), F.p(*q, 0), F.p(*p, 0)], (0, n[1], 0))
        for u, s in ((a, 1), (b, -1)): K.poly(m, [F.p(u, c, -reveal), F.p(u, d, -reveal), F.p(u, d, 0), F.p(u, c, 0)], (s * F.u[0], 0, s * F.u[1]))


def downspout(K, x, z, y0, y1, r=0.05, mat="white"):
    K.cyl(mat, (x, z), r, y0, y1, 10, caps=False)
    for i in range(int((y1 - y0) // 2.5) + 1): K.cyl(mat, (x, z), r * 1.35, y0 + 0.3 + i * 2.5, y0 + 0.36 + i * 2.5, 10)


def picture(name, img):
    """Saves a PIL picture for signs and returns its path; use with look.define(name, "image", image=path) and F.quad(..., uv=UV)."""
    from kit import TEX
    p = os.path.join(TEX, name + ".png"); img.convert("RGB").save(p); return p


UV = [(0, 0), (1, 0), (1, 1), (0, 1)]    # for F.quad with an image surface: lower left, lower right, upper right, upper left

"""University Hall interior for the browser walkthrough.

Run:  python blender/hall.py [--spp 256] [--no-bake] [--render]
Writes public/models/hall.glb and docs/hall.json (renders/hall/cycles_*.jpg with --render).

Blender axes: x = right, y = depth from the entrance (three.js -Z), z = up. Metres.
The model is lit by path-traced irradiance stored per vertex in COLOR_0 (tint x light).
"""
import argparse
import json
import math
import os
import random
import sys
import tempfile

import bpy  # noqa: E402  (bpy must load first, it provides addon_utils)
import addon_utils
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "public/models/hall.glb")
ap = argparse.ArgumentParser()
ap.add_argument("--spp", type=int, default=256)
ap.add_argument("--no-bake", action="store_true")
ap.add_argument("--render", action="store_true")
ap.add_argument("--blend", default="")
ap.add_argument("--out", default=OUT)
ap.add_argument("--still", help="only trace the tour picture of the hall into this folder, see stills.py")
ap.add_argument("--quick", action="store_true")
ap.add_argument("--front", action="store_true")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles")
addon_utils.enable("io_scene_gltf2")
rng = np.random.default_rng(1975)
random.seed(1975)
TMP = tempfile.mkdtemp(prefix="hall_")


def srgb(h):
    """'#rrggbb' to linear rgb."""
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))


# ---------------------------------------------------------------- layout
WALL_X = 12.9            # house side wall face
PANEL_D = 0.36           # slat panel projection
FOYER_X, FOYER_D, FOYER_H = 9.6, 5.2, 3.5
HOUSE_Y0 = 5.8           # rear wall face of the house
ROW0, PITCH, ROWS, DROP = 8.0, 1.05, 18, 0.10
ROW_END = ROW0 + PITCH * ROWS
FLAT = -DROP * ROWS      # level of the front cross aisle
STAGE_S = ROW_END + 2.6  # stage lip, measured on the centre line
STAGE_Z = FLAT + 0.90
RISE, GOING = 0.15, 0.32
PROS_Y = 33.2            # proscenium wall
BACK_Y = 40.7
CEIL = 9.0
BALC_S, BALC_Z = 13.9, 4.0
SEAT_W, SEATS, AISLE = 0.60, 16, 0.98
DOOR0, DOOR1, DOOR_H = 6.75, 8.55, 2.45   # foyer to house, mirrored


def bow(x):
    """Every row, the balcony and the stage lip follow the same shallow arc."""
    return x * x / 104.0


def tread(i):
    return -DROP * (i + 1)


# ---------------------------------------------------------------- textures
def fnoise(h, w, sy, sx, r=rng):
    """Tileable gaussian-filtered noise, zero mean, unit variance."""
    n = np.fft.rfft2(r.standard_normal((h, w)))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    n *= np.exp(-2 * np.pi ** 2 * ((fy * sy) ** 2 + (fx * sx) ** 2))
    n[0, 0] = 0
    o = np.fft.irfft2(n, (h, w))
    return o / (o.std() + 1e-9)


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def S(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def save_img(name, arr):
    """arr: row 0 = top, sRGB 0..1."""
    h, w = arr.shape[:2]
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(arr[::-1], 0, 1)
    im = bpy.data.images.new(name, w, h)
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = os.path.join(TMP, name + ".png")
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    im = bpy.data.images.load(os.path.join(TMP, name + ".png"))
    im.name = name
    im.pack()
    return im


def grain(h, w, stretch=90):
    """Wood figure running along the horizontal axis."""
    warp = fnoise(h, w, 26, w * .12)
    yy = np.arange(h)[:, None] / h
    fig = np.sin(2 * np.pi * (yy * 7 + warp * .42))
    return .5 * fig + .55 * fnoise(h, w, 1.1, stretch) + .35 * fnoise(h, w, .5, stretch * .4)


def tex_planks(n, rows, cols, lo, hi, gap, contrast=.16, tone=.32):
    """Plank floor, planks run horizontally, half-bond offset."""
    out = np.zeros((n, n, 3))
    ph, pw = n // rows, n // cols
    base = grain(n, n)
    for r in range(rows):
        off = int(rng.integers(0, pw))
        for c in range(cols):
            oy, ox = rng.integers(0, n, 2)
            g = np.take(np.take(base, np.arange(oy, oy + ph), 0, mode="wrap"),
                        np.arange(ox, ox + pw), 1, mode="wrap")
            t = .5 + contrast * g + tone * (rng.random() - .5)
            p = mix(lo, hi, t)
            e = np.ones((ph, pw))
            e[:1] = .55
            e[:, :1] = .55
            p = p * mix(gap, [1, 1, 1], e)
            xs = (np.arange(pw) + c * pw + off) % n
            out[r * ph:(r + 1) * ph][:, xs] = p
    return out


def tex_slats(n):
    """1.28 m square: vertical tongue-and-groove slats, wide light and dark bands, perforations."""
    slats = 16
    w = n // slats
    g = grain(n, n, 120).T
    # honey, honey, walnut ... in broad bands like the hall
    pat = [0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0]
    L0, L1, D0, D1 = S("#a3632b"), S("#c98a48"), S("#6b3a1a"), S("#92582c")
    out = np.zeros((n, n, 3))
    yy = np.arange(n)[:, None]
    for i, d in enumerate(pat):
        a, b = (D0, D1) if d else (L0, L1)
        gg = np.roll(g[:, i * w:(i + 1) * w], int(rng.integers(0, n)), 0)
        p = mix(a, b, .5 + .2 * gg + .22 * (rng.random() - .5))
        x = np.arange(w)
        prof = np.ones(w)
        prof[:4] = [.22, .3, .62, .86]
        prof[-2:] = [.93, .8]
        prof[4:6] = 1.10
        dots = (((yy % 16) < 5) & (abs(x - w * .55) < 1.6)[None])
        p = p * prof[None, :, None]
        p[np.broadcast_to(dots, p.shape[:2])] *= .55
        out[:, i * w:(i + 1) * w] = p
    return out


def tex_travertine(n):
    """Vein-cut travertine: wavy horizontal strata with thin dark lines."""
    yy = np.arange(n)[:, None] / n
    warp = .020 * fnoise(n, n, 40, 190) + .0045 * fnoise(n, n, 10, 45) + .0012 * fnoise(n, n, 2, 8)
    p1 = fnoise(1, 4096, 0, 60)[0]
    p2 = fnoise(1, 4096, 0, 14)[0]
    p3 = fnoise(1, 4096, 0, 5)[0]
    idx = (((yy + warp) % 1) * 4096).astype(int) % 4096
    t = .52 + .17 * p1[idx] + .10 * p2[idx] + .05 * fnoise(n, n, .7, 7)
    c = mix(S("#7d6550"), S("#d9c8b0"), t)
    line = np.exp(-(np.abs(p3[idx]) / .13) ** 2) * np.clip(.5 + .6 * fnoise(n, n, 5, 60), 0, 1)
    line *= np.clip(.35 + .7 * p2[idx], 0, 1)
    c = mix(c, S("#4a3626"), .75 * line)
    for r in range(4):                                  # 0.6 x 1.2 m slabs on a 2.4 m tile
        y = r * n // 4
        c[y:y + 2] *= .62
        for k in range(2):
            x = (k * n // 2 + (r % 2) * n // 4) % n
            c[y:y + n // 4, x:x + 2] *= .7
    return c


def tex_marble(n):
    """Polished cream porcelain, 2.4 m tile with 0.6 x 1.2 m pieces."""
    out = np.zeros((n, n, 3))
    f = fnoise(n, n, 60, 60) + .5 * fnoise(n, n, 22, 22) + .22 * fnoise(n, n, 7, 7)
    f2 = fnoise(n, n, 90, 90) + .4 * fnoise(n, n, 16, 16)
    cloud = fnoise(n, n, 50, 80)
    for r in range(4):
        for k in range(2):
            oy, ox = rng.integers(0, n, 2)
            ys, xs = np.arange(oy, oy + n // 4) % n, np.arange(ox, ox + n // 2) % n
            a, b, cl = f[np.ix_(ys, xs)], f2[np.ix_(ys, xs)], cloud[np.ix_(ys, xs)]
            c = mix(S("#cfc3b1"), S("#e4dccd"), .5 + .3 * cl)
            c = mix(c, S("#c79f6e"), .55 * np.exp(-(np.abs(a) / .05) ** 2))
            c = mix(c, S("#b9a99a"), .45 * np.exp(-(np.abs(b - .4) / .09) ** 2))
            c[:2] *= .72
            c[:, :2] *= .72
            out[r * n // 4:(r + 1) * n // 4, k * n // 2:(k + 1) * n // 2] = c
    return out


def tex_seat(n):
    """Atlas. Left column: backrest (top 3/4) and cushion (bottom). Right: shell, plain cloth, plain black."""
    yy, xx = np.mgrid[0:n, 0:n] / n
    cloth_lo, cloth_hi = S("#7d1038"), S("#a81d4c")
    per = 1 / 28                                        # woven lozenges with a gold stitch
    u, v = (xx / per) % 1, (yy / per) % 1
    loz = np.abs(u - .5) + np.abs(v - .5)
    cloth = mix(cloth_lo, cloth_hi, .62 + .16 * fnoise(n, n, .8, .8) - .42 * (np.abs(loz - .33) < .07) + .15 * (loz < .22))
    gold = (np.maximum(np.abs(np.abs(u - .5) - .5), np.abs(np.abs(v - .5) - .5)) < .085)
    cloth[gold] = S("#c98a3c")
    img = cloth.copy()
    black = mix(S("#111214"), S("#1d1e21"), .5 + .25 * fnoise(n, n, 1, 1))

    # backrest, local a in -1..1 across, b in 0 (bottom) .. 1 (top)
    a, b = xx / .5 * 2 - 1, 1 - yy / .75
    back = (xx < .5) & (yy < .75)
    edge = lambda d, w: np.exp(-(d / w) ** 2)
    shade = 1 - .42 * edge(np.abs(a) - .72 - .10 * np.cos((b - .25) * 3), .022) * (b < .60)
    for h in (.10, .19, .28):
        shade -= .45 * edge(b - h, .008) * (np.abs(a) < .52)
        shade += .13 * edge(b - h - .03, .018) * (np.abs(a) < .52)
    shade *= 1 - .25 * np.clip((np.abs(a) - .8) / .2, 0, 1)
    img[back] = (img * shade[..., None])[back]
    # leather headrest: wide at the top, U-shaped at the bottom
    q = np.clip((b - .60) / .40, 0, 1)
    hw = .47 * (1 - (1 - np.clip(q / .45, 0, 1)) ** 3) ** (1 / 2.2) + .17 * q ** 1.4
    inside = np.where(b > .60, np.minimum(hw - np.abs(a), (b - .60) * 1.6), -1)
    head = back & (inside > 0)
    sh = .75 + .5 * np.clip(inside / .06, 0, 1) - .15 * np.clip((.8 - b) * 3, 0, 1)
    img[head] = (black * 1.35 * sh[..., None])[head]
    rim = back & (np.abs(inside) < .012)
    img[rim] = S("#0a0a0b")
    # plain gold disc, no seal
    dx, dy = a * .235, (b - .805) * .60
    rr = np.hypot(dx, dy)
    disc = back & (rr < .062)
    img[disc] = mix(S("#b98a2e"), S("#f0cf74"), .55 + 2.2 * (dx * -.6 + dy) / .062 * .22 + .12 * fnoise(n, n, 6, 1))[disc]
    ring = back & (np.abs(rr - .055) < .003)
    img[ring] = S("#8f661d")
    # shell of the folded seat, perforated
    sx, sy = (xx - .5) / .5, yy / .5
    shell = (xx >= .5) & (yy < .5)
    q = 26
    hole = (np.hypot((sx * q + (np.floor(sy * q) % 2) * .5) % 1 - .5, (sy * q) % 1 - .5) < .24)
    hole &= (sy > .22) & (sy < .70) & (np.abs(sx - .5) < .40)
    c = black * 1.5
    fr = np.minimum(np.minimum(sy - .19, .73 - sy), .43 - np.abs(sx - .5))
    c = c * (1 - .5 * edge(fr, .012))[..., None] + .035 * edge(fr + .02, .012)[..., None]
    c[hole] = S("#050506")
    tag = (np.abs(sx - .5) < .06) & (np.abs(sy - .10) < .03)
    c[tag] = S("#c9ccd2")
    img[shell] = c[shell]
    dark = (xx >= .75) & (yy >= .5) & (yy < .75)
    img[dark] = (black * 2.0)[dark]
    return img


def tex_mesh(n):
    """Black open-cell ceiling mesh."""
    yy, xx = np.mgrid[0:n, 0:n]
    k = n // 8
    d = np.hypot((xx % k) - k / 2 + .5, (yy % k) - k / 2 + .5) / k
    return mix(S("#08080b"), S("#484852"), (d - .30) * 9)


def tex_glow(n):
    """LED-washed blue recess: bright at both edges (where the strips sit), deep blue between."""
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1)
    e = np.exp(-xx / .13) + np.exp(-(1 - xx) / .13)
    c = mix(S("#0c0a7c"), S("#2c20e8"), .12 + e)
    return mix(c, S("#a29aff"), (e - .5) * 1.3)


def tex_flags(n):
    yy, xx = np.mgrid[0:n, 0:n] / n
    c = np.zeros((n, n, 3))
    L = xx < .5
    c[L & (yy < .5)] = S("#1f3f9e")
    c[L & (yy >= .5)] = S("#b5162c")
    tri = L & (xx / .5 < .55 * (1 - np.abs(yy - .5) * 2))
    c[tri] = S("#eeeae0")
    u, v = xx / .5 * 2, yy
    r, th = np.hypot(u - .36, v - .5), np.arctan2(v - .5, u - .36)
    c[L & ((r < .10) | ((r < .19) & (np.abs(((th * 8 / 2 / np.pi) % 1) - .5) < .17)))] = S("#e9b32c")
    R = ~L
    c[R] = S("#1c2f8c")
    u = (xx - .5) / .5 * 2
    c[R & (u > .72) & (u < .80)] = S("#e9e6dc")
    c[R & (u <= .72)] = S("#8f1238")
    c[R & (np.hypot(u - 1.35, v - .5) < .24)] = S("#d9a83a")
    weave = 1 + .03 * fnoise(n, n, .6, .6)
    return c * weave[..., None]


# ---------------------------------------------------------------- materials
MAT, ALBEDO = {}, {}


def material(name, color=(1, 1, 1), img=None, rough=.6, metal=0., emit=None, estr=0., eimg=None,
             alpha=1., double=False, bake_emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    m.use_backface_culling = not double
    if alpha < 1:
        m.surface_render_method = "BLENDED"
    if img:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    if eimg:
        t2 = nt.nodes.new("ShaderNodeTexImage")
        t2.image = eimg
        nt.links.new(t2.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = estr
    m["bake_emit"] = bake_emit if bake_emit is not None else estr
    m["estr"] = estr
    MAT[name] = m
    return m


def tint_nodes(on):
    """Cycles needs base x vertex tint; the exporter needs the plain base (COLOR_0 is implicit)."""
    for m in MAT.values():
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        inp = b.inputs["Base Color"]
        if on:
            mx = nt.nodes.new("ShaderNodeMix")
            mx.name = "TINT"
            mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
            mx.inputs["Factor"].default_value = 1
            at = nt.nodes.new("ShaderNodeAttribute")
            at.name, at.attribute_name = "TINTA", "Tint"
            if inp.is_linked:
                src = inp.links[0].from_socket
                nt.links.new(src, mx.inputs[6])
            else:
                mx.inputs[6].default_value = inp.default_value
            nt.links.new(at.outputs["Color"], mx.inputs[7])
            nt.links.new(mx.outputs[2], inp)
            b.inputs["Emission Strength"].default_value = m["bake_emit"]
        elif "TINT" in nt.nodes:
            mx = nt.nodes["TINT"]
            src = mx.inputs[6].links[0].from_socket if mx.inputs[6].is_linked else None
            nt.nodes.remove(mx)
            nt.nodes.remove(nt.nodes["TINTA"])
            if src:
                nt.links.new(src, inp)
            b.inputs["Emission Strength"].default_value = m["estr"]


# ---------------------------------------------------------------- mesh builder
class Part:
    def __init__(self):
        self.v, self.f, self.uv, self.t = [], [], [], []


PARTS = {}


def part(mat):
    return PARTS.setdefault(mat, Part())


def add(p, verts, faces, uvs, tint=(1, 1, 1)):
    if isinstance(p, str):
        p = part(p)
    o = len(p.v)
    p.v += [tuple(map(float, q)) for q in verts]
    p.uv += [tuple(map(float, q)) for q in uvs]
    p.t += list(tint) if isinstance(tint, list) else [tint] * len(verts)
    p.f += [tuple(o + i for i in f) for f in faces]


def surf(p, f, nu, nv, face, uv=None, tint=(1, 1, 1)):
    """Grid patch f(u,v). `face` is the rough direction the front should look at."""
    P = [Vector(f(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    w = nu + 1
    F = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(nv) for i in range(nu)]
    n = Vector((0, 0, 0))
    m = F[len(F) // 2 + (nu // 2 if nv > 1 else 0) if len(F) > 1 else 0]
    n = (P[m[2]] - P[m[0]]).cross(P[m[3]] - P[m[1]])
    d = Vector(face(P[m[0]]) if callable(face) else face)
    if n.dot(d) < 0:
        F = [q[::-1] for q in F]
    U = [uv(q, i % w / nu, i // w / nv) if uv else (0, 0) for i, q in enumerate(P)]
    add(p, P, F, U, tint)


def box(p, x0, x1, y0, y1, z0, z1, faces="xXyYzZ", tint=(1, 1, 1), scale=1., seg=1.0, flip=False):
    """Axis box; every face is its own subdivided patch. flip turns the texture 90 degrees."""
    def go(o, a, b, n):
        la, lb = Vector(a).length, Vector(b).length
        o, a, b = Vector(o), Vector(a), Vector(b)
        ax = max(range(3), key=lambda k: abs(a[k]))
        bx = max(range(3), key=lambda k: abs(b[k]))
        uvf = (lambda q, u, v: (q[bx] / scale, q[ax] / scale)) if flip else (lambda q, u, v: (q[ax] / scale, q[bx] / scale))
        surf(p, lambda u, v: o + a * u + b * v, max(1, round(la / seg)), max(1, round(lb / seg)), n, uvf, tint)
    dx, dy, dz = (x1 - x0, 0, 0), (0, y1 - y0, 0), (0, 0, z1 - z0)
    if "x" in faces: go((x0, y0, z0), dy, dz, (-1, 0, 0))
    if "X" in faces: go((x1, y0, z0), dy, dz, (1, 0, 0))
    if "y" in faces: go((x0, y0, z0), dx, dz, (0, -1, 0))
    if "Y" in faces: go((x0, y1, z0), dx, dz, (0, 1, 0))
    if "z" in faces: go((x0, y0, z0), dx, dy, (0, 0, -1))
    if "Z" in faces: go((x0, y0, z1), dx, dy, (0, 0, 1))


def prism(p, poly, z0, z1, scale=1., tint=(1, 1, 1), nz=1, caps="zZ", closed=True, u0=0.):
    """Extruded counter-clockwise polygon, faceted sides."""
    n = len(poly)
    u = u0
    for i in range(n if closed else n - 1):
        a, b = Vector((*poly[i], 0)), Vector((*poly[(i + 1) % n], 0))
        L = (b - a).length
        out = Vector((b.y - a.y, a.x - b.x, 0))
        uu = u
        surf(p, lambda s, t: (a + (b - a) * s) + Vector((0, 0, z0 + (z1 - z0) * t)),
             max(1, round(L / 1.2)), nz, out, lambda q, s, t: ((uu + L * s) / scale, q[2] / scale), tint)
        u += L
    for k, z, d in (("z", z0, -1), ("Z", z1, 1)):
        if k in caps:
            f = tuple(range(n)) if d > 0 else tuple(reversed(range(n)))
            add(p, [(*q, z) for q in poly], [f], [(q[0] / scale, q[1] / scale) for q in poly], tint)


def cyl(p, c, r, z0, z1, n=10, tint=(1, 1, 1), r1=None, caps="zZ", scale=1.):
    r1 = r if r1 is None else r1
    surf(p, lambda u, v: (c[0] + (r + (r1 - r) * v) * math.cos(2 * math.pi * u),
                          c[1] + (r + (r1 - r) * v) * math.sin(2 * math.pi * u), z0 + (z1 - z0) * v),
         n, 1, lambda q: (q[0] - c[0], q[1] - c[1], 0), lambda q, u, v: (u, q[2] / scale), tint)
    for k, z, rr, d in (("z", z0, r, -1), ("Z", z1, r1, 1)):
        if k in caps:
            P = [(c[0] + rr * math.cos(2 * math.pi * i / n), c[1] + rr * math.sin(2 * math.pi * i / n), z) for i in range(n)]
            add(p, P, [tuple(range(n)) if d > 0 else tuple(reversed(range(n)))], [(q[0], q[1]) for q in P], tint)


def tube(p, pts, r, n=8, tint=(1, 1, 1), caps=True):
    """Round bar through a list of points."""
    pts = [Vector(q) for q in pts]
    V, F = [], []
    for i, q in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized()
        b = d.cross(a)
        V += [q + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r for k in range(n)]
    for i in range(len(pts) - 1):
        for k in range(n):
            F.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    if caps:
        F += [tuple(reversed(range(n))), tuple(range(len(V) - n, len(V)))]
    add(p, V, F, [(0, 0)] * len(V), tint)


FONT = None
for cand in ("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
             "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
    if os.path.exists(cand):
        FONT = bpy.data.fonts.load(cand)
        break


def text(p, s, width, depth, loc, facing, tint=(1, 1, 1), res=2, height=None, grow=0.):
    """Extruded lettering centred on loc, scaled to a width. facing: 'y' '-y' 'x' '-x'."""
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.align_x, cu.align_y = s, "CENTER", "CENTER"
    if FONT:
        cu.font = FONT
    cu.extrude, cu.resolution_u, cu.offset = .5, res, grow
    ob = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    k = width / (max(xs) - min(xs))
    ky = height / (max(ys) - min(ys)) if height else k
    cy, cx = (max(ys) + min(ys)) / 2, (max(xs) + min(xs)) / 2
    R = Matrix.Rotation({"-y": 0, "x": math.pi / 2, "y": math.pi, "-x": -math.pi / 2}[facing], 4, "Z") @ \
        Matrix.Rotation(math.pi / 2, 4, "X")
    V = [Vector(loc) + R @ Vector(((v.co.x - cx) * k, (v.co.y - cy) * ky, v.co.z * depth)) for v in me.vertices]
    add(p, V, [tuple(q.vertices) for q in me.polygons], [(0, 0)] * len(V), tint)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


def to_object(name, p, mat, sharp=35):
    me = bpy.data.meshes.new(name)
    me.from_pydata(p.v, [], p.f)
    uv = me.uv_layers.new(name="UVMap")
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    uv.data.foreach_set("uv", np.asarray(p.uv, np.float32)[li].ravel())
    for nm in ("Tint", "Col"):
        a = me.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[np.asarray(p.t, np.float32), np.ones(len(p.v))].astype(np.float32).ravel())
    me.color_attributes.active_color_name = "Col"
    me.color_attributes.render_color_index = me.color_attributes.find("Col")
    me.materials.append(MAT[mat])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(sharp))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- colours
GREY = srgb("#b9b3a8")
TAUPE = srgb("#a39483")
WHITE = srgb("#e9e8e6")
BLUE = srgb("#1c1f94")
PALE = srgb("#9fb0c4")
CREAM = srgb("#b3a482")
DARK = srgb("#17171b")
TRIM = srgb("#7a4a26")
TEAL = srgb("#1d5a63")
CRIMSON = srgb("#8a1238")
STEEL = srgb("#c9ccd0")
GOLD = srgb("#d9a441")
LIGHTS = []        # (x, y, z, watts, rgb, size)


def downlight(x, y, z, w=55, col=(1, .95, .87), r=.115):
    cyl("LAMP_white", (x, y), r, z - .012, z - .004, 10, caps="z")
    surf("paint", lambda u, v: (x + (r + .035 * v) * math.cos(2 * math.pi * u),
                                y + (r + .035 * v) * math.sin(2 * math.pi * u), z - .014 + .010 * v),
         10, 1, (0, 0, -1), tint=WHITE)
    LIGHTS.append((x, y, z - .03, w, col, r * 1.8))


def slat_panel(o, t, n, w, z0, z1, d=PANEL_D, ch=.26, cap=True):
    """Faceted slatted pilaster with a stepped timber cap, standing on a wall."""
    o, t, n = Vector((*o, 0)), Vector((*t, 0)), Vector((*n, 0))
    def poly(e):
        pts = [o - t * e, o + t * ch * .9 + n * (d + e) - t * e * .5, o + t * (w - ch * .9) + n * (d + e) + t * e * .5, o + t * (w + e)]
        q = [(a.x, a.y) for a in pts]
        area = sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4))
        return q if area > 0 else q[::-1]
    q = poly(0)
    # keep only the three visible sides (drop the one lying on the wall)
    wall = {(round(o.x, 4), round(o.y, 4)), (round((o + t * w).x, 4), round((o + t * w).y, 4))}
    k = next(i for i in range(4) if {tuple(round(c, 4) for c in q[i]), tuple(round(c, 4) for c in q[(i + 1) % 4])} == wall)
    vis = [q[(k + 1 + i) % 4] for i in range(4)]
    prism("slats", vis, z0, z1, 1.28, nz=max(2, round((z1 - z0) / .8)), caps="", closed=False, u0=random.choice((0, .32, .64)))
    if cap:
        prism("wood", poly(.03), z1 - .02, z1 + .07, 1.6, tint=(.8, .74, .7))
        prism("wood", poly(.065), z1 + .07, z1 + .15, 1.6, tint=(.95, .9, .85))
    prism("wood", poly(.02), z0 - .02, z0 + .14, 1.6, tint=(.5, .42, .38), caps="Z")


def glow(o, t, n, w, z0, z1):
    """LED-lit recess between two panels."""
    o, t, n = Vector((*o, 0)), Vector((*t, 0)), Vector((*n, 0))
    surf("glow", lambda u, v: o + t * w * u + n * .012 + Vector((0, 0, z0 + (z1 - z0) * v)), 1,
         max(1, round((z1 - z0) / 1.6)), n, lambda q, u, v: (.02 + .96 * u, v))


def exit_sign(loc, facing, s="EXIT", mat="LAMP_red", w=.34):
    x, y, z = loc
    ax = facing[-1]
    sg = -1 if facing[0] == "-" else 1
    hw = w * .72
    if ax == "x":
        box("paint", min(x, x + sg * .05), max(x, x + sg * .05), y - hw, y + hw, z - .12, z + .12, tint=GREY)
        surf(mat, lambda u, v: (x + sg * .052, y - hw + .015 + (2 * hw - .03) * u, z - .105 + .21 * v), 1, 1, (sg, 0, 0))
        text("LAMP_white", s, w, .003, (x + sg * .056, y, z), facing, res=1)
    else:
        box("paint", x - hw, x + hw, min(y, y + sg * .05), max(y, y + sg * .05), z - .12, z + .12, tint=GREY)
        surf(mat, lambda u, v: (x - hw + .015 + (2 * hw - .03) * u, y + sg * .052, z - .105 + .21 * v), 1, 1, (0, sg, 0))
        text("LAMP_white", s, w, .003, (x, y + sg * .056, z), facing, res=1)


# ---------------------------------------------------------------- foyer
def foyer():
    X, D, H = FOYER_X, FOYER_D, FOYER_H
    surf("marble", lambda u, v: (-X + 2 * X * u, HOUSE_Y0 * v, 0), 32, 10, (0, 0, 1), lambda q, u, v: (q[0] / 2.4, q[1] / 2.4))
    # entrance wall: dark curtain wall with the 3.6 x 2.6 m opening
    for s in (-1, 1):
        a, b = sorted((s * 1.8, s * X))
        box("gloss", a, b, .02, .16, 0, H, "Y", tint=srgb("#101114"), seg=.8)
        for k in range(7):
            x = s * (1.86 + k * (X - 1.92) / 6)
            box("gloss", x - .05, x + .05, .16, .26, 0, H, "xXY", tint=srgb("#2a2726"), seg=1.2)
        for z in (0.0, 1.05, 2.6, H - .1):
            box("gloss", a, b, .16, .23, z, z + .09, "zZY", tint=srgb("#2a2726"), seg=1.4)
        box("steel", *sorted((s * 1.8, s * 1.74)), .0, .26, 0, 2.6, "xXyY", tint=STEEL)
        # glass leaves standing open
        x = s * 1.71
        box("GLASS_entrance", x - .006, x + .006, .34, 1.98, .06, 2.52, "xX", seg=3)
        for z0, z1 in ((.0, .09), (2.50, 2.56)):
            box("steel", x - .025, x + .025, .30, 2.0, z0 + .01, z1, "xXyYzZ", tint=STEEL, seg=3)
        tube("steel", [(x - s * .075, 1.78, .75), (x - s * .075, 1.78, 1.75)], .017, 8, STEEL)
        for z in (.85, 1.65):
            tube("steel", [(x, 1.78, z), (x - s * .075, 1.78, z)], .009, 6, STEEL)
    box("gloss", -1.8, 1.8, 0, .16, 2.6, H, "yYz", tint=srgb("#101114"), seg=.9)
    box("steel", -1.8, 1.8, 0, .26, 2.54, 2.6, "yYz", tint=STEEL, seg=2)
    box("gloss", -.0 - X, -1.8, 0, .02, 0, H, "y", tint=srgb("#101114"), seg=2)
    box("gloss", 1.8, X, 0, .02, 0, H, "y", tint=srgb("#101114"), seg=2)
    box("steel", -1.8, 1.8, -.0, .3, .0, .006, "Z", tint=STEEL, seg=2)

    # travertine wall, dense around the lettering so the halo survives the vertex bake
    tr = lambda q, u, v: (q[0] / 2.4, q[2] / 2.4)
    for x0, x1, z0, z1, nu, nv in ((-DOOR0, DOOR0, 0, 1.35, 22, 3), (-DOOR0, -4.9, 1.35, 3.2, 4, 6), (4.9, DOOR0, 1.35, 3.2, 4, 6),
                                   (-4.9, 4.9, 1.35, 3.2, 84, 15), (-DOOR0, DOOR0, 3.2, H, 22, 1)):
        surf("travertine", lambda u, v: (x0 + (x1 - x0) * u, D, z0 + (z1 - z0) * v), nu, nv, (0, -1, 0), tr)
    box("gloss", -DOOR0, DOOR0, D - .02, D, 0, .16, "yZ", tint=srgb("#3b2320"), seg=1.2)
    text("LAMP_blue", "UNIVERSITY HALL", 8.62, .010, (0, D - .035, 1.92), "-y", grow=.012, height=.80)
    text("steel", "UNIVERSITY HALL", 8.6, .045, (0, D - .115, 1.92), "-y", tint=srgb("#ecd3bd"), res=4, height=.78)
    disc_wall("steel", (0, D, 2.84), .36, -1)

    for s in (-1, 1):
        # wall beyond the doors, door headers and reveals
        a, b = sorted((s * DOOR1, s * X))
        surf("travertine", lambda u, v: (a + (b - a) * u, D, H * v), 2, 5, (0, -1, 0), tr)
        a, b = sorted((s * DOOR0, s * DOOR1))
        surf("travertine", lambda u, v: (a + (b - a) * u, D, DOOR_H + (H - DOOR_H) * v), 3, 2, (0, -1, 0), tr)
        box("paint", a, b, D, HOUSE_Y0, 0, DOOR_H, "", tint=CREAM)
        surf("paint", lambda u, v: (a, D + (HOUSE_Y0 - D) * u, DOOR_H * v), 2, 4, (1, 0, 0), tint=CREAM)
        surf("paint", lambda u, v: (b, D + (HOUSE_Y0 - D) * u, DOOR_H * v), 2, 4, (-1, 0, 0), tint=CREAM)
        surf("paint", lambda u, v: (a + (b - a) * v, D + (HOUSE_Y0 - D) * u, DOOR_H), 2, 3, (0, 0, -1), tint=CREAM)
        for x0, x1, z0, z1 in ((a - .09, a, 0, DOOR_H + .09), (b, b + .09, 0, DOOR_H + .09), (a, b, DOOR_H, DOOR_H + .09)):
            box("steel", x0, x1, D - .06, D + .02, z0, z1, "xXyzZ", tint=STEEL, seg=3)
            box("steel", x0, x1, HOUSE_Y0 - .02, HOUSE_Y0 + .06, z0, z1, "xXYzZ", tint=STEEL, seg=3)
        # leaves folded back flat against the wall
        for x0, x1, hx in ((a - .99, a - .12, a - .9), (b + .12, b + .95, b + .86)):
            box("gloss", x0, x1, D - .09, D - .035, .02, DOOR_H, "xXyzZ", tint=srgb("#241a18"), seg=1)
            tube("steel", [(hx, D - .15, .8), (hx, D - .15, 1.5)], .016, 8, STEEL)
            for z in (.86, 1.44):
                tube("steel", [(hx, D - .09, z), (hx, D - .15, z)], .009, 6, STEEL)
        exit_sign(((a + b) / 2, D, DOOR_H + .33), "-y", "MAIN ENTRANCE", "LAMP_green", .95)
        # end wall with the closed balcony door
        surf("travertine", lambda u, v: (s * X, HOUSE_Y0 * u, H * v), 8, 6, (-s, 0, 0), lambda q, u, v: (q[1] / 2.4, q[2] / 2.4))
        x0, x1 = sorted((s * X, s * (X - .05)))
        box("gloss", x0, x1, 1.7, 3.3, 0, 2.35, "xXyYZ", tint=srgb("#241a18"), seg=.9)
        x0, x1 = sorted((s * X, s * (X - .08)))
        for y0, y1, z0, z1 in ((1.6, 1.7, 0, 2.45), (3.3, 3.4, 0, 2.45), (1.7, 3.3, 2.35, 2.45), (2.48, 2.52, 0, 2.35)):
            box("steel", x0, x1, y0, y1, z0, z1, tint=STEEL, seg=3)
        exit_sign((s * X, 2.5, 2.78), "-x" if s > 0 else "x", "BALCONY", "LAMP_green", .6)

    # ceiling with three coffers
    cof = [(-6.9, -3.5), (-2.1, 2.1), (3.5, 6.9)]
    y0, y1, up = 1.2, 4.0, .42
    xs = [-X] + [c for k in cof for c in k] + [X]
    for a, b in ((0, y0), (y1, D)):
        surf("paint", lambda u, v: (-X + 2 * X * u, a + (b - a) * v, H), 30, 2, (0, 0, -1), tint=WHITE)
    for i in range(0, len(xs), 2):
        a, b = xs[i], xs[i + 1]
        surf("paint", lambda u, v: (a + (b - a) * u, y0 + (y1 - y0) * v, H), max(2, int((b - a) / .6)), 5, (0, 0, -1), tint=WHITE)
    for a, b in cof:
        surf("mesh", lambda u, v: (a + (b - a) * u, y0 + (y1 - y0) * v, H + up), 6, 5, (0, 0, -1), lambda q, u, v: (q[0] / .32, q[1] / .32))
        cx, cy = (a + b) / 2, (y0 + y1) / 2
        for p0, p1 in (((a, y0), (b, y0)), ((b, y0), (b, y1)), ((b, y1), (a, y1)), ((a, y1), (a, y0))):
            P0, P1 = Vector((*p0, 0)), Vector((*p1, 0))
            inn = Vector((cx, cy, 0)) - (P0 + P1) / 2
            inn.normalize()
            surf("paint", lambda u, v: P0 + (P1 - P0) * u + Vector((0, 0, H + up * v)), 6, 3, inn, tint=WHITE)
            surf("LAMP_cove", lambda u, v: P0 + (P1 - P0) * u + inn * (.012) + Vector((0, 0, H + .27 + .035 * v)), 1, 1, inn)
        chandelier(cx, cy, H + up, .40 if cx == 0 else .32)
    for x in (-8.3, -2.8, 2.8, 8.3):
        for y in (.75, 4.55):
            downlight(x, y, H, 26)
    for x in (-5.2, 0, 5.2):
        downlight(x, 4.6, H, 26)
        downlight(x, .7, H, 26)
    desk()


def disc_wall(mat, c, r, sgn):
    """Plain gold disc on a wall whose normal is y*sgn."""
    x, y, z = c
    n = 40
    def ring(r0, y0, r1, y1, tint):
        surf(mat, lambda u, v: (x + (r0 + (r1 - r0) * v) * math.cos(2 * math.pi * u), y + sgn * (y0 + (y1 - y0) * v),
                                z + (r0 + (r1 - r0) * v) * math.sin(2 * math.pi * u)), n, 1,
             (lambda q: (q[0] - x, 0, q[2] - z)) if abs(r1 - r0) < 1e-3 else (0, sgn, 0), tint=tint)
    ring(r, .03, r, .10, GOLD)
    ring(r, .10, r * .90, .115, GOLD)
    ring(r * .90, .115, r * .86, .085, srgb("#a87420"))
    ring(r * .86, .085, .001, .10, GOLD)
    surf("LAMP_blue", lambda u, v: (x + (r * (.9 + .13 * v)) * math.cos(2 * math.pi * u), y + sgn * .02,
                                    z + (r * (.9 + .13 * v)) * math.sin(2 * math.pi * u)), n, 1, (0, sgn, 0))


def chandelier(x, y, top, r):
    """Tiered crystal basket: gilt rings and hanging drops."""
    tube("steel", [(x, y, top), (x, y, top - .30)], .012, 6, GOLD)
    cyl("steel", (x, y), .07, top - .03, top, 12, GOLD)
    z = top - .30
    tiers = [(r * .45, 0), (r * .8, -.10), (r, -.22), (r * .86, -.34), (r * .64, -.44), (r * .38, -.53), (r * .15, -.60)]
    for k, (rr, dz) in enumerate(tiers):
        n = max(6, int(rr * 96))
        tube("steel", [(x + rr * math.cos(2 * math.pi * i / 18), y + rr * math.sin(2 * math.pi * i / 18), z + dz) for i in range(19)],
             .007, 4, GOLD, caps=False)
        for i in range(n):
            a = 2 * math.pi * (i + .5 * (k % 2)) / n
            c = Vector((x + rr * math.cos(a), y + rr * math.sin(a), z + dz - .05))
            h, w = .06, .019
            V = [c + Vector(q) for q in ((0, 0, h * .7), (w, 0, 0), (0, w, 0), (-w, 0, 0), (0, -w, 0), (0, 0, -h))]
            add("LAMP_crystal" if i % 2 else "crystal", V, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)],
                [(0, 0)] * 6)
    for r0, r1, a, b in ((r * .30, r * .62, z - .02, z - .20), (r * .62, r * .10, z - .20, z - .50)):
        cyl("LAMP_crystal", (x, y), r1, b, a, 12, caps="", r1=r0)
    LIGHTS.append((x, y, z - .66, 38, (1, .80, .55), .3))


def desk():
    """Reception desk: ribbed timber, blue inset panels, half-round centre."""
    y0, y1, h = 3.45, 4.1, 1.06
    n = 12
    arc = [(.62 * math.cos(math.pi * i / n), y0 - .42 * math.sin(math.pi * i / n)) for i in range(n + 1)][::-1]
    body = [(-2.9, y1), (-2.9, y0)] + [(x, y) for x, y in arc] + [(2.9, y0), (2.9, y1)]
    prism("slats", body, .10, h - .06, .8, nz=3, caps="")
    prism("wood", [(x * 1.012, y - .02 if y < y1 else y) for x, y in body], 0, .12, 1.6, tint=(.8, .7, .62), caps="Z")
    top = [(-3.02, y1 + .06), (-3.02, y0 - .1)] + [(x * 1.16, y - .1) for x, y in arc] + [(3.02, y0 - .1), (3.02, y1 + .06)]
    prism("wood", top, h - .06, h, 1.6, tint=(1, .72, .6))
    for s in (-1, 1):
        for c in (1.22, 2.22):
            x = s * c
            box("wood", x - .30, x + .30, y0 - .03, y0, .22, .88, "xXyzZ", tint=(1, .85, .7), scale=1.6, seg=.5)
            box("paint", x - .22, x + .22, y0 - .036, y0 - .03, .30, .80, "y", tint=srgb("#2430c0"), seg=.3)
    box("gloss", -2.75, 2.75, y1 - .28, y1, h - .30, h - .28, "Z", tint=DARK)


# ---------------------------------------------------------------- house shell
def side_panels(z0f, z1, y0, y1, s, first=0.25, w=1.42, gap=.46, stag=.0):
    y = y0 + first
    prev = y0
    k = 0
    while y + w <= y1 + .01:
        a, b = y, y + w
        z0 = min(z0f(a), z0f(b))
        glow((s * WALL_X, prev), (0, 1), (-s, 0), a - prev, min(z0f(prev), z0f(a)), z1 + .05)
        slat_panel((s * WALL_X, a), (0, 1), (-s, 0), w, z0, z1 - stag * (k % 2))
        prev = b
        y = b + gap
        k += 1
    if y1 - prev > .05:
        glow((s * WALL_X, prev), (0, 1), (-s, 0), y1 - prev, min(z0f(prev), z0f(y1)), z1 + .05)


def floor_at(y, x=WALL_X):
    s = y - bow(x)
    if s < ROW0:
        return 0.
    return max(FLAT, tread(int((s - ROW0) / PITCH)))


def house():
    X = WALL_X
    wood = lambda q, u, v: (q[0] / 2.4, q[1] / 2.4)
    # rear cross aisle, treads, front cross aisle
    surf("wood", lambda u, v: (-X + 2 * X * u, HOUSE_Y0 + (ROW0 + bow(-X + 2 * X * u) - HOUSE_Y0) * v, 0), 30, 4, (0, 0, 1), wood)
    spans = [(-X, -AISLE, 13), (AISLE, X, 13)]
    for i in range(ROWS):
        z, s0, s1 = tread(i), ROW0 + PITCH * i, ROW0 + PITCH * (i + 1)
        for a, b, n in spans:
            surf("wood", lambda u, v: (a + (b - a) * u, s0 + (s1 - s0) * v + bow(a + (b - a) * u), z), n, 2, (0, 0, 1), wood)
        surf("paint", lambda u, v: (-AISLE + 2 * AISLE * u, s0 + (s1 - s0) * v + bow(-AISLE + 2 * AISLE * u), z), 3, 2, (0, 0, 1), tint=CREAM)
        surf("wood", lambda u, v: (-X + 2 * X * u, s0 + bow(-X + 2 * X * u), z + DROP * v), 24, 1, (0, 1, 0), lambda q, u, v: (q[0] / 2.4, q[2]), tint=(.62, .5, .42))
        surf("steel", lambda u, v: (-X + 2 * X * u, s0 - .035 + .037 * v + bow(-X + 2 * X * u), z + DROP + .003), 18, 1, (0, 0, 1), tint=srgb("#8a6a3a"))
        for a, b in ((-AISLE + .08, AISLE - .08), (-12.35, -10.9), (10.9, 12.35)):
            surf("LAMP_step", lambda u, v: (a + (b - a) * u, s0 + .006 + bow(a + (b - a) * u), z + DROP * (.52 + .30 * v)), 2, 1, (0, 1, 0))
    surf("wood", lambda u, v: (-X + 2 * X * u, ROW_END + (STAGE_S - ROW_END) * v + bow(-X + 2 * X * u), FLAT), 30, 4, (0, 0, 1), wood)

    # dark underlay, so hairline seams between the curved floor strips never show daylight
    for s0, z0, s1, z1 in ((HOUSE_Y0 - 1.6, -.03, ROW0, -.03), (ROW0, -.13, ROW_END, FLAT - .13), (ROW_END, FLAT - .03, STAGE_S + .4, FLAT - .03)):
        surf("paint", lambda u, v: (-X + 2 * X * u, s0 + (s1 - s0) * v + bow(-X + 2 * X * u), z0 + (z1 - z0) * v), 14, 2, (0, 0, 1), tint=DARK)
    # walls. Blue field with panels; the lower rear part sits under the balcony.
    for s in (-1, 1):
        surf("paint", lambda u, v: (s * X, HOUSE_Y0 + (PROS_Y - HOUSE_Y0) * u, -1.9 + (CEIL + 1.9) * v), 34, 12, (-s, 0, 0), tint=BLUE)
        soffit_y = BALC_S + bow(X)
        side_panels(lambda y: floor_at(y), 3.12, HOUSE_Y0, soffit_y - .2, s, first=.30)
        side_panels(lambda y: balc_at(y), 7.15, HOUSE_Y0, soffit_y - .4, s, first=.30)
        y_door = 26.9
        side_panels(lambda y: floor_at(y), 7.15, soffit_y + .05, y_door - .15, s, first=.42, w=1.62, stag=.35)
        # emergency exit by the stage
        a, b = sorted((s * X, s * (X - .06)))
        box("paint", a, b, y_door, y_door + 1.25, FLAT, FLAT + 2.2, "xXyYZ", tint=TEAL, seg=.8)
        for y0, y1, z0, z1 in ((y_door - .08, y_door, 0, 2.28), (y_door + 1.25, y_door + 1.33, 0, 2.28), (y_door, y_door + 1.25, 2.2, 2.28)):
            box("steel", *sorted((s * X, s * (X - .1))), y0, y1, FLAT + z0, FLAT + z1, tint=STEEL, seg=3)
        tube("steel", [(s * (X - .12), y_door + .15, FLAT + 1.0), (s * (X - .12), y_door + 1.1, FLAT + 1.0)], .018, 6, STEEL)
        exit_sign((s * X, y_door + .62, FLAT + 2.55), "-x" if s > 0 else "x")
        glow((s * X, y_door + 1.45), (0, 1), (-s, 0), .30, FLAT, 7.2)
        slat_panel((s * X, y_door + 1.8), (0, 1), (-s, 0), 1.9, min(FLAT, STAGE_Z), 7.15, d=.42)
        glow((s * X, y_door + 3.7), (0, 1), (-s, 0), .42, FLAT, 7.2)
        slat_panel((s * X, y_door + 4.12), (0, 1), (-s, 0), 1.9, FLAT, 6.8, d=PANEL_D)
        glow((s * X, y_door + 6.02), (0, 1), (-s, 0), PROS_Y - y_door - 6.02, FLAT, 7.2)
        # cove shelf along the wall top
        x0, x1 = sorted((s * X, s * (X - .85)))
        box("paint", x0, x1, HOUSE_Y0, PROS_Y, 7.75, 8.12, "zZ" + ("x" if s > 0 else "X"), tint=WHITE, seg=1.1)
        surf("LAMP_cove", lambda u, v: (s * (X - .55) + .05 * v, HOUSE_Y0 + (PROS_Y - HOUSE_Y0) * u, 8.14), 1, 1, (0, 0, 1))

    # rear wall
    surf("paint", lambda u, v: (-X + 2 * X * u, HOUSE_Y0, DOOR_H + (CEIL - DOOR_H) * v), 26, 8, (0, 1, 0), tint=BLUE)
    for a, b in ((-X, -DOOR1), (-DOOR0, DOOR0), (DOOR1, X)):
        surf("paint", lambda u, v: (a + (b - a) * u, HOUSE_Y0, DOOR_H * v), max(2, int(b - a)), 4, (0, 1, 0), tint=BLUE)
    n, w = 7, 1.45
    gap = (2 * DOOR0 - .24 - n * w) / (n + 1)
    x = -DOOR0 + .12
    for k in range(n + 1):
        glow((x, HOUSE_Y0), (1, 0), (0, 1), gap, 0, 3.2)
        if k < n:
            slat_panel((x + gap, HOUSE_Y0), (1, 0), (0, 1), w, 0, 3.12, cap=True)
        x += gap + w
    for s in (-1, 1):
        a = DOOR1 + .12 if s > 0 else -X
        slat_panel((s * (DOOR1 + .30) if s > 0 else -X + .55, HOUSE_Y0), (1, 0), (0, 1), X - DOOR1 - .85, 0, 3.12)
        glow((a, HOUSE_Y0), (1, 0), (0, 1), .18 if s > 0 else .55, 0, 3.2)
        glow((X - .55 if s > 0 else -DOOR1 - .30, HOUSE_Y0), (1, 0), (0, 1), .55 if s > 0 else .18, 0, 3.2)
        exit_sign((s * (DOOR0 + DOOR1) / 2, HOUSE_Y0, DOOR_H + .35), "y", "EXIT", "LAMP_green")
        # panels at balcony level, each side of the booth
        x = 3.3
        for k in range(5):
            xa, xb = sorted((s * x, s * (x + .42)))
            glow((xa, HOUSE_Y0), (1, 0), (0, 1), .42, 5.4, 7.2)
            slat_panel((min(s * (x + .42), s * (x + 1.82)), HOUSE_Y0), (1, 0), (0, 1), 1.40, 5.4, 7.15)
            x += 1.82
    box("paint", -X, X, HOUSE_Y0, HOUSE_Y0 + .85, 7.75, 8.12, "YzZ", tint=WHITE, seg=1.1)
    surf("LAMP_cove", lambda u, v: (-X + 2 * X * u, HOUSE_Y0 + .5 + .05 * v, 8.14), 1, 1, (0, 0, 1))


def balc_at(y, x=WALL_X):
    s = y - bow(x)
    return BALC_Z if s > 11.4 else BALC_Z + .36 * min(4, math.ceil((11.4 - s) / 1.0))


def balcony():
    X = WALL_X
    wood = lambda q, u, v: (q[0] / 2.4, q[1] / 2.4)
    # dark soffit with downlights
    surf("mesh", lambda u, v: (-X + 2 * X * u, HOUSE_Y0 + (BALC_S + bow(-X + 2 * X * u) - HOUSE_Y0) * v, 3.3), 24, 8, (0, 0, -1),
         lambda q, u, v: (q[0] / .5, q[1] / .5))
    for i in range(8):
        x = -10.5 + 3 * i
        downlight(x, 7.1, 3.3, 30)
        downlight(x, 10.6 + bow(x), 3.3, 30)
    # fascia: timber lip, blue LED tray raked back, timber lip
    ex = X
    def strip(mat, a, b, face, nu=40, nv=1, uv=None, tint=(1, 1, 1), x=ex):
        surf(mat, lambda u, v: (-x + 2 * x * u, a[0] + (b[0] - a[0]) * v + bow(-x + 2 * x * u), a[1] + (b[1] - a[1]) * v), nu, nv, face, uv, tint)
    W = lambda q, u, v: (q[0] / 1.6, (q[1] + q[2]) / 1.6)
    s = BALC_S
    lip = (1, .82, .68)
    strip("wood", (s - .02, 3.3), (s + .42, 3.36), (0, 0, -1), uv=W, tint=lip)
    strip("wood", (s + .42, 3.36), (s + .42, 3.56), (0, 1, 0), uv=W, tint=lip)
    strip("wood", (s + .42, 3.56), (s + .10, 3.60), (0, 0, 1), uv=W, tint=lip)
    strip("fascia", (s + .10, 3.60), (s + .02, 4.15), (0, 1, 0), nv=1, uv=lambda q, u, v: (u, .5 * v))
    strip("fascia", (s + .02, 4.15), (s + .16, 4.72), (0, 1, 0), nv=1, uv=lambda q, u, v: (u, .5 + .5 * v))
    strip("wood", (s + .16, 4.72), (s + .42, 4.76), (0, 0, -1), uv=W, tint=lip)
    strip("wood", (s + .42, 4.76), (s + .42, 4.94), (0, 1, 0), uv=W, tint=lip)
    strip("wood", (s + .42, 4.94), (s - .06, 4.94), (0, 0, 1), uv=W, tint=lip)
    strip("wood", (s - .06, 4.94), (s - .06, 4.0), (0, -1, 0), uv=W, tint=lip)
    strip("LAMP_blue", (s + .36, 3.585), (s + .30, 3.60), (0, 1, 1))
    # hexagonal timber cheeks where the tray meets the side walls
    for sg in (-1, 1):
        x0, y = sg * (X - PANEL_D - .02), BALC_S + bow(X)
        prof = [(y + .44, 3.34), (y + .44, 3.56), (y + .62, 4.14), (y + .44, 4.95), (y - .06, 4.95), (y - .06, 3.34)]
        V = [(x0, *q) for q in prof] + [(sg * X, *q) for q in prof]
        n = len(prof)
        inner = tuple(range(n)) if sg < 0 else tuple(reversed(range(n)))
        area = sum(prof[i][0] * prof[(i + 1) % n][1] - prof[(i + 1) % n][0] * prof[i][1] for i in range(n))
        if area < 0:
            inner = inner[::-1]
        add("wood", V[:n], [inner], [(q[0] / 1.6, q[1] / 1.6) for q in prof], lip)
        for i in range(n):
            a, b = prof[i], prof[(i + 1) % n]
            mid = Vector((0, (a[0] + b[0]) / 2 - y - .2, (a[1] + b[1]) / 2 - 4.15))
            surf("wood", lambda u, v: (x0 + (sg * X - x0) * v, a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), 1, 1, mid,
                 lambda q, u, v: (q[0] / 1.6, (q[1] + q[2]) / 1.6), lip)
    # handrail
    xs = [-12.4 + 24.8 * i / 24 for i in range(25)]
    tube("steel", [(x, s + .10 + bow(x), 5.22) for x in xs], .025, 8, STEEL)
    for x in xs[::2]:
        tube("steel", [(x, s + .10 + bow(x), 4.93), (x, s + .10 + bow(x), 5.21)], .010, 6, STEEL, caps=False)
    # walkway and five tiers
    surf("wood", lambda u, v: (-X + 2 * X * u, 11.4 + (s - .06 - 11.4) * v + bow(-X + 2 * X * u), BALC_Z), 24, 3, (0, 0, 1), wood)
    for i in range(1, 5):
        z, s0 = BALC_Z + .36 * i, 11.4 - i
        s00 = s0 if i < 4 else HOUSE_Y0 - 1.6
        surf("wood", lambda u, v: (-X + 2 * X * u, max(HOUSE_Y0, s00 + (s0 + 1 - s00) * v + bow(-X + 2 * X * u)), z), 20, 2, (0, 0, 1), wood)
        surf("wood", lambda u, v: (-X + 2 * X * u, s0 + 1 + bow(-X + 2 * X * u), z - .36 + .36 * v), 20, 1, (0, 1, 0), lambda q, u, v: (q[0] / 2.4, q[2]), tint=(.62, .5, .42))
        for a, b in ((-12.4, -10.75), (10.75, 12.4)):
            surf("LAMP_step", lambda u, v: (a + (b - a) * u, s0 + 1.012 + bow(a + (b - a) * u), z - .07 + .04 * v), 2, 1, (0, 1, 0))
    # control booth
    bx, y1 = 3.2, 8.9
    box("paint", -bx, bx, HOUSE_Y0, y1, 4.6, 7.8, "xXY", tint=PALE, seg=.7)
    box("paint", -bx - .3, bx + .3, HOUSE_Y0, y1 + .3, 7.75, 8.12, "xXYzZ", tint=WHITE, seg=.9)
    surf("LAMP_cove", lambda u, v: (-bx + 2 * bx * u, y1 - .05 + .05 * v, 8.14), 1, 1, (0, 0, 1))
    box("gloss", -1.35, 1.35, y1, y1 + .02, 5.95, 7.15, "Y", tint=srgb("#0b0d12"), seg=1)
    for a, b, c, d in ((-1.45, -1.35, 5.85, 7.25), (1.35, 1.45, 5.85, 7.25), (-1.35, 1.35, 7.15, 7.25), (-1.35, 1.35, 5.85, 5.95)):
        box("paint", a, b, y1, y1 + .05, c, d, "xXYzZ", tint=WHITE, seg=2)
    text("LAMP_red", "7:30", .34, .004, (0, y1 + .03, 7.02), "y", res=1)


def ellipse(k, th, cy=20.6, a=11.5, b=10.3):
    return a * k * math.cos(th), cy + b * k * math.sin(th)


def ceiling():
    X = WALL_X
    surf("mesh", lambda u, v: (-X + 2 * X * u, HOUSE_Y0 + (PROS_Y - HOUSE_Y0) * v, CEIL), 26, 26, (0, 0, -1), lambda q, u, v: (q[0] / .5, q[1] / .5))
    N = 72
    def ring(mat, k0, z0, k1, z1, face, nv=1, tint=(1, 1, 1)):
        surf(mat, lambda u, v: (*ellipse(k0 + (k1 - k0) * v, 2 * math.pi * u), z0 + (z1 - z0) * v), N, nv, face, tint=tint)
    out = lambda q: (q[0], q[1] - 20.6, 0)
    inn = lambda q: (-q[0], 20.6 - q[1], 0)
    dn, up = (0, 0, -1), (0, 0, 1)
    # outer cloud, inner cloud, raised white oval
    ring("paint", 1.0, 8.42, .76, 8.42, dn, 3, TAUPE)
    ring("paint", 1.0, 8.42, 1.0, 8.70, out, 1, WHITE)
    ring("paint", .76, 8.42, .76, 8.70, inn, 1, WHITE)
    ring("LAMP_cove", .99, 8.702, .975, 8.702, up)
    ring("LAMP_cove", .775, 8.702, .79, 8.702, up)
    ring("paint", .66, 8.24, .40, 8.24, dn, 3, TAUPE)
    ring("paint", .66, 8.24, .66, 8.52, out, 1, WHITE)
    ring("LAMP_cove", .65, 8.522, .635, 8.522, up)
    ring("paint", .40, 8.24, .40, 8.92, inn, 2, WHITE)
    ring("LAMP_cove", .399, 8.30, .399, 8.34, inn)
    ring("paint", .40, 8.92, .001, 8.92, dn, 4, WHITE)
    for i in range(24):
        downlight(*ellipse(.88, 2 * math.pi * (i + .5) / 24), 8.42, 95)
    for i in range(14):
        downlight(*ellipse(.53, 2 * math.pi * (i + .5) / 14), 8.24, 95)
    for x in (-10.2, -7.2, -4.6, 4.6, 7.2, 10.2):
        downlight(x, 8.2, CEIL, 60)
    # stick luminaires
    for cx, cy in ((0, 20.6), (-2.9, 19.9), (2.9, 21.3)):
        for i in range(6):
            a = random.uniform(0, math.pi)
            L = random.uniform(.55, .85)
            c = Vector((cx + random.uniform(-.3, .3), cy + random.uniform(-.3, .3), 7.72 + .07 * i))
            d = Vector((math.cos(a), math.sin(a), random.uniform(-.1, .1))) * L
            tube("LAMP_white", [c - d, c + d], .028, 6)
        tube("steel", [(cx, cy, 8.92), (cx, cy, 7.72)], .010, 6, STEEL)
        LIGHTS.append((cx, cy, 7.6, 90, (1, .97, .93), .5))
    # spot bars
    for cx, cy in ((-7.2, 25.6), (0, 26.6), (7.2, 25.6)):
        z = 7.55
        tube("gloss", [(cx - 1.15, cy, z), (cx + 1.15, cy, z)], .025, 6, DARK)
        for dx in (-.7, .7):
            tube("gloss", [(cx + dx, cy, z), (cx + dx, cy, 8.45)], .012, 6, DARK, caps=False)
        for k in range(5):
            c = Vector((cx - .95 + .475 * k, cy, z - .24))
            d = Vector((random.uniform(-.15, .15), .78, -.55)).normalized()
            tube("gloss", [c - d * .19, c - d * .15, c + d * .17], .095, 10, srgb("#1a1a1e"))
            tube("gloss", [c + Vector((0, 0, .1)), c + Vector((0, 0, .24))], .012, 4, DARK, caps=False)
            e = c + d * .173
            a = d.cross(Vector((0, 0, 1))).normalized()
            b = d.cross(a)
            V = [e + (a * math.cos(2 * math.pi * i / 10) + b * math.sin(2 * math.pi * i / 10)) * .075 for i in range(10)]
            nrm = (V[1] - V[0]).cross(V[2] - V[1])
            add("LAMP_white", V, [tuple(range(10)) if nrm.dot(d) > 0 else tuple(reversed(range(10)))], [(0, 0)] * 10)
    # air grilles
    for x, y in ((-6.2, 7.9), (6.2, 7.9)):
        box("paint", x - .45, x + .45, y - .45, y + .45, CEIL - .05, CEIL, "xXyYz", tint=GREY)
        box("gloss", x - .28, x + .28, y - .28, y + .28, CEIL - .055, CEIL - .05, "z", tint=DARK)


# ---------------------------------------------------------------- stage
STAIR_X0, STAIR_X1 = 10.55, 12.45       # side flights, in line with the side aisles


def stage():
    X = WALL_X
    z = STAGE_Z
    pl = lambda q, u, v: (q[0] / 2.4, q[1] / 2.4)
    lip = lambda x: STAGE_S + bow(x)
    # deck. The two front corners step down as stairs.
    a = STAIR_X0
    ytop = lip(a) + 1.9
    surf("stagewood", lambda u, v: (-a + 2 * a * u, lip(-a + 2 * a * u) + (ytop - lip(-a + 2 * a * u)) * v, z), 24, 4, (0, 0, 1), pl)
    surf("stagewood", lambda u, v: (-X + 2 * X * u, ytop + (BACK_Y - ytop) * v, z), 26, 9, (0, 0, 1), pl)
    W = lambda q, u, v: (q[0] / 1.6, q[2] / 1.6)
    surf("wood", lambda u, v: (-a + 2 * a * u, lip(-a + 2 * a * u), FLAT + .9 * v), 36, 3, (0, -1, 0), W, (.9, .74, .64))
    surf("wood", lambda u, v: (-a + 2 * a * u, lip(-a + 2 * a * u) - .05 + .16 * v, z + .012), 36, 1, (0, 0, 1), W, (.75, .55, .45))
    surf("wood", lambda u, v: (-a + 2 * a * u, lip(-a + 2 * a * u) - .05, z - .07 + .082 * v), 36, 1, (0, -1, 0), W, (.75, .55, .45))
    surf("LAMP_step", lambda u, v: (-a + 2 * a * u, lip(-a + 2 * a * u) - .012, z - .105 + .03 * v), 24, 1, (0, -1, 0))
    # footlight hoods
    for i in range(-9, 10):
        x = i * 1.05
        if abs(x) < 1.35:
            continue
        y = lip(x) + .03
        n = 8
        V = [(x + .21 * math.cos(math.pi * k / n), y, z + .012 + .15 * math.sin(math.pi * k / n)) for k in range(n + 1)]
        V += [(q[0], y + .09, q[2]) for q in V]
        F = [tuple(range(n + 1))[::-1], tuple(range(n + 1, 2 * n + 2))] + [(k, k + 1, k + n + 2, k + n + 1) for k in range(n)]
        add("wood", V, [f[::-1] for f in F], [(q[0] / 1.6, q[2] / 1.6) for q in V], (.9, .66, .54))

    def stairs(x0, x1, top_y, sides):
        n = 6
        for k in range(n - 1):                          # tread k, counted from the floor
            zt = FLAT + RISE * (k + 1)
            y0 = top_y - GOING * (n - 1 - k)
            box("stagewood", x0, x1, y0, y0 + GOING, zt, zt, "Z", scale=2.4, seg=.7)
            box("wood", x0, x1, y0, y0 + .01, zt - RISE, zt, "y", tint=(.8, .64, .55), scale=1.6, seg=.7)
            box("steel", x0, x1, y0 - .012, y0 + .035, zt - .004, zt + .004, "yZ", tint=srgb("#a8874c"), seg=1)
            box("LAMP_step", x0 + .06, x1 - .06, y0 - .004, y0, zt - .045, zt - .022, "y", seg=3)
            for s in sides:
                xs = x0 if s < 0 else x1
                surf("wood", lambda u, v: (xs, y0 + (top_y - y0) * u, zt - RISE + RISE * v), 2, 1, (s, 0, 0),
                     lambda q, u, v: (q[1] / 1.6, q[2] / 1.6), (.8, .64, .55))
        box("wood", x0, x1, top_y, top_y + .01, STAGE_Z - RISE, STAGE_Z, "y", tint=(.8, .64, .55), scale=1.6, seg=.7)

    stairs(-1.1, 1.1, STAGE_S, (-1, 1))
    for s in (-1, 1):
        x0, x1 = sorted((s * a, s * X))
        stairs(x0, x1, ytop, ())
        # closing wall between the flight and the deck
        surf("wood", lambda u, v: (s * a, lip(a) + (ytop - lip(a)) * u, FLAT + .9 * v), 3, 3, (s, 0, 0), lambda q, u, v: (q[1] / 1.6, q[2] / 1.6), (.8, .64, .55))
        surf("wood", lambda u, v: (x0 + (x1 - x0) * u, lip(a) - .15 + (ytop - 5 * GOING + .17 - lip(a)) * v, FLAT - .002), 2, 1, (0, 0, 1), lambda q, u, v: (q[0] / 2.4, q[1] / 2.4))

    # proscenium: slatted wings, blue reveals, timber header
    op = 9.3
    for s in (-1, 1):
        x0, x1 = sorted((s * op, s * X))
        surf("paint", lambda u, v: (x0 + (x1 - x0) * u, PROS_Y, z + (CEIL - z) * v), 4, 10, (0, -1, 0), tint=BLUE)
        slat_panel((min(s * (op + .28), s * (op + 2.98)), PROS_Y), (1, 0), (0, -1), 2.70, z, 7.15, d=.42)
        xa, xb = sorted((s * op, s * (op + .28)))
        glow((xa, PROS_Y), (1, 0), (0, -1), .28, z, 7.2)
        xa, xb = sorted((s * (op + 2.98), s * X))
        glow((xa, PROS_Y), (1, 0), (0, -1), xb - xa, z, 7.2)
        surf("wood", lambda u, v: (s * op, PROS_Y + .5 * u, z + (6.9 - z) * v), 1, 8, (-s, 0, 0), lambda q, u, v: (q[1] / 1.6, q[2] / 1.6), (.8, .62, .5))
        box("wood", *sorted((s * op, s * (op - .10))), PROS_Y - .08, PROS_Y + .02, z, 6.9, "xXyY", tint=(.8, .62, .5), scale=1.6, seg=1.2)
    surf("paint", lambda u, v: (-op + 2 * op * u, PROS_Y, 6.9 + (CEIL - 6.9) * v), 20, 4, (0, -1, 0), tint=BLUE)
    box("wood", -op, op, PROS_Y - .14, PROS_Y + .5, 6.72, 6.95, "yzZY", tint=(1, .82, .68), scale=1.6, seg=1.0)
    box("LAMP_blue", -op, op, PROS_Y - .10, PROS_Y - .06, 6.955, 6.975, "Z", seg=30)
    # stage house: dark walls and ceiling
    for s in (-1, 1):
        surf("paint", lambda u, v: (s * X, PROS_Y + (BACK_Y - PROS_Y) * u, z + (8 - z) * v), 6, 6, (-s, 0, 0), tint=tuple(c * .4 for c in CRIMSON))
        surf("paint", lambda u, v: (s * (op + (X - op) * u), PROS_Y + .5, z + (8 - z) * v), 2, 3, (0, 1, 0), tint=DARK)
    surf("mesh", lambda u, v: (-X + 2 * X * u, PROS_Y + .02 + (BACK_Y - PROS_Y) * v, 7.6), 14, 6, (0, 0, -1), lambda q, u, v: (q[0] / .5, q[1] / .5))
    surf("paint", lambda u, v: (-X + 2 * X * u, BACK_Y, z + (8 - z) * v), 10, 4, (0, -1, 0), tint=DARK)

    def drape(x0, x1, y, z0, z1, pleat, amp, tint, nz=5):
        n = max(8, int((x1 - x0) / pleat * 6))
        ph = random.random() * 6
        def f(u, v):
            x = x0 + (x1 - x0) * u
            t = 2 * math.pi * x / pleat
            sw = amp * (1.12 - .35 * v)
            return (x + .3 * sw * math.sin(2 * t), y + sw * math.sin(t + .6 * math.sin(x * 1.7 + ph)), z0 + (z1 - z0) * v)
        surf("velvet", f, n, nz, (0, -1, 0), tint=tint)
    drape(-10.6, 10.6, BACK_Y - .75, z + .02, 7.6, .42, .075, CRIMSON)
    drape(-op, op, PROS_Y + .32, 6.15, 6.8, .36, .05, CRIMSON, 2)
    for y in (PROS_Y + 1.7, PROS_Y + 4.1):
        for s in (-1, 1):
            drape(*sorted((s * 8.3, s * 10.9)), y, z + .02, 7.6, .42, .07, CRIMSON, 4)
        drape(-op, op, y - .06, 6.5, 7.6, .42, .05, CRIMSON, 1)
    # centre feature: slatted panel with blue reveals and a plain gold disc
    yb = BACK_Y - 1.1
    for x0, w in ((-3.35, 1.9), (-1.15, 2.3), (1.45, 1.9)):
        slat_panel((x0, yb), (1, 0), (0, -1), w, z, 5.2 if w > 2 else 4.6, d=.22, ch=.16)
    for x0, w in ((-3.55, .2), (-1.45, .3), (1.15, .3), (3.35, .2)):
        glow((x0, yb - .02), (1, 0), (0, -1), w, z, 4.6)
    disc_wall("steel", (0, yb - .22, 3.1), .78, -1)

    lectern(3.3, lip(3.3) + 1.05)
    for x, t in ((-7.7, 0), (7.0, 1), (8.35, 1)):
        flag(x, lip(x) + 1.15, .0 if t == 0 else .5, 1 if x < 0 else -1)
    for x in (-6, -3, 0, 3, 6):
        LIGHTS.append((x, PROS_Y + 2.9, 6.3, 105, (1, .93, .84), .3))
    for x in (-6.5, 0, 6.5):
        LIGHTS.append((x, PROS_Y + .9, 6.0, 75, (1, .93, .84), .3))


def lectern(x, y):
    z = STAGE_Z
    prism("wood", [(x - .36, y - .24), (x + .36, y - .24), (x + .36, y + .24), (x - .36, y + .24)], z, z + .10, 1.6, (.8, .6, .5), caps="Z")
    prism("wood", [(x - .29, y - .18), (x + .29, y - .18), (x + .29, y + .18), (x - .29, y + .18)], z + .10, z + 1.02, 1.6, (1, .78, .64), nz=2, caps="")
    box("paint", x - .19, x + .19, y - .188, y - .18, z + .24, z + .86, "y", tint=srgb("#2430c0"), seg=.3)
    V = [(x - .38, y - .27, z + 1.02), (x + .38, y - .27, z + 1.02), (x + .38, y + .27, z + 1.02), (x - .38, y + .27, z + 1.02),
         (x - .38, y - .27, z + 1.24), (x + .38, y - .27, z + 1.24), (x + .38, y + .27, z + 1.10), (x - .38, y + .27, z + 1.10)]
    for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
        add("wood", [V[i] for i in f], [(0, 1, 2, 3)], [(V[i][0] / 1.6, (V[i][1] + V[i][2]) / 1.6) for i in f], (.95, .68, .55))
    tube("gloss", [(x + .12, y - .10, z + 1.18), (x + .12, y - .02, z + 1.42), (x + .10, y + .12, z + 1.50)], .008, 6, DARK)


def flag(x, y, u0, d):
    z = STAGE_Z
    oct_ = lambda r: [(x + r * math.cos(math.pi / 8 + math.pi / 4 * i), y + r * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)]
    for i in range(8):                                   # tapered octagonal plinth with white-blue insets
        lo, hi = oct_(.34), oct_(.22)
        a, b, c, e = lo[i], lo[(i + 1) % 8], hi[(i + 1) % 8], hi[i]
        q = [Vector((*a, z + .06)), Vector((*b, z + .06)), Vector((*c, z + .62)), Vector((*e, z + .62))]
        add("wood", q, [(0, 1, 2, 3)], [(0, 0), (.16, 0), (.13, .35), (.03, .35)], (1, .66, .5))
        n = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
        for k, col, off in ((.62, WHITE, .004), (.42, srgb("#2430a0"), .008)):
            m = sum(q, Vector()) / 4
            add("paint", [m + (p - m) * k + n * off for p in q], [(0, 1, 2, 3)], [(0, 0)] * 4, col)
    prism("wood", oct_(.38), z, z + .07, 1.6, (.85, .55, .42), caps="Z")
    prism("wood", oct_(.25), z + .62, z + .68, 1.6, (.85, .55, .42))
    top = z + 3.1
    tube("wood", [(x, y, z + .68), (x, y, top)], .020, 8, (.8, .5, .38))
    cyl("steel", (x, y), .035, top, top + .10, 8, GOLD, r1=.004, caps="z")
    def f(u, v):                                         # limp cloth: slides down and folds towards the pole
        w = .44 * u ** .75
        return (x + d * (.02 + w + .035 * math.sin(7 * u + 5 * v) * u), y - .03 - .11 * u * math.sin(11 * u + 1.5 * v) - .05 * u * v,
                top - .06 - 1.02 * v * (1 - .12 * u) - 1.12 * u ** 1.25)
    surf("flags", f, 20, 8, (0, -1, 0), lambda q, u, v: (u0 + .01 + .48 * u, .995 - .99 * v))


# ---------------------------------------------------------------- seats
UV_BLACK, UV_CLOTH = (.86, .37), (.62, .37)


def seat(p, x, y, ang, hi, left_end, right_end):
    """One tip-up seat facing +y; the seat pan is folded. Origin on the floor below the backrest top."""
    ca, sa = math.cos(ang), math.sin(ang)
    X = lambda a, b, c: (x + a * ca - b * sa, y + a * sa + b * ca, c)

    def patch(P, nu, uvs):
        nv = len(P) // (nu + 1) - 1
        w = nu + 1
        add(p, [X(*q) for q in P], [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(nv) for i in range(nu)], uvs)

    def slab(x0, x1, prof, uv, sides=True, skip=()):
        """Extrude a (y,z) profile, clockwise seen from +x, across x."""
        n = len(prof)
        for i in range(n):
            if i in skip:
                continue
            a, b = prof[i], prof[(i + 1) % n]
            add(p, [X(x0, *a), X(x1, *a), X(x1, *b), X(x0, *b)], [(3, 2, 1, 0)], [uv] * 4)
        if sides:
            add(p, [X(x1, *q) for q in prof], [tuple(range(n))[::-1]], [uv] * n)
            add(p, [X(x0, *q) for q in prof], [tuple(range(n))], [uv] * n)

    # backrest
    rows = [(.43, .205, .000), (.52, .225, .012), (.66, .235, .010), (.88, .238, .004), (1.00, .228, .0), (1.045, .195, -.018)] if hi else \
           [(.43, .205, .000), (.62, .234, .012), (.92, .238, .002), (1.01, .225, .0), (1.045, .195, -.016)]
    T = [(-1, -.028), (-.93, .012), (-.74, .030), (-.45, .004), (0, -.004), (.45, .004), (.74, .030), (.93, .012), (1, -.028)] if hi else \
        [(-1, -.028), (-.9, .014), (-.7, .028), (0, -.004), (.7, .028), (.9, .014), (1, -.028)]
    fy = lambda z, b: .215 - (z - .43) * .27 + b
    P, U = [], []
    for z, hw, b in rows:
        for t, o in T:
            P.append((-t * hw, fy(z, b) + o * (1 if z < .95 else .6), z))
            U.append((.004 + (.5 - t * .5 * 1) * .492, .254 + .742 * (z - .43) / .615))
    patch(P, len(T) - 1, U)
    e0 = lambda z, b: fy(z, b) + T[0][1] * (1 if z < .95 else .6)
    for sg in (1, -1):                                   # cloth border wrapping round to the back
        P = []
        for z, hw, b in rows:
            th = .075 if z < 1.03 else .05
            q = [(sg * hw, e0(z, b), z), (sg * hw * .97, fy(z, 0) - th, z), (sg * hw * .80, fy(z, 0) - th - .012, z)]
            P += q[::-1] if sg > 0 else q
        patch(P, 2, [UV_CLOTH] * len(P))
    P = []
    for z, hw, b in rows:
        th = .087 if z < 1.03 else .062
        P += [(-hw * .80, fy(z, 0) - th, z), (hw * .80, fy(z, 0) - th, z)]
    patch(P, 1, [UV_BLACK] * len(P))
    z, hw, b = rows[-1]
    n = len(T)
    top = [(-t * hw, fy(z, b) + o * .6, z) for t, o in T] + [(-hw * .97, fy(z, 0) - .05, z), (-hw * .8, fy(z, 0) - .062, z), (hw * .8, fy(z, 0) - .062, z), (hw * .97, fy(z, 0) - .05, z)]
    add(p, [X(*q) for q in top], [tuple(range(len(top)))], [UV_BLACK] * len(top))

    # folded seat pan: perforated shell to the front, cloth cushion behind it
    w = .232
    if hi:
        P, U = [], []
        for v, (yy, zz) in enumerate(((.300, .17), (.345, .22), (.405, .36), (.430, .49), (.405, .54))):
            for u in range(6):
                t = u / 5
                bulge = .018 * math.sin(math.pi * t)
                P.append((w - 2 * w * t, yy + bulge, zz + bulge * .8))
                U.append((.505 + .49 * t, .505 + .49 * v / 4))
        patch(P, 5, U)
    else:
        add(p, [X(w, .30, .17), X(-w, .30, .17), X(-w, .425, .50), X(w, .425, .50)], [(0, 1, 2, 3)], [(.505, .505), (.995, .505), (.995, .97), (.505, .97)])
        add(p, [X(w, .425, .50), X(-w, .425, .50), X(-w, .40, .54), X(w, .40, .54)], [(0, 1, 2, 3)], [UV_BLACK] * 4)
    add(p, [X(w, .405, .54), X(-w, .405, .54), X(-w, .335, .585), X(w, .335, .585), X(-w, .23, .50), X(w, .23, .50)],
        [(0, 1, 2, 3), (3, 2, 4, 5)], [(.02, .10), (.48, .10), (.48, .17), (.02, .17), (.48, .24), (.02, .24)])
    side = [(.30, .17), (.425, .50), (.405, .54), (.335, .585), (.23, .50), (.20, .22)]
    add(p, [X(w, *q) for q in side], [tuple(range(6))], [UV_BLACK] * 6)
    add(p, [X(-w, *q) for q in side], [tuple(range(6))[::-1]], [UV_BLACK] * 6)

    # shared arms: one on +x, an extra one closes the row on -x
    arms = [(SEAT_W / 2, right_end)] + ([(-SEAT_W / 2, True)] if left_end else [])
    for ax, end in arms:
        if hi and end:
            pad = [(.05, .600), (.05, .650), (.46, .660), (.515, .640), (.520, .605), (.46, .590)]
            slab(ax - .038, ax + .038, pad, UV_BLACK)
            cheek = [(.10, .07), (.07, .60), (.42, .60), (.44, .34), (.40, .16), (.34, .08)]
            slab(ax - .036, ax + .036, cheek, UV_CLOTH, skip=(1,))
            slab(ax - .045, ax + .045, [(.06, 0), (.06, .035), (.36, .07), (.46, .03), (.46, 0)], UV_BLACK, skip=(4,))
        else:
            slab(ax - .034, ax + .034, [(.06, .60), (.06, .648), (.47, .655), (.50, .60)], UV_BLACK)
            add(p, [X(ax + .02, .10, 0), X(ax + .02, .38, 0), X(ax + .02, .42, .60), X(ax + .02, .08, .60)], [(0, 1, 2, 3)], [UV_CLOTH if end else UV_BLACK] * 4)
            add(p, [X(ax - .02, .10, 0), X(ax - .02, .38, 0), X(ax - .02, .42, .60), X(ax - .02, .08, .60)], [(3, 2, 1, 0)], [UV_CLOTH if end else UV_BLACK] * 4)
            add(p, [X(ax + .02, .38, 0), X(ax - .02, .38, 0), X(ax - .02, .42, .60), X(ax + .02, .42, .60)], [(0, 1, 2, 3)], [UV_BLACK] * 4)


def seat_block(first, count, hi_ends):
    p = Part()
    for i in range(count):
        x = AISLE + SEAT_W * (first + i + .5)
        ends = i < hi_ends[0] or i >= count - hi_ends[1]
        seat(p, x, bow(x), math.atan(x / 52), ends, i == 0, i == count - 1)
    return p


def mirrored(p):
    q = Part()
    q.v = [(-a, b, c) for a, b, c in p.v]
    q.f = [f[::-1] for f in p.f]
    q.uv, q.t = list(p.uv), list(p.t)
    return q


def seats():
    full = seat_block(0, 16, (2, 1))
    back = seat_block(4, 12, (1, 1))
    out = []
    for nm, p in (("full", full), ("short", back)):
        for side, q in (("R", p), ("L", mirrored(p))):
            out.append((nm, side, to_object(f"seats_{nm}_{side}_0", q, "seat", 42)))
    inst = {(n, s): o for n, s, o in out}
    place = {"full": [], "short": []}
    for i in range(ROWS):
        place["full"].append((ROW0 + PITCH * i + .12, tread(i)))
    for i in range(3):
        place["full"].append((11.4 - i + .10, BALC_Z + .36 * i))
    for i in range(3, 5):
        place["short"].append((11.4 - i + .10, BALC_Z + .36 * i))
    sample = {"full": 9, "short": 0}                    # the row whose light is baked and shared
    for (nm, side), o in inst.items():
        order = place[nm][sample[nm]:] + place[nm][:sample[nm]]
        o.location = (0, *order[0])
        for k, loc in enumerate(order[1:], 1):
            c = bpy.data.objects.new(f"seats_{nm}_{side}_{k}", o.data)
            c.location = (0, *loc)
            bpy.context.scene.collection.objects.link(c)
    return inst


# ---------------------------------------------------------------- collision
def collision():
    m = bpy.data.materials.new("COL")
    m.use_nodes = True
    objs = []

    def solid(name, verts, faces):
        me = bpy.data.meshes.new("COL_" + name)
        me.from_pydata(verts, [], faces)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        o = bpy.data.objects.new("COL_" + name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)

    def cbox(name, x0, x1, y0, y1, z0, z1):
        solid(name, [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))],
              [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

    def slab(name, xs, prof, z0):
        """Solid whose top follows prof = [(s, z)] on the bowed rows, flat bottom at z0."""
        n, k = len(xs), len(prof)
        V = [(x, max(s + bow(x) * (b if len(t) else 1), 0), z) for x in xs for s, z, *t in prof for b in (t[0] if t else 1,)]
        V += [(q[0], q[1], z0) for q in V]
        N = n * k
        g = lambda i, j, o=0: i * k + j + o
        F = []
        for i in range(n - 1):
            for j in range(k - 1):
                F.append((g(i, j), g(i + 1, j), g(i + 1, j + 1), g(i, j + 1)))
                F.append((g(i, j, N), g(i, j + 1, N), g(i + 1, j + 1, N), g(i + 1, j, N)))
            F.append((g(i, 0), g(i, 0, N), g(i + 1, 0, N), g(i + 1, 0)))
            F.append((g(i, k - 1), g(i + 1, k - 1), g(i + 1, k - 1, N), g(i, k - 1, N)))
        for i in (0, n - 1):
            for j in range(k - 1):
                F.append((g(i, j), g(i, j + 1), g(i, j + 1, N), g(i, j, N)))
        solid(name, V, F)

    xs = [-12.9 + 25.8 * i / 12 for i in range(13)]
    cbox("foyer_floor", -9.9, 9.9, 0, 5.9, -.4, 0)
    r0 = ROW0 - PITCH / 2
    slab("house_floor", xs, [(5.8, 0, 0), (r0, 0), (r0 + PITCH * ROWS, FLAT), (STAGE_S + .6, FLAT)], -2.6)
    a = STAIR_X0
    ytop = STAGE_S + bow(a) + 1.9
    sx = [-a + 2 * a * i / 10 for i in range(11)]
    slab("stage", sx, [(STAGE_S, STAGE_Z), (ytop, STAGE_Z, 0), (BACK_Y, STAGE_Z, 0)], -2.6)
    run = 6 * GOING
    wedge = lambda nm, x0, x1, y1: solid(nm, [(x0, y1 - run, FLAT), (x1, y1 - run, FLAT), (x1, y1, STAGE_Z), (x0, y1, STAGE_Z), (x0, y1, FLAT - .5), (x1, y1, FLAT - .5), (x0, y1 - run, FLAT - .5), (x1, y1 - run, FLAT - .5)],
                                         [(0, 1, 2, 3), (3, 2, 5, 4), (6, 7, 1, 0), (0, 3, 4, 6), (1, 7, 5, 2), (4, 5, 7, 6)])
    wedge("stairs_centre", -1.1, 1.1, STAGE_S + .001)
    for s, t in ((-1, "L"), (1, "R")):
        x0, x1 = sorted((s * a, s * 12.95))
        wedge(f"stairs_{t}", x0, x1, ytop)
        cbox(f"stage_wing_{t}", x0, x1, ytop, PROS_Y + .4, -2.6, STAGE_Z)
        # one closed boundary
        x0, x1 = sorted((s * (WALL_X - PANEL_D - .02), s * 13.45))
        cbox(f"wall_{t}", x0, x1, 5.3, PROS_Y + .4, -2.8, 9.4)
        x0, x1 = sorted((s * 8.15, s * 13.45))
        cbox(f"wing_{t}", x0, x1, PROS_Y + 1.4, BACK_Y + .3, -2.8, 7.6)
        x0, x1 = sorted((s * (9.3 - .1), s * 13.45))
        cbox(f"proscenium_{t}", x0, x1, PROS_Y - .46, PROS_Y + 1.5, -2.8, 9.4)
        x0, x1 = sorted((s * 9.5, s * 10.4))
        cbox(f"foyer_wall_{t}", x0, x1, .02, 5.7, -.4, 3.9)
        x0, x1 = sorted((s * 1.8, s * 10.4))
        cbox(f"front_{t}", x0, x1, .0, .27, -.4, 3.9)
        x0, x1 = sorted((s * DOOR1, s * 13.45))
        cbox(f"rear_wall_{t}", x0, x1, 5.1, 6.18, -.4, 3.9)
        x0, x1 = sorted((s * DOOR0, s * DOOR1))
        cbox(f"door_header_{t}", x0, x1, 5.1, 6.18, DOOR_H, 3.9)
        x0, x1 = sorted((s * 1.64, s * 1.79))
        cbox(f"entrance_leaf_{t}", x0, x1, .2, 2.0, 0, 2.6)
        # seats: one solid per block, rows are too tight to enter
        b0, b1 = AISLE - .03, AISLE + SEAT_W * SEATS + .04
        bx = [s * (b0 + (b1 - b0) * i / 6) for i in range(7)]
        if s < 0:
            bx.reverse()
        slab(f"seats_{t}", bx, [(ROW0 + .02, 1.0), (ROW0 + .5, .95), (ROW_END - .9, FLAT + 1.05), (ROW_END - .44, FLAT + .9)], -2.2)
        cbox(f"flag_{t}", *((-8.05, -7.35) if s < 0 else (6.65, 8.7)), STAGE_S + bow(7.7) + .8, STAGE_S + bow(7.7) + 1.5, STAGE_Z - .2, STAGE_Z + 1.0)
    cbox("front_header", -1.8, 1.8, 0, .27, 2.6, 3.9)
    cbox("rear_wall_C", -DOOR0, DOOR0, 5.05, 6.18, -.4, 3.9)
    cbox("foyer_ceiling", -10.4, 10.4, 0, 6.1, 3.5, 3.95)
    cbox("house_rear_upper", -13.45, 13.45, 5.3, 6.0, 3.4, 9.4)
    slab("balcony", xs, [(5.85, 4.9, 0), (BALC_S + .42, 4.95)], 3.3)
    cbox("house_ceiling", -13.45, 13.45, 5.5, PROS_Y + .5, 8.95, 9.45)
    cbox("proscenium_header", -9.4, 9.4, PROS_Y - .15, PROS_Y + .5, 6.72, 9.4)
    cbox("stage_ceiling", -13.45, 13.45, PROS_Y + .3, BACK_Y + .4, 7.55, 8.1)
    cbox("stage_back", -13.45, 13.45, BACK_Y - 1.4, BACK_Y + .4, -2.8, 7.6)
    cbox("desk", -3.0, 3.0, 3.35, 4.15, 0, 1.06)
    cbox("desk_round", -.62, .62, 2.98, 3.4, 0, 1.06)
    cbox("lectern", 2.92, 3.68, STAGE_S + bow(3.3) + .78, STAGE_S + bow(3.3) + 1.32, STAGE_Z - .2, STAGE_Z + 1.24)
    return objs


# ---------------------------------------------------------------- light bake
def bake(objs, spp):
    """Path-trace irradiance at every vertex.

    Each vertex gets a 3 mm probe triangle floating just off the surface, nudged towards its own
    faces so corners never sample from inside the neighbouring wall. Probes own one texel each.
    """
    scene = bpy.context.scene
    info = []
    co, no = [], []
    for o in objs:
        me = o.data
        n = len(me.vertices)
        V = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        cs = np.zeros((n, 3)); ns = np.zeros((n, 3)); k = np.zeros(n)
        for f in me.polygons:
            for i in f.vertices:
                cs[i] += f.center; ns[i] += np.array(f.normal) * f.area ** .5; k[i] += 1
        cs /= np.maximum(k, 1)[:, None]
        ns /= np.linalg.norm(ns, axis=1)[:, None] + 1e-9
        d = cs - V
        L = np.linalg.norm(d, axis=1)[:, None] + 1e-9
        P = V + d / L * np.minimum(.05, .35 * L) + ns * .008 + np.array(o.location)
        info.append((o, len(co), n))
        co.extend(P); no.extend(ns)
    co, no = np.array(co), np.array(no)
    N = len(co)
    size = int(math.ceil(math.sqrt(N)))
    ref = np.where(np.abs(no[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]])
    a = np.cross(ref, no); a /= np.linalg.norm(a, axis=1)[:, None]
    b = np.cross(no, a)
    e = .003
    tri = np.stack([co - a * e - b * e, co + a * e - b * e, co + b * e], 1).reshape(-1, 3)
    me = bpy.data.meshes.new("probe")
    me.from_pydata(tri.tolist(), [], np.arange(3 * N).reshape(-1, 3).tolist())
    uv = me.uv_layers.new(name="UVMap")
    ix = np.arange(N)
    cx, cy = ix % size + .5, ix // size + .5
    q = np.stack([np.c_[cx - .45, cy - .45], np.c_[cx + .45, cy - .45], np.c_[cx, cy + .45]], 1).reshape(-1, 2) / size
    uv.data.foreach_set("uv", q.astype(np.float32).ravel())
    m = bpy.data.materials.new("probe"); m.use_nodes = True
    im = bpy.data.images.new("probe", size, size, float_buffer=True)
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im
    m.node_tree.nodes.active = t
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = (1, 1, 1, 1)
    bs.inputs["Roughness"].default_value = 1
    me.materials.append(m)
    pr = bpy.data.objects.new("probe", me)
    scene.collection.objects.link(pr)
    for at in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow"):
        setattr(pr, at, False)
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device, c.samples, c.use_denoising, c.max_bounces, c.diffuse_bounces = "CPU", spp, False, 6, 6
    c.use_light_tree = True
    c.sample_clamp_indirect = 8
    bpy.context.view_layer.update()
    for o in [q for q in bpy.context.view_layer.objects if q]:
        o.select_set(False)
    pr.select_set(True)
    bpy.context.view_layer.objects.active = pr
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0, use_clear=True)
    px = np.empty(size * size * 4, np.float32)
    im.pixels.foreach_get(px)
    E = px.reshape(-1, 4)[:N, :3]
    bpy.data.objects.remove(pr)
    return info, E


def apply_bake(info, E):
    lum = E @ np.array([.2126, .7152, .0722])
    print("irradiance percentiles", np.percentile(lum, [1, 5, 25, 50, 75, 95, 99]).round(3))
    np.savez(os.path.join(TMP, "bake.npz"), E=E)
    for o, i, n in info:
        e = np.maximum(E[i:i + n], 0)
        ed = np.empty(len(o.data.edges) * 2, np.int32)
        o.data.edges.foreach_get("vertices", ed)
        ed = ed.reshape(-1, 2)
        deg = np.maximum(np.bincount(ed.ravel(), minlength=n), 1)[:, None]
        for _ in range({"hall_paint": 3, "hall_mesh": 2, "hall_velvet": 2}.get(o.name, 1)):   # denoise along the surface
            m = np.zeros_like(e)
            np.add.at(m, ed[:, 0], e[ed[:, 1]])
            np.add.at(m, ed[:, 1], e[ed[:, 0]])
            e = .55 * e + .45 * m / deg
        l = (e @ np.array([.2126, .7152, .0722]))[:, None] + 1e-6
        # soft shoulder on brightness, mild desaturation: real-time lights add the rest
        v = (l / EREF) ** .72
        v = v / (1 + (v / 1.6) ** 2) ** .5
        hue = e / l
        hue = 1 + (hue - 1) * {"hall_paint": .28, "hall_travertine": .95}.get(o.name, .5)
        c = np.clip(hue * np.maximum(v, .035), 0, 1)
        t = np.empty(n * 4, np.float32)
        o.data.attributes["Tint"].data.foreach_get("color", t)
        t = t.reshape(-1, 4)
        t[:, :3] *= c
        o.data.attributes["Col"].data.foreach_set("color", t.astype(np.float32).ravel())
        o.data.update()


EREF = 1.0


# ---------------------------------------------------------------- main
def main():
    T = {}
    T["slats"] = save_img("hall_slats", tex_slats(1024))
    T["wood"] = save_img("hall_wood", tex_planks(1024, 16, 2, S("#5f2f14"), S("#a9602e"), S("#8a7a70")))
    T["stage"] = save_img("hall_stage", tex_planks(1024, 16, 2, S("#352b23"), S("#75675a"), S("#8a7a70"), .17, .26))
    T["trav"] = save_img("hall_travertine", tex_travertine(1024))
    T["marble"] = save_img("hall_marble", tex_marble(1024))
    T["seat"] = save_img("hall_seat", tex_seat(1024))
    T["mesh"] = save_img("hall_mesh", tex_mesh(128))
    T["glow"] = save_img("hall_glow", tex_glow(128))
    g = np.linspace(1, 0, 128)[:, None] * np.ones((1, 16))   # top row = v 1
    fas = mix(S("#4a3cff"), S("#0d0a78"), np.clip(1.15 * g ** .7, 0, 1))
    T["fascia"] = save_img("hall_fascia", fas)
    T["flags"] = save_img("hall_flags", tex_flags(512))

    material("slats", img=T["slats"], rough=.52)
    material("wood", img=T["wood"], rough=.45)
    material("stagewood", img=T["stage"], rough=.5)
    material("travertine", img=T["trav"], rough=.27)
    material("marble", img=T["marble"], rough=.24)
    material("seat", img=T["seat"], rough=.62)
    material("mesh", img=T["mesh"], rough=.8)
    material("paint", rough=.7)
    material("velvet", rough=.9, double=True)
    material("gloss", rough=.22)
    material("steel", rough=.38, metal=1.)
    material("crystal", color=(.95, .93, .9), rough=.05, metal=.6)
    material("flags", img=T["flags"], rough=.8, double=True)
    blk = srgb("#05051a")
    material("glow", color=blk, eimg=T["glow"], emit=(1, 1, 1), estr=1.0, bake_emit=5)
    material("fascia", color=blk, eimg=T["fascia"], emit=(1, 1, 1), estr=1.0, bake_emit=4)
    material("GLASS_entrance", color=(.45, .55, .58), rough=.05, alpha=.10, double=True)
    lamp = lambda n, c, s, b: material(n, color=tuple(min(1, x) for x in c), rough=.5, emit=c, estr=s, bake_emit=b)
    lamp("LAMP_white", (1, .96, .9), 1.6, 4)
    lamp("LAMP_cove", (.80, .82, 1), 1.0, 9)
    lamp("LAMP_step", (1, .72, .45), 1.0, 5)
    lamp("LAMP_blue", srgb("#4632ff"), 1.1, 14)
    lamp("LAMP_green", srgb("#0a9a44"), 0.55, 2)
    lamp("LAMP_red", srgb("#d01818"), 0.55, 2)
    lamp("LAMP_crystal", (1, .78, .48), 0.9, 3)

    foyer()
    house()
    balcony()
    ceiling()
    stage()
    objs = [to_object(k if k.split("_")[0] in ("LAMP", "GLASS") else "hall_" + k, p, k) for k, p in PARTS.items()]
    inst = seats()
    cols = collision()

    tri = lambda o: sum(len(f.vertices) - 2 for f in o.data.polygons)
    for o in sorted(objs, key=tri, reverse=True):
        print(f"{o.name:18} {tri(o):7} tris {len(o.data.vertices):7} verts")
    print("seat rows", {k: tri(o) for k, o in inst.items()})
    vis = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("COL_")]
    print("TOTAL visible tris", sum(map(tri, vis)), "col", sum(map(tri, cols)))

    for x, y, z, w, col, sz in LIGHTS:
        l = bpy.data.lights.new("L", "AREA")
        l.shape, l.size, l.energy, l.color = "DISK", sz, w, col
        o = bpy.data.objects.new("L", l)
        o.location = (x, y, z)
        o.visible_camera = o.visible_glossy = False
        bpy.context.scene.collection.objects.link(o)
    for o in cols:
        o.hide_render = True
    wd = bpy.data.worlds.new("w"); bpy.context.scene.world = wd
    wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)

    if A.still:
        tint_nodes(True)
        return still()
    if not A.no_bake:
        tint_nodes(True)
        targets = [o for o in objs if not o.name.startswith(("LAMP", "GLASS", "hall_glow", "hall_fascia"))]
        targets += [inst["full", "R"], inst["short", "R"]]
        info, E = bake(targets, A.spp)
        apply_bake(info, E)
        for nm in ("full", "short"):
            a, b = inst[nm, "R"].data, inst[nm, "L"].data
            buf = np.empty(len(a.vertices) * 4, np.float32)
            a.attributes["Col"].data.foreach_get("color", buf)
            b.attributes["Col"].data.foreach_set("color", buf)
        if A.render:
            render()
        tint_nodes(False)

    for o in bpy.context.scene.objects:
        o.hide_render = False
    for me in bpy.data.meshes:
        if "Tint" in me.attributes:
            me.attributes.remove(me.attributes["Tint"])
            me.color_attributes.active_color_name = "Col"
            me.color_attributes.render_color_index = 0
    # emissive and glass surfaces need no vertex colour
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(("LAMP", "GLASS", "hall_glow", "hall_fascia")):
            o.data.attributes.remove(o.data.attributes["Col"])
    if A.blend:
        bpy.ops.wm.save_as_mainfile(filepath=A.blend)
    os.makedirs(os.path.dirname(A.out), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=A.out, export_format="GLB", export_yup=True, export_apply=False,
                              export_image_format="JPEG", export_image_quality=86, export_vertex_color="ACTIVE",
                              export_all_vertex_colors=False, export_active_vertex_color_when_no_material=False,
                              export_lights=False, export_cameras=False, export_animations=False, export_extras=False,
                              export_tangents=False)
    print("GLB MB", os.path.getsize(A.out) / 1e6)
    write_json()


VIEWS = {   # three.js space: position, target, vertical fov
    "foyer": ((2.6, 1.65, -.7), (-1.2, 1.55, -5.2), 62),
    "rear": ((0, 1.7, -7.0), (0, .3, -30), 60),
    "aisle": ((0, .75, -17.5), (0, .5, -34), 60),
    "stage": ((0, .8, -34.6), (0, 1.9, -10), 64),
}


def render():
    sc = bpy.context.scene
    sc.cycles.samples, sc.cycles.use_denoising = 48, True
    sc.render.resolution_x, sc.render.resolution_y = 1200, 700
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = -.3
    sc.render.image_settings.file_format = "JPEG"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for n, (p, t, fov) in VIEWS.items():
        p, t = (Vector((q[0], -q[2], q[1])) for q in (p, t))
        cam.location = p
        cam.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
        cam.data.sensor_fit = "VERTICAL"
        cam.data.angle = math.radians(fov)
        cam.data.clip_start = .05
        sc.render.filepath = os.path.join(ROOT, f"renders/hall/cycles_{n}.jpg")
        bpy.ops.render.render(write_still=True)


def still():
    import places
    import shot
    import stills
    _, stop, _ = places.hall()
    os.makedirs(A.still, exist_ok=True)
    shot.engine(64, 64, A.spp, int(os.environ.get("NEU_THREADS", 0)))
    stills.take(stop, A.still, A.spp, A.quick, A.front, None, tuple(-v for v in places.HALL))


def write_json():
    L = lambda p, c, i, d: {"position": p, "color": c, "intensity": i, "distance": d}
    data = {
        "name": "University Hall",
        "min": [-13.5, -3, -41.2], "max": [13.5, 9.5, 0],
        "exposure": 1.0, "envIntensity": .5,
        "lights": [
            # four, so the app's medium quality (4 light slots) keeps all of them on
            L([0, 3.0, -2.3], "#ffe2bd", 20, 14),
            L([-6.4, 5.2, -20.5], "#ffeedd", 210, 34),
            L([6.4, 5.2, -20.5], "#ffeedd", 210, 34),
            L([0, 4.6, -34.6], "#fff0e0", 100, 22),
        ],
        "camera": {"position": [0, 1.3, -35.2], "target": [0, 1.7, -12]},
    }
    if A.out == OUT:
        with open(os.path.join(ROOT, "docs/hall.json"), "w") as f:
            json.dump(data, f, indent=2)


main()

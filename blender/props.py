"""Procedural prop library for the campus walkthrough -> public/models/props.glb

Run:  python blender/props.py            (needs the `bpy` module, numpy and Pillow)
      python blender/props.py --only car_a,van --out /tmp/x.glb
      python blender/props.py --render   (also writes the contact sheets to renders/props/)

Authored Z-up in metres, vehicles facing Blender -Y (= glTF +Z). Every prop is one node with one
mesh, base at z = 0. Everything is generated here: no external models, scans or photographs.

Materials
  LEAF_broad, LEAF_palm   alpha-tested atlases, normals bent out of the crown, COLOR_0 = occlusion
  BARK, PALM_trunk        tiling bark
  PROP_paint              one material for all hard surfaces: COLOR_0 carries albedo x baked AO and
                          each face's UV points at one cell of a roughness/metalness palette
  JEEP_livery             painted jeepney artwork
  VEH_glass               opaque dark glazing
  LAMP_globe, LAMP_street light emitting surfaces
"""
import json
import math
import os
import random
import struct
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "public", "models", "props.glb")
RENDERS = os.path.join(ROOT, "renders", "props")
TEX = tempfile.mkdtemp(prefix="props_tex_")
ALPHA_CUTOFF = 0.42

TAU = math.tau
UP = np.array([0.0, 0.0, 1.0])


# ------------------------------------------------------------------------------------------------
# small maths helpers
# ------------------------------------------------------------------------------------------------
def vec(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else np.array([0.0, 0.0, 1.0])


def mix(a, b, t):
    return a + (b - a) * t


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def interp(x, xs, ys):
    """Monotone-ish smooth interpolation through control points (Catmull-Rom, clamped ends)."""
    xs, ys = list(xs), list(ys)
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = max(j for j in range(len(xs) - 1) if xs[j] <= x)
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / h

    def slope(j):
        if j <= 0 or j >= len(xs) - 1:
            return 0.0 if len(xs) > 2 else (ys[-1] - ys[0]) / (xs[-1] - xs[0])
        a = (ys[j] - ys[j - 1]) / (xs[j] - xs[j - 1])
        b = (ys[j + 1] - ys[j]) / (xs[j + 1] - xs[j])
        return 0.0 if a * b <= 0 else 2 * a * b / (a + b)

    m0, m1 = slope(i) * h, slope(i + 1) * h
    if i == 0:
        m0 = 1.5 * (ys[1] - ys[0]) - 0.5 * m1
    if i == len(xs) - 2:
        m1 = 1.5 * (ys[-1] - ys[-2]) - 0.5 * m0
    t2, t3 = t * t, t * t * t
    return (2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * m0 + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * m1


def lin(r, g, b):
    """8-bit sRGB -> linear floats, for COLOR_0."""
    def f(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return np.array([f(r), f(g), f(b)])


# ------------------------------------------------------------------------------------------------
# textures
# ------------------------------------------------------------------------------------------------
SS = 2  # supersampling


class LeafCanvas:
    """Paints individually shaded leaves, each casting a soft shadow on those below it."""

    def __init__(self, w, h, seed):
        self.w, self.h = w * SS, h * SS
        self.rgb = Image.new("RGB", (self.w, self.h), (60, 80, 30))
        self.a = Image.new("L", (self.w, self.h), 0)
        self.r = random.Random(seed)

    def shadow(self, poly, off, blur, k):
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        m = int(blur * 3 + off + 2)
        x0, y0 = max(0, int(min(xs)) - m), max(0, int(min(ys)) - m)
        x1, y1 = min(self.w, int(max(xs)) + m), min(self.h, int(max(ys)) + m)
        if x1 <= x0 or y1 <= y0:
            return
        s = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(s).polygon([(x - x0 + off * 0.4, y - y0 + off) for x, y in poly], fill=int(255 * k))
        s = s.filter(ImageFilter.GaussianBlur(blur))
        crop = self.rgb.crop((x0, y0, x1, y1))
        dark = crop.point(lambda c: int(c * 0.32))
        self.rgb.paste(Image.composite(dark, crop, s), (x0, y0))

    def leaf(self, x, y, ang, length, width, col, bend=0.0, prof=0.42, shade=1.0, vein=0.18, tipdark=0.0,
             shadow=0.7, gloss=0.25, n=9):
        """All sizes in final pixels. `prof` = position of the widest point."""
        x, y, length, width = x * SS, y * SS, length * SS, width * SS
        px, py, a = x, y, ang
        mid, L, R = [], [], []
        for i in range(n + 1):
            t = i / n
            e = t ** (math.log(0.5) / math.log(prof))
            w = width * 0.5 * math.sin(math.pi * min(1, e)) ** 0.8 if 0 < t < 1 else 0
            nx, ny = -math.sin(a), math.cos(a)
            mid.append((px, py))
            L.append((px + nx * w, py + ny * w))
            R.append((px - nx * w, py - ny * w))
            px += math.cos(a) * length / n
            py += math.sin(a) * length / n
            a += bend / n
        poly = L + R[::-1]
        if shadow:
            self.shadow(poly, width * 0.22, max(1.2, width * 0.18), shadow)
        d, da = ImageDraw.Draw(self.rgb), ImageDraw.Draw(self.a)
        da.polygon(poly, fill=255)
        c = np.array(col, float) * shade
        # which half faces the sky (image up) decides which one is brighter
        s = -math.cos(ang)
        for i in range(n):
            t = (i + 0.5) / n
            g = 0.86 + 0.24 * math.sin(math.pi * t) - tipdark * t
            hl = gloss * math.exp(-((t - 0.45) / 0.22) ** 2)
            for P, sg in ((L, 1), (R, -1)):
                k = g * (1 + 0.17 * s * sg) + (hl if s * sg > 0 else hl * 0.25)
                f = tuple(int(clamp(v, 0, 255)) for v in c * k)
                d.polygon([mid[i], mid[i + 1], P[i + 1], P[i]], fill=f, outline=f)
        if vein and width > 5 * SS:
            v = tuple(int(clamp(q, 0, 255)) for q in c * (1 + vein) + 14)
            dk = tuple(int(q * 0.86) for q in c)
            for i in range(1, n - 1):
                for P in (L, R):
                    d.line([mid[i], (mix(mid[i + 1][0], P[i + 1][0], 0.85), mix(mid[i + 1][1], P[i + 1][1], 0.85))],
                           fill=dk, width=1)
            d.line(mid, fill=v, width=max(1, int(width * 0.05)))

    def twig(self, pts, w, col):
        pts = [(x * SS, y * SS) for x, y in pts]
        ImageDraw.Draw(self.rgb).line(pts, fill=col, width=max(1, int(w * SS)), joint="curve")
        ImageDraw.Draw(self.a).line(pts, fill=255, width=max(1, int(w * SS)), joint="curve")

    def disc(self, x, y, r, col):
        b = [(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS]
        ImageDraw.Draw(self.rgb).ellipse(b, fill=col)
        ImageDraw.Draw(self.a).ellipse(b, fill=255)

    def result(self, opaque=False, frond=False):
        """Downsample with premultiplied alpha, then bleed colour outwards so mips stay green."""
        a = np.asarray(self.a, float) / 255
        c = np.asarray(self.rgb, float)
        if opaque:
            a[:] = 1
        else:  # clear border: keeps mip levels from bleeding between tiles
            m = 5 * SS
            a = a.copy()
            a[:m], a[-m:], a[:, :m] = 0, 0, 0
            if not frond:
                a[:, -m:] = 0
        h, w = a.shape[0] // SS, a.shape[1] // SS
        am = a.reshape(h, SS, w, SS).mean((1, 3))
        cm = (c * a[..., None]).reshape(h, SS, w, SS, 3).mean((1, 3))
        rgb = cm / np.maximum(am, 1e-4)[..., None]
        known = am > 0.02
        fill, weight = np.where(known[..., None], rgb, 0), known.astype(float)
        out, have = fill.copy(), known.copy()
        for rad in (2, 4, 8, 16, 32, 64, 128):
            f = np.stack([blur2(fill[..., k], rad) for k in range(3)], -1)
            q = blur2(weight, rad)
            new = (~have) & (q > 1e-3)
            out[new] = f[new] / q[new][:, None]
            have |= new
        out[~have] = (60, 80, 30)
        return np.dstack([np.clip(out, 0, 255), am * 255]).astype(np.uint8)


def blur2(img, r):
    """Box blur with clamped edges."""
    for ax in (0, 1):
        p = np.pad(img, [(r + 1, r) if a == ax else (0, 0) for a in (0, 1)])
        c = np.cumsum(p, ax)
        n = c.shape[ax]
        img = (np.take(c, range(2 * r + 1, n), ax) - np.take(c, range(0, n - 2 * r - 1), ax)) / (2 * r + 1)
    return img


def jitter(r, col, v=0.12, warm=0.10):
    k = 1 + r.uniform(-v, v)
    w = r.uniform(-warm, warm)
    return (col[0] * k * (1 + w), col[1] * k, col[2] * k * (1 - w))


def tile_mango(w, seed, n=15, L=0.165):
    """Whorls of long, drooping, glossy lanceolate leaves."""
    c, r = LeafCanvas(w, w, seed), random.Random(seed)
    centres = []
    for i in range(n * 60):
        a, q = r.uniform(0, TAU), math.sqrt(r.random()) * 0.335
        p = (0.5 + math.cos(a) * q * 1.0, 0.47 + math.sin(a) * q * 0.95)
        if all(math.dist(p, o) > 0.125 for o in centres):
            centres.append(p)
        if len(centres) >= n:
            break
    r.shuffle(centres)
    for x, y in centres:
        c.twig([(0.5 * w, 0.90 * w), (mix(0.5, x, 0.55) * w, mix(0.97, y, 0.6) * w), (x * w, y * w)], w / 170, (66, 58, 38))
    for li, (x, y) in enumerate(centres):
        depth = li / max(1, len(centres) - 1)
        young = r.random() < 0.22
        base = (118, 142, 52) if young else (70, 102, 38)
        for ring, (cnt, sc) in enumerate(((8, 1.0), (6, 0.72))):
            for k in range(cnt):
                a = TAU * (k + r.uniform(-0.3, 0.3)) / cnt + ring * 0.4
                droop = 0.75 * math.cos(a)  # leaves curl towards gravity (image down)
                ln = L * w * sc * r.uniform(0.82, 1.15)
                c.leaf(x * w, y * w, a, ln, ln * r.uniform(0.24, 0.30), jitter(r, base), bend=droop * r.uniform(0.5, 1.1),
                       prof=0.45, shade=(0.62 + 0.38 * depth) * (0.88 + 0.12 * ring), shadow=0.75, gloss=0.30)
    return c


def tile_acacia(w, seed):
    """Fine bipinnate foliage: layered sprays carrying many small rounded leaflets."""
    c, r = LeafCanvas(w, w, seed), random.Random(seed)
    sprays, angs = [], []
    for i in range(92):
        best = None
        for _ in range(12):  # best candidate sampling keeps the coverage even
            a, q = r.uniform(0, TAU), math.sqrt(r.random())
            p = (0.5 + math.cos(a) * q * 0.345, 0.5 + math.sin(a) * q * 0.33)
            d = min([math.dist(p, o) for o in sprays[-60:]] or [1])
            if best is None or d > best[0]:
                best = (d, p, a)
        sprays.append(best[1])
        angs.append(best[2])
    for i in range(7):
        a = -math.pi / 2 + (i - 3) * 0.42
        c.twig([(0.5 * w, 0.88 * w), (0.5 * w + math.cos(a) * 0.2 * w, 0.78 * w + math.sin(a) * 0.25 * w),
                (0.5 * w + math.cos(a) * 0.40 * w, 0.60 * w + math.sin(a) * 0.36 * w)], w / 200, (74, 64, 46))
    for i, ((x, y), a) in enumerate(zip(sprays, angs)):
        depth = i / len(sprays)
        ang = a + r.uniform(-0.6, 0.6)
        ln = w * r.uniform(0.10, 0.155)
        base = jitter(r, (92, 122, 48) if r.random() < 0.7 else (116, 140, 58), 0.08, 0.05)
        bend = 0.8 * math.cos(ang) * r.uniform(0.3, 1)
        px, py, t = x * w, y * w, ang
        m = 8
        for k in range(m):
            px += math.cos(t) * ln / m
            py += math.sin(t) * ln / m
            t += bend / m
            s = w * 0.030 * (0.75 + 0.45 * math.sin(math.pi * (k + 1) / (m + 1)))
            for sg in (-1, 1):
                c.leaf(px, py, t + sg * 1.15, s, s * 0.52, jitter(r, base, 0.08, 0.03), prof=0.55,
                       shade=0.55 + 0.45 * depth, vein=0, shadow=0.55 if k % 2 else 0, gloss=0.18, n=5)
        c.leaf(px, py, t, w * 0.03, w * 0.015, base, prof=0.55, shade=0.55 + 0.45 * depth, vein=0, shadow=0, n=5)
    return c


def tile_shrub(w, seed, n=150, L=0.105, spread=0.36, base=(118, 158, 58)):
    """Small oval leaves on upright shoots."""
    c, r = LeafCanvas(w, w, seed), random.Random(seed)
    for i in range(n):
        depth = i / n
        a, q = r.uniform(0, TAU), math.sqrt(r.random())
        x, y = 0.5 + math.cos(a) * q * spread, 0.5 + math.sin(a) * q * spread
        ang = math.atan2(y - 0.85, x - 0.5) + r.uniform(-1.0, 1.0)
        ln = L * w * r.uniform(0.75, 1.15)
        col = jitter(r, base if r.random() < 0.75 else tuple(q * 1.22 for q in base), 0.12, 0.08)
        c.leaf(x * w, y * w, ang, ln, ln * r.uniform(0.44, 0.54), col, bend=r.uniform(-0.5, 0.5), prof=0.55,
               shade=0.52 + 0.48 * depth, shadow=0.75, gloss=0.22, n=7)
    return c


def tile_dense(w, seed):
    """Fully opaque leaf mass for the cores of clipped shrubs."""
    c, r = LeafCanvas(w, w, seed), random.Random(seed)
    c.rgb.paste((40, 58, 20), (0, 0, c.w, c.h))
    n = 420
    for i in range(n):
        ln = 0.13 * w * r.uniform(0.7, 1.15)
        c.leaf(r.uniform(-0.05, 1.05) * w, r.uniform(-0.05, 1.05) * w, r.uniform(0, TAU), ln, ln * 0.5,
               jitter(r, (118, 158, 58)), prof=0.55, shade=0.45 + 0.5 * i / n, shadow=0.75, gloss=0.18, n=6)
    return c


def tile_flower(w, seed):
    """Umbels of small four-petalled flowers over a few leaves."""
    c, r = LeafCanvas(w, w, seed), random.Random(seed)
    for i in range(34):
        a, q = r.uniform(0, TAU), math.sqrt(r.random()) * 0.32
        ln = 0.17 * w * r.uniform(0.8, 1.1)
        c.leaf((0.5 + math.cos(a) * q) * w, (0.5 + math.sin(a) * q) * w, a + r.uniform(-0.7, 0.7), ln, ln * 0.48,
               jitter(r, (96, 134, 48)), prof=0.55, shade=0.5 + 0.4 * i / 34, shadow=0.7, n=7)
    heads = [(0.33, 0.36), (0.66, 0.30), (0.52, 0.55), (0.28, 0.66), (0.73, 0.64)]
    for hx, hy in heads:
        rad = r.uniform(0.105, 0.135)
        pal = r.choice([(232, 78, 34), (240, 110, 36), (222, 56, 36)])
        for k in range(46):
            a, q = r.uniform(0, TAU), math.sqrt(r.random()) * rad
            x, y = (hx + math.cos(a) * q) * w, (hy + math.sin(a) * q * 0.85) * w
            lit = 0.62 + 0.38 * k / 46 + 0.12 * (hy - y / w) / rad
            p0 = r.uniform(0, TAU)
            col = jitter(r, pal, 0.10, 0.05)
            for m in range(4):
                c.leaf(x, y, p0 + m * TAU / 4, w * 0.030, w * 0.021, col, prof=0.6, shade=lit, vein=0,
                       shadow=0.35 if m == 0 else 0, gloss=0.1, n=4)
            c.disc(x, y, w * 0.0045, (250, 196, 70))
    return c


def tile_frond(w, h, seed, count, wide, base, layers=2, gap=0.0):
    """One side of a pinnate frond. u: base -> tip, bottom edge = rachis, leaflets point up."""
    c, r = LeafCanvas(w, h, seed), random.Random(seed)
    y0 = h * 0.962
    for lay in range(layers):
        for i in range(count):
            t = (i + 0.5 * lay + r.uniform(-0.2, 0.2)) / count
            if t > 0.985:
                continue
            env = min(1, 0.42 + 2.6 * t) * (1 - max(0, (t - 0.62) / 0.38) ** 2.0 * 0.80)
            ang = -math.radians(mix(66, 20, t ** 1.5) + r.uniform(-7, 7))
            ln = min(h * 0.90 / max(0.35, abs(math.sin(ang))), h * 1.18) * env * r.uniform(0.80, 1.04)
            x = w * (0.004 + t * 0.955)
            ln = min(ln, (w * 0.997 - x) / max(0.15, math.cos(ang)))
            col = jitter(r, base, 0.13, 0.10)
            c.leaf(x, y0, ang, ln, wide * h * r.uniform(0.85, 1.15), col, bend=r.uniform(-0.05, 0.30), prof=0.36,
                   shade=(0.62, 1.0)[lay] if layers == 2 else 1.0, vein=0.25, shadow=0.55, gloss=0.16, tipdark=0.12)
    c.twig([(0, h * 0.964), (w * 0.92, h * 0.964)], h * 0.026, tuple(int(q * 1.15) for q in base))
    return c


def periodic_noise(h, w, seed, fx, fy, beta=1.0):
    """Tileable filtered noise; fx, fy = cut-off frequencies in cycles per tile."""
    g = np.random.default_rng(seed)
    f = np.fft.fft2(g.standard_normal((h, w)))
    ky = np.fft.fftfreq(h)[:, None] * h / fy
    kx = np.fft.fftfreq(w)[None, :] * w / fx
    k = np.sqrt(kx ** 2 + ky ** 2)
    f *= np.exp(-k ** 2) / np.maximum(k, 0.15) ** beta
    f[0, 0] = 0
    n = np.fft.ifft2(f).real
    return n / n.std()


def normal_from_height(hm, k):
    dx = (np.roll(hm, -1, 1) - np.roll(hm, 1, 1)) * k
    dy = (np.roll(hm, -1, 0) - np.roll(hm, 1, 0)) * k
    n = np.dstack([-dx, dy, np.ones_like(hm)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n * 0.5 + 0.5) * 255).astype(np.uint8)


# atlas tiles in pixels of the 1024 square (x, y, w, h), y down
TILES = {
    "mango": (0, 0, 512, 512), "acacia": (512, 0, 512, 512), "shrub": (0, 512, 512, 512),
    "dense": (512, 512, 256, 256), "flower": (768, 512, 256, 256),
    "mango2": (512, 768, 256, 256), "shrub2": (768, 768, 256, 256),
}
FRONDS = {"royal": (0, 0, 1024, 256), "areca": (0, 256, 1024, 256)}


def tile_uv(name, inset=3):
    if name in TILES:
        (x, y, w, h), H = TILES[name], 1024
    else:
        (x, y, w, h), H = FRONDS[name], 512
        return ((x + 2) / 1024, 1 - (y + h - 9) / H, (x + w - 2) / 1024, 1 - (y + 8) / H)
    return ((x + inset) / 1024, 1 - (y + h - inset) / H, (x + w - inset) / 1024, 1 - (y + inset) / H)


def save(img, name, **kw):
    p = os.path.join(TEX, name)
    img.save(p, **kw)
    return p


def make_textures():
    t = {}
    atlas = np.zeros((1024, 1024, 4), np.uint8)
    art = {
        "mango": tile_mango(512, 5), "acacia": tile_acacia(512, 11), "shrub": tile_shrub(512, 3),
        "dense": tile_dense(256, 4), "flower": tile_flower(256, 8), "mango2": tile_mango(256, 21, 6, 0.25),
        "shrub2": tile_shrub(256, 9, 44, 0.19, 0.30),
    }
    for k, c in art.items():
        x, y, w, h = TILES[k]
        atlas[y:y + h, x:x + w] = c.result(opaque=k == "dense")
    t["broad"] = save(Image.fromarray(atlas), "leaf_broad.png", optimize=True)

    palm = np.zeros((512, 1024, 4), np.uint8)
    palm[0:256] = tile_frond(1024, 256, 2, 62, 0.046, (86, 116, 46)).result(frond=True)
    palm[256:512] = tile_frond(1024, 256, 6, 33, 0.062, (128, 154, 58)).result(frond=True)
    t["palm"] = save(Image.fromarray(palm), "leaf_palm.png", optimize=True)

    # bark: vertical plates and fissures
    fis = periodic_noise(512, 512, 1, 26, 5, 0.6)
    plate = periodic_noise(512, 512, 2, 9, 5, 0.9)
    fine = periodic_noise(512, 512, 3, 90, 60, 0.3)
    hgt = np.tanh(1.5 * fis + 0.5 * plate + 0.9) * 0.8 + 0.16 * fine
    k = np.clip(0.72 + 0.28 * hgt + 0.10 * plate, 0.12, 1.25)[..., None]
    lichen = np.clip(periodic_noise(512, 512, 4, 5, 5, 0.8) - 0.6, 0, 1)[..., None] * 0.35
    col = np.array([128, 111, 92.0]) * k * (1 - lichen) + np.array([142, 146, 124.0]) * k * lichen
    t["bark"] = save(Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)), "bark.jpg", quality=86)
    t["bark_n"] = save(Image.fromarray(normal_from_height(hgt, 0.9)), "bark_n.jpg", quality=88)

    # palm trunk: pale grey, four leaf scars per tile
    y = (np.arange(256) / 256)[:, None]
    wob = periodic_noise(256, 256, 7, 3, 1.5, 0.5) * 0.010
    ph = ((y + wob) * 4) % 1
    ring = np.exp(-(np.minimum(ph, 1 - ph) / 0.055) ** 2)
    st = periodic_noise(256, 256, 8, 60, 6, 0.4)
    bl = periodic_noise(256, 256, 9, 5, 4, 0.8)
    kk = (0.95 + 0.05 * st + 0.07 * bl - 0.42 * ring + 0.10 * np.roll(ring, 14, 0))[..., None]
    col = np.array([170, 163, 148.0]) * kk
    t["ptrunk"] = save(Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)), "palm_trunk.jpg", quality=86)

    # roughness (G) / metalness (B) palette, 4 px per cell
    pal = np.zeros((4, 4 * len(FINISH), 3), np.uint8)
    for i, (ro, me) in enumerate(FINISH.values()):
        pal[:, i * 4:i * 4 + 4] = (255, int(ro * 255), int(me * 255))
    t["finish"] = save(Image.fromarray(pal), "finish.png")
    if "make_livery" in globals():
        t["livery"] = make_livery()
    return t


FINISH = {"gloss": (0.24, 0.0), "satin": (0.45, 0.0), "matte": (0.78, 0.0), "rubber": (0.92, 0.0),
          "chrome": (0.16, 1.0), "steel": (0.38, 0.9), "paintmetal": (0.42, 0.35), "lens": (0.08, 0.0),
          "metallic": (0.30, 0.45)}


SHINY = [(list(FINISH).index(k) + 0.5) / len(FINISH) for k in ("chrome", "steel")]


def finish_uv(name):
    return ((list(FINISH).index(name) + 0.5) / len(FINISH), 0.5)


# ------------------------------------------------------------------------------------------------
# mesh builder
# ------------------------------------------------------------------------------------------------
class Prop:
    """Collects corner-attributed polygons per material and turns them into one Blender mesh."""

    def __init__(self, name):
        self.name = name
        self.V, self.F, self.M, self.C, self.U, self.N, self.HARD = [], [], [], [], [], [], []
        self.mats = []

    def slot(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def add(self, verts, faces, mat, col, uv, nrm=None):
        """verts (n,3); faces index lists; col / uv / nrm are per vertex, or a constant."""
        base, s = len(self.V), self.slot(mat)
        n = len(verts)
        col = np.broadcast_to(np.asarray(col, float), (n, 3))
        uv = np.broadcast_to(np.asarray(uv, float), (n, 2))
        self.V.extend(np.asarray(v, float) for v in verts)
        for f in faces:
            self.F.append([base + i for i in f])
            self.M.append(s)
            self.C.append([col[i] for i in f])
            self.U.append([uv[i] for i in f])
            self.N.append(None if nrm is None else [nrm[i] for i in f])

    def tris(self):
        return sum(len(f) - 2 for f in self.F)

    # ---- hard surface finishing -----------------------------------------------------------------
    def face_normals(self):
        out = []
        for f in self.F:
            p = [self.V[i] for i in f]
            n = np.zeros(3)
            for i in range(len(p)):
                n += np.cross(p[i], p[(i + 1) % len(p)])
            out.append(n)
        return out

    def auto_normals(self, angle=38):
        """Area weighted smooth normals, split where faces meet at more than `angle`."""
        fn = self.face_normals()
        un = [unit(n) for n in fn]
        at = {}
        key = [tuple(np.round(v, 4)) for v in self.V]
        for i, f in enumerate(self.F):
            if self.N[i] is None:
                for v in f:
                    at.setdefault(key[v], []).append(i)
        ca = math.cos(math.radians(angle))
        for i, f in enumerate(self.F):
            if self.N[i] is not None:
                continue
            self.N[i] = [unit(sum((fn[j] for j in at[key[v]] if un[j] @ un[i] > ca), np.zeros(3))) for v in f]

    def bake_ao(self, dist=0.9, rays=28, floor=0.34, ground=True, power=1.0, skip=("LEAF", "LAMP")):
        """Per-corner ambient occlusion multiplied into COLOR_0."""
        tree = BVHTree.FromPolygons([tuple(v) for v in self.V], self.F)
        cache = {}
        dirs = []
        for i in range(rays):  # cosine-weighted Fibonacci hemisphere
            u, a = (i + 0.5) / rays, i * 2.399963
            dirs.append((math.sqrt(u) * math.cos(a), math.sqrt(u) * math.sin(a), math.sqrt(1 - u)))
        for i, f in enumerate(self.F):
            if self.mats[self.M[i]].startswith(skip):
                continue
            for c, v in enumerate(f):
                n = self.N[i][c]
                k = (v, tuple(np.round(n, 1)))
                if k not in cache:
                    t = unit(np.cross(n, (0.31, 0.95, 0.12) if abs(n[1]) < 0.9 else (1, 0, 0)))
                    b = np.cross(n, t)
                    # nudge towards the face centre so shared edges do not self-occlude
                    fc = np.mean([self.V[q] for q in f], 0)
                    o = self.V[v] + n * 0.006 + (fc - self.V[v]) * 0.04
                    occ = 0.0
                    for dx, dy, dz in dirs:
                        d = t * dx + b * dy + n * dz
                        h = tree.ray_cast(Vector(o), Vector(d), dist)
                        q = h[3] if h[0] is not None else None
                        if ground and d[2] < -0.02:
                            g = o[2] / -d[2]
                            if g < dist and (q is None or g < q):
                                q = g + 0.35 * dist  # the ground is lit, so it only half occludes
                        if q is not None and q < dist:
                            occ += 1 - q / dist
                    cache[k] = floor + (1 - floor) * (1 - occ / rays) ** power
                shiny = self.mats[self.M[i]] == "PROP_paint" and self.U[i][c][0] in SHINY
                self.C[i][c] = self.C[i][c] * (0.45 + 0.55 * cache[k] if shiny else cache[k])

    # ---- output ---------------------------------------------------------------------------------
    def to_object(self, materials):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(v) for v in self.V], [], self.F)
        for m in self.mats:
            me.materials.append(materials[m])
        me.polygons.foreach_set("material_index", self.M)
        me.polygons.foreach_set("use_smooth", [True] * len(self.F))
        uv = me.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", np.array([u for f in self.U for u in f], np.float32).ravel())
        ca = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        c = np.array([x for f in self.C for x in f], np.float32)
        ca.data.foreach_set("color", np.hstack([np.clip(c, 0, 1), np.ones((len(c), 1), np.float32)]).ravel())
        me.color_attributes.active_color = ca
        me.color_attributes.render_color_index = 0
        me.normals_split_custom_set([tuple(unit(n)) for f in self.N for n in f])
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# ---- primitives ---------------------------------------------------------------------------------
def frame(d, hint=UP):
    d = unit(d)
    if abs(d @ hint) > 0.98:
        hint = np.array([1.0, 0, 0])
    s = unit(np.cross(d, hint))
    return s, np.cross(s, d)


def tube(p, pts, rad, sides, mat, col, uv=None, cap=True, uscale=1, vscale=1.0, square=False):
    """Swept tube. uv None -> finish uv must be given as a (u, v) pair; 'wrap' -> tiling uvs."""
    pts = [np.asarray(q, float) for q in pts]
    n = len(pts)
    rad = [rad] * n if np.isscalar(rad) else rad
    cols = col if isinstance(col, list) else [col] * n
    V, C, U, F = [], [], [], []
    s = None
    run = 0.0
    m = sides + 1
    for i, q in enumerate(pts):
        d = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        if s is None:
            s, t = frame(d)
        else:
            s = unit(s - unit(d) * (s @ unit(d)))
            t = np.cross(s, unit(d))
        if i:
            run += np.linalg.norm(q - pts[i - 1])
        for k in range(m):
            a = TAU * k / sides + (math.pi / 4 if square else 0)
            V.append(q + (s * math.cos(a) + t * math.sin(a)) * rad[i])
            C.append(cols[i])
            U.append((k / sides * uscale, run * vscale) if uv == "wrap" else uv)
    for i in range(n - 1):
        for k in range(sides):
            a = i * m + k
            F.append([a, a + 1, a + m + 1, a + m])
    if cap and rad[-1] > 1e-3:
        F.append([(n - 1) * m + k for k in range(sides)])
    if cap == 2:
        F.append([k for k in range(sides)][::-1])
    # orientation check: first quad must face outwards
    a, b, c = (V[i] for i in F[0][:3])
    if np.cross(b - a, c - a) @ ((a + b) / 2 - pts[0]) < 0:
        F = [f[::-1] for f in F]
    p.add(V, F, mat, C, U)


def lathe(p, prof, sides, mat, col, finish, centre=(0, 0, 0), axis="z", arc=TAU, squash=1.0, flip=False):
    """Revolve [(r, h), ...]; col may be a list per profile segment. Profile runs bottom to top."""
    c = np.asarray(centre, float)

    def pos(r, h, a):
        x, y = r * math.cos(a), r * math.sin(a) * squash
        return c + (vec(x, y, h) if axis == "z" else vec(h, x, y) if axis == "x" else vec(y, h, x))
    for i in range(len(prof) - 1):
        (r0, h0), (r1, h1) = prof[i], prof[i + 1]
        fi = finish[i] if isinstance(finish, list) else finish
        ci = col[i] if isinstance(col, list) else col
        V, F = [], []
        for k in range(sides + 1):
            a = arc * k / sides
            V += [pos(r0, h0, a), pos(r1, h1, a)]
        for k in range(sides):
            f = [2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1]
            if r0 < 1e-5:
                f = [2 * k, 2 * k + 3, 2 * k + 1]
            elif r1 < 1e-5:
                f = [2 * k, 2 * k + 2, 2 * k + 1]
            F.append(f[::-1] if flip else f)
        p.add(V, F, mat, ci, finish_uv(fi) if isinstance(fi, str) else fi)


def box(p, centre, size, mat, col, finish, bevel=0.0, rot=None, taper=1.0, skip=""):
    """Axis-aligned box, optionally with chamfered vertical/horizontal edges."""
    c, h = np.asarray(centre, float), np.asarray(size, float) / 2
    uv = finish_uv(finish) if isinstance(finish, str) else finish
    if bevel <= 0:
        V = [vec(x * h[0] * (taper if z > 0 else 1), y * h[1] * (taper if z > 0 else 1), z * h[2])
             for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
        faces = {"b": [0, 2, 3, 1], "t": [4, 5, 7, 6], "f": [0, 1, 5, 4], "k": [2, 6, 7, 3], "l": [0, 4, 6, 2], "r": [1, 3, 7, 5]}
        F = [f for k, f in faces.items() if k not in skip]
    else:
        b = min(bevel, min(h) * 0.95)
        V, idx = [], {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    for ax in range(3):
                        q = np.array([sx * (h[0] - b), sy * (h[1] - b), sz * (h[2] - b)])
                        q[ax] = (sx, sy, sz)[ax] * h[ax]
                        idx[(sx, sy, sz, ax)] = len(V)
                        V.append(q)
        F = []
        for ax in range(3):
            o = [a for a in range(3) if a != ax]
            for s in (-1, 1):
                q = []
                for a, bb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    sg = [0, 0, 0]
                    sg[ax], sg[o[0]], sg[o[1]] = s, a, bb
                    q.append(idx[(*sg, ax)])
                F.append(q)
            for a in (-1, 1):  # edges running along ax
                for bb in (-1, 1):
                    q = []
                    for s, w in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                        sg = [0, 0, 0]
                        sg[ax], sg[o[0]], sg[o[1]] = s, a, bb
                        q.append(idx[(*sg, o[w])])
                    F.append(q)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    F.append([idx[(sx, sy, sz, a)] for a in range(3)])
        G = []
        for f in F:
            q = [V[i] for i in f]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            G.append(f if n @ np.mean(q, 0) > 0 else f[::-1])
        F = G
    if rot is not None:
        V = [rot @ v for v in V]
    p.add([c + v for v in V], F, mat, col, uv)


def rotz(a):
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


def rotx(a):
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


# ------------------------------------------------------------------------------------------------
# foliage
# ------------------------------------------------------------------------------------------------
def card(p, mat, tile, pos, n, up, w, h, bow, colf, nrmf, segs=2, flip=False, anchor=0.5):
    """Leaf-cluster card curved along its height (convex towards n). colf/nrmf: position -> value."""
    n = unit(n)
    up = unit(up - n * (up @ n))
    s = np.cross(up, n)
    u0, v0, u1, v1 = tile_uv(tile) if isinstance(tile, str) else tile
    if flip:
        u0, u1 = u1, u0
    V, U, F = [], [], []
    for i in range(segs + 1):
        t = i / segs
        off = bow * h * (1 - (2 * t - 1) ** 2) if segs > 1 else 0
        c = pos + up * (t - anchor) * h + n * (off - bow * h * 0.5)
        V += [c - s * w / 2, c + s * w / 2]
        U += [(u0, mix(v0, v1, t)), (u1, mix(v0, v1, t))]
    for i in range(segs):
        F.append([2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2])
    p.add(V, F, mat, [colf(v) for v in V], U, [nrmf(v) for v in V])


def orient(r, out, tilt, updir=0.6, wander=0.8):
    """Random card basis whose front leans `tilt` radians away from the outward direction."""
    a = r.uniform(0, TAU)
    s, t = frame(out)
    side = s * math.cos(a) + t * math.sin(a)
    n = out * math.cos(tilt) + side * math.sin(tilt)
    up = out * math.sin(tilt) * 1.3 + UP * updir + vec(*(r.uniform(-1, 1) for _ in range(3))) * wander * 0.5
    return n, up


class Limb:
    def __init__(self, pts, rad):
        self.pts, self.rad = pts, rad


def grow(r, a, b, r0, r1, n, wob, sag=0.0, lift=0.0):
    """Organic branch centreline from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    s, t = frame(b - a)
    f1, f2, q1, q2 = r.uniform(0.6, 1.1), r.uniform(0.6, 1.1), r.uniform(0, TAU), r.uniform(0, TAU)
    P, R = [], []
    for i in range(n + 1):
        u = i / n
        e = math.sin(math.pi * u)
        P.append(a + (b - a) * u + (s * math.sin(q1 + u * TAU * f1) + t * math.sin(q2 + u * TAU * f2)) * wob * L * e
                 + UP * (lift * L * e - sag * L * u * u))
        R.append(mix(r0, r1, u ** 0.8))
    return Limb(P, R)


def bark_tube(p, limb, sides, shade, root=False, vs=0.55):
    R = list(limb.rad)
    C = [np.full(3, shade(q)) for q in limb.pts]
    tube(p, limb.pts, R, sides, "BARK", C, "wrap", cap=False, uscale=max(1, round(R[0] * 6.28 * vs * 1.4)), vscale=vs)


def trunk_skin(p, limb, h, sides, seed, shade):
    """Trunk with a buttressed, lobed base that settles into the round bole above height h."""
    r = random.Random(seed)
    lob = [(r.uniform(0.5, 1), k, r.uniform(0, TAU)) for k in (3, 5)]
    V, F, U, C = [], [], [], []
    pts = list(limb.pts)
    base = pts[0]
    rows = [(mix(base, pts[1], h * t / pts[1][2]) * vec(1, 1, 0) + UP * h * t, limb.rad[0], t) for t in (0, 0.14, 0.34, 0.62, 1.0)]
    rows += [(q, w, 1.0) for q, w in zip(pts[1:], limb.rad[1:]) if q[2] > h * 1.2]
    for q, r0, t in rows:
        for k in range(sides + 1):
            a = TAU * k / sides
            w = sum(g * math.cos(m * a + f) for g, m, f in lob) * 0.16
            rr = r0 * (1 + (1 - t) ** 2.4 * (0.75 + w * 1.6) + w * (0.28 * (1 - t) + 0.10))
            V.append(q + vec(math.cos(a) * rr, math.sin(a) * rr, 0))
            U.append((k / sides * 2, q[2] * 0.55))
            C.append(np.full(3, shade(V[-1]) * mix(0.55, 1, min(1, q[2] * 2.5))))
    m = sides + 1
    for i in range(len(rows) - 1):
        for k in range(sides):
            a = i * m + k
            F.append([a, a + 1, a + m + 1, a + m])
    p.add(V, F, "BARK", C, U)


def crown_cards(p, r, clumps, centre, rad, count, size, tiles, tint, tilt=(0.1, 1.05), under=0.44, bow=0.16,
                hue=0.12, inner=0.60, segs=2):
    """Leaf cards over a set of overlapping clumps; lighting attributes follow the crown volume."""
    centre, rad = np.asarray(centre, float), np.asarray(rad, float)
    zlo, zhi = centre[2] - rad[2], centre[2] + rad[2]
    total = sum(c[1] ** 2 for c in clumps)
    for cc, cr, squash in clumps:
        k = max(3, round(count * cr ** 2 / total))
        co = unit((cc - centre) / rad)
        ht = 1 + r.uniform(-hue, hue)
        ct = tint * np.array([ht, 1.0, 1 - (ht - 1)]) * r.uniform(0.88, 1.0)
        made = 0
        while made < k:
            d = unit([r.gauss(0, 1) for _ in range(3)])
            d = unit(d + co * 0.75 + UP * 0.25)
            pos = cc + d * cr * r.uniform(0.62, 1.0) * np.array([1, 1, squash])
            if np.linalg.norm((pos - centre) / rad) < inner:
                made += 0.34
                continue
            out = d * 0.75 + co * 0.6
            out = unit(out * vec(1, 1, 0.45 if out[2] > 0 else 1))  # seen from below: avoid showing backs
            n, up = orient(r, out, r.uniform(*tilt))
            s = size * r.uniform(0.78, 1.18)

            def colf(v):
                e = np.linalg.norm((v - centre) / rad)
                q = unit((v - cc) / np.array([1, 1, squash]))
                shell = smooth(0.50, 1.0, e)
                loc = smooth(-0.75, 0.75, q @ unit(co * 0.35 + UP))
                hgt = mix(under, 1.0, smooth(zlo, mix(zlo, zhi, 0.62), v[2]))
                return np.clip(ct * (0.20 + 0.80 * shell) * (0.42 + 0.58 * loc) * hgt, 0.02, 1)

            def nrmf(v):
                q = unit((v - cc) / np.array([1, 1, squash]))
                return unit(q * 0.62 + unit((v - centre) / rad) * 0.55 + UP * 0.12 + n * 0.22)
            # Sun-side cards are single sided: their flipped backs would show as black flecks on the skyline.
            top = pos[2] > centre[2] + rad[2] * 0.12 and np.linalg.norm((pos - centre) / rad) > 0.80
            card(p, "LEAF_shrub" if top else "LEAF_broad", r.choice(tiles), pos, n, up, s, s, bow, colf, nrmf, segs, r.random() < 0.5)
            made += 1


def fib(n, zmin=-1.0, zmax=1.0, phase=0.0):
    for i in range(n):
        z = mix(zmin, zmax, (i + 0.5) / n)
        a = i * 2.399963 + phase
        q = math.sqrt(max(0, 1 - z * z))
        yield vec(math.cos(a) * q, math.sin(a) * q, z)


def tree_mango():
    p, r = Prop("tree_mango"), random.Random(14)
    centre, rad = vec(0, 0, 4.75), vec(3.7, 3.6, 3.2)
    shade = lambda q: mix(1.0, 0.36, smooth(1.4, 3.4, q[2]))
    top = vec(0.10, -0.06, 2.15)
    trunk_skin(p, grow(r, (0, 0, 0), top, 0.285, 0.225, 4, 0.02), 0.95, 11, 3, shade)
    clumps = []
    for i, d in enumerate(fib(26, -0.50, 0.97, 0.4)):
        q = r.uniform(0.70, 0.80)
        cr = r.uniform(1.05, 1.40)
        clumps.append((centre + d * rad * q, cr, 0.85))
    for i in range(5):
        a = TAU * i / 5 + 0.3 + r.uniform(-0.25, 0.25)
        tip = vec(math.cos(a) * r.uniform(1.7, 2.3), math.sin(a) * r.uniform(1.7, 2.3), r.uniform(4.0, 5.4))
        L = grow(r, top - UP * 0.12, tip, 0.165, 0.07, 5, 0.05, lift=-0.06)
        bark_tube(p, L, 7, shade)
        for j in range(3):
            s = L.pts[2 + j] if j < 3 else L.pts[-1]
            b = min(clumps, key=lambda c: np.linalg.norm(c[0] - s) + r.uniform(0, 1.6))
            S = grow(r, s, mix(s, b[0], 0.95), L.rad[2 + j] * 0.6, 0.02, 3, 0.07)
            bark_tube(p, S, 4, shade)
    crown_cards(p, r, clumps, centre, rad, 1010, 1.22, ["mango", "mango", "mango", "mango2"], np.array([0.86, 0.98, 0.86]))
    return p


def tree_acacia():
    p, r = Prop("tree_acacia"), random.Random(33)
    centre, rad = vec(0, 0, 8.3), vec(6.9, 6.7, 3.55)
    shade = lambda q: mix(1.0, 0.45, smooth(5.0, 9.5, q[2]))
    top = vec(-0.12, 0.1, 3.3)
    trunk_skin(p, grow(r, (0, 0, 0), top, 0.38, 0.29, 5, 0.025), 1.2, 11, 8, shade)
    clumps = []
    for i in range(30):
        q = math.sqrt((i + 0.6) / 30)
        a = i * 2.399963
        R = 5.45 * q
        z = 10.55 - 2.3 * (R / 5.45) ** 2.1 + r.uniform(-0.30, 0.30)
        clumps.append((vec(math.cos(a) * R, math.sin(a) * R, z), r.uniform(1.35, 1.75), 0.60))
    ends = []
    for i in range(6):
        a = TAU * i / 6 + r.uniform(-0.2, 0.2)
        R = r.uniform(3.0, 3.7)
        tip = vec(math.cos(a) * R, math.sin(a) * R, r.uniform(7.4, 8.4))
        L = grow(r, top - UP * 0.15, tip, 0.21, 0.085, 6, 0.045, lift=0.05)
        bark_tube(p, L, 7, shade)
        near = sorted(clumps, key=lambda c: np.linalg.norm(c[0] - tip))
        for j, c in enumerate(near[:5]):
            k = (6, 5, 4, 5, 3)[j]
            S = grow(r, L.pts[k], c[0] - UP * 0.2, L.rad[k] * 0.68, 0.025, 3, 0.05, lift=0.04)
            bark_tube(p, S, 4, shade)
    crown_cards(p, r, clumps, centre, rad, 860, 1.70, ["acacia"], np.array([0.96, 1.0, 0.9]), tilt=(0.1, 1.0),
                under=0.34, inner=0.52, bow=0.14)
    return p


UNDER = np.array([0.74, 0.80, 0.50])


def frond(p, r, tile, base, az, e0, bend, length, width, segs, strips, rach, col, tipcol=None, nbent=0.5, twist=0.0):
    """Arching pinnate frond. strips: [(roll above/below horizontal, droop, width scale, across)]."""
    pos, e = np.asarray(base, float), e0
    T, P = [], [pos]
    ds = length / segs
    for i in range(segs):
        e = e0 - bend * ((i + 0.5) / segs) ** 1.35
        a = az + twist * (i / segs)
        d = vec(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
        P.append(P[-1] + d * ds)
    fr = []
    for i in range(segs + 1):
        d = unit(P[min(i + 1, segs)] - P[max(i - 1, 0)])
        s = unit(np.cross(d, UP)) if abs(d[2]) < 0.985 else vec(math.sin(az), -math.cos(az), 0)
        fr.append((d, s, np.cross(s, d)))
    u0, v0, u1, v1 = tile_uv(tile)
    tipcol = col if tipcol is None else tipcol
    for sg in (1, -1):
        for roll, droop, ws, across in strips:
            V, U, F, N, C = [], [], [], [], []
            for i in range(segs + 1):
                d, s, u = fr[i]
                t = i / segs
                q = P[i]
                ang = roll
                for k in range(across + 1):
                    V.append(q)
                    U.append((mix(u0, u1, t), mix(v0, v1, k / across)))
                    N.append(unit(u * 0.9 + s * sg * 0.45 * k / across + UP * nbent))
                    C.append(np.clip(mix(col, tipcol, t) * mix(0.42, 1.0, min(1, t * 2.2 + 0.25 * k / across)), 0, 1))
                    q = q + (s * sg * math.cos(ang) + u * math.sin(ang)) * width * ws / across
                    ang -= droop
            m = across + 1
            for i in range(segs):
                for k in range(across):
                    a = i * m + k
                    f = [a, a + m, a + m + 1, a + 1]
                    F.append(f if sg > 0 else f[::-1])
            a, b, c = (V[i] for i in F[0][:3])
            if np.cross(b - a, c - a) @ fr[0][2] < 0:
                F = [f[::-1] for f in F]
            # glTF flips the normals of back faces, which would turn undersides black. Fronds are seen
            # from both sides, so they get a separate underside that glows with transmitted light.
            lift = [fr[i][2] * 0.0008 for i in range(segs + 1) for _ in range(m)]
            p.add([v + l for v, l in zip(V, lift)], F, "LEAF_palm", C, U, N)
            p.add([v - l for v, l in zip(V, lift)], [f[::-1] for f in F], "LEAF_palm", [c * UNDER for c in C], U, N)
    # rachis: a slim keeled strip using the solid stem row of the atlas
    V, U, F, N, C = [], [], [], [], []
    H = v0 + 0.004
    for i in range(segs + 1):
        d, s, u = fr[i]
        t = i / segs
        w = rach * (1 - 0.9 * t)
        for off, nn in ((s * w + u * 0.004, s + u), (-u * w * 1.3, -u), (-s * w + u * 0.004, u - s)):
            V.append(P[i] + off)
            U.append((mix(u0, u1 * 0.9, t), H))
            N.append(unit(nn + UP * 0.3))
            C.append(np.clip(col * mix(0.75, 1.0, t), 0, 1))
    for i in range(segs):
        for k in range(2):  # keel seen from below; the atlas paints the rachis on the upper side
            a = i * 3 + k
            F.append([a, a + 3, a + 4, a + 1])
    a, b, c = (V[i] for i in F[0][:3])
    if np.cross(b - a, c - a) @ (fr[0][1] - fr[0][2]) < 0:
        F = [f[::-1] for f in F]
    p.add(V, F, "LEAF_palm", C, U, N)


def palm_royal():
    p, r = Prop("palm_royal"), random.Random(5)
    hs = [0, 0.12, 0.4, 1.0, 2.0, 3.2, 4.4, 5.6, 6.6, 7.35]
    rs = [0.36, 0.33, 0.275, 0.235, 0.225, 0.245, 0.255, 0.235, 0.205, 0.185]
    lean = lambda h: vec(0.05 * math.sin(h * 0.5), 0.10 * (h / 9) ** 2, h)
    n = 14
    pts = [lean(h) for h in np.linspace(0, 7.35, n)]
    pts[1] = lean(0.22)
    rad = [interp(q[2], hs, rs) for q in pts]
    col = [np.full(3, mix(0.6, 1.0, smooth(0, 0.6, q[2])) * mix(1, 0.72, smooth(6.2, 7.35, q[2])) * 0.80) for q in pts]
    tube(p, pts, rad, 12, "PALM_trunk", col, "wrap", cap=False, uscale=1, vscale=1.35)
    # smooth green crownshaft (samples a clean stem texel, coloured through COLOR_0)
    stem = (0.4, tile_uv("royal")[1] + 0.004)
    ch = [7.30, 7.42, 7.7, 8.2, 8.7, 9.05]
    cr = [0.185, 0.225, 0.235, 0.205, 0.160, 0.10]
    green = np.array([0.88, 0.84, 0.70])
    tube(p, [lean(h) for h in ch], cr, 12, "LEAF_palm", [green * k for k in (0.5, 0.8, 1.0, 1.0, 0.72, 0.4)], stem, cap=False)
    k = 15
    for i in range(k):
        t = i / (k - 1)
        az = i * 2.399963 + r.uniform(-0.15, 0.15)
        e0 = math.radians(mix(82, 2, t ** 0.85) + r.uniform(-4, 4))
        bend = math.radians(mix(62, 74, t) + r.uniform(-8, 8))
        L = mix(3.1, 3.5, math.sin(math.pi * t)) * r.uniform(0.94, 1.05)
        b = lean(mix(9.0, 8.62, t)) + vec(math.cos(az), math.sin(az), 0) * mix(0.02, 0.12, t)
        c = np.array([mix(1.0, 0.86, t), mix(1.0, 0.92, t), 0.85]) * mix(1.0, 0.66, t)
        frond(p, r, "royal", b, az, e0, bend, L, 0.62, 7, [(0.50, 0.55, 1.0, 2), (-0.25, 0.45, 0.92, 1)], 0.042, c,
              twist=r.uniform(-0.25, 0.25))
    # unopened spear leaf
    s = lean(9.0)
    tube(p, [s, s + vec(0.02, 0.03, 1.0), s + vec(0.05, 0.05, 1.95)], [0.045, 0.028, 0.004], 5, "LEAF_palm", green, stem, cap=False)
    return p


def palm_small():
    p, r = Prop("palm_small"), random.Random(12)
    stem = (0.4, tile_uv("areca")[1] + 0.004)
    canes = 8
    for i in range(canes):
        a = i * 2.399963
        q = 0.26 * math.sqrt((i + 0.3) / canes)
        b = vec(math.cos(a) * q, math.sin(a) * q, 0)
        h = mix(1.15, 0.35, i / (canes - 1)) * r.uniform(0.9, 1.1)
        out = vec(math.cos(a), math.sin(a), 0)
        top = b + out * (0.05 + 0.22 * q / 0.26 * h) + UP * h
        pts = [b, mix(b, top, 0.5) - out * 0.02, top]
        tube(p, pts, [0.034, 0.028, 0.026], 5, "LEAF_palm", [np.array([0.9, 0.80, 0.5]) * k for k in (0.35, 0.6, 0.75)], stem, cap=False)
        nf = 4 if i < 3 else 3
        for j in range(nf):
            t = j / (nf - 1)
            az = a + (0 if j == 0 else (j * 2.3 + r.uniform(-0.4, 0.4)))
            e0 = math.radians(mix(80, 46, t) + r.uniform(-6, 6))
            bend = math.radians(mix(70, 88, t) + r.uniform(-8, 8))
            L = r.uniform(1.25, 1.6) * (1.0 if i < 5 else 0.86)
            g = r.uniform(0.82, 1.0)
            c = np.array([0.94 * g, 1.0 * g, 0.82 * g]) * mix(1.0, 0.78, t)
            frond(p, r, "areca", top - UP * 0.03 * j, az, e0, bend, L, 0.33, 6, [(0.55, 0.55, 1.0, 2)], 0.013, c,
                  twist=r.uniform(-0.3, 0.3))
    return p


def leaf_core(p, r, P, cols, nrms, closed_u=True):
    """Opaque leafy core from a grid of points P[row][col]; each quad samples a random patch."""
    rows, cc = len(P), len(P[0])
    x0, y0, x1, y1 = tile_uv("dense", 8)
    for i in range(rows - 1):
        for k in range(cc - 1):
            q = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]
            w = 0.62
            u, v = r.uniform(0, 1 - w), r.uniform(0, 1 - w)
            uv = [(mix(x0, x1, u + a * w), mix(y0, y1, v + b * w)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            V = [P[a][b] for a, b in q]
            idx = [0, 1, 2, 3]
            if np.linalg.norm(V[2] - V[3]) < 1e-6:
                idx = [0, 1, 2]
            n = np.cross(V[1] - V[0], V[idx[-1]] - V[0])
            if n @ nrms[q[0][0]][q[0][1]] < 0:
                idx = idx[::-1]
            p.add(V, [idx], "LEAF_shrub", [cols[a][b] for a, b in q], uv, [nrms[a][b] for a, b in q])


def dome(p, r, c, rad, rows, cols, tint, lump=0.06, zmin=-0.75, seed=0):
    """Lumpy clipped-shrub core."""
    ph = [r.uniform(0, TAU) for _ in range(6)]
    P, C, N = [], [], []
    for i in range(rows + 1):
        a, b, d = [], [], []
        el = mix(math.asin(zmin), math.pi / 2, i / rows)
        for k in range(cols + 1):
            az = TAU * k / cols
            q = vec(math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))
            l = 1 + lump * (math.sin(3 * az + ph[0] + 2 * el) + math.sin(2 * az + ph[1] - 3 * el)) * math.cos(el) * 0.6
            v = c + q * rad * l
            a.append(v)
            b.append(tint * mix(0.30, 0.78, smooth(-0.8, 0.7, q[2])))
            d.append(unit(q / rad + UP * 0.15))
        P.append(a), C.append(b), N.append(d)
    leaf_core(p, r, P, C, N)


def surface_cards(p, r, pts, n, size, tiles, tint, centre, tilt=(0.05, 0.85), bow=0.12, zdark=(0.0, 0.6), segs=1, lift=0.0):
    """Cards over sampled surface points [(pos, outward)]."""
    for i in range(n):
        pos, out = pts(i)
        # cards on top are seen from low angles, so they stay flatter to avoid presenting their backs
        nn, up = orient(r, out, r.uniform(*tilt) * (1 - 0.6 * max(0, out[2])), updir=0.8)
        s = size * r.uniform(0.8, 1.2)
        g = r.uniform(0.82, 1.0)
        w = r.uniform(-0.05, 0.05)

        def colf(v):
            k = mix(0.40, 1.0, smooth(zdark[0], zdark[1], v[2])) * mix(0.62, 1.0, smooth(-0.6 * size, 0.35 * size, (v - pos) @ out))
            return np.clip(tint * np.array([1 + w, 1, 1 - w]) * g * k, 0, 1)
        nrmf = lambda v: unit(out * 0.8 + unit(v - centre) * 0.4 + UP * 0.15)
        card(p, "LEAF_shrub", tiles[i % len(tiles)], pos + out * lift, nn, up, s, s, bow, colf, nrmf, segs, r.random() < 0.5)


def shrub_round():
    p, r = Prop("shrub_round"), random.Random(2)
    c, rad = vec(0, 0, 0.50), vec(0.74, 0.74, 0.68)
    tint = np.array([0.52, 0.74, 0.56])
    dome(p, r, c, rad * 0.97, 7, 16, tint, 0.045, -0.735)
    dirs = list(fib(338, -0.66, 1.0))

    def pt(i):
        d = dirs[i]
        return c + d * rad * r.uniform(0.96, 1.0), unit(d / rad)
    surface_cards(p, r, pt, 338, 0.225, ["shrub", "shrub2"], tint * 1.12, c, tilt=(0.05, 0.62), zdark=(-0.05, 0.75))
    return p


def shrub_flower():
    p, r = Prop("shrub_flower"), random.Random(6)
    c, rad = vec(0, 0, 0.42), vec(0.60, 0.56, 0.42)
    tint = np.array([0.66, 0.84, 0.62])
    dome(p, r, c - UP * 0.02, rad * 0.86, 5, 12, tint * 0.85, 0.12, -0.9)
    dirs = list(fib(150, -0.72, 0.98))

    def pt(i):
        d = dirs[i]
        k = 1 + 0.10 * math.sin(5 * d[0] + 1) * math.sin(4 * d[1])
        return c + d * rad * k * r.uniform(0.88, 1.06), unit(d / rad)
    surface_cards(p, r, pt, 150, 0.36, ["shrub", "shrub2"], tint, c, tilt=(0.1, 0.85), zdark=(-0.05, 0.6), segs=2)
    fd = list(fib(62, -0.05, 0.98, 1.0))

    def fp(i):
        d = fd[i]
        k = 1 + 0.10 * math.sin(5 * d[0] + 1) * math.sin(4 * d[1])
        return c + d * rad * k * 1.10, unit(d / rad)
    surface_cards(p, r, fp, 62, 0.31, ["flower"], np.array([1, 1, 1.0]), c, tilt=(0.05, 0.5), zdark=(-0.1, 0.5), segs=1)
    return p


def hedge_1m():
    p, r = Prop("hedge_1m"), random.Random(4)
    H, D = 0.655, 0.27
    tint = np.array([0.98, 1.0, 0.60])
    prof = []  # rounded-top profile (y, z)
    for q in [(-0.92, 0), (-1.0, 0.35), (-0.98, 0.78), (-0.72, 0.97), (0, 1.0), (0.72, 0.97), (0.98, 0.78), (1.0, 0.35), (0.92, 0)]:
        prof.append((q[0] * D, q[1] * H))
    segs = 4
    P, C, N = [], [], []
    c = vec(0, 0, 0.3)
    for i, (y, z) in enumerate(prof):
        a, b, d = [], [], []
        for k in range(segs + 1):
            x = k / segs - 0.5
            l = 1 + 0.035 * math.sin(TAU * x + i * 1.3) + 0.02 * math.sin(2 * TAU * x + i * 2.1)
            a.append(vec(x, y * l, z * (1 + 0.02 * math.sin(TAU * x + i))))
            b.append(tint * mix(0.32, 0.74, smooth(0, H, z)))
            d.append(unit(vec(0, y / D, max(0, z / H - 0.45) * 2.2)))
        P.append(a), C.append(b), N.append(d)
    leaf_core(p, r, P, C, N)
    x0, y0, x1, y1 = tile_uv("dense", 8)
    for sx in (-1, 1):  # end caps, hidden once tiled
        k = 0 if sx < 0 else segs
        V = [P[i][k] for i in range(len(prof))]
        uv = [(mix(x0, x1, v[1] / D * 0.42 + 0.5), mix(y0, y1, v[2] / H * 0.8 + 0.1)) for v in V]
        f = list(range(len(prof)))
        n = np.cross(V[2] - V[0], V[5] - V[0])
        p.add(V, [f if n[0] * sx > 0 else f[::-1]], "LEAF_shrub", [tint * mix(0.28, 0.6, v[2] / H) for v in V], uv,
              [unit(vec(sx, 0, 0.25))] * len(V))
    n = 194
    arc = [(0.0, 0.62), (0.62, 1.30), (1.30, 1.92)]

    def pt(i):
        x = ((i * 0.618034) % 1) - 0.5
        s = ((i * 0.754878 + 0.13) % 1) * 1.88 + 0.02
        if s < 0.62:
            y, z, o = -D, 0.05 + s, vec(0, -1, 0.15)
        elif s < 1.26:
            t = (s - 0.62) / 0.64
            y, z, o = mix(-D, D, t), H, vec(0, mix(-0.5, 0.5, t), 1)
        else:
            y, z, o = D, 0.05 + (1.88 - s), vec(0, 1, 0.15)
        return vec(x, y * 0.98, min(z, H - 0.01)), unit(o)
    surface_cards(p, r, pt, n, 0.215, ["shrub", "shrub2"], tint, c, tilt=(0.05, 0.62), zdark=(-0.1, 0.62))
    # caps for the very ends so a free-standing run looks finished
    def ept(i):
        sx = -1 if i % 2 else 1
        return vec(sx * 0.485, r.uniform(-0.8, 0.8) * D, r.uniform(0.1, 0.92) * H), vec(sx, 0, 0.1)
    surface_cards(p, r, ept, 14, 0.2, ["shrub2"], tint * 0.9, c, tilt=(0.05, 0.5), zdark=(-0.1, 0.62))
    return p


def planter_teal():
    p, r = Prop("planter_teal"), random.Random(17)
    teal, dark, soil = lin(38, 150, 146), lin(24, 104, 102), lin(62, 46, 34)
    prof = [(0.0, 0.0), (0.185, 0.0), (0.20, 0.015), (0.255, 0.30), (0.262, 0.315), (0.292, 0.32), (0.300, 0.33),
            (0.300, 0.385), (0.290, 0.395), (0.262, 0.39), (0.250, 0.345), (0.0, 0.352)]
    cols = [dark, dark] + [teal] * 7 + [dark, soil]
    fin = ["satin"] * 10 + ["rubber"]
    lathe(p, prof, 20, "PROP_paint", cols, fin)
    p.auto_normals(40)
    p.bake_ao(0.35, floor=0.45)
    c, rad = vec(0, 0, 0.74), vec(0.36, 0.35, 0.36)
    tint = np.array([0.84, 0.98, 0.62])
    for i in range(5):
        a = TAU * i / 5
        tube(p, [(math.cos(a) * 0.05, math.sin(a) * 0.05, 0.34), (math.cos(a) * 0.17, math.sin(a) * 0.17, 0.62)], [0.012, 0.007], 4,
             "PROP_paint", lin(84, 66, 44) * 0.6, finish_uv("rubber"), cap=False)
    p.auto_normals(40)
    dome(p, r, c, rad * 0.74, 5, 10, tint * 0.75, 0.10, -0.8)
    dirs = list(fib(160, -0.85, 0.99))

    def pt(i):
        d = dirs[i]
        k = 1 + 0.12 * math.sin(4 * d[0] + 2) * math.sin(5 * d[1] + 1)
        return c + d * rad * k * r.uniform(0.78, 0.98), unit(d / rad)
    surface_cards(p, r, pt, 160, 0.29, ["shrub", "shrub2"], tint, c, tilt=(0.1, 0.85), zdark=(0.30, 0.95), segs=2)
    return p


# ------------------------------------------------------------------------------------------------
# street furniture
# ------------------------------------------------------------------------------------------------
def finish_prop(p, ground=True, **kw):
    p.auto_normals()
    p.bake_ao(ground=ground, **kw)
    return p


def pole_base(p, r, col, finish="satin"):
    lathe(p, [(0, 0), (r * 2.6, 0), (r * 2.6, 0.02), (r * 1.5, 0.026), (r * 1.35, 0.20), (r, 0.24)], 14, "PROP_paint", col, finish)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        lathe(p, [(0.013, 0.02), (0.013, 0.045), (0, 0.05)], 6, "PROP_paint", lin(120, 122, 122), "steel",
              (math.cos(a) * r * 2.1, math.sin(a) * r * 2.1, 0))


def lamp_globe():
    p = Prop("lamp_globe")
    c = lin(186, 192, 190)
    pole_base(p, 0.055, c)
    lathe(p, [(0.055, 0.24), (0.050, 0.9), (0.038, 0.93), (0.035, 3.02), (0.050, 3.04), (0.050, 3.08), (0.035, 3.10),
              (0.045, 3.13), (0.105, 3.165), (0.115, 3.18), (0.115, 3.205), (0.09, 3.21)], 14, "PROP_paint", c, "satin")
    box(p, (0, -0.052, 0.62), (0.06, 0.012, 0.16), "PROP_paint", c * 0.8, "satin")
    finish_prop(p)
    g, R0, zc = [], 0.215, 3.385
    for i in range(11):
        a = mix(-0.98, math.pi / 2, i / 10)
        g.append((R0 * math.cos(a) if i < 10 else 0.0, zc + R0 * math.sin(a)))
    lathe(p, g, 20, "LAMP_globe", (1, 1, 1), (0.5, 0.5))
    return p


def loft(p, rings, mat, col, finish, close=True, caps=True):
    """Skin consecutive rings of equal point count."""
    n = len(rings[0])
    V = [v for ring in rings for v in ring]
    F = []
    for i in range(len(rings) - 1):
        for k in range(n if close else n - 1):
            a, b = i * n + k, i * n + (k + 1) % n
            F.append([a, b, b + n, a + n])
    if caps:
        F += [list(range(n))[::-1], [(len(rings) - 1) * n + k for k in range(n)]]
    c = np.mean(V, 0)
    vol = sum(np.dot(V[f[0]] - c, np.cross(V[f[i]] - c, V[f[i + 1]] - c)) for f in F for i in range(1, len(f) - 1))
    if vol < 0:
        F = [f[::-1] for f in F]
    p.add(V, F, mat, col, finish_uv(finish) if isinstance(finish, str) else finish)


def lamp_street():
    """7 m galvanised column, curved outreach towards the road (-Y) and a cobra-head luminaire."""
    p = Prop("lamp_street")
    c = lin(168, 174, 176)
    lathe(p, [(0, 0), (0.17, 0), (0.17, 0.025), (0.10, 0.03)], 12, "PROP_paint", c * 0.9, "steel")
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        lathe(p, [(0.014, 0.025), (0.014, 0.06), (0, 0.065)], 6, "PROP_paint", c * 0.7, "steel", (math.cos(a) * 0.137, math.sin(a) * 0.137, 0))
    pts, rad = [(0, 0, 0.02), (0, 0, 0.9), (0, 0, 3.0), (0, 0, 5.4)], [0.090, 0.084, 0.068, 0.050]
    for i in range(1, 9):
        a = i / 8 * math.radians(80)
        pts.append((0, -1.25 * (1 - math.cos(a)), 5.4 + 1.42 * math.sin(a)))
        rad.append(mix(0.050, 0.032, i / 8))
    pts.append((0, -1.42, 6.875))
    rad.append(0.031)
    tube(p, pts, rad, 12, "PROP_paint", c, finish_uv("steel"))
    box(p, (0, -0.083, 0.75), (0.09, 0.02, 0.26), "PROP_paint", c * 0.85, "steel", 0.008)
    # head: stations along -Y, (offset, half width, top, bottom)
    rings = []
    for d, w, t, b in [(0, 0.040, 0.040, -0.040), (0.10, 0.062, 0.062, -0.050), (0.24, 0.115, 0.088, -0.050), (0.42, 0.145, 0.092, -0.045),
                       (0.58, 0.130, 0.070, -0.040), (0.68, 0.085, 0.038, -0.034), (0.715, 0.035, 0.005, -0.028)]:
        ring = []
        for k in range(12):
            a = TAU * k / 12
            x, z = math.cos(a), math.sin(a)
            ring.append(vec(x * w, -1.32 - d, 6.88 + d * 0.13 + (z * t if z > 0 else -abs(z) ** 0.6 * -b)))
        rings.append(ring)
    loft(p, rings, "PROP_paint", lin(196, 200, 200), "satin")
    finish_prop(p)
    V, F = [], []
    for i, (q, dz) in enumerate([(1.0, 0.0), (0.93, -0.030), (0.62, -0.060), (0.0, -0.072)]):
        for k in range(14):
            a = TAU * k / 14
            y = -1.77 + math.sin(a) * 0.185 * q
            V.append(vec(math.cos(a) * 0.112 * q, y, 6.840 + (-y - 1.32) * 0.13 + dz))
    for i in range(3):
        for k in range(14):
            a, b = i * 14 + k, i * 14 + (k + 1) % 14
            F.append([a, a + 14, b + 14, b] if i < 2 else [a, a + 14, b])
    p.add(V, F, "LAMP_street", (1, 1, 1), (0.5, 0.5))
    return p


def bench():
    """Hardwood slats on a pair of cast frames; sitter faces -Y."""
    p, r = Prop("bench"), random.Random(3)
    W = 1.65
    iron = lin(44, 50, 50)

    def slat(y, z, tilt, d=0.075):
        g = r.uniform(0.82, 1.12)
        box(p, (0, y, z), (W, d, 0.030), "PROP_paint", lin(150, 100, 60) * g * vec(1, r.uniform(0.94, 1.05), r.uniform(0.9, 1.05)),
            "satin", 0.006, rotx(tilt))
    for y, z, t in [(-0.250, 0.432, 0.38), (-0.168, 0.448, 0.07), (-0.083, 0.447, -0.05), (0.002, 0.441, -0.07), (0.087, 0.437, -0.02)]:
        slat(y, z, t)
    for y, z, t in [(0.190, 0.560, 1.40), (0.212, 0.665, 1.36), (0.236, 0.770, 1.33), (0.262, 0.872, 1.30)]:
        slat(y, z, t, 0.088)
    for x in (-0.62, 0.62):
        u = finish_uv("satin")
        def leg(q, rad):
            tube(p, [(x, a, b) for a, b in q], rad, 4, "PROP_paint", iron, u, square=True, cap=2)
        leg([(-0.27, 0.0), (-0.235, 0.20), (-0.255, 0.405)], 0.026)
        leg([(-0.265, 0.408), (-0.13, 0.424), (0.06, 0.416), (0.165, 0.425)], 0.022)
        leg([(0.29, 0.0), (0.205, 0.22), (0.170, 0.43), (0.225, 0.68), (0.290, 0.91)], 0.026)
        leg([(-0.25, 0.395), (-0.275, 0.55), (-0.235, 0.645), (-0.10, 0.660), (0.215, 0.640)], 0.019)
        for y in (-0.27, 0.29):
            box(p, (x, y, 0.008), (0.075, 0.085, 0.016), "PROP_paint", iron, "satin", 0)
    tube(p, [(-0.62, 0.12, 0.27), (0.62, 0.12, 0.27)], 0.014, 6, "PROP_paint", iron, finish_uv("satin"), cap=False)
    return finish_prop(p, dist=0.5)


def bin():
    """Covered litter bin: ribbed drum, open throat and a domed rain lid."""
    p = Prop("bin")
    g, d, m = lin(40, 96, 72), lin(16, 20, 19), lin(150, 156, 156)
    lathe(p, [(0, 0), (0.205, 0), (0.205, 0.05), (0.185, 0.055)], 20, "PROP_paint", d, "matte")
    lathe(p, [(0.215, 0.05), (0.222, 0.06), (0.222, 0.20), (0.229, 0.207), (0.229, 0.227), (0.222, 0.234), (0.222, 0.56), (0.229, 0.567),
              (0.229, 0.587), (0.222, 0.594), (0.222, 0.72)], 22, "PROP_paint", g, "satin")
    lathe(p, [(0.222, 0.72), (0.236, 0.725), (0.236, 0.752), (0.205, 0.755), (0.195, 0.60), (0, 0.60)], 22, "PROP_paint",
          [m, m, m, d, d], ["steel"] * 3 + ["matte"] * 2)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        tube(p, [(math.cos(a) * 0.212, math.sin(a) * 0.212, 0.74), (math.cos(a) * 0.212, math.sin(a) * 0.212, 0.92)], 0.011, 6,
             "PROP_paint", m, finish_uv("steel"), cap=False)
    lathe(p, [(0, 0.905), (0.225, 0.905), (0.245, 0.900), (0.250, 0.915), (0.235, 0.950), (0.180, 0.995), (0.095, 1.025), (0.030, 1.034),
              (0.026, 1.055), (0, 1.060)], 22, "PROP_paint", [d, g, g, g, g, g, g, m, m], ["matte"] + ["satin"] * 6 + ["steel"] * 2)
    return finish_prop(p, dist=0.35)


def flagpole():
    """9 m tapered pole on a two-step plinth; no flag."""
    p = Prop("flagpole")
    con, white, steel = lin(176, 170, 158), lin(214, 218, 218), lin(170, 174, 176)
    box(p, (0, 0, 0.09), (1.30, 1.30, 0.18), "PROP_paint", con * 0.92, "matte", 0.018)
    box(p, (0, 0, 0.27), (0.86, 0.86, 0.20), "PROP_paint", con, "matte", 0.018)
    lathe(p, [(0.17, 0.365), (0.17, 0.39), (0.10, 0.40), (0.092, 0.52), (0.070, 0.53)], 14, "PROP_paint", steel, "steel")
    lathe(p, [(0.066, 0.45), (0.064, 2.2), (0.058, 4.4), (0.048, 6.6), (0.036, 8.78), (0.050, 8.79), (0.050, 8.83), (0.018, 8.84), (0.018, 8.86)],
          16, "PROP_paint", white, "satin")
    ball = [(0.075 * math.cos(a), 8.925 + 0.075 * math.sin(a)) for a in np.linspace(-1.35, math.pi / 2, 8)]
    ball[-1] = (0, 9.0)
    lathe(p, ball, 14, "PROP_paint", lin(224, 178, 74), "steel")
    box(p, (0, -0.075, 1.30), (0.022, 0.05, 0.16), "PROP_paint", steel, "steel", 0.006)
    box(p, (0, -0.062, 8.72), (0.02, 0.07, 0.05), "PROP_paint", steel, "steel")
    for x in (-0.014, 0.014):
        tube(p, [(x, -0.098, 1.30), (x, -0.108, 5.0), (x, -0.092, 8.72)], 0.0035, 4, "PROP_paint", lin(226, 224, 214), finish_uv("matte"), cap=False)
    return finish_prop(p, dist=0.5)


# ------------------------------------------------------------------------------------------------
# vehicles
# ------------------------------------------------------------------------------------------------
BLACK, RUBBER, CHROME, SILVER = lin(20, 21, 23), lin(26, 26, 27), lin(214, 216, 218), lin(176, 180, 184)
PT = "PROP_paint"


def wheel(p, x, y, r, w, side, sides=20, rim=0.66, spokes=5, steel=False):
    """Tyre with rounded shoulders and a dished rim; `side` = +1 / -1 is the outboard direction."""
    c = (x, y, r)
    q = [(-0.5, 0.70), (-0.48, 0.93), (-0.34, 1.0), (0.34, 1.0), (0.48, 0.93), (0.50, 0.80), (0.46, rim + 0.02)]
    lathe(p, [(b * r, a * w * side) for a, b in q], sides, PT, RUBBER * 0.9, "rubber", c, "x", flip=side < 0)
    lathe(p, [((rim + 0.02) * r, 0.46 * w * side), (rim * r, 0.47 * w * side), ((rim - 0.05) * r, 0.42 * w * side), ((rim - 0.08) * r, 0.18 * w * side),
              (0, 0.14 * w * side)], sides, PT, [SILVER, SILVER, SILVER * 0.7, BLACK * 0.8], ["steel", "steel", "steel", "matte"], c, "x", flip=side < 0)
    if steel:
        lathe(p, [((rim - 0.07) * r, 0.30 * w * side), (0.30 * r, 0.22 * w * side), (0.27 * r, 0.42 * w * side), (0.10 * r, 0.50 * w * side), (0, 0.50 * w * side)],
              sides, PT, [SILVER * 0.8, SILVER * 0.8, SILVER, CHROME], "steel", c, "x", flip=side < 0)
        return
    lathe(p, [(0.15 * r, 0.20 * w * side), (0.14 * r, 0.39 * w * side), (0, 0.41 * w * side)], 10, PT, SILVER, "steel", c, "x", flip=side < 0)
    for i in range(spokes * 2):
        a = TAU * (i // 2) / spokes + (0.17 if i % 2 else -0.17) + 0.3
        a2 = TAU * (i // 2) / spokes + (0.25 if i % 2 else -0.25) + 0.3
        V = []
        for aa, rr, hw, xx in ((a, 0.10 * r, 0.036 * r, 0.385), (a2, (rim - 0.045) * r, 0.052 * r, 0.44)):
            d, t = (math.cos(aa), math.sin(aa)), (-math.sin(aa), math.cos(aa))
            for o, dx in ((-hw, -0.12), (-hw * 0.8, 0), (hw * 0.8, 0), (hw, -0.12)):
                V.append(vec(x + (xx + dx) * w * side, y + d[0] * rr + t[0] * o, r + d[1] * rr + t[1] * o))
        F = [[k, k + 1, k + 5, k + 4] for k in range(3)]
        n = np.cross(V[2] - V[1], V[5] - V[1])
        p.add(V, F if n[0] * side > 0 else [f[::-1] for f in F], PT, SILVER, finish_uv("steel"))


class Car:
    """Monocoque body from two lofted shells: a lower tub and a greenhouse, both superelliptic in plan.

    Stations run along Y (front = -L/2). All panel positions come from `tub(col, z)`, so seams, lamps
    and trim can be draped on the curved skin.
    """

    def __init__(self, p, **k):
        self.p = p
        self.fin = "metallic"
        self.__dict__.update(k)
        self.y0, self.y1 = -self.L / 2, self.L / 2

    # plan inset (metres) as a function of relative height 0..1
    def side_in(self, t):
        return interp(t, [0, 0.10, 0.34, 0.60, 0.72, 0.90, 1.0], self.side_prof)

    def nose(self, t):
        return interp(t, [0, 0.12, 0.30, 0.45, 0.60, 0.85, 1.0], self.nose_prof)

    def tail(self, t):
        return interp(t, [0, 0.12, 0.30, 0.45, 0.60, 0.85, 1.0], self.tail_prof)

    def top(self, y):
        return interp((y - self.y0) / self.L, self.top_u, self.top_z)

    def point(self, c, z):
        """c = ('f', a) front arc angle | ('s', y) side | ('r', a) rear arc angle."""
        kind, v = c
        yt = self.station(c)
        zt = self.top(yt)
        t = clamp((z - self.sill) / (zt - self.sill))
        X = self.W / 2 - self.side_in(t)
        # shoulder / bonnet edge radius
        e = max(0, (t - 0.86) / 0.14)
        rd = self.edge * (1 - math.sqrt(max(0, 1 - e * e)))
        if kind == "s":
            return vec(X - rd, v, z)
        f, D, n, s0 = (self.nose(t), self.Df, self.nf, 1) if kind == "f" else (self.tail(t), self.Dr, self.nr, -1)
        x = (X - rd) * math.sin(v) ** (2 / n)
        k = max(0.0, math.cos(v)) ** (2 / n)
        d = D * (1 - k) + (f + rd) * k  # insets fade out where the arc meets the flank
        return vec(x, self.y0 + d if kind == "f" else self.y1 - d, z)

    def station(self, c):
        kind, v = c
        if kind == "s":
            return v
        D, n = (self.Df, self.nf) if kind == "f" else (self.Dr, self.nr)
        d = D * (1 - max(0.0, math.cos(v)) ** (2 / n))
        return self.y0 + d if kind == "f" else self.y1 - d

    def bottom(self, c):
        z = self.sill if c[0] == "s" else mix(self.lip, self.sill, (c[1] / (math.pi / 2)) ** 3)
        if c[0] == "s":
            for w in (self.wf, self.wr):
                d = abs(c[1] - w)
                if d < self.arch + 1e-6:
                    z = max(z, self.R + math.sqrt(max(0, self.arch ** 2 - d * d)))
        return z

    def columns(self):
        cols = [("f", math.radians(a)) for a in self.fa]
        ys = []
        for w in (self.wf, self.wr):
            ys += [w - self.arch * math.cos(math.pi * i / 10) for i in range(11)]
            ys += [w - self.arch - 0.012, w + self.arch + 0.012]
        ys += self.extra
        lo, hi = self.y0 + self.Df + 0.004, self.y1 - self.Dr - 0.004
        ys = sorted(y for y in ys if lo < y < hi)
        out = []
        for y in ys:
            if not out or y - out[-1] > 0.010:
                out.append(y)
        return cols + [("s", y) for y in out] + [("r", math.radians(a)) for a in self.ra]

    def mirror(self, V, F, mat, col, fin, nrm=None):
        """Add a half (x >= 0) and its reflection."""
        V = [np.asarray(v, float) for v in V]
        uv = finish_uv(fin) if isinstance(fin, str) else fin
        self.p.add(V, F, mat, col, uv)
        c2 = col
        self.p.add([v * vec(-1, 1, 1) for v in V], [f[::-1] for f in F], mat, c2, uv)

    def shell(self):
        cols = self.columns()
        rows = self.rows
        G = []
        for c in cols:
            zb, zt = self.bottom(c), self.top(self.station(c))
            G.append([self.point(c, mix(zb, zt, t)) for t in rows])
        self.G, self.C = G, cols
        by = {}
        for i in range(len(cols) - 1):
            for j in range(len(rows) - 1):
                key = self.paint(cols[i], cols[i + 1], rows[j], rows[j + 1])
                by.setdefault(key, []).append([(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)])
        for (col, fin), quads in by.items():
            V, idx, F = [], {}, []
            for q in quads:
                f = []
                for a in q:
                    if a not in idx:
                        idx[a] = len(V)
                        V.append(G[a[0]][a[1]])
                    f.append(idx[a])
                F.append(f)
            self.mirror(V, F, PT, col, fin)
        # bonnet / boot deck: rungs between mirrored shoulder points, crowned across
        m = 6
        P = []
        for i in range(len(cols)):
            q = G[i][-1]
            row = []
            for k in range(m + 1):
                u = 2 * k / m - 1
                row.append(vec(u * q[0], q[1], q[2] + self.crown * (1 - u * u) * smooth(0, 0.45, min(q[1] - G[0][-1][1], G[-1][-1][1] - q[1]))))
            P.append(row)
        V, F = [], []
        ymid = (self.gb[0] + 0.45, self.gb[1] - 0.45)
        for i in range(len(P) - 1):
            if ymid[0] < P[i][0][1] and P[i + 1][0][1] < ymid[1]:
                continue
            b = len(V)
            V += P[i] + P[i + 1]
            quads = [[b + k, b + k + 1, b + m + 2 + k, b + m + 1 + k] for k in range(m)]
            F += [q[1:] for q in quads] if i == 0 else [q[:3] for q in quads] if i == len(P) - 2 else quads
        self.p.add(V, F, PT, self.col, finish_uv(self.fin))
        # wheel wells and lips
        for w in (self.wf, self.wr):
            pts = [G[i][0] for i, c in enumerate(cols) if c[0] == "s" and abs(c[1] - w) <= self.arch + 0.02]
            V, F = [], []
            for q in pts:
                V += [q, q * vec(0, 1, 1) + vec(q[0] - 0.30, 0, 0)]
            F = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(pts) - 1)]
            self.mirror(V, F, PT, BLACK * 0.6, "matte")
            if self.clad:
                V = []
                for q in pts:
                    d = unit(vec(0, q[1] - w, q[2] - self.R))
                    V += [q + vec(0.004, 0, 0) - d * 0.004, q + vec(0.016, 0, 0) + d * 0.004, q + vec(0.014, 0, 0) + d * 0.045, q + d * 0.052]
                F = [[4 * i + k, 4 * i + k + 1, 4 * i + k + 5, 4 * i + k + 4] for i in range(len(pts) - 1) for k in range(3)]
                a, b, c = (V[i] for i in F[1][:3])
                if np.cross(b - a, c - a)[0] < 0:
                    F = [f[::-1] for f in F]
                self.mirror(V, F, PT, BLACK, "matte")
        # dark inner tub and floor
        ztop, y0, y1 = self.R + self.arch + 0.03, self.wf - self.arch - 0.06, self.wr + self.arch + 0.06
        box(self.p, (0, (y0 + y1) / 2, (0.17 + ztop) / 2), (self.W - 0.62, y1 - y0, ztop - 0.17), PT, BLACK * 0.5, "matte")
        # closed floor pan: also makes back-face shadow maps cast a solid shadow
        X, a = self.W / 2 - 0.05, self.arch + 0.012
        q = [(G[i][0][0] - 0.004, G[i][0][1]) for i in range(1, len(self.fa), 2)] + [(X, self.wf - a), (X - 0.27, self.wf - a), (X - 0.27, self.wf + a),
             (X, self.wf + a), (X, self.wr - a), (X - 0.27, self.wr - a), (X - 0.27, self.wr + a), (X, self.wr + a)]
        q += [(G[i][0][0] - 0.004, G[i][0][1]) for i in range(len(cols) - len(self.ra) + 1, len(cols) - 1, 2)]
        V = [vec(s * x, y, self.sill + 0.004) for x, y in q for s in (-1, 1)]
        F = [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(len(q) - 1) if abs(q[i][1] - q[i + 1][1]) > 1e-4]
        self.p.add(V, F, PT, BLACK * 0.5, finish_uv("matte"))
        self.tree = BVHTree.FromPolygons([tuple(v) for v in self.p.V], self.p.F)

    # ---- greenhouse -----------------------------------------------------------------------------
    def house(self):
        """Columns: windscreen arc, side stations given as (y at belt, y at roof), rear arc."""
        g = self
        fr = [math.radians(a) for a in g.wa]
        cols = [("f", a) for a in fr] + [("s", q) for q in g.pillars] + [("r", a) for a in reversed(fr)]
        rows = [0, 0.09, 0.30, 0.55, 0.78, 0.91, 1.0]

        def pt(c, t, off=0.0):
            xb, xt = g.gw
            X = mix(xb, xt, t ** 1.12) + g.bulge * math.sin(math.pi * t) * 0.6 - off
            n = 4.5
            z_at = lambda y: mix(g.top(clamp(y, g.gb[0], g.gb[1])) - 0.012, g.roof(y), t)
            if c[0] == "s":
                yb, yt = c[1]
                y = mix(yb, yt, t)
                return vec(X, y, z_at(y))
            D = mix(g.gd[0], g.gd[1], t)
            k = 1 if c[0] == "f" else -1
            y0 = mix(g.gb[0], g.gt[0], t) if k > 0 else mix(g.gb[1], g.gt[1], t)
            a = c[1]
            y = y0 + k * (D * (1 - max(0.0, math.cos(a)) ** (2 / n)) - g.bulge * math.sin(math.pi * t) * 0.9 + off)
            return vec(X * math.sin(a) ** (2 / n), y, z_at(y))
        g.gpt = pt
        N, M = len(cols), len(rows)
        glass = [[g.is_glass(i, j, N) for j in range(M - 1)] for i in range(N - 1)]
        G = [[pt(c, t) for t in rows] for c in cols]
        I = [[pt(c, t, 0.014) for t in rows] for c in cols]
        parts = {}

        def put(key, vs):
            parts.setdefault(key, []).append(vs)
        for i in range(N - 1):
            for j in range(M - 1):
                ids = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if glass[i][j]:
                    put("glass", [I[a][b] for a, b in ids])
                    for (da, db), e in (((-1, 0), (3, 0)), ((1, 0), (1, 2)), ((0, -1), (0, 1)), ((0, 1), (2, 3))):
                        a, b = i + da, j + db
                        if a < 0 or a >= N - 1:
                            continue
                        if not (0 <= b < M - 1) or not glass[a][b]:
                            A, B = ids[e[0]], ids[e[1]]
                            put("lip", [G[A[0]][A[1]], G[B[0]][B[1]], I[B[0]][B[1]], I[A[0]][A[1]]])
                elif j == 0 or (g.black_pillar and j <= 4 and g.is_pillar(i, N)):
                    put("trim", [G[a][b] for a, b in ids])
                else:
                    put("body", [G[a][b] for a, b in ids])
        for key, qs in parts.items():
            V = [v for q in qs for v in q]
            F = [[4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3] for i in range(len(qs))]
            mat, col, fin = {"glass": ("VEH_glass", (1, 1, 1), (0.5, 0.5)), "lip": (PT, BLACK * 0.7, "satin"),
                             "trim": (PT, BLACK, "satin"), "body": (PT, g.col, g.fin)}[key]
            g.mirror(V, F, mat, col, fin)
        # roof skin
        m, P = 6, []
        for i in range(N):
            q = G[i][-1]
            P.append([vec(u * q[0], q[1], q[2] + g.rcrown * (1 - abs(u) ** 2.4) * smooth(0, 0.5, min(q[1] - G[0][-1][1], G[-1][-1][1] - q[1])))
                      for u in (2 * k / m - 1 for k in range(m + 1))])
        V = [v for r_ in P for v in r_]
        F = []
        for i in range(N - 1):
            quads = [[i * (m + 1) + k, i * (m + 1) + k + 1, (i + 1) * (m + 1) + k + 1, (i + 1) * (m + 1) + k] for k in range(m)]
            F += [q[1:] for q in quads] if i == 0 else [q[:3] for q in quads] if i == N - 2 else quads
        self.p.add(V, F, PT, g.col, finish_uv(g.fin))

    # ---- draped detail --------------------------------------------------------------------------
    def drape(self, pts, axis="x", w=0.008, col=None, fin="matte", lift=0.003, step=0.10, both=True):
        """Thin strip projected on to the actual skin. axis x: (y, z) side; f / r: (x, z) nose / tail; z: (x, y) deck."""
        o, d = {"x": (lambda a, b: vec(3, a, b), vec(-1, 0, 0)), "f": (lambda a, b: vec(a, -6, b), vec(0, 1, 0)),
                "r": (lambda a, b: vec(a, 6, b), vec(0, -1, 0)), "z": (lambda a, b: vec(a, b, 3), vec(0, 0, -1))}[axis]
        P = []
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            n = max(1, round(math.hypot(a1 - a0, b1 - b0) / step))
            P += [(mix(a0, a1, i / n), mix(b0, b1, i / n)) for i in range(n)]
        P.append(pts[-1])
        q = []
        for a, b in P:
            h = self.tree.ray_cast(Vector(o(a, b)), Vector(d), 9)
            if h[0] is not None:
                q.append(np.array(h[0]) - d * lift)
        V = []
        for i, v in enumerate(q):
            t = unit(q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)])
            s = unit(np.cross(t, -d))
            V += [v + s * w / 2, v - s * w / 2]
        F = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(q) - 1)]
        a, b, c = (V[i] for i in F[0][:3])
        if np.cross(b - a, c - a) @ -d < 0:
            F = [f[::-1] for f in F]
        col = BLACK * 0.5 if col is None else col
        if both:
            self.mirror(V, F, PT, col, fin)
        else:
            self.p.add(V, F, PT, col, finish_uv(fin))

    def seam(self, pts, w=0.008, col=None):
        self.drape(pts, "x", w, col)

    def handle(self, y, z):
        q = self.point(("s", y), z)
        for s in (-1, 1):
            box(self.p, (s * (q[0] + 0.012), y, z), (0.026, 0.17, 0.026), PT, self.col * 0.95, self.fin, 0.008)
            box(self.p, (s * (q[0] - 0.001), y, z - 0.004), (0.006, 0.12, 0.055), PT, BLACK, "matte")

    def mirrors(self, y, z, x, size=(0.19, 0.10, 0.125)):
        for s in (-1, 1):
            rings = []
            for d, k in ((-0.5, 0.55), (-0.38, 0.86), (-0.1, 1.0), (0.42, 0.96), (0.5, 0.86)):
                rings.append([vec(s * (x + size[0] / 2 + math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a)) * size[0] / 2 * k), y + d * size[1],
                                  z + math.copysign(abs(math.sin(a)) ** 0.6, math.sin(a)) * size[2] / 2 * k) for a in (TAU * i / 12 for i in range(12))])
            loft(self.p, rings, PT, self.col, self.fin)
            q = [vec(v[0], v[1] + 0.002, v[2]) for v in rings[-1]]
            m = np.mean(q, 0)
            f = list(range(12))
            n = np.cross(q[1] - q[0], q[3] - q[0])
            self.p.add([m + (v - m) * 0.9 for v in q], [f if n[1] > 0 else f[::-1]], "VEH_glass", (1, 1, 1), (0.5, 0.5))
            box(self.p, (s * (x - 0.01), y + 0.02, z - 0.045), (0.10, 0.045, 0.035), PT, BLACK, "satin", 0.008)

    def plate(self, front, z, tilt=0.0):
        c = ("f" if front else "r", 0.0)
        q = self.point(c, z)
        k = -1 if front else 1
        box(self.p, q + vec(0, k * 0.010, 0), (0.36, 0.020, 0.125), PT, lin(232, 232, 228), "satin", 0.004)
        box(self.p, q + vec(0, k * 0.0215, 0.0), (0.27, 0.002, 0.052), PT, lin(120, 126, 130), "satin")

    def disc_on(self, c, z, r, col, fin, dome=0.008, back=0.003):
        """Small lamp lens seated on the skin."""
        e = 0.02
        q = self.point(c, z)
        c2 = (c[0], c[1] + e)
        t1, t2 = self.point(c2, z) - q, self.point(c, z + 0.02) - q
        n = unit(np.cross(t1, t2))
        if n @ vec(q[0], q[1], 0) < 0:
            n = -n
        s, t = frame(n)
        for sx in (-1, 1):
            V = [(q + n * (dome + back))]
            for rr, h in ((0.7, dome * 0.75), (1.0, 0.0), (1.0, -0.02)):
                V += [q + n * (h + back) + (s * math.cos(a) + t * math.sin(a)) * r * rr for a in (TAU * i / 12 for i in range(12))]
            F = [[0, 1 + i, 1 + (i + 1) % 12] for i in range(12)]
            F += [[1 + k * 12 + i, 13 + k * 12 + i, 13 + k * 12 + (i + 1) % 12, 1 + k * 12 + (i + 1) % 12] for k in range(2) for i in range(12)]
            V = [v * vec(sx, 1, 1) for v in V]
            nn = np.cross(V[1] - V[0], V[2] - V[0])
            if nn @ (n * vec(sx, 1, 1)) < 0:
                F = [f[::-1] for f in F]
            self.p.add(V, F, PT, col, finish_uv(fin))


def bars(p, c, n, dz, size, col, fin):
    for i in range(n):
        box(p, (c[0], c[1], c[2] + i * dz), size, PT, col, fin)


def between(a, b, lo, hi):
    return a >= lo - 1e-6 and b <= hi + 1e-6


HEAD, TAIL, AMBER = lin(225, 230, 234), lin(150, 14, 16), lin(214, 112, 24)


def finish_car(p):
    p.auto_normals(34)
    p.bake_ao(dist=0.75, rays=24, floor=0.30)
    return p


def car_a():
    """Compact four-door saloon in silver."""
    p = Prop("car_a")
    col = lin(168, 174, 180)
    fa, ra = [0, 9, 20, 32, 45, 58, 70, 80, 90], [90, 78, 64, 48, 32, 16, 0]
    d = math.degrees

    def paint(c0, c1, t0, t1):
        if c0[0] == c1[0] == "f":
            a, b = d(c0[1]), d(c1[1])
            if between(a, b, 32, 80) and between(t0, t1, 0.62, 0.86):
                return tuple(lin(74, 80, 88)), "lens"
            if between(a, b, 0, 32) and between(t0, t1, 0.62, 0.76):
                return tuple(BLACK), "satin"
            if between(a, b, 0, 32) and between(t0, t1, 0.10, 0.42):
                return tuple(BLACK), "matte"
            if between(a, b, 45, 70) and between(t0, t1, 0.10, 0.30):
                return tuple(BLACK), "satin"
        if c0[0] == c1[0] == "r":
            a, b = d(c1[1]), d(c0[1])
            if between(a, b, 32, 78) and between(t0, t1, 0.62, 0.86):
                return tuple(TAIL), "lens"
            if t1 <= 0.101:
                return tuple(BLACK), "matte"
        if t1 <= 0.101 and c0[0] == "s":
            return tuple(BLACK), "satin"
        return tuple(col), "metallic"

    c = Car(p, L=4.42, W=1.72, sill=0.20, lip=0.185, R=0.305, arch=0.350, wf=-1.33, wr=1.24, Df=0.50, Dr=0.50, nf=2.9, nr=3.3,
            side_prof=[0.075, 0.035, 0.010, 0.0, 0.012, 0.030, 0.048],
            nose_prof=[0.10, 0.025, 0.0, 0.004, 0.035, 0.10, 0.17], tail_prof=[0.12, 0.03, 0.0, 0.012, 0.02, 0.035, 0.05],
            top_u=[0, 0.05, 0.27, 0.40, 0.72, 0.85, 1.0], top_z=[0.70, 0.755, 0.905, 0.930, 0.965, 1.005, 0.995], edge=0.055, crown=0.045,
            fa=fa, ra=ra, extra=[-0.80, -0.62, -0.25, 0.10, 0.42, 0.75], rows=[0, 0.10, 0.30, 0.42, 0.62, 0.76, 0.86, 0.94, 0.98, 1.0],
            paint=paint, col=col, clad=False, gb=(-1.02, 1.62), gt=(-0.22, 0.98), gd=(0.36, 0.22), gw=(0.79, 0.575), bulge=0.022, rcrown=0.035,
            roof=lambda y: 1.435 + 0.035 * (1 - ((y - 0.30) / 0.70) ** 2) - 0.0, black_pillar=True,
            wa=[0, 14, 28, 44, 60, 76, 90], pillars=[(-0.50, 0.02), (-0.10, 0.08), (0.20, 0.24), (0.27, 0.31), (0.72, 0.60), (1.02, 0.71), (1.18, 0.745)],
            is_glass=None, is_pillar=None)
    # column index map: 0-6 windscreen arc, 7-13 side, 14-20 rear arc
    c.is_glass = lambda i, j, N: (1 <= j <= 4) and (i <= 4 or 7 <= i <= 8 or 10 <= i <= 11 or i >= N - 6)
    c.is_pillar = lambda i, N: i == 9
    c.shell()
    c.house()
    for y in (-1.33, 1.24):
        for s in (-1, 1):
            wheel(p, s * 0.755, y, 0.305, 0.195, s)
    zt = lambda y: c.top(y) - 0.02
    c.seam([(-0.76, zt(-0.76)), (-0.80, 0.70), (-0.80, 0.42), (-0.74, 0.27)])
    c.seam([(0.235, zt(0.2)), (0.25, 0.65), (0.25, 0.27)])
    c.seam([(1.10, zt(1.1)), (1.02, 0.80), (0.86, 0.62), (0.80, 0.45), (0.78, 0.27)])
    c.seam([(-0.74, 0.27), (0.25, 0.27), (0.78, 0.27)])
    c.handle(0.08, 0.80)
    c.handle(0.90, 0.825)
    c.mirrors(-0.60, 0.985, 0.80)
    c.plate(True, 0.46)
    c.plate(False, 0.62)
    q = c.point(("f", 0), 0.62)
    bars(p, (0, q[1] + 0.012, 0.590), 2, 0.034, (0.60, 0.03, 0.010), CHROME, "chrome")
    c.drape([(0.64, -1.00), (0.66, -1.35), (0.60, -1.75), (0.50, -1.97)], "z")
    c.drape([(-0.50, -1.97), (0.0, -2.045), (0.50, -1.97)], "z", both=False)
    c.drape([(0.50, 0.93), (0.49, 0.80), (0.46, 0.575)], "r")
    c.drape([(-0.46, 0.575), (0.46, 0.575)], "r", both=False)
    c.drape([(-0.42, 0.74), (0.42, 0.74)], "r", 0.026, CHROME, "chrome", 0.006, both=False)
    c.drape([(-0.70, 0.36), (0.0, 0.36), (0.68, 0.36)], "x", 0.022, col * 0.72, "metallic", 0.004)
    c.disc_on(("f", math.radians(49)), 0.605, 0.040, CHROME * 0.55, "chrome", dome=0.002, back=0.009)
    c.disc_on(("f", math.radians(49)), 0.605, 0.024, lin(246, 249, 252), "lens", dome=0.004, back=0.013)
    c.drape([(0.57, 0.550), (0.66, 0.556), (0.74, 0.585)], "f", 0.016, lin(248, 250, 252), "lens", 0.008)
    c.disc_on(("f", math.radians(56)), 0.33, 0.034, HEAD * 0.7, "lens", dome=0.003, back=0.007)
    return finish_car(p)


def car_b():
    """Seven-seat family MPV in deep blue."""
    p = Prop("car_b")
    col = lin(26, 66, 128)
    fa, ra = [0, 9, 20, 32, 45, 58, 70, 80, 90], [90, 78, 66, 48, 32, 16, 0]
    d = math.degrees

    def paint(c0, c1, t0, t1):
        if c0[0] == c1[0] == "f":
            a, b = d(c0[1]), d(c1[1])
            if between(a, b, 32, 80) and between(t0, t1, 0.66, 0.86):
                return tuple(lin(74, 80, 88)), "lens"
            if between(a, b, 0, 32) and between(t0, t1, 0.54, 0.80):
                return tuple(BLACK), "satin"
            if between(a, b, 0, 45) and between(t0, t1, 0.10, 0.30):
                return tuple(BLACK), "matte"
        if c0[0] == c1[0] == "r":
            a, b = d(c1[1]), d(c0[1])
            if between(a, b, 48, 90) and between(t0, t1, 0.54, 0.94):
                return tuple(TAIL), "lens"
            if t1 <= 0.101:
                return tuple(BLACK), "matte"
        if t1 <= 0.101:
            return tuple(BLACK), "matte"
        return tuple(col), "metallic"

    c = Car(p, L=4.62, W=1.80, sill=0.24, lip=0.23, R=0.335, arch=0.385, wf=-1.40, wr=1.32, Df=0.50, Dr=0.34, nf=3.0, nr=4.2,
            side_prof=[0.065, 0.025, 0.006, 0.0, 0.010, 0.022, 0.034],
            nose_prof=[0.10, 0.03, 0.0, 0.004, 0.030, 0.085, 0.15], tail_prof=[0.09, 0.015, 0.0, 0.022, 0.035, 0.045, 0.055],
            top_u=[0, 0.05, 0.24, 0.40, 0.80, 1.0], top_z=[0.86, 0.915, 1.035, 1.060, 1.085, 1.095], edge=0.055, crown=0.05,
            fa=fa, ra=ra, extra=[-0.86, -0.62, -0.25, 0.10, 0.45, 0.80], rows=[0, 0.10, 0.30, 0.42, 0.54, 0.66, 0.80, 0.86, 0.94, 0.98, 1.0],
            paint=paint, col=col, clad=True, gb=(-1.20, 2.24), gt=(-0.42, 1.98), gd=(0.36, 0.24), gw=(0.835, 0.665), bulge=0.022, rcrown=0.03,
            roof=lambda y: 1.715 + 0.035 * (1 - ((y - 0.55) / 1.45) ** 2), black_pillar=True,
            wa=[0, 14, 28, 44, 60, 76, 90],
            pillars=[(-0.62, -0.165), (-0.20, 0.02), (0.18, 0.22), (0.25, 0.29), (0.70, 0.72), (1.10, 1.08), (1.17, 1.15), (1.60, 1.45), (1.80, 1.62)],
            is_glass=None, is_pillar=None)
    c.is_glass = lambda i, j, N: (1 <= j <= 4) and (i <= 4 or 7 <= i <= 8 or 10 <= i <= 11 or 13 <= i <= 14 or i >= N - 5)
    c.is_pillar = lambda i, N: i in (9, 12)
    c.shell()
    c.house()
    for y in (-1.40, 1.32):
        for s in (-1, 1):
            wheel(p, s * 0.785, y, 0.335, 0.215, s, sides=18, spokes=5)
    zt = lambda y: c.top(y) - 0.02
    c.seam([(-0.86, zt(-0.86)), (-0.88, 0.75), (-0.88, 0.45), (-0.80, 0.31)])
    c.seam([(0.215, zt(0.2)), (0.23, 0.70), (0.23, 0.31)])
    c.seam([(1.135, zt(1.1)), (1.06, 0.88), (0.90, 0.68), (0.84, 0.50), (0.82, 0.31)])
    c.seam([(-0.80, 0.31), (0.23, 0.31), (0.82, 0.31)])
    c.handle(0.05, 0.90)
    c.handle(0.98, 0.92)
    c.mirrors(-0.74, 1.115, 0.845, (0.20, 0.11, 0.15))
    c.plate(True, 0.54)
    c.plate(False, 0.80)
    q = c.point(("f", 0), 0.72)
    bars(p, (0, q[1] + 0.012, 0.655), 3, 0.052, (0.64, 0.035, 0.014), CHROME, "chrome")
    c.drape([(0.67, -1.18), (0.68, -1.55), (0.60, -1.95), (0.50, -2.08)], "z")
    c.drape([(-0.50, -2.08), (0.0, -2.15), (0.50, -2.08)], "z", both=False)
    c.drape([(0.70, 0.52), (0.70, 0.60), (0.60, 0.98)], "r")
    c.drape([(-0.70, 0.52), (0.70, 0.52)], "r", both=False)
    c.drape([(-0.42, 0.925), (0.42, 0.925)], "r", 0.036, CHROME, "chrome", 0.007, both=False)
    c.drape([(-0.76, 0.42), (0.10, 0.42), (0.80, 0.42)], "x", 0.050, BLACK, "matte", 0.004)
    c.disc_on(("f", math.radians(49)), 0.765, 0.050, CHROME * 0.55, "chrome", dome=0.002, back=0.009)
    c.disc_on(("f", math.radians(49)), 0.765, 0.030, lin(246, 249, 252), "lens", dome=0.004, back=0.013)
    c.drape([(0.61, 0.722), (0.70, 0.728), (0.79, 0.765)], "f", 0.016, lin(248, 250, 252), "lens", 0.008)
    c.disc_on(("f", math.radians(60)), 0.42, 0.036, HEAD * 0.7, "lens", dome=0.003, back=0.007)
    for s in (-1, 1):  # roof rails
        tube(p, [(s * 0.60, -0.05, 1.745), (s * 0.60, 0.05, 1.812), (s * 0.595, 1.35, 1.806), (s * 0.59, 1.48, 1.72)], 0.014, 6, PT, SILVER, finish_uv("steel"))
    box(p, (0, 2.03, 1.722), (1.10, 0.20, 0.028), PT, col, "metallic", 0.012)
    box(p, (0, 2.12, 1.70), (0.34, 0.02, 0.018), PT, TAIL, "lens")
    return finish_car(p)


def van():
    """High-roof commuter van in white."""
    p = Prop("van")
    col = lin(214, 216, 214)
    fa, ra = [0, 9, 20, 32, 45, 58, 70, 80, 90], [90, 78, 66, 48, 32, 16, 0]
    d = math.degrees

    def paint(c0, c1, t0, t1):
        if c0[0] == c1[0] == "f":
            a, b = d(c0[1]), d(c1[1])
            if between(a, b, 32, 80) and between(t0, t1, 0.50, 0.74):
                return tuple(lin(74, 80, 88)), "lens"
            if between(a, b, 0, 32) and between(t0, t1, 0.50, 0.66):
                return tuple(BLACK), "satin"
            if between(a, b, 0, 45) and between(t0, t1, 0.08, 0.28):
                return tuple(BLACK), "matte"
        if c0[0] == c1[0] == "r":
            a, b = d(c1[1]), d(c0[1])
            if between(a, b, 48, 90) and between(t0, t1, 0.50, 0.90):
                return tuple(TAIL), "lens"
            if t1 <= 0.281:
                return tuple(BLACK * 1.6), "matte"
        if t1 <= 0.081:
            return tuple(BLACK), "matte"
        return tuple(col), "gloss"

    c = Car(p, L=4.95, W=1.88, fin="gloss", sill=0.26, lip=0.24, R=0.335, arch=0.385, wf=-1.50, wr=1.28, Df=0.46, Dr=0.24, nf=3.2, nr=5.0,
            side_prof=[0.05, 0.018, 0.004, 0.0, 0.004, 0.010, 0.016],
            nose_prof=[0.08, 0.02, 0.0, 0.01, 0.045, 0.12, 0.20], tail_prof=[0.03, 0.0, 0.0, 0.03, 0.035, 0.04, 0.045],
            top_u=[0, 0.04, 0.14, 0.30, 1.0], top_z=[0.99, 1.04, 1.15, 1.195, 1.195], edge=0.030, crown=0.05,
            fa=fa, ra=ra, extra=[-1.02, -0.78, -0.35, 0.10, 0.5, 0.80, 1.80], rows=[0, 0.08, 0.28, 0.42, 0.50, 0.66, 0.74, 0.90, 0.97, 1.0],
            paint=paint, col=col, clad=False, gb=(-2.08, 2.435), gt=(-1.18, 2.30), gd=(0.34, 0.24), gw=(0.918, 0.775), bulge=0.030, rcrown=0.045,
            roof=lambda y: 2.02 + 0.05 * (1 - ((y - 0.55) / 1.75) ** 2), black_pillar=False,
            wa=[0, 14, 28, 44, 60, 76, 90],
            pillars=[(-1.62, -0.925), (-1.05, -0.78), (-0.72, -0.66), (-0.62, -0.56), (0.02, 0.04), (0.45, 0.46), (0.54, 0.55), (1.05, 1.06), (1.56, 1.55), (1.65, 1.64),
                     (2.06, 1.98)],
            is_glass=None, is_pillar=None)
    c.is_glass = lambda i, j, N: (1 <= j <= 3 or (j == 4 and i <= 4)) and (i <= 4 or 7 <= i <= 8 or 10 <= i <= 11 or 13 <= i <= 14 or i == 16 or i >= N - 5)
    c.is_pillar = lambda i, N: False
    c.shell()
    c.house()
    for y in (-1.50, 1.28):
        for s in (-1, 1):
            wheel(p, s * 0.825, y, 0.335, 0.205, s, steel=True)
    zt = lambda y: c.top(y) - 0.012
    c.seam([(-1.04, 0.68), (-1.03, 0.45), (-0.98, 0.34)])
    c.seam([(-0.67, zt(-0.6)), (-0.66, 0.7), (-0.66, 0.34)])
    c.seam([(-0.98, 0.34), (-0.66, 0.34), (0.50, 0.34)])
    c.seam([(0.50, zt(0.5)), (0.50, 0.75), (0.50, 0.34)])
    c.seam([(0.52, 1.02), (2.05, 1.02)], 0.022, BLACK)
    c.handle(-0.82, 0.96)
    c.handle(-0.52, 0.96)
    c.mirrors(-1.62, 1.33, 0.94, (0.17, 0.10, 0.24))
    c.plate(True, 0.50)
    c.plate(False, 0.72)
    q = c.point(("f", 0), 0.78)
    bars(p, (0, q[1] + 0.012, 0.775), 2, 0.055, (0.62, 0.035, 0.016), CHROME, "chrome")
    c.drape([(0.72, 0.42), (0.72, 1.10)], "r")
    c.drape([(-0.72, 0.47), (0.72, 0.47)], "r", both=False)
    c.drape([(-0.34, 0.86), (0.34, 0.86)], "r", 0.045, CHROME, "chrome", 0.006, both=False)
    c.drape([(-0.62, 0.965), (0.0, 1.0), (0.62, 0.965)], "f", both=False)
    c.disc_on(("f", math.radians(49)), 0.775, 0.052, CHROME * 0.55, "chrome", dome=0.002, back=0.009)
    c.disc_on(("f", math.radians(49)), 0.775, 0.030, lin(246, 249, 252), "lens", dome=0.004, back=0.013)
    c.drape([(0.62, 0.725), (0.72, 0.730), (0.82, 0.760)], "f", 0.016, lin(248, 250, 252), "lens", 0.008)
    box(p, (0, 2.42, 0.40), (1.55, 0.14, 0.10), PT, BLACK * 1.6, "matte", 0.02)
    for x in (-0.28, 0.28):  # wipers
        q0, q1 = c.gpt(("f", math.radians(12)), 0.10), c.gpt(("f", math.radians(12)), 0.34)
        tube(p, [(x - 0.22, q0[1] - 0.022, q0[2]), (x + 0.24, q1[1] - 0.024, q1[2])], 0.008, 4, PT, BLACK, finish_uv("matte"))
    return finish_car(p)


# ---- jeepney ------------------------------------------------------------------------------------
# livery atlas regions, pixels of 1024 x 512, y down
LIV = {"side": (0, 0, 1024, 224), "header": (0, 232, 1024, 72), "hood": (0, 312, 384, 120), "visor": (392, 312, 512, 88),
       "back": (0, 440, 512, 72), "stripe": (520, 440, 384, 72), "white": (936, 440, 80, 64), "blue": (936, 312, 80, 60)}


def make_livery():
    """Hand-painted style jeepney art: sweeping bands, pinstripes, sunbursts. No lettering."""
    S = 3
    im = Image.new("RGB", (1024 * S, 512 * S), (24, 58, 128))
    d = ImageDraw.Draw(im)
    navy, red, gold, cream, sky, org = (18, 44, 104), (176, 26, 34), (238, 178, 44), (244, 236, 214), (62, 142, 204), (226, 98, 32)

    def poly(reg, pts, col):
        x, y, w, h = LIV[reg]
        d.polygon([((x + clamp(a) * w) * S, (y + clamp(b) * h) * S) for a, b in pts], fill=col)

    def rect(reg, x0, y0, x1, y1, col):
        poly(reg, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col)

    def band(reg, top, bot, col, n=90, x0=0.0, x1=1.0):
        xs = [mix(x0, x1, i / n) for i in range(n + 1)]
        poly(reg, [(x, top(x)) for x in xs] + [(x, bot(x)) for x in reversed(xs)], col)

    def sun(reg, cx, cy, r, asp, rays=16):
        for k in range(rays * 2):
            a0, a1 = TAU * k / (rays * 2), TAU * (k + 1) / (rays * 2)
            if k % 2 == 0:
                poly(reg, [(cx, cy), (cx + math.cos(a0) * r * asp, cy + math.sin(a0) * r), (cx + math.cos(a1) * r * asp, cy + math.sin(a1) * r)], gold)
        for q, c in ((0.62, cream), (0.54, red), (0.36, gold), (0.24, org)):
            poly(reg, [(cx + math.cos(TAU * i / 40) * r * q * asp, cy + math.sin(TAU * i / 40) * r * q) for i in range(40)], c)

    # side panel
    rect("side", 0, 0, 1, 1, navy)
    rect("side", 0, 0, 1, 0.07, cream)
    rect("side", 0, 0.07, 1, 0.12, red)
    wave = lambda x, a, b: a + b * math.sin(TAU * (x * 0.9 + 0.05)) + 0.10 * (x - 0.5)
    band("side", lambda x: wave(x, 0.40, 0.12), lambda x: wave(x, 0.72, 0.09), cream)
    band("side", lambda x: wave(x, 0.425, 0.12), lambda x: wave(x, 0.53, 0.112), red)
    band("side", lambda x: wave(x, 0.55, 0.11), lambda x: wave(x, 0.61, 0.104), org)
    band("side", lambda x: wave(x, 0.63, 0.10), lambda x: wave(x, 0.695, 0.092), gold)
    band("side", lambda x: wave(x, 0.755, 0.088), lambda x: wave(x, 0.78, 0.086), sky)
    band("side", lambda x: wave(x, 0.345, 0.125), lambda x: wave(x, 0.365, 0.123), gold)
    asp = 224 / 1024
    for cx in (0.42,):
        poly("side", [(cx + math.cos(TAU * i / 48) * 0.40 * asp, 0.55 + math.sin(TAU * i / 48) * 0.40) for i in range(48)], navy)
        sun("side", cx, 0.55, 0.37, asp)
    for x in np.arange(0.02, 1.0, 0.04):  # scalloped border
        poly("side", [(x + math.cos(math.pi * i / 12) * 0.016, 0.125 + math.sin(math.pi * i / 12) * 0.07) for i in range(13)], gold)
    rect("side", 0, 0.93, 1, 1, red)
    rect("side", 0, 0.905, 1, 0.93, cream)
    # header band: diamonds
    rect("header", 0, 0, 1, 1, red)
    rect("header", 0, 0.0, 1, 0.12, gold)
    rect("header", 0, 0.88, 1, 1, gold)
    for i in range(24):
        c = (i + 0.5) / 24
        poly("header", [(c - 0.019, 0.5), (c, 0.20), (c + 0.019, 0.5), (c, 0.80)], cream)
        poly("header", [(c - 0.011, 0.5), (c, 0.33), (c + 0.011, 0.5), (c, 0.67)], navy if i % 2 else org)
    # bonnet side: speed bands
    rect("hood", 0, 0, 1, 1, navy)
    for k, c in enumerate((red, org, gold, cream, sky)):
        band("hood", lambda x: 0.20 + 0.13 * k + 0.22 * (1 - x) ** 2, lambda x: 0.31 + 0.13 * k + 0.22 * (1 - x) ** 2, c)
    # visor: blank destination board framed with rays
    rect("visor", 0, 0, 1, 1, navy)
    for i in range(20):
        if i % 2 == 0:
            a0, a1 = math.pi * i / 20, math.pi * (i + 1) / 20
            poly("visor", [(0.5, 1.0), (clamp(0.5 - math.cos(a0) * 1.2), 1.0 - math.sin(a0) * 1.9), (clamp(0.5 - math.cos(a1) * 1.2), 1.0 - math.sin(a1) * 1.9)], gold if i % 4 else org)
    rect("visor", 0.24, 0.22, 0.76, 0.80, red)
    rect("visor", 0.25, 0.27, 0.75, 0.75, cream)
    for cx in (0.12, 0.88):
        sun("visor", cx, 0.55, 0.36, 88 / 512, 10)
    rect("back", 0, 0, 1, 1, navy)
    for k, c in enumerate((red, gold, cream, sky)):
        rect("back", 0, 0.18 + 0.17 * k, 1, 0.30 + 0.17 * k, c)
    rect("stripe", 0, 0, 1, 1, cream)
    rect("stripe", 0, 0.18, 1, 0.50, red)
    rect("stripe", 0, 0.58, 1, 0.72, gold)
    rect("stripe", 0, 0.78, 1, 0.86, navy)
    rect("white", 0, 0, 1, 1, (236, 232, 220))
    rect("blue", 0, 0, 1, 1, navy)
    return save(im.resize((1024, 512), Image.LANCZOS), "livery.png", optimize=True)


def liv(reg, u, v):
    x, y, w, h = LIV[reg]
    return ((x + 2 + clamp(u) * (w - 4)) / 1024, 1 - (y + 2 + (1 - clamp(v)) * (h - 4)) / 512)


def sheet(p, grid, mat, col, uv, out):
    """Quad sheet from grid[i][j]; uv[i][j] or a constant; oriented so the first normal follows `out`."""
    n, m = len(grid), len(grid[0])
    V = [np.asarray(v, float) for row in grid for v in row]
    F = [[i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1] for i in range(n - 1) for j in range(m - 1)]
    t = sum(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) for f in F)
    if t @ np.asarray(out, float) < 0:
        F = [f[::-1] for f in F]
    p.add(V, F, mat, col, [q for row in uv for q in row] if isinstance(uv, list) else uv)


def jeepney():
    """Classic long-body Philippine jeepney: stainless nose, open sides, painted panels."""
    p = Prop("jeepney")
    J, chrome, gl = "JEEP_livery", finish_uv("chrome"), finish_uv("gloss")
    white, blue = liv("white", 0.5, 0.5), liv("blue", 0.5, 0.5)
    W, yf, yb = 0.94, -0.95, 2.72          # half width, firewall, tail
    floor, sill, belt, head, eave = 0.66, 0.50, 1.30, 1.93, 2.17
    R, arch, wf, wr = 0.385, 0.47, -1.78, 1.50
    red, seat = lin(170, 30, 34), lin(126, 34, 30)
    # --- lower side panels, slightly barrelled, cut over the rear wheel
    ys = sorted([yf, -0.6, -0.2, 0.25, 0.7, 2.35, yb] + [wr - arch * math.cos(math.pi * i / 10) for i in range(11)] + [wr - arch - 0.01, wr + arch + 0.01])
    rows = [0, 0.18, 0.4, 0.6, 0.8, 1.0]

    def px(z):
        t = (z - sill) / (belt - sill)
        return W - 0.075 * max(0, 0.45 - t) ** 2 / 0.2 - 0.012 * t

    for s in (-1, 1):
        grid, uv, ins = [], [], []
        for y in ys:
            d = abs(y - wr)
            z0 = R + math.sqrt(max(0, arch ** 2 - d * d)) if d < arch + 1e-6 else sill
            zs = [mix(z0, belt, t) for t in rows]
            grid.append([vec(s * px(z), y, z) for z in zs])
            uv.append([liv("side", (y - yf) / (yb - yf), (z - sill) / (belt - sill)) for z in zs])
            ins.append([vec(s * (px(z) - 0.03), y, z) for z in (max(z0, floor), belt)])
        sheet(p, grid, J, (1, 1, 1), uv, (s, 0, 0))
        sheet(p, ins, PT, lin(196, 188, 170), gl, (-s, 0, 0))
        wl = [g[0] for g, y in zip(grid, ys) if abs(y - wr) <= arch + 0.012]
        sheet(p, [[q, q * vec(0, 1, 1) + vec(s * (W - 0.36), 0, 0)] for q in wl], PT, BLACK * 0.6, finish_uv("matte"), (0, 0, -1))
        lip = []
        for q in wl:  # stainless wheel-arch moulding
            d = unit(vec(0, q[1] - wr, q[2] - R))
            lip.append([q - d * 0.002 + vec(s * 0.002, 0, 0), q + vec(s * 0.020, 0, 0) + d * 0.004, q + vec(s * 0.016, 0, 0) + d * 0.045, q + d * 0.050])
        sheet(p, lip, PT, CHROME, chrome, (s, 0, 0.2))
        # belt and sill mouldings, header
        box(p, (s * (W - 0.012), (yf + yb) / 2, belt), (0.060, yb - yf, 0.045), PT, CHROME, "chrome", 0.012)
        hy = np.linspace(yf - 0.05, yb, 7)
        sheet(p, [[vec(s * (W - 0.012), y, head), vec(s * (W + 0.004), y, (head + eave) / 2), vec(s * (W - 0.004), y, eave)] for y in hy], J, (1, 1, 1),
              [[liv("header", i / 6, k / 2) for k in range(3)] for i in range(7)], (s, 0, 0))
        sheet(p, [[vec(s * (W - 0.045), y, head), vec(s * (W - 0.045), y, eave)] for y in hy], PT, lin(196, 188, 170), gl, (-s, 0, 0))
        box(p, (s * (W - 0.026), (yf + yb) / 2, head), (0.050, yb - yf + 0.06, 0.035), PT, CHROME, "chrome")
        for y in (yf + 0.03, -0.30, 0.32, 0.94, 1.56, 2.18, yb - 0.03):  # window posts
            box(p, (s * (W - 0.028), y, (belt + head) / 2), (0.036, 0.050, head - belt), PT, CHROME, "chrome")
        tube(p, [(s * (W - 0.03), yf + 0.05, 1.52), (s * (W - 0.03), yb - 0.05, 1.52)], 0.011, 5, PT, CHROME, chrome, cap=False)
        # running board, side step
        box(p, (s * (W - 0.02), -0.05, 0.43), (0.24, 1.75, 0.035), PT, SILVER, "steel", 0.010)
        for y in (-0.7, 0.55):
            box(p, (s * (W - 0.10), y, 0.47), (0.05, 0.05, 0.10), PT, BLACK, "matte")
        # passenger benches and hand rails
        box(p, (s * 0.67, 1.28, 0.98), (0.40, 2.66, 0.10), PT, seat, "satin", 0.03)
        box(p, (s * 0.67, 1.28, 0.80), (0.34, 2.66, 0.26), PT, lin(150, 146, 136), "satin")
        box(p, (s * 0.875, 1.28, 1.20), (0.05, 2.66, 0.26), PT, seat, "satin", 0.02)
        tube(p, [(s * 0.34, yf + 0.55, 2.10), (s * 0.34, yb - 0.1, 2.10)], 0.013, 6, PT, CHROME, chrome, cap=False)
        box(p, (s * 0.42, -0.48, 1.02), (0.52, 0.44, 0.12), PT, seat, "satin", 0.03)
        box(p, (s * 0.42, -0.26, 1.28), (0.50, 0.10, 0.48), PT, seat, "satin", 0.03)
    # --- floor, chassis, firewall, roof
    box(p, (0, (yf + yb) / 2, floor - 0.02), (2 * W - 0.08, yb - yf, 0.04), PT, lin(92, 94, 96), "steel")
    box(p, (0, 0.35, 0.50), (0.90, 4.6, 0.20), PT, BLACK * 0.7, "matte")
    box(p, (0, yf + 0.03, 1.00), (2 * W - 0.05, 0.05, 0.70), PT, lin(18, 44, 104), "gloss")
    ry = [yf - 0.42, yf - 0.36, yf - 0.05, 0.4, 1.8, yb, yb + 0.10, yb + 0.14]
    rz = [-0.045, 0.0, 0.022, 0.035, 0.030, 0.012, -0.004, -0.040]
    us = [-1, -0.97, -0.86, -0.5, 0, 0.5, 0.86, 0.97, 1]
    zc = lambda u: eave + 0.115 * (1 - abs(u) ** 3.2)
    sheet(p, [[vec(u * (W + 0.03), y, zc(u) + dz) for u in us] for y, dz in zip(ry, rz)], J, (1, 1, 1), white, (0, 0, 1))
    sheet(p, [[vec(u * (W + 0.02), y, zc(u) - 0.035) for u in us[1:-1:2]] for y in (ry[0] + 0.02, 0.5, ry[-1] - 0.02)], PT, lin(206, 198, 178), finish_uv("satin"), (0, 0, -1))
    for s in (-1, 1):
        box(p, (s * (W + 0.022), (ry[0] + ry[-1]) / 2, eave + 0.004), (0.030, ry[-1] - ry[0], 0.030), PT, CHROME, "chrome", 0.008)
    # roof rack
    for s in (-1, 1):
        tube(p, [(s * 0.72, 0.30, 2.25), (s * 0.72, 0.30, 2.385), (s * 0.72, 2.45, 2.385), (s * 0.72, 2.45, 2.25)], 0.013, 5, PT, CHROME, chrome)
    for y in np.linspace(0.30, 2.45, 5):
        tube(p, [(-0.72, y, 2.385), (0.72, y, 2.385)], 0.011, 5, PT, CHROME, chrome, cap=False)
    # --- windscreen: two flat panes in a stainless frame, sun visor board above
    zb, zt = 1.36, 1.97
    yw = lambda z: yf - 0.10 + (z - zb) * 0.10
    for s in (-1, 1):
        q = [vec(s * a, yw(z) - (0.05 if a < 0.1 else 0), z) for a, z in ((0.035, zb), (0.84, zb), (0.84, zt), (0.035, zt))]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        p.add(q, [[0, 1, 2, 3] if n[1] < 0 else [3, 2, 1, 0]], "VEH_glass", (1, 1, 1), (0.5, 0.5))
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            tube(p, [q[a], q[b]], 0.021, 5, PT, CHROME, chrome)
        sheet(p, [[vec(s * 0.86, yf - 0.10, z), vec(s * (W - 0.02), yf, z)] for z in (belt - 0.02, 2.0)], J, (1, 1, 1), blue, (s, -1, 0))
        tube(p, [(s * 0.40, yw(1.40) - 0.045, 1.40), (s * 0.62, yw(1.70) - 0.045, 1.70)], 0.007, 4, PT, BLACK, finish_uv("matte"))
    sheet(p, [[vec(x, yf - 0.40 - 0.03 * (1 - (x / W) ** 2), z) for z in (1.99, 2.20)] for x in np.linspace(-W, W, 7)], J, (1, 1, 1),
          [[liv("visor", i / 6, k) for k in range(2)] for i in range(7)], (0, -1, 0))
    sheet(p, [[vec(x, yf - 0.38 - 0.03 * (1 - (x / W) ** 2), z) for z in (1.99, 2.20)] for x in np.linspace(-W, W, 3)], PT, BLACK, finish_uv("satin"), (0, 1, 0))
    box(p, (0, yf - 0.42, 1.985), (2 * W + 0.02, 0.05, 0.028), PT, CHROME, "chrome", 0.008)
    for s in (-1, 1):
        sheet(p, [[vec(s * W, y, z) for z in (1.99, eave)] for y in (yf - 0.40, yf - 0.05)], J, (1, 1, 1), blue, (s, 0, 0))
    for i in range(7):  # marker lamps along the roof edge
        x = (i - 3) * 0.26
        lathe(p, [(0.030, 0), (0.028, 0.025), (0.016, 0.042), (0, 0.047)], 8, PT, [AMBER, lin(60, 150, 80), TAIL][i % 3], "lens", (x, yf - 0.30, eave + 0.105 - 0.05 * abs(i - 3) / 3 * 0.6))
    # --- bonnet
    yn = -2.36
    hy = [yf - 0.02, -1.35, -1.80, -2.15, yn + 0.03, yn]
    prof = [(1.0, 0.62), (1.0, 0.90), (0.985, 1.05), (0.90, 1.145), (0.70, 1.195), (0.35, 1.22), (0, 1.228)]
    prof = prof + [(-a, b) for a, b in prof[-2::-1]]
    H = []
    for k, y in enumerate(hy):
        t = (y - hy[0]) / (yn - hy[0])
        w, dz = mix(0.60, 0.40, t ** 1.1), mix(0.10, -0.02, t) - (0.02 if k == 5 else 0)
        H.append([vec(a * (w - (0.02 if k == 5 else 0)), y, z + dz * (z - 0.62) / 0.6) for a, z in prof])
    sheet(p, [h[2:-2] for h in H], J, (1, 1, 1), [[white for _ in prof[2:-2]] for y in hy], (0, 0, 1))
    for s, sl in ((1, slice(0, 3)), (-1, slice(-3, None))):
        sheet(p, [h[sl] for h in H], J, (1, 1, 1), [[liv("hood", (hy[0] - y) / (hy[0] - yn), (z - 0.62) / 0.45) for a, z in prof[sl]] for y in hy], (s, 0, 0))
        for i in range(6):  # louvres
            y = -1.22 - i * 0.085
            t = (y - hy[0]) / (yn - hy[0])
            box(p, (s * (mix(0.60, 0.40, t ** 1.1) + 0.006), y, 0.86), (0.020, 0.032, 0.20), PT, CHROME, "chrome")
        tube(p, [(s * 0.30, yf - 0.10, 1.355), (s * 0.24, -1.8, 1.285), (s * 0.19, yn + 0.04, 1.200)], 0.012, 5, PT, CHROME, chrome)
        # air horns on the bonnet
        lathe(p, [(0.012, 0), (0.014, -0.16), (0.030, -0.23), (0.052, -0.26), (0.046, -0.262), (0.010, -0.20)], 8, PT, CHROME, "chrome", (s * 0.10, -1.48, 1.335), "y", flip=True)
    # bonnet ornament: a plain chrome fin
    box(p, (0, yn + 0.22, 1.245), (0.018, 0.26, 0.06), PT, CHROME, "chrome", 0.006)
    # grille shell
    gx, g0, g1, gy = 0.43, 0.60, 1.21, yn - 0.02
    box(p, (0, gy + 0.045, (g0 + g1) / 2), (2 * gx - 0.10, 0.03, g1 - g0 - 0.08), PT, BLACK * 0.5, "matte")
    for s in (-1, 1):
        box(p, (s * (gx - 0.035), gy, (g0 + g1) / 2), (0.07, 0.11, g1 - g0), PT, CHROME, "chrome", 0.018)
    for z, h in ((g1 - 0.03, 0.09), (g0 + 0.02, 0.07)):
        box(p, (0, gy, z), (2 * gx, 0.11, h), PT, CHROME, "chrome", 0.018)
    for i in range(9):
        box(p, ((i - 4) * 0.078, gy + 0.005, (g0 + g1) / 2 - 0.01), (0.026, 0.05, g1 - g0 - 0.10), PT, CHROME, "chrome")
    lathe(p, [(0.085, 0), (0.080, -0.02), (0.055, -0.028), (0.050, -0.040), (0, -0.045)], 14, PT, [CHROME, red, CHROME, CHROME], ["chrome", "gloss", "chrome", "chrome"],
          (0, gy - 0.02, 0.93), "y", flip=True)
    # --- front wings: swept sheets over the wheels
    for s in (-1, 1):
        g = []
        pf = [(-2.32, 0.70), (-2.24, 0.84), (-2.10, 0.925), (-1.90, 0.965), (-1.65, 0.955), (-1.42, 0.86), (-1.25, 0.70), (-1.08, 0.54), (-0.93, 0.46)]
        for y, z in pf:
            t = clamp((y + 2.36) / 1.4)
            wi = mix(0.40, 0.60, t)
            g.append([vec(s * wi, y, z + 0.02), vec(s * mix(wi, 0.90, 0.5), y, z + 0.018), vec(s * 0.875, y, z), vec(s * 0.905, y + 0.004, z - 0.03), vec(s * 0.90, y + 0.01, z - 0.10)])
        sheet(p, g, J, (1, 1, 1), blue, (0, 0, 1))
        sheet(p, [[r_[0] - UP * 0.02, r_[2] - UP * 0.025] for r_ in g], PT, BLACK * 0.6, finish_uv("matte"), (0, 0, -1))
        tube(p, [r_[3] + vec(s * 0.004, 0, -0.03) for r_ in g], 0.012, 5, PT, CHROME, chrome)
        box(p, (s * 0.50, -1.45, 0.60), (0.03, 1.55, 0.26), PT, BLACK * 0.6, "matte")
        # head lamp in a chrome bucket on the wing
        c = (s * 0.63, -2.20, 1.055)
        lathe(p, [(0.0, 0.16), (0.06, 0.145), (0.10, 0.08), (0.112, 0.0), (0.112, -0.03), (0.098, -0.036)], 16, PT, CHROME, "chrome", c, "y", flip=True)
        lathe(p, [(0.098, -0.030), (0.080, -0.044), (0.045, -0.054), (0, -0.058)], 16, PT, [HEAD, HEAD, lin(250, 250, 246)], "lens", c, "y", flip=True)
        lathe(p, [(0.036, 0.05), (0.040, 0.0), (0.036, -0.02), (0, -0.034)], 10, PT, [CHROME, CHROME, AMBER], ["chrome", "chrome", "lens"], (s * 0.815, -2.17, 0.985), "y", flip=True)
        # mirrors
        tube(p, [(s * 0.90, yf - 0.05, 1.42), (s * 1.06, yf - 0.20, 1.47), (s * 1.07, yf - 0.20, 1.66)], 0.010, 5, PT, CHROME, chrome)
        box(p, (s * 1.08, yf - 0.20, 1.64), (0.15, 0.035, 0.24), PT, CHROME, "chrome", 0.012)
        box(p, (s * 1.08, yf - 0.180, 1.64), (0.12, 0.004, 0.21), "VEH_glass", (1, 1, 1), (0.5, 0.5))
    # bumper and guard
    box(p, (0, -2.52, 0.56), (1.74, 0.09, 0.17), PT, CHROME, "chrome", 0.025)
    for s in (-1, 1):
        box(p, (s * 0.34, -2.40, 0.55), (0.08, 0.24, 0.10), PT, BLACK, "matte")
        box(p, (s * 0.34, -2.575, 0.60), (0.055, 0.04, 0.28), PT, CHROME, "chrome", 0.012)
        lathe(p, [(0.0, 0.05), (0.052, 0.03), (0.058, 0.0), (0.052, -0.006), (0, -0.018)], 10, PT, [CHROME, CHROME, CHROME, lin(238, 206, 120)],
              ["chrome"] * 3 + ["lens"], (s * 0.58, -2.545, 0.715), "y", flip=True)
    box(p, (0, -2.572, 0.56), (0.36, 0.015, 0.125), PT, lin(232, 232, 228), "satin")
    # --- tail: entry between two painted panels, step and rails
    for s in (-1, 1):
        sheet(p, [[vec(s * x, yb, z) for z in (0.50, 0.9, belt)] for x in (0.34, 0.66, px(1.0))], J, (1, 1, 1),
              [[liv("back", u, v) for v in (0, 0.5, 1)] for u in (0, 0.5, 1)], (0, 1, 0))
        sheet(p, [[vec(s * x, yb - 0.03, z) for z in (floor, belt)] for x in (0.34, px(1.0))], PT, lin(196, 188, 170), gl, (0, -1, 0))
        box(p, (s * 0.63, yb, belt), (0.62, 0.06, 0.045), PT, CHROME, "chrome", 0.012)
        tube(p, [(s * 0.34, yb + 0.03, 0.62), (s * 0.34, yb + 0.05, 1.3), (s * 0.34, yb + 0.02, 2.14)], 0.016, 6, PT, CHROME, chrome)
        lathe(p, [(0.055, 0), (0.050, 0.02), (0, 0.032)], 12, PT, [CHROME, TAIL], ["chrome", "lens"], (s * 0.80, yb, 0.98), "y", flip=False)
        lathe(p, [(0.040, 0), (0.036, 0.018), (0, 0.028)], 10, PT, [CHROME, AMBER], ["chrome", "lens"], (s * 0.80, yb, 0.84), "y", flip=False)
        box(p, (s * 0.72, wr + arch + 0.16, 0.38), (0.34, 0.012, 0.30), PT, BLACK, "rubber")
    sheet(p, [[vec(x, yb + 0.02, z) for z in (1.98, eave + 0.02)] for x in np.linspace(-W, W, 5)], J, (1, 1, 1),
          [[liv("header", i / 4 * 0.5, k) for k in range(2)] for i in range(5)], (0, 1, 0))
    box(p, (0, yb + 0.14, 0.44), (0.78, 0.28, 0.035), PT, SILVER, "steel", 0.010)
    box(p, (0, yb + 0.03, 0.55), (1.70, 0.07, 0.12), PT, CHROME, "chrome", 0.02)
    box(p, (0.52, yb + 0.012, 0.74), (0.34, 0.012, 0.12), PT, lin(232, 232, 228), "satin")
    # steering wheel
    ring = [vec(-0.42 + 0.17 * math.cos(a), -0.80 + 0.07 * math.sin(a), 1.32 + 0.155 * math.sin(a)) for a in np.linspace(0, TAU, 13)]
    tube(p, ring, 0.013, 4, PT, BLACK, finish_uv("satin"), cap=False)
    for y in (wf, wr):
        for s in (-1, 1):
            wheel(p, s * 0.775, y, R, 0.23, s, sides=16, rim=0.60, steel=True)
    # centre the vehicle on its origin
    for i, v in enumerate(p.V):
        p.V[i] = v - vec(0, 0.20, 0)
    return finish_car(p)


# ------------------------------------------------------------------------------------------------
# materials, export
# ------------------------------------------------------------------------------------------------
def make_materials(tex):
    mats = {}

    def image(key, data=False):
        im = bpy.data.images.load(tex[key], check_existing=True)
        im.colorspace_settings.name = "Non-Color" if data else "sRGB"
        im.alpha_mode = "CHANNEL_PACKED"
        return im

    def new(name, base=(1, 1, 1), rough=0.8, metal=0.0, img=None, alpha=False, nrm=None, orm=None, emit=None, power=1.0,
            spec=0.5, double=False):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.use_backface_culling = not double
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (*base, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        b.inputs["Specular IOR Level"].default_value = spec
        if img:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = image(img)
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
            if alpha:
                nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
        if nrm:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = image(nrm, True)
            n = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(t.outputs["Color"], n.inputs["Color"])
            nt.links.new(n.outputs["Normal"], b.inputs["Normal"])
        if orm:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = image(orm, True)
            s = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(t.outputs["Color"], s.inputs["Color"])
            nt.links.new(s.outputs["Green"], b.inputs["Roughness"])
            nt.links.new(s.outputs["Blue"], b.inputs["Metallic"])
        if emit:
            b.inputs["Emission Color"].default_value = (*emit, 1)
            b.inputs["Emission Strength"].default_value = power
        mats[name] = m

    new("LEAF_broad", rough=0.88, img="broad", alpha=True, double=True)
    new("LEAF_shrub", rough=0.88, img="broad", alpha=True)  # same atlas, single sided
    new("LEAF_palm", rough=0.72, img="palm", alpha=True)
    new("BARK", rough=0.92, img="bark", nrm="bark_n")
    new("PALM_trunk", rough=0.88, img="ptrunk")
    new("PROP_paint", orm="finish")
    if "livery" in tex:
        new("JEEP_livery", rough=0.30, img="livery")
    new("VEH_glass", rough=0.06, base=(0.030, 0.042, 0.048))
    new("LAMP_globe", rough=0.35, base=(0.93, 0.93, 0.90), emit=(1.0, 0.93, 0.80), power=0.25)
    new("LAMP_street", rough=0.30, base=(0.90, 0.92, 0.92), emit=(1.0, 0.95, 0.86), power=0.25)
    return mats


def patch_glb(path):
    """The exporter writes smooth alpha as BLEND; foliage must be MASK."""
    raw = open(path, "rb").read()
    n = struct.unpack("<I", raw[12:16])[0]
    j, rest = json.loads(raw[20:20 + n]), raw[20 + n:]
    for m in j["materials"]:
        m.pop("alphaMode", None), m.pop("alphaCutoff", None)
        if m["name"].startswith("LEAF_"):
            # bent normals would pick up a grey Fresnel sheen on the skyline
            m.setdefault("extensions", {})["KHR_materials_specular"] = {"specularFactor": 0.15}
            m.update(alphaMode="MASK", alphaCutoff=ALPHA_CUTOFF, doubleSided=m["name"] == "LEAF_broad")
    j["extensionsUsed"] = sorted(set(j.get("extensionsUsed", [])) | {"KHR_materials_specular"})
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 20 + len(js) + len(rest)) + struct.pack("<II", len(js), 0x4E4F534A) + js + rest)


ORDER = ["tree_mango", "tree_acacia", "palm_royal", "palm_small", "shrub_round", "shrub_flower", "hedge_1m",
         "planter_teal", "lamp_globe", "lamp_street", "bench", "bin", "car_a", "car_b", "van", "jeepney", "flagpole"]


# overall height, and horizontal scale relative to the vertical correction
HEIGHT = {"tree_mango": (8.0, 1), "tree_acacia": (12.0, 1), "palm_royal": (11.0, 1), "palm_small": (2.8, 0.88), "hedge_1m": (0.70, None),
          "lamp_globe": (3.6, None), "lamp_street": (7.0, None), "flagpole": (9.0, None)}


def settle(p):
    """Exact height, and nothing below the ground plane."""
    V = np.array(p.V)
    if p.name in HEIGHT:
        h, k = HEIGHT[p.name]
        s = h / V[:, 2].max()
        V *= (1, 1, s) if k is None else (s * k if s > 1 else s, s * k if s > 1 else s, s)
    V[:, 2] = np.maximum(V[:, 2], 0)
    V[:, 2][V[:, 2] < min(0.012, V[:, 2].min() + 1e-6)] = 0  # tyres and feet touch the floor
    p.V = list(V)


def build(out, only=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials(make_textures())
    for name in ORDER:
        if name not in globals() or (only and name not in only):
            continue
        p = globals()[name]()
        p.auto_normals()
        settle(p)
        p.to_object(mats)
        print(f"{name:14s} {p.tris():5d} tris  {p.mats}", flush=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_apply=False, export_normals=True,
                              export_texcoords=True, export_vertex_color="ACTIVE", export_image_format="AUTO",
                              export_animations=False, export_skins=False, export_morph=False, export_extras=False,
                              export_draco_mesh_compression_enable=False)
    patch_glb(out)
    print(out, round(os.path.getsize(out) / 1e6, 2), "MB")


# ------------------------------------------------------------------------------------------------
# contact sheets (Cycles, from the exported file)
# ------------------------------------------------------------------------------------------------
def render_sheets(glb):
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles")
    bpy.ops.import_scene.gltf(filepath=glb)
    sc = bpy.context.scene
    src = {o.name: o for o in sc.objects if o.type == "MESH"}
    for m in {m for o in src.values() for m in o.data.materials}:
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        link = next((l for l in nt.links if l.to_socket == b.inputs["Base Color"]), None)
        att = nt.nodes.new("ShaderNodeVertexColor")
        att.layer_name = src[next(k for k, o in src.items() if m.name in o.data.materials)].data.color_attributes[0].name
        mul = nt.nodes.new("ShaderNodeVectorMath")
        mul.operation = "MULTIPLY"
        if link:
            nt.links.new(link.from_socket, mul.inputs[0])
        else:
            mul.inputs[0].default_value = b.inputs["Base Color"].default_value[:3]
        nt.links.new(att.outputs["Color"], mul.inputs[1])
        nt.links.new(mul.outputs[0], b.inputs["Base Color"])
        if m.name.startswith("LEAF_"):  # real-time shading ignores which side of a card is lit
            tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
            out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            N = {k: nt.nodes.new("ShaderNode" + k) for k in ("BsdfDiffuse", "BsdfTranslucent", "AddShader", "BsdfTransparent", "MixShader", "Math")}
            nt.links.new(mul.outputs[0], N["BsdfDiffuse"].inputs[0])
            nt.links.new(mul.outputs[0], N["BsdfTranslucent"].inputs[0])
            nt.links.new(N["BsdfDiffuse"].outputs[0], N["AddShader"].inputs[0])
            nt.links.new(N["BsdfTranslucent"].outputs[0], N["AddShader"].inputs[1])
            N["Math"].operation = "GREATER_THAN"
            N["Math"].inputs[1].default_value = ALPHA_CUTOFF
            nt.links.new(tex.outputs["Alpha"], N["Math"].inputs[0])
            # let half the light through leaves, as thin double layers would otherwise go black in a path tracer
            lp, sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath")
            sh.operation = "MULTIPLY_ADD"
            sh.inputs[1].default_value, sh.inputs[2].default_value = -0.5, 1.0
            nt.links.new(lp.outputs["Is Shadow Ray"], sh.inputs[0])
            mm = nt.nodes.new("ShaderNodeMath")
            mm.operation = "MULTIPLY"
            nt.links.new(N["Math"].outputs[0], mm.inputs[0])
            nt.links.new(sh.outputs[0], mm.inputs[1])
            nt.links.new(mm.outputs[0], N["MixShader"].inputs[0])
            nt.links.new(N["BsdfTransparent"].outputs[0], N["MixShader"].inputs[1])
            nt.links.new(N["AddShader"].outputs[0], N["MixShader"].inputs[2])
            nt.links.new(N["MixShader"].outputs[0], out.inputs["Surface"])
    for o in src.values():
        o.hide_render = True
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.42, 0.62, 0.92, 1), 0.85
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 4.0, 0.02, (1, 0.94, 0.84)
    sun.rotation_euler = (0.75, 0.0, 0.75)
    sc.collection.objects.link(sun)
    g = bpy.data.meshes.new("ground")
    g.from_pydata([(-200, -200, 0), (200, -200, 0), (200, 200, 0), (-200, 200, 0)], [], [(0, 1, 2, 3)])
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    gb = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gb.inputs["Base Color"].default_value, gb.inputs["Roughness"].default_value = (0.30, 0.29, 0.26, 1), 0.95
    g.materials.append(gm)
    sc.collection.objects.link(bpy.data.objects.new("ground", g))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 16, True, 4
    sc.cycles.transparent_max_bounces = 24
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.55
    os.makedirs(RENDERS, exist_ok=True)

    def shot(items, eye, target, size, fov=40):
        tmp = []
        for n, x, y, yaw in items:
            o = src[n].copy()
            o.hide_render, o.rotation_mode, o.location, o.rotation_euler = False, "XYZ", (x, y, 0), (0, 0, yaw)
            sc.collection.objects.link(o)
            tmp.append(o)
        cam.location = eye
        cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        cam.data.angle = math.radians(fov)
        sc.render.resolution_x, sc.render.resolution_y = size
        sc.render.filepath = os.path.join(TEX, "shot.png")
        bpy.ops.render.render(write_still=True)
        for o in tmp:
            bpy.data.objects.remove(o)
        return Image.open(sc.render.filepath).convert("RGB")

    tiles = []
    for n in ORDER:
        o = src[n]
        pts = np.array([v.co[:] for v in o.data.vertices])
        lo, hi = pts.min(0), pts.max(0)
        if (lo[2] < -0.5):
            raise SystemExit("unexpected axis")
        h, w_ = hi[2], max(hi[0] - lo[0], hi[1] - lo[1])
        d = max(h, w_ * 0.95) * 1.45 + w_ * 0.42
        for az in (0.0, 0.62) if n not in ("car_a", "car_b", "van", "jeepney") else (-0.62, 2.45):
            z = 1.65 if az in (0.0, -0.62) else 1.65 + 0.32 * d
            tiles.append((n, shot([(n, 0, 0, 0)], (math.sin(az) * d, -math.cos(az) * d, z), (0, 0, h * 0.5), (420, 420))))
        print("rendered", n, flush=True)
    for part, name in ((tiles[:16], "contact_foliage"), (tiles[16:], "contact_hard")):
        s = Image.new("RGB", (420 * 4, 440 * math.ceil(len(part) / 4)), (24, 26, 28))
        d = ImageDraw.Draw(s)
        for i, (n, im) in enumerate(part):
            s.paste(im, (i % 4 * 420, i // 4 * 440 + 20))
            d.text((i % 4 * 420 + 8, i // 4 * 440 + 4), n, fill=(230, 230, 230))
        s.save(os.path.join(RENDERS, name + ".jpg"), quality=88)
    items = [("tree_mango", -6, 4, 0), ("tree_mango", 7, 12, 2), ("tree_acacia", 15, 26, 1), ("palm_royal", 3, 8, 0), ("palm_royal", 10, 8, 2),
             ("palm_royal", -1, 22, 1), ("palm_small", 0.5, 2.5, 0), ("shrub_round", -3, 0, 0), ("shrub_flower", -1.3, 0.4, 0),
             ("lamp_globe", 2, 1, 0), ("bench", 3.8, -0.3, 0), ("bin", 5.4, -0.2, 0), ("car_a", -5.2, -2.2, 0.9), ("jeepney", 9, 3.4, 0.6),
             ("lamp_street", 13, 14, -0.6), ("flagpole", -9, 16, 0), ("planter_teal", -0.1, 0.9, 0)]
    items += [("hedge_1m", 2.5 + i, 1.5, 0) for i in range(4)]
    shot(items, (-1, -11, 1.7), (1, 3, 3.2), (1600, 900), 52).save(os.path.join(RENDERS, "cluster.jpg"), quality=90)


if __name__ == "__main__":
    argv = sys.argv[1:]
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    out = argv[argv.index("--out") + 1] if "--out" in argv else OUT
    build(out, only)
    if "--render" in argv:
        render_sheets(out)

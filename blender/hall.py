"""University Hall, built from photographs of 2018 to 2026 whose cameras were solved together (seat pitch 0.58 m, plywood sheets 4 x 2 ft).

    python blender/hall.py [--spp 192] [--size 2048]     # public/models/hall.glb, public/light/hall*.webp, docs/hall.json
    python blender/hall.py --still DIR [--quick] [--front] [--spp 40]     # only the tour picture, see stills.py

Every number below is in the frame of the photographs, metres: x to the right facing the stage, y towards the stage with 0 at the headrests of
the front row, z above the front floor (0.05 there, because the seals of the headrests, 0.82 above it, fix the scale). OFF moves it to the model: the entrance lies at y 0, the lobby floor at z 0.
Set GLTFPACK to the path of gltfpack to compress the file.
"""
import argparse
import atexit
import json
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402  (bpy must load first, it provides addon_utils)
import addon_utils
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import assets
import bake

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OFF = (0.0, 22.65, -0.90)
SCALE = 2.6                       # light in the maps is stored as the square root of light / SCALE, as in bake.py
rng, rnd = np.random.default_rng(1975), random.Random(1975)
TMP = tempfile.mkdtemp(prefix="hall_")
atexit.register(shutil.rmtree, TMP, ignore_errors=True)
sin, cos, pi = math.sin, math.cos, math.pi

# ------------------------------------------------------------------ measured layout
ROW_Y = (0, -.983, -1.977, -2.896, -4.087, -5.081, -6.063, -7.045, -8.024, -8.974, -9.943, -10.933, -11.907, -12.886)
ROW_Z = (0, 0, 0, .03, .07, .15, .23, .31, .40, .49, .58, .67, .75, .81)
SEAT = 0.58
BAL_Y, BAL_Z, RISE = (-12.54, -13.5, -14.45, -15.4, -16.35), 3.59, .30
REAR, CORNER, CORNER_X = -18.0, -16.9, 7.85           # rear wall; it steps forward beside the balcony
OPEN = (8.15, 9.75)                                   # openings of the rear wall, both sides
SOFFIT = 2.93
STAGE_Z, STAGE_BACK, RIM = .97, 7.667, 1.015          # RIM: top of the parapet between its round heads
SHEET, SHEET_H = 1.2215, .6148                        # sheets of the back wall
DISC = [(.505 * i, y) for i, y in enumerate((1.871, 1.901, 1.935, 2.006, 2.113, 2.235, 2.388, 2.544, 2.723, 2.858, 2.965, 3.020, 3.038, 3.006, 2.893))]
DISC = [(x * .985 if i > 11 else x, y) for i, (x, y) in enumerate(DISC)]
LOB = -18.3                                           # wall with the letters
LOB_X = 3.95                                          # the lobby reaches this far to both sides
FLOOR0, FRONT = .90, .05                                          # levels of the lobby with the rear aisle, and of the floor in front of the stage
WALL = [(9.62, 3.44), (9.95, 2.72), (10.12, 2.50), (10.42, 1.84), (10.12, .56), (10.46, -.56), (10.36, -1.55), (10.66, -2.69), (10.83, -3.43), (10.92, -4.61), (11.32, -5.31), (10.98, -6.40)]
# panels of the side walls, given for x > 0: rear edge, front edge, top, kind
PANELS = [((10.30, 1.88), (10.00, 2.53), 4.56, "P"), ((9.85, 2.74), (9.53, 3.37), 4.56, "P"), ((10.35, -.58), (10.00, .51), 5.52, "T4"), ((10.55, -2.71), (10.25, -1.57), 5.25, "T"), ((10.81, -4.63), (10.72, -3.45), 5.87, "T"),
          ((10.86, -6.30), (11.21, -5.33), 5.50, "T"), ((9.46, -7.58), (10.06, -6.59), 5.90, "B"), ((9.45, -8.53), (9.57, -7.80), 5.38, "C"), ((9.80, -9.62), (9.70, -8.66), 6.02, "C")]
side_x = lambda y: 9.62 - .135 * (y + 8.0)            # side wall from the balcony to the rear
arc = lambda y0, r: (lambda x: y0 + r - math.sqrt(r * r - x * x))
plane = lambda y: 5.52 - .102 * y                     # all light clouds of the ceiling hang in this plane, seen from the stage and from the balcony
LIP = arc(-11.74, 33.0)                               # front of the balcony


def row_level(y): return float(np.interp(y, (-18, *ROW_Y[::-1]), (FLOOR0, *(z + FRONT for z in ROW_Z[::-1]))))


def aisle_level(y): return float(np.interp(y, (-18, -12.9, -10, -8, -6.5, -5.5, -4.6, -3.1, -1, 2), (.90, .87, .68, .57, .51, .46, .37, .16, .07, FRONT)))


def floor(x, y):
    """The side aisles lie a little higher than the rows, as the feet of the wall panels and the heads of the doors show."""
    t = min(1, max(0, (abs(x) - 8.75) / .7)); t = t * t * (3 - 2 * t); return row_level(y) * (1 - t) + aisle_level(y) * t


# ------------------------------------------------------------------ colours
def lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return tuple(float(v) for v in np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))


def S(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


_linear = lambda a: np.where(a <= .04045, a / 12.92, ((np.maximum(a, 0) + .055) / 1.055) ** 2.4)
BROWN = dict(L=lin("#d0935b"), M=lin("#b97b49"), D=lin("#8f5838"))            # a little lighter than they look, because the grooves darken them
TAN = dict(L=lin("#dccba6"), M=lin("#bba47d"), D=lin("#b7a47d"))
CAP_B, CAP_T = lin("#a9764c"), lin("#b8925f")
WOOD, WOOD_D, LIPWOOD = lin("#a5683f"), lin("#6d3d26"), lin("#a4704c")
FELT, CEILING, CREAM, TEAL = lin("#3e1e9b"), lin("#d9d5cd"), lin("#e6dcc4"), lin("#1f757b")
WHITE, BLACK, DARK, STEEL, GOLD = (1., 1., 1.), lin("#1a1b1e"), lin("#101114"), lin("#c9ccd0"), lin("#d9a441")
BOOTH = lin("#a9bccb")


# ------------------------------------------------------------------ pictures
def fnoise(h, w, sy, sx, r=rng):
    """Tileable gaussian-filtered noise, zero mean, unit variance."""
    n = np.fft.rfft2(r.standard_normal((h, w))); fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    n *= np.exp(-2 * pi ** 2 * ((fy * sy) ** 2 + (fx * sx) ** 2)); n[0, 0] = 0; o = np.fft.irfft2(n, (h, w)); return o / (o.std() + 1e-9)


def mix(a, b, t): t = np.clip(t, 0, 1)[..., None]; return np.asarray(a) * (1 - t) + np.asarray(b) * t


def scan(name, size, turn=False):
    """A photo-scanned surface as an array, optionally turned by 90 degrees."""
    im = Image.open(assets.texture(name)["diff"]).convert("RGB").resize((size, size), Image.LANCZOS); a = np.asarray(im, np.float32) / 255
    return np.rot90(a).copy() if turn else a


def flat(a):
    """Takes the average and slow changes out of a scan, so that only grain is left (about 1)."""
    from scipy.ndimage import gaussian_filter
    l = a.mean(2); return l / np.maximum(gaussian_filter(l, 60, mode="wrap"), 1e-3)


def font(size, bold=True, serif=False):
    for f in (("/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",) if serif else ()) + ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def tex_slats(n=1024):
    """1.28 m of acoustic boards: 40 slats of 28 mm with perforated grooves of 4 mm. Nearly white, the stripes are painted on the vertices."""
    g = flat(scan("wood_floor", 2 * n)); w = n / 40; out = np.zeros((n, n)); yy = np.arange(n)[:, None]
    for i in range(40):
        a, b = int(round(i * w)), int(round((i + 1) * w)); ox, oy = int(rng.integers(0, 2 * n - 40)), int(rng.integers(0, 2 * n)); s = np.take(g, np.arange(oy, oy + n), 0, mode="wrap")[:, ox:ox + b - a]
        s = .88 + (s - 1) * .42 + .025 * rng.standard_normal(); x = np.arange(b - a); s[:, 0:1] *= .74; s[:, -1:] *= .80
        hole = (yy % 13) < 8; s[:, 1:4] = np.where(hole, .07, .24) + 0 * s[:, 1:4]; out[:, a:b] = s
    return np.repeat(np.clip(out, 0, 1)[..., None], 3, 2)


def tex_maple(w=1024, h=512):
    """Two by two sheets of maple plywood with dark joints, 2.44 x 1.23 m."""
    a = scan("laminate_floor_02", 2048); out = np.zeros((h, w, 3)); band = 2048 // 8
    for r in range(2):
        for c in range(2):
            k = [1, 3, 4, 6][r * 2 + c]; s = a[k * band + 16:(k + 1) * band - 12]; s = np.roll(s, int(rng.integers(0, 2048)), 1)[:, 60:1500]
            im = Image.fromarray((s * 255).astype(np.uint8)).resize((w // 2, h // 2), Image.LANCZOS); l = np.asarray(im, np.float32).mean(2) / 255; l = l / l.mean()
            fig = fnoise(h // 2, w // 2, 9, 70) * .035 + fnoise(h // 2, w // 2, 2.2, 40) * .022
            p = mix(S("#c0925c"), S("#e9c896"), .56 + (l - 1) * 1.1 + fig * 1.6 + .05 * rng.standard_normal()); out[r * h // 2:(r + 1) * h // 2, c * w // 2:(c + 1) * w // 2] = p
    for x in (0, w // 2): out[:, x:x + 2] = S("#4a2716"); out[:, x - 2 if x else -2:x if x else None] = S("#5b321d")
    for y in (0, h // 2): out[y:y + 2] = S("#4a2716"); out[y - 2 if y else -2:y if y else None] = S("#5b321d")
    return out


def tex_planks(lo, hi, n=1024, turn=False, contrast=2.6, worn=0.0):
    """Laminate boards from the scan in other colours; 1.7 m."""
    a = scan("laminate_floor_02", n, turn); l = a.mean(2); l = l / l.mean(); t = .5 + (l - 1) * contrast * .5
    if worn: t = t + worn * (fnoise(n, n, 60, 30) * .10 + np.clip(fnoise(n, n, 1.2, 26) - 1.7, 0, 1) * .5)
    return mix(S(lo), S(hi), t) * np.clip(l, .55, 1.12)[..., None]


def tex_tiles(n=1024):
    """Polished cream porcelain, four by four tiles of 0.6 m."""
    k = n // 4; out = np.zeros((n, n, 3)); f, g = fnoise(n, n, 40, 40) + .4 * fnoise(n, n, 9, 9), fnoise(n, n, 1, 1)
    for r in range(4):
        for c in range(4):
            oy, ox = rng.integers(0, n, 2); q = np.take(np.take(f, np.arange(oy, oy + k), 0, mode="wrap"), np.arange(ox, ox + k), 1, mode="wrap")
            out[r * k:(r + 1) * k, c * k:(c + 1) * k] = mix(S("#d3c39c"), S("#e7dab8"), .5 + .16 * q + .12 * rng.standard_normal())
    out *= (1 + .012 * g)[..., None]
    for x in range(0, n, k): out[:, x:x + 1] *= .72; out[x:x + 1] *= .72
    return out


def tex_travertine(n=1024):
    """Vein-cut travertine in slabs of 0.6 x 1.2 m: wavy strata with thin dark lines. 2.4 m."""
    yy = np.arange(n)[:, None] / n; warp = .011 * fnoise(n, n, 40, 150) + .0040 * fnoise(n, n, 9, 38) + .0014 * fnoise(n, n, 2, 8)
    p1, p2, p3 = fnoise(1, 4096, 0, 46)[0], fnoise(1, 4096, 0, 11)[0], fnoise(1, 4096, 0, 5)[0]; c = np.zeros((n, n, 3)); k = n // 4
    for r in range(4):
        for q in range(3):
            x0, x1 = max(0, (q * n // 2) - (r % 2) * n // 4), min(n, ((q + 1) * n // 2) - (r % 2) * n // 4)
            if x1 <= x0: continue
            sh = rng.random(); at = np.s_[r * k:(r + 1) * k, x0:x1]; idx = (((yy + warp + sh) % 1) * 4096).astype(int)[at] % 4096
            t = .50 + .17 * p1[idx] + .10 * p2[idx] + .05 * fnoise(n, n, .7, 7)[at]; s = mix(S("#6c5e54"), S("#c4b8aa"), t)
            line = np.exp(-(np.abs(p3[idx]) / .13) ** 2) * np.clip(.5 + .6 * fnoise(n, n, 5, 60)[at], 0, 1) * np.clip(.35 + .7 * p2[idx], 0, 1); s = mix(s, S("#3d2c20"), .85 * line)
            s[:1] *= .7; s[:, :1] *= .7; c[at] = s
    return c


def tex_marble(n=1024):
    """Polished cream porcelain with soft brown veins that run across the pieces, 0.6 x 1.2 m each. 2.4 m."""
    out = np.zeros((n, n, 3)); yy, xx = np.mgrid[0:n, 0:n] / n; bend = .055 * fnoise(n, n, 55, 90) + .016 * fnoise(n, n, 14, 22); cloud, soft = fnoise(n, n, 40, 70), fnoise(n, n, 18, 30)
    for r in range(4):
        for k in range(2):
            oy, ox = rng.integers(0, n, 2); ys, xs = np.arange(oy, oy + n // 4) % n, np.arange(ox, ox + n // 2) % n; q = np.ix_(ys, xs); a = rng.uniform(.5, .9) * (1 if rng.random() < .5 else -1); t = yy[:n // 4, :n // 2] * 2 + xx[:n // 4, :n // 2] * a + bend[q] + rng.random()
            d1, d2 = np.abs((t * 2.0) % 1 - .5), np.abs((t * 5.3 + .4 * soft[q]) % 1 - .5); c = mix(S("#dcd3c4"), S("#efe9de"), .5 + .28 * cloud[q]); c = mix(c, S("#b98f63"), .55 * np.exp(-(d1 / .055) ** 2) * np.clip(.55 + .5 * soft[q], 0, 1)); c = mix(c, S("#c7ab88"), .40 * np.exp(-(d2 / .16) ** 2) * np.clip(.4 + .5 * cloud[q], 0, 1)); c[:1] *= .74; c[:, :1] *= .74
            out[r * n // 4:(r + 1) * n // 4, k * n // 2:(k + 1) * n // 2] = c
    return out


def tex_felt(n=256): g = fnoise(n, n, .7, .7) * .05 + fnoise(n, n, 2.5, 2.5) * .03 + fnoise(n, n, 20, 20) * .02; return np.repeat(np.clip(.88 + g, 0, 1)[..., None], 3, 2)


def tex_grid(n=512):
    """Upholstered squares of 0.61 m with timber strips between them, 1.22 m."""
    g = 1 + fnoise(n, n, .7, .7) * .06 + fnoise(n, n, 30, 30) * .03; c = S("#321e8b")[None, None] * g[..., None]; k = n // 2
    for a in (0, k):
        for i in range(-7, 8): f = 1 - .38 * math.exp(-(i / 3.2) ** 2); c[(a + i) % n] *= f; c[:, (a + i) % n] *= f       # the padding dips towards the strips
        for i in range(-2, 3): c[(a + i) % n] = S("#71492f") * (1 if abs(i) < 2 else .6); c[:, (a + i) % n] = S("#71492f") * (1 if abs(i) < 2 else .6)
    return c


def tex_mesh(n=256):
    """Black perforated ceiling boards, holes every 40 mm that let a little light through. 0.32 m."""
    yy, xx = np.mgrid[0:n, 0:n]; k = n // 8; d = np.hypot((xx % k) - k / 2 + .5, (yy % k) - k / 2 + .5) / k; return mix(S("#8a8d9b"), S("#17181e"), np.clip((d - .19) * 14, 0, 1))


def tex_corridor(n=512):
    """Cream sheets of 1.2 x 0.68 m with thin blue lines, as behind the openings of the rear wall."""
    c = mix(S("#ddcfa6"), S("#ebdfbb"), .5 + .15 * fnoise(n, n, 30, 30)); c[:3] = S("#5b7f94"); c[:, :2] = S("#5b7f94"); return c


def ring_text(d, s, c, r, size, a0, a1, fill, outward=True, serif=True):
    """Letters along a circle."""
    f = font(size, serif=serif); w = [d.textlength(q, font=f) for q in s]; total = sum(w); at = 0
    for q, k in zip(s, w):
        a = a0 + (a1 - a0) * (at + k / 2) / total; at += k; im = Image.new("RGBA", (size * 2, size * 2)); ImageDraw.Draw(im).text((size, size), q, font=f, fill=fill, anchor="mm")
        im = im.rotate(math.degrees(-a) if outward else math.degrees(-a) + 180, Image.BICUBIC); d._image.alpha_composite(im, (int(c + r * sin(a) - size), int(c - r * cos(a) - size)))


def seal(n=512, ground="#f2f0ea"):
    """The university's round seal in simplified form: sun, open book, year, name."""
    k = 4 * n; im = Image.new("RGBA", (k, k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = k / 2; ring = lambda r, f: d.ellipse((c - r, c - r, c + r, c + r), fill=f)
    ring(.495 * k, "#1d9a55"); ring(.475 * k, ground); ring(.345 * k, "#d8443f"); ring(.330 * k, ground)
    for i in range(-4, 5):                                        # rays in threes, as on the national sun
        a = i * pi / 9.2; L = .235 if i % 2 == 0 else .20
        for o in (-.075, 0, .075): u, v = sin(a + o), cos(a + o); d.line([(c + .10 * k * u, c - .02 * k - .10 * k * v), (c + L * k * u * (1 if o == 0 else .92), c - .02 * k - L * k * v * (1 if o == 0 else .92))], fill="#eab02c", width=int(.013 * k))
    d.pieslice((c - .105 * k, c - .125 * k, c + .105 * k, c + .085 * k), 180, 360, fill="#eab02c")
    for s in (-1, 1): d.polygon([(c, c + .035 * k), (c + s * .10 * k, c + .010 * k), (c + s * .20 * k, c + .025 * k), (c + s * .22 * k, c + .145 * k), (c + s * .11 * k, c + .125 * k), (c, c + .150 * k)], fill="#fbfaf6", outline="#5a3b24", width=int(.007 * k))
    im = im.resize((2 * n, 2 * n), Image.LANCZOS); d = ImageDraw.Draw(im); d._image = im; q = 2 * n
    d.text((q / 2, q * .705), "1975", font=font(int(q * .072), serif=True), fill="#2a2118", anchor="mm")
    ring_text(d, "NEW ERA UNIVERSITY", q / 2, .408 * q, int(q * .093), -2.05, 2.05, "#20242a"); ring_text(d, "PHILIPPINES"[::-1], q / 2, .408 * q, int(q * .080), pi - .72, pi + .72, "#20242a", outward=False)
    for a in (-2.28, 2.28): d.ellipse((q / 2 + .408 * q * sin(a) - .013 * q, q / 2 - .408 * q * cos(a) - .013 * q, q / 2 + .408 * q * sin(a) + .013 * q, q / 2 - .408 * q * cos(a) + .013 * q), fill="#20242a")
    return im.resize((n, n), Image.LANCZOS)


def cloth(n, m, px):
    """Crimson seat cloth: small woven lozenges and gold stitches. px = pixels per metre."""
    yy, xx = np.mgrid[0:n, 0:m]; per = .040 * px; u, v = xx / per, yy / (per * .5); r = np.floor(v); fu = (u + .5 * (r % 2)) % 1 - .5; fv = v % 1 - .5
    loz = np.abs(fu) * 2 + np.abs(fv); c = mix(S("#74152e"), S("#8e213f"), .5 + .20 * fnoise(n, m, 1, 1) + .10 * fnoise(n, m, 9, 9)); c = mix(c, S("#520d22"), .70 * ((loz > .52) & (loz < .66)) + .55 * (loz < .20))
    gu, gv = ((u + .5 * (r % 2) + .5) % 1 - .5) * per, (v % 1 - .5) * per * .5; q = .0028 * px; dots = np.clip(1.6 - np.minimum(np.hypot(np.abs(gu) - q, gv), np.hypot(gu, np.abs(gv) - q)) / (.0016 * px), 0, 1); return mix(c, S("#b98a58"), .55 * dots)


SEAT_UV = dict(back=(0, 0, .5, .62), pan=(0, .62, .5, 1), shell=(.5, 0, 1, .42), rear=(.5, .42, 1, .86), black=(.55, .90, .60, .96), cloth=(.80, .89, .98, .99))


def tex_seat(n=1024):
    """Atlas of one seat: front of the back with headrest and seal, cushion, underside of the folded pan, rear shell, plain black, plain cloth."""
    px = n * .5 / .50; img = np.zeros((n, n, 3)); box = lambda k: [int(round(v * n)) for v in SEAT_UV[k]]; img[:] = S("#17181b")
    leather = lambda h, w: mix(S("#27282c"), S("#3d3f45"), .5 + .22 * fnoise(h, w, 1, 1) + .18 * fnoise(h, w, 14, 14)); edge = lambda d, w: np.exp(-(d / w) ** 2)
    x0, y0, x1, y1 = box("back"); h, w = y1 - y0, x1 - x0; yy, xx = np.mgrid[0:h, 0:w]; a, b = xx / w * 2 - 1, 1 - yy / h; c = cloth(h, w, px); sh = np.ones((h, w))
    sh -= .42 * edge(np.abs(a) - .70 - .12 * np.cos((b - .22) * 3.2), .020) * (b < .60)                                       # seams of the side bolsters
    for q in (.10, .18, .26): sh -= .42 * edge(b - q, .007) * (np.abs(a) < .56); sh += .12 * edge(b - q - .028, .016) * (np.abs(a) < .56)
    sh *= 1 - .28 * np.clip((np.abs(a) - .82) / .18, 0, 1); c *= sh[..., None]; stitch = (np.abs(np.abs(a) - .80) < .006) & (yy % 9 < 5) & (b > .3); c[stitch] = S("#c98a94")
    q = np.clip((b - .50) / .50, 0, 1); hw = .40 * (1 - (1 - np.clip(q / .40, 0, 1)) ** 3) ** (1 / 2.2) + .22 * q ** 1.5; ins = np.where(b > .50, np.minimum(hw - np.abs(a), (b - .50) * 1.5), -1); head = ins > 0; L = leather(h, w) * (.72 + .55 * np.clip(ins / .05, 0, 1))[..., None]; c[head] = L[head]; c[np.abs(ins) < .008] = S("#08080a")
    im = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).convert("RGBA"); s = int(.128 * px); z = seal(max(256, s), "#d9d9d6").resize((s, int(s * 1.0)), Image.LANCZOS); im.alpha_composite(z, (w // 2 - s // 2, int(h * .258) - s // 2)); img[y0:y1, x0:x1] = np.asarray(im.convert("RGB"), np.float32) / 255
    x0, y0, x1, y1 = box("pan"); img[y0:y1, x0:x1] = cloth(y1 - y0, x1 - x0, px)
    x0, y0, x1, y1 = box("shell"); h, w = y1 - y0, x1 - x0; yy, xx = np.mgrid[0:h, 0:w]; sx, sy = xx / w, yy / h; c = leather(h, w) * 1.15; k = 27; hole = np.hypot((sx * k + (np.floor(sy * k * h / w) % 2) * .5) % 1 - .5, (sy * k * h / w) % 1 - .5) < .22; hole &= (sy > .24) & (sy < .70) & (np.abs(sx - .5) < .40); fr = np.minimum(np.minimum(sy - .205, .735 - sy), .43 - np.abs(sx - .5))
    c *= (1 - .55 * edge(fr, .010))[..., None]; c[hole] = S("#040405"); im = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); lw, lh = int(.115 * w), int(.075 * h); cx, cy = w // 2, int(.095 * h); d.rounded_rectangle((cx - lw // 2, cy - lh // 2, cx + lw // 2, cy + lh // 2), lh // 4, fill="#d8dbe2")
    d.text((cx + lw * .08, cy), "RODWIN", font=font(max(6, int(lh * .42)), serif=True), fill="#2b3a7a", anchor="mm"); img[y0:y1, x0:x1] = np.asarray(im, np.float32) / 255
    x0, y0, x1, y1 = box("rear"); h, w = y1 - y0, x1 - x0; yy, xx = np.mgrid[0:h, 0:w]; sx, sy = xx / w, yy / h; c = leather(h, w) * (.95 + .10 * (np.sin(sy * 150) > .3) * (sy > .22))[..., None]; c *= (1 - .5 * edge(sy - .19, .008))[..., None]; c[(np.abs(sx - .5) < .055) & (np.abs(sy - .27) < .022)] = S("#c9ccd2"); img[y0:y1, x0:x1] = c
    x0, y0, x1, y1 = box("cloth"); img[y0:y1, x0:x1] = cloth(y1 - y0, x1 - x0, px); return img


SIGN = {}                  # name -> rectangle in the sheet of signs


def tex_signs(n=1024):
    """One sheet for everything that carries letters or emblems."""
    im = Image.new("RGBA", (n, n), "#20242a"); d = ImageDraw.Draw(im); x = y = row = 0

    def put(name, w, h, paint):
        nonlocal x, y, row
        if x + w > n: x, y, row = 0, y + row + 4, 0
        t = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 255)); paint(ImageDraw.Draw(t), t, w * 2, h * 2); im.paste(t.resize((w, h), Image.LANCZOS), (x, y)); SIGN[name] = ((x + .5) / n, (y + .5) / n, (x + w - .5) / n, (y + h - .5) / n); x += w + 4; row = max(row, h)

    def board(bg, fg, *lines, rim=None):
        def paint(q, t, w, h):
            q.rectangle((0, 0, w, h), fill=bg)
            if rim: q.rectangle((4, 4, w - 5, h - 5), outline=rim, width=4)
            for text, size, v in lines:
                f = font(int(size * h)); k = min(1, .88 * w / q.textlength(text, font=f)); q.text((w / 2, v * h), text, font=font(int(size * h * k)), fill=fg, anchor="mm")
        return paint
    put("seal", 384, 384, lambda q, t, w, h: (q.rectangle((0, 0, w, h), fill="#e9e6df"), t.alpha_composite(seal(w, "#e9e6df"))))
    put("exit", 192, 96, board("#0b8f45", "#d8ffe6", ("EXIT", .72, .52))); put("emergency", 192, 128, board("#8f1d24", "#ffe9e2", ("EMERGENCY", .26, .24), ("EXIT", .52, .64), rim="#5c1015"))
    put("main", 192, 128, board("#0a7d3b", "#c9ffd9", ("MAIN", .34, .30), ("ENTRANCE", .34, .68))); put("balcony", 192, 128, board("#0a7d3b", "#c9ffd9", ("BALCONY", .34, .30), ("ENTRANCE", .34, .68)))
    put("clock", 192, 64, board("#14080a", "#ff3b2a", ("15:03:00", .80, .52))); put("sockets", 192, 64, lambda q, t, w, h: (q.rectangle((0, 0, w, h), fill="#1f3f9c"), [q.rounded_rectangle((w * (i / 3 + .03), h * .12, w * (i / 3 + .30), h * .88), 8, fill="#e8e6df", outline="#a9a69c", width=3) for i in range(3)], [q.ellipse((w * (i / 3 + a) - 6, h * .5 - 6, w * (i / 3 + a) + 6, h * .5 + 6), fill="#6d6a62") for i in range(3) for a in (.11, .22)]))
    put("ph", 256, 128, lambda q, t, w, h: (q.rectangle((0, 0, w, h // 2), fill="#1238a0"), q.rectangle((0, h // 2, w, h), fill="#c8142c"), q.polygon([(0, 0), (h * .87, h / 2), (0, h)], fill="#f4f1e6"), [q.line((h * .29, h / 2, h * .29 + h * .23 * cos(a * pi / 4), h / 2 + h * .23 * sin(a * pi / 4)), fill="#eab02c", width=9) for a in range(8)], q.ellipse((h * .19, h * .4, h * .39, h * .6), fill="#eab02c")))
    put("neu", 256, 128, lambda q, t, w, h: (q.rectangle((0, 0, w // 3, h), fill="#13793f"), q.rectangle((w // 3, 0, 2 * w // 3, h), fill="#f4f2ec"), q.rectangle((2 * w // 3, 0, w, h), fill="#c4202c"), t.alpha_composite(seal(int(h * .62)), (int(w / 2 - h * .31), int(h * .19)))))
    put("mirror", 512, 64, lambda q, t, w, h: [q.polygon([(w * a, 0), (w * b, 0), (w * (b - .012), h), (w * (a - .012), h)], fill=c) for a, b, c in ((0, 1.02, "#8b7f74"), (0, .05, "#e8ddd0"), (.05, .085, "#2a211d"), (.085, .16, "#c9b9a6"), (.16, .20, "#3a2f2a"), (.20, .27, "#8a6b52"), (.27, .33, "#1f1a18"), (.33, .42, "#d8ccbd"), (.42, .47, "#4a3a31"), (.47, .55, "#a08a75"), (.55, .60, "#e6dccf"), (.60, .68, "#29211e"), (.68, .76, "#75604f"), (.76, .82, "#cfc3b4"), (.82, .92, "#332a26"), (.92, 1.02, "#8f7c6a"))]); put("booth", 256, 128, lambda q, t, w, h: [q.rectangle((0, h * a, w, h * b), fill=c) for a, b, c in ((0, 1, "#17130f"), (.03, .22, "#a4a6d2"), (.22, .60, "#566a74"), (.69, .75, "#5f504e"), (.75, .82, "#e2a78f"), (.82, .96, "#b3bdc6"))]); put("switch", 64, 96, lambda q, t, w, h: (q.rounded_rectangle((0, 0, w - 1, h - 1), 10, fill="#e9e6dd"), q.rounded_rectangle((w * .32, h * .3, w * .68, h * .7), 6, fill="#f8f7f2", outline="#b9b6ab", width=3)))
    return np.asarray(im.convert("RGB"), np.float32) / 255


def tex_screen(w=1024, h=584):
    """The LED wall as in the forum of January 2018."""
    yy, xx = np.mgrid[0:h, 0:w]; u, v = xx / w, yy / h; c = mix(S("#0b3f9e"), S("#1fd0dc"), np.clip(.15 + .95 * u - .25 * v + .10 * np.sin(u * 5 + v * 3), 0, 1)); d1 = np.clip((u + v * .55 - .62) * 5, 0, 1) * np.clip((1.05 - u - v * .55) * 5, 0, 1); c = mix(c, S("#8ff4ee"), .42 * d1); c = mix(c, S("#062a72"), .55 * np.clip((v * 1.1 - u - .05) * 3, 0, 1))
    im = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); L = int(.09 * w)
    d.text((L, .235 * h), "THE", font=font(int(.115 * h)), fill="white", anchor="ls"); d.rectangle((L, .262 * h, .60 * w, .272 * h), fill="white"); d.text((L - 4, .465 * h), "FORUM", font=font(int(.235 * h)), fill="white", anchor="ls"); d.rectangle((L, .495 * h, .28 * w, .503 * h), fill="white")
    d.text((.60 * w, .512 * h), "Where Visions and Ideas are Shared", font=font(int(.032 * h)), fill="#dff", anchor="rm"); d.text((.345 * w, .605 * h), "BROADCAST", font=font(int(.082 * h), serif=True), fill="white", anchor="mm"); d.text((.345 * w, .690 * h), "JOURNALISM FORUM", font=font(int(.070 * h), serif=True), fill="white", anchor="mm")
    a = np.asarray(im, np.float32) / 255; k = w // 32; a[:, ::k] *= .93; a[::k] *= .93; return a


# ------------------------------------------------------------------ mesh builder
class Part:
    def __init__(self): self.v, self.f, self.uv, self.t, self.c = [], [], [], [], []          # c: chart number and place in it, for the light map


PARTS, CHARTS, LAMPS, GROUP = {}, [], [], ["hall"]


class fine:
    """Small things keep their light in the vertices instead of the light map."""
    def __enter__(self): self.old = GROUP[0]; GROUP[0] = "hall_d"
    def __exit__(self, *_): GROUP[0] = self.old


def add(mat, V, F, U, tint=WHITE, C=None):
    g = GROUP[0] if C is not None and not mat.startswith(("LAMP", "GLASS", "screen")) else "hall_d"; p = PARTS.setdefault((g, mat), Part()); o = len(p.v)
    p.v += [tuple(map(float, q)) for q in V]; p.uv += [tuple(map(float, q)) for q in U]; p.t += list(tint) if isinstance(tint, list) else [tint] * len(V); p.c += C if g == "hall" else [(-1, 0, 0)] * len(V); p.f += [tuple(o + i for i in f) for f in F]


def surf(mat, f, nu, nv, face, tex=1.0, tint=WHITE, dens=1.0, uv=None):
    """Grid patch f(u, v). `face` is the rough direction the front looks to. The patch gets a rectangle of its own in the light map; its
    texture runs along the patch in metres / tex, unless `uv` says otherwise."""
    w = nu + 1; P = [Vector(f(i / nu, j / nv)) for j in range(nv + 1) for i in range(w)]; F = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(nv) for i in range(nu)]
    m = F[(nv // 2) * nu + nu // 2]; n = (P[m[2]] - P[m[0]]).cross(P[m[3]] - P[m[1]]); d = Vector(face(P[m[0]]) if callable(face) else face)
    if n.dot(d) < 0: F = [q[::-1] for q in F]
    a, b = [0.0], [0.0]; r, c = (nv // 2) * w, nu // 2
    for i in range(nu): a.append(a[-1] + max((P[r + i + 1] - P[r + i]).length, (P[i + 1] - P[i]).length * .5, 1e-6))
    for j in range(nv): b.append(b[-1] + max((P[(j + 1) * w + c] - P[j * w + c]).length, 1e-6))
    U = [uv(P[j * w + i], a[i], b[j]) if uv else (a[i] / tex, b[j] / tex) for j in range(nv + 1) for i in range(w)]
    if callable(tint): tint = [tint(P[j * w + i], a[i], b[j]) for j in range(nv + 1) for i in range(w)]
    k = len(CHARTS); C = [(k, a[i] / a[-1], b[j] / b[-1]) for j in range(nv + 1) for i in range(w)]
    if GROUP[0] == "hall" and not mat.startswith(("LAMP", "GLASS", "screen")): CHARTS.append((a[-1] * dens, b[-1] * dens))
    add(mat, P, F, U, tint, C)


def quad(mat, a, b, c, d, face, **k):
    """Four corners in order: a to b runs along the texture's u, a to d along v."""
    a, b, c, d = map(Vector, (a, b, c, d)); surf(mat, lambda u, v: (a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v, 1, 1, face, **k)


def poly(mat, P, face, tex=1.0, tint=WHITE, dens=1.0, uv=None, along=None):
    """Flat convex polygon."""
    P = [Vector(p) for p in P]; n = Vector((0, 0, 0))
    for i in range(1, len(P) - 1): n += (P[i] - P[0]).cross(P[i + 1] - P[0])
    if n.dot(Vector(face)) < 0: P = P[::-1]; n = -n
    n.normalize(); e = (Vector(along) if along else max((P[(i + 1) % len(P)] - P[i] for i in range(len(P))), key=lambda q: q.length)).normalized(); g = n.cross(e); a, b = [p.dot(e) for p in P], [p.dot(g) for p in P]
    w, h = max(max(a) - min(a), 1e-3), max(max(b) - min(b), 1e-3); k = len(CHARTS); C = [(k, (x - min(a)) / w, (y - min(b)) / h) for x, y in zip(a, b)]
    if GROUP[0] == "hall" and not mat.startswith(("LAMP", "GLASS", "screen")): CHARTS.append((w * dens, h * dens))
    add(mat, P, [tuple(range(len(P)))], [uv(p) if uv else (x / tex, y / tex) for p, x, y in zip(P, a, b)], tint, C)


def box(mat, x0, x1, y0, y1, z0, z1, faces="xXyYzZ", **k):
    """Axis box; faces named in capitals look to the positive side. The texture runs along the longer edge."""
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1); X, Y, Z = (x1 - x0, 0, 0), (0, y1 - y0, 0), (0, 0, z1 - z0)

    def go(o, a, b, n):
        o, a, b = Vector(o), Vector(a), Vector(b)
        if b.length > a.length and k.get("turn", True): a, b = b, a
        surf(mat, lambda u, v: o + a * u + b * v, 1, 1, n, **{q: w for q, w in k.items() if q != "turn"})
    if "x" in faces: go((x0, y0, z0), Y, Z, (-1, 0, 0))
    if "X" in faces: go((x1, y0, z0), Y, Z, (1, 0, 0))
    if "y" in faces: go((x0, y0, z0), X, Z, (0, -1, 0))
    if "Y" in faces: go((x0, y1, z0), X, Z, (0, 1, 0))
    if "z" in faces: go((x0, y0, z0), X, Y, (0, 0, -1))
    if "Z" in faces: go((x0, y0, z1), X, Y, (0, 0, 1))


def obox(mat, c, u, L, D, z0, z1, faces="aAbBzZ", **k):
    """Box standing on a line: from the point c along the unit direction u for L metres, D deep to its left, or to its right for a negative D."""
    ux, uy = u; n = (-uy, ux) if D > 0 else (uy, -ux); D = abs(D); p = lambda a, b, z: (c[0] + ux * a + n[0] * b, c[1] + uy * a + n[1] * b, z)
    if "b" in faces: quad(mat, p(0, 0, z0), p(L, 0, z0), p(L, 0, z1), p(0, 0, z1), (-n[0], -n[1], 0), **k)
    if "B" in faces: quad(mat, p(0, D, z0), p(L, D, z0), p(L, D, z1), p(0, D, z1), (n[0], n[1], 0), **k)
    if "a" in faces: quad(mat, p(0, 0, z0), p(0, D, z0), p(0, D, z1), p(0, 0, z1), (-ux, -uy, 0), **k)
    if "A" in faces: quad(mat, p(L, 0, z0), p(L, D, z0), p(L, D, z1), p(L, 0, z1), (ux, uy, 0), **k)
    if "z" in faces: quad(mat, p(0, 0, z0), p(L, 0, z0), p(L, D, z0), p(0, D, z0), (0, 0, -1), **k)
    if "Z" in faces: quad(mat, p(0, 0, z1), p(L, 0, z1), p(L, D, z1), p(0, D, z1), (0, 0, 1), **k)


def ring(n, r=1.0, a=0.0): return [(r * cos(2 * pi * i / n + a), r * sin(2 * pi * i / n + a)) for i in range(n)]


def cyl(mat, c, r, z0, z1, n=12, tint=WHITE, r1=None, caps="zZ"):
    r1 = r if r1 is None else r1; V = [(c[0] + q * x, c[1] + q * y, z) for q, z in ((r, z0), (r1, z1)) for x, y in ring(n)]; add(mat, V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], [(i % n / n * 3, z) for z in (z0, z1) for i in range(n)], tint)
    if "z" in caps and r > .002: add(mat, V[:n], [tuple(range(n))[::-1]], [(x, y) for x, y in ring(n, r)], tint)
    if "Z" in caps and r1 > .002: add(mat, V[n:], [tuple(range(n))], [(x, y) for x, y in ring(n, r1)], tint)


def tube(mat, pts, r, n=8, tint=WHITE, caps=True):
    """Round bar through a list of points."""
    pts = [Vector(q) for q in pts]; V, F = [], []
    for i, q in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); b = d.cross(a); V += [q + (a * x + b * y) * r for x, y in ring(n)]
    for i in range(len(pts) - 1): F += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    if caps: F += [tuple(range(n))[::-1], tuple(range(len(V) - n, len(V)))]
    add(mat, V, F, [(0, 0)] * len(V), tint)


def disc(mat, c, r, n, facing, tint=WHITE, a=0.0):
    """Flat round plate, `facing` a direction."""
    d = Vector(facing).normalized(); e = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); g = d.cross(e); add(mat, [Vector(c) + (e * x + g * y) * r for x, y in ring(n, a=a)], [tuple(range(n))], ring(n, .5), tint)


def sign(name, c, u, w, h, face):
    """A picture from the sheet of signs: centre c, reading direction u, size w x h."""
    x0, y0, x1, y1 = SIGN[name]; c, u, z = Vector(c), Vector(u), Vector((0, 0, 1)); mat = "LAMP_sign" if name in ("exit", "main", "balcony", "clock") else "signs"
    V = [c - u * w / 2 - z * h / 2, c + u * w / 2 - z * h / 2, c + u * w / 2 + z * h / 2, c - u * w / 2 + z * h / 2]; f = (0, 1, 2, 3) if (V[1] - V[0]).cross(V[3] - V[0]).dot(Vector(face)) > 0 else (3, 2, 1, 0); add(mat, V, [f], [(x0, 1 - y1), (x1, 1 - y1), (x1, 1 - y0), (x0, 1 - y0)])


def letters(mat, s, width, height, depth, c, tint=WHITE, res=2):
    """Extruded capitals centred on c on a wall that faces the entrance (towards -y)."""
    cu = bpy.data.curves.new("t", "FONT"); cu.body, cu.align_x, cu.align_y = s, "CENTER", "CENTER"; cu.font = bpy.data.fonts.load(next(f for f in ("/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf") if os.path.exists(f))); cu.extrude, cu.resolution_u = .5, res
    ob = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); v = np.array([q.co for q in me.vertices]); lo, hi = v.min(0), v.max(0); m = (lo + hi) / 2
    V = [(c[0] + (x - m[0]) * width / (hi[0] - lo[0]), c[1] - z * depth, c[2] + (y - m[1]) * height / (hi[1] - lo[1])) for x, y, z in v]; x0, y0, x1, y1 = SIGN["mirror"]; add(mat, V, [tuple(q.vertices) for q in me.polygons], [(x0 + (x1 - x0) * (x - lo[0]) / (hi[0] - lo[0]), 1 - y1 + (y1 - y0) * (y - lo[1]) / (hi[1] - lo[1])) for x, y, z in v], tint);          # polished steel mirrors the bright front and the dark timber across the lobby
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ lamps
WARM, COOL, VIOLET, BLUE_L, PEACH, DAY = (1., .77, .52), (.93, .96, 1.), (.17, .09, 1.), (.20, .09, 1.), (1., .52, .30), (.95, .98, 1.)


def lamp(p, d, w, color=COOL, size=.15, size_y=None, spread=170):
    """Area lamp at p that shines along d: a disc, or a strip of size x size_y along the horizontal or, for walls, upright."""
    LAMPS.append((tuple(p), tuple(d), w, color, size, size_y, spread, None))


def strip(a, b, d, w, color, width=.02, spread=170):
    """Light strip from a to b that shines along d; w is watts per metre."""
    a, b = Vector(a), Vector(b); LAMPS.append((tuple((a + b) / 2), tuple(d), w * (b - a).length, color, (b - a).length, width, spread, tuple((b - a).normalized())))


def downlight(x, y, z, w=30, r=.085, color=COOL, n=(0, 0, -1), spread=172):
    n = Vector(n); disc("LAMP_white", Vector((x, y, z)) + n * .010, r, 14, n); d = Vector(n).normalized(); e = d.cross(Vector((0, 1, 0))).normalized(); g = d.cross(e); c = Vector((x, y, z)) + n * .012
    V = [c + (e * a + g * b) * q for q in (r, r * 1.32) for a, b in ring(14)]; F = [(i, (i + 1) % 14, 14 + (i + 1) % 14, 14 + i) for i in range(14)]; m = (Vector(V[1]) - Vector(V[0])).cross(Vector(V[15]) - Vector(V[0]))
    add("paint", V, F if m.dot(n) > 0 else [f[::-1] for f in F], [(0, 0)] * 28, CEILING); lamp((x, y, z - .03), n, w, color, r * 2, spread=spread)


# ------------------------------------------------------------------ wall panels
GROOVE = .032
SIDE = 36 * pi / 180
STRIPES = {"T": [("L", 2), ("D", 9), ("L", 16), ("D", 9), ("L", 3)], "T4": [("M", 1), ("L", 11), ("X", 14), ("L", 10), ("M", 3)], "B": [("L", 2), ("D", 7), ("L", 2), ("L", 5), ("M", 6), ("L", 5), ("L", 2), ("D", 5), ("L", 3)],
           "C": [("L", 6), ("D", 10), ("L", 6)], "P": [("L", 7), ("D", 9), ("L", 7)], "E": [("D", 4)]}


def profile(L, wide, d=.05):
    """Plan of a panel: short returns at both ends, two facets turned by 36 degrees, a flat front. Points (along, out)."""
    f = .29 if wide else min(.13, L * .19); e = .012; a = f * cos(SIDE); return [(e, 0), (e, d), (e + a, d + f * sin(SIDE)), (L - e - a, d + f * sin(SIDE)), (L - e, d), (L - e, 0)]


def panel(p, q, z0, z1, kind, cap=True, flip=False, n=None, skirt=True, lamps=True):
    """Slatted panel between the plan points p and q. The room lies to the side of n. z0 may differ at both ends (sloping floor)."""
    p, q = Vector((*p, 0)), Vector((*q, 0)); t = (q - p).normalized(); L = (q - p).length; nn = Vector((-t.y, t.x, 0)); nn = nn if n is None or nn.dot(Vector((*n, 0))) > 0 else -nn; wide = kind in "BT4T"; C = TAN if kind in ("T", "T4") else BROWN; capc = CAP_T if kind in ("T", "T4") else CAP_B
    za, zb = z0 if isinstance(z0, tuple) else (z0, z0); P = profile(L, wide); at = lambda a, o, g=0.0: p + t * a + nn * o; top = z1 - (.24 if cap else 0); foot = .12 if skirt else 0.0
    S_ = STRIPES[kind]; S_ = S_[::-1] if flip else S_; run = [0.0]
    for a, b in zip(P, P[1:]): run.append(run[-1] + math.dist(a, b))
    total = run[-1]; k = total / sum(w for _, w in S_); marks, c = [0.0], 0
    for _, w in S_: c += w; marks.append(c * k)
    color = lambda s: lin("#9d7e5b") if s == "X" else C[s]; off = rnd.random() * 1.28; hue = rnd.uniform(.94, 1.06)
    cuts = sorted({round(v, 5) for v in marks + run}); point = lambda s: next((Vector(P[i]).lerp(Vector(P[i + 1]), (s - run[i]) / max(run[i + 1] - run[i], 1e-6)) for i in range(len(P) - 1) if s <= run[i + 1] + 1e-6), Vector(P[-1]))
    for s0, s1 in zip(cuts, cuts[1:]):
        if s1 - s0 < 2e-3: continue
        a, b = point(s0), point(s1); col = tuple(v * hue for v in color(S_[max(0, sum(1 for m in marks[1:-1] if m <= s0 + 1e-4))][0])); A, B = at(a.x, a.y), at(b.x, b.y); d = nn * (b.x - a.x) - t * (b.y - a.y); fa, fb = za + (zb - za) * a.x / L + foot, za + (zb - za) * b.x / L + foot
        quad("slats", (A.x, A.y, fa), (B.x, B.y, fb), (B.x, B.y, top), (A.x, A.y, top), d, tint=col, dens=.8, uv=lambda r, u, v, s0=s0: ((off + s0 + u) / 1.28, r.z / 1.28))

    def mould(o, lo, hi, tint, caps, slope=0.0):
        """The panel's outline, o larger, as a moulding. `slope` is the rise of the floor along the panel."""
        g = [(P[0][0] - o, 0), (P[1][0] - o, P[1][1] + o * .5), (P[2][0] - o * .3, P[2][1] + o), (P[3][0] + o * .3, P[3][1] + o), (P[4][0] + o, P[4][1] + o * .5), (P[5][0] + o, 0)]; R = [at(*c) for c in g]
        for (ga, a), (gb, b) in zip(zip(g, R), list(zip(g, R))[1:]):
            d = nn * (gb[0] - ga[0]) - t * (gb[1] - ga[1]); ea, eb = slope * ga[0] / L, slope * gb[0] / L; quad("wood", (a.x, a.y, lo + ea), (b.x, b.y, lo + eb), (b.x, b.y, hi + eb), (a.x, a.y, hi + ea), d, tint=tint, dens=.7, tex=1.2)
        for z, d in ((lo, -1), (hi, 1)):
            if ("z" if d < 0 else "Z") in caps: poly("wood", [(c.x, c.y, z) for c in R], (0, 0, d), tint=tint, dens=.6, tex=1.2)
    if skirt: mould(.012, za, za + foot, WOOD, "", zb - za)
    if cap:
        mould(.016, top - .005, top + .030, capc, "z"); mould(.006, top + .030, top + .040, WOOD_D, ""); mould(.028, top + .040, top + .066, capc, "z"); mould(.016, top + .066, top + .076, WOOD_D, ""); mould(.046, top + .076, z1, capc, "zZ")
        if lamps:                                                      # small lamps on the cap throw fans of light on the wall above
            for a in ((.27, .73) if wide else (.5,)):
                c = at(L * a, .10); disc("LAMP_white", (c.x, c.y, z1 + .012), .028, 10, (0, 0, 1)); lamp((c.x, c.y, z1 + .03), Vector((0, 0, 1)) - nn * .40, 2.2, (.90, .88, 1.), .05, spread=120)
    return at


def recess(a, b, z0, z1, n, w=5.0, both=True, inset=.05, d=.045):
    """Blue light strips hidden behind the edges of two neighbouring panels; a and b are the plan points where the wall is open."""
    a, b, n = Vector((*a, 0)), Vector((*b, 0)), Vector((*n, 0)).normalized(); t = (b - a).normalized()
    for p, s in ((a, 1), (b, -1)) if both else ((a, 1),):
        c = p + t * s * inset + n * d; strip((c.x, c.y, z0 + .1), (c.x, c.y, z1), t * s - n * .55, w, VIOLET, .02)


# ------------------------------------------------------------------ main floor and side walls
def house():
    xs = [0, .55, 1.1, 3.2, 5.6, 8.0, 8.75, 8.95, 9.2, 9.45, 10.2, 11.5]; xs = [-x for x in xs[:0:-1]] + xs; ys = sorted([-18.2, -17.4, -16.5, -15.5, -14.4, *ROW_Y, *(y - .45 for y in ROW_Y), 1.0, 2.0, 3.0, 4.0, 4.9])
    surf("tiles", lambda u, v: (xs[round(u * (len(xs) - 1))], ys[round(v * (len(ys) - 1))], floor(xs[round(u * (len(xs) - 1))], ys[round(v * (len(ys) - 1))])), len(xs) - 1, len(ys) - 1, (0, 0, 1), dens=.75, uv=lambda q, a, b: (q.x / 2.4, q.y / 2.4))
    for s in (-1, 1):
        m = lambda p: (s * p[0], p[1])
        # felt behind the front panels, then the alcove with the emergency exit, then the wall up to the rear corner
        for a, b in zip(WALL, WALL[1:]): z0 = aisle_level(max(a[1], b[1])) - .02; quad("felt", (*m(a), z0), (*m(b), z0), (*m(b), 7.0), (*m(a), 7.0), (-s, 0, 0), tint=FELT, tex=.5, dens=1.0)
        back = [(10.98, -6.44), (10.00, -6.62)]; d = -6.98; f0 = aisle_level(-6.6)
        quad("felt", (*m(back[0]), 2.62), (*m(back[1]), 2.62), (*m(back[1]), 7.0), (*m(back[0]), 7.0), (0, 1, 0), tint=FELT, tex=.5)
        quad("felt", (s * 10.98, d, f0), (s * 9.9, d, f0), (s * 9.9, d, 2.62), (s * 10.98, d, 2.62), (0, 1, 0), tint=FELT, tex=.5); quad("felt", (s * 9.95, -6.6, f0), (s * 9.95, d, f0), (s * 9.95, d, 2.62), (s * 9.95, -6.6, 2.62), (s, 0, 0), tint=FELT, tex=.5, dens=.5)
        box("paint", s * 10.96, s * 11.02, d, -6.42, f0, 2.62, "x" if s > 0 else "X", tint=TEAL); quad("paint", (s * 9.95, d, 2.62), (s * 11.0, d, 2.62), (s * 11.0, -6.4, 2.62), (s * 9.95, -6.4, 2.62), (0, 0, -1), tint=FELT, dens=.5)
        door(s * 10.42, d + .001, f0, .88, 2.02, (-s, 0), (0, 1)); box("felt", s * 9.98, s * 11.0, -6.62, -6.30, 2.62, 2.74, "yYzZxX", tint=tuple(c * .8 for c in FELT), tex=.5, dens=.6)
        with fine(): sign("emergency", (s * 10.42, -6.50, 3.02), (-1, 0, 0), .40, .24, (0, 1, 0)); box("paint", s * 10.20, s * 10.64, -6.52, -6.46, 3.15, 3.21, tint=STEEL)
        # narrow pair at the corner of the alcove, with a bright strip between its halves
        for a, b in ((-6.30, -6.38), (-6.44, -6.56)): obox("slats", (s * 10.86, a), (0, -1), a - b, .14 * (1 if s < 0 else -1), aisle_level(a) + .02, 5.42, "aAbB", tint=BROWN["D"], dens=.7, tex=1.28)
        box("wood", s * 10.80, s * 11.02, -6.62, -6.24, 5.42, 5.62, tint=CAP_B, dens=.7); quad("LAMP_violet", (s * 10.90, -6.385, .7), (s * 10.90, -6.435, .7), (s * 10.90, -6.435, 5.4), (s * 10.90, -6.385, 5.4), (-s, 0, 0)); strip((s * 10.84, -6.41, .7), (s * 10.84, -6.41, 5.4), (-s, .1, 0), 4, VIOLET)
        lamp((s * 10.78, -6.40, 5.65), (0, 0, 1), 4, (.86, .88, 1.), .05, spread=120)
        for p, q, top, kind in PANELS:
            z = (aisle_level(p[1]), aisle_level(q[1])); panel(m(p), m(q), z, top, kind, n=(-s, 0), flip=False)
        gaps = [((9.55, 3.38), (9.55, 3.38)), ((9.99, 2.54), (9.86, 2.73)), ((10.02, .52), (10.29, 1.86)), ((10.24, -1.55), (10.34, -.60)), ((10.72, -3.43), (10.55, -2.73)), ((11.20, -5.31), (10.82, -4.65)), ((9.79, -8.64), (9.58, -7.78 - .77)), ((9.58, -7.79), (9.47, -7.60))]
        tops = [0, 4.4, 5.2, 5.2, 5.3, 5.6, 5.3, 5.3]
        for (a, b), t in zip(gaps[1:], tops[1:]): recess((s * (a[0] + .02), a[1]), (s * (b[0] + .02), b[1]), aisle_level(a[1]) + (2.35 if t == 5.2 and a[1] < -1 or t == 5.3 and a[1] < -3 and a[1] > -4 else 0), t, (-s, 0), w=8)
        quad("LAMP_violet", (s * 9.97, 2.60, .3), (s * 9.945, 2.635, .3), (s * 9.945, 2.635, 4.32), (s * 9.97, 2.60, 4.32), (-s, -.3, 0))
        # two exits between the light panels: blue leaves in teal frames under a blue ledge
        for a, b, name in (((10.69, -3.42), (10.53, -2.72), "exit"), ((10.24, -1.53), (10.34, -.63), "lamps")):
            u = Vector((b[0] - a[0], b[1] - a[1])).normalized(); c = ((a[0] + b[0]) / 2 + .06, (a[1] + b[1]) / 2); w = min(.84, math.dist(a, b) - .06); f1 = aisle_level(c[1]); door(s * c[0], c[1], f1, w, 2.05, (s * u.x, u.y), (-s, 0)); L = math.dist(a, b)
            obox("felt", (s * (a[0] - .03), a[1]), (s * u.x, u.y), L, -s * .22, f1 + 2.10, f1 + 2.22, "bBzZ", tint=tuple(q * .8 for q in FELT), tex=.5, dens=.6)
            with fine():
                k = (s * (c[0] - .10), c[1]); w_ = (s * u.x, u.y, 0) if s < 0 else (-s * u.x, -u.y, 0)
                if name == "exit": sign("exit", (*k, f1 + 2.42), w_, .36, .18, (-s, 0, 0)); sign("exit", (k[0] + s * .012, k[1], f1 + 2.42), w_, .36, .18, (s, 0, 0)); box("paint", k[0] - .03, k[0] + .03, k[1] - .19, k[1] + .19, f1 + 2.52, f1 + 2.58, tint=STEEL)
                else: twin_lamp(k, f1 + 2.42, (-s, 0))
        # from the front of the balcony to the rear corner, upper and lower floor
        y0, y1 = -8.66, CORNER; quad("felt", (s * 9.86, y0, .4), (s * side_x(REAR), REAR, .7), (s * side_x(REAR), REAR, BAL_Z - .05), (s * 9.86, y0, BAL_Z - .05), (-s, 0, 0), tint=FELT, tex=.5, dens=.8); quad("felt", (s * 9.86, y0, BAL_Z - .05), (s * side_x(CORNER), CORNER, BAL_Z - .05), (s * side_x(CORNER), CORNER, 7.9), (s * 9.86, y0, 7.0), (-s, 0, 0), tint=FELT, tex=.5, dens=.9); quad("felt", (s * 9.62, -8.55, .4), (s * 9.86, -8.66, .4), (s * 9.86, -8.66, 7.0), (s * 9.62, -8.55, 7.0), (-s, 0, 0), tint=FELT, tex=.5, dens=.5)
        for a, b in ((WALL[-1], (10.98, -6.44)), ((10.00, -6.62), (9.52, -7.60)), ((9.52, -7.60), (9.62, -7.79)), ((9.62, -7.79), (9.62, -8.55))): quad("felt", (*m(a), .4), (*m(b), .4), (*m(b), 7.0), (*m(a), 7.0), (-s, .3, 0), tint=FELT, tex=.5, dens=.7)
        X = lambda y, o=.05: (s * (side_x(y) - o), y)
        for a, b, top in ((-10.86, -9.92, 5.52), (-11.98, -11.02, 5.98)): panel(X(a), X(b), BAL_Z + .05, top, "C", n=(-s, 0))
        ex = -12.62; door(s * (side_x(ex) - .03), ex, BAL_Z + .05, .86, 2.05, (0, 1), (-s, 0), leaf=CREAM, frame=CREAM, louvre=True); obox("felt", X(-13.10, .02), (0, 1), .98, s * .24, BAL_Z + 2.17, BAL_Z + 2.29, "bBaAzZ", tint=tuple(q * .8 for q in FELT), tex=.5, dens=.6)
        panel(X(-13.02), X(-12.20), BAL_Z + 2.32, 6.95, "C", n=(-s, 0), skirt=False, lamps=False)
        for a in (-14.02, -15.12, -16.22): panel(X(a - .02), X(a + .84), BAL_Z + .05, 7.0, "C", n=(-s, 0), lamps=False)
        for a in (-13.16, -14.08, -15.20, -16.30): recess(X(a, 0), X(a + .06, 0), BAL_Z, 6.7, (-s, 0), w=5)
        with fine(): k = X(-13.58, .30); sign("exit", (*k, 5.95), (0, -s, 0), .34, .18, (-s, 0, 0)); twin_lamp(X(-13.58, .30), 6.22, (-s, 0))
        # under the balcony
        for a in (-10.72, -11.92, -13.10, -14.28, -15.46, -16.64): panel(X(a - .02), X(a + .80), row_level(a), SOFFIT + .02, "C", cap=False, n=(-s, 0), lamps=False)
        for a in (-10.75, -11.95, -13.13, -14.31, -15.49, -16.67): recess(X(a - .34, 0), X(a, 0), row_level(a), SOFFIT - .1, (-s, 0), w=5)
        # light strip under the skirting of the wall: a bright line on the floor
        for a, b in ((WALL[0], WALL[3]), (WALL[3], WALL[6]), (WALL[6], WALL[8]), (WALL[8], WALL[10]), (WALL[10], WALL[11])):
            c = lambda p: (s * (p[0] - .34), p[1], aisle_level(p[1]) + .055); strip(c(a), c(b), (-s, 0, -.6), 1.6, (1., .80, .74), .02)


def twin_lamp(c, z, n):
    """Emergency lamp with two eyes."""
    n = Vector((*n, 0)); t = Vector((-n.y, n.x, 0)); c = Vector((*c, z)); a, b = c - t * .15 - n * .03, c + t * .15 + n * .035; box("paint", a.x, b.x, a.y, b.y, z - .065, z + .065, tint=lin("#d9d7cf")); [disc("steel", c + t * q + n * .038 + Vector((0, 0, .01)), .045, 10, n, STEEL) for q in (-.085, .085)]


def door(x, y, z, w, h, u, n, leaf=None, frame=None, louvre=False):
    """Door leaf with frame and lever, centred on (x, y) on a wall that looks along n."""
    u, n = Vector((*u, 0)).normalized(), Vector((*n, 0)).normalized(); c = Vector((x, y, z)); frame = frame or TEAL; p = lambda a, b, o: c + u * a + Vector((0, 0, b)) + n * o; e = .06
    quad("felt" if leaf is None else "paint", p(-w / 2, .01, .02), p(w / 2, .01, .02), p(w / 2, h, .02), p(-w / 2, h, .02), n, tint=leaf or FELT, tex=.5)
    for a0, a1, b0, b1 in ((-w / 2 - e, -w / 2, 0, h + e), (w / 2, w / 2 + e, 0, h + e), (-w / 2, w / 2, h, h + e)):
        quad("paint", p(a0, b0, .05), p(a1, b0, .05), p(a1, b1, .05), p(a0, b1, .05), n, tint=frame)
        with fine():
            for a, d in ((a0, -1), (a1, 1)): quad("paint", p(a, b0, 0), p(a, b0, .05), p(a, b1, .05), p(a, b1, 0), u * d, tint=frame)
            quad("paint", p(a0, b1 if b0 == 0 else b0, 0), p(a1, b1 if b0 == 0 else b0, 0), p(a1, b1 if b0 == 0 else b0, .05), p(a0, b1 if b0 == 0 else b0, .05), (0, 0, 1 if b0 == 0 else -1), tint=frame)
    with fine():
        k = p(-w / 2 + .07, 1.0, .03); tube("steel", [k, k + n * .055, k + n * .055 + u * .11], .011, 6, STEEL); disc("steel", k + Vector((0, 0, .16)) + n * .004, .024, 10, n, STEEL)
        if louvre: [quad("paint", p(-w / 2 + .12, .16 + .045 * i, .021), p(w / 2 - .12, .16 + .045 * i, .021), p(w / 2 - .12, .19 + .045 * i, .040), p(-w / 2 + .12, .19 + .045 * i, .040), n, tint=tuple(q * .8 for q in CREAM)) for i in range(8)]


# ------------------------------------------------------------------ rear wall on both floors
def rear():
    w = OPEN[1] - OPEN[0]
    for s in (-1, 1):
        for a, b, z0, z1 in ((0, OPEN[0], .7, 3.7), (OPEN[1], side_x(REAR) + .05, .7, 3.7), (OPEN[0], OPEN[1], SOFFIT - .12, 3.7)): quad("felt", (s * a, REAR, z0), (s * b, REAR, z0), (s * b, REAR, z1), (s * a, REAR, z1), (0, 1, 0), tint=FELT, tex=.5)
        # cream frame of the opening, and the corridor behind it with cream sheets and blue lines
        for a, b in ((OPEN[0] - .10, OPEN[0]), (OPEN[1], OPEN[1] + .05)): quad("paint", (s * a, REAR + .06, .9), (s * b, REAR + .06, .9), (s * b, REAR + .06, SOFFIT), (s * a, REAR + .06, SOFFIT), (0, 1, 0), tint=CREAM)
        for x, d in ((OPEN[0], 1), (OPEN[1], -1)): quad("corridor", (s * x, REAR + .06, .88), (s * x, LOB, .88), (s * x, LOB, SOFFIT), (s * x, REAR + .06, SOFFIT), (s * d, 0, 0), tex=1.2, uv=lambda q, a, b: (q.y / 1.2, q.z / .68))
        for i in range(5): c = 1.2 * (i + 1); panel((s * (c - .45), REAR), (s * (c + .45), REAR), FLOOR0, SOFFIT + .02, "C", cap=False, n=(0, 1), lamps=False)
        panel((s * 6.75, REAR), (s * 7.53, REAR), FLOOR0, SOFFIT + .02, "C", cap=False, n=(0, 1), lamps=False); panel((s * 7.68, REAR), (s * 8.04, REAR), FLOOR0, SOFFIT + .02, "C", cap=False, n=(0, 1), lamps=False); panel((s * 9.82, REAR), (s * 10.52, REAR), FLOOR0, SOFFIT + .02, "C", cap=False, n=(0, 1), lamps=False)
        for i in range(6): recess((s * (.46 + 1.2 * i), REAR), (s * ((.74 if i < 5 else .73) + 1.2 * i), REAR), FLOOR0, SOFFIT - .06, (0, 1), w=5)
        for a, b in ((7.545, 7.665), (10.54, 10.86)): recess((s * a, REAR), (s * b, REAR), FLOOR0, SOFFIT - .06, (0, 1), w=4, inset=.02)
        with fine(): sign("exit", (s * 9.25, REAR + .16, 2.62), (-1, 0, 0), .40, .20, (0, 1, 0)); box("paint", s * 9.05, s * 9.45, REAR + .12, REAR + .155, 2.52, 2.76, tint=STEEL); sign("switch", (s * 7.60, REAR + .012, 2.05), (-1, 0, 0), .07, .11, (0, 1, 0))
        # upper wall beside the booth, and the corner that stands forward
        quad("felt", (s * 2.6, REAR, BAL_Z), (s * CORNER_X, REAR, BAL_Z), (s * CORNER_X, REAR, 7.9), (s * 2.6, REAR, 7.9), (0, 1, 0), tint=FELT, tex=.5); quad("felt", (s * CORNER_X, REAR, BAL_Z), (s * CORNER_X, CORNER, BAL_Z), (s * CORNER_X, CORNER, 7.9), (s * CORNER_X, REAR, 7.9), (-s, 0, 0), tint=FELT, tex=.5)
        dx = (9.50, 10.42)
        for a, b, z0, z1 in ((CORNER_X, dx[0], BAL_Z, 7.9), (dx[1], side_x(CORNER) + .1, BAL_Z, 7.9), (dx[0], dx[1], 5.72, 7.9)): quad("felt", (s * a, CORNER, z0), (s * b, CORNER, z0), (s * b, CORNER, z1), (s * a, CORNER, z1), (0, 1, 0), tint=FELT, tex=.5)
        box("felt", s * 9.42, s * 10.52, CORNER, CORNER + .24, 5.74, 5.86, tint=tuple(q * .8 for q in FELT), tex=.5, dens=.6)
        for x, d in ((dx[0], 1), (dx[1], -1)): quad("paint", (s * x, CORNER, BAL_Z), (s * x, CORNER - .30, BAL_Z), (s * x, CORNER - .30, 5.72), (s * x, CORNER, 5.72), (s * d, 0, 0), tint=CREAM)
        for i in range(4): c = 7.33 - 1.2 * i; panel((s * (c + .41), REAR), (s * (c - .41), REAR), BAL_Z + .3, 7.04, "C", n=(0, 1), lamps=False)
        for i in range(5): c = 7.33 + .6 - 1.2 * i; recess((s * min(c + .18, CORNER_X), REAR), (s * (c - .18), REAR), 4.6, 6.8, (0, 1), w=6)
        panel((s * 9.36, CORNER), (s * 8.62, CORNER), BAL_Z + .05, 7.1, "C", n=(0, 1), lamps=False); panel((s * 8.52, CORNER), (s * 7.92, CORNER), BAL_Z + .05, 7.1, "C", n=(0, 1), lamps=False); recess((s * 8.62, CORNER), (s * 8.52, CORNER), 3.8, 6.8, (0, 1), w=4, inset=.02); panel((s * CORNER_X, CORNER - .10), (s * CORNER_X, CORNER - .62), BAL_Z + .6, 7.04, "C", n=(-s, 0), lamps=False)
    panel((-.45, REAR), (.45, REAR), FLOOR0, SOFFIT + .02, "C", cap=False, n=(0, 1), lamps=False)


# ------------------------------------------------------------------ balcony
STEP_X = (7.62, 8.34)                                  # flights beside the blocks of seats
HALF = 8.40                                            # low walls between the flights and the way to the doors
TIER = [y - .24 for y in BAL_Y]                        # behind every row the floor rises
FLOOR_B = BAL_Z + .05


def balcony():
    xs = [9.55 * i / 24 for i in range(-24, 25)]; n = len(xs) - 1; X = lambda u: xs[min(n, round(u * n))]

    def strip_(mat, a, b, face, xm=9.55, **k):
        """Band along the curved front; a and b are (depth behind the front edge, height)."""
        e = xm / 9.55; surf(mat, lambda u, v: (X(u) * e, LIP(X(u) * e) - (a[0] + (b[0] - a[0]) * v), a[1] + (b[1] - a[1]) * v), n, 1, face, **k)
    lipk = dict(tint=LIPWOOD, tex=1.4, dens=.9)
    strip_("lipwood", (0, 4.125), (0, 4.26), (0, 1, 0), 9.24, **lipk); strip_("lipwood", (0, 4.26), (.17, 4.26), (0, 0, 1), 9.62, **lipk); strip_("lipwood", (.17, 4.26), (.17, FLOOR_B), (0, -1, 0), 9.62, **lipk); strip_("lipwood", (0, 4.125), (.14, 4.125), (0, 0, -1), 9.12, **lipk)
    strip_("lipwood", (0, 2.91), (0, 3.06), (0, 1, 0), 9.24, **lipk); strip_("lipwood", (0, 3.06), (.14, 3.06), (0, 0, 1), 9.12, **lipk); strip_("lipwood", (0, 2.91), (.38, 2.91), (0, 0, -1), 9.55, **lipk)
    strip_("felt", (.14, 4.125), (.04, 3.62), (0, 1, .3), 9.44, tint=FELT, tex=.5); strip_("felt", (.04, 3.62), (.14, 3.06), (0, 1, -.3), 9.44, tint=FELT, tex=.5)
    for s in (-1, 1):                                                                # the frame ends in an angle, like an arrow head
        out, inn = [(9.24, 4.26), (9.62, 3.60), (9.24, 2.91)], [(9.12, 4.125), (9.47, 3.61), (9.12, 3.06)]
        for i in (0, 1):
            a, b, c, d = out[i], out[i + 1], inn[i + 1], inn[i]; F = lambda p, o=0.0: (s * p[0], LIP(p[0]) - o, p[1]); quad("lipwood", F(a), F(b), F(c), F(d), (0, 1, 0), **lipk); quad("lipwood", F(c), F(d), F(d, .14), F(c, .14), (-s, 0, 0), **lipk); quad("lipwood", F(a), F(b), F(b, 1.0), F(a, 1.0), (s, 0, 1 if i == 0 else -1), **lipk)
        for a, b, d in ((inn[0], inn[1], (-1, -.4)), (inn[1], inn[2], (-1, .4))): strip((s * (a[0] - .02), LIP(a[0]) - .04, a[1]), (s * (b[0] - .02), LIP(b[0]) - .04, b[1]), (s * d[0], -.6, d[1]), 5, BLUE_L)
    for i in range(36):                                                              # blue light from behind both timber edges
        a, b = -9.1 + 18.2 * i / 36, -9.1 + 18.2 * (i + 1) / 36; strip((a, LIP(a) - .05, 4.11), (b, LIP(b) - .05, 4.11), (0, -.55, -1), 7, BLUE_L); strip((a, LIP(a) - .05, 3.07), (b, LIP(b) - .05, 3.07), (0, -.55, 1), 7, BLUE_L)
    rail = [(x * .955, LIP(x * .955) - .09, 4.55) for x in xs]
    tube("steel", rail, .024, 10, STEEL)
    for i in range(2, 48, 4): p = rail[i]; tube("steel", [(p[0], p[1], 4.26), p], .009, 6, STEEL, caps=False); cyl("steel", (p[0], p[1]), .035, 4.26, 4.266, 10, STEEL)
    # dark perforated underside with a row of lamps
    surf("mesh", lambda u, v: (X(u) * 1.0, (LIP(X(u)) - .38) * (1 - v) + (REAR - .02) * v, 2.912 + .02 * v), n, 1, (0, 0, -1), dens=.6, tint=(.5, .5, .5), uv=lambda q, a, b: (q.x / .32, q.y / .32))
    for s in (-1, 1): quad("mesh", (s * 9.55, -10.6, 2.93), (s * 11.1, -10.6, 2.93), (s * 11.1, -18.02, 2.93), (s * 9.55, -18.02, 2.93), (0, 0, -1), dens=.5, tint=(.5, .5, .5), uv=lambda q, a, b: (q.x / .32, q.y / .32))
    for x, y in ((1.75, -14.45), (3.44, -14.5), (5.07, -14.35), (6.65, -14.05), (8.15, -13.55), (9.55, -12.8)): [downlight(s * x, y, 2.905, 16) for s in (-1, 1)]
    # floors: the walk along the front, five tiers, the way to the doors behind the low walls
    side = side_x(-12) + .3
    surf("floorwood", lambda u, v: (X(u) * side / 9.55, (LIP(min(9.6, abs(X(u) * side / 9.55))) - .17) * (1 - v) + TIER[0] * v, FLOOR_B), n, 1, (0, 0, 1), dens=.8, uv=lambda q, a, b: (q.x / 1.7, q.y / 1.7))
    for s in (-1, 1): quad("floorwood", (s * (HALF + .06), TIER[0], FLOOR_B), (s * 11.1, TIER[0], FLOOR_B), (s * 11.1, CORNER - .4, FLOOR_B), (s * (HALF + .06), CORNER - .4, FLOOR_B), (0, 0, 1), dens=.6, uv=lambda q, a, b: (q.x / 1.7, q.y / 1.7))
    for i in range(1, 5):
        y0, y1, z = TIER[i - 1], (TIER[i] if i < 4 else REAR), FLOOR_B + RISE * i; inner = [(0, HALF)] if i < 3 else [(2.64, HALF)]
        for a, b in inner:
            for s in (-1, 1):
                quad("floorwood", (s * a, y0, z), (s * b, y0, z), (s * b, y1, z), (s * a, y1, z), (0, 0, 1), dens=.7, uv=lambda q, u, v: (q.x / 1.7, q.y / 1.7)); quad("floorwood", (s * a, y0, z - RISE), (s * b, y0, z - RISE), (s * b, y0, z), (s * a, y0, z), (0, 1, 0), dens=.8, tint=(.62, .55, .50), uv=lambda q, u, v: (q.x / 1.7, q.z / 1.7))
                with fine(): box("wood", s * a, s * b, y0 - .035, y0 + .012, z - .004, z + .008, "YZ", tint=lin("#8d7a4a"))
                # half steps in the flights, with a warm light under every edge
                x0, x1 = STEP_X; box("floorwood", s * x0, s * x1, y0, y0 + .32, z - RISE, z - RISE / 2, "Y" + ("xX"), dens=.8, tint=(.62, .55, .50), tex=1.7); quad("floorwood", (s * x0, y0, z - RISE / 2), (s * x1, y0, z - RISE / 2), (s * x1, y0 + .32, z - RISE / 2), (s * x0, y0 + .32, z - RISE / 2), (0, 0, 1), dens=.8, tex=1.7)
                with fine(): box("wood", s * x0, s * x1, y0 + .285, y0 + .332, z - RISE / 2 - .004, z - RISE / 2 + .008, "YZ", tint=lin("#8d7a4a"))
                for yy, zz in ((y0 + .006, z - .012), (y0 + .326, z - RISE / 2 - .012)): quad("LAMP_step", (s * (x0 + .03), yy, zz - .018), (s * (x1 - .03), yy, zz - .018), (s * (x1 - .03), yy, zz), (s * (x0 + .03), yy, zz), (0, 1, 0)); strip((s * (x0 + .03), yy + .012, zz), (s * (x1 - .03), yy + .012, zz), (0, .5, -1), 5, (1., .66, .38))
    for s in (-1, 1):                                                                # low walls, rising with the steps, timber cap
        a, b, c, d = -11.72, -12.30, -14.45, CORNER; f = lambda y: float(np.interp(y, (c, b), (5.40, 4.68))); P = [(a, 4.68), (b, 4.68), (c, 5.40), (d, 5.40)]
        for x, q in ((HALF - .06, -s), (HALF + .06, s)):
            for (y0, z0), (y1, z1) in zip(P, P[1:]): quad("paint", (s * x, y0, FLOOR_B), (s * x, y1, FLOOR_B), (s * x, y1, z1), (s * x, y0, z0), (q, 0, 0), tint=lin("#c3d0cc"), dens=.8)
        for (y0, z0), (y1, z1) in zip(P, P[1:]): quad("wood", (s * (HALF - .09), y0 + .01, z0 + .05), (s * (HALF + .09), y0 + .01, z0 + .05), (s * (HALF + .09), y1, z1 + .05), (s * (HALF - .09), y1, z1 + .05), (0, .1, 1), tint=WOOD_D, tex=1.2); [quad("wood", (s * (HALF + o), y0 + .01, z0 - .02), (s * (HALF + o), y1, z1 - .02), (s * (HALF + o), y1, z1 + .05), (s * (HALF + o), y0 + .01, z0 + .05), (s * o, 0, 0), tint=WOOD_D, tex=1.2) for o in (-.09, .09)]
        box("wood", s * (HALF - .09), s * (HALF + .09), a, a + .12, FLOOR_B, 4.73, tint=WOOD_D, tex=1.2)
    booth()


def booth():
    x, y, z0, z1 = 2.65, -14.93, BAL_Z + .3, 7.75; wx, w0, w1 = 1.30, 5.55, 6.88
    for a, b, c, d in ((-x, -wx, z0, z1), (wx, x, z0, z1), (-wx, wx, z0, w0), (-wx, wx, w1, z1)): quad("paint", (a, y, c), (b, y, c), (b, y, d), (a, y, d), (0, 1, 0), tint=BOOTH)
    d0, d1 = -15.55, -16.35                                                          # door on one side, window on the other
    for s in (-1, 1):
        zd, zt = (z0, 6.6) if s > 0 else (5.55, 6.88)
        for a, b, c, d in ((y, d0, z0, z1), (d1, REAR, z0, z1), (d0, d1, zt, z1), (d0, d1, z0, zd)):
            if d - c > .01: quad("paint", (s * x, a, c), (s * x, b, c), (s * x, b, d), (s * x, a, d), (s, 0, 0), tint=BOOTH)
        quad("gloss", (s * (x - .06), d0, zd), (s * (x - .06), d1, zd), (s * (x - .06), d1, zt), (s * (x - .06), d0, zt), (s, 0, 0), tint=lin("#0b0d12"))
        with fine():
            for a, b, c, d in ((d0 + .06, d0, zd - .06, zt + .06), (d1, d1 - .06, zd - .06, zt + .06), (d0, d1, zt, zt + .06), (d0, d1, zd - .06, zd)): box("paint", s * (x - .06), s * (x + .02), a, b, c, d, tint=CREAM)
    with fine(): sign("booth", (0, y - .10, (w0 + w1) / 2), (-1, 0, 0), 2 * wx, w1 - w0, (0, 1, 0))                          # the clouds of the ceiling are reflected in the glass
    with fine():
        for a, b, c, d in ((-wx - .06, -wx, w0 - .06, w1 + .06), (wx, wx + .06, w0 - .06, w1 + .06), (-wx, wx, w1, w1 + .06), (-wx, wx, w0 - .06, w0)): box("paint", a, b, y - .10, y + .02, c, d, tint=CREAM)
        box("gloss", -.02, .02, y - .10, y - .05, w0, w1, tint=DARK); sign("clock", (.02, y - .085, 6.74), (-1, 0, 0), .50, .17, (0, 1, 0)); box("gloss", -.24, .28, y - .12, y - .09, 6.64, 6.84, tint=DARK)
        for i in range(4): cyl("gloss", (-.45 + .30 * i, y - .16), .085, w0, w0 + .17, 10, DARK)          # follow spots behind the glass
    cornice([(-x, REAR), (-x, y), (x, y), (x, REAR)], .34, 7.16, .26, out=True)


def cornice(path, w, z, h, out=False, light=6.0):
    """White shelf along a wall at height z, w wide, with a light strip behind its edge that washes the wall and the ceiling above."""
    P = [Vector((*p, 0)) for p in path]; N = []
    for a, b in zip(P, P[1:]): t = (b - a).normalized(); N.append(Vector((-t.y, t.x, 0)) if out else Vector((t.y, -t.x, 0)))
    J = [P[0] + N[0] * w]
    for i in range(1, len(P) - 1): m = N[i - 1] + N[i]; J.append(P[i] + m * (w / max(m.dot(N[i]), .3)))
    J.append(P[-1] + N[-1] * w); zz = z if isinstance(z, list) else [z] * len(P)
    for i, (a, b, c, d) in enumerate(zip(P, P[1:], J, J[1:])):
        za, zb = zz[i], zz[i + 1]; quad("paint", (*a.xy, za), (*b.xy, zb), (*d.xy, zb), (*c.xy, za), (0, 0, -1), tint=CEILING, dens=.8); quad("paint", (*c.xy, za), (*d.xy, zb), (*d.xy, zb + h), (*c.xy, za + h), N[i], tint=CEILING, dens=1.0)
        o = N[i] * .012; quad("paint", (*(a + o).xy, za + h * .6), (*(b + o).xy, zb + h * .6), (*(b + o).xy, zb + .62), (*(a + o).xy, za + .62), N[i], tint=CEILING, dens=.8); k = (c - a) * .55; strip((*(a + k).xy, za + h + .02), (*(b + k).xy, zb + h + .02), -N[i] * .35 + Vector((0, 0, 1)), light, (.72, .78, 1.), .03)


# ------------------------------------------------------------------ ceiling
def tile_y(x): return float(np.interp(abs(x), (6.13, 7.2, 8.21, 9.18, 9.53), (4.68, 4.58, 4.31, 3.62, 3.42)))


LIPLINE = [(9.15, 3.30), (9.78, 1.85), (9.52, .55), (9.86, -.60), (9.78, -1.55), (10.06, -2.70), (10.20, -3.45), (10.28, -4.62), (10.62, -5.25), (10.22, -5.80), (9.28, -6.30), (8.94, -7.60), (8.98, -8.60), (9.20, -10.4), (9.46, -12.2), (9.98, -16.34)]
lip_z = lambda y: float(np.interp(y, (-17, -12.2, -6.4, 0, 3.3), (7.16, 6.88, 6.42, 6.12, 5.95)))


def cloud(front, rear_, xm, z, hf=.24, hr=.24, n=40, tint=CEILING, wash=0.0, ends=True):
    """Light band of the ceiling between two arcs. z(y) is the height of its underside."""
    X = lambda u: -xm + 2 * xm * u; surf("paint", lambda u, v: (X(u), front(X(u)) * (1 - v) + rear_(X(u)) * v, z(front(X(u)) * (1 - v) + rear_(X(u)) * v)), n, 2, (0, 0, -1), tint=tint, dens=.7)
    for c, h, d in ((front, hf, 1), (rear_, hr, -1)):
        if h: surf("paint", lambda u, v: (X(u), c(X(u)), z(c(X(u))) + h * v), n, 1, (0, d, 0), tint=tint, dens=1.0)
    if ends: [quad("paint", (s * xm, front(xm), z(front(xm))), (s * xm, rear_(xm), z(rear_(xm))), (s * xm, rear_(xm), z(rear_(xm)) + hr + .01), (s * xm, front(xm), z(front(xm)) + hf + .01), (s, 0, 0), tint=tint, dens=.8) for s in (-1, 1)]


def arc_light(c, xm, z, d, w, color, n=40, o=0.0):
    for i in range(n): a, b = -xm + 2 * xm * i / n, -xm + 2 * xm * (i + 1) / n; strip((a, c(a) + o, z(c(a))), (b, c(b) + o, z(c(b))), d, w, color, .03)


C_F, C_R, D_F, D_R, E_F, E_R = arc(-.99, 12.0), arc(-2.20, 11.9), arc(-4.58, 15.0), arc(-5.90, 16.1), arc(-8.05, 19.0), arc(-9.60, 40.6)
B_F, B_R, A_R, A_F = arc(2.45, 12.1), arc(1.10, 11.6), arc(2.76, 12.8), arc(3.18, 12.5)
B_Z = 5.07


def gap(rear_, front, xm, run=1.05, rise=.66):
    """Between two clouds the ceiling rises behind the first one, painted, where only the balcony sees it, and comes down to the next one as a
    black perforated board that faces the stage. Returns the height of the painted part."""
    X = lambda u: -xm + 2 * xm * u; low, top = lambda x: plane(rear_(x)) + .24, lambda x: plane(front(x)) + .24 + rise; mid = lambda x: max(front(x) + run, rear_(x) - 3.0) if front(x) + run < rear_(x) - .3 else rear_(x) - .3
    surf("paint", lambda u, v: (X(u), rear_(X(u)) * (1 - v) + mid(X(u)) * v, low(X(u)) * (1 - v) + top(X(u)) * v), 40, 2, (0, 0, -1), tint=CEILING, dens=.6); surf("mesh", lambda u, v: (X(u), mid(X(u)) * (1 - v) + (front(X(u)) + .01) * v, top(X(u)) * (1 - v) + (plane(front(X(u))) + .235) * v), 40, 1, (0, 1, -1), dens=.8, uv=lambda q, a, b: (a / .32, b / .32))
    return lambda x, y: low(x) + (top(x) - low(x)) * (rear_(x) - y) / (rear_(x) - mid(x))


def ceiling():
    up = lambda h: (lambda y: plane(y) + h)
    for s in (-1, 1):
        for (xa, ya), (xb, yb) in zip(LIPLINE[:-1], LIPLINE[1:]):
            za, zb = lip_z(ya), lip_z(yb); wa, wb = xa + 1.15, xb + 1.15; quad("paint", (s * xa, ya, za), (s * xb, yb, zb), (s * wb, yb, zb), (s * wa, ya, za), (0, 0, -1), tint=CEILING, dens=.9); quad("paint", (s * xa, ya, za), (s * xb, yb, zb), (s * xb, yb, zb + .24), (s * xa, ya, za + .24), (-s, 0, 0), tint=CEILING, dens=1.0)
            strip((s * (xa + .10), ya, za + .27), (s * (xb + .10), yb, zb + .27), (-s * .25, 0, 1), 6, (.70, .76, 1.), .03); strip((s * (xa + .03), ya, za - .012), (s * (xb + .03), yb, zb - .012), (s, 0, -.25), 1.3, PEACH, .02)
        W = [*WALL, (10.98, -6.44), (10.00, -6.62), (9.52, -7.60), (9.62, -7.79), (9.62, -8.55), (9.86, -8.66), (side_x(-11.1), -11.1)]
        for a, b in zip(W, W[1:]): quad("paint", (s * (a[0] - .015), a[1], lip_z(a[1]) + .16), (s * (b[0] - .015), b[1], lip_z(b[1]) + .16), (s * (b[0] - .015), b[1], 7.6), (s * (a[0] - .015), a[1], 7.6), (-s, .2, 0), tint=CEILING, dens=.7)
        # painted ceiling over the shelf, from the ends of the clouds to the wall
        ys = [3.4, 1.0, -2.0, -4.0, -6.0, -8.0, -11.1]; surf("paint", lambda u, v: (s * (7.0 + 4.3 * v), ys[round(u * 6)], plane(ys[round(u * 6)]) + .92), 6, 1, (0, 0, -1), tint=CEILING, dens=.6)
    cloud(C_F, C_R, 7.1, plane); cloud(D_F, D_R, 8.1, plane); cloud(E_F, E_R, 8.35, plane); h1, h2 = gap(C_R, D_F, 7.1), gap(D_R, E_F, 8.1)
    # black board between the band over the stage and the first cloud
    X = lambda u: -8.1 + 16.2 * u; bf = lambda x: min(B_R(x), tile_y(x) - .1 if abs(x) > 6.2 else 9); surf("mesh", lambda u, v: (X(u), bf(X(u)) * (1 - v) + (C_F(X(u)) - .02) * v, 5.38 * (1 - v) + (plane(C_F(X(u))) + .24) * v), 40, 2, (0, 0, -1), dens=.7, uv=lambda q, a, b: (a / .32, b / .32))
    for s in (-1, 1): quad("gloss", (s * 7.05, -.4, 5.9), (s * 10.3, -.4, 5.9), (s * 10.3, 4.2, 5.75), (s * 7.05, 4.2, 5.75), (0, 0, -1), tint=lin("#15161a"), dens=.4)
    arc_light(C_R, 6.9, up(.42), (0, -1, .45), 3.5, (.80, .84, 1.), o=-.07); arc_light(D_R, 7.9, up(.42), (0, -1, .45), 3.5, (.80, .84, 1.), o=-.07); arc_light(C_F, 6.8, up(.27), (0, .4, 1), 4, (.55, .60, 1.), o=.06); arc_light(E_R, 7.9, up(.08), (0, -1, .5), 5, PEACH, 30, o=-.05); arc_light(B_R, 7.4, lambda y: B_Z + .37, (0, -1, .55), 5, (.42, .40, 1.), 30, o=-.06)
    beam = arc(-10.44, 60); surf("paint", lambda u, v: (-8.35 + 16.7 * u, E_R(-8.35 + 16.7 * u) * (1 - v) + (beam(-8.35 + 16.7 * u) + .02) * v, plane(E_R(-8.35 + 16.7 * u)) + .26), 20, 1, (0, 0, -1), tint=CEILING, dens=.8)
    surf("paint", lambda u, v: (-8.35 + 16.7 * u, beam(-8.35 + 16.7 * u), 6.44 + .36 * v), 20, 1, (0, 1, 0), tint=CEILING); surf("paint", lambda u, v: (-8.6 + 17.2 * u, beam(-8.6 + 17.2 * u) - .70 * v, 6.44 + .03 * v), 20, 1, (0, 0, -1), tint=CEILING, dens=.8)
    surf("paint", lambda u, v: (-8.9 + 17.8 * u, beam(-8.9 + 17.8 * u) - .70, 6.47 + 1.28 * v), 20, 1, (0, -1, 0), tint=CEILING, dens=.7)
    for c, xs_ in ((arc(-1.49, 12.9), (.94, 2.80, 4.56, 6.21)), (arc(-5.17, 15.7), (.91, 2.91, 4.73, 6.55, 8.0)), (arc(-8.83, 20.3), (.97, 2.95, 4.85, 6.80))):
        for x in xs_: [downlight(s * x, c(x), plane(c(x)), 34) for s in (-1, 1)]
    for x, y in ((3.2, -7.05), (6.6, -6.05)): [downlight(s * x, y, h2(x, y) - .02, 20) for s in (-1, 1)]                          # hidden from the hall, seen from the balcony
    # dark ceiling over the balcony
    quad("paint", (-11.2, -11.1, 7.75), (11.2, -11.1, 7.75), (11.2, REAR - .02, 7.75), (-11.2, REAR - .02, 7.75), (0, 0, -1), tint=lin("#262a33"), dens=.5)
    for x, y in ((4.55, -16.75), (6.55, -16.75), (9.2, -13.9), (6.3, -13.2), (2.6, -12.6)): [downlight(s * x, y, 7.745, 26) for s in (-1, 1)]
    for s in (-1, 1):
        cornice([(s * p[0], p[1]) for p in ((side_x(-11.1), -11.1), (side_x(CORNER), CORNER), (CORNER_X, CORNER), (CORNER_X, REAR), (2.65, REAR))], .52, 7.14, .26, out=s < 0)
        cassette(s * 4.6, -14.35, 7.75, 7.75); cassette(s * 5.38, -1.93, 5.98, 6.45, s * .42); cassette(s * 5.55, -9.0, plane(-9.0) - .02, plane(-9.0) + .02, s * .27); cassette(s * 4.9, -6.55, 6.62, 7.05, s * .3)
        for x, y, z in ((2.82, -4.04, 6.37), (3.11, -7.57, 6.70)): n = Vector((0, .53, -.85)); c = Vector((s * x, y, z)) + n * .02; ring_plate(c, n, .07, .155)
    cassette(0, -2.62, 5.97, 6.45)
    with fine():
        for x, y in ((1.88, -1.42), (3.7, -.95), (1.9, -5.02), (3.8, -4.65), (5.6, -4.1), (1.95, -8.75), (3.9, -8.45), (5.8, -8.0), (0, -5.18), (0, -1.5)):
            for s in (-1, 1): z = plane(y); cyl("steel", (s * x, y), .035, z - .01, z, 8, STEEL, caps="z"); cyl("steel", (s * x, y), .012, z - .045, z - .01, 6, STEEL, r1=.012, caps="z")
    spots(0, -4.43, 5.93, 6, .39); spots(-5.93, -3.26, 5.87, 4, .43); spots(5.93, -3.26, 5.87, 4, .43)


def ring_plate(c, n, r0, r1):
    """Round outlet of the air conditioning: a white ring around a dark mouth."""
    n = Vector(n).normalized(); e = n.cross(Vector((0, 0, 1))).normalized(); g = n.cross(e); k = 20
    with fine(): V = [c + (e * a + g * b) * r + n * o for r, o in ((r1, 0), (r1 * .8, .035), (r0, .02)) for a, b in ring(k)]; F = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in (0, 1) for i in range(k)]; m = (V[1] - V[0]).cross(V[k] - V[0]); add("paint", V, F if m.dot(n) > 0 else [f[::-1] for f in F], [(0, 0)] * len(V), CEILING); disc("gloss", c + n * .015, r0, 16, n, DARK)


def cassette(x, y, z, top, a=0.0):
    """Ceiling unit with four slots around a grille, turned by a, boxed in black where the ceiling slopes."""
    c_, s_ = cos(a), sin(a); P = lambda u, v, w: (x + c_ * u - s_ * v, y + s_ * u + c_ * v, w); h, k = .46, .32
    for i in range(4):
        q, r = cos(i * pi / 2), sin(i * pi / 2); W = lambda u, v, w: P(q * u - r * v, r * u + q * v, w); n = Vector(P(q * 0 - r * 1, r * 0 + q * 1, 0)) - Vector((x, y, 0))
        if top > z + .03: quad("gloss", W(-h + .02, h - .02, z), W(h - .02, h - .02, z), W(h - .02, h - .02, top), W(-h + .02, h - .02, top), n, tint=DARK, dens=.4)
        quad("paint", W(-h, h, z - .04), W(h, h, z - .04), W(h, h, z), W(-h, h, z), n, tint=lin("#e3e1da"), dens=.6); quad("paint", W(-h, h, z - .04), W(h, h, z - .04), W(k, k, z - .042), W(-k, k, z - .042), (0, 0, -1), tint=lin("#e3e1da"), dens=.8)
        with fine(): quad("gloss", W(-.30, .345, z - .046), W(.30, .345, z - .046), W(.30, .41, z - .046), W(-.30, .41, z - .046), (0, 0, -1), tint=DARK)
    with fine(): quad("grille", P(-k, -k, z - .042), P(k, -k, z - .042), P(k, k, z - .042), P(-k, k, z - .042), (0, 0, -1), tint=lin("#b4b2ab"), tex=.05)


def spots(x, y, z, k, step):
    """Bar with k theatre spots that look at the stage."""
    with fine():
        w = step * (k - 1) / 2; top = z + .50; tube("gloss", [(x, y, z), (x, y, top)], .02, 8, DARK, caps=False); box("gloss", x - w - .03, x + w + .03, y - .02, y + .02, z - .02, z + .02, tint=DARK)
        for i in range(k):
            c = Vector((x - w + step * i, y + .10, z - .29)); d = Vector((rnd.uniform(-.12, .12), .86, -.42)).normalized(); e = d.cross(Vector((0, 0, 1))).normalized(); g = e.cross(d)
            tube("chrome", [c - d * .17, c - d * .10, c + d * .13], .108, 12, STEEL); disc("gloss", c + d * .132, .094, 12, d, lin("#1c3a44")); R = [c + d * .130 + (e * a + g * b) * r for r in (.094, .138) for a, b in ring(8, a=pi / 8)]; add("chrome", R, [(i_, (i_ + 1) % 8, 8 + (i_ + 1) % 8, 8 + i_) for i_ in range(8)] + [(8 + i_, 8 + (i_ + 1) % 8, (i_ + 1) % 8, i_) for i_ in range(8)], [(0, 0)] * 16, STEEL)
            for s in (-1, 1): tube("chrome", [c + e * .13 * s, c + e * .13 * s + Vector((0, 0, .24)), c + Vector((0, 0, .25))], .007, 5, STEEL, caps=False)


# ------------------------------------------------------------------ stage
DX, DY_ = [d[0] for d in DISC], [d[1] for d in DISC]
front_y = lambda x: float(np.interp(abs(x), DX, DY_))
STEP0, STEP_T, STEPS = 7.50, .275, 5                   # side flights: first riser, tread, number of risers
LECTERN, TABLE = (3.79, 4.27), (-5.50, -2.85, 6.05, 6.80)
GUESTS = [(-4.55, 5.05, .22), (-3.55, 5.10, .10)]
FLAGS = [(-5.86, 3.42, "ph"), (5.70, 3.42, "neu")]
STICKS = [(-3.0, 4.40, 4.82), (.05, 3.80, 4.90), (3.05, 4.35, 4.84)]


def stage():
    z, F = STAGE_Z, FRONT; xs = [6.93 * i / 56 for i in range(-56, 57)]; n = len(xs) - 1; X = lambda u: xs[min(n, round(u * n))]
    boards = lambda q, a, b: (q.y / 1.7, q.x / 1.7)
    surf("stagewood", lambda u, v: (X(u) * 6.4 / 6.93, (front_y(X(u) * 6.4 / 6.93) + .02) * (1 - v) + (STAGE_BACK + .02) * v, z), n, 3, (0, 0, 1), dens=1.1, uv=boards)
    for s in (-1, 1): quad("stagewood", (s * 6.4, 2.90, z), (s * 7.20, 3.05, z), (s * 7.20, 3.52, z), (s * 6.4, 3.52, z), (0, 0, 1), uv=boards, dens=.8)
    # parapet: dark boards with round heads every half metre, light slats between them
    pts = [(-x, y) for x, y in DISC[:0:-1]] + DISC; way = [0.0]
    for a, b in zip(pts, pts[1:]): way.append(way[-1] + math.dist(a, b))
    at = lambda s: (float(np.interp(s, way, [p[0] for p in pts])), float(np.interp(s, way, [p[1] for p in pts])))
    for i, s in enumerate(way):
        (xa, ya), (xb, yb) = at(max(0, s - .05)), at(min(way[-1], s + .05)); t = Vector((xb - xa, yb - ya, 0)).normalized(); m = Vector((t.y, -t.x, 0)); x, y = pts[i]; c = Vector((x, y, 0)); hw = .125
        R = [(-hw, .775)] + [(-hw * cos(pi * k / 10), .975 + hw * sin(pi * k / 10)) for k in range(11)] + [(hw, .775)]; P = lambda a, h, o: c + t * a + m * o + Vector((0, 0, h))
        poly("slats", [P(a, h, .018) for a, h in R], m, tint=lin("#6b3a26"), dens=1.0, uv=lambda q, i=i, t=t, c=c: ((i * .37 + (q - c).dot(t)) / 1.28, q.z / 1.28)); poly("wood", [P(a, h, -.012) for a, h in R], -m, tint=lin("#8c5a44"), dens=.7, tex=1.2)
        with fine():
            for (a, h), (b, k) in zip(R[1:-1], R[2:]): e = Vector((0, 0, 0)) + t * (k - h) * -1 + Vector((0, 0, b - a)); quad("gloss", P(a, h, -.014), P(b, k, -.014), P(b, k, .021), P(a, h, .021), e, tint=DARK)
        if i < len(way) - 1:
            a, b = s + hw - .01, way[i + 1] - hw + .01; (xa, ya), (xb, yb) = at(a), at(b); d = Vector((yb - ya, xa - xb, 0)); quad("slats", (xa, ya, .775), (xb, yb, .775), (xb, yb, RIM), (xa, ya, RIM), d, tint=lin("#b87d47"), dens=1.0, uv=lambda q, u, v, a=a: ((a + u) / 1.28, q.z / 1.28)); quad("wood", (xa, ya + .02, z), (xb, yb + .02, z), (xb, yb + .02, RIM), (xa, ya + .02, RIM), -d, tint=lin("#8c5a44"), dens=.5, tex=1.2)
            with fine(): u = Vector((xb - xa, yb - ya)).normalized(); obox("gloss", (xa, ya - .006), u, b - a, .034, RIM - .003, RIM + .005, "bBZ", tint=DARK)

    def band(mat, a, b, face, **k): surf(mat, lambda u, v: (X(u), front_y(X(u)) + a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v), n, 1, face, **k)
    w = dict(tint=WOOD, tex=1.4)
    band("lipwood", (-.085, .785), (0, .785), (0, 0, 1), **w); band("lipwood", (-.085, .64), (-.085, .785), (0, -1, 0), **w); band("lipwood", (-.085, .64), (.07, .64), (0, 0, -1), **w); band("felt", (.06, .64), (.17, .21), (0, -1, 0), tint=FELT, tex=.5, dens=1.2); band("lipwood", (.13, .21), (.18, .21), (0, 0, 1), **w); band("lipwood", (.13, F - .03), (.13, .21), (0, -1, 0), **w)
    band("LAMP_step", (-.012, .7862), (-.002, .7862), (0, 0, 1))
    for i in range(16):
        a, b = -6.85 + 13.7 * i / 16, -6.85 + 13.7 * (i + 1) / 16; strip((a, front_y(a) - .02, .80), (b, front_y(b) - .02, .80), (0, .5, 1), 1.5, (1., .66, .38)); strip((a, front_y(a) - .055, .632), (b, front_y(b) - .055, .632), (0, .75, -1), 9, BLUE_L)
    with fine(): [sign("sockets", (x, front_y(x) + .108, .44), (1, 0, 0), .24, .08, (0, -1, .2)) for x in (-.06, -3.75, 3.05)]
    # ends of the parapet and the flights behind them
    for s in (-1, 1):
        q = [(6.88, 2.875), (6.98, 2.85), (7.24, 3.02), (7.24, 3.52)]
        for a, b in zip(q, q[1:]): quad("slats", (s * a[0], a[1], F - .02), (s * b[0], b[1], F - .02), (s * b[0], b[1], RIM), (s * a[0], a[1], RIM), (s * (b[1] - a[1]), a[0] - b[0], 0), tint=lin("#b87d47"), uv=lambda p, u, v: (u / 1.28, p.z / 1.28))
        poly("wood", [(s * x, y, RIM + .002) for x, y in ((6.80, 2.90), (6.98, 2.84), (7.26, 3.01), (7.26, 3.09), (6.98, 2.93))], (0, 0, 1), tint=WOOD, tex=1.2)
        h = (z - F) / STEPS
        for i in range(STEPS):
            x1, zt = STEP0 - STEP_T * i, F + h * (i + 1); x0 = x1 - STEP_T if i < STEPS - 1 else 6.35; quad("stagewood", (s * x1, 3.52, zt), (s * x1, tile_y(x1) + .03, zt), (s * x0, tile_y(x0) + .03, zt), (s * x0, 3.52, zt), (0, 0, 1), tex=1.7); quad("wood", (s * x1, 3.52, zt - h), (s * x1, tile_y(x1) + .03, zt - h), (s * x1, tile_y(x1) + .03, zt), (s * x1, 3.52, zt), (s, 0, 0), tint=WOOD, tex=1.4); quad("wood", (s * x1, 3.52, F - .02), (s * x0, 3.52, F - .02), (s * x0, 3.52, zt), (s * x1, 3.52, zt), (0, -1, 0), tint=WOOD, tex=1.4, dens=.5)
            with fine(): box("gloss", s * (x1 - .035), s * (x1 + .004), 3.52, tile_y(x1), zt - .004, zt + .004, "Z" + ("X" if s > 0 else "x"), tint=DARK)
        # upholstered wall in squares beside the opening, with rail, loudspeakers and a lit skirting
        T = [6.13, 6.55, 7.0, 7.5, 8.0, 8.45, 8.85, 9.2, 9.70]; surf("grid", lambda u, v: (s * T[round(u * 8)], tile_y(T[round(u * 8)]), F - .02 + 5.7 * v), 8, 1, (0, -1, 0), uv=lambda q, a, b: (a / 1.22, (q.z - .12) / 1.22)); surf("wood", lambda u, v: (s * T[3 + round(u * 5)], tile_y(T[3 + round(u * 5)]) - .02, F - .01 + .12 * v), 5, 1, (0, -1, 0), tint=WOOD, tex=1.2)
        surf("wood", lambda u, v: (s * T[3 + round(u * 5)], tile_y(T[3 + round(u * 5)]) - .02 * (1 - v), F + .11), 5, 1, (0, 0, 1), tint=WOOD, tex=1.2, dens=.4)
        for a, b in ((7.6, 8.4), (8.4, 9.3)): strip((s * a, tile_y(a) - .06, F + .10), (s * b, tile_y(b) - .06, F + .10), (0, -1, -.7), 2.2, (1., .82, .78), .02)
        with fine():
            R = [(5.95, 4.52, 1.77), (6.38, 4.50, 1.77), (7.62, 4.29, .98), (7.86, 4.24, .94)]; tube("steel", [(s * x, y, h_) for x, y, h_ in R], .021, 8, STEEL); [tube("steel", [(s * x, y, h_ - .02), (s * x, y + .10, h_ - .08)], .009, 6, STEEL, caps=False) for x, y, h_ in ((6.3, 4.51, 1.77), (7.55, 4.30, 1.02))]
            for z0 in (4.42, 5.12): obox("gloss", (s * 8.52, 4.02), Vector((s * .90, -.44)).normalized(), .62, .34 * s, z0, z0 + .67, tint=lin("#0c0d0f")); obox("gloss", (s * 8.535, 3.995), Vector((s * .90, -.44)).normalized(), .56, .012 * s, z0 + .03, z0 + .64, tint=lin("#1b1c20"))
        # timber posts, curtain between them, side wall of the stage with its door, end post of the back wall
        box("slats", s * 5.86, s * 6.13, 4.50, 4.70, z, 5.02, "xXyY", tint=lin("#8a4f31"), tex=1.28); box("slats", s * 5.88, s * 6.14, 5.18, 5.34, z, 5.02, "xXyY", tint=lin("#8a4f31"), tex=1.28)
        W = [(6.02, 5.33), (6.52, 5.72), (6.42, 7.55)]
        for a, b in zip(W, W[1:]): quad("grid", (s * a[0], a[1], z), (s * b[0], b[1], z), (s * b[0], b[1], 5.9), (s * a[0], a[1], 5.9), (-s, -.4, 0), uv=lambda q, u, v: (.12 + .22 * ((u * .37) % 1), (q.z - .12) / 1.22), dens=.8)
        yd = 6.72; xd = 6.47
        for a, b, c, d in ((yd - .62, yd - .46, z, z + 2.24), (yd + .46, yd + .62, z, z + 2.24), (yd - .46, yd + .46, z + 2.08, z + 2.24)): box("felt", s * (xd - .14), s * (xd + .1), a, b, c, d, tint=tuple(q * .8 for q in FELT), tex=.5, dens=.7)
        door(s * (xd - .005), yd, z, .80, 2.02, (0, 1), (-s, 0), leaf=lin("#2b5d5c")); box("slats", s * 6.10, s * 6.42, 7.44, 7.70, z, 4.93, "xXy", tint=lin("#6f3f28"), tex=1.28)
        with fine(): sign("switch", (s * 6.02, 5.29, z + 1.28), (s, 0, 0), .16, .11, (0, -1, 0))
    for s, top_w, mid, foot in ((-1, 1.05, .34, .46), (1, .55, .42, .50)): curtain(s, top_w, mid, foot)
    # back wall of maple sheets with dark joints, base board, scalloped valance, warm light from behind its edges
    b0, b1, L = 1.21, 4.66, 5 * SHEET; quad("maple", (-L, STAGE_BACK, b0), (L, STAGE_BACK, b0), (L, STAGE_BACK, b1), (-L, STAGE_BACK, b1), (0, -1, 0), dens=1.2, uv=lambda q, u, v: (q.x / (2 * SHEET), (q.z - 4.293) / (2 * SHEET_H)))
    box("slats", -L, L, STAGE_BACK - .07, STAGE_BACK, z, b0, "yZ", tint=lin("#7a4730"), tex=1.28, turn=False); k = 20; V = 7.40; m = SHEET / 2
    for i in range(k):
        x0 = -L + m * i; e = 10; cusp = lambda t: 4.615 - .085 * sin(pi * t) ** .8; surf("slats", lambda u, v: (x0 + m * u, V, cusp(min(1, max(0, u))) * (1 - v) + 4.93 * v), e, 1, (0, -1, 0), tint=lin("#7d4630"), uv=lambda q, a, b, i=i: ((i * .61 + a) / 1.28, q.z / 1.28)); surf("wood", lambda u, v: (x0 + m * u, V + .03 * v, cusp(min(1, max(0, u)))), e, 1, (0, 0, -1), tint=WOOD_D, dens=.6)
    for i in range(8): a = -L + 2 * L * i / 8; strip((a, V + .10, 4.70), (a + 2 * L / 8, V + .10, 4.70), (0, .75, -1), 15, WARM); strip((a, STAGE_BACK - .055, 1.225), (a + 2 * L / 8, STAGE_BACK - .055, 1.225), (0, .55, 1), 9, WARM)
    for s in (-1, 1): strip((s * 6.09, STAGE_BACK - .05, 1.25), (s * 6.09, STAGE_BACK - .05, 4.6), (-s, .45, 0), 6, WARM)
    # LED wall on a black foot
    box("gloss", -2.41, 2.41, 6.50, 6.62, z, 4.31, tint=lin("#0b0c0e"), dens=.5); quad("screen", (-2.40, 6.495, 1.545), (2.40, 6.495, 1.545), (2.40, 6.495, 4.295), (-2.40, 6.495, 4.295), (0, -1, 0), uv=lambda q, u, v: ((q.x + 2.40) / 4.80, (q.z - 1.545) / 2.75)); LAMPS.append(((0, 6.44, 2.92), (0, -1, 0), 95.0, (.26, .72, 1.), 4.7, 2.7, 180, (1, 0, 0)))
    opening(); furniture()


def curtain(s, top_w, mid, foot):
    """Dark blue velvet, gathered at the post and tied at hip height."""
    n, m = 60, 10; z0, z1 = STAGE_Z + .02, 5.3; w = lambda h: float(np.interp(h, (0, .22, .30, .55, 1), (foot, mid + .04, mid, mid + (top_w - mid) * .45, top_w)))

    def f(u, v): h = v; ph = 2 * pi * u * 8.5 + .9 * sin(3 * v + s); a = .030 + .035 * w(h) / max(top_w, .5); return (s * (6.05 - w(h) * u - .02 * sin(ph * .5)), 4.92 + a * sin(ph) + .05 * u, z0 + (z1 - z0) * h)
    surf("velvet", f, n, m, (0, -1, 0), tint=lin("#2a1c50"), dens=1.0); surf("velvet", lambda u, v: (lambda p: (p[0], p[1] + .012, p[2]))(f(u, v)), n, m, (0, 1, 0), tint=lin("#2a1c50"), dens=.4)


def opening():
    """Band of light over the edge of the stage, slot of the curtain, inner band, and the ceiling above the stage."""
    flatz = lambda y: B_Z; cap = lambda x: tile_y(x) - .02 if abs(x) > 6.0 else 9; bf = lambda x: min(B_F(min(abs(x), 8.0)), cap(x)); n = 40; X = lambda u: -8.1 + 16.2 * u
    surf("paint", lambda u, v: (X(u), min(B_R(X(u)), bf(X(u))) * (1 - v) + bf(X(u)) * v, B_Z - .05 * (abs(X(u)) / 8.1) ** 2), n, 2, (0, 0, -1), tint=CEILING, dens=1.0); surf("paint", lambda u, v: (X(u), min(B_R(X(u)), bf(X(u))), B_Z - .05 * (abs(X(u)) / 8.1) ** 2 + .34 * v), n, 1, (0, -1, 0), tint=CEILING, dens=1.1)
    x1 = 6.1; Y = lambda u: -x1 + 2 * x1 * u; [surf("gloss", lambda u, v, c=c: (Y(u), c(Y(u)), B_Z + .9 * v), n, 1, (0, d, 0), tint=lin("#0a0a0c"), dens=.4) for c, d in ((B_F, 1), (A_R, -1))]; surf("gloss", lambda u, v: (Y(u), B_F(Y(u)) * (1 - v) + A_R(Y(u)) * v, B_Z + .9), n, 1, (0, 0, -1), tint=lin("#0a0a0c"), dens=.4)
    x2 = 6.35; Q = lambda u: -x2 + 2 * x2 * u; surf("paint", lambda u, v: (Q(u), A_R(Q(u)) * (1 - v) + (A_F(Q(u)) + .16 * (Q(u) / x2) ** 2) * v, B_Z), n, 1, (0, 0, -1), tint=CREAM, dens=1.0); surf("paint", lambda u, v: (Q(u), A_F(Q(u)) + .16 * (Q(u) / x2) ** 2, B_Z + .24 * v), n, 1, (0, 1, 0), tint=CREAM)
    e = lambda x: 12.2 - math.sqrt(7.82 ** 2 - x * x); hz = lambda y: 4.86 + .215 * (STAGE_BACK - y); t = [6.3 * i / 20 for i in range(-20, 21)]; E = lambda u: t[round(u * 40)]
    surf("paint", lambda u, v: (E(u), e(E(u)) * (1 - v) + 7.66 * v, hz(e(E(u)) * (1 - v) + 7.66 * v)), 40, 3, (0, 0, -1), tint=CREAM, dens=1.0); surf("paint", lambda u, v: (E(u), e(E(u)), hz(e(E(u))) + .12 * v), 40, 1, (0, -1, 0), tint=CREAM)
    quad("gloss", (-6.6, 2.9, 6.25), (6.6, 2.9, 6.25), (6.6, 7.7, 6.25), (-6.6, 7.7, 6.25), (0, 0, -1), tint=lin("#121215"), dens=.3); quad("gloss", (-6.6, 2.95, 5.25), (6.6, 2.95, 5.25), (6.6, 2.95, 6.25), (-6.6, 2.95, 6.25), (0, 1, 0), tint=lin("#121215"), dens=.2)
    with fine():
        for s in (-1, 1): [box("gloss", s * 4.2, s * 6.5, y, y + .06, 5.62, 5.72, "yYz", tint=lin("#26272b")) for y in (4.9, 5.5, 6.1, 6.7)]
    for x, y, w in ((1.2, 6.75, 16), (3.4, 6.2, 18), (4.6, 6.9, 14)): [downlight(s * x, y, hz(y), w, .075) for s in (-1, 1)]
    for x, y in ((0, 1.84 - .05), (.98, 1.80), (1.93, 1.93), (2.92, 2.14), (4.55, 2.78), (5.45, 3.22), (6.25, 3.70)):
        for s in ((1,) if x == 0 else (-1, 1)):
            if x: downlight(s * x, y, B_Z - .05 * (x / 8.1) ** 2, 26)
    for s in (-1, 1): cassette(s * 1.9, 5.75, 5.12, hz(5.29) + .01)
    for x, y, h in STICKS: sticks(x, y, h)


def sticks(x, y, z):
    """Lamp of crossed light bars on thin wires."""
    r = random.Random(round(x * 10)); L = [(1.32, .20, .05), (1.20, -.45, -.04), (.95, 1.15, .09), (.80, -1.0, .02), (1.05, .75, -.09), (.72, .05, .12), (.90, -.22, .16), (.62, 1.5, -.02), (.70, -.75, .19)]
    for i, (l, a, h) in enumerate(L):
        a += r.uniform(-.25, .25); c = Vector((x + r.uniform(-.22, .22), y + r.uniform(-.16, .16), z + h)); d = Vector((cos(a), sin(a) * .8, r.uniform(-.10, .10))).normalized() * l / 2; tube("LAMP_warm", [c - d, c + d], .021, 8)
        with fine(): [tube("steel", [c + d * k, (c + d * k).xy.to_3d() + Vector((0, 0, 5.90))], .0022, 3, STEEL, caps=False) for k in (-.7, .7)]
    for dx, dy in ((-.35, 0), (.35, .1), (0, -.1)): LAMPS.append(((x + dx, y + dy, z), (0, 0, -1), 34.0, WARM, .22, None, 360, None))


def furniture():
    z = STAGE_Z; lectern(*LECTERN); [armchair(x, y, a) for x, y, a in GUESTS]; [flag(*f) for f in FLAGS]
    # long table under a green cloth with pleats
    x0, x1, y0, y1 = TABLE; top = z + .92; G = lin("#1d7a43"); P = [(x0, y1), (x0, y0 + .12), (x0 + .12, y0), (x1 - .12, y0), (x1, y0 + .12), (x1, y1)]; run = [0.0]
    for a, b in zip(P, P[1:]): run.append(run[-1] + math.dist(a, b))
    n = 200; XY = lambda s: (float(np.interp(s, run, [p[0] for p in P])), float(np.interp(s, run, [p[1] for p in P])))

    def skirt(u, v):
        s = run[-1] * u; (xa, ya), (xb, yb) = XY(max(0, s - .02)), XY(min(run[-1], s + .02)); t = Vector((xb - xa, yb - ya)).normalized(); x, y = XY(s); a = (.012 + .022 * (1 - v)) * (sin(s * 41 + 1.5 * sin(s * 5.1)) + .35 * sin(s * 97)); return (x + t.y * (a + .03 * (1 - v)), y - t.x * (a + .03 * (1 - v)), z + .015 + (top - z - .03) * v)
    surf("velvet", skirt, n, 3, (0, -1, 0), tint=G, dens=.9); poly("velvet", [(x, y, top) for x, y in P], (0, 0, 1), tint=lin("#23874c")); surf("velvet", lambda u, v: (lambda p: (p[0], p[1] - .012, top - .05 + .052 * v))(XY(run[-1] * u)), 60, 1, (0, -1, 0), tint=lin("#14613a"))
    # planters at both ends of the parapet, a wedge loudspeaker, two microphone stands
    for s in (-1, 1): box("paint", s * 6.44, s * 7.12, 3.08, 3.34, z, z + .17, "xXyYZ", tint=lin("#d8d6ce"), dens=.6); plants(s * 6.78, 3.21, z + .16, .62, .20, 46)
    with fine():
        for x, y, a in ((5.05, 4.75, -.5), (-.95, 5.95, 0)): u = Vector((cos(a), sin(a), 0)); w = Vector((-sin(a), cos(a), 0)); c = Vector((x, y, z)); S_ = [(0, 0), (0, .06), (.22, .33), (.36, .30), (.36, 0)]; A, B = ([c + u * d + w * p + Vector((0, 0, h)) for p, h in S_] for d in (-.27, .27)); add("gloss", A + B, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, 5 + i, 5 + (i + 1) % 5, (i + 1) % 5) for i in range(5)], [(0, 0)] * 10, lin("#17181b"))
        x, y = LECTERN
        for dx, dy, tip in ((-.62, -.30, (.02, -.03)), (.60, -.22, (-.10, .02))):
            c = Vector((x + dx, y + dy, z)); [tube("gloss", [c + Vector((0, 0, .20)), c + Vector((.26 * cos(a), .26 * sin(a), .01))], .008, 5, DARK) for a in (.4, 2.5, 4.6)]; tube("gloss", [c + Vector((0, 0, .15)), c + Vector((0, 0, 1.15))], .011, 6, DARK); t = Vector((x + tip[0], y + tip[1] + .12, z + 1.34)); b = c + Vector((0, 0, 1.15)); tube("gloss", [b - (t - b) * .35, t], .008, 6, DARK); tube("gloss", [t, t + (t - b).normalized() * .15], .019, 8, lin("#2a2b2f")); tube("chrome", [t + (t - b).normalized() * .15, t + (t - b).normalized() * .20], .026, 8, STEEL)


def lectern(x, y):
    """Stand of 2026: grey curved front with the seal, dark violet sides, acrylic desk."""
    z = STAGE_Z; w = .29; F = [(-w, .02), (-w * .5, -.045), (0, -.065), (w * .5, -.045), (w, .02)]; h0, h1 = z + .05, z + 1.04; lean = lambda h: .05 * ((h - h0) / (h1 - h0)) ** 1.6
    surf("paint", lambda u, v: (x + F[round(u * 4)][0], y - .20 + F[round(u * 4)][1] - lean(h0 + (h1 - h0) * v), h0 + (h1 - h0) * v), 4, 4, (0, -1, 0), tint=lin("#c4c3cc"), dens=2)
    for s in (-1, 1): quad("paint", (x + s * w, y - .18, h0), (x + s * w, y + .16, h0), (x + s * w, y + .16, h1), (x + s * w, y - .23, h1), (s, 0, 0), tint=lin("#2c2440"), dens=2)
    quad("paint", (x - w, y + .16, h0), (x + w, y + .16, h0), (x + w, y + .16, h1), (x - w, y + .16, h1), (0, 1, 0), tint=lin("#1c1a22"), dens=1.5); box("gloss", x - .36, x + .36, y - .30, y + .24, z, h0, tint=DARK)
    with fine():
        c = Vector((x, y - .308, z + .73)); x0, y0, x1, y1 = SIGN["seal"]; m, r = 28, .155; V = [c + Vector((r * a, .0 + .022 * a * a - .008, r * b)) for a, b in ring(m)]; add("signs", V + [c], [(i, (i + 1) % m, m) for i in range(m)], [((x0 + x1) / 2 + a * (x1 - x0) / 2 * .985, 1 - ((y0 + y1) / 2 - b * (y1 - y0) / 2 * .985)) for a, b in ring(m)] + [((x0 + x1) / 2, 1 - (y0 + y1) / 2)])
        quad("steel", (x - w, y - .222, z + .42), (x + w, y - .222, z + .42), (x + w, y - .226, z + .435), (x - w, y - .226, z + .435), (0, -1, 0), tint=STEEL)
    a, b = Vector((x - .37, y - .36, z + 1.02)), Vector((x + .37, y - .36, z + 1.02)); c, d = Vector((x + .37, y + .20, z + 1.17)), Vector((x - .37, y + .20, z + 1.17)); up = Vector((0, 0, .015))
    for q, f in (((a, b, c, d), (0, -.2, -1)), ((a + up, b + up, c + up, d + up), (0, -.2, 1))): quad("GLASS_acrylic", *q, f)
    box("gloss", x - .19, x + .19, y - .12, y + .13, z + 1.115, z + 1.135, tint=lin("#2b2d32"), dens=1)


def armchair(x, y, a):
    """Dark wooden armchair with black leather, looks towards the hall (-y) turned by a."""
    M = Matrix.Translation((x, y, STAGE_Z)) @ Matrix.Rotation(a, 4, "Z"); W = lin("#4a2116"); K_ = lin("#1c1d20"); T = lambda p: M @ Vector(p)
    with fine():
        for s in (-1, 1): tube("wood", [T((s * .27, -.27, 0)), T((s * .27, -.27, .64)), T((s * .28, -.20, .675)), T((s * .27, .12, .66)), T((s * .25, .27, .62))], .021, 6, W); tube("wood", [T((s * .235, .30, 0)), T((s * .235, .25, .45)), T((s * .225, .30, .72)), T((s * .20, .36, .98))], .021, 6, W)
        tube("wood", [T((-.20, .36, .98)), T((-.10, .375, 1.01)), T((.10, .375, 1.01)), T((.20, .36, .98))], .026, 6, W)

        def cushion(P, Q, r):
            V = [T(p) for p in P + Q]; add("leather", V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], [(0, 0)] * 8, K_)
        cushion([(-.24, -.26, .39), (-.24, .25, .37), (.24, .25, .37), (.24, -.26, .39)], [(-.23, -.24, .46), (-.23, .24, .44), (.23, .24, .44), (.23, -.24, .46)], .02); cushion([(-.20, .285, .52), (-.20, .355, .95), (.20, .355, .95), (.20, .285, .52)], [(-.19, .235, .53), (-.19, .305, .94), (.19, .305, .94), (.19, .235, .53)], .02)


def flag(x, y, name):
    """Flag on an octagonal timber plinth with white and blue insets; the cloth hangs in folds."""
    z = STAGE_Z; oct_ = lambda r: ring(8, r, pi / 8); lo, hi = oct_(.27), oct_(.17); W = lin("#8a4a2c")
    with fine():
        for i in range(8):
            a, b, c, e = lo[i], lo[(i + 1) % 8], hi[(i + 1) % 8], hi[i]; q = [Vector((x + p[0], y + p[1], h)) for p, h in ((a, z + .05), (b, z + .05), (c, z + .47), (e, z + .47))]; m = sum(q, Vector()) / 4; n = (q[1] - q[0]).cross(q[3] - q[0]).normalized(); quad("wood", *q, n, tint=W, tex=1.2)
            for k, col, o in ((.66, lin("#f0eee6"), .004), (.44, lin("#23407f"), .008)): quad("paint", *(m + (p - m) * k + n * o for p in q), n, tint=col)
        cyl("wood", (x, y), .29, z, z + .055, 8, W); cyl("wood", (x, y), .19, z + .47, z + .50, 8, W); cyl("wood", (x, y), .075, z + .50, z + .535, 10, W); top = z + 2.98; tube("wood", [(x, y, z + .5), (x, y, top)], .019, 8, W); cyl("steel", (x, y), .028, top, top + .12, 8, GOLD, r1=.003, caps="z")
        x0, y0, x1, y1 = SIGN[name]; d = 1 if x < 0 else -1

        def f(u, v): w = .34 * u ** .8; return (x + d * (.02 + w * (1 - .25 * v) + .03 * sin(8 * u + 4 * v) * u), y - .03 - .09 * u * sin(12 * u + 1.7 * v) - .05 * u * v, top - .05 - .98 * v * (1 - .10 * u) - 1.05 * u ** 1.3)
        surf("signs2", f, 18, 9, (0, -1, 0), uv=lambda q, a, b: (0, 0)); p = PARTS["hall_d", "signs2"]; k = 19 * 10; p.uv[-k:] = [(x0 + (x1 - x0) * (i % 19) / 18, 1 - (y0 + (y1 - y0) * (i // 19) / 9)) for i in range(k)]


def plants(x, y, z, w, d, n):
    """Low planting of broad leaves."""
    with fine():
        for i in range(n):
            a, r = rnd.uniform(0, 2 * pi), rnd.uniform(.05, .16); c = Vector((x + rnd.uniform(-w / 2, w / 2), y + rnd.uniform(-d / 2, d / 2), z)); h = rnd.uniform(.06, .24); u = Vector((cos(a), sin(a), 0)); s = Vector((-u.y, u.x, 0)); g = lin(rnd.choice(("#4f8a2a", "#6aa336", "#3c7428", "#86b34a", "#7a3f35"))); m = c + u * r * .6 + Vector((0, 0, h)); e = c + u * (r + .10) + Vector((0, 0, h - rnd.uniform(-.03, .07)))
            add("leaf", [c, m + s * .038, e, m - s * .038], [(0, 1, 2, 3)], [(0, 0)] * 4, g)


# ------------------------------------------------------------------ lobby, corridors to the hall and stairs to the balcony
def lobby():
    F, L, G = FLOOR0, LOB, LOB - 2.63; Z = lambda h: F + h; X = LOB_X; D = LOB - 2.13; top = Z(2.66); m24 = lambda q, a, b: (q.x / 2.4, q.y / 2.4)
    quad("marble", (-X, G - .1, F), (X, G - .1, F), (X, L, F), (-X, L, F), (0, 0, 1), dens=1.0, uv=m24); quad("tiles", (-4.2, -23.0, F - .004), (4.2, -23.0, F - .004), (4.2, G, F - .004), (-4.2, G, F - .004), (0, 0, 1), dens=.6, uv=m24)
    quad("travertine", (-X, L, F), (X, L, F), (X, L, top), (-X, L, top), (0, -1, 0), dens=1.3, uv=lambda q, a, b: (q.x / 2.4, q.z / 2.4)); box("gloss", -X, X, L - .02, L, F, Z(.12), "yZ", tint=lin("#3b2024"), dens=.8)
    letters("LAMP_blue", "UNIVERSITY HALL", 6.14, .565, .004, (-.20, L - .012, Z(1.60))); letters("signs", "UNIVERSITY HALL", 6.10, .54, .055, (-.20, L - .085, Z(1.60)), (1.1, 1.08, 1.05), 5)
    for i in range(12): a = -3.2 + .5 * i; strip((a, L - .05, Z(1.60)), (a + .5, L - .05, Z(1.60)), (0, 1, 0), 3.0, VIOLET, .40)
    c = (0, L - .06, Z(2.33)); x0, y0, x1, y1 = SIGN["seal"]; m, r = 36, .29
    with fine():
        add("signs", [(c[0] + r * a, c[1] - .025, c[2] + r * b) for a, b in ring(m)], [tuple(range(m))], [((x0 + x1) / 2 + a * (x1 - x0) / 2 * .985, 1 - ((y0 + y1) / 2 - b * (y1 - y0) / 2 * .985)) for a, b in ring(m)]); V = [(c[0] + r * a, L - o, c[2] + r * b) for o in (.03, .087) for a, b in ring(m)]; add("chrome", V, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], [(0, 0)] * 2 * m, STEEL); add("LAMP_blue", [(c[0] + r * 1.09 * a, L - .010, c[2] + r * 1.09 * b) for a, b in ring(m)], [tuple(range(m))], [(0, 0)] * m)
        for x, h, col in ((3.52, 2.24, "#c22a22"), (3.40, 1.42, "#c22a22")): disc("gloss", (x, L - .04, Z(h)), .07, 14, (0, -1, 0), lin(col))
    desk(-1.95, 2.35, L - 1.13, L - .58, F)
    # dark front wall with thin steel lines; the glass doors stand beside it
    for a, b in ((-.10, X),): quad("gloss", (a, D, F), (b, D, F), (b, D, top), (a, D, top), (0, 1, 0), tint=lin("#1d1715"), dens=1.0); quad("gloss", (a, D, F), (a, G, F), (a, G, top), (a, D, top), (-1, 0, 0), tint=lin("#1d1715"), dens=1.0)
    with fine():
        for h in (.62, 1.36, 2.10): box("steel", -.10, X, D, D + .006, Z(h), Z(h) + .012, "Y", tint=STEEL)
        for h in (.09, 2.12, 2.60): box("gloss", -X, -.10, G - .05, G + .05, Z(h) - .05, Z(h) + .03, tint=lin("#221b19")) if h != .09 else [box("gloss", a, b, G - .05, G + .05, F, Z(.10), tint=lin("#221b19")) for a, b in ((-X, -2.05),)]
        for x in (-X + .04, -3.0, -2.05, -.15): box("gloss", x - .05, x + .05, G - .05, G + .05, F, top, tint=lin("#221b19"))
    for a, b, z0, z1 in ((-3.90, -3.05, Z(.1), Z(2.08)), (-2.95, -2.10, Z(.1), Z(2.08)), (-3.90, -.2, Z(2.16), Z(2.56))): quad("GLASS_front", (a, G, z0), (b, G, z0), (b, G, z1), (a, G, z1), (0, 1, 0)); quad("GLASS_front", (a, G - .01, z0), (b, G - .01, z0), (b, G - .01, z1), (a, G - .01, z1), (0, -1, 0))
    for x, s in ((-1.98, -1), (-.22, 1)):                                                # leaves stand open to the outside
        for o, f in ((.006, 1), (-.006, -1)): quad("GLASS_front", (x + o, G - .02, Z(.02)), (x + o, G - .90, Z(.02)), (x + o, G - .90, Z(2.06)), (x + o, G - .02, Z(2.06)), (f, 0, 0))
        with fine(): [box("steel", x - .02, x + .02, G - .90, G - .02, Z(h), Z(h) + .07, tint=STEEL) for h in (.01, 2.0)]; [tube("chrome", [(x + o, G - .80, Z(.45)), (x + o, G - .80, Z(1.75))], .019, 8, STEEL) for o in (-.07, .07)]; [tube("chrome", [(x - .07, G - .80, Z(h)), (x + .07, G - .80, Z(h))], .010, 6, STEEL) for h in (.60, 1.60)]
    # outside: a shallow porch that ends in daylight
    quad("LAMP_day", (-4.2, -22.98, F), (4.2, -22.98, F), (4.2, -22.98, Z(3.0)), (-4.2, -22.98, Z(3.0)), (0, 1, 0)); LAMPS.append(((-.4, -22.9, Z(1.6)), (0, 1, 0), 210.0, DAY, 7.6, 2.8, 180, (1, 0, 0))); quad("paint", (-4.2, -23, Z(2.95)), (4.2, -23, Z(2.95)), (4.2, G, Z(2.95)), (-4.2, G, Z(2.95)), (0, 0, -1), tint=CEILING, dens=.4); [quad("paint", (s * 4.2, -23, F), (s * 4.2, G, F), (s * 4.2, G, Z(3)), (s * 4.2, -23, Z(3)), (-s, 0, 0), tint=CREAM, dens=.4) for s in (-1, 1)]; quad("paint", (-4.2, G - .06, top - .02), (4.2, G - .06, top - .02), (4.2, G - .06, Z(3)), (-4.2, G - .06, Z(3)), (0, -1, 0), tint=CREAM, dens=.4); quad("gloss", (-.1, G - .06, F), (4.2, G - .06, F), (4.2, G - .06, top), (-.1, G - .06, top), (0, -1, 0), tint=lin("#1d1715"), dens=.4)
    # ceiling with two coffers, their perforated middle and a chandelier in each
    cy0, cy1 = L - 1.92, L - .34; C = [(-3.35, -.45), (.45, 3.35)]; xs = [-X, C[0][0], C[0][1], C[1][0], C[1][1], X]
    for a, b in ((G, cy0), (cy1, L)): quad("paint", (-X, a, top), (X, a, top), (X, b, top), (-X, b, top), (0, 0, -1), tint=CEILING)
    for a, b in zip(xs[::2], xs[1::2]): quad("paint", (a, cy0, top), (b, cy0, top), (b, cy1, top), (a, cy1, top), (0, 0, -1), tint=CEILING)
    for a, b in C:
        u, v = top + .16, top + .34; e = .42
        for p, q, f in (((a, cy0), (b, cy0), (0, 1, 0)), ((b, cy0), (b, cy1), (-1, 0, 0)), ((b, cy1), (a, cy1), (0, -1, 0)), ((a, cy1), (a, cy0), (1, 0, 0))): quad("paint", (*p, top), (*q, top), (*q, u), (*p, u), f, tint=CEILING); n = Vector(f); strip(Vector((*p, u - .03)) - n * -.02, Vector((*q, u - .03)) - n * -.02, n * .4 + Vector((0, 0, .6)), 2.2, (1., .72, .62), .02)
        for p0, p1, q0, q1 in ((a - .06, b + .06, cy0 - .06, cy0 + e), (a - .06, b + .06, cy1 - e, cy1 + .06), (a - .06, a + e, cy0 + e, cy1 - e), (b - e, b + .06, cy0 + e, cy1 - e)): quad("paint", (p0, q0, u), (p1, q0, u), (p1, q1, u), (p0, q1, u), (0, 0, -1), tint=CEILING)
        for p, q, f in (((a + e, cy0 + e), (b - e, cy0 + e), (0, 1, 0)), ((b - e, cy0 + e), (b - e, cy1 - e), (-1, 0, 0)), ((b - e, cy1 - e), (a + e, cy1 - e), (0, -1, 0)), ((a + e, cy1 - e), (a + e, cy0 + e), (1, 0, 0))): quad("paint", (*p, u), (*q, u), (*q, v), (*p, v), f, tint=CEILING)
        quad("mesh", (a + e, cy0 + e, v), (b - e, cy0 + e, v), (b - e, cy1 - e, v), (a + e, cy1 - e, v), (0, 0, -1), uv=lambda q, s, t: (q.x / .32, q.y / .32)); chandelier((a + b) / 2, (cy0 + cy1) / 2, v)
        for x in (a + .55, b - .55):
            for y in (cy0 + .21, cy1 - .21): downlight(x, y, u, 9, .06)
    for s in (-1, 1): ends(s)


def desk(x0, x1, y0, y1, F):
    """Reception desk of ribbed timber with framed blue panels, a glazed slot and a round middle."""
    h = 1.02; Lt = lin("#c98a50"); xm, r = .25, .36; body = [(x0, y1), (x0, y0), (xm - r, y0)] + [(xm - r * cos(pi * i / 10), y0 - .20 * sin(pi * i / 10)) for i in range(1, 10)] + [(xm + r, y0), (x1, y0), (x1, y1)]
    s = 0
    for a, b in zip(body, body[1:]): l = math.dist(a, b); quad("slats", (*a, F + .12), (*b, F + .12), (*b, F + h), (*a, F + h), (b[1] - a[1], a[0] - b[0], 0), tint=Lt, uv=lambda q, u, v, s=s: ((s + u) / 1.28, q.z / 1.28)); quad("wood", (*a, F), (*b, F), (*b, F + .12), (*a, F + .12), (b[1] - a[1], a[0] - b[0], 0), tint=lin("#b87a44"), tex=1.2); s += l
    quad("wood", (x0, y1, F), (x1, y1, F), (x1, y1, F + .72), (x0, y1, F + .72), (0, 1, 0), tint=lin("#a86c3c"), tex=1.2, dens=.5); quad("wood", (x0 + .03, y0 + .03, F + .72), (x1 - .03, y0 + .03, F + .72), (x1 - .03, y1, F + .72), (x0 + .03, y1, F + .72), (0, 0, 1), tint=lin("#8d4e30"), tex=1.2, dens=.7)
    o = .07; T = [(x0 - o, y0 - o), (xm - r - o * .5, y0 - o)] + [(xm - (r + o) * cos(pi * i / 10), y0 - .04 - (.20 + o) * sin(pi * i / 10)) for i in range(1, 10)] + [(xm + r + o * .5, y0 - o), (x1 + o, y0 - o)]; TB = [(x, y0 + .34) for x, _ in T]
    for z, f in ((F + h, -1), (F + h + .045, 1)): surf("lipwood", lambda u, v: (*(np.array(T[round(u * (len(T) - 1))]) * (1 - v) + np.array(TB[round(u * (len(T) - 1))]) * v), z), len(T) - 1, 1, (0, 0, f), tint=lin("#7c4a36"), tex=1.4)
    for a, b in zip(T, T[1:]): quad("lipwood", (*a, F + h), (*b, F + h), (*b, F + h + .045), (*a, F + h + .045), (b[1] - a[1], a[0] - b[0], 0), tint=lin("#93583c"), tex=1.4)
    for x in (x0 - o, x1 + o): quad("lipwood", (x, y0 - o, F + h), (x, y0 + .34, F + h), (x, y0 + .34, F + h + .045), (x, y0 - o, F + h + .045), (1 if x > 0 else -1, 0, 0), tint=lin("#93583c"), tex=1.4)
    for s_ in (-1, 1): a, b = (x0, x0 + .30) if s_ < 0 else (x1 - .30, x1); box("lipwood", a, b, y0 + .30, y1, F + h, F + h + .045, "xXYzZ", tint=lin("#7c4a36"), tex=1.4)
    with fine():
        for a, b in ((x0 + .12, xm - r - .08), (xm + r + .08, x1 - .12)):
            box("wood", a, b, y0 - .022, y0, F + .74, F + .96, tint=Lt, tex=1.2); quad("gloss", (a + .04, y0 - .023, F + .78), (b - .04, y0 - .023, F + .78), (b - .04, y0 - .023, F + .92), (a + .04, y0 - .023, F + .92), (0, -1, 0), tint=lin("#14100e")); w = (b - a) / 2
            for i in range(2): c = a + w * (i + .5); box("wood", c - .21, c + .21, y0 - .028, y0, F + .16, F + .66, tint=lin("#d69a5c"), tex=1.2); quad("felt", (c - .145, y0 - .030, F + .23), (c + .145, y0 - .030, F + .23), (c + .145, y0 - .030, F + .59), (c - .145, y0 - .030, F + .59), (0, -1, 0), tint=lin("#2430b8"), tex=.5)


def chandelier(x, y, top):
    """Gilt rings with hanging drops of crystal."""
    with fine():
        tube("gold", [(x, y, top), (x, y, top - .16)], .012, 6, GOLD); cyl("gold", (x, y), .06, top - .03, top, 12, GOLD); z = top - .14; r = .27
        for k, (q, dz) in enumerate(((.38, 0), (.42, -.07), (.95, -.13), (1.0, -.18), (.85, -.25), (.64, -.31), (.40, -.37), (.17, -.42))):
            rr = r * q; m = max(6, int(rr * 90)); tube("gold", [(x + rr * a, y + rr * b, z + dz) for a, b in ring(18) + ring(18)[:1]], .005, 4, GOLD, caps=False)
            for a, b in ring(m, rr, k): h, w = .045, .013; c = Vector((x + a, y + b, z + dz - .03)); add("LAMP_crystal" if rnd.random() < .5 else "crystal", [c + Vector(p) for p in ((0, 0, h * .7), (w, 0, 0), (0, w, 0), (-w, 0, 0), (0, -w, 0), (0, 0, -h))], [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)], [(0, 0)] * 6)
    LAMPS.append(((x, y, z - .30), (0, 0, -1), 26.0, (1., .74, .42), .16, None, 360, None))


STAIR_X, TREAD, RISERS = 5.50, .28, 18


def ends(s):
    """End wall of the lobby: the way to the hall beside the wall with the letters, the stair to the balcony beside it."""
    F, L, X = FLOOR0, LOB, LOB_X; Z = lambda h: F + h; top = Z(2.66); a0, a1, b0, b1 = L - .07, L - .96, L - 1.28, L - 2.36; H = 2.10; cor = lambda q, u, v: ((q.x + q.y) / 1.2, (q.z - F) / .68); C2 = lin("#d8cbb4"); wall = lambda y0, y1, z0, z1, d=1.0: quad("paint", (s * X, y0, z0), (s * X, y1, z0), (s * X, y1, z1), (s * X, y0, z1), (-s, 0, 0), tint=C2, dens=d)
    wall(L, a0, F, top); wall(a0, a1, Z(H), top); wall(a1, b0, F, top); wall(b0, b1, Z(H), top); wall(b1, L - 2.63, F, top)
    with fine():
        for y0, y1, name in ((a0, a1, "main"), (b0, b1, "balcony")):
            [box("paint", s * (X - .012), s * X, y0, y1, Z(2.20 + .05 * i), Z(2.225 + .05 * i), tint=lin("#9a9288")) for i in range(8)]; quad("gloss", (s * (X - .002), y0 - .04, Z(2.18)), (s * (X - .002), y1 + .04, Z(2.18)), (s * (X - .002), y1 + .04, Z(2.60)), (s * (X - .002), y0 - .04, Z(2.60)), (-s, 0, 0), tint=lin("#1b1917")); sign(name, (s * (X - .06), (y0 + y1) / 2, Z(2.42)), (0, -s, 0), .33, .22, (-s, 0, 0)); box("paint", s * (X - .058), s * (X - .03), (y0 + y1) / 2 - .17, (y0 + y1) / 2 + .17, Z(2.30), Z(2.54), tint=lin("#d8d6ce"))
        for h in (.68, 1.36, 2.04): box("paint", s * (X - .003), s * X, a1, b0, Z(h), Z(h) + .012, "x" if s > 0 else "X", tint=lin("#4d9bbd"))
        for y, o in ((a1 - .03, .045), (b0 + .03, -.045)):
            # leaves with push bars stand open; on the left into the passage, because the photographer stands there and none is in the picture
            e = lambda q: X - q if s > 0 else X + q; box("paint", s * e(.80), s * e(.01), y, y + o, Z(.01), Z(2.08), tint=lin("#cfcfcb")); y2 = y + o * 1.9; tube("steel", [(s * e(.72), y2, Z(1.0)), (s * e(.10), y2, Z(1.0))], .016, 6, STEEL); [box("steel", s * e(q + .03), s * e(q - .03), y + o, y2, Z(.95), Z(1.05), tint=STEEL) for q in (.70, .12)]
    # corridor to the opening of the hall
    e = OPEN[1]; c0, c1 = L, L - 1.12; ch = Z(2.35); floor_ = lambda x0, x1, y0, y1, d=.8: quad("marble", (s * x0, y0, F), (s * x1, y0, F), (s * x1, y1, F), (s * x0, y1, F), (0, 0, 1), dens=d, uv=lambda q, u, v: (q.x / 2.4, q.y / 2.4)); floor_(X, e, c1, c0); floor_(OPEN[0], e, c0, REAR + .02)
    quad("corridor", (s * X, c1, F), (s * e, c1, F), (s * e, c1, ch), (s * X, c1, ch), (0, 1, 0), uv=cor); quad("corridor", (s * X, c0, F), (s * OPEN[0], c0, F), (s * OPEN[0], c0, ch), (s * X, c0, ch), (0, -1, 0), uv=cor); quad("corridor", (s * e, c1, F), (s * e, c0, F), (s * e, c0, ch), (s * e, c1, ch), (-s, 0, 0), uv=cor); quad("paint", (s * X, c1, ch), (s * e, c1, ch), (s * e, c0, ch), (s * X, c0, ch), (0, 0, -1), tint=CEILING, dens=.7)
    quad("paint", (s * OPEN[0], c0, SOFFIT - .12), (s * e, c0, SOFFIT - .12), (s * e, c0, ch), (s * OPEN[0], c0, ch), (0, -1, 0), tint=CREAM, dens=.7); quad("paint", (s * OPEN[0], c0, SOFFIT - .12), (s * e, c0, SOFFIT - .12), (s * e, REAR, SOFFIT - .12), (s * OPEN[0], REAR, SOFFIT - .12), (0, 0, -1), tint=CREAM, dens=.7)
    for x in (5.4, 7.4, 8.95): downlight(s * x, (c0 + c1) / 2, ch, 9, .07, (1., .90, .74))
    # stair: one long flight up to the level of the balcony, landing, and the door in the corner behind the seats
    y0, y1 = L - 1.24, L - 2.40; rise = (FLOOR_B - F) / RISERS; xt = STAIR_X + TREAD * (RISERS - 1); T = lin("#8f8061"); floor_(X, STAIR_X, y1, y0)
    for i in range(RISERS):
        x, z = STAIR_X + TREAD * i, F + rise * i; quad("stair", (s * x, y0, z), (s * x, y1, z), (s * x, y1, z + rise), (s * x, y0, z + rise), (-s, 0, 0), tint=T, dens=.7)
        if i < RISERS - 1: quad("stair", (s * x, y0, z + rise), (s * (x + TREAD), y0, z + rise), (s * (x + TREAD), y1, z + rise), (s * x, y1, z + rise), (0, 0, 1), tint=T, dens=.7)
        with fine(): box("paint", s * (x - .008), s * (x + .03), y0, y1, z + rise - .005, z + rise + .004, "Z" + ("x" if s > 0 else "X"), tint=lin("#cfc4a6"))
    E, W0, W1 = 11.45, 9.30, CORNER - .30; hi = FLOOR_B + 2.55; low = lambda x: max(Z(2.35), Z(2.35) + (x - STAIR_X - .3) * rise / TREAD)
    for y, d in ((y0, -1), (y1, 1)):                                                     # side walls under a rising ceiling
        P = [(X, F, Z(2.35)), (STAIR_X + .3, F, low(STAIR_X + .3)), (xt, FLOOR_B - .5, min(hi, low(xt)))] + ([(E, FLOOR_B - .1, hi)] if d > 0 else [])
        for p, q in zip(P, P[1:]): quad("corridor", (s * p[0], y, F if p[0] < 5.9 else p[1] - .9), (s * q[0], y, q[1] - .9 if q[0] > 5.9 else F), (s * q[0], y, q[2]), (s * p[0], y, p[2]), (0, d, 0), uv=cor, dens=.8)
        with fine(): tube("steel", [(s * (STAIR_X - .15), y + d * .07, F + .90 + rise), (s * STAIR_X, y + d * .07, F + .90 + rise), (s * xt, y + d * .07, FLOOR_B + .90), (s * (xt + .3), y + d * .07, FLOOR_B + .90)], .019, 8, STEEL)
    for p, q in (((X, Z(2.35)), (STAIR_X + .3, low(STAIR_X + .3))), ((STAIR_X + .3, low(STAIR_X + .3)), (xt, min(hi, low(xt)))), ((xt, min(hi, low(xt))), (E, hi))): quad("paint", (s * p[0], y1, p[1]), (s * q[0], y1, q[1]), (s * q[0], y0, q[1]), (s * p[0], y0, p[1]), (0, 0, -1), tint=CEILING, dens=.7)
    land = lambda x0, x1, a, b: quad("tiles", (s * x0, a, FLOOR_B), (s * x1, a, FLOOR_B), (s * x1, b, FLOOR_B), (s * x0, b, FLOOR_B), (0, 0, 1), dens=.7, uv=lambda q, u, v: (q.x / 2.4, q.y / 2.4)); land(xt, E, y1, y0); land(W0, E, y0, W1)
    quad("corridor", (s * E, y1, FLOOR_B), (s * E, W1, FLOOR_B), (s * E, W1, hi), (s * E, y1, hi), (-s, 0, 0), uv=cor, dens=.8); quad("corridor", (s * W0, y0, FLOOR_B), (s * W0, W1, FLOOR_B), (s * W0, W1, hi), (s * W0, y0, hi), (s, 0, 0), uv=cor, dens=.8); quad("corridor", (s * W0, y0, FLOOR_B), (s * xt, y0, FLOOR_B), (s * xt, y0, hi), (s * W0, y0, hi), (0, 1, 0), uv=cor, dens=.8); quad("paint", (s * W0, y0, hi), (s * E, y0, hi), (s * E, W1, hi), (s * W0, W1, hi), (0, 0, -1), tint=CEILING, dens=.6)
    for a, b, z0, z1 in ((W0, 9.50, FLOOR_B, hi), (10.42, E, FLOOR_B, hi), (9.50, 10.42, 5.72, hi)): quad("corridor", (s * a, W1, z0), (s * b, W1, z0), (s * b, W1, z1), (s * a, W1, z1), (0, -1, 0), uv=cor, dens=.7)
    quad("paint", (s * 9.50, W1, 5.72), (s * 10.42, W1, 5.72), (s * 10.42, CORNER, 5.72), (s * 9.50, CORNER, 5.72), (0, 0, -1), tint=CREAM, dens=.6); quad("floorwood", (s * 9.50, W1, FLOOR_B), (s * 10.42, W1, FLOOR_B), (s * 10.42, CORNER - .38, FLOOR_B), (s * 9.50, CORNER - .38, FLOOR_B), (0, 0, 1), dens=.6, tex=1.7)
    for x, y in ((10.6, -19.0), (10.3, -17.8), (10.9, (y0 + y1) / 2)): downlight(s * x, y, hi, 12, .07, (1., .90, .74))
    for x in (6.3, 8.4): z = low(x); downlight(s * x, (y0 + y1) / 2, z, 9, .07, (1., .90, .74))
    with fine(): sign("exit", (s * 9.96, W1 - .02, 5.95), (s, 0, 0), .36, .18, (0, -1, 0))


# ------------------------------------------------------------------ seats
def seat_blocks():
    """Runs of neighbouring seats: [(x, y, level of the floor), ...]. The first 28 runs stand downstairs."""
    out = []
    for r, (y, z) in enumerate(zip(ROW_Y, ROW_Z)):
        for s in (-1, 1): run = [(s * ((1.905 if r == 0 else .806) + SEAT * j), y, z + FRONT) for j in range(14)]; out.append(sorted(run))
    x = lambda k: (k - 12.5) * .5816
    for r, runs in enumerate(((range(26),), (range(26),), (range(17), range(19, 26)), (range(2, 8), range(19, 25)), (range(1, 8), range(19, 25)))): out += [[(x(k), BAL_Y[r], FLOOR_B + RISE * r) for k in run] for run in runs]
    return out


class Piece:
    """Part of a seat in its own coordinates: a to the right, b forward, c up from the floor below the headrest."""
    def __init__(self): self.v, self.f, self.uv = [], [], []

    def add(self, V, F, U): o = len(self.v); self.v += V; self.uv += U; self.f += [tuple(o + i for i in f) for f in F]

    def grid(self, P, U, n, flip=False): m = len(P) // n; F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]; self.add(P, [f[::-1] for f in F] if flip else F, U)

    def slab(self, P, a0, a1, rim, side):
        """Outline P of (b, c), counter-clockwise seen from the right, pushed out from a0 to a1."""
        n = len(P)
        for i in range(n): (b, c), (d, e) = P[i], P[(i + 1) % n]; self.add([(a0, b, c), (a1, b, c), (a1, d, e), (a0, d, e)], [(0, 1, 2, 3)], [rim(b, c), rim(b, c), rim(d, e), rim(d, e)])
        self.add([(a1, b, c) for b, c in P], [tuple(range(n))], [side(b, c) for b, c in P]); self.add([(a0, b, c) for b, c in P], [tuple(range(n))[::-1]], [side(b, c) for b, c in P])


_black = lambda b, c: (.575, .07)
_cloth = lambda b, c: (.02 + .42 * max(0, min(1, b + .15)), 1 - (.64 + .34 * max(0, min(1, c))))


def seat_pieces():
    """Backrest, seat folded up, seat folded down, arm."""
    back, up, down, arm = Piece(), Piece(), Piece(), Piece()
    C = [.36, .46, .56, .68, .80, .89, .945, .972]; W = [.210, .230, .242, .247, .246, .240, .226, .194]; B = [.160, .140, .120, .082, .030, -.010, -.036, -.060]; T = [-1, -.92, -.74, -.45, 0, .45, .74, .92, 1]; O = [-.030, .006, .026, .004, -.004, .004, .026, .006, -.030]; n = len(T)
    fr = lambda i, j: (T[i] * W[j], B[j] + O[i] * (1 if j < 6 else .5), C[j]); back.grid([fr(i, j) for j in range(len(C)) for i in range(n)], [(.5 * (.5 - T[i] * W[j] / .50), 1 - (.98 - C[j])) for j in range(len(C)) for i in range(n)], n, True)
    R = [-1, -.5, 0, .5, 1]; N_ = [.97, .97, .96, .94, .90, .82, .74, .68]; rr = lambda i, j: (R[i] * W[j] * N_[j], B[j] - .085 - .020 * (1 - R[i] ** 2) + (.02 if j == len(C) - 1 else 0), C[j] - (.004 if j == len(C) - 1 else 0)); back.grid([rr(i, j) for j in range(len(C)) for i in range(5)], [(.75 - .25 * R[i], 1 - (.42 + .44 * (.98 - C[j]) / .62)) for j in range(len(C)) for i in range(5)], 5)
    for s, i, k in ((-1, 0, 0), (1, n - 1, 4)): back.grid([p for j in range(len(C)) for p in (fr(i, j), rr(k, j))], [_cloth(q, C[j]) for j in range(len(C)) for q in (.1, .2)], 2, s > 0)
    j = len(C) - 1; top = [fr(i, j) for i in range(n)]; rear_ = [rr(2, j)[1] + abs(t) * .018 for t in T]; back.grid(top + [(T[i] * W[j] * N_[j], rear_[i], C[j] - .004) for i in range(n)], [(_cloth(.1, .5) if abs(t) > .7 else _black(0, 0)) for _ in (0, 1) for t in T], n, True)
    Q = [(.225, .585, .222), (.300, .602, .230), (.336, .565, .232), (.350, .450, .232), (.335, .300, .228), (.280, .190, .215), (.215, .155, .200)]; S_ = [-1, -.6, 0, .6, 1]; ln = [0.0]
    for p, q in zip(Q, Q[1:]): ln.append(ln[-1] + math.dist(p[:2], q[:2]))
    up.grid([(t * w, b + .014 * (1 - t * t), c) for b, c, w in Q for t in S_], [(.75 - .25 * t, 1 - .42 * l / ln[-1]) for l in ln for t in S_], 5)
    K = [(.140, .455), (.150, .530), (.182, .575), (.225, .585)]; up.grid([(t * .222, b, c + .008 * (1 - t * t)) for b, c in K for t in S_], [(.25 + .22 * t, 1 - (.70 + .08 * i)) for i in range(4) for t in S_], 5)
    side = [(b, c) for b, c, _ in Q][::-1] + K[::-1][1:]
    for s in (-1, 1): up.add([(s * .222, b, c) for b, c in side], [tuple(range(len(side)))[::s]], [_black(0, 0)] * len(side))
    K = [(.120, .395), (.200, .425), (.380, .440), (.510, .440), (.560, .418), (.572, .378)]; down.grid([(t * .232, b, c + .010 * (1 - t * t)) for b, c in K for t in S_], [(.25 + .24 * t, 1 - (.63 + .07 * i)) for i in range(6) for t in S_], 5, True)
    U = [(.572, .378), (.540, .335), (.350, .315), (.130, .345)]; down.grid([(t * .232, b, c) for b, c in U for t in (-1, 1)], [(.75 - .25 * t, 1 - .14 * i) for i in range(4) for t in (-1, 1)], 2, True)
    side = U[::-1] + K[::-1][1:]
    for s in (-1, 1): down.add([(s * .232, b, c) for b, c in side], [tuple(range(len(side)))[::s]], [_black(0, 0)] * len(side))
    L = [(-.05, .022, .600, .640), (.05, .030, .608, .655), (.36, .036, .610, .662), (.43, .028, .622, .648)]
    arm.add([(a * w, b, c) for b, w, c0, c1 in L for a, c in ((-1, c0), (1, c0), (1, c1), (-1, c1))], [(4 * i + k, 4 * i + 4 + k, 4 * i + 4 + (k + 1) % 4, 4 * i + (k + 1) % 4) for i in range(3) for k in range(4)] + [(3, 2, 1, 0), (12, 13, 14, 15)], [_black(0, 0)] * 16)
    arm.slab([(.05, .30), (.36, .30), (.38, .33), (.38, .585), (.05, .585)], .024, .046, _black, _black); arm.slab([(.02, .11), (.20, .09), (.34, .14), (.41, .24), (.40, .36), (.33, .46), (.34, .605), (.00, .605)], -.022, .022, _cloth, _cloth)
    arm.slab([(.00, 0), (.36, 0), (.36, .022), (.24, .045), (.24, .12), (.08, .12), (.06, .045), (.00, .035)], -.024, .024, _black, _black); return dict(back=back, up=up, down=down, arm=arm)


def taken(data):
    """Numbers of the seats in which somebody of the audience sits, see forum() in events.py. Those seats are folded down."""
    try:
        import events, places
        os.makedirs(os.path.join(TMP, "docs"), exist_ok=True); json.dump(data, open(os.path.join(TMP, "docs/hall.json"), "w")); root, events.ROOT = events.ROOT, TMP
        try: at = {tuple(round(c - o, 2) for c, o in zip(p["at"], places.HALL)) for p in events.forum().people}
        finally: events.ROOT = root
        return {i for i, q in enumerate(data["seats"]) if tuple(round(c, 2) for c in q[:3]) in at}
    except Exception as e: print("no audience:", repr(e)); return set()


# ------------------------------------------------------------------ what stops people
COLS = []


def solid(name, V, F): COLS.append((name, [tuple(map(float, v)) for v in V], F))


def cbox(name, x0, x1, y0, y1, z0, z1):
    x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1); solid(name, [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def cwall(name, P, z0, z1): n = len(P); solid(name, [(*p, z) for z in (z0, z1) for p in P], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)])


def cgrid(name, xs, ys, f): n = len(xs); solid(name, [(x, y, f(x, y)) for y in ys for x in xs], [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(ys) - 1) for i in range(n - 1)])


def cramp(name, x0, x1, y0, y1, zx0, zx1): solid(name, [(x0, y0, zx0), (x1, y0, zx1), (x1, y1, zx1), (x0, y1, zx0)], [(0, 1, 2, 3)])


def collision():
    F, L = FLOOR0, LOB; xs = [-11.5, -9.45, -9.1, -8.75, 0, 8.75, 9.1, 9.45, 11.5]; ys = [-18.3, -15.5, *ROW_Y[::-1], 2.0, 4.9]; cgrid("floor", xs, ys, floor); cbox("lobby_floor", -11.6, 11.6, -23.2, -18.2, F - .4, F)
    # lobby: desk, dark front wall, glass, walls and ceiling
    cbox("desk", -2.02, 2.42, L - 1.20, L - .50, F, F + 1.07); cbox("desk_middle", -.12, .62, L - 1.38, L - 1.1, F, F + 1.07); cbox("letters", -8.15, 8.15, L, REAR + .10, F - .2, SOFFIT + .1); cbox("front", -.10, 4.0, L - 2.74, L - 2.13, F, F + 2.7); cbox("glass", -4.0, -2.0, L - 2.70, L - 2.56, F, F + 2.7); cbox("front_header", -2.0, -.1, L - 2.70, L - 2.56, F + 2.1, F + 2.7); cbox("lobby_ceiling", -4.0, 4.0, -23.2, L, F + 2.62, F + 2.9); cwall("porch", [(-4.2, L - 2.6), (-4.2, -22.95), (4.2, -22.95), (4.2, L - 2.6)], F - .1, F + 3.0)
    for x in (-1.98, -.22): cbox("leaf", x - .02, x + .02, L - 3.53, L - 2.65, F, F + 2.06)
    for s in (-1, 1):
        n = "RL"[s < 0]; X = LOB_X; e = OPEN[1]; c1, y0, y1 = L - 1.12, L - 1.24, L - 2.40
        for a, b, z0, z1 in ((L, L - .07, F, 3.7), (L - .96, L - 1.28, F, 3.7), (L - .07, L - .96, F + 2.1, 3.7), (L - 1.28, L - 2.36, F + 2.1, 3.7), (L - 2.36, L - 2.7, F, 3.7)): cbox("end_" + n, s * X, s * (X + .10), a, b, z0, z1)
        for y in (L - .99, L - 1.25): cbox("end_leaf_" + n, s * (X - .80 if s > 0 else X + .80), s * X, y - .03, y + .03, F, F + 2.08)
        cwall("corridor_" + n, [(s * X, c1), (s * e, c1), (s * e, REAR)], F - .1, 3.4); cbox("corridor_ceiling_" + n, s * X, s * e, c1, L, F + 2.33, F + 2.5); cbox("opening_top_" + n, s * OPEN[0], s * OPEN[1], L, REAR + .1, SOFFIT - .12, 3.8)
        xt = STAIR_X + TREAD * (RISERS - 1); rise = (FLOOR_B - F) / RISERS; cramp("stair_" + n, s * (STAIR_X - TREAD), s * xt, y1, y0, F, FLOOR_B); cwall("stair_wall_a_" + n, [(s * X, y1), (s * 11.45, y1), (s * 11.45, CORNER - .30)], F - .1, 6.4); cwall("stair_wall_b_" + n, [(s * X, y0), (s * xt, y0)], F - .1, 6.4)
        solid("stair_ceiling_" + n, [(s * X, y1, F + 2.33), (s * X, y0, F + 2.33), (s * (STAIR_X + .3), y0, F + 2.33), (s * (STAIR_X + .3), y1, F + 2.33), (s * xt, y0, 6.1), (s * xt, y1, 6.1)], [(0, 1, 2, 3), (3, 2, 4, 5)])
        cbox("landing_a_" + n, s * xt, s * 11.45, y1, y0, FLOOR_B - .3, FLOOR_B); cbox("landing_b_" + n, s * 9.30, s * 11.45, y0, CORNER + .02, FLOOR_B - .3, FLOOR_B); cwall("landing_wall_" + n, [(s * xt, y0), (s * 9.30, y0), (s * 9.30, CORNER)], FLOOR_B - .1, 6.4); cbox("landing_ceiling_" + n, s * 9.3, s * 11.45, y0, CORNER, 6.15, 6.3)
        # rear wall and corners upstairs
        cbox("rear_" + n, s * OPEN[1], s * 11.6, REAR - .1, REAR + .30, F - .2, 3.0); cbox("rear_up_" + n, s * 2.6, s * CORNER_X, REAR - .1, REAR + .28, FLOOR_B, 7.8); cbox("corner_a_" + n, s * (CORNER_X - .25), s * 9.50, CORNER - .3, CORNER + .28, FLOOR_B, 7.8); cbox("corner_b_" + n, s * 10.42, s * 11.6, CORNER - .3, CORNER + .25, FLOOR_B, 7.8); cbox("corner_top_" + n, s * 9.50, s * 10.42, CORNER - .3, CORNER + .2, 5.72, 7.8)
        # side walls: the panels stand 0.2 m in front of the felt
        P = [(9.25, 3.55), (9.70, 2.60), (10.02, 1.80), (9.75, .55), (10.08, -.62), (9.98, -1.52), (10.28, -2.72), (10.45, -3.45), (10.55, -4.62), (10.92, -5.28), (10.62, -6.35), (9.92, -6.45), (9.25, -7.62), (9.28, -8.55), (9.50, -9.65), (9.70, -10.7), (side_x(REAR) - .25, REAR)]
        cwall("side_" + n, [(s * x, y) for x, y in P], -.3, 7.6); cwall("side_up_" + n, [(s * 9.45, -9.9), (s * (side_x(-10) - .25), -10), (s * (side_x(CORNER) - .25), CORNER)], FLOOR_B, 7.6)
        cwall("tiles_" + n, [(s * x, tile_y(x) - .04) for x in (9.6, 9.2, 8.2, 7.5, 6.1)], -.1, 5.8); cbox("post_" + n, s * 5.86, s * 6.6, 4.50, 5.35, -.1, 5.2); cwall("stage_side_" + n, [(s * 5.95, 5.3), (s * 6.40, 5.72), (s * 6.28, 7.7)], .5, 5.9)
        # flight at the stage, end of the parapet
        cramp("steps_" + n, s * (STEP0 + STEP_T * .5), s * (STEP0 - STEP_T * (STEPS - .5)), 3.45, 4.75, FRONT, STAGE_Z); cwall("steps_side_" + n, [(s * 7.24, 3.52), (s * 6.4, 3.50)], -.1, STAGE_Z + .02); cbox("planter_" + n, s * 6.40, s * 7.2, 3.05, 3.42, STAGE_Z - .2, STAGE_Z + .55); cwall("parapet_end_" + n, [(s * 6.88, 2.86), (s * 6.98, 2.83), (s * 7.26, 3.01), (s * 7.26, 3.52)], -.1, 1.10)
        # low wall of the balcony, flight beside the seats, rows
        a, b, c, d = -11.72, -12.30, -14.45, CORNER; solid("half_" + n, [(s * (HALF + o), y, z) for o in (-.08, .08) for y, z in ((a, FLOOR_B), (a, 4.73), (b, 4.73), (c, 5.45), (d, 5.45), (d, FLOOR_B))], [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)] + [(i, 6 + i, 6 + (i + 1) % 6, (i + 1) % 6) for i in range(6)])
        solid("flight_" + n, [(s * x, y, z) for x in (7.60, HALF) for y, z in ((TIER[0] + .62, FLOOR_B), (TIER[3] + .32, FLOOR_B + RISE * 3.67), (TIER[3], FLOOR_B + RISE * 4), (REAR, FLOOR_B + RISE * 4))], [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)])
        cbox("exit_wall_" + n, s * (HALF + .08), s * (HALF + .10), CORNER, CORNER + .01, FLOOR_B, 4.0); cbox("corner_c_" + n, s * 7.55, s * 8.60, CORNER - .25, REAR - .1, FLOOR_B, 7.8); cbox("half_up_" + n, s * (HALF - .08), s * (HALF + .08), a, CORNER, 4.70, 6.4)       # gap beside the rear wall; the low wall is too low beside the upper steps
    cwall("parapet", [(x, y - .09) for x, y in [(-a, b) for a, b in DISC[:0:-1]] + DISC], -.1, 1.09); cwall("parapet_in", [(x, y + .03) for x, y in [(-a, b) for a, b in DISC[:0:-1]] + DISC], .5, 1.09)
    n = 13; solid("stage", [(x, front_y(x), STAGE_Z) for x in np.linspace(-6.27, 6.27, n)] + [(x, 7.7, STAGE_Z) for x in np.linspace(-6.27, 6.27, n)], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]); cbox("stage_back", -6.6, 6.6, STAGE_BACK - .1, STAGE_BACK + .3, .5, 6); cbox("led", -2.45, 2.45, 6.45, 6.65, STAGE_Z - .1, 4.32); cbox("table", TABLE[0] - .05, TABLE[1] + .05, TABLE[2] - .05, TABLE[3] + .05, STAGE_Z - .1, STAGE_Z + .92)
    x, y = LECTERN; cbox("lectern", x - .37, x + .37, y - .36, y + .24, STAGE_Z - .1, STAGE_Z + 1.17); [cbox("chair", x - .29, x + .29, y - .30, y + .38, STAGE_Z - .1, STAGE_Z + .95) for x, y, _ in GUESTS]; [cbox("flag", x - .24, x + .24, y - .24, y + .24, STAGE_Z - .1, STAGE_Z + 1.5) for x, y, _ in FLAGS]
    # balcony: floor, tiers, parapet, soffit, booth
    X = np.linspace(-9.6, 9.6, 17); m = len(X); solid("balcony_edge", [(x, LIP(x) - o, z) for o, z in ((0, 2.9), (0, 4.58), (.17, 4.58), (.17, FLOOR_B)) for x in X], [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(3) for i in range(m - 1)]); solid("balcony_floor", [(x, y, FLOOR_B) for x, y in ((-11.6, -10.2), (11.6, -10.2), (11.6, CORNER - .3), (-11.6, CORNER - .3))], [(0, 1, 2, 3)]); cgrid("soffit", [-11.6, 0, 11.6], [REAR, -10.6], lambda x, y: SOFFIT)
    for i in range(1, 5): cbox(f"tier{i}", -7.61, 7.61, TIER[i - 1], REAR, FLOOR_B, FLOOR_B + RISE * i)
    cbox("booth", -2.70, 2.70, -14.90, REAR, FLOOR_B, 7.8); cgrid("ceiling", [-11.6, 0, 11.6], [-11.1, 5.0], lambda x, y: plane(y) - .05 if abs(x) < 1 else plane(y) - .05); cgrid("balcony_ceiling", [-11.6, 0, 11.6], [REAR, -11.1], lambda x, y: 7.6)
    # seats: one solid for each row, too tight to walk in
    for k, run in enumerate(seat_blocks()): x0, x1 = run[0][0] - .33, run[-1][0] + .33; y, z = run[0][1:]; solid(f"row{k}", [(x, y + b, z + c) for x in (x0, x1) for b, c in ((-.12, -.3), (-.12, .97), (.03, .97), (.20, .64), (.46, .64), (.46, -.3))], [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)] + [(i, 6 + i, 6 + (i + 1) % 6, (i + 1) % 6) for i in range(6)])


# ------------------------------------------------------------------ materials
def tex_grain(n=1024, k=1.0):
    """Nearly white timber grain along u, for wood that gets its colour from the vertices."""
    g = flat(scan("wood_floor", n)); return np.repeat(np.clip(.86 + (g.T - 1) * k, .3, 1)[..., None], 3, 2)


def tex_stair(n=256): g = fnoise(n, n, .9, .9) * .05 + fnoise(n, n, 5, 5) * .03; return np.repeat(np.clip(.90 + g, 0, 1)[..., None], 3, 2)


def tex_grille(n=128): return np.repeat((.55 + .45 * (np.arange(n) % 32 < 20))[:, None, None] * np.ones((n, n, 3)), 1, 2)


# picture, roughness, metal, extra settings for the traced pictures
MATS = dict(slats=(tex_slats, .55, 0, dict(bump=.35)), wood=(tex_grain, .38, 0, {}), lipwood=(lambda: tex_grain(1024, .8), .20, 0, dict(coat=.6)), floorwood=(lambda: tex_planks("#563022", "#8f5c45"), .32, 0, dict(coat=.25)), stagewood=(lambda: tex_planks("#5c4f42", "#8a7a66", contrast=2.0, worn=.35), .34, 0, dict(coat=.15)),
            tiles=(tex_tiles, .16, 0, {}), marble=(tex_marble, .12, 0, {}), travertine=(tex_travertine, .22, 0, {}), maple=(tex_maple, .30, 0, dict(coat=.2)), felt=(tex_felt, .95, 0, dict(bump=.2)), grid=(tex_grid, .92, 0, dict(bump=.3)), mesh=(tex_mesh, .9, 0, {}), corridor=(tex_corridor, .35, 0, {}), stair=(tex_stair, .45, 0, {}),
            grille=(tex_grille, .6, 0, {}), signs=(tex_signs, .45, 0, {}), signs2=(tex_signs, .85, 0, dict(double=True)), seat=(tex_seat, .60, 0, dict(bump=.25)), paint=(None, .70, 0, {}), velvet=(None, .95, 0, dict(double=True)), gloss=(None, .22, 0, {}), leather=(None, .42, 0, {}), leaf=(None, .5, 0, dict(double=True)), steel=(None, .32, 1, {}), chrome=(None, .10, 1, {}), gold=(None, .24, 1, {}), crystal=(None, .05, 0, {}))
GLOWS = dict(LAMP_white=("#fff6ea", 1.6), LAMP_warm=("#ffca8a", 1.5), LAMP_violet=("#6a12b8", 1.0), LAMP_blue=("#5c0eb8", 1.0), LAMP_step=("#ffb066", .8), LAMP_day=("#dfeaf5", 1.0), LAMP_crystal=("#ffd9a0", 1.0), LAMP_sign=(None, .8), screen=(None, .42))
MAT, MEAN, IMG = {}, {}, {}


def picture(name, make):
    """Texture as a file and as an image of the scene; its mean colour is kept for the light bake."""
    if make not in IMG: a = np.clip(make(), 0, 1); p = os.path.join(TMP, name + ".png"); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(p); IMG[make] = (bpy.data.images.load(p), tuple(_linear(a).reshape(-1, 3).mean(0)))
    MEAN[name] = IMG[make][1]; return IMG[make][0]


def shader(name, nice):
    """Material for the page, or with `nice` the richer one for traced pictures."""
    m = MAT.get(name) or bpy.data.materials.new(name); MAT[name] = m; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(b.outputs[0], out.inputs[0]); m.use_backface_culling = not nice; MEAN.setdefault(name, WHITE)
    if name.startswith("GLASS"):
        b.inputs["Base Color"].default_value = (.75, .85, .88, 1); b.inputs["Roughness"].default_value = .04; b.inputs["Alpha"].default_value = .22 if name == "GLASS_acrylic" else .12; m.surface_render_method = "BLENDED"; return m
    if name in GLOWS:
        color, power = GLOWS[name]; b.inputs["Base Color"].default_value = (.02, .02, .02, 1); b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = 0; b.inputs["Emission Strength"].default_value = power * ({"LAMP_white": 6, "LAMP_warm": 4, "LAMP_day": 1.6}.get(name, 1.6) if nice else 1)
        if color: b.inputs["Emission Color"].default_value = (*lin(color), 1)
        else: t = nt.nodes.new("ShaderNodeTexImage"); t.image = picture(name, tex_screen if name == "screen" else tex_signs); nt.links.new(t.outputs[0], b.inputs["Emission Color"])
        m.cycles.emission_sampling = "NONE"; return m
    make, rough, metal, more = MATS[name]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal if nice else metal * .35; m.use_backface_culling = not nice and not more.get("double"); src = None
    if make: t = nt.nodes.new("ShaderNodeTexImage"); t.image = picture(name, make); src = t.outputs[0]; nt.links.new(src, b.inputs["Base Color"])
    if nice:
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Tint"; x = nt.nodes.new("ShaderNodeMix"); x.data_type, x.blend_type = "RGBA", "MULTIPLY"; x.inputs["Factor"].default_value = 1; nt.links.new(a.outputs["Color"], x.inputs[7]); x.inputs[6].default_value = (1, 1, 1, 1)
        if src: nt.links.new(src, x.inputs[6])
        nt.links.new(x.outputs[2], b.inputs["Base Color"])
        if more.get("coat"): b.inputs["Coat Weight"].default_value = more["coat"]; b.inputs["Coat Roughness"].default_value = .12
        if more.get("bump"): k = nt.nodes.new("ShaderNodeBump"); k.inputs["Strength"].default_value = more["bump"]; k.inputs["Distance"].default_value = .003; nt.links.new(src, k.inputs["Height"]); nt.links.new(k.outputs[0], b.inputs["Normal"])
        if name == "velvet": b.inputs["Sheen Weight"].default_value = .4
    return m


# ------------------------------------------------------------------ meshes
def mesh(name, V, F, UV, T, mat, sharp=35, off=OFF):
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float64) + np.array(off); me.from_pydata(V.tolist(), [], F); me.validate(); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    if UV is not None: me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(UV, np.float32)[li].ravel())
    if T is not None: a = me.color_attributes.new("Tint", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.c_[np.asarray(T, np.float32), np.ones(len(V))].astype(np.float32).ravel())
    if mat: me.materials.append(MAT[mat])
    me.polygons.foreach_set("use_smooth", [sharp > 0] * len(me.polygons))
    if sharp > 0: me.set_sharp_from_angle(angle=math.radians(sharp))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def loops(me): li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); return li


def layer(o, name, uv): l = o.data.uv_layers.get(name) or o.data.uv_layers.new(name=name); l.data.foreach_set("uv", np.asarray(uv, np.float32).ravel())


def assemble(nice):
    """All parts as objects of the scene: name -> object."""
    for _, mat in PARTS: shader(mat, nice)
    shader("seat", nice); return {(g, m): mesh(f"{g}_{m}", p.v, p.f, p.uv, p.t, m) for (g, m), p in PARTS.items()}


def seat_objects(down):
    """One mesh for each kind of seat and each zone of the hall, whose places are listed beside it."""
    P = seat_pieces(); runs = seat_blocks(); up, dn, arms = [[], [], []], [[], [], []], [[], [], []]; i = 0; zone = lambda y, z: 2 if z > 3 else 0 if y > -8.2 else 1
    for run in runs:
        for x, y, z in run: k = zone(y, z); (dn if i in down else up)[k].append((x, y, z)); i += 1
        x, y, z = run[0]; k = zone(y, z); arms[k] += [(x + SEAT * (j - .5), y, z) for j in range(len(run) + 1)]
    out = []
    for kind, parts, places_ in (("up", ("back", "up"), up), ("down", ("back", "down"), dn), ("arm", ("arm",), arms)):
        for k in range(3):
            if not places_[k]: continue
            V, F, U = [], [], []
            for q in parts: o = len(V); V += P[q].v; U += P[q].uv; F += [tuple(o + i for i in f) for f in P[q].f]
            out.append((mesh(f"hall_d_seat_{kind}_{'abc'[k]}", V, F, U, [WHITE] * len(V), "seat", 40, (0, 0, 0)), [tuple(a + b for a, b in zip(p, OFF)) for p in places_[k]]))
    return out


def lamps():
    """The lamps of the hall as area lights."""
    for p, d, w, color, size, size_y, spread, along in LAMPS:
        if spread == 360: l = bpy.data.lights.new("lamp", "POINT"); l.shadow_soft_size = size / 2
        else:
            l = bpy.data.lights.new("lamp", "AREA"); l.spread = math.radians(spread)
            if size_y: l.shape, l.size, l.size_y = "RECTANGLE", size, size_y
            else: l.shape, l.size = "DISK", size
        l.energy, l.color = w * GAIN, color; o = bpy.data.objects.new("lamp", l); d = Vector(d).normalized(); o.location = Vector(p) + Vector(OFF)
        if along: x = Vector(along); x = (x - d * x.dot(d)).normalized(); o.rotation_euler = Matrix((x, (-d).cross(x), -d)).transposed().to_euler()
        else: o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = o.visible_glossy = False; bpy.context.scene.collection.objects.link(o)


GAIN = 1.0


# ------------------------------------------------------------------ light
def plain(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Tint"; o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(a.outputs["Color"], d.inputs[0]); nt.links.new(d.outputs[0], o.inputs[0]); return m


def together(name, keys, m):
    """Some of the parts as one plain mesh that carries the mean colour of every surface."""
    V, F, T, C = [], [], [], []
    for k in keys: p = PARTS[k]; o = len(V); V += p.v; F += [tuple(o + i for i in f) for f in p.f]; T += (np.asarray(p.t) * np.array(MEAN[k[1]]) * (.5 if MATS[k[1]][2] else 1)).tolist(); C += p.c
    o = mesh(name, V, F, None, np.clip(T, 0, .9), None, 0); o.data.materials.append(m); return o, C


def trace_scene(spp):
    S_ = bpy.context.scene; addon_utils.enable("cycles"); S_.render.engine = "CYCLES"; C = S_.cycles; C.device, C.samples = "CPU", spp; C.use_denoising = C.use_adaptive_sampling = False; C.max_bounces = C.diffuse_bounces = 6; C.glossy_bounces = 0; C.sample_clamp_indirect = 6; C.use_light_tree = True; S_.render.use_persistent_data = False
    if os.environ.get("NEU_THREADS"): S_.render.threads_mode = "FIXED"; S_.render.threads = int(os.environ["NEU_THREADS"])
    w = bpy.data.worlds.new("dark"); S_.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)


def run_bake(o, target):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; b = bpy.context.scene.render.bake; b.use_pass_direct = b.use_pass_indirect = True; b.use_pass_color = False; b.margin = 3; b.use_clear = True; b.target = target; bpy.ops.object.bake(type="DIFFUSE", target=target, margin=3)


def probes(P, N):
    """Light at points P that look along N, as if a white sheet of paper lay there."""
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); a = np.cross(N, np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]])); a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); b = np.cross(N, a); r = .003
    V = np.stack([P + a * r, P + b * r, P - (a + b) * r], 1).reshape(-1, 3); me = bpy.data.meshes.new("probe"); me.from_pydata(V.tolist(), [], np.arange(len(V)).reshape(-1, 3).tolist()); me.materials.append(bake.plain_material("probe", (.8, .8, .8))); ca = me.color_attributes.new("Light", "FLOAT_COLOR", "POINT"); me.color_attributes.active_color = ca
    o = bpy.data.objects.new("probe", me); bpy.context.scene.collection.objects.link(o); o.visible_diffuse = o.visible_shadow = o.visible_glossy = o.visible_transmission = False; run_bake(o, "VERTEX_COLORS"); x = np.empty(len(V) * 4, np.float32); me.color_attributes["Light"].data.foreach_get("color", x); bpy.data.objects.remove(o); return x.reshape(-1, 3, 4).mean(1)[:, :3]


def vertex_points(me):
    """For every vertex a point just off the surface, moved a little into its faces, and the direction it looks to."""
    n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); li = loops(me); s = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", s); f = np.repeat(np.arange(len(s)), s); nn = np.empty(len(s) * 3, np.float32); me.polygons.foreach_get("normal", nn); nn = nn.reshape(-1, 3); ar = np.empty(len(s), np.float32); me.polygons.foreach_get("area", ar)
    c = np.stack([np.bincount(f, V[li, k], len(s)) for k in range(3)], 1) / s[:, None]; m = np.maximum(np.bincount(li, minlength=n), 1)[:, None]; cs = np.stack([np.bincount(li, c[f, k], n) for k in range(3)], 1) / m; N = np.stack([np.bincount(li, nn[f, k] * np.sqrt(ar[f]), n) for k in range(3)], 1); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    d = cs - V; L = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; return V + d / L * np.minimum(.04, .25 * L) + N * .004, N


def store(o, light):
    """Light of the vertices in two texture coordinates, as the page reads it; glTF turns v round."""
    e = np.sqrt(np.clip(light / SCALE, 0, 1))[loops(o.data)]; layer(o, "LightA", np.stack([e[:, 0], 1 - e[:, 1]], 1)); layer(o, "LightB", np.stack([e[:, 2], np.ones(len(e))], 1))


def denoise(a, guide):
    """Open Image Denoise, the library that comes with Blender. `guide` has another colour in every chart, so that light never runs from one into the next."""
    import ctypes as C
    import glob
    L = C.CDLL(sorted(glob.glob(os.path.join(os.path.dirname(bpy.utils.resource_path("LOCAL")), "lib", "libOpenImageDenoise.so*")))[0]); p, s, n = C.c_void_p, C.c_char_p, C.c_size_t; h, w = a.shape[:2]; out = np.zeros_like(a)
    for name, args, res in (("NewDevice", [C.c_int], p), ("CommitDevice", [p], None), ("NewFilter", [p, s], p), ("SetSharedFilterImage", [p, s, p, C.c_int, n, n, n, n, n], None), ("SetFilterBool", [p, s, C.c_bool], None), ("CommitFilter", [p], None), ("ExecuteFilter", [p], None), ("GetDeviceError", [p, C.POINTER(s)], C.c_int), ("SetDeviceInt", [p, s, C.c_int], None)): f = getattr(L, "oidn" + name); f.argtypes, f.restype = args, res
    d = L.oidnNewDevice(1); L.oidnSetDeviceInt(d, b"numThreads", int(os.environ.get("NEU_THREADS", 0))); L.oidnCommitDevice(d); f = L.oidnNewFilter(d, b"RT"); images = [np.ascontiguousarray(q, np.float32) for q in (a, np.full_like(a, .5), guide)] + [out]
    for name, q in zip((b"color", b"albedo", b"normal", b"output"), images): L.oidnSetSharedFilterImage(f, name, q.ctypes.data, 3, w, h, 0, 0, 0)
    L.oidnSetFilterBool(f, b"hdr", True); L.oidnSetFilterBool(f, b"cleanAux", True); L.oidnCommitFilter(f); L.oidnExecuteFilter(f); why = s(); code = L.oidnGetDeviceError(d, C.byref(why))
    if code: print("no denoising:", why.value); return a
    return out


def light_map(objs, side, spp):
    """Traces the large surfaces into one map and gives every mesh its place in it."""
    d, pos, px = bake.pack(np.array(CHARTS), side); print(f"{len(CHARTS)} charts at {d:.1f} pixels per metre", flush=True)
    at = lambda c: (lambda k: (pos[k] + 1.5 + c[:, 1:] * np.maximum(px[k] - 3, 1)) / side)(c[:, 0].astype(int))
    for (g, m), o in objs.items():
        if g == "hall": layer(o, "Light", at(np.array(PARTS[g, m].c, np.float64))[loops(o.data)])
    m = plain("large"); big, C = together("large", [k for k in PARTS if k[0] == "hall"], m); layer(big, "Light", at(np.array(C, np.float64))[loops(big.data)]); small = together("small", [k for k in PARTS if k[0] == "hall_d" and k[1] in MATS], plain("small"))[0]
    if not spp: return None, big, small
    img = bpy.data.images.new("light", side, side, alpha=False, float_buffer=True); img.colorspace_settings.name = "Non-Color"; t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.nodes.active = t; bpy.context.scene.cycles.samples = spp; run_bake(big, "IMAGE_TEXTURES")
    a = np.empty(side * side * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(side, side, 4)[:, :, :3].copy(); bake.fill_hidden(a, np.zeros((side, side), np.float32), (pos, px))
    guide = np.zeros_like(a); color = np.random.default_rng(1).normal(size=(len(px), 3)); color /= np.linalg.norm(color, axis=1, keepdims=True)
    for (x, y), (w, h), c in zip(pos, px, color): guide[y:y + h, x:x + w] = c
    return bake.smooth(denoise(a, guide), (pos, px), 1), big, small


def wear(side, r=np.random.default_rng(5)):
    """Soft unevenness of paint and dust, 1 is clean."""
    f = fnoise(side // 2, side // 2, 30, 30, r) * .014 + fnoise(side // 2, side // 2, 5, 5, r) * .010; return np.asarray(Image.fromarray(np.clip(1 + f, .9, 1.06).astype(np.float32)).resize((side, side), Image.BICUBIC))


def light_small(objs, seats):
    """Light of everything that keeps it in its vertices, in one go. Of the seats a few of every kind and zone give the pattern of light on one
    seat; three points on each tell how bright it stands."""
    r = np.random.default_rng(3); look_ = np.array([(0, .9, .35), (0, .7, .7), (0, .1, 1.)]); test = lambda o: np.array([(0, .05, .73), (0, .25, .73), (0, .42, .73)] if "_arm_" in o.name else [(0, .06, .85), (0, .20, .62), (0, .02, .99)]); P, N = [], []

    def ask(p, n): P.append(np.asarray(p, np.float64)); N.append(np.asarray(n, np.float64)); return len(P) - 1
    parts = [(o, ask(*vertex_points(o.data))) for o in objs]; rows = []
    for o, p in seats: p = np.array(p); pick = r.choice(len(p), min(len(p), 10), replace=False); q, n = vertex_points(o.data); rows.append((o, p, pick, ask((p[:, None] + test(o)).reshape(-1, 3), np.tile(look_, (len(p), 1))), ask(np.concatenate([q + p[i] for i in pick]), np.tile(n, (len(pick), 1)))))
    e = np.split(probes(np.concatenate(P), np.concatenate(N)), np.cumsum([len(p) for p in P])[:-1]); out = []; print("points with light:", sum(map(len, P)), flush=True)
    for o, i in parts: store(o, e[i])
    for o, p, pick, i, j in rows: own = e[i].reshape(-1, 3, 3).mean(1); mean = own.mean(0); shape = (e[j].reshape(len(pick), -1, 3) / np.maximum(own[pick][:, None], 1e-3)).mean(0); store(o, np.maximum(shape, .02) * mean); out.append((o, [tuple(q) for q in p], own / np.maximum(mean, 1e-4)))
    return out


# ------------------------------------------------------------------ files
def pack_glb(src, seats, out):
    """Lists the places of all seats in the file, so that the page draws them in a few calls: EXT_mesh_gpu_instancing."""
    raw = open(src, "rb").read(); n = struct.unpack_from("<I", raw, 12)[0]; g = json.loads(raw[20:20 + n]); body = bytearray(raw[28 + n:28 + n + struct.unpack_from("<I", raw, 20 + n)[0]]); nodes = g["nodes"]; by = {q.get("name"): q for q in nodes}

    def accessor(a):
        while len(body) % 4: body.append(0)
        a = np.asarray(a, np.float32); g["bufferViews"].append(dict(buffer=0, byteOffset=len(body), byteLength=a.nbytes)); body.extend(a.tobytes()); g["accessors"].append(dict(bufferView=len(g["bufferViews"]) - 1, componentType=5126, count=len(a), type=f"VEC{a.shape[1]}")); return len(g["accessors"]) - 1
    for o, places_, color in seats:
        q = by[o.name]
        while "mesh" not in q: q = nodes[q["children"][0]]
        if "matrix" in q: M = q.pop("matrix"); t, s = M[12:15], [M[0], M[5], M[10]]
        else: t, s = q.pop("translation", [0, 0, 0]), q.pop("scale", [1, 1, 1])
        assert "rotation" not in q; P = np.array([(x, z, -y) for x, y, z in places_]) + np.array(t); k = len(P); q["extensions"] = dict(EXT_mesh_gpu_instancing=dict(attributes=dict(TRANSLATION=accessor(P), SCALE=accessor(np.tile(s, (k, 1))), ROTATION=accessor(np.tile([0, 0, 0, 1.], (k, 1))), _COLOR_0=accessor(color))))
    for key in ("extensionsUsed", "extensionsRequired"): g.setdefault(key, []); g[key] = sorted({*g[key], "EXT_mesh_gpu_instancing"})
    while len(body) % 4: body.append(0)
    g["buffers"][0]["byteLength"] = len(body); text = json.dumps(g, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4)
    with open(out, "wb") as f: f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(body)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(body), 0x004E4942) + body)


def notes():
    """docs/hall.json for the page, the tour and the forum. Coordinates of the page: x, height, -y, and the direction somebody looks to."""
    put = lambda x, y, z: [round(x + OFF[0], 3), round(z + OFF[2], 3), round(-(y + OFF[1]), 3)]; bulb = lambda p, c, i, d: dict(position=put(*p), color=c, intensity=i, distance=d); z = STAGE_Z
    data = dict(name="University Hall", min=[-12.6, -1.6, -31.5], max=[12.6, 7.8, 0.6], exposure=.42, envIntensity=.5, light="hall",
                lights=[bulb((0, -20.0, 3.2), "#ffe9d0", 10, 12), bulb((-4.6, -4.5, 5.0), "#fff0e2", 75, 26), bulb((4.6, -4.5, 5.0), "#fff0e2", 75, 26), bulb((0, 3.4, 4.6), "#ffe0b8", 60, 18)],
                camera=dict(position=put(.7, -11.65, 5.19), target=put(0, 6.4, 1.75)), stop=put(-.8, -20.4, FLOOR0), seats=[[*put(x, y + .55, z), round(pi, 3)] for run in seat_blocks() for x, y, z in run])          # below the front edge of the seat, where the seated clips have their root
    data["places"] = dict(lectern=[*put(LECTERN[0], LECTERN[1] + .42, z), 0], guest1=[*put(GUESTS[0][0], GUESTS[0][1] - .27, z), 0], guest2=[*put(GUESTS[1][0], GUESTS[1][1] - .27, z), 0], camera=[*put(-8.95, -9.2, floor(8.95, -9.2)), round(pi, 3)])
    data["arrive"], data["leave"] = [*put(-1.1, -20.15, FLOOR0), round(pi, 3)], put(-1.1, -21.9, FLOOR0); return data               # through the glass doors, which stand open


def trace(objs, seats, side, spp):
    """All light at once: the map of the large surfaces, the vertices of the small parts, the seats."""
    for o in objs.values(): o.hide_render = True
    copies = [c for o, q in seats for c in spread_out(o, q, True)]; light, big, small = light_map(objs, side, spp); bpy.context.scene.cycles.samples = max(160, spp * 2)
    seats = light_small([o for (g, m), o in objs.items() if g == "hall_d" and m in MATS], seats)
    for o in [*copies, big, small, *(o for o in bpy.data.objects if o.type == "LIGHT")]: bpy.data.objects.remove(o)
    return light, seats


def people(seats, start=12.0, first=0, last=0):
    """Real seats at all places, and the audience of the forum on them."""
    for o, q in seats: spread_out(o, q)
    try: import event_people, places; print("people:", event_people.place(["forum"], start=start, first=first, last=last, move=tuple(-v for v in places.HALL)), flush=True)
    except Exception as e: print("without people:", repr(e), flush=True)


def scene(start=12.0, first=0, last=0):
    """The hall with lamps and audience for a film, in its own coordinates: those of the page minus places.HALL."""
    build(); assemble(True); seats = seat_objects(taken(notes())); lamps(); people(seats, start, first, last); w = bpy.data.worlds.new("dark"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)


def main():
    p = argparse.ArgumentParser(); a = p.add_argument; a("--out", default=ROOT); a("--spp", type=int, default=0); a("--size", type=int, default=2048); a("--still"); a("--quick", action="store_true"); a("--front", action="store_true"); a("--no-bake", action="store_true"); A = p.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True); build(); data = notes(); down = taken(data); data["taken"] = sorted(down); objs, seats = assemble(bool(A.still)), seat_objects(down); count = lambda o: sum(len(f.vertices) - 2 for f in o.data.polygons)
    print("triangles:", sum(map(count, objs.values())), "and in seats", sum(count(o) * len(q) for o, q in seats), "lamps", len(LAMPS), "seats down", len(down), flush=True); lamps(); trace_scene(A.spp or 64)
    if A.still: import places, shot, stills; people(seats); os.makedirs(A.still, exist_ok=True); shot.engine(64, 64, A.spp or 40, int(os.environ.get("NEU_THREADS", 0))); return stills.take(places.hall()[1], A.still, A.spp or 40, A.quick, A.front, None, tuple(-v for v in places.HALL))
    collision(); cols = [mesh("COL_hall_" + n, V, F, None, None, None, 0) for n, V, F in COLS]; light = None
    for o in cols: o.hide_render = True
    if not A.no_bake: light, seats = trace(objs, seats, A.size, A.spp or 96)
    else:                                                               # even light, to try the shapes on the page
        light_map(objs, A.size, 0); seats = [(o, q, np.ones((len(q), 3))) for o, q in seats]; [bpy.data.objects.remove(bpy.data.objects[n]) for n in ("large", "small")]; light = np.full((A.size, A.size, 3), .5, np.float32)
        for o in [*(o for (g, m), o in objs.items() if g == "hall_d" and m in MATS), *(o for o, *_ in seats)]: store(o, np.full((len(o.data.vertices), 3), .5))
    path = lambda *q: os.path.join(A.out, *q); [os.makedirs(path(q), exist_ok=True) for q in ("public/models", "public/light", "docs")]; lum = light @ np.array([.2126, .7152, .0722]); print("light, percentiles", np.percentile(lum[lum > 1e-4], [5, 25, 50, 75, 95, 99]).round(3))
    export([*objs.items()], cols, seats, os.path.join(TMP, "hall.glb")); both = np.dstack([np.sqrt(np.clip(light / SCALE, 0, 1)), wear(A.size) / 2])[::-1]
    Image.fromarray((both * 255 + .5).astype(np.uint8), "RGBA").save(path("public/light/hall.webp"), quality=88, alpha_quality=60, exact=True, method=5); Image.new("RGB", (64, 64)).save(path("public/light/hall_sun.webp"), quality=80)
    shutil.move(os.path.join(TMP, "hall.glb"), path("public/models/hall.glb")); json.dump(data, open(path("docs/hall.json"), "w"), separators=(",", ":"))


def spread_out(o, q, flat_=False):
    """Real copies of a seat at all of its places."""
    out = []; m = None
    if flat_:
        m = bpy.data.materials.get("t_seat")
        if not m:
            m = bpy.data.materials.new("t_seat"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); d, t, e = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeOutputMaterial"); t.image = picture("seat", tex_seat); nt.links.new(t.outputs[0], d.inputs[0]); nt.links.new(d.outputs[0], e.inputs[0])
    me = o.data.copy() if flat_ else o.data
    if flat_: me.materials.clear(); me.materials.append(m)
    for p in q: c = bpy.data.objects.new("copy", me); c.location = p; bpy.context.scene.collection.objects.link(c); out.append(c)
    o.hide_render = True; return out


def export(objs, cols, seats, out):
    bpy.ops.object.select_all(action="DESELECT")
    for (g, m), o in objs:
        a = o.data.color_attributes.get("Tint")
        if m not in MATS: o.data.color_attributes.remove(a)
        else: o.data.color_attributes.active_color_name = "Tint"; o.data.color_attributes.render_color_index = 0
        o.hide_render = False; o.select_set(True)
    for o, *_ in seats: o.hide_render = False; o.data.color_attributes.remove(o.data.color_attributes["Tint"]); o.select_set(True)
    for o in cols: o.hide_render = False; o.select_set(True)
    raw, packed = os.path.join(TMP, "raw.glb"), os.path.join(TMP, "packed.glb"); bpy.ops.export_scene.gltf(filepath=raw, export_format="GLB", use_selection=True, export_yup=True, export_image_format="AUTO", export_animations=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_active_vertex_color_when_no_material=False, export_extras=False)
    tool = os.environ.get("GLTFPACK")
    if tool: subprocess.run([tool, "-i", raw, "-o", packed, "-cc", "-kn", "-km", "-kv", "-tc", "-tq", "8", "-tl", "1024", "-vp", "16", "-vtf", "-vc", "16", "-tj", os.environ.get("NEU_THREADS", "4")], check=True)
    else: shutil.copy(raw, packed)
    os.makedirs(os.path.dirname(out), exist_ok=True); pack_glb(packed, seats, out); print("hall.glb", round(os.path.getsize(raw) / 1e6, 1), "->", round(os.path.getsize(out) / 1e6, 2), "MB", flush=True)


def build():
    """The whole hall. The sheet of signs comes first, because it says where every sign lies."""
    picture("signs", tex_signs); house(); rear(); balcony(); ceiling(); stage(); lobby()
    with fine():                                       # a dark box around everything, so that no sky shows through a narrow gap
        x, a, b, c, d = 12.35, -23.35, 8.9, -.55, 9.0
        for q, n in (((((-x, a, c), (x, a, c), (x, b, c), (-x, b, c))), (0, 0, 1)), (((-x, a, d), (x, a, d), (x, b, d), (-x, b, d)), (0, 0, -1)), (((-x, a, c), (x, a, c), (x, a, d), (-x, a, d)), (0, 1, 0)), (((-x, b, c), (x, b, c), (x, b, d), (-x, b, d)), (0, -1, 0)), (((-x, a, c), (-x, b, c), (-x, b, d), (-x, a, d)), (1, 0, 0)), (((x, a, c), (x, b, c), (x, b, d), (x, a, d)), (-1, 0, 0))): quad("gloss", *q, n, tint=lin("#08080a"))


if __name__ == "__main__": main()

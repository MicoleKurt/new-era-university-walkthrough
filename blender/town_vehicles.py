"""Jeepney, tricycle, bus and delivery truck as they look from a few steps away, and the picture with their lettering, sheet steel and seat covers.

    python blender/town_vehicles.py OUT           # OUT/town.glb, the pictures town.webp and town_orm.webp, and town.json
    node blender/graft_town.mjs OUT               # puts them into public/models/traffic.glb and props.glb, whatever else has changed in there

The jeepney is the long passenger jeep of Metro Manila: bare steel body, painted wings and roof, open sides, benches along the walls, the way in at the
open back. The tricycle follows the light blue ones that a video of the university shows outside its school gate: closed nose, windscreen, one roof over the
sidecar and the rider. All words on them are invented or say what such signs say everywhere. Lengths, axles and wheels are those of traffic.shapes().
"""
import copy
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import close_ups as C
import vehicles as V
from vehicles import LIGHT, Model, TAU, capsule, grid_faces, smax, smin, smooth_normals, turn, unit

SIZE = 1024
# places in the picture: x, y, width, height
AT = dict(side=(0, 0, 1024, 176), band=(0, 180, 1024, 52), visor=(0, 236, 512, 92), rear=(516, 236, 508, 72), route=(0, 332, 256, 80), route2=(260, 332, 256, 80), coins=(520, 312, 250, 60), smoke=(774, 312, 250, 60), toda=(520, 376, 250, 100),
          steel=(0, 480, 256, 256), quilt=(260, 480, 256, 256), checker=(520, 480, 128, 128), vinyl=(652, 480, 128, 128), face_m=(784, 480, 120, 128), face_f=(904, 480, 120, 128), led=(520, 612, 504, 64), city=(520, 680, 504, 56),
          keep=(0, 740, 380, 60), flap=(384, 740, 120, 60), number=(508, 740, 120, 60), roof=(632, 740, 120, 60), blue=(756, 740, 60, 60), cream=(820, 740, 60, 60), hazard=(884, 740, 140, 60), louvre=(0, 804, 160, 120), mesh=(164, 804, 160, 120), blueside=(328, 804, 300, 120), hair=(632, 804, 60, 60), white=(696, 804, 60, 60), skin=(760, 804, 60, 60),
          concrete=(828, 804, 196, 220), sack=(0, 930, 200, 94))


def font(size, kind="sans"):
    from PIL import ImageFont
    p = {"sans": "crosextra/Carlito-Bold.ttf", "italic": "crosextra/Carlito-BoldItalic.ttf", "serif": "liberation/LiberationSerif-BoldItalic.ttf", "wide": "dejavu/DejaVuSans-Bold.ttf", "mono": "dejavu/DejaVuSansMono-Bold.ttf"}[kind]; return ImageFont.truetype("/usr/share/fonts/truetype/" + p, size)


def pictures(folder):
    """The colours, and roughness and metal, of everything in AT."""
    from PIL import Image, ImageDraw, ImageFilter
    from scipy.ndimage import gaussian_filter, gaussian_filter1d
    q = 2; A = Image.new("RGB", (SIZE, SIZE), (150, 150, 150)); O = np.zeros((SIZE, SIZE, 3), np.float32); O[:] = (1, 0.5, 0); rng = np.random.default_rng(5); noise = lambda h, w, sy, sx: (lambda n: (n - n.min()) / np.ptp(n))(gaussian_filter1d(gaussian_filter1d(rng.random((h, w)), sy, axis=0), sx, axis=1))

    def put(name, im, rough=0.5, metal=0.0):
        x, y, w, h = AT[name]; A.paste(im.convert("RGB").resize((w, h), Image.LANCZOS), (x, y)); O[y : y + h, x : x + w] = np.stack(np.broadcast_arrays(np.ones((h, w)), rough, metal), -1)

    def new(name, colour): x, y, w, h = AT[name]; im = Image.new("RGB", (w * q, h * q), colour); return im, ImageDraw.Draw(im), w * q, h * q

    def brushed(w, h, base=188):
        g = base + 26 * (noise(h, w, 0.4, 26) - 0.5) + 20 * (noise(h, w, 30, 30) - 0.5); return np.stack([g * 0.985, g, g * 1.012], -1)

    def words(d, box, text, fill, kind="sans", edge=None, thick=0):
        x0, y0, x1, y1 = box; s = 10
        while font(s + 2, kind).getlength(text) < x1 - x0 and s < (y1 - y0) * 1.25: s += 2
        d.text(((x0 + x1) / 2, (y0 + y1) / 2), text, font=font(s, kind), fill=fill, anchor="mm", stroke_width=thick, stroke_fill=edge)

    def star(d, x, y, r, fill, edge=None): d.polygon([(x + (r if i % 2 == 0 else r * 0.42) * math.sin(i * math.pi / 5), y - (r if i % 2 == 0 else r * 0.42) * math.cos(i * math.pi / 5)) for i in range(10)], fill=fill, outline=edge)

    def rivets(d, w, y, step, r=3.4):
        for x in range(int(step / 2), w, step): d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 152, 155)); d.ellipse((x - r, y - r - 1, x + r * 0.5, y + r * 0.3), fill=(226, 228, 230))

    def film(im, share=0.55, low=0.45):      # road dust towards the lower edge, and the stripes water left
        a = np.asarray(im, np.float32); h, w = a.shape[:2]; y = np.linspace(0, 1, h)[:, None]; run = np.clip(noise(h, w, 60, 1.6) * 2.4 - 1.0, 0, 1); cloud = noise(h, w, 22, 22); g = (np.clip((y - (1 - low)) / low, 0, 1) ** 1.5 * (0.45 + 0.75 * cloud) * share + run * 0.10)[..., None]; g = np.clip(g, 0, 1); return Image.fromarray(np.clip(a * (1 - g) + np.array((121, 106, 86.0)) * g, 0, 255).astype(np.uint8))

    # steel sheets: plain with a seam and rivets, quilted in diamonds
    im = Image.fromarray(np.clip(brushed(512, 512), 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); d.line((0, 6, 512, 6), fill=(108, 110, 113), width=3); d.line((0, 9, 512, 9), fill=(224, 226, 228), width=2); rivets(d, 512, 22, 64); put("steel", im, 0.27, 0.78)
    yy, xx = np.mgrid[0:512, 0:512]; u, v = (xx + yy) % 64, (xx - yy) % 64; k = brushed(512, 512, 182); k += (np.where((u < 3) | (v < 3), -46, 0) + np.where((u > 3) & (u < 7) | (v > 60), 30, 0) + (np.minimum(u, v) - 32) * 0.5)[..., None]; put("quilt", Image.fromarray(np.clip(k, 0, 255).astype(np.uint8)), 0.22, 0.8)
    yy, xx = np.mgrid[0:256, 0:256]; k = np.full((256, 256), 128.0) + 24 * (noise(256, 256, 10, 10) - 0.5)
    for ox, oy, s in ((0, 0, 1), (32, 32, -1)): a, b = (xx + ox) % 64 - 32, (yy + oy) % 64 - 32; r = np.hypot((a + s * b) / 25, (a - s * b) / 6.5); k = np.where(r < 1, 178 - 40 * r, np.where(r < 1.25, 92, k))
    put("checker", Image.fromarray(np.clip(np.stack([k, k * 0.985, k * 0.95], -1), 0, 255).astype(np.uint8)), 0.42, 0.55)
    # seat covers: maroon vinyl sewn in pleats
    yy, xx = np.mgrid[0:256, 0:256]; p = np.abs((xx % 32) / 32 - 0.5) * 2; k = (0.62 + 0.42 * (1 - p**5)) * (0.9 + 0.2 * noise(256, 256, 8, 8)); k = np.where((yy % 128 < 4), k * 0.5, k); put("vinyl", Image.fromarray(np.clip(np.stack([k * 104, k * 26, k * 27], -1), 0, 255).astype(np.uint8)), 0.38)
    # long side of the jeepney: steel, painted sweeps, a star and its name
    im, d, w, h = new("side", 0); im = Image.fromarray(np.clip(brushed(w, h, 192), 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); X = np.linspace(0, w, 160)
    for a, b, s, c in ((0.70, 0.20, 0.0, (158, 24, 30)), (0.60, 0.115, 0.10, (231, 176, 34)), (0.525, 0.06, 0.18, (28, 62, 140)), (0.30, 0.045, 0.45, (158, 24, 30))):
        top = h * (a - 0.18 * np.sin((X / w + s) * math.pi * 1.6)); wide = h * b * (0.25 + 0.75 * np.clip(np.minimum(X / w, 1 - X / w) * 5, 0, 1)); d.polygon([*zip(X, top), *zip(X[::-1], (top + wide)[::-1])], fill=c, outline=(40, 40, 44))
    for x, r in ((0.075, 0.17), (0.925, 0.17)): star(d, w * x, h * 0.36, h * r * 1.25, (246, 243, 232)); star(d, w * x, h * 0.36, h * r, (190, 28, 34), (60, 10, 14))
    words(d, (w * 0.27, h * 0.16, w * 0.73, h * 0.72), "Tala ng Umaga", (250, 246, 232), "serif", (28, 40, 96), 7)
    d.rectangle((0, h - 26, w, h - 20), fill=(110, 112, 115)); rivets(d, w, h - 12, 56); rivets(d, w, 12, 56); put("side", film(im, 0.5, 0.42), 0.32, 0.45)
    im, d, w, h = new("band", (244, 240, 226)); d.rectangle((0, 0, w, 7), fill=(158, 24, 30)); d.rectangle((0, h - 8, w, h), fill=(158, 24, 30))
    for x, t in ((0.17, "CENTRAL AVE"), (0.50, "PALENGKE"), (0.83, "SIMBAHAN")): words(d, (w * (x - 0.14), 14, w * (x + 0.14), h - 14), t, (22, 40, 104))
    for x in (0.333, 0.667): star(d, w * x, h / 2, h * 0.3, (190, 28, 34))
    put("band", film(im, 0.2, 0.3), 0.4)
    im, d, w, h = new("visor", 0); y = np.linspace(0, 1, h)[:, None, None]; im = Image.fromarray(np.broadcast_to((1 - y) * np.array((26, 52, 128.0)) + y * np.array((196, 40, 36.0)), (h, w, 3)).astype(np.uint8)); d = ImageDraw.Draw(im); d.rectangle((3, 3, w - 4, h - 4), outline=(236, 196, 60), width=7); words(d, (w * 0.25, h * 0.08, w * 0.75, h * 0.9), "TALA", (252, 226, 96), "italic", (30, 14, 14), 6); [star(d, w * x, h * 0.5, h * r, (250, 246, 230)) for x, r in ((0.10, 0.27), (0.21, 0.17), (0.79, 0.17), (0.90, 0.27))]; put("visor", im, 0.35)
    im, d, w, h = new("rear", (238, 233, 214)); d.rectangle((3, 3, w - 4, h - 4), outline=(158, 24, 30), width=6); words(d, (30, 10, w - 30, h - 10), "GOD BLESS OUR TRIP", (158, 24, 30)); put("rear", film(im, 0.35, 0.4), 0.45)
    for name, t, c, b in (("route", "CENTRAL AVE", (16, 16, 18), (250, 226, 40)), ("route2", "PALENGKE", (250, 250, 246), (176, 26, 30))): im, d, w, h = new(name, b); words(d, (16, 8, w - 16, h - 8), t, c); put(name, im, 0.55)
    im, d, w, h = new("coins", (246, 244, 236)); words(d, (14, 4, w - 14, h * 0.5), "BARYA LANG PO", (20, 40, 110)); words(d, (14, h * 0.48, w - 14, h - 4), "SA UMAGA", (176, 26, 30)); put("coins", im, 0.6)
    im, d, w, h = new("smoke", (246, 244, 236)); words(d, (14, 4, w - 14, h - 4), "NO SMOKING", (176, 26, 30)); put("smoke", im, 0.6)
    im, d, w, h = new("toda", (244, 244, 240)); d.rectangle((5, 5, w - 6, h - 6), outline=(20, 60, 130), width=6); words(d, (20, 8, w - 20, h * 0.42), "CENTRAL TODA", (20, 60, 130)); words(d, (20, h * 0.36, w - 20, h - 4), "0128", (18, 18, 20)); put("toda", film(im, 0.25, 0.3), 0.5)
    im, d, w, h = new("flap", (24, 24, 25)); words(d, (20, 10, w - 20, h - 24), "TALA", (222, 220, 210)); put("flap", film(im, 0.8, 0.6), 0.85)
    im, d, w, h = new("number", (246, 226, 40)); words(d, (14, 4, w - 14, h - 4), "128", (18, 18, 20)); put("number", im, 0.5)
    # bus and truck
    im, d, w, h = new("led", (10, 10, 11)); t = Image.new("L", (126, 16)); words(ImageDraw.Draw(t), (4, 1, 122, 15), "CENTRAL AVE", 255, "wide"); a = np.asarray(t); [d.ellipse((x * 8 + 1, y * 8 + 1, x * 8 + 7, y * 8 + 7), fill=(255, 150, 24) if a[y, x] > 110 else (34, 26, 18)) for y in range(16) for x in range(126)]; put("led", im, 0.4)
    im, d, w, h = new("city", (240, 241, 238)); words(d, (20, 4, w - 20, h - 4), "CITY BUS   028", (24, 70, 124), "italic"); put("city", im, 0.35)
    im, d, w, h = new("keep", (196, 28, 30)); d.rectangle((6, 6, w - 7, h - 7), outline=(248, 246, 238), width=5); words(d, (24, 10, w - 24, h - 10), "KEEP DISTANCE", (248, 246, 238)); put("keep", film(im, 0.5, 0.6), 0.4)
    im, d, w, h = new("hazard", (222, 222, 214)); [d.polygon([(x, 0), (x + 50, 0), (x + 50 - h, h), (x - h, h)], fill=(186, 26, 28)) for x in range(0, w + h, 100)]; put("hazard", film(im, 0.5, 0.7), 0.4)
    # small patches
    for n, c, r in (("roof", (222, 216, 200), 0.7), ("blue", (47, 134, 200), 0.24), ("cream", (226, 214, 184), 0.5), ("white", (232, 232, 228), 0.4), ("skin", (158, 108, 78), 0.62)): im, d, w, h = new(n, c); k = np.asarray(im, np.float32) * (0.955 + 0.09 * noise(h, w, 8, 8))[..., None]; put(n, Image.fromarray(np.clip(k, 0, 255).astype(np.uint8)), r)
    im, d, w, h = new("hair", (22, 18, 16)); [d.line((x, 0, x + rng.integers(-9, 9), h), fill=tuple(int(c * g) for c in (30, 24, 20)), width=2) for x in range(0, w, 2) for g in [0.5 + 1.3 * rng.random()]]; put("hair", im, 0.9)
    im, d, w, h = new("louvre", (178, 180, 183)); [(d.rectangle((26, y, w - 26, y + 8), fill=(34, 35, 37)), d.rectangle((26, y - 9, w - 26, y - 1), fill=(224, 226, 228))) for y in range(26, h - 14, 26)]; put("louvre", film(im, 0.4, 0.5), 0.3, 0.6)
    im, d, w, h = new("mesh", (16, 16, 17)); [d.line((x, 0, x - h, h), fill=(96, 98, 100), width=3) for x in range(0, w + h, 18)]; [d.line((x, 0, x + h, h), fill=(96, 98, 100), width=3) for x in range(-h, w, 18)]; put("mesh", im, 0.5, 0.3)
    im, d, w, h = new("blueside", (47, 134, 200)); d.rectangle((0, h * 0.60, w, h * 0.70), fill=(236, 236, 230)); d.rectangle((0, h * 0.72, w, h * 0.76), fill=(188, 30, 34)); words(d, (w * 0.12, h * 0.10, w * 0.88, h * 0.56), "Bituin", (246, 244, 234), "serif", (18, 50, 110), 4); put("blueside", film(im, 0.7, 0.45), 0.28)
    # spun concrete with rain stains and the remains of glued paper; woven plastic of the sacks people put out on the kerb
    im, d, w, h = new("concrete", 0); k = 168 + 26 * (noise(h, w, 40, 14) - 0.5) + 22 * (noise(h, w, 3, 3) - 0.5) - 46 * np.clip(noise(h, w, 70, 2.5) * 2.2 - 1.15, 0, 1); [k.__setitem__((slice(y, y + 2), slice(None)), k[y : y + 2] * 0.9) for y in (3, h // 2)]; im = Image.fromarray(np.clip(np.stack([k, k * 0.975, k * 0.93], -1), 0, 255).astype(np.uint8)); put("concrete", im, 0.88)
    im, d, w, h = new("sack", 0); yy, xx = np.mgrid[0:h, 0:w]; k = (0.72 + 0.34 * noise(h, w, 5, 16)) * (1 - 0.13 * ((xx // 4 + yy // 4) % 2)); put("sack", Image.fromarray(np.clip(np.stack([k * 92, k * 150, k * 138], -1), 0, 255).astype(np.uint8)), 0.55)
    # heads, unrolled: the face is in the middle, hair all round it
    for n, long in (("face_m", 0), ("face_f", 1)):
        im, d, w, h = new(n, (158, 108, 78)); k = w / 240; cx = w / 2; d.rectangle((0, 0, w, h * 0.20), fill=(20, 16, 15)); side = 0.24 if long else 0.20
        for s in (0, 1): x = [0, w * side] if s == 0 else [w * (1 - side), w]; d.rectangle((x[0], 0, x[1], h * (0.95 if long else 0.56)), fill=(20, 16, 15))
        for s in (-1, 1):
            x = cx + s * 24 * k; d.ellipse((x - 15 * k, h * 0.455, x + 15 * k, h * 0.53), fill=(140, 93, 67)); d.ellipse((x - 9.5 * k, h * 0.475, x + 9.5 * k, h * 0.518), fill=(214, 204, 194)); d.ellipse((x - 4.6 * k, h * 0.473, x + 4.6 * k, h * 0.520), fill=(28, 18, 14)); d.line((x - 11 * k, h * 0.480, x, h * 0.466, x + 11 * k, h * 0.480), fill=(30, 20, 17), width=int(4 * k)); d.line((x - 14 * k, h * 0.425, x + s * 2 * k, h * 0.408, x + 14 * k, h * 0.422), fill=(38, 27, 22), width=int((5 if long else 8) * k))
        d.ellipse((cx - 12 * k, h * 0.60, cx + 12 * k, h * 0.645), fill=(142, 94, 68)); [d.ellipse((cx + s * 7 * k - 3 * k, h * 0.622, cx + s * 7 * k + 3 * k, h * 0.640), fill=(84, 50, 38)) for s in (-1, 1)]; d.ellipse((cx - 19 * k, h * 0.700, cx + 19 * k, h * 0.745), fill=(150, 74, 66) if long else (138, 80, 66)); d.line((cx - 18 * k, h * 0.722, cx + 18 * k, h * 0.722), fill=(84, 42, 38), width=int(3 * k)); im = im.filter(ImageFilter.GaussianBlur(2.2)); put(n, im, 0.6)
    os.makedirs(folder, exist_ok=True); A.save(os.path.join(folder, "town.webp"), quality=84, method=6); Image.fromarray((O * 255).round().astype(np.uint8)).resize((512, 512), Image.BOX).save(os.path.join(folder, "town_orm.webp"), quality=90, method=6); return A


# ------------------------------------------------------------------ building with the picture
def uv_of(name, u, v, inset=1.5):
    """Place in the picture: u to the right and v upwards, both 0 to 1 within a region."""
    x, y, w, h = AT[name]; return np.stack([(x + inset + np.asarray(u, float) * (w - 2 * inset)) / SIZE, 1 - (y + h - inset - np.asarray(v, float) * (h - 2 * inset)) / SIZE], -1)


def flat_colour(M, name, start):
    """Gives everything added since `start` one patch of the picture."""
    for p in M.parts[start:]: p[0] = "town"; p[4] = np.tile(uv_of(name, 0.5, 0.5), (len(p[1]), 1))


def patch(M, name, o, a, b, thick=0.0, part=(0, 0, 1, 1), edge="steelplate"):
    """A sheet from corner o along a (to the right of the picture) and b (upwards), seen from the side a x b. `thick`: its depth behind."""
    o, a, b = (np.array(q, float) for q in (o, a, b)); n = unit(np.cross(a, b)); u0, v0, u1, v1 = part; Q = [o, o + a, o + a + b, o + b]; M.add("town", Q, [(0, 1, 2), (0, 2, 3)], np.tile(n, (4, 1)), uv_of(name, [u0, u1, u1, u0], [v0, v0, v1, v1]))
    if thick:
        R = [p - n * thick for p in Q]; M.flat(edge, [R[::-1]] + [(Q[(i + 1) % 4], Q[i], R[i], R[(i + 1) % 4]) for i in range(4)])


def tiles(M, name, o, a, b, size=0.5, **more):
    """The same with the picture repeated every `size` metres, and a point at least that often, which the dust needs."""
    o, a, b = (np.array(q, float) for q in (o, a, b)); i, j = (max(1, int(round(np.linalg.norm(q) / size))) for q in (a, b))
    if LIGHT[0]: i = j = 1
    for x in range(i):
        for y in range(j): patch(M, name, o + a * x / i + b * y / j, a / i, b / j, **more)


def gasket(M, Q, r=0.012, mat="rubber", inner=0.02):
    """Rubber round a pane, through its corners Q, which are rounded."""
    Q = np.array(Q, float); P = []
    for i in range(len(Q)):
        a, b, c = Q[i - 1], Q[i], Q[(i + 1) % len(Q)]; e = min(0.05, 0.4 * np.linalg.norm(a - b), 0.4 * np.linalg.norm(c - b)); p, q = b + unit(a - b) * e, b + unit(c - b) * e; P += [p, (p + 2 * b + q) / 4, q] if not LIGHT[0] else [b]
    M.tube(mat, [*P, P[0]], r, 5, caps=False)


def pane(M, Q, mat="glass_front", out=0.0):
    Q = np.array(Q, float); M.flat(mat, [Q]); gasket(M, Q)


def lamp(M, p, r, mat, d=(0, -1, 0), deep=0.05, ring=0.012):
    """Round lamp in a chrome ring, with its reflector behind the lens."""
    s = 20 if r > 0.06 else 12; M.lathe("chrome", [(r + ring, -deep), (r + ring, 0.0), (r + ring * 0.5, 0.010), (r, 0.004)], p, d, s); M.lathe(mat, [(r, 0.002), (r * 0.55, 0.014 if r < 0.06 else 0.022), (0, 0.018 if r < 0.06 else 0.030)], p, d, s)      # from the rim inwards, or it would face the wrong way
    if mat == "lens_clear" and not LIGHT[0]: M.lathe("reflector", [(0, -deep * 0.8), (r * 0.6, -deep * 0.55), (r * 0.98, 0.0)], p, d, s)


def person(M, hip, yaw=0.0, shirt="cloth_a", wheel=None, lean=0.0, woman=False, ride=False, pants="jeans", number=0):
    """Somebody who sits: clothes with a collar, arms, and a head with an invented face. `wheel`: where the hands are, from the hip, or None for the lap."""
    i = M.mark(); r = random.Random(number); sm = lambda *f: __import__("functools").reduce(lambda a, b: smin(a, b, 0.045), f); q = lambda y, z: (0, y + lean * z, z); L = LIGHT[0]; h = 0.052; wide = 0.94 if woman else 1.0; body = Model(); was, LIGHT[0] = LIGHT[0], False
    try:
        body.blob(shirt, lambda P: smax(sm(capsule(P * (0.72 / wide, 1, 1), q(0.02, 0.10), q(0.07, 0.40), 0.115), capsule(P, (-0.135 * wide, 0.075, 0.49), (0.135 * wide, 0.075, 0.49), 0.062), *(capsule(P, (s * 0.18 * wide, 0.075, 0.485), (s * 0.245 * wide, 0.01, 0.27), 0.052) for s in (1, -1))), P[:, 2] - 0.56, 0.02), (-0.36, -0.18, -0.05), (0.36, 0.28, 0.62), h)
        hand = (0.10, -0.26, 0.10) if wheel is None else wheel
        for s in (1, -1): body.blob("skin2", lambda P: smin(capsule(P, (s * 0.245 * wide, 0.01, 0.27), (s * hand[0], *hand[1:]), 0.033), capsule(P, (s * hand[0], *hand[1:]), (s * hand[0] * 0.8, hand[1] - 0.05, hand[2] + 0.01), 0.036), 0.02), (-0.36, min(-0.12, hand[1] - 0.14), min(0.0, hand[2] - 0.08)), (0.36, 0.09, 0.45 if wheel is None else max(0.45, hand[2] + 0.1)), 0.042)
        knee, foot = ((0.17, -0.42, 0.0), (0.15, -0.34, -0.38)) if ride else ((0.12, -0.42, 0.075), (0.11, -0.47, -0.36))
        body.blob(pants, lambda P: sm(*(capsule(P, (s * 0.085, 0.02, 0.05), (s * knee[0], *knee[1:]), 0.076) for s in (1, -1)), *(capsule(P, (s * knee[0], *knee[1:]), (s * foot[0], *foot[1:]), 0.054) for s in (1, -1))), (-0.30, -0.58, -0.46), (0.30, 0.16, 0.2), h)
        for s in (1, -1): body.blob("trim" if number % 2 else "white_plastic", lambda P: capsule(P, (s * foot[0], foot[1] + 0.02, foot[2] - 0.06), (s * foot[0], foot[1] - 0.12, foot[2] - 0.075), 0.045), (s * foot[0] - 0.08, foot[1] - 0.2, foot[2] - 0.14), (s * foot[0] + 0.08, foot[1] + 0.1, foot[2] + 0.02), 0.04)
    finally: LIGHT[0] = was
    M.parts += C.fewer([p for p in body.parts], 240 if L else 620, 4)
    # neck and head: an egg with nose, chin and ears; its picture is wound round it
    n, m = (7, 10) if L else (11, 16); a = np.linspace(0.06, math.pi - 0.05, n); b = np.linspace(-math.pi, math.pi, m + 1); A, B = np.meshgrid(a, b, indexing="ij"); jaw = 1 - 0.24 * np.clip(-np.cos(A) - 0.1, 0, 1); x, y, z = 0.074 * np.sin(A) * np.sin(B) * jaw, -0.092 * np.sin(A) * np.cos(B), 0.115 * np.cos(A); front = np.clip(np.cos(B), 0, 1)
    y = y - 0.020 * front**14 * np.exp(-(((A - 1.86) / 0.20) ** 2)) - 0.010 * front**6 * np.exp(-(((A - 2.5) / 0.24) ** 2)) + 0.004 * front**6 * np.exp(-(((A - 1.55) / 0.13) ** 2)); top = np.array(q(0.045, 0.705)); P = np.stack([x, y, z], -1).reshape(-1, 3) + top; T = grid_faces(n, m + 1); N = smooth_normals(P, T); N = N if (N * (P - top)).sum() > 0 else -N; f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T if (f * N[T[:, 0]]).sum() > 0 else T[:, ::-1]
    N = N.reshape(n, m + 1, 3); N[:, 0] = N[:, -1] = unit(N[:, 0] + N[:, -1]); M.add("town", P, T, N.reshape(-1, 3), uv_of("face_f" if woman else "face_m", ((B / math.pi) * -0.5 + 0.5).ravel(), (1 - A / math.pi).ravel())); M.tube("skin2", [np.array(q(0.075, 0.50)), np.array(q(0.055, 0.64))], 0.050, 8, caps=False)
    if not L: [M.tube("skin2", [top + (s * 0.066, 0.004, 0.012), top + (s * 0.080, 0.016, 0.0), top + (s * 0.068, 0.008, -0.026)], [0.012, 0.014, 0.008], 5) for s in (1, -1)]
    # hair stands a little off the head
    a = np.linspace(0.02, 1.85 if not woman else 2.15, 5 if L else 6); A, B = np.meshgrid(a, np.linspace(-math.pi, math.pi, m + 1), indexing="ij"); face = np.clip(np.cos(B) * 1.25, 0, 1); A = A * (1 - face * (0.52 if not woman else 0.56)); A = A * (1 + 0.045 * np.sin(7 * B + number) * np.sin(3 * B)); k = 1.115 + 0.045 * np.sin(5 * B + number) * np.sin(A) + 0.03 * np.sin(A * 7 + B * 3); x, y, z = 0.077 * np.sin(A) * np.sin(B) * k, -0.093 * np.sin(A) * np.cos(B) * k, 0.118 * np.cos(A) * k
    if woman: back = np.clip(-np.cos(B) + 0.45, 0, 1) * np.clip((A - 1.7) / 0.4, 0, 1); z = z - 0.16 * back; y = y + 0.01 * back
    P = np.stack([x, y, z], -1).reshape(-1, 3) + top; T = grid_faces(len(a), m + 1); N = unit(P - top); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T if (f * N[T[:, 0]]).sum() > 0 else T[:, ::-1]; M.add("town", P, T, N, uv_of("hair", (B.ravel() / math.pi * 2.5) % 1 * 0.9 + 0.05, 1 - A.ravel() / 2.4))
    return M.move(i, turn("z", math.degrees(yaw)), hip)


def horse(M, p, s=1.0):
    """The prancing horse on a bonnet."""
    i = M.mark(); F = lambda P: min_of([capsule(P, (0, 0.05, 0.10), (0, -0.03, 0.125), 0.020), capsule(P, (0, -0.035, 0.13), (0, -0.065, 0.175), 0.012), capsule(P, (0, -0.066, 0.178), (0, -0.095, 0.160), 0.009), capsule(P, (0, 0.065, 0.115), (0, 0.105, 0.075), 0.008), *(capsule(P, (e * 0.010, 0.05, 0.095), (e * 0.012, 0.058, 0.012), 0.008) for e in (1, -1)), capsule(P, (0.010, -0.03, 0.11), (0.012, -0.075, 0.085), 0.0075), capsule(P, (0.012, -0.075, 0.085), (0.012, -0.070, 0.050), 0.006), capsule(P, (-0.010, -0.03, 0.11), (-0.012, -0.065, 0.070), 0.0075)])
    was, LIGHT[0] = LIGHT[0], False
    try: B = Model(); B.blob("chrome", F, (-0.04, -0.12, 0.0), (0.04, 0.13, 0.21), 0.0115)
    finally: LIGHT[0] = was
    M.parts += C.fewer(B.parts, 60 if LIGHT[0] else 460, 6); M.lathe("chrome", [(0, 0.018), (0.016, 0.016), (0.030, 0.004), (0.034, 0)], (0, 0.03, 0), (0, 0, 1), 14); M.move(i, np.eye(3) * s, p)
    for q in M.parts[i:]: q[3] = unit(q[3])


def min_of(fs):
    out = fs[0]
    for f in fs[1:]: out = smin(out, f, 0.012)
    return out


# ------------------------------------------------------------------ the long passenger jeep
def jeepney():
    M = Model(); X, L, fa, ra = 0.93, 6.35, 0.78, 4.55; st = "steelplate"; both = lambda f: [f(s) for s in (1, -1)]; hi = not LIGHT[0]
    box = lambda mat, s, x0, x1, y0, y1, z0, z1, r=0.008: M.box(mat, (min(s * x0, s * x1), y0, z0), (max(s * x0, s * x1), y1, z1), r)

    def wall(name, s, x, y0, y1, z0, z1, size=0.55, **more):      # a sheet on the outside of side s; the picture reads forwards on both sides
        o, a = ((s * x, y0, z0), (0, y1 - y0, 0)) if s > 0 else ((s * x, y1, z0), (0, y0 - y1, 0)); (tiles if size else patch)(M, name, o, a, (0, 0, z1 - z0), **(dict(size=size) if size else {}), **more)

    # bonnet: narrow at the grille, rounded shoulders, its lid painted
    ys = np.array([0.15, 0.17, 0.22, 0.6, 1.1, 1.5, 1.78]); n = 13; rows = []
    for y in ys:
        w = np.interp(y, (0.15, 0.22, 1.78), (0.40, 0.425, 0.68)); t = np.interp(y, (0.15, 0.17, 0.22, 0.6, 1.78), (1.15, 1.175, 1.20, 1.235, 1.345)); r = 0.13; e = np.linspace(0, math.pi / 2, 6); half = [(w, 0.62), (w, t - r)] + [(w - r + r * math.cos(a), t - r + r * math.sin(a)) for a in e[1:]]; half = half[::1]; half = half[:-1] + [(w - r, t), (0, t + 0.022)]; rows.append([(x, y, z) for x, z in half] + [(-x, y, z) for x, z in half[-2::-1]])
    R = np.array(rows); V_ = R.reshape(-1, 3); T = grid_faces(len(ys), R.shape[1]); N = smooth_normals(V_, T); c = V_.mean(0) - (0, 0, 0.2); fl = np.sign((N * (V_ - c)).sum(1).mean()); N = N * fl; f = np.cross(V_[T[:, 1]] - V_[T[:, 0]], V_[T[:, 2]] - V_[T[:, 0]]); T = np.where(((f * N[T[:, 0]]).sum(1) > 0)[:, None], T, T[:, ::-1]); lid = V_[T][:, :, 2].min(1) > 1.045 + 0.06 * V_[T][:, :, 1].mean(1); M.add("paint", V_, T[lid], N); M.add(st, V_, T[~lid], N)
    both(lambda s: M.tube("chrome", [(s * np.interp(y, (0.15, 0.22, 1.78), (0.402, 0.427, 0.682)), y, np.interp(y, (0.15, 0.22, 0.6, 1.78), (1.02, 1.07, 1.105, 1.215)) - 0.005) for y in (0.17, 0.3, 0.6, 1.1, 1.77)], 0.008, 5)); M.tube("chrome", [(0, y, z + 0.024) for y, z in ((0.17, 1.175), (0.22, 1.20), (0.6, 1.235), (1.76, 1.343))], 0.007, 5)
    both(lambda s: patch(M, "louvre", *(((s * 0.496, 0.62, 0.72), (0.102, 0.62, 0)) if s > 0 else ((s * 0.598, 1.24, 0.72), (0.102, -0.62, 0))), (0, 0, 0.30))); horse(M, (0, 0.30, 1.225), 1.05)
    # face: grille of bright bars in a frame, lamps in chrome cups
    M.flat(st, [[(-0.40, 0.149, 0.62), (0.40, 0.149, 0.62), (0.40, 0.149, 1.02), (0.31, 0.149, 1.145), (0, 0.149, 1.17), (-0.31, 0.149, 1.145), (-0.40, 0.149, 1.02)]]); patch(M, "mesh", (-0.32, 0.145, 0.68), (0.64, 0, 0), (0, 0, 0.42)); gasket(M, [(-0.33, 0.135, 0.67), (0.33, 0.135, 0.67), (0.33, 0.135, 1.05), (0.25, 0.135, 1.12), (-0.25, 0.135, 1.12), (-0.33, 0.135, 1.05)], 0.016, "chrome")
    for i in range(9): M.box("chrome", (-0.313, 0.112, 0.700 + i * 0.042), (0.313, 0.134, 0.718 + i * 0.042), 0.006)
    M.lathe("chrome", [(0, 0.016), (0.055, 0.012), (0.066, 0.0), (0.066, -0.02)], (0, 0.108, 0.88), (0, -1, 0), 20); P = [((0.047 if i % 2 == 0 else 0.020) * math.sin(i * math.pi / 5), 0.0915, 0.88 + (0.047 if i % 2 == 0 else 0.020) * math.cos(i * math.pi / 5)) for i in range(10)]; M.flat("gold", [[P[0], P[9], (0, 0.090, 0.88), P[1]][::1]] + [[P[i], P[i - 1], (0, 0.090, 0.88), P[(i + 1) % 10]] for i in (2, 4, 6, 8)])
    both(lambda s: (M.lathe("chrome", [(0, -0.17), (0.05, -0.15), (0.100, -0.07), (0.118, 0.0), (0.124, 0.012), (0.114, 0.022), (0.104, 0.008)], (s * 0.535, 0.13, 0.955), (0, -1, 0), 24), M.lathe("reflector", [(0, -0.075), (0.06, -0.05), (0.104, 0.0)], (s * 0.535, 0.13, 0.955), (0, -1, 0), 20) if hi else 0, M.lathe("lens_clear", [(0.103, 0.008), (0.06, 0.028), (0, 0.038)], (s * 0.535, 0.13, 0.955), (0, -1, 0), 20), M.tube("chrome", [(s * 0.40, 0.28, 0.80), (s * 0.535, 0.29, 0.885)], 0.018, 8)))
    both(lambda s: (lamp(M, (s * 0.70, 0.415, 1.045), 0.036, "lens_amber"), M.tube("chrome", [(s * 0.70, 0.45, 0.93), (s * 0.70, 0.45, 1.03)], 0.012, 6), lamp(M, (s * 0.30, -0.045, 0.70), 0.055, "lens_clear", deep=0.06), M.tube("chrome", [(s * 0.30, 0.0, 0.58), (s * 0.30, 0.0, 0.66)], 0.012, 6)))
    # bumper: a rounded steel beam with quilted plates, guards and the number
    t = np.linspace(-1, 1, 11); prof = np.array([(0.09, 0.0), (0.0, 0.0), (-0.024, 0.022), (-0.03, 0.08), (-0.024, 0.138), (0.0, 0.16), (0.09, 0.16)]); M.loft(st, [[(x * 0.94, y + 0.10 * abs(x) ** 6, 0.43 + z) for y, z in prof] for x in t]); both(lambda s: patch(M, "quilt", (s * 0.55 - 0.27, -0.0335, 0.455), (0.54, 0, 0), (0, 0, 0.11), part=(0, 0, 1, 0.22)))
    both(lambda s: M.tube("chrome", [(s * 0.25, 0.02, 0.40), (s * 0.25, -0.050, 0.44), (s * 0.25, -0.055, 0.57), (s * 0.25, 0.0, 0.625)], 0.018, 8)); V.mc_plate(M, (0, -0.036, 0.51), 0, w=0.39, h=0.14, front=True); M.tube("chrome", [(-0.80, 0.03, 0.66), (0.80, 0.03, 0.66)], 0.013, 8); both(lambda s: M.tube("chrome", [(s * 0.80, 0.03, 0.66), (s * 0.80, 0.04, 0.58)], 0.013, 8))

    # wings: rolled sheet with a bead along its edge
    def wing(s):
        a = np.linspace(-1.32, 1.15, 16 if hi else 8); arc = [(fa + 0.50 * math.sin(q), 0.405 + 0.50 * math.cos(q)) for q in a] + [(1.62, 0.50)]; prof = [(0.44, 0.012), (0.60, 0.030), (0.78, 0.022), (0.885, -0.004), (0.925, -0.040), (0.930, -0.075)]; i = M.mark()
        rows = np.array([[(s * x, y + math.sin(q) * dz * 0.6, z + dz) for x, dz in prof] for (y, z), q in zip(arc, [*a, 1.2])]); P = rows.reshape(-1, 3); T = grid_faces(len(rows), len(prof)); N = smooth_normals(P, T); sg = np.sign((N * (P - (s * 0.5, fa, 0.3))).sum()); N *= sg; f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T if (f * N[T[:, 0]]).sum() > 0 else T[:, ::-1]; M.add("paint", P, T, N); M.add("under", P - N * 0.014, T[:, ::-1], -N); M.tube("chrome", rows[:, -1], 0.009, 5)
    both(wing); both(lambda s: (tiles(M, "checker", (s * 0.70 - 0.24, 1.58, 0.505), (0.48, 0, 0), (0, 1.02, 0), 0.24, thick=0.045), M.tube("chrome", [(s * 0.945, 1.58, 0.485), (s * 0.945, 2.60, 0.485)], 0.010, 6)))
    # cowl, windscreen in two panes with rubber, wipers, route cards behind the glass
    y = 1.78; M.box(st, (-X, y, 0.95), (X, y + 0.04, 1.375), 0.01); patch(M, "quilt", (-X + 0.02, y - 0.002, 1.05), (0.33, 0, 0), (0, 0, 0.27), part=(0, 0, 0.62, 0.5)); patch(M, "quilt", (X - 0.35, y - 0.002, 1.05), (0.33, 0, 0), (0, 0, 0.27), part=(0, 0, 0.62, 0.5))
    both(lambda s: box(st, s, X - 0.075, X, y, y + 0.05, 1.36, 2.04, 0.012)); M.box(st, (-0.028, y, 1.37), (0.028, y + 0.045, 1.99), 0.008); M.box(st, (-X, y, 1.955), (X, y + 0.05, 2.06), 0.008); both(lambda s: pane(M, [(s * 0.036, y + 0.018, 1.385), (s * (X - 0.085), y + 0.018, 1.385), (s * (X - 0.085), y + 0.018, 1.945), (s * 0.036, y + 0.018, 1.945)][::s], "glass_front"))
    patch(M, "route", (-0.80, y + 0.035, 1.40), (0.44, 0, 0), (0, 0, 0.14)); patch(M, "route2", (0.20, y + 0.035, 1.40), (0.38, 0, 0), (0, 0, 0.12)); patch(M, "smoke", (-0.80, y + 0.032, 1.86), (0.28, 0, 0), (0, 0, 0.066))
    if hi: both(lambda s: (M.tube("trim", [(s * 0.42, y - 0.004, 1.372), (s * 0.42 - 0.24, y + 0.002, 1.60)], 0.006, 5), M.tube("rubber", [(s * 0.42 - 0.34, y + 0.008, 1.50), (s * 0.42 - 0.13, y + 0.008, 1.68)], 0.006, 5)))
    # roof: pressed sheet with a rolled edge, longer in front, the name board standing on it
    def roof(low, e, drop, mat):
        ys = [1.38, 1.40, 1.50, 1.90, 3.2, 4.6, 5.9, 6.27, 6.31]; dz = [-0.075, -0.045, -0.018, 0, 0.006, 0.006, 0, -0.022, -0.06]; xs = np.array([-1, -0.985, -0.93, -0.75, -0.4, 0, 0.4, 0.75, 0.93, 0.985, 1]); zz = np.array([-0.085, -0.055, -0.028, -0.004, 0.016, 0.022, 0.016, -0.004, -0.028, -0.055, -0.085]); P = np.array([[(x * (X + 0.055 - e), y, 2.225 + min(a + max(z, 0), z) - drop) for x, z in zip(xs, zz)] for y, a in zip(ys, dz)]).reshape(-1, 3); T = grid_faces(len(ys), len(xs)); N = smooth_normals(P, T); N *= np.sign(N[:, 2].sum()) * (-1 if low else 1); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = np.where(((f * N[T[:, 0]]).sum(1) > 0)[:, None], T, T[:, ::-1]); M.add(mat, P, T, N)
    roof(0, 0.0, 0.0, "paint"); i = M.mark(); roof(1, 0.012, 0.022, "x"); flat_colour(M, "roof", i); both(lambda s: M.tube("chrome", [(s * (X + 0.052), 1.42, 2.135), (s * (X + 0.056), 6.28, 2.145)], 0.010, 5)); M.tube("chrome", [(-X - 0.03, 1.385, 2.145), (0, 1.37, 2.165), (X + 0.03, 1.385, 2.145)], 0.011, 5)
    patch(M, "visor", (-0.70, 1.485, 2.235), (1.40, 0, 0), (0, 0.02, 0.225), thick=0.03); gasket(M, [(-0.71, 1.485, 2.23), (0.71, 1.485, 2.23), (0.71, 1.505, 2.465), (-0.71, 1.505, 2.465)], 0.013, "chrome"); both(lambda s: (M.tube("chrome", [(s * 0.55, 1.53, 2.40), (s * 0.55, 1.80, 2.245)], 0.010, 5), lamp(M, (s * 0.82, 1.47, 2.275), 0.030, "lens_amber", deep=0.04), M.tube("chrome", [(s * 0.82, 1.50, 2.19), (s * 0.82, 1.50, 2.25)], 0.009, 5)))
    # sides: cab opening with a low door, long panel with its painting, posts, rolled blinds, the route above the openings
    def side(s):
        d = sorted((s * (X - 0.03), s * X)); wall("steel", s, X, 1.80, 1.98, 0.62, 1.36, 0.4, thick=0.03); box("paint", s, X - 0.032, X, 1.98, 2.60, 0.56, 0.92, 0.012); M.tube("chrome", [(s * X, 1.99, 0.925), (s * X, 2.59, 0.925)], 0.012, 6); wall("steel", s, X, 2.60, 2.70, 0.62, 1.32, 0.4, thick=0.03)
        wall("side", s, X, 2.70, 6.05, 0.66, 1.27, None, thick=0.022); box("paint", s, X - 0.012, X + 0.006, 2.62, 6.06, 1.268, 1.318, 0.008); M.tube("chrome", [(s * (X + 0.004), 2.62, 1.262), (s * (X + 0.004), 6.05, 1.262)], 0.008, 5); box(st, s, X - 0.03, X + 0.008, 2.60, 6.06, 0.615, 0.662, 0.01); M.tube("chrome", [(s * (X + 0.01), 2.62, 0.685), (s * (X + 0.01), 6.04, 0.685)], 0.007, 5)
        wall("band", s, X + 0.002, 2.62, 6.02, 1.995, 2.135, None, thick=0.02); wall("steel", s, X, 1.80, 2.62, 2.02, 2.14, 0.6, thick=0.02); Y = np.linspace(2.64, 6.03, 6)
        for yy in Y: box(st, s, X - 0.034, X + 0.003, yy - 0.024, yy + 0.024, 1.30, 2.02, 0.010)
        for a, b in zip(Y[:-1], Y[1:]): M.tube("tarp", [(s * (X - 0.035), a + 0.03, 1.968), (s * (X - 0.038), (a + b) / 2, 1.955), (s * (X - 0.035), b - 0.03, 1.968)], 0.036, 8); [M.tube("cloth_b", [(s * (X - 0.075), y_, 1.985), (s * (X - 0.02), y_, 1.913), (s * (X + 0.006), y_, 1.965)], 0.006, 4) for y_ in (a + 0.18, b - 0.18) if hi]; M.tube("chrome", [(s * (X - 0.012), a, 1.44), (s * (X - 0.012), b, 1.44)], 0.010, 6)
        # bench of pleated vinyl along the wall, bars to hold on to
        i0 = 2.72; tiles(M, "vinyl", *(((s * 0.86, i0, 1.04), (0, 3.28, 0), (-0.40, 0, 0.0)) if s > 0 else ((s * 0.86, 6.0, 1.04), (0, -3.28, 0), (0.40, 0, 0))), 0.41); tiles(M, "vinyl", *(((s * 0.46, 6.0, 0.93), (0, -3.28, 0)) if s > 0 else ((s * 0.46, i0, 0.93), (0, 3.28, 0))), (0, 0, 0.11), 0.41, part=(0, 0, 1, 0.25)); tiles(M, "vinyl", *(((s * 0.875, 6.0, 1.06), (0, -3.28, 0)) if s > 0 else ((s * 0.875, i0, 1.06), (0, 3.28, 0))), (s * 0.02, 0, 0.27), 0.41, part=(0, 0, 1, 0.6)); box("trim", s, 0.50, 0.86, i0, 6.0, 0.64, 0.93, 0)
        M.tube("chrome", [(s * 0.36, 2.72, 2.10), (s * 0.36, 2.76, 2.04), (s * 0.36, 5.96, 2.04), (s * 0.36, 6.0, 2.10)], 0.0125, 6)
        # corner of the back with its lamps, bars at the way in
        x0, x1 = 0.47, X; patch(M, "steel", (max(-s * 0, 0) + (x1 if s > 0 else -x0), 6.065, 0.62), (-(x1 - x0), 0, 0), (0, 0, 0.72), thick=0.03); box("paint", s, x0 + 0.02, X - 0.01, 6.062, 6.075, 1.268, 1.318, 0.005); [lamp(M, (s * x, 6.070, z), r, m, (0, 1, 0), 0.02) for x, z, r, m in ((0.80, 1.17, 0.052, "lens_red"), (0.63, 1.17, 0.052, "lens_amber"), (0.80, 1.02, 0.040, "lens_red"), (0.63, 1.02, 0.040, "lens_clear"))]
        box(st, s, X - 0.045, X, 6.03, 6.075, 1.30, 2.14, 0.012); box(st, s, x0 - 0.005, x0 + 0.03, 6.035, 6.07, 1.30, 2.03, 0.010); M.tube("chrome", [(s * 0.45, 6.07, 0.80), (s * 0.43, 6.13, 0.88), (s * 0.43, 6.13, 1.72), (s * 0.45, 6.07, 1.80)], 0.015, 8)
        patch(M, "flap", *(((s * 0.90, ra + 0.475, 0.14), (-0.30, 0, 0)) if s > 0 else ((s * 0.60, ra + 0.475, 0.14), (-0.30, 0, 0))), (0, 0, 0.42), thick=0.008, edge="rubber"); a = np.linspace(-1.2, 1.2, 9); ring = np.stack([0 * a, ra + 0.45 * np.sin(a), 0.37 + 0.45 * np.cos(a)], 1); M.loft("under", [ring + (s * 0.58, 0, 0), ring + (s * 0.90, 0, 0)], caps=False, closed=False)
        # mirrors on a bent bar
        M.tube("chrome", [(s * 0.92, 1.80, 1.30), (s * 1.10, 1.62, 1.36), (s * 1.12, 1.60, 1.90), (s * 0.93, 1.79, 1.96)], 0.010, 6); box("trim", s, 1.03, 1.21, 1.575, 1.605, 1.50, 1.80, 0.014); box("chrome", s, 1.045, 1.195, 1.606, 1.608, 1.515, 1.785, 0)
    both(side)
    patch(M, "rear", (0.47, 6.072, 2.02), (-0.94, 0, 0), (0, 0, 0.12), thick=0.02); M.tube("chrome", [(-X, 6.31, 2.145), (X, 6.31, 2.145)], 0.010, 5); V.mc_plate(M, (0.70, 6.082, 0.80), 0, w=0.39, h=0.14)
    tiles(M, "checker", (-0.50, 6.07, 0.40), (1.0, 0, 0), (0, 0.27, 0), 0.25, thick=0.035); M.tube("chrome", [(-0.50, 6.345, 0.385), (0.50, 6.345, 0.385)], 0.014, 8); both(lambda s: M.box("black_steel", (s * 0.44 - 0.02, 5.98, 0.36), (s * 0.44 + 0.02, 6.09, 0.62)))
    # floor, driver's place, chassis
    tiles(M, "checker", (-0.50, 1.82, 0.645), (1.0, 0, 0), (0, 4.23, 0), 0.42); M.box("under", (-X + 0.03, 1.79, 0.57), (X - 0.03, 6.05, 0.64)); both(lambda s: M.box("trim", (s * 0.70 - 0.21, 1.82, 0.62), (s * 0.70 + 0.21, 2.64, 0.655)))
    both(lambda s: (M.box("trim", (s * 0.44 - 0.27, 2.10, 0.66), (s * 0.44 + 0.27, 2.52, 0.90)), tiles(M, "vinyl", (s * 0.44 - 0.27, 2.06, 0.985), (0.54, 0, 0), (0, 0.44, 0.0), 0.27, thick=0.085, edge="trim"), tiles(M, "vinyl", (s * 0.44 - 0.27, 2.485, 1.00), (0.54, 0, 0), (0, 0.07, 0.48), 0.27, thick=0.06, edge="trim"))); M.box("dash", (-0.88, 1.82, 1.10), (0.88, 2.00, 1.355), 0.03); patch(M, "coins", (0.21, 1.86, 1.86), (-0.42, 0, 0), (0, 0, 0.09))
    a = np.linspace(0, TAU, 21); M.tube("trim", np.stack([0.42 + 0.20 * np.cos(a), 2.05 + 0.10 * np.sin(a), 1.32 - 0.17 * np.sin(a)], 1), 0.013, 6, caps=False); M.tube("trim", [(0.42, 1.95, 1.22), (0.42, 2.05, 1.32)], 0.018, 6); M.tube("trim", [(0.23, 2.05, 1.325), (0.61, 2.05, 1.325)], 0.010, 5); M.tube("chrome", [(0.06, 1.98, 0.66), (0.04, 2.06, 1.02)], 0.009, 6); M.lathe("red_plastic", [(0, 0.03), (0.022, 0.02), (0.026, 0.0), (0, -0.02)], (0.04, 2.06, 1.03), (0, 0, 1), 10)
    both(lambda s: (M.box("black_steel", (s * 0.36 - 0.03, 0.16, 0.44), (s * 0.36 + 0.03, 6.02, 0.57)), [(M.tube("black_steel", [(0, a_, 0.37), (s * 0.64, a_, 0.37)], 0.045, 8), M.tube("black_steel", [(s * 0.50, a_ - 0.50, 0.44), (s * 0.50, a_, 0.33), (s * 0.50, a_ + 0.50, 0.44)], 0.026, 5)) for a_ in (fa, ra)])); M.lathe("black_steel", [(0, 0.12), (0.10, 0.09), (0.14, 0.0), (0.10, -0.09), (0, -0.12)], (0, ra, 0.37), (0, 1, 0), 14); M.tube("exhaust", [(-0.42, 2.2, 0.38), (-0.42, 5.4, 0.38), (-0.50, 6.12, 0.36)], 0.028, 8); M.tube("alu_box", [(0.60, 2.75, 0.47), (0.60, 3.45, 0.47)], 0.14, 14)
    # people: driver, and five on the benches
    person(M, (0.42, 2.30, 0.99), 0.0, "cloth_b", (0.15, -0.28, 0.33), number=1)
    for k, (yy, sx, c, w) in enumerate(((3.05, 1, "cloth_a", 0), (3.62, 1, "cloth_c", 1), (4.85, 1, "cloth_d", 0), (3.30, -1, "cloth_a", 1), (4.40, -1, "cloth_b", 0))): person(M, (sx * 0.63, yy, 1.045), -sx * math.pi / 2, c, woman=bool(w), number=k + 2)
    M.length = L; W = V.wheel(0.74, 0.20, 15, "steel", "steelplate", 6); M.wheels = [(W, s, a_, 0.74, 0.366) for a_ in (fa, ra) for s in (1, -1)]; return M


# ------------------------------------------------------------------ the neighbourhood taxi
def tricycle():
    M = Model(); hi = not LIGHT[0]; x0, x1 = -0.94, 0.14; blue = lambda f: (lambda i: (f(), flat_colour(M, "blue", i)))(M.mark()); w = x1 - x0; st = "steelplate"
    b = V.underbone(dict(paint="gloss", stripe="red_plastic", rim="chrome", lean=0, steer=0, dark=True))
    for p in b.parts: p[0] = "gloss" if p[0] == "paint" else p[0]
    b.parts = [p for p in b.parts if not (p[0] == "black_steel" and p[1][:, 2].min() < 0.06)]      # the stand is up
    M.bike = b; M.at = (0.52, 0.25, 0)

    def across(prof, mat, xs=None, sign=1):      # a sheet bent along a line in the plane of travel, its ends turned back like a pressed nose
        xs = np.array([x0, x0 + 0.015, x0 + 0.06, x0 + 0.16, (x0 + x1) / 2, x1 - 0.16, x1 - 0.06, x1 - 0.015, x1]) if xs is None else xs; back = np.array([0.10, 0.055, 0.018, 0.0, -0.008, 0.0, 0.018, 0.055, 0.10]); P = np.array([[(x, y + d, z) for x, d in zip(xs, back)] for y, z in prof]).reshape(-1, 3); T = grid_faces(len(prof), len(xs)); N = smooth_normals(P, T); N *= -np.sign(N[:, 1].sum()); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = np.where(((f * N[T[:, 0]]).sum(1) > 0)[:, None], T, T[:, ::-1]); M.add(mat, P, T, N); M.add("trim", P - N * 0.008, T[:, ::-1], -N)
    nose = [(0.66, 0.30), (0.56, 0.34), (0.495, 0.44), (0.475, 0.58), (0.485, 0.72), (0.52, 0.85), (0.555, 0.93)]; blue(lambda: across(nose, "x"))
    for p in M.parts:
        if p[0] == "town" and abs(p[3][:, 1].mean()) > 0.3 and p[3][:, 1].mean() > 0: p[0] = "trim"; p[4] = 0 * p[4]
    # windscreen: one pane in rubber within a painted frame, bars at its sides
    s0, s1 = np.array((0, 0.572, 0.965)), np.array((0, 0.700, 1.500)); q = [np.array((x, 0, 0)) + s for x, s in ((x0 + 0.11, s0), (x1 - 0.11, s0), (x1 - 0.13, s1), (x0 + 0.13, s1))]; pane(M, q, "glass_front")
    blue(lambda: ([M.tube("x", [np.array((x, 0.03, 0)) + s0 - (0, 0, 0.04), np.array((x * 0.985, 0.04, 0)) + s1 + (0, 0.02, 0.09)], 0.026, 8, squash=(1.3, 0.8)) for x in (x0 + 0.055, x1 - 0.055)], M.box("x", (x0 + 0.05, 0.700, 1.495), (x1 - 0.05, 0.735, 1.60), 0.008), M.tube("x", [(x0 + 0.05, 0.585, 0.942), (x1 - 0.05, 0.585, 0.942)], 0.018, 6)))
    patch(M, "number", (x0 + 0.16, 0.6985, 1.425), (0.22, 0, 0), (0, 0.022, 0.092)); M.tube("trim", [(x0 + 0.62, 0.575, 0.96), (x0 + 0.42, 0.622, 1.20)], 0.006, 5) if hi else None
    # side with the door opening, side towards the rider, back with a window
    zs, ze = 0.36, 0.90
    def flank(x, s):
        o = lambda y: ((x, y, zs)) ; patch(M, "blueside", *(((x, 1.42, zs), (0, 0.62, 0)) if s > 0 else ((x, 2.04, zs), (0, -0.62, 0))), (0, 0, ze - zs), thick=0.012, edge="trim"); blue(lambda: (M.box("x", (min(x, x - s * 0.014), 0.60, zs - 0.04), (max(x, x - s * 0.014), 0.78, 0.92), 0.005), M.box("x", (min(x, x - s * 0.02), 0.62, 0.30), (max(x, x - s * 0.02), 2.04, zs + 0.01), 0.006), M.box("x", (min(x, x - s * 0.014), 1.42, 1.50), (max(x, x - s * 0.014), 2.06, 1.62), 0.004)))
        for y, z in ((0.80, 0.33), (1.42, 0.40), (2.035, 0.40)): blue(lambda: M.tube("x", [(x - s * 0.008, y, z), (x - s * 0.008, y + (0.0 if y > 1 else 0.03), 1.62)], 0.0165, 7))
        M.tube("chrome", [(x + s * 0.012, 1.40, 0.905), (x + s * 0.012, 2.04, 0.905)], 0.011, 6); M.tube("chrome", [(x, 0.82, 0.98), (x + s * 0.02, 1.10, 0.94), (x, 1.40, 0.98)], 0.010, 6); pane(M, [(x, 1.47, 0.96), (x, 1.99, 0.96), (x, 1.99, 1.46), (x, 1.47, 1.46)][::1 if s > 0 else -1], "glass_side")
    flank(x0, -1); flank(x1, 1)
    blue(lambda: (M.box("x", (x0, 2.03, 0.30), (x1, 2.046, 0.96), 0.006), M.box("x", (x0, 2.03, 1.42), (x1, 2.046, 1.62), 0.006), M.box("x", (x0, 2.03, 0.96), (x0 + 0.13, 2.046, 1.42)), M.box("x", (x1 - 0.13, 2.03, 0.96), (x1, 2.046, 1.42)))); pane(M, [(x1 - 0.14, 2.044, 0.97), (x0 + 0.14, 2.044, 0.97), (x0 + 0.14, 2.044, 1.41), (x1 - 0.14, 2.044, 1.41)], "glass_side"); patch(M, "toda", (x1 - 0.30, 2.0485, 0.62), (-0.48, 0, 0), (0, 0, 0.20)); patch(M, "hazard", (x1 - 0.06, 2.048, 0.33), (-w + 0.12, 0, 0), (0, 0, 0.06))
    [lamp(M, (x, 2.048, 0.50), 0.036, "lens_red", (0, 1, 0), 0.02) for x in (x0 + 0.12, x1 - 0.12)]; V.mc_plate(M, (x0 + 0.54, 2.052, 0.52), 0)
    # floor and bench, small seat facing back
    tiles(M, "checker", (x0 + 0.02, 0.58, 0.345), (w - 0.04, 0, 0), (0, 1.44, 0), 0.36); M.box("under", (x0 + 0.02, 0.60, 0.30), (x1 - 0.02, 2.03, 0.338)); tiles(M, "vinyl", (x0 + 0.03, 1.50, 0.72), (w - 0.06, 0, 0), (0, 0.44, 0), 0.34, thick=0.11, edge="trim"); tiles(M, "vinyl", (x0 + 0.03, 1.925, 0.74), (w - 0.06, 0, 0), (0, 0.07, 0.50), 0.34, thick=0.05, edge="trim"); M.box("trim", (x0 + 0.03, 1.56, 0.35), (x1 - 0.03, 1.92, 0.61)); tiles(M, "vinyl", (x0 + 0.20, 0.66, 0.60), (w - 0.40, 0, 0), (0, 0.20, 0), 0.34, thick=0.05, edge="trim")
    # one roof over both, pressed with ribs, light inside
    def roof(e, drop, mat, low):
        xs = np.array([-1.02, -1.0, -0.94, -0.7, -0.35, 0.0, 0.35, 0.70, 0.86, 0.90, 0.91]); zz = np.array([-0.075, -0.035, -0.008, 0.016, 0.028, 0.03, 0.022, 0.004, -0.018, -0.04, -0.07]); ys = [0.42, 0.44, 0.52, 0.85, 1.3, 1.75, 2.12, 2.20, 2.22]; dz = [-0.10, -0.065, -0.035, 0.0, 0.012, 0.0, -0.028, -0.05, -0.085]; P = np.array([[(x * (1 - e) , y + e * (1.3 - y), 1.69 + min(a + max(z, 0), z) - drop) for x, z in zip(xs, zz)] for y, a in zip(ys, dz)]).reshape(-1, 3); T = grid_faces(len(ys), len(xs)); N = smooth_normals(P, T); N *= np.sign(N[:, 2].sum()) * (-1 if low else 1); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = np.where(((f * N[T[:, 0]]).sum(1) > 0)[:, None], T, T[:, ::-1]); M.add(mat, P, T, N)
    blue(lambda: roof(0, 0, "x", 0)); i = M.mark(); roof(0.01, 0.018, "x", 1); flat_colour(M, "roof", i); M.tube("chrome", [(-1.02, 0.44, 1.575), (-0.35, 0.405, 1.63), (0.35, 0.405, 1.62), (0.91, 0.44, 1.575)], 0.009, 5)
    blue(lambda: (M.tube("x", [(0.86, 0.62, 1.02), (0.86, 0.60, 1.62)], 0.013, 6), M.tube("x", [(0.80, 2.06, 0.62), (0.84, 2.10, 1.60)], 0.013, 6), M.tube("x", [(0.80, 2.06, 0.62), (0.55, 2.05, 0.60), (x1, 2.03, 0.60)], 0.013, 6), M.tube("x", [(0.86, 0.62, 1.02), (0.70, 0.60, 0.99)], 0.011, 6)))
    # lamps on the nose, bumper of bent tube, frame below, guard over the side wheel
    [lamp(M, (x, 0.452, 0.60), 0.058, "lens_clear", deep=0.05) for x in (x0 + 0.24, x1 - 0.24)]; [lamp(M, (x, 0.488, 0.765), 0.026, "lens_amber", deep=0.03) for x in (x0 + 0.14, x1 - 0.14)]; patch(M, "toda", (x0 + 0.40, 0.458, 0.50), (0.28, 0, 0), (0, 0.0, 0.14), thick=0.006)
    M.tube("chrome", [(x0 + 0.02, 0.62, 0.42), (x0 + 0.05, 0.44, 0.42), (x0 + 0.16, 0.405, 0.42), (x1 - 0.16, 0.405, 0.42), (x1 - 0.05, 0.44, 0.42), (x1 - 0.02, 0.62, 0.42)], 0.016, 8); [M.tube("chrome", [(x, 0.41, 0.42), (x, 0.44, 0.34)], 0.012, 6) for x in (x0 + 0.3, x1 - 0.3)]
    M.tube("black_steel", [(x0 + 0.02, 0.64, 0.28), (x1, 0.64, 0.28), (0.47, 0.98, 0.34)], 0.019, 7); M.tube("black_steel", [(x0 + 0.02, 1.98, 0.28), (x1, 1.98, 0.28), (0.46, 1.80, 0.36)], 0.019, 7); [M.tube("black_steel", [(x, 0.62, 0.28), (x, 2.0, 0.28)], 0.019, 7) for x in (x0 + 0.06, x1 - 0.06)]; M.tube("black_steel", [(x0 + 0.05, 1.62, 0.235), (-1.02, 1.62, 0.235)], 0.016, 6); M.tube("chrome", [(0.16, 1.45, 0.92), (0.40, 1.36, 0.72)], 0.012, 6)
    i = M.mark(); V.mudguard(M, "x", 1.62, 0.235, 0.268, 0.080, -88, 88); G = M.parts[i:]; G[0][0] = "town"; G[0][4] = np.tile(uv_of("blue", 0.5, 0.5), (len(G[0][1]), 1)); M.move(i, None, (-1.03, 0, 0))
    person(M, (0.52, 1.42, 0.80), 0.0, "cloth_c", (0.28, -0.46, 0.235), 0.05, ride=True, number=3); person(M, (-0.62, 1.70, 0.735), 0.0, "cloth_a", woman=True, number=6); person(M, (-0.20, 1.70, 0.735), 0.0, "cloth_d", number=5)
    M.length = 2.3; return M


def tricycle_wheels():
    """The three wheels as (model with the hub at the origin, hub)."""
    out = []
    for y, z, w, x, style, drum in ((0.310, 0.282, 0.072, 0.52, "wire", True), (1.555, 0.284, 0.084, 0.52, "wire", True)): W = Model(); V.bike_wheel(W, 0, 0, z, w, 0.222, "chrome", "wire" if not LIGHT[0] else "five", drum=drum); out.append((W, (x, y + 0.25, z)))
    W = Model(); V.bike_wheel(W, 0, 0, 0.235, 0.090, 0.150, "white_metal", "six"); out.append((W, (-1.03, 1.62, 0.235))); return out


# ------------------------------------------------------------------ bus
def bus():
    """The city bus of vehicles.bus() with one closed skin, seats, a driver, lamps with depth and lettering."""
    L, X, H, fa, ra, R = 10.6, 1.245, 3.16, 2.35, 7.65, 0.50; full = V.bus()
    w = V.Wall([(0, 0), (0.75, 0.0), (1.05, 0.05), (1.215, 0.20), (X, 0.55), (X, 2.2), (X, 8.4), (X, 10.2), (1.19, 10.48), (0.95, 10.59), (0.5, L), (0, L)], BUS_LEAN, 3.6); F = lambda P: smax(smax(w(np.abs(P[:, 0]), P[:, 1], P[:, 2]), P[:, 2] - H + 0.09 * (P[:, 0] / X) ** 2, 0.16), 0.33 - P[:, 2], 0.03); P, T = V.net(F, (-1.33, -0.1, 0.2), (1.33, L + 0.1, H + 0.1), 0.085); P = V.settle(F, P, 3)
    side = lambda q, r=0.05: (lambda V_, q=V.soft(q, r): np.maximum(V.sd_poly(V_[:, 1:], q), 0.7 - np.abs(V_[:, 0]))); end = lambda q, y, f, r=0.05: (lambda V_, q=V.soft(q, r): np.maximum(V.sd_poly(np.stack([np.abs(V_[:, 0]), V_[:, 2]], 1), q), (1 if f else -1) * (V_[:, 1] - y))); jobs = []; job = lambda m, f, fine=0.05, old=0: (jobs.append((m, f, fine, old)), len(jobs))[1]; ws = [(-1, 1.30), (0.95, 1.30), (1.13, 1.33), (1.10, 2.62, 0.12), (-1, 2.70)]
    job("glass_front", lambda V_, f=end(ws, 0.6, True): f(V_) + 0.05); job("gloss", end(ws, 0.6, True)); job("hole", end([(-1, 2.74), (0.80, 2.73, 0.03), (0.78, 2.93, 0.03), (-1, 2.95)], 0.8, True)); rw = [(-1, 1.55), (0.85, 1.55), (1.02, 1.58), (0.98, 2.55, 0.1), (-1, 2.58)]; job("glass_side", lambda V_, f=end(rw, L - 0.6, False): f(V_) + 0.04); job("gloss", end(rw, L - 0.6, False))
    for y in [0.72] + [1.95 + i * 1.345 for i in range(6)]: job("glass_side", side([(y + 0.035, 1.37), (y + 0.035, 2.55), (y + 1.285, 2.55), (y + 1.285, 1.37)], 0.06))
    job("gloss", side([(0.42, 1.42, 0.1), (0.62, 2.62, 0.1), (10.05, 2.62, 0.12), (10.12, 1.30, 0.1), (2.0, 1.30, 0.1)])); hl = end([(0.70, 0.66), (1.08, 0.66, 0.06), (1.165, 0.90, 0.06), (0.72, 0.87)], 0.5, True, 0.03); job("lens_clear", hl, 0.03); rl = end([(0.98, 0.70), (1.14, 0.70), (1.14, 1.12), (0.98, 1.12)], L - 0.4, False, 0.03); k = job("lens_red", rl, 0.03); job("lens_amber", lambda V_: np.maximum(rl(V_), 0.98 - V_[:, 2]), 9, k)
    job("trim", end([(-1, 0.50), (0.62, 0.50), (0.62, 0.72), (-1, 0.72)], 0.5, True, 0.03)); job("trim", end([(-1, 0.62), (0.80, 0.62), (0.80, 1.20), (-1, 1.20)], L - 0.5, False, 0.03)); job("paint2", lambda V_: np.maximum(np.abs(V_[:, 2] - 0.86) - 0.07, 0.2 - V_[:, 1]))
    arch = lambda V_: np.minimum(np.hypot(V_[:, 1] - fa, V_[:, 2] - 0.48), np.hypot(V_[:, 1] - ra, V_[:, 2] - 0.48)) - R - 0.07
    P, T = V.refine(P, T, arch, 0.05); P = V.settle(F, P, 1); P, T = V.clip(P, T, -np.maximum(arch(P), 0.7 - np.abs(P[:, 0]))); P, T = V.clip(P, T, 0.345 - P[:, 2]); P, T = V.weld(P, T); tag = np.zeros(len(T), int); mats = ["paint"]
    for m, f, fine, old in jobs: mats.append(m); P, T, tag = C.divide(P, T, tag, f, len(mats) - 1, old)
    keep = np.isin(tag, [i for i, m in enumerate(mats) if m != "hole"]); same = [mats.index(m) for m in mats]; k, T, tag = V.thin(P, T[keep], np.array(same)[tag[keep]], 4200, 1.0, 40); P = P[k]
    # holes of a few corners that thinning left; the wide openings stay
    after = dict(V.rims(T).tolist())
    while after:
        a = next(iter(after)); ring = [a]
        while ring[-1] in after and len(ring) < 400:
            b = after.pop(ring[-1])
            if b == a: break
            ring.append(b)
        if 2 < len(ring) < 9: T = np.vstack([T, [(ring[0], ring[j + 1], ring[j]) for j in range(1, len(ring) - 1)]]); tag = np.r_[tag, np.zeros(len(ring) - 2, int)]
    N, G = unit(V.grad(F, P, 0.004)), smooth_normals(P, T); N = np.where((N * G).sum(1)[:, None] < 0.8, G, N); M = Model()
    for i in np.unique(tag): u, q = np.unique(T[tag == i], return_inverse=True); M.parts.append([mats[i], P[u], q.reshape(-1, 3), N[u], np.zeros((len(u), 2))])
    on = lambda x, z, y=-1.0, d=1: V.Shell.on(full, (x, y, z), (0, d, 0))
    # lamps: reflectors behind the lens
    for s in (1, -1):
        for x in (0.80, 0.985): p, n = on(s * x, 0.765); [M.lathe("reflector", [(0.0, -0.075), (0.045, -0.05), (0.066, -0.012)], p, n, 16), M.lathe("chrome", [(0.066, -0.014), (0.074, -0.010), (0.076, -0.03)], p, n, 16)]
        q = [on(s * x, z)[0] + (0, 0.07, 0) for x, z in ((0.70, 0.66), (1.08, 0.66), (1.13, 0.90), (0.72, 0.87))]; M.flat("bowl", [q[::s]]); lamp(M, (s * 0.52, 0.035, 0.61), 0.045, "lens_clear", deep=0.04)
    # display behind its own pane, letters on the sides and the back
    M.box("trim", (-0.82, 0.38, 2.72), (0.82, 0.41, 2.96)); q = [on(x, z)[0] for x, z in ((-0.79, 2.745), (0.79, 2.745), (0.79, 2.94), (-0.79, 2.94))]; c = [p + (0, 0.02, 0) for p in q]; M.add("town", c, [(0, 1, 2), (0, 2, 3)], np.tile((0, -1.0, 0), (4, 1)), uv_of("led", [0, 1, 1, 0], [0, 0, 1, 1])); gasket(M, q, 0.012)
    for s in (1, -1): o, a = ((s * (X + 0.004), 3.55, 1.02), (0, 2.6, 0)) if s > 0 else ((s * (X + 0.004), 6.15, 1.02), (0, -2.6, 0)); patch(M, "city", o, a, (0, 0, 0.20))
    patch(M, "keep", (0.55, L + 0.006, 1.30), (-1.1, 0, 0), (0, 0, 0.16)); V.mc_plate(M, (0, -0.016, 0.60), 0, w=0.39, h=0.14, front=True); V.mc_plate(M, (0, L + 0.012, 0.82), 0, w=0.39, h=0.14)
    # doors on the kerb side: their joints and rubbers
    for y in (0.62, 1.12, 1.62): z = np.linspace(0.42, 2.60, 6); p = [V.Shell.on(full, (-2.0, y, q), (1, 0, 0))[0] + (-0.003, 0, 0) for q in z]; M.tube("rubber", p, 0.010, 5)
    # what vehicles.bus() has around and inside: air conditioner, mirrors, wipers, wheel arches, floor
    skip = ("paint", "paint2", "gloss", "glass_front", "glass_side", "glass_dark", "lens_clear", "lens_red", "reflector", "chrome", "seat", "cabin", "plate_car", "facet"); M.parts += C.fewer([p for p in full.parts if p[0] not in skip and not (p[0] == "trim" and p[1][:, 1].min() > L - 0.4) and not (p[0] == "trim" and np.ptp(p[1][:, 0]) > 1.0 and p[1][:, 2].max() < 1.3)], 1700, 6)
    for s in (1, -1): M.box("chrome", (s * 1.37 - 0.085, 0.0505, 1.80), (s * 1.37 + 0.085, 0.0515, 2.18))
    M.box("cabin", (-1.17, 0.35, 0.90), (1.17, L - 0.3, 0.94)); M.box("roof", (-1.10, 0.4, 2.86), (1.10, L - 0.4, 2.88)); i = len(M.parts) - 1; flat_colour(M, "roof", i)
    for y in np.arange(2.6, 9.6, 0.86):
        for x in (-0.76, 0.76):
            if y < 3.4 and x < 0: continue
            tiles(M, "vinyl", (x - 0.42, y - 0.20, 1.34), (0.84, 0, 0), (0, 0.42, 0), 0.42, thick=0.10, edge="trim"); tiles(M, "vinyl", (x - 0.42, y + 0.18, 1.36), (0.84, 0, 0), (0, 0.10, 0.62), 0.42, thick=0.06, edge="trim"); M.box("trim", (x - 0.38, y - 0.1, 0.94), (x + 0.38, y + 0.15, 1.24))
    for s in (1, -1): M.tube("chrome", [(s * 0.32, 1.9, 2.70), (s * 0.32, 9.6, 2.70)], 0.014, 6)
    M.box("trim", (0.42, 1.18, 0.94), (0.92, 1.60, 1.24)); tiles(M, "vinyl", (0.42, 1.14, 1.32), (0.50, 0, 0), (0, 0.46, 0), 0.25, thick=0.08, edge="trim"); tiles(M, "vinyl", (0.42, 1.60, 1.34), (0.50, 0, 0), (0, 0.10, 0.66), 0.25, thick=0.07, edge="trim"); person(M, (0.67, 1.42, 1.34), 0.0, "cloth_d", (0.17, -0.44, 0.24), number=1)
    for k, (x, y, c, wo) in enumerate(((0.92, 3.42, "cloth_a", 0), (0.62, 5.14, "cloth_c", 1), (-0.92, 4.28, "cloth_b", 1), (-0.90, 6.86, "cloth_a", 0), (0.92, 7.72, "cloth_b", 0))): person(M, (x, y + 0.02, 1.36), 0.0, c, woman=bool(wo), number=k + 3)
    M.wheels, M.length = full.wheels, L; return M


BUS_LEAN = [(("f", 0.0), [(0.2, 0.10), (0.34, 0.03), (0.50, 0.0), (0.95, 0.0), (1.20, 0.02), (1.7, 0.08), (2.4, 0.20), (2.9, 0.33), (3.3, 0.5)]), (("f", 0.9), [(0.2, 0.10), (0.34, 0.03), (0.50, 0.0), (0.95, 0.0), (1.20, 0.02), (1.7, 0.08), (2.4, 0.20), (2.9, 0.33), (3.3, 0.5)]), (("s", 0.7), [(0.2, 0.05), (0.36, 0.01), (0.55, 0.0), (1.15, 0.0), (1.5, 0.012), (2.2, 0.06), (2.8, 0.13), (3.3, 0.22)]), (("s", 9.8), [(0.2, 0.05), (0.36, 0.01), (0.55, 0.0), (1.15, 0.0), (1.5, 0.012), (2.2, 0.06), (2.8, 0.13), (3.3, 0.22)]), (("r", 0.0), [(0.2, 0.08), (0.36, 0.02), (0.55, 0.0), (1.6, 0.0), (2.2, 0.03), (2.8, 0.10), (3.3, 0.2)])]


# ------------------------------------------------------------------ delivery truck
def truck():
    """The cab with a closed skin as the cars have it, on it the box of vehicles.truck() with its ribs, bolts and strips."""
    n = len(V.Car(V.CAB, 0.06).assemble().parts); full = V.truck(); V.CARS["cab"] = {**V.CAB, "headlamps": [{k: v for k, v in o.items() if k != "zones"} for o in V.CAB["headlamps"]]}
    try: M = C.car("cab")
    finally: del V.CARS["cab"]
    rest = full.parts[n:]; bars = [p for p in rest if p[0] == "alu_box"]; M.parts += C.fewer(bars, 1500, 6) + C.fewer([p for p in rest if p[0] != "alu_box"], 2000, 6); y1 = 6.20
    patch(M, "keep", (0.62, y1 + 0.004, 1.06), (-1.24, 0, 0), (0, 0, 0.13)); patch(M, "hazard", (1.0, y1 + 0.004, 0.905), (-2.0, 0, 0), (0, 0, 0.10)); [patch(M, "steel", *(((s * 1.0502, 1.95, 2.985), (0, 4.18, 0)) if s > 0 else ((s * 1.0502, 6.13, 2.985), (0, -4.18, 0))), (0, 0, 0.055), part=(0, 0.85, 1, 1)) for s in (1, -1)]
    person(M, (0.48, 1.10, 1.17), 0.0, "cloth_b", (0.16, -0.36, 0.30), number=1); M.wheels, M.length = full.wheels, y1; return M


# ------------------------------------------------------------------ poles along the avenue
def sack(M, p, h=0.62, r=0.21, yaw=0.0, seed=0):
    """Woven sack full of leaves and rubbish, its neck folded over, as on the kerbs of Central Avenue."""
    i = M.mark(); rnd = np.random.default_rng(seed); n = 16; t = np.linspace(0, TAU, n + 1); rows = []
    for z, q in ((0.0, 0.82), (0.05, 0.98), (0.2, 1.06), (0.42, 1.0), (0.62, 0.92), (0.78, 0.74), (0.90, 0.70), (1.0, 0.86)): b = 1 + 0.07 * np.sin(3 * t + rnd.random() * 6) + 0.05 * np.sin(5 * t + z * 9); rows.append(np.stack([r * q * b * np.cos(t) + 0.10 * z * r, r * 0.80 * q * b * np.sin(t), h * z + 0.03 * z * np.sin(2 * t + 1)], 1))
    P = np.array(rows).reshape(-1, 3); T = grid_faces(len(rows), n + 1); N = smooth_normals(P, T); N = N if (N * (P - (0, 0, h / 2))).sum() > 0 else -N; f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T if (f * N[T[:, 0]]).sum() > 0 else T[:, ::-1]; U, Z = np.tile(t / TAU, len(rows)), np.repeat(np.linspace(0, 1, len(rows)), n + 1); M.add("town", P, T, N, uv_of("sack", U, Z)); top = P[-(n + 1) :]; M.add("town", np.vstack([top, top.mean(0) - (0, 0, 0.06)]), [(j, j + 1, n + 1) for j in range(n)], np.tile((0, 0, 1.0), (n + 2, 1)), uv_of("sack", np.r_[t / TAU, 0.5], np.full(n + 2, 0.4))); M.move(i, turn("z", yaw), p)


def pole(variant):
    """A pole of b_street.py seen from the pavement: concrete with stains, number plate, pale foot, and beside one kind the sacks that wait for the truck."""
    import b_street
    h, r0, r1 = 11.5, 0.175, 0.105; full = b_street.FURNITURE["pole_line"][variant](); rest = [p for p in full.parts if p[0] != "st_concrete"]; M = Model(); M.parts = C.fewer([p for p in rest if p[0] == "st_cable"], 700, 4) + C.fewer([p for p in rest if p[0] != "st_cable"], 1500, 4); n = 18; t = np.linspace(0, TAU, n + 1); c, s = np.cos(t), np.sin(t); step = 1.55; z0 = -0.4
    while z0 < h:
        z1 = min(h, z0 + step); a, b = (r0 + (r1 - r0) * z / h for z in (z0, z1)); P = np.vstack([np.stack([a * c, a * s, 0 * t + z0], 1), np.stack([b * c, b * s, 0 * t + z1], 1)]); N = np.stack([np.r_[c, c], np.r_[s, s], np.zeros(2 * n + 2)], 1); T = grid_faces(2, n + 1); T = T if (np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]) * N[T[:, 0]]).sum() > 0 else T[:, ::-1]; M.add("town", P, T, N, uv_of("concrete", np.r_[t, t] / TAU, np.r_[0 * t, 0 * t + (z1 - z0) / step])); z0 = z1
    M.lathe("st_concrete", [(0, 0.03), (r1, 0.0)], (0, 0, h), (0, 0, 1), 12); a = np.linspace(-0.55, 0.55, 5); q = lambda z: np.stack([(r0 + 0.004 - 0.006 * z) * np.sin(a), -(r0 + 0.004 - 0.006 * z) * np.cos(a), 0 * a + z], 1); M.loft("st_paper", [q(3.02), q(3.24)], caps=False, closed=False)
    if variant == 1: sack(M, (0.50, -0.05, -0.01), 0.66, 0.22, 20, 1); sack(M, (0.20, -0.52, -0.01), 0.54, 0.20, 140, 2)
    return M


# ------------------------------------------------------------------ dust, meshes, file
def shade(M, me, kind):
    """Road dust in the colours of the points: brown towards the ground, more behind the wheels, a little on what faces up. Glass keeps its clearness."""
    a = me.color_attributes.get("tint") or me.color_attributes.new("tint", "FLOAT_COLOR", "POINT"); n = len(me.vertices); c = np.ones(n * 4, np.float32)
    if len(a.data): a.data.foreach_get("color", c)
    c = c.reshape(-1, 4); c = np.where(c.sum(1, keepdims=True) == 0, 1, c); P, N = np.vstack([p[1] for p in M.parts]), np.vstack([p[3] for p in M.parts]); mat = np.concatenate([np.full(len(p[1]), p[0]) for p in M.parts]); cloud = 0.5 + 0.5 * np.sin(P[:, 1] * 5.3 + P[:, 0] * 2.1) * np.sin(P[:, 1] * 2.2 + P[:, 2] * 7.0 + 1.0)
    g = np.clip((0.98 - P[:, 2]) / 0.72, 0, 1) ** 1.2 * (0.55 + 0.55 * cloud) + np.clip(N[:, 2] - 0.7, 0, 1) * 0.35 * (P[:, 2] > 1.2); g = np.where(np.char.startswith(mat, "glass") | np.isin(mat, ("lens_clear", "lens_red", "lens_amber", "plate_car", "plate_bike", "under", "tyre", "tread", "cabin")), 0, g)[:, None]
    c[:, :3] *= 1 - g + g * np.array((0.66, 0.57, 0.46)); a.data.foreach_set("color", c.astype(np.float32).ravel()); me.color_attributes.active_color = a


def plain_surfaces():
    """Materials that only carry the names. The files of the page have the real ones, see blender/graft_town.mjs."""
    def make(name):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name); return m
    V.web_surface = make


def light(build):
    was, LIGHT[0] = LIGHT[0], True
    try: return build()
    finally: LIGHT[0] = was


def slim(M, target):
    """Thins the rounded parts and leaves the sheets with pictures as they are."""
    a, b = [p for p in M.parts if p[0] == "town" and len(p[2]) < 40], [p for p in M.parts if not (p[0] == "town" and len(p[2]) < 40)]; out = Model(); out.length = M.length; out.parts = a + C.fewer(b, max(200, target - sum(len(p[2]) for p in a)), 3); return out


def main(folder):
    import json
    import b_street, tableware, traffic      # their colours belong to the list that vehicles.web_cell() counts through
    os.makedirs(folder, exist_ok=True); pictures(folder); bpy.ops.wm.read_factory_settings(use_empty=True); plain_surfaces(); b_street.web("cone"); S = traffic.shapes(); objs = []; only = os.environ.get("ONLY", "jeepney,tricycle,truck,bus,poles").split(",")

    def put(parent, name, M, mid=0.0, kind="", clear=False, paint="any"):
        if not M.parts: return
        me = V.web_mesh(f"{name}_{parent.name}", M, kind, paint, (0, mid, 0), sum(map(ord, parent.name)), clear); shade(M, me, kind); o = bpy.data.objects.new(f"{name}_{parent.name}", me); o.parent = parent; bpy.context.scene.collection.objects.link(o); objs.append(o); print(parent.name, name, M.tris(), flush=True)

    def node(name): e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); objs.append(e); return e

    def hub(W, at, mid): W = copy.deepcopy(W); W.move(0, None, (at[0], at[1] - mid, at[2])); return W

    if "jeepney" in only:
        e = node("drive_jeepney"); M = jeepney(); mid = M.length / 2; put(e, "close_body", M, mid, "jeepney", True); put(e, "close_wheel0", C.close_wheel(M.wheels[0][0], 0.74, 0.20, 15), 0, "jeepney"); Q = light(jeepney); body = slim(Q, 4300); put(e, "body", body, mid, "jeepney"); put(e, "far_body", slim(light(jeepney), 760), mid, "jeepney"); put(e, "wheel0", light(lambda: V.light_wheel(0.74, 0.20, 15, "white_metal")), 0, "jeepney")
        [put(e, f"glow_{k}", m, mid, "jeepney") for k, m in traffic.lamps(M, M.length).items()]
    if "tricycle" in only:
        e = node("drive_tricycle"); mid = 1.20; at = ((0.310, 0.282), (1.555, 0.284))
        def whole(target, close):
            M = tricycle(); b, _ = traffic.split(M.bike, at, (0.283, 0.286)); q = Model(); q.parts = C.fewer(b.parts, target, 6 if close else 3); M.merge(q, None, M.at); return M
        M = whole(4300, True); put(e, "close_body", M, mid, "tricycle", True); Q = light(lambda: whole(900, False)); put(e, "body", slim(Q, 3300), mid, "tricycle"); put(e, "far_body", slim(light(lambda: whole(260, False)), 720), mid, "tricycle")
        for j, (W, p) in enumerate(tricycle_wheels()): q = Model(); q.parts = C.fewer(W.parts, 900, 6); put(e, f"close_wheel{j}", hub(q, p, mid), 0, "tricycle")
        for j, (W, p) in enumerate(light(tricycle_wheels)): q = Model(); q.parts = C.fewer(W.parts, 190, 3); put(e, f"wheel{j}", hub(q, p, mid), 0, "tricycle")
        [put(e, f"glow_{k}", m, mid, "tricycle") for k, m in traffic.lamps(M, 2.3).items()]
    for kind, build, tyre, tones in (("truck", truck, (0.775, 0.205, 16), ("white",)), ("bus", bus, (0.98, 0.28, 22.5), ("white", "lightblue"))):
        if kind not in only: continue
        C.skin.__defaults__ = (4400,); C.BUDGET.update(trim=1300, lamp=1500, rest=1100, inside=1100, paint=500); M = build(); mid = M.length / 2; W = C.close_wheel(M.wheels[0][0], *tyre); inner = M.wheels[4:]
        for w, s, a, track, r in inner: i = M.mark(); q = Model(); q.lathe("tyre", [(0.20, 0.10), (0.33, 0.105), (0.375, 0.09), (0.3835, 0.06), (0.3835, -0.06), (0.375, -0.09)], axis=(1, 0, 0), seg=26); M.merge(q); M.move(i, None, (s * track, a, r))
        if kind == "truck": e = node("drive_truck"); put(e, "close_body", M, mid, "truck", True); put(e, "close_wheel0", W, 0, "truck")
        for w, s, a, track, r in M.wheels[:4]: i = M.mark(); M.merge(W); M.move(i, turn("x", 40 * a) if s > 0 else turn("z", 180) @ turn("x", 40 * a), (s * track, a, r))
        for tone in tones: e = node(f"{kind}_{tone}"); put(e, "close", M, mid, kind, True, tone)
    if "poles" in only:
        for i in range(3): e = node("pole_line" + (f"-{i}" if i else "")); put(e, "close", pole(i), 0.0, "pole")
    json.dump({k: V.PAINT[k] for k in ("white", "lightblue")}, open(os.path.join(folder, "town.json"), "w")); bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in objs]
    bpy.ops.export_scene.gltf(filepath=os.path.join(folder, "town.glb"), export_format="GLB", use_selection=True, export_yup=True, export_animations=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False)


if __name__ == "__main__": main(sys.argv[1])

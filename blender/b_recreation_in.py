"""Inside of the Central Recreation and Fitness Center: sports hall on the upper floor, reception, waiting corner, gym and bowling lanes below.

Seen in photographs (2019 to December 2026): the hall with its yellow and grey partition, darts, five windows on the south side, black stands,
steel walk under the roof, blue padding and banners at the far end, and the court; the reception desk under the coffered ceiling; the glazed
waiting corner beside the ring; ten lanes with triangle masks (numbered 1 to 10 in 2019), two slot windows behind the players.
How the rooms lie to each other is an estimate. Three things carry it: the two slot windows behind the lanes fit the north half of the front,
the five windows of the hall fit the seven bays of the long side beside the partition, and upper windows of the neighbours stand at eye level.

Frame: a runs in from the front (metres behind the plane X of the entrance wall), c south from the ridge, heights from the ground at the door.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import look
from b_sports import Court, clouds, jpg, maple
from kit import Face
from parts import col, picture

INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
for n, f, c, o in (
    ("ri_concrete", "castcrete", "#9d978b", dict(dirt=0.35, streak=0.25)), ("ri_panel", "concrete", "#8f8a80", dict(dirt=0.3)), ("ri_groove", "smooth", "#57534c", dict(dirt=0)), ("ri_yellow", "smooth", "#d8b04e", dict(dirt=0.12, streak=0)), ("ri_grey", "smooth", "#77787a", dict(dirt=0.12, streak=0)), ("ri_dark", "smooth", "#46484c", dict(dirt=0.15, streak=0)),
    ("ri_deck", "seam", "#34363a", dict(pitch=0.25, dirt=0.1)), ("ri_beam", "metal", "#24262b", dict(dirt=0.15)), ("ri_duct", "metal", "#b3b6b6", dict(dirt=0.25)), ("ri_wood", "wood", "#d3a76c", dict(keep=0.4, dirt=0.1)), ("ri_line", "plastic", "#efeee8", {}), ("ri_mat", "plastic", "#2b3140", dict(dirt=0.3)), ("ri_pad", "plastic", "#2c3364", dict(dirt=0.15)), ("ri_hoop_pad", "plastic", "#1f7a62", dict(dirt=0.15)),
    ("ri_blind", "smooth", "#b4aea1", dict(dirt=0.1, streak=0.05)), ("ri_black", "metal", "#1b1c1e", dict(dirt=0.15)), ("ri_bench", "plastic", "#23302e", dict(dirt=0.2)), ("ri_white", "plastic", "#ecebe6", dict(dirt=0.1)), ("ri_glass", "clear", "#8fa39a", {}), ("ri_frost", "plastic", "#93aeb4", dict(dirt=0.05)), ("ri_olive", "glass", "#4d5230", {}),
    ("ri_tile", "granite", "#4a4b50", dict(dirt=0.15, rough=(0.12, 0.35))), ("ri_joint", "plain", "#2c2d30", {}), ("ri_coffer", "smooth", "#e9e6dd", dict(dirt=0.12, streak=0)), ("ri_rib", "smooth", "#cfcbc1", dict(dirt=0.15, streak=0)), ("ri_steel", "steel", "#c3c5c6", dict(dirt=0.1)), ("ri_ply", "wood", "#d9b07a", dict(keep=0.35)), ("ri_top", "smooth", "#8d9198", dict(dirt=0.05, rough=(0.2, 0.4))),
    ("ri_rubber", "plastic", "#22302b", dict(dirt=0.3)), ("ri_carpet", "fabric", "#3b4149", {}), ("ri_leather", "plastic", "#3a1f1c", dict(dirt=0.1, rough=(0.3, 0.5))), ("ri_red", "plastic", "#b3202a", dict(dirt=0.05)), ("ri_blue", "plastic", "#2f62b4", {}), ("ri_banner", "fabric", "#9c2230", {}), ("ri_mint", "plastic", "#45b7a6", {}), ("ri_lane", "wood", "#e6cfa9", dict(keep=0.3, rough=(0.08, 0.2))), ("ri_gutter", "plastic", "#33373c", {}), ("ri_cap", "plastic", "#b9bdc2", {}),
    ("ri_leaf", "plastic", "#3f6a34", {}), ("ri_rope", "plastic", "#efeee6", {}), ("ri_canvas", "fabric", "#e4e0d2", {}), ("ri_skirt", "fabric", "#1d3a24", {}), ("ri_ball_a", "plastic", "#2a6f9e", dict(rough=(0.05, 0.15))), ("ri_ball_b", "plastic", "#7d2130", dict(rough=(0.05, 0.15))), ("ri_ball_c", "plastic", "#1a1a1d", dict(rough=(0.05, 0.15))), ("ri_plate", "plastic", "#d1a423", {}),
    # names that begin with utc_ keep their light by day on the page
    ("utc_rec_lamp", "light", "#fff8ea", dict(power=30.0)), ("utc_rec_soft", "light", "#fff4e2", dict(power=7.0)), ("utc_rec_sky", "light", "#eef4fb", dict(power=2.6)), ("utc_rec_slot", "light", "#f0f5f2", dict(power=2.0)), ("utc_rec_glow", "light", "#ffd9a0", dict(power=5.0)), ("utc_rec_red", "light", "#ff3020", dict(power=1.5)),
): look.define(n, f, c, **o)

DEEP, SIDE, F1 = 53.0, 17.1, 4.95                       # inner depth, half width between the long walls, floor of the hall
EAVE, RIDGE = 12.95, 16.45                              # underside of the roof sheets
SLAB, RIB = 4.72, 4.18                                  # top and foot of the coffers below the hall
BAY = [1.4 + 7.43 * i for i in range(8)]                # axes of the piers of the long sides, as outside
COURT = 34.85                                           # a of the centre spot, below the scoreboard
WELL = (8.2, 13.55, 14.05)                              # stair well: a from, a to, c from
PART = (7.2, 16.2, 12.65)                               # block with the glass doors in the hall: a from, a to, face
GYMW, GYM2, JOG = -2.62, 0.02, 7.43                     # wall between lanes and gym (c): beside the reception, and behind it from JOG on, where ten lanes need more room
LANES = (12.1, 30.4)                                    # foul line and end of the lanes (a)
WAIT = (8.6, 14.6, 7.3, 13.6)                           # waiting corner: a from, to, c from, to
UVS = {}


# ------------------------------------------------------------------ pictures
def font(s, w="Bold"): return ImageFont.truetype(INTER % w, max(8, int(s)))


def name_mark(d, x, y, w, ink, line=True):
    """CENTRAL / RECREATION / AND FITNESS CENTER as it stands on the partition, the steel plate and the wall at the lanes."""
    def fitted(t, wt, width): b = font(200, wt).getbbox(t); return font(200 * width / (b[2] - b[0]), wt)
    f = fitted("RECREATION", "SemiBold", w); h = f.getbbox("R")[3] - f.getbbox("R")[1]; g = fitted("CENTRAL", "SemiBold", w * 0.43); k = g.getbbox("C")[3] - g.getbbox("C")[1]
    put = lambda t, F, px, py: d.text((px - F.getbbox(t)[0], py - F.getbbox(t)[1]), t, ink, font=F)
    put("CENTRAL", g, x, y); y1 = y + k * 1.28; put("RECREATION", f, x, y1); y2 = y1 + h * 1.30; p = fitted("FITNESS CENTER", "MediumItalic", w * 0.80); q = fitted("AND", "MediumItalic", w * 0.135)
    put("AND", q, x, y2 + h * 0.18); put("FITNESS CENTER", p, x + w * 0.19, y2); b = p.getbbox("F"); y3 = y2 + (b[3] - b[1]) * 1.30
    if line: d.rectangle([x + w * 0.19, y3, x + w, y3 + max(2, h * 0.10)], fill=ink)


def partition(k=120):
    """Front of the block with the glass doors: grey with yellow diagonals and the name on its right half."""
    w, h = int(9.0 * k), int(3.55 * k); im = Image.new("RGB", (w, h), "#7c7d7f"); d = ImageDraw.Draw(im); y = "#dcb654"; S = lambda x: x * k
    for a, b in ((1.55, 3.35), (6.95, 8.05)): d.polygon([(S(a), 0), (S(b), 0), (S(b + 3.2), h), (S(a + 3.2), h)], fill=y)
    d.polygon([(S(3.7), 0), (S(3.82), 0), (S(7.02), h), (S(6.9), h)], fill="#5f6062"); name_mark(d, S(5.35), S(0.42), S(2.9), "#17181a"); return im


def low_wall(k=80):
    w, h = int(6.8 * k), int(3.3 * k); im = Image.new("RGB", (w, h), "#dcb654"); d = ImageDraw.Draw(im)
    for a, b in ((0.9, 1.7), (2.05, 2.2), (4.2, 4.9)): d.polygon([(a * k, 0), (b * k, 0), ((b - 3) * k, h), ((a - 3) * k, h)], fill="#77787a")
    return im


def banner_tall():
    im = Image.new("RGB", (250, 830), "#1d3f66"); d = ImageDraw.Draw(im); d.polygon([(0, 60), (250, 0), (250, 520), (0, 620)], fill="#e9eaea"); d.polygon([(0, 620), (250, 520), (250, 560), (0, 670)], fill="#2f7ea6")
    t = Image.new("RGB", (480, 190), "#e9eaea"); name_mark(ImageDraw.Draw(t), 10, 12, 455, "#1b2530", False); im.paste(t.rotate(-90, expand=True), (34, 66)); r = np.random.default_rng(3); q = Image.fromarray((r.random((21, 21)) > 0.5).astype(np.uint8) * 255).resize((110, 110), 0).convert("RGB"); d.rectangle([62, 682, 188, 808], fill="#fff"); im.paste(q, (70, 690)); return im


def banner_net():
    im = Image.new("RGB", (300, 720), "#2468ad"); d = ImageDraw.Draw(im); d.rectangle([0, 0, 300, 90], fill="#17467e"); d.text((150, 210), "NET25", "#f0c531", font=font(86, "Black"), anchor="mm")
    for i, t in enumerate(("LET'S", "NET", "TOGETHER")): d.text((150, 330 + 66 * i), t, "#ffffff", font=font(48, "Bold"), anchor="mm")
    for i, c in enumerate(("#58b8e8", "#f0c531", "#e2572b")): d.polygon([(0, 690 - 40 * (2 - i)), (300, 590 - 40 * (2 - i)), (300, 720), (0, 720)], fill=c)
    return im


def score():
    im = Image.new("RGB", (640, 360), "#121214"); d = ImageDraw.Draw(im); r = "#ff2f1c"; d.text((320, 66), "10:00", r, font=font(92), anchor="mm")
    for x, t in ((120, "0"), (320, "24"), (520, "0")): d.text((x, 190), t, r, font=font(80), anchor="mm")
    for x, t in ((120, "0"), (320, "1"), (520, "0")): d.text((x, 300), t, r, font=font(60), anchor="mm")
    return im


def dart():
    n = 420; im = Image.new("RGB", (n, n), "#f1f0ec"); d = ImageDraw.Draw(im); c = n / 2; R = lambda r, f: d.ellipse([c - r, c - r, c + r, c + r], fill=f); R(200, "#17181a")
    for r0, a, b in ((150, "#c43a2c", "#2c7a46"), (138, "#1c1c1c", "#e6d8b4"), (92, "#c43a2c", "#2c7a46"), (80, "#1c1c1c", "#e6d8b4")): [d.pieslice([c - r0, c - r0, c + r0, c + r0], 18 * i - 9, 18 * i + 9, fill=(a, b)[i % 2]) for i in range(20)]
    R(14, "#2c7a46"); R(7, "#c43a2c"); return im


def notice():
    im = Image.new("RGB", (240, 330), "#f3f4f0"); d = ImageDraw.Draw(im); d.rectangle([8, 90, 232, 322], fill="#1d7a4c"); d.text((120, 50), "NOTICE", "#1d7a4c", font=font(50, "Black"), anchor="mm")
    for i in range(6): d.rectangle([34 + 9 * (i % 2), 118 + 30 * i, 206 - 11 * (i % 3), 124 + 30 * i], fill="#e4efe6")          # small print, not readable in the pictures
    return im


def plate():
    r = np.random.default_rng(2); a = np.repeat(r.normal(0, 1, (420, 1)), 820, 1) * 5 + 168 + np.linspace(-14, 16, 820)[None] + r.normal(0, 2, (420, 820)); im = Image.fromarray(np.clip(np.stack([a, a + 1, a + 3], -1), 0, 255).astype(np.uint8)); name_mark(ImageDraw.Draw(im), 80, 60, 655, "#34373b"); return im


def name_wall(): im = Image.new("RGB", (900, 420), "#d9b665"); name_mark(ImageDraw.Draw(im), 40, 44, 800, "#1d1d1f"); return im


def masks():
    """Ten pin covers of the lanes: two rows of triangles, yellow and white in turn on grey and black, with the numbers (crfc2019_b.jpg)."""
    k = 118; h = 145; im = Image.new("RGB", (10 * k, h), "#3a3b3e"); d = ImageDraw.Draw(im); y, w, g, b = "#e6a81e", "#eceae4", "#6c6d70", "#2c2d30"; m = h // 2
    for i in range(10):
        x = i * k; odd = i % 2; a, c = (w, y) if odd else (y, w); d.rectangle([x, 0, x + k, m], fill=g if odd else b); d.rectangle([x, m, x + k, h], fill=b if odd else g)
        d.polygon([(x, 0), (x + k, 0), (x + k, m)] if not odd else [(x, 0), (x + k, 0), (x, m)], fill=a); d.polygon([(x, m), (x, h), (x + k, h)] if odd else [(x + k, m), (x + k, h), (x, h)], fill=c)
        d.line([(x, 0), (x, h)], fill="#17181a", width=4 if odd else 12); d.line([(x, m), (x + k, m)], fill="#17181a", width=2); d.text((x + k / 2, h - 25), str(i + 1), "#ffffff", font=font(38), anchor="mm", stroke_width=4, stroke_fill="#17181a")
    return im


def court_picture(k=92):
    """The basketball court: yellow maple, green border and keys, the green spot with the name across it."""
    w, h = int(32.0 * k), int(18.4 * k); a = np.asarray(maple(w, h, k, 9), np.float32) * np.array([0.93, 0.82, 0.60]); c = Court(Image.fromarray(a.astype(np.uint8)), k); im = c.im; g, wh = (18, 104, 66), (240, 240, 234)
    for r in ((-16, -9.2, 16, -7.5), (-16, 7.5, 16, 9.2), (-16, -9.2, -14, 9.2), (14, -9.2, 16, 9.2)): c.rect(*r, g)
    c.d.ellipse([*c.p(-1.8, -1.8), *c.p(1.8, 1.8)], fill=g); c.marks(wh, g); t = Image.new("L", (int(8.4 * k), int(4.4 * k))); name_mark(ImageDraw.Draw(t), 0.1 * k, 0.6 * k, 8.1 * k, 255); im.paste((26, 27, 29), tuple(int(v) for v in c.p(-4.1, -2.0)), t)
    a = np.asarray(im, np.float32) * (1 + 0.015 * clouds(w, h, 2.4 * k, 0.7 * k, seed=4)[..., None]); return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def pictures():
    if "ri_sheet" in look.SPEC: return
    look.define("ri_court", "image", image=jpg("ri_court", court_picture()), roughness=0.22); side = 2048; im = Image.new("RGB", (side, side), "#8a8a88"); x = y = row = 0
    for k, q in sorted(dict(partition=partition(), low=low_wall(), tall=banner_tall(), net=banner_net(), score=score(), dart=dart(), notice=notice(), plate=plate(), name=name_wall(), masks=masks()).items(), key=lambda t: -t[1].height):
        if x + q.width + 6 > side: x, y, row = 0, y + row + 6, 0
        assert y + q.height <= side; im.paste(q, (x, y)); u0, u1, v0, v1 = (x + 1.5) / side, (x + q.width - 1.5) / side, 1 - (y + q.height - 1.5) / side, 1 - (y + 1.5) / side; UVS[k] = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; x += q.width + 6; row = max(row, q.height)
    look.define("ri_sheet", "image", image=picture("ri_sheet", im), roughness=0.45)


# ------------------------------------------------------------------ kit
class In:
    """Drawing in the frame of the building: a, height, c. Letters for faces to leave out: a front, A back, c north, C south, y bottom, Y top."""

    def __init__(s, K, X, C):
        s.K, s.X, s.C = K, X, C; s.front = Face(K, (X - 0.36, 0, C), "x"); s.back = Face(K, (X - DEEP, 0, C), "X"); s.south = Face(K, (X, 0, C + SIDE), "z"); s.north = Face(K, (X, 0, C - SIDE), "Z")     # u: c, -c, a, -a

    def p(s, a, y, c): return s.X - a, y, s.C + c
    def box(s, m, a0, a1, y0, y1, c0, c1, skip="", top=None): s.K.box(m, s.X - max(a0, a1), s.X - min(a0, a1), y0, y1, s.C + min(c0, c1), s.C + max(c0, c1), skip.translate(str.maketrans("aAcC", "XxzZ")), top)
    def poly(s, m, pts, n, uv=None, smooth=False): s.K.poly(m, [s.p(*q) for q in pts], (-n[0], n[1], n[2]), uv, smooth)
    def flat(s, m, a0, a1, c0, c1, y, up=1): s.poly(m, [(a0, y, c0), (a1, y, c0), (a1, y, c1), (a0, y, c1)], (0, up, 0))
    def tube(s, m, a, b, r, seg=6): s.K.tube(m, s.p(*a), s.p(*b), r, seg)
    def cyl(s, m, a, c, r, y0, y1, seg=10, **k): s.K.cyl(m, (s.X - a, s.C + c), r, y0, y1, seg, **k)
    def col(s, a0, a1, y0, y1, c0, c1): col(s.K, s.X - max(a0, a1), s.X - min(a0, a1), y0, y1, s.C + min(c0, c1), s.C + max(c0, c1))
    def deck(s, a0, a1, c0, c1, y): g, s.K.group = s.K.group, "COL"; s.flat("none", a0, a1, c0, c1, y); s.K.group = g
    def ramp(s, a0, y0, a1, y1, c0, c1): g, s.K.group = s.K.group, "COL"; s.poly("none", [(a0, y0, c0), (a1, y1, c0), (a1, y1, c1), (a0, y0, c1)], (0, 1, 0)); s.K.group = g
    def wall(s, m, a0, c0, a1, c1, y0, y1, n): s.poly(m, [(a0, y0, c0), (a1, y0, c1), (a1, y1, c1), (a0, y1, c0)], (n[0], 0, n[1]))
    def pic(s, F, k, u0, u1, v0, v1, d): F.quad("ri_sheet", u0, u1, v0, v1, d, UVS[k])
    def disc(s, m, a, c, r, y, n=8): s.K.poly(m, [(s.X - a + r * math.cos(2 * math.pi * t / n), y, s.C + c + r * math.sin(2 * math.pi * t / n)) for t in range(n)], (0, -1, 0))


def ball(B, m, a, y, c, r, n=8, k=5):
    R = lambda i, j: (a + r * math.sin(math.pi * i / k) * math.cos(2 * math.pi * j / n), y + r * math.cos(math.pi * i / k), c + r * math.sin(math.pi * i / k) * math.sin(2 * math.pi * j / n))
    for i in range(k):
        for j in range(n): q = [R(i, j), R(i + 1, j), R(i + 1, j + 1), R(i, j + 1)]; q = q[1:] if i == 0 else [q[0], q[1], q[3]] if i == k - 1 else q; B.poly(m, q, tuple(np.mean(q, 0) - (a, y, c)), None, True)


# ------------------------------------------------------------------ the hall
def roof_in(B):
    """Dark sheets on beams that follow the slope, a silver duct with outlets in every bay, round lamps."""
    K = B.K; K.group = "rec_in"; s = (RIDGE - EAVE) / SIDE; y = lambda c, o=0.0: RIDGE - s * abs(c) - o
    for q in (-1, 1): B.poly("ri_deck", [(0.4, y(0), 0), (DEEP, y(0), 0), (DEEP, y(SIDE), q * SIDE), (0.4, y(SIDE), q * SIDE)], (0, -1, 0))
    K.group = "rec_in_d"
    def bar(m, a, w, h, c0, c1, o):
        for q in (-1, 1):
            A = [(a - w / 2, y(c0, o), q * c0), (a + w / 2, y(c0, o), q * c0), (a + w / 2, y(c1, o), q * c1), (a - w / 2, y(c1, o), q * c1)]; D = [(p, v - h, c) for p, v, c in A]
            B.poly(m, D, (0, -1, 0)); B.poly(m, [A[0], A[3], D[3], D[0]], (-1, 0, 0)); B.poly(m, [A[1], A[2], D[2], D[1]], (1, 0, 0)); B.poly(m, [A[2], A[3], D[3], D[2]], (0, 0, q)); (B.poly(m, [A[0], A[1], D[1], D[0]], (0, 0, -q)) if c0 > 0.1 else None)
    n = 14; e = DEEP / n
    for i in range(n + 1): bar("ri_beam", min(max(e * i, 0.55), DEEP - 0.15), 0.16, 0.52, 0, SIDE - 0.02, 0.16)
    for i in range(n):
        a = e * (i + 0.5); bar("ri_duct", a, 0.62, 0.34, 1.2, SIDE - 1.6, 0.42)
        for q in (-1, 1):
            for j in range(6):
                c = 2.4 + 2.35 * j; v = y(c, 0.76)
                for o in (-0.42, 0.42): B.box("ri_white", a + o - 0.13, a + o + 0.13, v + 0.05, v + 0.22, q * c - 0.26, q * c + 0.26, "Y")
            for c in (3.6, 9.4, 14.4) if i % 2 else (6.5, 12.0): v = y(c) - 0.95; g = a + 1.25; B.cyl("ri_black", g, q * c, 0.13, v + 0.05, v + 0.28, 8, r1=0.06); B.cyl("ri_white", g, q * c, 0.21, v - 0.02, v + 0.06, 10, caps=False, r1=0.14); B.disc("utc_rec_lamp", g, q * c, 0.17, v); B.tube("ri_beam", (g, v + 0.25, q * c), (g, y(c), q * c), 0.012, 4)
        for j in range(1, 11): c = SIDE * j / 11; [B.tube("ri_beam", (e * i, y(c, 0.09), q * c), (e * (i + 1), y(c, 0.09), q * c), 0.035, 4) for q in (-1, 1)] if i == 0 else None
    for j in range(1, 11): c = SIDE * j / 11; [B.tube("ri_beam", (e, y(c, 0.09), q * c), (DEEP, y(c, 0.09), q * c), 0.035, 4) for q in (-1, 1)]


def window(B, F, u0, u1, v0, v1, n=4, m=3, d=-0.16, light="utc_rec_sky"):
    """Window seen against the light: bright panes behind dark bars, with its reveal."""
    K = B.K; F.quad(light, u0, u1, v0, v1, d); g, K.group = K.group, "rec_in_d"
    for a, b, c, e, k in ((u0, u0, v0, v1, (1, 0)), (u1, u1, v0, v1, (-1, 0))): K.poly("ri_concrete", [F.p(a, c, d), F.p(b, e, d), F.p(b, e, 0), F.p(a, c, 0)], (F.u[0] * k[0], 0, F.u[1] * k[0]))
    for v, k in ((v0, 1), (v1, -1)): K.poly("ri_concrete", [F.p(u0, v, d), F.p(u1, v, d), F.p(u1, v, 0), F.p(u0, v, 0)], (0, k, 0))
    for i in range(n + 1): u = u0 + (u1 - u0) * i / n; F.box("ri_black", max(u0, u - 0.03), min(u1, u + 0.03), v0, v1, d, d + 0.05, "yY")
    for j in range(m + 1): v = v0 + (v1 - v0) * j / m; F.box("ri_black", u0, u1, max(v0, v - 0.03), min(v1, v + 0.03), d, d + 0.045)
    K.group = g


def holed(F, m, u0, u1, v0, v1, holes):
    """Wall in strips round rectangular holes that share no column."""
    x = u0
    for a, b, c, d in sorted(holes): F.quad(m, x, a, v0, v1); F.quad(m, a, b, v0, c) if c > v0 + 1e-6 else None; F.quad(m, a, b, d, v1); x = b
    F.quad(m, x, u1, v0, v1)


def hall_walls(B):
    K = B.K; K.group = "rec_in"; f = F1; W = [(-3.90, 3.94), (6.50, 11.50), (-11.50, -6.50)]; w0, w1 = 5.97, 8.83; E = 7.43; m = "ri_concrete"
    # front end: three large windows with grey blinds, a strip of glass stays free below them
    F = B.front; holed(F, m, -SIDE, SIDE, f, EAVE, [(-b, -a, w0, w1) for a, b in W]); F.poly(m, [(-SIDE, EAVE), (SIDE, EAVE), (0, RIDGE)])
    for a, b in W:
        u0, u1 = -b, -a; n = round((u1 - u0) / 1.25); e = (u1 - u0) / n; window(B, F, u0, u1, w0, w1, n, 5)
        for i in range(n): x = u0 + e * i; F.quad("ri_blind", x + 0.02, x + e - 0.02, w0 + 0.46, w1 + 0.06, 0.03); F.box("ri_black", x + 0.02, x + e - 0.02, w0 + 0.43, w0 + 0.46, 0.02, 0.05)
    for c in (-13.2, -5.2, 5.2, 13.2): F.box(m, c - 0.4, c + 0.4, f, EAVE - 0.05 + (SIDE - abs(c)) * 0.2, 0, 0.30, "y")
    for c in (-12.4, -8.8, 0.0, 8.8, 12.4): B.pic(F, "tall", c - 0.42, c + 0.42, 9.0, 11.8, 0.10)
    # far end: dark blue padding, grey blinds, eight banners on a rail, bare concrete
    G = B.back; G.quad(m, -SIDE, SIDE, f, EAVE); G.poly(m, [(-SIDE, EAVE), (SIDE, EAVE), (0, RIDGE)]); G.box("ri_pad", -14.6, 14.6, f + 0.06, f + 2.05, 0, 0.09); [G.quad("ri_groove", u - 0.008, u + 0.008, f + 0.06, f + 2.05, 0.092) for u in np.arange(-13.4, 14, 1.2)]
    for c in (-14.9, -5.0, 5.0, 14.9): G.box(m, c - 0.35, c + 0.35, f + (2.05 if abs(c) < 14 else 0), EAVE + (SIDE - abs(c)) * 0.2 - 0.05, 0, 0.3, "Y")
    for a, b in ((-13.6, -6.0), (-4.2, 4.2), (6.0, 13.6)):
        e = (b - a) / 5; [G.quad("ri_blind", a + e * i + 0.02, a + e * (i + 1) - 0.02, f + 2.06, f + 3.95, 0.095) for i in range(5)]; G.box("ri_beam", a, b, f + 3.95, f + 4.03, 0, 0.12)
    K.group = "rec_in_d"; G.box("ri_beam", -15.5, 15.5, f + 6.02, f + 6.08, 0.32, 0.38); [B.pic(G, "tall", c - 0.45, c + 0.45, f + 3.02, f + 6.02, 0.345) for c in (-12.4, -9.0, -6.9, -2.7, 2.7, 6.9, 9.0, 12.4)]; K.group = "rec_in"
    # long sides: piers and windows above the stands. The north side is only seen at its edge and gets the same windows
    for S, sg in ((B.south, 1), (B.north, -1)):
        U = lambda a, b: (a, b) if sg > 0 else (-b, -a); wins = [U(p + E / 2 - 2.0, p + E / 2 + 2.0) for i, p in enumerate(BAY[:-1]) if sg < 0 or i > 1]; holed(S, m, *U(0.36, DEEP), f, EAVE, [(a, b, f + 1.0, f + 2.70) for a, b in wins])
        for a, b in wins: window(B, S, a, b, f + 1.0, f + 2.70, 4, 2, d=-0.09)
        for p in BAY: S.box(m, *U(p - 0.38, p + 0.38), f, EAVE, 0, 0.32, "yY")
        K.group = "rec_in_d"
        for v in (f + 2.9, f + 5.3): S.quad("ri_groove", *U(0.4, DEEP), v - 0.006, v + 0.006, 0.004)
        for i, p in enumerate(BAY[1:-1]):
            u = U(p, p)[0]
            if sg < 0 or i > 1: B.pic(S, "notice", u - 0.24, u + 0.24, f + 1.60, f + 2.26, 0.325)
        # steel walk under the roof
        y = f + 5.0; S.box("ri_beam", *U(0.5, DEEP - 0.1), y - 0.12, y, 1.18, 1.24); S.box("ri_beam", *U(0.5, DEEP - 0.1), y - 0.12, y, 0.36, 0.42); q = U(0.5, DEEP - 0.1)
        for up in (1, -1): K.poly("ri_beam", [S.p(q[0], y - 0.02 if up > 0 else y - 0.05, 0.42), S.p(q[1], y - 0.02 if up > 0 else y - 0.05, 0.42), S.p(q[1], y - 0.02 if up > 0 else y - 0.05, 1.18), S.p(q[0], y - 0.02 if up > 0 else y - 0.05, 1.18)], (0, up, 0))
        for v in (0.5, 1.0): K.tube("ri_beam", S.p(q[0], y + v, 1.21), S.p(q[1], y + v, 1.21), 0.022, 5)
        for a in np.arange(0.6, DEEP - 0.1, 1.86): u = U(a, a)[0]; K.tube("ri_beam", S.p(u, y, 1.21), S.p(u, y + 1.0, 1.21), 0.018, 4)
        for p in BAY: u = U(p, p)[0]; S.box("ri_beam", u - 0.05, u + 0.05, y - 0.22, y - 0.12, 0.32, 1.24); K.tube("ri_beam", S.p(u, y - 1.0, 0.32), S.p(u, y - 0.2, 1.15), 0.03, 5)
        K.group = "rec_in"
    S = B.south; K.group = "rec_in_d"; y = f + 4.9
    for a in (BAY[3], BAY[4], BAY[5], BAY[6], BAY[3] - 3.2, BAY[6] + 3.4): B.pic(S, "net", a - 0.55, a + 0.55, y - 2.3, y + 0.35, 1.26)
    for a, w in ((BAY[2] + 1.9, 1.15), (COURT + 2.1, 0.85), (BAY[7] - 2.4, 1.15)): S.box("ri_banner", a - w, a + w, y - 0.75, y + 0.30, 1.255, 1.265)              # red cloths, their print cannot be read
    S.box("ri_black", COURT - 1.15, COURT + 1.15, f + 3.2, f + 4.45, 1.25, 1.38); B.pic(S, "score", COURT - 1.15, COURT + 1.15, f + 3.2, f + 4.45, 1.385)


def partition_block(B):
    """Painted block round the stairs with the glass doors marked EXIT, and the darts beside it."""
    K = B.K; f = F1; K.group = "rec_in"; a0, a1, c = PART; h = f + 3.55; d0, d1, dh = 9.95, 13.35, f + 2.3; F = Face(K, (B.X, 0, B.C + c), "z"); q = UVS["partition"]
    def piece(u0, u1, v0, v1): U = [q[0][0] + (q[1][0] - q[0][0]) * (u - a0) / (a1 - a0) for u in (u0, u1)]; V = [q[0][1] + (q[2][1] - q[0][1]) * (v - f) / 3.55 for v in (v0, v1)]; F.quad("ri_sheet", u0, u1, v0, v1, 0, [(U[0], V[0]), (U[1], V[0]), (U[1], V[1]), (U[0], V[1])])
    piece(a0, d0, f, h); piece(d0, d1, dh, h); piece(d1, a1, f, h); B.flat("ri_dark", a0, a1, c, SIDE, h)
    for a, n in ((a0, -1), (a1, 1)): B.wall("ri_yellow" if n < 0 else "ri_grey", a, c, a, SIDE, f, h, (n, 0))
    K.group = "rec_in_d"; w = (d1 - d0) / 4
    for i in (0, 1, 3, 4): u = d0 + w * i; F.box("ri_steel", u - 0.025, u + 0.025, f, dh, -0.06, 0.02, "yY")
    F.box("ri_steel", d0, d1, dh - 0.05, dh, -0.06, 0.02)
    for i in (0, 3):
        for s, e in ((1, -0.02), (-1, -0.03)): K.poly("ri_olive", [F.p(d0 + w * i + 0.025, f, e), F.p(d0 + w * (i + 1) - 0.025, f, e), F.p(d0 + w * (i + 1) - 0.025, dh - 0.05, e), F.p(d0 + w * i + 0.025, dh - 0.05, e)], (0, 0, -s))
    for s in (-1, 1): u = d0 + w * (1 if s < 0 else 3) - s * 0.02; B.box("ri_olive", u - 0.012, u + 0.012, f + 0.02, dh - 0.06, c + 0.05, c + w); [B.tube("ri_steel", (u + o, f + 0.8, c + w - 0.1), (u + o, f + 1.4, c + w - 0.1), 0.014, 5) for o in (-0.05, 0.05)]       # leaves stand open
    F.box("ri_white", 11.05, 12.25, dh + 0.06, dh + 0.30, 0, 0.05); F.box("ri_black", 11.35, 11.95, dh + 0.32, dh + 0.50, 0, 0.05); F.quad("utc_rec_red", 11.42, 11.88, dh + 0.36, dh + 0.46, 0.052)
    for u in (11.35, 11.95): K.poly("ri_black", [F.p(u - 0.17, dh + 0.15, 0.052), F.p(u + 0.17, dh + 0.15, 0.052), F.p(u + 0.17, dh + 0.21, 0.052), F.p(u - 0.17, dh + 0.21, 0.052)], (0, 0, -1))
    K.group = "rec_in"; S = B.south; B.pic(S, "low", 0.4, a0, f, f + 3.3, 0.40); B.flat("ri_yellow", 0.4, a0, SIDE - 0.40, SIDE, f + 3.3); K.group = "rec_in_d"; z = 15.55
    B.flat("ri_mat", 0.5, 7.0, 11.6, 15.6, f + 0.012); B.box("ri_black", 0.55, 6.95, f + 2.30, f + 2.42, z - 0.5, z + 0.05); D = Face(K, (B.X, 0, B.C + z), "z")
    for i in range(5): u = 0.6 + 1.57 * i; B.box("ri_black", u - 0.05, u + 0.05, f, f + 2.3, z - 0.42, z + 0.05); B.tube("ri_black", (u, f + 1.1, z), (u, f + 0.03, z + 0.7), 0.03, 4)
    for i in range(4): u0, u1 = 0.65 + 1.57 * i, 2.12 + 1.57 * i; g = (u0 + u1) / 2; D.quad("ri_white", u0, u1, f + 0.98, f + 2.3, 0); D.quad("ri_black", u0, u1, f, f + 0.98, 0); B.pic(D, "dart", g - 0.225, g + 0.225, f + 1.505, f + 1.955, 0.02); B.box("utc_rec_lamp", g - 0.12, g + 0.12, f + 2.27, f + 2.30, z - 0.45, z - 0.38)
    B.col(0.4, 7.0, f, f + 2.3, z - 0.1, SIDE)
    for u0, u1 in ((a0 - 0.1, d0), (d1, a1)): B.col(u0, u1, f, h, c, c + 0.12)
    B.col(a0 - 0.1, a0, f, h, c, SIDE); B.col(a1 - 0.1, a1, f, h, c, SIDE); B.col(d0, d0 + w, f, dh, c, c + 0.1); B.col(d1 - w, d1, f, dh, c, c + 0.1)


def hall_floor(B):
    K = B.K; f = F1; K.group = "rec_in"; C0 = 1.2; a0, a1, b0, b1 = COURT - 16, COURT + 16, C0 - 9.2, C0 + 9.2; w = WELL; e0 = PART[0]
    for q in ((0.36, e0, b1, SIDE), (e0, PART[1], b1, PART[2]), (PART[1], DEEP, b1, SIDE), (0.36, a0, b0, b1), (a1, DEEP, b0, b1), (0.36, DEEP, -SIDE, b0)): B.flat("ri_wood", *q, f)
    for q in ((e0, PART[1], PART[2], w[2]), (e0, w[0], w[2], SIDE), (w[1], PART[1], w[2], SIDE)): B.flat("ri_tile", *q, f)
    B.poly("ri_court", [(a1, f + 0.001, b1), (a0, f + 0.001, b1), (a0, f + 0.001, b0), (a1, f + 0.001, b0)], (0, 1, 0), [(1, 1), (0, 1), (0, 0), (1, 0)]); [B.deck(*q, f) for q in ((0, w[0], -SIDE, SIDE), (w[1], DEEP, -SIDE, SIDE), (w[0], w[1], -SIDE, w[2]))]
    K.group = "rec_in_d"; B.flat("ri_mat", 0.4, DEEP - 0.1, -SIDE + 0.02, -13.4, f + 0.010); B.flat("ri_mat", a0, DEEP - 0.1, b1 + 0.1, SIDE - 0.02, f + 0.010); line = lambda p0, p1, q0, q1: B.flat("ri_line", p0, p1, q0, q1, f + 0.004); t = 0.04
    for ac in (5.2, 13.0):                                                                # two badminton courts, 6.10 x 13.40 m, laid across the hall
        c0 = 0.6; A = lambda v: ac + v; z = B.C + c0; x0, x1 = B.X - A(3.1), B.X - A(-3.1)
        for v in (-3.05, -2.59, 2.59 - t, 3.05 - t): line(A(v), A(v + t), c0 - 6.7, c0 + 6.7)
        for v in (-6.7, -5.94, -1.98, 1.98 - t, 5.94 - t, 6.7 - t): line(A(-3.05), A(3.05), c0 + v, c0 + v + t)
        for s in (-1, 1):
            line(A(-t / 2), A(t / 2), *sorted((c0 + s * 1.98, c0 + s * 6.7))); B.box("ri_blue", A(s * 3.12) - 0.16, A(s * 3.12) + 0.16, f, f + 0.12, c0 - 0.45, c0 + 0.45); B.tube("ri_blue", (A(s * 3.12), f, c0), (A(s * 3.12), f + 1.55, c0), 0.025, 6); B.col(A(s * 3.12) - 0.16, A(s * 3.12) + 0.16, f, f + 1.5, c0 - 0.45, c0 + 0.45); n = (0, 0, s); z = B.C + c0 + 0.003 * s; K.poly("ri_line", [(x0, f + 1.475, z), (x1, f + 1.475, z), (x1, f + 1.55, z), (x0, f + 1.55, z)], n)
            for i in range(9): v = f + 0.78 + 0.0868 * i; K.poly("ri_black", [(x0, v, z), (x1, v, z), (x1, v + 0.005, z), (x0, v + 0.005, z)], n)
            for i in range(63): x = x0 + (x1 - x0) * i / 62; K.poly("ri_black", [(x, f + 0.78, z), (x + 0.005, f + 0.78, z), (x + 0.005, f + 1.48, z), (x, f + 1.48, z)], n)
        B.col(A(-3.1), A(3.1), f, f + 1.5, c0 - 0.05, c0 + 0.05)
    a, c = 9.1, 0.6                                                                       # yellow umpire's chair between the nets
    for s in (-1, 1): [B.tube("ri_plate", (a + s * 0.36, f, c + q * 0.42), (a + s * 0.22, f + 1.55, c + q * 0.16), 0.024, 5) for q in (-1, 1)]; [B.tube("ri_plate", (a + s * (0.36 - 0.09 * v), f + v, c - 0.42 + 0.168 * v), (a + s * (0.36 - 0.09 * v), f + v, c + 0.42 - 0.168 * v), 0.014, 4) for v in (0.4, 0.8, 1.2)]
    B.box("ri_blue", a - 0.24, a + 0.24, f + 1.55, f + 1.60, c - 0.22, c + 0.22); B.box("ri_blue", a - 0.24, a + 0.24, f + 1.60, f + 2.05, c - 0.24, c - 0.20); [B.tube("ri_plate", (a + s * 0.27, f + 1.82, c - 0.22), (a + s * 0.27, f + 1.82, c + 0.24), 0.018, 4) for s in (-1, 1)]; B.col(a - 0.36, a + 0.36, f, f + 1.6, c - 0.42, c + 0.42)


def stands(B):
    """Black folding stands along the windows, four benches high, with rails at their ends."""
    K = B.K; f = F1; K.group = "rec_in_d"; a0, a1, n = 16.7, 51.6, 3
    for s in range(n):
        p, q = a0 + (a1 - a0) * s / n + 0.35, a0 + (a1 - a0) * (s + 1) / n - 0.35
        for i in range(4):
            c = 13.35 + 0.72 * i; y = f + 0.24 + 0.24 * i; B.box("ri_black", p, q, y - 0.05, y, c, c + 0.72 if i < 3 else SIDE - 0.34); B.box("ri_bench", p, q, y + 0.17, y + 0.21, c + 0.40, c + 0.68); B.box("ri_black", p, q, f if i == 0 else y - 0.24, y - 0.05, c + 0.02, c + 0.05, "yY")
            for j in range(9): a = p + (q - p) * j / 8; B.box("ri_black", max(p, a - 0.02), min(q, a + 0.02), y, y + 0.17, c + 0.48, c + 0.60, "yY")
            B.col(p, q, f, y, c, SIDE)
        for a in (p, q):
            for v in (0.55, 1.05): B.tube("ri_black", (a, f + 0.24 + v, 13.4), (a, f + 0.96 + v, 15.9), 0.02, 5)
            for j in range(9): t = j / 8; B.tube("ri_black", (a, f + 0.24 + 0.72 * t, 13.4 + 2.5 * t), (a, f + 1.29 + 0.72 * t, 13.4 + 2.5 * t), 0.011, 4)
        for v in (1.55, 2.05): B.tube("ri_black", (p, f + v, 16.72), (q, f + v, 16.72), 0.02, 5)                                                       # guard rail at the back
        for j in range(int((q - p) / 0.24) + 1): a = p + 0.24 * j; B.tube("ri_black", (a, f + 0.96, 16.72), (a, f + 2.05, 16.72), 0.009, 3)


def hoop(B, s):
    """Portable basket behind the end line: weighted green base and padding, white truss arm, glass board with a black edge and a shot clock on top, as in pictures of 2023, 2025 and January 2026."""
    K = B.K; f = F1; K.group = "rec_in_d"; c = 1.2; A = lambda v: COURT + s * v; bx = lambda m, p, q, y0, y1, c0, c1, k="": B.box(m, A(p), A(q), f + y0, f + y1, c + c0, c + c1, k); x = 12.80
    bx("ri_hoop_pad", 15.6, 17.1, 0.10, 0.62, -0.75, 0.75); bx("ri_black", 15.7, 17.0, 0.0, 0.10, -0.6, 0.6); bx("ri_hoop_pad", 15.45, 15.6, 0.10, 1.9, -0.45, 0.45)
    for q in (-0.28, 0.28):
        for u, v in (((15.9, 0.6), (14.0, 2.95)), ((16.8, 0.6), (14.6, 3.6)), ((14.6, 3.6), (12.86, 3.5)), ((14.0, 2.95), (12.86, 3.05))): B.tube("ri_white", (A(u[0]), f + u[1], c + q), (A(v[0]), f + v[1], c + q), 0.06, 6)
        L = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        for p0, p1, q0, q1, k in (((15.9, 0.6), (14.0, 2.95), (16.8, 0.6), (14.6, 3.6), 9), ((14.0, 2.95), (12.86, 3.05), (14.6, 3.6), (12.86, 3.5), 4)):          # rungs and slanting rods of the truss
            for i in range(1, k): a, b, d = L(p0, p1, i / k), L(q0, q1, i / k), L(q0, q1, (i + 1) / k); [B.tube("ri_white", (A(o[0]), f + o[1], c + q), (A(w[0]), f + w[1], c + q), 0.022, 5) for o, w in ((a, b), (a, d))]
    for u, v in ((15.4, 1.22), (14.6, 2.21), (14.0, 2.95), (15.9, 1.71), (14.6, 3.6)): B.tube("ri_white", (A(u), f + v, c - 0.28), (A(u), f + v, c + 0.28), 0.035, 6)
    bx("ri_white", 13.2, 14.4, 3.12, 3.40, -0.25, 0.25)
    bx("ri_black", x - 0.02, x + 0.12, 4.02, 4.44, -0.30, 0.30); bx("ri_black", x + 0.02, x + 0.08, 3.94, 4.03, -0.05, 0.05)          # shot clock: two digits of seven bars, 24
    for j, on in enumerate(("abged", "fgbc")):
        o = (-0.13 if j == 0 else 0.13) * -s; y0, y1, ym, r = 4.09, 4.37, 4.23, 0.075
        for k in on: v0, v1, h0, h1 = dict(a=(y1 - 0.025, y1, -r, r), d=(y0, y0 + 0.025, -r, r), g=(ym - 0.0125, ym + 0.0125, -r, r), b=(ym, y1, r - 0.025, r), c=(y0, ym, r - 0.025, r), f=(ym, y1, -r, -r + 0.025), e=(y0, ym, -r, -r + 0.025))[k]; h = sorted((-s * h0, -s * h1)); B.poly("utc_rec_red", [(A(x - 0.024), f + a, c + o + b) for a, b in ((v0, h[0]), (v0, h[1]), (v1, h[1]), (v1, h[0]))], (-s, 0, 0))
    for v in (2.90, 3.90): bx("ri_black", x, x + 0.04, v, v + 0.05, -0.9, 0.9)
    for q in (-0.9, 0.85): bx("ri_black", x, x + 0.04, 2.95, 3.90, q, q + 0.05)
    for g, o in ((1, 0.02), (-1, 0.015)): B.poly("ri_glass", [(A(x + o), f + v, c + q) for v, q in ((2.95, -0.86), (2.95, 0.86), (3.9, 0.86), (3.9, -0.86))], (s * g, 0, 0))
    for a, b, d, e in ((-0.295, 0.295, 3.05, 3.10), (-0.295, 0.295, 3.45, 3.50), (-0.295, -0.245, 3.1, 3.45), (0.245, 0.295, 3.1, 3.45)): bx("ri_white", x - 0.004, x, d, e, a, b)
    n = 14; R = [(A(12.42 + 0.225 * math.cos(2 * math.pi * i / n)), c + 0.225 * math.sin(2 * math.pi * i / n)) for i in range(n)]; m = lambda r, t: (A(12.42) + (r[0] - A(12.42)) * t, c + (r[1] - c) * t)
    for i in range(n): p, q = R[i], R[(i + 1) % n]; B.tube("ri_red", (p[0], f + 3.05, p[1]), (q[0], f + 3.05, q[1]), 0.011, 5); u, w = m(p, 0.62), m(q, 0.62); B.tube("ri_rope", (p[0], f + 3.04, p[1]), (w[0], f + 2.62, w[1]), 0.004, 3); B.tube("ri_rope", (q[0], f + 3.04, q[1]), (u[0], f + 2.62, u[1]), 0.004, 3)
    B.tube("ri_red", (A(12.65), f + 3.05, c), (A(12.8), f + 3.05, c), 0.03, 5); B.col(A(15.45), A(17.1), f, f + 1.9, c - 0.75, c + 0.75)


def hall(B):
    roof_in(B); hall_walls(B); partition_block(B); hall_floor(B); stands(B); [hoop(B, s) for s in (-1, 1)]
    for q in ((-0.2, 0.36, -SIDE, SIDE), (DEEP, DEEP + 0.3, -SIDE, SIDE), (0, DEEP, SIDE, SIDE + 0.3), (0, DEEP, -SIDE - 0.3, -SIDE)): B.col(q[0], q[1], F1, 12.0, q[2], q[3])


# ------------------------------------------------------------------ stairs
def stairs(B):
    """Two flights inside the painted block. ESTIMATE: the pictures show a view down from a stair with black mesh, and the glass doors above, not the stair itself."""
    K = B.K; f0, f = 0.12, F1; a0, a1, c0 = WELL; cm = 15.52; n = 14; r = (f - f0) / 2 / n; t = 3.85 / (n - 1); ym = (f0 + f) / 2; s0 = a0 + 0.12; x = s0 + 3.85; K.group = "rec_in"
    def flight(s, a, ya, z0, z1):
        for i in range(n):
            p, y = a + s * i * t, ya + i * r; B.poly("ri_dark", [(p, y, z0), (p, y, z1), (p, y + r, z1), (p, y + r, z0)], (-s, 0, 0))
            if i < n - 1: B.poly("ri_tile", [(p, y + r, z0), (p, y + r, z1), (p + s * t, y + r, z1), (p + s * t, y + r, z0)], (0, 1, 0)); [B.poly("ri_dark", [(p, max(f0 - 0.1, y - 0.18), z), (p + s * t, max(f0 - 0.1, y - 0.18 + r), z), (p + s * t, y + r, z), (p, y + r, z)], (0, 0, q)) for z, q in ((z0, -1), (z1, 1))]
        L = s * (n - 1) * t; B.poly("ri_rib", [(a, ya - 0.18, z0), (a, ya - 0.18, z1), (a + L, ya + n * r - 0.18 - r, z1), (a + L, ya + n * r - 0.18 - r, z0)], (0, -1, 0)); B.ramp(a - s * 0.05, ya, a + L, ya + n * r, z0, z1)
    flight(1, s0, f0, c0, cm - 0.05); flight(-1, x, ym, cm + 0.05, SIDE); B.box("ri_rib", x, a1, ym - 0.2, ym, c0, SIDE, top="ri_tile"); B.deck(x - 0.02, a1, c0, SIDE, ym); B.box("ri_rib", PART[0], s0, RIB - 0.02, f - 0.002, c0, SIDE, "Y"); B.deck(a0 - 0.05, s0 + 0.02, c0, SIDE, f); B.flat("ri_tile", a0, s0, c0, SIDE, f)
    B.wall("ri_rib", PART[0], c0, a1, c0, RIB, f, (0, 1)); B.wall("ri_dark", a1, c0, a1, SIDE, f0, f, (-1, 0)); B.wall("ri_panel", a1 + 0.1, c0, a1 + 0.1, SIDE, f0, RIB, (1, 0)); B.wall("ri_dark", PART[0] + 0.02, PART[2], PART[0] + 0.02, SIDE, f, f + 3.5, (1, 0)); B.wall("ri_dark", PART[1] - 0.02, PART[2], PART[1] - 0.02, SIDE, f, f + 3.5, (-1, 0)); S = B.south; S.quad("ri_dark", PART[0], a1, f0, f, 0.004); S.quad("ri_dark", PART[0], PART[1], f, f + 3.5, 0.33); B.flat("ri_rib", PART[0], PART[1], PART[2], SIDE, f + 3.5, -1); B.flat("ri_dark", PART[0], a1, SIDE - 0.33, SIDE, f)
    F = Face(K, (B.X, 0, B.C + PART[2] + 0.02), "Z"); [F.quad("ri_dark", -u1, -u0, lo, f + 3.5, 0) for u0, u1, lo in ((PART[0], 9.95, f), (13.35, PART[1], f), (9.95, 13.35, f + 2.3))]; [B.box("utc_rec_soft", a, a + 0.6, f + 3.44, f + 3.5, c, c + 0.25, "Y") for a, c in ((10.6, 13.2), (9.6, 15.3), (14.6, 14.8))]; B.box("utc_rec_soft", a1 - 0.05, a1, ym + 2.0, ym + 2.2, c0 + 0.6, c0 + 1.8, "A"); K.group = "rec_in_d"
    def guard(p, q):                                                                      # black mesh in a black frame
        A, D = np.array(p, float), np.array(q, float); up = np.array([0, 1.0, 0]); L = np.linalg.norm(D - A); d = (D - A) / L; m = max(1, round(L / 1.2)); k = round(L / 0.16)
        for v in (0.08, 0.98): B.tube("ri_black", tuple(A + up * v), tuple(D + up * v), 0.025, 6)
        for i in range(m + 1): e = A + (D - A) * i / m; B.tube("ri_black", tuple(e), tuple(e + up * 0.98), 0.02, 5)
        for i in range(k + 1):
            for s in (-1, 1):
                b = L * i / k; g = min(1.0, (L - b) / 0.45 if s > 0 else b / 0.45)
                if g > 0.05: B.tube("ri_black", tuple(A + d * b + up * 0.09), tuple(A + d * (b + s * 0.45 * g) + up * (0.09 + 0.88 * g)), 0.005, 3)
    e = c0 + 0.05; h = lambda a: f0 + (a - s0) / 3.85 * (ym - f0); guard((s0, f0 + r, e), (x, ym, e)); guard((x, ym, e), (a1 - 0.05, ym, e)); guard((x, ym + r, cm), (s0, f, cm)); guard((s0, f, e), (a1 - 0.05, f, e)); guard((s0, f, e), (s0, f, cm)); B.col(s0, s0 + 0.06, f, f + 1.0, c0, cm)       # the last one closes the edge above the lower flight
    for i in range(4): p, q = s0 + 3.85 * i / 4, s0 + 3.85 * (i + 1) / 4; B.col(p, q, h(p) - 0.2, h(q) + 1.0, c0, c0 + 0.08); B.col(p, q, 2 * ym - h(q) - 0.2, 2 * ym - h(p) + 1.0, cm - 0.04, cm + 0.04)
    B.col(x, a1, ym - 0.2, ym + 1.0, c0, c0 + 0.08); B.col(s0, a1, f, f + 1.0, c0, c0 + 0.08); B.col(a1, a1 + 0.1, f0, f + 1.0, c0, SIDE); B.col(s0 + 0.9, x, f0, f0 + 1.2, cm + 0.05, SIDE); B.col(PART[0], a0, f, f + 3, SIDE - 0.33, SIDE)
    B.col(x, a1, f0, ym - 0.2, c0, SIDE); B.col(s0 + 1.8, x, f0, f0 + 1.0, c0, cm); B.col(s0, x, f0, ym, cm + 0.05, cm + 0.10); B.col(9.6, a1, f0, f0 + 0.8, 13.6, c0)       # nobody gets under the flights, or behind the sofa in front of them


# ------------------------------------------------------------------ below: coffers and rooms
def coffers(B, a0, a1, c0, c1, hole=None):
    """Square coffers with pyramids: seen from below their faces read as the bright and dark triangles of the photographs."""
    B.K.group = "rec_in"; na, nc = max(1, round((a1 - a0) / 2.45)), max(1, round((c1 - c0) / 2.45)); ea, ec = (a1 - a0) / na, (c1 - c0) / nc; w = 0.11
    for i in range(na):
        for j in range(nc):
            p, q, r, s = a0 + ea * i + w, a0 + ea * (i + 1) - w, c0 + ec * j + w, c0 + ec * (j + 1) - w; m = ((p + q) / 2, SLAB, (r + s) / 2)
            if hole and hole[0] < q and p < hole[1] and hole[2] < s: B.flat("ri_rib", p - w, hole[0], r - w, s + w, RIB, -1) if p - w < hole[0] else None; B.flat("ri_rib", hole[1], q + w, r - w, s + w, RIB, -1) if q + w > hole[1] else None; B.flat("ri_rib", max(p - w, hole[0]), min(q + w, hole[1]), r - w, hole[2], RIB, -1) if r - w < hole[2] else None; continue
            for u, v, n in (((p, RIB, r), (q, RIB, r), (0, -1, 1)), ((q, RIB, r), (q, RIB, s), (-1, -1, 0)), ((q, RIB, s), (p, RIB, s), (0, -1, -1)), ((p, RIB, s), (p, RIB, r), (1, -1, 0))): B.poly("ri_coffer", [u, v, m], n)
            for u0, u1, z0, z1 in ((p - w, q + w, r - w, r), (p - w, q + w, s, s + w), (p - w, p, r, s), (q, q + w, r, s)): B.flat("ri_rib", u0, u1, z0, z1, RIB, -1)


def ceiling_things(B):
    """Ducts, spot tracks and round lamps under the coffers."""
    K = B.K; K.group = "rec_in_d"
    for c in (3.1, 10.9): B.flat("utc_rec_soft", 1.2, 32.3, c - 0.2, c + 0.2, RIB - 0.05); B.box("ri_duct", 1.0, 32.5, RIB - 0.42, RIB - 0.06, c - 0.28, c + 0.28);          # the coffers are lit from the top of the ducts [B.box("ri_white", a - 0.22, a + 0.22, RIB - 0.36, RIB - 0.14, c + s * 0.28, c + s * 0.31) for a in np.arange(2.4, 32.5, 2.8) for s in (-1, 1)]; [B.box("ri_duct", a - 0.02, a + 0.02, RIB - 0.45, RIB - 0.03, c - 0.31, c + 0.31) for a in np.arange(2.2, 32.5, 1.2)]
    for a in np.arange(2.2, 33, 3.7):
        for c in (0.6, 6.6, 13.2): B.cyl("ri_black", a, c, 0.10, RIB - 0.30, RIB, 8); B.disc("utc_rec_lamp", a, c, 0.085, RIB - 0.302)
    for a, z in ((2.6, -2.0), (7.7, GYM2 + 0.7)): B.tube("ri_black", (a, RIB - 0.22, z), (a, RIB - 0.22, 13.6), 0.018, 4); [B.tube("ri_black", (a, RIB - 0.24, c), (a + 0.10, RIB - 0.42, c + 0.05), 0.035, 6) for c in np.arange(z + 0.6, 13.6, 1.5)]


def mesh(B, F, u0, u1, v0, v1, d, p=0.085):
    """Expanded metal: flat black lozenges in front of the desk."""
    W, H = u1 - u0, v1 - v0
    for s in (1, -1):
        for i in range(int((W + H) / p) + 1):
            x = -H + p * i; t0, t1 = max(0, -x / H), min(1, (W - x) / H)
            if t1 - t0 < 0.03: continue
            A, D = ((x + H * t, H * t if s > 0 else H * (1 - t)) for t in (t0, t1)); F.poly("ri_black", [(u0 + A[0] - 0.008, v0 + A[1]), (u0 + A[0] + 0.008, v0 + A[1]), (u0 + D[0] + 0.008, v0 + D[1]), (u0 + D[0] - 0.008, v0 + D[1])], d + (0.001 if s > 0 else 0))


def plant(B, a, c, y, rng, h=0.9, n=14, spread=0.55):
    """Loose tuft of long leaves in a box."""
    for i in range(n):
        t = rng.uniform(0, 6.28); l = h * rng.uniform(0.7, 1.15); o = spread * rng.uniform(0.4, 1.0); w = 0.035; d, e = math.cos(t), math.sin(t); P = [(0.02, 0), (o * 0.45, l * 0.75), (o * 0.85, l * 0.92), (o * 1.15, l * 0.72)]
        for (p, q), (r, s), k in zip(P, P[1:], (1.0, 1.0, 0.4)):
            Q = [(a + d * p - e * w, y + q, c + e * p + d * w), (a + d * p + e * w, y + q, c + e * p - d * w), (a + d * r + e * w * k, y + s, c + e * r - d * w * k), (a + d * r - e * w * k, y + s, c + e * r + d * w * k)]; B.poly("ri_leaf", Q, (0, 1, 0)); B.poly("ri_leaf", [(p_, q_ - 0.004, r_) for p_, q_, r_ in Q], (0, -1, 0))


def planter(B, a0, a1, c0, c1, rng, h=0.75):
    y = 0.12; B.box("ri_white" if h > 0.8 else "ri_dark", a0, a1, y, y + h, c0, c1, "y", top="ri_joint"); L = max(a1 - a0, c1 - c0); n = max(1, round(L / 0.55)); along = a1 - a0 > c1 - c0
    for i in range(n): t = (i + 0.5) / n; plant(B, a0 + (a1 - a0) * (t if along else 0.5), c0 + (c1 - c0) * (0.5 if along else t), y + h - 0.03, rng)
    B.col(a0, a1, y, y + h + 0.4, c0, c1)


def rooms_below(B):
    """Floor, outer walls and the walls between reception, gym and lanes."""
    K = B.K; K.group = "rec_in"; f = 0.12; t = RIB + 0.02; F = B.front; door = (-1.71, 1.81); slots = [(-14.35, -11.46), (-10.20, -7.32), (-5.20, -2.24), (2.35, 5.45), (7.45, 10.30), (11.1, 14.0)]; m = "ri_panel"; E = 33.0; W1 = WAIT[1]
    B.flat("ri_tile", 0.0, 0.36, *door, f); B.flat("ri_tile", 0.36, JOG, GYMW, SIDE, f); B.flat("ri_tile", JOG, 9.0, GYM2, SIDE, f); B.flat("ri_rubber", 9.0, E, GYM2, 7.3, f); B.flat("ri_tile", 9.0, W1, 7.3, SIDE, f); B.flat("ri_rubber", W1, E, 7.3, SIDE, f); B.deck(-0.5, E, -SIDE, SIDE, f)
    K.group = "rec_in_d"; [B.flat("ri_joint", a, a + 0.006, GYMW if a < JOG else GYM2, SIDE, f + 0.002) for a in np.arange(0.6, 9.0, 0.6)]; [B.flat("ri_joint", 0.36, JOG if c < GYM2 else 9.0 if c < 7.3 else W1, c, c + 0.006, f + 0.002) for c in np.arange(GYMW + 1.2, SIDE, 1.2)]; [B.flat("ri_joint", a, a + 0.006, 7.3, SIDE, f + 0.002) for a in np.arange(9.0, W1, 0.6)]
    K.group = "rec_in"; holed(F, m, -SIDE, SIDE, f, t, [(*door, f, 2.42)] + [(a, b, 2.02, 2.40) for a, b in slots]); [window(B, F, a, b, 2.02, 2.40, 4, 1, light="utc_rec_slot") for a, b in slots]
    for S, sg in ((B.south, 1), (B.north, -1)):
        U = lambda a, b: (a, b) if sg > 0 else (-b, -a); W = [U(BAY[i] + 2.26, BAY[i] + 5.16) for i in range(4) if not (sg > 0 and i == 1)]; holed(S, m, *U(0.36, E), f, t, [(a, b, 2.02, 2.40) for a, b in W]); [window(B, S, a, b, 2.02, 2.40, 4, 1, d=-0.09, light="utc_rec_slot") for a, b in W]
        K.group = "rec_in_d"; [S.quad("ri_groove", *U(0.36, E), v - 0.006, v + 0.006, 0.003) for v in (1.35, 2.7)]; [S.quad("ri_groove", U(a, a)[0] - 0.006, U(a, a)[0] + 0.006, f, t, 0.003) for a in np.arange(2.0, E, 2.4)]; K.group = "rec_in"
        for p in BAY[1:5]: (S.box("ri_concrete", *U(p - 0.38, p + 0.38), f, t, 0, 0.35, "yY") if not (sg > 0 and p < 14) else None)
    B.wall(m, E, GYM2, E, SIDE, f, t, (-1, 0)); G = Face(K, (B.X - E, 0, B.C), "X"); [G.quad("ri_black", -c - 0.95, -c + 0.95, f, f + 2.15, 0.02) for c in (1.2, 6.2, 12.0)]
    # wall between the reception and the lanes with a passage; yellow towards the lanes, glass band above
    c, w = GYMW, 0.12
    for a0, a1, lo, hi, n in ((0.36, 2.4, f, t, "ri_dark"), (2.4, 4.4, 2.4, t, "ri_dark"), (4.4, JOG, f, t, "ri_dark")): B.wall(n, a0, c + w, a1, c + w, lo, hi, (0, 1))
    for a0, a1, lo, hi, n in ((0.36, 2.4, f, 3.1, "ri_yellow"), (2.4, 4.4, 2.4, 3.1, "ri_yellow"), (4.4, JOG, f, 3.1, "ri_yellow"), (0.36, JOG, 3.1, t, "ri_frost")): B.wall(n, a0, c, a1, c, lo, hi, (0, -1))
    g = GYM2; B.wall("ri_dark", JOG - 0.005, c + w, JOG - 0.005, g + w, 3.4, t, (-1, 0)); B.wall("ri_yellow", JOG, c, JOG, g, f, 3.1, (1, 0)); B.wall("ri_frost", JOG, c, JOG, g, 3.1, t, (1, 0)); B.wall("ri_dark", JOG - 0.005, g + w, E, g + w, f, t, (0, 1)); B.wall("ri_dark", JOG, g, E, g, f, t, (0, -1))
    K.group = "rec_in_d"; [B.box("ri_black", a - 0.05, a + 0.05, f, 2.4, c - 0.03, c + w + 0.03) for a in (2.4, 4.4)]; B.box("ri_black", 2.35, 4.45, 2.34, 2.42, c - 0.03, c + w + 0.03)
    for q in ((-0.2, 0.36, -SIDE, door[0]), (-0.2, 0.36, door[1], SIDE), (E, E + 0.3, -SIDE, SIDE), (0, E, SIDE, SIDE + 0.3), (0, E, -SIDE - 0.3, -SIDE), (4.4, JOG, c, c + w), (JOG - 0.2, JOG, c, GYM2 + w), (JOG - 0.1, E, GYM2, GYM2 + w), (0.3, 2.4, c, c + w)): B.col(q[0], q[1], 0, 4.0, q[2], q[3])
    K.group = "rec_in"; [B.poly("ri_dark", [(0.18, f, u), (0.36, f, u), (0.36, 2.42, u), (0.18, 2.42, u)], (0, 0, 1 if u < 0 else -1)) for u in door]; B.flat("ri_dark", 0.18, 0.36, *door, 2.42, -1)


def reception(B):
    """Desk before the grey wall with the steel plate, planters, the glazed waiting corner."""
    K = B.K; K.group = "rec_in"; f = 0.12; rng = random.Random(4); a = 7.2; c0, c1 = GYMW + 0.12, 4.9; B.box("ri_dark", a, a + 0.22, f, 3.45, c0, c1, "yc"); F = Face(K, (B.X - a, 0, B.C), "X"); K.group = "rec_in_d"      # u = -c
    for x in (-4.6, -3.2, -1.2, -0.1, 1.0): z = max(-c1, x); q = min(-c0, x + 2.6); v = lambda u: f + 3.33 * (u - x) / 2.6; (F.poly("ri_joint", [(z, v(z)), (z + 0.03, v(z)), (q, v(q - 0.03)), (q - 0.03, v(q - 0.03))], 0.003) if q - z > 0.4 else None)
    F.box("ri_steel", -2.35, 0.95, 1.55, 3.15, 0.02, 0.05); B.pic(F, "plate", -2.33, 0.93, 1.56, 3.14, 0.052)
    # desk: grey top, black lozenge mesh over pale wood
    d0, d1, e0, e1, h = 3.9, 4.65, -1.25, 3.1, f + 1.05; r = d0 + 1.9; B.box("ri_ply", d0 + 0.05, d1, f, h - 0.06, e0 + 0.05, e1 - 0.05, "yY"); B.box("ri_ply", d1, r, f, h - 0.06, e1 - 0.65, e1 - 0.05, "yY"); B.box("ri_top", d0 - 0.06, d1 + 0.05, h - 0.06, h, e0, e1); B.box("ri_top", d1 + 0.05, r + 0.05, h - 0.06, h, e1 - 0.70, e1)
    G = Face(K, (B.X - d0 - 0.05, 0, B.C), "X"); H = Face(K, (B.X, 0, B.C + e1 - 0.05), "Z"); mesh(B, G, -e1 + 0.05, -e1 + 2.9, f + 0.05, h - 0.09, 0.03); mesh(B, H, -r, -d0 - 0.05, f + 0.05, h - 0.09, 0.03)
    G.poly("ri_joint", [(-e1 + 2.9, f + 0.05), (-e1 + 2.96, f + 0.05), (-e1 + 2.96, h - 0.09), (-e1 + 2.9, h - 0.09)], 0.031); mesh(B, G, -e0 - 0.62, -e0 - 0.05, f + 0.05, h - 0.09, 0.03)
    for v in (f, h - 0.09): G.box("ri_black", -e1 + 0.05, -e0 - 0.05, v, v + 0.05, 0, 0.045); H.box("ri_black", -r, -d0 - 0.05, v, v + 0.05, 0, 0.045)
    for u in (-e1 + 0.05, -e0 - 0.05): G.box("ri_black", u - 0.02, u + 0.02, f, h - 0.06, 0, 0.045, "yY")
    B.box("ri_black", 4.15, 4.32, h, h + 0.34, 0.9, 1.35); B.box("ri_black", 4.42, 4.46, h + 0.12, h + 0.46, -0.45, 0.15); B.box("ri_black", 4.40, 4.50, h, h + 0.12, -0.2, -0.1); B.box("ri_white", 4.0, 4.3, h, h + 0.02, 1.7, 2.15); B.col(d0, r, f, h + 0.2, e1 - 0.7, e1); B.col(d0, d1, f, h + 0.2, e0, e1); B.col(a, a + 0.22, f, 3.4, c0, c1)
    for c in (-0.2, 1.3): B.box("ri_black", 5.35, 5.80, f + 0.44, f + 0.50, c - 0.23, c + 0.23); B.box("ri_black", 5.78, 5.84, f + 0.55, f + 1.05, c - 0.22, c + 0.22); B.tube("ri_black", (5.58, f + 0.05, c), (5.58, f + 0.45, c), 0.03, 6); [B.tube("ri_black", (5.58, f + 0.06, c), (5.58 + 0.27 * math.cos(q), f + 0.03, c + 0.27 * math.sin(q)), 0.018, 4) for q in np.arange(0, 6.2, 1.2566)]
    planter(B, 7.0, 7.45, 5.05, 5.75, rng, 0.95); planter(B, 8.0, 8.4, 7.6, 10.4, rng, 0.95); planter(B, 0.5, 0.95, 3.0, 5.6, rng, 0.6); planter(B, 8.75, 9.2, 12.6, 13.4, rng, 0.5)
    # waiting corner: black frames, clear glass above a frosted band, dark sofas, television on a box
    p, q, r0, s0 = WAIT; top = 2.45
    def pane(a0, z0, a1, z1, n):
        flat = z0 == z1; o = 0.035
        for i in range(n + 1): x, z = a0 + (a1 - a0) * i / n, z0 + (z1 - z0) * i / n; B.box("ri_black", x - 0.04, x + 0.04, f, top, z - 0.04, z + 0.04, "y")
        for v0, v1 in ((f, f + 0.08), (top - 0.08, top)): B.box("ri_black", a0 - (0 if flat else o), a1 + (0 if flat else o), v0, v1, z0 - (o if flat else 0), z1 + (o if flat else 0))
        for v0, v1, m, z in ((f + 0.08, f + 0.88, "ri_frost", 0.004), (f + 0.88, top - 0.08, "ri_glass", 0.003)):
            for g in (-1, 1): N = (0, g) if flat else (g, 0); B.wall(m, a0 + N[0] * z, z0 + N[1] * z, a1 + N[0] * z, z1 + N[1] * z, v0, v1, N)
        B.col(a0 - 0.05, a1 + 0.05, f, top, z0 - 0.05, z1 + 0.05)
    pane(p, r0, q, r0, 5); pane(q, r0, q, s0, 5)
    def sofa(a0, a1, z0, z1, back):
        w = 0.18; b = dict(A=(a1 - w, a1, z0, z1), c=(a0, a1, z0, z0 + w), C=(a0, a1, z1 - w, z1))[back]; B.box("ri_leather", a0, a1, f + 0.10, f + 0.42, z0, z1); B.box("ri_black", a0 + 0.05, a1 - 0.05, f, f + 0.10, z0 + 0.05, z1 - 0.05, "yY"); B.box("ri_leather", b[0], b[1], f + 0.42, f + 0.88, b[2], b[3], "y"); B.col(a0, a1, f, f + 0.8, z0, z1)
    sofa(9.3, 11.4, r0 + 0.12, r0 + 0.95, "c"); sofa(q - 0.95, q - 0.12, 8.6, 10.8, "A"); sofa(9.6, 13.2, 12.75, 13.6, "C"); B.box("ri_black", 12.2, 13.3, f + 0.40, f + 0.45, r0 + 0.2, r0 + 0.9); [B.box("ri_black", x, x + 0.05, f, f + 0.4, z, z + 0.05, "yY") for x in (12.22, 13.23) for z in (r0 + 0.22, r0 + 0.83)]; B.col(12.2, 13.3, f, f + 0.45, r0 + 0.2, r0 + 0.9)
    B.box("ri_black", 13.75, 14.15, f, f + 1.0, r0 + 0.25, r0 + 0.65); B.box("ri_black", 13.55, 14.35, f + 1.02, f + 1.52, r0 + 0.42, r0 + 0.47); B.col(13.55, 14.35, f, f + 1.5, r0 + 0.2, r0 + 0.65)


def gym_in(B):
    """Ring, bikes, racks and mats, as far as they are seen from the reception and the waiting corner."""
    K = B.K; K.group = "rec_in_d"; f = 0.12; a0, a1, c0, c1, h = 10.4, 16.0, GYM2 + 0.42, GYM2 + 5.82, 1.0; rng = random.Random(8); B.box("ri_skirt", a0, a1, f, f + h, c0, c1, "yY"); B.flat("ri_canvas", a0, a1, c0, c1, f + h); B.col(a0, a1, f, f + h + 1.3, c0, c1)
    P = [(a0 + 0.35, c0 + 0.35, "ri_blue"), (a1 - 0.35, c0 + 0.35, "ri_white"), (a1 - 0.35, c1 - 0.35, "ri_red"), (a0 + 0.35, c1 - 0.35, "ri_white")]
    for (a, c, m), (b, d, _) in zip(P, P[1:] + P[:1]):
        B.cyl("ri_black", a, c, 0.05, f + h, f + h + 1.42, 8); B.box(m, a - 0.13, a + 0.13, f + h + 0.30, f + h + 1.40, c - 0.13, c + 0.13); [B.tube("ri_rope", (a, f + h + v, c), (b, f + h + v, d), 0.019, 6) for v in (0.42, 0.72, 1.02, 1.32)]
        for t in (0.33, 0.67): B.tube("ri_rope", (a + (b - a) * t, f + h + 0.42, c + (d - c) * t), (a + (b - a) * t, f + h + 1.32, c + (d - c) * t), 0.008, 4)
    def bike(a, c):
        T = lambda m, p, q, r, n=6: B.tube(m, (a + p[0], f + p[1], c + (p[2] if len(p) > 2 else 0)), (a + q[0], f + q[1], c + (q[2] if len(q) > 2 else 0)), r, n); n = 12; R = lambda i: (a + 0.38 + 0.23 * math.cos(2 * math.pi * i / n), f + 0.32 + 0.23 * math.sin(2 * math.pi * i / n))
        for x in (-0.45, 0.45): T("ri_black", (x, 0.04, -0.24), (x, 0.04, 0.24), 0.028)
        for u, v in (((-0.45, 0.06), (0.05, 0.42)), ((0.45, 0.06), (0.05, 0.42)), ((-0.05, 0.34), (-0.22, 0.92)), ((0.28, 0.30), (0.36, 1.05)), ((0.36, 1.05, -0.22), (0.36, 1.05, 0.22))): T("ri_black", u, v, 0.03, 5)
        for g in (-1, 1): B.poly("ri_steel", [(*R(i), c + 0.02 * g) for i in range(n)], (0, 0, g))
        B.box("ri_black", a - 0.36, a - 0.08, f + 0.92, f + 0.99, c - 0.08, c + 0.08); [T("ri_black", (0.36, 1.05, z), (0.58, 1.14, z), 0.018, 5) for z in (-0.2, 0.2)]; [T("ri_steel", (0.02, 0.36 + o, z), (0.02, 0.36 - o, z), 0.012, 4) for z, o in ((-0.1, 0.14), (0.1, -0.14))]
    for i in range(6): bike(18.3 + 0.85 * i, 6.1)
    B.col(17.8, 23.2, f, f + 1.0, 5.75, 6.45)
    g0 = GYM2 + 1.75
    for a in (18.5, 20.6, 22.7):
        [B.tube("ri_black", (a + x, f, c), (a + x, f + 2.3, c), 0.035, 5) for x in (0, 1.2) for c in (g0 - 1.2, g0 - 0.1)]; [B.tube("ri_black", (a, f + 2.3, c), (a + 1.2, f + 2.3, c), 0.035, 5) for c in (g0 - 1.2, g0 - 0.1)]; B.tube("ri_steel", (a - 0.45, f + 1.25, g0), (a + 1.65, f + 1.25, g0), 0.014, 6); B.col(a - 0.4, a + 1.6, f, f + 2.2, g0 - 1.25, g0 + 0.1)
        for x, m, r in ((-0.28, "ri_plate", 0.225), (-0.36, "ri_blue", 0.2), (1.46, "ri_plate", 0.225), (1.54, "ri_blue", 0.2)): B.tube(m, (a + x, f + 1.25, g0), (a + x + 0.05, f + 1.25, g0), r, 14); g = -1 if x < 0 else 1; B.poly(m, [(a + x + (0.05 if g > 0 else 0), f + 1.25 + r * math.sin(2 * math.pi * i / 14), g0 + r * math.cos(2 * math.pi * i / 14)) for i in range(14)], (g, 0, 0))
    for i in range(6):                                                                  # treadmills
        a = 17.8 + 1.3 * i; B.box("ri_black", a, a + 0.75, f + 0.12, f + 0.22, 9.2, 11.0); [B.box("ri_white", a + x, a + x + 0.08, f + 0.05, f + 0.3, 9.1, 11.05) for x in (0, 0.67)]; [B.tube("ri_black", (a + x, f + 0.2, 9.3), (a + x, f + 1.35, 9.15), 0.03, 5) for x in (0.05, 0.7)]; B.box("ri_black", a, a + 0.75, f + 1.2, f + 1.55, 9.05, 9.15); B.col(a, a + 0.75, f, f + 1.4, 9.0, 11.05)
    B.flat("ri_pad", 15.2, 22.5, 12.6, 16.6, f + 0.02); B.flat("ri_mint", 22.5, 26.5, 12.6, 16.6, f + 0.02)
    for a, m in ((23.6, "ri_red"), (24.6, "ri_pad")): B.cyl(m, a, 11.9, 0.17, f + 0.75, f + 1.95, 12); B.tube("ri_steel", (a, f + 1.95, 11.9), (a, RIB, 11.9), 0.012, 4)
    for v in (0.35, 0.65, 0.95): B.box("ri_steel", 26.6, 31.0, f + v, f + v + 0.04, 15.9, 16.3); [B.box("ri_black", 26.75 + 0.3 * i, 26.93 + 0.3 * i, f + v + 0.04, f + v + 0.16, 15.95, 16.25, "y") for i in range(14)]
    B.col(26.6, 31.0, f, f + 1.1, 15.8, 16.4)


def bowling(B):
    """Ten lanes that run away from the front, with the triangle masks above the pins (crfc2019_b.jpg) and the slot windows behind the players (May 2026)."""
    K = B.K; K.group = "rec_in"; f = 0.12; c0, c1 = -SIDE + 0.02, GYM2; a0, a1 = LANES; n = 10; o = a0 - 10.6; rng = random.Random(2); L = 1.065; gw = 0.235; y = f + 0.004; low = f - 0.05; narrow, wide = 0.04, 0.20; pair = 2 * (L + 2 * gw) + narrow + wide; s1 = c1 - 0.10; s0 = s1 - 5 * pair + narrow          # pairs of lanes share a ball return under a white cover
    B.flat("ri_carpet", 0.36, JOG, c0, GYMW, y); B.flat("ri_lane", JOG, a0, c0, c1, y); last = c0; Z = []
    for i in range(n):
        z = s0 + pair * (i // 2) + (gw if i % 2 == 0 else L + 3 * gw + wide); Z.append(z); (B.flat("ri_white", a0, a1 - 1.4, last + 0.03, z - gw - 0.03, f + 0.074) if i % 2 else None); B.flat("ri_lane", a0, a1, z, z + L, y); B.box("ri_cap", a0, a1, low, f + 0.07, last, z - gw, "y"); last = z + L + gw
        for q0, q1 in ((z - gw, z), (z + L, z + L + gw)): B.flat("ri_gutter", a0, a1, q0, q1, f + 0.001)
        for r in range(4):                                                           # the ten pins
            for j in range(r + 1): pa, pc = a1 - 1.05 + 0.264 * r, z + L / 2 + 0.305 * (j - r / 2); B.cyl("ri_white", pa, pc, 0.035, y, f + 0.12, 8, caps=False, r1=0.06); B.cyl("ri_white", pa, pc, 0.06, f + 0.12, f + 0.25, 8, caps=False, r1=0.024); B.cyl("ri_white", pa, pc, 0.028, f + 0.25, f + 0.38, 8, r1=0.024)
        for j in range(7): B.flat("ri_groove", a0 + 3.7 + 0.12 * abs(j - 3), a0 + 3.8 + 0.12 * abs(j - 3), z + 0.14 + 0.13 * j, z + 0.165 + 0.13 * j, f + 0.006); [B.flat("ri_groove", a, a + 0.03, z + 0.11 + 0.14 * j, z + 0.14 + 0.14 * j, f + 0.006) for a in (JOG + 0.35, 9.2, 11.7)]
    B.box("ri_cap", a0, a1, low, f + 0.07, last, c1, "y"); B.flat("ri_groove", a0 - 0.03, a0, c0, c1, f + 0.006); m0 = a1 - 1.35
    F = Face(K, (B.X - m0, 0, B.C), "X"); F.quad("ri_sheet", -s1 - 0.02, -s0 + 0.02, 1.05, 2.45, 0, UVS["masks"]); F.quad("ri_dark", -c1, -s1 - 0.02, 1.05, 2.45, 0); F.quad("ri_dark", -s0 + 0.02, -c0, 1.05, 2.45, 0); F.box("ri_black", -c1, -c0, 2.45, 2.55, -0.3, 0.02); B.wall("ri_dark", m0 + 0.02, c0, m0 + 0.02, c1, 2.5, RIB + 0.02, (-1, 0)); B.wall("ri_black", a1 + 0.35, c0, a1 + 0.35, c1, f, 1.2, (-1, 0)); B.flat("ri_black", m0, a1 + 0.35, c0, c1, 1.06, -1); B.flat("ri_gutter", a1, a1 + 0.35, c0, c1, f); B.box("utc_rec_lamp", a1 - 1.25, a1 - 1.15, 1.02, 1.055, c0 + 0.3, c1 - 0.3, "Y"); K.group = "rec_in_d"
    for c, g in ((-SIDE + 0.36, 1), (GYM2, -1)):                                          # short light strips in both side walls
        S = Face(K, (B.X, 0, B.C + c), "Z" if g > 0 else "z")
        for i in range(24): a = rng.uniform(9.6, m0 - 2.2); l = rng.uniform(0.5, 1.8); v = rng.choice((0.75, 1.0, 1.25, 1.5, 1.75, 2.0)); S.quad("utc_rec_glow", *((-a - l, -a) if g > 0 else (a, a + l)), v, v + 0.05, 0.006 + 0.0002 * i)
    B.wall("ri_dark", 9.0, -SIDE + 0.36, a1 + 0.35, -SIDE + 0.36, f, 2.6, (0, 1)); B.flat("ri_dark", 9.0, a1 + 0.35, -SIDE, -SIDE + 0.36, 2.6); B.wall("ri_dark", 9.0, -SIDE, 9.0, -SIDE + 0.36, f, 2.6, (-1, 0))
    A6, A8 = 6.7 + o, 8.75 + o
    for i in range(0, n, 2):                                                            # a ball return for each pair of lanes, white and red seats
        c = Z[i] + L + gw + wide / 2; q = [(A8 - 0.75 * math.cos(math.pi * t / 8), f + 0.02 + 0.78 * math.sin(math.pi * t / 8) ** 0.8) for t in range(9)]
        for (a, v), (b, w) in zip(q, q[1:]): B.poly("ri_cap", [(a, v, c - 0.23), (b, w, c - 0.23), (b, w, c + 0.23), (a, v, c + 0.23)], ((a + b) / 2 - A8, 0.6, 0), None, True)
        for z, g in ((c - 0.23, -1), (c + 0.23, 1)): B.poly("ri_cap", [(a, v, z) for a, v in q], (0, 0, g))
        B.box("ri_black", A6, A6 + 1.35, f + 0.44, f + 0.50, c - 0.27, c + 0.27); [B.box("ri_black", a, a + 0.06, f, f + 0.44, c - 0.05, c + 0.05, "yY") for a in (A6 + 0.15, A6 + 1.15)]; B.col(A6, A6 + 2.8, f, f + 0.8, c - 0.27, c + 0.27); [ball(B, rng.choice(("ri_ball_a", "ri_ball_b", "ri_ball_c")), A6 + 0.15 + 0.235 * j, f + 0.61, c - 0.12 + 0.24 * k, 0.109) for j in range(5) for k in (0, 1) if rng.random() < 0.6]
    for c in np.linspace(-15.95, GYMW - 1.83, n // 2):                                   # one row of seats for each pair, clear of the passage to the reception
        B.box("ri_white", 5.3, 5.9, f, f + 0.42, c - 1.0, c + 1.0, "y", top="ri_red"); B.box("ri_red", 5.3, 5.46, f + 0.42, f + 0.86, c - 1.0, c + 1.0, "y"); B.col(5.3, 5.9, f, f + 0.8, c - 1.0, c + 1.0)
    N = Face(K, (B.X, 0, B.C + GYMW), "z"); B.pic(N, "name", 4.62, 7.30, 1.05, 2.30, 0.015); [(B.box("ri_black", a, a + 0.12, RIB - 0.5, RIB - 0.38, c0, z), B.flat("utc_rec_soft", a + 0.02, a + 0.10, c0 + 0.3, z - 0.3, RIB - 0.375)) for a, z in ((5.0, GYMW), (10.2, c1), (15.4, c1), (20.6, c1), (25.8, c1))]
    for a in np.arange(2.0, m0 - 1, 3.4):
        for c in (-14.6, -9.9, -5.2, -1.6) if a > JOG else (-14.6, -9.9, -5.2): B.cyl("ri_black", a, c, 0.10, RIB - 0.28, RIB, 8); B.disc("utc_rec_lamp", a, c, 0.085, RIB - 0.282)
    B.col(a0 + 0.3, a1 + 0.4, f - 0.1, 2.5, c0, c1)                                             # nobody walks on the lanes


def rooms(K, X, C):
    """All rooms; called inside b_sports.recreation(), while heights count from the ground at the entrance."""
    pictures(); B = In(K, X, C); hall(B); stairs(B); rooms_below(B); coffers(B, 0.36, 33.0, GYM2 + 0.12, SIDE, (PART[0], WELL[1], WELL[2])); coffers(B, 0.36, JOG, GYMW + 0.12, GYM2 + 0.12); coffers(B, 0.36, JOG, -SIDE, GYMW); coffers(B, JOG, LANES[1] - 1.35, -SIDE, GYM2); ceiling_things(B); reception(B); gym_in(B); bowling(B)

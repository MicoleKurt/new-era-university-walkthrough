"""Inside of the UNLAD Trade Center: the three shops of the front row, Embrace Cafe, and the food yard laid for its guests.

The building has one floor. What the pictures show is built after them: the clothes rails, shelves and poster frames of Preloved Goods, the
white barber's room with its cone lamps and slatted counter, the orange shop with shoes on white shelves and shirts on black pipes, the
cafe's glass door, cooler, counter and purple menu board, the coffee stall with its three boards, the game and toy stalls and the barbecue.
Depth of the rooms, rear walls and dining tables of the cafe are estimates; its chairs follow the brand's house in Tagaytay.

EAT, VENDORS, QUEUE and INSIDE say where people sit and stand: (x, z, yaw[, height above the ground]), yaw as in docs/CONTRACT.md.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import look
from b_gate import F_BOLD, F_SERIF, _f, beam, block
from b_unlad import CAFE, FLOOR, GLASS, UNITS, XM, XR, ZN, ZS, badge, bx, chair, cloud, cup_logo, curve, leaf, put, script, spaced, tree_logo
from kit import Face
from parts import UV, col, picture, turned

INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
CLOTH = dict(black="#1d1e22", navy="#26314f", red="#a92b32", wine="#5d2230", pink="#d98a9c", rose="#c4576b", white="#e9e7e0", cream="#dccdae", grey="#8d9093", blue="#4f7db4", sky="#a9c3d8", denim="#465c78", green="#3d7356",
             olive="#77764a", mustard="#cfa03c", orange="#d5733a", brown="#6d4c38", purple="#665086", teal="#2f7f80")
for n, f, c, o in (
    ("utc_floor", "granite", "#cdc8bd", dict(dirt=0.25)), ("utc_dark", "granite", "#46484a", dict(dirt=0.2)), ("utc_ceiling", "smooth", "#e9e7e0", dict(dirt=0.15, streak=0.0)), ("utc_white", "smooth", "#e8e7e1", dict(dirt=0.25, streak=0.06)),
    ("utc_mint", "smooth", "#c5d6b3", dict(dirt=0.25, streak=0.06)), ("utc_orange", "smooth", "#d97b32", dict(dirt=0.25, streak=0.06)), ("utc_golden", "smooth", "#e5a653", dict(dirt=0.25, streak=0.06)), ("utc_grey", "smooth", "#cbc9c2", dict(dirt=0.3, streak=0.08)),
    ("utc_ply", "wood", "#d8a868", dict(keep=0.35, dirt=0.2)), ("utc_oak", "wood", "#dcb98a", dict(keep=0.35, dirt=0.2)), ("utc_board", "plastic", "#efeee8", dict(dirt=0.15)), ("utc_black", "metal", "#1c1c1f", dict(dirt=0.2)), ("utc_steel", "steel", "#c6c9cb", {}),
    ("utc_mirror", "mirror", "#e9eeee", {}), ("utc_lamp", "light", "#fff3df", dict(power=17.0)), ("utc_tube", "light", "#f3f7ff", dict(power=24.0)), ("utc_screen", "glass", "#0b0d10", {}), ("utc_leather", "plastic", "#1b1b1d", dict(dirt=0.15)), ("utc_skin", "plastic", "#cbb49c", {}),
    ("utc_laminate", "plastic", "#cdb796", dict(dirt=0.25)), ("utc_brown", "metal", "#3d2d2d", dict(dirt=0.4)), ("utc_panel", "metal", "#e8ebe4", dict(dirt=0.35, streak=0.3)), ("utc_brass", "metal", "#a8793f", {}), ("utc_paper", "plastic", "#f1efe8", {}), ("utc_kraft", "plastic", "#d3b182", {}),
    ("utc_rattan", "wood", "#b98a4e", dict(keep=0.35, dirt=0.3)), ("utc_plate", "plastic", "#edecea", {}), ("utc_cupclear", "plastic", "#cfd9dc", {}), ("utc_red", "plastic", "#b5282c", {}), ("utc_label", "plastic", "#3f9fc4", {}), ("utc_leafy", "plastic", "#4c7f35", {}), ("utc_soil", "soil", "#5a4636", {}),
    ("food_rice", "plastic", "#f1eee3", {}), ("food_meat", "plastic", "#8a3a1c", {}), ("food_glaze", "plastic", "#b5602a", {}), ("food_char", "plastic", "#4a2317", {}), ("food_green", "plastic", "#5f8a35", {}), ("food_noodle", "plastic", "#d8a64a", {}), ("food_bread", "plastic", "#c98a45", {}), ("food_crust", "plastic", "#9a5f2a", {}),
    ("food_cream", "plastic", "#f0e3c4", {}), ("food_berry", "plastic", "#8f1f3a", {}), ("food_tea", "plastic", "#a9581f", {}), ("food_coffee", "plastic", "#2c1b13", {}), ("toy_pink", "plastic", "#e069a8", {}), ("toy_yellow", "plastic", "#f0b83a", {}), ("toy_blue", "plastic", "#3f8fd0", {}), ("toy_green", "plastic", "#6bbf59", {}),
    *((f"cl_{k}", "fabric", c, dict(dirt=0.05, streak=0.0)) for k, c in CLOTH.items()),
): look.define(n, f, c, **o)

# ------------------------------------------------------------------ pictures, packed into three sheets
UVS = {}


def sheet(name, items, side, roughness=0.5):
    """Packs pictures into one square sheet and remembers where each of them lies."""
    im = Image.new("RGB", (side, side), "#b8b8b4"); x = y = row = 0; g = 6
    for k, q in sorted(items.items(), key=lambda t: -t[1].height):
        if x + q.width + g > side: x, y, row = 0, y + row + g, 0
        assert y + q.height <= side, (name, k, y + q.height); big = Image.new("RGB", (q.width + 4, q.height + 4)); big.paste(q.resize(big.size)); im.paste(big, (x, y)); im.paste(q, (x + 2, y + 2)); a, b, c, d = (x + 2.5) / side, 1 - (y + q.height + 1.5) / side, (x + q.width + 1.5) / side, 1 - (y + 2.5) / side
        UVS[k] = (name, [(a, b), (c, b), (c, d), (a, d)]); x += q.width + g; row = max(row, q.height)
    look.define(name, "image", image=picture(name, im), roughness=roughness)


def shot_of(face, key, u0, u1, v0, v1, d=0.0, back=False):
    """A picture of a sheet on a wall frame; `back` shows it from behind the frame's front."""
    m, uv = UVS[key]; n = -1 if back else 1; p = [face.p(u0, v0, d), face.p(u1, v0, d), face.p(u1, v1, d), face.p(u0, v1, d)]; face.k.poly(m, p, (face.n[0] * n, 0, face.n[1] * n), [uv[i] for i in ((1, 0, 3, 2) if back else (0, 1, 2, 3))])


def greek(d, x, y, w, n, step, col_, th=3, seed=1, last=0.6):
    """Lines of small print that cannot be read in the photographs either."""
    r = np.random.default_rng(seed)
    for i in range(n):
        a = x
        while a < x + w * (last if i == n - 1 else 1): b = a + r.uniform(8, 26); d.line([(a, y + i * step), (min(b, x + w), y + i * step)], fill=col_, width=th); a = b + r.uniform(4, 8)


def fit(s, font, w, h, fill, bg):
    """Text stretched to exactly w x h pixels, as a picture on `bg`."""
    t = Image.new("L", (3000, 500), 0); ImageDraw.Draw(t).text((40, 380), s, font=_f(300, font), fill=255, anchor="ls"); t = t.crop(t.getbbox()).resize((w, h), Image.LANCZOS); im = Image.new("RGB", (w, h), bg); im.paste(fill, (0, 0), t); return im


def figure(d, x, y, h, c):
    """The reaching figure of the UNLAD mark."""
    k = h / 100; d.ellipse([x + 12 * k, y, x + 34 * k, y + 22 * k], fill=c); d.polygon([(x + 14 * k, y + 26 * k), (x + 36 * k, y + 26 * k), (x + 62 * k, y - 16 * k), (x + 42 * k, y + 46 * k), (x + 56 * k, y + 98 * k), (x + 28 * k, y + 72 * k), (x, y + 98 * k), (x + 16 * k, y + 52 * k)], fill=c)


def photo(w, h, base, spots, seed):
    """Soft blots of colour that read as a printed photograph from a step away."""
    rng = np.random.default_rng(seed); a = np.ones((h, w, 3), np.float32) * np.array(base, np.float32); Y, X = np.mgrid[0:h, 0:w].astype(np.float32); X /= w; Y /= h
    for x, y, rx, ry, c in spots: m = np.exp(-(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2) ** 2)[..., None]; a = a * (1 - m) + np.array(c, np.float32) * m
    a *= (0.88 + 0.24 * cloud((h, w), ((6, 6), (18, 18), (50, 50)), rng))[..., None]; return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))


def poster_unlad():
    """Framed poster on the glass of Officially UNLAD, after g1.jpg. The square code is only a pattern."""
    W, H = 420, 600; im = Image.new("RGB", (W, H), "#f2f4ef"); d = ImageDraw.Draw(im); d.polygon([(250, 0), (W, 0), (W, 90), (330, 40)], fill="#2f7d55"); im.paste(tree_logo(120, "#f2f4ef"), (92, 48)); figure(d, 42, 66, 92, "#c5333a"); im.paste(fit("UNLAD", F_SERIF, 176, 50, "#b8323a", "#f2f4ef"), (222, 66)); d.text((224, 146), "INTERNATIONAL", font=_f(18, F_SERIF), fill="#d08a34", anchor="ls")
    d.rectangle([110, 182, 330, 194], fill="#2f7d55"); d.rectangle([0, 206, W, 446], fill="#c93a40")
    for i in range(5): c = 52 + i * 79; d.ellipse([c - 31, 224, c + 31, 286], fill="#f3efe6"); d.ellipse([c - 12, 242, c + 12, 268], outline=("#2f7d55", "#c93a40", "#d08a34")[i % 3], width=5)
    r = np.random.default_rng(4); q = 148
    d.rectangle([26, 306, 26 + q, 306 + q], fill="#f3f1ea"); [d.rectangle([36 + i * 8, 316 + j * 8, 43 + i * 8, 323 + j * 8], fill="#3a3a3c") for i in range(16) for j in range(16) if r.random() < 0.48]
    for a, b in ((36, 316), (124, 316), (36, 404)): d.rectangle([a, b, a + 36, b + 36], fill="#3a3a3c"); d.rectangle([a + 6, b + 6, a + 30, b + 30], fill="#f3f1ea"); d.rectangle([a + 12, b + 12, a + 24, b + 24], fill="#3a3a3c")
    greek(d, 196, 324, 200, 7, 17, "#f0c9c4", 6, 3); greek(d, 26, 474, 170, 4, 14, "#8b908c", 4, 5); greek(d, 226, 474, 170, 4, 14, "#8b908c", 4, 6)
    for i in range(4): d.ellipse([28 + i * 30, 544, 50 + i * 30, 566], fill="#2f7d55")
    d.polygon([(0, 580), (W, 560), (W, H), (0, H)], fill="#2f7d55"); return im


def poster_sell():
    """Poster of the Goodwill shop: a dark picture above, the red call below, as far as unlad_net25.jpg shows it."""
    W, H = 420, 600; im = Image.new("RGB", (W, H), "#edf0ee"); im.paste(photo(W, 272, (58, 58, 78), ((0.52, 0.55, 0.22, 0.40, (120, 104, 112)), (0.50, 0.42, 0.10, 0.16, (178, 142, 126)), (0.52, 0.16, 0.22, 0.16, (30, 26, 32)), (0.10, 0.6, 0.12, 0.5, (40, 44, 66)), (0.92, 0.5, 0.12, 0.5, (90, 84, 110))), 3), (0, 0)); d = ImageDraw.Draw(im)
    m = script("rescued", 34, 0.16) if False else None; d.text((W // 2, 206), "Preloved", font=_f(58, "/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf"), fill="#dfe6ea", anchor="mm")
    for i, t in enumerate(("SELL YOUR", "PRELOVED ITEMS", "AND EARN")): d.text((W // 2, 314 + i * 48), t, font=_f(41 if i != 1 else 37, INTER % "ExtraBold"), fill="#a8434a", anchor="mm")
    greek(d, 60, 452, 300, 2, 20, "#8f9798", 5, 9); e = spaced(d, (62, 536), "UNLAD", _f(28, F_SERIF), "#2f7d55", 2); figure(d, e + 6, 510, 26, "#c5333a"); spaced(d, (e + 28, 536), "GOODWILL", _f(28, F_SERIF), "#2f7d55", 2); greek(d, 110, 562, 200, 1, 10, "#9aa3a0", 4, 2, 1.0); return im


def poster_info():
    """The second frame in the same window: a dense printed text. Only the word IS of its red heading is legible."""
    W, H = 420, 600; im = Image.new("RGB", (W, H), "#eef0ee"); d = ImageDraw.Draw(im); d.text((W // 2, 62), "WHAT IS", font=_f(50, INTER % "ExtraBold"), fill="#b13a3c", anchor="mm"); d.text((W // 2, 112), "PRELOVED?", font=_f(46, INTER % "ExtraBold"), fill="#b13a3c", anchor="mm"); im.paste(photo(330, 150, (150, 160, 158), ((0.3, 0.5, 0.2, 0.4, (96, 104, 124)), (0.7, 0.5, 0.2, 0.4, (176, 118, 106))), 8), (45, 156))
    greek(d, 45, 338, 330, 10, 19, "#7f8788", 6, 21); d.rectangle([0, 552, W, H], fill="#2f7d55"); greek(d, 100, 576, 220, 1, 10, "#dfe9e2", 5, 7, 1.0); return im


def poster_hair():
    """Dark green poster in the window of Haircuts by UNLAD."""
    W, H = 420, 600; im = Image.new("RGB", (W, H), "#17543f"); d = ImageDraw.Draw(im); im.paste(tree_logo(96, "#17543f").point(lambda v: min(255, int(v * 1.25))), (26, 28)); badge_ = Image.new("RGB", (96, 96), "#17543f"); b = ImageDraw.Draw(badge_); b.ellipse([4, 4, 92, 92], outline="#dfe9e0", width=4); b.rectangle([45, 30, 51, 70], fill="#dfe9e0"); [b.ellipse([48 + 26 * math.cos(q) - 8, 34 + 16 * math.sin(q) - 8, 48 + 26 * math.cos(q) + 8, 34 + 16 * math.sin(q) + 8], fill="#dfe9e0") for q in np.linspace(math.pi, 2 * math.pi, 5)]; im.paste(badge_, (26, 28))
    greek(d, 142, 58, 220, 2, 26, "#cfe0d3", 9, 2); put(im, script("Haircuts", 40), 60, 232, "#eef3ea", 300, 84); d.line([(60, 262), (360, 250)], fill="#7fc3a0", width=6)
    for i in range(7): greek(d, 46, 312 + i * 30, 190, 1, 10, "#bcd6c5", 7, 30 + i, 0.9); d.line([(320, 312 + i * 30), (372, 312 + i * 30)], fill="#e7d9a6", width=8)
    d.rectangle([0, 548, W, H], fill="#0f3f2f"); greek(d, 80, 574, 260, 1, 10, "#a9c8b6", 5, 4, 1.0); return im


def pizza(r, seed, kind):
    """A pizza seen from above."""
    S = int(r * 2 + 6); im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S / 2; rng = np.random.default_rng(seed); d.ellipse([c - r, c - r, c + r, c + r], fill="#e8dccb"); d.ellipse([c - r * .97, c - r * .97, c + r * .97, c + r * .97], fill="#c98f52"); d.ellipse([c - r * .86, c - r * .86, c + r * .86, c + r * .86], fill=dict(green="#e6dcae", red="#dd8a5e", meat="#e0b87a")[kind])
    n = dict(green=70, red=90, meat=46)[kind]
    for _ in range(n):
        a, q = rng.uniform(0, 6.28), r * .80 * math.sqrt(rng.random()); x, y = c + q * math.cos(a), c + q * math.sin(a); s = r * (rng.uniform(.05, .09) if kind != "meat" else rng.uniform(.10, .13)); fill = {"green": ("#7fa04a", "#c9c07a", "#f2ead0", "#5f8038"), "red": ("#c64a34", "#e9a58a", "#f0d9b0", "#a83a28"), "meat": ("#9a3a24", "#b04a2c", "#7f2c1c")}[kind][rng.integers(4 if kind != "meat" else 3)]; d.ellipse([x - s, y - s, x + s, y + s], fill=fill)
    return im


def menu_embrace():
    """The cafe's tall board beside its door: pizzas on purple, classics and sandwiches on white. Prices as in the picture."""
    W, H = 460, 1000; Y = np.linspace(0, 1, H)[:, None, None]; X = np.linspace(0, 1, W)[None, :, None]; a = np.array([214, 118, 188]) * (1 - Y) + np.array([166, 56, 146]) * Y + 14 * (X - .5); im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); im.paste(fit("PIZZA", INTER % "ExtraBold", 150, 54, "#fbf3f8", "#d277ba"), (52, 40))
    for i, (k, x) in enumerate((("green", 122), ("red", 336))): p = pizza(92, 3 + i, k); im.paste(p, (x - 95, 128), p); d.rectangle([x - 82, 334, x + 82, 392], fill="#ee8a55"); d.text((x, 352), "349", font=_f(30, INTER % "Bold"), fill="#fdf4ee", anchor="mm"); greek(d, x - 62, 378, 124, 1, 9, "#8f4a86", 5, 40 + i, 1.0)
    d.text((40, 424), "PREMIUM PIZZA", font=_f(26, INTER % "Bold"), fill="#fbf3f8", anchor="lm")
    for i, x in enumerate((122, 336)): d.rectangle([x - 100, 446, x + 100, 704], fill="#ee8443"); p = pizza(82, 9 + i, ("red", "meat")[i]); im.paste(p, (x - 85, 462), p); d.text((x, 656), ("365", "385")[i], font=_f(32, INTER % "Bold"), fill="#fdf4ee", anchor="mm"); greek(d, x - 70, 684, 140, 1, 9, "#9a4f38", 5, 50 + i, 1.0)
    d.rectangle([0, 722, W, H], fill="#f3f1f3"); im.paste(fit("EMBRACE", INTER % "ExtraBold", 210, 42, "#de6f33", "#f3f1f3"), (34, 744)); d.text((262, 784), "Classics", font=_f(38, "/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf"), fill="#e07a45", anchor="ls")
    for i, (w, p) in enumerate(((150, "189"), (120, "139"), (210, "189"), (90, "249"), (160, "69"))): greek(d, 40, 812 + i * 20, w, 1, 9, "#8d5c8a", 6, 60 + i, 1.0); d.text((330, 812 + i * 20), p, font=_f(16, INTER % "SemiBold"), fill="#7a4a78", anchor="lm")
    im.paste(fit("SANDWICHES", INTER % "ExtraBold", 230, 36, "#de6f33", "#f3f1f3"), (34, 922)); d.text((276, 958), "& Wraps", font=_f(34, "/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf"), fill="#e07a45", anchor="ls"); return im


def pizza_box():
    """Printed lid of the cafe's pizza box."""
    W, H = 420, 420; im = Image.new("RGB", (W, H), "#e3cfa6"); d = ImageDraw.Draw(im); rng = np.random.default_rng(5)
    for _ in range(9): x, y, r = rng.uniform(20, 400), rng.uniform(20, 400), rng.uniform(26, 50); [d.ellipse([x - q, y - q, x + q, y + q], outline="#dcb87c", width=3) for q in (r, r * .6)]
    d.pieslice([82, 30, 338, 286], 180, 360, fill="#ecab33"); [d.line([(210, 158), (210 + 130 * math.cos(q), 158 + 130 * math.sin(q))], fill="#e3cfa6", width=5) for q in np.radians((225, 270, 315))]
    for q in np.radians((200, 246, 293, 338)):
        for r_ in (62, 104): x, y = 210 + r_ * math.cos(q), 158 + r_ * math.sin(q); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill="#a83a8a"); d.ellipse([x + 9, y + 6, x + 24, y + 14], fill="#5f8a45")
    d.ellipse([336, 26, 404, 94], fill="#ecb861"); m = cup_logo(52); im.paste(m, (344, 32), m); f = _f(30, INTER % "Medium"); d.text((84, 190), "em", font=f, fill="#6f9c33", anchor="ls"); x = 84 + d.textlength("em", font=f); d.text((x, 190), "brace", font=f, fill="#e08a3a", anchor="ls"); put(im, script("cafe", 18, 0.17, accent=True), x + d.textlength("brace", font=f) + 3, 200, "#a83a8a")
    im.paste(fit("PIZZA", INTER % "ExtraBold", 232, 128, "#a83a8a", "#e3cfa6"), (94, 212)); return im


def cafe_mark(d, x, y, s, c, name=True):
    """Arched emblem of the coffee stall. The second line of its name is too small to read in the photograph."""
    d.rounded_rectangle([x - .20 * s, y - .40 * s, x + .20 * s, y + .40 * s], radius=.20 * s, outline=c, width=max(2, int(.035 * s))); d.rounded_rectangle([x - .13 * s, y + .02 * s, x + .13 * s, y + .33 * s], radius=.05 * s, outline=c, width=max(2, int(.03 * s))); d.ellipse([x - .055 * s, y + .12 * s, x + .055 * s, y + .23 * s], outline=c, width=max(2, int(.03 * s)))
    for q in np.radians((205, 237, 270, 303, 335)): d.line([(x + .07 * s * math.cos(q), y - .04 * s + .07 * s * math.sin(q)), (x + .165 * s * math.cos(q), y - .07 * s + .22 * s * math.sin(q))], fill=c, width=max(2, int(.03 * s)))
    if name: d.text((x, y + .60 * s), "CAFE", font=_f(int(.24 * s), INTER % "SemiBold"), fill=c, anchor="mm"); d.line([(x - .36 * s, y + .76 * s), (x + .36 * s, y + .76 * s)], fill=c, width=2)


def beans(d, box_, n, seed, r=(5, 13)):
    rng = np.random.default_rng(seed)
    for _ in range(n): x, y, q, t = rng.uniform(box_[0], box_[2]), rng.uniform(box_[1], box_[3]), rng.uniform(*r), rng.uniform(0, 3.14); p = [(x + q * math.cos(a) * math.cos(t) - q * .68 * math.sin(a) * math.sin(t), y + q * math.cos(a) * math.sin(t) + q * .68 * math.sin(a) * math.cos(t)) for a in np.linspace(0, 6.28, 12, False)]; d.polygon(p, fill=("#5a3324", "#43241a", "#6e4330")[rng.integers(3)]); d.line([(x - q * .7 * math.cos(t), y - q * .7 * math.sin(t)), (x + q * .7 * math.cos(t), y + q * .7 * math.sin(t))], fill="#2c1610", width=2)


def menu_iced():
    """Left board of the coffee stall (g2.jpg): iced coffee, non coffee, fruit soda, add ons with their prices."""
    W, H = 470, 720; im = Image.new("RGB", (W, H), "#dde1e4"); d = ImageDraw.Draw(im); k = "#33363a"; [d.line([(0, y), (W, y + 3)], fill="#d6dbde", width=2) for y in range(0, H, 23)]
    d.pieslice([-80, -70, 130, 130], 0, 90, fill="#4b3226"); d.ellipse([64, 26, 104, 66], fill="#e9e1d6"); d.ellipse([71, 33, 97, 59], fill="#4a2a1c"); beans(d, (360, 10, 460, 100), 9, 2, (4, 7)); cafe_mark(d, 236, 58, 84, "#4a5a3e"); f, g = _f(19, INTER % "SemiBold"), _f(11, INTER % "Medium")
    d.text((106, 186), "Iced Coffee", font=f, fill=k, anchor="mm"); d.text((346, 168), "Non Coffee", font=f, fill=k, anchor="mm")
    L = (("Spanish Latte", 59, 79, 89), ("Caramel Macchiato", 59, 79, 89), ("Vanilla Latte", 59, 79, 89), ("Mocha", 59, 79, 89), ("Dark Mocha", 65, 85, 95), ("Dulce de Leche Latte", 65, 85, 95), ("Ube Latte", 75, 89, 99), ("Americano", 50, 69, 79), ("Biscoff Latte", 75, 89, 99), ("Matcha Espresso", 80, 95, 105), ("Latte", 55, 75, 85))
    R_ = (("Matcha Latte", 80, 89, 99), ("Choco Matcha", 85, 95, 105), ("Cookies and Cream", 60, 79, 90), ("Chocolate", 59, 75, 85), ("Dark Chocolate", 59, 75, 85), ("Taro", 59, 75, 85), ("Choco Vanilla", 59, 79, 89), ("Strawberry Milk", 80, 89, 99), ("Blueberry Milk", 80, 89, 99), ("Mixed Berries Milk", 80, 90, 100), ("Choco Malt", 65, 85, 95), ("Vanilla Milk", 59, 75, 85))
    for x, y, rows in ((14, 232, L), (246, 214, R_)):
        for j, t in enumerate(("Small", "Medium", "Large")): d.text((x + 118 + j * 40, y - 16), t, font=_f(9, INTER % "Medium"), fill=k, anchor="mm")
        for i, r in enumerate(rows): d.text((x, y + i * 16), r[0], font=g, fill=k, anchor="lm"); [d.text((x + 118 + j * 40, y + i * 16), str(v), font=g, fill=k, anchor="mm") for j, v in enumerate(r[1:])]
    d.text((236, 446), "Fruit Soda", font=f, fill=k, anchor="mm")
    for i, t in enumerate(("Strawberry", "Blueberry", "Mixedberries", "Green Apple", "Lychee")): d.text((130, 478 + i * 16), t, font=g, fill=k, anchor="lm"); [d.text((238 + j * 44, 478 + i * 16), str(v), font=g, fill=k, anchor="mm") for j, v in enumerate((45, 60, 70))]
    d.text((236, 572), "Add ons", font=f, fill=k, anchor="mm"); [(d.text((150, 594 + i * 15), t, font=g, fill=k, anchor="lm"), d.text((290, 594 + i * 15), v, font=g, fill=k, anchor="mm")) for i, (t, v) in enumerate((("Espresso", "15"), ("Caramel Drizzle", "15"), ("Condense", "15"), ("Biscoff Spread", "30")))]; beans(d, (70, 660, 400, 712), 42, 5, (9, 15)); return im


def drink(im, x, y, s, bands):
    """Clear cup with a flat lid, filled in soft bands of colour from top to bottom."""
    w0, w1, h = .30 * s, .22 * s, .80 * s; S = im.size; m = Image.new("L", S, 0); ImageDraw.Draw(m).polygon([(x - w0, y - h / 2), (x + w0, y - h / 2), (x + w1, y + h / 2), (x - w1, y + h / 2)], fill=255); Y = np.clip((np.arange(S[1]) - (y - h / 2)) / h, 0, 1); c = np.array([[int(v[i : i + 2], 16) for i in (1, 3, 5)] for v in bands], float); t = np.linspace(0, 1, len(bands)); rng = np.random.default_rng(int(x + y)); q = np.stack([np.interp(Y, t, c[:, i]) for i in range(3)], 1)[:, None, :] * (0.86 + 0.3 * cloud(S[::-1], ((20, 20), (60, 60)), rng))[..., None]
    im.paste(Image.fromarray(np.clip(q, 0, 255).astype(np.uint8)), (0, 0), m); d = ImageDraw.Draw(im); d.rounded_rectangle([x - w0 * 1.16, y - h / 2 - .085 * s, x + w0 * 1.16, y - h / 2 + .02 * s], radius=.03 * s, fill="#4d6076"); cafe_mark(d, x, y - .02 * s, .52 * s, "#eef0ec")


def menu_fusion():
    """Middle board: eight fusion drinks."""
    W, H = 470, 720; im = Image.new("RGB", (W, H), "#d3dde1"); d = ImageDraw.Draw(im); cafe_mark(d, 236, 46, 84, "#8a7440", False); s = "FUSION"; f = _f(56, INTER % "ExtraBoldItalic")
    for i, ch in enumerate(s): a = math.radians(-34 + 68 * i / 5); t = Image.new("L", (90, 90), 0); ImageDraw.Draw(t).text((45, 45), ch, font=f, fill=255, anchor="mm"); t = t.rotate(-math.degrees(a) * .9, Image.BICUBIC); p = (int(236 + 190 * math.sin(a) - 45), int(300 - 190 * math.cos(a) - 45)); im.paste("#7d6f66", (p[0] + 4, p[1] + 3), t); im.paste("#f4f5f3", p, t)
    d.text((238, 172), "SERIES", font=_f(34, INTER % "ExtraBoldItalic"), fill="#7d6f66", anchor="mm"); d.text((235, 170), "SERIES", font=_f(34, INTER % "ExtraBoldItalic"), fill="#f4f5f3", anchor="mm")
    M = ((98, 262, "UBE LATTE", 89, 99, ("#7a5236", "#c79a74", "#d9d6dc", "#4a5fc0")), (236, 262, "STRAWBERRY\nMACCHIATO", 115, 125, ("#8a4a34", "#d9908c", "#e8c0bc", "#c8343c")), (374, 262, "OREO LATTE", 115, 125, ("#8a5232", "#c89668", "#dfd6cc", "#7f9098")), (98, 436, "BISCOFF OREO\nMILK", 115, 125, ("#a8622a", "#e8d9bc", "#c98a3c", "#a8622a")), (236, 436, "MATCHA\nMILO", 115, 125, ("#b9c98a", "#cfdc9a", "#8fae4c", "#5c4a24")), (374, 436, "BLACK\nFOREST", 115, 125, ("#4a2018", "#9a3038", "#e0c4bc", "#8a1c2c")), (140, 610, "STRAWBERRY\nMATCHA", 115, 125, ("#8fc04c", "#b8d47c", "#d9524c", "#c02c34")), (322, 610, "MATCHA\nOREO", 115, 125, ("#d3d9c0", "#c3dc8a", "#8fc64c", "#5fa030")))
    for x, y, t, a, b, bands in M: drink(im, x, y, 122, bands); d = ImageDraw.Draw(im); n = t.count("\n") + 2; d.rounded_rectangle([x - 6, y + 26, x + 74, y + 30 + 14 * n], 8, fill="#b9c4c8"); d.multiline_text((x + 34, y + 28 + 7 * n), f"{t}\nM-{a} L-{b}", font=_f(11, INTER % "ExtraBoldItalic"), fill="#23262a", anchor="mm", align="center", spacing=2)
    return im


def menu_hot():
    """Right board: hot coffee and non coffee."""
    W, H = 470, 720; im = Image.new("RGB", (W, H), "#e3e4ea"); d = ImageDraw.Draw(im); k, q = "#3a3338", "#5c4a4c"; beans(d, (30, 20, 110, 70), 4, 3, (14, 22)); d.ellipse([380, -30, 520, 90], fill="#6b4038"); cafe_mark(d, 232, 42, 84, "#5a4a40", False)
    d.text((250, 128), "HOT", font=_f(66, INTER % "Bold"), fill=q, anchor="mm"); d.text((250, 196), "COFFEE", font=_f(66, INTER % "Bold"), fill=q, anchor="mm"); d.ellipse([8, 262, 142, 396], fill="#c9d2da"); d.ellipse([30, 284, 120, 374], fill="#eceef0"); d.ellipse([40, 294, 110, 364], fill="#33241c"); d.polygon(curve([(-10, 170), (50, 236), (84, 290), (72, 304), (30, 262), (-10, 226)]), fill="#d9a184"); d.polygon(curve([(-10, 410), (40, 392), (66, 372), (74, 384), (44, 412), (-10, 444)]), fill="#d9a184")
    d.ellipse([360, 380, 520, 540], fill="#c4cbd6"); d.ellipse([386, 404, 500, 518], fill="#eeeef0"); d.ellipse([396, 414, 490, 508], fill="#a8693c"); [d.line(curve([(443, 498 - i * 14), (420 + i * 3, 478 - i * 14), (414 + i * 5, 456 - i * 12)], 6, False), fill="#efe0c8", width=5) for i in range(4)]; [d.line(curve([(443, 498 - i * 14), (466 - i * 3, 478 - i * 14), (472 - i * 5, 456 - i * 12)], 6, False), fill="#efe0c8", width=5) for i in range(4)]
    f = _f(15, INTER % "SemiBold")
    for y, t, rows in ((262, "COFFEE", (("BISCOFF LATTE", 110), ("LATTE", 75), ("MOCHA", 95), ("DARK MOCHA", 95), ("CARAMEL MACCHIATO", 100), ("AMERICANO", 70), ("SPANISH LATTE", 100))), (486, "NON COFFEE", (("BISCOFF MILK", 100), ("MATCHA LATTE", 100), ("CHOCOLATE", 80), ("DARK CHOCO", 80), ("VANILLA MILK", 65)))):
        d.text((236, y), t, font=_f(30, INTER % "Bold"), fill=k, anchor="mm"); [(d.text((156, y + 34 + i * 19), a, font=f, fill=k, anchor="lm"), d.text((372, y + 34 + i * 19), str(b), font=f, fill=k, anchor="mm")) for i, (a, b) in enumerate(rows)]
    beans(d, (10, 560, 170, 712), 26, 8, (3, 9)); beans(d, (210, 640, 460, 712), 46, 9, (3, 8)); return im


def banner_ball():
    """Printed cloth of the game stall. Its first letter is folded round the corner of the counter."""
    W, H = 900, 210; X = np.linspace(0, 1, W)[None, :, None]; Y = np.linspace(0, 1, H)[:, None, None]; a = np.array([48, 100, 176]) * (1 - Y) + np.array([66, 62, 130]) * Y + np.array([60, 0, 50]) * np.clip(Y - .72, 0, 1) * (1 - np.abs(X - .55) * 1.4); im = Image.fromarray(np.clip(np.broadcast_to(a, (H, W, 3)), 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); d.rectangle([14, 20, W - 34, H - 22], outline="#7fa8d8", width=4)
    im2 = fit("SHOOT THE BALL", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 806, 92, "#e9e6ee", "#000000"); m = im2.convert("L").point(lambda v: 255 if v > 90 else 0); im.paste("#e9e6ee", (24, 60), m); d.polygon([(W - 16, 150), (W, 110), (W, 150)], fill="#e9e6ee"); return im


def patterns():
    """Cloth prints for clothes that are not of one colour."""
    n = 250; out = {}; rng = np.random.default_rng(7); Y, X = np.mgrid[0:n, 0:n].astype(np.float32)
    def flat(c): return np.ones((n, n, 3), np.float32) * np.array(look_rgb(c), np.float32)
    a = flat("#e9e7e0"); a[(X % 25) < 9] = look_rgb("#c4576b"); out["stripe_rose"] = a; a = flat("#26314f"); a[(Y % 30) < 8] = look_rgb("#e9e7e0"); out["stripe_navy"] = a
    a = flat("#a92b32"); k = (X % 50 < 20).astype(np.float32) + (Y % 50 < 20); a *= (1 - 0.32 * k)[..., None]; a[(X % 50 > 33) & (X % 50 < 36)] = look_rgb("#dccdae"); a[(Y % 50 > 33) & (Y % 50 < 36)] = look_rgb("#dccdae"); out["plaid"] = a
    a = flat("#5d7694"); a *= (0.8 + 0.4 * cloud((n, n), ((6, 6), (60, 60), (125, 125)), rng))[..., None]; a[(X % 125 > 60) & (X % 125 < 62)] = look_rgb("#c99a4a"); out["denim"] = a
    for name, base, cols, m in (("floral", "#e6dcc8", ("#c4576b", "#d98a4a", "#6b8f4e"), 90), ("batik", "#5d2230", ("#d9a24a", "#e9d9b4", "#a92b32"), 120), ("dots", "#1d1e22", ("#e9e7e0", "#e9e7e0", "#d98a9c"), 110), ("tropic", "#2f7f80", ("#e8e0b8", "#e0784a", "#a9c35a"), 80)):
        im = Image.new("RGB", (n, n), base); d = ImageDraw.Draw(im)
        for _ in range(m): x, y, r = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(5, 13) if name != "dots" else 5; c = cols[rng.integers(3)]; [d.ellipse([x + r * .8 * math.cos(q) - r * .55, y + r * .8 * math.sin(q) - r * .55, x + r * .8 * math.cos(q) + r * .55, y + r * .8 * math.sin(q) + r * .55], fill=c) for q in np.linspace(0, 6.28, 5, False)] if name != "dots" else d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        out[name] = np.asarray(im, np.float32)
    return {k: Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)) for k, v in out.items()}


def look_rgb(c): return tuple(int(c[i : i + 2], 16) for i in (1, 3, 5))


def tag(t, w=120, h=84, c="#c0392f"):
    im = Image.new("RGB", (w, h), "#f4f1e6"); d = ImageDraw.Draw(im); d.rectangle([3, 3, w - 4, h - 4], outline="#c9c3b2", width=2); d.text((w // 2, h // 2), t, font=_f(int(h * .56)), fill=c, anchor="mm"); return im


def cooler_face():
    """Air intake of the evaporative cooler: cardboard honeycomb behind plastic slats."""
    W, H = 260, 300; im = Image.new("RGB", (W, H), "#4c3a24"); d = ImageDraw.Draw(im); rng = np.random.default_rng(2)
    for j in range(24):
        for i in range(21): x, y = i * 13 + (j % 2) * 6, j * 13; v = int(rng.integers(20, 60)); d.ellipse([x, y, x + 10, y + 8], fill=(v + 6, v, v - 8))
    for y in range(0, H, 25): d.rectangle([0, y, W, y + 6], fill="#b5a878")
    for x in (0, 86, 172, 253): d.rectangle([x, 0, x + 7, H], fill="#b5a878")
    return im


_MADE = []


def pictures():
    if _MADE: return
    _MADE.append(1); sheet("utc_posters", dict(unlad=poster_unlad(), sell=poster_sell(), info=poster_info(), hair=poster_hair(), embrace=menu_embrace(), box=pizza_box(), cooler=cooler_face(), ball=banner_ball()), 2048)
    sheet("utc_boards", dict(iced=menu_iced(), fusion=menu_fusion(), hot=menu_hot()), 1024 * 2); sheet("utc_cloth", {**patterns(), **{f"tag{v}": tag(f"₱{v}") for v in (50, 100, 150, 200)}, "sale": tag("SALE", 160, 84)}, 1024, 0.7)

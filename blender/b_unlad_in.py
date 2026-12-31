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
from b_unlad import BBQ, CAFE, FLOOR, GLASS, XM, ZN, ZS, bx, chair, cloud, cup_logo, curve, put, script, spaced, tree_logo
from kit import Face
from parts import col, picture, turned, wall_with_openings

INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
CLOTH = dict(black="#1d1e22", navy="#26314f", red="#a92b32", wine="#5d2230", pink="#d98a9c", rose="#c4576b", white="#e9e7e0", cream="#dccdae", grey="#8d9093", blue="#4f7db4", sky="#a9c3d8", denim="#465c78", green="#3d7356",
             olive="#77764a", mustard="#cfa03c", orange="#d5733a", brown="#6d4c38", purple="#665086", teal="#2f7f80")
for n, f, c, o in (
    ("utc_floor", "plastic", "#cfcabe", dict(dirt=0.3, rough=(0.12, 0.30))), ("utc_joint", "plastic", "#97928a", {}), ("utc_dark", "granite", "#46484a", dict(dirt=0.2)), ("utc_ceiling", "smooth", "#e9e7e0", dict(dirt=0.15, streak=0.0)), ("utc_white", "smooth", "#eceae4", dict(dirt=0.12, streak=0.02)),
    ("utc_mint", "smooth", "#c5d6b3", dict(dirt=0.14, streak=0.02)), ("utc_orange", "smooth", "#d97b32", dict(dirt=0.14, streak=0.02)), ("utc_golden", "smooth", "#e5a653", dict(dirt=0.14, streak=0.02)), ("utc_grey", "smooth", "#dedfda", dict(dirt=0.10, streak=0.0)),
    ("utc_ply", "wood", "#d8a868", dict(keep=0.35, dirt=0.2)), ("utc_oak", "wood", "#dcb98a", dict(keep=0.35, dirt=0.2)), ("utc_board", "plastic", "#efeee8", dict(dirt=0.15)), ("utc_black", "metal", "#1c1c1f", dict(dirt=0.2)), ("utc_steel", "steel", "#c6c9cb", {}),
    ("utc_mirror", "mirror", "#e9eeee", {}), ("utc_lamp", "light", "#f7f8f3", dict(power=20.0)), ("utc_tube", "light", "#f3f7ff", dict(power=24.0)), ("utc_screen", "glass", "#0b0d10", {}), ("utc_leather", "plastic", "#1b1b1d", dict(dirt=0.15)), ("utc_skin", "plastic", "#cbb49c", {}),
    ("utc_laminate", "plastic", "#cdb796", dict(dirt=0.25)), ("utc_brown", "metal", "#3d2d2d", dict(dirt=0.4)), ("utc_panel", "metal", "#e8ebe4", dict(dirt=0.35, streak=0.3)), ("utc_brass", "metal", "#a8793f", {}), ("utc_paper", "plastic", "#f1efe8", {}), ("utc_kraft", "plastic", "#d3b182", {}),
    ("utc_rattan", "wood", "#b98a4e", dict(keep=0.35, dirt=0.3)), ("utc_plate", "plastic", "#edecea", {}), ("utc_cupclear", "plastic", "#cfd9dc", {}), ("utc_red", "plastic", "#b5282c", {}), ("cafe_white", "plastic", "#f1f1ec", dict(dirt=0.02, rough=(0.55, 0.70))), ("cafe_floor", "plastic", "#d9d7d0", dict(dirt=0.04, rough=(0.06, 0.14))), ("cafe_oak", "wood", "#b09a8e", dict(keep=0.0, dirt=0.05)), ("cafe_chair", "metal", "#b79a72", dict(dirt=0.1)), ("cafe_copper", "steel", "#c98058", {}), ("cafe_cove", "light", "#ffe2ae", dict(power=9.0)), ("cafe_down", "light", "#f8f9f6", dict(power=130.0)), ("hall_tube", "light", "#f1f6ff", dict(power=60.0)), ("cafe_violet", "plastic", "#5a4a86", {}), ("cafe_joint", "plastic", "#c9c8c2", {}), ("utc_shelfmint", "plastic", "#b4dcd6", {}), ("hall_mint", "fabric", "#4fc3a1", dict(dirt=0.3)), ("hall_white", "fabric", "#eceeea", dict(dirt=0.35)), ("hall_red", "fabric", "#c8453c", dict(dirt=0.35)), ("hall_blue", "fabric", "#2f8fd6", dict(dirt=0.2)), ("hall_chair", "plastic", "#1d1e21", {}), ("hall_top", "plastic", "#e3dfd3", dict(dirt=0.35)), ("drink_pink", "plastic", "#ea8478", {}), ("drink_lime", "plastic", "#d9d84a", {}), ("hall_bulb", "light", "#ffe0a8", dict(power=6.0)), ("utc_label", "plastic", "#3f9fc4", {}), ("utc_leafy", "plastic", "#4c7f35", {}), ("utc_soil", "soil", "#5a4636", {}),
    ("food_rice", "plastic", "#f1eee3", {}), ("food_meat", "plastic", "#74300f", {}), ("food_glaze", "plastic", "#9a4a18", {}), ("food_char", "plastic", "#3d1c10", {}), ("food_green", "plastic", "#5f8a35", {}), ("food_noodle", "plastic", "#d8a64a", {}), ("food_bread", "plastic", "#c98a45", {}), ("food_crust", "plastic", "#9a5f2a", {}),
    ("food_cream", "plastic", "#f0e3c4", {}), ("food_berry", "plastic", "#8f1f3a", {}), ("food_tea", "plastic", "#a9581f", {}), ("food_coffee", "plastic", "#2c1b13", {}), ("toy_pink", "plastic", "#e069a8", {}), ("toy_yellow", "plastic", "#f0b83a", {}), ("toy_blue", "plastic", "#3f8fd0", {}), ("toy_green", "plastic", "#6bbf59", {}),
    *((f"cl_{k}", "fabric", c, dict(dirt=0.05, streak=0.0)) for k, c in CLOTH.items()),
): look.define(n, f, c, **o)

# ------------------------------------------------------------------ pictures, packed into two sheets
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
    W, H = 420, 600; im = Image.new("RGB", (W, H), "#f2f4ef"); d = ImageDraw.Draw(im); d.polygon([(250, 0), (W, 0), (W, 90), (330, 40)], fill="#2f7d55"); im.paste(tree_logo(104, "#f2f4ef"), (100, 56)); d.ellipse([92, 48, 212, 168], outline="#1f7f73", width=5); figure(d, 42, 66, 92, "#c5333a"); im.paste(fit("UNLAD", F_SERIF, 176, 50, "#b8323a", "#f2f4ef"), (222, 66)); d.text((224, 146), "INTERNATIONAL", font=_f(18, F_SERIF), fill="#d08a34", anchor="ls")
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
    d.text((W // 2, 206), "Preloved", font=_f(58, "/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf"), fill="#dfe6ea", anchor="mm")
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


def hall_menu():
    """Board in front of a stall of the food hall: green head, columns of print that cannot be read."""
    W, H = 420, 294; im = Image.new("RGB", (W, H), "#eef3ee"); d = ImageDraw.Draw(im); d.rectangle([0, 0, W, 34], fill="#4f8f6f"); d.rectangle([0, H - 14, W, H], fill="#3f8f5f"); [greek(d, 14 + i * 136, 56, 112, 13, 16, "#5f8f86", 4, 70 + i) for i in range(3)]; d.ellipse([24, 44, 84, 84], fill="#9fcf7f"); return im.resize((240, 168), 3)


def hall_sign():
    """Dark sign with pale capitals. The name cannot be read for certain, so it stays a blur."""
    W, H = 400, 72; im = Image.new("RGB", (W, H), "#3a2428"); d = ImageDraw.Draw(im); [d.rectangle([22 + i * 45, 16, 50 + i * 45, 56], fill="#d8cfcb") for i in range(8)]; [d.rectangle([32 + i * 45, 26 + (i % 3) * 6, 42 + i * 45, 44 + (i % 2) * 6], fill="#3a2428") for i in range(8)]; return im.filter(ImageFilter.GaussianBlur(4)).resize((200, 36), 3)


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
    _MADE.append(1); sheet("utc_print", dict(unlad=poster_unlad(), sell=poster_sell(), info=poster_info(), hair=poster_hair(), embrace=menu_embrace(), box=pizza_box(), cooler=cooler_face(), ball=banner_ball(), iced=menu_iced(), fusion=menu_fusion(), hot=menu_hot()), 2048)
    sheet("utc_cloth", {**patterns(), **{f"tag{v}": tag(f"₱{v}") for v in (50, 100, 150, 200)}, "sale": tag("SALE", 160, 84), "hallmenu": hall_menu(), "hallsign": hall_sign()}, 1024, 0.7)


# ------------------------------------------------------------------ shapes
def lathe(K, mat, x, z, y, prof, n=10, smooth=True, bottom=False):
    """Turned shape: `prof` = (radius, height) from the bottom up."""
    a = [2 * math.pi * i / n for i in range(n + 1)]
    for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
        for p, q in zip(a, a[1:]):
            m = (p + q) / 2; f = [(x + r0 * math.cos(p), y + h0, z + r0 * math.sin(p)), (x + r0 * math.cos(q), y + h0, z + r0 * math.sin(q)), (x + r1 * math.cos(q), y + h1, z + r1 * math.sin(q)), (x + r1 * math.cos(p), y + h1, z + r1 * math.sin(p))]
            if r0 < 1e-4: f = f[1:]
            elif r1 < 1e-4: f = f[:3]
            K.poly(mat, f, ((h1 - h0) * math.cos(m), r0 - r1, (h1 - h0) * math.sin(m)), smooth=smooth and abs(r0 - r1) < 2.5 * abs(h1 - h0))       # flat parts keep hard edges, or plates turn black
    if bottom: K.poly(mat, [(x + prof[0][0] * math.cos(q), y + prof[0][1], z + prof[0][0] * math.sin(q)) for q in a[:-1]], (0, -1, 0))


def loft(K, mat, rings, uv=None, ends=(False, False), smooth=True):
    """Skin over closed rings of points. `uv`(ring share, share round the ring) gives texture coordinates."""
    n = len(rings[0]); N = len(rings) - 1
    for j in range(N):
        c = (np.mean(rings[j], 0) + np.mean(rings[j + 1], 0)) / 2
        for i in range(n):
            k = (i + 1) % n; f = [rings[j][i], rings[j][k], rings[j + 1][k], rings[j + 1][i]]; m = np.mean(f, 0) - c
            K.poly(mat, f, m if np.dot(m, m) > 1e-10 else (0, 1, 0), [uv(j / N, i / n), uv(j / N, (i + 1) / n), uv((j + 1) / N, (i + 1) / n), uv((j + 1) / N, i / n)] if uv else None, smooth)
    for e, r, s_ in ((ends[0], 0, 1), (ends[1], N, N - 1)):
        if e: K.poly(mat, rings[r], np.mean(rings[r], 0) - np.mean(rings[s_], 0))


def garment(K, x, y, z, yaw, rng, kind, length=0.68, width=0.44, thick=0.045, detail=5):
    """Shirt, jacket or dress on a hanger under a rail at height y. It hangs across the rail; `yaw` = direction of the rail's axis, 0 along x."""
    m, uv = UVS[kind] if kind in UVS else ("cl_" + kind, None); c, s_ = math.cos(yaw), math.sin(yaw); ph = rng.uniform(0, 6.28); lean = rng.normal(0, 0.05); w = width / 2
    # half width across, half thickness, height below the rail
    lev = ((0.055, 0.012, -0.055), (w * 0.92, 0.014, -0.125), (w, thick * 0.55, -0.24), (w * rng.uniform(0.92, 1.02), thick * 0.5, -0.24 - (length - 0.24) * 0.55), (w * rng.uniform(1.0, 1.14), thick * 0.62, -length)); rings = []
    for j, (a, t, h) in enumerate(lev):
        side = np.linspace(-1, 1, detail); wave = lambda u, q: 0.013 * min(1, j / 2) * math.sin(ph + u * 5.2 + j * 0.7) ; up = [(t * (1 if 0 < i < detail - 1 else 0.25) + wave(u, 0), u * a) for i, u in enumerate(side)]; dn = [(-t * (1 if 0 < i < detail - 1 else 0.25) + wave(u, 0), u * a) for i, u in enumerate(side)][::-1]
        rings.append([(x + (d + lean * u_) * c - u_ * s_, y + h - (0.03 * abs(u_) / w if j == 0 else 0), z + (d + lean * u_) * s_ + u_ * c) for d, u_ in up + dn])
    f = None
    if uv: (u0, v0), (u1, v1) = uv[0], uv[2]; f = lambda a, b: (u0 + (u1 - u0) * (2 * b if b <= 0.5 else 2 - 2 * b), v1 + (v0 - v1) * a)
    loft(K, m, rings, f); K.tube("utc_steel", (x, y + 0.012, z), (x, y - 0.06, z), 0.0022, 3)


def rail(K, a, b, y, r=0.013, mat="utc_steel"):
    K.tube(mat, (a[0], y, a[1]), (b[0], y, b[1]), r, 6)


def row(K, a, b, y, rng, kinds, pitch=0.055, length=(0.58, 0.72), width=(0.40, 0.48), gaps=0.06, tags=0.0):
    """A rail full of clothes from a to b (x, z)."""
    L = math.dist(a, b); yaw = math.atan2(b[1] - a[1], b[0] - a[0]); t = 0.05; rail(K, a, b, y)
    while t < L - 0.05:
        x, z = a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L; k = kinds[rng.integers(len(kinds))]; w = rng.uniform(*width); garment(K, x, y, z, yaw + rng.normal(0, 0.10), rng, k, rng.uniform(*length), w, rng.uniform(0.035, 0.06), 4)
        if rng.random() < tags: q = f"tag{(50, 100, 150, 200)[rng.integers(4)]}"; m, uv = UVS[q]; n = (-math.sin(yaw), math.cos(yaw)); o = w / 2 + 0.012; K.poly(m, [(x + n[0] * o + (u * math.cos(yaw)), y - 0.30 + v, z + n[1] * o + u * math.sin(yaw)) for u, v in ((-0.03, -0.022), (0.03, -0.022), (0.03, 0.022), (-0.03, 0.022))], (n[0], 0, n[1]), uv)
        t += pitch * rng.uniform(0.7, 1.35) + (rng.uniform(0.05, 0.16) if rng.random() < gaps else 0)


def folded(K, x, y, z, n, rng, kinds, w=0.25, d=0.30, turn=0.0):
    """Stack of folded shirts."""
    with K.transform(turned(x, z, turn)):
        for i in range(n):
            h = rng.uniform(0.020, 0.030); a, b = w / 2 * rng.uniform(0.92, 1.03), d / 2 * rng.uniform(0.94, 1.02); o = rng.normal(0, 0.006); m = kinds[rng.integers(len(kinds))]; m = UVS[m][0] if m in UVS else "cl_" + m
            r = [[(u * a * k + o, y + v, q * b * k) for u, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, v in ((1.0, 0.0), (0.955, h))]; loft(K, m, r, ends=(False, True), smooth=False); y += h * 0.97


def shoe(K, mat, x, y, z, yaw, L=0.27, sole="cl_black", heel=0.0):
    """One shoe, toe towards yaw."""
    prof = ((0.0, 0.032, 0.085, 0.0), (0.22, 0.036, 0.095, 0.0), (0.48, 0.037, 0.080, 0.0), (0.74, 0.043, 0.047, 0.0), (1.0, 0.020, 0.026, 0.004)); c, s_ = math.sin(yaw), math.cos(yaw); up = lambda t: heel * max(0, 1 - t * 1.7)
    at = lambda t, u, h: (x + (t - 0.5) * L * c + u * s_, y + h + up(t), z + (t - 0.5) * L * s_ - u * c)
    loft(K, mat, [[at(t, -w, 0.018 + b), at(t, -w * 0.9, 0.018 + h * 0.6), at(t, 0, 0.018 + h), at(t, w * 0.9, 0.018 + h * 0.6), at(t, w, 0.018 + b)] for t, w, h, b in prof], ends=(True, True))
    rim = [(t, w * 1.08 * q, b) for q in (-1, 1) for t, w, h, b in (prof if q < 0 else prof[::-1])]; m = np.mean([at(t, w, 0) for t, w, _ in rim], 0)
    for (t, w, b), (t2, w2, b2) in zip(rim, rim[1:] + rim[:1]): q = [at(t, w, 0.0), at(t2, w2, 0.0), at(t2, w2, 0.021 + b2), at(t, w, 0.021 + b)]; K.poly(sole, q, (np.mean(q, 0) - m) * (1, 0, 1))


def pair(K, mat, x, y, z, yaw, **kw):
    for s_ in (-1, 1): shoe(K, mat, x + s_ * 0.055 * math.cos(yaw), y, z - s_ * 0.055 * math.sin(yaw), yaw + s_ * 0.06, **kw)


def bag(K, mat, x, y, z, yaw=0.0, w=0.30, h=0.22, d=0.11, handle=True):
    """Handbag standing on a shelf or hanging from a hook."""
    with K.transform(turned(x, z, math.degrees(yaw))):
        loft(K, mat, [[(-w / 2 * k, y + v, -d / 2 * t), (w / 2 * k, y + v, -d / 2 * t), (w / 2 * k, y + v, d / 2 * t), (-w / 2 * k, y + v, d / 2 * t)] for k, t, v in ((0.96, 1.0, 0.0), (1.0, 1.0, h * 0.35), (0.86, 0.45, h))], ends=(False, True), smooth=False)
        if handle:
            p = [(w * 0.26 * math.cos(q), y + h - 0.01 + w * 0.42 * math.sin(q), 0) for q in np.linspace(math.pi, 0, 7)]; [K.tube(mat, a, b, 0.006, 3) for a, b in zip(p, p[1:])]


def pot(K, x, y, z, rng, s=1.0, mat="utc_board", n=9):
    """Small pot with leaves."""
    lathe(K, mat, x, z, y, ((0.045 * s, 0), (0.062 * s, 0.10 * s), (0.055 * s, 0.10 * s), (0.0, 0.085 * s)), 9)
    for i in range(n):
        a = i * 2.4 + rng.uniform(-.3, .3); r, h = rng.uniform(0.06, 0.15) * s, rng.uniform(0.10, 0.26) * s; c, q = math.cos(a), math.sin(a); w = 0.028 * s; b = (x, y + 0.09 * s, z); m = (x + c * r * 0.6, y + 0.09 * s + h, z + q * r * 0.6); t = (x + c * r * 1.5, y + 0.09 * s + h * 0.72, z + q * r * 1.5)
        for f in ([b, (m[0] - q * w, m[1], m[2] + c * w), (m[0] + q * w, m[1], m[2] - c * w)], [(m[0] - q * w, m[1], m[2] + c * w), t, (m[0] + q * w, m[1], m[2] - c * w)]):
            for s_ in (1, -1): K.poly("utc_leafy", [(p_[0], p_[1] + s_ * 0.0008, p_[2]) for p_ in f], (0, s_, 0))


def dummy(K, x, y, z, yaw, coat, shirt="cl_white"):
    """Dressed bust on a steel stand."""
    lathe(K, "utc_steel", x, z, y, ((0.15, 0.0), (0.15, 0.012), (0.02, 0.03), (0.014, 0.80)), 12); c, s_ = math.cos(yaw), math.sin(yaw)
    def ring(h, a, b, o=0.0, n=14): return [(x + a * math.cos(q) * c + (b * math.sin(q) + o) * s_, y + h, z - a * math.cos(q) * s_ + (b * math.sin(q) + o) * c) for q in np.linspace(0, 2 * math.pi, n, False)]
    loft(K, coat, [ring(h, a, b, o) for h, a, b, o in ((0.74, 0.19, 0.135, 0), (0.92, 0.18, 0.125, 0), (1.05, 0.165, 0.118, 0), (1.22, 0.185, 0.128, 0.01), (1.36, 0.205, 0.120, 0.005), (1.45, 0.195, 0.095, -0.005), (1.50, 0.11, 0.075, -0.01), (1.545, 0.062, 0.062, -0.005))]); lathe(K, "utc_skin", x, z, y, ((0.052, 1.52), (0.046, 1.60), (0.0, 1.61)), 10)
    F_ = lambda u, h, d: (x + u * c + d * s_, y + h, z - u * s_ + d * c); K.poly(shirt, [F_(-0.035, 1.50, 0.093), F_(-0.012, 1.10, 0.137), F_(0.012, 1.10, 0.137), F_(0.035, 1.50, 0.093)], (s_, 0.2, c)); K.poly(shirt, [F_(-0.03, 1.10, 0.137), F_(-0.05, 0.80, 0.146), F_(0.05, 0.80, 0.146), F_(0.03, 1.10, 0.137)], (s_, 0.1, c))
    for u in (-1, 1):            # sleeves hang down
        p = [np.array(F_(u * a, h, d)) for a, h, d in ((0.185, 1.43, 0.0), (0.245, 1.22, 0.015), (0.262, 1.02, 0.05), (0.255, 0.86, 0.09))]; loft(K, coat, [[tuple(q + np.array((r * math.cos(t) * c, 0.25 * r * math.sin(t), -r * math.cos(t) * s_)) + np.array((r * math.sin(t) * s_, 0, r * math.sin(t) * c))) for t in np.linspace(0, 2 * math.pi, 7, False)] for q, r in zip(p, (0.058, 0.055, 0.050, 0.046))], ends=(False, True))


def cone_lamp(K, x, z, y, top):
    """Black cone lamp on a cable, lower rim at height y."""
    lathe(K, "utc_black", x, z, y, ((0.165, 0.0), (0.135, 0.045), (0.055, 0.15), (0.040, 0.19), (0.030, 0.25), (0.0, 0.252)), 18); lathe(K, "utc_board", x, z, y, ((0.05, 0.145), (0.130, 0.043), (0.160, 0.0)), 18); K.tube("utc_black", (x, y + 0.25, z), (x, top, z), 0.004, 4); lathe(K, "utc_lamp", x, z, y, ((0.0, 0.035), (0.036, 0.055), (0.045, 0.085), (0.030, 0.12)), 10)


def ceiling_panel(K, x, z, y, w=0.6, d=0.6, mat="utc_lamp"):
    """Lamp flush with the ceiling at height y."""
    K.poly(mat, [(x - w / 2, y - 0.008, z - d / 2), (x + w / 2, y - 0.008, z - d / 2), (x + w / 2, y - 0.008, z + d / 2), (x - w / 2, y - 0.008, z + d / 2)], (0, -1, 0)); t = 0.02
    for a, b, c, e in ((x - w / 2 - t, x + w / 2 + t, z - d / 2 - t, z - d / 2), (x - w / 2 - t, x + w / 2 + t, z + d / 2, z + d / 2 + t), (x - w / 2 - t, x - w / 2, z - d / 2, z + d / 2), (x + w / 2, x + w / 2 + t, z - d / 2, z + d / 2)): K.box("utc_board", a, b, y - 0.014, y, c, e, "Y")


def tube_lamp(K, a, b, y, r=0.015):
    """Fluorescent tube on its batten below a ceiling at height y, from a to b (x, z)."""
    beam(K, "utc_board", (a[0], y - 0.022, a[1]), (b[0], y - 0.022, b[1]), 0.045, 0.044, True); K.tube("utc_tube", (a[0], y - 0.062, a[1]), (b[0], y - 0.062, b[1]), r, 8)


# ------------------------------------------------------------------ rooms
def shell(K, x0, x1, z0, z1, f, h, floor, back, left, right, open_=None, ceiling="utc_ceiling"):
    """Floor, ceiling and three walls seen from inside; the fourth side is the shop's front in the south, or the cafe's in the east."""
    K.group = "unlad_in"; c = f + h; K.poly(floor, [(x0, f + 0.002, z0), (x1, f + 0.002, z0), (x1, f + 0.002, z1), (x0, f + 0.002, z1)], (0, 1, 0)); K.poly(ceiling, [(x0, c, z0), (x1, c, z0), (x1, c, z1), (x0, c, z1)], (0, -1, 0))
    for m, a, b, n in ((back, (x0, z0), (x1, z0), (0, 0, 1)), (left, (x0, z0), (x0, z1), (1, 0, 0)), (right, (x1, z0), (x1, z1), (-1, 0, 0)), (open_, (x0, z1), (x1, z1), (0, 0, -1))):
        if m: K.poly(m, [(a[0], f, a[1]), (b[0], f, b[1]), (b[0], c, b[1]), (a[0], c, a[1])], n)


def joints(K, x0, x1, z0, z1, f, step=0.6, off=(0.25, 0.1)):
    """Joints between the floor tiles."""
    for a in np.arange(x0 + off[0], x1, step): K.poly("utc_joint", [(a - 0.0022, f + 0.0035, z0), (a + 0.0022, f + 0.0035, z0), (a + 0.0022, f + 0.0035, z1), (a - 0.0022, f + 0.0035, z1)], (0, 1, 0))
    for b in np.arange(z0 + off[1], z1, step): K.poly("utc_joint", [(x0, f + 0.0035, b - 0.0022), (x1, f + 0.0035, b - 0.0022), (x1, f + 0.0035, b + 0.0022), (x0, f + 0.0035, b + 0.0022)], (0, 1, 0))


def skirting(K, pts, f, mat="utc_board", h=0.09, t=0.012):
    """Low board along a wall; the room lies to the left of the direction of the points as seen from above with north up."""
    for (ax, az), (bx_, bz) in zip(pts, pts[1:]):
        L = math.dist((ax, az), (bx_, bz)); n = ((bz - az) / L * t, -(bx_ - ax) / L * t); K.poly(mat, [(ax + n[0], f, az + n[1]), (bx_ + n[0], f, bz + n[1]), (bx_ + n[0], f + h, bz + n[1]), (ax + n[0], f + h, az + n[1])], (n[0], 0, n[1])); K.poly(mat, [(ax, f + h, az), (bx_, f + h, bz), (bx_ + n[0], f + h, bz + n[1]), (ax + n[0], f + h, az + n[1])], (0, 1, 0))


def front_inside(K, u0, u1, f, h, mat):
    """Inner side of a shop front above the glass and beside it."""
    z = ZS - 0.16; X = lambda u: u - 128; K.group = "unlad_in"; K.poly(mat, [(X(u0), f + GLASS, z), (X(u1), f + GLASS, z), (X(u1), f + h, z), (X(u0), f + h, z)], (0, 0, -1))


def shelf(K, x0, x1, y, z0, z1, mat="utc_board", t=0.025):
    K.box(mat, x0, x1, y - t, y, z0, z1, "z")


def frame(K, F, key, u, v, w, h, d=0.0, t=0.022, mat="utc_oak"):
    """Poster in a narrow wooden frame, lower left corner at (u, v)."""
    shot_of(F, key, u + t, u + w - t, v + t, v + h - t, d + 0.006); K.poly("utc_board", [F.p(u, v, d - 0.002), F.p(u + w, v, d - 0.002), F.p(u + w, v + h, d - 0.002), F.p(u, v + h, d - 0.002)], (-F.n[0], 0, -F.n[1]))
    for a, b, c, e in ((u, u + w, v, v + t), (u, u + w, v + h - t, v + h), (u, u + t, v + t, v + h - t), (u + w - t, u + w, v + t, v + h - t)): bx(F, mat, a, b, c, e, d - 0.002, d + 0.014, "b")


H = 2.76                         # height of the rooms of the front row
X_ = lambda u: u - 128.0


def goodwill(K, f):
    """UNLAD Goodwill Preloved Goods, after unl_b.jpg and unlad_net25.jpg: pale green walls, white shelf above two rows of clothes, wooden panels between them, long dresses beside the door, crockery on a white table at the window."""
    rng = np.random.default_rng(31); x0, x1, z0, z1 = X_(8.70), X_(14.76), ZN + 0.12, ZS - 0.16; shell(K, x0, x1, z0, z1, f, H, "utc_floor", "utc_mint", "utc_mint", "utc_mint"); front_inside(K, 8.70, 14.76, f, H, "utc_mint"); K.group = "unlad_in_d"; joints(K, x0, x1, z0, z1, f); skirting(K, [(x0, z1), (x0, z0), (x1, z0), (x1, z1)][::-1], f)
    # wooden panels and the white shelf with bags, hats and pots on it
    for u in (10.55, 11.62, 14.62): K.box("utc_ply", X_(u) - 0.20 if u < 14 else X_(u) - 0.12, X_(u) + 0.20 if u < 14 else x1, f + 0.09, f + H, z0, z0 + 0.03, "zyY")
    shelf(K, x0, x1, f + 2.32, z0, z0 + 0.36); dark, mix = ("black", "navy", "grey", "brown", "denim", "black"), ("red", "wine", "black", "rose", "plaid", "floral", "batik", "navy", "pink", "purple", "white", "dots", "denim", "red", "stripe_navy", "olive", "brown", "tropic")
    for u in np.arange(8.95, 14.6, 0.42):
        k = rng.random(); x = X_(u + rng.uniform(-.06, .06)); z = z0 + 0.19
        if k < 0.14: bag(K, f"cl_{('black', 'brown', 'red', 'cream', 'navy', 'mustard')[rng.integers(6)]}", x, f + 2.32, z, rng.normal(0, .2), rng.uniform(.24, .32), rng.uniform(.16, .24), 0.11)
        elif k < 0.50: pot(K, x, f + 2.32, z, rng, 0.8, ("utc_board", "cl_brown")[rng.integers(2)])
        elif k < 0.70: lathe(K, f"cl_{('cream', 'black', 'mustard')[rng.integers(3)]}", x, z, f + 2.32, ((0.17, 0.0), (0.165, 0.012), (0.095, 0.02), (0.090, 0.09), (0.0, 0.11)), 14)
    for a, b, y in ((10.80, 11.40, 2.10), (11.85, 14.46, 2.10), (10.80, 11.40, 1.40), (11.85, 14.46, 1.40)): row(K, (X_(a), z0 + 0.29), (X_(b), z0 + 0.29), f + y, rng, dark + mix[:4] if y > 2 else mix, 0.062 if y > 2 else 0.052, (0.56, 0.66) if y > 2 else (0.60, 0.72), gaps=0.35 if y > 2 else 0.05, tags=0.10)
    for u in (10.80, 11.40, 11.85, 12.72, 13.60, 14.46): beam(K, "utc_steel", (X_(u), f + 0.0, z0 + 0.05), (X_(u), f + 2.29, z0 + 0.05), 0.025, 0.025); [K.tube("utc_steel", (X_(u), f + y, z0 + 0.05), (X_(u), f + y, z0 + 0.29), 0.008, 5) for y in (2.10, 1.40)]
    # long dresses and scarves on the left wall, seen flat from the door
    a, b = (x0 + 0.27, z0 + 1.95), (x0 + 0.27, z0 + 2.95); row(K, a, b, f + 2.12, rng, ("batik", "wine", "black", "floral", "stripe_rose", "tropic", "dots"), 0.085, (1.05, 1.32), (0.38, 0.46)); [K.tube("utc_steel", (x0, f + 2.12, z), (x0 + 0.27, f + 2.12, z), 0.009, 5) for z in (a[1] + 0.02, b[1] - 0.02)]
    # rack in the middle of the room
    c, d = (X_(11.55), z0 + 2.02), (X_(13.35), z0 + 2.02); row(K, c, d, f + 1.46, rng, mix[::-1], 0.056, (0.66, 0.86), tags=0.14)
    for x, z in (c, d): K.tube("utc_steel", (x, f + 0.10, z), (x, f + 1.46, z), 0.013, 6); K.tube("utc_steel", (x, f + 0.10, z - 0.25), (x, f + 0.10, z + 0.25), 0.013, 6); [lathe(K, "utc_black", x, z + q, f, ((0.025, 0.0), (0.03, 0.04), (0.0, 0.085)), 8) for q in (-0.23, 0.23)]
    K.tube("utc_steel", (c[0], f + 0.22, c[1]), (d[0], f + 0.22, d[1]), 0.011, 6); m, uv = UVS["sale"]; F = Face(K, (c[0], f, c[1]), "Z"); shot_of(F, "sale", 0.05, 0.27, 1.50, 1.615, 0.012); shot_of(F, "sale", 0.05, 0.27, 1.50, 1.615, -0.004, True); K.tube("utc_steel", (c[0] + 0.16, f + 1.46, c[1] + 0.004), (c[0] + 0.16, f + 1.52, c[1] + 0.004), 0.004, 3)
    # cash desk with a shelf of cubes behind it
    p, q, r, s_ = X_(9.05), X_(10.25), z0 + 1.16, z0 + 1.62; K.box("utc_board", p, q, f, f + 0.94, r, s_, "yY"); K.box("utc_oak", p - 0.03, q + 0.03, f + 0.94, f + 0.975, r - 0.03, s_ + 0.03); K.box("utc_black", p + 0.16, p + 0.46, f + 0.975, f + 1.02, r + 0.05, r + 0.33, "y"); beam(K, "utc_black", (p + 0.31, f + 1.02, r + 0.20), (p + 0.31, f + 1.14, r + 0.17), 0.03, 0.03); K.box("utc_black", p + 0.14, p + 0.48, f + 1.11, f + 1.33, r + 0.15, r + 0.17)
    folded(K, p + 0.80, f + 0.976, r + 0.24, 4, rng, ("cream", "rose", "denim", "white")); K.box("utc_kraft", q - 0.20, q - 0.06, f + 0.976, f + 1.10, s_ - 0.18, s_ - 0.06, "y"); shot_of(Face(K, (p, f, s_), "Z"), "tag100", 0.55, 0.67, 0.80, 0.885, 0.004)
    for j, v in enumerate((0.45, 0.86, 1.27, 1.68, 2.02)): shelf(K, x0 + 0.02, X_(10.32), f + v, z0, z0 + 0.32)
    for u in (8.72, 9.25, 9.78, 10.30): K.box("utc_board", X_(u), X_(u) + 0.022, f + 0.09, f + 2.02, z0, z0 + 0.32, "yYz")
    for j, v in enumerate((0.45, 0.86, 1.27, 1.68)):
        for u in (8.99, 9.52, 10.05):
            k = rng.random(); x = X_(u)
            if k < 0.45: folded(K, x, f + v, z0 + 0.17, int(rng.integers(3, 8)), rng, mix, 0.30, 0.27)
            elif k < 0.8: pair(K, f"cl_{('black', 'brown', 'white', 'red', 'cream')[rng.integers(5)]}", x - 0.10, f + v, z0 + 0.17, rng.normal(0, .1), heel=0.05 * (rng.random() < .4)); pair(K, f"cl_{('navy', 'brown', 'grey', 'wine')[rng.integers(4)]}", x + 0.14, f + v, z0 + 0.17, rng.normal(0, .1))
            else: bag(K, f"cl_{('brown', 'black', 'teal')[rng.integers(3)]}", x, f + v, z0 + 0.17, 0.0, 0.30, 0.20, 0.12)
    # white table with crockery at the window
    a, b, z = X_(13.62), X_(14.62), z1 - 0.46; K.box("utc_board", a, b, f + 0.72, f + 0.76, z - 0.26, z + 0.26); [K.box("utc_board", u - 0.02, u + 0.02, f, f + 0.72, w - 0.02, w + 0.02, "yY") for u in (a + 0.04, b - 0.04) for w in (z - 0.22, z + 0.22)]
    for i, (u, w, n) in enumerate(((0.16, 0.08, 6), (0.44, 0.12, 4), (0.42, -0.12, 7), (0.78, 0.06, 5))):
        for j in range(n): lathe(K, "utc_plate", a + u, z + w, f + 0.76 + j * 0.011, ((0.05, 0.0), (0.11, 0.014)) if j < n - 1 else ((0.05, 0.0), (0.11, 0.014), (0.07, 0.006), (0.0, 0.005)), 12)
    for u, w in ((0.66, -0.12), (0.14, -0.14), (0.92, 0.12), (0.92, -0.10)): lathe(K, ("utc_plate", "cl_sky", "cl_rose")[int(u * 10) % 3], a + u, z + w, f + 0.76, ((0.028, 0), (0.042, 0.075), (0.036, 0.075), (0.0, 0.02)), 10)
    # posters: one stands on a post, one hangs behind the glass
    F = Face(K, (-128.0, f, ZS - 0.15), "Z"); K.group = "unlad_in_d"; frame(K, F, "info", 11.29, 1.30, 0.67, 0.98, 0.10, mat="utc_board"); K.box("utc_board", X_(11.58), X_(11.67), f, f + 1.30, ZS - 0.19, ZS - 0.155, "yY"); K.box("utc_board", X_(11.45), X_(11.80), f, f + 0.03, ZS - 0.30, ZS - 0.12, "y"); frame(K, F, "sell", 13.93, 1.32, 0.67, 0.97, 0.10)
    K.group = "unlad_in"; [ceiling_panel(K, X_(u), z, f + H) for u in (9.7, 11.6, 13.5) for z in (z0 + 1.15, z0 + 2.95)]
    w = [(x0, z1), (x0, z0), (x1, z0), (x1, z1)]; block(K, w, f, f + 2.6, 0.10); col(K, x0, x1, f, f + 1.5, z0, z0 + 0.52); col(K, p, q, f, f + 1.0, r, s_); col(K, c[0] - 0.05, d[0] + 0.05, f, f + 1.4, c[1] - 0.22, c[1] + 0.22); col(K, x0, x0 + 0.48, f, f + 1.6, z0 + 1.95, z0 + 2.98); col(K, X_(13.62), x1, f, f + 0.8, z1 - 0.72, z1)


def chair_barber(K, x, z, f, yaw):
    """Barber's chair, sitter looking towards yaw."""
    with K.transform(turned(x, z, -math.degrees(yaw))):
        lathe(K, "utc_steel", 0, 0, f, ((0.30, 0.0), (0.29, 0.02), (0.10, 0.045), (0.055, 0.06), (0.055, 0.34), (0.09, 0.36)), 20); q = "utc_leather"
        rb = lambda m, x0, x1, y0, y1, z0, z1, r=0.02: loft(K, m, [[(x0 + i, f + y, z0 + i), (x1 - i, f + y, z0 + i), (x1 - i, f + y, z1 - i), (x0 + i, f + y, z1 - i)] for i, y in ((r, y0), (0, y0 + r), (0, y1 - r), (r, y1))], ends=(True, True), smooth=False)
        rb(q, -0.27, 0.27, 0.38, 0.52, -0.26, 0.27)
        for s_ in (-1, 1): rb("utc_steel", s_ * 0.33 - 0.03, s_ * 0.33 + 0.03, 0.44, 0.70, -0.20, 0.16, 0.01); rb(q, s_ * 0.33 - 0.045, s_ * 0.33 + 0.045, 0.70, 0.76, -0.24, 0.20)
        b = lambda y, d, w: [(-w, f + y, d - 0.05), (w, f + y, d - 0.05), (w * 0.96, f + y + 0.01, d + 0.045), (-w * 0.96, f + y + 0.01, d + 0.045)]; loft(K, q, [b(0.50, -0.28, 0.24), b(0.70, -0.31, 0.26), b(0.95, -0.36, 0.25), b(1.06, -0.385, 0.20)], ends=(True, True)); loft(K, q, [b(1.10, -0.40, 0.12), b(1.20, -0.41, 0.135), b(1.28, -0.415, 0.10)], ends=(True, True)); beam(K, "utc_steel", (0, f + 1.02, -0.38), (0, f + 1.14, -0.40), 0.05, 0.015)
        for s_ in (-1, 1): K.tube("utc_steel", (s_ * 0.16, f + 0.42, 0.25), (s_ * 0.16, f + 0.14, 0.52), 0.013, 6)
        K.box("utc_steel", -0.19, 0.19, f + 0.12, f + 0.145, 0.42, 0.62); K.tube("utc_steel", (0.10, f + 0.30, 0), (0.42, f + 0.36, -0.10), 0.010, 5)


def bottle(K, x, y, z, mat, h=0.18, r=0.028, cap="utc_black"):
    lathe(K, mat, x, z, y, ((r, 0.0), (r, h * 0.66), (r * 0.42, h * 0.80), (r * 0.42, h * 0.86)), 8); lathe(K, cap, x, z, y, ((r * 0.55, h * 0.84), (r * 0.55, h), (0.0, h)), 8)


def haircuts(K, f):
    """Haircuts by UNLAD, after unl_b.jpg: white room, two black cone lamps, mirror with a chair, lit shelves, counter with a band of light slats, round black sign, green poster in the window."""
    rng = np.random.default_rng(32); x0, x1, z0, z1 = X_(14.92), X_(18.82), ZN + 0.12, ZS - 0.16; shell(K, x0, x1, z0, z1, f, H, "utc_floor", "utc_white", "utc_white", "utc_white"); front_inside(K, 14.92, 18.82, f, H, "utc_white"); K.group = "unlad_in_d"; joints(K, x0, x1, z0, z1, f); skirting(K, [(x0, z1), (x0, z0), (x1, z0), (x1, z1)][::-1], f)
    def mirror(F, u0, u1, v0, v1):
        F.quad("utc_mirror", u0, u1, v0, v1, 0.022); [bx(F, "utc_black", *q, 0.0, 0.03, "b") for q in ((u0 - 0.02, u1 + 0.02, v0 - 0.02, v0), (u0 - 0.02, u1 + 0.02, v1, v1 + 0.02), (u0 - 0.02, u0, v0, v1), (u1, u1 + 0.02, v0, v1))]
        bx(F, "utc_oak", u0 - 0.08, u1 + 0.08, v0 - 0.12, v0 - 0.085, 0.0, 0.24, "b"); a = F.p(u0 + 0.10, v0 - 0.085, 0.12); b = F.p(u0 + 0.20, v0 - 0.085, 0.10); c = F.p(u1 - 0.12, v0 - 0.085, 0.13); bottle(K, *a, "cl_blue", 0.20, 0.030); bottle(K, *b, "utc_board", 0.15, 0.026); lathe(K, "utc_cupclear", c[0], c[2], c[1], ((0.032, 0.0), (0.036, 0.10), (0.032, 0.10)), 10); [K.tube("utc_black", (c[0], c[1] + 0.02, c[2]), (c[0] + dx, c[1] + 0.17, c[2] + dz), 0.004, 3) for dx, dz in ((0.02, 0.0), (-0.015, 0.012), (0.0, -0.02))]
        d = F.p((u0 + u1) / 2 + 0.05, v0 - 0.085, 0.14); K.box("utc_black", d[0] - 0.07, d[0] + 0.07, d[1], d[1] + 0.035, d[2] - 0.025, d[2] + 0.025, "y")
    B = Face(K, (-128.0, f, z0), "Z"); mirror(B, 15.26, 15.92, 0.98, 2.14); chair_barber(K, X_(15.59), z0 + 1.12, f, math.pi)
    # lit shelves with bottles, wooden strip with the round sign
    a, b = 16.12, 17.20
    for v in (1.02, 1.36, 1.70, 2.02): bx(B, "utc_board", a, b, v - 0.03, v, 0.0, 0.17, "b")
    for u in (a, b - 0.025): bx(B, "utc_board", u, u + 0.025, 0.99, 2.02, 0.0, 0.17, "byY")
    K.group = "unlad_in"; [K.poly("utc_tube", [B.p(a + 0.04, v - 0.032, 0.03), B.p(b - 0.04, v - 0.032, 0.03), B.p(b - 0.04, v - 0.032, 0.055), B.p(a + 0.04, v - 0.032, 0.055)], (0, -1, 0)) for v in (1.36, 1.70, 2.02)]; K.group = "unlad_in_d"
    for v in (1.02, 1.36, 1.70):
        u = a + 0.08
        while u < b - 0.08: p = B.p(u, v, 0.09); bottle(K, *p, ("utc_board", "cl_teal", "cl_black", "cl_mustard", "utc_cupclear", "cl_sky", "cl_wine")[rng.integers(7)], rng.uniform(0.13, 0.23), rng.uniform(0.022, 0.032), ("utc_black", "utc_board", "utc_steel")[rng.integers(3)]); u += rng.uniform(0.075, 0.13)
    bx(B, "utc_oak", 17.46, 17.96, 0.09, H, 0.0, 0.025, "byY"); c = B.p(17.70, 2.10, 0.05); n = np.linspace(0, 2 * math.pi, 22, False); K.poly("utc_black", [(c[0] + 0.165 * math.cos(q), c[1] + 0.165 * math.sin(q), c[2]) for q in n], (0, 0, 1)); [K.poly("utc_black", [(c[0] + 0.165 * math.cos(p), c[1] + 0.165 * math.sin(p), c[2] + d_) for p, d_ in ((p0, -0.02), (p1, -0.02), (p1, 0), (p0, 0))], (math.cos(p0), math.sin(p0), 0)) for p0, p1 in zip(n, [*n[1:], n[0]])]
    K.poly("utc_board", [(c[0] + r * math.cos(q), c[1] + r * math.sin(q) * 0.16 + 0.01, c[2] + 0.002) for q, r in ((q, 0.10) for q in np.linspace(0, 2 * math.pi, 10, False))], (0, 0, 1))
    # counter: slats of light wood under the top, white below
    p, q, r, s_ = X_(16.22), X_(17.62), z0 + 1.56, z0 + 2.04; K.box("utc_board", p, q, f, f + 0.70, r, s_, "yY"); K.box("utc_brown", p + 0.02, q - 0.02, f + 0.70, f + 1.05, r + 0.02, s_ - 0.02, "yY"); K.box("utc_board", p - 0.04, q + 0.04, f + 1.05, f + 1.09, r - 0.04, s_ + 0.04)
    for i in range(28): u = p + (q - p) * i / 28; K.box("utc_oak", u + 0.006, u + 0.042, f + 0.69, f + 1.05, s_ - 0.02, s_ + 0.004, "yYz")
    for i in range(9): w = r + (s_ - r) * i / 9; [K.poly("utc_oak", [(u, f + 0.69, w + 0.006), (u, f + 0.69, w + 0.044), (u, f + 1.05, w + 0.044), (u, f + 1.05, w + 0.006)], (g, 0, 0)) for u, g in ((p - 0.002, -1), (q + 0.002, 1))]
    pot(K, q - 0.14, f + 1.09, s_ - 0.14, rng, 0.9); K.box("utc_black", p + 0.30, p + 0.60, f + 1.09, f + 1.11, r + 0.08, r + 0.30, "y"); beam(K, "utc_black", (p + 0.30, f + 1.21, r + 0.32), (p + 0.60, f + 1.21, r + 0.32), 0.012, 0.21, True); K.box("utc_paper", p + 0.86, p + 1.07, f + 1.09, f + 1.10, s_ - 0.34, s_ - 0.05, "y"); bottle(K, p + 0.12, f + 1.09, s_ - 0.12, "utc_cupclear", 0.19, 0.034)
    [cone_lamp(K, X_(u), z0 + 2.16, f + 2.16, f + H) for u in (15.56, 17.10)]          # hung on one line, as the picture shows them
    # towels, cape, bin, broom and some hair on the floor
    folded(K, X_(18.52), f + 0.62, z0 + 0.36, 9, rng, ("white", "white", "cream", "sky"), 0.30, 0.34); K.box("utc_board", X_(18.24), x1, f + 0.09, f + 0.62, z0, z0 + 0.62, "zXy"); garment(K, X_(18.28), f + 1.70, z0 + 0.10, math.pi / 2, rng, "denim", 0.86, 0.42, 0.05); K.box("utc_oak", X_(18.10), X_(18.46), f + 1.69, f + 1.73, z0, z0 + 0.02, "z"); lathe(K, "utc_black", X_(16.02), z0 + 0.45, f, ((0.10, 0.0), (0.13, 0.30), (0.12, 0.30), (0.09, 0.04)), 12)
    K.tube("utc_oak", (x1 - 0.06, f + 0.16, z0 + 1.02), (x1 - 0.03, f + 1.35, z0 + 0.98), 0.011, 6); loft(K, "utc_red", [[(x1 - 0.10 + a_, f + h_, z0 + 1.02 + b_) for a_, b_ in ((-w_, -v_), (w_, -v_), (w_, v_), (-w_, v_))] for h_, w_, v_ in ((0.0, 0.06, 0.15), (0.12, 0.035, 0.12), (0.17, 0.02, 0.04))], ends=(False, True), smooth=False)
    for _ in range(46): g, h_ = rng.normal(0, 0.24), rng.normal(0, 0.22); l, t = rng.uniform(0.02, 0.05), rng.uniform(0, 3.14); a_, b_ = X_(15.59) + g, z0 + 1.12 + h_; K.poly("utc_leather", [(a_, f + 0.004, b_), (a_ + l * math.cos(t), f + 0.004, b_ + l * math.sin(t)), (a_ + l * 0.6 * math.cos(t + 0.5), f + 0.004, b_ + l * 0.6 * math.sin(t + 0.5))], (0, 1, 0))
    F = Face(K, (-128.0, f, ZS - 0.15), "Z"); frame(K, F, "hair", 17.36, 1.32, 0.68, 0.99, 0.10, 0.018, "utc_board"); K.group = "unlad_in"; [ceiling_panel(K, X_(u), z, f + H, 0.3, 1.2) for u, z in ((15.7, z0 + 1.2), (17.9, z0 + 1.2), (17.9, z0 + 3.1))]
    block(K, [(x0, z1), (x0, z0), (x1, z0), (x1, z1)], f, f + 2.6, 0.10); col(K, x0, X_(17.96), f, f + 1.5, z0, z0 + 0.24); col(K, p - 0.04, q + 0.04, f, f + 1.1, r - 0.04, s_ + 0.04); col(K, X_(15.25), X_(15.93), f, f + 1.1, z0 + 0.55, z0 + 1.55); col(K, X_(18.2), x1, f, f + 0.9, z0, z0 + 0.62)


def officially(K, f):
    """Officially UNLAD: orange walls, white battens and shoes on white shelves as at the opening, shirts on wooden boards with black pipes, slatted counter, dressed bust and framed poster as in g1.jpg."""
    rng = np.random.default_rng(33); x0, x1, z0, z1 = XM + 0.10, X_(8.50), ZN + 0.12, ZS - 0.16; shell(K, x0, x1, z0, z1, f, H, "utc_floor", "utc_golden", "utc_orange", "utc_orange"); front_inside(K, x0 + 128, 8.50, f, H, "utc_white"); K.poly("utc_white", [(x0, f, z1), (X_(-0.26), f, z1), (X_(-0.26), f + GLASS, z1), (x0, f + GLASS, z1)], (0, 0, -1)); K.group = "unlad_in_d"; joints(K, x0, x1, z0, z1, f); skirting(K, [(x0, z1), (x0, z0), (x1, z0), (x1, z1)][::-1], f)
    B = Face(K, (-128.0, f, z0), "Z")
    for i in range(38): u = x0 + 128 + 0.05 + i * 0.105; bx(B, "utc_board", u, u + 0.05, 2.08, H - 0.02, 0.0, 0.05, "byY")
    bx(B, "utc_board", x0 + 128, 3.95, 2.03, 2.08, 0.0, 0.07, "b")
    # shelves at the window: white with shoes at the opening, pale mint with mugs in the video of October 2025
    a, b, c, d = X_(-0.68), X_(0.42), z1 - 0.44, z1 - 0.12
    for u in (a, b - 0.03): [K.box("utc_shelfmint", u, u + 0.03, f, f + 2.10, w, w + 0.03, "yY") for w in (c, d - 0.03)]
    for v in (0.10, 0.62, 1.02, 1.40, 1.76, 2.12): shelf(K, a, b, f + v, c, d, "utc_shelfmint", 0.045)
    for v in (0.62, 1.02, 1.40):
        for i in range(6): x, z = a + 0.13 + i * 0.165, d - 0.11 + rng.normal(0, .008); lathe(K, "utc_plate", x, z, f + v, ((0.036, 0.0), (0.040, 0.095), (0.035, 0.095), (0.0, 0.012)), 9); K.poly(("utc_red", "food_green", "cl_blue")[i % 3], [(x + p_ * 0.018, f + v + q_, z + 0.0415) for p_, q_ in ((-1, 0.03), (1, 0.03), (1, 0.065), (-1, 0.065))], (0, 0, 1)); beam(K, "utc_plate", (x + 0.052, f + v + 0.025, z), (x + 0.052, f + v + 0.075, z), 0.010, 0.010)
    pair(K, "cl_black", (a + b) / 2, f + 1.76, (c + d) / 2, math.pi / 2, heel=0.03); pair(K, "cl_black", (a + b) / 2 - 0.2, f + 2.12, (c + d) / 2, math.pi / 2, heel=0.03)
    dummy(K, X_(0.92), f, z1 - 0.36, 0.0, "cl_black")
    # wooden boards on black pipes along the back wall: shirts, caps, shoes
    s0, s1, D = 0.20, 5.70, 0.34; plain = ("white", "sky", "white", "navy", "grey", "blue", "black", "sky", "green")
    for u in np.linspace(s0, s1, 6):
        for q in (0.03, D - 0.04): p = B.p(u, 0, q); K.tube("utc_black", (p[0], f, p[2]), (p[0], f + 2.02, p[2]), 0.014, 6)
        for v in (0.40, 0.82, 1.22, 1.60, 1.98): p, q = B.p(u, v - 0.03, 0.03), B.p(u, v - 0.03, D - 0.04); K.tube("utc_black", p, q, 0.011, 5)
    for v in (0.40, 0.82, 1.22, 1.60, 1.98):
        bx(B, "utc_oak", s0 - 0.08, s1 + 0.08, v - 0.018, v + 0.018, 0.02, D, "b"); u = s0 + 0.20
        while u < s1 - 0.12:
            k = rng.random(); p = B.p(u, v + 0.018, 0.18)
            if k < 0.62: folded(K, p[0], p[1], p[2], int(rng.integers(3, 9)) if v < 1.9 else 3, rng, (plain[rng.integers(9)], plain[rng.integers(9)]), 0.25, 0.28); u += 0.31
            elif k < 0.76: pair(K, f"cl_{('black', 'white', 'brown', 'grey')[rng.integers(4)]}", p[0], p[1], p[2], rng.normal(0, .08)); u += 0.27
            elif k < 0.88: [lathe(K, f"cl_{('navy', 'green', 'white')[rng.integers(3)]}", p[0], p[2], p[1] + 0.03 * j, ((0.088 + 0.003 * j, 0.0), (0.086 + 0.003 * j, 0.055), (0.05 + 0.003 * j, 0.10), (0.0, 0.112)), 12) for j in range(2)]; u += 0.25
            else: u += rng.uniform(0.12, 0.3)
    # two small wall boards with frames towards the right end, a rail of shirts on the right wall
    for u, v, w in ((6.35, 1.35, 0.62), (7.35, 1.62, 0.62)): bx(B, "utc_board", u, u + w, v - 0.03, v, 0.0, 0.22, "b"); p = B.p(u + 0.40, v, 0.09); K.box("utc_oak", p[0] - 0.08, p[0] + 0.08, p[1], p[1] + 0.21, p[2] - 0.05, p[2] - 0.035); K.box("utc_paper", p[0] - 0.065, p[0] + 0.065, p[1] + 0.015, p[1] + 0.195, p[2] - 0.036, p[2] - 0.033, "z"); p = B.p(u + 0.17, v, 0.11); folded(K, *p, 3, rng, ("white", "navy"), 0.24, 0.2)
    a, b = (x1 - 0.30, z0 + 0.75), (x1 - 0.30, z0 + 2.75); row(K, a, b, f + 1.62, rng, ("green", "white", "navy", "green", "red", "white", "sky"), 0.075, (0.66, 0.74), (0.42, 0.48)); [K.tube("utc_black", (x1, f + 1.62, z), (x1 - 0.30, f + 1.62, z), 0.010, 5) for z in (a[1] + 0.02, (a[1] + b[1]) / 2, b[1] - 0.02)]
    # low table in the middle: folded shirts and shoes, a bench for trying them on
    p, q, r, s_ = X_(5.55), X_(6.95), z0 + 1.62, z0 + 2.32; K.box("utc_oak", p, q, f + 0.70, f + 0.74, r, s_); [K.box("utc_black", u - 0.016, u + 0.016, f, f + 0.70, w - 0.016, w + 0.016, "yY") for u in (p + 0.05, q - 0.05) for w in (r + 0.05, s_ - 0.05)]; shelf(K, p + 0.04, q - 0.04, f + 0.24, r + 0.04, s_ - 0.04, "utc_oak")
    for i in range(4): folded(K, p + 0.20 + i * 0.33, f + 0.74, r + 0.19, int(rng.integers(4, 8)), rng, (plain[i * 2 % 9],), 0.26, 0.30, rng.normal(0, 3)); pair(K, ("cl_black", "cl_white", "cl_brown", "cl_navy")[i], p + 0.20 + i * 0.33, f + 0.74, s_ - 0.17, rng.normal(0, .12)); K.box(("utc_kraft", "utc_board", "cl_red", "utc_board")[i], p + 0.09 + i * 0.32, p + 0.38 + i * 0.32, f + 0.24, f + 0.35 + 0.11 * (i % 2), r + 0.18, r + 0.38, "y")
    # counter with orange and white slats
    p, q, r, s_ = X_(0.35), X_(2.05), z0 + 2.02, z0 + 2.52; K.box("utc_board", p, q, f, f + 0.96, r, s_, "yY"); K.box("utc_oak", p - 0.04, q + 0.04, f + 0.96, f + 1.0, r - 0.04, s_ + 0.04)
    for i in range(16): u = p + (q - p) * i / 16; K.box(("utc_orange", "utc_board")[i % 2], u + 0.004, u + (q - p) / 16 - 0.004, f + 0.06, f + 0.96, s_, s_ + 0.018, "yYz")
    for i in range(5): w = r + (s_ - r) * i / 5; K.box(("utc_board", "utc_orange")[i % 2], q, q + 0.018, f + 0.06, f + 0.96, w + 0.004, w + (s_ - r) / 5 - 0.004, "yYx")
    K.box("utc_black", p + 0.42, p + 0.76, f + 1.0, f + 1.02, r + 0.10, r + 0.34, "y"); beam(K, "utc_black", (p + 0.42, f + 1.12, s_ - 0.12), (p + 0.76, f + 1.12, s_ - 0.12), 0.012, 0.22, True); pot(K, q - 0.16, f + 1.0, s_ - 0.12, rng, 1.3); lathe(K, "cl_purple", q - 0.42, s_ - 0.13, f + 1.0, ((0.036, 0), (0.040, 0.11), (0.034, 0.11)), 10); K.box("utc_paper", p + 0.98, p + 1.20, f + 1.0, f + 1.012, r + 0.12, r + 0.42, "y"); K.box("utc_cupclear", p + 0.08, p + 0.32, f + 1.0, f + 1.09, s_ - 0.24, s_ - 0.06, "y")
    F = Face(K, (-128.0, f, ZS - 0.15), "Z"); frame(K, F, "unlad", 2.02, 1.32, 0.62, 0.90, 0.10); K.box("utc_board", X_(2.22), X_(2.44), f, f + 2.4, z0 + 3.55, z0 + 3.77, "yY")
    K.group = "unlad_in"; [ceiling_panel(K, X_(u), z, f + H) for u in (0.6, 3.0, 5.4, 7.6) for z in (z0 + 1.15, z0 + 2.95)]
    block(K, [(x0, z1), (x0, z0), (x1, z0), (x1, z1)], f, f + 2.6, 0.10); col(K, X_(0.1), X_(5.8), f, f + 2.0, z0, z0 + 0.36); col(K, X_(-0.70), X_(1.16), f, f + 1.6, z1 - 0.52, z1); col(K, x1 - 0.52, x1, f, f + 1.6, z0 + 0.7, z0 + 2.8); col(K, X_(5.55), X_(6.95), f, f + 0.8, z0 + 1.62, z0 + 2.32); col(K, p - 0.04, q + 0.04, f, f + 1.0, r - 0.04, s_ + 0.04); col(K, X_(2.20), X_(2.46), f, f + 2.4, z0 + 3.53, z0 + 3.79)


def rack(K, x0, x1, z0, z1, f, rng):
    """Chrome wire shelves with stock, as in the cafe's picture: flattened boxes in film on top, a purple carton, tissue, bread in bags."""
    for x in (x0, x1):
        for z in (z0, z1): K.tube("utc_steel", (x, f, z), (x, f + 1.72, z), 0.012, 6)
    for v in (0.15, 0.62, 1.10, 1.60):
        for z in (z0, z1): K.tube("utc_steel", (x0, f + v, z), (x1, f + v, z), 0.007, 4); K.tube("utc_steel", (x0, f + v - 0.05, z), (x1, f + v - 0.05, z), 0.005, 3)
        for z in np.linspace(z0, z1, 16): K.tube("utc_steel", (x0, f + v, z), (x1, f + v, z), 0.0028, 3)
    for i in range(4): K.box("utc_kraft", x0 + 0.02, x1 - 0.02, f + 1.612 + i * 0.034, f + 1.642 + i * 0.034, z0 + 0.03 + 0.01 * (i % 2), z1 - 0.03, "y")
    K.box("cl_purple", x0 + 0.08, x1 - 0.10, f + 1.75, f + 1.90, z0 + 0.12, z0 + 0.42, "y"); K.box("utc_board", x0 + 0.10, x1 - 0.12, f + 1.75, f + 1.86, z1 - 0.42, z1 - 0.12, "y"); K.box("toy_yellow", x0 + 0.12, x1 - 0.2, f + 1.75, f + 1.79, z1 - 0.80, z1 - 0.50, "y")
    for v, n in ((0.16, 3), (0.63, 4), (1.11, 4)):
        for i in range(n): w = (z1 - z0) / n; h = rng.uniform(0.18, 0.36); K.box(("utc_kraft", "utc_board", "utc_kraft", "utc_paper")[int(rng.integers(4))], x0 + 0.04, x1 - rng.uniform(0.04, 0.12), f + v, f + v + h, z0 + i * w + 0.03, z0 + (i + 1) * w - rng.uniform(0.03, 0.10), "y")


def folding(K, x, z, f, w=1.52, d=0.74, along="z"):
    """White folding table on grey legs, like the one in front of the cafe's counter."""
    a, b = (d / 2, w / 2) if along == "z" else (w / 2, d / 2); K.box("utc_board", x - a, x + a, f + 0.70, f + 0.74, z - b, z + b)
    for s_ in (-1, 1):
        for t in (-1, 1): p = (s_ * a * 0.72, t * b * 0.74) if along == "z" else (s_ * a * 0.74, t * b * 0.72); K.tube("cl_grey", (x + p[0], f + 0.70, z + p[1]), (x + p[0] * 1.12, f, z + p[1] * 1.12), 0.013, 6)
        q = ((x - a * 0.76, z + s_ * b * 0.80), (x + a * 0.76, z + s_ * b * 0.80)) if along == "z" else ((x + s_ * a * 0.80, z - b * 0.76), (x + s_ * a * 0.80, z + b * 0.76)); K.tube("cl_grey", (q[0][0], f + 0.30, q[0][1]), (q[1][0], f + 0.30, q[1][1]), 0.010, 5)


def tolix(K, x, z, deg, f):
    """Sheet metal chair in mustard: seat with a skirt, bent tube round the back, broad slat, splayed legs."""
    m = "cafe_chair"
    with K.transform(turned(x, z, deg)):
        K.box(m, -0.175, 0.175, f + 0.405, f + 0.45, -0.17, 0.18, "y")
        for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)): beam(K, m, (a * 0.16, f + 0.41, b * 0.155), (a * 0.205, f, b * 0.215), 0.034, 0.034)
        q = [(-0.175, 0.45, -0.15), (-0.195, 0.62, -0.205), (-0.188, 0.71, -0.232), (-0.155, 0.785, -0.252), (-0.100, 0.833, -0.265), (-0.035, 0.853, -0.271), (0.035, 0.853, -0.271), (0.100, 0.833, -0.265), (0.155, 0.785, -0.252), (0.188, 0.71, -0.232), (0.195, 0.62, -0.205), (0.175, 0.45, -0.15)]; [K.tube(m, (a[0], f + a[1], a[2]), (b[0], f + b[1], b[2]), 0.011, 5) for a, b in zip(q, q[1:])]
        for o, n in ((0.0, 1), (-0.006, -1)): K.poly(m, [(-0.065, f + 0.45, -0.165 + o), (0.065, f + 0.45, -0.165 + o), (0.075, f + 0.845, -0.268 + o), (-0.075, f + 0.845, -0.268 + o)], (0, 0.2 * n, n))


def oak_table(K, x, z, w, d, f, foot="legs"):
    """Grey-brown oak top; four splayed black legs, or one chrome column on a round foot."""
    K.box("cafe_oak", x - w / 2, x + w / 2, f + 0.715, f + 0.75, z - d / 2, z + d / 2); col(K, x - w / 2, x + w / 2, f, f + 0.75, z - d / 2, z + d / 2)
    if foot == "legs": [K.tube("utc_black", (x + a * (w / 2 - 0.16), f + 0.715, z + b * (d / 2 - 0.14)), (x + a * (w / 2 - 0.05), f, z + b * (d / 2 - 0.05)), 0.021, 7) for a in (-1, 1) for b in (-1, 1)]
    else: K.tube("utc_steel", (x, f + 0.02, z), (x, f + 0.715, z), 0.034, 9); lathe(K, "utc_steel", x, z, f, ((0.215, 0.0), (0.21, 0.012), (0.05, 0.03), (0.0, 0.03)), 16)


def cafe_mural():
    """End wall in triangles of slate, mustard, mint and cream with white lines and dark red letters, straightened from the picture of 2019."""
    W, H = 1000, 640; im = Image.new("RGB", (W, H), "#e9dfcb"); d = ImageDraw.Draw(im); top = lambda x: 160 - (x - 790) * 0.328; low = lambda x: 575 + (x - 790) * 0.163
    T = lambda pts: [((x - 790) / 455 * W, (y - top(x)) / (low(x) - top(x)) * H) for x, y in pts]; slate, must, mint = "#7b8488", "#dcb067", "#86c0c0"
    for c, q in ((must, [(784, 162), (828, 146), (905, 250), (893, 335), (784, 206)]), (slate, [(784, 206), (893, 335), (878, 520), (820, 462), (784, 385)]), (mint, [(784, 385), (820, 462), (852, 592), (784, 580)]), (slate, [(903, 118), (1122, 40), (1140, 245), (1030, 400), (960, 335), (903, 250)]), (must, [(1122, 40), (1256, -10), (1256, 60), (1140, 245)]),
                 (mint, [(1140, 245), (1130, 490), (1030, 400)]), (must, [(960, 335), (1030, 400), (1008, 432)]), (slate, [(1008, 432), (1050, 480), (985, 615), (880, 600)]), (must, [(1130, 490), (1256, 640), (1256, 660), (1108, 640)])): q = T(q); d.polygon(q, fill=c); d.line(q + q[:1], fill="#f6f4ee", width=8)
    for t, y, h in (("We", 0.155, 74), ("EMBRACE", 0.315, 88), ("Differently", 0.475, 92), ("Abled", 0.635, 86), ("Persons", 0.785, 86)):
        f = _f(int(h * 1.22), F_BOLD); a = int(d.textlength(t, font=f)); g = Image.new("L", (a + 8, h * 2), 0); ImageDraw.Draw(g).text((4, h), t, font=f, fill=255, anchor="lm"); g = g.resize((int(a * 0.66), h * 2), 3)
        for o, c in ((4, "#6d6a68"), (0, "#a11c3c")): im.paste(c, (int(W * 0.455 - g.width / 2) + o, int(H * y) - h + o), g)
    return im


def cafe_photo(k):
    """Two small pictures on a white mount; blurred colours only."""
    r = np.random.default_rng(90 + k); im = Image.new("RGB", (120, 156), "#f2f1ec"); d = ImageDraw.Draw(im)
    for v in (16, 82):
        g = r.uniform(0.25, 1.0, (7, 10, 1)) * np.array((178, 158, 132)) + r.uniform(-16, 16, (7, 10, 3)); g[:2] = g[:2] * 0.4 + 120; im.paste(Image.fromarray(g.clip(0, 255).astype(np.uint8)).resize((88, 58), 3), (16, v))
    return im


def cafe(K, y):
    """Embrace Cafe. Its front is the one of the video of November 2021. The room follows two pictures of the branch at the university of 2019: white wall with frames, shelves, plants and two air conditioners, end wall in triangles, raised ceiling with a warm strip, copper lamps, oak tables, mustard metal chairs.
    That this room lies behind this front is an assumption, and so are the counter with the white brick wall and the cone lamps (from the university's film of 2019) at the south end, and how many tables there are."""
    rng = np.random.default_rng(34); f = y + CAFE["floor"]; h, hh = 2.62, 2.92; x0, x1, (z0, z1) = CAFE["x"], -140.85, CAFE["z"]; K.group = "unlad_in"; m = "cafe_white"
    if "mural" not in UVS: sheet("utc_cafe", dict(mural=cafe_mural(), **{f"photo{k}": cafe_photo(k) for k in range(6)}), 1024)
    K.poly("cafe_floor", [(x0, f + 0.002, z0), (x1 + 0.15, f + 0.002, z0), (x1 + 0.15, f + 0.002, z1), (x0, f + 0.002, z1)], (0, 1, 0)); K.poly(m, [(x0, f, z0), (x0, f, z1), (x0, f + h, z1), (x0, f + h, z0)], (1, 0, 0)); K.poly(m, [(x0, f, z0), (x1, f, z0), (x1, f + h, z0), (x0, f + h, z0)], (0, 0, 1))
    Z = 181.4; hole = lambda a, b, v: (Z - b - z0, Z - a - z0, v, CAFE["top"]); (d0, d1) = CAFE["door"]; E = Face(K, (x1, f, z0), "x"); wall_with_openings(K, E, m, 0, z1 - z0, 0, h, [hole(d0, d1, 0.0), *(hole(a, b, 0.75) for a, b in CAFE["panes"])], 0.009)
    S = Face(K, (x1, f, z1), "z"); wall_with_openings(K, S, m, 0, x1 - x0, 0, h, [(x1 + 153.6 - b, x1 + 153.6 - a, 0.75, CAFE["top"]) for a, b in ((8.6, 10.33),)], 0.009)
    # ceiling with a raised field and a warm strip round it
    a, b, c, d = x0 + 1.15, x1 - 1.25, z0 + 1.55, z1 - 1.85
    for u0, u1, w0, w1 in ((x0, x1, z0, c), (x0, x1, d, z1), (x0, a, c, d), (b, x1, c, d)): K.poly("cafe_white", [(u0, f + h, w0), (u1, f + h, w0), (u1, f + h, w1), (u0, f + h, w1)], (0, -1, 0))
    K.poly("cafe_white", [(a, f + hh, c), (b, f + hh, c), (b, f + hh, d), (a, f + hh, d)], (0, -1, 0)); R = [(a, c), (b, c), (b, d), (a, d)]; mid = ((a + b) / 2, (c + d) / 2)
    for (ax, az), (bx_, bz) in zip(R, R[1:] + R[:1]):
        n = (bz - az, 0, ax - bx_); n = tuple(-q for q in n) if n[0] * (mid[0] - ax) + n[2] * (mid[1] - az) < 0 else n
        for t, v0, v1 in (("cafe_white", h, h + 0.11), ("cafe_cove", h + 0.11, h + 0.21), ("cafe_white", h + 0.21, hh)): K.poly(t, [(ax, f + v0, az), (bx_, f + v0, bz), (bx_, f + v1, bz), (ax, f + v1, az)], n)
    K.group = "unlad_in_d"; joints(K, x0, x1, z0, z1, f); skirting(K, [(x1, z0), (x0, z0), (x0, z1), (x1, z1)][::-1], f, "utc_board", 0.08)
    for x in (x0 + 0.62, x1 - 0.65): [ceiling_panel(K, x, z, f + h, 0.17, 0.17, "cafe_down") for z in np.linspace(z0 + 0.8, z1 - 0.8, 6)]
    for z in (z0 + 0.8, z1 - 0.8): [ceiling_panel(K, x, z, f + h, 0.17, 0.17, "cafe_down") for x in (-144.9, -143.0)]
    for z in (172.35, 173.75, 175.6): K.tube("utc_black", (x0 + 1.0, f + h - 0.05, z), (x0 + 0.93, f + h - 0.17, z), 0.032, 8); K.tube("utc_black", (x0 + 1.0, f + h, z), (x0 + 1.0, f + h - 0.06, z), 0.010, 5)
    # long wall: places measured in the picture, as distances from its north end
    W = Face(K, (x0, f, z1), "X"); D_ = z1 - z0; U = lambda q: D_ - q
    for q in (1.87, 4.90): bx(W, "utc_board", U(q), U(q - 1.07), 2.04, 2.37, 0.0, 0.21, "b"); bx(W, "utc_black", U(q) + 0.07, U(q - 1.07) - 0.07, 2.055, 2.085, 0.21, 0.213, "b")
    for k, (q, v, w, t) in enumerate(((1.92, 1.48, 0.41, 0.51), (1.46, 1.37, 0.40, 0.50), (1.01, 1.27, 0.40, 0.49), (4.22, 1.49, 0.50, 0.55), (4.75, 1.80, 0.42, 0.29), (4.80, 1.21, 0.50, 0.56), (5.40, 1.62, 0.46, 0.40), (5.40, 1.16, 0.46, 0.40))): frame(K, W, f"photo{k % 6}", U(q), v, w, t, 0.0, 0.025, "utc_black")
    for q, v, kind in ((3.72, 2.03, "vine"), (3.72, 1.50, "ball"), (2.74, 1.75, "ball"), (2.74, 1.23, "vine")):
        bx(W, "cafe_oak", U(q), U(q - 0.82), v - 0.045, v, 0.0, 0.20, "b")
        if kind == "ball":
            for i in range(4): p = W.p(U(q) + 0.13 + i * 0.19, v, 0.10); lathe(K, "utc_soil", p[0], p[2], p[1], ((0.033, 0.0), (0.045, 0.055), (0.0, 0.055)), 8); lathe(K, ("utc_leafy", "cafe_violet")[i % 2], p[0], p[2], p[1] + 0.045, ((0.0, 0.0), (0.055, 0.02), (0.062, 0.05), (0.042, 0.085), (0.0, 0.098)), 9)
        else:
            for i in range(2):
                p = W.p(U(q) + 0.24 + i * 0.36, v, 0.10); lathe(K, "utc_brown", p[0], p[2], v + f, ((0.06, 0.0), (0.085, 0.09), (0.0, 0.085)), 8)
                for k in range(22):          # broad leaves that spread and hang over the edge
                    g = k * 2.4 + rng.uniform(-.3, .3); r = rng.uniform(0.05, 0.19); hgt = f + v + 0.20 - 3.2 * r * r + rng.uniform(-.03, .03); c_, s2 = math.cos(g), math.sin(g); l = rng.uniform(0.035, 0.05); at = lambda e, w_: (max(p[0] + c_ * (r + e) - s2 * w_, x0 + 0.01), hgt - e * 0.5, p[2] + s2 * (r + e) + c_ * w_); K.poly("utc_leafy", [at(-l, 0), at(-l * .3, l * .8), at(l * 1.2, 0), at(-l * .3, -l * .8)], (0.3, 1, 0)); K.poly("utc_leafy", [tuple(np.subtract(q_, (0, .001, 0))) for q_ in (at(-l, 0), at(-l * .3, l * .8), at(l * 1.2, 0), at(-l * .3, -l * .8))], (-0.3, -1, 0))
            for o_, n_ in ((0.10, 9), (0.28, 5), (0.66, 6)):
                for i in range(n_):
                    u, dn, l = U(q) + o_ + 0.03 * math.sin(i * 1.1 + o_ * 9) + 0.02 * (-1) ** i, 0.02 + i * 0.036, rng.uniform(0.024, 0.036); t = rng.uniform(-0.9, 0.9); g = [W.p(u + e * math.cos(t) - w_ * math.sin(t), v + 0.05 - dn + e * math.sin(t) + w_ * math.cos(t), 0.212 + 0.012 * (i % 3)) for e, w_ in ((-l * .7, l * .5), (0.0, l * .75), (l * .7, l * .5), (0.0, -l * 1.3))]; K.poly("utc_leafy", g, (W.n[0], 0.3, W.n[1]))
    bx(W, "utc_board", U(0.16), U(0.07), 1.33, 1.45, 0.0, 0.02, "b"); bx(W, "utc_board", U(0.30), U(0.06), 2.10, 2.13, 0.0, 0.20, "b"); bx(W, "utc_black", U(0.26), U(0.10), 2.13, 2.30, 0.03, 0.17, "b")
    N = Face(K, (x0, f, z0), "Z"); shot_of(N, "mural", 0.32, 4.32, 0.08, h, 0.012); bx(N, m, 0.0, 0.32, 0.0, h, 0.0, 0.05, "bYy"); bx(N, m, 4.32, 4.44, 0.0, h, 0.0, 0.05, "bYy")
    # tables: two long ones together at the end wall, square ones along the wall, oblong ones in the middle
    for a_ in CAFE_TABLES: oak_table(K, *a_[:4], f, a_[4])
    for n, (x, z, deg, taken) in enumerate(CAFE_CHAIRS):
        tolix(K, x, z, deg, f); col(K, x - 0.2, x + 0.2, f, f + 0.8, z - 0.2, z + 0.2); q = turned(x, z, deg)(0, 0, 0.46)
        if taken: meal(K, q[0], q[2], f + 0.751, deg, n, rng)
    for x, z in ((-144.30, 174.30), (-144.30, 177.20), (-145.55, 172.10)): lathe(K, "cafe_copper", x, z, f + 1.98, ((0.105, 0.0), (0.150, 0.05), (0.160, 0.10), (0.135, 0.165), (0.07, 0.215), (0.02, 0.235), (0.0, 0.235)), 16); lathe(K, "cafe_copper", x, z, f + 1.982, ((0.0, 0.225), (0.065, 0.205), (0.128, 0.16), (0.152, 0.10), (0.103, 0.0)), 14); lathe(K, "cafe_cove", x, z, f + 1.99, ((0.0, 0.0), (0.032, 0.03), (0.024, 0.08), (0.0, 0.10)), 8); K.tube("utc_black", (x, f + 2.21, z), (x, f + (hh if a < x < b and c < z < d else h), z), 0.005, 4)
    # counter, white brick wall and copper cones at the south end
    xa, xb, za, zb = -146.75, -143.35, 179.35, 179.95; K.box("utc_board", xa, xb, f, f + 0.98, za, zb, "yY"); K.box("cafe_oak", xa - 0.03, xb + 0.03, f + 0.98, f + 1.02, za - 0.04, zb + 0.03); K.box("cafe_oak", xa + 0.02, xb - 0.02, f + 0.10, f + 0.94, za - 0.012, za, "yYZ"); col(K, xa, xb, f, f + 1.1, za, zb); B = Face(K, (x1, f, z1), "z"); wide = -145.05 - x0
    for r in range(1, 35): v = r * 0.075; K.poly("cafe_joint", [B.p((x1 - x0) - wide, v - 0.003, 0.004), B.p(x1 - x0, v - 0.003, 0.004), B.p(x1 - x0, v + 0.003, 0.004), B.p((x1 - x0) - wide, v + 0.003, 0.004)], (0, 0, -1)); [K.poly("cafe_joint", [B.p((x1 - x0) - wide + e - 0.003, v - 0.075, 0.004), B.p((x1 - x0) - wide + e + 0.003, v - 0.075, 0.004), B.p((x1 - x0) - wide + e + 0.003, v, 0.004), B.p((x1 - x0) - wide + e - 0.003, v, 0.004)], (0, 0, -1)) for e in np.arange(0.2 + 0.2 * (r % 2), wide, 0.4)]
    for x in (-146.1, -145.05, -144.0): lathe(K, "cafe_copper", x, 179.65, f + 1.92, ((0.165, 0.0), (0.160, 0.03), (0.05, 0.10), (0.018, 0.20), (0.0, 0.20)), 16); lathe(K, "utc_board", x, 179.65, f + 1.922, ((0.0, 0.085), (0.05, 0.08), (0.155, 0.0)), 14); K.tube("utc_black", (x, f + 2.12, 179.65), (x, f + h, 179.65), 0.005, 4)
    K.box("utc_black", -145.55, -145.20, f + 1.02, f + 1.04, 179.55, 179.80, "y"); K.box("utc_black", -145.53, -145.22, f + 1.10, f + 1.32, 179.60, 179.62); lathe(K, "utc_red", -144.75, 179.55, f + 1.02, ((0.040, 0.0), (0.042, 0.018), (0.030, 0.045), (0.0, 0.055)), 10)
    for i in range(4): K.box("utc_kraft", -146.62, -146.24, f + 1.021 + i * 0.042, f + 1.061 + i * 0.042, 179.44, 179.82, "y")
    m_, uv = UVS["box"]; t = f + 1.230; K.poly(m_, [(-146.24, t, 179.44), (-146.62, t, 179.44), (-146.62, t, 179.82), (-146.24, t, 179.82)], (0, 1, 0), uv)
    zs = lambda s_: Z - d0 - s_
    # tall menu board outside, left of the door
    K.group = "unlad_in_d"; x = -139.72; w, h_ = 0.70, 1.52; a, b = zs(-0.22), zs(-0.22 - w); lean = 0.10; bo = lambda z, v, d=0.0: (x + d - lean * v / h_, y + 0.05 + v, z); m_, uv = UVS["embrace"]; K.poly(m_, [bo(b, 0, .004), bo(a, 0, .004), bo(a, h_, .004), bo(b, h_, .004)], (1, 0.05, 0), uv); K.poly("utc_board", [bo(b, 0, -.012), bo(a, 0, -.012), bo(a, h_, -.012), bo(b, h_, -.012)], (-1, 0, 0)); [beam(K, "utc_black", bo(z, -0.05, -.02), bo(z, h_ * 0.9, -.02), 0.025, 0.02) for z in (a + 0.06, b - 0.06)]; [K.tube("utc_black", bo(z, h_ * 0.85, -.02), (x - 0.42, y, z), 0.010, 5) for z in (a + 0.06, b - 0.06)]
    block(K, [(x0 + 0.05, z0), (x0 + 0.05, z1)], f, f + 2.6, 0.10); block(K, [(x0, z0 + 0.05), (x1, z0 + 0.05)], f, f + 2.6, 0.10); col(K, -140.15, -139.70, y, y + 1.4, zs(-0.22), zs(-0.92))


# x, z, width, depth and foot of the cafe's tables; its chairs: x, z, turn, and whether somebody eats there
CAFE_TABLES = ((-145.50, 172.10, 1.2, 0.9, "legs"), (-144.30, 172.10, 1.2, 0.9, "legs"), (-146.60, 173.85, 0.6, 0.6, "column"), (-146.60, 175.95, 0.6, 0.6, "column"), (-146.60, 177.95, 0.6, 0.6, "column"), (-144.30, 174.30, 1.2, 0.75, "legs"), (-144.30, 177.20, 1.2, 0.75, "legs"), (-141.50, 178.30, 0.6, 0.6, "column"), (-141.50, 172.55, 0.6, 0.6, "column"))
CAFE_CHAIRS = [(x, z + s_ * (d / 2 + 0.17), 0 if s_ < 0 else 180, (i, s_, o) in ((5, -1, 0), (5, 1, 1), (3, 1, 0))) for i, (x_, z, w, d, foot) in enumerate(CAFE_TABLES) if i > 1 for s_ in (-1, 1) for o, x in enumerate((x_ - 0.29, x_ + 0.29) if w > 1 else (x_,))]


# ------------------------------------------------------------------ food yard
# tables: x, z, turn (clockwise, degrees), which of the four chairs are taken. Chair i stands at u = -0.3 or 0.3 along the table, 0 and 1 on its far side, 2 and 3 on the near one.
TABLES = ((-129.6, 173.0, 4, (0, 1, 2, 3)), (-126.9, 172.85, -3, (0, 2, 3)), (-124.0, 173.05, 2, (0, 1, 2, 3)), (-120.9, 173.0, -2, (1, 2, 3)), (-118.0, 173.0, 3, (0, 1, 3)), (-128.3, 177.7, 78, (0, 1, 2)), (-125.95, 176.9, 80, (0, 2, 3)), (-119.6, 179.75, 6, (1, 2)))
GAP = 0.59                       # middle of a chair to the middle line of its table: a guest sits close enough to eat
_bbq = turned(*BBQ)


def seat(t, i):
    """Chair i of a table: x, z of its middle, turn in degrees."""
    x, z, deg = t[:3]; s_ = -1 if i < 2 else 1; q = turned(x, z, deg)(-0.3 if i % 2 == 0 else 0.3, 0, s_ * GAP); return q[0], q[2], deg + (180 if s_ > 0 else 0) + ((i * 37 + int(abs(x) * 10)) % 9 - 4)


def guest(x, z, deg, reach=0.21, *h):
    """Where a sitter's root belongs: below the front edge of the seat, looking away from its back."""
    q = turned(x, z, deg)(0, 0, reach); yaw = -math.radians(deg); yaw = (yaw + math.pi) % (2 * math.pi) - math.pi; return (round(q[0], 3), round(q[2], 3), round(yaw, 3), *h)


def _at(fn, x, z, deg): q = fn(x, 0, z); return round(q[0], 2), round(q[2], 2), round((math.radians(-deg - BBQ[2]) + math.pi) % (2 * math.pi) - math.pi, 3)


SMALL = (-4.62, -3.55, -90)       # little table under the barbecue tent with one guest, as in g1.jpg (in the tent's own coordinates, 0.8 x 0.55 m)
_g = _bbq(-5.24, 0, -3.55)
EAT = [guest(*seat(t, i)) for t in TABLES for i in t[3]] + [guest(_g[0], _g[2], BBQ[2] - 90)]
# seats inside the cafe, a little above the ground outside
EAT += [guest(x, z, d, 0.21, CAFE["floor"]) for x, z, d, taken in CAFE_CHAIRS if taken]
STALL = (-135.35, 170.75)        # middle of the coffee stall, front towards the south
TOYS = (-116.65, 170.45)
VENDORS = [_at(_bbq, -1.62, -3.22, 0), _at(_bbq, -1.16, -4.15, -90), (STALL[0] + 0.25, STALL[1] - 0.10, 0.0), (-121.35, 177.20, 0.1), (TOYS[0] - 0.55, TOYS[1] - 0.05, 0.0)]
QUEUE = [_at(_bbq, 0.62, -3.95, 90), _at(_bbq, 0.70, -4.75, 12), _at(_bbq, 0.62, -5.55, -6), _at(_bbq, 0.78, -6.35, 8), _at(_bbq, 0.66, -7.20, -4), (STALL[0] - 0.35, STALL[1] + 1.55, math.pi)]
# a customer and somebody behind the counter in every shop
INSIDE = [(X_(1.20), 161.95, 0.0, FLOOR), (X_(4.35), 161.60, math.pi, FLOOR), (X_(9.72), 161.18, 0.0, FLOOR), (X_(12.50), 161.62, math.pi, FLOOR), (X_(15.80), 162.34, -2.80, FLOOR), (X_(16.95), 163.02, math.pi, FLOOR), (-145.05, 180.45, math.pi, CAFE["floor"]), (-145.00, 178.85, 0.0, CAFE["floor"])]
SEATED = [(X_(15.59), round(ZN + 0.12 + 1.12 - 0.27, 2), math.pi, FLOOR + 0.09)]          # customer in the barber's chair; its seat is 0.52 m high
# for a stop of the tour: where the visitor stands, the camera and what it looks at, heights above the ground outside
SMOKE = (-124.75, 1.05, 182.10)          # middle of the grill, height above the yard: smoke drifts from here in g1.jpg
STOPS = dict(shop=dict(at=(X_(13.0), 163.2, FLOOR), camera=(X_(9.30), 163.95, FLOOR + 1.60), target=(X_(13.6), 160.9, FLOOR + 1.25)), cafe=dict(at=(-142.4, 175.6, CAFE["floor"]), camera=(-141.85, 176.0, CAFE["floor"] + 1.55), target=(-146.2, 172.6, CAFE["floor"] + 1.30)))


def skewer(K, a, b, mat, n=5, r=0.019):
    """Stick from a to b, its last part covered with flat pieces of grilled meat that touch each other."""
    a, b = np.array(a, float), np.array(b, float); K.tube("utc_oak", a, b, 0.0020, 3); d = b - a; L = np.linalg.norm(d); d /= L; s_ = np.cross(d, (0, 1, 0)); s_ /= np.linalg.norm(s_); u = np.cross(s_, d); k0 = int(abs(a[0]) * 997) % 7
    def ring(t, g, tw): return [tuple(b - d * t + (s_ * math.cos(q + tw) * r + u * math.sin(q + tw) * r * 0.55) * g) for q in np.linspace(0, 2 * math.pi, 5, False)]
    for i in range(n):
        k = (i * 5 + k0) % 7; tw = (k - 3) * 0.16; t = 0.012 + i * 0.034; g = 0.88 + 0.045 * k; loft(K, "food_char" if k == 2 else ("food_meat", "food_glaze")[(i + k0) % 2] if k % 3 == 0 else mat, [ring(t, 0.60, tw), ring(t + 0.017, g, tw), ring(t + 0.034, 0.60, tw)], ends=(i == 0, i == n - 1))


def meal(K, x, z, y, deg, kind, rng):
    """One place laid for a guest who looks along local +z of the turn: plate with rice and skewers or noodles, spoon and fork, drink."""
    with K.transform(turned(x, z, deg)):
        lathe(K, ("utc_plate", "utc_board", "toy_green")[kind % 3], 0, 0, y, ((0.075, 0.0), (0.118, 0.017), (0.080, 0.007), (0.0, 0.006)), 11)
        if kind % 4 != 3: lathe(K, "food_rice", -0.028, 0.012, y + 0.006, ((0.050, 0.0), (0.046, 0.022), (0.026, 0.036), (0.0, 0.040)), 8); [skewer(K, (0.055 + i * 0.028, y + 0.020, -0.135), (0.030 + i * 0.030, y + 0.016, 0.055), "food_glaze") for i in range(1 + kind % 2)]
        else: lathe(K, "food_noodle", 0.0, 0.0, y + 0.006, ((0.074, 0.0), (0.062, 0.018), (0.030, 0.030), (0.0, 0.026)), 9); [K.box(("food_green", "food_meat", "toy_yellow")[i % 3], u, u + 0.018, y + 0.030, y + 0.040, w, w + 0.012, "y") for i, (u, w) in enumerate(((-0.03, 0.01), (0.012, -0.025), (0.02, 0.03), (-0.015, -0.035)))]
        for s_ in (-1, 1): u = s_ * 0.155; K.poly("utc_steel", [(u - 0.005, y + 0.004, -0.075), (u + 0.005, y + 0.004, -0.075), (u + 0.005, y + 0.006, 0.035), (u - 0.005, y + 0.006, 0.035)], (0, 1, 0)); K.poly("utc_steel", [(u - 0.006, y + 0.006, 0.035), (u + 0.006, y + 0.006, 0.035), (u + 0.014, y + 0.004, 0.056), (u + 0.009, y + 0.004, 0.082), (u - 0.009, y + 0.004, 0.082), (u - 0.014, y + 0.004, 0.056)], (0, 1, 0))
        c = (0.20 * (1 if kind % 2 else -1), 0.13); lathe(K, "utc_cupclear", *c, y, ((0.028, 0.0), (0.040, 0.105), (0.037, 0.105)), 9); lathe(K, ("food_tea", "food_berry", "toy_yellow", "food_green")[kind % 4], *c, y, ((0.037, 0.088), (0.0, 0.088)), 7); K.tube(("utc_red", "utc_board")[kind % 2], (c[0], y + 0.06, c[1]), (c[0] + 0.03, y + 0.165, c[1] - 0.01), 0.0035, 4)


def laid(K, y, t, n, rng):
    """Folding table with four plastic chairs; places are laid where somebody sits."""
    x, z, deg, taken = t; T = turned(x, z, deg); K.group = "unlad_in_d"; h = 0.735
    with K.transform(T):
        K.box(("utc_laminate", "table_top")[n % 2], -0.62, 0.62, y + h - 0.028, y + h, -0.385, 0.385); [K.tube("utc_black", (a, y + h - 0.03, b), (a * 1.08, y, b * 1.12), 0.012, 5) for a in (-0.50, 0.50) for b in (-0.29, 0.29)]; [K.tube("utc_black", (a, y + 0.30, -0.30), (a, y + 0.30, 0.30), 0.009, 4) for a in (-0.52, 0.52)]
        a = 0.03 * (1 if n % 2 else -1); lathe(K, "utc_red" if n % 3 else "toy_yellow", a, 0.02, y + h, ((0.026, 0), (0.028, 0.10), (0.012, 0.13), (0.006, 0.165), (0.0, 0.17)), 8); lathe(K, "food_coffee", a - 0.10, -0.03, y + h, ((0.025, 0), (0.026, 0.11), (0.010, 0.135), (0.012, 0.155), (0.0, 0.156)), 8); K.box("utc_board", a + 0.07, a + 0.18, y + h, y + h + 0.075, -0.07, 0.03, "y")
        if n % 2 == 0: lathe(K, "utc_cupclear", a - 0.20, 0.02, y + h, ((0.030, 0), (0.032, 0.15), (0.013, 0.19), (0.013, 0.205)), 9); lathe(K, "utc_label", a - 0.20, 0.02, y + h, ((0.0325, 0.05), (0.0325, 0.12)), 9); lathe(K, "utc_label", a - 0.20, 0.02, y + h, ((0.016, 0.203), (0.016, 0.222), (0.0, 0.222)), 8)
        if n % 2: [K.box("utc_plate", 0.42 - 0.004 * j, 0.60, y + h + j * 0.052, y + h + 0.048 + j * 0.052, -0.09, 0.10, "y") for j in range(1 + n % 3)]
        else: lathe(K, "food_cream", 0.50, 0.03, y + h, ((0.045, 0.0), (0.060, 0.075), (0.063, 0.082), (0.0, 0.084)), 10)
    for i in range(4):
        q = seat(t, i); chair(K, *q, y, ("mono_white", "mono_white", "mono_blue", "mono_white", "mono_white")[n % 5]); col(K, q[0] - 0.2, q[0] + 0.2, y, y + 0.8, q[1] - 0.2, q[1] + 0.2)
        if i in taken: s_ = -1 if i < 2 else 1; p = T(-0.3 if i % 2 == 0 else 0.3, 0, s_ * 0.225); meal(K, p[0], p[2], y + h, deg + (180 if s_ > 0 else 0), i + n * 3, rng)
    col(K, x - 0.45, x + 0.45, y, y + 0.8, z - 0.45, z + 0.45)


def barbecue(K, y, rng):
    """Skewers on the grill and on the trays of the barbecue stand, food in the serving trays, the guest's little table, bottles, extension lead."""
    K.group = "unlad_in_d"
    with K.transform(_bbq):
        for i in range(15): x = -2.02 + i * 0.094; skewer(K, (x + rng.normal(0, .01), y + 1.012, -2.02), (x + rng.normal(0, .012), y + 1.006, -2.42 + rng.normal(0, .02)), ("food_meat", "food_glaze")[rng.integers(2)], 5, 0.019)
        for j, z in enumerate((-3.10, -3.76, -4.42)):
            for i in range(9 if j < 2 else 6): u = -0.60 + i * 0.056; skewer(K, (u, y + 0.99, z + 0.24), (u + rng.normal(0, .006), y + 0.985 + 0.012 * (i % 2), z - 0.20), ("food_glaze", "food_meat")[(i + j) % 2], 5, 0.020)
        for i, m in enumerate(("food_noodle", "food_rice", "food_meat", "food_green")):         # serving trays over their burners
            x = -4.55 + i * 0.62; g = rng.uniform(0.7, 1.0, (7, 6)); a = lambda u, v: (x - 0.25 + 0.5 * u / 6, y + 0.975 + 0.055 * g[u, v] * (min(1, 2.2 * min(u, 6 - u) / 6 + 0.1) * min(1, 2.2 * min(v, 5 - v) / 5 + 0.1)), -5.0 - 0.18 + 0.36 * v / 5)
            for u in range(6):
                for v in range(5): K.poly(m, (a(u, v), a(u + 1, v), a(u + 1, v + 1)), (0, 1, 0), smooth=True); K.poly(m, (a(u, v), a(u + 1, v + 1), a(u, v + 1)), (0, 1, 0), smooth=True)
            K.tube("utc_steel", (x + 0.05, y + 1.02, -4.98), (x + 0.24, y + 1.12, -4.70), 0.006, 4)
        # loudspeaker, extension lead and fan lamp on cables under the roof, a tube on the truss
        K.box("utc_black", -1.60, -1.34, y + 2.52, y + 2.95, -4.40, -4.20); K.tube("iron_black", (-1.47, y + 2.95, -4.30), (-1.47, y + 3.55, -4.30), 0.006, 4); K.box("cl_grey", -1.50, -1.41, y + 2.10, y + 2.45, -4.28, -4.22)
        for a, b in (((-1.60, y + 3.45, -4.3), (-1.66, y + 2.75, -4.28)), ((-1.66, y + 2.75, -4.28), (-1.52, y + 2.38, -4.25)), ((-1.36, y + 3.40, -4.3), (-1.40, y + 2.45, -4.25)), ((-1.45, y + 2.10, -4.25), (-1.38, y + 1.10, -4.4))): K.tube("iron_black", a, b, 0.005, 3)
        for q in np.radians((20, 140, 260)): K.poly("utc_black", [(-3.05 + a * math.cos(q) - b * math.sin(q), y + 3.20 - 0.05 * a, -5.10 + a * math.sin(q) + b * math.cos(q)) for a, b in ((0.05, -0.05), (0.36, -0.075), (0.36, 0.075), (0.05, 0.05))], (0, -1, 0))
        lathe(K, "utc_black", -3.05, -5.10, y + 3.17, ((0.0, 0.0), (0.07, 0.03), (0.05, 0.12), (0.0, 0.14)), 10); K.tube("iron_black", (-3.05, y + 3.30, -5.10), (-3.05, y + 4.2, -5.10), 0.006, 4); tube_lamp(K, (-4.9, -3.12), (-3.7, -3.12), y + 2.86)
        # little table: cups, water, a bowl, as on the photograph
        x, z, _ = SMALL; h = y + 0.735; K.box("utc_laminate", x - 0.40, x + 0.40, h - 0.03, h, z - 0.275, z + 0.275); [K.box("utc_black", x + a - 0.015, x + a + 0.015, y, h - 0.03, z + b - 0.015, z + b + 0.015, "yY") for a in (-0.35, 0.35) for b in (-0.22, 0.22)]
        for a, b in ((0.10, -0.14), (0.30, 0.10)): lathe(K, "utc_cupclear", x + a, z + b, h, ((0.032, 0), (0.034, 0.15), (0.013, 0.195), (0.013, 0.21)), 10); lathe(K, "utc_label", x + a, z + b, h, ((0.0345, 0.06), (0.0345, 0.13)), 10); lathe(K, "utc_board", x + a, z + b, h, ((0.017, 0.208), (0.017, 0.23), (0.0, 0.23)), 8)
        lathe(K, "utc_board", x + 0.16, z + 0.06, h, ((0.036, 0.0), (0.048, 0.085), (0.050, 0.09), (0.030, 0.12), (0.0, 0.128)), 12); lathe(K, "utc_red", x + 0.16, z + 0.06, h, ((0.0385, 0.012), (0.0465, 0.062)), 12); col(K, x - 0.4, x + 0.4, y, y + 0.8, z - 0.28, z + 0.28)
    p, q = _bbq(-5.24, 0, -3.55), _bbq(-4.80, 0, -3.55); chair(K, p[0], p[2], BBQ[2] - 90, y, "mono_white"); meal(K, q[0], q[2], y + 0.735, BBQ[2] - 90, 4, rng)


def coffee(K, y, rng):
    """Coffee stall after g2.jpg: white panels, tubes that run from front to back under a low ceiling, open hatch on the left, brown ribbed front below a white counter, three boards leaning side by side, pump, jars, airpot. Where it stands in the yard is not known."""
    K.group = "unlad_in"
    with K.transform(lambda x, yy, z: (x + STALL[0], yy, z + STALL[1])):
        w, d0, d1, c, t = 1.25, -0.95, 0.90, y + 1.02, y + 2.18
        K.box("utc_panel", w - 0.05, w, y + 0.05, t, d0, d1, "y"); K.box("utc_panel", -w, -w + 0.05, y + 0.05, c - 0.09, d0, d1, "y"); K.box("utc_panel", -w, -w + 0.05, c - 0.09, t, d0, d0 + 0.42, "yY")
        K.box("utc_panel", -w + 0.05, w - 0.05, y + 0.05, t, d0, d0 + 0.05, "yxX"); K.box("utc_panel", -w - 0.04, w + 0.04, t, t + 0.10, d0 - 0.04, d1 + 0.22); K.poly("unlad_kerb", [(-w, y + 0.05, d0), (w, y + 0.05, d0), (w, y + 0.05, d1), (-w, y + 0.05, d1)], (0, 1, 0))
        K.group = "unlad_in_d"; K.box("utc_board", -w - 0.02, w + 0.02, c - 0.055, c, d1 - 0.62, d1 + 0.05); n = 30
        K.box("utc_steel", -w + 0.005, -w + 0.045, t - 0.09, t, d0 + 0.42, d1 - 0.05, "Y"); K.box("utc_panel", -w, -w + 0.05, c - 0.055, t, d1 - 0.05, d1, "yY"); K.box("utc_panel", -w + 0.05, w - 0.05, t - 0.10, t, d1 - 0.05, d1, "xXY")
        for i in range(n):                    # ribbed cladding of the front
            a, b = -w + 2 * w * i / n, -w + 2 * w * (i + 1) / n; m = (a + b) / 2; K.poly("utc_brown", [(a, y + 0.06, d1), (m, y + 0.06, d1 + 0.016), (m, c - 0.055, d1 + 0.016), (a, c - 0.055, d1)], (-0.4, 0, 1)); K.poly("utc_brown", [(m, y + 0.06, d1 + 0.016), (b, y + 0.06, d1), (b, c - 0.055, d1), (m, c - 0.055, d1 + 0.016)], (0.4, 0, 1))
        K.poly("utc_brown", [(-w, y + 0.06, d1 - 0.03), (w, y + 0.06, d1 - 0.03), (w, c - 0.055, d1 - 0.03), (-w, c - 0.055, d1 - 0.03)], (0, 0, -1)); K.box("utc_board", -w + 0.05, w - 0.05, y + 0.84, y + 0.88, d0 + 0.05, d0 + 0.50); K.box("utc_panel", -w + 0.05, w - 0.05, y + 0.05, y + 0.84, d0 + 0.46, d0 + 0.50, "yYxX")
        for x in (-0.86, -0.02, 0.80): K.box("utc_board", x - 0.025, x + 0.025, t - 0.045, t, d0 + 0.05, d1 - 0.05, "Yz")
        for z in (-0.28, 0.42): K.box("utc_board", -w + 0.05, w - 0.05, t - 0.044, t, z - 0.02, z + 0.02, "Y")
        tube_lamp(K, (-0.42, 0.78), (-0.42, -0.12), t - 0.04); tube_lamp(K, (0.36, 0.78), (0.36, -0.12), t - 0.04)
        for k, a, b in (("iced", -0.63, -0.285), ("fusion", -0.272, 0.148), ("hot", 0.154, 0.577)):     # boards lean back against what stands behind them
            h, z, g = 0.588, d1 - 0.05, 0.235; q = lambda u, v, o=0.0: (u, c + 0.002 + v, z - g * v / h + o); m, uv = UVS[k]; K.poly(m, [q(a, 0), q(b, 0), q(b, h), q(a, h)], (0, 0.1, 1), uv); K.poly("utc_board", [q(a, 0, -.006), q(b, 0, -.006), q(b, h, -.006), q(a, h, -.006)], (0, 0, -1))
        # white box with a cap on it, brass pump, airpot with its lever, syrups, jars
        z = d1 - 0.05; K.box("utc_board", -0.68, -0.28, c, c + 0.68, z - 0.50, z - 0.30, "y"); lathe(K, "utc_board", -0.55, z - 0.40, c + 0.68, ((0.095, 0.0), (0.098, 0.045), (0.06, 0.10), (0.0, 0.11)), 14); K.poly("utc_board", [(-0.66, c + 0.688, z - 0.42), (-0.62, c + 0.688, z - 0.33), (-0.71, c + 0.683, z - 0.31), (-0.75, c + 0.683, z - 0.39)], (0, 1, 0))
        lathe(K, "food_tea", -0.10, z - 0.31, c, ((0.045, 0), (0.045, 0.42), (0.02, 0.47)), 10); K.tube("utc_brass", (-0.10, c + 0.46, z - 0.31), (-0.10, c + 0.66, z - 0.31), 0.015, 8); lathe(K, "utc_brass", -0.10, z - 0.31, c + 0.645, ((0.018, 0.0), (0.040, 0.012), (0.040, 0.050), (0.0, 0.053)), 12); K.tube("utc_brass", (-0.08, c + 0.655, z - 0.31), (-0.03, c + 0.60, z - 0.28), 0.012, 6)
        lathe(K, "utc_leather", 0.55, z - 0.42, c, ((0.12, 0.0), (0.15, 0.03), (0.165, 0.45), (0.162, 0.56), (0.13, 0.68), (0.05, 0.735), (0.0, 0.74)), 18); lathe(K, "utc_steel", 0.55, z - 0.42, c, ((0.167, 0.50), (0.167, 0.525)), 18); beam(K, "utc_black", (0.55, c + 0.735, z - 0.42), (0.43, c + 0.845, z - 0.38), 0.055, 0.022, True)
        for (x, q), L in (((-0.76, z - 0.10), (("food_noodle", 0.0, 0.21), ("food_coffee", 0.21, 0.42), ("utc_red", 0.42, 0.60))), ((-0.93, z - 0.13), (("food_cream", 0.0, 0.24), ("food_tea", 0.24, 0.40)))):
            for m, a, b in L: lathe(K, m, x, q, c, ((0.070, a), (0.075, b - 0.035), (0.066, b - 0.02)), 12); lathe(K, "utc_red" if m == "utc_red" else "utc_cupclear", x, q, c, ((0.069, b - 0.025), (0.069, b - 0.002), (0.0, b - 0.002)), 12)
        for i in range(6): bottle(K, 0.02 + i * 0.075, c, z - 0.36 + 0.05 * (i % 2), ("food_tea", "food_berry", "toy_green", "food_cream", "food_coffee", "cl_purple")[i], 0.27, 0.030, "utc_board")
        for i in range(4): [lathe(K, "utc_cupclear", -0.95 + i * 0.12, d0 + 0.26, y + 0.88 + j * 0.055, ((0.028, 0.0), (0.042, 0.10), (0.040, 0.10)), 9) for j in range(4)]
        K.box("utc_steel", 0.15, 0.62, y + 0.88, y + 1.26, d0 + 0.10, d0 + 0.45, "y"); K.box("utc_black", 0.18, 0.59, y + 0.96, y + 1.12, d0 + 0.45, d0 + 0.455, "z")
        for q in ((-w, w, d1 - 0.62, d1 + 0.05), (-w, w, d0, d0 + 0.50), (-w, -w + 0.05, d0, d1), (w - 0.05, w, d0, d1)): col(K, q[0], q[1], y, y + (1.9 if q[3] - q[2] > 1 else 1.1), q[2], q[3])


def toys(K, y, rng):
    """Toy and bag stall under a blue sheet, after g1.jpg: white pipe frame, wire grids full of bags and caps, a table with small things, an inflated pink animal."""
    K.group = "unlad_in_d"
    with K.transform(lambda x, yy, z: (x + TOYS[0], yy, z + TOYS[1])):
        w, d0, d1 = 1.30, -0.85, 0.80
        for x in (-w, w):
            for z in (d0, d1): K.tube("utc_panel", (x, y, z), (x, y + (2.30 if z < 0 else 2.12), z), 0.018, 6)
        for a, b in (((-w, 2.30, d0), (w, 2.30, d0)), ((-w, 2.12, d1), (w, 2.12, d1)), ((-w, 2.30, d0), (-w, 2.12, d1)), ((w, 2.30, d0), (w, 2.12, d1))): K.tube("utc_panel", (a[0], y + a[1], a[2]), (b[0], y + b[1], b[2]), 0.016, 5)
        S = [[(-w - 0.12 + (2 * w + 0.24) * i / 8, y + 2.33 - 0.19 * (j / 3) - 0.035 * math.sin(math.pi * i / 8) ** 2 * (1 if j in (1, 2) else 0.4), d0 - 0.1 + (d1 - d0 + 0.25) * j / 3) for j in range(4)] for i in range(9)]; edge = [(q[3][0], q[3][1] - 0.30 - 0.05 * math.sin(i * 1.9), q[3][2] + 0.02) for i, q in enumerate(S)]
        for i in range(8):
            for q in [(S[i][j], S[i + 1][j], S[i + 1][j + 1], S[i][j + 1]) for j in range(3)] + [(S[i][3], S[i + 1][3], edge[i + 1], edge[i])]:
                for s_ in (1, -1): n = (0, s_, 0) if q[2] is not edge[i + 1] else (0, 0, s_); K.poly("tent_blue", [(p[0], p[1] - (0.012 if s_ < 0 else 0), p[2] - (0.012 if s_ < 0 and n[2] else 0)) for p in q], n)
        def grid(a, b, h0, h1, step=0.095):
            L = math.dist(a, b); k = int(L / step)
            for i in range(k + 1): p = (a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k); K.tube("utc_panel", (p[0], y + h0, p[1]), (p[0], y + h1, p[1]), 0.0032, 3)
            for i in range(int((h1 - h0) / 0.19) + 1): v = h0 + i * 0.19; K.tube("utc_panel", (a[0], y + v, a[1]), (b[0], y + v, b[1]), 0.0038, 3)
        grid((-w + 0.02, d0 + 0.03), (w - 0.02, d0 + 0.03), 0.62, 2.14); grid((-w + 0.02, d0 + 0.05), (-w + 0.02, d1 - 0.05), 0.75, 2.05); C = ("cl_red", "cl_teal", "cl_pink", "cl_navy", "cl_mustard", "cl_purple", "cl_black", "cl_orange", "cl_sky", "cl_green")
        for i in range(8): bag(K, C[rng.integers(10)], -1.10 + i * 0.31, y + 1.42 + 0.10 * (i % 2), d0 + 0.13, rng.normal(0, .1), 0.25, 0.28, 0.09)
        for i in range(7): x = -1.02 + i * 0.34; lathe(K, C[(i * 3) % 10], x, d0 + 0.12, y + 1.02 + 0.05 * (i % 2), ((0.095, 0.0), (0.092, 0.05), (0.055, 0.10), (0.0, 0.112)), 10); K.box(C[(i * 3) % 10], x - 0.07, x + 0.07, y + 1.01 + 0.05 * (i % 2), y + 1.025 + 0.05 * (i % 2), d0 + 0.18, d0 + 0.30)
        for i in range(6): bag(K, C[(i * 7 + 2) % 10], -w + 0.10, y + 1.30 + 0.32 * (i % 2), d0 + 0.32 + (i // 2) * 0.42, math.pi / 2, 0.22, 0.24, 0.08)
        for i, (m, v) in enumerate((("toy_yellow", 1.42), ("cl_orange", 1.60), ("toy_pink", 1.36))): x = w - 0.10; z = d0 + 0.45 + i * 0.36; lathe(K, m, x, z, y + v, ((0.095, 0.0), (0.09, 0.05), (0.05, 0.10), (0.0, 0.11)), 10); K.tube("utc_panel", (x, y + v + 0.11, z), (x, y + 2.10, z), 0.003, 3)
        # table with a blue cloth: boxes, balls, dolls
        K.box("cl_blue", -w + 0.15, w - 0.15, y + 0.02, y + 0.80, 0.18, 0.72, "y")
        for i in range(20):
            x, z, k = -w + 0.26 + rng.random() * (2 * w - 0.52), 0.25 + rng.random() * 0.40, rng.integers(2); m = ("toy_pink", "toy_yellow", "toy_blue", "toy_green", "utc_red", "cl_white", "cl_purple")[rng.integers(7)]; v = y + 0.80
            if k == 0: lathe(K, m, x, z, v, ((0.0, 0.0), (0.035, 0.012), (0.045, 0.045), (0.035, 0.078), (0.0, 0.09)), 8)
            elif k == 1: a, b, h = rng.uniform(.03, .07), rng.uniform(.03, .05), rng.uniform(.05, .16); K.box(m, x - a, x + a, v, v + h, z - b, z + b, "y")
        for v in (0.80, 0.95, 1.10): K.box("utc_board", -0.98, -0.62, y + v, y + v + 0.015, 0.36, 0.56)
        for x in (-0.98, -0.635): K.box("utc_board", x, x + 0.015, y + 0.80, y + 1.12, 0.36, 0.56, "yY")
        for a, b, h, r in ((0.98, -0.30, 0.0, 0.16), (0.98, -0.12, 0.22, 0.11), (0.90, -0.02, 0.38, 0.07)): lathe(K, "toy_pink", a, b, y + h, ((0.0, 0.0), (r * 0.7, r * 0.2), (r, r), (r * 0.7, r * 1.75), (0.0, r * 2)), 12)
        for q in ((-w, w, d0 - 0.05, d0 + 0.2), (-w + 0.1, w - 0.1, 0.15, 0.75), (-w - 0.05, -w + 0.2, d0, d1)): col(K, q[0], q[1], y, y + 1.6, q[2], q[3])


def game(K, y):
    """Banner on the counter of the ball game, folded round its left corner."""
    K.group = "unlad_in_d"; m, uv = UVS["ball"]; (a, b), (c, d) = uv[0], uv[2]; k = 0.085
    with K.transform(turned(-121.4, 178.0, -6)): h0, h1 = y + 0.40, y + 0.80; e = a + (c - a) * k; K.poly(m, [(-0.765, h0, 0.352), (0.60, h0, 0.352), (0.60, h1, 0.352), (-0.765, h1, 0.352)], (0, 0, 1), [(e, b), (c, b), (c, d), (e, d)]); K.poly(m, [(-0.766, h0, 0.225), (-0.766, h0, 0.352), (-0.766, h1, 0.352), (-0.766, h1, 0.225)], (-1, 0, 0), [(a, b), (e, b), (e, d), (a, d)])


# ------------------------------------------------------------------ food hall round the court
# Solved from the picture of October 2025 (camera at -96.75, 1.42, 143.3, looking north; mean error 3 px against the tent legs of the satellite plan): posts, tents of the stalls, the photographer's row of tables.
# The other rows, and what stands outside the picture, are an estimate.
LEGS = (120.3, 124.0, 127.7, 131.3, 135.0, 138.6, 142.3)
ROWS, GROUPS = (-96.87, -100.15, -102.45), ((120.7, 3), (127.9, 3), (135.55, 4))
BOOTHS = [  # x, z, turn, valance, crown, kind, half length
    (-93.25, 134.05, 90, "hall_red", "hall_white", "red", 1.5), (-93.25, 127.3, 90, "hall_mint", "hall_mint", "orange", 2.25), (-93.25, 121.1, 90, "hall_mint", "hall_white", "shelves", 1.5),
    (-97.48, 116.50, 0, "hall_mint", "hall_white", "dark", 1.32), (-107.25, 120.9, -90, "hall_mint", "hall_white", "shelves", 1.5)]


def _hall_seats():
    """All chairs of the hall: x, z, turn, and whether somebody sits there."""
    out = []; n = 0
    for x in ROWS:
        for g, (z, tables) in enumerate(GROUPS):
            for t in range(tables):
                for k in range(4): s_ = 1 if k < 2 else -1; n += 1; out.append((x + s_ * (0.375 + 0.21), z + 0.9 + t * 1.8 + (-0.42 if k % 2 else 0.42), 90 * s_ + (n * 29) % 11 - 5, (n * 7 + g) % 12 < 7))
    return out


def _booth(b, u, v): q = turned(b[0], b[1], b[2])(u, 0, v); return round(q[0], 2), round(q[2], 2)
def _face(deg): return round((math.radians(-deg) + math.pi) % (2 * math.pi) - math.pi, 3)


EAT += [guest(x, z, d) for x, z, d, taken in _hall_seats() if taken]          # students at the long tables
VENDORS += [(*_booth(b, u, 0.15), _face(b[2])) for b, u in zip(BOOTHS, (0.55, -0.5, 0.3, 0.55, 0.2))] + [(-95.25, 115.6, 0.0), (-101.2, 115.5, 0.0), (-103.0, 115.5, 0.0)]
QUEUE += [(*_booth(b, u, 1.62), _face(b[2] + 180)) for b, u in zip(BOOTHS[:4], (-0.75, 0.9, 0.2, 0.0))] + [(-95.2, 117.65, math.pi), (-101.9, 117.7, math.pi), (-101.9, 118.45, math.pi)]
STOPS["hall"] = dict(at=(-96.80, 144.0, 0.0), camera=(-96.75, 143.55, 1.60), target=(-96.95, 130.0, 1.15))
HALL_BOX = dict(min=(-110.0, -0.2, 111.6), max=(-88.8, 3.6, 157.0))           # for the light of the page, heights above the yard


def shell_chair(K, x, z, deg, y):
    """Black plastic shell with slots in the back on thin metal legs, a paper label on some of them."""
    with K.transform(turned(x, z, deg)):
        m = "hall_chair"; K.box(m, -0.21, 0.21, y + 0.415, y + 0.435, -0.20, 0.21); e = lambda v, o: -0.215 - (v - 0.43) * 0.22 + o
        for a, b, c, d in ((-0.21, -0.15, 0.50, 0.80), (0.15, 0.21, 0.50, 0.80), (-0.15, 0.15, 0.70, 0.80), (-0.15, 0.15, 0.58, 0.64)):
            for o, n in ((0.0, 1), (-0.012, -1)): K.poly(m, [(a, y + c, e(c, o)), (b, y + c, e(c, o)), (b, y + d, e(d, o)), (a, y + d, e(d, o))], (0, 0.2 * n, n))
        if int(abs(x * 7 + z * 13)) % 3 == 0: K.poly("utc_paper", [(-0.05, y + 0.715, e(0.715, -0.016)), (0.05, y + 0.715, e(0.715, -0.016)), (0.05, y + 0.785, e(0.785, -0.016)), (-0.05, y + 0.785, e(0.785, -0.016))], (0, 0.2, -1))
        for s_ in (-1, 1): K.tube("utc_steel", (s_ * 0.17, y + 0.42, 0.14), (s_ * 0.21, y, 0.20), 0.010, 3); K.tube("utc_steel", (s_ * 0.18, y + 0.52, -0.232), (s_ * 0.21, y, -0.24), 0.010, 3)


def booth(K, b, y, rng):
    """Small folding tent with lamps along its hem and a food counter under it; the front looks along local +z."""
    x, z, deg, top, crown, kind, L = b; w = 1.5; e, p, v = y + 2.04, y + 3.08, y + 1.76; T = turned(x, z, deg)
    with K.transform(T):
        C = [(-L, -w), (L, -w), (L, w), (-L, w)]
        for (a, b_), (c, d) in zip(C, C[1:] + C[:1]):
            mx, mz = (a + c) / 2, (b_ + d) / 2; k = math.hypot(mx, mz); n = (mx / k, 0, mz / k); m = 6; t = np.linspace(0, 1, m + 1)
            hem = lambda i: (a + (c - a) * t[i], e - 0.05 * math.sin(math.pi * t[i]), b_ + (d - b_) * t[i]); mid = lambda i: (hem(i)[0] * 0.45, e + (p - e) * 0.42 - 0.03 * math.sin(math.pi * t[i]), hem(i)[2] * 0.45)
            for s_, o in ((1, 0.0), (-1, 0.012)):
                lo = lambda q: (q[0], q[1] - o, q[2])
                for i in range(m): K.poly(crown, [lo(hem(i)), lo(hem(i + 1)), lo(mid(i + 1)), lo(mid(i))], (n[0] * .5 * s_, s_, n[2] * .5 * s_), smooth=True); K.poly(crown, [lo(mid(i)), lo(mid(i + 1)), lo((0, p, 0))], (n[0] * .5 * s_, s_, n[2] * .5 * s_), smooth=True)
                q_ = lambda i, f: (hem(i)[0] - n[0] * o + n[0] * f * 0.02 * math.sin(i * 2.4), hem(i)[1] if f == 0 else v + 0.018 * math.sin(i * 1.7 + a), hem(i)[2] - n[2] * o + n[2] * f * 0.02 * math.sin(i * 2.4))
                for i in range(m): K.poly(top, [q_(i, 0), q_(i + 1, 0), q_(i + 1, 1), q_(i, 1)], (n[0] * s_, 0, n[2] * s_), smooth=True)
        for a, b_ in C: K.box("utc_panel", a * 0.985 - 0.02, a * 0.985 + 0.02, y, e - 0.02, b_ * 0.985 - 0.02, b_ * 0.985 + 0.02, "yY")
        for i in range(int(L * 9)): u = -L + 0.06 + i * 0.222; h = v - 0.035 - 0.02 * math.sin(i * 1.3); K.poly("hall_bulb", [(u - 0.011, h - 0.011, w + 0.012), (u + 0.011, h - 0.011, w + 0.012), (u + 0.011, h + 0.011, w + 0.012), (u - 0.011, h + 0.011, w + 0.012)], (0, 0, 1))
        c0, c1, f = -L + 0.28, L - 0.28, 1.14; mat = {"red": "utc_steel", "orange": "cl_orange", "shelves": "utc_board", "dark": "utc_board"}[kind]
        if kind == "red":            # menu board with a green head on the left, brown post, steel and dark red counter on the right, striped blue cloth behind
            m, uv = UVS["hallmenu"]; K.box("utc_board", -1.42, -0.20, y + 0.32, y + 1.12, 1.38, 1.42); K.poly(m, [(-1.40, y + 0.33, 1.424), (-0.22, y + 0.33, 1.424), (-0.22, y + 1.10, 1.424), (-1.40, y + 1.10, 1.424)], (0, 0, 1), uv); K.box("utc_brown", -0.16, 0.02, y, y + 1.74, 1.28, 1.40, "y"); c0 = 0.12
            for i in range(9): a, b_ = 0.10 + i * 0.145, 0.10 + (i + 1) * 0.145; K.poly(("hall_blue", "cl_blue")[i % 2], [(a, y + 0.95, -0.55 + 0.03 * (i % 2)), (b_, y + 0.95, -0.55 + 0.03 * ((i + 1) % 2)), (b_, y + 1.62, -0.55 + 0.03 * ((i + 1) % 2)), (a, y + 1.62, -0.55 + 0.03 * (i % 2))], (0, 0, 1))
            K.box("utc_board", -L + 0.12, L - 0.12, y + 0.02, y + 1.72, -1.40, -1.36); [K.box("utc_steel", -L + 0.12, L - 0.12, y + h, y + h + 0.025, -1.36, -1.02) for h in (0.45, 0.88, 1.30)]          # the picture of October 2025 shows no gap behind the stall; what stands on its shelves is an estimate
            [K.box(rng.choice(("food_box", "utc_plate", "cl_wine", "utc_cupclear")) if "food_box" in look.SPEC else rng.choice(("utc_plate", "cl_wine", "utc_cupclear")), u, u + 0.17, y + h, y + h + rng.uniform(0.10, 0.26), -1.32, -1.10) for h in (0.475, 0.905, 1.325) for u in np.arange(-L + 0.2, L - 0.35, 0.24) if rng.random() < 0.8]
            K.box("cl_wine", 0.75, c1, y + 0.06, y + 0.90, f, f + 0.006, "yYz"); K.box("utc_panel", 0.05, 0.75, y + 1.40, y + 1.66, 0.55, 0.58)
            K.box("utc_steel", -1.36, -0.24, y + 0.32, y + 0.90, 0.80, 1.37, "y"); [lathe(K, ("food_noodle", "food_bread", "food_glaze")[i % 3], -1.16 + i * 0.26, 1.10, y + 0.90, ((0.09, 0.0), (0.10, 0.10), (0.05, 0.15), (0.0, 0.16)), 8) for i in range(4)]
        K.box(mat, c0, c1, y + 0.05, y + 0.90, f - 0.52, f, "yY"); K.box("utc_steel" if kind == "red" else "utc_board", c0 - 0.04, c1 + 0.04, y + 0.90, y + 0.94, f - 0.57, f + 0.05)
        if kind == "orange":
            for u in (-0.8, 0.8): K.poly("utc_board", [(u + 0.34 * math.cos(q), y + 0.47 + 0.30 * math.sin(q), f + 0.004) for q in np.linspace(0, 2 * math.pi, 14, False)], (0, 0, 1))
            for u in (-1.9, -1.35): [K.tube("iron_black", (u, y, w_), (u, y + 1.62, w_), 0.010, 4) for w_ in (1.28, 1.58)]
            for v_ in (0.62, 1.05, 1.45): shelf(K, -1.92, -1.33, y + v_, 1.27, 1.59, "utc_black", 0.015); [K.box(("toy_yellow", "utc_board", "utc_red")[i], -1.86 + i * 0.18, -1.74 + i * 0.18, y + v_, y + v_ + 0.13 + 0.03 * i, 1.36, 1.48, "y") for i in range(3)]
        if kind == "dark":           # dark kiosk, sign with letters that nobody can read, white counter, warm food pictures on the left
            K.box("utc_black", -0.10, 0.22, y, y + 1.76, 0.75, 1.16, "y"); m, uv = UVS["hallsign"]; K.box("utc_black", 0.22, 1.24, y + 1.56, y + 1.78, 1.10, 1.15); K.poly(m, [(0.24, y + 1.57, 1.154), (1.22, y + 1.57, 1.154), (1.22, y + 1.77, 1.154), (0.24, y + 1.77, 1.154)], (0, 0, 1), uv)
            K.box("cl_mustard", -1.12, -0.12, y + 0.94, y + 1.70, 0.05, 0.09); K.box("utc_red", -0.55, -0.12, y + 0.55, y + 0.86, f, f + 0.006, "yYz"); K.box("utc_red", 0.62, 0.80, y + 0.36, y + 0.62, f, f + 0.006, "yYz")
        for v_ in (1.10, 1.45, 1.76): shelf(K, -L + 0.3, 0.0, y + v_ - 0.06, -1.32, -1.02, "utc_steel", 0.02); [K.box(("utc_red", "food_green", "toy_yellow", "cl_blue", "utc_kraft", "utc_board")[int(rng.integers(6))], u, u + 0.12, y + v_ - 0.06, y + v_ + rng.uniform(0.04, 0.17), -1.24, -1.10, "yz") for u in np.arange(-L + 0.34, -0.14, 0.17)] if v_ < 1.7 else None
        u = c1 - 0.55; K.box("utc_steel", u, c1 - 0.05, y + 0.94, y + 1.16, f - 0.46, f - 0.08, "y"); K.box("utc_black", u - 0.42, u - 0.12, y + 0.94, y + 1.22, f - 0.44, f - 0.14, "y")
        for i in range(4): lathe(K, ("utc_cupclear", "utc_paper")[i % 2], c0 + 0.12 + i * 0.10, f - 0.18, y + 0.94, ((0.038, 0.0), (0.045, 0.20 + 0.05 * (i % 2)), (0.0, 0.205 + 0.05 * (i % 2))), 7)
    q = [T(a, 0, c) for a, c in ((-L + 0.2, f - 0.66), (L - 0.2, f + 0.06))]; col(K, min(q[0][0], q[1][0]), max(q[0][0], q[1][0]), y, y + 1.2, min(q[0][2], q[1][2]), max(q[0][2], q[1][2]))


def hall(K, y):
    """The food hall: stalls under the open wings, long tables in the court, as in the picture of October 2025."""
    rng = np.random.default_rng(51); K.group = "unlad_in_d"; h = y + 0.74
    for b in BOOTHS: booth(K, b, y, rng)
    # bright white stall along the north wall, posters too small to read; blue and white kiosk next to the dark one
    K.box("utc_panel", -104.3, -99.25, y, y + 2.08, 114.72, 114.78, "y"); K.box("utc_board", -104.1, -100.0, y + 0.04, y + 0.92, 116.15, 116.62, "y"); K.box("utc_steel", -104.14, -99.96, y + 0.92, y + 0.95, 116.10, 116.67); col(K, -104.15, -99.95, y, y + 1.2, 116.1, 116.67); col(K, -104.3, -99.25, y, y + 2, 114.70, 114.8)
    for i in range(11): u = -104.05 + i * 0.43; v, a, c = y + 1.12 + 0.34 * (i % 2) + rng.uniform(0, .1), rng.uniform(.10, .15), rng.uniform(.10, .18); K.poly(("cl_mustard", "food_green", "utc_red", "cl_grey", "toy_yellow", "cl_brown")[i % 6], [(u - a, v - c, 114.785), (u + a, v - c, 114.785), (u + a, v + c, 114.785), (u - a, v + c, 114.785)], (0, 0, 1))
    for i in range(9): lathe(K, ("utc_cupclear", "food_berry", "utc_board")[i % 3], -103.8 + i * 0.42, 116.35, y + 0.95, ((0.05, 0.0), (0.06, 0.18 + 0.05 * (i % 2)), (0.0, 0.19 + 0.05 * (i % 2))), 8)
    a, b, c = -95.85, -94.60, 116.75; K.box("cl_blue", a, b, y + 0.04, y + 0.62, c - 0.5, c, "yY"); K.box("utc_board", a, b, y + 0.62, y + 0.96, c - 0.52, c + 0.02); K.box("cl_blue", a, b, y + 1.64, y + 1.84, c - 0.04, c); K.box("cl_blue", a, a + 0.24, y + 0.96, y + 1.64, c - 0.5, c - 0.02, "yY"); K.box("toy_yellow", b - 0.32, b - 0.24, y + 0.96, y + 1.64, c - 0.06, c - 0.02, "yY"); K.box("cl_sky", b - 0.24, b, y + 0.96, y + 1.64, c - 0.06, c - 0.02, "yY"); K.box("utc_board", a, b, y + 0.04, y + 1.84, c - 1.6, c - 1.56, "y"); col(K, a, b, y, y + 1.2, c - 0.52, c + 0.02)
    # boards with pictures of the food at the south end of the eastern row
    x = -94.62; [K.box("utc_brown", x, x + 0.05, y, y + 1.80, z - 0.03, z + 0.03, "y") for z in (136.22, 137.12)]
    for m, z0, z1, v0, v1, o in (("cl_mustard", 136.25, 136.75, 0.98, 1.72, 0), ("utc_red", 136.75, 137.09, 1.28, 1.72, 0), ("food_green", 136.75, 137.09, 0.98, 1.28, 0), ("utc_board", 136.32, 136.92, 0.42, 0.88, 0), ("food_green", 136.40, 136.84, 0.48, 0.62, 0.006), ("food_bread", 136.32, 136.62, 1.12, 1.42, 0.006), ("toy_yellow", 136.80, 137.02, 1.40, 1.60, 0.006)): K.box(m, x + 0.01 - o, x + 0.03 - o, y + v0, y + v1, z0, z1)
    col(K, x, x + 0.06, y, y + 1.8, 136.19, 137.15)
    # long rows of tables end to end
    for x in ROWS:
        for z, n in GROUPS:
            for t in range(n):
                c = z + 0.9 + t * 1.8; K.box("hall_top", x - 0.375, x + 0.375, h - 0.035, h, c - 0.895, c + 0.895)
                for a in (-0.30, 0.30): [K.box("cl_grey", x + a - 0.013, x + a + 0.013, y, h - 0.035, c + b - 0.013, c + b + 0.013, "yY") for b in (-0.78, 0.78)]
            col(K, x - 0.45, x + 0.45, y, y + 0.8, z, z + n * 1.8)
    for i, (x, z, d, taken) in enumerate(_hall_seats()):
        shell_chair(K, x, z, d, y)
        if not taken: continue
        q = turned(x, z, d)(0.0, 0, 0.44); k = i % 5; s_ = 1 if d < 0 else -1          # what stands on the table: dome cups, paper bowls, boxes with rice
        if k in (0, 2, 3): a, b = q[0] + 0.03 * s_, q[2] + 0.17; lathe(K, "drink_pink" if k else "drink_lime", a, b, h, ((0.030, 0.0), (0.043, 0.13)), 8); lathe(K, "utc_cupclear", a, b, h + 0.13, ((0.047, 0.0), (0.040, 0.030), (0.012, 0.048), (0.0, 0.048)), 8); K.tube("utc_black", (a, h + 0.12, b), (a + 0.02, h + 0.24, b + 0.01), 0.004, 3)
        if k in (1, 4): lathe(K, "utc_paper", q[0], q[2], h, ((0.045, 0.0), (0.062, 0.085), (0.054, 0.070)), 9); lathe(K, "food_noodle", q[0], q[2], h + 0.068, ((0.054, 0.0), (0.0, 0.008)), 8)
        else: a, b = q[0], q[2] - 0.04; K.box("utc_paper", a - 0.075, a + 0.075, h, h + 0.03, b - 0.09, b + 0.09, "y"); K.box("food_rice" if k else "food_noodle", a - 0.06, a + 0.06, h + 0.03, h + 0.04, b - 0.075, b + 0.01, "y"); K.box("food_meat", a - 0.05, a + 0.05, h + 0.03, h + 0.045, b + 0.02, b + 0.07, "y")
    x, z = -97.05, 141.05; lathe(K, "utc_brass", x, z, h, ((0.045, 0.0), (0.090, 0.035), (0.108, 0.070), (0.096, 0.052)), 18); lathe(K, "food_noodle", x, z, h + 0.052, ((0.096, 0.0), (0.06, 0.012), (0.0, 0.014)), 12)
    # legs of the big tents: old square tubes in pairs where two rows of tents meet, single pipes along the outer edges
    for z in LEGS:
        for x, m in ((-98.91, "hall_post"), (-98.79, "hall_pipe")): K.box(m, x - 0.036, x + 0.036, y, y + 2.86, z - 0.036, z + 0.036, "yY")
        for x in (-95.32, -103.42): K.tube("hall_pipe", (x, y, z), (x, y + 2.86, z), 0.028, 6); col(K, x - 0.06, x + 0.06, y, y + 2, z - 0.06, z + 0.06)
        col(K, -98.98, -98.72, y, y + 2.2, z - 0.06, z + 0.06)
    # two bare lamps on their cables
    for x, v, z, r in ((-93.9, 2.86, 124.2, 0.09), (-102.2, 2.62, 116.9, 0.045)): lathe(K, "hall_bulb", x, z, y + v, ((0.0, 0.0), (r * 0.8, r * 0.4), (r, r), (r * 0.8, r * 1.6), (r * 0.3, r * 2.0)), 9); K.tube("iron_black", (x, y + v + r * 2, z), (x, y + 3.5, z), 0.005, 3)


def yard(K, y):
    """Everything the guests of the food yard need."""
    pictures(); rng = np.random.default_rng(41)
    for n, t in enumerate(TABLES): laid(K, y, t, n, rng)
    barbecue(K, y, rng); coffee(K, y, rng); toys(K, y, rng); game(K, y); hall(K, y); K.group = "unlad_in_d"
    at = lambda i, v: (-124.45 + i * 0.18, y + v, 174.03 + 0.035 * math.sin(i * 2.2))              # clear sheet below a blue strip, seen behind the grill in g1.jpg
    for i in range(8):
        for m, v0, v1 in (("tent_blue", 2.18, 2.62), ("unlad_pane", 0.55, 2.18)):
            for o, n in ((0.006, 1), (-0.006, -1)): K.poly(m, [(p[0], p[1], p[2] + o) for p in (at(i, v0), at(i + 1, v0), at(i + 1, v1), at(i, v1))], (0, 0, n))
    P_ = [(-127.5 + 14.0 * t, y + 7.4 - 3.5 * t - 3.6 * t * (1 - t), 181.6 + 0.7 * t) for t in np.linspace(0, 1, 15)]            # twisted cable out of the tree, over the tent and the letters to the house on the right, as in g1.jpg
    for o in (0.0, 0.05): q = [(a, b + o * math.cos(i * 3), c + o * math.sin(i * 2)) for i, (a, b, c) in enumerate(P_)]; [K.tube("iron_black", u, v, 0.017, 4) for u, v in zip(q, q[1:])]
    a, b, c = P_[10]
    for n_, (r1, r2) in enumerate(((0.34, 0.16), (0.22, 0.24))): q = [(a + r1 * math.cos(t) * (1 + 0.3 * math.sin(2.3 * t + n_)), b - 0.12 + r2 * math.sin(1.7 * t + n_), c + 0.10 * math.sin(t)) for t in np.linspace(0, 9, 20)]; [K.tube("iron_black", u, v, 0.008, 3) for u, v in zip(q, q[1:])]
    K.tube("iron_black", (a, b - 0.1, c), (a + 0.35, b - 0.75, c), 0.007, 3)
    for i, (dx, dz) in enumerate(((-3.9, -2.0), (-3.75, -2.12), (-3.58, -2.95), (-3.8, -3.02))): q = _bbq(dx, 0, dz); bottle(K, q[0], y + 0.505, q[2], ("utc_label", "food_coffee", "utc_cupclear", "food_green")[i], 0.24, 0.032, "utc_board")
    for a, b, sag in (((-132.4, 2.50, 169.1), (-124.0, 2.52, 173.9), 0.22), ((-128.3, 2.86, 176.2), (-124.0, 2.80, 175.4), 0.18), ((-127.6, 2.84, 183.0), (-124.4, 2.86, 179.2), 0.25), ((-124.4, 2.86, 179.2), (-120.9, 2.24, 176.4), 0.20), ((-122.0, 2.52, 169.0), (-118.0, 2.50, 174.0), 0.15)):
        P_ = [(a[0] + (b[0] - a[0]) * t, y + a[1] + (b[1] - a[1]) * t - sag * 4 * t * (1 - t), a[2] + (b[2] - a[2]) * t) for t in np.linspace(0, 1, 7)]; [K.tube("iron_black", p, q, 0.006, 3) for p, q in zip(P_, P_[1:])]


def rooms(K, y):
    """The three shops of the front row and the cafe."""
    pictures(); f = y + FLOOR; officially(K, f); goodwill(K, f); haircuts(K, f); cafe(K, y)


def check():
    """Free ways: every person of the lists must stand clear of the walls for people, and nobody in somebody else's place."""
    import shot; from shapely.geometry import Point, Polygon; K, _ = shot.make(["unlad"]); V, F, *_r = next(v for k, v in K.parts.items() if k[0] == "COL"); walls = []
    for f in F:
        p = np.array([V[i] for i in f]); q = Polygon(p[:, [0, 2]]) if len(p) > 2 else None
        if q is not None and q.area > 1e-4 and p[:, 1].max() > -1.0: walls.append(q)
    for n, L in dict(EAT=EAT, VENDORS=VENDORS, QUEUE=QUEUE, INSIDE=INSIDE).items():
        for q in L:
            d = min((w.distance(Point(q[:2])) for w in walls), default=9)
            if d < (0.0 if n == "EAT" else 0.16): print(n, q, "stands in something", round(d, 2))
    print(len(EAT), "eat,", len(VENDORS), "sell,", len(QUEUE), "wait,", len(INSIDE), "in the shops")


if __name__ == "__main__":
    check()

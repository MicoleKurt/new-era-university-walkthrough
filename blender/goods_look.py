"""The shared picture of goods.py: worn plastic, steel, wood, food and cloth, and invented labels that nobody can read. Beside it a picture of gloss and metal.

    python blender/goods_look.py OUT_DIR      # writes goods.webp and goods_orm.webp
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

WIDE, HIGH, GAP, FINE = 2048, 1280, 4, 1.9      # labels and prints are drawn FINE times larger than noted below


def cloud(w, h, cells, seed):
    """Soft noise 0..1 from a few grids."""
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); total = 0
    for i, c in enumerate(cells): g = Image.fromarray(rng.random((max(2, round(h / c) + 1), max(2, round(w / c) + 1))).astype(np.float32)); k = 0.7**i; out += k * np.asarray(g.resize((w, h), Image.BICUBIC)); total += k
    return np.clip(out / total, 0, 1)


def marks(w, h, n, seed, length=(6, 60), width=1, straight=0.2, blur=0.6, angle=None):
    """Fine scratches 0..1."""
    rng = np.random.default_rng(seed); im = Image.new("L", (w * 2, h * 2), 0); d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y, a, l = rng.uniform(0, w * 2), rng.uniform(0, h * 2), rng.uniform(0, math.pi) if angle is None else rng.normal(angle, 0.12), rng.uniform(*length) * 2; b = rng.normal(0, straight); p = [(x + l * t * math.cos(a + b * t), y + l * t * math.sin(a + b * t)) for t in np.linspace(0, 1, 6)]; d.line(p, fill=int(rng.uniform(70, 255)), width=int(rng.integers(1, width + 2)))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)).resize((w, h), Image.LANCZOS), np.float32) / 255


def spots(w, h, n, seed, r=(1, 6), blur=1.0):
    rng = np.random.default_rng(seed); im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    for _ in range(n): x, y, q = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(*r); d.ellipse([x - q, y - q * rng.uniform(0.6, 1), x + q, y + q], fill=int(rng.uniform(60, 255)))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255


def grey(a, tint=(1, 1, 1)): return np.clip(a, 0, 1)[..., None] * np.array(tint, np.float32)


# ---- surfaces: picture (multiplied with the colour of the points), gloss, metal, metres that one copy covers
def surfaces():
    S = {}
    def add(name, w, h, metres, pic, rough, metal=0.0): S[name] = (np.clip(pic, 0, 1).astype(np.float32), np.clip(np.broadcast_to(rough, (h, w)), 0.03, 1).astype(np.float32), np.clip(np.broadcast_to(metal, (h, w)), 0, 1).astype(np.float32), metres)
    c, s, q = cloud(192, 192, (64, 20, 6), 1), marks(192, 192, 90, 2), spots(192, 192, 90, 3, (0.3, 1.3), 0.7); add("scuff", 192, 192, (0.5, 0.5), grey(0.90 + 0.10 * c - 0.10 * q) * (1 - 0.10 * s[..., None]) , 0.42 + 0.22 * c + 0.18 * s)
    c, s, q = cloud(224, 160, (60, 18, 5), 4), marks(224, 160, 70, 5, (5, 70)), spots(224, 160, 70, 6, (0.5, 2.6), 1.2) * cloud(224, 160, (40,), 78); drip = cloud(224, 160, (9,), 8) * np.linspace(0.2, 1, 160)[:, None]; add("cooler", 224, 160, (0.9, 0.55), (0.86 + 0.14 * c - 0.20 * drip * c)[..., None] * (1, 0.985, 0.95) * (1 - 0.20 * q[..., None]) + 0.10 * s[..., None], 0.36 + 0.25 * c + 0.22 * s + 0.2 * drip)
    c = cloud(128, 128, (40, 14, 4), 9); add("gloss", 128, 128, (0.3, 0.3), grey(0.94 + 0.06 * c), 0.16 + 0.16 * c)
    c, s = cloud(128, 128, (60, 10), 10), marks(128, 128, 200, 11, (20, 90), 0, 0.02, 0.5, math.pi / 2); add("steel", 128, 128, (0.35, 0.35), grey(0.86 + 0.10 * c + 0.05 * s), 0.24 + 0.20 * c + 0.12 * s, 0.85)
    c, s, q = cloud(160, 160, (50, 16, 5), 12), marks(160, 160, 50, 13, (4, 26)), spots(160, 160, 160, 14, (0.3, 1.5), 0.4) * np.clip(cloud(160, 160, (34, 11), 79) * 4 - 2.1, 0, 1); add("metal", 160, 160, (0.5, 0.5), (0.88 + 0.12 * c)[..., None] * (1 - q[..., None]) + q[..., None] * np.array((0.62, 0.45, 0.33)) + 0.07 * s[..., None], 0.46 + 0.2 * c + 0.3 * q, 0.12)
    c = cloud(48, 48, (16, 5), 15); add("rubber", 48, 48, (0.1, 0.1), grey(0.85 + 0.15 * c), 0.85)
    c, s, q = cloud(128, 128, (30, 9, 3), 16), marks(128, 128, 60, 17, (3, 18), 0, 0.9), spots(128, 128, 10, 18, (1, 4)); add("leather", 128, 128, (0.32, 0.32), grey(0.84 + 0.16 * c + 0.08 * s), 0.42 + 0.22 * c + 0.1 * s)
    c, n = cloud(96, 192, (24, 8), 19), np.random.default_rng(20).random((1, 96)).astype(np.float32); g = np.asarray(Image.fromarray((np.repeat(n, 192, 0) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255; add("wood", 96, 192, (0.12, 0.6), (0.72 + 0.20 * g + 0.08 * c)[..., None] * (1, 0.98, 0.95), 0.62)
    c, f = cloud(96, 96, (30, 8, 3), 21), marks(96, 96, 120, 22, (2, 7), 0, 0.5); add("paper", 96, 96, (0.2, 0.2), grey(0.94 + 0.06 * c - 0.03 * f), 0.80)
    k = np.sin(np.arange(128) * 1.05)[None] * 0.02; c = cloud(128, 96, (34, 10, 3), 23); add("carton", 128, 96, (0.4, 0.3), (0.86 + 0.12 * c + k)[..., None] * (1, 0.985, 0.96), 0.85)
    c = cloud(96, 96, (8, 3), 24); add("foam", 96, 96, (0.2, 0.2), grey(0.95 + 0.05 * c), 0.62)
    c, q = cloud(128, 128, (20, 7, 3), 25), spots(128, 128, 60, 26, (0.8, 3.5), 0.8); add("meat", 128, 128, (0.09, 0.09), (0.72 + 0.36 * c)[..., None] * (1 - 0.55 * q[..., None]), 0.18 + 0.42 * c + 0.4 * q)
    c = cloud(128, 128, (14, 5, 2), 27); add("glaze", 128, 128, (0.10, 0.10), grey(0.80 + 0.24 * c), 0.20 + 0.25 * c)
    c = cloud(128, 128, (12, 4, 2), 28); add("char", 128, 128, (0.10, 0.10), grey(0.66 + 0.40 * c), 0.95)
    c = cloud(96, 96, (6, 2), 29); add("ice", 96, 96, (0.05, 0.05), grey(0.88 + 0.14 * c), 0.42 + 0.2 * c)
    x, y = np.meshgrid(np.arange(128), np.arange(128)); w = 0.5 + 0.25 * np.sin(x * math.pi / 2) * np.sin(y * math.pi / 2 + (x // 2 % 2) * math.pi); c = cloud(128, 128, (40, 12), 30); add("cloth", 128, 128, (0.35, 0.35), grey(0.82 + 0.10 * w + 0.10 * c), 0.92)
    # table tops: rings of cups, crumbs, wiped streaks; one plain, one with a faint wood print
    for name, seed, wood in (("top_a", 31, False), ("top_b", 41, True)):
        w, h = (384, 224) if wood else (240, 576); c, s = cloud(w, h, (90, 26, 7), seed), marks(w, h, 130, seed + 1, (6, 60), 0); wipe = cloud(w, h, (50, 14), seed + 5); im = Image.new("L", (w * 2, h * 2), 0); d = ImageDraw.Draw(im); rng = np.random.default_rng(seed + 2)
        for _ in range(11): x, y, r = rng.uniform(0, w * 2), rng.uniform(0, h * 2), 0.033 * h * 2 / (1.8 if not wood else 0.77); a = rng.uniform(0, 360); d.arc([x - r, y - r, x + r, y + r], a, a + rng.uniform(120, 330), fill=int(rng.uniform(60, 170)), width=2)
        ring = np.asarray(im.filter(ImageFilter.GaussianBlur(1)).resize((w, h)), np.float32) / 255; b = spots(w, h, 26, seed + 3, (0.8, 4), 1.4); edge = np.minimum.reduce([np.arange(w)[None] / w + 0 * c, 1 - np.arange(w)[None] / w + 0 * c, np.arange(h)[:, None] / h + 0 * c, 1 - np.arange(h)[:, None] / h + 0 * c]); worn = np.clip(1 - edge / 0.07, 0, 1) * c
        a = (0.88 + 0.12 * c - 0.08 * worn)[..., None] * np.ones(3)
        if wood: g = cloud(w, h, (3,), 77) * 0; line = np.random.default_rng(5).random((h, 1)).astype(np.float32); line = np.asarray(Image.fromarray(np.repeat(line, w, 1)).resize((w, h)), np.float32); a = a * (0.90 + 0.10 * np.roll(line, 0, 0))[..., None] * (1, 0.99, 0.97)
        a = a * (1 - (0.22 * ring + 0.16 * b + 0.05 * s)[..., None] * (0.7, 0.9, 1.0)); add(name, w, h, (1, 1), a, 0.30 + 0.24 * wipe + 0.18 * s + 0.12 * worn - 0.08 * ring)
    return S


# ---- labels
def scrawl(d, x, y, w, h, fill, seed, heavy=0.2):
    """A word in letters that do not exist."""
    rng = np.random.default_rng(seed); n = max(2, round(w / (h * 0.72))); s = w / n; t = max(1, round(h * heavy))
    for i in range(n):
        a, b = x + i * s + s * 0.12, x + (i + 1) * s - s * 0.12; k = int(rng.integers(6)); m = y + h * rng.uniform(0.35, 0.65)
        if k == 0: d.line([(a, y + h), (a, y), (b, m), (a, m)], fill=fill, width=t)
        elif k == 1: d.arc([a, y, b, y + h], 40, 320, fill=fill, width=t); d.line([(a, m), ((a + b) / 2, m)], fill=fill, width=t)
        elif k == 2: d.line([(a, y), (b, y + h)], fill=fill, width=t); d.line([(b, y), (b, m)], fill=fill, width=t)
        elif k == 3: d.line([(a, y), (a, y + h), (b, y + h * 0.8), (b, y + h * 0.3)], fill=fill, width=t)
        elif k == 4: d.ellipse([a, m - h * 0.3, b, y + h], outline=fill, width=t); d.line([(b, y), (b, m)], fill=fill, width=t)
        else: d.line([(a, y), (b, y)], fill=fill, width=t); d.line([((a + b) / 2, y), ((a + b) / 2, y + h)], fill=fill, width=t); d.line([(a, m), (b, m)], fill=fill, width=max(1, t - 1))


def small(d, x, y, w, n, step, fill, seed, t=1):
    rng = np.random.default_rng(seed)
    for i in range(n):
        a = x
        while a < x + w * (0.6 if i == n - 1 else 1): b = a + rng.uniform(3, 11); d.line([(a, y + i * step), (min(b, x + w), y + i * step)], fill=fill, width=t); a = b + rng.uniform(2, 3)


def label(w, h, base, seed, bands=(), blob=None, word="#ffffff", at=0.34, tall=0.22, print_="#444444", wide=0.62, burst=None):
    """Printed label: coloured bands, a round or leaf-like picture, one large word that is none and rows of small print. Drawn three times too large."""
    k = 4; im = Image.new("RGB", (w * k, h * k), base); d = ImageDraw.Draw(im); W, H = w * k, h * k; rng = np.random.default_rng(seed)
    for a, b, c, bend in bands: p = [(x, H * a + bend * H * math.sin(x / W * math.tau + seed)) for x in range(0, W + 9, 9)] + [(x, H * b + bend * H * math.sin(x / W * math.tau + seed + 0.8)) for x in range(W + 8, -1, -9)]; d.polygon(p, fill=c)
    if burst: x, y, r, c = burst; d.polygon([(W * x + H * r * (1 if i % 2 else 0.74) * math.cos(i * math.pi / 12), H * y + H * r * (1 if i % 2 else 0.74) * math.sin(i * math.pi / 12)) for i in range(24)], fill=c)
    if blob:
        x, y, r, cs = blob
        for i in range(16): a, q = rng.uniform(0, 6.28), rng.uniform(0, 0.62) * r * H; s = r * H * rng.uniform(0.22, 0.48); cx, cy = W * x + q * math.cos(a), H * y + q * 0.8 * math.sin(a); c = cs[i % len(cs)]; d.ellipse([cx - s, cy - s * 0.8, cx + s, cy + s * 0.8], fill=c); d.ellipse([cx - s * 0.5, cy - s * 0.6, cx, cy - s * 0.25], fill=tuple(min(255, int(int(c[j : j + 2], 16) * 1.25 + 20)) for j in (1, 3, 5)))
    if word: ww = W * wide; scrawl(d, (W - ww) / 2, H * at, ww, H * tall, word, seed * 3 + 1)
    if print_: small(d, W * 0.08, H * 0.84, W * 0.36, 2, H * 0.07, print_, seed, 2); small(d, W * 0.56, H * 0.84, W * 0.34, 2, H * 0.07, print_, seed + 9, 2)
    im = im.filter(ImageFilter.GaussianBlur(k * 0.45)).resize((round(w * FINE), round(h * FINE)), Image.LANCZOS); a = np.asarray(im, np.float32) / 255; return a * (0.93 + 0.07 * cloud(im.width, im.height, (38, 11), seed + 60))[..., None]


def labels():
    F = ("#c0392b", "#e08a3a", "#d8a02c"); G = ("#4f8a2c", "#7fae48", "#c9b23a"); B = ("#6d3a1c", "#a5682f", "#d9a45c"); P = ("#a83a5a", "#d9607c", "#f0b8b0"); N = ("#d9a94e", "#e9c878", "#b5622a")
    L = dict(
        lab_sauce=label(112, 64, "#f2ead2", 1, ((0, 0.16, "#b3271f", 0.02), (0.76, 1.0, "#b3271f", 0.02)), (0.22, 0.48, 0.24, F), "#8f1d17", 0.34, 0.28, "#f0dcc8", 0.42), lab_soy=label(128, 60, "#d8a92f", 2, ((0, 0.13, "#7d1a14", 0), (0.80, 1, "#7d1a14", 0)), None, "#6d1410", 0.28, 0.36, "#ecd9a0", 0.5), lab_soy2=label(64, 16, "#7d1a14", 3, (), None, "#e9cf8a", 0.3, 0.42, None, 0.5),
        lab_water=label(160, 56, "#2f7fb5", 4, ((0.55, 1.0, "#1f5b96", 0.09), (0.50, 0.56, "#e8f1f4", 0.09)), None, "#f4f8f9", 0.16, 0.30, "#cfe2ec", 0.36), lab_water2=label(160, 56, "#e6eef0", 5, ((0.62, 1.0, "#3f9a7a", 0.10),), (0.80, 0.35, 0.22, G), "#2c6f92", 0.20, 0.30, "#e2efe9", 0.36), lab_juice=label(160, 56, "#e8a12a", 6, ((0.7, 1.0, "#c9561f", 0.06),), (0.76, 0.42, 0.30, ("#f0b23a", "#e2801f")), "#fdf5e2", 0.24, 0.32, "#fbe2b0", 0.36), lab_cola=label(160, 56, "#4a1512", 7, ((0.40, 0.72, "#a82a20", 0.12),), None, "#f3ece4", 0.30, 0.34, "#d8b0a4", 0.4),
        lab_cup=label(192, 64, "#f3efe4", 8, ((0.70, 0.86, "#b8432f", 0.03), (0.88, 0.94, "#d8a02c", 0.03)), (0.5, 0.34, 0.24, ("#6b2f8a", "#c0392b", "#d8a02c", "#4f9a3c")), None, 0.3, 0.3, None),
        tag_a=label(40, 28, "#f3f0e4", 9, (), None, "#3a3f4a", 0.30, 0.42, None, 0.7), sticker=label(144, 60, "#e9e6da", 10, ((0, 0.24, "#c4392c", 0), (0.88, 1, "#2f6aa0", 0)), None, "#28466e", 0.34, 0.34, None, 0.72) * (1 - 0.35 * np.clip(cloud(round(144 * FINE), round(60 * FINE), (42, 13), 71) * 2.6 - 1.5, 0, 1))[..., None],
        snack_a=label(88, 112, "#d9a51e", 11, ((0.0, 0.09, "#b9bcc0", 0), (0.91, 1.0, "#b9bcc0", 0), (0.09, 0.40, "#c23a22", 0.03)), (0.5, 0.68, 0.17, N), "#fff3cf", 0.18, 0.16, None, 0.76), snack_b=label(88, 112, "#3a7a3a", 12, ((0.0, 0.09, "#b9bcc0", 0), (0.91, 1.0, "#b9bcc0", 0), (0.62, 0.91, "#e6d64a", 0.04)), (0.5, 0.66, 0.16, G), "#f6f3d8", 0.20, 0.17, None, 0.78), snack_c=label(88, 112, "#5a2f7c", 13, ((0.0, 0.09, "#b9bcc0", 0), (0.91, 1.0, "#b9bcc0", 0)), (0.5, 0.66, 0.18, P), "#f3e9b0", 0.19, 0.17, None, 0.74, (0.5, 0.64, 0.25, "#d9822e")), snack_d=label(88, 112, "#2c6aa8", 14, ((0.0, 0.09, "#b9bcc0", 0), (0.91, 1.0, "#b9bcc0", 0), (0.44, 0.52, "#e6e9ea", 0.03)), (0.5, 0.70, 0.16, B), "#f4f6f4", 0.19, 0.18, None, 0.76),
        pack_a=label(96, 72, "#b5322a", 15, ((0.66, 1.0, "#e7ddc4", 0.02),), (0.72, 0.62, 0.24, B), "#f8edd2", 0.12, 0.26, "#6a4a3a", 0.6), pack_b=label(96, 72, "#e8e1cf", 16, ((0, 0.20, "#2f7a5a", 0),), (0.70, 0.56, 0.24, G), "#2b5f48", 0.30, 0.24, "#7a7a6a", 0.46), pack_c=label(96, 72, "#2a5690", 17, ((0.60, 0.70, "#e8c23a", 0.02),), (0.24, 0.50, 0.22, N), "#f5f2e4", 0.16, 0.28, "#c8d4e4", 0.5), pack_d=label(96, 72, "#e0862c", 18, ((0.72, 1.0, "#7a2f1c", 0),), (0.68, 0.46, 0.26, F), "#fff4dc", 0.12, 0.26, "#f0d0a8", 0.54),
        can_a=label(128, 56, "#a52a24", 19, ((0.0, 0.14, "#d8b45a", 0), (0.62, 1.0, "#7a1b18", 0.02)), (0.76, 0.46, 0.26, F), "#fbf0dc", 0.22, 0.32, "#e0b0a0", 0.34), can_b=label(128, 56, "#2f6f4c", 20, ((0.0, 0.12, "#e6e0c8", 0), (0.74, 1.0, "#e6e0c8", 0)), (0.76, 0.46, 0.24, G), "#f3efd8", 0.24, 0.30, "#4a5a48", 0.34), can_c=label(128, 56, "#d9d2bc", 21, ((0.0, 0.2, "#2d4f86", 0), (0.80, 1.0, "#2d4f86", 0)), (0.76, 0.50, 0.24, N), "#2d4f86", 0.32, 0.32, "#c5cfe0", 0.34),
        carton_p=label(144, 72, "#c49a66", 22, (), None, "#7a4a2c", 0.26, 0.26, "#8a5a38", 0.46), syrup=label(112, 72, "#efe6d2", 23, ((0, 0.12, "#7a4a2c", 0), (0.88, 1.0, "#7a4a2c", 0)), (0.5, 0.64, 0.16, B), "#5a3420", 0.20, 0.22, None, 0.42), toybox=label(112, 80, "#e2609c", 24, ((0.64, 1.0, "#f2c23a", 0.05),), (0.5, 0.62, 0.22, ("#3f8fd0", "#6bbf59", "#f3efe2")), "#fbf6ea", 0.12, 0.26, None, 0.7), toybox2=label(112, 80, "#2f86c8", 25, ((0.70, 1.0, "#d8382e", 0.05),), (0.5, 0.60, 0.22, ("#f0b83a", "#e2801f", "#f3efe2")), "#fbf6d8", 0.12, 0.26, None, 0.7),
    )
    return {k: (np.clip(v, 0, 1), 0.36 if k.startswith("snack") else 0.45) for k, v in L.items()}


def cloths():
    """Prints for clothes, 0.25 m wide."""
    n = 144; Y, X = np.mgrid[0:n, 0:n].astype(np.float32) / n; rgb = lambda c: np.array([int(c[i : i + 2], 16) / 255 for i in (1, 3, 5)], np.float32); flat = lambda c: np.ones((n, n, 3), np.float32) * rgb(c); out = {}
    a = flat("#e9e7e0"); a[(X * 10 % 1) < 0.36] = rgb("#c4576b"); out["p_rose"] = a; a = flat("#26314f"); a[(Y * 8 % 1) < 0.28] = rgb("#e9e7e0"); out["p_navy"] = a
    a = flat("#a92b32") * (1 - 0.32 * ((X * 4 % 1 < 0.4).astype(np.float32) + (Y * 4 % 1 < 0.4)))[..., None]; a[(X * 4 % 1 > 0.66) & (X * 4 % 1 < 0.72)] = rgb("#dccdae"); a[(Y * 4 % 1 > 0.66) & (Y * 4 % 1 < 0.72)] = rgb("#dccdae"); out["p_plaid"] = a
    c = cloud(n, n, (3, 10, 40), 50); out["p_denim"] = flat("#5d7694") * (0.75 + 0.45 * c)[..., None]
    for name, base, cs, m, k in (("p_floral", "#e6dcc8", ("#c4576b", "#d98a4a", "#6b8f4e"), 34, 5), ("p_batik", "#5d2230", ("#d9a24a", "#e9d9b4", "#a92b32"), 44, 4), ("p_dots", "#1d1e22", ("#e9e7e0", "#e9e7e0", "#d98a9c"), 40, 0), ("p_tropic", "#2f7f80", ("#e8e0b8", "#e0784a", "#a9c35a"), 30, 5)):
        rng = np.random.default_rng(m); im = Image.new("RGB", (240, 240), base); d = ImageDraw.Draw(im)
        for _ in range(m):
            x, y, r, c = rng.uniform(0, 240), rng.uniform(0, 240), rng.uniform(5, 11), cs[rng.integers(3)]
            for a in np.linspace(0, 6.28, k, False) if k else (0,): u, v = (x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a)) if k else (x, y); q = r * 0.55 if k else 4; d.ellipse([u - q, v - q, u + q, v + q], fill=c)
        out[name] = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255
    return {k: (v * (0.92 + 0.08 * cloud(n, n, (20, 5), 9))[..., None], 0.92) for k, v in out.items()}


_sheet = {}


def sheet():
    """Packs everything. Returns the two pictures; `cell` tells where things lie."""
    if "pic" in _sheet: return _sheet["pic"], _sheet["orm"]
    items = {k: (a, r, m, size) for k, (a, r, m, size) in surfaces().items()}
    for k, (a, r) in {**labels(), **cloths()}.items(): items[k] = (a, np.full(a.shape[:2], r, np.float32), np.zeros(a.shape[:2], np.float32), (0.25, 0.25))
    pic, orm = np.full((HIGH, WIDE, 3), 0.7, np.float32), np.zeros((HIGH, WIDE, 3), np.float32); orm[...] = (1, 0.6, 0); x = y = row = 0; cells = {}
    for k, (a, r, m, size) in sorted(items.items(), key=lambda t: (-t[1][0].shape[0], t[0])):
        h, w = a.shape[:2]
        if x + w + 2 * GAP > WIDE: x, y, row = 0, y + row, 0
        assert y + h + 2 * GAP <= HIGH, ("the picture is full at", k, y + h); s = np.s_[y : y + h + 2 * GAP, x : x + w + 2 * GAP]; pad = ((GAP, GAP), (GAP, GAP)); pic[s] = np.pad(a, (*pad, (0, 0)), "edge"); orm[s] = np.stack([np.ones((h + 2 * GAP, w + 2 * GAP)), np.pad(r, pad, "edge"), np.pad(m, pad, "edge")], -1)
        cells[k] = ((x + GAP + 0.5) / WIDE, 1 - (y + GAP + h - 0.5) / HIGH, (x + GAP + w - 0.5) / WIDE, 1 - (y + GAP + 0.5) / HIGH, size); x += w + 2 * GAP; row = max(row, h + 2 * GAP)
    _sheet.update(pic=Image.fromarray((np.clip(pic, 0, 1) * 255).round().astype(np.uint8)), orm=Image.fromarray((np.clip(orm, 0, 1) * 255).round().astype(np.uint8)), cells=cells, used=y + row); return _sheet["pic"], _sheet["orm"]


def cell(name): sheet(); return _sheet["cells"][name]


if __name__ == "__main__":
    a, b = sheet(); out = sys.argv[1]; os.makedirs(out, exist_ok=True); a.save(os.path.join(out, "goods.webp"), quality=82, method=6); b.resize((WIDE // 2, HIGH // 2), Image.BOX).save(os.path.join(out, "goods_orm.webp"), quality=70, method=6); print("rows used", _sheet["used"], [os.path.getsize(os.path.join(out, f)) for f in ("goods.webp", "goods_orm.webp")])

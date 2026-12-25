"""Three picture sheets for the houses around the campus, painted from public-domain scans (polyhaven.com) and noise.

roofs     4 x 4 tiles, 6.4 m square each: corrugated sheets, new, patched, painted and rusted; two flat decks
walls     4 x 8 tiles, 6.4 x 3.2 m each (one storey): hollow block, cement, painted plaster, iron sheets, boards
openings  8 x 8 tiles: windows, doors, shutters, shop signs, small plain colours
One sheet serves every house, so the browser needs few materials. SIZE is the edge of a sheet in pixels.
"""
import hashlib
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import assets
from kit import TEX, fbm, rgb

SIZE = int(os.environ.get("NEU_SHEET", 4096))
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
rng = np.random.default_rng(1975)


def _scan(name, n, cache={}):
    """Scan as brightness variation around 1, n x n pixels."""
    if (name, n) not in cache:
        a = np.asarray(Image.open(assets.texture(name)["diff"]).convert("RGB").resize((n, n), Image.LANCZOS), np.float32) / 255; cache[name, n] = a / a.mean((0, 1))
    return cache[name, n]


def _noise(n, base, seed, stretch=1):
    return np.roll(fbm(n, base, 6, seed, stretch), int(seed * 37 % n), 0)


def _dust(a, sat, dust):
    """Takes some colour out and lays a film of grey-brown dust over a picture."""
    l = a @ np.array([0.30, 0.59, 0.11], np.float32); return (l[..., None] + (a - l[..., None]) * sat) * (1 - dust) + rgb("#8a8174") * dust


def _mix(a, b, m): return a * (1 - m[..., None]) + b * m[..., None]


def _step(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def _runs(w, h, px, r, n, starts, length, width=(0.006, 0.022)):
    """Thin traces of running water: n lines that start at one of `starts` (metres from the top), fade downwards and differ in strength."""
    m = np.zeros((h, w), np.float32)
    for _ in range(n):
        s = max(0.55, r.uniform(*width) * px / 2); x = r.uniform(0, w); y0 = int(starts[r.integers(len(starts))] * px + r.uniform(0, 0.03) * px); L = min(3.0 * length, r.exponential(length) + 0.08) * px; y = np.arange(y0, min(h, int(y0 + L)))
        if not len(y): continue
        c = np.arange(int(x - 3 * s), int(x + 3 * s) + 2); t = (y - y0) / L; a = r.uniform(0.15, 1.0) ** 1.4 * (1 - t) ** 1.2 * np.minimum(1, (y - y0 + 1) / (0.02 * px + 1)) * (0.8 + 0.2 * np.sin(y / px * r.uniform(9, 30) + r.uniform(0, 6))); q = a[:, None] * np.exp(-0.5 * ((c - x) / s) ** 2)[None]; ci = c % w; m[y[:, None], ci[None]] = np.maximum(m[y[:, None], ci[None]], q)
    return m


def _cracks(w, h, px, r, n):
    """Hairline cracks: broken lines a pixel wide that wander and sometimes fork."""
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); todo = [(r.uniform(0, w), r.uniform(0, h), r.uniform(0, 6.28), r.uniform(0.4, 1.7) * px, 150) for _ in range(n)]
    while todo:
        x, y, a, L, v = todo.pop()
        while L > 0:
            s = r.uniform(0.02, 0.07) * px; a += r.normal(0, 0.45); u, b = x + s * math.cos(a), y + s * math.sin(a); d.line([(x, y), (u, b)], fill=int(v * r.uniform(0.6, 1)), width=1); x, y, L = u, b, L - s
            if r.random() < 0.05 and v > 80: todo.append((x, y, a + r.choice([-1, 1]) * r.uniform(0.5, 1.2), L * 0.5, int(v * 0.7)))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(0.5)), np.float32) / 255


# ------------------------------------------------------------------ roofs
RUST = ("#6b3d25", "#8a5232", "#4d2f22", "#7a4a34")
ZINC = ("#918f88", "#827f79", "#a09d95", "#75726c")
ROOFS = [     # base colours of the sheets, share of odd sheets, rust, streaks, pitch of the ribs in metres
    dict(c=ZINC, odd=0, rust=0.12, streak=0.4), dict(c=("#77726a", "#858078", "#69645d"), odd=0.10, rust=0.35, streak=0.7), dict(c=RUST, odd=0.10, rust=0.9, streak=0.8), dict(c=("#7d786f", "#6b4432", "#918c82", "#5c3a2c"), odd=0.20, rust=0.6, streak=0.8),
    dict(c=("#89857c", "#66807b", "#7f4638", "#78746b", "#586d84"), odd=0.35, rust=0.5, streak=0.8), dict(c=("#8f3b34", "#994339", "#85362f"), odd=0.04, rust=0.2, streak=0.5), dict(c=("#9a5a4c", "#a4675a", "#8a4d40"), odd=0.05, rust=0.4, streak=0.7), dict(c=("#5d8c86", "#68968e", "#547f7a"), odd=0.04, rust=0.18, streak=0.5),
    dict(c=("#3e5f55", "#466a5d", "#365349"), odd=0.04, rust=0.25, streak=0.6), dict(c=("#5c7fa8", "#6a8bb0", "#53759b"), odd=0.04, rust=0.15, streak=0.5), dict(c=("#2f4688", "#354d92", "#2a3f7b"), odd=0.02, rust=0.06, streak=0.3), dict(c=("#6a4c3e", "#745547", "#5e4337"), odd=0.04, rust=0.3, streak=0.6),
    dict(c=("#d6d2c6", "#cbc7ba", "#dedacf"), odd=0.03, rust=0.10, streak=0.6), dict(deck="#8f8b82"), dict(deck="#7c776d", junk=True), dict(c=("#8a6248", "#a39c90", "#6b4a3a", "#8f8c84"), odd=0.35, rust=0.75, streak=0.9, junk=True)]


def _roof(n, k, s):
    r = np.random.default_rng(100 + k); px = n / 6.4; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    big, mid, fine = _noise(n, 3, 300 + k), _noise(n, 9, 340 + k), _noise(n, 48, 380 + k)
    if "deck" in s:
        a = np.ones((n, n, 3), np.float32) * rgb(s["deck"]); a *= _scan("dirty_concrete", n) ** 0.8; a = _mix(a, rgb("#4c483f") * 1.0, 0.75 * _step(big, 0.5, 0.68)); a = _mix(a, rgb("#b7b1a4") * 1.0, 0.35 * _step(mid, 0.6, 0.75))
    else:
        a = np.zeros((n, n, 3), np.float32); w = int(0.8 * px); rust = np.zeros((n, n), np.float32); tone = np.ones((n, n), np.float32)
        for i in range(8):
            off = r.uniform(-1.3, 0.0); y = off; j = 0
            while y < 6.4:
                h = r.choice([1.83, 2.13, 2.44, 3.05]); y0, y1 = int(max(0, y) * px), int(min(6.4, y + h) * px); y += h
                if y1 <= y0: continue
                c = rgb(s["c"][r.integers(len(s["c"]))]) if r.random() > s["odd"] else rgb(r.choice(ZINC + RUST + ("#5d8c86", "#8f3b34", "#d6d2c6", "#5c7fa8"))); a[y0:y1, i * w : (i + 1) * w] = c; tone[y0:y1, i * w : (i + 1) * w] = r.uniform(0.86, 1.10); rust[y0:y1, i * w : (i + 1) * w] = r.uniform(-0.12, 0.12)
                a[max(0, y1 - 3) : y1, i * w : (i + 1) * w] *= 0.45; a[y1 : min(n, y1 + 2), i * w : (i + 1) * w] *= 1.12          # lap joint
            a[:, max(0, i * w - 1) : i * w + 2] *= 0.72
        a *= tone[..., None]; ribs = 6.4 / 0.0762; wave = np.sin(2 * math.pi * ribs / 1.0 * xx) if n >= 512 else 0; a *= (1 + 0.13 * wave)[..., None] if n >= 512 else 1
        run = _runs(n, n, px, r, 420, np.arange(0, 6.2, 0.75), 0.8, (0.008, 0.035)); a = _mix(a, rgb("#3a332c") * 1.0, 0.42 * s["streak"] * run * (0.5 + big)); a = _mix(a, rgb("#4a443b") * 1.0, 0.30 * s["streak"] * _step(mid * 0.5 + big * 0.5, 0.5, 0.66))
        m = _step(big * 0.52 + mid * 0.2 + fine * 0.28 + rust + 0.10 * run, 0.76 - 0.36 * s["rust"], 0.86 - 0.28 * s["rust"]); a = _mix(a, _mix(np.ones_like(a) * rgb("#5a3220"), rgb("#8e5531") * 1.0, _step(mid, 0.35, 0.65)), m * min(1, 0.35 + s["rust"] * 0.65)); a = _mix(a, rgb("#6e412a") * 1.0, 0.5 * s["rust"] * _runs(n, n, px, r, 260, np.arange(0.35, 6.2, 0.75), 0.35, (0.006, 0.02)))
        for i in range(8):                                                                                                  # nail rows
            for y in np.arange(0.35, 6.4, 0.75): q = int(y * px); a[q : q + 2, int((i + 0.12) * w) :: max(3, int(0.23 * px))][:, :1] *= 0.5
        a *= (0.9 + 0.2 * mid)[..., None]
    if s.get("junk"):
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        for _ in range(26):
            x, y = r.uniform(0, n, 2); t = r.random(); L, W = r.uniform(0.3, 1.6) * px, r.uniform(0.1, 0.5) * px
            if t < 0.25: R_ = 0.29 * px; d.ellipse([x - R_, y - R_, x + R_, y + R_], outline=(28, 27, 26), width=max(2, int(0.13 * px)))
            elif t < 0.6: ang = r.uniform(0, math.pi); u = np.array([math.cos(ang), math.sin(ang)]); v = np.array([-u[1], u[0]]); c = tuple(int(q * 255) for q in rgb(r.choice(["#7b6a55", "#9c968a", "#5b4a3c", "#8a8478"]))); d.polygon([tuple(np.array([x, y]) + u * i * L / 2 + v * j * W / 4) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))], fill=c)
            else: c = tuple(int(q * 255) for q in rgb(r.choice(["#3f6ea5", "#c8c4b8", "#4f7f5a", "#a33f35", "#8f8b82", "#d4b24a"]))); d.rectangle([x, y, x + W, y + W * r.uniform(0.6, 1.4)], fill=c)
        a = np.asarray(im, np.float32) / 255
    return a


# ------------------------------------------------------------------ walls
WALLS = [("block", "#96938b"), ("block", "#85827a"), ("block", "#a39e94"), ("cement", "#9a968d"), ("cement", "#a8a399"), ("cement", "#85817a"), ("zinc", 1), ("zinc", 3), ("board", "#8c6f52"), ("board", "#6f5a48"), ("plank", "#5f4a3b"), ("zinc", 4),
         ("paint", "#e2dccb"), ("paint", "#e9e6dd"), ("paint", "#d9c7a6"), ("paint", "#dfb9ad"), ("paint", "#cf9a88"), ("paint", "#b9d3bd"), ("paint", "#9cc7b4"), ("paint", "#aecbd9"), ("paint", "#7fb0cf"), ("paint", "#ead9a0"), ("paint", "#e6c25f"), ("paint", "#d8b48c"),
         ("paint", "#c9c3b6"), ("paint", "#b4433a"), ("paint", "#8f9f6a"), ("paint", "#6f93b8"), ("paint", "#b8a3bd"), ("paint", "#d7d3ca"), ("half", "#d9cfb6"), ("half", "#a9c4b4")]


def _wall(w, h, k, kind, c):
    r = np.random.default_rng(700 + k); n = w; px = w / 6.4; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); y01 = yy / h
    big, mid, fine = (_noise(n, b, s + k)[:h] for b, s in ((4, 700), (14, 760), (60, 820)))
    sill = r.uniform(0.60, 0.70) * 3.2; run = _runs(w, h, px, r, 150, (0, 0, 0, 0.02, sill, sill + 0.12), 0.55)
    if kind == "zinc": a = _roof(n, 40 + k, dict(ROOFS[c], rust=min(1, ROOFS[c]["rust"] + 0.15)))[:h].copy(); return a * (0.82 + 0.25 * (1 - y01))[..., None]
    base = rgb(c) if isinstance(c, str) else rgb("#999999"); a = np.ones((h, w, 3), np.float32) * base
    if kind in ("block", "half"):
        g = np.ones((h, w, 3), np.float32) * (rgb("#918d84") if kind == "half" else base); bw, bh = 0.4 * px, 0.2 * px; row = (yy // bh).astype(int); col = ((xx + (row % 2) * bw / 2) // bw).astype(int); tone = np.random.default_rng(3 + k).uniform(0.82, 1.14, (64, 64))[row % 64, col % 64]
        jy, jx = yy % bh, (xx + (row % 2) * bw / 2) % bw; joint = np.minimum(np.minimum(jy, bh - jy), np.minimum(jx, bw - jx)) < max(1.0, 0.012 * px); g *= tone[..., None]; g *= (0.85 + 0.3 * fine)[..., None]; g[joint] *= 0.70; g = _mix(g, rgb("#b5b0a6") * 1.0, 0.5 * _step(mid, 0.62, 0.7) * joint)
        for x in ((0.0, 3.2) if k % 2 else ()): q = int(x * px); g[:, q : q + int(0.25 * px)] = rgb("#a5a198") * (0.85 + 0.3 * mid[:, q : q + int(0.25 * px)])[..., None]        # concrete posts
        g[: int(0.2 * px)] = rgb("#a29e95") * (0.8 + 0.35 * mid[: int(0.2 * px)])[..., None]
        a = _mix(a * (0.92 + 0.16 * fine)[..., None], g, _step(y01 + 0.25 * (big - 0.5), 0.42, 0.46)) if kind == "half" else g
    elif kind == "cement": a *= _scan("concrete_layers_02", n)[:h] ** 0.9; a = _mix(a, rgb("#6e6a62") * 1.0, 0.5 * _step(big, 0.55, 0.7)); a = _mix(a, rgb("#c4bfb4") * 1.0, 0.35 * _step(mid, 0.62, 0.74))
    elif kind == "board":
        for i in range(7):
            for j in range(3): x, y = int(i * 0.92 * px), int((j * 1.15 - 0.1) * px); q = rgb(r.choice(["#8c6f52", "#7a6048", "#a08565", "#6f5a48", "#93897b", "#b09a7c"])); a[max(0, y) : y + int(1.14 * px), x : x + int(0.91 * px)] = q * r.uniform(0.85, 1.1)
        a *= (0.86 + 0.28 * run)[..., None] * (0.9 + 0.2 * fine)[..., None]
        for x in np.arange(0, 6.4, 0.92): q = int(x * px); a[:, q : q + max(1, int(0.03 * px))] *= 0.5
        for y in (1.05, 2.2): q = int(y * px); a[q : q + max(1, int(0.03 * px))] *= 0.55
    elif kind == "plank": q = (yy // (0.18 * px)).astype(int); a *= np.random.default_rng(5).uniform(0.75, 1.2, 99)[q % 99][..., None]; a[(yy % (0.18 * px)) < 2] *= 0.45; a *= (0.8 + 0.4 * fine)[..., None]
    else:                                                                 # paint on plaster: chalky, repaired, with hairline cracks
        a *= (0.975 + 0.05 * big)[..., None]; grey = float(base @ np.array([0.3, 0.59, 0.11])); pale = base * 0.55 + (0.35 * grey + 0.12); a = _mix(a, pale * np.ones_like(a), 0.45 * _step(big * 0.7 + fine * 0.3, 0.42, 0.68)); a *= (_scan("plastered_wall", n)[:h].mean(2) ** 0.5)[..., None] * (0.97 + 0.06 * fine)[..., None]
        for _ in range(r.integers(1, 4)):                                 # patches of new plaster, some painted over
            cx, cy, sx, sy = r.uniform(0.05, 0.95) * w, r.uniform(0.15, 0.9) * h, r.uniform(0.15, 0.55) * px, r.uniform(0.12, 0.4) * px; dx, dy = np.abs(xx - cx + 0.12 * (yy - cy)) / sx, np.abs(yy - cy) / sy; q = 0.72 * np.maximum(dx, dy) + 0.28 * np.hypot(dx, dy) + 1.5 * (mid - 0.5) + 0.7 * (fine - 0.5); tone = rgb("#a9a397") if r.random() < 0.55 else base * r.uniform(0.86, 1.08); a = _mix(a, tone * (0.93 + 0.14 * fine[..., None]), 0.62 * _step(1.12 - q, 0.03, 0.2))
        flake = _step(fine * 0.6 + mid * 0.4 + 0.22 * _step(y01, 0.55, 1.0), 0.735, 0.77); a = _mix(a, rgb("#a19c90") * (0.9 + 0.2 * fine[..., None]), 0.8 * flake)
    a = _mix(a, rgb("#37332a") * 1.0, 0.55 * _cracks(w, h, px, r, 3 if kind in ("block", "board", "plank") else 6))
    a = _mix(a, rgb("#514b3f") * 1.0, (0.50 if kind == "paint" else 0.42) * run); wet = _noise(n, 26, 960 + k)[:h]; edge = 0.89 + 0.11 * (wet - 0.5) + 0.05 * (fine - 0.5)
    a = _mix(a, rgb("#e2ddd0") * 1.0, 0.10 * np.exp(-((y01 - edge + 0.012) / 0.012) ** 2) * (kind == "paint")); a = _mix(a, rgb("#4f493b") * 1.0, 0.62 * _step(y01, edge, edge + 0.07)); a = _mix(a, rgb("#454f36") * 1.0, 0.35 * _step(y01, 0.95, 1.0) * _step(mid, 0.45, 0.6))
    a = _mix(a, rgb("#3f3a31") * 1.0, 0.35 * _step(0.045 - y01 + 0.05 * (fine - 0.5), 0.0, 0.045)); return a


# ------------------------------------------------------------------ openings
WORDS = ["SARI-SARI STORE", "BAKERY", "LUGAW", "PRINTING", "LOAD", "EATERY", "HARDWARE", "LAUNDRY"]
PLAIN = ["#2f62a8", "#a9adae", "#26282a", "#a8322b", "#d9b13c", "#e6e3da", "#6b4a35", "#4f8a55"]                 # small things in one colour, last row of the sheet


def _opening(n, k):
    """Row 0-3 windows, 4-5 doors and shop fronts, 6 signs, 7 plain colours."""
    r = np.random.default_rng(1200 + k); row, col = divmod(k, 8); im = Image.new("RGB", (n, n), (24, 26, 27)); d = ImageDraw.Draw(im); q = lambda c: tuple(int(v * 255) for v in rgb(c)); u = n / 100
    frame = q(["#d8d4c8", "#efece4", "#6b4c38", "#3a4a41", "#8d8a83", "#2e5f7e", "#b9b4a8", "#574033"][(k * 3 + row) % 8])
    if row < 4:
        t = (k * 5 + row) % 5; inner = ["#1b2022", "#20272a", "#2b2a27", "#171b1f"][k % 4]; d.rectangle([0, 0, n, n], fill=q(inner))
        if r.random() < 0.6: c = r.choice(["#b9b2a0", "#8f5a52", "#5f7f96", "#a8a06f", "#93a78d", "#c2a9a5"]); w = r.uniform(18, 46) * u; x = 0 if r.random() < 0.5 else n - w; d.rectangle([x, 0, x + w, n], fill=q(c)); [d.line([(x + w * i / 5, 0), (x + w * i / 5, n)], fill=tuple(int(v * 0.8) for v in q(c)), width=max(1, int(1.5 * u))) for i in range(1, 5)]
        if t == 0:                                                        # louvred glass
            for y in range(6, 100, 9): d.rectangle([5 * u, y * u, 95 * u, (y + 6.4) * u], fill=q(["#6f8587", "#7d9294", "#5c7174"][y % 3])); d.line([(5 * u, y * u), (95 * u, y * u)], fill=q("#a8b7b7"), width=max(1, int(u)))
        elif t == 1:                                                      # sliding panes with sky in them
            for i in range(2): x0 = (4 + 46 * i) * u; d.rectangle([x0, 4 * u, x0 + 46 * u, 96 * u], fill=q(["#33444c", "#42555e"][i])); d.polygon([(x0 + 6 * u, 4 * u), (x0 + 26 * u, 4 * u), (x0 + 8 * u, 96 * u), (x0, 96 * u), (x0, 40 * u)], fill=q("#5d737d"))
        elif t == 2 and k % 2: d.rectangle([8 * u, 8 * u, 92 * u, 92 * u], fill=q("#8a7358")); [d.line([(8 * u, y * u), (92 * u, y * u)], fill=q("#6b5742"), width=max(1, int(u))) for y in range(20, 92, 14)]
        elif t == 3:                                                      # open casements
            for s in (0, 1): x0 = 3 * u if s == 0 else 72 * u; d.rectangle([x0, 4 * u, x0 + 25 * u, 96 * u], fill=q("#4e646c"), outline=frame, width=max(1, int(3 * u)))
        w = max(2, int(5 * u)); d.rectangle([0, 0, n - 1, n - 1], outline=frame, width=w); d.line([(n / 2, 0), (n / 2, n)], fill=frame, width=max(1, int(3 * u)))
        if (k + row) % 3 != 1:                                            # security grille
            c = q(["#e4e1d6", "#2a2c2d", "#5a4a40", "#3f6b52"][k % 4]); s = r.integers(6, 9); [d.line([(n * i / s, 0), (n * i / s, n)], fill=c, width=max(1, int(1.6 * u))) for i in range(1, s)]; [d.line([(0, n * j / 4), (n, n * j / 4)], fill=c, width=max(1, int(1.6 * u))) for j in range(1, 4)]
        if k % 7 == 3: d.rectangle([28 * u, 60 * u, 74 * u, 94 * u], fill=q("#c9c6bb"), outline=q("#8f8c84"), width=max(1, int(u))); [d.line([(32 * u, y * u), (70 * u, y * u)], fill=q("#85827a"), width=max(1, int(u))) for y in range(66, 92, 4)]
    elif row == 4:                                                        # doors, 1 m wide and 2.1 m high
        c = ["#7b5c42", "#8f8d86", "#3d5a77", "#6a3b30", "#4d6a55", "#9c8a6c", "#2b2d2f", "#b7b2a6"][col]; d.rectangle([0, 0, n, n], fill=q(c)); e = tuple(int(v * 0.68) for v in q(c)); f = tuple(min(255, int(v * 1.2)) for v in q(c))
        if col in (1, 2, 4): [d.line([(n * i / 8, 45 * u), (n * i / 8, n)], fill=e, width=max(1, int(1.5 * u))) for i in range(1, 8)]; d.rectangle([8 * u, 6 * u, 92 * u, 42 * u], fill=(22, 24, 25)); [d.line([(x * u, 6 * u), (x * u, 42 * u)], fill=q(c), width=max(1, int(2 * u))) for x in range(16, 92, 9)]
        elif col == 6: d.rectangle([0, 0, n, n], fill=(17, 18, 19)); d.rectangle([0, 0, 44 * u, 92 * u], fill=q("#8f4f58")); [d.line([(x * u, 0), (x * u, 92 * u)], fill=q("#74404a"), width=max(1, int(2 * u))) for x in range(6, 44, 8)]
        else: [d.rectangle([12 * u, a * u, 88 * u, b * u], outline=e, width=max(1, int(2 * u))) for a, b in ((8, 44), (52, 92))]
        d.rectangle([0, 0, n - 1, n - 1], outline=f, width=max(2, int(4 * u))); d.ellipse([84 * u, 50 * u, 90 * u, 54 * u], fill=q("#c9b56a"))
    elif row == 5:                                                        # shop fronts and roller shutters
        if col in (0, 3, 6): c = q(["#9a9c9b", 0, 0, "#7f8f98", 0, 0, "#a08a70"][col]); d.rectangle([0, 0, n, n], fill=c); [d.line([(0, y * u), (n, y * u)], fill=tuple(int(v * (0.72 if y % 2 else 1.12)) for v in c), width=max(1, int(1.4 * u))) for y in range(0, 100, 3)]; d.rectangle([0, 0, n - 1, n - 1], outline=q("#55534e"), width=max(2, int(3 * u)))
        else:                                                             # goods behind a wire grille
            for y in range(6, 72, 11):
                x = 0
                while x < 100: w = r.uniform(2.5, 7); d.rectangle([x * u, (y + r.uniform(0, 2)) * u, (x + w * 0.9) * u, (y + 9) * u], fill=q(r.choice(["#c8352d", "#e0b02f", "#2f6db0", "#3d8b4d", "#e8e4d8", "#d56a24", "#8a3f7a", "#5fa8b8", "#3a3330"]))); x += w
            d.rectangle([0, 72 * u, n, 76 * u], fill=q("#b9a57e")); d.rectangle([0, 76 * u, n, n], fill=q(["#4f7f9a", "#8fae72", "#b7a88c", "#a8564a", "#7f9f94"][col % 5])); [d.line([(x * u, 0), (x * u, 72 * u)], fill=q("#cfcabd"), width=max(1, int(0.8 * u))) for x in range(0, 100, 5)]; [d.line([(0, y * u), (n, y * u)], fill=q("#cfcabd"), width=max(1, int(0.8 * u))) for y in range(0, 72, 9)]
            d.rectangle([38 * u, 40 * u, 62 * u, 70 * u], fill=(16, 17, 18)); d.rectangle([0, 0, n - 1, n - 1], outline=q("#6f5b45"), width=max(2, int(4 * u)))
    elif row == 6:                                                        # signs, 4 : 1 when mapped
        bg, fg = [("#c8352d", "#fff6d8"), ("#e9c33a", "#7a1f18"), ("#f1eee3", "#b3261e"), ("#2c5f9e", "#ffffff"), ("#1f7a4a", "#fdf3b0"), ("#f4f0e2", "#1d4f8c"), ("#d8892b", "#2b1c10"), ("#6db7cf", "#ffffff")][col]; big = Image.new("RGB", (n * 4, n), q(bg)); e = ImageDraw.Draw(big); s = 10
        while s < n and ImageFont.truetype(SANS, s + 4).getlength(WORDS[col]) < n * 3.6 and s < n * 0.62: s += 4
        e.text((n * 2, n * 0.5), WORDS[col], fill=q(fg), font=ImageFont.truetype(SANS, s), anchor="mm"); e.rectangle([0, 0, n * 4 - 1, n - 1], outline=q(fg), width=max(2, int(4 * u))); im = big.resize((n, n), Image.LANCZOS)
    else: im = Image.new("RGB", (n, n), q(PLAIN[col])); return np.asarray(im, np.float32) / 255 * (0.88 + 0.24 * _noise(n, 5, 1500 + k))[..., None]
    a = np.asarray(im, np.float32) / 255; return a * (0.86 + 0.24 * _noise(n, 7, 1400 + k))[..., None] * (1 - 0.18 * np.linspace(0, 1, n)[::-1, None, None] ** 6)


def sheets():
    """Paths of the three sheets, painted once and kept beside the scans."""
    folder = os.path.join(assets.DIR, "around"); os.makedirs(folder, exist_ok=True); out = {}; stamp = hashlib.md5(open(__file__, "rb").read()).hexdigest()[:8]
    for name, cols, rows, fn in (("roofs", 4, 4, lambda w, h, k: _dust(_roof(w, k, ROOFS[k]), 0.74, 0.14)), ("walls", 4, 8, lambda w, h, k: _dust(_wall(w, h, k, *WALLS[k]), 0.80, 0.12)), ("openings", 8, 8, lambda w, h, k: _dust(_opening(w, k), 0.88, 0.05))):
        path = os.path.join(folder, f"{name}_{SIZE}_{stamp}.png")
        if not os.path.exists(path):
            side = SIZE if name != "openings" else SIZE // 2; w, h = side // cols, side // rows; S = np.zeros((side, side, 3), np.uint8)
            for k in range(cols * rows): i, j = k % cols, k // cols; S[j * h : (j + 1) * h, i * w : (i + 1) * w] = (np.clip(fn(w, h, k), 0, 1) * 255).astype(np.uint8)
            tmp = path + f".{os.getpid()}.png"; Image.fromarray(S).save(tmp); os.replace(tmp, path)
            for f in os.listdir(folder):
                if f.startswith(f"{name}_{SIZE}_") and f != os.path.basename(path) and f.endswith(".png"): os.remove(os.path.join(folder, f))
        out[name] = path
    return out


def spot(sheet, k, q):
    """Sheet coordinates of points given as fractions of tile k, 0..1 along and up."""
    cols, rows = {"roofs": (4, 4), "walls": (4, 8), "openings": (8, 8)}[sheet]; m = 0.006; i, j = k % cols, k // cols
    return [((i + m + float(a) * (1 - 2 * m)) / cols, 1 - (j + 1 - m - float(b) * (1 - 2 * m)) / rows) for a, b in q]


def uv(sheet, k, a=0.0, b=1.0, c=0.0, d=1.0):
    """Corners of part of tile k, for a face given as lower left, lower right, upper right, upper left. a..b along, c..d up."""
    cols, rows = {"roofs": (4, 4), "walls": (4, 8), "openings": (8, 8)}[sheet]; m = 0.006; i, j = k % cols, k // cols; U = lambda t: (i + m + t * (1 - 2 * m)) / cols; V = lambda t: 1 - (j + 1 - m - t * (1 - 2 * m)) / rows
    return [(U(a), V(c)), (U(b), V(c)), (U(b), V(d)), (U(a), V(d))]

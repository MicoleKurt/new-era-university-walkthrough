"""Weathered PBR surfaces for the campus: albedo, normal and occlusion-roughness-metalness (ORM) maps.

Every map tiles, is 1024 px and is generated here. Heights are in millimetres, so a normal strength of 1 is the
physically plausible relief when a map is used at its size in TILE (metres per repeat).
"""
import bpy
import numpy as np
from PIL import Image, ImageDraw

from kit import lin, rgb, save

N = 1024
TILE = dict(stucco=4.0, concrete=3.0, slab=4.0, asphalt=5.0, grass=4.0, tile_red=3.0, paver=2.4, floor=2.4, seam=3.2, grille=0.6, city=12.0)


# ---------- tileable building blocks ----------
def _fft(a, filt):
    return np.fft.irfft2(np.fft.rfft2(a) * filt, a.shape).astype(np.float32)


def _freq(ax=1.0, ay=1.0):
    fy, fx = np.fft.fftfreq(N)[:, None] * N * ay, np.fft.rfftfreq(N)[None] * N * ax
    return np.sqrt(fx * fx + fy * fy)


def noise(seed, lo, hi, slope=1.0, ax=1.0, ay=1.0):
    """Band-limited noise, unit deviation. lo and hi are cycles per tile; a high ay stretches it vertically."""
    r = np.maximum(_freq(ax, ay), 1e-3)
    out = _fft(np.random.default_rng(seed).standard_normal((N, N)), r**-slope * (1 - np.exp(-((r / lo) ** 4))) * np.exp(-((r / hi) ** 4)))
    return (out - out.mean()) / out.std()


def blur(a, sx, sy=None):
    fy, fx = np.fft.fftfreq(N)[:, None], np.fft.rfftfreq(N)[None]
    return _fft(a, np.exp(-2 * np.pi**2 * ((fx * sx) ** 2 + (fy * (sx if sy is None else sy)) ** 2)))


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def warp(a, dx, dy):
    """Bilinear lookup displaced by dx, dy pixels, wrapping round the tile."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    x, y = x + dx, y + dy
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    tx, ty = x - x0, y - y0
    x0, y0, x1, y1 = x0 % N, y0 % N, (x0 + 1) % N, (y0 + 1) % N
    return (a[y0, x0] * (1 - tx) + a[y0, x1] * tx) * (1 - ty) + (a[y1, x0] * (1 - tx) + a[y1, x1] * tx) * ty


def cells(k, seed, jitter=0.9):
    """Worley cells on a k x k jittered grid: nearest distance, second distance (in cells) and a random value per cell."""
    rng = np.random.default_rng(seed)
    px, py = 0.5 + jitter * (rng.random((2, k, k)).astype(np.float32) - 0.5)
    tone = rng.random((k, k)).astype(np.float32)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) * (k / N)
    ix, iy = x.astype(int), y.astype(int)
    f1, f2, val = np.full((N, N), 9, np.float32), np.full((N, N), 9, np.float32), np.zeros((N, N), np.float32)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cx, cy = (ix + ox) % k, (iy + oy) % k
            d = np.hypot(ix + ox + px[cy, cx] - x, iy + oy + py[cy, cx] - y)
            near = d < f1
            f2 = np.where(near, f1, np.minimum(f2, d))
            f1, val = np.where(near, d, f1), np.where(near, tone[cy, cx], val)
    return f1, f2, val


def _wrapped(shift_range):
    """Offsets needed to draw something with this bounding box so that it continues across the tile edge."""
    x0, y0, x1, y1, s = shift_range
    return [(ox, oy) for ox in (-s, 0, s) for oy in (-s, 0, s) if x1 + ox >= 0 and x0 + ox < s and y1 + oy >= 0 and y0 + oy < s]


def dots(count, rmin, rmax, seed, power=3.0, where=None):
    """Pits or chips: soft-edged ellipses, mostly small."""
    rng, S = np.random.default_rng(seed), N * 2
    im = Image.new("L", (S, S))
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y, q, e = rng.random() * S, rng.random() * S, rng.random(), 0.7 + 0.6 * rng.random()
        if where is not None and rng.random() > where[int(y / 2) % N, int(x / 2) % N]:
            continue
        r = 2 * (rmin + (rmax - rmin) * q**power)
        for ox, oy in _wrapped((x - r * e, y - r, x + r * e, y + r, S)):
            d.ellipse((x - r * e + ox, y - r + oy, x + r * e + ox, y + r + oy), fill=int(130 + 125 * rng.random()))
    return np.asarray(im.resize((N, N), Image.BOX), np.float32) / 255


def cracks(count, length, seed, width=2, branch=0.012):
    """Hairline cracks as wandering polylines."""
    rng, S = np.random.default_rng(seed), N * 2
    im = Image.new("L", (S, S))
    d = ImageDraw.Draw(im)
    todo = [(*(rng.random(2) * S), rng.random() * 6.283, length) for _ in range(count)]
    while todo:
        x, y, a, left = todo.pop()
        home = a
        while left > 0:
            a += rng.normal(0, 0.42) + 0.22 * (home - a)
            s = 5 + 9 * rng.random()
            x2, y2 = x + s * np.cos(a), y + s * np.sin(a)
            for ox, oy in _wrapped((min(x, x2), min(y, y2), max(x, x2), max(y, y2), S)):
                d.line((x + ox, y + oy, x2 + ox, y2 + oy), fill=int(150 + 105 * min(1, left / 200)), width=width)
            x, y, left = x2 % S, y2 % S, left - s
            if rng.random() < branch and left > 60:
                todo.append((x, y, a + rng.choice([-1, 1]) * (0.6 + 0.6 * rng.random()), left * 0.45))
    return np.asarray(im.resize((N, N), Image.BOX), np.float32) / 255


def drips(count, seed, w=(1.5, 7), length=(60, 420)):
    """Rain and mould runs: each starts at a point, bleeds down the wall and fades out."""
    rng = np.random.default_rng(seed)
    out, row = np.zeros((N, N), np.float32), np.arange(N)
    for _ in range(count):
        x, y, s, L = rng.random() * N, rng.random() * N, w[0] + (w[1] - w[0]) * rng.random() ** 2, length[0] + (length[1] - length[0]) * rng.random() ** 1.6
        t = (row - y) % N
        fall = np.exp(-t / (L * 0.45)) * np.clip(t / 12, 0, 1) * np.clip((N - t) / 200, 0, 1)
        c = np.arange(int(x - 3 * s), int(x + 3 * s) + 1)
        out[:, c % N] += (0.3 + 0.7 * rng.random()) * fall[:, None] * np.exp(-(((c - x) / s) ** 2))[None]
    sway = noise(seed + 1, 2, 14, 1.0, ay=0.6)
    return np.clip(warp(out, 2.2 * sway, 0) * (0.75 + 0.25 * noise(seed + 2, 20, 200, 0.8, ay=0.35)), 0, 1.6)


def normals(h, metres):
    """OpenGL normal map of a height field in millimetres."""
    k = 0.5 / (metres * 1000 / N)
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * k
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def cavity(h, k, radius=5):
    """Occlusion estimated from how far each texel sits below its surroundings (height in millimetres)."""
    return 1 - np.clip(k * (blur(h, radius) - h), 0, 0.75)


def tint(base, *layers):
    """Greyscale or RGB base with (mask, colour, amount) layers mixed over it."""
    img = base if base.ndim == 3 else np.dstack([base] * 3)
    for mask, colour, amount in layers:
        m = np.clip(mask * amount, 0, 1)[..., None]
        img = img * (1 - m) + (colour if isinstance(colour, np.ndarray) and colour.ndim == 3 else rgb(colour)) * m
    return img


def bond(cols, rows, shift=0.5, u=None, v=None):
    """Running bond: distance to the cell edge along x and y (in cells), position in the cell, and the cell index."""
    if u is None:
        v, u = np.mgrid[0:N, 0:N].astype(np.float32) + 0.5
        u, v = u / N * cols, v / N * rows
    r = np.floor(v).astype(int)
    u = u + shift * (r % 2)
    fx, fy = u % 1, v % 1
    return np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy), fx, fy, (r % rows, np.floor(u).astype(int) % cols)


# ---------- surfaces ----------
def textures(only=None):
    """All procedural maps, or just the named ones."""
    T = {}

    def put(name, albedo, h=None, rough=None, ao=None, metal=0.0, q=(84, 80, 76)):
        T[name] = save(albedo, name, q[0])
        if h is not None:
            T[name + "_n"] = save(normals(h, TILE.get(name, 3.0)), name + "_n", q[1])
        if rough is not None:
            one = np.ones((N, N), np.float32)
            T[name + "_orm"] = save(np.dstack([one if ao is None else ao, rough, one * metal]), name + "_orm", q[2])

    for make in (_stucco, _concrete, _slab, _asphalt, _grass, _tile_red, _paver, _floor, _seam, _grille, _capiz, _alu, _city):
        if only is None or make.__name__[1:] in only:
            make(put)
    return T


def _stucco(put):
    grain, fine = noise(1, 90, 420, 0.3), noise(2, 200, 512, 0.0)
    cloud = noise(3, 2.5, 30, 1.3)
    # roller passes: soft vertical bands of varying width, broken along their length
    x = np.arange(N) / N
    band = sum(np.sin(2 * np.pi * (k * x + p)) / 3 for k, p in ((17, 0.1), (19, 0.63), (14, 0.35)))[None].astype(np.float32)
    roller = warp(np.repeat(band, N, 0), 6 * noise(4, 1, 6, 1.0), 0) * (0.6 + 0.4 * noise(5, 2, 12, 1.0, ay=0.7))
    # repairs: trowelled smoother, painted a shade off
    y, xx = np.mgrid[0:N, 0:N]
    wob = 9 * noise(6, 4, 40, 1.2)
    patch = np.zeros((N, N), np.float32)
    for cx, cy, w, h, a in ((250, 690, 84, 52, 1.0), (730, 260, 46, 92, -0.8), (860, 850, 60, 36, 0.7)):
        d = np.maximum(np.abs((xx - cx + N / 2) % N - N / 2) - w, np.abs((y - cy + N / 2) % N - N / 2) - h) + wob
        patch += a * (1 - step(d, -7, 7))
    run = drips(230, 7, (1.2, 5), (80, 460))
    veil = np.clip(noise(8, 5, 90, 0.9, ay=14), 0, 3)
    pits = dots(420, 0.4, 1.6, 9)
    smooth = 1 - 0.55 * np.abs(patch)
    h = (0.34 * grain + 0.20 * fine) * smooth + 0.10 * roller + 0.25 * noise(10, 8, 50, 1.0) - 0.9 * pits
    base = 0.895 + 0.011 * cloud + 0.006 * roller + 0.016 * patch + (0.013 * grain + 0.013 * fine) * smooth
    img = tint(base, (run, "#8d877a", 0.17), (veil, "#a59f92", 0.045), (pits, "#8a8478", 0.4))
    rough = 0.90 + 0.02 * grain - 0.05 * np.abs(patch) - 0.02 * roller + 0.04 * run
    put("stucco", img, h, rough, cavity(h, 0.35, 3), q=(80, 74, 66))


def _concrete(put):
    grain, fine = noise(21, 60, 360, 0.5), noise(22, 180, 512, 0.0)
    cloud, blotch = noise(23, 2.5, 40, 1.3), noise(24, 8, 120, 1.1)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    # board marks every 0.3 m, a panel joint every 1.5 m
    wob = 1.6 * noise(25, 3, 30, 1.2)
    lift = np.random.default_rng(26).normal(0, 1, 10).astype(np.float32)
    by = (y + wob) / N * 10
    board = lift[np.floor(by).astype(int) % 10]
    e = np.abs((by + 0.5) % 1 - 0.5) * N / 10
    seam = np.exp(-((e / 1.3) ** 2)) * step(noise(27, 3, 20, 1.0, ax=1, ay=0.3), -0.9, 0.6)
    ex = np.abs(((x + wob + 200) / N * 2 + 0.5) % 1 - 0.5) * N / 2
    joint = np.exp(-((ex / 1.5) ** 2))
    pores = dots(2600, 0.35, 2.6, 28, 4.0)
    run = drips(330, 29, (1.5, 9), (60, 520))
    veil = np.clip(noise(30, 5, 110, 0.9, ay=11), 0, 3)
    damp = noise(33, 6, 260, 0.75, ay=2.5)                 # mottled growth, drawn out downwards
    mould = step(0.5 * blotch + 0.8 * damp + 0.4 * cloud + 0.8 * run, -0.2, 3.6)
    lichen = step(noise(31, 25, 180, 0.7) + 0.5 * cloud, 2.0, 2.9)
    hair = cracks(3, 750, 32)
    h = 0.30 * grain + 0.16 * fine + 0.35 * blotch + 0.35 * board - 1.6 * pores - 0.9 * seam - 1.8 * joint - 1.0 * hair
    base = 0.785 + 0.020 * cloud + 0.022 * blotch + 0.010 * board + 0.026 * grain + 0.02 * fine
    img = tint(base[..., None] * np.array([1.0, 0.99, 0.965], np.float32), (run, "#4b4a43", 0.42), (veil, "#5c5a52", 0.13), (mould, "#4e4f46", 0.50),
               (lichen, "#d8d8c8", 0.35), (seam, "#6a675f", 0.35), (joint, "#4a4842", 0.55), (hair, "#4a4842", 0.45), (pores, "#45433d", 0.65))
    rough = 0.90 + 0.025 * grain + 0.05 * mould - 0.03 * board * 0.5
    put("concrete", img, h, rough, cavity(h, 0.3, 4) * (1 - 0.3 * joint), q=(82, 78, 68))


def _slab(put):
    """Broomed driveway and step concrete, for horizontal faces: no runs, no form lines."""
    grain, fine = noise(121, 70, 400, 0.4), noise(122, 200, 512, 0.0)
    cloud, blotch = noise(123, 2.5, 30, 1.3), noise(124, 7, 90, 1.2)
    broom = noise(125, 60, 420, 0.3, ax=0.06)
    _, _, tone = cells(300, 126)
    sand = tone - 0.5
    mott = noise(130, 6, 300, 0.8)
    stain = step(0.7 * blotch + 0.5 * cloud + 0.6 * mott, -0.6, 3.4)
    wear = step(noise(127, 5, 60, 1.1) + 0.6 * mott, -0.4, 3.2)
    pits = dots(1500, 0.35, 1.7, 128)
    hair = cracks(2, 1100, 129)
    h = 0.20 * grain + 0.14 * fine + 0.24 * broom * (1 - 0.7 * wear) + 0.25 * sand * wear - 1.1 * pits - 1.2 * hair
    base = 0.80 + 0.016 * cloud + 0.018 * blotch + 0.016 * broom + 0.018 * grain + 0.016 * fine + 0.06 * sand * (0.4 + wear)
    img = tint(base[..., None] * np.array([1.0, 0.985, 0.95], np.float32), (stain, "#6b6456", 0.36), (wear, "#dcd8cc", 0.22), (hair, "#4a4740", 0.55), (pits, "#5a564c", 0.5))
    put("slab", img, h, 0.91 + 0.02 * grain - 0.07 * wear, cavity(h, 0.3, 3), q=(80, 74, 66))


def _asphalt(put):
    f1, f2, tone = cells(330, 41)
    g1, _, big = cells(120, 42)
    fine = noise(43, 200, 512, 0.0)
    cloud, blotch = noise(44, 2.5, 30, 1.3), noise(45, 8, 110, 1.1)
    wear = step(blotch + 0.5 * cloud, -1.0, 2.4)          # binder worn off, aggregate exposed
    stone = step(f2 - f1, 0.08, 0.4)
    chunk = (big > 0.72) * step(0.42 - g1, 0.0, 0.14)     # larger chippings
    y, x = np.mgrid[0:N, 0:N]
    wob = 5 * noise(46, 4, 60, 1.1)
    patch, rim = np.zeros((N, N), np.float32), np.zeros((N, N), np.float32)
    for cx, cy, w, hh in ((300, 330, 118, 82), (770, 800, 60, 128)):
        d = np.maximum(np.abs((x - cx + N / 2) % N - N / 2) - w, np.abs((y - cy + N / 2) % N - N / 2) - hh) + wob
        patch += 1 - step(d, -3, 3)
        rim += np.exp(-((d / 2.5) ** 2))
    hair = cracks(5, 800, 47, branch=0.02)
    grime = noise(50, 6, 320, 0.75)
    oil = step(noise(48, 5, 40, 1.4) + 0.4 * grime, 1.0, 3.4)
    dust = step(noise(49, 4, 70, 1.2) + 0.7 * grime - 0.5 * patch, -0.5, 3.0)
    h = 1.5 * stone * (0.35 + 0.65 * tone) * (0.55 + 0.45 * wear) + 1.0 * chunk + 0.25 * fine + 0.5 * blotch - 3.0 * hair - 0.8 * rim
    base = 0.435 + 0.010 * cloud + 0.012 * blotch - 0.040 * patch + stone * (0.13 * (tone - 0.42)) * (0.5 + 0.7 * wear) + 0.10 * chunk * (big - 0.62) * 3 + 0.018 * fine
    base = base - 0.055 * (1 - stone)
    img = tint(base[..., None] * np.array([1.02, 1.0, 0.965], np.float32), (dust, "#a39d90", 0.36), (oil, "#2b2a25", 0.30), (rim, "#2a2926", 0.28), (hair, "#1d1c1a", 0.7))
    rough = 0.90 - 0.10 * chunk - 0.05 * stone * tone - 0.16 * oil + 0.05 * dust
    put("asphalt", img, h, rough, cavity(h, 0.22, 3), q=(78, 72, 64))


def _grass(put):
    rng, S = np.random.default_rng(61), N * 2
    lush, dry = noise(62, 3, 26, 1.1), noise(63, 3.5, 40, 1.0)
    clump = noise(64, 14, 90, 0.8)
    bare = step(noise(65, 5, 60, 1.0) + 0.35 * dry, 1.75, 2.8)
    clover = step(noise(66, 5, 34, 1.1), 1.0, 1.7)
    grit = noise(67, 40, 500, 0.5)
    soil = np.clip(rgb("#5a4a33") * (1 + 0.16 * grit[..., None]) * (0.62 + 0.38 * bare[..., None]), 0, 1)
    im = Image.fromarray((soil * 255).astype(np.uint8)).resize((S, S), Image.BILINEAR)
    hi = Image.fromarray((40 + 10 * np.clip(grit, -2, 2)).astype(np.uint8)).resize((S, S), Image.BILINEAR)
    d, dh = ImageDraw.Draw(im), ImageDraw.Draw(hi)
    count = 170000
    x, y = rng.random(count) * S, rng.random(count) * S
    px, py = (x / 2).astype(int) % N, (y / 2).astype(int) % N
    a = rng.random(count) * 6.283
    # neighbouring blades lean together
    a = np.where(rng.random(count) < 0.55, 3.0 * noise(68, 10, 60, 1.0)[py, px] + rng.normal(0, 0.6, count), a)
    L = (13 + 17 * rng.random(count)) * (1 + 0.18 * clump[py, px])
    t = np.clip(0.5 + 0.17 * lush[py, px] + 0.12 * clump[py, px] + rng.normal(0, 0.2, count), 0, 1)[:, None]
    straw = rng.random(count) < 0.035 + 0.30 * step(dry, 0.9, 2.6)[py, px]
    col = rgb("#4a6a22") * (1 - t) + rgb("#83a03c") * t
    col = np.where(straw[:, None], rgb("#a3995c") * (0.8 + 0.35 * rng.random((count, 1))), col)
    keep = rng.random(count) > 0.86 * bare[py, px]
    depth = np.arange(count) / count
    col = np.clip(col * (0.58 + 0.46 * depth[:, None]), 0, 1) * 255
    leafy = (rng.random(count) < 0.34 * clover[py, px]) & (depth > 0.45)
    bend = rng.normal(0, 0.45, count)
    for i in np.flatnonzero(keep):
        X, Y, l, c, z = x[i], y[i], L[i], col[i], 60 + 150 * depth[i]
        off = _wrapped((X - l, Y - l, X + l, Y + l, S))
        if leafy[i]:
            c = np.array([72, 106, 38]) * (0.78 + 0.4 * t[i, 0])
            r = 2.6 + 1.5 * (l - 13) / 17
            for k in range(3):
                q = a[i] + k * 2.094
                lx, ly = X + r * 1.05 * np.cos(q), Y + r * 1.05 * np.sin(q)
                shade = tuple(int(v) for v in c * (0.9 + 0.09 * k))
                for ox, oy in off:
                    box = (lx - r + ox, ly - r + oy, lx + r + ox, ly + r + oy)
                    d.ellipse(box, fill=shade)
                    dh.ellipse(box, fill=int(z + 25))
            continue
        x1, y1 = X + 0.5 * l * np.cos(a[i]), Y + 0.5 * l * np.sin(a[i])
        x2, y2 = x1 + 0.5 * l * np.cos(a[i] + bend[i]), y1 + 0.5 * l * np.sin(a[i] + bend[i])
        lo, up = tuple(int(v) for v in c * 0.80), tuple(int(min(255, v * 1.10)) for v in c)
        for ox, oy in off:
            d.line((X + ox, Y + oy, x1 + ox, y1 + oy), fill=lo, width=3)
            d.line((x1 + ox, y1 + oy, x2 + ox, y2 + oy), fill=up, width=2)
            dh.line((X + ox, Y + oy, x1 + ox, y1 + oy), fill=int(z), width=3)
            dh.line((x1 + ox, y1 + oy, x2 + ox, y2 + oy), fill=int(z + 40), width=2)
    img = np.asarray(im.resize((N, N), Image.BOX), np.float32) / 255
    h = np.asarray(hi.resize((N, N), Image.BOX), np.float32) / 255 * 14 + 1.6 * clump
    put("grass", img, blur(h, 0.7), 0.90 + 0.06 * bare - 0.10 * clover, cavity(h, 0.07, 4), q=(80, 70, 62))


def _tile_red(put):
    cols, rows = 14, 48
    wob = 0.35 * noise(81, 20, 200, 0.8)
    v, u = np.mgrid[0:N, 0:N].astype(np.float32) + 0.5
    ex, ey, fx, fy, cell = bond(cols, rows, 0.5, (u + wob) / N * cols, (v + wob) / N * rows)
    rng = np.random.default_rng(82)
    pick = lambda f: f((rows, cols)).astype(np.float32)[cell]
    tone, tx, ty = pick(rng.standard_normal), pick(rng.standard_normal), pick(rng.standard_normal)
    odd = pick(rng.random)
    # distance to the joint in millimetres
    mm = TILE["tile_red"] * 1000
    e = np.minimum(ex * mm / cols, ey * mm / rows)
    m = step(e, 1.4, 4.2)
    cloud, grain, fine = noise(83, 2.5, 24, 1.2), noise(84, 60, 400, 0.4), noise(85, 200, 512, 0)
    chips = dots(240, 0.5, 2.4, 86, 3.0) * m
    soot = np.clip(noise(87, 5, 120, 0.9, ay=9), 0, 3)
    lime = drips(26, 88, (1, 3.5), (40, 180))
    t = np.clip(0.5 + 0.17 * tone + 0.09 * cloud + 0.07 * grain, 0, 1)[..., None]
    body = rgb("#93381f") * (1 - t) + rgb("#b5502f") * t
    burn = np.where(odd < 0.05, 0.36 - 6 * odd, 0) * (0.65 + 0.35 * np.clip(grain, -1, 1))
    body = body * (1 - burn[..., None])                   # over-fired or replaced tiles
    body = np.where((odd > 0.975)[..., None], body * np.array([1.1, 1.13, 1.12], np.float32), body)
    body = body * (1 + 0.035 * fine[..., None]) * (0.95 + 0.05 * step(e, 3, 14)[..., None])
    grout = rgb("#7b4a3a") * (1 + 0.10 * grain + 0.05 * cloud)[..., None]
    img = tint(grout * (1 - m[..., None]) + body * m[..., None], (soot, "#4b2217", 0.10), (lime, "#d9b9a6", 0.16), (chips, "#6a2c1c", 0.6))
    h = 2.2 * step(e, 0.8, 6.5) + m * (0.45 * tx * (fx - 0.5) * 2 + 0.28 * ty * (fy - 0.5) * 2) + 0.05 * grain + 0.05 * fine - 0.9 * chips + 0.12 * noise(89, 12, 60, 0.8)
    rough = 0.86 * (1 - m) + m * (0.46 + 0.04 * tone + 0.05 * cloud + 0.03 * grain + 0.05 * soot) + 0.25 * chips
    put("tile_red", img, h, rough, 0.62 + 0.38 * step(e, 0.5, 5.5), q=(84, 80, 72))


def _paver(put):
    # 200 x 100 mm blocks; the zigzag edge is a triangle wave applied to a running bond
    y, x = (np.mgrid[0:N, 0:N].astype(np.float32) + 0.5) * 24 / N
    tri = lambda p: 4 * np.abs(p % 1 - 0.5) - 1
    wob = 0.012 * noise(101, 20, 160, 0.8)
    X, Y = x + 0.13 * tri(y + 0.5) + wob, y + 0.13 * tri(x + 0.25) + wob
    ex, ey, fx, fy, cell = bond(12, 24, 0.5, X / 2, Y)
    rng = np.random.default_rng(102)
    pick = lambda f: f((24, 12)).astype(np.float32)[cell]
    tone, hue, tx, ty, sink = (pick(rng.standard_normal) for _ in range(5))
    e = np.minimum(ex * 200, ey * 100)                    # millimetres to the joint centre
    m = step(e, 1.6, 4.6)
    f1, f2, sand = cells(360, 103)
    cloud, blotch, fine = noise(104, 2.5, 24, 1.2), noise(105, 8, 110, 1.0), noise(106, 200, 512, 0)
    pits = dots(1500, 0.4, 1.7, 107) * m
    moss = step(noise(108, 6, 60, 0.9), 0.3, 1.9)
    t = np.clip(0.5 + 0.17 * tone + 0.07 * cloud + 0.09 * blotch, 0, 1)[..., None]
    body = rgb("#7b625a") * (1 - t) + rgb("#9f867a") * t
    body = body * (1 + np.array([0.016, 0, -0.018], np.float32) * hue[..., None]) * (1 + 0.16 * (sand - 0.5) + 0.04 * fine)[..., None]
    fill = rgb("#5c5044") * (1 + 0.14 * fine)[..., None]
    fill = fill * (1 - 0.7 * moss[..., None]) + rgb("#4d5532") * 0.7 * moss[..., None]
    grime = step(blotch + 0.4 * cloud, 0.6, 2.6)
    img = tint(fill * (1 - m[..., None]) + body * m[..., None], (grime, "#4c443d", 0.26), (moss * (1 - step(e, 3, 16)), "#5a5e3e", 0.30), (pits, "#4e423b", 0.6))
    h = 5.0 * step(e, 0.5, 10) + m * (0.8 * tx * (fx - 0.5) + 0.6 * ty * (fy - 0.5) + 0.35 * sink) + 0.40 * (sand - 0.5) + 0.12 * fine - 1.0 * pits
    put("paver", img, h, 0.90 + 0.05 * (1 - m) - 0.03 * tone * m, 0.45 + 0.55 * step(e, 0.5, 9), q=(82, 78, 68))


def _floor(put):
    ex, ey, fx, fy, cell = bond(4, 4, 0.0)
    rng = np.random.default_rng(141)
    pick = lambda f: f((4, 4)).astype(np.float32)[cell]
    tone, tx, ty = (pick(rng.standard_normal) for _ in range(3))
    e = np.minimum(ex, ey) * 600
    m = step(e, 1.0, 3.2)
    _, _, s1 = cells(420, 142)
    _, _, s2 = cells(210, 143)
    veil, scuff = noise(144, 3, 40, 1.1), noise(145, 6, 140, 0.9)
    marks = cracks(26, 90, 146, 1, 0)
    _, _, s3 = cells(500, 148)
    speck = 0.035 * (s1 - 0.5) + 0.03 * (s2 - 0.5) + 0.03 * (s3 > 0.9) - 0.09 * (s3 < 0.05)
    base = rgb("#dfd6c6") * (1 + 0.010 * tone + speck + 0.010 * veil)[..., None]
    img = tint(rgb("#a1978a") * (1 + 0.03 * scuff)[..., None] * (1 - m[..., None]) + base * m[..., None], (np.clip(scuff, 0, 3), "#b3a894", 0.05), (marks, "#8f8576", 0.18))
    h = 0.7 * step(e, 0.6, 3.6) + m * 0.35 * (tx * (fx - 0.5) + ty * (fy - 0.5)) + 0.03 * noise(147, 4, 20, 1)
    rough = 0.80 * (1 - m) + m * (0.20 + 0.035 * np.clip(scuff, -1.5, 3) + 0.02 * veil + 0.12 * marks)
    put("floor", img, h, rough, 0.8 + 0.2 * m, q=(80, 82, 74))


def _seam(put):
    x = (np.arange(N, dtype=np.float32) + 0.5) / N * 8
    f = (x % 1 - 0.5) * 400                               # millimetres from the seam
    rib = np.clip((15 - np.abs(f)) / 6, 0, 1)
    pencil = sum(np.exp(-(((np.abs(f) - p) / 7) ** 2)) for p in (75, 140))
    cell = np.floor(x + 0.5).astype(int) % 8
    pan = np.random.default_rng(161).normal(0, 1, 8).astype(np.float32)[cell]
    row = lambda a: np.repeat(a[None].astype(np.float32), N, 0)
    rib, pencil, pan, side = row(rib), row(pencil), row(pan), row(np.exp(-np.clip(np.abs(f) - 14, 0, None) / 16))
    streak, cloud = noise(162, 5, 150, 0.8, ay=16), noise(163, 2.5, 30, 1.3)
    can, fine = noise(164, 3, 16, 1.0, ax=1.0, ay=1.6), noise(165, 120, 512, 0.2)
    run = drips(170, 166, (1, 4), (90, 520))
    base = 0.90 + 0.010 * pan + 0.012 * cloud + 0.012 * streak + 0.02 * rib + 0.005 * fine
    img = tint(base, (side * (1 - rib), "#6f6d66", 0.20 + 0.07 * np.clip(streak, -2, 2)), (run, "#827f76", 0.20), (np.clip(streak, 0, 3), "#a5a39b", 0.07))
    h = 25 * rib + 1.2 * pencil + 0.8 * can * (1 - rib)   # slight oil-canning between seams
    rough = 0.44 + 0.03 * streak + 0.03 * cloud + 0.12 * side + 0.10 * run
    put("seam", img, h, rough, 1 - 0.35 * side * (1 - rib), q=(82, 86, 74))


def _grille(put):
    y = ((np.arange(N, dtype=np.float32) + 0.5) / N * 24) % 1
    slat = np.where(y < 0.62, 0.74 + 0.20 * (1 - y / 0.62), 0.16 + 0.30 * step(y, 0.80, 1.0))
    img = np.repeat(slat[:, None], N, 1)
    x = (np.arange(N) / N * 4) % 1
    img = img * (1 - 0.35 * np.exp(-(((x - 0.5) / 0.012) ** 2)))[None]
    dust = np.clip(noise(181, 3, 60, 1.0, ay=3), 0, 3)
    put("grille", tint(img * (1 + 0.012 * noise(182, 20, 300, 0.6)), (dust, "#6f6556", 0.13)), q=(80, 0, 0))


def _window(put, name, seed, cols, rows, bar_x, bar_y, border, frame, leaf_line, pane):
    """2 x 2 atlas of whole windows. pane(rng, quadrant, shape) returns colour, roughness and height of one light."""
    S = N // 2
    rng = np.random.default_rng(seed)
    img, rough = np.zeros((N, N, 3), np.float32), np.zeros((N, N), np.float32)
    h, ao = np.zeros((N, N), np.float32), np.ones((N, N), np.float32)
    wear, fine = noise(seed + 1, 12, 200, 0.8), noise(seed + 2, 80, 512, 0.2)
    base = rgb(frame) * (1 + 0.035 * wear + 0.03 * fine)[..., None]
    for q in range(4):
        oy, ox = (q // 2) * S, (q % 2) * S
        y, x = np.mgrid[0:S, 0:S] + 0.5
        cw, ch = (S - 2 * border) / cols, (S - 2 * border) / rows
        c, r = np.floor((x - border) / cw).astype(int), np.floor((y - border) / ch).astype(int)
        fx, fy = (x - border) - c * cw, (y - border) - r * ch
        # signed distance into the glass; negative on the steel
        dl, dr, dt, db = fx - bar_x / 2, cw - bar_x / 2 - fx, fy - bar_y / 2, ch - bar_y / 2 - fy
        inside = np.minimum(np.minimum(dl, dr), np.minimum(dt, db))
        outer = (c < 0) | (c >= cols) | (r < 0) | (r >= rows)
        inside = np.where(outer, -border, inside)
        g = step(inside, -0.5, 0.5).astype(np.float32)
        col, rg, hh = np.zeros((S, S, 3), np.float32), np.zeros((S, S), np.float32), np.zeros((S, S), np.float32)
        for i in range(rows):
            for j in range(cols):
                s = (slice(max(0, int(border + i * ch)), int(border + (i + 1) * ch) + 1), slice(max(0, int(border + j * cw)), int(border + (j + 1) * cw) + 1))
                col[s], rg[s], hh[s] = pane(rng, (i, j), (fx[s] / cw, fy[s] / ch), (slice(oy + s[0].start, oy + s[0].stop), slice(ox + s[1].start, ox + s[1].stop)))
        # the frame shades the head of every light; dirt gathers on the bottom rail
        shade = 1 - 0.42 * np.exp(-np.clip(dt, 0, None) / 3.0) - 0.16 * np.exp(-np.clip(dl, 0, None) / 2.0) - 0.12 * np.exp(-np.clip(db, 0, None) / 3.5)
        steel = base[oy : oy + S, ox : ox + S].copy()
        lit = np.where(np.minimum(dt, db) < np.minimum(dl, dr), np.where(db < dt, 1.08, 0.86), np.where(dr < dl, 1.05, 0.93))
        steel *= np.where(outer, 1.0, lit)[..., None]
        if leaf_line:                                     # shadow gap where two casements meet
            gap = np.exp(-((np.minimum(fx, cw - fx) / 0.75) ** 2)) * ~outer * (np.round((x - border) / cw).astype(int) % leaf_line == 0)
            steel *= (1 - 0.5 * gap)[..., None]
        rim = np.minimum(np.minimum(x, S - x), np.minimum(y, S - y))
        steel *= (0.72 + 0.28 * step(rim, 0, 4))[..., None]
        k = g[..., None]
        s = (slice(oy, oy + S), slice(ox, ox + S))
        img[s] = steel * (1 - k) + col * shade[..., None] * k
        rough[s] = (0.55 + 0.05 * wear[s]) * (1 - g) + rg * g
        h[s] = 14 * (1 - step(inside, -1.5, 1.5)) + hh * g
        ao[s] = 1 - 0.4 * g * np.exp(-np.clip(inside, 0, None) / 4)
    TILE[name] = 4.0
    put(name, img, h, rough, ao, q=(88, 82, 74))


def _capiz(put):
    stip, mott = noise(201, 110, 420, 0.2), noise(202, 6, 60, 1.0)
    dirt = np.clip(noise(203, 6, 120, 0.9, ay=5), 0, 3)

    def pane(rng, ij, f, s):
        k, tone = rng.random(), rng.normal()
        glow = 0.022 * mott[s] - 0.05 * (f[1] - 0.5)
        if k < 0.045:                                     # broken light replaced with clear glass: dark room behind
            c = rgb("#38464a") * (1 + 0.12 * tone - 0.5 * (f[1] - 0.5) + 0.02 * mott[s])[..., None]
            return c, 0.10, 0.0
        a = "#b3baa6" if k < 0.12 else "#c9ccd0" if k < 0.17 else "#99a598" if k < 0.24 else "#c3cab7"
        c = rgb(a) * (1 + 0.030 * tone + glow + 0.028 * stip[s])[..., None]
        d = (0.07 * dirt[s] + 0.10 * np.clip(f[1] - 0.8, 0, 1) * 5 * (0.4 + 0.3 * rng.random()))[..., None]
        return c * (1 - d) + rgb("#7f7a68") * d, 0.38 + 0.03 * stip[s] + 0.05 * dirt[s], 0.5 * stip[s] + 1.0 * mott[s]

    _window(put, "capiz", 200, 8, 4, 9.0, 4.5, 7.0, "#a07a68", 2, pane)


def _alu(put):
    sky = noise(221, 1.5, 9, 1.4)

    def pane(rng, ij, f, s):
        tone = rng.normal()
        c = rgb("#22343b") * (1 + 0.10 * tone + 0.035 * sky[s] + 0.35 * (0.5 - f[1]))[..., None]
        blind = 0.0 if rng.random() > 0.22 else 0.35 + 0.5 * rng.random()
        if blind:                                         # drawn blind behind the glass
            slat = 0.93 + 0.07 * np.sin(f[1] * 6.283 * 22)
            m = (1 - step(f[1], blind - 0.01, blind + 0.01))[..., None] * 0.55
            c = c * (1 - m) + rgb("#7d8582") * slat[..., None] * m
        return c, 0.07 + 0.01 * np.abs(sky[s]), 0.0

    _window(put, "alu", 220, 4, 2, 9.0, 8.0, 9.0, "#d6d9d8", 1, pane)


def _city(put):
    rng, S = np.random.default_rng(241), N // 4
    img = np.ones((N, N, 3), np.float32) * (0.88 + 0.03 * noise(242, 2.5, 60, 1.2) + 0.015 * noise(243, 60, 400, 0.3))[..., None]
    img = tint(img, (drips(260, 244, (1.5, 7), (40, 260)), "#6f6a5e", 0.30), (np.clip(noise(245, 5, 90, 0.9, ay=9), 0, 3), "#8a8476", 0.12))
    for i in range(4):
        img[i * S : i * S + 3] *= 0.72                    # floor line
        for j in range(4):
            k = rng.random()
            h, w = int(S * (0.36 + 0.10 * rng.random())), int(S * (0.34 + 0.26 * rng.random()))
            y, x = i * S + int(S * 0.28) + int(6 * rng.random()), j * S + int(S * (0.14 + 0.14 * rng.random()))
            img[y - 5 : y + h + 5, x - 5 : x + w + 5] = np.array([0.80, 0.79, 0.76]) * (0.75 + 0.3 * rng.random())
            img[y + h + 5 : y + h + 10, x - 9 : x + w + 9] *= 0.62
            glass = rgb("#34434a") * (0.75 + 0.6 * rng.random()) * np.linspace(0.75, 1.2, h, dtype=np.float32)[:, None, None]
            img[y : y + h, x : x + w] = glass
            if k < 0.30:                                  # curtains
                img[y : y + h, x : x + w // 3] = rgb("#a49a86") * 0.8
            n = 2 + int(rng.integers(0, 3))
            for b in range(1, n):
                img[y : y + h, x + w * b // n - 2 : x + w * b // n + 1] = 0.66
            if k > 0.55:                                  # security grille
                for b in range(6, w, 9):
                    img[y - 3 : y + h + 3, x + b] = img[y - 3 : y + h + 3, x + b] * 0.5 + 0.18
                for b in range(8, h, 26):
                    img[y + b, x - 3 : x + w + 3] = 0.42
            if k > 0.78:                                  # window air conditioner
                a, c = y + h - 34, x + w // 2 - 22
                img[a : a + 30, c : c + 44] = 0.72
                img[a + 5 : a + 25 : 3, c + 4 : c + 40] = 0.34
                img[a + 30 : a + 36, c : c + 44] *= 0.55
            img[y : y + 5, x : x + w] *= 0.55
    put("city", img, q=(82, 0, 0))


# ---------- material ----------
def _mean_rough(path):
    return float(np.asarray(Image.open(path).convert("RGB"), np.float32)[..., 1].mean() / 255)


def _occlusion_group():
    """The node group Blender's glTF exporter reads the occlusion texture from."""
    g = bpy.data.node_groups.get("glTF Material Output")
    if g is None:
        g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        g.nodes.new("NodeGroupInput")
    return g


def material(name, color="#ffffff", rough=None, metal=0.0, albedo=None, normal=None, nstrength=1.0, orm=None, emit=None, estr=1.0, alpha=None):
    """kit.material plus an ORM map.

    With `orm`, `rough` is the average roughness wanted: it becomes a factor on the map (glTF factors stop at 1, so it
    can only lower the authored values). Leave it out to use the map as authored. `metal` above 0 scales the map's blue channel.
    """
    import kit

    m = kit.material(name, color, 0.8 if rough is None else rough, metal, albedo, normal, nstrength, emit, estr, alpha)
    if not orm:
        return m
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(orm, check_existing=True)
    t.image.colorspace_settings.name = "Non-Color"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t.outputs["Color"], sep.inputs["Color"])

    def scaled(out, factor, socket):
        if factor < 0.999:
            k = nt.nodes.new("ShaderNodeMath")
            k.operation = "MULTIPLY"
            k.inputs[1].default_value = factor
            nt.links.new(sep.outputs[out], k.inputs[0])
            nt.links.new(k.outputs[0], b.inputs[socket])
        else:
            nt.links.new(sep.outputs[out], b.inputs[socket])

    scaled("Green", 1.0 if rough is None else min(1.0, rough / _mean_rough(orm)), "Roughness")
    scaled("Blue", metal, "Metallic")
    g = nt.nodes.new("ShaderNodeGroup")
    g.node_tree = _occlusion_group()
    nt.links.new(sep.outputs["Red"], g.inputs["Occlusion"])
    return m

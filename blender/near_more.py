"""Palms, tiered and slim trees, bamboo, crotons and wild shrubs as they look from a few steps away. near_plants.py calls this.

    python blender/near_more.py photographs [NAME...]          # only after a change of SPRAYS: takes the pictures again, into blender/cards/sprays_b.webp

A palm leaf is a bent rib with short pieces of a comb on it, three to five leaflets each. Every piece stands at its own angle out of the
leaf and hangs down at its end. Ribs, crowns and trunks are those of trees.py, so the light version for far away has the same outline.
"""
import math
import sys

import bpy  # noqa: F401
import numpy as np

import b_plants as B
import near_plants as N
import trees
from trees import TAU, UP, Geo, blend, jitter, lin, rosettes, unit

SHEET, MAT = "sprays_b", "LEAF_sprays_b"
trees.SHAPE["leaflet"] = ((0, 0.03, 0.18, 0.50, 0.80, 0.93, 1), (0, 0.55, 0.95, 1.0, 0.68, 0.32, 0))
N.SMOOTH["obovate"] = (N.T7, (0, 0.20, 0.36, 0.62, 0.90, 1.0, 0.72, 0))
COMB = 8          # leaflets in one picture


# ------------------------------------------------------------------ what is photographed
def comb(col, W=0.062, dry=0.0):
    """Leaflets side by side in the unit square, their feet at the lower edge."""
    def make(rng):
        G = Geo(); n = COMB; x = (np.arange(n) + 0.5) / n + rng.normal(0, 0.006, n); L = 0.98 * rng.uniform(0.86, 1.0, n) * (1 - dry * rng.random(n) * 0.5); lean = rng.normal(0, 0.012 + 0.03 * dry, n); go = rng.random(n) > dry * 0.3
        P = np.column_stack([x, 0 * x, 0 * x - 0.01]); A = np.column_stack([lean, 0 * x, 1 + 0 * x]); F = np.column_stack([rng.normal(0, 0.25 + dry, n), -np.ones(n), 0 * x]); C = jitter(rng, lin(col), n, 0.10 + 0.15 * dry, 0.05)
        G.leaves("leaf_palm", P[go], A[go], F[go], L[go], W * rng.uniform(0.85, 1.12, n)[go], trees.CELL["blade"][0], C[go], "leaflet", 0.10, 0.5 + 0.5 * dry, 0.0); return G
    return make, (0, -1, 0), True


def stars(cell, leaf, lw, col, tips, count, spread=(0.45, 1.6), shape="obovate", box=(0.32, 0.1, 0.2), axis=0.25, sag=0.4, mat="leaf_gloss", red=0.0, twig=0.006, stagger=0.04, fresh=0.2, curl=0.5):
    """A piece of a level branch: a few twig ends, each with its star of leaves."""
    def make(rng):
        G = Geo(); T = (rng.random((tips, 3)) * 2 - 1) * box; T[:, 2] += box[2]; root = np.array([-box[0] * 1.1, 0, 0])
        for q in T: m = root + (q - root) * [0.6, 0.6, 0.1]; G.tube("stalk", np.array([root, m, q]), [twig, twig * 0.8, twig * 0.5], 4, lin("#6b5a48"))
        p, a, nn, age, j = rosettes(rng, T, unit(UP + rng.normal(0, axis, T.shape)), rng.integers(*count, tips), spread, stagger); m = len(p); f = np.clip(rng.normal(fresh, 0.25, tips)[j] + 0.25 * (1 - age), 0, 1); C = trees.aged(rng, jitter(rng, blend(*col, f), m, 0.17, 0.10), j, 0.09)
        old = (rng.random(m) < red) & (age > 0.4); C[old] = jitter(rng, lin("#a8481f"), int(old.sum()), 0.25, 0.2); L = rng.uniform(*leaf, m); G.leaves(mat, p, a, nn, L, L * lw * rng.uniform(0.9, 1.1, m), rng.choice(trees.CELL[cell], m), C, shape, rng.uniform(0.3, 1.1, m) * curl, rng.uniform(0.1, 0.35, m), sag * (0.3 + age)); return G
    return make


def hang(n, L=(0.12, 0.20)):
    """Twigs of the mast tree: long wavy leaves that hang down close together."""
    def make(rng):
        G = Geo(); T = np.column_stack([rng.uniform(-0.15, 0.15, n), rng.uniform(-0.06, 0.06, n), rng.uniform(0, 0.30, n)])
        for q in T[::2]: G.tube("stalk", np.array([[q[0] * 0.4, 0.08, q[2] + 0.05], q]), [0.004, 0.002], 3, lin("#6b5a48"))
        p, A, nn, age, i = rosettes(rng, T, unit(np.array([0, -0.5, -0.7]) + rng.normal(0, 0.35, (n, 3))), rng.integers(5, 9, n), (0.25, 1.05), 0.14); m = len(p); l = rng.uniform(*L, m); f = np.clip(rng.normal(0.12, 0.22, n)[i], 0, 1)
        G.leaves("leaf_gloss", p, A, unit(nn + [0, -0.8, 0.5]), l, l * rng.uniform(0.20, 0.27, m), rng.choice(trees.CELL["long"], m), trees.aged(rng, jitter(rng, blend("#3b5f22", "#8aa83c", f), m, 0.18, 0.08), i, 0.05), "lance", rng.uniform(0.1, 0.5, m), 0.3, rng.uniform(0.9, 2.2, m)); return G
    return make, N.SIDE


def flowered(make, n, col="#d4401c", size=0.05):
    """The same twigs with flower heads at their upper ends."""
    def more(rng):
        G = make(rng); P = np.concatenate([v for q in G.p.values() for v in q[0]]); hi = P[P[:, 2] > np.quantile(P[:, 2], 0.80)]; at = hi[N.spread(hi, n, 0.12)]; at[:, 1] = P[:, 1].min() * 0.8; trees.heads(G, rng, at, col, size, 1, 22); return G
    return more


def undergrowth(broad, grass, H=0.42, R=0.24):
    """Weeds seen from the side: broad leaves, thin stems and long blades of grass from one foot."""
    def make(rng):
        G = Geo(); T, D = [], []
        for k in range(broad):
            b = np.array([rng.normal(0, 0.4) * R, rng.normal(0, 0.05), 0]); t = b + [rng.normal(0, 0.55) * R, rng.normal(0, 0.05), H * rng.uniform(0.35, 1.0)]; m = (b + t) / 2 + rng.normal(0, 0.015, 3); G.tube("stalk", np.array([b, m, t]), [0.004, 0.003, 0.0015], 3, lin("#6d7a40"))
            for s in (0.4, 0.7, 1.0): T.append(b + (t - b) * s); D.append(unit(t - b))
        if broad: T, D = np.array(T), np.array(D); p, a, nn, age, i = rosettes(rng, T, D, rng.integers(3, 6, len(T)), (0.6, 1.5), 0.04); m = len(p); L = rng.uniform(0.045, 0.10, m); G.leaves("leaf_matt", p, a, nn, L, L * rng.uniform(0.45, 0.7, m), rng.choice(trees.CELL["broad"] + trees.CELL["gloss"], m), trees.aged(rng, jitter(rng, blend("#4f6f2c", "#9aae4c", rng.random(m) ** 1.6), m, 0.2, 0.12), i, 0.10), "ovate", 0.6, 0.3, 0.4)
        k = grass; f = np.column_stack([rng.normal(0, 0.33, k) * R, rng.normal(0, 0.03, k), 0 * np.arange(k)]); d = unit(np.column_stack([rng.normal(0, 0.45, k), rng.normal(0, 0.15, k), np.ones(k)])); L = rng.uniform(0.5, 1.15, k) * H * 1.1
        G.leaves("leaf_matt", f, d, unit(np.column_stack([rng.normal(0, 0.5, k), -np.ones(k), 0.2 * np.ones(k)])), L, 0.0085, trees.CELL["grass"][0], jitter(rng, blend("#61793a", "#bcb070", rng.random(k) ** 2), k, 0.16, 0.08), "fine", rng.uniform(0.2, 0.9, k), 0.3, rng.uniform(0.1, 0.8, k)); return G
    return make, N.SIDE


SAN, WIL, LAN = ("#33591f", "#74983a"), ("#4c7030", "#8fae4c"), ("#33561f", "#6f9336")
DARK, BRIGHT, LIME = ("#2c4a20", "#5b7a34"), ("#4f8a26", "#9cc63e"), ("#7c9a2c", "#c9d44c")
TALI, MANT, BAMB = ("#4a682e", "#92aa46"), ("#74894a", "#d8d99c"), ("#58812e", "#9fb04a")
TIER = (0, -0.75, 1)
SPRAYS = dict(
    talisay_1=((stars("broad", (0.15, 0.24), 0.52, TALI, 12, (7, 12), red=0.05), (0, -1, 0.35)), 512, "talisay_a"), rain_1=(N.bunch("rain_bough", 4, 0.50), 512, "rain_a"),
    talisay_2=((stars("broad", (0.15, 0.24), 0.52, TALI, 9, (7, 11), red=0.09, box=(0.26, 0.22, 0.05)), TIER), 256, "talisay_a"), rain_2=(N.bunch("rain_bough", 1, 0.42), 256, "rain_t"),
    mantaly_1=((stars("small", (0.026, 0.042), 0.55, MANT, 60, (5, 9), (0.6, 1.7), "rhomb", (0.20, 0.17, 0.02), 0.3, 0.1, "leaf_matt", twig=0.0022, stagger=0.02, fresh=0.45), TIER), 256, "mantaly_p", 0.82, 0.5), mantaly_2=((stars("small", (0.026, 0.042), 0.55, MANT, 62, (5, 9), (0.6, 1.7), "rhomb", (0.17, 0.10, 0.07), 0.35, 0.2, "leaf_matt", twig=0.0022, stagger=0.02, fresh=0.45), (0, -1, 0.35)), 256, "mantaly_p", 0.82, 0.5),
    mast_1=(hang(26), 256, "mast"), mast_2=(hang(19), 256, "mast"), bamboo_1=((trees.bamboo_tuft, N.SIDE), 256, "bamboo_a", 0.65), bamboo_2=((lambda r: trees.bamboo_tuft(r, 14), N.SIDE), 256, "bamboo_a", 0.6),
    santan_1=((flowered(N.sprig(0.27, (0.05, 0.085), SAN, 0.42, stems=5, nodes=5, per=(7, 11), fresh=0.12)[0], 5), N.SIDE), 256, "bush_santan_a", 0.9, 0.7), santan_2=((flowered(N.sprig(0.27, (0.05, 0.085), SAN, 0.42, stems=5, nodes=5, per=(7, 11), fresh=0.2)[0], 2), N.SIDE), 256, "bush_santan_a", 0.8, 0.7),
    willow_1=(N.sprig(0.42, (0.10, 0.16), WIL, 0.15, "long", stems=5, nodes=6, per=(9, 14), sag=1.4, wide=0.5, shape="lance"), 256, "bush_willow_a"), willow_2=(N.sprig(0.42, (0.10, 0.15), WIL, 0.16, "long", stems=4, nodes=5, per=(8, 12), sag=2.0, wide=0.6, shape="lance", fresh=0.5), 256, "bush_willow_a"), lance_1=(N.sprig(0.36, (0.09, 0.14), LAN, 0.19, "long", stems=5, nodes=6, per=(9, 14), sag=0.7, shape="lance", fresh=0.3), 256, "bush_lance_a"),
    weed_1=(undergrowth(9, 26), 256, "weeds_a"), weed_2=(undergrowth(6, 42), 256, "weeds_b"), weed_3=(undergrowth(2, 70, 0.48, 0.20), 256, "weeds_b"),
    dark_1=(N.sprig(0.40, (0.14, 0.22), DARK, 0.44, "broad", stems=4, nodes=4, per=(5, 8), fresh=0.12, sag=0.8, wide=0.55, shape="ovate"), 256, "shrub_dark_a"), dark_2=(N.sprig(0.38, (0.13, 0.20), DARK, 0.44, "broad", stems=5, nodes=3, per=(6, 9), fresh=0.25, sag=0.6, wide=0.6, shape="ovate"), 256, "shrub_dark_a"),
    bright_1=(N.sprig(0.28, (0.055, 0.09), BRIGHT, 0.42, stems=5, nodes=5, per=(7, 11), fresh=0.4), 256, "shrub_bright_a", 0.85), lime_1=(N.sprig(0.28, (0.055, 0.09), LIME, 0.42, stems=5, nodes=5, per=(7, 11), fresh=0.45), 256, "shrub_lime_a", 0.85), airy_1=(N.bunch("airy_bough", 4, 0.30), 256, "airy_a"),
    comb_1=(comb("#4a6f33"), 256, "coconut"), comb_2=(comb("#6f9740", 0.070), 256, "clump", 0.85), comb_dry=(comb("#9a8050", 0.055, 1.0), 256, "coconut_dry", 0.75),
)


# ------------------------------------------------------------------ palms
BASE = {"comb_1": "coconut", "comb_2": "clump", "comb_dry": "coconut_dry"}
# leaflets are `pitch` metres apart in each of their rows, `m` of them share a piece; dry leaves that still hang on: how many, how low, how long
PALM = {"palm_royal": dict(pitch=0.088, m=5, dry=(1, -1.05, 0.8), body="comb_1"), "palm_royal_tall": dict(pitch=0.092, m=5, dry=(1, -1.1, 0.75), body="comb_1"), "palm_foxtail": dict(pitch=0.068, m=5, dry=(1, -0.7, 0.85), body="comb_1"), "palm_foxtail_low": dict(pitch=0.075, m=6, dry=(1, -0.5, 0.8), body="comb_1"),
        "palm_coconut": dict(pitch=0.072, m=6, dry=(0, 0, 0), body="comb_1"), "palm_triangle": dict(pitch=0.056, m=6, dry=(2, 0.15, 0.7), body="comb_2"), "palm_triangle_tall": dict(pitch=0.056, m=6, dry=(3, 0.05, 0.75), body="comb_2"), "palm_clump": dict(pitch=0.062, m=5, dry=(3, -0.2, 0.8), body="comb_2"), "palm_fan": dict(pitch=0, m=1, dry=(5, -1.0, 0.75), body=None)}


class Fronds:
    """Stands in for trees.frond, .fan_leaf, .ringed and the sleeve tubes while a palm grows."""

    def __init__(self, kind, seed):
        self.kind, self.o, self.rng = kind, PALM[kind], np.random.default_rng(seed); self.rows = {k: [] for k in BASE}; self.sheet = B.cards()

    def frond(self, G, rng, base, az, elev, L, bend, n=80, foot=0.14, ll=0.75, lw=0.036, ranks=((0.6,), (-0.4,)), fan=(1.25, 0.55), sag=0.7, col="#3d5f2a", rib="#7d9550", thick=0.022, twist=0.0, stiff=0.35, rows="strap", prof=(0.55, 0.32, 0.30), dead=0.0, side=0.0, cell="blade", power=1.6):
        r = self.rng; o = self.o; k = 15; t = np.linspace(0, 1, k); e = elev - bend * t**power; a = az + side * t**2; d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1); pts = base + np.vstack([np.zeros(3), np.cumsum((d[1:] + d[:-1]) / 2 * L / (k - 1), 0)])
        S0 = np.stack([-np.sin(a), np.cos(a), 0 * a], 1); U0 = np.cross(d, S0); U0 *= np.sign(U0[:, 2:3] + 1e-6); roll = twist * t; S = S0 * np.cos(roll)[:, None] + U0 * np.sin(roll)[:, None]; U = U0 * np.cos(roll)[:, None] - S0 * np.sin(roll)[:, None]
        q = np.linspace(0, 1, 6) ** 1.15; G.tube("stalk", np.stack([np.interp(q, t, pts[:, i]) for i in range(3)], 1), thick * np.interp(q, [0, 0.12, 1], [1.5, 0.9, 0.12]), 5, lin(rib) * r.uniform(0.8, 1.05))
        c = np.asarray(lin(col) if isinstance(col, str) else col, float); brown = c[0] > c[1] * 1.15 or dead > 0.2; body = "comb_dry" if brown else o["body"]; ratio = c / np.array(self.sheet[BASE[body]]["base"]); ratio = 0.65 * ratio + 0.35 * ratio.mean(); ratio = ratio / max(ratio.max(), 1.0) * (1 if brown else np.array([0.66, 0.80, 0.80]))
        m = o["m"]; pitch = o["pitch"] * (1.4 if brown else 1); long = L * (1 - foot); nq = max(3, int(round(long / (m * pitch) * 1.12))); at = lambda A, s: np.stack([np.interp(s, t, A[:, i]) for i in range(3)], 1); R = len(ranks)
        for i, rank in enumerate(ranks):
            for sg in (1, -1):
                q = np.clip((np.arange(nq) + 0.5 + (i + 0.5 * (sg > 0)) / R - 0.5 + r.normal(0, 0.10, nq)) / nq, 0.02, 0.985); s = foot + (0.995 - foot) * q; h = m * pitch / 2 / L; P0, P1 = at(pts, np.clip(s - h, 0, 1)), at(pts, np.clip(s + h, 0, 1)); D, SS, UU = unit(at(d, s)), unit(at(S, s)), unit(at(U, s))
                size = np.where(q < prof[1], prof[0] + (1 - prof[0]) * (q / prof[1]) ** 0.8, 1 - (1 - prof[2]) * (np.maximum(q - prof[1], 0) / (1 - prof[1])) ** 1.8); rho = np.array([rank[int(r.integers(len(rank)))] for _ in range(nq)]) + r.normal(0, 0.17, nq); al = fan[0] + (fan[1] - fan[0]) * q + r.normal(0, 0.09, nq)
                W = SS * sg * np.cos(rho)[:, None] + UU * np.sin(rho)[:, None]; A = D * np.cos(al)[:, None] + W * np.sin(al)[:, None]; l = (ll * size * r.uniform(0.86, 1.08, nq))[:, None]; sa = (sag * r.uniform(0.65, 1.35, nq) * (0.6 + 0.5 * size))[:, None]; go = r.random(nq) > (dead if brown else dead * 0.5)
                d1, d2 = unit(A - UP * sa * 0.25), unit(A - UP * sa * 0.85); Q0, Q1 = P0 + d1 * l * 0.52, P1 + d1 * l * 0.52; shut = 0.85; mid = (Q0 + Q1) / 2; T0, T1 = mid + (Q0 - mid) * shut + d2 * l * 0.48, mid + (Q1 - mid) * shut + d2 * l * 0.48
                n1 = unit(np.cross(P1 - P0, d1)); n2 = unit(np.cross(P1 - P0, d2)); f = np.sign((n1 * UU).sum(1, keepdims=True) + 1e-9); n1, n2 = n1 * f, n2 * f; soft = lambda n: unit(n * 0.72 + UP * 0.28); V = np.stack([P0, P1, Q0, Q1, T0, T1], 1); M = np.stack([soft(n1), soft(n1), soft(n1 + n2), soft(n1 + n2), soft(n2), soft(n2)], 1)
                own = np.clip(ratio * np.exp(r.normal(0, 0.13, (nq, 1)) + r.normal(0, 0.05, (nq, 1)) * [1, 0.2, -0.6]) * 0.92, 0, 1); light = np.interp(q, [0, 0.25, 1], [0.66, 0.92, 1.0])[:, None, None] * np.array([0.72, 0.72, 0.95, 0.95, 1.0, 1.0])[None, :, None]; C = own[:, None] * light; sick = (r.random(nq) < 0.015 + 0.10 * q**5) & (not brown)
                for name, keep in ((body, go & ~sick), ("comb_dry", go & sick)):
                    if keep.any(): self.rows[name].append((V[keep], M[keep], C[keep] if name == body else 0.75 * light[keep] * np.ones(3)))
        return pts

    def fan_leaf(self, G, rng, base, az, e, stalk, R, col, droop=0.6, n=44, split=0.55, width=None):
        """A round pleated leaf: a folded fan whose segments part at the rim and hang."""
        r = self.rng; out = np.array([np.cos(az), np.sin(az), 0]); t = np.linspace(0, 1, 6)[:, None]; a = e - 0.55 * t; d = out * np.cos(a) + UP * np.sin(a); P = base + np.vstack([np.zeros(3), np.cumsum((d[1:] + d[:-1]) / 2 * stalk / 5, 0)]); c = np.asarray(col, float); brown = c[0] > c[1]; G.tube("stalk", P[[0, 2, 5]], [0.016, 0.012, 0.009], 4, lin("#8a7440" if brown else "#7d9550"))
        p0, ax = P[-1], unit(d[-1] - UP * droop * 0.5); S = unit(np.cross(ax, UP)); F = np.cross(S, ax); w = 11 if brown else 15; th = np.linspace(-2.6, 2.6, 2 * w + 1); fold = np.where(np.arange(2 * w + 1) % 2, 1.0, -1.0); u0, v0, u1, v1 = self.sheet["fan"]["rect"]; mid = np.array([(u0 + u1) / 2, v0 + (v1 - v0) / 4])
        ray = ax * np.cos(th)[:, None] + S * np.sin(th)[:, None]; cup = 0.10 + 0.10 * (1 - np.abs(th) / 2.6); ring = []; length = R * (1 - 0.16 * (np.abs(th) / 2.6) ** 2)[:, None]; hang_ = droop * r.uniform(0.6, 1.5, 2 * w + 1)[:, None] * (1.6 if brown else 1); limp = np.repeat(hang_[::2], 2, 0)[: 2 * w + 1]
        for s, k in ((0.10, 0.006), (0.58, 0.022), (1.0, 0.010)): ring.append(p0 + ray * length * s + F * (cup[:, None] * s * R * 0.8 + fold[:, None] * k * R / 0.62) - UP * limp * R * 0.42 * max(s - 0.45, 0) ** 1.4 * 2.1)
        V = np.concatenate(ring); m = 2 * w + 1; uv = np.concatenate([mid + 0.114 * s * np.column_stack([np.sin(th), np.cos(th)]) for s in (0.10, 0.58, 1.0)]); T = np.array([t for j in range(2) for i in range(2 * w) for t in ((j * m + i, j * m + i + 1, (j + 1) * m + i + 1), (j * m + i, (j + 1) * m + i + 1, (j + 1) * m + i))])
        side = unit(-ax * np.sin(th)[:, None] + S * np.cos(th)[:, None]); M = np.concatenate([unit(F * 0.8 + UP * 0.35 + side * fold[:, None] * 0.0 + ray * 0.25 * s) for s in (0.1, 0.6, 1.0)]); g = np.clip(c / np.array(self.sheet["fan"]["base"]), 0, None); g = 0.5 * g + 0.5 * g.mean(); g = g / max(g.max(), 1.0) if not brown else np.array([1.0, 0.50, 0.42]); shade = np.repeat([0.65, 0.9, 1.0], m)[:, None] * np.tile(np.where(fold > 0, 1.0, 0.72), 3)[:, None]
        G.add("LEAF_palms", V, T, uv, np.clip(g * shade * r.uniform(0.85, 1.05), 0, 1), M)

    def ringed(self, G, mat, rng, top, r, lean=0.0, wave=0.0, seg=18, step=0.35, rings=0.0, pitch=0.16, col=(1, 1, 1), tile=0.8, curve=1.7):
        """The trunk of trees.ringed with the scars of fallen leaves: a dark groove and a small ledge, closer together towards the crown."""
        a, b = rng.random(2) * TAU; ph = rng.random(2) * TAU; royal = "royal" in self.kind; n = int(np.clip(top / (pitch * (2.0 if royal else 1.6)), 5, 21)); g = np.linspace(0, 1, n) ** (0.85 if royal else 0.95) + np.pad(self.rng.normal(0, 0.12 / n, n - 2), 1); near = 0.035 / top; h = np.concatenate([g, np.clip(g[1:] - near, 0, 1), np.clip(g[:-1] + near, 0, 1)]); part = np.repeat([0, 1, 2], [n, n - 1, n - 1]); k = np.argsort(h); h, part = h[k], part[k]
        x = lean * top * h**curve; w = wave * np.sin(h * 5 + b) * h; P = np.stack([x * np.cos(a) - w * np.sin(a), x * np.sin(a) + w * np.cos(a), h * top], 1); R = np.interp(h, [q[0] for q in r], [q[1] for q in r]); groove = part == 0; R = R * np.where(groove, 0.985 if royal else 0.96, np.where(part == 1, 1.0, 1.02 if royal else 1.05))
        z = h[:, None]; tint = np.where(groove, 0.62 if royal else 0.45, 1.0)[:, None] * np.array(col) * (np.array([0.97, 1.0, 1.0]) * (1 - 0.16 * np.clip(0.10 - z, 0, 1) / 0.10) if royal else np.array([0.90, 0.88, 0.84])); tint = tint * (1 - np.clip((z - 0.86) / 0.14, 0, 1) * np.array([0.25, 0.10, 0.35])); tint = np.clip(tint * np.exp(self.rng.normal(0, 0.05, (len(h), 1))), 0, 1)
        pipe(G, mat, P, R, 8, tint, tile, lambda th, i: 1 + 0.02 * np.cos(2 * th + ph[0]) + 0.05 * math.exp(-h[i] * 18) * np.cos(5 * th + ph[1])); return P[-1], unit(P[-1] - P[-2])


def pipe(G, mat, P, R, seg, col, tile=0.8, bump=None, streak=None):
    """A tube with one colour for each ring of points. `streak` darkens it along lines."""
    P = np.asarray(P, float); d = unit(np.gradient(P, axis=0)); s = unit(np.cross(d[0], [0.31, 0.95, 0.05])); th = np.arange(seg + 1) / seg * TAU; V, M, C = [], [], []; run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for i in range(len(P)):
        s = unit(s - d[i] * (s @ d[i])); b = np.cross(d[i], s); o = s * np.cos(th)[:, None] + b * np.sin(th)[:, None]; V.append(P[i] + o * (R[i] * (bump(th[:], i) if bump else 1) * np.ones(seg + 1))[:, None]); M.append(o); C.append(np.broadcast_to(col[i], (seg + 1, 3)) * (streak(th, i)[:, None] if streak else 1))
    k = max(1, round(TAU * float(np.max(R)) / tile)); i = (np.arange(len(P) - 1)[:, None] * (seg + 1) + np.arange(seg)[None]).ravel(); j = i + seg + 1; G.add(mat, np.concatenate(V), np.concatenate([np.stack([i, i + 1, j + 1], 1), np.stack([i, j + 1, j], 1)]), np.stack([np.tile(np.arange(seg + 1) / seg * k, len(P)), np.repeat(run / tile, seg + 1)], 1), np.concatenate(C), np.concatenate(M))


class Sleeved(Geo):
    """The crownshaft, which trees.py draws as a plain tube, gets the lines of its wrapped sheaths."""

    def tube(self, mat, pts, r, seg=6, col=(1, 1, 1), **o):
        if mat != "stalk" or seg not in (12, 16): return super().tube(mat, pts, r, seg, col, **o)
        z = np.linspace(0, 1, 12); P = np.stack([np.interp(z, np.linspace(0, 1, len(pts)), np.asarray(pts)[:, i]) for i in range(3)], 1); R = np.interp(z, np.linspace(0, 1, len(pts)), np.asarray(r, float)); R = R * np.interp(z, [0, 0.03, 0.10, 0.35, 1], [1.10, 1.14, 1.10, 1.02, 1.0]); green = np.asarray(col)[len(np.asarray(col)) // 2] if np.ndim(col) == 2 else np.asarray(col)
        C = green * np.interp(z, [0, 0.02, 0.10, 0.5, 1], [0.35, 0.80, 0.95, 1.0, 0.92])[:, None] * np.stack([np.interp(z, [0, 0.25, 1], [1.18, 1.0, 1.0]), np.ones(12), np.interp(z, [0, 0.25, 1], [0.8, 0.9, 1.0])], 1)
        pipe(self, "stalk", P, R, 10, C, 0.8, None, lambda th, i: 1 - 0.30 * np.exp(-((((th - 1.1 - 2.6 * z[i]) % TAU) - math.pi) / 0.36) ** 2) - 0.10 * np.cos(3 * th + z[i] * 2) ** 2)


def grown(kind, i, own=None):
    """The palm of trees.py with extra dry leaves. With `own`, its leaves and trunk are drawn by that; without, as pictures on strips for far away."""
    fn, opt, _ = B.KINDS[kind]; rng = np.random.default_rng([sum(map(ord, kind)), i]); S = B.cards(); n = kind.split("_")[1]; u0, v0, u1, v1 = S["fan"]["rect"]
    trees.PIC = dict(frond=S[n if n != "fan" else "royal"]["rect"], base=np.array(S[n]["base"]), fan=(u0, v0, u1, (v0 + v1) / 2)) | (dict(dry=S["coconut_dry"]["rect"]))
    kept = trees.frond, trees.fan_leaf, trees.ringed, trees.Geo
    try:
        if own: trees.frond, trees.fan_leaf, trees.ringed, trees.Geo = own.frond, own.fan_leaf, own.ringed, Sleeved
        G = fn(rng, **opt[i]); r = np.random.default_rng(i + 71); some, low, share = PALM[kind]["dry"]; o = opt[i]; q = [p for p in G.p if p in ("bark_palm",)]; top = G.p["bark_palm"][0][0][-1] if q else UP * o.get("H", 1.8) * 0.6
        if n in ("royal", "foxtail"): top = G.p["bark_palm"][0][0]; k = top[:, 2] > top[:, 2].max() - 0.02; top = top[k].mean(0) + UP * 0.12
        elif n == "fan": top = G.p["bark_palm"][0][0]; k = top[:, 2] > top[:, 2].max() - 0.05; top = top[k].mean(0) - UP * 0.15
        elif n == "triangle": top = UP * o.get("H", 0.9) * 0.55
        for j in range(some):
            a = r.random() * TAU; b = top + np.array([math.cos(a), math.sin(a), 0]) * 0.10
            if n == "fan": trees.fan_leaf(G, r, b, a, low + r.normal(0, 0.15), 0.85, 0.55, lin("#93804e"), droop=1.5); continue
            L = o.get("L", {"royal": 3.3, "foxtail": 2.25, "triangle": 2.7, "clump": 1.7}[n]) * share * r.uniform(0.85, 1.1); trees.frond(G, r, b, a, low + r.normal(0, 0.12), L, 0.6, n=60, foot=0.16, ll={"royal": 0.6, "foxtail": 0.42, "triangle": 0.40, "clump": 0.36}[n], lw=0.034, ranks=((0.5,), (-0.2,)), sag=2.2, col="#8c7248", rib="#93764a", thick=0.026 if n != "clump" else 0.012, dead=0.35, prof=(0.5, 0.35, 0.35))
    finally: trees.frond, trees.fan_leaf, trees.ringed, trees.Geo = kept
    if own:
        for name, rows in own.rows.items():
            if not rows: continue
            V, M, C = (np.concatenate(x) for x in zip(*rows)); k = N._order(V.mean(1)); V, M, C = V[k], M[k], C[k]; n = len(V); r = own.rng; m = own.o["m"]; rect = N.BOOK[name]["rect"]; a = r.integers(0, COMB - m + 1, n) / COMB; b = a + m / COMB; flip = r.random(n) < 0.5; a, b = np.where(flip, b, a), np.where(flip, a, b)
            uv = np.stack([np.stack([np.where(j % 2, b, a), np.full(n, (0.0, 0.52, 1.0)[j // 2])], 1) for j in range(6)], 1); uv = np.stack([rect[0] + uv[..., 0] * (rect[2] - rect[0]), rect[1] + uv[..., 1] * (rect[3] - rect[1])], 2); T = np.array([(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4)]); G.add(MAT, V.reshape(-1, 3), (np.arange(n)[:, None, None] * 6 + T[None]).reshape(-1, 3), uv.reshape(-1, 2), C.reshape(-1, 3), M.reshape(-1, 3))
    return G


# ------------------------------------------------------------------ trees
def tiers(rng, G, at, L, rise, top, side, scale, per, share, shade=0.45, limbs=3, thick=0.035, level=0.60):
    """Level branches: stars of leaves on their upper side, seen from above in some pictures and from the side in others."""
    P, F, U, names, tone = [], [], [], [], []
    for k, x, y, z, yaw, tilt, s, flip in at:
        o = np.array([x, y, z]); d = np.array([math.cos(yaw), math.sin(yaw), 0]); q = np.array([-d[1], d[0], 0]); l = L * s; bow = lambda u: UP * (rise * np.sin(u * 2.6) * l - math.sin(tilt) * u * l)[:, None]; t = np.linspace(0, 0.9, 4); main = o + d * (t * l)[:, None] + bow(t); G.tube("bark_grey", main, np.linspace(0.016, 0.004, 4) * (l / 1.6) ** 0.6, 4, (0.85, 0.75, 0.68), tile=0.6)
        for j in range(limbs): u = np.array([0.25 + 0.5 * j / limbs, 0.45 + 0.5 * j / limbs, 0.62 + 0.42 * j / limbs]); w = np.array([0, 0.17, 0.32]) * (1 if (j + int(k)) % 2 else -1); G.tube("bark_grey", o + d * (u * l)[:, None] + q * (w * l)[:, None] + bow(u), np.array([0.008, 0.005, 0.002]) * (l / 1.6) ** 0.6, 3, (0.85, 0.75, 0.68), tile=0.6)
        n = max(4, int(per * l * l)); u = np.sqrt(rng.uniform(0.05, 1, n)); w = rng.uniform(-1, 1, n) * share * (0.35 + 0.65 * np.sqrt(np.clip(1 - (u - 0.55) ** 2 / 0.35, 0, 1))) * np.maximum(u, 0.25); p = o + d * (u * l)[:, None] + q * (w * l)[:, None] + bow(u) + UP * rng.normal(0.02, thick * l, n)[:, None]; over = rng.random(n) < level; turn = rng.random(n) * TAU; r = np.stack([np.cos(turn), np.sin(turn), 0 * turn], 1)
        P.append(p); F.append(np.where(over[:, None], unit(UP + rng.normal(0, 0.28 if level < 0.8 else 0.16, (n, 3))), unit(r + UP * 0.25))); U.append(np.where(over[:, None], r, unit(UP + rng.normal(0, 0.15, (n, 3))))); names += [top[int(rng.integers(len(top)))] if v else side[int(rng.integers(len(side)))] for v in over]; tone.append((1 - shade * np.clip(1 - u * 1.25, 0, 1)) * rng.normal(1, 0.07))
    P, F, U, tone = (np.concatenate(v) for v in (P, F, U, tone)); w = np.array([N.BOOK[n]["w"] for n in names]) * scale * rng.uniform(0.82, 1.15, len(P)); lo, hi = P[:, 2].min(), P[:, 2].max(); N.quads(G, P, F, U, w, names, N.hues(rng, len(P), 0.5) * tone[:, None] * 0.9, lambda V: 0.78 + 0.22 * np.clip((V[:, 2] - lo) / (hi - lo), 0, 1), np.array([0, 0, lo - 1.0]), 0.45, 0.22, rng); return G


def mast(rng, G, H, R, cards):
    """Mast tree: a spire of hanging twigs, dark inside, with an uneven outline."""
    prof = lambda t: np.interp(t, [0.0, 0.10, 0.25, 0.6, 0.85, 1.0], [0.50, 0.78, 0.92, 0.80, 0.44, 0.04]); h = np.array([0.12, 0.2, 0.35, 0.6, 0.85, 0.95]); G.tube("core", np.stack([0 * h, 0 * h, h * H], 1), np.maximum(R * 0.50 * prof(h) * [0.4, 1, 1, 1, 1, 0.5], 0.01), 9, lin("#17240e"), cap=True)
    t = (np.arange(cards) + rng.random(cards)) / cards; z = (0.09 + 0.90 * t**1.08) * H; a = np.arange(cards) * 2.39996 + rng.normal(0, 0.4, cards); ph = rng.random(3) * TAU; deep = rng.random(cards) < 0.35; q = R * prof(z / H) * (1 + 0.12 * np.sin(2 * a + ph[0] + z * 1.7) + 0.10 * np.sin(z * 5 + ph[1]) + 0.08 * np.sin(z * 9 + 3 * a + ph[2])) * np.where(deep, rng.uniform(0.55, 0.75, cards), rng.uniform(0.80, 1.06, cards)); o = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    names = [("mast_1", "mast_2", "mast_2")[int(v)] for v in rng.integers(0, 3, cards)]; w = N.BOOK["mast_1"]["w"] * np.interp(z / H, [0, 0.8, 1], [1.05, 0.9, 0.55]) * rng.uniform(0.85, 1.2, cards); own = N.hues(rng, cards, 0.6) * np.where(deep, 0.42, 0.95)[:, None] * rng.normal(1, 0.10, (cards, 1))
    N.quads(G, o * q[:, None] * 0.92 + UP * (z - w * 0.2)[:, None], unit(o + UP * 0.10 + rng.normal(0, 0.38, (cards, 3))), UP + o * 0.18 + rng.normal(0, 0.12, (cards, 3)), w, names, own, lambda V: 0.80 + 0.20 * np.clip(V[:, 2] / H, 0, 1), None, 0.6, 0.20, rng, axis=True); return G


def bamboo(rng, H, G0):
    """The canes of the light version with joints, and small hanging sprays all along them."""
    G = Geo(); V = G0.p["stalk"][0]; q = [np.concatenate(G0.p["leaf_matt"][0])]
    for v in V:          # the rings of a cane as trees.py lays them, four points each
        c = v.reshape(-1, 4, 3)[:, :3].mean(1); r = np.linalg.norm(v.reshape(-1, 4, 3)[:, 0] - c, axis=1); z = np.linspace(0, 1, 19); k = np.linspace(0, 1, len(c)); P = np.stack([np.interp(z, k, c[:, i]) for i in range(3)], 1); R = np.interp(z, k, r); joint = np.arange(19) % 2 == 0; col = lin("#8a9a45") * rng.uniform(0.7, 1.05) * (np.array([1.2, 1.0, 0.8]) if rng.random() < 0.3 else 1); pipe(G, "stalk", P, R * np.where(joint, 1.13, 1.0), 5, np.where(joint, 0.55, 1.0)[:, None] * np.clip(col, 0, 1))
    P = q[0].reshape(-1, 4, 3).mean(1); P = P[N.spread(P, 520, 0.5)]; n = len(P); F = unit(P * [1, 1, 0] + rng.normal(0, 0.6, P.shape) * [1, 1, 0.3]); names = [("bamboo_1", "bamboo_2")[int(v)] for v in rng.integers(0, 2, n)]; w = N.BOOK["bamboo_1"]["w"] * rng.uniform(0.75, 1.15, n)
    deep = np.clip(1.3 - np.linalg.norm(P[:, :2], axis=1) / 0.9, 0, 1); N.quads(G, P, F, UP + rng.normal(0, 0.25, (n, 3)), w, names, N.hues(rng, n, 0.6) * (0.95 - 0.42 * deep)[:, None], lambda V: 0.75 + 0.25 * np.clip(V[:, 2] / H, 0, 1), np.array([0, 0, 2.0]), 0.6, 0.22, rng); return G


# ------------------------------------------------------------------ single leaves
def blades(G, mat, P, A, F, L, W, cell, C, shape, curl, fold, sag):
    """Leaves with their full outline and bend, and with normals of their own that lean upwards."""
    T = Geo(); trees.LIGHT = False
    try: T.leaves(mat, P, A, F, L, W, cell, C, shape, curl, fold, sag)
    finally: trees.LIGHT = True
    v, f, u, c = T.merged()[mat]; n = np.zeros_like(v); face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3): np.add.at(n, f[:, k], face)
    n = unit(n + 1e-12); n = n * np.sign(n[:, 2:3] + 1e-6); G.add(mat, v, f, u, c, unit(n * 0.75 + UP * 0.25))


def croton(kind, i, fine):
    """Every leaf bends and folds. The young ones on top are green and yellow, the older ones below turn orange, red and nearly black."""
    fn, opt, _ = B.KINDS[kind]; shot = []; plain = Geo.leaves; Geo.leaves = lambda self, *a, **o: shot.append(a)
    try: G = fn(np.random.default_rng([sum(map(ord, kind)), i]), **opt[i])
    finally: Geo.leaves = plain
    rng = np.random.default_rng(i + 5); mat, P, A, F, L, W, _, C, _, curl, fold, sag = shot[0]; n = len(P); h = (P[:, 2] - P[:, 2].min()) / np.ptp(P[:, 2]); old = np.clip(1.0 - h * 1.15 + rng.normal(0, 0.30, n), 0, 1); g, y, r2, o, r = trees.CELL["croton"][0], trees.CELL["croton"][1], trees.CELL["croton"][2], trees.CELL["croton"][3], trees.CELL["croton"][4]
    cell = np.select([old > 0.72, old > 0.50, old > 0.30], [np.where(rng.random(n) < 0.7, r, r2), np.where(rng.random(n) < 0.5, r2, o), np.where(rng.random(n) < 0.6, o, y)], np.where(rng.random(n) < 0.6, y, g)); C = jitter(rng, np.ones(3) * 0.50, n, 0.22, 0.10) * (1 - 0.40 * old[:, None]); C = np.where((old < 0.30)[:, None], C * [0.72, 0.95, 0.8], C); keep = np.ones(n, bool) if fine else np.arange(n) % 5 < 3; w = W * (1 if fine else 1.2)
    P, A, F, L, w, cell, C, curl, fold, sag = (v[keep] for v in (P, A, F, L, w, cell, C, curl, fold, sag))
    blades(G, mat, P, A, F, L * (1 if fine else 1.06), w, cell, C, "ovate" if fine else "rhomb", curl * 1.3 + 0.3, fold + 0.15, sag); return G


def ti_plant(kind, i):
    """Canes of different heights, each with a loose crown of long arching leaves, wine red with a few pink young ones."""
    o = B.KINDS[kind][1][i]; H, R = o["H"], o["R"]; rng = np.random.default_rng(i + 31); G = Geo(); T, D, S = [], [], []
    for k in range(o["stems"]):
        a = k * 2.39996 + rng.normal(0, 0.3); q = math.sqrt((k + 0.4) / o["stems"]); h = H * (1.0 if k == 0 else rng.uniform(0.42, 0.92)); b = np.array([np.cos(a), np.sin(a), 0]); z = np.linspace(0, 1, 5)[:, None]; c = b * R * q * (0.35 + 0.75 * z**1.3) + UP * (h - 0.24) * z; G.tube("bark_grey", c, np.linspace(0.016, 0.010, 5), 5, (0.75, 0.62, 0.5), tile=0.3)
        for t, m in ((1.0, 17), (0.80, 8), (0.60, 4)): T.append(np.array([np.interp(t, z[:, 0], c[:, j]) for j in range(3)])); D.append(unit(b * 0.25 * q + UP)); S.append(m)
    p, a, nn, age, j = rosettes(rng, np.array(T), np.array(D), np.array(S), (0.25, 1.75), 0.16); n = len(p); L = rng.uniform(0.26, 0.42, n) * (0.75 + 0.3 * np.sin(age * 2.6)); C = jitter(rng, blend("#3d2a22", "#8a3038", np.clip(rng.normal(0.5, 0.25, n) - 0.3 * age, 0, 1)), n, 0.20, 0.10); pink = (age < 0.16) & (rng.random(n) < 0.5); C[pink] = jitter(rng, lin("#b4485a"), int(pink.sum()), 0.15, 0.08)
    green = rng.random(n) < 0.12; C[green] = jitter(rng, lin("#4a4a28"), int(green.sum()), 0.2, 0.1); dry = (age > 0.92) & (rng.random(n) < 0.5); C[dry] = jitter(rng, lin("#7a5f42"), int(dry.sum()), 0.2, 0.1); blades(G, "leaf_gloss", p, a, nn, L, L * rng.uniform(0.17, 0.22, n), rng.choice(trees.CELL["long"], n), C * 0.55 * (1 - 0.35 * age[:, None]), "lance", rng.uniform(0.5, 1.2, n), rng.uniform(0.25, 0.6, n), 0.35 + 1.0 * age); return G


BUSHES = dict(shrub_dark=(("dark_1", "dark_2"), 170, 1.0, 1), shrub_bright=(("bright_1", "bright_1", "bush_1"), 170, 1.05, 1), shrub_lime=(("lime_1", "lime_1", "bright_1"), 210, 1.1, 1), bush_santan=(("santan_1", "santan_2", "bush_2"), 170, 1.0, 1), bush_willow=(("willow_1", "willow_2"), 330, 1.15, 1), bush_lance=(("lance_1",), 230, 1.05, 1))
KINDS = ["palm_royal", "palm_royal_tall", "palm_foxtail", "palm_foxtail_low", "palm_coconut", "palm_triangle", "palm_triangle_tall", "palm_clump", "palm_fan", "talisay", "talisay_big", "mantaly", "mast_tree", "mast_young", "rain_tree", "airy_tree", "bamboo", "croton", "ti_plant", *BUSHES, "weeds"]
TREES = {"rain": (2.2, 0.55, ("rain_1", "rain_1", "rain_2"), ("rain_2", "rain_1"), 1.15), "airy": (1.15, 1, ("airy_1",), ("airy_1",), 1.15)}
MOST = {"rain_tree": 2300, "airy_tree": 520}
CLOSE = ("croton",)          # these have a finer version for the nearest few


def near(kind, i, fine=False, thin=False):
    fn, opt, boughs = B.KINDS[kind]; o = opt[i]; rng = np.random.default_rng([sum(map(ord, kind)), i]); again = np.random.default_rng(i + 23); base = kind.split("_")[0]
    if kind in PALM: return grown(kind, i, Fronds(kind, i + 40))
    if base in TREES:
        r0, flat, side, top, scale = TREES[base]; trees.THIN = 0.10
        try: G, at = fn(rng, **o)
        finally: trees.THIN = 0.16
        return N.near_tree(again, G, at, r0, flat, side, top, scale, MOST[kind])
    if base == "talisay": G, at = fn(rng, **o); return tiers(again, G, at, o.get("r0", 3.2), 0.05, ("talisay_2",), ("talisay_1",), (1.10 if kind == "talisay" else 1.35) * (1.6 if thin else 1), (2.5 if kind == "talisay" else 1.25) * (0.38 if thin else 1), 0.62, limbs=0 if thin else 1)
    if base == "mantaly": G, at = fn(rng, **o); return tiers(again, G, at, 1.4, 0.075, ("mantaly_1",), ("mantaly_2",), 0.80, 9.5, 0.50, 0.12, 1, 0.012, 0.86)
    if base == "mast": H, R = o["H"], o["R"]; G = Geo(); pos, _ = trees.stem(rng, H * 0.985, 0.02, 0.8, 0.03); G.tube("bark_grey", pos, np.linspace(o["trunk"] * 1.2, 0.008, len(pos)), 9, tile=0.5); return mast(again, G, H, R, 660 if kind == "mast_tree" else 330)
    if kind == "bamboo": return bamboo(again, 7.0, fn(rng, **o))
    if kind == "croton": return croton(kind, i, fine)
    if kind == "ti_plant": return ti_plant(kind, i)
    if kind == "weeds": return N.near_bush(again, o.get("H", 0.65), o.get("R", 1.0), ("weed_1", "weed_2", "weed_3"), 128, 1.0, flat=True)
    names, cards, scale, light = BUSHES[kind]; return N.near_bush(again, o.get("H", 1.1), o.get("R", 0.6), names, cards, scale, light=light)


def far(kind, i):
    if kind not in PALM: return near(kind, i, thin=True)
    G = grown(kind, i)
    if kind != "palm_fan":          # the pictures of whole leaves are yellower than the leaflets
        for c in G.p["LEAF_palms"][3]: c *= np.array([0.80, 0.92, 1.0, 1], np.float32)
    return G


if __name__ == "__main__" and sys.argv[1:2] == ["photographs"]:
    import near_more
    N.photographs(near_more.SPRAYS, SHEET)

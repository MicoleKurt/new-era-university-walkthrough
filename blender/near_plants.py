"""Plants as they look from a few steps away: small sprays of leaves in place of the metre-wide pictures and smooth skins that serve at a distance.

    python blender/near_plants.py photographs          # only after a change of SPRAYS: takes the pictures again, into blender/cards/sprays.webp
    python blender/near_plants.py && node blender/graft_plants.mjs      # after campus.py: puts the new plants into public/models/props.glb

Every tree keeps its trunk, limbs and bunches, every shrub its shape and size, so nothing in campus.json changes. The plants that
b_plants.py makes stay in the file as the version for more than 48 metres, see src/world/props.ts.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

import b_plants as B
import trees
from trees import TAU, UP, Geo, blend, jitter, lin, rosettes, unit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders", "tmp", "near_plants")
CARDS = os.path.join(ROOT, "blender", "cards")
SIZE = 2048
MAT = "LEAF_sprays"
# the sheets of photographs: width and height in pixels. "sprays_b" holds the plants of near_more.py
SHEET = {"sprays": (2048, 2048), "sprays_b": (2048, 1024)}
SIDE, TOP = (0, -1, 0.15), (0, -0.12, 1)


# ------------------------------------------------------------------ what is photographed
# round outlines: a leaf fills a tenth of its picture here
T7 = (0, 0.07, 0.20, 0.40, 0.62, 0.82, 0.94, 1)
SMOOTH = {"lance": (T7, (0, 0.42, 0.80, 1.0, 0.92, 0.60, 0.27, 0)), "rhomb": (T7, (0, 0.55, 0.88, 1.0, 0.92, 0.64, 0.33, 0)), "ovate": (T7, (0, 0.62, 0.95, 1.0, 0.80, 0.46, 0.19, 0))}


def stalked(self, mat, rng, P, A, N, L, *more, **o):
    """Compound leaves with the stalk that carries their leaflets."""
    PLAIN(self, mat, rng, P, A, N, L, *more, **o); sag = more[8] if len(more) > 8 else 0.5
    for p, a, l in zip(P, unit(A), np.broadcast_to(L, len(P))): self.tube("stalk", np.array([p + (a - UP * sag * 0.5 * t) * t * l for t in (0, 0.5, 1)]), [0.0022, 0.0018, 0.0010], 4, lin("#6f7a3c"))


PLAIN = Geo.feathers


def bunch(kind, i, r, **o):
    """The end of a bough: a few twigs with all their leaves."""
    def make(rng): trees.MINI = r; G = getattr(trees, kind)(rng, i, **o); trees.MINI = None; return G
    e = trees.RISE[i // 3]; return make, (0.25 * math.cos(e), -math.cos(e), math.sin(e) * 0.6 + 0.12)


def _young(rng, P, deep, few, r, t):
    """How red each leaf is. With `few`, only the leaves of some shoots are, those that have come out since the last cut."""
    if few: at = P[rng.choice(len(P), few)]; d = cKDTree(at).query(P + rng.normal(0, 0.012, P.shape))[0]; t = np.where(d < 0.028, 1.0, 0) * rng.uniform(0.5, 1.0, len(P)) * (deep < 0.035)
    return np.clip(t, 0, 1)[:, None]


def patch(r, per, leaf, col, lw=0.5, cell="gloss", fresh=0.25, tips=None, young=0, mat="leaf_gloss"):
    """A piece of the skin of a clipped shrub, seen from outside. Its rim is ragged, so that many of them make one surface."""
    def make(rng):
        G = Geo(); n = int(per * math.pi * r * r); q = r * np.sqrt(rng.random(n)); a = rng.random(n) * TAU; ph = rng.random(3) * TAU
        rim = r * (0.80 + 0.12 * np.sin(3 * a + ph[0]) + 0.09 * np.sin(5 * a + ph[1]) + 0.07 * np.sin(8 * a + ph[2])); k = q < rim * rng.uniform(0.75, 1.08, n); q, a = q[k], a[k]; n = len(q); o = np.stack([np.cos(a), np.sin(a), 0 * a], 1); deep = rng.random(n) ** 1.3 * 0.07
        P = o * q[:, None] + UP * (0.05 * np.cos(q / r * 1.4) - deep + rng.normal(0, 0.006, n))[:, None]; f = np.clip(rng.normal(fresh, 0.22, n) - deep * 5, 0, 1); C = blend(*col, f)
        if tips: t = _young(rng, P, deep, young, r, rng.normal(0.55, 0.3, n) - deep * 6) * tips[1]; C = C * (1 - t) + lin(tips[0]) * t
        C = jitter(rng, C, n, 0.20, 0.10); old = rng.random(n) < 0.022; C[old] = jitter(rng, lin("#8c7a3a"), int(old.sum()), 0.25, 0.1); L = rng.uniform(*leaf, n)
        A = unit(rng.normal(0, 1, (n, 3)) * [1, 1, 0.5] + o * (0.7 * q / r)[:, None] + UP * 0.25); G.leaves(mat, P, A, unit(UP * 1.0 + rng.normal(0, 0.42, (n, 3))), L, L * lw * rng.uniform(0.85, 1.15, n), rng.choice(trees.CELL[cell], n), C, "ovate", rng.uniform(0.3, 0.9, n), rng.uniform(0.2, 0.5, n), 0.1)
        for j in range(16): b = rng.random() * TAU; e = r * rng.uniform(0.4, 0.85); G.tube("stalk", np.array([[0, 0, -0.07], [math.cos(b) * e * 0.5, math.sin(b) * e * 0.5, -0.045], [math.cos(b) * e, math.sin(b) * e, -0.02]]), [0.0028, 0.0022, 0.0012], 4, lin("#5c4a34"))
        return G
    return make, TOP


def sprig(h, leaf, col, lw=0.5, cell="gloss", fresh=0.4, stems=5, per=(6, 9), nodes=4, mat="leaf_gloss", wide=0.45, sag=0.2, shape="ovate", tips=None):
    """Twigs that stand up from a shrub, seen from the side."""
    def make(rng):
        G = Geo(); T, D = [], []
        for k in range(stems):
            x = (k - (stems - 1) / 2) / max(stems - 1, 1) * 2; e = np.array([x * wide * h * rng.uniform(0.7, 1.1), rng.normal(0, 0.12) * h, h * (1 - 0.35 * x * x) * rng.uniform(0.75, 1.0)]); z = np.linspace(0, 1, 6)[:, None]; P = e * z + np.array([0, 0, 1.0]) * (0.10 * h * np.sin(z * math.pi)) * abs(x) + rng.normal(0, 0.008 * h, (6, 3)) * z
            G.tube("stalk", P, np.linspace(0.011, 0.004, 6) * h, 5, lin("#6d6a45")); t = np.linspace(0.30, 1, nodes); T.append(np.stack([np.interp(t, z[:, 0], P[:, i]) for i in range(3)], 1)); D.append(np.repeat(unit(P[-1] - P[-3])[None], nodes, 0))
        T, D = np.concatenate(T), np.concatenate(D); p, a, nn, age, i = rosettes(rng, T, unit(D + rng.normal(0, 0.2, D.shape)), rng.integers(*per, len(T)), (0.35, 1.5), leaf[0] * 1.2); m = len(p); C = trees.aged(rng, jitter(rng, blend(*col, np.clip(rng.normal(fresh, 0.25, len(T))[i] + 0.3 * (T[i, 2] / h - 0.6), 0, 1)), m, 0.17, 0.09), i, 0.05)
        if tips: t = np.clip(rng.normal(0.6, 0.3, m) if len(tips) < 3 else (T[i, 2] / h - tips[2]) * 4 * (1.2 - age) + rng.normal(0, 0.15, m), 0, 1)[:, None] * tips[1]; C = C * (1 - t) + lin(tips[0]) * t
        L = rng.uniform(*leaf, m); G.leaves(mat, p, a, nn, L, L * lw * rng.uniform(0.85, 1.15, m), rng.choice(trees.CELL[cell], m), C, shape, rng.uniform(0.4, 1.0, m), 0.3, sag * (0.5 + age)); return G
    return make, SIDE


def OPEN(r):
    """A bough a metre wide whose twigs end in single stars of leaves with air between them. On a picture of one twig alone every leaf would be as long as an arm."""
    return (r, 7, (0.26, 0.40), 0.5)


GREEN, BROAD, GOLD, RED, PALE = ("#46682f", "#8aa544"), ("#41672a", "#8fb03c"), ("#8f9f2a", "#dcd24c"), ("#46682f", "#8aa544"), ("#7c9340", "#dfe3a4")
BUSH, WILD, COVER = ("#3c6424", "#86a83a"), ("#4a6e2c", "#8fa84a"), ("#3f6a28", "#86a83c")
# name -> (what and from where, pixels, the older picture whose average colour it takes; how bright against that one, and how much of the colour of the leaves themselves stays)
SPRAYS = dict(
    mango_1=(bunch("mango_bough", 4, OPEN(0.56)), 512, "mango_a"), mango_2=(bunch("mango_bough", 5, OPEN(0.52)), 512, "mango_b"), mango_3=(bunch("mango_bough", 1, OPEN(0.56)), 512, "mango_t"), mango_4=(bunch("mango_bough", 7, OPEN(0.50)), 512, "mango_b"),
    narra_1=(bunch("narra_bough", 4, OPEN(0.56)), 512, "narra_a"), narra_2=(bunch("narra_bough", 1, OPEN(0.56)), 512, "narra_t"), mahogany_1=(bunch("mahogany_bough", 4, OPEN(0.54)), 512, "mahogany_a"), mahogany_2=(bunch("mahogany_bough", 1, OPEN(0.54)), 512, "mahogany_t"),
    small_1=(bunch("small_bough", 4, OPEN(0.33), leaf=(0.055, 0.085)), 512, "small_a"), small_2=(bunch("small_bough", 1, OPEN(0.33), leaf=(0.055, 0.085)), 512, "small_t"),
    skin_green_1=(patch(0.185, 7000, (0.022, 0.036), GREEN), 256, "sprig_green"), skin_green_2=(patch(0.185, 6000, (0.024, 0.038), GREEN, fresh=0.35), 256, "sprig_green"),
    skin_broad_1=(patch(0.17, 3400, (0.036, 0.056), BROAD, fresh=0.28), 256, "sprig_broad"), skin_broad_2=(patch(0.17, 3000, (0.038, 0.058), BROAD, fresh=0.38), 256, "sprig_broad"),
    skin_gold_1=(patch(0.14, 5000, (0.028, 0.045), GOLD, mat="leaf_matt"), 256, "sprig_gold"), skin_red_1=(patch(0.14, 5600, (0.028, 0.044), RED, 0.40, fresh=0.12, tips=("#a8452e", 0.9), young=26), 256, "sprig_green", 1.15, 1), skin_pale_1=(patch(0.15, 4200, (0.030, 0.046), PALE, cell="small", fresh=0.35, mat="leaf_matt"), 256, "sprig_pale", 0.52, 0.4),
    twig_green=(sprig(0.17, (0.022, 0.036), GREEN, stems=6, nodes=6), 256, "sprig_green"), twig_broad=(sprig(0.24, (0.038, 0.058), BROAD, stems=5, nodes=5), 256, "sprig_broad"), twig_gold=(sprig(0.19, (0.028, 0.045), GOLD, stems=5, nodes=5, mat="leaf_matt"), 256, "sprig_gold"),
    twig_red=(sprig(0.19, (0.030, 0.046), RED, 0.36, stems=5, nodes=5, fresh=0.15, tips=("#b04a30", 0.92, 0.62)), 256, "sprig_green", 1.3, 1), twig_pale=(sprig(0.20, (0.030, 0.046), PALE, cell="small", stems=5, nodes=5, fresh=0.35, mat="leaf_matt"), 256, "sprig_pale", 0.52, 0.4),
    bush_1=(sprig(0.27, (0.050, 0.085), BUSH, 0.42, stems=5, nodes=4, per=(7, 11), fresh=0.24), 256, "bush_green_a"), bush_2=(sprig(0.27, (0.050, 0.080), BUSH, 0.42, stems=4, nodes=5, per=(7, 11), fresh=0.35, wide=0.55), 256, "bush_green_b"), bush_3=(patch(0.18, 1500, (0.050, 0.085), BUSH, 0.42, fresh=0.25), 256, "bush_green_a"),
    wild_1=(sprig(0.38, (0.070, 0.125), WILD, 0.42, stems=4, nodes=5, per=(6, 10), mat="leaf_matt", sag=0.4, wide=0.5), 256, "bush_wild_a"), wild_2=(sprig(0.38, (0.09, 0.15), WILD, 0.55, "broad", stems=4, nodes=4, per=(5, 8), mat="leaf_matt", sag=0.7, wide=0.5), 256, "bush_wild_b"),
    cover_1=(sprig(0.24, (0.045, 0.075), COVER, 0.42, stems=6, nodes=4, per=(6, 9), wide=0.6), 256, "cover_green_a"), cover_2=(patch(0.17, 1800, (0.045, 0.075), COVER, 0.42, fresh=0.25), 256, "cover_green_a"),
    cover_gold=(sprig(0.17, (0.026, 0.042), ("#8f9f2a", "#d8d04a"), stems=7, nodes=4, wide=0.6, mat="leaf_matt"), 256, "cover_gold_a"), cover_purple=(sprig(0.24, (0.048, 0.080), ("#4d2447", "#8a4a78"), 0.30, "small", stems=7, nodes=5, per=(5, 9), wide=0.6, mat="leaf_matt"), 256, "cover_purple_a"),
)


def _mean(a):
    """Average colour of the leaves in a picture, as linear light."""
    k = a[..., 3] > 0.5; return trees._lin(a[..., :3][k]).mean(0)


def photographs(sprays=None, sheet="sprays"):
    import shot
    from mathutils import Matrix, Vector
    trees.SHAPE.update(SMOOTH); Geo.feathers = stalked; sprays = sprays or SPRAYS; width, height = SHEET[sheet]; pic, text = os.path.join(CARDS, sheet + ".webp"), os.path.join(CARDS, sheet + ".json")
    old = B.cards(); sheets = {n: np.asarray(Image.open(os.path.join(trees.CACHE, f"toned_{n}.png")).convert("RGBA"), np.float32) / 255 for n in B.SHEETS}
    big = np.zeros((height, width, 4), np.float32); used = np.zeros((height // 256, width // 256), bool); book = {}; only = sys.argv[2:]
    if only and os.path.exists(pic): book = json.load(open(text)); big = np.asarray(Image.open(pic).convert("RGBA"), np.float32) / 255; big = big.copy()
    for name, ((make, view, *frame), px, like, *tone) in sprays.items():
        gain, true = (*tone, *(1, None)[len(tone):]); j = px // 256; y, x = next((y, x) for y in range(used.shape[0] + 1 - j) for x in range(used.shape[1] + 1 - j) if not used[y : y + j, x : x + j].any()); used[y : y + j, x : x + j] = True; x, y = x * 256, y * 256
        if only and name not in only: continue
        bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; rng = np.random.default_rng(sum(map(ord, name))); G = make(rng); parts = G.merged(); P = np.concatenate([q[0] for q in parts.values()])
        eye = Vector(view).normalized(); up = (Vector((0, 0, 1)) if view != TOP else Vector((0, 1, 0))); up = (up - eye * up.dot(eye)).normalized(); right = up.cross(eye); r_, u_ = P @ np.array(right), P @ np.array(up); lo, hi = np.quantile(r_, (0.004, 0.996)), np.quantile(u_, (0.004, 0.996)); W = max(hi[1] - hi[0], lo[1] - lo[0]) * 1.04
        if frame: W = 1.0; lo, hi = np.array([0, 1.0]), np.array([0, 1.0])          # leaflets drawn to fill the unit square
        c = np.array(right) * lo.mean() + np.array(up) * hi.mean()
        o = bpy.data.objects.new("o", B.mesh("o", {m: [v, f, u, (np.clip(trees._srgb(np.clip(q, 0, 1)), 0, 1) * 255 + 0.5).astype(np.uint8)] for m, (v, f, u, q) in parts.items()}, [B.card_leaf(m) if m.startswith("leaf_") else B.MATERIAL[m]() for m in parts])); S.collection.objects.link(o)
        for m in bpy.data.materials:
            for n in m.node_tree.nodes if m.node_tree else ():
                if n.type == "BSDF_PRINCIPLED": n.inputs["Specular IOR Level"].default_value = 0
        shot.engine(px, px, 32, int(os.environ.get("NEU_THREADS", 2))); C = S.cycles; C.max_bounces, C.diffuse_bounces, C.transmission_bounces, C.adaptive_threshold = 4, 3, 3, 0.05; S.render.use_persistent_data = False; S.view_settings.exposure = 0; S.render.film_transparent = True; S.render.image_settings.color_mode = "RGBA"; S.render.image_settings.color_depth = "8"
        w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
        # a soft light from above gives every leaf its own brightness
        sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sun.data.energy = 2.6; sun.data.angle = 1.0; d = (eye * 0.55 + up * 1.0 + right * -0.35).normalized(); sun.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); S.collection.objects.link(sun)
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); cam.data.type = "ORTHO"; cam.data.ortho_scale = W; cam.matrix_world = Matrix.Translation(Vector(c) + eye * 12) @ Matrix((right, up, eye)).transposed().to_4x4(); S.camera = cam
        tmp = os.path.join(OUT, f"photo.{os.getpid()}.png"); os.makedirs(OUT, exist_ok=True); S.render.filepath = tmp; bpy.ops.render.render(write_still=True); a = np.asarray(Image.open(tmp).convert("RGBA"), np.float32) / 255; os.remove(tmp)
        solid = a[..., 3] > 0.5; near = ndimage.distance_transform_edt(~solid, return_indices=True, return_distances=False); rgb = trees._lin(np.clip(a[..., :3] / np.maximum(a[..., 3:], 1e-3), 0, 1)) * 2.0**shot.STOPS; rgb = rgb[near[0], near[1]]; al = a[..., 3].copy(); al[:2] = al[-2:] = 0; al[:, :2] = al[:, -2:] = 0
        u0, v0, u1, v1 = old[like]["rect"]; q = sheets[next(n for n in B.SHEETS if like in B.SHEETS[n][2])]; q = q[int(round((1 - v1) * SIZE)) : int(round((1 - v0) * SIZE)), int(round(u0 * SIZE)) : int(round(u1 * SIZE))]
        k = _mean(q) / rgb[solid].mean(0); k = k[1] * (k / k[1]) ** ((0.35 if px > 256 else 0.6) if true is None else 1 - true) * gain; rgb = rgb * k; big[y : y + px, x : x + px] = np.dstack([trees._srgb(np.clip(rgb, 0, 1)), al])
        book[name] = dict(rect=[(x + 2) / width, 1 - (y + px - 2) / height, (x + px - 2) / width, 1 - (y + 2) / height], w=round(float(W), 3)); print("photographed", name, round(W, 2), "m, leaves fill", round(float(solid.mean()), 2), "tone", np.round(k, 2), flush=True)
    Image.fromarray((np.clip(big, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(pic, quality=92, method=6, exact=True); json.dump(book, open(text, "w"), indent=0)


if __name__ == "__main__" and sys.argv[1:2] == ["photographs"]: photographs(); sys.exit()


# ------------------------------------------------------------------ the plants
BOOK = {}


def _order(P):
    """Neighbours in the crown follow each other in the file, which makes it a good deal smaller."""
    q = ((P - P.min(0)) / max(np.ptp(P), 1e-6) * 63).astype(np.int64); return np.argsort(sum(((q[:, a] >> b) & 1) << (3 * b + a) for b in range(6) for a in range(3)), kind="stable")


def quads(G, P, N, U, w, names, own, tone, centre, soft=0.75, bend=0.16, rng=None, axis=False):
    """One picture on two triangles that meet in a fold, for every point P. N is where it faces, U upwards on it, `own` its colour, `tone` the light at a place."""
    if axis: centre = (P * [0, 0, 1] - UP * 0.3)[:, None]
    mats = np.array([BOOK[k]["mat"] for k in names])
    if len(set(mats)) > 1:
        for m in sorted(set(mats)): k = mats == m; quads(G, P[k], N[k], U[k], np.broadcast_to(np.asarray(w, float), (len(P),))[k], [names[i] for i in np.flatnonzero(k)], own[k], tone, centre[k] if np.ndim(centre) == 3 else centre, soft, bend, rng)
        return
    n = len(P); k = _order(P); P, N, U, w, names, own = P[k], N[k], U[k], np.broadcast_to(np.asarray(w, float), (n,))[k, None, None], [names[i] for i in k], own[k]; centre = centre[k] if np.ndim(centre) == 3 else centre; N = unit(N); U = unit(U - (U * N).sum(1, keepdims=True) * N); R = np.cross(U, N); a = np.array([-0.5, 0.5, 0.5, -0.5])[None, :, None]; b = np.array([-0.5, -0.5, 0.5, 0.5])[None, :, None]
    V = P[:, None] + R[:, None] * a * w + U[:, None] * b * w + N[:, None] * w * bend * np.array([-1, 1, -1, 1])[None, :, None] * 0.5; rect = np.array([BOOK[k]["rect"] for k in names])[:, None]; u = np.where(rng.random(n) < 0.5, -1, 1)[:, None] * a[0, :, 0][None] + 0.5
    UV = np.stack([rect[..., 0] + u * (rect[..., 2] - rect[..., 0]), rect[..., 1] + (b[..., 0] + 0.5) * (rect[..., 3] - rect[..., 1])], 2); out = unit(V - centre); M = unit(out * soft + N[:, None] * (1 - soft) + R[:, None] * a * 0.35 + U[:, None] * b * 0.35)
    F = (np.arange(n)[:, None, None] * 4 + np.array([(0, 1, 3), (1, 2, 3)])[None]).reshape(-1, 3); G.add(mats[0], V.reshape(-1, 3), F, UV.reshape(-1, 2), np.clip(np.repeat(tone(P)[:, None] * own, 4, 0), 0, 1), M.reshape(-1, 3))


def spread(P, most, size):
    """Which of many points to keep so that at most `most` remain, evenly spread."""
    lo, hi = 0.02 * size, 1.2 * size; Q = np.random.default_rng(5).permutation(len(P)); T = cKDTree(P)
    for _ in range(14):
        g = (lo + hi) / 2; dead = np.zeros(len(P), bool); pick = []
        for i in Q:
            if not dead[i]: pick.append(i); dead[T.query_ball_point(P[i], g)] = True
        lo, hi = (g, hi) if len(pick) > most else (lo, g)
        if most * 0.96 < len(pick) <= most: break
    return np.array(pick)[:most]


def hues(rng, n, much=0.30): return np.exp(np.clip(rng.normal(0, much, (n, 1)), -1, 1.2) * np.array([0.22, 0.07, -0.10]))


def near_tree(rng, wood, at, r0, flat, side, top, scale, most, shade=0.60):
    """The same bunches as light_crown, clothed in small sprays: loose at the rim, dark and twiggy inside."""
    at = at[at[:, 0] != 9]; C, s = at[:, 1:4], at[:, 6] * r0; fresh = at[:, 0] == 11; near = cKDTree(C).query(C, 3)[0][:, 2]; k = near < 1.35 * s + 0.6 * s.mean(); C, s, fresh = C[k], s[k], fresh[k]; fl = np.array([1, 1, flat])
    mid = np.array([C[:, 0].mean(), C[:, 1].mean(), C[:, 2].min() * 0.6 + C[:, 2].mean() * 0.4]); w = BOOK[side[0]]["w"] * scale; P, N, K = trees.hull(rng, C, s * 0.96, fl, 7.0 / w**2, 0.16, 0.55, 0.42); # air between the boughs: where a slow wave runs low, a hole goes through the leaves
    wave = np.sin(P @ (rng.normal(0, 1, (4, 3)) * 2.1 / s.mean()).T + rng.random(4) * 6).sum(1) / 4; k = wave > -0.34 + 0.12 * rng.normal(0, 1, len(P)); P, N, K = P[k], N[k], K[k]
    # large pictures of whole twigs sit a little inside, half as large ones with young leaves stand out at the rim and make its outline
    k = spread(P, int(most * 0.44), w); j = spread(P, most - len(k), w * 0.66); z = np.append(np.full(len(k), 1.06 * w), np.full(len(j), 0.64 * w)); P = np.vstack([P[k] - N[k] * 0.20 * w, P[j] + N[j] * (rng.uniform(-0.05, 0.42, len(j)) * w)[:, None]]); N, K = np.vstack([N[k], N[j]]), np.append(K[k], K[j])
    # a few leaves off by themselves would seem to float
    q = cKDTree(P).query(P, 6)[0][:, 5] < 1.15 * w; P, N, K, z = P[q], N[q], K[q], z[q]; n = len(P)
    P = P + rng.normal(0, 0.14 * w, P.shape); F = unit(N + rng.normal(0, 0.80, (n, 3))); over = F[:, 2] > 0.70; up = np.where(over[:, None], unit(rng.normal(0, 1, (n, 3)) * [1, 1, 0.01]), unit(UP + N * [0.5, 0.5, 0] + rng.normal(0, 0.46, (n, 3)))); names = [(top if o else side)[int(rng.integers(len(top if o else side)))] for o in over]
    low, high = C[:, 2].min() - 0.5, max(np.ptp(C[:, 2]) + 0.5, 0.5); own = 0.82 * np.exp(np.clip(rng.normal(-0.1, 0.38, len(C))[K] + rng.normal(0, 0.35, n) + 0.9 * fresh[K], -1.2, 1.4)[:, None] * np.array([0.22, 0.07, -0.10])) * rng.normal(1, 0.08, (n, 1)).clip(0.8, 1.2)

    def tone(V):
        deep = np.zeros(len(V))
        for c, r in zip(C, s): deep = np.maximum(deep, 1 - np.linalg.norm((V - c) / fl, axis=1) / r)
        return (1 - shade * np.clip(deep * 1.7, 0, 1)) * (0.62 + 0.38 * np.clip((V[:, 2] - low) / high, 0, 1))
    quads(wood, P, F, up, z * rng.uniform(0.80, 1.22, n), names, own, tone, mid, 0.62, 0.24, rng); return wood


def bumps(rng, size, ring, own=None):
    """How far the shears have missed the ideal shape at a place. `ring`: neighbouring metres of a hedge fit together. `own`: and are different in between."""
    if own is not None: ends, mid = bumps(rng, size, True), bumps(own, size, False); return lambda P: (lambda k: ends(P) * (1 - k) + mid(P) * k * 1.3)(np.clip((0.5 - np.abs(P[:, 0])) / 0.25, 0, 1))
    w = rng.normal(0, 1, (5, 3)) * (3.6 / max(size[0], 0.4)); ph = rng.random(5) * TAU
    if ring: w[:, 0] = np.round(w[:, 0] / TAU) * TAU
    return lambda P: np.sin(P @ w.T + ph).sum(1) / 5


def near_skin(rng, kind, size, tag, cards, few=None, twigs=0.16, lift=0.0, stems=0, other=0):
    """Clipped shrub: ragged pieces of its skin at different depths over a dark inside, and twigs that have grown out since the last cut."""
    grow = math.sqrt(cards / few) * 0.86 if few else 1; cards = few or cards; G = Geo(); X = np.array(size, float); hedge = kind == "hedge"; skins = [k for k in BOOK if k.startswith(f"skin_{tag}")]; w = BOOK[skins[0]]["w"]; wave = bumps(rng, size, hedge, np.random.default_rng(other + 90) if other else None); rng = np.random.default_rng(other + 60) if other else rng; s_ = min(X[0], X[-1]) if not hedge else X[0] / 2; inner = 1 - min(0.13 / s_, 0.36)
    dot = np.array(BOOK[skins[0]]["solid"]); dark = np.array([0.15, 0.135, 0.11]) if tag != "pale" else np.array([0.16, 0.16, 0.13])
    # the inside
    if hedge:
        y, h = X[0] / 2 * inner, X[1] - X[0] / 2 * (1 - inner); prof = np.array([(-y, 0), (-y, h * 0.8), (-y * 0.7, h), (y * 0.7, h), (y, h * 0.8), (y, 0)]); V = np.array([(x, a, b) for x in (-0.5, 0.5) for a, b in prof]); F = [t for i in range(5) for t in ((i, i + 6, i + 7), (i, i + 7, i + 1))] + [(0, i, i + 1) for i in range(1, 5)] + [(6, 7 + i, 6 + i) for i in range(1, 5)]
        G.add(MAT, V, F, np.repeat(dot[None], len(V), 0), dark, unit(np.column_stack([0 * V[:, 0], V[:, 1] * 2, V[:, 2] - h * 0.4])))
    else:
        a, b = np.meshgrid(np.arange(8) / 8 * TAU, np.linspace(-1.2, 1.35, 5)); D = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)], 2).reshape(-1, 3); V = D * X * inner + UP * (X[2] * 0.86 + lift); V[:, 2] = np.maximum(V[:, 2], lift + (0.06 if lift else 0)); i = (np.arange(4)[:, None] * 8 + np.arange(8)[None]).ravel(); j = i // 8 * 8 + (i + 1) % 8
        F = np.concatenate([np.stack([i, j, j + 8], 1), np.stack([i, j + 8, i + 8], 1), [(32, 32 + q, 33 + q) for q in range(1, 7)], [(0, q + 1, q) for q in range(1, 7)]]); G.add(MAT, V, F, np.repeat(dot[None], len(V), 0), dark, D)
    P, N = trees.shell(rng, kind, size, 9000); k = P[:, 2] > 0.04 * X[-1]; P, N = P[k], N[k]
    if hedge:          # its ends, which show where a row begins
        m = 500; E = np.column_stack([np.where(np.arange(m) % 2, 0.47, -0.47), rng.uniform(-0.42, 0.42, m) * X[0], rng.uniform(0.05, 0.95, m) * X[1]]); P, N = np.vstack([P, E]), np.vstack([N, np.column_stack([np.sign(E[:, 0]), 0 * E[:, 0], 0 * E[:, 0] + 0.2])])
    k = spread(P, cards, w * grow); P, N = P[k], unit(N[k]); n = len(P); twig = (rng.random(n) < twigs) & (N[:, 2] > -0.35); depth = np.where(twig, 0, rng.choice([0.0, 0.35, 1.0], n, p=[0.45, 0.30, 0.25]) * 0.075)
    P = P + N * (wave(P) * (0.05 if hedge else 0.07 * s_ / 0.5) + rng.normal(0, 0.010, n) - depth - (0.03 if few else 0))[:, None]; F = unit(N + rng.normal(0, 0.30, (n, 3))); up = unit(rng.normal(0, 1, (n, 3))); names = np.array([skins[int(rng.integers(len(skins)))] for _ in range(n)], object); z = w * grow * rng.uniform(0.95, 1.28, n)
    # twigs stand up from the skin and are seen from the side
    t = unit(np.cross(N, rng.normal(0, 1, (n, 3)))); F[twig] = unit(t + N * 0.25)[twig]; up[twig] = unit(N * 0.8 + UP * 0.6 + rng.normal(0, 0.25, (n, 3)))[twig]; names[twig] = f"twig_{tag}"
    if tag == "red":          # the flush comes out in patches, most of it on top where the light is; the rest is plain green
        flush = np.sin(P[:, 0] * 5.1 + 1) * np.sin(P[:, 1] * 4.7 + 2) + 0.7 * np.sin(P @ [7.3, -6.1, 5.0]) + 1.1 * N[:, 2] + rng.normal(0, 0.35, n); plain = (flush < -0.6) | (depth > 0.05); names[plain & ~twig] = "skin_green_1"; names[plain & twig] = "twig_green"; z[plain & ~twig] *= BOOK["skin_green_1"]["w"] / w
    z[twig] = BOOK[f"twig_{tag}"]["w"] * rng.uniform(0.6, 1.0, int(twig.sum())) * grow; P[twig] += (N * (z * 0.14)[:, None])[twig]; P[:, 2] = np.maximum(P[:, 2], 0.02)
    own = hues(rng, n, 0.6) * np.exp(rng.normal(0, 0.16, (n, 1)) + 0.75 * wave(P)[:, None]) * (1 - depth / 0.075 * 0.68)[:, None]; mid = np.array([0, 0, X[2] * 0.7]) if not hedge else None
    tone = lambda V: 0.20 + 0.40 * np.clip(V[:, 2] / X[-1] * (1 if hedge else 0.6), 0, 1)
    quads(G, P, F, up, z, names, own, tone, mid if not hedge else np.column_stack([P[:, 0], 0 * P[:, 0], 0 * P[:, 0] + X[1] * 0.35])[:, None], 0.72, 0.18, rng); V = G.p[MAT][0]; V[-1] = V[-1] + (UP * lift).astype(np.float32)
    for q in range(stems):
        a = rng.random() * TAU; r = size[0] * 0.45 * math.sqrt(rng.random()); z = np.linspace(0, 1, 5); G.tube("BARK_grey", np.stack([np.cos(a) * r * (0.25 + 0.75 * z) + 0.05 * np.sin(z * 7 + a), np.sin(a) * r * (0.25 + 0.75 * z) + 0.05 * np.cos(z * 6 + a), z * (lift + 0.30)], 1), np.linspace(0.026, 0.014, 5), 3 if few else 10, tile=0.4)
    return G


def near_bush(rng, H, R, names, cards, scale=1.0, aspect=1.0, flat=False, light=1.0):
    """Loose shrub or ground cover: twigs on all sides, the outer ones light, the inner ones dark."""
    G = Geo(); w = BOOK[names[0]]["w"] * scale; n = cards; D = unit(rng.normal(0, 1, (n * 6, 3))); D[:, 2] = np.abs(D[:, 2]); q = rng.uniform(0.40, 1.0, len(D)) ** 0.6; ph = rng.random(2) * TAU; a = np.arctan2(D[:, 1], D[:, 0]); r = R * (1 + 0.10 * np.sin(3 * a + ph[0]) + 0.08 * np.sin(5 * a + ph[1]))
    if flat: x, y = rng.uniform(-1, 1, (2, len(D))); P = np.column_stack([x * R * aspect, y * R, H * rng.uniform(0.15, 0.92, len(D)) * (1 - 0.18 * np.maximum(np.abs(x), np.abs(y)) ** 3)]); q = 0.45 + 0.55 * P[:, 2] / (H * 0.8)
    else: P = np.column_stack([D[:, 0] * r * q * aspect, D[:, 1] * r * q, D[:, 2] * q * H * 0.86 + 0.02 * H])
    P[:, 2] = np.maximum(P[:, 2], w * 0.30); k = spread(P, n, w); P, D, q = P[k], D[k], q[k]; n = len(P); F = unit(D * [1, 1, 0.5] * (0.4 if flat else 1) + rng.normal(0, 0.55, (n, 3)) * [1, 1, 0.5] + UP * 0.12); up = unit(UP + (D * [1, 1, 0]) * (0.2 if flat else 0.55) + rng.normal(0, 0.20, (n, 3))); own = hues(rng, n, 0.55) * np.exp(rng.normal(0, 0.10, (n, 1)))
    if not flat: q = np.clip((q - 0.55) / 0.40, 0, 1)
    own = own * light * (0.45 + 0.55 * q)[:, None]; tone = lambda V: 0.55 + 0.45 * np.clip(V[:, 2] / H, 0, 1)
    quads(G, P, F, up, w * rng.uniform(0.80, 1.18, n), [names[int(rng.integers(len(names)))] for _ in range(n)], own, tone, np.array([0, 0, H * 0.15 if not flat else -1.6 * H]), 0.78, 0.18, rng); return G


# base name of a tree -> size and flatness of its bunches, pictures for sides and top, how much larger than photographed
TREES = {"mango": (1.35, 1, ("mango_1", "mango_2", "mango_4"), ("mango_3", "mango_1"), 0.80), "narra": (1.6, 1, ("narra_1", "narra_2"), ("narra_2",), 0.80), "mahogany": (1.3, 1, ("mahogany_1", "mahogany_2"), ("mahogany_2",), 0.78), "small": (0.68, 1, ("small_1", "small_2"), ("small_2",), 0.80)}
MOST = {"mango_big": 3000, "mango_big_high": 3000, "mango_young": 1330, "small_tree": 1200, "small_tree_high": 1200, "narra_young": 1330, "mahogany_young": 860, "mahogany_high": 1950}
KINDS = ["mango", "mango_big", "mango_young", "mango_high", "mango_big_high", "narra", "narra_young", "narra_high", "mahogany", "mahogany_young", "mahogany_high", "small_tree", "small_tree_high",
         "ball_green", "ball_gold", "ball_red", "dome_green", "dome_gold", "dome_pale", "hedge_green", "hedge_low", "bush_green", "bush_wild", "bush_pale", "bush_gold", "cover_green", "cover_gold", "cover_purple", "rotunda_green"]
VARIANTS = {"hedge_green": 2, "hedge_low": 1}          # more metres of the same hedge, named hedge_green~1 and so on, which src/world/props.ts mixes along a row
FAR_SKIN = ("ball", "dome", "hedge")          # thinned by leaf cards alone, these would lose their body


def near(kind, i, cards=None, other=0):
    fn, opt, boughs = B.KINDS[kind]; o = opt[i]; seed = [sum(map(ord, kind)), i]; rng, again = np.random.default_rng(seed), np.random.default_rng(i + 23); base = kind.split("_")[0]
    if base in TREES:
        r0, flat, side, top, scale = TREES[base]; trees.THIN = 0.10
        try: G, at = fn(rng, **o)
        finally: trees.THIN = 0.16
        return near_tree(again, G, at, r0, flat, side, top, scale * (1.08 if kind.startswith("mango_big") else 1), MOST.get(kind, 2350))
    if fn is trees.clipped:
        tag = {"dome_green": "broad", "hedge_low": "green"}.get(kind, kind.split("_")[1]); size = o.get("size", (0.5, 0.5, 0.46)); hedge = o.get("kind") == "hedge"; return near_skin(again, "hedge" if hedge else "ball", size, tag, {"hedge_green": 212, "hedge_low": 175}.get(kind, 330 if size[0] < 0.7 else 520), cards, 0.16, o.get("lift", 0.0), o.get("stems", 0), other)
    if fn is trees.bush: names, cards, scale, light = dict(bush_wild=(("wild_1", "wild_2"), 235, 1.0, 1), bush_pale=(("twig_pale",), 140, 1.75, 1), bush_gold=(("twig_gold",), 90, 1.55, 0.85)).get(kind, (("bush_1", "bush_2", "bush_3"), 150, 1.1, 1)); return near_bush(again, o.get("H", 1.1), o.get("R", 0.6), names, cards, scale, light=light)
    W, D = o.get("W", 1.0), o.get("D", 0.6); return near_bush(again, o.get("H", 0.30) * 1.05, D / 2, {"cover_gold": ("cover_gold",), "cover_purple": ("cover_purple",)}.get(kind, ("cover_1", "cover_2")), 275 if kind == "rotunda_green" else 126, 1.15, W / D, True)


def far(kind, i, other=0):
    """Clipped shrubs for more than 48 metres: the same with fewer, larger pieces, and no more triangles than before."""
    return near(kind, i, {"hedge_green": 52, "hedge_low": 52}.get(kind, 90 if kind.startswith("ball") else 85), other)


def pack(folder, sheet):
    """A sheet as a compressed texture, made by gltfpack from a file that holds nothing else."""
    import io
    import struct
    import subprocess
    png = io.BytesIO(); Image.open(os.path.join(CARDS, sheet + ".webp")).convert("RGBA").save(png, "PNG"); png = png.getvalue(); png += b"\0" * (-len(png) % 4); tri = np.array([0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1], np.float32).tobytes(); data = tri + png
    g = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)], meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, TEXCOORD_0=1), material=0)])], materials=[dict(alphaMode="MASK", pbrMetallicRoughness=dict(baseColorTexture=dict(index=0)))], textures=[dict(source=0)], images=[dict(bufferView=1, mimeType="image/png")],
             accessors=[dict(bufferView=0, componentType=5126, count=3, type="VEC3", min=[0, 0, 0], max=[1, 1, 0]), dict(bufferView=0, byteOffset=36, componentType=5126, count=3, type="VEC2")], bufferViews=[dict(buffer=0, byteOffset=0, byteLength=60), dict(buffer=0, byteOffset=60, byteLength=len(png))], buffers=[dict(byteLength=len(data))])
    head = json.dumps(g).encode(); head += b" " * (-len(head) % 4); raw, out = os.path.join(folder, "sheet.glb"), os.path.join(folder, "sheet.packed.glb"); open(raw, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(head) + len(data)) + struct.pack("<II", len(head), 0x4E4F534A) + head + struct.pack("<II", len(data), 0x004E4942) + data)
    subprocess.run([os.environ["GLTFPACK"], "-i", raw, "-o", out, "-tc", "-tq", "8" if sheet == "sprays" else "6", "-tj", os.environ.get("NEU_THREADS", "4")], check=True, stdout=subprocess.DEVNULL); b = open(out, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; g = json.loads(b[20 : 20 + n]); v = g["bufferViews"][g["images"][0]["bufferView"]]; at = 28 + n + v.get("byteOffset", 0); open(os.path.join(folder, sheet + ".ktx2"), "wb").write(b[at : at + v["byteLength"]])
    os.remove(raw); os.remove(out)


def read(sheet):
    """Where the pictures of a sheet are, and what the material that shows them is called."""
    book = json.load(open(os.path.join(CARDS, sheet + ".json"))); a = np.asarray(Image.open(os.path.join(CARDS, sheet + ".webp")).convert("RGBA")); width, height = SHEET[sheet]
    for b in book.values():          # whole eighths of the sheet pack well; the middle of the largest leaf serves plain dark surfaces
        u0, v0, u1, v1 = b["rect"]; x0, y0 = int(round(u0 * width)), int(round((1 - v1) * height)); d = ndimage.distance_transform_edt(a[y0 : int(round((1 - v0) * height)), x0 : int(round(u1 * width)), 3] > 250); y, x = np.unravel_index(d.argmax(), d.shape); b["rect"] = [round(v * 8) / 8 for v in b["rect"]]; b["solid"] = ((x0 + x + 0.5) / width, 1 - (y0 + y + 0.5) / height); b["mat"] = "LEAF_" + sheet
    for k, b in book.items():          # clipped shrubs are planted up to 1.7 times as large as they were made, so their leaves start out smaller
        if k.startswith("skin_green"): b["w"] *= 0.70
    return book


def rows(G):
    """The parts of a plant with the names, pictures and colours that b_plants.web() gives them."""
    u0, v0, u1, v1 = B.cards()["leaves"]["rect"]; out = {}
    for mat, (v, f, u, c) in G.merged().items():
        n = np.concatenate(G.n[mat]); name = {"bark_mango": "BARK_dark", "bark_grey": "BARK_grey", "bark_palm": "PALM_trunk", "stalk": "PLANT_stalk", "core": "PLANT_stalk"}.get(mat, mat); c = np.clip(c, 0, 1)
        if mat.startswith("leaf_"): u = np.stack([u0 + u[:, 0] * (u1 - u0), v0 + u[:, 1] * (v1 - v0)], 1); c = np.clip(c * [1.22, 1.30, 1.38, 1], 0, 1); name = "LEAF_shrubs"
        if name in ("LEAF_trees", "LEAF_palms"): c = c * [0.82, 0.82, 0.82, 1]
        if name == "BARK_dark": c = c * [0.80, 0.74, 0.68, 1]
        q = out.setdefault(name, [[], [], [], [], [], 0]); q[0].append(v); q[1].append(f + q[5]); q[2].append(u); q[3].append(c); q[4].append(n); q[5] += len(v)
    return {k: [np.concatenate(a) for a in q[:5]] for k, q in out.items()}


def main():
    global BOOK
    import near_more as M
    BOOK = read("sprays") | read("sprays_b"); os.makedirs(OUT, exist_ok=True); only = sys.argv[1:]; index, blob, at = {}, [], 0
    if not only:
        for sheet in SHEET: pack(OUT, sheet)

    def put(a):
        nonlocal at
        b = a.tobytes(); b += b"\0" * (-len(b) % 4); blob.append(b); at += len(b); return at - len(b)
    turn = lambda a: np.column_stack([a[:, 0], a[:, 2], -a[:, 1]]).astype("<f4")
    jobs = [(k, i, 0) for k in KINDS for i in range(2 if k in ("mango", "bush_wild", "small_tree") else 1)] + [(k, 0, j + 1) for k, n in VARIANTS.items() for j in range(n)] + [(k, i, 0) for k in M.KINDS for i in range(2 if k in ("palm_royal", "weeds") else 1)]
    for kind, i, other in jobs:
        more = kind in M.KINDS; levels = dict(near=lambda: M.near(kind, i) if more else near(kind, i, other=other))
        if more and (kind in M.PALM or kind.startswith("talisay")): levels["far"] = lambda: M.far(kind, i)
        if more and kind in M.CLOSE: levels["close"] = lambda: M.near(kind, i, True)
        if kind.startswith(FAR_SKIN): levels["far"] = lambda: far(kind, i, other)
        sets = {}
        if only and kind not in only: continue
        for level, make in levels.items():
            trees.LIGHT = True
            try: G = make()
            finally: trees.LIGHT = False
            sets[level] = [dict(material=m, vertices=len(v), indices=int(f.size), position=put(turn(v)), normal=put(turn(unit(n))), uv=put(np.column_stack([u[:, 0], 1 - u[:, 1]]).astype("<f4")), color=put((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)), index=put(f.astype("<u4"))) for m, (v, f, u, c, n) in rows(G).items()]
        name = kind + (f"-{i}" if i else "") + (f"~{other}" if other else ""); index[name] = sets | (dict(like=kind) if other else {}); print(name, {k: {r["material"]: r["indices"] // 3 for r in v} for k, v in sets.items()}, flush=True)
    open(os.path.join(OUT, "plants.bin"), "wb").write(b"".join(blob)); json.dump(index, open(os.path.join(OUT, "plants.json"), "w"))


if __name__ == "__main__":
    import near_plants          # one copy of this module, the one near_more.py sees
    near_plants.main()

"""Where the things of goods.py stand, and which coarse shapes they replace.

The modules that built the Trade Center, the library and the hall of the School of Management run once more. Chairs, tables, bottles, skewers, stock and clothes are caught
while they are made: their faces go on a list for blender/carve.mjs, which takes exactly those triangles out of the finished models, and the place of each goes to goods.json.

    python blender/goods_places.py OUT_DIR      # goods.json and take_unlad.bin, take_library.bin, take_lokal.bin
"""
import json
import math
import os
import sys
from contextlib import contextmanager

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import shot
from kit import Kit

_on, _n = [False], [0]
_part = Kit._p
Kit._p = lambda self, mat: self.parts.setdefault(("TAKE", mat), ([], [], [], [])) if _on[0] and self.group != "COL" else _part(self, mat)


@contextmanager
def lifted(on=True):
    was = _on[0]; _on[0] = on
    try: yield
    finally: _on[0] = was


def mark(K, kind, x, y, z, yaw=0.0, size=1.0):
    """Notes a place inside whatever K.transform() is at work. A small triangle carries it: the spot and the direction the thing looks to."""
    _n[0] += 1; g, K.group = K.group, f"MARK|{kind}|{size:.4f}|{_n[0]}"; f = (math.sin(yaw), 0.0, math.cos(yaw))
    with lifted(False): K.poly("m", [(x, y, z), (x + f[0], y, z + f[2]), (x, y + 1, z)])
    K.group = g


def pick(names, *seed): return names[int(abs(hash_(*seed))) % len(names)]


def hash_(*v):
    h = 2166136261
    for q in v: h = (h ^ (int(round(float(q) * 1000)) & 0xFFFFFFFF)) * 16777619 & 0xFFFFFFFF
    return h >> 7


def turned_yaw(deg): return -math.radians(deg)


# ------------------------------------------------------------------ the Trade Center
CLOTH = dict(blue="denim", cream="white", rose="pink", stripe_rose="rose", stripe_navy="stripe", mustard="olive", orange="red", teal="green")
DRESS = dict(stripe_rose="rose")
STOCK = ("carton", "carton_b", "pack_a", "pack_b", "pack_c", "pack_d", "snacks_a", "snacks_b", "cans_a", "cans_b", "cans_c", "jars_a", "jars_b", "sauces_a", "sauces_b", "bowls")


def catch_unlad():
    """Puts a catcher round every function that makes small things."""
    import b_unlad as B, b_unlad_in as U
    from parts import turned
    where = []      # names of the functions at work

    def named(mod, name):
        f = getattr(mod, name)
        def g(*a, **k):
            where.append(name)
            try: return f(*a, **k)
            finally: where.pop()
        setattr(mod, name, g)

    def caught(mods, name, note):
        """Everything `name` makes is taken out; note(K, *arguments) says what stands there now."""
        f = getattr(mods[0], name)
        def g(K, *a, **k):
            with lifted(): r = f(K, *a, **k)
            note(K, *a, **k); return r
        for m in mods: setattr(m, name, g)

    caught([U], "shell_chair", lambda K, x, z, deg, y: mark(K, "hall_chair_b" if int(abs(x * 7 + z * 13)) % 3 == 0 else "hall_chair", x, y, z, turned_yaw(deg)))
    caught([B, U], "chair", lambda K, x, z, deg, y, mat: mark(K, "armchair_blue" if mat == "mono_blue" else "armchair_white", x, y, z, turned_yaw(deg)))
    caught([U], "tolix", lambda K, x, z, deg, f: mark(K, "cafe_chair", x, f, z, turned_yaw(deg)))
    def stick(K, a, b, mat, n=5, r=0.019):
        d = (b[0] - a[0], b[2] - a[2]); h = hash_(a[0], a[2], len(where)); kind = "done" if where[-1] != "barbecue" else ("char", "done")[h % 5 > 2] if b[2] > -2.6 else "raw" if a[2] < -4.0 else "done"; mark(K, f"skewer_{kind}{h % 2}", b[0], (a[1] + 2 * b[1]) / 3, b[2], math.atan2(*d))
    caught([U], "skewer", stick)
    caught([B], "grill", lambda K, x, z, y, L=1.5: mark(K, "grill", x, y, z)); trays = []
    def tray(K, x, z, y, w, d, burner=False): mark(K, "chafer_" + ("noodle", "rice", "meat", "green")[sum(trays)] if burner else "tray", x, y, z, 0 if burner else math.pi * (len(trays) % 2)); trays.append(burner)
    caught([B], "tray", tray)
    def garment(K, x, y, z, yaw, rng, kind, length=0.68, width=0.44, *more): long = length > 0.95; k = DRESS.get(kind, kind) if long else CLOTH.get(kind, kind); mark(K, ("dress_" if long else "shirt_") + k, x, y, z, -yaw + (math.pi if hash_(x, z) % 2 else 0), min(1.08, max(0.92, length / (1.15 if long else 0.68))))
    caught([U], "garment", garment)
    def folded(K, x, y, z, n, rng, kinds, w=0.25, d=0.30, turn=0.0): mark(K, pick(("folded_1", "folded_3", "folded_4") if n >= 5 else ("folded_0", "folded_2", "folded_5"), x, y), x, y, z, turned_yaw(turn), min(1.15, max(0.72, min(w / 0.25, d / 0.29))))
    caught([U], "folded", folded)
    caught([U], "pair", lambda K, mat, x, y, z, yaw, **k: mark(K, "shoes_" + {"cream": "white", "wine": "red"}.get(mat[3:], mat[3:]), x, y, z, yaw))
    tones = dict(cream="mustard", orange="mustard", purple="pink", sky="teal", green="teal", wine="red")
    caught([U], "bag", lambda K, mat, x, y, z, yaw=0.0, w=0.30, h=0.22, d=0.11, handle=True: mark(K, "handbag_" + tones.get(mat[3:], mat[3:]), x, y, z, -yaw, w / 0.30))
    def bottle(K, x, y, z, mat, h=0.18, r=0.028, cap=""):
        if where[-1] == "coffee": k, s = {"food_tea": "syrup_tea", "food_berry": "syrup_berry", "toy_green": "syrup_lime", "food_cream": "syrup_cream", "food_coffee": "syrup_dark", "cl_purple": "syrup_ube"}[mat], 1.0
        elif where[-1] == "yard": k, s, y = {"utc_label": "water", "food_coffee": "cola", "utc_cupclear": "water_green", "food_green": "juice"}[mat], 1.0, y - 0.0225
        else: k, s = pick(("toiletry_white", "toiletry_teal", "toiletry_dark", "toiletry_amber"), x, y), h / 0.19
        mark(K, k, x, y, z, 0.4 * math.sin(x * 31), s)
    caught([U], "bottle", bottle)

    # tables of the yard: the table and all that stands on it, but not the meals, round which tableware.py closes
    named(U, "meal"); meal = U.meal
    def coarse(*a, **k):
        with lifted(False): return meal(*a, **k)
    U.meal = coarse
    def alone(K, x, z, y, deg, kind, rng):      # the guest under the barbecue tent, whose table tableware.py leaves out
        if where[-1:] != ["barbecue"]: return coarse(K, x, z, y, deg, kind, rng)
        with lifted(): meal(K, x, z, y, deg, kind, rng)
        with K.transform(turned(x, z, deg)): [mark(K, "=" + k, u, y, w) for k, u, w in (("plate_white", 0, 0), ("cutlery", 0, 0), ("rice_mound", -0.028, 0.012), ("glass_tea", -0.20, 0.13))]
    U.meal = alone
    def laid(K, y, t, n, rng):
        x, z, deg, _ = t; h = y + 0.735; a = 0.03 * (1 if n % 2 else -1)
        with K.transform(turned(x, z, deg)):
            put = lambda k, u, w, yaw=0.0: mark(K, k, u, h, w, yaw); mark(K, "yard_table_" + "ab"[n % 2], 0, y, 0, math.pi * (n // 2 % 2)); put("squeeze_red" if n % 3 else "squeeze_yellow", a, 0.02, n * 1.3); put("soy", a - 0.10, -0.03, n * 0.9); put("napkins", a + 0.125, -0.02, 0.1 * math.sin(n * 5))
            if n % 2: put(("clamshells", "clamshells_2", "clamshells_3")[n % 3], 0.51, 0.005, math.pi / 2)
            else: put(("water", "water_green")[n // 2 % 2], a - 0.20, 0.02, n); put("halo", 0.50, 0.03, n)
    caught([U], "laid", laid)

    for m, names in ((B, ("barbecue", "guardhouse")), (U, ("barbecue", "coffee", "toys", "booth", "hall", "yard", "goodwill", "officially", "haircuts"))): [named(m, k) for k in names]
    # what those functions build on the spot is known by its surface, size or place
    box, lathe, poly, cyl, tube, beam_ = Kit.box, U.lathe, Kit.poly, Kit.cyl, Kit.tube, U.beam; inner = [0]; boxes, piles = [], set()
    def kit_box(K, mat, x0, x1, y0, y1, z0, z1, skip="", top=None):
        at = where[-1] if where and not inner[0] else ""; (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1)); w, h, d = x1 - x0, y1 - y0, z1 - z0; x, z = (x0 + x1) / 2, (z0 + z1) / 2; k = None; size = 1.0; base = y0
        if at == "barbecue" and mat == "cooler_blue" and h > 0.35: boxes.append(z)
        near = lambda *q: all(abs(a - b) < 0.006 for a, b in zip((w, h, d), q) if b)
        if K.group == "COL" or _on[0]: pass
        elif at in ("barbecue", "guardhouse") and mat in ("cooler_blue", "cooler_dark"): k = "" if h < 0.35 and w < 0.5 or h < 0.2 else "cooler_small" if at == "guardhouse" else ("cooler_a", "cooler_b")[len(boxes) - 1]
        elif at == "barbecue" and mat == "grill_black" and near(2.6, 0.76, 0.70): k, base = "cloth_serving", y0 - 0.02
        elif at == "toys" and mat == "cl_blue" and near(2.3, 0.78, 0.54): k, base = "cloth_toys", y0 - 0.02
        elif at == "booth" and near(0, 0.85, 0.52): k, base = "counter_" + ("red" if mat == "utc_steel" else "orange" if mat == "cl_orange" else "shelves" if w > 2.3 else "dark"), y0 - 0.05
        elif at == "booth" and near(0, 0.04, 0.62): k = ""
        elif at == "coffee" and mat == "utc_board" and near(0.40, 0.68, 0.20): k = "coffee_box"
        elif at == "goodwill" and mat == "utc_board" and near(1.0, 0.04, 0.52): k, base = "crockery", y0 - 0.72
        elif at == "goodwill" and mat == "utc_board" and near(0.04, 0.72, 0.04): k = ""
        elif at == "booth" and mat == "utc_steel" and abs(w - 0.5) < 0.01 and abs(h - 0.22) < 0.01: k = "warmer"
        elif at == "booth" and mat == "utc_black" and abs(w - 0.30) < 0.01 and abs(h - 0.28) < 0.01: k = "cooker"
        elif at == "booth" and 0.1 < w < 0.2 and 0.05 < h < 0.30 and 0.1 < d < 0.25:
            k = pick(STOCK, x, y0, z); size = min(1.0, max(0.62, (w + 0.05) / {"c": 0.17, "p": 0.125, "s": 0.145, "j": 0.19, "b": 0.15}[k[0]])); size = 1.0 if k[:2] == "sa" and w > 0.15 else size
        elif at == "hall" and mat == "hall_top": k, base = "hall_table", y0 - 0.705
        elif at == "hall" and mat == "cl_grey" and w < 0.03: k = ""
        elif at == "toys" and mat.startswith("cl_") and h < 0.02 and w < 0.15: k = ""      # visor of a cap
        elif at == "toys" and w < 0.15 and d < 0.11 and h < 0.17 and mat != "utc_board": k, size = pick(("toybox_a", "toybox_b", "toybox_a", "plush_pink"), z, x), 0.75 + (hash_(x) % 100) / 300
        if k is None: return box(K, mat, x0, x1, y0, y1, z0, z1, skip, top)
        with lifted(): box(K, mat, x0, x1, y0, y1, z0, z1, skip, top)
        if k: mark(K, k, x, base, z, math.pi * (hash_(z, x) % 2) if k == "hall_table" else 0.0, size)
    Kit.box = kit_box
    def kit_lathe(K, mat, x, z, y, prof, n=10, smooth=True, bottom=False):
        at = where[-1] if where else ""; r, h = max(p[0] for p in prof), max(p[1] for p in prof) - min(p[1] for p in prof); k = None; size, yaw = 1.0, 0.0
        if _on[0]: pass
        elif at == "booth" and mat in ("food_noodle", "food_bread", "food_glaze"): k = "pot_noodle" if mat == "food_noodle" else "pot_stew"
        elif at == "booth" and mat in ("utc_cupclear", "utc_paper"): k = "cups_clear" if mat == "utc_cupclear" else "cups_paper"
        elif at == "hall" and mat in ("utc_cupclear", "food_berry", "utc_board") and abs(r - 0.06) < 1e-6: k = {"utc_cupclear": "cups_clear", "food_berry": "juice", "utc_board": "cups_paper"}[mat]
        elif at == "coffee" and mat == "food_tea" and abs(r - 0.045) < 1e-6: k = "pump_jug"
        elif at == "coffee" and (mat == "utc_brass" or mat == "utc_board" and abs(r - 0.098) < 1e-6): k = ""
        elif at == "goodwill" and (abs(r - 0.11) < 1e-6 and h < 0.02 or abs(r - 0.042) < 1e-6 and abs(h - 0.075) < 1e-6): k = ""
        elif at == "coffee" and mat in ("utc_leather", "utc_steel"): k = "airpot" if mat == "utc_leather" else ""
        elif at == "coffee" and 0.068 < r < 0.076: k = "" if h < 0.03 else {"food_noodle": "jar_low", "food_coffee": "jar_dark", "food_cream": "jar_cream", "food_tea": "jar_dark", "utc_red": "jar_low"}[mat]; size, y = 0.90, y + min(p[1] for p in prof)
        elif at == "coffee" and mat == "utc_cupclear": k, size = "" if x in piles else "cups_clear", 0.92; piles.add(x)
        elif at == "barbecue" and mat in ("utc_cupclear", "utc_label", "utc_red", "utc_board"): k = {"utc_label": "water", "utc_red": "halo"}.get(mat, "")
        elif at == "toys" and abs(r - 0.045) < 1e-6 and h < 0.1: k = pick(("ball_red", "plush_pink", "ball_blue", "ball_yellow", "toybox_b", "plush_brown"), z, x)
        elif at == "toys" and abs(r - 0.095) < 1e-6: k = "cap_" + {"cl_red": "red", "cl_navy": "navy", "cl_pink": "pink", "cl_mustard": "mustard", "toy_yellow": "mustard", "cl_orange": "orange", "toy_pink": "pink", "cl_green": "green", "cl_teal": "green", "cl_sky": "white"}.get(mat, "navy")
        elif at == "officially" and 0.085 < r < 0.095: k, yaw = "cap_" + {"cl_navy": "navy", "cl_green": "green"}.get(mat, "white"), 0.0
        elif at == "goodwill" and abs(r - 0.17) < 1e-6: k = "sunhat_dark" if mat == "cl_black" else "sunhat"
        if k is None: return lathe(K, mat, x, z, y, prof, n, smooth, bottom)
        with lifted(): lathe(K, mat, x, z, y, prof, n, smooth, bottom)
        if k: mark(K, k, x, y, z, yaw, size)
    U.lathe = kit_lathe
    def kit_poly(K, mat, *a, **k):
        at = where[-1] if where else ""
        if not _on[0] and at == "barbecue" and (mat.startswith("food_") or mat == "drum_green"):
            with lifted(): return poly(K, mat, *a, **k)
        if not _on[0] and mat == "utc_board" and (at == "booth" and len(a[0]) == 14 or at == "coffee" and tuple(a[1]) == (0, 1, 0)):      # white rounds of a counter, visor of the cap on the carton
            with lifted(): return poly(K, mat, *a, **k)
        return poly(K, mat, *a, **k)
    Kit.poly = kit_poly
    def kit_cyl(K, mat, c, r, y0, y1, *a, **k):
        if where and where[-1] == "barbecue" and mat == "drum_green" and abs(r - 0.24) < 1e-6: mark(K, "drum_bin", c[0], y0 - 0.01, c[1])
        return cyl(K, mat, c, r, y0, y1, *a, **k)
    Kit.cyl = kit_cyl
    def kit_tube(K, mat, a, b, r, seg=6):      # spoons in the serving trays, pump of the jug
        with lifted(_on[0] or bool(where) and (where[-1] == "barbecue" and mat == "utc_steel" or where[-1] == "coffee" and mat == "utc_brass")): return tube(K, mat, a, b, r, seg)
    Kit.tube = kit_tube
    def lever(K, mat, *a, **k):                # lever of the airpot
        with lifted(_on[0] or bool(where) and where[-1] == "coffee" and mat == "utc_black"): return beam_(K, mat, *a, **k)
    U.beam = lever


# Rooms with lamps: these things take their light from the ground outside, so they need this much more to match what was lit there before. Height, x and z of the rooms.
ROOMS = (((-128.8, 160.3, -109.1, 164.5, 4.8), 1.6), ((-147.1, 171.2, -140.8, 181.3, 4.8), 1.5), ((85.0, 37.8, 123.7, 68.5, 1.9), 1.5), ((-157.3, 127.2, -129.5, 148.7, 19.2), 2.7))
def lamps(row): return next((f for (x0, z0, x1, z1, y), f in ROOMS if x0 < row[0] < x1 and z0 < row[2] < z1 and y - 0.1 < row[1] < y + 3), None)


def catch_library():
    import b_library_in as I
    f = I.chair
    def chair(K, x, z, deg):
        with lifted(): f(K, x, z, deg)
        mark(K, "library_chair", x, I.F0, z, turned_yaw(deg))
    I.chair = chair


def catch_management():
    import b_management_in as I
    f = I.chair
    def chair(K, x, z, deg, y):
        with lifted(): f(K, x, z, deg, y)
        mark(K, "somin_chair", x, y, z, turned_yaw(deg))
    I.chair = chair


def main():
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); laid = {}
    catch_unlad(); catch_library(); catch_management()
    for file, mod in (("unlad", "unlad"), ("library", "library"), ("lokal", "management")):
        K, _ = shot.make([mod], slopes=True); faces = [np.array([v[0][i] for i in f], np.float32) for k, v in K.parts.items() if k[0] == "TAKE" for f in v[1]]
        with open(os.path.join(out, f"take_{file}.bin"), "wb") as f: f.write(np.int32(len(faces)).tobytes()); f.write(np.array([len(q) for q in faces], np.int32).tobytes()); f.write(np.vstack(faces).astype(np.float32).tobytes())
        n = 0
        for k, v in K.parts.items():
            if not k[0].startswith("MARK"): continue
            _, kind, size, _ = k[0].split("|"); o, f = np.array(v[0][0]), np.array(v[0][1]) - np.array(v[0][0]); laid.setdefault(file, {}).setdefault(kind, []).append([round(float(q), 4) for q in (*o, math.atan2(f[0], f[2]), float(size))]); n += 1
        print(file, len(faces), "faces taken,", n, "things placed,", {k: len(q) for k, q in laid[file].items()})
    # food and drinks of tableware.py stand on the same tables, some of which are up to 4 cm lower or higher than the yard's level
    import tableware, terrain; rows = tableware.places(); [row.__setitem__(1, round(float(row[1] - 6.2 + terrain.building(np.array([row[0]]), np.array([row[2]]))[0]), 4)) for r in rows.values() for row in r]; laid["tableware"] = rows; [rows.setdefault(k[1:], []).extend(laid["unlad"].pop(k)) for k in list(laid["unlad"]) if k[0] == "="]
    for k, rows in ((k, r) for f in ("unlad", "library", "lokal") for k, r in laid[f].items()):
        for row in rows:
            if lamps(row): row += [0, 0, lamps(row)]
    json.dump(laid, open(os.path.join(out, "goods.json"), "w"))


if __name__ == "__main__": main()

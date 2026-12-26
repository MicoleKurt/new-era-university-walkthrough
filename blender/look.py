"""What every surface looks like, for two renderers from one list of names.

`define(name, family, colour, **options)` registers a surface. `build(names, "cycles")` returns full node materials with
photo-scanned maps, dirt, streaks and worn edges for Blender renders. `build(names, "web")` returns plain textured
materials that survive the trip to glTF. Scans come from polyhaven.com (CC0) through assets.py.
"""
import math
import os
import zlib

import bpy
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

import assets
from kit import TEX, lin

# family -> scan, metres per repeat, how much of the scan's own colour to keep, roughness range, relief in millimetres
FAMILY = {
    "stucco": dict(tex="plastered_wall", m=2.0, keep=0.0, var=0.55, rough=(0.72, 0.95), relief=2.2),
    "smooth": dict(tex="painted_plaster_wall", m=2.0, keep=0.0, var=0.5, rough=(0.55, 0.85), relief=1.0),
    "concrete": dict(tex="gravel_concrete_03", m=2.1, keep=0.1, var=0.8, rough=(0.7, 0.98), relief=2.5),
    "castcrete": dict(tex="concrete_wall_008", m=2.7, keep=0.25, var=0.9, rough=(0.7, 0.95), relief=2.5),
    "slab": dict(tex="concrete_floor_worn_001", m=3.0, keep=0.2, var=0.9, rough=(0.65, 0.95), relief=1.5),
    "roadconc": dict(tex="concrete_floor_worn_001", m=3.0, keep=0.2, var=1.0, rough=(0.7, 0.98), relief=2.0),
    "asphalt": dict(tex="asphalt_02", m=3.0, keep=0.5, var=1.0, rough=(0.75, 1.0), relief=6.0),
    "pavers": dict(tex="brick_pavement_03", m=2.5, keep=0.55, var=1.0, rough=(0.7, 1.0), relief=8.0),
    "brickpave": dict(tex="red_brick_pavers", m=1.8, keep=0.6, var=1.0, rough=(0.7, 1.0), relief=5.0),
    "crazy": dict(tex="pavement_02", m=2.1, keep=0.35, var=1.0, rough=(0.6, 0.95), relief=8.0),
    "tilebrick": dict(tex="exterior_wall_cladding", m=2.0, keep=0.0, var=0.9, rough=(0.55, 0.9), relief=6.0),
    "seam": dict(tex=None, m=1.0, rough=(0.48, 0.72), relief=0),       # weathered paint: from the air these roofs show hardly any sky
    "corrugated": dict(tex="corrugated_iron_03", m=2.0, keep=0.1, var=0.8, rough=(0.35, 0.75), relief=14.0),
    "rusted": dict(tex="worn_corrugated_iron", m=1.8, keep=1.0, var=1.0, rough=(0.5, 0.95), relief=14.0),
    "shutter": dict(tex="painted_metal_shutter", m=2.0, keep=0.1, var=0.9, rough=(0.35, 0.7), relief=10.0),
    "tile": dict(tex="interior_tiles", m=1.9, keep=0.25, var=0.8, rough=(0.15, 0.5), relief=1.5),
    "granite": dict(tex="granite_tile", m=2.3, keep=0.4, var=1.0, rough=(0.25, 0.6), relief=1.5),
    "terrazzo": dict(tex="terrazzo_tiles", m=2.0, keep=0.3, var=1.0, rough=(0.12, 0.4), relief=0.4),
    "woodfloor": dict(tex="laminate_floor_02", m=1.7, keep=0.9, var=1.0, rough=(0.08, 0.3), relief=0.3),
    "wood": dict(tex="wood_floor", m=1.7, keep=0.7, var=1.0, rough=(0.35, 0.7), relief=1.0),
    "bitumen": dict(tex="bitumen", m=20.0, keep=0.4, var=1.0, rough=(0.8, 1.0), relief=3.0),
    "lawn": dict(tex="leafy_grass", m=2.0, keep=0.9, var=1.0, rough=(0.85, 1.0), relief=25.0),
    "wildgrass": dict(tex="forrest_ground_01", m=2.0, keep=1.0, var=1.0, rough=(0.85, 1.0), relief=30.0),
    "soil": dict(tex="park_dirt", m=3.0, keep=0.9, var=1.0, rough=(0.85, 1.0), relief=20.0),
    "metal": dict(tex=None, rough=(0.3, 0.55)),      # painted steel and aluminium
    "steel": dict(tex=None, rough=(0.25, 0.5), metallic=0.9),
    "glass": dict(tex=None, rough=(0.02, 0.06)),     # dark glazing seen from outside
    "mirror": dict(tex=None, rough=(0.02, 0.08)),    # reflective curtain wall
    "clear": dict(tex=None, rough=(0.0, 0.03)),
    "fabric": dict(tex=None, rough=(0.5, 0.75)),     # tarpaulin tents, flags
    "plastic": dict(tex=None, rough=(0.3, 0.6)),
    "pane": dict(tex=None, rough=(0.12, 0.35)),       # window panes that let no view through: frosted, painted, papered or with a curtain behind
    "paint": dict(tex="asphalt_02", m=3.0, keep=0.0, var=0.6, rough=(0.6, 0.9), relief=2.0),   # road markings, worn through
    "light": dict(tex=None, rough=(0.4, 0.5)),
    "image": dict(tex=None, rough=(0.45, 0.7)),
    "plain": dict(tex=None, rough=(0.6, 0.8)),
}
SPEC = {}
OWN = ("image", "light", "clear")            # surfaces that cannot share a material
PANES = ("pane", "slate", "milky", "frost", "curtain", "veil")
WHITEST = 0.78       # share of the light that clean white paint returns; more looks like paper lit from behind


def _possible(color):
    """The same hue, no brighter than real paint."""
    c = np.array(lin(color)[:3]); y = float(c @ (0.2126, 0.7152, 0.0722))
    if y <= WHITEST: return color
    c = c * WHITEST / y; c = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    return "#" + "".join(f"{int(round(float(v) * 255)):02x}" for v in np.clip(c, 0, 1))


def define(name, family, color="#ffffff", **opt):
    """Options: dirt, streak, rust (0..1), pitch (metres between ribs), image (path, mapped by UV 0..1), power (light), joint (metres), alpha."""
    assert family in FAMILY, family
    if family == "plastic" and any(w in name for w in PANES): family = "pane"
    if family not in OWN: color = _possible(color)
    SPEC[name] = dict(family=family, color=color, **opt)
    return name


def tile(name):
    """Metres per texture repeat, for Kit.tile."""
    s = SPEC.get(name)
    return 1.0 if s is None or s["family"] == "image" else float(s.get("m") or FAMILY[s["family"]].get("m") or 1.0)


# ------------------------------------------------------------------ Cycles
class N:
    """Small helper for wiring shader nodes."""

    def __init__(self, nt):
        self.nt = nt

    def __call__(self, kind, _out=0, **kw):
        n = self.nt.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            if k.startswith("i_"):
                self.put(n.inputs[int(k[2:])] if k[2:].isdigit() else n.inputs[k[2:].replace("_", " ")], v)
            else:
                setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, bpy.types.Node):
            self.nt.links.new(v.outputs[0], sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, c=0.0, clamp=False):
        n = self.nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        self.put(n.inputs[0], a); self.put(n.inputs[1], b)
        if op in ("MULTIPLY_ADD", "SMOOTH_MIN", "COMPARE"): self.put(n.inputs[2], c)
        return n.outputs[0]

    def ramp(self, v, a, b, lo=0.0, hi=1.0, smooth=True):
        n = self.nt.nodes.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"; n.clamp = True
        for i, x in enumerate((v, a, b, lo, hi)): self.put(n.inputs[i], x)
        return n.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        n = self.nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode; n.clamp_factor = True
        s = [x for x in n.inputs if x.type == "RGBA"]
        self.put(n.inputs[0], f); self.put(s[0], a); self.put(s[1], b)
        return [x for x in n.outputs if x.type == "RGBA"][0]

    def noise(self, vec, scale, detail=4.0, rough=0.55, dist=0.0):
        n = self.nt.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = "3D"
        self.put(n.inputs["Vector"], vec); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough; n.inputs["Distortion"].default_value = dist
        return n.outputs[0]

    def scale(self, vec, s):
        n = self.nt.nodes.new("ShaderNodeVectorMath"); n.operation = "MULTIPLY"
        self.put(n.inputs[0], vec); n.inputs[1].default_value = s if isinstance(s, tuple) else (s, s, s)
        return n.outputs[0]

    def image(self, path, vec, color=True, box=True):
        n = self.nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(path, check_existing=True)
        if not color: n.image.colorspace_settings.name = "Non-Color"
        if box: n.projection = "BOX"; n.projection_blend = 0.25
        self.put(n.inputs["Vector"], vec)
        return n.outputs[0]


def _mean(path, cache={}):
    """Average linear colour of a scan, so it can be tinted without changing overall brightness."""
    if path not in cache:
        a = np.asarray(Image.open(path).convert("RGB").resize((64, 64), Image.BOX), np.float32) / 255
        cache[path] = tuple(float(v) for v in np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).mean((0, 1)))
    return cache[path]


def _soft(path, radius=6):
    """The aerial scan without its finest grain, which would look like pebbles from close by."""
    out = path.rsplit(".", 1)[0] + "_soft.jpg"
    if not os.path.exists(out): im = Image.open(path).convert("RGB").filter(ImageFilter.GaussianBlur(radius)); im.save(out + ".part.jpg", quality=92); os.replace(out + ".part.jpg", out)
    return out


# scans of tiles and stones: how to find the joints (map, blur, threshold, smallest stone in pixels) or a plain number of tiles per repeat
STONES = {"brick_pavement": ("disp", 20, 1.0, 400), "brick_pavement_03": ("disp", 20, 1.0, 400), "exterior_wall_cladding": ("disp", 10, 1.0, 200), "interior_tiles": ("disp", 20, 1.2, 5000), "red_brick_pavers": ("disp", 10, 1.0, 300), "pavement_02": ("disp", 25, 1.0, 800), "granite_tile": 5, "terrazzo_tiles": 8}


def _stones(tex):
    """Picture that tells every stone of a scan apart: red and green hold the stone's middle, blue its joints. With it each stone of the campus gets
    its own tone, so the scan never shows its repeat."""
    out = os.path.join(assets.DIR, "tex", tex + "_stones.png")
    if os.path.exists(out): return out
    n = 1024; yy, xx = np.mgrid[0:n, 0:n]; how = STONES[tex]
    if isinstance(how, int):
        k = n / how; cx, cy = (np.floor(xx / k) + 0.5) * k, (np.floor(yy / k) + 0.5) * k; joint = (np.abs((xx / k) % 1 - 0.5) > 0.49) | (np.abs((yy / k) % 1 - 0.5) > 0.49)
    else:
        key, blur, thr, least = how; a = np.asarray(Image.open(assets.texture(tex)[key])).astype(np.float32); a = a.mean(2) if a.ndim == 3 else a; f = a.shape[0] // n; a = a[: n * f, : n * f].reshape(n, f, n, f).mean((1, 3))
        d = a - ndimage.gaussian_filter(a, blur, mode="wrap"); joint = d < -thr * d.std(); lab, m = ndimage.label(~ndimage.binary_dilation(joint)); up = np.arange(m + 1)

        def top(i):
            while up[i] != i: i = up[i]
            return i
        for p, q in ((lab[0], lab[-1]), (lab[:, 0], lab[:, -1])):            # stones that go on across the border
            for i, j in set(zip(p.tolist(), q.tolist())):
                if i and j: up[top(i)] = top(j)
        lab = np.array([top(i) for i in range(m + 1)])[lab]; c = np.bincount(lab.ravel(), minlength=m + 1); c[0] = 0; big = np.pad(np.where(c[lab] >= least, lab, 0), 64, mode="wrap")
        iy, ix = ndimage.distance_transform_edt(big == 0, return_distances=False, return_indices=True); lab = big[iy, ix][64:-64, 64:-64]; w = 2 * np.pi / n; c = np.maximum(np.bincount(lab.ravel(), minlength=m + 1), 1); mid = []
        for q in (xx, yy): s, t = (np.bincount(lab.ravel(), f(q * w).ravel(), m + 1) / c for f in (np.sin, np.cos)); mid.append((np.arctan2(s, t) / w % n)[lab])          # mean on a circle, because the picture repeats
        cx, cy = mid
    im = np.dstack([cx / n * 255, (1 - cy / n) * 255, joint * 255.0]); Image.fromarray(np.clip(im + 0.5, 0, 255).astype(np.uint8)).save(out + f".{os.getpid()}.png"); os.replace(out + f".{os.getpid()}.png", out)
    return out


SOFT = ("lawn", "wildgrass", "soil")
WEATHER = ("stucco", "smooth", "concrete", "castcrete", "tilebrick", "metal", "plastic", "corrugated", "shutter", "tile", "granite", "slab", "crazy", "rusted", "wood")       # surfaces that show what stands above and below them
GROUND = ("concrete", "castcrete", "slab", "roadconc", "asphalt", "pavers", "brickpave", "crazy")                                                   # poured or laid floors
MASONRY = ("stucco", "smooth", "concrete", "castcrete", "tilebrick")


class Point:
    """What a material knows about the spot it is seen at."""

    def __init__(self, n):
        self.n = n; geo = n.nt.nodes.new("ShaderNodeNewGeometry"); self.pos, self.nrm = geo.outputs["Position"], geo.outputs["Normal"]
        self.P, self.N = self.split(self.pos), self.split(self.nrm); self.flat = n.ramp(n.math("ABSOLUTE", self.N[2]), 0.55, 0.85); self.wall = n.math("SUBTRACT", 1.0, self.flat); self.top = n.ramp(self.N[2], 0.6, 0.95)

    def split(self, v):
        s = self.n.nt.nodes.new("ShaderNodeSeparateXYZ"); self.n.put(s.inputs[0], v); return s.outputs[:]

    def join(self, x, y, z):
        c = self.n.nt.nodes.new("ShaderNodeCombineXYZ"); [self.n.put(c.inputs[i], v) for i, v in enumerate((x, y, z))]; return c.outputs[0]

    def vec(self, op, a, b=None):
        q = self.n.nt.nodes.new("ShaderNodeVectorMath"); q.operation = op; self.n.put(q.inputs[0], a)
        if b is not None: self.n.put(q.inputs["Scale"] if op == "SCALE" else q.inputs[1], b)
        return q.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH") else q.outputs[0]

    def off(self, d):
        """A point `d` metres in front of the surface."""
        return self.vec("ADD", self.pos, self.vec("SCALE", self.nrm, d))

    def ray(self, start, way, length):
        """(hit, distance or `length`) of the first thing in that direction."""
        if isinstance(way, tuple): way = self.vec("ADD", way, self.vec("SCALE", self.nrm, 1e-6))          # Cycles reads the direction only from a link
        r = self.n.nt.nodes.new("ShaderNodeRaycast"); self.n.put(r.inputs[0], start); self.n.put(r.inputs[1], way); r.inputs[2].default_value = length
        return r.outputs["Is Hit"], self.n.math("ADD", self.n.math("MULTIPLY", r.outputs["Is Hit"], r.outputs["Hit Distance"]), self.n.math("MULTIPLY", self.n.math("SUBTRACT", 1.0, r.outputs["Is Hit"]), length)), r.outputs["Hit Normal"]

    def chance(self, v, dims="3D"):
        """Random number and random colour that belong to a vector."""
        w = self.n.nt.nodes.new("ShaderNodeTexWhiteNoise"); w.noise_dimensions = dims; self.n.put(w.inputs[0], v); return w.outputs[0], w.outputs[1]


def _untiled(n, p, path, v, color=True):
    """A scan without a visible repeat: laid out twice in irregular cells, each cell with another part of the scan, and one layout hides the seams of the other."""
    def layer(shift, size):
        w = p.vec("ADD", p.vec("SCALE", v, size), shift); a, b = (n.nt.nodes.new("ShaderNodeTexVoronoi") for _ in range(2)); b.feature = "DISTANCE_TO_EDGE"
        for q in (a, b): q.voronoi_dimensions = "3D"; n.put(q.inputs["Vector"], w); q.inputs["Scale"].default_value = 1.0
        return p.vec("ADD", v, p.vec("SCALE", a.outputs["Color"], 7.31)), b.outputs["Distance"]
    key = id(n), "cells"
    if not hasattr(n, "cells"): n.cells = layer((0.0, 0.0, 0.0), 1.25), layer((3.7, 8.1, 5.3), 1.1)
    (va, da), (vb, db) = n.cells; share = n.ramp(da, 0.02, 0.14)
    return n.mix(share, n.image(path, vb, color), n.image(path, va, color))


def _glazing(n, p, b, s, base, lo, hi):
    """Panes: each one sits a little differently in its frame, so each reflects another piece of the sky. Four short rays to the bars tell the panes apart."""
    fam = s["family"]; side = p.vec("NORMALIZE", p.vec("CROSS_PRODUCT", p.nrm, (0.0, 0.0, 1.0))); front = p.off(0.014); up = (0.0, 0.0, 1.0)
    d = [p.ray(front, w, 1.6)[1] for w in (side, p.vec("SCALE", side, -1.0), up, (0.0, 0.0, -1.0))]
    mid = p.vec("ADD", p.pos, p.vec("ADD", p.vec("SCALE", side, n.math("MULTIPLY", n.math("SUBTRACT", d[0], d[1]), 0.5)), p.vec("SCALE", up, n.math("MULTIPLY", n.math("SUBTRACT", d[2], d[3]), 0.5))))
    r = n.nt.nodes.new("ShaderNodeVectorMath"); r.operation = "SNAP"; n.put(r.inputs[0], mid); r.inputs[1].default_value = (0.11, 0.11, 0.11); one, many = p.chance(r.outputs[0]); a, c, e = p.split(many)
    edge = n.math("MINIMUM", n.math("MINIMUM", d[0], d[1]), n.math("MINIMUM", d[2], d[3])); rim = n.math("MULTIPLY", n.ramp(edge, 0.055, 0.0), n.ramp(n.noise(p.pos, 9.0, 4.0), 0.3, 0.7))
    # tilt of the pane in the frame, and waves in the sheet itself
    lean = p.vec("SCALE", p.vec("SUBTRACT", many, (0.5, 0.5, 0.5)), {"mirror": 0.016, "pane": 0.05}.get(fam, 0.03)); wav = n("Bump", i_Strength=1.0, i_Distance=1.0, i_Height=n.math("MULTIPLY", n.noise(p.pos, 2.1, 2.0), 0.0012 if fam == "mirror" else 0.0018))
    n.put(b.inputs["Normal"], p.vec("NORMALIZE", p.vec("ADD", wav.outputs[0], lean)))
    dust = n.math("ADD", n.ramp(n.noise(p.pos, 6.0, 5.0), 0.35, 0.8, lo, hi), n.math("MULTIPLY", rim, 0.25)); grey = (0.30, 0.285, 0.26, 1)
    if fam == "mirror": n.put(b.inputs["Base Color"], n.mix(n.math("MULTIPLY", rim, 0.4), n.mix(1.0, base, n.mix(one, (0.90, 0.92, 0.94, 1), (1.04, 1.03, 1.0, 1)), "MULTIPLY"), grey)); b.inputs["Metallic"].default_value = 0.92; n.put(b.inputs["Roughness"], dust); return
    if fam == "pane":       # light comes back from behind the figured glass, the sky from its front
        tone = n.mix(one, (0.80, 0.81, 0.82, 1), (1.12, 1.11, 1.08, 1)); col = n.mix(1.0, base, tone, "MULTIPLY"); col = n.mix(1.0, col, n.mix(n.noise(p.pos, 3.0, 4.0), (0.88, 0.87, 0.85, 1), (1.08, 1.08, 1.08, 1)), "MULTIPLY")
        fold = n.math("MULTIPLY", n.ramp(n.noise(n.scale(p.pos, (16.0, 16.0, 0.5)), 1.0, 2.0), 0.3, 0.7), n.ramp(e, 0.72, 0.74)); col = n.mix(n.math("MULTIPLY", fold, 0.35), col, n.mix(0.5, col, (0.05, 0.05, 0.05, 1)))
        n.put(b.inputs["Base Color"], n.mix(n.math("MULTIPLY", rim, 0.55 * min(1.0, s.get("dirt", 0.5) * 1.4)), col, (0.13, 0.115, 0.09, 1))); n.put(b.inputs["Roughness"], n.math("ADD", 0.42, n.math("MULTIPLY", a, 0.2)))
        b.inputs["Coat Weight"].default_value = 0.75; b.inputs["Coat IOR"].default_value = 1.5; n.put(b.inputs["Coat Roughness"], n.math("ADD", dust, -0.08, clamp=True)); n.put(b.inputs["Coat Normal"], b.inputs["Normal"].links[0].from_socket); return
    # clear glass before a room: mostly dark, now and then a curtain or paper
    fl = n.nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "FLOOR"; n.put(fl.inputs[0], n.scale(p.pos, (0.9, 0.9, 0.32))); room = p.chance(fl.outputs[0])[0]
    light = tuple(min(1.0, c * 3 + 0.02) for c in base[:3]) + (1,); col = n.mix(n.math("MULTIPLY", room, 0.55), base, light); fold = n.ramp(n.noise(n.scale(p.pos, (15.0, 15.0, 0.4)), 1.0, 2.0), 0.25, 0.75, 0.5, 1.0)
    if max(base[:3]) < 0.06: cloth = n.mix(1.0, n.mix(c, (0.11, 0.115, 0.12, 1), (0.17, 0.155, 0.13, 1)), fold, "MULTIPLY"); col = n.mix(n.math("MULTIPLY", n.ramp(room, 0.80, 0.81), 0.75), col, cloth)
    col = n.mix(1.0, col, n.mix(one, (0.72, 0.74, 0.76, 1), (1.25, 1.22, 1.18, 1)), "MULTIPLY"); n.put(b.inputs["Base Color"], n.mix(n.math("MULTIPLY", rim, 0.5), col, grey)); n.put(b.inputs["Roughness"], dust)
    b.inputs["Specular IOR Level"].default_value = 0.65; b.inputs["Coat Weight"].default_value = 0.6; b.inputs["Coat Roughness"].default_value = 0.02


def _cracks(n, p, size, width, seed=0.0):
    """Lines of a crazed surface, 1 in their middle. Two octaves of shifting keep them from looking like a honeycomb."""
    w = p.vec("ADD", p.vec("ADD", p.pos, (seed, seed * 0.7, seed * 1.3)), p.vec("SCALE", p.vec("SUBTRACT", n.nt.nodes.new("ShaderNodeTexNoise").outputs[1], (0.5, 0.5, 0.5)), size * 0.55)); q = [x for x in n.nt.nodes if x.type == "TEX_NOISE"][-1]; q.inputs["Scale"].default_value = 1.3 / size; q.inputs["Detail"].default_value = 7.0; q.inputs["Roughness"].default_value = 0.52; n.put(q.inputs["Vector"], p.pos)
    v = n.nt.nodes.new("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"; n.put(v.inputs["Vector"], w); v.inputs["Scale"].default_value = 1.0 / size
    return n.ramp(n.math("MULTIPLY", v.outputs["Distance"], size), width, width * 0.35)


# Finishes of rooms. Rain never runs down these walls, so they have streaks only where a material asks for them.
INDOOR = ("somin_", "cafe_", "ri_", "entr_", "libin_", "food_", "drink_", "utc_", "hall_", "toy_", "cl_")


def cycles(name):
    s = SPEC[name]; fam = s["family"]; F = {**FAMILY[fam], **{k: v for k, v in s.items() if k in ("tex", "m", "keep", "var", "rough", "relief", "metallic")}}
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = N(nt)
    b = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    base = lin(s["color"]); dirt, streak = (min(1.0, 1.25 * v ** 1.5) for v in (s.get("dirt", 0.5), s.get("streak", 0.0 if name.startswith(INDOOR) else 0.45))); lo, hi = F["rough"]; inside_ = name.startswith(INDOOR)
    if fam == "image":
        t = n.image(s["image"], nt.nodes.new("ShaderNodeUVMap").outputs[0], box=False)
        n.put(b.inputs["Base Color"], n.mix(1.0, t, base, "MULTIPLY")); g = s.get("roughness", 0.5)
        if g > 0.2 or s.get("power"): b.inputs["Roughness"].default_value = g
        else:       # varnish and polish: a dull film where people walk, and boards that are not quite level, stretch every reflection
            at = Point(n).pos; film = n.ramp(n.noise(at, 0.55, 5.0, 0.6), 0.38, 0.66); n.put(b.inputs["Roughness"], n.math("ADD", n.math("MULTIPLY_ADD", film, 0.075, g * 0.9), n.math("MULTIPLY", n.ramp(n.noise(at, 9.0, 5.0, 0.7), 0.45, 0.7), 0.06)))
            n.put(b.inputs["Normal"], n("Bump", i_Strength=1.0, i_Distance=1.0, i_Height=n.math("ADD", n.math("MULTIPLY", n.noise(at, 1.1, 2.0), 0.0016), n.math("MULTIPLY", n.noise(n.scale(at, (1.0, 1.0, 1.0)), 9.0, 2.0), 0.00022))))
        if s.get("power"): n.put(b.inputs["Emission Color"], t); b.inputs["Emission Strength"].default_value = s["power"]
        return m
    if fam == "light":
        b.inputs["Base Color"].default_value = base; b.inputs["Emission Color"].default_value = base; b.inputs["Emission Strength"].default_value = s.get("power", 1.0)
        return m
    p = Point(n); pos, P = p.pos, p.P
    if fam == "clear":
        wav = n.noise(pos, 0.7, 2.0); n.put(b.inputs["Normal"], n("Bump", i_Strength=0.05, i_Distance=0.02, i_Height=wav)); n.put(b.inputs["Roughness"], n.ramp(n.noise(pos, 6.0, 5.0), 0.35, 0.8, lo, hi + 0.06))
        b.inputs["Base Color"].default_value = base; b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.45; m.use_backface_culling = False
        return m
    if fam in ("glass", "mirror", "pane"): _glazing(n, p, b, s, base, lo, hi); _plain_bounce(n, b.outputs[0], out, base, 0.35 if fam == "mirror" else 1.0); return m

    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"; uv = uv.outputs[0]
    big = n.noise(pos, 0.13, 5.0, 0.6); mid = n.noise(pos, 1.1, 6.0, 0.62); fine = n.noise(pos, 7.0, 6.0, 0.68)
    brown, soot, green = (0.105, 0.082, 0.056, 1), (0.034, 0.033, 0.029, 1), (0.050, 0.050, 0.035, 1); times = lambda c, lo_, hi_, f: n.mix(1.0, c, n.mix(f, lo_, hi_), "MULTIPLY")
    poured = fam in GROUND or fam == "paint"; col, height, rough = base, None, None; lifts = []          # lifts: heights in metres, added up at the end
    # ---------------------------------------------- the scan
    if F.get("tex"):
        T = assets.texture(F["tex"]); laid = F["tex"] in STONES or fam in ("corrugated", "rusted", "shutter", "wood", "woodfloor"); v = uv if laid else n.scale(pos, 1.0 / F["m"])
        take = (lambda path, color=True: n.image(path, v, color, box=False)) if laid else (lambda path, color=True: _untiled(n, p, path, v, color))
        diff = take(T["diff"]); mean = _mean(T["diff"]); unit = n.mix(1.0, diff, tuple(1.0 / max(c, 1e-3) for c in mean) + (1,), "MULTIPLY")          # scan with its average taken out
        bw = nt.nodes.new("ShaderNodeRGBToBW"); n.put(bw.inputs[0], unit); det = n.mix(F["keep"], bw.outputs[0], unit); col = n.mix(1.0, base, n.mix(F["var"], (1, 1, 1, 1), det), "MULTIPLY")
        arm = take(T.get("rough") or T["arm"], False)
        if "rough" not in T: arm = _part(n, arm, 1)
        rough = n.ramp(arm, 0.2, 0.95, lo, hi, False)
        if "disp" in T: lifts.append(n.math("MULTIPLY", take(T["disp"], False), F["relief"] / 1000.0))
    else:
        rough = n.ramp(n.noise(pos, 9.0, 5.0), 0.25, 0.8, lo, hi); col = n.mix(0.10, base, n.mix(mid, (0.55, 0.53, 0.5, 1), (1, 1, 1, 1)), "MULTIPLY")
    # ---------------------------------------------- every stone and tile its own tone, gloss and tilt
    if F.get("tex") in STONES:
        i = nt.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(_stones(F["tex"]), check_existing=True); i.image.colorspace_settings.name = "Non-Color"; i.interpolation = "Closest"; n.put(i.inputs["Vector"], uv)
        cx, cy, joint = (_part(n, i.outputs[0], k) for k in range(3)); U = p.split(uv); w = [n.math("ADD", n.math("ROUND", n.math("SUBTRACT", U[k], c)), c) for k, c in ((0, cx), (1, cy))]; one, many = p.chance(p.join(*w, 0.0)); r = p.split(many)
        loose = fam in ("pavers", "brickpave", "crazy"); k = {"pavers": 0.15, "brickpave": 0.16, "crazy": 0.13, "tilebrick": 0.13, "granite": 0.10}.get(fam, 0.05)
        col = times(col, (1 - k, 1 - k, 1 - k, 1), (1 + k, 1 + k, 1 + k, 1), one)
        if fam == "pavers": col = n.mix(n.math("MULTIPLY", n.ramp(r[2], 0.55, 0.75), 0.30), col, n.mix(1.0, col, (1.12, 0.95, 0.90, 1), "MULTIPLY"))          # some of the stones are reddish
        rough = n.math("ADD", rough, n.math("MULTIPLY", n.math("SUBTRACT", r[0], 0.5), 0.10 if loose else 0.07)); tilt = {"pavers": 0.030, "brickpave": 0.02, "crazy": 0.02, "tilebrick": 0.022}.get(fam, 0.0022) * F["m"]
        lifts.append(n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", U[0], w[0]), n.math("SUBTRACT", r[0], 0.5)), n.math("MULTIPLY", n.math("SUBTRACT", U[1], w[1]), n.math("SUBTRACT", r[1], 0.5))), tilt))
        if loose: lifts.append(n.math("MULTIPLY", n.ramp(one, 0.93, 0.95), -0.005)); gap = n.math("MULTIPLY", joint, n.ramp(mid, 0.30, 0.62, 0.35, 0.95)); col = n.mix(gap, col, n.mix(n.ramp(fine, 0.4, 0.62), (0.022, 0.020, 0.017, 1), n.mix(n.ramp(big, 0.5, 0.62), (0.03, 0.028, 0.022, 1), (0.05, 0.062, 0.022, 1))))
        else: col = n.mix(n.math("MULTIPLY", joint, n.ramp(mid, 0.3, 0.7, 0.15, 0.75 * min(1, dirt + 0.2))), col, (0.07, 0.06, 0.048, 1))
    # ---------------------------------------------- slow drift in tone, as on any large painted or poured surface
    k = 0.90 if fam in ("concrete", "roadconc") else 1.0; d_ = 0.012 if inside_ else 0.035; col = times(col, ((1 - d_) * k,) * 3 + (1,), ((1 + d_) * k,) * 3 + (1,), big)
    if fam == "lawn": bare = n.ramp(n.math("ADD", n.math("MULTIPLY", fine, 0.6), n.math("MULTIPLY", mid, 0.4)), 0.38, 0.58); col = n.mix(n.math("MULTIPLY", bare, 0.65), col, n.mix(fine, (0.060, 0.046, 0.032, 1), (0.135, 0.105, 0.072, 1)))          # earth between the tufts; an even green reads as painted cloth in the shade
    if fam == "seam":      # folded sheets, each a little different, with laps, screws and what the rain washes down
        pitch = s.get("pitch", 0.42); U = p.split(uv); ph = n.math("PINGPONG", n.math("DIVIDE", U[0], pitch), 0.5); lifts.append(n.math("MULTIPLY", n.ramp(ph, 0.0, 0.075, 1.0, 0.0), 0.03)); wide = pitch * max(2, round(0.9 / pitch))
        col_no = n.math("FLOOR", n.math("DIVIDE", U[0], wide)); far = n.math("ADD", n.math("DIVIDE", U[1], 5.7), n.math("MULTIPLY", p.chance(p.join(col_no, 0.0, 3.0))[0], 0.12)); one, many = p.chance(p.join(col_no, n.math("FLOOR", far), 1.0)); lap = n.ramp(n.math("PINGPONG", far, 0.5), 0.0025, 0.0005); tilt = p.split(many)[0]
        col = times(col, (0.90, 0.90, 0.89, 1), (1.06, 1.06, 1.05, 1), one); run = n.noise(n.scale(uv, (3.2, 0.16, 1.0)), 1.0, 5.0); thin = n.noise(n.scale(uv, (17.0, 0.35, 1.0)), 1.0, 4.0)
        grime = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", run, 0.65), n.math("MULTIPLY", thin, 0.35)), 0.40, 0.68), 0.75 * dirt); col = n.mix(grime, col, n.mix(0.8, col, (0.085, 0.078, 0.066, 1))); col = n.mix(n.math("MULTIPLY", n.ramp(ph, 0.075, 0.14, 1.0, 0.0), 0.40 * min(1, 0.5 + dirt)), col, (0.09, 0.088, 0.08, 1))
        col = n.mix(n.math("MULTIPLY", lap, 0.55), col, (0.07, 0.065, 0.058, 1)); screw = n.math("MULTIPLY", n.ramp(n.math("PINGPONG", n.math("DIVIDE", U[1], 1.15), 0.5), 0.010, 0.006), n.ramp(ph, 0.022, 0.014)); col = n.mix(n.math("MULTIPLY", screw, 0.6), col, n.mix(tilt, (0.10, 0.09, 0.08, 1), (0.16, 0.07, 0.03, 1)))
        lifts.append(n.math("MULTIPLY", n.noise(n.scale(uv, (1.4, 0.5, 1.0)), 1.0, 2.0), 0.006)); rough = n.math("ADD", rough, n.math("MULTIPLY", grime, 0.35)); b.inputs["Coat Weight"].default_value = 0.10; b.inputs["Coat Roughness"].default_value = 0.25
    if fam == "roadconc":      # cast bays with dark joints, each bay a little different
        j, j2 = s.get("joint", 4.5), s.get("joint2", 3.0); ln = None
        for ax, w in ((0, j), (1, j2)):
            d = n.math("ADD", n.math("PINGPONG", n.math("DIVIDE", P[ax], w), 0.5), n.math("MULTIPLY", n.math("SUBTRACT", fine, 0.5), 0.004)); l = n.ramp(n.math("MULTIPLY", d, w), 0.006, 0.028, 1.0, 0.0); near = n.ramp(n.math("MULTIPLY", d, w), 0.35, 0.0); ln, rim = (l, near) if ln is None else (n.math("MAXIMUM", ln, l), n.math("MAXIMUM", rim, near))
        fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "FLOOR"; n.put(fl.inputs[0], n.scale(pos, (1 / j, 1 / j2, 0.0)))
        col = times(col, (0.72, 0.71, 0.69, 1), (1.14, 1.14, 1.12, 1), p.chance(fl.outputs[0])[0]); col = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", rim, n.ramp(mid, 0.35, 0.65)), 0.45), col, (0.07, 0.065, 0.055, 1)); col = n.mix(n.math("MULTIPLY", ln, 0.85), col, (0.032, 0.030, 0.027, 1)); lifts.append(n.math("MULTIPLY", ln, -0.008))
    # ---------------------------------------------- floors: mould, ochre dust, wheel marks, oil, cracks
    if poured and fam != "tile":
        k = min(1.0, 0.35 + dirt) * {"asphalt": 0.40, "paint": 0.35, "slab": 0.8, "pavers": 0.6, "brickpave": 0.6, "castcrete": 0.5, "crazy": 0.5}.get(fam, 1.0); on = p.top; hard = fam in ("concrete", "roadconc", "slab")
        if fam in ("asphalt", "roadconc", "slab", "paint", "concrete"):    # seen on a large aerial scan
            marks = _soft(assets.texture("aerial_asphalt_01")["diff"]); a = n.image(marks, n.scale(pos, 1 / 30.0)); am = _mean(marks); au = n.mix(1.0, a, tuple(1.0 / c for c in am) + (1,), "MULTIPLY"); col = n.mix(n.math("MULTIPLY", on, {"asphalt": 0.5, "roadconc": 0.35, "concrete": 0.3}.get(fam, 0.15)), col, n.mix(1.0, col, au, "MULTIPLY"))
        rag = n.math("MULTIPLY", n.math("SUBTRACT", fine, 0.5), 0.30); patch = n.math("ADD", n.noise(pos, 0.42, 5.0, 0.58, 0.6), rag); spread = n.math("ADD", n.noise(p.vec("ADD", pos, (31.0, 17.0, 5.0)), 0.30, 5.0, 0.6, 0.9), rag)
        mould = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(patch, 0.52, 0.72), on), 0.26 * k); dust = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(spread, 0.50, 0.72), on), 0.28 * k)
        col = n.mix(dust, col, n.mix(1.0, col, (1.06, 0.89, 0.66, 1) if hard else (1.10, 0.97, 0.80, 1), "MULTIPLY")); col = n.mix(mould, col, n.mix(0.82, col, (0.075, 0.068, 0.054, 1)))
        pale = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(n.noise(p.vec("ADD", pos, (7.0, 3.0, 0.0)), 1.7, 8.0, 0.72, 1.4), 0.47 if fam == "asphalt" else 0.55, 0.72), on), 0.22 if fam == "asphalt" else 0.08); col = n.mix(pale, col, n.mix(1.0, col, (1.55, 1.52, 1.45, 1) if fam == "asphalt" else (1.22, 1.21, 1.18, 1), "MULTIPLY"))          # scuffed and dusty
        q = nt.nodes.new("ShaderNodeTexVoronoi"); n.put(q.inputs["Vector"], p.vec("ADD", pos, p.vec("SCALE", p.join(fine, mid, 0.0), 0.12))); q.inputs["Scale"].default_value = 0.9; rnd = p.split(q.outputs["Color"]); drop = n.math("MULTIPLY", n.ramp(n.math("DIVIDE", q.outputs["Distance"], n.math("MULTIPLY_ADD", n.math("POWER", rnd[0], 3.0), 0.16, 0.012)), 1.0, 0.55), n.ramp(rnd[1], 0.62, 0.66)); col = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", drop, on), 0.62 * k), col, (0.030, 0.028, 0.025, 1))
        rough = n.math("SUBTRACT", rough, n.math("MULTIPLY", n.math("ADD", mould, n.math("MULTIPLY", n.math("MULTIPLY", drop, on), 0.6)), 0.18))
        if hard or fam == "asphalt": cr = n.math("MULTIPLY", n.math("MULTIPLY", _cracks(n, p, 3.8, 0.0045), n.ramp(n.noise(pos, 0.17, 2.0), 0.53, 0.58)), on); col = n.mix(n.math("MULTIPLY", cr, 0.8), col, (0.030, 0.029, 0.022, 1)); lifts.append(n.math("MULTIPLY", cr, -0.004))
        lifts.append(n.math("MULTIPLY", n.math("MULTIPLY", n.noise(pos, 0.9, 3.0), on), 0.010))          # no floor is level
    if fam == "paint":      # wear shows the road through the marking
        wear = n.ramp(n.noise(pos, 7.0, 8.0, 0.72), 0.44, 0.60, 0.0, 1.0); col = n.mix(n.math("MULTIPLY", wear, s.get("wear", 0.55)), col, (0.085, 0.083, 0.08, 1))
    # ---------------------------------------------- weather: what drips from above, splashes from below and grows where it stays wet
    edged = os.environ.get("NEU_BEVEL") != "0" and fam in ("stucco", "smooth", "concrete", "castcrete", "metal", "steel", "wood", "plastic"); chip = None
    if dirt > 0 and fam in WEATHER:
        sky = n.math("SUBTRACT", 1.0, p.ray(p.off(0.40), p.vec("NORMALIZE", p.vec("ADD", (0.0, 0.0, 1.0), p.vec("SCALE", p.nrm, 0.65))), 14.0)[0]); wet = n.math("MULTIPLY_ADD", sky, 0.85, 0.15)
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 2; ao.inputs["Distance"].default_value = 0.30; crev = n.math("MULTIPLY", n.ramp(ao.outputs["AO"], 0.80, 0.25), n.ramp(mid, 0.25, 0.7, 0.35, 1.0)); col = n.mix(n.math("MULTIPLY", crev, 0.70 * dirt), col, n.mix(0.8, col, (0.055, 0.048, 0.038, 1)))
        if fam in MASONRY and not inside_:    # patches that were painted again later
            u = p.vec("DOT_PRODUCT", pos, (0.93, 0.37, 0.0)); iu = n.math("FLOOR", n.math("DIVIDE", u, 3.1)); iz = n.math("FLOOR", n.math("ADD", n.math("DIVIDE", P[2], 2.3), n.math("MULTIPLY", iu, 0.37))); one, many = p.chance(p.join(iu, iz, 11.0)); r = p.split(many)
            fu, fz = n.math("FRACT", n.math("DIVIDE", u, 3.1)), n.math("FRACT", n.math("ADD", n.math("DIVIDE", P[2], 2.3), n.math("MULTIPLY", iu, 0.37))); wob = n.math("MULTIPLY", n.math("SUBTRACT", fine, 0.5), 0.05); inside = n.ramp(n.math("SUBTRACT", n.math("ABSOLUTE", n.math("SUBTRACT", fu, 0.5)), n.math("ADD", n.math("MULTIPLY_ADD", r[0], 0.3, 0.12), wob)), 0.008, 0.0); inside = n.math("MULTIPLY", inside, n.ramp(n.math("SUBTRACT", n.math("ABSOLUTE", n.math("SUBTRACT", fz, 0.5)), n.math("ADD", n.math("MULTIPLY_ADD", r[1], 0.3, 0.12), wob)), 0.012, 0.0))
            col = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", n.math("MULTIPLY", inside, n.ramp(one, 0.88, 0.89)), p.wall), 0.9), col, n.mix(1.0, col, n.mix(r[2], (0.93, 0.932, 0.94, 1), (1.05, 1.05, 1.04, 1)), "MULTIPLY"))
        over, gap, _ = p.ray(p.off(0.03), (0.0, 0.0, 1.0), 3.2); under, low, _ = p.ray(p.off(0.03), (0.0, 0.0, -1.0), 0.9); inner, rise, _ = p.ray(p.off(-0.012), (0.0, 0.0, 1.0), 1.4)
        def runs(source, reach, a, z, seed):        # streaks that all start at the height `source`; `reach` is how far below it this spot lies
            v = p.join(n.math("ADD", P[0], seed), P[1], n.math("MULTIPLY", source, 3.0)); wide, thin, long = n.noise(v, 2.6, 3.0), n.noise(v, 15.0, 4.0, 0.65), n.noise(v, 6.5, 2.0); L = n.ramp(long, 0.30, 0.74, a, z)
            return n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", wide, 0.45), n.math("MULTIPLY", thin, 0.55)), 0.40, 0.60), n.math("SUBTRACT", 1.0, n.math("SMOOTH_MIN", n.math("DIVIDE", reach, L), 1.0, 0.3))), n.ramp(fine, 0.25, 0.6, 0.55, 1.0))
        if streak > 0:
            drip = n.math("MULTIPLY", n.math("MULTIPLY", over, runs(n.math("ADD", P[2], gap), gap, 0.15, 2.3, 0.0)), n.math("MULTIPLY", p.wall, wet)); col = n.mix(n.math("MULTIPLY", drip, min(1.0, 1.5 * streak)), col, n.mix(0.80, col, (0.050, 0.046, 0.038, 1)))
            veil = n.ramp(n.noise(n.scale(pos, (1.7, 1.7, 0.10)), 1.0, 5.0, 0.6), 0.44, 0.72); col = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", veil, n.math("MULTIPLY", p.wall, wet)), 0.60 * streak), col, n.mix(0.55, col, (0.09, 0.078, 0.062, 1)))
            open_edge = n.math("MULTIPLY", n.math("MULTIPLY", inner, n.math("SUBTRACT", 1.0, over)), n.math("MULTIPLY", p.wall, sky)); alga = n.math("MULTIPLY", open_edge, n.math("MAXIMUM", runs(n.math("ADD", P[2], rise), rise, 0.10, 1.3, 9.0), n.math("MULTIPLY", n.ramp(rise, 0.09, 0.0), n.ramp(mid, 0.38, 0.62, 0.0, 0.85 if fam in ("castcrete", "concrete") else 0.40)))); col = n.mix(n.math("MULTIPLY", alga, min(1.0, (1.8 if fam in ("castcrete", "concrete") else 1.1) * (0.4 * streak + 0.6 * dirt))), col, n.mix(n.ramp(mid, 0.4, 0.6), soot, green))
        if s.get("base", 0.0) > -50:
            broad = p.ray(p.off(0.45), (0.0, 0.0, -1.0), 1.3)[0]; close = n.math("MULTIPLY", under, p.wall); some = n.ramp(fine, 0.2, 0.65, 0.45, 1.0)          # is it the ground down there, or only a ledge?
            foot = n.math("MULTIPLY", n.math("MULTIPLY", close, broad), n.ramp(n.math("ADD", low, n.math("MULTIPLY", n.math("SUBTRACT", mid, 0.5), 1.1)), 0.55, 0.0)); col = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", foot, some), n.math("MULTIPLY", wet, min(1.0, (1.8 if fam == "metal" else 1.35) * dirt))), col, n.mix(n.ramp(mid, 0.42, 0.6), brown, (0.05, 0.047, 0.036, 1)))
            line = n.math("MULTIPLY", n.math("MULTIPLY", close, n.math("SUBTRACT", 1.0, broad)), n.math("MULTIPLY", n.ramp(n.math("ADD", low, n.math("MULTIPLY", n.math("SUBTRACT", fine, 0.5), 0.12)), 0.13, 0.0), n.ramp(n.noise(pos, 0.75, 3.0), 0.48, 0.60))); col = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", line, some), n.math("MULTIPLY", wet, min(1.0, 0.6 * dirt))), col, (0.055, 0.053, 0.048, 1))          # splashes on a ledge leave a thin grey line in places
        # ledges: washed grey and lichen in the open, brown dust under a roof
        if fam not in GROUND[2:] and fam not in ("tile", "granite"):
            lie = n.math("MULTIPLY", p.top, n.ramp(n.math("ADD", n.math("MULTIPLY", mid, 0.7), n.math("MULTIPLY", fine, 0.3)), 0.38, 0.62)); col = n.mix(n.math("MULTIPLY", lie, (0.35 if fam == "concrete" else 0.75) * dirt), col, n.mix(sky, (0.21, 0.175, 0.125, 1), n.mix(n.ramp(fine, 0.4, 0.6), (0.075, 0.072, 0.055, 1), (0.15, 0.14, 0.11, 1))))
        rough = n.math("ADD", rough, n.math("MULTIPLY", crev, 0.15))
    if fam in ("stucco", "smooth") and dirt > 0: hair = n.math("MULTIPLY", n.math("MULTIPLY", _cracks(n, p, 1.5, 0.0022, 40.0), n.ramp(n.noise(p.vec("ADD", pos, (50.0, 0.0, 0.0)), 0.33, 3.0), 0.55, 0.60)), p.wall); col = n.mix(n.math("MULTIPLY", hair, min(0.75, 1.1 * dirt)), col, n.mix(0.75, col, (0.06, 0.052, 0.042, 1)))
    if fam in MASONRY: lifts.append(n.math("ADD", n.math("MULTIPLY", n.noise(pos, 1.25, 3.0, 0.5), 0.0045), n.math("MULTIPLY", n.noise(pos, 210.0, 2.0), 0.00022)))          # trowel and roller
    if fam in ("metal", "plastic"): lifts.append(n.math("MULTIPLY", n.noise(pos, 5.0, 2.0), 0.0007))
    # ---------------------------------------------- rounded, knocked and rubbed edges
    bent = None
    if edged:
        soft = {"metal": 0.0035, "steel": 0.003, "plastic": 0.004, "wood": 0.004}.get(fam, 0.010); bv = nt.nodes.new("ShaderNodeBevel"); bv.samples = 2; bv.inputs["Radius"].default_value = soft; bent = bv.outputs[0]
        if dirt > 0 and fam != "steel":
            rub = n.ramp(p.vec("DOT_PRODUCT", bent, p.nrm), 0.985, 0.90); under_paint = {"metal": n.mix(fine, (0.11, 0.045, 0.02, 1), (0.22, 0.13, 0.085, 1)), "wood": n.mix(0.5, base, (0.55, 0.45, 0.33, 1)), "plastic": n.mix(0.5, base, (0.4, 0.4, 0.4, 1))}.get(fam, (0.27, 0.25, 0.22, 1))
            col = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", rub, n.ramp(n.noise(pos, 11.0, 5.0, 0.7), 0.52, 0.60)), min(0.9, (1.3 if s.get("rust") else 0.8) * dirt)), col, under_paint)
    if s.get("rust"):
        r = n.ramp(n.noise(pos, 1.6, 8.0, 0.7), 0.62 - 0.25 * s["rust"], 0.72 - 0.2 * s["rust"]); r = n.math("MULTIPLY", r, min(1, s["rust"] * 1.4)); col = n.mix(r, col, n.mix(fine, (0.13, 0.042, 0.016, 1), (0.31, 0.125, 0.045, 1))); rough = n.math("ADD", rough, n.math("MULTIPLY", r, 0.35))
    n.put(b.inputs["Base Color"], col); n.put(b.inputs["Roughness"], n.math("ADD", rough, n.math("MULTIPLY", n.math("SUBTRACT", mid, 0.5), 0.16), clamp=True)); b.inputs["Metallic"].default_value = F.get("metallic", 0.0); shader = b.outputs[0]
    if fam == "fabric":      # daylight comes through; seams and slack show as waves
        b.inputs["Specular IOR Level"].default_value = 0.35; tr = nt.nodes.new("ShaderNodeBsdfTranslucent"); n.put(tr.inputs[0], n.mix(0.5, col, n.mix(1.0, col, (1.0, 0.97, 0.90, 1), "MULTIPLY"))); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.52
        nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); shader = mx.outputs[0]; lifts = [n.math("MULTIPLY", n.noise(n.scale(pos, (1.0, 1.0, 0.45)), 2.2, 3.0, 0.5, 0.8), 0.022), n.math("MULTIPLY", n.noise(pos, 9.0, 2.0), 0.0022)]
    if lifts:
        height = lifts[0]
        for q in lifts[1:]: height = n.math("ADD", height, q)
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.0; bump.inputs["Distance"].default_value = 1.0; n.put(bump.inputs["Height"], height)
        if bent: n.put(bump.inputs["Normal"], bent)
        n.put(b.inputs["Normal"], bump.outputs[0])
        if fam == "fabric": n.put(tr.inputs["Normal"], bump.outputs[0])
    elif bent: n.put(b.inputs["Normal"], bent)
    if fam == "fabric": nt.links.new(shader, out.inputs[0]); return m          # the shade below a tent is bright because of what comes through
    _plain_bounce(n, shader, out, base if fam not in SOFT else tuple(c * 0.75 for c in base[:3]) + (1,), 0.93)
    return m


def _part(n, color, k):
    s = n.nt.nodes.new("ShaderNodeSeparateColor"); n.put(s.inputs[0], color); return s.outputs[k]


def _plain_bounce(n, shader, out, base, share):
    """Light that has been scattered once does not show detail any more. It gets the plain colour, which saves most of the work of these materials."""
    lp = n.nt.nodes.new("ShaderNodeLightPath"); d = n.nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = tuple(c * share for c in base[:3]) + (1,); mx = n.nt.nodes.new("ShaderNodeMixShader")
    for a, z in ((lp.outputs["Is Diffuse Ray"], mx.inputs[0]), (shader, mx.inputs[1]), (d.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])): n.nt.links.new(a, z)


# ------------------------------------------------------------------ web
PREFIX = {"glass": "GLASS_", "mirror": "GLASS_", "clear": "GLASS_", "light": "LAMP_"}


def _linear(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def _web_maps(fam, F, cache={}):
    """1k colour (scan variation in grey or in its own colour), normal and occlusion-roughness-metal maps, and the mean of the first."""
    keep = F["keep"]; key = (F["tex"], keep, tuple(F["rough"]))
    if key not in cache:
        T = assets.texture(F["tex"]); size = (1024, 1024)
        a = np.asarray(Image.open(T["diff"]).convert("RGB").resize(size, Image.LANCZOS), np.float32) / 255
        from scipy.ndimage import gaussian_filter
        g = a / a.mean((0, 1)); broad = gaussian_filter(g.mean(2), 42, mode="wrap")[..., None]; g = g / broad ** 0.95; l = g.mean(2, keepdims=True)      # large stains would show the repeat; the baked wear brings its own
        d = 1 + (l * (1 - keep) + g * keep - 1) * F["var"]
        d = np.clip(d * np.clip(1 / np.percentile(d, 98), 0.55, 0.96), 0, 1)           # as bright as the scan's contrast allows
        tag = f"{F['tex']}_{int(keep * 100)}"
        alb = os.path.join(TEX, tag + "_web.jpg"); Image.fromarray((d * 255).astype(np.uint8)).save(alb, quality=88)
        nor = os.path.join(TEX, F["tex"] + "_nweb.jpg"); Image.open(T["nor"]).convert("RGB").resize(size, Image.LANCZOS).save(nor, quality=88)
        r = np.asarray(Image.open(T.get("rough") or T["arm"]).convert("RGB").resize(size, Image.LANCZOS), np.float32) / 255
        r = r[:, :, 0] if "rough" in T else r[:, :, 1]
        lo, hi = F["rough"]; r = lo + (hi - lo) * np.clip((r - 0.2) / 0.75, 0, 1)
        orm = os.path.join(TEX, tag + "_orm.jpg"); Image.fromarray((np.dstack([np.ones_like(r), r, np.zeros_like(r)]) * 255).astype(np.uint8)).save(orm, quality=84)
        cache[key] = alb, nor, orm, _linear(d).mean((0, 1))
    return cache[key]


def shared(name):
    """Name of the web material that a surface shares with its family, and the colour (linear) that its vertices carry."""
    s = SPEC[name]; fam = s["family"]; own = {k: s[k] for k in ("tex", "m", "keep", "var", "rough", "relief") if k in s and s[k] != FAMILY[fam].get(k)}
    if fam in OWN: return PREFIX.get(fam, "") + name, (1.0, 1.0, 1.0)
    F = {**FAMILY[fam], **own}; own.pop("m", None); key = fam + "".join(f"-{k}{v}" for k, v in sorted(own.items())).replace("(", "").replace(")", "").replace(", ", "-").replace(".", "")
    c = np.array(lin(s["color"])[:3]); mean = _web_maps(fam, F)[3] if F.get("tex") else np.full(3, 0.80 if fam == "seam" else 1.0)
    return PREFIX.get(fam, "") + key, tuple(float(v) for v in np.clip(c / mean, 0, 1))


def face_tones(name, faces):
    """Web: a factor for the colour of every face. Panes differ, because no two hang alike or have the same thing behind them."""
    spread = {"glass": 0.45, "pane": 0.13, "mirror": 0.10}.get(SPEC[name]["family"], 0.0)
    return 1 + spread * np.random.default_rng(zlib.crc32(name.encode())).uniform(-1, 1, faces) if spread else np.ones(faces)


def uv_scale(name):
    """Web roofs use a picture with eight ribs; Cycles draws the ribs itself from coordinates in metres."""
    s = SPEC[name]; return 1 / (8 * s.get("pitch", 0.42)) if s["family"] == "seam" else 1.0


def web(name):
    """The material for shared(name)."""
    from surfaces import material
    s = SPEC[name]; fam = s["family"]; F = {**FAMILY[fam], **{k: v for k, v in s.items() if k in ("tex", "m", "keep", "var", "rough", "relief")}}; label = shared(name)[0]; lo, hi = F["rough"]
    if label in bpy.data.materials: return bpy.data.materials[label]
    if fam == "image": return material(label, s["color"], s.get("roughness", 0.5), albedo=s["image"], **({"emit": "#ffffff", "estr": min(1.0, s["power"])} if s.get("power") else {}))
    if fam == "light": return material(label, s["color"], 0.5, emit=s["color"], estr=1.0)
    if fam == "clear": return material(label, "#1f2826", 0.05, alpha=0.22)      # dark, because a pale pane would look milky
    if F.get("tex"): alb, nor, orm, _ = _web_maps(fam, F); return material(label, "#ffffff", albedo=alb, normal=nor, orm=orm)
    if fam == "seam":
        from surfaces import textures
        T = textures(only=("seam",)); orm = os.path.join(TEX, f"seam_orm_{int(500 * (lo + hi))}.png")
        if not os.path.exists(orm): a = np.asarray(Image.open(T["seam_orm"]).convert("RGB"), np.float32).copy(); a[..., 1] += 127.5 * (lo + hi) - a[..., 1].mean(); Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(orm)
        return material(label, "#ffffff", albedo=T["seam"], normal=T["seam_n"], orm=orm)
    return material(label, "#ffffff", (lo + hi) / 2, {"steel": 0.85, "mirror": 0.85}.get(fam, 0.0))


def build(names, mode="cycles"):
    return {k: (cycles if mode == "cycles" else web)(k) for k in names if k in SPEC}


# ------------------------------------------------------------------ shared surfaces; modules add their own with define()
for _n, _f, _c, _o in (
    ("wall", "stucco", "#d9c3ac", {}), ("wall_is", "stucco", "#dfc8a4", {}), ("trim", "stucco", "#e6dccb", dict(streak=0.6)), ("white", "smooth", "#efede6", {}),
    ("red", "tilebrick", "#9a3a2c", {}), ("red_paint", "stucco", "#8f3226", {}), ("soffit", "smooth", "#7a4335", dict(dirt=0.3)),
    ("concrete", "concrete", "#b3aea4", {}), ("concrete_dark", "castcrete", "#77736b", dict(dirt=0.9, streak=0.9)),
    ("blue", "smooth", "#1f4a9e", {}), ("green", "smooth", "#0c7a49", {}), ("green_dark", "metal", "#07603c", {}),
    ("roof_white", "seam", "#e9e7e0", {}), ("roof_teal", "seam", "#56817c", {}), ("roof_grey", "seam", "#77797b", {}), ("roof_blue", "seam", "#27479a", {}), ("roof_brown", "seam", "#5a4740", {}), ("roof_tan", "seam", "#a57c60", {}),
    ("roof_corr", "corrugated", "#9aa09f", {}), ("roof_rust", "rusted", "#b9aea4", {}), ("roof_red", "corrugated", "#8c3b30", dict(rust=0.25)),
    ("glass", "glass", "#10191c", {}), ("glass_blue", "mirror", "#5f86ab", {}), ("glass_clear", "clear", "#ffffff", {}),
    ("metal", "steel", "#b9bcbe", {}), ("iron", "metal", "#cfccc4", {}), ("iron_black", "metal", "#17181a", {}), ("steel_blue", "metal", "#3d6f9e", {}), ("alu", "steel", "#c9cbcc", {}),
    ("grille", "metal", "#cfccc3", {}), ("door", "wood", "#6a4a34", {}), ("floor", "granite", "#b8b2a8", {}), ("terrazzo", "terrazzo", "#cfc4b4", {}),
    ("asphalt", "asphalt", "#55534f", {}), ("road", "roadconc", "#8f8b83", {}), ("paving", "slab", "#a8a297", {}), ("paver", "pavers", "#8e6a5c", {}), ("paver_grey", "pavers", "#8b8780", {}), ("brickpave", "brickpave", "#8d5346", {}),
    ("grass", "lawn", "#6d7a3c", {}), ("wild", "wildgrass", "#6f7a45", {}), ("soil", "soil", "#7d6a50", {}),
    ("paint", "paint", "#dcd9cf", {}), ("yellow", "paint", "#d8a520", {}), ("black", "paint", "#1d1d1d", {}),
    ("copper", "metal", "#b9785a", {}), ("gold", "metal", "#c9902a", {}), ("beige", "stucco", "#dccdb8", {}), ("navy", "smooth", "#253974", {}), ("grey", "smooth", "#bdbec2", {}),
    ("lamp", "light", "#ffe7c0", dict(power=2.0)), ("tent", "fabric", "#ece6d8", {}), ("sign_green", "metal", "#0d5f3a", {}),
    ("flag_blue", "fabric", "#0038a8", {}), ("flag_red", "fabric", "#ce1126", {}), ("flag_white", "fabric", "#f7f7f5", {}), ("flag_green", "fabric", "#0b7a43", {}),
):
    define(_n, _f, _c, **_o)

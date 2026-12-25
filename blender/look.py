"""What every surface looks like, for two renderers from one list of names.

`define(name, family, colour, **options)` registers a surface. `build(names, "cycles")` returns full node materials with
photo-scanned maps, dirt, streaks and worn edges for Blender renders. `build(names, "web")` returns plain textured
materials that survive the trip to glTF. Scans come from polyhaven.com (CC0) through assets.py.
"""
import math
import os

import bpy
import numpy as np
from PIL import Image, ImageFilter

import assets
from kit import TEX, lin

# family -> scan, metres per repeat, how much of the scan's own colour to keep, roughness range, relief in millimetres
FAMILY = {
    "stucco": dict(tex="plastered_wall", m=2.0, keep=0.0, var=0.55, rough=(0.72, 0.95), relief=2.2),
    "smooth": dict(tex="painted_plaster_wall", m=2.0, keep=0.0, var=0.5, rough=(0.55, 0.85), relief=1.0),
    "concrete": dict(tex="dirty_concrete", m=3.0, keep=0.35, var=0.8, rough=(0.7, 0.98), relief=3.5),
    "castcrete": dict(tex="concrete_wall_008", m=2.7, keep=0.25, var=0.9, rough=(0.7, 0.95), relief=2.5),
    "slab": dict(tex="concrete_floor_worn_001", m=3.0, keep=0.2, var=0.9, rough=(0.65, 0.95), relief=1.5),
    "roadconc": dict(tex="concrete_floor_worn_001", m=3.0, keep=0.2, var=1.0, rough=(0.7, 0.98), relief=2.0),
    "asphalt": dict(tex="asphalt_02", m=3.0, keep=0.5, var=1.0, rough=(0.75, 1.0), relief=6.0),
    "pavers": dict(tex="brick_pavement_03", m=2.5, keep=0.55, var=1.0, rough=(0.7, 1.0), relief=8.0),
    "brickpave": dict(tex="red_brick_pavers", m=1.8, keep=0.6, var=1.0, rough=(0.7, 1.0), relief=5.0),
    "crazy": dict(tex="pavement_02", m=2.1, keep=0.35, var=1.0, rough=(0.6, 0.95), relief=8.0),
    "tilebrick": dict(tex="exterior_wall_cladding", m=2.0, keep=0.0, var=0.9, rough=(0.55, 0.9), relief=6.0),
    "seam": dict(tex=None, m=1.0, rough=(0.32, 0.55), relief=0),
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
    "paint": dict(tex="asphalt_02", m=3.0, keep=0.0, var=0.6, rough=(0.6, 0.9), relief=2.0),   # road markings, worn through
    "light": dict(tex=None, rough=(0.4, 0.5)),
    "image": dict(tex=None, rough=(0.45, 0.7)),
    "plain": dict(tex=None, rough=(0.6, 0.8)),
}
SPEC = {}


def define(name, family, color="#ffffff", **opt):
    """Options: dirt, streak, rust (0..1), pitch (metres between ribs), image (path, mapped by UV 0..1), power (light), joint (metres), alpha."""
    assert family in FAMILY, family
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


def cycles(name):
    s = SPEC[name]; fam = s["family"]; F = {**FAMILY[fam], **{k: v for k, v in s.items() if k in ("tex", "m", "keep", "var", "rough", "relief", "metallic")}}
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = N(nt)
    b = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    base = lin(s["color"])
    geo = nt.nodes.new("ShaderNodeNewGeometry"); pos = geo.outputs["Position"]; nrm = geo.outputs["Normal"]
    dirt, streak = s.get("dirt", 0.5), s.get("streak", 0.45)
    lo, hi = F["rough"]
    if fam == "image":
        t = n.image(s["image"], nt.nodes.new("ShaderNodeUVMap").outputs[0], box=False)
        n.put(b.inputs["Base Color"], n.mix(1.0, t, base, "MULTIPLY")); b.inputs["Roughness"].default_value = s.get("roughness", 0.5)
        if s.get("power"): n.put(b.inputs["Emission Color"], t); b.inputs["Emission Strength"].default_value = s["power"]
        return m
    if fam == "light":
        b.inputs["Base Color"].default_value = base; b.inputs["Emission Color"].default_value = base; b.inputs["Emission Strength"].default_value = s.get("power", 1.0)
        return m
    if fam in ("glass", "mirror", "clear"):
        wav = n.noise(pos, 0.7, 2.0); bump = n("Bump", i_Strength=0.05 if fam != "mirror" else 0.035, i_Distance=0.02, i_Height=wav)
        n.put(b.inputs["Normal"], bump)
        dust = n.ramp(n.noise(pos, 6.0, 5.0), 0.35, 0.8, lo, hi + 0.06)
        n.put(b.inputs["Roughness"], dust)
        if fam == "clear":
            b.inputs["Base Color"].default_value = base; b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.45; m.use_backface_culling = False
        elif fam == "mirror":
            b.inputs["Base Color"].default_value = base; b.inputs["Metallic"].default_value = 0.92
        else:
            cell = nt.nodes.new("ShaderNodeTexWhiteNoise"); cell.noise_dimensions = "3D"
            fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "FLOOR"; n.put(fl.inputs[0], n.scale(pos, (0.9, 0.9, 0.32))); n.put(cell.inputs[0], fl.outputs[0])
            n.put(b.inputs["Base Color"], n.mix(n.math("MULTIPLY", cell.outputs[0], 0.5), base, tuple(min(1, c * 3 + 0.02) for c in base[:3]) + (1,)))
            b.inputs["Specular IOR Level"].default_value = 0.8; b.inputs["Coat Weight"].default_value = 0.6; b.inputs["Coat Roughness"].default_value = 0.02
        return m

    big = n.noise(pos, 0.13, 5.0, 0.6); mid = n.noise(pos, 1.1, 6.0, 0.62)
    col, height, rough = base, None, None
    if F.get("tex"):
        T = assets.texture(F["tex"]); v = n.scale(pos, 1.0 / F["m"])
        diff = n.image(T["diff"], v); mean = _mean(T["diff"])
        unit = n.mix(1.0, diff, tuple(1.0 / max(c, 1e-3) for c in mean) + (1,), "MULTIPLY")          # scan with its average taken out
        bw = nt.nodes.new("ShaderNodeRGBToBW"); n.put(bw.inputs[0], unit)
        grey = nt.nodes.new("ShaderNodeCombineColor"); [n.put(grey.inputs[i], bw.outputs[0]) for i in range(3)]
        det = n.mix(F["keep"], grey.outputs[0], unit)
        det = n.mix(F["var"], (1, 1, 1, 1), det)
        col = n.mix(1.0, base, det, "MULTIPLY")
        arm = n.image(T.get("rough") or T["arm"], v, False)
        if "rough" not in T:
            sp = nt.nodes.new("ShaderNodeSeparateColor"); n.put(sp.inputs[0], arm); arm = sp.outputs[1]
        rough = n.ramp(arm, 0.2, 0.95, lo, hi, False)
        if "disp" in T: height = n.math("MULTIPLY", n.image(T["disp"], v, False), F["relief"] / 1000.0)
    else:
        rough = n.ramp(n.noise(pos, 9.0, 5.0), 0.25, 0.8, lo, hi)
        col = n.mix(0.10, base, n.mix(mid, (0.55, 0.53, 0.5, 1), (1, 1, 1, 1)), "MULTIPLY")
    up = nt.nodes.new("ShaderNodeSeparateXYZ"); n.put(up.inputs[0], nrm)
    wall = n.ramp(n.math("ABSOLUTE", up.outputs[2]), 0.75, 0.35)      # 1 on walls, 0 on floors
    P = nt.nodes.new("ShaderNodeSeparateXYZ"); n.put(P.inputs[0], pos)
    # slow drift in tone, as on any large painted or poured surface
    col = n.mix(1.0, col, n.mix(big, (0.86, 0.85, 0.84, 1), (1.10, 1.10, 1.09, 1)), "MULTIPLY")
    if fam in ("seam",):
        pitch = s.get("pitch", 0.42); uv = nt.nodes.new("ShaderNodeUVMap"); U = nt.nodes.new("ShaderNodeSeparateXYZ"); n.put(U.inputs[0], uv.outputs[0])
        ph = n.math("PINGPONG", n.math("DIVIDE", U.outputs[0], pitch), 0.5)
        rib = n.ramp(ph, 0.0, 0.075, 1.0, 0.0); height = n.math("MULTIPLY", rib, 0.03)
        run = n.noise(n.scale(uv.outputs[0], (3.2, 0.16, 1.0)), 1.0, 5.0)
        grime = n.math("MULTIPLY", n.ramp(run, 0.42, 0.75), 0.55 * dirt * 1.4)
        col = n.mix(grime, col, (0.10, 0.095, 0.085, 1)); col = n.mix(n.math("MULTIPLY", n.ramp(ph, 0.075, 0.13, 1.0, 0.0), 0.35), col, (0.09, 0.09, 0.085, 1))
        b.inputs["Metallic"].default_value = 0.0; b.inputs["Coat Weight"].default_value = 0.15
    if fam == "roadconc":      # cast bays with dark joints, each bay a little different
        j = s.get("joint", 4.5); ln = None
        for ax, w in ((0, j), (1, s.get("joint2", 3.0))):
            d = n.math("PINGPONG", n.math("DIVIDE", P.outputs[ax], w), 0.5); l = n.ramp(n.math("MULTIPLY", d, w), 0.006, 0.03, 1.0, 0.0)
            ln = l if ln is None else n.math("MAXIMUM", ln, l)
        fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "FLOOR"; n.put(fl.inputs[0], n.scale(pos, (1 / j, 1 / s.get("joint2", 3.0), 0.0)))
        wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); n.put(wn.inputs[0], fl.outputs[0])
        col = n.mix(1.0, col, n.mix(wn.outputs[0], (0.80, 0.79, 0.78, 1), (1.12, 1.12, 1.11, 1)), "MULTIPLY"); col = n.mix(n.math("MULTIPLY", ln, 0.8), col, (0.035, 0.033, 0.03, 1))
        height = n.math("SUBTRACT", height, n.math("MULTIPLY", ln, 0.008))
    if fam in ("asphalt", "roadconc", "slab", "paint"):   # tyre marks, oil and patches seen from a large aerial scan
        marks = _soft(assets.texture("aerial_asphalt_01")["diff"]); a = n.image(marks, n.scale(pos, 1 / 30.0)); am = _mean(marks)
        au = n.mix(1.0, a, tuple(1.0 / c for c in am) + (1,), "MULTIPLY"); col = n.mix({"asphalt": 0.75, "roadconc": 0.6}.get(fam, 0.35), col, n.mix(1.0, col, au, "MULTIPLY"))
        spot = n.ramp(n.noise(pos, 0.9, 3.0, 0.5), 0.66, 0.78); col = n.mix(n.math("MULTIPLY", spot, 0.35 * dirt * 2), col, (0.03, 0.028, 0.026, 1))
    if fam == "paint":      # wear shows the road through the marking
        wear = n.ramp(n.noise(pos, 7.0, 8.0, 0.72), 0.44, 0.60, 0.0, 1.0); col = n.mix(n.math("MULTIPLY", wear, s.get("wear", 0.55)), col, (0.085, 0.083, 0.08, 1))
    if dirt > 0 and fam not in ("lawn", "wildgrass", "soil", "asphalt", "roadconc", "paint", "woodfloor"):
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 3; ao.inputs["Distance"].default_value = 0.45
        crev = n.math("MULTIPLY", n.ramp(ao.outputs["AO"], 0.85, 0.25), n.ramp(mid, 0.25, 0.7, 0.35, 1.0))
        col = n.mix(n.math("MULTIPLY", crev, 0.75 * dirt), col, n.mix(0.8, col, (0.055, 0.048, 0.038, 1)))
        foot = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(n.math("SUBTRACT", P.outputs[2], s.get("base", 0.0)), 0.9, 0.0), wall), n.ramp(n.noise(pos, 2.3, 6.0, 0.65), 0.35, 0.72))
        col = n.mix(n.math("MULTIPLY", foot, 0.55 * dirt), col, (0.10, 0.078, 0.055, 1))
        if streak > 0:
            st = n.noise(n.scale(pos, (3.4, 3.4, 0.10)), 1.0, 6.0, 0.6); st2 = n.noise(n.scale(pos, (11.0, 11.0, 0.35)), 1.0, 4.0, 0.6)
            up_ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); up_ao.samples = 3; up_ao.inputs["Distance"].default_value = 2.2; up_ao.inputs["Normal"].default_value = (0, 0, 1)
            under = n.ramp(up_ao.outputs["AO"], 0.95, 0.45, 0.35, 1.0)
            k = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(n.math("MULTIPLY_ADD", st2, 0.35, n.math("MULTIPLY", st, 0.75)), 0.50, 0.78), wall), under)
            col = n.mix(n.math("MULTIPLY", k, 0.95 * streak), col, n.mix(0.75, col, (0.06, 0.055, 0.045, 1)))
        # dust and lichen on ledges and flat tops
        top = n.math("MULTIPLY", n.ramp(up.outputs[2], 0.6, 0.95), n.ramp(mid, 0.4, 0.75))
        if fam not in ("tile", "granite", "terrazzo", "seam", "pavers", "brickpave", "crazy", "slab"):
            col = n.mix(n.math("MULTIPLY", top, 0.6 * dirt), col, (0.13, 0.12, 0.095, 1))
    if s.get("rust"):
        r = n.ramp(n.noise(pos, 1.6, 8.0, 0.7), 0.62 - 0.25 * s["rust"], 0.72 - 0.2 * s["rust"]); col = n.mix(n.math("MULTIPLY", r, min(1, s["rust"] * 1.4)), col, n.mix(mid, (0.16, 0.05, 0.018, 1), (0.30, 0.12, 0.045, 1)))
    n.put(b.inputs["Base Color"], col); n.put(b.inputs["Roughness"], rough); b.inputs["Metallic"].default_value = F.get("metallic", 0.0)
    if fam == "fabric":
        b.inputs["Transmission Weight"].default_value = 0.0; b.inputs["Subsurface Weight"].default_value = 0.0
        tr = nt.nodes.new("ShaderNodeBsdfTranslucent"); n.put(tr.inputs[0], col); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.35
        nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
        height = n.math("MULTIPLY", n.noise(pos, 3.0, 4.0), 0.02)
    if height is not None:
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.0; bump.inputs["Distance"].default_value = 1.0; n.put(bump.inputs["Height"], height)
        if os.environ.get("NEU_BEVEL") and fam in ("stucco", "smooth", "concrete", "castcrete", "metal", "steel"):
            bv = nt.nodes.new("ShaderNodeBevel"); bv.samples = 2; bv.inputs["Radius"].default_value = 0.012; n.put(bump.inputs["Normal"], bv.outputs[0])
        n.put(b.inputs["Normal"], bump.outputs[0])
    return m


# ------------------------------------------------------------------ web
PREFIX = {"glass": "GLASS_", "mirror": "GLASS_", "clear": "GLASS_", "light": "LAMP_"}
OWN = ("image", "light", "clear")            # surfaces that cannot share a material


def _linear(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def _web_maps(fam, F, cache={}):
    """1k colour (scan variation in grey or in its own colour), normal and occlusion-roughness-metal maps, and the mean of the first."""
    keep = F["keep"]; key = (F["tex"], keep, tuple(F["rough"]))
    if key not in cache:
        T = assets.texture(F["tex"]); size = (1024, 1024)
        a = np.asarray(Image.open(T["diff"]).convert("RGB").resize(size, Image.LANCZOS), np.float32) / 255
        from scipy.ndimage import gaussian_filter
        g = a / a.mean((0, 1)); broad = gaussian_filter(g.mean(2), 70, mode="wrap")[..., None]; g = g / broad ** 0.85; l = g.mean(2, keepdims=True)      # large stains would show the repeat; the baked wear brings its own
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
        T = textures(only=("seam",)); return material(label, "#ffffff", albedo=T["seam"], normal=T["seam_n"], orm=T["seam_orm"])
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

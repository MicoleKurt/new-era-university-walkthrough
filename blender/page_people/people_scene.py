"""Turns the numbers of people_body, people_cloth and people_look into Blender objects: materials, meshes with one shape key per moment, and hair curves."""
import io
import math
import os

import bpy
import numpy as np
import scipy.sparse as sp
import shapely
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from people_body import DIR, V, quat, source, ss
from people_cloth import vnormals
from people_look import lin

FPS = 24


# ---- pictures
def skin_picture(sex):
    """The skin map without anything that clothes cover: only head, arms, hands, lower legs and feet are kept, the rest is one flat tone."""
    path = os.path.join(DIR, f"skin_{sex}.png")
    if not os.path.exists(path):
        from people_body import SKINS, base, fetch        # the original stays in memory, only the cleared picture is stored
        B = base(); im = Image.open(io.BytesIO(fetch(f"{SKINS}skins/young_asian_{'female' if sex == 'f' else 'male'}_2k.webp"))).convert("RGB"); W = im.width; dom = np.array([B.wn[i].split("____")[0] for i in B.wi[np.arange(len(B.v)), B.ww.argmax(1)]]); ok = ~np.array([d.startswith(("spine", "root", "pelvis", "breast", "upperleg", "clavicle", "shoulder", "upperarm01")) for d in dom]); y = B.v[:, 1]; ok |= y > B.v[B.joints["neck01____head"]].mean(0)[1] - .9
        q = B.q[B.m == 0]; uv = B.uv[B.quv[B.m == 0]]; keep = ok[q].all(1); m = Image.new("L", im.size, 0); d = ImageDraw.Draw(m)
        for t in uv[keep]: d.polygon([(float(u) * W, (1 - float(v)) * W) for u, v in t], fill=255)
        g = Image.new("L", im.size, 255); d = ImageDraw.Draw(g); y = B.v[:, 1]; h = (y[q].mean(1) - y[B.body].min()) / np.ptp(y[B.body])          # the feet of the original are paler than the legs, which shows as a ring above the shoe
        for t, z in zip(uv[keep & (h < .10)], h[keep & (h < .10)]): d.polygon([(float(u) * W, (1 - float(v)) * W) for u, v in t], fill=int(255 * (.885 + .115 * ss(.045, .090, z))))
        a = np.asarray(im, np.float32) * np.asarray(g.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(4)), np.float32)[..., None] / 255; m = np.asarray(m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3)), np.float32)[..., None] / 255; tone = np.median(a[(m[..., 0] > .9)], 0); im = Image.fromarray((a * m + tone * (1 - m)).astype(np.uint8)); tmp = f"{path}.{os.getpid()}.png"; im.save(tmp); os.replace(tmp, path)
    return path


def card_picture():
    path = os.path.join(DIR, "card.png")
    if not os.path.exists(path):
        im = Image.new("RGB", (348, 540), "#f7f7f3"); d = ImageDraw.Draw(im); d.rectangle((0, 0, 348, 96), fill="#1f6b45"); d.rectangle((0, 500, 348, 540), fill="#1f6b45"); d.rectangle((104, 128, 244, 300), fill="#c9d6de"); d.ellipse((144, 158, 204, 226), fill="#8c6b58"); d.pieslice((116, 232, 232, 372), 180, 360, fill="#eeeeee"); d.rectangle((104, 300, 244, 330), fill="#f7f7f3")
        for y, w in ((330, 180), (356, 130), (396, 210), (420, 210), (444, 160)): d.rectangle((174 - w // 2, y, 174 + w // 2, y + 9), fill="#5b6670")
        for y, w in ((30, 230), (56, 170)): d.rectangle((174 - w // 2, y, 174 + w // 2, y + 12), fill="#e8f0ea")
        im.save(path)
    return path


LANYARDS = dict(black=("#16171a", "#c9ccd2", 62), blue=("#2b2d96", "#eceef6", 118), gold=("#16171a", "#e3b32c", 80))
def lanyard(kind): return {"f1": "blue", "m3": "blue", "f6": "blue", "m11": "blue", "f4": "gold", "m5": "gold", "f9": "gold"}.get(kind.split("_")[-1], "black")


def lanyard_picture(kind=""):
    """The ribbon of the ID card: most are black with small light print, some blue or black with yellow print, as in photographs of 2024 to 2026. One repeat is 165 mm long and the full width high."""
    style = lanyard(kind); ground, ink, size = LANYARDS[style]; path = os.path.join(DIR, f"lanyard_{style}.png")
    if not os.path.exists(path):
        im = Image.new("RGB", (1650, 200), ground); d = ImageDraw.Draw(im); f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", size); word = "NEW ERA UNIVERSITY"; w = d.textlength(word, font=f); d.text((40, 100), word, fill=ink, font=f, anchor="lm")
        if w < 1100: d.text((1240, 100), "NEU", fill=ink, font=f, anchor="lm")
        tmp = f"{path}.{os.getpid()}.png"; im.save(tmp); os.replace(tmp, path)
    return path


# ---- materials
class Nodes:
    def __init__(s, name): m = s.m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; s.t = m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new("ShaderNodeOutputMaterial")
    def __call__(s, kind, out=0, put=None, **props):
        """Adds a node, sets or links its inputs (by name or number) and returns one of its outputs."""
        n = s.t.nodes.new("ShaderNode" + kind)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (put or {}).items():
            i = next(q for q in n.inputs if q.identifier == k) if isinstance(k, str) and kind == "Mix" else n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
            else: i.default_value = v[:3] if i.type == "VECTOR" and hasattr(v, "__len__") else v
        return next(q for q in n.outputs if q.identifier == out) if isinstance(out, str) and kind == "Mix" else n.outputs[out]
    def math(s, op, a, b=0.0, c=None): return s("Math", put={0: a, 1: b, **({2: c} if c is not None else {})}, operation=op)
    def mix(s, f, a, b): return s("Mix", "Result_Color", {"Factor_Float": f, "A_Color": a, "B_Color": b}, data_type="RGBA")
    def mul(s, a, b): return s("VectorMath", put={0: a, 1: b}, operation="MULTIPLY")
    def noise(s, vec, scale, detail=2.0, rough=.5, distort=0.0): return s("TexNoise", 0, {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": distort})
    def ramp(s, x, a, b): return s("MapRange", put={"Value": x, "From Min": a, "From Max": b}, interpolation_type="SMOOTHSTEP")
    def end(s, shader): s.t.links.new(shader, s.out.inputs[0]); return s.m


rgba = lambda c: (*[float(x) for x in c], 1.0)


def skin_material(name, sex, tone, lips="#a8564e", makeup=0.0, freckle=.3):
    n = Nodes(name); img = bpy.data.images.load(skin_picture(sex), check_existing=True); a = np.asarray(Image.open(skin_picture(sex)).convert("RGB"), np.float32)[900:1020, 1560:1640].reshape(-1, 3) / 255; ref = np.median(np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4), 0); gain = lin(tone) / ref
    uv = n("UVMap"); c = n("TexImage", put={0: uv}, image=img, interpolation="Cubic"); rest = n("Attribute", 1, attribute_name="rest"); z = n("SeparateColor", put={0: n("Attribute", 0, attribute_name="zones")}); oil, lip, scalp = (z.node.outputs[i] for i in range(3))
    c = n.mul(c, (*[float(g) for g in gain],)); c = n("HueSaturation", put={"Saturation": .88, "Color": c}); m1 = n.ramp(n.noise(rest, 190, 3), .3, .7); m2 = n.ramp(n.noise(rest, 900, 2), .3, .7); m0 = n.ramp(n.noise(rest, 42, 3, .6), .32, .68); c = n.mix(m0, n.mul(c, (.955, .90, .885)), n.mul(c, (1.03, 1.045, 1.05))); c = n.mix(m1, n.mul(c, (.94, .905, .895)), n.mul(c, (1.04, 1.045, 1.05))); c = n.mix(m2, n.mul(c, (.95, .93, .925)), n.mul(c, (1.03, 1.035, 1.04)))
    spots = n.ramp(n("TexVoronoi", 0, {"Vector": rest, "Scale": 85.0}), .055, .015); c = n.mix(n.math("MULTIPLY", spots, freckle), c, n.mul(c, (.62, .48, .42)))
    c = n.mix(n.math("MULTIPLY", lip, .30 + .45 * makeup), c, rgba(lin(lips))); c = n.mix(scalp, c, (.013, .010, .009, 1))
    pore = n.ramp(n("TexVoronoi", 0, {"Vector": rest, "Scale": 1250.0}), .0, .50); c = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", 1.0, pore), .16), c, n.mul(c, (.55, .45, .42))); h = n.math("ADD", n.math("MULTIPLY", pore, .80), n.math("MULTIPLY", n.noise(rest, 560, 5, .65), 1.0)); bump = n("Bump", put={"Strength": .38, "Distance": .00060, "Height": h})
    r = n.math("SUBTRACT", .53, n.math("ADD", n.math("MULTIPLY", oil, .12), n.math("MULTIPLY", lip, .03 + .05 * makeup))); r = n.math("ADD", r, n.math("MULTIPLY", n.math("SUBTRACT", m2, .5), .10)); r = n.math("ADD", r, n.math("MULTIPLY", scalp, .2))
    return n.end(n("BsdfPrincipled", put={"Base Color": c, "Roughness": r, "IOR": 1.40, "Subsurface Weight": .85, "Subsurface Radius": (1.0, .42, .22), "Subsurface Scale": .0021, "Normal": bump, "Coat Weight": .04, "Coat Roughness": .30}, subsurface_method="RANDOM_WALK_SKIN"))


def cloth_material(name, colour, thin=0.0, sheen=.05, rough=.62, grain=.15, wear=1.0, bands=(), stitch=.021, band_colour="#262d3c", twill=False, double=.021, image=None):
    """Woven cloth. The uv is the flat pattern in metres; the second uv layer holds the distances to the hem and to the nearest seam.
    All heights are true: seams sink in by a third of a millimetre, stitches pull the cloth together a little, and wear leaves faint creases. Folds are not painted, they come from the simulation."""
    n = Nodes(name); uv = n("UVMap", uv_map="UVMap"); d = n("SeparateXYZ", put={0: n("UVMap", uv_map="lines")}).node; hem, seam = d.outputs[0], d.outputs[1]; base = rgba(lin(colour))
    if image: path, lo, sz = image; base = n("TexImage", put={0: n("Mapping", put={0: uv, "Location": (-lo[0] / sz[0], -lo[1] / sz[1], 0), "Scale": (1 / sz[0], 1 / sz[1], 1)})}, image=bpy.data.images.load(path, check_existing=True), extension="EXTEND")          # colours of the pattern: prints, numbers, stripes, denim
    mott = n.ramp(n.noise(uv, 38, 4, .6), .3, .7); c = n.mix(mott, n.mul(base, (.975, .975, .98)), n.mul(base, (1.01, 1.01, 1.01)))
    for a, b in bands: k = n.math("MULTIPLY", n.ramp(hem, a - .0002, a + .0002), n.ramp(hem, b + .0002, b - .0002)); c = n.mix(k, c, rgba(lin(band_colour)))
    away = n("Math", put={0: n.math("SUBTRACT", hem, stitch)}, operation="ABSOLUTE"); x = n("SeparateXYZ", put={0: uv}).node; run = n("Math", put={0: n.math("DIVIDE", n.math("ADD", x.outputs[0], x.outputs[1]), .0030)}, operation="FRACT"); dash = n.math("MULTIPLY", n.ramp(run, .02, .12), n.ramp(run, .80, .70)); line = n.math("MULTIPLY", n.ramp(away, .00040, .00015), dash); groove = n.ramp(seam, .0011, .0001)
    c = n.mix(n.math("MULTIPLY", n.math("MAXIMUM", n.math("MULTIPLY", groove, .55), n.math("MULTIPLY", line, .40)), 1.0), c, n.mul(c, (.60, .60, .62)))
    near = n("Math", put={0: n.math("MULTIPLY", n.math("MINIMUM", seam, away), -170.0)}, operation="EXPONENT"); pucker = n.math("MULTIPLY", n.math("SUBTRACT", n.noise(uv, 95, 2), .5), near)
    crumple = n("TexNoise", 0, {"Vector": n("Mapping", put={0: uv, "Rotation": (0, 0, .5), "Scale": (1.0, .55, 1.0)}), "Scale": 17.0, "Detail": 4.0, "Roughness": .5, "Distortion": 1.2}, noise_type="RIDGED_MULTIFRACTAL", normalize=True)
    h = n.math("ADD", n.math("MULTIPLY", crumple, .00055 * wear), n.math("MULTIPLY", pucker, .00085)); h = n.math("SUBTRACT", h, n.math("MULTIPLY", groove, .00035)); h = n.math("SUBTRACT", h, n.math("MULTIPLY", n.ramp(away, .0010, .0002), .00016))
    if twill: w = n("TexWave", 0, {"Vector": n("Mapping", put={0: uv, "Rotation": (0, 0, .95)}), "Scale": 330.0, "Distortion": .6}, wave_type="BANDS")
    else: w = n.noise(uv, 1500, 2)
    h = n.math("ADD", h, n.math("MULTIPLY", w, .00006 * grain)); bump = n("Bump", put={"Strength": 1.0, "Distance": 1.0, "Height": h}); p = n("BsdfPrincipled", put={"Base Color": c, "Roughness": rough, "Specular IOR Level": .35, "Sheen Weight": sheen, "Sheen Roughness": .45, "Sheen Tint": (1, 1, 1, 1), "Normal": bump})
    if thin: p = n("MixShader", put={0: n.math("MULTIPLY", thin, n("MapRange", put={"Value": hem, "From Min": double - .0005, "From Max": double + .0005, "To Min": .45, "To Max": 1.0})), 1: p, 2: n("BsdfTranslucent", put={"Color": c, "Normal": bump})})          # hems are double and let less light through
    return n.end(p)


def tie_material(name, colour):
    """Smooth polyester satin: fine slanting ribs that are seen as a faint sheen, no relief."""
    n = Nodes(name); uv = n("UVMap", uv_map="UVMap"); base = rgba(lin(colour)); w = n("TexWave", 0, {"Vector": n("Mapping", put={0: uv, "Rotation": (0, 0, .80)}), "Scale": 250.0, "Distortion": .2}, wave_type="BANDS"); c = n.mix(w, n.mul(base, (.90, .90, .91)), n.mul(base, (1.08, 1.08, 1.08))); bump = n("Bump", put={"Strength": 1.0, "Distance": 1.0, "Height": n.math("MULTIPLY", w, .000010)})
    return n.end(n("BsdfPrincipled", put={"Base Color": c, "Roughness": .46, "Specular IOR Level": .40, "Anisotropic": .35, "Sheen Weight": .10, "Sheen Roughness": .35, "Normal": bump}))


def button_material(name):
    """Pearly plastic; four holes with thread across them. The uv is the distance from the middle in units of the radius."""
    n = Nodes(name); x = n("SeparateXYZ", put={0: n("UVMap", uv_map="UVMap")}).node; a, b = (n("Math", put={0: x.outputs[i]}, operation="ABSOLUTE") for i in (0, 1)); hole = n.ramp(n("VectorMath", 1, {0: n("CombineXYZ", put={0: a, 1: b}), 1: (.24, .24, 0)}, operation="DISTANCE"), .15, .09); thread = n.math("MULTIPLY", n.ramp(n("Math", put={0: n.math("SUBTRACT", a, .24)}, operation="ABSOLUTE"), .10, .06), n.ramp(b, .30, .22)); c = n.mix(hole, (.80, .79, .76, 1), (.10, .095, .09, 1)); c = n.mix(thread, c, (.72, .72, .72, 1))
    return n.end(n("BsdfPrincipled", put={"Base Color": c, "Roughness": n.math("ADD", .20, n.math("MULTIPLY", thread, .6)), "Coat Weight": .4, "Subsurface Weight": .3, "Subsurface Radius": (1.0, .9, .8), "Subsurface Scale": .002}))


def holder_material(name):
    """Clear vinyl sleeve of an ID card."""
    n = Nodes(name); f = n.math("MULTIPLY", n("Fresnel", put={"IOR": 1.5}), 1.0); return n.end(n("MixShader", put={0: n.math("ADD", n.math("MULTIPLY", f, .85), .05), 1: n("BsdfTransparent", put={"Color": (.95, .96, .97, 1)}), 2: n("BsdfAnisotropic", put={"Roughness": .10})}))


def plain_material(name, colour, rough=.5, metal=0.0, coat=0.0, bump=0.0, scale=300.0, image=None, spec=.5, trans=0.0, sheen=0.0):
    n = Nodes(name); c = rgba(lin(colour)); g = n("TexCoord", 3)
    if image: c = n("TexImage", put={0: n("UVMap")}, image=bpy.data.images.load(image, check_existing=True))
    put = {"Base Color": c, "Roughness": rough, "Metallic": metal, "Coat Weight": coat, "Coat Roughness": .12, "Specular IOR Level": spec, "Transmission Weight": trans, "Sheen Weight": sheen}
    if bump: put["Normal"] = n("Bump", put={"Strength": 1.0, "Distance": bump, "Height": n.noise(g, scale, 3, .6)}); put["Roughness"] = n.math("ADD", rough - .06, n.math("MULTIPLY", n.noise(g, scale * .15, 3), .12))
    return n.end(n("BsdfPrincipled", put=put))


def eye_material(name, inner="#5a3a22", outer="#3a2416"):
    """Iris with radial fibres, round pupil of four millimetres, dark rim; the white is shaded towards the lids and has fine veins."""
    n = Nodes(name); x = n("SeparateXYZ", put={0: n("UVMap")}).node; a, turn = x.outputs[0], x.outputs[1]; an = n.math("MULTIPLY", turn, 2 * math.pi); cs, sn = n("Math", put={0: an}, operation="COSINE"), n("Math", put={0: an}, operation="SINE"); g = n("NewGeometry", 0)
    fib = n.noise(n("CombineXYZ", put={0: n.math("MULTIPLY", cs, 3.2), 1: n.math("MULTIPLY", sn, 3.2), 2: n.math("MULTIPLY", a, 5.0)}), 9.0, 5, .72); broad = n.noise(n("CombineXYZ", put={0: cs, 1: sn, 2: n.math("MULTIPLY", a, 9.0)}), 3.0, 2); i0, o0 = rgba(lin(inner)), rgba(lin(outer))
    ir = n.mix(n.ramp(a, .070, .125), n.mul(i0, (.52, .50, .48)), n.mul(o0, (.58, .56, .54))); ir = n.mix(n.ramp(fib, .34, .66), n.mul(ir, (.45, .43, .41)), n.mul(ir, (1.65, 1.60, 1.50))); ir = n.mix(n.ramp(broad, .3, .7), n.mul(ir, (.85, .82, .80)), n.mul(ir, (1.12, 1.12, 1.1))); ir = n.mix(n.ramp(a, .128, .156), ir, (.006, .004, .004, 1)); ir = n.mix(n.ramp(a, .0565, .0525), ir, (.0006, .0006, .0006, 1))
    vein = n.math("MULTIPLY", n.ramp(n.noise(g, 420, 6, .7, 2.0), .56, .72), n.ramp(a, .22, .42)); sc = n.mix(n.math("MULTIPLY", vein, .30), (.62, .585, .560, 1), (.50, .22, .18, 1)); sc = n.mix(n.ramp(a, .24, .46), sc, (.44, .34, .315, 1)); lid = n.math("MULTIPLY", n.ramp(n.math("MULTIPLY", sn, a), .055, .20), .55); sc = n.mix(lid, sc, n.mul(sc, (.40, .36, .36))); ir = n.mix(n.math("MULTIPLY", n.ramp(sn, .1, .95), .45), ir, n.mul(ir, (.35, .33, .33))); c = n.mix(n.ramp(a, .152, .168), ir, sc)
    return n.end(n("BsdfPrincipled", put={"Base Color": c, "Roughness": .45, "Specular IOR Level": .1, "Subsurface Weight": .1, "Subsurface Radius": (1.0, .5, .3), "Subsurface Scale": .001}))


def cornea_material(name, veil=.90):
    """Tear film and cornea: light passes straight through, sun and sky mirror in it. The mirror is held back a little, or a bright sky would hide a dark iris."""
    n = Nodes(name); f = n.math("MULTIPLY", n("Fresnel", put={"IOR": 1.376}), veil); f = n.math("MULTIPLY", f, n.math("SUBTRACT", 1.0, n("NewGeometry", 6)))          # only the outer side mirrors
    return n.end(n("MixShader", put={0: f, 1: n("BsdfTransparent"), 2: n("BsdfAnisotropic", put={"Roughness": .015})}))


def hair_material(name, melanin=.93, redness=.35, rough=.27):
    n = Nodes(name); b = n("BsdfHairPrincipled", put={"Melanin": melanin, "Melanin Redness": redness, "Roughness": rough, "Radial Roughness": .38, "Random Color": .16, "Random Roughness": .20, "IOR": 1.55, "Coat": .05}, model="CHIANG", parametrization="MELANIN"); return n.end(b)


COLOURS = dict(white="#e6e9ee", trousers="#383e44", skirt="#424a58", navy="#38414f", tie="#3f4755")


def material(name, look):
    """Materials are made on demand and shared by name; those that depend on the person carry the person's name."""
    who = look["id"]; per = {f"skin_{who}": lambda k: skin_material(k, look["sex"], look["tone"], look.get("lips", "#9c5049"), look.get("makeup", 0), look.get("freckle", .3)), f"hair_{who}": lambda k: hair_material(k, look.get("melanin", .93), look.get("redness", .35)), f"eye_{who}": lambda k: eye_material(k)}
    key = f"{name}_{who}" if name in ("skin", "hair", "eye") or name in look.get("own", ()) else name          # own: clothes that differ from the usual colour
    if key in bpy.data.materials: return bpy.data.materials[key]
    if name.startswith("@"):                                # "@#rrggbb:roughness" is a plain thing, "@cloth#rrggbb" cloth of one colour, "@garment/panel" a panel with its picture
        if name.startswith("@#"): c, r = name[1:].split(":"); return plain_material(key, c, float(r))
        if name.startswith("@cloth"): return cloth_material(key, name[6:], .05, wear=.5, stitch=.0050, double=.2)
        g, k = name[1:].split("/"); key = f"{name}_{who}"; return bpy.data.materials.get(key) or cloth_material(key, "#ffffff", .15 if g != "trousers" else 0, .06, .66, .5 if g == "trousers" else .15, .9, stitch=.5, twill="jeans" in look and g == "trousers", image=look["panels"][(g, k)])
    P = plain_material; W = COLOURS; make = {
        "shirt": lambda k: cloth_material(k, W["white"], .20), "band": lambda k: cloth_material(k, W["white"], .06, wear=.3, stitch=.0045), "pocket": lambda k: cloth_material(k, W["white"], .10, wear=.6, stitch=.0022), "blouse": lambda k: cloth_material(k, W["white"], .20, bands=((.036, .046),), stitch=.5, double=.046, band_colour=W["navy"]), "blouse_sleeve": lambda k: cloth_material(k, W["white"], .20, bands=((-.01, .022), (.032, .054)), stitch=.5, double=.054, band_colour=W["navy"]), "collar": lambda k: cloth_material(k, W["white"], .05, wear=.2, stitch=.0050, double=.2), "collar_f": lambda k: cloth_material(k, W["white"], .05, wear=.2, stitch=.0062, double=.2, bands=((-.01, .0032),), band_colour=W["navy"]),
        "trousers": lambda k: cloth_material(k, look.get("trousers", W["trousers"]), 0, .10, .70, .6, .8, twill=True, stitch=.035), "skirt": lambda k: cloth_material(k, look.get("skirt", W["skirt"]), 0, .10, .68, .6, 1.0, twill=True, stitch=.030), "navy": lambda k: P(k, W["navy"], .85), "tie": lambda k: tie_material(k, W["tie"]), "button": button_material, "holder": holder_material, "clip": lambda k: P(k, "#17181a", .42, bump=.00004, scale=900), "core": lambda k: P(k, "#cfc6bd", .95),
        "lanyard": lambda k: P(k, "#ffffff", .55, image=lanyard_picture(k), sheen=.1), "lanyard_b": lambda k: P(k, "#1b1c20", .6, sheen=.1), "card": lambda k: P(k, "#ffffff", .22, coat=.8, image=card_picture()), "steel": lambda k: P(k, "#b9bcc0", .28, 1.0), "leather": lambda k: P(k, "#0d0c0c", .30, coat=.35, bump=.00012, scale=700), "sole": lambda k: P(k, "#141313", .7), "flats": lambda k: P(k, "#0e0d0e", .36, coat=.2, bump=.0001, scale=800),
        "lash": lambda k: P(k, "#0a0807", .5), "brow": lambda k: P(k, "#15100d", .55), "cornea": cornea_material, "lens": cornea_material, "strap": lambda k: P(k, "#15120f", .5, bump=.0002, scale=500), "watch": lambda k: P(k, "#14161a", .12, .2, coat=1.0), "bag_trim": lambda k: P(k, "#17181b", .75, bump=.0002, scale=900, sheen=.2),
        "bag_a": lambda k: P(k, "#20242c", .80, bump=.0005, scale=700, sheen=.3), "bag_b": lambda k: P(k, "#2f4058", .80, bump=.0005, scale=700, sheen=.3), "bag_c": lambda k: P(k, "#5b2a31", .80, bump=.0005, scale=700, sheen=.3), "bag_black": lambda k: P(k, "#121214", .70, bump=.0005, scale=700, sheen=.3), "phone": lambda k: P(k, "#16171a", .2, coat=.6), "screen": lambda k: P(k, "#0b0d10", .06, coat=1.0),
        "folder": lambda k: P(k, "#2c6b8f", .35, coat=.3), "book_a": lambda k: P(k, "#9c3b2e", .45, coat=.3), "book_b": lambda k: P(k, "#d8d2c2", .55), "bottle": lambda k: P(k, "#5b8fa8", .12, coat=.5, trans=.55), "umbrella_a": lambda k: P(k, "#26304a", .55, sheen=.2), "umbrella_b": lambda k: P(k, "#7a2433", .55, sheen=.2), "lining": lambda k: P(k, "#14161c", .95)}
    return per[key](key) if key in per else make[name](key)


# ---- meshes
def mesh(name, v, faces, mats=(), index=None, uv=None, smooth=True, layers=None):
    """faces: list of index arrays (n, 3) or (n, 4); a quad whose last corners repeat is written as a triangle. uv, layers: per corner, in the same order."""
    me = bpy.data.meshes.new(name); F, S, K = [], [], []; at = 0
    for f in faces:
        f = np.asarray(f, 'i4'); k = f.shape[1]; keep = np.ones(f.shape, bool)
        if k == 4: keep[:, 2] = f[:, 2] != f[:, 1]; keep[:, 3] = (f[:, 3] != f[:, 2]) & (f[:, 3] != f[:, 0])
        F.append(f[keep]); S.append(keep.sum(1)); K.append(keep.ravel())
    loops = np.concatenate(F); size = np.concatenate(S); K = np.concatenate(K); me.vertices.add(len(v)); me.vertices.foreach_set("co", np.asarray(v, 'f4').ravel()); me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops); me.polygons.add(len(size)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(size)[:-1]].astype('i4')); me.polygons.foreach_set("use_smooth", np.full(len(size), smooth))
    for m in mats: me.materials.append(m)
    if index is not None: me.polygons.foreach_set("material_index", np.asarray(index, 'i4'))
    me.update(calc_edges=True)
    for nm, a in {**({"UVMap": uv} if uv is not None else {}), **(layers or {})}.items(): l = me.uv_layers.new(name=nm); l.data.foreach_set("uv", np.asarray(a, 'f4').reshape(-1, 2)[K].ravel())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def attribute(o, name, kind, a):
    at = o.data.attributes.new(name, kind, "POINT"); at.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "color" if "COLOR" in kind else "value", np.asarray(a, 'f4').ravel())


def keys(o, moments, frames):
    """One absolute shape key per moment, spread evenly over `frames` frames; the clip goes round for ever."""
    o.shape_key_add(name="k0"); K = o.data.shape_keys; K.use_relative = False
    for i, x in enumerate([*moments, moments[0]]):
        kb = K.key_blocks[0] if i == 0 else o.shape_key_add(name=f"k{i}", from_mix=False); kb.data.foreach_set("co", np.asarray(x, 'f4').ravel()); kb.interpolation = "KEY_LINEAR"
    K.eval_time = 0.0; a, b = K.key_blocks[0].frame, K.key_blocks[-1].frame; K.eval_time = a; K.keyframe_insert("eval_time", frame=0); K.eval_time = b; K.keyframe_insert("eval_time", frame=frames); loop(K)


def curves_of(act):
    try: return list(act.fcurves)
    except AttributeError: return [f for l in act.layers for st in l.strips for b in st.channelbags for f in b.fcurves]


def loop(owner):
    for f in curves_of(owner.animation_data.action):
        for k in f.keyframe_points: k.interpolation = "LINEAR"
        if not any(m.type == "CYCLES" for m in f.modifiers): f.modifiers.new("CYCLES")


def turnlist(o, mats, frames):
    """Rigid motion of an object: (rotation, position) for every moment, going round."""
    o.rotation_mode = "QUATERNION"; last = None; n = len(mats)
    for i, (R, t) in enumerate([*mats, mats[0]]):
        q = quat(R)[0]; q = -q if last is not None and q @ last < 0 else q; last = q; o.rotation_quaternion = q; o.location = t; f = frames * i / n; o.keyframe_insert("rotation_quaternion", frame=f); o.keyframe_insert("location", frame=f)
    loop(o)


def hair(name, strands, mat, parent=None):
    """strands: list of (points (n, k, 3), radius)."""
    c = bpy.data.hair_curves.new(name); size = np.concatenate([np.full(len(P), P.shape[1]) for P, _ in strands]); c.add_curves([int(k) for k in size]); c.position_data.foreach_set("vector", np.concatenate([P.reshape(-1, 3) for P, _ in strands]).astype('f4').ravel()); r = np.concatenate([np.tile(rad * np.interp(np.linspace(0, 1, P.shape[1]), [0, .5, 1], [1, .95, .45]), len(P)) for P, rad in strands]).astype('f4'); a = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", r); c.materials.append(mat)
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o


def follow_guides(o, guide, idx, weight, rest):
    """Long hair moves with its guides: every point is shifted by the weighted shift of three guide points."""
    c = o.data; n = len(idx)
    for k in range(3): a = c.attributes.new(f"g{k}", "INT", "POINT"); a.data.foreach_set("value", idx[:, k].astype('i4')); a = c.attributes.new(f"w{k}", "FLOAT", "POINT"); a.data.foreach_set("value", weight[:, k].astype('f4'))
    g = bpy.data.node_groups.new(o.name + "_move", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N, L = g.nodes, g.links; i, e = N.new("NodeGroupInput"), N.new("NodeGroupOutput"); ob = N.new("GeometryNodeObjectInfo"); ob.inputs["Object"].default_value = guide; ob.transform_space = "ORIGINAL"; total = None
    def named(nm, t): q = N.new("GeometryNodeInputNamedAttribute"); q.data_type = t; q.inputs[0].default_value = nm; return next(x for x in q.outputs if x.enabled and x.name == "Attribute")
    pos = N.new("GeometryNodeInputPosition").outputs[0]; sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; L.new(pos, sub.inputs[0]); L.new(named("rest", "FLOAT_VECTOR"), sub.inputs[1])
    for k in range(3):
        s = N.new("GeometryNodeSampleIndex"); s.data_type = "FLOAT_VECTOR"; s.domain = "POINT"; L.new(ob.outputs["Geometry"], s.inputs["Geometry"]); L.new(sub.outputs[0], next(x for x in s.inputs if x.enabled and x.name == "Value")); L.new(named(f"g{k}", "INT"), s.inputs["Index"]); m = N.new("ShaderNodeVectorMath"); m.operation = "SCALE"; L.new(next(x for x in s.outputs if x.enabled), m.inputs[0]); L.new(named(f"w{k}", "FLOAT"), m.inputs["Scale"])
        if total is None: total = m.outputs[0]
        else: a = N.new("ShaderNodeVectorMath"); L.new(total, a.inputs[0]); L.new(m.outputs[0], a.inputs[1]); total = a.outputs[0]
    sp_ = N.new("GeometryNodeSetPosition"); L.new(i.outputs[0], sp_.inputs["Geometry"]); L.new(total, sp_.inputs["Offset"]); L.new(sp_.outputs[0], e.inputs[0]); md = o.modifiers.new("move", "NODES"); md.node_group = g


# ---- garments as meshes
def quads(g):
    """Joins the two halves of every pattern square, which subdivides far more smoothly than triangles. Returns [quads, triangles] and the corner numbers they came from."""
    T, R, h = g["T"], g["rest"], g["h"]; n = len(T); c = np.arange(3 * n).reshape(-1, 3)
    if g["kind"] == "skirt": i = np.arange(0, n, 2); alt = T[i, 2] == T[i + 1, 1]; Q = np.where(alt[:, None], np.stack([c[i, 0], c[i, 1], c[i, 2], c[i + 1, 2]], 1), np.stack([c[i, 0], c[i, 1], c[i + 1, 1], c[i, 2]], 1)); return Q, np.zeros((0, 3), int)
    lo, hi = R.min(1), R.max(1); sq = (np.abs(hi - lo - h) < h * .02).all(1); cell = np.round(lo / h).astype(int); ok = sq & (np.abs(lo / h - cell) < .02).all(1); key = g["tp"].astype(np.int64) * 10 ** 8 + (cell[:, 0] + 5000) * 10 ** 4 + cell[:, 1] + 5000; key = np.where(ok, key, -np.arange(n) - 1); u, first, cnt = np.unique(key, return_index=True, return_counts=True); o = np.argsort(key, kind="stable"); pair = {}; Q, done = [], np.zeros(n, bool)
    s = key[o]; k = np.where((s[1:] == s[:-1]) & (s[1:] >= 0))[0]; A, B = o[k], o[k + 1]
    for a, b in zip(A.tolist(), B.tolist()):
        if done[a] or done[b]: continue
        ta, tb = T[a].tolist(), T[b].tolist(); own = [i for i in range(3) if tb[i] not in ta]; opp = [i for i in range(3) if ta[i] not in tb]
        if len(own) != 1 or len(opp) != 1: continue
        i = opp[0]; Q.append((c[a, i], c[a, (i + 1) % 3], c[b, own[0]], c[a, (i + 2) % 3])); done[a] = done[b] = True
    return np.array(Q).reshape(-1, 4), c[~done]


def sharpen(o, pairs):
    """Marks edges, given by their two points, as creases: each side keeps its own shading, as at the pressed fold of a pleat or sleeve."""
    me = o.data; n = len(me.vertices); e = np.empty(2 * len(me.edges), "i4"); me.edges.foreach_get("vertices", e); e = np.sort(e.reshape(-1, 2), 1).astype(np.int64); p = np.sort(np.asarray(pairs, np.int64).reshape(-1, 2), 1); me.edges.foreach_set("use_edge_sharp", np.isin(e[:, 0] * n + e[:, 1], p[:, 0] * n + p[:, 1])); me.update()


def distances(g):
    """For every corner of every triangle: distance to the nearest hem and to the nearest seam, on the flat pattern."""
    R = g["rest"]; out = np.full((len(R), 3, 2), .5); sewn = {q for s in g["seams"] for q in s}
    for k, n in enumerate(g["names"]):
        E = g["outline"][n]; t = np.where(g["tp"] == k)[0]
        if n == "skirt": y = -g["cuv"][:, :, 1]; out[:, :, 0] = g["info"]["long"] - y; return out
        p = shapely.points(R[t].reshape(-1, 2)); hem = [c for e, c in E.items() if ("hem" in e and not (e == "neck_hem" and g.get("collared"))) or (n == "collar" and e.startswith(("outer", "end")))]; seam = [c for e, c in E.items() if (n, e) in sewn and e != "cf"] + g.get("drawn", {}).get(n, [])
        for j, L in ((0, hem), (1, seam)):
            if L: out[t, :, j] = shapely.distance(shapely.MultiLineString([shapely.LineString(c) for c in L]), p).reshape(-1, 3)
    return out


def relaxer(g):
    """Matrix that draws clean edges: runs along hems and collar edges are smoothed, and so is the pressed collar."""
    T = g["T"]; n = len(g["x"]); e = np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1); u, c = np.unique(e[:, 0] * n + e[:, 1], return_counts=True); A, B = u // n, u % n; adj = lambda a, b: sp.csr_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), (n, n)); rim = adj(A[c == 1], B[c == 1]); on = np.asarray(rim.sum(1)).ravel(); al = adj(A, B); N = sp.diags(1 / np.maximum(on, 1)) @ rim; M = sp.diags(1 / np.maximum(np.asarray(al.sum(1)).ravel(), 1)) @ al; I = sp.identity(n)
    inner = np.full(n, .12)
    if "collar" in g["names"]: inner[np.unique(T[g["tp"] == g["names"].index("collar")])] = .45
    r = np.where(on == 2, .5, 0); inner[on > 0] = 0; S = sp.diags(1 - r - inner) + sp.diags(r) @ N + sp.diags(inner) @ M; return (S @ S @ S).tocsr()

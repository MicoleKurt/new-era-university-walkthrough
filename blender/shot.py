"""Photographic renders of the campus, or of single modules while they are being built.

    python blender/shot.py --mods lokal --cam "front 0 1.6 30 0 5 0 45" --size 960x540 --spp 24 --out renders/tmp
    python blender/shot.py --mods all --cam "gate -3 1.7 178 0 4 60 52" --size 1920x1080 --spp 160 --ref photo.jpg

A camera is "name x y z tx ty tz fov" in campus coordinates (see site_plan.py), fov is horizontal. Repeat --cam for more views.
--ref puts a reference photo beside the first view. --sun "azimuth elevation" turns the sky so that the sun stands there.
A module is blender/b_<name>.py with build(K, D). "all" means every module in the order listed below.
"""
import argparse
import importlib
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import addon_utils
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageFilter

import assets
import look
from kit import Kit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER = ["ground", "main", "integrated", "field", "sports", "professional", "management", "library", "lokal", "unlad", "gate", "barriers", "around", "plants", "street"]
DAY = json.load(open(os.path.join(ROOT, "public/sky/sky.json")))["morning"]        # what skies.py made for the page, so that both have the same sky
SKY, GAIN = DAY.get("scan", "kloofendal_48d_partly_cloudy_puresky"), DAY.get("gain", 1.0)
HAZE, VEIL = (DAY[k] for k in ("haze", "veil"))        # light of the air near the horizon; colour and share of the humid air in front of the rest of the sky

AIR = (0.55, 0.75, 1.0)         # the air in front of distant things is darker and bluer than the haze at the horizon


class Tiles:
    def get(self, name, default=2.0): return look.tile(name) if name in look.SPEC else default
    __getitem__ = get


class Data:
    """Things placed as copies: D.put(kind, x, z, yaw, scale, y). Heights default to the ground."""

    def __init__(self):
        self.instances = {}

    def put(self, kind, x, z, yaw=0.0, s=1.0, y=None):
        try: from b_ground import level as ground        # finished level, kerbs included
        except ImportError: from site_plan import ground
        self.instances.setdefault(kind, []).append([round(x, 2), round(ground(x, z) if y is None else y, 3), round(z, 2), round(yaw, 3), round(s, 3)])


def make(mods, slopes=False):
    """Builds modules. `slopes` adds the real relief; without it everything stands on the two flat levels of site_plan."""
    K, D = Kit(), Data(); K.tile = Tiles(); K.owner = {}           # group -> module that made it
    for m in mods:
        t = time.time()
        try:
            mod = importlib.import_module("b_" + m)
        except ModuleNotFoundError as e:
            if e.name == "b_" + m: print("no module", m); continue
            raise
        if not hasattr(mod, "build"): print("not ready:", m); continue
        K.group = m; before = set(K.parts); mod.build(K, D); print(f"built {m} in {time.time() - t:.1f} s", flush=True)
        K.owner.update({g: m for g, _ in set(K.parts) - before if g != "COL"})
        for key in [k for k in K.parts if k[0] == "COL" and k not in before]:        # colliders remember their module
            V, F, U, S = K.parts.pop(key); v, f, u, s = K.parts.setdefault(("COL", m), ([], [], [], [])); n = len(v); v.extend(V); f.extend(tuple(i + n for i in q) for q in F); u.extend(U); s.extend(S)
    if "main" in mods: import b_directory; b_directory.build(K)
    if slopes: import terrain; terrain.shape(K, D)
    return K, D


def emit(K, mode="cycles"):
    names = {mat for (g, mat) in K.parts if g != "COL"}
    missing = sorted(n for n in names if n not in look.SPEC and n != "none")
    if missing: print("undefined surfaces:", missing)
    M = look.build(sorted(names), mode)
    parts, K.parts = K.parts, {k: v for k, v in K.parts.items() if k[0] != "COL"}
    objs = K.emit(M); K.parts = parts
    return objs


def sky(azimuth, elevation=None, strength=1.0, name=SKY, res="8k"):
    """The scanned sky, turned so that its sun stands at `azimuth` (degrees clockwise from north, campus frame)."""
    path = assets.hdri(name, res); S = bpy.context.scene
    side = path + ".sun"
    img = bpy.data.images.load(path)
    if not os.path.exists(side):
        w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); l = a.reshape(h, w, 4)[:, :, :3].sum(2)
        k = l > l.max() * 0.4; ys, xs = np.nonzero(k); open(side, "w").write(f"{xs.mean() / w} {ys.mean() / h}")
    u, v = map(float, open(side).read().split())
    W = bpy.data.worlds.new("sky"); S.world = W; W.use_nodes = True; nt = W.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = img; bg = nt.nodes["Background"]; bg.inputs[1].default_value = strength
    # an equirectangular picture has its centre at +X in Blender; +X is east here and +Y is north
    here = 90 - (u - 0.5) * -360                     # azimuth of the sun with no turn
    m = nt.nodes.new("ShaderNodeMapping"); c = nt.nodes.new("ShaderNodeTexCoord")
    m.inputs["Rotation"].default_value = (0, 0, math.radians(azimuth - here))
    nt.links.new(c.outputs["Generated"], m.inputs[0]); nt.links.new(m.outputs[0], env.inputs[0])
    own = nt.nodes.new("ShaderNodeVectorMath"); own.operation = "SCALE"; nt.links.new(env.outputs[0], own.inputs[0])
    # milky air above the horizon, the same curve as in src/world/sky.ts
    up = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(c.outputs["Generated"], up.inputs[0]); r = nt.nodes.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs[1].default_value, r.inputs[2].default_value = -0.012, 0.24; nt.links.new(up.outputs[2], r.inputs[0])
    def mix(share, a, b):
        x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; sides = [q for q in x.inputs if q.type == "RGBA"]
        for q, v in ((x.inputs[0], share), *zip(sides, (a, b))): nt.links.new(v, q) if isinstance(v, bpy.types.NodeSocket) else setattr(q, "default_value", v)
        return [q for q in x.outputs if q.type == "RGBA"][0]
    nt.links.new(mix(r.outputs[0], (*HAZE, 1), mix(VEIL[3], own.outputs[0], (*VEIL[:3], 1))), bg.inputs[0])
    own.inputs["Scale"].default_value = GAIN if name == SKY else 1.0; W.cycles.sampling_method = "MANUAL"; W.cycles.sample_map_resolution = 4096
    return (v - 0.5) * 180


def air(density=0.00007, reach=50000.0, end=5200.0):
    """Distance fades into the haze, as much as on two drone pictures of the campus from 1.1 and 3.2 km (February 2026), by the same rule as the fog of the web page. Uses the depth pass, because blended values at
    the edge of the sky would draw a pale line round everything."""
    S = bpy.context.scene; S.view_layers[0].use_pass_z = True
    g = bpy.data.node_groups.new("air", "CompositorNodeTree"); S.compositing_node_group = g; g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); n, L = g.nodes, g.links; r = n.new("CompositorNodeRLayers"); r.scene = S

    def calc(op, a, b=None):
        q = n.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            elif v is not None: L.new(v, q.inputs[i])
        return q.outputs[0]

    # A pixel on a ridge can be half land although the depth pass calls it sky. It takes the depth of the land beside it, or it would stay dark and draw a dotted line.
    near = n.new("CompositorNodeDilateErode"); near.inputs["Size"].default_value = -1; L.new(r.outputs["Depth"], near.inputs["Mask"]); sky_ = calc("GREATER_THAN", r.outputs["Depth"], reach)
    depth = calc("ADD", calc("MULTIPLY", calc("MINIMUM", r.outputs["Depth"], reach), calc("SUBTRACT", 1.0, sky_)), calc("MULTIPLY", near.outputs["Mask"], sky_))
    # At `end`, where the modelled land stops, the air closes and takes the colour of the sky at the horizon, so that no edge is left there.
    d = calc("MULTIPLY", depth, density); far = calc("POWER", calc("MULTIPLY", depth, 1 / end), 4.0); f = calc("SUBTRACT", 1.0, calc("EXPONENT", calc("MULTIPLY", calc("ADD", d, far), -1.0))); f = calc("MULTIPLY", f, calc("LESS_THAN", depth, reach))
    x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; A, B = [q for q in x.inputs if q.type == "RGBA"]; L.new(f, x.inputs[0]); L.new(r.outputs["Image"], A); y = n.new("ShaderNodeMix"); y.data_type = "RGBA"; a, b = [q for q in y.inputs if q.type == "RGBA"]; L.new(calc("MULTIPLY", f, f), y.inputs[0]); a.default_value, b.default_value = (*(t * v for t, v in zip(AIR, HAZE)), 1), (*HAZE, 1); L.new([q for q in y.outputs if q.type == "RGBA"][0], B)
    o = n.new("NodeGroupOutput"); L.new([q for q in x.outputs if q.type == "RGBA"][0], o.inputs[0]); S.render.use_compositing = True; S.render.compositor_device = "CPU"


def camera(name, x, y, z, tx, ty, tz, fov, blur=0.0):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); bpy.context.scene.collection.objects.link(c)
    c.data.sensor_width = 36; c.data.angle = math.radians(fov); c.data.clip_end = 6000; c.data.clip_start = 0.05
    c.location = (x, -z, y); c.rotation_euler = (Vector((tx, -tz, ty)) - c.location).to_track_quat("-Z", "Y").to_euler()
    if blur: c.data.dof.use_dof = True; c.data.dof.aperture_fstop = blur; c.data.dof.focus_distance = (Vector((tx, -tz, ty)) - c.location).length
    return c


def engine(w, h, spp, threads=0, exposure=0.35):
    addon_utils.enable("cycles"); S = bpy.context.scene; S.render.engine = "CYCLES"; C = S.cycles
    C.device = "CPU"; C.samples = spp; C.use_adaptive_sampling = True; C.adaptive_threshold = 0.02 if spp >= 64 else 0.05
    C.use_denoising = True; C.denoiser = "OPENIMAGEDENOISE"; C.denoising_input_passes = "RGB_ALBEDO_NORMAL"; C.denoising_prefilter = "ACCURATE"
    C.max_bounces = 7; C.diffuse_bounces = 3; C.glossy_bounces = 3; C.transmission_bounces = 5; C.transparent_max_bounces = 16; C.sample_clamp_indirect = 6.0; C.caustics_reflective = C.caustics_refractive = False
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = w, h, 100
    S.render.use_persistent_data = True
    if threads: S.render.threads_mode = "FIXED"; S.render.threads = threads
    # The picture is stored as linear light, four stops under, and grade() develops it. `exposure` adds stops to what the light meter there chooses; 0.35 is none.
    S.view_settings.view_transform = "Standard"; S.view_settings.look = "None"; S.view_settings.exposure = -STOPS; S["ev"] = exposure - 0.35
    S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_depth = "16"


STOPS = 4.0                      # room above white in the stored pictures
KEY = -1.9                       # log2 of the average brightness that needs no correction, as in src/render/grade.ts
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
FILTERS = np.array([[1.03, -0.01, -0.02], [-0.01, 0.97, 0.04], [0.0, 0.0, 1.0]], np.float32)        # colour filters of a phone sensor: skies lean a trace to cyan, greens to olive, neutrals stay


def light(png):
    """Linear light of a picture that engine() has set up."""
    i = bpy.data.images.load(os.path.abspath(png), check_existing=False); i.colorspace_settings.name = "Non-Color"; w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i)
    a = a.reshape(h, w, 4)[::-1, :, :3]; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4) * 2 ** STOPS


def _size(x, w, h, how=Image.BILINEAR):
    c = [np.asarray(Image.fromarray(np.ascontiguousarray(q, np.float32)).resize((w, h), how)) for q in (np.moveaxis(x, -1, 0) if x.ndim == 3 else [x])]
    return np.stack(c, -1) if x.ndim == 3 else c[0]


def _blur(x, r):
    """Soft blur over about r pixels."""
    h, w = x.shape[:2]; k = max(1.0, r / 2); a = _size(x, max(4, round(w / k)), max(4, round(h / k)), Image.BOX)
    for ax in (0, 1, 0, 1):
        p = np.pad(a, [(1, 1) if i == ax else (0, 0) for i in range(a.ndim)], mode="edge"); n = np.arange(a.shape[ax]); a = (np.take(p, n, ax) + 2 * np.take(p, n + 1, ax) + np.take(p, n + 2, ax)) / 4
    return _size(a, w, h)


def _box(x, r):
    for ax in (0, 1):
        p = np.pad(x, [(r + 1, r) if i == ax else (0, 0) for i in range(2)], mode="edge").cumsum(ax, dtype=np.float64); n = np.arange(x.shape[ax]); x = ((np.take(p, n + 2 * r + 1, ax) - np.take(p, n, ax)) / (2 * r + 1)).astype(np.float32)
    return x


def _areas(l):
    """Brightness of whole areas in stops, without the detail in them. Stops at edges (guided filter), so nothing gets a halo."""
    h, w = l.shape; s = _size(l, 240, max(8, round(240 * h / w)), Image.BOX); m = _box(s, 8); v = _box(s * s, 8) - m * m; a = v / (v + 0.35)
    return _size(_box(a, 8), w, h) * l + _size(_box(m * (1 - a), 8), w, h)


def _weights(h, w):
    yy, xx = np.mgrid[0:h, 0:w]; k = 0.12 + np.exp(-2.2 * (2.25 * ((xx + 0.5) / w - 0.5) ** 2 + 3.61 * ((yy + 0.5) / h - 0.58) ** 2)); return k / k.sum()


def meter(x):
    """log2 of the average brightness; the lower middle counts most, as in src/render/meter.ts."""
    return float((np.log2(np.clip(x @ LUMA, 0.004, 1.6)) * _weights(*x.shape[:2])).sum())


def white(x):
    """Brightness of the brightest patch of the picture, as in src/render/meter.ts."""
    l = np.minimum(x @ LUMA, 12); h, w = l.shape; return float(_size(l, 24, 14, Image.BOX).max())


def cast(x):
    """How blue the light of the picture is, in stops between red and blue. Warm pictures count as neutral, because grass and lamps would lose their colour."""
    r, b = (np.log2((x[..., i] + 0.004) / (x[..., 1] + 0.004)) for i in (0, 2)); return float(np.clip((np.clip((b - r) / 2, -1, 1) * _weights(*x.shape[:2])).sum(), 0, 0.6))


def develop(x, ev=0.0, sat=0.92, warm=0.0, vignette=0.04, glare=0.01, shade=0.22, bright=0.3, detail=1.2, contrast=1.0):
    """From linear light to the picture of a phone: half automatic exposure and white balance, a trace of stray light in the lens, areas in the
    shade lifted and bright sky held back without flattening what is in them, and a curve on which sunlit white really gets white. src/render/grade.ts
    does the same, so change both."""
    h, w = x.shape[:2]; blue = 0.35 * cast(x); gain = 2 ** (0.6 * (KEY - meter(x)) + ev - 0.12); top = white(x) * gain; x = x * gain * np.array([2 ** blue, 1, 2 ** -blue], np.float32)
    x = np.maximum(np.minimum(x, 12) @ FILTERS.T, 0); x = x * (1 - glare) + (_blur(x, w / 160) * 0.4 + _blur(x, w / 40) * 0.35 + _blur(x, w / 10) * 0.25) * glare
    l = np.log2(np.maximum(x @ LUMA, 1e-4)); b = _areas(l); lift = shade * 4.5 * np.tanh(np.maximum(-1.2 - b, 0) / 4.5) - bright * np.maximum(b + 1.2, 0)
    x = x * (2 ** (lift + (detail - 1) * (l - b)))[..., None]; x = np.where(x < 0.42, x, 0.42 + 0.58 * (1 - np.exp((0.42 - x) / 0.58)))
    c = np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055); y = (c @ LUMA)[..., None]; c = np.clip(y + (c - y) * sat, 0, 1); c = c + (c * c * (3 - 2 * c) - c) * contrast
    # Every picture gets its white: if even the brightest patch stays grey, what is bright moves up. Dark and middle tones stay.
    t = top * 2 ** (-bright * max(np.log2(max(top, 1e-4)) + 1.2, 0)); t = t if t < 0.42 else 0.42 + 0.58 * (1 - math.exp((0.42 - t) / 0.58)); t = 1.055 * max(t, 1e-6) ** (1 / 2.4) - 0.055; t = t * t * (3 - 2 * t)
    k = np.clip(((c @ LUMA)[..., None] - 0.55) / 0.4, 0, 1); a = np.clip(1 - 0.035 / max(1 - t, 0.035), 0, 0.7) if t > 0.6 else 0.0; c = 1 - (1 - c) * (1 - a * k * k * (3 - 2 * k))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r2 = (((xx + 0.5) / w - 0.5) ** 2 + (((yy + 0.5) / h - 0.5) * h / w) ** 2) / 0.33
    return np.clip(c * np.array([1 + warm, 1, 1 - warm], np.float32) * (1 - vignette * r2)[..., None], 0, 1).astype(np.float32), r2


def grade(png, out, grain=0.012, sat=0.92, warm=0.0, vignette=0.04, seed=1):
    """Develops a rendered picture and adds what is left of the camera: softer corners, sharpening, the soft blotches that a phone's noise filter leaves, and JPEG."""
    S = bpy.context.scene; ev = S.get("ev"); w0 = 1280
    if ev is None or S.view_settings.view_transform != "Standard":        # made with other settings: it is a finished picture already
        a = np.asarray(Image.open(png).convert("RGB"), np.float32) / 255; r2 = np.zeros(a.shape[:2], np.float32)
    else: a, r2 = develop(light(png), ev, sat, warm, vignette)
    h, w = a.shape[:2]; k = np.clip(r2 - 0.25, 0, 1)[..., None] * 0.7; a = a * (1 - k) + _blur(a, max(1.0, 1.6 * w / w0)) * k
    l = a @ LUMA; rng = np.random.default_rng(seed); spots = lambda f: _size(rng.normal(0, 1, (round(h / f) + 1, round(w / f) + 1)).astype(np.float32), w, h, Image.BICUBIC)
    f = max(1.0, w / w0); n = 0.8 * spots(1.7 * f) + 0.6 * spots(3.2 * f); a = a + (n * grain * 0.33 * (0.45 + 0.75 * (1 - l)) * (1 - 0.35 * np.clip((l - 0.4) * 4, 0, 1)))[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.0 * f, 28, 2)).save(out, quality=88, subsampling=2)


def beside(shot, ref, out):
    a, b = Image.open(shot).convert("RGB"), Image.open(ref).convert("RGB"); h = a.height
    b = b.resize((int(b.width * h / b.height), h), Image.LANCZOS); s = Image.new("RGB", (a.width + b.width + 8, h), "white"); s.paste(a, (0, 0)); s.paste(b, (a.width + 8, 0)); s.save(out, quality=92)


def scatter(D, only=("plants", "street", "people")):
    """Copies of trees, cars and people. Each kind comes from a module's hires(kind) -> list of objects standing at the origin."""
    S = bpy.context.scene
    for kind, rows in D.instances.items():
        src = None
        for m in only:
            try: mod = importlib.import_module("b_" + m)
            except ModuleNotFoundError: continue
            if hasattr(mod, "hires"): src = mod.hires(kind)
            if src: break
        if not src: print("no model for", kind, len(rows)); continue
        cols = []
        for i, group in enumerate(src if isinstance(src[0], (list, tuple)) else [src]):
            c = bpy.data.collections.new(f"{kind}_{i}"); [c.objects.link(o) for o in group]; cols.append(c)
            for o in group:
                for u in list(o.users_collection):
                    if u is not c: u.objects.unlink(o)
        for i, (x, y, z, r, s, *slope) in enumerate(rows):
            e = bpy.data.objects.new(f"{kind}.{i}", None); e.instance_type = "COLLECTION"; e.instance_collection = cols[i * 7919 % len(cols)]
            e.location = (x, -z, y); e.scale = (s, s, s); S.collection.objects.link(e)
            e.rotation_euler = (Vector((0, 0, 1)).rotation_difference(Vector((-slope[0], slope[1], 1))).to_matrix() @ Matrix.Rotation(r, 3, "Z")).to_euler() if any(slope) else (0, 0, r)


def main():
    p = argparse.ArgumentParser(); A = p.add_argument
    A("--mods", default="all"); A("--cam", action="append", required=True); A("--size", default="960x540"); A("--spp", type=int, default=24); A("--out", default=os.path.join(ROOT, "renders/tmp"))
    A("--ref"); A("--sun", default="152"); A("--sky", default=SKY, help="another scanned sky; aristea_wreck_puresky is bright broken cloud. The page and its light maps know only the default"); A("--exposure", type=float, default=0.35); A("--threads", type=int, default=int(os.environ.get("NEU_THREADS", 0))); A("--blur", type=float, default=0.0)
    A("--slopes", action="store_true", help="real relief instead of two flat levels; cameras are lifted with the ground"); A("--no-copies", action="store_true"); A("--floor", type=float, default=None, help="add a plain floor at this height"); A("--save", help="also store the scene as a .blend"); A("--raw", action="store_true", help="keeps the linear light of every picture as <name>_light.png")
    a = p.parse_args(); t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mods = ORDER if a.mods == "all" else a.mods.split(",")
    K, D = make(mods, a.slopes)
    if a.floor is not None or "ground" not in mods:
        K.group = "floor"; c = [float(v) for v in a.cam[0].split()[1:]]; y = (a.floor if a.floor is not None else 0.0) - 0.02
        K.poly("paving", [(c[3] - 150, y, c[5] - 150), (c[3] + 150, y, c[5] - 150), (c[3] + 150, y, c[5] + 150), (c[3] - 150, y, c[5] + 150)], (0, 1, 0))
    objs = emit(K)
    if not a.no_copies: scatter(D)
    w, h = map(int, a.size.split("x")); engine(w, h, a.spp, a.threads, a.exposure); sky(float(a.sun.split()[0]), name=a.sky); air()
    tris = sum(len(q.vertices) - 2 for o in objs for q in o.data.polygons); print("triangles", tris, "scene ready in", round(time.time() - t0, 1), "s", flush=True)
    if a.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=False)
    os.makedirs(a.out, exist_ok=True)
    for i, c in enumerate(a.cam):
        n, *v = c.split(); t = time.time(); v = [float(q) for q in v]
        if a.slopes: import terrain; v[1] += terrain.lift(v[0], v[2]); v[4] += terrain.lift(v[3], v[5])
        bpy.context.scene.camera = camera(n, *v, blur=a.blur)
        png = os.path.abspath(os.path.join(a.out, n + ".png")); bpy.context.scene.render.filepath = png; bpy.ops.render.render(write_still=True)
        jpg = png[:-4] + ".jpg"; grade(png, jpg); os.replace(png, png[:-4] + "_light.png") if a.raw else os.remove(png); print("rendered", jpg, round(time.time() - t, 1), "s", flush=True)
        if a.ref and i == 0: beside(jpg, a.ref, png[:-4] + "_vs.jpg"); print("comparison", png[:-4] + "_vs.jpg")


if __name__ == "__main__":
    main()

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
ORDER = ["ground", "main", "integrated", "field", "sports", "professional", "management", "library", "lokal", "unlad", "gate", "around", "plants", "street"]
SKY = "kloofendal_48d_partly_cloudy_puresky"
HAZE, VEIL = (json.load(open(os.path.join(ROOT, "public/sky/sky.json")))["morning"][k] for k in ("haze", "veil"))        # light of the air near the horizon; colour and share of the humid air in front of the rest of the sky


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
    # milky air above the horizon, the same curve as in src/world/sky.ts
    up = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(c.outputs["Generated"], up.inputs[0]); r = nt.nodes.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs[1].default_value, r.inputs[2].default_value = -0.012, 0.16; nt.links.new(up.outputs[2], r.inputs[0])
    def mix(share, a, b):
        x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; sides = [q for q in x.inputs if q.type == "RGBA"]
        for q, v in ((x.inputs[0], share), *zip(sides, (a, b))): nt.links.new(v, q) if isinstance(v, bpy.types.NodeSocket) else setattr(q, "default_value", v)
        return [q for q in x.outputs if q.type == "RGBA"][0]
    nt.links.new(mix(r.outputs[0], (*HAZE, 1), mix(VEIL[3], env.outputs[0], (*VEIL[:3], 1))), bg.inputs[0])
    W.cycles.sampling_method = "MANUAL"; W.cycles.sample_map_resolution = 4096
    return (v - 0.5) * 180


def air(density=0.00085, reach=5000.0):
    """Distance fades into the haze, by the same rule as the fog of the web page. Uses the depth pass, because blended values at
    the edge of the sky would draw a pale line round everything."""
    S = bpy.context.scene; S.view_layers[0].use_pass_z = True
    g = bpy.data.node_groups.new("air", "CompositorNodeTree"); S.compositing_node_group = g; g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); n, L = g.nodes, g.links; r = n.new("CompositorNodeRLayers"); r.scene = S

    def calc(op, a, b=None):
        q = n.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            elif v is not None: L.new(v, q.inputs[i])
        return q.outputs[0]

    d = calc("MULTIPLY", r.outputs["Depth"], density); f = calc("SUBTRACT", 1.0, calc("EXPONENT", calc("MULTIPLY", calc("MULTIPLY", d, d), -1.0))); f = calc("MULTIPLY", f, calc("LESS_THAN", r.outputs["Depth"], reach))
    x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; A, B = [q for q in x.inputs if q.type == "RGBA"]; L.new(f, x.inputs[0]); L.new(r.outputs["Image"], A); B.default_value = (*(0.92 * v for v in HAZE), 1)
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
    S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = exposure
    S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_depth = "16"


def grade(png, out, grain=0.012, sat=1.14, warm=0.012, vignette=0.16, seed=1):
    """What a phone or a mirrorless camera adds: glow, a soft curve, falling corners, a trace of colour fringing and grain."""
    a = np.asarray(Image.open(png).convert("RGB"), np.float32) / 255
    h, w = a.shape[:2]
    blur = lambda x, r: np.asarray(Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    glow = blur(np.clip((a - 0.78) / 0.22, 0, 1) * a, w / 90); a = 1 - (1 - a) * (1 - glow * 0.16)
    l = a @ np.array([0.2126, 0.7152, 0.0722], np.float32); a = l[..., None] + (a - l[..., None]) * sat
    a = np.clip(a, 0, 1); a = a * 0.86 + (a * a * (3 - 2 * a)) * 0.14
    a[..., 0] *= 1 + warm; a[..., 2] *= 1 - warm
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r2 = ((xx / w - 0.5) ** 2 + ((yy / h - 0.5) * h / w) ** 2) / 0.33
    a *= (1 - vignette * r2)[..., None]
    if w >= 900:
        k = 0.6 / w                                    # half a pixel of lateral colour at the edges
        for ch, s in ((0, 1 + k), (2, 1 - k)):
            im = Image.fromarray((np.clip(a[..., ch], 0, 1) * 255).astype(np.uint8)); a[..., ch] = np.asarray(im.transform((w, h), Image.AFFINE, (1 / s, 0, w / 2 * (1 - 1 / s), 0, 1 / s, h / 2 * (1 - 1 / s)), Image.BICUBIC), np.float32) / 255
    rng = np.random.default_rng(seed); n = rng.normal(0, 1, (h, w, 1)).astype(np.float32) * 0.75 + rng.normal(0, 1, (h, w, 3)).astype(np.float32) * 0.25
    a += n * grain * (0.35 + 0.65 * (1 - l[..., None]))
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.1, 45, 2)).save(out, quality=93, subsampling=0)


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
    A("--ref"); A("--sun", default="152"); A("--exposure", type=float, default=0.35); A("--threads", type=int, default=int(os.environ.get("NEU_THREADS", 0))); A("--blur", type=float, default=0.0)
    A("--slopes", action="store_true", help="real relief instead of two flat levels; cameras are lifted with the ground"); A("--no-copies", action="store_true"); A("--floor", type=float, default=None, help="add a plain floor at this height"); A("--save", help="also store the scene as a .blend")
    a = p.parse_args(); t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mods = ORDER if a.mods == "all" else a.mods.split(",")
    K, D = make(mods, a.slopes)
    if a.floor is not None or "ground" not in mods:
        K.group = "floor"; c = [float(v) for v in a.cam[0].split()[1:]]; y = (a.floor if a.floor is not None else 0.0) - 0.02
        K.poly("paving", [(c[3] - 150, y, c[5] - 150), (c[3] + 150, y, c[5] - 150), (c[3] + 150, y, c[5] + 150), (c[3] - 150, y, c[5] + 150)], (0, 1, 0))
    objs = emit(K)
    if not a.no_copies: scatter(D)
    w, h = map(int, a.size.split("x")); engine(w, h, a.spp, a.threads, a.exposure); sky(float(a.sun.split()[0])); air()
    tris = sum(len(q.vertices) - 2 for o in objs for q in o.data.polygons); print("triangles", tris, "scene ready in", round(time.time() - t0, 1), "s", flush=True)
    if a.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=False)
    os.makedirs(a.out, exist_ok=True)
    for i, c in enumerate(a.cam):
        n, *v = c.split(); t = time.time(); v = [float(q) for q in v]
        if a.slopes: import terrain; v[1] += terrain.lift(v[0], v[2]); v[4] += terrain.lift(v[3], v[5])
        bpy.context.scene.camera = camera(n, *v, blur=a.blur)
        png = os.path.abspath(os.path.join(a.out, n + ".png")); bpy.context.scene.render.filepath = png; bpy.ops.render.render(write_still=True)
        jpg = png[:-4] + ".jpg"; grade(png, jpg); os.remove(png); print("rendered", jpg, round(time.time() - t, 1), "s", flush=True)
        if a.ref and i == 0: beside(jpg, a.ref, png[:-4] + "_vs.jpg"); print("comparison", png[:-4] + "_vs.jpg")


if __name__ == "__main__":
    main()

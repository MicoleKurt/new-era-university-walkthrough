"""Traces the light of the page's own models on the texture coordinates they already have, so that new light always fits them.

    node blender/dump_models.mjs public blender/shipped          # the models as plain arrays
    python blender/trace_shipped.py main --out DIR [--minutes 200] [--spp 640]

Every map gets two pictures: what the sky and the lamps give, and what sunlit surfaces send on. blender/fit_light.py cleans and joins them.
The surface that light is measured on floats a few millimetres in front of the real one, so nothing that touches a wall leaves a black rim.
"""
import gzip
import json
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
SIDE = dict(main=3072, integrated=3072, ground=3072, professional=1536, management=2304, library=2304, lokal=1536, sports=2304, gym=1536, gate=1536, unlad=2304, entrance_in=1536)
ROOMS = ("gym", "unlad", "library", "sports", "management", "entrance_in")
arg = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
lin = lambda h: [((v / 255 + 0.055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in bytes.fromhex(h[1:])]


def load(folder):
    head = json.load(open(os.path.join(folder, "head.json"))); raw = gzip.open(os.path.join(folder, "data.bin.gz")).read(); size = dict(pos="f4", idx="u4", col="u1", uv="f4", nor="i1")
    for p in head["parts"]:
        for k, t in size.items(): p[k] = np.frombuffer(raw, t, p[k][1], p[k][0])
        p["pos"] = p["pos"].reshape(-1, 3)[:, [0, 2, 1]] * np.array([1, -1, 1], np.float32); p["nor"] = p["nor"].reshape(-1, 3)[:, [0, 2, 1]] * np.array([1, -1, 1], np.float32) / 127
        p["idx"] = p["idx"].reshape(-1, 3).astype(np.int32); p["col"] = (p["col"].reshape(-1, 3) / 255.0) ** 2; p["uv"] = p["uv"].reshape(-1, 2)
    return head


def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); nt.links.new(d.outputs[0], o.inputs[0]); return m, nt, d, o


def materials(lamps):
    made = {}
    m, nt, d, o = nodes("paint"); a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; nt.links.new(a.outputs[0], d.inputs[0]); made["paint"] = m
    m, nt, d, o = nodes("leaf"); d.inputs[0].default_value = (0.09, 0.14, 0.04, 1); t = nt.nodes.new("ShaderNodeBsdfTransparent"); x = nt.nodes.new("ShaderNodeMixShader"); x.inputs[0].default_value = 0.6; nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(d.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0]); made["leaf"] = m
    m, nt, d, o = nodes("clear"); t = nt.nodes.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (0.85, 0.85, 0.85, 1); nt.links.new(t.outputs[0], o.inputs[0]); made["clear"] = m
    m, nt, d, o = nodes("probe"); d.inputs[0].default_value = (0.8, 0.8, 0.8, 1); made["probe"] = m
    for n, s in lamps.items():
        if not s: continue
        m, nt, d, o = nodes("LAMP_" + n); c = (*lin(s[0]), 1); d.inputs[0].default_value = c; e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = c; e.inputs[1].default_value = s[1]; b = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(d.outputs[0], b.inputs[0]); nt.links.new(e.outputs[0], b.inputs[1]); nt.links.new(b.outputs[0], o.inputs[0]); made["LAMP_" + n] = m
    return made


def kind(p, made):
    n = p["mat"].split(".")[0]
    return n if n in made else "leaf" if n.startswith("LEAF") else "clear" if p["alpha"] == "BLEND" else "paint"


def mesh(name, parts, colour=True, uv=False, lift=0.0):
    base = np.cumsum([0, *(len(p["pos"]) for p in parts)]); V = np.concatenate([p["pos"] for p in parts]); N = np.concatenate([p["nor"] for p in parts]); F = np.concatenate([p["idx"] + b for p, b in zip(parts, base)])
    if lift: V = V + N * lift
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(calc_edges=True)
    if colour: c = np.concatenate([p["col"] for p in parts]); a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.column_stack([np.minimum(c * 0.95, 0.88), np.ones(len(c))]).astype(np.float32).ravel())
    if uv: u = np.concatenate([p["uv"] for p in parts])[F.ravel()]; l = me.uv_layers.new(name="Light"); l.data.foreach_set("uv", np.column_stack([u[:, 0], 1 - u[:, 1]]).astype(np.float32).ravel())
    if uv: me.normals_split_custom_set_from_vertices(N.astype(np.float32))
    return me


def scene(head, lamps):
    S = bpy.context.scene; made = materials(lamps); todo = {}
    for p in head["parts"]: todo.setdefault((p.get("prop"), p["file"], kind(p, made)), []).append(p)
    props = {}
    for (prop, file, k), parts in todo.items():
        me = mesh(f"{prop or file}_{k}", parts); me.materials.append(made[k])
        if prop: props.setdefault(prop, []).append(me)
        else: S.collection.objects.link(bpy.data.objects.new(me.name, me))
    from mathutils import Euler, Matrix
    n = 0
    for prop, rows in head["inst"].items():
        for r in rows:
            x, y, z, yaw, size, *rest = r; m = Matrix.Translation((x, -z, y)) @ Euler((0, 0, yaw)).to_matrix().to_4x4() @ Matrix.Scale(size, 4)
            for me in props.get(prop, ()): o = bpy.data.objects.new(prop, me); o.matrix_world = m; S.collection.objects.link(o); n += 1
    print(len(S.collection.objects), "objects,", n, "of them placed", flush=True); return made


def main():
    name = sys.argv[1]; out = arg("--out", "."); os.makedirs(out, exist_ok=True); limit = arg("--minutes", 200.0) * 60; want = arg("--spp", 640); step = arg("--step", 64); side = int(SIDE[name] * arg("--scale", 1.0))
    bpy.ops.wm.read_factory_settings(use_empty=True); import addon_utils; addon_utils.enable("cycles"); import bake
    head = load(os.path.join(HERE, "shipped")); made = scene(head, json.load(open(os.path.join(HERE, "shipped/lamps.json")))); S = bpy.context.scene
    S.render.engine = "CYCLES"; C = S.cycles; C.device = "CPU"; C.use_denoising = False; C.use_adaptive_sampling = False; C.max_bounces = C.diffuse_bounces = 8; C.transparent_max_bounces = 12; C.glossy_bounces = 0; C.sample_clamp_indirect = 12; S.render.use_persistent_data = True
    if os.environ.get("NEU_THREADS"): S.render.threads_mode = "FIXED"; S.render.threads = int(os.environ["NEU_THREADS"])
    sun, bg, *_ = bake.lights(ROOT); mine = [p for p in head["parts"] if p.get("map") == name]; ground = name == "ground"
    me = mesh("target", mine, colour=False, uv=True, lift=0.025 if ground else 0.006); me.materials.append(made["probe"]); o = bpy.data.objects.new("target", me); S.collection.objects.link(o)
    o.visible_diffuse = o.visible_shadow = o.visible_glossy = o.visible_transmission = False
    img = bpy.data.images.new("bake", side, side, alpha=True, float_buffer=True); img.colorspace_settings.name = "Non-Color"; nt = made["probe"].node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.nodes.active = t; bake.select(o)
    lamps = [(x.inputs[1], x.inputs[1].default_value) for m in made.values() for x in m.node_tree.nodes if x.type == "EMISSION"]

    def read(): a = np.empty(side * side * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(side, side, 4)[::-1]

    def run(samples, **way):
        S.cycles.samples = samples; b = S.render.bake; b.use_pass_direct, b.use_pass_indirect, b.use_pass_color = way["direct"], way["indirect"], False; b.margin = 0; b.use_clear = True; bpy.ops.object.bake(type="DIFFUSE", target="IMAGE_TEXTURES", margin=0); return read()

    began = time.time(); total = [np.zeros((side, side, 3), np.float32) for _ in range(2)]; done = [0, 0]; longest = 0
    if name in ROOMS: want = int(want * 1.6)
    while done[0] < want and time.time() - began + longest * 1.2 < limit:
        t0 = time.time(); S.cycles.seed = done[0] + 7 + arg("--seed", 0) * 9973
        sun.hide_render = True; bg.inputs[1].default_value = 1
        for q, v in lamps: q.default_value = v
        a = run(step, direct=True, indirect=True); hit = a[..., 3] > 0; total[0] += a[..., :3] * step; done[0] += step
        sun.hide_render = False; bg.inputs[1].default_value = 0
        for q, _ in lamps: q.default_value = 0
        half = max(1, step // 2); total[1] += run(half, direct=False, indirect=True)[..., :3] * half; done[1] += half
        longest = max(longest, time.time() - t0); print(name, done, f"{time.time() - began:.0f} s", flush=True)
    for k, a, n in zip(("sky", "sun"), total, done): np.savez_compressed(os.path.join(out, f"{name}_{k}_{arg('--seed', 0)}.npz"), v=np.round(np.sqrt(np.clip(a / max(n, 1) / 5.2, 0, 1)) * 2047).astype(np.uint16), hit=np.packbits(hit), n=n)
    print("saved", name, done, flush=True)


if __name__ == "__main__": main()

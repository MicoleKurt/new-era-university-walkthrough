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
THROUGH = 0.2          # share of the light that tent cloth sends to its other side. The models have a face for each side, two centimetres apart
ROOMS = ("gym", "unlad", "library", "sports", "management", "entrance_in")
arg = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
lin = lambda h: [((v / 255 + 0.055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in bytes.fromhex(h[1:])]


def load(folder):
    head = json.load(open(os.path.join(folder, "head.json"))); raw = gzip.open(os.path.join(folder, "data.bin.gz")).read(); size = dict(pos="f4", idx="u4", col="u1", uv="f4", nor="i1")
    for p in head["parts"]:
        for k, t in size.items(): p[k] = np.frombuffer(raw, t, p[k][1], p[k][0])
        p["pos"] = p["pos"].reshape(-1, 3)[:, [0, 2, 1]] * np.array([1, -1, 1], np.float32); p["nor"] = p["nor"].reshape(-1, 3)[:, [0, 2, 1]] * np.array([1, -1, 1], np.float32) / np.float32(127)
        p["idx"] = p["idx"].reshape(-1, 3).astype(np.int32); p["col"] = (p["col"].reshape(-1, 3) / np.float32(255)) ** 2; p["uv"] = p["uv"].reshape(-1, 2)
    return head


def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); nt.links.new(d.outputs[0], o.inputs[0]); return m, nt, d, o


def materials(lamps):
    made = {}
    m, nt, d, o = nodes("paint"); a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; nt.links.new(a.outputs[0], d.inputs[0]); made["paint"] = m
    m, nt, d, o = nodes("leaf"); d.inputs[0].default_value = (0.09, 0.14, 0.04, 1); t = nt.nodes.new("ShaderNodeBsdfTransparent"); x = nt.nodes.new("ShaderNodeMixShader"); x.inputs[0].default_value = 0.6; nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(d.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0]); made["leaf"] = m
    m, nt, d, o = nodes("clear"); t = nt.nodes.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (0.85, 0.85, 0.85, 1); nt.links.new(t.outputs[0], o.inputs[0]); made["clear"] = m
    # A sheet of tent cloth lets a part of the light through, so it glows from below when the sun is on it.
    m, nt, d, o = nodes("cloth"); a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; t = nt.nodes.new("ShaderNodeBsdfTranslucent"); x = nt.nodes.new("ShaderNodeMixShader"); x.inputs[0].default_value = THROUGH ** 0.5; nt.links.new(a.outputs[0], d.inputs[0]); nt.links.new(a.outputs[0], t.inputs[0]); nt.links.new(d.outputs[0], x.inputs[1]); nt.links.new(t.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0]); made["cloth"] = m
    m, nt, d, o = nodes("probe"); d.inputs[0].default_value = (0.8, 0.8, 0.8, 1); made["probe"] = m
    for n, s in lamps.items():
        if not s: continue
        m, nt, d, o = nodes("LAMP_" + n); c = (*lin(s[0]), 1); d.inputs[0].default_value = c; e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = c; e.inputs[1].default_value = s[1]; b = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(d.outputs[0], b.inputs[0]); nt.links.new(e.outputs[0], b.inputs[1]); nt.links.new(b.outputs[0], o.inputs[0]); made["LAMP_" + n] = m
    return made


def kind(p, made):
    n = p["mat"].split(".")[0]
    return n if n in made else "leaf" if n.startswith("LEAF") else "clear" if p["alpha"] == "BLEND" else "cloth" if n == "fabric" else "paint"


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


def small(name, head, made, out, spp, passes):
    """Light for the corners of small parts, which keep it in their vertices. Measured a little inside every face, so that corners touching a wall do not turn black."""
    mine = [p for p in head["parts"] if p.get("small") and p["file"] == name]; P, N, C = [], [], []
    for p in mine:
        q = p["pos"][p["idx"]]; c = q.mean(1, keepdims=True); at = c + (q - c) * 0.78; n = len(p["pos"]); k = p["idx"].ravel(); w = np.maximum(np.bincount(k, minlength=n), 1)[:, None]
        P.append(np.stack([np.bincount(k, at.reshape(-1, 3)[:, i], n) for i in range(3)], 1) / w); N.append(p["nor"]); C.append(np.full(n, kind(p, made) == "cloth"))
    P, N, C = np.vstack(P), np.vstack(N), np.concatenate(C); N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); behind = np.nonzero(C)[0]; n = len(P); print(name, n, "corners", len(behind), "on cloth", flush=True)
    # one tiny triangle for every point, turned the way its face looks, and a second one behind cloth
    P2 = np.vstack([P + N * 0.005, P[behind] - N[behind] * 0.032]); N2 = np.vstack([N, -N[behind]]); a = np.cross(N2, np.where(np.abs(N2[:, 2:3]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]])); a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); b = np.cross(N2, a); r = 0.003
    V = np.stack([P2 + a * r, P2 + b * r, P2 - (a + b) * r], 1).reshape(-1, 3).astype(np.float32); me = bpy.data.meshes.new("probe"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(len(V)); me.loops.foreach_set("vertex_index", np.arange(len(V), dtype=np.int32)); me.polygons.add(len(P2)); me.polygons.foreach_set("loop_start", np.arange(0, len(V), 3, dtype=np.int32)); me.update(calc_edges=True)
    me.materials.append(made["probe"]); ca = me.color_attributes.new("Light", "FLOAT_COLOR", "POINT"); me.color_attributes.active_color = ca; o = bpy.data.objects.new("probe", me); S = bpy.context.scene; S.collection.objects.link(o); o.visible_diffuse = o.visible_shadow = o.visible_glossy = o.visible_transmission = False
    import bake; bake.select(o)

    def run(samples, direct, indirect):
        S.cycles.samples = samples; b = S.render.bake; b.use_pass_direct, b.use_pass_indirect, b.use_pass_color = direct, indirect, False; b.use_clear = True; bpy.ops.object.bake(type="DIFFUSE", target="VERTEX_COLORS")
        x = np.empty(len(V) * 4, np.float32); me.color_attributes["Light"].data.foreach_get("color", x); return x.reshape(-1, 3, 4).mean(1)[:, :3]

    sky, far, sun = passes(run, spp); light = sky[:n] + far[:n]; light[behind] += (sky + far + sun)[n:] * THROUGH / (1 - THROUGH)
    _, i = np.unique(np.hstack([np.round(P * 50), np.round(N * 4)]).astype(np.int32), axis=0, return_inverse=True); i = i.ravel(); m = np.bincount(i); light = np.stack([np.bincount(i, light[:, k]) / m for k in range(3)], 1)[i]
    np.savez_compressed(os.path.join(out, f"small_{name}.npz"), light=light.astype(np.float32), count=np.array([len(p["pos"]) for p in mine])); print("saved small", name, flush=True)


def main():
    name = sys.argv[1]; out = arg("--out", "."); os.makedirs(out, exist_ok=True); limit = arg("--minutes", 200.0) * 60; want = arg("--spp", 640); step = arg("--step", 64); side = int(SIDE.get(name, 0) * arg("--scale", 1.0))
    bpy.ops.wm.read_factory_settings(use_empty=True); import addon_utils; addon_utils.enable("cycles"); import bake
    head = load(os.path.join(HERE, "shipped")); made = scene(head, json.load(open(os.path.join(HERE, "shipped/lamps.json")))); S = bpy.context.scene
    S.render.engine = "CYCLES"; C = S.cycles; C.device = "CPU"; C.use_denoising = False; C.use_adaptive_sampling = False; C.max_bounces = C.diffuse_bounces = 8; C.transparent_max_bounces = 12; C.glossy_bounces = 0; C.sample_clamp_indirect = 12; S.render.use_persistent_data = True
    head["parts"] = [p for p in head["parts"] if p.get("map") == name or p.get("small") and p["file"] == name[6:]]; import gc; gc.collect()          # Blender has its own copy now
    if os.environ.get("NEU_THREADS"): S.render.threads_mode = "FIXED"; S.render.threads = int(os.environ["NEU_THREADS"])
    sun, bg, *_ = bake.lights(ROOT); lamps = [(x.inputs[1], x.inputs[1].default_value) for m in made.values() for x in m.node_tree.nodes if x.type == "EMISSION"]

    def shine(day):
        """The sky and the lamps, or the sun alone."""
        sun.hide_render = not day; bg.inputs[1].default_value = 0 if day else 1
        for q, v in lamps: q.default_value = 0 if day else v

    if name.startswith("small-"):
        def passes(run, spp): shine(False); sky = run(spp, True, True); shine(True); return sky, run(spp // 2, False, True), run(16, True, False)
        return small(name[6:], head, made, out, want, passes)
    mine = [p for p in head["parts"] if p.get("map") == name]; ground = name == "ground"
    if any(a.startswith("--box=") for a in sys.argv):          # only what lies between x0,z0,x1,z1
        x0, z0, x1, z1 = (float(v) for v in next(a for a in sys.argv if a.startswith("--box="))[6:].split(","))
        for p in mine: c = p["pos"][p["idx"]].mean(1); p["idx"] = p["idx"][(c[:, 0] > x0) & (c[:, 0] < x1) & (-c[:, 1] > z0) & (-c[:, 1] < z1)]
        mine = [p for p in mine if len(p["idx"])]
    me = mesh("target", mine, colour=False, uv=True, lift=0.025 if ground else 0.006); me.materials.append(made["probe"]); o = bpy.data.objects.new("target", me); S.collection.objects.link(o)
    o.visible_diffuse = o.visible_shadow = o.visible_glossy = o.visible_transmission = False
    img = bpy.data.images.new("bake", side, side, alpha=True, float_buffer=True); img.colorspace_settings.name = "Non-Color"; nt = made["probe"].node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.nodes.active = t; bake.select(o)

    def read(): a = np.empty(side * side * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(side, side, 4)[::-1]

    def run(samples, **way):
        S.cycles.samples = samples; b = S.render.bake; b.use_pass_direct, b.use_pass_indirect, b.use_pass_color = way["direct"], way["indirect"], False; b.margin = 0; b.use_clear = True; bpy.ops.object.bake(type="DIFFUSE", target="IMAGE_TEXTURES", margin=0); return read()

    began = time.time(); total = [np.zeros((side, side, 3), np.float32) for _ in range(2)]; done = [0, 0]; longest = 0
    if name in ROOMS: want = int(want * 1.6)
    while done[0] < want and time.time() - began + longest * 1.2 < limit:
        t0 = time.time(); S.cycles.seed = done[0] + 7 + arg("--seed", 0) * 9973
        shine(False)
        a = run(step, direct=True, indirect=True); hit = a[..., 3] > 0; total[0] += a[..., :3] * step; done[0] += step
        shine(True)
        half = max(1, step // 2); total[1] += run(half, direct=False, indirect=True)[..., :3] * half; done[1] += half
        longest = max(longest, time.time() - t0); print(name, done, f"{time.time() - began:.0f} s", flush=True)
    for k, a, n in zip(("sky", "sun"), total, done): np.savez_compressed(os.path.join(out, f"{name}_{k}_{arg('--seed', 0)}.npz"), v=np.round(np.sqrt(np.clip(a / max(n, 1) / 5.2, 0, 1)) * 2047).astype(np.uint16), hit=np.packbits(hit), n=n)
    print("saved", name, done, flush=True)


if __name__ == "__main__": main()

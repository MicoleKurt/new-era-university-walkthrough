"""Path-traced soft shading for the campus: how much sky each surface sees, stored as occlusion maps on a second UV set.

Faces are packed as rectangles into one atlas per group of buildings. The ground is mapped straight from above.
"""
import json
import math
import os
import time

import addon_utils
import bmesh
import bpy
import numpy as np
from mathutils import Matrix

ATLAS = {"main": "main", "portico": "main", "integrated": "school", "professional": "other", "management": "other", "library": "other", "chapel": "other",
         "walls": "other", "rotunda": "other", "walkway": "other", "ground": "ground", "kerb": "ground"}
SIZE = {"main": 2048, "school": 2048, "other": 2048, "ground": 2048}
SKIP = ("COL_", "city", "flags", "signs", "perimeter")


def face_rects(me):
    """Every polygon laid flat along its longest edge: corner coordinates in metres, starting at zero."""
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    out = []
    for p in me.polygons:
        q = v[list(p.vertices)]
        n = np.array(p.normal)
        e = np.roll(q, -1, 0) - q
        L = np.linalg.norm(e, axis=1)
        u = e[int(np.argmax(L))] / max(L.max(), 1e-9)
        w = np.cross(n, u)
        f = np.stack([q @ u, q @ w], 1)
        out.append(f - f.min(0))
    return out


def pack(sizes, side):
    """Shelf packing. Returns pixels per metre and the lower-left pixel of every rectangle."""
    order = np.lexsort((-sizes[:, 0], -sizes[:, 1]))
    def attempt(d):
        px = np.ceil(np.maximum(sizes * d, 1.0)).astype(int) + 3
        px = np.minimum(px, side)
        pos = np.zeros_like(px); x = y = h = 0
        for i in order:
            w, k = px[i]
            if x + w > side:
                x, y, h = 0, y + h, 0
            if y + k > side:
                return None
            pos[i] = (x, y); x += w; h = max(h, k)
        return pos, px
    lo, hi, best = 1.0, 60.0, None
    for _ in range(14):
        mid = (lo + hi) / 2
        a = attempt(mid)
        if a is None: hi = mid
        else: lo, best = mid, (mid, *a)
    return best


def add_uvs(objs, side, bounds=None):
    if bounds:
        x0, y0, x1, y1 = bounds
        for o in objs:
            me = o.data; uv = me.uv_layers.new(name="AO")
            v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
            li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
            uv.data.foreach_set("uv", np.stack([(v[li, 0] - x0) / (x1 - x0), (v[li, 1] - y0) / (y1 - y0)], 1).ravel().astype(np.float32))
        return None
    rects = [face_rects(o.data) for o in objs]
    flat = [f for r in rects for f in r]
    d, pos, px = pack(np.array([f.max(0) for f in flat]), side)
    print("atlas", len(flat), "faces at", round(d, 1), "px/m", flush=True)
    k = 0
    for o, r in zip(objs, rects):
        uv = o.data.uv_layers.new(name="AO"); buf = []
        for f in r:
            size = np.maximum(f.max(0), 1e-6)
            inner = np.maximum(px[k] - 3, 1)
            buf.append((pos[k] + 1.5 + f / size * inner) / side); k += 1
        uv.data.foreach_set("uv", np.vstack(buf).ravel().astype(np.float32))
    return pos, px


def smooth(a, rects):
    """Blur that never crosses from one surface to the next, so noise goes and corners stay crisp."""
    k = np.array([1, 4, 6, 4, 1], np.float32) / 16
    def pass_(b):
        for axis in (0, 1):
            q = np.pad(b, [(2, 2) if i == axis else (0, 0) for i in (0, 1)], mode="edge")
            b = sum(w * np.take(q, np.arange(i, i + b.shape[axis]), axis) for i, w in enumerate(k))
        return b
    if rects is None:
        return pass_(pass_(a))
    for (x, y), (w, h) in zip(*rects):
        x0, x1, y0, y1 = x + 1, x + w - 1, y + 1, y + h - 1
        if x1 - x0 > 2 or y1 - y0 > 2:
            b = a[y0:y1, x0:x1]
            for _ in range(3): b = pass_(b)
            a[y0:y1, x0:x1] = b
            # refresh the one-pixel rim that texture filtering reads
            a[y0 - 1, x0:x1], a[y1, x0:x1] = b[0], b[-1]
            a[y0 - 1:y1 + 1, x0 - 1], a[y0 - 1:y1 + 1, x1] = np.r_[b[0, 0], b[:, 0], b[-1, 0]], np.r_[b[0, -1], b[:, -1], b[-1, -1]]
    return a


def occluders(root, data):
    """Trees, cars and lamps, so that they shade the ground and walls."""
    path = os.path.join(root, "public/models/props.glb")
    if not os.path.exists(path):
        return []
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    src = {o.name.split(".")[0]: o for o in new if o.type == "MESH"}
    # leaves become fewer, solid cards: testing their cut-out texture for every ray is far too slow
    plain = bpy.data.materials.new("occluder"); rng = np.random.default_rng(1)
    for o in src.values():
        leaf = [i for i, m in enumerate(o.data.materials) if m and m.name.startswith("LEAF_")]
        if leaf:
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in leaf and rng.random() < 0.62], context="FACES")
            bm.to_mesh(o.data); bm.free()
        for i in range(len(o.data.materials)): o.data.materials[i] = plain
    made = []
    for k, rows in data["instances"].items():
        if k not in src: continue
        base = src[k].matrix_world.copy()
        for x, y, z, r, s in rows:
            c = src[k].copy(); c.parent = None
            c.matrix_world = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(r, 4, "Z") @ Matrix.Scale(s, 4) @ base
            bpy.context.scene.collection.objects.link(c); made.append(c)
    for o in new: o.hide_render = True
    return made + new


def use_ao(mat, image, bake):
    """Copy of a material whose occlusion comes from the baked map on the second UV set."""
    m = mat.copy(); m.name = f"{mat.name}_{image.name}"
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = image
    u = nt.nodes.new("ShaderNodeUVMap"); u.uv_map = "AO"; nt.links.new(u.outputs[0], t.inputs[0])
    g = next((n for n in nt.nodes if n.type == "GROUP" and n.node_tree and n.node_tree.name == "glTF Material Output"), None)
    if g is None:
        from surfaces import _occlusion_group
        g = nt.nodes.new("ShaderNodeGroup"); g.node_tree = _occlusion_group()
    for l in list(g.inputs["Occlusion"].links): nt.links.remove(l)
    sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(t.outputs["Color"], sep.inputs[0]); nt.links.new(sep.outputs[0], g.inputs["Occlusion"])
    nt.nodes.active = t
    return m


def bake(objs, root, tex_dir, data, ground, samples=24, distance=14.0):
    S = bpy.context.scene
    addon_utils.enable("cycles")
    S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = samples; S.cycles.use_denoising = False
    S.world = S.world or bpy.data.worlds.new("w"); S.world.light_settings.distance = distance
    S.render.bake.margin = 3; S.render.bake.use_clear = True
    sets = {}
    for o in objs:
        if o.name.startswith(SKIP): continue
        a = ATLAS.get(o.name.split("_")[0])
        if a: sets.setdefault(a, []).append(o)
    extra = occluders(root, data)
    for o in objs:
        if o.name.startswith("COL_"): o.hide_render = True
    for name, group in sets.items():
        side = SIZE[name]
        rects = add_uvs(group, side, ground if name == "ground" else None)
        img = bpy.data.images.new(f"ao_{name}", side, side, alpha=False, float_buffer=False); img.colorspace_settings.name = "Non-Color"
        copies = {}
        for o in group:
            m = o.data.materials[0]
            copies.setdefault(m.name, use_ao(m, img, True)); o.data.materials[0] = copies[m.name]
            o.data.uv_layers.active = o.data.uv_layers["AO"]
        # one joined copy per atlas: Blender re-syncs the whole scene for every object it bakes
        bpy.ops.object.select_all(action="DESELECT")
        dup = []
        for o in group:
            c = o.copy(); c.data = o.data.copy(); S.collection.objects.link(c); c.select_set(True); dup.append(c); o.hide_render = True
        bpy.context.view_layer.objects.active = dup[0]
        if len(dup) > 1: bpy.ops.object.join()
        joined = bpy.context.view_layer.objects.active; joined.data.uv_layers.active = joined.data.uv_layers["AO"]
        t0 = time.time(); bpy.ops.object.bake(type="AO", margin=3)
        bpy.data.objects.remove(joined)
        for o in group: o.hide_render = False
        # the curve lifts deep corners, where real light bounces
        px = np.empty(side * side * 4, np.float32); img.pixels.foreach_get(px); a = smooth(px.reshape(side, side, 4)[:, :, 0].copy(), rects)[::-1]
        a = 0.12 + 0.88 * np.clip(a, 0, 1) ** 1.15
        from PIL import Image
        path = os.path.join(tex_dir, f"ao_{name}.jpg"); Image.fromarray((a * 255).astype(np.uint8)).convert("RGB").save(path, quality=86)
        final = bpy.data.images.load(path); final.colorspace_settings.name = "Non-Color"
        for m in copies.values():
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image == img: n.image = final
        for o in group:
            o.data.uv_layers.active = o.data.uv_layers["UVMap"]; o.data.uv_layers["UVMap"].active_render = True
        print("baked", name, round(os.path.getsize(path) / 1e6, 2), "MB in", round(time.time() - t0), "s", flush=True)
    for o in extra: bpy.data.objects.remove(o)

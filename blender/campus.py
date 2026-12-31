"""Builds the campus for the web page: public/models/campus.glb, around.glb, props.glb, public/light and public/data/campus.json.

    python blender/campus.py                              # everything, light included (hours on four cores)
    python blender/campus.py --scale 0.25 --quality 0.2   # coarse light, for a quick look
    python blender/campus.py --trace main --raw DIR       # traces the light of one group only, see farm.py
    python blender/campus.py --raw DIR                    # uses light that was traced before
    python blender/campus.py --only data                  # just campus.json

The buildings live in b_<name>.py, their positions in site_plan.py, surfaces in look.py. Set GLTFPACK to the path of
gltfpack 1.x (https://github.com/zeux/meshoptimizer/releases) to compress meshes and textures; without it the files are
larger but work the same.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import look
import places
import shot

ROOT = shot.ROOT
# light maps and their size in pixels; every module has one, the gym has its own because its light does not follow the day
MAPS = dict(main=4096, integrated=4096, professional=2048, management=3072, library=3072, lokal=2048, sports=3072, gym=2048, gate=2048, unlad=3072, entrance_in=2048)
HOST = dict(ground="gate", field="sports")      # walls, fences and the rotunda of the ground module share the gate's light map, the stage that of the sports buildings
TILE = 64.0            # metres; parts are cut into tiles so that the browser can skip what is out of view
DETAIL = 130.0         # fine parts disappear beyond this distance
# files in the order in which the page loads them; the first one is needed to start walking
FILES = dict(campus=("ground", "main", "gate", "street"), library=("library",), school=("integrated",), gym=("gym", "sports", "field"), lokal=("lokal", "management"), unlad=("unlad",), professional=("professional",), around=("around", "barriers"), skyline=("skyline",))


def centred_uv(uv):
    """Moves each face's texture coordinates by whole repeats, which keeps the numbers small and precise."""
    a = np.floor(np.array(uv).min(0)); return [(u - a[0], v - a[1]) for u, v in uv]


def mapped(K):
    """group -> light map, for groups of large faces. Everything else keeps its light in the vertices."""
    size = {}; home = lambda g: HOST.get(K.owner[g], K.owner[g])
    for (g, _), (V, F, U, S) in K.parts.items():
        if g in ("COL", "ground", "ground_base", "ground_far") or g.endswith("_d") or home(g) not in MAPS or not len(F): continue
        P = np.array(V); n = np.array([len(f) for f in F]); at = np.concatenate([[0], np.cumsum(n)[:-1]]); i = np.fromiter((v for f in F for v in f), np.int64); j = np.arange(len(i)) + 1; j[at + n - 1] = at
        a = size.setdefault(g, [0.0, 0]); a[0] += np.linalg.norm(np.add.reduceat(np.cross(P[i], P[i[j]]), at), axis=1).sum() / 2; a[1] += len(F)
    return {g: (g if g in MAPS else home(g)) for g, (area, faces) in size.items() if area > 60 and area / faces > 0.15}


def cut(K):
    """Splits parts into tiles, and the ground into what is seen from above and what is not."""
    out = {}; K.maps = mapped(K); print("light maps for", K.maps, flush=True)
    for (g, mat), (V, F, U, S) in K.parts.items():
        if g == "COL": out[(g, mat)] = (V, F, U, S); continue
        whole = g in K.maps; k = 0; far = g.startswith("around")
        for f, s in zip(F, S):
            uv = U[k : k + len(f)]; k += len(f); p = [V[i] for i in f]
            if whole: key = (g, mat)
            else:
                c = np.mean(p, 0); t = f"{int(c[0] // TILE)}@{int(c[2] // TILE)}"; name = g
                if g == "ground":
                    a, b, d = (np.array(q) for q in p[:3]); n = np.cross(b - a, d - a); L = np.linalg.norm(n)
                    if L > 0 and abs(n[1]) / L < 0.7: name = "ground_d"
                key = (name if far else f"{name}@{t}", mat)
            v, ff, u, ss = out.setdefault(key, ([], [], [], [])); i = len(v); v.extend(p); ff.append(tuple(range(i, i + len(p)))); u.extend(centred_uv(uv)); ss.append(s)
    K.parts = out


FULL = {}               # name -> material with its textures, for surfaces that several files share


def stand_in(surface):
    """An empty material that carries only the name. The page takes the real one from surfaces.glb, so textures are loaded once."""
    name = look.shared(surface)[0]
    if look.SPEC[surface]["family"] in look.OWN: return look.web(surface)
    if name not in FULL: m = look.web(surface); m.name = "S_" + name; FULL[name] = m; bpy.data.materials.new(name)
    return bpy.data.materials[name]


def surfaces():
    """One small triangle for every shared material."""
    out = []
    for i, (name, m) in enumerate(sorted(FULL.items())):
        me = bpy.data.meshes.new("S_" + name); me.from_pydata([(i, 0, 0), (i + 1, 0, 0), (i, 1, 0)], [], [(0, 1, 2)]); me.uv_layers.new(name="UVMap"); me.materials.append(m)
        o = bpy.data.objects.new("S_" + name, me); bpy.context.scene.collection.objects.link(o); out.append(o)
    return out


def merge(objs):
    """Joins the surfaces of a group that share a web material. Their colours go to the vertices, which saves most draw calls."""
    todo, out = {}, []
    for o in objs: todo.setdefault((o["group"], look.shared(o["surface"])[0]), []).append(o)

    def read(data, field, count, kind): a = np.empty(count, kind); data.foreach_get(field, a); return a

    for (group, name), part in todo.items():
        V, L, S, F, U, C, nv, nl = [], [], [], [], {}, [], 0, 0
        for o in part:
            me = o.data; v, l, p = len(me.vertices), len(me.loops), len(me.polygons); k = look.uv_scale(o["surface"])
            V.append(read(me.vertices, "co", v * 3, np.float32)); L.append(read(me.loops, "vertex_index", l, np.int32) + nv); S.append(read(me.polygons, "loop_start", p, np.int32) + nl); F.append(read(me.polygons, "use_smooth", p, bool))
            for u in me.uv_layers: U.setdefault(u.name, []).append(read(u.data, "uv", l * 2, np.float32) * (k if u.name == "UVMap" else 1))
            tone = np.repeat(look.face_tones(o["surface"], p), read(me.polygons, "loop_total", p, np.int32)); C.append(np.column_stack([np.clip(np.outer(tone, look.shared(o["surface"])[1]), 0, 1), np.ones(l)]).astype(np.float32).ravel()); nv += v; nl += l
        me = bpy.data.meshes.new(f"{group}_{name}"); me.vertices.add(nv); me.vertices.foreach_set("co", np.concatenate(V)); me.loops.add(nl); me.loops.foreach_set("vertex_index", np.concatenate(L)); S = np.concatenate(S); me.polygons.add(len(S)); me.polygons.foreach_set("loop_start", S); me.polygons.foreach_set("use_smooth", np.concatenate(F))
        for n, a in U.items(): me.uv_layers.new(name=n, do_init=False).data.foreach_set("uv", np.concatenate(a))
        c = me.color_attributes.new("Tint", "FLOAT_COLOR", "CORNER"); c.data.foreach_set("color", np.concatenate(C)); me.color_attributes.active_color = c; me.update(calc_edges=True); me.materials.append(stand_in(part[0]["surface"]))
        o = bpy.data.objects.new(me.name, me); o["group"] = group; bpy.context.scene.collection.objects.link(o); out.append(o)
    for o in objs: old = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(old)
    return out


def close_gaps(o, by=0.002):
    """Moves the free edges of a surface outwards in its own plane by two millimetres, so that neighbours overlap. Every mesh is stored on a
    16-bit grid of its own and surfaces often meet without a common corner, so single samples would see the bright sky between them as white
    dots. Runs after the light is traced; light and pictures keep their coordinates."""
    me = o.data; nv, nl, np_ = len(me.vertices), len(me.loops), len(me.polygons)
    if not np_: return
    v = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3).astype(np.float64); li = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", li)
    start, total, n = np.empty(np_, np.int32), np.empty(np_, np.int32), np.empty(np_ * 3, np.float32); me.polygons.foreach_get("loop_start", start); me.polygons.foreach_get("loop_total", total); me.polygons.foreach_get("normal", n); n = n.reshape(-1, 3).astype(np.float64)
    face = np.repeat(np.arange(np_), total); first = np.repeat(start, total); at = np.arange(nl); after = np.where(at + 1 < first + np.repeat(total, total), at + 1, first); a, b = li[at], li[after]
    _, same = np.unique(np.round(v * 2000).astype(np.int64), axis=0, return_inverse=True); same = same.ravel().astype(np.int64); there, back = same[a] * nv + same[b], same[b] * nv + same[a]
    # an edge is free unless the same surface, or a rounded one, goes on behind it
    order = np.argsort(there, kind="stable"); lo, hi = np.searchsorted(there[order], back, "left"), np.searchsorted(there[order], back, "right"); free = np.ones(nl, bool)
    for k in range(int((hi - lo).max(initial=0))): i = np.nonzero(lo + k < hi)[0]; q = order[lo[i] + k]; free[i[(n[face[i]] * n[face[q]]).sum(1) > 0.7]] = False
    e = v[b] - v[a]; L = np.linalg.norm(e, axis=1); free &= (L > 1e-6) & (same[a] != same[b]); out = np.cross(e, n[face]) / np.maximum(L, 1e-9)[:, None]
    # faces keep corners of their own; all copies of a corner in one plane move together, or a joint inside the surface would open
    turn = np.unique(np.concatenate([np.round(n * 20).astype(np.int64), np.zeros((1, 3), np.int64)]), axis=0, return_inverse=True)[1].ravel()[:-1]
    home = np.zeros(nv, np.int64); home[li] = turn[face]; group = np.unique(same * (int(turn.max()) + 1) + home, return_inverse=True)[1].ravel(); ng = int(group.max()) + 1
    i = np.nonzero(free)[0]; vert = np.concatenate([group[a[i]], group[b[i]]]); d = np.concatenate([out[i], out[i]]); u = np.unique(np.column_stack([vert, np.round(d * 50)]).astype(np.int64), axis=0, return_index=True)[1]; vert, d = vert[u], d[u]
    # where two edges meet, the corner moves so far that both of them move by the same distance
    push = np.zeros((ng, 3)); np.add.at(push, vert, d); reach = np.zeros(ng); count = np.bincount(vert, minlength=ng); np.add.at(reach, vert, (push[vert] * d).sum(1)); k = np.clip(count / np.maximum(reach, 1e-9), 0, 2.0)
    move = push * k[:, None]; far = np.linalg.norm(move, axis=1); move *= np.minimum(1, 2.0 / np.maximum(far, 1e-9))[:, None]; move = move[group]; me.vertices.foreach_set("co", (v + move * by).astype(np.float32).ravel()); me.update()


def recentre(o):
    """Gives a mesh its own origin, because positions are stored with 16 bits over its size."""
    me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); c = np.round((v.min(0) + v.max(0)) / 2, 2)
    me.vertices.foreach_set("co", (v - c).ravel()); me.update(); o.location = tuple(float(x) for x in c)


def export(objs, name, textures=1024, exact=False):
    out = os.path.join(ROOT, "public/models", name + ".glb"); raw = os.path.join(tempfile.mkdtemp(), name + ".glb")
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.hide_set(False); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=raw, export_format="GLB", use_selection=True, export_yup=True, export_image_format="AUTO", export_animations=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_extras=False)
    pack = os.environ.get("GLTFPACK")
    where = ["-vpf"] if exact else ["-vp", "16"]
    if pack: subprocess.run([pack, "-i", raw, "-o", out, "-cc", "-kn", "-km", "-kv", "-tc", "-tq", "8", "-tl", str(textures), "-tl", "attrib", str(textures // 2), *where, "-vtf", "-vc", "16", "-tj", os.environ.get("NEU_THREADS", "4")], check=True)
    else: shutil.copy(raw, out)
    print(name, round(os.path.getsize(raw) / 1e6, 1), "->", round(os.path.getsize(out) / 1e6, 1), "MB", flush=True)


def simpler(objs, share=0.28, least=900):
    """Far versions of a vehicle, named far_<part>, with fewer triangles. None for things that are simple already."""
    count = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    if sum(map(count, objs)) < least: return []
    out = []
    for o in objs:
        c = o.copy(); c.data = o.data.copy(); c.name = "far_" + o.name; bpy.context.scene.collection.objects.link(c); m = c.modifiers.new("far", "DECIMATE"); m.ratio = share; m.use_collapse_triangulate = True
        d = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(c.evaluated_get(d), preserve_all_data_layers=True, depsgraph=d); c.modifiers.clear(); c.data = me; out.append(c)
    return out


def props(D):
    """One node per kind of plant, vehicle and street item, standing at the origin. Returns the objects and the final placement."""
    import importlib
    mods, made, placed = [], [], {}
    for m in ("plants", "street"):
        try: mods.append(importlib.import_module("b_" + m))
        except ModuleNotFoundError: pass
    rows = D.instances
    for m in mods: rows = m.for_web(rows) if hasattr(m, "for_web") else rows
    for kind in sorted(rows):
        got = next((g for g in (m.web(kind) for m in mods if hasattr(m, "web")) if g), None)
        if not got: print("no web model for", kind, len(rows[kind])); continue
        variants = got if isinstance(got[0], (list, tuple)) else [got]
        for i, objs in enumerate(variants):
            name = kind if i == 0 else f"{kind}-{i}"; part = rows[kind][i :: len(variants)]
            if not part: continue
            for o in objs: o.name = "part_" + o.name           # the node itself takes the kind's name
            e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); placed[name] = part
            for o in objs:
                if o.name not in bpy.context.scene.collection.all_objects: bpy.context.scene.collection.objects.link(o)
                if o.parent is None: o.parent = e
            if len(part) > 1 and not any(m.name.startswith("LEAF_") for o in objs for m in o.data.materials):
                for o in simpler([o for o in objs if o.type == "MESH" and o.parent is e]): o.parent = e
            made.append(e); made.extend(e.children_recursive)
    return made, placed


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def keep_renders(old, new):
    """Traced pictures stay valid while their stop's camera has not moved."""
    was = {s["id"]: s for s in old.get("stops", [])}
    for s in new["stops"]:
        if s["id"] in was and was[s["id"]].get("render") and was[s["id"]]["camera"] == s["camera"]: s["render"] = was[s["id"]]["render"]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mods = [m for m in shot.ORDER if m != "people"]; K, D = shot.make(mods, slopes=True); data = places.data(D); path = os.path.join(ROOT, "public/data/campus.json"); os.makedirs(os.path.dirname(path), exist_ok=True)
    if arg("--only", "") == "data":
        old = json.load(open(path)) if os.path.exists(path) else {}; data.update({k: old[k] for k in ("instances", "light", "detail", "later", "models", "film") if k in old}); data["light"] = places.with_hall(data.get("light")); keep_renders(old, data); json.dump(data, open(path, "w"), separators=(",", ":")); return
    cut(K); keys = list(K.parts); objs = K.emit({})
    for o, (g, m) in zip(objs, keys):
        o["surface"] = m; o["group"] = g
        if g == "COL": o.data.materials.clear(); o.hide_render = True
    seen = [o for o in objs if o["group"] != "COL"]; tris = sum(len(p.vertices) - 2 for o in seen for p in o.data.polygons); print("triangles", tris, "meshes", len(seen), flush=True)
    if "--no-light" not in sys.argv:
        import bake
        k = arg("--scale", 1.0); maps = {f: ([o for o in seen if K.maps.get(o["group"]) == f], max(1024, int(side * k))) for f, side in MAPS.items()}; flat = [o for o in seen if o["group"].split("@")[0] == "ground"]
        light = bake.Baker(seen, maps, (flat, max(1024, int(4096 * k))), places.BOUNDS, ROOT, os.path.abspath(arg("--raw", os.path.join(ROOT, "renders/light"))), lambda: bake.occluders(D), arg("--quality", 1.0))
        if arg("--trace", ""): return light.trace(arg("--trace", ""))
        data["light"] = light.apply(); data["light"]["maps"] = {"ground": "ground", **K.maps}; data["light"] = places.with_hall(data["light"])
    for o in seen:          # panes stay when the small parts of a building are left out in the distance, or its windows would be holes
        g, *tile = o["group"].split("@")
        if g.endswith("_d") and look.SPEC.get(o["surface"], {}).get("family") in ("glass", "mirror"): o["group"] = "@".join([g[:-2] + "_pane", *tile]); K.owner.setdefault(g[:-2] + "_pane", K.owner[g])
    data["detail"] = {g: 45.0 if g in ("unlad_in_d", "library_in_d", "management_in_d", "rec_in_d", "entrance_in_d") else DETAIL for g in sorted({o["group"].split("@")[0] for o in seen}) if g.endswith("_d")}
    solid = [o for o in objs if o["group"] == "COL"]; t = time.time(); seen = merge(seen); print("merged in", round(time.time() - t), "s into", len(seen), "meshes", flush=True); data["later"] = []
    for o in seen:          # walls and roofs that could show the sky behind them
        g = o["group"].split("@")[0]
        if (o["group"] in K.maps or g.endswith("_in")) and not o.data.materials[0].name.startswith(("paint", "LEAF_", "GLASS_clear")): close_gaps(o)
    for o in seen + solid: recentre(o)
    export(solid, "collision", exact=True); data["models"].append(dict(url="models/collision.glb", position=[0, 0, 0], yaw=0))
    home = lambda o: "skyline" if o["group"].startswith("around_far") else K.owner["ground" if o["group"].startswith("ground@") else o["group"].split("@")[0].replace("ground_d", "ground")]; known = data.get("light", {}).get("maps", {})
    for name, modules in FILES.items():
        part = [o for o in seen if home(o) in modules]
        if not part: continue
        export(part, name, 2048 if name in ("around", "unlad") else 1024)
        if name != "campus": data["later"].append(dict(model=f"models/{name}.glb", maps=sorted({o["group"] for o in part if o["group"] in known})))
    export(surfaces(), "surfaces")
    for o in seen + solid: bpy.data.objects.remove(o)
    made, data["instances"] = props(D); export(made, "props", 2048)
    if os.path.exists(path): keep_renders(json.load(open(path)), data)
    json.dump(data, open(path, "w"), separators=(",", ":")); print("instances", {k: len(v) for k, v in data["instances"].items()})


if __name__ == "__main__":
    main()

"""Light for the web page, traced once in Blender and stored with the campus.

Every surface gets the light that reaches it from the sky and from its surroundings, and how much of the sun it sees. Large
walls and roofs keep both in maps on a second set of texture coordinates (one map per building group), the ground in one map
seen from above, and small parts in their vertices. The maps also hold the wear of the surface: dirt, rain streaks, stains and
slab joints from the full materials in look.py, relative to the plain colour that the page uses. The page adds the sun itself.
"""
import hashlib
import json
import math
import os
import shutil
import time

import addon_utils
import bpy
import numpy as np
from PIL import Image, ImageDraw

import look

SCALE = 2.6          # brightest stored light; values are kept as the square root of light / SCALE
SUN_AZIMUTH = 152.0  # campus frame, same as the still renders and src/world/environment.ts


# ------------------------------------------------------------------ texture coordinates
def corners(me):
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v)
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    s = np.empty(len(me.polygons), np.int32); n = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", s); me.polygons.foreach_get("loop_total", n)
    nn = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("normal", nn)
    return v.reshape(-1, 3), li, s, n, nn.reshape(-1, 3)


def flat_rects(me):
    """Every face laid flat along its longest edge: corner coordinates in metres, starting at zero."""
    v, li, s, n, nn = corners(me); out = []
    for a, k, m in zip(s, n, nn):
        q = v[li[a : a + k]]; e = np.roll(q, -1, 0) - q; L = np.linalg.norm(e, axis=1); u = e[int(np.argmax(L))] / max(L.max(), 1e-9)
        f = np.stack([q @ u, q @ np.cross(m, u)], 1); out.append(f - f.min(0))
    return out


def pack(sizes, side):
    """Shelf packing at the finest scale that fits. Returns metres to pixels, positions and pixel sizes."""
    order = np.lexsort((-sizes[:, 0], -sizes[:, 1]))

    def attempt(d):
        px = np.minimum(np.ceil(np.maximum(sizes * d, 1.0)).astype(int) + 3, side); pos = np.zeros_like(px); x = y = h = 0
        for i in order:
            w, k = px[i]
            if x + w > side: x, y, h = 0, y + h, 0
            if y + k > side: return None
            pos[i] = (x, y); x += w; h = max(h, k)
        return pos, px

    lo, hi, best = 0.5, 40.0, None
    for _ in range(14):
        mid = (lo + hi) / 2; a = attempt(mid)
        if a is None: hi = mid
        else: lo, best = mid, (mid, *a)
    return best


def set_uv(me, uv):
    l = me.uv_layers.get("Light") or me.uv_layers.new(name="Light"); l.data.foreach_set("uv", uv.astype(np.float32).ravel())


def atlas(objs, side):
    rects = [flat_rects(o.data) for o in objs]; flat = [f for r in rects for f in r]
    d, pos, px = pack(np.array([f.max(0) for f in flat]), side); print(f"  {len(flat)} faces at {d:.1f} px/m", flush=True); k = 0
    for o, r in zip(objs, rects):
        buf = []
        for f in r:
            buf.append((pos[k] + 1.5 + f / np.maximum(f.max(0), 1e-6) * np.maximum(px[k] - 3, 1)) / side); k += 1
        set_uv(o.data, np.vstack(buf))
    return pos, px


def from_above(objs, bounds):
    x0, z0, x1, z1 = bounds
    for o in objs:
        v, li, *_ = corners(o.data); set_uv(o.data, np.stack([(v[li, 0] - x0) / (x1 - x0), (v[li, 1] + z1) / (z1 - z0)], 1))


def occluders(D):
    """Trees and cars that shade the campus while light is traced, as hidden copies of the detailed models."""
    import shot
    before = set(bpy.data.objects); shot.scatter(D, only=("plants", "street")); new = [o for o in bpy.data.objects if o not in before and o.instance_type == "COLLECTION"]
    for o in new: o.hide_render = True
    return new


# ------------------------------------------------------------------ scene for tracing
def plain_material(name, color, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (*color, 1); o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(d.outputs[0], o.inputs[0])
    return m


def glowing(name, spec):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = look.lin(spec["color"]); e.inputs[1].default_value = spec.get("power", 1.0); o = nt.nodes.new("ShaderNodeOutputMaterial")
    # By day a lamp shows the light that falls on its glass, so it needs a surface as well.
    d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = look.lin(spec["color"]); both = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(d.outputs[0], both.inputs[0]); nt.links.new(e.outputs[0], both.inputs[1]); nt.links.new(both.outputs[0], o.inputs[0])
    return m


def traced(name):
    """Plain stand-in for a surface while light is traced: textures would only slow it down."""
    n = "t_" + name; spec = look.SPEC.get(name, {})
    if spec.get("family") == "clear" and n not in bpy.data.materials:          # daylight passes through shop windows
        m = plain_material(n, (0, 0, 0)); nt = m.node_tree; t = nt.nodes.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (0.85, 0.85, 0.85, 1); nt.links.new(t.outputs[0], next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
    return bpy.data.materials.get(n) or (glowing(n, spec) if spec.get("family") == "light" else plain_material(n, average_color(name)))


def average_color(name):
    s = look.SPEC.get(name)
    if not s: return (0.5, 0.5, 0.5)
    c = np.array(look.lin(s["color"])[:3])
    if s["family"] in ("lawn", "wildgrass", "soil"): c = c * 0.75
    if s["family"] in ("glass", "clear"): c = np.array([0.03, 0.035, 0.04])
    if s["family"] == "mirror": c = c * 0.3
    return tuple(float(v) for v in np.clip(c * 0.9, 0, 0.85))


def lights(root):
    """The scanned sky without its sun, and a sun lamp with the strength that was measured in the scan."""
    S = bpy.context.scene; info = json.load(open(os.path.join(root, "public/sky/sky.json")))["morning"]
    W = bpy.data.worlds.new("bake"); S.world = W; W.use_nodes = True; nt = W.node_tree; bg = nt.nodes["Background"]
    e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(os.path.join(root, "public/sky/morning.hdr")); m = nt.nodes.new("ShaderNodeMapping"); c = nt.nodes.new("ShaderNodeTexCoord")
    u = info["azimuthInPicture"] / 360; m.inputs["Rotation"].default_value = (0, 0, math.radians(SUN_AZIMUTH - (90 + (u - 0.5) * 360)))
    for a, b in ((c.outputs["Generated"], m.inputs[0]), (m.outputs[0], e.inputs[0]), (e.outputs[0], bg.inputs[0])): nt.links.new(a, b)
    L = bpy.data.lights.new("sun", "SUN"); L.angle = math.radians(0.53); L.energy = max(info["sun"]); L.color = [v / max(info["sun"]) for v in info["sun"]]
    o = bpy.data.objects.new("sun", L); S.collection.objects.link(o); el = math.radians(info["elevation"]); az = math.radians(SUN_AZIMUTH)
    d = (math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)); o.rotation_euler = (math.pi / 2 - el, 0, math.pi - az)
    return o, bg, np.array(d), max(info["sun"])


def trace(target, samples, direct=False, indirect=False, color=False):
    S = bpy.context.scene; S.cycles.samples = samples; b = S.render.bake; b.use_pass_direct, b.use_pass_indirect, b.use_pass_color = direct, indirect, color; b.margin = 3; b.use_clear = True; b.target = target
    bpy.ops.object.bake(type="DIFFUSE", target=target, margin=3)


PLAIN = ("image", "light", "glass", "mirror", "clear", "fabric")       # families without wear


def wear(j, img, samples, read, above=False):
    """Brightness of the full, weathered material relative to its plain colour. `j` carries the stand-ins from traced()."""
    flat = {}
    for slot in j.material_slots:
        name = slot.material.name[2:].split(".")[0] if slot.material.name[2:] not in look.SPEC else slot.material.name[2:]; spec = look.SPEC.get(name)
        if not spec or spec["family"] in PLAIN: slot.material = plain_material("w_flat", (0.5, 0.5, 0.5)); flat[slot.slot_index] = 0.5
        else:
            slot.material = look.cycles(name); slot.material.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0
            flat[slot.slot_index] = float(np.dot(look.lin(spec["color"])[:3], (0.2126, 0.7152, 0.0722)))
        t = slot.material.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; slot.material.node_tree.nodes.active = t
    trace("IMAGE_TEXTURES", samples, color=True); grey = np.array([0.2126, 0.7152, 0.0722], np.float32); full = read() @ grey
    if not above: return full, flat
    # A narrow road marking shares its texels with the road. The plain colours are traced with the same rays, so that both agree at its edge.
    for slot in j.material_slots:
        slot.material = plain_material("w_plain", (flat[slot.slot_index],) * 3); t = slot.material.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; slot.material.node_tree.nodes.active = t
    trace("IMAGE_TEXTURES", samples, color=True); return full, read() @ grey


def smooth(a, rects, rounds):
    """Blur that never crosses from one surface to the next."""
    k = np.array([1, 4, 6, 4, 1], np.float32) / 16

    def once(b):
        for ax in (0, 1):
            q = np.pad(b, [(2, 2) if i == ax else (0, 0) for i in range(b.ndim)], mode="edge"); b = sum(w * np.take(q, np.arange(i, i + b.shape[ax]), ax) for i, w in enumerate(k))
        return b

    if rects is None:
        for _ in range(rounds): a = once(a)
        return a
    for (x, y), (w, h) in zip(*rects):
        x0, x1, y0, y1 = x + 1, x + w - 1, y + 1, y + h - 1
        if x1 - x0 > 2 or y1 - y0 > 2:
            b = a[y0:y1, x0:x1]
            for _ in range(rounds): b = once(b)
            a[y0:y1, x0:x1] = b
            a[y0 - 1, x0:x1], a[y1, x0:x1] = b[0], b[-1]; a[y0 - 1 : y1 + 1, x0 - 1] = np.concatenate([b[:1, 0], b[:, 0], b[-1:, 0]]); a[y0 - 1 : y1 + 1, x1] = np.concatenate([b[:1, -1], b[:, -1], b[-1:, -1]])
    return a


def fill_hidden(light, seen, rects):
    """Texels right behind something that touches the surface get no light at all. They take the light around them, or they would
    show as a dark rim beside it."""
    from scipy.ndimage import gaussian_filter
    dark = light.max(-1) < 2e-4
    for (x, y), (w, h) in zip(*rects):
        at = np.s_[y + 1 : y + h - 1, x + 1 : x + w - 1]; todo = dark[at].copy()
        if not todo.any() or todo.all(): continue
        lit = (~todo).astype(np.float32); L, s = light[at], seen[at]; L0, s0 = L * lit[..., None], s * lit
        for sigma in (1.5, 5, 16, 50, 200):
            share = gaussian_filter(lit, sigma, mode="nearest"); k = todo & (share > 0.02)
            if k.any():
                for c in range(3): L[..., c][k] = gaussian_filter(L0[..., c], sigma, mode="nearest")[k] / share[k]
                s[k] = gaussian_filter(s0, sigma, mode="nearest")[k] / share[k]; todo &= ~k
            if not todo.any(): break


encode = lambda light: np.sqrt(np.clip(light / SCALE, 0, 1))


def select(o):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o


def joined(objs):
    S = bpy.context.scene; dup = []
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        c = o.copy(); c.data = o.data.copy(); S.collection.objects.link(c); c.select_set(True); dup.append(c)
    bpy.context.view_layer.objects.active = dup[0]
    if len(dup) > 1: bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


CHUNKS = [f"small-{i}" for i in range(6)]          # small parts, split so that several machines can share them


def fingerprint(objs, sky=[]):
    """Changes when the sky, or the shape or the surfaces of a group change, so that old light is never put on new walls."""
    if not sky: sky.append(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public/sky/sky.json"), "rb").read())
    h = hashlib.md5(b"3" + str(SCALE).encode() + sky[0])          # the first figure counts changes of the way light is traced
    for o in objs: v, li, *_ = corners(o.data); h.update(o.name.encode()); h.update(np.round(v * 200).astype(np.int32).tobytes()); h.update(li.tobytes())
    return h.hexdigest()


class Baker:
    """Traces light group by group into `store` and puts finished light on the meshes. Finished groups are not traced again.

    `maps`: name -> (meshes, side in pixels). `ground`: (meshes, side), mapped from above. All other meshes keep light in their vertices.
    """

    def __init__(self, objs, maps, ground, bounds, root, store, occluders=(), quality=1.0):
        self.objs, self.bounds, self.root, self.store, self.occluders, self.quality = objs, bounds, root, store, occluders, quality; os.makedirs(store, exist_ok=True)
        self.jobs = {k: (g, side, False) for k, (g, side) in maps.items() if g}
        if ground and ground[0]: self.jobs["ground"] = (*ground, True)
        used = {o.name for g, *_ in self.jobs.values() for o in g}; small = sorted((o for o in objs if o.name not in used), key=lambda o: o.name)
        n = np.cumsum([len(o.data.loops) for o in small]) if small else []; self.chunks = {c: [o for o, k in zip(small, n) if min(len(CHUNKS) - 1, int((k - 1) * len(CHUNKS) / n[-1])) == i] for i, c in enumerate(CHUNKS)}
        self.ready = None

    # -------------------------------------------------------------- scene
    def prepare(self):
        """Plain colours and the two lights. Only needed when something is traced."""
        if self.ready: return self.ready
        S = bpy.context.scene; addon_utils.enable("cycles"); S.render.engine = "CYCLES"; C = S.cycles; C.device = "CPU"; C.use_denoising = False; C.use_adaptive_sampling = False
        C.max_bounces = 4; C.diffuse_bounces = 4; C.glossy_bounces = 0; C.sample_clamp_indirect = 8; S.render.use_persistent_data = True
        if os.environ.get("NEU_THREADS"): S.render.threads_mode = "FIXED"; S.render.threads = int(os.environ["NEU_THREADS"])
        self.real = {o.name: list(o.data.materials) for o in self.objs}
        for o in self.objs: m = traced(o.get("surface", "")); o.data.materials.clear(); o.data.materials.append(m)
        self.occluders = self.occluders() if callable(self.occluders) else self.occluders
        for o in self.occluders: o.hide_render = False
        self.ready = lights(self.root); return self.ready

    def restore(self):
        if not self.ready: return
        for o in self.objs:
            o.data.materials.clear()
            for m in self.real[o.name]: o.data.materials.append(m)
        for o in self.occluders: bpy.data.objects.remove(o)            # thousands of copies would slow every export down
        self.occluders = (); self.ready[0].hide_render = True

    def spp(self, n):
        return max(3, int(n * self.quality))

    def passes(self, target, read, n=40):
        """Sky light, light sent on by the surroundings, and the sun's direct share."""
        sun, bg, *_ = self.prepare(); t = time.time()
        sun.hide_render = True; bg.inputs[1].default_value = 1; trace(target, self.spp(n), direct=True); sky = read()
        sun.hide_render = False; trace(target, self.spp(n), indirect=True); far = read()
        # Lamps are off while the sun is measured. Otherwise every wall below a ceiling lamp would count as sunlit, and the page lets the sun leak in there.
        lamps = [(x.inputs[1], x.inputs[1].default_value) for m in bpy.data.materials if m.node_tree for x in m.node_tree.nodes if x.type == "EMISSION"]
        for q, _ in lamps: q.default_value = 0
        bg.inputs[1].default_value = 0; trace(target, self.spp(n // 6), direct=True); direct = read(); bg.inputs[1].default_value = 1
        for q, v in lamps: q.default_value = v
        print(f"  traced in {time.time() - t:.0f} s", flush=True); return sky + far, direct.max(-1)

    def known(self, name, objs):
        f = os.path.join(self.store, name + ".json"); return os.path.exists(f) and json.load(open(f)) == [fingerprint(objs), self.quality] and os.path.exists(f[:-5] + ".npz")

    def sign(self, name, objs):
        json.dump([fingerprint(objs), self.quality], open(os.path.join(self.store, name + ".json"), "w"))

    # -------------------------------------------------------------- maps
    def layout(self, name):
        group, side, above = self.jobs[name]; return from_above(group, self.bounds) if above else atlas(group, side)

    def light_uv(self, o):
        uv = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers["Light"].data.foreach_get("uv", uv); return uv.reshape(-1, 2)

    def trace_map(self, name):
        group, side, above = self.jobs[name]; print("map", name, flush=True); rects = self.layout(name); _, _, toward, power = self.prepare()
        # kept with the light, because another processor may round differently and arrive at another layout
        np.savez_compressed(os.path.join(self.store, name + ".npz"), uv=np.concatenate([self.light_uv(o) for o in group]))
        img = bpy.data.images.new("bake_" + name, side, side, alpha=False, float_buffer=True); img.colorspace_settings.name = "Non-Color"; mats = {o.data.materials[0].name: o.data.materials[0] for o in group}
        for m in mats.values(): t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.nodes.active = t
        for o in group: o.data.uv_layers.active = o.data.uv_layers["Light"]
        j = joined(group); j.data.uv_layers.active = j.data.uv_layers["Light"]
        for o in group: o.hide_render = True

        def read(): a = np.empty(side * side * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(side, side, 4)[:, :, :3].copy()

        room = name in ("gym", "unlad", "library", "sports", "management", "entrance_in")      # small lamps need many more rays than the open sky
        light, direct = self.passes("IMAGE_TEXTURES", read, 360 if room else 120); facing = np.zeros((side, side), np.float32)   # how squarely each texel faces the sun, to turn its light into a yes or no
        if above: facing[:] = toward[2]
        else:
            k = 0
            for o in group:
                for c in corners(o.data)[4] @ toward: (x, y), (w, h) = rects[0][k], rects[1][k]; facing[y : y + h, x : x + w] = c; k += 1
        seen = np.where(facing > 0.04, np.clip(direct / np.maximum(facing * power / math.pi, 1e-4), 0, 1), 0)
        fill_hidden(light, seen, ([(0, 0)], [(side, side)]) if above else rects)
        light = smooth(light, rects, 2 if above else 3); seen = smooth(seen, rects, 1)
        # The colour of light changes slowly along a wall. Smoothed more than its brightness, it shows no pink and green clouds from few samples.
        lum = np.maximum(light @ np.array([0.2126, 0.7152, 0.0722], np.float32), 1e-4)[..., None]; hue = smooth(np.where(lum > 1e-3, light / lum, 1.0).astype(np.float32), rects, 10)
        light = hue / np.maximum(hue @ np.array([0.2126, 0.7152, 0.0722], np.float32), 1e-3)[..., None] * lum
        t = time.time(); tone, flat = wear(j, img, self.spp(16), read, above); base = np.full((side, side), 0.5, np.float32); slots = np.empty(len(j.data.polygons), np.int32); j.data.polygons.foreach_get("material_index", slots)
        if above: base = np.maximum(flat, 1e-3)
        else:
            for i, ((x, y), (w, h)) in zip(slots, zip(*rects)): base[y : y + h, x : x + w] = flat[int(i)]
        tone = np.where(tone > 1e-4, np.clip(tone / base, 0.06, 1.98), 1.0); print(f"  wear in {time.time() - t:.0f} s, mean {tone.mean():.2f}", flush=True)
        bpy.data.objects.remove(j)
        for o in group: o.hide_render = False
        for m in mats.values(): m.node_tree.nodes.remove(m.node_tree.nodes.active)
        both = np.dstack([encode(light), tone / 2])[::-1]; out = os.path.join(self.store, name)
        Image.fromarray((both * 255 + 0.5).astype(np.uint8), "RGBA").save(out + ".webp", quality=86, alpha_quality=70, exact=True, method=5)
        Image.fromarray((seen[::-1] * 255 + 0.5).astype(np.uint8)).resize((side // 2, side // 2), Image.BOX).convert("RGB").save(out + "_sun.webp", quality=80, method=6)
        self.sign(name, group); print("  saved", name, round(os.path.getsize(out + ".webp") / 1e6, 2), "MB", flush=True)

    # -------------------------------------------------------------- vertices
    def trace_small(self, name):
        """Probe points a little inside every face, so that corners touching a wall do not turn black."""
        group = self.chunks[name]; S = bpy.context.scene; _, _, toward, power = self.prepare(); P, N, Q = [], [], []
        for o in group:
            v, li, s, n, nn = corners(o.data); fi = np.repeat(np.arange(len(n)), n); q = v[li]; c = np.zeros((len(n), 3), np.float32); np.add.at(c, fi, q); c /= n[:, None]
            P.append(c[fi] + (q - c[fi]) * 0.78 + nn[fi] * 0.004); N.append(nn[fi]); Q.append(np.round(np.hstack([q * 50, nn[fi] * 4])).astype(np.int32))
        P, N = np.vstack(P), np.vstack(N); print(name, len(P), "corners", flush=True)
        # one tiny triangle per probe point, turned the way its face looks
        a = np.cross(N, np.where(np.abs(N[:, 2:3]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]])); a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); b = np.cross(N, a); r = 0.004
        V = np.stack([P + a * r, P + b * r, P - (a + b) * r], 1).reshape(-1, 3).astype(np.float32); me = bpy.data.meshes.new("probe"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
        me.loops.add(len(V)); me.loops.foreach_set("vertex_index", np.arange(len(V), dtype=np.int32)); me.polygons.add(len(P)); me.polygons.foreach_set("loop_start", np.arange(0, len(V), 3, dtype=np.int32)); me.update(calc_edges=True)
        me.materials.append(plain_material("probe", (0.8, 0.8, 0.8))); ca = me.color_attributes.new("Light", "FLOAT_COLOR", "POINT"); me.color_attributes.active_color = ca
        o = bpy.data.objects.new("probe", me); S.collection.objects.link(o); select(o); o.visible_diffuse = o.visible_shadow = o.visible_glossy = o.visible_transmission = False

        def read(): x = np.empty(len(V) * 4, np.float32); me.color_attributes["Light"].data.foreach_get("color", x); return x.reshape(-1, 3, 4).mean(1)[:, :3]

        light, direct = self.passes("VERTEX_COLORS", read, 160); face = N @ toward; seen = np.where(face > 0.04, np.clip(direct / np.maximum(face * power / math.pi, 1e-4), 0, 1), 0)
        # corners that meet in one point of the same surface share their light, which removes noise and seams between triangles
        _, i = np.unique(np.vstack(Q), axis=0, return_inverse=True); i = i.ravel(); m = np.bincount(i); light = np.stack([np.bincount(i, light[:, k]) / m for k in range(3)], 1)[i]; seen = (np.bincount(i, seen) / m)[i]
        bpy.data.objects.remove(o); np.savez_compressed(os.path.join(self.store, name + ".npz"), c=(np.concatenate([encode(light), seen[:, None]], 1) * 255 + 0.5).astype(np.uint8)); self.sign(name, group)

    # -------------------------------------------------------------- use
    def trace(self, name):
        group = self.jobs[name][0] if name in self.jobs else self.chunks.get(name)
        if not group: return print("nothing in", name)
        if self.known(name, group): return print("up to date:", name)
        (self.trace_map if name in self.jobs else self.trace_small)(name)

    def all(self):
        return [*self.jobs, *(c for c, g in self.chunks.items() if g)]

    def apply(self):
        """Traces what is missing, then writes texture coordinates, vertex colours and public/light."""
        for name in self.all(): self.trace(name)
        self.restore(); out = os.path.join(self.root, "public/light"); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
        for name, (group, *_) in self.jobs.items():
            uv = np.load(os.path.join(self.store, name + ".npz"))["uv"]; k = 0
            for o in group: n = len(o.data.loops); set_uv(o.data, uv[k : k + n]); k += n
            for end in (".webp", "_sun.webp"): shutil.copy(os.path.join(self.store, name + end), out)
        for name, group in self.chunks.items():
            if not group: continue
            rgba = np.load(os.path.join(self.store, name + ".npz"))["c"].astype(np.float32) / 255; k = 0
            for o in group:
                n = len(o.data.loops); c = rgba[k : k + n]; k += n       # two texture coordinates, because the vertex colour is taken by the paint; glTF turns v round
                for layer, u, v in (("LightA", 0, 1), ("LightB", 2, 3)): o.data.uv_layers.new(name=layer).data.foreach_set("uv", np.stack([c[:, u], 1 - c[:, v]], 1).astype(np.float32).ravel())
        groups = {o["group"].split("@")[0] for o in self.objs}
        return dict(maps={k: k for k in self.jobs}, bounds=list(self.bounds), scale=SCALE, indoor=[k for k in ("gym", "gym_d", "hall", "hall_d", "unlad_in", "unlad_in_d", "library_in", "library_in_d", "management_in", "management_in_d", "rec_in", "rec_in_d", "entrance_in", "entrance_in_d") if k in groups])

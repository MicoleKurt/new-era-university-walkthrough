"""Students on the campus: high-detail people for renders and the film, and where they stand.

`animated(kind, clip, phase)` returns (objects, root) of one person playing a clip in a loop: "Walk", "Idle", "Talk" or "Wave", timed for 24 frames a second.
Move the root by PEOPLE[kind]["walk_speed"] metres a second along its facing direction (Blender -y turned by its rotation) and feet do not slide.
`light(kind, clip, phase)` does the same with the bodies of the page, for people further away than about nine metres.
`hires(kind)` returns still people for shot.scatter. Both load what people.py stored in blender/.assets/people and build what is missing.
"""
import math
import os
import subprocess
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))


class _People(dict):
    """kind -> sex, height, walk_speed, carries, note; read from people.py when first asked for."""
    def _fill(s):
        if not len(s):
            import people
            s.update({k: dict(sex=c["sex"], height=c["height"], walk_speed=c["speed"], carries=list(c.get("carry", ())), note=c["note"]) for k, c in people.CAST.items()})
    def __getitem__(s, k): s._fill(); return dict.__getitem__(s, k)
    def __iter__(s): s._fill(); return dict.__iter__(s)
    def __contains__(s, k): s._fill(); return dict.__contains__(s, k)
    def keys(s): s._fill(); return dict.keys(s)
    def items(s): s._fill(); return dict.items(s)


PEOPLE = _People()
_users = {}


def _file(*jobs):
    import people
    miss = [j for j in jobs if not os.path.exists(people.cache(j))]
    if miss: subprocess.run([sys.executable, os.path.join(HERE, "people.py"), "--caches", *miss], check=True)
    return [people.cache(j) for j in jobs]


def _load(job):
    with bpy.data.libraries.load(_file(job)[0], link=False) as (src, dst): dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]; root = next(o for o in objs if o.parent is None)
    for o in objs:                                       # people who share a material keep one copy of it
        for s in getattr(o, "material_slots", ()):
            m = s.material
            if m and m.name[-4:-3] == "." and m.name[:-4] in bpy.data.materials: s.material = bpy.data.materials[m.name[:-4]]
    return objs, root


def _animations(objs):
    for o in objs:
        for d in (o, getattr(o.data, "shape_keys", None) if o.data else None):
            if d and d.animation_data and d.animation_data.action: yield d


def animated(kind, clip="Walk", phase=0.0):
    import people_scene as S
    objs, root = _load(f"{kind}:{clip}")
    for o in objs: bpy.context.scene.collection.objects.link(o) if o.name not in bpy.context.scene.collection.objects else None
    for d in _animations(objs):
        for f in S.curves_of(d.animation_data.action):
            a, b = f.keyframe_points[0].co[0], f.keyframe_points[-1].co[0]
            for k in f.keyframe_points: k.co[0] -= phase * (b - a); k.handle_left[0] -= phase * (b - a); k.handle_right[0] -= phase * (b - a)
            f.update()
    return objs, root


_pages = {}
PAGES = {f"people_{s}_{i + 1}": tuple(f"{s}{k}" for k in r) for s in "fm" for i, r in enumerate((range(2, 6), range(6, 10), range(10, 13)))}          # who is in which file of the page
MODELS = os.path.join(HERE, "..", "public", "models")


def _dressed(mat):
    """The page multiplies picture, colour of the vertices and tint; the tint works where the picture's alpha says so and comes from the property "tint" of the object."""
    t = mat.node_tree; p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); link = p.inputs["Base Color"].links; new = t.nodes.new; col = new("ShaderNodeAttribute"); col.attribute_name = "Color"; img = next((n for n in t.nodes if n.type == "TEX_IMAGE" and n.outputs[0].links and not any(l.to_node.type in ("NORMAL_MAP", "SEPARATE_COLOR") for l in n.outputs[0].links)), None)
    mul = lambda a, b, k=None: (lambda m: (setattr(m, "data_type", "RGBA"), setattr(m, "blend_type", "MULTIPLY"), t.links.new(a, m.inputs[6]), t.links.new(b, m.inputs[7]), t.links.new(k, m.inputs[0]) if k else setattr(m.inputs[0], "default_value", 1.0), m.outputs[2])[-1])(new("ShaderNodeMix"))
    for l in list(link): t.links.remove(l)
    if img is None: t.links.new(col.outputs[0], p.inputs["Base Color"]); return
    img.image.alpha_mode = "CHANNEL_PACKED"
    if mat.name.upper().startswith("HAIR"):
        t.links.new(mul(img.outputs[0], col.outputs[0]), p.inputs["Base Color"])
        if not p.inputs["Alpha"].links: t.links.new(img.outputs[1], p.inputs["Alpha"])
        p.inputs["Specular IOR Level"].default_value = .35; return
    for l in list(p.inputs["Alpha"].links): t.links.remove(l)
    p.inputs["Alpha"].default_value = 1.0; tint = new("ShaderNodeAttribute"); tint.attribute_type = "OBJECT"; tint.attribute_name = "tint"; t.links.new(mul(mul(img.outputs[0], col.outputs[0]), tint.outputs[0], img.outputs[1]), p.inputs["Base Color"])


def _page(name):
    """A file of the page, read once: its skeleton, its meshes by name of the node, its clips and their seconds."""
    if name in _pages: return _pages[name]
    sc = bpy.context.scene; had = set(bpy.data.objects); acts = set(bpy.data.actions); mats = set(bpy.data.materials); sel = bpy.context.view_layer.objects.active
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + ".glb")); new = [o for o in bpy.data.objects if o not in had]; arm = next(o for o in new if o.type == "ARMATURE"); fps = sc.render.fps / sc.render.fps_base; clips = {}
    for a in bpy.data.actions:
        if a not in acts: clips[a.name.split("_Student")[0].split(".")[0].split("|")[-1]] = a; a.use_fake_user = True
    if arm.animation_data:
        for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
        arm.animation_data.action = None
    for m in bpy.data.materials:
        if m not in mats and m.node_tree: _dressed(m)
    parts = {}
    for o in new:
        q = o
        while q and not q.name.split(".")[0].startswith(("Crowd_", "Far_", "Item_", "Student_Mesh")): q = q.parent
        if o.type == "MESH" and q: parts.setdefault(q.name.split(".")[0], []).append(o)
    scale = {n.name.split(".")[0]: float(n.get("scale", 1.0)) for n in new}
    for o in new: [c.objects.unlink(o) for c in list(o.users_collection)]
    bpy.context.view_layer.objects.active = sel; _pages[name] = arm, parts, clips, scale, fps; return _pages[name]


def _numbered(c, n):
    """A player's shirt with another number: the patches on chest and back look at another field of the strip in the picture."""
    import numpy as np
    k = c.get("numbers"); own = c.get("number")
    if not k or n == own: return
    k = k.to_dict() if hasattr(k, "to_dict") else dict(k); x, y, w, h = k["box"]; q, r = k["columns"], k["rows"]; key = f"{c.data.name}_{n}"; step = lambda i: np.array([(i - 1) % q * w / q, -((i - 1) // q) * h / r])
    if key not in bpy.data.meshes:
        me = c.data.copy(); me.name = key; l = me.uv_layers[0].data; a = np.empty(len(l) * 2, "f4"); l.foreach_get("uv", a); a = a.reshape(-1, 2); i = (a[:, 0] > x) & (a[:, 0] < x + w) & (a[:, 1] < 1 - y) & (a[:, 1] > 1 - y - h); a[i] += step(n) - step(own); l.foreach_set("uv", a.ravel())
    c.data = bpy.data.meshes[key]


def light(kind, clip="Idle", phase=0.0, tint="#ffffff", far=False, number=None):
    """A person of the page as one armature with its meshes: (objects, root). For everybody who is further away than about nine metres; 10,000 triangles, or 1,200 with `far`. The clip goes round for ever, `phase` 0..1 says where it starts.
    The root is an empty on the ground, facing -y, with the plain name of the person. What the clip needs in the hands (phone, plate, ladle) comes along. tint: colour of shirt or jersey where the clothes take one. number: 1..12, for players."""
    arm, parts, clips, scale, fps = _page(next(n for n, k in PAGES.items() if kind in k)); node = ("Far_" if far else "Crowd_") + kind; link = bpy.context.scene.collection.objects.link; root = bpy.data.objects.new(kind, None); root.empty_display_size = .2; link(root); a = arm.copy(); a.name = kind + "_bones"; a.parent = root; a.matrix_parent_inverse.identity(); a.matrix_basis = arm.matrix_world.copy(); link(a); out = [root, a]; root.scale = (scale.get(node, 1.0),) * 3
    rgb = [int(tint[i:i + 2], 16) / 255 for i in (1, 3, 5)]; rgb = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
    for o in parts[node] + parts.get("Item_" + clip, []):
        c = o.copy(); c.parent = a; c.matrix_parent_inverse = o.matrix_parent_inverse.copy(); link(c); c["tint"] = (*rgb, 1.0); out.append(c)
        if number: _numbered(c, number)
        for m in c.modifiers:
            if m.type == "ARMATURE": m.object = a
    act = clips[clip]; first, last = act.frame_range; long = last - first; d = a.animation_data_create(); d.action = None; st = d.nla_tracks.new().strips.new(clip, 0, act); st.action_frame_start, st.action_frame_end = first, last; st.repeat = 400; st.frame_start = -long * (phase % 1 + 1); st.frame_end = st.frame_start + long * 400; st.extrapolation = "HOLD"
    if hasattr(st, "action_slot") and st.action_slot is None and act.slots: st.action_slot = act.slots[0]
    return out, root


_moments = {}


def _moment(kind, clip, phase):
    """One instant of a clip as plain objects without shape keys or animation, loaded once: (objects, root). Hair stands where its guides have taken it."""
    import numpy as np, people_scene as S
    key = (kind, clip, phase)
    if key in _moments: return _moments[key]
    objs, root = _load(f"{kind}:{clip}"); shape = {}; get = lambda d, n, k=1: (lambda x: (d.foreach_get(n, x), x.reshape(-1, k) if k > 1 else x)[1])(np.empty(len(d) * k, "f4"))
    for d in list(_animations(objs)):
        if not isinstance(d, bpy.types.Object): continue
        for f in S.curves_of(d.animation_data.action): a, b = f.keyframe_points[0].co[0], f.keyframe_points[-1].co[0]; d.path_resolve(f.data_path)[f.array_index] = f.evaluate(a + phase * (b - a))
        d.animation_data_clear()
    for o in objs:
        K = getattr(o.data, "shape_keys", None) if o.data else None
        if K: n = len(K.key_blocks) - 1; t = (phase % 1) * n; i = int(t); A, B = (get(K.key_blocks[j].data, "co", 3) for j in (i, i + 1)); x = shape[o.name] = A + (B - A) * (t - i); o.shape_key_clear(); o.data.vertices.foreach_set("co", x.ravel()); o.data.update()
    for o in objs:
        m = o.modifiers.get("move") if hasattr(o, "modifiers") else None
        if not m: continue
        g = next(q for q in objs if q.name.split(".")[0] == o.name.split(".")[0][:-5] + "_guides"); d = shape[g.name] - get(g.data.attributes["rest"].data, "vector", 3); at = o.data.attributes; x = get(at["position"].data, "vector", 3)
        for k in range(3): i = np.empty(len(x), "i4"); at[f"g{k}"].data.foreach_get("value", i); x = x + d[i] * get(at[f"w{k}"].data, "value")[:, None]
        at["position"].data.foreach_set("vector", x.astype("f4").ravel()); o.modifiers.remove(m); o.data.update_tag()
    keep = []
    for o in objs:                                       # stills show many people from a few metres: no subdivision, half the hairs at half the points
        kind_ = o.name.split(".")[0]
        if kind_.endswith("_guides"): continue
        if o.type == "MESH": [o.modifiers.remove(m) for m in list(o.modifiers)]
        if o.type == "CURVES":
            n = np.empty(len(o.data.curves), "i4"); o.data.curves.foreach_get("points_length", n); x = get(o.data.attributes["position"].data, "vector", 3); r = get(o.data.attributes["radius"].data, "value"); at = np.r_[0, np.cumsum(n)[:-1]]; rows = []
            for k in np.unique(n): j = np.arange(k) if k < 8 else np.unique(np.r_[np.arange(0, k, 2), k - 1]); c = at[n == k][::2]; rows.append((x[c[:, None] + j[None]], float(r[c].mean()) * 1.42))
            q = S.hair(kind_, rows, o.data.materials[0], o.parent); q.matrix_parent_inverse = o.matrix_parent_inverse; [u.objects.unlink(q) for u in list(q.users_collection)]; o = q
        keep.append(o)
    _moments[key] = keep, root; return _moments[key]


def place(rows):
    """Several people as one group. rows: (person, clip, phase[, x, y, turn]), x and y in metres on Blender's ground, turn in degrees from facing -y."""
    out = []
    for kind, clip, phase, *at in rows:
        objs, root = _moment(kind, clip, phase); new = {o: o.copy() for o in objs}
        for o, c in new.items():
            if o.parent: c.parent = new[o.parent]
        x, y, turn = at or (0, 0, 0); r = new[root]; r.location = (x, y, 0); r.rotation_euler = (0, 0, math.radians(turn)); out += new.values()
    return out


# still people for D.put: every kind has several variants, a variant is one person or a group
F1, F2, F3, F4, F5, M1, M2, M3, M4, M5 = ("f1", "Walk", .05), ("f2", "Walk", .30), ("f3", "Walk", .56), ("f4", "Walk", .80), ("f5", "Walk", .18), ("m1", "Walk", .12), ("m2", "Walk", .62), ("m3", "Walk", .37), ("m4", "Walk", .50), ("m5", "Walk", .88)
STILLS = {
    "student_f_stand": [[("f3", "Idle", .40)], [("f1", "Idle", .15)], [("f2", "Idle", .70)]],
    "student_m_stand": [[("m1", "Idle", .20)], [("m3", "Idle", .60)], [("m2", "Idle", .45)], [("m4", "Idle", .80)]],
    "student_f_walk": [[F1], [F2], [F3], [F4]],
    "student_m_walk": [[M1], [M2], [M3], [M5], [M4]],
    "student_phone": [[("f4", "Idle", .30)], [("m5", "Idle", .60)]],
    "student_umbrella": [[F5], [("f5", "Idle", .50)]],
    "student_sit": [[("m4", "Sit", .20)]],
    "pair_talking": [
        [("f1", "Talk", .06, -.44, 0, 68), ("f3", "Idle", .40, .44, -.04, -74)], [("m1", "Talk", .10, -.46, 0, 72), ("m4", "Idle", .80, .46, .05, -66)],
        [("f2", "Talk", .12, .42, 0, -70), ("m3", "Idle", .60, -.48, -.02, 78)], [("m1", "Idle", .20, -.52, .0, 60), ("f1", "Idle", .15, .36, -.10, -62), ("m2", "Idle", .45, .02, .62, 4)],
    ],
    "group_walk": [
        [(*F1, -.36, 0, 2), (*F3, .34, -.22, -3)], [(*M1, -.42, .10, 0), (*M3, .38, -.12, -4)], [(*F2, -.70, .05, 3), (*F4, .0, -.25, 0), (*M5, .74, .18, -2)], [(*M2, .40, .0, -2), (*F1, -.38, -.30, 3)],
    ],
}


def hires(kind):
    if kind not in STILLS: return None
    if not _moments: _file(*sorted({f"{r[0]}:{r[1]}" for v in STILLS.values() for g in v for r in g}))          # whatever is missing is made at once, several people side by side
    return [place(v) for v in STILLS[kind]]


S_, N_, E_, W_ = 0.0, math.pi, math.pi / 2, -math.pi / 2      # directions to face: down the campus to the gate, up to the Main Building, east, west
PLACES = [
    # entrance of the Main Building: road, steps, terrace, lobby. The fourth number is the height of a step above the road
    ("group_walk", -2.2, 14.6, N_ + .15), ("group_walk", 3.6, 16.4, N_ - .25), ("pair_talking", 7.9, 14.0, -.5), ("pair_talking", -8.6, 13.7, .6), ("student_m_walk", .9, 13.2, N_), ("student_f_walk", -4.6, 16.2, N_ + .4), ("student_umbrella", 11.6, 14.3, W_ + .2), ("student_phone", -6.9, 12.5, .4),
    ("student_f_walk", 1.9, 11.09, N_, .83), ("student_m_walk", -2.7, 9.05, S_, 1.70), ("student_sit", 5.35, 8.78, .1, 1.48), ("student_phone", -5.3, 10.35, .5, 1.05),
    ("pair_talking", -3.7, 5.6, .3, 1.92), ("pair_talking", 3.9, 5.0, -.6, 1.92), ("student_f_stand", -5.1, 7.7, .4, 1.92), ("student_m_stand", 5.3, 7.2, -.5, 1.92), ("group_walk", .4, 4.3, N_, 1.92), ("student_m_walk", -1.3, -1.6, S_, 2.40), ("student_f_walk", 1.5, -3.4, N_, 2.40),
    # upper road and its two kerbed walks
    ("student_f_walk", -14.5, 12.2, W_), ("student_m_walk", 19.0, 12.1, E_), ("student_m_walk", 27.5, 12.2, W_), ("student_umbrella", 41.0, 12.2, E_), ("group_walk", 24.0, 20.0, W_), ("student_f_walk", 52.0, 12.2, W_), ("student_m_walk", 60.0, 20.7, E_),
    # crossing and road beside the rotunda
    ("group_walk", 9.4, 24.6, N_ + .1), ("student_m_walk", 9.7, 28.6, N_), ("student_phone", 11.2, 58.6, W_), ("pair_talking", 14.4, 57.6, .3),
    # covered walk from the gate
    ("student_f_walk", 10.0, 65.5, N_), ("student_m_walk", 12.4, 70.5, S_), ("group_walk", 9.4, 77.5, N_), ("student_m_walk", 12.3, 84.0, S_), ("student_f_walk", 9.9, 90.5, N_), ("pair_talking", 12.6, 97.0, 1.2), ("group_walk", 12.6, 104.5, S_), ("student_f_walk", 9.9, 112.0, N_), ("student_m_walk", 12.4, 118.0, S_), ("student_umbrella", 5.2, 109.0, N_), ("student_m_walk", 10.0, 126.5, N_), ("group_walk", 9.4, 134.5, N_), ("student_f_walk", 12.4, 142.0, S_),
    # gate hall and forecourt
    ("student_m_stand", 12.0, 150.6, W_), ("group_walk", 9.6, 158.5, N_), ("student_f_walk", 11.6, 163.5, S_), ("student_phone", 12.2, 167.9, W_ - .4), ("student_m_walk", 9.2, 174.8, N_), ("pair_talking", 12.6, 176.4, -.8), ("student_umbrella", 6.6, 178.6, N_ - .6),
    # beside the school: covered walk, lane, edge of the lawn, canteen stalls
    ("student_f_walk", -100.3, 6.0, N_), ("group_walk", -100.0, -14.0, S_), ("student_m_walk", -99.6, -31.0, N_), ("student_m_walk", -107.6, -24.0, S_), ("pair_talking", -132.9, -47.4, 1.3), ("student_f_stand", -133.0, -43.6, W_), ("student_sit", -133.1, -53.0, W_),
    ("student_m_stand", -157.0, .4, S_), ("pair_talking", -149.4, .2, .7), ("student_phone", -143.6, -.2, S_ + .5), ("student_f_stand", -136.6, -.1, S_), ("student_m_stand", -131.4, .0, S_ - .3), ("group_walk", -124.0, .3, W_),
    # courts, library, Lokal, School of Management, trade centre
    ("group_walk", -100.8, -53.4, E_), ("pair_talking", -101.5, -59.5, .9), ("student_m_walk", 77.0, 44.5, N_), ("pair_talking", 78.6, 50.8, -1.2), ("student_f_walk", 75.6, 58.0, S_), ("student_umbrella", -192.8, 81.0, E_), ("group_walk", -183.6, 79.3, W_), ("student_f_stand", -188.2, 71.6, S_), ("student_m_walk", -168.5, 157.2, E_), ("pair_talking", -160.6, 152.2, .4), ("student_f_walk", -151.0, 156.0, W_), ("pair_talking", -119.6, 175.0, .2), ("student_m_walk", -125.5, 178.5, E_),
]


def build(K, D):
    """About 110 people in 76 places: densest at the entrance, on the covered walk and at the canteen, as in the photographs."""
    for kind, x, z, yaw, *y in PLACES: D.put(kind, x, z, yaw, 1.0, *y)

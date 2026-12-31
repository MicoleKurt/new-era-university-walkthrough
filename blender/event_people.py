"""The people of the events in Blender, for the tour pictures and the film: the light figures of the page, with the same clips and colours.

    import event_people
    event_people.place(["volleyball"], start=12.0, first=0, last=96, seen=lambda p: True)

Everybody follows `do` and `acts` of events.py. Clips run in the NLA editor, so one movement flows into the next. `start` is the moment of
the event's period at which frame `first` begins. For a still picture `first` and `last` are the same frame.
"""
import json
import math
import os
import random
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector

import places

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 24
FADE = 0.35            # seconds from one movement to the next
_models = {}           # person -> (armature, [meshes], {clip: action})


def _clips(path):
    b = open(path, "rb").read(); j = json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]]); return [a["name"] for a in j.get("animations", [])]


def _colours(m):
    """The page's rule for colours: opaque parts of the picture take the T-shirt's colour, skin and hair are a little lighter or darker from person to person."""
    t = m.node_tree; p = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not p: return
    link = next((l for l in t.links if l.to_socket == p.inputs["Base Color"]), None); hair = "HAIR" in m.name.upper()
    p.inputs["Roughness"].default_value = 0.45 if hair else 0.62; p.inputs["Metallic"].default_value = 0.0
    for l in [l for l in t.links if l.to_socket in (p.inputs["Roughness"], p.inputs["Metallic"])]: t.links.remove(l)
    if not link: return
    source = link.from_socket; image = source.node
    while image.type != "TEX_IMAGE":                                 # a vertex colour or a factor may stand between the picture and the shader
        up = next((l.from_node for l in t.links if l.to_node == image and l.from_node.type in ("TEX_IMAGE", "MIX")), None)
        if not up: break
        image = up
    N = t.nodes.new; L = t.links.new; attr = lambda name: (lambda n: (setattr(n, "attribute_type", "OBJECT"), setattr(n, "attribute_name", name), n)[2])(N("ShaderNodeAttribute"))
    mix = lambda a, b: (lambda n: (setattr(n, "data_type", "RGBA"), setattr(n, "blend_type", "MULTIPLY"), n.inputs[0].__setattr__("default_value", 1.0), L(a, n.inputs[6]), L(b, n.inputs[7]), n.outputs[2])[-1])(N("ShaderNodeMix"))
    if hair: L(mix(source, attr("shade").outputs["Color"]), p.inputs["Base Color"]); return
    pick = N("ShaderNodeMix"); pick.data_type = "RGBA"; L(attr("shade").outputs["Color"], pick.inputs[6]); L(attr("tint").outputs["Color"], pick.inputs[7])
    if image.type == "TEX_IMAGE":
        image.image.alpha_mode = "CHANNEL_PACKED"
        for l in [l for l in t.links if l.to_socket == p.inputs["Alpha"]]: t.links.remove(l)
        p.inputs["Alpha"].default_value = 1.0; L(image.outputs["Alpha"], pick.inputs[0])
    L(mix(source, pick.outputs[2]), p.inputs["Base Color"]); p.inputs["Subsurface Weight"].default_value = 0.06; p.inputs["Subsurface Radius"].default_value = (0.012, 0.004, 0.002)


def _load():
    """Reads the page's people files once. They are kept outside the scene, everybody in the picture is a copy."""
    if _models: return
    for file in places.CROWD:
        path = os.path.join(ROOT, "public", file)
        if not os.path.exists(path): continue
        objects, actions, materials = set(bpy.data.objects), set(bpy.data.actions), set(bpy.data.materials)
        bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in objects]; names = _clips(path)
        acts = {a.name.split("_")[0].split(".")[0]: a for a in bpy.data.actions if a not in actions}; clips = {n: acts[n] for n in names if n in acts}
        for m in bpy.data.materials:
            if m not in materials: _colours(m)
        for o in new:
            for c in list(o.users_collection): c.objects.unlink(o)
        for o in new:
            if o.type != "MESH" or not o.name.startswith("Crowd_"): continue
            rig = o.find_armature() or o.parent; name = o.name.split("_")[1].split(".")[0]; _models.setdefault(name, (rig, [], clips))[1].append(o)


def linear(hex_):
    v = [int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v]


def _strip(track, name, action, frame, seconds, offset=0.0, speed=1.0):
    """One movement on a track, from `frame` on. Loops are repeated until `seconds` are filled."""
    s = track.strips.new(name, 0, action)
    if hasattr(s, "action_slot") and s.action_slot is None and len(action.slots): s.action_slot = action.slots[0]
    a, b = action.frame_range; length = max(1.0, (b - a) / speed); s.action_frame_start, s.action_frame_end = a, b; s.scale = 1.0 / speed; s.repeat = max(1.0, (seconds * FPS + offset) / length); s.use_sync_length = False
    s.frame_start_ui = frame - offset; s.extrapolation = "HOLD_FORWARD" if track.name == "base" else "NOTHING"; return s


def person(p, start, first, last, seed, moves=True):
    """One copy of a person, on the spot, moving through the frames first to last."""
    who = p["model"] if p["model"] in _models else sorted(_models)[seed % len(_models)]; rig, meshes, clips = _models[who]; r = random.Random(seed); C = bpy.context.scene.collection
    body = rig.copy(); body.animation_data_clear(); C.objects.link(body); x, y, z = p["at"]; size = 1.0 if any(c.startswith("Volley") for _, c in p.get("acts", [])) else 0.97 + r.random() * 0.06
    body.rotation_mode = "XYZ"; body.location = (x, -z, y); body.rotation_euler = (0, 0, p.get("yaw", 0.0)); body.scale = (size,) * 3; shade = 0.88 + r.random() * 0.17; tint = linear(p.get("tint", "#ffffff"))
    for m in meshes:
        o = m.copy(); o.parent = body; o.matrix_parent_inverse = m.matrix_parent_inverse.copy(); C.objects.link(o); o["shade"] = (shade, shade ** 2, shade ** 2); o["tint"] = tint
        for k in o.modifiers:
            if k.type == "ARMATURE": k.object = body
    seconds = (last - first) / FPS + 2 / FPS; data = body.animation_data_create(); data.action = None
    get = lambda c: clips.get(c) or clips.get({"SitClap": "Sit", "SitTalk": "Sit", "Eat": "Sit"}.get(c, "Idle")) or clips["Idle"]
    main = p["do"][int(r.random() ** 1.6 * len(p["do"]))] if p.get("do") else "Idle"; base = data.nla_tracks.new(); base.name = "base"; act = get(main); a, b = act.frame_range
    _strip(base, main, act, first - 1, seconds, r.random() * (b - a), 0.94 + r.random() * 0.12)
    for i, (t, clip) in enumerate(p.get("acts", [])):
        action = get(clip); a, b = action.frame_range; period = p.get("period", 60.0)
        for turn in (-1, 0, 1):
            begin = first + (t + turn * period - start) * FPS
            if begin > last + 1 or begin + (b - a) < first - 1: continue
            track = data.nla_tracks.new(); track.name = f"act{i}{turn}"; s = _strip(track, clip, action, begin, (b - a) / FPS); s.blend_in = s.blend_out = FADE * FPS
    return body


def place(names, start=0.0, first=0, last=0, seen=None, move=(0.0, 0.0, 0.0), without=()):
    """Everybody of the events `names` for whom `seen(point)` holds. `move` is added to every point. Gives the number of people."""
    import events
    _load(); n = 0
    if not _models: return 0
    for e in events.everything():
        if e["id"] not in names: continue
        for i, p in enumerate(e["people"]):
            at = Vector(p["at"]) + Vector(move)
            if (seen and not seen(at)) or i in without: continue
            person({**p, "at": at, "period": e["period"]}, start, first, last, sum(map(ord, e["id"])) * 1000 + i); n += 1
        ball(e, start, first, last, move)
    return n


def way(points, t):
    """Where the ball is: between two contacts it flies, held or rolling it moves straight. The same rule as on the page."""
    for (t0, *a), (t1, *b) in zip(points, points[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / max(1e-6, t1 - t0); q = [u + (v - u) * k for u, v in zip(a, b)]; flat = math.hypot(b[0] - a[0], b[2] - a[2])
            if flat > 0.6 or abs(b[1] - a[1]) > 0.6: q[1] += 0.5 * 9.81 * (t - t0) * (t1 - t)
            return q
    return None


def ball(e, start, first, last, move):
    if not e.get("ball"): return
    import bmesh
    me = bpy.data.meshes.new("event_ball"); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=48, v_segments=24, radius=0.105); b.to_mesh(me); b.free(); me.shade_smooth()
    m = bpy.data.materials.new("event_ball"); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = (0.86, 0.85, 0.8, 1); p.inputs["Roughness"].default_value = 0.5; me.materials.append(m)
    o = bpy.data.objects.new("event_ball", me); bpy.context.scene.collection.objects.link(o)
    for n in range(first - 1, last + 2):
        q = way(e["ball"], (start + (n - first) / FPS) % e["period"]); o.hide_render = q is None
        if q: o.location = (q[0] + move[0], -(q[2] + move[2]), q[1] + move[1]); o.keyframe_insert("location", frame=n)

"""Students on the campus: high-detail people for renders and the film, and where they stand.

`animated(kind, clip, phase)` returns (objects, root) of one person playing a clip in a loop: "Walk", "Idle", "Talk" or "Wave", timed for 24 frames a second.
Move the root by PEOPLE[kind]["walk_speed"] metres a second along its facing direction (Blender -y turned by its rotation) and feet do not slide.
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


def still(kind, clip, phase):
    """One moment of a clip as plain meshes without shape keys."""
    import numpy as np, people_scene as S
    objs, root = _load(f"{kind}:{clip}"); out = []
    for d in list(_animations(objs)):
        if not isinstance(d, bpy.types.Object): continue
        for f in S.curves_of(d.animation_data.action): a, b = f.keyframe_points[0].co[0], f.keyframe_points[-1].co[0]; x = f.evaluate(a + phase * (b - a)); (d.path_resolve(f.data_path).__setitem__(f.array_index, x))
        d.animation_data_clear()
    for o in objs:
        K = getattr(o.data, "shape_keys", None) if o.data else None
        if K:
            n = len(K.key_blocks) - 1; t = (phase % 1) * n; i = int(t); A = np.empty(len(o.data.vertices) * 3, 'f4'); B = A.copy(); K.key_blocks[i].data.foreach_get("co", A); K.key_blocks[i + 1].data.foreach_get("co", B); x = A + (B - A) * (t - i); o.shape_key_clear(); o.data.vertices.foreach_set("co", x); o.data.update()
        if not o.hide_render or o.name.endswith("_guides"): out.append(o)
    return out


# still people for D.put: (person, clip, phase)
STILLS = {}


def hires(kind):
    if kind not in STILLS: return None
    return [still(*v) for v in STILLS[kind]]


def build(K, D):
    pass

"""Trial line-ups of people, see lineup*.json. Temporary."""
import json, math, os
import bpy


def show(name):
    import b_people, people
    rows = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name))); people.caches(sorted({f'{r["kind"]}:{r.get("clip", "Idle")}' for r in rows}))
    for r in rows:
        k = r["kind"], r.get("clip", "Idle"), r.get("phase", 0)
        if r.get("still"): objs = b_people.place([(*k, r.get("x", 0), -r.get("z", 0), r.get("turn", 0))]); [bpy.context.scene.collection.objects.link(o) for o in objs]; continue
        objs, root = b_people.animated(*k); root.location = (r.get("x", 0), -r.get("z", 0), r.get("y", 0)); root.rotation_euler[2] = math.radians(r.get("turn", 0))
    bpy.context.scene.frame_set(0)


def build(K, D): show("lineup.json")

"""Trial line-ups of people, see lineup.json. Temporary."""
import json, math, os
import bpy


def build(K, D):
    import b_people, people
    rows = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lineup.json"))); people.caches(sorted({f'{r["kind"]}:{r.get("clip", "Idle")}' for r in rows}))
    for r in rows:
        objs, root = b_people.animated(r["kind"], r.get("clip", "Idle"), r.get("phase", 0)); root.location = (r.get("x", 0), -r.get("z", 0), r.get("y", 0)); root.rotation_euler[2] = math.radians(r.get("turn", 0))
    bpy.context.scene.frame_set(0)

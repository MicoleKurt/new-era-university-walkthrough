"""Renders stills of the exported campus with Cycles: preview.py name x y z tx ty tz fov [samples]"""
import json, os, sys, math
import bpy, addon_utils
from mathutils import Vector, Matrix
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
addon_utils.enable("cycles")
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles")
S = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "public/models/campus.glb"))
for o in list(bpy.data.objects):
    if o.name.startswith("COL_"): bpy.data.objects.remove(o)
D = json.load(open(os.path.join(ROOT, "public/data/campus.json")))
pp = os.path.join(ROOT, "public/models/props.glb")
if os.path.exists(pp) and "--bare" not in sys.argv:
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=pp)
    src = {o.name: o for o in bpy.data.objects if o not in before}
    for k, L in D["instances"].items():
        if k not in src: continue
        for x, y, z, r, s in L:
            for o in [src[k]] + list(src[k].children_recursive):
                if o.type != "MESH": continue
                c = o.copy(); c.parent = None
                c.matrix_world = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(r, 4, "Z") @ Matrix.Scale(s, 4) @ src[k].matrix_world.inverted() @ o.matrix_world
                S.collection.objects.link(c)
    for o in src.values(): o.hide_render = True
for m in D.get("models", []):
    f = os.path.join(ROOT, "public", m["url"])
    if os.path.exists(f):
        b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f)
        for o in set(bpy.data.objects) - b:
            if o.name.startswith("COL_"): o.hide_render = True
            if o.parent is None: x, y, z = m["position"]; o.location += Vector((x, -z, y))
# students standing where the camera can see them: --people "f:x,y,z,yaw m:x,y,z,yaw"
if "--people" in sys.argv:
    for item in sys.argv[sys.argv.index("--people") + 1].split():
        who, at = item.split(":"); x, y, z, r = map(float, at.split(","))
        b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, f"public/models/student_{who}.glb"))
        new = set(bpy.data.objects) - b; arm = next(o for o in new if o.type == "ARMATURE")
        act = next(a for a in bpy.data.actions if a.name.startswith("Idle") and any(o == arm for o in new) and a.users >= 0)
        for o in new:
            if o.name.startswith("Icosphere"): o.hide_render = True
        root = arm
        while root.parent: root = root.parent
        root.rotation_mode = "XYZ"; root.location = (x, -z, y); root.rotation_euler = (0, 0, r)
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
nt = w.node_tree; sky = nt.nodes.new("ShaderNodeTexSky")
try: sky.sky_type = "MULTIPLE_SCATTERING"
except Exception: pass
sky.sun_elevation = math.radians(42); sky.sun_rotation = math.radians(200); sky.sun_intensity = 0.4
nt.links.new(sky.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = 0.12
S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.use_denoising = True; S.cycles.max_bounces = 3
S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"
S.render.use_persistent_data = True
args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] != "--people"]
S.cycles.samples = int(os.environ.get("SAMPLES", 10)); S.render.resolution_x, S.render.resolution_y = (1600, 900) if "SAMPLES" in os.environ else (880, 495)
os.makedirs(os.path.join(ROOT, "renders/campus"), exist_ok=True)
for i in range(0, len(args), 8):
    n, *v = args[i:i + 8]; x, y, z, tx, ty, tz, fov = map(float, v)
    c = bpy.data.objects.new(n, bpy.data.cameras.new(n)); S.collection.objects.link(c)
    c.data.angle = math.radians(fov); c.data.clip_end = 2000
    c.location = (x, -z, y); c.rotation_euler = (Vector((tx, -tz, ty)) - c.location).to_track_quat("-Z", "Y").to_euler()
    S.camera = c; S.render.filepath = os.path.join(ROOT, f"renders/campus/{n}.png"); bpy.ops.render.render(write_still=True)

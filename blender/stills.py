"""Traced pictures for the tour: what a visitor sees at each stop, with full light, leaves and reflections.

    python blender/stills.py                       # all stops, about eight minutes each on four cores
    python blender/stills.py --stops main,lokal    # some of them
    python blender/stills.py --quick               # small and noisy, to check the views

For every stop this writes public/stills/<id>_front.webp (the main view) and <id>_around.webp (all directions, seen from the
same point), and adds them to public/data/campus.json. Light is stored so that the page can grade it like the live scene.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from PIL import Image

import places
import shot

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = 0.9                # code = (1 - exp(-K * light)) ^ (1 / 2.2)
FOV = 94.0             # width of the main view in degrees
KEY = -1.9             # log2 of the average brightness that the page shows without correction, as in src/render/grade.ts


def picture(path, w, h, spp, gain=1.0):
    """Renders the scene's camera to path.webp. Without a gain it chooses one that gives a room the brightness of the open campus, and returns it."""
    S = bpy.context.scene; S.render.resolution_x, S.render.resolution_y, S.cycles.samples = w, h, spp
    raw = path + ".exr"; S.render.image_settings.file_format = "OPEN_EXR"; S.render.image_settings.color_depth = "32"; S.render.filepath = raw
    t = time.time(); bpy.ops.render.render(write_still=True)
    i = bpy.data.images.load(raw); a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); os.remove(raw)
    a = np.maximum(a.reshape(h, w, 4)[::-1, :, :3], 0); lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    if gain is None:
        gain = 1.0
        for _ in range(8): gain *= 2 ** (KEY - float(np.log2(np.clip(lum * gain, 0.004, 1.6)).mean()))
    a *= gain; code = (1 - np.exp(-K * a)) ** (1 / 2.2)
    noise = np.random.default_rng(1).uniform(-0.5, 0.5, code.shape).astype(np.float32)          # hides banding in the sky
    Image.fromarray(np.clip(code * 255 + 0.5 + noise * 0.8, 0, 255).astype(np.uint8)).save(path + ".webp", quality=84, method=6)
    if "--quick" in sys.argv: shown = code ** 2.2; shown = 1 - np.exp(1.55 * np.log(np.maximum(1 - shown, 1e-6)) / K); Image.fromarray(np.clip(shown ** (1 / 2.2) * 255, 0, 255).astype(np.uint8)).save(path + ".jpg", quality=88)      # to look at
    print(os.path.basename(path), f"{w}x{h} at {spp} samples in {time.time() - t:.0f} s,", round(os.path.getsize(path + ".webp") / 1e6, 2), "MB", flush=True); return gain


def take(s, out, spp, quick=False, front=False, gain=1.0, shift=(0, 0, 0)):
    """Both pictures of a stop and a note with its camera. `shift` leads from the campus to the scene's own coordinates."""
    big, wide, spp = ((960, 540), (1024, 512), 12) if quick else ((2560, 1440), (3072, 1536), spp); at, to = ([a + b for a, b in zip(s["camera"][k], shift)] for k in ("position", "target"))
    cam = shot.camera(s["id"], *at, *to, FOV); bpy.context.scene.camera = cam; gain = picture(os.path.join(out, s["id"] + "_front"), *big, spp, gain)
    if front: return
    # an equirectangular camera looking north, level: its left edge is south, as the page expects
    cam.data.type = "PANO"; cam.data.panorama_type = "EQUIRECTANGULAR"; cam.rotation_euler = (math.pi / 2, 0, 0); picture(os.path.join(out, s["id"] + "_around"), *wide, spp, gain)
    half = math.tan(math.radians(FOV / 2)); note = os.path.join(out, s["id"] + ".json")
    json.dump(dict(id=s["id"], camera=s["camera"], render=dict(front=f"stills/{s['id']}_front.webp", around=f"stills/{s['id']}_around.webp", tan=[round(half, 5), round(half * big[1] / big[0], 5)], k=K)), open(note, "w"))
    if out.endswith("public/stills"): enter([note])


def strew(eye, name):
    """Real grass, weeds and leaves all around the point of view."""
    try: import b_ground, b_plants
    except ImportError: return
    b_plants.cover(b_ground.outlines(), (*eye, eye[0], eye[1] - 1, eye[2], 90)); c = bpy.data.collections.get("cover")
    if c: c["camera"] = name


def main():
    p = argparse.ArgumentParser(); A = p.add_argument; A("--stops"); A("--quick", action="store_true"); A("--front", action="store_true", help="only the main view"); A("--spp", type=int, default=40); A("--mods", default="all"); A("--out", default=os.path.join(ROOT, "public/stills"))
    a = p.parse_args(); want = a.stops.split(",") if a.stops else ["hall", *(s["id"] for s in places.stops())]
    if "hall" in want: subprocess.run([sys.executable, os.path.join(ROOT, "blender/hall.py"), "--still", a.out, "--spp", str(a.spp), *(f for f in ("--quick", "--front") if f in sys.argv)], check=True)
    if want == ["hall"]: return
    bpy.ops.wm.read_factory_settings(use_empty=True); K_, D = shot.make([*shot.ORDER, "people"] if a.mods == "all" else a.mods.split(","), slopes=True)
    shot.emit(K_); shot.scatter(D); stops = [s for s in places.stops() if s["id"] in want]
    shot.engine(64, 64, a.spp, int(os.environ.get("NEU_THREADS", 0))); shot.sky(152.0); shot.air(); os.makedirs(a.out, exist_ok=True)
    for s in stops: strew(s["camera"]["position"], s["id"]); take(s, a.out, a.spp, a.quick, a.front)


def enter(notes):
    """Adds finished pictures to public/data/campus.json. Pictures of a stop whose camera has moved since are left out."""
    path = os.path.join(ROOT, "public/data/campus.json"); d = json.load(open(path)); stops = {t["id"]: t for t in d["stops"]}
    for n in notes:
        q = json.load(open(n)); t = stops.get(q["id"]); os.remove(n)
        if t and t["camera"] == q["camera"]: t["render"] = q["render"]
        else: print("the camera of", q["id"], "has moved, its picture is out of date")
    json.dump(d, open(path, "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()

"""A walk across the campus as a film: camera at eye height, students on their way, leaves moving in the wind.

    python blender/film.py --shot rotunda --frames 0:48 --out renders/film      # some frames of one shot
    python blender/film.py --shot rotunda --frames 0:1 --size 960x540 --spp 12  # a look at the framing
    python blender/film.py --list

Frames are graded like the still renders in shot.py. farm.py splits the shots over many machines and joins them.
"""
import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Euler, Vector

import shot
import terrain

FPS = 24
SHUTTER = 0.4          # share of a frame during which the picture is exposed


def shots():
    """name -> seconds, lens (horizontal degrees), camera keys and who is there.

    A camera key is time 0..1, x, height above the ground, z and the point it looks at (x, height, z). Heights with an "=" key
    are absolute, for rooms and drone views. People are (kind, clip, phase, x, z, facing): walkers go on along their facing.
    """
    N, S, E, W = math.pi, 0.0, math.pi / 2, -math.pi / 2
    return {
        "gate": dict(seconds=5, fov=72, keys=[(0, -11.5, 1.62, 188.5, 4, 3.0, 163), (1, -5.0, 1.62, 181.5, 6, 2.8, 158)], people=[("f1", "Walk", 0.1, 11.5, 182, N), ("m2", "Walk", 0.5, 13.0, 176, S), ("f3", "Talk", 0.0, 19.0, 178, W), ("m1", "Talk", 0.4, 18.0, 178.4, E)]),
        "covered-walk": dict(seconds=5, fov=68, keys=[(0, 10.9, 1.62, 112, 10.4, 1.9, 90), (1, 10.9, 1.62, 105, 10.6, 2.0, 80)], people=[("f2", "Walk", 0.0, 10.1, 104, N), ("f4", "Walk", 0.45, 11.0, 103.6, N), ("m3", "Walk", 0.2, 11.7, 84, S), ("m1", "Walk", 0.7, 10.2, 74, S)]),
        "rotunda": dict(seconds=6, fov=70, keys=[(0, -14.0, 1.62, 63, 14, 4.2, 38), (1, -10.5, 1.62, 58.5, 2, 6.5, 6)], people=[("m2", "Walk", 0.3, -3.5, 24.5, E), ("f1", "Walk", 0.6, 9.0, 24.0, W), ("f5", "Walk", 0.1, -11.0, 50, N)]),
        "main": dict(seconds=6, fov=74, keys=[(0, -13.5, 1.62, 19.8, 0, 5.2, 0), (1, -7.0, 1.62, 17.6, 1.5, 8.6, -1)], people=[("f3", "Walk", 0.2, -3.0, 13.2, E), ("m4", "Walk", 0.55, 6.5, 12.6, W), ("f2", "Talk", 0.0, 4.6, 14.4, W), ("m1", "Talk", 0.5, 3.6, 14.2, E)]),
        "school": dict(seconds=5, fov=72, keys=[(0, -124, 1.62, -49.5, -190, 6.0, -48.5), (1, -131, 1.62, -49.0, -196, 6.5, -48.5)], people=[("f4", "Talk", 0.1, -143, -47.2, E), ("f1", "Talk", 0.6, -144.2, -47.4, E), ("m2", "Walk", 0.3, -152, -55.5, E)]),
        "professional": dict(seconds=5, fov=70, keys=[(0, -298, 1.62, -103, -276, 9.0, -150), (1, -293, 1.62, -108, -273, 10.5, -152)], people=[("m3", "Walk", 0.0, -292, -118, W), ("f2", "Walk", 0.4, -289, -121, W)]),
        "lokal": dict(seconds=6, fov=62, keys=[(0, -170, 1.62, 92, -184, 6.0, 58), (1, -177, 1.62, 84, -184, 7.0, 56)], people=[("f5", "Walk", 0.25, -186, 81.5, E), ("m4", "Walk", 0.75, -188, 82.2, E)]),
        "management": dict(seconds=5, fov=72, keys=[(0, -130, 1.62, 172, -172, 8.0, 140), (1, -137, 1.62, 168, -174, 8.6, 140)], people=[("f1", "Walk", 0.5, -156, 155.5, W), ("m2", "Talk", 0.0, -163, 156, E), ("f3", "Talk", 0.5, -161.8, 156.2, W)]),
        "drone": dict(seconds=7, fov=66, absolute=True, keys=[(0, -22, 16, 150, 0, 2, 30), (1, -6, 34, 92, 0, 3, -10)], people=[]),
    }


def ease(t):
    return t * t * (3 - 2 * t) * 0.35 + t * 0.65            # starts and ends a little softer than a straight move


def handheld(t, seed):
    """Small slow movements of a person who holds a camera while walking: metres and radians."""
    r = np.random.default_rng(seed); out = np.zeros(6)
    for f in (0.35, 0.8, 1.7, 3.1): out += np.sin(2 * np.pi * (f * t + r.random(6))) * r.uniform(0.5, 1, 6) / f ** 0.9
    return out * np.array([0.006, 0.009, 0.006, 0.0022, 0.0022, 0.0016])


def pose(s, t, seconds, seed):
    k = s["keys"]; e = ease(t); i = max(0, min(len(k) - 2, sum(q[0] <= e for q in k) - 1)); a, b = k[i], k[i + 1]; w = (e - a[0]) / (b[0] - a[0]); v = [p + (q - p) * w for p, q in zip(a[1:], b[1:])]
    lift = (lambda x, z: 0.0) if s.get("absolute") else lambda x, z: shot_floor(x, z)
    eye = Vector((v[0], -v[2], v[1] + lift(v[0], v[2]))); at = Vector((v[3], -v[5], v[4] + (0 if s.get("absolute") else lift(a[4], a[6]) * (1 - w) + lift(b[4], b[6]) * w)))
    if s.get("absolute"): return eye, (at - eye).to_track_quat("-Z", "Y").to_euler()
    h = handheld(t * seconds, seed); step = math.sin(2 * math.pi * 1.85 * t * seconds)
    eye += Vector((h[0], h[1], h[2] + 0.010 * abs(step))); r = (at - eye).to_track_quat("-Z", "Y").to_euler(); return eye, Euler((r.x + h[3], r.y + h[4] + 0.0012 * step, r.z + h[5]))


def shot_floor(x, z):
    import places
    return places.floor(x, z)


def sway(first, last):
    """Trees lean a little and slowly, each in its own time."""
    for o in bpy.data.objects:
        kind = o.name.split(".")[0]
        if o.instance_type != "COLLECTION" or not kind.startswith(("tree", "palm", "mango", "acacia", "bamboo", "mast")): continue
        r = np.random.default_rng(abs(hash(o.name)) % 2**32); p, f, g = r.random(3) * 6.28, r.uniform(0.18, 0.3), r.uniform(0.7, 1.1)
        for n in range(first - 1, last + 2, 2):
            t = n / FPS; k = 0.0045 * (math.sin(6.28 * f * t + p[0]) + 0.35 * math.sin(6.28 * g * t + p[1]))
            o.rotation_euler[0], o.rotation_euler[1] = k, k * 0.6; o.keyframe_insert("rotation_euler", index=0, frame=n); o.keyframe_insert("rotation_euler", index=1, frame=n)


def crowd(s, first, last):
    if not s["people"]: return
    import b_people
    for kind, clip, phase, x, z, face in s["people"]:
        _, root = b_people.animated(kind, clip, phase); v = b_people.PEOPLE[kind]["walk_speed"] if clip == "Walk" else 0.0; root.rotation_euler[2] = face
        for n in range(first - 1, last + 2):
            d = v * n / FPS; px, pz = x + math.sin(face) * d, z + math.cos(face) * d; root.location = (px, -pz, shot_floor(px, pz)); root.keyframe_insert("location", frame=n)
        for c in root.animation_data.action.fcurves if hasattr(root.animation_data.action, "fcurves") else (): [setattr(k, "interpolation", "LINEAR") for k in c.keyframe_points]


def main():
    p = argparse.ArgumentParser(); A = p.add_argument; A("--shot"); A("--frames", default=""); A("--size", default="1920x1080"); A("--spp", type=int, default=28); A("--out", default=os.path.join(shot.ROOT, "renders/film")); A("--mods", default="all"); A("--list", action="store_true"); A("--no-people", action="store_true")
    a = p.parse_args(); all_shots = shots()
    if a.list:
        for n, s in all_shots.items(): print(n, s["seconds"] * FPS)
        return
    s = all_shots[a.shot]; total = s["seconds"] * FPS; first, last = (int(v) for v in (a.frames or f"0:{total}").split(":")); seed = sum(map(ord, a.shot))
    bpy.ops.wm.read_factory_settings(use_empty=True); K, D = shot.make([*shot.ORDER] if a.mods == "all" else a.mods.split(","), slopes=True); shot.emit(K); shot.scatter(D)
    w, h = map(int, a.size.split("x")); shot.engine(w, h, a.spp, int(os.environ.get("NEU_THREADS", 0))); shot.sky(152.0); shot.air(); S = bpy.context.scene; S.render.fps = FPS
    S.render.use_motion_blur = True; S.render.motion_blur_shutter = SHUTTER; S.cycles.motion_blur_position = "CENTER"; S.frame_start, S.frame_end = first, last
    if not a.no_people: crowd(s, first, last)
    sway(first, last)
    cam = shot.camera(a.shot, 0, 2, 0, 0, 2, -10, s["fov"]); cam.rotation_mode = "XYZ"; S.camera = cam; os.makedirs(a.out, exist_ok=True)
    for n in range(first - 1, last + 2):
        cam.location, cam.rotation_euler = pose(s, n / max(1, total - 1), s["seconds"], seed); cam.keyframe_insert("location", frame=n); cam.keyframe_insert("rotation_euler", frame=n)
    for n in range(first, last):
        out = os.path.join(a.out, f"{a.shot}_{n:04d}.jpg")
        if os.path.exists(out): continue
        t = time.time(); S.frame_set(n); png = out[:-4] + ".png"; S.render.filepath = png; S.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True); shot.grade(png, out, grain=0.009, seed=n + 1); os.remove(png); print("frame", a.shot, n, round(time.time() - t, 1), "s", flush=True)


if __name__ == "__main__":
    main()

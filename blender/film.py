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
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Euler, Vector

import shot
import terrain

FPS = 24
SHUTTER = 0.4          # share of a frame during which the picture is exposed


def shots():
    """name -> seconds, lens (horizontal degrees), camera keys and who is there; `ev` brightens a place in the shade, in stops.

    A camera key is time 0..1, x, height above the ground, z and the point it looks at (x, height, z). Heights with an "=" key
    are absolute, for rooms and drone views. People are (kind, clip, phase, x, z, facing): walkers go on along their facing.
    `rides` are vehicles of the campus that set off, as kind, x, z and metres per second. `without` leaves out the ones in the way.
    """
    N, S, E, W = math.pi, 0.0, math.pi / 2, -math.pi / 2
    return {
        "gate": dict(seconds=4.5, fov=74, keys=[(0, 10.0, 1.62, 189.5, -2.0, 3.6, 170), (1, 8.0, 1.62, 183.5, 0.5, 3.2, 164)], people=[("f1", "Walk", 0.1, 13.6, 181.5, N), ("m2", "Walk", 0.5, 12.2, 172, S), ("f3", "Talk", 0.0, 17.6, 178, W), ("m1", "Talk", 0.4, 16.6, 178.4, E)]),
        "covered-walk": dict(seconds=4, fov=70, ev=0.3, keys=[(0, 9.5, 1.62, 113, 9.9, 1.9, 90), (1, 9.4, 1.62, 107.5, 10.3, 2.0, 80)], people=[("f2", "Walk", 0.0, 9.1, 105.5, N), ("f4", "Walk", 0.45, 9.9, 105, N), ("m3", "Walk", 0.2, 12.5, 90, S), ("m1", "Walk", 0.7, 12.9, 80, S)]),
        "rotunda": dict(seconds=4.5, fov=72, keys=[(0, 8.6, 1.62, 61.5, -1.6, 4.6, 28), (1, 5.4, 1.62, 56.8, -1.6, 7.4, 12)], people=[("m2", "Walk", 0.3, -3.5, 24.5, E), ("f1", "Walk", 0.6, 7.0, 24.4, W), ("f5", "Walk", 0.1, -9.6, 52, N)]),
        "main": dict(seconds=5, fov=74, keys=[(0, -13.5, 1.62, 19.8, 0, 5.2, 0), (1, -7.5, 1.62, 17.6, 1.5, 8.6, -1)], people=[("f3", "Walk", 0.2, -3.0, 13.6, E), ("m4", "Walk", 0.55, 6.5, 13.0, W), ("f2", "Talk", 0.0, 4.6, 14.6, W), ("m1", "Talk", 0.5, 3.6, 14.4, E)]),
        # the forum in University Hall: down from the balcony over the audience towards the stage, in the coordinates of docs/hall.json
        "hall": dict(seconds=5, fov=72, hall=True, ev=-0.7, absolute=True, steady=True, keys=[(0, 0.9, 4.25, -11.2, 0.2, 1.3, -28.0), (1, 0.25, 3.25, -14.6, 0.0, 1.35, -28.0)], people=[]),
        "volleyball": dict(seconds=5, fov=72, ev=0.2, events=["volleyball"], at=2.2, keys=[(0, -97.3, 1.62, -53.4, -76, 1.7, -61.5), (1, -96.2, 1.62, -55.6, -75, 1.9, -61.0)], people=[]),
        "food-hall": dict(seconds=5, fov=74, ev=0.25, events=["food"], at=4.0, keys=[(0, -96.75, 1.62, 145.2, -97.4, 1.25, 130), (1, -96.8, 1.62, 142.9, -96.4, 1.3, 128)], people=[]),
        "program": dict(seconds=4.5, fov=66, events=["program"], at=3.0, keys=[(0, -194.6, 1.75, -128.6, -184.5, 2.2, -110), (1, -192.0, 1.75, -128.0, -183.6, 2.3, -109.5)], people=[]),
        "gym": dict(seconds=4, fov=80, absolute=True, keys=[(0, -83.0, 13.95, -27.4, -71, 10.2, -17), (1, -82.8, 13.85, -23.6, -69, 10.2, -19)], people=[]),
        "school": dict(seconds=4.5, fov=74, ev=0.3, keys=[(0, -212.0, 1.62, -48.2, -160, 5.6, -48.2), (1, -206.0, 1.62, -48.0, -150, 6.2, -48.2)], people=[("f4", "Talk", 0.1, -196, -46.4, E), ("f1", "Talk", 0.6, -195.0, -46.6, W), ("m2", "Walk", 0.3, -186, -52, W)]),
        "professional": dict(seconds=4, fov=74, ev=0.25, keys=[(0, -241.0, 1.62, -217.3, -257, 7.4, -190), (1, -242.5, 1.62, -214.4, -257, 8.6, -190)], people=[("m3", "Walk", 0.0, -250.5, -211.0, W), ("f2", "Walk", 0.4, -249.0, -209.8, E)]),
        "lokal": dict(seconds=5, fov=60, keys=[(0, -200.5, 1.62, 90.5, -185, 5.0, 66), (1, -193.5, 1.62, 86.5, -184.4, 6.6, 64)], people=[("f5", "Walk", 0.25, -192, 80.8, E), ("m4", "Walk", 0.75, -193.2, 81.4, E)]),
        "management": dict(seconds=4, fov=74, keys=[(0, -162.4, 1.62, 177.4, -167, 7.6, 149), (1, -163.4, 1.62, 172.0, -168, 9.0, 148)], people=[("f1", "Walk", 0.5, -156, 155.5, W), ("m2", "Talk", 0.0, -165, 157, E), ("f3", "Talk", 0.5, -163.9, 157.2, W)]),
        "drone": dict(seconds=5.5, fov=66, absolute=True, steady=True, keys=[(0, -14, 14, 152, -1, 3, 30), (1, -6, 33, 100, 0, 4, -8)], people=[]),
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
    if s.get("steady"): return eye, (at - eye).to_track_quat("-Z", "Y").to_euler()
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
        r = np.random.default_rng(zlib.crc32(o.name.encode())); p, f, g = r.random(3) * 6.28, r.uniform(0.18, 0.3), r.uniform(0.7, 1.1)
        for n in range(first - 1, last + 2, 2):
            t = n / FPS; k = 0.0045 * (math.sin(6.28 * f * t + p[0]) + 0.35 * math.sin(6.28 * g * t + p[1]))
            o.rotation_euler[0], o.rotation_euler[1] = k, k * 0.6; o.keyframe_insert("rotation_euler", index=0, frame=n); o.keyframe_insert("rotation_euler", index=1, frame=n)


def traffic(s, first, last):
    """Sets off the `rides` of a shot and removes what is in the way of its camera."""
    def find(kind, x, z): return min((o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.name.split(".")[0] == kind), key=lambda o: math.hypot(o.location.x - x, -o.location.y - z))
    for kind, x, z in s.get("without", ()): bpy.data.objects.remove(find(kind, x, z))
    for kind, x, z, speed in s.get("rides", ()):
        o = find(kind, x, z); ahead = o.matrix_basis.to_3x3() @ Vector((0, -1, 0)); start = o.location.copy(); lift = start.z - shot_floor(x, z)
        for n in range(first - 1, last + 2):
            q = start + Vector((ahead.x, ahead.y, 0)).normalized() * speed * n / FPS; q.z = shot_floor(q.x, -q.y) + lift; o.location = q; o.keyframe_insert("location", frame=n)


def crowd(s, first, last):
    if not s["people"]: return
    import b_people
    for kind, clip, phase, x, z, face in s["people"]:
        _, root = b_people.animated(kind, clip, phase); v = b_people.PEOPLE[kind]["walk_speed"] if clip == "Walk" else 0.0; root.rotation_euler[2] = face
        for n in range(first - 1, last + 2):
            d = v * n / FPS; px, pz = x + math.sin(face) * d, z + math.cos(face) * d; root.location = (px, -pz, shot_floor(px, pz)); root.keyframe_insert("location", frame=n)
        for c in root.animation_data.action.fcurves if hasattr(root.animation_data.action, "fcurves") else (): [setattr(k, "interpolation", "LINEAR") for k in c.keyframe_points]


def scenes(s, total):
    """Whole events, see events.py, as far as this camera shows them. Every machine sets up the whole shot, so nobody jumps where two parts meet."""
    if not s.get("events"): return
    import event_people
    k = s["keys"]; eye = Vector((k[0][1], k[0][3])); ahead = Vector((k[0][4], k[0][6])) - eye; ahead.normalize(); half = math.cos(math.radians(min(85, s["fov"] / 2 + 14)))
    def seen(p): d = Vector((p.x, p.z)) - eye; return d.length < 95 and (d.length < 1.5 or d.normalized().dot(ahead) > half) and all((Vector((p.x, p.z)) - Vector((q[1], q[3]))).length > 1.3 for q in k)
    print("people in the events:", event_people.place(s["events"], start=s.get("at", 0.0), first=0, last=total, seen=seen), flush=True)


def main():
    p = argparse.ArgumentParser(); A = p.add_argument; A("--shot"); A("--frames", default=""); A("--size", default="1600x900"); A("--spp", type=int, default=20); A("--out", default=os.path.join(shot.ROOT, "renders/film")); A("--mods", default="all"); A("--list", action="store_true"); A("--no-people", action="store_true")
    a = p.parse_args(); all_shots = shots()
    if a.list:
        for n, s in all_shots.items(): print(n, int(s["seconds"] * FPS))
        return
    s = all_shots[a.shot]; total = int(s["seconds"] * FPS); first, last = (int(v) for v in (a.frames or f"0:{total}").split(":")); seed = sum(map(ord, a.shot))
    bpy.ops.wm.read_factory_settings(use_empty=True); inside = s.get("hall", False)
    if inside: import hall; hall.scene(12.0, 0, total)            # always the whole shot, so that everybody moves on evenly from one machine's frames to the next
    else: K, D = shot.make([*shot.ORDER] if a.mods == "all" else a.mods.split(","), slopes=True); shot.emit(K); shot.scatter(D)
    w, h = map(int, a.size.split("x")); shot.engine(w, h, a.spp, int(os.environ.get("NEU_THREADS", 0)), 0.35 + s.get("ev", 0)); S = bpy.context.scene; S.render.fps = FPS
    if not inside: shot.sky(152.0); shot.air()
    S.render.use_motion_blur = True; S.render.motion_blur_shutter = SHUTTER; S.render.motion_blur_position = "CENTER"; S.frame_start, S.frame_end = first, last
    if not a.no_people:
        crowd(s, first, last)
        if not inside: scenes(s, total)
    if not inside:
        # Moving traffic. People in open vehicles have no faces, so those keep 8 m from the camera. The path has to be that of the whole shot.
        import traffic as cars
        way = [(q[0] * s["seconds"], q[1], q[3]) for q in s["keys"]]; begin = max(first - 1, 0)
        cars.scene(begin / FPS, (last + 1) / FPS, FPS, seed=3, near=(way[0][1], way[0][2], 200), first=begin, path=way, clear=8, without=())
    if not inside: sway(first, last); traffic(s, first, last)
    cam = shot.camera(a.shot, 0, 2, 0, 0, 2, -10, s["fov"]); cam.rotation_mode = "XYZ"; S.camera = cam; os.makedirs(a.out, exist_ok=True)
    for n in range(first - 1, last + 2):
        cam.location, cam.rotation_euler = pose(s, n / max(1, total - 1), s["seconds"], seed); cam.keyframe_insert("location", frame=n); cam.keyframe_insert("rotation_euler", frame=n)
    for n in range(first, last):
        out = os.path.join(a.out, f"{a.shot}_{n:04d}.jpg")
        if os.path.exists(out): continue
        t = time.time(); S.frame_set(n); png = out[:-4] + ".png"; S.render.filepath = png; S.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True); shot.grade(png, out, grain=0.009, seed=n + 1); os.remove(png); print("frame", a.shot, n, round(time.time() - t, 1), "s", flush=True)


if __name__ == "__main__":
    main()

"""Vehicles as they look from a few steps away: the render models of vehicles.py with their real panel gaps, lamps, cabins and rims, thinned until
the page can draw them. The page shows them from nearby, see src/world/props.ts and traffic.ts; beyond that the light models take over.

    python blender/close_ups.py && node blender/graft.mjs      # after campus.py: vehicles, street furniture and tableware of public/models/props.glb
"""
import copy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import vehicles as V
from vehicles import Model, TAU, grad, grid_faces, unit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders", "tmp", "street")            # the new parts, before blender/graft.mjs puts them into props.glb
INSIDE = ("cabin", "seat", "dash", "liner", "under")                                                        # seen through tinted glass or not at all
LAMP = ("reflector", "bowl", "facet", "lens_amber", "lens_red", "red_plastic", "lens_clear")
# vehicles whose wheels stood in a kerb or in the road as the page draws it: x, z, and how far they move along x, up and along z
SETTLED = ((-221.87, 159.95, 0.2, 0.014, 0.0), (60.19, 41.33, 0.15, 0.005, 0.0), (90.14, 34.70, 0.0, 0.115, 0.0), (-148.23, 83.49, 0.0, 0.074, 0.0))
BUDGET = dict(paint=4900, glass=420, trim=1700, inside=1100, lamp=2800, rest=1700, wheel=950)


def _group(mat):
    if mat in ("paint", "carpaint"): return "paint"
    if mat.startswith("glass"): return "glass"
    if mat == "trim": return "trim"
    return "inside" if mat in INSIDE else "lamp" if mat in LAMP else "rest"


def fewer(parts, target, w=0.6):
    """Thins several parts together, see vehicles.slim."""
    M = Model(); M.parts = [list(p) for p in parts]
    return V.slim(M, target).parts if M.parts else []


def tyre(D, w, rim, seg=30):
    """Tyre with a rounded shoulder, two lines round its flank and a tread whose blocks have real edges."""
    M = Model(); R, h, s = D / 2, w / 2, rim * 0.0254 / 2; t = np.arange(seg * 2) * TAU / (seg * 2); c = np.stack([0 * t, np.sin(t), np.cos(t)], 1)
    prof = [(s - 0.004, h - 0.020), (s + 0.008, h - 0.007), (s + 0.30 * (R - s), h + 0.004), (s + 0.60 * (R - s), h + 0.004), (R - 0.022, h - 0.008), (R - 0.007, h - 0.022)]
    M.lathe("tyre", prof, axis=(1, 0, 0), seg=seg, sharp=60); M.lathe("tyre", [(R - 0.022, -h + 0.008), (s, -h + 0.02)], axis=(1, 0, 0), seg=seg)
    # the tread: every second block of the shoulders is set back, which gives the outline of the tyre its small teeth
    x = [h - 0.022, h * 0.62, h * 0.60, h * 0.30, h * 0.28, -h * 0.28, -h * 0.30, -h * 0.60, -h * 0.62, -h + 0.022]; low = [0, 0, 1, 1, 0, 0, 1, 1, 0, 0]
    rows = []
    for i, (a, d) in enumerate(zip(x, low)):
        cut = np.where(np.arange(seg * 2) % 2 == 0, 0.0055, 0.0) if i in (0, 1, 8, 9) else 0 * t
        rows.append(c * (R - 0.0075 * d - cut - (0.006 if i in (0, 9) else 0))[:, None] + (a, 0, 0))
    P = np.array(rows).reshape(-1, 3); T = grid_faces(len(rows), seg * 2, wrap_m=True); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T[:, ::-1] if (f * (P[T[:, 0]] * (0, 1, 1))).sum() < 0 else T
    M.add("tread", P, T, unit(P * (0, 1, 1))); return M


def close_wheel(full, D, w, rim):
    """The rim, disc and nuts of the render wheel in the tyre above."""
    M = tyre(D, w, rim); M.parts += fewer([p for p in full.parts if p[0] not in ("tyre", "under")], BUDGET["wheel"] - 380); return M


def painted(parts, kind, c, length):
    """Gives the paintwork its place in the panel picture with the road film: from the side, the front or the rear, whichever a face looks to."""
    _, px, at, H = V.paint_sheet(kind, c); middle = c["front"] + c["base"] * 0.5; out = []
    for mat, P, T, N, uv in parts:
        if _group(mat) != "paint": out.append([mat, P, T, N, uv]); continue
        n = np.abs(N[T].mean(1)); n[:, 2] *= 1.05; best = n.argmax(1); back = P[T][:, :, 1].mean(1) > middle; X = np.abs(P[:, 0])
        if (best == 2).any(): k, q = np.unique(T[best == 2], return_inverse=True); out.append(["carpaint", P[k], q.reshape(-1, 3), N[k], uv[k]])      # plain: the picture's gaps on the bonnet lie beside the real ones
        for mask, view, a, b in ((best == 0, "side", P[:, 1], H - P[:, 2]), ((best == 1) & ~back, "front", X, H - P[:, 2]), ((best == 1) & back, "rear", X, H - P[:, 2])):
            if mask.any(): k, q = np.unique(T[mask], return_inverse=True); out.append(["paint", P[k], q.reshape(-1, 3), N[k], np.stack([(at[view][0] + a * px) / 1024, 1 - (at[view][1] + b * px) / 1024], 1)[k]])
    return out


def car(kind):
    """Body and wheels of a car. The wheels come once, with their places."""
    c = V.CARS[kind]; S = V.build(kind)[0][1]; groups = {}
    for p in S.parts:
        if p[0] in LAMP and p[0] not in ("lens_red", "red_plastic") or p[0] == "chrome" and np.ptp(p[1][:, 0]) < 0.3 and p[1][:, 1].max() < 1.0:      # what is inside a lamp stays behind its lens, also where the body turns a corner
            d = S.F(p[1]) + 0.004; p = [p[0], p[1] - unit(grad(S.F, p[1])) * np.maximum(d, 0)[:, None], *p[2:]]
        if p[0] == "under" and p[1][:, 2].max() < c["sill"] + 0.05: groups.setdefault("floor", []).append(p); continue
        groups.setdefault(_group(p[0]), []).append(p)
    M = Model(); M.length = S.length; M.parts += groups.pop("floor", [])
    for g, parts in groups.items(): M.parts += fewer(parts, BUDGET[g])
    M.parts = painted(M.parts, kind, c, S.length); D, w, rim = c["tyre"]; W = close_wheel(S.wheels[0][0], D, w, rim); M.wheels = [(W, s, a, track, r) for _, s, a, track, r in S.wheels]; return M


def standing(M):
    """The same with its wheels on."""
    out = Model(); out.parts = list(M.parts); out.length = M.length
    for w, s, a, track, r in M.wheels: i = out.mark(); out.merge(w); out.move(i, V.turn("x", 40 * a + 20 * s) if s > 0 else V.turn("z", 180) @ V.turn("x", 40 * a), (s * track, a, r))
    return out


def two_wheeler(M, target=4600):
    """A motorcycle keeps its shape best when everything is thinned together, tyres apart."""
    out = Model(); out.parts = fewer([p for p in M.parts if p[0] == "tyre"], 700) + fewer([p for p in M.parts if p[0] != "tyre"], target - 700); return out


# ------------------------------------------------------------------ files of the page
SOFT = ("chair_white", "cone", "bin_green", "barrier_yellow", "barrier_white")        # street furniture that is worth a closer look


def _object(name, me, parent):
    o = bpy.data.objects.new(name, me); o.parent = parent; bpy.context.scene.collection.objects.link(o); return o


def street():
    """Everything of b_street.py that stands on the page, with its far and close versions, and the tableware. Cars come once and white; blender/graft.mjs makes a node for every colour."""
    import json
    from types import SimpleNamespace
    import b_street as B, campus, tableware
    path = os.path.join(ROOT, "public/data/campus.json"); rows = {}
    for k, r in json.load(open(path))["instances"].items(): base = k.split("-")[0]; rows.setdefault(base, []).extend(r)
    colours = {}
    for k in list(rows):
        body, _, tone = k.partition("_")
        if body in V.CARS and tone in V.PAINT: colours.setdefault(body, []).append(tone)
    keep = {k: [[0, 0, 0, 0, 1]] * 40 for k in rows if k.partition("_")[0] not in V.CARS and B.web(k)}
    plain = campus.props(SimpleNamespace(instances=keep))[0]; made = list(plain)
    for e in [o for o in plain if o.type == "EMPTY"]:
        base, _, i = e.name.partition("-"); i = int(i or 0)
        if base == "motorcycle": k = (0, 7, 1, 2, 8, 3, 4, 9, 5, 6, 10)[i]; kind, v = ("scooter", k) if k < 7 else ("underbone", k - 7); M = two_wheeler(V.build(kind, v)[0][1]); me = V.web_mesh("close_" + e.name, M, kind, V.BIKES[kind][1][v]["paint"], (0, V.BIKES[kind][3], 0), k * 7, clear=True)
        elif base in SOFT: M = Model(); M.parts = fewer(B.FURNITURE[base][i]().parts, 2600); me = V.web_mesh("close_" + e.name, M)
        else: continue
        made.append(_object("close_" + e.name, me, e)); print(e.name, M.tris(), flush=True)
    for body in colours:
        e = bpy.data.objects.new("body_" + body, None); bpy.context.scene.collection.objects.link(e); made.append(e); L = V.light(body); mid = L.length / 2; M = standing(car(body))
        for name, m in (("part_", L), ("far_", V.slim(copy.deepcopy(L), 860)), ("close_", M)): made.append(_object(name + body, V.web_mesh(name + body, m, body, "any", (0, mid, 0), 7 * len(made), clear=name == "close_"), e)); print(body, name, m.tris(), flush=True)
    for kind, f in tableware.KINDS.items(): e = bpy.data.objects.new(kind, None); bpy.context.scene.collection.objects.link(e); M = f(); few = Model(); few.parts = fewer(M.parts, max(300, M.tris() * 0.28)); made += [e, _object("part_" + kind, V.web_mesh("part_" + kind, few, clear=True), e), _object("close_" + kind, V.web_mesh("close_" + kind, M, clear=True), e)]; print(kind, M.tris(), flush=True)
    json.dump(dict(colours={b: {t: V.PAINT[t] for t in ts} for b, ts in colours.items()}, laid=tableware.places(), settled=SETTLED), open(os.path.join(OUT, "street.json"), "w")); return made


def main():
    import campus
    bpy.ops.wm.read_factory_settings(use_empty=True); os.makedirs(OUT, exist_ok=True); was = campus.ROOT; campus.ROOT = OUT; os.makedirs(os.path.join(OUT, "public/models"), exist_ok=True)
    try: campus.export(street(), "street", 2048)
    finally: campus.ROOT = was


if __name__ == "__main__": main()

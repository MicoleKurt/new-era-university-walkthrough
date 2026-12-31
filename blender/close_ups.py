"""Vehicles as they look from a few steps away: the render models of vehicles.py with their real lamps, cabins and rims, thinned until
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
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import vehicles as V
from vehicles import Model, TAU, grad, grid_faces, unit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders", "tmp", "street")            # the new parts, before blender/graft.mjs puts them into props.glb
INSIDE = ("cabin", "seat", "dash", "liner", "under")                                                        # seen through tinted glass or not at all
LAMP = ("reflector", "bowl", "facet", "lens_amber", "lens_red", "red_plastic", "lens_clear")
# vehicles whose wheels stood in a kerb or in the road as the page draws it: x, z, and how far they move along x, up and along z
SETTLED = ((-221.87, 159.95, 0.2, 0.014, 0.0), (60.19, 41.33, 0.15, 0.005, 0.0), (90.14, 34.70, 0.0, 0.115, 0.0), (-148.23, 83.49, 0.0, 0.074, 0.0))
BUDGET = dict(skin=6200, paint=800, trim=1900, inside=1900, lamp=2600, rest=1500, wheel=950)


def _group(mat):
    if mat in ("paint", "carpaint"): return "paint"
    if mat == "trim": return "trim"
    return "inside" if mat in INSIDE else "lamp" if mat in LAMP else "rest"


def fewer(parts, target, hold=3):
    """Thins several parts together, see vehicles.slim."""
    M = Model(); M.parts = [list(p) for p in parts]
    return V.slim(M, target, hold).parts if M.parts else []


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


def painted(parts, kind, c):
    """Gives the paintwork its place in the panel picture, which has the gaps and the road film: from the side, above, the front or the rear, whichever a face looks to."""
    _, px, at, H = V.paint_sheet(kind, c); middle = c["front"] + c["base"] * 0.5; out = []
    for mat, P, T, N, uv in parts:
        if _group(mat) != "paint": out.append([mat, P, T, N, uv]); continue
        n = np.abs(N[T].mean(1)); n[:, 2] *= 1.05; best = n.argmax(1); back = P[T][:, :, 1].mean(1) > middle; X = np.abs(P[:, 0])
        for mask, view, a, b in ((best == 0, "side", P[:, 1], H - P[:, 2]), (best == 2, "top", P[:, 1], X), ((best == 1) & ~back, "front", X, H - P[:, 2]), ((best == 1) & back, "rear", X, H - P[:, 2])):
            if mask.any(): k, q = np.unique(T[mask], return_inverse=True); out.append(["paint", P[k], q.reshape(-1, 3), N[k], np.stack([(at[view][0] + a * px) / 1024, 1 - (at[view][1] + b * px) / 1024], 1)[k]])
    return out


class Skinned(V.Car):
    """The render model without its panels. Those are loose sheets whose edges part when they are thinned, so that one sees through the body; here one
    closed skin takes their place, on which paint, window frames, glass and lenses share every edge."""

    def glasshouse(self): pass

    def panels(self, paint): pass

    def panel(self, mat, part, inset=0.0, lip=0.012, **more):
        if mat in ("paint", "carpaint") or mat.startswith("lens") and inset == 0.001: return
        super().panel(mat, part, inset, lip, **more)

    def rear(self):
        for lamp in self.c.get("taillamps", ()): self.lamp({**lamp, "rear": True})


def divide(P, T, tag, R, new, old=0):
    """Like vehicles.divide, but splits what has a tag already along the same line, or the two sides would no longer share their points. `old`: the tag whose triangles inside get the new one."""
    r = R(P); at, tris, tags = [], [], []; n = 0
    for t in np.unique(tag):
        for side, s in ((r, True), (-r, False)):
            a, b = V.clip(P, T[tag == t], side) if (tag == t).any() else (P[:0], T[:0])
            if len(b): at.append(a); tris.append(b + n); tags.append(np.full(len(b), new if s and t == old else t)); n += len(a)
    W, U, g = np.vstack(at), np.vstack(tris), np.concatenate(tags); near = cKDTree(W).query_pairs(4e-5, output_type="ndarray"); _, same = connected_components(coo_matrix((np.ones(len(near)), near.T), (len(W), len(W))), False); _, first = np.unique(same, return_index=True); k, U = W[first], same[U]      # by distance: rounding would part points that lie on both sides of a step
    ok = (U[:, 0] != U[:, 1]) & (U[:, 1] != U[:, 2]) & (U[:, 0] != U[:, 2]); return k, U[ok], g[ok]


def skin(kind, target=BUDGET["skin"]):
    """The closed body: [material, points, triangles, normals, None], thinned as one mesh."""
    c = V.CARS[kind]; S = V.Car(c); P, T = S.V, S.T; zc, ym = S.zc, c["front"] + c["base"] * 0.5; mats = ["paint"]
    P, T = V.clip(P, T, -S.rtop([(c["bed"][1], -1), (c["bed"][1], c["bed"][0]), (c["bed"][2], c["bed"][0]), (c["bed"][2], -1)], 0.05, 0.9)(P)) if "bed" in c else (P, T); wall = lambda o: S.rwall(o["at"], o.get("r", 0.02)); jobs = []
    def job(mat, R, fine=0.03, old=0): jobs.append((mat, R, fine, old)); return len(jobs)
    for key, front, band in (("windshield", True, 0.045), ("rear_glass", False, 0.035)):      # the pane first, then what is left of the outline: its black border
        if key in c: R = S.rend(c[key], ym if front else ym + 0.4, front); job("glass_front" if front else "glass_side", lambda V_, R=R, b=band: R(V_) + b); job("gloss", R)
    for q in c["panes"]: job("glass_side", S.rside(q, 0.02, 0.4))
    job("gloss" if c.get("gloss_pillars", True) else "trim", S.rside(c["side_glass"], 0.03, 0.4))
    for o in c.get("openings", ()): job("hole", wall(o), 0.022)
    for o in (*c.get("headlamps", ()), *c.get("taillamps", ())):
        whole = job(o.get("lens", "lens_clear"), wall(o), 0.022)
        for q in o.get("fields", ()): job(q["mat"], S.rwall(q["at"], q.get("r", 0.01)), 9.0, whole)      # parts of this lens in another colour
    for o in c.get("openings_r", ()):
        if o.get("flush") or o.get("back", "trim") != "paint": job(o["mat"] if o.get("flush") else o.get("back", "trim"), wall(o), 0.022)
    if "cowl" in c: job("trim", S.rtop(c["cowl"], 0.01, 0.6))
    arch = lambda V_: np.minimum.reduce([np.hypot(V_[:, 1] - a, V_[:, 2] - zc) for a in S.axles]) - S.ra
    if "clad" in c: w, z0 = c["clad"]; job("trim", lambda V_: np.maximum(np.minimum(arch(V_) - w, V_[:, 2] - z0), 0.45 - np.abs(V_[:, 0])))
    for _, R, fine, _ in jobs: P, T = V.refine(P, T, R, fine)
    P = V.settle(S.F, P, 1); P, T = V.refine(P, T, arch, 0.04); P = V.settle(S.F, P, 1)
    for a in S.axles: P, T = V.clip(P, T, -np.maximum(np.hypot(P[:, 1] - a, P[:, 2] - zc) - S.ra, 0.45 - np.abs(P[:, 0])))
    P, T = V.clip(P, T, c["sill"] + 0.012 - P[:, 2]); P, T = V.weld(P, T); tag = np.zeros(len(T), int)
    for mat, R, _, old in jobs: mats.append(mat); P, T, tag = divide(P, T, tag, R, len(mats) - 1, old)
    keep = np.isin(tag, [i for i, m in enumerate(mats) if m != "hole"]); same = [mats.index(m) for m in mats]; k, T, tag = V.thin(P, T[keep], np.array(same)[tag[keep]], target, 1.0, 40); P = P[k]
    E = V.rims(T); after = dict(E.tolist()); lost = {tuple(np.roll(q, -int(np.argmin(q)))) for a in after for q in [(a, after[a], after.get(after[a]))] if q[2] is not None and after.get(q[2]) == a}      # a lost triangle leaves three open edges
    for a, b, d in lost: T = np.vstack([T, [(b, a, d)]]); tag = np.r_[tag, 0]
    N, G = unit(grad(S.F, P, 0.004)), V.smooth_normals(P, T); N = np.where((N * G).sum(1)[:, None] < 0.8, G, N); out = []      # on a crease the slope of the field can point anywhere, which shows as a dark spot
    for i in np.unique(tag): u, q = np.unique(T[tag == i], return_inverse=True); out.append([mats[i], P[u], q.reshape(-1, 3), N[u], np.zeros((len(u), 2))])
    return out


def car(kind):
    """Body and wheels of a car. The wheels come once, with their places."""
    c = V.CARS[kind]; S = Skinned(c).assemble(); groups = {}
    for p in S.parts:
        if p[0] in LAMP and p[0] not in ("lens_red", "red_plastic") or p[0] == "chrome" and np.ptp(p[1][:, 0]) < 0.3 and p[1][:, 1].max() < 1.0:      # what is inside a lamp stays behind its lens, also where the body turns a corner
            d = S.F(p[1]) + 0.004; p = [p[0], p[1] - unit(grad(S.F, p[1])) * np.maximum(d, 0)[:, None], *p[2:]]
        if p[0] == "cabin": a, b = V.clip(p[1], p[2], S.ra + 0.02 - np.minimum.reduce([np.hypot(p[1][:, 1] - q, p[1][:, 2] - S.zc) for q in S.axles])); p = [p[0], a, b, unit(grad(S.F, a)) * -1, np.zeros((len(a), 2))]      # not through the wheel openings
        if p[0] in INSIDE[:4]:      # nothing of the cabin reaches through the body or under a load bed
            a, b = p[1], p[2]; out = S.F(a) + 0.015
            if "bed" in c: out = np.maximum(out, a[:, 1] - c["bed"][1] + 0.05)
            b = b[(out[b] < 0).all(1)]
            if not len(b): continue
            k, q = np.unique(b, return_inverse=True); p = [p[0], a[k], q.reshape(-1, 3), p[3][k], p[4][k]]
        if p[0] == "under" and (len(p[2]) < 200 or p[1][:, 2].max() < c["sill"] + 0.05): groups.setdefault("floor", []).append(p); continue
        groups.setdefault(_group(p[0]), []).append(p)
    M = Model(); M.length = S.length; M.parts += groups.pop("floor", [])
    for g, parts in groups.items(): M.parts += fewer(parts, BUDGET[g], 12)
    M.parts += skin(kind)
    if "bed" in c: x, y0, y1, d = c["bed"]; z = 1.235; q = [(-x, y0), (x, y0), (x, y1), (-x, y1)]; M.flat("liner_black", [[(u, v, z - d) for u, v in q]] + [[(*q[j], z), (*q[(j + 1) % 4], z), (*q[(j + 1) % 4], z - d), (*q[j], z - d)] for j in range(4)])
    M.parts = painted(M.parts, kind, c); D, w, rim = c["tyre"]; W = close_wheel(S.wheels[0][0], D, w, rim); M.wheels = [(W, s, a, track, r) for _, s, a, track, r in S.wheels]; return M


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

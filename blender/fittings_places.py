"""python blender/fittings_places.py REPO OUT.json : runs the builders of the campus and notes where air conditioners and doors stand, with their size.
Nothing is drawn or saved apart from OUT.json. The builders decide the places, so they are the same as in the finished models."""
import json, os, sys
REPO, OUT = map(os.path.abspath, sys.argv[1:3]); sys.path.insert(0, os.path.join(REPO, "blender")); os.chdir(REPO); sys.argv = sys.argv[:1]
import shot, b_main, b_integrated, b_management_in
found = []; knobs = []
def mark(K, F, kind, u0, u1, v0, v1, d0, d1, **more):
    """Four points: lower left at the back, then along the wall, up, and out of it."""
    P = [F.p(u0, v0, d0), F.p(u1, v0, d0), F.p(u0, v1, d0), F.p(u0, v0, d1)]; found.append(dict(kind=kind, group=K.group, **more))
    K.poly("MARK", P, uv=[(len(found) - 1, 0)] * 4)
old_main = b_main.aircon
def main_ac(F, u, v, rng, face="main_ac_dark"):
    seen = []; bar = F.bar
    F.bar = lambda m, a, b, c, d, e, f, *r: (seen.append((m, a, b, c, d, e, f)), bar(m, a, b, c, d, e, f, *r))[1]
    try: old_main(F, u, v, rng, face)
    finally: del F.bar
    m, a, b, c, d, e, f = seen[0]; mark(F.k, F, "ac", a, b, c, d, 0.0, f, colour=m, face=face)
b_main.aircon = main_ac
old_school = b_integrated.aircon
def school_ac(F, u, v, *a, **k):
    seen = []; box = F.box
    F.box = lambda m, a, b, c, d, e, f, *r: (seen.append((m, a, b, c, d, e, f)), box(m, a, b, c, d, e, f, *r))[1]
    try: old_school(F, u, v, *a, **k)
    finally: del F.box
    m, a, b, c, d, e, f = seen[0]; mark(F.k, F, "ac", a, b, c, d, 0.0, f, colour=m, face="is_louvre")
b_integrated.aircon = school_ac
old_door = b_main.steel_door
def steel_door(F, u, y, d, s=1, w=0.86, h=2.10, leaf="main_steeldoor"):
    K = F.k; had = {k: len(v[1]) for k, v in K.parts.items() if k[1] == 'alu'}
    old_door(F, u, y, d, s, w, h, leaf)
    knobs.extend((k, i) for k, v in K.parts.items() if k[1] == 'alu' for i in range(had.get(k, 0), len(v[1])))      # the plain box that stood for a knob
    mark(F.k, F, "door", u, u + w, y, y + h, d + 0.022, d + 0.122, side=s, leaf=leaf)
b_main.steel_door = steel_door
old_in = b_management_in.door
def som_door(K, F, a, b, y, hinge=1, mat="somin_door", h=2.10):
    old_in(K, F, a, b, y, hinge, mat, h); mark(K, F, "door_in", a + 0.06, b - 0.06, y, y + h - 0.06, 0.012, 0.112, side=hinge, leaf=mat)
b_management_in.door = som_door
K, D = shot.make([m for m in shot.ORDER if m not in ("people", "around", "plants", "street")], slopes=True)
out = []
for (g, m), (V, F, U, S) in K.parts.items():
    if m != "MARK": continue
    for f in F:
        i = round(U[f[0]][0]); out.append(dict(found[i], group=g, owner=K.owner.get(g), p=[[round(float(c), 4) for c in V[k]] for k in f]))
json.dump(out, open(OUT, "w")); from collections import Counter
print(Counter((o["kind"], o["group"], o["owner"]) for o in out)); import look
print({o.get("colour"): look.SPEC.get(o.get("colour")) for o in out if "colour" in o})

import numpy as np
faces = [np.array([K.parts[k][0][j] for j in K.parts[k][1][i]], np.float32) for k, i in knobs]; print("faces of knobs", len(faces), faces[0].tolist())
with open(os.path.join(os.path.dirname(OUT), "take_knobs.bin"), "wb") as f: f.write(np.int32(len(faces)).tobytes()); f.write(np.array([len(q) for q in faces], np.int32).tobytes()); f.write(np.vstack(faces).astype(np.float32).tobytes())

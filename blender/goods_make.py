"""Builds every model of goods.py in up to three steps of detail and writes them, with their shared pictures, into one file for blender/goods.mjs.

    python blender/goods_make.py OUT_DIR            # goods.glb, goods.webp, goods_orm.webp; some minutes
    python blender/goods_make.py OUT_DIR kind ...   # makes only these again, the others come from OUT_DIR/made (the shared picture must be the same)
"""
import json
import math
import os
import pickle
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy  # noqa: F401  (brings mathutils)
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import goods as G
import goods_look as L
import vehicles as V
from vehicles import Model


def shade(M, floor=True, reach=0.30, rays=40):
    """Darkens the colours in corners and under seats: how much of its surroundings each point sees."""
    if all(p[0] == "clear" for p in M.parts): return M
    P = np.vstack([p[1] for p in M.parts if p[0] != "clear"]); at = np.cumsum([0] + [len(p[1]) for p in M.parts if p[0] != "clear"]); F = np.vstack([p[2] + a for p, a in zip([p for p in M.parts if p[0] != "clear"], at)]); size = np.ptp(P, axis=0).max(); reach = min(reach, size * 0.5)
    tree = BVHTree.FromPolygons(P.tolist(), F.tolist(), epsilon=0.0); i = np.arange(rays) + 0.5; r, a = np.sqrt(i / rays), i * 2.399963; ray = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], 1); low = P[:, 2].min(); memo = {}
    for p in M.parts:
        if p[0] == "clear": continue
        out = np.empty(len(p[1]))
        for k, (q, n) in enumerate(zip(p[1], p[3])):
            key = (*np.round(q, 3), *np.round(n, 1))
            if key not in memo:
                t = np.cross(n, (0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0)); t /= max(np.linalg.norm(t), 1e-9); b = np.cross(n, t); D = ray[:, :1] * t + ray[:, 1:2] * b + ray[:, 2:] * n; o = Vector(q + n * 0.0012); seen = 0.0
                for d in D:
                    h = tree.ray_cast(o, Vector(d), reach)[3]; f = (q[2] + 0.001 - low) / -d[2] if floor and d[2] < -1e-3 else 9; h = min(9 if h is None else h, f); seen += min(1, h / reach) ** 0.7
                memo[key] = seen / rays
            out[k] = memo[key]
        s = np.clip(0.30 + 0.78 * out, 0, 1); warm = np.stack([s, s ** 1.06, s ** 1.12], 1); p[4][:, 2:5] *= warm
    return M


def lighter(M, target):
    few = Model(); few.parts = [list(p) for p in M.parts]; return V.slim(few, target, 3) if target and target < M.tris() else few


def merged(M):
    """One mesh per material."""
    out = {}
    for mat in ("goods", "clear"):
        ps = [p for p in M.parts if p[0] == mat and len(p[2])]
        if not ps: continue
        at = np.cumsum([0] + [len(p[1]) for p in ps]); P, F, N, C = np.vstack([p[1] for p in ps]), np.vstack([p[2] + a for p, a in zip(ps, at)]), np.vstack([p[3] for p in ps]), np.vstack([p[4] for p in ps]); a = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1); F = F[a > 1e-11]; u, q = np.unique(F, return_inverse=True); out[mat] = (P[u], q.reshape(-1, 3), V.unit(N[u]), C[u])
    return out


def write(path, nodes, pictures):
    """A plain glTF file: nodes = {name: {part name: {material: arrays}}}."""
    J = dict(asset=dict(version="2.0"), extensionsUsed=["EXT_texture_webp"], scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], accessors=[], bufferViews=[], buffers=[], images=[], textures=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], materials=[]); blob = bytearray()
    def view(data, target=None): blob.extend(b"\0" * (-len(blob) % 4)); J["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), **({"target": target} if target else {})}); blob.extend(data); return len(J["bufferViews"]) - 1
    def accessor(a, kind, comp, target, norm=False, bounds=False): J["accessors"].append({"bufferView": view(a.tobytes(), target), "componentType": comp, "count": len(a), "type": kind, **({"normalized": True} if norm else {}), **(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if bounds else {})}); return len(J["accessors"]) - 1
    for f in pictures: J["images"].append(dict(bufferView=view(open(f, "rb").read()), mimeType="image/webp", name=os.path.basename(f)[:-5])); J["textures"].append(dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=len(J["images"]) - 1))))
    pbr = dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=1), metallicFactor=1, roughnessFactor=1); J["materials"] = [dict(name="GOODS_parts", pbrMetallicRoughness=pbr), dict(name="GOODS_clear", pbrMetallicRoughness=pbr, alphaMode="BLEND")]
    for name, parts in nodes.items():
        kids = []
        for part, mats in parts.items():
            prims = []
            for mat, (P, F, N, C) in mats.items():
                turn = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype(np.float32); at = dict(POSITION=accessor(turn(P), "VEC3", 5126, 34962, bounds=True), NORMAL=accessor(turn(N), "VEC3", 5126, 34962), TEXCOORD_0=accessor((np.stack([C[:, 0], 1 - C[:, 1]], 1).clip(0, 1) * 65535).round().astype(np.uint16), "VEC2", 5123, 34962, True), COLOR_0=accessor((C[:, 2:6].clip(0, 1) * 65535).round().astype(np.uint16), "VEC4", 5123, 34962, True)); prims.append(dict(attributes=at, indices=accessor(F.ravel().astype(np.uint32), "SCALAR", 5125, 34963), material=0 if mat == "goods" else 1))
            J["meshes"].append(dict(name=part, primitives=prims)); J["nodes"].append(dict(name=part, mesh=len(J["meshes"]) - 1)); kids.append(len(J["nodes"]) - 1)
        J["nodes"].append(dict(name=name, children=kids)); J["scenes"][0]["nodes"].append(len(J["nodes"]) - 1)
    J["buffers"] = [dict(byteLength=len(blob))]; blob.extend(b"\0" * (-len(blob) % 4)); j = json.dumps(J, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4)
    with open(path, "wb") as f: f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(blob)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(blob), 0x004E4942) + blob)


def main():
    out, wanted = sys.argv[1], sys.argv[2:]; os.makedirs(out, exist_ok=True); a, b = L.sheet(); pics = [os.path.join(out, f) for f in ("goods.webp", "goods_orm.webp")]; a.save(pics[0], quality=84, method=6); b.resize((L.WIDE // 2, L.HIGH // 2), 4).save(pics[1], quality=74, method=6); nodes = {}; made = os.path.join(out, "made"); os.makedirs(made, exist_ok=True)
    for k, (make, near, far) in G.KINDS.items():
        f = os.path.join(made, k + ".pkl")
        if wanted and k not in wanted:
            if os.path.exists(f): nodes[k] = pickle.load(open(f, "rb"))
            continue
        M = lighter(shade(make()), 6000); full = M.tris(); parts = {}
        if near and near < full * 0.8: parts["part_" + k] = merged(lighter(M, near)); parts["close_" + k] = merged(M)
        else: parts["part_" + k] = merged(M)
        if far and lighter(M, far).tris() < near * 0.6: parts["far_" + k] = merged(lighter(M, far))
        nodes[k] = parts; pickle.dump(parts, open(f, "wb")); print(k, {p[:5]: sum(len(m[1]) for m in q.values()) for p, q in parts.items()}, flush=True)
    write(os.path.join(out, "goods.glb"), nodes, pics); print("goods.glb", os.path.getsize(os.path.join(out, "goods.glb")))


if __name__ == "__main__": main()

"""Shared modelling kit: a mesh accumulator in three.js space (x right, y up, z front) plus procedural PBR textures."""
import math
import os
import tempfile
from contextlib import contextmanager

import bpy
import mapbox_earcut as earcut
import numpy as np
from PIL import Image, ImageFilter
from shapely.geometry import MultiPolygon, Polygon

TEX = tempfile.mkdtemp(prefix="neu_tex_")


# ---------- textures ----------
def fbm(n, base, octaves, seed, aspect=1):
    """Tileable value noise in 0..1."""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        f = base * 2**o
        if f > n:
            break
        g = rng.random((f, max(1, f // aspect))).astype(np.float32)
        gy, gx = g.shape
        ys, xs = np.arange(n) * gy / n, np.arange(n) * gx / n
        y0, x0 = ys.astype(int), xs.astype(int)
        ty, tx = ys - y0, xs - x0
        ty, tx = (ty * ty * (3 - 2 * ty))[:, None], (tx * tx * (3 - 2 * tx))[None]
        y1, x1 = (y0 + 1) % gy, (x0 + 1) % gx
        a = g[y0][:, x0] * (1 - tx) + g[y0][:, x1] * tx
        b = g[y1][:, x0] * (1 - tx) + g[y1][:, x1] * tx
        out += amp * (a * (1 - ty) + b * ty)
        total += amp
        amp *= 0.55
    return out / total


def normal_map(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * strength
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def save(arr, name, quality=88):
    arr = np.clip(arr, 0, 1)
    if arr.ndim == 2:
        arr = np.dstack([arr] * 3)
    path = os.path.join(TEX, name + ".jpg")
    Image.fromarray((arr * 255).astype(np.uint8)).save(path, quality=quality)
    return path


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def lin(h):
    c = rgb(h)
    return tuple(float(v) for v in np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)) + (1.0,)


# ---------- materials ----------
def material(name, color="#ffffff", rough=0.8, metal=0.0, albedo=None, normal=None, nstrength=1.0, emit=None, estr=1.0, alpha=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if alpha is not None: b.inputs["Alpha"].default_value = alpha; m.surface_render_method = "BLENDED"
    c = lin(color)
    if albedo:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(albedo, check_existing=True)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1
        colour_in = [s for s in mix.inputs if s.type == "RGBA"]
        nt.links.new(t.outputs["Color"], colour_in[0])
        colour_in[1].default_value = c
        nt.links.new([s for s in mix.outputs if s.type == "RGBA"][0], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = c
    if normal:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(normal, check_existing=True)
        t.image.colorspace_settings.name = "Non-Color"
        n = nt.nodes.new("ShaderNodeNormalMap")
        n.inputs["Strength"].default_value = nstrength
        nt.links.new(t.outputs["Color"], n.inputs["Color"])
        nt.links.new(n.outputs["Normal"], b.inputs["Normal"])
    if emit:
        b.inputs["Emission Color"].default_value = lin(emit)
        if albedo: nt.links.new(next(q for q in nt.nodes if q.type == "TEX_IMAGE" and q.image.filepath == bpy.data.images.load(albedo, check_existing=True).filepath).outputs["Color"], b.inputs["Emission Color"])      # only what is bright in the picture glows
        b.inputs["Emission Strength"].default_value = estr
    return m


# ---------- geometry ----------
class Kit:
    """Collects faces per (group, material) and emits one mesh object for each."""

    def __init__(self):
        self.parts = {}
        self.tile = {}  # material -> metres per texture repeat
        self.group = "misc"

    @contextmanager
    def transform(self, fn):
        """Moves everything added inside the block, collision included."""
        before = {k: len(v[0]) for k, v in self.parts.items()}
        yield
        for k, v in self.parts.items():
            i = before.get(k, 0)
            v[0][i:] = [fn(*p) for p in v[0][i:]]

    def _p(self, mat):
        return self.parts.setdefault((self.group, mat), ([], [], [], []))

    def poly(self, mat, pts, n=None, uv=None, smooth=False):
        """Planar convex polygon. `n` is the outward hint used to fix winding."""
        pts = [tuple(map(float, p)) for p in pts]
        a, b, c = (np.array(pts[i]) for i in (0, 1, 2))
        nn = np.cross(b - a, c - a)
        if np.linalg.norm(nn) < 1e-9 and len(pts) > 3:
            nn = np.cross(c - a, np.array(pts[3]) - a)
        if n is not None and np.dot(nn, n) < 0:
            pts.reverse()
            nn = -nn
            if uv:
                uv = list(reversed(uv))
        if uv is None:
            uv = self.world_uv(mat, pts, nn)
        V, F, U, S = self._p(mat)
        i = len(V)
        V.extend(pts)
        F.append(tuple(range(i, i + len(pts))))
        U.extend(uv)
        S.append(smooth)

    def world_uv(self, mat, pts, n):
        t = self.tile.get(mat, 2.0)
        ax = int(np.argmax(np.abs(n)))
        if ax == 0:
            return [(p[2] / t, p[1] / t) for p in pts]
        if ax == 1:
            return [(p[0] / t, -p[2] / t) for p in pts]
        return [(p[0] / t, p[1] / t) for p in pts]

    def box(self, mat, x0, x1, y0, y1, z0, z1, skip="", top=None):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
        f = {
            "x": ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0)),
            "X": ([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], (1, 0, 0)),
            "y": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
            "Y": ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
            "z": ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)),
            "Z": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
        }
        for k, (p, n) in f.items():
            if k not in skip:
                self.poly(top if (k == "Y" and top) else mat, p, n)

    def cyl(self, mat, c, r, y0, y1, seg=20, r1=None, caps=True, topmat=None):
        r1 = r if r1 is None else r1
        x, z = c
        t = self.tile.get(mat, 2.0)
        for i in range(seg):
            a, b = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
            ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
            p = [(x + r * ca, y0, z + r * sa), (x + r * cb, y0, z + r * sb), (x + r1 * cb, y1, z + r1 * sb), (x + r1 * ca, y1, z + r1 * sa)]
            u = [(a * r / t, y0 / t), (b * r / t, y0 / t), (b * r / t, y1 / t), (a * r / t, y1 / t)]
            self.poly(mat, p, (ca + cb, 0, sa + sb), u, True)
        if caps:
            self.poly(topmat or mat, [(x + r1 * math.cos(2 * math.pi * i / seg), y1, z + r1 * math.sin(2 * math.pi * i / seg)) for i in range(seg)], (0, 1, 0))

    def tube(self, mat, a, b, r, seg=6):
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        d /= np.linalg.norm(d)
        s = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0))
        s /= np.linalg.norm(s)
        t = np.cross(d, s)
        ring = [s * math.cos(2 * math.pi * i / seg) + t * math.sin(2 * math.pi * i / seg) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            self.poly(mat, [a + ring[i] * r, a + ring[j] * r, b + ring[j] * r, b + ring[i] * r], ring[i] + ring[j], smooth=True)

    def flat(self, mat, shape, y, up=1):
        """Triangulated horizontal area from a shapely shape in (x, z). `y` may be a function."""
        fy = y if callable(y) else (lambda x, z: y)
        if shape.is_empty:
            return
        for g in getattr(shape, "geoms", [shape]):
            if not isinstance(g, Polygon) or g.area < 1e-4:
                continue
            rings = [list(g.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in g.interiors]
            v = np.array([p[:2] for r in rings for p in r], np.float64)
            idx = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32))
            for i in range(0, len(idx), 3):
                t = [v[k] for k in idx[i : i + 3]]
                if abs(np.cross(np.append(t[1] - t[0], 0), np.append(t[2] - t[0], 0))[2]) < 1e-6:
                    continue
                self.poly(mat, [(p[0], fy(p[0], p[1]), p[1]) for p in t], (0, up, 0))

    def prism(self, mat, shape, y0, y1, bottom=False, topmat=None):
        for g in getattr(shape, "geoms", [shape]):
            if not isinstance(g, Polygon) or g.is_empty:
                continue
            g = Polygon(g.exterior, g.interiors)
            for outer, ring in [(True, g.exterior)] + [(False, r) for r in g.interiors]:
                pts = list(ring.coords)
                sign = 1 if ring.is_ccw else -1
                t = self.tile.get(mat, 2.0)
                run = 0
                for (ax, az), (bx, bz) in zip(pts, pts[1:]):
                    L = math.hypot(bx - ax, bz - az)
                    if L < 1e-6:
                        continue
                    n = ((bz - az) * sign, 0, -(bx - ax) * sign)
                    if not outer:
                        n = (-n[0], 0, -n[2])
                    self.poly(mat, [(ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az)], n, [(run / t, y0 / t), ((run + L) / t, y0 / t), ((run + L) / t, y1 / t), (run / t, y1 / t)])
                    run += L
            self.flat(topmat or mat, g, y1)
            if bottom:
                self.flat(mat, g, y0, -1)

    def emit(self, mats, merge_dist=0.0):
        objs = []
        for (group, mat), (V, F, U, S) in self.parts.items():
            me = bpy.data.meshes.new(f"{group}_{mat}")
            me.from_pydata([(x, -z, y) for x, y, z in V], [], F)
            uvl = me.uv_layers.new(name="UVMap")
            uvl.data.foreach_set("uv", np.array(U, np.float32).ravel())
            me.polygons.foreach_set("use_smooth", S)
            if mat in mats:
                me.materials.append(mats[mat])
            me.validate()
            o = bpy.data.objects.new(f"{group}_{mat}", me)
            bpy.context.scene.collection.objects.link(o)
            if any(S):
                import bmesh
                bm = bmesh.new(); bm.from_mesh(me)
                bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if any(f.smooth for f in v.link_faces)], dist=1e-4)
                bm.to_mesh(me); bm.free()
            objs.append(o)
        return objs


class Face:
    """A vertical facade frame: u runs along the wall, v is height, d is distance outward."""

    def __init__(self, kit, origin, facing):
        self.k, self.o = kit, origin
        self.n = {"Z": (0, 1), "z": (0, -1), "X": (1, 0), "x": (-1, 0)}[facing]
        self.u = {"Z": (1, 0), "z": (-1, 0), "X": (0, -1), "x": (0, 1)}[facing]

    def p(self, u, v, d=0.0):
        return (self.o[0] + u * self.u[0] + d * self.n[0], self.o[1] + v, self.o[2] + u * self.u[1] + d * self.n[1])

    def box(self, mat, u0, u1, v0, v1, d0, d1, skip="", top=None):
        a, b = self.p(u0, v0, d0), self.p(u1, v1, d1)
        self.k.box(mat, a[0], b[0], a[1], b[1], a[2], b[2], skip, top)

    def quad(self, mat, u0, u1, v0, v1, d=0.0, uv=None):
        self.k.poly(mat, [self.p(u0, v0, d), self.p(u1, v0, d), self.p(u1, v1, d), self.p(u0, v1, d)], (self.n[0], 0, self.n[1]), uv)

    def poly(self, mat, pts, d=0.0, uv=None):
        self.k.poly(mat, [self.p(u, v, d) for u, v in pts], (self.n[0], 0, self.n[1]), uv)

    def extrude(self, mat, pts, d0, d1):
        """Convex silhouette in (u, v) extruded along d."""
        self.poly(mat, pts, d1)
        cu, cv = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        for (a, b), (c, e) in zip(pts, pts[1:] + pts[:1]):
            mu, mv = (a + c) / 2 - cu, (b + e) / 2 - cv
            nu, nv = (e - b), -(c - a)
            if nu * mu + nv * mv < 0:
                nu, nv = -nu, -nv
            self.k.poly(mat, [self.p(a, b, d0), self.p(c, e, d0), self.p(c, e, d1), self.p(a, b, d1)], (nu * self.u[0], nv, nu * self.u[1]))

    def profile(self, mat, pts, u0, u1):
        """Convex silhouette in (d, v) extruded along u (brackets, sloped sills)."""
        cd, cv = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        for u, s in ((u0, -1), (u1, 1)):
            self.k.poly(mat, [self.p(u, v, d) for d, v in pts], (s * self.u[0], 0, s * self.u[1]))
        for (a, b), (c, e) in zip(pts, pts[1:] + pts[:1]):
            nd, nv = (e - b), -(c - a)
            if nd * ((a + c) / 2 - cd) + nv * ((b + e) / 2 - cv) < 0:
                nd, nv = -nd, -nv
            self.k.poly(mat, [self.p(u0, b, a), self.p(u1, b, a), self.p(u1, e, c), self.p(u0, e, c)], (nd * self.n[0], nv, nd * self.n[1]))

"""New Era University walkthrough - procedural student characters.

One deterministic script: python character.py [f|m|all]  -> public/models/student_{f,m}.glb
Everything (surface sculpt, clothing, hair, textures, rig, weights, clips) is generated here.

Method: skin and garments are signed-distance fields sculpted with smooth unions and falloff
brushes, polygonised with surface nets, decimated, then snapped back to the field so that the
exported normals are the analytic normals of the high-resolution sculpt.  Thin crisp parts
(collars, plackets, straps, hair locks) are lofted strips.  Animation is authored as foot
trajectories + body curves, solved with analytic IK and baked to FK.
"""
import sys, os, math, time
import numpy as np
import bpy
from mathutils import Matrix, Quaternion, Vector

# ----------------------------------------------------------------------------------------------
# Garment and body colours (sRGB hex).  Approximated from public photos: edit here to restyle.
# ----------------------------------------------------------------------------------------------
COLOR_BLOUSE = "#f4f4f1"        # female blouse
COLOR_POLO = "#f4f4f1"          # male polo
COLOR_NAVY = "#2b3a55"          # sailor collar, sleeve bands, neck tie, skirt, hair tie
COLOR_STRIPE = "#f4f4f1"        # collar / band stripe
COLOR_SKIRT = "#2b3a55"
COLOR_TROUSERS = "#2a3140"      # male trousers: dark navy / charcoal
COLOR_BELT = "#17161a"
COLOR_BUCKLE = "#b9bcc0"
COLOR_SOCKS = "#efefec"
COLOR_SHOES = "#17161a"
COLOR_SOLE = "#262423"
COLOR_LANYARD = "#a9b84a"
COLOR_CARD = "#fafaf7"
COLOR_CARD_GREEN = "#2f7d57"
COLOR_BACKPACK_F = "#33415f"    # muted navy
COLOR_BACKPACK_M = "#44484f"    # charcoal
COLOR_BACKPACK_TRIM = "#1f232b"
COLOR_BUTTON = "#e4e4de"
COLOR_SKIN_F = "#c98f6b"
COLOR_SKIN_M = "#b97f5b"
COLOR_HAIR_F = "#1f1715"
COLOR_HAIR_M = "#1a1514"

HEIGHT = {"f": 1.62, "m": 1.73}
SPEED_WALK, SPEED_RUN = 1.4, 4.0
FPS = 30
SEED = 7

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
V = lambda *a: np.array(a, dtype=np.float64)


# ==============================================================================================
# 1. Signed distance toolkit
# ==============================================================================================
def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def ell(p, c, r):
    q = p - np.asarray(c)
    r = np.asarray(r, dtype=np.float64)
    k0 = np.sqrt(((q / r) ** 2).sum(-1))
    k1 = np.sqrt(((q / (r * r)) ** 2).sum(-1)) + 1e-9
    return k0 * (k0 - 1) / k1


def sph(p, c, r):
    return np.sqrt(((p - np.asarray(c)) ** 2).sum(-1)) - r


def cap(p, a, b, ra, rb=None):
    """Capsule with linearly varying radius."""
    rb = ra if rb is None else rb
    a = np.asarray(a, float); b = np.asarray(b, float)
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.sqrt(((p - a - t[..., None] * ab) ** 2).sum(-1)) - (ra + (rb - ra) * t)


def box(p, c, h, r):
    q = np.abs(p - np.asarray(c)) - (np.asarray(h) - r)
    return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0) - r


def gauss(p, c, s):
    s = np.broadcast_to(np.asarray(s, float), (3,))
    return np.exp(-(((p - np.asarray(c)) / s) ** 2).sum(-1))


def mirror(p):
    q = p.copy(); q[..., 0] = np.abs(q[..., 0]); return q


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    if axis == 'x': return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == 'y': return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def axis_rot(ax, ang):
    ax = np.asarray(ax, float); ax = ax / (np.linalg.norm(ax) + 1e-12)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def grad(f, p, e):
    g = np.empty_like(p)
    for i in range(3):
        d = np.zeros(3); d[i] = e
        g[:, i] = (f(p + d) - f(p - d)) / (2 * e)
    return g


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def project(f, p, e, it=4, clampd=None):
    for _ in range(it):
        g = grad(f, p, e)
        d = f(p)
        s = d[:, None] * g / np.maximum((g * g).sum(-1, keepdims=True), 0.05)
        if clampd: s = np.clip(s, -clampd, clampd)
        p = p - s
    return p


def polygonise(f, lo, hi, h, slack=1.9):
    """Surface nets with a coarse culling pass.  Returns verts, quads."""
    B = 6
    lo = np.asarray(lo, float); hi = np.asarray(hi, float)
    nb = np.ceil((hi - lo) / (h * B)).astype(int)
    n = nb * B + 1
    ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]
    cc = np.stack(np.meshgrid(*[lo[i] + h * B * (np.arange(nb[i]) + .5) for i in range(3)], indexing='ij'), -1)
    fc = f(cc.reshape(-1, 3)).reshape(nb)
    rad = h * B * 0.87 * slack
    F = np.repeat(np.repeat(np.repeat(np.where(fc < 0, -1., 1.), B, 0), B, 1), B, 2)
    F = np.pad(F, ((0, 1),) * 3, mode='edge').astype(np.float64)
    act = np.abs(fc) < rad
    m = np.repeat(np.repeat(np.repeat(act, B, 0), B, 1), B, 2)
    mm = np.zeros(n, bool)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                mm[dx:n[0] - 1 + dx, dy:n[1] - 1 + dy, dz:n[2] - 1 + dz] |= m
    I = np.argwhere(mm)
    out = np.empty(len(I))
    for s in range(0, len(I), 400000):
        J = I[s:s + 400000]
        out[s:s + 400000] = f(np.stack([ax[0][J[:, 0]], ax[1][J[:, 1]], ax[2][J[:, 2]]], -1))
    F[mm] = out
    S = F < 0
    c = np.zeros(n - 1, int)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                c += S[dx:n[0] - 1 + dx, dy:n[1] - 1 + dy, dz:n[2] - 1 + dz]
    cells = np.argwhere((c > 0) & (c < 8))
    idx = -np.ones(n - 1, int); idx[tuple(cells.T)] = np.arange(len(cells))
    acc = np.zeros((len(cells), 3)); cnt = np.zeros(len(cells))
    for a in range(3):
        o = [(0, 0), (0, 1), (1, 0), (1, 1)]
        for u, w in o:
            st = np.zeros(3, int); st[(a + 1) % 3] = u; st[(a + 2) % 3] = w
            en = st.copy(); en[a] = 1
            fa = F[tuple((cells + st).T)]; fb = F[tuple((cells + en).T)]
            x = (fa < 0) != (fb < 0)
            t = np.where(x, fa / np.where(x, fa - fb, 1), 0)
            pt = st + t[:, None] * (en - st)
            acc[x] += pt[x]; cnt[x] += 1
    verts = lo + h * (cells + acc / cnt[:, None])
    quads = []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        sl = [slice(None)] * 3; sl[a] = slice(0, n[a] - 1)
        sh = [slice(None)] * 3; sh[a] = slice(1, n[a])
        A, Bb = S[tuple(sl)], S[tuple(sh)]
        e = np.argwhere(A != Bb)
        e = e[(e[:, b] > 0) & (e[:, d] > 0) & (e[:, b] < n[b] - 1) & (e[:, d] < n[d] - 1)]
        inside = A[tuple(e.T)]
        q = []
        for u, w in ((1, 1), (0, 1), (0, 0), (1, 0)):
            k = e.copy(); k[:, b] -= u; k[:, d] -= w
            q.append(idx[tuple(k.T)])
        q = np.stack(q, -1)
        q[~inside] = q[~inside][:, ::-1]
        quads.append(q)
    return verts, np.concatenate(quads)


def to_mesh(name, v, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(x) for x in v], [], [tuple(int(i) for i in f) for f in faces])
    me.validate(); me.update()
    return me


def decimate(v, faces, target, density=None):
    """Quadric collapse to a triangle target; density in 0..1 protects detail."""
    me = to_mesh("tmp", v, faces)
    ob = bpy.data.objects.new("tmp", me); bpy.context.scene.collection.objects.link(ob)
    tris = sum(len(p) - 2 for p in faces)
    md = ob.modifiers.new("d", 'DECIMATE'); md.ratio = min(1, target / tris)
    md.use_collapse_triangulate = True
    if density is not None:
        vg = ob.vertex_groups.new(name="w")
        q = np.round(np.clip(density, 0, 1) * 20) / 20
        for lv in np.unique(q):
            vg.add(np.where(q == lv)[0].tolist(), float(lv), 'REPLACE')
        md.vertex_group = "w"; md.vertex_group_factor = 1.0; md.invert_vertex_group = True
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    nv = np.empty(len(ev.vertices) * 3); ev.vertices.foreach_get("co", nv)
    ev.calc_loop_triangles()
    nt = np.empty(len(ev.loop_triangles) * 3, int); ev.loop_triangles.foreach_get("vertices", nt)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return nv.reshape(-1, 3), nt.reshape(-1, 3)


class Part:
    """Geometry chunk: verts, tris, normals, uv, linear vertex colour, material and weights."""
    def __init__(s, v, t, n=None, mat="SKIN", uv=None, col=None, name=""):
        s.v = np.asarray(v, float); s.t = np.asarray(t, int); s.mat = mat; s.name = name
        s.n = vnormals(s.v, s.t) if n is None else n
        s.uv = np.zeros((len(s.v), 2)) if uv is None else uv
        s.col = np.ones((len(s.v), 3)) if col is None else col
        s.w = {}

    def xf(s, M, t=(0, 0, 0)):
        s.v = s.v @ M.T + np.asarray(t); s.n = unit(s.n @ np.linalg.inv(M))
        if np.linalg.det(M) < 0: s.t = s.t[:, ::-1]
        return s

    def copy(s):
        q = Part(s.v.copy(), s.t.copy(), s.n.copy(), s.mat, s.uv.copy(), s.col.copy(), s.name)
        q.w = {k: x.copy() for k, x in s.w.items()}; return q

    def mirrored(s):
        q = s.copy().xf(np.diag([-1., 1, 1]))
        q.w = {(k[:-2] + ("_R" if k.endswith("_L") else "_L") if k[-2:] in ("_L", "_R") else k): x for k, x in s.w.items()}
        return q


def vnormals(v, t):
    n = np.zeros_like(v)
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    for i in range(3): np.add.at(n, t[:, i], fn)
    return unit(n)


def sdf_part(f, lo, hi, h, target, density=None, mat="SKIN", name="", clip=None, snap=True):
    v, q = polygonise(f, lo, hi, h)
    if clip is not None:               # drop faces that can never be seen
        k = clip(v[q].mean(1)); q = q[k]
        u, inv = np.unique(q, return_inverse=True); v = v[u]; q = inv.reshape(q.shape)
    v = project(f, v, h * .5, 2, h)
    d = density(v) if density is not None else None
    v, t = decimate(v, q, target, d)
    if snap: v = project(f, v, h * .4, 2, h * .5)
    n = unit(grad(f, v, h * .6))
    return Part(v, t, n, mat, name=name)


def sdf_ao(f, p, n, scale, k=0.75):
    """Cheap occlusion straight from the field: how far it falls short of open space."""
    o = np.zeros(len(p))
    for i, w in ((1, .35), (2, .3), (3.5, .2), (5, .15)):
        d = scale * i
        o += w * np.clip((d - f(p + n * d)) / d, 0, 1)
    return 1 - k * o


def srgb(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]) if isinstance(h, str) else np.asarray(h, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def vnoise(p, seed=0):
    """Smooth value noise in 0..1."""
    i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[..., 0] + dx) * 374761393 + (i[..., 1] + dy) * 668265263 + (i[..., 2] + dz) * 2147483647 + seed * 1274126177
                h = (h ^ (h >> 13)) * 1274126177 & 0x7fffffff
                h = (h ^ (h >> 16)) & 0xffff
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * h / 65535.
    return out


# ==============================================================================================
# 2. Head sculpt (local units: centimetres, eye line z=0, face looks along -Y)
# ==============================================================================================
class Head:
    def __init__(s, sex):
        s.sex = sex; F = s.F = sex == "f"
        s.E = V(3.22 if F else 3.25, -6.16 if F else -6.22, 0.0); s.R = 1.58 if F else 1.42     # eyeball
        s.hw = 2.15 if F else 2.5                                # mouth half width
        s.ew = 1.74 if F else 1.64                                # eye opening half width
        s.zm0 = -6.25 if F else -6.8
        s.chin = -10.0 if F else -11.3

    # --- eyelid aperture --------------------------------------------------------------------
    def lids(s, x):
        """Upper / lower lid margin heights for |x|."""
        u = np.clip((x - s.E[0] + .02) / s.ew, -1, 1)
        up, lo, tilt = (.50, .64, .13) if s.F else (.41, .49, .08)
        skew = u + .16 * (1 - u * u)
        a = np.sqrt(np.clip(1 - np.abs(skew) ** 2.3, 0, 1)); b = np.sqrt(np.clip(1 - np.abs(u - .12 * (1 - u * u)) ** 2.2, 0, 1))
        base = tilt * u - .02
        return base + up * a, base - lo * b, u

    def aperture(s, p):
        zu, zl, u = s.lids(p[..., 0])
        d = np.maximum(p[..., 2] - zu, zl - p[..., 2]) * .8
        d = np.maximum(d, (np.abs(p[..., 0] - s.E[0] + .02) - s.ew) * .8)
        return np.maximum(d, p[..., 1] - (s.E[1] + .1))

    # --- lips -------------------------------------------------------------------------------
    def lip(s, x, z):
        """Returns relief height, lip mask (1 inside), signed offset from the mouth line."""
        a = np.abs(x) / s.hw; F = s.F
        zm = s.zm0 + (.56 if s.F else .50) * a ** 2.2 - .05 * np.exp(-(x / .35) ** 2)
        c = np.clip(1 - a ** 2, 0, 1)
        T = (.66 if F else .55) * c ** .75 * (1 - .20 * np.exp(-(x / .38) ** 2)) + 1e-3
        L = (.92 if F else .80) * c ** .62 + 1e-3
        t = (z - zm) / np.where(z > zm, T, L)
        up = z > zm; at = np.abs(t)
        env = c ** .5
        prof = np.where(at < 1, np.sin(np.pi * np.clip(at, 0, 1) ** .62) ** .75, 0)
        h = env * prof * np.where(up, .30, .40 if F else .36)
        h += -.22 * np.exp(-((z - zm) / .085) ** 2) * smoothstep(1.12, .9, a)
        mask = smoothstep(1.06, .92, at) * smoothstep(1.0, .93, a)
        return h, mask, z - zm

    def skin(s, P):
        p = mirror(P); x, y, z = p[..., 0], p[..., 1], p[..., 2]; F = s.F
        # large forms
        d = ell(p, (0, 1.0, 3.0), (7.25, 8.9, 8.4) if F else (7.4, 9.1, 8.6))
        d = smin(d, ell(p, (0, -2.5, -2.9), (5.95, 6.2, 6.7) if F else (6.2, 6.4, 7.4)), 1.6)
        d = smin(d, cap(p, (3.75, -.6, -6.3) if F else (4.3, -.6, -7.0), (.75, -6.1, -8.7) if F else (1.4, -6.4, -9.8), 1.4, 1.3), 2.4)
        d = smin(d, ell(p, (0, -6.95, s.chin + 1.35), (1.55, 1.45, 1.25) if F else (2.2, 1.6, 1.45)), 1.5)
        # neck
        nr = 4.35 if F else 5.5
        d = smin(d, cap(p, (0, 1.9, -5), (0, 3.3, -19), nr, nr + .25), 1.8)
        d = smin(d, cap(p, (4.9, 2.6, -5), (1.7, .6, -20.5), .9, .75), 2.2)
        d = smin(d, ell(p, (0, 2.4, -27.6) if F else (0, 2.2, -27.4), (12.4, 7.9, 10.6) if F else (13.2, 8.0, 11.0)), 2.6)
        # brushes
        B = lambda c, sg, a: a * gauss(p, c, sg)
        b = B((4.7, -6.0, -2.7), (1.9, 2.4, 1.3), .30)                       # cheekbone
        b += B((3.6, -7.2, -3.5), (1.7, 2.5, 1.4), .40 if F else .22)       # smiling cheek
        b += B((2.9, -8.6, 2.3), (2.3, 2.0, .75), .10 if F else .30)        # brow
        b -= B((3.2, -8.6, .1), (1.75, 2.2, 1.15), .55)                     # socket
        b -= B((1.55, -8.6, .5), (.7, 1.6, 1.0), .28)                       # inner corner
        b -= B((7.1, -4.5, 1.6), (1.3, 2.4, 2.0), .28)                      # temple
        b += B((0, -8.6, s.zm0 + .1), (2.2, 2.0, 1.6), .42)                       # muzzle
        b -= B((4.0, -6.4, -7.0), (1.4, 2.6, 1.5), .34 if F else .20)                     # beside mouth
        b -= B((0, -8.6, s.zm0 - 1.62), (1.9, 1.5, .50), .30)               # under lip
        b += B((0, -8, s.chin + 1.2), (1.4, 1.5, .9), .16)
        d = d - b
        tz = -3.2 if F else -3.65
        # nose: low soft bridge, rounded tip, fuller wings
        nb = cap(p, (0, -7.75, 1.0), (0, -8.85, tz + .7), .60 if F else .74, .70 if F else .84)
        d = smin(d, nb, 1.25)
        d = smin(d, ell(p, (0, -9.35, tz), (.88, .88, .74) if F else (1.08, 1.0, .88)), .55)
        d = smin(d, ell(p, (1.0 if F else 1.12, -8.5, tz - .36), (.60, .88, .56) if F else (.76, .98, .70)), .32)
        d = smin(d, cap(p, (0, -9.4, tz - .55), (0, -8.5, tz - 1.0), .26), .35)   # septum
        d = smax(d, -ell(p, (.58, -9.02, tz - .92), (.34, .56, .42)), .16)         # nostril
        d += .10 * np.exp(-((x - (1.76 if F else 1.95)) / .2) ** 2 - ((z - tz + .35) / .55) ** 2) * (y < -6)   # wing crease
        front = smoothstep(-5.5, -7, y)
        d += .10 * np.exp(-(x / .24) ** 2) * smoothstep(s.zm0 + .55, s.zm0 + .9, z) * smoothstep(tz - .9, tz - 1.35, z) * front
        # lips
        h, _, _ = s.lip(x, z)
        d -= h * front
        d += .16 * np.exp(-((x - s.hw - .08) / .22) ** 2 - ((z - s.zm0 - .58) / .27) ** 2) * front
        # eyelids
        lid = sph(p, s.E, s.R + .24)
        d = smin(d, lid, .55)
        zu, zl, u = s.lids(x)
        fe = np.exp(-np.clip(np.abs(u) - .75, 0, 9) ** 2 * 14) * smoothstep(-6.4, -7.0, y)
        cr = zu + (.36 if F else .30) + .04 * u
        d += .13 * np.exp(-((z - cr) / .10) ** 2) * fe                       # upper crease
        d -= .06 * np.exp(-((z - cr - .32) / .22) ** 2) * fe
        d -= .05 * np.exp(-((z - zl + .28) / .16) ** 2) * fe                 # lower pad
        d = smax(d, -s.aperture(p), .09)
        # ears
        return smin(d, s.ear(p), .35)

    def ear(s, p):
        c = V(7.05, 1.2, -.9)
        q = (p - c) @ (rot('z', -24) @ rot('x', 10)) * 1.12          # tilt back, flare out
        zz = q[..., 2]; yy = q[..., 1] - .10 * np.abs(zz)
        rad = np.sqrt((yy / (1.72 - .16 * (zz < 0) * np.abs(zz))) ** 2 + (zz / 3.05) ** 2)
        sheet = np.maximum(np.abs(q[..., 0] - .25 * rad ** 2) - .20, (rad - 1) * 1.55)
        rim = np.sqrt(((rad - .93) * 1.7) ** 2 + (q[..., 0] - .36) ** 2) - .25 * smoothstep(-2.6, -1.2, zz) - .02
        rad2 = np.sqrt((yy / 1.02) ** 2 + ((zz - .1) / 1.95) ** 2)
        anti = np.sqrt(((rad2 - .95) * 1.1) ** 2 + (q[..., 0] - .22) ** 2) - .20
        anti = np.maximum(anti, -(yy + .55))
        lobe = ell(q, (.18, -.25, -2.35), (.32, .85, .75))
        trag = ell(q, (.28, -1.15, -.35), (.32, .42, .55))
        d = smin(sheet, rim, .18); d = smin(d, anti, .22); d = smin(d, lobe, .3); d = smin(d, trag, .25)
        d = smax(d, -ell(q, (.58, -.35, -.45), (.46, .70, 1.0)), .2)
        return np.maximum(d, -(p[..., 0] - 5.6))


    # --- texture ----------------------------------------------------------------------------
    TEX = 1024
    ZLO, ZHI = -30.0, 12.2

    def uv(s, p):
        th = np.arctan2(p[:, 0], -(p[:, 1] - 0.0)) / np.pi             # 0 at front
        u = .5 + .5 * np.sign(th) * np.abs(th) ** .72                  # denser on the face
        v = (p[:, 2] - s.ZLO) / (s.ZHI - s.ZLO)
        return np.stack([u, v], -1)

    def texture(s, skin_hex, hair_hex):
        N = s.TEX
        uu, vv = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N)
        a = (uu - .5) * 2; th = np.sign(a) * np.abs(a) ** (1 / .72) * np.pi
        z = s.ZLO + vv * (s.ZHI - s.ZLO)
        # approximate surface point from a few inward marching steps on the un-eared head
        dirv = np.stack([np.sin(th), -np.cos(th), 0 * th], -1)
        r = np.full(th.shape, 12.5)
        P = np.stack([dirv[..., 0] * r, dirv[..., 1] * r, z], -1).reshape(-1, 3)
        dr = dirv.reshape(-1, 3); rr = r.ravel()
        for _ in range(14):
            q = np.stack([dr[:, 0] * rr, dr[:, 1] * rr, z.ravel()], -1)
            rr = np.clip(rr - .85 * s._fast(q), 1, 13)
        p = np.stack([dr[:, 0] * rr, dr[:, 1] * rr, z.ravel()], -1)
        x, y, zz = p[:, 0], p[:, 1], p[:, 2]; ax = np.abs(x); F = s.F
        base = srgb(skin_hex); col = np.tile(base, (len(p), 1))
        front = smoothstep(-3.5, -6.5, y)

        def tint(m, mult):
            nonlocal col
            col = col * (1 + m[:, None] * (np.asarray(mult) - 1))
        g = lambda cx, cz, sx, sz: np.exp(-((ax - cx) / sx) ** 2 - ((zz - cz) / sz) ** 2) * front
        n1 = vnoise(p * .55, 3); n2 = vnoise(p * 6., 5); n3 = vnoise(p * 17., 9)
        tint(n1, (1.05, 1.03, 1.0)); tint(n2 * .5 + n3 * .5, (.965, .95, .94))
        tint(g(4.2, -3.0, 1.9, 1.4), (1.05, .80, .76) if F else (1.02, .88, .84))     # blush
        tint(g(0, -3.4, 1.4, .9), (1.03, .86, .82))                                    # nose
        tint(g(3.2, .5, 2.1, 1.3), (.90, .82, .80))                                    # orbit
        tint(g(3.1, -1.7, 1.5, .45), (.95, .89, .88))
        tint(g(0, s.chin + 1, 2.0, 1.0), (1.02, .93, .91))
        tint(smoothstep(-9.5, -13, zz), (.93, .91, .90))
        if not F: tint(g(0, -8.3, 4.2, 2.6) * smoothstep(4.6, 2.5, ax) * .55, (.90, .90, .92))
        # lips
        _, m, off = s.lip(x, zz); m = m * front
        lc = srgb("#b5605a") if F else srgb("#a8665a")
        lc = lc * (1 - .10 * vnoise(np.stack([x * 9, zz * 1.2, 0 * x], -1), 11))[:, None]
        lc = lc * np.where(off > 0, .86, 1.0)[:, None]
        col = col * (1 - m[:, None] * .92) + lc * m[:, None] * .92
        dk = np.exp(-(off / .07) ** 2) * smoothstep(s.hw + .12, s.hw - .1, ax) * front
        col *= 1 - .62 * dk[:, None]
        # lash line and crease shade
        zu, zl, u = s.lids(ax); inn = (np.abs(u) < .999) * front
        m = np.exp(-(np.clip(np.abs(zz - zu - .02), 0, 9) / .07) ** 2) * inn
        col *= 1 - (.88 if F else .72) * m[:, None]
        m = np.exp(-((zz - zl) / .05) ** 2) * inn; col *= 1 - .35 * m[:, None]
        m = np.exp(-((zz - zu - .36) / .09) ** 2) * inn; col *= 1 - .28 * m[:, None]
        # brows: individual strokes along the arch
        col = s.brows(ax, zz, front, col, srgb(hair_hex))
        # hairline / scalp shading
        hl = s.hairline(p)
        col = col * (1 - hl[:, None]) + srgb(hair_hex) * 1.15 * hl[:, None]
        return to_srgb(col).reshape(N, N, 3)

    def _fast(s, p):
        """Head without ears/eyes, for the texture march."""
        q = mirror(p); F = s.F
        d = ell(q, (0, 1.0, 3.0), (7.25, 8.9, 8.4) if F else (7.4, 9.1, 8.6))
        d = smin(d, ell(q, (0, -2.5, -2.9), (5.95, 6.2, 6.7) if F else (6.2, 6.4, 7.4)), 1.6)
        d = smin(d, ell(q, (0, -6.95, s.chin + 1.35), (1.55, 1.45, 1.25) if F else (2.2, 1.6, 1.45)), 1.5)
        return smin(d, smin(cap(q, (0, 1.9, -5), (0, 3.3, -19), 4.9), ell(q, (0, 2.2, -28.5), (12.6, 8.2, 9.5)), 2.6), 1.8)

    def brow_curve(s, t):
        """t 0 (inner) .. 1 (outer) -> x, z, half thickness."""
        t = np.clip(t, 0, 1.1)
        if s.F:
            return 1.3 + 4.1 * t, 1.78 + .42 * np.sin(np.pi * np.clip(t, 0, 1) ** 1.25 * .82) - .12 * t, .25 * (1 - .66 * t ** 1.6) * smoothstep(-.06, .10, t)
        return 1.2 + 4.4 * t, 1.62 + .36 * np.sin(np.pi * np.clip(t, 0, 1) ** 1.3 * .78) - .10 * t, .33 * (1 - .66 * t ** 1.7) * smoothstep(-.06, .08, t)

    def brows(s, ax, z, front, col, hair):
        t = (ax - s.brow_curve(0)[0]) / (s.brow_curve(1)[0] - s.brow_curve(0)[0])
        _, zc, th = s.brow_curve(t)
        d = (z - zc) / np.maximum(th, 1e-3)
        body = smoothstep(1.35, .30, np.abs(d)) * (t > -.06) * (t < 1.02)
        ang = .9 - 1.0 * t                                              # stroke direction
        along = ax - (z - zc) * ang
        st = vnoise(np.stack([along * 15, (z - zc) * 2.2, 0 * z], -1), 21)
        m = body * (.50 + .5 * smoothstep(.30, .62, st)) * smoothstep(-.06, .16, t) ** .6
        m = np.clip(m * (.78 if s.F else .82), 0, 1)[:, None] * front[:, None]
        return col * (1 - m) + hair * 1.25 * m

    def hairline(s, p):
        """0 skin, 1 scalp under hair."""
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        jit = (vnoise(p * np.array([5, 5, 1.6]), 31) - .5)
        if s.F:
            zl = np.interp(y, [-4.4, -3.2, -2.6, -1.5, -1.2, 3.2, 3.7, 7], [5.6, 2.0, -.3, -.2, 2.3, 2.4, -4.5, -6.0])
            zl = np.where(y < -4.4, 6.7 - .035 * x ** 2, zl)
            return smoothstep(-.35, .55, z - zl + jit * .7)
        zl = np.interp(y, [-4.9, -4.3, -3.5, -3.1, -1.3, -1.0, 3.2, 3.8, 6, 8], [6.0, 3.4, 2.0, -1.5, -1.7, 2.4, 2.6, -2.8, -5.8, -6.2])
        zl = np.where(y < -4.9, 6.3 - .010 * x ** 2, zl)
        fade = np.where(y < -4.9, 1, .34 + .66 * smoothstep(-1.8, 4.2, z))
        stip = .75 + .5 * vnoise(p * 11, 17)
        return np.clip(smoothstep(-.3, .6, z - zl + jit * .5) * fade * stip, 0, .96)


def eye_part(H, side):
    """Eyeball with polar UV (iris centred at uv .5,.5), corneal bulge and slight convergence."""
    n, m = 12, 24; R = H.R
    vs, uv = [], []
    ang = np.concatenate([np.linspace(0, .66, 7), np.linspace(.85, 1.75, n - 7)])
    for i, a in enumerate(ang):
        for j in range(m):
            b = 2 * np.pi * j / m
            r = R * (1 + .035 * np.exp(-(a / .42) ** 4))
            vs.append((r * math.sin(a) * math.cos(b), -r * math.cos(a), r * math.sin(a) * math.sin(b)))
            rr = a / 1.75 * .5
            uv.append((.5 + rr * math.cos(b), .5 + rr * math.sin(b)))
    t = []
    for i in range(len(ang) - 1):
        for j in range(m):
            a, b, c, d = i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j
            if i: t.append((a, b, c))
            t.append((a, c, d))
    p = Part(vs, t, mat="EYES", uv=np.array(uv), name="eye")
    if p.n[m * 4][1] > 0: p.t = p.t[:, ::-1]; p.n = -p.n
    p.n = unit(p.v.copy())
    M = rot('z', -2.0 * side) @ rot('x', 2.6)
    p.xf(M, H.E * V(side, 1, 1))
    return p


def strip(rows, mat, closed=False, name="", col=None, uv=None):
    """Quad grid from an (n, m, 3) array of points."""
    n, m = rows.shape[:2]; t = []
    mm = m if closed else m - 1
    for i in range(n - 1):
        for j in range(mm):
            a, b, c, d = i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j
            t += [(a, b, c), (a, c, d)]
    return Part(rows.reshape(-1, 3), t, mat=mat, name=name, col=col, uv=uv)


def lashes(H):
    """Thick tapered upper lash line sitting on the lid margin; a wedge, not a card."""
    n = 20; u = np.linspace(-.93, 1.0, n); x = H.E[0] - .02 + H.ew * u
    zu, zl, _ = H.lids(x)
    L = (.07 + .20 * smoothstep(-.6, .9, u)) if H.F else (.05 + .08 * smoothstep(-.6, .9, u))
    rows = []
    R = H.R + .22
    for i in range(n):
        dx = x[i] - H.E[0]; z = zu[i]
        y = H.E[1] - math.sqrt(max(R * R - dx * dx - z * z, .15))
        root = V(x[i], y + .10, z - .02)
        o = unit(V(dx * .55, -1.0, .28))
        th = .042 if H.F else .026
        tip = root + o * (L[i] + .10) + V(.12 * u[i] * (u[i] > 0) * (1 if H.F else .3), 0, .10 * L[i] / .4 + .05)
        mid = root + o * (L[i] * .5 + .08)
        rows.append([root + V(0, 0, -th), mid + V(0, 0, -th * .5), tip, mid + V(0, 0, th), root + V(0, 0, th * 1.6)])
    p = strip(np.array(rows), "LASH", True, "lash")
    c = p.v.mean(0)
    if ((p.v - c) * p.n).sum() < 0: p.t = p.t[:, ::-1]; p.n = -p.n
    return p


def eye_texture(F):
    N = 512
    y, x = np.mgrid[0:N, 0:N]; x = (x + .5) / N - .5; y = (y + .5) / N - .5
    a = np.hypot(x, y) / .5 * 1.75; th = np.arctan2(y, x)
    ir = .63 if F else .61
    sc = np.ones((N, N, 3)) * srgb("#efe9e4")
    sc = sc * (1 - .28 * smoothstep(.75, 1.4, a))[..., None] * np.array([1, .975, .96])
    fib = vnoise(np.stack([np.cos(th) * 16, np.sin(th) * 16, a * 2.5], -1), 2)
    fib2 = vnoise(np.stack([np.cos(th) * 38, np.sin(th) * 38, a * 1.2], -1), 4)
    k = a / ir
    irc = srgb("#3f2618")[None, None] * (.55 + .9 * fib * .6 + .5 * fib2)[..., None]
    irc = irc * (1 + .9 * smoothstep(.45, .9, k) * smoothstep(.15, -.9, np.sin(th)))[..., None]      # lower glow
    irc = irc * (1 - .85 * smoothstep(.80, 1.0, k))[..., None]                                        # limbal ring
    irc = irc * (1 - .45 * smoothstep(-.1, .9, y / (np.abs(a) + 1e-6) * 3.5) * smoothstep(.2, 1, k))[..., None]
    pu = smoothstep(.46, .40, k)[..., None]; irc = irc * (1 - pu) + .004 * pu
    m = smoothstep(1.03, .95, k)[..., None]
    c = sc * (1 - m) + irc * m
    hl = smoothstep(.135, .105, np.hypot((x + .052) * 3.5, (y - .062) * 3.5))[..., None]
    c = c * (1 - hl) + 1.0 * hl
    hl = smoothstep(.07, .03, np.hypot((x - .06) * 3.5, (y + .066) * 3.5))[..., None] * .35
    return to_srgb(c * (1 - hl) + hl)


def head_parts(sex):
    H = Head(sex); F = sex == "f"

    def dens(v):
        d = .25 * smoothstep(2, -5, v[:, 1])
        d += .55 * gauss(mirror(v), (3.2, -8, 0), (2.4, 2.5, 1.6)) + .5 * gauss(v, (0, -9, -5), (3.2, 2.5, 3))
        d += .25 * gauss(mirror(v), (7.6, 1.5, -1), (1.5, 2.6, 3.6))
        return np.clip(d, 0.02, 1)
    p = sdf_part(H.skin, (-9.5, -11.5, -28), (9.5, 11.5, 12.2), .13, 10200, dens, "SKIN", "head",
                 clip=lambda c: (sph(mirror(c), H.E, H.R * .93) > 0) & (np.abs(c[:, 0]) < 9.2) & (c[:, 2] > -27.6) & (c[:, 1] < 10.8 + (c[:, 2] > -10) * 9) & ((c[:, 1] < 0) | (c[:, 2] > -20)))
    p.uv = H.uv(p.v)
    ao = sdf_ao(H.skin, p.v, p.n, .35, .55)
    p.col = np.repeat(ao[:, None], 3, 1) ** np.array([.8, 1.1, 1.2])
    # split the UV seam at the back of the head
    k = np.ptp(p.uv[p.t][:, :, 0], axis=1) > .5
    b = p.t[k]; low = p.uv[b][:, :, 0] < .5
    ids = np.unique(b[low]); mp = {i: len(p.v) + j for j, i in enumerate(ids)}
    p.v = np.r_[p.v, p.v[ids]]; p.n = np.r_[p.n, p.n[ids]]; p.col = np.r_[p.col, p.col[ids]]
    p.uv = np.r_[p.uv, p.uv[ids] + [1, 0]]
    p.t[k] = np.where(low, np.vectorize(lambda i: mp.get(i, i))(b), b)
    la = lashes(H)
    return H, [p, eye_part(H, 1), eye_part(H, -1), la, la.mirrored()]


# ==============================================================================================
# 3. Hair: overlapping lofted locks combed over the skull, plus a base volume for long hair
# ==============================================================================================
def catmull(P, n):
    P = np.asarray(P, float); k = len(P)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    s = np.linspace(0, k - 1 - 1e-9, n); i = s.astype(int); t = (s - i)[:, None]
    a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (-a + 3 * b - 3 * c + d) * t ** 3)


LOCK_U = np.array([-1, -.60, 0, .60, 1, 0]); LOCK_H = np.array([0, .74, 1, .74, 0, -.35])


def lock(P, N, width, thick, shade=1.0, mat="HAIR", vlen=.10, seed=0, twist=0.0):
    """Lens-section lock along points P with surface normals N."""
    P = np.asarray(P, float); n = len(P); s = np.linspace(0, 1, n)
    T = unit(np.gradient(P, axis=0)); N = unit(N - (N * T).sum(-1, keepdims=True) * T); Bn = np.cross(T, N)
    a = (np.asarray(twist) * np.ones(n))[:, None]
    N, Bn = N * np.cos(a) + Bn * np.sin(a), Bn * np.cos(a) - N * np.sin(a)
    tipw = np.sqrt(np.clip(1 - (np.clip(s - .80, 0, 1) / .205) ** 2, 0, 1)); width = width * tipw
    w = np.broadcast_to(width, n)[:, None, None]; h = np.broadcast_to(thick, n)[:, None, None]
    rows = P[:, None] + Bn[:, None] * LOCK_U[None, :, None] * w + N[:, None] * LOCK_H[None, :, None] * h
    m = len(LOCK_U)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    uo = (seed * .37) % 1
    uv = np.stack(np.broadcast_arrays(uo + (LOCK_U[None] * .5) * w[:, :, 0] * .16, -L[:, None] * .045), -1).reshape(-1, 2)
    edge = np.where(LOCK_H < .1, .62, np.where(LOCK_H < .9, .92, 1.0))
    col = np.repeat((shade * edge[None] * np.ones((n, 1))).reshape(-1, 1), 3, 1)
    p = strip(rows, mat, True, "hair", np.clip(col, 0, 1), uv)
    ctr = np.repeat(P + N * np.broadcast_to(thick, n)[:, None] * .2, m, 0)
    if ((p.v - ctr) * p.n).sum() < 0: p.t = p.t[:, ::-1]; p.n = -p.n
    return p


def hair_texture(hexc):
    N = 256; x = (np.arange(N) + .5) / N
    rng = np.random.default_rng(5); a = np.zeros(N)
    for f, amp in ((5, .5), (11, .6), (23, .8), (47, .8), (90, .5)):
        for _ in range(3):
            k = rng.integers(max(1, f - 3), f + 4); a += amp * np.sin(2 * np.pi * (k * x + rng.random()))
    a = (a - a.min()) / np.ptp(a)
    v = x[:, None]; wob = np.sin(2 * np.pi * v) * 1.6 + np.sin(4 * np.pi * v + 1) * .8
    A = np.stack([np.interp((np.arange(N) + w) % N, np.arange(N), a) for w in wob[:, 0]])
    A = A * (.86 + .14 * np.sin(2 * np.pi * (v + x[None] * 2)))
    c = srgb(hexc)[None, None] * (.45 + 1.5 * A[..., None] ** 1.5)
    c = c + srgb("#6b4a38") * .10 * (A[..., None] ** 4)
    return to_srgb(c)


def merge(parts, name=None):
    o = np.cumsum([0] + [len(p.v) for p in parts])
    q = Part(np.vstack([p.v for p in parts]), np.vstack([p.t + k for p, k in zip(parts, o)]), np.vstack([p.n for p in parts]),
             parts[0].mat, np.vstack([p.uv for p in parts]), np.vstack([p.col for p in parts]), name or parts[0].name)
    keys = {k for p in parts for k in p.w}
    for k in keys: q.w[k] = np.concatenate([p.w.get(k, np.zeros(len(p.v))) for p in parts])
    return q


def skull_field(H):
    F = H.F
    def f(p):
        q = mirror(p)
        d = ell(q, (0, 1.0, 3.0), (7.25, 8.9, 8.4) if F else (7.4, 9.1, 8.6))
        d = smin(d, ell(q, (0, -2.5, -2.9), (5.95, 6.2, 6.7) if F else (6.2, 6.4, 7.4)), 1.6)
        return smin(d, cap(q, (0, 1.9, -5), (0, 3.3, -19), 4.4 if F else 5.5), 1.8)
    return f


def lay(f, P, h):
    """Drape a path at height h over field f, returning points and normals."""
    P = np.asarray(P, float); h = np.broadcast_to(h, len(P))
    for _ in range(5):
        g = unit(grad(f, P, .05)); P = P - (f(P) - h)[:, None] * g
    return P, unit(grad(f, P, .05))


HAIR_END_F = -27.0
def curtain(H):
    """Base volume of the long hair: wraps the back of the skull, falls behind the shoulders."""
    sk = skull_field(H)
    def f(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        t = smoothstep(0, -13, z); lo = smoothstep(-12, -27, z)
        rx = 7.5 - .3 * t + .5 * lo - 2.6 * smoothstep(-22, -29, z); cy = 2.2 + 4.0 * t + 1.6 * lo; ry = 7.9 - 3.7 * t - 1.6 * lo
        th = np.arctan2(x, y - cy + 2)
        fl = .22 * np.sin(th * 13 + .8 * np.sin(z * .22)) + .16 * np.sin(th * 23 + 2 + .5 * np.sin(z * .3 + 1)) + .10 * np.sin(th * 41)
        q = np.sqrt((x / rx) ** 2 + ((y - cy) / ry) ** 2)
        d = (q - 1) * np.minimum(rx, ry) * .9 - fl * smoothstep(5, -4, z)
        d = smax(d, z - 6.6, 1.5)
        end = HAIR_END_F + .7 * np.sin(x * 1.7) + .5 * np.sin(x * 3.1 + 1) + .035 * x * x
        d = smax(d, (end - z) * .8, 1.0)
        # open towards the face and neck
        d = smax(d, -(y - (1.4 + 3.2 * smoothstep(-6, -12, z)) - 0 * x), .8)
        return smax(d, -(sk(p) - .15), .3)
    return f


def hair_f(H):
    rng = np.random.default_rng(SEED); sk = skull_field(H); out = []
    cf = curtain(H)
    base = sdf_part(cf, (-9.5, 0, -30), (9.5, 12, 7), .3, 1900, mat="HAIR", name="hairlong")
    th = np.arctan2(base.v[:, 0], base.v[:, 1] - 2)
    base.uv = np.stack([th * 1.1, base.v[:, 2] * .045], -1)
    base.col = np.repeat((sdf_ao(cf, base.v, base.n, .4, .8) * .8)[:, None], 3, 1)
    out.append(base)
    tie = V(0, 9.3, 5.2)
    # crown layer swept back to the half-up tie
    part = 1.3
    for i, a in enumerate(np.linspace(-1, 1, 25)):
        side = np.sign(a) or 1; b = abs(a)
        ang = a * 2.02                                                       # around the head from the front
        st = V(6.6 * math.sin(ang) + part * (1 - b) * .4, -7.6 * math.cos(ang) + .4, 7.4)
        mid = V(6.4 * math.sin(ang) * .86 + .6 * (1 - b), 1.6 - 3.6 * math.cos(ang), 9.5 - 6.8 * b ** 1.7)
        q = np.clip((b - .40) / .60, 0, 1); k = smoothstep(0, .25, q)          # sides start hidden under the framing hair
        st = st * (1 - k) + k * V(side * (5.2 + 1.6 * q), -4.7 + 1.5 * q, 8.6 - 6.0 * q)
        mid = mid * (1 - k) + k * V(side * (5.2 + 1.9 * q), 2.6 + .4 * q, 8.4 - 5.4 * q)
        en = tie + V(a * 1.5, 0, 1.0 * (1 - 2.6 * b ** 2))
        P = catmull([st, (st + mid) / 2 + V(0, 0, .8), mid, (mid + en) / 2 + V(a * .6, 1.2, .4), en], 11)
        s = np.linspace(0, 1, 11); jit = rng.random()
        P, N = lay(sk, P, -.75 + 1.05 * smoothstep(0, .30, s) + .55 * np.sin(np.pi * np.clip(s * .9 + .06, 0, 1)) + .12 * jit)
        out.append(lock(P, N, (1.55 - .95 * s ** 1.5) * (.45 + .55 * smoothstep(0, .3, s)), (.20 + .10 * jit) * smoothstep(-.15, .4, s), .80 + .20 * jit, seed=i))
    # hair below the tie falling over the base volume, two staggered layers
    for L in range(2):
        for i, a in enumerate(np.linspace(-1, 1, 15 - 2 * L)):
            ang = a * (1.32 if L == 0 else 1.2) + rng.normal() * .03
            zs = np.linspace(5.6 - 2.4 * abs(a) - L * .7, HAIR_END_F + 1.0 * abs(a) - rng.random() * 1.6 + (2.2 * rng.random() + 2) * L, 12)
            t = smoothstep(0, -13, zs); lo = smoothstep(-12, -27, zs)
            rx = 7.5 - .3 * t + .5 * lo - 1.2 * smoothstep(-20, -29, zs) - 1.1 * smoothstep(2, 6, zs); cy = 2.2 + 4.0 * t + 1.6 * lo; ry = 7.9 - 3.7 * t - 1.6 * lo
            wav = .06 * np.sin(zs * .25 + rng.random() * 6)
            aa = ang + wav
            P = np.stack([rx * np.sin(aa), cy + ry * np.cos(aa), zs], -1)
            N = np.stack([np.sin(aa) / rx, np.cos(aa) / ry, 0 * zs], -1)
            s = np.linspace(0, 1, 12)
            out.append(lock(P + unit(N) * (.12 + .10 * L), N, (1.0 + .25 * rng.random()) * smoothstep(0, .12, s) ** .5 * (1 - .55 * smoothstep(.80, 1.0, s) ** 1.5) + .05,
                            .42 * (1 - .7 * smoothstep(.8, 1, s)), .78 + .22 * rng.random(), seed=i + 40))
            out[-1].name = "hairlong"
    # half-up tail over the curtain
    for i in range(7):
        a = (i - 3) / 3; e = -5.5 - 2.5 * rng.random() + 1.5 * abs(a)
        P = catmull([tie + V(a * .4, .3, .3), tie + V(a * 1.0, 1.55, -.1), V(a * 1.9, 11.0 - .5 * abs(a), 1.8), V(a * 2.2, 10.95 - .5 * abs(a), -2.0), V(a * 1.7 + rng.normal() * .3, 10.5, e)], 11)
        s = np.linspace(0, 1, 11); N = np.tile(V(a * .5, 1, .25), (11, 1))
        out.append(lock(P, N, .50 + .35 * np.sin(np.pi * s ** .8), .34 * (1 - .75 * s ** 4), .84 + .16 * rng.random(), seed=i + 70))
    # side-swept fringe and face-framing strands
    root = V(1.0, -4.3, 10.2)
    def fr_path(a, drop, hgt, n=10):
        """Fringe strand for a in -1..1 across the forehead, swept slightly to one side."""
        b = abs(a); ex = 6.55 * a - .45 * (1 - b); ez = 2.75 - 1.9 * smoothstep(.62, 1, b) + drop; ey = -8.9 + .088 * ex * ex
        P = catmull([root + V(a * 2.6, .5 * b, -.5 * b), V(ex * .72 + .4, -7.2 + .5 * b, 8.7 - .6 * b), V(ex * .96 + .15, ey + .75, 6.2 - .5 * b), V(ex, ey + .1, ez)], n)
        s = np.linspace(0, 1, n); return lay(sk, P, hgt + .55 * np.sin(np.pi * s * .82))
    def sheet(fn, na, n, seed):
        """Thin soft-edged under-layer so the skin never shows between the locks."""
        aa = np.linspace(-1, 1, na); top, bot = [], []
        for i, a in enumerate(aa):
            P, N = fn(a, i); q = np.clip(np.linspace(0, 1, n), 0, 1)[:, None]
            top.append(P + N * (.05 + .05 * math.sin(i * 2.4)) * (1 - q ** 4)); bot.append(P - N * .10 * (1 - q ** 4))
        R = np.concatenate([np.array(top), np.array(bot)[::-1]]); U = np.stack(np.broadcast_arrays(np.r_[aa, aa[::-1]][:, None] * .62 + seed, -np.linspace(0, 1, n)[None] * .36), -1).reshape(-1, 2)
        p = strip(R, "HAIR", False, "hair", np.full((len(R) * n, 3), .82), U); o = np.concatenate([np.array(top) - np.array(bot), (np.array(bot) - np.array(top))[::-1]]).reshape(-1, 3)
        if (p.n * o).sum() < 0: p.t = p.t[:, ::-1]; p.n = -p.n
        return p
    out.append(sheet(lambda a, i: fr_path(a, .12 * math.sin(i * 2.1) + .10 * math.sin(i * 5.3), .16, 9), 27, 9, .1))
    for L in range(2):
        n = 14 - L
        for i in range(n):
            a = -1 + 2 * (i + .5 * L) / (n - 1.); a = min(a, 1); j = rng.random()
            P, N = fr_path(a, .35 * (j - .55), .20 + .13 * L + .06 * j)
            s = np.linspace(0, 1, 10)
            out.append(lock(P, N, (.86 + .30 * j) * (1 - .35 * smoothstep(.6, 1, s) ** 1.6), .15 * (1 - .8 * s ** 3), .84 + .16 * j, seed=i + 90 + 20 * L, twist=(j - .5) * .16))
    for side in (-1, 1):
        def side_path(c, e, h, n=13):
            """c 0 (front edge) .. 1 (in front of the ear)."""
            P = catmull([V(side * (3.9 + .3 * c), -4.6 + 2.2 * c, 8.6), V(side * 6.55, -5.0 + 2.6 * c, 4.6), V(side * 7.0, -4.75 + 2.5 * c, .2), V(side * 6.35, -4.5 + 2.3 * c, -4.2), V(side * (5.5 + .2 * c), -4.7 + 2.4 * c, e)], n)
            N = np.stack([np.full(n, side * 1.), np.full(n, -.55 + .5 * c), .55 * (1 - np.linspace(0, 1, n))], -1)
            for _ in range(2):
                g = unit(grad(H.skin, P, .1)); P = P + g * np.where(P[:, 1] < -1.8, np.clip(h - H.skin(P), 0, 1.2), 0)[:, None]
            return P, unit(N)
        out.append(sheet(lambda a, i: side_path((a + 1) / 2, -8.2 + .25 * math.sin(i * 2.2), .20), 8, 13, .4 + side * .1))
        for i in range(5):
            j = rng.random(); c = i / 4.
            P, N = side_path(c, -8.6 - 2.0 * math.sin(math.pi * (c * .8 + .1)) + .8 * (j - .5), .28 + .06 * j)
            s = np.linspace(0, 1, 13)
            out.append(lock(P, N, (.78 + .2 * j) * (1 - .45 * smoothstep(.55, 1, s) ** 1.4), .11 * (1 - .7 * s ** 3), .82 + .18 * j, seed=i + 120 + side, twist=(j - .5) * .3))
    # ribbon tie
    th = np.linspace(0, 2 * np.pi, 15)[:-1]
    ring = []
    for a in np.linspace(0, 2 * np.pi, 9)[:-1]:
        r = 1.35 + .28 * math.cos(a); ring.append(np.stack([r * 1.15 * np.cos(th), 0 * th + .55 * math.sin(a), r * .8 * np.sin(th)], -1))
    rib = strip(np.array(ring + ring[:1]).transpose(1, 0, 2)[list(range(14)) + [0]], "NAVY", False, "tie"); rib.v = rib.v @ rot('x', -20).T + tie + V(0, .75, .1)
    rib.n = vnormals(rib.v, rib.t)
    return out, rib


def hair_m(H):
    rng = np.random.default_rng(SEED + 1); sk = skull_field(H); out = []
    # textured top: rows of short locks from crown to fringe, back rows first
    rows = 11
    for r in range(rows):
        f = r / (rows - 1); y0 = 6.6 - 12.2 * f
        wid = 6.3 * math.sqrt(max(.05, 1 - ((y0 - .6) / 9.4) ** 2)); n = int(7 + 5 * wid / 6.3)
        for i in range(n):
            a = -1 + 2 * (i + .5 * (r % 2)) / (n - .5); x0 = a * wid + rng.normal() * .18
            j, k = rng.random(2)
            L = 3.7 + 1.3 * j + (.6 if f > .85 else 0)
            z0 = 11 - .10 * x0 ** 2 - .05 * (y0 - 1) ** 2
            dx = .30 * a + .38 + rng.normal() * .22                               # comb forward and to his left
            back = f < .16
            dy = -1.0 if not back else (.3 + .4 * (1 - f / .16))
            s = np.linspace(0, 1, 7)
            P = np.stack([x0 + dx * L * s, y0 + dy * L * s + rng.normal() * .1, z0 - .35 * s * L * f - (.5 * s * L if back else 0)], -1)
            top = .55 + 1.0 * smoothstep(1.0, .3, abs(a)) + (.50 * f)
            P, N = lay(sk, P, .15 + top * (.28 + .72 * np.sin(np.pi * np.clip(.12 + s * .80, 0, 1))) * (.75 + .45 * k))
            if f > .85: P[:, 2] += .5 * np.sin(np.pi * s) ; 
            out.append(lock(P, N, (.72 + .22 * j) * (1 - .72 * smoothstep(.45, 1, s)), .30 * (1 - .75 * s ** 2.5), .72 + .28 * k, seed=i + r * 7, twist=rng.normal() * .16))
    # base cap under the top, fading into the painted sides
    def cap_f(p):
        z = p[..., 2]; y = p[..., 1]
        th = 1.0 * smoothstep(3.0, 7.0, z + .10 * (y - 1)) - .22
        fl = smoothstep(-3.6, -5.2, y)                               # follow the front hairline
        th = th * (1 - fl) + fl * (.95 * smoothstep(6.9, 8.6, z) - .25)
        d = sk(p) - th
        return smax(d, (2.6 - .10 * (y - 1) - z) * .8, .3)
    b = sdf_part(cap_f, (-9, -10, 1.5), (9, 12, 13), .35, 1100, mat="HAIR", name="hair")
    b.uv = b.v[:, :2] * .12; b.col[:] = .8
    out.append(b)
    return out, None


def compact(p):
    u, inv = np.unique(p.t, return_inverse=True)
    q = Part(p.v[u], inv.reshape(p.t.shape), p.n[u], p.mat, p.uv[u], p.col[u], p.name); q.w = {k: x[u] for k, x in p.w.items()}
    return q


# ==============================================================================================
# 4. Skeleton proportions (metres, Blender space: +X = character's left, -Y = forward)
# ==============================================================================================
class Dims:
    def __init__(s, sex):
        F = s.F = sex == "f"; s.sex = sex
        s.k = .0103                                            # head cm -> m
        s.eye_z = 1.4905 if F else 1.594
        s.head_o = V(0, -.012, s.eye_z)
        s.ankle = V(.082, .012, .078) if F else V(.095, .014, .086)
        s.knee = V(.084, -.006, .452) if F else V(.097, -.006, .488)
        s.hip = V(.086, .004, .860) if F else V(.095, .004, .922)
        s.ball_y, s.toe_y, s.heel_y = (-.105, -.172, .060) if F else (-.122, -.198, .070)
        s.pelvis_z = .915 if F else .975
        s.spine_z, s.chest_z = (1.03, 1.17) if F else (1.10, 1.25)
        s.neck = V(0, .016, 1.365) if F else V(0, .018, 1.455)
        s.headj = V(0, .008, 1.435) if F else V(0, .010, 1.530)
        s.sh = V(.146, .010, 1.290) if F else V(.180, .010, 1.366)
        s.clav = V(.022, -.006, 1.318) if F else V(.026, -.006, 1.402)
        s.lu, s.lf, s.hs = (.262, .228, .0096) if F else (.290, .252, .0108)
        a = math.radians(40)
        s.ax = V(math.sin(a), 0, -math.cos(a)); s.fr = V(0, -1, 0); s.dn = V(math.cos(a), 0, math.sin(a))
        s.A = np.stack([s.ax, s.fr, s.dn], 1)                  # arm-local -> world (left, reflected)
        s.elbow = s.sh + s.ax * s.lu; s.wrist = s.elbow + s.ax * s.lf

    # finger joints in arm-local metres (origin at the shoulder)
    def fingers(s):
        h = s.hs; w0 = V(s.lu + s.lf, 0, 0); out = {}
        spec = {"index": ((8.7, 2.75, .05), (4.0, 2.45, 2.0), (12, 17, 10), 3), "middle": ((9.0, .92, .2), (4.4, 2.8, 2.1), (14, 19, 12), 0),
                "ring": ((8.6, -.92, .1), (4.0, 2.6, 2.05), (17, 22, 13), -2), "pinky": ((7.8, -2.65, -.15), (3.1, 1.9, 1.8), (20, 24, 14), -6)}
        for n, (b, L, c, sp) in spec.items():
            p = [V(*b)]; an = 0
            for l, k in zip(L, c):
                an += math.radians(k); sr = math.radians(sp)
                p.append(p[-1] + l * V(math.cos(an) * math.cos(sr), math.cos(an) * math.sin(sr), -math.sin(an)))
            out[n] = [w0 + h * q for q in p]
        d1, d2, d3 = unit(V(.70, .60, -.42)), unit(V(.86, .40, -.36)), unit(V(.93, .20, -.34))
        p = [V(2.0, 2.2, -.5)]; p.append(p[0] + 4.0 * d1); p.append(p[1] + 3.1 * d2); p.append(p[2] + 2.5 * d3)
        out["thumb"] = [w0 + h * q for q in p]
        return out


# ==============================================================================================
# 5. Body and garment fields (metres)
# ==============================================================================================
def section(p, Z, A, B, C, e=2.3):
    """Vertical body defined by superellipse sections."""
    z = p[..., 2]
    def cub(Y):
        Y = np.asarray(Y, float); m = np.gradient(Y, Z); i = np.clip(np.searchsorted(Z, z) - 1, 0, len(Z) - 2)
        h = np.asarray(Z)[i + 1] - np.asarray(Z)[i]; t = np.clip((z - np.asarray(Z)[i]) / h, 0, 1)
        return ((1 + 2 * t) * (1 - t) ** 2 * Y[i] + t * (1 - t) ** 2 * h * m[i] + t * t * (3 - 2 * t) * Y[i + 1] + t * t * (t - 1) * h * m[i + 1])
    a, b, c = cub(A), cub(B), cub(C)
    q = (np.abs(p[..., 0] / a) ** e + np.abs((p[..., 1] - c) / b) ** e) ** (1 / e)
    return (q - 1) * np.minimum(a, b)


class Body:
    def __init__(s, sex):
        s.d = Dims(sex); s.F = sex == "f"; d = s.d
        s.sl = .165 if s.F else .185                                     # sleeve length along the arm
        s.hem = .925 if s.F else 1.032
        s.waist = 1.0 if s.F else 1.035

    # ---- torso / shirt ----
    def torso(s, p, tight=0.0):
        if s.F:
            Z = [.80, .925, 1.0, 1.06, 1.13, 1.20, 1.26, 1.31, 1.345, 1.375, 1.40]
            A = [.176, .170, .155, .148, .150, .154, .152, .140, .100, .068, .058]
            B = [.128, .122, .112, .107, .110, .113, .106, .092, .074, .060, .052]
            C = [.004, .003, .000, .000, .002, .004, .008, .012, .016, .020, .022]
        else:
            Z = [.98, 1.02, 1.050, 1.082, 1.13, 1.20, 1.28, 1.35, 1.40, 1.435, 1.465, 1.49]
            A = [.137, .138, .142, .157, .163, .174, .182, .180, .160, .112, .078, .066]
            B = [.096, .097, .100, .114, .115, .119, .122, .116, .100, .080, .066, .058]
            C = [.000, .000, .000, .000, .001, .003, .006, .009, .012, .017, .021, .024]
        f = section(p, Z, A, B, C)
        q = mirror(p)
        if s.F:
            f = smin(f, ell(q, (.060, -.070, 1.205), (.062, .058, .060)), .05)
        else:
            f = smin(f, ell(q, (.075, -.070, 1.300), (.080, .058, .062)), .05)
        return f

    def sleeve(s, p, extra=0.0):
        d = s.d; q = (mirror(p) - d.sh) @ d.A
        x = q[..., 0]; r0, r1 = (.053, .0605) if s.F else (.066, .071)
        t = np.clip(x / s.sl, -.35, 1.2)
        r = r0 + (r1 - r0) * t
        y = q[..., 1] / 1.06; z = q[..., 2]
        rad = np.sqrt(y * y + (z + .004) ** 2) - r
        back = np.maximum(-x - .035, 0)
        return np.sqrt(np.maximum(rad + r, 0) ** 2 + back ** 2) - r + extra, q

    def folds(s, p):
        """Low, soft fold relief: vertical drape + drag lines from the armpit and waist."""
        q = p.copy(); z = p[..., 2]
        th = np.arctan2(p[..., 0], p[..., 1])
        n = vnoise(np.stack([np.cos(th) * 3.1 + 5, np.sin(th) * 3.1 + 5, z * 3.2], -1), 41) - .5
        n2 = vnoise(np.stack([p[..., 0] * 26 + z * 14, p[..., 1] * 20, z * 9 + 3], -1), 43) - .5
        low = smoothstep(s.waist + .16, s.waist - .02, z)
        a = n * (.006 + .014 * low) + n2 * .0060
        m = mirror(p); ap = s.d.sh + V(-.010, 0, -.075)
        dd = np.sqrt(((m - ap) ** 2).sum(-1)); ang = np.arctan2(m[..., 2] - ap[2], np.abs(m[..., 1]) + .02)
        a = a + .0035 * np.sin(ang * 9 + 1.3) * np.exp(-((dd - .07) / .045) ** 2)
        if not s.F:                                     # blousing above the belt
            a = a + .007 * np.exp(-((z - 1.085) / .020) ** 2) * (.4 + 1.2 * n)
        return a

    def shirt_solid(s, p, folds=True):
        t = s.torso(p); sl, q = s.sleeve(p)
        f = smin(t, sl, .028)
        if folds:
            m = np.abs(f) < .05
            if m.any():
                g = np.zeros_like(f); g[m] = s.folds(p[m]); 
                x = q[..., 0]
                g = g + .0030 * np.sin(x * 95 + 2.5 * np.sin(np.arctan2(q[..., 1], q[..., 2]) * 1.0 + .6)) * smoothstep(.0, .05, x) * smoothstep(s.sl, s.sl - .05, x) * (sl < t)
                f = f - g
        return f

    def neckcut(s, p):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
        if s.F:                                         # V neck
            fz = 1.250 + 1.65 * x + np.maximum(0, y + .06) * 1.1
            fz = np.where(y > .0, 1.366 + 0 * x, np.minimum(fz, 1.366))
            return np.maximum((fz - z) * .6, x - .10)
        fz = 1.418 + .030 * smoothstep(-.06, .05, y) - np.where(y < -.02, np.maximum(0, .038 - 2.0 * x), 0)
        return np.maximum((fz - z) * .8, x - .085)

    # ---- weights for anything that follows the upper body ----
    def upper_weights(s, p):
        d = s.d; m = mirror(p); z = p[..., 2]
        t = s.torso(p); sl, q = s.sleeve(p)
        arm = smoothstep(-.050, .050, q[..., 0]) * smoothstep(.040, -.012, sl - t)
        arm = np.maximum(arm, smoothstep(.06, .11, q[..., 0]) * smoothstep(.03, 0, sl))
        W = {}
        rest = 1 - arm
        cl = rest * .75 * smoothstep(.035, .13, m[..., 0]) * smoothstep(d.sh[2] - .11, d.sh[2] - .02, z)
        rest = rest - cl
        nk = rest * .45 * smoothstep(d.neck[2] - .02, d.neck[2] + .035, z); rest = rest - nk
        a = smoothstep(d.pelvis_z - .02, d.spine_z + .05, z); b = smoothstep(d.spine_z + .02, d.chest_z + .06, z)
        W["hips"] = rest * (1 - a); W["spine"] = rest * a * (1 - b); W["chest"] = rest * a * b
        W["neck"] = nk
        L = p[..., 0] > 0
        for sd, k in (("_L", L), ("_R", ~L)):
            W["upperArm" + sd] = arm * k; W["shoulder" + sd] = cl * k
        return W


def skin_shade(p, f, scale, base, k=.55):
    ao = sdf_ao(f, p.v, p.n, scale, k)
    p.col = np.clip(base, 0, 1) * (ao[:, None] ** np.array([.8, 1.1, 1.2]))
    return p


def arm_part(B, tone):
    """Arm and hand in one piece, modelled straight in arm-local space."""
    d = B.d; F = B.F; fg = d.fingers(); h = d.hs; W = d.lu + d.lf; lu = d.lu
    g = .87 if F else 1.10
    def finger(q, n, rs):
        P = fg[n]; r = [h * x for x in rs]
        f = cap(q, P[0], P[1], r[0], r[1]); f = smin(f, cap(q, P[1], P[2], r[1], r[2]), .0015); return smin(f, cap(q, P[2], P[3] - .3 * h * unit(P[3] - P[2]), r[2], r[3]), .0015)
    def fld(q):
        x = q[..., 0]
        f = cap(q, (.03, 0, .002), (lu, 0, 0), .043 * g, .034 * g)
        f = smin(f, ell(q, (lu * .55, .004, -.004), (.085, .040 * g, .040 * g)), .03)
        f = smin(f, cap(q, (lu, 0, 0), (W, 0, 0), .0335 * g, .0225 * g), .02)
        f = smin(f, ell(q, (lu + .065, .002, 0), (.085, .040 * g, .036 * g)), .03)
        f = smin(f, ell(q, (lu + .004, -.012, .010), (.024, .020, .022)), .02)                    # elbow
        f = smin(f, ell(q, (W + .012, 0, .0), (.030, .0275 * g ** .7, .0195 * g ** .7)), .02)       # wrist
        v = (q - V(W, 0, 0)) / h
        palm = box(v, (4.6, .1, -.05), (4.3, 3.7, 1.25), 1.2)
        palm = smin(palm, ell(v, (3.2, 2.1, -.85), (2.9, 1.5, 1.15)), 1.0)                       # thenar
        palm = smin(palm, ell(v, (3.6, -2.4, -.7), (3.2, 1.3, 1.05)), 1.0)
        palm = palm + .22 * gauss(v, (5.2, .2, -1.4), (2.2, 1.4, .8))
        f = smin(f, palm * h, .012)
        fi = finger(q, "index", (.86, .78, .70, .58)); 
        for n, r in (("middle", (.88, .80, .71, .59)), ("ring", (.85, .76, .68, .56)), ("pinky", (.76, .67, .60, .50))):
            fi = smin(fi, finger(q, n, r), .0012)
        f = smin(f, fi, .0055)
        f = smin(f, finger(q, "thumb", (1.25, .98, .84, .66)), .010)
        for n in ("index", "middle", "ring", "pinky"):                                             # knuckles, webbing relief
            P = fg[n]; f = f - .0011 * gauss(q, P[0] + V(-.2 * h, 0, 1.0 * h), 1.0 * h) - .0006 * gauss(q, P[1] + V(0, 0, .8 * h), .6 * h)
        return f
    def dens(q): return np.where(q[:, 0] > W - .01, .95, .02)
    p = sdf_part(fld, (.05, -.065, -.105), (W + .215, .090, .062), .0019 if F else .0021, 3800, dens, "SKIN2", "arm", clip=lambda c: c[:, 0] > .056)
    # colour: elbows, knuckles, palm, nails
    q = p.v; col = np.tile(tone, (len(q), 1))
    def tint(m, mul): nonlocal col; col = col * (1 + m[:, None] * (np.asarray(mul) - 1))
    tint(gauss(q, (lu, -.02, .02), .035), (.93, .84, .82))
    dors = smoothstep(-.2, .5, p.n[:, 2])
    tint(smoothstep(.3, -.6, p.n[:, 2]) * smoothstep(W, W + .02, q[:, 0]), (1.10, .98, .98))
    for n, P in fg.items():
        up = V(0, .55, .85) if n == "thumb" else V(0, 0, 1)
        for i in range(3): tint(gauss(q, P[i] + up * .7 * h, .85 * h) * .8, (.96, .82, .80))
        ax = unit(P[3] - P[2]); nd = unit(up - (up @ ax) * ax); sd = np.cross(ax, nd); r = q - (P[3] - .55 * h * ax)
        m = smoothstep(1, .7, np.sqrt(((r @ ax) / (.75 * h)) ** 2 + ((r @ sd) / (.52 * h)) ** 2)) * ((p.n @ nd) > .35)
        tint(m, (1.10, 1.02, 1.10))
    skin_shade(p, fld, .006, col, .5)
    # weights
    x = q[:, 0]; w = {}
    up = smoothstep(-.050, .050, x); w["shoulder_L"] = 1 - up
    e = smoothstep(lu - .040, lu + .040, x); ha = smoothstep(W - .018, W + .016, x); tw = smoothstep(lu + .05, W - .01, x)
    w["upperArm_L"] = up * (1 - e); w["foreArm_L"] = e * (1 - tw) * (1 - ha); w["foreArmTwist_L"] = e * tw * (1 - ha); w["hand_L"] = ha
    D = np.stack([np.minimum.reduce([cap(q, P[i], P[i + 1], 0) for i in range(3)]) for P in fg.values()], 1)
    near = D.argmin(1)
    for k, (n, P) in enumerate(fg.items()):
        sel = near == k; r = q[sel]
        j = [];
        for i in range(3):
            pa = unit(P[1] - P[0]) if i == 0 else unit(unit(P[i] - P[i - 1]) + unit(P[i + 1] - P[i]))
            wd = (.75 if i else (.8 if n != "thumb" else 1.6)) * h
            j.append(smoothstep(-wd, wd, (r - P[i]) @ pa))
        if n == "thumb":
            j[0] = smoothstep(.2 * h, 2.2 * h, (r - P[0]) @ unit(P[1] - P[0])) * smoothstep(2.4 * h, 1.5 * h, cap(r, P[0], P[2], 0))
            j[1] = np.minimum(j[1], j[0])
        j[1] *= j[0]; j[2] *= j[1]
        base = w["hand_L"][sel].copy()
        w["hand_L"][sel] = base * (1 - j[0])
        for i in range(3):
            c = np.zeros(len(q)); c[sel] = base * (j[i] - (j[i + 1] if i < 2 else 0)); w[f"{n}{i + 1}_L"] = c
    p.w = w
    p.xf(d.A, d.sh)
    return p


# ==============================================================================================
# 6. Mesh cutting helpers
# ==============================================================================================
def split(p, fn, eps=.0022):
    """Cut a part along fn=0.  Returns (fn<0 side, fn>0 side) sharing an exact boundary."""
    v = p.v.copy(); c = fn(v)
    nb = np.abs(c) < eps
    if nb.any():
        g = grad(fn, v[nb], .0005); gn = p.n[nb]; g = g - (g * gn).sum(-1, keepdims=True) * gn
        step = c[nb][:, None] * g / np.maximum((g * g).sum(-1, keepdims=True), 1e-3)
        l = np.linalg.norm(step, axis=1, keepdims=True); step *= np.minimum(1, 2 * eps / np.maximum(l, 1e-9))
        v[nb] = v[nb] - step; c[nb] = 0
    V_, N_, U_, C_ = list(v), list(p.n), list(p.uv), list(p.col); cache = {}
    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in cache:
            t = c[a] / (c[a] - c[b]); cache[k] = len(V_)
            V_.append(v[a] + t * (v[b] - v[a])); N_.append(unit(p.n[a] + t * (p.n[b] - p.n[a])))
            U_.append(p.uv[a] + t * (p.uv[b] - p.uv[a])); C_.append(p.col[a] + t * (p.col[b] - p.col[a]))
        return cache[k]
    A, B = [], []
    sg = np.sign(c)
    for t in p.t:
        q = sg[t]
        if (q <= 0).all(): A.append(t); continue
        if (q >= 0).all(): B.append(t); continue
        poly = {1: [], -1: []}
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            if sg[a] >= 0: poly[1].append(a)
            if sg[a] <= 0: poly[-1].append(a)
            if sg[a] * sg[b] < 0:
                m = mid(a, b); poly[1].append(m); poly[-1].append(m)
        for k, L in ((1, B), (-1, A)):
            for i in range(1, len(poly[k]) - 1): L.append((poly[k][0], poly[k][i], poly[k][i + 1]))
    out = []
    for T in (A, B):
        q = Part(np.array(V_), np.array(T, int).reshape(-1, 3), np.array(N_), p.mat, np.array(U_), np.array(C_), p.name)
        out.append(compact(q) if len(T) else None)
    return out


def rim(p, thick=.0035, depth=.03, keep=None, shade=.55):
    """Give open garment edges a turned-in hem: visible thickness plus a strip of lining."""
    e = {}
    for t in p.t:
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]; e[(a, b)] = t[(i + 2) % 3]
    # weld by position so coincident seams do not count as borders
    bd = [(a, b, o) for (a, b), o in e.items() if (b, a) not in e]
    if keep is not None: bd = [x for x in bd if keep(p.v[x[0]]) and keep(p.v[x[1]])]
    if not bd: return None
    ids = sorted({i for a, b, _ in bd for i in (a, b)}); ix = {i: k for k, i in enumerate(ids)}
    inn = np.zeros((len(ids), 3))
    for a, b, o in bd:
        d = unit(p.v[b] - p.v[a]); w = p.v[o] - p.v[a]; w = unit(w - (w @ d) * d); inn[ix[a]] += w; inn[ix[b]] += w
    adj = {}
    for a, b, _ in bd: adj.setdefault(ix[a], []).append(ix[b]); adj.setdefault(ix[b], []).append(ix[a])
    inn = unit(inn)
    for _ in range(3): inn = unit(np.array([inn[k] + sum(inn[j] for j in adj[k]) * .5 for k in range(len(ids))]))
    P = p.v[ids]; N = p.n[ids]
    r = [P, P - inn * .0006 - N * thick * .5, P - N * thick + inn * .0008, P - N * (thick + .001) + inn * depth]
    nn = [N, -inn, unit(-N - inn * .3), -N]; sh = [1, .95, .8, shade]
    n = len(ids); T = []
    for a, b, _ in bd:
        a, b = ix[a], ix[b]
        for k in range(3): T += [(b + k * n, a + k * n, a + (k + 1) * n), (b + k * n, a + (k + 1) * n, b + (k + 1) * n)]
    return Part(np.vstack(r), T, np.vstack(nn), p.mat, np.tile(p.uv[ids], (4, 1)), np.vstack([p.col[ids] * k for k in sh]), p.name)


def drape(f, P, h, it=4):
    P = np.asarray(P, float); h = np.broadcast_to(h, len(P))
    for _ in range(it):
        g = unit(grad(f, P, .002)); P = P - (f(P) - h)[:, None] * g
    return P, unit(grad(f, P, .003))


def band(f, C, width, h0, thick, mat, n=40, col=1.0, round_=.35, name="", side=None):
    """Strap laid on field f along control points C: rounded rectangular section."""
    P = catmull(C, n); P, N = drape(f, P, h0)
    for _ in range(2): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    T = unit(np.gradient(P, axis=0)); S = unit(np.cross(T, N)); N = np.cross(S, T)
    w = np.broadcast_to(width, n)[:, None] / 2; th = np.broadcast_to(thick, n)[:, None]; r = round_ * th
    rows = [P - S * w, P - S * w + N * (th - r), P - S * (w - r) + N * th, P + N * th * 1.04, P + S * (w - r) + N * th, P + S * w + N * (th - r), P + S * w]
    rows = np.stack(rows + [P - N * .001], 1)
    p = strip(rows, mat, True, name)
    if ((p.v - np.repeat(P + N * th * .5, 8, 0)) * p.n).sum() < 0: p.t = p.t[:, ::-1]; p.n = -p.n
    p.uv = np.stack([np.tile(np.linspace(0, 1, 8), n), np.repeat(np.linspace(0, 1, n), 8)], -1)
    return p


def disc(c, n, r, th, mat, seg=14, name=""):
    n = unit(np.asarray(n)); a = unit(np.cross(n, (0, 0, 1.) if abs(n[2]) < .9 else (1., 0, 0))); b = np.cross(n, a)
    th_ = np.linspace(0, 2 * np.pi, seg + 1)[:-1]; ring = np.cos(th_)[:, None] * a + np.sin(th_)[:, None] * b
    rows = np.stack([c + ring * r, c + ring * r + n * th * .7, c + ring * r * .82 + n * th, c + ring * r * .6 + n * th * .75, c + ring * 1e-5 + n * th * .72])
    p = strip(rows, mat, True, name)
    if ((p.v - np.asarray(c)) * p.n).sum() < 0: p.t = p.t[:, ::-1]; p.n = -p.n
    return p


# ==============================================================================================
# 7. Garments and accessories
# ==============================================================================================
def shirt_parts(B):
    d, F = B.d, B.F; out = []
    lo, hi = (-.42, -.17, B.hem - .03), (.42, .18, 1.42 if F else 1.51)
    p = sdf_part(B.shirt_solid, lo, hi, .0055, 5700, None, "SHIRT", "shirt")
    p.col = np.repeat(sdf_ao(B.shirt_solid, p.v, p.n, .010, .62)[:, None], 3, 1) ** np.array([1.05, 1.0, .92])
    q = lambda v: (mirror(v) - d.sh) @ d.A
    armside = lambda v: B.sleeve(v)[0] - B.torso(v)
    isarm = lambda v: (q(v)[:, 0] > .085) & (B.sleeve(v)[0] < .035)
    p = split(p, lambda v: np.where(isarm(v), q(v)[:, 0] - B.sl, -.02))[0]
    p = split(p, lambda v: np.where(isarm(v), -.02, B.hem + (0 if F else -.004) - v[:, 2]))[0]
    p = split(p, lambda v: -B.neckcut(v))[0]
    r = rim(p, .004, .028); out.append(r)
    def cut_band(p, fn, a, b, mat):
        """Recolour a <= fn <= b as its own material."""
        rest, x = split(p, lambda v: fn(v) - b)[::-1], None
        hi_, low = rest; mid_, lo_ = None, None
        if low is None: return p, None
        lo_, mid_ = split(low, lambda v: fn(v) - a)
        if mid_ is not None: mid_.mat = mat
        keep = [k for k in (hi_, lo_) if k is not None]
        return merge(keep), mid_
    if F:
        sx = lambda v: np.where(isarm(v), q(v)[:, 0], 0.0) - B.sl
        p, a = cut_band(p, sx, -.036, .01, "NAVY")
        a, st = cut_band(a, sx, -.0245, -.0155, "STRIPE")
        p, hb = cut_band(p, lambda v: np.where(isarm(v), 1.0, v[:, 2] - B.hem), .030, .043, "NAVY")
        out += [a, st, hb]
        r.mat = "SHIRT"
        rs = split(r, lambda v: np.where(isarm(v), -.02, .02))
        if rs[0] is not None: rs[0].mat = "NAVY"
        out[0] = rs[1]; out.append(rs[0])
    out.append(p)
    return [o for o in out if o is not None]


def sailor_collar(B):
    n = 45; u = np.linspace(-1, 1, n); f = B.shirt_solid
    U = np.array([0, .16, .34, .50, .60, .735, .765, 1.0])
    inner = np.array([(.0035, -.108, 1.244), (.030, -.092, 1.294), (.058, -.045, 1.350), (.063, .000, 1.372), (.058, .030, 1.376), (.044, .052, 1.378), (.042, .053, 1.378), (0, .064, 1.378)])
    outer = np.array([(.0075, -.112, 1.232), (.052, -.100, 1.266), (.098, -.060, 1.318), (.118, .000, 1.345), (.122, .050, 1.325), (.120, .098, 1.232), (.112, .104, 1.222), (0, .112, 1.222)])
    a = np.abs(u); sg = np.where(u < 0, -1, 1)
    I = np.stack([np.interp(a, 1 - U[::-1], inner[::-1, k]) for k in range(3)], -1) * np.stack([sg, 0 * u + 1, 0 * u + 1], -1)
    O = np.stack([np.interp(a, 1 - U[::-1], outer[::-1, k]) for k in range(3)], -1) * np.stack([sg, 0 * u + 1, 0 * u + 1], -1)
    for Q in (I,):
        for _ in range(2): Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    ts = np.array([0, .22, .45, .66, .755, .855, .93, 1.0]); rows = []; ns = []
    for t in ts:
        P, N = drape(f, I + (O - I) * t, .0062 if t < .99 else .0050); rows.append(P); ns.append(N)
    for k in range(len(rows)):                                              # soften kinks from projection
        for _ in range(1): rows[k][1:-1] = (rows[k][:-2] + 4 * rows[k][1:-1] + rows[k][2:]) / 6
    ein, eo = rows[0] - ns[0] * .006, rows[-1] - ns[-1] * .0046
    R = np.stack([ein, *rows, eo], 1)
    p = strip(R, "NAVY", False, "collar")
    if ((p.n * np.stack([ns[0], *ns, ns[-1]], 1).reshape(-1, 3)).sum()) < 0: p.t = p.t[:, ::-1]; p.n = -p.n
    m = R.shape[1]; col = (p.t.min(1) % m)
    st = col == 5
    a_, b_ = p.copy(), p.copy(); a_.t = p.t[~st]; b_.t = p.t[st]; b_.mat = "STRIPE"
    out = [compact(a_), compact(b_)]
    # neck tie: knot and two short tails
    c, nn = drape(f, np.array([[0, -.12, 1.236]]), .008); c = c[0]
    def tf(p):
        q = p - c; q = q.copy(); x = np.abs(q[..., 0])
        kn = ell(np.stack([x, q[..., 1], q[..., 2]], -1), (0, -.001, 0), (.0125, .0085, .0115))
        tl = []
        L = np.clip(-q[..., 2] / .062, 0, 1); w = .0055 + .0085 * L; cx = .004 + .015 * L
        yy = q[..., 1] - .004 * L
        d = np.maximum(np.abs(x - cx) - w, np.abs(yy) - .0022 - .001 * np.sin(x * 500)); d = smax(d, -q[..., 2] - .062 - .35 * (x - cx), .002); d = smax(d, q[..., 2], .002)
        loop = ell(np.stack([x, q[..., 1], q[..., 2]], -1), (.019, 0, .003), (.017, .006, .0095))
        return smin(smin(kn, d * .9, .003), loop, .003)
    t = sdf_part(tf, c - V(.045, .02, .075), c + V(.045, .02, .022), .0016, 700, None, "NAVY", "tie")
    t.col = np.repeat(sdf_ao(tf, t.v, t.n, .003, .7)[:, None], 3, 1); out.append(t)
    return out


def polo_collar(B):
    f = B.shirt_solid; n = 37; u = np.linspace(-1, 1, n); a = np.abs(u); sg = np.where(u < 0, -1, 1)
    key = 1 - np.array([0, .12, .35, .65, 1.0])                                  # front .. back
    K = lambda pts: np.stack([np.interp(a, key[::-1] * 0 + (1 - key)[::1] * 0 + np.array([0, .35, .65, .88, 1.0]), np.array(pts)[::-1, k]) for k in range(3)], -1) * np.stack([sg, 0 * u + 1, 0 * u + 1], -1)
    base = K([(.006, -.070, 1.410), (.030, -.060, 1.422), (.066, -.010, 1.448), (.055, .052, 1.462), (0, .078, 1.466)])
    top = K([(.010, -.074, 1.438), (.036, -.058, 1.452), (.068, -.008, 1.478), (.056, .052, 1.496), (0, .077, 1.500)])
    ot = K([(.012, -.082, 1.436), (.041, -.066, 1.449), (.076, -.009, 1.474), (.063, .060, 1.491), (0, .086, 1.494)])
    out_ = K([(.046, -.112, 1.366), (.072, -.090, 1.400), (.103, -.012, 1.437), (.080, .076, 1.448), (0, .103, 1.450)])
    L = [base, top, ot, out_]
    for Q in L:
        for _ in range(2): Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    # keep the fall outside the shoulders
    def out(P, h):
        d = f(P); g = unit(grad(f, P, .002)); return P + np.maximum(0, h - d)[:, None] * g
    rows = [L[0], (L[0] + L[1]) / 2, L[1], (L[1] + L[2]) / 2 + V(0, 0, .0025), L[2]]
    for t in (.35, .7, 1.0): rows.append(out(L[2] + (L[3] - L[2]) * t, .0095))
    rows.append(out(rows[-1] - V(0, 0, .0006), .0070)); rows.append(out(rows[-2] * .5 + rows[4] * .5 - V(0, 0, .002), .0060))
    p = strip(np.stack(rows, 1), "SHIRT", False, "collar")
    if ((p.n[2 * 0 + 6::10] * grad(f, p.v[6::10], .003)).sum()) < 0: p.t = p.t[:, ::-1]; p.n = -p.n
    sh = np.array([.6, .7, .9, 1, 1, 1, 1, .98, .8, .6]); p.col = np.repeat(np.tile(sh, n)[:, None], 3, 1)
    res = [p]
    # placket, buttons, chest pocket, topstitch relief
    zz = np.linspace(1.378, 1.205, 7); pl = band(f, [(0.0, -.13, z) for z in zz], .030, .0005, .0026, "SHIRT", 14, name="placket", round_=.5); res.append(pl)
    for z in (1.366, 1.318, 1.270, 1.222):
        c, nn = drape(f, np.array([[0, -.13, z]]), .0030); res.append(disc(c[0], nn[0], .0055, .0022, "BUTTON"))
    W, H_ = .048, .056; g = []
    for w, h, off in ((0, 0, .0030), (-.004, -.004, .0032), (0, 0, .0004)):
        pass
    gx = np.linspace(-1, 1, 7); gz = np.linspace(-1, 1, 8); rows = []
    for zi in gz:
        r = []
        for xi in gx:
            z = 1.305 + zi * H_ - (.010 * (1 - abs(xi)) if zi < -.95 else 0); r.append((.082 + xi * W * .98, -.14, z))
        rows.append(r)
    G = np.array(rows); P, N = drape(f, G.reshape(-1, 3), .0030); P = P.reshape(8, 7, 3); N = N.reshape(8, 7, 3)
    Gp = np.pad(P, ((1, 1), (1, 1), (0, 0)), mode='edge'); Np = np.pad(N, ((1, 1), (1, 1), (0, 0)), mode='edge')
    e = np.ones(Gp.shape[:2], bool); e[1:-1, 1:-1] = False; Gp[e] -= Np[e] * .0027
    pk = strip(Gp, "SHIRT", False, "pocket")
    if (pk.n * Np.reshape(-1, 3)).sum() < 0: pk.t = pk.t[:, ::-1]; pk.n = -pk.n
    c = np.ones(Gp.shape[:2]); c[e] = .62; c[-2, 1:-1] = .9; pk.col = np.repeat(c.reshape(-1, 1), 3, 1); res.append(pk)
    return res


def leg_skin(B, tone):
    d = B.d
    def f(p):
        q = p - V(d.ankle[0], 0, 0); q = q.copy()
        x, z = q[..., 0], q[..., 2]
        g = cap(q, (.004, .004, .80), (.002, .000, .50), .083, .052)
        g = smin(g, cap(q, (.002, -.004, .47), (0, .010, .04), .046, .031), .03)
        g = smin(g, ell(q, (.004, .022, .325), (.044, .042, .095)), .03)          # calf
        g = smin(g, ell(q, (.0, -.030, .462), (.028, .022, .030)), .025)            # patella
        g = g + .004 * gauss(q, (0, .055, .455), (.05, .03, .04))
        return g
    p = sdf_part(f, (-.02, -.12, .09), (.20, .13, .70), .006, 1000, None, "SKIN2", "leg", clip=lambda c: (c[:, 2] < .69) & (c[:, 2] > .10))
    skin_shade(p, f, .01, np.tile(tone, (len(p.v), 1)) * (1 - .10 * gauss(p.v, (d.ankle[0], -.05, .46), (.05, .04, .04))[:, None] * [0, 1, 1.2]), .4)
    def sf(p):
        z = p[..., 2]; return f(p) - .0032 - .0016 * smoothstep(.172, .176, z) - .0006 * np.sin(np.arctan2(p[..., 1] - .008, p[..., 0] - d.ankle[0]) * 26) * (z > .172) - .0010 * np.sin(z * 260 + 1) * smoothstep(.13, .09, z)
    s = sdf_part(sf, (.01, -.10, .030), (.16, .11, .215), .0032, 620, None, "SOCKS", "sock")
    s = split(s, lambda v: v[:, 2] - .195)[0]; s = split(s, lambda v: .046 - v[:, 2])[0]
    r = rim(s, .003, .01, keep=lambda v: v[2] > .15); s.col[:] = np.repeat(sdf_ao(sf, s.v, s.n, .006, .5)[:, None], 3, 1)
    return [p, s, r]


def skirt_part(B):
    """Straight knee-length skirt, lofted so it deforms cleanly with the leg-aware skirt bones."""
    n, m = 56, 17; zt, zb = B.waist + .012, .478; th = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    rows, C = [], []
    Z = [.47, .60, .74, .86, .925, 1.0, 1.02]
    zs = np.r_[np.linspace(zt, zt - .03, 3), np.linspace(zt - .055, zb + .012, m - 5), zb + .006, zb]
    for z in zs:
        a = np.interp(z, Z, [.196, .189, .181, .171, .160, .139, .137]); b = np.interp(z, Z, [.154, .148, .140, .128, .114, .100, .098]); c = np.interp(z, Z, [.004, .004, .004, .006, .004, 0, 0])
        e = 2 / 2.25; cs, sn = np.cos(th), np.sin(th)
        dr = smoothstep(.86, .50, z); w = dr * (.0045 * np.sin(5 * th + .9) + .003 * np.sin(9 * th + 2.2) + .0015 * np.sin(14 * th))
        vent = 0
        tuck = .007 * smoothstep(B.hem - .035, B.hem + .01, z); a, b = a - tuck, b - tuck
        r = np.stack([(a + w) * np.sign(cs) * np.abs(cs) ** e, c + (b + w) * np.sign(sn) * np.abs(sn) ** e, np.full(n, z)], -1)
        rows.append(r); C.append(.72 + .28 * smoothstep(B.hem - .05, B.hem - .13, z) - .10 * dr * np.clip(-(np.sin(5 * th + .9)), 0, 1) + 0 * th)
    R = np.array(rows)
    out_n = unit(R[-1] - R[-1].mean(0))
    hem = [R[-1] - out_n * .0035 + V(0, 0, .0004), R[-1] - out_n * .005 + V(0, 0, .035), R[-6] - unit(R[-6] - R[-6].mean(0)) * .006]
    for h, s in zip(hem, (.8, .45, .3)): R = np.concatenate([R, h[None]]); C.append(np.full(n, s))
    p = strip(R, "SKIRT", True, "skirt", np.repeat(np.array(C).reshape(-1, 1), 3, 1))
    if (p.n[:n * 5] * (p.v[:n * 5] - V(0, 0, 0)) * [1, 1, 0]).sum() < 0: p.t = p.t[:, ::-1]; p.n = -p.n
    p.uv = np.stack([np.tile(np.linspace(0, 8, n), len(R)), p.v[:, 2] * 8], -1)
    return p


def trouser_field(B):
    d = B.d
    def f(p):
        q = mirror(p); z = q[..., 2]
        pel = section(p, [.80, .87, .93, .99, 1.04, 1.07], [.158, .166, .162, .152, .146, .145], [.112, .120, .117, .107, .104, .104], [.008, .008, .004, .0, .0, .0])
        pel = smax(pel, .845 - z, .05)
        top = d.hip + V(-.002, .002, -.02); ax = d.ankle[0]
        lg = cap(q, (.088, .004, .86), (.096, -.002, .50), .090, .0665)
        lg = smin(lg, cap(q, (.096, -.002, .50), (ax, .010, -.05), .0660, .0570), .03)
        lg = smin(lg, ell(q, (.080, .050, .895), (.080, .072, .085)), .04)           # seat
        lg = np.maximum(lg, .004 - q[..., 0] * 1.0 - 0) if False else lg
        g = smin(pel, lg, .035)
        # crease line, knee and hem breaks, drape noise
        ang = np.arctan2(q[..., 0] - ax, -(q[..., 1] - .004))
        w = smoothstep(.86, .70, z)
        r = .0032 * np.exp(-(ang / .16) ** 2) * w + .0025 * np.exp(-((np.abs(ang) - np.pi) / .16) ** 2) * w
        r = r + .0030 * np.sin(z * 150 + 2.2 * np.cos(ang + .5)) * np.exp(-((z - .135) / .045) ** 2)
        r = r + .0013 * np.sin(z * 80 + 3.4 * np.cos(ang + .6)) * np.exp(-((z - .50) / .10) ** 2)
        r = r + .0040 * np.sin(z * 90 - q[..., 0] * 75) * np.exp(-((z - .84) / .04) ** 2) * smoothstep(-.02, -.08, q[..., 1])
        r = r + (vnoise(np.stack([q[..., 0] * 22, q[..., 1] * 22, z * 7], -1), 51) - .5) * .005
        r = r - .0022 * np.exp(-((np.abs(q[..., 0]) - (.112 + (.98 - z) * .42)) / .0035) ** 2) * (z > .90) * (z < 1.0) * (q[..., 1] < 0)   # pocket seam
        r = r - .0018 * np.exp(-(p[..., 0] / .003) ** 2) * (z > .87) * (q[..., 1] < 0)
        return g - r
    return f


def trouser_parts(B):
    f = trouser_field(B); hz = .040
    p = sdf_part(f, (-.21, -.15, .02), (.21, .16, 1.075), .0068, 6200, None, "TROUSERS", "trousers")
    p = split(p, lambda v: v[:, 2] - 1.055)[0]; p = split(p, lambda v: hz + .012 * smoothstep(.02, -.05, v[:, 1]) - v[:, 2])[0]
    p.col = np.repeat(sdf_ao(f, p.v, p.n, .012, .6)[:, None], 3, 1)
    out = [p, rim(p, .003, .03, keep=lambda v: v[2] < .3)]
    # belt, loops, buckle
    th = np.linspace(0, 2 * np.pi, 49); z0 = 1.034
    def ring(z, h):
        P = np.stack([.15 * np.sin(th), -.11 * np.cos(th), 0 * th + z], -1)
        for _ in range(4):
            g = grad(f, P, .003); g[:, 2] = 0; g = unit(g); P = P - (f(P) - h)[:, None] * g
        return P
    R = np.stack([ring(z0 - .016, .001), ring(z0 - .016, .0045), ring(z0 - .014, .0055), ring(z0 + .014, .0055), ring(z0 + .016, .0045), ring(z0 + .016, .001)], 1)
    b = strip(R, "BELT", False, "belt")
    if (b.n * b.v * [1, 1, 0]).sum() < 0: b.t = b.t[:, ::-1]; b.n = -b.n
    out.append(b)
    y = ring(z0, .0055)[0, 1]
    bk = lambda p: smax(box(p, (0, y - .0015, z0), (.021, .0022, .0195), .0018), -box(p, (0, y - .002, z0), (.0145, .02, .013), .002), .001)
    out.append(sdf_part(bk, (-.03, y - .008, z0 - .03), (.03, y + .008, z0 + .03), .0013, 260, None, "METAL", "buckle"))
    for a in (.75, -.75, 2.2, -2.2, np.pi):
        c = ring(z0, .0050)[int(round((a % (2 * np.pi)) / (2 * np.pi) * 48))]
        g = unit(c * [1, 1, 0]); s_ = V(-g[1], g[0], 0)
        lp = lambda p: box(np.stack([(p - c) @ s_, (p - c) @ g, p[..., 2] - z0], -1), (0, .001, 0), (.0055, .0028, .023), .0012)
        out.append(sdf_part(lp, c - .03, c + .03, .0024, 60, None, "TROUSERS", "loop"))
    return out


def shoe_parts(B):
    d, F = B.d, B.F; x0 = d.ankle[0]; k = 1.0 if F else 1.13; to = rot('z', 7)
    loc = lambda p: ((p - V(x0, .012, 0)) @ to) / k
    def outline(q):
        P2 = q * [1, 1, 0]
        a = cap(P2, (.000, .022, 0), (.002, -.030, 0), .0315, .0310)
        b = cap(P2, (.003, -.085, 0), (-.001, -.140, 0), .0430, .0345 if F else .0375)
        return smin(a, b, .05)
    def up(p):
        q = loc(p); o = outline(q); y, z = q[..., 1], q[..., 2]
        ht = np.interp(y, [-.185, -.165, -.13, -.085, -.045, .0, .06], [.030, .040, .047, .055, .072, .080, .076] if not F else [.026, .035, .042, .048, .062, .074, .072])
        zz = np.clip((z - .012) / (ht - .012), 0, 1.5)
        shr = .030 * np.clip(zz, 0, 2) ** 2.6
        f = o + shr + .001
        f = smax(f, z - ht, .012)
        leg = cap(q, (0, .012, .045), (0, .010, .16), .0385 if F else .046, .040 if F else .05)
        mouth = np.maximum(leg - .0025, (.050 if F else .048) - z + .10 * (y + .02) * (y < -.02))
        f = smax(f, -mouth, .004)
        # toe cap seam / strap / welt
        if F:
            sad = np.exp(-((y + .068) / .0095) ** 2); f = f - .0018 * smoothstep(.2, .5, sad) * (z > .02)
        else:
            f = f + .0010 * np.exp(-((y + .112 - .25 * q[..., 0] ** 2 / .04) / .0016) ** 2) * (z > .02)
            f = f - .0016 * (np.abs(q[..., 0]) < .022) * smoothstep(-.092, -.088, y) * smoothstep(-.028, -.034, y)
        f = f - .0014 * np.exp(-((z - .0145) / .002) ** 2)
        return smax(f, .009 - z, .002) * k * .9
    u = sdf_part(up, (x0 - .085, -.225, 0), (x0 + .085, .095, .10), .0030, 1150, None, "SHOES", "shoe")
    def so(p):
        q = loc(p); o = outline(q) - .0022; y, z = q[..., 1], q[..., 2]
        bot = .0075 * smoothstep(-.022, -.030, y) * smoothstep(-.075, -.040, y) + .010 * smoothstep(-.140, -.185, y) ** 1.0
        d_ = smax(o, z - .013 - .006 * smoothstep(-.13, -.185, y), .002); return smax(d_, bot - z, .002) * k * .9
    s_ = sdf_part(so, (x0 - .085, -.225, -.008), (x0 + .085, .095, .035), .0030, 340, None, "SOLE", "sole")
    s_.v[:, 2] = np.maximum(s_.v[:, 2], 0)
    u.col = np.repeat(sdf_ao(up, u.v, u.n, .005, .5)[:, None], 3, 1)
    out = [u, s_]
    if not F:                                                                     # laces
        for i in range(4):
            y = -.082 + .0145 * i
            c = np.array([[-.021 + .006 * j, y + .002 * (j % 2), .07] for j in range(8)]) * k
            P = (c @ to.T) + V(x0, .012, 0)
            for _ in range(12): P[:, 2] -= np.clip(up(P), -.004, .004) * .8
            out.append(lock(P, np.tile(V(0, -.4, 1.), (8, 1)), .0020, .0028, .8, "SHOES")); out[-1].name = "lace"
    return out


def push_out(f, p, h, soft=.012, it=4):
    """Move vertices of p that sit closer than h to field f outwards, keeping their layering."""
    v = p.v
    for _ in range(it):
        d = f(v); m = d < h + soft
        if not m.any(): break
        g = unit(grad(f, v[m], .003)); t = np.clip((h + soft - d[m]) / (2 * soft), 0, 40)
        v[m] += g * (np.where(t < 1, soft * t * t, h - d[m]) * .8)[:, None]
    p.n = vnormals(v, p.t)
    return p


def backpack_parts(B):
    F = B.F; dz = 0 if F else .085; k = 1.0 if F else 1.06; dy = .010 if F else .014
    O = V(0, .176 + dy, 1.045 + dz)
    def body(p):
        q = (p - O) / k; q = q * [1, 1, 1]; x, y, z = q[..., 0], q[..., 1], q[..., 2]
        hw = .134 - .018 * smoothstep(.02, .19, z)
        f = box(np.stack([x * .134 / hw, y - .010 * np.cos(x * 9) * smoothstep(-.02, .05, y), z], -1), (0, 0, 0), (.134, .062, .178), .046)
        f = f + .0030 * np.exp(-((y - .018) / .0035) ** 2) * smoothstep(-.13, -.08, z)             # zip channel
        f = f - .0022 * np.exp(-((np.abs(y - .018) - .010) / .003) ** 2) * smoothstep(-.13, -.08, z)
        pk = box(np.stack([x, y - .070 - .006 * np.cos(x * 12), z + .070], -1), (0, 0, 0), (.108, .030, .078), .026)
        pk = pk + .0026 * np.exp(-((z + .012) / .003) ** 2) * (y > .06)
        sp = box(np.stack([np.abs(x) - .128, y + .004, z + .100], -1), (0, 0, 0), (.022, .040, .062), .018)
        f = smin(f, pk, .006); f = smin(f, sp, .005)
        n = vnoise(p * [18, 18, 12], 61) - .5
        return (f - n * .0045) * k
    lo, hi = O - V(.19, .10, .22), O + V(.19, .14, .22)
    b = sdf_part(body, lo, hi, .0052, 2900, None, "BAG", "bag")
    b.col = np.repeat(sdf_ao(body, b.v, b.n, .010, .7)[:, None], 3, 1)
    a, low = split(b, lambda v: (O[2] - .128 * k) - v[:, 2])[::-1], None
    low, a = a[0], a[1]
    low.mat = "BAGTRIM"; out = [a, low]
    # zip pulls, haul handle
    for x, z, y in ((.03, .108 - .118, .108), (-.095, .06, .030)):
        c = O + k * V(x, y, z)
        out.append(lock([c, c + V(.002, .004, -.012), c + V(.003, .004, -.028)], np.tile(V(0 if x > 0 else -1, 1 if x > 0 else .2, 0), (3, 1)), .0035, .003, 1, "BAGTRIM"))
    P = catmull([O + k * V(x, -.036, z) for x, z in ((-.045, .165), (-.036, .198), (0, .208), (.036, .198), (.045, .165))], 14)
    out.append(lock(P, np.tile(V(0, 1., 0), (14, 1)), .0085, .008, 1, "BAGTRIM"))
    for o in out: o.name = "bag"
    # shoulder straps
    f = B.shirt_solid; e = 0 if F else .078; w = 1.0 if F else 1.14
    pts = [(.056, .150, 1.175), (.072, .118, 1.262), (.088, .055, 1.350), (.094, -.010, 1.360), (.097, -.080, 1.290), (.100, -.120, 1.200), (.124, -.100, 1.105), (.160, -.020, 1.035), (.150, .070, .985), (.110, .135, .940)]
    C = [(x * w, y, z + e) for x, y, z in pts]; n = 40; s = np.linspace(0, 1, n)
    pad = smoothstep(.70, .60, s)
    st = band(f, C, .021 + .017 * pad, .0100, .0035 + .0050 * pad, "BAG", n, name="strap")
    st.v[:8 * 1] += V(0, .004, 0)
    m = np.repeat(s, 8); t = compact_sel(st, m[st.t].mean(1) > .66); st = compact_sel(st, m[st.t].mean(1) <= .66); t.mat = "BAGTRIM"
    out += [st, t, st.mirrored(), t.mirrored()]
    return out, V(0, O[1] - .06, O[2] + .16)


def compact_sel(p, k):
    q = p.copy(); q.t = p.t[k]; return compact(q)


def lanyard_parts(B):
    F = B.F; f = B.shirt_solid; e = 0 if F else .080; out = []
    pts = [(0, .085, 1.362), (.044, .062, 1.374), (.060, .004, 1.366), (.054, -.066, 1.312), (.042, -.115, 1.235), (.020, -.130, 1.155), (.0035, -.130, 1.098)]
    if not F: pts = [(x * 1.12, y, z + (.016 if i < 2 else .004 if i == 2 else 0)) for i, (x, y, z) in enumerate(pts)]
    P = catmull([(x, y, z + e) for x, y, z in pts], 36); P, N = drape(f, P, .0125 if F else .0040 + .0045 * smoothstep(.42, .62, np.linspace(0, 1, 36)))
    if not F:                                                     # sit under the collar at the back, over the placket in front
        pass
    for _ in range(4): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    P[0, 0] = 0
    ymin = np.minimum.accumulate(P[:, 1]); low = P[:, 2] < (1.20 + e); P[low, 1] = ymin[low]     # hangs plumb below the chest
    N = unit(np.where(low[:, None], V(0, -1, 0), N)); N = unit(np.array([N[max(0, i - 2):i + 3].mean(0) for i in range(36)]))
    T = unit(np.gradient(P, axis=0)); S = unit(np.cross(T, N)); w = .0085
    R = np.stack([P - S * w, P - S * w + N * .0016, P + S * w + N * .0016, P + S * w, P], 1)
    l = strip(R, "LANYARD", True, "lanyard")
    if ((l.v - np.repeat(P + N * .0008, 5, 0)) * l.n).sum() < 0: l.t = l.t[:, ::-1]; l.n = -l.n
    l.col[:] = .95
    out += [l, l.mirrored()]
    c = V(0, P[-1, 1] - .002, P[-1, 2])
    hk = lambda p: smin(box(p, c + V(0, 0, -.004), (.0095, .0032, .010), .002), np.sqrt((np.sqrt((p[..., 0]) ** 2 + (p[..., 2] - c[2] + .021) ** 2) - .007) ** 2 + (p[..., 1] - c[1]) ** 2) - .0016, .002)
    out.append(sdf_part(hk, c - V(.02, .01, .04), c + V(.02, .01, .02), .0014, 260, None, "METAL", "clip"))
    top = c + V(0, 0, -.030); W, H = .029, .045
    def rect(x0, x1, z0, z1, dy, mat):
        v = [(x0, dy, z0), (x1, dy, z0), (x1, dy, z1), (x0, dy, z1)]; v = np.array(v) + top - V(0, 0, H)
        return Part(v, [(0, 1, 2), (0, 2, 3)], np.tile(V(0, -1., 0), (4, 1)), mat, name="card")
    bx = sdf_part(lambda p: box(p, top - V(0, 0, H), (W, .0016, H), .0014), top - V(.034, .006, .095), top + V(.034, .006, .006), .0017, 150, None, "CARD", "card")
    out += [bx, rect(-W + .002, W - .002, H - .020, H - .003, -.0019, "CARDGREEN"), rect(-W + .002, W - .002, -H + .003, -H + .008, -.0019, "CARDGREEN"),
            rect(-.012, .012, -.008, .018, -.0019, "CARDSHADE"), rect(-.018, .018, -.018, -.015, -.0019, "CARDSHADE"), rect(-.013, .013, -.026, -.0235, -.0019, "CARDSHADE")]
    for o in out[3:]: o.name = "card"
    return out, c


# ==============================================================================================
# 8. Rig
# ==============================================================================================
NCH = 8                                                         # skirt chains
def skirt_axes(B):
    out = []
    for i in range(NCH):
        a = 2 * np.pi * i / NCH
        n = V(math.cos(a), math.sin(a), 0); out.append((a, n, V(.150 * n[0], .110 * n[1] + .004, .875), V(.181 * n[0], .140 * n[1] + .004, .690), V(.196 * n[0], .154 * n[1] + .004, .480)))
    return out


def bones(B, piv):
    d, F = B.d, B.F; b = {}
    b["hips"] = (V(0, .004, d.pelvis_z), V(0, .002, d.spine_z), None)
    b["spine"] = (V(0, .002, d.spine_z), V(0, .004, d.chest_z), "hips")
    b["chest"] = (V(0, .004, d.chest_z), d.neck, "spine")
    b["neck"] = (d.neck, d.headj, "chest"); b["head"] = (d.headj, d.headj + V(0, 0, .17), "neck")
    H = Head(B.sex if hasattr(B, "sex") else d.sex)
    for sd, m in (("_L", V(1, 1, 1)), ("_R", V(-1, 1, 1))):
        b["shoulder" + sd] = (d.clav * m, d.sh * m, "chest"); b["upperArm" + sd] = (d.sh * m, d.elbow * m, "shoulder" + sd)
        b["foreArm" + sd] = (d.elbow * m, d.wrist * m, "upperArm" + sd)
        b["foreArmTwist" + sd] = ((d.elbow + d.wrist) / 2 * m, d.wrist * m, "foreArm" + sd)
        b["hand" + sd] = (d.wrist * m, (d.wrist + d.ax * 8.5 * d.hs) * m, "foreArm" + sd)
        for n, P in d.fingers().items():
            Pw = [d.sh + d.A @ q for q in P]
            for i in range(3): b[f"{n}{i + 1}{sd}"] = (Pw[i] * m, Pw[i + 1] * m, "hand" + sd if i == 0 else f"{n}{i}{sd}")
        b["thigh" + sd] = (d.hip * m, d.knee * m, "hips"); b["shin" + sd] = (d.knee * m, d.ankle * m, "thigh" + sd)
        bl = V(d.ankle[0] + .010, d.ball_y, .020)
        b["foot" + sd] = (d.ankle * m, bl * m, "shin" + sd); b["toe" + sd] = (bl * m, V(bl[0] + .005, d.toe_y, .018) * m, "foot" + sd)
        e = (H.E * d.k + d.head_o); b["eyelid" + sd] = (e * m, (e + V(0, -.02, 0)) * m, "head")
    b["backpack"] = (piv["bag"], piv["bag"] - V(0, 0, .2), "chest")
    b["card"] = (piv["card"], piv["card"] - V(0, 0, .10), "chest")
    if F:
        L = lambda y, z: V(0, y, z) * d.k + d.head_o
        ys = [(7.6, 1), (9.0, -8), (10.6, -16), (11.6, -25)]
        for i in range(3): b[f"hair{i + 1}"] = (L(*ys[i]), L(*ys[i + 1]), "head" if i == 0 else f"hair{i}")
        for i, (a, n, p0, p1, p2) in enumerate(skirt_axes(B)):
            b[f"skirt{i}a"] = (p0, p1, "hips"); b[f"skirt{i}b"] = (p1, p2, f"skirt{i}a")
    return b


def leg_weights(B, v, trousers=False):
    d = B.d; W = {}; z = v[:, 2]; L = smoothstep(-.014, .014, v[:, 0]) if trousers else (v[:, 0] > 0) * 1.0
    hz = d.hip[2]; f = np.abs(v[:, 0])
    zz = z + (0 if not trousers else .35 * (v[:, 1] < 0) * 0)
    th = smoothstep(hz + .055, hz - .075, zz + .25 * (f - .09) * trousers)
    kn = smoothstep(d.knee[2] + .055, d.knee[2] - .055, z); an = smoothstep(d.ankle[2] + .035, d.ankle[2] - .015, z) * (not trousers)
    W["hips"] = 1 - th
    for sd, k in (("_L", L), ("_R", 1 - L)):
        W["thigh" + sd] = th * (1 - kn) * k; W["shin" + sd] = th * kn * (1 - an) * k; W["foot" + sd] = th * kn * an * k
    return W


def assign_weights(B, H, p):
    d = B.d; v = p.v; n = p.name; one = np.ones(len(v))
    if n in ("arm",): return
    if n in ("shirt", "collar", "placket", "", "pocket", "tie", "lanyard"): p.w = B.upper_weights(v)
    elif n == "strap":
        W = B.upper_weights(v); a = smoothstep(.115 + (.01 if B.F else .02), .150 + (.01 if B.F else .02), v[:, 1]); p.w = {k: x * (1 - a) for k, x in W.items()}; p.w["backpack"] = a
        # keep the strap off the swinging arm
        for sd in ("_L", "_R"):
            u = p.w["upperArm" + sd] * .75; p.w["upperArm" + sd] = p.w["upperArm" + sd] - u; p.w["shoulder" + sd] = p.w["shoulder" + sd] + u
    elif n == "bag": p.w = {"backpack": one}
    elif n in ("card", "clip"): p.w = {"card": one}
    elif n in ("belt", "buckle", "loop"): p.w = {"hips": one}
    elif n == "trousers": p.w = leg_weights(B, v, True)
    elif n in ("leg", "sock"): p.w = leg_weights(B, v)
    elif n in ("shoe", "sole", "lace"):
        t = smoothstep(d.ball_y + .022, d.ball_y - .018, v[:, 1]); L = v[:, 0] > 0
        p.w = {"foot_L": (1 - t) * L, "toe_L": t * L, "foot_R": (1 - t) * ~L, "toe_R": t * ~L}
    elif n == "skirt":
        z = v[:, 2]; a = (np.arctan2((v[:, 1] - .004) / .140, v[:, 0] / .181) / (2 * np.pi) * NCH) % NCH
        i0 = np.floor(a).astype(int) % NCH; fr = a - np.floor(a); fr = smoothstep(0, 1, fr)
        up = smoothstep(.905, .80, z); lo = smoothstep(.735, .645, z); p.w = {"hips": 1 - up}
        for i in range(NCH):
            c = np.where(i0 == i, 1 - fr, 0) + np.where((i0 + 1) % NCH == i, fr, 0)
            p.w[f"skirt{i}a"] = c * up * (1 - lo); p.w[f"skirt{i}b"] = c * up * lo
    else:                                                       # everything on the head, in head units
        q = (v - d.head_o) / d.k; x, y, z = q.T
        if n == "hairlong":
            t1 = smoothstep(2, -6, z); t2 = smoothstep(-5, -12, z); t3 = smoothstep(-13, -20, z)
            p.w = {"head": 1 - t1, "hair1": t1 * (1 - t2), "hair2": t1 * t2 * (1 - t3), "hair3": t1 * t2 * t3}
        elif n == "head":
            s = z - .35 * (y - 2); hd = smoothstep(-13.5, -8.0, s); ch = smoothstep(-15.5, -20.5, z) * (1 - hd)
            p.w = {"head": hd, "neck": 1 - hd - ch, "chest": ch}
            m = mirror(q); zu, zl, u = H.lids(m[:, 0]); near = sph(m, H.E, H.R)
            e = smoothstep(zu + .75, zu + .10, m[:, 2]) * (m[:, 2] > (zu * .55 + zl * .45)) * smoothstep(.62, .42, near) * (y < H.E[1]) * smoothstep(1.02, .80, np.abs((m[:, 0] - H.E[0]) / H.ew))
            p.w["head"] = p.w["head"] - e; p.w["eyelid_L"] = e * (x > 0); p.w["eyelid_R"] = e * (x < 0)
        elif n == "lash": p.w = {"eyelid_L": 1.0 * (x > 0), "eyelid_R": 1.0 * (x < 0)}
        else: p.w = {"head": one}


# ==============================================================================================
# 9. Animation: authored in armature space as global rotation deltas, solved and baked
# ==============================================================================================
S_ = lambda a: math.sin(2 * math.pi * a)
C_ = lambda a: math.cos(2 * math.pi * a)
def Rx(d): return rot('x', d)
def Ry(d): return rot('y', d)
def Rz(d): return rot('z', d)
MIR = np.diag([-1., 1, 1])


def keyed(x, X, Y, per=None):
    """Periodic or clamped monotone-ish cubic through keys."""
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    if per:
        X = np.r_[X[-2:] - per, X, X[:2] + per]; Y = np.r_[Y[-2:], Y, Y[:2]]
        x = x % per
    m = np.gradient(Y, X); i = int(np.clip(np.searchsorted(X, x, side='right') - 1, 0, len(X) - 2)); h = X[i + 1] - X[i]; t = np.clip((x - X[i]) / h, 0, 1)
    return (1 + 2 * t) * (1 - t) ** 2 * Y[i] + t * (1 - t) ** 2 * h * m[i] + t * t * (3 - 2 * t) * Y[i + 1] + t * t * (t - 1) * h * m[i + 1]


class Solver:
    def __init__(s, B, bn): s.B = B; s.d = B.d; s.bn = bn; s.order = list(bn); s.short = 0.0

    def fk(s, L, root):
        """L: bone -> rotation relative to the parent, in armature axes.  Returns {bone: (R, head)}."""
        G = {}
        for n in s.order:
            h, t, p = s.bn[n]; R = L.get(n, np.eye(3))
            if p is None: G[n] = (R, h + root)
            else:
                Rp, hp = G[p]; G[n] = (Rp @ R, hp + Rp @ (h - s.bn[p][0]))
        return G

    def leg(s, L, root, sd, ankle, Rfoot, toe, knee_out=4):
        """Two-bone IK for the ankle, then foot orientation and toe bend."""
        G = s.fk({k: v for k, v in L.items() if k == "hips"}, root); Rp, _ = G["hips"]
        H = G["thigh" + sd][1]; h0, k0, a0 = s.bn["thigh" + sd][0], s.bn["shin" + sd][0], s.bn["foot" + sd][0]
        l1, l2 = np.linalg.norm(k0 - h0), np.linalg.norm(a0 - k0); D = ankle - H; dist = np.linalg.norm(D); mx = (l1 + l2) * .9985
        s.short = max(s.short, dist - mx); dd = min(dist, mx); u = D / dist
        sg = 1 if sd == "_L" else -1; pole = Rp @ V(math.sin(math.radians(knee_out)) * sg, -1, 0); pole = unit(pole * .5 + (Rfoot @ V(0, -1, 0) * [1, 1, 0]) * .5)
        pole = unit(pole - (pole @ u) * u); ca = (l1 * l1 + dd * dd - l2 * l2) / (2 * l1 * dd); K = H + u * l1 * ca + pole * l1 * math.sqrt(max(0, 1 - ca * ca))
        A = H + u * dd
        def frame(a, b, f): z = unit(b - a); x = unit(np.cross(f, z)); return np.stack([x, np.cross(z, x), z], 1)
        f0 = V(0, -1, 0); hinge = unit(np.cross(u, pole)); fw = lambda z: np.cross(hinge, z)
        R1 = frame(H, K, np.cross(hinge, unit(K - H))) @ frame(h0, k0, f0).T; R2 = frame(K, A, np.cross(hinge, unit(A - K))) @ frame(k0, a0, f0).T
        L["thigh" + sd] = Rp.T @ R1; L["shin" + sd] = R1.T @ R2; L["foot" + sd] = R2.T @ Rfoot; L["toe" + sd] = Rx(toe)

    def arm(s, L, sd, down, swing, elbow, out=0, twist=0, hand=(0, 0), curl=0, clav=0, cswing=0):
        """down: degrees the arm hangs from the A-pose; swing: forward; elbow: flexion."""
        d = s.d; e = np.cross(d.ax, d.fr)
        R = {"shoulder": Ry(-clav) @ Rz(-cswing), "upperArm": Rx(-swing) @ Rz(out) @ Ry(down), "foreArm": axis_rot(e, math.radians(elbow))}
        R["foreArmTwist"] = axis_rot(d.ax, math.radians(twist * .55)); hx = axis_rot(d.ax, math.radians(twist))
        R["hand"] = hx @ axis_rot(e, math.radians(hand[1])) @ axis_rot(d.fr, -math.radians(hand[0]))
        for i, n in enumerate(("index", "middle", "ring", "pinky")):
            for j, a in enumerate((1.0, 1.1, .7)): R[f"{n}{j + 1}"] = axis_rot(d.fr, -math.radians(curl * a * (1 + .10 * i)))
        R["thumb1"] = axis_rot(d.fr, -math.radians(curl * .15)); R["thumb2"] = axis_rot(d.fr, -math.radians(curl * .3)); R["thumb3"] = axis_rot(d.fr, -math.radians(curl * .3))
        for k, M in R.items(): L[k + sd] = M if sd == "_L" else MIR @ M @ MIR


def gait(S, cfg, n, T, v):
    """In-place locomotion.  Contact points travel backwards at exactly v, so the feet cannot slide."""
    d = S.d; F = S.B.F; frames = []; st = cfg["stance"]
    ank = d.ankle; hp = V(0, d.heel_y + .008, 0); bp = V(.010, d.ball_y, .020); L0 = v * T
    def stance(ph):
        """ankle offset and pitch while on the ground; ph may run slightly outside [0, st]."""
        f = cfg["strike"] - v * ph * T; g = V(0, -f, 0)                                 # flat-foot frame on the ground
        t = ph / st; p = cfg["pitch0"] * (1 - smoothstep(0, cfg["flat"], t)); off = cfg["pitch1"] * smoothstep(cfg["heeloff"], 1.0, t) ** 1.15
        a = V(0, 0, ank[2]) + V(0, ank[1], 0)
        if off > 0 and p <= 1e-6:
            b = V(0, bp[1], bp[2]); return g + b + Rx(off) @ (a - b), off, off
        b = V(0, hp[1], 0); return g + b + Rx(-p) @ (a - b), -p, 0.0
    e = 1e-3
    A1, th1, _ = stance(st); V1 = (stance(st)[0] - stance(st - e)[0]) / e
    A0, th0, _ = stance(0); V0 = (stance(e)[0] - stance(0)[0]) / e
    def foot(ph):
        ph = ph % 1
        if ph <= st: return stance(ph)
        t = (ph - st) / (1 - st); D = 1 - st
        a = (1 + 2 * t) * (1 - t) ** 2 * A1 + t * (1 - t) ** 2 * D * V1 * cfg["vk"][0] + t * t * (3 - 2 * t) * A0 + t * t * (t - 1) * D * V0 * cfg["vk"][1]
        a = a + V(0, cfg["back"] * math.sin(math.pi * t) ** 2 * (1 - t), cfg["lift"] * math.sin(math.pi * t ** cfg["lift_s"]) ** 1.5)
        X, Y = cfg["swing_pitch"]; th = keyed(t, [0] + X + [1], [th1] + Y + [th0])
        return a, th, th1 * (1 - smoothstep(0, .35, t))
    for i in range(n + 1):
        ph = (i % n) / n; L = {}
        c = cfg; b2 = lambda o: C_(2 * (ph - o))
        root = V(-c["sway"] * S_(ph + c["sway_o"]) * -1, 0 + c["surge"] * S_(2 * ph), -c["drop"] + c["bob"] * -b2(c["low"]))
        yaw = c["yaw"] * C_(ph); roll = c["roll"] * S_(ph + c["sway_o"])
        L["hips"] = Rz(-yaw) @ Ry(roll) @ Rx(c["lean"] * .35)
        for sd, o in (("_L", 0), ("_R", .5)):
            a, th, toe = foot(ph + o); sg = 1 if sd == "_L" else -1
            a = a + V((ank[0] - c["narrow"]) * sg, 0, 0)
            S.leg(L, root, sd, a, Rz(sg * c["toeout"]) @ Rx(th), -toe)
        cy = c["chest_yaw"] * C_(ph - .02)
        L["spine"] = Rz(yaw * .5 + cy * .4) @ Ry(-roll * .6) @ Rx(c["lean"] * .35)
        L["chest"] = Rz(yaw * .5 + cy * .6) @ Ry(-roll * .55) @ Rx(c["lean"] * .30 + c["nod"] * b2(c["low"]))
        tot = cy + 0 * yaw
        L["neck"] = Rz(-tot * .5) @ Rx(-c["lean"] * .45 - c["nod"] * .6 * b2(c["low"] + .03)); L["head"] = Rz(-tot * .45) @ Ry(roll * .12) @ Rx(-c["lean"] * .45 - c["nod"] * .4 * b2(c["low"] + .06) + c["headpitch"])
        for sd, o in (("_L", .5), ("_R", 0)):
            sw = C_(ph + o - .02); sl = C_(ph + o - .07)
            S.arm(L, sd, c["armdown"] + 1.5 * sw * sw, c["arm0"] + c["armswing"] * sw, c["elbow"] + c["elbowswing"] * (sl + 1) / 2, out=c["armin"] * (sw + .4), twist=c["twist"],
                  hand=(c["hand"], -4 - 5 * C_(ph + o - .14)), curl=c["curl"], cswing=c["clav"] * sw, clav=c.get("shrug", 0))
        # secondary: hair, card, pack, blink
        L["card"] = Rx(c["cardx"] * (b2(c["low"] + .10) - .3) - c["lean"]) @ Ry(c["cardy"] * S_(ph + .1)); L["backpack"] = Rx(c["pack"] * b2(c["low"] + .08))
        if F:
            for k in range(3):
                lag = .06 + .05 * k
                L[f"hair{k + 1}"] = Rx(c["hairx"] * (.4 + .5 * k) * (b2(c["low"] + lag) * .7 + c["hairb"]) + (-c["lean"] * .1 if k == 0 else 0)) @ Ry(c["hairy"] * (.5 + .4 * k) * S_(ph + lag))
        frames.append((L, root))
    return frames


def walk_cfg(F):
    return dict(stance=.62, strike=.325 if F else .352, pitch0=19, flat=.16, heeloff=.50, pitch1=46, vk=(.55, .75), back=0, lift=.050, lift_s=.80,
                swing_pitch=([.28, .62], [30, -8]), sway=.016 if F else .012, sway_o=-.06, surge=.004, drop=.0345 if F else .034, bob=.0155 if F else .016, low=.06, yaw=6 if F else 4.5,
                roll=4.0 if F else 2.4, lean=2.5, narrow=.030 if F else .022, toeout=5 if F else 7, chest_yaw=6, nod=.8, headpitch=0,
                armdown=27 if F else 25.5, arm0=1, armswing=20 if F else 21, elbow=14, elbowswing=17, armin=5, twist=12, hand=4, curl=9, clav=3, cardx=4, cardy=3, pack=.7, hairx=2.2, hairb=0, hairy=1.6)


def run_cfg(F):
    return dict(stance=.30, strike=.235 if F else .27, pitch0=7, flat=.22, heeloff=.42, pitch1=52, vk=(.50, .35), back=.16, lift=.30, lift_s=.72,
                swing_pitch=([.22, .45, .75], [84, 62, 6]), sway=.008, sway_o=-.10, surge=.006, drop=.050 if F else .052, bob=.032, low=.15, yaw=8 if F else 7,
                roll=3.2 if F else 2.4, lean=11, narrow=.045 if F else .042, toeout=2, chest_yaw=11, nod=1.6, headpitch=1,
                armdown=19, arm0=-3, armswing=36, elbow=88, elbowswing=20, armin=14, twist=8, hand=4, curl=34, clav=5, shrug=1.5, cardx=11, cardy=7, pack=2.0, hairx=6, hairb=1.1, hairy=3.5)


def blink(t, times, dur=.17):
    b = 0
    for q in times:
        x = (t - q) / dur
        if 0 <= x <= 1: b = max(b, math.sin(math.pi * x ** .8) ** .8)
    return b


def lids_pose(S, L, amt):
    a = (39 if S.B.F else 33) * amt
    L["eyelid_L"] = Rx(a); L["eyelid_R"] = Rx(a)


def stand(S, ph, t, blinks):
    """Relaxed stance with breathing, weight shift and small looks.  Periodic in ph."""
    d, F = S.d, S.B.F; L = {}; br = S_(ph - .1); sh = S_(ph + .12)
    root = V(.010 + .012 * sh, .002 * C_(ph), -.0135 - .0025 * sh * sh + .0015 * br)
    L["hips"] = Rz(1.2 * S_(ph + .3) + 1.5) @ Ry(-(1.6 if F else 1.0) - 1.3 * sh) @ Rx(-.5)
    for sd, sg in (("_L", 1), ("_R", -1)):
        a = V((d.ankle[0] + (.006 if F else .022)) * sg, d.ankle[1] + (.0 if sg > 0 else -.022), d.ankle[2]); S.leg(L, root, sd, a, Rz(sg * (7 if F else 9)), 0, 7)
    L["spine"] = Ry((1.6 if F else 1.0) * .7 + .9 * sh) @ Rx(-.8 - .4 * br) @ Rz(-.8); L["chest"] = Ry(.6 + .7 * sh) @ Rx(.4 - 1.0 * br) @ Rz(-.9 - 1.2 * S_(ph + .3))
    lk = 5.0 * S_(ph + .55) + 2.2 * S_(2 * ph + .1)
    L["neck"] = Rz(lk * .4) @ Rx(1.2 + .5 * br) @ Ry(-.5 * sh); L["head"] = Rz(lk * .6) @ Rx(-.8 + 1.3 * S_(2 * ph + .35) + .3 * br) @ Ry(-1.0 * sh + 1.0)
    for sd, sg in (("_L", 1), ("_R", -1)):
        S.arm(L, sd, (33.5 if F else 33.0) - .7 * br, 1.0 + 1.0 * S_(ph + .2 * sg), 12 + 1.5 * br, out=4, twist=22, hand=(6, -3 + 1.5 * S_(ph + .3)), curl=11 + 2 * S_(ph + .1 * sg), clav=.9 * br)
    L["card"] = Rx(1.0 * br) @ Ry(1.2 * S_(ph + .05)); L["backpack"] = Rx(.3 * br)
    if F:
        for k in range(3): L[f"hair{k + 1}"] = Rz(-lk * .12) @ Rx(.5 * S_(2 * ph + .2 - .05 * k)) @ Ry(.8 * S_(ph - .05 * k))
    lids_pose(S, L, blink(t, blinks))
    return L, root


def slerp(A, Bm, t):
    a, b = Matrix(A.tolist()).to_quaternion(), Matrix(Bm.tolist()).to_quaternion()
    return np.array(a.slerp(b, t).to_matrix())


def wave_frames(S, n, T):
    d = S.d; out = []
    def frame(z, f): z = unit(z); x = unit(np.cross(f, z)); return np.stack([x, np.cross(z, x), z], 1)
    for i in range(n + 1):
        t = (i % n) / n * T; L, root = stand(S, (i % n) / n, t, (.38, 2.05))
        k = smoothstep(.08, .62, t) * (1 - smoothstep(1.88, 2.40, t)); kf = smoothstep(.20, .70, t) * (1 - smoothstep(1.80, 2.30, t))
        w = math.sin(2 * math.pi * (t - .62) / .42) * smoothstep(.55, .75, t) * (1 - smoothstep(1.70, 1.92, t))
        L["chest"] = L["chest"] @ Rz(2.5 * k) @ Ry(2.2 * k); L["neck"] = L["neck"] @ Ry(-2.5 * k); L["head"] = L["head"] @ Ry(-4.5 * k) @ Rx(-1.5 * k)
        L["shoulder_R"] = slerp(L["shoulder_R"], Ry(10) @ Rz(-4), k)
        G = S.fk(L, root); Rc = G["shoulder_R"][0]
        # target arm, right side, in chest-aligned axes
        ax0, fr, m = d.ax * [-1, 1, 1], d.fr, None
        up = unit(V(-.72, -.42, -.42)); fo = unit(V(-.20 - .30 * w, -.22, 1.0)); hd = unit(V(-.20 - .56 * math.sin(math.asin(np.clip(w, -1, 1)) - .35 * abs(w) * 0), -.20, 1.0))
        hinge = unit(np.cross(up, fo)); h0 = np.cross(ax0, fr)                                   # elbow hinge, rest and target
        Ru = np.stack([up, np.cross(hinge, up), hinge], 1) @ np.stack([ax0, np.cross(h0, ax0), h0], 1).T
        Rf = np.stack([fo, np.cross(hinge, fo), hinge], 1) @ np.stack([ax0, np.cross(h0, ax0), h0], 1).T
        pr = d.dn * [-1, 1, 1] * -1                                                                # palm normal at rest
        pn = V(.10, -1, .05); pn = unit(pn - (pn @ hd) * hd); Rh = np.stack([hd, np.cross(pn, hd), pn], 1) @ np.stack([ax0, np.cross(pr, ax0), pr], 1).T
        l_u, l_f, l_h = Rc.T @ Ru, Ru.T @ Rf, Rf.T @ Rh
        q = Matrix(l_h.tolist()).to_quaternion(); a = Vector(ax0.tolist()); tw = 2 * math.atan2(Vector((q.x, q.y, q.z)).dot(a), q.w)
        tw = (tw + math.pi) % (2 * math.pi) - math.pi
        L["upperArm_R"] = slerp(L["upperArm_R"], l_u, k); L["foreArm_R"] = slerp(L["foreArm_R"], l_f, kf); L["hand_R"] = slerp(L["hand_R"], l_h, kf)
        L["foreArmTwist_R"] = slerp(L["foreArmTwist_R"], axis_rot(ax0, tw * .6), kf)
        for n_ in ("index", "middle", "ring", "pinky"):
            for j in (1, 2, 3):
                a_ = {"index": 8, "middle": 9, "ring": 11, "pinky": 14}[n_] * (1.0, 1.0, .6)[j - 1]
                L[f"{n_}{j}_R"] = slerp(L[f"{n_}{j}_R"], MIR @ (axis_rot(np.cross(d.ax, d.fr), math.radians({"index": 5, "middle": 1, "ring": -3, "pinky": -8}[n_] * (j == 1))) @ axis_rot(d.fr, math.radians(a_))) @ MIR, kf)
        out.append((L, root))
    return out


# ---- skinning in numpy, used to fit the skirt and to verify the result ----
def skin(v, W, bn, G):
    out = np.zeros_like(v)
    for n, w in W.items():
        if w.any(): R, h = G[n]; out += w[:, None] * ((v - bn[n][0]) @ R.T + h)
    return out


def fit_skirt(S, frames, sk, wrap=True):
    """Open the skirt chains just enough that the cloth clears both legs in every frame."""
    B = S.B; ax = skirt_axes(B); n = len(frames) - 1; A = np.zeros((n, NCH, 2)); bn = S.bn; m = V(1, 1, 1)
    outer = sk.v[:, 2] < .75
    v = sk.v[outer]; W = {k: x[outer] for k, x in sk.w.items()}
    def pose(i):
        L, root = frames[i]
        for c in range(NCH):
            t = np.cross(V(0, 0, -1), ax[c][1])
            L[f"skirt{c}a"] = axis_rot(t, A[i, c, 0]); L[f"skirt{c}b"] = axis_rot(t, A[i, c, 1])
        return S.fk(L, root)
    def pen(i):
        G = pose(i); P = skin(v, W, bn, G); d = np.full(len(P), 9.)
        for sd in ("_L", "_R"):
            H, K, N_ = G["thigh" + sd][1], G["shin" + sd][1], G["foot" + sd][1]
            d = np.minimum(d, np.minimum(cap(P, H, K, .086, .060), cap(P, K, N_, .060, .036)))
        return np.maximum(0, .0085 - d)
    wa = np.stack([W[f"skirt{c}a"] + W[f"skirt{c}b"] for c in range(NCH)], 1); wb = np.stack([W[f"skirt{c}b"] for c in range(NCH)], 1)
    def push(g):
        for i in range(n):
            q = pen(i)
            if q.max() < 1e-4: continue
            for c in range(NCH):
                hi = v[:, 2] > .68
                a = (q * wa[:, c] * hi / np.maximum(.875 - v[:, 2], .06)).max(); b = (q * wb[:, c] * ~hi / np.maximum(.875 - v[:, 2], .06)).max()
                A[i, c, 0] += g * max(a, b * .75); A[i, c, 1] += g * b * .55
    for _ in range(14): push(1.0)
    A = np.minimum(A, 1.35)
    for _ in range(2):
        A = np.maximum(A, .66 * np.roll(A, 1, 1)); A = np.maximum(A, .66 * np.roll(A, -1, 1))
    k = np.array([1, 2, 3, 2, 1.]) / 9
    for _ in range(2 if n > 25 else 1): A = sum(w * np.roll(A, j - 2, 0) for j, w in enumerate(k))
    A[:, :, 1] -= .10 * (np.roll(A, 2, 0) - A)[:, :, 0]
    for _ in range(8): push(.8)
    A = sum(w * np.roll(A, j - 1, 0) for j, w in enumerate((.2, .6, .2)))
    for _ in range(4): push(.9)
    worst = max(pen(i).max() for i in range(n))
    for i in range(n): pose(i)
    for c in range(NCH):
        for q in "ab": frames[n][0][f"skirt{c}{q}"] = frames[0][0][f"skirt{c}{q}"]
    return worst - .0085, float(A.max())


# ==============================================================================================
# 10. Build, bake, export
# ==============================================================================================
def build(sex):
    t0 = time.time(); B = Body(sex); d = B.d; F = B.F
    tone = srgb(COLOR_SKIN_F if F else COLOR_SKIN_M)
    H, parts = head_parts(sex)
    hair, tie = (hair_f if F else hair_m)(H)
    parts += hair + ([tie] if tie else [])
    for p in parts: p.v = p.v * d.k + d.head_o
    f = B.shirt_solid
    for p in parts:
        if p.name == "hairlong":
            if len(p.t) > 400: push_out(f, p, .004); continue
            m = len(LOCK_U); c = Part(p.v.reshape(-1, m, 3)[:, 2:3].mean(1), np.zeros((0, 3), int), np.zeros((len(p.v) // m, 3)))   # whole rings move together
            c0 = c.v.copy(); push_out(f, c, .0145); p.v = p.v + np.repeat(c.v - c0, m, 0); p.n = vnormals(p.v, p.t)
    ztop = max(p.v[:, 2].max() for p in parts)
    a = arm_part(B, tone); parts += [a, a.mirrored()]
    parts += shirt_parts(B) + (sailor_collar(B) if F else polo_collar(B))
    if F:
        sk = skirt_part(B); parts.append(sk); L = leg_skin(B, tone); parts += L + [x.mirrored() for x in L]
    else: sk = None; parts += trouser_parts(B)
    sh = shoe_parts(B); parts += sh + [x.mirrored() for x in sh]
    bag, pb = backpack_parts(B); lan, pc = lanyard_parts(B); parts += bag + lan
    if F:                                                        # hair rests on top of the pack and collar
        pass
    parts = [p for p in parts if p is not None and len(p.t)]
    # exact contract height
    sc = HEIGHT[sex] / ztop
    for p in parts:
        if not p.w: assign_weights(B, H, p)
        lim_weights(p)
    bn = bones(B, {"bag": pb, "card": pc})
    print(f"[{sex}] geometry {time.time() - t0:.1f}s, scale {sc:.4f}, tris {sum(len(p.t) for p in parts)}")
    return B, H, parts, bn, sk, sc


def lim_weights(p, k=4):
    N = list(p.w); M = np.stack([np.asarray(p.w[n], float) for n in N], 1); M[M < .004] = 0
    if M.shape[1] > k:
        th = np.sort(M, 1)[:, -k][:, None]; M = np.where(M >= np.maximum(th, 1e-9), M, 0)
        extra = (M > 0).sum(1) > k
        for i in np.where(extra)[0]: o = np.argsort(-M[i])[k:]; M[i, o] = 0
    s = M.sum(1, keepdims=True); assert (s > .2).all(), (p.name, s.min())
    M /= s; p.w = {n: M[:, i] for i, n in enumerate(N) if M[:, i].any()}


MATS = {  # group -> (roughness, tintable colour carried by the material instead of the vertices)
    "SKIN": .56, "SKIN_BODY": .58, "EYES": .06, "HAIR": .56, "CLOTH": .86, "LEATHER": .38, "BACKPACK": .80}


def palette(F):
    return {"SKIN2": ("SKIN_BODY", "#ffffff"), "SKIN": ("SKIN", "#ffffff"), "EYES": ("EYES", "#ffffff"), "HAIR": ("HAIR", "#ffffff"),
            "SHIRT": ("CLOTH", COLOR_BLOUSE if F else COLOR_POLO), "NAVY": ("CLOTH", COLOR_NAVY), "STRIPE": ("CLOTH", COLOR_STRIPE), "SKIRT": ("CLOTH", COLOR_SKIRT), "TROUSERS": ("CLOTH", COLOR_TROUSERS),
            "SOCKS": ("CLOTH", COLOR_SOCKS), "LANYARD": ("CLOTH", COLOR_LANYARD), "CARD": ("CLOTH", COLOR_CARD), "CARDGREEN": ("CLOTH", COLOR_CARD_GREEN), "CARDSHADE": ("CLOTH", "#9db3a8"),
            "BUTTON": ("CLOTH", COLOR_BUTTON), "LASH": ("CLOTH", "#120d0c"), "BELT": ("LEATHER", COLOR_BELT), "METAL": ("LEATHER", COLOR_BUCKLE), "SHOES": ("LEATHER", COLOR_SHOES), "SOLE": ("LEATHER", COLOR_SOLE),
            "BAG": ("BACKPACK", COLOR_BACKPACK_F if F else COLOR_BACKPACK_M), "BAGTRIM": ("BACKPACK", COLOR_BACKPACK_TRIM)}


def image(name, a, jpg=True):
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h); b = np.ones((h, w, 4), 'f4'); b[..., :3] = a
    im.pixels.foreach_set(b.ravel()); im.update()
    import tempfile
    path = os.path.join(tempfile.gettempdir(), f"_{name}.{'jpg' if jpg else 'png'}"); im.filepath_raw = path; im.file_format = 'JPEG' if jpg else 'PNG'; im.save(quality=92)
    bpy.data.images.remove(im); im = bpy.data.images.load(path); im.name = name; im.pack(); os.remove(path); return im


def clips(S, sk):
    F = S.B.F; out = {}
    nw, nr = (28, 18) if F else (30, 20)
    out["Idle"] = [stand(S, i / 120, (i % 120) / FPS, (1.15, 3.25)) for i in range(121)]
    out["Walk"] = gait(S, walk_cfg(F), nw, nw / FPS, SPEED_WALK / S.scale)
    w_short = S.short; S.short = 0
    out["Run"] = gait(S, run_cfg(F), nr, nr / FPS, SPEED_RUN / S.scale)
    print(f"  leg over-reach walk {w_short * 1000:.1f} mm, run {S.short * 1000:.1f} mm")
    out["Wave"] = wave_frames(S, 75, 75 / FPS)
    if sk is not None:
        for k, fr in out.items():
            w, a = fit_skirt(S, fr, sk); print(f"  skirt {k}: worst clearance shortfall {w * 1000:.1f} mm, max open {math.degrees(a):.0f} deg")
    return out


def export(sex, path=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc_ = bpy.context.scene; sc_.render.fps = FPS
    B, H, parts, bn, sk, scale = build(sex); F = B.F; pal = palette(F)
    S = Solver(B, bn); S.scale = scale; C = clips(S, sk)
    # armature
    ar = bpy.data.armatures.new("StudentRig"); ob = bpy.data.objects.new("Student_" + sex.upper(), ar); sc_.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT')
    for n, (h, t, p) in bn.items():
        e = ar.edit_bones.new(n); e.head = h * scale; e.tail = t * scale
        z = V(0, -1, 0) if abs(unit(t - h)[1]) < .8 else V(0, 0, 1); e.align_roll(Vector(z.tolist()))
        if p: e.parent = ar.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    # materials
    tex = {"SKIN": image("skin", H.texture(COLOR_SKIN_F if F else COLOR_SKIN_M, COLOR_HAIR_F if F else COLOR_HAIR_M)),
           "EYES": image("eyes", eye_texture(F), False), "HAIR": image("hair", hair_texture(COLOR_HAIR_F if F else COLOR_HAIR_M))}
    mats = {}
    for m, ro in MATS.items():
        mt = bpy.data.materials.new(m); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes["Principled BSDF"]
        bs.inputs["Roughness"].default_value = ro; bs.inputs["Base Color"].default_value = (1, 1, 1, 1); bs.inputs["Metallic"].default_value = 0; mt.use_backface_culling = m in ("SKIN", "SKIN_BODY", "EYES")
        if m in tex:
            tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = tex[m]; nt.links.new(tx.outputs[0], bs.inputs["Base Color"])
        mats[m] = mt
    # one mesh, one primitive per material
    gi = {m: i for i, m in enumerate(MATS)}; o = 0; Vv, Nn, Uu, Cc, Tt, Mi = [], [], [], [], [], []; W = {}
    for p in parts:
        g, hx = pal[p.mat]; Vv.append(p.v * scale); Nn.append(p.n); Uu.append(p.uv); Cc.append(np.clip(p.col, 0, 1) * srgb(hx)); Tt.append(p.t + o); Mi += [gi[g]] * len(p.t)
        for k, w in p.w.items():
            j = np.where(w > 0)[0]; W.setdefault(k, []).append((j + o, w[j]))
        o += len(p.v)
    Vv, Nn, Uu, Cc, Tt = map(np.vstack, (Vv, Nn, Uu, Cc, Tt)); assert np.isfinite(Vv).all() and np.isfinite(Nn).all() and np.isfinite(Cc).all()
    ar2 = np.linalg.norm(np.cross(Vv[Tt[:, 1]] - Vv[Tt[:, 0]], Vv[Tt[:, 2]] - Vv[Tt[:, 0]]), axis=1); ok = ar2 > 1e-10; Tt = Tt[ok]; Mi = np.array(Mi)[ok]
    _, u1 = np.unique(np.sort(Tt, 1), axis=0, return_index=True); u1 = np.sort(u1); Tt, Mi = Tt[u1], Mi[u1]
    me = bpy.data.meshes.new("Student"); me.vertices.add(len(Vv)); me.vertices.foreach_set("co", Vv.ravel())
    me.loops.add(len(Tt) * 3); me.loops.foreach_set("vertex_index", Tt.ravel().astype('i4')); me.polygons.add(len(Tt)); me.polygons.foreach_set("loop_start", np.arange(0, len(Tt) * 3, 3, dtype='i4'))
    for m in MATS: me.materials.append(mats[m])
    me.polygons.foreach_set("material_index", Mi.astype('i4')); me.update(calc_edges=True)
    uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", Uu[Tt.ravel()].ravel().astype('f4'))
    ca = me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set("color", np.c_[Cc, np.ones(len(Cc))].ravel().astype('f4')); me.color_attributes.active_color = ca
    me.polygons.foreach_set("use_smooth", np.ones(len(Tt), bool)); me.normals_split_custom_set_from_vertices(unit(Nn).tolist())
    mo = bpy.data.objects.new("Student_Mesh", me); sc_.collection.objects.link(mo); mo.parent = ob
    for k, L in W.items():
        vg = mo.vertex_groups.new(name=k)
        for j, w in L:
            for a, b in zip(j.tolist(), w.tolist()): vg.add([a], b, 'REPLACE')
    mod = mo.modifiers.new("Armature", 'ARMATURE'); mod.object = ob
    # bake clips
    ob.animation_data_create(); rest = {b.name: np.array(b.matrix_local)[:3, :3] for b in ar.bones}
    for pb in ob.pose.bones: pb.rotation_mode = 'QUATERNION'
    for name, fr in C.items():
        act = bpy.data.actions.new(name); act.use_fake_user = True; ob.animation_data.action = act; n = len(fr); X = np.arange(n, dtype=float)
        for b in bn:
            Rr = rest[b]; Q = []; last = None
            for L, root in fr:
                q = Matrix((Rr.T @ L.get(b, np.eye(3)) @ Rr).tolist()).to_quaternion()
                if last is not None and q.dot(last) < 0: q.negate()
                last = q; Q.append(tuple(q))
            Q = np.array(Q)
            chans = [(f'pose.bones["{b}"].rotation_quaternion', Q)]
            if b == "hips": chans.append((f'pose.bones["{b}"].location', np.array([Rr.T @ (root * scale) for _, root in fr])))
            for dp, Y in chans:
                for i in range(Y.shape[1]):
                    fc = act.fcurve_ensure_for_datablock(ob, dp, index=i); fc.keyframe_points.add(n)
                    fc.keyframe_points.foreach_set("co", np.stack([X, Y[:, i]], 1).ravel()); fc.keyframe_points.foreach_set("interpolation", np.ones(n, 'i4')); fc.update()
    ob.animation_data.action = bpy.data.actions["Idle"]
    path = path or os.path.join(ROOT, "public", "models", f"student_{sex}.glb"); os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=False, export_texcoords=True, export_normals=True, export_tangents=False, export_vertex_color='ACTIVE',
                              export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_frame_step=1, export_optimize_animation_size=True, export_skins=True, export_influence_nb=4,
                              export_all_influences=False, export_def_bones=False, export_morph=False, export_image_format='AUTO', export_draco_mesh_compression_enable=False, export_reset_pose_bones=True,
                              export_anim_single_armature=True, export_cameras=False, export_lights=False)
    print(f"[{sex}] wrote {path}: {len(Tt)} tris, {len(Vv)} verts, {os.path.getsize(path) / 1e6:.2f} MB")
    return S, C, parts


if __name__ == "__main__":
    who = sys.argv[1] if len(sys.argv) > 1 else "all"
    for s_ in (("f", "m") if who == "all" else (who,)): export(s_)

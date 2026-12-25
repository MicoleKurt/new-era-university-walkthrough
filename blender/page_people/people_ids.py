"""Last step for the page files: takes the old ribbon and card off everybody who wears one and hangs a real one on every student.

    python people_ids.py FROM_DIR TO_DIR [file names without .glb]

Works on the finished files, so nothing else in them changes. From photographs of the NEU Fair, April 2026: a narrow black ribbon with a small
white print every 6 cm, a V to the upper belly, a doubled tail, a metal hook, and an upright bank card (54 x 85.6 mm) in a clear holder at the
navel, white with a navy, wing-like header and a navy corner. One student still has the wide blue ribbon of 2024 with its black buckle.
Estimates: every word on the card, the place of the seal, and the letters on the black ribbon. No name or number of anybody is on it.
The card has a joint of its own: it hangs plumb from the hook, rests on whatever is below it and swings a little.
"""
import io, json, math, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.spatial import cKDTree

SEAL = os.environ.get("NEU_SEAL", os.path.join(os.path.dirname(os.path.abspath(__file__)), "seal.png"))
FONT = "/usr/share/fonts/opentype/inter/Inter-{}.otf"
WHO = {"student_f": ["f1"], "student_m": ["m1"], "people_f_1": ["f2", "f3", "f4", "f5"], "people_f_2": ["f6", "f9"], "people_m_1": ["m2", "m3", "m4", "m5"], "people_m_2": ["m6"], "people_m_3": ["m11"]}
STAFF = {"f9", "m11"}
KINDS = dict(black=dict(wide=15, part=62, parts=1, buckle=False), blue=dict(wide=20, part=100, parts=2, buckle=True))      # millimetres; part: length of ribbon in one row of the picture
STYLE = {"m3": "blue"}
HOLDER, CARD, HOOK = (60, 102), (54, 85.6), 26
SPOTS = dict(front=(742, 126, 186, 312), back=(934, 126, 88, 148), strip=(450, 293, 286, 62), gap=6)                # places in the picture of 1024 pixels
WHITE = (780 / 1024, 66 / 1024)
OLD = (448, 290, 100, 156), (740, 4, 276, 14)                                                                       # where the old card and ribbon were
CT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
V = lambda *a: np.array(a, float)
unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
lin = lambda h: np.array([(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))])


# ---- the file
class Glb:
    def __init__(s, path):
        b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; s.j = json.loads(b[20:20 + n]); s.bin = b[28 + n:]
        s.data = [s.bin[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in s.j["bufferViews"]]
        s.node = {x.get("name"): i for i, x in enumerate(s.j["nodes"])}
    def raw(s, i):
        a = s.j["accessors"][i]; v = s.j["bufferViews"][a["bufferView"]]; t = np.dtype(CT[a["componentType"]]); k = NC[a["type"]]; w = t.itemsize * k; st = v.get("byteStride") or w; b = np.frombuffer(s.data[a["bufferView"]], "u1")
        o = a.get("byteOffset", 0); r = np.stack([b[o + q:o + q + st * (a["count"] - 1) + 1:st] for q in range(w)], 1); return np.ascontiguousarray(r).view(t).reshape(a["count"], k)
    def acc(s, i): a = s.j["accessors"][i]; r = s.raw(i).astype(float); return r / {5120: 127, 5121: 255, 5122: 32767, 5123: 65535}[a["componentType"]] if a.get("normalized") else r
    def view(s, b, **k): s.data.append(b); s.j["bufferViews"].append(dict(buffer=0, byteLength=len(b), **k)); return len(s.data) - 1
    def add(s, a, kind, norm=False, target=None, span=False):
        a = np.ascontiguousarray(a); a = a.reshape(len(a), -1); w = a.itemsize * a.shape[1]; pad = -w % 4 if target == 34962 else 0; r = np.zeros((len(a), w + pad), "u1"); r[:, :w] = a.view("u1").reshape(len(a), -1)
        d = dict(bufferView=s.view(r.tobytes(), **({"target": target} if target else {}), **({"byteStride": w + pad} if target == 34962 else {})), componentType={"int8": 5120, "uint8": 5121, "int16": 5122, "uint16": 5123, "uint32": 5125, "float32": 5126}[a.dtype.name], count=len(a), type=kind)
        if norm: d["normalized"] = True
        if span: d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
        s.j["accessors"].append(d); return len(s.j["accessors"]) - 1
    def prims(s, name): return s.j["meshes"][s.j["nodes"][s.node[name]]["mesh"]]["primitives"]
    def called(s, p): return s.j["materials"][p["material"]]["name"]
    def read(s, p): a = p["attributes"]; return dict(P=s.acc(a["POSITION"]), N=s.acc(a["NORMAL"]), U=s.acc(a["TEXCOORD_0"]), C=s.acc(a["COLOR_0"]), J=s.raw(a["JOINTS_0"]).astype(int), W=s.acc(a["WEIGHTS_0"]), T=s.raw(p["indices"]).reshape(-1, 3).astype(int))
    def slot(s, m): return s.j["images"][s.j["textures"][s.j["materials"][m]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["extensions"]["EXT_texture_webp"]["source"]]
    def image(s, m): return Image.open(io.BytesIO(s.data[s.slot(m)["bufferView"]]))
    def put_image(s, m, im, q): b = io.BytesIO(); im.save(b, "WEBP", quality=q, method=6, exact=True, alpha_quality=95); s.slot(m)["bufferView"] = s.view(b.getvalue())
    def material(s, name, im, rough, q):
        i = next((i for i, m in enumerate(s.j["materials"]) if m["name"] == name), None)
        if i is None: s.j["images"].append(dict(bufferView=0, mimeType="image/webp")); s.j["textures"].append(dict(sampler=0, extensions={"EXT_texture_webp": dict(source=len(s.j["images"]) - 1)})); s.j["materials"].append(dict(name=name, doubleSided=True, pbrMetallicRoughness=dict(metallicFactor=0, baseColorTexture=dict(index=len(s.j["textures"]) - 1)))); i = len(s.j["materials"]) - 1
        s.put_image(i, im, q); s.j["materials"][i]["pbrMetallicRoughness"]["roughnessFactor"] = rough; return i
    def prim(s, d, material):
        A = 34962; W = np.round(d["W"] * 255).astype(int); W[np.arange(len(W)), W.argmax(1)] += 255 - W.sum(1); J = np.where(W > 0, d["J"], 0)
        at = dict(POSITION=s.add(d["P"].astype("f4"), "VEC3", target=A, span=True), NORMAL=s.add(np.round(unit(d["N"]) * 127).astype("i1"), "VEC3", True, A), TEXCOORD_0=s.add(np.round(np.clip(d["U"], 0, 1) * 65535).astype("u2"), "VEC2", True, A), COLOR_0=s.add(np.round(np.clip(d["C"], 0, 1) * 65535).astype("u2"), "VEC4", True, A), JOINTS_0=s.add(J.astype("u1"), "VEC4", target=A), WEIGHTS_0=s.add(W.astype("u1"), "VEC4", True, A))
        return dict(attributes=at, indices=s.add(d["T"].ravel().astype("u2" if len(d["P"]) < 65535 else "u4"), "SCALAR", target=34963), material=material)
    def write(s, path):
        """Only what is still in use goes into the file."""
        ps = [p for m in s.j["meshes"] for p in m["primitives"]]; sm = [q for a in s.j["animations"] for q in a["samplers"]]; used = sorted({i for p in ps for i in (*p["attributes"].values(), p["indices"])} | {k["inverseBindMatrices"] for k in s.j["skins"]} | {i for q in sm for i in (q["input"], q["output"])}); no = {a: i for i, a in enumerate(used)}; s.j["accessors"] = [s.j["accessors"][a] for a in used]; seen = set()
        for p in ps:
            if id(p) not in seen: seen.add(id(p)); p["attributes"] = {k: no[v] for k, v in p["attributes"].items()}; p["indices"] = no[p["indices"]]
        for k in s.j["skins"]: k["inverseBindMatrices"] = no[k["inverseBindMatrices"]]
        for q in sm: q["input"], q["output"] = no[q["input"]], no[q["output"]]
        holders = s.j["accessors"] + s.j["images"]; vs = sorted({h["bufferView"] for h in holders}); nv = {v: i for i, v in enumerate(vs)}; out = bytearray(); views = []
        for v in vs: out += b"\0" * (-len(out) % 4); views.append({**s.j["bufferViews"][v], "byteOffset": len(out), "byteLength": len(s.data[v])}); out += s.data[v]
        for h in holders: h["bufferView"] = nv[h["bufferView"]]
        out += b"\0" * (-len(out) % 4); s.j["bufferViews"] = views; s.j["buffers"] = [dict(byteLength=len(out))]; t = json.dumps(s.j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4)
        open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(t) + len(out)) + struct.pack("<II", len(t), 0x4E4F534A) + t + struct.pack("<II", len(out), 0x004E4942) + bytes(out)); return 28 + len(t) + len(out)


# ---- movement
def turn(q): x, y, z, w = np.moveaxis(q, -1, 0); return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def quat(R):
    out = np.zeros((len(R), 4))
    for i, m in enumerate(R):
        a, b, c = m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]; p, q, r = m[0, 1] + m[1, 0], m[0, 2] + m[2, 0], m[1, 2] + m[2, 1]; x, y, z = np.diag(m); k = np.argmax((x - y - z, y - x - z, z - x - y, x + y + z))
        out[i] = unit(V(*[(1 + x - y - z, p, q, a), (p, 1 + y - x - z, r, b), (q, r, 1 + z - x - y, c), (a, b, c, 1 + x + y + z)][k])); out[i] *= -1 if i and out[i] @ out[i - 1] < 0 else 1
    return out


class Rig:
    def __init__(s, g):
        s.g = g; n = g.j["nodes"]; k = g.j["skins"][0]; s.par = {c: i for i, x in enumerate(n) for c in x.get("children", ())}; s.j = list(k["joints"]); s.names = [n[i]["name"] for i in s.j]; s.inv = g.acc(k["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1); s.rest = -s.inv[:, :3, 3]; s.clips = {a["name"]: s.poses(a) for a in g.j["animations"]}
    def poses(s, a):
        """Times, places of every joint, and the matrices that move its vertices."""
        g = s.g; t = max((g.acc(q["input"])[:, 0] for q in a["samplers"]), key=len); rot, tr, M = {}, {}, {}
        for c in a["channels"]: q = a["samplers"][c["sampler"]]; ti, o = g.acc(q["input"])[:, 0], g.acc(q["output"]); (rot if c["target"]["path"] == "rotation" else tr)[c["target"]["node"]] = np.stack([np.interp(t, ti, o[:, k]) for k in range(o.shape[1])], 1)
        def world(i):
            if i not in M: x = g.j["nodes"][i]; L = np.tile(np.eye(4), (len(t), 1, 1)); L[:, :3, :3] = turn(unit(rot[i])) if i in rot else turn(V(*x.get("rotation", (0, 0, 0, 1)))); L[:, :3, 3] = tr[i] if i in tr else x.get("translation", (0, 0, 0)); M[i] = world(s.par[i]) @ L if s.par.get(i) in s.j else L
            return M[i]
        B = np.stack([world(i) for i in s.j], 1); return t, B, B @ s.inv


def skin(P, J, W, S): return np.einsum("vk,vkij,vj->vi", W, S[J][:, :, :3], np.c_[P, np.ones(len(P))])


# ---- pictures
def fit(d, box_, text, kind, fill):
    """Writes as large as the box allows."""
    x0, y0, x1, y1 = box_; f = lambda n: ImageFont.truetype(FONT.format(kind), n); b = d.textbbox((0, 0), text, font=f(300)); f = f(int(300 * min((x1 - x0) / (b[2] - b[0]), (y1 - y0) / (b[3] - b[1])))); b = d.textbbox((0, 0), text, font=f); d.text(((x0 + x1 - b[2] - b[0]) / 2, (y0 + y1 - b[3] - b[1]) / 2), text, font=f, fill=fill)


def sealed(c, at, n): s = Image.open(SEAL).convert("RGB").resize((n, n), Image.LANCZOS); m = Image.new("L", (n * 4, n * 4), 0); ImageDraw.Draw(m).ellipse((4, 4, n * 4 - 5, n * 4 - 5), fill=255); c.paste(s, at, m.resize((n, n), Image.LANCZOS))


def holder(c):
    """The card in clear vinyl over a white shirt, 10 pixels to the millimetre: a pale rim with a bright edge and a slot for the hook."""
    w, h = HOLDER[0] * 10, HOLDER[1] * 10; im = Image.new("RGB", (w, h), "#ccd4d8"); d = ImageDraw.Draw(im); d.rectangle((0, 0, w - 1, h - 1), outline="#9fabb1", width=5); d.rectangle((7, 7, w - 8, h - 8), outline="#f0f4f5", width=8); d.rounded_rectangle((w / 2 - 75, 36, w / 2 + 75, 78), 20, fill="#87929a", outline="#f2f5f6", width=6); im.paste(c, ((w - c.width) // 2, h - c.height - 32))
    g = Image.new("L", im.size, 0); ImageDraw.Draw(g).polygon([(400, 120), (480, 120), (190, 1010), (110, 1010)], fill=20); im.paste("#ffffff", (0, 0, w, h), g.filter(ImageFilter.GaussianBlur(10))); return im


def front(face, staff):
    w, h = int(CARD[0] * 10), int(CARD[1] * 10); navy = "#1c2a55"; c = Image.new("RGB", (w * 2, h * 2), "#fafbfa"); d = ImageDraw.Draw(c); s = lambda *p: [(x * 2, y * 2) for x, y in p]
    a = np.linspace(0, 1, 40); wing = [(x * w, 292 - 118 * x - 34 * math.sin(math.pi * x)) for x in a]; d.polygon(s((0, 0), (w, 0), *[(x, y + 13) for x, y in wing[::-1]]), fill="#c9ccd4"); d.polygon(s((0, 0), (w, 0), *wing[::-1]), fill=navy); d.polygon(s((w, h - 260), (w, h), (w - 400, h)), fill="#5c7ea6"); d.polygon(s((w, h - 215), (w, h), (w - 330, h)), fill=navy); c = c.resize((w, h), Image.LANCZOS); d = ImageDraw.Draw(c)
    sealed(c, (16, 18), 152); fit(d, (182, 28, 520, 88), "NEW ERA", "Black", "#ffffff"); fit(d, (182, 102, 520, 146), "UNIVERSITY", "ExtraBold", "#ffffff"); fw, fh = 250, 293; x, y = w - fw - 38, 262; d.rectangle((x - 8, y - 8, x + fw + 7, y + fh + 7), fill="#ffffff", outline="#1c2a55", width=4); c.paste(face.resize((fw, fh), Image.LANCZOS), (x, y))
    d.rectangle((36, 352, 206, 366), fill="#c22f35"); fit(d, (36, 384, 206, 424), "QUEZON", "Bold", "#c22f35"); fit(d, (36, 436, 140, 476), "CITY", "Bold", "#c22f35"); fit(d, (36, 590, 410, 652), "FACULTY" if staff else "STUDENT", "Black", navy)
    for y, n in ((676, 300), (708, 220)): d.rounded_rectangle((36, y, 36 + n, y + 13), 6, fill="#8a93a6")                 # where name and course would stand
    return holder(c)


def back():
    w, h = int(CARD[0] * 10), int(CARD[1] * 10); c = Image.new("RGB", (w, h), "#f6f7f5"); d = ImageDraw.Draw(c); d.rectangle((0, 0, w, 88), fill="#1c2a55"); fit(d, (30, 24, w - 30, 64), "NEW ERA UNIVERSITY", "ExtraBold", "#ffffff")
    for i, n in enumerate((440, 400, 430, 330, 440, 410, 380, 240)): d.rectangle((50, 150 + i * 56, 50 + n, 162 + i * 56), fill="#8a93a0")
    r = np.random.default_rng(7); x = 70
    while x < w - 80: n = int(r.choice([5, 5, 10, 15])); d.rectangle((x, 670, x + n - 1, 800), fill="#1a1c20"); x += n + int(r.choice([5, 8, 12]))
    return holder(c)


def strip(style):
    """The rows of one ribbon, 20 pixels to the millimetre."""
    k = KINDS[style]; n = k["part"] * k["parts"]; im = Image.new("RGB", (n * 20, k["wide"] * 20), "#17181b" if style == "black" else "#2440ae"); d = ImageDraw.Draw(im); [d.rectangle((0, y, im.width, y + 9), fill="#26282d" if style == "black" else "#3955c4") for y in (8, im.height - 18)]
    if style == "black": fit(d, (320, 48, 920, 138), "NEW ERA", "Black", "#f1f2f4"); fit(d, (320, 156, 920, 246), "UNIVERSITY", "Black", "#f1f2f4")
    else: fit(d, (120, 100, n * 20 - 200, 300), "NEW ERA UNIVERSITY", "Black", "#f4f6fc")
    return [im.crop((k["part"] * 20 * i, 0, k["part"] * 20 * (i + 1), im.height)) for i in range(k["parts"])]


def view(parts, y0, y1, w=290, h=340, side=0.0, ss=2, ground=(.97, .97, .96)):
    """A plain look at a person, `side` in radians, as on the photograph of a card or for checking."""
    W, H = w * ss, h * ss; sc = H / (y1 - y0); Z = np.full((H, W), -9.); C = np.zeros((H, W, 3)); C[:] = ground; L = unit(V(-.35, .45, .85)); ca, sa = math.cos(side), math.sin(side); R = np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]])
    for P, N, U, K, T, im, cut in parts:
        P, N = P @ R.T, N @ R.T; A = np.asarray(im.convert("RGBA"), float) / 255 if im is not None else None; x = P[:, 0] * sc + W / 2; y = (y1 - P[:, 1]) * sc; q = P[T][:, :, 1]; keep = (q.max(1) > y0) & (q.min(1) < y1); shade = .74 + .32 * np.clip(N @ L, 0, 1); K = np.where(K <= .0031308, K * 12.92, 1.055 * np.maximum(K, 1e-9) ** (1 / 2.4) - .055)
        for t in T[keep]:
            ax, ay = x[t], y[t]; a0, a1, b0, b1 = max(int(ax.min()), 0), min(int(ax.max()) + 2, W), max(int(ay.min()), 0), min(int(ay.max()) + 2, H); den = (ay[1] - ay[2]) * (ax[0] - ax[2]) + (ax[2] - ax[1]) * (ay[0] - ay[2])
            if a0 >= a1 or b0 >= b1 or abs(den) < 1e-9: continue
            X, Y = np.meshgrid(np.arange(a0, a1) + .5, np.arange(b0, b1) + .5); u = ((ay[1] - ay[2]) * (X - ax[2]) + (ax[2] - ax[1]) * (Y - ay[2])) / den; v = ((ay[2] - ay[0]) * (X - ax[2]) + (ax[0] - ax[2]) * (Y - ay[2])) / den; B = np.stack([u, v, 1 - u - v], -1); z = B @ P[t, 2]; ok = (B >= -1e-4).all(-1) & (z > Z[b0:b1, a0:a1])
            if not ok.any(): continue
            B = B[ok]; c = B @ K[t]; f = np.ones(len(c), bool)
            if A is not None: q = np.clip(B @ U[t], 0, .9999); px = A[(q[:, 1] * A.shape[0]).astype(int), (q[:, 0] * A.shape[1]).astype(int)]; c = c * px[:, :3]; f = px[:, 3] > .38 if cut else f
            iy, ix = np.where(ok); iy += b0; ix += a0; C[iy[f], ix[f]] = (c * (B @ shade[t])[:, None])[f]; Z[iy[f], ix[f]] = z[ok][f]
    return Image.fromarray((np.clip(C, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS)


# ---- shape
class Height:
    """How far forward clothes reach at a place seen from the front."""
    def __init__(s, P, T, st=.0025):
        s.st, s.o, s.n = st, V(-.24, P[:, 1].max() - 1.05), np.array([int(.48 / st), int(1.1 / st)]); s.z = np.full(s.n, -9.)
        for t in P[T]:
            q = (t[:, :2] - s.o) / st; lo = np.maximum(np.floor(q.min(0)).astype(int), 0); hi = np.minimum(np.ceil(q.max(0)).astype(int) + 1, s.n); d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
            if (lo >= hi).any() or abs(d) < 1e-9: continue
            X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]), indexing="ij"); u = ((q[1, 1] - q[2, 1]) * (X - q[2, 0]) + (q[2, 0] - q[1, 0]) * (Y - q[2, 1])) / d; v = ((q[2, 1] - q[0, 1]) * (X - q[2, 0]) + (q[0, 0] - q[2, 0]) * (Y - q[2, 1])) / d; w = 1 - u - v; z = u * t[0, 2] + v * t[1, 2] + w * t[2, 2]; ok = (u > -.03) & (v > -.03) & (w > -.03); W = s.z[lo[0]:hi[0], lo[1]:hi[1]]; W[ok] = np.maximum(W[ok], z[ok])
    def __call__(s, x, y): i = np.clip(np.round((np.stack(np.broadcast_arrays(x, y), -1) - s.o) / s.st).astype(int), 0, s.n - 1); return s.z[i[..., 0], i[..., 1]]


def taut(l, z):
    """The line of a tight ribbon over the points (l, z): it bridges every hollow."""
    h = []
    for p in zip(l[z > -5], z[z > -5]):
        while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) >= 0: h.pop()
        h.append(p)
    h = np.array(h); return np.interp(l, h[:, 0], h[:, 1])


class Pieces:
    def __init__(s): s.q = []
    def add(s, kind, P, T, U=None, colour="#ffffff", rigid=False):
        """Flat faces with their own corners. kind: strip, solid or card."""
        T = np.asarray(T); T = T if T.shape[1] == 3 else np.r_[T[:, [0, 1, 2]], T[:, [0, 2, 3]]]; P = np.asarray(P, float)[T].reshape(-1, 3); U = np.asarray(U, float)[T].reshape(-1, 2) if U is not None else np.tile(WHITE, (len(P), 1)); n = unit(np.repeat(np.cross(P[1::3] - P[0::3], P[2::3] - P[0::3]), 3, 0)); _, i, T = np.unique(np.round(np.c_[P * 1e5, U * 1e5, n * 20]).astype(int), axis=0, return_index=True, return_inverse=True); P, U, n = P[i], U[i], n[i]; s.q.append(dict(kind=kind, P=P, N=n, U=U, T=T.reshape(-1, 3), C=np.tile(np.r_[lin(colour), 1], (len(P), 1)), rigid=rigid))


def box(w, h, d, b=0.0):
    x, y, z = w / 2, h / 2, d / 2; return np.array([(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x + b, -y + b, z), (x - b, -y + b, z), (x - b, y - b, z), (-x + b, y - b, z)]), np.array([(4, 5, 6, 7), (1, 0, 3, 2), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def ring(rx, ry, t, n=12):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); b = np.arange(4) * np.pi / 2 + np.pi / 4; v = np.array([((rx + t * math.cos(q)) * math.cos(p), (ry + t * math.cos(q)) * math.sin(p), t * math.sin(q)) for p in a for q in b]); i = np.arange(n * 4).reshape(n, 4); j = np.roll(i, -1, 0); return v, np.stack([i, j, np.roll(j, -1, 1), np.roll(i, -1, 1)], 2).reshape(-1, 4)


def edges(H, top, low, hw):
    """Both edges of a ribbon from the collar to the meeting place, lying on the clothes and drawn tight, and the distance along it."""
    t = np.linspace(0, 1, 90); x, y = (top[i] + (low[i] - top[i]) * t for i in (0, 1)); d = unit(V(low[0] - top[0], low[1] - top[1])); s = V(-d[1], d[0]) * (1 if d[1] < 0 else -1); l = t * math.hypot(low[0] - top[0], low[1] - top[1]); Z = [H(x + s[0] * hw * e, y + s[1] * hw * e) for e in (-1.15, -.6, 0, .6, 1.15)]
    a, b = taut(l, np.maximum(Z[0], Z[1])), taut(l, np.maximum(Z[3], Z[4])); lack = np.maximum(taut(l, Z[2]) - (a + b) / 2, 0); a, b = a + lack, b + lack; k = np.maximum(a, b) - 1.2 * hw; a, b = (np.maximum(q, k) + .0022 for q in (a, b)); E = np.stack([np.stack([x + s[0] * hw * e, y + s[1] * hw * e, z], 1) for e, z in ((-1, a), (1, b))]); return E, np.r_[0, np.cumsum(np.linalg.norm(np.diff(E.mean(0), axis=0), axis=1))]


def outfit(H, collar, top, m, style, spots, size, far):
    """Everything from the collar to the card. top: x and y where the ribbon leaves the collar, y where both meet. m: metres to one millimetre on this person."""
    k = KINDS[style]; out = Pieces(); part, hw = k["part"] * m, k["wide"] / 2 * m; tx, ty, jy = top; x_, y_, w_, h_ = spots["strip"]; place = lambda u, name: (lambda x, y, w, h: np.stack([(x + .5 + u[:, 0] * (w - 1)) / size[name][0], (y + .5 + (1 - u[:, 1]) * (h - 1)) / size[name][1]], 1))(*spots[name])
    on = lambda l, v, row: np.stack([(x_ + .5 + np.asarray(l) * (w_ - 1)) / size["strip"][0], (y_ + row * (h_ + spots["gap"]) + .5 + np.asarray(v) * (h_ - 1)) / size["strip"][1]], 1); plain = on(np.full(8, .01), np.full(8, .5), 0); tops = []
    for sg in (-1, 1):                                       # seen from the front the print runs down on the left and up on the right
        E, arc = edges(H, (sg * tx, ty), (sg * hw * .55, jy), hw); E[..., 2] += .0011 * (sg > 0); cz = collar(E[..., 0], E[..., 1]); cz = np.where(cz > H(E[..., 0], E[..., 1]) + .0004, cz, -9); hid = np.where((cz > -5).any(0))[0]; first = hid[-1] if len(hid) else 0; E[..., 2] = np.where(cz > -5, np.minimum(E[..., 2], cz - .0022), E[..., 2]); first = max(0, first - int(.014 / arc[-1] * 89)); E, arc = E[:, first:], arc[first:] - arc[first]; L = arc[-1]          # it comes out from under the collar
        tops.append(E[:, -1, 2].max()); s = arc if sg < 0 else L - arc; cuts = np.arange(0, L, part); cuts = np.unique(np.r_[np.linspace(0, L, 5 if far else 16), cuts if sg < 0 else L - cuts])
        for a, b in zip(cuts[:-1], cuts[1:]):
            if b - a < 2e-4: continue
            p = [np.array([np.interp(q, arc, E[e][:, i]) for i in range(3)]) for q in (a, b) for e in (0, 1)]; u = np.array([a, a, b, b]) if sg < 0 else L - np.array([a, a, b, b]); row = int(u.mean() / part); z = V(0, 0, .55 * m); out.add("strip", np.array(p) + z, [(0, 2, 3, 1)], on(np.clip(u / part - row, 0, 1), [1, 0, 1, 0] if sg < 0 else [0, 1, 0, 1], row % k["parts"]))
            if not far: q = np.r_[np.array(p) + z, np.array(p) - z]; out.add("strip", q, [(4, 6, 2, 0), (1, 3, 7, 5)], plain)
    d = np.linspace(-20, 70, 40) * m; xs = np.linspace(-1.1, 1.1, 5) * hw; z = np.maximum(taut(d, np.array([H(xs, np.full(5, jy - q)).max() for q in d])), 0) + .0018; at = lambda q: np.interp(q, d, z)
    def slab(kind, a, b, w, thick, colour, u=None, bevel=0.0):
        v, f = box(w * m, (b - a) * m, thick * m, bevel * m); q = (a + b) / 2 * m - v[:, 1]; out.add(kind, np.stack([v[:, 0], jy - q, v[:, 2] + thick * m / 2 + at(q)], 1), f[:1] if far else f, u, colour)
    w = k["wide"]
    if k["buckle"]: slab("strip", -14, 14, w + .5, 3.6, "#ffffff", plain, .8); slab("solid", 11, 41, w - 2, 7, "#121315", None, 1.6); far or slab("solid", 20, 32, w + 1, 4.4, "#1d1f23", None, 1); slab("strip", 38, 66, w - 1, 2.6, "#ffffff", plain, .4)
    else: slab("strip", -10, 66, w, 3.0, "#ffffff", plain, .5); far or slab("solid", 4, 10, w + 1.2, 4.4, "#0e0f11", None, .8)
    hook = V(0, jy - 64 * m, at(64 * m) + 3.0 * m)
    if not far:
        v, f = box((w + 2) * m, 5 * m, 5 * m, m); out.add("solid", v + hook, f, None, "#b9bdc3", True); v, f = box(5 * m, 7 * m, 5 * m, m); out.add("solid", v + hook - V(0, 5.5 * m, 0), f, None, "#a9adb3", True); v, f = ring(4.4 * m, 8.6 * m, 1.25 * m); out.add("solid", v + hook - V(0, 16.5 * m, 0), f, None, "#c9cdd2", True)
    w, h, c, t = HOLDER[0] * m, HOLDER[1] * m, 7 * m, 1.1 * m; o = hook - V(0, HOOK * m - 7 * m, 0); q = np.array([(-w / 2 + c, 0), (w / 2 - c, 0), (w / 2, -c), (w / 2, -h), (-w / 2, -h), (-w / 2, -c)]); u = np.stack([q[:, 0] / w + .5, 1 + q[:, 1] / h], 1); fan = [(0, 5, 4), (0, 4, 1), (1, 4, 3), (1, 3, 2)]; F, B = (np.c_[q, np.full(6, e * t)] + o for e in (1, -1)); out.add("card", F, fan, place(u, "front"), rigid=True); out.add("card", B, [f[::-1] for f in fan], place(np.c_[1 - u[:, 0], u[:, 1]], "back"), rigid=True)
    if not far: i = np.arange(6); j = np.roll(i, -1); out.add("card", np.r_[F, B], np.stack([i, j, j + 6, i + 6], 1), place(np.full((12, 2), .025), "front"), rigid=True)
    return out.q, hook


# ---- weights
def top4(w): J = np.argsort(-w, 1)[:, :4]; q = np.take_along_axis(w, J, 1); return J, q / q.sum(1, keepdims=True)
def dense(J, W, nb): o = np.zeros((len(J), nb)); np.add.at(o, (np.repeat(np.arange(len(J)), 4), J.ravel()), W.ravel()); return o
def near(P, shirt): d, i = cKDTree(shirt[0]).query(P, 10); k = 1 / (d + .012) ** 2; return (shirt[1][i] * (k / k.sum(1, keepdims=True))[:, :, None]).sum(1)


# ---- how the card moves
def hang(g, rig, who, S, hook, wh, m, lean):
    """The joint of one card and its tracks. S: points of clothes and legs that it may rest on, with their weights. lean: a card seldom hangs quite straight."""
    P, J, W = S; par = rig.names.index("chest"); g.j["nodes"].append(dict(name="card_" + who, translation=[round(float(x), 6) for x in hook - rig.rest[par]])); node = len(g.j["nodes"]) - 1; g.j["nodes"][rig.j[par]]["children"].append(node); JH, WH = top4(wh[None]); R = (HOLDER[1] + HOOK - 7) * m; hw = HOLDER[0] / 2 * m + .003; note = {}
    for a in g.j["animations"]:
        t, B, Sk = rig.clips[a["name"]]; n = len(t); dt = t[1]; h = np.zeros((n, 3)); F = np.zeros((n, 3)); need = np.zeros(n); up = V(0, 1, 0)
        for k in range(n):
            h[k] = skin(hook[None], JH, WH, Sk[k])[0]; f = np.einsum("k,kij,j->i", WH[0], Sk[k][JH[0]][:, :3, :3], V(0, 0, 1)); f[1] = 0; F[k] = unit(f); q = skin(P, J, W, Sk[k]) - h[k]; x, d, z = q @ np.cross(up, F[k]), -q[:, 1], q @ F[k]; r = np.hypot(d, z); on = (np.abs(x) < hw) & (r < R + .003) & (r > .024) & (z > -.10); ang = np.arctan2(z[on], d[on]) + np.arcsin(np.minimum(.0035 / r[on], 1)); ang = ang[ang < 2]; need[k] = max(ang.max(), 0) if len(ang) else 0
        loop = np.linalg.norm(h[0] - h[-1]) < .004; e = n - 1 if loop else n; mode = "wrap" if loop else "edge"; w = np.pad(need[:e], 2, mode); w = np.array([w[i:i + 3].max() for i in range(e + 2)]); fl = np.maximum((w[:-2] + 2 * w[1:-1] + w[2:]) / 4, w[1:-1] - .01)
        def slope(v): q = np.pad(v[:e], ((1, 1), (0, 0)), mode); return (q[2:] - q[:-2]) / (2 * dt)
        A = slope(slope(h)); side = np.cross(up, F[:e]); al, af = (np.clip((A * q).sum(1), -6, 6) for q in (side, F[:e])); l = .08; roll, pitch = np.zeros(e), np.zeros(e); th = om = pm = 0.; ph = fl[0]; sub = 12; ds = dt / sub
        for _ in range(5 if loop else 1):                    # a pendulum that rubs on the shirt; loops run until they repeat
            for k in range(e):
                roll[k], pitch[k] = th, ph; k1 = (k + 1) % e if loop else min(k + 1, e - 1)
                for i in range(sub): b = i / sub; mixed = lambda v: v[k] * (1 - b) + v[k1] * b; om += ds * (-(9.81 * math.sin(th) + mixed(al)) / l - 9 * om); th += ds * om; pm += ds * (-(9.81 * math.sin(ph) + mixed(af)) / l - 9 * pm); ph += ds * pm; low = mixed(fl); ph, pm = (low, max(pm, 0) * .2) if ph < low else (ph, pm)
        pitch = np.clip(pitch, None, fl + .3); roll = (np.clip(roll, -.28, .28) + lean) * np.cos(np.clip(pitch, 0, 1.5)); roll, pitch = ((np.r_[q, q[0]] if loop else q) for q in (roll, pitch)); note[a["name"]] = (round(math.degrees(pitch.min())), round(math.degrees(pitch.max())), round(math.degrees(np.ptp(roll)), 1)); Rw = np.zeros((n, 3, 3))
        for k in range(n): X, Z = np.cross(up, F[k]), F[k]; c, s = math.cos(pitch[k]), math.sin(pitch[k]); Y = up * c - Z * s; Z = Z * c + up * s; c, s = math.cos(roll[k]), math.sin(roll[k]); Rw[k] = np.stack([X * c + Y * s, Y * c - X * s, Z], 1)          # columns: where the axes of the card point
        Bp = B[:, par]; st = 1 if a["name"] in ("Walk", "Run", "Wave", "Cheer") or a["name"].startswith("Volley") else 2; i = np.unique(np.r_[np.arange(0, n, st), n - 1]); ti = g.add(t[i].astype("f4"), "SCALAR", span=True); tracks = ("rotation", np.round(quat(np.einsum("nji,njk->nik", Bp[i, :3, :3], Rw[i])) * 32767).astype("i2"), "VEC4", True), ("translation", np.einsum("nji,nj->ni", Bp[i, :3, :3], (h - Bp[:, :3, 3])[i]).astype("f4"), "VEC3", False)
        for path, o, kind, norm in tracks: a["samplers"].append(dict(input=ti, output=g.add(o, kind, norm))); a["channels"].append(dict(sampler=len(a["samplers"]) - 1, target=dict(node=node, path=path)))
    M = np.eye(4); M[:3, 3] = -hook; print("   least and most pitch, range of roll:", note, flush=True); return node, M


# ---- one person
def region(U, b, e=1.5): x, y, w, h = b; q = U * 1024; return (q[:, 0] >= x - e) & (q[:, 0] <= x + w + e) & (q[:, 1] >= y - e) & (q[:, 1] <= y + h + e)


def old_things(d, name, zone):
    """Triangles of the old ribbon, card and clip. zone: lowest and highest place of the clip."""
    if name in ("CARD", "LANYARD"): return np.ones(len(d["T"]), bool)
    if name != "TRIM" and not name.startswith("BODY"): return np.zeros(len(d["T"]), bool)
    out = (region(d["U"], OLD[0]) | region(d["U"], OLD[1]))[d["T"]].all(1) if name != "TRIM" else np.zeros(len(d["T"]), bool)
    if zone: P = d["P"]; clip = (np.abs(d["C"][:, :3] - lin("#3a3c40")).max(1) < .004) & (np.abs(P[:, 0]) < .035) & (P[:, 1] > zone[0]) & (P[:, 1] < zone[1]) & (P[:, 2] > .03); out |= clip[d["T"]].all(1)
    return out


def one(g, rig, who, crowd, card):
    name = "Crowd_" + who if crowd else "Student_Mesh"; prims = g.prims(name); mats = [g.called(p) for p in prims]; D = [g.read(p) for p in prims]; m = .001 / (g.j["nodes"][g.node[name]]["extras"]["scale"] if crowd else 1); woman = who[0] == "f"; nb = len(rig.names); at = lambda n: rig.rest[rig.names.index(n)]; zone = None
    for d, n in zip(D, mats):
        c = d["P"][np.unique(d["T"][region(d["U"], OLD[0])[d["T"]].all(1)])] if n.startswith("BODY") else d["P"] if n == "CARD" else ()
        if len(c): zone = c[:, 1].max() - .03, c[:, 1].max() + .07
    off = np.r_[0, np.cumsum([len(d["P"]) for d in D])]; P, C, J, W = (np.concatenate([d[k] for d in D]) for k in "PCJW"); T = np.concatenate([d["T"] + o for d, o in zip(D, off)]); gone = [old_things(d, n, zone) for d, n in zip(D, mats)]; kind = np.concatenate([np.where(k, "old", "cloth" if n == "CLOTH" else "skin" if n.startswith("SKIN") else "hair" if n == "HAIR" else np.where((d["U"][d["T"]][:, :, 1] * 1024 >= 447).all(1), "cloth", np.where((d["U"][d["T"]] * 1024 < (737, 289)).all((1, 2)) | (d["U"][d["T"]][:, :, 0] * 1024 < 447.5).all(1), "skin", "trim")) if n.startswith("BODY") else "trim") for d, n, k in zip(D, mats, gone)])
    dw = dense(J, W, nb); arm = dw[:, [n.startswith(("armB", "upper", "fore", "elbow", "hand", "thumb", "index", "other")) for n in rig.names]].sum(1); neck = at("neck"); c = P[T]; mid = c.mean(1); tone = C[T][:, :, :3].mean(1)
    shirt = T[(kind == "cloth") & (arm[T] < .5).all(1)]; tie = T[(kind == "trim") & (tone.max(1) < .5) & (np.abs(c[:, :, 0]).max(1) < .06) & (mid[:, 2] > neck[2] + .02) & (np.abs(mid[:, 1] - neck[1] + .28) < .30)] if woman and who not in STAFF else T[:0]; H = Height(P, np.r_[shirt, tie]); Tc = T[(kind == "trim") & (tone.min(1) > .25) & (mid[:, 1] > neck[1] - .25) & (np.abs(mid[:, 0]) < .17) & (mid[:, 2] > neck[2] - .02)]; collar = Height(P, Tc)
    if not len(Tc): H = Height(P, np.r_[shirt, T[(kind == "skin") & (mid[:, 1] > neck[1] - .2) & (mid[:, 1] < neck[1] + .045) & (np.abs(mid[:, 0]) < .13)]])          # no collar: the ribbon goes over the skin and round the neck
    edge = rim(P, Tc); edge = edge[P[edge, 2] - H(P[edge, 0], P[edge, 1]) < .012] if len(edge) else edge; shade = np.ones(len(P)); shade[edge] = .84 if crowd else .60          # white on white: without a line of shade nobody sees where the collar ends and the ribbon begins
    top = (.068 if woman else .074), neck[1] + (.032 if who == "f9" else .015 if woman else .025), neck[1] - (.262 if woman else .305); use = np.unique(shirt); body = P[use], dw[use]; style = STYLE.get(who, "black"); print(f"  {who}: neck {neck.round(3)}, meets at {top[2]:.3f}, tie {len(tie)} triangles, clip {sum(k.sum() for k in gone)}", flush=True)
    looks = [(d["P"], d["N"], d["U"], d["C"][:, :3], d["T"][~k], g.image(p["material"]) if "baseColorTexture" in g.j["materials"][p["material"]]["pbrMetallicRoughness"] else None, n == "HAIR") for d, p, n, k in zip(D, prims, mats, gone) if not k.all()]; own = next(p["material"] for p, n in zip(prims, mats) if n.startswith(("BODY", "SKIN"))); high = max(q[0][np.unique(q[4])][:, 1].max() for q in looks); f, b, rows = front(view(looks, high - .315, high + .03), who in STAFF), back(), strip(style)
    if crowd:
        a = np.array(g.image(own).convert("RGBA")); a[289:447, 448:740] = a[110:447, 740:] = (255, 255, 255, 0); A = Image.fromarray(a); k = KINDS[style]; spots = dict(SPOTS, strip=(*SPOTS["strip"][:3], 62)); size = dict.fromkeys(("front", "back", "strip"), (1024, 1024))
        def lay(im, x, y, w, h):
            for e in (3, 0): q = im.resize((w + 2 * e, h + 2 * e), Image.LANCZOS).convert("RGBA"); q.putalpha(0); A.paste(q, (x - e, y - e))
        lay(f, *spots["front"]); lay(b, *spots["back"]); x, y, w, h = spots["strip"]; [lay(q, x, y + i * (h + spots["gap"]), w, h) for i, q in enumerate(rows)]; g.put_image(own, A, 82)
    else:
        spots = dict(front=(4, 4, 504, 857), back=(516, 4, 300, 510), strip=(0, 0, 512, 124), gap=0); size = dict(front=(824, 868), back=(824, 868), strip=(512, 128)); A = Image.new("RGB", (824, 868), "#ccd4d8"); A.paste(f.resize((504, 857), Image.LANCZOS), (4, 4)); A.paste(b.resize((300, 510), Image.LANCZOS), (516, 4)); R = rows[0].resize((512, 128), Image.LANCZOS); own2 = dict(card=g.material("CARD", A, .24, 90), strip=g.material("LANYARD", R, .62, 90))
    if os.environ.get("NEU_KEEP"): f.save(f"{os.environ['NEU_KEEP']}/card_{who}.png"); A.convert("RGB").save(f"{os.environ['NEU_KEEP']}/picture_{who}.png")
    for label in (("Crowd_", "Far_") if crowd else ("",)):
        q, hook = outfit(H, collar, top, m, style, spots, size, label == "Far_"); wh = near(hook[None], body)[0]
        for p in q:
            n = len(p["P"])
            if p["rigid"]: p["J"], p["W"] = np.tile([card, 0, 0, 0], (n, 1)), np.tile([1., 0, 0, 0], (n, 1))
            else: k = np.clip((top[2] + .02 - p["P"][:, 1:2]) / .06, 0, 1); p["J"], p["W"] = top4(near(p["P"], body) * (1 - k) + wh * k)
        ps = g.prims(label + who if crowd else name); new = []
        for p in ps:
            n = g.called(p); d = g.read(p); i = next((i for i, q in enumerate(D) if len(q["P"]) == len(d["P"])), None) if label != "Far_" else None; d["C"][:, :3] *= shade[off[i]:off[i + 1], None] if i is not None else 1; k = old_things(d, n, zone); mine = [x for x in q if crowd and n.startswith("BODY") or n == "TRIM" and x["kind"] == "solid"]
            if n in ("CARD", "LANYARD"): continue
            if not mine: new.append(p); continue
            us, inv = np.unique(d["T"][~k], return_inverse=True); parts = [{**{x: d[x][us] for x in "PNUCJW"}, "T": inv.reshape(-1, 3)}, *mine]; new.append(g.prim(joined(parts), p["material"])); print(f"   {label}{who}: {len(d['T'])} -> {sum(len(x['T']) for x in parts)} triangles", flush=True)
        if not crowd: new += [g.prim(joined([x for x in q if x["kind"] == kd]), mt) for kd, mt in own2.items()]
        ps[:] = new
    legs = T[(kind != "old") & (kind != "hair") & (arm[T] < .3).all(1) & (np.abs(c[:, :, 0]).min(1) < .16) & (c[:, :, 2].max(1) > -.05) & (c[:, :, 1].min(1) < top[2] + .02) & (c[:, :, 1].max(1) > .4)]; pt, wt = zip(*[((P[legs] * b[None, :, None]).sum(1), (dw[legs] * b[None, :, None]).sum(1)) for b in np.array([(1, 0, 0), (0, 1, 0), (0, 0, 1), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (.34, .33, .33)])]); return hang(g, rig, who, (np.concatenate(pt), *top4(np.concatenate(wt))), hook, wh, m, math.radians({"1": 1.5, "2": -3, "3": 2.5, "4": -1.5, "5": 3.5, "6": -2.5}.get(who[-1], 1)))


def rim(P, T):
    """Corners on the free edge of a sheet."""
    if not len(T): return np.zeros(0, int)
    _, w = np.unique(np.round(P[T.ravel()] * 20000).astype(int), axis=0, return_inverse=True); w = w.reshape(-1, 3); e = np.sort(np.r_[w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]], 1); u, n = np.unique(e, axis=0, return_counts=True); return np.unique(T[np.isin(w, u[n == 1])])


def joined(parts): o = np.r_[0, np.cumsum([len(x["P"]) for x in parts])]; return {**{k: np.concatenate([x[k] for x in parts]) for k in "PNUCJW"}, "T": np.concatenate([x["T"] + i for x, i in zip(parts, o)])}


def main(src, dst, only=()):
    os.makedirs(dst, exist_ok=True)
    for file, people in WHO.items():
        if only and file not in only: continue
        path = os.path.join(src, file + ".glb"); print(file, flush=True); g = Glb(path); rig = Rig(g); new = [one(g, rig, who, file.startswith("people"), len(rig.names) + i) for i, who in enumerate(people)]; sk = g.j["skins"][0]; sk["joints"] = sk["joints"] + [n for n, _ in new]; sk["inverseBindMatrices"] = g.add(np.concatenate([rig.inv, np.stack([M for _, M in new])]).transpose(0, 2, 1).reshape(-1, 16).astype("f4"), "MAT4"); n = g.write(os.path.join(dst, file + ".glb")); print(f"{file}: {os.path.getsize(path) / 1e6:.3f} -> {n / 1e6:.3f} MB", flush=True)


if __name__ == "__main__": main(sys.argv[1], sys.argv[2], sys.argv[3:])

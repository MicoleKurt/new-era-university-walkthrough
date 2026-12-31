"""People who drive, ride and sit in the vehicles of public/models/traffic.glb. ride_people.py DUMP OUT
Takes the photographed students of public/models/people_*.glb (DUMP: one folder per file with the raw arrays, made by ride_dump.mjs), puts them on a
seat, a saddle or behind a wheel, and writes one shape per figure and one small picture for all of them. ride_people.mjs thins them and puts them
into the file. glTF frame in metres: x to their left, y up, z ahead; the origin is on the seat below the hip joints."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial.transform import Rotation as Rot

unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
q2m = lambda q: Rot.from_quat(q).as_matrix()
AXIS = lambda a, deg: Rot.from_rotvec(np.radians(deg) * unit(a)).as_matrix()

# who: file, look, what to leave out (l lanyard and card, b bag), skin, grey hair, how broad, whether the white shirt takes a colour
WHO = dict(
    f3=("people_f_1", "f3", "b", 1.0, 0, 1.0, False), f5=("people_f_1", "f5", "b", 1.0, 0, 1.0, False), f7=("people_f_2", "f7", "lb", 1.0, 0, 1.0, True),
    f10=("people_f_3", "f10", "lb", 0.95, 0, 1.03, True), f9=("people_f_2", "f9", "lb", 0.90, 0.55, 1.09, True), m3=("people_m_1", "m3", "b", 1.0, 0, 1.0, False),
    m4=("people_m_1", "m4", "b", 1.0, 0, 1.0, False), m7=("people_m_2", "m7", "lb", 0.90, 0, 1.03, True), m6=("people_m_2", "m6", "lb", 0.92, 0, 1.05, True),
    m11=("people_m_3", "m11", "lb", 0.94, 0.65, 1.10, True), m12=("people_m_3", "m12", "lb", 0.90, 0, 1.06, True), m2=("people_m_1", "m2", "lb", 1.0, 0, 1.0, True))
# Each pose: the clip it starts from, and where hands (x to the left, y, z), their fingers and palms, feet and trunk go. Hands and feet of the right side are mirrored.
WHEEL = dict(hand=(0.175, 0.40, 0.275), fingers=(-0.35, 0.45, 0.82), palm=(-0.80, -0.50, -0.05), curl=62, lean=4)
POSES = dict(
    sit={}, phone=dict(phone=True, nod=16),
    drive={**WHEEL, "foot": (0.13, -0.33, 0.50)},                       # a car: the rim is as wide as the hands stand apart
    helm={**WHEEL, "hand": (0.195, 0.31, 0.30), "palm": (-0.45, -0.85, -0.1), "fingers": (-0.15, 0.15, 0.95), "foot": (0.13, -0.40, 0.38), "lean": 6},      # bus, truck and jeepney: a flatter wheel
    ride=dict(hand=(0.315, 0.178, 0.525), fingers=(-0.10, -0.25, 0.95), palm=(0, -0.97, -0.25), curl=66, lean=3, foot=(0.13, -0.475, 0.34), knee=0.10),
    trike=dict(hand=(0.31, 0.225, 0.52), fingers=(-0.10, -0.25, 0.95), palm=(0, -0.97, -0.25), curl=66, lean=5, foot=(0.15, -0.41, 0.30), knee=0.15))
FIGURES = [("sit", "f3", 0, -14), ("sit", "f5", 2, 10), ("sit", "f7", 1, 20), ("sit", "f10", 3, -6), ("sit", "f9", 4, 4), ("sit", "m3", 1, 12), ("sit", "m7", 2, -18), ("sit", "m11", 0, 6), ("sit", "m6", 3, -8),
           ("phone", "m4", 0, 0), ("phone", "f7", 0, 0), ("drive", "m12", 0, 0), ("drive", "m11", 0, 0), ("drive", "f10", 0, 0), ("drive", "m7", 0, 0), ("helm", "m12", 0, 0), ("helm", "m11", 0, 0), ("helm", "m6", 0, 0),
           ("ride", "m12", 0, 0), ("ride", "m7", 0, 0), ("ride", "f10", 0, 0), ("ride", "m6", 0, 0), ("trike", "m12", 0, 0), ("trike", "m2", 0, 0)]
LIDS = {"m12": (0.030, 0.031, 0.034), "m7": (0.62, 0.62, 0.60), "f10": (0.34, 0.02, 0.025), "m6": (0.05, 0.07, 0.13)}
# the picture: twelve people of 640 x 256: clothes, head, hair. The last free corner is white.
SIZE, CELL = (2048, 1024), (640, 256)
WHITE = (2010, 40)


def load(dump, file):
    j = json.load(open(f"{dump}/{file}/parts.json")); return j, json.load(open(f"{dump}/{file}/pose.json"))


def arrays(dump, file, p):
    L = lambda s, z, t=np.float32: np.fromfile(f"{dump}/{file}/{p['id']}_{s}", t).reshape(-1, z); P = L("POSITION.f32", 3).astype(float)
    C = np.fromfile(f"{dump}/{file}/{p['id']}_COLOR_0.f32", np.float32).reshape(len(P), -1)[:, :3] if "COLOR_0" in p["attrs"] else np.ones((len(P), 3))
    W = L("WEIGHTS_0.f32", 4); return P, L("NORMAL.f32", 3).astype(float), L("TEXCOORD_0.f32", 2).astype(float), C, L("JOINTS_0.f32", 4).astype(int), W / W.sum(1, keepdims=True), L("I.u32", 3, np.uint32).astype(int)


def pieces(P, I):
    """Which connected piece each point belongs to."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    w = np.unique(np.round(P * 1e4).astype(int), axis=0, return_inverse=True)[1].ravel(); t = w[I]; n = w.max() + 1; c = connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)), False)[1]; return c[w]


def small(P, I):
    """Points of pieces with few triangles: buckles and clips."""
    c = pieces(P, I); return (np.bincount(c[I[:, 0]], minlength=c.max() + 1) < 130)[c]


def frame(a, h):
    a = unit(a); h = unit(np.asarray(h) - a * np.dot(h, a)); return np.stack([a, h, np.cross(a, h)], 1)


class Body:
    """The skeleton of one file in the turns of a clip, which can then be changed."""

    def __init__(self, parts, pose, clip, t):
        self.bones = pose["bones"]; self.ix = {b["n"]: i for i, b in enumerate(self.bones)}; self.ib = [np.array(b["ib"]).reshape(4, 4).T for b in parts["bones"]]; key = pose["clips"][clip][str(t)]
        self.R = [q2m(key.get(b["n"], {}).get("rotation", b["r"])) for b in self.bones]; self.T = [np.array(key.get(b["n"], {}).get("translation", b["t"]), float) for b in self.bones]; self.rest = [np.linalg.inv(m)[:3, 3] for m in self.ib]; self.pose = pose

    def world(self):
        out = []
        for b, R, T in zip(self.bones, self.R, self.T): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = T; out.append(out[b["p"]] @ m if b["p"] >= 0 else m)
        return out

    def turn(self, name, R): i = self.ix[name]; self.R[i] = self.world()[self.bones[i]["p"]][:3, :3].T @ R      # R: what the bone's rest turns into, in the world

    def half(self, name, of): self.R[self.ix[name]] = Rot.from_rotvec(Rot.from_matrix(self.R[self.ix[of]]).as_rotvec() * 0.5).as_matrix()

    def limb(self, names, target, hinge, pole):
        """Two bones that reach for a place; `pole`: where the middle joint points."""
        a, b, c = (self.ix[n] for n in names); W = self.world(); A = W[a][:3, 3]; r1, r2 = self.rest[b] - self.rest[a], self.rest[c] - self.rest[b]; l1, l2 = np.linalg.norm(r1), np.linalg.norm(r2); d = np.asarray(target, float) - A; D = min(np.linalg.norm(d), (l1 + l2) * 0.995); u = unit(d)
        x = (D * D + l1 * l1 - l2 * l2) / (2 * D); y = max(0.0, l1 * l1 - x * x) ** 0.5; pole = unit(np.asarray(pole, float) - u * np.dot(pole, u)); K = A + u * x + pole * y; E = A + u * D; h = np.cross(K - A, E - K); h = unit(h)
        self.turn(names[0], frame(K - A, h) @ frame(r1, hinge).T); self.turn(names[1], frame(E - K, h) @ frame(r2, hinge).T)

    def skin(self, P, N, Q, W):
        M = np.stack([w @ i for w, i in zip(self.world(), self.ib)]); B = np.einsum("nk,nkij->nij", W, M[Q]); W = B[:, :3, :3]; return np.einsum("nij,nj->ni", W, P) + B[:, :3, 3], np.einsum("nij,nj->ni", W, N)


def seat(body, pose, t, look):
    g = POSES[pose]; two = (("L", 1), ("R", -1))
    if pose != "sit":
        for n in ("spine", "chest", "neck", "head", "shoulder_L", "shoulder_R"): body.R[body.ix[n]] = Rot.from_rotvec(Rot.from_matrix(body.R[body.ix[n]]).as_rotvec() * (0.4 if n[0] == "s" and n != "spine" else 1)).as_matrix()
    if g.get("phone"):
        key = body.pose["clips"]["Phone"]["1"]
        for n in key:
            if "Arm" in n or "arm" in n or "elbow" in n or n[:4] in ("hand", "thum", "inde", "othe"): body.R[body.ix[n]] = q2m(key[n]["rotation"])
    if "lean" in g: body.R[body.ix["spine"]] = AXIS((1, 0, 0), g["lean"]) @ body.R[body.ix["spine"]]
    body.R[body.ix["head"]] = AXIS((0, 1, 0), look) @ AXIS((1, 0, 0), g.get("nod", 0)) @ body.R[body.ix["head"]]; body.R[body.ix["neck"]] = AXIS((0, 1, 0), look * 0.6) @ body.R[body.ix["neck"]]
    H = body.world()[body.ix["hips"]][:3, :3] @ (0, 0.006, 0.074) + body.world()[body.ix["hips"]][:3, 3]; O = H - (0, 0.095, 0)      # the seat under the joints of the hips
    if "hand" in g:
        for s, f in two:
            m = np.array((f, 1, 1.0)); F, P = unit(np.array(g["fingers"]) * m), np.array(g["palm"], float) * m; P = unit(P - F * np.dot(P, F)); at = O + np.array(g["hand"]) * m - F * 0.085 - P * 0.030
            body.limb((f"upperArm_{s}", f"foreArm_{s}", f"hand_{s}"), at, (-1, 0, 0), ((0.25 if pose in ("drive", "helm") else 0.75) * f, -1, -0.35)); n0 = np.array((-0.7 * f, 0, -0.7)); f0 = unit(body.rest[body.ix[f"others1_{s}"]] - body.rest[body.ix[f"hand_{s}"]]); body.turn(f"hand_{s}", frame(F, P) @ frame(f0, n0).T)
            c = np.array((0.7, 0, -0.7 * f)) * (1, 1, 1); c = np.cross(f0, n0)
            for n, k in (("index1", 1.0), ("others1", 1.0), ("index2", 0.9), ("others2", 0.9)): body.R[body.ix[f"{n}_{s}"]] = AXIS(c, g["curl"] * k)
            body.R[body.ix[f"thumb1_{s}"]] = AXIS(c, g["curl"] * 0.35); body.R[body.ix[f"thumb2_{s}"]] = AXIS(c, g["curl"] * 0.3)
            fa = unit(body.rest[body.ix[f"hand_{s}"]] - body.rest[body.ix[f"foreArm_{s}"]]); v = Rot.from_matrix(body.R[body.ix[f"hand_{s}"]]).as_quat(); tw = 2 * np.arctan2(np.dot(v[:3], fa), v[3]); tw = (tw + np.pi) % (2 * np.pi) - np.pi; body.R[body.ix[f"foreArmTwist_{s}"]] = Rot.from_rotvec(fa * tw * 0.55).as_matrix()
            body.half(f"armBend_{s}", f"upperArm_{s}"); body.half(f"elbowBend_{s}", f"foreArm_{s}")
    if "foot" in g:
        for s, f in two:
            p = np.array(g["foot"]) * (f, 1, 1) + O; p = p + (0, 0.085, -0.0); body.limb((f"thigh_{s}", f"shin_{s}", f"foot_{s}"), p, (1, 0, 0), (g.get("knee", 0.02) * 3 * f, 1, 0.6)); body.turn(f"foot_{s}", AXIS((0, 1, 0), 8 * f) @ AXIS((1, 0, 0), 0 if pose in ("ride", "trike") else -12)); body.half(f"hipBend_{s}", f"thigh_{s}"); body.half(f"kneeBend_{s}", f"shin_{s}")
    return O


def picture(dump, out):
    """All pictures side by side, and how shiny each part is."""
    im = Image.new("RGBA", SIZE, (255, 255, 255, 255)); shine = Image.new("RGB", (SIZE[0] // 4, SIZE[1] // 4), (0, 200, 0)); at = {}
    for k, (name, (file, look, _, tone, grey, _, _)) in enumerate(WHO.items()):
        j, _ = load(dump, file); part = {p["k"]: p for p in j["parts"] if p["node"] == f"Crowd_{look}"}; x, y = (k % 3) * CELL[0], (k // 3) * CELL[1]; at[name] = (x, y); rng = np.random.default_rng(k)
        T = lambda p: np.array(Image.open(f"{dump}/{file}/t{p['tex']}.webp").convert("RGBA")).astype(float)
        body = T(part[0]); n = len(body); skin = np.zeros(body.shape[:2], bool); skin[int(0.055 * n) : int(0.4385 * n), : int(0.4385 * n)] = True; skin[: int(0.28 * n), int(0.4385 * n) : int(0.72 * n)] = True; dark = np.array((tone, tone**1.2, tone**1.4)); body[skin, :3] *= dark; body[..., 3] = 255
        head = T(part[1]); n = len(head)
        if grey:
            P, N, U, C, Q, W, I = arrays(dump, file, part[1]); px = np.clip((U * n).astype(int), 0, n - 1); low = P[:, 1] > P[:, 1].max() - 0.20; lum = head[px[:, 1], px[:, 0], :3].mean(1); top = P[:, 1].max(); hair = low & (lum < 95) & ((P[:, 1] > top - 0.075) | (P[:, 2] < np.median(P[:, 2])) ); mask = Image.new("L", (n, n)); d = ImageDraw.Draw(mask)
            for t in I[hair[I].all(1)]: d.polygon([tuple(U[v] * n) for v in t], fill=255)
            m = np.array(mask.filter(ImageFilter.GaussianBlur(3)))[..., None] / 255.0; streak = np.array(Image.fromarray((rng.random((n // 2, n // 8)) * 255).astype("uint8")).resize((n, n), Image.BICUBIC))[..., None] / 255.0; m = m * grey * (0.35 + 0.9 * streak) * (head[..., :3].mean(-1, keepdims=True) < 110); head[..., :3] = head[..., :3] * (1 - m) + (150, 147, 143) * m
            soft = np.array(Image.fromarray(head[..., :3].clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(9))).astype(float); head[..., :3] += (head[..., :3] - soft) * 0.55      # lines of an older face
        head[..., :3] *= dark; head[..., 3] = 255; side = CELL[1]
        put = lambda a, w, h, dx: im.paste(Image.fromarray(a.clip(0, 255).astype("uint8")).resize((w, h), Image.LANCZOS), (x + dx, y))
        put(body, side, side, 0); put(head, side, side, side); d = ImageDraw.Draw(shine); d.rectangle([(x + side) // 4, y // 4, (x + 2 * side) // 4 - 1, (y + side) // 4 - 1], fill=(0, 140, 0))
        if 2 in part:
            h = T(part[2]); a = h[..., 3:] / 255; h[..., :3] = h[..., :3] * a + np.average(h[..., :3].reshape(-1, 3), axis=0, weights=a.ravel() + 1e-6) * (1 - a)
            if grey: h[..., :3] = h[..., :3] * (1 - grey * 0.6) + np.array((150, 147, 143)) * grey * 0.6
            put(h, 128, side, 2 * side); d.rectangle([(x + 2 * side) // 4, y // 4, (x + 2 * side + 128) // 4 - 1, (y + side) // 4 - 1], fill=(0, 150, 0))
    # helmets: a smooth lid and a visor, both on white
    d = ImageDraw.Draw(shine); d.rectangle([1984 // 4, 0, 2047 // 4, 24], fill=(0, 70, 0)); d.rectangle([1984 // 4, 25, 2047 // 4, 48], fill=(0, 20, 0)); im.save(f"{out}/riders.webp", quality=82, method=6, alpha_quality=70); shine.save(f"{out}/riders_orm.webp", quality=70, method=6); return at


def lid(head, R, colour):
    """A full-face helmet around a head that stands at `head` with the turn R."""
    a, b = np.linspace(0.0, np.pi * 0.86, 19), np.linspace(-np.pi, np.pi, 33); A, B = np.meshgrid(a, b, indexing="ij"); front = np.clip(np.cos(B), 0, 1); r = np.array((0.122, 0.144, 0.152)); N = np.stack([np.sin(A) * np.sin(B), np.cos(A), np.sin(A) * np.cos(B)], -1); S = np.sign(N) * np.abs(N) ** 0.94; P = S * r; low = np.clip((A - 1.7) / 0.9, 0, 1); P[..., 2] += 0.018 * low * front; P[..., 0] *= 1 - 0.14 * low; P[..., 1] = np.maximum(P[..., 1], -0.128 - 0.012 * front); T = [(i * 33 + k, i * 33 + 33 + k, i * 33 + 34 + k) for i in range(18) for k in range(32)] + [(i * 33 + k, i * 33 + 34 + k, i * 33 + 1 + k) for i in range(18) for k in range(32)]
    P, N, T = P.reshape(-1, 3), (N / r).reshape(-1, 3), np.array(T); C = np.tile(colour, (len(P), 1)).astype(float); k = len(P)
    # the visor: a sheet just before the lid, with round corners
    b, w = np.meshgrid(np.linspace(-1.22, 1.22, 25), np.linspace(-1, 1, 5), indexing="ij"); y = 0.010 + w * 0.044 * (1 - (np.abs(b) / 1.22) ** 5 * 0.55); a = np.arccos(np.clip(np.abs(y) / r[1], 0, 1) ** (1 / 0.94) * np.sign(y)); n = np.stack([np.sin(a) * np.sin(b), np.cos(a), np.sin(a) * np.cos(b)], -1); q = np.sign(n) * np.abs(n) ** 0.94 * r * 1.02; T = np.vstack([T, [(k + i * 5 + j, k + i * 5 + 5 + j, k + i * 5 + 6 + j) for i in range(24) for j in range(4)], [(k + i * 5 + j, k + i * 5 + 6 + j, k + i * 5 + 1 + j) for i in range(24) for j in range(4)]])
    P, N, C = np.vstack([P, q.reshape(-1, 3)]), np.vstack([N, (n / r).reshape(-1, 3)]), np.vstack([C, np.tile((0.012, 0.013, 0.015), (125, 1))]); N /= np.linalg.norm(N, axis=1, keepdims=True); U = np.where(np.arange(k + 125)[:, None] < k, (2015, 48), (2015, 148)) / np.array(SIZE); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = np.where(((f * N[T[:, 0]]).sum(1) < 0)[:, None], T[:, ::-1], T); return (P + (0, 0.058, 0.012)) @ R.T + head, N @ R.T, U, np.c_[C, np.ones(len(C))], T


def main(dump, out):
    os.makedirs(out, exist_ok=True); at = picture(dump, out); index = []
    for n, (pose, who, t, look) in enumerate(FIGURES):
        file, key, less, tone, grey, broad, tinted = WHO[who]; parts, clip = load(dump, file); body = Body(parts, clip, "Sit", t); O = seat(body, pose, t, look); found = {}; scale = next(p["scale"] for p in parts["parts"] if p["node"] == f"Crowd_{key}")
        W = body.world()
        for level, node in (("near", f"Crowd_{key}"), ("far", f"Far_{key}")):
            V = [[], [], [], [], []]; start = 0; kinds = []
            for p in parts["parts"]:
                held = p["node"] == "Item_Phone" and pose == "phone" and level == "near"
                if p["node"] != node and not held: continue
                if p["k"] == 2 and pose == "ride": continue      # the hair is under the helmet
                lace = p["mat"] == "LACE"
                if lace and "l" in less: continue
                P, N, U, C, Q, Wt, I = arrays(dump, file, p); keep = np.ones(len(P), bool); u, v = U.T; tint = np.zeros(len(P))
                if p["k"] == 0:
                    white = (u > 0.945) & (v > 0.05) & (v < 0.07)
                    if "l" in less: keep &= ~((u > 0.722) & ((v < 0.018) | (v > 0.118) & (v < 0.4385))); keep &= ~((u > 0.4385) & (v > 0.281) & (v < 0.36) & (P[:, 1] > 0.8)); keep &= ~(small(P, I) & (P[:, 1] > 0.92) & (P[:, 1] < 1.27) & (P[:, 2] > 0.12))
                    if "b" in less and key in ("m2", "m5", "f2"): keep &= ~(white & (P[:, 1] > 0.6))
                    lot = pieces(P, I); lo, hi = np.full(lot.max() + 1, 9.0), np.full(lot.max() + 1, -9.0); np.minimum.at(lo, lot, P[:, 1]); np.maximum.at(hi, lot, P[:, 1]); lo, hi = lo[lot], hi[lot]; plain = (u > 0.722) & (v > 0.018) & (v < 0.112)
                    if key == "m2": keep &= ~(plain & (hi > 1.0) & (hi < 1.6) & (C.mean(1) < 0.3))      # the school bag and its straps
                    if tinted: tint = (((v > 0.44) & (hi > 1.3)) | (plain & (lo > 1.3) & (hi < 1.6))).astype(float)      # shirt and collar
                    if grey: C[plain & (lo > 1.45)] = np.array((0.30, 0.29, 0.28))
                    if pose == "ride": keep &= ~(white & (P[:, 1] > 1.6))      # no cap under a helmet
                if held: keep[:] = True
                x, y = at[who]; w, dx = {0: (256, 0), 1: (256, 256), 2: (128, 512), 3: (0, 0)}[p["k"]]
                if held: x, y = at[who]
                e = 0.6; uv = np.stack([x + dx + np.clip(u * w, e, w - e), y + np.clip(v * 256, e, 256 - e)], 1) / SIZE
                if lace: uv[:] = np.array((2015, 48)) / SIZE; C = np.tile((0.055, 0.062, 0.37), (len(P), 1))      # nobody reads it through a car window: its colour is enough
                if p["k"] == 1 and pose == "ride": keep &= P[:, 1] < body.rest[body.ix["head"]][1] + 0.115
                P, N = body.skin(P, N, Q, Wt); I = I[keep[I].all(1)]
                for a, b in zip(V, (P, N, uv, np.c_[C, 1 - tint], I + start)): a.append(b)
                start += len(P); kinds += [0 if lace else p["k"]] * len(I)
            if pose == "ride": h = body.ix["head"]; L = lid(W[h][:3, 3], W[h][:3, :3], LIDS[who]); [a.append(b if i < 4 else b + start) for i, (a, b) in enumerate(zip(V, L))]; kinds += [3] * len(L[4])
            P, N, uv, C, I = (np.vstack(a) for a in V); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; P = (P - O) * (scale * broad, scale, scale * broad) if pose in ("sit", "phone") else (P - O) * (broad**0.5, 1, broad**0.5)
            for s, a, ty in (("P", P, "f4"), ("N", N, "f4"), ("U", uv, "f4"), ("C", C, "f4"), ("I", I, "u4"), ("K", np.array(kinds), "u1")): a.astype(ty).tofile(f"{out}/{n}_{level}_{s}")
        index.append(dict(pose=pose, who=who)); print(n, pose, who, len(I), "far", "low", P[:, 1].min().round(3))
    json.dump(index, open(f"{out}/figures.json", "w"))


if __name__ == "__main__": main(*sys.argv[1:])

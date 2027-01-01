"""Head pictures with the skin of the photographs (Microsoft Rocketbox, MIT licence): python photo_skin.py AVATARS HEADS OUT [kind ...]

AVATARS: Assets/Avatars of Rocketbox. HEADS: what photo_faces.py wrote (meshes and heads.json), so that shape, layout and tone stay. Pictures only.
The same mixture of heads as in photo_faces.CAST, but worked out at the full 2048 points of the originals. Each photograph is taken apart into
slow changes (light and shade that were baked in, the tone of that person) and everything finer (pores, lines, hairs, lips). The slow part is thrown
away and painted anew around our tone, the fine part is kept in full, and each spot takes it from one head only: a mean of two skins has no pores."""
import glob, json, os, sys, zlib
os.environ["SIDE"] = "2048"
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.environ.get("BLENDER_DIR", HERE + "/../../blender")]
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, label, map_coordinates, distance_transform_edt, gaussian_filter, zoom
import photo_faces as F
import photo_heads as H

N = 2048; W = H.W.astype("f4"); X, Y = F.X.astype("f4"), F.Y.astype("f4")
bump = lambda x, y, rx, ry: np.exp(-(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2)).astype("f4")
pair = lambda x, y, rx, ry: np.maximum(bump(0.5 - x, y, rx, ry), bump(0.5 + x, y, rx, ry))
def step(a, b, t): q = np.clip((np.asarray(t) - a) / (b - a), 0, 1); return (q * q * (3 - 2 * q)).astype("f4")
F.PARTS = {p: F.PARTS[p].astype("f4") for p in ("eyes", "nose", "mouth", "build")}; F.FACE = F.X = F.Y = None
A, B, C, D, G_, Q = F.A, F.B, F.C, F.D, F.G, F.Q
MARKS = {"Female_Adult_12": [(0.165, 0.222, 0.365, 0.475)]}          # a tattoo
COVERED = {"Male_Adult_01", "Business_Male_01", "Female_Adult_14", "Female_Adult_08"}          # hair over the ears
FRINGE = {F.I, F.M, 'Female_Adult_12', F.K}
CLEAN = [B, D, F.G]          # men without a beard
# the brows of some heads are too thin to see: these take them from another one
BROWS = dict(m3=C, m7=Q)
LIPS = dict(m=np.array([-0.09, -0.39, -0.285], "f4"), f=np.array([0.03, -0.41, -0.27], "f4"))          # log of their colour against the skin around them


def blur(a, s):
    """Wide blurs on a smaller picture: nobody sees the difference."""
    k = max(1, int(2 ** np.floor(np.log2(max(1, s / 4)))))
    if a.ndim == 3: return np.stack([blur(a[..., i], s) for i in range(a.shape[2])], -1)
    if k == 1: return gaussian_filter(a.astype("f4"), s)
    small = a.reshape(N // k, k, N // k, k).mean((1, 3)); small = gaussian_filter(small, s / k); im = Image.fromarray(small.astype("f4")).resize((N, N), Image.BICUBIC); return np.asarray(im)


def around(a, m, s):
    """Mean of `a` in the neighbourhood, where `m`."""
    w = blur(m, s); out = blur(a * m[..., None], s) / np.maximum(w, 1e-4)[..., None]; return out, np.clip(w * 20, 0, 1)


def pic(root, name, kind):
    f = glob.glob(f"{root}/*/{name}/Textures/*_{kind}.tga")[0]; return np.asarray(Image.open(f).convert("RGB"), "f4") / 255


EYES = pair(0.073, 0.263, 0.052, 0.030); BROW = pair(0.078, 0.237, 0.072, 0.021); NARROW = pair(0.076, 0.238, 0.055, 0.016); NOSTRIL = pair(0.0140, 0.3515, 0.0130, 0.0085); MOUTH = bump(0.5, 0.413, 0.064, 0.024)
ALIKE = np.maximum.reduce([step(0.25, 0.6, EYES), step(0.3, 0.7, BROW), step(0.2, 0.6, NOSTRIL), step(0.3, 0.7, MOUTH)]).astype("f4")          # features: no measure for the tone


class Skin:
    """One photograph, as the log of its colour against its own slow changes: `fine` and `mid`. `ok`: skin, and not hair, jewellery or the empty part."""

    known = {}

    def __new__(cls, root, name):
        if name not in cls.known: cls.known[name] = s = super().__new__(cls); s.read(root, name)
        return cls.known[name]

    def read(self, root, name):
        c = H.lin(pic(root, name, "head_color")).astype("f4"); nor = pic(root, name, "head_normal"); self.raw = c
        if name in F.HALF:
            m = (1 - step(0.485, 0.505, X))[..., None].astype("f4"); flip = nor[:, ::-1].copy(); flip[..., 0] = 1 - flip[..., 0]; c = c * (1 - m) + c[:, ::-1] * m; nor = nor * (1 - m) + flip * m
        self.nor = nor; lum = c @ W; core = (bump(0.5, 0.33, 0.10, 0.10) > 0.35) & (ALIKE < 0.1); px = c[core]; l = lum[core]; mean = px[(l > np.percentile(l, 30)) & (l < np.percentile(l, 95))].mean(0); self.mean = mean; ml = mean @ W
        chroma = c / np.maximum(lum, 1e-4)[..., None]; off = ((chroma - mean / ml) ** 2).sum(-1); rel = lum / ml
        ok = ((rel > 0.33) & (off < 0.45)).astype("f4"); ok = np.clip(gaussian_filter(ok, 5) * 3 - 1.7, 0, 1)
        q = np.log(np.maximum(c, 1e-3) / mean).astype("f4"); m = ok * (1 - ALIKE); self.ok = ok; self.okraw = ok
        if name in F.HALF: rel_, ch = (self.raw @ W) / ml, self.raw / np.maximum(self.raw @ W, 1e-4)[..., None]; self.okraw = np.clip(gaussian_filter(((rel_ > 0.33) & (((ch - mean / ml) ** 2).sum(-1) < 0.45)).astype("f4"), 5) * 3 - 1.7, 0, 1)
        self.wide, self.mid, self.fine = (x.astype(np.float16) for x in apart(q, m)); self.nor = nor.astype(np.float16); self.raw = self.raw.astype(np.float32); self.ok = ok.astype(np.float32); self.okraw = self.okraw.astype(np.float32)


def apart(q, m):
        wide, w1 = around(q, m, 64); wide *= w1[..., None]; q2 = q - wide; near, w2 = around(q2, m, 20); near *= w2[..., None]; return wide, near, q2 - near


feature_ = lambda face: step(0.0, 0.3, ALIKE) * face


def make(k, root, heads, out, sizes):
    V = lambda *x: np.array(x, "f4"); rng = np.random.default_rng(zlib.crc32(k.encode())); man = k[0] == "m"; hair, eyes, nose, mouth, build, tone, *_, brown = F.CAST[k]; S = lambda n: Skin(root, n); base = S(hair); own = base.raw / base.mean; lum = own @ W
    # ---- what is hair. The head is one island of the picture; islands beside it are buns and tails.
    M = lambda s, t, w: np.fromfile(f"{heads}/{k}_head_{s}.{'u32' if s == 't' else 'f32'}", t).reshape(-1, w).astype(float if s != "t" else int)
    v, uv, tri = M("v", "f4", 3), M("uv", "f4", 2), M("t", "u4", 3); flip = uv.copy(); flip[:, 1] = 1 - flip[:, 1]; eye = np.array(json.load(open(f"{heads}/heads.json"))[k]["eyes"]); z = lambda a: np.asarray(Image.fromarray(a.astype("f4")).resize((N, N), Image.BILINEAR)); top = z(H.scalp(flip, v, tri, eye, 1024)); up = v_up(v, uv, tri, eye); inside = raster(uv * N, tri)
    isles = label(inside)[0]; head = isles == isles[int(0.40 * N), N // 2]; corner = (X < 0.20) & (Y > 0.59) | (X < 0.36) & (Y > 0.83); extra = inside & ~head & ~corner; extra = gaussian_filter(extra.astype("f4"), 1)
    warm = np.log(np.maximum(base.raw[..., 0], 1e-3) / np.maximum(base.raw[..., 2], 1e-3)) - np.log(base.mean[0] / base.mean[2]); ear = pair(0.255, 0.378, 0.085, 0.080); ear = gaussian_filter(((ear > 0.35) & (gaussian_filter(warm, 3) > -0.10) & (lum > 0.04)).astype("f4"), 3); ear = np.clip(ear * 2 - 0.5, 0, 1) * (hair not in COVERED)
    side = np.abs(X - 0.5); never = ((side < 0.14 + 0.05 * step(0.34, 0.42, Y)) & (Y > 0.30) | (Y > 0.475)) if man else ((side < 0.13) & (Y > 0.40)); free = (EYES > 0.22) & ((Y > 0.248) | (hair not in F.HALF)) | (NARROW > 0.35) & ((side < 0.106) | (hair != F.I))          # eyes and brows of the first head that no fringe covers
    if hair in FRINGE: tight = (EYES > 0.2) & (Y > 0.252) & (side < 0.125) | (pair(0.075, 0.268, 0.054, 0.020) > 0.36) | ((pair(0.034, 0.244, 0.030, 0.009) > 0.35) & (hair in F.HALF)); free = np.where((X > 0.5) & (hair in F.HALF), free, tight)
    never |= free; never = gaussian_filter(never.astype("f4"), 4)
    in_top = np.clip(top * 1.4, 0, 1) * (1 - base.okraw) * np.maximum(np.clip((0.75 - lum) / 0.35, 0, 1), step(0.095, 0.125, up) if hair != "Female_Adult_14" else 1); dim = 0.42 - 0.16 * step(0.40, 0.46, Y); elsewhere = np.clip((dim - lum) / 0.14, 0, 1) * (1 - base.okraw); part = np.maximum(in_top, elsewhere)
    if not man:          # a necklace is a thin line, hair comes in patches
        thick_ = gaussian_filter((part > 0.5).astype("f4"), 10); part = part * np.where(Y < 0.50, 1, np.clip(thick_ * 4 - 1.6, 0, 1))
    part = np.clip(part * (1 - ear) * (1 - never) * (1 - (Y > 0.60)), 0, 1); part = np.maximum(part, (1 - step(0.230, 0.236, Y)) * (side < 0.045) * (hair in FRINGE and hair not in F.HALF)) if hair != F.M else part; part = np.maximum(part * head, extra).astype("f4")
    marks = np.zeros((N, N), bool)
    for x0, x1, y0, y1 in MARKS.get(hair, []): marks |= (X > x0) & (X < x1) & (Y > y0) & (Y < y1)
    bad0 = (Y > 0.50) & head & ((lum > 1.5) | ((Y > 0.60) & (lum < 0.3)) | (np.abs(warm) > 0.9)) | marks; raw_q = np.log(np.maximum(base.raw, 1e-3) / base.mean).astype("f4"); okb = np.clip(1 - 2.5 * gaussian_filter(np.maximum(part, 1.0 * (~head)), 2), 0, 1) * (1 - gaussian_filter(bad0.astype("f4"), 3)); bw, bm, bf = apart(raw_q, (okb * (1 - ALIKE)).astype("f4"))
    src = dict(eyes=eyes, nose=nose, mouth=mouth, build=build); brow = BROWS.get(k)
    # ---- each spot from one head; narrow seams
    give = S(D if man else F.J).fine.astype("f4"); e = 130; best = []
    for i0 in range(int(0.27 * N), int(0.35 * N), 24):
        for j0 in [*range(int(0.34 * N), int(0.39 * N), 20), *range(int(0.55 * N), int(0.60 * N), 20)]: patch = give[i0 - 20:i0 + e + 20, j0 - 20:j0 + e + 20]; patch = patch - np.stack([gaussian_filter(patch[..., c], 5) for c in range(3)], -1); best.append((np.percentile(np.abs(patch), 99.9), i0, j0, patch))
    patch = min(best, key=lambda x: x[0])[3]; patch = np.clip(patch, -0.10, 0.08)[20:-20, 20:-20]; t = np.concatenate([patch, patch[:, ::-1]], 1); t = np.concatenate([t, t[::-1]], 0); reps = N // t.shape[0] + 1; tiled = np.tile(t, (reps, reps, 1))[:N, :N]          # pores for places where the photographs show none
    share = {p: F.PARTS[p].astype("f4") for p in ("eyes", "nose", "mouth", "build")}
    share["eyes"] = share["eyes"] * step(0.196, 0.216, Y)          # one of the men wore a cap
    for p in share: share[p] = share[p] ** 5 * (0.02 + blur(S(src[p]).ok, 6) if p == "build" else 1)
    if brow: share["brow"] = (step(0.12, 0.62, pair(0.076, 0.238, 0.058, 0.018)) ** 2 * 6).astype("f4"); src["brow"] = brow
    own_face = (step(0.0, 1.0, (0.168 - np.abs(X - 0.5)) / 0.045) * step(0.0, 1.0, (Y - 0.165) / 0.03) * step(0.0, 1.0, (0.545 - Y) / 0.05)).astype("f4")
    seen = np.clip(blur(np.maximum(okb, ((bump(0.5, 0.36 if hair in FRINGE else 0.33, 0.12, 0.12) > 0.5) | (bump(0.5, 0.45, 0.12, 0.08) > 0.45) | free).astype("f4")), 3) * 1.6 - 0.35, 0, 1); own_face *= seen; total = sum(share.values()); share = {p: v / total * own_face for p, v in share.items()}; share["top"] = 1 - own_face; src["top"] = hair
    # a brow that is covered by the fringe of the first head stays covered
    good = {p: np.maximum(step(0.86, 0.995, blur(S(src[p]).ok, 11)), np.maximum.reduce([step(0.25, 0.5, EYES) * (1 - step(0.098, 0.110, np.abs(X - 0.5)) * (Y < 0.250) * (src[p] == F.I)), step(0.2, 0.45, NARROW) * (1 - step(0.098, 0.110, np.abs(X - 0.5)) * (src[p] == F.I)), step(0.2, 0.6, NOSTRIL), step(0.3, 0.7, MOUTH)]))[..., None] * (1 - step(0.098, 0.110, np.abs(X - 0.5) - 0.35 * np.maximum(Y - 0.245, 0)) * (1 - step(0.31, 0.33, Y)) * (src[p] == F.I))[..., None] for p in src if p != "top"}
    def mix(get, other=0):
        out_ = np.zeros((N, N, 3), "f4")
        for p in src: g = good[p]; out_ += (share[p][..., None] * (get(S(src[p])) * g + other * (1 - g))).astype("f4")
        return out_
    own_part = share.pop("top"); src.pop("top"); ot = own_part[..., None]; tone_of = lambda s: S(eyes) if brow and s is S(brow) else s          # a borrowed brow brings hairs, not its skin
    fine, mid, wide = mix(lambda s: s.fine, tiled) + ot * bf, mix(lambda s: tone_of(s).mid, 0 * V(0, 0, 0)) + ot * bm, mix(lambda s: tone_of(s).wide) + ot * bw; nor = mix(lambda s: tone_of(s).nor * 2 - 1, V(0, 0, 1)) + ot * (pic(root, hair, 'head_normal') * 2 - 1); ok = sum(share[p] * S(src[p]).ok for p in src) + own_part * okb; part = part * (1 - own_face); ok = np.maximum(ok, feature_(own_face))
    feature = ALIKE * own_face
    brow_lines = (step(0.15, 0.175, Y) * (1 - step(0.205, 0.225, Y)) * own_face * 0.7)[..., None]; fine += brow_lines * (tiled - fine); mid *= 1 - 0.6 * brow_lines; nor += brow_lines * (V(0, 0, 1) - nor)          # no creases in a forehead of twenty
    if man:          # the beard goes: pores of a shaven cheek instead of stubble, and a trace of its shade
        lips = step(0.55, 0.8, bump(0.5, 0.413, 0.066, 0.0185)) ; beard = np.maximum(step(0.1, 0.5, bump(0.5, 0.465, 0.17, 0.085)), step(0.15, 0.5, bump(0.5, 0.392, 0.085, 0.020))) * (1 - lips) * (1 - step(0.2, 0.6, NOSTRIL)) * step(0.371, 0.381, Y); beard = (beard * own_face)[..., None].astype("f4")
        clean = S(CLEAN[zlib.crc32(k.encode()) % 3]); fine += beard * 0.88 * (clean.fine - fine); mid += beard * 0.90 * (clean.mid - mid); nor += beard * 0.8 * (clean.nor * 2 - 1 - nor); ok = ok + beard[..., 0] * (clean.ok - ok); wide *= 1 - 0.8 * beard
    else: beard = np.zeros((N, N, 1), "f4")
    # below the face nothing but skin: necklaces, collars and loose hairs are laid out with skin from further up
    low = step(0.50, 0.53, Y) * (Y > 0.5); bad = binary_dilation((np.abs(gaussian_filter(fine @ W, 1.5)) > 0.16) | (np.abs(fine[..., 2] - fine[..., 0]) > 0.35) | (bad0 & (Y > 0.50)), iterations=7); bad |= marks; low = np.maximum(low, marks); ok2 = ok * (1 - low * gaussian_filter(bad.astype("f4"), 2).clip(0, 1))
    # ---- tone: ours, with the colours that a living face has in every light
    gain = (tone * F.hue(tone)).astype("f4"); a = rng.uniform(0.75, 1.25, 8).astype("f4"); face = (step(0.0, 1.0, (0.52 - Y) / 0.09) * step(0.0, 1.0, (0.30 - np.abs(X - 0.5)) / 0.10)).astype("f4")[..., None]
    slow = face * V(0.11, 0.070, 0.015)
    red = pair(0.095, 0.345, 0.050, 0.045) * a[0] + 0.9 * bump(0.5, 0.350, 0.040, 0.026) * a[1] + 0.8 * step(0.24, 0.30, np.abs(X - 0.5)) * (1 - step(0.40, 0.46, Y)) * step(0.20, 0.25, Y) * base.ok + 0.35 * bump(0.5, 0.470, 0.045, 0.025) * a[2]
    slow = slow + red[..., None].astype("f4") * (V(0.035, -0.065, -0.055) if tone > 0.17 else V(0.03, -0.045, -0.04)) + (bump(0.5, 0.17, 0.13, 0.05) * a[3])[..., None] * V(-0.02, 0.0, -0.035) + (pair(0.073, 0.296, 0.042, 0.016) * a[4])[..., None] * V(-0.05, -0.085, -0.055) + (pair(0.073, 0.250, 0.055, 0.016) * a[5])[..., None] * V(-0.05, -0.08, -0.09)
    slow = slow + (pair(0.270, 0.370, 0.040, 0.055) * blur(ear, 8))[..., None] * V(-0.20, -0.32, -0.34)
    over = np.clip((fine + mid) @ W - 0.16, 0, 2) * (1 - own_face); fine = fine - over[..., None]          # no glow beside hair
    if man: slow = slow + (pair(0.215, 0.275, 0.034, 0.045) * (1 - own_face) * (1 - ear))[..., None] * V(-0.42, -0.38, -0.30)          # shaven sides
    if man: slow = slow + beard * V(-0.055, -0.045, -0.02) * a[6]
    under = np.clip(pair(0.073, 0.300, 0.050, 0.022) * 1.6, 0, 1)[..., None]; fold = blur(fine, 5) * (1 - np.clip(feature * 1.5, 0, 1))[..., None] * own_face[..., None]; bag = np.maximum(0.45, 0.92 * under); mid = mid * (1 - 0.65 * under * own_face[..., None]) * (1 - 0.35 * bump(0.5, 0.30, 0.055, 0.06) * (1 - feature))[..., None]; fine = (fine - fold * bag) * (1 - 0.3 * under * own_face[..., None])          # nobody here is over 22
    grey = (mid @ W)[..., None]; wl = (wide @ W)[..., None]; keep = 0.55 + 0.45 * feature[..., None]
    slow = slow + np.clip(wl, -0.5, 0.5) * 0.14 * face + np.clip(wide - wl, -0.25, 0.25) * 0.22 * face + np.clip(grey, -0.5, 0.35) * (0.55 - 0.40 * step(0.455, 0.50, Y).astype('f4'))[..., None] + np.clip(mid - grey, -0.3, 0.3) * 0.75
    # no make-up on the lids
    lid = pair(0.075, 0.252, 0.075, 0.034)[..., None]; flat = (fine @ W)[..., None]
    if not man: fine = fine - (fine - flat) * 0.8 * np.clip(lid * 1.4, 0, 1) * own_face[..., None]
    del mid, wide, grey, wl, flat, fold, share, own_part, ot, bw, bm, bf; Skin.known.clear(); slow = slow.astype("f4"); fine = fine.astype("f4")
    # lips: their own lines, in the colour of blood below thin skin
    redness = fine[..., 0] - fine[..., 1]; lips = step(0.07, 0.24, gaussian_filter(redness, 3)) * step(0.35, 0.6, bump(0.5, 0.413, 0.075, 0.030)) * own_face; lips = gaussian_filter(lips.astype("f4"), 2.0); soft = (fine * lips[..., None]).sum((0, 1)) / max(lips.sum(), 1); want = LIPS[k[0]] * a[7] ** 0.5; fine = fine + lips[..., None] * (want - soft) * 0.75; lf = (fine - want) @ W; fine = fine - (np.clip(lf, 0, 1) * (0.78 if man else 0.45) * lips)[..., None]
    # dark hairs: brows and lashes as black as the hair on the head, skin between them stays skin
    dark = fine @ W; hairs = np.clip(np.maximum(step(0.10, 0.35, BROW), step(0.35, 0.6, EYES) * 0.5) * own_face, 0, 1); thick = gaussian_filter(np.clip(-dark - 0.10, 0, 1.2), 0.5) * hairs
    fine = np.where(hairs[..., None] > 0, fine * (1 - 0.5 * hairs[..., None] * np.clip(thick * 2, 0, 1)[..., None]) - (thick * ((1.0 if eyes == F.T else 1.25) if man else 1.15))[..., None] * V(0.90, 1.0, 1.06), fine)
    skin = np.exp(slow + fine * (1 - 0.05 * own_face[..., None])) * gain; sk = ok2[..., None]; plain = np.exp(slow * 0.6 + tiled) * gain
    # ---- hair: black, and it keeps its strands
    m = (part > 0.5) & (lum > 0.004) & head; mid_l = np.median(lum[m]) if m.any() else 0.1; m2 = (extra > 0.5) & (lum > 0.004); shine = np.clip(lum / max(mid_l, 1e-4), 0.05, 2.4)
    if m2.any(): shine = np.where(extra > 0.5, np.clip(lum / np.median(lum[m2]), 0.05, 2.4), shine)
    loose = ((1 - own_face) * okb * (0 if man else 1))[..., None] * np.clip(-(fine @ W) - 0.30, 0, 1)[..., None] * (Y < 0.5)[..., None]; skin = skin * np.exp(-loose * 2.2 * V(0.9, 1, 1.1))
    black = (0.0085 * shine ** 0.75)[..., None] * (np.array([1.12, 0.98, 0.90]) * (1 - brown) + np.array([2.9, 1.55, 0.85]) * brown); color = skin * np.maximum(sk, feature[..., None]) + plain * (1 - np.maximum(sk, feature[..., None]))
    # hair over skin: the darker one wins, hair by hair, so no grey film lies between them
    p = part[..., None]; del skin, plain, tiled, slow; color = np.exp(np.log(np.maximum(color, 1e-4)) * (1 - p) + np.log(np.maximum(black, 1e-4)) * p).astype("f4"); del black
    # ---- moles: a few small ones, somewhere else on each
    for _ in range(int(rng.integers(2, 6))):
        mx, my, r = rng.uniform(0.33, 0.67), rng.uniform(0.17, 0.60), rng.uniform(1.3, 3.4) / N * (1.0 if man else 0.85)
        i, j = int(my * N), int(mx * N)
        if feature[i, j] > 0.02 or part[i, j] > 0.05 or ok2[i, j] < 0.95: continue
        y0, x0 = i - 14, j - 14; d = np.hypot(X[y0:y0 + 28, x0:x0 + 28] - mx, (Y[y0:y0 + 28, x0:x0 + 28] - my) * rng.uniform(0.85, 1.2)); q = (1 - step(0.55, 1.35, d / r))[..., None] * rng.uniform(0.45, 0.85); color[y0:y0 + 28, x0:x0 + 28] *= 1 - q * np.array([0.52, 0.66, 0.72])
    # ---- eyes: one photograph, brown irises with a dark rim, as in photo_faces.py
    color = np.where(corner[..., None], base.raw * 0.42, color); cx, cy = 0.2647, 0.9307; r = np.hypot(X - cx, Y - cy); give = H.lin(pic(root, A, "head_color")).astype("f4"); edge = 0.0190; big = np.stack([map_coordinates(give[..., c], [(cy + (Y - cy) * 0.0170 / edge) * N - 0.5, (cx + (X - cx) * 0.0170 / edge) * N - 0.5], order=1) for c in range(3)], -1)          # the iris, a little larger than in the photograph
    ring = 1 - step(edge - 0.0008, edge + 0.0010, r); l = np.minimum((big @ W)[..., None], 0.35); iris = np.clip(l * 0.42, 0.003, 0.060) * V(1.75, 0.92, 0.45) * (1 - 0.60 * step(edge * 0.78, edge, r))[..., None] * (1 - 0.92 * (1 - step(0.0068, 0.0080, r)))[..., None]
    ball = V(0.50, 0.465, 0.43); inner = (1 - step(0.0265, 0.0330, r))[..., None]; white = give * V(0.98, 0.93, 0.88); grain = give @ W; grain = grain / np.maximum(gaussian_filter(grain, 10), 1e-3); white = white * (1 - inner) + ball * np.where(r > 0.030, np.clip(grain, 0.9, 1.05), 1)[..., None] * inner; eye_ = white * (1 - ring[..., None]) + iris * ring[..., None]; close = (1 - step(0.050, 0.056, r))[..., None]; color = color * (1 - close) + eye_ * close
    color *= 1 - close * (0.34 * (1 - step(cy - 0.020, cy - 0.004, Y)) + 0.16 * step(0.010, 0.024, np.abs(X - cx)))[..., None]
    rest = ((X < 0.20) & (Y > 0.59) | (X < 0.36) & (Y > 0.83))[..., None] * (1 - close); color = color * (1 - rest) + base.raw * rest * 0.42
    # ---- past the edge of each piece its colour goes on, so that no smaller size of the picture draws the black around it in
    to = distance_transform_edt(~inside, return_distances=False, return_indices=True); far = ~inside & ((rest[..., 0] + close[..., 0]) < 0.5); color[far] = color[to[0][far], to[1][far]]; part[far] = part[to[0][far], to[1][far]]
    gone = distance_transform_edt(~inside) ; gone = (step(20, 60, gone) * (rest[..., 0] < 0.5) * (close[..., 0] < 0.5))[..., None]; color = color * (1 - gone) + gain * 0.55 * gone; part = part * (1 - gone[..., 0]); rest2 = ~inside & (rest[..., 0] > 0.5) & (distance_transform_edt(~inside) > 24); color[rest2] = (0.02, 0.006, 0.005)
    save(k, color, nor, fine, part, close[..., 0], rest[..., 0], feature, own_face, ok2, lips, out, man, sizes); return gain


def raster(p, tri):
    """Points that some triangle of the head covers."""
    from PIL import ImageDraw
    im = Image.new("L", (N, N), 0); d = ImageDraw.Draw(im)
    for q in p[tri]: d.polygon([tuple(x) for x in q.tolist()], fill=1)
    return np.asarray(im) > 0


def v_up(v, uv, tri, eye):
    """Height above the eyes, drawn into the picture."""
    own, bary = F.raster(uv * 256, v[:, 2], tri, 256); h = (v[:, 1][tri[np.maximum(own, 0)]] * bary).sum(2) - eye.mean(0)[1]; h = np.where(own >= 0, h, 0); return np.asarray(Image.fromarray(h.astype("f4")).resize((N, N), Image.BILINEAR))


def save(k, color, nor, fine, part, close, rest, feature, face, ok, lips, out, man, sizes):
    im = np.clip(H.srgb(np.clip(color, 0, 1)), 0, 1).astype("f4"); im8 = Image.fromarray((im * 255 + 0.5).astype("u1")); im8.save(f"{out}/master/{k}_head.png", compress_level=1)
    # folds of older people stay soft, pores and lips stay as they are
    flat = np.array([0, 0, 1.0], "f4"); soft = blur(nor, 12); area = (face * (1 - feature))[..., None]; calm = flat + (soft - flat) * 0.55 + (nor - soft) * 1.0; nor = nor * (1 - area) + calm * area; hp = part[..., None]; nor = nor * (1 - 0.5 * hp) + flat * 0.5 * hp; nor /= np.maximum(np.linalg.norm(nor, axis=2, keepdims=True), 1e-3); nor[close > 0.5] = flat
    n = nor.reshape(N // 2, 2, N // 2, 2, 3).mean((1, 3)); n /= np.linalg.norm(n, axis=2, keepdims=True); Image.fromarray((np.clip(n * 0.5 + 0.5, 0, 1) * 255 + 0.5).astype("u1")).save(f"{out}/master/{k}_nor.png", compress_level=1)
    # src/actors/face.ts tells skin (0.24 to 0.52), hair (above), the mouth (above 0.895) and the eye (below 0.24) by these numbers
    g = 0.495 - 0.045 * bump(0.5, 0.30, 0.03, 0.10) - 0.035 * bump(0.5, 0.17, 0.10, 0.05) - 0.03 * bump(0.5, 0.47, 0.03, 0.03) - (0.05 if man else 0.10) * lips; pores = -np.clip(fine @ W, -0.12, 0.08) * 0.35 * (1 - feature) * ok; g = np.clip(g + pores, 0.34, 0.515); g = g * (1 - part) + 0.86 * part; g = np.where(close > 0.5, 0.10, np.where(rest > 0.5, 0.92, g)); a = np.zeros((N // 4, N // 4, 3), "u1"); a[..., 1] = (g.reshape(N // 4, 4, N // 4, 4).mean((1, 3)) * 255 + 0.5).astype("u1"); Image.fromarray(a).save(f"{out}/master/{k}_rough.png", compress_level=1)


if __name__ == "__main__":
    root, heads, out, *kinds = sys.argv[1:]; os.makedirs(out + "/master", exist_ok=True)
    for k in kinds or F.CAST: print(k, make(k, root, heads, out, None).round(3), flush=True); Skin.known.clear()

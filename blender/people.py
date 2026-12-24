"""The two students, with realistic heads.

Bodies, uniforms, rig and animation come from character.py. Heads, eyes, lashes, brows and hair are morphed from the
MakeHuman base mesh and its photographic textures (see NOTICE.md), then fitted to the neck and rig.
Usage: python people.py <makehuman-data public/data folder> [f|m|all] [out folder]
"""
import json
import math
import os
import re
import struct
import sys
import tempfile

import bpy
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import character as C

DATA = sys.argv[1]
LOOK = {
    "f": dict(hair="long01", brow="eyebrow001", lash="eyelashes03", skin="young_asian_female/textures/young_lightskinned_female_diffuse3.png", tone="#cf9b78", browk=0.70,
              morph={"macrodetails/asian-female-young": .72, "macrodetails/caucasian-female-young": .28, "head/head-oval": .35, "cheek/?-cheek-volume-inflate": .15, "chin/chin-width-min": .25,
                     "eyes/?-eye-size-big": .50, "eyebrows/eyebrows-angle-up": .35, "forehead/forehead-scale-vert-less": .35, "eyebrows/eyebrows-trans-vert-more": .25, "eyes/?-eye-eyefold-convex": .2, "nose/nose-scale-horiz-decr": .2, "nose/nose-volume-point": .15, "mouth/mouth-angles-up": .85, "cheek/?-cheek-inner-inflate": .2,
                     "mouth/mouth-lowerlip-volume-inflate": .25, "mouth/mouth-upperlip-volume-inflate": .2, "mouth/mouth-scale-horiz-incr": .1, "head/head-age-less": .25}),
    "m": dict(hair="short04", brow="eyebrow004", lash="eyelashes02", skin="young_asian_male/textures/young_lightskinned_male_diffuse3.png", tone="#c18a66", browk=0.62,
              morph={"macrodetails/asian-male-young": .66, "macrodetails/caucasian-male-young": .34, "chin/chin-jaw-drop-less": .15, "chin/chin-width-max": .12, "chin/chin-prominent-more": .15,
                     "cheek/?-cheek-bones-out": .2, "cheek/?-cheek-volume-deflate": .15, "eyes/?-eye-size-big": .32, "eyebrows/eyebrows-angle-up": .75, "forehead/forehead-scale-vert-less": .55, "eyebrows/eyebrows-trans-vert-more": .2, "nose/nose-hump-lesshump": .2, "nose/nose-width1-min": .2,
                     "mouth/mouth-angles-up": .80, "head/head-rectangular": .12, "head/head-age-less": .15}),
}


class Obj:
    """three.js JSON v3 mesh: quads and triangles with one UV layer."""

    def __init__(s, path):
        d = json.load(open(path)); s.meta = d["metadata"]; s.d = d
        s.v = np.array(d["vertices"], float).reshape(-1, 3); s.uv = np.array(d["uvs"][0], float).reshape(-1, 2)
        f, i, T, U, M = d["faces"], 0, [], [], []
        while i < len(f):
            t = f[i]; i += 1; n = 4 if t & 1 else 3
            a = f[i:i + n]; i += n; m = -1
            if t & 2: m = f[i]; i += 1
            if t & 4: i += 1
            u = [0] * n
            if t & 8: u = f[i:i + n]; i += n
            if t & 16: i += 1
            if t & 32: i += n
            if t & 64: i += 1
            if t & 128: i += n
            for k in ((0, 1, 2), (0, 2, 3))[:n - 2]: T.append([a[j] for j in k]); U.append([u[j] for j in k]); M.append(m)
        s.t, s.tu, s.m = np.array(T), np.array(U), np.array(M)

    def part(s, v, sel=None, mat="SKIN", name=""):
        t, u = (s.t, s.tu) if sel is None else (s.t[sel], s.tu[sel])
        key = np.stack([t.ravel(), u.ravel()], 1); uq, inv = np.unique(key, axis=0, return_inverse=True)
        n = C.vnormals(v, s.t if sel is None else t)
        return C.Part(v[uq[:, 0]], inv.reshape(-1, 3), n[uq[:, 0]], mat, s.uv[uq[:, 1]], np.ones((len(uq), 3)), name)


def morphed(look):
    base = Obj(f"{DATA}/models/human_full_size.json")
    names = sorted(json.load(open(f"{DATA}/../../src/json/targets/target-list.json"))["targets"]); idx = {n[13:-7]: i for i, n in enumerate(names)}
    raw = np.memmap(f"{DATA}/targets/targets.bin", np.int16, "r").reshape(len(names), -1)
    v = base.v.copy(); g = look["gender"]
    want = dict(look["morph"]); want[f"macrodetails/universal-{g}-young-averagemuscle-averageweight"] = 1.0
    for k, w in want.items():
        for n in ([k.replace("?", s) for s in "lr"] if "?" in k else [k]): v += raw[idx[n]].reshape(-1, 3) * 1e-3 * w
    return base, v


def fit_proxy(p, v):
    d = p.d; ref = np.array(d["ref_vIdxs"]); w = np.array(d["weights"], float); off = np.array(d["offsets"], float)
    if ref.ndim == 1: ref = np.stack([ref] * 3, 1); w = np.tile([1., 0, 0], (len(ref), 1))
    sc = np.ones(3)
    for i, k in enumerate(("x_scale", "y_scale", "z_scale")):
        q = p.meta.get(k) or d.get(k)
        if q: sc[i] = abs(v[int(q[0])][i] - v[int(q[1])][i]) / float(q[2])
    return (v[ref] * w[:, :, None]).sum(1) + off * sc


def pil_image(name, im, png=False):
    path = os.path.join(tempfile.gettempdir(), f"_{name}.{'png' if png else 'jpg'}")
    im.save(path, **({} if png else dict(quality=92))); b = bpy.data.images.load(path); b.name = name; b.pack(); return b


def recolour_hair(im, dark, light):
    a = np.asarray(im.convert("RGBA"), np.float32) / 255; l = a[..., :3] @ np.array([.3, .59, .11])
    k = a[..., 3] > .4; lo, hi = np.percentile(l[k], (3, 98)); t = np.clip((l - lo) / (hi - lo), 0, 1)[..., None] ** 1.2
    rgb = np.array(dark) * (1 - t) + np.array(light) * t
    # colour bleeds past the strands so that cut edges stay dark
    return Image.fromarray((np.dstack([rgb, a[..., 3]]) * 255).astype(np.uint8), "RGBA")


def heads(sex, B):
    """Head parts in the metre space of character.py, plus the textures they need."""
    L = dict(LOOK[sex]); L["gender"] = "female" if sex == "f" else "male"; F = sex == "f"; d = B.d
    base, v = morphed(L)
    joint = lambda n: v[base.meta["joint_pos_idxs"][n]].mean(0)
    eL, eR = joint("eye.L____head"), joint("eye.R____head")
    body = v[np.unique(base.t[base.m == 0])] if (base.m == 0).any() else v
    H = C.Head(sex)
    old_top = 1.62 if F else 1.73
    s = old_top / (body[:, 1].max() - body[:, 1].min()) * (1.03 if F else 1.02)
    eye = (H.E * V3(0, 1, 1)) * d.k + d.head_o
    mid = (eL + eR) / 2
    to = lambda q: np.stack([(q[:, 0] - mid[0]) * s, -(q[:, 2] - mid[2]) * s, (q[:, 1] - mid[1]) * s], 1) + eye + V3(0, .004, 0)
    unit = lambda q: (q - d.head_o) / d.k                                  # metres -> head units of character.py
    vm = to(v); ec = to(np.stack([eL, eR]))
    # ---- skin: head and neck only, eased onto the sculpted neck below the jaw
    z = unit(vm)[:, 2]; skinf = base.m == 0 if (base.m == 0).any() else np.ones(len(base.t), bool)
    top, full, cut = -9.5, -12.3, -14.6
    r = np.hypot(vm[:, 0], vm[:, 1] - d.neck[1])
    keep = skinf & (z[base.t] > cut - .6).all(1) & (r[base.t] < .14).all(1)
    ids = np.unique(base.t[keep]); q = unit(vm[ids])
    w = C.smoothstep(top, full, q[:, 2]); proj = C.project(H.skin, q.copy(), .07, 8)
    ok = np.linalg.norm(proj - q, axis=1) < 4; q = np.where(ok[:, None], q * (1 - w[:, None]) + proj * w[:, None], q)
    vm[ids] = q * d.k + d.head_o
    head = base.part(vm, keep, "SKIN", "face")
    # ---- eyes, lashes, brows
    def proxy(kind, n): p = Obj(f"{DATA}/proxies/{kind}/{n}/{n}.json"); return p, to(fit_proxy(p, v))
    pe, ve = proxy("eyes", "Low-Poly"); eyes = pe.part(ve, None, "EYES", "eyes")
    pl, vl = proxy("eyelashes", L["lash"]); lash = pl.part(vl, None, "FACECARD", "lashes"); lash.uv = lash.uv * [1, .5]
    pb, vb = proxy("eyebrows", L["brow"]); brow = pb.part(vb, None, "FACECARD", "brows"); brow.uv = brow.uv * [1, .5] + [0, .5]
    n = brow.n; brow.v = brow.v + n * np.sign((n * V3(0, -1, 0)).sum(1))[:, None] * .0006
    ph, vh = proxy("hair", L["hair"]); hair = ph.part(vh, None, "HAIR", "hairlong" if F else "haircap")
    if F:
        for _ in range(2):
            c = C.compact(hair); keepv = c.v.copy(); C.push_out(B.shirt_solid, c, .010); c.v = np.where((unit(keepv)[:, 2] < -9)[:, None], c.v, keepv); hair = c
        hair.name = "hairlong"; hair.n = C.vnormals(hair.v, hair.t)
    else:
        # barber's cut: fuller on top, sides taken down to a skin fade
        rel = hair.v - eye
        hair.v = hair.v + V3(0, -.35, 1) * (.011 * C.smoothstep(.055, .10, rel[:, 2]) * C.smoothstep(.09, -.03, rel[:, 1]))[:, None]
        line = .050 + .010 * C.smoothstep(.05, .13, rel[:, 1]) + .014 * C.smoothstep(.085, .060, rel[:, 1])
        hair.t = hair.t[((rel[:, 2] > line) | (rel[:, 1] < .004))[hair.t].all(1)]; hair = C.compact(hair); hair.name = "haircap"
    # ---- scalp: solid under the hair, fading to skin on his sides and nape
    rel = head.v - eye
    if F:
        k = np.full(len(head.v), 9.0)
        for i in range(0, len(head.v), 400): k[i:i + 400] = np.sqrt(((head.v[i:i + 400, None] - hair.v[None]) ** 2).sum(2)).min(1)
        sh = C.smoothstep(.012, .004, k) * C.smoothstep(.040, .070, rel[:, 1]) * C.smoothstep(-.02, .02, rel[:, 2])
        sh = np.maximum(sh, C.smoothstep(.075, .085, rel[:, 2]))
    else:
        side = C.smoothstep(.038, .050, rel[:, 1] + .55 * np.clip(rel[:, 2] - .034, 0, .04) - .10 * np.clip(rel[:, 2], -.02, .03))
        sh = np.maximum(side * C.smoothstep(-.035, .048, rel[:, 2] + .012 * C.smoothstep(.09, .13, rel[:, 1])) ** 1.5 * .97, C.smoothstep(.072, .082, rel[:, 2]))
        ear = (np.abs(head.v[:, 0]) > .068) & (rel[:, 2] < .032) & (rel[:, 1] > .05) & (rel[:, 1] < .115)
        sh = np.where(ear, 0, sh)
    head.col = np.ones((len(head.v), 3)) * (1 - sh[:, None] * np.array([.86, .88, .89]))
    # ---- textures
    im = Image.open(f"{DATA}/skins/{L['skin']}").convert("RGB"); W = im.width
    u0, v0 = head.uv.min(0) - .006; u1, v1 = head.uv.max(0) + .006; side = max(u1 - u0, v1 - v0)
    crop = im.crop((int(u0 * W), int((1 - v0 - side) * W), int((u0 + side) * W), int((1 - v0) * W))).resize((1024, 1024), Image.LANCZOS)
    u0, v0, side = int(u0 * W) / W, 1 - int((1 - v0) * W) / W, (int((u0 + side) * W) - int(u0 * W)) / W
    head.uv = (head.uv - [u0, v0]) / side
    a = np.asarray(crop, np.float32) / 255
    rng = np.random.default_rng(3); g = Image.fromarray((rng.random((1024, 1024)) * 255).astype(np.uint8))
    fine = np.asarray(g.filter(ImageFilter.GaussianBlur(1.1)), np.float32) / 255 - .5; mott = np.asarray(g.filter(ImageFilter.GaussianBlur(9)), np.float32) / 255 - .5
    tone = C.rgbhex(L["tone"]); f_ = unit(head.v); sel = (f_[:, 1] < -6) & (f_[:, 2] > 2.2) & (f_[:, 2] < 6) & (np.abs(f_[:, 0]) < 4)
    ref = np.median(a[np.clip(((1 - head.uv[sel, 1]) * 1023).astype(int), 0, 1023), np.clip((head.uv[sel, 0] * 1023).astype(int), 0, 1023)], 0)
    a = np.clip(a / ref, 0, 1.3) * tone * (1 + .20 * fine[..., None] + .16 * mott[..., None] * np.array([1, .8, .7]))
    skin = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    e = np.asarray(Image.open(f"{DATA}/proxies/eyes/Low-Poly/textures/brownlight_eye.png").convert("RGB"), np.float32) / 255
    sat = np.clip((e[..., 0] - e[..., 2]) * 5 - .45, 0, 1)[..., None]
    e = e * (1 - sat) * np.array([.93, .91, .90]) + sat * e * np.array([.66, .52, .48])
    card = Image.new("RGBA", (512, 1024))
    def dark(path, k, c): t = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255; return Image.fromarray((np.dstack([np.ones(t.shape[:2] + (3,)) * c, np.clip(t[..., 3] * k, 0, 1)]) * 255).astype(np.uint8), "RGBA")
    card.paste(dark(f"{DATA}/proxies/eyebrows/{L['brow']}/textures/{L['brow']}.png", L["browk"], np.array([.12, .085, .07])), (0, 0))
    card.paste(dark(f"{DATA}/proxies/eyelashes/{L['lash']}/textures/{L['lash']}.png", .85, np.array([.03, .025, .022])), (0, 512))
    hp = f"{DATA}/proxies/hair/{L['hair']}/textures/{L['hair']}_diffuse.png"
    tex = dict(SKIN=(skin, False), EYES=(Image.fromarray((np.clip(e, 0, 1) * 255).astype(np.uint8)), False), FACECARD=(card, True), HAIR=(recolour_hair(Image.open(hp), (.018, .014, .013), (.27, .215, .185)), True))
    # ---- weights: jaw stays still, upper lids blink
    q = unit(head.v); hd = C.smoothstep(-13.5, -8.0, q[:, 2] - .35 * (q[:, 1] - 2)); ch = C.smoothstep(-15.5, -20.5, q[:, 2]) * (1 - hd)
    def lids(p, w0):
        W_ = {"head": w0.copy()}
        for i, n in enumerate(("eyelid_L", "eyelid_R")):
            r_ = p.v - ec[i]; D = np.linalg.norm(r_, axis=1); el = np.degrees(np.arctan2(r_[:, 2], -r_[:, 1]))
            w_ = C.smoothstep(62, 26, el) * C.smoothstep(-4, 7, el) * C.smoothstep(.0215, .0165, D) * (r_[:, 1] < 0)
            W_[n] = w_; W_["head"] = W_["head"] - w_ * w0
        return W_
    head.w = lids(head, hd); head.w["neck"] = 1 - hd - ch; head.w["chest"] = ch
    lash.w = lids(lash, np.ones(len(lash.v))); brow.w = {"head": np.ones(len(brow.v))}; eyes.w = {"head": np.ones(len(eyes.v))}
    if not F: hair.w = {"head": np.ones(len(hair.v))}
    print(f"[{sex}] head {len(head.t)} hair {len(hair.t)} eyes {len(eyes.t)} scale {s:.4f} eye gap {np.linalg.norm(ec[0] - ec[1]) * 1000:.0f} mm")
    return H, [head, eyes, lash, brow, hair], tex, tone


V3 = lambda *a: np.array(a, float)
C.rgbhex = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
TEXTURES = {}
_head_parts, _image, _palette = C.head_parts, C.image, C.palette


def build(sex):
    """character.build with the sculpted head replaced above the collar."""
    keep = {}
    def head_parts(sx):
        H, parts = _head_parts(sx); p = parts[0]
        sel = (p.v[p.t][:, :, 2] < -12.4).all(1); p.t = p.t[sel]; low = C.compact(p); low.name = "head"; low.mat = "SKIN2"
        low.col = low.col * C.srgb(LOOK[sx]["tone"])
        keep["low"] = low; return H, [low]
    C.COLOR_SKIN_F, C.COLOR_SKIN_M = LOOK["f"]["tone"], LOOK["m"]["tone"]
    C.head_parts = head_parts; hf, hm = C.hair_f, C.hair_m
    ties = []
    C.hair_f = lambda H: ([], None); C.hair_m = lambda H: ([], None)
    B0 = C.Body(sex)
    H, new, tex, tone = heads(sex, B0); TEXTURES.clear(); TEXTURES.update(tex)
    orig_shirt = C.shirt_parts
    C.shirt_parts = lambda B: new + orig_shirt(B)
    try: out = _build(sex)
    finally: C.head_parts, C.hair_f, C.hair_m, C.shirt_parts = _head_parts, hf, hm, orig_shirt
    top = max(p.v[:, 2].max() for p in new)
    B, H, parts, bn, sk, sc = out
    return B, H, parts, bn, sk, C.HEIGHT[sex] / top


_build = C.build


def image(name, a, jpg=True):
    k = {"skin": "SKIN", "eyes": "EYES", "hair": "HAIR"}[name]
    return pil_image(name, *TEXTURES[k])


def alpha_pass(path):
    """Adds the card texture and cut-out alpha, which the material code of character.py does not know about."""
    b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); rest = b[28 + n:]
    for m in j["materials"]:
        if m["name"] == "HAIR": m["alphaMode"] = "MASK"; m["alphaCutoff"] = .16; m["doubleSided"] = True
        if m["name"] == "FACECARD": m["alphaMode"] = "BLEND"; m.pop("alphaCutoff", None); m["doubleSided"] = True
        if m["name"] == "SKIN": m["pbrMetallicRoughness"]["roughnessFactor"] = .52
    t = json.dumps(j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4)
    open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(t) + len(rest)) + struct.pack("<II", len(t), 0x4E4F534A) + t + struct.pack("<II", len(rest), 0x004E4942) + rest)


def main():
    who = sys.argv[2] if len(sys.argv) > 2 else "all"; out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(C.ROOT, "public", "models")
    C.build, C.image = build, image
    C.MATS = {"SKIN": .52, "SKIN_BODY": .56, "EYES": .05, "HAIR": .60, "FACECARD": .7, "CLOTH": .88, "LEATHER": .38, "BACKPACK": .80}
    C.palette = lambda F: {**_palette(F), "FACECARD": ("FACECARD", "#ffffff")}
    # character.export builds its texture table from fixed names; route the extra one through the same call
    src = open(C.__file__).read(); i = src.index("def export(sex, path=None):"); j = src.index('if __name__ == "__main__":'); body = src[i:j]
    body = body.replace('"HAIR": image("hair", hair_texture(COLOR_HAIR_F if F else COLOR_HAIR_M))}', '"HAIR": image("hair", None), "FACECARD": pil_image("card", *TEXTURES["FACECARD"])}')
    body = re.sub(r'image\("skin", H\.texture\(.*?\)\)', 'image("skin", None)', body, flags=re.S).replace('image("eyes", eye_texture(F), False)', 'image("eyes", None)')
    body = body.replace('nt.links.new(tx.outputs[0], bs.inputs["Base Color"])', 'nt.links.new(tx.outputs[0], bs.inputs["Base Color"]); (m in ("HAIR", "FACECARD")) and nt.links.new(tx.outputs[1], bs.inputs["Alpha"])')
    C.TEXTURES, C.pil_image = TEXTURES, pil_image
    exec(compile(body, "export", "exec"), C.__dict__)
    for s in (("f", "m") if who == "all" else (who,)):
        p = os.path.join(out, f"student_{s}.glb"); C.export(s, p); alpha_pass(p); print("done", p, os.path.getsize(p) / 1e6)


if __name__ == "__main__":
    main()

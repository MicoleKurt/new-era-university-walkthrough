"""lace.py : the ID lace of 2023 (S/refs/people/2023_ced_lanyards_close.jpg) for everybody who has a card: made/lace/lace.webp and, for each look, a flat band of 2 cm over the shirt,
the stitched blue tab, the black strap with its buckle and the second blue piece with the seal down to the card. Reads dump/. lace.mjs puts them in."""
import bpy, json, sys
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from PIL import ImageDraw, ImageFont, ImageFilter
from comps import *
BLUE, NIGHT, WINE = (58, 60, 146), (44, 45, 116), (102, 40, 108)
W, HH = 1024, 256; ROW = {'f': (2, 92), 'm': (96, 186)}; LEN = {'f': .205, 'm': .275}; WIDE = .0205
unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
def words(px, wide, big=True):
    """The name in bold condensed capitals, `wide` pixels long and `px` high."""
    f = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', 200); t = 'NEW ERA UNIVERSITY'; b = f.getbbox(t, stroke_width=7); im = Image.new('L', (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(im).text((-b[0], -b[1]), t, font=f, fill=255, stroke_width=7); return im.resize((wide, px), Image.LANCZOS)
def seal(px, size=None):
    card = next(p for p in json.load(open(f'{K}/dump/student_f/parts.json'))['parts'] if p['mat'] == 'CARD'); im = Image.open(f"{K}/dump/student_f/t{card['tex']}.webp").convert('L').crop((43, 130, 170, 257)); im = im.resize((px, px), Image.LANCZOS); m = Image.new('L', (px * 4, px * 4)); ImageDraw.Draw(m).ellipse((4, 4, px * 4 - 5, px * 4 - 5), fill=255); return im, m.resize((px, px), Image.LANCZOS)
def picture():
    r = np.random.default_rng(4); im = Image.new('RGB', (W, HH), BLUE); D = ImageDraw.Draw(im)
    for k, (y0, y1) in ROW.items():
        h, mm = y1 - y0, W / LEN[k] / 1000
        for x in range(W):                    # turns towards purple-red at the neck
            t = np.clip((x / mm / 1000 - LEN[k] * .80) / (LEN[k] * .20), 0, 1); D.line((x, y0 - 2, x, y1 + 2), fill=tuple(int(a + (b - a) * t) for a, b in zip(BLUE, WINE)))
        x = (5 if k == 'f' else 8) * mm
        while x < W:
            w = int((126 if k == 'f' else 150) * mm); t = words(int(h * .60), w); im.paste((246, 246, 250), (int(x), y0 + int(h * .12)), t)
            # the small print beside it cannot be read in the photograph, so it cannot be read here
            q = x + 4 * mm
            while q < x + w - 6 * mm:
                l = r.uniform(3, 9) * mm
                for z in np.arange(q, q + l, .75 * mm): D.rectangle((z, y0 + h * (.815 if r.random() < .8 else .79), z + .42 * mm, y0 + h * .875), fill=(196, 198, 226))
                q += l + 1.3 * mm
            x += w + 5 * mm; s = int(h * .80); g, m = seal(s); gold = Image.merge('RGB', [g.point(lambda v, a=a, b=b: int(b + (a - b) * min(1, v / 235))) for a, b in ((244, 92), (232, 84), (196, 120))]); im.paste(gold, (int(x), y0 + (h - s) // 2), m); x += s + 6 * mm
        for y in (y0 + 3, y1 - 4): D.line((0, y, W, y), fill=NIGHT)
    # tab (0-200), black strap (210-330), piece with the seal (340-540)
    y0, y1 = 192, 254; D.rectangle((0, 188, W, 256), fill=BLUE)
    for x in (10, 188): [D.line((x, y, x, y + 4), fill=(150, 152, 214), width=2) for y in range(y0, y1, 8)]
    for y in (196, 249): [D.line((x, y, x + 5, y), fill=(150, 152, 214), width=2) for x in range(10, 188, 9)]
    D.line((14, 198, 184, 247), fill=NIGHT, width=2); D.line((14, 247, 184, 198), fill=NIGHT, width=2)
    D.rectangle((205, 186, 335, 256), fill=(17, 17, 19)); [D.line((x, 188, x, 256), fill=(27, 27, 30)) for x in range(206, 335, 5)]; D.rectangle((246, 188, 296, 256), fill=(30, 30, 33)); D.rectangle((252, 200, 290, 244), outline=(62, 62, 66), width=3)
    s = 50; g, m = seal(s); gold = Image.merge('RGB', [g.point(lambda v, a=a, b=b: int(b + (a - b) * min(1, v / 235))) for a, b in ((244, 92), (232, 84), (196, 120))]).rotate(90); im.paste(gold, (415, 198), m)
    D.rectangle((560, 188, 640, 256), fill=(120, 124, 130))
    D.rectangle((660, 188, 760, 256), fill=NIGHT)
    os.makedirs(f'{K}/made/lace', exist_ok=True); im.save(f'{K}/made/lace/lace.png'); im.save(f'{K}/made/lace/lace.webp', quality=88, method=6); return im
class Build:
    def __init__(me): me.v, me.n, me.uv, me.t, me.c = [], [], [], [], 0
    def grid(me, P, N, U):
        a, b = P.shape[:2]; i = np.arange(a * b).reshape(a, b) + me.c; q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); p0, p1, p2 = (P.reshape(-1, 3)[t[:200, k] - me.c] for k in range(3))
        if (np.cross(p1 - p0, p2 - p0) * N.reshape(-1, 3)[t[:200, 0] - me.c]).sum() < 0: t = t[:, ::-1]
        me.v.append(P.reshape(-1, 3)); me.n.append(unit(N).reshape(-1, 3)); me.uv.append(U.reshape(-1, 2)); me.t.append(t); me.c += a * b
def lay(f, name, bodies):
    girl = f[7 if f.startswith('people') else 8] == 'f'; k = 'f' if girl else 'm'; V, UV, T, C, Q, WW, src, names = [], [], [], [], [], [], [], None; off = 0
    for d, p, A in bodies:
        v = A('POSITION', 3); cnt = len(v); u = A('TEXCOORD_0', 2) if 'TEXCOORD_0' in p['attrs'] else np.zeros((cnt, 2)); c = A('COLOR_0', len(np.fromfile(f"{K}/dump/{f}/{p['id']}_COLOR_0.f32", 'f4')) // cnt)[:, :3] if 'COLOR_0' in p['attrs'] else np.ones((cnt, 3)); t = np.fromfile(f"{K}/dump/{f}/{p['id']}_I.u32", 'u4').reshape(-1, 3).astype(int)
        V.append(v); UV.append(u); C.append(c); T.append(t + off); Q.append(A('JOINTS_0', 4).astype(int)); WW.append(A('WEIGHTS_0', 4)); src += [p['mat']] * cnt; off += cnt; names = p['joints']
    v, uv, c, t, q, w = (np.concatenate(x) for x in (V, UV, C, T, Q, WW)); src = np.array(src); comp = comps(v, t); band, cloth, over, card = [], np.zeros(len(v), bool), np.zeros(len(v), bool), None
    for i in np.unique(comp):
        m = comp == i; lo, hi, ulo, uhi = v[m].min(0), v[m].max(0), uv[m].min(0), uv[m].max(0); mat = src[m][0]
        if (mat == 'LANYARD' or (mat.startswith('BODY') and ulo[0] > .43 and uhi[0] < .725 and ulo[1] > .27 and uhi[1] < .42)) and m.sum() > 40: band.append(m)
        elif mat == 'CARD' or (mat.startswith('BODY') and ulo[0] > .72 and uhi[1] < .44 and ulo[1] > .11 and hi[2] - lo[2] < .02): card = m
        elif mat == 'CLOTH' or (mat.startswith('BODY') and uhi[1] > .6): cloth |= m
        elif lo[1] > 1.15 and hi[0] - lo[0] > .15 and lo[0] > -.16 and hi[0] < .16: over |= m           # collars and their trimming
        elif girl and lo[1] < hi[1] - .02 and abs(lo[0] + hi[0]) < .012 and hi[0] < .045 and lo[2] > .08 and c[m].mean() < .12 and m.sum() > 60: cloth |= m      # the tie
    # a bag may have cut a band in two
    band = [np.any([m for m in band if np.sign(v[m][:, 0].mean()) == g], axis=0) for g in (-1, 1) if any(np.sign(v[m][:, 0].mean()) == g for m in band)]
    if len(band) != 2 or card is None: print(name, 'has no lace'); return None
    tree = lambda m: BVHTree.FromPolygons(v.tolist(), t[m[t].all(1)].tolist()); under, above = tree(cloth), tree(over) if over.any() else None
    def front(tr, x, y):
        h = tr.ray_cast(Vector((x, y, .5)), Vector((0, 0, -1))) if tr else (None,); return h[0][2] if h[0] is not None else None
    B = Build(); ylow = min(v[m][:, 1].min() for m in band); half = WIDE / 2; top = []
    for m in band:
        p = v[m]; side = np.sign(p[:, 0].mean()); ys = np.linspace(p[:, 1].min() + .006, p[:, 1].max() - .004, 60); mid = np.array([np.median(p[abs(p[:, 1] - y) < .006], 0) if (abs(p[:, 1] - y) < .006).sum() > 2 else [np.nan] * 3 for y in ys]); ok = ~np.isnan(mid[:, 0]); ys = ys[ok]; mid = mid[ok]
        fit = np.polynomial.polynomial.polyfit(ys - ys[0], mid[:, 0], 3); yy = np.linspace(ys[0] - .004, ys[-1], 34 if girl else 44); xc = np.polynomial.polynomial.polyval(yy - ys[0], fit); xc = np.where(xc * side < .0015, .0015 * side, xc); zo = np.interp(yy, ys, mid[:, 2])
        way = unit(np.stack([np.gradient(xc), np.gradient(yy)], 1)); across = np.stack([way[:, 1], -way[:, 0]], 1); e = np.linspace(-1, 1, 5); X = xc[:, None] + across[:, :1] * e * half; Y = yy[:, None] + across[:, 1:] * e * half; Z = np.zeros_like(X); lid = np.full_like(X, 9.)
        for i in range(len(yy)):
            for j in range(5):
                z = front(under, X[i, j], Y[i, j]); Z[i, j] = z if z is not None and z > zo[i] - .03 else zo[i] - .0015; h = front(above, X[i, j], Y[i, j]); lid[i, j] = h if h is not None else 9.
        # the band is stiffer than cotton: it lies on the high places and spans the hollows
        need = Z + .0016; A = np.stack([np.ones(5), e], 1); flat = np.array([A @ np.linalg.lstsq(A, z, rcond=None)[0] for z in need]); flat += np.maximum(0, (need - flat).max(1))[:, None] * .85
        from scipy.ndimage import gaussian_filter1d as g1, maximum_filter1d as mx
        soft_ = g1(flat, 1.6, axis=0, mode='nearest'); Z = np.maximum(soft_, need) if True else soft_; Z = g1(Z, .7, axis=0, mode='nearest'); Z = np.where(lid < 8, np.minimum(Z, np.maximum(lid - .0012, need - .0010)), Z)
        Z += .0009 if side > 0 else 0       # one end lies on the other where they meet
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.stack([xc, yy, Z[:, 2]], 1), axis=0), axis=1))]); y0, y1 = ROW[k]; P = np.stack([X, Y, Z], 2); du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); N = unit(np.cross(dv, du)); N *= np.sign(N[..., 2:3].mean())
        U = np.stack([np.repeat((s / LEN[k])[:, None], 5, 1), np.broadcast_to((y0 + (y1 - y0) * (e + 1) / 2) / HH, X.shape)], 2); B.grid(P, N, np.clip(U, 0, 1)); top.append((s[-1], Z[0, 2]))
        for j in (0, 4):                    # an edge, so that it is not a sheet of paper
            E = np.stack([P[:, j], P[:, j] - N[:, j] * .0011], 1); M = np.stack([dv[:, j] * (1 if j else -1)] * 2, 1); B.grid(E, unit(M), np.stack([np.full((len(yy), 2), .70), np.full((len(yy), 2), .87)], 2))
    # tab, strap, second blue piece down to the clip of the card
    cv = v[card]; ctop = cv[:, 1].max(); cz = cv[:, 2].max(); hook = ctop + .020; z0 = max(t_[1] for t_ in top) + .0012; ys = np.array([ylow + .016, ylow - .010, ylow - .010, ylow - (ylow - hook) * .52, ylow - (ylow - hook) * .52, hook]); wide = [.0105, .0105, .0078, .0078, .0100, .0100]; us = [(0, 200), (208, 332), (342, 540)]
    for i in range(3):
        a, b = ys[2 * i], ys[2 * i + 1]; hy = np.linspace(a, b, 4); e = np.linspace(-1, 1, 3); X = np.repeat((e * wide[2 * i])[None], 4, 0); Y = np.repeat(hy[:, None], 3, 1); Z = np.empty_like(X)
        for r in range(4):
            zz = [front(under, x, hy[r]) or 0 for x in X[r]]; f_ = np.clip((ylow + .016 - hy[r]) / (ylow + .016 - hook), 0, 1); Z[r] = max(z0 + (cz + .001 - z0) * f_, max(zz) + .0065 + .009 * np.sin(np.pi * min(1, f_ * 1.15))) + (.0008 if i == 0 else 0 if i == 1 else .0006)
        P = np.stack([X, Y, Z], 2); N = np.zeros_like(P); N[..., 2] = 1; N[..., 0] = e * .25; u0, u1 = us[i]; U = np.stack([(u0 + (u1 - u0) * np.linspace(1, 0, 4)[:, None] + 0 * X) / W, np.broadcast_to((192 + 62 * (e + 1) / 2) / HH, X.shape)], 2); B.grid(P, N, U)
        for j in (0, 2): E = np.stack([P[:, j], P[:, j] - [0, 0, .0022]], 1); M = np.zeros_like(E); M[..., 0] = 1 if j else -1; B.grid(E, M, np.stack([np.full((4, 2), (.26 if i == 1 else .70)), np.full((4, 2), .87)], 2))
    lower = sum(len(a) for a in B.v[:6]); P, N, U, TT = (np.concatenate(x) for x in (B.v, B.n, B.uv, B.t))
    # it goes where the shirt goes; the lower end like the card
    from scipy.spatial import cKDTree
    ci = np.nonzero(cloth)[0]; dd, ii = cKDTree(v[ci]).query(P, 8); nb = len(names); full = np.zeros((len(v), nb)); np.add.at(full, (np.arange(len(v))[:, None], q), w); h = 1 / (.004 + dd); weight = (full[ci[ii]] * h[..., None]).sum(1) / h.sum(1, keepdims=True); cw = full[card].mean(0); f_ = np.clip((ylow + .01 - P[:, 1]) / .04, 0, 1)[:, None]; weight = weight * (1 - f_) + cw * f_
    for y in np.unique(np.round(P[lower:, 1], 5)): m = np.zeros(len(P), bool); m[lower:] = abs(P[lower:, 1] - y) < 2e-5; weight[m] = weight[m].mean(0)      # these pieces do not twist
    best = np.argsort(-weight, 1)[:, :4]; bw = np.take_along_axis(weight, best, 1); bw /= bw.sum(1, keepdims=True); np.savez(f'{K}/made/lace/{name}.npz', v=P, n=N, uv=U, t=TT, j=best, w=bw)
    print(name, 'band', round(float(top[0][0]) * 100, 1), round(float(top[1][0]) * 100, 1), 'cm;', len(P), 'points', len(TT), 'triangles'); return dict(file=f, look=name, joints=names, ylow=float(ylow), hook=float(hook), n=len(P))
if __name__ == '__main__':
    picture(); out = []
    for f in FILES:
        by = {}
        for d, p, A in parts(f):
            if p['node'].startswith('Crowd_') and p['mat'].startswith('BODY'): by[p['node'].split('_')[1]] = [(d, p, A)]
            elif p['node'] == 'Student_Mesh' and p['mat'] in ('CLOTH', 'TRIM', 'CARD', 'LANYARD'): by.setdefault(f, []).append((d, p, A))
        for name, bodies in by.items():
            e = lay(f, name, bodies)
            if e: out.append(e)
    if not out: sys.exit('Nobody wears an old lace any more.')
    for e in out:
        z = np.load(f"{K}/made/lace/{e['look']}.npz"); bw = np.round(z['w'] * 255).astype(int); bw[:, 0] += 255 - bw.sum(1)
        for s, a, ty in (('v', z['v'], 'f4'), ('n', z['n'], 'f4'), ('uv', z['uv'], 'f4'), ('t', z['t'], 'u2'), ('j', z['j'], 'u1'), ('w', bw, 'u1')): a.astype(ty).tofile(f"{K}/made/lace/{e['look']}_{s}.bin")
    json.dump(out, open(f'{K}/made/lace/list.json', 'w'))

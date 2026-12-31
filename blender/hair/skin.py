"""skin.py : clearer creases, knuckles and nails on the hands, calmer painted folds and a real button band on the shirts. Reads dump/ (pdump.mjs), writes made/skin/<look>_body.webp and _bnor.webp.
Everything is found by where a point of the picture lies on the body, so it works for any cut."""
import json, sys
import numpy as np
from scipy.ndimage import gaussian_filter as G, binary_dilation, minimum_filter
from heads import K, FILES
from PIL import Image
import os
UNIFORM = {'m2', 'm3', 'm4', 'm5', 'm6', 'm11'}
def places(uv, t, v, n, size):
    """Where on the body each pixel lies, and which way it faces."""
    out = np.full((size, size, 6), np.nan, 'f4'); a = np.concatenate([v, n], 1); q = uv * size - .5
    for i in t:
        p = q[i]; lo = np.maximum(np.floor(p.min(0)).astype(int) - 1, 0); hi = np.minimum(np.ceil(p.max(0)).astype(int) + 2, size)
        if (hi <= lo).any(): continue
        e, f = p[1] - p[0], p[2] - p[0]; d = e[0] * f[1] - e[1] * f[0]
        if abs(d) < 1e-6: continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); x, y = X - p[0][0], Y - p[0][1]; b = (x * f[1] - y * f[0]) / d; c = (y * e[0] - x * e[1]) / d; s = 1.2 / max(np.sqrt(abs(d)), 1); ok = (b > -s) & (c > -s) & (b + c < 1 + s)
        out[Y[ok], X[ok]] = (1 - b - c)[ok][:, None] * a[i[0]] + b[ok][:, None] * a[i[1]] + c[ok][:, None] * a[i[2]]
    return out
def soft(img, mask, s):
    m = G(mask.astype('f4'), s) + 1e-4; return np.stack([G(img[..., i] * mask, s) / m for i in range(img.shape[2])], 2)
def main():
    os.makedirs(f'{K}/made/skin', exist_ok=True); sheet = []
    for f in FILES[:6]:
        d = json.load(open(f'{K}/dump/{f}/parts.json')); bone = {b['n']: np.array(b['w']) for b in d['bones']}
        for p in d['parts']:
            if not p['node'].startswith('Crowd_') or not p['mat'].startswith('BODY'): continue
            k = p['mat'][5:]; A = lambda s, z: np.fromfile(f"{K}/dump/{f}/{p['id']}_{s}.f32", 'f4').reshape(-1, z); src = Image.open(f"{K}/dump/{f}/t{p['tex']}.webp"); alpha = src.convert('RGBA').split()[3]; img = np.asarray(src.convert('RGB')).astype('f4') / 255; nor = np.asarray(Image.open(f"{K}/dump/{f}/t{p['nor']}.webp").convert('RGB')).astype('f4') / 255; N = len(img)
            at = places(A('TEXCOORD_0', 2), np.fromfile(f"{K}/dump/{f}/{p['id']}_I.u32", 'u4').reshape(-1, 3), A('POSITION', 3), A('NORMAL', 3), N); P, Q = at[..., :3], at[..., 3:]; yy, xx = np.mgrid[0:N, 0:N] / N; known = ~np.isnan(P[..., 0]); P = np.nan_to_num(P, nan=9.)
            # hands: the picture holds the fine creases, but faded
            wrist = np.minimum(np.linalg.norm(P - bone['hand_L'], axis=2), np.linalg.norm(P - bone['hand_R'], axis=2)); hand = (xx < .4385) & (yy > .06) & (yy < .4385) & known & (wrist < .24); area = binary_dilation(hand, iterations=3)
            fade = np.clip(G(((wrist > .012) & hand).astype('f4'), 6) * 1.5 - .25, 0, 1)[..., None] * area[..., None]
            small, large = soft(img, area, 2.2), soft(img, area, 9); fine, mid = img - small, small - large; r = np.sqrt((fine[hand] ** 2).mean()); gain = np.clip(.016 / r, 1.3, 2.3); r2 = np.sqrt((mid[hand] ** 2).mean()); gain2 = np.clip(.030 / r2, 1.0, 1.55)
            crease = np.clip(-(mid + fine * .5).mean(2, keepdims=True) * 9, 0, 1)
            new = large + mid * gain2 + fine * gain; new = new * (1 + crease * np.array([.03, -.07, -.09]))      # blood shows in the folds
            joints = [bone[b + s] for b in ('index2_', 'others2_', 'thumb2_', 'index1_', 'others1_') for s in 'LR' if b + s in bone]; red = sum(np.exp(-(np.linalg.norm(P - j, axis=2) / .011) ** 2) for j in joints); new *= 1 + np.clip(red, 0, 1)[..., None] * np.array([.03, -.045, -.05])
            img = img * (1 - fade) + np.clip(new, 0, 1) * fade; h = G((new * area[..., None]).mean(2), .8); gx, gy = np.gradient(h, axis=1), np.gradient(h, axis=0); inner = G(area.astype('f4'), 2) > .98
            nx, ny = nor[..., 0] * 2 - 1, nor[..., 1] * 2 - 1; nx = nx - np.clip(gx * 5, -.5, .5) * inner * fade[..., 0]; ny = ny + np.clip(gy * 5, -.5, .5) * inner * fade[..., 0]
            # shirts: the folds painted into white cotton stand still in any light, so most of them go. Seams stay.
            L = img @ np.array([.3, .5, .2], 'f4'); cloth = known & ((yy > .4385) | ((xx > .4385) & (xx < .722) & (yy > .366))); white = cloth & (L > .55); bad = binary_dilation(cloth & ~white, iterations=5); calm = white & ~bad
            if calm.sum() > 2000:
                goal = np.percentile(L[calm], 72); low = G(L * calm, 4) / (G(calm.astype('f4'), 4) + 1e-4); ref = low + (goal - low) * .72; f2 = G(calm.astype('f4'), 3)[..., None] * calm[..., None]; img = img * (1 - f2) + np.clip(img * (ref / np.maximum(low, .2))[..., None], 0, 1) * f2
            if k in UNIFORM:
                # the band down the front with its stitches, a little raised, and the buttons on it. Seen in S/refs/people/2023_ced_classroom_uniform.jpg.
                X, Y = P[..., 0], P[..., 1]; front = cloth & (Q[..., 2] > .35) & (P[..., 2] > bone['chest'][2]) & (abs(X) < .05) & (Y > bone['hips'][1] - .12) & (Y < bone['neck'][1] - .025); w = .0165
                line = lambda x, s: np.exp(-((X - x) / s) ** 2) * front; shade = line(w, .0016) * .34 + line(w - .004, .0010) * .10 + line(-w, .0014) * .18 + line(-w + .004, .001) * .08
                y0 = bone['neck'][1] - .085; b = np.abs(((y0 - Y) / .085 + .5) % 1 - .5) * .085; far = np.hypot(X, b); on = front & (Y < y0 + .02); ring = np.exp(-((far - .0052) / .0013) ** 2) * on; disc = (far < .0052) & on
                # the old buttons go first: they lie beside the new ones
                band = front & (abs(X) < w - .002); e1 = G(band.astype('f4'), 1.2)[..., None] * band[..., None]; img = img * (1 - e1) + soft(img, band, 7) * e1; nx, ny = nx * (1 - .85 * e1[..., 0]), ny * (1 - .85 * e1[..., 0])
                img = img * (1 - shade[..., None]) * (1 - .30 * ring[..., None]); img = np.where(disc[..., None], img * .97 + .02, img); hole = (np.minimum(np.hypot(X - .0014, b), np.hypot(X + .0014, b)) < .0008) & on; img = np.where(hole[..., None], img * .7, img)
                e = np.gradient(X, axis=1), np.gradient(X, axis=0); m = np.hypot(*e) + 1e-6; bump = (line(w, .0022) - line(-w, .0022)) * .45; nx = nx + bump * np.where(front, e[0] / m, 0); ny = ny - bump * np.where(front, e[1] / m, 0)
            # the far bodies wear the lace of this part of the picture
            strip = np.asarray(Image.open(f'{K}/made/lace/lace.png').convert('RGB').crop((0, 96, 1024, 186)).resize((290, 62), Image.LANCZOS)).astype('f4') / 255; x0, y0 = int(.4385 * N) - 1, int(.2825 * N); img[y0:int(.4185 * N) if k == 'm3' else int(.35 * N), x0:x0 + 290] = np.array([58, 60, 146]) / 255; img[y0 + 3:y0 + 65, x0:x0 + 290] = strip; img[y0:, :][int(.316 * N) - y0 - 5:int(.316 * N) - y0 + 6, x0:x0 + 9] = np.array([58, 60, 146]) / 255
            nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, .1, 1)); nor2 = np.stack([nx, ny, nz], 2) * .5 + .5; to = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1'))
            out = to(img); out.putalpha(alpha); out.save(f'{K}/made/skin/{k}_body.webp', quality=84, alpha_quality=80, method=6, exact=True); to(nor2).save(f'{K}/made/skin/{k}_bnor.webp', quality=78, method=6); print(k, 'gain', round(float(gain), 2), round(float(gain2), 2), 'sizes', *(os.path.getsize(f'{K}/made/skin/{k}_{x}.webp') for x in ('body', 'bnor')))
if __name__ == '__main__': main()

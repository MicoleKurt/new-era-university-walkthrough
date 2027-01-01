"""One picture of strands for all heads: grey says how light a strand is, alpha where there is one. v runs from the root to the tip."""
import os, sys
import numpy as np
from PIL import Image
W, H, K = 1024, 512, os.path.dirname(os.path.abspath(__file__))
SS = 3
# name: from x, to x, strands, how far down roots start, where tips end, how much they gather in locks, thickness in pixels
COLUMNS = {'dense': (4, 226, 190, .03, (.72, 1.), .30, 2.0), 'middle': (238, 436, 88, .06, (.52, 1.), .42, 1.65), 'wispy': (448, 620, 30, .10, (.45, 1.), .5, 1.45),
           'line': (632, 812, 84, .62, (.80, 1.), .25, 1.35), 'tuft': (824, 956, 66, .05, (.50, 1.), .0, 1.8), 'fly': (966, 1020, 3, .02, (.6, 1.), 0, 1.5)}
def draw(seed=3):
    r = np.random.default_rng(seed); grey = np.full((H, W * SS), .62, 'f4'); alpha = np.zeros((H, W * SS), 'f4'); v = (np.arange(H) + .5) / H; X = np.arange(W * SS)
    for name, (a, b, n, late, ends, lock, thick) in COLUMNS.items():
        a, b = a * SS, b * SS; w = b - a; locks = 1 + int(n / 9) if name != 'fly' else 3; lx = a + (np.arange(locks) + .5 + r.uniform(-.3, .3, locks)) / locks * w; lg = r.uniform(.82, 1.08, locks); lend = r.uniform(*ends, locks); lp = r.uniform(0, 7, locks)
        for i in range(n):
            u = (i + r.uniform(.1, .9)) / n; x0 = a + u * w; k = int(np.argmin(abs(lx - x0))); start = r.uniform(0, late) if name != 'line' else late * r.beta(1.1, 1.4); end = np.clip(lend[k] + r.normal(-.03, .11), .3, .995)
            pull = lock * np.clip((v - .25) / .75, 0, 1) ** 1.3
            x = x0 + (lx[k] - x0) * pull + w * .018 * np.sin(v * r.uniform(3, 7) + lp[k]) + w * .012 * np.sin(v * r.uniform(5, 13) + r.uniform(0, 6))
            if name == 'tuft': x = x0 + (a + w * .5 - x0) * .32 * v ** 1.6 + w * .02 * np.sin(v * 4 + i)      # runs together in a point
            if name == 'fly': x = a + w * (.2 + .3 * i) + w * .10 * np.sin(v * r.uniform(3, 8) + i * 2)
            t = thick * SS * r.uniform(.6, 1.15) * np.clip((end - v) / .38, 0, 1) ** .7 * np.clip((v - start) / .05, 0, 1); g = np.clip((.5 + .5 * lg[k]) * r.normal(1, .11), .6, 1.3)
            for y in np.nonzero(t > .12)[0]:
                lo, hi = int(max(a, x[y] - t[y])), int(min(b, x[y] + t[y] + 1)); d = np.clip(t[y] / 2 + .5 - abs(X[lo:hi] - x[y]), 0, 1); round_ = 1 - .35 * (abs(X[lo:hi] - x[y]) / max(t[y] / 2, .5)) ** 2; top = r.random() < 2
                grey[y, lo:hi] = grey[y, lo:hi] * (1 - d) + g * np.clip(round_, .5, 1) * d; alpha[y, lo:hi] = np.maximum(alpha[y, lo:hi], d)
    small = lambda z: z.reshape(H, W, SS).mean(2)
    A = small(alpha); G = small(grey * alpha) / np.maximum(small(alpha), 1e-3)
    # Below the strands the picture goes on in their mean tone, so that nothing light shows at an edge.
    G = np.where(A > .02, G, .72); g8 = (np.clip(G * .74, 0, 1) * 255).astype('u1')
    return Image.fromarray(np.stack([g8, g8, g8, (np.clip(A * 1.15, 0, 1) * 255).astype('u1')], 2), 'RGBA')
if __name__ == '__main__':
    os.makedirs(f'{K}/made', exist_ok=True); im = draw(); im.save(f'{K}/made/strands.png'); im.save(f'{K}/made/strands.webp', quality=60, alpha_quality=66, method=6); print(os.path.getsize(f'{K}/made/strands.webp'))
    bg = Image.new('RGB', im.size, (190, 150, 120)); bg.paste(im.convert('RGB'), mask=im.split()[3]); bg.save(f'{K}/out/strands_look.png')

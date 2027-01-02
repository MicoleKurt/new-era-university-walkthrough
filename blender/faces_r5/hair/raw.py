"""raw.py : made/*.npz -> made/raw/ for pack.mjs"""
import json, bpy  # noqa: F401 (brings mathutils)
from heads import *
os.makedirs(f'{K}/made/raw', exist_ok=True); out = {}
for k in all_heads():
    e = np.load(f'{K}/made/{k}.npz'); names = list(e['names']); used = sorted(set(e['j'][e['w'] > 0].tolist())); at = {j: i for i, j in enumerate(used)}
    j = np.vectorize(lambda x: at.get(x, 0))(e['j']); w = np.round(e['w'] * 255).astype(int); w[:, 0] += 255 - w.sum(1)
    for n, a, t in (('v', e['v'], 'f4'), ('n', e['n'], 'f4'), ('uv', e['uv'], 'f4'), ('c', np.sqrt(e['c']), 'f4'), ('j', j, 'u1'), ('w', w, 'u1'), ('t', e['t'], 'u4')): a.astype(t).tofile(f'{K}/made/raw/{k}_{n}.bin')
    out[k] = dict(bones=[names[i] for i in used], rows=''.join('0123456789abcdefghijklmnopqrstuvwxyz'[r] for r in e['rows']))
json.dump(out, open(f'{K}/made/raw/looks.json', 'w'))

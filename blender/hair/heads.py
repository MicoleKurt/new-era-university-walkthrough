"""The heads as they are in the shipped files (dump/, made by pdump.mjs): shapes, pictures, bones."""
import json, os
import numpy as np
from PIL import Image
K = os.path.dirname(os.path.abspath(__file__))
FILES = ['people_f_1', 'people_f_2', 'people_f_3', 'people_m_1', 'people_m_2', 'people_m_3', 'student_f', 'student_m']
# Hair that stood out like a helmet: how much of what lies beyond the width of a skull stays. slim.mjs does the same to the shapes in the files.
SLIM = {'f5': .62, 'f7': .45, 'f10': .42, 'f1': .72, 'f9': .75, 'm9': .70, 'm10': .70}
def slim(k, v, head):
    if k not in SLIM: return v
    v = v.copy(); d = v - head; low = np.clip((d[:, 1] + .15) / .05, 0, 1); low = low * low * (3 - 2 * low); up = np.clip((.135 - d[:, 1]) / .07, 0, 1); low *= up * up * (3 - 2 * up); x = abs(d[:, 0]); w = .0765 if k[0] == 'f' else .0835; out = np.maximum(x - w, 0) * (1 - SLIM[k]) * low; v[:, 0] -= np.sign(v[:, 0]) * out
    return v
PICS = os.environ.get('PICS')
def brow(k, s):
    """The forehead without the step of the old fringe, as keep/face/brow.mjs left it in the files."""
    f = f'{K}/../face/made/mesh/{k}_'
    if not os.path.exists(f + 'v.f32'): return s['v']
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    v, t = np.fromfile(f + 'v.f32', 'f4').reshape(-1, 3), np.fromfile(f + 't.u32', 'u4').reshape(-1, 3).astype(int); tree = BVHTree.FromPolygons(v.tolist(), t.tolist()); out = s['v'].copy(); c = abs(s['uv'][:, 0] - .5); Y = s['uv'][:, 1]
    for i in np.nonzero((c < .135) & (Y > .135) & (Y < .238))[0]: out[i] = tree.find_nearest(Vector(out[i].tolist()))[0]
    return out
def all_heads():
    out = {}
    for f in FILES:
        d = json.load(open(f'{K}/dump/{f}/parts.json'))
        names = [b['n'] for b in d['bones']]
        neck = next(b['w'] for b in d['bones'] if b['n'] == 'neck'); head = next(b['w'] for b in d['bones'] if b['n'] == 'head')
        for p in d['parts']:
            m = p['mat']
            if p['node'].startswith('Far') or not (m.startswith('SKIN_') or m.startswith('HAIR_')) or m in ('SKIN_BODY', 'SKIN_HAND'): continue
            who = m.split('_')[1]
            a = lambda s, z: np.fromfile(f"{K}/dump/{f}/{p['id']}_{s}.f32", 'f4').reshape(-1, z)
            J = a('JOINTS_0', 4).astype(int)
            e = dict(v=a('POSITION', 3), n=a('NORMAL', 3), uv=a('TEXCOORD_0', 2), w=a('WEIGHTS_0', 4), j=J, t=np.fromfile(f"{K}/dump/{f}/{p['id']}_I.u32", 'u4').reshape(-1, 3).astype(int), tex=f"{K}/dump/{f}/t{p['tex']}.webp", joints=p['joints'])
            out.setdefault(who, dict(file=f, neck=np.array(neck), head=np.array(head)))['skin' if m.startswith('SKIN') else 'hair'] = e
    for k, h in out.items():
        for p in ('skin', 'hair'):
            if p in h: h[p]['v'] = slim(k, h[p]['v'], h['head'])
        if k in ('f1', 'f4', 'f10'): h['skin']['v'] = brow(k, h['skin'])
        if PICS: h['skin']['tex'] = f'{PICS}/{k}_head.webp'
    return out
def picture(path):
    return np.asarray(Image.open(path).convert('RGBA')).astype('f4') / 255
def sample(img, uv):
    h, w = img.shape[:2]; x = np.clip((uv[:, 0] % 1.0000001) * w, 0, w - 1).astype(int); y = np.clip((uv[:, 1] % 1.0000001) * h, 0, h - 1).astype(int)
    return img[y, x]

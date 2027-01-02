"""The heads as they are in the shipped files (dump/, made by pdump.mjs): shapes, pictures, bones."""
import json, os
import numpy as np
from PIL import Image
DUMP = os.environ.get('DUMP', os.path.dirname(os.path.abspath(__file__)) + '/dump')
K = os.path.dirname(os.path.abspath(__file__))
FILES = ['people_f_1', 'people_f_2', 'people_f_3', 'people_m_1', 'people_m_2', 'people_m_3', 'student_f', 'student_m']
PICS = os.environ.get('PICS')
def all_heads():
    out = {}
    for f in FILES:
        d = json.load(open(f'{DUMP}/{f}/parts.json'))
        names = [b['n'] for b in d['bones']]
        neck = next(b['w'] for b in d['bones'] if b['n'] == 'neck'); head = next(b['w'] for b in d['bones'] if b['n'] == 'head')
        for p in d['parts']:
            m = p['mat']
            if p['node'].startswith('Far') or not (m.startswith('SKIN_') or m.startswith('HAIR_')) or m in ('SKIN_BODY', 'SKIN_HAND'): continue
            who = m.split('_')[1]
            a = lambda s, z: np.fromfile(f"{DUMP}/{f}/{p['id']}_{s}.f32", 'f4').reshape(-1, z)
            J = a('JOINTS_0', 4).astype(int)
            e = dict(v=a('POSITION', 3), n=a('NORMAL', 3), uv=a('TEXCOORD_0', 2), w=a('WEIGHTS_0', 4), j=J, t=np.fromfile(f"{DUMP}/{f}/{p['id']}_I.u32", 'u4').reshape(-1, 3).astype(int), tex=f"{DUMP}/{f}/t{p['tex']}.webp", joints=p['joints'])
            out.setdefault(who, dict(file=f, neck=np.array(neck), head=np.array(head)))['skin' if m.startswith('SKIN') else 'hair'] = e
    for k, h in out.items():
        if PICS: h['skin']['tex'] = f'{PICS}/{k}_head.webp'
    return out
def picture(path):
    return np.asarray(Image.open(path).convert('RGBA')).astype('f4') / 255
def sample(img, uv):
    h, w = img.shape[:2]; x = np.clip((uv[:, 0] % 1.0000001) * w, 0, w - 1).astype(int); y = np.clip((uv[:, 1] % 1.0000001) * h, 0, h - 1).astype(int)
    return img[y, x]

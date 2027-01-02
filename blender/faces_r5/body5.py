"""body5.py TMP FILE.glb ... : arms and hands of those whose face has another tone now (looks.TONE), in the picture of the body, whatever clothes it shows."""
import glob, io, json, os, re, struct, subprocess, sys
import numpy as np
from PIL import Image
from looks import TONE
tmp, *files = sys.argv[1:]; os.makedirs(tmp, exist_ok=True); step = lambda a, b, t: np.clip((t - a) / (b - a), 0, 1)
for f in files:
    b = open(f, 'rb').read(); l = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + l])
    for i in j['images']:
        m = re.fullmatch(r'(m\d+|f\d+)_body\.webp', i.get('name') or '')
        if m and m[1] == 'm7':          # red bars that ran across a seam: the shirt is plain
            from scipy.ndimage import gaussian_filter; v = j['bufferViews'][i['bufferView']]; o = 28 + l + v.get('byteOffset', 0); a = np.asarray(Image.open(io.BytesIO(b[o:o + v['byteLength']])).convert('RGB')).astype('f4') / 255; s = len(a); Y = (np.mgrid[:s, :s][0] + .5) / s; red = gaussian_filter((((a[..., 0] - a[..., 2]) > .05) & (Y > .75)).astype('f4'), s / 500) > .02; good = (~red & (a.mean(-1) > .5)).astype('f4'); w = gaussian_filter(good, s / 70) + 1e-4; fill = np.stack([gaussian_filter(a[..., q] * good, s / 70) for q in range(3)], -1) / w[..., None]; PLAIN = np.where(red[..., None], fill, a)
        if not m or m[1] not in TONE: continue
        v = j['bufferViews'][i['bufferView']]; o = 28 + l + v.get('byteOffset', 0); pic = Image.open(io.BytesIO(b[o:o + v['byteLength']])); assert pic.mode == 'RGBA', 'the fourth channel tells which cloth takes the colour of a person'; a = np.asarray(pic).astype('f4') / 255; cloth = a[..., 3:]; a = a[..., :3]; s = len(a); Y, X = (np.mgrid[:s, :s] + .5) / s; a = PLAIN.astype('f4') if m[1] == 'm7' else a
        w = ((Y > .058) & (Y < .4375) & (X < .4375) | (Y < .283) & (X > .4375) & (X < .722)) * step(1.15, 1.3, a[..., 0] / np.maximum(a[..., 2], .02)); g = np.array(TONE[m[1]]) ** (1 / 2.25); Image.fromarray((np.concatenate([(a * (1 + w[..., None] * (g - 1))).clip(0, 1), cloth], -1) * 255 + .5).astype('u1'), 'RGBA').save(f'{tmp}/{m[1]}_body.webp', quality=88, method=6, exact=True); print(m[1], 'arms and hands', v['byteLength'], '->', os.path.getsize(f'{tmp}/{m[1]}_body.webp'))
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'put.py'), tmp, *files], check=True)

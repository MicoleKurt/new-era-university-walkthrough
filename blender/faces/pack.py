"""python pack.py OUT [kind ...] : OUT/master/*.png -> near/ (close to the camera) and ordinary/ (in the people files), WebP. Prints the sizes."""
import os, sys
import numpy as np
from PIL import Image
SIZES = dict(near=dict(head=(2048, 84), nor=(1024, 84), rough=(512, 82)), ordinary=dict(head=(1024, 88), nor=(512, 84), rough=(256, 80)))
def small(im, size, lin):
    """Colours are averaged as light, not as numbers: else fine hairs and pores get too dark."""
    if im.width == size: return im
    a = np.asarray(im, "f4") / 255
    if lin: a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).astype("f4")
    a = np.stack([np.asarray(Image.fromarray(a[..., i]).resize((size, size), Image.LANCZOS)) for i in range(3)], -1).clip(0, 1)
    if lin: a = np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055)
    return Image.fromarray((a * 255 + 0.5).astype("u1"))
if __name__ == "__main__":
    out, *kinds = sys.argv[1:]; kinds = kinds or sorted({f.split("_")[0] for f in os.listdir(out + "/master")}, key=lambda k: (k[0], int(k[1:]))); total = {}
    for k in kinds:
        row = []
        for d, parts in SIZES.items():
            os.makedirs(f"{out}/{d}", exist_ok=True)
            for p, (s, q) in parts.items():
                f = f"{out}/{d}/{k}_{p}.webp"; small(Image.open(f"{out}/master/{k}_{p}.png").convert("RGB"), s, p == "head").save(f, quality=q, method=6); n = os.path.getsize(f); row.append(n // 1000); total[d] = total.get(d, 0) + n
        print(k, *row, "kB", flush=True)
    print({d: n // 1000 for d, n in total.items()}, "kB")

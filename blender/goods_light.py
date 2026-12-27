"""python blender/goods_light.py GOODS_DIR : evens the light of the chairs in the Management hall, in goods.json. Run it after goods_places.py and before goods.mjs.

Things in rooms take their light from the ground map, which under a building is a blur of what is around it, so one row of chairs came out darker than the next. The eighth number of a row makes up for that."""
import json, sys
import numpy as np
from PIL import Image

path = sys.argv[1] + "/goods.json"; goods = json.load(open(path)); light = json.load(open("public/data/campus.json"))["light"]
im = np.asarray(Image.open("public/light/ground.webp").convert("RGB")) / 255.0; n = im.shape[0] // 16; m = im.reshape(n, 16, n, 16, 3).mean((1, 3, 4)); x0, z0, x1, z1 = light["bounds"]
def seen(x, z):
    u, v = (x - x0) / (x1 - x0) * n - 0.5, (z - z0) / (z1 - z0) * n - 0.5; i, j = int(u), int(v); a, b = u - i, v - j
    return (m[j, i] * (1 - a) + m[j, i + 1] * a) * (1 - b) + (m[j + 1, i] * (1 - a) + m[j + 1, i + 1] * a) * b
LIT, FACTOR = 0.24, 2.7      # where the hall is lit as it should be, and the factor there
for row in goods["lokal"]["somin_chair"]: row[7] = round(FACTOR * min(4.5, (LIT / seen(row[0], row[2])) ** 2), 2)
print(sorted({r[7] for r in goods["lokal"]["somin_chair"]})[::8]); json.dump(goods, open(path, "w"))

"""sizes.py BIG HAIR ORDINARY NEAR : ORDINARY goes into the models, NEAR is fetched for close faces. Heads come from HAIR, the rest from BIG."""
import os, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from pack import small
big, hair, out, near = sys.argv[1:]; [os.makedirs(d, exist_ok=True) for d in (out, near)]
NEAR = dict(head=(2048, 84), nor=(1024, 84), rough=(512, 82)); ORD = dict(head=(1024, 88), nor=(512, 84), rough=(256, 80)); K = sorted(f[:-5] for f in os.listdir(big))
def one(k):
    p = k.split("_")[1]; im = Image.open(f"{hair if os.path.exists(f'{hair}/{k}.webp') else big}/{k}.webp").convert("RGB")
    for d, (s, q) in ((near, NEAR[p]), (out, ORD[p])): small(im, s, p == "head").save(f"{d}/{k}.webp", quality=q, method=6)
with ThreadPoolExecutor(3) as e: list(e.map(one, K))
for d in (near, out): print(d, sum(os.path.getsize(f"{d}/{k}.webp") for k in K) // 1000, "kB")

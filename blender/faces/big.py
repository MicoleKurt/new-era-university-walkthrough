"""big.py MASTER OUT : the pictures at full size as nearly lossless WebP, to work on"""
import glob, os, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from pack import small
S = dict(head=2048, nor=1024, rough=512)
def one(f):
    k = os.path.basename(f)[:-4]; small(Image.open(f).convert("RGB"), S[k.split("_")[1]], "head" in k).save(f"{sys.argv[2]}/{k}.webp", quality=97, method=2)
with ThreadPoolExecutor(3) as e: list(e.map(one, glob.glob(sys.argv[1] + "/*.png")))

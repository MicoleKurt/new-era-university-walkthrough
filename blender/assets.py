"""Downloads the CC0 photo-scanned materials, skies and models used by the renders (polyhaven.com) into blender/.assets.

    python blender/assets.py tex plastered_wall asphalt_02     # colour, normal, roughness/occlusion and height, 2k
    python blender/assets.py hdri kloofendal_48d_partly_cloudy_puresky
    python blender/assets.py model jacaranda_tree
Everything is also fetched on demand by the functions below.
"""
import json
import os
import subprocess
import sys
import urllib.request

DIR = os.environ.get("NEU_ASSETS", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".assets"))
UA = {"User-Agent": "campus-walkthrough-builder"}


def _files(name):
    os.makedirs(DIR, exist_ok=True)
    f = os.path.join(DIR, name + ".files.json")
    if not os.path.exists(f):
        with urllib.request.urlopen(urllib.request.Request("https://api.polyhaven.com/files/" + name, headers=UA), timeout=60) as r:
            open(f, "wb").write(r.read())
    return json.load(open(f))


def _get(url, path):
    if os.path.exists(path):
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".{os.getpid()}.part"
    subprocess.run(["curl", "-sfL", "--retry", "4", "-A", UA["User-Agent"], url, "-o", tmp], check=True)
    os.replace(tmp, path)
    return path


def texture(name, res="2k"):
    """Paths of the maps of one scanned surface: diff, nor, arm (occlusion, roughness, metal) and disp."""
    d = _files(name)
    out = {}
    for key, names in (("diff", ("Diffuse", "diff", "col_1", "col_01", "coll1")), ("nor", ("nor_gl",)), ("arm", ("arm",)), ("rough", ("Rough", "rough")), ("disp", ("Displacement", "disp"))):
        for n in names:
            if n in d:
                r = d[n].get(res) or d[n][sorted(d[n])[0]]
                e = r.get("jpg") or r.get("png") or r.get("exr")
                out[key] = _get(e["url"], os.path.join(DIR, "tex", f"{name}_{key}_{res}{os.path.splitext(e['url'])[1]}"))
                break
    return out


def hdri(name, res="8k"):
    d = _files(name)["hdri"]
    r = d.get(res) or d[sorted(d)[-1]]
    e = r.get("exr") or r["hdr"]
    return _get(e["url"], os.path.join(DIR, "hdri", f"{name}_{res}{os.path.splitext(e['url'])[1]}"))


def model(name, res="2k"):
    """Path of the .blend file; its textures are stored beside it."""
    b = _files(name)["blend"]
    b = (b.get(res) or b[sorted(b)[0]])["blend"]
    root = os.path.join(DIR, "model", f"{name}_{res}")
    for rel, f in b.get("include", {}).items():
        _get(f["url"], os.path.join(root, rel))
    return _get(b["url"], os.path.join(root, name + ".blend"))


if __name__ == "__main__":
    kind, names = sys.argv[1], sys.argv[2:]
    for n in names:
        print(n, {"tex": texture, "hdri": hdri, "model": model}[kind](n))

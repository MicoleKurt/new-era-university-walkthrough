"""pull.py TMP_MODELS BIG : takes the finished head pictures out of the big models of run.sh, at full size."""
import glob, json, os, re, struct, sys
src, out = sys.argv[1:]; os.makedirs(out, exist_ok=True); n = 0
for f in sorted(glob.glob(src + "/*.glb")):
    b = open(f, "rb").read(); l = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + l])
    for i in j["images"]:
        m = re.fullmatch(r"([fm]\d+_(head|nor|rough))(\.webp)?", i.get("name") or "")
        if not m: continue
        v = j["bufferViews"][i["bufferView"]]; o = 28 + l + v.get("byteOffset", 0); open(f"{out}/{m[1]}.webp", "wb").write(b[o:o + v["byteLength"]]); n += 1
assert n == 72, n

"""python put.py PICTURES FILE.glb ... : puts <look>_head, _nor and _rough from that folder (out/ordinary) into the files, in place.
Only the bytes of these pictures change; meshes, animations and other pictures stay byte for byte. Running it twice changes nothing."""
import json, os, re, struct, sys
folder, *files = sys.argv[1:]
for f in files:
    b = open(f, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); data = b[28 + n:28 + n + struct.unpack("<I", b[20 + n:24 + n])[0]]; new = {}
    for i in j["images"]:
        m = re.fullmatch(r"([fm]\d+_(head|nor|rough|body))\.webp", i.get("name") or "")
        if m and os.path.exists(f"{folder}/{m[1]}.webp"): new[i["bufferView"]] = open(f"{folder}/{m[1]}.webp", "rb").read()
    out = bytearray(); views = []
    for k, v in enumerate(j["bufferViews"]):          # a packed view keeps its bytes under an extension; the outer numbers then only describe the unpacked ones
        e = next((x for name, x in v.get("extensions", {}).items() if "meshopt" in name), None); own = e or v
        assert own.get("buffer", 0) == 0, "only files with one buffer of their own"
        x = new.get(k) or data[own.get("byteOffset", 0):own.get("byteOffset", 0) + own["byteLength"]]; out += bytes(-len(out) % 16); own["byteOffset"] = len(out); own["byteLength"] = len(x); out += x
    j["buffers"][0]["byteLength"] = len(out); out += bytes(-len(out) % 4); t = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4)
    w = struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(out)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(out), b"BIN\0") + out; open(f, "wb").write(w); print(os.path.basename(f), len(new), "pictures,", len(b), "->", len(w))

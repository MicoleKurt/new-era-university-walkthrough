"""Splits the slow Blender work over many machines. .github/workflows/render.yml runs it on GitHub's runners.

    python blender/farm.py plan                 # prints the job list made from render.json
    python blender/farm.py assets               # fetches scans and builds caches that every job needs
    python blender/farm.py run '{"name": ...}'  # does one job, results go to renders/farm
    python blender/farm.py web DIR              # builds the files of the web page with the light traced by other jobs
    python blender/farm.py collect DIR          # sorts finished parts, joins the film
    python blender/farm.py install DIR          # puts what the branch "renders" holds into public/

render.json: {"views": ["--mods|all|--cam|name x y z tx ty tz fov|--slopes"], "stills": ["main", ...] or "all", "stills_spp": 64, "stills_quick": false, "film": ["gate", ...] or "all", "film_spp": 20, "chunk": 36,
              "web": true, "light_quality": 1.0, "light_scale": 1.0}
"""
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "renders/farm")
sys.path.insert(0, HERE)


def plan():
    want = json.load(open(os.path.join(HERE, "render.json"))); jobs = [dict(name=f"view-{i}", run=["shot.py", *(v if isinstance(v, list) else v.split("|")), "--out", os.path.join(OUT, want.get("folders", {}).get(str(i), ""))]) for i, v in enumerate(want.get("views", []))]
    jobs += [dict(name=j["name"], run=[*j["run"], "--out", OUT]) for j in want.get("extra", [])]
    pick = lambda key, names: names if want.get(key) == "all" else [n for n in names if n in (want.get(key) or [])]
    index = json.load(open(os.path.join(HERE, "farm_index.json")))      # names are kept here, so that planning needs no Blender
    if want.get("web"): jobs += [dict(name=f"light-{g}", run=["campus.py", "--trace", g, "--raw", os.path.join(OUT, "light"), *fineness(want)]) for g in index["light"]]
    names = pick("stills", index["stills"]); size = 4 if want.get("stills_quick") else 1
    for s in (",".join(names[i : i + size]) for i in range(0, len(names), size)): jobs.append(dict(name="still-" + s.replace(",", "-"), run=["stills.py", "--stops", s, "--spp", str(want.get("stills_spp", 64)), "--out", OUT, *(["--quick", "--front"] if want.get("stills_quick") else [])]))
    step = want.get("chunk", 36)
    for s in pick("film", list(index["film"])):
        for a in range(0, index["film"][s], step): jobs.append(dict(name=f"film-{s}-{a:04d}", run=["film.py", "--shot", s, "--frames", f"{a}:{min(a + step, index['film'][s])}", "--spp", str(want.get("film_spp", 20)), "--out", OUT]))
    return jobs


def fineness(want):
    return ["--quality", str(want.get("light_quality", 1.0)), "--scale", str(want.get("light_scale", 1.0))]


def web(parts):
    raw = os.path.join(OUT, "light"); os.makedirs(raw, exist_ok=True)
    for f in glob.glob(os.path.join(parts, "**", "light", "*.*"), recursive=True): shutil.copy(f, raw)
    subprocess.run([sys.executable, os.path.join(HERE, "campus.py"), "--raw", raw, *fineness(json.load(open(os.path.join(HERE, "render.json"))))], check=True); shutil.rmtree(raw)
    for d in ("models", "light", "data"): shutil.copytree(os.path.join(ROOT, "public", d), os.path.join(OUT, "web", d), dirs_exist_ok=True)
    open(os.path.join(OUT, "job.txt"), "w").write("web")


def index():
    """Writes the names of everything that can be rendered."""
    import bpy  # must come first, it provides the modules that bake.py needs
    import bake, campus, film, places
    data = dict(stills=[*(s["id"] for s in places.stops()), "hall"], film={n: int(s["seconds"] * film.FPS) for n, s in film.shots().items()}, light=[*campus.MAPS, "ground", *bake.CHUNKS])
    json.dump(data, open(os.path.join(HERE, "farm_index.json"), "w"), indent=1)


def assets():
    import bpy, shot
    if os.path.exists(os.path.join(HERE, "people.py")): subprocess.run([sys.executable, os.path.join(HERE, "people.py"), "--caches"], check=False)
    bpy.ops.wm.read_factory_settings(use_empty=True); K, D = shot.make([*shot.ORDER, "people"]); shot.emit(K); shot.scatter(D); shot.sky(152.0); print("assets ready")


def collect(parts):
    os.makedirs(OUT, exist_ok=True)
    for mark in glob.glob(os.path.join(parts, "**", "job.txt"), recursive=True):          # every job's results lie beside its job.txt
        for f in glob.glob(os.path.join(os.path.dirname(mark), "**", "*.*"), recursive=True):
            sub = os.path.relpath(f, os.path.dirname(mark))
            if os.path.isfile(f) and f != mark and sub.split(os.sep)[0] not in ("web", "light"): os.makedirs(os.path.dirname(os.path.join(OUT, sub)), exist_ok=True); shutil.copy(f, os.path.join(OUT, sub))
    for d in (d for d in glob.glob(os.path.join(parts, "**", "web"), recursive=True) if os.path.isdir(os.path.join(d, "models"))): shutil.copytree(d, os.path.join(OUT, "web"), dirs_exist_ok=True)
    frames = sorted(glob.glob(os.path.join(OUT, "*_[0-9][0-9][0-9][0-9].jpg"))); order = list(json.load(open(os.path.join(HERE, "farm_index.json")))["film"])
    if frames:
        rows = [f for s in order for f in frames if os.path.basename(f).rsplit("_", 1)[0] == s]; lst = os.path.join(OUT, "frames.txt")
        open(lst, "w").write("".join(f"file '{f}'\nduration {1 / 24:.6f}\n" for f in rows))
        for name, height, crf in (("film_1080", 1080, 21), ("film_720", 720, 23)):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-r", "24", "-f", "concat", "-safe", "0", "-i", lst, "-vf", f"scale=-2:{height}:flags=lanczos,format=yuv420p", "-r", "24", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-movflags", "+faststart", os.path.join(OUT, name + ".mp4")], check=True)
        if "--keep-frames" not in sys.argv:
            for f in frames: os.remove(f)
        os.remove(lst)
    print("collected", sorted(os.path.basename(f) for f in glob.glob(os.path.join(OUT, "*"))))


def install(parts):
    """Copies page files, tour pictures and the film from an unpacked branch "renders" into public/."""
    public = os.path.join(ROOT, "public"); data = os.path.join(public, "data/campus.json"); old = json.load(open(data)) if os.path.exists(data) else {}
    if os.path.isdir(os.path.join(parts, "web")):
        for f in glob.glob(os.path.join(public, "light/*")):          # University Hall brings its own light, see hall.py
            if not os.path.basename(f).startswith("hall"): os.remove(f)
        for d in ("models", "light", "data"): shutil.copytree(os.path.join(parts, "web", d), os.path.join(public, d), dirs_exist_ok=True)
        new = json.load(open(data)); was = {s["id"]: s for s in old.get("stops", [])}
        for s in new["stops"]:
            if was.get(s["id"], {}).get("render") and was[s["id"]]["camera"] == s["camera"]: s["render"] = was[s["id"]]["render"]
        for k in ("film", "crowd"):
            if old.get(k): new[k] = old[k]
        json.dump(new, open(data, "w"), separators=(",", ":"))
    notes = [f for f in glob.glob(os.path.join(parts, "*.json")) if os.path.exists(f[:-5] + "_front.webp")]
    if notes:
        out = os.path.join(public, "stills"); os.makedirs(out, exist_ok=True); from stills import enter
        for f in notes:
            for end in ("_front.webp", "_around.webp"): shutil.copy(f[:-5] + end, out)
        enter(notes)
    if os.path.exists(os.path.join(parts, "film_720.mp4")):
        os.makedirs(os.path.join(public, "film"), exist_ok=True); shutil.copy(os.path.join(parts, "film_720.mp4"), os.path.join(public, "film/campus.mp4")); d = json.load(open(data)); d["film"] = "film/campus.mp4"; json.dump(d, open(data, "w"), separators=(",", ":"))


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "plan": print("jobs=" + json.dumps(plan(), separators=(",", ":"))); w = json.load(open(os.path.join(HERE, "render.json"))); print("web=" + str(bool(w.get("web"))).lower()); print("assets=" + str(bool(w.get("assets", True))).lower())
    elif what == "index": index()
    elif what == "assets": assets()
    elif what == "run": job = json.loads(sys.argv[2]); os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, "job.txt"), "w").write(job["name"]); subprocess.run([sys.executable, os.path.join(HERE, job["run"][0]), *job["run"][1:]], check=True)
    elif what == "web": web(sys.argv[2])
    elif what == "collect": collect(sys.argv[2])
    elif what == "install": install(sys.argv[2])

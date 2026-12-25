# How the models and the page fit together

Units are metres. Blender is Z-up, glTF and three.js are Y-up: Blender (x, y, z) -> three (x, z, -y).
All JSON coordinates are in three.js space: x east along the Main Building's front, y up, z south. The campus sits 2 degrees off true north, and so does the frame.
Yaw 0 faces +Z (south), positive turns counter-clockwise seen from above.

## From photographs to files

| Step | Where |
|---|---|
| Outlines, heights, levels | `blender/site_plan.py`, `blender/ground.json`, `blender/relief.py` |
| One module per part of the campus, `build(K, D)` | `blender/b_<name>.py` |
| Surfaces, for Blender and for the page | `blender/look.py` |
| Real slopes, applied to everything at the end | `blender/terrain.py` |
| Stops, texts, students, doors, map | `blender/places.py` |
| Light and wear | `blender/bake.py` |
| Export | `blender/campus.py` |
| Tour pictures and film | `blender/stills.py`, `blender/film.py` |
| The same on many machines | `blender/farm.py`, `.github/workflows/render.yml` |

A module sets `K.group = "<name>"` for large faces and `"<name>_d"` for fine parts, which disappear beyond 130 m on the page. `D.put(kind, x, z, yaw, scale)` places copies of plants, vehicles and street items.

## Files in `public/`

| File | Content |
|---|---|
| `models/campus.glb` | Ground, Main Building, gate and street. Needed to start |
| `models/library.glb`, `school.glb`, ... | Other parts, loaded in the order of `later` |
| `models/surfaces.glb` | Every material that several files share, named `S_<name>`. Other files carry only the name |
| `models/collision.glb` | Meshes named `COL_*`. Invisible, and the only thing that stops people |
| `models/props.glb` | One node per kind in `instances`, standing at the origin. A part `far_<name>` replaces the part `<name>` in the distance |
| `models/student_f.glb`, `student_m.glb` | One armature, feet at the origin, facing +Z. Clips `Idle`, `Walk` (1.4 m/s), `Run` (4 m/s), `Wave` |
| `models/people_crowd_f.glb`, `people_crowd_m.glb` | Four lighter students each, with the same skeleton and clips. A person is the node `Crowd_<name>`, for example `Crowd_f2` |
| `models/hall.glb` | University Hall, placed out of sight and entered through a door |
| `light/<map>.webp`, `<map>_sun.webp` | Light, see below |
| `sky/` | Three scanned skies as pictures and as light |
| `stills/<stop>_front.webp`, `_around.webp` | Traced pictures of the tour stops |

Meshes are named `<group>_<material>`, or `<group>@<tile>@<tile>_<material>` where a group is cut into map tiles. Materials that start with `GLASS_` are glazing, `LAMP_` shine at night, `LEAF_` move in the wind. Vertex colours hold the paint.

## Light

Light is the radiance of a white wall, stored as the square root of light / `scale`. The sun itself is added in real time.

- Groups listed in `light.maps` read a picture through their second texture coordinate: RGB light of the sky and the surroundings, alpha wear of the surface (128 = clean paint, less is dirtier). `_sun` tells whether the sun reaches the spot.
- All other parts keep the same four values in their second and third texture coordinates.
- Plants, cars and people take the light of the ground they stand on, from the map `ground`, which covers `light.bounds` seen from above.

## `data/campus.json`

```
{ "spawn": {"position":[x,y,z], "yaw":radians},
  "stops": [{"id","title","subtitle","body","position","radius","camera":{"position","target"},"sourced":bool,"source":url|null,
             "render":{"front","around","tan":[half width, half height at distance 1],"k"}}],
  "instances": {"mango": [[x,y,z,yaw,scale], ...], "sedan_red": [[x,y,z,yaw,scale,climb east,climb south], ...]},
  "npcs": [{"model":"f2","path":[[x,y,z],...],"speed":1.3,"tint":0-1,"yaw":radians}],
  "crowd": ["models/people_crowd_f.glb", ...],
  "portals": [{"position","radius","label","to":{"position","yaw"}}],
  "models": [{"url","position","yaw"}],
  "interiors": [{"name","min","max","exposure","envIntensity","lights":[{"position","color","intensity","distance"}]}],
  "map": {"bounds":[minX,minZ,maxX,maxZ],"areas":[{"kind":"lawn"|"road"|"walk"|"lot","polygon","holes"}],"buildings":[{"name","polygon"}],"paths":[...]},
  "light": {"maps":{"group":"file"},"bounds":[minX,minZ,maxX,maxZ],"scale","indoor":["group"]},
  "detail": {"group": metres}, "later": [{"model","maps":["group"]}], "film": "film/campus.mp4" }
```

Everything after `npcs` is optional. A path with one point is a person who stands there. Without `crowd` the two main students stand in for everybody whose name starts with f or m. Climbs are metres per metre, for vehicles that stand on a slope.

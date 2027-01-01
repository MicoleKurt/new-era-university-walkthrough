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
| Stops, texts, doors, map, students on their way | `blender/places.py` |
| Events and who takes part | `blender/events.py` |
| Light and wear | `blender/bake.py` |
| Export | `blender/campus.py` |
| Vehicles seen close by, food and drinks on the tables | `blender/close_ups.py`, `blender/tableware.py`, `blender/graft.mjs` |
| Jeepney, tricycle, bus and truck seen close by, poles of the avenue | `blender/town_vehicles.py`, then `blender/graft_town.mjs` (again after `graft.mjs` or `traffic.py --models`) |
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
| `models/props.glb` | One node per kind in `instances`, standing at the origin. A part `far_<name>` replaces the part `<name>` in the distance, `close_<name>` right in front of the camera. The empty node `laid` holds in its extras where food and drinks stand (`instances`, as below) and which vehicles move off a kerb (`settled`: x, z, shift along x, up, z, and the slope along x and z if it changes). `campus.py` writes the file; `close_ups.py` and then `graft.mjs` add the close versions and the tableware |
| `models/student_f.glb`, `student_m.glb` | One armature, feet at the origin, facing +Z. Clips `Idle`, `Walk` (1.4 m/s), `Run` (4 m/s), `Wave` |
| `models/people_f_1.glb` to `people_m_3.glb` | Four people each on one skeleton. `Crowd_<name>` is a person, `Far_<name>` the simple version for the distance, `Item_<clip>` what somebody holds during that clip. Where the colour picture is opaque in its alpha channel, the cloth takes the person's own tint |
| `models/hall.glb` | University Hall, placed out of sight and entered through a door |
| `light/<map>.webp`, `<map>_sun.webp` | Light, see below |
| `light/lamps.bin` | Every lamp of the models and how far its light gets, written by `blender/lamp_light.mjs`. Run that again when lamps, walls or stalls have changed |
| `light/rooms.bin` | How much light comes from each of six sides at points in the air of every room and under every large roof, for people and furniture there. Written by `blender/room_light.mjs` from the light maps. Run that again when walls, lamps or light maps of a room have changed |
| `light/wear.webp` | A plan of the campus from above, in the bounds of the light maps: red is rubber and oil from traffic, green the nearness of an edge, blue what trees drop. Written by `blender/ground_wear.py` from `ground.json` and the places in `campus.json`. Run that again when roads, lawns or trees have moved |
| `sky/` | Three scanned skies as pictures and as light |
| `stills/<stop>_front.webp`, `_around.webp` | Traced pictures of the tour stops |

Meshes are named `<group>_<material>`, or `<group>@<tile>@<tile>_<material>` where a group is cut into map tiles. Materials that start with `GLASS_` are glazing, `LAMP_` shine at night, `LEAF_` move in the wind. Vertex colours hold the paint.

## Light

Light is the radiance of a white wall, stored as the square root of light / `scale`. The sun itself is added in real time. At night the light of all lamps comes from a field that `src/world/lamp-light.ts` works out from `light/lamps.bin`; the few real-time lamps only add highlights outdoors.

- Groups listed in `light.maps` read a picture through their second texture coordinate: RGB light of the sky and the surroundings, alpha wear of the surface (128 = clean paint, less is dirtier). `_sun` tells whether the sun reaches the spot.
- All other parts keep the same four values in their second and third texture coordinates.
- Plants, cars and people take the light of the ground they stand on, from the map `ground`, which covers `light.bounds` seen from above.

## Traffic

`blender/traffic.py` draws the roads that vehicles take and writes them with their rules; `src/world/traffic.ts` lets them drive. Every route is a whole journey from one end of Central Avenue to its last metre. `beside` is the lane next to it, for overtaking. Before the distance `at` of `give`, whoever drives on `to` between the two distances of `span` goes first. `models/traffic.glb` has a node `drive_<kind>` for each kind, with the parts `body`, `far_`, `wheel0`, `wheel1` and `glow_head|tail|left|right`. The directions are those of the university's own traffic plan.

## School life

`blender/events.py` says who takes part in which event, and what they do: `do` lists what somebody mostly does and then what else, `acts` what happens at fixed moments of the event, which starts again after `period` seconds. A ball flies from contact to contact. The walkers of `npcs` have a mixer of their own; everybody at an event is drawn instanced, with all movements of a skeleton in one picture (`src/actors/pose-atlas.ts`).

## `data/campus.json`

```
{ "spawn": {"position":[x,y,z], "yaw":radians},
  "stops": [{"id","title","subtitle","body","position","radius","camera":{"position","target"},"sourced":bool,"source":url|null,
             "render":{"front","around","tan":[half width, half height at distance 1],"k"}}],
  "instances": {"mango": [[x,y,z,yaw,scale], ...], "sedan_red": [[x,y,z,yaw,scale,climb east,climb south], ...]},
  "npcs": [{"model":"f2","path":[[x,y,z],...],"speed":1.3,"tint":0-1,"yaw":radians}],
  "crowd": ["models/people_f_1.glb", ...],
  "events": [{"id","period":seconds,"ball":[[seconds,x,y,z],...],
              "people":[{"model":"f5","at":[x,y,z],"yaw":radians,"do":["Sit","SitTalk"],"acts":[[seconds,"SitClap"]],"tint":"#2f62b5"}]}],
  "portals": [{"position","radius","label","to":{"position","yaw"}}],
  "models": [{"url","position","yaw"}],
  "interiors": [{"name","min","max","exposure","envIntensity","lights":[{"position","color","intensity","distance"}]}],
  "map": {"bounds":[minX,minZ,maxX,maxZ],"areas":[{"kind":"lawn"|"road"|"walk"|"lot","polygon","holes"}],"buildings":[{"name","polygon"}],"paths":[...]},
  "light": {"maps":{"group":"file"},"bounds":[minX,minZ,maxX,maxZ],"scale","indoor":["group"]},
  "traffic": {"model","kinds":{"sedan":{"size":[length,width,height,front axle,rear axle,half track,wheel radius],"share","pull","pace","paint":[["#a9adb0",metallic,weight]]}},
              "routes":[{"id","points":[[x,y,z,metres per second[,rise towards the left, metres per metre]],...],"every":seconds,"beside":"id","line":-1|1,"who":["sedan"],
                         "stops":[{"at":metres,"share","wait":[seconds,seconds],"who","aside":metres}],"give":[{"at":metres,"to":"id","span":[metres,metres],"way":metres}]}]},
  "detail": {"group": metres}, "later": [{"model","maps":["group"]}], "film": "film/campus.mp4" }
```

Everything after `npcs` is optional. A path with one point is a person who stands there. Without `crowd` the two main students stand in for everybody whose name starts with f or m. Climbs are metres per metre, for vehicles that stand on a slope.

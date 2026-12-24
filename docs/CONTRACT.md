# Asset contract

Units are metres. Blender is Z-up, glTF/three.js is Y-up: Blender (x, y, z) -> three (x, z, -y).
Everything is authored by Python scripts in `blender/` and exported as `.glb` to `public/models/`.
All JSON coordinates are in three.js space.

## Characters: `student_f.glb`, `student_m.glb`
- Feet at the origin, facing three.js +Z (Blender -Y). Height 1.62 m (f), 1.73 m (m).
- One armature. In-place looping clips named exactly `Idle`, `Walk`, `Run`, `Wave`.
- Authored ground speed: Walk 1.4 m/s, Run 4.0 m/s (feet must not slide at these speeds).
- Under 60k triangles and 4 MB each. No Draco or meshopt extension.

## Campus: `campus.glb`
- Meshes named `COL_*` are invisible collision geometry. Nothing else collides.
- Materials whose name starts with `GLASS_` are glazing. `LAMP_*` are emissive at night.

## Props: `props.glb`
- Top-level nodes, each at the origin, for example `tree_a`, `palm`, `bench`, `lamp`.
- Placed with GPU instancing from `campus.json`.

## Data: `public/data/campus.json`
```
{ "spawn": {"position":[x,y,z], "yaw":radians},
  "stops": [{"id","title","subtitle","body","position":[x,y,z],"radius":m,
             "camera":{"position":[x,y,z],"target":[x,y,z]}, "sourced":bool, "source":url|null}],
  "instances": {"tree_a": [[x,y,z,yaw,scale], ...]},
  "npcs": [{"model":"student_f"|"student_m","path":[[x,y,z],...],"speed":1.3,"tint":0-1}],
  "map": {"bounds":[minX,minZ,maxX,maxZ],
          "buildings":[{"name","polygon":[[x,z],...]}], "paths":[[[x,z],...]]} }
```
yaw 0 faces +Z, positive turns counter-clockwise seen from above.

## Extra placed models (addition)
`campus.json` may also contain:
```
"models": [{"url":"models/hall.glb","position":[x,y,z],"yaw":0}],
"interiors": [{"name","min":[x,y,z],"max":[x,y,z],"exposure":1.0,"envIntensity":0.35,
               "lights":[{"position":[x,y,z],"color":"#ffd9a8","intensity":n,"distance":m}]}]
```
`COL_*` meshes inside extra models join the same collision world. While the player is inside an
interior box, blend exposure, environment intensity and lights to that interior's values.

## University Hall: `hall.glb`
- Origin at the centre of the entrance threshold, floor level y = 0. Interior extends towards three.js -Z.
- Fits x within +-13.5, z from 0 to -42, y from -3 to 9.5. Door opening at the origin: 3.6 m wide, 2.6 m high.

## Prop nodes: `props.glb`
`tree_mango`, `tree_acacia`, `palm_royal`, `palm_small`, `shrub_round`, `shrub_flower`, `hedge_1m`,
`planter_teal`, `lamp_globe`, `lamp_street`, `bench`, `bin`, `car_a`, `car_b`, `van`, `jeepney`, `flagpole`

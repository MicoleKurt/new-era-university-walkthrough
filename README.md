# New Era University walkthrough

A 3D walk through the main campus of New Era University in Quezon City, Philippines. It runs in the browser. The campus was modelled in Blender with Python scripts and is drawn live with three.js.

**[Open the walkthrough](https://micolekurt.github.io/new-era-university-walkthrough/)**

![Main Building with two students in uniform](renders/campus/front.png)

> Unofficial student project. Not affiliated with or endorsed by New Era University. The official seal is not used.

## What you can do

- Walk freely as a student in uniform, or take a guided tour with seven stops
- Go up the main steps, through the lobby and into University Hall
- Switch between morning, golden hour and night
- Open the map and jump to any stop

| Control | Desktop | Phone |
|---|---|---|
| Move | `W A S D` or arrow keys | Left joystick |
| Run | `Shift` | Run button |
| Look | Drag | Drag on the right |
| Read about a stop | `E` | Tap the prompt |
| Wave | `T` | |

## How accurate is it?

| Part | Based on |
|---|---|
| Building outlines, roads, rotunda, driveway, neighbouring houses | OpenStreetMap |
| Facades, colours, roofs, window rhythm, uniforms, University Hall interior | Photographs published on [neu.edu.ph](https://neu.edu.ph/main/about-us) |
| History and dates | [About us](https://neu.edu.ph/main/about-us), neu.edu.ph |
| Which college is in which building | [Student services](https://neu.edu.ph/main/student-services), neu.edu.ph |
| Heights, planting, furniture, rear facades, where University Hall sits inside the Main Building | Estimated |

The front of the Main Building follows the repainted scheme seen in the university's 2026 photographs.

The gym, the covered court and the dormitories are not modelled in detail. Corrections and photographs are welcome: open an issue.

## Run it

```sh
npm install
npm run dev
```

`npm run build` writes a static site to `dist/`. Every push to `main` deploys it to GitHub Pages.

Tests: `npm run test:unit` and `npm run test:e2e`.

## Rebuild the models

The scripts need Blender 5.3 as a Python module and Python 3.13.

```sh
pip install bpy==5.3.1 shapely mapbox_earcut pillow numpy
python blender/campus.py      # campus.glb and campus.json
python blender/hall.py        # hall.glb
python blender/props.py       # props.glb
npm pack makehuman-data && tar xzf makehuman-data-0.0.2.tgz
python blender/people.py package/public/data   # student_f.glb and student_m.glb
```

`campus.py` also bakes the soft shading, which takes a few minutes. Pass `--no-bake` while editing.

`docs/CONTRACT.md` describes how the models and the app fit together.

## Credits

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License. `blender/osm_context.json` is an extract of it and stays under that licence.

The students' heads and hair derive from the MakeHuman project. See [NOTICE.md](NOTICE.md) for all third-party material.

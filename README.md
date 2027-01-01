# New Era University walkthrough

A 3D walk through the main campus of New Era University in Quezon City, Philippines. It runs in the browser. Every building was modelled in Blender from photographs whose camera positions were worked out first, so that the model and the photo fall on top of each other.

**[Open the walkthrough](https://micolekurt.github.io/new-era-university-walkthrough/)**

![The rotunda and the Main Building](renders/campus/rotunda.jpg)

![Students on the covered walk](renders/campus/covered-walk.jpg)

*Rendered in Blender from the same model. The live walk uses light that was traced in Blender beforehand.*

> Unofficial student project. Not affiliated with or endorsed by New Era University or the Iglesia ni Cristo. Signs and emblems appear only where they stand on the real buildings, in simplified form.

## What you can do

- Walk freely as a student in uniform, or take a guided tour with 26 stops
- Go up the main steps into the lobby, up to University Hall and the gym of the NEU Hunters on the 4th floor, and into the School of Management, the library, the recreation center, and the shops, the cafe and the food hall of UTC
- Walk in through the open passage under the front stairs, past the guard, to the corridors of all four floors, and take the lift between them
- Watch a volleyball game in the covered court, a program on the field stage, a forum in University Hall, and people eating at UTC
- Switch between morning, golden hour and night, and jump to any stop on the map
- Hear the campus: steps, voices, birds, traffic, the game and the food court, each from where it is, with a loudspeaker button on the screen
- Listen to three quiet pieces of music made for this walk, with their own switch and volume in Settings

| Control | Desktop | Phone |
|---|---|---|
| Move | `W A S D` or arrow keys | Left joystick |
| Run | `Shift` | Push the joystick further, or the run button |
| Look | Drag | Drag anywhere else |
| Camera distance | Mouse wheel | Pinch |
| Read about a stop, use stairs and doors | `E` | Tap the prompt |
| Wave | `T` | Hand button |
| Full screen | | Button at the top (not on iPhone) |

## Stops

Main gate, rotunda, Main Building, University Hall, inner courtyard, NEU Gymnasium, NEU Covered Court, Integrated School, open field, Professional Schools Building, Central Recreation and Fitness Center, Lokal ng New Era University, School of Management, UNLAD Trade Center with its food hall, shops and Embrace Cafe, NEU Library, The Barn Studio.

## How accurate is it?

| Part | Based on |
|---|---|
| Outlines of buildings, roads, walks, car parks, trees | OpenStreetMap, Google Open Buildings and the current satellite view, checked to about half a metre where a kerb is visible |
| Heights, windows, columns, signs, colours | Published photographs with solved camera positions, usually within a few centimetres to 0.4 m |
| Slopes | Copernicus and SRTM elevation data, corrected with levels measured in photographs, about ±1 m |
| Interiors of the gym, University Hall and the corridors of the Main Building | Photographs published by the university and frames of public videos |
| Food hall and shops of UTC, Embrace Cafe | A broadcast picture of October 2025, opening pictures of 2023 and pictures of the cafe from 2019 |
| First floor of the Main Building: rooms 107 to 123 with their doors, the canteen's double door, the lobby with its posts, the lift, the corridor between the two small courts, both ends of the corridors, fire extinguishers | Photographs of the two posted evacuation plans ("Ground floor, Main Building", date unknown), laid over the model; they fit to about 0.5 m in the west and 1.5 m in the east. The place of the lift was confirmed by a student; its look follows a picture from a public video. That the picture shows this lift, and which floor, is inferred |
| Events, clothes, lanyards | Photographs of 2024 to 2026: covered court, field stage, NEU Fair |
| History and dates | [About us](https://neu.edu.ph/main/about-us) and the university's posts, linked at each stop |

Not everything has been photographed in public. These parts are estimates or still in work:

- University Hall: the left half of its lobby, and the backstage. Its place, the east end of the fourth floor, was confirmed by a student; the front follows a video of about 2024, the pictures in its window are drawn anew
- UTC: the west side of the food hall, the rear of the shops, the counter of the cafe. That the cafe of 2019 is the one at UTC is likely, not proven
- Most gates: their places come from the map, no photograph shows them for certain
- The way in under the front stairs of the Main Building: that it is open and leads past a guard was told by a student, and pictures of 2017 and 2019 show a porch with plain walls, short handrails and dark doorways in its back wall. The width of the second doorway, the porch's steps and the way from there to the lobby are a plain guess: no photograph shows them
- The lobby of the first floor: its outline, the posts and the three steps follow the posted plan. Paint, floor, lamps and the height of the steps are a guess. The plan also draws gates between the front posts; they may belong to the floor above, so they are left out
- The first-floor corridors of the Main Building: walls, floors, ceilings, lamps, doors, skirting and the style of the room plates are taken from the floors above. The canteen door, the walls of the rooms between the small courts and the size of the two evacuation boards are plain guesses. That the wall behind the stage has no windows is a guess as well
- Room numbers: every room has two doors, and which of them carries the number is a guess. 118 stands on the plans twice, on each side of the canteen; only the western room has a plate. Rooms 101 to 105 carry no number, because only a student's plan names them
- The ends of the first-floor corridors: the plan shows stairs, toilets, more rooms and a large hall behind them. Here they are closed doors, in the north-west corner in another place than on the plan, and in the east the corridors open to the covered walk round the hall. The plan also hatches a strip across the quadrangle; no photograph shows one, so there is none. The two steps down to that walk in the east and its lower ceiling are a guess, made so that the floors meet
- Beside the lobby the plan shows a short second flight of stairs on each side, to a store room in the west and a men's toilet in the east. Neither the flights nor the rooms are built
- The corridor behind the stage opens to the strip behind the stage wall in one bay, with steps to both sides, as on the plan. That these steps lead down, and that there are two, is a guess
- The lift: its plate with the word ELEVATOR, the same look on all four floors, and the lamp in the corridor in front of it. The lift picture was taken by day and shows no lamp
- The boards that name the offices on the 2nd to 4th floor of the Main Building
- The lamps that light the letters of the library at night. No picture shows the building after dark
- Rear facades and the small inner courts of the Main Building, the west ends and three courts of the Integrated School, the north wall of the gym
- Both long sides and the inside of the Central Recreation and Fitness Center
- What stands under dense tree crowns, and the houses around the campus, which follow the real outlines and roof colours but not their real fronts
- The gate: the satellite view shows a white canopy that street photographs of July 2026 do not show yet. The model follows the satellite view
- Species of single trees, stains and cracks, parked cars, and of course the people and what they do

Corrections and photographs are welcome: open an issue.

## Run it

```sh
npm install
npm run dev
```

`npm run build` writes a static site to `dist/`. Every push to `main` that changes the page deploys it to GitHub Pages.

The build also packs the campus for the download (`scripts/pack/`): it reads the ordinary files in `public/`, squeezes them, and puts what the first view does not need into files of their own, which the page fetches while the visitor walks. Nothing in `public/` changes, and there is no other step after a model has changed. `node scripts/pack/index.mjs` lists the sizes. `npm run dev` uses the ordinary files; `npm run build && npm run preview` shows what visitors get.

If the walk runs badly somewhere, open the page with `?stats=1` at the end of the address, or switch on *Show speed* in Settings, and take a picture of the screen: the corner then shows pictures a second, the quality in use, the size that is really drawn and an estimate of the graphics memory.

Tests: `npm run test:unit` and `npm run test:e2e`.

## Rebuild the campus

```sh
pip install -r blender/requirements.txt        # Blender 5.3 as a Python module, Python 3.13
python blender/shot.py --mods all --slopes --cam "rotunda 6.3 0.2 57.4 -1.6 4.7 28 72" --size 1280x720 --spp 40 --out renders/tmp
python blender/campus.py --scale 0.25 --quality 0.1     # the page's files with coarse light
```

Full light, the tour pictures and the film need many hours on one computer. `.github/workflows/render.yml` spreads them over GitHub's runners, which are free for public repositories: say what you want in `blender/render.json` and push.

[docs/CONTRACT.md](docs/CONTRACT.md) describes how the parts fit together.

## Credits

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Open Database License. Building outlines and heights: Google Open Buildings, CC BY 4.0. Scanned surfaces and skies: [Poly Haven](https://polyhaven.com), CC0. The students derive from the MakeHuman project and the Microsoft Rocketbox avatars (MIT License). See [NOTICE.md](NOTICE.md) for all third-party material.

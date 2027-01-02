# Third-party material

## Map and terrain data

- **OpenStreetMap:** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Open Database License 1.0. `blender/site_plan.py`, `blender/ground.json`, `blender/plants.json` and `blender/around.json` contain or build on extracts of it and stay under that licence.
- **Google Open Buildings v3** and **Open Buildings 2.5D Temporal** (building outlines and heights, 2023): Creative Commons Attribution 4.0. Changed: moved to fit the campus frame, corrected with photographs.
- **Terrain:** `blender/relief.json` is derived from Copernicus DEM GLO-30 (© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved) and NASA SRTM (public domain), corrected with photographs.

Satellite pictures and photographs were used only to look at and measure from. None of them is part of this repository.

## Surfaces, skies, plants and people

- **Scanned surfaces and skies:** [Poly Haven](https://polyhaven.com), CC0 1.0. `blender/assets.py` lists and downloads them; the skies in `public/sky` are reduced copies of kloofendal_38d_partly_cloudy_puresky, kloppenheim_06_puresky and qwantani_moonrise_puresky.
- **Leaves of the plants seen close by:** `blender/cards/sprays.webp` and `sprays_b.webp` show plants grown by `blender/near_plants.py` and `near_more.py`. The pictures on their leaves come from the Poly Haven scans anthurium_botany_01, island_tree_01, periwinkle_plant and searsia_lucida, CC0 1.0; see `public/licenses/polyhaven.txt`.
- **Students:** derived from the [MakeHuman project](http://www.makehumancommunity.org/). Base mesh, morph targets and proxies come from the npm package `makehuman-data` 0.0.2, which labels them AGPL-3.0; MakeHuman itself publishes its core assets under CC0 1.0. The skin pictures belong to MakeHuman's `makehuman_system_assets` (CC0 1.0) and are fetched from the copy in [humanforge](https://github.com/abdulrehman043/humanforge). Clothes, hair and movements are made by the scripts in `blender/people*.py`. No real person was a model for the faces.

## Sounds

The files in `public/sound` are cut, layered, filtered and levelled from the recordings below, all found on [Wikimedia Commons](https://commons.wikimedia.org). Sounds not listed here or below are made by calculation: birds, leaves, street, ventilation, steps, ball, whistle, shoes that squeak, horns, engines, tyres, the voice in the loudspeakers (nobody's voice, no words) and the clapping.

| File | Recording | Author | Licence |
|---|---|---|---|
| `steps.mp3` (scraping soles only) | [Sandle on brick](https://commons.wikimedia.org/wiki/File:Sandle_on_brick_(Gravity_Sound).wav), [Sandle on brick 2](https://commons.wikimedia.org/wiki/File:Sandle_on_brick_2_(Gravity_Sound).wav) | Gravity Sound | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) |
| `talk.mp3` | [Restaurant ambience](https://commons.wikimedia.org/wiki/File:Restaurant_ambience.ogg), three places on top of each other, so that no word can be followed | stephan, pdsounds.org | Public domain |
| `sizzle.mp3` | [Frying fries](https://commons.wikimedia.org/wiki/File:Frying_fries_going_in_and_out_of_oil.ogg), [Oil boiling](https://commons.wikimedia.org/wiki/File:Oil_boiling.ogg) | ezwa, pdsounds.org | Public domain |
| `plates.mp3` | [Cutlery on table](https://commons.wikimedia.org/wiki/File:Cutlery_on_table.ogg), [Kitchen tidy up](https://commons.wikimedia.org/wiki/File:Kitchen_tidy_up.ogg) | thore; starlite, pdsounds.org | Public domain |
| `night.mp3` | [Country night noise](https://commons.wikimedia.org/wiki/File:Country_night_noise.ogg), a village in Taiwan | hc, pdsounds.org | Public domain |
| `near.mp3` (thinly, below voices made by calculation) | [Restaurant ambience](https://commons.wikimedia.org/wiki/File:Restaurant_ambience.ogg) | stephan, pdsounds.org | Public domain |
| `wet.mp3` (scraping soles only) | [Sandle on brick](https://commons.wikimedia.org/wiki/File:Sandle_on_brick_(Gravity_Sound).wav), [Sandle on brick 2](https://commons.wikimedia.org/wiki/File:Sandle_on_brick_2_(Gravity_Sound).wav) | Gravity Sound | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) |

Made by calculation alone: everything in `life.mp3` (laughter, a crowd that cheers or sighs, wings, dogs, a rooster, pages, doors, a lift, a school bell, flag cloth, drops, a blender, chairs), `unit.mp3` (outdoor unit of an air conditioner), `cloth.mp3` (tents in the wind), `rain.mp3`, `patter.mp3`, `roof.mp3`, `canvas.mp3` and `thunder.mp3`. The voices are nobody's, and say nothing. The school bell is an ordinary electric bell, not a recording of the one at the university.

The music, `music-1.mp3` to `music-3.mp3`, consists of three pieces composed for this walkthrough and calculated from recordings of single notes. The notes were tuned, softened and given an echo. The soft strings in `music-3.mp3` are made by calculation.

| File | Notes from | Author | Licence |
|---|---|---|---|
| `music-1.mp3`, `music-2.mp3`, `music-3.mp3` | [Salamander Grand Piano V3](https://archive.org/details/SalamanderGrandPianoV3), from the package [@audio-samples/piano-velocity8](https://www.npmjs.com/package/@audio-samples/piano-velocity8) | Alexander Holm | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| `music-2.mp3` | Nylon guitar of [tonejs-instruments](https://github.com/nbrosowsky/tonejs-instruments), from the package [tonejs-instrument-guitar-nylon-wav](https://www.npmjs.com/package/tonejs-instrument-guitar-nylon-wav) | Nicholas P. Brosowsky | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |

## Code and fonts

- **three.js** and **three-mesh-bvh:** MIT.
- **Basis Universal transcoder** (`public/basis`): Apache License 2.0, © Binomial LLC.
- **Edge-aware upscaling** (`src/render/upscale.ts`): after AMD FidelityFX Super Resolution 1.0, MIT License, © Advanced Micro Devices, Inc.
- **meshoptimizer / gltfpack** (used to compress the models): MIT.
- **Fonts:** Overpass and Source Serif 4, SIL Open Font License 1.1.

## Microsoft Rocketbox avatars
- **Hair in strands** (`public/models/hair.glb`) and the **ID lace**: made from numbers by the scripts in `blender/hair`; the lace is drawn after photographs of the university's own one.

Heads, hair, and the folds and seams of the clothes of all people come from the [Microsoft Rocketbox Avatar Library](https://github.com/microsoft/Microsoft-Rocketbox), changed here: skin, eyes and hair have new tones, the clothes are the uniforms of the university. Files `people_*.glb`, `student_*.glb` and `public/faces`, made by the scripts in `blender/faces` and `blender/faces_r5`. Copyright (c) 2020 Microsoft, MIT License: [public/licenses/rocketbox.txt](public/licenses/rocketbox.txt).

# Third-party material

## Map and terrain data

- **OpenStreetMap:** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Open Database License 1.0. `blender/site_plan.py`, `blender/ground.json`, `blender/plants.json` and `blender/around.json` contain or build on extracts of it and stay under that licence.
- **Google Open Buildings v3** and **Open Buildings 2.5D Temporal** (building outlines and heights, 2023): Creative Commons Attribution 4.0. Changed: moved to fit the campus frame, corrected with photographs.
- **Terrain:** `blender/relief.json` is derived from Copernicus DEM GLO-30 (© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved) and NASA SRTM (public domain), corrected with photographs.

Satellite pictures and photographs were used only to look at and measure from. None of them is part of this repository.

## Surfaces, skies, plants and people

- **Scanned surfaces and skies:** [Poly Haven](https://polyhaven.com), CC0 1.0. `blender/assets.py` lists and downloads them; the skies in `public/sky` are reduced copies.
- **Students:** derived from the [MakeHuman project](http://www.makehumancommunity.org/). Base mesh, morph targets and proxies come from the npm package `makehuman-data` 0.0.2, which labels them AGPL-3.0; MakeHuman itself publishes its core assets under CC0 1.0. The skin pictures belong to MakeHuman's `makehuman_system_assets` (CC0 1.0) and are fetched from the copy in [humanforge](https://github.com/abdulrehman043/humanforge). Clothes, hair and movements are made by the scripts in `blender/people*.py`. No real person was a model for the faces.

## Code and fonts

- **three.js** and **three-mesh-bvh:** MIT.
- **Basis Universal transcoder** (`public/basis`): Apache License 2.0, © Binomial LLC.
- **Edge-aware upscaling** (`src/render/upscale.ts`): after AMD FidelityFX Super Resolution 1.0, MIT License, © Advanced Micro Devices, Inc.
- **meshoptimizer / gltfpack** (used to compress the models): MIT.
- **Fonts:** Overpass and Source Serif 4, SIL Open Font License 1.1.

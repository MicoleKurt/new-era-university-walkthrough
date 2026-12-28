import { type Camera, type Color, Group, type Mesh, type Object3D, type Vector3, type WebGLRenderer } from 'three';
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { AssetError, parseCampusData } from '../core/campus-data';
import { CharacterAsset } from '../actors/character';
import { downloadAll, type DownloadProgress } from '../core/download';
import { dropLargest, freeCopies, freePicture, halvePictures, picturesOf, smallMemory, smallScreen } from '../core/memory';
import type { CampusData, CharacterId } from '../types';
import { BakedLight, lightFiles } from './baked-light';
import { CollisionWorld } from './collision';
import type { ShadowBox } from './environment';
import { Grill } from './grill';
import { Grass, LawnMap } from './grass';
import { Interiors, PlacedModelCuller } from './interiors';
import { disposeLampLight, loadLampLight } from './lamp-light';
import { LightPool } from './lights';
import { MaterialLibrary } from './materials';
import { Parts } from './parts';
import { Props } from './props';
import { disposeTree, isMesh } from './scene-utils';
import { readSkies, SKY_FILES, type SkySet } from './sky';

const GLB_MAGIC = 0x46546c67;
/** Rooms that are larger than the building around them stand below this height, where nobody sees the campus. */
export const UNDERGROUND = -40;

export interface CampusAssets {
  base: string;
  data: CampusData;
  campus: GLTF;
  props: GLTF;
  /** Holds every material that several models share, one mesh each. */
  surfaces: Object3D | null;
  placed: GLTF[];
  characters: Record<CharacterId, CharacterAsset>;
  skies: SkySet;
  light: BakedLight;
  /** Loads one of `data.later`, light maps included. */
  loadPart: (part: CampusData['later'][number]) => Promise<GLTF>;
  /** Loads one of `data.crowd`. */
  loadPeople: (file: string) => Promise<CharacterAsset>;
  /** Nothing more is coming. Ends the helpers that unpack pictures, each of which holds tens of megabytes. */
  finish: () => void;
}

/** Downloads everything. The data file comes first, because it lists the extra models. */
export async function loadCampusAssets(
  base: string,
  renderer: WebGLRenderer,
  onProgress: (p: DownloadProgress, stage: 'download' | 'prepare') => void,
): Promise<CampusAssets> {
  const [jsonBuffer] = await downloadAll([`${base}data/campus.json`], () => {});
  let raw: unknown;
  try {
    raw = JSON.parse(new TextDecoder().decode(jsonBuffer));
  } catch {
    throw new AssetError('campus.json', 'campus.json is not valid JSON.');
  }
  const data = parseCampusData(raw);
  const modelUrls = [...new Set(data.models.map((m) => m.url))];
  // Without light maps the models carry their own textures, as in the test campus.
  const shared = data.light ? ['models/surfaces.glb'] : [];
  const models = ['models/campus.glb', 'models/props.glb', 'models/student_f.glb', 'models/student_m.glb', ...modelUrls, ...shared];
  const files = [...models, ...SKY_FILES, ...lightFiles(data)];
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const pictures = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer);
  if (smallMemory()) pictures.setWorkerLimit(2);
  loader.setKTX2Loader(pictures);
  // Models are unpacked while others are still on their way, and the packed ones are dropped at once.
  const small = new Map<string, ArrayBuffer>();
  const parsed = (
    await downloadAll(
      files.map((f) => base + f),
      (p) => onProgress(p, p.fraction < 1 ? 'download' : 'prepare'),
      async (buffer, i): Promise<GLTF | null> => {
        if (i < models.length) return parseGlb(loader, buffer, files[i]);
        small.set(files[i], buffer);
        return null;
      },
    )
  ).slice(0, models.length) as GLTF[];
  const file = (name: string): ArrayBuffer => small.get(name) as ArrayBuffer;
  const skies = await readSkies(file);
  if (smallMemory()) for (const { scene } of [parsed[2], parsed[3]]) picturesOf(scene).forEach(freePicture);
  const light = new BakedLight(data.light, data.interiors);
  const later = new Set(data.later.flatMap((part) => part.maps));
  await light.add(Object.keys(data.light?.maps ?? {}).filter((group) => !later.has(group)), file);
  small.clear();
  const [campus, props, female, male, ...extra] = parsed;
  const surfaces = shared.length > 0 ? extra[modelUrls.length].scene : null;
  return {
    base,
    data,
    campus,
    props,
    surfaces,
    skies,
    light,
    placed: data.models.map((m) => {
      const gltf = extra[modelUrls.indexOf(m.url)];
      const scene = new Group();
      // A model placed more than once shares geometry, but needs its own node.
      scene.add(gltf.scene.parent ? gltf.scene.clone() : gltf.scene);
      scene.position.set(...m.position);
      scene.rotation.y = m.yaw;
      if (m.scale) scene.scale.set(...m.scale);
      return { ...gltf, scene };
    }),
    characters: { student_f: new CharacterAsset(female, 'student_f.glb'), student_m: new CharacterAsset(male, 'student_m.glb') },
    loadPart: async ({ model, maps }) => {
      const names = light.mapFiles(maps);
      const [buffer, ...rest] = await downloadAll([model, ...names].map((name) => base + name), () => {});
      await light.add(maps, (name) => rest[names.indexOf(name)]);
      return parseGlb(loader, buffer, model);
    },
    finish: () => pictures.dispose(),
    loadPeople: async (file) => {
      const [buffer] = await downloadAll([base + file], () => {});
      const gltf = await parseGlb(loader, buffer, file);
      // The people of these files stand at a distance or beside the visitor, never right in front of the lens.
      if (smallScreen()) await halvePictures(gltf.scene, 1024);
      if (smallMemory()) picturesOf(gltf.scene).forEach(freePicture);
      return new CharacterAsset(gltf, file);
    },
  };
}

async function parseGlb(loader: GLTFLoader, buffer: ArrayBuffer, file: string): Promise<GLTF> {
  const name = file.split('/').pop() ?? file;
  if (buffer.byteLength < 12 || new DataView(buffer).getUint32(0, true) !== GLB_MAGIC) {
    throw new AssetError(name, `The file ${name} is not a 3D model. The site may be missing its assets.`);
  }
  try {
    const gltf = await loader.parseAsync(buffer, '');
    // It holds on to the whole file, and nobody asks it for more.
    (gltf as { parser: unknown }).parser = null;
    if (smallScreen()) {
      dropLargest(gltf.scene, 2048);
      await halvePictures(gltf.scene, 2048);
    }
    return gltf;
  } catch (error) {
    throw new AssetError(name, `The file ${name} is damaged: ${error instanceof Error ? error.message : String(error)}`);
  }
}

/** The static world: campus, props, extra models, collision, and the lamps between them. */
export class Campus {
  readonly root = new Group();
  /** Everything under the open sky. */
  private readonly outside = new Group();
  readonly collision: CollisionWorld;
  readonly interiors: Interiors;
  readonly lights: LightPool;
  readonly materials = new MaterialLibrary();
  readonly props: Props;
  readonly culler: PlacedModelCuller;
  readonly grass: Grass;
  readonly parts = new Parts();
  private readonly grill: Grill;
  private readonly sources: Object3D[];
  private disposed = false;

  constructor(
    private readonly assets: CampusAssets,
    private readonly anisotropy: number,
  ) {
    const { data, light } = assets;
    const placed = assets.placed.map((g) => g.scene as Object3D);
    this.root.name = 'campus';
    this.collision = CollisionWorld.extractFrom([assets.campus.scene, ...placed]);
    if (assets.surfaces) this.materials.share(assets.surfaces);
    this.materials.dress(assets.campus.scene);
    eachMesh(assets.campus.scene, (mesh) => light.light(mesh));
    this.materials.prepare(assets.campus.scene, anisotropy);
    this.materials.prepare(assets.props.scene, anisotropy);
    eachMesh(assets.props.scene, (mesh) => light.stand(mesh));
    for (const scene of placed) {
      eachMesh(scene, (mesh) => light.light(mesh)); // A room with traced light, such as University Hall.
      this.materials.prepare(scene, anisotropy, true);
    }
    this.props = new Props(assets.props.scene, data.instances, this.materials);
    const [minX, minZ, maxX, maxZ] = data.map.bounds;
    this.grass = new Grass(new LawnMap(assets.campus.scene, minX, minZ, maxX, maxZ));
    light.stand(this.grass.mesh);
    const fixed = this.parts.add(assets.campus.scene, data.detail);
    this.grill = new Grill(assets.props.scene);
    this.outside.add(fixed, this.props.root, this.grass.mesh, this.grill.root);
    this.root.add(this.outside, ...placed);
    [fixed, ...placed].forEach(freeze);
    this.lights = new LightPool(this.props.lampPositions, data.lamps);
    this.root.add(this.lights.root);
    this.interiors = new Interiors(data.interiors);
    this.culler = new PlacedModelCuller(placed);
    this.sources = [fixed, assets.props.scene, ...placed, ...(assets.surfaces ? [assets.surfaces] : [])];
    assets.campus.scene.clear(); // The batches have copies of all its shapes.
    if (smallMemory()) freeCopies(this.root);
  }

  /** Adds the other parts of the campus one by one, once the visitor can already walk. */
  async loadRest(compile: (part: Object3D) => Promise<unknown>): Promise<void> {
    const lamps = loadLampLight(`${this.assets.base}light/lamps.bin`).then((field) => {
      if (field && !this.disposed) this.lights.setField(field);
    });
    for (const part of this.assets.data.later) {
      try {
        const { scene } = await this.assets.loadPart(part);
        if (this.disposed) return disposeTree(scene);
        this.materials.dress(scene);
        eachMesh(scene, (mesh) => this.assets.light.light(mesh));
        this.materials.prepare(scene, this.anisotropy);
        const fixed = this.parts.add(scene, this.assets.data.detail);
        if (smallMemory()) freeCopies(fixed);
        await compile(fixed); // Without this the picture would freeze while the graphics card builds new shaders.
        if (this.disposed) return disposeTree(fixed);
        this.outside.add(fixed);
        freeze(fixed);
        this.sources.push(fixed);
      } catch (error) {
        console.warn(`${part.model} did not load, so this part of the campus stays empty.`, error);
      }
    }
    await lamps;
  }

  update(dt: number, focus: Vector3, camera: Camera, shadows: ShadowBox, night: number, sky: Color): void {
    const eye = camera.position;
    this.outside.visible = eye.y > UNDERGROUND;
    if (this.outside.visible) {
      this.props.update(camera, shadows);
      this.parts.update(eye, shadows.reach);
      this.grass.update(focus);
    }
    this.culler.update(eye);
    this.lights.update(dt, focus, night, this.interiors.lights);
    this.grill.update(dt, camera, night, sky);
    this.materials.setNight(night);
  }

  dispose(): void {
    this.disposed = true;
    this.props.dispose();
    this.grass.dispose();
    this.grill.dispose();
    this.lights.dispose();
    disposeLampLight();
    this.materials.dispose();
    this.assets.light.dispose();
    this.collision.dispose();
    this.sources.forEach(disposeTree);
    this.root.removeFromParent();
  }
}

function eachMesh(root: Object3D, run: (mesh: Mesh) => void): void {
  const meshes: Mesh[] = [];
  root.traverse((o) => {
    if (isMesh(o)) meshes.push(o);
  });
  meshes.forEach(run);
}

/** Static nodes keep their matrices, which saves recomputing thousands of them every frame. */
function freeze(root: Object3D): void {
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    o.matrixAutoUpdate = false;
  });
}

import { Group, type Object3D, type Vector3 } from 'three';
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { AssetError, parseCampusData } from '../core/campus-data';
import { CharacterAsset } from '../actors/character';
import { downloadAll, type DownloadProgress } from '../core/download';
import type { CampusData, CharacterId } from '../types';
import { CollisionWorld } from './collision';
import { Grass, LawnMap } from './grass';
import { Interiors, PlacedModelCuller } from './interiors';
import { LightPool } from './lights';
import { MaterialLibrary } from './materials';
import { Props } from './props';
import { disposeTree } from './scene-utils';

const GLB_MAGIC = 0x46546c67;

export interface CampusAssets {
  data: CampusData;
  campus: GLTF;
  props: GLTF;
  placed: GLTF[];
  characters: Record<CharacterId, CharacterAsset>;
}

/** Downloads everything. The data file comes first, because it lists the extra models. */
export async function loadCampusAssets(
  base: string,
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
  const files = ['models/campus.glb', 'models/props.glb', 'models/student_f.glb', 'models/student_m.glb', ...modelUrls];
  let last: DownloadProgress = { fraction: 0, loadedBytes: 0 };
  const buffers = await downloadAll(files.map((f) => base + f), (p) => {
    last = p;
    onProgress(p, 'download');
  });

  const loader = new GLTFLoader();
  const parsed: GLTF[] = [];
  for (let i = 0; i < files.length; i++) {
    onProgress(last, 'prepare');
    parsed.push(await parseGlb(loader, buffers[i], files[i]));
  }
  const [campus, props, female, male, ...extra] = parsed;
  return {
    data,
    campus,
    props,
    placed: data.models.map((m) => {
      const gltf = extra[modelUrls.indexOf(m.url)];
      const scene = new Group();
      // A model placed more than once shares geometry, but needs its own node.
      scene.add(gltf.scene.parent ? gltf.scene.clone() : gltf.scene);
      scene.position.set(...m.position);
      scene.rotation.y = m.yaw;
      return { ...gltf, scene };
    }),
    characters: { student_f: new CharacterAsset(female, 'student_f.glb'), student_m: new CharacterAsset(male, 'student_m.glb') },
  };
}

async function parseGlb(loader: GLTFLoader, buffer: ArrayBuffer, file: string): Promise<GLTF> {
  const name = file.split('/').pop() ?? file;
  if (buffer.byteLength < 12 || new DataView(buffer).getUint32(0, true) !== GLB_MAGIC) {
    throw new AssetError(name, `The file ${name} is not a 3D model. The site may be missing its assets.`);
  }
  try {
    return await loader.parseAsync(buffer, '');
  } catch (error) {
    throw new AssetError(name, `The file ${name} is damaged: ${error instanceof Error ? error.message : String(error)}`);
  }
}

/** The static world: campus, props, extra models, collision, and the lamps between them. */
export class Campus {
  readonly root = new Group();
  readonly collision: CollisionWorld;
  readonly interiors: Interiors;
  readonly lights: LightPool;
  readonly materials = new MaterialLibrary();
  readonly props: Props;
  readonly culler: PlacedModelCuller;
  readonly grass: Grass;
  private readonly sources: Object3D[];

  constructor(assets: CampusAssets, anisotropy: number) {
    const placed = assets.placed.map((g) => g.scene as Object3D);
    this.root.name = 'campus';
    this.collision = CollisionWorld.extractFrom([assets.campus.scene, ...placed]);
    this.materials.prepare(assets.campus.scene, anisotropy);
    this.materials.prepare(assets.props.scene, anisotropy);
    for (const scene of placed) this.materials.prepare(scene, anisotropy, true);
    this.props = new Props(assets.props.scene, assets.data.instances, this.materials);
    const [minX, minZ, maxX, maxZ] = assets.data.map.bounds;
    this.grass = new Grass(new LawnMap(assets.campus.scene, minX, minZ, maxX, maxZ));
    this.root.add(assets.campus.scene, ...placed, this.props.root, this.grass.mesh);
    freeze(assets.campus.scene);
    placed.forEach(freeze);
    this.lights = new LightPool(this.props.lampPositions);
    this.root.add(this.lights.root);
    this.interiors = new Interiors(assets.data.interiors);
    this.culler = new PlacedModelCuller(placed);
    this.sources = [assets.campus.scene, assets.props.scene, ...placed];
  }

  update(dt: number, focus: Vector3, eye: Vector3, night: number): void {
    this.props.update(eye);
    this.grass.update(focus);
    this.culler.update(eye);
    this.lights.update(dt, focus, night, this.interiors.lights);
    this.materials.setNight(night);
  }

  dispose(): void {
    this.props.dispose();
    this.grass.dispose();
    this.lights.dispose();
    this.materials.dispose();
    this.collision.dispose();
    this.sources.forEach(disposeTree);
    this.root.removeFromParent();
  }
}

/** Static nodes keep their matrices, which saves recomputing thousands of them every frame. */
function freeze(root: Object3D): void {
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    o.matrixAutoUpdate = false;
  });
}

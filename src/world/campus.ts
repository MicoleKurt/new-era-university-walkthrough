import { type Camera, type Color, Group, type Mesh, type Object3D, RepeatWrapping, SRGBColorSpace, type Texture, type Vector3, type WebGLRenderer } from 'three';
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { AssetError, parseCampusData } from '../core/campus-data';
import { CharacterAsset } from '../actors/character';
import type { FineFace } from '../actors/close-faces';
import { FineHair } from '../actors/fine-hair';
import { imageTexture } from '../core/images';
import type { DownloadProgress } from '../core/download';
import { Files } from '../core/files';
import { type Step, step } from '../core/later';
import { dropLargest, dropsCopies, freeCopies, freePicture, halvePictures, picturesOf, smallMemory, smallScreen } from '../core/memory';
import { HalfPictures } from '../core/pictures';
import { slices } from '../core/slices';
import { Squeezer } from '../core/squeeze';
import type { CampusData, CharacterId, PlacedModel, TimeOfDay } from '../types';
import { BakedLight, lightFiles } from './baked-light';
import { CollisionWorld } from './collision';
import type { ShadowBox } from './environment';
import { Flags } from './flags';
import { markHanging } from './hanging';
import { Fittings, type FittingPlaces, loadFittings } from './fittings';
import { Grill } from './grill';
import { Grass, LawnMap } from './grass';
import { Interiors, PlacedModelCuller } from './interiors';
import { disposeLampLight, loadLampLight } from './lamp-light';
import { LedWall } from './led-wall';
import { disposeWear, loadWear } from './ground-wear';
import { LightPool } from './lights';
import { disposeRooms, loadRooms, useRooms } from './room-light';
import { Litter } from './litter';
import { MaterialLibrary } from './materials';
import { Parts } from './parts';
import { FINEST, Props } from './props';
import { disposeTree, isMesh, isStandard, materialsOf } from './scene-utils';
import { markWindows } from './windows';
import { takeStains } from './wall-wear';
import { roomSpots, SoftShade } from './soft-shade';
import { fillSky, readSkies, SKY_INFO, skyFiles, type SkySet, TIMES } from './sky';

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
  /** Rooms far from the campus that come later, and the groups in one that read a light map. */
  rooms: PlacedModel[];
  /** What of the city shows above the trees. The rest of it, in `data.later`, uses the same materials. */
  tall: CampusData['later'];
  /** What people bump into in those rooms. */
  walls: Object3D[];
  roomMaps: (room: PlacedModel) => string[];
  /** Loads one of `data.later` or `rooms`, light maps included. */
  loadPart: (part: CampusData['later'][number]) => Promise<GLTF>;
  /** Least x and z and largest x and z of one of `data.later`, where they are known. */
  boxOf: (model: string) => [number, number, number, number] | null;
  /** The first of `data.crowd`, for the students near the start. */
  people: CharacterAsset[];
  /** Loads one of the others. */
  loadPeople: (file: string) => Promise<CharacterAsset>;
  /** Null when the sky of this time is here already. */
  loadSky: (time: TimeOfDay) => Promise<void> | null;
  /** Steps that bring in what the first download left out, apart from whole parts of the campus. */
  /** The finer pictures of a face, or null if this build has none. */
  fineFace: (look: string) => Promise<FineFace | null>;
  refine: (ranks: Refinements, use: { materials: (surfaces: Object3D) => void; close: (props: Object3D) => Promise<unknown> | void; hair: (hair: FineHair) => Promise<unknown> | void }, pause: () => Promise<unknown>) => Step[];
  /** Packs what still lies point by point in graphics memory, but for the traced light, whose fine steps would not survive it. */
  settle: (root: Object3D) => Promise<unknown>;
  /** Nothing more is coming. Ends the helpers that unpack pictures, each of which holds tens of megabytes. */
  finish: () => void;
}

/** When each kind of refinement comes, see Step.rank. */
export interface Refinements {
  /** Pictures of the ground and the walls beside the start, and of the others. */
  nearPictures: number;
  pictures: number;
  materials: number;
  light: number;
  close: number;
  hair: number;
  /** What is kept in a packed form. */
  squeeze: number;
  skies: number;
}

const SURFACES = 'models/surfaces.glb';
const MORE_SURFACES = 'models/surfaces.rest.glb';
const CLOSE_PROPS = 'models/props.close.glb';
const HAIR = 'models/hair.glb';
/** So many files of `data.crowd` come before the first picture. */
const FIRST_PEOPLE = 2;
/** The same with smaller pictures, for phones. */
const smallOf = (file: string): string => file.replace(/\.(glb|webp)$/, '.small.$1');
const tallOf = (city: string): string => city.replace('.glb', '.tall.glb');
const wallsOf = (room: string): string => room.replace('.glb', '.walls.glb');
const halfOf = (map: string): string => map.replace('.webp', '.half.webp');

/** Downloads what the first view needs. The data file comes first, because it lists the extra models. */
export async function loadCampusAssets(
  base: string,
  renderer: WebGLRenderer,
  time: TimeOfDay,
  onProgress: (p: DownloadProgress, stage: 'download' | 'prepare') => void,
): Promise<CampusAssets> {
  const files = new Files(base);
  const [jsonBuffer] = await files.load(['data/campus.json']);
  let raw: unknown;
  try {
    raw = JSON.parse(new TextDecoder().decode(jsonBuffer));
  } catch {
    throw new AssetError('campus.json', 'campus.json is not valid JSON.');
  }
  const data = parseCampusData(raw);
  const rooms = data.models.filter((m) => files.info(m.url)?.later);
  const placed = data.models.filter((m) => !rooms.includes(m));
  const modelUrls = [...new Set(placed.map((m) => m.url))];
  // Without light maps the models carry their own textures, as in the test campus.
  const shared = data.light ? [SURFACES] : [];
  const walls = [...new Set(rooms.map((m) => m.url))].filter((url) => files.has(wallsOf(url)));
  /** The visitor sees people from a few steps away, never right in front of the lens, and on a small screen. */
  const sized = (model: string): string => (smallScreen() && files.has(smallOf(model)) ? smallOf(model) : model);
  const peopleFirst = data.crowd.slice(0, FIRST_PEOPLE).map(sized);
  const models = ['models/campus.glb', 'models/props.glb', sized('models/student_f.glb'), sized('models/student_m.glb'), ...modelUrls, ...shared, ...walls.map(wallsOf), ...peopleFirst];
  // Ordinary files come all at once, which keeps things simple while developing.
  const times = files.packed ? [time] : TIMES;
  const lateMaps = rooms.flatMap((m) => files.info(m.url)?.maps ?? []);
  const maps = lightFiles(data, lateMaps);
  /** Phones have little graphics memory, and their screens hide the difference. */
  const forPhone = (picture: string): string => (smallMemory() && files.has(smallOf(picture)) ? smallOf(picture) : picture);
  const half = (map: string, first: boolean): string => (forPhone(map) !== map ? forPhone(map) : (first || smallMemory()) && files.has(halfOf(map)) ? halfOf(map) : map);
  const smallSkies = forPhone(skyFiles(time)[0]) !== skyFiles(time)[0];
  const names = [...models, SKY_INFO, ...times.flatMap(skyFiles).map(forPhone), ...maps.map((map) => half(map, true))];
  const loader = new GLTFLoader();
  // Shapes are unpacked beside the page, not in it.
  if (typeof Worker !== 'undefined') MeshoptDecoder.useWorkers(smallMemory() ? 1 : 2);
  loader.setMeshoptDecoder(MeshoptDecoder);
  const pictures = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer);
  if (smallMemory()) pictures.setWorkerLimit(2);
  loader.setKTX2Loader(pictures);
  const squeezer = new Squeezer(renderer);
  const packing: Promise<unknown>[] = [];
  const squeeze = (pictures: Iterable<Texture>): Promise<unknown> => {
    const done = squeezer.squeeze(pictures, () => slices.next()).catch(() => undefined);
    packing.push(done);
    return done;
  };
  const halves = new Map<string, HalfPictures>();
  const topsOf = (name: string): string[] => files.tops(name).flatMap((t) => (t.large && smallScreen() ? [] : [t.name]));
  const parse = (buffer: ArrayBuffer, name: string): Promise<GLTF> =>
    parseGlb(loader, buffer, name, (gltf) => {
      if (topsOf(name).length > 0) halves.set(name, new HalfPictures(gltf));
    });
  const asPeople = async (gltf: GLTF, name: string): Promise<CharacterAsset> => {
    if (smallScreen() && !name.endsWith('.small.glb')) await halvePictures(gltf.scene, 1024);
    if (dropsCopies()) picturesOf(gltf.scene).forEach(freePicture);
    return new CharacterAsset(gltf, name);
  };
  // Models are unpacked while others are still on their way, and the packed ones are dropped at once.
  const small = new Map<string, ArrayBuffer>();
  const parsed = (
    await files.load(
      names,
      (p) => onProgress(p, p.fraction < 1 ? 'download' : 'prepare'),
      async (buffer, i): Promise<GLTF | null> => {
        if (i < models.length) return parse(buffer, names[i]);
        small.set(names[i], buffer);
        return null;
      },
    )
  ).slice(0, models.length) as GLTF[];
  const file = (name: string): ArrayBuffer => small.get(name) as ArrayBuffer;
  const skies = await readSkies(times, (name) => file(forPhone(name)), smallSkies);
  if (dropsCopies()) for (const { scene } of [parsed[2], parsed[3]]) picturesOf(scene).forEach(freePicture);
  const light = new BakedLight(data.light, data.interiors);
  const later = new Set([...data.later.flatMap((part) => part.maps), ...lateMaps]);
  await light.add(Object.keys(data.light?.maps ?? {}).filter((group) => !later.has(group)), (map) => file(half(map, true)));
  small.clear();
  const [campus, props, female, male, ...extra] = parsed;
  const surfaces = shared.length > 0 ? extra[modelUrls.length].scene : null;
  const skyLoads = new Map<TimeOfDay, Promise<void>>();
  const loadSky = (wanted: TimeOfDay): Promise<void> | null => {
    if (!skies[wanted].blank) return null;
    const list = skyFiles(wanted);
    const known = skyLoads.get(wanted) ?? files.load(list.map(forPhone)).then((buffers) => fillSky(skies, wanted, (name) => buffers[list.indexOf(name)], smallSkies));
    skyLoads.set(wanted, known);
    known.catch(() => skyLoads.delete(wanted)); // It may work the next time.
    void known.then(() => squeeze([skies[wanted].picture])).catch(() => undefined);
    return known;
  };
  return {
    base,
    data,
    campus,
    props,
    surfaces,
    skies,
    light,
    rooms,
    tall: data.later.filter((part) => files.has(tallOf(part.model))).map((part) => ({ ...part, model: tallOf(part.model) })),
    walls: rooms.flatMap((m) => {
      const at = walls.indexOf(m.url);
      return at < 0 ? [] : [putInPlace(extra[modelUrls.length + shared.length + at].scene.clone(), m)];
    }),
    roomMaps: (room) => files.info(room.url)?.maps ?? [],
    placed: placed.map((m) => {
      const gltf = extra[modelUrls.indexOf(m.url)];
      // A model placed more than once shares geometry, but needs its own node.
      return { ...gltf, scene: putInPlace(gltf.scene.parent ? gltf.scene.clone() : gltf.scene, m) };
    }),
    characters: { student_f: new CharacterAsset(female, 'student_f.glb'), student_m: new CharacterAsset(male, 'student_m.glb') },
    loadPart: async ({ model, maps: groups }) => {
      const needed = light.mapFiles(groups);
      const [buffer, ...rest] = await files.load([model, ...needed.map((map) => half(map, false))]);
      await light.add(groups, (map) => rest[needed.indexOf(map)]);
      return parse(buffer, model);
    },
    fineFace: async (look) => {
      const names = ['head', 'nor', 'rough'].map((kind) => `faces/${look}_${kind}.webp`).map((name) => (smallScreen() && files.has(smallOf(name)) ? smallOf(name) : name));
      if (files.packed ? !files.has(names[0]) : data.crowd.length === 0) return null;
      const buffers = await files.load(names);
      const [map, normalMap, roughnessMap] = await Promise.all(buffers.map((buffer, i) => imageTexture(buffer, names[i], { wrap: true })));
      for (const t of [map, normalMap, roughnessMap]) t.wrapT = RepeatWrapping;
      map.colorSpace = SRGBColorSpace;
      map.anisotropy = 4;
      if (smallMemory()) for (const t of [map, normalMap, roughnessMap]) freePicture(t);
      return { map, normalMap, roughnessMap };
    },
    boxOf: (model) => files.info(model)?.box ?? null,
    loadSky,
    refine: (ranks, use, pause) => {
      const steps: Step[] = [];
      const add = <T>(rank: number, what: string, load: () => Promise<T>, put: (loaded: T) => Promise<unknown> | void): void => {
        steps.push(step<T>({ rank: () => rank, load, use: put, failed: (error) => console.warn(`${what} did not load, so the campus stays plainer there.`, error) }));
      };
      const parts = [...models, ...data.later.flatMap((part) => [tallOf(part.model), part.model]), data.traffic?.model ?? '', MORE_SURFACES];
      for (const model of parts) {
        topsOf(model).forEach((name, i) => {
          const rank = model === SURFACES && i === 0 ? ranks.nearPictures : ranks.pictures;
          add(rank, name, () => files.load([name]), async ([buffer]) => halves.get(model)?.sharpen(buffer, pictures, pause));
        });
      }
      if (files.has(MORE_SURFACES)) add(ranks.materials, MORE_SURFACES, async () => parse((await files.load([MORE_SURFACES]))[0], MORE_SURFACES), ({ scene }) => use.materials(scene));
      if (files.packed ? files.has(HAIR) : data.crowd.length > 0) add(ranks.hair, HAIR, async () => new FineHair(await parse((await files.load([HAIR]))[0], HAIR)), use.hair);
      if (files.has(CLOSE_PROPS)) add(ranks.close, CLOSE_PROPS, async () => parse((await files.load([CLOSE_PROPS]))[0], CLOSE_PROPS), ({ scene }) => use.close(scene));
      for (const map of maps) if (half(map, true) !== half(map, false)) add(ranks.light, map, () => files.load([map]), async ([buffer]) => light.refine(map, buffer, pause));
      // What came before the first picture was needed in a hurry.
      const first = [parsed[2], parsed[3], ...extra.slice(extra.length - peopleFirst.length)].flatMap(({ scene }) => [...picturesOf(scene)]);
      add(ranks.squeeze, 'The packed form of the first pictures', async () => undefined, () => void squeeze([...first, ...times.map((t) => skies[t].picture)])); // The buildings do not wait for it.
      // Phones fetch them when they are wanted. Each takes as much graphics memory as the floors of a house.
      if (!smallMemory()) for (const t of TIMES) if (skies[t].blank) add(ranks.skies, t, async () => loadSky(t), () => undefined);
      return steps;
    },
    settle: async (root) => {
      await Promise.all(packing);
      const traced = new Set<Texture>();
      root.traverse((o) => isMesh(o) && materialsOf(o).forEach((m) => isStandard(m) && m.lightMap && traced.add(m.lightMap)));
      return squeeze([...picturesOf(root)].filter((t) => !traced.has(t)));
    },
    finish: () => {
      MeshoptDecoder.useWorkers(0);
      pictures.dispose();
      halves.clear();
      void files.tidy();
    },
    people: await Promise.all(extra.slice(extra.length - peopleFirst.length).map((gltf, i) => asPeople(gltf, peopleFirst[i]))),
    loadPeople: async (model) => {
      const name = sized(model);
      const [buffer] = await files.load([name]);
      const gltf = await parse(buffer, name);
      const asset = await asPeople(gltf, name);
      const packed = squeeze(picturesOf(gltf.scene));
      if (smallMemory()) await packed; // Elsewhere people need not wait for it.
      return asset;
    },
  };
}

function putInPlace(scene: Object3D, { position, yaw, scale }: PlacedModel): Group {
  const root = new Group();
  root.add(scene);
  root.position.set(...position);
  root.rotation.y = yaw;
  if (scale) root.scale.set(...scale);
  return root;
}

async function parseGlb(loader: GLTFLoader, buffer: ArrayBuffer, file: string, before: (gltf: GLTF) => void): Promise<GLTF> {
  const name = file.split('/').pop() ?? file;
  if (buffer.byteLength < 12 || new DataView(buffer).getUint32(0, true) !== GLB_MAGIC) {
    throw new AssetError(name, `The file ${name} is not a 3D model. The site may be missing its assets.`);
  }
  try {
    const gltf = await loader.parseAsync(buffer, '');
    before(gltf);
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

/** Hands something over to the graphics card before it is seen, along with pictures that its materials do not name. See render/warm.ts. */
type Warm = (part: Object3D, pictures?: Texture[]) => Promise<unknown>;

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
  readonly litter: Litter;
  private readonly flags: Flags;
  readonly parts = new Parts();
  private readonly rooms = new Map<PlacedModel, Promise<void>>();
  private readonly grill: Grill;
  private readonly led: LedWall | null;
  private readonly shade: SoftShade;
  private readonly sources: Object3D[];
  private fittings: Fittings | null = null;
  /** Told where air conditioners and doors are, for their sound. */
  onFittings: ((places: FittingPlaces) => void) | null = null;
  private disposed = false;

  constructor(
    private readonly assets: CampusAssets,
    private readonly anisotropy: number,
  ) {
    const { data, light } = assets;
    const placed = assets.placed.map((g) => g.scene as Object3D);
    this.root.name = 'campus';
    this.collision = CollisionWorld.extractFrom([assets.campus.scene, ...placed, ...assets.walls]);
    this.led = LedWall.from(assets.campus.scene, smallMemory());
    if (this.led) this.outside.add(this.led.mesh);
    if (assets.surfaces) this.materials.share(assets.surfaces);
    this.materials.dress(assets.campus.scene);
    const marks = this.materials.marks(takeStains(assets.campus.scene));
    markWindows(assets.campus.scene);
    markHanging(assets.campus.scene);
    eachMesh(assets.campus.scene, (mesh) => light.light(mesh));
    this.materials.prepare(assets.campus.scene, anisotropy);
    this.materials.prepare(assets.props.scene, anisotropy);
    eachMesh(assets.props.scene, (mesh) => light.stand(mesh));
    for (const scene of placed) {
      eachMesh(scene, (mesh) => light.light(mesh)); // A room with traced light, such as University Hall.
      this.materials.prepare(scene, anisotropy, true);
    }
    this.flags = new Flags(assets.props.scene, data.instances);
    this.props = new Props(assets.props.scene, data.instances, this.materials);
    const [minX, minZ, maxX, maxZ] = data.map.bounds;
    this.grass = new Grass(new LawnMap(assets.campus.scene, minX, minZ, maxX, maxZ));
    for (const mesh of this.grass.meshes) light.stand(mesh);
    // No tree drops its leaves on the floor of a room.
    const inRoom = (x: number, y: number, z: number): boolean => data.interiors.some(({ min, max }) => x > min[0] && x < max[0] && y > min[1] && y < max[1] && z > min[2] && z < max[2]);
    this.litter = new Litter({ ground: (x, y, z, drop) => (inRoom(x, y, z) ? null : this.collision.ground(x, y, z, drop)) });
    light.stand(this.litter.mesh);
    const fixed = this.parts.add(assets.campus.scene, data.detail);
    this.grill = new Grill(assets.props.scene);
    if (marks) this.outside.add(marks);
    this.outside.add(fixed, this.props.root, ...this.grass.meshes, this.litter.mesh, this.grill.root, this.flags.root);
    this.root.add(this.outside, ...placed);
    [fixed, this.props.root, ...placed].forEach(freeze);
    this.lights = new LightPool(this.props.lampPositions, data.lamps);
    this.root.add(this.lights.root);
    this.interiors = new Interiors(data.interiors);
    const laid = (assets.props.scene.getObjectByName('laid')?.userData as { instances?: CampusData['instances'] } | undefined)?.instances ?? {};
    this.shade = new SoftShade(roomSpots(data.interiors, { ...data.instances, ...laid }, data.events.flatMap((e) => e.people)));
    this.root.add(this.shade.mesh);
    this.culler = new PlacedModelCuller(placed);
    this.sources = [fixed, ...(marks ? [marks] : []), assets.props.scene, ...placed, ...(assets.surfaces ? [assets.surfaces] : [])];
    assets.campus.scene.clear(); // The batches have copies of all its shapes.
    if (dropsCopies()) freeCopies(this.root);
  }

  /** How far the light of every lamp gets, for the night. */
  lampLight(rank: () => number): Step {
    return step({
      rank,
      load: () => loadLampLight(`${this.assets.base}light/lamps.bin`),
      use: (field) => {
        if (field && !this.disposed) this.lights.setField(field);
      },
      failed: () => undefined, // It has told so itself.
    });
  }

  /** The light in the air of the rooms, for people and furniture there. */
  roomLight(rank: () => number): Step {
    return step({
      rank,
      load: () => loadRooms(`${this.assets.base}light/rooms.bin`),
      use: (rooms) => {
        if (rooms && !this.disposed) useRooms(rooms);
      },
      failed: () => undefined, // It has told so itself.
    });
  }

  /** Lanes, dust at the kerbs and what falls from the trees. */
  wear(rank: () => number): Step {
    return step({
      rank,
      load: async () => (this.assets.data.light ? loadWear(`${this.assets.base}light/wear.webp`, this.assets.data.light.bounds) : null),
      use: (map) => {
        if (!this.disposed) this.litter.strew(map);
      },
      failed: () => undefined, // It has told so itself.
    });
  }

  /** Handles, louvres and switches for whoever stands right in front of them. */
  smallThings(rank: () => number, warm: Warm): Step {
    return step<FittingPlaces | null>({
      rank,
      load: () => loadFittings(`${this.assets.base}data/fittings.json`),
      use: async (places) => {
        if (!places || this.disposed) return;
        this.onFittings?.(places);
        const fittings = new Fittings(places);
        this.materials.dress(fittings.root);
        eachMesh(fittings.root, (mesh) => this.assets.light.light(mesh));
        this.materials.prepare(fittings.root, this.anisotropy);
        fittings.settle();
        await warm(fittings.root);
        if (this.disposed) return fittings.dispose();
        this.outside.add(fittings.root);
        this.fittings = fittings;
      },
      failed: (error) => console.warn('The small fittings did not load, so doors stay plainer.', error),
    });
  }

  /** One of the other parts of the campus, for when the visitor can already walk. `compile` makes its shaders. */
  part(part: CampusData['later'][number], rank: () => number, warm: Warm): Step {
    return step<GLTF>({
      rank,
      load: () => this.assets.loadPart(part),
      use: async ({ scene }) => {
        if (this.disposed) return disposeTree(scene);
        if (this.assets.tall.includes(part)) this.materials.lend(scene);
        this.materials.dress(scene);
        this.flags.take(scene, (mesh) => this.assets.light.stand(mesh));
        const marks = this.materials.marks(takeStains(scene));
        markWindows(scene);
        markHanging(scene);
        for (const mesh of meshesOf(scene)) {
          await slices.rest();
          this.assets.light.light(mesh);
        }
        this.materials.prepare(scene, this.anisotropy);
        const fixed = await slices.run(this.parts.build(scene, this.assets.data.detail));
        fixed.name = part.model;
        if (dropsCopies()) freeCopies(fixed);
        // Without this the picture would freeze while the graphics card takes it all in.
        await warm(fixed, this.assets.light.pictures(part.maps));
        if (this.disposed) return disposeTree(fixed);
        if (marks) fixed.add(marks);
        this.outside.add(fixed);
        freeze(fixed);
        this.sources.push(fixed);
      },
      failed: (error) => console.warn(`${part.model} did not load, so this part of the campus stays empty.`, error),
    });
  }

  /** Brings in the rooms that stand apart, unless they are here or coming. Null when none is missing. */
  loadRooms(warm: Warm): Promise<unknown> | null {
    const missing = this.assets.rooms.filter((room) => !this.placed.has(room));
    if (missing.length === 0) return null;
    return Promise.all(
      missing.map((room) => {
        const coming =
          this.rooms.get(room) ??
          this.addRoom(room, warm).catch((error: unknown) => {
            this.rooms.delete(room);
            console.warn(`${room.url} did not load, so this room stays empty.`, error);
          });
        this.rooms.set(room, coming);
        return coming;
      }),
    );
  }
  private readonly placed = new Set<PlacedModel>();

  private async addRoom(room: PlacedModel, warm: Warm): Promise<void> {
    const maps = this.assets.roomMaps(room);
    const gltf = await this.assets.loadPart({ model: room.url, maps });
    if (this.disposed) return disposeTree(gltf.scene);
    const root = putInPlace(gltf.scene, room);
    eachMesh(root, (mesh) => this.assets.light.light(mesh));
    this.materials.prepare(root, this.anisotropy, true);
    freeze(root);
    if (dropsCopies()) freeCopies(root);
    await warm(root, this.assets.light.pictures(maps));
    if (this.disposed) return disposeTree(root);
    this.root.add(root);
    this.culler.add(root);
    this.sources.push(root);
    this.placed.add(room);
  }

  /** Takes in what CampusAssets.refine() brings. */
  readonly arrivals = (warm: Warm) => ({
    materials: (surfaces: Object3D): void => {
      this.materials.share(surfaces);
      this.sources.push(surfaces);
    },
    close: async (props: Object3D): Promise<void> => {
      this.materials.borrow(props, this.assets.props.scene);
      const { meshes, show } = this.props.addClose(props);
      this.sources.push(props);
      for (const mesh of meshes) {
        if (dropsCopies()) freeCopies(mesh);
        if (this.props.detail >= FINEST) await warm(mesh); // Weak devices do not draw them.
      }
      show();
    },
  });

  /** `feet`: where the visitor stands, if he is seen. */
  update(dt: number, focus: Vector3, camera: Camera, shadows: ShadowBox, night: number, sky: Color, feet: Vector3 | null = null): void {
    const eye = camera.position;
    this.outside.visible = eye.y > UNDERGROUND;
    if (this.outside.visible) {
      this.props.update(camera, shadows);
      this.parts.update(camera, shadows.reach);
      if (this.fittings) {
        this.fittings.detail = this.props.detail;
        this.fittings.update(eye);
      }
      this.grass.update(focus);
      this.led?.update(dt, night);
      this.litter.update(focus);
      this.flags.update(dt, camera);
    }
    this.culler.update(eye);
    this.shade.update(this.interiors.current !== null, feet);
    this.lights.update(dt, focus, night, this.interiors.lights);
    this.grill.update(dt, camera, night, sky);
    this.materials.setNight(night);
    this.materials.setOutside(this.interiors.current === null);
  }

  dispose(): void {
    this.disposed = true;
    this.props.dispose();
    this.grass.dispose();
    this.litter.dispose();
    this.flags.dispose();
    this.grill.dispose();
    this.shade.dispose();
    this.led?.dispose();
    this.fittings?.dispose();
    this.lights.dispose();
    disposeLampLight();
    disposeRooms();
    disposeWear();
    this.materials.dispose();
    this.assets.light.dispose();
    this.collision.dispose();
    this.sources.forEach(disposeTree);
    this.root.removeFromParent();
  }
}

function meshesOf(root: Object3D): Mesh[] {
  const meshes: Mesh[] = [];
  root.traverse((o) => {
    if (isMesh(o)) meshes.push(o);
  });
  return meshes;
}
const eachMesh = (root: Object3D, run: (mesh: Mesh) => void): void => meshesOf(root).forEach(run);

/** Static nodes keep their matrices, which saves going through thousands of them every frame. `root` has to be in its place already. */
function freeze(root: Object3D): void {
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    o.matrixAutoUpdate = false;
  });
  root.updateMatrixWorld = () => undefined;
}

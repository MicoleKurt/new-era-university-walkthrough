import { Box3, BufferGeometry, type Camera, DynamicDrawUsage, Float32BufferAttribute, Frustum, Group, InstancedBufferAttribute, InstancedMesh, type Material, Matrix4, Mesh, MeshBasicMaterial, type Object3D, Quaternion, type Side, Vector3 } from 'three';
import type { CampusData } from '../types';
import type { ShadowBox } from './environment';
import { isFoliage } from './foliage';
import { thinFoliage } from './foliage-lod';
import { learnPacking } from './wind';
import type { MaterialLibrary } from './materials';
import { depthFor, SHADOW_ONLY } from './shadow-reach';
import { isMesh, matchesName, materialsOf } from './scene-utils';

/** A thing disappears at this many times its own size, where it is about five pixels tall. */
const SIGHT = 150;
/** Beyond this distance trees use fewer, larger leaf cards, and vehicles a simpler body. */
const LOD_RANGE = 48;
/** The shadow of a cup, a cap or a chair shows from this many times its size, where a few texels of the shadow map are left of it. */
const SHADOW_SIGHT = 30;
/** In metres, from corner to corner. */
const SMALL = 1.5;
/** Things in rooms are out of sight from here, like the other small parts of those rooms. */
const ROOM_SIGHT = 45;
const LOD_KEEP = 0.4;
const LOD_MIN_TRIANGLES = 100;
/** Palms stand alone against the sky, where a change of shape shows. Any farther away their thin leaflets would dissolve. */
const PALM_RANGE = 62;
/** Parts whose names start like this are the simpler version of the same thing. */
const FAR = /^far_/;
/** And these the finest one: a car has it up to 26 metres, a motorcycle up to 15, a cup up to 7. */
const CLOSE = /^close_/;
/** From this detail on. */
export const FINEST = 0.5;
const closeRange = (size: number): number => Math.min(size * 26, 8 + size * 3.5);
/** The copies are sorted out again when the camera has moved or turned this much. The margins below make up for it. */
const MOVED = 0.8;
const TURNED = 0.999;
const HIDDEN = 0;
const FAR_ROLE = 1;
const NEAR_ROLE = 2;
const CLOSE_ROLE = 3;
/** So many triangles take a graphics card about as long as one draw call takes the processor. */
const CALL_WORTH = 1500;
const UP = new Vector3(0, 1, 0);

/** One mesh of a thing, for the copies in one of its roles. */
interface Layer {
  mesh: InstancedMesh;
  /** Matrices of all copies, 16 numbers each. */
  all: Float32Array;
  /** How much brighter each copy is, three numbers each, for things in rooms with lamps. */
  bright: Float32Array | null;
}

/** What the empty node "laid" of props.glb brings along, see blender/graft.mjs. */
interface Extra {
  instances: CampusData['instances'];
  /** Vehicles whose wheels stood in a kerb: x, z, and how far they move along x, up and along z. */
  /** x and z of a vehicle, how far it moves along x, up and along z, and the slope it stands on then, if that changes. */
  settled: [number, number, number, number, number, number?, number?][];
}

type Row = CampusData['instances'][string][number];
/** Things in a room know only the light of the ground map. The eighth number of a row, if there is one, makes up for the lamps. */
const brightness = (row: Row): number => (row as readonly number[])[7] ?? 1;

/** Which of several versions stands here: always the same one for the same place. */
export function mixed([x, , z]: Row, versions: number): number {
  const noise = Math.sin(x * 12.9898 + z * 78.233) * 43758.5453;
  return Math.floor((noise - Math.floor(noise)) * versions);
}

function settle(row: Row, moves: Extra['settled']): Row {
  const move = moves.find(([x, z]) => Math.abs(x - row[0]) < 0.02 && Math.abs(z - row[2]) < 0.02);
  if (!move) return row;
  const [x, y, z, yaw, size, slopeX, slopeZ, ...rest] = row as readonly number[];
  return [x + move[2], y + move[3], z + move[4], yaw, size, move[5] ?? slopeX ?? 0, move[6] ?? slopeZ ?? 0, ...rest] as unknown as Row;
}

interface Kind {
  /** Makes the parts of the finest version, which can come later. */
  refine: (parts: Mesh[], toNode: Matrix4) => Layer[];
  /** Centre and radius of every copy. */
  spheres: Float32Array;
  /** Which version each copy gets now. */
  roles: Uint8Array;
  range: number;
  shadowRange: number;
  closeRange: number;
  lodRange: number;
  close: Layer[];
  near: Layer[];
  far: Layer[];
  shadow: Layer[];
}

/**
 * Places prop nodes with GPU instancing: one draw call for all copies of a part that are near, one for those far away and
 * one for shadows. Vehicles and tableware have a finer version for the nearest few. Which copy goes where is decided for each of them, and again whenever the camera moves on.
 */
export class Props {
  readonly root = new Group();
  /** World positions of every LAMP_* part, where real lights can be placed. */
  readonly lampPositions: Vector3[] = [];
  private readonly kinds: Kind[] = [];
  private readonly byName = new Map<string, Kind>();
  /** Shapes made here, which nobody else frees. */
  private readonly thinned: BufferGeometry[] = [];
  private readonly darks = new Map<Side, Material>();
  private readonly frustum = new Frustum();
  private readonly projection = new Matrix4();
  private readonly eye = new Vector3(Infinity);
  private readonly sun = new Vector3(Infinity);
  private readonly sunUp = new Vector3();
  private readonly look = new Vector3();
  private readonly lastLook = new Vector3();
  private zoom = 0;
  private lastDetail = 0;

  constructor(source: Object3D, instances: CampusData['instances'], library: MaterialLibrary) {
    this.root.name = 'props';
    source.updateMatrixWorld(true);
    // Food and drinks bring their places along, because they belong to the tables of one building.
    const { instances: laid = {}, settled = [] } = (source.getObjectByName('laid')?.userData ?? {}) as Partial<Extra>;
    const all = Object.entries(instances).map(([name, list]) => [name, list.map((row) => settle(row, settled))] as const);
    for (const [name, list] of [...all, ...Object.entries(laid)]) {
      const node = source.getObjectByName(name);
      if (!node) {
        console.warn(`props.glb has no node "${name}", so ${list.length} placed items are skipped.`);
        continue;
      }
      // A hedge has more than one metre to repeat: "hedge_green~1" and so on, mixed along each row by where the metre stands.
      const pieces = [node];
      for (let other: Object3D | undefined; (other = source.getObjectByName(`${name}~${pieces.length}`)); ) pieces.push(other);
      pieces.forEach((piece, k) => {
        const own = pieces.length === 1 ? list : list.filter((row) => mixed(row, pieces.length) === k);
        if (own.length === 0 && k > 0) return;
        const kind = this.place(piece, own, library);
        this.kinds.push(kind);
        this.byName.set(k === 0 ? name : `${name}~${k}`, kind);
      });
    }
  }

  /** Brings in the finest versions from a file that holds nothing else, under the same names. Returns what is new, which is drawn from `show` on. */
  addClose(source: Object3D): { meshes: InstancedMesh[]; show: () => void } {
    source.updateMatrixWorld(true);
    const added: { kind: Kind; layers: Layer[] }[] = [];
    for (const [name, kind] of this.byName) {
      const node = source.getObjectByName(name);
      const parts: Mesh[] = [];
      node?.traverse((o) => {
        if (isMesh(o)) parts.push(o);
      });
      if (node && parts.length > 0) added.push({ kind, layers: kind.refine(parts, new Matrix4().copy(node.matrixWorld).invert()) });
    }
    return {
      meshes: added.flatMap(({ layers }) => layers.map(({ mesh }) => mesh)),
      show: () => {
        for (const { kind, layers } of added) kind.close.push(...layers);
        this.eye.set(Infinity, Infinity, Infinity); // Sorts everything again.
      },
    };
  }

  /** 1 is full detail. Smaller values bring the switch distances closer. */
  detail = 1;

  update(camera: Camera, box: ShadowBox): void {
    camera.updateMatrixWorld();
    camera.getWorldDirection(this.look);
    const { elements } = camera.projectionMatrix;
    const eye = this.look.dot(this.lastLook) > TURNED ? this.eye : null;
    const same = eye && eye.distanceTo(camera.position) < MOVED && this.sun.distanceTo(box.center) < MOVED * 2 && this.sunUp.distanceTo(box.up) < 1e-3;
    if (same && this.zoom === elements[0] && this.lastDetail === this.detail) return;
    this.eye.copy(camera.position);
    this.sun.copy(box.center);
    this.sunUp.copy(box.up);
    this.lastLook.copy(this.look);
    this.zoom = elements[0];
    this.lastDetail = this.detail;
    this.frustum.setFromProjectionMatrix(this.projection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    for (const kind of this.kinds) this.sort(kind, box);
  }

  dispose(): void {
    for (const { close, near, far, shadow } of this.kinds) for (const { mesh } of [...close, ...near, ...far, ...shadow]) mesh.dispose();
    for (const g of this.thinned) g.dispose();
    for (const m of this.darks.values()) m.dispose();
    this.root.removeFromParent();
  }

  private sort(kind: Kind, box: ShadowBox): void {
    const { spheres, close, near, far, shadow } = kind;
    const { x: ex, y: ey, z: ez } = this.eye;
    const { planes } = this.frustum;
    const limit = Math.min(this.detail < 0.5 ? 110 : Infinity, kind.range * (0.4 + 0.6 * this.detail));
    const lod = far.length > 0 ? kind.lodRange * this.detail : Infinity;
    // Weak devices leave out the finest version, which only shows from right beside a thing.
    const fine = close.length > 0 && this.detail >= FINEST ? kind.closeRange * this.detail : -Infinity;
    const reach = box.range + MOVED * 3;
    kind.roles.fill(HIDDEN);
    let c = 0;
    let n = 0;
    let f = 0;
    let s = 0;
    for (let i = 0; i < spheres.length; i += 4) {
      const x = spheres[i];
      const y = spheres[i + 1];
      const z = spheres[i + 2];
      const r = spheres[i + 3];
      const distance = Math.sqrt((x - ex) ** 2 + (y - ey) ** 2 + (z - ez) ** 2) - r;
      if (distance > limit) continue;
      const at = (i / 4) * 16;
      const margin = r + 2 + 0.05 * Math.max(distance, 0);
      if (shadow.length > 0 && distance < kind.shadowRange) {
        const dx = x - box.center.x;
        const dy = y - box.center.y;
        const dz = z - box.center.z;
        const across = Math.abs(dx * box.right.x + dy * box.right.y + dz * box.right.z);
        const along = Math.abs(dx * box.up.x + dy * box.up.y + dz * box.up.z);
        if (across < reach + r && along < reach + r && (box.reach?.touches(x, y, z, margin) ?? true)) copy(shadow, at, s++);
      }
      if (planes.some(({ normal, constant }) => normal.x * x + normal.y * y + normal.z * z + constant < -margin)) continue;
      kind.roles[i / 4] = distance > lod ? FAR_ROLE : distance < fine ? CLOSE_ROLE : NEAR_ROLE;
      if (distance > lod) f++;
      else if (distance < fine) c++;
      else n++;
    }
    // A version that only a few copies need is not worth its draw calls while a finer one is drawn anyway. They take that one.
    const farToo = n > 0 && f > 0 && f * (triangles(near) - triangles(far)) < CALL_WORTH * far.length;
    const nearToo = c > 0 && n > 0 && !(f > 0 && farToo) && n * (triangles(close) - triangles(near)) < CALL_WORTH * near.length;
    c = n = f = 0;
    for (let i = 0; i < kind.roles.length; i++) {
      let role = kind.roles[i];
      if (role === HIDDEN) continue;
      if (role === FAR_ROLE && farToo) role = NEAR_ROLE;
      if (role === NEAR_ROLE && nearToo) role = CLOSE_ROLE;
      if (role === FAR_ROLE) copy(far, i * 16, f++);
      else if (role === NEAR_ROLE) copy(near, i * 16, n++);
      else copy(close, i * 16, c++);
    }
    finish(close, c);
    finish(near, n);
    finish(far, f);
    finish(shadow, s);
  }

  /** Only the depth of these is ever drawn. */
  private dark(side: Side): Material {
    const known = this.darks.get(side) ?? new MeshBasicMaterial({ name: 'shadow', side });
    this.darks.set(side, known);
    return known;
  }

  private place(node: Object3D, list: CampusData['instances'][string], library: MaterialLibrary): Kind {
    const parts: Mesh[] = [];
    const simple: Mesh[] = [];
    const detailed: Mesh[] = [];
    node.traverse((o) => {
      if (isMesh(o) && !matchesName(o, /^COL_/)) (matchesName(o, FAR) ? simple : matchesName(o, CLOSE) ? detailed : parts).push(o);
    });
    const toNode = new Matrix4().copy(node.matrixWorld).invert();
    const bounds = new Box3();
    for (const part of parts) bounds.expandByObject(part);
    const size = bounds.getSize(new Vector3()).length();
    const middle = bounds.getCenter(new Vector3()).applyMatrix4(toNode);
    const lamps = parts
      .filter((p) => materialsOf(p).some((m) => m.name.startsWith('LAMP_')))
      .map((p) => new Box3().setFromObject(p).getCenter(new Vector3()).applyMatrix4(toNode));

    const spheres = new Float32Array(list.length * 4);
    const matrices: Matrix4[] = [];
    const position = new Vector3();
    const scale = new Vector3();
    const rotation = new Quaternion();
    const turn = new Quaternion();
    const up = new Vector3();
    list.forEach(([x, y, z, yaw, grown, slopeX = 0, slopeZ = 0], i) => {
      rotation.setFromUnitVectors(UP, up.set(-slopeX, 1, -slopeZ).normalize()).multiply(turn.setFromAxisAngle(UP, yaw));
      const matrix = new Matrix4().compose(position.set(x, y, z), rotation, scale.setScalar(grown));
      matrices.push(matrix);
      position.copy(middle).applyMatrix4(matrix);
      spheres.set([position.x, position.y, position.z, (size / 2) * grown], i * 4);
      for (const local of lamps) this.lampPositions.push(local.clone().applyMatrix4(matrix));
    });

    const local = new Matrix4();
    const world = new Matrix4();
    const layer = (part: Mesh, geometry: BufferGeometry, shadow: boolean, inverse = toNode): Layer => {
      const all = new Float32Array(list.length * 16);
      local.multiplyMatrices(inverse, part.matrixWorld);
      if (materialsOf(part).some(isFoliage)) learnPacking(local);
      matrices.forEach((m, i) => world.multiplyMatrices(m, local).toArray(all, i * 16));
      const mesh = new InstancedMesh(geometry, part.material, list.length);
      mesh.instanceMatrix.setUsage(DynamicDrawUsage);
      mesh.frustumCulled = false; // The copies are culled one by one.
      mesh.castShadow = shadow;
      mesh.receiveShadow = true;
      library.useFoliageShadow(mesh);
      if (shadow) drawOnlyInShadows(mesh);
      if (shadow && !mesh.customDepthMaterial && shadowSide(part) !== null) mesh.customDepthMaterial = depthFor('copies');
      this.root.add(mesh);
      // Goods share one material in rooms and outside. It needs a colour for each copy everywhere, or its shader changes to and fro within a frame.
      const bright = !shadow && (list.some((row) => brightness(row) !== 1) || materialsOf(part).some((m) => m.name.startsWith('GOODS_'))) ? Float32Array.from({ length: list.length * 3 }, (_, i) => brightness(list[Math.floor(i / 3)])) : null;
      if (bright) mesh.instanceColor = new InstancedBufferAttribute(bright.slice(), 3).setUsage(DynamicDrawUsage);
      return { mesh, all, bright };
    };

    // The sun hardly reaches what stands in rooms, so nothing there needs a shadow.
    const indoors = list.length > 0 && list.every((row) => brightness(row) !== 1);
    const refine = (some: Mesh[], inverse: Matrix4): Layer[] =>
      some.map((part) => {
        const made = layer(part, part.geometry, false, inverse);
        made.mesh.visible = false; // Until it is wanted.
        return made;
      });
    const kind: Kind = { refine, spheres, roles: new Uint8Array(list.length), range: indoors ? Math.min(size * SIGHT, ROOM_SIGHT) : size * SIGHT, shadowRange: size < SMALL && !parts.some((p) => materialsOf(p).some(isFoliage)) ? size * SHADOW_SIGHT : Infinity, closeRange: closeRange(size), lodRange: node.name.startsWith('palm_') ? PALM_RANGE : LOD_RANGE, close: [], near: [], far: [], shadow: [] };
    let lighter = simple.length > 0;
    const thin = new Map<Mesh, BufferGeometry>();
    for (const part of simple.length > 0 ? [] : parts) {
      const triangles = (part.geometry.index?.count ?? 0) / 3;
      const geometry = triangles >= LOD_MIN_TRIANGLES && materialsOf(part).every(isFoliage) ? thinFoliage(part.geometry, LOD_KEEP) : null;
      if (!geometry) continue;
      thin.set(part, geometry);
      this.thinned.push(geometry);
      lighter = true;
    }
    for (const part of detailed) kind.close.push(layer(part, part.geometry, false));
    for (const part of parts) kind.near.push(layer(part, part.geometry, false));
    const distant = simple.length > 0 ? simple : parts;
    for (const part of lighter ? distant : []) kind.far.push(layer(part, thin.get(part) ?? part.geometry, false));
    const plain = new Map<Side, Mesh[]>();
    for (const part of distant) {
      if (!part.castShadow || indoors) continue;
      const side = shadowSide(part);
      if (side === null) kind.shadow.push(layer(part, thin.get(part) ?? part.geometry, true));
      else plain.set(side, [...(plain.get(side) ?? []), part]);
    }
    for (const [side, some] of plain) {
      if (some.length === 1) {
        kind.shadow.push(layer(some[0], some[0].geometry, true));
        continue;
      }
      const geometry = joined(some, toNode);
      this.thinned.push(geometry);
      const whole = new Mesh(geometry, this.dark(side));
      whole.matrixWorld.copy(node.matrixWorld);
      kind.shadow.push(layer(whole, geometry, true));
    }
    return kind;
  }
}

const triangles = (layers: Layer[]): number => layers.reduce((sum, { mesh: { geometry } }) => sum + (geometry.index?.count ?? geometry.getAttribute('position').count) / 3, 0);

function copy(layers: Layer[], from: number, to: number): void {
  for (const { mesh, all, bright } of layers) {
    const out = mesh.instanceMatrix.array;
    for (let k = 0; k < 16; k++) out[to * 16 + k] = all[from + k];
    if (bright && mesh.instanceColor) for (let k = 0; k < 3; k++) mesh.instanceColor.array[to * 3 + k] = bright[(from / 16) * 3 + k];
  }
}

function finish(layers: Layer[], count: number): void {
  for (const { mesh } of layers) {
    mesh.visible = count > 0;
    mesh.count = count;
    if (count === 0) continue;
    mesh.instanceMatrix.clearUpdateRanges();
    mesh.instanceMatrix.addUpdateRange(0, count * 16);
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }
}

/** Shadows reach the picture from things that stand outside it, so they have a list of their own. */
export function drawOnlyInShadows(mesh: InstancedMesh): void {
  mesh.layers.set(SHADOW_ONLY);
}

/** Closed surfaces look the same to the sun whatever they are made of. Null for those that need their own material. */
function shadowSide(part: Mesh): Side | null {
  const materials = materialsOf(part);
  const [m] = materials;
  return materials.length > 1 || part.customDepthMaterial || isFoliage(m) || m.transparent || m.alphaTest > 0 || m.alphaToCoverage ? null : (m.shadowSide ?? m.side);
}

/** One shape out of several, with nothing but places, as their node sees them. */
function joined(parts: Mesh[], toNode: Matrix4): BufferGeometry {
  const points: number[] = [];
  const index: number[] = [];
  const p = new Vector3();
  const m = new Matrix4();
  for (const part of parts) {
    const { geometry } = part;
    const position = geometry.getAttribute('position');
    m.multiplyMatrices(toNode, part.matrixWorld);
    const first = points.length / 3;
    // A mirrored part would turn its inside out.
    const flip = m.determinant() < 0;
    for (let i = 0; i < position.count; i++) points.push(...p.fromBufferAttribute(position, i).applyMatrix4(m).toArray());
    const count = geometry.index?.count ?? position.count;
    for (let i = 0; i < count; i++) {
      const k = flip ? i - (i % 3) + (2 - (i % 3)) : i;
      index.push(first + (geometry.index?.getX(k) ?? k));
    }
  }
  return new BufferGeometry().setAttribute('position', new Float32BufferAttribute(points, 3)).setIndex(index);
}

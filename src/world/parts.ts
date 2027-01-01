import {
  BatchedMesh, BufferAttribute, BufferGeometry, type Camera, Group, type InterleavedBufferAttribute, type Material, type Mesh, MeshBasicMaterial, type Object3D,
  type Side, Sphere, type TypedArray,
} from 'three';
import { smallMemory } from '../core/memory';
import { atOnce } from '../core/slices';
import { inGroup, isMesh } from './scene-utils';
import { isFoliage } from './foliage';
import { PartList } from './part-list';
import { depthFor, SHADOW_ONLY, type ShadowReach } from './shadow-reach';

interface Fine {
  /** Its places in the batch that is seen, and in the one that casts shadows. */
  places: [BatchedMesh, number][];
  sphere: Sphere;
  range: number;
  shown: boolean;
}

/** A batch that casts shadows, and the ball around all of it. */
interface Caster {
  batch: BatchedMesh;
  whole: Sphere;
}

/** Batches that are as small as this are drawn whole. Sorting out their parts would cost more than it saves. */
const SMALL_TRIANGLES = 3000;
const SMALL_RADIUS = 25;

type Attribute = BufferAttribute | InterleavedBufferAttribute;

/**
 * Files keep three numbers with a fourth that fills them up to four or eight bytes. The fourth stays, unread: like this the numbers can be
 * copied in one go, and graphics chips such as those of phones, which want every point to begin at a multiple of four bytes, need not
 * make a copy of their own.
 */
function flat(a: Attribute): BufferAttribute {
  if (!(a as InterleavedBufferAttribute).isInterleavedBufferAttribute) return a as BufferAttribute;
  const { data, offset, itemSize, normalized, count } = a as InterleavedBufferAttribute;
  const { array, stride } = data;
  const kind = array.constructor as new (length: number) => TypedArray;
  if (offset === 0 && stride - itemSize <= 1) return new BufferAttribute((array as Uint16Array).subarray(0, count * stride), stride, normalized);
  const out = new kind(count * itemSize);
  for (let i = 0, o = 0, at = offset; i < count; i++, at += stride) for (let k = 0; k < itemSize; k++) out[o++] = array[at + k];
  return new BufferAttribute(out, itemSize, normalized);
}

/**
 * For phones: colours in four bytes instead of eight, and the places on the light map in four instead of eight. That is as fine as anybody
 * can see, and over the whole campus it is a seventh of all lists.
 */
export function slim(name: string, a: BufferAttribute): BufferAttribute {
  const { array, itemSize, count } = a;
  if (name === 'color' && array instanceof Uint16Array && a.normalized) {
    const out = new Uint8Array(array.length);
    for (let i = 0; i < out.length; i++) out[i] = (array[i] + 128) / 257;
    return new BufferAttribute(out, itemSize, true);
  }
  if (name === 'uv1' && array instanceof Float32Array) {
    const out = new Uint16Array(count * itemSize);
    for (let i = 0; i < out.length; i++) {
      if (array[i] < 0 || array[i] > 1) return a;
      out[i] = array[i] * 65535 + 0.5;
    }
    return new BufferAttribute(out, itemSize, true);
  }
  return a;
}

/** Closed surfaces look the same to the sun whatever they are made of. Null for those that need their own material. */
function plainSide(m: Material): Side | null {
  return m.transparent || m.alphaTest > 0 || m.alphaToCoverage || isFoliage(m) ? null : (m.shadowSide ?? m.side);
}

interface Piece {
  mesh: Mesh;
  /** Number of its shape in the store. */
  shape: number;
}

/** All shapes of one layout in one set of lists on the graphics card, from which any number of batches draw. */
class Store {
  readonly pieces: Piece[] = [];
  private readonly shapes = new Map<BufferGeometry, BufferGeometry>();
  private filled: BatchedMesh | null = null;

  add(mesh: Mesh, geometry: BufferGeometry): Piece {
    if (!this.shapes.has(mesh.geometry)) this.shapes.set(mesh.geometry, geometry);
    const piece = { mesh, shape: -1 };
    this.pieces.push(piece);
    return piece;
  }

  /** Copies the shapes, one with each step. */
  *fill(): Generator<void, void> {
    const all = [...this.shapes.values()];
    const count = (size: (g: BufferGeometry) => number): number => all.reduce((sum, g) => sum + size(g), 0);
    const store = new BatchedMesh(1, count((g) => g.getAttribute('position').count), count((g) => g.index?.count ?? 0));
    const ids = new Map<BufferGeometry, number>();
    for (const [source, geometry] of this.shapes) {
      ids.set(source, store.addGeometry(geometry));
      yield;
    }
    for (const attribute of [store.geometry.index, ...Object.values(store.geometry.attributes)]) (attribute as BufferAttribute | null)?.clearUpdateRanges(); // It goes over whole.
    for (const piece of this.pieces) piece.shape = ids.get(piece.mesh.geometry) as number;
    this.filled = store;
  }

  /** A batch that draws some of the shapes. */
  batch(pieces: Piece[], material: Material): BatchedMesh {
    const store = this.filled as unknown as Inside & BatchedMesh;
    const batch = new BatchedMesh(pieces.length, 0, 0, material);
    batch.geometry = store.geometry;
    Object.assign(batch, { _geometryInfo: store._geometryInfo, _geometryCount: store._geometryCount, _geometryInitialized: true } satisfies Inside);
    for (const { mesh, shape } of pieces) batch.setMatrixAt(batch.addInstance(shape), mesh.matrixWorld);
    batch.computeBoundingSphere();
    return batch;
  }
}
/** What three.js keeps about the shapes of a batch, without a way in from outside. */
interface Inside {
  _geometryInfo: unknown[];
  _geometryCount: number;
  _geometryInitialized: boolean;
}

/** Two meshes can share lists when their layout agrees. */
function layoutOf(geometry: BufferGeometry): string {
  const layout = Object.entries(geometry.attributes).map(([name, a]) => `${name}:${a.itemSize}:${a.array.constructor.name}:${a.normalized}`);
  return [geometry.index !== null, ...layout.sort()].join('|');
}

/**
 * The buildings and the ground: thousands of parts, drawn with one call per material. Each part is still skipped when it
 * is out of view, and fine ones, such as window bars and cables, where they would be thinner than a pixel. For the shadows, to which
 * most materials are the same, one or two calls draw all of a model.
 */
export class Parts {
  /** 1 is full detail. Smaller values bring the distances closer. */
  detail = 1;
  private readonly fine: Fine[] = [];
  private readonly casters: Caster[] = [];
  private readonly seen: PartList[] = [];
  private readonly darks = new Map<Side, Material>();
  private reach: ShadowReach | null = null;
  /** On phones. Their chips find out by themselves what hides behind something else, so nothing has to be sorted for them. And they have little memory. */
  private readonly loose = smallMemory();

  /** Returns a drawable copy of the model. `ranges`: group of meshes -> distance in metres beyond which it is not drawn. */
  add(model: Object3D, ranges: Record<string, number>): Group {
    return atOnce(this.build(model, ranges));
  }

  /** The same in small steps, see core/slices.ts. */
  *build(model: Object3D, ranges: Record<string, number>): Generator<void, Group> {
    const out = new Group();
    const stores = new Map<string, Store>();
    /** What can share a draw call: same store, material and shadow. */
    const kinds = new Map<string, { store: Store; pieces: Piece[] }>();
    model.updateMatrixWorld(true);
    const meshes: Mesh[] = [];
    model.traverse((o) => {
      if (isMesh(o) && !Array.isArray(o.material)) meshes.push(o);
    });
    for (const mesh of meshes) {
      const geometry = new BufferGeometry().setIndex(mesh.geometry.index);
      // The colour of a pane is its number, which needs every bit.
      const thin = this.loose && !mesh.geometry.hasAttribute('aPane');
      for (const [name, a] of Object.entries(mesh.geometry.attributes)) geometry.setAttribute(name, thin ? slim(name, flat(a as Attribute)) : flat(a as Attribute));
      geometry.boundingBox = mesh.geometry.boundingBox;
      geometry.boundingSphere = mesh.geometry.boundingSphere;
      const layout = layoutOf(geometry);
      const store = stores.get(layout) ?? new Store();
      stores.set(layout, store);
      const material = mesh.material as Material;
      const kind = geometry.index && !isFoliage(material) ? [layout, material.uuid, mesh.castShadow].join('|') : mesh.uuid;
      const same = kinds.get(kind) ?? { store, pieces: [] };
      kinds.set(kind, same);
      same.pieces.push(store.add(mesh, geometry));
    }
    yield;
    for (const store of stores.values()) yield* store.fill();

    const groups = Object.keys(ranges).sort((a, b) => b.length - a.length);
    const places = new Map<Mesh, Fine>();
    const note = (batch: BatchedMesh, pieces: Piece[]): Sphere[] => {
      const balls = pieces.map(({ mesh, shape }) => (batch.getBoundingSphereAt(shape, new Sphere()) ?? new Sphere()).applyMatrix4(mesh.matrixWorld));
      pieces.forEach(({ mesh }, id) => {
        const known = places.get(mesh);
        if (known) return void known.places.push([batch, id]);
        const group = groups.find((g) => inGroup(mesh, g));
        if (!group) return;
        const fine = { places: [[batch, id]] as Fine['places'], sphere: balls[id], range: ranges[group], shown: true };
        places.set(mesh, fine);
        this.fine.push(fine);
      });
      return balls;
    };
    const dark = new Map<Store, Map<Side, Piece[]>>();
    for (const { store, pieces } of kinds.values()) {
      const { material, castShadow, receiveShadow } = pieces[0].mesh as Mesh<BufferGeometry, Material>;
      const batch = store.batch(pieces, material);
      const side = castShadow ? plainSide(material) : null;
      batch.name = material.name;
      batch.castShadow = castShadow && side === null;
      batch.receiveShadow = receiveShadow;
      out.add(batch);
      const balls = note(batch, pieces);
      if (batch.castShadow && batch.boundingSphere) this.casters.push({ batch, whole: batch.boundingSphere });
      const triangles = pieces.reduce((sum, { mesh }) => sum + (mesh.geometry.index?.count ?? 0) / 3, 0);
      if (pieces.length === 1 || (triangles < SMALL_TRIANGLES && (batch.boundingSphere?.radius ?? Infinity) < SMALL_RADIUS)) {
        // Then the list of what to draw stays the same, and need not go to the graphics card twice in every frame.
        batch.perObjectFrustumCulled = batch.sortObjects = false;
      } else {
        this.sortParts(batch, balls);
      }
      if (side !== null) {
        const sides = dark.get(store) ?? new Map<Side, Piece[]>();
        dark.set(store, sides);
        sides.set(side, [...(sides.get(side) ?? []), ...pieces]);
      }
      yield;
    }
    for (const [store, sides] of dark) {
      for (const [side, pieces] of sides) {
        const batch = store.batch(pieces, this.dark(side));
        batch.name = 'shadow';
        batch.castShadow = true;
        batch.layers.set(SHADOW_ONLY);
        batch.customDepthMaterial = depthFor('parts');
        out.add(batch);
        this.sortParts(batch, note(batch, pieces));
        if (batch.boundingSphere) this.casters.push({ batch, whole: batch.boundingSphere });
        yield;
      }
    }
    return out;
  }

  /** `reach`: without it everything near the sun's view casts shadows. */
  update(camera: Camera, reach: ShadowReach | null = null): void {
    this.reach = reach;
    const eye = camera.position;
    for (const { batch, whole } of this.casters) batch.castShadow = !reach || reach.touches(whole.center.x, whole.center.y, whole.center.z, whole.radius);
    for (const part of this.fine) {
      const shown = eye.distanceTo(part.sphere.center) - part.sphere.radius < part.range * this.detail;
      if (shown === part.shown) continue;
      part.shown = shown;
      for (const [batch, id] of part.places) batch.setVisibleAt(id, shown);
    }
    camera.updateMatrixWorld();
    for (const list of this.seen) list.look(camera);
  }

  /** Only the depth of these is ever drawn. */
  private dark(side: Side): Material {
    const known = this.darks.get(side) ?? new MeshBasicMaterial({ name: 'shadow', side });
    this.darks.set(side, known);
    return known;
  }

  /** Near parts first for the view, and clear ones last. Phones find out by themselves what hides behind something else. */
  private sortParts(batch: BatchedMesh, balls: Sphere[]): void {
    const order = (batch.material as Material).transparent ? 'far' : this.loose ? 'any' : 'near';
    const list = new PartList(batch, balls, order, () => this.reach);
    // What is drawn for the eye alone can be left out as a whole. The others are also asked for their shadow.
    if (!batch.castShadow) this.seen.push(list);
  }
}

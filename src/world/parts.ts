import { BatchedMesh, type Camera, Group, type Material, type Mesh, type Object3D, type OrthographicCamera, Sphere, type Vector3 } from 'three';
import { inGroup, isMesh } from './scene-utils';
import { isFoliage } from './foliage';
import type { ShadowReach } from './shadow-reach';

/** One part in the list that three.js draws. */
interface Item {
  start: number;
  count: number;
  z: number;
  index: number;
}

interface Fine {
  batch: BatchedMesh;
  id: number;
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

/** Two meshes can share a draw call when material, shadow and vertex layout agree. */
function kindOf(mesh: Mesh): string {
  const layout = Object.entries(mesh.geometry.attributes).map(([name, a]) => `${name}:${a.itemSize}:${a.array.constructor.name}:${a.normalized}`);
  return [(mesh.material as Material).uuid, mesh.castShadow, ...layout.sort()].join('|');
}

/**
 * The buildings and the ground: thousands of parts, drawn with one call per material. Each part is still skipped when it
 * is out of view, and fine ones, such as window bars and cables, where they would be thinner than a pixel.
 */
export class Parts {
  /** 1 is full detail. Smaller values bring the distances closer. */
  detail = 1;
  private readonly fine: Fine[] = [];
  private readonly casters: Caster[] = [];
  private reach: ShadowReach | null = null;

  /** Returns a drawable copy of the model. `ranges`: group of meshes -> distance in metres beyond which it is not drawn. */
  add(model: Object3D, ranges: Record<string, number>): Group {
    const out = new Group();
    const kinds = new Map<string, Mesh[]>();
    model.updateMatrixWorld(true);
    model.traverse((o) => {
      if (!isMesh(o) || Array.isArray(o.material)) return;
      const kind = o.geometry.index && !isFoliage(o.material) ? kindOf(o) : o.uuid;
      const same = kinds.get(kind);
      if (same) same.push(o);
      else kinds.set(kind, [o]);
    });
    const groups = Object.keys(ranges).sort((a, b) => b.length - a.length);
    for (const meshes of kinds.values()) {
      const batch = join(meshes);
      out.add(batch);
      const balls = meshes.map((mesh, id) => (batch.getBoundingSphereAt(id, new Sphere()) ?? new Sphere()).applyMatrix4(mesh.matrixWorld));
      if (batch.castShadow && batch.boundingSphere) this.casters.push({ batch, whole: batch.boundingSphere });
      if (meshes.length === 1 || (batch.geometry.index!.count / 3 < SMALL_TRIANGLES && (batch.boundingSphere?.radius ?? Infinity) < SMALL_RADIUS)) {
        // Then the list of what to draw stays the same, and need not go to the graphics card twice in every frame.
        batch.perObjectFrustumCulled = batch.sortObjects = false;
      } else {
        this.sortParts(batch, balls);
      }
      meshes.forEach((mesh, id) => {
        const group = groups.find((g) => inGroup(mesh, g));
        if (!group) return;
        this.fine.push({ batch, id, sphere: balls[id], range: ranges[group], shown: true });
      });
    }
    return out;
  }

  /** `reach`: without it everything near the sun's view casts shadows. */
  update(eye: Vector3, reach: ShadowReach | null = null): void {
    this.reach = reach;
    for (const { batch, whole } of this.casters) batch.castShadow = !reach || reach.touches(whole.center.x, whole.center.y, whole.center.z, whole.radius);
    for (const part of this.fine) {
      const shown = eye.distanceTo(part.sphere.center) - part.sphere.radius < part.range * this.detail;
      if (shown === part.shown) continue;
      part.shown = shown;
      part.batch.setVisibleAt(part.id, shown);
    }
  }

  /** Apart from add(), or the function would hold on to the whole model that add() works on. */
  private sortParts(batch: BatchedMesh, balls: Sphere[]): void {
    const { transparent } = batch.material as Material;
    batch.setCustomSort((list, camera) => this.arrange(list as Item[], camera, balls, transparent));
  }

  /** Near parts first for the view. For the shadow map only those whose shadow can be seen. */
  private arrange(list: Item[], camera: Camera, balls: Sphere[], transparent: boolean): void {
    if (!(camera as Partial<OrthographicCamera>).isOrthographicCamera) {
      list.sort(transparent ? (a, b) => b.z - a.z || a.index - b.index : (a, b) => a.z - b.z || a.index - b.index);
      return;
    }
    if (!this.reach) return;
    let n = 0;
    for (const item of list) {
      const { center, radius } = balls[item.index];
      if (this.reach.touches(center.x, center.y, center.z, radius)) list[n++] = item;
    }
    list.length = n;
  }
}

function join(meshes: Mesh[]): BatchedMesh {
  const [first] = meshes;
  const count = (size: (mesh: Mesh) => number): number => meshes.reduce((sum, mesh) => sum + size(mesh), 0);
  const batch = new BatchedMesh(
    meshes.length,
    count((m) => m.geometry.getAttribute('position').count),
    count((m) => m.geometry.index?.count ?? 0),
    first.material as Material,
  );
  batch.name = (first.material as Material).name;
  batch.castShadow = first.castShadow;
  batch.receiveShadow = first.receiveShadow;
  for (const mesh of meshes) batch.setMatrixAt(batch.addInstance(batch.addGeometry(mesh.geometry)), mesh.matrixWorld);
  batch.computeBoundingSphere();
  return batch;
}

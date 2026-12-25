import { BatchedMesh, Group, type Material, type Mesh, type Object3D, Sphere, type Vector3 } from 'three';
import { inGroup, isMesh } from './scene-utils';
import { isFoliage } from './foliage';

interface Fine {
  batch: BatchedMesh;
  id: number;
  sphere: Sphere;
  range: number;
  shown: boolean;
}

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
      meshes.forEach((mesh, id) => {
        const group = groups.find((g) => inGroup(mesh, g));
        if (!group) return;
        const sphere = batch.getBoundingSphereAt(id, new Sphere()) ?? new Sphere();
        this.fine.push({ batch, id, sphere: sphere.applyMatrix4(mesh.matrixWorld), range: ranges[group], shown: true });
      });
    }
    return out;
  }

  update(eye: Vector3): void {
    for (const part of this.fine) {
      const shown = eye.distanceTo(part.sphere.center) - part.sphere.radius < part.range * this.detail;
      if (shown === part.shown) continue;
      part.shown = shown;
      part.batch.setVisibleAt(part.id, shown);
    }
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

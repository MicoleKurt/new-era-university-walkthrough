import { Box3, type BufferGeometry, Group, InstancedMesh, Matrix4, type Mesh, type Object3D, Quaternion, Vector3 } from 'three';
import type { CampusData } from '../types';
import { thinFoliage } from './foliage-lod';
import type { MaterialLibrary } from './materials';
import { isMesh, matchesName, materialsOf } from './scene-utils';
import { isFoliage } from './wind';

const CELL = 45;
const SMALL_HEIGHT = 2;
const SMALL_RANGE = 110;
/** Beyond this distance foliage uses fewer, larger leaf cards. */
const LOD_RANGE = 48;
const LOD_KEEP = 0.4;
const LOD_MIN_TRIANGLES = 600;
const UP = new Vector3(0, 1, 0);

interface Cell {
  group: Group;
  center: Vector3;
  radius: number;
  range: number;
  near: InstancedMesh[];
  far: InstancedMesh[];
}

/**
 * Places prop nodes with GPU instancing. Instances are split into map cells, so the renderer can
 * skip the ones off screen, and low props disappear at a distance where they are a few pixels.
 */
export class Props {
  readonly root = new Group();
  /** World positions of every LAMP_* part, where real lights can be placed. */
  readonly lampPositions: Vector3[] = [];
  private readonly cells: Cell[] = [];
  private readonly meshes: InstancedMesh[] = [];
  private readonly thinned: BufferGeometry[] = [];

  constructor(source: Object3D, instances: CampusData['instances'], library: MaterialLibrary) {
    this.root.name = 'props';
    source.updateMatrixWorld(true);
    for (const [name, list] of Object.entries(instances)) {
      const node = source.getObjectByName(name);
      if (!node) {
        console.warn(`props.glb has no node "${name}", so ${list.length} placed items are skipped.`);
        continue;
      }
      this.place(node, list, library);
    }
  }

  /** 1 is full detail. Smaller values bring the switch distances closer. */
  detail = 1;

  update(eye: Vector3): void {
    const limit = this.detail < 0.5 ? 110 : Infinity;
    for (const cell of this.cells) {
      const distance = eye.distanceTo(cell.center) - cell.radius;
      cell.group.visible = distance < Math.min(limit, cell.range * (0.4 + 0.6 * this.detail));
      const isFar = distance > LOD_RANGE * this.detail;
      for (const mesh of cell.near) mesh.visible = !isFar;
      for (const mesh of cell.far) mesh.visible = isFar;
    }
  }

  dispose(): void {
    for (const m of this.meshes) m.dispose();
    for (const g of this.thinned) g.dispose();
    this.root.removeFromParent();
  }

  private place(node: Object3D, list: CampusData['instances'][string], library: MaterialLibrary): void {
    const parts: Mesh[] = [];
    node.traverse((o) => {
      if (isMesh(o) && !matchesName(o, /^COL_/)) parts.push(o);
    });
    const bounds = new Box3().setFromObject(node);
    const range = bounds.max.y - bounds.min.y < SMALL_HEIGHT ? SMALL_RANGE : Infinity;
    const toNode = new Matrix4().copy(node.matrixWorld).invert();
    const lampLocal = parts
      .filter((p) => materialsOf(p).some((m) => m.name.startsWith('LAMP_')))
      .map((p) => new Box3().setFromObject(p).getCenter(new Vector3()).applyMatrix4(toNode));

    const cells = new Map<string, Matrix4[]>();
    const position = new Vector3();
    const scale = new Vector3();
    const rotation = new Quaternion();
    for (const [x, y, z, yaw, size] of list) {
      const matrix = new Matrix4().compose(position.set(x, y, z), rotation.setFromAxisAngle(UP, yaw), scale.setScalar(size));
      const key = `${Math.floor(x / CELL)},${Math.floor(z / CELL)}`;
      const cell = cells.get(key) ?? [];
      cell.push(matrix);
      cells.set(key, cell);
      for (const local of lampLocal) this.lampPositions.push(local.clone().applyMatrix4(matrix));
    }

    const lighter = new Map<Mesh, BufferGeometry>();
    for (const part of parts) {
      const triangles = (part.geometry.index?.count ?? 0) / 3;
      const thin = triangles >= LOD_MIN_TRIANGLES && materialsOf(part).every(isFoliage) ? thinFoliage(part.geometry, LOD_KEEP) : null;
      if (!thin) continue;
      lighter.set(part, thin);
      this.thinned.push(thin);
    }

    const local = new Matrix4();
    const world = new Matrix4();
    const instance = (part: Mesh, geometry: BufferGeometry, matrices: Matrix4[]): InstancedMesh => {
      const mesh = new InstancedMesh(geometry, part.material, matrices.length);
      local.multiplyMatrices(toNode, part.matrixWorld);
      matrices.forEach((m, i) => mesh.setMatrixAt(i, world.multiplyMatrices(m, local)));
      mesh.castShadow = part.castShadow;
      mesh.receiveShadow = true;
      mesh.computeBoundingSphere();
      library.useWindShadow(mesh);
      this.meshes.push(mesh);
      return mesh;
    };
    for (const matrices of cells.values()) {
      const group = new Group();
      const near: InstancedMesh[] = [];
      const far: InstancedMesh[] = [];
      for (const part of parts) {
        const mesh = instance(part, part.geometry, matrices);
        group.add(mesh);
        const thin = lighter.get(part);
        if (!thin) continue;
        const farMesh = instance(part, thin, matrices);
        group.add(farMesh);
        near.push(mesh);
        far.push(farMesh);
      }
      const box = new Box3();
      for (const m of matrices) box.expandByPoint(position.setFromMatrixPosition(m));
      this.cells.push({
        group,
        range,
        near,
        far,
        center: box.getCenter(new Vector3()),
        radius: box.getSize(new Vector3()).length() / 2,
      });
      this.root.add(group);
    }
  }
}

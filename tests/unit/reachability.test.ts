import { existsSync, readFileSync } from 'node:fs';
import { BufferAttribute, BufferGeometry, Group, Matrix4, Mesh, Quaternion, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { STEP_UP } from '../../src/actors/mover';
import { parseCampusData } from '../../src/core/campus-data';
import { CollisionWorld } from '../../src/world/collision';

const DATA = 'public/data/campus.json';
const files = existsSync(DATA) ? parseCampusData(JSON.parse(readFileSync(DATA, 'utf8'))) : null;
const ready = files !== null && existsSync('public/models/campus.glb') && files.models.every((m) => existsSync(`public/${m.url}`));

interface GltfNode { name?: string; mesh?: number; children?: number[]; matrix?: number[]; translation?: number[]; rotation?: number[]; scale?: number[] }

/** Reads only the COL_* meshes of a GLB. GLTFLoader would need a browser for the textures. */
function readColliders(path: string): Group {
  const file = readFileSync(path);
  const jsonLength = file.readUInt32LE(12);
  const gltf = JSON.parse(file.toString('utf8', 20, 20 + jsonLength));
  const binary = 28 + jsonLength;
  const read = (id: number): { array: Float32Array | Uint32Array; size: number } => {
    const a = gltf.accessors[id];
    const view = gltf.bufferViews[a.bufferView];
    const size = a.type === 'VEC3' ? 3 : 1;
    const bytes = a.componentType === 5123 ? 2 : a.componentType === 5121 ? 1 : 4;
    const stride = view.byteStride ?? size * bytes;
    const start = binary + (view.byteOffset ?? 0) + (a.byteOffset ?? 0);
    const array = a.componentType === 5126 ? new Float32Array(a.count * size) : new Uint32Array(a.count * size);
    for (let i = 0; i < a.count; i++)
      for (let k = 0; k < size; k++) {
        const at = start + i * stride + k * bytes;
        array[i * size + k] = a.componentType === 5126 ? file.readFloatLE(at) : file.readUIntLE(at, bytes);
      }
    return { array, size };
  };
  const root = new Group();
  const visit = (id: number, parent: Matrix4): void => {
    const node: GltfNode = gltf.nodes[id];
    const local = node.matrix
      ? new Matrix4().fromArray(node.matrix)
      : new Matrix4().compose(
          new Vector3(...(node.translation ?? [0, 0, 0])),
          new Quaternion(...(node.rotation ?? [0, 0, 0, 1])),
          new Vector3(...(node.scale ?? [1, 1, 1])),
        );
    const world = parent.clone().multiply(local);
    if (node.mesh !== undefined && node.name?.startsWith('COL_')) {
      for (const p of gltf.meshes[node.mesh].primitives) {
        const geometry = new BufferGeometry().setAttribute('position', new BufferAttribute(read(p.attributes.POSITION).array, 3));
        if (p.indices !== undefined) geometry.setIndex(new BufferAttribute(read(p.indices).array, 1));
        const mesh = new Mesh(geometry.applyMatrix4(world));
        mesh.name = node.name;
        root.add(mesh);
      }
    }
    for (const child of node.children ?? []) visit(child, world);
  };
  for (const id of gltf.scenes[gltf.scene ?? 0].nodes) visit(id, new Matrix4());
  return root;
}

describe.skipIf(!ready)('the real campus', () => {
  it('lets the player walk from the start to every stop', () => {
    const data = files!;
    const placed = data.models.map((m) => {
      const root = readColliders(`public/${m.url}`);
      root.position.set(...m.position);
      root.rotation.y = m.yaw;
      return root;
    });
    const world = CollisionWorld.extractFrom([readColliders('public/models/campus.glb'), ...placed]);

    // Flood fill on a grid of half a metre, with the same capsule and step limits as the player.
    const CELL = 0.5;
    const key = (x: number, z: number, y: number): string => `${Math.round(x / CELL)},${Math.round(z / CELL)},${Math.round(y / 1.5)}`;
    const [sx, sy, sz] = data.spawn.position;
    const queue: [number, number, number][] = [[sx, world.ground(sx, sy + 1.2, sz, 6)!.y, sz]];
    const seen = new Set([key(sx, sz, queue[0][1])]);
    const left = new Set(data.stops.map((s) => s.id));
    const p = new Vector3();
    for (let i = 0; i < queue.length && left.size > 0 && i < 900_000; i++) {
      const [x, y, z] = queue[i];
      for (const s of data.stops) {
        if (Math.hypot(s.position[0] - x, s.position[2] - z) < 1.5 && Math.abs(s.position[1] - y) < 1.5) left.delete(s.id);
      }
      for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        // Halfway points keep the fill from jumping through thin walls or up two stairs at once.
        let feet = y;
        let open = true;
        for (const t of [0.5, 1]) {
          const nx = x + dx * CELL * t;
          const nz = z + dz * CELL * t;
          const hit = world.ground(nx, feet + STEP_UP, nz, STEP_UP + 0.6);
          if (!hit || hit.normalY < 0.64) { open = false; break; }
          feet = hit.y;
          p.set(nx, feet, nz);
          world.resolveWalls(p, 0.3, STEP_UP, 1.7);
          if (Math.hypot(p.x - nx, p.z - nz) > 0.12) { open = false; break; }
        }
        if (!open) continue;
        const k = key(x + dx * CELL, z + dz * CELL, feet);
        if (seen.has(k)) continue;
        seen.add(k);
        queue.push([x + dx * CELL, feet, z + dz * CELL]);
      }
    }
    expect([...left]).toEqual([]);
  }, 240_000);
});

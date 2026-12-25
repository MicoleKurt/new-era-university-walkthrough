import { existsSync, readFileSync } from 'node:fs';
import { type Object3D, Vector3 } from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { STEP_UP } from '../../src/actors/mover';
import { parseCampusData } from '../../src/core/campus-data';
import { CollisionWorld } from '../../src/world/collision';

const DATA = 'public/data/campus.json';
const files = existsSync(DATA) ? parseCampusData(JSON.parse(readFileSync(DATA, 'utf8'))) : null;
const COLLISION = 'public/models/collision.glb';
const ready = files !== null && existsSync(COLLISION);

/** Reads a model without its pictures, which only a browser can decode. Collision needs shapes alone. */
async function readShapes(path: string): Promise<Object3D> {
  const file = readFileSync(path);
  const length = file.readUInt32LE(12);
  const { images, textures, materials, samplers, ...json } = JSON.parse(file.toString('utf8', 20, 20 + length));
  for (const mesh of json.meshes) for (const primitive of mesh.primitives) delete primitive.material;
  const text = Buffer.from(JSON.stringify(json));
  const head = Buffer.concat([text, Buffer.alloc((4 - (text.length % 4)) % 4, ' ')]);
  const rest = file.subarray(20 + length);
  const out = Buffer.alloc(20 + head.length + rest.length);
  file.copy(out, 0, 0, 20);
  out.writeUInt32LE(out.length, 8);
  out.writeUInt32LE(head.length, 12);
  head.copy(out, 20);
  rest.copy(out, 20 + head.length);
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  return (await loader.parseAsync(new Uint8Array(out).buffer as ArrayBuffer, '')).scene;
}

describe.skipIf(!ready)('the real campus', () => {
  it('lets the player walk from the start to every stop', async () => {
    const data = files!;
    const models = await Promise.all(
      data.models.map(async ({ url, position, yaw }) => {
        const scene = await readShapes(`public/${url}`);
        scene.position.set(...position);
        scene.rotation.y = yaw;
        return scene;
      }),
    );
    const world = CollisionWorld.extractFrom(models);

    // Flood fill on a grid of half a metre, with the same capsule and step limits as the player.
    const CELL = 0.5;
    const key = (x: number, z: number, y: number): string => `${Math.round(x / CELL)},${Math.round(z / CELL)},${Math.round(y / 1.5)}`;
    const [sx, sy, sz] = data.spawn.position;
    const queue: [number, number, number][] = [[sx, world.ground(sx, sy + 1.2, sz, 6)!.y, sz]];
    // Stairs that take the visitor to another floor lead on from there.
    for (const { label, to: { position: [x, y, z] } } of data.portals) {
      const floor = world.ground(x, y + 1.2, z, 6);
      expect(floor, `there is a floor where "${label}" leads`).not.toBeNull();
      queue.push([x, floor!.y, z]);
    }
    const seen = new Set(queue.map(([x, y, z]) => key(x, z, y)));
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

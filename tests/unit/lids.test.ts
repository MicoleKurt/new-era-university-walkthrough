import { readFileSync } from 'node:fs';
import { MeshoptDecoder } from 'meshoptimizer';
import { BufferAttribute, BufferGeometry } from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ballOf, lidOf, rimsOf } from '../../src/actors/lids';

const FILES = ['student_f', 'student_m', 'people_f_1', 'people_f_2', 'people_f_3', 'people_m_1', 'people_m_2', 'people_m_3'];
const PARTS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
const TYPES = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
type Extension = { buffer: number; byteOffset?: number; byteLength: number; byteStride: number; count: number; mode: string; filter?: string };
interface Gltf {
  accessors: { bufferView: number; byteOffset?: number; componentType: keyof typeof TYPES; count: number; type: keyof typeof PARTS; normalized?: boolean }[];
  bufferViews: { byteOffset?: number; byteLength: number; byteStride?: number; extensions?: { EXT_meshopt_compression?: Extension } }[];
  nodes: { name?: string; mesh?: number }[];
  meshes: { primitives: { material: number; indices: number; attributes: Record<string, number> }[] }[];
  materials: { name: string }[];
}

/** The heads that people near the visitor have, as they are in the files. */
function headsOf(name: string): [string, BufferGeometry][] {
  const file = readFileSync(`public/models/${name}.glb`);
  const long = file.readUInt32LE(12);
  const json = JSON.parse(file.subarray(20, 20 + long).toString()) as Gltf;
  const data = file.subarray(28 + long);
  const attribute = (n: number): BufferAttribute => {
    const a = json.accessors[n];
    const view = json.bufferViews[a.bufferView];
    const packed = view.extensions?.EXT_meshopt_compression;
    let bytes: Uint8Array = data.subarray(view.byteOffset ?? 0, (view.byteOffset ?? 0) + view.byteLength);
    if (packed) {
      bytes = new Uint8Array(packed.count * packed.byteStride);
      MeshoptDecoder.decodeGltfBuffer(bytes, packed.count, packed.byteStride, data.subarray(packed.byteOffset ?? 0, (packed.byteOffset ?? 0) + packed.byteLength), packed.mode, packed.filter ?? 'NONE');
    }
    const Type = TYPES[a.componentType];
    const wide = PARTS[a.type];
    const step = packed?.byteStride ?? view.byteStride ?? wide * Type.BYTES_PER_ELEMENT;
    const out = new Type(a.count * wide);
    for (let i = 0; i < a.count; i++) out.set(new Type(bytes.slice(i * step + (a.byteOffset ?? 0), i * step + (a.byteOffset ?? 0) + wide * Type.BYTES_PER_ELEMENT).buffer), i * wide);
    return new BufferAttribute(out, wide, a.normalized);
  };
  return json.nodes.filter((n) => n.mesh !== undefined && !/^Far_/.test(n.name ?? '')).flatMap((n) =>
    json.meshes[n.mesh as number].primitives
      .filter((p) => /^SKIN_[fm]\d+$/.test(json.materials[p.material].name) && '_FACE_A' in p.attributes)
      .map((p): [string, BufferGeometry] => {
        const g = new BufferGeometry();
        for (const [key, to] of [['POSITION', 'position'], ['TEXCOORD_0', 'uv'], ['_FACE_A', '_face_a']]) g.setAttribute(to, attribute(p.attributes[key]));
        g.setIndex(attribute(p.indices));
        return [json.materials[p.material].name.slice(5), g];
      }),
  );
}

describe('the lids of all heads', () => {
  beforeAll(() => MeshoptDecoder.ready);

  it('shut on the rim of the lower lid, from corner to corner', () => {
    const heads = FILES.flatMap(headsOf);
    expect(heads.length).toBe(24);
    for (const [name, head] of heads) {
      const lid = lidOf(head);
      const { position, _face_a: way } = head.attributes;
      for (const side of [1, -1]) {
        const ball = ballOf(head, side);
        if (!ball) throw new Error(`${name} has no eye`);
        const find = rimsOf(head, ball, lid);
        let edges = 0;
        for (let i = 0; i < position.count; i++) {
          // The edge of the upper lid between the corners.
          const x = (position.getX(i) - ball.centre.x) / ball.radius;
          const place = way.getZ(i) * 2;
          if (way.getX(i) > -0.1 || way.getX(i) === 0 || place < 0.9 || place > 1.1 || x * side < -0.66 || x * side > 0.78) continue;
          if (position.getZ(i) < ball.centre.z + ball.radius * 0.6) continue;
          const low = find(x, false);
          if (!low) continue;
          const y = position.getY(i) + 0.02 * way.getX(i);
          expect(Math.abs(y - low.at.y), `${name} at ${x.toFixed(2)}`).toBeLessThan(0.002);
          edges++;
        }
        expect(edges, name).toBeGreaterThan(2);
      }
    }
  });
});

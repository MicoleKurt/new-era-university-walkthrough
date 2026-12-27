import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

/** The description of a model file, without its data. */
function gltf(name: string): { nodes: { name?: string; children?: number[]; mesh?: number; extras?: Record<string, unknown> }[]; materials: { name: string }[] } {
  const file = readFileSync(`public/models/${name}`);
  return JSON.parse(file.subarray(20, 20 + file.readUInt32LE(12)).toString());
}

describe('chairs, stock and food of the Trade Center', () => {
  const { nodes, materials } = gltf('props.glb');
  const laid = nodes.find((n) => n.name === 'laid')?.extras as { instances: Record<string, number[][]>; goodsKinds: string[] };

  it('has a model with a mesh for everything that is placed', () => {
    expect(laid.goodsKinds.length).toBeGreaterThan(100);
    for (const kind of laid.goodsKinds) {
      const node = nodes.find((n) => n.name === kind);
      expect(node?.children?.some((c) => nodes[c].mesh !== undefined && !/^(close|far)_/.test(nodes[c].name ?? '')), kind).toBe(true);
    }
  });

  it('puts them inside the buildings they belong to, on a floor', () => {
    for (const kind of laid.goodsKinds) {
      for (const [x, y, z, yaw, size] of laid.instances[kind]) {
        expect([x, y, z, yaw, size].every(Number.isFinite), kind).toBe(true);
        expect(Math.abs(x) < 160 && y > 1 && y < 25 && z > 40 && z < 190, `${kind} ${x} ${y} ${z}`).toBe(true);
        expect(size > 0.5 && size < 1.3, kind).toBe(true);
      }
    }
  });

  it('shares one pair of materials', () => {
    expect(materials.filter((m) => m.name.startsWith('GOODS_')).map((m) => m.name).sort()).toEqual(['GOODS_clear', 'GOODS_parts']);
  });
});

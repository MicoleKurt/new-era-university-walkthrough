import { BufferAttribute, BufferGeometry, Group, Mesh, MeshStandardMaterial, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { casing, Fittings, hinges, knob, leafEdges, type Shape, switchPlate } from '../../src/world/fittings';
import { joinRects, markWindows, roomOf, WINDOW_REACH } from '../../src/world/windows';

const rect = (u0: number, u1: number, v0 = 0, v1 = 1) => ({ u0, u1, v0, v1 });

describe('windows', () => {
  it('join panes across bars and not across piers', () => {
    const [a, b, c, d] = joinRects([rect(0, 1), rect(1.1, 2), rect(2.5, 3.5), rect(0, 2, 1.05, 1.5)]);
    expect(a).toBe(b);
    expect(a).toBe(d);
    expect(c).not.toBe(a);
  });

  it('cut long bands of glass into rooms', () => {
    expect(roomOf(rect(0, 5), rect(1, 2))).toEqual(rect(0, 5));
    const room = roomOf(rect(0, 30, 0, 9), rect(16, 17, 4, 5));
    expect(room.u1 - room.u0).toBeCloseTo(7.5);
    expect(room.u0).toBeLessThanOrEqual(16);
    expect(room.v0).toBeCloseTo(3);
  });

  it('tell each corner how far it is from the edges, whichever way the wall looks', () => {
    // Two panes in a wall that looks east: the axis along the wall then runs to the south.
    const corners = [[0, 1], [0.9, 1], [0.9, 2], [0, 2], [1, 1], [2, 1], [2, 2], [1, 2]];
    const at = new Float32Array(corners.flatMap(([u, v]) => [5, v, -u]));
    const g = new BufferGeometry().setAttribute('position', new BufferAttribute(at, 3)).setIndex([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]);
    const root = new Group().add(new Mesh(g, new MeshStandardMaterial({ name: 'GLASS_glass' })));
    markWindows(root);
    const read = (name: string, i: number): number[] => [0, 1, 2, 3].map((k) => g.getAttribute(name).getComponent(i, k) * WINDOW_REACH);
    const near = (a: number[], b: number[]): void => a.forEach((v, i) => expect(v).toBeCloseTo(b[i], 2));
    near(read('aWindow', 1), [1.1, 0.9, 0, 1]);
    near(read('aPane', 1), [0, 0.9, 0, 1]);
    near(read('aPane', 6), [0, 1, 1, 0]);
  });
});

/** Volume by the divergence theorem: positive when the faces of a closed shape look outwards. */
function volume(shape: Shape): number {
  const g = shape.geometry();
  const [p, index] = [g.getAttribute('position'), g.index!];
  const [a, b, c] = [new Vector3(), new Vector3(), new Vector3()];
  let sum = 0;
  for (let i = 0; i < index.count; i += 3) {
    [a, b, c].forEach((v, k) => v.fromBufferAttribute(p, index.getX(i + k)));
    sum += a.dot(b.cross(c)) / 6;
  }
  return sum;
}

describe('fittings', () => {
  it('have faces that look outwards along their normals', () => {
    for (const shape of [casing(), leafEdges(), hinges(), knob(), switchPlate()]) {
      const g = shape.geometry();
      const [p, n, index] = [g.getAttribute('position'), g.getAttribute('normal'), g.index!];
      const at = (i: number): Vector3 => new Vector3().fromBufferAttribute(p, i);
      for (let i = 0; i < index.count; i += 3) {
        const [a, b, c] = [0, 1, 2].map((k) => index.getX(i + k));
        const face = at(b).sub(at(a)).cross(at(c).sub(at(a)));
        if (face.length() < 1e-9) continue;
        const mean = [a, b, c].reduce((s, k) => s.add(new Vector3().fromBufferAttribute(n, k)), new Vector3());
        expect(face.normalize().dot(mean.normalize())).toBeGreaterThan(0.3);
      }
      expect(shape.triangles).toBeLessThan(700);
    }
    expect(volume(knob())).toBeGreaterThan(0);
  });

  it('draw only what is near', () => {
    const door = (x: number): number[] => [x, 0, 0, 0, 0.86, 2.1, 1, 90, 90, 90, 0, 1];
    const f = new Fittings({ ac: [], door: [door(0), door(50)], pipe: [] });
    f.update(new Vector3(0, 1.6, 3));
    const counts = f.root.children.map((m) => (m as unknown as { count: number }).count);
    expect(counts.every((c) => c === 1)).toBe(true);
    f.update(new Vector3(0, 1.6, 300));
    expect(f.root.children.every((m) => !m.visible)).toBe(true);
  });
});

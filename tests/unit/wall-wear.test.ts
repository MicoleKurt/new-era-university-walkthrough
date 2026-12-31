import { BufferAttribute, BufferGeometry, DataTexture, Group, Mesh, MeshStandardMaterial } from 'three';
import { describe, expect, it } from 'vitest';
import { drawMarks, takeStains } from '../../src/world/wall-wear';

/** Upright quads that look south, each as [x0, x1, y0, y1, colour]. */
function wall(material: string, quads: [number, number, number, number, number[]][]): Group {
  const at: number[] = [];
  const colour: number[] = [];
  const index: number[] = [];
  quads.forEach(([x0, x1, y0, y1, c], i) => {
    at.push(x0, y0, 5, x1, y0, 5, x1, y1, 5, x0, y1, 5);
    for (let k = 0; k < 4; k++) colour.push(...c);
    index.push(...[0, 1, 2, 0, 2, 3].map((k) => i * 4 + k));
  });
  const g = new BufferGeometry()
    .setAttribute('position', new BufferAttribute(new Float32Array(at), 3))
    .setAttribute('color', new BufferAttribute(new Uint8Array(colour), 3, true))
    .setIndex(index);
  return new Group().add(new Mesh(g, new MeshStandardMaterial({ name: material })));
}
const left = (root: Group): number => (root.children[0] as Mesh).geometry.index!.count / 6;

const WALL = [171, 142, 118];
const STAIN = [154, 128, 104];

describe('marks on walls', () => {
  it('replace the shapes of stains and leave the wall', () => {
    const root = wall('stucco', [[0, 6, 0, 3, WALL], [1, 1.1, 1, 2, STAIN], [1.12, 1.2, 1.4, 2, STAIN], [4, 4.1, 1, 2, STAIN]]);
    const marks = takeStains(root);
    expect(left(root)).toBe(1);
    expect(marks).toHaveLength(2); // Two that stand side by side are one.
    const [a] = marks.sort((p, q) => p.u0 - q.u0).reverse();
    expect([a.nx, a.nz, a.out].map((v) => Math.round(v * 100) / 100)).toEqual([0, 1, 5]);
    expect(marks.map((m) => Math.round((m.u1 - m.u0) * 100) / 100).sort()).toEqual([0.1, 0.2]);
    expect(drawMarks(marks, new DataTexture())?.frustumCulled).toBe(false);
  });

  it('keep whole walls in the colour of a stain, and other materials', () => {
    const big = wall('stucco', [[0, 6, 0, 3, STAIN]]);
    expect(takeStains(big)).toHaveLength(0);
    expect(left(big)).toBe(1);
    const other = wall('metal', [[0, 0.1, 0, 1, STAIN]]);
    expect(takeStains(other)).toHaveLength(0);
    expect(left(other)).toBe(1);
  });

  it('leave runs on bare concrete to the shader', () => {
    const eave = wall('castcrete', [[0, 6, 0, 0.6, [28, 25, 20]], [1, 1.1, 0.2, 0.6, [16, 14, 11]]]);
    expect(takeStains(eave)).toHaveLength(0);
    expect(left(eave)).toBe(1);
  });
});

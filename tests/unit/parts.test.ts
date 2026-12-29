import { BatchedMesh, BoxGeometry, type BufferGeometry, Group, InterleavedBuffer, InterleavedBufferAttribute, Matrix4, Mesh, MeshStandardMaterial, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { Slices, atOnce } from '../../src/core/slices';
import { Parts } from '../../src/world/parts';
import { SHADOW_ONLY } from '../../src/world/shadow-reach';

/** A box as files hold it: three numbers for each point, and room for a fourth. */
function packed(size: number): BufferGeometry {
  const box = new BoxGeometry(size, size, size);
  const { count, array } = box.getAttribute('position');
  const data = new Int16Array(count * 4);
  for (let i = 0; i < count; i++) for (let k = 0; k < 3; k++) data[i * 4 + k] = array[i * 3 + k] * 100;
  box.setAttribute('position', new InterleavedBufferAttribute(new InterleavedBuffer(data, 4), 3, 0, false));
  return box;
}

function model(): Group {
  const root = new Group();
  const [wall, glass] = [new MeshStandardMaterial({ name: 'wall' }), new MeshStandardMaterial({ name: 'glass', transparent: true })];
  [[wall, 'house_wall', 0], [wall, 'house_d_wall', 40], [new MeshStandardMaterial({ name: 'roof' }), 'house_roof', 80], [glass, 'house_glass', 0]].forEach(([material, name, x], i) => {
    const mesh = new Mesh(packed(i + 1), material as MeshStandardMaterial);
    mesh.name = name as string;
    mesh.position.x = x as number;
    mesh.castShadow = material !== glass;
    root.add(mesh);
  });
  return root;
}
const batches = (group: Group): BatchedMesh[] => group.children as BatchedMesh[];

describe('the parts of a building', () => {
  it('share one set of lists, with one batch for each material and one for all their shadows', () => {
    const all = batches(new Parts().add(model(), {}));
    expect(all.map((b) => [b.name, b.castShadow, b.instanceCount])).toEqual([['wall', false, 2], ['roof', false, 1], ['glass', false, 1], ['shadow', true, 3]]);
    expect(new Set(all.map((b) => b.geometry)).size).toBe(1);
    expect(all.filter((b) => b.layers.isEnabled(SHADOW_ONLY)).map((b) => b.name)).toEqual(['shadow']);
  });

  it('stand where they stood, point by point', () => {
    const root = model();
    root.updateMatrixWorld(true);
    const [wall] = batches(new Parts().add(root, {}));
    const info = (wall as unknown as { _geometryInfo: { vertexStart: number }[]; _instanceInfo: { geometryIndex: number }[] });
    const second = root.children[1] as Mesh;
    const from = info._geometryInfo[info._instanceInfo[1].geometryIndex].vertexStart;
    const seen = new Vector3().fromBufferAttribute(wall.geometry.getAttribute('position'), from + 5).applyMatrix4(wall.getMatrixAt(1, new Matrix4()));
    expect(seen.distanceTo(new Vector3().fromBufferAttribute(second.geometry.getAttribute('position'), 5).applyMatrix4(second.matrixWorld))).toBeLessThan(1e-6);
  });

  it('hides small things and their shadows far away', () => {
    const parts = new Parts();
    const [wall, , , shadow] = batches(parts.add(model(), { house_d: 100 }));
    parts.update(new Vector3(40, 0, 300));
    expect([wall.getVisibleAt(0), wall.getVisibleAt(1), shadow.getVisibleAt(0), shadow.getVisibleAt(1)]).toEqual([true, false, true, false]);
    parts.update(new Vector3(40, 0, 50));
    expect([wall.getVisibleAt(1), shadow.getVisibleAt(1)]).toEqual([true, true]);
  });
});

describe('work in slices', () => {
  function* count(n: number): Generator<void, number> {
    for (let i = 0; i < n; i++) yield;
    return n;
  }
  it('comes to the same result at once and spread out', async () => {
    expect(atOnce(count(5))).toBe(5);
    const slices = new Slices();
    slices.rest = () => Promise.resolve();
    expect(await slices.run(count(5))).toBe(5);
  });
});

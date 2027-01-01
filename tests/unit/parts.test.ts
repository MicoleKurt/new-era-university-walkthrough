import { BatchedMesh, BoxGeometry, BufferAttribute, type BufferGeometry, Group, InterleavedBuffer, InterleavedBufferAttribute, Matrix4, Mesh, MeshStandardMaterial, OrthographicCamera, PerspectiveCamera, Sphere, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { Slices, atOnce } from '../../src/core/slices';
import { Parts, slim } from '../../src/world/parts';
import { PartList } from '../../src/world/part-list';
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
    const eye = new PerspectiveCamera();
    eye.position.set(40, 0, 300);
    parts.update(eye);
    expect([wall.getVisibleAt(0), wall.getVisibleAt(1), shadow.getVisibleAt(0), shadow.getVisibleAt(1)]).toEqual([true, false, true, false]);
    eye.position.set(40, 0, 50);
    parts.update(eye);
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

describe('slim', () => {
  it('keeps colours and places on the light map, in half the bytes', () => {
    const colour = slim('color', new BufferAttribute(Uint16Array.of(0, 65535, 32768, 65535), 4, true));
    expect([...colour.array]).toEqual([0, 255, 128, 255]);
    const light = slim('uv1', new BufferAttribute(Float32Array.of(0.25, 0.9999), 2));
    expect(light.array).toBeInstanceOf(Uint16Array);
    expect(light.getX(0)).toBeCloseTo(0.25, 4);
    expect(light.getY(0)).toBeCloseTo(0.9999, 4);
  });
  it('leaves alone what would not fit', () => {
    const tiled = new BufferAttribute(Float32Array.of(0.25, 1.5), 2);
    expect(slim('uv1', tiled)).toBe(tiled);
    expect(slim('uv', new BufferAttribute(Float32Array.of(0, 1), 2)).array).toBeInstanceOf(Float32Array);
  });
});

describe('the list of what is drawn', () => {
  /** Many boxes of three kinds, all over the place. */
  function crowd(transparent = false): BatchedMesh {
    const batch = new BatchedMesh(200, 1000, 2000, new MeshStandardMaterial({ transparent }));
    const shapes = [0.5, 1, 3].map((size) => batch.addGeometry(new BoxGeometry(size, size, size)));
    let seed = 7;
    const random = (): number => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 200; i++) batch.setMatrixAt(batch.addInstance(shapes[i % 3]), new Matrix4().makeTranslation(random() * 80 - 40, random() * 20, random() * 80 - 40));
    return batch;
  }
  const ballsOf = (batch: BatchedMesh): Sphere[] =>
    Array.from({ length: 200 }, (_, i) => batch.getBoundingSphereAt(batch.getGeometryIdAt(i), new Sphere())!.applyMatrix4(batch.getMatrixAt(i, new Matrix4())));
  interface Lists { _updateDrawParameters: (c: unknown, g: unknown, m: unknown) => void; _multiDrawCount: number; _multiDrawStarts: Int32Array; _multiDrawCounts: Int32Array; _indirectTexture: { image: { data: Uint32Array }; version: number } }
  const drawn = (batch: BatchedMesh, camera: unknown): number[][] => {
    const b = batch as unknown as Lists;
    b._updateDrawParameters(camera, batch.geometry, batch.material);
    return Array.from({ length: b._multiDrawCount }, (_, i) => [b._indirectTexture.image.data[i], b._multiDrawStarts[i], b._multiDrawCounts[i]]);
  };
  const eye = new PerspectiveCamera(50, 1.6, 0.1, 500);
  eye.position.set(-30, 4, 35);
  eye.lookAt(5, 6, 0);
  eye.updateMatrixWorld();

  it.each([[false, 'near'], [true, 'far']] as const)('is the same as the one of three.js (transparent: %s)', (transparent, order) => {
    const [theirs, ours] = [crowd(transparent), crowd(transparent)];
    new PartList(ours, ballsOf(ours), order, () => null);
    const wanted = drawn(theirs, eye);
    expect(wanted.length).toBeGreaterThan(20);
    expect(drawn(ours, eye)).toEqual(wanted);
  });
  it('is the same for a shadow, in any order', () => {
    const [theirs, ours] = [crowd(), crowd()];
    new PartList(ours, ballsOf(ours), 'near', () => null);
    const sun = new OrthographicCamera(-15, 15, 15, -15, 1, 300);
    sun.position.set(40, 90, 20);
    sun.lookAt(0, 0, 0);
    sun.updateMatrixWorld();
    const byId = (a: number[], b: number[]): number => a[0] - b[0];
    expect(drawn(ours, sun).sort(byId)).toEqual(drawn(theirs, sun).sort(byId));
  });
  it('goes to the graphics card the first time, even when it begins like an empty one', () => {
    const batch = new BatchedMesh(1, 100, 100, new MeshStandardMaterial());
    batch.setMatrixAt(batch.addInstance(batch.addGeometry(new BoxGeometry())), new Matrix4());
    const sun = new OrthographicCamera(-15, 15, 15, -15, 1, 300);
    sun.position.z = 20;
    sun.updateMatrixWorld();
    const { _indirectTexture: texture } = batch as unknown as Lists;
    texture.version = 0;
    new PartList(batch, [new Sphere(new Vector3(), 1)], 'any', () => null);
    expect(drawn(batch, sun).map(([id]) => id)).toEqual([0]);
    expect(texture.version).toBeGreaterThan(0);
  });
  it('goes to the graphics card only when it changes, and a batch out of sight is left out', () => {
    const batch = crowd();
    const list = new PartList(batch, ballsOf(batch), 'any', () => null);
    const { _indirectTexture: texture } = batch as unknown as Lists;
    list.look(eye);
    const { version } = texture;
    drawn(batch, eye);
    list.look(eye);
    expect(texture.version).toBe(version);
    expect(batch.visible).toBe(true);
    const away = new PerspectiveCamera(50, 1.6, 0.1, 500);
    away.position.set(0, 0, 200);
    away.lookAt(0, 0, 400);
    away.updateMatrixWorld();
    list.look(away);
    expect(batch.visible).toBe(false);
    batch.setVisibleAt(3, false);
    list.look(eye);
    expect(drawn(batch, eye).some(([id]) => id === 3)).toBe(false);
  });
});

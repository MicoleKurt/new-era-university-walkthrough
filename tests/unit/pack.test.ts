import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { gzipSync } from 'node:zlib';
import { beforeAll, describe, expect, it } from 'vitest';
import { type Model, prune, readAccessor, readGlb, ready, writeGlb } from '../../scripts/pack/glb.mjs';
import { shrinkLight } from '../../scripts/pack/light.mjs';
import { splitPictures, writeTops } from '../../scripts/pack/pictures.mjs';
import { boundsOf, placesOnly, splitClose, splitSurfaces, splitTall, splitWalls } from '../../scripts/pack/split.mjs';
import { unzip } from '../../src/core/download';
import { runSteps, step } from '../../src/core/later';
import { joinPicture, readTops } from '../../src/core/pictures';

const load = (name: string): Model => readGlb(readFileSync(join(import.meta.dirname, '../../public/models', `${name}.glb`)), name);
const again = (model: Model): Model => readGlb(writeGlb(model));
interface Primitive {
  indices: number;
  attributes: Record<string, number>;
}
const primitives = ({ json }: Model): Primitive[] => json.nodes.flatMap((n: { mesh?: number }) => (n.mesh === undefined ? [] : json.meshes[n.mesh].primitives));
const triangles = (model: Model): number => primitives(model).reduce((sum, p) => sum + model.json.accessors[p.indices].count / 3, 0);
const names = ({ json }: Model, pattern: RegExp): string[] => json.nodes.map((n: { name?: string }) => n.name ?? '').filter((n: string) => pattern.test(n));
const bufferOf = (b: Uint8Array): ArrayBuffer => new Uint8Array(b).buffer;

beforeAll(() => ready);

describe('packed files', () => {
  it('hold the campus point by point, and its light as fine as the light maps', () => {
    const before = load('campus');
    const model = load('campus');
    shrinkLight(model);
    const after = again(prune(model));
    expect(after.json.nodes.length).toBe(before.json.nodes.length);
    const [old, now] = [primitives(before), primitives(after)];
    expect(now.length).toBe(old.length);
    for (let i = 0; i < old.length; i += 40) {
      expect(readAccessor(after, now[i].indices)).toEqual(readAccessor(before, old[i].indices));
      for (const name of ['POSITION', 'NORMAL', 'TEXCOORD_0']) expect(readAccessor(after, now[i].attributes[name])).toEqual(readAccessor(before, old[i].attributes[name]));
      if (old[i].attributes.TEXCOORD_2 === undefined) continue;
      const light = readAccessor(after, now[i].attributes._LIGHT);
      const [a, b] = [readAccessor(before, old[i].attributes.TEXCOORD_1), readAccessor(before, old[i].attributes.TEXCOORD_2)];
      const off = light.reduce((most, v, k) => Math.max(most, Math.abs(v - (k % 4 < 2 ? a : b)[(k >> 2) * 2 + (k % 2)])), 0);
      expect(off).toBeLessThan(1 / 500);
    }
  });

  it('split pictures into half the size and a rest, which make the same picture again', () => {
    const before = load('surfaces');
    const model = load('surfaces');
    const taken = splitPictures(model, 1024);
    expect(taken.length).toBeGreaterThan(40);
    const after = again(model);
    for (const top of readTops(bufferOf(writeTops(taken)))) {
      const view = after.json.images[top.image].bufferView as number;
      const half = after.views[view];
      expect(new DataView(half.buffer, half.byteOffset).getUint32(20, true)).toBeLessThanOrEqual(1024);
      expect(Buffer.compare(joinPicture(half, top), before.views[before.json.images[top.image].bufferView])).toBe(0);
    }
  });

  it('lose no triangle when the finest versions and the walls of rooms go to files of their own', () => {
    const props = load('props');
    const count = triangles(props);
    const close = splitClose(props)!;
    // What stays behind has a material that nothing else in the first file uses.
    const fine = props.json.nodes.filter((n: { name?: string }) => /^close_/.test(n.name ?? ''));
    const used = (nodes: { mesh?: number }[]): number[] => nodes.flatMap((n) => (n.mesh === undefined ? [] : props.json.meshes[n.mesh].primitives.map((p: { material: number }) => p.material)));
    const shared = new Set(used(props.json.nodes.filter((n: { name?: string }) => !fine.includes(n))));
    expect(fine.filter((n: { mesh?: number }) => used([n]).every((m) => shared.has(m)))).toEqual([]);
    expect(names(close, /^close_/).length).toBeGreaterThan(fine.length);
    expect(triangles(again(props)) + triangles(again(close))).toBe(count);
    expect(close.json.images).toBeUndefined();

    const hall = load('hall');
    const [all, solid] = [triangles(hall), names(hall, /^COL_/).length];
    const walls = splitWalls(hall)!;
    expect(names(walls, /^COL_/).length).toBe(solid);
    expect(names(hall, /^COL_/)).toEqual([]);
    expect(triangles(hall) + triangles(walls)).toBe(all);
    expect(boundsOf(hall).max[1]).toBeLessThan(20);
  });

  it('keep all collision shapes and drop what nobody reads of them', () => {
    const before = load('collision');
    const model = load('collision');
    placesOnly(model);
    const after = again(prune(model));
    const [old, now] = [primitives(before), primitives(after)];
    expect(now.length).toBe(old.length);
    now.forEach((p, i) => {
      expect(Object.keys(p.attributes)).toEqual(['POSITION']);
      expect(readAccessor(after, p.attributes.POSITION)).toEqual(readAccessor(before, old[i].attributes.POSITION));
      expect(readAccessor(after, p.indices)).toEqual(readAccessor(before, old[i].indices));
    });
  });

  it('have every shared material that the campus asks for in the first file, and the others in the second', () => {
    const all = load('surfaces');
    const wanted = new Set<string>(load('campus').json.materials.map((m: { name: string }) => m.name));
    const first = load('surfaces');
    const rest = splitSurfaces(first, wanted)!;
    const list = ({ json }: Model): string[] => json.materials.map((m: { name: string }) => m.name.replace(/^S_/, ''));
    for (const name of list(all)) if (wanted.has(name)) expect(list(first)).toContain(name);
    expect([...list(first), ...list(rest)].sort()).toEqual(list(all).sort());
  });

  it('have the tall houses of the city in a file of their own, with the materials that both files need', () => {
    const city = load('around');
    const whole = [triangles(city), city.json.materials.length];
    const tall = splitTall(city, [4.6, -1.35, 57.5])!;
    expect(triangles(again(tall)) + triangles(again(city))).toBe(whole[0]);
    expect(triangles(tall)).toBeLessThan(whole[0] / 3);
    const list = ({ json }: Model): Record<string, unknown>[] => json.materials;
    const known = new Set(list(tall).map((m) => m.name));
    for (const m of list(city)) if (known.has(m.name)) expect(Object.keys(m)).toEqual(['name']);
    expect(new Set([...list(tall), ...list(city)].map((m) => m.name)).size).toBe(whole[1]);
  });

  it('are unzipped by the page, and left alone when they are not zipped', async () => {
    const text = Buffer.from('campus '.repeat(500));
    expect(Buffer.from(await unzip(bufferOf(gzipSync(text)))).equals(text)).toBe(true);
    expect(Buffer.from(await unzip(bufferOf(text))).equals(text)).toBe(true);
  });
});

describe('what arrives later', () => {
  const run = async (rank: Record<string, () => number>, fails: string[] = []) => {
    const done: string[] = [];
    const missed: string[] = [];
    const tries: Record<string, number> = {};
    const steps = Object.keys(rank).map((name) =>
      step({
        rank: rank[name],
        load: async () => {
          tries[name] = (tries[name] ?? 0) + 1;
          if (fails.includes(name)) throw new Error('no connection');
          return name;
        },
        use: (loaded) => void done.push(loaded),
        failed: () => void missed.push(name),
      }),
    );
    await runSteps(steps, () => false, [0, 0]);
    return { done, missed, tries };
  };

  it('comes in the order of its rank, asked again each time', async () => {
    let asked = 0;
    const { done } = await run({ c: () => 3, a: () => 1, b: () => 2, d: () => (asked++ === 0 ? 9 : 0) });
    expect(done).toEqual(['a', 'd', 'b', 'c']);
  });

  it('is tried again when the connection fails, and does not hold up the rest', async () => {
    const { done, missed, tries } = await run({ a: () => 1, b: () => 2 }, ['a']);
    expect(done).toEqual(['b']);
    expect(missed).toEqual(['a']);
    expect(tries).toEqual({ a: 3, b: 1 });
  });
});

import { readFileSync } from 'node:fs';
import { inflateSync } from 'node:zlib';
import { describe, expect, it } from 'vitest';
import { LAMP_FIELD, lampField, type LampField, type Lamps, readLamps } from '../../src/world/lamp-field';

const { CELLS, STORED, TINTS, FINE, STEPS } = LAMP_FIELD;
const SIDE = 8;

/** One white lamp of `candela` at the origin that reaches ten metres, unless `blocked` says how far its light gets. */
const lamp = (candela: number, normal = [0, 0, 0], blocked = 1, color = [1, 1, 1]): Lamps => ({
  count: 1, side: SIDE, numbers: Float32Array.of(0, 0, 0, ...normal, candela, ...color, 10), far: new Uint8Array(SIDE * SIDE).fill(Math.round(blocked * 255)),
});

/** Reads the cell nearest to a place, like the shader does. */
function read(f: LampField, x: number, y: number, z: number): { way: number[]; strength: number; red: number; blue: number } | null {
  const cell = [x, y, z].map((v, k) => Math.round((v - f.origin[k]) / f.cell));
  const brick = cell.map((c) => Math.floor(c / CELLS));
  const texel = (i: number, j: number, k: number): Uint8Array => f.texels.subarray((i + f.size[0] * (j + f.size[1] * k)) * 4).subarray(0, 4);
  const i = brick[0] + f.gridSize[0] * (brick[1] + f.gridSize[1] * brick[2]);
  const place = texel(i % f.size[0], Math.floor(i / f.size[0]) % f.size[1], f.gridAt + Math.floor(i / (f.size[0] * f.size[1])));
  if (place[3] === 0) return null;
  const [a, b, c] = cell.map((v, k) => place[k] * STORED + (v % CELLS));
  const light = texel(a, b, c);
  const [p, q, r] = cell.map((v, k) => place[k] * TINTS + ((v % CELLS) >> 1));
  const tint = texel(p, q, f.tintAt + r);
  return { way: [...light.subarray(0, 3)].map((v) => (v - 128) / 127), strength: (2 ** ((light[3] / 255) * STEPS) - 1) / FINE, red: tint[0] / 64, blue: tint[1] / 64 };
}

describe('the light of all lamps', () => {
  it('falls with the square of the distance and comes from the lamp', () => {
    const f = lampField(lamp(20), 0.5);
    const near = read(f, 2, 0, 0);
    const far = read(f, 0, -4, 0);
    expect(near?.strength).toBeCloseTo(5, 0);
    expect(far?.strength).toBeGreaterThan(1.1);
    expect(far?.strength).toBeLessThan(1.3);
    expect(near?.way[0]).toBeCloseTo(-1, 1);
    expect(far?.way[1]).toBeCloseTo(1, 1);
    expect(read(f, 9.9, 9.9, 9.9)).toBeNull();
  });

  it('stops at a wall, and a lamp that shines to one side leaves the other dark', () => {
    const walled = lampField(lamp(20, [0, 0, 0], 0.3), 0.5);
    expect(read(walled, 2, 0, 0)?.strength).toBeGreaterThan(4);
    expect(read(walled, 5, 0, 0)?.strength ?? 0).toBe(0);
    const down = lampField(lamp(20, [0, -1, 0]), 0.5);
    expect(read(down, 0, -2, 0)?.strength).toBeGreaterThan(4);
    expect(read(down, 0, 2, 0)?.strength ?? 0).toBe(0);
  });

  it('keeps the colour of the lamp', () => {
    const f = lampField(lamp(20, [0, 0, 0], 1, [1, 0.5, 0.25]), 0.5);
    const at = read(f, 2, 0, 0);
    expect((at?.red ?? 0) / (at?.blue ?? 1)).toBeCloseTo(4, 0);
  });

  it('knows the lamps of the campus, and keeps them small enough for a phone', () => {
    const lamps = readLamps(new Uint8Array(inflateSync(readFileSync('public/light/lamps.bin'))).buffer);
    expect(lamps.count).toBeGreaterThan(600);
    expect(lamps.numbers.every(Number.isFinite)).toBe(true);
    const f = lampField(lamps, 1);
    expect(f.texels.length).toBeLessThan(12e6);
    // Every part of the picture must fit into the smallest size that a graphics card has to take, and places of bricks into one byte.
    expect(Math.max(...f.size)).toBeLessThanOrEqual(256);
  });

  it('refuses a file of the wrong length', () => {
    const bytes = new ArrayBuffer(40);
    new Uint16Array(bytes).set([1, 20]);
    expect(() => readLamps(bytes)).toThrow('wrong size');
  });
});

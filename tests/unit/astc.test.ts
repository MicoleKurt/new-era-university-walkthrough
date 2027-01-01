import { describe, expect, it } from 'vitest';
import { halveColours, packAstc, packLevels, readAstc } from '../../src/core/astc';

const picture = (side: number, at: (x: number, y: number) => number[]): Uint8Array =>
  Uint8Array.from(Array.from({ length: side * side }, (_, i) => at(i % side, Math.floor(i / side))).flat());
const error = (a: Uint8Array, b: Uint8Array): number => Math.sqrt(a.reduce((sum, v, i) => sum + (v - b[i]) ** 2, 0) / a.length);

describe('the packed form of pictures', () => {
  it('writes blocks as the standard has them', () => {
    // One colour: both ends are the same, and every point stands on the first step.
    const block = packAstc(picture(4, () => [255, 0, 128, 255]), 4, 4);
    let bits = 0n;
    block.forEach((b, i) => (bits |= BigInt(b) << BigInt(8 * i)));
    const part = (from: number, size: number): number => Number((bits >> BigInt(from)) & ((1n << BigInt(size)) - 1n));
    expect(part(0, 11)).toBe(0x53); // 4 by 4 steps, three bits each
    expect(part(11, 2)).toBe(0); // one pair of colours
    expect(part(13, 4)).toBe(8); // red, green and blue as they are
    expect([0, 1, 2, 3, 4, 5].map((i) => part(17 + 8 * i, 8))).toEqual([255, 255, 0, 0, 128, 128]);
    expect(part(80, 48)).toBe(0);
  });
  it('keeps smooth colours almost as they are', () => {
    const p = picture(16, (x, y) => [x * 9, 60 + y * 6, 200 - x * 4 - y * 3, 255]);
    expect(error(readAstc(packAstc(p, 16, 16), 16, 16), p)).toBeLessThan(4);
  });
  it('keeps clearness where there is some', () => {
    const p = picture(16, (x, y) => [180 - y * 2, 120 - y, 90, x < 8 ? 255 : 0]);
    const back = readAstc(packAstc(p, 16, 16, true), 16, 16);
    expect(error(back, p)).toBeLessThan(3);
    expect(error(readAstc(packLevels(p, 16, 16, true)[0].data, 16, 16), p)).toBeLessThan(3);
  });
  it('makes every size down to one point', () => {
    const levels = packLevels(picture(16, () => [90, 90, 90, 255]), 16, 16, true);
    expect(levels.map((l) => [l.width, l.height, l.data.length])).toEqual([[16, 16, 256], [8, 8, 64], [4, 4, 16], [2, 2, 16], [1, 1, 16]]);
    expect([...readAstc(levels[4].data, 1, 1)]).toEqual([90, 90, 90, 255]);
  });
  it('averages light and not its code', () => {
    const p = picture(2, (x) => (x ? [255, 255, 255, 255] : [0, 0, 0, 255]));
    expect(halveColours(p, 2, 2, true)[0]).toBeGreaterThan(185);
    expect(halveColours(p, 2, 2, false)[0]).toBeCloseTo(127.5, 0);
  });
});

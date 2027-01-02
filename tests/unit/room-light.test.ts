import { readFileSync } from 'node:fs';
import { inflateSync } from 'node:zlib';
import { describe, expect, it } from 'vitest';
import { packRooms, readRooms, type RoomAir } from '../../src/world/room-light';

const shipped = (): RoomAir[] => readRooms(new Uint8Array(inflateSync(readFileSync('public/light/rooms.bin'))).buffer);

describe('the light in the air of rooms', () => {
  it('knows every room of the campus, and rooms come before the roofs they lie under', () => {
    const rooms = shipped();
    const { interiors } = JSON.parse(readFileSync('public/data/campus.json', 'utf8')) as { interiors: { min: number[]; max: number[] }[] };
    interiors.forEach(({ min, max }, i) => {
      expect(rooms[i].roof).toBe(false);
      rooms[i].min.forEach((v, k) => expect(v).toBeCloseTo(min[k], 3));
      rooms[i].max.forEach((v, k) => expect(v).toBeCloseTo(max[k], 3));
    });
    expect(rooms[interiors.length].roof).toBe(false); // the way in under the front stairs has lamps that stay on
    expect(rooms.slice(interiors.length + 1).every((r) => r.roof)).toBe(true);
    expect(rooms.length).toBeLessThanOrEqual(20); // As many as the shader has room for.
  });

  it('has no black corner in a room with lamps', () => {
    for (const { roof, bytes, points: [x, y, z] } of shipped().filter((r) => !r.roof)) {
      const total = x * y * z;
      const dark = Array.from({ length: total }, (_, i) => Math.max(...[0, 1, 2, 3, 4, 5].map((s) => bytes[s * total + i]))).filter((v) => v < 12).length;
      expect(roof || dark / total).toBeLessThan(0.02);
    }
  });

  it('puts the rooms one behind the other without mixing them', () => {
    const make = (points: [number, number, number], value: number): RoomAir => {
      const total = points[0] * points[1] * points[2];
      return { min: [0, 0, 0], max: [1, 1, 1], points, roof: false, bytes: Uint8Array.from({ length: total * 8 }, (_, i) => value + Math.floor(i / total)) };
    };
    const { texels, size, from } = packRooms([make([2, 1, 3], 10), make([3, 2, 2], 100)]);
    expect(size).toEqual([3, 4, 5]);
    expect(from).toEqual([0, 3]);
    const at = (x: number, y: number, z: number): number[] => [...texels.subarray((x + size[0] * (y + size[1] * z)) * 4).subarray(0, 4)];
    expect(at(1, 0, 2)).toEqual([10, 11, 12, 13]);
    expect(at(1, 2, 2)).toEqual([14, 15, 16, 17]);
    expect(at(2, 1, 3)).toEqual([100, 101, 102, 103]);
    expect(at(2, 3, 4)).toEqual([104, 105, 106, 107]);
  });
});

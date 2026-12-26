import { describe, expect, it } from 'vitest';
import { MOVERS, nearest } from '../../src/render/motion';

const car = (x: number, v = 5) => ({ x, y: 0, z: 0, yaw: 0, v, length: 4 });

describe('motion blur', () => {
  it('follows the closest vehicles that move', () => {
    const cars = [car(50), car(3), car(1, 0), car(400), ...Array.from({ length: 9 }, (_, i) => car(10 + i))];
    const found = nearest(cars, { x: 0, z: 0 });
    expect(found).toHaveLength(MOVERS);
    expect(found[0].x).toBe(3);
    expect(found.every((c) => c.v > 0 && c.x < 60)).toBe(true);
  });
});

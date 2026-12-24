import { Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { Mover, RUN_SPEED, WALK_SPEED } from '../../src/actors/mover';
import { moverIn, walk, worldWith } from './world';

describe('Mover', () => {
  it('reaches the authored walk and run speeds', () => {
    const m = moverIn(worldWith());
    walk(m, 2, 0, 1);
    expect(m.speed).toBeCloseTo(WALK_SPEED, 2);
    walk(m, 2, 0, 1, true);
    expect(m.speed).toBeCloseTo(RUN_SPEED, 2);
  });

  it('covers the same ground at 20 and 144 frames per second', () => {
    const run = (fps: number): number => {
      const m = moverIn(worldWith());
      for (let i = 0; i < fps * 3; i++) m.update(1 / fps, 0, 1, true);
      return m.position.z;
    };
    expect(Math.abs(run(20) - run(144))).toBeLessThan(0.1);
  });

  it('stops at a wall and reports no speed', () => {
    const m = moverIn(worldWith({ size: [10, 3, 0.3], at: [0, 1.5, 5] }));
    walk(m, 5, 0, 1, true);
    expect(m.position.z).toBeGreaterThan(4.4);
    expect(m.position.z).toBeLessThan(4.6);
    expect(m.speed).toBeLessThan(0.1);
  });

  it('slides along a wall that it meets at an angle', () => {
    const m = moverIn(worldWith({ size: [30, 3, 0.3], at: [0, 1.5, 2] }));
    walk(m, 4, 0.7, 0.7);
    expect(m.position.x).toBeGreaterThan(2.5);
    expect(m.position.z).toBeLessThan(1.6);
  });

  it('steps up 0.34 m but not 0.4 m', () => {
    const low = moverIn(worldWith({ size: [6, 0.34, 6], at: [0, 0.17, 5] }));
    walk(low, 4, 0, 1);
    expect(low.position.y).toBeCloseTo(0.34, 2);
    const high = moverIn(worldWith({ size: [6, 0.4, 6], at: [0, 0.2, 5] }));
    walk(high, 4, 0, 1, true);
    expect(high.position.y).toBeCloseTo(0, 2);
    expect(high.position.z).toBeLessThan(2);
  });

  it('climbs and descends stairs without leaving the ground', () => {
    const steps = Array.from({ length: 8 }, (_, i) => ({
      size: [4, 0.17 * (i + 1), 0.3] as [number, number, number],
      at: [0, 0.085 * (i + 1), 2 + i * 0.3] as [number, number, number],
    }));
    const m = moverIn(worldWith(...steps, { size: [4, 1.36, 3], at: [0, 0.68, 5.75] }));
    walk(m, 1.6, 0, 1, true);
    walk(m, 0.6, 0, 0);
    expect(m.position.y).toBeCloseTo(1.36, 2);
    let airborne = 0;
    for (let i = 0; i < 180; i++) {
      m.update(1 / 60, 0, -1, true);
      if (!m.grounded) airborne++;
    }
    expect(m.position.y).toBeCloseTo(0, 2);
    expect(airborne).toBe(0);
  });

  it('walks up a gentle ramp and is stopped by a steep one', () => {
    const gentle = moverIn(worldWith({ size: [6, 0.2, 14], at: [0, 1.2, 8], tilt: -0.3 }));
    walk(gentle, 3, 0, 1, true);
    expect(gentle.position.y).toBeGreaterThan(1);
    const steep = moverIn(worldWith({ size: [6, 0.2, 14], at: [0, 5, 6], tilt: -1.1 }));
    walk(steep, 3, 0, 1, true);
    expect(steep.position.y).toBeLessThan(0.4);
  });

  it('does not walk off the edge of the world', () => {
    const m = moverIn(worldWith(), 0, 0, 18);
    walk(m, 5, 0, 1, true);
    expect(m.position.z).toBeLessThanOrEqual(20.01);
    expect(m.position.y).toBeCloseTo(0, 2);
  });

  it('comes back when it falls out of the world', () => {
    let respawns = 0;
    const m = new Mover(worldWith(), new Vector3(1, 0, 1), () => respawns++);
    m.position.set(100, -3, 100);
    m.grounded = false;
    walk(m, 3, 0, 0);
    expect(respawns).toBe(1);
    expect(m.position.toArray()).toEqual([1, 0, 1]);
  });
});

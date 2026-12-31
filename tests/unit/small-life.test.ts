import { describe, expect, it } from 'vitest';
import { randomFrom } from '../../src/sound/random';
import { Flock, type Place, sparrowGeometry } from '../../src/world/birds';
import { FallingLeaves } from '../../src/world/drift';

const crowns: [number, number, number][] = [[30, 6, 0], [-28, 7, 12]];
const yard = { ground: () => 0, crowns };
const eye: Place = { x: 0, y: 0, z: 0 };
const run = (flock: Flock, seconds: number, visitor = eye, others: Place[] = [], awake = true, each: () => void = () => {}): void => {
  for (let t = 0; t < seconds; t += 1 / 60) {
    flock.move(1 / 60, visitor, others, awake);
    each();
  }
};
const settled = (): Flock => {
  const flock = new Flock(yard, randomFrom(4));
  run(flock, 25);
  return flock;
};

describe('sparrows', () => {
  it('come down near the visitor, and hop about there', () => {
    const flock = settled();
    const down = flock.birds.filter((b) => b.doing === 'stand' || b.doing === 'hop');
    expect(down.length).toBeGreaterThan(2);
    let highest = 0;
    let hops = 0;
    let pecks = 0;
    const before = new Set<unknown>();
    run(flock, 20, eye, [], true, () => {
      for (const b of flock.birds) {
        if (b.doing === 'hop' && !before.has(b)) hops++;
        if (b.doing === 'hop') before.add(b);
        else before.delete(b);
        if (b.peck > 0.9) pecks++;
        if (b.doing !== 'gone' && b.doing !== 'fly') highest = Math.max(highest, b.y);
        const d = Math.hypot(b.x, b.z);
        if (b.doing === 'stand') expect(d).toBeGreaterThan(3);
      }
    });
    expect(hops).toBeGreaterThan(10);
    expect(pecks).toBeGreaterThan(20);
    expect(highest).toBeGreaterThan(0.02);
    expect(highest).toBeLessThan(0.08);
  });

  it('all fly off when somebody comes close, and stay away for a while', () => {
    const flock = settled();
    const bird = flock.birds.find((b) => b.doing === 'stand') as Place;
    const walker = { x: bird.x + 1, y: 0, z: bird.z };
    run(flock, 1, eye, [walker]);
    expect(flock.birds.every((b) => b.doing === 'fly' || b.doing === 'gone')).toBe(true);
    run(flock, 1.5, eye, [walker]);
    expect(flock.birds.filter((b) => b.doing === 'fly').every((b) => b.y > 1)).toBe(true);
    run(flock, 13, eye, []);
    expect(flock.settled).toBe(false);
  });

  it('do not come at night or where the ground is not level', () => {
    const night = new Flock(yard, randomFrom(4));
    run(night, 30, eye, [], false);
    expect(night.settled).toBe(false);
    const slope = new Flock({ ground: () => null, crowns }, randomFrom(4));
    run(slope, 30);
    expect(slope.settled).toBe(false);
  });

  it('are as small as sparrows', () => {
    const shape = sparrowGeometry();
    shape.computeBoundingBox();
    const { min, max } = shape.boundingBox as NonNullable<typeof shape.boundingBox>;
    expect(max.z - min.z).toBeGreaterThan(0.13);
    expect(max.z - min.z).toBeLessThan(0.16);
    expect(min.y).toBeGreaterThan(-0.002);
    expect((shape.index?.count ?? 0) / 3).toBeLessThan(500);
  });
});

describe('falling leaves', () => {
  it('fall seldom, slowly, and end on the ground', () => {
    const fall = new FallingLeaves([[4, 6, 4]], () => 0, randomFrom(9));
    let landed = 0;
    let fastest = 0;
    const height = new Map<unknown, number>();
    for (let t = 0; t < 240; t += 1 / 30) {
      fall.move(1 / 30, eye, t);
      for (const leaf of fall.leaves) {
        const was = height.get(leaf);
        if (leaf.age > 0 && leaf.rest === 0 && was !== undefined && was > leaf.y) fastest = Math.max(fastest, (was - leaf.y) * 30);
        if (leaf.rest > 0 && leaf.rest < 0.02) landed++;
        height.set(leaf, leaf.y);
        if (leaf.age >= 0) expect(leaf.y).toBeGreaterThan(0);
      }
    }
    expect(landed).toBeGreaterThan(5);
    expect(landed).toBeLessThan(80);
    expect(fastest).toBeLessThan(1.6);
  });

  it('do not fall where no tree is near', () => {
    const fall = new FallingLeaves([[200, 6, 4]], () => 0, randomFrom(9));
    for (let t = 0; t < 60; t += 1 / 10) fall.move(1 / 10, eye, t);
    expect(fall.leaves.every((leaf) => leaf.age < 0)).toBe(true);
  });
});

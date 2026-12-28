import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { mingle } from '../../src/actors/mingle';
import { parseCampusData } from '../../src/core/campus-data';

const { events } = parseCampusData(JSON.parse(readFileSync('public/data/campus.json', 'utf8')));
const doubles = (people: (typeof events)[number]['people'], reach: number): number =>
  people.filter((p, i) => people.some((q, j) => i !== j && p.model === q.model && Math.hypot(p.position[0] - q.position[0], p.position[1] - q.position[1], p.position[2] - q.position[2]) < reach)).length;

describe('mingle', () => {
  it('keeps how many there are of each look, and the places', () => {
    for (const { people } of events) {
      const after = mingle(people);
      expect(after.map((p) => `${p.model}${p.tint}`).sort()).toEqual(people.map((p) => `${p.model}${p.tint}`).sort());
      expect(after.map((p) => [p.position, p.yaw, p.clips])).toEqual(people.map((p) => [p.position, p.yaw, p.clips]));
      expect(after.map((p) => p.model[0])).toEqual(people.map((p) => p.model[0]));
    }
  });

  it('seats nobody beside a double', () => {
    for (const { id, people } of events) {
      console.log(id, [0.8, 1, 1.3].map((r) => [doubles(people, r), doubles(mingle(people), r)].join('->')).join(' '));
      expect(doubles(mingle(people), 1), id).toBe(0);
    }
  });
});

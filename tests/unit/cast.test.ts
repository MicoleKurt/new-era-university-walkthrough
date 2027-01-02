import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { cast, headsFor, TONES } from '../../src/actors/cast';
import { mingle } from '../../src/actors/mingle';
import { parseCampusData } from '../../src/core/campus-data';

const { events } = parseCampusData(JSON.parse(readFileSync('public/data/campus.json', 'utf8')));

describe('cast', () => {
  it('gives everybody a head that fits, of the same sex and with a known tone', () => {
    for (const { people } of events)
      for (const p of cast(mingle(people))) {
        expect(headsFor(p.model).concat(p.model)).toContain(p.head);
        expect(TONES[p.head]).toBeDefined();
        expect(p.head[0]).toBe(p.model[0]);
      }
  });

  it('gives the same heads every time', () => {
    const { people } = events[0];
    expect(cast(people, 3)).toEqual(cast(people, 3));
  });

  it('gives glasses only to heads they were made for', () => {
    const all = events.flatMap(({ people }, n) => cast(mingle(people), n));
    const worn = all.filter((p) => p.glasses);
    expect(worn.length).toBeGreaterThan(0);
    for (const { head } of worn) expect(['f6', 'm4', 'm11']).toContain(head);
  });

  it('fills the hall with many faces, and nobody sits within two seats of the same one', () => {
    const hall = events.find(({ id }) => id === 'forum');
    const people = cast(mingle(hall?.people ?? []), 2);
    expect(new Set(people.map((p) => p.head)).size).toBeGreaterThan(18);
    const twins = people.filter((p, i) => people.some((q, j) => i !== j && p.head === q.head && Math.hypot(p.position[0] - q.position[0], p.position[2] - q.position[2]) < 1.3));
    expect(twins.length).toBe(0);
  });
});

import { describe, expect, it } from 'vitest';
import { converse, gather, live, loosenGroups, type Member, memberOf } from '../../src/actors/company';
import type { EventPerson } from '../../src/types';

const person = (x: number, z: number, yaw: number, more: Partial<EventPerson> = {}): EventPerson => ({ model: 'm3', position: [x, 0, z], yaw, clips: ['Idle', 'Talk'], acts: [], tint: null, ...more });
const chance = (seed: number) => () => {
  seed = (seed * 16807) % 2147483647;
  return seed / 2147483647;
};
const pair = (): Member[] => [person(0, 0, 0), person(0, 1, Math.PI), person(0, 9, 0)].map((p, i) => memberOf(p, chance(i * 77 + 5)));

describe('people who stand together', () => {
  it('are those who are close and face each other', () => {
    const [a, b, c] = pair();
    const groups = gather([a, b, c]);
    expect(groups).toHaveLength(1);
    expect(groups[0].members).toEqual([a, b]);
    expect(c.group).toBeNull();
  });

  it('talk one at a time, look at each other, and move without a jump', () => {
    const [a, b] = pair();
    const [group] = gather([a, b]);
    const spoken = new Set<Member>();
    let looked = 0;
    for (let t = 0; t < 120; t += 1 / 30) {
      converse(group, 1 / 30);
      for (const m of [a, b]) {
        const [turn, weight] = [m.look[0], m.weight];
        live(m, 1 / 30, null, () => 6);
        expect(Math.abs(m.look[0] - turn)).toBeLessThan(0.2);
        expect(Math.abs(m.weight - weight)).toBeLessThan(0.06);
        expect(m.weight).toBeGreaterThan(-0.05);
        expect(m.weight).toBeLessThan(1.05);
        if (m.speaks) spoken.add(m);
        if (Math.abs(m.look[0] + m.look[2]) < 0.15) looked++;
      }
      expect([a, b].filter((m) => m.speaks).length).toBeLessThan(2);
    }
    expect(spoken.size).toBe(2);
    expect(looked / (2 * 120 * 30)).toBeGreaterThan(0.4);
  });

  it('stay about where they were put, and players and people on chairs stay exactly there', () => {
    const people = [person(0, 0, 0), person(0, 1.2, Math.PI), person(4, 0, 0, { clips: ['Sit'] }), person(5, 0, 0, { acts: [[0, 'VolleyDig']] })];
    const before = people.map((p) => [...p.position]);
    loosenGroups(people);
    people.forEach((p, i) => expect(Math.hypot(p.position[0] - before[i][0], p.position[2] - before[i][2])).toBeLessThan(i < 2 ? 0.45 : 1e-9));
  });
});

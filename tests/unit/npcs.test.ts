import { Group, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import type { Character } from '../../src/actors/character';
import { NpcCrowd } from '../../src/actors/npcs';
import type { NpcSpec } from '../../src/types';
import type { CollisionWorld } from '../../src/world/collision';

const flat = { ground: () => ({ y: 0 }) } as unknown as CollisionWorld;
const person = (): Character => ({ root: new Group(), eachMesh: () => {}, update: () => {}, wave: () => {}, talk: () => undefined, regard: () => undefined, seenFrom: () => undefined, dispose: () => {} }) as unknown as Character;
const road: NpcSpec['path'] = [[0, 0, 0], [40, 0, 0], [40, 0, 2], [0, 0, 2]];
const walker = (more: Partial<NpcSpec> = {}): NpcSpec => ({ model: 'f2', path: road, speed: 1.3, tint: 0.5, yaw: 0, ...more });

describe('NpcCrowd', () => {
  const crowd = new NpcCrowd(flat);
  crowd.add([walker({ start: 5 }), walker({ with: { index: 0, left: 0.6, behind: 0.2 } })], person);
  const [lead, friend] = crowd.root.children;
  const run = (seconds: number, player: Vector3 | null = null): void => {
    for (let i = 0; i < seconds * 60; i++) crowd.update(1 / 60, player, new Vector3());
  };

  it('keeps friends side by side, also after many rounds', () => {
    run(5);
    // To the left of somebody who walks east lies the north.
    expect(friend.position.z - lead.position.z).toBeCloseTo(-0.6, 1);
    run(600);
    expect(friend.position.distanceTo(lead.position)).toBeLessThan(1.6);
  });
  it('stops the whole group when one of them greets', () => {
    const player = friend.position.clone().add(new Vector3(0, 0, 1));
    run(1.2, player);
    const before = lead.position.clone();
    run(0.5, player);
    expect(lead.position.distanceTo(before)).toBeLessThan(0.05);
  });
});

import { angleDelta, clamp, yawOf } from '../core/math';
import type { EventPerson, Vec3 } from '../types';
import { SEATS, STANCES } from './stances';

/*
 * People who stand together talk one after the other and look at whoever speaks. This decides who speaks, where everybody looks, on which leg
 * they stand and what their hands do. It knows nothing about pictures: event-crowd.ts draws what comes out.
 */

/** Who stands on both feet and has nothing better to do than to talk. */
const FREE = new Set(['Idle', 'Talk', 'Phone']);
/** People in a conversation stand no further apart than this. */
const HEARING = 2.1;
/** Who comes this close is looked at now and then. */
const NOTICE = 7.5;
const NECK = 0.95;
const WAIST = 0.6;
const SKIRTS = new Set(['f2', 'f3', 'f4', 'f5', 'f6']);
const BAGS = new Set(['f2', 'm2', 'm5']);
const SHORTS = new Set(['f8', 'm8', 'm9', 'm10', 'f11', 'f12']);
const TALKS = ['TalkRight', 'TalkLow', 'Talk'];

/** What one person looks like to the others. */
export interface Member {
  readonly at: Vec3;
  readonly yaw: number;
  readonly model: string;
  readonly clips: readonly string[];
  readonly random: () => number;
  group: Group | null;
  /** The ways to hold the hands that this person likes. */
  readonly rests: string[];
  /** Not busy with clapping, eating or a game, so this decides about the hands as well. */
  readonly free: boolean;
  /** Which way to stand, or null for people who sit or play. */
  readonly stance: (typeof STANCES)[number] | null;
  /** Where the feet are while sitting, or null to leave them where the clip has them. */
  readonly seat: (typeof SEATS)[number] | null;
  /** 0: the weight is on the left leg, 1: on the right one. */
  weight: number;
  /** To the left, down, and how far the shoulders turn along. */
  look: [number, number, number];
  speaks: boolean;
  clip: string;
  /** Seconds until this person thinks of something else to do with the hands. */
  left: number;
  /** What they look at: another person, the visitor, or a direction. */
  eyes: Member | 'visitor' | [number, number];
  eyesLeft: number;
  leg: number;
  legLeft: number;
  nod: number;
  /** Speeds of the head, down and of the shoulders. */
  readonly pace: [number, number, number];
  legPace: number;
  clock: number;
}

export interface Group {
  members: Member[];
  speaker: Member | null;
  left: number;
}

export interface Visitor {
  x: number;
  y: number;
  z: number;
}

const between = (random: () => number, from: number, to: number): number => from + random() * (to - from);
const oneOf = <T>(random: () => number, list: readonly T[]): T => list[Math.min(list.length - 1, Math.floor(random() * list.length))];

export function memberOf(p: EventPerson, random: () => number): Member {
  const first = p.clips[0];
  const stands = p.acts.length === 0 && FREE.has(first);
  const rests = [first === 'Sit' ? 'Sit' : 'Idle'];
  if (first === 'Sit') rests.push(...['SitLap', 'SitLap', 'SitFold', 'SitHalf'].filter(() => random() < 0.5));
  const seat = first !== 'Sit' || p.acts.length > 0 || random() < 0.22 ? null : SKIRTS.has(p.model) ? oneOf(random, ['SitTuck', 'SitClose', 'SitClose'] as const) : oneOf(random, SEATS);
  if (stands) {
    if (BAGS.has(p.model) && random() < 0.7) rests.push('Strap', 'Strap');
    if (SKIRTS.has(p.model) || random() < 0.35) rests.push('Clasp');
    // The shirts of the others are too wide for an arm across them.
    if ((SKIRTS.has(p.model) || p.model === 'f7') && random() < 0.5) rests.push('Across');
    if (!SKIRTS.has(p.model) && !SHORTS.has(p.model) && p.model !== 'm12' && p.model !== 'm11' && random() < 0.7) rests.push('Pocket');
  }
  // Below a skirt the knees stay together.
  const upright = stands || (p.acts.length === 0 && (first === 'Clap' || first === 'Cheer'));
  const stance = !upright ? null : SKIRTS.has(p.model) ? 'StandClose' : oneOf(random, STANCES);
  const leg = random() < 0.5 ? 0 : 1;
  return {
    at: p.position, yaw: p.yaw, model: p.model, clips: p.clips, random, group: null, rests, free: stands, stance, seat, weight: stance ? leg : 0.5, look: [0, 0, 0], speaks: false,
    clip: (stands && first !== 'Phone') || first === 'Sit' ? oneOf(random, rests) : first, left: random() * 9, eyes: [0, 0], eyesLeft: random() * 2, leg, legLeft: random() * 9, nod: 0, pace: [0, 0, 0], legPace: 0, clock: random() * 50,
  };
}

/** Who stands together and faces each other, however long the chain, but never more than six. */
export function gather(members: Member[]): Group[] {
  const groups: Group[] = [];
  const sees = (a: Member, b: Member): boolean => Math.abs(angleDelta(a.yaw, yawOf(b.at[0] - a.at[0], b.at[2] - a.at[2]))) < 1.75;
  for (const member of members) {
    if (!member.free || member.group) continue;
    const group: Group = { members: [member], speaker: null, left: member.random() * 2 };
    member.group = group;
    for (const one of group.members) {
      for (const other of members) {
        if (group.members.length >= 6) break;
        if (!other.free || other.group || Math.abs(one.at[1] - other.at[1]) > 0.8) continue;
        if (Math.hypot(one.at[0] - other.at[0], one.at[2] - other.at[2]) > HEARING || !sees(one, other) || !sees(other, one)) continue;
        other.group = group;
        group.members.push(other);
      }
    }
    if (group.members.length > 1) groups.push(group);
    else member.group = null;
  }
  return groups;
}

/** Nobody waits for the other to finish exactly, and sometimes nobody says anything. */
export function converse(group: Group, dt: number): void {
  group.left -= dt;
  if (group.left > 0) return;
  const { members, speaker } = group;
  const random = members[0].random;
  if (speaker) speaker.speaks = false;
  const others = members.filter((m) => m !== speaker && m.clip !== 'Phone' && m.clip !== 'Wave');
  const next = others.length === 0 || random() < 0.16 ? null : oneOf(random, others);
  group.speaker = next;
  group.left = next ? between(random, 2.5, 8.5) : between(random, 0.8, 2.6);
  if (!next) return;
  next.speaks = true;
  next.left = Math.min(next.left, between(random, 0.1, 0.9));
  // The others turn to whoever begins, one sooner than the other.
  for (const m of members) if (m !== next && m.eyes !== next) m.eyesLeft = Math.min(m.eyesLeft, between(m.random, 0.15, 1.1));
}

/** The next thing to do with the hands: its clip and for how long, `lasts` tells how long a clip is. */
function hands(m: Member, lasts: (clip: string) => number): void {
  const { random } = m;
  if (m.speaks) {
    // With the hands in the pocket or on the strap of the bag many keep them there while they speak.
    const still = (m.clip === 'Strap' || m.clip === 'Pocket' || m.clip === 'Across') && random() < 0.35;
    const pool = m.clip === 'Clasp' ? ['TalkFold'] : TALKS.filter((name) => name !== m.clip);
    const next = still ? m.clip : oneOf(random, pool);
    m.left = still ? between(random, 1.5, 3.5) : lasts(next) - 0.5;
    m.clip = next;
    return;
  }
  if (m.clips.includes('Phone') && m.clip !== 'Phone' && random() < (m.clips[0] === 'Phone' ? 0.75 : m.group ? 0.14 : 0.35)) {
    m.clip = 'Phone';
    m.left = between(random, 7, 22);
    return;
  }
  if (m.model[0] === 'f' && !SHORTS.has(m.model) && m.clip === 'Idle' && random() < 0.22) {
    m.clip = 'Hair';
    m.left = lasts('Hair') - 0.6;
    return;
  }
  // The guards greet people who pass.
  if (m.clips.includes('Wave') && random() < 0.3) {
    m.clip = 'Wave';
    m.left = lasts('Wave') - 0.4;
    return;
  }
  m.clip = oneOf(random, m.rests);
  m.left = between(random, 6, 20);
}

function watch(m: Member, visitor: number): void {
  const { random, group } = m;
  const roll = random();
  const away = (wide: number, down: number): void => {
    m.eyes = [(random() * 2 - 1) * wide, (random() - 0.35) * down];
  };
  if (m.clip === 'Phone') {
    if (roll < 0.72 || !group) {
      m.eyes = [between(random, -0.06, 0.06), 0.12];
      m.eyesLeft = between(random, 2.5, 8);
    } else {
      m.eyes = group.speaker && group.speaker !== m ? group.speaker : oneOf(random, group.members.filter((o) => o !== m));
      m.eyesLeft = between(random, 0.9, 2.2);
    }
    return;
  }
  if (visitor < NOTICE && m.eyes !== 'visitor' && roll < (visitor < 3 ? 0.6 : 0.2)) {
    m.eyes = 'visitor';
    m.eyesLeft = between(random, 0.9, visitor < 3 ? 3.2 : 1.9);
    return;
  }
  if (group) {
    const others = group.members.filter((o) => o !== m);
    if (m.speaks) {
      // Who thinks about the next word looks past the others.
      if (random() < 0.24) {
        away(0.9, 0.35);
        m.eyesLeft = between(random, 0.5, 1.4);
      } else {
        m.eyes = oneOf(random, others);
        m.eyesLeft = between(random, 1.1, 3.2);
      }
    } else if (group.speaker && random() < 0.74) {
      m.eyes = group.speaker;
      m.eyesLeft = between(random, 1.6, 5);
      if (random() < 0.5) m.nod = between(random, 0.7, 1.5);
    } else if (random() < 0.45) {
      m.eyes = oneOf(random, others);
      m.eyesLeft = between(random, 0.7, 2.2);
    } else {
      away(1.1, 0.5);
      m.eyesLeft = between(random, 0.7, 2.4);
    }
    return;
  }
  const seated = m.stance === null;
  if (random() < 0.6) away(seated ? 0.16 : 0.35, 0.22);
  else away(seated ? 0.6 : 1.15, 0.4);
  m.eyesLeft = between(random, 1.4, seated ? 7 : 5);
}

/** Moves `value` to `aim` like something with a weight. Returns the new value and its speed. */
function spring(value: number, speed: number, aim: number, rate: number, dt: number): [number, number] {
  const gap = value - aim;
  const push = (speed + rate * gap) * dt;
  const fall = Math.exp(-rate * dt);
  return [aim + (gap + push) * fall, (speed - rate * push) * fall];
}

/** One person moves on. `lasts`: how long a clip is. */
export function live(m: Member, dt: number, visitor: Visitor | null, lasts: (clip: string) => number): void {
  const { random, at, look, pace } = m;
  m.clock += dt;
  if (m.free) {
    m.left -= dt;
    if (m.left <= 0) hands(m, lasts);
  }
  if (m.stance) {
    m.legLeft -= dt;
    if (m.legLeft <= 0) {
      // Mostly on one leg, rarely on both.
      m.leg = random() < 0.2 ? 0.5 : m.leg > 0.5 ? between(random, 0, 0.12) : between(random, 0.88, 1);
      m.legLeft = between(random, 5, m.speaks ? 11 : 19);
    }
    [m.weight, m.legPace] = spring(m.weight, m.legPace, m.leg, 2.6, dt);
  }
  const far = visitor ? Math.hypot(visitor.x - at[0], visitor.z - at[2]) : Infinity;
  const behind = visitor && far < NOTICE ? Math.abs(angleDelta(m.yaw, yawOf(visitor.x - at[0], visitor.z - at[2]))) > 2 : true;
  m.eyesLeft -= dt;
  if (m.eyesLeft <= 0) watch(m, behind || !visitor || Math.abs(visitor.y - at[1]) > 2.5 ? Infinity : far);
  let [turn, down] = [0, 0];
  if (Array.isArray(m.eyes)) [turn, down] = m.eyes;
  else {
    const to = m.eyes === 'visitor' ? visitor && [visitor.x, visitor.y, visitor.z] : m.eyes.at;
    if (to) {
      turn = angleDelta(m.yaw, yawOf(to[0] - at[0], to[2] - at[2]));
      down = clamp((at[1] - to[1]) / Math.max(0.6, Math.hypot(to[0] - at[0], to[2] - at[2])), -0.4, 0.5);
    }
  }
  // Nods of who agrees, and small ones of who speaks.
  m.nod = Math.max(0, m.nod - dt);
  if (m.nod > 0) down += 0.09 * Math.max(0, Math.sin(m.nod * 11));
  if (m.speaks) down += 0.035 * Math.sin(m.clock * 5.1) * Math.sin(m.clock * 1.7) + 0.02;
  turn = clamp(turn, -NECK - WAIST, NECK + WAIST);
  const waist = clamp(turn * (m.stance ? 0.38 : 0.2), -WAIST, WAIST);
  [look[2], pace[2]] = spring(look[2], pace[2], waist, 4, dt);
  [look[0], pace[0]] = spring(look[0], pace[0], clamp(turn - look[2], -NECK, NECK), 9, dt);
  [look[1], pace[1]] = spring(look[1], pace[1], down, 9, dt);
}

/** People who are placed by a rule stand on the corners of it. This moves everybody a little and brings some closer together. */
export function loosenGroups(people: EventPerson[]): void {
  const members = people.map((p) => memberOf(p, () => 0.5));
  const chance = (p: Vec3, k: number): number => {
    const v = Math.sin(p[0] * 12.9898 + p[2] * 78.233 + k * 37.719) * 43758.5453;
    return v - Math.floor(v);
  };
  const place = new Map(members.map((m, i) => [m, i]));
  for (const { members: group } of gather(members)) {
    const n = group.length;
    const [x, z] = [0, 2].map((k) => group.reduce((sum, m) => sum + m.at[k], 0) / n);
    for (const m of group) {
      const p = people[place.get(m) ?? 0];
      const [px, py, pz] = p.position;
      const near = 0.88 + 0.22 * chance(p.position, 1);
      const angle = (chance(p.position, 2) - 0.5) * (n > 2 ? 0.75 : 0.5);
      const [dx, dz] = [(px - x) * near, (pz - z) * near];
      const next: Vec3 = [x + dx * Math.cos(angle) + dz * Math.sin(angle), py, z + dz * Math.cos(angle) - dx * Math.sin(angle)];
      // Hardly anybody faces the middle: feet point past the others.
      p.yaw += angle + (chance(p.position, 3) - 0.5) * 0.7;
      p.position = next;
    }
  }
}

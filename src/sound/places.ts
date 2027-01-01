import { randomFrom } from './random';
import type { CampusData, CampusEvent, Interior, Vec2, Vec3 } from '../types';

/** What a shoe lands on. */
export type Footing = 'concrete' | 'paver' | 'tile' | 'grass';
/** How a place sounds. `open` places have a roof but no walls, so the campus is heard as outside. */
export type RoomName = 'outside' | 'open' | 'court' | 'indoors' | 'gym' | 'hall' | 'library';

/** People who can be heard from one place. `size` counts them. */
export interface Company {
  kind: 'talk' | 'eat' | 'cook' | 'speaker' | 'crowd';
  at: Vec3;
  size: number;
  /** They whisper, as in a library. */
  hush?: boolean;
}

/** Something that sounds at a fixed moment of an event. */
export interface Cue {
  time: number;
  name: 'serve' | 'dig' | 'set' | 'bounce' | 'whistle' | 'clap' | 'cheer' | 'groan';
  at: Vec3;
  /** How many people do it. */
  size: number;
}

export interface Programme {
  id: string;
  period: number;
  cues: Cue[];
}

const inside = (x: number, z: number, ring: Vec2[]): boolean => {
  let odd = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ax, az] = ring[i];
    const [bx, bz] = ring[j];
    if (az > z !== bz > z && x < ((bx - ax) * (z - az)) / (bz - az) + ax) odd = !odd;
  }
  return odd;
};

interface Shape {
  ring: Vec2[];
  holes: Vec2[][];
  box: [number, number, number, number];
}

const shape = (ring: Vec2[], holes: Vec2[][] = []): Shape => {
  const xs = ring.map((p) => p[0]);
  const zs = ring.map((p) => p[1]);
  return { ring, holes, box: [Math.min(...xs), Math.min(...zs), Math.max(...xs), Math.max(...zs)] };
};
const covers = ({ ring, holes, box }: Shape, x: number, z: number): boolean =>
  x >= box[0] && z >= box[1] && x <= box[2] && z <= box[3] && inside(x, z, ring) && !holes.some((h) => inside(x, z, h));

const ROOFS_ONLY = /covered walk|covered link|gate|stage/i;
const FOOTING = { lawn: 'grass', road: 'concrete', lot: 'concrete', walk: 'paver' } as const;
/** Rooms like University Hall stand far below the campus. */
const UNDERGROUND = -40;

/** Tells what is underfoot and overhead, from the campus map. */
export class Ground {
  private readonly areas: { shape: Shape; footing: Footing }[];
  private readonly buildings: { shape: Shape; room: RoomName }[];

  constructor(
    map: CampusData['map'],
    private readonly interiors: Pick<Interior, 'name' | 'min' | 'max'>[] = [],
  ) {
    // Later shapes are drawn over earlier ones, so the last match counts.
    this.areas = map.areas.map((a) => ({ shape: shape(a.polygon, a.holes), footing: FOOTING[a.kind] })).reverse();
    this.buildings = map.buildings.map(({ name, polygon }) => ({
      shape: shape(polygon),
      room: ROOFS_ONLY.test(name) ? 'open' : /covered court/i.test(name) ? 'court' : 'indoors',
    }));
  }

  /** The room at a point. `interior`: its name, if that is known already. */
  room(x: number, y: number, z: number, interior: string | null = this.interior(x, y, z)): RoomName {
    if (interior) return /gym|recreation/i.test(interior) ? 'gym' : /library/i.test(interior) ? 'library' : /^university hall/i.test(interior) ? 'hall' : 'indoors';
    if (y < UNDERGROUND) return 'hall';
    return this.buildings.find((b) => covers(b.shape, x, z))?.room ?? 'outside';
  }

  private interior(x: number, y: number, z: number): string | null {
    return this.interiors.find(({ min, max }) => x > min[0] && x < max[0] && y > min[1] && y < max[1] && z > min[2] && z < max[2])?.name ?? null;
  }

  footing(x: number, z: number, room: RoomName): Footing {
    if (room === 'court') return 'concrete';
    if (room !== 'outside') return 'tile';
    return this.areas.find((a) => covers(a.shape, x, z))?.footing ?? 'concrete';
  }
}

const middle = (points: Vec3[]): Vec3 => {
  const sum = points.reduce<Vec3>((s, p) => [s[0] + p[0], s[1] + p[1], s[2] + p[2]], [0, 0, 0]);
  return [sum[0] / points.length, sum[1] / points.length, sum[2] / points.length];
};

/** Puts points that are close to each other into one group. */
export function gather(points: Vec3[], reach: number): Vec3[][] {
  const groups: Vec3[][] = [];
  for (const p of points) {
    const near = groups.filter((g) => g.some((q) => Math.hypot(p[0] - q[0], (p[1] - q[1]) * 2, p[2] - q[2]) < reach));
    const joined = [p, ...near.flat()];
    for (const g of near) groups.splice(groups.indexOf(g), 1);
    groups.push(joined);
  }
  return groups;
}

const MOUTH = 1.5;
const lift = ([x, y, z]: Vec3, by: number): Vec3 => [x, y + by, z];

/** Who can be heard at the events: groups that talk, tables, stalls, loudspeakers, audiences. */
export function companies(events: CampusEvent[]): Company[] {
  const out: Company[] = [];
  for (const { id, people } of events) {
    const doing = (test: RegExp): Vec3[] => people.filter((p) => test.test(p.clips.join(' '))).map((p) => p.position);
    const add = (kind: Company['kind'], points: Vec3[], reach: number, least = 1): void => {
      for (const g of gather(points, reach)) if (g.length >= least) out.push({ kind, at: lift(middle(g), kind === 'cook' ? 1 : MOUTH), size: g.length, ...(id === 'library' && { hush: true }) });
    };
    const eaters = doing(/\bEat\b/);
    const seated = doing(/\bSit(Talk|Clap)?\b/);
    add('eat', eaters, 4);
    add('cook', doing(/\bServe\b/), 5);
    add('speaker', doing(/\bSpeak\b/), 3);
    if (eaters.length === 0) add(seated.length > 12 ? 'crowd' : 'talk', seated, 5, 2);
    // Standing people who talk to each other stand within an arm's length or two.
    add('talk', people.filter((p) => p.clips[0] !== 'Sit' && p.clips.includes('Talk')).map((p) => p.position), 2.2, 2);
  }
  return out;
}

/** Seconds from the start of a volleyball movement until the hand meets the ball. */
const CONTACT = 1;
const HITS: Record<string, Cue['name']> = { VolleyServe: 'serve', VolleyDig: 'dig', VolleySet: 'set' };

/** Turns the plan of an event into the moments at which something is heard. */
export function programme(event: CampusEvent): Programme {
  const { id, period, people, ball } = event;
  const cues: Cue[] = [];
  const ballAt = (time: number): Vec3 | null => {
    const hit = ball.find(([t]) => Math.abs(t - time) < 0.02);
    return hit ? [hit[1], hit[2], hit[3]] : null;
  };
  for (const { acts, position } of people)
    for (const [start, clip] of acts) {
      const name = HITS[clip];
      const at = name && ballAt((start + CONTACT) % period);
      if (at) cues.push({ time: (start + CONTACT) % period, name, at, size: 1 });
      // Only the referee waves at a fixed moment of a game.
      if (clip === 'Wave' && ball.length > 0) cues.push({ time: start, name: 'whistle', at: lift(position, 1.6), size: 1 });
    }
  // Where the ball turns around at its lowest, nobody hits it: it bounces off the floor.
  const floor = Math.min(...ball.map((b) => b[2]));
  ball.forEach(([time, x, y, z], i) => {
    const rolls = i > 0 && time - ball[i - 1][0] < 0.35;
    if (y < floor + 0.03 && !rolls && !cues.some((c) => Math.abs(c.time - time) < 0.02)) cues.push({ time, name: 'bounce', at: [x, y, z], size: 1 });
  });
  // People do not clap one by one here. Everybody who starts within the same seconds is heard as one audience.
  for (const [clip, name] of [['Clap', 'clap'], ['Cheer', 'cheer']] as const) {
    const starts = people.flatMap((p) => p.acts.filter(([, c]) => c.endsWith(clip)).map(([time]) => ({ time, at: p.position }))).sort((a, b) => a.time - b.time);
    while (starts.length > 0) {
      const first = starts[0].time;
      const wave = starts.splice(0, starts.filter((s) => s.time < first + 3).length);
      cues.push({ time: first, name, at: lift(middle(wave.map((s) => s.at)), MOUTH), size: wave.length });
    }
  }
  // The ball is on the floor: half of them had hoped for the other team. The bounces after that are nobody's business.
  const down = cues.filter((c) => c.name === 'bounce').sort((a, b) => a.time - b.time)[0];
  const cheer = cues.find((c) => c.name === 'cheer');
  if (down && cheer) cues.push({ time: Math.min(period, down.time + 0.25), name: 'groan', at: cheer.at, size: Math.ceil(cheer.size / 2) });
  return { id, period, cues: cues.sort((a, b) => a.time - b.time) };
}

/** The cues between two readings of an event's clock, which starts again after `period`. */
export function due({ cues, period }: Programme, before: number, now: number): Cue[] {
  if (now >= before) return cues.filter(({ time }) => time > before && time <= now);
  // A long way back is a new start, a jump of the clock is not.
  return before - now > period / 2 ? cues.filter(({ time }) => time > before || time <= now) : [];
}

const TREES = /^(mango|narra|mahogany|talisay|mantaly|rain_tree|small_tree|airy_tree|mast_tree)/;

/** Crowns of trees, where birds sit and leaves rustle. */
export function crowns(instances: CampusData['instances']): Vec3[] {
  const seen = new Set<string>();
  const out: Vec3[] = [];
  const random = randomFrom(5);
  for (const [name, places] of Object.entries(instances)) {
    if (!TREES.test(name)) continue;
    for (const [x, y, z, , scale] of places) {
      const key = `${x.toFixed(1)},${z.toFixed(1)}`;
      if (seen.has(key)) continue; // A tree can consist of two parts.
      seen.add(key);
      out.push([x, y + (3.5 + random() * 3) * scale, z]);
    }
  }
  return out;
}

/** Central Avenue in front of the gate, as [x, z]. */
export const AVENUE: Vec2[] = [[-300, 190], [-140, 189], [20, 188], [170, 188]];

/** The point of a line that is closest to the visitor. */
export function nearestOn(line: Vec2[], x: number, z: number): Vec2 {
  let best: Vec2 = line[0];
  let closest = Infinity;
  for (let i = 0; i + 1 < line.length; i++) {
    const [ax, az] = line[i];
    const dx = line[i + 1][0] - ax;
    const dz = line[i + 1][1] - az;
    const t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)));
    const p: Vec2 = [ax + dx * t, az + dz * t];
    const d = Math.hypot(p[0] - x, p[1] - z);
    if (d < closest) [best, closest] = [p, d];
  }
  return best;
}

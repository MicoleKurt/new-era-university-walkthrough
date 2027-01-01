import type { ShotName } from './clips';
import type { Company, RoomName } from './places';
import type { CampusData, Vec3 } from '../types';

interface Point {
  x: number;
  y: number;
  z: number;
}

/** Somebody who walks about, as in actors/npcs.ts. */
export interface Passer {
  readonly speed: number;
  readonly speaks: boolean;
  readonly party: readonly unknown[];
  readonly character: { readonly stride: number; readonly root: { readonly position: Point } };
}

/** What `Life` needs to know at the moment. */
export interface Scene {
  ear: Point;
  room: RoomName;
  night: number;
  gust: number;
  rain: number;
  /** How wet the ground around is, 0 to 1. */
  wet: number;
  walkers: readonly Passer[];
  /** Where a bird has just taken off. */
  takeOff: Point | null;
}

/** Plays a short sound at a place: loudness, metres at which it has that loudness, and pitch. */
export type Play = (name: ShotName, at: Point, gain: number, reach: number, rate: number) => void;

const EARSHOT = 13;
const STEP_GAIN = 0.2;
/** Steps of others in a second, at most. A crowd becomes a murmur of its own. */
const STEPS_A_SECOND = 7;
const UNIT_RANGE = 13;
/** Hours of a school day pass within minutes here. Seconds until the first bell and between two. */
const FIRST_BELL = 75;
const BELLS: [number, number] = [240, 420];

/** Tents in the yards of the food court, from blender/b_unlad.py: middle and height of the cloth. */
export const TENTS: Vec3[] = [[-97, 7.4, 131], [-101.2, 7.4, 131], [-99.3, 7.2, 146.5], [-123.9, 7.1, 171.5], [-119.7, 6.9, 178.6]];

const metres = (a: Point, x: number, y: number, z: number): number => Math.hypot(a.x - x, a.y - y, a.z - z);

/** Every casing keeps its state for a whole visit: most run by day, fewer at night. */
export const unitRuns = (index: number, night: number): boolean => ((index * 7919) % 97) / 97 < (night > 0.5 ? 0.25 : 0.6);

/** The one of every second of `places` that runs and is nearest, as an index, or -1. `places` begin with x, y, z. */
export function nearestUnit(places: readonly number[][], ear: Point, night: number, range = UNIT_RANGE, not = -1): number {
  let best = -1;
  let least = range;
  for (let i = 0; i < places.length; i++) {
    if (i === not || !unitRuns(i, night)) continue;
    const [x, y, z] = places[i];
    const d = metres(ear, x, y, z);
    if (d < least) [best, least] = [i, d];
  }
  return best;
}

/**
 * Small sounds that belong to what one sees around: steps and laughter of others, flags, air conditioners, pages in the library, the
 * school bell, and animals of the neighbourhood. It decides when and where. The sound itself is played by `play`.
 */
export class Life {
  /** Places of window air conditioners and of doors, as in data/fittings.json. Empty until that has arrived. */
  units: readonly number[][] = [];
  doors: readonly number[][] = [];
  /** The nearest two that run, or -1. */
  readonly running: [number, number] = [-1, -1];

  private readonly flags: Point[];
  private readonly tables: Point[];
  private readonly talkers: Company[];
  private readonly mixer: Point | null;
  private readonly bells: Point[];
  private readonly last = new WeakMap<Passer, number>();
  private budget = 0;
  private sinceWing = 1;
  private plan = 0;
  private nextFlap = 1;
  private nextDrop = 1;
  private nextLaugh = 6;
  private nextPage = 2;
  private nextMixer = 9;
  private nextBell = FIRST_BELL;
  private nextAnimal = 20;
  private nextDoor = 14;

  constructor(
    data: Pick<CampusData, 'instances' | 'events' | 'map'>,
    companies: readonly Company[],
    private readonly random: () => number,
    private readonly play: Play,
  ) {
    const point = ([x, y, z]: readonly [number, number, number, ...unknown[]], up = 0): Point => ({ x, y: y + up, z });
    this.flags = ['flag_ph', 'flag_neu'].flatMap((name) => (data.instances[name] ?? []).map((p) => point(p, 6.5)));
    this.tables = (data.events.find((e) => e.id === 'library')?.people ?? []).filter((p) => p.clips.some((c) => c.startsWith('Sit'))).map((p) => point(p.position, 0.8));
    this.talkers = companies.filter((c) => c.kind === 'talk' && !c.hush);
    const cooks = companies.filter((c) => c.kind === 'cook');
    // One stall sells shakes. Nobody knows which, so it is one in the middle of the yard.
    this.mixer = cooks.length > 2 ? point(cooks[Math.floor(cooks.length / 2)].at) : null;
    this.bells = data.map.buildings.filter((b) => /Building B$|^Main Building/.test(b.name)).map(({ polygon }) => ({
      x: polygon.reduce((s, p) => s + p[0], 0) / polygon.length,
      y: 7,
      z: polygon.reduce((s, p) => s + p[1], 0) / polygon.length,
    }));
  }

  update(dt: number, scene: Scene): void {
    this.passers(dt, scene);
    this.sinceWing += dt;
    if (scene.takeOff && this.sinceWing > 0.07) {
      this.sinceWing = 0;
      this.play('wings', scene.takeOff, 0.5, 2.5, this.vary(0.15));
    }
    this.plan -= dt;
    if (this.plan > 0) return;
    const passed = 0.1 - this.plan;
    this.plan = 0.1;
    if (scene.room === 'hall') return; // Nothing of all this is heard in University Hall.
    this.air(passed, scene);
    this.people(passed, scene);
    this.neighbours(passed, scene);
  }

  /** Steps of those who pass close by, softly, each at the moment the foot lands. */
  private passers(dt: number, { walkers, ear, wet }: Scene): void {
    this.budget = Math.min(2, this.budget + dt * STEPS_A_SECOND);
    for (let i = 0; i < walkers.length; i++) {
      const who = walkers[i];
      if (!who) continue; // Some are still on their way.
      const { position } = who.character.root;
      const dx = position.x - ear.x;
      const dz = position.z - ear.z;
      if (dx * dx + dz * dz > EARSHOT * EARSHOT || Math.abs(position.y - ear.y + 1.6) > 3) continue;
      const half = Math.floor(who.character.stride * 2) % 2;
      const before = this.last.get(who);
      this.last.set(who, half);
      if (before === undefined || before === half || who.speed < 0.35 || this.budget < 1) continue;
      this.budget -= 1;
      this.play(wet > 0.5 ? 'wet' : 'concrete', position, STEP_GAIN * (0.7 + this.random() * 0.5), 1.8, this.vary(0.12));
    }
  }

  /** What the wind and the machines on the walls do. */
  private air(passed: number, { ear, gust, night }: Scene): void {
    const { running, units } = this;
    running[0] = nearestUnit(units, ear, night);
    running[1] = running[0] < 0 ? -1 : nearestUnit(units, ear, night, UNIT_RANGE, running[0]);
    this.nextDrop -= passed;
    if (this.nextDrop <= 0) {
      this.nextDrop = 0.6 + this.random() * 2.4;
      if (running[0] >= 0) {
        const [x, , z] = units[running[0]];
        this.play('drop', { x, y: ear.y - 1.5, z }, 0.2, 1.4, this.vary(0.15));
      }
    }
    this.nextFlap -= passed * (0.25 + gust);
    if (this.nextFlap > 0) return;
    this.nextFlap = 0.15 + this.random() * 0.8;
    for (const flag of this.flags) if (gust > 0.25 && this.random() < 0.7) this.play('flap', flag, 0.5 * Math.min(1, gust), 5, this.vary(0.2));
  }

  private people(passed: number, { ear, room, night }: Scene): void {
    this.nextLaugh -= passed;
    if (this.nextLaugh <= 0) {
      const who = this.near(this.talkers, ear, 22);
      this.nextLaugh = who ? 9 + this.random() * 22 : 2;
      if (who) this.play('laugh', { x: who.at[0], y: who.at[1], z: who.at[2] }, 0.3, 2.6, this.vary(0.1));
    }
    this.nextPage -= passed;
    if (this.nextPage <= 0) {
      this.nextPage = 1.8 + this.random() * 5;
      if (room === 'library' && this.tables.length > 0) this.play(this.random() < 0.88 ? 'page' : 'chair', this.tables[Math.floor(this.random() * this.tables.length)], 0.2, 3, this.vary(0.12));
    }
    this.nextMixer -= passed;
    if (this.nextMixer <= 0) {
      this.nextMixer = 25 + this.random() * 30;
      const { mixer } = this;
      if (mixer && metres(ear, mixer.x, mixer.y, mixer.z) < 45) this.play('blender', mixer, 0.3, 3, this.vary(0.05));
      else this.nextMixer = 4;
    }
    this.nextDoor -= passed;
    if (this.nextDoor > 0) return;
    this.nextDoor = (room === 'outside' ? 30 : 16) * (0.6 + this.random()) * (1 + night);
    // A few tries are enough: a door that is not near is not missed.
    for (let i = 0; i < 12 && this.doors.length > 0; i++) {
      const [x, y, z] = this.doors[Math.floor(this.random() * this.doors.length)];
      const d = metres(ear, x, y, z);
      if (d < 6 || d > 32 || Math.abs(y - ear.y) > 5) continue;
      this.play('door', { x, y: y + 1, z }, 0.3, 4, this.vary(0.08));
      break;
    }
  }

  /** What comes from further away. */
  private neighbours(passed: number, { ear, night, rain }: Scene): void {
    this.nextBell -= passed;
    if (this.nextBell <= 0) {
      this.nextBell = BELLS[0] + this.random() * (BELLS[1] - BELLS[0]);
      if (night < 0.3) for (const at of this.bells) this.play('bell', at, 0.34, 22, 1);
    }
    this.nextAnimal -= passed;
    if (this.nextAnimal > 0) return;
    this.nextAnimal = (28 + this.random() * 60) / (1 + night);
    if (rain > 0.5) return;
    const turn = this.random() * Math.PI * 2;
    const far = 60 + this.random() * 50;
    const rooster = night < 0.5 && this.random() < 0.4;
    this.play(rooster ? 'rooster' : 'dog', { x: ear.x + Math.sin(turn) * far, y: 3, z: ear.z + Math.cos(turn) * far }, 0.5, 14, this.vary(0.08));
  }

  private near(list: readonly Company[], ear: Point, range: number): Company | null {
    let found: Company | null = null;
    let least = range;
    for (const c of list) {
      // Not always the nearest one.
      const d = metres(ear, ...c.at) * (0.6 + this.random() * 0.8);
      if (d < least) [found, least] = [c, d];
    }
    return found;
  }

  private vary(by: number): number {
    return 1 + (this.random() * 2 - 1) * by;
  }
}

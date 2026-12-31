import {
  AdditiveBlending, BatchedMesh, Box3, BufferAttribute, BufferGeometry, type Camera, Color, DataTexture, Euler, Frustum, Group, LinearFilter, type Material, Matrix4, Mesh, MeshBasicMaterial,
  MeshStandardMaterial, type Object3D, PlaneGeometry, Quaternion, RGBAFormat, Vector3,
} from 'three';
import { clamp } from '../core/math';
import { isMesh, materialsOf } from './scene-utils';

/* Vehicles that drive about. They keep the same rules as blender/traffic.py, which also writes their roads into campus.json. */

export interface TrafficKind {
  /** Length, width, height, front and rear axle before the middle, half track, wheel radius. */
  size: [number, number, number, number, number, number, number];
  share: number;
  pull: number;
  pace: number;
  /** Colour, how metallic, and how often. */
  paint: [string, number, number][];
}
export interface TrafficRoute {
  id: string;
  /** x, y, z and the speed that the place allows, in m/s. */
  points: [number, number, number, number, number?][];
  /** Mean seconds between two vehicles. */
  every: number;
  /** The lane next to it, and on which side the line between them is: 1 right, -1 left. */
  beside?: string;
  line?: number;
  /** Kinds that come this way. Everybody when it is missing. */
  who?: string[];
  stops?: { at: number; share: number; wait: [number, number]; who?: string[]; aside: number }[];
  /** Before `at`, whoever drives on `to` between the two distances goes first. `way`: metres from there until the other road is free again. */
  give?: { at: number; to: string; span: [number, number]; way: number }[];
}
export interface TrafficData {
  model: string;
  kinds: Record<string, TrafficKind>;
  routes: TrafficRoute[];
}

/** Somebody on foot: where they are and how they move. */
export interface Walker {
  x: number;
  y: number;
  z: number;
  vx: number;
  vz: number;
}

/** Seconds between two decisions of a driver. */
const RATE = 0.1;
/** Metres between two standing cars, and seconds behind the next one. */
const GAP = 1.9;
const AHEAD = 1.15;
const SIDE_ROOM = 0.35;
const BRAKE = 7;
/** Vehicles are drawn in full up to here, and at all up to there. */
const FULL = 42;
/** Up to here they have real lamps, rims and a cabin behind the glass, where the file brings them. */
const CLOSE = 22;
const SIGHT = 420;
/** Passengers are drawn up to here, and at most so many people at once. Whoever rides or drives in the open shows as far as the vehicle. */
const PASSENGERS = 130;
const MAX_PEOPLE = 240;
/** Shirts of people who are not in uniform. */
const SHIRTS = ['#e9e7e1', '#2f4a63', '#7c2f30', '#33383d', '#59704f', '#c9a13f', '#8fa3b3', '#b4573a', '#54476a', '#d8c9ae', '#1f6a68', '#a7a39b'];
const MAX_VEHICLES = 90;
/** How metallic a metallic paint is, as in vehicles.py. */
const METAL = 0.35;
const UP = new Vector3(0, 1, 0);

interface Road {
  id: string;
  n: number;
  x: Float32Array;
  y: Float32Array;
  z: Float32Array;
  v: Float32Array;
  /** How much the road rises towards the driver's left, metres per metre. */
  tilt: Float32Array;
  spec: TrafficRoute;
  beside: Road | null;
  line: number;
  give: { at: number; to: Road; span: [number, number]; way: number }[];
  due: number;
}

function road(spec: TrafficRoute): Road {
  const { points } = spec;
  let total = 0;
  const starts = points.map((p, i) => (i === 0 ? 0 : (total += Math.hypot(p[0] - points[i - 1][0], p[2] - points[i - 1][2]))));
  const n = Math.floor(total) + 1;
  const out: Road = {
    id: spec.id, n, x: new Float32Array(n), y: new Float32Array(n), z: new Float32Array(n), v: new Float32Array(n), tilt: new Float32Array(n), spec, beside: null, line: spec.line ?? 0, give: [], due: 0,
  };
  let i = 0;
  for (let s = 0; s < n; s++) {
    while (i < points.length - 2 && starts[i + 1] <= s) i++;
    const t = (s - starts[i]) / Math.max(1e-6, starts[i + 1] - starts[i]);
    const [a, b] = [points[i], points[i + 1]];
    out.x[s] = a[0] + (b[0] - a[0]) * t;
    out.y[s] = a[1] + (b[1] - a[1]) * t;
    out.z[s] = a[2] + (b[2] - a[2]) * t;
    out.v[s] = a[3] + (b[3] - a[3]) * t;
    out.tilt[s] = (a[4] ?? 0) * (1 - t) + (b[4] ?? 0) * t;
  }
  return out;
}

export class Vehicle {
  v: number;
  /** Pull in m/s2, distance the wheels have turned, metres to the right of the lane's middle. */
  a = 0;
  turned = 0;
  side = 0;
  home = 0;
  x = 0;
  y = 0;
  z = 0;
  yaw = 0;
  climb = 0;
  roll = 0;
  /** How much more than the body the road leans under the front and the rear axle. The wheels follow it, as on springs. */
  frontLean = 0;
  rearLean = 0;
  steer = 0;
  /** Seconds it has been standing, and seconds until its driver thinks of changing lanes. */
  idle = 0;
  calm: number;
  /** Which way it blinks: 1 left, -1 right, 0 not at all. */
  blink = 0;
  body: Float32Array;
  stops: { at: number; seconds: number; aside: number }[] = [];
  aim = 0;
  /** Seconds since the driver last decided something. */
  late: number;
  /** Nose down, and its speed; lean to the side. */
  nod = 0;
  nodding = 0;
  lean = 0;
  readonly pace: number;
  readonly moto: boolean;
  readonly length: number;
  readonly width: number;

  constructor(readonly name: string, readonly kind: TrafficKind, readonly look: number, readonly paint: number, public road: Road, public at: number, random: () => number) {
    [this.length, this.width] = kind.size;
    this.pace = kind.pace * (0.93 + random() * 0.15);
    this.moto = name === 'motorcycle';
    this.v = road.v[Math.min(road.n - 1, Math.floor(at))] * this.pace;
    if (this.moto && road.line) this.home = this.side = this.aim = road.line * (random() < 0.6 ? 1.6 : -0.9);
    this.calm = 2 + random() * 6;
    this.late = random() * RATE;
    const parts = Math.max(2, Math.ceil(this.length / 2)) + 1;
    this.body = new Float32Array(parts * 2);
    for (const s of road.spec.stops ?? []) {
      if (s.at > at + 25 && (!s.who || s.who.includes(name)) && random() < s.share) this.stops.push({ at: s.at, aside: s.aside, seconds: s.wait[0] + random() * (s.wait[1] - s.wait[0]) });
    }
    this.settle();
  }

  /** Puts both axles on the road. */
  settle(): void {
    const [, , , front, rear] = this.kind.size;
    spot(this.road, this.at + front, this.side, A);
    spot(this.road, this.at + rear, this.side, B);
    const base = front - rear;
    this.yaw = Math.atan2(A.x - B.x, A.z - B.z);
    const t = -rear / base;
    this.x = B.x + (A.x - B.x) * t;
    this.y = B.y + (A.y - B.y) * t;
    this.z = B.z + (A.z - B.z) * t;
    this.climb = Math.atan2(A.y - B.y, base);
    const tilt = B.tilt + (A.tilt - B.tilt) * t;
    this.roll = Math.atan(tilt);
    this.frontLean = A.tilt - tilt;
    this.rearLean = B.tilt - tilt;
    this.steer = Math.atan2(Math.sin(A.yaw - this.yaw), Math.cos(A.yaw - this.yaw));
    const s = Math.sin(this.yaw);
    const c = Math.cos(this.yaw);
    const n = this.body.length / 2;
    for (let i = 0; i < n; i++) {
      const d = (i / (n - 1) - 0.5) * this.length;
      this.body[i * 2] = this.x + s * d;
      this.body[i * 2 + 1] = this.z + c * d;
    }
  }
}

interface Spot {
  x: number;
  y: number;
  z: number;
  yaw: number;
  tilt: number;
}
const A: Spot = { x: 0, y: 0, z: 0, yaw: 0, tilt: 0 };
const B: Spot = { x: 0, y: 0, z: 0, yaw: 0, tilt: 0 };

/** A place on a road, moved to the right by `side`. */
function spot(r: Road, at: number, side: number, out: Spot): void {
  const s = clamp(at, 0, r.n - 1.001);
  const i = Math.floor(s);
  const f = s - i;
  let u = r.x[i + 1] - r.x[i];
  let w = r.z[i + 1] - r.z[i];
  const n = Math.hypot(u, w) || 1;
  u /= n;
  w /= n;
  out.x = r.x[i] + (r.x[i + 1] - r.x[i]) * f - w * side;
  out.tilt = r.tilt[i] + (r.tilt[i + 1] - r.tilt[i]) * f;
  out.y = r.y[i] + (r.y[i + 1] - r.y[i]) * f - out.tilt * side;
  out.z = r.z[i] + (r.z[i + 1] - r.z[i]) * f + u * side;
  out.yaw = Math.atan2(u, w);
}

const found = { at: 0, side: 0 };
/** Nearest place of a road between two distances, left in `found`. False when it lies beyond them. */
function place(r: Road, x: number, z: number, from: number, to: number): boolean {
  const a = Math.max(0, Math.floor(from));
  const b = Math.min(r.n - 1, Math.floor(to));
  if (b - a < 2) return false;
  let best = Infinity;
  let i = a;
  for (let k = a; k < b; k++) {
    const d = (r.x[k] - x) ** 2 + (r.z[k] - z) ** 2;
    if (d >= best) continue;
    best = d;
    i = k;
  }
  if (i === a || i === b - 1) return false;
  let u = r.x[i + 1] - r.x[i - 1];
  let w = r.z[i + 1] - r.z[i - 1];
  const n = Math.hypot(u, w) || 1;
  u /= n;
  w /= n;
  const dx = x - r.x[i];
  const dz = z - r.z[i];
  found.at = i + dx * u + dz * w;
  found.side = dz * u - dx * w;
  return true;
}

const smooth = (t: number): number => {
  const x = clamp(t, 0, 1);
  return x * x * (3 - 2 * x);
};

/** Who drives where. Knows nothing about drawing, so that it can be tested alone. */
export class Drivers {
  readonly vehicles: Vehicle[] = [];
  walkers: Walker[] = [];
  private readonly roads: Road[];
  private readonly random: () => number;
  private readonly free = { gap: 0, speed: 0 };

  /** `share` makes the roads emptier, `looks` says how many variants a kind has. */
  constructor(private readonly data: TrafficData, private readonly share = 1, seed = 7, private readonly looks: (kind: string) => number = () => 1) {
    this.random = randomFrom(seed);
    this.roads = data.routes.map(road);
    const byName = new Map(this.roads.map((r) => [r.id, r]));
    for (const r of this.roads) {
      r.beside = byName.get(r.spec.beside ?? '') ?? null;
      for (const g of r.spec.give ?? []) {
        const to = byName.get(g.to);
        if (to) r.give.push({ at: g.at, to, span: g.span, way: g.way });
      }
    }
    // The road is already full when somebody looks.
    for (const r of this.roads) {
      for (let s = r.n - 20; s > 10; s -= r.beside ? Math.max(14, this.pause(r) * 10.5) : Math.max(200, this.pause(r) * 10)) {
        const i = Math.floor(s);
        if ((r.beside || s < 380) && !this.vehicles.some((c) => Math.hypot(c.x - r.x[i], c.z - r.z[i]) < 13)) this.enter(r, s);
      }
      r.due = this.pause(r);
    }
  }

  move(dt: number): void {
    // Everybody decides ten times a second, each at another moment, which spreads the work over the frames.
    for (const c of this.vehicles) {
      c.late += dt;
      if (c.late < RATE - 1e-6) continue;
      c.late = Math.min(c.late - RATE, RATE);
      this.think(c);
    }
    for (let i = this.vehicles.length - 1; i >= 0; i--) {
      const c = this.vehicles[i];
      const v = Math.max(0, c.v + c.a * dt);
      const d = ((c.v + v) / 2) * dt;
      c.v = v < 0.03 && c.a <= 0 ? 0 : v;
      c.at += d;
      c.turned += d;
      const step = (c.aim - c.side) * Math.min(1, dt * 1.4) * Math.min(1, c.v / 3);
      c.side += clamp(step, -1.3 * dt, 1.3 * dt);
      c.idle = c.v > 0.3 ? 0 : c.idle + dt;
      const before = c.yaw;
      c.settle();
      this.sway(c, dt, dt > 0 ? Math.atan2(Math.sin(c.yaw - before), Math.cos(c.yaw - before)) / dt : 0);
      if (c.at > c.road.n - c.length / 2 - 2) this.vehicles.splice(i, 1);
    }
    for (const r of this.roads) {
      r.due -= dt;
      if (r.due > 0 || this.vehicles.length >= MAX_VEHICLES || this.vehicles.some((c) => Math.hypot(c.x - r.x[4], c.z - r.z[4]) < c.length / 2 + 9)) continue;
      this.enter(r, 3.5);
      r.due = this.pause(r);
    }
  }

  /** The body on its springs: down in front when braking, outwards in a bend. */
  private sway(c: Vehicle, dt: number, turning: number): void {
    const soft = c.moto ? 0.004 : 0.0075;
    const steps = Math.max(1, Math.ceil(dt / 0.02));
    const h = dt / steps;
    for (let k = 0; k < steps; k++) {
      c.nodding += ((-c.a * soft - c.nod) * 95 - c.nodding * 6.5) * h;
      c.nod += c.nodding * h;
    }
    // A motorcycle leans into the bend, a car the other way.
    const lean = c.moto ? clamp(-Math.atan((c.v * turning) / 9.81), -0.45, 0.45) : clamp(c.v * turning * 0.011, -0.04, 0.04);
    c.lean += (lean - c.lean) * Math.min(1, dt * 5);
  }

  private pause(r: Road): number {
    return 1.8 - Math.log(1 - this.random() * 0.999) * Math.max(0.1, r.spec.every / this.share - 1.8);
  }

  private enter(r: Road, at: number): void {
    const names = Object.keys(this.data.kinds).filter((k) => !r.spec.who || r.spec.who.includes(k));
    const name = names[this.pick(names.map((k) => this.data.kinds[k].share))];
    const kind = this.data.kinds[name];
    this.vehicles.push(new Vehicle(name, kind, Math.floor(this.random() * this.looks(name)), this.pick(kind.paint.map((p) => p[2])), r, at, this.random));
  }

  private pick(weights: number[]): number {
    let t = this.random() * weights.reduce((a, b) => a + b, 0);
    for (let i = 0; i < weights.length; i++) if ((t -= weights[i]) < 0) return i;
    return weights.length - 1;
  }

  /** Free metres before a vehicle on a road, and how fast what limits them moves away. */
  private look(c: Vehicle, r: Road, at: number, side: number): { gap: number; speed: number } {
    const reach = 14 + c.v * 3.2 + c.length / 2;
    let gap = Infinity;
    let speed = 0;
    for (const o of this.vehicles) {
      if (o === c || Math.abs(o.x - c.x) > reach + 8 || Math.abs(o.z - c.z) > reach + 8) continue;
      if (!place(r, o.x, o.z, at - 4, at + reach) || found.at < at + 0.3) continue;
      const wide = (c.width + o.width) / 2 + (c.moto || o.moto ? 0.18 : SIDE_ROOM);
      for (let i = 0; i < o.body.length; i += 2) {
        if (!place(r, o.body[i], o.body[i + 1], at - 2, at + reach) || found.at <= at || Math.abs(found.side - side) >= wide) continue;
        const d = found.at - at - c.length / 2;
        if (d >= gap) continue;
        gap = d;
        const k = clamp(Math.floor(found.at), 0, r.n - 2);
        speed = o.v * Math.cos(o.yaw - Math.atan2(r.x[k + 1] - r.x[k], r.z[k + 1] - r.z[k]));
      }
    }
    for (const w of this.walkers) {
      if (Math.abs(w.x - c.x) > reach || Math.abs(w.z - c.z) > reach || Math.abs(w.y - c.y) > 3) continue;
      const ahead = w.vx !== 0 || w.vz !== 0 ? 4 : 1;
      for (let i = 0; i < ahead; i++) {
        const t = i * 0.8;
        if (!place(r, w.x + w.vx * t, w.z + w.vz * t, at - 2, at + reach) || found.at < at + c.length / 2 - 0.5) continue;
        if (Math.abs(found.side - side) > c.width / 2 + (i === 0 ? 0.6 : 0.3)) continue;
        const d = found.at - at - c.length / 2 - 0.9;
        if (d < gap) {
          gap = d;
          speed = 0;
        }
      }
    }
    this.free.gap = gap;
    this.free.speed = Math.max(0, speed);
    return this.free;
  }

  /** Intelligent driver model (Treiber, Hennecke, Helbing 2000). */
  private pull(c: Vehicle, gap: number, speed: number, want: number): number {
    const { pull } = c.kind;
    const free = 1 - (c.v / Math.max(want, 0.1)) ** 4;
    if (gap === Infinity) return pull * Math.max(free, -1.5);
    const wish = GAP * (c.moto ? 0.7 : 1) + Math.max(0, c.v * AHEAD + (c.v * (c.v - speed)) / (2 * Math.sqrt(pull * 2)));
    return Math.max(pull * Math.min(free, 1 - (wish / Math.max(gap, 0.1)) ** 2), -BRAKE);
  }

  private think(c: Vehicle): void {
    const r = c.road;
    const want = r.v[clamp(Math.floor(c.at), 0, r.n - 1)] * c.pace;
    const front = c.at + c.length / 2;
    const { gap, speed } = this.look(c, r, c.at, c.side);
    let a = this.pull(c, gap, speed, want);
    let aside = c.home;
    // A line is kept like a standing car. Motorcycles come closer to both.
    const room = GAP * (c.moto ? 0.7 : 1);
    const stop = c.stops[0];
    if (stop) {
      const left = stop.at - front;
      if (left < 30 && stop.aside) aside = stop.aside * smooth((30 - left) / 22);
      if (left < 45) a = Math.min(a, this.pull(c, Math.max(left, 0.05) + room - 0.2, 0, want));
      if (left < 1.2 && c.v < 0.15) {
        stop.seconds -= RATE;
        if (stop.seconds <= 0) c.stops.shift();
      } else if (left < -2) c.stops.shift();
    }
    for (const g of r.give) {
      const left = g.at - front;
      if (left <= -0.8 || left >= 28) continue;
      // Metres until the tail is out of the way, and the seconds that takes from the present speed.
      const d = Math.max(left, 0) + g.way + c.length + 1;
      const pull = c.kind.pull * 0.8;
      const clear = 1.4 + Math.min(d / Math.max(2.5, c.v), (Math.sqrt(c.v ** 2 + 2 * pull * d) - c.v) / pull);
      const taken = this.vehicles.some(
        (o) => o !== c && o.road === g.to && o.at > g.span[0] - Math.max(o.v, 1) * clear - o.length / 2 - 2 && o.at < g.span[1] + o.length / 2 + 0.5 && !(o.v < 0.2 && (o.at < g.span[0] - 6 || (o.idle > 8 && c.idle > o.idle))), // when both stand still, whoever waits longer goes first
      );
      if (taken) a = Math.min(a, this.pull(c, Math.max(left, 0.05) + room - 0.4, 0, want));
    }
    c.calm -= RATE;
    if (r.beside && c.calm < 0 && !stop && c.v < want * 0.75 && gap < 30 && (c.v > 1.5 || gap > 6) && c.at > 30 && c.at < r.n - 60) this.change(c, a, want);
    c.aim = this.taken(c, aside) ? c.side : aside;
    c.a += (Math.max(a, -BRAKE) - c.a) * 0.55;
    c.blink = this.signal(c, stop !== undefined && stop.at - front < 28 && stop.aside > 0);
  }

  /** Blinks before bends that leave the street, while changing lanes and at a stop. */
  private signal(c: Vehicle, stopping: boolean): number {
    if (stopping) return -1;
    if (c.road.beside) return Math.abs(c.aim - c.side) > 1 ? Math.sign(c.side - c.aim) : 0;
    const i = clamp(Math.floor(c.at), 0, c.road.n - 2);
    const k = Math.min(c.road.n - 2, i + 9 + Math.floor(c.v * 2.5));
    const course = (j: number): number => Math.atan2(c.road.x[j + 1] - c.road.x[j], c.road.z[j + 1] - c.road.z[j]);
    const d = course(k) - course(i);
    const bend = Math.atan2(Math.sin(d), Math.cos(d));
    return Math.abs(bend) > 0.6 ? Math.sign(bend) : 0;
  }

  /** Is somebody next to a vehicle on the side it wants to move to? */
  private taken(c: Vehicle, aside: number): boolean {
    if (Math.abs(aside - c.side) < 0.05) return false;
    const way = aside > c.side ? 1 : -1;
    return this.vehicles.some((o) => {
      if (o === c || Math.abs(o.x - c.x) > 12 || Math.abs(o.z - c.z) > 12 || !place(c.road, o.x, o.z, c.at - 14, c.at + 14)) return false;
      const apart = (found.side - c.side) * way;
      return Math.abs(found.at - c.at) < (c.length + o.length) / 2 + 0.6 && apart > 0 && apart < (c.width + o.width) / 2 + 0.35 + Math.abs(aside - c.side);
    });
  }

  /** Moves over to the other lane when that is quicker and leaves the one behind enough room. */
  private change(c: Vehicle, now: number, want: number): void {
    const to = c.road.beside;
    c.calm = 1;
    if (!to || !place(to, c.x, c.z, c.at - 25, c.at + 25)) return;
    const { at, side } = found;
    const { gap, speed } = this.look(c, to, at, 0);
    if (gap < 5 || this.pull(c, gap, speed, want) < now + 0.5) return;
    for (const o of this.vehicles) {
      if (o === c || Math.abs(o.x - c.x) > 45 || !place(to, o.x, o.z, at - 45, at + c.length)) continue;
      if (Math.abs(found.side) < 1.9 && at - found.at < (c.length + o.length) / 2 + 3 + Math.max(0, o.v - c.v) * 2.5 + o.v * 0.4) return;
    }
    const onLine = c.home * c.road.line > 0;
    c.road = to;
    c.at = at;
    c.side = side;
    c.stops = [];
    c.calm = 7;
    if (c.home !== 0) c.home = to.line * (onLine ? 1.6 : -0.9);
  }
}

/** A wheel in one or more materials. `hub`: where it turns, when that follows from the model and not from the size of the kind. */
interface Wheel {
  shapes: { batch: BatchedMesh; geometry: number }[];
  hub: Vector3 | null;
  radius: number;
}

/** Shapes of one kind: their place in each of the batches that hold them. */
interface Look {
  parts: { batch: BatchedMesh; close: number; near: number; far: number; metal: number | null }[];
  wheels: Wheel[];
  closeWheels: Wheel[];
  glow: Record<Glow, number>;
  seats: Seat[];
}

/** Somebody in a vehicle: how they sit, and three shapes of them, finest first. */
interface Figure {
  pose: string;
  who: string;
  shapes: [number, number, number];
}
/** A place in a vehicle, as blender/ride_people.mjs writes it. */
interface Seat {
  pose: string[];
  share: number;
  at: [number, number, number];
  yaw?: number;
  size?: number;
  /** Behind glass that is dark from afar. */
  close?: boolean;
}
/** Who sits where in one vehicle. */
interface Rider {
  figure: Figure;
  place: Matrix4;
  shirt: string;
  close: boolean;
  passenger: boolean;
}
type Glow = 'head' | 'tail' | 'left' | 'right';
const GLOWS: Glow[] = ['head', 'tail', 'left', 'right'];

/** Draws the drivers' vehicles: one call for each material, whatever the number of vehicles. */
export class Traffic {
  readonly root = new Group();
  readonly drivers: Drivers;
  /** 1 is full detail. Smaller values bring the switch distances closer. */
  detail = 1;
  private readonly looks = new Map<string, Look[]>();
  private readonly batches: BatchedMesh[] = [];
  private readonly slots = new Map<BatchedMesh, { ids: number[]; used: number }>();
  private readonly shine: BatchedMesh;
  private readonly beams: BatchedMesh;
  private readonly frustum = new Frustum();
  private readonly projection = new Matrix4();
  private readonly paints = new Map<string, Color>();
  private readonly lastSeen = new WeakMap<Object3D, Vector3>();
  private readonly figures: Figure[] = [];
  private people: BatchedMesh | null = null;
  private readonly riders = new WeakMap<Vehicle, Rider[]>();
  private clock = 0;

  /** `model`: traffic.glb. `light` gives a mesh the light of the ground. */
  constructor(
    data: TrafficData,
    model: Object3D,
    light: (mesh: Mesh) => void,
    share = 1,
  ) {
    this.root.name = 'traffic';
    model.updateMatrixWorld(true);
    const known = new Map<string, Material>();
    model.traverse((o) => {
      if (isMesh(o)) for (const m of materialsOf(o)) known.set(m.name, m);
    });
    const kinds = Object.keys(data.kinds);
    const nodes = new Map(kinds.map((k) => [k, variants(model, `drive_${k}`)]));
    const shapes = new Map<string, BufferGeometry[]>();
    const add = (material: string, geometry: BufferGeometry): number => {
      const list = shapes.get(material) ?? [];
      shapes.set(material, list);
      return list.push(geometry) - 1;
    };
    type Draft = { material: string; close: number; near: number; far: number; metal: number | null }[];
    type Wheels = { shapes: { material: string; geometry: number }[]; hub: Vector3 | null; radius: number }[];
    const drafts = new Map<string, { parts: Draft; wheels: Wheels; closeWheels: Wheels; glow: Record<Glow, number>; seats: Seat[] }[]>();
    for (const [kind, list] of nodes) {
      drafts.set(kind, list.map((node) => {
        const meshes = (start: string): Mesh[] => partsOf(node, start);
        const parts: Draft = [];
        const simple = meshes('far_');
        const detailed = meshes('close_body');
        const nameOf = (mesh: Mesh): string => materialsOf(mesh)[0].name;
        const usual = meshes('body');
        for (const name of new Set([...usual, ...detailed].map(nameOf))) {
          const [close, near, far] = [detailed, usual, simple].map((list) => list.find((m) => nameOf(m) === name));
          // Clear glass exists only close by.
          const shape = (material: string, mesh: Mesh | undefined): number => (mesh ? add(material, shapeOf(mesh, node)) : -1);
          // Paint comes plain and metallic, which are two materials, so its shape stands in both batches.
          for (const [material, metal] of name.startsWith('CARPAINT') ? ([['CARPAINT_0', 0], ['CARPAINT_1', 1]] as const) : ([[name, null]] as const)) {
            const usually = shape(material, near);
            parts.push({ material, metal, near: usually, far: far ? shape(material, far) : usually, close: detailed.length > 0 ? shape(material, close) : usually });
          }
        }
        const wheelsOf = (start: string): Wheels => [0, 1, 2].flatMap((i) => {
          const found = meshes(`${start}${i}`).map((mesh) => ({ material: nameOf(mesh), shape: shapeOf(mesh, node) }));
          if (found.length === 0) return [];
          const box = new Box3();
          for (const { shape } of found) box.union(new Box3().setFromBufferAttribute(shape.getAttribute('position') as BufferAttribute));
          // Most wheels stand at the origin. One that stands elsewhere has its own place, like that of a sidecar.
          const centre = box.getCenter(new Vector3());
          const hub = Math.abs(centre.y) > 0.05 ? centre : null;
          if (hub) for (const { shape } of found) shape.translate(-hub.x, -hub.y, -hub.z);
          return [{ shapes: found.map(({ material, shape }) => ({ material, geometry: add(material, shape) })), hub, radius: (box.max.y - box.min.y) / 2 }];
        });
        const wheels = wheelsOf('wheel');
        const fine = wheelsOf('close_wheel');
        const glow = Object.fromEntries(GLOWS.map((g) => {
          const mesh = meshes(`glow_${g}`)[0] as Mesh | undefined;
          return [g, mesh ? add('glow', shapeOf(mesh, node)) : -1];
        })) as Record<Glow, number>;
        return { parts, wheels, closeWheels: fine.length > 0 ? fine : wheels, glow, seats: (node.userData as { seats?: Seat[] }).seats ?? [] };
      }));
    }
    const drawn: { node: Object3D; shapes: number[] }[] = [];
    for (let i = 0; ; i++) {
      const node = model.getObjectByName(`rider_${i}`);
      if (!node) break;
      const shapes = ['close_', 'near_', 'far_'].map((start) => partsOf(node, start)[0] as Mesh | undefined);
      if (shapes.every((mesh) => mesh !== undefined)) drawn.push({ node, shapes: shapes.map((mesh) => add(PEOPLE, shapeOf(mesh as Mesh, node))) });
    }
    const made = new Map<string, { batch: BatchedMesh; ids: number[] }>();
    for (const [name, list] of shapes) {
      const material = name === 'glow' ? new MeshBasicMaterial({ polygonOffset: true, polygonOffsetFactor: -2 }) : ((known.get(name) ?? known.get('CARPAINT_0') ?? new MeshStandardMaterial()).clone() as MeshStandardMaterial);
      material.name = name;
      if (name === PEOPLE) dressRiders(material);
      if (name === 'CARPAINT_1') (material as MeshStandardMaterial).metalness = METAL;
      for (const map of [(material as MeshStandardMaterial).map, (material as MeshStandardMaterial).roughnessMap]) if (map) map.anisotropy = 4;
      for (const g of list) if ((material as MeshStandardMaterial).vertexColors && !g.getAttribute('color')) g.setAttribute('color', new BufferAttribute(new Float32Array(g.getAttribute('position').count * 4).fill(1), 4));
      const shared = ['position', 'normal', 'uv', ...(list.every((g) => g.getAttribute('color')) && (material as MeshStandardMaterial).vertexColors ? ['color'] : [])];
      for (const g of list) for (const a of Object.keys(g.attributes)) if (!shared.includes(a)) g.deleteAttribute(a);
      const batch = new BatchedMesh(name === 'VEHICLE_parts' ? MAX_VEHICLES * 5 : name === 'glow' ? MAX_VEHICLES * 3 : name === PEOPLE ? MAX_PEOPLE : MAX_VEHICLES, sum(list, (g) => g.getAttribute('position').count), sum(list, (g) => g.index?.count ?? 0), material);
      batch.name = `traffic_${name}`;
      batch.castShadow = name !== 'glow' && !material.transparent;
      batch.receiveShadow = name !== 'glow';
      batch.sortObjects = false;
      batch.frustumCulled = false; // Vehicles are culled one by one.
      made.set(name, { batch, ids: list.map((g) => batch.addGeometry(g)) });
      list.forEach((g) => g.dispose());
      if (name !== 'glow') {
        light(batch);
        findGround(material);
      }
      this.batches.push(batch);
      this.slots.set(batch, { ids: [], used: 0 });
      this.root.add(batch);
    }
    const id = (material: string, i: number): number => made.get(material)?.ids[i] ?? -1;
    const batchOf = (material: string): BatchedMesh => (made.get(material) as { batch: BatchedMesh }).batch;
    const placed = (w: Wheels[number]): Wheel => ({ ...w, shapes: w.shapes.map((s) => ({ batch: batchOf(s.material), geometry: id(s.material, s.geometry) })) });
    for (const [kind, list] of drafts) {
      this.looks.set(kind, list.map(({ parts, wheels, closeWheels, glow, seats }) => ({
        seats,
        parts: parts.map((p) => ({ batch: batchOf(p.material), close: id(p.material, p.close), near: id(p.material, p.near), far: id(p.material, p.far), metal: p.metal })),
        wheels: wheels.map(placed),
        closeWheels: closeWheels.map(placed),
        glow: Object.fromEntries(GLOWS.map((g) => [g, id('glow', glow[g])])) as Record<Glow, number>,
      })));
    }
    this.people = made.get(PEOPLE)?.batch ?? null;
    for (const { node, shapes } of drawn) {
      const { pose = '', who = '' } = node.userData as { pose?: string; who?: string };
      this.figures.push({ pose, who, shapes: shapes.map((g) => id(PEOPLE, g)) as Figure['shapes'] });
    }
    this.shine = made.get('glow')?.batch ?? this.batches[0];
    this.beams = beams();
    this.slots.set(this.beams, { ids: [], used: 0 });
    this.batches.push(this.beams);
    this.root.add(this.beams);
    this.drivers = new Drivers(data, share, 7, (kind) => this.looks.get(kind)?.length ?? 1);
  }

  /** `people`: nodes of everybody who walks about. `player`: the visitor on foot. `night`: 0 by day, 1 at night. */
  update(dt: number, camera: Camera, night: number, player: Vector3 | null, people: readonly Object3D[] = []): void {
    // Rooms far below the campus see nothing of the street.
    this.root.visible = camera.position.y > -40;
    if (!this.root.visible) return;
    this.clock += dt;
    this.watch(dt, player, people);
    this.drivers.move(Math.min(dt, 0.1));
    this.draw(camera, night);
  }

  /** Keeps the visitor out of the vehicles. */
  makeRoom(position: Vector3): void {
    const skin = 0.32;
    for (const c of this.drivers.vehicles) {
      const dx = position.x - c.x;
      const dz = position.z - c.z;
      if (Math.abs(dx) + Math.abs(dz) > c.length + 1 || Math.abs(position.y - c.y) > 2) continue;
      const s = Math.sin(c.yaw);
      const k = Math.cos(c.yaw);
      const along = dx * s + dz * k;
      const across = dx * k - dz * s;
      const over = c.length / 2 + skin - Math.abs(along);
      const out = c.width / 2 + skin - Math.abs(across);
      if (over <= 0 || out <= 0) continue;
      if (out < over) {
        const d = out * (across < 0 ? -1 : 1);
        position.x += k * d;
        position.z -= s * d;
      } else {
        const d = over * (along < 0 ? -1 : 1);
        position.x += s * d;
        position.z += k * d;
      }
    }
  }

  dispose(): void {
    for (const batch of this.batches) {
      batch.dispose();
      (batch.material as Material).dispose();
    }
    this.root.removeFromParent();
  }

  private watch(dt: number, player: Vector3 | null, people: readonly Object3D[]): void {
    const { walkers } = this.drivers;
    walkers.length = 0;
    for (const person of people) {
      const { x, y, z } = person.position;
      const last = this.lastSeen.get(person);
      const moved = last && dt > 0 && Math.hypot(x - last.x, z - last.z) < 4 * dt;
      walkers.push({ x, y, z, vx: moved ? (x - last.x) / dt : 0, vz: moved ? (z - last.z) / dt : 0 });
      if (last) last.set(x, y, z);
      else this.lastSeen.set(person, new Vector3(x, y, z));
    }
    if (player) walkers.push({ x: player.x, y: player.y, z: player.z, vx: 0, vz: 0 });
  }

  private draw(camera: Camera, night: number): void {
    camera.updateMatrixWorld();
    this.frustum.setFromProjectionMatrix(this.projection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const eye = camera.position;
    const flash = (this.clock * 1.45) % 1 < 0.5;
    for (const slot of this.slots.values()) slot.used = 0;
    for (const c of this.drivers.vehicles) {
      const distance = Math.hypot(c.x - eye.x, c.y - eye.y, c.z - eye.z);
      if (distance > SIGHT * (0.4 + 0.6 * this.detail)) continue;
      const look = this.looks.get(c.name)?.[c.look];
      if (!look) continue;
      const near = distance < FULL * this.detail + c.length;
      const close = distance < CLOSE * this.detail + c.length / 2;
      const [, , height, front, rear, track, radius] = c.kind.size;
      STAND.compose(P.set(c.x, c.y, c.z), Q.setFromEuler(E.set(-c.climb, c.yaw, c.roll, 'YXZ')), ONE);
      // The body moves on its springs above the wheels.
      const [heave, tip, rock] = ride(c, this.clock, RIDE);
      BODY.compose(P.set(0, heave, 0), Q.setFromEuler(E.set(c.nod + tip, 0, c.lean + rock, 'YXZ')), ONE);
      const pivot = c.moto ? 0 : height * 0.25;
      BODY.premultiply(T.makeTranslation(0, pivot, 0)).multiply(T.makeTranslation(0, -pivot, 0)).premultiply(STAND);
      const [hue, metal] = c.kind.paint[c.paint];
      for (const p of look.parts) {
        if (p.metal !== null && p.metal !== (metal > 0.3 ? 1 : 0)) continue;
        this.write(p.batch, close ? p.close : near ? p.near : p.far, BODY, p.metal === null ? WHITE : this.colour(hue));
      }
      if (this.people) {
        for (const { figure, place, shirt, close: only, passenger } of this.ridersOf(c, look)) {
          if (only ? !close : passenger && distance > PASSENGERS * this.detail) continue;
          this.write(this.people, figure.shapes[close ? 0 : near ? 1 : 2], M.multiplyMatrices(BODY, place), this.colour(shirt));
        }
      }
      if (distance < FULL * 2.2 * this.detail + 12) this.roll(c, close ? look.closeWheels : look.wheels, front, rear, track, radius);
      this.shineOn(c, look, night, flash);
      if (night > 0.02 && distance < 160 && look.glow.head >= 0) this.write(this.beams, 0, T.makeTranslation(0, 0.05, c.length / 2 + 0.3).premultiply(STAND), G.setRGB(0.075, 0.069, 0.053).multiplyScalar(night * (c.moto ? 0.5 : 1)));
    }
    for (const [batch, slot] of this.slots) {
      slot.ids.forEach((id, i) => batch.setVisibleAt(id, i < slot.used));
      batch.visible = slot.used > 0;
    }
  }

  /** The people in a vehicle: always the same ones, and nobody twice. */
  private ridersOf(c: Vehicle, look: Look): Rider[] {
    const known = this.riders.get(c);
    if (known) return known;
    const random = randomFrom(Math.floor(c.pace * 1e7) + c.look * 31 + c.paint);
    const out: Rider[] = [];
    for (const { pose, share, at, yaw = 0, size = 1, close = false } of look.seats) {
      if (random() >= share) continue;
      const wanted = pose[Math.floor(random() * pose.length)];
      const free = this.figures.filter((f) => f.pose === wanted && !out.some((r) => r.figure.who === f.who));
      if (free.length === 0) continue;
      const place = new Matrix4().compose(new Vector3(...at), new Quaternion().setFromAxisAngle(UP, yaw), new Vector3(size, size, size));
      out.push({ figure: free[Math.floor(random() * free.length)], place, shirt: SHIRTS[Math.floor(random() * SHIRTS.length)], close, passenger: wanted === 'sit' || wanted === 'phone' });
    }
    this.riders.set(c, out);
    return out;
  }

  private roll(c: Vehicle, wheels: Wheel[], front: number, rear: number, track: number, radius: number): void {
    if (wheels.length === 0) return;
    if (wheels[0].hub) {
      for (const { hub, radius: own, shapes } of wheels) {
        if (!hub) continue;
        const ahead = hub.z > 0;
        Q.setFromEuler(E.set(0, ahead ? c.steer * 1.25 : 0, 0)).multiply(R.setFromAxisAngle(RIGHT, c.turned / own));
        M.compose(P.set(hub.x, hub.y + hub.x * (ahead ? c.frontLean : c.rearLean), hub.z), Q, ONE).premultiply(STAND);
        for (const s of shapes) this.write(s.batch, s.geometry, M, WHITE);
      }
      return;
    }
    const angle = c.turned / radius;
    const two = track === 0;
    const base = two ? BODY : STAND;
    for (let i = 0; i < (two ? 2 : 4); i++) {
      const ahead = two ? i === 0 : i < 2;
      const left = i % 2 === 0;
      const wheel = wheels[Math.min(two ? i : 0, wheels.length - 1)];
      // The model's wheel looks to the left of the vehicle, so the other side turns it about.
      Q.setFromEuler(E.set(0, ahead ? c.steer * 1.25 : 0, 0));
      Q.multiply(R.setFromAxisAngle(RIGHT, angle));
      if (!two && !left) Q.multiply(R.setFromAxisAngle(UP, Math.PI));
      const x = two ? 0 : left ? track : -track;
      M.compose(P.set(x, radius + x * (ahead ? c.frontLean : c.rearLean), ahead ? front : rear), Q, ONE).premultiply(base);
      for (const s of wheel.shapes) this.write(s.batch, s.geometry, M, WHITE);
    }
  }

  private shineOn(c: Vehicle, look: Look, night: number, flash: boolean): void {
    // Motorcycles drive with their lamp on all day, as the law asks.
    const head = Math.max(night * 9, c.moto ? 3.2 : 0);
    if (head > 0.2) this.write(this.shine, look.glow.head, BODY, G.setRGB(head, head * 0.93, head * 0.76));
    const brakes = c.a < -0.45 || c.v < 0.15 ? 2.6 : 0;
    const tail = Math.max(night * 0.9, brakes);
    if (tail > 0.05) this.write(this.shine, look.glow.tail, BODY, G.setRGB(tail, tail * 0.035, tail * 0.03));
    if (c.blink !== 0 && flash) this.write(this.shine, look.glow[c.blink > 0 ? 'left' : 'right'], BODY, G.setRGB(3.4, 1.25, 0.08));
  }

  private write(batch: BatchedMesh, geometry: number, matrix: Matrix4, color: Color): void {
    const slot = this.slots.get(batch);
    if (!slot || geometry < 0 || slot.used >= batch.maxInstanceCount) return;
    if (slot.used === slot.ids.length) slot.ids.push(batch.addInstance(geometry));
    const id = slot.ids[slot.used++];
    batch.setGeometryIdAt(id, geometry);
    batch.setMatrixAt(id, matrix);
    batch.setColorAt(id, color);
  }

  private colour(hue: string): Color {
    let c = this.paints.get(hue);
    if (!c) this.paints.set(hue, (c = new Color(hue)));
    return c;
  }
}

/**
 * How the road shakes a body on its springs: up, nose down, to the side. Bumps lie on the road, so they come faster at speed and end with
 * the last metre. Old diesels and small engines shake at rest instead.
 */
export function ride(c: Pick<Vehicle, 'at' | 'v' | 'pace' | 'name' | 'moto'>, seconds: number, out: [number, number, number]): [number, number, number] {
  const rough = Math.min(1, c.v / 7) * (c.moto ? 0.6 : c.name === 'jeepney' || c.name === 'truck' || c.name === 'tricycle' ? 1.7 : 1);
  const s = c.at;
  const own = c.pace * 90;
  const engine = c.v < 0.3 && (c.name === 'jeepney' || c.name === 'truck' || c.name === 'tricycle' || c.moto) ? 1 : 0;
  out[0] = rough * (0.0065 * Math.sin(s * 0.83) + 0.0045 * Math.sin(s * 1.9 + own) + 0.0012 * Math.sin(s * 5.3));
  out[1] = rough * (0.0035 * Math.sin(s * 0.71 + own) + 0.002 * Math.sin(s * 2.1));
  out[2] = rough * (0.0045 * Math.sin(s * 0.57 + own * 2) + 0.003 * Math.sin(s * 1.7)) + engine * 0.0011 * Math.sin(seconds * 58 + own);
  return out;
}
const RIDE: [number, number, number] = [0, 0, 0];

const P = new Vector3();
const Q = new Quaternion();
const R = new Quaternion();
const E = new Euler();
const M = new Matrix4();
const T = new Matrix4();
const STAND = new Matrix4();
const BODY = new Matrix4();
const ONE = new Vector3(1, 1, 1);
const RIGHT = new Vector3(1, 0, 0);
const WHITE = new Color(1, 1, 1);
const G = new Color();

const sum = <V>(list: V[], size: (v: V) => number): number => list.reduce((n, v) => n + size(v), 0);

/** A kind with its variants: drive_motorcycle, drive_motorcycle_1, ... */
function variants(model: Object3D, name: string): Object3D[] {
  const out: Object3D[] = [];
  for (let i = 0; ; i++) {
    const node = model.getObjectByName(i === 0 ? name : `${name}_${i}`);
    if (!node) return out;
    out.push(node);
  }
}

/** Meshes below the children of a node whose names start like this. */
function partsOf(node: Object3D, start: string): Mesh[] {
  const out: Mesh[] = [];
  for (const child of node.children)
    if (child.name.startsWith(start))
      child.traverse((o) => {
        if (isMesh(o)) out.push(o);
      });
  return out;
}

/** Shapes that shapeOf() has worked out in advance. */
const prepared = new WeakMap<Mesh, BufferGeometry>();

/** Does the longest part of new Traffic() beforehand, in small steps, see core/slices.ts. */
export function* prepareTraffic({ kinds }: TrafficData, model: Object3D): Generator<void, void> {
  model.updateMatrixWorld(true);
  for (const kind of Object.keys(kinds)) {
    for (const node of variants(model, `drive_${kind}`)) {
      for (const mesh of partsOf(node, '')) {
        const shape = shapeOf(mesh, node);
        // The batch asks for them later, and finds them quickest here.
        shape.computeBoundingBox();
        shape.computeBoundingSphere();
        prepared.set(mesh, shape);
        yield;
      }
    }
  }
}

/** The shape of a mesh as its node sees it, in plain numbers, because packed ones cannot be moved. */
function shapeOf(mesh: Mesh, node: Object3D): BufferGeometry {
  const ready = prepared.get(mesh);
  if (ready) return ready.clone();
  const { geometry } = mesh;
  const out = new BufferGeometry();
  const count = geometry.getAttribute('position').count;
  for (const [name, size] of [['position', 3], ['normal', 3], ['uv', 2], ['color', 4]] as const) {
    const from = geometry.getAttribute(name) as BufferAttribute | undefined;
    if (!from && name === 'color') continue;
    const to = new Float32Array(count * size).fill(name === 'color' ? 1 : 0);
    if (from) for (let i = 0; i < count; i++) for (let k = 0; k < Math.min(size, from.itemSize); k++) to[i * size + k] = from.getComponent(i, k);
    out.setAttribute(name, new BufferAttribute(to, size));
  }
  const index = geometry.index;
  out.setIndex(new BufferAttribute(Uint32Array.from({ length: index?.count ?? count }, (_, i) => index?.getX(i) ?? i), 1));
  return out.applyMatrix4(new Matrix4().copy(node.matrixWorld).invert().multiply(mesh.matrixWorld));
}

/** The material of the people in vehicles. */
const PEOPLE = 'VEHICLE_people';
/** Only their shirts take the colour of a copy: points whose own colour has no alpha. */
function dressRiders(material: Material): void {
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader.replace('#include <color_vertex>', `#if defined( USE_COLOR_ALPHA ) && defined( USE_BATCHING_COLOR )
vColor = vec4( color.rgb * mix( getBatchingColor( getIndirectIndex( gl_DrawID ) ).rgb, vec3( 1.0 ), color.a ), 1.0 );
#else
#include <color_vertex>
#endif`);
  };
  material.customProgramCacheKey = () => 'riders';
}

/** The light of the ground is looked up where a copy stands. In a batch that place comes from the batch. */
function findGround(material: Material): void {
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer);
    shader.vertexShader = shader.vertexShader.replace('lightAnchor = modelMatrix * lightAnchor;', '#ifdef USE_BATCHING\n lightAnchor = batchingMatrix * lightAnchor;\n#endif\nlightAnchor = modelMatrix * lightAnchor;');
  };
  material.customProgramCacheKey = () => `${key}|batch`;
}

/** What the head lamps throw onto the road at night. */
function beams(): BatchedMesh {
  const size = 64;
  const pixels = new Uint8Array(size * size * 4);
  for (let j = 0; j < size; j++) {
    for (let i = 0; i < size; i++) {
      const u = (i + 0.5) / size - 0.5;
      const v = (j + 0.5) / size;
      const lamp = (x: number): number => Math.exp(-(((u - x * (1 - v * 0.6)) / (0.07 + 0.22 * v)) ** 2));
      const value = 255 * (lamp(-0.13) + lamp(0.13)) * 0.6 * smooth(v / 0.12) * (1 - smooth(v)) ** 1.3;
      pixels.fill(Math.min(255, value), (j * size + i) * 4, (j * size + i) * 4 + 4);
    }
  }
  const map = new DataTexture(pixels, size, size, RGBAFormat);
  map.magFilter = map.minFilter = LinearFilter;
  map.needsUpdate = true;
  // The far end of the picture lies ahead.
  const plane = new PlaneGeometry(6.5, 17).rotateX(-Math.PI / 2).rotateY(Math.PI).translate(0, 0, 8.5);
  const material = new MeshBasicMaterial({ map, blending: AdditiveBlending, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, fog: false });
  const mesh = new BatchedMesh(MAX_VEHICLES, plane.getAttribute('position').count, plane.index?.count ?? 0, material);
  mesh.addGeometry(plane);
  plane.dispose();
  mesh.name = 'traffic_beams';
  mesh.frustumCulled = false;
  mesh.sortObjects = false;
  return mesh;
}

/** Checks the key "traffic" of campus.json. Vehicles are an extra, so a broken one is left out with a warning instead of an error. */
export function readTraffic(raw: unknown): TrafficData | null {
  if (raw === undefined || raw === null) return null;
  const t = raw as Partial<TrafficData>;
  const numbers = (v: unknown, n: number): boolean => Array.isArray(v) && v.length === n && v.every((q) => typeof q === 'number' && Number.isFinite(q));
  const fine =
    typeof t.model === 'string' && typeof t.kinds === 'object' && Array.isArray(t.routes) &&
    Object.values(t.kinds).every((k) => numbers(k.size, 7) && [k.share, k.pull, k.pace].every(Number.isFinite) && Array.isArray(k.paint) && k.paint.length > 0) &&
    t.routes.every((r) => typeof r.id === 'string' && Number.isFinite(r.every) && Array.isArray(r.points) && r.points.length > 1 && r.points.every((p) => numbers(p, p?.length === 5 ? 5 : 4)));
  if (!fine) console.warn('campus.json: "traffic" is damaged, so the streets stay empty.');
  return fine ? (t as TrafficData) : null;
}

/** Small repeatable random numbers. */
function randomFrom(seed: number): () => number {
  let a = seed | 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

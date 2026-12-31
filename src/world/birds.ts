import { BufferAttribute, BufferGeometry, Color, DoubleSide, DynamicDrawUsage, Euler, Group, InstancedBufferAttribute, InstancedMesh, Matrix4, MeshBasicMaterial, MeshStandardMaterial, Quaternion, Vector3 } from 'three';

/*
 * Birds of the city. Maya, the tree sparrows of every Philippine schoolyard, look for crumbs on the pavement in a small flock, hop, look up
 * and fly off when somebody comes close. High above, a few swiftlets hunt insects. Shapes are made here, so nothing is downloaded.
 */

export interface Place {
  x: number;
  y: number;
  z: number;
}

/** What a flock has to know about the world. */
export interface Yard {
  /** Height of open, level ground at a place near a height, or null where birds would not land. */
  ground: (x: number, z: number, y: number) => number | null;
  /** Crowns of trees to fly to. */
  crowns: readonly (readonly [number, number, number])[];
}

const FLOCK = 6;
const GRAVITY = 9.81;
/** Seconds without birds after a flock has left. */
const REST: [number, number] = [14, 40];
const NEAREST = 5.5;
const FURTHEST = 15;
/** The visitor is this far away before a flock is forgotten. */
const LOST = 40;

type Doing = 'gone' | 'stand' | 'hop' | 'fly';

export class Sparrow {
  doing: Doing = 'gone';
  x = 0;
  y = 0;
  z = 0;
  yaw = 0;
  /** Head down at the ground: 0 up, 1 at the crumb. */
  peck = 0;
  /** 0 folded, 1 spread, and the beat of the wings in radians. */
  open = 0;
  beat = 0;
  pitch = 0;
  /** Seconds until it thinks of something else, and until it flies off once it is alarmed. */
  wait = 0;
  alarm = Infinity;
  /** How close somebody may come. */
  readonly nerve: number;
  vx = 0;
  vy = 0;
  vz = 0;
  floor = 0;
  pecks = 0;
  target: Place = { x: 0, y: 0, z: 0 };
  flown = 0;
  landing = false;

  constructor(random: () => number) {
    this.nerve = 2.3 + random() * 1.5;
  }
}

/** A flock on the ground near the visitor. Knows nothing about drawing. */
export class Flock {
  readonly birds: Sparrow[];
  private wait = 3;
  private readonly home: Place = { x: 0, y: 0, z: 0 };

  constructor(private readonly yard: Yard, private readonly random: () => number, size = FLOCK) {
    this.birds = Array.from({ length: size }, () => new Sparrow(random));
  }

  get settled(): boolean {
    return this.birds.some((b) => b.doing !== 'gone');
  }

  /** `eye`: the visitor. `others`: everybody and everything that frightens birds. `awake`: it is day, dry, and the visitor is outside. */
  move(dt: number, eye: Place, others: readonly Place[], awake: boolean): void {
    if (!this.settled) {
      this.wait -= dt;
      if (this.wait <= 0 && awake) this.arrive(eye, others);
      return;
    }
    const lost = Math.hypot(this.home.x - eye.x, this.home.z - eye.z) > LOST;
    for (const b of this.birds) {
      if (b.doing === 'gone') continue;
      if (lost && b.doing !== 'fly') b.doing = 'gone';
      if (b.doing === 'fly') this.fly(b, dt);
      else this.forage(b, dt, eye, others, awake);
    }
    if (!this.settled) this.wait = REST[0] + this.random() * (REST[1] - REST[0]);
  }

  /** Comes down from a tree to a place that the visitor can see and nobody walks on. */
  private arrive(eye: Place, others: readonly Place[]): void {
    this.wait = 1.5;
    const { random, yard } = this;
    const turn = random() * Math.PI * 2;
    const far = NEAREST + random() * (FURTHEST - NEAREST);
    const [x, z] = [eye.x + Math.sin(turn) * far, eye.z + Math.cos(turn) * far];
    const y = yard.ground(x, z, eye.y);
    if (y === null || others.some((o) => Math.hypot(o.x - x, o.z - z) < 5)) return;
    Object.assign(this.home, { x, y, z });
    const from = this.tree(x, z, 45);
    let first = 0;
    for (const b of this.birds) {
      const [a, r] = [random() * Math.PI * 2, 0.3 + random() * 1.5];
      const [tx, tz] = [x + Math.sin(a) * r, z + Math.cos(a) * r];
      const ty = yard.ground(tx, tz, y);
      if (ty === null || Math.abs(ty - y) > 0.4 || random() < 0.2) continue;
      Object.assign(b, { doing: 'fly', landing: true, flown: -first, x: from.x + random() * 2, y: from.y + random(), z: from.z + random() * 2, vx: 0, vy: 0, vz: 0, floor: ty, alarm: Infinity });
      b.target = { x: tx, y: ty, z: tz };
      first += 0.15 + random() * 0.7;
    }
  }

  /** A tree to go to or to come from, or a place in the air where none is near. */
  private tree(x: number, z: number, reach: number): Place {
    let best: Place | null = null;
    let least = Infinity;
    for (const [cx, cy, cz] of this.yard.crowns) {
      const d = Math.hypot(cx - x, cz - z);
      // Not always the same one.
      const cost = d * (0.7 + this.random() * 0.6);
      if (d < 9 || d > reach || cost >= least) continue;
      least = cost;
      best = { x: cx, y: cy, z: cz };
    }
    if (best) return best;
    const a = this.random() * Math.PI * 2;
    return { x: x + Math.sin(a) * 45, y: this.home.y + 14, z: z + Math.cos(a) * 45 };
  }

  private forage(b: Sparrow, dt: number, eye: Place, others: readonly Place[], awake: boolean): void {
    if (b.alarm === Infinity && (!awake || near(b, eye, b.nerve) || others.some((o) => near(b, o, b.nerve)))) {
      // One bird is enough to alarm the others.
      b.alarm = 0;
      for (const o of this.birds) if (o !== b && o.alarm === Infinity) o.alarm = 0.06 + this.random() * 0.5;
    }
    b.alarm -= dt;
    if (b.alarm <= 0) return this.leave(b, eye);
    if (b.doing === 'hop') {
      b.vy -= GRAVITY * dt;
      b.x += b.vx * dt;
      b.z += b.vz * dt;
      b.y += b.vy * dt;
      if (b.y <= b.floor && b.vy < 0) {
        b.y = b.floor;
        b.doing = 'stand';
        b.wait = this.random() < 0.55 ? 0.05 + this.random() * 0.12 : 0.4 + this.random() * 1.4;
      }
      b.pitch = clamp(-b.vy * 0.25, -0.3, 0.3);
      return;
    }
    b.pitch *= Math.max(0, 1 - dt * 12);
    b.open *= Math.max(0, 1 - dt * 14);
    if (b.pecks > 0) {
      // Down and up again in a fifth of a second.
      b.peck += dt * 9;
      if (b.peck >= 2) {
        b.pecks--;
        b.peck = 0;
        b.wait = b.pecks > 0 ? 0 : 0.2 + this.random() * 0.9;
      }
      return;
    }
    b.wait -= dt;
    if (b.wait > 0) return;
    const chance = this.random();
    if (chance < 0.34) {
      b.pecks = 1 + Math.floor(this.random() * 4);
      return;
    }
    // Birds turn at once, not slowly.
    const back = Math.atan2(this.home.x - b.x, this.home.z - b.z);
    const strayed = Math.hypot(this.home.x - b.x, this.home.z - b.z) > 2.2;
    b.yaw = strayed ? back + this.random() - 0.5 : b.yaw + (this.random() - 0.5) * (chance < 0.6 ? 2.4 : 0.7);
    if (chance < 0.5) {
      b.wait = 0.25 + this.random() * 1.1;
      return;
    }
    const far = 0.07 + this.random() * 0.1;
    const up = 0.75 + this.random() * 0.3;
    const airborne = (2 * up) / GRAVITY;
    const [x, z] = [b.x + Math.sin(b.yaw) * far, b.z + Math.cos(b.yaw) * far];
    const y = this.yard.ground(x, z, b.y);
    if (y === null || Math.abs(y - b.y) > 0.06) {
      b.yaw += Math.PI;
      b.wait = 0.2;
      return;
    }
    Object.assign(b, { doing: 'hop', floor: y, vx: (Math.sin(b.yaw) * far) / airborne, vz: (Math.cos(b.yaw) * far) / airborne, vy: up });
  }

  private leave(b: Sparrow, eye: Place): void {
    b.doing = 'fly';
    b.landing = false;
    b.flown = 0;
    b.peck = b.pecks = 0;
    const away = this.tree(b.x + (b.x - eye.x) * 2, b.z + (b.z - eye.z) * 2, 60);
    b.target = { x: away.x + this.random() * 3 - 1.5, y: away.y + this.random() * 1.5, z: away.z + this.random() * 3 - 1.5 };
    const d = Math.hypot(b.target.x - b.x, b.target.z - b.z) || 1;
    b.vx = ((b.target.x - b.x) / d) * 1.2;
    b.vz = ((b.target.z - b.z) / d) * 1.2;
    b.vy = 2.4;
  }

  private fly(b: Sparrow, dt: number): void {
    b.flown += dt;
    if (b.flown < 0) return; // Still sitting in the tree.
    const [dx, dy, dz] = [b.target.x - b.x, b.target.y - b.y, b.target.z - b.z];
    const flat = Math.hypot(dx, dz);
    const d = Math.hypot(flat, dy);
    if (d < (b.landing ? 0.12 : 1.2) || b.flown > 14) {
      if (!b.landing || b.flown > 14) {
        b.doing = 'gone';
        return;
      }
      Object.assign(b, { doing: 'stand', x: b.target.x, y: b.target.y, z: b.target.z, wait: 0.3 + this.random() * 0.8, alarm: Infinity, landing: false });
      return;
    }
    const speed = b.landing ? clamp(d * 1.6, 0.7, 7.5) : Math.min(8, 2.5 + b.flown * 6);
    // Up first, then across. Before landing the way is a curve that ends from above.
    const rise = b.landing ? dy + Math.min(1.2, flat * 0.22) : dy + Math.min(flat, 6) * 0.25;
    const n = Math.hypot(flat, rise) || 1;
    const k = Math.min(1, dt * (b.landing ? 6 : 5));
    b.vx += ((dx / n) * speed - b.vx) * k;
    b.vy += ((rise / n) * speed - b.vy) * k;
    b.vz += ((dz / n) * speed - b.vz) * k;
    b.x += b.vx * dt;
    b.y = Math.max(b.y + b.vy * dt, b.landing ? b.target.y : b.floor);
    b.z += b.vz * dt;
    b.yaw = Math.atan2(b.vx, b.vz);
    // Sparrows beat their wings in bursts and shoot along with folded ones between them.
    const burst = b.flown < 0.7 || d < 2.5 || (b.flown * 2.6 + b.nerve * 3) % 1 < 0.72;
    b.open += ((burst ? 1 : 0.15) - b.open) * Math.min(1, dt * 22);
    b.beat += dt * (burst ? 95 : 0);
    b.pitch = b.landing && d < 1.5 ? -0.7 : clamp(-b.vy * 0.09, -0.6, 0.25);
  }
}

const near = (b: Place, o: Place, reach: number): boolean => Math.abs(o.x - b.x) < reach && Math.abs(o.z - b.z) < reach && Math.abs(o.y - b.y) < 3 && Math.hypot(o.x - b.x, o.z - b.z) < reach;
const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));

/* Shapes -------------------------------------------------------------------- */

/** Which part a point belongs to: the trunk with its legs, the head, or a wing. */
const TRUNK = 0;
const HEAD = 1;
const WING = 2;

class BirdShape {
  readonly position: number[] = [];
  readonly spread: number[] = [];
  readonly color: number[] = [];
  readonly part: number[] = [];
  readonly index: number[] = [];

  point(p: [number, number, number], c: Color, part: number, spread = p): number {
    this.position.push(...p);
    this.spread.push(...spread);
    this.color.push(c.r, c.g, c.b);
    this.part.push(part);
    return this.part.length - 1;
  }

  /** Rings along the length of the bird: how far forward, how high, half width, half height. `paint` colours a point by its place. */
  hull(rings: [number, number, number, number][], part: number, paint: (along: number, up: number, side: number) => Color, sides = 10): void {
    const start = this.part.length;
    rings.forEach(([z, y, w, h], k) => {
      for (let i = 0; i < sides; i++) {
        const a = (i / sides) * Math.PI * 2;
        const [s, c] = [Math.sin(a), Math.cos(a)];
        this.point([s * w, y + c * h, z], paint(k / (rings.length - 1), c, s), part);
      }
    });
    for (let k = 0; k + 1 < rings.length; k++) {
      for (let i = 0; i < sides; i++) {
        const [a, b] = [start + k * sides + i, start + k * sides + ((i + 1) % sides)];
        this.index.push(a, a + sides, b, b, a + sides, b + sides);
      }
    }
  }

  geometry(): BufferGeometry {
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array(this.position), 3));
    g.setAttribute('color', new BufferAttribute(new Float32Array(this.color), 3));
    g.setAttribute('aSpread', new BufferAttribute(new Float32Array(this.spread), 3));
    g.setAttribute('aPart', new BufferAttribute(new Float32Array(this.part), 1));
    g.setIndex(this.index);
    g.computeVertexNormals();
    return g;
  }
}

/** Passer montanus, 14 cm long, looking along +Z, its feet at the origin. */
export function sparrowGeometry(): BufferGeometry {
  const s = new BirdShape();
  const rgb = (r: number, g: number, b: number): Color => new Color(r, g, b);
  const [belly, breast, back, streak, crown, cheek, black, horn] = [rgb(0.42, 0.37, 0.30), rgb(0.33, 0.28, 0.22), rgb(0.135, 0.078, 0.040), rgb(0.040, 0.027, 0.018), rgb(0.092, 0.036, 0.019), rgb(0.50, 0.47, 0.42), rgb(0.018, 0.016, 0.015), rgb(0.03, 0.028, 0.028)];
  s.hull(
    [[-0.040, 0.043, 0.0045, 0.0045], [-0.030, 0.041, 0.013, 0.012], [-0.014, 0.040, 0.0205, 0.0195], [0.004, 0.043, 0.0225, 0.0225], [0.018, 0.049, 0.0195, 0.0205], [0.029, 0.057, 0.0145, 0.0155], [0.035, 0.062, 0.010, 0.011]],
    TRUNK,
    (_, up, side) => (up > 0.3 ? (Math.abs(side) > 0.35 && Math.abs(side) < 0.7 ? streak : back) : up > -0.45 ? breast : belly),
  );
  s.hull(
    [[0.020, 0.066, 0.009, 0.010], [0.025, 0.069, 0.0135, 0.0135], [0.034, 0.071, 0.0145, 0.0145], [0.043, 0.0705, 0.0115, 0.0115], [0.049, 0.069, 0.0055, 0.006]],
    HEAD,
    (along, up, side) => (up > 0.35 ? crown : up < -0.55 && along > 0.4 ? black : Math.abs(side) > 0.9 && along > 0.35 && along < 0.6 ? black : cheek),
  );
  s.hull([[0.0475, 0.0688, 0.0042, 0.0042], [0.054, 0.0675, 0.0024, 0.0022], [0.0595, 0.0665, 0.0003, 0.0003]], HEAD, () => horn, 6);
  // Tail: a thin slab with a notch.
  const tail = (x: number, z: number, y: number): number => s.point([x, y, z], streak, TRUNK);
  const [a, b, c, d, e] = [tail(-0.0065, -0.034, 0.043), tail(0.0065, -0.034, 0.043), tail(0.0115, -0.088, 0.036), tail(0, -0.083, 0.037), tail(-0.0115, -0.088, 0.036)];
  s.index.push(a, b, d, b, c, d, a, d, e, d, b, a, d, c, b, e, d, a);
  // Two legs of three edges each.
  for (const x of [-0.0085, 0.0085]) {
    s.hull([[0.004, 0.024, 0.0013, 0.0013], [0.001, 0.012, 0.0009, 0.0009], [0.008, 0.0015, 0.0009, 0.0009], [0.014, 0.0008, 0.0005, 0.0005]].map(([z, y, w, h]) => [z, y, w, h] as [number, number, number, number]), TRUNK, () => horn, 3);
    for (let i = s.part.length - 12; i < s.part.length; i++) {
      s.position[i * 3] += x;
      s.spread[i * 3] += x;
    }
  }
  // Wings: folded they lie on the flanks, spread they reach out by 10 cm. Rows run from the shoulder to the tip.
  const bar = rgb(0.27, 0.21, 0.15);
  for (const side of [-1, 1]) {
    const folded: [number, number, number][][] = [
      [[0.0165, 0.060, 0.018], [0.0225, 0.047, 0.017], [0.0190, 0.036, 0.010]],
      [[0.0150, 0.060, 0.002], [0.0238, 0.046, 0.000], [0.0205, 0.034, -0.006]],
      [[0.0110, 0.056, -0.020], [0.0200, 0.045, -0.024], [0.0165, 0.036, -0.026]],
      [[0.0035, 0.048, -0.050], [0.0070, 0.044, -0.054], [0.0060, 0.041, -0.052]],
    ];
    const spread: [number, number, number][][] = [
      [[0.012, 0.056, 0.024], [0.012, 0.055, 0.002], [0.012, 0.053, -0.028]],
      [[0.045, 0.058, 0.032], [0.045, 0.057, 0.006], [0.045, 0.054, -0.030]],
      [[0.078, 0.058, 0.020], [0.078, 0.057, -0.004], [0.078, 0.054, -0.032]],
      [[0.108, 0.057, -0.012], [0.106, 0.056, -0.022], [0.102, 0.054, -0.032]],
    ];
    const from = s.part.length;
    folded.forEach((row, i) => row.forEach((p, j) => {
      const q = spread[i][j];
      s.point([p[0] * side, p[1], p[2]], i === 1 && j < 2 ? bar : j === 1 ? streak : back, WING, [q[0] * side, q[1], q[2]]);
    }));
    for (let i = 0; i < 3; i++) {
      for (let j = 0; j < 2; j++) {
        const k = from + i * 3 + j;
        const quad = [k, k + 3, k + 1, k + 1, k + 3, k + 4];
        s.index.push(...(side > 0 ? quad.reverse() : quad));
      }
    }
  }
  return s.geometry();
}

const BIRD_VERTEX = /* glsl */ `#include <begin_vertex>
{
  float beat = aPose.y;
  if ( aPart > 1.5 ) {
    // The wing turns about the bird's long axis at the shoulder, and its hand lags behind the arm.
    vec3 wing = aSpread;
    float out1 = max( abs( wing.x ) - 0.012, 0.0 );
    float lift = 0.95 * sin( beat ) * out1 + 5.0 * out1 * out1 * sin( beat - 1.0 );
    wing.y += lift;
    wing.x *= 1.0 - 0.28 * abs( sin( beat ) );
    transformed = mix( transformed, wing, aPose.x );
  } else {
    // In the air the legs are drawn up.
    if ( transformed.y < 0.026 ) transformed = mix( transformed, vec3( transformed.x, 0.027, transformed.z - 0.02 ), aPose.x );
    // Down to the ground the whole bird tips over about its hips.
    float down = aPose.z * ( aPart > 0.5 ? 1.0 : smoothstep( 0.028, 0.036, transformed.y ) );
    vec2 hip = vec2( 0.034, -0.004 );
    float turn = down * ( aPart > 0.5 ? 1.02 : 0.80 );
    vec2 q = transformed.yz - hip;
    transformed.yz = hip + vec2( q.x * cos( turn ) - q.y * sin( turn ), q.x * sin( turn ) + q.y * cos( turn ) );
  }
}`;

/** Sparrows on the ground, and swiftlets in the sky. */
export class Birds {
  readonly root = new Group();
  readonly flock: Flock;
  private readonly sparrows: InstancedMesh<BufferGeometry, MeshStandardMaterial>;
  private readonly pose: InstancedBufferAttribute;
  private readonly swifts: InstancedMesh<BufferGeometry, MeshBasicMaterial>;
  private readonly middle = new Vector3(Number.NaN, 0, 0);
  private readonly m = new Matrix4();
  private readonly q = new Quaternion();
  private readonly e = new Euler(0, 0, 0, 'YXZ');
  private readonly p = new Vector3();
  private readonly s = new Vector3();
  private clock = 0;

  constructor(yard: Yard, random: () => number) {
    this.root.name = 'birds';
    this.flock = new Flock(yard, random);
    const geometry = sparrowGeometry();
    this.pose = new InstancedBufferAttribute(new Float32Array(FLOCK * 3), 3).setUsage(DynamicDrawUsage);
    geometry.setAttribute('aPose', this.pose);
    const material = new MeshStandardMaterial({ name: 'sparrow', vertexColors: true, roughness: 0.85, side: DoubleSide });
    material.onBeforeCompile = (shader) => {
      shader.vertexShader = `attribute vec3 aSpread;\nattribute vec3 aPose;\nattribute float aPart;\n${shader.vertexShader.replace('#include <begin_vertex>', BIRD_VERTEX)}`;
    };
    material.customProgramCacheKey = () => 'sparrow';
    this.sparrows = new InstancedMesh(geometry, material, FLOCK);
    this.sparrows.name = 'sparrows';
    this.sparrows.receiveShadow = true;
    this.swifts = new InstancedMesh(swiftGeometry(), new MeshBasicMaterial({ name: 'swift', color: 0x1b1c1f, side: DoubleSide }), SWIFTS);
    this.swifts.name = 'swiftlets';
    for (const mesh of [this.sparrows, this.swifts]) {
      mesh.instanceMatrix.setUsage(DynamicDrawUsage);
      mesh.frustumCulled = false;
      mesh.visible = false;
      this.root.add(mesh);
    }
  }

  /** Meshes that stand on the ground and take its light. */
  get standing(): InstancedMesh {
    return this.sparrows;
  }

  update(dt: number, visitor: Place, eye: Vector3, others: readonly Place[], awake: boolean): void {
    this.clock += dt;
    this.flock.move(Math.min(dt, 0.05), visitor, others, awake);
    let n = 0;
    for (const b of this.flock.birds) {
      if (b.doing === 'gone' || b.flown < 0) continue;
      const d = Math.hypot(b.x - eye.x, b.y - eye.y, b.z - eye.z);
      if (d > 50) continue;
      this.q.setFromEuler(this.e.set(b.pitch, b.yaw, 0));
      this.sparrows.setMatrixAt(n, this.m.compose(this.p.set(b.x, b.y, b.z), this.q, this.s.setScalar(1)));
      this.pose.setXYZ(n++, b.open, b.beat, 1 - Math.abs(1 - b.peck));
    }
    this.sparrows.count = n;
    this.sparrows.visible = n > 0;
    if (n > 0) this.sparrows.instanceMatrix.needsUpdate = this.pose.needsUpdate = true;
    this.hunt(eye, awake);
  }

  /** Swiftlets draw wide loops, flutter for a moment and glide again. */
  private hunt(eye: Vector3, awake: boolean): void {
    this.swifts.visible = awake;
    if (!awake) return;
    // Their part of the sky follows the visitor only over long ways.
    if (!(this.middle.distanceTo(eye) < 110)) this.middle.copy(eye);
    for (let i = 0; i < SWIFTS; i++) {
      this.swiftAt(i, this.clock, this.p);
      const { x, y, z } = this.p;
      this.swiftAt(i, this.clock + 0.12, this.p);
      const [vx, vy, vz] = [this.p.x - x, this.p.y - y, this.p.z - z];
      this.swiftAt(i, this.clock + 0.24, this.p);
      const turn = Math.atan2(this.p.x - x - vx, this.p.z - z - vz) - Math.atan2(vx, vz);
      const bank = clamp(Math.atan2(Math.sin(turn), Math.cos(turn)) * -4.5, -1.1, 1.1);
      const beating = Math.sin(this.clock * 0.9 + i * 2.1) > 0.1 ? Math.sin(this.clock * 48 + i) : 0.12;
      this.q.setFromEuler(this.e.set(-Math.atan2(vy, Math.hypot(vx, vz)), Math.atan2(vx, vz), bank));
      // The beat shows as the span of the wings from below.
      this.swifts.setMatrixAt(i, this.m.compose(this.p.set(x, y, z), this.q, this.s.set(1 - 0.35 * Math.abs(beating), 1 + 3 * beating, 1)));
    }
    this.swifts.instanceMatrix.needsUpdate = true;
  }

  private swiftAt(i: number, t: number, out: Vector3): void {
    const a = t * (0.16 + 0.017 * i) + i * 2.4;
    const wide = 26 + 7 * ((i * 5) % 4);
    out.set(
      this.middle.x + 18 * Math.cos(i * 1.9) + wide * Math.sin(a) + 9 * Math.sin(a * 2.7 + i),
      Math.max(this.middle.y, 0) + 17 + 4 * (i % 4) + 4.5 * Math.sin(a * 1.7 + i * 1.3) + 1.5 * Math.sin(a * 4.1),
      this.middle.z + 18 * Math.sin(i * 1.9) + wide * Math.cos(a * 1.13 + i) + 8 * Math.cos(a * 3.1),
    );
  }

  dispose(): void {
    for (const mesh of [this.sparrows, this.swifts]) {
      mesh.geometry.dispose();
      mesh.material.dispose();
      mesh.dispose();
    }
  }
}

const SWIFTS = 5;

/** A dark sickle with a short tail, 25 cm from tip to tip. */
function swiftGeometry(): BufferGeometry {
  const half: [number, number][] = [[0, 0.045], [0.02, 0.034], [0.07, 0.024], [0.125, -0.030], [0.075, -0.004], [0.018, -0.010], [0.014, -0.055], [0, -0.046]];
  const position: number[] = [];
  const index: number[] = [];
  for (const side of [1, -1]) {
    const start = position.length / 3;
    for (const [x, z] of half) position.push(x * side, 0.04 * x * x * 8, z);
    for (const [a, b, c] of [[0, 1, 7], [1, 5, 7], [1, 2, 5], [2, 4, 5], [2, 3, 4], [5, 6, 7]]) index.push(start + a, start + b, start + c);
  }
  return new BufferGeometry().setAttribute('position', new BufferAttribute(new Float32Array(position), 3)).setIndex(index);
}

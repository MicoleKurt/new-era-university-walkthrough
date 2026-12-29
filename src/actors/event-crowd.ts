import {
  BufferGeometry, type Camera, Color, DynamicDrawUsage, Frustum, Group, InstancedBufferAttribute, InstancedMesh, type Material, Matrix4, Mesh, MeshDepthMaterial,
  MeshStandardMaterial, type Object3D, RGBADepthPacking, type SkinnedMesh, SphereGeometry, type Vector3,
} from 'three';
import { angleDelta, clamp, yawOf } from '../core/math';
import { atOnce } from '../core/slices';
import type { CampusEvent, EventPerson } from '../types';
import type { ShadowBox } from '../world/environment';
import { drawOnlyInShadows } from '../world/props';
import { isMesh, materialsOf } from '../world/scene-utils';
import { type CharacterAsset, dress, isHair } from './character';
import { dressFace, HANGS, hasFace, LOOSE, SITS, SMILES, TALKS } from './face';
import { mingle } from './mingle';
import { followPoses, PoseAtlas, type PoseClip } from './pose-atlas';

const FADE_SECONDS = 0.3;
/** A person fits into a ball of this radius around the waist, whatever they do. */
const REACH = 1.2;
const WAIST = 0.9;
const GREET_RANGE = 2.4;
const GREET_COOLDOWN = 25;
/** The visitor cannot come closer to somebody than this. */
const ELBOW_ROOM = 0.42;
const UPRIGHT = new Set(['Idle', 'Talk', 'Clap', 'Cheer', 'Phone']);
const GRAVITY = 9.81;

interface Layer {
  mesh: InstancedMesh;
  pose: InstancedBufferAttribute;
  tint: InstancedBufferAttribute;
}

/** One look, shared by everybody who has it. */
interface Body {
  atlas: PoseAtlas;
  near: Layer[];
  far: Layer[];
  shadow: Layer[];
  /** What somebody holds during one clip, by the name of the clip. */
  items: Map<string, Layer[]>;
  people: Person[];
}

interface Person {
  spec: EventPerson;
  scene: Scene;
  scale: number;
  /** How broad, against the height. */
  build: number;
  /** How light skin and hair are, so that a face does not come back unchanged. */
  shade: number;
  tint: Color;
  name: string;
  clip: PoseClip;
  /** Seconds since the clip began, and until something else follows. */
  time: number;
  /** How fast this person moves, against the clip. */
  pace: number;
  left: number;
  /** The row that is being left, while the fade lasts. */
  from: number;
  fade: number;
  yaw: number;
  cooldown: number;
  random: () => number;
}

interface Scene {
  /** Somebody is close enough to see it. */
  running: boolean;
  event: CampusEvent;
  x: number;
  y: number;
  z: number;
  radius: number;
  clock: number;
  ball: Mesh | null;
}

/**
 * People who take part in something: players, audiences, customers. Everybody with the same look is drawn at once, close ones in
 * full and the others with a simple body. They come in whenever their file has arrived.
 */
export class EventCrowd {
  readonly root = new Group();
  /** How far away people are drawn, up to where in full, and whether they cast shadows. */
  range = 130;
  fullRange = 16;
  shadows = true;
  /** Tells while it rains whether it does so at a place, else null. People with nothing over their heads have gone inside. */
  raining: ((x: number, z: number) => boolean) | null = null;
  private readonly bodies: Body[] = [];
  private readonly atlases: PoseAtlas[] = [];
  private readonly scenes: Scene[];
  private readonly people: Person[] = [];
  private readonly frustum = new Frustum();
  private readonly projection = new Matrix4();

  constructor(
    events: CampusEvent[],
    private readonly light: (mesh: Mesh) => void,
    ball: Object3D | null = null,
  ) {
    this.root.name = 'events';
    this.scenes = events.map((given) => {
      const event = { ...given, people: mingle(given.people) };
      const n = Math.max(1, event.people.length);
      const mean = (axis: 0 | 1 | 2): number => event.people.reduce((sum, p) => sum + p.position[axis], 0) / n;
      const [x, y, z] = [mean(0), mean(1), mean(2)];
      const radius = Math.max(0, ...event.people.map((p) => Math.hypot(p.position[0] - x, p.position[1] - y, p.position[2] - z))) + REACH;
      return { event, x, y, z, radius, clock: 0, running: false, ball: event.ball.length > 1 ? this.addBall(ball) : null };
    });
  }

  get count(): number {
    return this.people.length;
  }

  /** Seconds since an event began, or null while nobody close enough can see it. */
  clock(id: string): number | null {
    const scene = this.scenes.find(({ event }) => event.id === id);
    return scene?.running ? scene.clock : null;
  }

  /** Brings in the people whose looks this file holds. */
  add(asset: CharacterAsset): void {
    const wanted = new Map<string, { spec: EventPerson; scene: Scene }[]>();
    for (const scene of this.scenes)
      for (const spec of scene.event.people) if (asset.has(spec.model)) wanted.set(spec.model, [...(wanted.get(spec.model) ?? []), { spec, scene }]);
    if (wanted.size === 0) return;
    const atlas = asset.poses();
    atOnce(atlas.bake); // Nothing to do if it has been worked out before.
    if (!this.atlases.includes(atlas)) this.atlases.push(atlas);
    for (const [model, list] of wanted) {
      const layers = (parts: SkinnedMesh[], shadow = false): Layer[] => parts.map((part) => this.layer(part, atlas, list.length, shadow));
      const near = asset.parts(`Crowd_${model}`);
      const simple = asset.parts(`Far_${model}`);
      const far = simple.length > 0 ? simple : near;
      const body: Body = {
        atlas,
        near: layers(near),
        far: layers(far),
        shadow: layers(far, true),
        items: new Map(asset.itemNames.map((name) => [name.slice('Item_'.length), layers(asset.parts(name))])),
        people: [],
      };
      for (const { spec, scene } of list) body.people.push(this.join(spec, scene, atlas, asset.scaleOf(model)));
      this.people.push(...body.people);
      this.bodies.push(body);
    }
  }

  /** `player`: the visitor on foot, to greet and to make way for. */
  update(dt: number, camera: Camera, box: ShadowBox, player: Vector3 | null): void {
    camera.updateMatrixWorld();
    this.frustum.setFromProjectionMatrix(this.projection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const eye = camera.position;
    const seen = new Set<Scene>();
    for (const scene of this.scenes) {
      const { event } = scene;
      const shown = Math.hypot(scene.x - eye.x, scene.y - eye.y, scene.z - eye.z) - scene.radius < this.range;
      scene.running = shown;
      if (scene.ball) scene.ball.visible = shown;
      if (!shown) continue;
      seen.add(scene);
      scene.clock = (scene.clock + dt) % event.period;
      if (scene.ball) fly(event.ball, scene.clock, scene.ball.position);
    }
    for (const body of this.bodies) {
      const counts = { near: 0, far: 0, shadow: 0, items: new Map<string, number>() };
      for (const person of body.people) if (seen.has(person.scene) && !this.away(person)) this.show(person, body, dt, eye, box, player, counts);
      finish(body.near, counts.near);
      finish(body.far, counts.far);
      finish(body.shadow, counts.shadow);
      for (const [name, layers] of body.items) finish(layers, counts.items.get(name) ?? 0);
    }
  }

  /** True when somebody stands close enough to greet. */
  isNear(position: Vector3): boolean {
    return this.neighbour(position) !== null;
  }

  /** The person closest to the visitor waves back. */
  greet(position: Vector3): void {
    const person = this.neighbour(position);
    if (person) person.cooldown = 0;
  }

  /** Keeps the visitor from walking through people. */
  makeRoom(position: Vector3): void {
    for (const person of this.people) {
      if (this.away(person)) continue;
      const [x, y, z] = person.spec.position;
      const dx = position.x - x;
      const dz = position.z - z;
      const distance = Math.hypot(dx, dz);
      if (distance >= ELBOW_ROOM || Math.abs(position.y - y) > 1) continue;
      const push = distance > 1e-3 ? ELBOW_ROOM / distance : 0;
      position.x = push ? x + dx * push : x + ELBOW_ROOM;
      if (push) position.z = z + dz * push;
    }
  }

  dispose(): void {
    for (const { near, far, shadow, items } of this.bodies)
      for (const { mesh } of [...near, ...far, ...shadow, ...[...items.values()].flat()]) {
        mesh.dispose();
        mesh.geometry.dispose();
        mesh.customDepthMaterial?.dispose();
        (mesh.material as Material).dispose();
      }
    for (const { ball } of this.scenes) ball?.geometry.dispose();
    this.root.removeFromParent();
  }

  private away({ spec: { position } }: Person): boolean {
    return this.raining?.(position[0], position[2]) ?? false;
  }

  private neighbour(position: Vector3): Person | null {
    let best: Person | null = null;
    let closest = GREET_RANGE;
    for (const person of this.people) {
      if (this.away(person)) continue;
      const [x, y, z] = person.spec.position;
      const distance = Math.hypot(position.x - x, (position.y - y) * 2, position.z - z);
      if (distance >= closest || !UPRIGHT.has(person.spec.clips[0]) || person.spec.acts.length > 0) continue;
      closest = distance;
      best = person;
    }
    return best;
  }

  private show(
    person: Person, body: Body, dt: number, eye: Vector3, box: ShadowBox, player: Vector3 | null,
    counts: { near: number; far: number; shadow: number; items: Map<string, number> },
  ): void {
    this.act(person, body.atlas, dt, player);
    const [x, y, z] = person.spec.position;
    const cy = y + WAIST;
    const distance = Math.hypot(x - eye.x, cy - eye.y, z - eye.z);
    if (distance > this.range + REACH) return;
    if (this.shadows) {
      const dx = x - box.center.x;
      const dy = cy - box.center.y;
      const dz = z - box.center.z;
      const across = Math.abs(dx * box.right.x + dy * box.right.y + dz * box.right.z);
      const along = Math.abs(dx * box.up.x + dy * box.up.y + dz * box.up.z);
      if (across < box.range + REACH && along < box.range + REACH && (box.reach?.touches(x, cy, z, REACH) ?? true)) write(body.shadow, counts.shadow++, person);
    }
    if (this.frustum.planes.some(({ normal, constant }) => normal.x * x + normal.y * cy + normal.z * z + constant < -REACH)) return;
    if (distance > this.fullRange) return write(body.far, counts.far++, person);
    write(body.near, counts.near++, person);
    const held = body.items.get(person.name);
    if (!held) return;
    const n = counts.items.get(person.name) ?? 0;
    write(held, n, person);
    counts.items.set(person.name, n + 1);
  }

  /** Decides what somebody does now. */
  private act(person: Person, atlas: PoseAtlas, dt: number, player: Vector3 | null): void {
    const { spec, scene } = person;
    person.time += dt * person.pace;
    person.left -= dt;
    person.fade = Math.max(0, person.fade - dt / FADE_SECONDS);
    person.cooldown = Math.max(0, person.cooldown - dt);
    let turn = spec.yaw;
    if (spec.acts.length > 0) {
      // At fixed moments of the event, as in a game, where the ball decides.
      const { clock, event } = scene;
      const now = spec.acts.find(([start, name]) => clock >= start && clock < start + atlas.clip(name, spec.clips[0], 'Idle').duration - FADE_SECONDS);
      const name = now ? now[1] : spec.clips[0];
      if (name !== person.name) begin(person, atlas, name, Infinity);
      if (now) person.time = clock - now[0];
      else if (clock + dt > event.period) person.left = Infinity;
    } else if (person.left <= 0) {
      // The first of the clips is what somebody mostly does.
      const { clips } = spec;
      const next = clips.length > 1 && person.name === clips[0] ? clips[1 + Math.floor(person.random() * (clips.length - 1))] : clips[0];
      begin(person, atlas, next, 3 + person.random() * 7);
    }
    if (player && UPRIGHT.has(spec.clips[0]) && spec.acts.length === 0) {
      const dx = player.x - spec.position[0];
      const dz = player.z - spec.position[2];
      const near = Math.hypot(dx, dz) < GREET_RANGE && Math.abs(player.y - spec.position[1]) < 1.5;
      if (near && person.cooldown === 0 && atlas.has('Wave')) {
        person.cooldown = GREET_COOLDOWN;
        begin(person, atlas, 'Wave', atlas.clip('Wave').duration - FADE_SECONDS);
      }
      if (near && person.cooldown > GREET_COOLDOWN - 5) turn = yawOf(dx, dz);
    }
    person.yaw += clamp(angleDelta(person.yaw, turn), -dt * 2.6, dt * 2.6);
  }

  private join(spec: EventPerson, scene: Scene, atlas: PoseAtlas, scale: number): Person {
    const random = randomFrom(spec.position[0] * 13.7 + spec.position[2] * 7.3 + spec.position[1]);
    const name = spec.clips[0];
    const clip = atlas.clip(name, 'Idle');
    // Players keep the height for which their hands meet the ball.
    const plays = spec.acts.some(([, act]) => act.startsWith('Volley'));
    // Who sits would lose touch with the seat if the height differed much.
    const spread = plays ? 0 : name.startsWith('Sit') ? 0.05 : 0.1;
    const grown = 1 + (random() - 0.5) * spread;
    const build = plays ? 1 : 0.95 + random() ** 1.5 * 0.14;
    return {
      spec, scene, scale: scale * grown, build, shade: 0.88 + random() * 0.17, tint: new Color(spec.tint ?? '#ffffff'), name, clip, time: random() * clip.duration, pace: 0.86 + random() * 0.28, left: random() * 9, from: 0, fade: 0,
      yaw: spec.yaw, cooldown: 0, random,
    };
  }

  private layer(part: SkinnedMesh, atlas: PoseAtlas, capacity: number, shadow: boolean): Layer {
    // Each layer has its own list of people, and shares the shape itself with the others.
    const geometry = new BufferGeometry();
    geometry.setIndex(part.geometry.index);
    for (const [name, attribute] of Object.entries(part.geometry.attributes)) geometry.setAttribute(name, attribute);
    const pose = new InstancedBufferAttribute(new Float32Array(capacity * 4), 4).setUsage(DynamicDrawUsage) as InstancedBufferAttribute;
    const tint = new InstancedBufferAttribute(new Float32Array(capacity * 3), 3).setUsage(DynamicDrawUsage) as InstancedBufferAttribute;
    geometry.setAttribute('aPose', pose);
    geometry.setAttribute('aTint', tint);
    const source = materialsOf(part)[0];
    const material = source.clone();
    if (!shadow) dress(material);
    if (!shadow && hasFace(geometry)) dressFace(material, null);
    followPoses(material, atlas, isHair(material) ? 'hair' : /^skin/i.test(material.name) ? 'skin' : 'body');
    const mesh = new InstancedMesh(geometry, material, capacity);
    mesh.name = part.name;
    mesh.instanceMatrix.setUsage(DynamicDrawUsage);
    mesh.frustumCulled = false; // People are culled one by one.
    mesh.receiveShadow = true;
    mesh.castShadow = shadow;
    if (shadow) {
      const depth = new MeshDepthMaterial({ depthPacking: RGBADepthPacking });
      followPoses(depth, atlas, 'shadow');
      mesh.customDepthMaterial = depth;
      drawOnlyInShadows(mesh);
    }
    this.light(mesh);
    this.root.add(mesh);
    return { mesh, pose, tint };
  }

  private addBall(model: Object3D | null): Mesh {
    let mesh: Mesh | null = null;
    model?.traverse((o) => {
      if (!mesh && isMesh(o)) mesh = new Mesh(o.geometry.clone().applyMatrix4(o.matrixWorld), o.material);
    });
    mesh ??= new Mesh(new SphereGeometry(0.105, 20, 14), new MeshStandardMaterial({ color: '#e8c83a', roughness: 0.6 }));
    mesh.castShadow = true;
    this.light(mesh);
    this.root.add(mesh);
    return mesh;
  }
}

function begin(person: Person, atlas: PoseAtlas, name: string, seconds: number): void {
  if (name === person.name) {
    person.left = seconds;
    return;
  }
  person.from = person.clip.first + (Math.round(rowOf(person)) % person.clip.rows);
  person.fade = 1;
  person.name = name;
  person.clip = atlas.clip(name, person.spec.clips[0], 'Idle');
  person.time = 0;
  person.left = seconds;
}

const rowOf = ({ clip, time }: Person): number => ((time / clip.duration) % 1) * clip.rows;

function write(layers: Layer[], n: number, person: Person): void {
  const { name, clip, fade, from, yaw, scale, build, shade, tint, spec } = person;
  const row = rowOf(person);
  const first = Math.floor(row);
  // While the fade lasts, the old pose blends into the new clip, which is read to the nearest row.
  const fading = fade > 0;
  const a = fading ? from : clip.first + first;
  const b = clip.first + (fading ? first : (first + 1) % clip.rows);
  const mix = fading ? 1 - fade * fade * (3 - 2 * fade) : row - first;
  const face = (name.includes('Talk') ? TALKS : 0) + (name.includes('Wave') || name.includes('Cheer') || name.includes('Clap') ? SMILES : 0) + (/^(Sit|Eat)/.test(name) ? SITS : 0)
    + (spec.acts.length > 0 ? 0 : LOOSE + (name === 'Idle' || name === 'Wave' || name === 'Talk' ? HANGS : 0));
  const s = Math.sin(yaw) * scale * build;
  const c = Math.cos(yaw) * scale * build;
  const [x, y, z] = spec.position;
  for (const { mesh, pose, tint: tints } of layers) {
    const m = mesh.instanceMatrix.array;
    const i = n * 16;
    m[i] = c; m[i + 1] = 0; m[i + 2] = -s; m[i + 3] = 0;
    m[i + 4] = 0; m[i + 5] = scale; m[i + 6] = 0; m[i + 7] = 0;
    m[i + 8] = s; m[i + 9] = 0; m[i + 10] = c; m[i + 11] = 0;
    m[i + 12] = x; m[i + 13] = y; m[i + 14] = z; m[i + 15] = 1;
    pose.setXYZW(n, a, b, mix, shade + face);
    tints.setXYZ(n, tint.r, tint.g, tint.b);
  }
}

function send(attribute: InstancedBufferAttribute, count: number): void {
  attribute.clearUpdateRanges();
  attribute.addUpdateRange(0, count);
  attribute.needsUpdate = true;
}

function finish(layers: Layer[], count: number): void {
  for (const { mesh, pose, tint } of layers) {
    mesh.visible = count > 0;
    mesh.count = count;
    if (count === 0) continue;
    send(mesh.instanceMatrix, count * 16);
    send(pose, count * 4);
    send(tint, count * 3);
  }
}

/** Where a ball is that is hit at the given moments: straight on, and up and down as it falls. Between two equal points somebody holds it. */
export function fly(hits: CampusEvent['ball'], time: number, out: Vector3): Vector3 {
  let i = 0;
  while (i + 1 < hits.length && hits[i + 1][0] <= time) i++;
  const [t0, x0, y0, z0] = hits[i];
  const [t1, x1, y1, z1] = hits[Math.min(i + 1, hits.length - 1)];
  const span = t1 - t0;
  if (span <= 0 || (x0 === x1 && y0 === y1 && z0 === z1)) return out.set(x0, y0, z0);
  const t = Math.min(time - t0, span);
  const rise = (y1 - y0) / span + (GRAVITY * span) / 2;
  return out.set(x0 + ((x1 - x0) * t) / span, y0 + rise * t - (GRAVITY * t * t) / 2, z0 + ((z1 - z0) * t) / span);
}

/** Small repeatable random numbers, so that the same person always behaves the same. */
function randomFrom(seed: number): () => number {
  let a = Math.floor(Math.abs(seed) * 1000) | 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

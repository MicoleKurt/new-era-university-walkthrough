import {
  BufferAttribute, BufferGeometry, type Camera, Color, DynamicDrawUsage, Float32BufferAttribute, Frustum, Group, InstancedBufferAttribute, InstancedMesh, type Material, Matrix4, Mesh, MeshDepthMaterial,
  MeshStandardMaterial, type Object3D, RGBADepthPacking, type SkinnedMesh, SphereGeometry, Vector3,
} from 'three';
import { clamp } from '../core/math';
import { atOnce } from '../core/slices';
import type { CampusEvent } from '../types';
import type { ShadowBox } from '../world/environment';
import { drawOnlyInShadows } from '../world/props';
import { isMesh, materialsOf } from '../world/scene-utils';
import { type Actor, cast, TONES } from './cast';
import { type CharacterAsset, dress, isHair } from './character';
import { converse, gather, type Group as Circle, live, loosenGroups, type Member, memberOf } from './company';
import type { Seen } from './close-faces';
import { lidOf } from './eyes';
import { dressFace, HANGS, HEADS, hasFace, LOOSE, SITS, SMILES, TALKS } from './face';
import { mingle } from './mingle';
import { FINE_RANGE, type FineHair, isStrands } from './fine-hair';
import { followPoses, PoseAtlas, type PoseClip } from './pose-atlas';

const FADE_SECONDS = 0.3;
/** Arms that hang or rest somewhere take longer to get to the next thing. */
const EASY_SECONDS = 0.55;
/** Further away nobody can tell where somebody looks. */
const MIND_RANGE = 45;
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
  /** How many people stand in it in this frame. */
  count: number;
  /** Always holds the same people as another layer, and takes their places from there. */
  follows: boolean;
}

/** The same thing for people nearby, for those further away, and for the shadows of all. */
interface Level {
  near: Layer[];
  far: Layer[];
  shadow: Layer[];
  /** Right in front of the visitor, where that differs from `near`. */
  close?: Layer[];
}

/** One look, shared by everybody who has it. */
interface Body extends Level {
  model: string;
  asset: CharacterAsset;
  atlas: PoseAtlas;
  /** What somebody holds during one clip, by the name of the clip. */
  items: Map<string, Layer[]>;
  people: Person[];
}

interface Person {
  spec: Actor;
  scene: Scene;
  /** Whose head it is now. The one that belongs to the body stands in until the file of the other has arrived. */
  head: string;
  scale: number;
  /** The rows of the atlas for the legs, unless they follow the clip. */
  legs: number;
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
  /** Where this person looks, stands and rests the hands. */
  mind: Member;
  cooldown: number;
}

interface Scene {
  /** Somebody is close enough to see it. */
  running: boolean;
  event: CampusEvent;
  people: Actor[];
  x: number;
  y: number;
  z: number;
  radius: number;
  clock: number;
  ball: Mesh | null;
  minds: Member[];
  circles: Circle[];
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
  /** Heads by the skeleton that moves them and the look they come from. */
  private readonly heads = new Map<PoseAtlas, Map<string, Level>>();
  /** Puts strands on a head once they are there. */
  private readonly toGroom: ((hair: FineHair) => void)[] = [];
  private hair: FineHair | null = null;
  private readonly spectacles = new Map<PoseAtlas, Layer[]>();
  private readonly assets: CharacterAsset[] = [];
  private readonly layers: Layer[] = [];
  private readonly frustum = new Frustum();
  private readonly projection = new Matrix4();

  constructor(
    events: CampusEvent[],
    private readonly light: (mesh: Mesh) => void,
    ball: Object3D | null = null,
  ) {
    this.root.name = 'events';
    this.scenes = events.map((given, salt) => {
      const event = { ...given, people: mingle(given.people) };
      loosenGroups(event.people);
      const n = Math.max(1, event.people.length);
      const mean = (axis: 0 | 1 | 2): number => event.people.reduce((sum, p) => sum + p.position[axis], 0) / n;
      const [x, y, z] = [mean(0), mean(1), mean(2)];
      const radius = Math.max(0, ...event.people.map((p) => Math.hypot(p.position[0] - x, p.position[1] - y, p.position[2] - z))) + REACH;
      const people = cast(event.people, salt);
      const minds = people.map((p) => memberOf(p, randomFrom(p.position[0] * 13.7 + p.position[2] * 7.3 + p.position[1])));
      return { event, people, minds, circles: gather(minds), x, y, z, radius, clock: 0, running: false, ball: event.ball.length > 1 ? this.addBall(ball) : null };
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
    const wanted = new Map<string, { spec: Actor; scene: Scene }[]>();
    for (const scene of this.scenes)
      for (const spec of scene.people) if (asset.has(spec.model)) wanted.set(spec.model, [...(wanted.get(spec.model) ?? []), { spec, scene }]);
    this.assets.push(asset);
    this.lend(asset);
    if (wanted.size === 0) return;
    const atlas = asset.poses();
    atOnce(atlas.bake); // Nothing to do if it has been worked out before.
    if (!this.atlases.includes(atlas)) this.atlases.push(atlas);
    for (const [model, list] of wanted) {
      const layers = (parts: SkinnedMesh[], shadow = false): Layer[] => this.together(parts, (part, first) => this.layer(part, atlas, list.length, shadow, model, first));
      const { near, far } = levels(asset, model, (part) => !isHead(part));
      const body: Body = {
        model,
        asset,
        atlas,
        near: layers(near.map(withoutGlasses)),
        far: layers(far.map(withoutGlasses)),
        shadow: layers(far, true),
        items: new Map(asset.itemNames.map((name) => [name.slice('Item_'.length), layers(asset.parts(name))])),
        people: [],
      };
      for (const { spec, scene } of list) body.people.push(this.join(spec, scene, atlas, model, asset.scaleOf(model)));
      this.people.push(...body.people);
      this.bodies.push(body);
    }
    // Heads: first everybody's own, then those that other files have brought already.
    for (const body of this.bodies) if (body.atlas === atlas) this.fit(body, asset, body.model);
    this.assets.forEach((from) => this.lend(from));
    this.spectaclesOf(asset, atlas);
  }

  /** Puts the heads of a file onto everybody who waits for one of them. */
  private lend(from: CharacterAsset): void {
    for (const body of this.bodies) {
      for (const person of body.people) {
        const { head } = person.spec;
        if (person.head === head || !from.has(head) || !this.fit(body, from, head)) continue;
        person.head = head;
      }
    }
  }

  /** Makes the layers of a head for the skeleton of a body, if they are not there. */
  private fit(body: Body, from: CharacterAsset, head: string): boolean {
    const { atlas } = body;
    const own = this.heads.get(atlas) ?? new Map<string, Level>();
    this.heads.set(atlas, own);
    if (own.has(head)) return true;
    const { near, far } = levels(from, head, isHead);
    if (near.length === 0) return false;
    const many = this.bodies.reduce((n, b) => (b.atlas === atlas ? n + b.people.filter((p) => p.spec.head === head || b.model === head).length : n), 0);
    const made = new Map<SkinnedMesh, SkinnedMesh>();
    const fitted = (part: SkinnedMesh): SkinnedMesh => {
      const known = made.get(part) ?? (from === body.asset && head === body.model ? part : onNeckOf(part, body.asset));
      made.set(part, known);
      return known;
    };
    const layers = (parts: SkinnedMesh[], shadow = false): Layer[] => this.together(parts, (part, first) => this.layer(fitted(part), atlas, many, shadow, '', first));
    // From close by the skin goes with other hair, so it counts for itself.
    const level: Level = { near: near.map((part) => this.layer(fitted(part), atlas, many, false)), far: layers(far), shadow: layers(far, true) };
    own.set(head, level);
    const groom = (hair: FineHair): void => {
      const skin = near.findIndex((part) => !isHair(materialsOf(part)[0]));
      const strands = hair.on(head, near[skin]);
      if (strands) level.close = [level.near[skin], this.layer(fitted(strands), atlas, many, false)];
    };
    this.toGroom.push(groom);
    if (this.hair) groom(this.hair);
    return true;
  }

  /** Gives everybody hair in single strands for those right in front of the visitor, also those who come later. */
  groom(hair: FineHair): void {
    this.hair = hair;
    this.toGroom.forEach((run) => run(hair));
  }

  /** One pair of glasses for all who wear some in a file. */
  private spectaclesOf(asset: CharacterAsset, atlas: PoseAtlas): void {
    if (this.spectacles.has(atlas)) return;
    const people = this.bodies.reduce((n, b) => (b.atlas === atlas ? n + b.people.length : n), 0);
    for (const part of asset.allParts()) {
      const only = glassesOf(part);
      if (!only) continue;
      this.spectacles.set(atlas, [this.layer(only, atlas, people, false)]);
      return;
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
      for (const circle of scene.circles) converse(circle, dt);
    }
    const greets = player && this.neighbour(player);
    for (const body of this.bodies) {
      for (const person of body.people) if (seen.has(person.scene) && !this.away(person)) this.show(person, body, dt, eye, box, player, person === greets);
    }
    this.layers.forEach(finish);
  }

  /** The faces up to this far from the eye. */
  *faces(eye: Vector3, reach: number): Generator<Seen> {
    for (const body of this.bodies) {
      for (const person of body.people) {
        const [x, y, z] = person.spec.position;
        const range = Math.hypot(x - eye.x, y + (person.name.startsWith('Sit') ? 1.15 : 1.5) - eye.y, z - eye.z);
        if (range > reach || !person.scene.running || this.away(person)) continue;
        const skin = this.heads.get(body.atlas)?.get(person.head)?.near.find(({ mesh }) => !isHair(mesh.material as Material));
        if (skin) yield { look: person.head, range, material: skin.mesh.material as MeshStandardMaterial };
      }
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
    for (const { mesh } of this.layers) {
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
    person: Person, body: Body, dt: number, eye: Vector3, box: ShadowBox, player: Vector3 | null, greets: boolean,
  ): void {
    this.act(person, body.atlas, dt, eye, player, greets);
    const [x, y, z] = person.spec.position;
    const cy = y + WAIST;
    const distance = Math.hypot(x - eye.x, cy - eye.y, z - eye.z);
    if (distance > this.range + REACH) return;
    const head = this.heads.get(body.atlas)?.get(person.head);
    const put = (level: 'far' | 'shadow'): void => {
      write(body[level], person);
      if (head) write(head[level], person);
    };
    if (this.shadows) {
      const dx = x - box.center.x;
      const dy = cy - box.center.y;
      const dz = z - box.center.z;
      const across = Math.abs(dx * box.right.x + dy * box.right.y + dz * box.right.z);
      const along = Math.abs(dx * box.up.x + dy * box.up.y + dz * box.up.z);
      if (across < box.range + REACH && along < box.range + REACH && (box.reach?.touches(x, cy, z, REACH) ?? true)) put('shadow');
    }
    if (this.frustum.planes.some(({ normal, constant }) => normal.x * x + normal.y * cy + normal.z * z + constant < -REACH)) return;
    if (distance > this.fullRange) return put('far');
    write(body.near, person);
    if (head) write((distance < FINE_RANGE && head.close) || head.near, person);
    const glasses = person.spec.glasses && this.spectacles.get(body.atlas);
    if (glasses) write(glasses, person);
    const held = body.items.get(person.name);
    if (held) write(held, person);
  }

  /** Decides what somebody does now. */
  private act(person: Person, atlas: PoseAtlas, dt: number, eye: Vector3, player: Vector3 | null, greets: boolean): void {
    const { spec, scene, mind } = person;
    person.time += dt * person.pace;
    person.left -= dt;
    person.fade = Math.max(0, person.fade - dt / (mind.free ? EASY_SECONDS : FADE_SECONDS));
    person.cooldown = Math.max(0, person.cooldown - dt);
    const [x, , z] = spec.position;
    if (Math.abs(x - eye.x) < MIND_RANGE && Math.abs(z - eye.z) < MIND_RANGE) live(mind, dt, player, (name) => atlas.clip(name, 'Idle').duration);
    if (spec.acts.length > 0) {
      // At fixed moments of the event, as in a game, where the ball decides.
      const { clock, event } = scene;
      const now = spec.acts.find(([start, name]) => clock >= start && clock < start + atlas.clip(name, spec.clips[0], 'Idle').duration - FADE_SECONDS);
      const name = now ? now[1] : spec.clips[0];
      if (name !== person.name) begin(person, atlas, name, Infinity);
      if (now) person.time = clock - now[0];
      else if (clock + dt > event.period) person.left = Infinity;
    } else if (mind.free) {
      if (greets && person.cooldown === 0 && atlas.has('Wave')) {
        // One of a group waves, the others look up.
        person.cooldown = GREET_COOLDOWN;
        mind.clip = 'Wave';
        mind.left = atlas.clip('Wave').duration - EASY_SECONDS;
        for (const other of mind.group?.members ?? [mind]) {
          if (other === mind || mind.random() < 0.7) [other.eyes, other.eyesLeft] = ['visitor', other === mind ? 4 : 1 + mind.random() * 2];
          for (const p of this.people) if (p.mind === other) p.cooldown = GREET_COOLDOWN;
        }
      }
      if (mind.clip !== person.name) begin(person, atlas, mind.clip, Infinity);
    } else if (person.left <= 0) {
      // The first of the clips is what somebody mostly does.
      const { clips } = spec;
      const next = clips.length > 1 && (person.name === clips[0] || person.name.startsWith(clips[0]) || mind.rests.includes(person.name)) ? clips[1 + Math.floor(mind.random() * (clips.length - 1))] : clips[0] === 'Sit' ? mind.rests[Math.floor(mind.random() * mind.rests.length)] : clips[0];
      begin(person, atlas, next === 'Cheer' && mind.random() < 0.55 && atlas.has('CheerOne') ? 'CheerOne' : next, 3 + mind.random() * 7);
    }
  }

  private join(spec: Actor, scene: Scene, atlas: PoseAtlas, model: string, scale: number): Person {
    const mind = scene.minds[scene.people.indexOf(spec)];
    const random = randomFrom(spec.position[0] * 3.1 + spec.position[2] * 17.9);
    const name = mind.clip;
    const clip = atlas.clip(name, 'Idle');
    // Players keep the height for which their hands meet the ball.
    const plays = spec.acts.some(([, act]) => act.startsWith('Volley'));
    // Who sits would lose touch with the seat if the height differed much.
    const spread = plays ? 0 : name.startsWith('Sit') ? 0.05 : 0.1;
    const grown = 1 + (random() - 0.5) * spread;
    const build = plays ? 1 : 0.95 + random() ** 1.5 * 0.14;
    return {
      spec, scene, head: model, scale: scale * grown, legs: atlas.clip(mind.stance ?? mind.seat ?? 'Idle', 'Idle').first, build, shade: shadeOf(spec.head, random()), tint: new Color(spec.tint ?? '#ffffff'), name, clip, time: random() * clip.duration, pace: 0.86 + random() * 0.28, left: random() * 9, from: 0, fade: 0, mind, cooldown: 0,
    };
  }

  /** The parts of one body always stand in the same places, which then go to the graphics card once and not for each part. */
  private together(parts: SkinnedMesh[], make: (part: SkinnedMesh, first: Layer | null) => Layer): Layer[] {
    const out: Layer[] = [];
    for (const part of parts) out.push(make(part, out[0] ?? null));
    return out;
  }

  private layer(part: SkinnedMesh, atlas: PoseAtlas, capacity: number, shadow: boolean, look = '', first: Layer | null = null): Layer {
    // Each layer has its own list of people, and shares the shape itself with the others.
    const geometry = new BufferGeometry();
    geometry.setIndex(part.geometry.index);
    for (const [name, attribute] of Object.entries(part.geometry.attributes)) geometry.setAttribute(name, attribute);
    const pose = first?.pose ?? new InstancedBufferAttribute(new Float32Array(capacity * 4), 4).setUsage(DynamicDrawUsage) as InstancedBufferAttribute;
    const tint = first?.tint ?? new InstancedBufferAttribute(new Float32Array(capacity * 3), 3).setUsage(DynamicDrawUsage) as InstancedBufferAttribute;
    geometry.setAttribute('aPose', pose);
    geometry.setAttribute('aTint', tint);
    const source = materialsOf(part)[0];
    const material = source.clone();
    if (!shadow) dress(material);
    if (!shadow && hasFace(geometry)) dressFace(material, null, lidOf(part.geometry));
    followPoses(material, atlas, isStrands(material) ? 'strands' : isHair(material) ? 'hair' : /^skin/i.test(material.name) ? 'skin' : /^LACE/.test(material.name) ? 'plain' : 'body', look);
    const mesh = new InstancedMesh(geometry, material, capacity);
    mesh.name = part.name;
    if (first) mesh.instanceMatrix = first.mesh.instanceMatrix;
    else mesh.instanceMatrix.setUsage(DynamicDrawUsage);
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
    const layer = { mesh, pose, tint, count: 0, follows: first !== null };
    this.layers.push(layer);
    return layer;
  }

  private addBall(model: Object3D | null): Mesh {
    let mesh: Mesh | null = null;
    model?.traverse((o) => {
      if (mesh || !isMesh(o)) return;
      // The file keeps places as whole numbers. Moved into metres they would all become 0, and nobody would see the ball.
      const shape = o.geometry.clone();
      const at = shape.getAttribute('position');
      shape.setAttribute('position', new Float32BufferAttribute(Array.from({ length: at.count * 3 }, (_, i) => at.getComponent(Math.floor(i / 3), i % 3)), 3));
      mesh = new Mesh(shape.applyMatrix4(o.matrixWorld), o.material);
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

function write(layers: Layer[], person: Person): void {
  const { name, clip, fade, from, scale, build, shade, tint, spec, mind } = person;
  const { yaw } = spec;
  const row = rowOf(person);
  const first = Math.floor(row);
  // While the fade lasts, the old pose blends into the new clip, which is read to the nearest row.
  const fading = fade > 0;
  const a = fading ? from : clip.first + first;
  const b = clip.first + (fading ? first : (first + 1) % clip.rows);
  const mix = fading ? 1 - fade * fade * (3 - 2 * fade) : row - first;
  const face = ((mind.free ? mind.speaks : /Talk|Speak/.test(name)) ? TALKS : 0) + (name.includes('Wave') || name.includes('Cheer') || name.includes('Clap') ? SMILES : 0) + (/^(Sit|Eat)/.test(name) ? SITS : 0)
    + (spec.acts.length > 0 ? 0 : LOOSE + (name === 'Idle' || name === 'Wave' || name.startsWith('Talk') && name !== 'TalkFold' ? HANGS : 0)) + Math.max(0, LOOKS.indexOf(person.head)) * HEADS;
  const s = Math.sin(yaw) * scale * build;
  const c = Math.cos(yaw) * scale * build;
  const [x, y, z] = spec.position;
  const legs = mind.stance || (mind.seat && name.startsWith('Sit')) ? person.legs + 1 : 0;
  const [left, down, waist] = mind.look;
  for (const layer of layers) {
    const { mesh, pose, tint: tints } = layer;
    const n = layer.count++;
    if (layer.follows) continue;
    const m = mesh.instanceMatrix.array;
    const i = n * 16;
    // The matrix has places that are always 0. The shader takes these out again, see crowdPlace() in pose-atlas.ts.
    m[i] = c; m[i + 1] = legs; m[i + 2] = -s; m[i + 3] = left;
    m[i + 4] = 0; m[i + 5] = scale; m[i + 6] = 0; m[i + 7] = down;
    m[i + 8] = s; m[i + 9] = mind.weight; m[i + 10] = c; m[i + 11] = waist;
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

/** Sends what write() has put into a layer, and empties it for the next frame. */
function finish(layer: Layer): void {
  const { mesh, pose, tint, count } = layer;
  layer.count = 0;
  mesh.visible = count > 0;
  mesh.count = count;
  if (count === 0 || layer.follows) return;
  send(mesh.instanceMatrix, count * 16);
  send(pose, count * 4);
  send(tint, count * 3);
}

const LOOKS = Object.keys(TONES);
/** Fair skin may be a little darker, brown skin a little fairer: from chinita to morena, and nobody beyond either end. */
const shadeOf = (head: string, chance: number): number => ((TONES[head]?.[0] ?? 0.3) < 0.24 ? 1.02 + chance * 0.18 : 0.92 + chance * 0.16);
const isHead = (part: SkinnedMesh): boolean => /^(skin|hair)/i.test(materialsOf(part)[0].name);

/** The full and the simple shapes of a look, or of its head alone. */
function levels(asset: CharacterAsset, model: string, wanted: (part: SkinnedMesh) => boolean): { near: SkinnedMesh[]; far: SkinnedMesh[] } {
  const near = asset.parts(`Crowd_${model}`).filter(wanted);
  const far = asset.parts(`Far_${model}`).filter(wanted);
  return { near, far: far.length > 0 ? far : near };
}

/** A copy of a mesh with another shape. The copy keeps its material and its place among the bones. */
function reshaped(part: SkinnedMesh, geometry: BufferGeometry): SkinnedMesh {
  const copy = part.clone();
  copy.geometry = geometry;
  return copy;
}

function shareOf(geometry: BufferGeometry): BufferGeometry {
  const out = new BufferGeometry();
  out.setIndex(geometry.index);
  for (const [name, attribute] of Object.entries(geometry.attributes)) out.setAttribute(name, attribute);
  return out;
}

/** A head for the body of another look, maybe from another file: bones are found by their names, and it moves to where the neck of this file is. */
function onNeckOf(part: SkinnedMesh, asset: CharacterAsset): SkinnedMesh {
  const to = asset.parts(`Crowd_${asset.people[0]}`)[0].skeleton;
  const { bones } = part.skeleton;
  const neck = (skeleton: SkinnedMesh['skeleton']): Vector3 => {
    const i = skeleton.bones.findIndex((b) => b.name === 'neck');
    return new Vector3().setFromMatrixPosition(skeleton.boneInverses[i].clone().invert());
  };
  const shift = neck(to).sub(neck(part.skeleton));
  const names = new Map(to.bones.map((b, i) => [b.name, i]));
  const chest = names.get('chest') ?? 0;
  const geometry = shareOf(part.geometry);
  const from = geometry.getAttribute('position');
  const at = new Float32Array(from.count * 3);
  const normal = geometry.getAttribute('normal');
  const base = neck(part.skeleton).y;
  for (let i = 0; i < from.count; i++) {
    // Collars were cut for another chest, so the skin below them draws back by up to twelve millimetres.
    const sink = 0.012 * clamp((base + 0.03 - from.getY(i)) / 0.05, 0, 1);
    at.set([from.getX(i) + shift.x - normal.getX(i) * sink, from.getY(i) + shift.y - normal.getY(i) * sink, from.getZ(i) + shift.z - normal.getZ(i) * sink], i * 3);
  }
  geometry.setAttribute('position', new BufferAttribute(at, 3));
  const old = geometry.getAttribute('skinIndex');
  const index = new Uint16Array(old.count * 4);
  for (let i = 0; i < old.count; i++) for (let k = 0; k < 4; k++) index[i * 4 + k] = names.get(bones[old.getComponent(i, k)]?.name ?? '') ?? chest;
  geometry.setAttribute('skinIndex', new BufferAttribute(index, 4));
  return reshaped(part, geometry);
}

/** Which triangles of a body are glasses: dark wire that hangs on the head and nowhere else. A cap is higher up. */
function wire(part: SkinnedMesh): ((i: number) => boolean) | null {
  const { geometry, skeleton } = part;
  if (!/^BODY_(f6|m4|m11)$/.test(materialsOf(part)[0].name)) return null;
  const head = skeleton.bones.findIndex((b) => b.name === 'head');
  const [uv, bone, weight] = ['uv', 'skinIndex', 'skinWeight'].map((name) => geometry.getAttribute(name));
  return (i) => Math.abs(uv.getX(i) - 0.762) < 0.006 && Math.abs(uv.getY(i) - 0.064) < 0.006 && bone.getX(i) === head && weight.getX(i) > 0.6;
}
function cut(part: SkinnedMesh, keep: (i: number) => boolean): SkinnedMesh | null {
  const { index } = part.geometry;
  if (!index) return null;
  const kept: number[] = [];
  for (let i = 0; i < index.count; i += 3) if (keep(index.getX(i))) kept.push(index.getX(i), index.getX(i + 1), index.getX(i + 2));
  if (kept.length === 0) return null;
  const geometry = shareOf(part.geometry);
  geometry.setIndex(kept);
  return reshaped(part, geometry);
}
const glassesOf = (part: SkinnedMesh): SkinnedMesh | null => {
  const is = wire(part);
  return is && cut(part, is);
};
const withoutGlasses = (part: SkinnedMesh): SkinnedMesh => {
  const is = wire(part);
  return (is && cut(part, (i) => !is(i))) ?? part;
};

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

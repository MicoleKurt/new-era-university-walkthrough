import { Group, type Mesh, type Vector3 } from 'three';
import { angleDelta, clamp, damp, turnToward, yawOf } from '../core/math';
import type { NpcSpec } from '../types';
import type { CollisionWorld } from '../world/collision';
import { SHADOW_ONLY, type ShadowReach } from '../world/shadow-reach';
import type { Character } from './character';
import type { FineHair } from './fine-hair';
import { LoopPath } from './npc-path';

const GREET_RANGE = 2.6;
const LEAVE_RANGE = 3.6;
const GREET_COOLDOWN = 14;
const GREET_SECONDS = 3.2;
const LOOK_AHEAD = 0.9;
/** Who comes nearer than this is in the way. */
const IN_THE_WAY = 1.3;
/** Whoever stands turns the body only when the head cannot do it alone. */
const HEAD_ONLY = 0.75;
const EYES = 1.5;
const FULL_RATE_RANGE = 35;
/** A student with an umbrella fits into a ball of this radius around the chest. */
const REACH = 1.6;
const CHEST = 1.1;

export interface Npc {
  character: Character;
  meshes: Mesh[];
  path: LoopPath;
  along: number;
  speed: number;
  walkSpeed: number;
  /** Where a standing student looks when nobody is near. */
  home: number;
  yaw: number;
  greeting: number;
  cooldown: number;
  greeted: boolean;
  /** Seconds for which this student looks at the visitor while passing. */
  glance: number;
  /** Seconds until it is the turn of somebody else to talk, and whether it is this one's. */
  words: number;
  speaks: boolean;
  turning: boolean;
  y: number;
  groundTimer: number;
  skipped: number;
  /** In the picture, and not only by the shadow. */
  seen: boolean;
  /** The student this one walks with, and the place beside that one. */
  leader: Npc | null;
  left: number;
  behind: number;
  /** Everybody who walks with this student. They stop together. */
  party: Npc[];
}

/** Students who walk loops, and stop to wave when the player comes close. */
export class NpcCrowd {
  readonly root = new Group();
  private readonly npcs: Npc[] = [];
  private frame = 0;
  private clock = 0;
  private range = 130;
  private shadowRange = 28;
  /** Tells while it rains whether it does so at a place, else null. */
  raining: ((x: number, z: number) => boolean) | null = null;
  private wasRaining = false;
  private hair: FineHair | null = null;

  constructor(
    private readonly world: CollisionWorld,
    private readonly light: (mesh: Mesh) => void = () => undefined,
  ) {
    this.root.name = 'npcs';
  }

  /** `create` makes the person for a spec. `first`: the place of these in the list of all, where they come one by one. */
  add(specs: NpcSpec[], create: (model: string, tint: number) => Character, first = 0): void {
    specs.forEach((spec, k) => {
      const i = first + k;
      const path = new LoopPath(spec.path);
      const character = create(spec.model, clamp(spec.tint, 0.02, 1));
      // Golden-ratio offsets spread students who share a path.
      const leader = spec.with ? this.npcs[spec.with.index] : null;
      const along = !path.walkable ? 0 : (leader?.along ?? spec.start ?? i * 0.618 * path.length) % path.length;
      const [x, y, z] = path.walkable ? path.at(along) : (spec.path[0] ?? [0, 0, 0]);
      character.root.position.set(x, y, z);
      this.root.add(character.root);
      const meshes: Mesh[] = [];
      character.eachMesh((mesh) => meshes.push(mesh));
      if (this.hair) character.groom(this.hair, this.light);
      const npc: Npc = {
        character, meshes, path, along, walkSpeed: spec.speed, speed: 0, home: spec.yaw, yaw: spec.yaw, greeting: 0, cooldown: 0,
        greeted: false, glance: 0, words: i % 5, speaks: false, turning: false, y, groundTimer: i * 0.05, skipped: 0, seen: true,
        leader, left: spec.with?.left ?? 0, behind: spec.with?.behind ?? 0, party: [],
      };
      leader?.party.push(npc);
      this.npcs[i] = npc;
      // Nobody walks in step with the others.
      character.update((i * 0.37) % 1.1, spec.speed);
    });
  }

  /** Gives everybody hair in single strands, also those who come later. */
  groom(hair: FineHair): void {
    this.hair = hair;
    this.npcs.forEach((npc) => npc.character.groom(hair, this.light));
  }

  /** Limits how far away students are drawn, and how far they cast shadows. */
  setRange(range: number, shadowRange: number): void {
    this.range = range;
    this.shadowRange = shadowRange;
  }

  /** Everybody in the picture up to this far from the eye. */
  *near(eye: Vector3, reach: number): Generator<{ character: Character; range: number }> {
    for (const npc of this.npcs) {
      if (!npc?.seen) continue;
      const { x, y, z } = npc.character.root.position;
      const range = Math.hypot(x - eye.x, y + EYES - eye.y, z - eye.z);
      if (range < reach) yield { character: npc.character, range };
    }
  }

  /** Who walks about, for the sound of steps and talk. Some may still be missing. */
  get walkers(): readonly Npc[] {
    return this.npcs;
  }

  get count(): number {
    return this.npcs.reduce((n) => n + 1, 0); // Some may still be missing.
  }

  /** The nearest student the player could greet, or -1. */
  nearestTo(p: Vector3): number {
    let best = -1;
    let bestDistance = GREET_RANGE;
    this.npcs.forEach((npc, i) => {
      const d = npc.character.root.position.distanceTo(p);
      if (d < bestDistance) {
        bestDistance = d;
        best = i;
      }
    });
    return best;
  }

  greet(index: number): void {
    const npc = this.npcs[index];
    if (npc) startGreeting(npc);
  }

  /** `view`: what the camera sees. Without it everybody counts as seen. */
  update(dt: number, player: Vector3 | null, eye: Vector3, view: ShadowReach | null = null): void {
    this.frame++;
    this.clock += dt;
    this.npcs.forEach((npc, i) => {
      const { x, y, z } = npc.character.root.position;
      const range = npc.character.root.position.distanceTo(eye);
      const seen = range < this.range && (view?.sees(x, y + CHEST, z, REACH) ?? true);
      const casts = range < this.shadowRange && (view?.touches(x, y + CHEST, z, REACH) ?? true);
      npc.character.root.visible = seen || casts;
      npc.character.seenFrom(seen ? range : Infinity);
      if (npc.seen !== seen) {
        npc.seen = seen;
        for (const mesh of npc.meshes) mesh.layers.set(seen ? 0 : SHADOW_ONLY);
      }
      if (npc.meshes[0]?.castShadow !== casts) for (const mesh of npc.meshes) mesh.castShadow = casts;
      // Far students, and those behind the camera, move at a third of the frame rate. Nobody can see the difference.
      npc.skipped += dt;
      if ((range > FULL_RATE_RANGE || !(seen || casts)) && (this.frame + i) % 3 !== 0) return;
      const step = npc.skipped;
      if (this.raining || this.wasRaining) {
        npc.character.shelter(this.raining?.(x, z) ?? false, this.light);
      }
      npc.skipped = 0;
      this.updateOne(npc, step, player);
    });
    this.wasRaining = this.raining !== null;
  }

  dispose(): void {
    this.npcs.forEach((npc) => npc.character.dispose());
    this.root.removeFromParent();
  }

  private updateOne(npc: Npc, dt: number, player: Vector3 | null): void {
    const position = npc.character.root.position;
    const [fromX, fromZ] = [position.x, position.z];
    const near = player ? position.distanceTo(player) : Infinity;
    npc.cooldown = Math.max(0, npc.cooldown - dt);
    npc.glance = Math.max(0, npc.glance - dt);
    if (npc.greeting === 0 && near < GREET_RANGE && npc.cooldown === 0) {
      // Most people look up and walk on. Who has somebody right in front stops, and only one of a group does the waving.
      const group = npc.leader ?? npc;
      const taken = [group, ...group.party].some((friend) => friend !== npc && friend.greeting > 0);
      if (!taken && (near < IN_THE_WAY || !npc.path.walkable || Math.random() < 0.3)) startGreeting(npc);
      else {
        npc.cooldown = GREET_COOLDOWN;
        npc.glance = 1.2 + Math.random() * 1.6;
      }
    }
    if (npc.greeting > 0) {
      npc.greeting = Math.max(0, npc.greeting - dt);
      // Stay while someone stands right here, rather than walk through them.
      if (npc.greeting === 0 && near < 1.2) npc.greeting = 0.5;
      if (near > LEAVE_RANGE) npc.greeting = 0;
    }

    const group = npc.leader ?? npc;
    const stopped = group.greeting > 0 || group.party.some((friend) => friend.greeting > 0) || !npc.path.walkable;
    npc.speed += ((stopped ? 0 : npc.walkSpeed) - npc.speed) * damp(6, dt);
    if (stopped && npc.speed < 0.02) npc.speed = 0;

    if (npc.path.walkable) this.advance(npc, dt);
    let wantedYaw = npc.path.walkable ? npc.yaw : npc.home;
    if (npc.greeting > 0 && player) {
      const to = yawOf(player.x - position.x, player.z - position.z);
      const off = Math.abs(angleDelta(npc.yaw, to));
      if (off > HEAD_ONLY) npc.turning = true;
      else if (off < 0.25) npc.turning = false;
      wantedYaw = npc.turning ? to : npc.yaw;
      if (!npc.greeted && npc.speed < 0.15) {
        npc.greeted = true;
        npc.character.wave();
      }
    } else if (npc.path.walkable) {
      const [ax, , az] = npc.path.at(npc.along + LOOK_AHEAD);
      wantedYaw = yawOf(ax - position.x, az - position.z);
    }
    const before = npc.yaw;
    npc.yaw = turnToward(npc.yaw, wantedYaw, 6, npc.speed > 0.5 ? 4 : 2.4, dt);
    npc.character.root.rotation.y = npc.yaw;
    this.chat(npc, dt);
    npc.character.talk((npc.greeting > 0 && npc.greeted) || npc.speaks ? 1 : 0);
    this.look(npc, player);
    // The feet go by the way that was really made, also where friends walk around a corner.
    const made = dt > 0 ? Math.hypot(position.x - fromX, position.z - fromZ) / dt : 0;
    npc.character.update(dt, npc.path.walkable ? Math.min(made, 2.2) : 0, dt > 0 ? angleDelta(before, npc.yaw) / dt : 0);
  }

  /** Friends who walk together talk one after the other. */
  private chat(npc: Npc, dt: number): void {
    if (npc.leader || npc.party.length === 0) return;
    npc.words -= dt;
    if (npc.words > 0) return;
    const all = [npc, ...npc.party];
    const last = all.findIndex((friend) => friend.speaks);
    all.forEach((friend) => (friend.speaks = false));
    npc.words = 1 + Math.random() * 2.5;
    if (Math.random() < 0.25) return;
    all[(last + 1 + Math.floor(Math.random() * (all.length - 1))) % all.length].speaks = true;
    npc.words += 2 + Math.random() * 5;
  }

  private look(npc: Npc, player: Vector3 | null): void {
    const { position } = npc.character.root;
    const group = npc.leader ?? npc;
    let to: Vector3 | null = null;
    let share = 1;
    if (player && (npc.greeting > 0 || npc.glance > 0 || group.party.concat(group).some((friend) => friend.greeting > 0))) to = player;
    else if (group.party.length > 0) {
      // Whoever walks looks at the way as well, so nobody watches a friend for long.
      const speaker = [group, ...group.party].find((friend) => friend.speaks);
      const other = speaker === npc ? (npc === group ? group.party[0] : group) : speaker;
      if (other && Math.sin(this.clock * (0.9 + npc.walkSpeed * 0.3) + npc.home + npc.left * 9) > (npc.speaks ? 0.25 : -0.1)) {
        to = other.character.root.position;
        share = 0.85;
      }
    }
    if (!to) return npc.character.regard(0, 0, 0);
    const [x, z] = [to.x - position.x, to.z - position.z];
    const left = angleDelta(npc.yaw, yawOf(x, z));
    // Nobody looks over the shoulder for long.
    if (Math.abs(left) > 1.9) return npc.character.regard(0, 0, 0);
    npc.character.regard(left, Math.atan2(position.y - to.y, Math.max(0.5, Math.hypot(x, z)) * EYES) * 0.6, share);
  }

  private advance(npc: Npc, dt: number): void {
    const position = npc.character.root.position;
    npc.along = npc.leader ? npc.leader.along - npc.behind : (npc.along + npc.speed * dt) % npc.path.length;
    const [px, ty, pz] = npc.path.at(npc.along);
    const [ax, , az] = npc.path.at(npc.along + LOOK_AHEAD);
    const length = Math.hypot(ax - px, az - pz) || 1;
    // To the left of somebody who walks along (x, z) lies (z, -x).
    const tx = px + ((az - pz) / length) * npc.left;
    const tz = pz - ((ax - px) / length) * npc.left;
    // Trail the path point a little, which rounds the corners off.
    const follow = damp(5, dt);
    position.x += (tx - position.x) * follow;
    position.z += (tz - position.z) * follow;
    npc.groundTimer -= dt;
    if (npc.groundTimer <= 0) {
      npc.groundTimer = 0.12;
      npc.y = this.world.ground(position.x, ty + 0.6, position.z, 1.4)?.y ?? ty;
    }
    position.y += (npc.y - position.y) * damp(12, dt);
  }
}

function startGreeting(npc: Npc): void {
  npc.greeting = GREET_SECONDS;
  npc.cooldown = GREET_COOLDOWN;
  npc.greeted = false;
}

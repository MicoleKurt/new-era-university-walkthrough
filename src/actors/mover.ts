import { Vector3 } from 'three';
import { clamp, damp, turnToward, yawOf } from '../core/math';
import type { CollisionWorld } from '../world/collision';

export const WALK_SPEED = 1.4;
export const RUN_SPEED = 4.0;
export const STEP_UP = 0.35;

const RADIUS = 0.3;
const HEIGHT = 1.7;
const STEP_DOWN = 0.4;
const GRAVITY = 18;
const TERMINAL = 30;
const MIN_NORMAL_Y = Math.cos((50 * Math.PI) / 180);
const SUBSTEP = 1 / 60;
const VOID_DEPTH = 12;
const FOOT_RING = RADIUS * 0.6;

/**
 * The player's body. The capsule floats `STEP_UP` above the feet, so kerbs and stairs pass under
 * it, while a ground probe carries the feet over them. Anything taller meets the capsule or the
 * step limit and blocks. Has no rendering code, so it runs in unit tests.
 */
export class Mover {
  readonly position = new Vector3();
  readonly velocity = new Vector3();
  yaw = 0;
  grounded = false;
  /** Height for drawing: `position.y` with the snap of each stair smoothed out. */
  visualY = 0;

  private readonly safe = new Vector3();
  private readonly pendingSafe = new Vector3();
  private safeAge = 0;
  private remainder = 0;
  private readonly previous = new Vector3();

  constructor(
    private readonly world: CollisionWorld,
    private readonly spawn: Vector3,
    private readonly onRespawn: () => void = () => {},
  ) {
    this.teleport(spawn, 0);
  }

  get speed(): number {
    return Math.hypot(this.velocity.x, this.velocity.z);
  }

  teleport(to: Vector3, yaw: number): void {
    this.position.copy(to);
    // Look for the floor from just above, so a point authored slightly under it still lands on top.
    const hit = this.world.ground(to.x, to.y + 1.2, to.z, 6);
    if (hit) this.position.y = hit.y;
    this.velocity.set(0, 0, 0);
    this.yaw = yaw;
    this.visualY = this.position.y;
    this.grounded = hit !== null;
    this.safe.copy(this.position);
    this.pendingSafe.copy(this.position);
    this.safeAge = 0;
    this.remainder = 0;
  }

  /** `wishX`, `wishZ`: wanted direction in world space, length 0 to 1. */
  update(dt: number, wishX: number, wishZ: number, run: boolean): void {
    this.remainder += dt;
    let steps = 0;
    while (this.remainder >= SUBSTEP - 1e-9 && steps < 12) {
      this.step(SUBSTEP, wishX, wishZ, run);
      this.remainder -= SUBSTEP;
      steps++;
    }
    this.remainder = clamp(this.remainder, 0, SUBSTEP);
    const gap = this.position.y - this.visualY;
    this.visualY = Math.abs(gap) > 0.6 || !this.grounded ? this.position.y : this.visualY + gap * damp(16, dt);
  }

  private step(dt: number, wishX: number, wishZ: number, run: boolean): void {
    const { position, velocity, previous } = this;
    const length = Math.hypot(wishX, wishZ);
    const speed = (run ? RUN_SPEED : WALK_SPEED) * Math.min(1, length);
    const ux = length > 0 ? wishX / length : 0;
    const uz = length > 0 ? wishZ / length : 0;

    const rate = damp(!this.grounded ? 1.5 : length > 0 ? 9 : 12, dt);
    velocity.x += (ux * speed - velocity.x) * rate;
    velocity.z += (uz * speed - velocity.z) * rate;
    if (length === 0 && this.speed < 0.02) velocity.x = velocity.z = 0;
    if (length > 0) this.yaw = turnToward(this.yaw, yawOf(ux, uz), 11, 9, dt);

    previous.copy(position);
    position.x += velocity.x * dt;
    position.z += velocity.z * dt;
    this.world.resolveWalls(position, RADIUS, STEP_UP, HEIGHT);
    if (!this.canStandAt(position, previous.y)) this.slideOrStop();

    // Report the speed really reached, so the legs stop when a wall does.
    const realX = (position.x - previous.x) / dt;
    const realZ = (position.z - previous.z) / dt;
    if (Math.hypot(realX, realZ) < this.speed) {
      velocity.x = realX;
      velocity.z = realZ;
    }

    this.settle(dt);
    this.guard(dt);
  }

  /** False over a drop with no floor, in front of too high a step, and on slopes that are too steep. */
  private canStandAt(p: Vector3, feetY: number): boolean {
    const from = HEIGHT * 0.8;
    const hit = this.world.ground(p.x, feetY + from, p.z, from + VOID_DEPTH);
    if (!hit) return false;
    const rise = hit.y - feetY;
    if (rise > STEP_UP) return false;
    return !(this.grounded && rise > 0.002 && hit.normalY < MIN_NORMAL_Y);
  }

  private slideOrStop(): void {
    const { position, previous } = this;
    const { x, z } = position;
    position.set(x, previous.y, previous.z);
    if (this.canStandAt(position, previous.y)) return;
    position.set(previous.x, previous.y, z);
    if (this.canStandAt(position, previous.y)) return;
    position.copy(previous);
  }

  private settle(dt: number): void {
    const { position, velocity } = this;
    const reach = this.grounded ? STEP_DOWN : Math.max(0, -velocity.y * dt) + 0.02;
    const floor = this.probe(reach);
    if (floor !== null) {
      position.y = floor;
      velocity.y = 0;
      this.grounded = true;
      return;
    }
    this.grounded = false;
    velocity.y = Math.max(-TERMINAL, velocity.y - GRAVITY * dt);
    position.y += velocity.y * dt;
  }

  /** Highest walkable surface under the foot ring, from one step above the feet to `reach` below. */
  private probe(reach: number): number | null {
    const { x, y, z } = this.position;
    const above = STEP_UP + 0.01;
    let best: number | null = null;
    for (let i = 0; i < 5; i++) {
      const a = (i * Math.PI) / 2;
      const r = i === 4 ? 0 : FOOT_RING;
      const hit = this.world.ground(x + Math.cos(a) * r, y + above, z + Math.sin(a) * r, reach + above);
      if (!hit || hit.normalY < MIN_NORMAL_Y) continue;
      if (best === null || hit.y > best) best = hit.y;
    }
    return best;
  }

  /** Remembers where the ground was good, and returns there if the body ever leaves the world. */
  private guard(dt: number): void {
    const { position } = this;
    if (position.y < this.world.bounds.min.y - 6 || !Number.isFinite(position.lengthSq())) {
      const fellAgain = this.safeAge < 1.5;
      this.teleport(fellAgain ? this.spawn : this.safe.clone(), this.yaw);
      this.onRespawn();
      return;
    }
    this.safeAge += dt;
    if (this.grounded && this.safeAge > 2) {
      this.safe.copy(this.pendingSafe);
      this.pendingSafe.copy(position);
      this.safeAge = 0;
    }
  }
}

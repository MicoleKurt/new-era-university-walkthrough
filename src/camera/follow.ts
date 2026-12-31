import { type PerspectiveCamera, Vector3 } from 'three';
import { angleDelta, clamp, damp } from '../core/math';
import type { CollisionWorld } from '../world/collision';

const PIVOT_HEIGHT = 1.48;
const MIN_PITCH = -0.45;
const MAX_PITCH = 1.15;
const MIN_DISTANCE = 1.4;
const MAX_DISTANCE = 8;
const INDOOR_DISTANCE = 2.7;
const WALL_GAP = 0.28;
const PROBE_SPREAD = 0.22;
/** Closer than this, the character would fill the view, so it is hidden. */
export const HIDE_CHARACTER_DISTANCE = 0.75;

/** A hand is never quite still, but standing it moves about a third as much as while walking. */
const REST = 0.4;

/**
 * What a hand does to a phone, in radians: pitch, yaw and roll. `seconds` drives the slow drift that never repeats, `steps` the dip of
 * every step. The stabiliser of a phone takes out most of a step and leaves the drift.
 */
export function swayAt(seconds: number, steps: number, drift: number, stride: number): [number, number, number] {
  const a = steps * Math.PI;
  const t = seconds;
  return [
    drift * (0.0011 * Math.sin(1.31 * t + 1) + 0.0006 * Math.sin(2.87 * t) + 0.0002 * Math.sin(7.9 * t + 2)) + stride * (0.001 * Math.sin(2 * a) + 0.0003 * Math.sin(4 * a + 0.8)),
    drift * (0.0015 * Math.sin(0.83 * t) + 0.0007 * Math.sin(2.13 * t + 2) + 0.0002 * Math.sin(8.7 * t)) + stride * 0.0011 * Math.sin(a),
    drift * (0.0009 * Math.sin(0.71 * t + 2) + 0.0004 * Math.sin(1.77 * t)) + stride * 0.001 * Math.sin(a + 0.6),
  ];
}

/** Third-person camera on a spring arm. Walls push it toward the character, and it eases back out. */
export class FollowCamera {
  yaw = 0;
  pitch = 0.04;
  /** The distance the visitor asked for with the wheel. */
  zoom = 3.8;
  /** The distance after walls. */
  distance = 3.8;
  private readonly pivot = new Vector3();
  private readonly back = new Vector3();
  private readonly side = new Vector3();
  private readonly probe = new Vector3();
  private pivotReady = false;
  private sinceLook = 10;
  /** How fast the character walks, told by `trail`. Without that the camera stays still. */
  private pace = 0;
  private held = false;
  private hold = 0;
  private sway = 0;
  private steps = 0;
  private seconds = 0;

  constructor(
    private readonly camera: PerspectiveCamera,
    private readonly world: CollisionWorld,
  ) {}

  /** Puts the camera behind a character that faces `yaw`. */
  reset(yaw: number): void {
    this.yaw = yaw;
    this.pitch = 0.04;
    this.distance = this.zoom;
    this.pivotReady = false;
  }

  look(dx: number, dy: number): void {
    if (dx === 0 && dy === 0) return;
    this.yaw -= dx;
    this.pitch = clamp(this.pitch + dy, MIN_PITCH, MAX_PITCH);
    this.sinceLook = 0;
  }

  zoomBy(factor: number): void {
    this.zoom = clamp(this.zoom * factor, MIN_DISTANCE, MAX_DISTANCE);
  }

  /** Swings gently behind a walking character once the visitor stops steering the view. */
  trail(dt: number, moveYaw: number, speed: number): void {
    this.sinceLook += dt;
    this.pace = speed;
    this.held = true;
    if (this.sinceLook < 1.6 || speed < 0.5) return;
    const delta = angleDelta(this.yaw, moveYaw);
    // No pull when walking sideways or toward the camera: it would bend a straight line into a circle.
    const ahead = Math.max(0, Math.cos(delta));
    this.yaw += delta * ahead * damp(0.5, dt);
  }

  update(dt: number, feet: Vector3, indoors: number): void {
    const target = this.probe.set(feet.x, feet.y + PIVOT_HEIGHT, feet.z);
    if (this.pivotReady) this.pivot.lerp(target, damp(22, dt));
    else this.pivot.copy(target);
    this.pivotReady = true;

    const cos = Math.cos(this.pitch);
    this.back.set(-Math.sin(this.yaw) * cos, Math.sin(this.pitch), -Math.cos(this.yaw) * cos);
    const wanted = Math.min(this.zoom, this.zoom + (Math.min(INDOOR_DISTANCE, this.zoom) - this.zoom) * indoors);
    const free = this.freeDistance(wanted);
    // Pull in at once so no wall is seen from behind, and ease out so corners do not pump the view.
    if (free < this.distance) this.distance += (free - this.distance) * damp(40, dt);
    else this.distance += (free - this.distance) * damp(3.5, dt);
    this.distance = Math.min(this.distance, Math.max(free, 0.05) + 0.12);

    this.camera.position.copy(this.pivot).addScaledVector(this.back, this.distance);
    this.camera.lookAt(this.pivot);
    this.breathe(dt);
  }

  /**
   * The hand that holds the phone: it wanders slowly, and dips a little with every step. The direction moves by less than half a degree
   * and the place by a centimetre, so walls and aiming do not notice. `trail` is not called for people who ask for less motion, and then
   * nothing sways.
   */
  private breathe(dt: number): void {
    this.sway += (Math.min(this.pace / 1.5, 1.4) - this.sway) * damp(3, dt);
    this.hold += ((this.held ? 1 : 0) - this.hold) * damp(1.5, dt);
    this.steps += dt * (this.pace > 0.2 ? 1.25 + this.pace * 0.4 : 0);
    this.seconds += dt;
    this.pace = 0;
    this.held = false;
    if (this.hold < 0.001) return;
    const { camera, sway, steps } = this;
    const a = steps * Math.PI;
    camera.translateX(0.007 * sway * Math.sin(a));
    camera.translateY(0.01 * sway * Math.sin(2 * a + 0.9));
    const [x, y, z] = swayAt(this.seconds, steps, this.hold * (REST + (1 - REST) * sway), sway);
    camera.rotateX(x);
    camera.rotateY(y);
    camera.rotateZ(z);
  }

  /** Thick ray: the centre and four offsets stand in for the corners of the near plane. */
  private freeDistance(wanted: number): number {
    const reach = wanted + WALL_GAP;
    this.side.set(Math.cos(this.yaw), 0, -Math.sin(this.yaw));
    let nearest = this.world.distance(this.pivot, this.back, reach);
    for (const [s, u] of [[1, 0], [-1, 0], [0, 1], [0, -1]] as const) {
      this.probe.copy(this.pivot).addScaledVector(this.side, s * PROBE_SPREAD);
      this.probe.y += u * PROBE_SPREAD * 0.8;
      nearest = Math.min(nearest, this.world.distance(this.probe, this.back, reach));
    }
    return Math.max(0.05, nearest - WALL_GAP);
  }
}

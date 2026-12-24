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

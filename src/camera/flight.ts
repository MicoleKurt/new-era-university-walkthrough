import { Matrix4, type PerspectiveCamera, Quaternion, Vector3 } from 'three';
import { clamp, smootherstep } from '../core/math';
import type { Vec3 } from '../types';
import type { CollisionWorld } from '../world/collision';

const UP = new Vector3(0, 1, 0);
const SAMPLES = 20;

export interface View {
  position: Vector3;
  rotation: Quaternion;
}

export function viewFrom(camera: { position: Vec3; target: Vec3 }): View {
  const position = new Vector3(...camera.position);
  const target = new Vector3(...camera.target);
  return { position, rotation: new Quaternion().setFromRotationMatrix(new Matrix4().lookAt(position, target, UP)) };
}

/** An eased move between two views, along an arc high enough to clear the buildings between them. */
export class Flight {
  private elapsed = 0;

  private constructor(
    private readonly from: View,
    private readonly to: View,
    private readonly lift: number,
    readonly duration: number,
  ) {}

  /** Returns null when every arc is blocked, for example into a room. The caller should cut instead. */
  static plan(from: View, to: View, world: CollisionWorld): Flight | null {
    const span = from.position.distanceTo(to.position);
    for (const lift of [span * 0.06, 8, 16, 28, 44]) {
      if (isClear(from.position, to.position, lift, world)) {
        return new Flight(from, to, lift, clamp(1.8 + (span + lift) * 0.035, 2.2, 7));
      }
    }
    return null;
  }

  /** Moves the camera. Returns true once it has arrived. */
  update(dt: number, camera: PerspectiveCamera): boolean {
    this.elapsed += dt;
    const t = smootherstep(this.elapsed / this.duration);
    along(this.from.position, this.to.position, this.lift, t, camera.position);
    camera.quaternion.slerpQuaternions(this.from.rotation, this.to.rotation, t);
    return this.elapsed >= this.duration;
  }
}

function along(a: Vector3, b: Vector3, lift: number, t: number, out: Vector3): Vector3 {
  out.lerpVectors(a, b, t);
  out.y += Math.sin(Math.PI * t) * lift;
  return out;
}

function isClear(a: Vector3, b: Vector3, lift: number, world: CollisionWorld): boolean {
  const p = a.clone();
  const q = new Vector3();
  const d = new Vector3();
  for (let i = 1; i <= SAMPLES; i++) {
    along(a, b, lift, i / SAMPLES, q);
    d.subVectors(q, p);
    const length = d.length();
    if (length > 1e-4 && world.distance(p, d.divideScalar(length), length) < length - 1e-3) return false;
    p.copy(q);
  }
  return true;
}

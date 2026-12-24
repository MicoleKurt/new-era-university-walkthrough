import type { Vec3 } from '../types';

const distance = (a: Vec3, b: Vec3): number => Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);

/** A closed walking loop, sampled by distance. */
export class LoopPath {
  readonly length: number;
  private readonly points: Vec3[];
  private readonly starts: number[] = [];

  constructor(points: Vec3[]) {
    // A path may repeat its first point at the end. The loop closes itself, so drop zero-length parts.
    this.points = points.filter((p, i) => distance(p, points[(i + 1) % points.length]) > 1e-3);
    let total = 0;
    for (let i = 0; i < this.points.length; i++) {
      this.starts.push(total);
      total += distance(this.points[i], this.points[(i + 1) % this.points.length]);
    }
    this.length = total;
  }

  get walkable(): boolean {
    return this.points.length >= 2;
  }

  at(distanceAlong: number): Vec3 {
    const d = ((distanceAlong % this.length) + this.length) % this.length;
    let i = this.starts.length - 1;
    while (i > 0 && this.starts[i] > d) i--;
    const a = this.points[i];
    const b = this.points[(i + 1) % this.points.length];
    const t = (d - this.starts[i]) / distance(a, b);
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  }
}

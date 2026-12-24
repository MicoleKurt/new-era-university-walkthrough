export const TAU = Math.PI * 2;

export const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));
export const lerp = (a: number, b: number, t: number): number => a + (b - a) * t;

/** Frame-rate independent smoothing: the share of the gap to close in `dt` at `rate` per second. */
export const damp = (rate: number, dt: number): number => 1 - Math.exp(-rate * dt);

export const smootherstep = (t: number): number => {
  const x = clamp(t, 0, 1);
  return x * x * x * (x * (x * 6 - 15) + 10);
};

/** Signed shortest turn from `a` to `b`, in (-PI, PI]. */
export function angleDelta(a: number, b: number): number {
  let d = (b - a) % TAU;
  if (d > Math.PI) d -= TAU;
  if (d <= -Math.PI) d += TAU;
  return d;
}

/** Turns `from` toward `to`, eased by `rate` and never faster than `maxSpeed` radians per second. */
export function turnToward(from: number, to: number, rate: number, maxSpeed: number, dt: number): number {
  const step = angleDelta(from, to) * damp(rate, dt);
  return from + clamp(step, -maxSpeed * dt, maxSpeed * dt);
}

/** Yaw (0 faces +Z, positive is counter-clockwise from above) of a horizontal direction. */
export const yawOf = (x: number, z: number): number => Math.atan2(x, z);

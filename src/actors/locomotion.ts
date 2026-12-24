import { clamp, lerp } from '../core/math';
import { RUN_SPEED, WALK_SPEED } from './mover';

export interface GaitDurations {
  walk: number;
  run: number;
}
export interface Gait {
  idle: number;
  walk: number;
  run: number;
  /** Stride cycles per second. Both gaits advance by it, which keeps their feet in step. */
  cadence: number;
}

/**
 * Blend weights and cadence for a ground speed. One cycle of a clip covers (authored speed x
 * duration) metres, and a blend covers the weighted mean, so feet stay planted between 1.4 and 4 m/s.
 */
export function gaitFor(speed: number, clips: GaitDurations): Gait {
  const moving = clamp(speed / 0.45, 0, 1);
  const run = clamp((speed - WALK_SPEED) / (RUN_SPEED - WALK_SPEED), 0, 1);
  const stride = lerp(WALK_SPEED * clips.walk, RUN_SPEED * clips.run, run);
  return { idle: 1 - moving, walk: moving * (1 - run), run: moving * run, cadence: speed / stride };
}

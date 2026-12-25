import type { QualityLevel } from '../types';

export interface QualitySettings {
  pixelRatio: number;
  shadowSize: number;
  /** Half width of the area around the player that receives shadows, in metres. */
  shadowRange: number;
  composer: boolean;
  ao: boolean;
  bloom: boolean;
  lampLights: number;
  /** Tufts of real grass per square metre, and how far from the player they reach. */
  grassDensity: number;
  grassRadius: number;
  /** How far away students are drawn, and how far they cast shadows, in metres. */
  crowdRange: number;
  crowdShadows: number;
  /** Up to this distance people at events are drawn in full. */
  crowdFull: number;
  /** Scales the distances at which props lose detail or disappear. */
  propDetail: number;
}

export const QUALITY: Record<QualityLevel, QualitySettings> = {
  low: { pixelRatio: 1, shadowSize: 1024, shadowRange: 40, composer: false, ao: false, bloom: false, lampLights: 2, grassDensity: 0, grassRadius: 0, crowdRange: 45, crowdShadows: 0, crowdFull: 6, propDetail: 0.35 },
  medium: { pixelRatio: 1.5, shadowSize: 2048, shadowRange: 60, composer: true, ao: false, bloom: true, lampLights: 4, grassDensity: 13, grassRadius: 13, crowdRange: 80, crowdShadows: 14, crowdFull: 11, propDetail: 0.65 },
  high: { pixelRatio: 2, shadowSize: 4096, shadowRange: 80, composer: true, ao: true, bloom: true, lampLights: 6, grassDensity: 22, grassRadius: 18, crowdRange: 130, crowdShadows: 28, crowdFull: 17, propDetail: 1 },
};

const LEVELS: QualityLevel[] = ['low', 'medium', 'high'];
const WINDOW = 60;
const SETTLE_FRAMES = 45;
const TOO_SLOW_MS = 25;
const FAST_MS = 17.8;
const STABLE_WINDOWS = 3;

export interface Tuning {
  level: QualityLevel;
  /** Extra resolution scale, used once `low` is still too slow. */
  scale: number;
}

/**
 * Picks a quality level from measured frame times. It steps down when the median is too slow, and
 * tries one level up after a steady fast run. A level that proved too slow is not tried again.
 */
export class AutoQuality {
  private samples: number[] = [];
  private settle = SETTLE_FRAMES;
  private fastWindows = 0;
  private ceiling = LEVELS.length - 1;
  private index: number;
  private scale = 1;

  constructor(start: QualityLevel) {
    this.index = LEVELS.indexOf(start);
  }

  get tuning(): Tuning {
    return { level: LEVELS[this.index], scale: this.scale };
  }

  /** Ignore the next frames: they carry shader compiles or a scene change, not steady cost. */
  hold(): void {
    this.settle = SETTLE_FRAMES;
    this.samples.length = 0;
  }

  /** Feed one frame interval. Returns true when `tuning` changed. */
  sample(frameMs: number): boolean {
    if (this.settle > 0) {
      this.settle--;
      return false;
    }
    this.samples.push(frameMs);
    if (this.samples.length < WINDOW) return false;
    const median = this.samples.sort((a, b) => a - b)[WINDOW >> 1];
    this.samples.length = 0;

    if (median > TOO_SLOW_MS) {
      this.fastWindows = 0;
      if (this.index > 0) {
        this.index--;
        this.ceiling = this.index;
      } else if (this.scale > 0.55) {
        this.scale = Math.max(0.55, this.scale - 0.2);
      } else {
        return false;
      }
      this.hold();
      return true;
    }
    if (median < FAST_MS && this.index < this.ceiling) {
      if (++this.fastWindows >= STABLE_WINDOWS) {
        this.fastWindows = 0;
        this.index++;
        this.hold();
        return true;
      }
    } else {
      this.fastWindows = 0;
    }
    return false;
  }
}

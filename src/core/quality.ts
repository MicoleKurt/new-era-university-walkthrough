import type { QualityLevel } from '../types';

export interface QualitySettings {
  pixelRatio: number;
  shadowSize: number;
  /** Half width of the area around the player that receives shadows, in metres. */
  shadowRange: number;
  /** Contact shadows. Without `layers` in a cheap way, see render/gtao.ts. */
  ao: boolean;
  bloom: boolean;
  /** Mirror images in smooth floors, and shafts of light in the haze. */
  layers: boolean;
  lampLights: number;
  /** Tufts of real grass per square metre, and how far from the player they reach. */
  grassDensity: number;
  grassRadius: number;
  /** Fallen leaves and grit lie this far around the player, in metres. */
  litterReach: number;
  /** How far away students are drawn, and how far they cast shadows, in metres. */
  crowdRange: number;
  crowdShadows: number;
  /** Up to this distance people at events are drawn in full. */
  crowdFull: number;
  /** Scales the distances at which props lose detail or disappear. */
  propDetail: number;
}

export const QUALITY: Record<QualityLevel, QualitySettings> = {
  low: { pixelRatio: 1.25, shadowSize: 1024, shadowRange: 40, ao: false, bloom: false, layers: false, lampLights: 2, grassDensity: 0, grassRadius: 0, litterReach: 0, crowdRange: 45, crowdShadows: 0, crowdFull: 6, propDetail: 0.35 },
  medium: { pixelRatio: 1.5, shadowSize: 2048, shadowRange: 60, ao: true, bloom: true, layers: false, lampLights: 4, grassDensity: 13, grassRadius: 13, litterReach: 9, crowdRange: 80, crowdShadows: 14, crowdFull: 11, propDetail: 0.65 },
  high: { pixelRatio: 2, shadowSize: 4096, shadowRange: 60, ao: true, bloom: true, layers: true, lampLights: 6, grassDensity: 22, grassRadius: 18, litterReach: 15, crowdRange: 130, crowdShadows: 28, crowdFull: 17, propDetail: 1 },
};

/** Between medium and high: the light of high with the shadow map and the sharpness of medium. */
const BRIDGE: QualitySettings = { ...QUALITY.medium, ao: true, layers: true, grassDensity: 17, grassRadius: 15, litterReach: 12, crowdRange: 100, crowdShadows: 20, crowdFull: 13, propDetail: 0.8 };

export interface Tuning {
  level: QualityLevel;
  /** Medium with the contact shadows, reflections and haze of high. */
  bridge?: boolean;
  /** Share of the screen's resolution that is really drawn. The last pass scales the picture up and keeps its edges sharp. */
  scale: number;
}

export const settingsOf = ({ level, bridge }: Tuning): QualitySettings => (bridge ? BRIDGE : QUALITY[level]);

/** From the plainest to the fullest picture. Each step costs roughly a third to a half more than the one before. */
const STEPS: readonly Tuning[] = [
  { level: 'low', scale: 0.7 },
  { level: 'low', scale: 1 },
  { level: 'medium', scale: 0.72 },
  { level: 'medium', scale: 1 },
  { level: 'medium', scale: 1, bridge: true },
  { level: 'high', scale: 0.75 },
  { level: 'high', scale: 1 },
];
const WINDOW = 60;
const SETTLE_FRAMES = 45;
/** Fewer than 28 pictures a second feel heavy. 30 are fine: many laptops draw no more than that to save power. */
const TOO_SLOW_MS = 36;
/** A step up from a smooth walk has to stay close to smooth. */
const TRIAL_MS = 27;
const FAR_TOO_SLOW_MS = 72;
const FAST_MS = 19;
const FAST_WINDOWS = 3;
/** A step that was too slow gets another chance later, because loading or another program may have been the reason. */
const RETRY_WINDOWS = 15;
const RETRIES = 2;

/** A first guess from the name of the graphics chip. Measured frame times correct it. */
export function firstLevel(gpu: string, touch: boolean): QualityLevel {
  if (drawsInSoftware(gpu)) return 'low';
  if (touch) return 'low';
  return /nvidia|geforce|[rg]tx|quadro|radeon (rx|pro)|apple m\d|\barc\b/i.test(gpu) ? 'high' : 'medium';
}

/** The browser draws without the graphics card, for example because hardware acceleration is switched off. */
export function drawsInSoftware(gpu: string): boolean {
  return /swiftshader|llvmpipe|softpipe|basic render|software/i.test(gpu);
}

/** Picks a quality from measured frame times. Speed is what it reacts to, but it never gives up quality that brings no speed. */
export class AutoQuality {
  private readonly samples: number[] = [];
  /** Median frame time at each step, as last measured. */
  private readonly times: (number | undefined)[] = [];
  private readonly failures = STEPS.map(() => 0);
  private settle = SETTLE_FRAMES;
  private calm = 0;
  private trial = false;
  private index: number;

  constructor(start: QualityLevel) {
    this.index = STEPS.findIndex((step) => step.level === start && step.scale === 1 && !step.bridge);
  }

  get tuning(): Tuning {
    return STEPS[this.index];
  }

  /** What a faster device would get next, or null at the top. */
  get next(): Tuning | null {
    return STEPS[this.index + 1] ?? null;
  }

  /** Ignore the next frames: they carry shader compiles or a scene change, not steady cost. */
  hold(): void {
    this.settle = SETTLE_FRAMES;
    this.samples.length = 0;
  }

  /** Feed one frame interval. `loading`: parts of the campus still arrive and disturb the measurement. Returns true when `tuning` changed. */
  sample(frameMs: number, loading = false): boolean {
    if (this.settle > 0) {
      this.settle--;
      return false;
    }
    this.samples.push(frameMs);
    if (this.samples.length < WINDOW) return false;
    const median = this.samples.sort((a, b) => a - b)[WINDOW >> 1];
    this.samples.length = 0;
    if (loading) return median > FAR_TOO_SLOW_MS && this.index > 0 && this.go(this.index - 1);

    const { index } = this;
    this.times[index] = median;
    if (median > (this.trial ? TRIAL_MS : TOO_SLOW_MS)) {
      this.failures[index]++;
      if (index > 0) return this.go(Math.max(0, index - (median > FAR_TOO_SLOW_MS ? 2 : 1)));
      // Even the plainest picture is slow, so drawing it is not what takes the time. Then the best one that is no slower is right.
      for (let i = STEPS.length - 1; i > 0; i--) if ((this.times[i] ?? Infinity) < median * 1.15) return this.go(i);
      return false;
    }
    this.trial = false;
    this.calm = median < FAST_MS ? this.calm + 1 : 0;
    const next = index + 1;
    if (next >= STEPS.length || this.failures[next] > RETRIES) return false;
    if (this.calm < (this.failures[next] ? RETRY_WINDOWS : FAST_WINDOWS)) return false;
    this.go(next);
    this.trial = true;
    return true;
  }

  private go(index: number): true {
    this.index = index;
    this.calm = 0;
    this.trial = false;
    this.hold();
    return true;
  }
}

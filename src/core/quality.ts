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
/** Phones and tablets that are told to show high. The shadow map of a computer alone would take 80 MB, and Safari closes pages that take too much. */
const HIGH_IN_HAND: QualitySettings = { ...QUALITY.high, pixelRatio: 1.5, shadowSize: 2048 };

export interface Tuning {
  level: QualityLevel;
  /** Medium with the contact shadows, reflections and haze of high. */
  bridge?: boolean;
  /** Share of the screen's resolution that is really drawn. The last pass scales the picture up and keeps its edges sharp. */
  scale: number;
}

/** `small`: on a device whose graphics memory is part of a small whole. */
export const settingsOf = ({ level, bridge }: Tuning, small = false): QualitySettings => (bridge ? BRIDGE : small && level === 'high' ? HIGH_IN_HAND : QUALITY[level]);

export type Kind = 'phone' | 'tablet' | 'computer';
/** The most points that the canvas and the scene may have. As fine as its screen, a tablet would spend 400 MB on the picture alone. */
const MOST: Record<Kind, { canvas: number; scene: number }> = { phone: { canvas: 2.4e6, scene: 1e6 }, tablet: { canvas: 4e6, scene: 2e6 }, computer: { canvas: 8.4e6, scene: 8.4e6 } };

/** How many points of the canvas stand for one of the page, and what share of the canvas is really drawn, each way. */
export function sharpness(width: number, height: number, devicePixels: number, pixelRatio: number, scale: number, kind: Kind): { screen: number; share: number } {
  const most = MOST[kind];
  const area = Math.max(1, width * height);
  const screen = Math.min(devicePixels || 1, 2, Math.sqrt(most.canvas / area));
  const wanted = Math.min(1, pixelRatio / screen) * scale;
  return { screen, share: Math.min(wanted, Math.sqrt(most.scene / (area * screen * screen))) };
}

/**
 * Bytes that the picture takes on its way to the screen: the scene with four samples for each point, its depth, what the steps of the camera hand on,
 * the shadow map, and the canvas itself.
 */
export function pictureBytes(canvas: number, scene: number, { ao, bloom, layers, shadowSize }: QualitySettings): number {
  const drawn = 4 * (8 + 4) + 8 + 4 + 1.5 + (ao || bloom ? 4 : 0) + (ao ? 2 : 0) + (layers ? 12 : 0);
  const shown = 2 * 4 + 4 + (bloom ? 2 * 8 + 4 : 0);
  return scene * drawn + canvas * shown + shadowSize * shadowSize * 5;
}

/** From the plainest to the fullest picture. First the picture gets finer, then there is more in it. */
const STEPS: readonly Tuning[] = [
  { level: 'low', scale: 0.7 },
  { level: 'low', scale: 1 },
  { level: 'medium', scale: 0.72 },
  { level: 'medium', scale: 0.85 },
  { level: 'medium', scale: 1 },
  { level: 'medium', scale: 1, bridge: true },
  { level: 'high', scale: 0.75 },
  { level: 'high', scale: 1 },
];
/** How far it goes by itself. Phones and tablets leave out the large shadow map, and after one broke off for want of memory it stays modest. */
const LAST = { large: STEPS.length - 1, small: STEPS.findIndex((step) => step.bridge), careful: STEPS.findIndex((step) => step.level === 'medium') };
const WINDOW = 60;
const SETTLE_FRAMES = 45;
/** Fewer than 28 pictures a second feel heavy. 30 are fine: many laptops draw no more than that to save power. */
const TOO_SLOW_MS = 36;
/** A device that has shown that it can walk smoothly should keep doing so: fewer than about 40 pictures a second are too few for it. */
const UNEVEN_MS = 25;
/** So many windows in a row, because a busy place is soon behind the visitor. */
const UNEVEN_WINDOWS = 2;
/** A step up from a smooth walk has to stay close to smooth. */
const TRIAL_MS = 23;
const HEAVY_MS = 48;
const FAR_TOO_SLOW_MS = 72;
const FAST_MS = 19;
const FAST_WINDOWS = 3;
/** A step that was too slow gets another chance later, because loading or another program may have been the reason. Each time it waits longer. */
const RETRY_WINDOWS = [15, 60];
const RETRIES = RETRY_WINDOWS.length;
/** iPhones in low power mode, and laptops that save power, draw 30 pictures a second, as even as a clock. */
const isEven30 = (median: number, slowest: number): boolean => median > 31.5 && median < 35.5 && slowest < 39;
/** How long such a device has to stay calm before it may try more: nobody can see there how much is left. */
const EVEN_WINDOWS = 6;
/** A plainer picture has to be at least this much faster, or something else holds the page up. */
const HELPS = 0.87;

export interface Device {
  /** Name of the graphics chip, as far as the browser tells it. */
  gpu: string;
  touch: boolean;
  /** Reads pictures of high contrast in the packed form of phones. Of the iPhones that is every one from 2019 on, and they all call their chip the same. */
  strong?: boolean;
}

/** A first guess. Measured frame times correct it. */
export function firstStep({ gpu, touch, strong = false }: Device): Tuning {
  const level = drawsInSoftware(gpu) ? 'low' : touch ? (strong ? 'medium' : 'low') : /nvidia|geforce|[rg]tx|quadro|radeon (rx|pro)|apple m\d|\barc\b/i.test(gpu) ? 'high' : 'medium';
  return STEPS.find((step) => step.level === level && step.scale === (touch && level === 'medium' ? 0.72 : 1)) ?? STEPS[0];
}

/** The browser draws without the graphics card, for example because hardware acceleration is switched off. */
export function drawsInSoftware(gpu: string): boolean {
  return /swiftshader|llvmpipe|softpipe|basic render|software/i.test(gpu);
}

/**
 * Picks a quality from measured frame times. Speed is what it reacts to, but it never gives up quality that brings no speed, and it does not swing:
 * a step that was too slow is tried again only twice.
 */
export class AutoQuality {
  private readonly samples: number[] = [];
  /** Median frame time at each step, as last measured. */
  private readonly times: (number | undefined)[] = [];
  private readonly failures = STEPS.map(() => 0);
  private settle = SETTLE_FRAMES;
  private calm = 0;
  private uneven = 0;
  private trial: 'smooth' | 'even' | null = null;
  /** The device has drawn smoothly here. */
  private smooth = false;
  /** Where a search for a faster step began. */
  private from: number | null = null;
  /** Nothing plainer was faster than this, so up to here the page lives with it. */
  private bearable = 0;
  private index: number;
  private readonly last: number;

  constructor(start: Tuning, room: keyof typeof LAST = 'large') {
    this.index = Math.max(0, STEPS.findIndex((step) => step.level === start.level && step.scale === start.scale && Boolean(step.bridge) === Boolean(start.bridge)));
    this.last = LAST[room];
  }

  get tuning(): Tuning {
    return STEPS[this.index];
  }

  /** What a faster device would get next, or null at the top. */
  get next(): Tuning | null {
    return this.index < this.last ? STEPS[this.index + 1] : null;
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
    this.samples.sort((a, b) => a - b);
    const [median, slowest] = [this.samples[WINDOW >> 1], this.samples[Math.floor(WINDOW * 0.9)]];
    this.samples.length = 0;
    if (loading) return median > FAR_TOO_SLOW_MS && this.index > 0 && this.go(this.index - 2);

    const { index } = this;
    this.times[index] = median;
    if (median < FAST_MS) {
      this.smooth = true;
      this.bearable = 0;
    }
    if (this.tooSlow(median, slowest)) return this.down(median);
    return this.uneven === 0 && this.up(median, slowest);
  }

  private tooSlow(median: number, slowest: number): boolean {
    if (this.trial === 'smooth') return median > TRIAL_MS;
    if (this.trial === 'even') return !isEven30(median, slowest) && median > TRIAL_MS;
    if (median <= this.bearable) return false;
    if (median > TOO_SLOW_MS) return true;
    this.uneven = this.smooth && median > UNEVEN_MS ? this.uneven + 1 : 0;
    return this.uneven >= UNEVEN_WINDOWS;
  }

  private down(median: number): boolean {
    const { index } = this;
    if (this.trial) {
      this.failures[index]++;
      return this.go(index - 1);
    }
    // Somewhere on the way down it has to get faster, or drawing is not what takes the time.
    const from = (this.from ??= index);
    const before = this.times[from] ?? median;
    if (from !== index && median > before * HELPS && (index === 0 || STEPS[index].level !== STEPS[from].level)) {
      for (let i = index + 1; i <= from; i++) this.failures[i] = Math.max(0, this.failures[i] - 1);
      this.bearable = Math.max(median, before) * 1.25;
      return this.go(from);
    }
    this.failures[index]++;
    if (index > 0) {
      this.go(index - (median > FAR_TOO_SLOW_MS ? 3 : median > HEAVY_MS ? 2 : 1));
      this.from = from;
      return true;
    }
    return false;
  }

  private up(median: number, slowest: number): boolean {
    this.trial = null;
    this.from = null;
    const even = isEven30(median, slowest);
    this.calm = median < FAST_MS || even ? this.calm + 1 : 0;
    const next = this.index + 1;
    if (next > this.last || this.failures[next] > RETRIES) return false;
    const wait = Math.max(even ? EVEN_WINDOWS : FAST_WINDOWS, this.failures[next] ? RETRY_WINDOWS[this.failures[next] - 1] : 0);
    // What saves power should not work at its limit: there the picture gets finer, but not fuller than medium.
    if (this.calm < wait || (even && (STEPS[next].bridge || STEPS[next].level === 'high'))) return false;
    this.go(next);
    this.trial = even ? 'even' : 'smooth';
    return true;
  }

  private go(index: number): true {
    this.index = Math.max(0, index);
    this.calm = this.uneven = 0;
    this.trial = null;
    this.from = null;
    this.hold();
    return true;
  }
}

import { type AnimationClip, type Object3D, Quaternion, Vector3 } from 'three';

/*
 * Nobody stands or walks like anybody else. These are small habits on top of the clips: how far somebody steps, how much the arms swing,
 * how the back is held, where the eyes wander and which leg carries the weight.
 */

interface Habit {
  /** Length of a step, against the clip. */
  step: number;
  /** How far the left and the right arm swing. */
  swing: [number, number];
  /** Degrees that an arm hangs away from the body. */
  apart: number;
  lean: number;
  tilt: number;
  sway: number;
  chin: number;
  /** How far the body leans over one leg while standing, in metres, and how often it changes. */
  shift: number;
  slow: number;
  nosy: number;
}

/** Somebody to look at: how far to the left and down, against where the body points, and how much it matters, 0 to 1. */
export interface Regard {
  left: number;
  down: number;
  share: number;
}
/** Heads turn this far, and the chest helps. */
const NECK = 1.15;

const RAD = Math.PI / 180;

/** Repeatable numbers from 0 to 1 for one person. */
const pick = (seed: number, n: number): number => {
  const x = Math.sin(seed * 127.1 + n * 311.7) * 43758.5453;
  return x - Math.floor(x);
};

export function habitOf(seed: number): Habit {
  const p = (n: number): number => pick(seed, n);
  const swing = 0.55 + p(2) * 0.75;
  // One hand often carries something or stays near the strap of a bag.
  const still = p(3) < 0.35 ? 0.45 : 0.85 + p(4) * 0.3;
  return {
    step: 0.93 + p(1) * 0.14,
    swing: p(5) < 0.5 ? [swing, swing * still] : [swing * still, swing],
    apart: 1 + p(6) * 4,
    lean: -1.5 + p(7) * 5,
    tilt: -2 + p(8) * 4,
    sway: 0.7 + p(9) * 0.9,
    chin: -4 + p(10) * 9,
    shift: 0.012 + p(11) * 0.022,
    slow: 0.7 + p(12) * 0.6,
    nosy: 0.4 + p(13) * 0.8,
  };
}

/** Slow turns that rest in between, from -1 to 1. */
export function glance(seed: number, time: number, span: number): number {
  const t = time / span + seed * 17;
  const n = Math.floor(t);
  const x = Math.min(1, (t - n) * span * 1.6);
  const from = pick(seed, n + 40) * 2 - 1;
  const to = pick(seed, n + 41) * 2 - 1;
  return from + (to - from) * x * x * (3 - 2 * x);
}

const NAMES = ['hips', 'spine', 'chest', 'neck', 'head', 'upperArm_L', 'upperArm_R', 'foreArm_L', 'foreArm_R', 'thigh_L', 'thigh_R', 'shin_L', 'shin_R', 'foot_L', 'foot_R'] as const;
type Name = (typeof NAMES)[number];

interface Limb {
  bone: Object3D;
  /** The turn that the clips gave, to go back to before they move on. */
  clip: Quaternion;
  /** How the parent stands in the model, to turn around the model's own axes. */
  parent: Quaternion;
  back: Quaternion;
  /** The middle of the walk, around which a limb swings. */
  middle: Quaternion | null;
}

const X = new Vector3(1, 0, 0);
const Y = new Vector3(0, 1, 0);
const Z = new Vector3(0, 0, 1);
const turn = new Quaternion();
const part = new Quaternion();
const way = new Vector3();

export class Manner {
  readonly habit: Habit;
  private readonly limbs = new Map<Name, Limb>();
  private readonly place = new Vector3();
  private time: number;
  readonly regard: Regard = { left: 0, down: 0, share: 0 };
  /** The regard as the head follows it. */
  private readonly eyes = { left: 0, down: 0, share: 0 };
  /** 1: all the weight is on the left leg, -1: on the right one. */
  over = 0;

  /** `seed`: who it is. `share`: how strong the habits are. */
  constructor(model: Object3D, walk: AnimationClip, private readonly seed: number, private readonly share = 1) {
    this.habit = habitOf(seed);
    this.time = seed * 100;
    model.updateWorldMatrix(true, true);
    const fromWorld = model.getWorldQuaternion(new Quaternion()).invert();
    for (const name of NAMES) {
      const bone = model.getObjectByName(name);
      if (!bone?.parent) continue;
      const parent = fromWorld.clone().multiply(bone.parent.getWorldQuaternion(new Quaternion()));
      this.limbs.set(name, { bone, clip: bone.quaternion.clone(), parent, back: parent.clone().invert(), middle: middleOf(walk, name) });
    }
    const hips = this.limbs.get('hips')?.bone;
    if (hips) this.place.copy(hips.position);
  }

  /** Before the clips move on: takes the habits off again, because a clip leaves bones alone that do not move. */
  release(): void {
    for (const { bone, clip } of this.limbs.values()) bone.quaternion.copy(clip);
    this.limbs.get('hips')?.bone.position.copy(this.place);
  }

  /** After the clips. `walking` and `standing` are the weights of those two, `phase` is the way through a stride. */
  /** `legs`: a clip has put the weight on one leg already. `pivot`: 1 while the feet step around on one spot. */
  apply(dt: number, walking: number, standing: number, phase: number, busy: number, legs = false, pivot = 0): void {
    this.time += dt;
    const { habit, limbs, share, seed, time } = this;
    for (const limb of limbs.values()) limb.clip.copy(limb.bone.quaternion);
    const hips = limbs.get('hips');
    if (hips) this.place.copy(hips.bone.position);
    const free = share * (1 - busy);

    // Longer or shorter steps, wider or narrower swings
    const go = walking * share;
    if (go > 0.01) {
      this.widen('upperArm_L', 1 + (habit.swing[0] - 1) * go);
      this.widen('upperArm_R', 1 + (habit.swing[1] - 1) * go);
      this.widen('foreArm_L', 1 + (habit.swing[0] - 1) * go);
      this.widen('foreArm_R', 1 + (habit.swing[1] - 1) * go);
      for (const leg of ['thigh_L', 'thigh_R'] as const) this.widen(leg, (1 + (habit.step - 1) * go) * (1 - 0.72 * pivot));
    }
    const beat = phase * Math.PI * 2;
    const breath = Math.sin(time * 1.35 * habit.slow);
    const drift = Math.sin(time * 0.37 * habit.slow + seed * 9) * 0.6 + Math.sin(time * 0.83 + seed * 23) * 0.4;
    const side = Math.sin(beat) * habit.sway * go;

    // The weight rests on one leg for a while, and then on the other. The feet stay where they are.
    this.over = Math.max(-1, Math.min(1, glance(seed + 0.31, time, 7 * habit.slow) * 1.7));
    const over = this.over * standing * share;
    const move = over * habit.shift;
    if (hips && !legs) {
      hips.bone.position.addScaledVector(way.copy(X).applyQuaternion(hips.back), move);
      this.tip('hips', Z, over * 1.6 * RAD);
      for (const s of ['L', 'R'] as const) {
        const angle = -move / 0.84 - over * 1.6 * RAD;
        this.tip(`thigh_${s}`, Z, angle);
        this.tip(`foot_${s}`, Z, move / 0.84);
      }
    }
    this.tip('spine', Z, (-over * (legs ? 6.4 : 2.6) + side * 1.1 + habit.tilt * 0.35) * RAD * share);
    this.tip('spine', X, (habit.lean * (0.45 + 0.55 * walking) + 0.35 * breath * standing) * RAD * share);
    this.tip('chest', Y, (drift * 2.4 * standing + side * 1.6 + (legs ? over * 3 : 0)) * RAD * share);
    this.tip('chest', Z, over * 1.2 * RAD);

    const look = glance(seed, time, 3.2 + habit.slow * 2);
    const { eyes, regard } = this;
    const quick = 1 - Math.exp(-dt * 5.5);
    eyes.share += (regard.share - eyes.share) * quick;
    if (regard.share > 0) {
      eyes.left += (Math.max(-NECK, Math.min(NECK, regard.left)) - eyes.left) * quick;
      eyes.down += (regard.down - eyes.down) * quick;
    }
    const yaw = look * habit.nosy * (12 + 14 * standing) * RAD * free * (1 - eyes.share) + eyes.left * eyes.share;
    const nod = (habit.chin + glance(seed + 0.5, time, 4.1) * 4) * RAD * share;
    this.tip('chest', Y, yaw * 0.24 * eyes.share);
    this.tip('neck', Y, yaw * 0.36);
    this.tip('head', Y, yaw * (0.64 - 0.24 * eyes.share));
    this.tip('head', X, nod + eyes.down * eyes.share - habit.lean * 0.6 * RAD * share);
    this.tip('head', Z, (habit.tilt + drift * 1.2 - look * 2) * RAD * share);

    const loose = (habit.apart + 0.8 * breath * standing) * RAD * share;
    this.tip('upperArm_L', Z, loose);
    this.tip('upperArm_R', Z, -loose * (1 - busy));
    this.tip('upperArm_L', X, drift * 2.2 * standing * RAD * share);
    this.tip('upperArm_R', X, -drift * 1.8 * standing * RAD * free);
  }

  /** Turns a bone around an axis of the model. */
  private tip(name: Name, axis: Vector3, angle: number): void {
    const limb = this.limbs.get(name);
    if (!limb) return;
    turn.setFromAxisAngle(axis, angle).premultiply(limb.back).multiply(limb.parent);
    limb.bone.quaternion.premultiply(turn);
  }

  /** Swings further or less far around the middle of the walk. */
  private widen(name: Name, by: number): void {
    const limb = this.limbs.get(name);
    if (!limb?.middle) return;
    const { quaternion } = limb.bone;
    part.copy(limb.middle).invert().multiply(quaternion);
    if (part.w < 0) part.set(-part.x, -part.y, -part.z, -part.w);
    const angle = 2 * Math.acos(Math.min(1, part.w));
    if (angle < 1e-4) return;
    way.set(part.x, part.y, part.z).normalize();
    quaternion.copy(limb.middle).multiply(part.setFromAxisAngle(way, angle * by));
  }
}

/** The mean of all turns of a bone in a clip. */
export function middleOf(clip: AnimationClip, bone: string): Quaternion | null {
  const track = clip.tracks.find((t) => t.name === `${bone}.quaternion`);
  if (!track) return null;
  const { values } = track;
  const sum = [0, 0, 0, 0];
  for (let i = 0; i < values.length; i += 4) {
    const same = values[i] * values[0] + values[i + 1] * values[1] + values[i + 2] * values[2] + values[i + 3] * values[3] < 0 ? -1 : 1;
    for (let k = 0; k < 4; k++) sum[k] += same * values[i + k];
  }
  return new Quaternion(sum[0], sum[1], sum[2], sum[3]).normalize();
}

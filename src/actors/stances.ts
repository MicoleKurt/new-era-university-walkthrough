import { AnimationClip, Matrix4, type Object3D, Quaternion, QuaternionKeyframeTrack, QuaternionLinearInterpolant, Vector3, VectorKeyframeTrack } from 'three';

/*
 * Ways to stand and to use the hands that are not in the files. All files share one kind of skeleton whose bones are not turned at rest, so a
 * pose is worked out from where the feet and hands should be. What comes out are ordinary clips, a few numbers instead of a download.
 */

/** Two moments each: the weight on the left leg, then on the right one. The feet are in the same place in both, so they never slide. */
export const STANCES = ['StandOpen', 'StandLeft', 'StandRight', 'StandClose'] as const;
/** Ways to put the feet while sitting: one further back, stretched out, close together. */
export const SEATS = ['SitTuck', 'SitReach', 'SitClose'] as const;
/** Rows of the atlas for a second. A stance is two rows long. */
export const POSES_PER_SECOND = 15;
/** Where only the breath moves, fewer are enough. */
const CALM = new Set(['Idle', 'Sit', 'Clasp', 'Strap', 'Across', 'Pocket', 'SitLap', 'SitFold', 'SitHalf']);
export const rowsOf = ({ name, duration }: AnimationClip): number => Math.max(2, Math.round(duration * (CALM.has(name) ? 6 : POSES_PER_SECOND)));

type Side = 'L' | 'R';
type Way = readonly [number, number, number];

const X = new Vector3(1, 0, 0);
const Y = new Vector3(0, 1, 0);
const Z = new Vector3(0, 0, 1);
const RAD = Math.PI / 180;
const NONE = new Quaternion();

/** Turns the frame of `along` and `hinge` into that of `alongTo` and `hingeTo`. */
function carry(along: Vector3, hinge: Vector3, alongTo: Vector3, hingeTo: Vector3): Quaternion {
  const frame = (a: Vector3, h: Vector3): Matrix4 => {
    const x = a.clone().normalize();
    const y = h.clone().addScaledVector(x, -h.dot(x)).normalize();
    return new Matrix4().makeBasis(x, y, x.clone().cross(y));
  };
  return new Quaternion().setFromRotationMatrix(frame(alongTo, hingeTo).multiply(frame(along, hinge).transpose()));
}

interface Bend {
  upper: Quaternion;
  lower: Quaternion;
}

/** Bends a limb of two parts so that it ends at `end`, with the joint on the side of `pole`. Turns are in the space of the model. */
function reach(start: Vector3, end: Vector3, upper: Vector3, lower: Vector3, hinge: Vector3, pole: Vector3): Bend {
  const [a, b] = [upper.length(), lower.length()];
  const way = end.clone().sub(start);
  const d = Math.min(way.length(), (a + b) * 0.998);
  way.normalize();
  const out = pole.clone().addScaledVector(way, -pole.dot(way)).normalize();
  const along = (a * a - b * b + d * d) / (2 * d);
  const aside = Math.sqrt(Math.max(0, a * a - along * along));
  const toJoint = way.clone().multiplyScalar(along).addScaledVector(out, aside);
  const fromJoint = way.clone().multiplyScalar(d).sub(toJoint);
  const turned = out.clone().cross(way).normalize();
  return { upper: carry(upper, hinge, toJoint, turned), lower: carry(lower, hinge, fromJoint, turned) };
}

/** Where every joint is while no bone is turned. */
class Rig {
  private readonly at = new Map<string, Vector3>();
  readonly names = new Set<string>();

  constructor(root: Object3D) {
    const inverse = root.matrixWorld.clone().invert();
    root.traverse((o) => {
      if (this.at.has(o.name)) return;
      this.names.add(o.name);
      this.at.set(o.name, new Vector3().setFromMatrixPosition(o.matrixWorld).applyMatrix4(inverse));
    });
  }

  get(name: string): Vector3 {
    return (this.at.get(name) ?? new Vector3()).clone();
  }

  part(from: string, to: string): Vector3 {
    return this.get(to).sub(this.get(from));
  }
}

/** Where the left and the right foot stand (metres to the left and forward), how far each points out, how much the hips move over. */
interface Feet {
  left: [number, number, number];
  right: [number, number, number];
  over: number;
}
const FEET: Record<(typeof STANCES)[number], Feet> = {
  StandOpen: { left: [0.1, 0.0, 13], right: [-0.105, 0.045, -17], over: 0.05 },
  StandLeft: { left: [0.1, 0.12, 9], right: [-0.085, -0.045, -24], over: 0.045 },
  StandRight: { left: [0.085, -0.05, 26], right: [-0.1, 0.11, -8], over: 0.045 },
  StandClose: { left: [0.075, 0.0, 7], right: [-0.07, 0.03, -12], over: 0.034 },
};

function stand(name: (typeof STANCES)[number], rig: Rig, idle: AnimationClip): AnimationClip {
  const { left, right, over } = FEET[name];
  const wide = rig.get('thigh_L').x / 0.09;
  const base = rig.get('hips');
  const values = new Map<string, number[]>();
  const add = (bone: string, q: Quaternion): void => void values.set(bone, [...(values.get(bone) ?? []), ...q.toArray()]);
  const places: number[] = [];
  for (const weight of [1, -1]) {
    // The hip sinks on the side that carries nothing and comes a little forward there.
    const hips = new Quaternion().setFromAxisAngle(Y, weight * -5 * RAD).multiply(new Quaternion().setFromAxisAngle(Z, weight * 4.6 * RAD));
    const ankle = (side: Side): Vector3 => {
      const [x, z] = side === 'L' ? left : right;
      return new Vector3(x * wide, rig.get(`foot_${side}`).y, z + base.z * 0.2);
    };
    const holds: Side = weight > 0 ? 'L' : 'R';
    const joint = (side: Side): Vector3 => rig.part('hips', `thigh_${side}`).applyQuaternion(hips);
    const place = new Vector3((ankle('L').x + ankle('R').x) / 2 + weight * over, 0, (ankle('L').z + ankle('R').z) / 2 + (ankle(holds).z - (ankle('L').z + ankle('R').z) / 2) * 0.55 - 0.03);
    // As high as the straight leg lets it.
    const length = (rig.part(`thigh_${holds}`, `shin_${holds}`).length() + rig.part(`shin_${holds}`, `foot_${holds}`).length()) * 0.996;
    const from = joint(holds).add(place);
    const to = ankle(holds);
    place.y = to.y + Math.sqrt(length ** 2 - (from.x - to.x) ** 2 - (from.z - to.z) ** 2) - joint(holds).y;
    places.push(...rig.get('hips').add(place.clone().sub(base)).toArray());
    add('hips', hips);
    const back = hips.clone().invert();
    for (const side of ['L', 'R'] as const) {
      const out = (side === 'L' ? left : right)[2] * RAD;
      const pole = new Vector3(Math.sin(out * 0.8), 0.25, Math.cos(out * 0.8));
      const start = joint(side).add(place);
      const bend = reach(start, ankle(side), rig.part(`thigh_${side}`, `shin_${side}`), rig.part(`shin_${side}`, `foot_${side}`), X, pole);
      const thigh = back.clone().multiply(bend.upper);
      const shin = bend.upper.clone().invert().multiply(bend.lower);
      add(`thigh_${side}`, thigh);
      add(`hipBend_${side}`, NONE.clone().slerp(thigh, 0.5));
      add(`shin_${side}`, shin);
      add(`kneeBend_${side}`, NONE.clone().slerp(shin, 0.5));
      add(`foot_${side}`, bend.lower.clone().invert().multiply(new Quaternion().setFromAxisAngle(Y, out)));
    }
  }
  const second = 1 / POSES_PER_SECOND;
  const tracks = [...values].filter(([bone]) => rig.names.has(bone)).map(([bone, v]) => new QuaternionKeyframeTrack(`${bone}.quaternion`, [0, second], v));
  // Skirts hang straight down and stay behind when the hips move over, or a knee would come out at the hem.
  const rest = idle.tracks.filter((t) => t.name.startsWith('skirt')).map((t) => {
    if (!/^skirt\d+a\.quaternion$/.test(t.name)) return t.clone();
    const hung = [1, -1].flatMap((weight) => new Quaternion().setFromAxisAngle(Z, -weight * (4.6 * RAD + (over * 0.75) / 0.42)).multiply(new Quaternion().fromArray(t.values)).toArray());
    return new QuaternionKeyframeTrack(t.name, [0, second], hung);
  });
  return new AnimationClip(name, second * 2, [new VectorKeyframeTrack('hips.position', [0, second], places), ...tracks, ...rest]);
}

/** Degrees that the left and the right shin swing forward and inwards. */
const SHINS: Record<(typeof SEATS)[number], [[number, number], [number, number]]> = { SitTuck: [[3, 2], [-17, 3]], SitReach: [[15, 7], [10, 8]], SitClose: [[-9, 8], [-4, 8]] };

/** The legs of somebody on a chair at one moment, with the feet somewhere else. */
function seat(name: (typeof SEATS)[number], sit: AnimationClip): AnimationClip {
  const second = 1 / POSES_PER_SECOND;
  const tracks = sit.tracks
    .filter((t) => /^(hips|thigh|hipBend|shin|kneeBend|foot|toe|skirt)/.test(t.name))
    .map((t) => {
      const size = t.getValueSize();
      const values = Array.from(t.values.slice(0, size));
      const found = /^(shin|kneeBend|foot)_([LR])\.quaternion$/.exec(t.name);
      if (found) {
        const [forward, inward] = SHINS[name][found[2] === 'L' ? 0 : 1];
        const part = found[1] === 'kneeBend' ? 0.5 : found[1] === 'foot' ? -0.9 : 1;
        const swing = new Quaternion().setFromAxisAngle(X, -forward * part * RAD).multiply(new Quaternion().setFromAxisAngle(Z, inward * part * RAD * (found[2] === 'L' ? -1 : 1)));
        new Quaternion().fromArray(values).multiply(swing).toArray(values);
      }
      return size === 4 ? new QuaternionKeyframeTrack(t.name, [0, second], [...values, ...values]) : new VectorKeyframeTrack(t.name, [0, second], [...values, ...values]);
    });
  return new AnimationClip(name, second * 2, tracks);
}

/** What a hand does, for the right one. x points inwards, y up, z ahead; places are measured from the shoulder in lengths of the arm. */
interface Hold {
  wrist: Way;
  /** To which side the elbow points. */
  elbow: Way;
  fingers: Way;
  palm: Way;
  curl: number;
}
const HOLDS = {
  strap: { wrist: [0.02, -0.36, 0.4], elbow: [-0.35, -1, -0.25], fingers: [0.35, 0.9, -0.05], palm: [0.35, 0, -1], curl: 60 },
  clasp: { wrist: [0.17, -0.71, 0.5], elbow: [-1, -0.35, -0.6], fingers: [0.75, -0.62, 0.1], palm: [0.15, 0.1, -1], curl: 30 },
  under: { wrist: [0.17, -0.74, 0.43], elbow: [-1, -0.35, -0.6], fingers: [0.8, -0.55, 0.05], palm: [0.1, 0.1, -1], curl: 34 },
  across: { wrist: [0.42, -0.55, 0.52], elbow: [-0.7, -1, -0.1], fingers: [1, 0.02, -0.55], palm: [-0.4, 0.2, -1], curl: 26 },
  lap: { wrist: [0.17, -0.6, 0.62], elbow: [-1, -0.5, -0.5], fingers: [0.8, -0.25, 0.5], palm: [0.1, -0.7, -0.6], curl: 30 },
  lapUnder: { wrist: [0.17, -0.65, 0.58], elbow: [-1, -0.5, -0.5], fingers: [0.85, -0.2, 0.4], palm: [0.1, 0.8, -0.4], curl: 30 },
  fold: { wrist: [0.44, -0.47, 0.5], elbow: [-0.8, -1, 0.1], fingers: [1, 0.15, -0.5], palm: [-0.4, 0.1, -1], curl: 28 },
  foldUnder: { wrist: [0.42, -0.54, 0.43], elbow: [-0.8, -1, 0.1], fingers: [1, 0.1, -0.5], palm: [-0.4, 0.1, -1], curl: 28 },
  /** On the outside of the thigh, by the pocket: inside it the fingers came through the cloth. */
  pocket: { wrist: [-0.16, -0.85, 0.13], elbow: [-0.6, 0, -1], fingers: [0.06, -1, 0.14], palm: [0.85, 0.05, -0.5], curl: 24 },
  low: { wrist: [0.06, -0.63, 0.52], elbow: [-0.85, -1, -0.5], fingers: [0.35, 0.0, 1], palm: [1, 0.25, -0.1], curl: 30 },
  open: { wrist: [0.04, -0.47, 0.6], elbow: [-0.85, -1, -0.3], fingers: [0.2, 0.3, 1], palm: [0.75, 0.75, 0], curl: 20 },
  point: { wrist: [0.16, -0.36, 0.56], elbow: [-0.85, -1, -0.1], fingers: [0.35, 0.6, 0.8], palm: [0.9, -0.25, -0.3], curl: 42 },
  meet: { wrist: [0.3, -0.55, 0.5], elbow: [-0.8, -0.8, -0.3], fingers: [0.75, 0.15, 0.7], palm: [0.5, 0.2, -0.9], curl: 34 },
  hair: { wrist: [0.02, 0.33, 0.26], elbow: [-0.85, -0.5, 0.35], fingers: [0.25, 0.8, -0.55], palm: [1, 0, 0.1], curl: 24 },
} satisfies Record<string, Hold>;
/** When a hand does what. `hang`: it is down at the side. */
type Plan = readonly (readonly [number, keyof typeof HOLDS | 'hang'])[];

interface Gesture {
  name: string;
  /** The clip that the rest of the body follows, if not Idle. */
  on?: string;
  seconds: number;
  right: Plan;
  left: Plan;
}
const GESTURES: readonly Gesture[] = [
  { name: 'Clasp', seconds: 6, right: [[0, 'clasp']], left: [[0, 'under']] },
  { name: 'Strap', seconds: 6, right: [[0, 'hang']], left: [[0, 'strap']] },
  { name: 'Across', seconds: 6, right: [[0, 'across']], left: [[0, 'hang']] },
  { name: 'Pocket', seconds: 6, right: [[0, 'pocket']], left: [[0, 'hang']] },
  { name: 'SitLap', on: 'Sit', seconds: 8, right: [[0, 'lap']], left: [[0, 'lapUnder']] },
  { name: 'SitFold', on: 'Sit', seconds: 8, right: [[0, 'fold']], left: [[0, 'foldUnder']] },
  { name: 'SitHalf', on: 'Sit', seconds: 8, right: [[0, 'hang']], left: [[0, 'lap']] },
  { name: 'Hair', seconds: 6, right: [[0, 'hang'], [0.5, 'hang'], [1.5, 'hair'], [2.3, 'hair'], [3.5, 'hang']], left: [[0, 'hang']] },
  { name: 'TalkRight', seconds: 9, right: [[0, 'hang'], [0.4, 'hang'], [1.1, 'low'], [1.6, 'open'], [2.1, 'low'], [2.7, 'point'], [3.1, 'low'], [3.6, 'open'], [4.9, 'low'], [6, 'hang']], left: [[0, 'hang'], [2.4, 'hang'], [3.2, 'low'], [3.9, 'low'], [5, 'hang']] },
  { name: 'TalkLow', seconds: 7, right: [[0, 'hang'], [0.8, 'hang'], [1.5, 'low'], [2, 'meet'], [2.4, 'low'], [3.4, 'hang']], left: [[0, 'hang'], [0.9, 'hang'], [1.8, 'meet'], [2.5, 'low'], [3, 'open'], [3.8, 'low'], [4.9, 'hang']] },
  { name: 'TalkFold', seconds: 8, right: [[0, 'clasp'], [0.7, 'clasp'], [1.3, 'open'], [1.8, 'meet'], [2.4, 'open'], [3.4, 'clasp']], left: [[0, 'under'], [4.6, 'under'], [5.2, 'low'], [5.8, 'open'], [6.8, 'under']] },
];

/** Around which way the fingers of the right hand close. */
const CURL = new Vector3(0.58, 0.25, 0.77).normalize();
/** The bones of the left arm. */
export const LEFT_ARM = /^(upperArm|armBend|foreArm|elbowBend|foreArmTwist|hand|thumb\d|index\d|middle\d|ring\d|pinky\d|others\d)_L\./;
const FINGER = /^(index|middle|ring|pinky|others)([123])_([LR])\.quaternion$/;
const mirrored = (v: Vector3, side: Side): Vector3 => (side === 'R' ? v : new Vector3(v.x, -v.y, -v.z));
const curled = (degrees: number, joint: number, side: Side): Quaternion => new Quaternion().setFromAxisAngle(mirrored(CURL.clone(), side), degrees * (joint === 1 ? 0.6 : 1.4) * RAD);

/** The turns of all bones of an arm, against their parents, for something the hand does. */
function hold(rig: Rig, side: Side, what: Hold): Map<string, Quaternion> {
  const sign = side === 'R' ? 1 : -1;
  const way = ([x, y, z]: Way): Vector3 => new Vector3(x * sign, y, z);
  const upper = rig.part(`upperArm_${side}`, `foreArm_${side}`);
  const lower = rig.part(`foreArm_${side}`, `hand_${side}`);
  const start = rig.get(`upperArm_${side}`);
  const size = upper.length() + lower.length();
  // Shirts of men stand out further.
  const wrist0 = way(what.wrist).multiplyScalar(size).add(start);
  if (size > 0.48 && what.wrist[2] > 0.2 && what.wrist[1] < -0.3) wrist0.z += 0.03;
  // Wide blouses would swallow a hand that lies close.
  if (size <= 0.48 && what === HOLDS.pocket) wrist0.x -= 0.035 * sign;
  const hinge = new Vector3(-0.77, 0, 0.64 * sign);
  const bend = reach(start, wrist0, upper, lower, hinge, way(what.elbow));
  const [index, others] = [rig.part(`hand_${side}`, `index1_${side}`), rig.names.has(`others1_${side}`) ? rig.part(`hand_${side}`, `others1_${side}`) : rig.part(`hand_${side}`, `ring1_${side}`)];
  const flat = index.clone().sub(others).cross(others).multiplyScalar(sign);
  const hand = carry(others, flat, way(what.fingers), way(what.palm));
  const wrist = bend.lower.clone().invert().multiply(hand);
  // The skin of the forearm goes half of the way when the hand turns.
  const axis = lower.clone().normalize();
  const { x, y, z } = axis.clone().multiplyScalar(axis.dot(new Vector3(wrist.x, wrist.y, wrist.z)));
  const twist = new Quaternion(x, y, z, wrist.w).normalize();
  const elbow = bend.upper.clone().invert().multiply(bend.lower);
  const half = (q: Quaternion): Quaternion => NONE.clone().slerp(q, 0.5);
  const out = new Map([
    [`upperArm_${side}`, bend.upper], [`armBend_${side}`, half(bend.upper)], [`foreArm_${side}`, elbow], [`elbowBend_${side}`, half(elbow)], [`foreArmTwist_${side}`, half(twist)], [`hand_${side}`, wrist],
  ]);
  for (const finger of ['index', 'middle', 'ring', 'pinky', 'others'])
    for (const joint of [1, 2, 3]) out.set(`${finger}${joint}_${side}`, curled(what.curl * (finger === 'index' ? 0.85 : 1), joint, side));
  return out;
}

const ease = (x: number): number => x * x * x * (x * (x * 6 - 15) + 10);

function gesture({ name, seconds, right, left }: Gesture, rig: Rig, idle: AnimationClip): AnimationClip {
  const slower = seconds / idle.duration;
  const tracks = idle.tracks.map((t) => {
    const copy = t.clone();
    copy.times = Float32Array.from(t.times, (x) => x * slower);
    return copy;
  });
  const steps = Math.round(seconds * 10);
  const all = Array.from({ length: steps + 1 }, (_, i) => (i / steps) * seconds);
  for (const [side, plan] of [['R', right], ['L', left]] as const) {
    if (plan.every(([, what]) => what === 'hang')) continue;
    const poses = new Map(plan.filter(([, what]) => what !== 'hang').map(([, what]) => [what, hold(rig, side, HOLDS[what as keyof typeof HOLDS])]));
    // A hand that rests somewhere needs two moments, not a hundred.
    const times = plan.length === 1 ? [0, seconds] : all;
    const bones = [...([...poses.values()][0]?.keys() ?? [])].filter((bone) => rig.names.has(bone));
    for (const bone of bones) {
      const at = `${bone}.quaternion`;
      const old = tracks.findIndex((t) => t.name === at);
      const hang = old >= 0 ? new QuaternionLinearInterpolant(tracks[old].times, tracks[old].values, 4) : null;
      const pose = (what: Plan[number][1], t: number): Quaternion => (what === 'hang' ? (hang ? new Quaternion().fromArray(hang.evaluate(t)) : new Quaternion()) : (poses.get(what)?.get(bone)?.clone() ?? new Quaternion()));
      // The hand and the fingers follow the arm by a moment.
      const late = /^hand/.test(bone) ? 0.07 : FINGER.test(at) ? 0.12 : 0;
      const values: number[] = [];
      for (const time of times) {
        const t = (time - late + seconds) % seconds;
        let i = plan.length - 1;
        while (i > 0 && plan[i][0] > t) i--;
        const [from, what] = plan[i];
        const [until, next] = i + 1 < plan.length ? plan[i + 1] : [seconds, plan[0][1]];
        values.push(...pose(what, time).slerp(pose(next, time), plan.length === 1 ? 0 : ease((t - from) / (until - from))).toArray());
      }
      const track = new QuaternionKeyframeTrack(at, times, values);
      if (old >= 0) tracks[old] = track;
      else tracks.push(track);
    }
  }
  return new AnimationClip(name, seconds, tracks);
}

/** Gestures whose turns nobody has asked for yet. To work them all out at once would stop a phone for a moment. */
const waiting = new WeakMap<AnimationClip, () => AnimationClip>();
/** Call this before a clip is played. */
export function ready(clip: AnimationClip): AnimationClip {
  const make = waiting.get(clip);
  if (make) {
    waiting.delete(clip);
    clip.tracks = make().tracks;
  }
  return clip;
}

/** Hands of a clip are stiff as boards. A hand that does nothing is half closed. */
const LIMP: Record<string, number> = { Idle: 14, Walk: 16, Run: 34, Talk: 15, Speak: 13, Sit: 14, SitTalk: 14, Wave: 8 };
function loosen({ name, tracks }: AnimationClip, rig: Rig): void {
  const by = LIMP[name];
  if (!by) return;
  const q = new Quaternion();
  for (const track of tracks) {
    const found = FINGER.exec(track.name);
    if (!found || !rig.names.has(track.name.split('.')[0])) continue;
    const add = curled(by, Number(found[2]), found[3] as Side);
    for (let i = 0; i < track.values.length; i += 4) q.fromArray(track.values, i).premultiply(add).toArray(track.values, i);
  }
}

/** People in a crowd lift their hands, but few stretch them to the sky, where no shirt can follow. */
function calmCheer(clips: AnimationClip[], idle: AnimationClip): void {
  const cheer = AnimationClip.findByName(clips, 'Cheer');
  if (!cheer) return;
  const q = new Quaternion();
  for (const track of cheer.tracks) {
    if (!/^(upperArm|armBend)_[LR]\.quaternion$/.test(track.name)) continue;
    for (let i = 0; i < track.values.length; i += 4) NONE.clone().slerp(q.fromArray(track.values, i), 0.68).toArray(track.values, i);
  }
  // Every other one lifts one arm only.
  const slower = cheer.duration / idle.duration;
  const left = idle.tracks.filter((t) => LEFT_ARM.test(t.name)).map((t) => {
    const copy = t.clone();
    copy.times = Float32Array.from(t.times, (x) => x * slower);
    return copy;
  });
  clips.push(new AnimationClip('CheerOne', cheer.duration, [...cheer.tracks.filter((t) => !LEFT_ARM.test(t.name)), ...left]));
}

/** Adds ways to stand and gestures to the clips of a file. `root`: the model at rest. */
export function addStances(root: Object3D, clips: AnimationClip[]): void {
  const idle = AnimationClip.findByName(clips, 'Idle');
  if (!idle || AnimationClip.findByName(clips, STANCES[0])) return;
  const rig = new Rig(root);
  if (!['hips', 'thigh_L', 'foot_R', 'upperArm_L', 'hand_R', 'index1_L'].every((bone) => rig.names.has(bone))) return;
  clips.forEach((clip) => loosen(clip, rig));
  calmCheer(clips, idle);
  clips.push(...STANCES.map((name) => stand(name, rig, idle)), ...GESTURES.flatMap((g) => {
    const base = AnimationClip.findByName(clips, g.on ?? 'Idle');
    if (!base) return [];
    const clip = new AnimationClip(g.name, g.seconds, []);
    waiting.set(clip, () => gesture(g, rig, base));
    return [clip];
  }));
  const sit = AnimationClip.findByName(clips, 'Sit');
  if (sit) clips.push(...SEATS.map((name) => seat(name, sit)));
}

import { AnimationClip, AnimationMixer, Bone, Group, QuaternionKeyframeTrack, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { addStances, ready, STANCES } from '../../src/actors/stances';

/** The bones that matter, in the measures of the files. */
function body(): Group {
  const root = new Group();
  const bones = new Map<string, Group | Bone>([['', root]]);
  const add = (name: string, parent: string, x: number, y: number, z: number): void => {
    const b = new Bone();
    b.name = name;
    b.position.set(x, y, z);
    bones.get(parent)!.add(b);
    bones.set(name, b);
  };
  add('hips', '', 0, 0.85, -0.08);
  add('spine', 'hips', 0, 0.1, 0);
  for (const [s, side] of [[1, 'L'], [-1, 'R']] as const) {
    add(`thigh_${side}`, 'hips', 0.09 * s, -0.03, 0.05);
    add(`shin_${side}`, `thigh_${side}`, 0, -0.37, 0.01);
    add(`foot_${side}`, `shin_${side}`, 0, -0.37, 0.03);
    add(`upperArm_${side}`, 'spine', 0.15 * s, 0.32, 0.1);
    add(`foreArm_${side}`, `upperArm_${side}`, 0.046 * s, -0.231, 0.003);
    add(`hand_${side}`, `foreArm_${side}`, 0.022 * s, -0.217, 0.048);
    add(`index1_${side}`, `hand_${side}`, -0.021 * s, -0.087, 0.034);
    add(`others1_${side}`, `hand_${side}`, 0.006 * s, -0.087, 0.003);
  }
  root.updateMatrixWorld(true);
  return root;
}
const idle = (): AnimationClip => new AnimationClip('Idle', 6, [new QuaternionKeyframeTrack('spine.quaternion', [0, 6], [0, 0, 0, 1, 0, 0, 0, 1])]);

describe('ways to stand', () => {
  const root = body();
  const clips = [idle()];
  addStances(root, clips);
  const at = (clip: AnimationClip, time: number, bone: string): Vector3 => {
    const mixer = new AnimationMixer(root);
    mixer.clipAction(ready(clip)).play().time = time;
    mixer.update(0);
    root.updateMatrixWorld(true);
    const out = root.getObjectByName(bone)!.getWorldPosition(new Vector3());
    mixer.stopAllAction();
    mixer.uncacheRoot(root);
    return out;
  };

  it('keep both feet where they are while the weight moves from one leg to the other', () => {
    for (const name of STANCES) {
      const clip = AnimationClip.findByName(clips, name)!;
      for (const foot of ['foot_L', 'foot_R']) {
        const [left, right] = [at(clip, 0, foot), at(clip, clip.duration / 2, foot)];
        expect(left.distanceTo(right)).toBeLessThan(0.004);
        expect(left.y).toBeCloseTo(0.08, 2);
      }
      expect(at(clip, 0, 'hips').x - at(clip, clip.duration / 2, 'hips').x).toBeGreaterThan(0.05);
    }
  });

  it('bring the hands of folded arms together, and no arm further than it reaches', () => {
    const clasp = AnimationClip.findByName(clips, 'Clasp')!;
    expect(at(clasp, 1, 'hand_L').distanceTo(at(clasp, 1, 'hand_R'))).toBeLessThan(0.2);
    for (const clip of clips) for (const values of ready(clip).tracks.map((t) => t.values)) expect(values.every((v) => Number.isFinite(v))).toBe(true);
  });

  it('are added only once, and not to a file without such bones', () => {
    const count = clips.length;
    addStances(root, clips);
    expect(clips).toHaveLength(count);
    const other = [idle()];
    addStances(new Group(), other);
    expect(other).toHaveLength(1);
  });
});

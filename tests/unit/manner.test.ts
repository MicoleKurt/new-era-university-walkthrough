import { AnimationClip, Bone, Group, Quaternion, QuaternionKeyframeTrack, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { glance, habitOf, Manner, middleOf } from '../../src/actors/manner';

const at = (angle: number): number[] => new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), angle).toArray();
const walk = new AnimationClip('Walk', 1, [new QuaternionKeyframeTrack('upperArm_L.quaternion', [0, 0.5, 1], [...at(-0.4), ...at(0.4), ...at(-0.4)])]);

function body(): { model: Group; arm: Bone; head: Bone; hips: Bone } {
  const model = new Group();
  const bone = (name: string, parent: Group | Bone, y: number): Bone => {
    const b = new Bone();
    b.name = name;
    b.position.y = y;
    parent.add(b);
    return b;
  };
  const hips = bone('hips', model, 0.9);
  const chest = bone('chest', hips, 0.3);
  return { model, hips, arm: bone('upperArm_L', chest, 0.2), head: bone('head', chest, 0.4) };
}

describe('the way people stand and walk', () => {
  it('differs between people, and stays the same for one of them', () => {
    expect(habitOf(0.2)).toEqual(habitOf(0.2));
    expect(habitOf(0.2).step).not.toBeCloseTo(habitOf(0.7).step, 3);
    for (let i = 0; i < 40; i++) {
      const { step, swing } = habitOf(i / 40);
      expect(step).toBeGreaterThan(0.9);
      expect(step).toBeLessThan(1.1);
      expect(Math.min(...swing)).toBeGreaterThan(0.2);
      expect(Math.max(...swing)).toBeLessThan(1.6);
    }
  });

  it('turns the eyes without a jump', () => {
    let before = glance(0.3, 0, 4);
    for (let t = 0.02; t < 30; t += 0.02) {
      const now = glance(0.3, t, 4);
      expect(Math.abs(now - before)).toBeLessThan(0.12);
      before = now;
    }
  });

  it('finds the middle of a swing', () => {
    const middle = middleOf(walk, 'upperArm_L')!;
    expect(middle.x).toBeCloseTo(-Math.sin(0.2) / 3, 1);
    expect(middleOf(walk, 'head')).toBeNull();
  });

  it('never adds up over time on a bone that the clip leaves alone', () => {
    const { model, head, hips } = body();
    const manner = new Manner(model, walk, 0.37);
    const turned: number[] = [];
    for (let i = 0; i < 600; i++) {
      manner.release();
      expect(head.quaternion.angleTo(new Quaternion())).toBeLessThan(1e-6);
      expect(hips.position.x).toBeCloseTo(0, 9);
      manner.apply(1 / 30, 0, 1, 0, 0);
      turned.push(head.quaternion.angleTo(new Quaternion()));
    }
    expect(Math.max(...turned)).toBeGreaterThan(0.03);
    expect(Math.max(...turned)).toBeLessThan(0.6);
    expect(Math.abs(hips.position.x)).toBeLessThan(0.05);
  });
});

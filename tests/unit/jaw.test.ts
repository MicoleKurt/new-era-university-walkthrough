import { AnimationClip, Object3D, Quaternion, QuaternionKeyframeTrack, Vector3 } from 'three';
import { expect, it } from 'vitest';
import { calmJaw } from '../../src/actors/character';

it('keeps the jaw shut while talking, and opens it less for laughing', () => {
  const jaw = new Object3D();
  jaw.name = 'jaw';
  const open = new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), 0.5);
  const clips = ['SitTalk', 'Cheer'].map((name) => new AnimationClip(name, 1, [new QuaternionKeyframeTrack('jaw.quaternion', [0], open.toArray())]));
  calmJaw(clips, jaw);
  const angles = clips.map((c) => new Quaternion().fromArray(c.tracks[0].values).angleTo(jaw.quaternion));
  expect(angles[0]).toBeCloseTo(0, 3);
  expect(angles[1]).toBeCloseTo(0.2, 3);
});

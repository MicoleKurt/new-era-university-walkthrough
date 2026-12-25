import { AnimationClip, Bone, BoxGeometry, BufferAttribute, Group, MeshStandardMaterial, QuaternionKeyframeTrack, Skeleton, SkinnedMesh } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { CharacterAsset } from '../../src/actors/character';

/** Two people on one skeleton, the way the crowd files hold them: the node above everybody has a similar name. */
function crowd(): GLTF {
  const scene = new Group();
  const all = new Group();
  all.name = 'Crowd_F';
  const hips = new Bone();
  hips.name = 'hips';
  all.add(hips);
  for (const name of ['Crowd_f2', 'Crowd_f3']) {
    const geometry = new BoxGeometry(0.4, 1.6, 0.3);
    const count = geometry.getAttribute('position').count;
    geometry.setAttribute('skinIndex', new BufferAttribute(new Uint16Array(count * 4), 4));
    geometry.setAttribute('skinWeight', new BufferAttribute(new Float32Array(count * 4).map((_, i) => (i % 4 === 0 ? 1 : 0)), 4));
    const person = new Group();
    person.name = name;
    const part = new SkinnedMesh(geometry, new MeshStandardMaterial());
    part.name = `${name}_1`;
    part.bind(new Skeleton([hips]));
    person.add(part);
    all.add(person);
  }
  const far = new Group();
  far.name = 'Far_f3';
  all.add(far);
  scene.add(all);
  const turn = new QuaternionKeyframeTrack('hips.quaternion', [0, 1], [0, 0, 0, 1, 0, 1, 0, 0]);
  return { scene, animations: ['Idle', 'Walk', 'Run', 'Wave'].map((name) => new AnimationClip(name, 1, [turn])) } as unknown as GLTF;
}

describe('the crowd', () => {
  it('gives each student their own body, on the skeleton that moves them', () => {
    const asset = new CharacterAsset(crowd(), 'people.glb');
    expect(asset.has('f3')).toBe(true);
    expect(asset.has('m2')).toBe(false);
    const student = asset.create(0, 'f3');
    const names: string[] = [];
    student.root.traverse((o) => names.push(o.name));
    expect(names).toContain('hips');
    expect(names).toContain('Crowd_f3_1');
    expect(names).not.toContain('Crowd_f2_1');
    expect(names).not.toContain('Far_f3');
  });
});

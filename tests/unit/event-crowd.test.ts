import {
  AnimationClip, Bone, BoxGeometry, BufferAttribute, Group, type InstancedMesh, MeshStandardMaterial, PerspectiveCamera, QuaternionKeyframeTrack, Skeleton, SkinnedMesh, Vector3,
} from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { CharacterAsset } from '../../src/actors/character';
import { EventCrowd, fly } from '../../src/actors/event-crowd';
import type { CampusEvent, EventPerson } from '../../src/types';

const TURN = Math.SQRT1_2;

/** One student with a simple body for the distance, on a skeleton of one bone that turns by a quarter within `Talk`. */
function file(): GLTF {
  const scene = new Group();
  const hips = new Bone();
  hips.name = 'hips';
  hips.position.y = 1;
  scene.add(hips);
  scene.updateMatrixWorld(true);
  for (const name of ['Crowd_f2', 'Far_f2', 'Item_Phone']) {
    const geometry = new BoxGeometry(0.4, 1.6, 0.3);
    const count = geometry.getAttribute('position').count;
    geometry.setAttribute('skinIndex', new BufferAttribute(new Uint16Array(count * 4), 4));
    geometry.setAttribute('skinWeight', new BufferAttribute(new Float32Array(count * 4).map((_, i) => (i % 4 === 0 ? 1 : 0)), 4));
    const mesh = new SkinnedMesh(geometry, new MeshStandardMaterial());
    mesh.name = name;
    mesh.userData.scale = 1.05;
    mesh.bind(new Skeleton([hips]));
    scene.add(mesh);
  }
  const still = new QuaternionKeyframeTrack('hips.quaternion', [0, 2], [0, 0, 0, 1, 0, 0, 0, 1]);
  const turning = new QuaternionKeyframeTrack('hips.quaternion', [0, 2], [0, 0, 0, 1, 0, TURN, 0, TURN]);
  const names = ['Idle', 'Walk', 'Run', 'Wave', 'Phone', 'VolleyReady'];
  return { scene, animations: [...names.map((n) => new AnimationClip(n, 2, [still])), new AnimationClip('Talk', 2, [turning]), new AnimationClip('VolleyServe', 2, [turning])] } as unknown as GLTF;
}

const person = (x: number, z: number, more: Partial<EventPerson> = {}): EventPerson => ({ model: 'f2', position: [x, 0, z], yaw: 0, clips: ['Idle'], acts: [], tint: null, ...more });
const event = (people: EventPerson[], ball: CampusEvent['ball'] = []): CampusEvent => ({ id: 'party', period: 10, people, ball });
const box = { center: new Vector3(), right: new Vector3(1, 0, 0), up: new Vector3(0, 0, -1), range: 30 };

/** Looks north from the origin. */
function eye(): PerspectiveCamera {
  const camera = new PerspectiveCamera(60, 1, 0.1, 2000);
  camera.position.set(0, 1.6, 0);
  camera.lookAt(0, 1.6, -10);
  return camera;
}

function crowd(...events: CampusEvent[]): EventCrowd {
  const all = new EventCrowd(events, () => {});
  all.add(new CharacterAsset(file(), 'people.glb'));
  return all;
}

/** How many copies of each mesh are drawn, in the order near, far, shadow, item. */
function drawn(all: EventCrowd): number[] {
  return (all.root.children as InstancedMesh[]).filter((m) => m.isInstancedMesh).map((m) => (m.visible ? m.count : 0));
}

describe('people at an event', () => {
  it('are drawn in full close by, simply far away, and only as shadows behind the camera', () => {
    const all = crowd(event([person(0, -6), person(1, -40), person(0, 8)]));
    const [near, far, shadow, item] = (all.update(0.1, eye(), box, null), drawn(all));
    expect([near, far, shadow, item]).toEqual([1, 1, 2, 0]);
  });

  it('are left out when the event is far away', () => {
    const all = crowd(event([person(0, -400)]));
    all.update(0.1, eye(), box, null);
    expect(drawn(all)).toEqual([0, 0, 0, 0]);
  });

  it('hold a phone only while they use it', () => {
    const all = crowd(event([person(0, -6, { clips: ['Phone'] })]));
    all.update(0.1, eye(), box, null);
    expect(drawn(all)).toEqual([1, 0, 1, 1]);
  });

  it('do what the game asks for at the right moment', () => {
    const all = crowd(event([person(0, -6, { clips: ['VolleyReady'], acts: [[4, 'VolleyServe']] })]));
    const camera = eye();
    const row = (): number => ((all.root.children[0] as InstancedMesh).geometry.getAttribute('aPose').array as Float32Array)[1];
    for (let t = 0; t < 39; t++) all.update(0.1, camera, box, null);
    const before = row();
    for (let t = 0; t < 10; t++) all.update(0.1, camera, box, null);
    // A second into the serve, half of its 30 rows have passed. Clips stand in the atlas in the order of the file, Idle with 12 rows and the others with 30.
    expect(before).toBeLessThan(180);
    expect(row()).toBeGreaterThan(192 + 10);
    expect(row()).toBeLessThan(192 + 20);
  });

  it('look at the visitor and wave, without turning the feet', () => {
    const all = crowd(event([person(0, -6)]));
    const camera = eye();
    for (let t = 0; t < 12; t++) all.update(0.1, camera, box, new Vector3(2, 0, -6));
    const m = (all.root.children[0] as InstancedMesh).instanceMatrix.array;
    expect(Math.atan2(m[8], m[0])).toBeCloseTo(0, 5);
    // Neck and shoulders together, see crowdLook() in pose-atlas.ts.
    expect(m[3] + m[11]).toBeGreaterThan(1.2);
    expect(m[5]).toBeGreaterThan(1.05 * 0.95 - 1e-5); // everybody has a height of their own
    expect(m[5]).toBeLessThan(1.05 * 1.05 + 1e-5);
  });

  it('are not walked through', () => {
    const all = crowd(event([person(3, 3)]));
    const visitor = new Vector3(3.1, 0, 3);
    all.makeRoom(visitor);
    expect(visitor.distanceTo(new Vector3(3, 0, 3))).toBeCloseTo(0.42, 5);
  });
});

describe('the ball', () => {
  const hits: CampusEvent['ball'] = [[1, 0, 2, 0], [2, 6, 1, 3], [4, 0, 2, 0]];
  it('is where it is hit, and higher in between', () => {
    const at = (t: number): Vector3 => fly(hits, t, new Vector3());
    expect(at(1).toArray()).toEqual([0, 2, 0]);
    expect(at(2).toArray()).toEqual([6, 1, 3]);
    expect(at(1.5).y).toBeCloseTo(1.5 + 9.81 / 8, 5);
    expect(at(1.999).y).toBeCloseTo(1, 1);
    expect(at(9).toArray()).toEqual([0, 2, 0]);
  });

  it('rests in the hand of somebody who holds it', () => {
    expect(fly([[0, 1, 1, 1], [3, 1, 1, 1], [4, 5, 1, 1]], 2, new Vector3()).toArray()).toEqual([1, 1, 1]);
  });
});

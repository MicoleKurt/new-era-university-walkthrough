import { Bone, BoxGeometry, BufferAttribute, BufferGeometry, Group, Mesh, MeshStandardMaterial, Skeleton, SkinnedMesh } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { cards, FineHair, strandsFor } from '../../src/actors/fine-hair';

/** One card of three rows on the look f3, the way hair.glb holds them: whole numbers, brought to size by the node. */
function file(): GLTF {
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Uint16Array([0, 20, 0, 0, 10, 0, 0, 0, 0, 5, 0, 0, 5, 10, 0, 5, 20, 0]), 3));
  geometry.setAttribute('skinIndex', new BufferAttribute(new Uint8Array(24).map((_, i) => (i % 4 === 0 ? 1 : 0)), 4));
  const mesh = new Mesh(geometry, new MeshStandardMaterial({ name: 'HAIR_STRANDS' }));
  mesh.name = 'Hair_f3';
  mesh.scale.setScalar(0.01);
  mesh.position.y = 1.5;
  mesh.userData = { bones: ['neck', 'head'], rows: '3' };
  const scene = new Group();
  scene.add(mesh);
  return { scene } as unknown as GLTF;
}

function person(): Group {
  const bones = ['hips', 'chest', 'head', 'neck'].map((name) => Object.assign(new Bone(), { name }));
  const root = new Group();
  for (const name of ['SKIN_f3', 'HAIR_f3']) {
    const mesh = new SkinnedMesh(new BoxGeometry(), new MeshStandardMaterial({ name }));
    mesh.bind(new Skeleton(bones));
    root.add(mesh);
  }
  return root;
}

describe('hair in single strands', () => {
  it('makes two triangles between two rows of a card', () => {
    expect([...cards('3', 6)]).toEqual([0, 1, 5, 5, 1, 4, 1, 2, 4, 4, 2, 3]);
    expect(() => cards('33', 6)).toThrow();
  });

  it('goes onto the bones of the same names and gives way further off', () => {
    const root = person();
    const made = strandsFor(root, new FineHair(file()));
    expect(made?.plain).toHaveLength(1);
    const { geometry, skeleton } = made?.fine as SkinnedMesh;
    expect(skeleton.bones[geometry.getAttribute('skinIndex').getX(0)].name).toBe('head');
    expect(geometry.getAttribute('position').getY(0)).toBeCloseTo(1.7);
    // From the root downwards.
    expect(geometry.getAttribute('strand').getY(0)).toBeCloseTo(-1);
  });

  it('leaves somebody alone whose look it does not know', () => {
    const root = person();
    (root.children[0] as SkinnedMesh<BufferGeometry, MeshStandardMaterial>).material.name = 'SKIN_f4';
    expect(strandsFor(root, new FineHair(file()))).toBeNull();
  });
});

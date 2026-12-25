import { BoxGeometry, BufferAttribute, Group, Mesh, MeshStandardMaterial } from 'three';
import { describe, expect, it } from 'vitest';
import { BakedLight } from '../../src/world/baked-light';

const files = { maps: { ground: 'ground', ground_wall: 'gate', gym: 'gym' }, bounds: [0, 0, 1, 1] as [number, number, number, number], scale: 1, indoor: ['gym', 'gym_d'] };

/** A mesh as a packed model has it: the name stands on the node above. */
function part(name: string, vertexLight = false): Mesh {
  const geometry = new BoxGeometry();
  const count = geometry.getAttribute('position').count;
  geometry.setAttribute('uv1', new BufferAttribute(new Float32Array(count * 2), 2));
  if (vertexLight) geometry.setAttribute('uv2', new BufferAttribute(new Float32Array(count * 2), 2));
  const mesh = new Mesh(geometry, stone);
  mesh.name = 'mesh_7';
  const node = new Group();
  node.name = name;
  node.add(mesh);
  return mesh;
}
const stone = new MeshStandardMaterial();
const keyOf = (mesh: Mesh): string => (mesh.material as MeshStandardMaterial).customProgramCacheKey();

describe('traced light', () => {
  it('finds the group of a part by the name above it, the longest name first', () => {
    const light = new BakedLight(files);
    const [ground, wall, other] = [part('ground@1@2_stone'), part('ground_wall_stone'), part('ground_wall_stone')];
    for (const mesh of [ground, wall, other]) light.light(mesh);
    expect(keyOf(ground)).toContain('light-map');
    expect(wall.material).not.toBe(ground.material);
    expect(wall.material).toBe(other.material);
  });

  it('reads the light of small parts from their vertices, and shares materials between groups', () => {
    const light = new BakedLight(files);
    const [a, b, room] = [part('gate_d@1@1_stone', true), part('library_d@1@1_stone', true), part('gym_d@1@1_stone', true)];
    for (const mesh of [a, b, room]) light.light(mesh);
    expect(keyOf(a)).toContain('light-vertex');
    expect(a.geometry.getAttribute('aLightA')).toBeDefined();
    expect(a.material).toBe(b.material);
    expect(room.material).not.toBe(a.material);
  });
});

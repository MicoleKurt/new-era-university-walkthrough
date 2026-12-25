import { BoxGeometry, Group, type InstancedMesh, Mesh, MeshStandardMaterial, PerspectiveCamera, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import type { Placement } from '../../src/types';
import { MaterialLibrary } from '../../src/world/materials';
import { Props } from '../../src/world/props';

/** A car of 2 x 1.5 x 4 m with a simpler body for the distance. */
function garage(): Group {
  const source = new Group();
  const car = new Group();
  car.name = 'car';
  const body = new Mesh(new BoxGeometry(2, 1.5, 4), new MeshStandardMaterial());
  body.name = 'body';
  const simple = new Mesh(new BoxGeometry(2, 1.5, 4), new MeshStandardMaterial());
  simple.name = 'far_body';
  for (const mesh of [body, simple]) mesh.castShadow = true;
  car.add(body, simple);
  source.add(car);
  return source;
}

const at = (x: number, z: number, ...rest: number[]): Placement => [x, 0, z, 0, 1, ...rest] as Placement;
/** Looks north from the origin. */
function eye(): PerspectiveCamera {
  const camera = new PerspectiveCamera(60, 1, 0.1, 2000);
  camera.position.set(0, 1.6, 0);
  camera.lookAt(0, 1.6, -10);
  return camera;
}
const box = { center: new Vector3(), right: new Vector3(1, 0, 0), up: new Vector3(0, 0, -1), range: 30 };

function drawn(props: Props): { near: number; far: number; shadow: number } {
  const [near, far, shadow] = props.root.children as InstancedMesh[];
  const count = (m: InstancedMesh): number => (m.visible ? m.count : 0);
  return { near: count(near), far: count(far), shadow: count(shadow) };
}

describe('placed things', () => {
  it('are drawn in detail close by, simply far away, and not at all behind the camera', () => {
    const props = new Props(garage(), { car: [at(0, -10), at(0, -90), at(0, 10), at(200, -20)] }, new MaterialLibrary());
    props.update(eye(), box);
    expect(drawn(props)).toEqual({ near: 1, far: 1, shadow: 2 });
  });

  it('cast shadows into the picture from outside of it', () => {
    const props = new Props(garage(), { car: [at(0, 10)] }, new MaterialLibrary());
    props.update(eye(), box);
    expect(drawn(props)).toEqual({ near: 0, far: 0, shadow: 1 });
  });

  it('are sorted again when the camera turns', () => {
    const props = new Props(garage(), { car: [at(0, 10)] }, new MaterialLibrary());
    const camera = eye();
    props.update(camera, box);
    camera.lookAt(0, 1.6, 10);
    props.update(camera, box);
    expect(drawn(props).near).toBe(1);
  });

  it('lean with the road they stand on', () => {
    const props = new Props(garage(), { car: [at(0, -10, 0.1, 0)] }, new MaterialLibrary());
    props.update(eye(), box);
    const [near] = props.root.children as InstancedMesh[];
    // The road climbs towards the east, so the car's own east points upwards.
    expect(near.instanceMatrix.array[1]).toBeCloseTo(0.0995, 3);
  });
});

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
  const body = new Mesh(new BoxGeometry(2, 1.5, 4, 20, 20, 20), new MeshStandardMaterial());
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

  it('share a draw call when the simple version saves next to nothing', () => {
    const source = garage();
    (source.getObjectByName('body') as Mesh).geometry = new BoxGeometry(2, 1.5, 4);
    const props = new Props(source, { car: [at(0, -10), at(0, -90), at(2, -95)] }, new MaterialLibrary());
    props.update(eye(), box);
    expect(drawn(props)).toEqual({ near: 3, far: 0, shadow: 1 });
  });

  it('show their finest version right in front of the camera', () => {
    const source = garage();
    const fine = new Mesh(new BoxGeometry(2, 1.5, 4, 40, 40, 40), new MeshStandardMaterial());
    fine.name = 'close_body';
    source.getObjectByName('car')?.add(fine);
    const props = new Props(source, { car: [at(0, -10), at(0, -40), at(0, -90)] }, new MaterialLibrary());
    props.update(eye(), box);
    const shown = (props.root.children as InstancedMesh[]).map((m) => (m.visible ? m.count : 0));
    expect(shown.slice(0, 3)).toEqual([1, 1, 1]);
  });

  it('take what stands on tables from the model, and move vehicles off a kerb', () => {
    const source = garage();
    const laid = new Group();
    laid.name = 'laid';
    laid.userData = { instances: { cup: [at(0, -5)] }, settled: [[3, -10, 0.2, 0.1, 0]] };
    const cup = new Group();
    cup.name = 'cup';
    cup.add(new Mesh(new BoxGeometry(0.1, 0.1, 0.1), new MeshStandardMaterial()));
    source.add(laid, cup);
    const props = new Props(source, { car: [at(3, -10)] }, new MaterialLibrary());
    props.update(eye(), box);
    const meshes = props.root.children as InstancedMesh[];
    expect(meshes[meshes.length - 1].count).toBe(1);
    expect([...meshes[0].instanceMatrix.array.slice(12, 15)].map((v) => Math.round(v * 100) / 100)).toEqual([3.2, 0.1, -10]);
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

describe('things in rooms', () => {
  it('are brighter by the eighth number of their row, wherever the camera sorts them', () => {
    const list = [at(3, -10), at(0, -12, 0, 0, 2.5)];
    const props = new Props(garage(), { car: list }, new MaterialLibrary());
    props.update(eye(), box);
    const near = (props.root.children as InstancedMesh[])[0];
    expect(near.count).toBe(2);
    expect(Array.from(near.instanceColor?.array ?? [])).toEqual([1, 1, 1, 2.5, 2.5, 2.5]);
    expect((new Props(garage(), { car: [at(0, -10)] }, new MaterialLibrary()).root.children as InstancedMesh[])[0].instanceColor).toBeNull();
  });
});

it('things that all stand in rooms cast no shadow and are hidden from far away', () => {
  const props = new Props(garage(), { car: [at(0, -10, 0, 0, 1.6), at(0, -60, 0, 0, 1.6)] }, new MaterialLibrary());
  props.update(eye(), box);
  expect((props.root.children as InstancedMesh[]).map((m) => (m.visible ? m.count : 0))).toEqual([1, 0]);
});

it('a hedge mixes its pieces along the row, every metre once and always the same way', () => {
  const source = garage();
  const other = source.getObjectByName('car')?.clone() as Group;
  other.name = 'car~1';
  source.add(other);
  const row = Array.from({ length: 24 }, (_, i) => at(i - 12, -20));
  const counts = (): number[] => {
    const props = new Props(source, { car: row }, new MaterialLibrary());
    props.update(eye(), box);
    const shadows = (props.root.children as InstancedMesh[]).filter((_, i) => i % 3 === 2);
    return shadows.map((m) => m.count);
  };
  const [a, b] = counts();
  expect(a + b).toBe(24);
  expect(Math.min(a, b)).toBeGreaterThan(5);
  expect(counts()).toEqual([a, b]);
});

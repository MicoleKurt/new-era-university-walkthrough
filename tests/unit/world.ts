import { BoxGeometry, BufferGeometry, Matrix4, Vector3 } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { Mover } from '../../src/actors/mover';
import { CollisionWorld } from '../../src/world/collision';

type Box = { size: [number, number, number]; at: [number, number, number]; tilt?: number };

/** A 40 m square floor with its top at y = 0, plus the given boxes. */
export function worldWith(...boxes: Box[]): CollisionWorld {
  const all: Box[] = [{ size: [40, 1, 40], at: [0, -0.5, 0] }, ...boxes];
  const parts = all.map(({ size, at, tilt = 0 }) =>
    new BoxGeometry(...size).applyMatrix4(new Matrix4().makeRotationX(tilt).setPosition(...at)).toNonIndexed(),
  );
  const merged = mergeGeometries(parts) as BufferGeometry;
  return new CollisionWorld(new BufferGeometry().setAttribute('position', merged.getAttribute('position')));
}

export function moverIn(world: CollisionWorld, x = 0, y = 0, z = 0): Mover {
  return new Mover(world, new Vector3(x, y, z));
}

export function walk(mover: Mover, seconds: number, x: number, z: number, run = false): void {
  for (let t = 0; t < seconds; t += 1 / 60) mover.update(1 / 60, x, z, run);
}

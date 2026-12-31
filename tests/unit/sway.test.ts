import { PerspectiveCamera, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { FollowCamera, swayAt } from '../../src/camera/follow';
import type { CollisionWorld } from '../../src/world/collision';

const open = { distance: (_from: Vector3, _way: Vector3, reach: number) => reach } as unknown as CollisionWorld;

function walk(seconds: number, speed: number, trail = true): { turned: number; place: Vector3; follow: FollowCamera; camera: PerspectiveCamera } {
  const camera = new PerspectiveCamera();
  const follow = new FollowCamera(camera, open);
  const feet = new Vector3();
  let turned = 0;
  const still = new PerspectiveCamera();
  for (let t = 0; t < seconds; t += 1 / 60) {
    if (trail) follow.trail(1 / 60, 0, speed);
    follow.update(1 / 60, feet, 0);
    still.position.copy(camera.position);
    still.lookAt(new Vector3(0, 1.48, 0));
    turned = Math.max(turned, still.quaternion.angleTo(camera.quaternion));
  }
  return { turned, place: camera.position.clone(), follow, camera };
}

const HALF_DEGREE = (Math.PI / 180) * 0.5;

describe('the sway of the hand', () => {
  it('stays below half a degree, even while running', () => {
    for (let s = 0; s < 200; s += 0.05) expect(Math.hypot(...swayAt(s, s * 1.9, 1.24, 1.4))).toBeLessThan(HALF_DEGREE);
    const { turned } = walk(6, 1.4);
    expect(turned).toBeGreaterThan(0.001);
    expect(turned).toBeLessThan(HALF_DEGREE);
  });

  it('is calmer standing than walking, but never gone', () => {
    const { turned } = walk(8, 0);
    expect(turned).toBeGreaterThan(0.0004);
    expect(turned).toBeLessThan(walk(8, 1.4).turned * 0.6);
  });

  it('moves the place by no more than a centimetre or two', () => {
    expect(walk(4, 1.4).place.distanceTo(walk(4, 1.4, false).place)).toBeLessThan(0.02);
  });

  it('does not exist for people who ask for less motion', () => {
    expect(walk(4, 1.4, false).turned).toBeLessThan(1e-6);
  });
});

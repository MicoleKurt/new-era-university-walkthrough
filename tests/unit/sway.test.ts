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

describe('the sway of the hand', () => {
  it('stays below half a degree, even while running', () => {
    for (let s = 0; s < 200; s += 0.05) expect(Math.hypot(...swayAt(s, 1.5))).toBeLessThan((Math.PI / 180) * 0.5);
    const { turned } = walk(6, 1.4);
    expect(turned).toBeGreaterThan(0.0005);
    expect(turned).toBeLessThan((Math.PI / 180) * 0.33);
  });

  it('moves the direction only, and ends when the walk ends', () => {
    expect(walk(4, 1.4).place.distanceTo(walk(4, 0).place)).toBeLessThan(1e-9);
    expect(walk(4, 0).turned).toBeLessThan(1e-6);
  });

  it('does not exist for people who ask for less motion', () => {
    expect(walk(4, 1.4, false).turned).toBeLessThan(1e-6);
  });
});

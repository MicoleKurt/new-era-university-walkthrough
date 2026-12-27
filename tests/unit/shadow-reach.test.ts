import { Color, PerspectiveCamera, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { glow } from '../../src/render/layers';
import { ShadowReach } from '../../src/world/shadow-reach';

/** The axes of the shadow map for a sun in this direction, as environment.ts makes them. */
const axes = (sun: Vector3): [Vector3, Vector3] => {
  const right = new Vector3().crossVectors(sun, new Vector3(0, 1, 0)).normalize();
  return [right, new Vector3().crossVectors(right, sun)];
};

describe('ShadowReach', () => {
  const camera = new PerspectiveCamera(50, 1.5, 0.1, 1000);
  camera.position.set(0, 1.6, 0);
  camera.lookAt(0, 1.6, -10);

  it('keeps every thing whose shadow falls into the view', () => {
    // The sun stands low behind the visitor, so what is far behind throws its shadow into the picture.
    const sun = new Vector3(0.3, 0.25, 1).normalize();
    const reach = new ShadowReach();
    reach.follow(camera, ...axes(sun));
    const seen = new Vector3(1, 0, -12);
    expect(reach.sees(...seen.toArray(), 0.1)).toBe(true);
    for (let t = 0; t < 150; t += 5) {
      const caster = seen.clone().addScaledVector(sun, t);
      expect(reach.touches(...caster.toArray(), 0.1)).toBe(true);
    }
  });
  it('leaves out what stands behind the visitor while the sun is in front', () => {
    const reach = new ShadowReach();
    reach.follow(camera, ...axes(new Vector3(0, 0.6, -1).normalize()));
    expect(reach.touches(0, 1, 20, 1)).toBe(false);
    expect(reach.touches(0, 1, -20, 1)).toBe(true);
  });
});

describe('shafts of light', () => {
  const camera = new PerspectiveCamera(50, 1.5, 0.1, 1000);
  camera.lookAt(0, 0, -1);
  camera.updateMatrixWorld();
  const sun = { color: new Color(3, 3, 3), intensity: 1 };
  it('are worth drawing towards the sun, and not away from it', () => {
    expect(glow(camera, new Vector3(0, 0.3, -1).normalize(), sun, 0.0009)).toBeGreaterThan(0.05);
    expect(glow(camera, new Vector3(0, 0.3, 1).normalize(), sun, 0.0002)).toBeLessThan(0.0012);
  });
});

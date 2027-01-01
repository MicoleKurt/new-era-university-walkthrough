import { type Camera, Frustum, Matrix4, MeshDepthMaterial, type Plane, Vector3 } from 'three';

/** Things on this layer are drawn into the shadow map only. */
export const SHADOW_ONLY = 1;
/** Nothing looks at these layers. Things wait there until the graphics card has them, those for the shadow map on the second. */
export const WAITING = 2;
export const WAITING_SHADOW = 3;

const depths = new Map<string, MeshDepthMaterial>();
/**
 * What closed surfaces draw into the shadow map. three.js has one material for everything, and looks for its shader anew whenever a batch follows
 * something that is not one, many times in every frame. With one for each kind of thing it knows.
 */
export function depthFor(kind: 'copies' | 'parts'): MeshDepthMaterial {
  const known = depths.get(kind) ?? new MeshDepthMaterial({ name: `depth-${kind}` });
  depths.set(kind, known);
  return known;
}

/**
 * Tells whether the shadow of a thing can fall into the picture. The space from which it can is the view itself, drawn out towards the
 * sun without end. The sides of the view that look towards the sun bound that space as well; the others do not count.
 */
export class ShadowReach {
  private readonly frustum = new Frustum();
  private readonly matrix = new Matrix4();
  private readonly toSun = new Vector3();
  private sides: Plane[] = [];

  /** `right` and `up`: the axes of the shadow map, seen from the sun. */
  follow(camera: Camera, right: Vector3, up: Vector3): void {
    camera.updateMatrixWorld();
    this.frustum.setFromProjectionMatrix(this.matrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    this.toSun.crossVectors(up, right);
    this.sides = this.frustum.planes.filter((side) => side.normal.dot(this.toSun) >= 0);
  }

  /** For a ball around the thing. Unsure cases count as yes. */
  touches(x: number, y: number, z: number, radius: number): boolean {
    for (const { normal, constant } of this.sides) if (normal.x * x + normal.y * y + normal.z * z + constant < -radius) return false;
    return true;
  }

  /** The same for the view itself. */
  sees(x: number, y: number, z: number, radius: number): boolean {
    for (const { normal, constant } of this.frustum.planes) if (normal.x * x + normal.y * y + normal.z * z + constant < -radius) return false;
    return true;
  }
}

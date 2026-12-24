import {
  Box3,
  BufferAttribute,
  BufferGeometry,
  DoubleSide,
  Line3,
  type Mesh,
  type Object3D,
  Ray,
  Vector3,
} from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { isMesh, matchesName } from './scene-utils';

export interface GroundHit {
  y: number;
  normalY: number;
}

const DOWN = new Vector3(0, -1, 0);

/** Static collision world: one BVH in world space, built from the COL_* meshes. */
export class CollisionWorld {
  readonly bounds = new Box3();
  private readonly bvh: MeshBVH;
  private readonly ray = new Ray();
  private readonly segment = new Line3();
  private readonly box = new Box3();
  private readonly triPoint = new Vector3();
  private readonly capPoint = new Vector3();
  private readonly push = new Vector3();

  constructor(geometry: BufferGeometry) {
    this.bvh = new MeshBVH(geometry);
    this.bvh.getBoundingBox(this.bounds);
  }

  /** Takes every COL_* mesh out of the scenes, bakes them into one collider and frees them. */
  static extractFrom(roots: Object3D[]): CollisionWorld {
    const meshes: Mesh[] = [];
    for (const root of roots) {
      root.updateMatrixWorld(true);
      root.traverse((o) => {
        if (isMesh(o) && matchesName(o, /^COL_/)) meshes.push(o);
      });
    }
    if (meshes.length === 0) throw new Error('The campus has no COL_* meshes, so there is no ground to walk on.');
    const world = new CollisionWorld(mergeWorldPositions(meshes));
    for (const mesh of meshes) {
      mesh.removeFromParent();
      mesh.geometry.dispose();
    }
    return world;
  }

  /** Highest surface at (x, z) between `fromY` and `fromY - maxDrop`. */
  ground(x: number, fromY: number, z: number, maxDrop = Infinity): GroundHit | null {
    this.ray.origin.set(x, fromY, z);
    this.ray.direction.copy(DOWN);
    const hit = this.bvh.raycastFirst(this.ray, DoubleSide, 0, maxDrop);
    if (!hit) return null;
    return { y: hit.point.y, normalY: Math.abs(hit.face?.normal.y ?? 1) };
  }

  /** Distance to the first surface along `direction` (unit length), or `max` when nothing is hit. */
  distance(origin: Vector3, direction: Vector3, max: number): number {
    this.ray.origin.copy(origin);
    this.ray.direction.copy(direction);
    return this.bvh.raycastFirst(this.ray, DoubleSide, 0, max)?.distance ?? max;
  }

  /**
   * Slides an upright capsule out of the walls. Only x and z of `feet` change: the ground check
   * owns the height. `bottom` and `top` are the capsule's ends above the feet.
   */
  resolveWalls(feet: Vector3, radius: number, bottom: number, top: number): boolean {
    const { segment, box, triPoint, capPoint, push } = this;
    let touched = false;
    for (let pass = 0; pass < 4; pass++) {
      segment.start.set(feet.x, feet.y + bottom + radius, feet.z);
      segment.end.set(feet.x, feet.y + top - radius, feet.z);
      box.makeEmpty().expandByPoint(segment.start).expandByPoint(segment.end).expandByScalar(radius);
      let moved = false;
      this.bvh.shapecast({
        intersectsBounds: (b) => b.intersectsBox(box),
        intersectsTriangle: (tri) => {
          const distance = tri.closestPointToSegment(segment, triPoint, capPoint);
          if (distance >= radius - 1e-5) return false;
          push.subVectors(capPoint, triPoint).setY(0);
          if (push.lengthSq() < 1e-8) {
            // The axis itself crosses the triangle, or the contact is straight above or below.
            tri.getNormal(push).setY(0);
            if (push.lengthSq() < 1e-4) return false;
          }
          push.normalize().multiplyScalar(radius - distance);
          segment.start.add(push);
          segment.end.add(push);
          box.translate(push);
          feet.add(push);
          moved = true;
          return false;
        },
      });
      if (!moved) break;
      touched = true;
    }
    return touched;
  }

  dispose(): void {
    this.bvh.geometry.dispose();
  }
}

function mergeWorldPositions(meshes: Mesh[]): BufferGeometry {
  let count = 0;
  for (const m of meshes) count += m.geometry.index?.count ?? m.geometry.getAttribute('position').count;
  const positions = new Float32Array(count * 3);
  const v = new Vector3();
  let o = 0;
  for (const mesh of meshes) {
    const position = mesh.geometry.getAttribute('position');
    const index = mesh.geometry.index;
    const n = index?.count ?? position.count;
    for (let i = 0; i < n; i++) {
      v.fromBufferAttribute(position, index ? index.getX(i) : i).applyMatrix4(mesh.matrixWorld);
      positions[o++] = v.x;
      positions[o++] = v.y;
      positions[o++] = v.z;
    }
  }
  return new BufferGeometry().setAttribute('position', new BufferAttribute(positions, 3));
}

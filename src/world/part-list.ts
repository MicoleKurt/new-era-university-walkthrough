import type { BatchedMesh, Camera, DataTexture, OrthographicCamera, Sphere } from 'three';
import { Frustum, Matrix4 } from 'three';
import type { ShadowReach } from './shadow-reach';

/** What three.js keeps about a batch, without a way in from outside. */
interface Inside {
  _geometryInfo: { start: number; count: number }[];
  _instanceInfo: { visible: boolean; active: boolean; geometryIndex: number }[];
  _multiDrawStarts: Int32Array;
  _multiDrawCounts: Int32Array;
  _multiDrawCount: number;
  _indirectTexture: DataTexture;
  _visibilityChanged: boolean;
  _updateDrawParameters: (camera: Camera) => void;
}

const view = new Matrix4();
const frustum = new Frustum();
const planes = new Float64Array(24);
/** Numbers of parts come after distances in quarter centimetres, so that plain numbers can be sorted, without a function for each pair. */
const ROOM = 2 ** 20;
let keys = new Float64Array(1024);

/** Six sides, four numbers each, from a camera whose matrices are up to date. */
function takePlanes(camera: Camera): void {
  frustum.setFromProjectionMatrix(view.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
  frustum.planes.forEach(({ normal, constant }, i) => {
    planes[i * 4] = normal.x;
    planes[i * 4 + 1] = normal.y;
    planes[i * 4 + 2] = normal.z;
    planes[i * 4 + 3] = constant;
  });
}

/**
 * Which parts of a batch are drawn, and in which order. three.js works that out as well, but for every part it fetches a matrix and turns a ball
 * with it, in each frame, and hands the list to the graphics card even when nothing has changed. The parts never move, so the balls are
 * turned once, here.
 */
export class PartList {
  private readonly inside: Inside;
  private readonly balls: Float64Array;
  private readonly starts: Int32Array;
  private readonly counts: Int32Array;
  /** The list was made before the frame, see look(). */
  private fresh = false;

  /** `order`: near parts first, or far ones, or as they come. `reach`: whose shadows can be seen. The batch has to stand where the world begins. */
  constructor(
    private readonly batch: BatchedMesh,
    balls: readonly Sphere[],
    private readonly order: 'near' | 'far' | 'any',
    private readonly reach: () => ShadowReach | null,
  ) {
    this.inside = batch as unknown as Inside;
    this.balls = Float64Array.from(balls.flatMap(({ center: { x, y, z }, radius }) => [x, y, z, radius]));
    const size = batch.geometry.index?.array.BYTES_PER_ELEMENT ?? 1;
    const info = this.inside._instanceInfo.map(({ geometryIndex }) => this.inside._geometryInfo[geometryIndex]);
    this.starts = Int32Array.from(info, ({ start }) => start * size);
    this.counts = Int32Array.from(info, ({ count }) => count);
    this.inside._updateDrawParameters = (camera) => {
      if (this.fresh) this.fresh = false;
      else this.list(camera);
    };
  }

  /** Makes the list for the next frame, and leaves the batch out when nothing of it is in sight: then it costs nothing at all. */
  look(camera: Camera): void {
    this.fresh = false;
    this.list(camera);
    this.batch.visible = this.inside._multiDrawCount > 0;
    this.fresh = this.batch.visible;
  }

  private list(camera: Camera): void {
    takePlanes(camera);
    const { inside, balls } = this;
    const { _instanceInfo: info, _multiDrawStarts: starts, _multiDrawCounts: counts } = inside;
    const shadow = (camera as Partial<OrthographicCamera>).isOrthographicCamera === true;
    const reach = shadow ? this.reach() : null;
    const order = shadow ? 'any' : this.order;
    const ids = inside._indirectTexture.image.data as unknown as Uint32Array;
    // The third row of the camera's matrix: how far something lies in front of it.
    const e = camera.matrixWorldInverse.elements;
    const sign = order === 'far' ? 256 : -256;
    if (order !== 'any' && keys.length < info.length) keys = new Float64Array(info.length * 2);
    let n = 0;
    let changed = inside._indirectTexture.version === 0; // The graphics card has never seen it.
    parts: for (let i = 0; i < info.length; i++) {
      if (!info[i].visible || !info[i].active) continue;
      // One by one: this runs for thousands of parts in every frame, and lists on the way would be thrown away at once.
      const x = balls[i * 4];
      const y = balls[i * 4 + 1];
      const z = balls[i * 4 + 2];
      const r = balls[i * 4 + 3];
      for (let k = 0; k < 24; k += 4) if (planes[k] * x + planes[k + 1] * y + planes[k + 2] * z + planes[k + 3] < -r) continue parts;
      if (reach && !reach.touches(x, y, z, r)) continue;
      if (order !== 'any') keys[n++] = Math.round((e[2] * x + e[6] * y + e[10] * z + e[14]) * sign) * ROOM + i;
      else {
        if (ids[n] !== i) changed = true;
        ids[n++] = i;
      }
    }
    if (order !== 'any') {
      const sorted = keys.subarray(0, n).sort();
      for (let k = 0; k < n; k++) {
        const key = sorted[k];
        const i = key - Math.floor(key / ROOM) * ROOM;
        if (ids[k] !== i) changed = true;
        ids[k] = i;
      }
    }
    for (let k = 0; k < n; k++) {
      starts[k] = this.starts[ids[k]];
      counts[k] = this.counts[ids[k]];
    }
    if (changed) inside._indirectTexture.needsUpdate = true;
    inside._multiDrawCount = n;
    inside._visibilityChanged = false;
  }
}

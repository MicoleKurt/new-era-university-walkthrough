import { type BufferAttribute, type InterleavedBufferAttribute, type Mesh, type Object3D, type Texture, type WebGLRenderer } from 'three';
import { materialsOf } from '../world/scene-utils';

/** Bits for a point of a picture, by what three.js calls the format. The rest counts as 32. */
const PACKED: Record<number, number> = {
  33776: 4, 33777: 4, 33778: 8, 33779: 8, 35840: 4, 35842: 4, 36196: 4, 37492: 4, 37496: 8, 37488: 4, 37490: 8, 37808: 8, 36492: 8, 36494: 8, 36283: 4, 36285: 8,
};
const FULL: Record<number, number> = { 1028: 8, 1030: 16 };
const HALF_FLOAT = 1016;
const FLOAT = 1015;

/** Bytes of a picture with its smaller sizes. */
export function pictureSize(t: Pick<Texture, 'format' | 'type' | 'generateMipmaps' | 'image' | 'mipmaps'>): number {
  const { width = 0, height = 0, depth = 1 } = (t.image ?? {}) as { width?: number; height?: number; depth?: number };
  const packed = PACKED[t.format as number];
  const bits = packed ?? (FULL[t.format as number] ?? 32) * (t.type === HALF_FLOAT ? 2 : t.type === FLOAT ? 4 : 1);
  return ((width * height * depth * bits) / 8) * (t.generateMipmaps || t.mipmaps.length > 1 ? 4 / 3 : 1);
}

/** About what the scene takes of the graphics memory: its pictures and its shapes. */
export function sceneBytes(scene: Object3D): { pictures: number; shapes: number } {
  const seen = new Set<unknown>();
  let [pictures, shapes] = [0, 0];
  const take = (attribute: BufferAttribute | InterleavedBufferAttribute | null): void => {
    if (!attribute) return;
    const own = 'data' in attribute ? attribute.data : attribute;
    if (seen.has(own)) return;
    seen.add(own);
    // Phones have given the numbers away, but how many there were is still known.
    shapes += own.count * ('stride' in own ? own.stride : own.itemSize) * own.array.BYTES_PER_ELEMENT;
  };
  scene.traverse((o) => {
    const { geometry, isMesh } = o as Partial<Mesh>;
    if (!isMesh || !geometry) return;
    [geometry.index, ...Object.values(geometry.attributes)].forEach(take);
    for (const m of materialsOf(o as Mesh)) {
      if (seen.has(m)) continue;
      seen.add(m);
      for (const value of Object.values(m)) {
        const t = value as Partial<Texture> | null;
        if (t?.isTexture !== true || seen.has(t.source)) continue;
        seen.add(t.source);
        pictures += pictureSize(t as Texture);
      }
    }
  });
  return { pictures, shapes };
}

/** What is known from the last `span` seconds of frames. */
export class Pace {
  private readonly frames: { at: number; took: number; work: number }[] = [];

  constructor(private readonly span = 3000) {}

  /** `at`: when the frame began, `took`: how long after the one before, `work`: how long the page worked on it. */
  add(at: number, took: number, work: number): void {
    this.frames.push({ at, took, work });
    while (this.frames.length > 1 && at - this.frames[0].at > this.span) this.frames.shift();
  }

  get read(): { fps: number; median: number; slowest: number; work: number } {
    const n = this.frames.length;
    if (n === 0) return { fps: 0, median: 0, slowest: 0, work: 0 };
    const took = this.frames.map((f) => f.took).sort((a, b) => a - b);
    const work = this.frames.map((f) => f.work).sort((a, b) => a - b);
    return { fps: (1000 * n) / took.reduce((a, b) => a + b, 0), median: took[n >> 1], slowest: took[n - 1], work: work[n >> 1] };
  }
}

/** How long the graphics card is behind the page, in milliseconds: from giving it a frame to hearing that it is done. */
export class Behind {
  private sync: WebGLSync | null = null;
  private since = 0;
  ms = 0;

  constructor(private readonly renderer: WebGLRenderer) {}

  /** Call this after every frame. */
  look(now: number): void {
    const gl = this.renderer.getContext() as WebGL2RenderingContext;
    if (this.sync) {
      const state = gl.clientWaitSync(this.sync, 0, 0);
      if (state === gl.TIMEOUT_EXPIRED) return;
      gl.deleteSync(this.sync);
      this.sync = null;
      this.ms += (now - this.since - this.ms) * 0.2;
    }
    this.sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    this.since = now;
  }
}

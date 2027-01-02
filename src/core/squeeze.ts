import { type CompressedTexture, type CompressedTextureMipmap, RGBA_ASTC_4x4_Format, RGBA_BPTC_Format, RGBAFormat, SRGBColorSpace, type Texture, UnsignedByteType, type WebGLRenderer } from 'three';
import type { Form, Level } from './blocks';
import { freePicture, smallMemory } from './memory';

/** Smaller ones are not worth the work. */
const LEAST = 128 * 128;

interface Shared {
  texture: Texture;
  /** All that show the same picture. */
  all: Texture[];
}

/**
 * Brings pictures that lie in graphics memory point by point into the packed form that its chip reads, a quarter of the size. They are read back
 * from the graphics card, so nothing is lost on the way, and helpers beside the page pack them.
 */
export class Squeezer {
  private readonly form: Form | null;
  private readonly workers: Worker[] = [];
  private readonly open = new Map<number, (levels: Level[] | null) => void>();
  private count = 0;
  private busy = 0;

  constructor(private readonly renderer: WebGLRenderer) {
    const { extensions } = renderer;
    this.form = extensions.has('WEBGL_compressed_texture_astc') ? 'astc' : extensions.has('EXT_texture_compression_bptc') ? 'bc7' : null;
  }

  /** They hold memory, so they are there only while there is work. */
  private hire(): void {
    if (!this.form || typeof Worker === 'undefined') return;
    for (let i = this.workers.length; i < (smallMemory() || (navigator.hardwareConcurrency ?? 2) < 6 ? 1 : 2); i++) {
      const worker = start();
      if (!worker) break;
      worker.onmessage = ({ data }: MessageEvent<{ id: number; levels: Level[] }>) => this.answer(data.id, data.levels);
      worker.onerror = () => [...this.open.keys()].forEach((id) => this.answer(id, null));
      this.workers.push(worker);
    }
  }

  /** `pause` lets the page draw between two pictures. What cannot be packed stays as it is. */
  async squeeze(textures: Iterable<Texture>, pause: () => Promise<unknown>): Promise<void> {
    const shared = new Map<Texture['source'], Shared>();
    for (const t of textures) {
      const known = shared.get(t.source);
      if (known) known.all.push(t);
      else shared.set(t.source, { texture: t, all: [t] });
    }
    const list = [...shared.values()].filter((one) => one.all.every(plain));
    if (list.length === 0) return;
    this.hire();
    this.busy++;
    try {
      // Each helper has one picture in its hands.
      await Promise.all(this.workers.map(async () => {
        for (let one = list.shift(); one; one = list.shift()) await this.one(one, pause);
      }));
    } finally {
      if (--this.busy === 0) this.workers.splice(0).forEach((worker) => worker.terminate());
    }
  }

  private async one({ texture, all }: Shared, pause: () => Promise<unknown>): Promise<void> {
    const { width, height } = texture.image as { width: number; height: number };
    if (width * height < LEAST) return;
    await pause();
    // Somebody else may have packed it in the meantime, or its copy went and the graphics card has none: a mere size cannot be uploaded.
    const { __version: known } = this.renderer.properties.get(texture) as { __version?: number };
    const empty = Object.getPrototypeOf(texture.image as object) === Object.prototype && !(texture.image as { data?: unknown }).data;
    if (!all.every(plain) || (empty && known !== texture.version)) return;
    this.renderer.initTexture(texture);
    const pixels = await this.read(texture, width, height);
    const levels = pixels && (await this.pack(pixels, width, height, texture.colorSpace === SRGBColorSpace));
    if (!levels) return;
    await pause();
    // The graphics card fixes the kind of a texture for good, so all of them let go of the old one first.
    for (const t of all) t.dispose();
    texture.source.data = { width, height };
    for (const t of all) {
      Object.assign(t, { isCompressedTexture: true, format: this.form === 'astc' ? RGBA_ASTC_4x4_Format : RGBA_BPTC_Format, generateMipmaps: false, flipY: false });
      (t as CompressedTexture).mipmaps = levels as unknown as CompressedTextureMipmap[];
      t.needsUpdate = true;
      freePicture(t);
    }
    for (const t of all) this.renderer.initTexture(t);
  }

  /** Waits until the graphics card has the points ready, instead of holding up the page. */
  private async read(texture: Texture, width: number, height: number): Promise<Uint8Array | null> {
    const gl = this.renderer.getContext() as WebGL2RenderingContext;
    const { __webglTexture: from } = this.renderer.properties.get(texture) as { __webglTexture?: WebGLTexture };
    if (!from) return null;
    const frame = gl.createFramebuffer();
    const buffer = gl.createBuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, frame);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, from, 0);
    const fine = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
    if (fine) {
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, buffer);
      gl.bufferData(gl.PIXEL_PACK_BUFFER, width * height * 4, gl.STREAM_READ);
      gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, 0);
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(frame);
    // three.js remembers what it bound last.
    this.renderer.state.bindFramebuffer(gl.FRAMEBUFFER, null);
    this.renderer.resetState();
    if (!fine) {
      gl.deleteBuffer(buffer);
      return null;
    }
    const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    gl.flush();
    if (sync) {
      for (let tries = 0; tries < 200; tries++) {
        const state = gl.clientWaitSync(sync, 0, 0);
        if (state !== gl.TIMEOUT_EXPIRED) break;
        await new Promise((resolve) => setTimeout(resolve, 5));
      }
      gl.deleteSync(sync);
    }
    if (gl.isContextLost()) return null;
    const pixels = new Uint8Array(width * height * 4);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, buffer);
    gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, pixels);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    gl.deleteBuffer(buffer);
    return pixels;
  }

  private pack(pixels: Uint8Array, width: number, height: number, light: boolean): Promise<Level[] | null> {
    const id = this.count++;
    return new Promise((resolve) => {
      this.open.set(id, resolve);
      this.workers[id % this.workers.length].postMessage({ id, pixels, width, height, light, form: this.form }, [pixels.buffer as ArrayBuffer]);
    });
  }

  private answer(id: number, levels: Level[] | null): void {
    this.open.get(id)?.(levels);
    this.open.delete(id);
  }
}

const plain = (t: Texture): boolean =>
  !(t as { isCompressedTexture?: boolean }).isCompressedTexture && !(t as { isDataTexture?: boolean }).isDataTexture && !t.isRenderTargetTexture && t.format === RGBAFormat && t.type === UnsignedByteType && Boolean((t.image as { width?: number } | null)?.width);

function start(): Worker | null {
  try {
    return new Worker(new URL('./blocks-worker.ts', import.meta.url), { type: 'module' });
  } catch {
    return null;
  }
}

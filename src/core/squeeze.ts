import { type CompressedTexture, type CompressedTextureMipmap, RGBA_ASTC_4x4_Format, RGBAFormat, SRGBColorSpace, type Texture, UnsignedByteType, type WebGLRenderer } from 'three';
import type { Level } from './astc';
import { freePicture } from './memory';

/** Smaller ones are not worth the work. */
const LEAST = 128 * 128;

interface Shared {
  texture: Texture;
  /** All that show the same picture. */
  all: Texture[];
}

/**
 * Brings pictures that lie in graphics memory point by point into the packed form that phones read, a quarter of the size. They are read back
 * from the graphics card, so nothing is lost on the way, and a helper beside the page packs them.
 */
export class Squeezer {
  private readonly worker: Worker | null;
  private readonly open = new Map<number, (levels: Level[] | null) => void>();
  private count = 0;

  constructor(private readonly renderer: WebGLRenderer) {
    this.worker = renderer.extensions.has('WEBGL_compressed_texture_astc') && typeof Worker !== 'undefined' ? start() : null;
    if (!this.worker) return;
    this.worker.onmessage = ({ data }: MessageEvent<{ id: number; levels: Level[] }>) => this.answer(data.id, data.levels);
    this.worker.onerror = () => [...this.open.keys()].forEach((id) => this.answer(id, null));
  }

  /** `pause` lets the page draw between two pictures. What cannot be packed stays as it is. */
  async squeeze(textures: Iterable<Texture>, pause: () => Promise<unknown>): Promise<void> {
    if (!this.worker) return;
    const shared = new Map<Texture['source'], Shared>();
    for (const t of textures) {
      const known = shared.get(t.source);
      if (known) known.all.push(t);
      else shared.set(t.source, { texture: t, all: [t] });
    }
    for (const one of shared.values()) if (one.all.every(plain)) await this.one(one, pause);
  }

  dispose(): void {
    this.worker?.terminate();
    [...this.open.keys()].forEach((id) => this.answer(id, null));
  }

  private async one({ texture, all }: Shared, pause: () => Promise<unknown>): Promise<void> {
    const { width, height } = texture.image as { width: number; height: number };
    if (width * height < LEAST) return;
    await pause();
    this.renderer.initTexture(texture);
    const pixels = await this.read(texture, width, height);
    const levels = pixels && (await this.pack(pixels, width, height, texture.colorSpace === SRGBColorSpace));
    if (!levels) return;
    await pause();
    // The graphics card fixes the kind of a texture for good, so all of them let go of the old one first.
    for (const t of all) t.dispose();
    texture.source.data = { width, height };
    for (const t of all) {
      Object.assign(t, { isCompressedTexture: true, format: RGBA_ASTC_4x4_Format, generateMipmaps: false, flipY: false });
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
      this.worker?.postMessage({ id, pixels, width, height, light }, [pixels.buffer as ArrayBuffer]);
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
    return new Worker(new URL('./astc-worker.ts', import.meta.url), { type: 'module' });
  } catch {
    return null;
  }
}

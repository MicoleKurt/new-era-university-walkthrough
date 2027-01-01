import { type BatchedMesh, type BufferAttribute, DynamicDrawUsage, type InstancedMesh, type Material, type Mesh, type Object3D, type SkinnedMesh, Sphere, type Texture } from 'three';
import type { Kind } from './quality';

/*
 * three.js keeps a copy of every picture and shape in main memory, in case the graphics card loses its own. On a phone both come out of
 * the same small memory, and Safari closes a page that takes too much. Most laptops share their memory with the graphics chip as well, and
 * there the copies were more than a gigabyte. So they go as soon as the graphics card has them, and if it loses its own, which hardly ever
 * happens, the page loads again and the walk goes on at the same place (see app.ts).
 */
export const dropsCopies = (): boolean => typeof window !== 'undefined';

/** Phones and tablets. */
export const smallMemory = (): boolean => typeof window !== 'undefined' && window.matchMedia('(pointer: coarse)').matches;
/** Phones alone, whose screens are too small to show the finest pictures. */
export const smallScreen = (): boolean => smallMemory() && Math.min(window.screen.width, window.screen.height) < 600;

/** What kind of device this is, as far as its memory goes. */
export const kindOfDevice = (): Kind => (smallScreen() ? 'phone' : smallMemory() ? 'tablet' : 'computer');

/** Textures that still wait for their upload, by the picture they share. */
const waiting = new WeakMap<Texture['source'], Set<Texture>>();

/** Drops the copy of a picture once every texture that shows it has been uploaded. */
export function freePicture(texture: Texture): void {
  const others = waiting.get(texture.source) ?? new Set();
  others.add(texture);
  waiting.set(texture.source, others);
  texture.onUpdate = () => {
    texture.onUpdate = null;
    others.delete(texture);
    // Compressed pictures hold their own list of sizes, and textures with the same picture share what is in it.
    if (others.size > 0) return;
    for (const level of texture.mipmaps ?? []) (level as { data: unknown }).data = null;
    const image = texture.source.data as Partial<ImageBitmap> | null;
    if (typeof ImageBitmap === 'undefined' || !(image instanceof ImageBitmap)) return;
    texture.source.data = { width: image.width, height: image.height };
    image.close();
  };
}

const ball = new Sphere();
/** three.js does not tell how many shapes a batch holds. */
const shapesIn = (batch: BatchedMesh): number => (batch as unknown as { _geometryCount: number })._geometryCount;

function freeArray(attribute: BufferAttribute): void {
  if (attribute.usage === DynamicDrawUsage) return;
  attribute.onUpload(function (this: BufferAttribute) {
    // three.js still asks an empty list for its type.
    this.array = new (this.array.constructor as Float32ArrayConstructor)(0);
  });
}

export function picturesOf(root: Object3D): Set<Texture> {
  const found = new Set<Texture>();
  root.traverse((o) => {
    const { material } = o as Partial<Mesh>;
    for (const m of material ? (Array.isArray(material) ? material : [material]) : [])
      for (const value of Object.values(m as Material)) if ((value as Partial<Texture> | null)?.isTexture === true) found.add(value as Texture);
  });
  return found;
}

/** Drops the copies of all shapes and pictures below `root` as soon as they have been uploaded. For things that never change. */
export function freeCopies(root: Object3D): void {
  picturesOf(root).forEach((t) => {
    if ((t as { isCompressedTexture?: boolean }).isCompressedTexture || (typeof ImageBitmap !== 'undefined' && t.image instanceof ImageBitmap)) freePicture(t);
  });
  root.traverse((o) => {
    const { geometry, isMesh } = o as Partial<Mesh>;
    if (!isMesh || !geometry || (o as Partial<SkinnedMesh>).isSkinnedMesh) return;
    // Needed later, and they cannot be found without the points.
    if ((o as Partial<InstancedMesh>).isInstancedMesh) (o as InstancedMesh).computeBoundingSphere();
    if (!(o as Partial<BatchedMesh>).isBatchedMesh) {
      if (!geometry.boundingSphere) geometry.computeBoundingSphere();
      if (!geometry.boundingBox) geometry.computeBoundingBox();
    } else for (let i = 0; i < shapesIn(o as BatchedMesh); i++) (o as BatchedMesh).getBoundingSphereAt(i, ball);
    for (const a of [geometry.index, ...Object.values(geometry.attributes)]) if (a && !(a as { isInterleavedBufferAttribute?: boolean }).isInterleavedBufferAttribute) freeArray(a as BufferAttribute);
  });
}

/** Leaves out the largest size of compressed pictures that are at least `from` pixels wide. Before they are uploaded. */
export function dropLargest(root: Object3D, from: number): void {
  const done = new Set<Texture['source']>();
  for (const t of picturesOf(root)) {
    const { width, height } = (t.image ?? {}) as { width?: number; height?: number };
    if (!(t as { isCompressedTexture?: boolean }).isCompressedTexture || t.mipmaps.length < 2 || t.mipmaps[0].width < from) continue;
    t.mipmaps.shift();
    if (!done.has(t.source) && width && height) t.source.data = { width: width >> 1, height: height >> 1 };
    done.add(t.source);
  }
}

/** Halves pictures that are at least `from` pixels wide. */
export async function halvePictures(root: Object3D, from: number): Promise<void> {
  const sources = new Set<Texture['source']>();
  for (const t of picturesOf(root)) {
    if (typeof ImageBitmap === 'undefined' || !(t.image instanceof ImageBitmap) || t.image.width < from) continue;
    sources.add(t.source);
  }
  await Promise.all(
    [...sources].map(async (source) => {
      const full = source.data as ImageBitmap;
      try {
        source.data = await createImageBitmap(full, {
          premultiplyAlpha: 'none', colorSpaceConversion: 'none', resizeWidth: full.width >> 1, resizeHeight: full.height >> 1, resizeQuality: 'medium',
        });
        source.needsUpdate = true;
        full.close();
      } catch {
        // The full picture will do.
      }
    }),
  );
}

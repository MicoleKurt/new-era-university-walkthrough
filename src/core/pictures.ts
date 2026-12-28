import type { CompressedTexture, Object3D, Texture } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { freePicture, picturesOf, smallMemory } from './memory';

/*
 * Big pictures arrive at half their size first. Their largest size follows in files of its own, see scripts/pack/pictures.mjs. Here the two
 * become one again, and take the place of the first in the textures that show it.
 */

interface Top {
  /** Number of the picture in its model. */
  image: number;
  /** Where the part that both versions share begins in the half-size file. */
  from: number;
  head: Uint8Array;
  top: Uint8Array;
}

export function readTops(buffer: ArrayBuffer): Top[] {
  const length = new DataView(buffer).getUint32(0, true);
  const list = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, length))) as { image: number; from: number; head: number; top: number }[];
  let at = 4 + length;
  const take = (size: number): Uint8Array => new Uint8Array(buffer, (at += size) - size, size);
  return list.map(({ image, from, head, top }) => ({ image, from, head: take(head), top: take(top) }));
}

export function joinPicture(half: Uint8Array, { from, head, top }: Top): Uint8Array {
  const shared = half.subarray(from);
  const out = new Uint8Array(head.length + shared.length + top.length);
  out.set(head);
  out.set(shared, head.length);
  out.set(top, head.length + shared.length);
  return out;
}

interface GltfFile {
  json: { images?: { bufferView?: number }[]; textures?: { source?: number; extensions?: { KHR_texture_basisu?: { source: number } } }[]; bufferViews?: { byteOffset?: number; byteLength: number }[] };
  extensions: { KHR_binary_glTF?: { body: ArrayBuffer } };
  associations: Map<unknown, { textures?: number }>;
}

/** The pictures of one model whose largest size is still to come. */
export class HalfPictures {
  private readonly found = new Map<number, { half: Uint8Array; textures: Texture[] }>();

  /** Call this right after loading, while the model still knows its file. */
  constructor(gltf: GLTF) {
    const { json, extensions, associations } = gltf.parser as unknown as GltfFile;
    const bySource = new Map<Texture['source'], Texture[]>();
    for (const t of picturesOf(gltf.scene as Object3D)) bySource.set(t.source, [...(bySource.get(t.source) ?? []), t]);
    for (const textures of bySource.values()) {
      const number = textures.map((t) => associations.get(t)?.textures).find((n) => n !== undefined);
      const image = number === undefined ? undefined : json.textures?.[number].extensions?.KHR_texture_basisu?.source;
      const view = json.bufferViews?.[json.images?.[image ?? -1]?.bufferView ?? -1];
      if (image === undefined || !view || !extensions.KHR_binary_glTF) continue;
      const known = this.found.get(image);
      if (known) known.textures.push(...textures);
      // A copy, so that the rest of the file can go.
      else this.found.set(image, { half: new Uint8Array(extensions.KHR_binary_glTF.body, view.byteOffset ?? 0, view.byteLength).slice(), textures });
    }
  }

  /** Puts in the pictures of one file, one after the other. `pause` lets the page draw in between. */
  async sharpen(buffer: ArrayBuffer, loader: KTX2Loader, pause: () => Promise<unknown>): Promise<void> {
    for (const top of readTops(buffer)) {
      const entry = this.found.get(top.image);
      if (!entry) continue;
      this.found.delete(top.image);
      const { buffer: file } = joinPicture(entry.half, top);
      const full = await new Promise<CompressedTexture>((resolve, reject) => loader.parse(file as ArrayBuffer, (t) => resolve(t as CompressedTexture), reject));
      await pause();
      if (full.mipmaps[0] && full.format === (entry.textures[0] as CompressedTexture).format) replacePicture(entry.textures, { width: full.image.width, height: full.image.height }, full.mipmaps);
    }
  }
}

/** Gives textures that share a picture another one of a different size. */
export function replacePicture(textures: Texture[], image: unknown, mipmaps: CompressedTexture['mipmaps'] = []): void {
  // The graphics card fixes the size of a texture for good, so all of them let go of the old one first.
  for (const t of textures) t.dispose();
  for (const t of textures) {
    t.mipmaps = mipmaps;
    t.source.data = image;
    t.needsUpdate = true;
    if (smallMemory()) freePicture(t);
  }
}

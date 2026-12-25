import { ClampToEdgeWrapping, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, RedFormat, RepeatWrapping, Texture } from 'three';
import { AssetError } from './campus-data';

interface Options {
  /** Joins the left and right edges. */
  wrap?: boolean;
  /** Keeps only the red channel, which takes a quarter of the memory. */
  grey?: boolean;
  /** Halves the size this many times, for devices with little graphics memory. */
  halve?: number;
}

/** Decodes a downloaded picture into a texture whose values are used as they are, first row at v = 0. */
export async function imageTexture(buffer: ArrayBuffer, file: string, { wrap = false, grey = false, halve = 0 }: Options = {}): Promise<Texture> {
  let bitmap: ImageBitmap;
  try {
    const options: ImageBitmapOptions = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
    bitmap = await createImageBitmap(new Blob([buffer]), options);
    if (halve > 0 && bitmap.width > 1024) {
      const full = bitmap;
      bitmap = await createImageBitmap(full, { ...options, resizeWidth: full.width >> halve, resizeHeight: full.height >> halve, resizeQuality: 'medium' });
      full.close();
    }
  } catch {
    const name = file.split('/').pop() ?? file;
    throw new AssetError(name, `The file ${name} is not a picture this browser can read.`);
  }
  const t = new Texture(bitmap);
  t.flipY = false;
  t.colorSpace = NoColorSpace;
  t.wrapS = wrap ? RepeatWrapping : ClampToEdgeWrapping;
  t.wrapT = ClampToEdgeWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  if (grey) t.format = RedFormat;
  t.needsUpdate = true;
  return t;
}

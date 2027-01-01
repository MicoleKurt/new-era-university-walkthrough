import { createRequire } from 'node:module';

/** Pictures up to this width are small enough as they are. */
const LEAST = 1024;

async function findSharp() {
  try {
    return (await import('sharp')).default;
  } catch {
    // Without a copy in node_modules one can be pointed at, to try things out.
    return process.env.SHARP_FROM ? createRequire(process.env.SHARP_FROM)('sharp') : null;
  }
}

/**
 * Traced light maps at half their size, for the first moments and for phones, which would halve them anyway. Returns null for small maps,
 * and `false` when sharp is not installed: then the page fetches the full maps from the start.
 */
export async function halfMap(file) {
  const sharp = await findSharp();
  if (!sharp) return false;
  return halve(sharp, file, LEAST + 1);
}

/** What phones show of a big picture, which they would otherwise halve after the download: a sky at half its size, a light map at a quarter. */
export async function phoneMap(file, by) {
  const sharp = await findSharp();
  return sharp && halve(sharp, file, (LEAST * by) / 2 + 1, { quality: 92, alphaQuality: 88, by });
}

/** A fine picture of a face at half its size. */
export async function halfFace(file) {
  const sharp = await findSharp();
  return sharp && halve(sharp, file, LEAST, { quality: 88 });
}

/**
 * The same for the pictures inside a model that are at least `from` pixels wide, which phones would halve after the download. Returns null
 * when there are none, and `false` without sharp. The model stays as it is; the result is a new one.
 */
export async function halfPictures({ json, views }, from) {
  const sharp = await findSharp();
  if (!sharp) return false;
  const out = [...views];
  let any = false;
  for (const image of json.images ?? []) {
    if (image.mimeType !== 'image/webp' || image.bufferView === undefined) continue;
    const half = await halve(sharp, views[image.bufferView], from, { quality: 86, alphaQuality: 90 });
    if (!half) continue;
    out[image.bufferView] = half;
    any = true;
  }
  return any ? { json, views: out } : null;
}

async function halve(sharp, file, from, { quality = 84, alphaQuality = 72, by = 2 } = {}) {
  const { width, height, hasAlpha } = await sharp(file).metadata();
  if (width < from) return null;
  const size = { width: width / by, height: height / by };
  const shrink = (image) => image.resize(size.width, size.height, { kernel: 'linear' }).raw().toBuffer();
  // The fourth channel is the wear of a surface and not how clear it is, so it must not touch the others.
  const colour = await shrink(sharp(file).removeAlpha());
  let half = sharp(colour, { raw: { ...size, channels: colour.length / size.width / size.height } });
  if (hasAlpha) half = half.joinChannel(await shrink(sharp(file).extractChannel(3)), { raw: { ...size, channels: 1 } });
  return half.webp({ quality, alphaQuality, effort: 6, smartSubsample: true, exact: true }).toBuffer();
}

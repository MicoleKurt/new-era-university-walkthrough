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
  const { width, height, hasAlpha } = await sharp(file).metadata();
  if (width <= LEAST) return null;
  const size = { width: width >> 1, height: height >> 1 };
  const shrink = (image) => image.resize(size.width, size.height, { kernel: 'linear' }).raw().toBuffer();
  // The fourth channel is the wear of a surface and not how clear it is, so it must not touch the others.
  const colour = await shrink(sharp(file).removeAlpha());
  let half = sharp(colour, { raw: { ...size, channels: colour.length / size.width / size.height } });
  if (hasAlpha) half = half.joinChannel(await shrink(sharp(file).extractChannel(3)), { raw: { ...size, channels: 1 } });
  return half.webp({ quality: 84, alphaQuality: 72, effort: 6, smartSubsample: true, exact: true }).toBuffer();
}

/*
 * Packs pictures the way graphics chips read them, in blocks of 4 by 4 points with one byte for a point instead of four: ASTC for phones, BC7 for
 * computers. Pictures of people come as WebP, which is small on the way, but would lie in graphics memory point by point.
 *
 * Every block has the same plan: two colours, and for each point one of eight or sixteen steps between the two.
 */
export type Form = 'astc' | 'bc7';

/** 4 by 4 steps with three bits each. */
const MODE = 0x53;
/** Two colours without clearness, as they are. */
const COLOURS = 8;
/** The steps as shares of 64, as the graphics chip takes them. */
const SHARES = [0, 9, 18, 27, 37, 46, 55, 64];
/** The same for the sixteen steps of BC7. */
const FINE_SHARES = [0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64];

/** Two colours with clearness. Eight numbers leave room for 192 steps each: six bits and a digit that counts to three. */
const CLEAR = 12;

/** What the numbers with six bits and one such digit stand for, as the graphics chip works it out. */
const WORTH = Uint8Array.from({ length: 192 }, (_, code) => {
  const [bits, digit] = [code & 63, code >> 6];
  const turned = bits & 1 ? 511 : 0;
  const high = (bits >> 1) & 31;
  const t = (digit * 5 + ((high << 4) | (high >> 4))) ^ turned;
  return (turned & 128) | (t >> 2);
});
/** The number that comes closest to each of 256 steps. */
const CLOSEST = Uint8Array.from({ length: 256 }, (_, v) => WORTH.reduce((best, w, code) => (Math.abs(w - v) < Math.abs(WORTH[best] - v) ? code : best), 0));

/** Five digits that count to three, from one byte. */
function digitsOf(t: number): number[] {
  let [c, d3, d4] = [t & 31, 2, 2];
  if (((t >> 2) & 7) === 7) c = ((t >> 5) << 2) | (t & 3);
  else if (((t >> 5) & 3) === 3) d3 = t >> 7;
  else [d3, d4] = [(t >> 5) & 3, t >> 7];
  const b = (n: number): number => (c >> n) & 1;
  if ((c & 3) === 3) return [(b(3) << 1) | (b(2) & ~b(3)), b(4), 2, d3, d4];
  if (((c >> 2) & 3) === 3) return [c & 3, 2, 2, d3, d4];
  return [(b(1) << 1) | (b(0) & ~b(1)), (c >> 2) & 3, b(4), d3, d4];
}
/** The smallest byte for five such digits, the first counting least. */
const DIGITS = new Uint8Array(243);
for (let t = 255; t >= 0; t--) DIGITS[digitsOf(t).reduce((sum, d, i) => sum + d * 3 ** i, 0)] = t;

/** The block that is being worked on: its points, a part of the colour at a time. */
const points = new Float32Array(64);
const middle = new Float32Array(4);
const spread = new Float32Array(16);
const axis = new Float32Array(4);
const next = new Float32Array(4);
/** The two colours, one behind the other, as they should be, and as the block can hold them. */
const ends = new Float32Array(8);
const whole = new Uint8Array(8);
const step = new Uint8Array(16);

const byte = (v: number): number => (v <= 0 ? 0 : v >= 255 ? 255 : (v + 0.5) | 0);

/** `pixels`: red, green, blue and clearness for each point. Sizes that are no multiple of 4 repeat their last row and column. `clear`: keeps the clearness. */
export function packBlocks(pixels: Uint8Array | Uint8ClampedArray, width: number, height: number, clear = false, form: Form = 'astc'): Uint8Array {
  const [across, down] = [Math.ceil(width / 4), Math.ceil(height / 4)];
  const out = new Uint8Array(across * down * 16);
  const parts = clear ? 4 : 3;
  const shares = form === 'astc' ? SHARES : FINE_SHARES;
  for (let by = 0, at = 0; by < down; by++) {
    for (let bx = 0; bx < across; bx++, at += 16) {
      for (let k = 0; k < 16; k++) {
        const i = (Math.min(height - 1, by * 4 + (k >> 2)) * width + Math.min(width - 1, bx * 4 + (k & 3))) * 4;
        for (let c = 0; c < parts; c++) points[c * 16 + k] = pixels[i + c];
      }
      findEnds(parts);
      refine(parts, shares);
      if (form === 'astc') write(out, at, parts);
      else writeBc7(out, at, parts);
    }
  }
  return out;
}

/** The ends of the line through the colours of the block along which they differ most. */
function findEnds(parts: number): void {
  for (let c = 0; c < parts; c++) {
    let sum = 0;
    for (let k = 0; k < 16; k++) sum += points[c * 16 + k];
    middle[c] = sum / 16;
  }
  let widest = 0;
  for (let a = 0; a < parts; a++) {
    for (let b = a; b < parts; b++) {
      let sum = 0;
      for (let k = 0; k < 16; k++) sum += (points[a * 16 + k] - middle[a]) * (points[b * 16 + k] - middle[b]);
      spread[a * 4 + b] = spread[b * 4 + a] = sum;
    }
    if (spread[a * 5] > spread[widest * 5]) widest = a;
  }
  for (let c = 0; c < parts; c++) axis[c] = spread[widest * 4 + c];
  for (let i = 0; i < 4; i++) {
    let size = 0;
    for (let a = 0; a < parts; a++) {
      let sum = 0;
      for (let b = 0; b < parts; b++) sum += spread[a * 4 + b] * axis[b];
      next[a] = sum;
      size = Math.max(size, Math.abs(sum));
    }
    if (size < 1e-6) break;
    for (let c = 0; c < parts; c++) axis[c] = next[c] / size;
  }
  let length = 0;
  for (let c = 0; c < parts; c++) length += axis[c] * axis[c];
  length = Math.sqrt(length) || 1;
  let [low, high] = [Infinity, -Infinity];
  for (let c = 0; c < parts; c++) axis[c] /= length;
  for (let k = 0; k < 16; k++) {
    let t = 0;
    for (let c = 0; c < parts; c++) t += (points[c * 16 + k] - middle[c]) * axis[c];
    if (t < low) low = t;
    if (t > high) high = t;
  }
  for (let c = 0; c < parts; c++) {
    ends[c] = middle[c] + low * axis[c];
    ends[c + 4] = middle[c] + high * axis[c];
  }
}

/** Finds the step of each point between two colours. */
function takeSteps(from: Float32Array | Uint8Array, parts: number, last: number): void {
  let square = 0;
  for (let c = 0; c < parts; c++) square += (from[c + 4] - from[c]) ** 2;
  const scale = square > 0 ? last / square : 0;
  for (let k = 0; k < 16; k++) {
    let t = 0;
    for (let c = 0; c < parts; c++) t += (points[c * 16 + k] - from[c]) * (from[c + 4] - from[c]);
    t *= scale;
    step[k] = t <= 0 ? 0 : t >= last ? last : t + 0.5;
  }
}

/** Moves both colours to where the points, each on its step, come out best. */
function refine(parts: number, shares: readonly number[]): void {
  takeSteps(ends, parts, shares.length - 1);
  let [aa, ab, bb] = [0, 0, 0];
  for (let k = 0; k < 16; k++) {
    const b = shares[step[k]] / 64;
    aa += (1 - b) * (1 - b);
    ab += (1 - b) * b;
    bb += b * b;
  }
  const size = aa * bb - ab * ab;
  if (size < 1e-3) return;
  for (let c = 0; c < parts; c++) {
    let [first, last] = [0, 0];
    for (let k = 0; k < 16; k++) {
      const b = shares[step[k]] / 64;
      first += (1 - b) * points[c * 16 + k];
      last += b * points[c * 16 + k];
    }
    ends[c] = (first * bb - last * ab) / size;
    ends[c + 4] = (last * aa - first * ab) / size;
  }
}

/** Number by number into a block, the lowest bit first. */
let cursor = 0;
function put(out: Uint8Array, at: number, value: number, size: number): void {
  for (let i = 0; i < size; i++, cursor++) if ((value >> i) & 1) out[at + (cursor >> 3)] |= 1 << (cursor & 7);
}

function write(out: Uint8Array, at: number, parts: number): void {
  const fine = parts === 3;
  for (let c = 0; c < 8; c++) whole[c] = fine ? byte(ends[c]) : WORTH[CLOSEST[byte(ends[c])]];
  // The second colour has to be the lighter one: that is how the chip knows that they are in this order.
  if (whole[4] + whole[5] + whole[6] < whole[0] + whole[1] + whole[2]) for (let c = 0; c < parts; c++) [whole[c], whole[c + 4]] = [whole[c + 4], whole[c]];
  takeSteps(whole, parts, 7);
  cursor = 0;
  put(out, at, MODE, 13);
  put(out, at, fine ? COLOURS : CLEAR, 4);
  // Each part of the first colour is followed by the same of the second.
  if (fine) for (let i = 0; i < 6; i++) put(out, at, whole[(i >> 1) + (i & 1) * 4], 8);
  else {
    for (let from = 0; from < 8; from += 5) {
      let sum = 0;
      for (let i = 4; i >= 0; i--) sum = sum * 3 + (from + i < 8 ? CLOSEST[whole[((from + i) >> 1) + ((from + i) & 1) * 4]] >> 6 : 0);
      const digits = DIGITS[sum];
      for (let i = 0; i < 5 && from + i < 8; i++) {
        put(out, at, CLOSEST[whole[((from + i) >> 1) + ((from + i) & 1) * 4]] & 63, 6);
        put(out, at, digits >> PLACE[i], PLACE[i + 1] - PLACE[i]);
      }
    }
  }
  // The steps run from the last bit to the front.
  for (let k = 0; k < 16; k++) {
    for (let b = 0; b < 3; b++) {
      if (!((step[k] >> b) & 1)) continue;
      const place = 127 - k * 3 - b;
      out[at + (place >> 3)] |= 1 << (place & 7);
    }
  }
}
/** The seventh of the eight kinds of block that BC7 knows: colours with seven bits for each part, and a last bit that all parts of one share. */
function writeBc7(out: Uint8Array, at: number, parts: number): void {
  const shared = [0, 0];
  for (let e = 0; e < 2; e++) {
    // The shared bit that fits better. Where nothing is clear it has to be one, or the picture would not be quite solid.
    let best = Infinity;
    for (let bit = parts === 3 ? 1 : 0; bit < 2; bit++) {
      let off = 0;
      for (let c = 0; c < parts; c++) {
        const v = Math.min(127, Math.max(0, Math.round((ends[e * 4 + c] - bit) / 2)));
        off += (v * 2 + bit - ends[e * 4 + c]) ** 2;
      }
      if (off < best) [best, shared[e]] = [off, bit];
    }
    for (let c = 0; c < 4; c++) whole[e * 4 + c] = c < parts ? Math.min(127, Math.max(0, Math.round((ends[e * 4 + c] - shared[e]) / 2))) * 2 + shared[e] : 255;
  }
  takeSteps(whole, parts, 15);
  // The first point is always in the nearer half, which saves a bit.
  if (step[0] > 7) {
    for (let c = 0; c < 4; c++) [whole[c], whole[c + 4]] = [whole[c + 4], whole[c]];
    for (let k = 0; k < 16; k++) step[k] = 15 - step[k];
  }
  cursor = 0;
  put(out, at, 64, 7);
  for (let c = 0; c < 4; c++) for (let e = 0; e < 2; e++) put(out, at, whole[e * 4 + c] >> 1, 7);
  put(out, at, whole[0] & 1, 1);
  put(out, at, whole[4] & 1, 1);
  for (let k = 0; k < 16; k++) put(out, at, step[k], k === 0 ? 3 : 4);
}

/** Where the bits of the byte for five digits go, between the numbers. */
const PLACE = [0, 2, 4, 5, 7, 8];

/** Half the size. `light`: the numbers stand for colours, whose light is what has to be averaged. */
export function halveColours(pixels: Uint8Array | Uint8ClampedArray, width: number, height: number, light: boolean): Uint8ClampedArray {
  const [w, h] = [Math.max(1, width >> 1), Math.max(1, height >> 1)];
  const out = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) {
    const [y0, y1] = [Math.min(height - 1, y * 2) * width, Math.min(height - 1, y * 2 + 1) * width];
    for (let x = 0; x < w; x++) {
      const [x0, x1] = [Math.min(width - 1, x * 2), Math.min(width - 1, x * 2 + 1)];
      const o = (y * w + x) * 4;
      for (let c = 0; c < 4; c++) {
        const [a, b, d, e] = [pixels[(y0 + x0) * 4 + c], pixels[(y0 + x1) * 4 + c], pixels[(y1 + x0) * 4 + c], pixels[(y1 + x1) * 4 + c]];
        out[o + c] = light && c < 3 ? TO_CODE[((TO_LIGHT[a] + TO_LIGHT[b] + TO_LIGHT[d] + TO_LIGHT[e]) * 1023.75) | 0] : (a + b + d + e) / 4;
      }
    }
  }
  return out;
}
const TO_LIGHT = Float32Array.from({ length: 256 }, (_, i) => (i <= 10 ? i / 255 / 12.92 : ((i / 255 + 0.055) / 1.055) ** 2.4));
const TO_CODE = Uint8Array.from({ length: 4096 }, (_, i) => Math.round(255 * (i / 4095 <= 0.0031308 ? (i / 4095) * 12.92 : 1.055 * (i / 4095) ** (1 / 2.4) - 0.055)));

export interface Level {
  data: Uint8Array;
  width: number;
  height: number;
}

/** All sizes of a picture, down to a single point. */
export function packLevels(pixels: Uint8Array | Uint8ClampedArray, width: number, height: number, light: boolean, form: Form = 'astc'): Level[] {
  let clear = false;
  for (let i = 3; i < pixels.length && !clear; i += 4) clear = pixels[i] < 255;
  const levels: Level[] = [];
  for (let [now, w, h] = [pixels, width, height]; ; ) {
    levels.push({ data: packBlocks(now, w, h, clear, form), width: w, height: h });
    if (w === 1 && h === 1) return levels;
    now = halveColours(now, w, h, light);
    w = Math.max(1, w >> 1);
    h = Math.max(1, h >> 1);
  }
}

/** What the graphics chip makes of it. For tests. */
export function readAstc(blocks: Uint8Array, width: number, height: number): Uint8Array {
  const out = new Uint8Array(width * height * 4);
  const across = Math.ceil(width / 4);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const at = ((y >> 2) * across + (x >> 2)) * 16;
      const number = (from: number, size: number): number => {
        let sum = 0;
        for (let i = 0; i < size; i++) sum += ((blocks[at + ((from + i) >> 3)] >> ((from + i) & 7)) & 1) << i;
        return sum;
      };
      const kind = number(13, 4);
      if (number(0, 13) !== MODE || (kind !== COLOURS && kind !== CLEAR)) throw new Error('This is another kind of block.');
      const k = (y & 3) * 4 + (x & 3);
      const share = SHARES[number(127 - k * 3, 1) + number(126 - k * 3, 1) * 2 + number(125 - k * 3, 1) * 4];
      const colours: number[] = [];
      if (kind === COLOURS) for (let i = 0; i < 6; i++) colours.push(number(17 + i * 8, 8));
      else {
        for (let from = 0; from < 8; from += 5) {
          const start = 17 + (from / 5) * 38;
          let digits = 0;
          const last = Math.min(5, 8 - from);
          for (let i = 0; i < last; i++) digits |= number(start + 6 * (i + 1) + PLACE[i], PLACE[i + 1] - PLACE[i]) << PLACE[i];
          for (let i = 0; i < last; i++) colours.push(WORTH[number(start + 6 * i + PLACE[i], 6) + 64 * digitsOf(digits)[i]]);
        }
      }
      for (let c = 0; c < 4; c++) out[(y * width + x) * 4 + c] = c * 2 < colours.length ? (((colours[c * 2] << 8) | 128) * (64 - share) + ((colours[c * 2 + 1] << 8) | 128) * share + 32) >> 14 : 255;
    }
  }
  return out;
}

/** The same for BC7. */
export function readBc7(blocks: Uint8Array, width: number, height: number): Uint8Array {
  const out = new Uint8Array(width * height * 4);
  const across = Math.ceil(width / 4);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const at = ((y >> 2) * across + (x >> 2)) * 16;
      const number = (from: number, size: number): number => {
        let sum = 0;
        for (let i = 0; i < size; i++) sum += ((blocks[at + ((from + i) >> 3)] >> ((from + i) & 7)) & 1) << i;
        return sum;
      };
      if (number(0, 7) !== 64) throw new Error('This is another kind of block.');
      const k = (y & 3) * 4 + (x & 3);
      const share = FINE_SHARES[k === 0 ? number(65, 3) : number(64 + k * 4, 4)];
      for (let c = 0; c < 4; c++) {
        const [a, b] = [0, 1].map((e) => number(7 + c * 14 + e * 7, 7) * 2 + number(63 + e, 1));
        out[(y * width + x) * 4 + c] = (a * (64 - share) + b * share + 32) >> 6;
      }
    }
  }
  return out;
}

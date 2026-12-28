/*
 * The light that all lamps of the campus give at night, worked out once into bricks of a three-dimensional picture. The shaders then ask
 * two or three texels instead of going through the lamps, so a street with a hundred of them costs the same as one with none.
 * Where the lamps are, and how far their light gets in each direction before a wall or a roof stops it, comes from blender/lamp_light.mjs.
 */

/** Numbers for each lamp in lamps.bin: place, the way it shines (nothing if all round), candela, colour, reach. */
const NUMBERS = 11;
/** Cells along the side of a brick. One more is stored, the first of the next brick, so that every brick can be read smoothly by itself. */
const CELLS = 8;
const STORED = CELLS + 1;
const TINTS = CELLS / 2 + 1;
/** Below this the light of the lamps is lost in that of the sky. */
const FAINT = 0.02;
/** The brightest value that fits, and how finely the dark ones are told apart. The same numbers are in the shader. */
const FINE = 32;
const STEPS = 9;

export interface Lamps {
  count: number;
  numbers: Float32Array;
  side: number;
  /** For each lamp a square of directions: how far its light gets, in 255ths of its reach. */
  far: Uint8Array;
}

export interface LampField {
  /** World position of the first cell, and the width of a cell. */
  origin: [number, number, number];
  cell: number;
  /** How many bricks of space there are. */
  gridSize: [number, number, number];
  /** Four bytes for each texel: main direction the light comes from and its strength; red and blue against the brightness; or the place of a brick. */
  texels: Uint8Array;
  size: [number, number, number];
  /** Layers where the colours and the table of bricks begin. */
  tintAt: number;
  gridAt: number;
}

export function readLamps(bytes: ArrayBuffer): Lamps {
  const [count, side] = new Uint16Array(bytes, 0, 2);
  const start = 4 + count * NUMBERS * 4;
  if (bytes.byteLength !== start + count * side * side) throw new Error('lamps.bin has the wrong size');
  return { count, side, numbers: new Float32Array(bytes, 4, count * NUMBERS), far: new Uint8Array(bytes, start) };
}

/** `cell`: width of a cell in metres. */
export function lampField({ count, numbers, side, far }: Lamps, cell: number): LampField {
  const width = cell * CELLS;
  const low = [Infinity, Infinity, Infinity];
  const high = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < count; i++) {
    const reach = numbers[i * NUMBERS + 10];
    for (let k = 0; k < 3; k++) {
      low[k] = Math.min(low[k], numbers[i * NUMBERS + k] - reach);
      high[k] = Math.max(high[k], numbers[i * NUMBERS + k] + reach);
    }
  }
  const origin = low.map((v) => Math.floor(v / width) * width) as [number, number, number];
  const gridSize = high.map((v, k) => Math.max(1, Math.ceil((v - origin[k]) / width))) as [number, number, number];
  const [gx, gy, gz] = gridSize;

  // Six sums for each cell: strength times direction, and the three colours.
  const bricks = new Map<number, Float32Array>();
  const at = (x: number, y: number, z: number): Float32Array | undefined => bricks.get(x + gx * (y + gy * z));
  const open = (x: number, y: number, z: number): Float32Array => {
    const key = x + gx * (y + gy * z);
    const known = bricks.get(key) ?? new Float32Array(CELLS ** 3 * 6);
    bricks.set(key, known);
    return known;
  };
  for (let i = 0; i < count; i++) {
    const n = i * NUMBERS;
    const [px, py, pz, nx, ny, nz, cd, r, g, b, reach] = numbers.subarray(n, n + NUMBERS);
    const oneSided = nx * nx + ny * ny + nz * nz > 0.5;
    const first = [px, py, pz].map((v, k) => Math.max(0, Math.ceil((v - reach - origin[k]) / cell)));
    const last = [px, py, pz].map((v, k) => Math.min(gridSize[k] * CELLS - 1, Math.floor((v + reach - origin[k]) / cell)));
    for (let z = first[2]; z <= last[2]; z++) {
      const dz = origin[2] + z * cell - pz;
      for (let y = first[1]; y <= last[1]; y++) {
        const dy = origin[1] + y * cell - py;
        let brick: Float32Array | null = null;
        let brickAt = -1;
        for (let x = first[0]; x <= last[0]; x++) {
          const dx = origin[0] + x * cell - px;
          const d2 = dx * dx + dy * dy + dz * dz;
          if (d2 >= reach * reach) continue;
          const d = Math.sqrt(d2) || 1e-4;
          const lobe = oneSided ? (dx * nx + dy * ny + dz * nz) / d : 1;
          if (lobe <= 0) continue;
          // The cell just behind a surface counts as lit, or the ground would be dark wherever a cell lies below it.
          const slack = cell * 1.15 * (dy < 0 ? Math.min(4, d / Math.max(-dy, 0.01)) : 1);
          const seen = visible(far, i * side * side, side, dx / d, dy / d, dz / d, (d - slack) / reach);
          if (seen === 0) continue;
          const edge = 1 - (d / reach) ** 4;
          const e = (cd * lobe * seen * edge * edge) / Math.max(d2, 0.09);
          if (x >> 3 !== brickAt) {
            brickAt = x >> 3;
            brick = open(brickAt, y >> 3, z >> 3);
          }
          const c = ((x & 7) + CELLS * ((y & 7) + CELLS * (z & 7))) * 6;
          const sums = brick as Float32Array;
          sums[c] -= (e * dx) / d;
          sums[c + 1] -= (e * dy) / d;
          sums[c + 2] -= (e * dz) / d;
          sums[c + 3] += e * r;
          sums[c + 4] += e * g;
          sums[c + 5] += e * b;
        }
      }
    }
  }

  // A brick is worth keeping if it is lit itself, or lends its first cells to a neighbour that is.
  const bright = (s: Float32Array): boolean => {
    for (let c = 0; c < s.length; c += 6) if (luminance(s[c + 3], s[c + 4], s[c + 5]) > FAINT) return true;
    return false;
  };
  const lit = [...bricks].filter(([, s]) => bright(s)).map(([key]) => key);
  // All in one picture, because the shaders of walls have hardly a picture to spare: first the bricks, then their colours at half the
  // fineness, then the table that tells where the brick of a place is stored.
  // A little wider than high, since no side may be longer than 256.
  const across = Math.max(1, Math.ceil(Math.cbrt(lit.length * 1.25)));
  const layers = Math.max(1, Math.ceil(lit.length / (across * across)));
  const wide = across * STORED;
  const tintAt = layers * STORED;
  const gridAt = tintAt + layers * TINTS;
  const size: [number, number, number] = [wide, wide, gridAt + Math.ceil((gx * gy * gz) / (wide * wide))];
  const texels = new Uint8Array(size[0] * size[1] * size[2] * 4);
  lit.forEach((key, i) => {
    const place = [i % across, Math.floor(i / across) % across, Math.floor(i / (across * across))];
    texels.set([...place, 255], (gridAt * wide * wide + key) * 4);
    const [bx, by, bz] = [key % gx, Math.floor(key / gx) % gy, Math.floor(key / (gx * gy))];
    // The brick itself and its neighbours to the far side.
    const near = Array.from({ length: 8 }, (_, n) => {
      const [x, y, z] = [bx + (n & 1), by + ((n >> 1) & 1), bz + (n >> 2)];
      return x < gx && y < gy && z < gz ? at(x, y, z) : undefined;
    });
    for (let z = 0; z < STORED; z++) for (let y = 0; y < STORED; y++) for (let x = 0; x < STORED; x++) {
      const s = near[(x >> 3) + 2 * (y >> 3) + 4 * (z >> 3)];
      const c = ((x & 7) + CELLS * ((y & 7) + CELLS * (z & 7))) * 6;
      const all = s ? luminance(s[c + 3], s[c + 4], s[c + 5]) : 0;
      const to = (place[0] * STORED + x + wide * (place[1] * STORED + y + wide * (place[2] * STORED + z))) * 4;
      for (let k = 0; k < 3; k++) texels[to + k] = Math.round(128 + (s && all > 1e-5 ? 127 * Math.max(-1, Math.min(1, s[c + k] / all)) : 0));
      texels[to + 3] = Math.min(255, Math.round((Math.log2(1 + all * FINE) / STEPS) * 255));
      if ((x | y | z) & 1) continue;
      const paint = (place[0] * TINTS + (x >> 1) + wide * (place[1] * TINTS + (y >> 1) + wide * (tintAt + place[2] * TINTS + (z >> 1)))) * 4;
      texels[paint] = s && all > 1e-5 ? Math.min(255, Math.round((s[c + 3] / all) * 64)) : 72;
      texels[paint + 1] = s && all > 1e-5 ? Math.min(255, Math.round((s[c + 5] / all) * 64)) : 48;
    }
  });
  return { origin, cell, gridSize, texels, size, tintAt, gridAt };
}

const luminance = (r: number, g: number, b: number): number => 0.2126 * r + 0.7152 * g + 0.0722 * b;

/** Share of four neighbouring directions in which the light gets at least as far as `d`, in shares of the lamp's reach. */
function visible(far: Uint8Array, start: number, side: number, x: number, y: number, z: number, d: number): number {
  if (d <= 0) return 1;
  const sum = Math.abs(x) + Math.abs(y) + Math.abs(z);
  let u = x / sum;
  let v = y / sum;
  if (z < 0) [u, v] = [(1 - Math.abs(v)) * (u >= 0 ? 1 : -1), (1 - Math.abs(u)) * (v >= 0 ? 1 : -1)];
  const s = Math.min(side - 1.001, Math.max(0, (u * 0.5 + 0.5) * side - 0.5));
  const t = Math.min(side - 1.001, Math.max(0, (v * 0.5 + 0.5) * side - 0.5));
  const [i, j] = [Math.floor(s), Math.floor(t)];
  const [a, b] = [s - i, t - j];
  const o = start + j * side + i;
  const need = d * 255;
  return (far[o] >= need ? (1 - a) * (1 - b) : 0) + (far[o + 1] >= need ? a * (1 - b) : 0) + (far[o + side] >= need ? (1 - a) * b : 0) + (far[o + side + 1] >= need ? a * b : 0);
}

export const LAMP_FIELD = { CELLS, STORED, TINTS, FINE, STEPS } as const;

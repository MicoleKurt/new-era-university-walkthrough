import { Data3DTexture, LinearFilter, RGBAFormat, Vector3 } from 'three';
import { dropsCopies, smallMemory } from '../core/memory';
import { LAMP_FIELD, type LampField, lampField, type Lamps, readLamps } from './lamp-field';

const { CELLS, STORED, TINTS, FINE, STEPS } = LAMP_FIELD;

/** Widths of a cell in metres. A phone gets by with a sixth of the memory. */
const CELL = 0.6;
const CELL_SMALL = 1;

const nothing = (): Data3DTexture => {
  const t = new Data3DTexture(new Uint8Array(4), 1, 1, 1);
  t.needsUpdate = true;
  return t;
};

export const lampUniforms = {
  uLampAtlas: { value: nothing() },
  uLampOrigin: { value: new Vector3() },
  uLampGrid: { value: new Vector3() },
  /** Width of a cell, and the layers where the colours and the table begin. */
  uLampSpan: { value: new Vector3(1, 0, 0) },
  /** 0 by day, 1 at night. */
  uLampNight: { value: 0 },
  /** 1 while the real-time lamps light people and things by themselves: in rooms, and until the light of all lamps is worked out. */
  uLampNear: { value: 1 },
};

/** lampLight( place, normal ): what all lamps together send to a surface. lampGlow( place ): what they send to a drop or a wisp. */
export const LAMP_GLSL = /* glsl */ `
uniform highp sampler3D uLampAtlas;
uniform vec3 uLampOrigin;
uniform vec3 uLampGrid;
uniform vec3 uLampSpan;
uniform float uLampNight;
uniform float uLampNear;
/** Colour times strength, and the main way to the light, shorter the more ways it comes from. */
vec3 lampField( vec3 at, out vec3 way ) {
  way = vec3( 0.0 );
  vec3 place = ( at - uLampOrigin ) / ( uLampSpan.x * ${CELLS}.0 );
  vec3 brick = floor( place );
  if ( any( lessThan( brick, vec3( 0.0 ) ) ) || any( greaterThanEqual( brick, uLampGrid ) ) ) return vec3( 0.0 );
  ivec3 size = textureSize( uLampAtlas, 0 );
  int i = int( brick.x + uLampGrid.x * ( brick.y + uLampGrid.y * brick.z ) );
  vec4 stored = texelFetch( uLampAtlas, ivec3( i % size.x, ( i / size.x ) % size.y, int( uLampSpan.z ) + i / ( size.x * size.y ) ), 0 );
  if ( stored.a < 0.5 ) return vec3( 0.0 );
  vec3 first = floor( stored.xyz * 255.0 + 0.5 );
  vec3 inside = place - brick;
  vec4 light = textureLod( uLampAtlas, ( first * ${STORED}.0 + 0.5 + inside * ${CELLS}.0 ) / vec3( size ), 0.0 );
  vec2 paint = textureLod( uLampAtlas, ( first * ${TINTS}.0 + 0.5 + inside * ${CELLS / 2}.0 + vec3( 0.0, 0.0, uLampSpan.y ) ) / vec3( size ), 0.0 ).rg * ( 255.0 / 64.0 );
  way = ( light.xyz * 255.0 - 128.0 ) / 127.0;
  float strength = ( exp2( light.a * ${STEPS}.0 ) - 1.0 ) / ${FINE}.0 * uLampNight;
  return strength * max( vec3( paint.x, ( 1.0 - 0.2126 * paint.x - 0.0722 * paint.y ) / 0.7152, paint.y ), 0.0 );
}
vec3 lampLight( vec3 at, vec3 normal ) {
  if ( uLampNight <= 0.0 ) return vec3( 0.0 );
  vec3 way;
  vec3 light = lampField( at + normal * uLampSpan.x * 0.4, way );
  // Lamps on all sides leave no main direction: half of such light meets a surface at a slant. What floor and walls send back
  // reaches the sides and the undersides more than the tops.
  light *= max( dot( way, normal ), 0.0 ) + 0.25 * max( 1.0 - length( way ), 0.0 ) + 0.05 + 0.10 * ( 1.0 - max( normal.y, 0.0 ) );
  // An arm's length from a lamp a wall would burn out, with everything that hangs on it. A phone holds such spots back.
  return light / ( 1.0 + 0.45 * max( light.r, max( light.g, light.b ) ) );
}
vec3 lampGlow( vec3 at ) {
  vec3 way;
  return uLampNight <= 0.0 ? vec3( 0.0 ) : lampField( at, way ) * 0.25;
}
`;

function work(bytes: ArrayBuffer, cell: number): Promise<LampField> {
  if (typeof Worker === 'undefined') return Promise.resolve(lampField(readLamps(bytes), cell));
  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL('./lamp-worker.ts', import.meta.url), { type: 'module' });
    worker.onmessage = ({ data }: MessageEvent<LampField>) => {
      worker.terminate();
      resolve(data);
    };
    worker.onerror = (e) => {
      worker.terminate();
      reject(new Error(e.message || 'the lamp worker failed'));
    };
    worker.postMessage({ bytes, cell });
  });
}

/** Works out the light of the lamps beside everything else. Without the file, or in a very old browser, only the nearest lamps shine, as before. */
export async function loadLampLight(url: string): Promise<Lamps | null> {
  try {
    const response = await fetch(url);
    if (!response.ok || !response.body) return null;
    const bytes = await new Response(response.body.pipeThrough(new DecompressionStream('deflate'))).arrayBuffer();
    const lamps = readLamps(bytes);
    const { origin, cell, gridSize, texels, size, tintAt, gridAt } = await work(bytes, smallMemory() ? CELL_SMALL : CELL);
    const atlas = new Data3DTexture(texels as Uint8Array<ArrayBuffer>, ...size);
    atlas.format = RGBAFormat;
    atlas.minFilter = atlas.magFilter = LinearFilter;
    if (dropsCopies()) atlas.onUpdate = () => ((atlas.image as { data: Uint8Array | null }).data = null);
    atlas.needsUpdate = true;
    lampUniforms.uLampAtlas.value.dispose();
    lampUniforms.uLampAtlas.value = atlas;
    lampUniforms.uLampOrigin.value.set(...origin);
    lampUniforms.uLampGrid.value.set(...gridSize);
    lampUniforms.uLampSpan.value.set(cell, tintAt, gridAt);
    return lamps;
  } catch (error) {
    console.warn('The light of the lamps did not load, so only the nearest ones shine.', error);
    return null;
  }
}

export function disposeLampLight(): void {
  lampUniforms.uLampAtlas.value.dispose();
  lampUniforms.uLampAtlas.value = nothing();
  lampUniforms.uLampGrid.value.set(0, 0, 0);
  lampUniforms.uLampNear.value = 1;
}

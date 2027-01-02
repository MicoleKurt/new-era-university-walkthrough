import { Data3DTexture, LinearFilter, RGBAFormat, Vector3, Vector4 } from 'three';

/*
 * The light in the air of rooms and under roofs: how much comes from each of six sides, at points a stride apart. People, furniture and goods
 * read it where they stand, so they agree with the walls beside them, whose own traced light it was worked out from. See blender/room_light.mjs.
 * Only corners of shapes read it, which costs little and takes no picture away from the materials.
 */

/** More rooms than the campus has. */
const MOST = 24;
/** The air beside a room takes part of its light up to this far from it, in metres, so that nobody changes in the middle of a doorway. */
const SOFT = 0.35;

export interface RoomAir {
  min: [number, number, number];
  max: [number, number, number];
  /** Points along x, y and z. */
  points: [number, number, number];
  /** A roof without walls: its light follows the time of day. */
  roof: boolean;
  /** Eight planes: from +x, -x, +y, -y, +z, -z, then red and blue against the brightness. */
  bytes: Uint8Array;
}

const PLANES = 8;
const HEAD = 32;

export function readRooms(buffer: ArrayBuffer): RoomAir[] {
  const view = new DataView(buffer);
  const count = view.getUint16(0, true);
  const rooms: RoomAir[] = [];
  let at = 4 + count * HEAD;
  for (let i = 0; i < count; i++) {
    const o = 4 + i * HEAD;
    const corner = (from: number): [number, number, number] => [0, 4, 8].map((k) => view.getFloat32(o + from + k, true)) as [number, number, number];
    const [x, y, z, roof] = [0, 2, 4, 6].map((k) => view.getUint16(o + 24 + k, true));
    const size = x * y * z * PLANES;
    rooms.push({ min: corner(0), max: corner(12), points: [x, y, z], roof: roof === 1, bytes: new Uint8Array(buffer, at, size) });
    at += size;
  }
  if (at !== buffer.byteLength) throw new Error('rooms.bin has the wrong size');
  return rooms;
}

/** All rooms one behind the other in a single picture. Its upper half holds the light along z and the colour. */
export function packRooms(rooms: RoomAir[]): { texels: Uint8Array<ArrayBuffer>; size: [number, number, number]; from: number[] } {
  const most = (k: 0 | 1): number => Math.max(...rooms.map((r) => r.points[k]));
  const size: [number, number, number] = [most(0), most(1) * 2, rooms.reduce((n, r) => n + r.points[2], 0)];
  const texels = new Uint8Array(size[0] * size[1] * size[2] * 4);
  const from: number[] = [];
  let layer = 0;
  for (const { points: [nx, ny, nz], bytes } of rooms) {
    from.push(layer);
    const total = nx * ny * nz;
    for (let i = 0; i < total; i++) {
      const [x, y, z] = [i % nx, Math.floor(i / nx) % ny, Math.floor(i / (nx * ny))];
      for (const half of [0, 1]) {
        const to = (x + size[0] * (y + (half * size[1]) / 2 + size[1] * (z + layer))) * 4;
        for (let k = 0; k < 4; k++) texels[to + k] = bytes[(half * 4 + k) * total + i];
      }
    }
    layer += nz;
  }
  return { texels, size, from };
}

const blank = (): Data3DTexture => {
  const t = new Data3DTexture(new Uint8Array(4), 1, 1, 1);
  t.needsUpdate = true;
  return t;
};

export const roomUniforms = {
  uRoomAir: { value: blank() },
  uRoomCount: { value: 0 },
  uRoomMin: { value: Array.from({ length: MOST }, () => new Vector3()) },
  uRoomMax: { value: Array.from({ length: MOST }, () => new Vector3()) },
  /** Points along each side, and the first layer. Minus that layer and one more for a roof without walls. */
  uRoomSize: { value: Array.from({ length: MOST }, () => new Vector4()) },
};

/** roomAir( place ) fills three varyings. The share of the room is below zero under a roof without walls. */
export const ROOM_VERTEX = /* glsl */ `
uniform highp sampler3D uRoomAir;
uniform int uRoomCount;
uniform vec3 uRoomMin[ ${MOST} ];
uniform vec3 uRoomMax[ ${MOST} ];
uniform vec4 uRoomSize[ ${MOST} ];
varying vec4 vRoomA;
varying vec4 vRoomB;
varying float vRoomShare;
void roomAir( vec3 at ) {
  vRoomA = vec4( 0.0 );
  vRoomB = vec4( 0.0, 0.0, 1.0, 1.0 );
  vRoomShare = 0.0;
  // Rooms come before the roofs they may lie under, and the first one counts.
  float best = ${SOFT.toFixed(2)};
  int room = - 1;
  for ( int i = 0; i < ${MOST}; i ++ ) {
    if ( i >= uRoomCount ) break;
    vec3 off = max( uRoomMin[ i ] - at, at - uRoomMax[ i ] );
    float away = max( max( off.x, max( off.y, off.z ) ), 0.0 );
    if ( away < best ) { best = away; room = i; }
  }
  if ( room < 0 ) return;
  vec4 size = uRoomSize[ room ];
  vec3 cells = clamp( ( at - uRoomMin[ room ] ) / ( uRoomMax[ room ] - uRoomMin[ room ] ) * size.xyz, vec3( 0.5 ), size.xyz - 0.5 );
  cells.z += size.w < 0.0 ? - size.w - 1.0 : size.w;
  vec3 whole = vec3( textureSize( uRoomAir, 0 ) );
  vec4 a = textureLod( uRoomAir, cells / whole, 0.0 );
  vec4 b = textureLod( uRoomAir, ( cells + vec3( 0.0, whole.y * 0.5, 0.0 ) ) / whole, 0.0 );
  vRoomA = a * a;
  vRoomB = vec4( b.xy * b.xy, b.zw * ( 255.0 / 64.0 ) );
  vRoomShare = ( 1.0 - clamp( best / ${SOFT.toFixed(2)}, 0.0, 1.0 ) ) * ( size.w < 0.0 ? - 1.0 : 1.0 );
}
`;

/** roomLight( normal ): what a white surface that looks there would send out, in the units of the light maps. */
export const ROOM_FRAGMENT = /* glsl */ `
varying vec4 vRoomA;
varying vec4 vRoomB;
varying float vRoomShare;
vec3 roomLight( vec3 n ) {
  vec3 from = vec3( n.x > 0.0 ? vRoomA.x : vRoomA.y, n.y > 0.0 ? vRoomA.z : vRoomA.w, n.z > 0.0 ? vRoomB.x : vRoomB.y );
  vec3 tint = vec3( vRoomB.z, ( 1.0 - 0.2126 * vRoomB.z - 0.0722 * vRoomB.w ) / 0.7152, vRoomB.w );
  return bakeSeen( dot( n * n, from ) * max( tint, 0.0 ) * uBakeScale ) * ( vRoomShare < 0.0 ? uBakeTint : vec3( 1.0 ) );
}
`;

/** Without the file people keep the light of the ground map and of the real-time lamps. */
export async function loadRooms(url: string): Promise<RoomAir[] | null> {
  try {
    const response = await fetch(url);
    if (!response.ok || !response.body) return null;
    return readRooms(await new Response(response.body.pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
  } catch (error) {
    console.warn('The light inside the rooms did not load, so people there are lit more simply.', error);
    return null;
  }
}

export function useRooms(rooms: RoomAir[]): void {
  const { texels, size, from } = packRooms(rooms.slice(0, MOST));
  const air = new Data3DTexture(texels, ...size);
  air.format = RGBAFormat;
  air.minFilter = air.magFilter = LinearFilter;
  air.needsUpdate = true;
  roomUniforms.uRoomAir.value.dispose();
  roomUniforms.uRoomAir.value = air;
  from.forEach((layer, i) => {
    roomUniforms.uRoomMin.value[i].set(...rooms[i].min);
    roomUniforms.uRoomMax.value[i].set(...rooms[i].max);
    roomUniforms.uRoomSize.value[i].set(...rooms[i].points, rooms[i].roof ? -layer - 1 : layer);
  });
  roomUniforms.uRoomCount.value = from.length;
}

export function disposeRooms(): void {
  roomUniforms.uRoomAir.value.dispose();
  roomUniforms.uRoomAir.value = blank();
  roomUniforms.uRoomCount.value = 0;
}

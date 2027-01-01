import {
  BackSide, type BufferAttribute, CustomBlending, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, type Object3D, OneFactor, PlaneGeometry, ShaderMaterial, SrcColorFactor,
  type Texture, Uint32BufferAttribute, Vector3, ZeroFactor,
} from 'three';
import { isMesh, materialsOf } from './scene-utils';
import { joinRects, type Rect } from './windows';

/*
 * What years of rain and use leave on the buildings. Two halves:
 *
 * 1. Pieces of shader for the painted walls, bare concrete, tiles, metal and glass of surface-detail.ts. All of them follow the place in the world, so no two
 *    bays agree. How strong they are depends on the building: photographs of 2026 show a school with grubby ledges and a main building painted not long ago.
 * 2. The marks below air conditioners and at the ends of ledges. The models hold them as flat shapes with edges like cut paper. takeStains() takes these
 *    out and lays a soft mark in the same place, which only darkens what is below it and so follows its light by day and by night.
 */

/** Share of wear for the building a point belongs to, 0 to 1. x is east, z is south, in metres. */
export const WEAR_PARS = /* glsl */ `
float wearOf( vec3 at ) {
  if ( at.x < -128.0 && at.z < -14.0 && at.z > -90.0 ) return 1.0; // Integrated School
  if ( at.x < -160.0 && at.z > 14.0 && at.z < 90.0 ) return 0.12; // the Lokal, kept with care
  if ( at.x < -120.0 && at.z > 120.0 ) return 0.3; // School of Management
  if ( at.x > 70.0 && at.z > 25.0 && at.z < 90.0 ) return 0.15; // library
  if ( at.x < -225.0 ) return 0.4; // Professional building
  return 0.55;
}
/** The porch and the corridors of the Main Building, whose lamps would pass for an open sky: smallest and largest x and z. */
bool wearRoofed( vec3 at ) {
  if ( abs( at.x ) < 2.14 && at.z > 1.7 && at.z < 24.28 && at.y < 0.45 ) return true; // the porch under the front stairs
  if ( abs( at.x ) < 9.72 && at.z > -10.35 && at.z < 1.6 && at.y > -1.6 && at.y < 13.0 ) return true; // the lobby, the stairs beside it and what lies above
  if ( at.x < -67.4 || at.x > 68.4 || at.z < -36.7 || at.z > -3.7 || at.y < -1.1 || at.y > 13.0 ) return false;
  if ( at.z > -6.7 || at.x < -58.3 || at.x > 58.8 ) return at.y < 2.4 && abs( at.x ) > 58.2 && ( at.z > -10.15 || at.z < -30.2 ); // the far ends of the first floor
  if ( at.y < 2.0 && at.x > 23.9 && at.x < 42.0 && at.z > -33.7 ) return true; // also the plain walls of the rooms between the small courts
  return at.z > -10.05 || abs( at.x ) < 9.8 && at.z > -10.35 || at.x < -9.5 && at.z < -33.5 || at.x > 9.9 && at.z > -33.7 && at.z < -30.6
    || at.x < -54.9 || at.x > 24.45 && at.x < 41.5 && at.z > -33.7 || at.x > 55.8 && at.z > -33.7 || at.x > -14.4 && at.x < -9.5 && at.z > -10.2 || at.x > -14.1 && at.x < -11.9 && at.z > -12.3;
}
/** The lift shaft in the large court, which fair_2.jpg shows pale and almost clean. */
bool wearClean( vec3 at ) { return at.x > -14.45 && at.x < -11.65 && at.z > -14.45 && at.z < -10.12; }
float wearTile = 0.0; // a number of its own for each light of a window
`;

/** For walls and trim, inside the part for weathered surfaces, where detailRain and detailSoil are known. */
export const WEAR_WALL = /* glsl */ `
    {
      float wearHere = wearOf( vDetailPos );
      #if defined( USE_COLOR ) || defined( USE_COLOR_ALPHA )
        float wearPale = smoothstep( 0.45, 0.75, dot( vColor.rgb, vec3( 0.3333 ) ) );
      #else
        float wearPale = 0.0;
      #endif
      // Mildew settles in spots where pale paint stays damp: they have a dark heart and no edge.
      float wearSpot = smoothstep( 0.22, 0.55, detailFine.r * 0.8 + detailSlow.a * 0.35 + detailSoil * 0.55 ) * detailRain;
      diffuseColor.rgb *= 1.0 - wearHere * wearPale * wearSpot * vec3( 0.27, 0.28, 0.30 );
      // Paint chalks and fades by the metre, a little warmer here and cooler there.
      diffuseColor.rgb *= 1.0 + 0.055 * ( detailSlow.b + detailFine.g * 0.5 ) * vec3( 0.9, 1.0, 1.15 );
    }
`;

/** Bare grey concrete along the eaves: black runs side by side, dust between them. Drawn at every quality, because nothing else is left on it. */
export const WEAR_EAVE = /* glsl */ `
#if defined( DETAIL_EAVE ) && ( defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) )
  if ( ! detailFloor && max( vColor.r, vColor.g ) < 0.17 && vColor.r < vColor.b * 1.9 ) {
    float wearWide = texture2D( uDetailNoise, vec2( detailUv.x * 0.31 + 0.2, detailUv.y * 0.05 ) ).r - 0.5;
    vec2 wearThin = texture2D( uDetailNoise, vec2( detailUv.x * 1.07, detailUv.y * 0.16 + 0.4 ) ).gb - 0.5;
    float wearSpeck = texture2D( uDetailNoise, detailUv * vec2( 1.7, 1.1 ) ).a - 0.5;
    float wearRun = smoothstep( -0.2, 0.28, wearWide * 0.75 + wearThin.x * 0.55 + wearSpeck * 0.55 );
    float wearLime = smoothstep( 0.08, 0.34, wearThin.y - wearWide * 0.4 );
    diffuseColor.rgb *= ( mix( vec3( 1.12, 1.18, 1.24 ), vec3( 0.42, 0.45, 0.49 ), wearRun ) + 0.45 * wearLime * ( 1.0 - wearRun ) ) * ( 1.0 + 0.9 * wearSpeck );
    roughnessFactor = max( roughnessFactor, 0.85 );
  }
#endif
`;

/** Painted metal under the open sky: a film that yellows, dull runs, and a few spots of rust. */
export const WEAR_METAL = /* glsl */ `
#if defined( DETAIL_METAL ) && defined( BAKE_FIXED ) && ( defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) )
  if ( uDetailLevel > 0.5 && uBakeSky > 0.5 && ! wearRoofed( vDetailPos ) ) {
    float wearPale = smoothstep( 0.25, 0.6, vColor.g ) * ( 0.1 + 0.9 * wearOf( vDetailPos ) );
    if ( wearPale > 0.05 ) {
      float wearFilm = smoothstep( -0.22, 0.30, detailSlow.b + detailFine.r * 0.7 );
      diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.80, 0.765, 0.69 ), wearFilm * wearPale );
      if ( detailPixel < 0.02 ) {
        float wearRun = texture2D( uDetailNoise, detailFloor ? detailUv * 1.9 : vec2( detailUv.x * 4.1, detailUv.y * 0.33 ) ).g - 0.5;
        diffuseColor.rgb *= 1.0 - wearPale * smoothstep( -0.05, 0.42, wearRun + detailFine.a * 0.4 ) * vec3( 0.13, 0.15, 0.19 );
        float wearRust = smoothstep( 0.30, 0.42, detailFine.b + wearRun * 0.45 ) * wearPale;
        diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.22, 0.10, 0.045 ), wearRust * 0.45 );
      }
      roughnessFactor += 0.15 * wearFilm * wearPale;
    }
  }
#endif
`;

/**
 * The doors of the lift: stainless steel, brushed upwards. Such a sheet smears what it mirrors to the sides and keeps the heights, so it shows level bands:
 * the lit wall across the corridor, below it the dark floor, above it the dim ceiling (video picture 95JtXQUU2jI).
 */
export const WEAR_LIFT = /* glsl */ `
#if defined( DETAIL_METAL ) && ( defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) )
  if ( ! detailFloor && vColor.g > 0.3 && abs( vDetailPos.z + 12.216 ) < 0.012 && abs( vDetailPos.x + 13.0 ) < 0.48 ) {
    vec3 liftLook = normalize( vDetailPos - cameraPosition );
    float liftUp = mod( vDetailPos.y + 0.97, 3.47 ), liftLeaf = vDetailPos.x < -13.0 ? 1.0 : -1.0;
    vec4 liftBrush = texture2D( uDetailNoise, vec2( vDetailPos.x * 9.0, vDetailPos.y * 0.07 ) ) - 0.5, liftFine = texture2D( uDetailNoise, vec2( vDetailPos.x * 31.0, vDetailPos.y * 0.23 ) ) - 0.5;
    // Where the mirrored look meets the wall across the corridor. No two sheets hang quite alike, and none is quite flat.
    float liftHit = liftUp + liftLook.y / max( - liftLook.z, 0.2 ) * 5.37 + 0.035 * liftLeaf + 0.10 * detailSlow.r;
    float liftTone = mix( 0.15, 0.58, smoothstep( -0.10, 0.06, liftHit ) ) + 0.22 * exp( - pow( ( liftHit - 0.95 ) / 0.62, 2.0 ) ) + 0.10 * exp( - pow( ( liftHit - 0.34 ) / 0.10, 2.0 ) ) + 0.10 * exp( - pow( ( liftHit + 1.15 ) / 0.28, 2.0 ) );
    liftTone = mix( liftTone, 0.17, smoothstep( 1.35, 2.5, liftHit ) );
    // The windows at both sides brighten the middle of each leaf, and the seam lies darker.
    float liftSide = vDetailPos.x + 13.0;
    liftTone *= 0.86 + 0.22 * exp( - pow( ( abs( liftSide + 0.03 ) - 0.20 ) / 0.17, 2.0 ) ) + 0.05 * liftLeaf;
    liftTone *= 1.0 + 0.20 * liftBrush.r + 0.16 * liftFine.g * detailNear;
    diffuseColor.rgb = vec3( 1.04, 0.965, 0.89 ) * liftTone;
    roughnessFactor = 0.42;
  }
#endif
#ifdef DETAIL_POURED
  // Trodden smooth, with the grain of the ground stone, and a little of both windows in it.
  if ( detailFloor && wearClean( vDetailPos ) && vDetailPos.z > -12.3 && vDetailPos.x > -14.01 && vDetailPos.x < -11.99 && vDetailPos.y < cameraPosition.y ) {
    float liftGrain = uDetailLevel > 0.5 ? texture2D( uDetailNoise, vDetailPos.xz * 7.0 ).r + texture2D( uDetailNoise, vDetailPos.zx * 17.0 ).g - 1.0 : 0.0;
    diffuseColor.rgb *= 1.35 + 1.2 * liftGrain * detailNear;
    roughnessFactor = 0.36 + 0.10 * detailSlow.g + 0.06 * liftGrain;
  }
#endif
`;

/** Walls of brick tiles: courses that were painted or burnt a little differently, and paler clouds where the sun has been at them. */
export const WEAR_BRICK = /* glsl */ `
#ifdef DETAIL_BRICK
  if ( uDetailLevel > 0.5 && ! detailFloor ) {
    float wearCourse = texture2D( uDetailNoise, vec2( detailUv.x * 0.02, detailUv.y * 0.83 ) ).r - 0.5;
    float wearCloud = detailSlow.b + detailFine.g * 0.45;
    diffuseColor.rgb *= 1.0 + 0.34 * wearCourse + 0.15 * wearCloud;
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( dot( diffuseColor.rgb, vec3( 0.3333 ) ) ) * vec3( 1.25, 1.12, 1.0 ), 0.08 + 0.12 * smoothstep( -0.1, 0.3, wearCloud ) );
  }
#endif
`;

/**
 * The windows of the Main Building and the Integrated School hold dozens of small lights between thin bars, and the models draw one sheet behind them all. The
 * size of the window tells which kind it is and so where its bars are (blender/b_main.py and b_integrated.py). Each light then gets its own tone and tilt, and now and
 * then one that was replaced by another kind of glass.
 */
export const WEAR_LIGHTS = /* glsl */ `
#if defined( DETAIL_WINDOW ) && ! defined( DETAIL_CLEAR ) && defined( BAKE_FIXED ) && ( defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) )
  if ( ! detailFloor && uDetailLevel > 0.5 && uBakeSky > 0.5 ) {
    vec2 wearSize = vec2( vWindow.x + vWindow.y, vWindow.z + vWindow.w );
    float wearBars = 0.0, wearLow = 0.0, wearRows = 4.0;
    if ( vDetailPos.x < -128.0 ) {
      if ( abs( wearSize.y - 1.89 ) < 0.02 ) wearLow = 1.505;
      else if ( wearSize.y > 1.94 && wearSize.y < 2.12 ) { wearLow = 1.125; wearRows = 3.0; }
      wearBars = max( 2.0, floor( wearSize.x / 0.391 + 0.5 ) );
    } else {
      if ( abs( wearSize.y - 1.825 ) < 0.02 ) wearLow = wearSize.y - 0.37;
      else if ( abs( wearSize.y - 2.07 ) < 0.02 ) wearLow = 1.32;
      wearBars = 2.0 * max( 1.0, floor( wearSize.x / 0.8 + 0.5 ) );
    }
    if ( wearLow > 0.0 && wearSize.x > 0.7 && wearSize.x < 7.0 ) {
      vec3 wearOut = normalize( vDetailNormal );
      float wearSide = dot( vDetailPos, normalize( vec3( - wearOut.z, 0.0, wearOut.x ) ) );
      float wearId = mod( floor( ( wearSide + ( vWindow.y - vWindow.x ) * 0.5 ) * 2.0 + 0.3717 ) * 5.0 + floor( ( vDetailPos.y + vWindow.w ) * 2.0 + 0.3717 ) * 11.0 + floor( dot( vDetailPos, wearOut ) + 0.3717 ) * 3.0, 509.0 );
      float wearColumn = floor( vWindow.x / wearSize.x * wearBars ), wearRow = floor( vWindow.z / wearLow * wearRows );
      if ( wearRow >= wearRows ) { wearRow = 7.0; wearColumn = floor( wearColumn * 0.5 ); }
      wearTile = detailHash( wearId * 1.37 + wearColumn * 7.13 + wearRow * 31.7 );
      float wearOther = detailHash( wearTile * 91.7 + 3.3 );
      #ifdef DETAIL_PANE
        diffuseColor.rgb *= 0.86 + 0.24 * wearTile;
        if ( wearOther < 0.016 ) diffuseColor.rgb = vec3( 0.045, 0.05, 0.052 ); // clear glass, and the room is dark
        else if ( wearOther < 0.034 ) diffuseColor.rgb *= 1.55;
      #else
        // Dust lies thicker on some than on others.
        diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.33, 0.33, 0.30 ), 0.03 + 0.11 * wearTile );
        if ( wearOther < 0.03 ) {
          diffuseColor.rgb = vec3( 0.23, 0.25, 0.225 ); // an obscured one among clear ones
          detailRoom *= 0.15;
          detailLit *= 0.8;
        }
      #endif
    }
  }
#endif
`;

/** Each light sits a little differently in its putty, so that what the window mirrors breaks at every bar. */
export const WEAR_TILT = /* glsl */ `
    if ( wearTile > 0.0 ) detailLean += vec3( - vDetailNormal.z, 0.0, vDetailNormal.x ) * ( fract( wearTile * 17.3 ) - 0.5 ) * 0.035 + vec3( 0.0, ( fract( wearTile * 41.9 ) - 0.5 ) * 0.035, 0.0 );
`;

// ------------------------------------------------------------------ marks

interface Kind {
  /** Colour of the shape in the file, 0 to 255. */
  colour: readonly [number, number, number];
  /** Share of the light that the darkest part of the mark leaves. Null: the shader for the surface draws it, see WEAR_EAVE. */
  leaves: readonly [number, number, number] | null;
  /** 0 runs down the wall, 1 a cushion of mould. */
  form: 0 | 1;
}

const KINDS: Record<'castcrete' | 'stucco', Kind[]> = {
  castcrete: [
    { colour: [16, 14, 11], leaves: null, form: 0 },
    { colour: [21, 19, 15], leaves: null, form: 0 },
  ],
  stucco: [
    { colour: [154, 128, 104], leaves: [0.84, 0.82, 0.79], form: 0 },
    { colour: [136, 111, 89], leaves: [0.74, 0.71, 0.67], form: 0 },
    { colour: [167, 142, 102], leaves: [0.78, 0.75, 0.69], form: 0 },
    { colour: [153, 107, 64], leaves: [0.76, 0.62, 0.47], form: 0 },
    { colour: [92, 62, 39], leaves: [0.52, 0.42, 0.33], form: 0 },
    { colour: [29, 25, 19], leaves: [0.21, 0.215, 0.21], form: 1 },
    { colour: [107, 93, 72], leaves: [0.21, 0.215, 0.21], form: 1 },
  ],
};
/** Larger shapes in the same colour are walls. */
const LARGEST = 3.4;

/** A soft mark: its rectangle in a plane that looks along (nx, nz), from u0 to u1 along (-nz, nx) and from v0 to v1 upwards. */
export interface Mark extends Rect {
  nx: number;
  nz: number;
  /** Distance of the plane from the origin. */
  out: number;
  form: 0 | 1;
  leaves: readonly [number, number, number];
}

const kindOf = (kinds: Kind[], r: number, g: number, b: number): number => kinds.findIndex(({ colour: c }) => Math.abs(c[0] - r) < 2 && Math.abs(c[1] - g) < 2 && Math.abs(c[2] - b) < 2);

/** Takes the shapes of stains out of the models below `root` and says where they were. Those side by side become one. */
export function takeStains(root: Object3D): Mark[] {
  root.updateMatrixWorld(true);
  const found: (Mark & { plane: string })[] = [];
  root.traverse((o) => {
    if (!isMesh(o) || !o.geometry.index) return;
    const kinds = KINDS[materialsOf(o)[0].name.split('-')[0] as 'stucco'] as Kind[] | undefined;
    const colour = o.geometry.getAttribute('color') as BufferAttribute | undefined;
    if (kinds && colour) found.push(...stainsOf(o, kinds, colour));
  });
  const planes = new Map<string, (typeof found)[number][]>();
  for (const f of found) planes.set(f.plane, [...(planes.get(f.plane) ?? []), f]);
  const marks: Mark[] = [];
  for (const list of planes.values()) {
    const groups = new Map<number, Mark>();
    joinRects(list, 0.06).forEach((g, i) => {
      const { plane: _, ...one } = list[i];
      const all = groups.get(g);
      if (!all) groups.set(g, one);
      else Object.assign(all, { u0: Math.min(all.u0, one.u0), u1: Math.max(all.u1, one.u1), v0: Math.min(all.v0, one.v0), v1: Math.max(all.v1, one.v1), out: Math.max(all.out, one.out), leaves: all.leaves.map((v, k) => Math.min(v, one.leaves[k])) });
    });
    marks.push(...groups.values());
  }
  return marks;
}

function stainsOf(mesh: Mesh, kinds: Kind[], colour: BufferAttribute): (Mark & { plane: string })[] {
  const index = mesh.geometry.index!;
  const of = new Int8Array(colour.count);
  let any = false;
  for (let i = 0; i < colour.count; i++) {
    of[i] = kindOf(kinds, colour.getX(i) * 255, colour.getY(i) * 255, colour.getZ(i) * 255);
    if (of[i] >= 0) any = true;
  }
  if (!any) return [];
  const parent = new Map<number, number>();
  const find = (i: number): number => {
    let k = i;
    while (parent.has(k) && parent.get(k) !== k) k = parent.get(k)!;
    parent.set(i, k);
    return k;
  };
  const triangles: number[] = [];
  for (let i = 0; i < index.count; i += 3) {
    const a = index.getX(i);
    if (of[a] < 0) continue;
    triangles.push(i);
    parent.set(find(index.getX(i + 1)), find(a));
    parent.set(find(index.getX(i + 2)), find(a));
  }
  const position = mesh.geometry.getAttribute('position');
  const point = (i: number): Vector3 => new Vector3().fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld);
  const shapes = new Map<number, { normal: Vector3; points: Vector3[]; triangles: number[]; kind: Kind }>();
  for (const i of triangles) {
    const at = [0, 1, 2].map((k) => index.getX(i + k));
    const [a, b, c] = at.map(point);
    const key = find(at[0]);
    const shape = shapes.get(key) ?? { normal: new Vector3(), points: [], triangles: [], kind: kinds[of[at[0]]] };
    shapes.set(key, shape);
    shape.normal.add(b.clone().sub(a).cross(c.clone().sub(a)));
    shape.points.push(a, b, c);
    shape.triangles.push(i);
  }
  const gone = new Set<number>();
  const out: (Mark & { plane: string })[] = [];
  for (const { normal, points, triangles: own, kind } of shapes.values()) {
    normal.normalize();
    const flat = Math.hypot(normal.x, normal.z);
    if (flat < 0.9) continue;
    const [nx, nz] = [normal.x / flat, normal.z / flat];
    const r: Rect = { u0: Infinity, u1: -Infinity, v0: Infinity, v1: -Infinity };
    let far = -Infinity;
    for (const p of points) {
      const u = -nz * p.x + nx * p.z;
      Object.assign(r, { u0: Math.min(r.u0, u), u1: Math.max(r.u1, u), v0: Math.min(r.v0, p.y), v1: Math.max(r.v1, p.y) });
      far = Math.max(far, nx * p.x + nz * p.z);
    }
    if (kind.leaves && Math.max(r.u1 - r.u0, r.v1 - r.v0) > LARGEST) continue;
    own.forEach((i) => gone.add(i));
    if (kind.leaves) out.push({ ...r, nx, nz, out: far, form: kind.form, leaves: kind.leaves, plane: [Math.round(Math.atan2(nx, nz) * 28), Math.round(far / 0.05), kind.form].join('|') });
  }
  if (gone.size > 0) {
    const rest: number[] = [];
    for (let i = 0; i < index.count; i += 3) if (!gone.has(i)) rest.push(index.getX(i), index.getX(i + 1), index.getX(i + 2));
    mesh.geometry.setIndex(new Uint32BufferAttribute(rest, 1));
  }
  return out;
}

const VERTEX = /* glsl */ `
attribute vec4 aRect; // u0, u1, v0, v1
attribute vec4 aPlane; // nx, nz, distance, form
attribute vec3 aLeaves;
varying vec2 vAt; // metres in the plane
varying vec4 vRect;
varying vec4 vLeaves; // and the form
varying float vFar;
void main() {
  vRect = aRect;
  vec2 size = vec2( aRect.y - aRect.x, aRect.w - aRect.z );
  // Room for soft edges.
  // On the narrow front of a ledge a cushion has to end with the ledge.
  vec2 more = aPlane.w > 0.5 ? vec2( 0.10 + size.x * 0.25, size.y < 0.14 ? 0.0 : 0.05 + size.y * 0.5 ) : vec2( 0.05 + size.x * 0.12, 0.02 );
  vec2 at = position.xy + 0.5;
  vAt = vec2( mix( aRect.x - more.x, aRect.y + more.x, at.x ), mix( aRect.z - more.y * ( aPlane.w > 0.5 ? 0.0 : 5.0 ), aRect.w + ( aPlane.w > 0.5 ? more.y : 0.0 ), at.y ) );
  vLeaves = vec4( aLeaves, aPlane.w );
  // A few millimetres in front: the files round every place to about that much.
  vec3 place = vec3( aPlane.x, 0.0, aPlane.y ) * ( aPlane.z + 0.012 ) + vec3( - aPlane.y, 0.0, aPlane.x ) * vAt.x;
  place.y = vAt.y;
  vec4 seen = viewMatrix * vec4( place, 1.0 );
  vFar = - seen.z;
  gl_Position = projectionMatrix * seen;
}
`;
const FRAGMENT = /* glsl */ `
uniform sampler2D uNoise;
varying vec2 vAt;
varying vec4 vRect;
varying vec4 vLeaves;
varying float vFar;
void main() {
  vec2 size = vec2( vRect.y - vRect.x, vRect.w - vRect.z ), middle = vec2( vRect.x + vRect.y, vRect.z + vRect.w ) * 0.5;
  float dark;
  if ( vLeaves.w > 0.5 ) {
    // Mould: thickest where the water lands, ragged all round.
    vec4 n = texture2D( uNoise, vAt * 1.9 ) - 0.5;
    float ragged = ( n.r + n.g * 0.6 ) * 0.9;
    bool front = size.y < 0.14; // of a ledge, where it hangs from the upper edge
    vec2 q = vec2( vAt.x - middle.x, front ? vRect.w - vAt.y : vAt.y - vRect.z ) / vec2( size.x * 0.5 + 0.08, size.y + 0.05 );
    dark = 1.0 - smoothstep( 0.25, 1.0, length( q ) + ragged * 0.75 );
    dark *= 0.75 + 0.5 * n.b;
  } else {
    // Runs: each column of the noise ends somewhere else, thin ones start where wide ones have dried up.
    vec4 wide = texture2D( uNoise, vec2( vAt.x * 0.9, vAt.y * 0.03 + vRect.x ) ) - 0.5;
    vec4 thin = texture2D( uNoise, vec2( vAt.x * 3.7, vAt.y * 0.10 + vRect.z ) ) - 0.5;
    float across = abs( vAt.x - middle.x ) / ( size.x * 0.5 + 0.04 );
    float down = ( vRect.w - vAt.y ) / size.y;
    float reach = clamp( 0.8 + wide.r * 1.1 + thin.g * 0.9 - 0.35 * across * across, 0.15, 1.05 );
    dark = ( 1.0 - smoothstep( 0.55, 1.05, across ) ) * ( 1.0 - smoothstep( reach * 0.25, reach, down ) ) * smoothstep( 0.0, 0.03, down + 0.012 );
    dark *= size.x < 0.12 ? 0.9 : smoothstep( -0.30, 0.30, thin.r * 0.9 + wide.g * 0.5 );
  }
  dark = clamp( dark, 0.0, 1.0 ) * exp( - vFar * 0.004 );
  gl_FragColor = vec4( mix( vec3( 1.0 ), vLeaves.rgb, dark ), 1.0 );
}
`;

/** Draws marks in one call. They multiply what lies under them. Null without any. */
export function drawMarks(marks: Mark[], noise: Texture): Mesh | null {
  if (marks.length === 0) return null;
  const plane = new PlaneGeometry(1, 1);
  const geometry = new InstancedBufferGeometry().setIndex(plane.index).setAttribute('position', plane.getAttribute('position')) as InstancedBufferGeometry;
  geometry.instanceCount = marks.length;
  const floats = (size: number, of: (m: Mark) => readonly number[]): InstancedBufferAttribute => new InstancedBufferAttribute(Float32Array.from(marks.flatMap(of)), size);
  geometry.setAttribute('aRect', floats(4, (m) => [m.u0, m.u1, m.v0, m.v1]));
  geometry.setAttribute('aPlane', floats(4, (m) => [m.nx, m.nz, m.out, m.form]));
  geometry.setAttribute('aLeaves', floats(3, (m) => m.leaves));
  // Seen from outside the axis along the wall runs to the left, see windows.ts, so the front of a mark is the back of its plane.
  const material = new ShaderMaterial({
    name: 'wall-marks', uniforms: { uNoise: { value: noise } }, vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, depthWrite: false, side: BackSide, toneMapped: false,
    // What is there times the mark. The second channel, which tells the mirror pass about gloss, stays.
    blending: CustomBlending, blendSrc: ZeroFactor, blendDst: SrcColorFactor, blendSrcAlpha: ZeroFactor, blendDstAlpha: OneFactor,
    polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4,
  });
  const mesh = new Mesh(geometry, material);
  mesh.name = 'wall-marks';
  mesh.frustumCulled = false;
  mesh.renderOrder = -1; // Before panes and leaves that one looks through.
  return mesh;
}

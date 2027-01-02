import { type BufferGeometry } from 'three';

/*
 * Eyes that live, for every head of blender/photo_faces.py. All those heads carry the same two balls, and every ball reads the same round
 * part of the picture: the distance from its middle is the angle on the ball. So the graphics card knows for every pixel where on the eye
 * it is, and draws iris, pupil, white, tears and the shade of the lids by itself. That stays sharp however small the picture of the head
 * is, costs no download and no processor time, and the painted eye (with its white ring) is no longer seen.
 *
 * Ways are measured in radii of the ball, in a frame that looks along the middle of the painted eye: x to the person's left, y up, z out.
 */

/** Middle of the eye in the picture, and how much of the picture one radian on the ball takes. */
const AT = 'vec2( 0.2647, 0.9307 )';
const TURN = '0.0430';
/** The middles look this far outwards (sine and cosine). */
const OUTWARDS = 'vec2( 0.125, 0.99216 )';

/** Where the edge of the upper lid lies above the middle of the eye, if nobody measured it. */
export const LID = 0.15;

/**
 * Measures how far a head has its eyes open: looks onto the ball from the front and goes up until skin covers it. Once for each head; the
 * lids of one person hang lower than those of another, and their shade has to begin where they end.
 */
export function lidOf(geometry: BufferGeometry): number {
  const known = geometry.userData.lid as number | undefined;
  if (known !== undefined) return known;
  let lid = LID;
  const { position, uv } = geometry.attributes;
  const index = geometry.index;
  if (position && uv && index) {
    const ball = (i: number): boolean => Math.hypot(uv.getX(i) - 0.2647, uv.getY(i) - 0.9307) < 0.0605;
    const low = [Infinity, Infinity, Infinity];
    const high = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < position.count; i++) {
      // Only the front half of the left ball: its rim gives the height and the width.
      if (position.getX(i) < 0.01 || position.getZ(i) < 0.08 || Math.hypot(uv.getX(i) - 0.2647, uv.getY(i) - 0.9307) > 0.0605) continue;
      const p = [position.getX(i), position.getY(i), position.getZ(i)];
      for (let k = 0; k < 3; k++) [low[k], high[k]] = [Math.min(low[k], p[k]), Math.max(high[k], p[k])];
    }
    const radius = (high[1] - low[1]) / 2;
    if (radius > 0.01 && radius < 0.022) {
      const [x, y] = [(low[0] + high[0]) / 2, (low[1] + high[1]) / 2];
      const front = high[2];
      let edge = Infinity;
      for (let t = 0; t < index.count; t += 3) {
        const [a, b, c] = [index.getX(t), index.getX(t + 1), index.getX(t + 2)];
        if (ball(a) || ball(b) || ball(c) || Math.min(position.getZ(a), position.getZ(b), position.getZ(c)) < front - radius) continue;
        // Where the upright line through the middle of the eye cuts the sides of this triangle.
        for (const [i, j] of [[a, b], [b, c], [c, a]]) {
          const [from, to] = [position.getX(i) - x, position.getX(j) - x];
          if (from * to > 0 || from === to) continue;
          const k = from / (from - to);
          const up = (position.getY(i) + (position.getY(j) - position.getY(i)) * k - y) / radius;
          const out = position.getZ(i) + (position.getZ(j) - position.getZ(i)) * k;
          if (up > -0.12 && up < edge && out > front - radius * 0.25) edge = up;
        }
      }
      if (edge < 0.4) lid = edge;
    }
  }
  geometry.userData.lid = lid;
  return lid;
}

/** How high the upper lid of somebody who is awake lies. */
const AWAKE = 0.225;
/** Heads with heavier lids than that looked half asleep. This share of the way of a blink lifts them, a millimetre or two. */
export const widen = (lid: number): number => Math.min(0.28, Math.max(0, (AWAKE - lid) / 0.43));

/** Goes before the other declarations of the vertex shader of a face. Needs faceHash(). */
export const EYE_VERTEX_PARS = /* glsl */ `
varying vec4 vGaze; // turned to the left, up, lid, side
varying vec4 vEyeX; // last: how much of the lid's way a place on the lid goes, while it goes
varying vec3 vEyeY;
uniform float uEyeWiden;
/** Where the lid is for an eye that looks up or down by \`y\`, and for a blink. */
float eyeLid( float y, float blink ) { return mix( ( y < 0.0 ? - y * 1.25 : - y * 1.1 ) - uEyeWiden, 1.07, blink ); }
/** Shut in 80 ms, open again in 170. Some blinks come in pairs, and some lids go only half the way. */
float eyeShut( float at ) { return smoothstep( 0.0, 0.08, at ) * ( 1.0 - smoothstep( 0.11, 0.28, at ) ); }
float faceBlink( float seed, float t ) {
  float span = 2.4 + 2.6 * faceHash( seed + 0.7 ), n = floor( t / span + seed ), at = fract( t / span + seed ) * span - span * 0.7 * faceHash( n + seed * 31.0 );
  float kind = faceHash( n * 1.7 + seed );
  return max( eyeShut( at ) * ( kind > 0.80 ? 0.50 : 1.0 ), step( kind, 0.14 ) * eyeShut( at - 0.36 ) );
}
/** Where an eye rests while nobody is looked at: a jump, then still. To the left and up, in radians. */
vec2 eyeWander( float n, float seed ) {
  vec2 to = vec2( faceHash( n + seed ), faceHash( n + seed + 5.0 ) ) - 0.5;
  return vec2( to.x * 0.46, to.y * 0.20 - 0.05 ) * step( 0.3, faceHash( n * 3.0 + seed ) );
}
/** The ways of an eye, for a place on the head whose x, y and z axes are \`turn\` in the world. */
vec3 eyeLook( mat3 turn, vec3 eye, float side, float seed, float t, float talks ) {
  // People look at somebody for a few seconds, then away. Who talks looks away more.
  float span = 2.3 + 2.2 * faceHash( seed + 1.9 ), beat = t / span + seed * 7.0, n = floor( beat ), since = ( beat - n ) * span;
  vec3 to = ( cameraPosition - eye ) * turn;
  float far = length( to );
  vec2 you = vec2( atan( to.x, to.z ), atan( to.y, length( to.xz ) ) );
  float can = step( 0.0, to.z ) * ( 1.0 - smoothstep( 0.40, 0.56, abs( you.x ) ) ) * ( 1.0 - smoothstep( 0.30, 0.42, abs( you.y ) ) ) * ( 1.0 - smoothstep( 7.0, 10.0, far ) );
  float often = mix( 0.90, 0.70, smoothstep( 2.0, 4.5, far ) ) - 0.20 * talks;
  float now = step( faceHash( n * 2.3 + seed + 8.0 ), often ), past = step( faceHash( ( n - 1.0 ) * 2.3 + seed + 8.0 ), often );
  float jump = smoothstep( 0.0, 0.055, since );
  // Even a steady look moves a little: from one eye of the other to the mouth and back, two or three times a second.
  float m = floor( t * 2.3 + seed * 3.0 );
  vec2 tiny = ( vec2( faceHash( m + seed + 2.0 ), faceHash( m + seed + 4.0 ) ) - 0.5 ) * vec2( 0.030, 0.022 );
  float w = floor( t * 0.9 + seed * 5.0 );
  vec2 idle = mix( eyeWander( w - 1.0, seed ), eyeWander( w, seed ), smoothstep( 0.0, 0.06, fract( t * 0.9 + seed * 5.0 ) / 0.9 ) );
  vec2 look = mix( idle, you, mix( past, now, jump ) * can ) + tiny;
  // A long jump of the eyes often brings a blink along.
  float along = abs( now - past ) * can * step( faceHash( n + seed + 6.0 ), 0.55 ) * eyeShut( since + 0.02 );
  look = clamp( look, vec2( -0.56, -0.40 ), vec2( 0.56, 0.32 ) );
  // The painted middle looks outwards already. These balls are larger than real ones, so straight ahead would look like a squint: only part of
  // it is taken back. It also lies a little high between the lids, and who looks up lifts the head more than the eyes.
  return vec3( look.x - side * 0.075, look.y * ( look.y > 0.0 ? 0.5 : 1.0 ) - 0.06, max( faceBlink( seed, t ), along ) );
}
`;

/**
 * For the start of <begin_vertex>, where \`seed\` and \`t\` are known. Gives \`lid\`. Works for somebody with bones of their own and, where
 * pose-atlas.ts has its say, for everybody in a crowd.
 */
export const eyeVertex = (talks: string): string => /* glsl */ `
  float lid = 0.0;
  #ifdef USE_MAP
  {
    bool eyeBallHere = length( vMapUv - ${AT} ) < 0.0605;
    vGaze = vec4( 0.0, 0.0, 0.0, 1.0 );
    vEyeX = vec4( 1.0, 0.0, 0.0, 0.0 );
    vEyeY = vec3( 0.0, 1.0, 0.0 );
    // Only lids and balls need to know: the rest of the head is spared the work.
    if ( eyeBallHere || _face_a.x != 0.0 || _face_a.y != 0.0 ) {
      float side = position.x < 0.0 ? -1.0 : 1.0;
      #if defined( CROWD_POSES )
        mat4 eyePlace = modelMatrix * instanceMatrix * pose;
        vec3 eyeAt = ( eyePlace * vec4( mannerSpin * ( position - normal * 0.0165 ) + mannerMove, 1.0 ) ).xyz;
        mat3 eyeTurn = mat3( eyePlace ) * mannerSpin;
      #elif defined( USE_SKINNING )
        mat4 eyePlace = modelMatrix * skinMatrix; // <skinnormal_vertex> put both bind matrices into it already
        vec3 eyeAt = ( eyePlace * vec4( position - normal * 0.0165, 1.0 ) ).xyz;
        mat3 eyeTurn = mat3( eyePlace );
      #else
        vec3 eyeAt = ( modelMatrix * vec4( position - normal * 0.0165, 1.0 ) ).xyz;
        mat3 eyeTurn = mat3( modelMatrix );
      #endif
      eyeTurn = mat3( normalize( eyeTurn[ 0 ] ), normalize( eyeTurn[ 1 ] ), normalize( eyeTurn[ 2 ] ) );
      vec3 eyeWays = eyeLook( eyeTurn, eyeAt, side, seed, t, ${talks} );
      // The upper lid goes with the eye, down further than up.
      lid = eyeLid( eyeWays.y, eyeWays.z );
      vGaze = vec4( eyeWays.xy, lid, side );
      const vec2 outwards = ${OUTWARDS};
      vEyeX = vec4( ( viewMatrix * vec4( eyeTurn * vec3( outwards.y, 0.0, - side * outwards.x ), 0.0 ) ).xyz, eyeBallHere ? 0.0 : clamp( - _face_a.x / 0.32, 0.0, 1.0 ) );
      vEyeY = ( viewMatrix * vec4( eyeTurn[ 1 ], 0.0 ) ).xyz;
    }
  }
  #endif`;

/** Declarations for the fragment shader of a face. Needs skinGrain(). */
export const EYE_FRAGMENT_PARS = /* glsl */ `
varying vec4 vGaze;
varying vec4 vEyeX; // last: how much of the lid's way a place on the lid goes, while it goes
varying vec3 vEyeY;
uniform float uEyeLid;
bool eyeHere = false;
mat3 eyeFrame = mat3( 1.0 ); // from the frame of the eye to that of the camera
vec3 eyeDot = vec3( 0.0, 0.0, 1.0 ); // this place on the ball
vec3 eyeShine = vec3( 0.0, 0.0, 1.0 ); // which way the tears on it face
vec3 eyeDeep = vec3( 0.0, 0.0, 1.0 ); // which way what lies below them faces
float eyeTop = 0.0, eyeLow = 0.0, eyeOpen = 1.0, eyeIris = 0.0, eyeMoist = 0.0, eyeShut = 0.0;
/** How much of what comes from that side gets past lids, lashes and brow. */
float eyeSees( vec3 from, float soft, float lift ) {
  float up = from.y / max( from.z, 0.05 );
  float above = min( max( eyeTop - eyeDot.y, 0.0 ) / 0.13 + lift, 1.9 ), below = max( eyeDot.y - eyeLow, 0.0 ) / 0.07 + 0.25;
  return ( 1.0 - smoothstep( above - soft, above + soft, up ) ) * ( 1.0 - smoothstep( below - soft, below + soft, - up ) ) * smoothstep( 0.05, 0.30, from.z );
}
`;

/** In place of <map_fragment>, after the picture was read: the colour of the eye. */
export const EYE_COLOUR = /* glsl */ `
#ifdef USE_MAP
{
  vec2 eyeAt = ( vMapUv - ${AT} ) / ${TURN};
  float eyeBend = length( eyeAt );
  if ( eyeBend < 0.0605 / ${TURN} ) {
    eyeHere = true;
    eyeFrame[ 0 ] = normalize( vEyeX.xyz );
    eyeFrame[ 1 ] = normalize( vEyeY );
    eyeFrame[ 2 ] = cross( eyeFrame[ 0 ], eyeFrame[ 1 ] );
    eyeDot = vec3( vec2( eyeAt.x, - eyeAt.y ) * ( sin( eyeBend ) / max( eyeBend, 1e-4 ) ), cos( eyeBend ) );
    // Into the frame of the eye that has turned.
    vec2 s = sin( vGaze.xy ), c = cos( vGaze.xy );
    mat3 turned = mat3( c.x, 0.0, - s.x, - s.x * s.y, c.y, - c.x * s.y, s.x * c.y, s.y, c.x * c.y );
    vec3 q = eyeDot * turned, see = ( normalize( vViewPosition ) * eyeFrame ) * turned;
    float fine = clamp( 0.7 * length( fwidth( q.xy ) ), 0.0, 0.3 );
    const float LIMBUS = 0.345;
    float rim = length( q.xy ) / LIMBUS, wide = fine / LIMBUS;

    // The edges of the lids, as they are on all heads: see ap.py in the notes of this part.
    float lidNow = vGaze.z;
    eyeTop = uEyeLid - 0.43 * lidNow - ( 0.42 - 0.62 * max( lidNow, 0.0 ) ) * eyeDot.x * eyeDot.x;
    eyeLow = -0.305 + 0.29 * eyeDot.x * eyeDot.x;

    // White: never white. Warm towards the corners, with a few fine veins, blueish next to the iris.
    float inner = - eyeDot.x * vGaze.w, corner = smoothstep( 0.30, 0.78, abs( eyeDot.x ) );
    vec3 white = mix( vec3( 0.31, 0.270, 0.238 ), vec3( 0.31, 0.190, 0.155 ), 0.65 * corner + 0.25 * smoothstep( 0.45, 0.75, inner ) );
    vec2 run = vec2( atan( q.y, abs( q.x ) + 0.02 ) * 5.0, rim * 1.6 );
    float vein = abs( skinGrain( run * vec2( 2.6, 1.0 ) + 3.0 * skinGrain( run * 1.7 + 4.0 * vGaze.w ) + 20.0 * vGaze.w + 40.0 ) - 0.5 );
    white *= 1.0 - vec3( 0.03, 0.20, 0.21 ) * ( 1.0 - smoothstep( 0.0, 0.075 + 2.0 * fine, vein ) ) * smoothstep( 1.05, 1.9, rim ) * ( 1.0 - smoothstep( 0.02, 0.10, fine ) );
    white *= 1.0 - 0.10 * ( skinGrain( q.xy * 9.0 + 7.0 ) - 0.5 );
    // Where an eye is a few pixels wide, white and iris must stay apart.
    white *= 1.0 + 0.30 * smoothstep( 0.05, 0.20, fine );

    // Iris: a disc behind the window of the eye. Light bends at the window, so the disc moves below it when the eye is seen from the side.
    vec3 bulge = normalize( vec3( q.xy, max( q.z - 0.58, 0.05 ) ) );
    vec3 into = refract( - see, bulge, 0.749 );
    float deep = ( sqrt( max( 1.0 - dot( q.xy, q.xy ), 0.0 ) ) + 0.045 * ( 1.0 - min( rim * rim, 1.0 ) ) ) - 0.885;
    vec2 disc = ( q.xy + into.xy * clamp( deep / max( - into.z, 0.35 ), 0.0, 0.3 ) ) / ( LIMBUS * 0.97 );
    float k = length( disc );
    vec2 ray = disc / max( k, 1e-3 );
    float near = 1.0 - smoothstep( 0.03, 0.11, wide );
    float fibre = mix( 0.5, skinGrain( ray * 13.0 + 31.0 ) * 0.6 + 0.4 * skinGrain( ray * 27.0 + vec2( k * 2.5, 9.0 ) + 50.0 ), near );
    vec3 iris = mix( vec3( 0.027, 0.0138, 0.0076 ), vec3( 0.0135, 0.0072, 0.0046 ), smoothstep( 0.38, 0.72, k + 0.14 * ( fibre - 0.5 ) ) );
    iris *= 0.45 + 1.1 * fibre;
    iris *= 1.0 - 0.72 * smoothstep( 0.70, 1.0, k ); // the dark ring around it
    iris *= 1.0 - 0.95 * ( 1.0 - smoothstep( 0.31 - wide, 0.35 + wide, k ) );
    eyeIris = 1.0 - smoothstep( 0.95 - 0.5 * wide, 1.09 + 0.8 * wide, rim );
    vec3 colour = mix( white * ( 1.0 - 0.42 * ( 1.0 - smoothstep( 1.0, 1.28, rim ) ) ), iris, eyeIris );

    // Little light reaches the ball below the lids and in the corners. The soft red corner next to the nose belongs to neither.
    float under = max( eyeTop - eyeDot.y, 0.0 ), over = max( eyeDot.y - eyeLow, 0.0 );
    eyeOpen = ( 1.0 - 0.72 * exp( - under / 0.085 ) ) * ( 1.0 - 0.38 * exp( - over / 0.045 ) ) * ( 1.0 - 0.50 * smoothstep( 0.42, 0.80, abs( eyeDot.x ) ) );
    diffuseColor.rgb = diffuse * colour;

    // Tears: the window stands out of the ball, and a seam of water lies along the lower lid.
    vec3 wet = normalize( mix( q, bulge, 1.0 - smoothstep( 0.80, 1.12, rim ) ) );
    wet = turned * wet;
    wet.y += 0.6 * ( 1.0 - smoothstep( 0.0, 0.045, over ) );
    eyeShine = normalize( wet );
    // The disc is a shallow bowl: light from the left falls on its right half.
    eyeDeep = normalize( mix( eyeDot, turned * vec3( - disc * 0.45, 1.0 ), eyeIris ) );
  } else if ( vMapUv.y > 0.25 && vMapUv.y < 0.30 && abs( vMapUv.x - 0.5 ) < 0.115 ) {
    // A lid that comes down pulls a narrow strip of the picture over the whole eye. What is stretched that far gets a skin of its own: the tone below
    // the eye, a little browner, darker towards both corners and in the fold above, and in the shade of the lashes along its edge.
    float way = clamp( vEyeX.w, 0.0, 1.0 ), down = smoothstep( 0.12, 0.45, vGaze.z ), pulled = smoothstep( 0.02, 0.30, way ) * down;
    if ( pulled > 0.0 ) {
      float level = log2( float( textureSize( map, 0 ).x ) ), across = ( abs( vMapUv.x - 0.5 ) - 0.0663 ) / 0.0345;
      vec3 bare = textureLod( map, vec2( 0.5 + sign( vMapUv.x - 0.5 ) * ( 0.0663 + 0.020 * across ), 0.3165 ), level - 6.0 ).rgb;
      bare = mix( bare, textureLod( map, vMapUv - vec2( 0.0, 0.0080 ), level - 7.0 ).rgb, 0.35 );
      bare *= vec3( 0.93, 0.865, 0.845 ) * ( 1.0 - 0.30 * smoothstep( 0.30, 1.0, abs( across ) ) ) * ( 1.0 - 0.34 * exp( - pow2( ( way - 0.10 ) / 0.11 ) ) );
      bare *= 1.0 - 0.18 * smoothstep( 0.62, 0.95, way ) + 0.05 * ( skinGrain( vec2( across * 30.0, way * 14.0 ) ) - 0.5 );
      // Its edge lies in the shade of the lashes, which are hairs of their own close by, see lashes.ts.
      bare *= 1.0 - vec3( 0.34, 0.40, 0.42 ) * smoothstep( 0.80, 1.0, way );
      diffuseColor.rgb = mix( diffuseColor.rgb, diffuse * bare, pulled );
    }
    eyeShut = 0.75 * pulled * ( 1.0 - smoothstep( 0.90, 0.98, way ) );
    // The edge of the lower lid is bare, moist and a little red.
    float along = abs( vMapUv.x - 0.5 ) - 0.0755;
    eyeMoist = ( 1.0 - smoothstep( 0.0007, 0.0016, abs( vMapUv.y - 0.2940 + 10.0 * along * along ) ) ) * ( 1.0 - smoothstep( 0.020, 0.030, abs( along ) ) );
    // Where the two lids meet is the dark line of a closed eye.
    diffuseColor.rgb *= mix( vec3( 1.0 ), mix( vec3( 1.12, 0.92, 0.90 ), vec3( 0.16, 0.12, 0.11 ), smoothstep( 0.72, 0.98, vGaze.z ) ), eyeMoist );
    eyeMoist *= 1.0 - smoothstep( 0.72, 0.98, vGaze.z );
    eyeFrame = mat3( normalize( vEyeX.xyz + vec3( 1e-4, 0.0, 0.0 ) ), normalize( vEyeY + vec3( 0.0, 1e-4, 0.0 ) ), vec3( 0.0 ) );
    eyeFrame[ 2 ] = normalize( cross( eyeFrame[ 0 ], eyeFrame[ 1 ] ) );
    // A lid that is down lies on the ball and is as round.
    vec2 on = vec2( vGaze.w * ( abs( vMapUv.x - 0.5 ) - 0.0663 ) / 0.0345, mix( 0.40, uEyeLid - 0.43 * vGaze.z, vEyeX.w ) );
    eyeShine = vec3( on, sqrt( max( 1.0 - dot( on, on ), 0.04 ) ) );
  }
}
#endif`;

/** After <roughnessmap_fragment>: as smooth as water, a little less where one pixel holds much of the ball. */
export const EYE_ROUGH = /* glsl */ `
if ( eyeShut > 0.0 ) roughnessFactor = mix( roughnessFactor, 0.56, eyeShut );
if ( eyeHere ) roughnessFactor = clamp( 0.07 + 0.9 * length( fwidth( eyeDot.xy ) ), 0.07, 0.23 );
roughnessFactor = mix( roughnessFactor, 0.25, eyeMoist );`;

/** After <normal_fragment_maps>. */
export const EYE_NORMAL = /* glsl */ `
if ( eyeHere ) normal = normalize( eyeFrame * eyeShine );
else if ( eyeShut > 0.0 ) {
  normal = normalize( mix( normal, eyeFrame * eyeShine, eyeShut ) );
  // The stretched lid's own shape faces anywhere, even the sun behind the head. Soft light has to go by the ball below it, too.
  skinSoft = normalize( mix( skinSoft, eyeFrame * eyeShine, smoothstep( 0.0, 0.2, eyeShut ) ) );
}`;

/** First thing in the light of sun and lamps: an eye goes its own way. */
export const EYE_DIRECT = /* glsl */ `
  if ( eyeHere ) {
    vec3 eyeFrom = directLight.direction * eyeFrame;
    float eyeLit = eyeSees( eyeFrom, 0.35, 0.15 ), eyeGlint = eyeSees( eyeFrom, 0.30, 1.25 );
    float eyeFacing = dot( eyeDeep, eyeFrom );
    // Light wanders on inside the white. Below the window it gathers on the far side of the iris.
    vec3 eyeWrap = mix( vec3( 0.30, 0.20, 0.17 ), vec3( 0.05 ), eyeIris );
    ReflectedLight eyeOwn = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
    RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, eyeOwn );
    reflectedLight.directDiffuse += directLight.color * saturate( ( eyeFacing + eyeWrap ) / ( ( 1.0 + eyeWrap ) * ( 1.0 + eyeWrap ) ) ) * BRDF_Lambert( material.diffuseColor ) * ( 0.16 + 0.84 * eyeLit ) * mix( 1.0, eyeOpen, 0.55 ) * ( 1.0 + 0.9 * eyeIris );
    reflectedLight.directSpecular += min( eyeOwn.directSpecular, vec3( mix( 0.7, 9.0, eyeIris ) ) ) * ( 0.15 + 0.85 * eyeGlint );
    return;
  }`;

/** After <aomap_fragment>: what the sky gives. */
export const EYE_SKY = /* glsl */ `
if ( eyeHere ) {
  vec3 eyeBack = reflect( - normalize( vViewPosition ), normal ) * eyeFrame;
  // Brown stays brown below a blue sky, and the white is as dark as the face around it: both lie behind lids and brow.
  reflectedLight.indirectDiffuse = skinSky( reflectedLight.indirectDiffuse, diffuseColor.rgb ) * eyeOpen * mix( 0.66, 1.15, eyeIris );
  reflectedLight.indirectSpecular = mix( reflectedLight.indirectSpecular, vec3( dot( reflectedLight.indirectSpecular, vec3( 0.2126, 0.7152, 0.0722 ) ) ), 0.70 );
  reflectedLight.indirectSpecular *= ( 0.10 + 0.90 * eyeSees( eyeBack, 0.22, mix( 0.30, 0.62, eyeIris ) ) ) * mix( 0.8, mix( 0.45, 1.25, smoothstep( 0.16, 0.34, eyeBack.y ) ), eyeIris ); // the sky stands in the window, the ground hardly
}`;

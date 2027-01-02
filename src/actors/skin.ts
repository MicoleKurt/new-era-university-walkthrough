import { DataTexture, LinearFilter, LinearMipmapLinearFilter, type Material, NoColorSpace, RepeatWrapping, RGBAFormat, type WebGLProgramParametersWithUniforms } from 'three';

/*
 * Skin, the same for faces, necks, arms and hands. One small picture that is worked out at the start holds pores and fine lines. It is read twice at most: wide,
 * for the blotches that one sees from three metres, and close, for pores that are larger than a pixel. Where a face is which comes from the
 * place in its picture, because all heads are laid out alike. Light goes into skin and comes out a little further on, red furthest: edges of
 * shadows are warm, an ear glows with the sun behind it, and hollows are red-brown instead of grey.
 */

/** 1: pores close by, and a film of oil with a shine of its own. 0: only the blotches, for weak devices. Changes without building a shader anew. */
export const skinFine = { value: 1 };

const SIZE = 256;
/** Width of the picture on the skin in metres, close and wide. */
const CLOSE = 0.042;
const WIDE = 0.17;

/** R: pores. G: lines that run down, as on lips. B: lines that run across, as on a forehead. A: blotches of all sizes. 0.5 is plain skin. */
function picture(): DataTexture {
  const cell = (x: number, y: number, n: number, s: number): number => {
    const v = Math.sin((((x % n) + n) % n) * 127.1 + (((y % n) + n) % n) * 311.7 + s * 74.7) * 43758.5453;
    return v - Math.floor(v);
  };
  const noise = (u: number, v: number, nx: number, ny: number, s: number): number => {
    const [x, y] = [u * nx, v * ny];
    const [i, j] = [Math.floor(x), Math.floor(y)];
    const [f, g] = [x - i, y - j].map((t) => t * t * (3 - 2 * t));
    const n = (a: number, b: number): number => {
      const w = Math.sin((((a % nx) + nx) % nx) * 127.1 + (((b % ny) + ny) % ny) * 311.7 + s * 74.7) * 43758.5453;
      return w - Math.floor(w);
    };
    return (n(i, j) * (1 - f) + n(i + 1, j) * f) * (1 - g) + (n(i, j + 1) * (1 - f) + n(i + 1, j + 1) * f) * g;
  };
  const data = new Uint8Array(SIZE * SIZE * 4);
  const PORES = 34;
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      const [u, v] = [x / SIZE, y / SIZE];
      // The nearest and the second nearest of scattered points: a pit at each, and shallow furrows half way between them.
      const [px, py] = [u * PORES, v * PORES];
      let first = 9;
      let second = 9;
      let deep = 0;
      for (let j = -1; j <= 1; j++) {
        for (let i = -1; i <= 1; i++) {
          const [cx, cy] = [Math.floor(px) + i, Math.floor(py) + j];
          const d = Math.hypot(cx + 0.15 + 0.7 * cell(cx, cy, PORES, 1) - px, cy + 0.15 + 0.7 * cell(cx, cy, PORES, 2) - py);
          if (d < first) {
            second = first;
            first = d;
            deep = cell(cx, cy, PORES, 3);
          } else if (d < second) second = d;
        }
      }
      const pit = Math.exp(-((first / 0.24) ** 2)) * (0.25 + 0.75 * deep * deep);
      const furrow = Math.exp(-(((second - first) / 0.1) ** 2));
      const pores = 0.60 - 0.52 * pit - 0.13 * furrow + 0.12 * (noise(u, v, 90, 90, 4) - 0.5);
      const line = (a: number, b: number, s: number): number => {
        const bent = a + 0.03 * (noise(a, b, 5, 6, s) - 0.5);
        const n = 0.6 * noise(bent, b, 26, 5, s + 1) + 0.4 * noise(bent, b, 54, 9, s + 2);
        return Math.min(1, Math.max(0, (n - 0.2) * 1.7));
      };
      const blotch = 0.28 * noise(u, v, 4, 4, 11) + 0.24 * noise(u, v, 9, 9, 12) + 0.24 * noise(u, v, 23, 23, 13) + 0.24 * noise(u, v, 53, 53, 14);
      [pores, line(u, v, 5), line(v, u, 8), (blotch - 0.5) * 2.1 + 0.5].forEach((n, k) => (data[(y * SIZE + x) * 4 + k] = Math.round(Math.min(1, Math.max(0, n)) * 255)));
    }
  }
  const t = new DataTexture(data, SIZE, SIZE, RGBAFormat);
  t.name = 'skin-detail';
  t.colorSpace = NoColorSpace;
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}
const detail = { value: null as DataTexture | null };
/** The picture and the switch, for a shader that uses SKIN_PARS. */
export const skinUniforms = (): Record<string, { value: unknown }> => {
  detail.value ??= picture();
  return { tSkin: detail, uSkinFine: skinFine };
};

export const SKIN_PARS = /* glsl */ `
uniform sampler2D tSkin;
#define SKIN_COVER
uniform float uSkinFine;
/** 1 in a room or deep below a roof, 0 under the open sky. Set where the light of the place is known, see baked-light.ts. */
float skinCover = 0.0;
/** What blood added to the paint. */
vec3 skinFlush = vec3( 1.0 );
/** How far the skin faces the camera. */
float skinAhead = 1.0;
/** 1 where the sun stands behind the person: the camera opens up for the face. Set by the light of the sun. */
float skinBehind = 0.0;
/** 1 when there is no sun in the sky: lamps are yellow, and a camera at night shows neither that nor the red of cheeks in full. */
float skinNight = 0.0;
/** To which side of the camera the sun is. Nothing if there is none. */
vec3 skinSun = vec3( 0.0 );
/** Oil lies in patches, so a shine is never one clean streak. */
float skinGloss = 1.0;
/** How far this point is skin, how oily, how thin (ears, the wings of a nose), lips, pores, and the height of the skin in metres. */
float skinShare = 0.0, skinOil = 0.0, skinThin = 0.0, lipShare = 0.0, skinPit = 0.0, skinHeight = 0.0;
/** The shape without pores and folds. Red light comes out so far from where it went in that it knows only this one. */
vec3 skinSoft = vec3( 0.0, 0.0, 1.0 );
/** Paints skin. \`at\`: place on the skin in metres. \`zone\`: oil, blood, size of the pores, lines of a forehead. Needs the width of a pixel from outside, where no branch is. */
vec3 skinPaint( vec3 paint, vec2 at, vec2 dx, vec2 dy, vec4 zone, inout float rough ) {
  // In the sun a phone shows skin a little paler than its paint.
  paint = mix( vec3( dot( paint, vec3( 0.2126, 0.7152, 0.0722 ) ) ), paint, 0.90 ) * 0.95;
  // The sun burns fair skin out long before it does so in a photograph.
  float seen = dot( paint, vec3( 0.2126, 0.7152, 0.0722 ) );
  paint *= 1.0 - 0.28 * smoothstep( 0.18, 0.40, seen );
  // The photographs hold grey and olive patches around the mouth and along the jaw, which shade turns to mud. Skin is never paler in colour than this.
  float redness = paint.r / max( seen, 0.004 );
  paint = mix( paint, dot( paint, vec3( 0.2126, 0.7152, 0.0722 ) ) * vec3( 1.50, 0.895, 0.57 ), 0.80 * ( 1.0 - smoothstep( 1.34, 1.56, redness ) ) * ( 1.0 - lipShare ) );
  float pixel = max( length( dx ), length( dy ) );
  float wide = 1.0 - smoothstep( 0.004, 0.012, pixel );
  if ( wide <= 0.0 ) return paint;
  vec4 far = textureLod( tSkin, at / ${WIDE}, log2( pixel * ${(SIZE / WIDE).toFixed(1)} ) - 0.5 ) - vec4( 0.5 );
  float blood = far.a * ( 0.75 + zone.y ) * ( 1.0 - 0.5 * lipShare ), spots = far.r * ( 1.0 - lipShare ) * clamp( 0.55 + 2.2 * far.a, 0.15, 1.2 );
  // Blood takes green and blue out of the light, hardly any red. Spots are the brown of the skin itself.
  skinFlush *= 1.0 + wide * vec3( 0.060, -0.190, -0.165 ) * blood;
  paint *= 1.0 + wide * ( vec3( 0.060, -0.190, -0.165 ) * blood + vec3( 0.24, 0.31, 0.33 ) * spots + 0.19 * far.a );
  rough += wide * 0.17 * far.a;
  skinGloss = 1.0 + wide * ( 1.1 * far.a + 0.8 * far.r );
  skinHeight = wide * ( 0.00020 * spots + 0.00022 * far.a );
  float close = uSkinFine * ( 1.0 - smoothstep( 0.0006, 0.0013, pixel ) );
  if ( close > 0.0 ) {
    vec4 fine = textureLod( tSkin, at / ${CLOSE}, log2( pixel * ${(SIZE / CLOSE).toFixed(1)} ) - 0.5 ) - vec4( 0.5 );
    float pores = fine.r * zone.z * ( 1.0 - lipShare );
    skinPit = close * max( - pores, 0.0 );
    skinHeight += close * ( 0.00018 * pores + 0.00008 * fine.b * zone.w + 0.00022 * fine.g * lipShare );
    paint *= 1.0 + close * ( vec3( 0.17, 0.22, 0.235 ) * pores + 0.20 * fine.g * lipShare );
    rough += close * ( 0.10 * fine.a - 0.30 * pores );
  }
  return paint;
}
/** Bends the normal by skinHeight. */
vec3 skinBend( vec3 normal, vec3 place ) {
  skinAhead = max( dot( skinSoft, normalize( - place ) ), 0.0 );
  vec3 x = dFdx( place ), y = dFdy( place ), a = cross( y, normal ), b = cross( normal, x );
  float det = dot( x, a );
  vec3 slope = sign( det ) * ( dFdx( skinHeight ) * a + dFdy( skinHeight ) * b );
  return normalize( abs( det ) * normal + slope );
}
/** Light from the sky, as a camera that is set for faces shows it on skin: a part of its blue goes, and hollows get what comes back from the skin around them. */
vec3 skinSky( vec3 lit, vec3 paint ) {
  // A phone that sees a face in a room or in the shade sets itself for the face. The light there comes from lamps, windows and the open side, so it has a
  // direction: brow, nose and chin shade what is below them. Red patches are a thing of the sun.
  float shaded = max( max( skinCover, skinBehind ), 0.8 * skinNight );
  paint /= mix( vec3( 1.0 ), skinFlush, 0.80 * shaded );
  // Soft light also shows less of the yellow and grey spots that a photograph of a face holds.
  paint = mix( paint, dot( paint, vec3( 0.2126, 0.7152, 0.0722 ) ) * vec3( 1.47, 0.900, 0.59 ), 0.55 * shaded * ( 1.0 - lipShare ) );
  float above = dot( skinSoft, viewMatrix[ 1 ].xyz );
  // Seen against the sun, the side of the face next to it gets more of the bright ground and the bright sky.
  float shape = 0.66 + 0.20 * max( above, -0.45 ) + 0.34 * skinAhead + 0.22 * dot( skinSoft, skinSun );
  float gain = mix( mix( 1.38, 2.25 * shape, skinBehind ), 2.70 * shape, skinCover );
  vec3 sky = lit / max( paint, vec3( 0.004 ) );
  // Whoever stands in the shade has the same skin as in the sun, a trace cooler. Light from leaves would make it olive.
  float bright = dot( sky, vec3( 0.2126, 0.7152, 0.0722 ) ), cold = smoothstep( 0.0, 0.35, ( sky.b - sky.r ) / max( bright, 1e-5 ) );
  float leafy = smoothstep( 0.0, 0.12, ( sky.g - 0.5 * ( sky.r + sky.b ) ) / max( bright, 1e-5 ) );
  // An evening sky is violet, which makes a face look ill.
  float violet = smoothstep( 0.0, 0.15, ( 0.5 * ( sky.r + sky.b ) - sky.g ) / max( bright, 1e-5 ) );
  sky = mix( sky, bright * mix( vec3( 1.05, 1.0, 0.93 ), vec3( 1.06, 0.995, 0.93 ), shaded ), 0.82 * max( max( max( cold, leafy ), violet ), 0.90 * skinCover ) );
  return paint * sky * gain;
}
`;

/** A place on the skin in metres, from one in the body at rest: from no side does it shrink to a line. Parts without a picture of their own need it. */
export const SKIN_AT = (p: string): string => `vec2( ${p}.x + 0.8 * ${p}.z, ${p}.y + 0.6 * ${p}.z )`;

/**
 * People leave a mark in the fourth channel of the scene, which nothing else of them needs: 0.988 on skin, 0.994 on cloth. Less than 0.98 would count as
 * gloss in render/layers.ts. The grade knows them by it.
 */
export const MARK = (skin: string): string => `#include <opaque_fragment>\ngl_FragColor.a = ${skin} ? 0.988 : 0.994;`;

/** Needs BRDF_GGX, so it goes behind lights_physical_pars_fragment. */
export const SKIN_DIRECT = /* glsl */ `
void skinDirect( const in IncidentLight directLight, const in vec3 normal, const in vec3 view, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  vec3 light = directLight.color, own = material.diffuseColor;
#if NUM_DIR_LIGHTS > 0
  // At the edge of a shadow there is light that went in next to it: most of the red, little of the blue.
  if ( dot( directLight.direction, directionalLights[ 0 ].direction ) > 0.99999 ) {
    float seen = clamp( light.g / max( directionalLights[ 0 ].color.g, 1e-4 ), 0.0, 1.0 );
    float day = smoothstep( 0.3, 1.2, directionalLights[ 0 ].color.r );
    skinNight = 1.0 - day;
    skinBehind = smoothstep( 0.05, 0.75, - directLight.direction.z ) * day;
    skinSun = vec3( directLight.direction.xy, 0.0 ) * day;
    if ( seen < 0.001 ) return;
    if ( seen < 0.995 ) light = directionalLights[ 0 ].color * vec3( seen * ( 1.42 - 0.42 * seen ), seen, seen * ( 0.88 + 0.12 * seen ) );
  } else {
    // Lamps: what they add to the red of nose and cheeks looked like sunburn next to a grey forehead.
    light = mix( light, dot( light, vec3( 0.2126, 0.7152, 0.0722 ) ) * vec3( 1.10, 1.0, 0.84 ), 0.45 );
    own /= mix( vec3( 1.0 ), skinFlush, 0.75 );
    own = mix( own, dot( own, vec3( 0.2126, 0.7152, 0.0722 ) ) * vec3( 1.47, 0.900, 0.59 ), 0.50 * ( 1.0 - lipShare ) );
  }
#endif
  float soft = dot( skinSoft, directLight.direction ), sharp = dot( normal, directLight.direction );
  vec3 facing = vec3( mix( soft, sharp, 0.20 ), mix( soft, sharp, 0.55 ), mix( soft, sharp, 0.85 ) ), spread = vec3( 0.22, 0.14, 0.10 ) * ( 1.0 + 0.3 * skinThin );
  vec3 paint = BRDF_Lambert( own );
  reflectedLight.directDiffuse += light * paint * 0.93 * saturate( ( facing + spread ) / ( ( 1.0 + spread ) * ( 1.0 + spread * 0.5 ) ) );
  // The sun behind an ear.
  reflectedLight.directDiffuse += light * paint * skinThin * saturate( 0.15 - soft ) * vec3( 0.26, 0.085, 0.04 );
  if ( sharp <= 0.0 ) return;
  // Dry skin shines hardly and broadly. Where there is oil on it a second, sharper shine lies over that, broken up by the pores.
  float pits = ( 1.0 - 1.7 * min( skinPit, 0.5 ) ) * clamp( skinGloss, 0.35, 1.5 );
  PhysicalMaterial film = material;
  film.roughness = clamp( material.roughness * mix( 1.12, 1.0, skinOil ), 0.05, 1.0 );
  vec3 shine = BRDF_GGX( directLight.direction, view, normal, film ) * ( 0.34 + 0.16 * skinOil - 0.12 * lipShare );
  if ( uSkinFine > 0.5 ) {
    film.roughness = material.roughness * 0.78;
    shine += BRDF_GGX( directLight.direction, view, normal, film ) * ( 0.02 + 0.09 * skinOil + 0.06 * lipShare );
  }
  reflectedLight.directSpecular += sharp * light * shine * pits;
}
`;

type Tone = [number, number, number];
/** What takes these parts of the two figures to the colour of the neck and the face above them. Measured in the pictures, see blender/photo_faces.py for the heads. */
const TONE: Record<string, Record<string, Tone>> = {
  student_m: { SKIN_BODY: [0.60, 0.66, 0.68], SKIN_HAND: [0.92, 0.92, 0.89] },
  student_f: { SKIN_BODY: [0.76, 0.81, 0.82], SKIN_HAND: [0.98, 0.95, 0.94] },
};
export const bareTone = (m: Material, file: string): Tone => TONE[file.replace('.glb', '')]?.[m.name] ?? [1, 1, 1];
/** Neck opening, arms and hands of the visitor's own figure, which are no part of the head. */
export const isBareSkin = (m: Material): boolean => /^SKIN_(BODY|HAND)$/.test(m.name);

/** Gives them the skin of the face. Their colour comes from `userData.tone`, see bareTone(). */
export function dressBareSkin(material: Material): void {
  const own = (material.userData as { tone?: Tone }).tone ?? [1, 1, 1];
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  const paint = { value: own };
  material.onBeforeCompile = (shader: WebGLProgramParametersWithUniforms, renderer) => {
    before.call(material, shader, renderer);
    Object.assign(shader.uniforms, skinUniforms(), { uSkinTone: paint });
    shader.vertexShader = `varying vec2 vSkinAt;\n${shader.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\nvSkinAt = ${SKIN_AT('position')};`)}`;
    shader.fragmentShader = (`varying vec2 vSkinAt;\nuniform vec3 uSkinTone;\n${SKIN_PARS}` + shader.fragmentShader)
      .replace('#include <roughnessmap_fragment>', /* glsl */ `#include <roughnessmap_fragment>
skinShare = 1.0;
diffuseColor.rgb *= uSkinTone;
diffuseColor.rgb = skinPaint( diffuseColor.rgb, vSkinAt, dFdx( vSkinAt ), dFdy( vSkinAt ), vec4( 0.0, 0.25, 0.55, 0.5 ), roughnessFactor );`)
      .replace('#include <opaque_fragment>', MARK('true'))
      .replace('#include <normal_fragment_maps>', 'vec3 skinPlain = normal;\n#include <normal_fragment_maps>\nskinSoft = normalize( mix( skinPlain, normal, 0.4 ) );\nnormal = skinBend( normal, - vViewPosition );')
      .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectSpecular *= 0.50;\nreflectedLight.indirectDiffuse = skinSky( reflectedLight.indirectDiffuse, diffuseColor.rgb );')
      .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>\n${SKIN_DIRECT}
void RE_Direct_Bare( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  skinDirect( directLight, geometryNormal, geometryViewDir, material, reflectedLight );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Bare`);
  };
  material.customProgramCacheKey = () => `${key}|bare-skin`;
  material.needsUpdate = true;
}

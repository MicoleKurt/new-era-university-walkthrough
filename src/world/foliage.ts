import {
  CustomBlending,
  type Material,
  MeshDepthMaterial,
  OneFactor,
  ShaderChunk,
  type WebGLProgramParametersWithUniforms,
  ZeroFactor,
} from 'three';

/** Shared by every foliage material, so one write per frame moves all leaves. */
export const windUniforms = { uWindTime: { value: 0 }, uWindStrength: { value: 1 } };

const HEAD = /* glsl */ `
uniform float uWindTime;
uniform float uWindStrength;
`;

// The models arrive in packed units, about a third of a millimetre each, so every size here is worked out in metres first.
// Displacement grows with height, so trunks and hedges stay rooted. The world position offsets the phase, which makes a
// gust travel across the campus. The crown sways as one, every branch swings in its own time, and the leaves at its end tremble.
const BODY = /* glsl */ `
#include <begin_vertex>
#ifdef USE_INSTANCING
  mat4 leafPlant = modelMatrix * instanceMatrix;
#else
  mat4 leafPlant = modelMatrix;
#endif
vec3 leafPlace = ( leafPlant * vec4( position, 1.0 ) ).xyz;
float leafUnit = length( leafPlant[ 0 ].xyz );
// The packed box of all plants begins a little below the ground.
float leafHeight = max( position.y * leafUnit - 0.4, 0.0 );
{
  float windPhase = dot( leafPlant[ 3 ].xz, vec2( 0.11, 0.07 ) );
  float windGust = 0.45 + 0.4 * sin( uWindTime * 0.37 + windPhase * 0.6 ) + 0.25 * sin( uWindTime * 0.91 + windPhase * 1.7 );
  float windReach = min( leafHeight * 0.011, 0.11 ) * uWindStrength * max( windGust, 0.08 );
  float windSway = sin( uWindTime * 1.1 + windPhase * 3.0 );
  float windBranch = sin( uWindTime * 2.3 + dot( leafPlace, vec3( 0.9, 0.5, 1.1 ) ) );
  float windFlutter = sin( uWindTime * 6.1 + dot( leafPlace, vec3( 7.3, 5.7, 8.9 ) ) );
  vec3 windPush = windReach * vec3(
    0.6 * windSway + 0.45 * windBranch + 0.16 * windFlutter,
    0.4 * windBranch + 0.14 * windFlutter,
    0.3 * windSway - 0.4 * windBranch + 0.16 * windFlutter );
  // From the world back into the packed units of the plant.
  transformed += ( windPush * mat3( leafPlant ) ) / ( leafUnit * leafUnit );
}
`;

// No two plants have the same green. Every copy gets a hue and a brightness from the place where it stands. Within a crown,
// boughs a metre or two wide differ a little, and the bunches of leaves on them more: some young and yellow, some old and dull.
const TINT = /* glsl */ `
{
  float leafOwn = fract( sin( dot( floor( leafPlant[ 3 ].xz * 2.0 + 0.5 ), vec2( 12.9898, 78.233 ) ) ) * 43758.5453 );
  float leafTone = fract( leafOwn * 57.31 );
  vec3 leafAt = leafPlace + leafOwn * 40.0;
  float leafBough = sin( leafAt.x * 2.9 + 1.7 * sin( leafAt.y * 2.1 ) ) * sin( leafAt.z * 3.1 + 1.3 * sin( leafAt.x * 1.9 ) );
  float leafBunch = sin( leafAt.x * 8.3 + 2.0 * sin( leafAt.z * 5.1 ) ) * sin( leafAt.y * 9.7 + leafAt.z * 7.1 + 1.6 * sin( leafAt.x * 4.3 ) );
  float leafSingle = sin( leafAt.x * 23.0 + 3.0 * sin( leafAt.y * 13.0 ) ) * sin( leafAt.z * 27.0 + leafAt.y * 19.0 );
  vLeafHigh = smoothstep( 1.0, 5.0, leafHeight );
  float leafWarm = clamp( leafOwn * 1.1 - 0.40 + 0.25 * leafBough + 0.50 * leafBunch + 0.35 * leafSingle, -1.0, 0.4 + 0.6 * vLeafHigh );
  vLeafTint = leafWarm > 0.0 ? mix( vec3( 1.0 ), vec3( 1.42, 1.14, 0.80 ), leafWarm ) : mix( vec3( 1.0 ), vec3( 0.80, 0.92, 1.10 ), - leafWarm );
  vLeafTint *= ( 0.88 + 0.24 * leafTone ) * ( 0.92 + 0.10 * leafBough + 0.15 * leafBunch + 0.13 * leafSingle * vLeafHigh );
}
`;

// Distant leaves keep their shape: the picture is read one step sharper than usual, and multisampling smooths the edges.
const LEAF_MAP = ShaderChunk.map_fragment.replace('texture2D( map, vMapUv )', 'texture2D( map, vMapUv, -1.0 )');
// A mask with a hard edge turns the comb of a palm frond into a paddle as soon as its leaflets are thinner than a pixel. From there on
// the picture's own average says how much of a pixel the leaves cover, so the sky shows between them.
const LEAF_EDGE = /* glsl */ `
#if defined( LEAF_PALM ) && defined( USE_MAP )
{
  // The photographed fronds are cut off square at the top of the sheet and their leaflets lie side by side like planks. Real ones end
  // in a point and stand apart, the more the farther out. The sheet has 4 x 2 cells with the tip at the top. The last two hold other leaves.
  vec2 frondCell = vMapUv * vec2( 4.0, 2.0 );
  if ( frondCell.y < 1.0 || frondCell.x < 2.0 ) {
    float frondOut = abs( fract( frondCell.x ) - 0.5 );
    float frondDown = fract( frondCell.y );
    float frondComb = ( frondDown * 2.0 + frondOut * mix( 1.4, 0.75, frondDown ) ) * 14.0;
    float frondSoft = fwidth( frondComb ) * 1.5 + 0.08;
    float frondGap = abs( fract( frondComb ) - 0.5 ) * 2.0;
    float frondAway = smoothstep( 0.4, 1.2, frondSoft );
    // Far away the comb closes to a paddle. There the sheet lets more of the sky through and pales, so that it matches the single leaflets that stand there from close by.
    float frondOpen = mix( 0.62 * smoothstep( 0.03, 0.26, frondOut ), 0.70 * smoothstep( 0.01, 0.24, frondOut ), frondAway );
    frondOpen = min( 0.92, frondOpen * ( 1.0 + frondAway * 0.35 * sin( frondDown * 71.0 + frondOut * 40.0 ) ) );
    diffuseColor.rgb *= 1.0 + frondAway * vec3( 0.55, 0.42, 0.45 );
    diffuseColor.a *= mix( smoothstep( frondOpen - frondSoft, frondOpen + frondSoft, frondGap ), 1.0 - frondOpen, frondAway );
    diffuseColor.a *= 1.0 - smoothstep( 0.85, 1.05, frondOut / ( 0.012 + 0.26 * pow( min( frondDown / 0.22, 1.0 ), 0.8 ) ) ) * step( frondDown, 0.22 );
  }
}
#endif
#if defined( USE_ALPHATEST ) && defined( ALPHA_TO_COVERAGE ) && defined( USE_MAP )
{
  vec2 leafStep = max( abs( dFdx( vMapUv ) ), abs( dFdy( vMapUv ) ) ) * vec2( textureSize( map, 0 ) );
#ifdef LEAF_SPRAY
  // A flat picture seen from its edge shows long streaks. Others stand behind it, so it may go. The dark insides of shrubs, which are one plain colour, stay.
  vec3 leafFace = normalize( cross( dFdx( vViewPosition ), dFdy( vViewPosition ) ) );
  if ( leafStep.x + leafStep.y > 0.0 ) diffuseColor.a *= smoothstep( 0.05, 0.25, abs( dot( leafFace, normalize( vViewPosition ) ) ) );
#endif
  float leafFar = smoothstep( 1.5, 5.0, max( leafStep.x, leafStep.y ) );
  float leafSharp = saturate( ( diffuseColor.a - alphaTest ) / max( fwidth( diffuseColor.a ), 0.001 ) + 0.5 );
  diffuseColor.a = mix( leafSharp, smoothstep( 0.12, 0.88, diffuseColor.a ), leafFar );
  if ( diffuseColor.a < 0.1 ) discard;
}
#endif`;
// The normals of a crown point outwards on both sides of a leaf card, so the back must not flip them.
export const LEAF_NORMAL = ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;', '');
// Sunlight that shines through a leaf is yellower than what it reflects. Little of it gets through the leaves deep in a crown,
// whose vertex colour is dark, so a crown in front of the sun stays dark with a bright rim. A little sun also wanders from leaf
// to leaf into the parts that the shadow map calls dark, most of it on the side that faces the sun.
const LEAF_GLOW = /* glsl */ `#include <lights_fragment_end>
float leafOpen = 1.0;
#ifdef BAKE_DIM
  leafOpen = clamp( dot( bakeLight.rgb, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) ) * 0.92 + 0.10, 0.05, 1.0 );
  // The traced light is that of the ground, which lies in the shade of this very crown. High up a crown sees far more of the sky.
  float leafLift = max( leafOpen, mix( leafOpen, 0.9, 0.75 * vLeafHigh ) );
  reflectedLight.indirectDiffuse *= leafLift / leafOpen;
  leafOpen = leafLift;
#endif
#if NUM_DIR_LIGHTS > 0
{
  vec3 leafThrough = BRDF_Lambert( diffuseColor.rgb * vec3( 1.22, 1.06, 0.25 ) );
  float leafAgainst = saturate( dot( geometryViewDir, - directLight.direction ) * 0.6 + 0.4 );
  // Leaves point in all directions, and more of them face the light than the smooth normals of a crown tell.
  // Shrubs get less of all this: they are dark cushions with single bright sprigs, which would stand out like flowers.
  float leafGain = mix( 0.3, 1.0, vLeafHigh );
  reflectedLight.directDiffuse *= mix( vec3( 1.0 ), vec3( 1.30, 1.22, 1.0 ), leafGain );
  float leafToSun = dot( normal, directLight.direction ) * 0.5 + 0.5;
  reflectedLight.directDiffuse += directLight.color * leafThrough * ( 0.12 + 0.62 * leafAgainst * leafAgainst ) * leafRim * leafGain;
  reflectedLight.directDiffuse += directionalLights[ 0 ].color * leafThrough * 0.13 * leafOpen * leafToSun * ( 0.35 + 0.65 * leafRim );
}
#endif
// From below one looks at the shaded side of a crown: other leaves, not the sky, stand over most of it.
float leafSky = smoothstep( -0.75, 0.45, inverseTransformDirection( normal, viewMatrix ).y ) * ( 0.60 + 0.40 * leafRim );
reflectedLight.indirectDiffuse *= mix( 0.36, 1.0, leafSky );
reflectedLight.indirectSpecular *= mix( 0.20, 1.0, leafSky );`;

// Dust and wax take the edge off the green. The vertex colour holds the shade between the leaves. The shadow map and the sky
// share above darken the same places again, so a part of it is taken back.
const LEAF_COLOR = /* glsl */ `float leafRim = 0.0;
#include <color_fragment>
#ifdef USE_COLOR
  leafRim = smoothstep( 0.15, 0.85, vColor.g );
  diffuseColor.rgb *= pow( max( vColor.g, 0.2 ), -0.42 );
#endif
  // Red and golden leaves stay as they are.
  float leafGreen = smoothstep( 0.05, 0.35, 1.0 - diffuseColor.r / max( diffuseColor.g, 0.001 ) );
  // The pictures are of young plants. Leaves that have stood in sun and dust for months are more olive.
  diffuseColor.rgb = mix( diffuseColor.rgb * vLeafTint * mix( vec3( 1.0 ), vec3( 1.15, 1.0, 0.95 ), leafGreen ), vec3( 0.150, 0.152, 0.118 ), 0.08 );
  // Even young leaves return no more than a fifth of the light. Pale pictures, such as those of bamboo, glow in the sun without this limit.
  // Bushes bred for golden leaves stay out of it.
  float leafPale = max( diffuseColor.g - 0.092, 0.0 ) * ( 1.0 - smoothstep( 0.98, 1.12, diffuseColor.r / max( diffuseColor.g, 0.001 ) ) ) * mix( 0.55, 1.0, vLeafHigh );
  diffuseColor.rgb *= ( diffuseColor.g - 0.72 * leafPale ) / max( diffuseColor.g, 0.001 );
  diffuseColor.r *= 1.0 - min( 0.20, leafPale * 1.6 );`;

const LEAF_PARS = 'varying vec3 vLeafTint;\nvarying float vLeafHigh;\n';

function sway(shader: WebGLProgramParametersWithUniforms): void {
  Object.assign(shader.uniforms, windUniforms);
  shader.vertexShader = HEAD + shader.vertexShader.replace('#include <begin_vertex>', BODY);
}

export const isFoliage = (m: Material): boolean => m.name.startsWith('LEAF_');

/** Turns a material into leaves, once: they sway, let light through, and have soft edges. */
export function dressFoliage(material: Material): void {
  if (material.userData.foliage === true) return;
  material.userData.foliage = true;
  material.alphaToCoverage = true;
  // Coverage uses the alpha value. The picture's own alpha has to stay 1, or the page would shine through the edges.
  material.blending = CustomBlending;
  material.blendSrc = OneFactor;
  material.blendDst = ZeroFactor;
  material.blendSrcAlpha = ZeroFactor;
  material.blendDstAlpha = OneFactor;
  const palm = material.name.startsWith('LEAF_palm');
  const spray = material.name.startsWith('LEAF_spray');
  const own = palm ? '#define LEAF_PALM\n' : spray ? '#define LEAF_SPRAY\n' : '';
  material.onBeforeCompile = (shader) => {
    sway(shader);
    shader.vertexShader = `${LEAF_PARS}${shader.vertexShader.replace('#include <project_vertex>', `${TINT}\n#include <project_vertex>`)}`;
    shader.fragmentShader = (own + LEAF_PARS + shader.fragmentShader)
      .replace('#include <color_fragment>', LEAF_COLOR)
      .replace('#include <map_fragment>', LEAF_MAP)
      .replace('#include <alphatest_fragment>', LEAF_EDGE)
      .replace('#include <normal_fragment_begin>', LEAF_NORMAL)
      .replace('#include <lights_fragment_end>', LEAF_GLOW);
  };
  material.customProgramCacheKey = () => (palm ? 'foliage-palm' : spray ? 'foliage-spray' : 'foliage');
  material.needsUpdate = true;
}

const BARK_VERTEX = /* glsl */ `#include <project_vertex>
{
  #ifdef USE_INSTANCING
    mat4 barkPlant = modelMatrix * instanceMatrix;
  #else
    mat4 barkPlant = modelMatrix;
  #endif
  vBark = vec4( ( barkPlant * vec4( position, 1.0 ) ).xyz, position.y * length( barkPlant[ 0 ].xyz ) - 0.4 );
}
`;
// Rain splashes earth on the foot of a trunk and keeps it damp, so it is darkest there, with moss on one side. Lichen makes pale spots.
const BARK_COLOR = /* glsl */ `#include <color_fragment>
{
  float barkRough = sin( vBark.x * 17.0 + 2.0 * sin( vBark.y * 9.0 ) ) * sin( vBark.z * 19.0 + 1.6 * sin( vBark.y * 13.0 ) );
  float barkWide = sin( vBark.x * 3.7 + vBark.y * 2.3 ) * sin( vBark.z * 4.1 - vBark.y * 1.7 );
  float barkFoot = 1.0 - smoothstep( 0.0, 0.75, vBark.w + 0.16 * barkRough + 0.14 * barkWide );
  diffuseColor.rgb *= 1.0 + 0.16 * barkRough + 0.12 * barkWide;
  diffuseColor.rgb = mix( diffuseColor.rgb, mix( vec3( 0.080, 0.062, 0.042 ), vec3( 0.052, 0.066, 0.024 ), smoothstep( -0.2, 0.7, barkWide ) ), 0.72 * barkFoot );
  diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.30, 0.31, 0.26 ), 0.30 * smoothstep( 0.45, 0.8, barkRough * 0.6 + barkWide * 0.6 ) * ( 1.0 - barkFoot ) );
}`;

/** Gives trunks a foot that has grown out of the ground. */
export function dressBark(material: Material): void {
  if (material.userData.bark === true || !/^(BARK_|PALM_trunk)/.test(material.name)) return;
  material.userData.bark = true;
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer);
    shader.vertexShader = `varying vec4 vBark;\n${shader.vertexShader.replace('#include <project_vertex>', BARK_VERTEX)}`;
    shader.fragmentShader = `varying vec4 vBark;\n${shader.fragmentShader.replace('#include <color_fragment>', BARK_COLOR)}`;
  };
  material.customProgramCacheKey = () => `${key}|bark`;
  material.needsUpdate = true;
}

/** Depth material that sways the same way, so shadows follow their leaves. */
export function createFoliageDepthMaterial(): MeshDepthMaterial {
  const depth = new MeshDepthMaterial();
  depth.onBeforeCompile = sway;
  depth.customProgramCacheKey = () => 'foliage';
  return depth;
}

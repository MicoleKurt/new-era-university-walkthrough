import { type AnimationClip, AnimationMixer, DataTexture, DataUtils, HalfFloatType, type Material, Matrix4, type Object3D, RGBAFormat, type Skeleton, Vector3, Vector4 } from 'three';
import { TONES } from './cast';
import { faceTime, HANGS, HEADS, LOOSE, SITS } from './face';
import { ready, rowsOf } from './stances';

/** Where a clip stands in the atlas: its first row and how many follow. */
export interface PoseClip {
  first: number;
  rows: number;
  duration: number;
}

/**
 * Every movement of one skeleton as a picture, with a row for each moment and three pixels for each bone. One more says where the waist is, so that
 * the legs may do something else than the body above them. The graphics card reads the poses from it, so a hundred people need one draw call and no work per bone on the processor.
 */
export class PoseAtlas {
  readonly texture: DataTexture;
  /** For each bone how much it goes along when the head turns, the body sways, and the left or right arm hangs in another way. */
  readonly shares: Vector4[];
  /** Where those turns have their middle: neck, waist, left and right shoulder. */
  readonly pivots: Vector3[];
  /** Where the head sits on the neck, for the shape of a face. */
  readonly head: Vector3;
  private readonly clips = new Map<string, PoseClip>();

  /** `root`: the model that holds the skeleton. Its people stand at its origin. */
  constructor(root: Object3D, skeleton: Skeleton, clips: AnimationClip[]) {
    this.shares = skeleton.bones.map(sharesOf);
    this.pivots = ['neck', 'spine', 'upperArm_L', 'upperArm_R'].map((name) => {
      const i = skeleton.bones.findIndex((b) => b.name === name);
      return i < 0 ? new Vector3() : new Vector3().setFromMatrixPosition(skeleton.boneInverses[i].clone().invert());
    });
    const skull = skeleton.bones.findIndex((b) => b.name === 'head');
    this.head = skull < 0 ? new Vector3(0, -9, 0) : new Vector3().setFromMatrixPosition(skeleton.boneInverses[skull].clone().invert());
    let rows = 0;
    for (const source of clips) {
      const clip = { first: rows, rows: rowsOf(source), duration: source.duration };
      this.clips.set(source.name, clip);
      rows += clip.rows;
    }
    const width = skeleton.bones.length * 3 + 1;
    this.texture = new DataTexture(new Uint16Array(width * rows * 4), width, rows, RGBAFormat, HalfFloatType);
    this.bake = this.fill(root, skeleton, clips);
  }

  /** Works the poses out, in small steps. */
  readonly bake: Generator<void, void>;
  private *fill(root: Object3D, skeleton: Skeleton, clips: AnimationClip[]): Generator<void, void> {
    const { data, width } = this.texture.image as { data: Uint16Array; width: number };
    const mixer = new AnimationMixer(root);
    const fromWorld = new Matrix4();
    const pose = new Matrix4();
    const place = new Vector3();
    for (const clip of clips) {
      const { first, rows: count } = this.clips.get(clip.name) as PoseClip;
      ready(clip);
      yield;
      const action = mixer.clipAction(clip).play();
      for (let row = 0; row < count; row++) {
        action.time = (clip.duration * row) / count;
        mixer.update(0);
        root.updateMatrixWorld(true);
        fromWorld.copy(root.matrixWorld).invert();
        skeleton.bones.forEach((bone, b) => {
          const { elements } = pose.multiplyMatrices(bone.matrixWorld, skeleton.boneInverses[b]).premultiply(fromWorld);
          const at = ((first + row) * width + b * 3) * 4;
          for (let line = 0; line < 3; line++)
            for (let column = 0; column < 4; column++) data[at + line * 4 + column] = DataUtils.toHalfFloat(elements[column * 4 + line]);
        });
        const waist = skeleton.bones.findIndex((b) => b.name === 'spine');
        if (waist >= 0) {
          const at = ((first + row) * width + skeleton.bones.length * 3) * 4;
          place.setFromMatrixPosition(skeleton.bones[waist].matrixWorld).applyMatrix4(fromWorld);
          data.set([place.x, place.y, place.z, 1].map((v) => DataUtils.toHalfFloat(v)), at);
        }
        if (row % 4 === 3) yield;
      }
      action.stop();
    }
    mixer.uncacheRoot(root);
    this.texture.needsUpdate = true;
  }

  /** The clip, or the first of the others that the file has. */
  clip(name: string, ...others: string[]): PoseClip {
    for (const n of [name, ...others]) {
      const clip = this.clips.get(n);
      if (clip) return clip;
    }
    throw new Error(`No clip ${name} in this file.`);
  }

  has(name: string): boolean {
    return this.clips.has(name);
  }

  dispose(): void {
    this.texture.dispose();
  }
}

function sharesOf(bone: Object3D): Vector4 {
  let head = 0;
  let body = 0;
  const arm = [0, 0];
  for (let b: Object3D | null = bone; b; b = b.parent) {
    if (b.name === 'head') head = 1;
    else if (b.name === 'neck') head = Math.max(head, 0.45);
    else if (b.name === 'chest') body = 1;
    else if (b.name === 'spine') body = Math.max(body, 0.5);
    else if (/^(upperArm|armBend)_[LR]$/.test(b.name)) arm[b.name.endsWith('L') ? 0 : 1] = 1;
  }
  return new Vector4(head, body, arm[0], arm[1]);
}

const PARS = (bones: number): string => /* glsl */ `
#define CROWD_POSES
attribute vec4 skinIndex;
attribute vec4 skinWeight;
attribute vec4 aPose;
attribute vec3 aTint;
varying vec4 vTint;
varying vec3 vTone;
uniform vec3 uTones[ TONES ];
uniform highp sampler2D uPoses;
uniform float uPoseTime;
uniform vec4 uShares[ ${bones} ];
uniform vec3 uPivots[ 4 ];
uniform vec3 uHead;
mat4 poseOfBone( const in int row, const in float bone ) {
  int x = int( bone + 0.5 ) * 3;
  vec4 a = texelFetch( uPoses, ivec2( x, row ), 0 );
  vec4 b = texelFetch( uPoses, ivec2( x + 1, row ), 0 );
  vec4 c = texelFetch( uPoses, ivec2( x + 2, row ), 0 );
  return mat4( a.x, b.x, c.x, 0.0, a.y, b.y, c.y, 0.0, a.z, b.z, c.z, 0.0, a.w, b.w, c.w, 1.0 );
}
/** The last places of the matrix of a copy are free, so they bring what this person does: see write() in event-crowd.ts. */
mat4 crowdPlace() {
  mat4 m = instanceMatrix;
  m[ 0 ].yw = m[ 1 ].xz = m[ 2 ].yw = vec2( 0.0 );
  m[ 1 ].w = 0.0;
  return m;
}
float crowdStance() { return instanceMatrix[ 0 ].y; }
float crowdWeight() { return instanceMatrix[ 2 ].y; }
/** To the left, down, and how far the shoulders turn along. */
vec3 crowdLook() { return vec3( instanceMatrix[ 0 ].w, instanceMatrix[ 1 ].w, instanceMatrix[ 2 ].w ); }
#define instanceMatrix crowdPlace()
int poseLegs = -1;
vec3 poseLift = vec3( 0.0 );
vec3 poseWaist( const in int row ) { return texelFetch( uPoses, ivec2( ${bones} * 3, row ), 0 ).xyz; }
/** Hips and legs stand in their own way while the rest of the body follows the clip, on top of where the hips are. */
mat4 poseOf( const in float bone ) {
  bool legs = poseLegs >= 0 && uShares[ int( bone + 0.5 ) ].y == 0.0;
  int a = legs ? poseLegs : int( aPose.x + 0.5 ), b = legs ? poseLegs + 1 : int( aPose.y + 0.5 );
  float k = legs ? crowdWeight() : aPose.z;
  mat4 m = poseOfBone( a, bone ) * ( 1.0 - k ) + poseOfBone( b, bone ) * k;
  if ( ! legs ) m[ 3 ].xyz += poseLift;
  return m;
}
/** Also tells how sharply the body bends here, for the folds of the clothes. */
mat4 poseNow( out float bend ) {
  if ( crowdStance() > 0.5 ) {
    poseLegs = int( crowdStance() - 0.5 );
    poseLift = mix( poseWaist( poseLegs ), poseWaist( poseLegs + 1 ), crowdWeight() ) - mix( poseWaist( int( aPose.x + 0.5 ) ), poseWaist( int( aPose.y + 0.5 ) ), aPose.z );
  }
  mat4 x = poseOf( skinIndex.x ), y = poseOf( skinIndex.y );
  bend = 2.0 * min( skinWeight.x, 1.0 - skinWeight.x ) * length( x[ 1 ].xyz - y[ 1 ].xyz );
  mat4 all = x * skinWeight.x + y * skinWeight.y;
  if ( skinWeight.z > 0.0 ) all += poseOf( skinIndex.z ) * skinWeight.z;
  if ( skinWeight.w > 0.0 ) all += poseOf( skinIndex.w ) * skinWeight.w;
  return all;
}
float mannerHash( float n ) { return fract( sin( n * 78.233 ) * 43758.5453 ); }
float mannerBell( float x, float wide ) { return exp( - x * x / ( wide * wide ) ); }
/**
 * No two people who share a look have the same face: head, jaw, cheeks, nose, eyes and lips are a little wider, longer or fuller. Hair and
 * glasses follow, because the same ways hold for everything around the head. The share of the head keeps the shoulders out of it.
 */
vec3 faceOf( vec3 at, float seed ) {
  vec3 p = at - uHead;
  float all = smoothstep( -0.115, -0.045, p.y ), front = smoothstep( 0.0, 0.07, p.z ) * all;
  if ( all <= 0.0 ) return at;
  vec4 a = vec4( mannerHash( seed + 20.0 ), mannerHash( seed + 21.0 ), mannerHash( seed + 22.0 ), mannerHash( seed + 23.0 ) ) * 2.0 - 1.0;
  vec4 b = vec4( mannerHash( seed + 24.0 ), mannerHash( seed + 25.0 ), mannerHash( seed + 26.0 ), mannerHash( seed + 27.0 ) ) * 2.0 - 1.0;
  float side = sign( p.x ), nose = mannerBell( p.x, 0.021 ) * mannerBell( p.y - 0.006, 0.020 ) * smoothstep( 0.075, 0.105, p.z );
  float eye = mannerBell( abs( p.x ) - 0.032, 0.020 ) * front, lips = mannerBell( p.x, 0.030 ) * mannerBell( p.y + 0.030, 0.014 ) * front;
  p.x *= 1.0 + all * 0.040 * a.x + front * ( 0.085 * a.y * mannerBell( p.y + 0.045, 0.034 ) + 0.045 * a.z * mannerBell( p.y - 0.008, 0.024 ) ) + 0.24 * b.x * nose;
  p.z += 0.0045 * b.y * nose + 0.0022 * b.w * lips;
  // Longer or shorter below the eyes, and eyes that are more open or drawn up at their outer ends.
  p.y += all * 0.075 * a.w * min( p.y - 0.045, 0.0 ) + eye * mannerBell( p.y - 0.045, 0.017 ) * ( -0.16 * ( 0.5 + 0.5 * b.z ) * ( p.y - 0.045 ) + 0.09 * b.z * ( abs( p.x ) - 0.030 ) ) + lips * 0.28 * b.w * ( p.y + 0.030 );
  return p + uHead;
}
/** Turns that rest in between, from -1 to 1. */
float mannerGlance( float seed, float span ) {
  float t = uPoseTime / span + seed * 61.0, n = floor( t );
  return mix( mannerHash( n + seed ), mannerHash( n + 1.0 + seed ), smoothstep( 0.0, 0.62, ( t - n ) * span ) ) * 2.0 - 1.0;
}
mat3 mannerTurn( vec3 angles ) {
  vec3 s = sin( angles ), c = cos( angles );
  return mat3( c.y, 0.0, - s.y, 0.0, 1.0, 0.0, s.y, 0.0, c.y ) * mat3( 1.0, 0.0, 0.0, 0.0, c.x, s.x, 0.0, - s.x, c.x ) * mat3( c.z, s.z, 0.0, - s.z, c.z, 0.0, 0.0, 0.0, 1.0 );
}
mat3 mannerSpin = mat3( 1.0 );
vec3 mannerMove = vec3( 0.0 );
void mannerAdd( mat3 spin, vec3 pivot ) {
  mannerMove = spin * ( mannerMove - pivot ) + pivot;
  mannerSpin = spin * mannerSpin;
}
/** Habits of one person on top of the clip, before the pose bends the body: arms first, then the head, then the whole upper body. */
void mannerOf( float seed, float loose, float hangs ) {
  vec4 share = uShares[ int( skinIndex.x + 0.5 ) ] * skinWeight.x + uShares[ int( skinIndex.y + 0.5 ) ] * skinWeight.y + uShares[ int( skinIndex.z + 0.5 ) ] * skinWeight.z + uShares[ int( skinIndex.w + 0.5 ) ] * skinWeight.w;
  if ( share.y <= 0.0 || loose <= 0.0 ) return;
  float drift = sin( uPoseTime * ( 0.3 + 0.2 * seed ) + seed * 50.0 );
  if ( hangs > 0.0 && share.z + share.w > 0.0 ) {
    float left = step( share.w, share.z );
    vec3 hang = vec3( ( mannerHash( seed + 2.0 + left ) - 0.65 ) * 0.16 + 0.02 * drift, 0.0, ( -0.045 + 0.06 * mannerHash( seed + 4.0 + left ) ) * ( left * 2.0 - 1.0 ) );
    mannerAdd( mannerTurn( hang * max( share.z, share.w ) ), left > 0.5 ? uPivots[ 2 ] : uPivots[ 3 ] );
  }
  vec3 look = crowdLook();
  if ( share.x > 0.0 ) mannerAdd( mannerTurn( vec3( ( mannerHash( seed + 7.0 ) - 0.4 ) * 0.12 + 0.02 * drift + look.y, look.x, ( mannerHash( seed + 9.0 ) - 0.5 ) * 0.11 - 0.09 * look.x + 0.03 * mannerGlance( seed + 0.6, 6.0 ) ) * share.x ), uPivots[ 0 ] );
  // Above the hip that is pushed out the back bends the other way.
  float over = poseLegs >= 0 ? 1.0 - 2.0 * crowdWeight() : 0.0;
  mannerAdd( mannerTurn( vec3( ( mannerHash( seed + 10.0 ) - 0.4 ) * 0.07 + 0.012 * drift, look.z + 0.03 * drift, ( mannerHash( seed + 11.0 ) - 0.5 ) * 0.05 - 0.055 * over + 0.02 * mannerGlance( seed + 0.3, 8.0 ) ) * share.y ), uPivots[ 1 ] );
}
`;

/** What a part is made of, which decides how it takes the colours of the person who wears it. */
export type Surface = 'body' | 'skin' | 'hair' | 'strands' | 'plain' | 'shadow';
const COLOURS: Record<Surface, string> = {
  // Where the picture is opaque in its alpha channel the cloth takes the person's colour. All else is a little lighter or darker.
  // Darker skin is only a little warmer: more than that reads as red on faces of a few pixels.
  // Arms and legs take the tone of the head. Where they are in the picture is the same for everybody, see cloth.ts.
  body: `{
  bool bodySkin = vMapUv.y < 0.4385 && vMapUv.y > 0.058 && vMapUv.x < 0.4385 || vMapUv.x > 0.4385 && vMapUv.x < 0.722 && vMapUv.y < 0.28;
  // White shoes stay white below a red shirt.
  bool bodyShoe = vMapUv.x > 0.945 && vMapUv.y > 0.05 && vMapUv.y < 0.07;
  diffuseColor.rgb *= mix( bodySkin ? pow( vec3( vTint.w ), vec3( 1.0, 1.2, 1.4 ) ) * vTone : vec3( mix( 1.0, vTint.w, 0.6 ) ), vTint.rgb, bodyShoe ? 0.0 : diffuseColor.a );
  diffuseColor.a = 1.0;
}`,
  skin: 'diffuseColor.rgb *= pow( vec3( vTint.w ), vec3( 1.0, 1.2, 1.4 ) );',
  // Black for most, dark brown for some.
  hair: 'diffuseColor.rgb *= mix( vec3( 0.75 ), vec3( 2.1, 1.42, 1.0 ), smoothstep( 0.55, 1.0, vTint.x ) );',
  strands: 'diffuseColor.rgb *= mix( vec3( 0.88 ), vec3( 1.45, 1.14, 0.95 ), smoothstep( 0.55, 1.0, vTint.x ) );',
  // The ID lace has a picture of its own.
  plain: '',
  shadow: '',
};

/**
 * Makes a material follow the atlas. Each copy brings `aPose`: two rows, how far to blend from the first to the second, and how
 * light the person's skin is with what the person does added to it (see face.ts), and `aTint`, the colour of the T-shirt.
 */
export function followPoses(material: Material, atlas: PoseAtlas, surface: Surface, look = ''): void {
  const own = TONES[look];
  const tones = Object.values(TONES).map((tone) => (own ? new Vector3(...tone).divide(new Vector3(...own)) : new Vector3(1, 1, 1)));
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer);
    shader.uniforms.uPoses = { value: atlas.texture };
    shader.uniforms.uPoseTime = faceTime;
    shader.uniforms.uShares = { value: atlas.shares };
    shader.uniforms.uPivots = { value: atlas.pivots };
    shader.uniforms.uTones = { value: tones };
    shader.uniforms.uHead = { value: atlas.head };
    shader.vertexShader =
      PARS(atlas.shares.length).replace('TONES', String(tones.length)) +
      shader.vertexShader
        .replace('#include <skinbase_vertex>', `float poseBend = 0.0;\nmat4 pose = poseNow( poseBend );
float poseSeed = fract( instanceMatrix[ 3 ].x * 3.7 + instanceMatrix[ 3 ].z * 2.3 );
mannerOf( poseSeed, mod( floor( aPose.w / ${LOOSE}.0 ), 2.0 ), mod( floor( aPose.w / ${HANGS}.0 ), 2.0 ) );
vTone = uTones[ int( floor( aPose.w / ${HEADS}.0 ) ) ];
vTint = vec4( aTint, mod( aPose.w, 2.0 ) );${surface === 'hair' || surface === 'strands' ? '\nvTint.x = mannerHash( poseSeed + 30.0 );' : ''}`)
        .replace('#include <skinnormal_vertex>', 'objectNormal = mat3( pose ) * ( mannerSpin * objectNormal );\n#ifdef USE_TANGENT\nobjectTangent = mat3( pose ) * ( mannerSpin * objectTangent );\n#endif')
        .replace('#include <skinning_vertex>', `#ifdef USE_MAP
// A bag would go through the back of a chair. Its points gather inside the body.
if ( mod( floor( aPose.w / ${SITS}.0 ), 2.0 ) > 0.5 && vMapUv.y > 0.05 && vMapUv.y < 0.07 ) {
  if ( vMapUv.x > 0.945 && position.y > 0.6 && position.z < -0.06 ) transformed = vec3( 0.0, 1.15, 0.0 );
  #ifdef USE_COLOR
    // So would its straps: the only black things on the trunk that are not in its middle. A watch hangs on an arm.
    if ( vMapUv.x > 0.755 && vMapUv.x < 0.769 && max( max( color.r, color.g ), color.b ) < 0.034 && abs( position.x ) > 0.026 && abs( position.x ) < 0.205 && position.y > 0.80 && position.y < uHead.y - 0.05 && uShares[ int( skinIndex.x + 0.5 ) ].z + uShares[ int( skinIndex.x + 0.5 ) ].w < 0.5 ) transformed = vec3( 0.0, 1.15, 0.0 );
  #endif
}
#endif
${surface === 'shadow' ? '' : 'transformed = faceOf( transformed, poseSeed );\n'}transformed = ( pose * vec4( mannerSpin * transformed + mannerMove, 1.0 ) ).xyz;`);
    if (surface !== 'shadow')
      shader.fragmentShader = `varying vec4 vTint;\nvarying vec3 vTone;\n${shader.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>\n${COLOURS[surface]}`)}`;
  };
  material.customProgramCacheKey = () => `${key}|poses-${surface}-${atlas.shares.length}`;
  material.needsUpdate = true;
}

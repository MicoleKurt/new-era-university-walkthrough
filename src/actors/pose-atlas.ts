import { type AnimationClip, AnimationMixer, DataTexture, DataUtils, HalfFloatType, type Material, Matrix4, type Object3D, RGBAFormat, type Skeleton } from 'three';

const POSES_PER_SECOND = 15;

/** Where a clip stands in the atlas: its first row and how many follow. */
export interface PoseClip {
  first: number;
  rows: number;
  duration: number;
}

/**
 * Every movement of one skeleton as a picture, with a row for each moment and three pixels for each bone. The graphics card reads
 * the poses from it, so a hundred people need one draw call and no work per bone on the processor.
 */
export class PoseAtlas {
  readonly texture: DataTexture;
  private readonly clips = new Map<string, PoseClip>();

  /** `root`: the model that holds the skeleton. Its people stand at its origin. */
  constructor(root: Object3D, skeleton: Skeleton, clips: AnimationClip[]) {
    let rows = 0;
    for (const { name, duration } of clips) {
      const clip = { first: rows, rows: Math.max(2, Math.round(duration * POSES_PER_SECOND)), duration };
      this.clips.set(name, clip);
      rows += clip.rows;
    }
    const width = skeleton.bones.length * 3;
    const data = new Uint16Array(width * rows * 4);
    const mixer = new AnimationMixer(root);
    const fromWorld = new Matrix4();
    const pose = new Matrix4();
    for (const clip of clips) {
      const { first, rows: count } = this.clips.get(clip.name) as PoseClip;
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
      }
      action.stop();
    }
    mixer.uncacheRoot(root);
    this.texture = new DataTexture(data, width, rows, RGBAFormat, HalfFloatType);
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

const PARS = /* glsl */ `
attribute vec4 skinIndex;
attribute vec4 skinWeight;
attribute vec4 aPose;
attribute vec3 aTint;
varying vec4 vTint;
uniform highp sampler2D uPoses;
mat4 poseOfBone( const in int row, const in float bone ) {
  int x = int( bone + 0.5 ) * 3;
  vec4 a = texelFetch( uPoses, ivec2( x, row ), 0 );
  vec4 b = texelFetch( uPoses, ivec2( x + 1, row ), 0 );
  vec4 c = texelFetch( uPoses, ivec2( x + 2, row ), 0 );
  return mat4( a.x, b.x, c.x, 0.0, a.y, b.y, c.y, 0.0, a.z, b.z, c.z, 0.0, a.w, b.w, c.w, 1.0 );
}
mat4 poseOfRow( const in int row ) {
  return poseOfBone( row, skinIndex.x ) * skinWeight.x + poseOfBone( row, skinIndex.y ) * skinWeight.y
    + poseOfBone( row, skinIndex.z ) * skinWeight.z + poseOfBone( row, skinIndex.w ) * skinWeight.w;
}
`;

/** What a part is made of, which decides how it takes the colours of the person who wears it. */
export type Surface = 'body' | 'skin' | 'hair' | 'shadow';
const COLOURS: Record<Surface, string> = {
  // Where the picture is opaque in its alpha channel the cloth takes the person's colour. All else is a little lighter or darker.
  // Darker skin is only a little warmer: more than that reads as red on faces of a few pixels.
  body: 'diffuseColor.rgb *= mix( pow( vec3( vTint.w ), vec3( 1.0, 1.2, 1.4 ) ), vTint.rgb, diffuseColor.a );\ndiffuseColor.a = 1.0;',
  skin: 'diffuseColor.rgb *= pow( vec3( vTint.w ), vec3( 1.0, 1.2, 1.4 ) );',
  hair: 'diffuseColor.rgb *= mix( vec3( 1.9, 1.35, 1.0 ), vec3( 0.75 ), smoothstep( 0.88, 0.98, vTint.w ) );',
  shadow: '',
};

/**
 * Makes a material follow the atlas. Each copy brings `aPose`: two rows, how far to blend from the first to the second, and how
 * light the person's skin is, and `aTint`, the colour of the T-shirt.
 */
export function followPoses(material: Material, atlas: PoseAtlas, surface: Surface): void {
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer);
    shader.uniforms.uPoses = { value: atlas.texture };
    shader.vertexShader =
      PARS +
      shader.vertexShader
        .replace('#include <skinbase_vertex>', 'mat4 pose = poseOfRow( int( aPose.x + 0.5 ) ) * ( 1.0 - aPose.z ) + poseOfRow( int( aPose.y + 0.5 ) ) * aPose.z;\nvTint = vec4( aTint, mod( aPose.w, 2.0 ) );')
        .replace('#include <skinnormal_vertex>', 'objectNormal = mat3( pose ) * objectNormal;\n#ifdef USE_TANGENT\nobjectTangent = mat3( pose ) * objectTangent;\n#endif')
        .replace('#include <skinning_vertex>', 'transformed = ( pose * vec4( transformed, 1.0 ) ).xyz;');
    if (surface !== 'shadow')
      shader.fragmentShader = `varying vec4 vTint;\n${shader.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>\n${COLOURS[surface]}`)}`;
  };
  material.customProgramCacheKey = () => `${key}|poses-${surface}`;
  material.needsUpdate = true;
}

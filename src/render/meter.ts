import { ClampToEdgeWrapping, HalfFloatType, NearestFilter, RawShaderMaterial, RGBAFormat, type Texture, type WebGLRenderer, WebGLRenderTarget } from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

const COLUMNS = 24;
const ROWS = 14;

const VERTEX = /* glsl */ `
precision highp float;
attribute vec3 position;
attribute vec2 uv;
varying vec2 vUv;
void main() { vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }`;

/** Brightness of a patch of the picture. Very bright and very dark spots count only up to a limit, as in a camera. */
const PATCH = /* glsl */ `
precision highp float;
uniform sampler2D tScene;
varying vec2 vUv;
void main() {
  float sum = 0.0;
  for ( int i = 0; i < 4; i ++ ) for ( int j = 0; j < 4; j ++ ) {
    vec2 at = vUv + ( vec2( float( i ), float( j ) ) - 1.5 ) / ( 4.0 * vec2( ${COLUMNS}.0, ${ROWS}.0 ) );
    sum += log2( clamp( dot( texture2D( tScene, at ).rgb, vec3( 0.2126, 0.7152, 0.0722 ) ), 0.004, 1.6 ) );
  }
  gl_FragColor = vec4( sum / 16.0, 0.0, 0.0, 1.0 );
}`;

/** Weighted average of all patches, eased from the last frame. The lower middle counts most. */
const AVERAGE = /* glsl */ `
precision highp float;
uniform sampler2D tPatches, tLast;
uniform float uStep;
void main() {
  float sum = 0.0, weights = 0.0;
  for ( int x = 0; x < ${COLUMNS}; x ++ ) for ( int y = 0; y < ${ROWS}; y ++ ) {
    vec2 at = ( vec2( float( x ), float( y ) ) + 0.5 ) / vec2( ${COLUMNS}.0, ${ROWS}.0 );
    vec2 d = ( at - vec2( 0.5, 0.42 ) ) * vec2( 1.5, 1.9 );
    float w = 0.12 + exp( - dot( d, d ) * 2.2 );
    sum += texture2D( tPatches, at ).r * w;
    weights += w;
  }
  gl_FragColor = vec4( mix( texture2D( tLast, vec2( 0.5 ) ).r, sum / weights, uStep ), 0.0, 0.0, 1.0 );
}`;

const target = (width: number, height: number): WebGLRenderTarget =>
  new WebGLRenderTarget(width, height, {
    type: HalfFloatType, format: RGBAFormat, minFilter: NearestFilter, magFilter: NearestFilter, wrapS: ClampToEdgeWrapping, wrapT: ClampToEdgeWrapping, depthBuffer: false,
  });

/** A light meter: measures how bright the picture is, in stops, and follows changes the way a camera does. */
export class LightMeter {
  private readonly patches = target(COLUMNS, ROWS);
  private readonly levels = [target(1, 1), target(1, 1)];
  private readonly patch = new RawShaderMaterial({ name: 'meter-patches', uniforms: { tScene: { value: null as Texture | null } }, vertexShader: VERTEX, fragmentShader: PATCH, depthTest: false, depthWrite: false });
  private readonly average = new RawShaderMaterial({
    name: 'meter-average', uniforms: { tPatches: { value: this.patches.texture }, tLast: { value: null as Texture | null }, uStep: { value: 1 } }, vertexShader: VERTEX, fragmentShader: AVERAGE, depthTest: false, depthWrite: false,
  });
  private readonly quad = new FullScreenQuad(this.patch);
  private jump = true;

  /** One texel with log2 of the average brightness. */
  get texture(): Texture {
    return this.levels[0].texture;
  }

  /** Takes the next reading as it is, for cuts to another place. */
  snap(): void {
    this.jump = true;
  }

  measure(renderer: WebGLRenderer, scene: Texture, dt: number): void {
    this.levels.reverse();
    this.patch.uniforms.tScene.value = scene;
    this.quad.material = this.patch;
    renderer.setRenderTarget(this.patches);
    this.quad.render(renderer);
    this.average.uniforms.tLast.value = this.levels[1].texture;
    this.average.uniforms.uStep.value = this.jump ? 1 : 1 - Math.exp(-dt * 1.6);
    this.jump = false;
    this.quad.material = this.average;
    renderer.setRenderTarget(this.levels[0]);
    this.quad.render(renderer);
  }

  dispose(): void {
    this.patches.dispose();
    this.levels.forEach((t) => t.dispose());
    this.patch.dispose();
    this.average.dispose();
    this.quad.dispose();
  }
}

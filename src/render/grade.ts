import { GLSL3, NearestFilter, RawShaderMaterial, type Texture, Vector2, type WebGLRenderer, WebGLRenderTarget } from 'three';
import { FullScreenQuad, Pass } from 'three/addons/postprocessing/Pass.js';
import { LightMeter } from './meter';
import { UPSCALE } from './upscale';

const VERTEX = /* glsl */ `
precision highp float;
uniform mat4 modelViewMatrix;
uniform mat4 projectionMatrix;
attribute vec3 position;
attribute vec2 uv;
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`;

const FRAGMENT = /* glsl */ `
precision highp float;
uniform sampler2D tDiffuse;
uniform sampler2D tMeter;
uniform float uKey;
uniform float uTime;
uniform float uAspect;
uniform vec2 uPixel;
#include <tonemapping_pars_fragment>
#include <colorspace_pars_fragment>
varying vec2 vUv;

float hash( vec2 p ) {
  vec3 q = fract( vec3( p.xyx ) * vec3( 0.1031, 0.1030, 0.0973 ) );
  q += dot( q, q.yzx + 33.33 );
  return fract( ( q.x + q.y ) * q.z );
}

void main() {
  vec2 fromCentre = vUv - 0.5;
  // A lens bends red and blue a little differently towards the edges.
  vec2 fringe = fromCentre * dot( fromCentre, fromCentre ) * 0.0022;
  vec3 hdr = vec3( texture2D( tDiffuse, vUv - fringe ).r, texture2D( tDiffuse, vUv ).g, texture2D( tDiffuse, vUv + fringe ).b );
  // Sharpen as a camera does, against the four neighbours.
  vec3 near = texture2D( tDiffuse, vUv + vec2( uPixel.x, 0.0 ) ).rgb + texture2D( tDiffuse, vUv - vec2( uPixel.x, 0.0 ) ).rgb
    + texture2D( tDiffuse, vUv + vec2( 0.0, uPixel.y ) ).rgb + texture2D( tDiffuse, vUv - vec2( 0.0, uPixel.y ) ).rgb;
  hdr = max( hdr + clamp( hdr - near * 0.25, -0.25 * hdr, 0.25 * hdr ) * 0.35, 0.0 );

  // Half way to a full correction: shade stays darker than sun, but both can be read.
  hdr *= clamp( exp2( ( uKey - texture2D( tMeter, vec2( 0.5 ) ).r ) * 0.5 ), 0.72, 1.9 );
  vec3 c = sRGBTransferOETF( vec4( AgXToneMapping( hdr ), 1.0 ) ).rgb;
  // Same finish as the still renders: more contrast and colour than plain AgX, warm by a trace.
  float l = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) );
  c = mix( vec3( l ), c, 1.22 );
  c = clamp( c, 0.0, 1.0 );
  c = mix( c, c * c * ( 3.0 - 2.0 * c ), 0.42 );
  c *= vec3( 1.012, 1.0, 0.988 );
  float edge = dot( fromCentre * vec2( 1.0, 1.0 / uAspect ), fromCentre * vec2( 1.0, 1.0 / uAspect ) ) / 0.33;
  c *= 1.0 - 0.17 * edge;
  float grain = hash( gl_FragCoord.xy + fract( uTime ) * 371.0 ) + hash( gl_FragCoord.yx + fract( uTime * 1.7 ) * 193.0 ) - 1.0;
  c += grain * 0.022 * ( 0.35 + 0.65 * ( 1.0 - l ) );
  gl_FragColor = vec4( c, 1.0 );
}`;

const SCREEN_VERTEX = /* glsl */ `
in vec3 position;
in vec2 uv;
out vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = vec4( position.xy, 0.0, 1.0 );
}`;

const SCREEN_FRAGMENT = /* glsl */ `
precision highp float;
precision highp int;
uniform sampler2D tPicture;
uniform vec2 uFrom;
in vec2 vUv;
out vec4 colour;
${UPSCALE}
void main() {
  colour = vec4( upscale( vUv ), 1.0 );
}`;

/** log2 of the average brightness that needs no correction: a sunlit view of the campus. */
const KEY = -1.9;

/** Last step: from light to a picture that looks as if a camera took it. */
export class GradePass extends Pass {
  private readonly material = new RawShaderMaterial({
    name: 'grade',
    uniforms: { tDiffuse: { value: null as Texture | null }, tMeter: { value: null as Texture | null }, uKey: { value: KEY }, toneMappingExposure: { value: 1 }, uTime: { value: 0 }, uAspect: { value: 1 }, uPixel: { value: [0, 0] } },
    vertexShader: VERTEX,
    fragmentShader: FRAGMENT,
    depthTest: false,
    depthWrite: false,
  });
  private readonly quad = new FullScreenQuad(this.material);
  private readonly screenMaterial = new RawShaderMaterial({
    name: 'upscale',
    glslVersion: GLSL3,
    uniforms: { tPicture: { value: null as Texture | null }, uFrom: { value: new Vector2(1, 1) } },
    vertexShader: SCREEN_VERTEX,
    fragmentShader: SCREEN_FRAGMENT,
    depthTest: false,
    depthWrite: false,
  });
  private readonly screenQuad = new FullScreenQuad(this.screenMaterial);
  /** The finished picture at the size of the scene, used while that is smaller than the screen. */
  private readonly small = new WebGLRenderTarget(1, 1, { depthBuffer: false, minFilter: NearestFilter, magFilter: NearestFilter });
  private readonly screen = new Vector2();
  readonly meter = new LightMeter();
  /** Grain that moves is distracting for people who ask for less motion. */
  still = false;

  override setSize(width: number, height: number): void {
    this.material.uniforms.uAspect.value = width / Math.max(1, height);
    this.material.uniforms.uPixel.value = [1 / width, 1 / height];
  }

  override render(renderer: WebGLRenderer, writeBuffer: WebGLRenderTarget, readBuffer: WebGLRenderTarget, deltaTime: number): void {
    const u = this.material.uniforms;
    this.meter.measure(renderer, readBuffer.texture, deltaTime);
    u.tMeter.value = this.meter.texture;
    u.tDiffuse.value = readBuffer.texture;
    // At night the scene's own exposure is much higher, so the meter compares with that.
    u.uKey.value = KEY - Math.log2(renderer.toneMappingExposure);
    u.toneMappingExposure.value = renderer.toneMappingExposure;
    if (!this.still) u.uTime.value = (u.uTime.value + deltaTime) % 97;
    const { width, height } = readBuffer;
    const scaled = this.renderToScreen && renderer.getDrawingBufferSize(this.screen).x > width * 1.02;
    if (scaled) this.small.setSize(width, height);
    renderer.setRenderTarget(scaled ? this.small : this.renderToScreen ? null : writeBuffer);
    this.quad.render(renderer);
    if (!scaled) return;
    this.screenMaterial.uniforms.tPicture.value = this.small.texture;
    this.screenMaterial.uniforms.uFrom.value.set(width, height);
    renderer.setRenderTarget(null);
    this.screenQuad.render(renderer);
  }

  override dispose(): void {
    this.material.dispose();
    this.meter.dispose();
    this.quad.dispose();
    this.screenMaterial.dispose();
    this.screenQuad.dispose();
    this.small.dispose();
  }
}

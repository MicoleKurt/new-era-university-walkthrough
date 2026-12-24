import {
  HalfFloatType,
  Matrix4,
  NearestFilter,
  NoBlending,
  type PerspectiveCamera,
  RedFormat,
  ShaderMaterial,
  Vector2,
  type WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import { FullScreenQuad, Pass } from 'three/addons/postprocessing/Pass.js';

const VERTEX = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = vec4( position.xy, 0.0, 1.0 );
}`;

/**
 * Ground-truth ambient occlusion (Jimenez et al. 2016), from the depth buffer alone. three.js
 * dropped its WebGL GTAO pass before r188, so this is a small one of our own.
 */
const AO_FRAGMENT = /* glsl */ `
varying vec2 vUv;
uniform sampler2D tDepth;
uniform vec2 texel;
uniform mat4 projection;
uniform mat4 projectionInverse;
uniform float radius;

const float PI = 3.141592653589793;
const int SLICES = 3;
const int STEPS = 5;

vec3 viewPosition( vec2 uv ) {
  float depth = textureLod( tDepth, uv, 0.0 ).x;
  vec4 p = projectionInverse * vec4( vec3( uv, depth ) * 2.0 - 1.0, 1.0 );
  return p.xyz / p.w;
}

// Takes the smaller depth step on each axis, so normals do not bend around silhouettes.
vec3 viewNormal( vec3 p ) {
  vec3 l = p - viewPosition( vUv - vec2( texel.x, 0.0 ) );
  vec3 r = viewPosition( vUv + vec2( texel.x, 0.0 ) ) - p;
  vec3 d = p - viewPosition( vUv - vec2( 0.0, texel.y ) );
  vec3 u = viewPosition( vUv + vec2( 0.0, texel.y ) ) - p;
  vec3 dx = abs( l.z ) < abs( r.z ) ? l : r;
  vec3 dy = abs( d.z ) < abs( u.z ) ? d : u;
  return normalize( cross( dx, dy ) );
}

void main() {
  if ( textureLod( tDepth, vUv, 0.0 ).x >= 0.99999 ) { gl_FragColor = vec4( 1.0 ); return; }
  vec3 p = viewPosition( vUv );
  vec3 n = viewNormal( p );
  vec3 v = normalize( - p );
  float reach = clamp( radius * projection[ 1 ][ 1 ] * 0.5 / - p.z, 0.0, 0.18 );
  if ( reach < texel.y * 2.0 ) { gl_FragColor = vec4( 1.0 ); return; }
  float aspect = texel.x / texel.y;

  float noise = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );
  float jitter = fract( noise * 7.0 + 0.37 );
  float visibility = 0.0;

  for ( int s = 0; s < SLICES; s ++ ) {
    float phi = ( float( s ) + noise ) * PI / float( SLICES );
    vec2 omega = vec2( cos( phi ), sin( phi ) );
    vec3 dir = vec3( omega, 0.0 );
    vec3 ortho = dir - dot( dir, v ) * v;
    vec3 axis = normalize( cross( dir, v ) );
    vec3 projected = n - axis * dot( n, axis );
    float projectedLength = max( length( projected ), 1e-4 );
    float cosGamma = clamp( dot( projected, v ) / projectedLength, -1.0, 1.0 );
    float gamma = sign( dot( ortho, projected ) ) * acos( cosGamma );

    float horizon[ 2 ];
    for ( int side = 0; side < 2; side ++ ) {
      float direction = side == 0 ? -1.0 : 1.0;
      float lowest = cos( gamma + direction * PI * 0.5 );
      float best = lowest;
      for ( int i = 0; i < STEPS; i ++ ) {
        float t = ( float( i ) + jitter ) / float( STEPS );
        vec2 offset = omega * direction * max( t * t * reach, texel.y * float( i + 1 ) );
        vec3 delta = viewPosition( vUv + vec2( offset.x * aspect, offset.y ) ) - p;
        float len = length( delta );
        float weight = clamp( 1.0 - ( len * len ) / ( radius * radius ), 0.0, 1.0 );
        best = max( best, mix( lowest, dot( delta, v ) / max( len, 1e-4 ), weight ) );
      }
      horizon[ side ] = direction * acos( clamp( best, -1.0, 1.0 ) );
    }
    float h0 = gamma + max( horizon[ 0 ] - gamma, - PI * 0.5 );
    float h1 = gamma + min( horizon[ 1 ] - gamma, PI * 0.5 );
    float arc = ( cosGamma + 2.0 * h0 * sin( gamma ) - cos( 2.0 * h0 - gamma ) )
              + ( cosGamma + 2.0 * h1 * sin( gamma ) - cos( 2.0 * h1 - gamma ) );
    visibility += projectedLength * arc * 0.25;
  }
  gl_FragColor = vec4( clamp( visibility / float( SLICES ), 0.0, 1.0 ), 0.0, 0.0, 1.0 );
}`;

/** Depth-aware blur and composite in one step. Bright pixels keep their light: AO is for ambient. */
const COMPOSITE_FRAGMENT = /* glsl */ `
varying vec2 vUv;
uniform sampler2D tColor;
uniform sampler2D tDepth;
uniform sampler2D tAo;
uniform vec2 aoTexel;
uniform mat4 projectionInverse;
uniform float strength;

float viewZ( vec2 uv ) {
  float depth = textureLod( tDepth, uv, 0.0 ).x;
  vec4 p = projectionInverse * vec4( vec3( uv, depth ) * 2.0 - 1.0, 1.0 );
  return - p.z / p.w;
}

void main() {
  vec4 color = texture2D( tColor, vUv );
  float z = viewZ( vUv );
  float sum = 0.0;
  float total = 0.0;
  for ( int x = -2; x <= 2; x ++ ) for ( int y = -2; y <= 2; y ++ ) {
    vec2 uv = vUv + vec2( x, y ) * aoTexel;
    float w = exp( - abs( viewZ( uv ) - z ) / ( 0.05 + z * 0.012 ) );
    sum += textureLod( tAo, uv, 0.0 ).r * w;
    total += w;
  }
  float ao = sum / max( total, 1e-4 );
  float luminance = dot( color.rgb, vec3( 0.2126, 0.7152, 0.0722 ) );
  float amount = strength * ( 1.0 - 0.55 * smoothstep( 0.3, 1.4, luminance ) ) * ( 1.0 - smoothstep( 70.0, 130.0, z ) );
  gl_FragColor = vec4( color.rgb * mix( 1.0, ao, amount ), color.a );
}`;

export class GtaoPass extends Pass {
  private readonly target = new WebGLRenderTarget(1, 1, {
    type: HalfFloatType,
    format: RedFormat,
    depthBuffer: false,
    minFilter: NearestFilter,
    magFilter: NearestFilter,
  });
  private readonly aoMaterial = new ShaderMaterial({
    name: 'Gtao',
    vertexShader: VERTEX,
    fragmentShader: AO_FRAGMENT,
    depthTest: false,
    depthWrite: false,
    blending: NoBlending,
    uniforms: {
      tDepth: { value: null },
      texel: { value: new Vector2() },
      projection: { value: new Matrix4() },
      projectionInverse: { value: new Matrix4() },
      radius: { value: 0.9 },
    },
  });
  private readonly compositeMaterial = new ShaderMaterial({
    name: 'GtaoComposite',
    vertexShader: VERTEX,
    fragmentShader: COMPOSITE_FRAGMENT,
    depthTest: false,
    depthWrite: false,
    blending: NoBlending,
    uniforms: {
      tColor: { value: null },
      tDepth: { value: null },
      tAo: { value: this.target.texture },
      aoTexel: { value: new Vector2() },
      projectionInverse: { value: new Matrix4() },
      strength: { value: 0.85 },
    },
  });
  private readonly quad = new FullScreenQuad();

  constructor(private readonly camera: PerspectiveCamera) {
    super();
  }

  override setSize(width: number, height: number): void {
    const w = Math.max(1, Math.round(width / 2));
    const h = Math.max(1, Math.round(height / 2));
    this.target.setSize(w, h);
    this.aoMaterial.uniforms.texel.value.set(1 / w, 1 / h);
    this.compositeMaterial.uniforms.aoTexel.value.set(1 / w, 1 / h);
  }

  override render(renderer: WebGLRenderer, writeBuffer: WebGLRenderTarget, readBuffer: WebGLRenderTarget): void {
    const ao = this.aoMaterial.uniforms;
    ao.tDepth.value = readBuffer.depthTexture;
    ao.projection.value.copy(this.camera.projectionMatrix);
    ao.projectionInverse.value.copy(this.camera.projectionMatrixInverse);
    this.quad.material = this.aoMaterial;
    renderer.setRenderTarget(this.target);
    this.quad.render(renderer);

    const out = this.compositeMaterial.uniforms;
    out.tColor.value = readBuffer.texture;
    out.tDepth.value = readBuffer.depthTexture;
    out.projectionInverse.value.copy(this.camera.projectionMatrixInverse);
    this.quad.material = this.compositeMaterial;
    renderer.setRenderTarget(this.renderToScreen ? null : writeBuffer);
    this.quad.render(renderer);
  }

  override dispose(): void {
    this.target.dispose();
    this.aoMaterial.dispose();
    this.compositeMaterial.dispose();
    this.quad.dispose();
  }
}

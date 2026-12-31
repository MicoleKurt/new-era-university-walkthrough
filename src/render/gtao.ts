import { HalfFloatType, Matrix4, NearestFilter, type PerspectiveCamera, RGFormat, type Texture, type WebGLRenderer } from 'three';
import { buffer, Screen } from './screen';

/**
 * Ground-truth ambient occlusion (Jimenez et al. 2016), from the depth buffer alone. Writes the share of the surroundings that is
 * open, and the distance, which keeps the blur on its own surface.
 */
const OPEN = /* glsl */ `
uniform highp sampler2D tDepth;
uniform vec2 texel;
uniform float uZoom;
uniform mat4 projectionInverse;
uniform float radius;

const float PI = 3.141592653589793;
uniform int uSlices;
uniform int uSteps;
uniform float uTurn; // another set of rays in every frame, see render/temporal.ts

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
  outColor = vec4( 1.0, 1e4, 0.0, 1.0 );
  if ( textureLod( tDepth, vUv, 0.0 ).x >= 0.99999 ) return;
  vec3 p = viewPosition( vUv );
  vec3 n = viewNormal( p );
  vec3 v = normalize( - p );
  float reach = clamp( radius * uZoom * 0.5 / - p.z, 0.0, 0.18 );
  outColor.g = - p.z;
  if ( reach < texel.y * 2.0 ) return;
  float aspect = texel.x / texel.y;

  float noise = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) + uTurn );
  float jitter = fract( noise * 7.0 + 0.37 );
  float visibility = 0.0;

  for ( int s = 0; s < uSlices; s ++ ) {
    float phi = ( float( s ) + noise ) * PI / float( uSlices );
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
      for ( int i = 0; i < uSteps; i ++ ) {
        float t = ( float( i ) + jitter ) / float( uSteps );
        vec2 offset = omega * direction * max( t * t * reach, texel.y * float( i + 1 ) );
        vec3 delta = viewPosition( vUv + vec2( offset.x * aspect, offset.y ) ) - p;
        float len = length( delta );
        // Paint on a road and the steps of the depth buffer do not rise far enough to shade anything.
        if ( dot( delta, n ) < 0.012 - 0.0012 * p.z ) continue;
        float weight = clamp( 1.0 - ( len * len ) / ( radius * radius ), 0.0, 1.0 );
        float found = mix( lowest, dot( delta, v ) / max( len, 1e-4 ), weight );
        // Behind a blade of grass or a wire it is open again, so what follows takes back a part of what the blade hid.
        best = found > best ? found : mix( best, found, 0.15 );
      }
      horizon[ side ] = direction * acos( clamp( best, -1.0, 1.0 ) );
    }
    float h0 = gamma + max( horizon[ 0 ] - gamma, - PI * 0.5 );
    float h1 = gamma + min( horizon[ 1 ] - gamma, PI * 0.5 );
    float arc = ( cosGamma + 2.0 * h0 * sin( gamma ) - cos( 2.0 * h0 - gamma ) )
              + ( cosGamma + 2.0 * h1 * sin( gamma ) - cos( 2.0 * h1 - gamma ) );
    visibility += projectedLength * arc * 0.25;
  }
  // Light that bounces between the surfaces of a corner brightens it again (Jimenez et al. 2016, for a grey of one half). Only tight gaps stay
  // dark, and they need it: a thing without a dark line where it meets the floor seems to float. So a half of the brightening is enough.
  float open = clamp( visibility / float( uSlices ), 0.0, 1.0 );
  outColor.r = mix( open, max( open, ( ( open * 0.688 - 1.756 ) * open + 2.068 ) * open ), 0.5 );
}`;

const SMOOTH = /* glsl */ `
uniform sampler2D tFrom;
uniform vec2 uStep;
void main() {
  vec2 mid = texture( tFrom, vUv ).rg;
  float sum = mid.r * 2.0, total = 2.0;
  for ( int i = -3; i <= 3; i ++ ) {
    if ( i == 0 ) continue;
    vec2 q = texture( tFrom, vUv + uStep * float( i ) ).rg;
    float w = max( 0.0, 1.0 - abs( q.g - mid.g ) / ( 0.05 + mid.g * 0.02 ) );
    sum += q.r * w;
    total += w;
  }
  outColor = vec4( sum / total, mid.g, 0.0, 1.0 );
}`;

/** Contact shadows. The traced light knows large corners already, so this looks only at what is within half a metre. */
export class Occlusion {
  private readonly targets = [buffer(HalfFloatType, RGFormat), buffer(HalfFloatType, RGFormat)];
  private readonly open = new Screen('occlusion', OPEN, { tDepth: null, texel: [0, 0], uZoom: 1, projectionInverse: new Matrix4(), radius: 0.55, uSlices: 3, uSteps: 5, uTurn: 0 });
  private readonly smooth = new Screen('occlusion-smooth', SMOOTH, { tFrom: null, uStep: [0, 0] });

  constructor() {
    for (const t of this.targets) t.texture.minFilter = t.texture.magFilter = NearestFilter;
  }

  get texture(): Texture {
    return this.targets[0].texture;
  }
  get size(): [number, number] {
    return [this.targets[0].width, this.targets[0].height];
  }

  setSize(width: number, height: number): void {
    for (const t of this.targets) t.setSize(Math.ceil(width / 2), Math.ceil(height / 2));
  }

  /** `fine`: all directions that a strong card can look into. Otherwise two rays for each point, and the gathered picture smooths their noise. */
  render(renderer: WebGLRenderer, depth: Texture, camera: PerspectiveCamera, fine: boolean): void {
    const [a, b] = this.targets;
    const u = this.open.uniforms;
    u.tDepth.value = depth;
    u.uTurn.value = ((u.uTurn.value as number) + 0.618034) % 1;
    u.uSlices.value = fine ? 3 : 1;
    u.uSteps.value = fine ? 5 : 4;
    u.texel.value = [1 / a.width, 1 / a.height];
    u.uZoom.value = camera.projectionMatrix.elements[5];
    (u.projectionInverse.value as Matrix4).copy(camera.projectionMatrixInverse);
    this.open.draw(renderer, a);
    for (const [from, to, step] of [[a, b, [1 / a.width, 0]], [b, a, [0, 1 / a.height]]] as const) {
      this.smooth.uniforms.tFrom.value = from.texture;
      this.smooth.uniforms.uStep.value = step;
      this.smooth.draw(renderer, to);
    }
  }

  get screens(): Screen[] {
    return [this.open, this.smooth];
  }

  /** Frees the pictures. They come back when they are drawn again. */
  rest(): void {
    this.targets.forEach((t) => t.dispose());
  }

  dispose(): void {
    this.targets.forEach((t) => t.dispose());
    this.open.dispose();
    this.smooth.dispose();
  }
}

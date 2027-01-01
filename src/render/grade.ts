import type { Texture, WebGLRenderer, WebGLRenderTarget } from 'three';
import { Screen } from './screen';

/** log2 of the average brightness that needs no correction: a sunlit view of the campus. */
export const KEY = -1.9;

/*
 * The same steps as develop() in blender/shot.py: half automatic exposure and white balance, stray light, colour filters, areas in the
 * shade lifted and bright sky held back, a curve on which white gets white. The traced pictures of the tour are stored as linear light and
 * pass through here as well, so they always match the live view. The numbers were tuned against measured frames of phone videos of the
 * campus: the darkest hundredth of a picture is almost black (3 of 100), sunlit concrete and sky run hot, painted walls keep their tint up
 * to white, a clear sky is bluer than the light it gives, leaves are calm. Shadows that never get dark are what makes a picture look drawn.
 */
const FRAGMENT = /* glsl */ `
uniform sampler2D tScene, tMeter, tGlare, tAreas;
uniform float uKey, uExposure, uGlare, uNight, uAspect;
#ifdef OCCLUSION
  uniform sampler2D tOcclusion;
  uniform highp sampler2D tDepth;
  uniform vec2 uHalf;
  uniform vec2 uRange;
  uniform float uOcclusion;
  uniform float uPixel;

  /** Occlusion was found at half the size. Takes it from the neighbours that lie on the same surface. */
  float occlusion( float light ) {
    float depth = texelFetch( tDepth, ivec2( gl_FragCoord.xy ), 0 ).x;
    if ( depth >= 0.99999 ) return 1.0;
    float z = uRange.x * uRange.y / ( uRange.y - depth * ( uRange.y - uRange.x ) );
    if ( z > 90.0 ) return 1.0;
    vec2 at = vUv / uHalf - 0.5, base = floor( at ), f = at - base;
    float sum = 0.0, total = 1e-4;
    for ( int i = 0; i < 4; i ++ ) {
      vec2 corner = vec2( i & 1, i >> 1 );
      vec2 q = texelFetch( tOcclusion, ivec2( clamp( base + corner, vec2( 0.0 ), 1.0 / uHalf - 1.0 ) ), 0 ).rg;
      vec2 near = mix( 1.0 - f, f, corner );
      float w = ( near.x * near.y + 0.02 ) / ( 0.02 + abs( q.y - z ) / ( 0.03 + z * 0.02 ) );
      sum += q.x * w;
      total += w;
    }
    // Sunlit surfaces keep their light: only the light from the sky is blocked.
    float amount = uOcclusion * ( 1.0 - 0.6 * smoothstep( 0.25, 1.0, light ) ) * ( 1.0 - smoothstep( 50.0, 90.0, z ) );
    return mix( 1.0, sum / total, amount );
  }

  /**
   * Edges of walls, steps and frames are worn round and catch the light. Depth values run straight over a flat face, so what is left of
   * their second difference shows where a face turns away. Strands and leaves in front of something far away do not count.
   */
  float wornEdge() {
    ivec2 at = ivec2( gl_FragCoord.xy );
    float depth = texelFetch( tDepth, at, 0 ).x;
    if ( depth >= 0.99999 ) return 1.0;
    float z = uRange.x * uRange.y / ( uRange.y - depth * ( uRange.y - uRange.x ) );
    if ( z > 14.0 ) return 1.0;
    ivec2 size = textureSize( tDepth, 0 );
    float pixel = z * uPixel; // metres
    int r = int( clamp( 0.006 / pixel + 0.5, 1.0, 5.0 ) );
    float toMetres = z * z * ( uRange.y - uRange.x ) / ( uRange.x * uRange.y ), most = 0.0;
    for ( int k = 0; k < 2; k ++ ) {
      ivec2 way = k == 0 ? ivec2( r, 0 ) : ivec2( 0, r );
      ivec2 a = clamp( at - way, ivec2( 0 ), size - 1 ), b = clamp( at + way, ivec2( 0 ), size - 1 );
      float bend = ( texelFetch( tDepth, a, 0 ).x + texelFetch( tDepth, b, 0 ).x - 2.0 * depth ) * toMetres / ( 2.0 * float( r ) * pixel );
      most = max( most, smoothstep( 0.12, 0.6, bend ) * ( 1.0 - smoothstep( 2.0, 4.0, bend ) ) );
    }
    return 1.0 + 0.2 * most * ( 1.0 - smoothstep( 6.0, 14.0, z ) );
  }

  /** In a hollow of skin light goes from skin to skin and through it, so it gets red-brown there and less dark than on paint. */
  vec3 warmed( float open, float skin ) { return pow( vec3( max( open, 1e-3 ) ), mix( vec3( 1.0 ), vec3( 0.64, 0.86, 0.95 ), skin ) ); }
#endif

const vec3 LUMA = vec3( 0.2126, 0.7152, 0.0722 );
/** How much bright areas are held back. */
const float HOLD = 0.06;
/** Up to here light is drawn as it is. Above, it rolls off towards white. */
const float KNEE = 0.55;

const float TOE = 0.07;

/** Contrast of the finished picture. */
vec3 curve( vec3 c ) {
  c = mix( c, c * c * ( 3.0 - 2.0 * c ), 0.9 );
  vec3 dark = ( 1.0 - c ) * ( 1.0 - c );
  return max( c - TOE * ( 1.0 - 0.8 * uNight ) * dark * dark * dark, 0.0 ); // Black gets black.
}

void main() {
  vec4 drawn = texture( tScene, vUv );
  vec3 x = drawn.rgb;
  // People leave a mark in the fourth channel, see skin.ts.
  bool person = drawn.a > 0.985 && drawn.a < 0.997;
  #ifdef OCCLUSION
    // The edges of the triangles of people are not worn edges: they drew bright wires across cheeks and shirts.
    x *= warmed( occlusion( dot( x, LUMA ) ), person && drawn.a < 0.991 ? 1.0 : 0.0 );
    if ( ! person ) x *= wornEdge();
  #endif
  vec3 meter = texture( tMeter, vec2( 0.5 ) ).rgb;
  // Dark places are brightened more than bright ones are dimmed: a white corridor stays white, and midday runs a little hot.
  float off = uKey - meter.x;
  float gain = uExposure * exp2( 0.1 - 0.16 * uNight + clamp( off * ( off > 0.0 ? 0.55 + 0.05 * uNight : mix( 0.3, 0.6, uNight ) ), -1.3, 1.3 ) );
  // White balance: takes back a part of a cast. Most of warm light stays, or grass and lamps would lose their colour.
  float blue = 0.35 * clamp( meter.y, 0.0, 0.6 ) + 0.3 * ( 1.0 - uNight ) * clamp( meter.y, -0.5, 0.0 );
  x = mix( min( x, 12.0 ), texture( tGlare, vUv ).rgb, uGlare ) * gain * vec3( exp2( blue ), 1.0, exp2( - blue ) );
  x = max( vec3( dot( x, vec3( 1.03, -0.01, -0.02 ) ), dot( x, vec3( -0.01, 0.97, 0.04 ) ), x.b ), 0.0 );

  float own = log2( max( dot( x, LUMA ), 1e-4 ) ), shift = log2( gain );
  vec2 fit = texture( tAreas, vUv ).rg;
  float area = fit.x * ( own - shift ) + fit.y + shift;
  float lift = mix( 0.1, 0.12, uNight ) * 4.5 * tanh( max( -1.2 - area, 0.0 ) / 4.5 ) - HOLD * max( area + 1.2, 0.0 );
  x *= exp2( lift + 0.1 * ( own - area ) );
  // Shade gets its light from the sky, and a camera set for the sun shows that.
  x *= 1.0 + 0.03 * ( 1.0 - uNight ) * ( 1.0 - smoothstep( -4.2, -1.6, area ) ) * vec3( -1.0, 0.0, 1.6 );

  x = mix( x, KNEE + ( 1.0 - KNEE ) * ( 1.0 - exp( ( KNEE - x ) / ( 1.0 - KNEE ) ) ), step( KNEE, x ) );
  vec3 c = mix( 12.92 * x, 1.055 * pow( max( x, 1e-6 ), vec3( 1.0 / 2.4 ) ) - 0.055, step( 0.0031308, x ) );
  // Paint and plastic come out calmer and a little darker than their pure colour, leaves less green. Lamps at night keep their colour.
  float most = max( c.r, max( c.g, c.b ) ), least = min( c.r, min( c.g, c.b ) ), day = 1.0 - uNight;
  float vivid = day * smoothstep( 0.45, 1.0, ( most - least ) / max( most, 1e-3 ) );
  float leaf = day * smoothstep( 0.0, 0.25, ( c.g - max( c.r, c.b ) ) / max( most, 1e-3 ) );
  float strong = ( most - least ) / max( most, 1e-3 );
  // Blue paint is calmer in every photo than its pure colour. The sky is brighter and stays.
  float tarp = day * smoothstep( 0.3, 0.55, strong ) * smoothstep( 0.0, 0.15, c.b - max( c.r, c.g ) ) * ( 1.0 - smoothstep( 0.4, 0.6, dot( c, LUMA ) ) );
  // Red paint in the sun leans towards orange.
  float red = 0.08 * day * smoothstep( 0.12, 0.5, ( c.r - max( c.g, c.b ) ) / max( most, 1e-3 ) ) * ( c.r - c.b );
  c.gb += red * vec2( 1.0, 0.4 );
  c = clamp( mix( vec3( dot( c, LUMA ) ), c, 0.92 - 0.18 * vivid - 0.16 * leaf - 0.24 * tarp ) * ( 1.0 - 0.1 * vivid ), 0.0, 1.0 );
  // A clear sky gets its blue, and bright walls keep the tint that the way to white would take from them. In the dark a phone sees little colour.
  float luma = dot( c, LUMA );
  float azure = day * smoothstep( 0.04, 0.3, ( c.b - c.r ) / max( most, 1e-3 ) ) * smoothstep( -0.02, 0.04, c.b - c.g );
  c.g -= 0.08 * azure * max( c.b - c.r, 0.0 );
  float sky = 0.35 * azure * ( 1.0 - smoothstep( 0.35, 0.6, strong ) ) * ( 1.0 - smoothstep( 0.6, 0.85, luma ) );
  float wall = 0.4 * smoothstep( 0.5, 0.9, luma ) * smoothstep( 0.0, 0.06, c.r - c.b ) * ( 1.0 - smoothstep( 0.3, 0.55, strong ) );
  c = clamp( luma + ( c - luma ) * ( 1.0 + sky + day * wall - 0.5 * uNight * ( 1.0 - smoothstep( 0.08, 0.35, luma ) ) ), 0.0, 1.0 );
  c = curve( c );
  // Every picture gets its white: if even the brightest patch stays grey, what is bright moves up. Dark and middle tones stay.
  float t = max( meter.z * gain, 1e-4 );
  t *= exp2( - HOLD * max( log2( t ) + 1.2, 0.0 ) );
  t = t < KNEE ? t : KNEE + ( 1.0 - KNEE ) * ( 1.0 - exp( ( KNEE - t ) / ( 1.0 - KNEE ) ) );
  t = 1.055 * pow( t, 1.0 / 2.4 ) - 0.055;
  t = curve( vec3( t ) ).x;
  float white = t > 0.6 ? clamp( 1.0 - 0.025 / max( 1.0 - t, 0.025 ), 0.0, 0.8 ) : 0.0;
  float k = clamp( ( dot( c, LUMA ) - 0.55 ) / 0.4, 0.0, 1.0 );
  c = 1.0 - ( 1.0 - c ) * ( 1.0 - white * 0.6 * ( 1.0 - uNight ) * k * k * ( 3.0 - 2.0 * k ) );
  vec2 fromCentre = ( vUv - 0.5 ) * vec2( 1.0, 1.0 / uAspect );
  // Eight bits show steps in a clear sky unless a trace of noise hides them.
  float noise = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ) - 0.5;
  outColor = vec4( c * ( 1.0 - 0.06 * dot( fromCentre, fromCentre ) / 0.33 ) + noise / 255.0, person ? ( drawn.a < 0.991 ? 0.0 : 0.5 ) : 1.0 ); // the steps after this one know people by it, too
}`;

export interface Light {
  scene: Texture;
  meter: Texture;
  glare: Texture;
  areas: Texture;
}
export interface Contact {
  texture: Texture;
  depth: Texture;
  size: [number, number];
  range: [number, number];
  strength: number;
  /** Metres that one pixel covers at a distance of one metre. */
  pixel: number;
}

/** Develops linear light into the picture of a phone. */
export class Grade {
  private readonly plain = this.step(false);
  private contact: Screen | null = null;

  /** The step that also lays contact shadows over the scene. */
  get withContact(): Screen {
    return (this.contact ??= this.step(true));
  }

  render(renderer: WebGLRenderer, target: WebGLRenderTarget, light: Light, exposure: number, night: number, contact: Contact | null): void {
    const screen = contact ? this.withContact : this.plain;
    const u = screen.uniforms;
    u.tScene.value = light.scene;
    u.tMeter.value = light.meter;
    u.tGlare.value = light.glare;
    u.tAreas.value = light.areas;
    // At night the scene's own exposure is much higher, so the meter compares with that.
    u.uKey.value = KEY - Math.log2(exposure);
    u.uExposure.value = exposure;
    // By day a trace of the sky strays into the shadows. At night lamps glow.
    u.uGlare.value = 0.01 + 0.07 * night;
    u.uNight.value = night;
    u.uAspect.value = target.width / target.height;
    if (contact) {
      u.tOcclusion.value = contact.texture;
      u.tDepth.value = contact.depth;
      u.uHalf.value = [1 / contact.size[0], 1 / contact.size[1]];
      u.uRange.value = contact.range;
      u.uOcclusion.value = contact.strength;
      u.uPixel.value = contact.pixel;
    }
    screen.draw(renderer, target);
  }

  dispose(): void {
    this.plain.dispose();
    this.contact?.dispose();
  }

  private step(contact: boolean): Screen {
    const uniforms = { tScene: null, tMeter: null, tGlare: null, tAreas: null, uKey: KEY, uExposure: 1, uGlare: 0, uNight: 0, uAspect: 1 };
    if (!contact) return new Screen('grade', FRAGMENT, uniforms);
    return new Screen('grade-contact', FRAGMENT, { ...uniforms, tOcclusion: null, tDepth: null, uHalf: [1, 1], uRange: [0.1, 1000], uOcclusion: 0, uPixel: 0.001 }, { OCCLUSION: 1 });
  }
}

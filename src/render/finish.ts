import type { WebGLRenderer, WebGLRenderTarget } from 'three';
import { Screen } from './screen';
import { UPSCALE } from './upscale';

const ENLARGE = /* glsl */ `
uniform sampler2D tPicture;
uniform vec2 uFrom;
${UPSCALE}
void main() { outColor = vec4( upscale( vUv ), 1.0 ); }`;

/** Sharpens without halos (RCAS, from the same source as upscale.ts), then adds what is left of a phone's noise. */
const FINISH = /* glsl */ `
uniform sampler2D tFrom;
uniform float uSharp, uTime;

float hash( vec2 p ) {
  vec3 q = fract( vec3( p.xyx ) * vec3( 0.1031, 0.1030, 0.0973 ) );
  q += dot( q, q.yzx + 33.33 );
  return fract( ( q.x + q.y ) * q.z );
}

void main() {
  ivec2 at = ivec2( gl_FragCoord.xy ), last = textureSize( tFrom, 0 ) - 1;
  vec3 e = texelFetch( tFrom, at, 0 ).rgb;
  vec3 b = texelFetch( tFrom, min( at + ivec2( 0, 1 ), last ), 0 ).rgb, d = texelFetch( tFrom, max( at - ivec2( 1, 0 ), ivec2( 0 ) ), 0 ).rgb;
  vec3 f = texelFetch( tFrom, min( at + ivec2( 1, 0 ), last ), 0 ).rgb, h = texelFetch( tFrom, max( at - ivec2( 0, 1 ), ivec2( 0 ) ), 0 ).rgb;
  vec3 low = min( min( b, d ), min( f, h ) ), high = max( max( b, d ), max( f, h ) );
  vec3 room = max( - min( low, e ) / max( 4.0 * high, 1e-4 ), ( 1.0 - max( high, e ) ) / min( 4.0 * low - 4.0, -1e-4 ) );
  float lobe = clamp( max( room.r, max( room.g, room.b ) ), -0.1875, 0.0 ) * uSharp;
  vec3 c = ( e + ( b + d + f + h ) * lobe ) / ( 4.0 * lobe + 1.0 );

  // Phones smooth their noise, so it comes in soft spots, not in single pixels.
  vec2 p = gl_FragCoord.xy / 1.8 + floor( fract( uTime ) * 24.0 ) * vec2( 37.0, 17.0 ), cell = floor( p ), t = p - cell;
  float spots = mix( mix( hash( cell ), hash( cell + vec2( 1.0, 0.0 ) ), t.x ), mix( hash( cell + vec2( 0.0, 1.0 ) ), hash( cell + 1.0 ), t.x ), t.y ) - 0.5;
  float fine = hash( gl_FragCoord.xy + 91.0 ) - 0.5;
  c += spots * 0.011 * ( 1.0 - 0.6 * c.g ) + fine / 255.0;
  outColor = vec4( c, 1.0 );
}`;

/** Brings the developed picture onto the canvas, whatever size it was drawn at. */
export class Finish {
  private readonly enlarge = new Screen('enlarge', ENLARGE, { tPicture: null, uFrom: [1, 1] });
  private readonly finish = new Screen('finish', FINISH, { tFrom: null, uSharp: 0.4, uTime: 0 });
  /** Grain that moves is distracting for people who ask for less motion. */
  still = false;

  /** `gathered`: the picture comes from several frames, which softens it a little. `large`: a picture with the canvas's size, needed only if `from` is smaller. */
  render(renderer: WebGLRenderer, from: WebGLRenderTarget, large: WebGLRenderTarget, dt: number, gathered = false): void {
    const grown = from.width !== large.width || from.height !== large.height;
    if (grown) {
      const u = this.enlarge.uniforms;
      u.tPicture.value = from.texture;
      u.uFrom.value = [from.width, from.height];
      this.enlarge.draw(renderer, large);
    }
    const u = this.finish.uniforms;
    u.tFrom.value = (grown ? large : from).texture;
    u.uSharp.value = gathered ? 0.45 : grown ? 0.8 : 0.35;
    if (!this.still) u.uTime.value = (u.uTime.value + dt) % 1;
    this.finish.draw(renderer, null);
  }

  dispose(): void {
    this.enlarge.dispose();
    this.finish.dispose();
  }
}

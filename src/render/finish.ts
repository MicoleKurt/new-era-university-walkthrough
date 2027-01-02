import type { WebGLRenderer, WebGLRenderTarget } from 'three';
import { Screen } from './screen';
import { UPSCALE } from './upscale';

const ENLARGE = /* glsl */ `
uniform sampler2D tPicture;
uniform vec2 uFrom;
${UPSCALE}
void main() { outColor = vec4( upscale( vUv ), texture( tPicture, vUv ).a ); }`;

/**
 * What a phone does to its video. Edges are sharpened without halos (RCAS, from the same source as upscale.ts), and faint texture between
 * them is smoothed, as noise reduction and compression do. Towards the corners the lens is softer. Then comes what is left of the noise:
 * smooth patches in video frames of the campus vary by 0.3 levels of 255, seldom by more.
 */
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
  vec4 drawn = texelFetch( tFrom, at, 0 );
  vec3 e = drawn.rgb;
  vec3 b = texelFetch( tFrom, min( at + ivec2( 0, 1 ), last ), 0 ).rgb, d = texelFetch( tFrom, max( at - ivec2( 1, 0 ), ivec2( 0 ) ), 0 ).rgb;
  vec3 f = texelFetch( tFrom, min( at + ivec2( 1, 0 ), last ), 0 ).rgb, h = texelFetch( tFrom, max( at - ivec2( 0, 1 ), ivec2( 0 ) ), 0 ).rgb;
  vec3 low = min( min( b, d ), min( f, h ) ), high = max( max( b, d ), max( f, h ) );
  vec3 room = max( - min( low, e ) / max( 4.0 * high, 1e-4 ), ( 1.0 - max( high, e ) ) / min( 4.0 * low - 4.0, -1e-4 ) );
  // A phone knows a face when it sees one and leaves its skin alone. Sharpened, a face three metres away looks painted.
  float skin = 1.0 - smoothstep( 0.1, 0.4, drawn.a );
  float lobe = clamp( max( room.r, max( room.g, room.b ) ), -0.1875, 0.0 ) * uSharp * ( 1.0 - 0.7 * skin );
  vec3 c = ( e + ( b + d + f + h ) * lobe ) / ( 4.0 * lobe + 1.0 );
  float busy = smoothstep( 0.02, 0.09, max( high.g, e.g ) - min( low.g, e.g ) );
  // Nor does it smooth it: pores and lips stay.
  c = mix( e * 0.6 + ( b + d + f + h ) * 0.1, c, max( 0.35 + 0.65 * busy, 0.9 * skin ) );
  // 0 up to two thirds of the way out, 1 in the corners. There the lens is soft, and red and blue lie a fraction of a pixel apart.
  vec2 out_ = vUv * 2.0 - 1.0;
  float corner = smoothstep( 0.9, 2.0, dot( out_, out_ ) );
  c = mix( c, e * 0.5 + ( b + d + f + h ) * 0.125, 0.75 * corner );
  vec2 fringe = 0.3 * corner * abs( out_ );
  vec3 across = out_.x > 0.0 ? f - d : d - f, along = out_.y > 0.0 ? b - h : h - b;
  c.r -= 0.5 * ( across.r * fringe.x + along.r * fringe.y );
  c.b += 0.5 * ( across.b * fringe.x + along.b * fringe.y );

  // Phones smooth their noise, so it comes in soft spots, not in single pixels.
  vec2 p = gl_FragCoord.xy / 1.8 + floor( fract( uTime ) * 24.0 ) * vec2( 37.0, 17.0 ), cell = floor( p ), t = p - cell;
  float spots = mix( mix( hash( cell ), hash( cell + vec2( 1.0, 0.0 ) ), t.x ), mix( hash( cell + vec2( 0.0, 1.0 ) ), hash( cell + 1.0 ), t.x ), t.y ) - 0.5;
  float fine = hash( gl_FragCoord.xy + 91.0 ) - 0.5;
  // More of it in the shade.
  c += spots * mix( 0.0075, 0.0025, smoothstep( 0.05, 0.85, c.g ) ) + fine / 255.0;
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
    u.uSharp.value = gathered ? 0.35 : grown ? 0.8 : 0.35;
    if (!this.still) u.uTime.value = (u.uTime.value + dt) % 1;
    this.finish.draw(renderer, null);
  }

  dispose(): void {
    this.enlarge.dispose();
    this.finish.dispose();
  }
}

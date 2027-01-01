import { Matrix4, type PerspectiveCamera, type Texture, UnsignedByteType, Vector3, Vector4, type WebGLRenderer, type WebGLRenderTarget } from 'three';
import { buffer, Screen } from './screen';

/** Seconds that the shutter stays open, as on a phone in the shade. */
const SHUTTER = 1 / 170;
export const MOVERS = 6;

/**
 * Smears the picture along the way each point moved while the shutter was open. The way comes from the depth and the last two camera
 * positions. The visitor walks with the camera and stays sharp; vehicles add their own movement.
 */
const SMEAR = /* glsl */ `
uniform sampler2D tPicture;
uniform highp sampler2D tDepth;
uniform mat4 uToWorld, uBefore;
uniform vec3 uPlayer;
uniform vec4 uMovers[ ${MOVERS} ]; // place and half length
uniform vec3 uWays[ ${MOVERS} ]; // metres in this frame
uniform float uShare;

vec3 place( vec2 uv ) {
  vec4 p = uToWorld * vec4( vec3( uv, textureLod( tDepth, uv, 0.0 ).x ) * 2.0 - 1.0, 1.0 );
  return p.xyz / p.w;
}
bool own( vec3 p ) {
  vec3 d = p - uPlayer;
  return dot( d.xz, d.xz ) < 0.45 && d.y > 0.04 && d.y < 2.1;
}

void main() {
  vec3 here = texture( tPicture, vUv ).rgb;
  outColor = vec4( here, 1.0 );
  vec3 p = place( vUv );
  if ( own( p ) ) return;
  vec3 was = p;
  for ( int i = 0; i < ${MOVERS}; i ++ ) {
    vec3 d = p - uMovers[ i ].xyz;
    if ( dot( d.xz, d.xz ) < uMovers[ i ].w * uMovers[ i ].w && d.y > 0.12 && d.y < 3.6 ) { was -= uWays[ i ]; break; }
  }
  vec4 b = uBefore * vec4( was, 1.0 );
  if ( b.w <= 0.0 ) return;
  vec2 way = ( vUv - ( b.xy / b.w * 0.5 + 0.5 ) ) * uShare;
  way *= min( 1.0, 0.018 / max( length( way ), 1e-6 ) );
  vec2 size = vec2( textureSize( tPicture, 0 ) );
  if ( length( way * size ) < 1.0 ) return;
  float noise = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ) - 0.5;
  vec3 sum = here;
  float total = 1.0;
  for ( int i = 0; i < 9; i ++ ) {
    vec2 uv = vUv + way * ( ( float( i ) + 0.5 + noise ) / 9.0 - 0.5 );
    if ( own( place( uv ) ) ) continue;
    sum += texture( tPicture, uv ).rgb;
    total += 1.0;
  }
  outColor = vec4( sum / total, 1.0 );
}`;

/** A thing that moves by itself. */
export interface Moving {
  x: number;
  y: number;
  z: number;
  yaw: number;
  v: number;
  length: number;
}

export class Motion {
  readonly target = buffer(UnsignedByteType);
  private readonly smear = new Screen('motion', SMEAR, {
    tPicture: null, tDepth: null, uToWorld: new Matrix4(), uBefore: new Matrix4(), uPlayer: new Vector3(),
    uMovers: Array.from({ length: MOVERS }, () => new Vector4(0, -1e4, 0, 0)), uWays: Array.from({ length: MOVERS }, () => new Vector3()), uShare: 0,
  });
  private readonly before = new Matrix4();
  private readonly here = new Matrix4();
  private known = false;

  setSize(width: number, height: number): void {
    this.target.setSize(width, height);
  }

  /** The next frame shows another place. */
  cut(): void {
    this.known = false;
  }

  /** `dt`: true seconds since the last frame. Returns the picture to go on with. */
  render(renderer: WebGLRenderer, picture: WebGLRenderTarget, depth: Texture, camera: PerspectiveCamera, dt: number, player: Vector3 | null, movers: readonly Moving[]): WebGLRenderTarget {
    const here = this.here.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    const known = this.known && dt > 0;
    const u = this.smear.uniforms;
    (u.uBefore.value as Matrix4).copy(this.before);
    this.before.copy(here);
    this.known = true;
    if (!known) return picture;
    u.tPicture.value = picture.texture;
    u.tDepth.value = depth;
    (u.uToWorld.value as Matrix4).copy(here).invert();
    (u.uPlayer.value as Vector3).set(0, -1e4, 0);
    if (player) (u.uPlayer.value as Vector3).copy(player);
    const near = nearest(movers, camera.position);
    // Who stands still sees everything sharp, and the picture can go on as it is.
    const share = Math.min(1, SHUTTER / dt);
    if (near.length === 0 && shiftOf(camera, u.uToWorld.value as Matrix4, u.uBefore.value as Matrix4) * share * Math.max(picture.width, picture.height) < 1) return picture;
    for (let i = 0; i < MOVERS; i++) {
      const c = near[i];
      (u.uMovers.value as Vector4[])[i].set(c?.x ?? 0, c?.y ?? -1e4, c?.z ?? 0, c ? c.length / 2 + 0.2 : 0);
      (u.uWays.value as Vector3[])[i].set(c ? Math.sin(c.yaw) * c.v * dt : 0, 0, c ? Math.cos(c.yaw) * c.v * dt : 0);
    }
    u.uShare.value = share;
    this.smear.draw(renderer, this.target);
    return this.target;
  }

  get screens(): Screen[] {
    return [this.smear];
  }

  /** Frees the picture. It comes back when it is drawn again. */
  rest(): void {
    this.target.dispose();
  }

  dispose(): void {
    this.target.dispose();
    this.smear.dispose();
  }
}

const point = new Vector4();
/** The furthest that anything from one metre on has moved over the picture since the last frame, as a share of its size. At least that of the corners and the middle. */
export function shiftOf(camera: PerspectiveCamera, toWorld: Matrix4, before: Matrix4): number {
  const { elements: e } = camera.projectionMatrix;
  let most = 0;
  for (const metres of [1, 1000]) {
    const depth = e[14] / metres - e[10];
    for (const [x, y] of [[0, 0], [-1, -1], [1, -1], [-1, 1], [1, 1]]) {
      point.set(x, y, depth, 1).applyMatrix4(toWorld);
      point.divideScalar(point.w).setW(1).applyMatrix4(before);
      if (point.w <= 0) return 1;
      most = Math.max(most, Math.hypot(point.x / point.w - x, point.y / point.w - y) / 2);
    }
  }
  return most;
}

/** Those that move and are close enough for it to show. */
export function nearest(movers: readonly Moving[], eye: { x: number; z: number }): Moving[] {
  if (movers.length === 0) return [];
  const far = (c: Moving): number => Math.hypot(c.x - eye.x, c.z - eye.z);
  return movers.filter((c) => c.v > 0.5 && far(c) < 60).sort((a, b) => far(a) - far(b)).slice(0, MOVERS);
}

import { HalfFloatType, Matrix4, type Object3D, type PerspectiveCamera, type Texture, Vector3, Vector4, type WebGLRenderer, type WebGLRenderTarget } from 'three';
import { buffer, Screen } from './screen';

const PHASES = 16;
/** Share of a new frame in the picture once it has settled. */
const SETTLED = 0.12;
/** The same for leaves in the wind, as a rate: a sixth at 60 frames a second, half at 15. */
const LEAVES = 11;
/** So many people near the camera take their past along. */
export const PEOPLE = 6;
const PEOPLE_RANGE = 9;

/** Somebody who moves, by two bones: what sits on the shoulders, and the trunk. */
export interface Walker {
  head: Object3D;
  chest: Object3D;
}

/** Radical inverse: spreads the shifts of a sequence of frames evenly over a pixel. */
function halton(i: number, base: number): number {
  let [f, r] = [1, 0];
  for (let n = i; n > 0; n = Math.floor(n / base)) {
    f /= base;
    r += f * (n % base);
  }
  return r;
}

const RESOLVE = /* glsl */ `
uniform sampler2D tNow, tPast;
uniform highp sampler2D tDepth;
uniform mat4 uBack;
uniform vec2 uFrom, uTo, uShift;
uniform float uShare, uWindy;
#ifndef FAR
uniform mat4 uPlace; // from the picture into the world, around the camera
uniform vec4 uHeads[ PEOPLE ], uChests[ PEOPLE ]; // place, and radius
uniform mat4 uHeadBack[ PEOPLE ], uChestBack[ PEOPLE ];
uniform int uPeople;
#endif
uniform vec2 uLively;

vec3 split( vec3 c ) { return vec3( dot( c, vec3( 0.25, 0.5, 0.25 ) ), 0.5 * ( c.r - c.b ), dot( c, vec3( -0.25, 0.5, -0.25 ) ) ); }
vec3 join( vec3 c ) { float t = c.x - c.z; return vec3( t + c.y, c.x + c.z, t - c.y ); }

/** Reads the past picture without blurring it a little more in every frame (Catmull-Rom in five smooth reads). */
vec3 past( vec2 uv ) {
  vec2 at = uv * uTo, mid = floor( at - 0.5 ) + 0.5, f = at - mid;
  vec2 w0 = f * ( -0.5 + f * ( 1.0 - 0.5 * f ) ), w1 = 1.0 + f * f * ( -2.5 + 1.5 * f ), w2 = f * ( 0.5 + f * ( 2.0 - 1.5 * f ) ), w3 = f * f * ( -0.5 + 0.5 * f );
  vec2 w12 = w1 + w2, p0 = ( mid - 1.0 ) / uTo, p12 = ( mid + w2 / w12 ) / uTo, p3 = ( mid + 2.0 ) / uTo;
  vec4 sum = vec4( texture( tPast, vec2( p12.x, p0.y ) ).rgb, 1.0 ) * w12.x * w0.y + vec4( texture( tPast, vec2( p0.x, p12.y ) ).rgb, 1.0 ) * w0.x * w12.y
    + vec4( texture( tPast, p12 ).rgb, 1.0 ) * w12.x * w12.y + vec4( texture( tPast, vec2( p3.x, p12.y ) ).rgb, 1.0 ) * w3.x * w12.y + vec4( texture( tPast, vec2( p12.x, p3.y ) ).rgb, 1.0 ) * w12.x * w3.y;
  return max( sum.rgb / sum.a, 0.0 );
}

void main() {
  // The frame was drawn shifted by a part of a pixel. Its pixel centres lie beside those of the picture.
  vec2 at = ( vUv + uShift ) * uFrom, mid = floor( at );
  ivec2 last = ivec2( uFrom ) - 1;
  vec3 mean = vec3( 0.0 ), square = vec3( 0.0 ), now = vec3( 0.0 );
  float weight = 0.0, nearest = 1.0, closest = 0.0;
  for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) {
    ivec2 p = clamp( ivec2( mid ) + ivec2( x, y ), ivec2( 0 ), last );
    vec3 c = split( texelFetch( tNow, p, 0 ).rgb );
    vec2 d = mid + vec2( x, y ) + 0.5 - at;
    float w = exp( -3.6 * dot( d, d ) );
    now += c * w;
    weight += w;
    closest = max( closest, w );
    mean += c;
    square += c * c;
    // The nearest thing decides the movement, so that an edge moves with what it belongs to.
    nearest = min( nearest, texelFetch( tDepth, p, 0 ).x );
  }
  now /= weight;
  mean /= 9.0;
  vec3 spread = sqrt( max( square / 9.0 - mean * mean, 0.0 ) );

  #ifdef FAR
    nearest = 1.0;
  #endif
  vec4 spot = vec4( vec3( vUv, nearest ) * 2.0 - 1.0, 1.0 ), before = uBack * spot;
  float mark = texelFetch( tNow, clamp( ivec2( mid ), ivec2( 0 ), last ), 0 ).a, own = 0.0;
  #ifndef FAR
  // People breathe, sway and walk. Each point of them was where their head or chest had it, or a face would be mixed with the place beside it.
  if ( uPeople > 0 ) {
    vec4 place = uPlace * spot;
    place /= place.w;
    for ( int i = 0; i < uPeople; i ++ ) {
      if ( distance( place.xyz, uHeads[ i ].xyz ) < uHeads[ i ].w ) { before = uHeadBack[ i ] * spot; own = 1.0; break; }
      vec3 d = place.xyz - uChests[ i ].xyz;
      if ( dot( d.xz, d.xz ) < uChests[ i ].w * uChests[ i ].w && abs( d.y + 0.4 ) < 1.0 ) { before = uChestBack[ i ] * spot; own = 0.5; break; }
    }
  }
  #endif
  vec2 uv = before.xy / before.w * 0.5 + 0.5;
  float inside = step( 0.0, min( min( uv.x, uv.y ), min( 1.0 - uv.x, 1.0 - uv.y ) ) ) * step( 0.0, before.w );
  vec3 old = split( past( uv ) );
  // What moved by itself has another colour than its surroundings now have. It is pulled to the edge of what is possible here.
  vec3 room = spread * 1.25 + 0.004, off = old - mean, far = abs( off ) / room;
  old = mean + off / max( 1.0, max( far.x, max( far.y, far.z ) ) );
  float share = max( uShare, 1.0 - inside );
  // Leaves move in the wind, and nothing says which way. Green with fine contrast in it trusts the past less, the more so the longer a
  // frame takes, or crowns would smear like paint. The 4 samples of a pixel keep them from flickering.
  share = max( share, uWindy * smoothstep( 0.02, 0.08, mean.z / ( mean.x + 0.05 ) ) * smoothstep( 0.012, 0.05, spread.x ) );
  // What a face does by itself, a blink or a word, must not drag. Of the people in a crowd nothing is known, so they gather less.
  if ( mark < 0.75 ) share = max( share, own > 0.75 ? uLively.x : uLively.y );
  // A pixel that no sample of this frame came close to trusts the past more. Only where the scene is drawn smaller than the picture.
  if ( share < 0.5 ) share *= mix( 0.45, 1.0, closest );
  // Single bright samples flicker less if they count less.
  float a = share / ( 1.0 + now.x ), b = ( 1.0 - share ) / ( 1.0 + old.x );
  outColor = vec4( join( ( now * a + old * b ) / ( a + b ) ), mark );
}`;

/**
 * Temporal antialiasing and upscaling in one: every frame is drawn shifted by a part of a pixel, and the picture gathers what the last
 * frames saw. Wires and leaves no longer crawl. Movement is taken from the depth and the two camera positions, and for people nearby from
 * their bones. Other things that move by themselves gather less, but leave no trail.
 */
export class Temporal {
  private readonly pictures = [buffer(HalfFloatType), buffer(HalfFloatType)];
  private readonly resolve = [this.step({}), this.step({ FAR: 1 })];
  private readonly before = new Matrix4();
  private readonly plain = new Matrix4();
  private readonly shift: [number, number] = [0, 0];
  /** Where the bones of people were in the last frame, and which frame that was. */
  private readonly past = new WeakMap<Object3D, { at: Matrix4; drawn: number }>();
  private drawn = 0;
  private frames = 0;
  private phase = 0;

  get target(): WebGLRenderTarget {
    return this.pictures[0];
  }

  setSize(width: number, height: number): void {
    for (const t of this.pictures) t.setSize(width, height);
    this.cut();
  }

  /** Forgets the past, for cuts to another place. */
  cut(): void {
    this.frames = 0;
  }

  /** Shifts the camera for one frame that is `width` by `height` pixels large. `steady` puts it back. */
  shake(camera: PerspectiveCamera, width: number, height: number): void {
    this.plain.copy(camera.projectionMatrix);
    this.phase = (this.phase + 1) % PHASES;
    // The first frame after a cut stands alone, so it is not shifted.
    const [x, y] = this.frames === 0 ? [0, 0] : [halton(this.phase + 1, 2) - 0.5, halton(this.phase + 1, 3) - 0.5];
    this.shift[0] = x / width;
    this.shift[1] = y / height;
    const e = camera.projectionMatrix.elements;
    e[8] -= 2 * this.shift[0];
    e[9] -= 2 * this.shift[1];
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  }

  steady(camera: PerspectiveCamera): void {
    camera.projectionMatrix.copy(this.plain);
    camera.projectionMatrixInverse.copy(this.plain).invert();
  }

  /**
   * `far`: a picture on a dome covers the scene, so everything moves as if it were far away. `wind`: how many seconds the wind blew since
   * the last frame, times its strength.
   */
  render(renderer: WebGLRenderer, now: WebGLRenderTarget, depth: Texture, camera: PerspectiveCamera, far: boolean, wind = 0, people: readonly Walker[] = [], dt = 1 / 60): void {
    this.pictures.reverse();
    const [to, from] = this.pictures;
    const here = new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    if (this.frames === 0) this.before.copy(here);
    const step = this.resolve[far ? 1 : 0];
    const u = step.uniforms;
    u.tNow.value = now.texture;
    u.tPast.value = from.texture;
    u.tDepth.value = depth;
    (u.uBack.value as Matrix4).copy(here).invert().premultiply(this.before);
    u.uFrom.value = [now.width, now.height];
    u.uTo.value = [to.width, to.height];
    u.uShift.value = this.shift;
    u.uShare.value = Math.max(SETTLED, 1 / (this.frames + 1));
    // A frame that took longer has to count for more.
    (u.uLively.value as [number, number])[0] = 1 - Math.exp(-9 * dt);
    (u.uLively.value as [number, number])[1] = 1 - Math.exp(-22 * dt);
    if (!far) this.follow(u, here, camera, people);
    u.uWindy.value = far ? 0 : 1 - Math.exp(-LEAVES * wind);
    step.draw(renderer, to);
    this.before.copy(here);
    this.frames++;
  }

  private follow(u: Screen['uniforms'], here: Matrix4, camera: PerspectiveCamera, people: readonly Walker[]): void {
    this.drawn++;
    const out = here.clone().invert();
    const eye = camera.position;
    // Numbers stay small near the camera, where the graphics card needs them exact.
    (u.uPlace.value as Matrix4).makeTranslation(-eye.x, -eye.y, -eye.z).multiply(out);
    const at = new Vector3();
    let n = 0;
    const way = new Matrix4();
    const back = (bone: Object3D, to: Matrix4): boolean => {
      const known = this.past.get(bone);
      const fresh = known !== undefined && known.drawn === this.drawn - 1;
      if (fresh) way.copy(bone.matrixWorld).invert().premultiply(known.at);
      else way.identity();
      to.copy(out).premultiply(way).premultiply(this.before);
      if (known) {
        known.at.copy(bone.matrixWorld);
        known.drawn = this.drawn;
      } else this.past.set(bone, { at: bone.matrixWorld.clone(), drawn: this.drawn });
      return fresh;
    };
    const near = people
      .map((p) => ({ p, range: at.setFromMatrixPosition(p.head.matrixWorld).distanceTo(eye) }))
      .filter(({ range }) => range < PEOPLE_RANGE)
      .sort((a, b) => a.range - b.range)
      .slice(0, PEOPLE);
    for (const { p } of near) {
      const [known, trunk] = [back(p.head, (u.uHeadBack.value as Matrix4[])[n]), back(p.chest, (u.uChestBack.value as Matrix4[])[n])];
      if (!known || !trunk) continue;
      // The bone lies at the top of the neck, the middle of the head a little above and in front of it.
      at.set(0, 0, 0).setFromMatrixPosition(p.head.matrixWorld).sub(eye);
      (u.uHeads.value as Vector4[])[n].set(at.x, at.y + 0.08, at.z, 0.2);
      at.setFromMatrixPosition(p.chest.matrixWorld).sub(eye);
      (u.uChests.value as Vector4[])[n].set(at.x, at.y, at.z, 0.42);
      n++;
    }
    u.uPeople.value = n;
  }

  get screens(): Screen[] {
    return this.resolve;
  }

  /** Frees the pictures. They come back when they are drawn again. */
  rest(): void {
    this.pictures.forEach((t) => t.dispose());
  }

  dispose(): void {
    this.pictures.forEach((t) => t.dispose());
    this.resolve.forEach((s) => s.dispose());
  }

  private step(defines: Record<string, number>): Screen {
    const list = <T>(make: () => T): T[] => Array.from({ length: PEOPLE }, make);
    return new Screen('temporal', RESOLVE, {
      tNow: null, tPast: null, tDepth: null, uBack: new Matrix4(), uFrom: [1, 1], uTo: [1, 1], uShift: [0, 0], uShare: 1, uWindy: 0, uLively: [0.15, 0.3], uPlace: new Matrix4(), uPeople: 0,
      uHeads: list(() => new Vector4()), uChests: list(() => new Vector4()), uHeadBack: list(() => new Matrix4()), uChestBack: list(() => new Matrix4()),
    }, { ...defines, PEOPLE });
  }
}

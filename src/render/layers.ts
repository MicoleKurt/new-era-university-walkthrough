import { type Camera, Color, type DirectionalLight, HalfFloatType, Matrix3, Matrix4, type PerspectiveCamera, type Texture, Vector3, type WebGLRenderer, type WebGLRenderTarget } from 'three';
import { buffer, Screen } from './screen';

/*
 * What lies between the surfaces and the lens: mirror images in smooth and wet floors, and the haze near the ground with the shafts
 * that the sun draws in it. Both are found at half the size and laid over the scene before the lens sees it.
 * Floors write one minus their gloss into the alpha channel of the scene, everything else writes one. See world/surface-detail.ts.
 */

const VIEW = /* glsl */ `
uniform highp sampler2D tDepth;
uniform mat4 uUnproject;
vec3 viewPosition( vec2 uv ) {
  vec4 p = uUnproject * vec4( vec3( uv, textureLod( tDepth, uv, 0.0 ).x ) * 2.0 - 1.0, 1.0 );
  return p.xyz / p.w;
}
float dots( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( 0.06711056, 0.00583715 ) ) ) ); }
`;

/** Follows the mirrored line of sight over the picture until it passes behind something. */
const MIRROR = /* glsl */ `
uniform sampler2D tScene;
uniform mat4 uProject;
uniform vec3 uUp;
uniform float uTurn;
${VIEW}
const int STEPS = 36;

void main() {
  outColor = vec4( 0.0 );
  float gloss = 1.0 - textureLod( tScene, vUv, 0.0 ).a;
  if ( gloss < 0.02 || textureLod( tDepth, vUv, 0.0 ).x >= 0.99999 ) return;
  vec3 p = viewPosition( vUv ), v = normalize( p );
  // Less gloss scatters the line, mostly up and down, as on a damp road.
  float noise = dots( gl_FragCoord.xy + uTurn * 5.588238 ), other = fract( noise * 7.31 + 0.21 );
  float rough = 1.0 - gloss;
  vec3 n = normalize( uUp + vec3( noise - 0.5, 0.0, other - 0.5 ) * rough * rough * 0.16 );
  vec3 r = reflect( v, n );
  float reach = r.z > 0.0 ? min( 60.0, ( - p.z - 0.1 ) / r.z * 0.95 ) : 60.0;
  vec4 a = uProject * vec4( p, 1.0 ), b = uProject * vec4( p + r * reach, 1.0 );
  // Even steps on the screen: position and depth over w run straight there.
  vec3 from = a.xyz / a.w, to = b.xyz / b.w;
  vec2 way = ( to.xy - from.xy ) * 0.5;
  // Stop where the line leaves the picture.
  vec2 room = ( sign( way ) * 0.5 + 0.5 - vUv ) / ( way + step( abs( way ), vec2( 1e-6 ) ) * 1e-5 );
  float last = min( 1.0, min( abs( room.x ), abs( room.y ) ) );
  float before = 0.0;
  for ( int i = 0; i < STEPS; i ++ ) {
    float s = ( float( i ) + 0.3 + 0.7 * noise ) / float( STEPS ), t = last * s * s;
    vec2 uv = vUv + way * t;
    float ray = 1.0 / mix( 1.0 / a.w, 1.0 / b.w, t ), seen = - viewPosition( uv ).z;
    if ( ray > seen + 0.02 + ray * 0.002 ) {
      float low = before, high = t;
      for ( int k = 0; k < 6; k ++ ) {
        float mid = ( low + high ) * 0.5;
        float at = 1.0 / mix( 1.0 / a.w, 1.0 / b.w, mid );
        if ( at > - viewPosition( vUv + way * mid ).z ) high = mid; else low = mid;
      }
      uv = vUv + way * high;
      ray = 1.0 / mix( 1.0 / a.w, 1.0 / b.w, high );
      float past = ray - ( - viewPosition( uv ).z );
      if ( past < 0.25 + ray * 0.03 ) {
        vec2 edge = smoothstep( vec2( 0.0 ), vec2( 0.08 ), uv ) * smoothstep( vec2( 0.0 ), vec2( 0.08 ), 1.0 - uv );
        float sure = edge.x * edge.y * ( 1.0 - smoothstep( 0.75, 1.0, s * step( 0.999, last ) ) );
        outColor = vec4( min( textureLod( tScene, uv, 0.0 ).rgb, 6.0 ) * sure, sure );
        return;
      }
    }
    before = t;
  }
}`;

/** Walks along the line of sight through the haze and asks the shadow map at each step whether the sun gets there. */
const SHAFTS = /* glsl */ `
uniform highp sampler2DShadow tShadow;
uniform mat4 uWorld, uShadow;
uniform vec3 uSunward;
uniform float uDensity, uGround, uTurn;
${VIEW}
const int STEPS = 14;
const float FAR = 70.0;

void main() {
  vec3 eye = uWorld[ 3 ].xyz, to = ( uWorld * vec4( viewPosition( vUv ), 1.0 ) ).xyz - eye;
  float whole = length( to ), way = min( whole, FAR );
  vec3 dir = to / whole;
  float noise = dots( gl_FragCoord.xy + uTurn * 5.588238 ), sum = 0.0;
  for ( int i = 0; i < STEPS; i ++ ) {
    vec3 p = eye + dir * way * ( float( i ) + noise ) / float( STEPS );
    vec3 s = ( uShadow * vec4( p, 1.0 ) ).xyz;
    float lit = all( greaterThan( s, vec3( 0.0 ) ) ) && all( lessThan( s, vec3( 1.0 ) ) ) ? texture( tShadow, s ) : 1.0;
    sum += lit * exp( - max( p.y - uGround, 0.0 ) / 7.0 );
  }
  // Drops and dust throw most of the light forward, so the haze glows towards the sun.
  float mu = dot( dir, uSunward ), g = 0.62;
  float phase = ( 1.0 - g * g ) / ( 12.566 * pow( 1.0 + g * g - 2.0 * g * mu, 1.5 ) );
  outColor = vec4( sum / float( STEPS ) * way * uDensity * phase, 0.0, 0.0, 1.0 );
}`;

const LAY = /* glsl */ `
uniform sampler2D tScene, tMirror, tShafts;
uniform mat3 uTurnWorld;
uniform vec3 uEye, uSun, uMist;
uniform vec2 uHalf;
uniform float uDensity, uGround, uAmount;
${VIEW}
void main() {
  vec4 scene = texelFetch( tScene, ivec2( gl_FragCoord.xy ), 0 );
  outColor = vec4( scene.rgb, scene.a > 0.985 ? scene.a : 1.0 ); // the mark of people goes on to the grade
  float depth = texelFetch( tDepth, ivec2( gl_FragCoord.xy ), 0 ).x, gloss = 1.0 - scene.a;
  vec3 view = viewPosition( vUv ), way = uTurnWorld * view;
  float far = length( way );
  vec3 dir = way / far;
  if ( gloss > 0.02 && depth < 0.99999 ) {
    float wide = 0.8 + 5.0 * ( 1.0 - gloss );
    vec4 hit = texture( tMirror, vUv ) * 2.0;
    hit += texture( tMirror, vUv + uHalf * wide * vec2( 1.0, 0.35 ) ) + texture( tMirror, vUv - uHalf * wide * vec2( 1.0, 0.35 ) );
    hit += texture( tMirror, vUv + uHalf * wide * vec2( -0.35, 1.0 ) ) + texture( tMirror, vUv - uHalf * wide * vec2( -0.35, 1.0 ) );
    hit /= 6.0;
    float fresnel = 0.04 + 0.96 * pow( 1.0 - clamp( - dir.y, 0.0, 1.0 ), 5.0 );
    float share = fresnel * gloss * uAmount;
    outColor.rgb = outColor.rgb * ( 1.0 - share * hit.a ) + hit.rgb * share;
  }
  // Haze that thins out with height, summed along the line of sight.
  float reach = depth < 0.99999 ? far : 900.0, fall = dir.y / 7.0;
  float thick = uDensity * exp( - max( uEye.y - uGround, 0.0 ) / 7.0 );
  float amount = thick * ( abs( fall * reach ) < 0.01 ? reach : ( 1.0 - exp( - clamp( fall * reach, -4.0, 60.0 ) ) ) / fall );
  float open = exp( - min( amount, 0.5 ) );
  vec2 s = uHalf * 1.5;
  float shaft = ( texture( tShafts, vUv + s ).r + texture( tShafts, vUv - s ).r + texture( tShafts, vUv + vec2( s.x, - s.y ) ).r + texture( tShafts, vUv + vec2( - s.x, s.y ) ).r ) * 0.25;
  outColor.rgb = mix( outColor.rgb, outColor.rgb * open + uMist * ( 1.0 - open ) + uSun * shaft, uAmount );
}`;

export interface Air {
  sun: DirectionalLight;
  /** Colour of the haze away from the sun. */
  mist: Color;
  /** Share of the light that a metre of haze at the ground takes. */
  density: number;
  /** Height of the ground here. */
  ground: number;
}

export class Layers {
  readonly target = buffer(HalfFloatType);
  private readonly half = [buffer(HalfFloatType), buffer(HalfFloatType)];
  private readonly mirror = new Screen('mirror', MIRROR, { tScene: null, tDepth: null, uUnproject: new Matrix4(), uProject: new Matrix4(), uUp: new Vector3(), uTurn: 0 });
  private readonly shafts = new Screen('shafts', SHAFTS, {
    tShadow: null, tDepth: null, uUnproject: new Matrix4(), uWorld: new Matrix4(), uShadow: new Matrix4(), uSunward: new Vector3(), uDensity: 0, uGround: 0, uTurn: 0,
  });
  private readonly lay = new Screen('layers', LAY, {
    tScene: null, tMirror: null, tShafts: null, tDepth: null, uUnproject: new Matrix4(), uTurnWorld: new Matrix3(), uEye: new Vector3(), uSun: new Color(), uMist: new Color(),
    uHalf: [0, 0], uDensity: 0, uGround: 0, uAmount: 1,
  });
  private turn = 0;

  setSize(width: number, height: number): void {
    this.target.setSize(width, height);
    for (const t of this.half) t.setSize(Math.ceil(width / 2), Math.ceil(height / 2));
  }

  get screens(): Screen[] {
    return [this.mirror, this.shafts, this.lay];
  }

  /** Frees the pictures. They come back when they are drawn again. */
  rest(): void {
    [this.target, ...this.half].forEach((t: WebGLRenderTarget) => t.dispose());
  }

  /** `amount`: 1 over the live scene, 0 where a finished picture covers it. */
  render(renderer: WebGLRenderer, scene: Texture, depth: Texture, camera: PerspectiveCamera, air: Air, amount: number, exposure = 1): void {
    this.turn = (this.turn + 1) % 16;
    const [seen, lit] = this.half;
    const { sun } = air;
    const m = this.mirror.uniforms;
    common(m, depth, camera);
    m.tScene.value = scene;
    (m.uProject.value as Matrix4).copy(camera.projectionMatrix);
    (m.uUp.value as Vector3).set(0, 1, 0).transformDirection(camera.matrixWorldInverse);
    m.uTurn.value = this.turn;
    this.mirror.draw(renderer, seen);

    const shadow = sun.shadow.map?.depthTexture ?? null;
    const s = this.shafts.uniforms;
    (s.uSunward.value as Vector3).copy(sun.position).sub(sun.target.position).normalize();
    const shafts = shadow !== null && glow(camera, s.uSunward.value as Vector3, sun, air.density) * exposure > UNSEEN;
    if (shafts) {
      common(s, depth, camera);
      s.tShadow.value = shadow;
      (s.uWorld.value as Matrix4).copy(camera.matrixWorld);
      (s.uShadow.value as Matrix4).copy(sun.shadow.matrix);
      s.uDensity.value = air.density;
      s.uGround.value = air.ground;
      s.uTurn.value = this.turn;
      this.shafts.draw(renderer, lit);
    }

    const l = this.lay.uniforms;
    common(l, depth, camera);
    l.tScene.value = scene;
    l.tMirror.value = seen.texture;
    l.tShafts.value = (shafts ? lit : seen).texture;
    (l.uTurnWorld.value as Matrix3).setFromMatrix4(camera.matrixWorld);
    (l.uEye.value as Vector3).setFromMatrixPosition(camera.matrixWorld);
    (l.uSun.value as Color).copy(sun.color).multiplyScalar(shafts ? sun.intensity : 0);
    (l.uMist.value as Color).copy(air.mist);
    l.uHalf.value = [1 / seen.width, 1 / seen.height];
    l.uDensity.value = air.density;
    l.uGround.value = air.ground;
    l.uAmount.value = amount;
    this.lay.draw(renderer, this.target);
  }

  dispose(): void {
    [this.target, ...this.half].forEach((t: WebGLRenderTarget) => t.dispose());
    [this.mirror, this.shafts, this.lay].forEach((s) => s.dispose());
  }
}

/** Light that no screen shows any more, next to a sunlit scene of about one. */
const UNSEEN = 0.0012;
const ahead = new Vector3();

/** The brightest that the sun in the haze can get anywhere in the picture. It is worth drawing only in a thick haze or towards the sun. */
export function glow(camera: PerspectiveCamera, sunward: Vector3, sun: { color: Color; intensity: number }, density: number): number {
  const across = Math.atan(Math.tan((camera.fov * Math.PI) / 360) * Math.hypot(1, camera.aspect)) + 0.1;
  const away = Math.max(0, camera.getWorldDirection(ahead).angleTo(sunward) - across);
  // The same numbers as in the shader above.
  const phase = (1 - 0.62 ** 2) / (12.566 * (1 + 0.62 ** 2 - 1.24 * Math.cos(away)) ** 1.5);
  return 70 * density * phase * Math.max(sun.color.r, sun.color.g, sun.color.b) * sun.intensity;
}

function common(u: Screen['uniforms'], depth: Texture, camera: Camera): void {
  u.tDepth.value = depth;
  (u.uUnproject.value as Matrix4).copy(camera.projectionMatrixInverse);
}

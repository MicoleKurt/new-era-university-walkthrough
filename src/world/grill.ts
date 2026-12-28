import { BufferAttribute, type Camera, Color, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, type MeshStandardMaterial, type Object3D, ShaderMaterial, Vector4 } from 'three';
import { LAMP_GLSL, lampUniforms } from './lamp-light';

/*
 * The charcoal of the barbecue stall after dark: embers between the lumps, and a little smoke that takes the light of the lamps.
 * By day neither can be told from ash and air, so nothing is drawn.
 */

const PUFFS = 22;
/** The smoke is not drawn from further away than this. */
const SIGHT = 45;

const uniforms = {
  /** Where the grill stands and which way it is turned. The trough lies along its x, 0.9 m up. */
  uGrill: { value: new Vector4(0, -1e4, 0, 0) },
  uEmbers: { value: 0 },
  uGrillTime: { value: 0 },
};

const EMBERS = /* glsl */ `#include <emissivemap_fragment>
if ( uEmbers > 0.0 ) {
  vec3 coal = cameraPosition - vViewPosition * mat3( viewMatrix ) - uGrill.xyz;
  coal.xz = vec2( coal.x * cos( uGrill.w ) - coal.z * sin( uGrill.w ), coal.x * sin( uGrill.w ) + coal.z * cos( uGrill.w ) );
  if ( abs( coal.x ) < 0.73 && abs( coal.z ) < 0.235 && coal.y > 0.88 && coal.y < 0.972 ) {
    // The model has a few red lumps. Between the others it glows as well, most in the middle, and a breath of air goes over it.
    float red = smoothstep( 0.10, 0.35, diffuseColor.r - 3.0 * diffuseColor.g );
    vec3 q = coal * vec3( 46.0, 60.0, 46.0 );
    float seams = sin( q.x + 1.7 * sin( q.z * 0.6 ) ) * sin( q.z + 1.9 * sin( q.x * 0.5 ) );
    float patches = sin( coal.x * 9.0 + 1.0 ) * sin( coal.z * 13.0 + coal.x * 5.0 );
    float breath = 0.82 + 0.18 * sin( uGrillTime * 1.3 + coal.x * 5.0 ) * sin( uGrillTime * 0.71 + coal.z * 9.0 + 2.0 );
    float low = 1.0 - smoothstep( 0.925, 0.96, coal.y );
    float heat = ( red + ( 0.10 + 0.55 * smoothstep( 0.15, 0.75, seams ) ) * smoothstep( -0.5, 0.6, patches ) * low * ( 1.0 - 14.0 * coal.z * coal.z ) ) * breath;
    totalEmissiveRadiance += uEmbers * vec3( 1.5, 0.22 + 0.2 * heat, 0.025 ) * heat;
  }
}`;

/** Lets the charcoal glow. `material`: the one that all goods of the stalls share. */
export function kindle(material: MeshStandardMaterial): void {
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer);
    Object.assign(shader.uniforms, uniforms);
    shader.fragmentShader = `uniform vec4 uGrill;\nuniform float uEmbers;\nuniform float uGrillTime;\n${shader.fragmentShader.replace('#include <emissivemap_fragment>', EMBERS)}`;
  };
  material.customProgramCacheKey = () => `${key}|embers`;
}

const VERTEX = /* glsl */ `
attribute float aPuff;
uniform vec4 uGrill;
uniform float uGrillTime;
uniform vec3 uAir;
varying vec3 vLit;
varying vec4 vPlace; // on the puff, its age, its number
${LAMP_GLSL}
void main() {
  float number = aPuff * ${PUFFS}.0;
  float age = fract( uGrillTime / 5.5 + aPuff + 0.03 * sin( number * 5.0 ) );
  float along = 0.62 * sin( number * 2.4 );
  vec3 at = uGrill.xyz + vec3( along * cos( uGrill.w ), 1.0, - along * sin( uGrill.w ) );
  // Hot air rises fast, slows down and is carried off.
  at += vec3( 0.55 * age * age, 1.75 * age * ( 1.35 - 0.35 * age ), 0.35 * age * age );
  at.xz += 0.09 * age * vec2( sin( uGrillTime * 0.9 + number * 3.0 + age * 6.0 ), cos( uGrillTime * 0.7 + number * 2.0 + age * 5.0 ) );
  float size = 0.09 + 0.38 * age;
  vec3 toEye = normalize( cameraPosition - at );
  vec3 side = normalize( cross( vec3( 0.0, 1.0, 0.0 ), toEye ) );
  vec3 up = cross( toEye, side );
  vPlace = vec4( position.xy, age, number );
  vec3 lamps = lampGlow( at );
  vLit = uAir + mix( vec3( dot( lamps, vec3( 0.2126, 0.7152, 0.0722 ) ) ), lamps, 0.15 ) * 0.7;
  gl_Position = projectionMatrix * viewMatrix * vec4( at + side * position.x * size + up * position.y * size * 1.35, 1.0 );
}`;
const FRAGMENT = /* glsl */ `
uniform float uEmbers;
varying vec3 vLit;
varying vec4 vPlace;
float grain( vec2 p ) {
  vec2 i = floor( p ), f = p - i;
  f = f * f * ( 3.0 - 2.0 * f );
  vec4 h = fract( sin( vec4( 0.0, 1.0, 57.0, 58.0 ) + i.x + i.y * 57.0 ) * 43758.5453 );
  return mix( mix( h.x, h.y, f.x ), mix( h.z, h.w, f.x ), f.y );
}
void main() {
  vec2 p = vPlace.xy;
  float turn = vPlace.w * 1.9 + vPlace.z * 1.2;
  p = mat2( cos( turn ), - sin( turn ), sin( turn ), cos( turn ) ) * p;
  // Wisps: a soft ball drawn out upwards and torn by two noises.
  p = p * vec2( 2.6, 1.5 ) + vPlace.w * 7.0;
  p += 0.7 * vec2( grain( p * 1.3 + vPlace.z * 2.0 ), grain( p.yx * 1.3 + 5.0 ) );
  float torn = 0.65 * grain( p ) + 0.35 * grain( p * 2.3 );
  float a = max( 0.0, 1.0 - dot( vPlace.xy, vPlace.xy ) );
  a = a * a * smoothstep( 0.25, 0.85, torn ) * smoothstep( 0.0, 0.10, vPlace.z ) * pow( 1.0 - vPlace.z, 1.4 );
  if ( a < 0.004 ) discard;
  gl_FragColor = vec4( vLit, a * 0.30 * uEmbers );
}`;

export class Grill {
  readonly root: Mesh<InstancedBufferGeometry, ShaderMaterial>;
  private readonly air = new Color();

  /** `props`: the scene of props.glb, whose node "laid" knows where the grill stands. */
  constructor(props: Object3D) {
    const rows = (props.getObjectByName('laid')?.userData as { instances?: Record<string, number[][]> } | undefined)?.instances?.goods_grill;
    if (rows?.[0]) uniforms.uGrill.value.set(rows[0][0], rows[0][1], rows[0][2], rows[0][3]);
    const geometry = new InstancedBufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3));
    geometry.setIndex([0, 1, 2, 0, 2, 3]);
    geometry.setAttribute('aPuff', new InstancedBufferAttribute(Float32Array.from({ length: PUFFS }, (_, i) => i / PUFFS), 1));
    geometry.instanceCount = PUFFS;
    const material = new ShaderMaterial({ name: 'grill-smoke', uniforms: { ...uniforms, ...lampUniforms, uAir: { value: this.air } }, vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, depthWrite: false, fog: false, toneMapped: false });
    this.root = new Mesh(geometry, material);
    this.root.name = 'grill';
    this.root.frustumCulled = false;
    this.root.renderOrder = 40;
    this.root.visible = false;
    if (!rows?.[0]) uniforms.uGrill.value.y = -1e4;
  }

  /** `sky`: light of the haze. */
  update(dt: number, camera: Camera, night: number, sky: Color): void {
    uniforms.uGrillTime.value = (uniforms.uGrillTime.value + dt) % 5500;
    uniforms.uEmbers.value = night;
    const { x, y, z } = uniforms.uGrill.value;
    this.root.visible = night > 0.01 && Math.hypot(camera.position.x - x, camera.position.y - y, camera.position.z - z) < SIGHT;
    this.air.copy(sky);
  }

  dispose(): void {
    this.root.geometry.dispose();
    this.root.material.dispose();
    this.root.removeFromParent();
  }
}

import { AdditiveBlending, BufferAttribute, BufferGeometry, type Camera, Color, DoubleSide, DynamicDrawUsage, Group, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, NormalBlending, ShaderMaterial, Vector3 } from 'three';
import type { QualityLevel } from '../types';
import { lightUniforms } from './baked-light';
import type { CollisionWorld } from './collision';
import { LAMP_GLSL, lampUniforms } from './lamp-light';

/*
 * A tropical shower. The drops fall in a box that goes along with the camera and are moved by the graphics card alone. Whether a drop gets
 * down to a spot is read from the traced light of the ground: where that knows little sky there is a roof or a thick crown above.
 */

/** Width and height of the box with drops, in metres. */
const BOX = [19, 11] as const;
const FALL = 9.2;
const WIND = [0.9, 0.35] as const;
const DROPS: Record<QualityLevel, number> = { low: 2400, medium: 6500, high: 12000 };
const SPLASHES: Record<QualityLevel, number> = { low: 0, medium: 140, high: 280 };
const SPLASH_SECONDS = 0.34;
const SPLASH_RANGE = 11;

const OPEN = /* glsl */ `
uniform sampler2D uBakeGround;
uniform vec4 uBakeBounds;
uniform vec3 uBakeOpen;
uniform float uBakeScale;
/** 1 under the open sky, 0 under a roof. */
float openSky( vec2 at ) {
  vec2 uv = ( at - uBakeBounds.xy ) / ( uBakeBounds.zw - uBakeBounds.xy );
  if ( uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0 ) return 1.0;
  vec3 c = textureLod( uBakeGround, uv, 2.0 ).rgb;
  // At night a lamp under a tent would show every drop that this lets through at its edge, so it is stricter then.
  return smoothstep( 0.20 + 0.14 * uLampNight, 0.34 + 0.14 * uLampNight, dot( c * c * uBakeScale, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) ) );
}
`;

const DROP_VERTEX = /* glsl */ `
attribute vec4 aSeed;
uniform float uTime, uShare;
varying float vStrength;
varying vec2 vPlace;
varying vec3 vLamps;
${LAMP_GLSL}
${OPEN}
void main() {
  vec3 fall = normalize( vec3( ${WIND[0]}, - ${FALL}, ${WIND[1]} ) );
  vec3 box = vec3( ${BOX[0].toFixed(1)}, ${BOX[1].toFixed(1)}, ${BOX[0].toFixed(1)} );
  float speed = ${FALL} * ( 0.85 + 0.3 * aSeed.w );
  vec3 at = aSeed.xyz * box + fall * speed * uTime;
  // Every drop comes in again at the other side, wherever the camera is.
  at = mod( at - cameraPosition + box * 0.5, box ) - box * 0.5 + cameraPosition;
  vec3 view = at - cameraPosition;
  float away = length( view );
  vec3 side = normalize( cross( fall, view ) );
  // Never thinner than most of a pixel: a thin line would flicker.
  float wide = max( 0.0012, away * 0.0007 );
  vPlace = position.xy;
  vStrength = openSky( at.xz ) * step( aSeed.w * 0.999, uShare ) * smoothstep( 0.5, 1.4, away ) * ( 1.0 - smoothstep( 6.0, 9.5, away ) ) * ( 0.0012 / wide * 0.6 + 0.4 );
  // A drop near a lamp lights up: it is a small lens. The rest of the rain is hardly seen at night.
  vLamps = vStrength < 0.01 ? vec3( 0.0 ) : lampGlow( at ) * 0.9;
  gl_Position = vStrength < 0.01 ? vec4( 2.0, 2.0, 2.0, 1.0 ) : projectionMatrix * viewMatrix * vec4( at + side * position.x * wide - fall * position.y * 0.30, 1.0 );
}`;
const DROP_FRAGMENT = /* glsl */ `
uniform vec3 uLight;
varying float vStrength;
varying vec2 vPlace;
varying vec3 vLamps;
void main() {
  float along = smoothstep( 0.0, 0.25, vPlace.y ) * smoothstep( 1.0, 0.6, vPlace.y ) * ( 1.0 - vPlace.x * vPlace.x );
  gl_FragColor = vec4( uLight + vLamps, vStrength * along * 0.44 );
}`.replace('smoothstep( 1.0, 0.6, vPlace.y )', '( 1.0 - smoothstep( 0.6, 1.0, vPlace.y ) )');

const SPLASH_VERTEX = /* glsl */ `
attribute vec4 aSpot; // place and birth
uniform float uTime, uShare;
varying vec3 vPlace;
varying vec3 vLamps;
${LAMP_GLSL}
void main() {
  vLamps = lampGlow( aSpot.xyz + vec3( 0.0, 0.3, 0.0 ) ) * 0.9;
  float age = ( uTime - aSpot.w ) / ${SPLASH_SECONDS};
  vPlace = vec3( position.xy, age );
  // The ring lies on the ground, the crown of small drops stands up and faces the camera.
  vec3 at = aSpot.xyz;
  if ( position.z < 0.5 ) at += vec3( position.x, 0.0, position.y ) * ( 0.018 + 0.075 * sqrt( max( age, 0.0 ) ) );
  else {
    vec3 side = normalize( cross( vec3( 0.0, 1.0, 0.0 ), cameraPosition - at ) );
    at += side * position.x * ( 0.02 + 0.035 * age ) + vec3( 0.0, ( position.y * 0.5 + 0.5 ) * 0.075, 0.0 );
  }
  gl_Position = age < 0.0 || age > 1.0 || uShare < 0.05 ? vec4( 2.0, 2.0, 2.0, 1.0 ) : projectionMatrix * viewMatrix * vec4( at, 1.0 );
  vPlace.z += position.z * 10.0;
}`;
const SPLASH_FRAGMENT = /* glsl */ `
uniform vec3 uLight;
varying vec3 vPlace;
varying vec3 vLamps;
void main() {
  bool crown = vPlace.z > 5.0;
  float age = crown ? vPlace.z - 10.0 : vPlace.z, a;
  if ( crown ) {
    // Five droplets on their way up and down again.
    a = 0.0;
    for ( int i = 0; i < 5; i ++ ) {
      float k = float( i ) - 2.0;
      vec2 p = vec2( k * 0.38 * ( 0.4 + age ), -0.95 + ( 3.4 - abs( k ) * 0.5 ) * age * ( 1.0 - age ) * 1.7 );
      a += 1.0 - smoothstep( 0.05, 0.13, length( ( vPlace.xy - p ) * vec2( 1.0, 1.6 ) ) );
    }
    a *= ( 1.0 - age ) * 0.55;
  } else {
    float r = length( vPlace.xy );
    a = smoothstep( 0.55, 0.85, r ) * ( 1.0 - smoothstep( 0.85, 1.0, r ) ) * ( 1.0 - age ) * 0.2;
  }
  if ( a < 0.01 ) discard;
  gl_FragColor = vec4( uLight + vLamps, a );
}`;

export class Rain {
  readonly root = new Group();
  /** 0 dry, 1 pouring. It follows `target` in a few seconds. */
  share = 0;
  target = 0;
  /** Brightness of a flash of lightning at this moment, 0 to 1. */
  flash = 0;
  /** Is called when lightning strikes, with its distance in metres. */
  onLightning: ((distance: number) => void) | null = null;
  /** Some people do not want flashing light. */
  calm = false;
  private readonly uniforms = {
    ...lampUniforms,
    uTime: { value: 0 }, uShare: { value: 0 }, uLight: { value: new Color(1, 1, 1) },
    uBakeGround: lightUniforms.uBakeGround, uBakeBounds: lightUniforms.uBakeBounds, uBakeOpen: lightUniforms.uBakeOpen, uBakeScale: lightUniforms.uBakeScale,
  };
  private readonly drops: Mesh<InstancedBufferGeometry, ShaderMaterial>;
  private readonly splashes: Mesh<InstancedBufferGeometry, ShaderMaterial>;
  private readonly spots: InstancedBufferAttribute;
  private next = 0;
  private due = 0;
  private storm = 9;
  private struck = -10;
  private readonly ahead = new Vector3();

  constructor(private readonly world: Pick<CollisionWorld, 'ground'>, private readonly isOpen: (x: number, z: number) => boolean) {
    this.root.name = 'rain';
    this.root.visible = false;
    const line = new BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3);
    const seeds = Float32Array.from({ length: DROPS.high * 4 }, () => Math.random());
    this.drops = this.mesh(line, [0, 1, 2, 0, 2, 3], 'aSeed', new InstancedBufferAttribute(seeds, 4), DROP_VERTEX, DROP_FRAGMENT, 60);
    const both = new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0, -1, -1, 1, 1, -1, 1, 1, 1, 1, -1, 1, 1]), 3);
    this.spots = new InstancedBufferAttribute(new Float32Array(SPLASHES.high * 4).fill(-100), 4).setUsage(DynamicDrawUsage) as InstancedBufferAttribute;
    this.splashes = this.mesh(both, [0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7], 'aSpot', this.spots, SPLASH_VERTEX, SPLASH_FRAGMENT, 59);
    this.setQuality('high');
  }

  setQuality(level: QualityLevel): void {
    this.drops.geometry.instanceCount = DROPS[level];
    this.splashes.geometry.instanceCount = SPLASHES[level];
  }

  /** `light`: what an open sky gives, for the grey of the drops. */
  update(dt: number, camera: Camera, light: Color): void {
    this.share += Math.max(-dt / 5, Math.min(dt / 3.5, this.target - this.share));
    this.root.visible = this.share > 0.01;
    const u = this.uniforms;
    u.uTime.value += dt;
    u.uShare.value = this.share;
    this.lightning(dt);
    if (!this.root.visible) return;
    u.uLight.value.copy(light).multiplyScalar(1.75 + this.flash * 2);
    const count = this.splashes.geometry.instanceCount;
    if (count === 0) return;
    camera.getWorldDirection(this.ahead).setY(0).normalize();
    // Each spot rests a little between two drops.
    this.due = Math.min(24, this.due + (dt * count * this.share) / (SPLASH_SECONDS * 1.35));
    for (; this.due >= 1; this.due--) this.splash(camera.position, u.uTime.value, count);
    this.spots.needsUpdate = true;
  }

  dispose(): void {
    for (const { geometry, material } of [this.drops, this.splashes]) {
      geometry.dispose();
      material.dispose();
    }
    this.root.removeFromParent();
  }

  private splash(eye: Vector3, now: number, count: number): void {
    const i = (this.next = (this.next + 1) % count);
    const angle = Math.random() * Math.PI * 2;
    const far = SPLASH_RANGE * Math.sqrt(Math.random());
    const x = eye.x + Math.cos(angle) * far + this.ahead.x * SPLASH_RANGE * 0.7;
    const z = eye.z + Math.sin(angle) * far + this.ahead.z * SPLASH_RANGE * 0.7;
    const y = this.isOpen(x, z) ? this.world.ground(x, eye.y + 0.4, z, 6)?.y : undefined;
    if (y === undefined) this.spots.setXYZW(i, 0, -1e3, 0, -100);
    else this.spots.setXYZW(i, x, y + 0.012, z, now);
  }

  /** Two or three flickers in a row, then a pause of up to half a minute. */
  private lightning(dt: number): void {
    const now = this.uniforms.uTime.value;
    if (this.share > 0.7) this.storm -= dt;
    if (this.storm <= 0) {
      this.storm = 14 + Math.random() * 24;
      this.struck = now;
      this.onLightning?.(500 + Math.random() * 1500);
    }
    const t = now - this.struck;
    const pulse = (at: number, width: number, size: number): number => size * Math.exp(-(((t - at) / width) ** 2));
    this.flash = this.calm || t > 1.2 ? 0 : (pulse(0.05, 0.035, 1) + pulse(0.19, 0.05, 0.55) + pulse(0.42, 0.11, 0.35)) * this.share;
  }

  private mesh(position: BufferAttribute, index: number[], name: string, each: InstancedBufferAttribute, vertexShader: string, fragmentShader: string, order: number): Mesh<InstancedBufferGeometry, ShaderMaterial> {
    const geometry = new InstancedBufferGeometry();
    const base = new BufferGeometry().setIndex(index);
    geometry.setIndex(base.index);
    geometry.setAttribute('position', position);
    geometry.setAttribute(name, each);
    const material = new ShaderMaterial({
      name: `rain-${name}`, uniforms: this.uniforms, vertexShader, fragmentShader, transparent: true, depthWrite: false, side: DoubleSide, fog: false, toneMapped: false,
      blending: name === 'aSeed' ? NormalBlending : AdditiveBlending,
    });
    const mesh = new Mesh(geometry, material);
    mesh.frustumCulled = false;
    mesh.renderOrder = order;
    this.root.add(mesh);
    return mesh;
  }
}

/** The same question as openSky() in the shader, for the processor: reads the traced light of the ground once into a small table. */
export function skyTable(): (x: number, z: number) => boolean {
  const side = 1024;
  let isOpen: Uint8Array | null = null;
  const read = (): Uint8Array | null => {
    const image = lightUniforms.uBakeGround.value?.image as CanvasImageSource | undefined;
    if (!image) return null;
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = side;
    const context = canvas.getContext('2d', { willReadFrequently: true });
    if (!context) return null;
    context.drawImage(image, 0, 0, side, side);
    const { data } = context.getImageData(0, 0, side, side);
    const open = lightUniforms.uBakeOpen.value;
    const k = lightUniforms.uBakeScale.value / (255 * 255 * (open.r + open.g + open.b));
    return Uint8Array.from({ length: side * side }, (_, i) => ((data[i * 4] ** 2 + data[i * 4 + 1] ** 2 + data[i * 4 + 2] ** 2) * k > 0.27 ? 1 : 0));
  };
  return (x, z) => {
    isOpen ??= read();
    if (!isOpen) return true;
    const { x: x0, y: z0, z: x1, w: z1 } = lightUniforms.uBakeBounds.value;
    const i = Math.floor(((x - x0) / (x1 - x0)) * side);
    const j = Math.floor(((z - z0) / (z1 - z0)) * side);
    return i < 0 || j < 0 || i >= side || j >= side || isOpen[j * side + i] === 1;
  };
}

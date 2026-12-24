import {
  BoxGeometry,
  CircleGeometry,
  Color,
  DirectionalLight,
  FogExp2,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  PMREMGenerator,
  Scene,
  type ShaderMaterial,
  Vector3,
  type WebGLRenderer,
  type WebGLRenderTarget,
} from 'three';
import { Sky } from 'three/addons/objects/Sky.js';
import { lerp, smootherstep } from '../core/math';
import type { TimeOfDay } from '../types';

interface Look {
  /** Degrees. Azimuth 0 is north (-Z), 90 is east (+X). */
  sunElevation: number;
  sunAzimuth: number;
  /** Where the shadow-casting light stands: the sun, or the moon at night. */
  lightElevation: number;
  lightAzimuth: number;
  lightColor: Color;
  lightIntensity: number;
  envIntensity: number;
  exposure: number;
  fogColor: Color;
  fogDensity: number;
  groundColor: Color;
  skyGain: number;
  rayleigh: number;
  mie: number;
  clouds: number;
  night: number;
}

const look = (v: Omit<Look, 'lightColor' | 'fogColor' | 'groundColor'> & { lightColor: string; fogColor: string; groundColor: string }): Look => ({
  ...v,
  lightColor: new Color(v.lightColor),
  fogColor: new Color(v.fogColor),
  groundColor: new Color(v.groundColor),
});

const LOOKS: Record<TimeOfDay, Look> = {
  morning: look({
    sunElevation: 36, sunAzimuth: 145, lightElevation: 36, lightAzimuth: 145, lightColor: '#ffe6c2', lightIntensity: 4.9,
    envIntensity: 0.95, exposure: 0.82, fogColor: '#d6dfe2', fogDensity: 0.0015, groundColor: '#b8a88c',
    skyGain: 0.42, rayleigh: 1.1, mie: 0.004, clouds: 0.38, night: 0,
  }),
  golden: look({
    sunElevation: 9, sunAzimuth: 236, lightElevation: 15, lightAzimuth: 236, lightColor: '#ffb676', lightIntensity: 3.6,
    envIntensity: 1.05, exposure: 1.25, fogColor: '#e0b48a', fogDensity: 0.0021, groundColor: '#7d6650',
    skyGain: 0.5, rayleigh: 1.9, mie: 0.006, clouds: 0.34, night: 0,
  }),
  night: look({
    sunElevation: -14, sunAzimuth: 280, lightElevation: 48, lightAzimuth: 150, lightColor: '#9db8e6', lightIntensity: 0.75,
    envIntensity: 2.6, exposure: 1.3, fogColor: '#1a2636', fogDensity: 0.0024, groundColor: '#10151c',
    skyGain: 1, rayleigh: 1, mie: 0.004, clouds: 0.25, night: 1,
  }),
};

const TRANSITION_SECONDS = 3.2;
const ENV_INTERVAL = 0.22;
const SKY_SIZE = 1200;

/** Sky, sun or moon, fog and image-based light. Blends between the three times of day. */
export class Environment {
  readonly sun = new DirectionalLight();
  readonly fog = new FogExp2(0xffffff, 0.002);
  readonly state: Look = cloneLook(LOOKS.morning);
  time: TimeOfDay = 'morning';

  private readonly sky = createSky();
  private readonly envSky = createSky();
  private readonly envScene = new Scene();
  private readonly envGround = new MeshBasicMaterial();
  private readonly plain: Mesh<CircleGeometry, MeshStandardMaterial>;
  private pmrem: PMREMGenerator;
  private envTarget: WebGLRenderTarget | null = null;
  private from: Look | null = null;
  private progress = 1;
  private envTimer = 0;
  private readonly lightDirection = new Vector3();
  private readonly center = new Vector3();
  private readonly right = new Vector3();
  private readonly up = new Vector3();
  private range = 60;

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly scene: Scene,
    groundY: number,
  ) {
    this.pmrem = new PMREMGenerator(renderer);
    this.sky.scale.setScalar(SKY_SIZE);
    this.sky.frustumCulled = false;
    this.envSky.scale.setScalar(50);
    this.envSky.material.uniforms.showSunDisc.value = 0;
    const ground = new Mesh(new CircleGeometry(40, 24).rotateX(-Math.PI / 2).translate(0, -3, 0), this.envGround);
    this.envScene.add(this.envSky, ground);

    // The land beyond the campus edge, just under its ground, fading into the haze.
    this.plain = new Mesh(
      new CircleGeometry(1000, 48).rotateX(-Math.PI / 2),
      new MeshStandardMaterial({ color: '#77806a', roughness: 1 }),
    );
    this.plain.position.y = groundY;
    this.plain.name = 'plain';

    scene.fog = this.fog;
    this.sun.castShadow = true;
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.035;
    this.sun.shadow.radius = 2;
    scene.add(this.sky, this.plain, this.sun, this.sun.target);
    this.apply();
    this.renderEnvironment();
  }

  setTime(time: TimeOfDay, instant = false): void {
    this.time = time;
    if (instant) {
      copyLook(this.state, LOOKS[time]);
      this.progress = 1;
      this.apply();
      this.renderEnvironment();
      return;
    }
    this.from = cloneLook(this.state);
    this.progress = 0;
  }

  setShadow(size: number, range: number): void {
    const { shadow } = this.sun;
    if (shadow.mapSize.x !== size) {
      shadow.mapSize.set(size, size);
      shadow.map?.dispose();
      shadow.map = null;
    }
    if (this.range !== range || shadow.camera.right !== range) {
      this.range = range;
      const c = shadow.camera;
      c.left = c.bottom = -range;
      c.right = c.top = range;
      c.near = 1;
      c.far = 420;
      c.updateProjectionMatrix();
    }
  }

  /** `focus`: where shadows matter most. `eye`: the camera, which the sky follows. */
  update(dt: number, focus: Vector3, eye: Vector3, clock: number): void {
    if (this.progress < 1 && this.from) {
      this.progress = Math.min(1, this.progress + dt / TRANSITION_SECONDS);
      blendLooks(this.state, this.from, LOOKS[this.time], smootherstep(this.progress));
      this.apply();
      this.envTimer -= dt;
      if (this.envTimer <= 0 || this.progress === 1) {
        this.envTimer = ENV_INTERVAL;
        this.renderEnvironment();
      }
    }
    this.sky.material.uniforms.time.value = clock;
    this.sky.position.copy(eye);
    this.placeSun(focus);
  }

  /** Redraws the image-based light. Needed after the WebGL context was restored. */
  renderEnvironment(): void {
    const target = this.pmrem.fromScene(this.envScene, 0, 0.1, 200);
    this.scene.environment = target.texture;
    this.envTarget?.dispose();
    this.envTarget = target as unknown as WebGLRenderTarget;
  }

  restore(): void {
    this.pmrem.dispose();
    this.pmrem = new PMREMGenerator(this.renderer);
    this.renderEnvironment();
  }

  dispose(): void {
    this.envTarget?.dispose();
    this.pmrem.dispose();
    this.sky.dispose();
    this.envSky.dispose();
    this.envGround.dispose();
    this.plain.geometry.dispose();
    this.plain.material.dispose();
    this.sun.dispose();
  }

  private apply(): void {
    const s = this.state;
    for (const sky of [this.sky, this.envSky]) {
      const u = (sky.material as ShaderMaterial).uniforms;
      direction(s.sunElevation, s.sunAzimuth, u.sunPosition.value as Vector3);
      u.rayleigh.value = s.rayleigh;
      u.mieCoefficient.value = s.mie;
      u.cloudCoverage.value = s.clouds;
      u.uGain.value = s.skyGain;
      u.uNight.value = s.night;
      (u.uHaze.value as Color).copy(s.fogColor);
    }
    direction(s.lightElevation, s.lightAzimuth, this.lightDirection);
    this.sun.color.copy(s.lightColor);
    this.sun.intensity = s.lightIntensity;
    this.fog.color.copy(s.fogColor);
    this.fog.density = s.fogDensity;
    // Sunlit ground bounces warm light into the shade. The moon hardly does.
    this.envGround.color.copy(s.groundColor).multiplyScalar(lerp(0.95, 0.35, s.night));
  }

  /** Follows the focus in whole shadow texels, so shadow edges do not crawl while walking. */
  private placeSun(focus: Vector3): void {
    const texel = (this.range * 2) / this.sun.shadow.mapSize.x;
    this.right.crossVectors(this.lightDirection, UP).normalize();
    this.up.crossVectors(this.right, this.lightDirection);
    const x = Math.round(focus.dot(this.right) / texel) * texel;
    const y = Math.round(focus.dot(this.up) / texel) * texel;
    const z = focus.dot(this.lightDirection);
    this.center.set(0, 0, 0).addScaledVector(this.right, x).addScaledVector(this.up, y).addScaledVector(this.lightDirection, z);
    this.sun.target.position.copy(this.center);
    this.sun.position.copy(this.center).addScaledVector(this.lightDirection, 200);
  }
}

const UP = new Vector3(0, 1, 0);

function direction(elevation: number, azimuth: number, out: Vector3): Vector3 {
  const e = (elevation * Math.PI) / 180;
  const a = (azimuth * Math.PI) / 180;
  return out.set(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e));
}

const NIGHT_GLSL = /* glsl */ `
  // Below the horizon the model turns dark. Haze hides the seam between the sky and the land.
  float upness = clamp( direction.y, 0.0, 1.0 );
  vec3 nightColor = mix( vec3( 0.030, 0.042, 0.066 ), vec3( 0.006, 0.011, 0.028 ), sqrt( upness ) );
  vec3 cellPos = direction * 170.0;
  vec3 cell = floor( cellPos );
  float seed = fract( sin( dot( cell, vec3( 12.9898, 78.233, 45.164 ) ) ) * 43758.5453 );
  float star = step( 0.9965, seed ) * smoothstep( 0.42, 0.05, length( fract( cellPos ) - 0.5 ) );
  nightColor += star * smoothstep( 0.06, 0.4, direction.y ) * ( 0.25 + 1.2 * fract( seed * 917.0 ) ) * uStars;
  texColor = min( texColor * uGain, vec3( 12.0 ) ) + nightColor * uNight;
  texColor = mix( uHaze, texColor, smoothstep( -0.015, 0.11, direction.y ) );
  gl_FragColor = vec4( texColor, 1.0 );`;

function createSky(): Sky {
  const sky = new Sky();
  sky.geometry.dispose();
  sky.geometry = new BoxGeometry(1, 1, 1);
  const m = sky.material;
  Object.assign(m.uniforms, {
    uGain: { value: 1 },
    uNight: { value: 0 },
    uStars: { value: 1 },
    uHaze: { value: new Color() },
  });
  // The full disc is 60 000 units bright, which would flood the bloom pass.
  m.uniforms.showSunDisc.value = 0.01;
  m.uniforms.cloudDensity.value = 0.32;
  m.fragmentShader =
    'uniform float uGain;\nuniform float uNight;\nuniform float uStars;\nuniform vec3 uHaze;\n' +
    m.fragmentShader.replace('gl_FragColor = vec4( texColor, 1.0 );', NIGHT_GLSL);
  return sky;
}

function cloneLook(l: Look): Look {
  return { ...l, lightColor: l.lightColor.clone(), fogColor: l.fogColor.clone(), groundColor: l.groundColor.clone() };
}

function copyLook(out: Look, l: Look): void {
  blendLooks(out, l, l, 1);
}

const PLAIN_KEYS = ['envIntensity', 'exposure', 'fogDensity', 'skyGain', 'rayleigh', 'mie', 'clouds', 'night', 'sunElevation', 'sunAzimuth'] as const;

function blendLooks(out: Look, a: Look, b: Look, t: number): void {
  for (const key of PLAIN_KEYS) out[key] = lerp(a[key], b[key], t);
  out.fogColor.lerpColors(a.fogColor, b.fogColor, t);
  out.groundColor.lerpColors(a.groundColor, b.groundColor, t);
  // Dim the light, move it while it is dark, and bring it back. Sun and moon never sweep the campus.
  const half = t < 0.5 ? a : b;
  const swing = a === b ? 1 : Math.abs(t * 2 - 1);
  out.lightElevation = half.lightElevation;
  out.lightAzimuth = half.lightAzimuth;
  out.lightColor.copy(half.lightColor);
  out.lightIntensity = half.lightIntensity * swing;
}

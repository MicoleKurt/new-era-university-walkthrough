import {
  CircleGeometry,
  Color,
  DirectionalLight,
  DepthTexture,
  FogExp2,
  LessEqualCompare,
  LinearFilter,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  NearestFilter,
  NoColorSpace,
  PMREMGenerator,
  RedFormat,
  Scene,
  ShaderChunk,
  UnsignedIntType,
  Vector3,
  type WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import { lerp, smootherstep } from '../core/math';
import type { TimeOfDay } from '../types';
import { lightUniforms } from './baked-light';
import { SHADOW_ONLY, ShadowReach } from './shadow-reach';
import { SHADOW_FAR, SHADOW_NEAR } from './soft-shadows';
import { windUniforms } from './wind';
import { disposeSkies, SkyDome, type SkyInfo, type SkySet } from './sky';

// Humid air takes the same share of the light on every metre. three.js offers only a fog that is too clear nearby and too thick far away.
// Where the camera's view ends, at 1600 metres, it closes and takes the colour of the sky at the horizon, so that no edge is left there.
/** Colour of the air in front of distant things, against the haze at the horizon. Same colour as air() in blender/shot.py. */
const AIR = [0.55, 0.75, 1] as const;
ShaderChunk.fog_fragment = ShaderChunk.fog_fragment
  .replace('exp( - fogDensity * fogDensity * vFogDepth * vFogDepth )', 'exp( - fogDensity * vFogDepth - pow( vFogDepth / 1450.0, 8.0 ) )')
  .replace('mix( gl_FragColor.rgb, fogColor, fogFactor )', `mix( gl_FragColor.rgb, mix( fogColor, fogColor / vec3( ${AIR.map((v) => v.toFixed(2)).join(', ')} ), fogFactor * fogFactor ), fogFactor )`);

interface Look {
  /** Where the shadow-casting light stands, in degrees. Azimuth 0 is north (-Z), 90 is east (+X). */
  lightElevation: number;
  lightAzimuth: number;
  /** Light on a surface that faces it, in the sky's own units. */
  light: Color;
  /** Brightness of the scanned sky. */
  gain: number;
  envIntensity: number;
  exposure: number;
  fogColor: Color;
  fogDensity: number;
  /** Share of the haze's colour in the open sky. */
  veil: number;
  /** Share of the light that a metre of the haze at the ground takes. See render/layers.ts. */
  mist: number;
  /** Light that the ground sends back up. */
  groundColor: Color;
  /** Multiplies the light that was baked for the morning. */
  tint: Color;
  night: number;
}

/**
 * The part of the campus that receives shadows, seen from the sun. `right` and `up` are the axes that shadows are measured along. They have
 * length 1 and need not stand square to each other, see placeSun().
 */
export interface ShadowBox {
  center: Vector3;
  right: Vector3;
  up: Vector3;
  /** Half its width and height. */
  range: number;
  /** Whose shadows can be seen. Without it, everything in the box counts. */
  reach?: ShadowReach;
}

/** Sun directions match blender/campus.py, where the light was baked, and the still renders. */
const DAY_AZIMUTH = 152;

function looks(skies: SkySet): Record<TimeOfDay, Look> {
  const c = (v: readonly number[], k = 1): Color => new Color(v[0] * k, v[1] * k, v[2] * k);
  const air = (v: readonly number[], k = 1): Color => c([v[0] * AIR[0], v[1] * AIR[1], v[2] * AIR[2]], k);
  const day = skies.morning.info;
  const share = (i: SkyInfo, k: number, warm: [number, number, number] = [1, 1, 1]): Color =>
    new Color((i.sky[0] / day.sky[0]) * k * warm[0], (i.sky[1] / day.sky[1]) * k * warm[1], (i.sky[2] / day.sky[2]) * k * warm[2]);
  const { golden, night } = skies;
  const GOLD = 0.62;
  const DARK = 0.045;
  return {
    morning: {
      lightElevation: day.elevation, lightAzimuth: DAY_AZIMUTH, light: c(day.sun), gain: 1, envIntensity: 1, exposure: 1,
      fogColor: air(day.haze), fogDensity: 0.00026, veil: 0.1, mist: 0.0002, groundColor: new Color(0.44, 0.4, 0.33), tint: new Color(1, 1, 1), night: 0,
    },
    golden: {
      lightElevation: 13, lightAzimuth: 248, light: new Color('#ffae6a').multiplyScalar(3.1), gain: GOLD, envIntensity: 1, exposure: 1.25,
      fogColor: air(golden.info.haze, GOLD), fogDensity: 0.00034, veil: 0.04, mist: 0.0009, groundColor: new Color(0.24, 0.19, 0.14), tint: share(golden.info, GOLD, [1.05, 0.96, 0.8]), night: 0,
    },
    night: {
      lightElevation: 42, lightAzimuth: 128, light: c(night.info.sun, 0.012), gain: DARK, envIntensity: 1, exposure: 3.4,
      fogColor: air([night.info.haze[0] * CITY[0], night.info.haze[1] * CITY[1], night.info.haze[2] * CITY[2]], DARK * NIGHT_SKY), fogDensity: 0.0002, veil: 0.3, mist: 0.0005, groundColor: new Color(0.012, 0.012, 0.014), tint: share(night.info, DARK * CITY_LIGHT), night: 1,
    },
  };
}

/** Street lamps, signs and headlights of the city light walls from everywhere, so none of them is black. */
const CITY_LIGHT = 2.2;
/** The scan of the night was exposed for so long that its sky looks like early morning. What the camera sees of it is this much darker; the light it gives stays. */
const NIGHT_SKY = 0.32;
/** Lamps of the city colour the haze above it, so the night sky is a murky grey instead of navy. */
const CITY = [1.7, 1.3, 1] as const;
/** Where the moon of the scan is put. */
const MOON_AZIMUTH = 96;

const TRANSITION_SECONDS = 3.2;
const ENV_INTERVAL = 0.22;
const SKY_SIZE = 1400;
/** Tangent of half the apparent size of the sun, with the glow of thin cloud around it. */
const SOFTNESS = 0.008;

/** Sky, sun or moon, haze and image-based light. Blends between the three times of day. */
export class Environment implements ShadowBox {
  readonly sun = new DirectionalLight();
  readonly fog = new FogExp2(0xffffff, 0.001);
  readonly state: Look;
  time: TimeOfDay = 'morning';

  private readonly looks: Record<TimeOfDay, Look>;
  private readonly turn: Record<TimeOfDay, number>;
  private readonly sky: SkyDome;
  private readonly envSky: SkyDome;
  private readonly envScene = new Scene();
  private readonly envGround = new MeshBasicMaterial({ toneMapped: false });
  private readonly plain: Mesh<CircleGeometry, MeshStandardMaterial>;
  private pmrem: PMREMGenerator;
  private envTarget: WebGLRenderTarget | null = null;
  private from: Look | null = null;
  private fromTime: TimeOfDay = 'morning';
  private progress = 1;
  private frame = 0;
  private cloudTime = 0;
  private envTimer = 0;
  /** How far rain clouds cover the sky, and the light of a flash, 0 to 1 each. */
  private clouds = 0;
  private drawnClouds = 0;
  private flash = 0;
  private readonly lightDirection = new Vector3();
  readonly center = new Vector3();
  readonly right = new Vector3();
  readonly up = new Vector3();
  readonly reach = new ShadowReach();
  range = 60;

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly scene: Scene,
    private readonly skies: SkySet,
    groundY: number,
  ) {
    this.looks = looks(skies);
    this.state = cloneLook(this.looks.morning);
    // Turns each picture so that its own sun stands where the light comes from.
    const turn = (t: TimeOfDay, azimuth: number): number => ((azimuth - skies[t].info.azimuthInPicture) * Math.PI) / 180;
    this.turn = { morning: turn('morning', DAY_AZIMUTH), golden: turn('golden', this.looks.golden.lightAzimuth), night: turn('night', MOON_AZIMUTH) };
    this.pmrem = new PMREMGenerator(renderer);
    this.sky = new SkyDome(skies, 'picture', SKY_SIZE);
    direction(skies.night.info.elevation, MOON_AZIMUTH, this.sky.mesh.material.uniforms.uMoon.value as Vector3);
    this.envSky = new SkyDome(skies, 'light', 60);
    const ground = new Mesh(new CircleGeometry(40, 24).rotateX(-Math.PI / 2).translate(0, -3, 0), this.envGround);
    this.envScene.add(this.envSky.mesh, ground);

    // The land beyond the modelled city, just under its ground, fading into the haze.
    const land = new MeshStandardMaterial({ color: '#6e7466', roughness: 1 });
    // It lies under the campus as well. There it is dark, or it would shine through every hairline gap of the ground.
    land.onBeforeCompile = (shader) => {
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <color_fragment>',
        '#include <color_fragment>\ndiffuseColor.rgb *= mix( 0.3, 1.0, smoothstep( 120.0, 320.0, length( vViewPosition ) ) );',
      );
    };
    this.plain = new Mesh(new CircleGeometry(4000, 64).rotateX(-Math.PI / 2), land);
    this.plain.position.y = groundY;
    this.plain.receiveShadow = true;
    this.plain.name = 'plain';

    scene.fog = this.fog;
    this.sun.castShadow = true;
    this.sun.shadow.camera.layers.enable(SHADOW_ONLY);
    scene.add(this.sky.mesh, this.plain, this.sun, this.sun.target);
    const open = skies.morning.info.sky;
    lightUniforms.uBakeOpen.value.setRGB(open[0] / Math.PI, open[1] / Math.PI, open[2] / Math.PI);
    this.apply();
    this.renderEnvironment();
  }


  setTime(time: TimeOfDay, instant = false): void {
    this.fromTime = this.time;
    this.time = time;
    if (instant) {
      copyLook(this.state, this.looks[time]);
      this.fromTime = time;
      this.progress = 1;
      this.apply();
      this.renderEnvironment();
      return;
    }
    this.from = cloneLook(this.state);
    this.progress = 0;
  }

  /** `clouds`: how far rain clouds have moved in. `flash`: lightning at this moment. */
  setStorm(clouds: number, flash: number): void {
    if (clouds === this.clouds && flash === this.flash) return;
    this.clouds = clouds;
    this.flash = flash;
    this.apply();
    // The light from the sky is drawn anew in steps, not in every frame.
    if (Math.abs(clouds - this.drawnClouds) < 0.12 && clouds % 1 !== 0) return;
    if (clouds === this.drawnClouds) return;
    this.drawnClouds = clouds;
    this.renderEnvironment();
  }

  setShadow(size: number, range: number): void {
    const { shadow } = this.sun;
    if (shadow.mapSize.x !== size) {
      shadow.mapSize.set(size, size);
      shadow.map?.depthTexture?.dispose();
      shadow.map?.dispose();
      shadow.map = shadowMap(size);
    }
    if (this.range !== range || shadow.camera.right !== range) {
      this.range = range;
      const c = shadow.camera;
      c.left = c.bottom = -range;
      c.right = c.top = range;
      c.near = SHADOW_NEAR;
      c.far = SHADOW_FAR;
      c.updateProjectionMatrix();
    }
    // Half the width of the sun with its bright surroundings is about 0.45 degrees: an edge widens by 8 millimetres on every metre to each side.
    shadow.radius = (SOFTNESS * size) / (2 * range);
    // Margins against speckles. The first, along the light, stays at two centimetres, because whatever is closer to a wall than that
    // is lit as if the wall were not there. The second, in
    // placeSun(), moves the point off its surface by about a pixel of the shadow map.
    shadow.bias = -0.02 / (shadow.camera.far - shadow.camera.near);
  }

  /** `focus`: where shadows matter most. `eye`: the camera, which the sky follows. */
  update(dt: number, focus: Vector3, eye: Vector3): void {
    // Only where the picture is gathered from several frames. On the low level turning reads would flicker. See soft-shadows.ts.
    this.frame = this.sun.shadow.mapSize.x > 1024 ? (this.frame + 1) % 16 : 0;
    this.sun.shadow.intensity = 1 + this.frame;
    if (this.progress < 1 && this.from) {
      this.progress = Math.min(1, this.progress + dt / TRANSITION_SECONDS);
      blendLooks(this.state, this.from, this.looks[this.time], smootherstep(this.progress));
      this.apply();
      this.envTimer -= dt;
      if (this.envTimer <= 0 || this.progress === 1) {
        this.envTimer = ENV_INTERVAL;
        this.renderEnvironment();
      }
    }
    this.sky.mesh.position.copy(eye);
    this.drift(dt);
    this.placeSun(focus);
  }

  /**
   * The clouds of the day wander a few degrees to and fro in ten minutes, slower than anybody can see them turn round. Only in the picture
   * of the day was the sun taken out, so in the others it would leave its light.
   */
  private drift(dt: number): void {
    if (windUniforms.uWindStrength.value === 0) return; // Somebody asked for less motion.
    this.cloudTime += dt;
    const { morning } = this.turn;
    const at = morning + 0.087 * Math.sin((this.cloudTime * Math.PI) / 300);
    const from = this.progress < 1 ? this.fromTime : this.time;
    this.sky.mesh.material.uniforms.uTurn.value = [from, this.time].map((t) => (t === 'morning' ? at : this.turn[t]));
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
    disposeSkies(this.skies);
    this.envGround.dispose();
    this.plain.geometry.dispose();
    this.plain.material.dispose();
    this.sun.dispose();
  }

  private apply(): void {
    const s = this.state;
    const mix = this.progress < 1 ? smootherstep(this.progress) : 0;
    const a = this.progress < 1 ? this.fromTime : this.time;
    const gain = { morning: this.looks.morning.gain, golden: this.looks.golden.gain, night: this.looks.night.gain };
    direction(s.lightElevation, s.lightAzimuth, this.lightDirection);
    this.envSky.set(a, this.time, mix, this.turn, gain);
    this.sky.set(a, this.time, mix, this.turn, { ...gain, night: gain.night * NIGHT_SKY });
    this.sky.mesh.material.uniforms.uDim.value = s.night;
    for (const { mesh } of [this.sky, this.envSky]) mesh.material.uniforms.uStorm.value.w = 0;
    const u = this.sky.mesh.material.uniforms;
    (u.uHaze.value as Color).setRGB(s.fogColor.r / AIR[0], s.fogColor.g / AIR[1], s.fogColor.b / AIR[2]);
    u.uVeil.value = s.veil;
    (u.uSunDirection.value as Vector3).copy(this.lightDirection);
    // Only the day picture had its sun taken out. The evening and night skies still show their sun and moon.
    (u.uSunGlow.value as Color).copy(s.light).multiplyScalar(this.time === 'morning' ? (a === 'morning' ? 1 : mix) : 0);
    this.sun.color.copy(s.light);
    this.sun.intensity = 1;
    this.fog.color.copy(s.fogColor);
    this.fog.density = s.fogDensity;
    this.envGround.color.copy(s.groundColor);
    lightUniforms.uBakeTint.value.copy(s.tint);
    lightUniforms.uBakeCity.value = lerp(1, CITY_LIGHT, s.night);
    if (this.clouds > 0 || this.flash > 0) this.cloud(s.night);
    lightUniforms.uBakeSun.value = this.time === 'morning' && this.progress === 1 ? 1 : 0;
  }

  /** Under rain clouds hardly any sun is left, and what the whole sky gives is grey and about a third. */
  private cloud(night: number): void {
    const c = this.clouds;
    const lit = 1 + this.flash * (night > 0.5 ? 14 : 2.4);
    this.sun.intensity = 1 - 0.985 * c;
    // At night the lamps of the city light the clouds from below.
    const grey = (this.fog.color.r * 0.35 + this.fog.color.g * 0.45 + this.fog.color.b * 0.2) * (1 + 1.9 * night);
    const less = 1 - 0.75 * night;
    this.fog.color.lerp(GREY.setRGB(grey * 0.425, grey * 0.43, grey * 0.44), c).multiplyScalar(lit);
    this.fog.density += 0.002 * c;
    const tint = lightUniforms.uBakeTint.value;
    tint.set(tint.r * (1 - 0.57 * c * less), tint.g * (1 - 0.55 * c * less), tint.b * (1 - 0.53 * c * less)).multiplyScalar(lit);
    for (const { mesh } of [this.sky, this.envSky]) {
      const u = mesh.material.uniforms;
      u.uStorm.value.set(grey * (0.525 + 0.1 * night) * lit, grey * 0.53 * lit, grey * (0.545 - 0.05 * night) * lit, c);
      (u.uHaze.value as Color).copy(this.fog.color);
    }
    (this.sky.mesh.material.uniforms.uSunGlow.value as Color).multiplyScalar(1 - c);
  }

  /**
   * Follows the focus in whole shadow texels, so shadow edges do not crawl while walking.
   *
   * The walls of the campus run along x and z, and so do its ledges, sills and steps. Seen squarely from the sun they lie slanted on the shadow
   * map, and a thin ledge would throw a saw-tooth line. So the rows of the map run along x and its columns along z: then no edge in these
   * directions crosses a texel, whatever its shadow falls on.
   */
  private placeSun(focus: Vector3): void {
    const { shadow } = this.sun;
    const { right, up, lightDirection: sun } = this;
    const texel = (this.range * 2) / shadow.mapSize.x;
    right.crossVectors(SOUTH, sun).normalize();
    up.crossVectors(EAST, sun).normalize();
    if (AXIS.crossVectors(up, right).dot(sun) < 0) up.negate();
    // A point is found again from its two measures with the help of what the axes share.
    const share = right.dot(up);
    const x = Math.round(focus.dot(right) / texel) * texel;
    const y = Math.round(focus.dot(up) / texel) * texel;
    const z = focus.dot(sun);
    const k = 1 / (1 - share * share);
    this.center.set(0, 0, 0).addScaledVector(right, (x - share * y) * k).addScaledVector(up, (y - share * x) * k).addScaledVector(sun, z);
    this.sun.target.position.copy(this.center);
    this.sun.position.copy(this.center).addScaledVector(sun, 200);
    // The same slant for the camera that draws the map. It looks along the light with y up, see DirectionalLightShadow.
    ACROSS.crossVectors(UP, sun).normalize();
    AXIS.crossVectors(sun, ACROSS);
    const c = shadow.camera;
    const m = c.projectionMatrix.elements;
    [m[0], m[4], m[1], m[5]] = [right.dot(ACROSS), right.dot(AXIS), up.dot(ACROSS), up.dot(AXIS)].map((v) => v / this.range);
    c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    // Slanted texels are longer than square ones, and the margin against speckles grows with them.
    shadow.normalBias = ((3 * this.range) / shadow.mapSize.x) * Math.sqrt(k);
  }
}

const EAST = new Vector3(1, 0, 0);
const SOUTH = new Vector3(0, 0, 1);
const ACROSS = new Vector3();
const AXIS = new Vector3();
const UP = new Vector3(0, 1, 0);
const GREY = new Color();

function direction(elevation: number, azimuth: number, out: Vector3): Vector3 {
  const e = (elevation * Math.PI) / 180;
  const a = (azimuth * Math.PI) / 180;
  return out.set(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e));
}

/** Only the depth is read. The colours beside it, which three.js would keep in full, get one channel, which is all a frame buffer needs here. */
function shadowMap(size: number): WebGLRenderTarget {
  const target = new WebGLRenderTarget(size, size, { format: RedFormat, colorSpace: NoColorSpace, minFilter: NearestFilter, magFilter: NearestFilter });
  const depth = new DepthTexture(size, size, UnsignedIntType);
  depth.compareFunction = LessEqualCompare;
  depth.minFilter = depth.magFilter = LinearFilter;
  target.depthTexture = depth;
  return target;
}

const COLORS = ['fogColor', 'groundColor', 'tint'] as const;
const NUMBERS = ['gain', 'envIntensity', 'exposure', 'fogDensity', 'veil', 'mist', 'night'] as const;

function cloneLook(l: Look): Look {
  return { ...l, light: l.light.clone(), fogColor: l.fogColor.clone(), groundColor: l.groundColor.clone(), tint: l.tint.clone() };
}

function copyLook(out: Look, l: Look): void {
  blendLooks(out, l, l, 1);
}

function blendLooks(out: Look, a: Look, b: Look, t: number): void {
  for (const key of NUMBERS) out[key] = lerp(a[key], b[key], t);
  for (const key of COLORS) out[key].lerpColors(a[key], b[key], t);
  // Dim the light, move it while it is dark, and bring it back. Sun and moon never sweep the campus.
  const half = t < 0.5 ? a : b;
  out.lightElevation = half.lightElevation;
  out.lightAzimuth = half.lightAzimuth;
  out.light.copy(half.light).multiplyScalar(a === b ? 1 : Math.abs(t * 2 - 1));
}

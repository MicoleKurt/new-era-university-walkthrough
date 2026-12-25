import { BackSide, Matrix3, Matrix4, Mesh, type Quaternion, ShaderMaterial, SphereGeometry, type Texture, Vector2, type Vector3 } from 'three';
import { imageTexture } from '../core/images';
import type { StopRender } from '../types';

const VERTEX = /* glsl */ `
varying vec3 vDirection;
void main() {
  vDirection = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`;

const FRAGMENT = /* glsl */ `
#include <common>
uniform sampler2D uAround, uFront;
uniform mat3 uToFront;
uniform vec2 uTan;
uniform float uK, uOpacity;
varying vec3 vDirection;
void main() {
  vec3 d = normalize( vDirection );
  vec2 uv = vec2( atan( d.x, - d.z ) * RECIPROCAL_PI2, 0.5 - asin( clamp( d.y, -1.0, 1.0 ) ) * RECIPROCAL_PI );
  vec2 dx = dFdx( uv ), dy = dFdy( uv );
  dx.x -= floor( dx.x + 0.5 ); dy.x -= floor( dy.x + 0.5 );
  vec3 c = textureGrad( uAround, uv, dx, dy ).rgb;

  vec3 p = uToFront * d;
  vec2 q = p.xy / max( - p.z, 1e-3 ) / uTan;
  vec2 fuv = vec2( 0.5 + 0.5 * q.x, 0.5 - 0.5 * q.y );
  vec3 front = textureGrad( uFront, fuv, dFdx( fuv ), dFdy( fuv ) ).rgb;
  float inside = p.z < 0.0 ? 1.0 - smoothstep( 0.9, 0.995, max( abs( q.x ), abs( q.y ) ) ) : 0.0;
  c = pow( mix( c, front, inside ), vec3( 2.2 ) );

  gl_FragColor = vec4( - log( 1.0 - min( c, vec3( 0.996 ) ) ) / uK, uOpacity );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/**
 * Shows the picture that Blender traced from a tour stop, on a sphere around the camera and over the live scene. It was
 * taken from the same point with the same light, so the live view can dissolve into it and the visitor can look around.
 */
export class StillDome {
  readonly mesh: Mesh<SphereGeometry, ShaderMaterial>;
  private readonly cache = new Map<string, Promise<Texture>>();
  private wanted: StopRender | null = null;
  private shown: StopRender | null = null;
  private level = 0;

  constructor(private readonly base: string) {
    const material = new ShaderMaterial({
      name: 'still', side: BackSide, transparent: true, depthTest: false, depthWrite: false, fog: false, vertexShader: VERTEX, fragmentShader: FRAGMENT,
      uniforms: { uAround: { value: null }, uFront: { value: null }, uToFront: { value: new Matrix3() }, uTan: { value: new Vector2(1, 1) }, uK: { value: 1 }, uOpacity: { value: 0 } },
    });
    this.mesh = new Mesh(new SphereGeometry(5, 64, 32), material);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 1000;
    this.mesh.visible = false;
    this.mesh.name = 'still';
  }

  /** 0: the live scene. 1: the picture covers it completely. */
  get opacity(): number {
    return this.level;
  }

  /** Starts the download early, so that the picture is ready on arrival. */
  preload(still: StopRender): Promise<[Texture, Texture]> {
    const task = Promise.all([this.load(still.around, true), this.load(still.front, false)]);
    task.catch(() => undefined);
    return task;
  }

  /** `rotation`: the camera's orientation in the main view. */
  show(still: StopRender, rotation: Quaternion): void {
    this.wanted = still;
    const toFront = new Matrix3().setFromMatrix4(new Matrix4().makeRotationFromQuaternion(rotation)).transpose();
    void this.preload(still).then(
      ([around, front]) => {
        if (this.wanted !== still) return;
        this.shown = still;
        const u = this.mesh.material.uniforms;
        u.uAround.value = around;
        u.uFront.value = front;
        u.uToFront.value.copy(toFront);
        u.uTan.value.set(...still.tan);
        u.uK.value = still.k;
      },
      () => {
        // The live scene stays, so a missing picture is not worth a message.
        if (this.wanted === still) this.wanted = null;
      },
    );
  }

  hide(): void {
    this.wanted = null;
  }

  update(dt: number, eye: Vector3): void {
    const ready = this.wanted !== null && this.shown === this.wanted;
    this.level = Math.min(1, Math.max(0, this.level + (ready ? dt / 1.1 : -dt / 0.4)));
    this.mesh.visible = this.level > 0;
    this.mesh.position.copy(eye);
    this.mesh.material.uniforms.uOpacity.value = this.level * this.level * (3 - 2 * this.level);
  }

  dispose(): void {
    for (const task of this.cache.values()) void task.then((t) => t.dispose(), () => undefined);
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }

  private load(url: string, wrap: boolean): Promise<Texture> {
    const known = this.cache.get(url);
    if (known) return known;
    const task = fetch(this.base + url).then(async (r) => {
      if (!r.ok) throw new Error(`${url}: ${r.status}`);
      const t = await imageTexture(await r.arrayBuffer(), url, { wrap });
      t.anisotropy = 4;
      return t;
    });
    this.cache.set(url, task);
    task.catch(() => this.cache.delete(url));
    // Pictures are large. Keep those on show and the next stop's.
    for (const old of [...this.cache.keys()].slice(0, Math.max(0, this.cache.size - 6))) {
      const used = [this.shown, this.wanted].some((s) => s && (s.around === old || s.front === old));
      if (used) continue;
      void this.cache.get(old)?.then((t) => t.dispose(), () => undefined);
      this.cache.delete(old);
    }
    return task;
  }
}

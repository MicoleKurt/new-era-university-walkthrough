import { CustomBlending, DynamicDrawUsage, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, OneFactor, PlaneGeometry, ShaderMaterial, SrcColorFactor, type Vector3, ZeroFactor } from 'three';
import type { CampusData, Interior, Vec3 } from '../types';

/*
 * In rooms light comes from everywhere, so what stands there throws no sharp shadow but takes some of the light from the floor around it. The traced
 * light knew no chairs and people. These are soft dark patches under them, all in one draw call.
 */

/** Half the width of a thing and how much light it takes at the middle. */
const CHAIR = [0.26, 0.42] as const;
const STANDING = [0.13, 0.4] as const;
const CHAIRS = /chair/;
/** How far the patch fades out around the thing. */
const SOFT = 0.42;

const VERTEX = /* glsl */ `
attribute vec4 aSpot; // place on the floor, and the turn
attribute vec2 aShade;
varying vec2 vAt;
varying vec2 vShade;
void main() {
  float reach = aShade.x + ${SOFT.toFixed(2)};
  vAt = position.xy * 2.0 * reach;
  vShade = aShade;
  float c = cos( aSpot.w ), s = sin( aSpot.w );
  gl_Position = projectionMatrix * viewMatrix * vec4( aSpot.xyz + vec3( vAt.x * c + vAt.y * s, 0.012, vAt.y * c - vAt.x * s ), 1.0 );
}`;
const FRAGMENT = /* glsl */ `
varying vec2 vAt;
varying vec2 vShade;
void main() {
  float away = length( max( abs( vAt ) - vShade.x + 0.08, 0.0 ) ) / ${(SOFT + 0.08).toFixed(2)};
  float left = max( 1.0 - away * away, 0.0 );
  gl_FragColor = vec4( vec3( 1.0 - vShade.y * left * left ), 1.0 );
}`;

type Spot = readonly [x: number, y: number, z: number, yaw: number, half: number, dark: number];

/** What stands in rooms: chairs from the lists of things, and people of the gatherings who stay where they are. */
export function roomSpots(rooms: Pick<Interior, 'min' | 'max'>[], instances: CampusData['instances'], people: { position: Vec3 }[]): Spot[] {
  const inside = ({ 0: x, 1: y, 2: z }: { 0: number; 1: number; 2: number }): boolean =>
    rooms.some(({ min, max }) => x > min[0] && x < max[0] && y > min[1] - 0.3 && y < max[1] && z > min[2] && z < max[2]);
  const chairs = Object.entries(instances).filter(([kind]) => CHAIRS.test(kind)).flatMap(([, rows]) => rows).filter(inside);
  const near = (at: readonly number[]): boolean => chairs.some(([x, , z]) => Math.hypot(x - at[0], z - at[2]) < 0.45);
  return [
    ...chairs.map(([x, y, z, yaw]): Spot => [x, y, z, yaw, ...CHAIR]),
    ...people.filter(({ position }) => inside(position) && !near(position)).map(({ position }): Spot => [...position, 0, ...STANDING]),
  ];
}

export class SoftShade {
  readonly mesh: Mesh<InstancedBufferGeometry, ShaderMaterial>;
  private readonly spots: InstancedBufferAttribute;

  /** The first patch belongs to the visitor. */
  constructor(list: Spot[]) {
    const plane = new PlaneGeometry(1, 1).rotateX(Math.PI);
    const all: Spot[] = [[0, -1e4, 0, 0, ...STANDING], ...list];
    const geometry = new InstancedBufferGeometry().setIndex(plane.index).setAttribute('position', plane.getAttribute('position')) as InstancedBufferGeometry;
    geometry.instanceCount = all.length;
    this.spots = new InstancedBufferAttribute(Float32Array.from(all.flatMap((s) => s.slice(0, 4))), 4).setUsage(DynamicDrawUsage);
    geometry.setAttribute('aSpot', this.spots);
    geometry.setAttribute('aShade', new InstancedBufferAttribute(Float32Array.from(all.flatMap((s) => s.slice(4))), 2));
    this.mesh = new Mesh(geometry, new ShaderMaterial({
      name: 'soft-shade', vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, depthWrite: false, toneMapped: false,
      // What is there times the patch. The alpha channel, which tells the mirror pass about gloss, stays.
      blending: CustomBlending, blendSrc: ZeroFactor, blendDst: SrcColorFactor, blendSrcAlpha: ZeroFactor, blendDstAlpha: OneFactor,
      polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4,
    }));
    this.mesh.name = 'soft-shade';
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = -1;
  }

  /** `feet`: where the visitor stands in a room, or null. Without a room there is nothing to draw. */
  update(inRoom: boolean, feet: Vector3 | null): void {
    this.mesh.visible = inRoom;
    if (!inRoom) return;
    this.spots.setXYZ(0, feet?.x ?? 0, feet?.y ?? -1e4, feet?.z ?? 0);
    this.spots.clearUpdateRanges();
    this.spots.addUpdateRange(0, 4);
    this.spots.needsUpdate = true;
  }

  dispose(): void {
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }
}

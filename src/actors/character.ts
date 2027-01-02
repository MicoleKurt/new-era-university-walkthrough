import {
  type AnimationAction,
  AnimationClip,
  AnimationMixer,
  Group,
  LoopOnce,
  type Material,
  type Mesh,
  type MeshStandardMaterial,
  type Object3D,
  type SkinnedMesh,
  Vector3,
  Quaternion,
} from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';
import { AssetError } from '../core/campus-data';
import { clamp, damp, lerp } from '../core/math';
import { collectMaterials, disposeTree, isMesh, isStandard, materialsOf } from '../world/scene-utils';
import { headsFor, TONES } from './cast';
import { dressCloth, isWorn } from './cloth';
import { lidOf } from './eyes';
import { dressFace, hasFace, type Mood } from './face';
import { fitLenses } from './glasses';
import { growLashes, LASH_RANGE } from './lashes';
import { coverSamples, dressStrands, FINE_RANGE, type FineHair, HAIR_TONE, isStrands, strandsFor } from './fine-hair';
import { gaitFor } from './locomotion';
import { Manner } from './manner';
import { PoseAtlas } from './pose-atlas';
import { bareTone, dressBareSkin, isBareSkin } from './skin';
import { addStances, LEFT_ARM, ready } from './stances';
import { Umbrella } from './umbrella';

const HAIR = /^hair/i;
export const isHair = (m: Material): boolean => HAIR.test(m.name);

// Three.js cuts a card along one value of its alpha, which leaves the ends of long hair as hard strips. The strands get thinner towards
// their ends in the picture, and here they also cover fewer samples of a pixel, so locks run out softly. It costs no extra pass.
const HAIR_EDGE = /* glsl */ `
#ifdef ALPHA_TO_COVERAGE
  float hairSoft = max( 0.62, 1.4 * fwidth( diffuseColor.a ) );
  diffuseColor.a = clamp( ( diffuseColor.a - 0.16 ) / hairSoft, 0.0, 1.0 );
  // A half covered pixel in front of a white shirt looks far too light, so the curve bends.
  diffuseColor.a *= 2.0 - diffuseColor.a;
  // At the outline there is one strand next to the other with air between them, not the edge of a helmet.
  float hairRim = 1.0 - abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) );
  diffuseColor.a *= 1.0 - smoothstep( 0.80, 1.0, hairRim ) * smoothstep( 0.46, 0.72, hairFine * 0.65 + hairThick * 0.35 );
  if ( diffuseColor.a < 0.1 ) discard;
#else
  #include <alphatest_fragment>
#endif
diffuseColor.rgb *= 0.62 + 0.46 * hairFine + 0.34 * hairThick;`;

/** Single strands and the locks they gather in, which are thinner than the picture on the cards can show. */
const HAIR_STRANDS = /* glsl */ `
varying vec3 vStrand;
float strandCell( vec3 p ) { return fract( sin( dot( p, vec3( 127.1, 311.7, 74.7 ) ) ) * 43758.5453 ); }
float strandNoise( vec3 p ) {
  // Too far away to tell them apart, so nothing may flicker.
  float seen = 1.0 - smoothstep( 0.35, 1.1, max( length( dFdx( p.xz ) ), length( dFdy( p.xz ) ) ) );
  vec3 i = floor( p ), f = fract( p );
  f = f * f * ( 3.0 - 2.0 * f );
  const vec2 e = vec2( 0.0, 1.0 );
  float n = mix(
    mix( mix( strandCell( i ), strandCell( i + e.yxx ), f.x ), mix( strandCell( i + e.xyx ), strandCell( i + e.yyx ), f.x ), f.y ),
    mix( mix( strandCell( i + e.xxy ), strandCell( i + e.yxy ), f.x ), mix( strandCell( i + e.xyy ), strandCell( i + 1.0 ), f.x ), f.y ), f.z );
  return mix( 0.5, n, seen );
}
float hairFine = 0.5, hairThick = 0.5;
`;

/*
 * Light runs along a strand rather than off a flat card: a ring of shine lies across the hair, with a second one in its own colour behind it,
 * and neighbouring cards no longer differ in brightness. Strands are taken to hang down over whatever is below them.
 */
const HAIR_PARS = /* glsl */ `#include <lights_physical_pars_fragment>
float hairLock = 0.0;
vec3 hairRing( const in vec3 strand, const in vec3 halfway, const in vec3 tint ) {
  float a = dot( normalize( strand ), halfway ), b = dot( normalize( strand + halfway * 0.16 ), halfway );
  // Strand by strand: some shine and the ones beside them do not.
  float streak = smoothstep( 0.25, 0.85, hairFine ) * ( 0.35 + 1.3 * hairThick );
  return streak * ( vec3( 0.022 ) * pow( max( 0.0, 1.0 - a * a ), 40.0 ) + tint * 1.1 * pow( max( 0.0, 1.0 - b * b ), 22.0 ) );
}
void RE_Direct_Hair( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  vec3 down = - viewMatrix[ 1 ].xyz;
  vec3 strand = normalize( down - geometryNormal * dot( down, geometryNormal ) * 0.94 + geometryNormal * hairLock );
  float facing = dot( geometryNormal, directLight.direction ), along = dot( strand, directLight.direction );
  float round = sqrt( max( 0.0, 1.0 - along * along ) ), lit = saturate( ( facing + 0.35 ) / 1.35 );
  reflectedLight.directDiffuse += directLight.color * BRDF_Lambert( material.diffuseColor ) * mix( saturate( facing ), round * lit, 0.65 );
  reflectedLight.directSpecular += directLight.color * lit * round * hairRing( strand, normalize( directLight.direction + geometryViewDir ), material.diffuseColor );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Hair`;

/** Hair is made of cards with strands on them. Soft edges and a shine that follows the strands keep them from looking like paper. */
export function dressHair(material: Material): void {
  coverSamples(material);
  // Cards point in all directions. Hair as a whole is round, so each one takes most of its light from where it is on the head.
  const { crown = [1.6, 0.03] } = material.userData as { crown?: [number, number] };
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader.replace(
      '#include <beginnormal_vertex>',
      `#include <beginnormal_vertex>\nvStrand = position - vec3( 0.0, ${crown[0].toFixed(3)}, ${(crown[1] - 0.03).toFixed(3)} );\nvec3 fromCrown = vec3( position.x, max( 0.0, position.y - ${crown[0].toFixed(3)} ), position.z - ${crown[1].toFixed(3)} );\nobjectNormal = normalize( objectNormal * 0.2 + normalize( fromCrown + vec3( 0.0, 0.004, 0.0 ) ) );`,
    );
    shader.vertexShader = `varying vec3 vStrand;\n${shader.vertexShader}`;
    shader.fragmentShader = (HAIR_STRANDS + shader.fragmentShader)
      .replace('#include <map_fragment>', '#include <map_fragment>\n// They run from the crown outwards and then down.\nvec3 hairRun = vec3( normalize( vStrand.xz + 1e-4 ), length( vStrand ) ).xzy;\nhairFine = strandNoise( hairRun * vec3( 34.0, 11.0, 34.0 ) );\nhairThick = strandNoise( hairRun * vec3( 8.0, 6.0, 8.0 ) + 9.0 );')
      .replace('#include <color_fragment>', `#include <color_fragment>\n${HAIR_TONE}`)
      .replace('#include <alphatest_fragment>', HAIR_EDGE)
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n#ifdef DOUBLE_SIDED\nnormal *= faceDirection;\n#endif')
      .replace('#include <lights_physical_pars_fragment>', HAIR_PARS)
      // Light strands of the picture lie a little higher than dark ones, which breaks the ring up.
      .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nhairLock = clamp( ( sqrt( dot( diffuseColor.rgb, vec3( 0.3333 ) ) ) - 0.15 ) * 1.6, -0.2, 0.25 );')
      .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectSpecular *= 0.10 + 0.75 * hairFine * hairThick;');
  };
  material.customProgramCacheKey = () => `hair-${crown.join()}`;
}

/** Hair and clothes have shaders of their own, which a copy of a material does not take along. */
export function dress(material: Material): void {
  if (isStrands(material)) dressStrands(material);
  else if (isHair(material)) dressHair(material);
  else if (isWorn(material)) dressCloth(material);
  else if (isBareSkin(material)) dressBareSkin(material);
}

/**
 * The clips drop the jaw much further than people do when they speak, and face.ts moves the lips as well. So talking is left to the lips,
 * and laughing and eating keep part of it.
 */
export function calmJaw(clips: AnimationClip[], jaw: Object3D | undefined): void {
  if (!jaw) return;
  const turn = new Quaternion();
  for (const { name, tracks } of clips) {
    const share = /Talk|Speak/.test(name) ? 0 : 0.4;
    for (const track of tracks) {
      if (track.name !== `${jaw.name}.quaternion`) continue;
      for (let i = 0; i < track.values.length; i += 4) turn.copy(jaw.quaternion).slerp(new Quaternion().fromArray(track.values, i), share).toArray(track.values, i);
    }
  }
}

type ClipName = 'Idle' | 'Walk' | 'Run' | 'Wave';
/** How the crowd file names its people. */
const PERSON = 'Crowd_';

/** A loaded student model that can be cloned any number of times. Clones share geometry and textures. */
export class CharacterAsset {
  readonly clips: Record<ClipName, AnimationClip>;
  private atlas: PoseAtlas | null = null;
  private readonly arms = new Map<string, AnimationClip>();

  constructor(
    private readonly gltf: GLTF,
    file: string,
  ) {
    calmJaw(gltf.animations, gltf.scene.getObjectByName('jaw'));
    const find = (name: ClipName): AnimationClip => {
      const clip = AnimationClip.findByName(gltf.animations, name);
      if (!clip) throw new AssetError(file, `${file} has no "${name}" animation.`);
      return clip;
    };
    this.clips = { Idle: find('Idle'), Walk: find('Walk'), Run: find('Run'), Wave: find('Wave') };
    gltf.scene.updateMatrixWorld(true);
    addStances(gltf.scene, gltf.animations);
    const head = gltf.scene.getObjectByName('head');
    const at = head && new Vector3().setFromMatrixPosition(head.matrixWorld);
    gltf.scene.traverse((o) => {
      if (isMesh(o) && /^skin/i.test(materialsOf(o)[0].name)) closeSeam(o);
    });
    for (const m of collectMaterials(gltf.scene)) {
      if (at && isHair(m)) m.userData.crown = [at.y + 0.07, at.z];
      if (isBareSkin(m)) m.userData.tone = bareTone(m, file);
      dress(m);
      // Letters and cheeks are seen at a slant.
      if (/^(LACE|SKIN_[fm]\d)/.test(m.name) && isStandard(m) && m.map) m.map.anisotropy = 4;
    }
  }

  /** `person`: in a file with several people, the one to keep. */
  create(tint = 0, person: string | null = null): Character {
    const model = cloneSkinned(this.gltf.scene);
    let tone: number[] | null = null;
    if (person) {
      // Walkers wear the heads of the others in their file, too, so that nobody meets the same student twice.
      const heads = headsFor(person).filter((name) => this.has(name));
      const head = heads[Math.floor(((tint * 91.7) % 1) * heads.length)] ?? person;
      if (head !== person) {
        const body = model.getObjectByName(PERSON + person);
        const [mine, theirs] = [person, head].map((name) => headOf(model.getObjectByName(PERSON + name)));
        if (body && mine.length > 0 && theirs.length > 0) {
          mine.forEach((o) => o.removeFromParent());
          theirs.forEach((o) => body.add(o));
          const [from, to] = [TONES[person], TONES[head]];
          if (from && to) tone = to.map((v, i) => v / from[i]);
        }
      }
      this.others(model, person).forEach((o) => o.removeFromParent());
      // Two walkers with the same look differ in height and build.
      const grown = this.scaleOf(person) * (0.96 + 0.08 * ((tint * 7.31) % 1));
      const broad = grown * (0.96 + 0.1 * ((tint * 3.77) % 1));
      model.scale.x *= broad;
      model.scale.y *= grown;
      model.scale.z *= broad;
    }
    return new Character(this, model, tint, person, tone);
  }

  /** One of the clips from stances.ts, if this file has bones for it. */
  stance(name: string): AnimationClip | null {
    const clip = AnimationClip.findByName(this.gltf.animations, name);
    return clip ? ready(clip) : null;
  }

  /** Only the left arm of a clip. */
  arm(name: string): AnimationClip | null {
    const known = this.arms.get(name);
    if (known) return known;
    const clip = this.stance(name);
    if (!clip) return null;
    const only = new AnimationClip(`${name}Arm`, clip.duration, clip.tracks.filter((t) => LEFT_ARM.test(t.name)));
    this.arms.set(name, only);
    return only;
  }

  has(person: string): boolean {
    return this.gltf.scene.getObjectByName(PERSON + person) !== undefined;
  }

  /** The meshes of a node, one for each material. */
  parts(name: string): SkinnedMesh[] {
    const out: SkinnedMesh[] = [];
    this.gltf.scene.getObjectByName(name)?.traverse((o) => {
      if (isSkinned(o)) out.push(o);
    });
    return out;
  }

  /** The names of the people in the file. */
  get people(): string[] {
    const out: string[] = [];
    this.gltf.scene.traverse((o) => {
      const found = /^Crowd_([a-z]+\d+)$/.exec(o.name);
      if (found) out.push(found[1]);
    });
    return out;
  }

  /** The finest shapes of everybody. */
  allParts(): SkinnedMesh[] {
    return this.people.flatMap((person) => this.parts(PERSON + person));
  }

  /** Everybody in a file shares a skeleton, so a person's height comes as a factor. */
  scaleOf(person: string): number {
    const { scale } = (this.gltf.scene.getObjectByName(PERSON + person)?.userData ?? {}) as { scale?: unknown };
    return typeof scale === 'number' && scale > 0.5 && scale < 1.5 ? scale : 1;
  }

  /** Things to hold, each named after the clip in which it shows: Item_Phone. */
  get itemNames(): string[] {
    const out: string[] = [];
    this.gltf.scene.traverse((o) => {
      if (/^Item_[A-Za-z]+$/.test(o.name)) out.push(o.name);
    });
    return out;
  }

  /** All movements as a picture for the graphics card. Its `bake` has to run before it is drawn. */
  poses(): PoseAtlas {
    if (!this.atlas) {
      let skinned: SkinnedMesh | undefined;
      this.gltf.scene.traverse((o) => {
        if (!skinned && isSkinned(o)) skinned = o;
      });
      if (!skinned) throw new Error('This file has no skeleton.');
      this.atlas = new PoseAtlas(this.gltf.scene, skinned.skeleton, this.gltf.animations);
    }
    return this.atlas;
  }

  /**
   * Everybody else in the file, the simple bodies for the distance, and things to hold. Neither the parts of a person nor the
   * node that holds them all count as a person.
   */
  private others(model: Object3D, person: string): Object3D[] {
    const wanted = PERSON + person;
    const out: Object3D[] = [];
    model.traverse((o) => {
      if (/^(Crowd|Far|Item)_/.test(o.name) && !(o.name.startsWith(PERSON) && /_\d+$/.test(o.name)) && !o.getObjectByName(wanted)) out.push(o);
    });
    return out;
  }

  dispose(): void {
    this.atlas?.dispose();
    disposeTree(this.gltf.scene);
  }
}

/** The parts of a person that belong to the head. */
const headOf = (person: Object3D | undefined): Object3D[] => {
  const out: Object3D[] = [];
  person?.traverse((o) => isMesh(o) && /^(skin|hair)/i.test(materialsOf(o)[0].name) && out.push(o));
  return out;
};
/**
 * The picture of a face is cut open above the brows. The two sides of the cut lie a few hundredths of a millimetre apart, and the sky shone through as a
 * bright hair in the middle of the forehead.
 */
function closeSeam({ geometry }: Mesh): void {
  const at = geometry.getAttribute('position');
  for (let i = 0; i < at.count; i++) if (Math.abs(at.getX(i)) < 0.0006) at.setX(i, 0);
}
const isSkinned = (o: Object3D): o is SkinnedMesh => (o as Partial<SkinnedMesh>).isSkinnedMesh === true;

const WAVE_FADE = 0.25;
/** Looks that carry a school bag, which one can hold by its strap. */
const BAGS = new Set(['f2', 'm2', 'm5']);

/** One animated student: blends Idle, Walk and Run from ground speed, with a wave on top when standing. */
export class Character {
  readonly root = new Group();
  private readonly mixer: AnimationMixer;
  private readonly actions: Record<ClipName, AnimationAction>;
  private readonly durations: { walk: number; run: number };
  private readonly ownMaterials: Material[] = [];
  private phase = Math.random();
  private speed = 0;
  private waveWeight = 0;
  private waving = false;
  private raining = false;
  private umbrella: Umbrella | null = null;
  private hair: { fine: SkinnedMesh; plain: Mesh[] } | null = null;
  private readonly mood: Mood = { seed: Math.random(), talk: 0, smile: 0 };
  private readonly manner: Manner;

  /** How the legs stand, with the weight on the left one at 0 and on the right one at the end. */
  private readonly legs: AnimationAction | null;
  private readonly legSeconds: number = 0;
  /** Large people take long steps. */
  private readonly size: number;
  private turning = 0;

  constructor(asset: CharacterAsset, model: Object3D, tint: number, person: string | null = null, tone: number[] | null = null) {
    this.size = model.scale.y;
    this.root.add(model);
    model.traverse((o) => {
      if (!isMesh(o)) return;
      o.castShadow = true;
      o.receiveShadow = true;
      // Skinned bounds follow the bind pose, so a waving arm could be culled at the screen edge.
      o.frustumCulled = false;
    });
    if (tint > 0) this.applyTint(model, tint, tone);
    this.liven(model);

    this.manner = new Manner(model, asset.clips.Walk, this.mood.seed);
    this.mixer = new AnimationMixer(model);
    const action = (name: ClipName): AnimationAction => this.mixer.clipAction(asset.clips[name]);
    this.actions = { Idle: action('Idle'), Walk: action('Walk'), Run: action('Run'), Wave: action('Wave') };
    this.durations = { walk: asset.clips.Walk.duration, run: asset.clips.Run.duration };
    const { Idle, Walk, Run, Wave } = this.actions;
    for (const a of [Idle, Walk, Run]) a.play().setEffectiveWeight(a === Idle ? 1 : 0);
    // The gaits are driven by phase rather than by the mixer's clock, to keep them in step.
    Walk.timeScale = Run.timeScale = 0;
    Idle.time = Math.random() * asset.clips.Idle.duration;
    Idle.timeScale = this.manner.habit.slow;
    const seed = this.mood.seed;
    const stance = asset.stance(person && /^f[2-6]$/.test(person) ? 'StandClose' : person && seed < 0.35 ? 'StandOpen' : 'StandClose');
    this.legs = stance && this.mixer.clipAction(stance).play().setEffectiveWeight(0);
    if (this.legs) this.legs.timeScale = 0;
    this.legSeconds = stance ? stance.duration / 2 : 0;
    const arm = !person ? null : BAGS.has(person) && seed < 0.62 ? 'Strap' : null;
    // This hand does not swing while the legs walk.
    const held = arm && asset.arm(arm);
    if (held) this.mixer.clipAction(held).play().setEffectiveWeight(12);
    Wave.setLoop(LoopOnce, 1);
    Wave.clampWhenFinished = true;
  }

  get isWaving(): boolean {
    return this.waving;
  }

  /** How far the student is through a stride, 0 to 1. The left heel lands at 0, the right one at 0.5. */
  get stride(): number {
    return this.phase;
  }

  wave(): void {
    if (this.waving) return;
    this.waving = true;
    this.actions.Wave.reset().play().setEffectiveWeight(this.waveWeight);
  }

  /** `turn`: how fast the body turns, in radians a second. Who turns on one spot steps around. */
  update(dt: number, groundSpeed: number, turn = 0): void {
    this.turning += (Math.min(1, Math.abs(turn) / 1.1) - this.turning) * damp(8, dt);
    this.speed += (groundSpeed - this.speed) * damp(14, dt);
    if (groundSpeed === 0 && this.speed < 0.01) this.speed = 0;
    const pivot = this.turning * clamp(1 - this.speed / 0.7, 0, 1);
    const gait = gaitFor(Math.max(this.speed / this.size, pivot * 0.42), this.durations);
    const { Idle, Walk, Run, Wave } = this.actions;

    if (this.waving) {
      const ending = Wave.time >= Wave.getClip().duration - WAVE_FADE;
      if (ending || this.speed > 0.3) this.waving = false;
    }
    this.waveWeight += ((this.waving ? 1 : 0) - this.waveWeight) * damp(10, dt);
    if (this.legs) {
      // On top of the others, so that it has the legs for itself while somebody stands.
      const still = gait.idle ** 2;
      this.legs.setEffectiveWeight(Math.min(60, still / (1.0001 - still)));
      this.legs.time = ((1 - this.manner.over) / 2) * this.legSeconds;
    }
    if (this.waveWeight < 0.002 && !this.waving) {
      this.waveWeight = 0;
      Wave.stop();
    }
    const rest = 1 - this.waveWeight;
    Idle.setEffectiveWeight(gait.idle * rest);
    Walk.setEffectiveWeight(gait.walk * rest);
    Run.setEffectiveWeight(gait.run * rest);
    Wave.setEffectiveWeight(this.waveWeight);

    this.mood.smile = this.waveWeight;
    // Who takes longer steps takes fewer of them.
    const step = lerp(1, this.manner.habit.step, gait.walk);
    this.phase = (this.phase + Math.max(gait.cadence / step, pivot * 0.85) * dt) % 1;
    Walk.time = this.phase * this.durations.walk;
    Run.time = this.phase * this.durations.run;
    this.manner.release();
    this.mixer.update(dt);
    this.manner.apply(dt, gait.walk * rest, gait.idle * rest, this.phase, this.waveWeight, this.legs !== null, pivot);
    this.umbrella?.update(dt, this.raining);
  }

  dispose(): void {
    this.mixer.stopAllAction();
    this.mixer.uncacheRoot(this.mixer.getRoot() as Object3D);
    this.root.removeFromParent();
    this.umbrella?.dispose();
    for (const m of this.ownMaterials) m.dispose();
    this.root.traverse((o) => (o as Partial<SkinnedMesh>).skeleton?.dispose());
  }

  /** Takes on hair in single strands. `light` fits it into the light of the place. */
  groom(hair: FineHair, light: (mesh: Mesh) => void): Mesh | null {
    if (this.hair) return null;
    this.hair = strandsFor(this.root, hair);
    if (!this.hair) return null;
    light(this.hair.fine);
    this.seenFrom(0);
    return this.hair.fine;
  }

  /** How far away the eye is, or Infinity for somebody who is not in the picture: strands are only for nearby. */
  seenFrom(range: number): void {
    if (this.lashes) this.lashes.visible = range < LASH_RANGE;
    if (this.lenses) this.lenses.visible = range < FINE_RANGE * 2;
    if (!this.hair) return;
    const near = range < FINE_RANGE;
    if (this.hair.fine.visible === near && this.hair.plain[0]?.visible !== near) return;
    this.hair.fine.visible = near;
    for (const mesh of this.hair.plain) mesh.visible = !near;
  }

  /** The bones that carry the head and the trunk. */
  get bones(): { head: Object3D; chest: Object3D } | null {
    this.trunk ??= { head: this.root.getObjectByName('head') ?? null, chest: this.root.getObjectByName('chest') ?? null };
    const { head, chest } = this.trunk;
    return head && chest ? { head, chest } : null;
  }

  /** Whose head this is, and what it is painted with. */
  get face(): { look: string; material: MeshStandardMaterial } | null {
    const material = this.ownMaterials.find((m) => /^SKIN_[fm]\d+$/.test(m.name));
    return material ? { look: material.name.slice('SKIN_'.length), material: material as MeshStandardMaterial } : null;
  }

  eachMesh(run: (mesh: Mesh) => void): void {
    this.root.traverse((o) => {
      if (isMesh(o)) run(o);
    });
  }

  /** Out in the rain or not. Whoever is puts up an umbrella. `light` fits new things into the light of the place. */
  shelter(raining: boolean, light: (mesh: Mesh) => void): void {
    this.raining = raining;
    if (!raining || this.umbrella) return;
    this.umbrella = new Umbrella(this.root, this.mood.seed);
    this.umbrella.root.traverse((o) => {
      if (isMesh(o)) light(o);
    });
  }

  /** Looks at something: how far to the left and down it is, against where the body points. `share`: 0 for nothing. */
  regard(left: number, down: number, share: number): void {
    Object.assign(this.manner.regard, { left, down, share });
  }

  /** Whether this person is in a conversation. */
  talk(share: number): void {
    this.mood.talk = share;
  }

  private lashes: Mesh | null = null;
  private lenses: Mesh | null = null;
  private trunk: { head: Object3D | null; chest: Object3D | null } | null = null;

  /** A face of their own rhythm needs materials of its own. They share pictures and shaders with the others. */
  private liven(model: Object3D): void {
    model.traverse((o) => {
      if (!isMesh(o) || Array.isArray(o.material) || !hasFace(o.geometry)) return;
      if (!this.ownMaterials.includes(o.material)) {
        const own = o.material.clone();
        dress(own);
        this.ownMaterials.push(own);
        o.material = own;
      }
      dressFace(o.material, this.mood, lidOf(o.geometry));
    });
    this.lenses = fitLenses(model);
    this.lashes = growLashes(model, this.mood);
    if (this.lashes) this.ownMaterials.push(this.lashes.material as Material);
  }

  /** Small colour shifts, so students who share a model do not look like copies. Skin is left alone. */
  private applyTint(model: Object3D, tint: number, tone: number[] | null): void {
    const cache = new Map<Material, Material>();
    const hsl = { h: 0, s: 0, l: 0 };
    const shift = tint - 0.5;
    model.traverse((o) => {
      if (!isMesh(o)) return;
      const tinted = materialsOf(o).map((source) => {
        if (/skin|face|eye|teeth|lip|mouth|lace/i.test(source.name) || !isStandard(source)) return source;
        let copy = cache.get(source);
        if (!copy) {
          const own = source.clone();
          if (tone && isWorn(own)) own.userData.tone = tone;
          dress(own);
          own.color.getHSL(hsl);
          own.color.setHSL((hsl.h + shift * 0.05 + 1) % 1, hsl.s, clamp(hsl.l * (1 + shift * 0.3), 0, 1));
          copy = own;
          cache.set(source, copy);
          this.ownMaterials.push(copy);
        }
        return copy;
      });
      o.material = tinted.length === 1 ? tinted[0] : tinted;
    });
  }
}

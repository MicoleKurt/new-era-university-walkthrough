import {
  type AnimationAction,
  AnimationClip,
  AnimationMixer,
  CustomBlending,
  Group,
  LoopOnce,
  type Material,
  type Mesh,
  type Object3D,
  OneFactor,
  type SkinnedMesh,
  ZeroFactor,
} from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';
import { AssetError } from '../core/campus-data';
import { clamp, damp } from '../core/math';
import { collectMaterials, disposeTree, isMesh, isStandard, materialsOf } from '../world/scene-utils';
import { dressFace, hasFace, type Mood } from './face';
import { gaitFor } from './locomotion';
import { PoseAtlas } from './pose-atlas';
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
  if ( diffuseColor.a < 0.1 ) discard;
#else
  #include <alphatest_fragment>
#endif`;

/** Hair is made of cards with strands on them. Soft edges and a duller shine keep them from looking like paper. */
export function dressHair(material: Material): void {
  material.alphaToCoverage = true;
  material.blending = CustomBlending;
  material.blendSrc = OneFactor;
  material.blendDst = ZeroFactor;
  material.blendSrcAlpha = ZeroFactor;
  material.blendDstAlpha = OneFactor;
  material.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <alphatest_fragment>', HAIR_EDGE)
      .replace(
        '#include <aomap_fragment>',
        '#include <aomap_fragment>\nreflectedLight.directSpecular *= 0.22;\nreflectedLight.indirectSpecular *= 0.35;',
      );
  };
  material.customProgramCacheKey = () => 'hair';
}

type ClipName = 'Idle' | 'Walk' | 'Run' | 'Wave';
/** How the crowd file names its people. */
const PERSON = 'Crowd_';

/** A loaded student model that can be cloned any number of times. Clones share geometry and textures. */
export class CharacterAsset {
  readonly clips: Record<ClipName, AnimationClip>;
  private atlas: PoseAtlas | null = null;

  constructor(
    private readonly gltf: GLTF,
    file: string,
  ) {
    const find = (name: ClipName): AnimationClip => {
      const clip = AnimationClip.findByName(gltf.animations, name);
      if (!clip) throw new AssetError(file, `${file} has no "${name}" animation.`);
      return clip;
    };
    this.clips = { Idle: find('Idle'), Walk: find('Walk'), Run: find('Run'), Wave: find('Wave') };
    for (const m of collectMaterials(gltf.scene)) if (isHair(m)) dressHair(m);
  }

  /** `person`: in a file with several people, the one to keep. */
  create(tint = 0, person: string | null = null): Character {
    const model = cloneSkinned(this.gltf.scene);
    if (person) {
      this.others(model, person).forEach((o) => o.removeFromParent());
      model.scale.multiplyScalar(this.scaleOf(person));
    }
    return new Character(this, model, tint);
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

  /** All movements as a picture for the graphics card, made when they are first needed. */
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

const isSkinned = (o: Object3D): o is SkinnedMesh => (o as Partial<SkinnedMesh>).isSkinnedMesh === true;

const WAVE_FADE = 0.25;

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
  private readonly mood: Mood = { seed: Math.random(), talk: 0, smile: 0 };

  constructor(asset: CharacterAsset, model: Object3D, tint: number) {
    this.root.add(model);
    model.traverse((o) => {
      if (!isMesh(o)) return;
      o.castShadow = true;
      o.receiveShadow = true;
      // Skinned bounds follow the bind pose, so a waving arm could be culled at the screen edge.
      o.frustumCulled = false;
    });
    if (tint > 0) this.applyTint(model, tint);
    this.liven(model);

    this.mixer = new AnimationMixer(model);
    const action = (name: ClipName): AnimationAction => this.mixer.clipAction(asset.clips[name]);
    this.actions = { Idle: action('Idle'), Walk: action('Walk'), Run: action('Run'), Wave: action('Wave') };
    this.durations = { walk: asset.clips.Walk.duration, run: asset.clips.Run.duration };
    const { Idle, Walk, Run, Wave } = this.actions;
    for (const a of [Idle, Walk, Run]) a.play().setEffectiveWeight(a === Idle ? 1 : 0);
    // The gaits are driven by phase rather than by the mixer's clock, to keep them in step.
    Walk.timeScale = Run.timeScale = 0;
    Idle.time = Math.random() * asset.clips.Idle.duration;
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

  update(dt: number, groundSpeed: number): void {
    this.speed += (groundSpeed - this.speed) * damp(14, dt);
    if (groundSpeed === 0 && this.speed < 0.01) this.speed = 0;
    const gait = gaitFor(this.speed, this.durations);
    const { Idle, Walk, Run, Wave } = this.actions;

    if (this.waving) {
      const ending = Wave.time >= Wave.getClip().duration - WAVE_FADE;
      if (ending || this.speed > 0.3) this.waving = false;
    }
    this.waveWeight += ((this.waving ? 1 : 0) - this.waveWeight) * damp(10, dt);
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
    this.phase = (this.phase + gait.cadence * dt) % 1;
    Walk.time = this.phase * this.durations.walk;
    Run.time = this.phase * this.durations.run;
    this.mixer.update(dt);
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

  /** Whether this person is in a conversation. */
  talk(share: number): void {
    this.mood.talk = share;
  }

  /** A face of their own rhythm needs materials of its own. They share pictures and shaders with the others. */
  private liven(model: Object3D): void {
    model.traverse((o) => {
      if (!isMesh(o) || Array.isArray(o.material) || !hasFace(o.geometry)) return;
      if (!this.ownMaterials.includes(o.material)) {
        const own = o.material.clone();
        if (HAIR.test(own.name)) dressHair(own);
        this.ownMaterials.push(own);
        o.material = own;
      }
      dressFace(o.material, this.mood);
    });
  }

  /** Small colour shifts, so students who share a model do not look like copies. Skin is left alone. */
  private applyTint(model: Object3D, tint: number): void {
    const cache = new Map<Material, Material>();
    const hsl = { h: 0, s: 0, l: 0 };
    const shift = tint - 0.5;
    model.traverse((o) => {
      if (!isMesh(o)) return;
      const tinted = materialsOf(o).map((source) => {
        if (/skin|face|eye|teeth|lip|mouth/i.test(source.name) || !isStandard(source)) return source;
        let copy = cache.get(source);
        if (!copy) {
          const own = source.clone();
          if (HAIR.test(own.name)) dressHair(own); // A clone does not take shader changes along.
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

import {
  type AnimationAction,
  AnimationClip,
  AnimationMixer,
  Group,
  LoopOnce,
  type Material,
  type Object3D,
  type SkinnedMesh,
} from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';
import { AssetError } from '../core/campus-data';
import { clamp, damp } from '../core/math';
import { disposeTree, isMesh, isStandard, materialsOf } from '../world/scene-utils';
import { gaitFor } from './locomotion';

type ClipName = 'Idle' | 'Walk' | 'Run' | 'Wave';

/** A loaded student model that can be cloned any number of times. Clones share geometry and textures. */
export class CharacterAsset {
  readonly clips: Record<ClipName, AnimationClip>;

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
  }

  create(tint = 0): Character {
    return new Character(this, cloneSkinned(this.gltf.scene), tint);
  }

  dispose(): void {
    disposeTree(this.gltf.scene);
  }
}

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

    this.phase = (this.phase + gait.cadence * dt) % 1;
    Walk.time = this.phase * this.durations.walk;
    Run.time = this.phase * this.durations.run;
    this.mixer.update(dt);
  }

  dispose(): void {
    this.mixer.stopAllAction();
    this.mixer.uncacheRoot(this.mixer.getRoot() as Object3D);
    this.root.removeFromParent();
    for (const m of this.ownMaterials) m.dispose();
    this.root.traverse((o) => (o as Partial<SkinnedMesh>).skeleton?.dispose());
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

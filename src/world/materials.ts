import { Color, DoubleSide, FrontSide, type Material, type Mesh, type MeshDepthMaterial, type MeshPhysicalMaterial, type MeshStandardMaterial, type Object3D, type Texture } from 'three';
import { isMesh, isStandard, materialsOf } from './scene-utils';
import { kindle } from './grill';
import { createFoliageDepthMaterial, dressBark, dressFoliage, isFoliage } from './foliage';
import { dressHanging } from './hanging';
import { dressStem, isStem } from './wind';
import type { QualityLevel } from '../types';
import { lightUniforms } from './baked-light';
import { polish, SurfaceDetail } from './surface-detail';
import { drawMarks, type Mark } from './wall-wear';

const LAMP_GAIN = 2.4;
const LOBBY_GAIN = 3;
const WARM = new Color('#ffcf94');

/** Materials that follow the time of day, prepared once for all loaded models. */
export class MaterialLibrary {
  private readonly lamps = new Map<MeshStandardMaterial, number>();
  private readonly glass = new Map<MeshStandardMaterial, number>();
  private readonly seen = new Set<Material>();
  private readonly shared = new Map<string, Material>();
  /** One for each picture of leaves: three.js would go on with the last picture if two plants in a row shared one. They share the shader. */
  private readonly foliageDepth = new Map<Texture | null, MeshDepthMaterial>();
  private readonly detail = new SurfaceDetail();

  /** Takes the materials that several models share. They are named S_ and then the name used in the models. */
  share(source: Object3D): void {
    source.traverse((o) => {
      if (!isMesh(o)) return;
      for (const m of materialsOf(o)) {
        m.name = m.name.replace(/^S_/, '');
        if (isStandard(m)) m.vertexColors = true; // Every wall brings its own paint.
        this.shared.set(m.name, m);
      }
    });
  }

  /** Lets models that come later use the materials of this one, where they have the same names. */
  lend(source: Object3D): void {
    source.traverse((o) => {
      if (isMesh(o)) for (const m of materialsOf(o)) if (!this.shared.has(m.name)) this.shared.set(m.name, m);
    });
  }

  /** Puts shared materials on a model whose own ones carry only a name. */
  dress(root: Object3D): void {
    root.traverse((o) => {
      if (!isMesh(o) || Array.isArray(o.material)) return;
      o.material = this.shared.get(o.material.name) ?? o.material;
    });
  }

  /** Gives shapes from a second file the materials that `owner` shows already. Theirs carry only a name. */
  borrow(root: Object3D, owner: Object3D): void {
    const kind = (m: Material): string => [m.name, m.vertexColors, (m as Partial<MeshStandardMaterial>).flatShading].join('|');
    const known = new Map<string, Material>();
    owner.traverse((o) => {
      if (isMesh(o)) for (const m of materialsOf(o)) known.set(kind(m), m);
    });
    root.traverse((o) => {
      if (isMesh(o) && !Array.isArray(o.material)) o.material = known.get(kind(o.material)) ?? o.material;
    });
  }

  /** `indoor` models keep their lamps lit by day. */
  prepare(root: Object3D, anisotropy: number, indoor = false): void {
    root.traverse((o) => {
      if (!isMesh(o)) return;
      const materials = materialsOf(o);
      for (const m of materials) this.prepareMaterial(m, anisotropy, indoor);
      o.castShadow = !materials.every((m) => m.transparent);
      o.receiveShadow = true;
      this.useFoliageShadow(o, materials);
    });
  }

  useFoliageShadow(mesh: Mesh, materials = materialsOf(mesh)): void {
    const leaves = materials.find(isFoliage);
    if (!leaves) return;
    const picture = (leaves as MeshStandardMaterial).map;
    const depth = this.foliageDepth.get(picture) ?? createFoliageDepthMaterial();
    this.foliageDepth.set(picture, depth);
    mesh.customDepthMaterial = depth;
  }

  /** How much detail surfaces show. */
  setQuality(quality: QualityLevel): void {
    this.detail.setQuality(quality);
    lightUniforms.uBakeFine.value = quality === 'low' ? 0 : 1;
  }

  /** Lays soft marks where the shapes of stains were, see wall-wear.ts. */
  marks(places: Mark[]): Mesh | null {
    return this.detail.off ? null : drawMarks(places, this.detail.noise);
  }

  setOutside(outside: boolean): void {
    this.detail.setOutside(outside);
  }

  /** 0 dry, 1 after rain. */
  setWet(share: number, rain = 0, seconds = 0): void {
    this.detail.setWet(share, rain, seconds);
  }

  /** `level`: 0 by day, 1 at night. */
  setNight(level: number): void {
    for (const [m, base] of this.lamps) m.emissiveIntensity = base * level;
    // Each window has its own lamps, see surface-detail.ts. A trace of light keeps the rest from turning black.
    for (const [m, base] of this.glass) m.emissiveIntensity = base + level * 0.0035;
  }

  dispose(): void {
    this.foliageDepth.forEach((m) => m.dispose());
    this.detail.dispose();
  }

  private prepareMaterial(m: Material, anisotropy: number, indoor: boolean): void {
    if (this.seen.has(m)) return;
    this.seen.add(m);
    if (isFoliage(m)) dressFoliage(m);
    dressBark(m);
    if (isStem(m)) dressStem(m);
    if (!isStandard(m)) return;
    this.detail.apply(m);
    dressHanging(m);
    polish(m);
    if (m.name === 'GOODS_parts') kindle(m);
    if (m.name === 'fabric') m.side = DoubleSide; // Parasols and awnings are one sheet, and people stand under them.
    if (m.name.startsWith('paint')) {
      // Lines on the road lie 3 mm above it, which is less than the depth buffer tells apart from far away.
      m.polygonOffset = true;
      m.polygonOffsetFactor = -1;
      m.polygonOffsetUnits = -4;
    }
    if (/^psb_lobby/.test(m.name)) {
      // A picture of the dim hall behind the doors of the Professional Schools. When it is dark outside, its lamps make it bright.
      m.emissive.copy(WARM).lerp(new Color(1, 1, 1), 0.5);
      m.emissiveMap = m.map;
      this.lamps.set(m, LOBBY_GAIN);
    }
    for (const map of [m.map, m.normalMap, m.roughnessMap]) if (map) map.anisotropy = anisotropy;

    if (m.name.startsWith('LAMP_')) {
      if (m.emissive.getHex() === 0) m.emissive.copy(WARM);
      const base = Math.max(1, m.emissiveIntensity) * LAMP_GAIN;
      if (indoor || /^LAMP_((utc|library|management|recreation|entrance)_|tube_light)/.test(m.name)) m.emissiveIntensity = base; // Rooms that visitors can enter keep their lights on by day.
      else this.lamps.set(m, base);
    } else if (m.name.startsWith('GLASS_')) {
      const physical = m as MeshPhysicalMaterial;
      if (physical.isMeshPhysicalMaterial && physical.transmission > 0) {
        // Real transmission renders the scene twice. Plain blending reads the same at this scale.
        physical.transmission = 0;
        physical.transparent = true;
        physical.opacity = Math.min(physical.opacity, 0.35);
      }
      if (m.transparent) {
        m.depthWrite = false;
        m.side = FrontSide;
      } else if (!indoor) {
        // Opaque panes would be black at night, so rooms behind them glow a little.
        if (m.emissive.getHex() === 0) {
          m.emissive.copy(WARM);
          m.emissiveIntensity = 0;
        }
        this.glass.set(m, m.emissiveIntensity);
      }
    }
  }
}

import { Color, FrontSide, type Material, type Mesh, type MeshDepthMaterial, type MeshPhysicalMaterial, type MeshStandardMaterial, type Object3D } from 'three';
import { isMesh, isStandard, materialsOf } from './scene-utils';
import { addWind, createWindDepthMaterial, isFoliage } from './wind';

const LAMP_GAIN = 2.4;
const WARM = new Color('#ffcf94');

/** Materials that follow the time of day, prepared once for all loaded models. */
export class MaterialLibrary {
  private readonly lamps = new Map<MeshStandardMaterial, number>();
  private readonly glass = new Map<MeshStandardMaterial, number>();
  private readonly seen = new Set<Material>();
  private readonly windDepth: MeshDepthMaterial = createWindDepthMaterial();

  /** `indoor` models keep their lamps lit by day. */
  prepare(root: Object3D, anisotropy: number, indoor = false): void {
    root.traverse((o) => {
      if (!isMesh(o)) return;
      const materials = materialsOf(o);
      for (const m of materials) this.prepareMaterial(m, anisotropy, indoor);
      const glazing = materials.every((m) => m.name.startsWith('GLASS_'));
      o.castShadow = !glazing;
      o.receiveShadow = true;
      this.useWindShadow(o, materials);
    });
  }

  useWindShadow(mesh: Mesh, materials = materialsOf(mesh)): void {
    if (materials.some(isFoliage)) mesh.customDepthMaterial = this.windDepth;
  }

  /** `level`: 0 by day, 1 at night. */
  setNight(level: number): void {
    for (const [m, base] of this.lamps) m.emissiveIntensity = base * level;
    for (const [m, base] of this.glass) m.emissiveIntensity = base + level * 0.09;
  }

  dispose(): void {
    this.windDepth.dispose();
  }

  private prepareMaterial(m: Material, anisotropy: number, indoor: boolean): void {
    if (this.seen.has(m)) return;
    this.seen.add(m);
    if (isFoliage(m)) addWind(m);
    if (!isStandard(m)) return;
    for (const map of [m.map, m.normalMap, m.roughnessMap]) if (map) map.anisotropy = anisotropy;

    if (m.name.startsWith('LAMP_')) {
      if (m.emissive.getHex() === 0) m.emissive.copy(WARM);
      const base = Math.max(1, m.emissiveIntensity) * LAMP_GAIN;
      if (indoor) m.emissiveIntensity = base;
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

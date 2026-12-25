import type { Material, Mesh, MeshStandardMaterial, Object3D, Texture } from 'three';

export const isMesh = (o: Object3D): o is Mesh => (o as Partial<Mesh>).isMesh === true;
export const isStandard = (m: Material): m is MeshStandardMaterial =>
  (m as Partial<MeshStandardMaterial>).isMeshStandardMaterial === true;

/**
 * True when the object or a parent has a matching name. GLTFLoader splits a mesh with several
 * materials into a named group of parts, so the part's own name is not enough.
 */
export function matchesName(object: Object3D, pattern: RegExp): boolean {
  for (let o: Object3D | null = object; o; o = o.parent) if (pattern.test(o.name)) return true;
  return false;
}

/**
 * Meshes are named group_material, or group@tile@tile_material where a group is cut into map tiles. A packed file keeps that
 * name on a node above the mesh.
 */
export function inGroup(object: Object3D, group: string): boolean {
  for (let o: Object3D | null = object; o; o = o.parent) if (o.name.startsWith(`${group}_`) || o.name.startsWith(`${group}@`)) return true;
  return false;
}

export const materialsOf = (mesh: Mesh): Material[] => (Array.isArray(mesh.material) ? mesh.material : [mesh.material]);

export function collectMaterials(root: Object3D): Set<Material> {
  const found = new Set<Material>();
  root.traverse((o) => {
    if (isMesh(o)) for (const m of materialsOf(o)) found.add(m);
  });
  return found;
}

function disposeMaterial(material: Material): void {
  for (const value of Object.values(material)) {
    if ((value as Partial<Texture> | null)?.isTexture === true) (value as Texture).dispose();
  }
  material.dispose();
}

/** Frees geometries, materials and textures below `root`. */
export function disposeTree(root: Object3D): void {
  root.traverse((o) => {
    if (!isMesh(o)) return;
    o.geometry.dispose();
    materialsOf(o).forEach(disposeMaterial);
  });
}

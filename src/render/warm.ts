import { BackSide, type BufferGeometry, DoubleSide, FrontSide, type Material, Mesh, MeshBasicMaterial, MeshDepthMaterial, type MeshStandardMaterial, type Object3D, type PerspectiveCamera, Scene, Texture, type WebGLRenderer, WebGLRenderTarget } from 'three';
import { slices } from '../core/slices';
import { isMesh, materialsOf } from '../world/scene-utils';
import { SHADOW_ONLY, WAITING_SHADOW } from '../world/shadow-reach';

/*
 * What has just been loaded meets the graphics card for the first time when it is drawn: shaders are built, pictures and shapes go over.
 * For a whole building at once the picture would stand still. Here all of that happens beforehand, a little beside each picture.
 */

interface Program {
  isReady: () => boolean;
  getUniforms: () => unknown;
  getAttributes: () => unknown;
}
interface Properties {
  get: (thing: unknown) => { currentProgram?: Program; __version?: number };
}

/** What three.js draws into a shadow map with when a thing brings nothing of its own. */
const plainDepth = new MeshDepthMaterial();
const SHADOW_SIDE = { [FrontSide]: BackSide, [BackSide]: FrontSide, [DoubleSide]: DoubleSide } as const;

/** Is drawn without being seen: three.js hands over the shape before it asks whether the material shows. */
const nothing = new MeshBasicMaterial({ visible: false });

export class Warmer {
  private readonly carrier = new Mesh<BufferGeometry, Material>(undefined, nothing);
  private readonly stage = new Scene();
  private readonly target = new WebGLRenderTarget(1, 1, { depthBuffer: false });

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly camera: PerspectiveCamera,
    /** The scene whose lights the things will stand in. */
    private readonly scene: Scene,
  ) {
    this.carrier.frustumCulled = false;
    this.stage.add(this.carrier);
    this.stage.matrixWorldAutoUpdate = false;
  }

  /** `more`: pictures that the materials below `root` do not name themselves. */
  async warm(root: Object3D, more: readonly Texture[] = []): Promise<void> {
    const properties = this.renderer.properties as Properties;
    const meshes: Mesh[] = [];
    root.traverse((o) => {
      if (isMesh(o)) meshes.push(o);
    });
    const programs = new Set<Program>();
    const done = new Set<string>();
    for (const mesh of meshes) {
      const kind = kindOf(mesh);
      // Students change between the layers all the time.
      const unseen = (mesh.layers.isEnabled(SHADOW_ONLY) || mesh.layers.isEnabled(WAITING_SHADOW)) && !(mesh as { isSkinnedMesh?: boolean }).isSkinnedMesh;
      for (const material of [unseen ? null : mesh.material, depthOf(mesh)]) {
        if (!material) continue;
        const key = `${kind}|${(Array.isArray(material) ? material : [material]).map((m) => m.uuid).join()}${material === mesh.material ? '' : shadeOf(material as MeshDepthMaterial)}`;
        if (done.has(key)) continue;
        done.add(key);
        await slices.rest();
        this.build(mesh, material);
        for (const m of Array.isArray(material) ? material : [material]) {
          const { currentProgram } = properties.get(m);
          if (currentProgram) programs.add(currentProgram);
        }
      }
    }
    // The graphics card builds them beside everything else, where the browser lets it.
    for (const program of programs) {
      while (!program.isReady() && !this.renderer.getContext().isContextLost()) await new Promise((resolve) => window.setTimeout(resolve, 20));
      await slices.rest();
      program.getUniforms();
      program.getAttributes();
    }
    const pictures = new Set(more);
    for (const mesh of meshes) {
      for (const m of materialsOf(mesh)) for (const value of Object.values(m)) if (value instanceof Texture) pictures.add(value);
    }
    for (const t of pictures) {
      if (t.version === 0 || properties.get(t).__version === t.version || (t as { isRenderTargetTexture?: boolean }).isRenderTargetTexture) continue;
      await slices.next();
      this.renderer.initTexture(t);
    }
    for (const geometry of new Set(meshes.map((m) => m.geometry))) {
      await slices.rest();
      this.handOver(geometry);
    }
  }

  dispose(): void {
    this.target.dispose();
  }

  private build(mesh: Mesh, material: Material | Material[]): void {
    const own = mesh.material;
    const { children } = mesh;
    const { fog } = this.scene;
    if (material !== own) this.scene.fog = null; // There is none in a shadow map.
    mesh.material = material;
    mesh.children = []; // They have a turn of their own.
    try {
      this.renderer.compile(mesh, this.camera, this.scene);
    } finally {
      mesh.material = own;
      mesh.children = children;
      this.scene.fog = fog;
    }
  }

  private handOver(geometry: BufferGeometry): void {
    const before = this.renderer.getRenderTarget();
    const { autoUpdate, needsUpdate } = this.renderer.shadowMap;
    const { sortObjects } = this.renderer;
    this.renderer.sortObjects = false; // To sort it, three.js would measure the whole shape first.
    this.renderer.shadowMap.autoUpdate = this.renderer.shadowMap.needsUpdate = false;
    this.carrier.geometry = geometry;
    this.renderer.setRenderTarget(this.target);
    this.renderer.render(this.stage, this.camera);
    this.renderer.setRenderTarget(before);
    this.renderer.sortObjects = sortObjects;
    Object.assign(this.renderer.shadowMap, { autoUpdate, needsUpdate });
  }
}

/** The material that casts the shadow of a thing, set as WebGLShadowMap sets it, or null. */
function depthOf(mesh: Mesh): Material | null {
  if (!mesh.castShadow || Array.isArray(mesh.material)) return null;
  const { side, shadowSide, map, alphaMap, alphaTest, alphaToCoverage } = mesh.material as MeshStandardMaterial;
  const depth = (mesh.customDepthMaterial ?? plainDepth) as MeshDepthMaterial;
  return Object.assign(depth, { side: shadowSide ?? SHADOW_SIDE[side], map, alphaMap, alphaTest: alphaToCoverage ? 0.5 : alphaTest });
}

/** What of the settings in depthOf() changes the shader. */
const shadeOf = ({ side, map, alphaMap, alphaTest }: MeshDepthMaterial): string => [side, map !== null, alphaMap !== null, alphaTest > 0].join();

/** Shapes and kinds of things that need a shader of their own. */
function kindOf(mesh: Mesh): string {
  const { isBatchedMesh, isInstancedMesh, isSkinnedMesh, instanceColor } = mesh as Mesh & { isBatchedMesh?: boolean; isInstancedMesh?: boolean; isSkinnedMesh?: boolean; instanceColor?: unknown };
  return [isBatchedMesh, isInstancedMesh, isSkinnedMesh, Boolean(instanceColor), mesh.receiveShadow, ...Object.keys(mesh.geometry.attributes).sort()].join();
}

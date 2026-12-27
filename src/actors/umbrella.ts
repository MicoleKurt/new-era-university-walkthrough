import { BufferAttribute, BufferGeometry, Color, CylinderGeometry, DoubleSide, Group, Mesh, MeshStandardMaterial, type Object3D, Quaternion, TorusGeometry, Vector3 } from 'three';

/** Colours that are sold on every corner. Most people carry a dark one. */
const CLOTH = ['#1c2230', '#20242a', '#25304f', '#5b1f27', '#1f4034', '#7d2f52', '#c9b23c', '#2d6f8c', '#20242a', '#3a2b4d'];
const RIBS = 8;
const RADIUS = 0.5;
const RISE = 0.2;

let cloth: BufferGeometry | null = null;

/** Eight panels that sag a little between the ribs, seen from both sides. */
function canopy(): BufferGeometry {
  if (cloth) return cloth;
  const rings = 6;
  const around = RIBS * 4;
  const position: number[] = [];
  const index: number[] = [];
  for (let r = 0; r <= rings; r++) {
    const t = r / rings;
    for (let i = 0; i <= around; i++) {
      const angle = (i / around) * Math.PI * 2;
      const between = Math.abs(Math.sin((angle * RIBS) / 2));
      const wide = RADIUS * t * (1 - 0.075 * between * t);
      position.push(Math.cos(angle) * wide, RISE * (1 - t ** 2.1) - 0.016 * between * t * t, Math.sin(angle) * wide);
      if (r < rings && i < around) {
        const a = r * (around + 1) + i;
        index.push(a, a + 1, a + around + 1, a + 1, a + around + 2, a + around + 1);
      }
    }
  }
  cloth = new BufferGeometry().setIndex(index);
  cloth.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  cloth.computeVertexNormals();
  return cloth;
}

const shaft = new CylinderGeometry(0.0055, 0.0055, 0.76, 8).translate(0, -0.30, 0);
const grip = new TorusGeometry(0.032, 0.0095, 8, 14, Math.PI).rotateZ(Math.PI).translate(0.032, -0.67, 0);
const steel = new MeshStandardMaterial({ name: 'umbrella_steel', color: '#8d9298', roughness: 0.35, metalness: 0.8 });
const rubber = new MeshStandardMaterial({ name: 'umbrella_grip', color: '#15161a', roughness: 0.6 });

/** Where the right hand holds it, seen from the feet: to the right of the chest and a little ahead. */
const HAND = new Vector3(-0.15, 1.2, 0.27);
/** From the hand up to the middle of the canopy. */
const ABOVE = 0.68;

export class Umbrella {
  readonly root = new Group();
  /** 0 away, 1 held up. */
  share = 0;
  private readonly material: MeshStandardMaterial;
  private readonly bones: { upper: Object3D; fore: Object3D; hand: Object3D } | null;

  constructor(private readonly person: Object3D, seed: number) {
    const color = new Color(CLOTH[Math.floor(seed * 997) % CLOTH.length]);
    this.material = new MeshStandardMaterial({ name: 'umbrella_cloth', color, roughness: 0.42, side: DoubleSide });
    const parts = [new Mesh(canopy(), this.material), new Mesh(shaft, steel), new Mesh(grip, rubber)];
    for (const mesh of parts) {
      mesh.castShadow = mesh.receiveShadow = true;
      this.root.add(mesh);
    }
    this.root.visible = false;
    this.root.position.set(HAND.x, HAND.y + ABOVE, HAND.z);
    this.root.rotation.set(-0.06, 0, 0.07);
    person.add(this.root);
    const bone = (name: string): Object3D | undefined => person.getObjectByName(name);
    const [upper, fore, hand] = [bone('upperArm_R'), bone('foreArm_R'), bone('hand_R')];
    this.bones = upper && fore && hand ? { upper, fore, hand } : null;
  }

  /** After the clips have moved the skeleton: brings the right hand to the shaft. */
  update(dt: number, wanted: boolean): void {
    this.share += Math.max(-dt * 2.2, Math.min(dt * 2.2, (wanted ? 1 : 0) - this.share));
    this.root.visible = this.share > 0.35;
    if (!this.root.visible) return;
    this.root.scale.set(this.share, 1, this.share);
    if (!this.bones) return;
    this.person.updateWorldMatrix(true, true);
    const { upper, fore, hand } = this.bones;
    const [s, e, h] = [upper, fore, hand].map((b) => new Vector3().setFromMatrixPosition(b.matrixWorld));
    const goal = this.person.localToWorld(HAND.clone());
    const [a, b] = [s.distanceTo(e), e.distanceTo(h)];
    const way = goal.clone().sub(s);
    const reach = Math.min(way.length(), (a + b) * 0.995);
    way.normalize();
    // The elbow hangs down and out.
    const down = new Vector3(-0.35, -1, -0.15).transformDirection(this.person.matrixWorld);
    const bend = down.addScaledVector(way, -down.dot(way)).normalize();
    const along = (a * a - b * b + reach * reach) / (2 * reach);
    const elbow = s.clone().addScaledVector(way, along).addScaledVector(bend, Math.sqrt(Math.max(0, a * a - along * along)));
    const full = Math.min(1, this.share * 1.4);
    aim(upper, e.sub(s), elbow.clone().sub(s), full);
    upper.updateWorldMatrix(false, true);
    const e2 = new Vector3().setFromMatrixPosition(fore.matrixWorld);
    aim(fore, new Vector3().setFromMatrixPosition(hand.matrixWorld).sub(e2), s.clone().addScaledVector(way, reach).sub(e2), full);
  }

  dispose(): void {
    this.material.dispose();
    this.root.removeFromParent();
  }
}

/** Turns a bone so that what pointed along `from` points along `to`, both in the world. */
function aim(bone: Object3D, from: Vector3, to: Vector3, share: number): void {
  const turn = new Quaternion().slerp(new Quaternion().setFromUnitVectors(from.normalize(), to.normalize()), share);
  const parent = bone.parent!.getWorldQuaternion(new Quaternion());
  bone.quaternion.premultiply(parent.clone().invert().multiply(turn).multiply(parent));
}

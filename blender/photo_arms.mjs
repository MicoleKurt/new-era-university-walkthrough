// node blender/photo_arms.mjs FILE.glb... : lets the bare arms of the people follow their arm alone. Some points near the sleeve also hung on the chest, so skin stuck out below a
// raised arm. Changes only the bones of those points; a second run changes nothing. Needs @gltf-transform/core, /extensions and meshoptimizer.
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
for (const file of process.argv.slice(2)) {
  const doc = await io.read(file);
  let moved = 0;
  for (const node of doc.getRoot().listNodes()) {
    if (!node.getSkin() || !node.getMesh()) continue;
    const names = node.getSkin().listJoints().map((j) => j.getName());
    for (const p of node.getMesh().listPrimitives()) {
      const [uv, at, joints, weights] = ['TEXCOORD_0', 'POSITION', 'JOINTS_0', 'WEIGHTS_0'].map((s) => p.getAttribute(s));
      if (!/^BODY/.test(p.getMaterial().getName()) || !uv) continue;
      for (let i = 0; i < uv.getCount(); i++) {
        const [u, v] = uv.getElement(i, []);
        if (u < 0.18 || u > 0.22 || v > 0.1) continue;
        const own = names.indexOf(`upperArm_${at.getElement(i, [])[0] > 0 ? 'L' : 'R'}`);
        const [j, w] = [joints.getElement(i, []), weights.getElement(i, [])];
        const wrong = j.map((b, k) => w[k] > 0 && /^(root|hips|spine|chest|shoulder)/.test(names[b]));
        if (!wrong.includes(true)) continue;
        const to = j.findIndex((b, k) => b === own && w[k] > 0);
        const keep = to >= 0 ? to : wrong.indexOf(true);
        const sum = w.reduce((s, x, k) => (wrong[k] ? s + x : s), to >= 0 ? w[to] : 0);
        wrong.forEach((is, k) => is && ([w[k], j[k]] = [0, 0]));
        [j[keep], w[keep]] = [own, sum];
        joints.setElement(i, j);
        weights.setElement(i, w);
        moved++;
      }
    }
  }
  if (moved === 0) {
    console.log(file, 'is fine');
    continue;
  }
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  const before = fs.statSync(file).size;
  await io.write(file, doc);
  console.log(file, moved, 'points,', before, '->', fs.statSync(file).size, 'bytes');
}

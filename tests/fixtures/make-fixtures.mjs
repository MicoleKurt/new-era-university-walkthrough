/**
 * Writes small stand-in assets that follow docs/CONTRACT.md, so the engine can run and be tested
 * without the real campus. Output: tests/fixtures/public (served at /__fixtures__/, never built).
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { crc32, deflateSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

// GLTFExporter reads blobs through FileReader, which Node does not have.
globalThis.FileReader = class {
  readAsArrayBuffer(blob) {
    blob.arrayBuffer().then((buffer) => {
      this.result = buffer;
      this.onloadend?.();
    });
  }
};

const OUT = join(dirname(fileURLToPath(import.meta.url)), 'public');
const mat = (name, color, extra = {}) => new THREE.MeshStandardMaterial({ name, color, roughness: 0.85, ...extra });

async function save(path, object, animations = []) {
  const data = await new GLTFExporter().parseAsync(object, { binary: true, animations });
  const file = join(OUT, path);
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, Buffer.from(data));
}

function box(name, material, [w, h, d], [x, y, z], rotationX = 0) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);
  mesh.name = name;
  mesh.position.set(x, y, z);
  mesh.rotation.x = rotationX;
  return mesh;
}

/* ------------------------------------------------------------------ campus */

function campus() {
  const root = new THREE.Group();
  const col = mat('COL', '#ff00ff');
  const wall = mat('wall_cream', '#e4dccb');
  const trim = mat('trim_green', '#1d5a3f');
  const glass = mat('GLASS_window', '#35505c', { roughness: 0.08, metalness: 0.2 });
  const lawn = mat('lawn', '#5f7f3f');
  const paving = mat('paving', '#b9b2a4');
  const hedge = mat('LEAF_hedge', '#3f6b34');
  const lamp = mat('LAMP_sign', '#fff3d6', { emissive: '#ffd9a0' });

  root.add(box('ground', lawn, [120, 1, 120], [0, -0.5, 0]), box('COL_ground', col, [120, 1, 120], [0, -0.5, 0]));
  root.add(box('avenue', paving, [8, 0.04, 100], [0, 0.02, 0]), box('cross', paving, [100, 0.04, 6], [0, 0.02, -10]));

  const building = (name, [w, h, d], [x, z], floors) => {
    root.add(box(name, wall, [w, h, d], [x, h / 2, z]), box(`COL_${name}`, col, [w, h, d], [x, h / 2, z]));
    root.add(box(`${name}_roof`, trim, [w + 0.8, 0.5, d + 0.8], [x, h + 0.25, z]));
    for (let f = 0; f < floors; f++) {
      const y = 1.7 + (f * (h - 1)) / floors;
      const bays = Math.floor(w / 3);
      for (let i = 0; i < bays; i++) {
        const bx = x - w / 2 + (w / bays) * (i + 0.5);
        for (const side of [-1, 1]) {
          root.add(box(`${name}_win`, glass, [1.7, 1.5, 0.1], [bx, y, z + side * (d / 2 + 0.02)]));
        }
      }
    }
  };
  building('main_building', [36, 14, 12], [0, -36], 4);
  building('library', [16, 8, 20], [-26, 6], 2);
  building('gymnasium', [18, 9, 24], [28, 8], 1);
  root.add(box('entrance_sign', lamp, [3, 0.5, 0.2], [0, 4.4, -29.8]));

  // Test course: a wall across the lawn, a stair of 0.17 m risers, a 0.3 m kerb, a 0.6 m block and a ramp.
  root.add(box('test_wall', wall, [6, 2.4, 0.3], [10, 1.2, 20]), box('COL_test_wall', col, [6, 2.4, 0.3], [10, 1.2, 20]));
  for (let i = 0; i < 6; i++) {
    const h = 0.17 * (i + 1);
    const size = [4, h, i === 5 ? 3 : 0.32];
    const at = [-10, h / 2, 20 - i * 0.32 - (i === 5 ? 1.34 : 0)];
    root.add(box('step', paving, size, at), box('COL_step', col, size, at));
  }
  root.add(box('kerb', paving, [3, 0.3, 3], [-18, 0.15, 32]), box('COL_kerb', col, [3, 0.3, 3], [-18, 0.15, 32]));
  root.add(box('block', paving, [3, 0.6, 3], [-24, 0.3, 32]), box('COL_block', col, [3, 0.6, 3], [-24, 0.3, 32]));
  root.add(box('ramp', paving, [4, 0.3, 8], [20, 0.9, 34], 0.26), box('COL_ramp', col, [4, 0.3, 8], [20, 0.9, 34], 0.26));
  for (const x of [-5.4, 5.4]) root.add(box('hedge', hedge, [1.2, 0.9, 22], [x, 0.45, 32]));
  return root;
}

/** A room that is placed as an extra model: threshold at the origin, inside towards -Z. */
function room() {
  const root = new THREE.Group();
  const col = mat('COL', '#ff00ff');
  const wall = mat('room_wall', '#d9c8a8');
  const lamp = mat('LAMP_room', '#fff3d6', { emissive: '#ffe2b5' });
  const parts = [
    [[10, 0.2, 12], [0, -0.06, -6]], [[10, 0.2, 12], [0, 4.1, -6]], [[0.3, 4, 12], [-5, 2, -6]], [[0.3, 4, 12], [5, 2, -6]],
    [[10, 4, 0.3], [0, 2, -12]], [[3.2, 4, 0.3], [-3.4, 2, 0]], [[3.2, 4, 0.3], [3.4, 2, 0]], [[3.6, 1.4, 0.3], [0, 3.3, 0]],
  ];
  parts.forEach(([size, at], i) => root.add(box(`room_${i}`, wall, size, at), box(`COL_room_${i}`, col, size, at)));
  root.add(box('room_lamp', lamp, [2, 0.1, 0.4], [0, 3.9, -6]));
  return root;
}

/* ------------------------------------------------------------------- props */

function props() {
  const root = new THREE.Group();
  const bark = mat('bark', '#6d5842');
  const leaf = mat('LEAF_canopy', '#4d7a3a', { flatShading: true });
  const palmLeaf = mat('LEAF_palm', '#5b8a42', { side: THREE.DoubleSide });
  const metal = mat('metal', '#20342b', { metalness: 0.5, roughness: 0.5 });
  const wood = mat('wood', '#96653b');
  const bulb = mat('LAMP_bulb', '#fff6e0', { emissive: '#ffd9a0' });
  const node = (name, ...meshes) => {
    const group = new THREE.Group();
    group.name = name;
    group.add(...meshes);
    root.add(group);
  };
  const at = (geometry, x, y, z) => geometry.translate(x, y, z);
  const close = (name, mesh) => Object.assign(mesh, { name });
  const crown = mergeGeometries(
    [[0, 4.4, 0, 1.8], [1.1, 3.9, 0.4, 1.3], [-0.9, 3.8, -0.6, 1.4], [0.1, 5.4, 0.3, 1.2]].map(([x, y, z, r]) =>
      at(new THREE.IcosahedronGeometry(r, 1), x, y, z),
    ),
  );
  node('tree_a', new THREE.Mesh(at(new THREE.CylinderGeometry(0.14, 0.24, 3.4, 8), 0, 1.7, 0), bark), new THREE.Mesh(crown, leaf));
  const fronds = mergeGeometries(
    Array.from({ length: 9 }, (_, i) => {
      const g = new THREE.PlaneGeometry(0.6, 2.8, 1, 5);
      const p = g.attributes.position;
      for (let v = 0; v < p.count; v++) {
        const t = (p.getY(v) + 1.4) / 2.8;
        p.setXYZ(v, p.getX(v) * (1 - t * 0.8), 6 + Math.sin(t * 2.6) * 0.8 - t * t, t * 2.4);
      }
      g.computeVertexNormals();
      return g.rotateY((i / 9) * Math.PI * 2);
    }),
  );
  node('palm', new THREE.Mesh(at(new THREE.CylinderGeometry(0.12, 0.2, 6, 8), 0, 3, 0), bark), new THREE.Mesh(fronds, palmLeaf));
  node('bench', new THREE.Mesh(at(new THREE.BoxGeometry(1.8, 0.08, 0.5), 0, 0.45, 0), wood), new THREE.Mesh(at(new THREE.BoxGeometry(1.5, 0.42, 0.3), 0, 0.21, 0), metal), close('close_bench', new THREE.Mesh(at(new THREE.BoxGeometry(1.8, 0.08, 0.5, 6, 1, 3), 0, 0.45, 0), wood)));
  node('lamp', new THREE.Mesh(at(new THREE.CylinderGeometry(0.05, 0.08, 4, 8), 0, 2, 0), metal), new THREE.Mesh(at(new THREE.SphereGeometry(0.2, 12, 8), 0, 4.1, 0), bulb));
  return root;
}

/* -------------------------------------------------------------- characters */

function character({ height, skin, hair, top, bottom, skirt }) {
  const root = new THREE.Group();
  root.name = 'character';
  const k = height / 1.7;
  const joints = {
    hips: [null, 0, 0.95, 0], spine: ['hips', 0, 0.15, 0], head: ['spine', 0, 0.42, 0],
    armL: ['spine', 0.21, 0.34, 0], foreL: ['armL', 0, -0.28, 0], armR: ['spine', -0.21, 0.34, 0], foreR: ['armR', 0, -0.28, 0],
    legL: ['hips', 0.1, -0.03, 0], shinL: ['legL', 0, -0.44, 0], legR: ['hips', -0.1, -0.03, 0], shinR: ['legR', 0, -0.44, 0],
  };
  const bones = {};
  const names = Object.keys(joints);
  for (const name of names) {
    const [parent, x, y, z] = joints[name];
    const bone = new THREE.Bone();
    bone.name = name;
    bone.position.set(x * k, y * k, z * k);
    bones[name] = bone;
    if (parent) bones[parent].add(bone);
  }
  root.add(bones.hips);
  root.updateMatrixWorld(true);

  const parts = {};
  const add = (material, bone, geometry, x, y, z) => {
    const g = geometry.toNonIndexed().scale(k, k, k).translate(x * k, y * k, z * k).applyMatrix4(bones[bone].matrixWorld);
    const n = g.attributes.position.count;
    const index = names.indexOf(bone);
    g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(Array.from({ length: n * 4 }, (_, i) => (i % 4 ? 0 : index)), 4));
    g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(Array.from({ length: n * 4 }, (_, i) => (i % 4 ? 0 : 1)), 4));
    (parts[material] ??= []).push(g);
  };
  const capsule = (r, l) => new THREE.CapsuleGeometry(r, l, 4, 10);
  add('top', 'spine', capsule(0.15, 0.26), 0, 0.17, 0);
  add('bottom', 'hips', skirt ? new THREE.CylinderGeometry(0.15, 0.24, 0.5, 14) : capsule(0.145, 0.06), 0, skirt ? -0.12 : 0, 0);
  add('skin', 'head', new THREE.SphereGeometry(0.115, 16, 12).scale(0.9, 1.15, 1), 0, 0.15, 0.01);
  add('hair', 'head', new THREE.SphereGeometry(0.125, 16, 12, 0, Math.PI * 2, 0, 1.7).scale(0.95, 1.15, 1), 0, 0.17, -0.02);
  if (skirt) add('hair', 'head', capsule(0.07, 0.2), 0, 0.02, -0.1);
  for (const s of ['L', 'R']) {
    add('top', `arm${s}`, capsule(0.05, 0.18), 0, -0.13, 0);
    add('skin', `fore${s}`, capsule(0.038, 0.26), 0, -0.15, 0);
    add(skirt ? 'skin' : 'bottom', `leg${s}`, capsule(0.07, 0.32), 0, -0.22, 0);
    add(skirt ? 'skin' : 'bottom', `shin${s}`, capsule(0.052, 0.32), 0, -0.21, 0);
    add('shoe', `shin${s}`, new THREE.BoxGeometry(0.1, 0.08, 0.25), 0, -0.44, 0.05);
  }
  const colors = { skin, hair, top, bottom, shoe: '#17181a' };
  const skeleton = new THREE.Skeleton(names.map((n) => bones[n]));
  for (const [name, list] of Object.entries(parts)) {
    const mesh = new THREE.SkinnedMesh(mergeGeometries(list), mat(name, colors[name], { roughness: 0.7 }));
    mesh.name = `body_${name}`;
    root.add(mesh);
    mesh.bind(skeleton, new THREE.Matrix4());
  }

  const clip = (name, duration, pose) => {
    const steps = 24;
    const times = Array.from({ length: steps + 1 }, (_, i) => (i / steps) * duration);
    const tracks = {};
    const q = new THREE.Quaternion();
    const e = new THREE.Euler();
    let hips = [];
    for (let i = 0; i <= steps; i++) {
      const p = pose((i / steps) * Math.PI * 2);
      for (const bone of names) {
        q.setFromEuler(e.set(...(p[bone] ?? [0, 0, 0])));
        (tracks[bone] ??= []).push(q.x, q.y, q.z, q.w);
      }
      hips = hips.concat([0, (0.95 + (p.bob ?? 0)) * k, 0]);
    }
    return new THREE.AnimationClip(name, duration, [
      ...names.map((b) => new THREE.QuaternionKeyframeTrack(`${b}.quaternion`, times, tracks[b])),
      new THREE.VectorKeyframeTrack('hips.position', times, hips),
    ]);
  };
  const stride = (leg, knee, arm, elbow, lean, bob) => (t) => ({
    legL: [-Math.sin(t) * leg, 0, 0], legR: [Math.sin(t) * leg, 0, 0],
    shinL: [Math.max(0, Math.cos(t)) * knee + 0.08, 0, 0], shinR: [Math.max(0, -Math.cos(t)) * knee + 0.08, 0, 0],
    armL: [Math.sin(t) * arm, 0, 0.1], armR: [-Math.sin(t) * arm, 0, -0.1],
    foreL: [-elbow, 0, 0], foreR: [-elbow, 0, 0], spine: [lean, 0, 0], bob: Math.cos(t * 2) * bob - bob,
  });
  const idle = (t) => ({ armL: [0, 0, 0.1], armR: [0, 0, -0.1], foreL: [-0.15, 0, 0], foreR: [-0.15, 0, 0], spine: [Math.sin(t) * 0.015, 0, 0] });
  const clips = [
    clip('Idle', 3, idle),
    clip('Walk', 1.05, stride(0.45, 0.7, 0.4, 0.25, 0.03, 0.02)),
    clip('Run', 0.68, stride(0.85, 1.5, 0.8, 1.4, 0.16, 0.04)),
    clip('Wave', 2, (t) => ({ ...idle(t), armR: [0, 0, -2.5], foreR: [0, 0, Math.sin(t * 3) * 0.4 - 0.2] })),
  ];
  return [root, clips];
}

/* -------------------------------------------------------------------- data */

const rect = (x, z, w, d) => [[x - w / 2, z - d / 2], [x + w / 2, z - d / 2], [x + w / 2, z + d / 2], [x - w / 2, z + d / 2]];
const stop = (id, title, subtitle, body, position, camera, target, source) => ({
  id, title, subtitle, body, position, radius: 5, camera: { position: camera, target }, sourced: source !== null, source,
});

const data = {
  spawn: { position: [0, 0.04, 44], yaw: Math.PI },
  stops: [
    stop('gate', 'Main gate', 'Test fixture', 'Placeholder text for the engine tests. The real stop descriptions arrive with the campus data and replace this one.', [0, 0.04, 34], [8, 5, 46], [0, 2, 20], null),
    stop('library', 'Library', 'Test fixture', 'Placeholder text for a sourced stop, so the panel shows a link to its source below the description.', [-14, 0.04, 6], [-6, 5, 22], [-26, 4, 6], 'https://example.com/library'),
    stop('main', 'Main building', 'Test fixture', 'Placeholder text for a third stop in front of the largest building on the test campus.', [0, 0.04, -24], [14, 7, -8], [0, 6, -36], null),
    stop('gym', 'Gymnasium', 'Test fixture', 'Placeholder text for the last stop.', [15, 0, 8], [8, 6, 26], [28, 4, 8], 'https://example.com/gym'),
  ],
  instances: {
    tree_a: [[-9, 0, 40, 0.3, 1.1], [9, 0, 40, 1.4, 1], [-9, 0, 28, 2.2, 0.9], [9, 0, 28, 0.9, 1.15], [-10, 0, -2, 2, 1.2], [10, 0, -2, 4, 1], [-10, 0, -18, 1, 1], [10, 0, -18, 5, 1.1]],
    palm: [[-16, 0, -28, 0, 1.1], [16, 0, -28, 1, 1], [-7, 0, 14, 2, 1], [7, 0, 14, 3, 0.95]],
    bench: [[-5, 0, 8, Math.PI / 2, 1], [5, 0, 4, -Math.PI / 2, 1], [-5, 0, -4, Math.PI / 2, 1]],
    lamp: [[-4.6, 0, 40, 0, 1], [4.6, 0, 24, 0, 1], [-4.6, 0, 10, 0, 1], [4.6, 0, -4, 0, 1], [-4.6, 0, -20, 0, 1], [4.6, 0, -26, 0, 1]],
  },
  portals: [{ position: [-20, 0, -20], radius: 2, label: 'Go up to the room', to: { position: [-40, 0.1, 24], yaw: 0 } },
    { position: [-28, 0, -20], radius: 2, label: 'Go down to the cellar', to: { position: [-40, -89.9, 24], yaw: 0 } }],
  npcs: [
    { model: 'student_f', path: [[-2.5, 0.04, 30], [-2.5, 0.04, -6], [2, 0.04, -8], [2, 0.04, 28]], speed: 1.3, tint: 0.2 },
    { model: 'student_m', path: [[-12, 0.04, -9], [30, 0.04, -9], [30, 0.04, -11.5], [-12, 0.04, -11.5]], speed: 1.2, tint: 0.7 },
  ],
  models: [{ url: 'models/room.glb', position: [-40, 0, 30], yaw: 0 }, { url: 'models/cellar.glb', position: [-40, -90, 30], yaw: 0 }],
  interiors: [{
    name: 'Room', min: [-45, -1, 18], max: [-35, 4, 29.6], exposure: 1, envIntensity: 0.3,
    lights: [{ position: [-40, 3.4, 24], color: '#ffd9a8', intensity: 20, distance: 14 }],
  }],
  map: {
    bounds: [-55, -55, 55, 55],
    buildings: [
      { name: 'Main building', polygon: rect(0, -36, 36, 12) },
      { name: 'Library', polygon: rect(-26, 6, 16, 20) },
      { name: 'Gymnasium', polygon: rect(28, 8, 18, 24) },
    ],
    paths: [[[0, 50], [0, -28]], [[-50, -10], [50, -10]]],
  },
};

/* ---------------------------------------------------------------- pictures */

/** A PNG with rows from top to bottom. The engine reads pictures by content, so the file names may say .webp. */
function png(path, width, height, colorAt) {
  const rows = [];
  for (let y = 0; y < height; y++) {
    rows.push(0);
    for (let x = 0; x < width; x++) rows.push(...colorAt(x / (width - 1), y / (height - 1)).map((v) => Math.round(v * 255)));
  }
  const chunk = (type, body) => {
    const out = Buffer.alloc(body.length + 12);
    out.writeUInt32BE(body.length, 0);
    out.write(type, 4, 'latin1');
    body.copy(out, 8);
    out.writeUInt32BE(crc32(out.subarray(4, body.length + 8)), body.length + 8);
    return out;
  };
  const header = Buffer.from([0, 0, 0, 0, 0, 0, 0, 0, 8, 2, 0, 0, 0]);
  header.writeUInt32BE(width, 0);
  header.writeUInt32BE(height, 4);
  write(path, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', header), chunk('IDAT', deflateSync(Buffer.from(rows))), chunk('IEND', Buffer.alloc(0))]));
}

/** A tiny Radiance picture without compression. */
function hdr(path, top, bottom) {
  const pixel = (c) => {
    const e = Math.ceil(Math.log2(Math.max(...c)));
    return [...c.map((v) => Math.min(255, Math.floor((v / 2 ** e) * 256))), e + 128];
  };
  write(path, Buffer.concat([Buffer.from('#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y 2 +X 4\n', 'latin1'), Buffer.from([top, bottom].flatMap((c) => Array(4).fill(pixel(c)).flat()))]));
}

function write(path, body) {
  const file = join(OUT, path);
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, body);
}

const skies = {
  morning: { top: [0.5, 0.8, 1.3], low: [0.9, 0.95, 1], sun: [4.4, 4.4, 4], k: 2 },
  golden: { top: [0.4, 0.5, 0.8], low: [1.3, 0.8, 0.4], sun: [2, 1.4, 0.7], k: 2 },
  night: { top: [0.2, 0.25, 0.4], low: [0.3, 0.3, 0.4], sun: [0.4, 0.4, 0.5], k: 2 },
};
const info = {};
for (const [time, { top, low, sun, k }] of Object.entries(skies)) {
  const code = (v) => (1 - Math.exp(-k * v)) ** (1 / 2.2);
  png(`sky/${time}.webp`, 8, 8, (_, y) => top.map((v, i) => code(v + (low[i] - v) * y)));
  hdr(`sky/${time}.hdr`, top, low);
  info[time] = { sun, sky: top.map((v, i) => ((v + low[i]) / 2) * Math.PI), haze: low, k, elevation: 45, azimuthInPicture: 180 };
}
write('sky/sky.json', JSON.stringify(info));
png('stills/loading.webp', 16, 9, (x, y) => [0.4, 0.5 + 0.2 * x, 0.7 - 0.3 * y]);
png('stills/main_around.webp', 16, 8, (x, y) => [0.2 + 0.4 * x, 0.5, 0.8 - 0.5 * y]);
png('stills/main_front.webp', 16, 9, (x, y) => [0.7 - 0.4 * y, 0.6, 0.3 + 0.3 * x]);

data.stops[2].render = { around: 'stills/main_around.webp', front: 'stills/main_front.webp', tan: [1, 0.5625], k: 2 };

await save('models/campus.glb', campus());
await save('models/room.glb', room());
await save('models/cellar.glb', room());
await save('models/props.glb', props());
await save('models/student_f.glb', ...character({ height: 1.62, skin: '#c98f68', hair: '#1c1412', top: '#f2f0ea', bottom: '#175238', skirt: true }));
await save('models/student_m.glb', ...character({ height: 1.73, skin: '#b67d57', hair: '#15110f', top: '#f2f0ea', bottom: '#23272b', skirt: false }));
mkdirSync(join(OUT, 'data'), { recursive: true });
writeFileSync(join(OUT, 'data/campus.json'), `${JSON.stringify(data, null, 1)}\n`);
console.log('Fixtures written to', OUT);

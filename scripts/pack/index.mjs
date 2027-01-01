/*
 * Makes the files that visitors download out of the ordinary ones in public/. Runs inside `npm run build`, takes some seconds, and only
 * reads: models can change at any time without another step. `node scripts/pack/index.mjs` lists the sizes.
 *
 * - Shapes are packed tighter and the whole file is compressed once more. Points stay as they are.
 * - What the first view does not need goes to files of its own: the largest size of big pictures, the finest version of cars and
 *   tableware, materials that only the other buildings use.
 * - What of the city stands above the trees goes to a file that comes first.
 * - People, fine pictures of faces, light maps and skies come a second time as .small, in the size that phones show.
 * - Every file has a name made from its content, so a browser can keep it for good and never mixes two versions of the campus.
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { gzipSync } from 'node:zlib';
import { prune, readGlb, ready, writeGlb } from './glb.mjs';
import { halfFace, halfMap, halfPictures, phoneMap } from './halves.mjs';
import { shrinkLight } from './light.mjs';
import { splitPictures, writeTops } from './pictures.mjs';
import { boundsOf, placesOnly, splitClose, splitSurfaces, splitTall, splitWalls } from './split.mjs';

/** From this width on phones do without the largest size of a picture. */
const LARGE = 2048;
/** The plan of the wear is fetched as it is, see src/world/ground-wear.ts. */
const PLAN = 'wear.webp';
/** The first download should stay below this. */
const MOST = 25_000_000;
const TOPS_BYTES = 2_200_000;
/** So many files of people come at once, as in world/campus.ts. */
const FIRST_PEOPLE = 2;
/** Rooms below this height are out of sight from the campus, see world/campus.ts. */
const UNDERGROUND = -40;
/** The streets around the campus. */
const CITY = 'models/around.glb';

const listFiles = (dir, ending) => (existsSync(dir) ? readdirSync(dir).filter((f) => f.endsWith(ending)).sort() : []);
const hashOf = (...parts) => parts.reduce((h, p) => h.update(p), createHash('sha256')).digest('hex').slice(0, 12);

/** Everything that packing reads, by name. */
function inputs(publicDir) {
  const names = ['data/campus.json', ...listFiles(join(publicDir, 'models'), '.glb').map((f) => `models/${f}`)];
  if (existsSync(join(publicDir, 'light'))) names.push(...listFiles(join(publicDir, 'light'), '.webp').filter((f) => f !== PLAN).map((f) => `light/${f}`));
  names.push(...['.json', '.webp', '.hdr'].flatMap((e) => listFiles(join(publicDir, 'sky'), e).map((f) => `sky/${f}`)));
  names.push(...listFiles(join(publicDir, 'faces'), '.webp').map((f) => `faces/${f}`));
  return new Map(names.map((n) => [n, readFileSync(join(publicDir, n))]));
}

/** Metres on the ground from the start to the nearest shape of each material. */
function nearness({ json, views }, [x, , z]) {
  const out = new Map();
  json.scenes[0].nodes.forEach((n) => {
    const names = new Set();
    const visit = (k) => {
      for (const p of json.nodes[k].mesh === undefined ? [] : json.meshes[json.nodes[k].mesh].primitives) names.add(json.materials?.[p.material]?.name ?? '');
      json.nodes[k].children?.forEach(visit);
    };
    visit(n);
    const { min, max } = boundsOf({ json: { ...json, scenes: [{ nodes: [n] }] }, views });
    const away = Math.hypot(Math.max(min[0] - x, 0, x - max[0]), Math.max(min[2] - z, 0, z - max[2]));
    for (const name of names) out.set(name, Math.min(out.get(name) ?? Infinity, away));
  });
  return out;
}

/** Packs the files of one public folder. Returns the bytes of each new file, and the list that the page works with. */
export async function pack(publicDir, log = () => {}) {
  await ready;
  const source = inputs(publicDir);
  const data = JSON.parse(source.get('data/campus.json').toString('utf8'));
  const files = new Map();
  const manifest = { files: {}, tops: {} };
  const put = (name, bytes, extra = {}) => {
    const zipped = gzipSync(bytes, { level: 9 });
    const out = zipped.length < bytes.length * 0.98 ? zipped : bytes;
    const url = `packed/${name.split('/').pop().replace(/\.[^.]+$/, '')}.${hashOf(name, out)}.pack`;
    files.set(url, out);
    manifest.files[name] = { url, size: out.length, ...extra };
    log(`${name.padEnd(34)} ${(out.length / 1e6).toFixed(2).padStart(6)} MB`);
  };
  /** `near`: the image numbers in the order in which their largest sizes are wanted. */
  const putTops = (name, taken, rank = () => 0) => {
    const groups = [];
    for (const large of [false, true]) {
      let size = Infinity;
      for (const picture of taken.filter((t) => t.width >= LARGE === large).sort((a, b) => rank(a.image) - rank(b.image))) {
        if (size > TOPS_BYTES) size = groups.push({ large, list: [] }) * 0;
        groups.at(-1).list.push(picture);
        size += picture.top.length;
      }
    }
    manifest.tops[name] = groups.map(({ large, list }, i) => {
      const key = `${name}#${i}`;
      put(key, writeTops(list));
      return { name: key, large };
    });
    if (groups.length === 0) delete manifest.tops[name];
  };
  const read = (name) => readGlb(source.get(name), basename(name));
  const putModel = (name, model, extra) => put(name, writeGlb(model), extra);

  put('data/campus.json', source.get('data/campus.json'));

  const campus = read('models/campus.glb');
  const near = nearness(campus, data.spawn.position);
  shrinkLight(campus);
  placesOnly(campus);
  putModel('models/campus.glb', prune(campus));

  const props = read('models/props.glb');
  const close = splitClose(props);
  putTops('models/props.glb', splitPictures(props, LARGE));
  putModel('models/props.glb', props);
  if (close) putModel('models/props.close.glb', close);

  if (source.has('models/surfaces.glb')) {
    const surfaces = read('models/surfaces.glb');
    const rest = splitSurfaces(surfaces, new Set(near.keys()));
    for (const [name, model] of [['models/surfaces.glb', surfaces], ['models/surfaces.rest.glb', rest]]) {
      if (!model) continue;
      const taken = splitPictures(model, LARGE / 2);
      const rank = new Map();
      for (const m of model.json.materials) {
        const away = near.get((m.name ?? '').replace(/^S_/, '')) ?? Infinity;
        for (const [, t] of JSON.stringify(m).matchAll(/Texture":\{"index":(\d+)/g)) {
          const texture = model.json.textures[t];
          const image = texture.source ?? texture.extensions?.KHR_texture_basisu?.source;
          rank.set(image, Math.min(rank.get(image) ?? 1e9, away));
        }
      }
      putTops(name, taken, (image) => rank.get(image) ?? 1e9);
      putModel(name, model);
    }
  }

  const placed = new Map(data.models?.map((m) => [m.url, m]) ?? []);
  for (const name of source.keys()) {
    if (!name.startsWith('models/') || manifest.files[name]) continue;
    const model = read(name);
    const place = placed.get(name);
    const extra = {};
    const box = model.json.scenes?.[0]?.nodes ? boundsOf(model) : null;
    // A room far below the campus can come later, except for the walls that people bump into.
    if (place && box && box.max[1] * (place.scale?.[1] ?? 1) + place.position[1] < UNDERGROUND) {
      const groups = Object.keys(data.light?.maps ?? {}).filter((g) => model.json.nodes.some((n) => n.name?.startsWith(`${g}_`) || n.name?.startsWith(`${g}@`)));
      const walls = splitWalls(model);
      if (model.json.meshes) {
        Object.assign(extra, { later: true, maps: groups });
        if (walls) {
          placesOnly(walls);
          putModel(name.replace('.glb', '.walls.glb'), prune(walls));
        }
      } else Object.assign(model, walls); // Nothing but walls.
    }
    if (data.later?.some((part) => part.model === name) && box) extra.box = [box.min[0], box.min[2], box.max[0], box.max[2]].map((v) => Math.round(v));
    shrinkLight(model);
    placesOnly(model);
    prune(model);
    const tall = name === CITY && splitTall(model, data.spawn.position);
    if (tall) {
      const first = name.replace('.glb', '.tall.glb');
      putTops(first, splitPictures(tall, LARGE));
      putModel(first, tall);
    }
    if (!place) putTops(name, splitPictures(model, LARGE));
    putModel(name, model, extra);
    // Phones get people with pictures of half the size. The page would halve them there anyway, see world/campus.ts.
    const from = data.crowd?.includes(name) ? LARGE / 2 : /models\/student_[fm]\.glb$/.test(name) ? LARGE : null;
    const small = from && (await halfPictures(model, from));
    if (small) putModel(name.replace('.glb', '.small.glb'), small);
  }

  for (const [name, bytes] of source) {
    if (manifest.files[name]) continue;
    put(name, bytes);
    if (name.startsWith('sky/') && name.endsWith('.webp')) {
      const small = await phoneMap(bytes, 2);
      if (small) put(name.replace('.webp', '.small.webp'), small);
    }
    if (name.startsWith('faces/')) {
      const small = await halfFace(bytes);
      if (small) put(name.replace('.webp', '.small.webp'), small);
    }
    if (!name.startsWith('light/')) continue;
    const half = await halfMap(bytes);
    if (half === false && !manifest.whole) {
      manifest.whole = true;
      console.warn('sharp is not installed (npm install), so the first download holds the light maps at full size.');
    }
    if (half) put(name.replace('.webp', '.half.webp'), half);
    const small = half && (await phoneMap(bytes, 4));
    if (small) put(name.replace('.webp', '.small.webp'), small);
  }
  delete manifest.whole;
  const first = firstBytes(manifest.files, data);
  log(`Before the first step visitors download ${(first / 1e6).toFixed(1)} MB, on a phone ${(firstBytes(manifest.files, data, true) / 1e6).toFixed(1)} MB.`);
  if (first > MOST) console.warn(`That is more than ${MOST / 1e6} MB, which is too long a wait on mobile data. See what grew above.`);
  return { files, manifest };
}

/** What loadCampusAssets() in src/world/campus.ts asks for before the campus shows. */
function firstBytes(files, data, phone = false) {
  const { maps = {} } = data.light ?? {};
  const late = new Set([...(data.later ?? []).flatMap((part) => part.maps ?? []), ...Object.values(files).flatMap((f) => f.maps ?? [])]);
  const light = new Set(Object.keys(maps).filter((group) => !late.has(group)).map((group) => maps[group]));
  const sized = (n) => {
    const small = n.replace(/\.(glb|webp)$/, '.small.$1');
    return phone && files[small] ? small : n;
  };
  const models = [...['campus', 'props', 'surfaces', 'student_f', 'student_m'].map((n) => `models/${n}.glb`), ...(data.crowd ?? []).slice(0, FIRST_PEOPLE)].map(sized);
  const placed = (data.models ?? []).map(({ url }) => (files[url]?.later ? url.replace('.glb', '.walls.glb') : url));
  const pictures = [...light].flatMap((m) => [`light/${m}`, `light/${m}_sun`]).map((m) => (phone && files[`${m}.small.webp`] ? `${m}.small.webp` : files[`${m}.half.webp`] ? `${m}.half.webp` : `${m}.webp`));
  const names = new Set(['data/campus.json', ...models, ...placed, ...pictures, 'sky/sky.json', sized('sky/morning.webp'), 'sky/morning.hdr']);
  return [...names].reduce((sum, n) => sum + (files[n]?.size ?? 0), 0);
}

/** As pack(), but keeps the result in `cache` until an input or one of these scripts changes. */
export async function packCached(publicDir, cache, log) {
  const scripts = readdirSync(import.meta.dirname).sort().map((f) => readFileSync(join(import.meta.dirname, f)));
  const key = hashOf(...scripts, ...[...inputs(publicDir)].flat());
  const index = join(cache, `${key}.json`);
  if (existsSync(index)) {
    const manifest = JSON.parse(readFileSync(index, 'utf8'));
    const files = new Map(Object.values(manifest.files).map(({ url }) => [url, join(cache, basename(url))]));
    if ([...files.values()].every((f) => existsSync(f))) return { manifest, files: new Map([...files].map(([url, f]) => [url, readFileSync(f)])) };
  }
  const made = await pack(publicDir, log);
  rmSync(cache, { recursive: true, force: true });
  mkdirSync(cache, { recursive: true });
  for (const [url, bytes] of made.files) writeFileSync(join(cache, basename(url)), bytes);
  // Without sharp the result is not the final one, so it is made again next time.
  if (Object.keys(made.manifest.files).some((n) => n.endsWith('.half.webp')) || !Object.keys(made.manifest.files).some((n) => n.startsWith('light/'))) writeFileSync(index, JSON.stringify(made.manifest));
  return made;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const started = Date.now();
  const { files } = await pack(process.argv[2] ?? join(import.meta.dirname, '../../public'), console.log);
  const total = [...files.values()].reduce((sum, f) => sum + f.length, 0);
  console.log(`${files.size} files, ${(total / 1e6).toFixed(1)} MB, ${((Date.now() - started) / 1000).toFixed(0)} s`);
}

import { createReadStream, existsSync, mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, extname, join, normalize, resolve } from 'node:path';
import type { IncomingMessage, ServerResponse } from 'node:http';
import { defineConfig, type Plugin } from 'vite';
import { packCached } from './scripts/pack/index.mjs';

const FIXTURE_DIR = join(import.meta.dirname, 'tests/fixtures/public');
const FIXTURE_PREFIX = '/__fixtures__/';
const TYPES: Record<string, string> = { '.json': 'application/json', '.glb': 'model/gltf-binary', '.webp': 'image/webp' };

/** Serves tests/fixtures/public in dev and preview only. Fixtures never enter a build. */
function fixtures(): Plugin {
  const serve = (req: IncomingMessage, res: ServerResponse, next: () => void): void => {
    const path = (req.url ?? '').split('?')[0];
    // Packed fixtures are in the build that the tests run on.
    if (!path.startsWith(FIXTURE_PREFIX) || path.startsWith(`${FIXTURE_PREFIX}packed/`)) return next();
    const file = normalize(join(FIXTURE_DIR, decodeURIComponent(path.slice(FIXTURE_PREFIX.length))));
    if (!file.startsWith(FIXTURE_DIR) || !existsSync(file)) {
      res.statusCode = 404;
      res.end('Not found');
      return;
    }
    res.setHeader('Content-Type', TYPES[extname(file)] ?? 'application/octet-stream');
    createReadStream(file).pipe(res);
  };
  return {
    name: 'campus-fixtures',
    configureServer: (server) => void server.middlewares.use(serve),
    configurePreviewServer: (server) => void server.middlewares.use(serve),
  };
}

/**
 * Puts packed copies of the campus into a build in place of the ordinary files, see scripts/pack/index.mjs. While developing, the page
 * reads the ordinary files, so a changed model shows at once.
 */
function packs(): Plugin {
  const VIRTUAL = '\0virtual:packed';
  let from: { dir: string; base: string } | null = null;
  let outDir = '';
  let made: Awaited<ReturnType<typeof packCached>> | null = null;
  return {
    name: 'campus-packs',
    configResolved(config) {
      outDir = resolve(config.root, config.build.outDir);
      if (config.command !== 'build') return;
      from = config.mode === 'fixture' ? { dir: FIXTURE_DIR, base: `.${FIXTURE_PREFIX}` } : { dir: config.publicDir, base: './' };
    },
    resolveId: (id) => (id === 'virtual:packed' ? VIRTUAL : null),
    async load(id) {
      if (id !== VIRTUAL) return null;
      if (!from) return 'export default {};';
      made = await packCached(from.dir, join(import.meta.dirname, 'node_modules/.cache/packs', from.base), (line) => this.info(line));
      return `export default ${JSON.stringify({ [from.base]: made.manifest })};`;
    },
    writeBundle() {
      if (!from || !made) return;
      const at = join(outDir, from.base);
      for (const name of Object.keys(made.manifest.files)) rmSync(join(at, name), { force: true });
      for (const [url, bytes] of made.files) {
        mkdirSync(dirname(join(at, url)), { recursive: true });
        writeFileSync(join(at, url), bytes);
      }
    },
  };
}

export default defineConfig(({ mode }) => ({
  base: './',
  // The e2e build leaves real assets out: tests use fixtures, and prove that missing assets show an error.
  publicDir: mode === 'fixture' ? false : 'public',
  plugins: [fixtures(), packs()],
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 900,
    rolldownOptions: {
      output: {
        codeSplitting: { groups: [{ name: 'three', test: /node_modules[\\/]three/ }] },
      },
    },
  },
  test: { include: ['tests/unit/**/*.test.ts'] },
}));

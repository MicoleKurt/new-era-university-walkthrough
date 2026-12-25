import { createReadStream, existsSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';
import type { IncomingMessage, ServerResponse } from 'node:http';
import { defineConfig, type Plugin } from 'vite';

const FIXTURE_DIR = join(import.meta.dirname, 'tests/fixtures/public');
const FIXTURE_PREFIX = '/__fixtures__/';
const TYPES: Record<string, string> = { '.json': 'application/json', '.glb': 'model/gltf-binary', '.webp': 'image/webp' };

/** Serves tests/fixtures/public in dev and preview only. Fixtures never enter a build. */
function fixtures(): Plugin {
  const serve = (req: IncomingMessage, res: ServerResponse, next: () => void): void => {
    const path = (req.url ?? '').split('?')[0];
    if (!path.startsWith(FIXTURE_PREFIX)) return next();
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

export default defineConfig(({ mode }) => ({
  base: './',
  // The e2e build leaves real assets out: tests use fixtures, and prove that missing assets show an error.
  publicDir: mode === 'fixture' ? false : 'public',
  plugins: [fixtures()],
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

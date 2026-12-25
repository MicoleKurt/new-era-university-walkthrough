import { defineConfig, devices } from '@playwright/test';

/** Two runs can go side by side on different ports, for example with --shard. */
const PORT = Number(process.env.E2E_PORT ?? 4179);
const OUT = `node_modules/.cache/e2e-dist-${PORT}`;

export default defineConfig({
  testDir: 'tests/e2e',
  timeout: 90_000,
  expect: { timeout: 20_000 },
  workers: 2,
  reporter: 'list',
  outputDir: `node_modules/.cache/e2e-results-${PORT}`,
  use: {
    baseURL: `http://localhost:${PORT}`,
    trace: 'off',
    launchOptions: {
      args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
    },
  },
  projects: [
    { name: 'desktop', testIgnore: /mobile/, use: { viewport: { width: 640, height: 400 } } },
    {
      name: 'mobile',
      testMatch: /mobile/,
      use: { ...devices['Pixel 7'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 },
    },
  ],
  webServer: {
    command: `npx vite build --mode fixture --outDir ${OUT} --emptyOutDir && npx vite preview --outDir ${OUT} --port ${PORT} --strictPort`,
    port: PORT,
    timeout: 60_000,
    reuseExistingServer: false,
  },
});

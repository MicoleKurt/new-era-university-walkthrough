import { expect, type Page, test as base } from '@playwright/test';

/** Fails a test on any console error or uncaught exception, and starts with empty storage. */
export const test = base.extend<{ problems: string[] }>({
  problems: [
    async ({ page }, use) => {
      const problems: string[] = [];
      page.on('console', (m) => m.type() === 'error' && problems.push(m.text()));
      page.on('pageerror', (e) => problems.push(String(e)));
      await use(problems);
      expect(problems).toEqual([]);
    },
    { auto: true },
  ],
});
export { expect };

export async function open(page: Page, query = 'fixture=1&quality=low'): Promise<void> {
  await page.goto(`./?${query}`);
  await page.waitForFunction(() => window.__walk !== undefined, null, { timeout: 60_000 });
  // The software renderer is slow and uneven. Tests move simulated time themselves with advance().
  await page.evaluate(() => window.__walk?.freeze(true));
}

export const advance = (page: Page, seconds: number): Promise<void> =>
  page.evaluate((s) => window.__walk?.advance(s), seconds);

export const state = (page: Page) =>
  page.evaluate(() => {
    const w = window.__walk!;
    return {
      mode: w.mode, x: w.position[0], y: w.position[1], z: w.position[2], yaw: w.yaw, speed: w.speed, camera: w.camera,
      cameraDistance: w.cameraDistance, interior: w.interior, placedVisible: w.placedVisible, tour: w.tour, discovered: w.discovered, time: w.time,
      quality: w.quality, paused: w.paused, still: w.still,
    };
  });

export async function startWalking(page: Page, query?: string): Promise<void> {
  await open(page, query);
  await page.getByRole('button', { name: /Walk freely/ }).click();
  await advance(page, 1.5);
}

export const teleport = (page: Page, x: number, y: number, z: number, yaw: number): Promise<void> =>
  page.evaluate(([a, b, c, d]) => window.__walk?.teleport(a, b, c, d), [x, y, z, yaw]);

/** Holds keys for some simulated seconds. */
export async function hold(page: Page, keys: string[], seconds: number): Promise<void> {
  for (const key of keys) await page.keyboard.down(key);
  await advance(page, seconds);
  for (const key of keys) await page.keyboard.up(key);
}

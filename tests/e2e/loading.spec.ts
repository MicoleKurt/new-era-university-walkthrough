import { expect, open, startWalking, state, teleport, test } from './helpers';

test('a second visit takes the campus from the browser', async ({ page }) => {
  await open(page);
  await page.evaluate(() => window.__walk?.freeze(false));
  await page.waitForFunction(() => window.__walk?.complete, null, { timeout: 60_000 });
  const asked: string[] = [];
  page.on('request', (r) => r.url().includes('/packed/') && asked.push(r.url()));
  await open(page);
  expect(asked).toEqual([]);
});

test('a room far from the start may come later, and whoever goes there first waits for it', async ({ page }) => {
  let release = (): void => undefined;
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route('**/packed/cellar.*', async (route) => {
    // Its walls are there from the first step.
    if (!route.request().url().includes('walls')) await held;
    await route.continue();
  });
  await startWalking(page);
  await teleport(page, -28, 0.04, -20, 0);
  await page.evaluate(() => window.__walk?.advance(0.3));
  await page.getByRole('button', { name: /Go down to the cellar/ }).click();
  await expect(page.locator('.curtain')).toHaveText('Loading this room');
  release();
  await expect(page.locator('.curtain')).toHaveText('');
  await page.evaluate(() => window.__walk?.advance(0.5));
  const inside = await state(page);
  expect(inside.y).toBeCloseTo(-89.96, 1);
  expect(inside.placedVisible).toBe(1);
});

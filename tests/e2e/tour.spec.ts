import { advance, expect, open, state, test } from './helpers';

test('the tour moves forward and back, pauses, and leaves the player at the stop', async ({ page }) => {
  await open(page);
  await page.getByRole('button', { name: /Guided tour/ }).click();
  const panel = page.getByRole('region', { name: 'About this place' });
  await expect(panel.getByRole('heading', { name: 'Main gate' })).toBeVisible();
  await advance(page, 7.5);
  expect((await state(page)).tour).toMatchObject({ index: 0, travelling: false });

  await page.getByRole('button', { name: 'Next stop' }).click();
  await expect(panel.getByRole('heading', { name: 'Library' })).toBeVisible();
  await expect(panel.getByRole('link', { name: /Source: example.com/ })).toHaveAttribute('href', 'https://example.com/library');
  await advance(page, 7.5);
  const there = await state(page);
  expect(there.camera[0]).toBeCloseTo(-6, 1);

  await page.getByRole('button', { name: 'Previous stop' }).click();
  await expect(panel.getByRole('heading', { name: 'Main gate' })).toBeVisible();
  await page.getByRole('button', { name: 'Next stop' }).click();
  await page.getByRole('button', { name: 'Pause tour' }).click();
  await advance(page, 60);
  expect((await state(page)).tour).toMatchObject({ index: 1, paused: true });
  await page.getByRole('button', { name: 'Resume tour' }).click();
  await advance(page, 7.5);

  await page.getByRole('button', { name: 'Exit tour' }).click();
  await advance(page, 1);
  const out = await state(page);
  expect(out.mode).toBe('walk');
  expect(out.x).toBeCloseTo(-14, 1);
});

test('the tour runs by itself', async ({ page }) => {
  await open(page);
  await page.getByRole('button', { name: /Guided tour/ }).click();
  await advance(page, 24);
  expect((await state(page)).tour.index).toBeGreaterThanOrEqual(1);
});

test('with reduced motion the tour cuts instead of flying', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await open(page);
  await page.getByRole('button', { name: /Guided tour/ }).click();
  // No simulated time passes here, so only a cut can bring the camera to the stop.
  await expect.poll(async () => (await state(page)).tour.travelling).toBe(false);
  expect((await state(page)).camera[0]).toBeCloseTo(8, 3);
});

test('a stop dissolves into its traced picture, which can be turned off and looked around in', async ({ page }) => {
  await open(page);
  await page.getByRole('button', { name: /Guided tour/ }).click();
  await page.getByRole('button', { name: 'Next stop' }).click();
  await page.getByRole('button', { name: 'Next stop' }).click();
  await page.getByRole('button', { name: 'Pause tour' }).click();
  await page.getByRole('button', { name: 'Resume tour' }).click();
  await advance(page, 7.5);
  await expect.poll(async () => {
    await advance(page, 0.5);
    return (await state(page)).still;
  }).toBe(1);

  const box = (await page.locator('#view').boundingBox())!;
  const before = await page.evaluate(() => window.__walk!.look);
  await page.mouse.move(box.width - 60, 80);
  await page.mouse.down();
  await page.mouse.move(box.width - 160, 90, { steps: 4 });
  await page.mouse.up();
  await advance(page, 0.1);
  const after = await page.evaluate(() => window.__walk!.look);
  expect(Math.abs(after - before)).toBeGreaterThan(0.2);

  await page.getByRole('button', { name: 'Fine render' }).click();
  await advance(page, 1);
  expect((await state(page)).still).toBe(0);
});

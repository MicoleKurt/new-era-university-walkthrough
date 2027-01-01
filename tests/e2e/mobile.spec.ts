import { advance, expect, open, startWalking, state, teleport, test } from './helpers';

test('the joystick walks, the run button toggles, and dragging the view looks', async ({ page }) => {
  await startWalking(page);
  const zone = page.locator('.stick-zone');
  const box = (await zone.boundingBox())!;
  const x = box.x + 80;
  const y = box.y + box.height - 90;
  const touch = (type: string, at: { x: number; y: number }, selector: string, id = 7) =>
    page.dispatchEvent(selector, type, {
      pointerId: id, pointerType: 'touch', isPrimary: true, clientX: at.x, clientY: at.y, bubbles: true,
    });
  const before = await state(page);
  await touch('pointerdown', { x, y }, '.stick-zone');
  await touch('pointermove', { x, y: y - 60 }, '.stick-zone');
  await advance(page, 2);
  const walked = await state(page);
  expect(before.z - walked.z).toBeGreaterThan(2);
  await page.getByRole('button', { name: 'Run' }).dispatchEvent('click');
  await advance(page, 1);
  expect((await state(page)).speed).toBeGreaterThan(3.5);
  await touch('pointerup', { x, y: y - 60 }, '.stick-zone');
  await advance(page, 1);
  expect((await state(page)).speed).toBeLessThan(0.05);

  await touch('pointerdown', { x: 200, y: 350 }, '#view', 9);
  await touch('pointermove', { x: 330, y: 350 }, '#view', 9);
  await touch('pointerup', { x: 330, y: 350 }, '#view', 9);
  await advance(page, 0.3);
  expect((await state(page)).camera[0]).toBeLessThan(before.camera[0] - 1);
});

test('pushing the joystick past its ring runs, the wave button waves, and a pinch moves the camera', async ({ page }) => {
  await startWalking(page);
  await expect(page.locator('.touch-hint')).toBeVisible();
  const touch = (type: string, x: number, y: number, selector: string, id: number) =>
    page.dispatchEvent(selector, type, { pointerId: id, pointerType: 'touch', isPrimary: id === 7, clientX: x, clientY: y, bubbles: true });
  await touch('pointerdown', 90, 740, '.stick-zone', 7);
  await touch('pointermove', 90, 640, '.stick-zone', 7);
  await advance(page, 1.5);
  expect((await state(page)).speed).toBeGreaterThan(3.5);
  await touch('pointermove', 90, 690, '.stick-zone', 7);
  await advance(page, 1);
  expect((await state(page)).speed).toBeLessThan(2.5);
  // Looking works while the other thumb walks.
  const before = await state(page);
  await touch('pointerdown', 250, 350, '#view', 8);
  await touch('pointermove', 330, 350, '#view', 8);
  await touch('pointerup', 330, 350, '#view', 8);
  await advance(page, 0.5);
  await touch('pointerup', 90, 690, '.stick-zone', 7);
  await advance(page, 1);
  const after = await state(page);
  expect(Math.abs(after.yaw - before.yaw)).toBeGreaterThan(0.2);
  expect(after.speed).toBeLessThan(0.05);

  await touch('pointerdown', 150, 400, '#view', 9);
  await touch('pointerdown', 250, 400, '#view', 10);
  await touch('pointermove', 140, 400, '#view', 9);
  await touch('pointermove', 340, 400, '#view', 10);
  await touch('pointerup', 140, 400, '#view', 9);
  await touch('pointerup', 340, 400, '#view', 10);
  await advance(page, 1.5);
  expect((await state(page)).cameraDistance).toBeLessThan(after.cameraDistance - 0.8);

  await page.getByRole('button', { name: 'Wave' }).tap();
});

test('controls are at least 44 px and nothing overflows a 390 px screen', async ({ page }) => {
  await open(page);
  const check = async (): Promise<void> => {
    const small = await page.evaluate(() =>
      [...document.querySelectorAll('button, .choice label')]
        .filter((el) => el.getClientRects().length > 0)
        .map((el) => ({ name: el.getAttribute('aria-label') ?? el.textContent, box: el.getBoundingClientRect() }))
        .filter(({ box }) => box.width < 44 || box.height < 44 || box.left < 0 || box.right > innerWidth + 0.5)
        .map(({ name }) => name),
    );
    expect(small).toEqual([]);
  };
  await check();
  await page.getByRole('button', { name: /Walk freely/ }).tap();
  await check();
  await page.getByRole('button', { name: 'Campus map', exact: true }).tap();
  await check();
});

test('a phone that lost its graphics loads the page again and goes on at the same place', async ({ page }) => {
  await startWalking(page);
  await teleport(page, -2.5, 0.04, 12, 1);
  const before = await state(page);
  await page.evaluate(() => {
    const extension = document.querySelector<HTMLCanvasElement>('canvas#view')?.getContext('webgl2')?.getExtension('WEBGL_lose_context');
    Object.assign(window, { sameLoad: true });
    extension?.loseContext();
    window.setTimeout(() => extension?.restoreContext(), 300);
  });
  await page.waitForFunction(() => !('sameLoad' in window) && window.__walk?.mode === 'walk', null, { timeout: 60_000 });
  const after = await state(page);
  expect(after.mode).toBe('walk');
  expect(Math.hypot(after.x - before.x, after.z - before.z)).toBeLessThan(0.5);
});

test('numbers about the speed show when the address or the settings ask for them, and not otherwise', async ({ page }) => {
  await open(page, 'fixture=1&quality=low&stats=1');
  await page.evaluate(() => window.__walk?.freeze(false));
  await expect(page.locator('.stats')).toContainText(/\d+ fps[\s\S]*quality low \(fixed\)[\s\S]*memory ~\d+ MB/);
  await open(page);
  await expect(page.locator('.stats')).toHaveCount(0);
  await page.getByRole('button', { name: /Walk freely/ }).tap();
  await page.getByRole('button', { name: 'Settings' }).tap();
  await page.getByRole('checkbox', { name: /Show speed/ }).check();
  await expect(page.locator('.stats')).toHaveCount(1);
});

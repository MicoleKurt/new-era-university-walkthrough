import { advance, expect, open, startWalking, state, test } from './helpers';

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

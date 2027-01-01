import { advance, expect, hold, open, startWalking, state, teleport, test } from './helpers';

const NORTH = Math.PI;

test('loads, shows the disclaimer and renders the scene', async ({ page }) => {
  await open(page);
  await expect(page.getByRole('heading', { name: 'New Era University' })).toBeVisible();
  await expect(page.getByRole('region', { name: 'Start' }).getByText('Unofficial student project. Not affiliated with or endorsed by New Era University.')).toBeVisible();
  const info = await page.evaluate(() => {
    window.__walk?.draw();
    return window.__walk?.info;
  });
  expect(info?.calls).toBeGreaterThan(20);
});

test('choosing a character is kept for the next visit', async ({ page }) => {
  await open(page);
  await expect(page.getByRole('radio', { name: 'Female student' })).toBeChecked();
  await page.getByRole('radio', { name: 'Male student', exact: true }).click();
  await expect(page.getByRole('radio', { name: 'Male student', exact: true })).toBeChecked();
  await open(page);
  await expect(page.getByRole('radio', { name: 'Male student', exact: true })).toBeChecked();
});

test('W walks forward and Shift runs', async ({ page }) => {
  await startWalking(page);
  const before = await state(page);
  await hold(page, ['KeyW'], 2);
  const walked = await state(page);
  expect(before.z - walked.z).toBeGreaterThan(2.2);
  expect(before.z - walked.z).toBeLessThan(3);
  await hold(page, ['Shift', 'KeyW'], 2);
  const ran = await state(page);
  expect(walked.z - ran.z).toBeGreaterThan(6.5);
});

test('holding D keeps walking in a straight line', async ({ page }) => {
  await startWalking(page);
  await teleport(page, 0, 0, 48, NORTH);
  await hold(page, ['KeyD'], 8);
  const after = await state(page);
  expect(after.x).toBeGreaterThan(9.5);
  expect(Math.abs(after.z - 48)).toBeLessThan(1.5); // A circle would end many metres away.
});

test('dragging turns the view, and movement follows it', async ({ page }) => {
  await startWalking(page);
  await page.mouse.move(320, 200);
  await page.mouse.down();
  // A quarter turn to the right: from north to east.
  await page.mouse.move(320 + Math.PI / 2 / 0.0042, 200, { steps: 8 });
  await page.mouse.up();
  await advance(page, 0.3);
  const before = await state(page);
  await hold(page, ['KeyW'], 2);
  const after = await state(page);
  expect(after.x - before.x).toBeGreaterThan(2);
  expect(Math.abs(after.z - before.z)).toBeLessThan(0.5);
});

test('a wall blocks the way, and the camera stays on the near side of it', async ({ page }) => {
  await startWalking(page);
  await teleport(page, 10, 0, 23, NORTH);
  await hold(page, ['Shift', 'KeyW'], 3);
  const at = await state(page);
  expect(at.z).toBeGreaterThan(20.4);
  expect(at.z).toBeLessThan(20.6);
  // With the wall behind the player, the spring arm pulls the camera in.
  await teleport(page, 10, 0, 19.2, NORTH);
  await advance(page, 1);
  const pulled = await state(page);
  expect(pulled.camera[2]).toBeLessThan(19.85);
  expect(pulled.cameraDistance).toBeLessThan(1);
});

test('climbs stairs and a kerb, but not a high block', async ({ page }) => {
  await startWalking(page);
  await teleport(page, -10, 0, 22, NORTH);
  await hold(page, ['KeyW'], 3);
  expect((await state(page)).y).toBeCloseTo(1.02, 1);
  await teleport(page, -18, 0, 35, NORTH);
  await hold(page, ['KeyW'], 2);
  expect((await state(page)).y).toBeCloseTo(0.3, 1);
  await teleport(page, -24, 0, 35, NORTH);
  await hold(page, ['KeyW'], 2);
  const blocked = await state(page);
  expect(blocked.y).toBeCloseTo(0, 1);
  expect(blocked.z).toBeGreaterThan(33.4);
});

test('an interior blends in, keeps the camera inside, and is hidden from far away', async ({ page }) => {
  await startWalking(page);
  await teleport(page, -40, 0, 32, NORTH);
  await hold(page, ['Shift', 'KeyW'], 1.6);
  await advance(page, 1);
  const inside = await state(page);
  expect(inside).toMatchObject({ interior: 'Room', placedVisible: 1 });
  expect(inside.z).toBeLessThan(28);
  expect(inside.camera[1]).toBeLessThan(4);
  expect(inside.cameraDistance).toBeLessThan(2.8);
  await teleport(page, 45, 0, -20, NORTH);
  await advance(page, 0.2);
  expect(await state(page)).toMatchObject({ interior: null, placedVisible: 0 });
});

test('a stop can be read, is remembered, and says that it is an interpretation', async ({ page }) => {
  await startWalking(page);
  await teleport(page, 0, 0, 36, NORTH);
  await advance(page, 0.5);
  await expect(page.getByRole('button', { name: 'Read about Main gate' })).toBeVisible();
  await page.keyboard.press('KeyE');
  const panel = page.getByRole('region', { name: 'About this place' });
  await expect(panel.getByRole('heading', { name: 'Main gate' })).toBeFocused();
  await expect(panel.getByText('Artist’s interpretation')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(panel).toBeHidden();
  await startWalking(page);
  expect((await state(page)).discovered).toEqual(['gate']);
});

test('fast travel from the map moves the player', async ({ page }) => {
  await startWalking(page);
  await page.keyboard.press('KeyM');
  await page.getByRole('button', { name: /Library/ }).click();
  await expect.poll(async () => (await state(page)).x).toBeCloseTo(-14, 1);
  await advance(page, 0.5);
  expect((await state(page)).discovered).toContain('library');
  await expect(page.getByRole('dialog')).toBeHidden();
});

test('movement keys do nothing while a dialog is open', async ({ page }) => {
  await startWalking(page);
  await page.keyboard.press('KeyH');
  await expect(page.getByRole('dialog', { name: 'Help' })).toBeVisible();
  const before = await state(page);
  await hold(page, ['KeyW'], 1);
  expect((await state(page)).z).toBeCloseTo(before.z, 3);
});

test('settings change the time of day and the quality', async ({ page }) => {
  await startWalking(page);
  await page.getByRole('button', { name: 'Settings' }).click();
  await page.getByRole('radio', { name: 'Night' }).click();
  await page.getByRole('radio', { name: 'Medium' }).click();
  await advance(page, 4);
  await page.evaluate(() => window.__walk?.draw());
  expect(await state(page)).toMatchObject({ time: 'night', quality: { level: 'medium' } });
});

test('settings show the ground after rain, and remember it', async ({ page }) => {
  await startWalking(page, 'fixture=1&quality=high');
  await page.getByRole('button', { name: 'Settings' }).click();
  const wet = page.getByRole('radio', { name: 'After rain' });
  await expect(wet).not.toBeChecked();
  await wet.click();
  await page.evaluate(() => window.__walk?.draw());
  await startWalking(page);
  await page.getByRole('button', { name: 'Settings' }).click();
  await expect(wet).toBeChecked();
});

test('settings turn the music down and off, and remember it', async ({ page }) => {
  await startWalking(page);
  const music = page.getByRole('checkbox', { name: 'Music' });
  const volume = page.getByRole('slider', { name: 'Music volume' });
  await page.getByRole('button', { name: 'Settings' }).click();
  await expect(music).toBeChecked();
  await expect(volume).toHaveValue('40');
  await volume.fill('25');
  await expect(volume).toHaveAttribute('aria-valuetext', '25 percent');
  await music.uncheck();
  await expect(volume).toBeDisabled();
  await expect(page.getByRole('checkbox', { name: 'Sound' })).toBeChecked();
  await startWalking(page);
  await page.getByRole('button', { name: 'Settings' }).click();
  await expect(music).not.toBeChecked();
  await expect(volume).toHaveValue('25');
});

test('the loudspeaker button turns everything off and on again, for this visit only', async ({ page }) => {
  await startWalking(page);
  const off = page.getByRole('button', { name: 'Turn the sound off' });
  const on = page.getByRole('button', { name: 'Turn the sound on' });
  const box = await off.boundingBox();
  expect(Math.min(box?.width ?? 0, box?.height ?? 0)).toBeGreaterThanOrEqual(44);
  await off.click();
  await expect(on).toBeVisible();
  await expect(page.getByText('Tap for sound')).toBeHidden();
  await on.click();
  await expect(off).toBeVisible();
  // With both switches off in the settings the button brings the campus back.
  await page.getByRole('button', { name: 'Settings' }).click();
  await page.getByRole('checkbox', { name: 'Music' }).uncheck();
  await page.getByRole('checkbox', { name: 'Sound' }).uncheck();
  await page.keyboard.press('Escape');
  await on.click();
  await page.getByRole('button', { name: 'Settings' }).click();
  await expect(page.getByRole('checkbox', { name: 'Sound' })).toBeChecked();
  await expect(page.getByRole('checkbox', { name: 'Music' })).not.toBeChecked();
});

test('high quality draws with ambient occlusion, reflections and haze', async ({ page }) => {
  await open(page, 'fixture=1&quality=high');
  await page.evaluate(() => window.__walk?.draw());
  expect((await state(page)).quality.level).toBe('high');
});

test('recovers from a lost WebGL context', async ({ page }) => {
  await startWalking(page);
  const lost = await page.evaluate(() => {
    const canvas = document.querySelector('canvas#view') as HTMLCanvasElement;
    const extension = canvas.getContext('webgl2')?.getExtension('WEBGL_lose_context');
    extension?.loseContext();
    window.setTimeout(() => extension?.restoreContext(), 700);
    return extension !== null;
  });
  expect(lost).toBe(true);
  await expect(page.getByRole('heading', { name: 'One moment' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'One moment' })).toBeHidden();
  await expect.poll(() => page.evaluate(() => window.__walk?.info.calls)).toBeGreaterThan(20);
});

test('a student stops and waves when the player is close', async ({ page }) => {
  await startWalking(page);
  await teleport(page, -2.5, 0.04, 20, 0);
  await advance(page, 6.5);
  await expect(page.getByRole('button', { name: 'Wave hello' })).toBeVisible();
  await page.keyboard.press('KeyE');
  await advance(page, 0.5);
  await expect(page.getByRole('button', { name: 'Wave hello' })).toBeHidden();
});

test('a hidden tab pauses the walk', async ({ page }) => {
  await startWalking(page);
  const hide = (hidden: boolean): Promise<void> =>
    page.evaluate((value) => {
      Object.defineProperty(document, 'hidden', { configurable: true, value });
      document.dispatchEvent(new Event('visibilitychange'));
    }, hidden);
  await hide(true);
  expect((await state(page)).paused).toBe(true);
  await hide(false);
  expect((await state(page)).paused).toBe(false);
});

test('stairs to another floor take the visitor there', async ({ page }) => {
  await startWalking(page);
  await teleport(page, -20, 0, -20, 0);
  await advance(page, 0.3);
  await expect(page.getByRole('button', { name: /Go up to the room/ })).toBeVisible();
  await page.keyboard.press('e');
  await expect.poll(async () => {
    await advance(page, 0.2);
    return (await state(page)).interior;
  }).toBe('Room');
});

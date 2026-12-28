import { expect, test } from '@playwright/test';

test('missing assets show a clear error with a way to retry', async ({ page }) => {
  await page.goto('./'); // The e2e build holds no real assets.
  await expect(page.getByRole('heading', { name: 'The campus could not load' })).toBeVisible();
  await expect(page.getByText('campus.json is missing')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Try again' })).toBeVisible();
});

test('a model that arrives damaged is named', async ({ page }) => {
  await page.route('**/packed/props.*', (route) => route.fulfill({ contentType: 'model/gltf-binary', body: 'not a model at all' }));
  await page.goto('./?fixture=1');
  await expect(page.getByText('props.glb did not arrive complete')).toBeVisible({ timeout: 30_000 });
});

test('a browser without WebGL gets an explanation', async ({ page }) => {
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = () => null;
  });
  await page.goto('./?fixture=1');
  await expect(page.getByRole('heading', { name: 'This browser cannot show 3D' })).toBeVisible();
});

test('a page from before a new version gets the new one by itself', async ({ page }) => {
  // The files of the old version are gone.
  let missing = 0;
  await page.route('**/packed/props.*', (route) => (missing++ === 0 ? route.fulfill({ status: 404, contentType: 'text/html', body: 'Not found' }) : route.continue()));
  await page.goto('./?fixture=1&quality=low');
  await page.waitForFunction(() => window.__walk !== undefined, null, { timeout: 60_000 });
  expect(missing).toBe(2);
});

test('a page whose files stay missing says so and does not load itself for ever', async ({ page }) => {
  await page.route('**/packed/props.*', (route) => route.fulfill({ status: 404, contentType: 'text/html', body: 'Not found' }));
  await page.goto('./?fixture=1');
  await expect(page.getByText('props.glb is missing')).toBeVisible({ timeout: 60_000 });
});

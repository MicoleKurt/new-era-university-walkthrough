import { expect, test } from '@playwright/test';

test('missing assets show a clear error with a way to retry', async ({ page }) => {
  await page.goto('./'); // The e2e build holds no real assets.
  await expect(page.getByRole('heading', { name: 'The campus could not load' })).toBeVisible();
  await expect(page.getByText('campus.json is missing')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Try again' })).toBeVisible();
});

test('a damaged model is named', async ({ page }) => {
  await page.route('**/props.glb', (route) => route.fulfill({ contentType: 'model/gltf-binary', body: 'not a model at all' }));
  await page.goto('./?fixture=1');
  await expect(page.getByText('props.glb is not a 3D model')).toBeVisible({ timeout: 30_000 });
});

test('a browser without WebGL gets an explanation', async ({ page }) => {
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = () => null;
  });
  await page.goto('./?fixture=1');
  await expect(page.getByRole('heading', { name: 'This browser cannot show 3D' })).toBeVisible();
});

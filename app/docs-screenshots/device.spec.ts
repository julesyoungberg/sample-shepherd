import { test } from '@playwright/test';

const images = '../docs/app/images';

// A plain browser shows the recorded listing (src/lib/fixtures/device-listing.jsonl). Making the
// recorded plan first marks its used and deleted files on the map.
test('device', async ({ page }) => {
  await page.goto('/plan');
  await page.getByLabel('Export folder').fill('~/sample-shepherd/renders/digitakt');
  await page.getByRole('button', { name: 'Make plan' }).click();
  await page.getByRole('link', { name: 'See it on the Device screen' }).click();
  await page.getByRole('region', { name: '+Drive map' }).waitFor();
  await page.screenshot({ path: `${images}/device.png`, fullPage: true });
});

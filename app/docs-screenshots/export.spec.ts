import { test } from '@playwright/test';

const images = '../docs/app/images';

// A plain browser shows the recorded check (src/lib/fixtures/export-check.jsonl).
test('export', async ({ page }) => {
  await page.goto('/export');
  await page.getByLabel('Render folder').fill('~/sample-shepherd/renders/digitakt');
  await page.getByLabel('Profile').fill('digitakt_2_50_4');
  await page.getByRole('button', { name: 'Check' }).click();
  await page.locator('tbody tr').first().waitFor();
  await page.screenshot({ path: `${images}/export.png`, fullPage: true });
});

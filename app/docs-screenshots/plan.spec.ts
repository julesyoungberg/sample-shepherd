import { test } from '@playwright/test';

const images = '../docs/app/images';

// A plain browser shows the recorded plan (src/lib/fixtures/plan.jsonl).
test('plan', async ({ page }) => {
  await page.goto('/plan');
  await page.getByLabel('Export folder').fill('~/sample-shepherd/renders/digitakt');
  await page.getByRole('button', { name: 'Make plan' }).click();
  await page.locator('tbody tr').first().waitFor();
  await page.screenshot({ path: `${images}/plan.png`, fullPage: true });
});

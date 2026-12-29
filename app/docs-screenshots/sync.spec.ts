import { test } from '@playwright/test';

const images = '../docs/app/images';

// A plain browser shows the recorded run (src/lib/fixtures/sync.jsonl), stopped after 5 of 12 uploads.
test('sync', async ({ page }) => {
  await page.goto('/sync');
  await page.getByRole('progressbar').waitFor();
  await page.screenshot({ path: `${images}/sync.png`, fullPage: true });
});

import { test } from '@playwright/test';

const images = '../docs/app/images';

// A plain browser shows the recorded check (src/lib/fixtures/tools.jsonl): elektroid-cli found, Fourier missing.
test('setup', async ({ page }) => {
  await page.goto('/setup');
  await page.getByText('1 tool missing').waitFor();
  await page.screenshot({ path: `${images}/setup.png`, fullPage: true });
});

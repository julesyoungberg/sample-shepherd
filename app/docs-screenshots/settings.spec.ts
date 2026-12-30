import { test } from '@playwright/test';

const images = '../docs/app/images';

// A plain browser shows the recorded config (src/lib/fixtures/config-show.jsonl).
test('settings', async ({ page }) => {
  await page.goto('/settings');
  await page.getByText('Work folder').waitFor();
  await page.screenshot({ path: `${images}/settings.png`, fullPage: true });
});

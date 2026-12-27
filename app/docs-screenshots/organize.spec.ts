import { test } from '@playwright/test';

const images = '../docs/app/images';

// A plain browser shows the recorded dry run and comparison (src/lib/fixtures/organize-*.jsonl).
test('organize', async ({ page }) => {
  await page.goto('/organize');
  await page.getByRole('button', { name: 'Dry run' }).click();
  await page.getByText('Dry run finished. Nothing was written.').waitFor();
  await page.getByLabel('Old master').fill('~/sample-work/master-before');
  await page.getByLabel('New master').fill('~/sample-work/master');
  await page.getByRole('button', { name: 'Compare' }).click();
  await page.getByRole('table', { name: 'Changes' }).waitFor();
  await page.screenshot({ path: `${images}/organize.png`, fullPage: true });
});

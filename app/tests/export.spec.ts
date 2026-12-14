import { expect, test } from '@playwright/test';

// The fixture (src/lib/fixtures/export-check.jsonl) is a recorded `export check --json` run
// on a Digitakt II render with 9 issues, sent in folder-walk order. In a browser, Check shows it.
test('the export check runs on the picked folder and lists every issue, sorted by path', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/export');
  const rows = page.locator('tbody tr');
  await expect(rows).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Check' })).toBeDisabled();
  await page.getByLabel('Render folder').fill('/exports/digitakt');
  await page.getByLabel('Profile').fill('digitakt_2_50');
  await page.getByRole('button', { name: 'Check' }).click();
  await expect(rows).toHaveCount(9);
  await expect(page.getByText('59 files in 5 folders, 9 issues')).toBeVisible();
  await expect(rows.first()).toContainText('01_KICKS/Acoustic');
  await expect(rows.first()).toContainText('52 files, profile allows 50');
  await expect(rows.last()).toContainText('not a readable WAV');
  await page.reload();
  await expect(page.getByLabel('Render folder')).toHaveValue('/exports/digitakt');
  await expect(page.getByLabel('Profile')).toHaveValue('digitakt_2_50');
  expect(errors).toEqual([]);
});

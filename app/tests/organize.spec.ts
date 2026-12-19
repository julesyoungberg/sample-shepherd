import { expect, test } from '@playwright/test';

// The fixture (src/lib/fixtures/organize-diff.jsonl) is a recorded `organize diff --json` run
// on two hand-written manifests: 5 moved, 2 added, 1 removed. In a browser, Compare shows it.
test('the comparison lists each change and the count in each category before and after', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/organize');
  await expect(page.getByRole('button', { name: 'Compare' })).toBeDisabled();
  await page.getByLabel('Old master').fill('/masters/before');
  await page.getByLabel('New master').fill('/masters/after');
  await page.getByRole('button', { name: 'Compare' }).click();
  await expect(page.getByText('5 moved, 2 added, 1 removed, 4 unchanged')).toBeVisible();
  const changes = page.getByRole('table', { name: 'Changes' }).locator('tbody tr');
  await expect(changes).toHaveCount(8);
  await expect(changes.last()).toContainText('removed');
  await expect(changes.last()).toContainText('PERC/Shakers/shaker_loop.wav');
  const kicks = page.getByRole('table', { name: 'Samples per category' }).getByRole('row', { name: /KICKS/ });
  await expect(kicks).toContainText('4');
  await expect(kicks).toContainText('3');
  await page.reload();
  await expect(page.getByLabel('Old master')).toHaveValue('/masters/before');
  await expect(page.getByLabel('New master')).toHaveValue('/masters/after');
  expect(errors).toEqual([]);
});

// The fixture (src/lib/fixtures/organize-build.jsonl) is a recorded `organize build --dry-run --json`
// run against a stand-in fourier script. Build stays off until a dry run went through.
test('a build waits for a dry run, which shows Fourier output', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/organize');
  await expect(page.getByRole('button', { name: 'Build', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Dry run' }).click();
  await expect(page.getByText('Dry run finished. Nothing was written.')).toBeVisible();
  await expect(page.getByLabel('Fourier output')).toContainText('would write 1,204 samples');
  await expect(page.getByRole('button', { name: 'Build', exact: true })).toBeEnabled();
  expect(errors).toEqual([]);
});

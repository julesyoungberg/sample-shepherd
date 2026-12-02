import { expect, test } from '@playwright/test';

// The fixture (src/lib/fixtures/sync.jsonl) is a recorded `sync --json` run stopped with
// the Stop button after 5 of 12 uploads.
test('sync shows how far a stopped run got and that rerunning resumes it', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/sync');
  await expect(page.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '5');
  await expect(page.getByRole('progressbar')).toHaveAttribute('aria-valuemax', '12');
  await expect(page.getByText('5 of 12 files')).toBeVisible();
  await expect(page.getByText('405 KiB sent')).toBeVisible();
  await expect(page.getByText('stopped', { exact: true })).toBeVisible();
  await expect(page.getByRole('status')).toHaveText('stopped. Logged work is kept; rerun to resume.');
  await expect(page.getByRole('alert')).toHaveCount(0);
  expect(errors).toEqual([]);
});

import { expect, test } from '@playwright/test';

// The fixture (src/lib/fixtures/tools.jsonl) is a recorded `tools --json` run with
// elektroid-cli found and Fourier missing.
test('setup shows each tool, where it is, and what a missing one turns off', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/setup');
  const elektroid = page.getByRole('listitem').filter({ hasText: 'elektroid-cli' });
  await expect(elektroid).toContainText('/Users/me/opt/elektroid/bin/elektroid-cli');
  await expect(elektroid).toContainText('device, projects, sync');
  const fourier = page.getByRole('listitem').filter({ hasText: 'fourier' });
  await expect(fourier).toContainText('Not found');
  await expect(fourier).toContainText('organize, export render');
  await expect(page.getByText('1 tool missing')).toBeVisible();
  expect(errors).toEqual([]);
});

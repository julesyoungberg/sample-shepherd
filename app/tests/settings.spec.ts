import { expect, test } from '@playwright/test';

// The fixture (src/lib/fixtures/config-show.jsonl) is a recorded `config show --json` run.
test('settings shows the config paths and keeps the picked theme', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/settings');
  await expect(page.getByText('/Users/me/sample-work', { exact: true })).toBeVisible();
  await expect(page.getByText('/factory, /projects')).toBeVisible();
  await expect(page.getByText('edit /Users/me/.config/sample-shepherd/config.toml')).toBeVisible();

  await page.getByRole('button', { name: 'Paper' }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await page.goto('/library');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await page.goto('/settings');
  await expect(page.getByRole('button', { name: 'Paper' })).toHaveAttribute('aria-pressed', 'true');
  await page.getByRole('button', { name: 'Console' }).click();
  await expect(page.locator('html')).not.toHaveAttribute('data-theme', 'light');
  expect(errors).toEqual([]);
});

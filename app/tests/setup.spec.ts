import { expect, test, type Page } from '@playwright/test';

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

// In the desktop window the screen asks the Tauri shell to run `tools`. Stand in for its invoke.
const shell = (page: Page, answer: { stream?: string; reject?: string }) =>
  page.addInitScript((a) => {
    const invoke = async () => (a.reject ? Promise.reject(a.reject) : a.stream);
    (window as any).__TAURI__ = { core: { invoke } };
  }, answer);
const stream = (...events: object[]) => events.map((e) => JSON.stringify({ v: 1, ...e })).join('\n') + '\n';

test('in the desktop window the tools come from the CLI', async ({ page }) => {
  await shell(page, {
    stream: stream(
      { type: 'row', kind: 'tool', name: 'fourier', found: true, path: '/opt/fourier/bin/fourier', version: '0.4.1', enables: ['organize'] },
      { type: 'result', ok: true, exit: 0, summary: { missing: [] } },
    ),
  });
  await page.goto('/setup');
  await expect(page.getByRole('listitem')).toHaveCount(1);
  await expect(page.getByRole('listitem')).toContainText('/opt/fourier/bin/fourier');
  await expect(page.getByText('every tool found')).toBeVisible();
});

test("the CLI's error shows on the screen", async ({ page }) => {
  await shell(page, { reject: "couldn't run sample-shepherd: not found" });
  await page.goto('/setup');
  await expect(page.getByRole('alert')).toHaveText("couldn't run sample-shepherd: not found");
});

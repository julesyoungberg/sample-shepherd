import { expect, test, type Page } from '@playwright/test';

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

// In the desktop window the screen runs the Plan screen's last plan through the Tauri shell.
// Stand in for its invoke: `sync_deletes` answers with the plan's deletes, `sync` streams one
// progress event and then waits for Stop (`cancel`), or ends with `end` when given.
const shell = (page: Page, a: { deletes: number | string; end?: object }) =>
  page.addInitScript((a) => {
    const w = window as any;
    w.syncCalls = [];
    localStorage.setItem('plan.used', '/backups/used.csv');
    let stopSync = (_: unknown) => {};
    const line = (e: object) => JSON.stringify({ v: 1, ...e }) + '\n';
    const invoke = async (cmd: string, args?: any) => {
      if (cmd === 'sync_deletes') return typeof a.deletes === 'string' ? Promise.reject(a.deletes) : a.deletes;
      if (cmd === 'cancel') return stopSync(null), false;
      if (cmd !== 'sync') return line({ type: 'result', ok: true, exit: 0, summary: {} });
      const { onEvent, ...rest } = args;
      w.syncCalls.push(rest);
      const progress = { type: 'progress', done: 1, total: 3, bytes: 2048, eta_s: 20 };
      onEvent.onmessage(line(progress));
      if (a.end) return line(progress) + line(a.end);
      await new Promise((r) => (stopSync = r));
      return line(progress) + line({ type: 'error', code: 'stopped', msg: 'stopped. Logged work is kept; rerun to resume.', exit: 130 });
    };
    w.__TAURI__ = { core: { invoke, Channel: class { onmessage = () => {}; } } };
  }, a);

test('with no plan yet the screen sends you to the Plan screen', async ({ page }) => {
  await shell(page, { deletes: 'make a plan on the Plan screen first' });
  await page.goto('/sync');
  await expect(page.getByRole('status')).toHaveText('make a plan on the Plan screen first: Plan screen.');
  await expect(page.getByRole('button', { name: 'Sync' })).toHaveCount(0);
});

test('deletes go ahead only with their count typed back, and Stop stops the run', async ({ page }) => {
  await shell(page, { deletes: 2 });
  await page.goto('/sync');
  await expect(page.getByText('ready', { exact: true })).toBeVisible();
  await page.getByLabel('Deletes to confirm').fill('2');
  await page.getByRole('button', { name: 'Sync' }).click();
  await expect(page.getByText('1 of 3 files')).toBeVisible();
  await page.getByRole('button', { name: 'Stop' }).click();
  await expect(page.getByRole('status')).toHaveText('stopped. Logged work is kept; rerun to resume.');
  await expect(page.getByRole('button', { name: 'Sync again' })).toBeVisible();
  expect(await page.evaluate(() => (window as any).syncCalls)).toEqual([{ used: '/backups/used.csv', deletes: 2 }]);
});

test('with nothing typed the plan only uploads, and the summary shows at the end', async ({ page }) => {
  await shell(page, {
    deletes: 2,
    end: { type: 'result', ok: true, exit: 0, summary: { uploaded: 3, deleted: 0, skipped: 0, refused: 0, failed: 0, already_done: 0, log: '/data/plan-log.csv' } },
  });
  await page.goto('/sync');
  await page.getByRole('button', { name: 'Sync' }).click();
  await expect(page.getByText('done', { exact: true })).toBeVisible();
  await expect(page.getByText('/data/plan-log.csv')).toBeVisible();
  expect(await page.evaluate(() => (window as any).syncCalls)).toEqual([{ used: '/backups/used.csv', deletes: null }]);
});

test('leaving the screen mid-run and coming back still shows the run and its Stop', async ({ page }) => {
  await shell(page, { deletes: 0 });
  await page.goto('/sync');
  await page.getByRole('button', { name: 'Sync' }).click();
  await expect(page.getByText('1 of 3 files')).toBeVisible();
  // A link click, so the app navigates in place, as in the desktop window.
  await page.evaluate(() => document.body.insertAdjacentHTML('beforeend', '<a href="/setup">away</a>'));
  await page.getByRole('link', { name: 'away' }).click();
  await expect(page).toHaveURL(/\/setup$/);
  await page.goBack();
  await expect(page.getByText('running', { exact: true })).toBeVisible();
  await expect(page.getByText('1 of 3 files')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Sync' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Stop' }).click();
  await expect(page.getByRole('status')).toHaveText('stopped. Logged work is kept; rerun to resume.');
});

test('a delete count that is not a number is refused, not run as upload only', async ({ page }) => {
  await shell(page, { deletes: 2 });
  await page.goto('/sync');
  await page.getByLabel('Deletes to confirm').fill('2x');
  await page.getByRole('button', { name: 'Sync' }).click();
  await expect(page.getByRole('alert')).toHaveText('Type the number of deletes as digits, or leave it empty to only upload.');
  expect(await page.evaluate(() => (window as any).syncCalls)).toEqual([]);
});

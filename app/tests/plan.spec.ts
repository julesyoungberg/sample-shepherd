import { expect, test, type Locator, type Page } from '@playwright/test';

// The fixture (src/lib/fixtures/plan.jsonl) is a recorded `plan-edit --json` run: a plan with
// 15 rows (5 uploads, 3 deletes, 3 already on the device, 2 used, 1 protected, 1 missing),
// after `--exclude 8` turned one delete off. In a browser, Make plan shows it.
const rows = (page: Page) => page.locator('tbody tr');
// Makes the plan from the form, as a user would.
const makePlan = async (page: Page) => {
  await page.goto('/plan');
  await page.getByLabel('Export folder').fill('/exports/digitakt');
  await page.getByRole('button', { name: 'Make plan' }).click();
};
const box = async (l: Locator) => {
  const b = await l.boundingBox();
  if (!b) throw new Error(`${l} isn't drawn`);
  return b;
};

test('no plan until an export folder is picked, and the folders are kept for next time', async ({ page }) => {
  await page.goto('/plan');
  await expect(rows(page)).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Make plan' })).toBeDisabled();
  await page.getByLabel('Export folder').fill('/exports/digitakt');
  await page.getByLabel('Used samples CSV').fill('/backups/used.csv');
  await page.getByRole('button', { name: 'Make plan' }).click();
  await expect(rows(page)).toHaveCount(15);
  await page.reload();
  await expect(page.getByLabel('Export folder')).toHaveValue('/exports/digitakt');
  await expect(page.getByLabel('Used samples CSV')).toHaveValue('/backups/used.csv');
});

test('the plan lists every row with its totals', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await makePlan(page);
  await expect(rows(page)).toHaveCount(15);
  await expect(page.getByText('upload 5 files (405 KiB) into 5 folders, delete 2 (186 KiB), 1 excluded, about 33 s')).toBeVisible();
  const excluded = rows(page).filter({ hasText: 'HH_CL_OLD' });
  await expect(excluded).toContainText('excluded-delete');
  const used = rows(page).filter({ hasText: 'HH_OP_VINTAGE' });
  await expect(used).toContainText('same content hash as a sample a project uses');
  expect(errors).toEqual([]);
});

test('the flow sizes each action by bytes and filters on click', async ({ page }) => {
  await makePlan(page);
  const flow = page.getByRole('region', { name: 'Flow' });
  const band = (name: RegExp) => box(flow.getByRole('button', { name }));
  // Both flows share one scale: the export's 623,000 bytes, the larger of the two.
  const [all, upload, skip, del, used] = await Promise.all([
    box(flow.getByRole('group', { name: 'Export to device' })),
    band(/^upload/), band(/^skip-exists/), band(/^delete/), band(/^keep-used/)
  ]);
  expect(upload.width / all.width).toBeCloseTo(415000 / 623000, 2);
  expect(skip.width / all.width).toBeCloseTo(208000 / 623000, 2);
  expect(del.width / all.width).toBeCloseTo(190000 / 623000, 2);
  expect(used.width / all.width).toBeCloseTo(300000 / 623000, 2);
  // A missing file has no bytes, so it has no band; it's still in the list.
  await expect(flow.getByRole('button', { name: /^skip-missing/ })).toHaveCount(0);

  await flow.getByRole('button', { name: /^keep-used/ }).click();
  await expect(rows(page)).toHaveCount(2);
  await flow.getByRole('button', { name: /^keep-used/ }).click();
  await expect(rows(page)).toHaveCount(15);
});

test('in the desktop window, Choose fills each field from the native picker', async ({ page }) => {
  // Stands in for Tauri's dialog plugin; it records what each picker was asked for.
  await page.addInitScript(() => {
    const asked: unknown[] = [];
    Object.assign(globalThis, { asked, __TAURI__: { dialog: { open: async (o: { directory: boolean }) => (asked.push(o), o.directory ? '/exports/picked' : '/backups/picked.csv') } } });
  });
  await page.goto('/plan');
  await page.getByRole('button', { name: 'Choose export folder' }).click();
  await expect(page.getByRole('textbox', { name: 'Export folder' })).toHaveValue('/exports/picked');
  await page.getByRole('textbox', { name: 'Used samples CSV' }).fill('/backups/old.csv');
  await page.getByRole('button', { name: 'Choose used samples CSV' }).click();
  await expect(page.getByRole('textbox', { name: 'Used samples CSV' })).toHaveValue('/backups/picked.csv');
  // The second picker opens where the field already pointed, and only offers CSVs.
  expect(await page.evaluate(() => (globalThis as unknown as { asked: unknown[] }).asked)).toEqual([
    { directory: true, title: 'Choose the export folder' },
    { directory: false, title: 'Choose the used samples CSV', defaultPath: '/backups/old.csv', filters: [{ name: 'CSV', extensions: ['csv'] }] }
  ]);
});

test('a cancelled picker leaves the typed path, and a browser has no Choose buttons', async ({ page }) => {
  await page.goto('/plan');
  await expect(page.getByRole('button', { name: /^Choose/ })).toHaveCount(0);
  await page.addInitScript(() => Object.assign(globalThis, { __TAURI__: { dialog: { open: async () => null } } }));
  await page.reload();
  await page.getByRole('textbox', { name: 'Export folder' }).fill('/exports/typed');
  await page.getByRole('button', { name: 'Choose export folder' }).click();
  await expect(page.getByRole('textbox', { name: 'Export folder' })).toHaveValue('/exports/typed');
});

// In the desktop window: a mocked shell whose `plan` answers with a small plan (an upload, a
// delete turned off, a sample a project uses) and whose `plan-edit` turns the delete on or off.
const shell = (page: Page, edit: { fails?: string }) =>
  page.addInitScript((fails) => {
    const w = window as any;
    w.editCalls = [];
    const line = (e: object) => JSON.stringify({ v: 1, ...e }) + '\n';
    const row = (id: number, action: string, name: string) =>
      line({ type: 'row', kind: 'plan', id, action, device_path: `/04_HATS/${name}`, local_path: '', size: 30000, reason: '', hash: '' });
    const plan = (deleted: boolean) =>
      row(1, 'upload', 'HH_NEW') + row(2, deleted ? 'delete' : 'excluded-delete', 'HH_OLD') + row(3, 'keep-used', 'HH_USED') +
      line({ type: 'result', ok: true, exit: 0, summary: { upload: 1, upload_bytes: 30000, folders: 1, delete: deleted ? 1 : 0,
        delete_bytes: deleted ? 30000 : 0, excluded: deleted ? 0 : 1, est_seconds: 1 } });
    const invoke = async (cmd: string, args?: any) => {
      if (cmd === 'plan') return plan(false);
      if (cmd !== 'plan_edit') throw new Error(`unexpected ${cmd}`);
      w.editCalls.push(args);
      if (fails) return line({ type: 'error', code: 'user', msg: fails, exit: 2 });
      return plan(!args.exclude);
    };
    w.__TAURI__ = { core: { invoke, Channel: class { onmessage = () => {}; } } };
  }, edit.fails ?? '');

test('a row can be turned off and back on, and the totals follow', async ({ page }) => {
  await shell(page, {});
  await makePlan(page);
  const old = page.getByRole('checkbox', { name: 'Sync row 2' });
  await expect(old).not.toBeChecked();
  await expect(page.getByText('delete 0 (0 B), 1 excluded')).toBeVisible();
  // Only uploads and deletes can be turned off; a sample a project uses stays.
  await expect(page.getByRole('checkbox')).toHaveCount(2);

  await old.click();
  await expect(old).toBeChecked();
  await expect(rows(page).filter({ hasText: 'HH_OLD' })).not.toContainText('excluded');
  await expect(page.getByText('delete 1 (29 KiB), about 1 s')).toBeVisible();
  await old.click();
  await expect(old).not.toBeChecked();
  await expect(page.getByText('1 excluded')).toBeVisible();
  expect(await page.evaluate(() => (window as any).editCalls)).toEqual([{ id: 2, exclude: false }, { id: 2, exclude: true }]);
});

test('a failed edit says why and leaves the row as it was', async ({ page }) => {
  await shell(page, { fails: 'plan.csv: no row 2' });
  await makePlan(page);
  const old = page.getByRole('checkbox', { name: 'Sync row 2' });
  await old.click();
  await expect(page.getByRole('alert')).toHaveText('plan.csv: no row 2');
  await expect(old).not.toBeChecked();
});

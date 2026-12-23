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

// Each sample still in the new master links to the Library, filtered to its path there.
test('a change links to its sample in the Library', async ({ page }) => {
  await page.goto('/organize');
  await page.getByLabel('Old master').fill('/masters/before');
  await page.getByLabel('New master').fill('/masters/after');
  await page.getByRole('button', { name: 'Compare' }).click();
  const changes = page.getByRole('table', { name: 'Changes' }).locator('tbody tr');
  await expect(changes.last().getByRole('link')).toHaveCount(0); // removed: nothing to show
  await changes.first().getByRole('link', { name: 'PADS/Bright/pad_glass.wav' }).click();
  await expect(page).toHaveURL(/\/library\?q=PADS%2FBright%2Fpad_glass\.wav$/);
  await expect(page.getByLabel('Filter')).toHaveValue('PADS/Bright/pad_glass.wav');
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

// A stand-in shell whose organize_build waits for `finish` and then sends `stream`.
async function shell(page: import('@playwright/test').Page, stream: object[]) {
  await page.addInitScript((lines) => {
    const w = window as any;
    w.finishBuild = () => {};
    w.calls = [];
    const invoke = async (cmd: string, args: Record<string, unknown>) => {
      if (cmd !== 'organize_build') throw new Error(`unexpected ${cmd}`);
      w.calls.push({ dryRun: args.dryRun, stems: args.stems });
      await new Promise((r) => (w.finishBuild = r));
      return lines.map((l) => JSON.stringify(l)).join('\n') + '\n';
    };
    w.__TAURI__ = { core: { invoke, Channel: class { onmessage = () => {}; } } };
  }, stream);
}

test('a dry run Fourier fails leaves Build off and says why', async ({ page }) => {
  await shell(page, [
    { v: 1, type: 'start', cmd: 'organize build', dry_run: true },
    { v: 1, type: 'log', line: 'no sources configured' },
    { v: 1, type: 'result', ok: false, exit: 1, summary: {} },
  ]);
  await page.goto('/organize');
  await page.getByRole('button', { name: 'Dry run' }).click();
  await page.evaluate(() => (window as any).finishBuild());
  await expect(page.getByRole('alert')).toHaveText('Fourier failed (exit 1).');
  await expect(page.getByLabel('Fourier output')).toContainText('no sources configured');
  await expect(page.getByText('Dry run finished.')).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Build', exact: true })).toBeDisabled();
});

test('leaving the screen mid-run and coming back keeps both buttons off', async ({ page }) => {
  await shell(page, [{ v: 1, type: 'result', ok: true, exit: 0, summary: {} }]);
  await page.goto('/organize');
  await page.getByRole('button', { name: 'Dry run' }).click();
  // A link click, so the app navigates in place, as in the desktop window.
  await page.evaluate(() => document.body.insertAdjacentHTML('beforeend', '<a href="/setup">away</a>'));
  await page.getByRole('link', { name: 'away' }).click();
  await expect(page).toHaveURL(/\/setup$/);
  await page.goBack();
  await expect(page.getByRole('button', { name: 'Running dry run…' })).toBeDisabled();
  await expect(page.getByRole('button', { name: 'Build', exact: true })).toBeDisabled();
  await page.evaluate(() => (window as any).finishBuild());
  await expect(page.getByRole('button', { name: 'Build', exact: true })).toBeEnabled();
});

// A dry run only clears Build for the same choice of what to build.
test('ingested loops build with --stems, and switching needs a new dry run', async ({ page }) => {
  await shell(page, [{ v: 1, type: 'result', ok: true, exit: 0, summary: {} }]);
  await page.goto('/organize');
  await page.getByLabel('Ingested loops').check();
  await page.getByRole('button', { name: 'Dry run' }).click();
  await page.evaluate(() => (window as any).finishBuild());
  await expect(page.getByRole('button', { name: 'Build', exact: true })).toBeEnabled();
  expect(await page.evaluate(() => (window as any).calls)).toEqual([{ dryRun: true, stems: true }]);
  await page.getByLabel('Ingested loops').uncheck();
  await expect(page.getByRole('button', { name: 'Build', exact: true })).toBeDisabled();
  await page.getByLabel('Ingested loops').check();
  await page.getByRole('button', { name: 'Build', exact: true }).click();
  await page.evaluate(() => (window as any).finishBuild());
  expect(await page.evaluate(() => (window as any).calls)).toEqual([{ dryRun: true, stems: true }, { dryRun: false, stems: true }]);
});

// Stop asks the shell to stop organize_build (Fourier gets a Ctrl-C); the run ends with the
// CLI's stopped error, which isn't a failure, and Fourier's last lines say what it kept.
test('Stop stops the build and points at what Fourier kept', async ({ page }) => {
  await page.addInitScript(() => {
    const w = window as any;
    w.calls = [];
    let stopped = (_: unknown) => {};
    const line = (o: object) => JSON.stringify({ v: 1, ...o }) + '\n';
    const invoke = async (cmd: string, args: Record<string, unknown>) => {
      w.calls.push(cmd === 'cancel' ? `cancel ${args.command}` : cmd);
      if (cmd === 'cancel') return stopped(null), false;
      await new Promise((r) => (stopped = r));
      return line({ type: 'log', line: 'Stopped (Ctrl-C). The master is unchanged.' })
        + line({ type: 'error', code: 'stopped', msg: 'stopped. Logged work is kept; rerun to resume.', exit: 130 });
    };
    w.__TAURI__ = { core: { invoke, Channel: class { onmessage = () => {}; } } };
  });
  await page.goto('/organize');
  await expect(page.getByRole('button', { name: 'Stop' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Dry run' }).click();
  await page.getByRole('button', { name: 'Stop' }).click();
  await expect(page.getByRole('status')).toHaveText("Stopped. Fourier's last lines below say what it kept.");
  await expect(page.getByLabel('Fourier output')).toContainText('The master is unchanged.');
  await expect(page.getByRole('alert')).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Build', exact: true })).toBeDisabled();
  expect(await page.evaluate(() => (window as any).calls)).toEqual(['organize_build', 'cancel organize_build']);
});

// Past the grace period the shell kills the CLI: only the killed warning shows, not a failure.
test('a CLI killed after Stop shows only the killed warning', async ({ page }) => {
  await page.addInitScript(() => {
    let ended = (_: unknown) => {};
    const invoke = async (cmd: string) => {
      if (cmd === 'cancel') return true;
      await new Promise((r) => (ended = r));
      return '';
    };
    (window as any).end = () => ended(null);
    (window as any).__TAURI__ = { core: { invoke, Channel: class { onmessage = () => {}; } } };
  });
  await page.goto('/organize');
  await page.getByRole('button', { name: 'Dry run' }).click();
  await page.getByRole('button', { name: 'Stop' }).click();
  await expect(page.getByRole('alert')).toContainText("didn't stop within a minute");
  await page.evaluate(() => (window as any).end());
  await expect(page.getByRole('alert')).toHaveCount(1);
  await expect(page.getByRole('alert')).toContainText("didn't stop within a minute");
});

import { expect, test, type Locator, type Page } from '@playwright/test';

// The fixtures: src/lib/fixtures/device-listing.jsonl, a recorded `device listing --json` run
// on the fake device holding the plan fixture's device files plus three outside any synced
// folder; plan.jsonl, which the Plan screen's Make plan shows in a browser, marking 2 used
// samples and 2 deletes among them; and device-info.jsonl, a recorded `device info` run on that fake device with a 4 MiB +Drive.
const box = async (l: Locator) => {
  const b = await l.boundingBox();
  if (!b) throw new Error(`${l} isn't drawn`);
  return b;
};

test('the map draws every sample, grouped by folder and sized by bytes', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/device');
  await expect(page.getByText('12 files, 1.3 MiB')).toBeVisible();
  const map = page.getByRole('region', { name: '+Drive map' });
  await expect(map.getByRole('img')).toHaveCount(12);
  await expect(map.getByRole('group')).toHaveCount(6);

  // Bars share one scale: recorded (440,013 bytes) is the largest folder.
  const bar = (name: string) => box(map.getByRole('group', { name }).locator('[data-bar]'));
  const [kicks, recorded] = await Promise.all([bar('01_KICKS'), bar('recorded')]);
  expect(kicks.width / recorded.width).toBeCloseTo(413983 / 440013, 2);
  // Inside a bar, each cell's width is its bytes.
  const hats = map.getByRole('group', { name: '04_HATS' });
  const [all, vintage] = await Promise.all([box(hats.locator('[data-bar]')), box(hats.getByRole('img', { name: /HH_OP_VINTAGE/ }))]);
  expect(vintage.width / all.width).toBeCloseTo(210022 / 264028, 2);
  expect(errors).toEqual([]);
});

test('nothing is marked until a plan is made, then the plan marks the map', async ({ page }) => {
  await page.goto('/device');
  const map = page.getByRole('region', { name: '+Drive map' });
  await expect(map.getByRole('img')).toHaveCount(12);
  await expect(map.getByRole('img', { name: /used by a project|the plan deletes it/ })).toHaveCount(0);

  await page.getByRole('link', { name: 'Make a plan' }).click();
  await page.getByLabel('Export folder').fill('/exports/digitakt');
  await page.getByRole('button', { name: 'Make plan' }).click();
  await page.getByRole('link', { name: 'See it on the Device screen' }).click();
  await expect(map.getByRole('img', { name: /used by a project/ })).toHaveCount(2);
  await expect(map.getByRole('img', { name: /the plan deletes it/ })).toHaveCount(2);
  // An excluded delete stays on the device, so it isn't marked.
  await expect(map.getByRole('img', { name: '/04_HATS/Closed/HH_CL_OLD, 29 KiB' })).toBeVisible();
});

test("the space strip shows each folder's share of the drive and the free space", async ({ page }) => {
  await page.goto('/device');
  await expect(page.getByText('1.3 MiB used of 4.0 MiB, 2.7 MiB free')).toBeVisible();
  const strip = page.getByRole('img', { name: '+Drive space: 2.7 MiB free' });
  const [all, recorded] = await Promise.all([box(strip), box(strip.locator('[data-folder="recorded"]'))]);
  expect(recorded.width / all.width).toBeCloseTo(440013 / 4194304, 2);
});

// In the desktop window the screen asks the Tauri shell to run `device listing` and `device info`.
// Stand in for the shell's invoke, answering each named command with its own stream or failure.
// Like the CLI's device lock, a command started while another is still running is refused.
const shell = (page: Page, answers: Record<string, { stream?: string; reject?: string }>) =>
  page.addInitScript((all) => {
    let running = 0;
    const invoke = async (cmd: string) => {
      if (running) throw 'another sample-shepherd process is using the device';
      running++;
      await new Promise((r) => setTimeout(r, 50));
      running--;
      return all[cmd].reject ? Promise.reject(all[cmd].reject) : all[cmd].stream;
    };
    (window as any).__TAURI__ = { core: { invoke, Channel: class { onmessage = () => {}; } } };
  }, answers);
const stream = (...events: object[]) => events.map((e) => JSON.stringify({ v: 1, ...e })).join('\n') + '\n';
const done = (summary = {}) => ({ type: 'result', ok: true, exit: 0, summary });

test('in the desktop window the map and free space come from the CLI', async ({ page }) => {
  await shell(page, {
    device_listing: { stream: stream({ type: 'row', kind: 'listing', path: '/LIVE/KICK', size: 1024, hash: '' }, done({ files: 1, bytes: 1024 })) },
    device_info: { stream: stream({ type: 'row', kind: 'storage', name: '+Drive', size: 4096, used: 1024, free: 3072 }, done()) },
  });
  await page.goto('/device');
  const map = page.getByRole('region', { name: '+Drive map' });
  await expect(map.getByRole('img')).toHaveCount(1);
  await expect(map.getByRole('img', { name: '/LIVE/KICK, 1 KiB' })).toBeVisible();
  await expect(page.getByText('1 KiB used of 4 KiB, 3 KiB free')).toBeVisible();
});

test("either command's error shows on the screen", async ({ page }) => {
  await shell(page, {
    device_listing: { stream: stream({ type: 'error', code: 'device_busy', msg: 'the device is busy: another sync holds the lock', exit: 3 }) },
    device_info: { reject: "couldn't run sample-shepherd: not found" },
  });
  await page.goto('/device');
  await expect(page.getByRole('alert')).toHaveText([
    'the device is busy: another sync holds the lock',
    "couldn't run sample-shepherd: not found",
  ]);
  await expect(page.getByRole('region', { name: '+Drive map' })).toHaveCount(0);
});

test('Stop asks the shell to stop the listing, and the CLI says it stopped', async ({ page }) => {
  await page.addInitScript(() => {
    const w = window as any;
    let stopListing = (_: unknown) => {};
    const invoke = async (cmd: string, args?: { onEvent?: { onmessage: (line: string) => void } }) => {
      if (cmd === 'device_info') return JSON.stringify({ v: 1, type: 'result', ok: true, exit: 0, summary: {} }) + '\n';
      if (cmd === 'cancel') return stopListing(null), false;
      args?.onEvent?.onmessage(JSON.stringify({ v: 1, type: 'progress', done: 1, total: 4, bytes: 0, eta_s: null }));
      await new Promise((r) => (stopListing = r));
      return JSON.stringify({ v: 1, type: 'error', code: 'stopped', msg: 'stopped.', exit: 130 }) + '\n';
    };
    w.__TAURI__ = { core: { invoke, Channel: class { onmessage = () => {}; } } };
  });
  await page.goto('/device');
  await page.getByRole('button', { name: 'Stop' }).click();
  await expect(page.getByRole('alert')).toHaveText('stopped.');
  await expect(page.getByText("The listing didn't finish, so there's nothing to show.")).toBeVisible();
});

test('a CLI the shell had to kill after Stop gets a warning', async ({ page }) => {
  await page.addInitScript(() => {
    let killListing = (_: unknown) => {};
    const invoke = async (cmd: string, args?: { onEvent?: { onmessage: (line: string) => void } }) => {
      if (cmd === 'device_info') return JSON.stringify({ v: 1, type: 'result', ok: true, exit: 0, summary: {} }) + '\n';
      if (cmd === 'cancel') return killListing(null), true;
      args?.onEvent?.onmessage(JSON.stringify({ v: 1, type: 'progress', done: 1, total: 4, bytes: 0, eta_s: null }));
      await new Promise((r) => (killListing = r));
      return ''; // killed: no closing event
    };
    (window as any).__TAURI__ = { core: { invoke, Channel: class { onmessage = () => {}; } } };
  });
  await page.goto('/device');
  await page.getByRole('button', { name: 'Stop' }).click();
  await expect(page.getByRole('alert')).toHaveText([
    'sample-shepherd stopped before it finished',
    "The CLI didn't stop within 10 seconds, so it was ended.",
  ]);
});

test('while the listing runs the screen shows how far it got', async ({ page }) => {
  // The listing streams one progress event per folder, then waits until the test lets it finish.
  await page.addInitScript(() => {
    const w = window as any;
    const invoke = async (cmd: string, args?: { onEvent?: { onmessage: (line: string) => void } }) => {
      if (cmd === 'device_info') return '';
      args?.onEvent?.onmessage(JSON.stringify({ v: 1, type: 'progress', done: 3, total: 7, bytes: 2048, eta_s: null }));
      await new Promise((r) => (w.finishListing = r));
      return JSON.stringify({ v: 1, type: 'result', ok: true, exit: 0, summary: { files: 0, bytes: 0 } }) + '\n';
    };
    w.__TAURI__ = { core: { invoke, Channel: class { onmessage = () => {}; } } };
  });
  await page.goto('/device');
  await expect(page.getByRole('status')).toHaveText('Reading the +Drive: 3 folders read of 7 found so far, 2 KiB listed…');
  await page.evaluate(() => (window as any).finishListing());
  await expect(page.getByRole('status')).toHaveCount(0);
  await expect(page.getByText('The +Drive is empty.')).toBeVisible();
});

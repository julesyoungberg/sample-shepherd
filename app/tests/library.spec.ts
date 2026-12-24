import { expect, test, type Locator, type Page } from '@playwright/test';

// The fixture (src/lib/fixtures/library-ls.jsonl) is a recorded `library ls --json` run: 24 samples.
const rows = (page: Page) => page.locator('tbody tr');

test('the library lists every sample from the CLI rows', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/library');
  await expect(rows(page)).toHaveCount(24);
  await expect(page.getByText('24 of 24 samples')).toBeVisible();
  const kick = rows(page).filter({ hasText: 'KICK_TAPE_01.wav' });
  await expect(kick).toContainText('KICKS');
  await expect(kick).toContainText('keep');
  expect(errors).toEqual([]);
});

test('filters narrow the table and combine', async ({ page }) => {
  await page.goto('/library');
  await page.getByLabel('Filter').fill('kick');
  await expect(rows(page)).toHaveCount(5);
  await page.getByLabel('Channels').selectOption('stereo');
  await expect(page.getByText('No samples match these filters.')).toBeVisible();
  await page.getByLabel('Filter').fill('');
  await page.getByLabel('Rating').selectOption('unrated');
  await expect(rows(page)).toHaveCount(5);
});

test('tags filter the table, and a tag in the inspector adds itself to the filter', async ({ page }) => {
  await page.goto('/library');
  await page.getByLabel('Tags').fill('deep dubstep');
  await page.getByLabel('Tags').press('Enter');
  await expect(rows(page)).toHaveCount(1);
  await page.getByRole('button', { name: 'Remove tag deep dubstep' }).click();
  await page.getByLabel('Tags').fill('pack:demo, bass pack'); // tags can hold commas
  await page.getByLabel('Tags').press('Enter');
  await expect(rows(page)).toHaveCount(2);
  await rows(page).filter({ hasText: 'SUB_DRONE_C.wav' }).getByRole('button').click();
  await page.getByRole('complementary', { name: 'Inspector' }).getByRole('button', { name: 'sound:dark' }).click();
  await expect(page.getByRole('button', { name: 'Remove tag sound:dark' })).toBeVisible();
  await expect(rows(page)).toHaveCount(1);
});

test('a folder shows its samples and its subfolders', async ({ page }) => {
  await page.goto('/library');
  const folders = page.getByRole('navigation', { name: 'Folders' });
  await folders.getByRole('button', { name: /^01_KICKS/ }).click();
  await expect(rows(page)).toHaveCount(5);
  await folders.getByRole('button', { name: /^Acoustic/ }).click();
  await expect(rows(page)).toHaveCount(3);
  // Uncategorized samples still list, without a color swatch.
  await folders.getByRole('button', { name: /^UNSORTED/ }).click();
  await expect(rows(page)).toHaveCount(1);
  await expect(rows(page)).toContainText('mystery take 4.wav');
  await expect(rows(page).locator('span')).toHaveCount(0);
});

test('each folder follows its parent, even when a sibling name sorts before "/"', async ({ page }) => {
  await page.goto('/library');
  const folders = page.getByRole('navigation', { name: 'Folders' });
  // evaluateAll doesn't wait, so wait for the tree to be drawn first.
  await expect(folders.getByRole('button', { name: /^DRUMS EXTRA/ })).toBeVisible();
  const names = await folders.getByRole('button').evaluateAll((els) =>
    els.map((el) => el.querySelector('span')?.textContent).filter(Boolean)
  );
  // "DRUMS EXTRA" sorts before "DRUMS/01_KICKS" as a plain string, which would draw DRUMS's subfolders under it.
  expect(names.slice(names.indexOf('DRUMS'), names.indexOf('FX'))).toEqual([
    'DRUMS', '01_KICKS', 'Acoustic', 'Electronic', '02_SNARES', '03_CLAPS', '04_HATS', 'Closed', 'Open', '07_PERC', 'DRUMS EXTRA'
  ]);
});

test('the terrain sizes each folder by its samples and filters on click', async ({ page }) => {
  await page.goto('/library');
  const terrain = page.getByRole('region', { name: 'Terrain' });
  const box = async (l: Locator) => {
    const b = await l.boundingBox();
    if (!b) throw new Error(`${l} isn't drawn`);
    return b;
  };
  const band = (name: string) => box(terrain.getByRole('button', { name, exact: true }));
  const [all, drums, kicks, acoustic] = await Promise.all([box(terrain), band('DRUMS'), band('01_KICKS'), band('Acoustic')]);
  // 13 of 24 samples are under DRUMS, 5 under its 01_KICKS, 3 under that folder's Acoustic.
  expect(drums.width / all.width).toBeCloseTo(13 / 24, 2);
  expect(kicks.width / all.width).toBeCloseTo(5 / 24, 2);
  expect(acoustic.width / all.width).toBeCloseTo(3 / 24, 2);
  // Each folder sits inside its parent's span, one band lower.
  expect(kicks.x).toBeGreaterThanOrEqual(drums.x);
  expect(kicks.x + kicks.width).toBeLessThanOrEqual(drums.x + drums.width + 0.5);
  expect(kicks.y).toBeGreaterThan(drums.y);

  await terrain.getByRole('button', { name: '01_KICKS', exact: true }).click();
  await expect(rows(page)).toHaveCount(5);
  // A second click clears the folder filter.
  await terrain.getByRole('button', { name: '01_KICKS', exact: true }).click();
  await expect(rows(page)).toHaveCount(24);
});

test('picking a sample shows it in the inspector', async ({ page }) => {
  await page.goto('/library');
  const inspector = page.getByRole('complementary', { name: 'Inspector' });
  await expect(inspector).toContainText('Pick a sample');
  await page.getByRole('button', { name: 'SUB_808_F.wav' }).click();
  await expect(inspector.getByRole('heading')).toHaveText('SUB_808_F.wav');
  await expect(inspector).toContainText('8000 Hz');
  await expect(inspector).toContainText('misfiled');
  // A plain browser can't read files, so it says where the waveform is instead.
  await expect(inspector).toContainText('The waveform shows in the desktop app.');
});

test("in the desktop window the inspector draws the file's waveform, or says why not", async ({ page }) => {
  const rowFor = (path: string) => ({ v: 1, type: 'row', kind: 'sample', path, folder: 'KICKS', category: 'KICKS',
    duration: 0.5, sample_rate: 44100, channels: 1, size: 44144, sha256: 'x', rating: null });
  const result = { v: 1, type: 'result', ok: true, exit: 0, summary: { samples: 2, root: '/lib' } };
  const stream = [rowFor('KICKS/A.wav'), rowFor('KICKS/B.wav'), result].map((e) => JSON.stringify(e)).join('\n');
  await page.addInitScript((stream) => {
    const w = window as any;
    w.peakPaths = [];
    w.__TAURI__ = { core: { invoke: async (cmd: string, args: { path: string }) => {
      if (cmd !== 'peaks') return stream;
      w.peakPaths.push(args.path);
      return args.path.endsWith('A.wav') ? [[0.2, 1, 0.5]] : Promise.reject("can't draw this WAV (format 2, 4 bit)");
    } } };
  }, stream);
  await page.goto('/library');
  const inspector = page.getByRole('complementary', { name: 'Inspector' });
  await page.getByRole('button', { name: 'A.wav' }).click();
  await expect(inspector.locator('canvas')).toBeVisible();
  await page.getByRole('button', { name: 'B.wav' }).click();
  await expect(inspector.getByRole('alert')).toHaveText("can't draw this WAV (format 2, 4 bit)");
  await expect(inspector.locator('canvas')).toHaveCount(0);
  // Each path is the index's root joined with the sample's path.
  expect(await page.evaluate(() => (window as any).peakPaths)).toEqual(['/lib/KICKS/A.wav', '/lib/KICKS/B.wav']);
});

test('in the desktop window Space plays the picked sample, and Up and Down pick and play the next', async ({ page }) => {
  const rowFor = (path: string) => ({ v: 1, type: 'row', kind: 'sample', path, folder: 'KICKS', category: 'KICKS',
    duration: 2, sample_rate: 8000, channels: 1, size: 32044, sha256: 'x', rating: null });
  const result = { v: 1, type: 'result', ok: true, exit: 0, summary: { samples: 3, root: '/lib' } };
  const stream = [rowFor('KICKS/A.wav'), rowFor('KICKS/B.wav'), rowFor('KICKS/C.wav'), result].map((e) => JSON.stringify(e)).join('\n');
  await page.addInitScript((stream) => {
    // Two seconds of 8 kHz 16-bit mono silence: long enough to still be playing when checked.
    const wav = () => {
      const n = 16000, b = new DataView(new ArrayBuffer(44 + n * 2));
      const tag = (o: number, s: string) => [...s].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0)));
      tag(0, 'RIFF'); b.setUint32(4, 36 + n * 2, true); tag(8, 'WAVEfmt '); b.setUint32(16, 16, true);
      b.setUint16(20, 1, true); b.setUint16(22, 1, true); b.setUint32(24, 8000, true); b.setUint32(28, 16000, true);
      b.setUint16(32, 2, true); b.setUint16(34, 16, true); tag(36, 'data'); b.setUint32(40, n * 2, true);
      return b.buffer;
    };
    const w = window as any;
    w.audioPaths = [];
    w.__TAURI__ = { core: { invoke: async (cmd: string, args: { path: string }) => {
      if (cmd === 'peaks') return [[0.5]];
      if (cmd !== 'audio') return stream;
      w.audioPaths.push(args.path);
      return args.path.endsWith('C.wav') ? Promise.reject("couldn't read /lib/KICKS/C.wav: gone") : wav();
    } } };
  }, stream);
  await page.goto('/library');
  const inspector = page.getByRole('complementary', { name: 'Inspector' });
  await page.getByRole('button', { name: 'A.wav' }).click();
  const play = inspector.getByRole('button', { name: 'Play' });
  await expect(play).toHaveAttribute('aria-pressed', 'false');
  await page.keyboard.press('Space');
  await expect(play).toHaveAttribute('aria-pressed', 'true');
  await page.keyboard.press('Space');
  await expect(play).toHaveAttribute('aria-pressed', 'false');

  await page.keyboard.press('ArrowDown');
  await expect(inspector.getByRole('heading')).toHaveText('B.wav');
  await expect(play).toHaveAttribute('aria-pressed', 'true');
  await expect(rows(page).filter({ hasText: 'B.wav' })).toHaveAttribute('aria-selected', 'true');
  await page.keyboard.press('ArrowDown');
  await expect(inspector.getByRole('heading')).toHaveText('C.wav');
  await expect(inspector.getByRole('alert')).toHaveText("couldn't read /lib/KICKS/C.wav: gone");
  await expect(play).toHaveAttribute('aria-pressed', 'false');
  await page.keyboard.press('ArrowUp');
  await expect(inspector.getByRole('heading')).toHaveText('B.wav');

  // Typing in the filter doesn't audition.
  await page.getByLabel('Filter').fill('wav');
  await page.getByLabel('Filter').press('ArrowDown');
  await expect(inspector.getByRole('heading')).toHaveText('B.wav');
  expect(await page.evaluate(() => (window as any).audioPaths)).toEqual(['/lib/KICKS/A.wav', '/lib/KICKS/B.wav', '/lib/KICKS/C.wav', '/lib/KICKS/B.wav']);
});

// In the desktop window the screen asks the Tauri shell to run `library ls`. Stand in for the shell's invoke.
const shell = (page: Page, answer: { stream?: string; reject?: string }) =>
  page.addInitScript((a) => {
    (window as any).__TAURI__ = { core: { invoke: async () => (a.reject ? Promise.reject(a.reject) : a.stream) } };
  }, answer);

test('in the desktop window the library comes from the CLI', async ({ page }) => {
  const row = { v: 1, type: 'row', kind: 'sample', path: 'KICKS/LIVE.wav', folder: 'KICKS', category: 'KICKS',
    duration: 0.5, sample_rate: 44100, channels: 1, size: 44144, sha256: 'x', rating: null };
  const result = { v: 1, type: 'result', ok: true, exit: 0, summary: { samples: 1 } };
  await shell(page, { stream: [row, result].map((e) => JSON.stringify(e)).join('\n') });
  await page.goto('/library');
  await expect(rows(page)).toHaveCount(1);
  await expect(rows(page)).toContainText('LIVE.wav');
});

test("the CLI's error, or why it couldn't run or finish, shows on the screen", async ({ page }) => {
  const error = { v: 1, type: 'error', code: 'user_error', msg: 'no library index yet: run library index', exit: 2 };
  await shell(page, { stream: JSON.stringify(error) + '\n' });
  await page.goto('/library');
  await expect(page.getByRole('alert')).toHaveText('no library index yet: run library index');

  const other = await page.context().newPage();
  await shell(other, { reject: "couldn't run sample-shepherd: not found" });
  await other.goto('/library');
  await expect(other.getByRole('alert')).toHaveText("couldn't run sample-shepherd: not found");
  await expect(rows(other)).toHaveCount(0);

  const killed = await page.context().newPage();
  const row = { v: 1, type: 'row', kind: 'sample', path: 'A.wav', folder: '', category: null,
    duration: 1, sample_rate: 44100, channels: 1, size: 1, sha256: 'x', rating: null };
  await shell(killed, { stream: JSON.stringify(row) + '\n' });
  await killed.goto('/library');
  await expect(killed.getByRole('alert')).toHaveText('sample-shepherd stopped before it finished');
});

test('in the desktop window Index scans the folder, shows progress, can stop, and lists again', async ({ page }) => {
  await page.addInitScript(() => {
    const w = window as any;
    const row = { v: 1, type: 'row', kind: 'sample', path: 'KICKS/NEW.wav', folder: 'KICKS', category: 'KICKS',
      duration: 0.5, sample_rate: 44100, channels: 1, size: 44144, sha256: 'x', rating: null };
    const result = { v: 1, type: 'result', ok: true, exit: 0, summary: {} };
    const stopped = { v: 1, type: 'error', code: 'stopped', msg: 'stopped. Rerun to go on.', exit: 130 };
    let indexed = false;
    let finish = () => {};
    w.calls = [];
    const invoke = async (cmd: string, args?: { library?: string; onEvent?: { onmessage: (line: string) => void } }) => {
      w.calls.push(cmd === 'library_index' ? `${cmd} ${args?.library}` : cmd);
      if (cmd === 'library_ls') return [...(indexed ? [row] : []), result].map((e) => JSON.stringify(e)).join('\n');
      if (cmd === 'cancel') { finish(); return false; }
      // library_index: one file read, then wait for Stop, like a long scan.
      args?.onEvent?.onmessage(JSON.stringify({ v: 1, type: 'progress', done: 1, total: 3, bytes: 2048, eta_s: 2 }));
      await new Promise<void>((r) => (finish = r));
      indexed = true;
      return JSON.stringify(stopped);
    };
    w.__TAURI__ = { core: { invoke, Channel: class { onmessage = () => {}; } } };
  });
  await page.goto('/library');
  await expect(rows(page)).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Index' })).toBeDisabled();
  await page.getByLabel('Library folder').fill('/masters/main');
  await page.getByRole('button', { name: 'Index' }).click();
  await expect(page.getByRole('status')).toHaveText('1 of 3 files read, 2 KiB');
  await page.getByRole('button', { name: 'Stop' }).click();
  await expect(page.getByRole('alert')).toHaveText('stopped. Rerun to go on.');
  // The files read before Stop are kept, so the table lists them.
  await expect(rows(page)).toHaveCount(1);
  expect(await page.evaluate(() => (window as any).calls)).toEqual(['library_ls', 'library_index /masters/main', 'cancel', 'library_ls']);
  await page.reload();
  await expect(page.getByLabel('Library folder')).toHaveValue('/masters/main');
});

test('with no folder saved, the Library folder starts as the indexed folder', async ({ page }) => {
  await page.addInitScript(() => {
    const result = { v: 1, type: 'result', ok: true, exit: 0, summary: { samples: 0, root: '/masters/main' } };
    const invoke = async () => JSON.stringify(result);
    (window as any).__TAURI__ = { core: { invoke, Channel: class { onmessage = () => {}; } } };
  });
  await page.goto('/library');
  await expect(page.getByLabel('Library folder')).toHaveValue('/masters/main');
});

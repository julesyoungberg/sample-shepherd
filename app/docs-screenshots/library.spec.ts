import { readFileSync } from 'node:fs';
import { test } from '@playwright/test';

const images = '../docs/app/images';
const library = readFileSync('src/lib/fixtures/library-ls.jsonl', 'utf8');

test('library', async ({ page }) => {
  // Pretend to be the desktop window, so the Index form, Choose, waveform and Play button show.
  await page.addInitScript((library) => {
    const peaks = [Array.from({ length: 200 }, (_, i) => Math.exp(-i / 40) * (0.6 + 0.4 * Math.abs(Math.sin(i * 1.7))))];
    (window as any).__TAURI__ = { core: { invoke: async (cmd: string) => (cmd === 'peaks' ? peaks : library) }, dialog: {} };
  }, library);
  await page.goto('/library');
  await page.getByRole('navigation', { name: 'Folders' }).getByRole('button', { name: /^01_KICKS/ }).click();
  await page.getByRole('button', { name: 'KICK_TAPE_01.wav' }).click();
  await page.getByRole('complementary', { name: 'Inspector' }).locator('canvas').waitFor();
  await page.screenshot({ path: `${images}/library.png` });
});

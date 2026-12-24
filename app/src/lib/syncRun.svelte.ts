// The sync started from the Sync screen. It lives outside the page, so leaving the screen
// mid-run and coming back still shows its progress and Stop.
import { inDesktopApp, runCli, stopCli } from './sidecar';
import { parseSync } from './sync';
import type { ProgressEvent } from './events';
// A plain browser (pnpm dev, Playwright) has no shell, so it shows this recorded run.
import recorded from './fixtures/sync.jsonl?raw';

export const syncRun = $state({
  started: !inDesktopApp(),
  running: false,
  text: inDesktopApp() ? '' : recorded,
  live: null as ProgressEvent | null,
  shellError: null as string | null,
  stopping: false,
  killed: false,
});

// `used` is the CSV the plan was made with, which the CLI checks every delete against again.
// `deletes` is the count the user typed back, or null to only upload.
export async function startSync(used: string | null, deletes: number | null) {
  Object.assign(syncRun, { started: true, running: true, stopping: false, killed: false, live: null, shellError: null });
  const run = await runCli('sync', recorded, (ev) => {
    if (ev.type === 'progress') syncRun.live = ev;
  }, { used, deletes });
  syncRun.text = run.text;
  // The CLI's own error is in its stream; anything else is why it couldn't run or finish.
  syncRun.shellError = parseSync(run.text).error ? null : run.error;
  syncRun.running = false;
}

export async function stopSync() {
  syncRun.stopping = true;
  syncRun.killed = await stopCli('sync');
}

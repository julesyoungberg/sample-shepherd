// The `organize build` started from the Organize screen. It lives outside the page, so leaving
// the screen mid-build and coming back keeps the buttons off until it ends: a second build
// would write the same master.
import { runCli, stopCli } from './sidecar';
import { parseBuild } from './organize';
// A plain browser (pnpm dev, Playwright) has no shell, so it shows this recorded dry run.
import recorded from './fixtures/organize-build.jsonl?raw';

export const buildRun = $state({
  running: null as 'dry' | 'real' | null,
  // Build the ingested loops (`--stems`) instead of the main library.
  stems: false,
  // The last run that ended: Build needs a dry run of the same kind that went through.
  last: null as { dryRun: boolean; stems: boolean; ok: boolean; stopped: boolean; error: string | null; lines: string[] } | null,
  lines: [] as string[],
  stopping: false,
  killed: false,
});

export async function startBuild(dryRun: boolean) {
  const stems = buildRun.stems;
  Object.assign(buildRun, { running: dryRun ? 'dry' : 'real', last: null, lines: [], stopping: false, killed: false });
  const run = await runCli('organize_build', recorded, (e) => {
    if (e.type === 'log') buildRun.lines.push(e.line);
  }, { dryRun, stems });
  const { lines, ok, exit, stopped } = parseBuild(run.text);
  // A Fourier that fails or isn't found ends with result ok:false and no error event.
  const failed = exit === 127 ? 'Fourier was not found. See `sample-shepherd organize doctor`.' : `Fourier failed (exit ${exit}).`;
  // A stop isn't a failure: Fourier's last lines say what it kept.
  const error = stopped ? null : run.error ?? (ok ? null : failed);
  buildRun.lines = lines;
  buildRun.last = { dryRun, stems, ok: ok && !error && !stopped, stopped, error, lines };
  buildRun.running = null;
}

// Fourier gets a Ctrl-C, which it handles safely: a build only replaces the master at the end,
// and the next build finishes a swap that stopped.
export async function stopBuild() {
  buildRun.stopping = true;
  buildRun.killed = await stopCli('organize_build');
}

<script lang="ts">
  import { onMount } from 'svelte';
  import { formatSize } from '$lib/library';
  import { formatDuration } from '$lib/plan';
  import { parseSync, type SyncSummary } from '$lib/sync';
  import { inDesktopApp, planDeletes, runCli, stopCli } from '$lib/sidecar';
  import type { ProgressEvent } from '$lib/events';
  // A plain browser (pnpm dev, Playwright) has no shell, so it shows this recorded run.
  import recorded from '$lib/fixtures/sync.jsonl?raw';

  const desktop = inDesktopApp();
  // The plan the Plan screen last made: how many files it deletes, or why there's none.
  let plan = $state<{ deletes: number; error: string | null } | null>(null);
  let typed = $state('');
  let text = $state(desktop ? '' : recorded);
  let shellError = $state<string | null>(null);
  let started = $state(!desktop);
  let running = $state(false);
  let live = $state<ProgressEvent | null>(null);
  let stopping = $state(false);
  let killed = $state(false);
  onMount(async () => {
    if (desktop) plan = await planDeletes();
  });

  async function start(e: SubmitEvent) {
    e.preventDefault();
    started = running = true;
    stopping = killed = false;
    live = null;
    // The used CSV the plan was made with: the CLI checks every delete against it again.
    const used = localStorage.getItem('plan.used') || null;
    const run = await runCli('sync', recorded, (ev) => {
      if (ev.type === 'progress') live = ev;
    }, { used, deletes: typed.trim() ? Number(typed) : null });
    text = run.text;
    // The CLI's own error is in its stream; anything else is why it couldn't run or finish.
    shellError = parseSync(run.text).error ? null : run.error;
    running = false;
  }

  let parsed = $derived(parseSync(text));
  let p = $derived(running ? live : parsed.progress);
  let { summary, error } = $derived(parsed);
  let phase = $derived(!started ? 'ready' : running ? 'running' : summary ? 'done' : error?.code === 'stopped' ? 'stopped' : 'failed');
  const counts: [keyof SyncSummary, string][] = [
    ['uploaded', 'uploaded'], ['deleted', 'deleted'], ['skipped', 'already on the device'],
    ['refused', 'deletes refused'], ['failed', 'failed'], ['already_done', 'done in an earlier run'],
  ];
</script>

<svelte:head><title>Sync · sample-shepherd</title></svelte:head>

<main class="mx-auto max-w-3xl px-6 py-4">
  <header class="flex flex-wrap items-baseline gap-4 border-b border-rule pb-3">
    <h1 class="text-lg font-semibold">Sync</h1>
    <p class="label ml-auto">{phase}</p>
  </header>

  {#if desktop && !running}
    {#if plan?.error}
      <p class="mt-4 text-sm" role="status">{plan.error}: <a href="/plan">Plan screen</a>.</p>
    {:else if plan}
      <!-- The plan is the dry run: this screen only carries out what the Plan screen showed. -->
      <form class="mt-4 flex flex-wrap items-end gap-3 text-sm" onsubmit={start}>
        {#if plan.deletes}
          <label class="flex flex-col gap-1">
            This plan deletes {plan.deletes} files from the device. Type {plan.deletes} to delete them too, or leave it empty to only upload.
            <input class="field w-24" bind:value={typed} inputmode="numeric" aria-label="Deletes to confirm" />
          </label>
        {/if}
        <button class="btn">{started ? 'Sync again' : 'Sync'}</button>
      </form>
      <p class="mt-2 text-xs">Runs the <a href="/plan">Plan screen</a>'s last plan. A stopped run resumes where it left off.</p>
    {/if}
  {/if}

  {#if p}
    <div class="mt-4 h-3 border border-rule" role="progressbar" aria-label="Uploads"
      aria-valuemin="0" aria-valuemax={p.total} aria-valuenow={p.done}>
      <div class="h-full bg-ink" style:width="{p.total ? (p.done / p.total) * 100 : 100}%"></div>
    </div>
    <p class="mt-2 flex flex-wrap gap-4 font-mono text-xs">
      <span>{p.done} of {p.total} files</span>
      <span>{formatSize(p.bytes)} sent</span>
      {#if phase === 'running'}<span>{p.eta_s === null ? 'estimating time left' : `about ${formatDuration(p.eta_s)} left`}</span>{/if}
    </p>
  {:else if phase === 'running'}
    <p class="mt-4 text-sm">Starting.</p>
  {/if}

  {#if running && desktop}
    <!-- Stop lets the file being sent finish, so it can take as long as one transfer. -->
    <button class="mt-2 border border-rule px-2 py-1 text-sm" disabled={stopping}
      onclick={async () => { stopping = true; killed = await stopCli(); }}>{stopping ? 'Stopping after this file…' : 'Stop'}</button>
  {/if}
  {#if killed}<p class="mt-4 text-sm text-signal" role="alert">The CLI didn't stop within 5 minutes, so it was ended. The file being sent finishes on its own; sync again to resume.</p>{/if}

  {#if error?.code === 'stopped'}
    <p class="mt-4 text-sm" role="status">{error.msg}</p>
  {:else if error}
    <p class="mt-4 text-sm text-signal" role="alert">{error.msg}</p>
  {:else if shellError}
    <p class="mt-4 text-sm text-signal" role="alert">{shellError}</p>
  {/if}

  {#if summary}
    <dl class="mt-4 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
      {#each counts as [key, label]}
        <dt class="font-mono">{summary[key]}</dt><dd>{label}</dd>
      {/each}
    </dl>
    <p class="mt-3 text-xs">Log: <span class="font-mono">{summary.log}</span></p>
  {/if}
</main>

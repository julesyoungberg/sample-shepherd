<script lang="ts">
  import { formatSize } from '$lib/library';
  import { formatDuration } from '$lib/plan';
  import { parseSync, type SyncSummary } from '$lib/sync';
  // shortcut: a recorded run; run `sync` through the shell, streaming progress, once the shell can stream and stop a command (run_cli in docs/desktop-app-plan.md).
  import recorded from '$lib/fixtures/sync.jsonl?raw';

  let { progress: p, summary, error } = $derived(parseSync(recorded));
  let state = $derived(summary ? 'done' : error?.code === 'stopped' ? 'stopped' : error ? 'failed' : 'running');
  const counts: [keyof SyncSummary, string][] = [
    ['uploaded', 'uploaded'], ['deleted', 'deleted'], ['skipped', 'already on the device'],
    ['refused', 'deletes refused'], ['failed', 'failed'], ['already_done', 'done in an earlier run'],
  ];
</script>

<svelte:head><title>Sync · sample-shepherd</title></svelte:head>

<main class="mx-auto max-w-3xl px-6 py-4">
  <header class="flex flex-wrap items-baseline gap-4 border-b border-rule pb-3">
    <h1 class="text-lg font-semibold">Sync</h1>
    <p class="label ml-auto">{state}</p>
  </header>

  {#if p}
    <div class="mt-4 h-3 border border-rule" role="progressbar" aria-label="Uploads"
      aria-valuemin="0" aria-valuemax={p.total} aria-valuenow={p.done}>
      <div class="h-full bg-ink" style:width="{p.total ? (p.done / p.total) * 100 : 100}%"></div>
    </div>
    <p class="mt-2 flex flex-wrap gap-4 font-mono text-xs">
      <span>{p.done} of {p.total} files</span>
      <span>{formatSize(p.bytes)} sent</span>
      {#if state === 'running'}<span>{p.eta_s === null ? 'estimating time left' : `about ${formatDuration(p.eta_s)} left`}</span>{/if}
    </p>
  {:else if state === 'running'}
    <p class="mt-4 text-sm">Starting.</p>
  {/if}

  {#if error?.code === 'stopped'}
    <p class="mt-4 text-sm" role="status">{error.msg}</p>
  {:else if error}
    <p class="mt-4 text-sm text-signal" role="alert">{error.msg}</p>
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

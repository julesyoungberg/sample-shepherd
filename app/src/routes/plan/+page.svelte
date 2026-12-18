<script lang="ts">
  import { formatSize } from '$lib/library';
  import { flows, formatDuration, latestPlan, parsePlan } from '$lib/plan';
  import { runCli } from '$lib/sidecar';
  import PathPicker from '$lib/PathPicker.svelte';
  import type { PlanRow } from '$lib/events';
  import recorded from '$lib/fixtures/plan.jsonl?raw';

  // Kept between visits, since the same export and backups get synced again and again.
  let exportDir = $state(localStorage.getItem('plan.export') ?? '');
  let used = $state(localStorage.getItem('plan.used') ?? '');
  let run = $state<{ text: string; error: string | null } | null>(null);
  let making = $state(false);

  async function make(e: SubmitEvent) {
    e.preventDefault();
    localStorage.setItem('plan.export', exportDir);
    localStorage.setItem('plan.used', used);
    making = true;
    run = await runCli('plan', recorded, undefined, { export: exportDir, used: used || null });
    latestPlan.rows = run.error ? [] : parsePlan(run.text).rows;
    making = false;
  }

  let { rows, summary } = $derived(parsePlan(run?.text ?? ''));
  let drawn = $derived(flows(rows));

  let action: PlanRow['action'] | '' = $state('');
  let shown = $derived(action ? rows.filter((r) => r.action === action) : rows);

  // Uploads and deletes change the device, so they get the signal color; deletes also the hatch.
  const changes = (a: string) => a === 'upload' || a === 'delete';
</script>

<svelte:head><title>Plan · sample-shepherd</title></svelte:head>

<main class="mx-auto max-w-5xl px-6 py-4">
  <header class="flex flex-wrap items-baseline gap-4 border-b border-rule pb-3">
    <h1 class="text-lg font-semibold">Sync plan</h1>
    {#if summary}
      <p class="label ml-auto">
        upload {summary.upload} files ({formatSize(summary.upload_bytes)}) into {summary.folders} folders,
        delete {summary.delete} ({formatSize(summary.delete_bytes)}){#if summary.excluded}, {summary.excluded} excluded{/if}, about {formatDuration(summary.est_seconds)}
      </p>
    {/if}
  </header>

  <!-- The listing comes from the Device screen's last run; without a used CSV nothing is deleted. -->
  <form class="mt-3 flex flex-wrap items-end gap-3 text-sm" onsubmit={make}>
    <label class="flex flex-col gap-1">Export folder <input class="field w-72" bind:value={exportDir} placeholder="~/sample-work/export/digitakt" /></label>
    <PathPicker bind:value={exportDir} what="export folder" />
    <label class="flex flex-col gap-1">Used samples CSV <input class="field w-72" bind:value={used} placeholder="optional: from projects used" /></label>
    <PathPicker bind:value={used} what="used samples CSV" extensions={['csv']} />
    <button class="btn" disabled={!exportDir.trim() || making}>{making ? 'Planning…' : 'Make plan'}</button>
  </form>
  {#if run?.error}<p class="mt-3 text-sm text-signal" role="alert">{run.error}</p>{/if}

  {#if !run}
    <p class="mt-4 text-sm">Pick the export to sync, then make a plan against the Device screen's last listing.</p>
  {:else if rows.length === 0}
    <p class="mt-4 text-sm">{summary ? 'Nothing to do: the device already matches the export.' : "The plan didn't finish, so there's nothing to show."}</p>
  {:else}
    <p class="mt-4 text-sm"><a href="/device">See it on the Device screen</a>: what this plan keeps for a project and what it deletes.</p>
    <!-- The flow: each action's width is its bytes. Clicking one filters the rows. -->
    <section class="mt-4 space-y-2 font-mono text-xs" aria-label="Flow">
      {#each drawn as f (f.name)}
        <div role="group" aria-label={f.name}>
          <p class="label">{f.name}</p>
          <div class="relative h-7">
            {#each f.bands as b (b.action)}
              <button class="absolute h-7 overflow-hidden border border-paper px-1 text-left whitespace-nowrap hover:brightness-110"
                class:bg-signal={b.action === 'upload'} class:text-paper={b.action === 'upload'}
                class:hatch-delete={b.action === 'delete'} class:bg-panel={!changes(b.action)}
                class:outline-2={action === b.action} class:outline-signal={action === b.action}
                style:left="{b.x * 100}%" style:width="{b.w * 100}%"
                aria-pressed={action === b.action} title="{b.action}: {b.count} files, {formatSize(b.bytes)}"
                onclick={() => (action = action === b.action ? '' : b.action)}>{b.action} {b.count}</button>
            {/each}
          </div>
        </div>
      {/each}
    </section>

    <table class="mt-4 w-full border-collapse font-mono text-xs">
      <thead>
        <tr class="h-7 border-b border-ink text-left">
          <th class="label text-right font-normal">Id</th><th class="label pl-4 font-normal">Action</th>
          <th class="label font-normal">Device path</th><th class="label text-right font-normal">Size</th>
          <th class="label pl-4 font-normal">Why</th>
        </tr>
      </thead>
      <tbody>
        {#each shown as r (r.id)}
          <tr class="h-7 border-b border-rule hover:bg-panel" title={r.local_path || r.device_path}>
            <td class="text-right">{r.id}</td>
            <td class="pl-4" class:text-signal={changes(r.action)}>{r.action}</td>
            <td>{r.device_path}</td>
            <td class="text-right">{r.size === null ? '-' : formatSize(r.size)}</td>
            <td class="pl-4">{r.reason}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  {/if}
</main>

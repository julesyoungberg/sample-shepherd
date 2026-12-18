<script lang="ts">
  import { parseDiff } from '$lib/organize';
  import { runCli } from '$lib/sidecar';
  import PathPicker from '$lib/PathPicker.svelte';
  import recorded from '$lib/fixtures/organize-diff.jsonl?raw';

  // Kept between visits, since the old master stays put while the new one gets rebuilt.
  let oldMaster = $state(localStorage.getItem('organize.old') ?? '');
  let newMaster = $state(localStorage.getItem('organize.new') ?? '');
  let run = $state<{ text: string; error: string | null } | null>(null);
  let comparing = $state(false);

  async function compare(e: SubmitEvent) {
    e.preventDefault();
    localStorage.setItem('organize.old', oldMaster);
    localStorage.setItem('organize.new', newMaster);
    comparing = true;
    run = await runCli('organize_diff', recorded, undefined, { old: oldMaster, new: newMaster });
    comparing = false;
  }

  let { changes, warnings, summary } = $derived(parseDiff(run?.text ?? ''));
  let categories = $derived(Object.entries(summary?.categories ?? {}));
</script>

<svelte:head><title>Organize · sample-shepherd</title></svelte:head>

<main class="mx-auto max-w-5xl px-6 py-4">
  <header class="flex flex-wrap items-baseline gap-4 border-b border-rule pb-3">
    <h1 class="text-lg font-semibold">What a build changed</h1>
    {#if summary}
      <p class="label ml-auto">{summary.moved} moved, {summary.added} added, {summary.removed} removed, {summary.unchanged} unchanged</p>
    {/if}
  </header>

  <form class="mt-3 flex flex-wrap items-end gap-3 text-sm" onsubmit={compare}>
    <label class="flex flex-col gap-1">Old master <input class="field w-72" bind:value={oldMaster} placeholder="~/sample-work/master-before" /></label>
    <PathPicker bind:value={oldMaster} what="old master" />
    <label class="flex flex-col gap-1">New master <input class="field w-72" bind:value={newMaster} placeholder="~/sample-work/master" /></label>
    <PathPicker bind:value={newMaster} what="new master" />
    <button class="btn" disabled={!oldMaster.trim() || !newMaster.trim() || comparing}>{comparing ? 'Comparing…' : 'Compare'}</button>
  </form>
  {#if run?.error}<p class="mt-3 text-sm text-signal" role="alert">{run.error}</p>{/if}
  {#each warnings as w (w)}<p class="mt-3 text-sm text-signal">{w}</p>{/each}

  {#if !run}
    <p class="mt-4 text-sm">Pick a copy of a master from before a build and the master after it, then compare them to see which samples moved, were added or were removed.</p>
  {:else if !summary}
    {#if !run.error}<p class="mt-4 text-sm">The comparison didn't finish, so there's nothing to show.</p>{/if}
  {:else}
    <div class="mt-4 flex flex-wrap items-start gap-8">
      <table class="border-collapse font-mono text-xs" aria-label="Samples per category">
        <thead>
          <tr class="h-7 border-b border-ink text-left">
            <th class="label pr-4 font-normal">Category</th><th class="label pr-4 text-right font-normal">Before</th><th class="label text-right font-normal">After</th>
          </tr>
        </thead>
        <tbody>
          {#each categories as [cat, [before, after]] (cat)}
            <tr class="h-7 border-b border-rule" class:text-signal={before !== after}>
              <td class="pr-4">{cat}</td><td class="pr-4 text-right">{before}</td><td class="text-right">{after}</td>
            </tr>
          {/each}
        </tbody>
      </table>

      {#if changes.length === 0}
        <p class="text-sm">No sample moved: the build placed every one where it was.</p>
      {:else}
        <table class="min-w-0 flex-1 border-collapse font-mono text-xs" aria-label="Changes">
          <thead>
            <tr class="h-7 border-b border-ink text-left">
              <th class="label pr-4 font-normal">Change</th><th class="label pr-4 font-normal">Before</th><th class="label font-normal">After</th>
            </tr>
          </thead>
          <tbody>
            {#each changes as c (c.src)}
              <tr class="h-7 border-b border-rule hover:bg-panel" title={c.src}>
                <td class="pr-4">{c.change}</td><td class="pr-4">{c.before ?? '-'}</td><td>{c.after ?? '-'}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      {/if}
    </div>
  {/if}
</main>

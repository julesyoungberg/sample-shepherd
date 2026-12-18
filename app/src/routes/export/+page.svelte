<script lang="ts">
  import { parseCheck } from '$lib/export';
  import { runCli } from '$lib/sidecar';
  import PathPicker from '$lib/PathPicker.svelte';
  import recorded from '$lib/fixtures/export-check.jsonl?raw';

  // Kept between visits, since the same render gets checked again after each fix.
  let render = $state(localStorage.getItem('export.render') ?? '');
  let profile = $state(localStorage.getItem('export.profile') ?? '');
  let run = $state<{ text: string; error: string | null } | null>(null);
  let checking = $state(false);

  async function check(e: SubmitEvent) {
    e.preventDefault();
    localStorage.setItem('export.render', render);
    localStorage.setItem('export.profile', profile);
    checking = true;
    run = await runCli('export_check', recorded, undefined, { render, profile });
    checking = false;
  }

  let { issues, summary } = $derived(parseCheck(run?.text ?? ''));
</script>

<svelte:head><title>Export · sample-shepherd</title></svelte:head>

<main class="mx-auto max-w-4xl px-6 py-4">
  <header class="flex flex-wrap items-baseline gap-4 border-b border-rule pb-3">
    <h1 class="text-lg font-semibold">Export check</h1>
    {#if summary}
      <p class="label ml-auto">{summary.files} files in {summary.folders} folders, {summary.issues} {summary.issues === 1 ? 'issue' : 'issues'}</p>
    {/if}
  </header>

  <form class="mt-3 flex flex-wrap items-end gap-3 text-sm" onsubmit={check}>
    <label class="flex flex-col gap-1">Render folder <input class="field w-72" bind:value={render} placeholder="~/sample-work/export/digitakt" /></label>
    <PathPicker bind:value={render} what="render folder" />
    <label class="flex flex-col gap-1">Profile <input class="field w-48" bind:value={profile} placeholder="digitakt_2_50" /></label>
    <button class="btn" disabled={!render.trim() || !profile.trim() || checking}>{checking ? 'Checking…' : 'Check'}</button>
  </form>
  {#if run?.error}<p class="mt-3 text-sm text-signal" role="alert">{run.error}</p>{/if}

  {#if !run}
    <p class="mt-4 text-sm">Pick a rendered folder and the profile it was rendered with, then check it against the profile's limits.</p>
  {:else if !summary}
    {#if !run.error}<p class="mt-4 text-sm">The check didn't finish, so there's nothing to show.</p>{/if}
  {:else if issues.length === 0}
    <p class="mt-4 text-sm">No issues: the device will take this render as it is.</p>
  {:else}
    <table class="mt-2 w-full border-collapse font-mono text-xs">
      <thead>
        <tr class="h-7 border-b border-ink text-left">
          <th class="label font-normal">Path</th><th class="label font-normal">Problem</th>
        </tr>
      </thead>
      <tbody>
        {#each issues as i, n (n)}
          <tr class="h-7 border-b border-rule hover:bg-panel">
            <td class="pr-4">{i.path}</td><td class="text-signal">{i.problem}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  {/if}
</main>

<script lang="ts">
  import { parseEvents, type ToolRow } from '$lib/events';
  // shortcut: a recorded `tools --json` run stands in for the CLI; run it through the shell like /library once the shell's commands share one helper.
  import fixture from '$lib/fixtures/tools.jsonl?raw';

  const events = parseEvents(fixture);
  const tools = events.filter((e): e is ToolRow => e.type === 'row' && e.kind === 'tool');
  const finished = events.some((e) => e.type === 'result');
  const missing = tools.filter((t) => !t.found).length;
</script>

<svelte:head><title>Setup · sample-shepherd</title></svelte:head>

<main class="mx-auto max-w-3xl px-6 py-4">
  <header class="flex flex-wrap items-baseline gap-4 border-b border-rule pb-3">
    <h1 class="text-lg font-semibold">Setup</h1>
    {#if finished}
      <p class="label ml-auto">{missing === 0 ? 'every tool found' : `${missing} ${missing === 1 ? 'tool' : 'tools'} missing`}</p>
    {/if}
  </header>

  {#if !finished}
    <p class="mt-4 text-sm">The tool check didn't finish, so there's nothing to show.</p>
  {:else}
    <ul class="mt-2">
      {#each tools as t (t.name)}
        <li class="border-b border-rule py-3">
          <p class="flex items-baseline gap-3">
            <span class="font-mono text-sm font-semibold">{t.name}</span>
            {#if t.found}
              <span class="label">found</span>
              {#if t.version}<span class="font-mono text-xs">{t.version}</span>{/if}
            {:else}
              <span class="label text-signal">Not found</span>
            {/if}
          </p>
          {#if t.path}<p class="mt-1 font-mono text-xs">{t.path}</p>{/if}
          <p class="mt-1 text-sm">Needed for: <span class="font-mono text-xs">{t.enables.join(', ')}</span></p>
          {#if !t.found}
            <p class="mt-1 text-sm">These commands won't run until it's installed. The README's Prerequisites section has the steps.</p>
          {/if}
        </li>
      {/each}
    </ul>
  {/if}
</main>

<script lang="ts">
  import Waveform from '$lib/Waveform.svelte';
  import PathPicker from '$lib/PathPicker.svelte';
  import { filterSamples, folderTree, formatSize, icicle, libraryRoot, paletteFor, parseSamples, type Filters } from '$lib/library';
  import type { ProgressEvent, SampleRow } from '$lib/events';
  import { tick } from 'svelte';
  import { invalidateAll } from '$app/navigation';
  import { page } from '$app/state';
  import { inDesktopApp, readAudio, readPeaks, runCli, stopCli } from '$lib/sidecar';

  // shortcut: renders at most this many rows; add TanStack Virtual (in the plan) when real libraries make this cap bite.
  const MAX_ROWS = 500;

  let { data } = $props();
  let samples = $derived(parseSamples(data.text));
  let folders = $derived(folderTree(samples));
  let terrain = $derived(icicle(samples));
  let terrainDepth = $derived(Math.max(0, ...terrain.map((f) => f.depth + 1)));
  let categoryOptions = $derived([...new Set(samples.map((s) => s.category).filter(Boolean))].sort());
  let ratingOptions = $derived([...new Set(samples.map((s) => s.rating ?? 'unrated'))].sort());

  // Index: scans the library folder into the index `library ls` reads, then lists it again.
  // Only in the desktop window; a browser has the recorded listing and nothing to scan.
  // With nothing saved, the indexed folder: `library index` refuses another one for the same index.
  // Only the first listing counts, so the field never changes under the user's typing.
  // svelte-ignore state_referenced_locally
  let libraryDir = $state(localStorage.getItem('library.folder') ?? libraryRoot(data.text) ?? '');
  let indexing = $state(false);
  let indexProgress = $state<ProgressEvent | null>(null);
  let indexError: string | null = $state(null);
  let stopping = $state(false);
  let killed = $state(false);

  async function index(e: SubmitEvent) {
    e.preventDefault();
    localStorage.setItem('library.folder', libraryDir);
    indexing = true;
    indexProgress = null;
    indexError = null;
    killed = false;
    const r = await runCli('library_index', '', (ev) => {
      if (ev.type === 'progress') indexProgress = ev;
    }, { library: libraryDir });
    indexError = r.error;
    // A stopped index keeps the files it read, so list again either way.
    await invalidateAll();
    indexing = stopping = false;
  }

  let filters: Required<Filters> = $state({ text: page.url.searchParams.get('q') ?? '', folder: '', category: '', channels: '', rating: '', tags: [] });
  let tagDraft = $state('');
  function addTag() {
    const t = tagDraft.trim();
    if (t && !filters.tags.includes(t)) filters.tags = [...filters.tags, t];
    tagDraft = '';
  }
  // Every tag in the library, for the Tags field's suggestions.
  let tagOptions = $derived([...new Set(samples.flatMap((s) => s.tags))].sort());
  let shown = $derived(filterSamples(samples, filters));

  let root = $derived(libraryRoot(data.text));
  let selected: SampleRow | null = $state.raw(null); // raw: rows are compared by identity
  let wave: { peaks: number[][] | null; error: string | null } = $state({ peaks: null, error: null });
  $effect(() => {
    const s = selected;
    wave = { peaks: null, error: null };
    if (!s || !root) return;
    readPeaks(`${root}/${s.path}`).then((w) => {
      if (selected === s) wave = w; // a quicker later pick already replaced it
    });
  });

  // Audition. `take` counts plays and stops, so a slow read or decode that a later press replaced is dropped.
  let playing = $state(false);
  let playError: string | null = $state(null);
  let ctx: AudioContext | null = null;
  let source: AudioBufferSourceNode | null = null;
  let take = 0;

  function stop() {
    take++;
    source?.stop();
    source = null;
    playing = false;
  }

  async function play(s: SampleRow) {
    stop();
    const t = take;
    playError = null;
    // Made and resumed before the first await, while still inside the key press or click:
    // WebKit can leave a context made later suspended, which plays nothing.
    ctx ??= new AudioContext();
    if (ctx.state !== 'running') ctx.resume();
    if (!root) return;
    const { bytes, error } = await readAudio(`${root}/${s.path}`);
    if (t !== take) return;
    if (error) playError = error;
    if (!bytes) return;
    try {
      const buffer = await ctx.decodeAudioData(bytes);
      if (t !== take) return;
      const src = ctx.createBufferSource();
      src.buffer = buffer;
      src.connect(ctx.destination);
      src.onended = () => {
        if (source === src) stop();
      };
      src.start();
      source = src;
      playing = true;
    } catch (e) {
      playError = `couldn't play this file: ${e}`;
    }
  }

  function pick(s: SampleRow, audition = false) {
    stop();
    playError = null;
    selected = s;
    if (audition) play(s);
  }

  // Space plays or stops the picked sample; Up and Down pick the row above or below and play it.
  function onKey(e: KeyboardEvent) {
    if (!inDesktopApp() || (e.target instanceof Element && e.target.closest('input, select, textarea'))) return;
    if (e.key === ' ' && selected) {
      e.preventDefault(); // else the focused row's button would click, or the page scroll
      if (playing) stop();
      else play(selected);
    } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      const rows = shown.slice(0, MAX_ROWS);
      if (rows.length === 0) return;
      e.preventDefault();
      const i = selected ? rows.indexOf(selected) : -1;
      const next = rows[Math.min(rows.length - 1, Math.max(0, i + (e.key === 'ArrowDown' ? 1 : -1)))];
      if (next === selected) return;
      pick(next, true);
      tick().then(() => document.querySelector('tbody tr[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' }));
    }
  }

  $effect(() => () => {
    stop();
    ctx?.close();
  });
</script>

<svelte:head><title>Library · sample-shepherd</title></svelte:head>
<svelte:window onkeydown={onKey} />

<div class="grid h-screen grid-cols-[14rem_1fr_18rem] grid-rows-[auto_1fr]">
  <header class="col-span-3 flex flex-wrap items-center gap-4 border-b border-rule px-6 py-3">
    <h1 class="text-lg font-semibold">Library</h1>
    <input class="field" type="search" placeholder="Filter by name or path" aria-label="Filter" bind:value={filters.text} />
    <select class="field" aria-label="Category" bind:value={filters.category}>
      <option value="">All categories</option>
      {#each categoryOptions as c}<option value={c}>{c}</option>{/each}
    </select>
    <select class="field" aria-label="Channels" bind:value={filters.channels}>
      <option value="">Mono and stereo</option><option value="mono">Mono</option><option value="stereo">Stereo</option>
    </select>
    <select class="field" aria-label="Rating" bind:value={filters.rating}>
      <option value="">Any rating</option>
      {#each ratingOptions as r}<option value={r}>{r}</option>{/each}
    </select>
    <form class="flex flex-wrap items-center gap-1" onsubmit={(e) => { e.preventDefault(); addTag(); }}>
      <input class="field" type="search" list="library-tags" placeholder="Add a tag" aria-label="Tags" bind:value={tagDraft} />
      <datalist id="library-tags">{#each tagOptions as t}<option value={t}></option>{/each}</datalist>
      {#each filters.tags as t}
        <button type="button" class="border border-rule px-1 font-mono text-xs hover:bg-panel" aria-label="Remove tag {t}"
          onclick={() => (filters.tags = filters.tags.filter((x) => x !== t))}>{t} ×</button>
      {/each}
    </form>
    <p class="label ml-auto" aria-live="polite">{shown.length} of {samples.length} samples</p>
    {#if data.error}<p class="basis-full text-sm text-signal" role="alert">{data.error}</p>{/if}
    {#if inDesktopApp()}
      <form class="flex basis-full flex-wrap items-center gap-3 text-sm" onsubmit={index}>
        <label class="flex items-center gap-2">Library folder <input class="field w-72" bind:value={libraryDir} placeholder="a Fourier master, only read" /></label>
        <PathPicker bind:value={libraryDir} what="library folder" />
        <button class="btn" disabled={!libraryDir.trim() || indexing}>{indexing ? 'Indexing…' : 'Index'}</button>
        {#if indexing && indexProgress}
          <p role="status">{indexProgress.done} of {indexProgress.total} files read, {formatSize(indexProgress.bytes)}</p>
          <button type="button" class="border border-rule px-2 py-1" disabled={stopping}
            onclick={async () => { stopping = true; killed = await stopCli('library_index'); }}>{stopping ? 'Stopping…' : 'Stop'}</button>
        {/if}
        {#if indexError}<p class="text-signal" role="alert">{indexError}</p>{/if}
        {#if killed}<p class="text-signal" role="alert">The CLI didn't stop within 10 seconds, so it was ended.</p>{/if}
      </form>
    {/if}
  </header>

  <nav class="overflow-auto border-r border-rule py-2 font-mono text-xs" aria-label="Folders">
    <ul>
      <li>
        <button class="w-full px-4 py-1 text-left hover:bg-panel" aria-pressed={filters.folder === ''}
          class:font-semibold={filters.folder === ''} onclick={() => (filters.folder = '')}>All folders</button>
      </li>
      {#each folders as f}
        <li>
          <button class="flex w-full justify-between py-1 pr-4 text-left hover:bg-panel" style:padding-left="{1 + f.depth}rem"
            aria-pressed={filters.folder === f.path} class:font-semibold={filters.folder === f.path}
            onclick={() => (filters.folder = f.path)}>
            <span>{f.name}</span><span class="text-ink-soft">{f.count}</span>
          </button>
        </li>
      {/each}
    </ul>
  </nav>

  <main class="overflow-auto px-6 py-2">
    <!-- The terrain: each folder's width is its share of the samples. Clicking one filters like the tree. -->
    <section class="relative mb-4 font-mono text-xs" style:height="{terrainDepth * 1.75}rem" aria-label="Terrain">
      {#each terrain as f (f.path)}
        <button class="absolute h-7 overflow-hidden border border-paper px-1 text-left whitespace-nowrap hover:brightness-110"
          style:left="{f.x * 100}%" style:width="{f.w * 100}%" style:top="{f.depth * 1.75}rem"
          style:background={paletteFor(f.category) ? `var(--color-cat-${paletteFor(f.category)})` : 'var(--color-panel)'}
          class:text-paper={paletteFor(f.category)} class:outline-2={filters.folder === f.path} class:outline-signal={filters.folder === f.path}
          aria-pressed={filters.folder === f.path} title="{f.path}: {f.count}"
          onclick={() => (filters.folder = filters.folder === f.path ? '' : f.path)}>{f.name}</button>
      {/each}
    </section>
    <table class="w-full border-collapse font-mono text-xs">
      <thead class="sticky top-0 bg-paper">
        <tr class="h-7 border-b border-ink text-left">
          <th class="label font-normal">Name</th><th class="label font-normal">Category</th>
          <th class="label text-right font-normal">Seconds</th><th class="label pl-4 font-normal">Channels</th>
          <th class="label font-normal">Rating</th><th class="label text-right font-normal">Size</th>
        </tr>
      </thead>
      <tbody>
        {#each shown.slice(0, MAX_ROWS) as s (s.path)}
          <tr class="h-7 border-b border-rule hover:bg-panel" class:bg-panel={selected === s} title={s.path} aria-selected={selected === s}>
            <td><button class="w-full text-left" onclick={() => pick(s)}>{s.path.split('/').at(-1)}</button></td>
            <td>
              {#if paletteFor(s.category)}<span class="mr-2 inline-block h-2 w-2" style:background="var(--color-cat-{paletteFor(s.category)})"></span>{/if}{s.category ?? '-'}
            </td>
            <td class="text-right">{s.duration?.toFixed(2) ?? '-'}</td>
            <td class="pl-4">{s.channels === 1 ? 'mono' : (s.channels ?? 0) >= 2 ? 'stereo' : '-'}</td>
            <td class:text-signal={s.rating === 'drop' || s.rating === 'misfiled'}>{s.rating ?? '-'}</td>
            <td class="text-right">{formatSize(s.size)}</td>
          </tr>
        {/each}
      </tbody>
    </table>
    {#if shown.length > MAX_ROWS}
      <p class="label mt-2">Showing the first {MAX_ROWS}. Filter to see the rest.</p>
    {:else if shown.length === 0}
      <p class="mt-4 text-sm">No samples match these filters.</p>
    {/if}
  </main>

  <aside class="overflow-auto border-l border-rule px-4 py-3 text-sm" aria-label="Inspector">
    {#if selected}
      <h2 class="font-mono font-semibold break-all">{selected.path.split('/').at(-1)}</h2>
      <p class="label mb-3 break-all">{selected.folder || '(top folder)'}</p>
      {#if wave.peaks}
        <Waveform peaks={wave.peaks} category={paletteFor(selected.category)} />
      {:else if wave.error}
        <p class="text-signal" role="alert">{wave.error}</p>
      {:else if !inDesktopApp()}
        <p class="label">The waveform shows in the desktop app.</p>
      {/if}
      {#if inDesktopApp()}
        <div class="mt-2 flex items-center gap-3">
          <button class="field" class:text-signal={playing} aria-pressed={playing}
            onclick={() => (playing ? stop() : selected && play(selected))}>Play</button>
          <p class="label">Space plays. Up and Down play the next.</p>
        </div>
        {#if playError}<p class="mt-2 text-signal" role="alert">{playError}</p>{/if}
      {/if}
      <dl class="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 font-mono text-xs">
        <dt class="label">Category</dt><dd>{selected.category ?? '-'}</dd>
        <dt class="label">Seconds</dt><dd>{selected.duration?.toFixed(2) ?? '-'}</dd>
        <dt class="label">Sample rate</dt><dd>{selected.sample_rate ? `${selected.sample_rate} Hz` : '-'}</dd>
        <dt class="label">Channels</dt><dd>{selected.channels ?? '-'}</dd>
        <dt class="label">Rating</dt><dd>{selected.rating ?? '-'}</dd>
        <dt class="label">Size</dt><dd>{formatSize(selected.size)}</dd>
        <dt class="label">Tags</dt>
        <dd class="flex flex-wrap gap-1">
          {#each selected.tags as t}
            <button class="border border-rule px-1 hover:bg-panel" title="Show samples with this tag"
              onclick={() => { if (!filters.tags.includes(t)) filters.tags = [...filters.tags, t]; }}>{t}</button>
          {:else}-{/each}
        </dd>
      </dl>
    {:else}
      <p class="label">Pick a sample to see it here.</p>
    {/if}
  </aside>
</div>

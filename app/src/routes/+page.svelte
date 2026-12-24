<svelte:head><title>sample-shepherd</title></svelte:head>

<main class="mx-auto max-w-2xl p-8">
  <p class="label">00 Start</p>
  <h1 class="mt-2 text-2xl font-semibold">sample-shepherd</h1>
  <ul class="mt-4 space-y-1">
    <li><a href="/setup">Setup</a>: which helper tools are installed and what each is needed for (the CLI's `tools` in the desktop window).</li>
    <li><a href="/library">Library</a>: browse the indexed samples (the CLI's `library ls` in the desktop window).</li>
    <li><a href="/organize">Organize</a>: which samples a build moved, added or removed, and each category's count before and after (the CLI's `organize diff` in the desktop window).</li>
    <li><a href="/export">Export check</a>: what the device would refuse in a render (from a recorded fixture for now).</li>
    <li><a href="/device">Device</a>: the connected device's +Drive map and free space (the CLI's `device listing` and `device info`), marked with what the last sync plan made on the Sync plan screen does.</li>
    <li><a href="/plan">Sync plan</a>: what a sync would upload, delete and keep (from a recorded fixture for now).</li>
    <li><a href="/sync">Sync</a>: runs the sync plan on the device, with Stop (the CLI's `sync` in the desktop window).</li>
    <li><a href="/settings">Settings</a>: the look, the paths in the config (the CLI's `config show` in the desktop window) and keyboard shortcuts.</li>
    <li><a href="/dev/style">Style sheet</a>: the look every screen reuses.</li>
  </ul>
</main>

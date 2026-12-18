<script lang="ts">
  import { parseEvents, type ResultEvent } from '$lib/events';
  import { applyTheme, savedTheme, type Theme } from '$lib/theme';
  let { data } = $props();

  let config = $derived(parseEvents(data.text).find((e): e is ResultEvent => e.type === 'result')?.summary);
  let paths = $derived(
    config
      ? [
          ['Work folder', config.work_dir],
          ['elektroid-cli', config.elektroid_cli],
          ['Fourier', config.fourier],
          ['Profile folders', (config.profile_dirs as string[]).join(', ') || 'only the bundled profiles'],
          ['Never deleted on the device', (config.protected as string[]).join(', ')],
        ]
      : [],
  );

  let theme = $state(savedTheme());
  function pick(t: Theme) {
    theme = t;
    localStorage.setItem('theme', t);
    applyTheme(t);
  }

  const shortcuts = [
    ['Space', 'Library: play or stop the selected sample'],
    ['Up and Down', 'Library: select the sample above or below and play it'],
  ];
</script>

<svelte:head><title>Settings · sample-shepherd</title></svelte:head>

<main class="mx-auto max-w-3xl px-6 py-4">
  <header class="border-b border-rule pb-3">
    <h1 class="text-lg font-semibold">Settings</h1>
    {#if data.error}<p class="mt-2 text-sm text-signal" role="alert">{data.error}</p>{/if}
  </header>

  <section class="mt-4" aria-labelledby="look">
    <h2 id="look" class="label">Look</h2>
    <div class="mt-2 flex gap-2" role="group" aria-label="Theme">
      {#each [['console', 'Console'], ['paper', 'Paper']] as const as [value, text]}
        <button class="btn" aria-pressed={theme === value} onclick={() => pick(value)}>{text}</button>
      {/each}
    </div>
  </section>

  <section class="mt-6" aria-labelledby="paths">
    <h2 id="paths" class="label">Paths</h2>
    {#if config}
      <dl class="mt-2 grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
        {#each paths as [name, value] (name)}
          <dt>{name}</dt><dd class="font-mono text-xs leading-5">{value}</dd>
        {/each}
      </dl>
      <!-- shortcut: read-only; editing needs a CLI command that writes the config, build it when someone asks to change paths here -->
      <p class="mt-2 text-sm">
        {config.config_file ? `To change these, edit ${config.config_file}.` : 'No config file yet: these are the defaults. `sample-shepherd config init` writes one to edit.'}
      </p>
    {:else if !data.error}
      <p class="mt-2 text-sm">Reading the config didn't finish, so there's nothing to show.</p>
    {/if}
  </section>

  <section class="mt-6" aria-labelledby="keys">
    <h2 id="keys" class="label">Keyboard shortcuts</h2>
    <dl class="mt-2 grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
      {#each shortcuts as [key, what] (key)}
        <dt class="font-mono text-xs leading-5">{key}</dt><dd>{what}</dd>
      {/each}
    </dl>
  </section>
</main>

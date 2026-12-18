<script lang="ts">
  import { canPick, pickPath } from './sidecar';

  // A Choose button beside a typed path field: the native picker fills the field, and
  // typing still works. Only in the desktop window; a browser has nothing to pick from.
  // `what` names the field in the picker's title and the button's label ("export folder").
  // `extensions` makes it pick a file of those types instead of a folder.
  let { value = $bindable(), what, extensions }: { value: string; what: string; extensions?: string[] } = $props();
  let error: string | null = $state(null);

  async function choose() {
    const r = await pickPath({
      directory: !extensions,
      title: `Choose the ${what}`,
      defaultPath: value.trim() || undefined,
      filters: extensions && [{ name: extensions.join(', ').toUpperCase(), extensions }]
    });
    error = r.error;
    if (r.path) value = r.path;
  }
</script>

{#if canPick()}
  <button type="button" class="border border-rule px-2 py-1" aria-label="Choose {what}" onclick={choose}>Choose…</button>
  {#if error}<p class="text-signal" role="alert">{error}</p>{/if}
{/if}

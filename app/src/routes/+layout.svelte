<script lang="ts">
  import '../app.css';
  import { applyTheme, savedTheme } from '$lib/theme';
  let { children } = $props();
  applyTheme(savedTheme());
</script>

{@render children()}

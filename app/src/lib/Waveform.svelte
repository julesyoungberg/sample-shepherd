<script lang="ts">
  import type { Category } from './categories';

  // Draws peaks as mirrored bars, one lane per channel, in the category's color.
  // Peaks come from Rust (`readPeaks`); the style sheet passes made-up ones. No category draws in ink.
  // `peaks` holds one array per channel, each value 0 to 1.
  let { peaks, category, height = 64 }: { peaks: number[][]; category: Category | null; height?: number } = $props();
  let canvas: HTMLCanvasElement;

  $effect(() => {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    // shortcut: draws at the width it has on mount and doesn't redraw on resize; add a ResizeObserver when a resizable screen uses it.
    const width = canvas.clientWidth;
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    ctx.scale(dpr, dpr);
    // Canvas can't read CSS variables, so resolve the token first.
    ctx.fillStyle = getComputedStyle(canvas).getPropertyValue(category ? `--color-cat-${category}` : '--color-ink-soft');
    const lane = height / peaks.length;
    peaks.forEach((channel, i) => {
      const mid = lane * i + lane / 2;
      const step = width / channel.length;
      channel.forEach((p, x) => {
        const h = Math.max(1, p * (lane / 2 - 1));
        ctx.fillRect(x * step, mid - h, Math.max(1, step - 1), h * 2);
      });
    });
  });
</script>

<canvas bind:this={canvas} class="block w-full" style:height="{height}px" aria-hidden="true"></canvas>

<script lang="ts">
  import type { Snippet } from 'svelte';

  // Desktop slide layout: the story on the left, the evidence (chart, list) on the right.
  let { intro, children }: { intro: Snippet; children: Snippet } = $props();
</script>

<div
  class="flex h-full flex-col justify-center gap-8 overflow-y-auto px-6 py-8 md:grid md:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] md:items-center md:gap-16 md:px-14"
>
  <div class="max-w-[30rem] [&_h2]:text-balance [&_p]:text-pretty">{@render intro()}</div>
  <div class="min-w-0">{@render children()}</div>
</div>

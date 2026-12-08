<script lang="ts">
  import Avatar from '../lib/Avatar.svelte';
  import { fmtDay, n } from '../lib/format';
  import Split from '../lib/Split.svelte';
  import type { Rewind } from '../lib/types';

  let { data }: { data: Rewind } = $props();

  const top = $derived(data.topWords[0]);
</script>

<Split>
  {#snippet intro()}
    {#if top}
      <h2 class="font-display text-[1.6rem] leading-[1.12] font-semibold tracking-tight text-balance md:text-[2.6rem]">
        You said “{top.word}” {n(top.count)} times
      </h2>
      <p class="mt-4 text-muted md:text-lg">Your most-used words, leaving out the everyday ones.</p>

      <ol class="mt-8 space-y-2.5">
        {#each data.topWords as w, i}
          <li class="flex items-baseline gap-3">
            <span class="w-4 text-sm text-muted num">{i + 1}</span>
            <span class="font-semibold md:text-lg">{w.word}</span>
            <span class="h-px flex-1 translate-y-[-0.3em] bg-line"></span>
            <span class="text-muted num">{n(w.count)}</span>
          </li>
        {/each}
      </ol>
    {:else}
      <h2 class="font-display text-[1.6rem] leading-[1.12] font-semibold tracking-tight md:text-[2.6rem]">You let the emoji talk</h2>
    {/if}
  {/snippet}

  <!-- The year as one message, with your top emoji as its reactions -->
  <p class="mb-3 text-sm font-semibold text-muted">Your year, as one message</p>
  <article class="flex gap-4 rounded-xl bg-raised/60 px-5 py-5">
    <Avatar name="You" size={48} />
    <div class="min-w-0 flex-1">
      <p class="flex items-baseline gap-2">
        <span class="font-semibold">You</span>
        <span class="text-xs text-muted">{fmtDay(data.periodEnd)}</span>
      </p>
      {#if data.topWords.length}
        <p class="mt-1 text-[1.35rem] leading-snug font-medium break-words md:text-[2rem]">
          {data.topWords.map((w) => w.word).join(' ')}
        </p>
      {/if}

      {#if data.topEmoji.length}
        <ul class="mt-4 flex flex-wrap gap-2" aria-label="Your most-used emoji">
          {#each data.topEmoji as e, i}
            <li
              class="flex items-center gap-2 rounded-lg px-2.5 py-1.5 font-semibold num
                {i === 0 ? 'bg-mention/15 ring-1 ring-mention ring-inset' : 'bg-ink ring-1 ring-line ring-inset'}"
              title="{e.emoji} used {n(e.count)} times"
            >
              <span class={e.emoji.startsWith(':') ? 'text-sm text-muted' : 'text-xl leading-none'}>{e.emoji}</span>
              <span class={i === 0 ? 'text-mention' : 'text-muted'}>{n(e.count)}</span>
            </li>
          {/each}
        </ul>
      {/if}
    </div>
  </article>
</Split>

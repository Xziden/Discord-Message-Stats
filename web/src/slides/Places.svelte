<script lang="ts">
  import Avatar from '../lib/Avatar.svelte';
  import { n, pct, plural } from '../lib/format';
  import Split from '../lib/Split.svelte';
  import type { Ranked, Rewind } from '../lib/types';

  let { data }: { data: Rewind } = $props();

  const home = $derived(data.topServers[0] ?? data.topGroups[0]);
</script>

{#snippet list(title: string, items: Ranked[], shape: 'circle' | 'squircle')}
  <div>
    <p class="mb-3 text-sm font-semibold text-muted">{title}</p>
    <ol class="space-y-4">
      {#each items as place, i}
        <li class="relative flex items-center gap-4">
          <!-- The selected-server pill marks the top one -->
          {#if i === 0}
            <span class="absolute top-1/2 -left-4 h-10 w-1 -translate-y-1/2 rounded-r-full bg-paper" aria-hidden="true"></span>
          {/if}
          <Avatar name={place.name} size={52} {shape} />
          <div class="min-w-0 flex-1">
            <p class="truncate text-lg font-semibold">{place.name}</p>
            <p class="text-muted num">{n(place.count)} messages, {pct(place.count, data.total)}%</p>
          </div>
        </li>
      {/each}
    </ol>
  </div>
{/snippet}

<Split>
  {#snippet intro()}
    <h2 class="font-display text-[1.6rem] leading-[1.12] font-semibold tracking-tight text-balance md:text-[2.6rem]">
      {home.name} was home
    </h2>
    <p class="mt-4 text-muted md:text-lg">
      {#if data.serverCount}
        You posted in {n(data.serverCount)} {plural(data.serverCount, 'server')} this year, across
        {n(data.chats)} chats in total.
      {:else}
        No servers this year: you kept it to DMs and group chats.
      {/if}
    </p>
  {/snippet}

  <div class="grid gap-10 pl-4 lg:grid-cols-2">
    {#if data.topServers.length}
      {@render list('Servers', data.topServers, 'squircle')}
    {/if}
    {#if data.topGroups.length}
      {@render list('Group chats', data.topGroups, 'circle')}
    {/if}
  </div>
</Split>

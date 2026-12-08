<script lang="ts">
  import Avatar from '../lib/Avatar.svelte';
  import { n, pct, plural } from '../lib/format';
  import Split from '../lib/Split.svelte';
  import type { Rewind } from '../lib/types';

  let { data }: { data: Rewind } = $props();

  const top = $derived(data.topPeople[0]);
</script>

<Split>
  {#snippet intro()}
    <h2 class="font-display text-[1.6rem] leading-[1.12] font-semibold tracking-tight text-balance md:text-[2.6rem]">
      {top.name} got more of your messages than anyone
    </h2>
    <p class="mt-4 text-muted md:text-lg">
      {n(top.count)} messages, {pct(top.count, data.total)}% of your whole year. You DMed
      {n(data.people)} {plural(data.people, 'person', 'people')} in {data.year}.
    </p>
  {/snippet}

  <p class="mb-3 text-sm font-semibold text-muted">Direct messages</p>
  <ol class="space-y-0.5">
    {#each data.topPeople as person, i}
      <li class="flex items-center gap-3 rounded-lg px-3 {i === 0 ? 'bg-raised py-2.5' : 'py-1.5'}">
        <span class="w-5 text-center text-sm font-semibold text-muted num">{i + 1}</span>
        <Avatar name={person.name} size={i === 0 ? 44 : 30} />
        <div class="min-w-0 flex-1">
          <p class="truncate font-semibold {i === 0 ? 'text-lg' : 'text-base'}">{person.name}</p>
          <div class="mt-1 h-1 rounded-full bg-line/60">
            <div
              class="h-full rounded-full {i === 0 ? 'bg-mention' : 'bg-heat-3'}"
              style:width="{(100 * person.count) / top.count}%"
            ></div>
          </div>
        </div>
        <div class="w-20 text-right">
          <p class="text-sm font-semibold num">{n(person.count)}</p>
          <p class="text-xs text-muted num">{pct(person.count, data.total)}%</p>
        </div>
      </li>
    {/each}
  </ol>
</Split>

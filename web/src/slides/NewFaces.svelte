<script lang="ts">
  import Avatar from '../lib/Avatar.svelte';
  import { n, plural } from '../lib/format';
  import Split from '../lib/Split.svelte';
  import type { Rewind } from '../lib/types';

  let { data }: { data: Rewind } = $props();
</script>

<Split>
  {#snippet intro()}
    <p class="font-display text-[clamp(2.5rem,13vw,3.5rem)] leading-none font-bold tracking-tight num md:text-[6rem]">
      {n(data.newPeople)}
    </p>
    <h2 class="mt-3 font-display text-xl leading-snug font-semibold tracking-tight text-balance md:text-[1.9rem]">
      new {plural(data.newPeople, 'person', 'people')} in your DMs
    </h2>
    <p class="mt-3 text-muted md:text-lg">
      {data.newPeople === 1 ? 'Someone' : 'People'} you messaged for the first time in {data.year}.
      {#if data.topNewPeople.length > 1}These are the ones you kept talking to.{/if}
    </p>
  {/snippet}

  <ul class="space-y-3">
    {#each data.topNewPeople as person}
      <li class="flex items-center gap-4 rounded-xl bg-raised px-4 py-4">
        <Avatar name={person.name} size={48} />
        <div class="min-w-0 flex-1">
          <p class="flex items-center gap-2">
            <span class="truncate text-lg font-semibold">{person.name}</span>
            <span class="rounded-full bg-mention px-2 py-px text-xs font-bold text-mention-ink">new</span>
          </p>
          <p class="text-muted num">{n(person.count)} {plural(person.count, 'message')} this year</p>
        </div>
      </li>
    {/each}
  </ul>
</Split>

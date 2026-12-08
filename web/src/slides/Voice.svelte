<script lang="ts">
  import Avatar from '../lib/Avatar.svelte';
  import { fmtDay, fmtHours, n, pct, plural } from '../lib/format';
  import Split from '../lib/Split.svelte';
  import type { Rewind, Voice } from '../lib/types';

  let { data }: { data: Rewind } = $props();

  // App only shows this slide when there's voice data
  const v = $derived(data.voice as Voice);
  const topPerson = $derived(v.people[0]);
</script>

<Split>
  {#snippet intro()}
    <h2 class="font-display text-[1.6rem] leading-[1.12] font-semibold tracking-tight text-balance md:text-[2.6rem]">
      {fmtHours(v.hours)} in voice chat
    </h2>
    <p class="mt-4 text-muted md:text-lg">
      {n(v.sessions)} {plural(v.sessions, 'call')} on {n(v.days)} {plural(v.days, 'day')}.
      {#if v.speakingHours >= 1 / 60}
        You did the talking for <b class="text-paper">{fmtHours(v.speakingHours)}</b> of it.
      {/if}
    </p>
    <p class="mt-3 text-muted md:text-lg">
      Your longest call was <b class="text-paper">{fmtHours(v.longest.hours)}</b>, in {v.longest.place} on
      {fmtDay(v.longest.date)}.
    </p>
    {#if topPerson}
      <p class="mt-3 text-muted md:text-lg">
        You called <b class="text-paper">{topPerson.name}</b> the most, and had DM calls with
        {n(v.peopleCount)} {plural(v.peopleCount, 'person', 'people')}.
      </p>
    {/if}
  {/snippet}

  <div class="grid gap-10 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
    {#if v.people.length}
      <div>
        <p class="mb-3 text-sm font-semibold text-muted">DM calls, by person</p>
        <ol class="space-y-0.5">
          {#each v.people as person, i}
            <li class="flex items-center gap-3 rounded-lg px-3 {i === 0 ? 'bg-raised py-2.5' : 'py-1.5'}">
              <Avatar name={person.name} size={i === 0 ? 40 : 28} />
              <div class="min-w-0 flex-1">
                <p class="truncate font-semibold">{person.name}</p>
                <div class="mt-1 h-1 rounded-full bg-line/60">
                  <div
                    class="h-full rounded-full {i === 0 ? 'bg-mention' : 'bg-heat-3'}"
                    style:width="{(100 * person.hours) / topPerson.hours}%"
                  ></div>
                </div>
              </div>
              <p class="w-24 text-right text-sm font-semibold num">{fmtHours(person.hours)}</p>
            </li>
          {/each}
        </ol>
      </div>
    {/if}

    {#if v.places.length}
      <div>
        <p class="mb-3 text-sm font-semibold text-muted">Servers and group calls</p>
        <ol class="space-y-4">
          {#each v.places as place}
            <li class="flex items-center gap-3">
              <Avatar name={place.name} size={40} shape={place.kind === 'server' ? 'squircle' : 'circle'} />
              <div class="min-w-0 flex-1">
                <p class="truncate font-semibold">{place.name}</p>
                <p class="text-sm text-muted num">{fmtHours(place.hours)}, {pct(place.hours, v.hours)}%</p>
              </div>
            </li>
          {/each}
        </ol>
      </div>
    {/if}
  </div>
</Split>

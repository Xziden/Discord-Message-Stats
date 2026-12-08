<script lang="ts">
  import Avatar from '../lib/Avatar.svelte';
  import { fmtHour, fmtHours, MONTHS, n, plural } from '../lib/format';
  import type { Rewind } from '../lib/types';

  let { data, restart }: { data: Rewind; restart: () => void } = $props();

  const rows = $derived(
    [
      ['Messages', n(data.total)],
      data.topPeople[0] && ['Top person', data.topPeople[0].name],
      data.topServers[0] && ['Top server', data.topServers[0].name],
      data.voice && ['Voice chat', fmtHours(data.voice.hours)],
      data.voice?.people[0] && ['Top call', data.voice.people[0].name],
      ['Busiest month', MONTHS[data.busiestMonth - 1]],
      ['Peak hour', fmtHour(data.peakHour)],
      ['Longest streak', `${data.streak.days} ${plural(data.streak.days, 'day')}`],
      data.topWords[0] && ['Top word', data.topWords[0].word],
      data.topEmoji[0] && ['Top emoji', data.topEmoji[0].emoji],
    ].filter(Boolean) as [string, string][],
  );
</script>

<div class="flex h-full flex-col items-center justify-center overflow-y-auto px-6 py-8">
  <!-- Profile card: a screenshot-friendly summary of the whole year -->
  <div class="w-full max-w-[34rem] overflow-hidden rounded-2xl bg-night ring-1 ring-line">
    <div class="relative h-28 bg-mention">
      <span class="absolute right-5 bottom-3 font-display text-6xl leading-none font-bold tracking-tight text-mention-ink/85 num">
        {data.year}
      </span>
    </div>
    <div class="px-6 pb-6">
      <div class="relative -mt-11 w-fit rounded-full bg-night p-1.5">
        <Avatar name="You" size={76} />
      </div>
      <p class="mt-2 font-display text-2xl font-semibold tracking-tight">Your {data.year}</p>
      <p class="text-muted">{data.persona}, most active around {fmtHour(data.peakHour)}</p>

      <dl class="mt-5 grid grid-cols-2 gap-x-6 gap-y-4 rounded-xl bg-ink p-4">
        {#each rows as [label, value]}
          <div class="min-w-0">
            <dt class="text-xs font-semibold text-muted">{label}</dt>
            <dd class="truncate text-lg font-semibold num">{value}</dd>
          </div>
        {/each}
      </dl>
    </div>
  </div>

  <button
    class="relative z-20 mt-6 rounded-full bg-raised px-5 py-2.5 text-sm font-semibold ring-1 ring-line transition-colors hover:bg-line"
    onclick={restart}
  >
    Watch again
  </button>
  <p class="mt-3 text-center text-xs text-muted">Made on your computer from your Discord data. Nothing was uploaded.</p>
</div>

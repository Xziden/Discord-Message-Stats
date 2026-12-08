<script lang="ts">
  import { fmtHour, n, pct, WEEKDAYS } from '../lib/format';
  import Split from '../lib/Split.svelte';
  import type { Rewind } from '../lib/types';

  let { data }: { data: Rewind } = $props();

  const maxHour = $derived(Math.max(...data.hours, 1));
  const maxDay = $derived(Math.max(...data.weekdays, 1));
  const TICKS = [0, 3, 6, 9, 12, 15, 18, 21];
</script>

<Split>
  {#snippet intro()}
    <h2 class="font-display text-[1.9rem] leading-[1.08] font-semibold tracking-tight md:text-[3.25rem]">{data.persona}</h2>
    <p class="mt-4 text-muted md:text-lg">
      You were most active around <b class="text-paper">{fmtHour(data.peakHour)}</b>, and
      <b class="text-paper">{WEEKDAYS[data.favoriteWeekday]}s</b> were your day.
      {#if data.lateNight}
        {n(data.lateNight)} messages ({pct(data.lateNight, data.total)}%) went out between midnight and 5 AM.
      {/if}
    </p>
  {/snippet}

  <!-- 24 hours -->
  <div role="img" aria-label="Messages by hour of day, busiest at {fmtHour(data.peakHour)}">
    <div class="flex h-48 items-end gap-1">
      {#each data.hours as count, h}
        <div
          class="flex-1 rounded-t-[4px] {h === data.peakHour ? 'bg-mention' : 'bg-heat-3/70'}"
          style:height="{Math.max(count ? 3 : 0, (100 * count) / maxHour)}%"
          title="{fmtHour(h)}: {n(count)} messages"
        ></div>
      {/each}
    </div>
    <div class="relative mt-2 h-5 border-t border-line text-xs font-semibold text-muted">
      {#each TICKS as h}
        <span class="absolute top-1.5" style:left="{(100 * h) / 24}%">{fmtHour(h).replace(' ', '').toLowerCase()}</span>
      {/each}
    </div>
  </div>

  <!-- Weekdays -->
  <ul class="mt-10 grid grid-cols-7 gap-3" aria-label="Messages by day of the week">
    {#each data.weekdays as count, d}
      {@const fav = d === data.favoriteWeekday}
      <li class="flex flex-col items-center gap-2">
        <span class="flex h-24 w-full items-end rounded-md bg-heat-0">
          <span class="block w-full rounded-md {fav ? 'bg-mention' : 'bg-heat-2'}" style:height="{(100 * count) / maxDay}%"></span>
        </span>
        <span class="text-sm font-semibold {fav ? 'text-mention' : 'text-muted'}">{WEEKDAYS[d].slice(0, 3)}</span>
        <span class="-mt-1.5 text-xs text-muted num">{n(count)}</span>
      </li>
    {/each}
  </ul>
</Split>

<script lang="ts">
  import { fmtClock, fmtDay, MONTHS, n, parseDay, pct, plural } from '../lib/format';
  import Split from '../lib/Split.svelte';
  import type { Rewind } from '../lib/types';

  let { data }: { data: Rewind } = $props();

  const DAY_MS = 86_400_000;
  const dayOfYear = (y: number, m: number, d: number) => (Date.UTC(y, m - 1, d) - Date.UTC(y, 0, 1)) / DAY_MS;
  const daysInMonth = (y: number, m: number) => new Date(Date.UTC(y, m, 0)).getUTCDate();

  const lastDay = $derived.by(() => {
    const e = parseDay(data.periodEnd);
    return dayOfYear(e.y, e.m, e.d);
  });
  const busiest = $derived.by(() => {
    const b = parseDay(data.busiestDay.date);
    return dayOfYear(b.y, b.m, b.d);
  });

  // Four shades split at the quartiles of your active days, so one huge day doesn't wash out the rest
  const cuts = $derived.by(() => {
    const active = data.daily.filter((v) => v > 0).sort((a, b) => a - b);
    const q = (p: number) => active[Math.min(active.length - 1, Math.floor(p * active.length))] ?? 0;
    return [q(0.25), q(0.5), q(0.75)];
  });
  const level = (v: number) => (v === 0 ? 0 : v <= cuts[0] ? 1 : v <= cuts[1] ? 2 : v <= cuts[2] ? 3 : 4);
  const SHADES = ['bg-heat-0', 'bg-heat-1', 'bg-heat-2', 'bg-heat-3', 'bg-heat-4'];

  const rows = $derived(
    MONTHS.map((name, i) => {
      const m = i + 1;
      const len = daysInMonth(data.year, m);
      return {
        name: name.slice(0, 3),
        total: data.months[i],
        cells: Array.from({ length: 31 }, (_, d) => {
          if (d >= len) return null;
          const idx = dayOfYear(data.year, m, d + 1);
          return { day: d + 1, idx, value: data.daily[idx] ?? 0, future: idx > lastDay };
        }),
      };
    }),
  );
</script>

<Split>
  {#snippet intro()}
    <p class="font-display text-[clamp(2.5rem,13vw,3.5rem)] leading-none font-bold tracking-tight num md:text-[6rem]">
      {n(data.daysActive)}
    </p>
    <h2 class="mt-3 font-display text-xl font-semibold tracking-tight md:text-[1.9rem]">
      {plural(data.daysActive, 'day')} you showed up
    </h2>
    <p class="mt-3 text-muted md:text-lg">
      Out of {n(data.daysInPeriod)}{data.daysInPeriod < data.daily.length ? ' so far' : ''},
      {pct(data.daysActive, data.daysInPeriod)}%. Your longest run was
      <b class="text-paper">{data.streak.days} {plural(data.streak.days, 'day')}</b>{#if data.streak.days > 1}, {fmtDay(data.streak.start)} to {fmtDay(data.streak.end)}{/if}.
    </p>

    <dl class="mt-8 grid grid-cols-2 gap-6">
      <div>
        <dt class="text-sm text-muted">Busiest day</dt>
        <dd class="mt-0.5 flex items-center gap-2 text-lg font-semibold">
          <span class="size-3 rounded-[3px] bg-mention" aria-hidden="true"></span>{fmtDay(data.busiestDay.date)}
        </dd>
        <dd class="text-sm text-muted">{n(data.busiestDay.count)} messages, mostly to {data.busiestDay.chat}</dd>
      </div>
      <div>
        <dt class="text-sm text-muted">First message</dt>
        <dd class="mt-0.5 text-lg font-semibold">{fmtDay(data.firstMessage.at)}, {fmtClock(data.firstMessage.at)}</dd>
        <dd class="text-sm text-muted">to {data.firstMessage.chat}</dd>
      </div>
    </dl>
  {/snippet}

  <!-- One row per month, one square per day -->
  <div role="img" aria-label="Messages per day across {data.year}, one row per month">
    <div class="space-y-1">
      {#each rows as row, i}
        {@const top = i + 1 === data.busiestMonth}
        <div class="flex items-center gap-3">
          <span class="w-8 shrink-0 text-xs font-semibold {top ? 'text-mention' : 'text-muted'}">{row.name}</span>
          <div class="grid flex-1 grid-cols-[repeat(31,minmax(0,1fr))] gap-[3px]">
            {#each row.cells as cell}
              {#if cell === null}
                <span></span>
              {:else if cell.future}
                <span class="aspect-square rounded-[3px] ring-1 ring-line/60 ring-inset"></span>
              {:else}
                <span
                  class="aspect-square rounded-[3px] {cell.idx === busiest ? 'bg-mention' : SHADES[level(cell.value)]}"
                  title="{row.name} {cell.day}: {n(cell.value)} {plural(cell.value, 'message')}"
                ></span>
              {/if}
            {/each}
          </div>
          <span class="w-12 shrink-0 text-right text-xs num {top ? 'font-bold text-mention' : 'text-muted'}">{n(row.total)}</span>
        </div>
      {/each}
    </div>

    <div class="mt-4 flex items-center justify-end gap-1.5 pr-[3.75rem] text-xs text-muted" aria-hidden="true">
      Fewer
      {#each SHADES as shade}<span class="size-3 rounded-[3px] {shade}"></span>{/each}
      More
    </div>
  </div>
</Split>

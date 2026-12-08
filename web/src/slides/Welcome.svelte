<script module lang="ts">
  // The typing animation plays once per page load; coming back to this slide shows the sent message.
  let played = false;
</script>

<script lang="ts">
  import { onMount } from 'svelte';
  import { fly } from 'svelte/transition';
  import Avatar from '../lib/Avatar.svelte';
  import { fmtDay, MONTHS, n, parseDay, plural, prefersReducedMotion } from '../lib/format';
  import type { Rewind } from '../lib/types';

  let { data }: { data: Rewind } = $props();

  const channel = $derived(`rewind-${data.year}`);
  const line = $derived(`I sent ${n(data.total)} ${plural(data.total, 'message')} this year`);
  const end = $derived(parseDay(data.periodEnd));

  let typed = $state('');
  let sent = $state(false);

  onMount(() => {
    if (played || prefersReducedMotion()) {
      sent = true;
      return;
    }
    played = true;
    const timers: number[] = [];
    const start = 700;
    const perChar = 42;
    for (let i = 1; i <= line.length; i++) {
      timers.push(window.setTimeout(() => (typed = line.slice(0, i)), start + i * perChar));
    }
    timers.push(window.setTimeout(() => {
      sent = true;
      typed = '';
    }, start + line.length * perChar + 450));
    return () => timers.forEach(clearTimeout);
  });

  const change = $derived.by(() => {
    if (data.changePct === null) return null;
    const v = Math.round(Math.abs(data.changePct));
    if (v === 0) return `Exactly as chatty as ${data.year - 1}`;
    return `${v}% ${data.changePct > 0 ? 'more' : 'fewer'} than ${data.year - 1}`;
  });
</script>

<div class="flex h-full flex-col">
  <!-- Chat log, anchored to the bottom like a real channel -->
  <div class="flex min-h-0 flex-1 flex-col justify-end gap-6 overflow-hidden px-4 pb-4 md:gap-8 md:px-10 md:pb-6">
    <div>
      <div class="grid size-16 place-items-center rounded-full bg-raised text-4xl text-muted md:size-20 md:text-5xl" aria-hidden="true">#</div>
      <h1 class="mt-4 font-display text-[1.65rem] leading-[1.15] font-semibold tracking-tight text-balance md:text-[2.5rem]">
        Welcome to #{channel}
      </h1>
      <p class="mt-2 max-w-[34ch] text-muted md:max-w-[52ch] md:text-lg">
        This is the start of your year on Discord, rebuilt from every message you sent in {data.year}.
      </p>
    </div>

    <div class="flex items-center gap-3 text-xs font-semibold text-muted" aria-hidden="true">
      <span class="h-px flex-1 bg-line"></span>
      {MONTHS[end.m - 1]} {end.d}, {end.y}
      <span class="h-px flex-1 bg-line"></span>
    </div>

    {#if sent}
      <article class="flex max-w-3xl gap-3 md:gap-4" in:fly={{ y: 14, duration: prefersReducedMotion() ? 0 : 320 }}>
        <Avatar name="You" size={44} />
        <div class="min-w-0 flex-1">
          <p class="flex items-baseline gap-2">
            <span class="font-semibold">You</span>
            <span class="text-xs text-muted">{fmtDay(data.periodEnd)}</span>
          </p>
          <p class="font-display mt-1 text-[clamp(2.75rem,15vw,4.25rem)] leading-[0.95] font-bold tracking-tight num md:text-[6.5rem]">
            {n(data.total)}
          </p>
          <p class="mt-1 text-lg md:text-xl">{plural(data.total, 'message')} this year</p>

          <!-- Embed: mention-yellow bar marks it as about you -->
          <div class="mt-3 max-w-lg rounded-r-md border-l-4 border-mention bg-raised px-3 py-2.5 text-[0.95rem] leading-relaxed md:mt-4 md:px-4 md:py-3 md:text-base">
            {#if change}<p class="font-semibold">{change}</p>{/if}
            <p>{n(data.words)} words, about {n(data.avgWords)} per message</p>
            <p>Around {n(data.perActiveDay)} a day on the days you showed up</p>
            {#if data.files}<p>{n(data.files)} {plural(data.files, 'file')} shared</p>{/if}
          </div>
        </div>
      </article>
    {/if}
  </div>

  <!-- Composer -->
  <div class="shrink-0 px-4 pb-4 md:px-10 md:pb-6">
    <p class="flex h-5 items-center gap-1.5 text-xs text-muted" aria-hidden="true">
      {#if typed && !sent}
        <span class="flex gap-0.5">
          <span class="typing-dot size-1 rounded-full bg-paper"></span>
          <span class="typing-dot size-1 rounded-full bg-paper [animation-delay:150ms]"></span>
          <span class="typing-dot size-1 rounded-full bg-paper [animation-delay:300ms]"></span>
        </span>
        <span><b class="text-paper">You</b> are typing…</span>
      {/if}
    </p>
    <div class="mt-1 rounded-lg bg-raised px-4 py-3 text-[0.95rem]">
      {#if typed}
        <span>{typed}</span><span class="caret ml-px inline-block h-[1.1em] w-px translate-y-[0.2em] bg-paper"></span>
      {:else if sent}
        <span class="text-muted"><span class="md:hidden">Tap to keep going</span><span class="hidden md:inline">Press → or Next to keep going</span></span>
      {:else}
        <span class="text-muted">Message #{channel}</span>
      {/if}
    </div>
  </div>
</div>

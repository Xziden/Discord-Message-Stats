<script lang="ts">
  import type { Component } from 'svelte';
  import { fade } from 'svelte/transition';
  import Avatar from './lib/Avatar.svelte';
  import { prefersReducedMotion } from './lib/format';
  import type { Rewind } from './lib/types';
  import Days from './slides/Days.svelte';
  import Hours from './slides/Hours.svelte';
  import NewFaces from './slides/NewFaces.svelte';
  import People from './slides/People.svelte';
  import Places from './slides/Places.svelte';
  import Profile from './slides/Profile.svelte';
  import Voice from './slides/Voice.svelte';
  import Welcome from './slides/Welcome.svelte';
  import Words from './slides/Words.svelte';

  type SlideProps = { data: Rewind; restart: () => void };
  type Slide = { channel: string; topic: string; component: Component<SlideProps> };

  let { data }: { data: Rewind | null } = $props();

  const slides: Slide[] = $derived.by(() => {
    if (!data) return [];
    const all: (Slide | false)[] = [
      { channel: `rewind-${data.year}`, topic: 'Your year in messages', component: Welcome },
      data.topPeople.length > 0 && { channel: 'your-people', topic: 'Who you talked to most', component: People },
      (data.topServers.length > 0 || data.topGroups.length > 0) && {
        channel: 'your-places', topic: 'Where you hung out', component: Places,
      },
      Boolean(data.voice) && { channel: 'voice-chat', topic: 'Time on voice', component: Voice },
      { channel: 'your-days', topic: `Every day of ${data.year}`, component: Days },
      { channel: 'your-hours', topic: 'When you were around', component: Hours },
      data.newPeople > 0 && { channel: 'new-faces', topic: 'People you met this year', component: NewFaces },
      (data.topWords.length > 0 || data.topEmoji.length > 0) && {
        channel: 'your-words', topic: 'What you kept saying', component: Words,
      },
      { channel: 'your-year', topic: 'The whole year on one card', component: Profile },
    ];
    return all.filter((s): s is Slide => Boolean(s));
  });

  // The URL hash (#1, #2, ...) tracks the slide, so a refresh keeps your place
  const fromHash = Number(location.hash.match(/^#(\d+)$/)?.[1] ?? 1);
  let index = $state(Math.max(0, fromHash - 1));
  let furthest = $state(0);
  $effect(() => {
    if (index > slides.length - 1) index = Math.max(0, slides.length - 1);
    furthest = Math.max(furthest, index);
    history.replaceState(null, '', `#${index + 1}`);
  });
  const current = $derived(slides[Math.min(index, slides.length - 1)]);
  const duration = prefersReducedMotion() ? 0 : 200;

  const next = () => (index = Math.min(index + 1, slides.length - 1));
  const prev = () => (index = Math.max(index - 1, 0));
  const restart = () => (index = 0);

  function onkeydown(e: KeyboardEvent) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const onButton = e.target instanceof HTMLButtonElement;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === 'PageDown' || (e.key === ' ' && !onButton)) {
      e.preventDefault();
      next();
    } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp' || e.key === 'PageUp') {
      e.preventDefault();
      prev();
    } else if (e.key === 'Home') {
      restart();
    } else if (e.key === 'End') {
      index = slides.length - 1;
    }
  }

  $effect(() => {
    if (data) document.title = `Discord Rewind ${data.year}`;
  });
</script>

<svelte:window {onkeydown} />

<main class="grid min-h-dvh place-items-center md:p-6">
  {#if !data}
    <div class="max-w-md px-6 text-center">
      <h1 class="font-display text-xl font-semibold">This page has no Rewind data yet</h1>
      <p class="mt-3 text-muted">
        Open the file that <code class="text-paper">python rewind.py</code> writes to
        <code class="text-paper">output/rewind_&lt;year&gt;.html</code>. This one is the empty template.
      </p>
    </div>
  {:else}
    <div
      class="flex h-dvh w-full overflow-hidden bg-ink md:h-[min(780px,calc(100dvh-3rem))] md:w-[min(1280px,calc(100vw-3rem))] md:rounded-[22px] md:shadow-[0_40px_100px_-30px_rgb(0_0_0/0.7)] md:ring-1 md:ring-line"
    >
      <!-- Channel list: the slides, as channels. Unvisited ones stay bright like unread channels. -->
      <nav class="hidden w-64 shrink-0 flex-col bg-night md:flex" aria-label="Slides">
        <div class="flex h-14 items-center border-b border-line/70 px-5">
          <span class="font-display text-[0.95rem] font-semibold tracking-tight">Discord Rewind {data.year}</span>
        </div>
        <ul class="flex-1 space-y-0.5 overflow-y-auto px-2 py-4">
          {#each slides as slide, i}
            {@const unread = i > furthest}
            <li>
              <button
                class="flex w-full items-center gap-2 rounded-md px-2.5 py-1.5 text-left transition-colors
                  {i === index ? 'bg-raised text-paper' : unread ? 'font-semibold text-paper hover:bg-raised/60' : 'text-muted hover:bg-raised/60 hover:text-paper'}"
                aria-current={i === index ? 'page' : undefined}
                onclick={() => (index = i)}
              >
                <span class="text-lg leading-none opacity-70" aria-hidden="true">#</span>
                <span class="truncate">{slide.channel}</span>
              </button>
            </li>
          {/each}
        </ul>
        <div class="flex items-center gap-3 border-t border-line/70 bg-night px-3 py-3">
          <Avatar name="You" size={36} />
          <div class="min-w-0 leading-tight">
            <p class="font-semibold">You</p>
            <p class="truncate text-sm text-muted">{data.persona}</p>
          </div>
        </div>
      </nav>

      <section aria-label="Discord Rewind {data.year}" class="flex min-w-0 flex-1 flex-col">
        <!-- Small screens: progress segments instead of the channel list -->
        <div class="flex gap-1 px-3 pt-3 md:hidden" aria-hidden="true">
          {#each slides as _, i}
            <div class="h-[3px] flex-1 rounded-full {i <= index ? 'bg-paper' : 'bg-paper/20'}"></div>
          {/each}
        </div>

        <header class="flex h-14 shrink-0 items-center gap-3 border-b border-line/70 px-5">
          <span class="text-2xl leading-none text-muted" aria-hidden="true">#</span>
          <span class="font-semibold">{current.channel}</span>
          <span class="hidden h-5 w-px bg-line md:block" aria-hidden="true"></span>
          <span class="hidden truncate text-muted md:block">{current.topic}</span>
          <div class="ml-auto hidden items-center gap-2 md:flex">
            <span class="mr-2 text-sm text-muted num">{index + 1} of {slides.length}</span>
            <button
              class="rounded-md px-3 py-1.5 text-sm font-semibold ring-1 ring-line transition-colors hover:bg-raised disabled:opacity-40 disabled:hover:bg-transparent"
              disabled={index === 0}
              onclick={prev}
            >Previous</button>
            <button
              class="rounded-md bg-paper px-3 py-1.5 text-sm font-semibold text-ink transition-colors hover:bg-white disabled:opacity-40"
              disabled={index === slides.length - 1}
              onclick={next}
            >Next</button>
          </div>
        </header>

        <div class="relative min-h-0 flex-1">
          <!-- Small screens: tap zones (left third back, rest forward) -->
          <button class="absolute inset-y-0 left-0 z-10 w-1/3 md:hidden" aria-label="Previous" onclick={prev}></button>
          <button class="absolute inset-y-0 right-0 z-10 w-2/3 md:hidden" aria-label="Next" onclick={next}></button>

          {#key index}
            <div class="absolute inset-0" in:fade={{ duration }} aria-live="polite">
              <current.component {data} {restart} />
            </div>
          {/key}
        </div>
      </section>
    </div>
  {/if}
</main>

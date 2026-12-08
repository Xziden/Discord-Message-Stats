<script lang="ts">
  import { avatarColor, initials } from './format';

  let {
    name,
    size = 40,
    shape = 'circle',
  }: { name: string; size?: number; shape?: 'circle' | 'squircle' } = $props();
</script>

<span
  aria-hidden="true"
  class="font-display grid shrink-0 place-items-center font-semibold text-ink select-none"
  class:rounded-full={shape === 'circle'}
  style:width="{size}px"
  style:height="{size}px"
  style:border-radius={shape === 'squircle' ? `${size * 0.32}px` : undefined}
  style:background={avatarColor(name)}
  style:font-size="{Math.round(size * 0.36)}px"
>
  {initials(name)}
</span>

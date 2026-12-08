import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';

// Builds to one self-contained dist/index.html (JS, CSS and fonts inlined).
// rewind.py fills in the __REWIND_DATA__ placeholder with your stats, so the
// generated page works offline straight from file:// and never makes a request.
export default defineConfig({
  plugins: [tailwindcss(), svelte(), viteSingleFile()],
  build: { modulePreload: { polyfill: false } },
});

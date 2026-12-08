import { mount } from 'svelte';
import App from './App.svelte';
import './app.css';
import type { Rewind } from './lib/types';

async function loadData(): Promise<Rewind | null> {
  // rewind.py replaces the placeholder inside #rewind-data with the real stats.
  try {
    return JSON.parse(document.getElementById('rewind-data')?.textContent ?? '');
  } catch {
    // Still the placeholder: fall through.
  }
  // `pnpm dev` only: synthetic sample data. Stripped from production builds.
  if (import.meta.env.DEV) return (await import('./sample.json')).default as Rewind;
  return null;
}

const data = await loadData();
mount(App, { target: document.getElementById('app')!, props: { data } });

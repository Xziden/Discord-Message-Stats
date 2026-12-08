export const MONTHS = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
];
export const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

export const n = (value: number) => Math.round(value).toLocaleString('en-US');

export const pct = (part: number, whole: number) => (whole ? Math.round((100 * part) / whole) : 0);

export const plural = (count: number, one: string, many = `${one}s`) => (count === 1 ? one : many);

/** "2026-09-30" -> { y, m, d } without going through Date (which would shift time zones). */
export function parseDay(iso: string) {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number);
  return { y, m, d };
}

export function fmtDay(iso: string) {
  const { m, d } = parseDay(iso);
  return `${MONTHS[m - 1].slice(0, 3)} ${d}`;
}

export function fmtHour(h: number) {
  return `${h % 12 || 12} ${h < 12 ? 'AM' : 'PM'}`;
}

/** "2026-01-01T01:36" -> "1:36 AM" */
export function fmtClock(isoDateTime: string) {
  const [h, min] = isoDateTime.slice(11, 16).split(':').map(Number);
  return `${h % 12 || 12}:${String(min).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
}

/** Up to two letters for an avatar: "Cool Server" -> "CS", "alice" -> "A". */
export function initials(name: string) {
  const words = name.replace(/[#@_.\-]+/g, ' ').trim().split(/\s+/).filter(Boolean);
  const letters = words.slice(0, 2).map((w) => Array.from(w)[0]);
  return (letters.join('') || '?').toUpperCase();
}

// Avatar fills, picked from the name so a person keeps their colour on every slide.
const AVATARS = ['#b9a7ff', '#ff8f7a', '#5fd4c4', '#7ab8ff', '#ff8fc8', '#a6e07a'];

export function avatarColor(name: string) {
  let hash = 0;
  for (const ch of name) hash = (hash * 31 + ch.codePointAt(0)!) >>> 0;
  return AVATARS[hash % AVATARS.length];
}

export const prefersReducedMotion = () =>
  typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;

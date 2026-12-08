// Shape of the JSON that rewind.py (to_payload) bakes into the page.
// Dates are local-time ISO strings: "YYYY-MM-DD", or "YYYY-MM-DDTHH:MM" for firstMessage.at.

export interface Ranked {
  name: string;
  count: number;
}

export interface Rewind {
  year: number;
  total: number;
  prevTotal: number;
  changePct: number | null;
  words: number;
  avgWords: number;
  files: number;
  daysActive: number;
  daysInPeriod: number;
  periodEnd: string;
  perActiveDay: number;
  streak: { days: number; start: string; end: string };
  busiestDay: { date: string; count: number; chat: string };
  /** Messages per day, Jan 1 to Dec 31 of `year`. */
  daily: number[];
  /** Messages per month, January first. */
  months: number[];
  /** 1 to 12 */
  busiestMonth: number;
  /** Monday first. */
  weekdays: number[];
  /** 0 = Monday */
  favoriteWeekday: number;
  hours: number[];
  peakHour: number;
  persona: string;
  lateNight: number;
  chats: number;
  people: number;
  serverCount: number;
  topPeople: Ranked[];
  topServers: Ranked[];
  topGroups: Ranked[];
  newPeople: number;
  topNewPeople: Ranked[];
  topWords: { word: string; count: number }[];
  topEmoji: { emoji: string; count: number }[];
  firstMessage: { at: string; chat: string };
}

// Shape of the JSON that rewind.py (to_payload) bakes into the page.
// Dates are local-time ISO strings: "YYYY-MM-DD", or "YYYY-MM-DDTHH:MM" for firstMessage.at.

export interface Ranked {
  name: string;
  count: number;
}

/** Voice chat during the year. Only DM calls can be tied to a person: the export doesn't
 * record who else was in a server voice channel, so those are grouped by server. */
export interface Voice {
  hours: number;
  sessions: number;
  days: number;
  speakingHours: number;
  longest: { hours: number; date: string; place: string };
  /** How many people you had DM calls with. */
  peopleCount: number;
  people: { name: string; hours: number }[];
  places: { name: string; kind: 'server' | 'group'; hours: number }[];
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
  /** null when the export has no voice activity for this year (or no Activity folder). */
  voice?: Voice | null;
}

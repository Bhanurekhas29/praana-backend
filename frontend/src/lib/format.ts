/**
 * Dates and times for the app.
 *
 * Classes are scheduled in Indian Standard Time (IST, UTC+5:30, no daylight saving), and the API says
 * which "day" a class belongs to in IST. So times and days here are worked out in IST with plain
 * arithmetic, the same on every phone, instead of relying on the phone's time zone or on Intl support.
 * No React or Expo imports, so it can be tested on its own.
 */

const IST_OFFSET_MS = 330 * 60 * 1000;
const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** The same moment, shifted so that its UTC fields read as Indian clock time. */
function ist(ms: number): Date {
  return new Date(ms + IST_OFFSET_MS);
}

/** "2026-12-10": the Indian calendar day of a moment. */
export function istDay(iso: string): string {
  return ist(new Date(iso).getTime()).toISOString().slice(0, 10);
}

/** Today's Indian calendar day. */
export function istToday(now: number = Date.now()): string {
  return ist(now).toISOString().slice(0, 10);
}

/** "7:00 AM" in Indian time. */
export function timeOf(iso: string): string {
  const d = ist(new Date(iso).getTime());
  const h = d.getUTCHours();
  const m = d.getUTCMinutes();
  return `${h % 12 || 12}:${String(m).padStart(2, '0')} ${h >= 12 ? 'PM' : 'AM'}`;
}

function parseDay(day: string): number {
  const [y, m, d] = day.split('-').map(Number);
  return Date.UTC(y, m - 1, d);
}

/** The Indian day `n` days after `day` ("2026-12-31" + 1 = "2027-01-01"). */
export function addDays(day: string, n: number): string {
  return new Date(parseDay(day) + n * 86400000).toISOString().slice(0, 10);
}

export interface StripDay {
  date: string; // 2026-12-10
  weekday: string; // Thu
  number: number; // 10
}

/** The day buttons: `count` days in a row starting at `from`. */
export function weekStrip(from: string, count = 7): StripDay[] {
  return Array.from({ length: count }, (_, i) => {
    const date = addDays(from, i);
    const d = new Date(parseDay(date));
    return { date, weekday: DAYS[d.getUTCDay()], number: d.getUTCDate() };
  });
}

/** "Today", "Tomorrow", or "Fri 28 Nov". */
export function dayLabel(iso: string, now: number = Date.now()): string {
  const day = istDay(iso);
  const today = istToday(now);
  if (day === today) return 'Today';
  if (day === addDays(today, 1)) return 'Tomorrow';
  const d = new Date(parseDay(day));
  return `${DAYS[d.getUTCDay()]} ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`;
}

/** Puts items under their Indian day, earliest first. */
export function groupByDay<T extends { starts_at: string }>(items: T[]): Record<string, T[]> {
  const groups: Record<string, T[]> = {};
  for (const item of [...items].sort((a, b) => a.starts_at.localeCompare(b.starts_at))) {
    (groups[istDay(item.starts_at)] ??= []).push(item);
  }
  return groups;
}

/** Greeting by the hour on the member's own phone clock. */
export function greeting(now: Date = new Date()): string {
  const h = now.getHours();
  return h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening';
}

/** "1 Dec 2026" */
export function dateOf(iso: string): string {
  const d = ist(new Date(iso).getTime());
  return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
}

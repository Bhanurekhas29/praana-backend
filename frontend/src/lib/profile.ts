// Words and checks for the Profile screen. No React in here, so it is easy to test.

/** The letter in the round avatar */
export function initial(name: string | null | undefined, email = ''): string {
  const source = (name ?? '').trim() || email.trim();
  return source ? source[0].toUpperCase() : '?';
}

const BADGE_EMOJI: Record<string, string> = {
  seedling: '🌱', flame: '🔥', sunrise: '🌅', star: '⭐', target: '🎯', lotus: '🧘',
};

/** The API sends an icon name (for example "flame"). Unknown names get a medal. */
export function badgeEmoji(icon: string): string {
  return BADGE_EMOJI[icon] ?? '🏅';
}

/** 142 -> "142", 1250 -> "1.3k", 15000 -> "15k" (so a big number never breaks the stat box) */
export function compactNumber(n: number): string {
  const safe = Number.isFinite(n) && n > 0 ? Math.floor(n) : 0;
  if (safe < 1000) return String(safe);
  if (safe < 10_000) return `${(safe / 1000).toFixed(1).replace(/\.0$/, '')}k`;
  return `${Math.floor(safe / 1000)}k`;
}

/** The height of a bar in the week chart. Rest days get a small stub. */
export function barHeight(minutes: number, biggest: number, max = 56): number {
  if (!(minutes > 0)) return 6;
  const top = Math.max(30, biggest);
  return Math.max(14, Math.min(max, (minutes / top) * max));
}

/** "07:00" -> "7:00 AM", "18:30" -> "6:30 PM". Anything odd comes back as it was. */
export function timeLabel(hhmm: string): string {
  const m = /^(\d{1,2}):(\d{2})/.exec(hhmm ?? '');
  if (!m) return hhmm ?? '';
  const h = Number(m[1]);
  const min = m[2];
  if (h > 23 || Number(min) > 59) return hhmm;
  const suffix = h >= 12 ? 'PM' : 'AM';
  return `${h % 12 === 0 ? 12 : h % 12}:${min} ${suffix}`;
}

/** The times a member can pick for the daily reminder */
export const REMINDER_TIMES = ['05:30', '06:30', '07:00', '08:00', '18:00', '21:00'];

/** The API answers times as "HH:MM" (it can also send "HH:MM:SS") */
export function normalizeTime(value: string): string {
  const m = /^(\d{2}):(\d{2})/.exec(value ?? '');
  return m ? `${m[1]}:${m[2]}` : value;
}

export interface ProfileInput {
  name: string;
  email: string;
  phone: string;
}
export type ProfileErrors = Partial<Record<keyof ProfileInput, string>>;

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

/** Checks before sending. The server checks again and can still say "email already used". */
export function checkProfile(input: ProfileInput): ProfileErrors {
  const errors: ProfileErrors = {};
  if (!input.name.trim()) errors.name = 'Enter your name.';
  else if (input.name.trim().length > 120) errors.name = 'This name is too long.';
  if (!input.email.trim()) errors.email = 'Enter your email.';
  else if (!EMAIL.test(input.email.trim())) errors.email = 'Enter a valid email, like name@example.com.';
  const phone = input.phone.trim();
  if (phone) {
    const digits = phone.replace(/\D/g, '');
    if (!/^[+\d\s()-]+$/.test(phone) || digits.length < 7 || digits.length > 15) errors.phone = 'Enter a valid phone number or leave it empty.';
  }
  return errors;
}

/** Only the fields that changed, so the server is not asked to change what did not change. */
export function changedFields(before: ProfileInput, after: ProfileInput): Partial<ProfileInput> {
  const out: Partial<ProfileInput> = {};
  if (after.name.trim() !== before.name.trim()) out.name = after.name.trim();
  if (after.email.trim().toLowerCase() !== before.email.trim().toLowerCase()) out.email = after.email.trim();
  if (after.phone.trim() !== before.phone.trim()) out.phone = after.phone.trim();
  return out;
}

export function planBadgeText(plan: 'free' | 'pro'): string {
  return plan === 'pro' ? 'PRO MEMBER' : 'FREE PLAN';
}

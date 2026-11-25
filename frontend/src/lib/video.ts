/**
 * Video helpers. The admin pastes a normal YouTube, Vimeo or Bunny link; the app needs the "embed"
 * version of it to play inside a screen. No React or Expo imports, so it can be tested on its own.
 */

export interface Embed {
  url: string; // the address to load inside the player
  provider: 'youtube' | 'vimeo' | 'bunny';
}

const ID = /^[A-Za-z0-9_-]{4,64}$/; // video ids are letters, digits, "_" and "-". Anything else is refused.

function hostOf(u: URL): string {
  return u.hostname.toLowerCase().replace(/^(www|m)\./, '');
}

function startOf(u: URL): number {
  // youtube links can carry a start time: ?t=90 or ?t=90s
  const raw = u.searchParams.get('t') ?? u.searchParams.get('start');
  const n = raw ? parseInt(raw, 10) : 0;
  return Number.isFinite(n) && n > 0 ? n : 0;
}

/**
 * Turns the pasted link into something that can be shown in a player, starting at `startSeconds`.
 * Returns null for any other website, or for a link that does not look right, so the app can offer
 * "Open in browser" instead of loading an unknown page inside the app.
 */
export function embedFor(link: string, startSeconds = 0): Embed | null {
  let u: URL;
  try {
    u = new URL(link.trim());
  } catch {
    return null;
  }
  if (u.protocol !== 'https:') return null;
  const host = hostOf(u);
  const start = Math.max(0, Math.floor(startSeconds)) || startOf(u);
  const parts = u.pathname.split('/').filter(Boolean);

  // ---- YouTube
  if (host === 'youtu.be' || host === 'youtube.com' || host === 'youtube-nocookie.com') {
    let id: string | undefined;
    if (host === 'youtu.be') id = parts[0];
    else if (parts[0] === 'watch') id = u.searchParams.get('v') ?? undefined;
    else if (['embed', 'shorts', 'live', 'v'].includes(parts[0])) id = parts[1];
    if (!id || !ID.test(id)) return null;
    const q = new URLSearchParams({ autoplay: '1', playsinline: '1', rel: '0', modestbranding: '1' });
    if (start) q.set('start', String(start));
    return { provider: 'youtube', url: `https://www.youtube.com/embed/${id}?${q.toString()}` };
  }

  // ---- Vimeo
  if (host === 'vimeo.com' || host === 'player.vimeo.com') {
    const id = parts[0] === 'video' ? parts[1] : parts.find((p) => /^\d+$/.test(p));
    if (!id || !/^\d{3,12}$/.test(id)) return null;
    const hash = u.searchParams.get('h') ?? parts.find((p) => /^[a-f0-9]{8,}$/.test(p) && p !== id); // private (unlisted) videos
    const q = new URLSearchParams({ autoplay: '1', playsinline: '1' });
    if (hash && /^[a-f0-9]{8,}$/.test(hash)) q.set('h', hash);
    return { provider: 'vimeo', url: `https://player.vimeo.com/video/${id}?${q.toString()}${start ? `#t=${start}s` : ''}` };
  }

  // ---- Bunny Stream: iframe.mediadelivery.net/play/{library}/{video} or /embed/{library}/{video}
  if (host === 'iframe.mediadelivery.net' && ['play', 'embed'].includes(parts[0])) {
    const [, library, video] = parts;
    if (!library || !video || !/^\d+$/.test(library) || !/^[a-f0-9-]{16,}$/i.test(video)) return null;
    const q = new URLSearchParams({ autoplay: 'true', preload: 'true' });
    if (start) q.set('t', String(start));
    return { provider: 'bunny', url: `https://iframe.mediadelivery.net/embed/${library}/${video}?${q.toString()}` };
  }

  return null;
}

/** Only these sites may be loaded inside the player (used to block the player from wandering off). */
export function isPlayerHost(url: string): boolean {
  try {
    const h = new URL(url).hostname.toLowerCase();
    return ['www.youtube.com', 'youtube.com', 'www.youtube-nocookie.com', 'player.vimeo.com', 'iframe.mediadelivery.net'].includes(h);
  } catch {
    return false;
  }
}

/** 750 -> "12:30", 3725 -> "1:02:05" */
export function clock(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const r = s % 60;
  const mm = h ? String(m).padStart(2, '0') : String(m);
  return `${h ? `${h}:` : ''}${mm}:${String(r).padStart(2, '0')}`;
}

/** Where watching has got to, never past the end of the video. */
export function clampSeconds(seconds: number, duration: number): number {
  const s = Math.max(0, Math.floor(seconds));
  return duration > 0 ? Math.min(s, duration) : s;
}

/** Whole minutes to log as practice for a video of this length (at least 1, as the server asks for). */
export function practiceMinutes(durationSeconds: number): number {
  return Math.min(240, Math.max(1, Math.round(durationSeconds / 60)));
}

/** "40%" bar width helper */
export function percent(seconds: number, duration: number): number {
  if (!duration) return 0;
  return Math.min(100, Math.round((Math.max(0, seconds) * 100) / duration));
}

/** "10 videos · 5 free", or "1 video · 1 free" */
export function videoCountLine(total: number, free: number): string {
  return `${total} ${total === 1 ? 'video' : 'videos'} · ${free} free`;
}

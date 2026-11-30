/** What the filter chips mean when they are sent to the API. */
export const ALL = 'All';
export const FREE = 'Free';
export const YOUTUBE = 'YouTube';

export function asanaQuery(filter: string, search: string, limit = 100, offset = 0): Record<string, string | number | undefined> {
  const q = search.trim();
  return {
    category: filter === ALL || filter === FREE || filter === YOUTUBE ? undefined : filter,
    access: filter === FREE ? 'free' : undefined,
    provider: filter === YOUTUBE ? 'youtube' : undefined,
    q: q || undefined,
    limit,
    offset,
  };
}

/** "10 poses · 4 free", or "1 pose" when there is just one. */
export function countLine(total: number, free: number): string {
  return `${total} ${total === 1 ? 'pose' : 'poses'} · ${free} free`;
}

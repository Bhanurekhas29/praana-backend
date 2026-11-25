/** Gallery helpers. No React or Expo imports, so they can be tested on their own. */

/**
 * Photos come in any shape, so tiles get a height from a small set, chosen from the photo's id.
 * The same photo always gets the same height, so the wall does not jump around when more photos load.
 */
const HEIGHTS = [190, 150, 170, 210, 160, 130, 200, 140];

export function tileHeight(id: number): number {
  return HEIGHTS[Math.abs(Math.trunc(id)) % HEIGHTS.length];
}

/**
 * Splits tiles into columns like a photo wall: each new tile goes under the shortest column,
 * so the columns end up about the same length. Returns the index of each tile, in order, per column.
 */
export function masonry(heights: number[], columns = 2, gap = 12): number[][] {
  const cols: number[][] = Array.from({ length: columns }, () => []);
  const used = new Array<number>(columns).fill(0);
  heights.forEach((h, i) => {
    let shortest = 0;
    for (let c = 1; c < columns; c++) if (used[c] < used[shortest]) shortest = c;
    cols[shortest].push(i);
    used[shortest] += h + gap;
  });
  return cols;
}

/** Keeps the photo number inside the list ("next" on the last photo stays on the last photo). */
export function clampIndex(index: number, count: number): number {
  if (count <= 0) return 0;
  return Math.min(Math.max(Math.trunc(index), 0), count - 1);
}

/** Which page of a sideways pager is showing, from how far it has scrolled. */
export function pageAt(offsetX: number, pageWidth: number, count: number): number {
  if (pageWidth <= 0) return 0;
  return clampIndex(Math.round(offsetX / pageWidth), count);
}

/** "3 / 12" */
export function counter(index: number, count: number): string {
  return `${clampIndex(index, count) + 1} / ${count}`;
}

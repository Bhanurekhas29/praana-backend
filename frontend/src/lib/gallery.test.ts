import assert from 'node:assert/strict';
import { test } from 'node:test';

import { clampIndex, counter, masonry, pageAt, tileHeight } from './gallery.ts';

test('a photo always gets the same height, from a sensible range', () => {
  for (let id = 0; id < 200; id++) {
    const h = tileHeight(id);
    assert.equal(h, tileHeight(id));
    assert.ok(h >= 120 && h <= 220, `id ${id} -> ${h}`);
  }
  assert.equal(tileHeight(-3), tileHeight(3)); // never crashes on odd ids
  assert.ok(Number.isFinite(tileHeight(2.7)));
});

test('the wall is spread over two columns and keeps the order inside each column', () => {
  const heights = [190, 150, 170, 210, 160, 130];
  const [a, b] = masonry(heights);
  assert.deepEqual([...a, ...b].sort(), [0, 1, 2, 3, 4, 5]); // every tile is placed exactly once
  assert.deepEqual(a, [...a].sort((x, y) => x - y));
  assert.deepEqual(b, [...b].sort((x, y) => x - y));
});

test('each tile goes under the shorter column', () => {
  // tall, short, short, short: the first column is tall, so the next three all go to the second
  const [a, b] = masonry([300, 100, 100, 100], 2, 0);
  assert.deepEqual(a, [0]);
  assert.deepEqual(b, [1, 2, 3]);
});

test('the columns end up about the same length', () => {
  const heights = Array.from({ length: 40 }, (_, i) => tileHeight(i));
  const [a, b] = masonry(heights, 2, 12);
  const total = (col: number[]) => col.reduce((sum, i) => sum + heights[i] + 12, 0);
  assert.ok(Math.abs(total(a) - total(b)) <= 220 + 12, `${total(a)} vs ${total(b)}`);
});

test('three columns, one tile, and no tiles', () => {
  assert.equal(masonry([100, 100, 100, 100], 3).length, 3);
  assert.deepEqual(masonry([150]), [[0], []]);
  assert.deepEqual(masonry([]), [[], []]);
});

test('next and back never leave the list', () => {
  assert.equal(clampIndex(5, 3), 2);
  assert.equal(clampIndex(-1, 3), 0);
  assert.equal(clampIndex(1.9, 3), 1);
  assert.equal(clampIndex(0, 0), 0); // an empty list
});

test('which page of the swipe pager is showing', () => {
  assert.equal(pageAt(0, 400, 5), 0);
  assert.equal(pageAt(400, 400, 5), 1);
  assert.equal(pageAt(590, 400, 5), 1); // not quite halfway to the next
  assert.equal(pageAt(610, 400, 5), 2);
  assert.equal(pageAt(99999, 400, 5), 4); // past the end
  assert.equal(pageAt(300, 0, 5), 0); // before the width is known
});

test('counter', () => {
  assert.equal(counter(0, 12), '1 / 12');
  assert.equal(counter(11, 12), '12 / 12');
  assert.equal(counter(50, 12), '12 / 12');
});

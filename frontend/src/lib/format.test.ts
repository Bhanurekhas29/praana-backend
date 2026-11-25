import assert from 'node:assert/strict';
import { test } from 'node:test';

import { addDays, dateOf, dayLabel, greeting, groupByDay, istDay, istToday, timeOf, weekStrip } from './format.ts';

// ---------------------------------------------------------------- Indian time
test('a class at 7 AM IST is 01:30 UTC', () => {
  assert.equal(timeOf('2026-12-10T01:30:00Z'), '7:00 AM');
  assert.equal(timeOf('2026-12-10T13:00:00Z'), '6:30 PM');
});

test('midnight and noon read as 12, not 0', () => {
  assert.equal(timeOf('2026-12-10T18:30:00Z'), '12:00 AM');
  assert.equal(timeOf('2026-12-10T06:30:00Z'), '12:00 PM');
  assert.equal(timeOf('2026-12-10T07:35:00Z'), '1:05 PM');
});

test('the offset in the API answer (+05:30) gives the same time as UTC', () => {
  assert.equal(timeOf('2026-12-10T07:00:00+05:30'), '7:00 AM');
  assert.equal(timeOf('2026-12-10T07:00:00+05:30'), timeOf('2026-12-10T01:30:00Z'));
});

test('the Indian day changes at 18:30 UTC, not at midnight UTC', () => {
  assert.equal(istDay('2026-12-10T18:29:59Z'), '2026-12-10');
  assert.equal(istDay('2026-12-10T18:30:00Z'), '2026-12-11');
  assert.equal(istDay('2026-12-10T00:00:00Z'), '2026-12-10');
});

test('"today" follows India even when the phone is somewhere else', () => {
  // 20:00 UTC on the 10th is already 01:30 on the 11th in India
  assert.equal(istToday(Date.UTC(2026, 11, 10, 20, 0)), '2026-12-11');
  assert.equal(istToday(Date.UTC(2026, 11, 10, 12, 0)), '2026-12-10');
});

// ---------------------------------------------------------------- the day strip
test('adding days crosses month and year ends', () => {
  assert.equal(addDays('2026-12-31', 1), '2027-01-01');
  assert.equal(addDays('2026-02-28', 1), '2026-03-01');
  assert.equal(addDays('2028-02-28', 1), '2028-02-29'); // leap year
  assert.equal(addDays('2026-03-01', -1), '2026-02-28');
});

test('the strip has seven days in a row with the right weekdays', () => {
  const strip = weekStrip('2026-12-28');
  assert.equal(strip.length, 7);
  assert.deepEqual(strip.map((d) => d.date), ['2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', '2027-01-01', '2027-01-02', '2027-01-03']);
  assert.deepEqual(strip.map((d) => d.weekday), ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']);
  assert.deepEqual(strip.map((d) => d.number), [28, 29, 30, 31, 1, 2, 3]);
});

// ---------------------------------------------------------------- labels
test('day labels', () => {
  const now = Date.UTC(2026, 11, 10, 5, 0); // 10 Dec, 10:30 IST
  assert.equal(dayLabel('2026-12-10T13:00:00Z', now), 'Today');
  assert.equal(dayLabel('2026-12-11T00:30:00Z', now), 'Tomorrow');
  assert.equal(dayLabel('2026-12-13T01:30:00Z', now), 'Sun 13 Dec');
  assert.equal(dayLabel('2026-12-09T01:30:00Z', now), 'Wed 9 Dec');
});

test('a class at 00:30 IST tomorrow counts as tomorrow, even though it is still "today" in UTC', () => {
  const now = Date.UTC(2026, 11, 10, 5, 0);
  assert.equal(dayLabel('2026-12-10T19:00:00Z', now), 'Tomorrow'); // 00:30 IST on the 11th
});

test('dates', () => {
  assert.equal(dateOf('2026-12-01T10:00:00Z'), '1 Dec 2026');
  assert.equal(dateOf('2026-12-31T20:00:00Z'), '1 Jan 2027'); // already the next day in India
});

test('greeting follows the hour', () => {
  assert.equal(greeting(new Date(2026, 0, 1, 6, 0)), 'Good morning');
  assert.equal(greeting(new Date(2026, 0, 1, 13, 0)), 'Good afternoon');
  assert.equal(greeting(new Date(2026, 0, 1, 20, 0)), 'Good evening');
});

// ---------------------------------------------------------------- grouping
test('classes are grouped under their Indian day and sorted by start time', () => {
  const items = [
    { id: 3, starts_at: '2026-12-11T01:30:00Z' }, // 7:00 AM on the 11th
    { id: 2, starts_at: '2026-12-10T13:00:00Z' }, // 6:30 PM on the 10th
    { id: 1, starts_at: '2026-12-10T01:30:00Z' }, // 7:00 AM on the 10th
    { id: 4, starts_at: '2026-12-10T19:00:00Z' }, // 00:30 IST on the 11th
  ];
  const groups = groupByDay(items);
  assert.deepEqual(Object.keys(groups).sort(), ['2026-12-10', '2026-12-11']);
  assert.deepEqual(groups['2026-12-10'].map((i) => i.id), [1, 2]);
  assert.deepEqual(groups['2026-12-11'].map((i) => i.id), [4, 3]);
});

test('grouping does not change the list it was given', () => {
  const items = [{ starts_at: '2026-12-10T13:00:00Z' }, { starts_at: '2026-12-10T01:30:00Z' }];
  const before = JSON.stringify(items);
  groupByDay(items);
  assert.equal(JSON.stringify(items), before);
});

test('no classes gives no groups', () => {
  assert.deepEqual(groupByDay([]), {});
});

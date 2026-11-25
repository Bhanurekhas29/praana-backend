import assert from 'node:assert/strict';
import { test } from 'node:test';

import {
  badgeEmoji, barHeight, changedFields, checkProfile, compactNumber, initial, normalizeTime, planBadgeText, REMINDER_TIMES, timeLabel,
} from './profile.ts';

test('the avatar letter', () => {
  assert.equal(initial('priya sharma'), 'P');
  assert.equal(initial('  asha'), 'A');
  assert.equal(initial('', 'bhanu@praana.app'), 'B'); // no name: use the email
  assert.equal(initial(null), '?');
  assert.equal(initial(undefined, ''), '?');
});

test('badge icons', () => {
  assert.equal(badgeEmoji('flame'), '🔥');
  assert.equal(badgeEmoji('lotus'), '🧘');
  assert.equal(badgeEmoji('something-new'), '🏅'); // an icon the app does not know yet
});

test('big numbers stay short', () => {
  assert.equal(compactNumber(0), '0');
  assert.equal(compactNumber(142), '142');
  assert.equal(compactNumber(999), '999');
  assert.equal(compactNumber(1000), '1k');
  assert.equal(compactNumber(1250), '1.3k');
  assert.equal(compactNumber(15999), '15k');
  assert.equal(compactNumber(-5), '0');
  assert.equal(compactNumber(NaN), '0');
});

test('bar heights', () => {
  assert.equal(barHeight(0, 60), 6); // rest day: a small stub
  assert.equal(barHeight(-3, 60), 6);
  assert.equal(barHeight(60, 60), 56); // the biggest day fills the chart
  assert.equal(barHeight(1, 60), 14); // a tiny day is still visible
  assert.ok(Math.abs(barHeight(10, 10) - 18.667) < 0.01); // small weeks are measured against 30 minutes
  assert.ok(barHeight(500, 60) <= 56); // never taller than the chart
});

test('times read like a person would say them', () => {
  assert.equal(timeLabel('07:00'), '7:00 AM');
  assert.equal(timeLabel('00:15'), '12:15 AM');
  assert.equal(timeLabel('12:00'), '12:00 PM');
  assert.equal(timeLabel('18:30'), '6:30 PM');
  assert.equal(timeLabel('07:00:00'), '7:00 AM');
  assert.equal(timeLabel('99:99'), '99:99'); // not a time: left alone
  assert.equal(timeLabel('soon'), 'soon');
  assert.equal(normalizeTime('07:00:00'), '07:00');
  assert.equal(normalizeTime('18:00'), '18:00');
  assert.ok(REMINDER_TIMES.every((t) => /^\d{2}:\d{2}$/.test(t)));
});

test('profile checks', () => {
  assert.deepEqual(checkProfile({ name: 'Priya', email: 'priya@example.com', phone: '' }), {});
  assert.deepEqual(checkProfile({ name: 'Priya', email: 'priya@example.com', phone: '+91 98765 43210' }), {});
  assert.equal(checkProfile({ name: '  ', email: 'a@b.co', phone: '' }).name, 'Enter your name.');
  assert.equal(checkProfile({ name: 'x'.repeat(121), email: 'a@b.co', phone: '' }).name, 'This name is too long.');
  assert.equal(checkProfile({ name: 'P', email: '', phone: '' }).email, 'Enter your email.');
  assert.match(checkProfile({ name: 'P', email: 'not-an-email', phone: '' }).email ?? '', /valid email/);
  assert.match(checkProfile({ name: 'P', email: 'a@b', phone: '' }).email ?? '', /valid email/);
  assert.match(checkProfile({ name: 'P', email: 'a@b.co', phone: 'abc' }).phone ?? '', /valid phone/);
  assert.match(checkProfile({ name: 'P', email: 'a@b.co', phone: '123' }).phone ?? '', /valid phone/);
  assert.match(checkProfile({ name: 'P', email: 'a@b.co', phone: '1'.repeat(16) }).phone ?? '', /valid phone/);
});

test('only changed fields are sent', () => {
  const before = { name: 'Priya Sharma', email: 'priya@example.com', phone: '' };
  assert.deepEqual(changedFields(before, { ...before }), {});
  assert.deepEqual(changedFields(before, { ...before, name: ' Priya Sharma ' }), {}); // spaces only
  assert.deepEqual(changedFields(before, { ...before, email: 'PRIYA@example.com' }), {}); // same email, other case
  assert.deepEqual(changedFields(before, { name: 'Priya S', email: 'new@example.com', phone: '9876543210' }), {
    name: 'Priya S', email: 'new@example.com', phone: '9876543210',
  });
});

test('plan badge words', () => {
  assert.equal(planBadgeText('free'), 'FREE PLAN');
  assert.equal(planBadgeText('pro'), 'PRO MEMBER');
});

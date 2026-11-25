import assert from 'node:assert/strict';
import { test } from 'node:test';

import { clampSeconds, clock, embedFor, isPlayerHost, percent, practiceMinutes, videoCountLine } from './video.ts';

const id = 'jNQXAC9IVRw';

// ---------------------------------------------------------------- YouTube
test('every normal way of writing a YouTube link works', () => {
  for (const link of [
    `https://www.youtube.com/watch?v=${id}`,
    `https://youtube.com/watch?v=${id}&feature=share`,
    `https://m.youtube.com/watch?v=${id}`,
    `https://youtu.be/${id}`,
    `https://youtu.be/${id}?si=abc123`,
    `https://www.youtube.com/embed/${id}`,
    `https://www.youtube.com/shorts/${id}`,
    `https://www.youtube.com/live/${id}`,
  ]) {
    const e = embedFor(link);
    assert.ok(e, link);
    assert.equal(e.provider, 'youtube');
    assert.ok(e.url.startsWith(`https://www.youtube.com/embed/${id}?`), `${link} -> ${e.url}`);
  }
});

test('the player starts playing by itself, inline on the phone', () => {
  const url = embedFor(`https://youtu.be/${id}`)!.url;
  assert.match(url, /autoplay=1/);
  assert.match(url, /playsinline=1/);
  assert.match(url, /rel=0/);
});

test('resume point is passed to the player', () => {
  assert.match(embedFor(`https://youtu.be/${id}`, 125)!.url, /start=125/);
  assert.doesNotMatch(embedFor(`https://youtu.be/${id}`, 0)!.url, /start=/);
  assert.match(embedFor(`https://youtu.be/${id}`, 90.9)!.url, /start=90(&|$)/); // whole seconds
});

test('a start time written in the link is kept, and our resume point wins over it', () => {
  assert.match(embedFor(`https://youtu.be/${id}?t=45`)!.url, /start=45/);
  assert.match(embedFor(`https://youtu.be/${id}?t=45s`)!.url, /start=45/);
  assert.match(embedFor(`https://youtu.be/${id}?t=45`, 200)!.url, /start=200/);
});

// ---------------------------------------------------------------- Vimeo
test('Vimeo links', () => {
  assert.equal(embedFor('https://vimeo.com/123456789')!.url, 'https://player.vimeo.com/video/123456789?autoplay=1&playsinline=1');
  assert.equal(embedFor('https://player.vimeo.com/video/123456789')!.provider, 'vimeo');
  assert.match(embedFor('https://vimeo.com/123456789', 60)!.url, /#t=60s$/);
});

test('a private Vimeo link keeps its secret hash', () => {
  assert.match(embedFor('https://vimeo.com/123456789/abcdef1234')!.url, /h=abcdef1234/);
  assert.match(embedFor('https://player.vimeo.com/video/123456789?h=abcdef1234')!.url, /h=abcdef1234/);
});

// ---------------------------------------------------------------- Bunny
test('Bunny Stream links', () => {
  const guid = '0a1b2c3d-4e5f-6789-abcd-ef0123456789';
  assert.equal(embedFor(`https://iframe.mediadelivery.net/play/12345/${guid}`)!.provider, 'bunny');
  assert.ok(embedFor(`https://iframe.mediadelivery.net/embed/12345/${guid}`)!.url.startsWith(`https://iframe.mediadelivery.net/embed/12345/${guid}?`));
  assert.match(embedFor(`https://iframe.mediadelivery.net/play/12345/${guid}`, 30)!.url, /t=30/);
});

// ---------------------------------------------------------------- refusing anything else
test('other websites, other schemes and broken links are refused', () => {
  for (const bad of [
    'https://example.com/video.mp4',
    'http://youtu.be/jNQXAC9IVRw', // not https
    'javascript:alert(1)',
    'https://evil.com/watch?v=jNQXAC9IVRw',
    'https://youtube.com.evil.com/watch?v=jNQXAC9IVRw',
    'https://youtu.be/', // no id
    'https://www.youtube.com/watch', // no id
    'not a link',
    '',
  ]) {
    assert.equal(embedFor(bad), null, bad);
  }
});

test('a video id cannot be used to slip extra things into the player address', () => {
  assert.equal(embedFor('https://youtu.be/abc"onload=alert(1)'), null);
  assert.equal(embedFor('https://www.youtube.com/watch?v=abc&autoplay=0%26x=1'), embedFor('https://www.youtube.com/watch?v=abc&autoplay=0%26x=1')); // never throws
  assert.equal(embedFor('https://vimeo.com/12/../../x'), null);
  assert.equal(embedFor('https://iframe.mediadelivery.net/play/abc/def'), null);
});

test('the player may only stay on the known video sites', () => {
  assert.equal(isPlayerHost('https://www.youtube.com/embed/abc12345'), true);
  assert.equal(isPlayerHost('https://player.vimeo.com/video/123'), true);
  assert.equal(isPlayerHost('https://iframe.mediadelivery.net/embed/1/2'), true);
  assert.equal(isPlayerHost('https://evil.com/'), false);
  assert.equal(isPlayerHost('https://www.youtube.com.evil.com/'), false);
  assert.equal(isPlayerHost('about:blank'), false);
  assert.equal(isPlayerHost('nonsense'), false);
});

// ---------------------------------------------------------------- numbers
test('clock', () => {
  assert.equal(clock(0), '0:00');
  assert.equal(clock(9), '0:09');
  assert.equal(clock(750), '12:30');
  assert.equal(clock(3600), '1:00:00');
  assert.equal(clock(3725), '1:02:05');
  assert.equal(clock(-5), '0:00');
  assert.equal(clock(59.9), '0:59');
});

test('position never goes past the end or below zero', () => {
  assert.equal(clampSeconds(300, 750), 300);
  assert.equal(clampSeconds(9999, 750), 750);
  assert.equal(clampSeconds(-4, 750), 0);
  assert.equal(clampSeconds(12.8, 0), 12); // unknown length: just whole seconds
});

test('minutes to log as practice', () => {
  assert.equal(practiceMinutes(750), 13); // 12:30 -> 13
  assert.equal(practiceMinutes(20), 1); // never 0, the server needs at least 1
  assert.equal(practiceMinutes(0), 1);
  assert.equal(practiceMinutes(99999), 240); // the server allows at most 240 for one practice
});

test('percent', () => {
  assert.equal(percent(300, 750), 40);
  assert.equal(percent(5000, 750), 100);
  assert.equal(percent(10, 0), 0);
  assert.equal(percent(-3, 100), 0);
});

test('count line', () => {
  assert.equal(videoCountLine(10, 5), '10 videos · 5 free');
  assert.equal(videoCountLine(1, 1), '1 video · 1 free');
  assert.equal(videoCountLine(0, 0), '0 videos · 0 free');
});

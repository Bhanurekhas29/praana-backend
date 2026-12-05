import assert from 'node:assert/strict';
import { test } from 'node:test';

import { clock, fractionLeft, idle, minutesFor, pause, resume, skip, start, tick } from './practice.ts';

const HOLDS = [3, 2, 2];

function run(state: ReturnType<typeof start>, seconds: number) {
  for (let i = 0; i < seconds; i++) state = tick(state, HOLDS);
  return state;
}

test('starting needs steps; with none it stays idle', () => {
  assert.deepEqual(start([]), idle);
  assert.deepEqual(start(HOLDS), { phase: 'running', step: 0, remaining: 3, elapsed: 0 });
});

test('the countdown moves on to the next step by itself', () => {
  let s = run(start(HOLDS), 2);
  assert.deepEqual([s.step, s.remaining], [0, 1]);
  s = run(s, 1);  // step 1 ends exactly now
  assert.deepEqual([s.step, s.remaining, s.phase], [1, 2, 'running']);
});

test('after the last step it finishes, with every held second counted', () => {
  const s = run(start(HOLDS), 3 + 2 + 2);
  assert.equal(s.phase, 'finished');
  assert.equal(s.elapsed, 7);
  assert.equal(tick(s, HOLDS), s);  // nothing changes once finished
});

test('pause stops the clock and resume continues from the same second', () => {
  let s = run(start(HOLDS), 1);
  s = pause(s);
  const frozen = run(s, 10);
  assert.deepEqual([frozen.remaining, frozen.elapsed, frozen.phase], [2, 1, 'paused']);
  s = resume(frozen);
  assert.equal(run(s, 1).remaining, 1);
  assert.equal(resume(start(HOLDS)).phase, 'running');  // resume only works from paused
});

test('skip jumps ahead and the skipped seconds are not practice', () => {
  let s = run(start(HOLDS), 1);          // 1 s really held
  s = skip(s, HOLDS);
  assert.deepEqual([s.step, s.remaining, s.elapsed], [1, 2, 1]);
  s = skip(skip(s, HOLDS), HOLDS);       // skip the last two steps
  assert.equal(s.phase, 'finished');
  assert.equal(s.elapsed, 1);
  assert.equal(skip(idle, HOLDS), idle);
});

test('skip also works while paused and resumes running on the next step', () => {
  const s = skip(pause(run(start(HOLDS), 1)), HOLDS);
  assert.deepEqual([s.phase, s.step], ['running', 1]);
});

test('minutes: under 30 seconds is not logged, otherwise rounded with a floor of one minute', () => {
  assert.equal(minutesFor(0), 0);
  assert.equal(minutesFor(29), 0);
  assert.equal(minutesFor(30), 1);
  assert.equal(minutesFor(89), 1);
  assert.equal(minutesFor(90), 2);
  assert.equal(minutesFor(120), 2);
  assert.equal(minutesFor(600), 10);
});

test('the clock and the ring', () => {
  assert.equal(clock(25), '0:25');
  assert.equal(clock(125), '2:05');
  assert.equal(clock(-3), '0:00');
  const s = run(start([4]), 1);
  assert.equal(fractionLeft(s, [4]), 0.75);
  assert.equal(fractionLeft(idle, []), 0);
});

import assert from 'node:assert/strict';
import { test } from 'node:test';

import { ALL, asanaQuery, countLine, FREE, YOUTUBE } from './asanaQuery.ts';
import { poseFigure, poseStep, stepCount } from './poseArt.ts';

// ---------------------------------------------------------------- pose drawings
const FREE_POSES = ['Mountain', 'Tree', 'Easy Pose', "Child's Pose"];
const ALL_POSES = [...FREE_POSES, 'Warrior II', 'Downward Dog', 'Cobra', 'Bridge', 'Chair', 'Plank'];

test('every pose in the seed data has a drawing', () => {
  for (const name of ALL_POSES) {
    const figure = poseFigure(name);
    assert.ok(figure && figure.length >= 2, `${name} has no drawing`);
    for (const d of figure) assert.match(d, /^M[\d\s.-]/, `${name}: bad path ${d}`);
  }
});

test('the free poses have four drawn steps, like the seed data', () => {
  for (const name of FREE_POSES) assert.equal(stepCount(name), 4, name);
  assert.equal(stepCount('Warrior II'), 0);
});

test('each step adds something new and never removes what was already drawn', () => {
  for (const name of FREE_POSES) {
    for (let i = 0; i < 4; i++) {
      const step = poseStep(name, i);
      assert.ok(step && step.hi.length > 0, `${name} step ${i + 1} adds nothing`);
    }
    // from step 2 on, everything the previous step drew is still there
    for (let i = 1; i < 3; i++) {
      const before = poseStep(name, i - 1)!;
      const now = poseStep(name, i)!;
      const drawnBefore = [...before.base, ...before.hi];
      for (const d of drawnBefore) assert.ok([...now.base, ...now.hi].includes(d), `${name} step ${i + 1} lost a part`);
    }
  }
});

test('the last step of a free pose finishes the figure', () => {
  for (const name of FREE_POSES) {
    const last = poseStep(name, 3)!;
    const drawn = new Set([...last.base, ...last.hi]);
    const figure = poseFigure(name)!;
    // the library figure uses the arms-down version for Mountain and arms-up for Tree, so allow one arm part to differ
    const missing = figure.filter((d) => !drawn.has(d));
    assert.ok(missing.length <= 1, `${name}: ${missing.length} parts of the figure are never drawn in the steps`);
  }
});

test('unknown poses and steps give null, not an error', () => {
  assert.equal(poseFigure('Not A Pose'), null);
  assert.equal(poseStep('Not A Pose', 0), null);
  assert.equal(poseStep('Mountain', 9), null);
  assert.equal(poseStep('Mountain', -1), null);
  assert.equal(stepCount('Not A Pose'), 0);
});

// ---------------------------------------------------------------- library filters
test('the All chip sends no filter', () => {
  assert.deepEqual(asanaQuery(ALL, ''), { category: undefined, access: undefined, provider: undefined, q: undefined, limit: 100, offset: 0 });
});

test('the Free chip filters by access, a category chip filters by name', () => {
  assert.equal(asanaQuery(FREE, '').access, 'free');
  assert.equal(asanaQuery(FREE, '').category, undefined);
  assert.equal(asanaQuery('Standing', '').category, 'Standing');
  assert.equal(asanaQuery('Standing', '').access, undefined);
});

test('the YouTube chip filters by player, not by category', () => {
  const q = asanaQuery(YOUTUBE, '');
  assert.equal(q.provider, 'youtube');
  assert.equal(q.category, undefined);
  assert.equal(q.access, undefined);
  assert.equal(asanaQuery('Standing', '').provider, undefined);
  assert.equal(asanaQuery(FREE, '').provider, undefined);
});

test('search text is trimmed, and blank search is not sent', () => {
  assert.equal(asanaQuery(ALL, '  tree  ').q, 'tree');
  assert.equal(asanaQuery(ALL, '   ').q, undefined);
});

test('paging values pass through', () => {
  const q = asanaQuery(ALL, '', 20, 40);
  assert.equal(q.limit, 20);
  assert.equal(q.offset, 40);
});

test('count line reads well for one, many and none', () => {
  assert.equal(countLine(10, 4), '10 poses · 4 free');
  assert.equal(countLine(1, 1), '1 pose · 1 free');
  assert.equal(countLine(0, 0), '0 poses · 0 free');
});

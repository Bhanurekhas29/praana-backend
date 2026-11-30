import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

import { COMPANY, LEGAL_UPDATED, PRIVACY, SUPPORT_EMAIL, TERMS } from './legal.ts';

test('the website copy of the legal text (backend/core/legal.json) matches the app', () => {
  const file = new URL('../../../backend/core/legal.json', import.meta.url);
  const web = JSON.parse(readFileSync(file, 'utf8'));
  const app = JSON.parse(JSON.stringify({ company: COMPANY, support_email: SUPPORT_EMAIL, updated: LEGAL_UPDATED, terms: TERMS, privacy: PRIVACY }));
  assert.deepEqual(web, app, 'run "npm run export-legal" after editing src/lib/legal.ts');
});

test('every legal section has a title and some text', () => {
  for (const doc of [TERMS, PRIVACY]) {
    assert.ok(doc.sections.length > 0);
    for (const s of doc.sections) {
      assert.ok(s.title.trim());
      assert.ok(s.body.length > 0 && s.body.every((line) => line.trim()));
    }
  }
});

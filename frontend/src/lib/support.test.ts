import assert from 'node:assert/strict';
import { test } from 'node:test';

import { mailtoLink, messageProblem, statusLabel, supportErrorMessage, topicLabel, TOPICS } from './support.ts';

test('a message needs a few real words', () => {
  assert.ok(messageProblem('hi'));
  assert.ok(messageProblem('        short   '));
  assert.equal(messageProblem('My video will not play'), null);
  assert.ok(messageProblem('x'.repeat(2001)));
  assert.equal(messageProblem('x'.repeat(2000)), null);
});

test('labels', () => {
  assert.equal(topicLabel('payment'), 'Payments and plans');
  assert.equal(topicLabel('unknown'), 'Something else');
  assert.equal(statusLabel('open'), 'Waiting for a reply');
  assert.equal(statusLabel('answered'), 'Answered');
  assert.equal(TOPICS.length, 5);
});

test('error words', () => {
  assert.match(supportErrorMessage('too_many', ''), /wait/);
  assert.match(supportErrorMessage('network', ''), /connection/);
  assert.equal(supportErrorMessage(undefined, 'Boom'), 'Boom');
});

test('mailto link is safe to open', () => {
  assert.equal(mailtoLink('a@b.com', 'Hi there & you'), 'mailto:a@b.com?subject=Hi%20there%20%26%20you');
});

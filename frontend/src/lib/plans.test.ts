import assert from 'node:assert/strict';
import { test } from 'node:test';

import {
  cadence, confirmLabel, ctaLabel, daysLeft, daysLeftLabel, defaultPlan, dueToday, formatMoney, perMonthLine, perPhrase,
  planErrorMessage, saveLabel, statusLabel, summaryLine, trialNote,
} from './plans.ts';

const monthly = { price: 299, currency: 'INR', months: 1, price_per_month: 299, savings_percent: 0, trial_days: 7, is_best_value: false };
const quarterly = { price: 699, currency: 'INR', months: 3, price_per_month: 233, savings_percent: 22, trial_days: 7, is_best_value: false };
const yearly = { price: 1999, currency: 'INR', months: 12, price_per_month: 166.58, savings_percent: 44, trial_days: 7, is_best_value: true };

test('money uses Indian grouping', () => {
  assert.equal(formatMoney(0), '₹0');
  assert.equal(formatMoney(299), '₹299');
  assert.equal(formatMoney(1999), '₹1,999');
  assert.equal(formatMoney(100000), '₹1,00,000');
  assert.equal(formatMoney(12345678), '₹1,23,45,678');
  assert.equal(formatMoney(233.5), '₹233.50');
  assert.equal(formatMoney(5, 'USD'), 'USD 5');
  assert.equal(formatMoney(NaN), '₹0'); // never shows NaN
});

test('how often a plan bills', () => {
  assert.equal(cadence(1), '/month');
  assert.equal(cadence(3), '/3 months');
  assert.equal(cadence(12), '/year');
  assert.equal(perPhrase(1), 'per month');
  assert.equal(perPhrase(3), 'every 3 months');
  assert.equal(perPhrase(12), 'per year');
});

test('the small lines on the plan cards', () => {
  assert.equal(perMonthLine(monthly), 'Billed every month');
  assert.equal(perMonthLine(quarterly), '₹233 per month');
  assert.equal(perMonthLine(yearly), '₹167 per month'); // rounded to whole rupees
  assert.equal(saveLabel(monthly), null);
  assert.equal(saveLabel(yearly), 'SAVE 44%');
});

test('the best value plan is picked first', () => {
  assert.equal(defaultPlan([monthly, quarterly, yearly]), yearly);
  assert.equal(defaultPlan([monthly, quarterly]), quarterly); // no best value: the longest
  assert.equal(defaultPlan([]), null);
});

test('buttons and sheet words with a free trial', () => {
  assert.equal(ctaLabel(yearly, true), 'Start free trial · ₹1,999/year');
  assert.equal(summaryLine(yearly, true), '7 days free, then ₹1,999 per year');
  assert.equal(dueToday(yearly, true), '₹0');
  assert.equal(confirmLabel(yearly, true), 'Start free trial');
  assert.equal(trialNote([monthly, yearly], true), '7-day free trial · Cancel anytime');
});

test('buttons and sheet words when the trial is already used', () => {
  assert.equal(ctaLabel(monthly, false), 'Subscribe · ₹299/month');
  assert.equal(summaryLine(quarterly, false), '₹699 every 3 months');
  assert.equal(dueToday(quarterly, false), '₹699');
  assert.equal(confirmLabel(quarterly, false), 'Pay ₹699');
  assert.equal(trialNote([monthly], false), 'Cancel anytime');
});

test('a plan with no trial days never promises a trial', () => {
  const noTrial = { ...monthly, trial_days: 0 };
  assert.equal(ctaLabel(noTrial, true), 'Subscribe · ₹299/month');
  assert.equal(dueToday(noTrial, true), '₹299');
  assert.equal(trialNote([noTrial], true), 'Cancel anytime');
});

test('status words', () => {
  assert.equal(statusLabel('trialing'), 'Free trial');
  assert.equal(statusLabel('active'), 'Active');
  assert.equal(statusLabel('cancelled'), 'Cancelled');
  assert.equal(statusLabel('expired'), 'Ended');
  assert.equal(statusLabel(null), '');
});

test('days left', () => {
  const now = Date.parse('2026-11-25T10:00:00Z');
  assert.equal(daysLeft('2026-11-25T10:00:00Z', now), 0);
  assert.equal(daysLeft('2026-11-24T10:00:00Z', now), 0); // in the past
  assert.equal(daysLeft('2026-11-25T18:00:00Z', now), 1); // part of a day counts
  assert.equal(daysLeft('2026-12-02T10:00:00Z', now), 7);
  assert.equal(daysLeft('not a date', now), 0);
  assert.equal(daysLeftLabel('2026-11-25T10:00:00Z', now), 'Ends today');
  assert.equal(daysLeftLabel('2026-11-26T09:00:00Z', now), '1 day left');
  assert.equal(daysLeftLabel('2026-12-02T10:00:00Z', now), '7 days left');
});

test('error messages', () => {
  assert.match(planErrorMessage('already_subscribed', 'x'), /already have a plan/);
  assert.match(planErrorMessage('payments_unavailable', 'x'), /not switched on/);
  assert.match(planErrorMessage('network', 'x'), /No connection/);
  assert.equal(planErrorMessage('something_new', 'Server said no'), 'Server said no');
  assert.match(planErrorMessage(undefined, ''), /Something went wrong/);
});

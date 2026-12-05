// Words for the Help & support screen. No React in here, so it is easy to test.
import type { SupportTopic } from '../api/types.ts';

export const TOPICS: { id: SupportTopic; label: string }[] = [
  { id: 'account', label: 'My account' },
  { id: 'payment', label: 'Payments and plans' },
  { id: 'content', label: 'Videos, poses or classes' },
  { id: 'bug', label: 'Something is not working' },
  { id: 'other', label: 'Something else' },
];

export const MIN_MESSAGE = 10;
export const MAX_MESSAGE = 2000;

export function topicLabel(id: string): string {
  return TOPICS.find((t) => t.id === id)?.label ?? 'Something else';
}

export function statusLabel(status: string): string {
  switch (status) {
    case 'answered': return 'Answered';
    case 'closed': return 'Closed';
    default: return 'Waiting for a reply';
  }
}

/** Why the Send button is off, or null when the message is fine to send */
export function messageProblem(text: string): string | null {
  const t = text.trim();
  if (t.length < MIN_MESSAGE) return `Please write at least ${MIN_MESSAGE} characters so we can help.`;
  if (t.length > MAX_MESSAGE) return `Please keep it under ${MAX_MESSAGE} characters.`;
  return null;
}

export function supportErrorMessage(code: string | undefined, fallback: string): string {
  switch (code) {
    case 'too_many': return 'You have sent a lot of messages. Please wait a little, then try again.';
    case 'network': return 'No connection. Check your internet and try again.';
    default: return fallback || 'Could not send your message. Please try again.';
  }
}

export function mailtoLink(email: string, subject = 'Praana help'): string {
  return `mailto:${email}?subject=${encodeURIComponent(subject)}`;
}

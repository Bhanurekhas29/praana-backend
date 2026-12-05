// Words and numbers for the Plans screen. No React in here, so it is easy to test.

/** 1999 -> "₹1,999" (Indian grouping: the last three digits, then pairs). Other currencies get their code. */
export function formatMoney(amount: number, currency = 'INR'): string {
  const safe = Number.isFinite(amount) ? amount : 0;
  const negative = safe < 0;
  const [whole, decimals] = Math.abs(safe).toFixed(2).split('.');
  const head = whole.slice(0, -3);
  const grouped = (head ? head.replace(/\B(?=(\d{2})+(?!\d))/g, ',') + ',' : '') + whole.slice(-3);
  const fraction = decimals === '00' ? '' : `.${decimals}`;
  const symbol = currency === 'INR' ? '₹' : `${currency} `;
  return `${negative ? '-' : ''}${symbol}${grouped}${fraction}`;
}

interface PlanLike {
  price: number;
  currency: string;
  months: number;
  price_per_month: number;
  savings_percent: number;
  trial_days: number;
  is_best_value?: boolean;
}

/** "/month", "/3 months", "/year" */
export function cadence(months: number): string {
  if (months <= 1) return '/month';
  if (months === 12) return '/year';
  return `/${months} months`;
}

/** "per month", "every 3 months", "per year" */
export function perPhrase(months: number): string {
  if (months <= 1) return 'per month';
  if (months === 12) return 'per year';
  return `every ${months} months`;
}

/** The small line under a plan name: "Billed every month" or "₹167 per month" */
export function perMonthLine(plan: PlanLike): string {
  if (plan.months <= 1) return 'Billed every month';
  return `${formatMoney(Math.round(plan.price_per_month), plan.currency)} per month`;
}

export function saveLabel(plan: PlanLike): string | null {
  return plan.savings_percent > 0 ? `SAVE ${plan.savings_percent}%` : null;
}

/** The plan to pick first: the best value one, else the longest. */
export function defaultPlan<T extends PlanLike>(plans: T[]): T | null {
  if (!plans.length) return null;
  return plans.find((p) => p.is_best_value) ?? plans[plans.length - 1];
}

export function hasTrial(plan: PlanLike, trialAvailable: boolean): boolean {
  return trialAvailable && plan.trial_days > 0;
}

/** The big button on the Plans screen */
export function ctaLabel(plan: PlanLike, trialAvailable: boolean): string {
  const price = `${formatMoney(plan.price, plan.currency)}${cadence(plan.months)}`;
  return hasTrial(plan, trialAvailable) ? `Start free trial · ${price}` : `Subscribe · ${price}`;
}

/** The line in the confirm sheet */
export function summaryLine(plan: PlanLike, trialAvailable: boolean): string {
  const price = `${formatMoney(plan.price, plan.currency)} ${perPhrase(plan.months)}`;
  return hasTrial(plan, trialAvailable) ? `${plan.trial_days} days free, then ${price}` : price;
}

/** What is taken today: nothing during the free trial */
export function dueToday(plan: PlanLike, trialAvailable: boolean): string {
  return formatMoney(hasTrial(plan, trialAvailable) ? 0 : plan.price, plan.currency);
}

export function confirmLabel(plan: PlanLike, trialAvailable: boolean): string {
  return hasTrial(plan, trialAvailable) ? 'Start free trial' : `Pay ${formatMoney(plan.price, plan.currency)}`;
}

export function trialNote(plans: PlanLike[], trialAvailable: boolean): string {
  const days = Math.max(0, ...plans.map((p) => p.trial_days));
  return trialAvailable && days > 0 ? `${days}-day free trial · Cancel anytime` : 'Cancel anytime';
}

export type SubStatus = 'trialing' | 'active' | 'cancelled' | 'expired';

export function statusLabel(status: SubStatus | null | undefined): string {
  switch (status) {
    case 'trialing': return 'Free trial';
    case 'active': return 'Active';
    case 'cancelled': return 'Cancelled';
    case 'expired': return 'Ended';
    default: return '';
  }
}

/** Whole days left until `iso` (a started day counts as a day). Never below 0. */
export function daysLeft(iso: string, now: number = Date.now()): number {
  const ms = new Date(iso).getTime() - now;
  if (!Number.isFinite(ms) || ms <= 0) return 0;
  return Math.ceil(ms / 86_400_000);
}

export function daysLeftLabel(iso: string, now: number = Date.now()): string {
  const d = daysLeft(iso, now);
  if (d === 0) return 'Ends today';
  return d === 1 ? '1 day left' : `${d} days left`;
}

/** A readable message for what can go wrong when starting or cancelling a plan */
export function planErrorMessage(code: string | undefined, fallback: string): string {
  switch (code) {
    case 'already_subscribed': return 'You already have a plan. Open Manage plan to see it.';
    case 'payments_unavailable': return 'Payments are not switched on yet. Please try again later.';
    case 'payment_required': return 'This plan has to be paid for. Please pay to continue.';
    case 'payment_gateway': return 'We could not reach the payment service. Please try again.';
    case 'email_not_verified': return 'Please verify your email first.';
    case 'no_active_subscription': return 'You do not have an active plan.';
    case 'network': return 'No connection. Check your internet and try again.';
    default: return fallback || 'Something went wrong. Please try again.';
  }
}

/** Words for a receipt row */
export function receiptStatus(status: string): string {
  return status === 'paid' ? 'Paid' : 'Not completed';
}

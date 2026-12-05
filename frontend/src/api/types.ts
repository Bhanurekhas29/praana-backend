// Shapes of what the Django API sends back (see docs/api-endpoints.md).

export type Access = 'free' | 'pro';
export type PlanName = 'free' | 'pro';

export interface Tokens {
  access: string;
  refresh: string;
}

export interface User {
  id: number;
  name: string;
  email: string;
  email_verified: boolean;
  phone: string;
  avatar: string | null;
  date_joined: string;
  plan: PlanName;
  pro_until: string | null;
  trial_ends_at: string | null;
  subscription_status: 'trialing' | 'active' | 'cancelled' | 'expired' | null;
}

export interface Plan {
  id: number;
  code: string;
  name: string;
  price: number;
  currency: string;
  duration_days: number;
  trial_days: number;
  months: number;
  price_per_month: number;
  savings_percent: number;
  is_best_value: boolean;
}

export interface Subscription {
  id: number;
  plan: Plan;
  status: 'trialing' | 'active' | 'cancelled' | 'expired';
  source: 'trial' | 'payment' | 'admin';
  started_at: string;
  trial_ends_at: string | null;
  current_period_end: string;
  cancelled_at: string | null;
  auto_renews: boolean;
}

export interface AuthResponse extends Tokens {
  user: User;
}

export interface Instructor {
  id: number;
  name: string;
  title: string;
}

export interface ClassItem {
  id: number;
  title: string;
  instructor: Instructor | null;
  level: string;
  level_label: string;
  starts_at: string;
  ends_at: string;
  duration_min: number;
  access: Access;
  locked: boolean;
  status: 'upcoming' | 'live' | 'completed' | 'cancelled';
  join_opens_at: string;
  can_join: boolean;
  zoom_url: string | null; // null when the class is locked or cancelled
}

/** GET /live-classes/ : the classes for a run of Indian days, and which days were asked for. */
export interface LiveWeek {
  data: ClassItem[];
  meta: { from: string; to: string; total: number; free: number };
}

export interface AsanaItem {
  id: number;
  name: string;
  sanskrit_name: string;
  category: string;
  category_id: number;
  level: string;
  level_label: string;
  duration_min: number;
  duration_text: string;
  access: Access;
  locked: boolean;
  cover_image: string | null;
}

export interface AsanaStep {
  step_no: number;
  title: string;
  instruction: string;
  breathing_cue: string;
  image: string | null;
  /** how long Practice mode holds this step (always a number: the admin's value, or the pose time shared across its steps) */
  hold_seconds: number;
}

export interface AsanaDetail extends AsanaItem {
  benefits: string[];
  safety_tip: string;
  steps: AsanaStep[];
  is_favorite: boolean;
}

export interface CategoryItem {
  id: number;
  name: string;
  count: number;
}

/** Lists from the API: { data: [...], meta: {...} } */
export interface Page<T> {
  data: T[];
  meta: { total: number; free: number; limit: number; offset: number };
}

export interface BadgeBrief {
  code: string;
  name: string;
  description: string;
  icon: string;
}

export interface PracticeResult {
  practice: { id: number; kind: string; minutes: number; practiced_on: string };
  new_badges: BadgeBrief[];
}

export interface VideoItem {
  id: number;
  title: string;
  category: string;
  category_id: number;
  instructor: Instructor | null;
  level: string;
  level_label: string;
  duration_seconds: number;
  duration_text: string;
  access: Access;
  locked: boolean;
  thumbnail: string | null;
  is_featured: boolean;
  provider: 'youtube' | 'vimeo' | 'bunny' | 'other'; // which player it uses (never the link itself)
}

export interface VideoDetail extends VideoItem {
  description: string;
  /** who made it and the licence, for example "Video by Relax24 · CC BY" (empty for our own videos) */
  credit: string;
  video_url: string;
  provider: 'youtube' | 'vimeo' | 'bunny' | 'other';
  view_count: number;
  progress: { seconds_watched: number; completed: boolean };
  up_next: VideoItem[];
  is_favorite: boolean;
}

export interface ContinueItem extends VideoItem {
  seconds_watched: number;
  percent: number;
}

export interface Photo {
  id: number;
  caption: string;
  album: string;
  album_id: number;
  image: string | null;
  created_at: string;
}

export interface WeekDay {
  date: string;
  weekday: string;
  minutes: number;
  is_today: boolean;
  is_future: boolean;
  /** present = signed in (or set by admin), absent = missed, pending = today before sign-in, upcoming = future, none = before joining */
  status: 'present' | 'absent' | 'pending' | 'upcoming' | 'none';
}

/** GET /me/stats/ */
export interface Stats {
  total_minutes: number;
  today_minutes: number;
  week_minutes: number;
  classes_joined: number;
  streak: { current: number; longest: number; practiced_today: boolean };
  week: WeekDay[];
}

/** GET /me/badges/ : every badge, earned or not */
export interface BadgeItem extends BadgeBrief {
  earned: boolean;
  earned_at: string | null;
}

/** GET /me/favorites/ */
export interface Favorites {
  videos: VideoItem[];
  asanas: AsanaItem[];
}

/** GET /me/settings/ : the reminder switches. Time is "HH:MM". */
export interface UserSettings {
  class_reminders: boolean;
  daily_reminder: boolean;
  daily_reminder_time: string;
}

export interface HomeResponse {
  user: { name: string; first_name: string };
  plan: PlanName;
  streak: {
    current: number;
    longest: number;
    practiced_today: boolean;
    today_minutes: number;
    week: WeekDay[];
  };
  live_classes: ClassItem[];
  asanas: AsanaItem[];
  videos: VideoItem[];
  photos: Photo[];
}

export interface Faq {
  id: number;
  question: string;
  answer: string;
}

export type SupportTopic = 'account' | 'payment' | 'content' | 'bug' | 'other';

export interface SupportRequest {
  id: number;
  reference: string;
  topic: SupportTopic;
  message: string;
  status: 'open' | 'answered' | 'closed';
  reply: string;
  replied_at: string | null;
  created_at: string;
}

export interface PaymentOrderStart {
  order_id: string;
  checkout_url: string;
  amount: number;
  currency: string;
}

export interface PaymentOrderResult {
  order_id: string;
  status: 'created' | 'paid' | 'expired';
  subscription: Subscription | null;
  user: User;
}

export interface PaymentRow {
  order_id: string;
  plan: string;
  amount: number;
  currency: string;
  status: 'paid' | 'expired';
  paid_at: string | null;
  created_at: string;
}

import { API_BASE } from '@/config';

import { ApiError, createApiClient } from './client';
import { tokenStore } from './storage';
import type {
  AsanaDetail, AsanaItem, AuthResponse, BadgeItem, CategoryItem, ContinueItem, Faq, Favorites, HomeResponse, LiveWeek, Page, PaymentOrderResult, PaymentOrderStart, PaymentRow, Photo, Plan, PracticeResult, Stats, Subscription, SupportRequest, SupportTopic, User, UserSettings, VideoDetail, VideoItem,
} from './types';

export { ApiError } from './client';
export { tokenStore } from './storage';
export * from './types';

let signedOutHandler: (() => void) | null = null;
/** The auth screen registers here so a dead session sends the member back to the Welcome screen. */
export function setSignedOutHandler(fn: (() => void) | null) {
  signedOutHandler = fn;
}

export const client = createApiClient({
  baseUrl: API_BASE,
  store: tokenStore,
  onSignedOut: () => signedOutHandler?.(),
});

async function keepTokens(res: AuthResponse): Promise<AuthResponse> {
  await tokenStore.set({ access: res.access, refresh: res.refresh });
  return res;
}

export const api = {
  // ---- account
  async login(email: string, password: string) {
    try {
      return await keepTokens(await client.post<AuthResponse>('/auth/login/', { email: email.trim(), password }, { auth: false }));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        throw new ApiError(401, 'Wrong email or password. Please try again.', { code: 'bad_credentials' });
      }
      throw e;
    }
  },
  async register(input: { name: string; email: string; password: string }) {
    return keepTokens(await client.post<AuthResponse>('/auth/register/', { ...input, email: input.email.trim(), name: input.name.trim() }, { auth: false }));
  },
  async logout() {
    const tokens = await tokenStore.get();
    if (tokens) await client.post('/auth/logout/', { refresh: tokens.refresh });
  },
  forgotPassword: (email: string) => client.post<{ detail: string }>('/auth/forgot-password/', { email: email.trim() }, { auth: false }),
  resetPassword: (input: { uid: string; token: string; password: string }) => client.post<{ detail: string }>('/auth/reset-password/', input, { auth: false }),
  sendEmailCode: () => client.post<{ detail: string }>('/auth/email-code/', {}),
  verifyEmail: (code: string) => client.post<{ user: User }>('/auth/verify-email/', { code: code.trim() }),
  deleteAccount: (password: string) => client.post<void>('/me/delete/', { password }),
  me: () => client.get<User>('/me/'),
  updateMe: (input: Partial<Pick<User, 'name' | 'email' | 'phone'>>) => client.patch<User>('/me/', input),

  // ---- screens
  home: () => client.get<HomeResponse>('/home/'),

  // ---- asanas
  asanaCategories: () => client.get<{ data: CategoryItem[] }>('/asana-categories/'),
  asanas: (query: Record<string, string | number | undefined>) => client.get<Page<AsanaItem>>('/asanas/', { query }),
  asana: (id: number | string) => client.get<AsanaDetail>(`/asanas/${id}/`),

  // ---- videos
  videoCategories: () => client.get<{ data: CategoryItem[] }>('/video-categories/'),
  videos: (query: Record<string, string | number | undefined>) => client.get<Page<VideoItem>>('/videos/', { query }),
  featuredVideo: () => client.get<{ data: VideoItem | null }>('/videos/featured/'),
  continueWatching: () => client.get<{ data: ContinueItem[] }>('/videos/continue-watching/'),
  video: (id: number | string) => client.get<VideoDetail>(`/videos/${id}/`),
  saveProgress: (id: number, input: { seconds_watched: number; completed?: boolean }) =>
    client.post<{ seconds_watched: number; completed: boolean }>(`/videos/${id}/progress/`, input),

  // ---- gallery
  albums: () => client.get<{ data: CategoryItem[] }>('/albums/'),
  photos: (query: Record<string, string | number | undefined>) => client.get<Page<Photo>>('/photos/', { query }),

  // ---- live classes (with no dates: today and the next 6 days)
  liveClasses: (from?: string, to?: string) => client.get<LiveWeek>('/live-classes/', { query: { from, to } }),

  // ---- plans and subscriptions
  plans: () => client.get<{ data: Plan[]; meta: { trial_available: boolean } }>('/plans/'),
  subscriptions: () => client.get<{ data: Subscription[] }>('/subscriptions/'),
  currentSubscription: () => client.get<{ data: Subscription | null }>('/subscriptions/current/'),
  subscribe: (plan: string) => client.post<{ subscription: Subscription; user: User }>('/subscriptions/', { plan }),
  cancelSubscription: () => client.post<{ subscription: Subscription; user: User }>('/subscriptions/cancel/'),

  // ---- paying through Cashfree: start an order, open its page, then ask if it was paid
  createOrder: (plan: string) => client.post<PaymentOrderStart>('/payments/orders/', { plan }),
  verifyOrder: (orderId: string) => client.post<PaymentOrderResult>(`/payments/orders/${orderId}/verify/`),
  payments: () => client.get<{ data: PaymentRow[] }>('/payments/'),

  // ---- help and support
  faqs: () => client.get<{ data: Faq[]; meta: { support_email: string } }>('/support/faqs/', { auth: false }),
  supportRequests: () => client.get<{ data: SupportRequest[] }>('/support/requests/'),
  sendSupport: (input: { topic: SupportTopic; message: string }) => client.post<{ data: SupportRequest }>('/support/requests/', input),

  // ---- profile: stats, badges, reminder settings
  stats: () => client.get<Stats>('/me/stats/'),
  badges: () => client.get<{ data: BadgeItem[]; meta: { earned: number; total: number } }>('/me/badges/'),
  settings: () => client.get<UserSettings>('/me/settings/'),
  updateSettings: (input: Partial<UserSettings>) => client.patch<UserSettings>('/me/settings/', input),

  // ---- favourites and practice
  favorites: () => client.get<Favorites>('/me/favorites/'),
  addFavorite: (type: 'asana' | 'video', id: number) => client.post('/me/favorites/', { item_type: type, item_id: id }),
  removeFavorite: (type: 'asana' | 'video', id: number) => client.delete(`/me/favorites/${type}/${id}/`),
  logPractice: (input: { kind: 'asana' | 'video' | 'live_class' | 'breathing'; minutes: number; asana_id?: number; video_id?: number; live_class_id?: number }) =>
    client.post<PracticeResult>('/me/practice/', input),
};

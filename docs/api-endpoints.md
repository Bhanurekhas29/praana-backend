# Praana API endpoints

Base URL: `/api/v1`  ·  Format: JSON  ·  Login: bearer token (JWT, Django REST Framework + SimpleJWT)

Two groups: the **member app** (React Native) and the **admin panel** (Django admin, at `/admin/`). Both use the same MySQL database.

## Free vs Pro rule

Every asana, video and live class has `access: "free"` or `"pro"`.

- **List endpoints** return all published items with a `locked` flag, so the app can show the lock.
  `locked = (access == "pro") AND (member is not Pro)`.
- **Detail endpoints** return `403` with `{"error": "pro_required"}` when the item is locked.
  The Zoom link and video link are never sent for a locked item.
- Pro means the member has a subscription that is `trialing` or `active` and not expired (see `User.is_pro` in `backend/accounts/models.py`).

## Member app

### Account  (built, Step 1 and Step 4)
| Method | Path | What it does |
|---|---|---|
| POST | `/auth/register/` | Create account (name, email, password). Returns tokens and the user |
| POST | `/auth/login/` | Email and password. Returns tokens and the user |
| POST | `/auth/refresh/` | New access and refresh tokens |
| POST | `/auth/logout/` | Cancel the refresh token |
| POST | `/auth/forgot-password/` | Send the reset email through Brevo |
| POST | `/auth/reset-password/` | Set new password with the token |
| GET | `/me/` | Profile, plan (`free` or `pro`), `pro_until`, trial end date |
| PUT, PATCH | `/me/` | Edit name, email and phone |
| POST | `/me/delete/` | `{ password }`. Deletes the account (`204`). Personal data is removed; if the member ever had a plan, an empty shell row stays so payment records can be kept. `400 wrong_password`, `403` for admin accounts |
| GET | `/me/stats/` | `total_minutes`, `today_minutes`, `week_minutes`, `classes_joined`, `streak` (`current`, `longest`, `practiced_today`), and `week`: seven Mon to Sun entries with `minutes`, `is_today`, `is_future`, and `status` (`present`, `absent`, `pending`, `upcoming`, `none`). Opening this or `/me/`, or signing in, marks today present; a past day with no sign-in is `absent` unless an admin set it |
| GET | `/me/badges/` | Every badge with `earned` and `earned_at` |
| GET, PUT, PATCH | `/me/settings/` | `class_reminders`, `daily_reminder`, `daily_reminder_time` (HH:MM) |

Streak rule: days in a row counted back from today. If today is not practised yet, yesterday still counts, so a streak is only lost after a whole missed day. All days are Indian days.

Badges are given automatically when a practice is logged: `first_breath` (first practice), `streak_3`, `streak_7`, `early_bird` (practice logged before 7 AM IST), `classes_10`, `zen_master` (1000 minutes).

### Home  (built, Step 4)
| Method | Path | What it does |
|---|---|---|
| GET | `/home/` | One call for the Home screen: `user`, `plan`, `streak` (with the week bars), the next 3 `live_classes` (on now or coming, not cancelled), 4 `asanas`, 3 `videos` (featured first), 3 `photos`. Locks work as everywhere else |

### Asanas  (built, Step 2)
| Method | Path | What it does |
|---|---|---|
| GET | `/asanas/?category=&q=&access=&limit=&offset=` | Library grid and search. Each item has `locked`. `category` is an id or a name. `q` searches English and Sanskrit names |
| GET | `/asanas/{id}/` | Detail with steps (in order), benefits, safety tip. `403 pro_required` if locked |
| GET | `/asana-categories/` | Filter chips, each with the number of published poses |

### Videos  (built, Step 2)
| Method | Path | What it does |
|---|---|---|
| GET | `/videos/?category=&q=&access=&provider=&limit=&offset=` | Library. `q` searches title, instructor and category. `provider` is `youtube`, `vimeo` or `bunny` (worked out from the link's host; anything else is ignored). Each item has `provider` (the player's name only). The list never contains video links |
| GET | `/videos/featured/` | The banner video (`data: null` if none) |
| GET | `/videos/continue-watching/` | This member's unfinished videos, newest first, with `seconds_watched` and `percent` |
| GET | `/videos/{id}/` | Detail with `video_url`, `provider`, saved position, and 3 `up_next` videos. `403 pro_required` if locked |
| POST | `/videos/{id}/progress/` | `{seconds_watched, completed}`. Remembers the position. Counts a view the first time a member plays it. Marks it complete at 95% |
| GET | `/video-categories/` | Filter chips |

List answers look like `{ "data": [...], "meta": { "total", "free", "limit", "offset" } }`. `limit` defaults to 50 (at most 100). `free` counts all free items that match the filters.

### Live classes  (built, Step 3)
| Method | Path | What it does |
|---|---|---|
| GET | `/live-classes/?from=YYYY-MM-DD&to=YYYY-MM-DD` | Classes for the 7-day strip. Days are Indian days and both ends are included. With no dates: today and the next 6 days. At most 31 days. `meta` has `from`, `to`, `total`, `free` |
| GET | `/live-classes/{id}/` | One class. `403 pro_required` if locked |

Each class has `status` (`upcoming`, `live`, `completed`, `cancelled`), `ends_at`, `locked`, `can_join`, `join_opens_at` and `zoom_url`. Times carry the +05:30 offset.

- `zoom_url` is `null` for a locked Pro class and for a cancelled class. It is never sent for a locked class, in the list or in the detail.
- `can_join` is true from 10 minutes before the start until the class ends, for classes the member may open. The 10 minutes comes from `LIVE_JOIN_EARLY_MINUTES`.
- The app opens `zoom_url` in the browser or the Zoom app. Nothing else happens in the app.

### Gallery  (built, Step 3)
| Method | Path | What it does |
|---|---|---|
| GET | `/albums/` | Album tabs with photo counts (empty albums included, with `count: 0`) |
| GET | `/photos/?album=&limit=&offset=` | Photos, `album` is an id or a name. Same for Free and Pro members. A photo with no file has `image: null` |

### Favourites and practice  (built, Step 4)
| Method | Path | What it does |
|---|---|---|
| GET | `/me/favorites/` | `{ videos: [...], asanas: [...] }`, newest first, with `locked` flags |
| POST | `/me/favorites/` | `{ item_type: "video"|"asana", item_id }`. `201` when saved, `200` if it already was |
| DELETE | `/me/favorites/{video|asana}/{id}/` | Remove. `204` even if it was not saved |
| POST | `/me/practice/` | Log a practice. Returns the record, updated `stats`, and any `new_badges` |

The video and asana detail pages now include `is_favorite`.

Practice rules: `kind` is `video`, `asana`, `live_class` or `breathing`, and it needs the matching `video_id`, `asana_id` or `live_class_id` (breathing needs none). `minutes` is 1 to 240. `practiced_on` defaults to today and can go back at most 7 days, never forward. A day cannot add up to more than 24 hours. A locked item gives `403 pro_required`. A live class can be logged only after it has started (or within the join window) and only once.

### Plans and subscriptions  (built, Step 5)
| Method | Path | What it does |
|---|---|---|
| GET | `/plans/` | The plan cards: `price` (a number), `months`, `price_per_month`, `savings_percent`, `is_best_value`, `trial_days`. `meta.trial_available` says whether this member can still use the free trial |
| GET | `/subscriptions/` | This member's plan history, newest first |
| GET | `/subscriptions/current/` | The running plan, or `data: null` (for the Manage plan screen) |
| POST | `/subscriptions/` | `{ "plan": "yearly" }` (code or id). Starts the plan. `201` with `subscription` and `user` |
| POST | `/subscriptions/cancel/` | Stops renewal. Pro stays until the end of the period already covered. Cancelling twice is fine |

Rules:
- **Savings** are measured against the Monthly plan: a 90-day plan counts as 3 months, a 365-day plan as 12. Yearly 1999 is about 167 a month, 44% less than 299.
- **Free trial:** only a member who has never had any plan gets it. The trial days come first, then the paid period (`current_period_end` = trial end + plan length). Nothing is charged during the trial.
- **One plan at a time:** starting a plan while one is running gives `409 already_subscribed` (this also stops a double tap creating two). A cancelled plan counts as running until it ends.
- **Status** (`trialing`, `active`, `cancelled`, `expired`) is worked out from the dates.
- **Demo payments:** until Razorpay is connected, subscribing just starts the plan. This is on by default on a laptop and **off on a real server** (`503 payments_unavailable`) unless `DEMO_PAYMENTS=1` is set on purpose. Without that switch, a deployed server would hand out free Pro to everyone.
- **Cashfree:** with `CASHFREE_APP_ID` and `CASHFREE_SECRET_KEY` set, `POST /subscriptions/` only starts the free trial (a paid plan gets `402 payment_required`). Paid plans use:
  - `POST /payments/orders/` `{plan}` -> `{order_id, checkout_url}`. The app opens `checkout_url` (the Cashfree page, served by Django at `/pay/<order_id>/`).
  - `POST /payments/orders/<order_id>/verify/` -> asks Cashfree, and gives the plan once if it was paid (`status`: `created`, `paid`, `expired`). The return page `/pay/<order_id>/done/` and the webhook `POST /payments/webhook/` (signed by Cashfree) do the same check, so the plan is never given twice.
  - `GET /payments/` -> the member's receipts.
  - `CASHFREE_ENV=sandbox` is test money; `production` is real money.

## Help and support

| Method | Path | Notes |
|---|---|---|
| GET | `/support/faqs/` | Public. `{data: [{id, question, answer}], meta: {support_email}}`. Edited in the admin (FAQs). |
| GET | `/support/requests/` | The member's messages and our replies. |
| POST | `/support/requests/` | `{topic, message}` (10 to 2000 characters). Emailed to the support inbox. 5 per hour, then `429 too_many`. |

## Admin panel

The admin panel is the built-in **Django admin** (`/admin/`), so these screens need no custom API for now: Users (with "Give Pro for 30 days" and "Remove Pro" actions), Asanas with step pictures, Videos, Live classes, Gallery, Instructors, Plans. The Free/Pro column can be switched right in each list.

If a custom admin web app is built later (from the admin mockup), these endpoints would be added under `/api/v1/admin`, for staff users only:

| Area | Endpoints |
|---|---|
| Dashboard | `GET /dashboard` (totals, sign-ups last 7 days, Free vs Pro, recent sign-ups, upcoming classes) |
| Users | `GET /users?q=&tier=` · `PUT /users/{id}/plan` (`free` or `pro`) · `GET /users/export` (CSV) |
| Asanas | `GET` · `POST` · `PUT /asanas/{id}` · `DELETE` · `PATCH /asanas/{id}/access` · `POST /asanas/{id}/steps` (title, instruction, cue, image upload) |
| Videos | `GET` · `POST` · `PUT /videos/{id}` · `DELETE` · `PATCH /videos/{id}/access` · thumbnail upload |
| Live classes | `GET` · `POST` · `PUT /live-classes/{id}` · `DELETE` · `PATCH /live-classes/{id}/access` |
| Gallery | `GET/POST /albums` · `POST /photos` (image upload, album, caption) · `DELETE /photos/{id}` |
| Instructors | `GET` · `POST` · `PUT` · `DELETE` (used by the instructor dropdowns) |
| Plans | `GET` · `PUT /plans/{id}` (prices) |

The Free/Pro badge in the admin tables calls the `PATCH .../access` endpoint.

## Example response: asana list

```json
{
  "data": [
    { "id": 1, "name": "Mountain", "sanskrit_name": "Tadasana", "category": "Standing",
      "level": "Beginner", "duration_text": "1 min", "access": "free", "locked": false,
      "cover_image_url": null },
    { "id": 5, "name": "Warrior II", "sanskrit_name": "Virabhadrasana II", "category": "Standing",
      "level": "Intermediate", "duration_text": "3 min", "access": "pro", "locked": true,
      "cover_image_url": null }
  ],
  "meta": { "total": 10, "free": 4 }
}
```

## Locked detail

```json
HTTP 403
{ "error": "pro_required", "message": "Upgrade to Pro to open this item." }
```

## Demo to real: where each demo value moves

| In the mockups (browser storage) | In the real app |
|---|---|
| `praana.videos` | `Video` model (`Video` model), `/videos` |
| `praana.asanas` | `Asana` and `AsanaStep` models, `/asanas` |
| `praana.classes` | `LiveClass` model, `/live-classes` |
| `praana.photos`, `praana.albums` | `Photo` and `Album` models, `/photos` |
| `praana.plan` (`free` or `pro`) | `Subscription` model, `/me` returns the plan |
| Admin "Make Pro" button | `PUT /admin/users/{id}/plan` creates a `subscriptions` row with `source = 'admin'` |

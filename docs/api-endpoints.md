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

### Account
| Method | Path | What it does |
|---|---|---|
| POST | `/auth/register` | Create account (name, email, password). Returns token |
| POST | `/auth/login` | Email and password. Returns token and user |
| POST | `/auth/logout` | Delete the current token |
| POST | `/auth/forgot-password` | Send the reset email through Brevo |
| POST | `/auth/reset-password` | Set new password with the token |
| GET | `/me` | Profile, plan (`free` or `pro`), trial end date |
| PUT | `/me` | Edit name and email |
| GET | `/me/stats` | Minutes, streak, classes joined, 7-day chart |
| GET | `/me/badges` | Earned and locked badges |
| GET | `/me/settings` · PUT | Reminder switches |

### Home
| Method | Path | What it does |
|---|---|---|
| GET | `/home` | One call for the Home screen: next 3 classes, 4 asanas, 3 videos, 3 photos, streak |

### Asanas
| Method | Path | What it does |
|---|---|---|
| GET | `/asanas?category=&q=&access=` | Library grid and search. Each item has `locked` |
| GET | `/asanas/{id}` | Detail with steps, benefits, safety tip. `403` if locked |
| GET | `/asana-categories` | Filter chips |

### Videos
| Method | Path | What it does |
|---|---|---|
| GET | `/videos?category=&q=&access=` | Library, featured video, continue watching |
| GET | `/videos/{id}` | Detail with `video_url`. `403` if locked |
| POST | `/videos/{id}/progress` | Save `seconds_watched` and `completed` |
| GET | `/video-categories` | Filter chips |

### Live classes
| Method | Path | What it does |
|---|---|---|
| GET | `/live-classes?from=&to=` | Classes for the 7-day strip |
| GET | `/live-classes/{id}` | Includes `zoom_url`. `403` if locked |

The app opens `zoom_url` in the browser or Zoom app. Nothing else happens in the app.

### Gallery
| Method | Path | What it does |
|---|---|---|
| GET | `/albums` | Album tabs with photo counts |
| GET | `/photos?album=` | Photos. Open to everyone |

### Favourites and practice
| Method | Path | What it does |
|---|---|---|
| GET | `/me/favorites` | Saved videos and asanas |
| POST | `/me/favorites` | `{ item_type, item_id }` |
| DELETE | `/me/favorites/{type}/{id}` | Remove |
| POST | `/me/practice` | Log a practice (minutes, source). Updates streak and badges |

### Plans
| Method | Path | What it does |
|---|---|---|
| GET | `/plans` | Monthly, quarterly, yearly with prices |
| POST | `/subscriptions` | Start a plan and free trial. **Demo:** just makes the member Pro. **Later:** Razorpay checkout |
| POST | `/subscriptions/cancel` | Stop renewal |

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

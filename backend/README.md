# Praana backend (Django)

Django 5.2 + Django REST Framework + MySQL. The admin panel is the built-in Django admin.

## Folders (one app per area)

| App | Tables it owns |
|---|---|
| `accounts` | `User` (login by email), `UserSettings` |
| `catalog` | `Instructor`, `AsanaCategory`, `Benefit`, `Asana`, `AsanaStep`, `VideoCategory`, `Video` |
| `plans` | `Plan`, `Subscription`, `Payment` |
| `live` | `LiveClass` |
| `gallery` | `Album`, `Photo` |
| `activity` | `FavoriteVideo`, `FavoriteAsana`, `VideoProgress`, `PracticeLog`, `Badge`, `UserBadge` |
| `core` | Shared choices (Free/Pro, levels) and the `seed_demo` command |

The tables are created by Django migrations (`*/migrations/`). Do not edit the database by hand.

## Run it on your computer

You need **MySQL 8** (or MariaDB 10.5 or newer). XAMPP's MariaDB 10.4 is too old for Django 5.2.

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # then set DATABASE_URL and SECRET_KEY
python manage.py migrate
python manage.py seed_demo    # loads database/data.json (in this backend folder)
python manage.py createsuperuser
python manage.py runserver
```

Admin panel: http://localhost:8000/admin/  (sign in with the admin from `seed_demo`: admin@praana.app, or the superuser you created).

## Deploy on Render

1. Push the repo to GitHub, then in Render choose **New > Blueprint** and pick the repo. It reads `render.yaml`.
2. **Database.** Render does not host MySQL. Create a MySQL 8 database elsewhere and paste its URL as `DATABASE_URL` (`mysql://USER:PASSWORD@HOST:PORT/DBNAME`). The database must accept connections from Render.
3. **Email (Brevo).** In Brevo, verify your sender address, create an API key, and set `BREVO_API_KEY` and `DEFAULT_FROM_EMAIL`.
4. **Uploaded files.** Render's disk is wiped on every deploy. Create an S3-compatible bucket (Cloudflare R2, Backblaze B2 or AWS S3) and set the `AWS_*` variables, or photos and step pictures will disappear.
5. After the first deploy, run `python manage.py createsuperuser` in the Render shell, and `python manage.py seed_demo` if you want the demo data.

## Rules built into the models

- Pro status is worked out from subscription dates (`User.is_pro`), never stored as a flag.
- Live class status (upcoming, live, completed) is worked out from the start time and length (`LiveClass.status`).
- Each benefit, category and level exists once and is linked, not copied.
- Duplicate emails, duplicate step numbers, duplicate favourites, and practice logs that point at the wrong item are rejected by the database.

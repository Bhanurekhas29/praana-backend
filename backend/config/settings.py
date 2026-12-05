"""
Praana backend settings.

Everything that changes between your laptop and Render comes from environment
variables (see ../.env.example). Nothing secret lives in this file.
"""
import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
from django.templatetags.static import static
from django.urls import reverse, reverse_lazy

BASE_DIR = Path(__file__).resolve().parent.parent


def load_env_file(path):
    """Read KEY=VALUE lines from backend/.env for local work. Real environment variables (Render) always win."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        os.environ.setdefault(key.strip(), value)


load_env_file(BASE_DIR / ".env")


def env_bool(name, default=False):
    return os.environ.get(name, str(int(default))).strip().lower() in ("1", "true", "yes", "on")


# ---------------------------------------------------------------- core
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-secret-key-change-me-0123456789-abcdef")
DEBUG = env_bool("DEBUG", True)

ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]
# Render sets this automatically for every web service.
RENDER_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)
    CSRF_TRUSTED_ORIGINS = [f"https://{RENDER_HOST}"]

INSTALLED_APPS = [
    "unfold",  # the admin look (must come before django.contrib.admin)
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # third party
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",  # lets logout cancel a refresh token
    "corsheaders",
    "anymail",
    # Praana apps
    "core",
    "accounts",
    "catalog",
    "plans",
    "live",
    "gallery",
    "activity",
    "support",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

# ---------------------------------------------------------------- database (MySQL)
# DATABASE_URL looks like:  mysql://USER:PASSWORD@HOST:PORT/DBNAME
DATABASES = {
    "default": dj_database_url.config(
        env="DATABASE_URL",
        default="mysql://root:@127.0.0.1:3306/praana",
        conn_max_age=600,
    )
}
if os.environ.get("DB_HOST"):
    # Separate settings (easier to paste than one long URL, no special-character escaping). They win over DATABASE_URL.
    DATABASES["default"].update({
        "ENGINE": "django.db.backends.mysql",
        "HOST": os.environ["DB_HOST"].strip(),
        "PORT": os.environ.get("DB_PORT", "4000").strip(),
        "NAME": os.environ.get("DB_NAME", "praana").strip(),
        "USER": os.environ.get("DB_USER", "").strip(),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
    })
if "mysql" in DATABASES["default"]["ENGINE"]:
    options = DATABASES["default"].setdefault("OPTIONS", {})
    options["charset"] = "utf8mb4"
    options["init_command"] = "SET sql_mode='STRICT_TRANS_TABLES'"
    if os.environ.get("DATABASE_SSL", "0").strip().lower() in ("1", "true", "yes"):
        # Hosted databases such as TiDB Cloud only accept secure connections. certifi carries the public root certificates.
        import certifi

        options["ssl"] = {"ca": certifi.where()}

# simplejwt's own migration adds a UNIQUE column with ALTER TABLE, which TiDB refuses; this copy creates it inline.
MIGRATION_MODULES = {"token_blacklist": "core.jwt_migrations"}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------- users and login
AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    # Login, register and password-reset views use the "auth" limit (slows down password guessing).
    "DEFAULT_THROTTLE_RATES": {"auth": "30/min"},
}
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=1),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,       # each refresh gives a new refresh token ...
    "BLACKLIST_AFTER_ROTATION": True,    # ... and cancels the old one
}

# Demo payments: "paying" just starts the plan, with no real money. Fine on a laptop (DEBUG is on),
# but it must stay OFF on a real server until Razorpay is connected, so it needs DEMO_PAYMENTS=1 there.
DEMO_PAYMENTS = env_bool("DEMO_PAYMENTS", DEBUG)

# Cashfree payments. Test keys come from the Cashfree dashboard (Developers > API keys > Test). Put them in
# backend/.env, never in this file. CASHFREE_ENV is "sandbox" for test money and "production" for real money.
CASHFREE_APP_ID = os.environ.get("CASHFREE_APP_ID", "").strip()
CASHFREE_SECRET_KEY = os.environ.get("CASHFREE_SECRET_KEY", "").strip()
CASHFREE_ENV = "production" if os.environ.get("CASHFREE_ENV", "sandbox").strip().lower() == "production" else "sandbox"
CASHFREE_API_VERSION = "2023-08-01"

# Live classes: the Join button turns on this many minutes before the start
LIVE_JOIN_EARLY_MINUTES = int(os.environ.get("LIVE_JOIN_EARLY_MINUTES", "10"))

# Password reset: the email links to SITE_URL/reset-password/, which opens the app
# (APP_DEEP_LINK) or lets the member set the password on the web page.
PASSWORD_RESET_TIMEOUT = 60 * 60 * 24  # reset links work for 24 hours
SITE_URL = os.environ.get("SITE_URL") or (f"https://{RENDER_HOST}" if RENDER_HOST else "http://localhost:8000")
APP_DEEP_LINK = os.environ.get("APP_DEEP_LINK", "praana://reset-password")

# The React Native app does not need CORS. This is for a future web admin or web app.
CORS_ALLOWED_ORIGINS = [o.strip() for o in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()]
# While developing, let the web preview of the app (http://localhost:8081) call the API. Off on a real server.
CORS_ALLOW_ALL_ORIGINS = DEBUG and not CORS_ALLOWED_ORIGINS

# ---------------------------------------------------------------- time
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"  # shown in IST ...
USE_TZ = True               # ... but stored in UTC in MySQL

# ---------------------------------------------------------------- static and media files
# ---- Admin look (Unfold) in Praana's colours
def _admin_link(name):
    return reverse_lazy(f"admin:{name}_changelist")


UNFOLD = {
    "SITE_TITLE": "Praana admin",
    "SITE_HEADER": "Praana",
    "SITE_SUBHEADER": "Admin panel",
    "SITE_URL": None,
    "SITE_ICON": lambda request: static("praana/logo.png"),
    "SITE_FAVICONS": [{"rel": "icon", "sizes": "32x32", "type": "image/png", "href": lambda request: static("praana/favicon.png")}],
    "BORDER_RADIUS": "12px",
    "DASHBOARD_CALLBACK": "core.dashboard.dashboard_callback",
    "STYLES": [lambda request: static("praana/admin.css")],
    "SCRIPTS": [lambda request: static("praana/admin.js")],
    "COMMAND": {"search_models": True, "show_history": True},
    "SHOW_HISTORY": True,
    "COLORS": {
        "primary": {
            "50": "#f1f6f3", "100": "#e3eee8", "200": "#c7ddd2", "300": "#a3c4b4", "400": "#7ca892",
            "500": "#5e8c79", "600": "#4a7261", "700": "#3d5c4f", "800": "#334a41", "900": "#2b3d37", "950": "#16221e",
        },
    },
    "SIDEBAR": {
        "show_search": False,  # the search box lives in the top bar instead
        "show_all_applications": False,
        "navigation": [
            {
                "title": "Members",
                "items": [
                    {"title": "Members", "icon": "group", "link": _admin_link("accounts_user")},
                    {"title": "Subscriptions", "icon": "workspace_premium", "link": _admin_link("plans_subscription")},
                    {"title": "Payments", "icon": "payments", "link": _admin_link("plans_payment")},
                    {"title": "Plans", "icon": "sell", "link": _admin_link("plans_plan")},
                    {"title": "Payment orders", "icon": "receipt_long", "link": _admin_link("plans_paymentorder")},
                ],
            },
            {
                "title": "Email settings",
                "items": [
                    {"title": "Overview", "icon": "mark_email_unread", "link": _admin_link("activity_emailsettings"),
                     "permission": lambda request: request.user.is_superuser,
                     "active": lambda request: request.path == reverse("admin:activity_emailsettings_changelist")},
                    {"title": "Advanced settings", "icon": "tune", "link": reverse_lazy("admin:activity_emailsettings_change", args=[1]),
                     "permission": lambda request: request.user.is_superuser,
                     "active": lambda request: request.path.startswith(reverse("admin:activity_emailsettings_change", args=[1]))},
                    {"title": "Email log", "icon": "outgoing_mail", "link": _admin_link("activity_outreachlog")},
                ],
            },
            {
                "title": "Help",
                "items": [
                    {"title": "Support requests", "icon": "support_agent", "link": _admin_link("support_supportrequest")},
                    {"title": "FAQs", "icon": "help", "link": _admin_link("support_faq")},
                ],
            },
            {
                "title": "Content",
                "items": [
                    {"title": "Asanas", "icon": "self_improvement", "link": _admin_link("catalog_asana")},
                    {"title": "Asana categories", "icon": "category", "link": _admin_link("catalog_asanacategory")},
                    {"title": "Benefits", "icon": "spa", "link": _admin_link("catalog_benefit")},
                    {"title": "Videos", "icon": "play_circle", "link": _admin_link("catalog_video")},
                    {"title": "Video categories", "icon": "video_library", "link": _admin_link("catalog_videocategory")},
                    {"title": "Instructors", "icon": "person", "link": _admin_link("catalog_instructor")},
                    {"title": "Live classes", "icon": "videocam", "link": _admin_link("live_liveclass")},
                    {"title": "Albums", "icon": "photo_album", "link": _admin_link("gallery_album")},
                    {"title": "Photos", "icon": "photo_library", "link": _admin_link("gallery_photo")},
                ],
            },
            {
                "title": "Activity",
                "items": [
                    {"title": "Attendance", "icon": "event_available", "link": reverse_lazy("admin:activity_attendance_grid"),
                     "active": lambda request: request.path == reverse("admin:activity_attendance_grid")},
                    {"title": "Attendance records", "icon": "fact_check", "link": _admin_link("activity_dailyattendance"),
                     # the week grid lives under the same web address, so say which one is open
                     "active": lambda request: request.path.startswith(reverse("admin:activity_dailyattendance_changelist"))
                     and request.path not in (reverse("admin:activity_attendance_grid"), reverse("admin:activity_reach_out"))},
                    {"title": "Practice log", "icon": "timeline", "link": _admin_link("activity_practicelog")},
                    {"title": "Badges", "icon": "military_tech", "link": _admin_link("activity_badge")},
                    {"title": "Member badges", "icon": "emoji_events", "link": _admin_link("activity_userbadge")},
                    {"title": "Video progress", "icon": "hourglass_bottom", "link": _admin_link("activity_videoprogress")},
                    {"title": "Favourite asanas", "icon": "favorite", "link": _admin_link("activity_favoriteasana")},
                    {"title": "Favourite videos", "icon": "favorite", "link": _admin_link("activity_favoritevideo")},
                ],
            },
        ],
    },
}

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
# Render's disk is wiped on every deploy, so uploaded photos, thumbnails and
# step pictures must go to outside storage. Any S3-compatible bucket works
# (Cloudflare R2, Backblaze B2, AWS S3). Set these variables to turn it on.
AWS_STORAGE_BUCKET_NAME_SET = bool(os.environ.get("AWS_STORAGE_BUCKET_NAME"))
if AWS_STORAGE_BUCKET_NAME_SET:
    STORAGES["default"] = {"BACKEND": "storages.backends.s3.S3Storage"}
    AWS_STORAGE_BUCKET_NAME = os.environ["AWS_STORAGE_BUCKET_NAME"]
    AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")
    AWS_S3_ENDPOINT_URL = os.environ.get("AWS_S3_ENDPOINT_URL")  # for R2 / B2
    AWS_S3_REGION_NAME = os.environ.get("AWS_S3_REGION_NAME")
    AWS_S3_CUSTOM_DOMAIN = os.environ.get("AWS_S3_CUSTOM_DOMAIN")
    AWS_QUERYSTRING_AUTH = False

# ---------------------------------------------------------------- email (Brevo)
CRON_SECRET = os.environ.get("CRON_SECRET", "")  # lets a scheduler trigger the recurring email; blank = trigger disabled
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "Praana <no-reply@example.com>")  # must be a sender verified in Brevo
SERVER_EMAIL = DEFAULT_FROM_EMAIL

# Every email goes through this backend. It uses the SMTP details an admin saved under Email settings (if switched on),
# and otherwise falls back to the server's own choice below.
EMAIL_BACKEND = "core.mail_backend.AdminConfigurableBackend"
FIELD_ENCRYPTION_KEY = os.environ.get("FIELD_ENCRYPTION_KEY", "")  # encrypts the Gmail app password saved in the database

if os.environ.get("BREVO_API_KEY"):
    # Brevo's web API over HTTPS. Recommended on Render.
    FALLBACK_EMAIL_BACKEND = "anymail.backends.brevo.EmailBackend"
    ANYMAIL = {"BREVO_API_KEY": os.environ["BREVO_API_KEY"]}
elif os.environ.get("BREVO_SMTP_KEY"):
    # Brevo SMTP relay (some hosts block SMTP ports, so prefer the API above).
    FALLBACK_EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = "smtp-relay.brevo.com"
    EMAIL_PORT = 587
    EMAIL_USE_TLS = True
    EMAIL_HOST_USER = os.environ.get("BREVO_SMTP_LOGIN", "")
    EMAIL_HOST_PASSWORD = os.environ["BREVO_SMTP_KEY"]
else:
    # Local development: emails are printed in the terminal.
    FALLBACK_EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# ---------------------------------------------------------------- production security
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")  # Render terminates HTTPS
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

"""
Django settings for the UBUMENYI project.

On your own computer you do not need to set anything: manage.py turns debugging
on. A web server starts with debugging OFF, and needs DJANGO_SECRET_KEY and
DJANGO_ALLOWED_HOSTS (see README.md).
"""
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.utils.csp import CSP

BASE_DIR = Path(__file__).resolve().parent.parent

# Off unless asked for, so a forgotten setting cannot expose the site.
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Set DJANGO_SECRET_KEY before turning DEBUG off.")
    SECRET_KEY = "django-insecure-only-for-development-on-your-own-computer"

ALLOWED_HOSTS = [
    h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h.strip()
]
ALLOWED_HOSTS += ["https://onrender.com", ".onrender.com", "localhost", "127.0.0.1"]

RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

CSRF_TRUSTED_ORIGINS = [
    "https://onrender.com",
    "https://*.onrender.com",
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "security",
    "culture",
    "community",
    "learn",
    "portal",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Every page needs an account, unless its view is marked login_not_required.
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "security.middleware.AccountProtectionMiddleware",
]

ROOT_URLCONF = "UBUMENYI.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "community.context_processors.unread_counts",
                "portal.roles.context",
                "culture.menu.context",
            ],
        },
    },
]

WSGI_APPLICATION = "UBUMENYI.wsgi.application"

# A host gives the address of its database in DATABASE_URL. Without it: a file on this computer.
DATABASE_URL = os.environ.get("DATABASE_URL", "")
if DATABASE_URL:
    import dj_database_url  # needed only where there is such a database

    DATABASES = {"default": dj_database_url.parse(
        DATABASE_URL, conn_max_age=600, conn_health_checks=True,
        disable_server_side_cursors=True)}  # works with a connection pool such as Neon's
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# Every login (site and admin) goes through the limit on wrong tries.
AUTHENTICATION_BACKENDS = ["security.backends.ProtectedBackend"]

# Argon2 first. Old passwords still work and are upgraded at the next login.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Kigali"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

TEST_RUNNER = "security.testing.TempMediaRunner"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
# Hosts such as Render erase their disk at every restart, so there the uploaded files are
# kept in the database, next to the accounts.
FILES_IN_DATABASE = os.environ.get("DJANGO_FILES_IN_DATABASE", "1" if DATABASE_URL else "0") == "1"
if FILES_IN_DATABASE:
    STORAGES = {
        "default": {"BACKEND": "culture.storage.DatabaseStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
# Uploaded files are sent by Django, to logged-in people only, while developing, on
# Render, and when they are in the database. On your own server let the web server send
# files kept on disk (see SECURITY.md).
SERVE_MEDIA = DEBUG or FILES_IN_DATABASE or bool(RENDER_EXTERNAL_HOSTNAME)

# File types and size limits are checked in security/uploads.py.
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# Emails are printed in the terminal unless an email server or a Brevo key is given.
_smtp_host = os.environ.get("DJANGO_EMAIL_HOST", "")
_brevo_key = os.environ.get("BREVO_API_KEY", "")
if _brevo_key:  # sends over the web, which works on Render's free plan
    MAILERS = {
        "default": {
            "BACKEND": "security.brevo_email.EmailBackend",
            "OPTIONS": {"api_key": _brevo_key},
        },
    }
elif _smtp_host:
    MAILERS = {
        "default": {
            "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
            "OPTIONS": {
                "host": _smtp_host,
                "port": int(os.environ.get("DJANGO_EMAIL_PORT", "587")),
                "username": os.environ.get("DJANGO_EMAIL_USER", ""),
                "password": os.environ.get("DJANGO_EMAIL_PASSWORD", ""),
                "use_tls": True,
            },
        },
    }
else:
    MAILERS = {
        "default": {"BACKEND": "security.console_email.EmailBackend"},
    }
DEFAULT_FROM_EMAIL = os.environ.get("DJANGO_EMAIL_FROM", "webmaster@localhost")

LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"

# Sessions
SESSION_COOKIE_AGE = 7 * 24 * 60 * 60   # one week
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
STAFF_IDLE_SECONDS = 30 * 60            # staff are logged out after half an hour idle

# Only scripts, styles and media from this site may run or load.
SECURE_CSP = {
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF],
    "style-src": [CSP.SELF],
    "img-src": [CSP.SELF, "data:"],
    "object-src": [CSP.NONE],
    "base-uri": [CSP.SELF],
    "form-action": [CSP.SELF],
    "frame-ancestors": [CSP.NONE],
}
SECURE_REFERRER_POLICY = "same-origin"

# How many web proxies stand in front of the site (0 on your own computer).
# The limit on wrong passwords needs the real address of each visitor.
TRUSTED_PROXIES = int(os.environ.get("DJANGO_TRUSTED_PROXIES", "1"))
# On Render, Cloudflare stands in front and names the visitor in a header of its own.
# Counting proxies there would give one shared address, and one shared limit, to many people.
CLIENT_IP_HEADER = os.environ.get(
    "DJANGO_CLIENT_IP_HEADER", "HTTP_CF_CONNECTING_IP" if RENDER_EXTERNAL_HOSTNAME else "")

# A different admin address is harder to find, for example "site-office/".
ADMIN_PATH = os.environ.get("DJANGO_ADMIN_URL", "admin/")

# Whoever holds this secret can make an admin account. At least 12 characters; with
# none set, only the owner can make admins. Set it on the server, never in the code.
ADMIN_CODE = os.environ.get("ADMIN_CODE", "")

BACKUP_DIR = Path(os.environ.get("DJANGO_BACKUP_DIR", BASE_DIR / "backups"))

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"security": {"handlers": ["console"],
                             "level": os.environ.get("DJANGO_SECURITY_LOG", "WARNING")}},
}

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SSL_REDIRECT", "1") == "1"
    SECURE_HSTS_SECONDS = 3600

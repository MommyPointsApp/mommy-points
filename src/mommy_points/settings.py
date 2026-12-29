"""
Django settings for mommy_points project.

Configuration is driven by environment variables so the same code can run in
development (local Postgres + Mailpit) and in production. See .env.example for
the full list of variables.
"""

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env(key: str, default: str | None = None) -> str | None:
    return os.environ.get(key, default)


def env_bool(key: str, default: bool = False) -> bool:
    val = os.environ.get(key)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


# Detect the test runner so fail-closed settings can relax locally without a dev
# override. pytest_django imports settings during its configure phase, so an
# explicit env var is the most reliable signal; "test" in argv is a fallback.
TESTING = env_bool("DJANGO_TESTING", "test" in " ".join(sys.argv))


# Fail closed: DEBUG is off unless explicitly enabled, so a misconfigured
# production deployment never silently runs with debug on.
DEBUG = env_bool("DJANGO_DEBUG", False)

# In production a real SECRET_KEY is mandatory; the insecure fallback is allowed
# only for local development (DEBUG) and the test suite.
_secret_key = env("DJANGO_SECRET_KEY")
if not _secret_key and not DEBUG and not TESTING:
    raise RuntimeError(
        "DJANGO_SECRET_KEY must be set when DEBUG is disabled "
        "(production); refusing to start with an insecure key."
    )
SECRET_KEY = _secret_key or "django-insecure-dev-only-change-me"

ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "mommy_points.urls"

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
            ],
        },
    },
]

WSGI_APPLICATION = "mommy_points.wsgi.application"
ASGI_APPLICATION = "mommy_points.asgi.application"


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

DATABASES = {
    "default": {
        "ENGINE": env("DJANGO_DB_ENGINE", "django.db.backends.postgresql"),
        "NAME": env("DJANGO_DB_NAME", "mommy_points"),
        "USER": env("DJANGO_DB_USER", "mommy_points"),
        "PASSWORD": env("DJANGO_DB_PASSWORD", "mommy_points"),
        "HOST": env("DJANGO_DB_HOST", "127.0.0.1"),
        "PORT": env("DJANGO_DB_PORT", "5432"),
    }
}


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Argon2id for password hashing. The salt is stored inside the hash output.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

# Custom user model: see core.models.Account.
AUTH_USER_MODEL = "core.Account"

# REST framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "core.auth.authentication.AuthTokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}

# Auth session cookie.
# The raw session token is delivered in an httpOnly/Secure/SameSite cookie
# rather than being returned in the JSON body or kept in localStorage, so page
# scripts cannot read it (mitigating XSS token theft). CSRF protection is
# enforced on cookie-authenticated mutating requests; explicit Bearer-header
# requests (e.g. a backend-for-frontend) do not need a CSRF token.
AUTH_COOKIE_NAME = env("AUTH_COOKIE_NAME", "auth_token")
AUTH_COOKIE_MAX_AGE = int(env("AUTH_COOKIE_MAX_AGE", str(30 * 24 * 60 * 60)))
AUTH_COOKIE_SECURE = not DEBUG and not TESTING
AUTH_COOKIE_SAMESITE = env("AUTH_COOKIE_SAMESITE", "Lax")


# HTTPS-only hardening: enabled in production (DEBUG off), relaxed locally and in
# tests where traffic is served over plain HTTP.
SECURE_SSL_REDIRECT = not DEBUG and not TESTING
SESSION_COOKIE_SECURE = not DEBUG and not TESTING
CSRF_COOKIE_SECURE = not DEBUG and not TESTING
SECURE_HSTS_SECONDS = 3600 if not DEBUG and not TESTING else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG and not TESTING
SECURE_HSTS_PRELOAD = not DEBUG and not TESTING


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = "static/"


# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration
#
# In development point SMTP_HOST at the Mailpit container (see docker-compose.yml);
# in production point it at a transactional provider (Postmark, etc).
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": env("EMAIL_HOST", "127.0.0.1"),
            "port": int(env("EMAIL_PORT", "1025")),
            "username": env("EMAIL_HOST_USER", ""),
            "password": env("EMAIL_HOST_PASSWORD", ""),
            "use_tls": env_bool("EMAIL_USE_TLS", False),
            "use_ssl": env_bool("EMAIL_USE_SSL", False),
        },
    },
}
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "no-reply@localhost")

# Base URL of the single-page frontend, used to build email links
# (confirmation, password reset). The frontend reads the token from the URL.
FRONTEND_BASE_URL = env("FRONTEND_BASE_URL", "http://localhost:5173")

# CSRF origin trust. In development the SPA is served by Vite on a different
# origin than the API, so the browser attaches that origin to cookie-
# authenticated requests and it must be trusted; the frontend origin is used
# here. An explicit, comma-separated list can be supplied via
# CSRF_TRUSTED_ORIGINS (e.g. production). When neither DEBUG nor TESTING is set
# and no explicit list is given, the list stays empty, matching production's
# same-origin deployment.
_env_trusted_origins = env("CSRF_TRUSTED_ORIGINS")
if _env_trusted_origins:
    CSRF_TRUSTED_ORIGINS = _env_trusted_origins.split(",")
else:
    CSRF_TRUSTED_ORIGINS = [FRONTEND_BASE_URL] if (DEBUG or TESTING) else []

# auth.E003 expects USERNAME_FIELD to be field-level unique, but Account uses a
# partial unique constraint on email (unique only while deletedAt IS NULL) so a
# soft-deleted account's email can be reused. Silence the check accordingly.
SILENCED_SYSTEM_CHECKS = ["auth.E003"]
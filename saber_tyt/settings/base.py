"""Configuración común del proyecto."""

import os
import ssl
import tempfile
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

DEBUG = os.getenv("DJANGO_DEBUG", "False").lower() in {"true", "1", "yes"}


def required_env(name):
    value = os.getenv(name)
    if not value:
        raise ImproperlyConfigured(
            f"Falta la variable {name}. Copie .env.example como .env y complete su valor."
        )
    return value


SECRET_KEY = required_env("DJANGO_SECRET_KEY")

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    "apps.accounts.apps.AccountsConfig",
    "apps.questions.apps.QuestionsConfig",
    "apps.quizzes.apps.QuizzesConfig",
    "apps.attempts.apps.AttemptsConfig",
    "apps.imports.apps.ImportsConfig",
    "apps.core.apps.CoreConfig",
    "apps.reports.apps.ReportsConfig",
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

ROOT_URLCONF = "saber_tyt.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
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

WSGI_APPLICATION = "saber_tyt.wsgi.application"
ASGI_APPLICATION = "saber_tyt.asgi.application"
AUTH_USER_MODEL = "accounts.Usuario"

def _build_db_options():
    options = {"charset": "utf8mb4"}
    use_ssl = os.getenv("DB_SSL", "False").lower() in {"true", "1", "yes"}
    if not use_ssl:
        return options

    ca_path = os.getenv("DB_SSL_CA", "").strip()
    ca_pem = os.getenv("DB_SSL_CA_PEM", "").strip()
    if not ca_path and ca_pem:
        pem_content = ca_pem.replace("\\n", "\n")
        ca_file = Path(tempfile.gettempdir()) / "simulador_tyt_db_ca.pem"
        ca_file.write_text(pem_content, encoding="utf-8")
        ca_path = str(ca_file)

    if ca_path:
        options["ssl"] = {"ca": ca_path}
        return options

    verify_ssl = os.getenv("DB_SSL_VERIFY", "False").lower() in {"true", "1", "yes"}
    try:
        import MySQLdb

        is_pymysql = getattr(MySQLdb, "__name__", "") == "pymysql"
    except ImportError:
        is_pymysql = True

    if is_pymysql:
        ctx = ssl.create_default_context()
        if not verify_ssl:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        options["ssl"] = ctx
    else:
        options["ssl_mode"] = "REQUIRED"
    return options


DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": required_env("DB_NAME"),
        "USER": required_env("DB_USER"),
        "PASSWORD": required_env("DB_PASSWORD"),
        "HOST": os.getenv("DB_HOST", "127.0.0.1"),
        "PORT": os.getenv("DB_PORT", "3306"),
        "CONN_MAX_AGE": int(os.getenv("DB_CONN_MAX_AGE", "0")),
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": _build_db_options(),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-co"
TIME_ZONE = os.getenv("DJANGO_TIME_ZONE", "UTC")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.accounts.authentication.AutenticacionJWTActiva",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DATETIME_FORMAT": "iso-8601",
    "DATE_FORMAT": "iso-8601",
    "TIME_FORMAT": "iso-8601",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Simulador Saber TyT — API REST",
    "DESCRIPTION": (
        "Servicios REST documentados con OpenAPI 3 / Swagger del Simulador de las Pruebas Saber TyT. "
        "Para probar endpoints protegidos con Try it out, inicia sesión en POST /api/auth/login/, "
        "copia el campo access y haz clic en Authorize (Bearer JWT)."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SWAGGER_UI_SETTINGS": {
        "persistAuthorization": True,
        "displayRequestDuration": True,
        "filter": True,
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

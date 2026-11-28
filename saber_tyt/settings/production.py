"""Configuración de producción para despliegue HTTPS (Vercel / Render)."""

import os

from .base import *  # noqa: F403
from .base import ALLOWED_HOSTS as BASE_ALLOWED_HOSTS
from .base import MIDDLEWARE as BASE_MIDDLEWARE

DEBUG = False

ALLOWED_HOSTS = list(BASE_ALLOWED_HOSTS)
for env_host in ("VERCEL_URL", "RENDER_EXTERNAL_HOSTNAME"):
    host_val = os.getenv(env_host, "").strip()
    if host_val and host_val not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(host_val)
if os.getenv("VERCEL") and ".vercel.app" not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(".vercel.app")

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
for env_host in ("VERCEL_URL", "RENDER_EXTERNAL_HOSTNAME"):
    host_val = os.getenv(env_host, "").strip()
    if host_val:
        https_origin = f"https://{host_val}"
        if https_origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(https_origin)

MIDDLEWARE = list(BASE_MIDDLEWARE)
if "whitenoise.middleware.WhiteNoiseMiddleware" not in MIDDLEWARE:
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

WHITENOISE_USE_FINDERS = True
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = os.getenv("DJANGO_SECURE_SSL_REDIRECT", "True").lower() in {
    "true",
    "1",
    "yes",
}
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_SECURE_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True

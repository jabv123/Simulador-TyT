"""Configuración WSGI del proyecto (compatible con Vercel, Render y Gunicorn)."""

import os

from django.core.wsgi import get_wsgi_application

default_settings = (
    "saber_tyt.settings.production"
    if (os.getenv("VERCEL") or os.getenv("RENDER"))
    else "saber_tyt.settings.development"
)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", default_settings)

application = get_wsgi_application()
app = application

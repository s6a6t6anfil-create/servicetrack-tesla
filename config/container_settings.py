import os

import dj_database_url
from django.conf import global_settings
from django.core.exceptions import ImproperlyConfigured

from . import settings as base
from .settings import *  # noqa: F403

if base.DEBUG:
    raise ImproperlyConfigured("Set DEBUG=0 for container settings.")

ALLOWED_HOSTS = [
    host.strip() for host in os.getenv("ALLOWED_HOSTS", "").split(",") if host.strip()
]
render_hostname = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if render_hostname and render_hostname not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(render_hostname)
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured("Set explicit allowed hosts for the container.")

local_http = os.getenv("CONTAINER_LOCAL_HTTP") == "1"
if local_http and not set(ALLOWED_HOSTS) <= {"localhost", "127.0.0.1", "[::1]"}:
    raise ImproperlyConfigured("Local HTTP requires loopback hosts.")

database_url = os.getenv("DATABASE_URL", "")
if not database_url.startswith(("postgresql://", "postgres://")):
    raise ImproperlyConfigured("Set DATABASE_URL to the PostgreSQL connection URL.")
DATABASES = {
    "default": dj_database_url.parse(database_url, conn_max_age=60, conn_health_checks=True),
}

SECURE_SSL_REDIRECT = not local_http
SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]
SESSION_COOKIE_SECURE = not local_http
CSRF_COOKIE_SECURE = not local_http
SECURE_HSTS_SECONDS = 86400 if not local_http else 0

# Enable only behind the hosting provider's trusted HTTPS proxy.
if os.getenv("TRUST_PROXY_HTTPS") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

STATIC_URL = "/static/"
MIDDLEWARE = [
    *base.MIDDLEWARE[:2],
    "whitenoise.middleware.WhiteNoiseMiddleware",
    *base.MIDDLEWARE[2:],
]
STORAGES = {
    **global_settings.STORAGES,
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

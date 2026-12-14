"""Production settings. Configure secrets and hosts in the deployment environment."""
import os

import dj_database_url

from .base import *  # noqa: F401,F403

DEBUG = False
if SECRET_KEY == "unsafe-local-key-change-me":
    raise RuntimeError("Set DJANGO_SECRET_KEY in the production environment.")

database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise RuntimeError("Set DATABASE_URL to the production PostgreSQL connection string.")
DATABASES = {
    "default": dj_database_url.parse(database_url, conn_max_age=600, ssl_require=True),
}

# Render supplies its service hostname at runtime. Add any custom domains via
# DJANGO_ALLOWED_HOSTS and DJANGO_CSRF_TRUSTED_ORIGINS in the service settings.
render_hostname = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if render_hostname:
    ALLOWED_HOSTS.append(render_hostname)

extra_csrf_origins = [
    origin.strip()
    for origin in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
CSRF_TRUSTED_ORIGINS = extra_csrf_origins
if render_hostname:
    CSRF_TRUSTED_ORIGINS.append(f"https://{render_hostname}")

SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
# Render's HTTP health probe may use the internal plain-HTTP hop; its endpoint
# still checks database readiness and is not an application page.
SECURE_REDIRECT_EXEMPT = [r"^health/$"]
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv("DJANGO_HSTS_INCLUDE_SUBDOMAINS", "false").lower() == "true"
SECURE_HSTS_PRELOAD = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

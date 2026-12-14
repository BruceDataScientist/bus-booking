"""Production settings. Configure secrets and hosts in the deployment environment."""
import os

from .base import *  # noqa: F401,F403

DEBUG = False
if SECRET_KEY == "unsafe-local-key-change-me":
    raise RuntimeError("Set DJANGO_SECRET_KEY in the production environment.")

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

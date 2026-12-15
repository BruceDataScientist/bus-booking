"""Production settings. Configure secrets and hosts in the deployment environment."""
import os

import dj_database_url

from .base import *  # noqa: F401,F403

DEBUG = False
if SECRET_KEY in {
    "unsafe-local-key-change-me",
    "replace-this-with-a-long-random-secret",
    "replace-this-with-a-generated-secret",
}:
    raise RuntimeError("Set a generated DJANGO_SECRET_KEY in the production environment.")

database_url = os.getenv("DATABASE_URL")
database_ssl_require = os.getenv("DJANGO_DATABASE_SSL_REQUIRE", "true").lower() == "true"
if database_url:
    database_config = dj_database_url.parse(
        database_url,
        conn_max_age=600,
        ssl_require=database_ssl_require,
    )
else:
    # Docker Compose can use separate variables to avoid URL-encoding the password.
    database_name = os.getenv("DATABASE_NAME")
    database_user = os.getenv("DATABASE_USER")
    database_password = os.getenv("DATABASE_PASSWORD")
    database_host = os.getenv("DATABASE_HOST")
    if not all([database_name, database_user, database_password, database_host]):
        raise RuntimeError("Set DATABASE_URL or all DATABASE_NAME/USER/PASSWORD/HOST variables.")

    database_config = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": database_name,
        "USER": database_user,
        "PASSWORD": database_password,
        "HOST": database_host,
        "PORT": os.getenv("DATABASE_PORT", "5432"),
        "CONN_MAX_AGE": 600,
    }
    if database_ssl_require:
        database_config["OPTIONS"] = {"sslmode": "require"}
DATABASES = {"default": database_config}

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

SECURE_SSL_REDIRECT = os.getenv("DJANGO_SECURE_SSL_REDIRECT", "true").lower() == "true"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
# Render's HTTP health probe may use the internal plain-HTTP hop; its endpoint
# still checks database readiness and is not an application page.
SECURE_REDIRECT_EXEMPT = [r"^health/$"]
secure_cookies = os.getenv("DJANGO_SECURE_COOKIES", "true").lower() == "true"
SESSION_COOKIE_SECURE = secure_cookies
CSRF_COOKIE_SECURE = secure_cookies
SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv("DJANGO_HSTS_INCLUDE_SUBDOMAINS", "false").lower() == "true"
SECURE_HSTS_PRELOAD = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

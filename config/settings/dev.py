"""Local settings: SQLite and helpful error pages."""
from .base import *  # noqa: F401,F403

DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() == "true"
if DEBUG:
    ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

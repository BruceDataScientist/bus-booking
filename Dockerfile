# Keep this Python version aligned with .python-version and the local environment.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod

WORKDIR /app

# Run the web process without root privileges.
RUN groupadd --system django \
    && useradd --system --gid django --create-home django

# Install production dependencies before copying app code for better build caching.
COPY requirements.txt requirements-prod.txt ./
RUN python -m pip install --no-cache-dir -r requirements-prod.txt

COPY --chown=django:django . .
RUN mkdir -p /app/staticfiles /app/media \
    && chown -R django:django /app/staticfiles /app/media

USER django
EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "120"]

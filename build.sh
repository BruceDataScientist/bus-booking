#!/usr/bin/env bash
# Render calls this during each build to install production packages and build static files.
set -o errexit

python -m pip install -r requirements-prod.txt
python manage.py collectstatic --no-input --settings=config.settings.prod

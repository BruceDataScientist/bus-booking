# Bus Ticket Booking System

A beginner-friendly Django project, built incrementally with a production-minded layout.

## Branch workflow

- `dev` is the integration branch.
- Build one feature on a short-lived branch from the latest `dev`.
- Push the feature branch, open a GitHub pull request into `dev`, review/merge it, then update local `dev` before starting the next feature.
- Keep `main` for reviewed releases.

## Local setup (Stage 1)

PowerShell commands from the project folder:

```powershell
py -m venv myenv
.\myenv\Scripts\Activate.ps1
Copy-Item .env.example .env
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
python manage.py check
```

`Copy-Item` creates a local secrets/config file; set `DJANGO_SECRET_KEY` to a random value before real deployment. Stage-specific run and migration commands are added as the app is built.

## Configuration

- Local work uses `config.settings.dev` and SQLite.
- Deployment uses `config.settings.prod`, `DJANGO_SECRET_KEY`, and `DJANGO_ALLOWED_HOSTS` environment variables.
- Never commit `.env`, the SQLite database, or uploaded media.

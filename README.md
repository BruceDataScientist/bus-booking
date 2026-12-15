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
- Deployment uses `config.settings.prod`, PostgreSQL via `DATABASE_URL`, `DJANGO_SECRET_KEY`, and host/CSRF settings from the deployment environment.
- Never commit `.env`, the SQLite database, or uploaded media.

## Stage 2: database models

The built-in Django `User` model is used for passengers and administrators. Bus, seat, route, trip, booking, booked-seat, and payment tables are defined in their respective apps. After changing a model, create and apply its migration:

```powershell
python manage.py makemigrations
python manage.py migrate
```

`makemigrations` writes versioned schema changes; `migrate` applies those changes to the local SQLite database. Active held or booked seats have a database uniqueness constraint for `(trip, seat)`.

To create example trips and seats for local development, run `python manage.py seed_sample_data`. The command can be repeated safely.

## Stage 3: passenger accounts

Register at `/accounts/register/`, sign in at `/accounts/login/`, and edit your own name and email at `/accounts/profile/`. Logout uses a CSRF-protected POST form. Django's built-in `User` and password validators handle account storage and password security.

## Stage 4: bus search

The home page redirects to `/buses/`. Search requires a source, destination, and travel date; optional filters cover AC/non-AC, seater/sleeper, fare range, and departure-time range. Results include currently available seat counts. Search is open to visitors; selecting and holding seats is added in a later stage.

## Stage 5: seat selection and holds

Sign in and choose seats from a trip's seat map. The server accepts at most six passengers, validates passenger details, and uses a database transaction plus a conditional unique constraint to hold each selected seat for five minutes. Expired holds are released when the seat map is opened or another hold is requested.

## Stage 6: dummy payment

The checkout page offers simulated success and failure outcomes. A successful result confirms the booking and seats; a failed result records the payment attempt and releases the held seats. The demo never collects or charges real payment details.

## Stage 7: booking history and cancellation

Signed-in passengers can view only their own booking history and details. Confirmed bookings can be cancelled before departure: refunds are 90% at least 24 hours before departure and 50% closer to departure. Cancelled seats are released. Confirmed bookings also have a downloadable PDF ticket.

## Stage 8: staff dashboard

Staff users can open `/dashboard/` for payment totals, successful booking counts, seats filled, and trips departing on a selected date. Each trip links to a passenger list. Non-staff users are redirected to the admin sign-in page.

## Stage 9: production deployment on Render

Local development continues to use SQLite. Production settings require PostgreSQL, a secret key, and secure HTTPS settings. `render.yaml` defines the web service and database; `build.sh` installs production dependencies and collects static files; Render applies database migrations before starting Gunicorn. The `/health/` endpoint checks both Django and the database connection.

To deploy, push and merge the deployment branch into `dev`, then create a Blueprint in Render and connect this repository. The Blueprint follows `dev` for initial deployment; after promoting a reviewed release to `main`, change its `branch` field to `main`. Review the service plan and estimated charges before applying the Blueprint. After the first successful deploy, use the Render Shell to create an admin user with `python manage.py createsuperuser`. Add any custom domain to `DJANGO_ALLOWED_HOSTS` and its `https://` origin to `DJANGO_CSRF_TRUSTED_ORIGINS`.

Run `python manage.py check --deploy --settings=config.settings.prod` from the Render Shell after the service has its generated secret, database URL, and hostname environment variables.

The Blueprint uses paid plans so the database is persistent. Render documents that free web services have ephemeral filesystems and free PostgreSQL databases expire after 30 days; free services are intended for testing rather than durable production data. See [Render's free plan limitations](https://render.com/docs/free) and [Django deployment guide](https://render.com/docs/deploy-django).

## Stage 10: Docker deployment

`Dockerfile` builds a non-root Gunicorn image. `compose.yaml` runs that image with PostgreSQL and persistent database, static-file, and media volumes. A one-shot `migrate` service applies migrations and collects static files. The optional Caddy service provides HTTPS when a domain points to the Docker host.

### Local Docker test in WSL

```bash
cp .env.example .env
```

Edit `.env`: set `DJANGO_SECRET_KEY` to a generated secret and replace `POSTGRES_PASSWORD` with a long random alphanumeric value. For local HTTP testing, keep `DJANGO_SECURE_SSL_REDIRECT=False` and `DJANGO_SECURE_COOKIES=False`.

```bash
docker compose build
docker compose run --rm migrate
docker compose up -d web
docker compose exec web python manage.py createsuperuser
```

Open `http://localhost:8000/`. The database and uploaded media are stored in named volumes, which remain when you run `docker compose down`.

### HTTPS deployment on a Docker host

Set `DOMAIN` to a DNS name pointing at the host, include that domain in `DJANGO_ALLOWED_HOSTS`, and set `DJANGO_CSRF_TRUSTED_ORIGINS` to its `https://` origin. Set `DJANGO_SECURE_SSL_REDIRECT=True` and `DJANGO_SECURE_COOKIES=True` in `.env`, then run:

```bash
docker compose build
docker compose run --rm migrate
docker compose --profile https up -d web caddy
docker compose exec web python manage.py createsuperuser
```

Caddy serves HTTPS on ports 80 and 443 and proxies requests to the app. The app port is bound to localhost so public traffic goes through the HTTPS proxy. Check service status with `docker compose ps` and logs with `docker compose logs -f web`. Back up the PostgreSQL volume regularly; container volumes protect data from container replacement but are not a backup system.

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

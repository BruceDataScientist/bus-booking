"""Create a small, repeatable set of trips for local development."""
from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.buses.models import Bus, Route, Seat, Trip


class Command(BaseCommand):
    help = "Create sample buses, routes, seats, and upcoming trips. Safe to run more than once."

    def handle(self, *args, **options):
        bus, _ = Bus.objects.update_or_create(
            registration_number="KA01AB1234",
            defaults={
                "operator_name": "Demo Travels",
                "name": "City Express",
                "comfort": Bus.Comfort.AC,
                "layout": Bus.Layout.SEATER,
                "is_active": True,
            },
        )
        route, _ = Route.objects.get_or_create(
            origin="Bengaluru",
            destination="Chennai",
            defaults={"distance_km": 350, "is_active": True},
        )

        # A consistent numbered layout makes it easy to try seat selection later.
        for number in range(1, 21):
            Seat.objects.get_or_create(bus=bus, seat_number=f"A{number}")

        local_now = timezone.localtime()
        tomorrow = local_now.date() + timedelta(days=1)
        for days_ahead, departure_time in ((1, time(8, 0)), (2, time(16, 30))):
            departure_date = local_now.date() + timedelta(days=days_ahead)
            departure = timezone.make_aware(datetime.combine(departure_date, departure_time))
            Trip.objects.update_or_create(
                bus=bus,
                route=route,
                departure_at=departure,
                defaults={
                    "arrival_at": departure + timedelta(hours=6),
                    "fare": "650.00",
                    "status": Trip.Status.SCHEDULED,
                },
            )

        self.stdout.write(self.style.SUCCESS(f"Sample data is ready. Trips depart from {tomorrow:%Y-%m-%d} onward."))

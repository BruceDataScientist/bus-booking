"""Access and report tests for the staff dashboard."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.buses.models import Bus, Route, Seat, Trip


class DashboardAccessTests(TestCase):
    def test_non_staff_user_is_sent_to_admin_login(self):
        user = get_user_model().objects.create_user(username="passenger", password="passenger-password")
        self.client.force_login(user)

        response = self.client.get(reverse("dashboard:index"))

        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)

    def test_staff_user_can_open_dashboard(self):
        staff = get_user_model().objects.create_user(
            username="staff", password="staff-password", is_staff=True
        )
        self.client.force_login(staff)

        response = self.client.get(reverse("dashboard:index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Admin dashboard")


class DashboardReportTests(TestCase):
    def test_trip_list_shows_seat_capacity_for_staff(self):
        staff = get_user_model().objects.create_user(username="dispatcher", is_staff=True)
        bus = Bus.objects.create(operator_name="Example Travels", name="Coach", registration_number="DASH100")
        Seat.objects.bulk_create([Seat(bus=bus, seat_number=f"S{number}") for number in range(1, 11)])
        route = Route.objects.create(origin="Surat", destination="Ahmedabad")
        now = timezone.now()
        Trip.objects.create(
            bus=bus,
            route=route,
            departure_at=now,
            arrival_at=now + timedelta(hours=4),
            fare=Decimal("400.00"),
        )
        self.client.force_login(staff)

        response = self.client.get(reverse("dashboard:index"), {"date": timezone.localdate().isoformat()})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Surat")
        self.assertContains(response, "0 / 10")

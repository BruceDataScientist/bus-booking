"""Tests for seat-hold limits, expiry, and duplicate-seat protection."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.buses.models import Bus, Route, Seat, Trip
from apps.bookings.models import BookedSeat, Booking
from apps.bookings.services import SeatHoldError, create_seat_hold, expire_due_holds


class SeatHoldServiceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="rider", password="test-password")
        self.bus = Bus.objects.create(
            operator_name="Example Travels",
            name="City Coach",
            registration_number="TEST100",
        )
        self.route = Route.objects.create(origin="Pune", destination="Mumbai")
        now = timezone.now()
        self.trip = Trip.objects.create(
            bus=self.bus,
            route=self.route,
            departure_at=now + timedelta(days=1),
            arrival_at=now + timedelta(days=1, hours=4),
            fare=Decimal("500.00"),
        )
        self.seats = [Seat.objects.create(bus=self.bus, seat_number=f"A{number}") for number in range(1, 8)]

    def passenger(self, seat):
        return {
            "seat_id": seat.pk,
            "passenger_name": "Sample Passenger",
            "passenger_age": 25,
            "passenger_gender": BookedSeat.Gender.OTHER,
        }

    def test_hold_expires_after_five_minutes_and_releases_seat(self):
        now = timezone.now()
        booking = create_seat_hold(user=self.user, trip=self.trip, passengers=[self.passenger(self.seats[0])], now=now)
        self.assertEqual(booking.hold_expires_at, now + timedelta(minutes=5))

        expired_count = expire_due_holds(trip=self.trip, now=now + timedelta(minutes=6))
        self.assertEqual(expired_count, 1)
        booking.refresh_from_db()
        seat_assignment = booking.seats.get()
        self.assertEqual(booking.status, Booking.Status.EXPIRED)
        self.assertEqual(seat_assignment.status, BookedSeat.Status.EXPIRED)

    def test_active_seat_cannot_be_held_twice(self):
        passenger = self.passenger(self.seats[0])
        create_seat_hold(user=self.user, trip=self.trip, passengers=[passenger])

        with self.assertRaises(SeatHoldError):
            create_seat_hold(user=self.user, trip=self.trip, passengers=[passenger])

    def test_booking_is_limited_to_six_seats(self):
        passengers = [self.passenger(seat) for seat in self.seats[:7]]

        with self.assertRaises(SeatHoldError):
            create_seat_hold(user=self.user, trip=self.trip, passengers=passengers)

    def test_departed_trip_cannot_be_held(self):
        self.trip.departure_at = timezone.now() - timedelta(minutes=1)
        self.trip.save(update_fields=["departure_at"])

        with self.assertRaises(SeatHoldError):
            create_seat_hold(user=self.user, trip=self.trip, passengers=[self.passenger(self.seats[0])])

"""Tests for simulated payment outcomes and seat release."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.bookings.models import BookedSeat, Booking
from apps.bookings.services import create_seat_hold
from apps.buses.models import Bus, Route, Seat, Trip
from apps.payments.models import Payment
from apps.payments.services import process_dummy_payment


class DummyPaymentTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="payer", password="test-password")
        bus = Bus.objects.create(operator_name="Example Travels", name="Coach", registration_number="PAY100")
        route = Route.objects.create(origin="Jaipur", destination="Delhi")
        now = timezone.now()
        self.trip = Trip.objects.create(
            bus=bus,
            route=route,
            departure_at=now + timedelta(days=1),
            arrival_at=now + timedelta(days=1, hours=5),
            fare=Decimal("700.00"),
        )
        self.seat = Seat.objects.create(bus=bus, seat_number="S1")
        self.booking = create_seat_hold(
            user=self.user,
            trip=self.trip,
            passengers=[{
                "seat_id": self.seat.pk,
                "passenger_name": "Demo Rider",
                "passenger_age": 30,
                "passenger_gender": BookedSeat.Gender.OTHER,
            }],
        )

    def test_success_confirms_booking_and_seat(self):
        payment = process_dummy_payment(
            user=self.user,
            booking_reference=self.booking.reference,
            result="success",
        )

        self.booking.refresh_from_db()
        seat_assignment = self.booking.seats.get()
        self.assertEqual(payment.status, Payment.Status.SUCCEEDED)
        self.assertEqual(self.booking.status, Booking.Status.CONFIRMED)
        self.assertEqual(seat_assignment.status, BookedSeat.Status.BOOKED)
        self.assertIsNone(seat_assignment.hold_expires_at)

    def test_failure_records_attempt_and_releases_seat(self):
        payment = process_dummy_payment(
            user=self.user,
            booking_reference=self.booking.reference,
            result="failure",
        )

        self.booking.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.FAILED)
        self.assertEqual(self.booking.status, Booking.Status.FAILED)
        self.assertEqual(self.booking.seats.get().status, BookedSeat.Status.EXPIRED)

        replacement = create_seat_hold(
            user=self.user,
            trip=self.trip,
            passengers=[{
                "seat_id": self.seat.pk,
                "passenger_name": "Another Rider",
                "passenger_age": 22,
                "passenger_gender": BookedSeat.Gender.OTHER,
            }],
        )
        self.assertEqual(replacement.status, Booking.Status.HELD)

    def test_expired_hold_cannot_be_paid(self):
        later = self.booking.hold_expires_at + timedelta(seconds=1)

        payment = process_dummy_payment(
            user=self.user,
            booking_reference=self.booking.reference,
            result="success",
            now=later,
        )

        self.booking.refresh_from_db()
        self.assertIsNone(payment)
        self.assertEqual(self.booking.status, Booking.Status.EXPIRED)
        self.assertEqual(self.booking.seats.get().status, BookedSeat.Status.EXPIRED)

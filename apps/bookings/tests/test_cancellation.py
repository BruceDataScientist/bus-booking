"""Tests for refund timing, seat release, and private booking pages."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.bookings.cancellation import CancellationError, cancel_booking
from apps.bookings.models import BookedSeat, Booking
from apps.bookings.services import create_seat_hold
from apps.buses.models import Bus, Route, Seat, Trip
from apps.payments.models import Payment


class CancellationTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(username="ticket-holder", password="test-password")
        self.other_user = user_model.objects.create_user(username="another-rider", password="test-password")
        bus = Bus.objects.create(operator_name="Example Travels", name="Coach", registration_number="CANCEL100")
        route = Route.objects.create(origin="Indore", destination="Bhopal")
        now = timezone.now()
        self.trip = Trip.objects.create(
            bus=bus,
            route=route,
            departure_at=now + timedelta(days=3),
            arrival_at=now + timedelta(days=3, hours=4),
            fare=Decimal("1000.00"),
        )
        self.seat = Seat.objects.create(bus=bus, seat_number="C1")

    def create_confirmed_booking(self, departure_at=None):
        if departure_at is not None:
            self.trip.departure_at = departure_at
            self.trip.save(update_fields=["departure_at"])
        booking = create_seat_hold(
            user=self.user,
            trip=self.trip,
            passengers=[{
                "seat_id": self.seat.pk,
                "passenger_name": "Ticket Holder",
                "passenger_age": 29,
                "passenger_gender": BookedSeat.Gender.OTHER,
            }],
        )
        booking.status = Booking.Status.CONFIRMED
        booking.hold_expires_at = None
        booking.save(update_fields=["status", "hold_expires_at", "updated_at"])
        booking.seats.update(status=BookedSeat.Status.BOOKED, hold_expires_at=None)
        Payment.objects.create(booking=booking, status=Payment.Status.SUCCEEDED, amount=booking.total_fare)
        return booking

    def test_cancellation_at_least_24_hours_before_departure_refunds_90_percent(self):
        now = timezone.now()
        departure = now + timedelta(hours=24)
        booking = self.create_confirmed_booking(departure)

        cancelled = cancel_booking(user=self.user, booking_reference=booking.reference, now=now)

        self.assertEqual(cancelled.status, Booking.Status.CANCELLED)
        self.assertEqual(cancelled.refund_amount, Decimal("900.00"))
        self.assertEqual(cancelled.seats.get().status, BookedSeat.Status.CANCELLED)
        payment = cancelled.payments.get()
        self.assertEqual(payment.status, Payment.Status.REFUNDED)
        self.assertEqual(payment.refund_amount, Decimal("900.00"))

    def test_cancellation_less_than_24_hours_before_departure_refunds_50_percent(self):
        now = timezone.now()
        departure = now + timedelta(hours=23)
        booking = self.create_confirmed_booking(departure)

        cancelled = cancel_booking(user=self.user, booking_reference=booking.reference, now=now)

        self.assertEqual(cancelled.refund_amount, Decimal("500.00"))

    def test_cannot_cancel_after_departure(self):
        departure = timezone.now() + timedelta(hours=1)
        booking = self.create_confirmed_booking(departure)

        with self.assertRaises(CancellationError):
            cancel_booking(
                user=self.user,
                booking_reference=booking.reference,
                now=departure + timedelta(seconds=1),
            )

        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CONFIRMED)

    def test_cancelled_seat_can_be_held_again(self):
        now = timezone.now()
        booking = self.create_confirmed_booking(now + timedelta(days=2))
        cancel_booking(user=self.user, booking_reference=booking.reference, now=now)

        replacement = create_seat_hold(
            user=self.user,
            trip=self.trip,
            passengers=[{
                "seat_id": self.seat.pk,
                "passenger_name": "New Passenger",
                "passenger_age": 20,
                "passenger_gender": BookedSeat.Gender.OTHER,
            }],
        )

        self.assertEqual(replacement.status, Booking.Status.HELD)

    def test_user_cannot_view_another_users_booking(self):
        booking = self.create_confirmed_booking()
        self.client.force_login(self.other_user)

        response = self.client.get(reverse("bookings:detail", args=[booking.reference]))

        self.assertEqual(response.status_code, 404)

    def test_confirmed_booking_has_a_pdf_ticket(self):
        booking = self.create_confirmed_booking()
        self.client.force_login(self.user)

        response = self.client.get(reverse("bookings:ticket_pdf", args=[booking.reference]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))

"""Rules for processing the project's simulated payment attempts."""
from django.db import transaction
from django.utils import timezone

from apps.bookings.models import BookedSeat, Booking
from apps.bookings.services import expire_due_holds

from .models import Payment


class PaymentError(Exception):
    """The payment could not be applied to the booking."""


def process_dummy_payment(*, user, booking_reference, result, now=None):
    """Confirm seats on success or release them on failure, in one transaction.

    Returns the saved Payment, or None if the hold had expired before checkout.
    """
    now = now or timezone.now()
    initial_booking = Booking.objects.filter(reference=booking_reference, user=user).select_related("trip").first()
    if initial_booking is None:
        raise PaymentError("Booking was not found.")

    # Expire overdue holds before locking and re-reading the booking.
    expire_due_holds(trip=initial_booking.trip, now=now)

    with transaction.atomic():
        booking = (
            Booking.objects.select_for_update()
            .select_related("trip")
            .filter(reference=booking_reference, user=user)
            .first()
        )
        if booking is None:
            raise PaymentError("Booking was not found.")
        if booking.status == Booking.Status.EXPIRED:
            return None
        if booking.status != Booking.Status.HELD:
            raise PaymentError("This booking is no longer awaiting payment.")

        seat_rows = list(
            BookedSeat.objects.select_for_update().filter(
                booking=booking,
                status=BookedSeat.Status.HELD,
            )
        )
        hold_is_expired = booking.hold_expires_at is None or booking.hold_expires_at <= now
        trip_has_departed = booking.trip.departure_at <= now
        if hold_is_expired or trip_has_departed or not seat_rows:
            BookedSeat.objects.filter(booking=booking, status=BookedSeat.Status.HELD).update(
                status=BookedSeat.Status.EXPIRED
            )
            booking.status = Booking.Status.EXPIRED
            booking.hold_expires_at = None
            booking.save(update_fields=["status", "hold_expires_at", "updated_at"])
            return None

        if result not in {"success", "failure"}:
            raise PaymentError("Choose a valid payment result.")

        payment = Payment.objects.create(
            booking=booking,
            provider="dummy",
            amount=booking.total_fare,
            status=Payment.Status.PENDING,
        )

        if result == "success":
            BookedSeat.objects.filter(booking=booking, status=BookedSeat.Status.HELD).update(
                status=BookedSeat.Status.BOOKED,
                hold_expires_at=None,
            )
            booking.status = Booking.Status.CONFIRMED
            payment.status = Payment.Status.SUCCEEDED
        else:
            # A failed attempt releases these seats immediately for other riders.
            BookedSeat.objects.filter(booking=booking, status=BookedSeat.Status.HELD).update(
                status=BookedSeat.Status.EXPIRED
            )
            booking.status = Booking.Status.FAILED
            payment.status = Payment.Status.FAILED

        booking.hold_expires_at = None
        booking.save(update_fields=["status", "hold_expires_at", "updated_at"])
        payment.save(update_fields=["status", "updated_at"])
        return payment

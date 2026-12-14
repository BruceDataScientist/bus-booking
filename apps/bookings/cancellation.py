"""Transaction-safe cancellation and refund rules."""
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone

from apps.payments.models import Payment

from .models import BookedSeat, Booking


class CancellationError(Exception):
    """A booking cannot be cancelled in its current state."""


def cancel_booking(*, user, booking_reference, now=None):
    """Cancel a confirmed booking and record its policy-based dummy refund."""
    now = now or timezone.now()
    with transaction.atomic():
        booking = (
            Booking.objects.select_for_update()
            .select_related("trip")
            .filter(reference=booking_reference, user=user)
            .first()
        )
        if booking is None:
            raise CancellationError("Booking was not found.")
        if booking.status != Booking.Status.CONFIRMED:
            raise CancellationError("Only confirmed bookings can be cancelled.")
        if booking.trip.departure_at <= now:
            raise CancellationError("A trip cannot be cancelled after it has departed.")

        payment = Payment.objects.select_for_update().filter(
            booking=booking,
            status=Payment.Status.SUCCEEDED,
        ).order_by("-created_at").first()
        if payment is None:
            raise CancellationError("No successful payment was found for this booking.")

        booked_seats = BookedSeat.objects.select_for_update().filter(
            booking=booking,
            status=BookedSeat.Status.BOOKED,
        )
        if not booked_seats.exists():
            raise CancellationError("This booking has no active seats to cancel.")

        time_until_departure = booking.trip.departure_at - now
        refund_rate = Decimal("0.90") if time_until_departure >= timedelta(hours=24) else Decimal("0.50")
        refund_amount = (booking.total_fare * refund_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        booked_seats.update(status=BookedSeat.Status.CANCELLED)
        payment.status = Payment.Status.REFUNDED
        payment.refund_amount = refund_amount
        payment.save(update_fields=["status", "refund_amount", "updated_at"])

        booking.status = Booking.Status.CANCELLED
        booking.cancelled_at = now
        booking.refund_amount = refund_amount
        booking.save(update_fields=["status", "cancelled_at", "refund_amount", "updated_at"])
        return booking

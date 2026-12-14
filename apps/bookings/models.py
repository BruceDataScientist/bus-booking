"""Bookings and per-passenger seat assignments."""
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Booking(models.Model):
    """A customer's attempt to reserve one or more seats for a single trip."""

    class Status(models.TextChoices):
        HELD = "held", "Held for payment"
        CONFIRMED = "confirmed", "Confirmed"
        FAILED = "failed", "Payment failed"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Hold expired"

    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings")
    trip = models.ForeignKey("buses.Trip", on_delete=models.PROTECT, related_name="bookings")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.HELD)
    total_fare = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    hold_expires_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "status"], name="booking_user_status_idx")]
        constraints = [
            models.CheckConstraint(condition=Q(total_fare__gte=0), name="booking_total_cannot_be_negative"),
            models.CheckConstraint(condition=Q(refund_amount__isnull=True) | Q(refund_amount__gte=0), name="booking_refund_cannot_be_negative"),
        ]

    def __str__(self):
        return f"{self.reference} ({self.get_status_display()})"


class BookedSeat(models.Model):
    """A passenger's seat on a trip, including temporary holds during checkout."""

    class Status(models.TextChoices):
        HELD = "held", "Held"
        BOOKED = "booked", "Booked"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

    class Gender(models.TextChoices):
        FEMALE = "female", "Female"
        MALE = "male", "Male"
        OTHER = "other", "Other"
        PREFER_NOT_TO_SAY = "prefer_not_to_say", "Prefer not to say"

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="seats")
    trip = models.ForeignKey("buses.Trip", on_delete=models.PROTECT, related_name="booked_seats")
    seat = models.ForeignKey("buses.Seat", on_delete=models.PROTECT, related_name="trip_assignments")
    passenger_name = models.CharField(max_length=120)
    passenger_age = models.PositiveSmallIntegerField()
    passenger_gender = models.CharField(max_length=20, choices=Gender.choices)
    fare = models.DecimalField(max_digits=9, decimal_places=2)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.HELD)
    hold_expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["seat__seat_number"]
        indexes = [models.Index(fields=["trip", "status"], name="seat_trip_status_idx")]
        constraints = [
            # A seat can be held or booked only once per trip. Cancelled and
            # expired rows stay for history but no longer block the seat.
            models.UniqueConstraint(
                fields=["trip", "seat"],
                condition=Q(status__in=["held", "booked"]),
                name="unique_active_seat_per_trip",
            ),
            models.CheckConstraint(condition=Q(passenger_age__gte=0) & Q(passenger_age__lte=120), name="passenger_age_is_valid"),
            models.CheckConstraint(condition=Q(fare__gte=0), name="booked_seat_fare_cannot_be_negative"),
        ]

    def clean(self):
        super().clean()
        if self.booking_id and self.trip_id and self.booking.trip_id != self.trip_id:
            raise ValidationError({"trip": "The seat assignment must use the booking's trip."})
        if self.seat_id and self.trip_id and self.seat.bus_id != self.trip.bus_id:
            raise ValidationError({"seat": "This seat does not belong to the bus assigned to this trip."})

    @property
    def is_hold_expired(self):
        """Check expiry without changing the database; cleanup is handled by booking services."""
        return self.status == self.Status.HELD and self.hold_expires_at is not None and self.hold_expires_at <= timezone.now()

    def __str__(self):
        return f"{self.trip} - {self.seat.seat_number} ({self.get_status_display()})"

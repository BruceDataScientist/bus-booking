"""Business rules for temporary seat holds during checkout."""
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.buses.models import Seat, Trip

from .models import BookedSeat, Booking

MAX_SEATS_PER_BOOKING = 6
HOLD_DURATION = timedelta(minutes=5)
ACTIVE_SEAT_STATUSES = (BookedSeat.Status.HELD, BookedSeat.Status.BOOKED)


class SeatHoldError(Exception):
    """A booking request could not reserve the requested seats."""


def expire_due_holds(*, trip=None, now=None):
    """Mark expired holds released so they no longer block the unique seat constraint."""
    now = now or timezone.now()
    bookings = Booking.objects.filter(status=Booking.Status.HELD, hold_expires_at__lte=now)
    if trip is not None:
        bookings = bookings.filter(trip=trip)

    expired_ids = list(bookings.values_list("id", flat=True))
    if not expired_ids:
        return 0

    BookedSeat.objects.filter(
        booking_id__in=expired_ids,
        status=BookedSeat.Status.HELD,
    ).update(status=BookedSeat.Status.EXPIRED)
    return Booking.objects.filter(id__in=expired_ids).update(status=Booking.Status.EXPIRED)


def create_seat_hold(*, user, trip, passengers, now=None):
    """Atomically reserve one to six seats for five minutes.

    `passengers` is a list of dictionaries with seat_id, passenger_name,
    passenger_age, and passenger_gender keys. The database unique constraint
    remains the final protection against two users racing for one seat.
    """
    now = now or timezone.now()
    if not 1 <= len(passengers) <= MAX_SEATS_PER_BOOKING:
        raise SeatHoldError(f"Choose between 1 and {MAX_SEATS_PER_BOOKING} seats.")

    seat_ids = [item["seat_id"] for item in passengers]
    if len(set(seat_ids)) != len(seat_ids):
        raise SeatHoldError("A seat can only be selected once.")
    for passenger in passengers:
        name = passenger.get("passenger_name")
        age = passenger.get("passenger_age")
        gender = passenger.get("passenger_gender")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
            raise SeatHoldError("Enter a valid passenger name for every selected seat.")
        if not isinstance(age, int) or not 0 <= age <= 120:
            raise SeatHoldError("Passenger age must be between 0 and 120.")
        if gender not in BookedSeat.Gender.values:
            raise SeatHoldError("Choose a valid gender for every passenger.")

    try:
        with transaction.atomic():
            # On databases that support row locks, serialize new holds for this trip.
            locked_trip = Trip.objects.select_for_update().select_related("bus").get(pk=trip.pk)
            expire_due_holds(trip=locked_trip, now=now)

            if locked_trip.status != Trip.Status.SCHEDULED or locked_trip.departure_at <= now:
                raise SeatHoldError("This trip is no longer open for booking.")
            if not locked_trip.bus.is_active:
                raise SeatHoldError("This bus is not currently available for booking.")

            seats = list(Seat.objects.filter(pk__in=seat_ids, bus_id=locked_trip.bus_id))
            if len(seats) != len(seat_ids):
                raise SeatHoldError("One or more selected seats do not belong to this trip's bus.")
            seats_by_id = {seat.pk: seat for seat in seats}

            occupied = BookedSeat.objects.filter(
                trip=locked_trip,
                seat_id__in=seat_ids,
                status__in=ACTIVE_SEAT_STATUSES,
            ).exists()
            if occupied:
                raise SeatHoldError("A selected seat was just taken. Please choose again.")

            expires_at = now + HOLD_DURATION
            booking = Booking.objects.create(
                user=user,
                trip=locked_trip,
                status=Booking.Status.HELD,
                total_fare=locked_trip.fare * len(passengers),
                hold_expires_at=expires_at,
            )

            for passenger in passengers:
                BookedSeat.objects.create(
                    booking=booking,
                    trip=locked_trip,
                    seat=seats_by_id[passenger["seat_id"]],
                    passenger_name=passenger["passenger_name"].strip(),
                    passenger_age=passenger["passenger_age"],
                    passenger_gender=passenger["passenger_gender"],
                    fare=locked_trip.fare,
                    status=BookedSeat.Status.HELD,
                    hold_expires_at=expires_at,
                )

            return booking
    except IntegrityError as error:
        # The partial unique index handles races even when row locks are not supported.
        raise SeatHoldError("A selected seat was just taken. Please choose again.") from error

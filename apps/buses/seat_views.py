"""Trip seat map and authenticated temporary seat holds."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.bookings.models import BookedSeat, Booking
from apps.bookings.services import ACTIVE_SEAT_STATUSES, SeatHoldError, create_seat_hold, expire_due_holds

from .hold_forms import SeatHoldForm
from .models import Trip


@login_required
def select_seats(request, trip_id):
    """Show seat states and create a five-minute hold for the signed-in passenger."""
    trip = get_object_or_404(
        Trip.objects.select_related("bus", "route"),
        pk=trip_id,
        status=Trip.Status.SCHEDULED,
        bus__is_active=True,
    )
    expire_due_holds(trip=trip)

    if trip.departure_at <= timezone.now():
        messages.error(request, "This trip has already departed and cannot be booked.")
        return redirect("buses:search")

    if request.method == "POST":
        form = SeatHoldForm(request.POST, trip=trip)
        if form.is_valid():
            try:
                booking = create_seat_hold(
                    user=request.user,
                    trip=trip,
                    passengers=form.cleaned_data["passengers"],
                )
            except SeatHoldError as error:
                form.add_error(None, str(error))
            else:
                return redirect(f"{request.path}?booking={booking.reference}")
    else:
        form = SeatHoldForm(trip=trip)

    held_booking = None
    booking_reference = request.GET.get("booking")
    if booking_reference:
        held_booking = Booking.objects.filter(
            reference=booking_reference,
            user=request.user,
            trip=trip,
        ).first()

    active_assignments = BookedSeat.objects.filter(
        trip=trip,
        status__in=ACTIVE_SEAT_STATUSES,
    ).select_related("seat")
    assignments_by_seat = {assignment.seat_id: assignment for assignment in active_assignments}
    selected_ids = {str(seat_id) for seat_id in (form["seats"].value() or [])}
    seat_map = []
    for seat in trip.bus.seats.all():
        assignment = assignments_by_seat.get(seat.pk)
        state = assignment.status if assignment else "available"
        item = {"seat": seat, "state": state, "selected": str(seat.pk) in selected_ids}
        if state == "available":
            prefix = f"passenger_{seat.pk}"
            item.update({
                "name_field": form[f"{prefix}_name"],
                "age_field": form[f"{prefix}_age"],
                "gender_field": form[f"{prefix}_gender"],
            })
        seat_map.append(item)

    return render(request, "buses/seat_selection.html", {
        "trip": trip,
        "seat_map": seat_map,
        "form": form,
        "held_booking": held_booking,
    })

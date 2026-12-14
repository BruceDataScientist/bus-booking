"""Staff-only revenue, booking, and trip passenger reports."""
from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from apps.bookings.models import BookedSeat, Booking
from apps.buses.models import Trip
from apps.payments.models import Payment

from .forms import ReportDateForm


@staff_member_required
def index(request):
    """Show daily payment totals and seat fill for a selected local date."""
    today = timezone.localdate()
    form = ReportDateForm(request.GET or None, initial={"date": today})
    report_date = today
    if form.is_bound and form.is_valid():
        report_date = form.cleaned_data["date"]

    payments_received = Payment.objects.filter(
        created_at__date=report_date,
        status__in=[Payment.Status.SUCCEEDED, Payment.Status.REFUNDED],
    )
    gross_revenue = payments_received.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    refunds_today = Payment.objects.filter(
        status=Payment.Status.REFUNDED,
        updated_at__date=report_date,
    ).aggregate(total=Sum("refund_amount"))["total"] or Decimal("0.00")
    payment_count = payments_received.values("booking_id").distinct().count()

    trips = (
        Trip.objects.filter(departure_at__date=report_date)
        .select_related("bus", "route")
        .annotate(
            seat_capacity=Count("bus__seats", distinct=True),
            seats_filled=Count(
                "booked_seats",
                filter=Q(booked_seats__status=BookedSeat.Status.BOOKED),
                distinct=True,
            ),
            booking_count=Count(
                "bookings",
                filter=Q(bookings__status__in=[Booking.Status.CONFIRMED, Booking.Status.CANCELLED]),
                distinct=True,
            ),
        )
        .order_by("departure_at")
    )
    seats_filled = sum(trip.seats_filled for trip in trips)
    seat_capacity = sum(trip.seat_capacity for trip in trips)

    return render(request, "dashboard/index.html", {
        "form": form,
        "report_date": report_date,
        "gross_revenue": gross_revenue,
        "refunds_today": refunds_today,
        "net_revenue": gross_revenue - refunds_today,
        "payment_count": payment_count,
        "seats_filled": seats_filled,
        "seat_capacity": seat_capacity,
        "trips": trips,
    })


@staff_member_required
def trip_passengers(request, trip_id):
    """List active booked passengers for one trip; staff access is required."""
    trip = get_object_or_404(Trip.objects.select_related("route", "bus"), pk=trip_id)
    passengers = BookedSeat.objects.filter(
        trip=trip,
        status=BookedSeat.Status.BOOKED,
        booking__status=Booking.Status.CONFIRMED,
    ).select_related("seat", "booking", "booking__user").order_by("seat__seat_number")
    return render(request, "dashboard/trip_passengers.html", {"trip": trip, "passengers": passengers})

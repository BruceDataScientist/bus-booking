"""Passenger-facing trip search."""
from datetime import datetime

from django.db.models import Count, F, Q
from django.shortcuts import render
from django.utils import timezone

from apps.bookings.models import BookedSeat

from .forms import TripSearchForm
from .models import Bus, Trip


def search(request):
    """Find scheduled, upcoming trips and apply the optional search filters."""
    form = TripSearchForm(request.GET or None)
    trips = Trip.objects.none()

    if form.is_valid():
        values = form.cleaned_data
        now = timezone.now()
        trips = (
            Trip.objects.select_related("bus", "route")
            .filter(
                status=Trip.Status.SCHEDULED,
                bus__is_active=True,
                route__is_active=True,
                route__origin__iexact=values["source"],
                route__destination__iexact=values["destination"],
                departure_at__date=values["departure_date"],
                departure_at__gte=now,
            )
            .annotate(
                seat_count=Count("bus__seats", distinct=True),
                occupied_seat_count=Count(
                    "booked_seats",
                    filter=(
                        Q(booked_seats__status=BookedSeat.Status.BOOKED)
                        | Q(booked_seats__status=BookedSeat.Status.HELD, booked_seats__hold_expires_at__gt=now)
                    ),
                    distinct=True,
                ),
            )
            .annotate(available_seat_count=F("seat_count") - F("occupied_seat_count"))
            .filter(available_seat_count__gt=0)
        )

        if values["comfort"]:
            trips = trips.filter(bus__comfort=values["comfort"])
        if values["layout"] == Bus.Layout.SEATER:
            trips = trips.filter(bus__layout__in=[Bus.Layout.SEATER, Bus.Layout.MIXED])
        elif values["layout"] == Bus.Layout.SLEEPER:
            trips = trips.filter(bus__layout__in=[Bus.Layout.SLEEPER, Bus.Layout.MIXED])
        if values["min_fare"] is not None:
            trips = trips.filter(fare__gte=values["min_fare"])
        if values["max_fare"] is not None:
            trips = trips.filter(fare__lte=values["max_fare"])

        departure_date = values["departure_date"]
        earliest = values["departure_after"]
        latest = values["departure_before"]
        if earliest:
            earliest_at = timezone.make_aware(datetime.combine(departure_date, earliest))
            trips = trips.filter(departure_at__gte=max(earliest_at, now))
        if latest:
            latest_at = timezone.make_aware(datetime.combine(departure_date, latest))
            trips = trips.filter(departure_at__lte=latest_at)

    return render(request, "buses/search.html", {"form": form, "trips": trips})

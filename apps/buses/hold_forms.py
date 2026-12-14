"""Passenger and seat inputs for the seat-selection page."""
from django import forms

from apps.bookings.models import BookedSeat
from apps.bookings.services import ACTIVE_SEAT_STATUSES

from .models import Seat


class SeatHoldForm(forms.Form):
    """Validate a selected seat list and one passenger record for each seat."""

    seats = forms.ModelMultipleChoiceField(queryset=Seat.objects.none(), required=True)

    def __init__(self, *args, trip, **kwargs):
        super().__init__(*args, **kwargs)
        self.trip = trip
        occupied_seats = BookedSeat.objects.filter(
            trip=trip,
            status__in=ACTIVE_SEAT_STATUSES,
        ).values_list("seat_id", flat=True)
        self.fields["seats"].queryset = Seat.objects.filter(bus=trip.bus).exclude(pk__in=occupied_seats)
        self.fields["seats"].error_messages["invalid_choice"] = "One of those seats is no longer available. Reload and choose again."

        # Inputs are named by seat ID, so the server can pair every passenger with their seat.
        for seat in trip.bus.seats.all():
            prefix = f"passenger_{seat.pk}"
            self.fields[f"{prefix}_name"] = forms.CharField(
                max_length=120, required=False,
                widget=forms.TextInput(attrs={"class": "form-control mb-2"}),
                label="Passenger name",
            )
            self.fields[f"{prefix}_age"] = forms.IntegerField(
                min_value=0, max_value=120, required=False,
                widget=forms.NumberInput(attrs={"class": "form-control", "min": "0", "max": "120"}),
                label="Age",
            )
            self.fields[f"{prefix}_gender"] = forms.ChoiceField(
                choices=BookedSeat.Gender.choices, required=False,
                widget=forms.Select(attrs={"class": "form-select"}),
                label="Gender",
            )

    def clean(self):
        cleaned_data = super().clean()
        selected_seats = cleaned_data.get("seats")
        if not selected_seats:
            return cleaned_data
        if len(selected_seats) > 6:
            self.add_error("seats", "Choose no more than 6 seats per booking.")
            return cleaned_data

        passengers = []
        for seat in selected_seats:
            prefix = f"passenger_{seat.pk}"
            name_field = f"{prefix}_name"
            age_field = f"{prefix}_age"
            gender_field = f"{prefix}_gender"
            name = (cleaned_data.get(name_field) or "").strip()
            age = cleaned_data.get(age_field)
            gender = cleaned_data.get(gender_field)

            if not name:
                self.add_error(name_field, "Enter the passenger's name.")
            if age is None:
                self.add_error(age_field, "Enter the passenger's age.")
            if not gender:
                self.add_error(gender_field, "Choose the passenger's gender.")

            passengers.append({
                "seat_id": seat.pk,
                "passenger_name": name,
                "passenger_age": age,
                "passenger_gender": gender,
            })

        cleaned_data["passengers"] = passengers
        return cleaned_data

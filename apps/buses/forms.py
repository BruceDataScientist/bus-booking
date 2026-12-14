"""Server-side validation for the trip search form."""
from django import forms
from django.utils import timezone

from .models import Bus


class TripSearchForm(forms.Form):
    source = forms.CharField(max_length=100, strip=True, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "From"}))
    destination = forms.CharField(max_length=100, strip=True, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "To"}))
    departure_date = forms.DateField(
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        help_text="Choose today or a future date.",
    )
    comfort = forms.ChoiceField(
        required=False,
        choices=[("", "Any bus type"), *Bus.Comfort.choices],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    layout = forms.ChoiceField(
        required=False,
        choices=[("", "Any layout"), (Bus.Layout.SEATER, "Seater"), (Bus.Layout.SLEEPER, "Sleeper")],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    min_fare = forms.DecimalField(
        required=False, min_value=0, max_digits=9, decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01", "placeholder": "Min fare"}),
    )
    max_fare = forms.DecimalField(
        required=False, min_value=0, max_digits=9, decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01", "placeholder": "Max fare"}),
    )
    departure_after = forms.TimeField(
        required=False,
        widget=forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
        label="Departs after",
    )
    departure_before = forms.TimeField(
        required=False,
        widget=forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
        label="Departs before",
    )

    def clean_departure_date(self):
        departure_date = self.cleaned_data["departure_date"]
        if departure_date < timezone.localdate():
            raise forms.ValidationError("Choose today or a future date.")
        return departure_date

    def clean(self):
        cleaned_data = super().clean()
        source = cleaned_data.get("source", "").strip()
        destination = cleaned_data.get("destination", "").strip()
        if source and destination and source.casefold() == destination.casefold():
            self.add_error("destination", "Destination must differ from source.")

        min_fare = cleaned_data.get("min_fare")
        max_fare = cleaned_data.get("max_fare")
        if min_fare is not None and max_fare is not None and min_fare > max_fare:
            self.add_error("max_fare", "Maximum fare must be at least the minimum fare.")

        after = cleaned_data.get("departure_after")
        before = cleaned_data.get("departure_before")
        if after and before and after > before:
            self.add_error("departure_before", "Latest departure must be after earliest departure.")
        return cleaned_data

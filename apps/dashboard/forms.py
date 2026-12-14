"""Dashboard date filter."""
from django import forms
from django.utils import timezone


class ReportDateForm(forms.Form):
    date = forms.DateField(
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )

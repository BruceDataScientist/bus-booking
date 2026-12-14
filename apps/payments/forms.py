"""Input for the demonstration payment page."""
from django import forms


class DummyPaymentForm(forms.Form):
    RESULT_CHOICES = [
        ("success", "Simulate successful payment"),
        ("failure", "Simulate failed payment"),
    ]

    result = forms.ChoiceField(
        choices=RESULT_CHOICES,
        widget=forms.RadioSelect(attrs={"class": "form-check-input"}),
        initial="success",
    )

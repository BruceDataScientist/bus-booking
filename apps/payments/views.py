"""Checkout and result pages for the simulated payment flow."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from apps.bookings.models import Booking
from apps.bookings.services import expire_due_holds

from .forms import DummyPaymentForm
from .services import PaymentError, process_dummy_payment


@login_required
def checkout(request, booking_reference):
    """Show a demo payment choice for the signed-in user's own held booking."""
    booking = get_object_or_404(
        Booking.objects.select_related("trip", "trip__route", "trip__bus"),
        reference=booking_reference,
        user=request.user,
    )
    expire_due_holds(trip=booking.trip)
    booking.refresh_from_db()
    if booking.status != Booking.Status.HELD:
        return redirect("payments:result", booking_reference=booking.reference)

    form = DummyPaymentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            process_dummy_payment(
                user=request.user,
                booking_reference=booking.reference,
                result=form.cleaned_data["result"],
            )
        except PaymentError as error:
            messages.error(request, str(error))
            booking.refresh_from_db()
            if booking.status != Booking.Status.HELD:
                return redirect("payments:result", booking_reference=booking.reference)
        else:
            return redirect("payments:result", booking_reference=booking.reference)

    return render(request, "payments/checkout.html", {"booking": booking, "form": form})


@login_required
def result(request, booking_reference):
    """Show confirmation or payment status to the booking owner only."""
    booking = get_object_or_404(
        Booking.objects.select_related("trip", "trip__route", "trip__bus").prefetch_related("seats__seat", "payments"),
        reference=booking_reference,
        user=request.user,
    )
    payment = booking.payments.first()
    return render(request, "payments/result.html", {"booking": booking, "payment": payment})

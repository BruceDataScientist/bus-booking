"""Booking history, details, cancellation, and ticket download pages."""
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from .cancellation import CancellationError, cancel_booking
from .models import Booking


@login_required
def history(request):
    """List only the signed-in passenger's bookings."""
    bookings = Booking.objects.filter(user=request.user).select_related("trip", "trip__route", "trip__bus")
    return render(request, "bookings/history.html", {"bookings": bookings})


@login_required
def detail(request, booking_reference):
    """Show a booking only to its owner."""
    booking = get_object_or_404(
        Booking.objects.select_related("trip", "trip__route", "trip__bus").prefetch_related("seats__seat", "payments"),
        reference=booking_reference,
        user=request.user,
    )
    payment = booking.payments.first()
    can_cancel = booking.status == Booking.Status.CONFIRMED and booking.trip.departure_at > timezone.now()
    return render(request, "bookings/detail.html", {
        "booking": booking,
        "payment": payment,
        "can_cancel": can_cancel,
    })


@login_required
@require_POST
def cancel(request, booking_reference):
    """Process cancellation only from a CSRF-protected POST form."""
    try:
        booking = cancel_booking(user=request.user, booking_reference=booking_reference)
    except CancellationError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"Booking cancelled. Refund amount: ₹{booking.refund_amount}.")
    return redirect("bookings:detail", booking_reference=booking_reference)


def _pdf_safe(value):
    """Keep arbitrary user-entered names printable with ReportLab's built-in font."""
    return str(value).encode("cp1252", errors="replace").decode("cp1252")


@login_required
def ticket_pdf(request, booking_reference):
    """Download a simple PDF ticket for a confirmed booking owned by the user."""
    booking = get_object_or_404(
        Booking.objects.select_related("trip", "trip__route", "trip__bus").prefetch_related("seats__seat"),
        reference=booking_reference,
        user=request.user,
    )
    if booking.status != Booking.Status.CONFIRMED:
        raise Http404("A ticket is available only for confirmed bookings.")

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="ticket-{booking.reference}.pdf"'
    pdf = canvas.Canvas(response, pagesize=letter)
    page_width, page_height = letter
    y = page_height - 55

    pdf.setTitle(_pdf_safe(f"Bus ticket {booking.reference}"))
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, y, "Bus Ticket")
    y -= 32
    pdf.setFont("Helvetica", 11)
    lines = [
        f"Booking reference: {booking.reference}",
        f"Passenger account: {booking.user.get_full_name() or booking.user.username}",
        f"Route: {booking.trip.route.origin} to {booking.trip.route.destination}",
        f"Operator: {booking.trip.bus.operator_name} - {booking.trip.bus.name}",
        f"Departure: {timezone.localtime(booking.trip.departure_at):%d %b %Y, %I:%M %p}",
        f"Arrival: {timezone.localtime(booking.trip.arrival_at):%d %b %Y, %I:%M %p}",
        f"Total paid: INR {booking.total_fare}",
        "Passengers and seats:",
    ]
    for line in lines:
        pdf.drawString(50, y, _pdf_safe(line))
        y -= 20

    for passenger in booking.seats.all():
        pdf.drawString(65, y, _pdf_safe(f"{passenger.passenger_name}, age {passenger.passenger_age}, seat {passenger.seat.seat_number}"))
        y -= 18

    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(50, 35, _pdf_safe("Please arrive at the boarding point before departure."))
    pdf.showPage()
    pdf.save()
    return response

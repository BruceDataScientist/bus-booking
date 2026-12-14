from django.urls import path

from . import views

app_name = "bookings"

urlpatterns = [
    path("", views.history, name="history"),
    path("<uuid:booking_reference>/", views.detail, name="detail"),
    path("<uuid:booking_reference>/cancel/", views.cancel, name="cancel"),
    path("<uuid:booking_reference>/ticket.pdf", views.ticket_pdf, name="ticket_pdf"),
]

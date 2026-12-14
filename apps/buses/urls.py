from django.urls import path

from .seat_views import select_seats
from . import views

app_name = "buses"

urlpatterns = [
    path("", views.search, name="search"),
    path("trips/<int:trip_id>/seats/", select_seats, name="seat_selection"),
]

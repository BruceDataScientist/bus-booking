from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.index, name="index"),
    path("trips/<int:trip_id>/passengers/", views.trip_passengers, name="trip_passengers"),
]

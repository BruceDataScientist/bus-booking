from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("<uuid:booking_reference>/", views.checkout, name="checkout"),
    path("<uuid:booking_reference>/result/", views.result, name="result"),
]

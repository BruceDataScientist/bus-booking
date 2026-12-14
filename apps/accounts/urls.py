from django.urls import path

from .views import PassengerLogoutView, PassengerLoginView, profile, register

app_name = "accounts"

urlpatterns = [
    path("register/", register, name="register"),
    path("login/", PassengerLoginView.as_view(), name="login"),
    path("logout/", PassengerLogoutView.as_view(), name="logout"),
    path("profile/", profile, name="profile"),
]

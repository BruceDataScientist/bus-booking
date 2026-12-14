"""Top-level URL routing; app routes are added as each stage is built."""
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from .health import health

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="buses:search", permanent=False), name="home"),
    path("health/", health, name="health"),
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("buses/", include("apps.buses.urls")),
    path("payments/", include("apps.payments.urls")),
    path("bookings/", include("apps.bookings.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
]

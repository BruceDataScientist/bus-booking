from django.contrib import admin

from .models import Bus, Route, Seat, Trip


class SeatInline(admin.TabularInline):
    model = Seat
    extra = 0


@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ("operator_name", "name", "registration_number", "comfort", "layout", "is_active")
    list_filter = ("comfort", "layout", "is_active")
    search_fields = ("operator_name", "name", "registration_number")
    inlines = (SeatInline,)


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ("origin", "destination", "distance_km", "is_active")
    list_filter = ("is_active",)
    search_fields = ("origin", "destination")


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = ("route", "bus", "departure_at", "arrival_at", "fare", "status")
    list_filter = ("status", "departure_at")
    search_fields = ("route__origin", "route__destination", "bus__registration_number")
    date_hierarchy = "departure_at"

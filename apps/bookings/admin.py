from django.contrib import admin

from .models import BookedSeat, Booking


class BookedSeatInline(admin.TabularInline):
    model = BookedSeat
    extra = 0
    readonly_fields = ("created_at",)

    def has_add_permission(self, request, obj=None):
        # Seat holds are created through the booking flow so its rules are applied.
        return False


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("reference", "user", "trip", "status", "total_fare", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("reference", "user__username", "user__email")
    readonly_fields = ("reference", "created_at", "updated_at")
    inlines = (BookedSeatInline,)


@admin.register(BookedSeat)
class BookedSeatAdmin(admin.ModelAdmin):
    list_display = ("trip", "seat", "passenger_name", "status", "fare", "hold_expires_at")
    list_filter = ("status", "trip__departure_at")
    search_fields = ("passenger_name", "seat__seat_number", "booking__reference")

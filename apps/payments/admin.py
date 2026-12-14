from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("transaction_id", "booking", "provider", "status", "amount", "created_at")
    list_filter = ("provider", "status", "created_at")
    search_fields = ("transaction_id", "booking__reference")
    readonly_fields = ("transaction_id", "created_at", "updated_at")

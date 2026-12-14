"""Bus, seat, route, and scheduled trip database tables."""
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class Bus(models.Model):
    """A physical coach operated by a bus company."""

    class Comfort(models.TextChoices):
        AC = "ac", "Air conditioned"
        NON_AC = "non_ac", "Non air conditioned"

    class Layout(models.TextChoices):
        SEATER = "seater", "Seater"
        SLEEPER = "sleeper", "Sleeper"
        MIXED = "mixed", "Seater and sleeper"

    operator_name = models.CharField(max_length=120)
    name = models.CharField(max_length=120, help_text="For example, Volvo Multi-Axle")
    registration_number = models.CharField(max_length=20, unique=True)
    comfort = models.CharField(max_length=10, choices=Comfort.choices, default=Comfort.AC)
    layout = models.CharField(max_length=10, choices=Layout.choices, default=Layout.SEATER)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["operator_name", "name"]

    def __str__(self):
        return f"{self.operator_name} - {self.name} ({self.registration_number})"


class Seat(models.Model):
    """A numbered seat or berth on a physical bus."""

    class Kind(models.TextChoices):
        SEAT = "seat", "Seat"
        BERTH = "berth", "Sleeper berth"

    class Position(models.TextChoices):
        LOWER = "lower", "Lower"
        MIDDLE = "middle", "Middle"
        UPPER = "upper", "Upper"

    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="seats")
    seat_number = models.CharField(max_length=8, help_text="For example, A1 or L2")
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.SEAT)
    position = models.CharField(max_length=8, choices=Position.choices, blank=True)

    class Meta:
        ordering = ["bus", "seat_number"]
        constraints = [
            models.UniqueConstraint(fields=["bus", "seat_number"], name="unique_seat_number_per_bus"),
        ]

    def __str__(self):
        return f"{self.bus.registration_number} - {self.seat_number}"


class Route(models.Model):
    """A route between two cities or stations."""

    origin = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    distance_km = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["origin", "destination"]
        constraints = [
            models.CheckConstraint(condition=~Q(origin=F("destination")), name="route_endpoints_must_differ"),
        ]

    def clean(self):
        super().clean()
        if self.origin.strip().casefold() == self.destination.strip().casefold():
            raise ValidationError({"destination": "Destination must differ from origin."})

    def __str__(self):
        return f"{self.origin} to {self.destination}"


class Trip(models.Model):
    """One departure of a bus on a route."""

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        CANCELLED = "cancelled", "Cancelled"
        COMPLETED = "completed", "Completed"

    bus = models.ForeignKey(Bus, on_delete=models.PROTECT, related_name="trips")
    route = models.ForeignKey(Route, on_delete=models.PROTECT, related_name="trips")
    departure_at = models.DateTimeField()
    arrival_at = models.DateTimeField()
    fare = models.DecimalField(max_digits=9, decimal_places=2)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SCHEDULED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["departure_at"]
        indexes = [models.Index(fields=["status", "departure_at"], name="trip_status_departure_idx")]
        constraints = [
            models.CheckConstraint(condition=Q(arrival_at__gt=F("departure_at")), name="trip_arrives_after_departure"),
            models.CheckConstraint(condition=Q(fare__gte=0), name="trip_fare_cannot_be_negative"),
        ]

    def clean(self):
        super().clean()
        if self.departure_at and self.arrival_at and self.arrival_at <= self.departure_at:
            raise ValidationError({"arrival_at": "Arrival must be after departure."})

    def __str__(self):
        return f"{self.route} on {self.departure_at:%Y-%m-%d %H:%M}"

"""Database tables. Each class is a table and each field is a column."""
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Boat(models.Model):
    class Kind(models.TextChoices):
        MOTOR = "motor", "Motorboat"
        SAIL = "sail", "Sailboat"
        OTHER = "other", "Other"

    # Every boat belongs to one user. Deleting the user deletes their boats.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="boats"
    )
    name = models.CharField(max_length=100)
    kind = models.CharField("type", max_length=10, choices=Kind.choices, default=Kind.MOTOR)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Engine(models.Model):
    class Mounting(models.TextChoices):
        INBOARD = "inboard", "Inboard"
        STERNDRIVE = "sterndrive", "Sterndrive"
        OUTBOARD = "outboard", "Outboard"

    class Fuel(models.TextChoices):
        PETROL = "petrol", "Petrol"
        DIESEL = "diesel", "Diesel"

    class Stroke(models.IntegerChoices):
        TWO = 2, "2-stroke"
        FOUR = 4, "4-stroke"

    # A boat can have several engines
    boat = models.ForeignKey(Boat, on_delete=models.CASCADE, related_name="engines")
    name = models.CharField(max_length=100, help_text="For example: Main, Port or Starboard")
    mounting = models.CharField(max_length=10, choices=Mounting.choices)
    fuel = models.CharField(max_length=10, choices=Fuel.choices)
    stroke = models.IntegerField(choices=Stroke.choices, default=Stroke.FOUR)
    hours = models.DecimalField(
        "engine hours",
        max_digits=8,
        decimal_places=1,
        default=0,
        validators=[MinValueValidator(0)],
        help_text="The reading on the hour meter now, or your best estimate",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.boat})"


class Trip(models.Model):
    boat = models.ForeignKey(Boat, on_delete=models.CASCADE, related_name="trips")
    date = models.DateField(default=timezone.localdate)
    duration = models.DecimalField(
        "duration (hours)", max_digits=6, decimal_places=1, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.1"))],
    )
    distance = models.DecimalField(
        "distance (nautical miles)", max_digits=7, decimal_places=1,
        null=True, blank=True, validators=[MinValueValidator(0)],
    )
    fuel = models.DecimalField(
        "fuel used (litres)", max_digits=7, decimal_places=1,
        null=True, blank=True, validators=[MinValueValidator(0)],
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]  # newest first

    def __str__(self):
        return f"{self.boat} {self.date}"


class TripEngine(models.Model):
    """How long one engine ran on one trip."""

    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="engine_hours")
    engine = models.ForeignKey(Engine, on_delete=models.CASCADE)
    hours = models.DecimalField(max_digits=8, decimal_places=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["trip", "engine"], name="one_row_per_trip_engine")
        ]

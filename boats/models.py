"""Database tables. Each class is a table and each field is a column."""
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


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

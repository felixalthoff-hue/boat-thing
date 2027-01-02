"""Database tables. Each class is a table and each field is a column."""
from calendar import monthrange
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from .engine_catalogue import MODEL_SCHEDULES
from .manufacturer_schedules import SCHEDULES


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
    make = models.CharField(max_length=40, blank=True)
    model = models.CharField(max_length=60, blank=True)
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

    # Key into SCHEDULES, or empty for none
    schedule = models.CharField("maker's service schedule (optional)", max_length=60, blank=True)

    class Meta:
        ordering = ["name"]

    def schedule_key(self):
        """The maker's schedule to use: the one saved, else the one for the model.

        Engines saved before their model had a schedule pick it up this way.
        """
        if self.schedule:
            return self.schedule
        key = MODEL_SCHEDULES.get((self.make, self.model), "")
        schedule = SCHEDULES.get(key)
        if schedule and all(getattr(self, f) == schedule[f] for f in ("mounting", "fuel", "stroke")):
            return key
        return ""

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


def add_months(start, months):
    """The same day some months later: 31 Jan + 1 month gives 28 or 29 Feb."""
    year, month = divmod(start.year * 12 + start.month - 1 + months, 12)
    month += 1
    return date(year, month, min(start.day, monthrange(year, month)[1]))


# How early a task is flagged as "due soon"
SOON_HOURS = 10
SOON_DAYS = 30


class MaintenanceTask(models.Model):
    """Something that needs doing regularly, to the boat or to one engine."""

    boat = models.ForeignKey(Boat, on_delete=models.CASCADE, related_name="tasks")
    engine = models.ForeignKey(
        Engine, on_delete=models.CASCADE, null=True, blank=True, related_name="tasks"
    )
    name = models.CharField(max_length=100)
    interval_hours = models.PositiveIntegerField(
        "every this many engine hours (optional)",
        null=True, blank=True, validators=[MinValueValidator(1)],
    )
    interval_months = models.PositiveIntegerField(
        "every this many months (optional)",
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(600)],
    )

    # True while the intervals are our general values, not ones the owner entered
    typical_interval = models.BooleanField(default=False, editable=False)

    # Key into SCHEDULES while the intervals are the maker's, otherwise empty
    source = models.CharField(max_length=60, blank=True, editable=False)

    class Meta:
        ordering = ["name", "id"]

    def __str__(self):
        return self.name

    def source_schedule(self):
        """The maker's schedule these intervals came from, if any."""
        return SCHEDULES.get(self.source)

    def status(self):
        """Work out whether the task is due. Returns (urgency, label, details).

        A lower urgency number is more urgent. With both intervals set,
        whichever runs out first counts.
        """
        if not self.interval_hours and not self.interval_months:
            return (3, "No interval set", "")
        last = self.records.first()  # newest, see ServiceRecord.Meta.ordering
        if last is None:
            return (2, "No record yet", "Record when it was last done")

        overdue = soon = False
        details = []
        if self.interval_hours and self.engine and last.engine_hours is not None:
            left = last.engine_hours + self.interval_hours - self.engine.hours
            overdue = left <= 0
            soon = left <= SOON_HOURS
            details.append(f"{-left} h past" if overdue else f"{left} h left")
        if self.interval_months:
            due = add_months(last.date, self.interval_months)
            days = (due - timezone.localdate()).days
            overdue = overdue or days <= 0
            soon = soon or days <= SOON_DAYS
            details.append(f"due {due.day} {due:%b %Y}")

        if not details:  # an hours interval, but the last record has no hours
            return (2, "Hours unknown", "Record the engine hours when it was last done")
        if overdue:
            return (0, "Overdue", ", ".join(details))
        if soon:
            return (1, "Due soon", ", ".join(details))
        return (4, "OK", ", ".join(details))


class ServiceRecord(models.Model):
    """One occasion when a task was done."""

    task = models.ForeignKey(MaintenanceTask, on_delete=models.CASCADE, related_name="records")
    date = models.DateField("date done", default=timezone.localdate)
    engine_hours = models.DecimalField(
        "engine hours at the time", max_digits=8, decimal_places=1,
        null=True, blank=True, validators=[MinValueValidator(0)],
    )
    cost = models.DecimalField(
        "cost (optional)", max_digits=10, decimal_places=2,
        null=True, blank=True, validators=[MinValueValidator(0)],
    )
    notes = models.TextField("notes (optional)", blank=True)

    class Meta:
        ordering = ["-date", "-id"]

"""Forms are generated from the models, including their validation."""
from decimal import Decimal

from django import forms
from django.utils import timezone

from .manufacturer_schedules import SCHEDULES, choices
from .models import Boat, Engine, MaintenanceTask, ServiceRecord, Trip


class BoatForm(forms.ModelForm):
    class Meta:
        model = Boat
        fields = ["name", "kind"]  # owner is set by the view, never by the user


class EngineForm(forms.ModelForm):
    class Meta:
        model = Engine
        fields = ["name", "mounting", "fuel", "stroke", "hours", "schedule"]

    schedule = forms.ChoiceField(
        label="Maker's service schedule (optional)", required=False, choices=choices
    )

    def clean(self):
        data = super().clean()
        schedule = SCHEDULES.get(data.get("schedule"))
        if schedule and any(data.get(k) != schedule[k] for k in ("mounting", "fuel", "stroke")):
            self.add_error(
                "schedule",
                f"This schedule is for {schedule['stroke']}-stroke {schedule['fuel']} "
                f"{schedule['mounting']} engines.",
            )
        return data


class TripForm(forms.ModelForm):
    class Meta:
        model = Trip
        fields = ["date", "duration", "distance", "fuel", "notes"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "duration": "Trip time in hours (optional)",
            "distance": "Distance in nautical miles (optional)",
            "fuel": "Fuel used in litres (optional)",
            "notes": "Notes (optional)",
        }


class EngineHoursForm(forms.Form):
    """The hours fields for one engine. The trip page has one of these per engine."""

    hours = forms.DecimalField(
        label="Hours run (optional)",
        required=False, min_value=0, max_digits=8, decimal_places=1,
    )
    is_total = forms.BooleanField(
        label="Enter total engine hours (meter reading) instead", required=False
    )

    def __init__(self, *args, engine, allow_total, **kwargs):
        super().__init__(*args, prefix=f"engine{engine.id}", **kwargs)
        self.engine = engine
        if not allow_total:  # when editing an old trip, only hours run makes sense
            del self.fields["is_total"]
            return
        # The script in trip_form.js uses these when the box is ticked
        self.fields["is_total"].widget.attrs.update(
            {"data-total": str(engine.hours), "data-hours": self["hours"].auto_id}
        )
        if self["is_total"].value():  # page shown again after an error
            self.fields["hours"].label = "Total engine hours (optional)"

    def clean(self):
        data = super().clean()
        hours = data.get("hours")
        if data.get("is_total") and hours is not None and hours < self.engine.hours:
            raise forms.ValidationError(
                f"The total is lower than the current total of {self.engine.hours} h. "
                "For an older trip, untick the box and enter hours run."
            )
        return data

    def hours_for_trip(self):
        hours = self.cleaned_data.get("hours")
        if hours is None:
            return Decimal(0)
        if self.cleaned_data.get("is_total"):
            return hours - self.engine.hours
        return hours


class TaskForm(forms.ModelForm):
    class Meta:
        model = MaintenanceTask
        fields = ["name", "engine", "interval_hours", "interval_months"]
        labels = {"engine": "Engine (leave empty for the boat itself)"}
        help_texts = {"interval_hours": "Check your engine's manual for the interval."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:  # history belongs to one engine, so it can't be moved
            del self.fields["engine"]
        else:  # only offer this boat's engines
            self.fields["engine"].queryset = self.instance.boat.engines.all()
            self.fields["engine"].label_from_instance = lambda engine: engine.name

    def clean(self):
        data = super().clean()
        engine = data.get("engine", self.instance.engine)
        if data.get("interval_hours") and engine is None:
            self.add_error("interval_hours", "Choose an engine to use an interval in hours.")
        return data


class ServiceRecordForm(forms.ModelForm):
    class Meta:
        model = ServiceRecord
        fields = ["date", "engine_hours", "cost", "notes"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, task, **kwargs):
        super().__init__(*args, instance=ServiceRecord(task=task), **kwargs)
        if task.engine is None:
            del self.fields["engine_hours"]
        else:
            self.initial["engine_hours"] = task.engine.hours
            self.fields["engine_hours"].required = bool(task.interval_hours)

    def clean_date(self):
        value = self.cleaned_data["date"]
        if value > timezone.localdate():
            raise forms.ValidationError("The date can't be in the future.")
        return value

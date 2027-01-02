"""Forms are generated from the models, including their validation."""
from decimal import Decimal

from django import forms
from django.utils import timezone

from .engine_catalogue import CATALOGUE, MODEL_SCHEDULES
from .manufacturer_schedules import SCHEDULES, choices
from .models import Boat, Engine, MaintenanceTask, ServiceRecord, Trip


class BoatForm(forms.ModelForm):
    class Meta:
        model = Boat
        fields = ["name", "kind"]  # owner is set by the view, never by the user


OTHER = "other"


class EngineForm(forms.ModelForm):
    """Make and model come from dropdowns, with "Other" for typing them in.

    A model from the catalogue decides the mounting, fuel, stroke and schedule.
    """

    make_choice = forms.ChoiceField(
        label="Make", required=False,
        choices=[("", "Choose a make"), *[(m, m) for m in CATALOGUE], (OTHER, "Other (type it in)")],
    )
    model_choice = forms.ChoiceField(
        label="Model", required=False,
        choices=[
            ("", "Choose a model"),
            # Grouped by make; engine_form.js shows only the chosen make's group
            *[(make, [(f"{make}|{m}", m) for m in models]) for make, models in CATALOGUE.items()],
            (OTHER, "Other (type it in)"),
        ],
    )
    make_other = forms.CharField(label="Make, typed in", required=False, max_length=40)
    model_other = forms.CharField(label="Model, typed in", required=False, max_length=60)
    schedule = forms.ChoiceField(
        label="Maker's service schedule (optional)", required=False, choices=choices
    )

    field_order = [
        "name", "make_choice", "make_other", "model_choice", "model_other",
        "mounting", "fuel", "stroke", "hours", "schedule",
    ]

    class Meta:
        model = Engine
        fields = ["name", "mounting", "fuel", "stroke", "hours"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        engine = self.instance
        # The browser asks for a make, since it decides which other fields show
        self.fields["make_choice"].widget.attrs["required"] = True
        if engine.model in CATALOGUE.get(engine.make, []):
            self.initial["make_choice"] = engine.make
            self.initial["model_choice"] = f"{engine.make}|{engine.model}"
        elif engine.make or engine.model:
            known = engine.make in CATALOGUE
            self.initial["make_choice"] = engine.make if known else OTHER
            self.initial["make_other"] = "" if known else engine.make
            self.initial["model_choice"] = OTHER
            self.initial["model_other"] = engine.model
        self.initial["schedule"] = engine.schedule
        # A catalogue model fills these in, so they needn't be chosen
        if "|" in self.data.get(self.add_prefix("model_choice"), ""):
            for name in ("mounting", "fuel", "stroke"):
                self.fields[name].required = False

    def clean(self):
        data = super().clean()
        make = data.get("make_choice", "")
        choice = data.get("model_choice", "")
        if "|" in choice:
            chosen_make, model = choice.split("|", 1)
            if make != chosen_make:
                self.add_error("model_choice", "Choose a model from the make above.")
                return data
            data.update(mounting="outboard", fuel="petrol", stroke=4)
            self.instance.make, self.instance.model = make, model
            self.instance.schedule = MODEL_SCHEDULES.get((make, model), "")
            return data

        if make == OTHER:
            make = data.get("make_other", "")
            if not make:
                self.add_error("make_other", "Type the make.")
        model = data.get("model_other", "") if choice == OTHER or data.get("make_choice") == OTHER else ""
        if choice == OTHER and not model:
            self.add_error("model_other", "Type the model.")
        self.instance.make, self.instance.model = make, model

        schedule = SCHEDULES.get(data.get("schedule"))
        if schedule and any(data.get(k) != schedule[k] for k in ("mounting", "fuel", "stroke")):
            self.add_error(
                "schedule",
                f"This schedule is for {schedule['stroke']}-stroke {schedule['fuel']} "
                f"{schedule['mounting']} engines.",
            )
        self.instance.schedule = data.get("schedule", "")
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

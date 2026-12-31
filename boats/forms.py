"""Forms are generated from the models, including their validation."""
from decimal import Decimal

from django import forms

from .models import Boat, Engine, Trip


class BoatForm(forms.ModelForm):
    class Meta:
        model = Boat
        fields = ["name", "kind"]  # owner is set by the view, never by the user


class EngineForm(forms.ModelForm):
    class Meta:
        model = Engine
        fields = ["name", "mounting", "fuel", "stroke", "hours"]


class TripForm(forms.ModelForm):
    class Meta:
        model = Trip
        fields = ["date", "duration", "distance", "fuel", "notes"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }


class EngineHoursForm(forms.Form):
    """The hours fields for one engine. The trip page has one of these per engine."""

    hours_run = forms.DecimalField(
        label="Hours run", required=False, min_value=0, max_digits=6, decimal_places=1
    )
    meter = forms.DecimalField(
        label="or meter reading after the trip",
        required=False, min_value=0, max_digits=8, decimal_places=1,
    )

    def __init__(self, *args, engine, allow_meter, **kwargs):
        super().__init__(*args, prefix=f"engine{engine.id}", **kwargs)
        self.engine = engine
        if not allow_meter:  # when editing an old trip, only hours run makes sense
            del self.fields["meter"]

    def clean(self):
        data = super().clean()
        run, meter = data.get("hours_run"), data.get("meter")
        if run is not None and meter is not None:
            raise forms.ValidationError("Fill in hours run or meter reading, not both.")
        if meter is not None and meter < self.engine.hours:
            raise forms.ValidationError(
                f"The meter reading is lower than the current total of {self.engine.hours} h. "
                "For an older trip, use hours run instead."
            )
        return data

    def hours_for_trip(self):
        meter = self.cleaned_data.get("meter")
        if meter is not None:
            return meter - self.engine.hours
        return self.cleaned_data.get("hours_run") or Decimal(0)

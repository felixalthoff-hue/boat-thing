"""Forms are generated from the models, including their validation."""
from django import forms

from .models import Boat, Engine


class BoatForm(forms.ModelForm):
    class Meta:
        model = Boat
        fields = ["name", "kind"]  # owner is set by the view, never by the user


class EngineForm(forms.ModelForm):
    class Meta:
        model = Engine
        fields = ["name", "mounting", "fuel", "stroke", "hours"]

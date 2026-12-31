"""A view takes a web request and returns a page."""
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BoatForm, EngineForm
from .models import Boat, Engine


def signup(request):
    # POST means the form was submitted; otherwise show an empty form
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("home")
    return render(request, "registration/signup.html", {"form": form})


# These two helpers keep owners apart: asking for someone else's boat or
# engine gives "404 Not Found", just as if it didn't exist.
def get_boat(request, boat_id):
    return get_object_or_404(Boat, id=boat_id, owner=request.user)


def get_engine(request, engine_id):
    return get_object_or_404(Engine, id=engine_id, boat__owner=request.user)


@login_required  # visitors who aren't logged in are sent to the login page
def home(request):
    return render(request, "home.html", {"boats": request.user.boats.all()})


@login_required
def boat_detail(request, boat_id):
    return render(request, "boats/detail.html", {"boat": get_boat(request, boat_id)})


@login_required
def boat_add(request):
    form = BoatForm(request.POST or None)
    if form.is_valid():
        boat = form.save(commit=False)  # not saved yet: it needs an owner
        boat.owner = request.user
        boat.save()
        return redirect("boat_detail", boat_id=boat.id)
    return render(request, "boats/form.html", {"form": form, "title": "Add a boat"})


@login_required
def boat_edit(request, boat_id):
    boat = get_boat(request, boat_id)
    form = BoatForm(request.POST or None, instance=boat)
    if form.is_valid():
        form.save()
        return redirect("boat_detail", boat_id=boat.id)
    return render(request, "boats/form.html", {"form": form, "title": f"Edit {boat.name}"})


@login_required
def boat_delete(request, boat_id):
    boat = get_boat(request, boat_id)
    if request.method == "POST":  # only delete after the confirm button
        boat.delete()
        return redirect("home")
    return render(request, "boats/confirm_delete.html", {"name": boat.name})


@login_required
def engine_add(request, boat_id):
    boat = get_boat(request, boat_id)
    form = EngineForm(request.POST or None)
    if form.is_valid():
        engine = form.save(commit=False)
        engine.boat = boat
        engine.save()
        return redirect("boat_detail", boat_id=boat.id)
    return render(request, "boats/form.html", {"form": form, "title": f"Add an engine to {boat.name}"})


@login_required
def engine_edit(request, engine_id):
    engine = get_engine(request, engine_id)
    form = EngineForm(request.POST or None, instance=engine)
    if form.is_valid():
        form.save()
        return redirect("boat_detail", boat_id=engine.boat_id)
    return render(request, "boats/form.html", {"form": form, "title": f"Edit {engine.name}"})


@login_required
def engine_delete(request, engine_id):
    engine = get_engine(request, engine_id)
    if request.method == "POST":
        boat_id = engine.boat_id
        engine.delete()
        return redirect("boat_detail", boat_id=boat_id)
    return render(request, "boats/confirm_delete.html", {"name": engine.name})

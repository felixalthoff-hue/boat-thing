"""A view takes a web request and returns a page."""
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BoatForm, EngineForm, EngineHoursForm, TripForm
from .models import Boat, Engine, Trip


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
    boats = []
    for boat in request.user.boats.all():
        urgencies = [task.status()[0] for task in boat.tasks.all()]
        boats.append((boat, urgencies.count(0), urgencies.count(1)))
    return render(request, "home.html", {"boats": boats})


@login_required
def boat_detail(request, boat_id):
    boat = get_boat(request, boat_id)
    tasks = [(task, task.status()) for task in boat.tasks.all()]
    tasks.sort(key=lambda pair: pair[1][0])  # most urgent first
    trips = list(boat.trips.all())
    return render(request, "boats/detail.html", {
        "boat": boat, "tasks": tasks,
        # Only the latest few show at first, so the page doesn't grow for ever
        "recent_trips": trips[:5], "older_trips": trips[5:],
    })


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
    return render(request, "boats/form.html", {"form": form, "title": f"Add an engine to {boat.name}", "script": "boats/engine_form.js"})


@login_required
def engine_edit(request, engine_id):
    engine = get_engine(request, engine_id)
    form = EngineForm(request.POST or None, instance=engine)
    if form.is_valid():
        form.save()
        return redirect("boat_detail", boat_id=engine.boat_id)
    return render(request, "boats/form.html", {"form": form, "title": f"Edit {engine.name}", "script": "boats/engine_form.js"})


@login_required
def engine_delete(request, engine_id):
    engine = get_engine(request, engine_id)
    if request.method == "POST":
        boat_id = engine.boat_id
        engine.delete()
        return redirect("boat_detail", boat_id=boat_id)
    return render(request, "boats/confirm_delete.html", {"name": f"{engine.name}, including its maintenance tasks and history"})


def get_trip(request, trip_id):
    return get_object_or_404(Trip, id=trip_id, boat__owner=request.user)


def change_engine_hours(engine, difference):
    engine.refresh_from_db()
    engine.hours = max(engine.hours + difference, 0)  # a total can't go below zero
    engine.save(update_fields=["hours"])


def remove_trip_hours(trip):
    """Take a trip's hours back off the engine totals."""
    for row in trip.engine_hours.all():
        change_engine_hours(row.engine, -row.hours)
    trip.engine_hours.all().delete()


def trip_page(request, boat, trip=None):
    """Shared by "log a trip" (trip is None) and "edit a trip"."""
    is_new = trip is None
    old_hours = {} if is_new else {r.engine_id: r.hours for r in trip.engine_hours.all()}
    data = request.POST or None
    form = TripForm(data, instance=trip or Trip(boat=boat))
    engine_forms = [
        EngineHoursForm(
            data, engine=engine, allow_total=is_new,
            initial={"hours": old_hours.get(engine.id)},
        )
        for engine in boat.engines.all()
    ]
    # Check every form, so that all errors show at once
    valid = [f.is_valid() for f in [form, *engine_forms]]
    if request.method == "POST" and all(valid):
        with transaction.atomic():  # save everything, or nothing if something fails
            new_hours = [(f.engine, f.hours_for_trip()) for f in engine_forms]
            if not is_new:
                remove_trip_hours(trip)
            saved = form.save()
            for engine, hours in new_hours:
                if hours:
                    saved.engine_hours.create(engine=engine, hours=hours)
                    change_engine_hours(engine, hours)
        return redirect("boat_detail", boat_id=boat.id)
    title = f"Log a trip with {boat.name}" if is_new else "Edit trip"
    return render(
        request, "boats/trip_form.html",
        {"form": form, "engine_forms": engine_forms, "title": title, "boat": boat},
    )


@login_required
def trip_add(request, boat_id):
    return trip_page(request, get_boat(request, boat_id))


@login_required
def trip_edit(request, trip_id):
    trip = get_trip(request, trip_id)
    return trip_page(request, trip.boat, trip)


@login_required
def trip_delete(request, trip_id):
    trip = get_trip(request, trip_id)
    if request.method == "POST":
        boat_id = trip.boat_id
        with transaction.atomic():
            remove_trip_hours(trip)
            trip.delete()
        return redirect("boat_detail", boat_id=boat_id)
    return render(request, "boats/confirm_delete.html", {"name": f"the trip on {trip.date}"})

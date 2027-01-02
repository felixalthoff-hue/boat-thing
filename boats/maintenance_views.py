"""Pages for maintenance tasks and their service history."""
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import ServiceRecordForm, TaskForm
from .manufacturer_schedules import SCHEDULES
from .models import MaintenanceTask, ServiceRecord
from .suggestions import BOAT_TASKS, engine_tasks
from .views import get_boat


def get_task(request, task_id):
    return get_object_or_404(MaintenanceTask, id=task_id, boat__owner=request.user)


@login_required
@require_POST  # it changes data, so only a button press can trigger it
def add_suggested(request, boat_id):
    boat = get_boat(request, boat_id)
    for name, hours, months in BOAT_TASKS:
        put_task(boat, None, name, hours, months)
    for engine in boat.engines.all():
        entries = {name: (hours, months, "") for name, hours, months in engine_tasks(engine)}
        # The maker's figures replace typical ones for the same job
        key = engine.schedule_key()
        for name, hours, months in SCHEDULES.get(key, {}).get("tasks", []):
            entries[name] = (hours, months, key)
        for name, (hours, months, source) in entries.items():
            put_task(boat, engine, name, hours, months, source)
    return redirect("boat_detail", boat_id=boat.id)


def put_task(boat, engine, name, hours, months, source=""):
    """Create the task, or update it without overwriting the owner's own intervals."""
    values = {
        "interval_hours": hours, "interval_months": months,
        "source": source, "typical_interval": not source,
    }
    task = boat.tasks.filter(engine=engine, name=name).first()
    if task is None:
        boat.tasks.create(engine=engine, name=name, **values)
        return
    unset = not task.interval_hours and not task.interval_months
    # A maker's figure may replace ours; a typical one never replaces a maker's
    if unset or (source and (task.typical_interval or task.source)):
        boat.tasks.filter(id=task.id).update(**values)


@login_required
def task_add(request, boat_id):
    boat = get_boat(request, boat_id)
    form = TaskForm(request.POST or None, instance=MaintenanceTask(boat=boat))
    if form.is_valid():
        task = form.save()
        return redirect("task_detail", task_id=task.id)
    return render(request, "boats/form.html", {
        "form": form, "title": f"Add a task for {boat.name}",
        "back": reverse("boat_detail", args=[boat.id]),
    })


@login_required
def task_detail(request, task_id):
    task = get_task(request, task_id)
    return render(request, "boats/task_detail.html", {"task": task, "status": task.status()})


@login_required
def task_edit(request, task_id):
    task = get_task(request, task_id)
    form = TaskForm(request.POST or None, instance=task)
    if form.is_valid():
        if {"interval_hours", "interval_months"} & set(form.changed_data):
            task.typical_interval = False  # the owner has set their own
            task.source = ""
        form.save()
        return redirect("task_detail", task_id=task.id)
    return render(request, "boats/form.html", {
        "form": form, "title": f"Edit {task.name}",
        "back": reverse("task_detail", args=[task.id]),
    })


@login_required
def task_delete(request, task_id):
    task = get_task(request, task_id)
    if request.method == "POST":
        boat_id = task.boat_id
        task.delete()
        return redirect("boat_detail", boat_id=boat_id)
    return render(request, "boats/confirm_delete.html", {
        "name": f"{task.name} and its history",
        "back": reverse("task_detail", args=[task.id]),
    })


@login_required
def record_add(request, task_id):
    task = get_task(request, task_id)
    form = ServiceRecordForm(request.POST or None, task=task)
    if form.is_valid():
        form.save()
        return redirect("boat_detail", boat_id=task.boat_id)
    return render(request, "boats/form.html", {
        "form": form, "title": f"Mark as done: {task.name}",
        "back": reverse("task_detail", args=[task.id]),
    })


@login_required
def record_delete(request, record_id):
    record = get_object_or_404(ServiceRecord, id=record_id, task__boat__owner=request.user)
    back = reverse("task_detail", args=[record.task_id])
    if request.method == "POST":
        record.delete()
        return redirect(back)
    return render(request, "boats/confirm_delete.html", {
        "name": f"the record from {record.date}", "back": back,
    })

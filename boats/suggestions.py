"""Starting task lists. They hold no intervals: those come from the engine's manual."""
from .models import Engine

BOAT_TASKS = ["Safety equipment check", "Battery check", "Winterising", "Spring launch"]


def engine_tasks(engine):
    """Task names that suit this engine's mounting, fuel and stroke."""
    tasks = []
    if engine.stroke == Engine.Stroke.FOUR:
        tasks.append("Engine oil and filter")
    tasks += ["Fuel filter", "Anodes"]
    if engine.fuel == Engine.Fuel.PETROL:
        tasks.append("Spark plugs")

    if engine.mounting == Engine.Mounting.OUTBOARD:
        tasks += ["Gearcase oil", "Water pump impeller"]
    else:
        tasks += ["Raw water impeller", "Coolant"]
        if engine.mounting == Engine.Mounting.STERNDRIVE:
            tasks += ["Drive oil", "Bellows"]
        else:
            tasks.append("Shaft seal")
    return tasks

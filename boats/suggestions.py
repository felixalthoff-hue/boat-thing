"""Standard service points, with TYPICAL intervals.

These are general values for recreational boats, taken from common manufacturer
and service-guide advice. Every engine differs: its manual always wins.
Each entry is (name, engine hours, months); None means no limit of that kind.
"""
from .models import Engine

BOAT_TASKS = [
    ("Safety equipment check", None, 12),
    ("Battery check", None, 12),
    ("Winterising", None, 12),
    ("Spring launch", None, 12),
]

OUTBOARD_FOUR_STROKE = [
    ("Engine oil and filter", 100, 12),
    ("Gearcase oil", 100, 12),
    ("Fuel filter", 100, 12),
    ("Spark plugs", 100, 12),
    ("Water pump impeller", 100, 12),
    ("Anodes", 100, 12),
    ("Grease points", 100, 12),
    ("Fuel hoses", None, 12),
]

# No engine oil change: the oil is burnt with the fuel
OUTBOARD_TWO_STROKE = [
    ("Oil mix or injection system", 100, 12),
    ("Gearcase oil", 100, 12),
    ("Fuel filter", 100, 12),
    ("Spark plugs", 100, 12),
    ("Carburettor (if fitted)", 100, 12),
    ("Water pump impeller", 100, 12),
    ("Anodes", 100, 12),
    ("Grease points", 100, 12),
    ("Fuel hoses", None, 12),
]


def inboard_tasks(engine):
    """Inboard and sterndrive engines."""
    petrol = engine.fuel == Engine.Fuel.PETROL
    tasks = []
    if engine.stroke == Engine.Stroke.FOUR:
        tasks.append(("Engine oil and filter", 100, 12))
    else:
        tasks.append(("Oil mix or injection system", 100, 12))
    tasks += [
        ("Fuel filter", 100 if petrol else 250, 12),
        ("Raw water impeller", 100, 12),
        ("Coolant", 400, 24),
        ("Anodes", 100, 12),
    ]
    if petrol:
        tasks.append(("Spark plugs", 100, 12))
    if engine.mounting == Engine.Mounting.STERNDRIVE:
        tasks += [("Drive oil", 100, 12), ("Bellows", None, 12)]
    else:
        tasks += [("Gearbox oil", 100, 12), ("Shaft seal", None, 12)]
    return tasks


def engine_tasks(engine):
    """The standard set for this engine."""
    if engine.mounting != Engine.Mounting.OUTBOARD:
        return inboard_tasks(engine)
    if engine.stroke == Engine.Stroke.TWO:
        return OUTBOARD_TWO_STROKE
    return OUTBOARD_FOUR_STROKE

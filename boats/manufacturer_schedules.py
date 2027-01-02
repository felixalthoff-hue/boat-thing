"""Service schedules copied from engine makers' manuals.

Only add a schedule after checking every interval against the maker's own
manual, and record which manual it came from. Newer manuals can differ.
To add one, copy the Mercury entry. Each task is (name, engine hours, months).
Use the same names as in suggestions.py where the job is the same, so that the
maker's interval replaces the typical one.
"""

SCHEDULES = {
    "mercury-fourstroke-75-115": {
        "make": "Mercury",
        "models": "FourStroke 75, 80, 90, 100, 115, 115 Pro XS and SeaPro",
        "manual": "Mercury manual 8M0231611",
        "url": "https://download.brunswick-marine.com/filereader/file/pdf/4/enen/outboard/2025/4-stroke/8m0231611_english.pdf",
        # Which engines it may be chosen for
        "mounting": "outboard",
        "fuel": "petrol",
        "stroke": 4,
        "tasks": [
            # Every 100 hours or once a year
            ("Engine oil and filter", 100, 12),
            ("Gearcase oil", 100, 12),
            ("Fuel filter", 100, 12),  # check, replace if needed
            ("Anodes", 100, 12),
            ("Propeller shaft grease", 100, 12),
            ("Battery inspection", 100, 12),
            ("Spark plug check (salt water)", 100, 12),
            ("Thermostat inspection", 100, 12),
            ("Mounting bolts and fasteners", 100, 12),
            ("Shift linkage grease", 100, 12),
            ("Cowl seals and air intake", 100, 12),
            ("Quickleen fuel additive", 100, 12),
            # Every 300 hours or three years
            ("Spark plugs", 300, 36),
            ("Water pump impeller", 300, 36),
            ("Grease points", 300, 36),
            ("Power trim fluid", 300, 36),
            ("Driveshaft splines grease", 300, 36),
            ("Wiring and connectors", 300, 36),
        ],
    },
}


def choices():
    """For the drop-down on the engine form."""
    return [("", "None: use typical intervals")] + [
        (key, f"{s['make']} {s['models']}") for key, s in SCHEDULES.items()
    ]

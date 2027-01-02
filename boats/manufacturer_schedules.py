"""Service schedules copied from engine makers' manuals.

Only add a schedule after checking every interval against the maker's own
manual, and record which manual it came from. Newer manuals can differ.
Use the same task names as in suggestions.py where the job is the same, so that
the maker's interval replaces the typical one.

Where a manual says "100 hours or before long-term storage" we use 12 months.
Which models each schedule covers is set in engine_catalogue.py.
"""

BRUNSWICK = "download.brunswick-marine.com/filereader/file/pdf/4"


def every(hours, months, *names):
    return [(name, hours, months) for name in names]


def yearly(*names):
    """Every 100 engine hours or once a year."""
    return every(100, 12, *names)


def three_yearly(*names):
    """Every 300 engine hours or three years."""
    return every(300, 36, *names)


def mercury(models, number, url, tasks):
    return {
        "make": "Mercury", "models": models,
        "manual": f"Mercury manual {number}", "url": url,
        # Which engines it may be chosen for
        "mounting": "outboard", "fuel": "petrol", "stroke": 4,
        "tasks": tasks,
    }


# Lists shared by several Mercury manuals. Each was checked in each manual.

# Portable engines: 2.5 to 6 hp, and the 40 and 60 SeaPro
SMALL = yearly(
    "Engine oil and filter", "Gearcase oil", "Fuel filter", "Anodes",
    "Grease points", "Propeller shaft grease", "Driveshaft splines grease",
    "Spark plug thread anti-seize", "Thermostat inspection",
    "Mounting bolts and fasteners", "Battery inspection (if fitted)",
    "Quickleen fuel additive",
) + three_yearly(
    "Spark plugs", "Water pump impeller", "Reed valves (if fitted)",
    "Wiring and connectors", "Control cable adjustment (if fitted)",
    "High-pressure fuel filter (if fitted)", "Accessory drive belt (if fitted)",
    "Power trim fluid (if fitted)", "Engine mounts",
)

# 8 to 30 hp with the 100 hour list of the newer EFI manuals
MID = yearly(
    "Engine oil and filter", "Gearcase oil", "Fuel filter", "Anodes",
    "Grease points", "Driveshaft splines grease", "Spark plug thread anti-seize",
    "Thermostat inspection", "Mounting bolts and fasteners",
    "Battery inspection (if fitted)", "Quickleen fuel additive",
) + three_yearly(
    "Spark plugs", "Water pump impeller", "Timing belt inspection",
    "Wiring and connectors", "Control cable adjustment (if fitted)",
    "Power trim fluid (if fitted)", "Engine mounts",
)

INLINE = yearly(
    "Engine oil and filter", "Gearcase oil", "Fuel filter", "Anodes",
    "Propeller shaft grease", "Battery inspection", "Spark plug check (salt water)",
    "Thermostat inspection", "Mounting bolts and fasteners", "Shift linkage grease",
    "Cowl seals and air intake", "Quickleen fuel additive",
) + three_yearly(
    "Spark plugs", "Water pump impeller", "Grease points", "Power trim fluid",
    "Driveshaft splines grease", "Wiring and connectors",
)

V6_V8 = yearly(
    "Engine oil and filter", "Gearcase oil", "Fuel filter", "Anodes",
    "Propeller shaft grease", "Battery inspection", "Spark plug check (salt water)",
    "Thermostat inspection", "Mounting bolts and fasteners",
    "Exhaust water strainer", "Cowl seals and air intake", "Quickleen fuel additive",
) + three_yearly(
    "Spark plugs", "Water pump impeller", "Grease points", "Power trim fluid",
    "Driveshaft splines grease", "Wiring and connectors", "Alternator drive belt",
)

SCHEDULES = {
    "mercury-fourstroke-2-3": mercury(
        "FourStroke 2.5 and 3.5", "8M0145515",
        "https://www.wholesalemarine.com/content/PDFs/Mercury-3-5HP-Tiller-15-inch-Shaft-4-Stroke-Outboard-Motor-1F03201KK.pdf",
        SMALL,
    ),
    "mercury-fourstroke-4-6": mercury(
        "FourStroke 4, 5 and 6", "8M0114067",
        f"http://{BRUNSWICK}/enen/outboard/2016/4-stroke/8m0114067r.pdf",
        SMALL,
    ),
    "mercury-fourstroke-8-9": mercury(
        "FourStroke 8 and 9.9", "8M0221312",
        f"http://{BRUNSWICK}/enen/outboard/2024/4-stroke/8m0221312.pdf",
        MID + three_yearly("High-pressure fuel filter (if fitted)"),
    ),
    "mercury-fourstroke-15-20": mercury(
        "FourStroke 15 and 20", "8M0165094",
        "https://servicelit.mercurymarine.com/mnetdata/SERVICE/MERMAR/OWNER/19/8M0165094.PDF",
        yearly(
            "Engine oil and filter", "Gearcase oil", "Fuel filter", "Anodes",
            "Propeller shaft grease", "Driveshaft splines grease", "Battery inspection",
            "Spark plug check (salt water)", "Thermostat inspection",
            "Mounting bolts and fasteners", "Cowl seals and air intake",
            "Quickleen fuel additive",
        ) + three_yearly(
            "Spark plugs", "Water pump impeller", "Grease points",
            "Power trim fluid", "Control cable adjustment (if fitted)",
            "Timing belt inspection", "Wiring and connectors",
        ),
    ),
    "mercury-fourstroke-25": mercury(
        "FourStroke 25 (EFI)", "8M0186412",
        "https://defender.com/assets/pdf/mercury/30mlhga.pdf",
        MID,
    ),
    "mercury-fourstroke-30-60": mercury(
        "FourStroke 30, 40, 50 and 60", "8M0231124",
        f"https://{BRUNSWICK}/enen/outboard/2024/4-stroke/8m0231124_english.pdf",
        # This manual has no reed valve check
        [task for task in SMALL if task[0] != "Reed valves (if fitted)"],
    ),
    "mercury-seapro-40-60": mercury(
        "SeaPro 40 and 60", "8M0145989",
        f"http://{BRUNSWICK}/enen/outboard/2018/4-stroke/8m0145989.pdf",
        SMALL,
    ),
    "mercury-fourstroke-75-115": mercury(
        "FourStroke 75, 80, 90, 100, 115, 115 Pro XS and SeaPro", "8M0231611",
        f"https://{BRUNSWICK}/enen/outboard/2025/4-stroke/8m0231611_english.pdf",
        INLINE,
    ),
    "mercury-150": mercury(
        "150 FourStroke, Pro XS and SeaPro", "8M0231628",
        f"http://{BRUNSWICK}/enen/outboard/2025/4-stroke/8m0231628_english.pdf",
        INLINE + three_yearly("Alternator drive belt"),
    ),
    "mercury-v6-v8": mercury(
        "V6 and V8 FourStroke, Pro XS and SeaPro, 175 to 300", "8M0230588",
        f"http://{BRUNSWICK}/enen/outboard/2024/4-stroke/8m0230588_english.pdf",
        V6_V8,
    ),
    "mercury-verado-v8": mercury(
        "Verado 250 and 300 (V8)", "8M0175493",
        f"http://{BRUNSWICK}/enen/outboard/2021/verado/8m0175493_english.pdf",
        V6_V8,
    ),
    "mercury-verado-v10": mercury(
        "Verado 350 and 400 (V10)", "8M0235398 (Spanish edition)",
        f"http://{BRUNSWICK}/eses/outboard/2025/verado/8m0235398_spanish.pdf",
        yearly(
            "Engine oil and filter", "Gearcase oil", "Fuel filter", "Anodes",
            "Propeller shaft grease", "Battery inspection",
            "Spark plug check (salt water)", "Thermostat inspection",
            "Mounting bolts and fasteners", "Cowl seals and air intake",
            "Quickleen fuel additive",
        ) + three_yearly(
            "Spark plugs", "Water pump impeller", "Fuel filter replacement",
            "Power trim fluid", "Accessory drive belt",
            "Gearcase cooler thermostat", "Driveshaft splines grease",
            "Wiring and connectors",
        ),
    ),
    "mercury-verado-v12": mercury(
        "Verado 600 (V12)", "8M0221299",
        f"https://{BRUNSWICK}/enen/outboard/2023/verado/8m0221299_english.pdf",
        every(
            200, 12,
            "Engine oil and filter", "Gearcase oil", "Transmission fluid",
            "Fuel filter", "Anodes", "Battery inspection",
        ) + every(  # the manual gives no time limit for these
            1000, None,
            "Spark plugs", "Spark plug wires", "Water pump impeller",
            "Cooling water strainer", "Propeller shaft grease", "Power trim fluid",
            "Transmission filter", "Accessory drive belt",
            "Power steering fluid and filter",
        ),
    ),
}


def choices():
    """For the drop-down on the engine form."""
    return [("", "None: use typical intervals")] + [
        (key, f"{s['make']} {s['models']}") for key, s in SCHEDULES.items()
    ]

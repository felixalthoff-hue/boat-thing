"""Outboards the four makers were selling around January 2027.

Taken from their catalogues, price lists and websites. Markets differ and
ranges change, so anything missing can be typed in on the engine form.
Every model here is a four-stroke petrol outboard.
"""


def _models(prefix, powers):
    return [f"{prefix}{p}" for p in powers.split()]


CATALOGUE = {
    "Mercury": [
        *_models("FourStroke ", "2.5 3.5 4 5 6 8 9.9 15 20 25 30 40 50 60 75 80 90 100 115 150 175 200 225 250 300"),
        *_models("Pro XS ", "115 150 175 200 225 250 300"),
        *_models("SeaPro ", "15 25 40 60 75 80 90 100 115 150 200 225 250 300"),
        *_models("Verado ", "250 300 350 400 600"),
    ],
    "Yamaha": [
        *_models("F", "2.5 4 6 8 9.9 15 20 25 30 40 50 60 70 75 90 115 130 150 175 200 225 250 300 350"),
        *_models("T", "9.9 25 50 60"),
        *_models("VF", "90 115 150 175 200 225 250"),
        "XF450",
    ],
    "Suzuki": _models(
        "DF",
        "2.5 4A 5A 6A 8A 9.9A 9.9B 15A 20A 25A 30A 40A 50A 50AV 60A 60AV 70A 75A 80A 90A "
        "100B 100C 115B 115BG 140B 140BG 150A 150AP 175A 175AP 200A 200AP 200T 225 225T "
        "250 250A 250AP 250T 300AP 300B 300BMD 325A 350A 350AMD",
    ),
    "Honda": _models(
        "BF", "2.3 5 8 9.9 15 20 25 30 40 50 60 75 90 100 115 140 150 200 225 250 350"
    ),
}

# Which models each maker's schedule covers (see manufacturer_schedules.py)
MODEL_SCHEDULES = {
    ("Mercury", model): "mercury-fourstroke-75-115"
    for model in [
        *_models("FourStroke ", "75 80 90 100 115"),
        *_models("SeaPro ", "75 80 90 100 115"),
        "Pro XS 115",
    ]
}

# Boat tracker

Track boat trips, engine hours and upcoming maintenance. Built with Python and Django.

## Run it

You need Python 3.10 or newer. Run these one at a time from the project folder.

### macOS or Linux

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python manage.py migrate
    python manage.py runserver

### Windows

    py -m venv .venv
    .venv\Scripts\activate
    python -m pip install -r requirements.txt
    python manage.py migrate
    python manage.py runserver

Then open http://127.0.0.1:8000 and create an account. Run the tests with `python manage.py test`.

## Where things are

| File | What it does |
|---|---|
| `config/settings.py` | Project settings |
| `config/urls.py` | Top-level web addresses |
| `boats/urls.py` | The app's web addresses |
| `boats/views.py` | Code that builds each page |
| `boats/maintenance_views.py` | Pages for maintenance |
| `boats/engine_catalogue.py` | Makes and models in the dropdowns |
| `boats/suggestions.py` | Typical service lists |
| `boats/manufacturer_schedules.py` | Schedules from engine makers' manuals |
| `boats/forms.py` | Input forms and their validation |
| `boats/models.py` | Database tables (boats, engines, trips and maintenance) |
| `boats/tests.py` | Automatic checks |
| `templates/` | HTML pages; `base.html` is the shared frame |
| `boats/static/boats/style.css` | Styling |

This setup is for running on your own computer only. The settings need hardening before any deployment.

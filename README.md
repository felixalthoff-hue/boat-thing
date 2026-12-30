# Boat tracker

Track boat trips, engine hours and upcoming maintenance. Built with Python and Django.

## Run it

You need Python 3.12 or newer. On Windows:

    py -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py runserver

On macOS or Linux, use `python3 -m venv .venv` and `source .venv/bin/activate` for the first two lines.

Then open http://127.0.0.1:8000 and create an account. Run the tests with `python manage.py test`.

## Where things are

| File | What it does |
|---|---|
| `config/settings.py` | Project settings |
| `config/urls.py` | Top-level web addresses |
| `boats/urls.py` | The app's web addresses |
| `boats/views.py` | Code that builds each page |
| `boats/models.py` | Database tables (from step 2) |
| `boats/tests.py` | Automatic checks |
| `templates/` | HTML pages; `base.html` is the shared frame |
| `boats/static/boats/style.css` | Styling |

This setup is for running on your own computer only. The settings need hardening before any deployment.

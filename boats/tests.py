from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .engine_catalogue import CATALOGUE, MODEL_SCHEDULES
from .manufacturer_schedules import SCHEDULES
from .models import Boat, Engine, MaintenanceTask, Trip, add_months


class AccountTests(TestCase):
    def test_home_requires_login(self):
        response = self.client.get("/")
        self.assertRedirects(response, "/accounts/login/?next=/")

    def test_signup_creates_user_and_logs_in(self):
        password = "a-long-test-passphrase"
        response = self.client.post(
            "/signup/",
            {"username": "skipper", "password1": password, "password2": password},
        )
        self.assertRedirects(response, "/")
        self.assertTrue(User.objects.filter(username="skipper").exists())

    def test_login_and_logout(self):
        User.objects.create_user("skipper", password="a-long-test-passphrase")
        response = self.client.post(
            "/accounts/login/",
            {"username": "skipper", "password": "a-long-test-passphrase"},
        )
        self.assertRedirects(response, "/")
        response = self.client.post("/accounts/logout/")
        self.assertRedirects(response, "/accounts/login/")


class BoatTests(TestCase):
    def setUp(self):  # runs before every test
        self.anna = User.objects.create_user("anna")
        self.bo = User.objects.create_user("bo")
        self.boat = Boat.objects.create(owner=self.anna, name="Albatross")
        self.engine = Engine.objects.create(
            boat=self.boat, name="Main", mounting="inboard", fuel="diesel"
        )

    def test_add_boat_and_engine(self):
        self.client.force_login(self.bo)
        self.client.post("/boats/add/", {"name": "Tern", "kind": "sail"})
        boat = Boat.objects.get(name="Tern")
        self.assertEqual(boat.owner, self.bo)
        self.client.post(
            f"/boats/{boat.id}/engines/add/",
            {"name": "Kicker", "mounting": "outboard", "fuel": "petrol", "stroke": 2, "hours": "12.5"},
        )
        self.assertEqual(str(boat.engines.get().hours), "12.5")

    def test_negative_hours_rejected(self):
        self.client.force_login(self.anna)
        response = self.client.post(
            f"/boats/{self.boat.id}/engines/add/",
            {"name": "Bad", "mounting": "inboard", "fuel": "diesel", "stroke": 4, "hours": "-1"},
        )
        self.assertEqual(response.status_code, 200)  # form is shown again
        self.assertEqual(self.boat.engines.count(), 1)

    def test_owner_sees_own_boat(self):
        self.client.force_login(self.anna)
        self.assertContains(self.client.get("/"), "Albatross")
        self.assertContains(self.client.get(f"/boats/{self.boat.id}/"), "Main")

    def test_other_users_get_404(self):
        self.client.force_login(self.bo)
        self.assertNotContains(self.client.get("/"), "Albatross")
        b, e = self.boat.id, self.engine.id
        for url in [
            f"/boats/{b}/", f"/boats/{b}/edit/", f"/boats/{b}/delete/",
            f"/boats/{b}/engines/add/", f"/engines/{e}/edit/", f"/engines/{e}/delete/",
        ]:
            self.assertEqual(self.client.get(url).status_code, 404, url)
            self.assertEqual(self.client.post(url).status_code, 404, url)
        self.assertTrue(Engine.objects.filter(id=e).exists())

    def test_delete_needs_confirmation(self):
        self.client.force_login(self.anna)
        self.client.get(f"/boats/{self.boat.id}/delete/")
        self.assertTrue(Boat.objects.filter(id=self.boat.id).exists())
        self.client.post(f"/boats/{self.boat.id}/delete/")
        self.assertFalse(Boat.objects.filter(id=self.boat.id).exists())


class TripTests(TestCase):
    def setUp(self):
        self.anna = User.objects.create_user("anna")
        self.boat = Boat.objects.create(owner=self.anna, name="Albatross")
        self.engine = Engine.objects.create(
            boat=self.boat, name="Main", mounting="inboard", fuel="diesel", hours=100
        )
        self.client.force_login(self.anna)

    def post(self, url, **engine_fields):
        data = {"date": "2026-06-01", "duration": "3"}
        for name, value in engine_fields.items():
            data[f"engine{self.engine.id}-{name}"] = value
        return self.client.post(url, data)

    def add(self, **engine_fields):
        return self.post(f"/boats/{self.boat.id}/trips/add/", **engine_fields)

    def assert_total(self, expected):
        self.engine.refresh_from_db()
        self.assertEqual(self.engine.hours, Decimal(expected))

    def test_hours_run_adds_to_total(self):
        self.add(hours="2.5")
        self.assert_total("102.5")

    def test_total_hours_gives_difference(self):
        self.add(hours="104.2", is_total="on")
        self.assert_total("104.2")
        self.assertEqual(Trip.objects.get().engine_hours.get().hours, Decimal("4.2"))

    def test_trip_without_engine_hours(self):
        self.add()
        self.assertEqual(Trip.objects.count(), 1)
        self.assert_total("100")

    def test_too_low_total_rejected(self):
        self.assertContains(self.add(hours="99", is_total="on"), "lower than")
        self.assertEqual(Trip.objects.count(), 0)
        self.assert_total("100")

    def test_edit_and_delete_correct_the_total(self):
        self.add(hours="2")
        trip = Trip.objects.get()
        self.assertEqual(self.client.get(f"/trips/{trip.id}/edit/").status_code, 200)
        self.post(f"/trips/{trip.id}/edit/", hours="5")
        self.assert_total("105")
        self.client.post(f"/trips/{trip.id}/delete/")
        self.assert_total("100")

    def test_other_users_cannot_touch_trips(self):
        self.add(hours="2")
        trip = Trip.objects.get()
        self.client.force_login(User.objects.create_user("bo"))
        for url in [
            f"/boats/{self.boat.id}/trips/add/",
            f"/trips/{trip.id}/edit/",
            f"/trips/{trip.id}/delete/",
        ]:
            self.assertEqual(self.client.get(url).status_code, 404, url)
            self.assertEqual(self.client.post(url).status_code, 404, url)
        self.assert_total("102")

    def test_only_date_is_needed(self):
        self.client.post(f"/boats/{self.boat.id}/trips/add/", {"date": "2026-06-01"})
        self.assertIsNone(Trip.objects.get().duration)
        self.assertContains(self.client.get(f"/boats/{self.boat.id}/"), "1 Jun 2026")

    def test_checkbox_knows_the_current_total(self):
        response = self.client.get(f"/boats/{self.boat.id}/trips/add/")
        self.assertContains(response, 'data-total="100.0"')


class MaintenanceTests(TestCase):
    def setUp(self):
        self.anna = User.objects.create_user("anna")
        self.boat = Boat.objects.create(owner=self.anna, name="Albatross")
        self.engine = Engine.objects.create(
            boat=self.boat, name="Main", mounting="inboard", fuel="diesel", hours=200
        )
        self.task = self.boat.tasks.create(
            engine=self.engine, name="Oil", interval_hours=100, interval_months=12
        )
        self.today = timezone.localdate()
        self.client.force_login(self.anna)

    def done(self, days_ago=0, hours=200):
        self.task.records.create(date=self.today - timedelta(days=days_ago), engine_hours=hours)

    def label(self):
        return MaintenanceTask.objects.get(id=self.task.id).status()[1]

    def test_no_record(self):
        self.assertEqual(self.label(), "No record yet")

    def test_hours_and_months_whichever_comes_first(self):
        self.done(hours=200)
        self.assertEqual(self.label(), "OK")
        self.task.records.update(engine_hours=105)  # 5 h left
        self.assertEqual(self.label(), "Due soon")
        self.task.records.update(engine_hours=100)  # interval used up
        self.assertEqual(self.label(), "Overdue")
        self.task.records.update(engine_hours=200, date=self.today - timedelta(days=400))
        self.assertEqual(self.label(), "Overdue")

    def test_newest_record_counts(self):
        self.done(days_ago=500, hours=10)
        self.done(days_ago=1, hours=200)
        self.assertEqual(self.label(), "OK")

    def test_add_months_handles_short_months(self):
        self.assertEqual(add_months(date(2027, 1, 31), 1), date(2027, 2, 28))
        self.assertEqual(add_months(date(2027, 12, 1), 12), date(2028, 12, 1))

    def test_mark_as_done_through_the_form(self):
        url = f"/tasks/{self.task.id}/done/"
        self.assertContains(self.client.get(url), 'value="200.0"')  # prefilled
        future = self.today + timedelta(days=1)
        self.assertContains(self.client.post(url, {"date": future, "engine_hours": "200"}), "future")
        self.client.post(url, {"date": self.today, "engine_hours": "200"})
        self.assertEqual(self.task.records.count(), 1)

    def add_standard(self):
        self.client.post(f"/boats/{self.boat.id}/tasks/suggested/")

    def test_standard_points_are_added_once_with_intervals(self):
        self.add_standard()
        count = self.boat.tasks.count()
        self.add_standard()
        self.assertEqual(self.boat.tasks.count(), count)
        seal = self.boat.tasks.get(name="Shaft seal")
        self.assertEqual((seal.interval_months, seal.typical_interval), (12, True))
        self.assertFalse(self.boat.tasks.filter(name="Spark plugs").exists())  # diesel

    def test_two_and_four_stroke_outboards_differ(self):
        for name, stroke in [("Two", 2), ("Four", 4)]:
            Engine.objects.create(
                boat=self.boat, name=name, mounting="outboard", fuel="petrol", stroke=stroke
            )
        self.add_standard()
        names = lambda engine: set(self.boat.tasks.filter(engine__name=engine).values_list("name", flat=True))
        self.assertIn("Engine oil and filter", names("Four"))
        self.assertNotIn("Engine oil and filter", names("Two"))
        self.assertIn("Oil mix or injection system", names("Two"))

    def test_own_intervals_are_kept(self):
        self.boat.tasks.filter(id=self.task.id).update(name="Engine oil and filter", interval_hours=50)
        self.add_standard()
        self.task.refresh_from_db()
        self.assertEqual((self.task.interval_hours, self.task.typical_interval), (50, False))

    def test_editing_an_interval_removes_the_typical_mark(self):
        self.add_standard()
        task = self.boat.tasks.get(name="Coolant")
        self.client.post(
            f"/tasks/{task.id}/edit/",
            {"name": "Coolant", "interval_hours": "500", "interval_months": "24"},
        )
        task.refresh_from_db()
        self.assertFalse(task.typical_interval)

    def test_hours_interval_needs_an_engine(self):
        response = self.client.post(
            f"/boats/{self.boat.id}/tasks/add/", {"name": "Hull", "interval_hours": "5"}
        )
        self.assertContains(response, "Choose an engine")

    def test_other_users_cannot_touch_maintenance(self):
        self.done()
        record = self.task.records.get()
        self.client.force_login(User.objects.create_user("bo"))
        t, b = self.task.id, self.boat.id
        for url in [
            f"/tasks/{t}/", f"/tasks/{t}/edit/", f"/tasks/{t}/delete/", f"/tasks/{t}/done/",
            f"/boats/{b}/tasks/add/", f"/records/{record.id}/delete/",
        ]:
            self.assertEqual(self.client.get(url).status_code, 404, url)
            self.assertEqual(self.client.post(url).status_code, 404, url)
        self.assertEqual(self.client.post(f"/boats/{b}/tasks/suggested/").status_code, 404)
        self.assertEqual(self.boat.tasks.count(), 1)


class ManufacturerScheduleTests(TestCase):
    KEY = "mercury-fourstroke-75-115"

    def setUp(self):
        self.anna = User.objects.create_user("anna")
        self.boat = Boat.objects.create(owner=self.anna, name="Albatross")
        self.engine = Engine.objects.create(
            boat=self.boat, name="Main", mounting="outboard", fuel="petrol"
        )
        self.client.force_login(self.anna)

    def add_points(self):
        self.client.post(f"/boats/{self.boat.id}/tasks/suggested/")

    def choose_schedule(self):
        self.engine.schedule = self.KEY
        self.engine.save()

    def impeller(self):
        return self.boat.tasks.get(name="Water pump impeller")

    def test_maker_figures_replace_typical_ones(self):
        self.add_points()
        self.assertEqual(self.impeller().interval_hours, 100)
        self.choose_schedule()
        self.add_points()
        task = self.impeller()
        self.assertEqual((task.interval_hours, task.interval_months), (300, 36))
        self.assertFalse(task.typical_interval)
        self.assertContains(self.client.get(f"/tasks/{task.id}/"), "8M0231611")

    def test_owner_intervals_are_kept(self):
        self.boat.tasks.create(engine=self.engine, name="Water pump impeller", interval_hours=150)
        self.choose_schedule()
        self.add_points()
        self.assertEqual(self.impeller().interval_hours, 150)

    def test_schedule_must_suit_the_engine(self):
        response = self.client.post(
            f"/engines/{self.engine.id}/edit/",
            {"name": "Main", "mounting": "outboard", "fuel": "petrol", "stroke": 2,
             "hours": "0", "schedule": self.KEY},
        )
        self.assertContains(response, "This schedule is for 4-stroke")


    def test_model_without_a_saved_schedule_still_gets_it(self):
        self.engine.make, self.engine.model = "Mercury", "Verado 600"
        self.engine.save()
        self.add_points()
        task = self.impeller()
        self.assertEqual((task.interval_hours, task.interval_months), (1000, None))


class ScheduleDataTests(TestCase):
    def test_coverage_matches_the_catalogue(self):
        for make, model in MODEL_SCHEDULES:
            self.assertIn(model, CATALOGUE[make])
        self.assertEqual(set(MODEL_SCHEDULES.values()), set(SCHEDULES))
        missing = [m for m in CATALOGUE["Mercury"] if ("Mercury", m) not in MODEL_SCHEDULES]
        self.assertEqual(missing, ["SeaPro 15", "SeaPro 25"])

    def test_no_job_is_listed_twice(self):
        for key, schedule in SCHEDULES.items():
            names = [name for name, _, _ in schedule["tasks"]]
            self.assertEqual(len(names), len(set(names)), key)


class EngineCatalogueTests(TestCase):
    def setUp(self):
        self.anna = User.objects.create_user("anna")
        self.boat = Boat.objects.create(owner=self.anna, name="Albatross")
        self.client.force_login(self.anna)

    def add(self, **data):
        return self.client.post(
            f"/boats/{self.boat.id}/engines/add/", {"name": "Main", "hours": "0", **data}
        )

    def test_catalogue_model_fills_in_the_rest(self):
        self.add(make_choice="Mercury", model_choice="Mercury|FourStroke 115")
        engine = Engine.objects.get()
        self.assertEqual((engine.make, engine.model), ("Mercury", "FourStroke 115"))
        self.assertEqual((engine.mounting, engine.fuel, engine.stroke), ("outboard", "petrol", 4))
        self.assertEqual(engine.schedule, "mercury-fourstroke-75-115")

    def test_typed_in_make_and_model(self):
        self.add(
            make_choice="other", make_other="Volvo Penta", model_other="D2-40",
            mounting="inboard", fuel="diesel", stroke="4",
        )
        engine = Engine.objects.get()
        self.assertEqual((engine.make, engine.model, engine.schedule), ("Volvo Penta", "D2-40", ""))
        page = self.client.get(f"/engines/{engine.id}/edit/")
        self.assertContains(page, 'value="D2-40"')

    def test_missing_model_of_a_listed_make(self):
        self.add(
            make_choice="Yamaha", model_choice="other", model_other="F80",
            mounting="outboard", fuel="petrol", stroke="4",
        )
        self.assertEqual(str(Engine.objects.get().model), "F80")

    def test_model_must_match_make(self):
        response = self.add(make_choice="Honda", model_choice="Yamaha|F115")
        self.assertContains(response, "from the make above")
        self.assertFalse(Engine.objects.exists())

from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase

from .models import Boat, Engine, Trip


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

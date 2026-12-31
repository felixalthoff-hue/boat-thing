from django.contrib.auth.models import User
from django.test import TestCase

from .models import Boat, Engine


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

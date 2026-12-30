from django.contrib.auth.models import User
from django.test import TestCase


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

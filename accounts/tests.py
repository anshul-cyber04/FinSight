from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
PASSWORD = "DemoPass!2026-for-tests"

class AuthTests(TestCase):
    def test_registration_and_hashing(self):
        url = reverse("accounts:register")
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(url, {"username": "demo", "password1": PASSWORD, "password2": PASSWORD})
        self.assertRedirects(response, reverse("accounts:login"))
        user = User.objects.get(username="demo")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertNotEqual(user.password, PASSWORD)

    def test_duplicate_registration(self):
        User.objects.create_user(username="demo", password=PASSWORD)
        response = self.client.post(reverse("accounts:register"), {"username": "demo", "password1": PASSWORD, "password2": PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username="demo").count(), 1)

    def test_weak_password(self):
        response = self.client.post(reverse("accounts:register"), {"username": "demo", "password1": "12345678", "password2": "12345678"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.exists())

    def test_mismatched_passwords(self):
        self.client.post(reverse("accounts:register"), {"username": "demo", "password1": PASSWORD, "password2": "different"})
        self.assertFalse(User.objects.exists())

    def test_login_logout(self):
        user = User.objects.create_user(username="demo", password=PASSWORD)
        response = self.client.post(reverse("accounts:login"), {"username": user.username, "password": PASSWORD})
        self.assertRedirects(response, reverse("transactions:list"))
        self.assertIn("_auth_user_id", self.client.session)
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("accounts:logout")), reverse("accounts:login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_invalid_login(self):
        User.objects.create_user(username="demo", password=PASSWORD)
        response = self.client.post(reverse("accounts:login"), {"username": "demo", "password": "wrong"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

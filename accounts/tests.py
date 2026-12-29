import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

User = get_user_model()
PASSWORD = "tajne-haslo-1"


class SignUpTests(TestCase):
    def setUp(self):
        self.url = reverse("signup")
        self.data = {
            "username": "ala",
            "email": "ala@example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }

    def test_sign_up_creates_user_and_logs_in(self):
        response = self.client.post(self.url, self.data, follow=True)
        self.assertRedirects(response, reverse("transactions:list"))
        self.assertContains(response, "Konto „ala” zostało utworzone.")
        self.assertEqual(response.context["user"], User.objects.get(username="ala"))

    def test_sign_up_cannot_grant_admin_rights(self):
        self.client.post(self.url, self.data | {"is_staff": "on", "is_superuser": "on"})
        user = User.objects.get(username="ala")
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_invalid_data_is_rejected(self):
        for field, value in {"email": "", "password2": "inne-haslo-2"}.items():
            with self.subTest(field=field):
                response = self.client.post(self.url, self.data | {field: value})
                self.assertEqual(list(response.context["form"].errors), [field])
        self.assertFalse(User.objects.exists())

    def test_logged_in_user_is_redirected(self):
        self.client.force_login(User.objects.create_user("ola"))
        self.assertRedirects(self.client.get(self.url), reverse("transactions:list"))


class LoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ala", "ala@example.com", PASSWORD)
        self.url = reverse("login")

    def test_login_returns_to_requested_page(self):
        target = reverse("transactions:category_list")
        data = {"username": "ala", "password": PASSWORD}
        response = self.client.post(f"{self.url}?next={target}", data)
        self.assertRedirects(response, target)

    def test_wrong_password_is_rejected(self):
        response = self.client.post(self.url, {"username": "ala", "password": "zle"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["user"].is_authenticated)

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("logout")), self.url)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_admin_link_is_visible_only_for_staff(self):
        self.client.force_login(self.user)
        self.assertNotContains(self.client.get("/"), reverse("admin:index"))
        self.client.force_login(User.objects.create_user("szef", is_staff=True))
        self.assertContains(self.client.get("/"), reverse("admin:index"))


class PasswordResetTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ala", "ala@example.com", PASSWORD)

    def test_full_reset_flow(self):
        response = self.client.post(reverse("password_reset"), {"email": "ala@example.com"})
        self.assertRedirects(response, reverse("password_reset_done"))
        # W testach Django zbiera maile w mail.outbox zamiast je wysyłać
        link = re.search(r"http://testserver(\S+)", mail.outbox[0].body)[1]

        response = self.client.get(link, follow=True)
        self.assertContains(response, "Nowe hasło")
        new_password = {"new_password1": "nowe-haslo-9", "new_password2": "nowe-haslo-9"}
        response = self.client.post(response.request["PATH_INFO"], new_password)
        self.assertRedirects(response, reverse("password_reset_complete"))
        self.assertTrue(self.client.login(username="ala", password="nowe-haslo-9"))

        # Link jest jednorazowy
        self.client.logout()
        self.assertContains(self.client.get(link), "Ten link wygasł")

    def test_unknown_email_gets_same_answer_and_no_mail(self):
        response = self.client.post(reverse("password_reset"), {"email": "nikt@example.com"})
        self.assertRedirects(response, reverse("password_reset_done"))
        self.assertEqual(mail.outbox, [])


class AuthApiTests(TestCase):
    """Ten sam przebieg co w przeglądarce, z włączonym sprawdzaniem CSRF."""

    def setUp(self):
        User.objects.create_user("ala", password=PASSWORD)
        self.client = APIClient(enforce_csrf_checks=True)

    def post(self, name, data=None):
        cookie = self.client.cookies.get("csrftoken")
        headers = {"X-CSRFToken": cookie.value} if cookie else {}
        return self.client.post(reverse(f"api:{name}"), data, headers=headers)

    def test_login_and_logout(self):
        me = reverse("api:me")
        # Niezalogowany dostaje 403, ale razem z ciasteczkiem CSRF
        self.assertEqual(self.client.get(me).status_code, 403)
        response = self.post("login", {"username": "ala", "password": PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get(me).json(), {"username": "ala", "is_staff": False})
        self.assertEqual(self.post("logout").status_code, 204)
        self.assertEqual(self.client.get(me).status_code, 403)

    def test_wrong_password_returns_400(self):
        self.client.get(reverse("api:me"))
        response = self.post("login", {"username": "ala", "password": "zle"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(list(response.data), ["non_field_errors"])

    def test_login_requires_csrf_token(self):
        response = self.post("login", {"username": "ala", "password": PASSWORD})
        self.assertEqual(response.status_code, 403)

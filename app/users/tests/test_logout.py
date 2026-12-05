from django.contrib.auth import get_user_model
from django.contrib.sessions.backends.db import SessionStore
from django.test import Client, TestCase


User = get_user_model()
EMAIL = "traveler@example.com"
PASSWORD = "AiDev-9!"
LOGOUT = "/api/v1/auth/logout"


def new_client():
    client = Client(enforce_csrf_checks=True)
    client.get("/login/")
    return client


def csrf_header(client):
    return {"X-CSRFToken": client.cookies["csrftoken"].value}


class LogoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.create_user(EMAIL, PASSWORD)

    def client_logged_in(self):
        client = new_client()
        response = client.post(
            "/api/v1/auth/login", {"email": EMAIL, "password": PASSWORD},
            content_type="application/json", headers=csrf_header(client),
        )
        self.assertEqual(response.status_code, 200)
        return client

    def test_logout_deletes_server_session_and_old_cookie_cannot_reopen_trips(self):
        client = self.client_logged_in()
        self.assertContains(client.get("/trips/"), "Мои поездки")
        key = client.cookies["sessionid"].value

        response = client.post(LOGOUT, {}, content_type="application/json", headers=csrf_header(client))

        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")
        self.assertEqual(response.cookies["sessionid"].value, "")
        self.assertEqual(str(response.cookies["sessionid"]["max-age"]), "0")
        self.assertFalse(SessionStore().exists(key))
        self.assertRedirects(client.get("/trips/"), "/login/", fetch_redirect_response=False)
        other_client = Client()
        other_client.cookies["sessionid"] = key
        self.assertRedirects(other_client.get("/trips/"), "/login/", fetch_redirect_response=False)

    def test_logout_requires_a_valid_session(self):
        for key in ("", "no-longer-valid-session"):
            with self.subTest(key_present=bool(key)):
                client = new_client()
                if key:
                    client.cookies["sessionid"] = key
                response = client.post(LOGOUT, {}, content_type="application/json", headers=csrf_header(client))

                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.json()["error"]["code"], "auth_required")

    def test_missing_csrf_and_get_are_rejected_without_ending_the_session(self):
        client = self.client_logged_in()
        key = client.cookies["sessionid"].value

        wrong_method = client.get(LOGOUT)
        self.assertEqual(wrong_method.status_code, 405)
        self.assertEqual(wrong_method.headers["Allow"], "POST")
        missing_csrf = client.post(LOGOUT, {}, content_type="application/json")
        self.assertEqual(missing_csrf.status_code, 403)
        self.assertEqual(missing_csrf.json()["error"]["code"], "csrf_failed")

        self.assertTrue(SessionStore().exists(key))
        self.assertContains(client.get("/trips/"), "Мои поездки")

    def test_invalid_or_nonempty_json_is_rejected_without_ending_the_session(self):
        client = self.client_logged_in()
        key = client.cookies["sessionid"].value
        for body in (b'{', b'[]', b'\xff', b'{"confirm":true}'):
            with self.subTest(body=body):
                response = client.post(
                    LOGOUT, body, content_type="application/json", headers=csrf_header(client),
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "bad_request")
                self.assertTrue(SessionStore().exists(key))
                self.assertContains(client.get("/trips/"), "Мои поездки")

    def test_logout_leaves_second_session_for_the_same_account_active(self):
        first = self.client_logged_in()
        second = self.client_logged_in()
        first_key = first.cookies["sessionid"].value
        second_key = second.cookies["sessionid"].value
        self.assertNotEqual(first_key, second_key)

        response = first.post(LOGOUT, {}, content_type="application/json", headers=csrf_header(first))

        self.assertEqual(response.status_code, 204)
        self.assertFalse(SessionStore().exists(first_key))
        self.assertTrue(SessionStore().exists(second_key))
        self.assertContains(second.get("/trips/"), "Мои поездки")

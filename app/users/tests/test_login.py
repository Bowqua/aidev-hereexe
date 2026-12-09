from unittest.mock import Mock
from uuid import UUID

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.contrib.sessions.backends.db import SessionStore
from django.db.models import QuerySet
from django.test import Client, RequestFactory, SimpleTestCase, TestCase

from users.access import AuthenticationRequired, owned_trip_queryset, require_actor


User = get_user_model()
LOGIN = "/api/v1/auth/login"
EMAIL = "traveler@example.com"
PASSWORD = "AiDev-9!"


class LoginTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(EMAIL, PASSWORD)

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.client.get("/login/")

    def login(self, email=EMAIL, password=PASSWORD, *, csrf_token=None):
        token = self.client.cookies["csrftoken"].value if csrf_token is None else csrf_token
        return self.client.post(
            LOGIN, {"email": email, "password": password}, content_type="application/json",
            headers={"X-CSRFToken": token},
        )

    def test_correct_password_opens_the_protected_page_using_server_session(self):
        response = self.login(" Traveler@Example.COM ")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(UUID(response.json()["id"]), self.user.pk)
        session_cookie = response.cookies["sessionid"]
        self.assertTrue(session_cookie["httponly"])
        self.assertTrue(session_cookie["secure"])
        self.assertEqual(session_cookie["samesite"], "Lax")
        self.assertEqual(SessionStore(session_cookie.value).get("_auth_user_id"), str(self.user.pk))

        trips = self.client.get("/trips/")
        self.assertContains(trips, "Мои поездки")
        self.assertIn("no-store", trips.headers["Cache-Control"])
        self.assertRedirects(self.client.get("/"), "/trips/", fetch_redirect_response=False)

    def test_login_rotates_csrf(self):
        old_token = self.client.cookies["csrftoken"].value
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(self.client.cookies["csrftoken"].value, old_token)

        stale = self.login(csrf_token=old_token)

        self.assertEqual(stale.status_code, 403)
        self.assertEqual(stale.json()["error"]["code"], "csrf_failed")

    def test_invalid_credentials_share_one_message_and_do_not_create_session(self):
        expected = {"error": {"code": "invalid_credentials", "message": "Неверный email или пароль"}}
        for email, password in (
            (EMAIL, "invalid"),
            ("unknown@example.com", PASSWORD),
            ("", ""),
            (17, True),
        ):
            with self.subTest(email_type=type(email).__name__, password_type=type(password).__name__):
                response = self.login(email, password)
                self.assertEqual(response.status_code, 401)
                self.assertNotIn("sessionid", self.client.cookies)
                self.assertEqual(response.json(), expected)

    def test_trips_redirect_without_session_or_with_invalid_session(self):
        self.assertRedirects(self.client.get("/"), "/login/", fetch_redirect_response=False)
        for session_key in (None, "invalid-session-key"):
            with self.subTest(session_key=session_key):
                if session_key is not None:
                    self.client.cookies["sessionid"] = session_key
                response = self.client.get("/trips/")
                self.assertRedirects(response, "/login/", fetch_redirect_response=False)
                self.assertIn("no-store", response.headers["Cache-Control"])

    def test_invalid_json_and_non_object_are_bad_request(self):
        headers = {"X-CSRFToken": self.client.cookies["csrftoken"].value}
        for body in (b'{', b'[]', b'\xff'):
            with self.subTest(body=body):
                response = self.client.post(
                    LOGIN, body, content_type="application/json", headers=headers
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "bad_request")
                self.assertNotIn("sessionid", self.client.cookies)

    def test_get_and_no_csrf_cannot_create_session(self):
        response = self.client.get(LOGIN)
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.headers["Allow"], "POST")

        response = self.login(csrf_token="")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "csrf_failed")
        self.assertNotIn("sessionid", self.client.cookies)


class AccessTests(SimpleTestCase):
    actor_id = UUID("10000000-0000-4000-8000-000000000001")
    trip_id = UUID("20000000-0000-4000-8000-000000000001")

    def test_actor_is_taken_from_authenticated_request(self):
        request = RequestFactory().get("/trips/")
        request.user = User(pk=self.actor_id)
        self.assertEqual(require_actor(request), self.actor_id)

        request.user = AnonymousUser()
        with self.assertRaises(AuthenticationRequired):
            require_actor(request)

    def test_future_trip_query_uses_the_actor_and_record_id_together(self):
        queryset = Mock(spec=QuerySet)
        scoped_query = owned_trip_queryset(queryset, self.actor_id, self.trip_id)
        queryset.filter.assert_called_once_with(pk=self.trip_id, owner_id=self.actor_id)
        self.assertIs(scoped_query, queryset.filter.return_value)

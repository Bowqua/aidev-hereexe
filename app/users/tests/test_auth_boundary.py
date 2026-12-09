from django.contrib.auth import get_user_model
from django.test import Client, TestCase


REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
LOGOUT = "/api/v1/auth/logout"


class AuthBoundaryTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True, raise_request_exception=False)
        self.client.get("/login/")

    def post_json(self, path, body):
        return self.client.post(
            path, body, content_type="application/json",
            headers={"X-CSRFToken": self.client.cookies["csrftoken"].value},
        )

    def test_invalid_email_is_rejected_before_backend_lookup(self):
        response = self.post_json(LOGIN, {"email": "traveler" + chr(0) + "@example.com", "password": "Fixture9!"})

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "invalid_credentials")
        self.assertNotIn("sessionid", self.client.cookies)

    def test_non_scalar_unicode_in_json_is_bad_request(self):
        for path in (REGISTER, LOGIN):
            with self.subTest(path=path):
                response = self.post_json(
                    path, {"email": "traveler@example.com", "password": "Fixture9!" + chr(0xD800)},
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "bad_request")

        self.assertFalse(get_user_model().objects.exists())
        self.assertNotIn("sessionid", self.client.cookies)

    def test_unsupported_method_always_returns_post_allow_header(self):
        for path in (REGISTER, LOGIN, LOGOUT):
            with self.subTest(path=path):
                response = self.client.put(path, {}, content_type="application/json")
                self.assertEqual(response.status_code, 405)
                self.assertEqual(response.headers["Allow"], "POST")

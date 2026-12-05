from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import UUID

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase, TransactionTestCase


User = get_user_model()
REGISTER = "/api/v1/auth/register"
EMAIL = "traveler@example.com"
PASSWORD = "AiDev-9!"


def registration_client():
    client = Client(enforce_csrf_checks=True)
    client.get("/register/")
    return client


def post_registration(client, email=EMAIL, password=PASSWORD):
    return client.post(
        REGISTER,
        {"email": email, "password": password},
        content_type="application/json",
        headers={"X-CSRFToken": client.cookies["csrftoken"].value},
    )


class RegistrationTests(TestCase):
    def setUp(self):
        self.client = registration_client()

    def test_registration_creates_account_and_forms_are_reachable(self):
        response = post_registration(self.client)

        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email=EMAIL)
        self.assertEqual(UUID(response.json()["id"]), user.pk)
        self.assertEqual(User.objects.count(), 1)
        self.assertNotIn("sessionid", self.client.cookies)
        self.assertContains(self.client.get("/register/"), "<h1>Регистрация</h1>", html=True)
        self.assertContains(self.client.get("/login/"), "<h1>Вход</h1>", html=True)

    def test_normalizes_email_and_reports_duplicate(self):
        created = post_registration(self.client, " Traveler@Example.com ")
        self.assertEqual(created.status_code, 201)

        response = post_registration(self.client, EMAIL)

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "email_taken")
        self.assertEqual(
            response.json()["error"]["fields"], {"email": "Этот email уже зарегистрирован"}
        )
        self.assertEqual(list(User.objects.values_list("email", flat=True)), [EMAIL])

    def test_reports_specific_field_errors_and_leaves_database_empty(self):
        cases = [
            ("abc", PASSWORD, "invalid_email", {"email": "Введите корректный email"}),
            (EMAIL, "AiDev-9", "password_too_short",
             {"password": "Пароль должен содержать не менее 8 символов"}),
            (None, 42, "invalid_email",
             {"email": "Введите корректный email",
              "password": "Пароль должен содержать не менее 8 символов"}),
            ("", "", "invalid_email",
             {"email": "Введите корректный email",
              "password": "Пароль должен содержать не менее 8 символов"}),
        ]
        for email, password, code, fields in cases:
            with self.subTest(email_type=type(email).__name__, password_type=type(password).__name__, code=code):
                response = post_registration(self.client, email, password)

                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json()["error"]["code"], code)
                self.assertEqual(response.json()["error"]["fields"], fields)
                self.assertFalse(User.objects.exists())

        response = self.client.post(
            REGISTER, {}, content_type="application/json",
            headers={"X-CSRFToken": self.client.cookies["csrftoken"].value},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(set(response.json()["error"]["fields"]), {"email", "password"})
        self.assertFalse(User.objects.exists())

    def test_email_length_limit_applies_after_normalization(self):
        domain_prefix = f"{'b' * 63}.{'c' * 63}."
        address = f"{'a' * 64}@{domain_prefix}{'d' * 61}"
        self.assertEqual(len(address), 254)

        self.assertEqual(post_registration(self.client, f" {address} ").status_code, 201)
        response = post_registration(self.client, address + "d")

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "invalid_email")
        self.assertEqual(list(User.objects.values_list("email", flat=True)), [address])

    def test_passwords_use_individual_salts_and_preserve_original_characters(self):
        password = "  Турист旅7  "
        for index in range(10):
            supplied = password if index < 2 else f"{password}{index}"
            response = post_registration(self.client, f"traveler{index}@example.com", supplied)
            self.assertEqual(response.status_code, 201)

        users = User.objects.order_by("email")
        self.assertEqual(len({user.password for user in users}), 10)
        for index, user in enumerate(users):
            supplied = password if index < 2 else f"{password}{index}"
            self.assertNotIn(supplied, user.password)
            self.assertTrue(user.check_password(supplied))
            self.assertFalse(user.check_password(supplied.strip()))

    def test_invalid_json_and_non_object_are_bad_request(self):
        headers = {"X-CSRFToken": self.client.cookies["csrftoken"].value}
        for body in (b'{', b'[]', b'\xff', b'{"value":NaN}'):
            with self.subTest(body=body):
                response = self.client.post(
                    REGISTER, body, content_type="application/json", headers=headers
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "bad_request")

        self.assertFalse(User.objects.exists())

    def test_get_and_missing_csrf_cannot_create_account(self):
        response = self.client.get(REGISTER)
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.headers["Allow"], "POST")

        response = self.client.post(
            REGISTER, {"email": EMAIL, "password": PASSWORD}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "csrf_failed")
        self.assertFalse(User.objects.exists())


class RegistrationRaceTests(TransactionTestCase):
    def test_concurrent_insert_creates_one_account_and_reports_duplicate(self):
        barrier = Barrier(2)

        def wait_before_insert(execute, sql, params, many, context):
            if sql.startswith('INSERT INTO "users_user"'):
                barrier.wait(timeout=10)
            return execute(sql, params, many, context)

        def register(email):
            try:
                client = registration_client()
                with connection.execute_wrapper(wait_before_insert):
                    return post_registration(client, email)
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(register, EMAIL)
            second = executor.submit(register, " Traveler@Example.com ")
            responses = [first.result(timeout=15), second.result(timeout=15)]

        self.assertEqual(sorted(response.status_code for response in responses), [201, 422])
        conflict = next(response for response in responses if response.status_code == 422)
        self.assertEqual(conflict.json()["error"]["code"], "email_taken")
        self.assertEqual(list(User.objects.values_list("email", flat=True)), [EMAIL])

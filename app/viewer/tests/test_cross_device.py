from io import StringIO
import json
import uuid

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase

from finance.models import Expense
from itinerary.models import Place
from trips.models import Trip

User = get_user_model()


class CrossDeviceSyncTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="sync@example.com",
            password="password123",
        )

    def test_trip_with_places_and_expenses_is_visible_from_second_device(self):
        # Device 1 creates trip, place, and expense
        c1 = Client(enforce_csrf_checks=True)
        c1.get("/login/")
        c1.post(
            "/api/v1/auth/login",
            data=json.dumps({"email": "sync@example.com", "password": "password123"}),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=c1.cookies["csrftoken"].value,
        )
        c1.get("/trips/new/")
        csrf1 = c1.cookies["csrftoken"].value

        trip_id = c1.post(
            "/api/v1/trips",
            data=json.dumps(
                {
                    "title": "Лондон",
                    "startDate": "2026-12-10",
                    "endDate": "2026-12-13",
                    "budgetKop": "10000000",
                }
            ),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf1,
            HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
        ).json()["id"]

        c1.post(
            f"/api/v1/trips/{trip_id}/places",
            data=json.dumps(
                {
                    "title": "Британский музей",
                    "date": "2026-12-10",
                    "startTime": "10:00",
                    "endTime": "12:00",
                    "timeZone": "Europe/London",
                }
            ),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf1,
            HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
        )
        c1.post(
            f"/api/v1/trips/{trip_id}/expenses",
            data=json.dumps(
                {"title": "Отель", "amountKop": "4500000", "category": "lodging"}
            ),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf1,
            HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
        )

        # Device 2 logs in independently and sees the same saved plan
        c2 = Client(enforce_csrf_checks=True)
        c2.get("/login/")
        c2.post(
            "/api/v1/auth/login",
            data=json.dumps({"email": "sync@example.com", "password": "password123"}),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=c2.cookies["csrftoken"].value,
        )
        detail = c2.get(f"/api/v1/trips/{trip_id}?viewerTz=Europe/Moscow")
        self.assertEqual(detail.status_code, 200)
        body = detail.json()
        self.assertEqual(body["title"], "Лондон")
        self.assertEqual(len(body["places"]), 1)
        self.assertEqual(len(body["expenses"]), 1)
        self.assertEqual(body["spentKop"], "4500000")
        self.assertEqual(body["remainingKop"], "5500000")

    def test_seed_demo_command_is_idempotent_and_creates_london_fixture(self):
        out = StringIO()
        call_command("seed_demo", password="demo_pass_123", stdout=out)
        call_command("seed_demo", password="demo_pass_123", stdout=out)

        traveler = User.objects.get(email="traveler@example.com")
        trip = Trip.objects.get(owner=traveler, title="Лондон")
        self.assertEqual(trip.budget_kop, 10_000_000)
        self.assertEqual(Place.objects.filter(trip=trip).count(), 3)
        self.assertEqual(Expense.objects.filter(trip=trip).count(), 3)
        self.assertTrue(User.objects.filter(email="other@example.com").exists())

from django.contrib.auth import get_user_model
from django.contrib.sessions.backends.db import SessionStore
from django.db import connection, models
from django.db.migrations.recorder import MigrationRecorder
from django.test import TestCase


class FoundationTests(TestCase):
    def test_project_uses_its_uuid_user_model(self):
        user_model = get_user_model()
        self.assertEqual(user_model._meta.label, "users.User")
        self.assertIsInstance(user_model._meta.pk, models.UUIDField)
        self.assertEqual(user_model.USERNAME_FIELD, "email")

    def test_first_user_migration_is_applied(self):
        applied = MigrationRecorder(connection).applied_migrations()
        self.assertIn(("users", "0001_initial"), applied)
        self.assertIn(("sessions", "0001_initial"), applied)

    def test_session_round_trips_on_postgresql_17(self):
        self.assertEqual(connection.vendor, "postgresql")
        self.assertEqual(connection.pg_version // 10000, 17)

        session = SessionStore()
        session["sentinel"] = "persisted"
        session.save()

        self.assertEqual(SessionStore(session.session_key).get("sentinel"), "persisted")

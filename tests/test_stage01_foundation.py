"""Stage 01 foundation tests for Mr.CODE Portal."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase


class FoundationTests(TestCase):
    """Verify Stage 01 project settings, custom User model, and health endpoint."""

    def test_custom_user_model_configured(self):
        self.assertEqual(settings.AUTH_USER_MODEL, "accounts.User")
        User = get_user_model()
        user = User.objects.create_user(
            username="stage1user",
            email="stage1@example.com",
            password="StrongPassword123!",
        )
        self.assertEqual(user.username, "stage1user")
        self.assertEqual(user.email, "stage1@example.com")
        self.assertFalse(user.is_email_verified)
        self.assertTrue(user.check_password("StrongPassword123!"))

    def test_user_email_uniqueness_enforced(self):
        User = get_user_model()
        User.objects.create_user(
            username="userone",
            email="duplicate@example.com",
            password="StrongPassword123!",
        )
        with self.assertRaises(IntegrityError):
            User.objects.create_user(
                username="usertwo",
                email="duplicate@example.com",
                password="StrongPassword123!",
            )

    def test_health_endpoint_returns_ok(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["service"], "mr-code-portal")
        self.assertEqual(payload["database"], "connected")

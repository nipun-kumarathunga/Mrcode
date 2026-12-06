"""Stage 03 tests for Professions, UserProfile, and UserInterest management."""

import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from apps.accounts.models import UserInterest, UserProfile
from apps.professions.models import Profession

User = get_user_model()


def _create_test_image(name: str = "avatar.png") -> SimpleUploadedFile:
    buf = io.BytesIO()
    img = Image.new("RGB", (32, 32), color=(15, 45, 95))
    img.save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type="image/png")


class ProfessionTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_initial_professions_seeded_and_listed(self):
        resp = self.client.get("/api/professions/")
        self.assertEqual(resp.status_code, 200)
        names = [item["name"] for item in resp.json()]
        self.assertEqual(
            names,
            [
                "Software Developer",
                "Healthcare Professional",
                "Business Owner",
                "Teacher / Educator",
                "University Student",
                "Other",
            ],
        )

    def test_inactive_professions_are_excluded_from_list(self):
        inactive = Profession.objects.create(
            name="Archived Role",
            slug="archived-role",
            is_active=False,
        )
        resp = self.client.get("/api/professions/")
        ids = [item["id"] for item in resp.json()]
        self.assertNotIn(inactive.id, ids)

    def test_seed_professions_command_is_idempotent(self):
        initial_count = Profession.objects.count()
        call_command("seed_professions", stdout=io.StringIO())
        self.assertEqual(Profession.objects.count(), initial_count)


class ProfileAndInterestTests(TestCase):
    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.client = APIClient()
        self.dev_profession = Profession.objects.get(slug="software-developer")
        self.health_profession = Profession.objects.get(slug="healthcare-professional")
        self.verified_user = User.objects.create_user(
            username="profile_user",
            email="profile@example.com",
            password="StrongPass!2027",
            is_email_verified=True,
        )
        self.unverified_user = User.objects.create_user(
            username="unverified_profile_user",
            email="unverified_profile@example.com",
            password="StrongPass!2027",
            is_email_verified=False,
        )

    def tearDown(self):
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def test_user_profile_auto_created_on_user_creation(self):
        self.assertTrue(UserProfile.objects.filter(user=self.verified_user).exists())

    def test_registration_accepts_optional_profession(self):
        resp = self.client.post(
            "/api/auth/register/",
            {
                "username": "reg_with_prof",
                "email": "regprof@example.com",
                "password": "StrongPass!2027",
                "confirm_password": "StrongPass!2027",
                "profession_id": self.dev_profession.id,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        self.assertFalse(resp.json()["user"]["needs_profile_completion"])
        created_user = User.objects.get(username="reg_with_prof")
        self.assertEqual(created_user.profile.profession, self.dev_profession)

    def test_profile_requires_authenticated_and_verified_user(self):
        anon = self.client.get("/api/profile/")
        self.assertEqual(anon.status_code, 401)

        self.client.force_authenticate(user=self.unverified_user)
        unverified_resp = self.client.get("/api/profile/")
        self.assertEqual(unverified_resp.status_code, 403)

    def test_get_and_patch_profile_profession_and_interests(self):
        self.client.force_authenticate(user=self.verified_user)

        initial = self.client.get("/api/profile/")
        self.assertEqual(initial.status_code, 200)
        self.assertEqual(initial.json()["username"], "profile_user")
        self.assertEqual(initial.json()["email"], "profile@example.com")
        self.assertTrue(initial.json()["is_email_verified"])
        self.assertTrue(initial.json()["needs_profile_completion"])
        self.assertIsNone(initial.json()["profession"])

        patched = self.client.patch(
            "/api/profile/",
            {
                "full_name": "Nipun Kumarathunga",
                "profession_id": self.dev_profession.id,
                "interests": ["AI Agents", "Django", "ai agents", "Cloud"],
            },
            format="json",
        )
        self.assertEqual(patched.status_code, 200)
        body = patched.json()
        self.assertEqual(body["full_name"], "Nipun Kumarathunga")
        self.assertEqual(body["profession"]["slug"], "software-developer")
        self.assertEqual(body["interests"], ["AI Agents", "Cloud", "Django"])
        self.assertFalse(body["needs_profile_completion"])

        # Updating profession and interests replaces old interest rows cleanly
        repatched = self.client.patch(
            "/api/profile/",
            {
                "profession_id": self.health_profession.id,
                "interests": "Health Informatics, Medical AI",
            },
            format="json",
        )
        self.assertEqual(repatched.status_code, 200)
        self.assertEqual(
            repatched.json()["profession"]["slug"], "healthcare-professional"
        )
        self.assertEqual(
            repatched.json()["interests"], ["Health Informatics", "Medical AI"]
        )
        self.assertEqual(
            UserInterest.objects.filter(profile=self.verified_user.profile).count(), 2
        )

    def test_patch_profile_rejects_invalid_or_inactive_profession(self):
        inactive = Profession.objects.create(
            name="Inactive", slug="inactive", is_active=False
        )
        self.client.force_authenticate(user=self.verified_user)
        resp = self.client.patch(
            "/api/profile/",
            {"profession_id": inactive.id},
            format="json",
        )
        self.assertEqual(resp.status_code, 400)

    def test_profile_picture_upload_and_removal(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.force_authenticate(user=self.verified_user)
            upload_resp = self.client.patch(
                "/api/profile/",
                {"profile_picture": _create_test_image()},
                format="multipart",
            )
            self.assertEqual(upload_resp.status_code, 200)
            self.assertIsNotNone(upload_resp.json()["profile_picture"])

            remove_resp = self.client.patch(
                "/api/profile/",
                {"remove_profile_picture": True},
                format="json",
            )
            self.assertEqual(remove_resp.status_code, 200)
            self.assertIsNone(remove_resp.json()["profile_picture"])

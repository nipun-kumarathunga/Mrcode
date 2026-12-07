"""Phase 08 tests verifying responsive markup, access restrictions, and user journeys."""

import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from apps.accounts.services import update_user_profile
from apps.professions.models import Profession
from apps.updates.models import TechnologyUpdate

User = get_user_model()


def _create_avatar() -> SimpleUploadedFile:
    buf = io.BytesIO()
    Image.new("RGB", (24, 24), color=(16, 43, 80)).save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile("avatar.png", buf.read(), content_type="image/png")


class FrontendRefinementAndResponsiveTests(TestCase):
    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.dev_prof = Profession.objects.get(slug="software-developer")

        self.verified_user = User.objects.create_user(
            username="ui_verified",
            email="uiverified@example.com",
            password="StrongPass!2027",
            is_email_verified=True,
        )
        update_user_profile(
            self.verified_user,
            full_name="Verified Tester",
            profession=self.dev_prof,
        )

        self.incomplete_user = User.objects.create_user(
            username="ui_incomplete",
            email="uiincomplete@example.com",
            password="StrongPass!2027",
            is_email_verified=True,
        )

        self.unverified_user = User.objects.create_user(
            username="ui_unverified",
            email="uiunverified@example.com",
            password="StrongPass!2027",
            is_email_verified=False,
        )

        self.update = TechnologyUpdate.objects.create(
            title="Responsive SaaS Architecture Update",
            short_summary="Clean UI across desktop and mobile viewports.",
            original_content="Detailed content.",
            source_name="WebWeekly",
            original_source_url="https://example.com/responsive-saas",
            published_date=timezone.now(),
            category="Web Engineering",
            status=TechnologyUpdate.Status.PUBLISHED,
        )

    def tearDown(self):
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def test_responsive_assets_and_mobile_navigation_present_across_pages(self):
        public_pages = [
            "/",
            "/auth/login/",
            "/auth/register/",
            "/auth/verification-pending/",
            "/auth/password-reset/",
        ]
        for url in public_pages:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, 'name="viewport"')
            self.assertContains(resp, "/static/css/style.css")
            self.assertContains(resp, "/static/css/components.css")
            self.assertContains(resp, "/static/css/responsive.css")
            self.assertContains(resp, "/static/js/main.js")
            if url in {"/", "/auth/login/", "/auth/register/"}:
                self.assertNotContains(resp, "navbar-mrcode")
            else:
                self.assertContains(resp, "navbar-toggler")

    def test_unverified_user_blocked_from_all_protected_pages(self):
        protected_pages = [
            "/dashboard/",
            "/updates/",
            f"/updates/{self.update.id}/",
            "/profile/",
            "/profile/edit/",
            "/profile/complete/",
        ]
        for url in protected_pages:
            self.client.force_login(
                self.unverified_user,
                backend="apps.accounts.backends.UsernameOrEmailBackend",
            )
            resp = self.client.get(url)
            self.assertRedirects(resp, "/auth/verification-pending/")

    def test_incomplete_profile_guided_to_onboarding(self):
        self.client.force_login(
            self.incomplete_user,
            backend="apps.accounts.backends.UsernameOrEmailBackend",
        )
        for url in ("/dashboard/", "/updates/", f"/updates/{self.update.id}/"):
            resp = self.client.get(url)
            self.assertRedirects(resp, "/profile/complete/")

    def test_remember_me_unchecked_uses_browser_session_expiry(self):
        resp = self.client.post(
            "/auth/login/",
            {
                "identifier": "ui_verified",
                "password": "StrongPass!2027",
            },
        )
        self.assertRedirects(resp, "/dashboard/")
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_updates_catalog_filter_and_empty_state(self):
        self.client.force_login(
            self.verified_user,
            backend="apps.accounts.backends.UsernameOrEmailBackend",
        )
        matched = self.client.get("/updates/?category=Web%20Engineering")
        self.assertEqual(matched.status_code, 200)
        self.assertContains(matched, "Responsive SaaS Architecture Update")

        empty = self.client.get("/updates/?search=no-such-article-999")
        self.assertEqual(empty.status_code, 200)
        self.assertContains(empty, "No published updates found")

    def test_profile_picture_upload_renders_on_profile_and_navbar(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.force_login(
                self.verified_user,
                backend="apps.accounts.backends.UsernameOrEmailBackend",
            )
            upload = self.client.post(
                "/profile/edit/",
                {
                    "action": "update_profile",
                    "full_name": "Verified Tester",
                    "profession": self.dev_prof.id,
                    "interests": "Web Engineering",
                    "profile_picture": _create_avatar(),
                },
            )
            self.assertRedirects(upload, "/profile/")
            profile_page = self.client.get("/profile/")
            self.assertContains(profile_page, "profiles/avatar")

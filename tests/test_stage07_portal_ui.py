"""Stage 07 end-to-end tests for the temporary Bootstrap 5 portal interface."""

import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.utils import timezone

from apps.accounts.services import update_user_profile
from apps.explanations.models import AIExplanation
from apps.professions.models import Profession
from apps.updates.models import TechnologyUpdate

User = get_user_model()


def _extract_path_from_mail(email_body: str, prefix: str) -> str:
    match = re.search(rf"https?://[^/\s]+({prefix}[^\s]+)", email_body)
    if not match:
        raise AssertionError(f"Could not find {prefix} path in:\n{email_body}")
    return match.group(1)


class PortalEndToEndJourneyTests(TestCase):
    def setUp(self):
        self.dev_prof = Profession.objects.get(slug="software-developer")
        self.health_prof = Profession.objects.get(slug="healthcare-professional")

        self.explained_update = TechnologyUpdate.objects.create(
            title="AI Testing Agents in Django",
            short_summary="Automated verification improves backend confidence.",
            original_content="Full technical writeup on automated CI verification.",
            source_name="Django Weekly",
            original_source_url="https://example.com/django-ai-testing",
            published_date=timezone.now(),
            category="Backend",
            status=TechnologyUpdate.Status.PUBLISHED,
        )
        self.other_only_update = TechnologyUpdate.objects.create(
            title="Clinical EHR Interoperability Standard",
            short_summary="FHIR updates streamline hospital data sharing.",
            original_content="Healthcare standards overview.",
            source_name="MedTech Journal",
            original_source_url="https://example.com/fhir-ehr",
            published_date=timezone.now(),
            category="Healthcare",
            status=TechnologyUpdate.Status.PUBLISHED,
        )
        self.draft_update = TechnologyUpdate.objects.create(
            title="Hidden Draft Article",
            short_summary="Draft only.",
            original_content="Should not render.",
            source_name="Internal",
            original_source_url="https://example.com/hidden-draft",
            category="Backend",
            status=TechnologyUpdate.Status.DRAFT,
        )

        AIExplanation.objects.create(
            technology_update=self.explained_update,
            profession=self.dev_prof,
            explanation_title="Developer Testing Workflow",
            explanation_content="Integrate automated test suites into pull request pipelines.",
        )
        AIExplanation.objects.create(
            technology_update=self.other_only_update,
            profession=self.health_prof,
            explanation_title="Hospital Exchange Impact",
            explanation_content="Clinicians gain faster lab record access across clinics.",
        )

    def test_landing_and_protected_route_redirects(self):
        landing = self.client.get("/")
        self.assertEqual(landing.status_code, 200)
        self.assertContains(landing, "Technology, Explained for Your World.")
        self.assertContains(landing, "Whole Technology, Here for You.")
        self.assertContains(landing, "heroTechWord")
        self.assertContains(landing, "techNetworkCanvas")
        self.assertContains(landing, "mr-code-character.png")
        self.assertContains(landing, "/static/js/landing.js")
        self.assertContains(landing, 'id="loginModal"')
        self.assertContains(landing, 'id="registerModal"')
        self.assertContains(landing, "Software Developer")
        self.assertContains(landing, "Healthcare Professional")
        self.assertContains(landing, "/auth/register/")
        self.assertContains(landing, "/auth/login/")

        for protected in ("/dashboard/", "/profile/", "/profile/complete/", f"/updates/{self.explained_update.id}/"):
            resp = self.client.get(protected)
            self.assertEqual(resp.status_code, 302)
            self.assertIn("/auth/login/", resp["Location"])

    def test_full_registration_verification_onboarding_dashboard_detail_and_reaction_journey(self):
        # 1. Registration requires terms acknowledgement
        missing_terms = self.client.post(
            "/auth/register/",
            {
                "username": "portal_user",
                "email": "portaluser@example.com",
                "password": "StrongPortalPass!2027",
                "confirm_password": "StrongPortalPass!2027",
            },
        )
        self.assertEqual(missing_terms.status_code, 200)
        self.assertContains(missing_terms, "Please acknowledge the terms to register.")

        # Register with terms acknowledged
        reg_resp = self.client.post(
            "/auth/register/",
            {
                "username": "portal_user",
                "email": "portaluser@example.com",
                "password": "StrongPortalPass!2027",
                "confirm_password": "StrongPortalPass!2027",
                "accept_terms": "on",
            },
        )
        self.assertRedirects(reg_resp, "/auth/verification-pending/")
        self.assertEqual(len(mail.outbox), 1)

        # 2. Unverified login is blocked and routed to verification pending
        unverified_login = self.client.post(
            "/auth/login/",
            {
                "identifier": "portal_user",
                "password": "StrongPortalPass!2027",
            },
        )
        self.assertRedirects(unverified_login, "/auth/verification-pending/")

        # 3. Resend verification email
        resend_resp = self.client.post(
            "/auth/verification-pending/",
            {"email": "portaluser@example.com"},
        )
        self.assertRedirects(resend_resp, "/auth/verification-pending/")
        self.assertEqual(len(mail.outbox), 2)

        # 4. Visit verification link -> success page, second visit -> failure page
        verify_path = _extract_path_from_mail(mail.outbox[1].body, "/auth/verify-email/")
        verify_ok = self.client.get(verify_path)
        self.assertEqual(verify_ok.status_code, 200)
        self.assertContains(verify_ok, "Verification Successful")

        verify_again = self.client.get(verify_path)
        self.assertEqual(verify_again.status_code, 200)
        self.assertContains(verify_again, "Invalid or Expired Link")

        # 5. Login with email -> redirected to profile completion
        login_resp = self.client.post(
            "/auth/login/",
            {
                "identifier": "portaluser@example.com",
                "password": "StrongPortalPass!2027",
            },
        )
        self.assertRedirects(login_resp, "/profile/complete/")

        # 6. Complete profile via onboarding page -> redirected to dashboard
        onboarding_page = self.client.get("/profile/complete/")
        self.assertEqual(onboarding_page.status_code, 200)
        self.assertContains(onboarding_page, "Tailor Mr.CODE to Your Profession")
        self.assertContains(onboarding_page, "Software Developer")

        complete_resp = self.client.post(
            "/profile/complete/",
            {
                "full_name": "Sharuk Presenter",
                "profession": self.dev_prof.id,
                "interests": "Backend, AI Agents",
            },
        )
        self.assertRedirects(complete_resp, "/dashboard/")

        # 7. Dashboard shows greeting, featured update, profession, and empty state on miss
        dash = self.client.get("/dashboard/")
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, "Sharuk Presenter")
        self.assertContains(dash, "Featured Update")
        self.assertContains(dash, "Software Developer")
        self.assertContains(dash, "Developer Testing Workflow")
        self.assertContains(dash, "Clinical EHR Interoperability Standard")
        self.assertNotContains(dash, "Clinicians gain faster lab record access")
        self.assertNotContains(dash, "Hidden Draft Article")

        empty_dash = self.client.get("/dashboard/?search=nonexistent-keyword-xyz")
        self.assertEqual(empty_dash.status_code, 200)
        self.assertContains(empty_dash, "No updates match your filters")

        updates_list = self.client.get("/updates/")
        self.assertEqual(updates_list.status_code, 200)
        self.assertContains(updates_list, "All Technology Updates")
        self.assertContains(updates_list, "AI Testing Agents in Django")

        # 8. Update detail page and Fire reaction toggle (form + AJAX API)
        detail_url = f"/updates/{self.explained_update.id}/"
        detail = self.client.get(detail_url)
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "1. General Technology Summary")
        self.assertContains(detail, "2. Why This Matters for You")
        self.assertContains(detail, "Full technical writeup on automated CI verification.")
        self.assertContains(detail, "Developer Testing Workflow")
        self.assertContains(detail, "https://example.com/django-ai-testing")
        self.assertContains(detail, '<span class="js-fire-count">0</span>')

        # Missing profession explanation shows notice without leaking another profession's
        missing_detail = self.client.get(f"/updates/{self.other_only_update.id}/")
        self.assertEqual(missing_detail.status_code, 200)
        self.assertContains(missing_detail, "Personalized explanation not available yet")
        self.assertNotContains(missing_detail, "Clinicians gain faster lab record access")

        react_on = self.client.post(
            f"/updates/{self.explained_update.id}/react/",
            {"next": detail_url},
        )
        self.assertRedirects(react_on, detail_url)
        self.assertContains(
            self.client.get(detail_url), '<span class="js-fire-count">1</span>'
        )

        # AJAX DELETE via session-authenticated API endpoint
        ajax_off = self.client.delete(f"/api/updates/{self.explained_update.id}/react/")
        self.assertEqual(ajax_off.status_code, 200)
        self.assertEqual(ajax_off.json()["fire_count"], 0)
        self.assertFalse(ajax_off.json()["user_has_reacted"])

        # AJAX POST via session-authenticated API endpoint and toggle off
        ajax_on = self.client.post(f"/api/updates/{self.explained_update.id}/react/")
        self.assertEqual(ajax_on.status_code, 201)
        self.assertEqual(ajax_on.json()["fire_count"], 1)
        self.assertTrue(ajax_on.json()["user_has_reacted"])

        react_off = self.client.post(
            f"/updates/{self.explained_update.id}/react/",
            {"next": detail_url},
        )
        self.assertRedirects(react_off, detail_url)
        self.assertContains(
            self.client.get(detail_url), '<span class="js-fire-count">0</span>'
        )

        # Draft update returns 404
        self.assertEqual(self.client.get(f"/updates/{self.draft_update.id}/").status_code, 404)

        # 9. Profile view, edit profile, password change & logout
        profile_view_page = self.client.get("/profile/")
        self.assertEqual(profile_view_page.status_code, 200)
        self.assertContains(profile_view_page, "Sharuk Presenter")
        self.assertContains(profile_view_page, "/profile/edit/")

        edit_page = self.client.get("/profile/edit/")
        self.assertEqual(edit_page.status_code, 200)

        profile_update = self.client.post(
            "/profile/edit/",
            {
                "action": "update_profile",
                "full_name": "Sharuk Updated",
                "profession": self.health_prof.id,
                "interests": "Health AI",
            },
        )
        self.assertRedirects(profile_update, "/profile/")
        profile_page = self.client.get("/profile/")
        self.assertContains(profile_page, "Sharuk Updated")
        self.assertContains(profile_page, "Healthcare Professional")
        self.assertContains(profile_page, "Health AI")

        pw_change = self.client.post(
            "/profile/edit/",
            {
                "action": "change_password",
                "current_password": "StrongPortalPass!2027",
                "new_password": "BrandNewPass!2027",
                "confirm_password": "BrandNewPass!2027",
            },
        )
        self.assertRedirects(pw_change, "/profile/edit/")

        logout_resp = self.client.post("/auth/logout/")
        self.assertRedirects(logout_resp, "/")

    def test_portal_password_reset_flow(self):
        user = User.objects.create_user(
            username="reset_portal_user",
            email="resetportal@example.com",
            password="OldPortalPass!2027",
            is_email_verified=True,
        )
        update_user_profile(user, full_name="Reset User", profession=self.dev_prof)

        req_resp = self.client.post(
            "/auth/password-reset/",
            {"email": "resetportal@example.com"},
        )
        self.assertRedirects(req_resp, "/auth/password-reset/")
        self.assertEqual(len(mail.outbox), 1)

        confirm_path = _extract_path_from_mail(
            mail.outbox[0].body, "/auth/password-reset/confirm/"
        )
        confirm_page = self.client.get(confirm_path)
        self.assertEqual(confirm_page.status_code, 200)

        confirm_post = self.client.post(
            confirm_path,
            {
                "new_password": "RecoveredPass!2027",
                "confirm_password": "RecoveredPass!2027",
            },
        )
        self.assertRedirects(confirm_post, "/auth/password-reset/done/")
        done_page = self.client.get("/auth/password-reset/done/")
        self.assertEqual(done_page.status_code, 200)
        self.assertContains(done_page, "Password Reset Successful")

        login_ok = self.client.post(
            "/auth/login/",
            {
                "identifier": "reset_portal_user",
                "password": "RecoveredPass!2027",
                "remember_me": "on",
            },
        )
        self.assertRedirects(login_ok, "/dashboard/")
        self.assertFalse(self.client.session.get_expire_at_browser_close())

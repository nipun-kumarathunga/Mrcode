"""Stage 02 authentication, email verification, JWT, password, and Google OAuth tests."""

import re
from unittest.mock import patch

from allauth.account.models import EmailAddress
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.models import SocialAccount, SocialApp, SocialLogin
from django.contrib.auth import get_user_model
from django.contrib.messages.storage.fallback import FallbackStorage
from django.contrib.sessions.middleware import SessionMiddleware
from django.core import mail
from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.adapters import CustomAccountAdapter, CustomSocialAccountAdapter

User = get_user_model()


def _extract_uid_and_token(email_body: str, route_segment: str) -> tuple[str, str]:
    pattern = rf"/{route_segment}/([^/]+)/([^/\s]+)/"
    match = re.search(pattern, email_body)
    if not match:
        raise AssertionError(f"Could not find {route_segment} link in:\n{email_body}")
    return match.group(1), match.group(2)


def _attach_session_and_messages(request):
    SessionMiddleware(lambda req: None).process_request(request)
    request.session.save()
    request._messages = FallbackStorage(request)
    return request


class RegistrationAndVerificationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_traditional_registration_sends_verification_and_hashes_password(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "username": "nipun_dev",
                "email": "Nipun@Example.com",
                "password": "StrongPass!2027",
                "confirm_password": "StrongPass!2027",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["user"]["username"], "nipun_dev")
        self.assertEqual(data["user"]["email"], "nipun@example.com")
        self.assertFalse(data["user"]["is_email_verified"])
        self.assertNotIn("password", data["user"])

        user = User.objects.get(username="nipun_dev")
        self.assertNotEqual(user.password, "StrongPass!2027")
        self.assertTrue(user.check_password("StrongPass!2027"))
        self.assertFalse(user.is_email_verified)
        self.assertTrue(
            EmailAddress.objects.filter(
                user=user, email="nipun@example.com", verified=False
            ).exists()
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/auth/verify-email/", mail.outbox[0].body)

    def test_registration_rejects_duplicate_username_and_email(self):
        User.objects.create_user(
            username="existinguser",
            email="existing@example.com",
            password="StrongPass!2027",
        )

        dup_username = self.client.post(
            "/api/auth/register/",
            {
                "username": "ExistingUser",
                "email": "fresh@example.com",
                "password": "StrongPass!2027",
                "confirm_password": "StrongPass!2027",
            },
            format="json",
        )
        self.assertEqual(dup_username.status_code, 400)
        self.assertIn("username", dup_username.json())

        dup_email = self.client.post(
            "/api/auth/register/",
            {
                "username": "freshuser",
                "email": "EXISTING@example.com",
                "password": "StrongPass!2027",
                "confirm_password": "StrongPass!2027",
            },
            format="json",
        )
        self.assertEqual(dup_email.status_code, 400)
        self.assertIn("email", dup_email.json())

    def test_registration_validates_passwords_and_matching_confirmation(self):
        mismatch = self.client.post(
            "/api/auth/register/",
            {
                "username": "user1",
                "email": "user1@example.com",
                "password": "StrongPass!2027",
                "confirm_password": "DifferentPass!2027",
            },
            format="json",
        )
        self.assertEqual(mismatch.status_code, 400)
        self.assertIn("confirm_password", mismatch.json())

        weak = self.client.post(
            "/api/auth/register/",
            {
                "username": "user1",
                "email": "user1@example.com",
                "password": "password123",
                "confirm_password": "password123",
            },
            format="json",
        )
        self.assertEqual(weak.status_code, 400)
        self.assertIn("password", weak.json())

    def test_email_verification_single_use_and_resend(self):
        self.client.post(
            "/api/auth/register/",
            {
                "username": "verifyuser",
                "email": "verify@example.com",
                "password": "StrongPass!2027",
                "confirm_password": "StrongPass!2027",
            },
            format="json",
        )
        self.assertEqual(len(mail.outbox), 1)

        resend = self.client.post(
            "/api/auth/email/resend-verification/",
            {"email": "verify@example.com"},
            format="json",
        )
        self.assertEqual(resend.status_code, 200)
        self.assertEqual(len(mail.outbox), 2)

        uid, token = _extract_uid_and_token(mail.outbox[1].body, "verify-email")

        # Invalid token fails
        bad_verify = self.client.post(
            "/api/auth/email/verify/",
            {"uid": uid, "token": "bad-token"},
            format="json",
        )
        self.assertEqual(bad_verify.status_code, 400)

        # Valid verification succeeds
        verify_ok = self.client.post(
            "/api/auth/email/verify/",
            {"uid": uid, "token": token},
            format="json",
        )
        self.assertEqual(verify_ok.status_code, 200)
        self.assertTrue(verify_ok.json()["verified"])

        user = User.objects.get(username="verifyuser")
        self.assertTrue(user.is_email_verified)
        self.assertTrue(
            EmailAddress.objects.get(user=user, email="verify@example.com").verified
        )

        # Reusing the same token is rejected
        reuse = self.client.post(
            "/api/auth/email/verify/",
            {"uid": uid, "token": token},
            format="json",
        )
        self.assertEqual(reuse.status_code, 400)

    def test_unverified_user_cannot_login_or_access_protected_endpoints(self):
        unverified = User.objects.create_user(
            username="unverified_user",
            email="unverified@example.com",
            password="StrongPass!2027",
            is_email_verified=False,
        )

        login_resp = self.client.post(
            "/api/auth/login/",
            {"identifier": "unverified_user", "password": "StrongPass!2027"},
            format="json",
        )
        self.assertEqual(login_resp.status_code, 403)
        self.assertEqual(login_resp.json()["code"], "email_not_verified")

        # Even if authenticated directly, IsVerifiedUser blocks protected endpoints
        self.client.force_authenticate(user=unverified)
        me_resp = self.client.get("/api/auth/me/")
        self.assertEqual(me_resp.status_code, 403)


class LoginJwtAndPasswordTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="verified_dev",
            email="verified@example.com",
            password="StrongPass!2027",
            is_email_verified=True,
        )

    def test_login_with_username_and_email_issues_jwt_and_allows_me(self):
        by_username = self.client.post(
            "/api/auth/login/",
            {"identifier": "verified_dev", "password": "StrongPass!2027"},
            format="json",
        )
        self.assertEqual(by_username.status_code, 200)
        self.assertIn("access", by_username.json())
        self.assertIn("refresh", by_username.json())

        by_email = self.client.post(
            "/api/auth/login/",
            {"identifier": "VERIFIED@EXAMPLE.COM", "password": "StrongPass!2027"},
            format="json",
        )
        self.assertEqual(by_email.status_code, 200)
        access = by_email.json()["access"]
        refresh = by_email.json()["refresh"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["username"], "verified_dev")

        # Refresh token
        refreshed = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(refreshed.status_code, 200)
        new_refresh = refreshed.json()["refresh"]

        # Logout blacklists refresh token
        logout_resp = self.client.post(
            "/api/auth/logout/",
            {"refresh": new_refresh},
            format="json",
        )
        self.assertEqual(logout_resp.status_code, 200)

        reuse_refresh = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": new_refresh},
            format="json",
        )
        self.assertEqual(reuse_refresh.status_code, 401)

    def test_login_rejects_invalid_credentials(self):
        resp = self.client.post(
            "/api/auth/login/",
            {"identifier": "verified_dev", "password": "WrongPassword!"},
            format="json",
        )
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.json()["code"], "invalid_credentials")

    def test_login_rate_limiting(self):
        from apps.accounts.throttles import LoginRateThrottle

        cache.clear()
        with patch.dict(LoginRateThrottle.THROTTLE_RATES, {"login": "2/minute"}):
            for _ in range(2):
                resp = self.client.post(
                    "/api/auth/login/",
                    {"identifier": "verified_dev", "password": "WrongPassword!"},
                    format="json",
                )
                self.assertEqual(resp.status_code, 401)

            throttled = self.client.post(
                "/api/auth/login/",
                {"identifier": "verified_dev", "password": "WrongPassword!"},
                format="json",
            )
            self.assertEqual(throttled.status_code, 429)

    def test_password_reset_and_change_flows(self):
        # Reset request for unknown email does not leak or send mail
        unknown_reset = self.client.post(
            "/api/auth/password/reset/",
            {"email": "nobody@example.com"},
            format="json",
        )
        self.assertEqual(unknown_reset.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

        # Reset request for existing user sends mail
        reset_req = self.client.post(
            "/api/auth/password/reset/",
            {"email": "verified@example.com"},
            format="json",
        )
        self.assertEqual(reset_req.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        uid, token = _extract_uid_and_token(mail.outbox[0].body, "confirm")

        confirm = self.client.post(
            "/api/auth/password/reset/confirm/",
            {
                "uid": uid,
                "token": token,
                "new_password": "NewStrongPass!2027",
                "confirm_password": "NewStrongPass!2027",
            },
            format="json",
        )
        self.assertEqual(confirm.status_code, 200)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPass!2027"))

        # Reusing reset token fails
        reuse = self.client.post(
            "/api/auth/password/reset/confirm/",
            {
                "uid": uid,
                "token": token,
                "new_password": "AnotherPass!2027",
                "confirm_password": "AnotherPass!2027",
            },
            format="json",
        )
        self.assertEqual(reuse.status_code, 400)

        # Authenticated password change
        self.client.force_authenticate(user=self.user)
        wrong_current = self.client.post(
            "/api/auth/password/change/",
            {
                "current_password": "WrongOldPassword!",
                "new_password": "FinalStrongPass!2027",
                "confirm_password": "FinalStrongPass!2027",
            },
            format="json",
        )
        self.assertEqual(wrong_current.status_code, 400)

        change_ok = self.client.post(
            "/api/auth/password/change/",
            {
                "current_password": "NewStrongPass!2027",
                "new_password": "FinalStrongPass!2027",
                "confirm_password": "FinalStrongPass!2027",
            },
            format="json",
        )
        self.assertEqual(change_ok.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("FinalStrongPass!2027"))


class GoogleOAuthBehaviorTests(TestCase):
    def setUp(self):
        cache.clear()
        self.factory = RequestFactory()
        self.client = APIClient()
        self.social_adapter = CustomSocialAccountAdapter()
        self.account_adapter = CustomAccountAdapter()

    @override_settings(GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="")
    def test_google_config_endpoint_when_unconfigured(self):
        resp = self.client.get("/api/auth/google/config/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            resp.json(),
            {"configured": False, "login_url": "/accounts/google/login/"},
        )

    @override_settings(
        GOOGLE_CLIENT_ID="test-client-id",
        GOOGLE_CLIENT_SECRET="test-client-secret",
    )
    def test_google_config_endpoint_when_configured_does_not_leak_secret(self):
        resp = self.client.get("/api/auth/google/config/")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["configured"])
        self.assertNotIn("test-client-secret", str(body))
        self.assertNotIn("test-client-id", str(body))

    def _build_google_sociallogin(self, *, email: str, email_verified: bool, uid: str):
        user = User(
            email=email,
            first_name="Google",
            last_name="User",
        )
        account = SocialAccount(
            provider="google",
            uid=uid,
            extra_data={"email": email, "email_verified": email_verified},
        )
        email_addr = EmailAddress(email=email, verified=email_verified, primary=True)
        sociallogin = SocialLogin(
            user=user,
            account=account,
            email_addresses=[email_addr],
        )
        sociallogin.state = {"process": "login"}
        return sociallogin

    def test_google_signup_with_verified_email_skips_extra_verification(self):
        request = _attach_session_and_messages(self.factory.get("/accounts/google/login/callback/"))
        sociallogin = self._build_google_sociallogin(
            email="google.verified@example.com",
            email_verified=True,
            uid="google-uid-123",
        )

        user = self.social_adapter.save_user(request, sociallogin)
        self.assertTrue(user.is_email_verified)
        self.assertFalse(user.has_usable_password())
        self.assertTrue(
            EmailAddress.objects.get(
                user=user, email="google.verified@example.com"
            ).verified
        )

        # Redirect to profile completion when user profile is incomplete
        request.user = user
        self.assertEqual(
            self.account_adapter.get_login_redirect_url(request),
            "/profile/complete/",
        )

    def test_google_signup_with_unverified_email_requires_verification(self):
        request = _attach_session_and_messages(self.factory.get("/accounts/google/login/callback/"))
        sociallogin = self._build_google_sociallogin(
            email="google.unverified@example.com",
            email_verified=False,
            uid="google-uid-456",
        )

        user = self.social_adapter.save_user(request, sociallogin)
        self.assertFalse(user.is_email_verified)
        self.assertFalse(
            EmailAddress.objects.get(
                user=user, email="google.unverified@example.com"
            ).verified
        )

    def test_google_prevents_unsafe_auto_linking_for_existing_email(self):
        User.objects.create_user(
            username="local_owner",
            email="shared@example.com",
            password="StrongPass!2027",
            is_email_verified=True,
        )
        request = _attach_session_and_messages(self.factory.get("/accounts/google/login/callback/"))
        sociallogin = self._build_google_sociallogin(
            email="shared@example.com",
            email_verified=True,
            uid="google-uid-789",
        )

        with self.assertRaises(ImmediateHttpResponse) as ctx:
            self.social_adapter.pre_social_login(request, sociallogin)

        self.assertEqual(ctx.exception.response.status_code, 302)
        self.assertIn("/auth/login/?error=account_exists_email", ctx.exception.response["Location"])
        self.assertFalse(SocialAccount.objects.filter(uid="google-uid-789").exists())

    def test_allauth_google_login_route_renders_when_app_configured(self):
        app = SocialApp.objects.create(
            provider="google",
            name="Google",
            client_id="dummy-client-id",
            secret="dummy-secret",
        )
        app.sites.add(1)
        response = self.client.get("/accounts/google/login/")
        self.assertEqual(response.status_code, 200)

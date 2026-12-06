"""Django Allauth adapters enforcing Google OAuth and profile-completion rules."""

from __future__ import annotations

from urllib.parse import urlencode

from allauth.account.adapter import DefaultAccountAdapter
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.shortcuts import redirect

from .services import (
    needs_profile_completion,
    normalize_email,
    sync_google_email_verification,
)

User = get_user_model()


class CustomAccountAdapter(DefaultAccountAdapter):
    """Redirect users based on profile completion after login/signup."""

    def get_login_redirect_url(self, request):
        if needs_profile_completion(request.user):
            return "/profile/complete/"
        return "/dashboard/"

    def get_signup_redirect_url(self, request):
        if needs_profile_completion(request.user):
            return "/profile/complete/"
        return "/dashboard/"


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    """
    Enforce safe Google OAuth sign-in:
    - Never auto-link a social login to an existing unlinked account with the same email.
    - Respect Google's explicit `email_verified` claim instead of assuming verification.
    """

    @staticmethod
    def _extract_email(sociallogin) -> str:
        email = getattr(sociallogin.user, "email", "") or ""
        if not email and sociallogin.email_addresses:
            email = sociallogin.email_addresses[0].email
        return normalize_email(email)

    @staticmethod
    def _is_google_email_verified(sociallogin, email: str) -> bool:
        extra_data = getattr(sociallogin.account, "extra_data", {}) or {}
        if "email_verified" in extra_data:
            return bool(extra_data.get("email_verified"))
        if "verified_email" in extra_data:
            return bool(extra_data.get("verified_email"))
        for addr in sociallogin.email_addresses:
            if normalize_email(addr.email) == email and addr.verified:
                return True
        return False

    def is_email_verified(self, provider, email) -> bool:
        """
        Require explicit verification metadata rather than blindly assuming
        every social provider email is verified.
        """
        return False

    def pre_social_login(self, request, sociallogin):
        email = self._extract_email(sociallogin)
        if not email:
            return

        google_verified = self._is_google_email_verified(sociallogin, email)

        if sociallogin.is_existing:
            if google_verified and not sociallogin.user.is_email_verified:
                sync_google_email_verification(sociallogin.user, email_verified=True)
            return

        # Allow explicit social-account connection only when that exact user is already logged in
        process = sociallogin.state.get("process")
        if process == "connect" and request.user.is_authenticated:
            return

        # Prevent unsafe automatic account linking if an account already exists with this email
        existing_user = User.objects.filter(email__iexact=email).first()
        if existing_user is not None:
            messages.error(
                request,
                (
                    "An account with this email already exists. For your security, "
                    "please sign in with your password instead of automatic Google linking."
                ),
            )
            query = urlencode({"error": "account_exists_email"})
            raise ImmediateHttpResponse(redirect(f"/auth/login/?{query}"))

    def save_user(self, request, sociallogin, form=None):
        email = self._extract_email(sociallogin)
        google_verified = self._is_google_email_verified(sociallogin, email)

        sociallogin.user.email = email
        sociallogin.user.is_email_verified = google_verified
        for addr in sociallogin.email_addresses:
            if normalize_email(addr.email) == email:
                addr.verified = google_verified

        user = super().save_user(request, sociallogin, form=form)
        sync_google_email_verification(user, email_verified=google_verified)
        return user

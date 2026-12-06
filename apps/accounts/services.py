"""
Business logic services for accounts, authentication, verification, and passwords.
Shared by REST API views and temporary portal template views.
"""

from __future__ import annotations

import logging

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from rest_framework_simplejwt.tokens import RefreshToken

from .tokens import decode_uid, encode_uid, email_verification_token_generator

logger = logging.getLogger(__name__)
User = get_user_model()


def normalize_email(email: str) -> str:
    """Normalize an email address to trimmed lowercase."""
    return email.strip().lower()


def needs_profile_completion(user: User) -> bool:
    """
    Determine whether an authenticated user still needs to complete their profile.
    Stage 03 connects UserProfile and Profession here.
    """
    if not user or not user.is_authenticated:
        return False
    profile = getattr(user, "profile", None)
    if profile is None:
        return True
    return not bool(getattr(profile, "profession_id", None))


def _build_frontend_or_request_url(path: str, request=None) -> str:
    """Build an absolute URL using the incoming request or FRONTEND_URL fallback."""
    if request is not None:
        return request.build_absolute_uri(path)
    base_url = getattr(settings, "FRONTEND_URL", "http://localhost:8000").rstrip("/")
    return f"{base_url}{path}"


def build_verification_url(user: User, request=None) -> str:
    """Generate a single-use email verification link for the user."""
    uid = encode_uid(user.pk)
    token = email_verification_token_generator.make_token(user)
    return _build_frontend_or_request_url(
        f"/auth/verify-email/{uid}/{token}/", request=request
    )


def build_password_reset_url(user: User, request=None) -> str:
    """Generate a single-use password reset confirmation link for the user."""
    uid = encode_uid(user.pk)
    token = default_token_generator.make_token(user)
    return _build_frontend_or_request_url(
        f"/auth/password-reset/confirm/{uid}/{token}/", request=request
    )


def send_verification_email(user: User, request=None) -> None:
    """Send an email verification link to the user."""
    verification_url = build_verification_url(user, request=request)
    subject = "Verify your Mr.CODE Portal email address"
    message = (
        f"Hi {user.username},\n\n"
        "Welcome to Mr.CODE Portal! Please verify your email address by visiting the link below:\n\n"
        f"{verification_url}\n\n"
        "If you did not create an account, you can safely ignore this email.\n"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


@transaction.atomic
def register_user(
    *,
    username: str,
    email: str,
    password: str,
    profession=None,
    request=None,
) -> User:
    """Create an unverified user, sync Allauth EmailAddress, and send verification email."""
    clean_username = username.strip()
    clean_email = normalize_email(email)

    user = User.objects.create_user(
        username=clean_username,
        email=clean_email,
        password=password,
        is_email_verified=False,
    )
    if profession is not None:
        profile = get_or_create_user_profile(user)
        profile.profession = profession
        profile.save(update_fields=["profession", "updated_at"])
        user.profile = profile

    EmailAddress.objects.update_or_create(
        user=user,
        email=clean_email,
        defaults={"verified": False, "primary": True},
    )
    send_verification_email(user, request=request)
    return user


def verify_email_token(*, uidb64: str, token: str) -> tuple[bool, str, User | None]:
    """Verify a user's email using uidb64 + signed token."""
    user_id = decode_uid(uidb64)
    if not user_id:
        return False, "Invalid email verification link.", None

    user = User.objects.filter(pk=user_id, is_active=True).first()
    if user is None:
        return False, "Invalid email verification link.", None

    if not email_verification_token_generator.check_token(user, token):
        return False, "Verification link is invalid or has expired.", None

    with transaction.atomic():
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified", "updated_at"])
        EmailAddress.objects.update_or_create(
            user=user,
            email=user.email,
            defaults={"verified": True, "primary": True},
        )

    return True, "Your email address has been verified successfully.", user


def resend_verification_email(*, email: str, request=None) -> str:
    """
    Resend a verification email if an active, unverified account matches.
    Always returns a non-enumerating confirmation message.
    """
    clean_email = normalize_email(email)
    user = User.objects.filter(email__iexact=clean_email, is_active=True).first()
    if user is not None and not user.is_email_verified:
        send_verification_email(user, request=request)
    return "If an unverified account matches that email, a verification link has been sent."


def authenticate_credentials(
    *, identifier: str, password: str, request=None
) -> tuple[User | None, str | None, str | None]:
    """
    Authenticate a user via username or email and enforce email verification.
    Returns (user, error_message, error_code).
    """
    user = authenticate(request=request, username=identifier.strip(), password=password)
    if user is None:
        return None, "Invalid username/email or password.", "invalid_credentials"

    if not user.is_email_verified:
        return (
            user,
            "Please verify your email address before logging in.",
            "email_not_verified",
        )

    return user, None, None


def issue_jwt_for_user(user: User) -> dict[str, str]:
    """Issue a Simple JWT refresh + access token pair for an authenticated user."""
    refresh = RefreshToken.for_user(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


def blacklist_refresh_token(refresh_token: str) -> None:
    """Blacklist a refresh token on logout."""
    token = RefreshToken(refresh_token)
    token.blacklist()


def send_password_reset_email(*, email: str, request=None) -> str:
    """
    Send a password reset link if an active user with the given email exists.
    Always returns a non-enumerating confirmation message.
    """
    clean_email = normalize_email(email)
    user = User.objects.filter(email__iexact=clean_email, is_active=True).first()
    if user is not None:
        reset_url = build_password_reset_url(user, request=request)
        subject = "Reset your Mr.CODE Portal password"
        message = (
            f"Hi {user.username},\n\n"
            "We received a request to reset your Mr.CODE Portal password. "
            "Use the link below to set a new password:\n\n"
            f"{reset_url}\n\n"
            "If you did not request a password reset, you can ignore this email.\n"
        )
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    return "If an account with that email exists, a password reset link has been sent."


def confirm_password_reset(
    *, uidb64: str, token: str, new_password: str
) -> tuple[bool, str]:
    """Validate reset token and new password, then update the user's password."""
    user_id = decode_uid(uidb64)
    if not user_id:
        return False, "Invalid password reset link."

    user = User.objects.filter(pk=user_id, is_active=True).first()
    if user is None or not default_token_generator.check_token(user, token):
        return False, "Password reset link is invalid or has expired."

    validate_password(new_password, user=user)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])
    return True, "Your password has been reset successfully."


def change_user_password(*, user: User, current_password: str, new_password: str) -> None:
    """Change password for an authenticated user after verifying current password."""
    if not user.has_usable_password():
        raise DjangoValidationError(
            "This account does not have a local password yet. Use password reset to set one."
        )
    if not user.check_password(current_password):
        raise DjangoValidationError("Current password is incorrect.")
    validate_password(new_password, user=user)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])


def sync_google_email_verification(user: User, *, email_verified: bool) -> None:
    """Sync verified email status from Google OAuth to User and EmailAddress."""
    clean_email = normalize_email(user.email)
    if user.is_email_verified != email_verified:
        user.is_email_verified = email_verified
        user.save(update_fields=["is_email_verified", "updated_at"])
    EmailAddress.objects.update_or_create(
        user=user,
        email=clean_email,
        defaults={"verified": email_verified, "primary": True},
    )


_UNSET = object()


def get_or_create_user_profile(user: User):
    """Fetch or lazily create UserProfile with prefetched profession & interests."""
    from .models import UserProfile

    profile, _ = UserProfile.objects.get_or_create(
        user=user,
        defaults={"full_name": f"{user.first_name} {user.last_name}".strip()},
    )
    return (
        UserProfile.objects.select_related("user", "profession")
        .prefetch_related("interests")
        .get(pk=profile.pk)
    )


def normalize_interest_names(raw_interests: list[str] | str) -> list[str]:
    """Normalize interest strings into a deduplicated list preserving order."""
    if isinstance(raw_interests, str):
        items = [part.strip() for part in raw_interests.split(",")]
    else:
        items = [str(part).strip() for part in raw_interests]

    seen: set[str] = set()
    cleaned: list[str] = []
    for item in items:
        if not item:
            continue
        key = item.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(item[:80])
    return cleaned


@transaction.atomic
def update_user_profile(
    user: User,
    *,
    full_name=_UNSET,
    profession=_UNSET,
    interests=_UNSET,
    profile_picture=_UNSET,
    remove_profile_picture: bool = False,
):
    """Update a user's profile attributes, profession, avatar, and normalized interests."""
    from .models import UserInterest

    profile = get_or_create_user_profile(user)
    update_fields: list[str] = []

    if full_name is not _UNSET:
        profile.full_name = (full_name or "").strip()
        update_fields.append("full_name")

    if profession is not _UNSET:
        profile.profession = profession
        update_fields.append("profession")

    if remove_profile_picture and profile.profile_picture:
        profile.profile_picture.delete(save=False)
        profile.profile_picture = None
        update_fields.append("profile_picture")
    elif profile_picture is not _UNSET and profile_picture is not None:
        if profile.profile_picture:
            profile.profile_picture.delete(save=False)
        profile.profile_picture = profile_picture
        update_fields.append("profile_picture")

    if update_fields:
        update_fields.append("updated_at")
        profile.save(update_fields=update_fields)

    if interests is not _UNSET:
        cleaned_names = normalize_interest_names(interests or [])
        profile.interests.all().delete()
        UserInterest.objects.bulk_create(
            [UserInterest(profile=profile, name=name) for name in cleaned_names]
        )

    refreshed = get_or_create_user_profile(user)
    user.profile = refreshed
    return refreshed

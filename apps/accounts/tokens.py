"""Token and UID encoding utilities for email verification and password reset."""

from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """
    Single-use, time-limited token generator for email verification.
    Automatically invalidates once `is_email_verified` or `email` changes.
    """

    def _make_hash_value(self, user, timestamp: int) -> str:
        return f"{user.pk}{user.is_email_verified}{user.email}{timestamp}"


email_verification_token_generator = EmailVerificationTokenGenerator()


def encode_uid(user_id: int) -> str:
    """Encode a user primary key as a URL-safe base64 string."""
    return urlsafe_base64_encode(force_bytes(user_id))


def decode_uid(uidb64: str) -> str | None:
    """Decode a URL-safe base64 user ID string, returning None if malformed."""
    try:
        return force_str(urlsafe_base64_decode(uidb64))
    except (TypeError, ValueError, OverflowError):
        return None

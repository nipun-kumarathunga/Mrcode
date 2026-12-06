"""Scoped DRF throttle classes for authentication endpoints."""

from rest_framework.throttling import AnonRateThrottle


class LoginRateThrottle(AnonRateThrottle):
    scope = "login"


class RegisterRateThrottle(AnonRateThrottle):
    scope = "register"


class VerificationResendThrottle(AnonRateThrottle):
    scope = "verification_resend"


class PasswordResetThrottle(AnonRateThrottle):
    scope = "password_reset"

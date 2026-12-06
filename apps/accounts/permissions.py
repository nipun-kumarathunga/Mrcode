"""Custom DRF permissions for Mr.CODE Portal."""

from rest_framework.permissions import BasePermission


class IsVerifiedUser(BasePermission):
    """
    Allows access only to authenticated users whose email address is verified.
    """

    message = "Email verification is required to access this feature."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and getattr(user, "is_email_verified", False)
        )

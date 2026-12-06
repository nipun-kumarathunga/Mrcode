"""Custom User model for Mr.CODE Portal."""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    """
    Custom user model enforcing unique email addresses and tracking
    email verification status across traditional and OAuth flows.
    """

    email = models.EmailField(_("email address"), unique=True)
    is_email_verified = models.BooleanField(
        default=False,
        help_text=_("Whether the user's primary email address has been verified."),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_user"
        ordering = ["-date_joined"]
        verbose_name = _("User")
        verbose_name_plural = _("Users")

    def __str__(self) -> str:
        return self.username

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


class UserProfile(models.Model):
    """Extended profile storing full name, optional avatar, and selected profession."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    full_name = models.CharField(max_length=150, blank=True)
    profile_picture = models.ImageField(
        upload_to="profiles/",
        blank=True,
        null=True,
    )
    profession = models.ForeignKey(
        "professions.Profession",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="profiles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_user_profile"
        verbose_name = _("User Profile")
        verbose_name_plural = _("User Profiles")

    def __str__(self) -> str:
        return f"Profile({self.user.username})"


class UserInterest(models.Model):
    """Normalized area of interest linked to a user profile."""

    profile = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name="interests",
    )
    name = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "accounts_user_interest"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["profile", "name"],
                name="unique_profile_interest",
            )
        ]
        verbose_name = _("User Interest")
        verbose_name_plural = _("User Interests")

    def __str__(self) -> str:
        return f"{self.profile.user.username}: {self.name}"

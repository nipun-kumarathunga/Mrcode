"""Reaction model for Fire reactions on TechnologyUpdates."""

from django.conf import settings
from django.db import models


class Reaction(models.Model):
    """Tracks a user's active reaction (Fire) on a published technology update."""

    class ReactionType(models.TextChoices):
        FIRE = "fire", "Fire"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reactions",
    )
    technology_update = models.ForeignKey(
        "updates.TechnologyUpdate",
        on_delete=models.CASCADE,
        related_name="reactions",
    )
    reaction_type = models.CharField(
        max_length=20,
        choices=ReactionType.choices,
        default=ReactionType.FIRE,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "reactions_reaction"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "technology_update", "reaction_type"],
                name="unique_user_update_reaction",
            )
        ]
        indexes = [
            models.Index(
                fields=["technology_update", "reaction_type"],
                name="idx_react_upd_type",
            )
        ]
        verbose_name = "Reaction"
        verbose_name_plural = "Reactions"

    def __str__(self) -> str:
        return f"{self.user.username} -> {self.reaction_type} on #{self.technology_update_id}"

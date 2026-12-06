"""Service logic for Fire reactions shared between REST API and portal UI."""

from django.db import IntegrityError, transaction

from apps.updates.services import get_published_update_detail

from .models import Reaction


def get_fire_reaction_count(update_id: int) -> int:
    """Return total active Fire reactions for a technology update."""
    return Reaction.objects.filter(
        technology_update_id=update_id,
        reaction_type=Reaction.ReactionType.FIRE,
    ).count()


def add_fire_reaction(*, user, update_id: int) -> tuple[bool, int]:
    """
    Add a Fire reaction for a published technology update.
    Returns (newly_created, total_fire_count).
    """
    update = get_published_update_detail(update_id=update_id)
    try:
        with transaction.atomic():
            _, created = Reaction.objects.get_or_create(
                user=user,
                technology_update=update,
                reaction_type=Reaction.ReactionType.FIRE,
            )
    except IntegrityError:
        created = False

    return created, get_fire_reaction_count(update.id)


def remove_fire_reaction(*, user, update_id: int) -> tuple[bool, int]:
    """
    Remove a user's active Fire reaction from a published technology update.
    Returns (was_removed, total_fire_count).
    """
    update = get_published_update_detail(update_id=update_id)
    deleted_count, _ = Reaction.objects.filter(
        user=user,
        technology_update=update,
        reaction_type=Reaction.ReactionType.FIRE,
    ).delete()
    return deleted_count > 0, get_fire_reaction_count(update.id)


def toggle_fire_reaction(*, user, update_id: int) -> tuple[bool, int]:
    """
    Toggle a user's Fire reaction on a published technology update.
    Returns (is_now_reacted, total_fire_count).
    """
    update = get_published_update_detail(update_id=update_id)
    existing = Reaction.objects.filter(
        user=user,
        technology_update=update,
        reaction_type=Reaction.ReactionType.FIRE,
    )
    if existing.exists():
        existing.delete()
        return False, get_fire_reaction_count(update.id)
    add_fire_reaction(user=user, update_id=update.id)
    return True, get_fire_reaction_count(update.id)

"""Service helpers for retrieving profession-specific AI explanations."""

from apps.explanations.models import AIExplanation
from apps.professions.models import Profession
from apps.updates.models import TechnologyUpdate


def get_explanation_for_profession(
    update: TechnologyUpdate, profession: Profession | None
) -> AIExplanation | None:
    """
    Retrieve the AIExplanation matching the given profession.
    Returns None if no matching explanation exists (never substitutes another profession).
    """
    if profession is None:
        return None

    # Use prefetched explanations if available to avoid extra DB queries
    prefetched = getattr(update, "_prefetched_objects_cache", {}).get("explanations")
    if prefetched is not None:
        for explanation in prefetched:
            if explanation.profession_id == profession.id:
                return explanation
        return None

    return (
        AIExplanation.objects.select_related("profession")
        .filter(technology_update=update, profession=profession)
        .first()
    )


def get_user_profession(user) -> Profession | None:
    """Safely extract the user's selected Profession, if any."""
    if not user or not user.is_authenticated:
        return None
    profile = getattr(user, "profile", None)
    if profile is None:
        return None
    return profile.profession


def get_explanation_for_user(update: TechnologyUpdate, user) -> AIExplanation | None:
    """Retrieve the AIExplanation matching the user's selected profession."""
    return get_explanation_for_profession(update, get_user_profession(user))

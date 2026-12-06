"""Query, personalized feed, and filtering services for TechnologyUpdate."""

from django.db.models import BooleanField, Count, Exists, OuterRef, Q, QuerySet, Value
from django.shortcuts import get_object_or_404

from apps.explanations.models import AIExplanation
from apps.explanations.services import get_user_profession
from apps.reactions.models import Reaction

from .models import TechnologyUpdate


def with_reaction_annotations(
    queryset: QuerySet[TechnologyUpdate], *, user=None
) -> QuerySet[TechnologyUpdate]:
    """Annotate fire_count and user_has_reacted efficiently in SQL."""
    queryset = queryset.annotate(
        fire_count=Count(
            "reactions",
            filter=Q(reactions__reaction_type=Reaction.ReactionType.FIRE),
            distinct=True,
        )
    )
    if user is not None and user.is_authenticated:
        queryset = queryset.annotate(
            user_has_reacted=Exists(
                Reaction.objects.filter(
                    technology_update=OuterRef("pk"),
                    user=user,
                    reaction_type=Reaction.ReactionType.FIRE,
                )
            )
        )
    else:
        queryset = queryset.annotate(
            user_has_reacted=Value(False, output_field=BooleanField())
        )
    return queryset


def get_published_updates_queryset(
    *, category: str | None = None, search: str | None = None, user=None
) -> QuerySet[TechnologyUpdate]:
    """
    Return published technology updates filtered by optional category and search query,
    with prefetched profession explanations and reaction annotations.
    """
    queryset = (
        TechnologyUpdate.objects.filter(status=TechnologyUpdate.Status.PUBLISHED)
        .prefetch_related("explanations__profession")
        .order_by("-published_date", "-created_at")
    )
    queryset = with_reaction_annotations(queryset, user=user)

    clean_category = (category or "").strip()
    if clean_category:
        queryset = queryset.filter(category__iexact=clean_category)

    clean_search = (search or "").strip()
    if clean_search:
        queryset = queryset.filter(
            Q(title__icontains=clean_search)
            | Q(short_summary__icontains=clean_search)
            | Q(original_content__icontains=clean_search)
            | Q(source_name__icontains=clean_search)
        )

    return queryset


def get_personalized_updates_queryset(
    *,
    user,
    category: str | None = None,
    search: str | None = None,
    only_with_explanation: bool = False,
) -> QuerySet[TechnologyUpdate]:
    """
    Return published updates ordered for the user's personalized feed:
    1. Updates having an AIExplanation for the user's profession come first.
    2. Updates matching the user's profile interests are boosted next.
    3. Remaining published updates remain explorable in reverse chronological order.
    """
    queryset = get_published_updates_queryset(
        category=category, search=search, user=user
    )
    profession = get_user_profession(user)

    if profession is not None:
        queryset = queryset.annotate(
            has_matching_explanation=Exists(
                AIExplanation.objects.filter(
                    technology_update=OuterRef("pk"),
                    profession=profession,
                )
            )
        )
        if only_with_explanation:
            queryset = queryset.filter(has_matching_explanation=True)
    else:
        queryset = queryset.annotate(
            has_matching_explanation=Value(False, output_field=BooleanField())
        )
        if only_with_explanation:
            return queryset.none()

    profile = getattr(user, "profile", None) if user and user.is_authenticated else None
    interest_names = (
        list(profile.interests.values_list("name", flat=True))
        if profile is not None
        else []
    )

    if interest_names:
        interest_query = Q()
        for name in interest_names:
            interest_query |= (
                Q(category__icontains=name)
                | Q(title__icontains=name)
                | Q(short_summary__icontains=name)
            )
        queryset = queryset.annotate(
            matches_interest=Exists(
                TechnologyUpdate.objects.filter(pk=OuterRef("pk")).filter(interest_query)
            )
        )
    else:
        queryset = queryset.annotate(
            matches_interest=Value(False, output_field=BooleanField())
        )

    return queryset.order_by(
        "-has_matching_explanation",
        "-matches_interest",
        "-published_date",
        "-created_at",
    )


def get_published_update_detail(*, update_id: int, user=None) -> TechnologyUpdate:
    """Fetch a single published update with reaction annotations or raise Http404."""
    queryset = with_reaction_annotations(
        TechnologyUpdate.objects.prefetch_related("explanations__profession"),
        user=user,
    )
    return get_object_or_404(
        queryset,
        pk=update_id,
        status=TechnologyUpdate.Status.PUBLISHED,
    )


def get_published_categories() -> list[str]:
    """Return sorted distinct categories across published technology updates."""
    return list(
        TechnologyUpdate.objects.filter(status=TechnologyUpdate.Status.PUBLISHED)
        .values_list("category", flat=True)
        .distinct()
        .order_by("category")
    )

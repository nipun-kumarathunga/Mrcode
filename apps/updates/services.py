"""Query and filtering services for TechnologyUpdate shared across API and UI."""

from django.db.models import Q, QuerySet
from django.shortcuts import get_object_or_404

from .models import TechnologyUpdate


def get_published_updates_queryset(
    *, category: str | None = None, search: str | None = None
) -> QuerySet[TechnologyUpdate]:
    """
    Return published technology updates filtered by optional category and search query,
    with prefetched profession explanations to prevent N+1 queries.
    """
    queryset = (
        TechnologyUpdate.objects.filter(status=TechnologyUpdate.Status.PUBLISHED)
        .prefetch_related("explanations__profession")
        .order_by("-published_date", "-created_at")
    )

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


def get_published_update_detail(*, update_id: int) -> TechnologyUpdate:
    """Fetch a single published update or raise Http404."""
    return get_object_or_404(
        TechnologyUpdate.objects.prefetch_related("explanations__profession"),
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
